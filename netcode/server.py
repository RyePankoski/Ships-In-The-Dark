import random
import time

from utility.input import clean_callsign
from netcode.network_layer import NetworkLayer
from simulation.snapshot import make_snapshot
from simulation.settings import WorldSettings
from simulation.world import World
from config.constants import *

BROADCAST_DT = 1 / BROADCAST_RATE
MAX_STEPS_PER_RUN = 5
# World events (hits, damage) are resent in every state for this many ticks, so a
# dropped packet doesn't lose one. Clients skip ids they've already handled.
EVENT_RESEND_TICKS = TICK_RATE // 2
# A player we haven't heard from in this long has left (quit, crashed, lost link)
PLAYER_TIMEOUT = 5.0
# Plenty for a LAN party, and keeps one snapshot comfortably inside a UDP packet
MAX_PLAYERS = 16
MIN_PLAYERS_TO_LAUNCH = 1

# The host's own client joins from this machine, so its packets arrive from here
HOST_ADDRESS = '127.0.0.1'


class PlayerSlot:
    def __init__(self, player_id):
        self.player_id = player_id
        self.last_seq = -1  # newest input packet seen (older ones are ignored)
        self.last_action_id = 0  # newest action accepted (sent back as 'ack')
        self.last_heard = time.monotonic()
        self.callsign = None  # what they are called (see Server.set_callsign)
        self.wanted_callsign = None  # what they last asked to be called
        self.ready = False  # the pilot's READY UP light in the lobby
        self.team = None
        self.ship_class = None
        self.roster_version = 0  # the newest roster this client has confirmed it has
        self.reset_for_match()

    def reset_for_match(self):
        self.move = None  # latest held movement keys
        self.laser_target = None
        self.laser_heading = None
        self.jammer = None  # {'on', 'angle'} of the player's jammer
        self.power = None  # the player's power switches (see POWER_FLAGS)
        self.queued_actions = []  # accepted, waiting for the next tick
        self.dead_known = 0
        # entries of world.dead_asteroid_log this client has confirmed it has


class Server:
    """Owns the real World. Players send inputs, the server steps, everyone gets the result.

    Any number of players (up to MAX_PLAYERS) can join, before or after launch.
    Before launch they wait in the lobby, where there is no World; launch() builds it
    and return_to_lobby() drops it.

    Protocol (JSON over UDP, see also netcode/net_client.py):
      client -> server  {'type': 'hello', 'callsign', 'ready', 'team', 'rv', 'dk'}
                            sent until welcomed, then as a heartbeat whenever no
                            input has gone out lately; also how a pilot renames
                            themselves in the lobby, says whether they are ready,
                            and picks a team
                        {'type': 'input', 'seq', 'move', 'laser_target', 'jammer',
                         'actions': [... each with 'aid'], 'power', 'rv', 'dk'}
      server -> client  {'type': 'welcome', 'player_id'}
                        {'type': 'full'}
                        {'type': 'state', 'phase', 'tick', 'started', 'ack', 'settings',
                         only during a match: 'seed', 'outcome', 'events', ...snapshot,
                         and only when this client is missing them:
                         'roster': [rv, [[player_id, callsign, ready, team], ...]],
                         'dead': [index, asteroid_id, ...]}

    'rv' and 'dk' are the client saying what it already has: the roster version,
    and how many entries of world.dead_asteroid_log. Until it has caught up, every
    state carries the missing part again, so a dropped packet can't lose it, and
    once it has, nothing more is sent.

    'phase' bumps on every launch and every return to the lobby, so a client can
    discard a packet left over from an earlier one.

    Actions (fire, decoy, blink) are resent by the client until the server acks
    them, so a dropped packet can't eat a missile launch. In the other direction,
    world events ([event_id, kind, *data]) are resent for EVENT_RESEND_TICKS.
    """

    def __init__(self, port=PORT, max_players=MAX_PLAYERS):
        self.network = NetworkLayer(server=True, port=port)
        self.network.start()

        self.max_players = max_players
        self.settings = WorldSettings()  # the host's choices for the next match (see apply_settings)
        self.players = {}  # address -> PlayerSlot
        self.world = None  # the match in progress; None in the lobby
        self.roster_version = 1

        self.phase = 0  # bumps on every launch and every return to the lobby
        self.tick = 0
        self.accumulator = 0.0
        self.broadcast_timer = 0.0

        self.recent_events = []  # (tick, [event_id, kind, *data], audience)
        self.next_event_id = 1

    @property
    def started(self):
        return self.world is not None

    @property
    def can_launch(self):
        return not self.started and len(self.players) >= MIN_PLAYERS_TO_LAUNCH

    def run(self, dt):
        for message, address in self.network.receive_all():
            self.handle_message(message, address)
        self.drop_silent_players()

        if self.started:
            self.run_match(dt)
        else:
            self.run_lobby(dt)

    def launch(self):
        if not self.can_launch:
            return
        # The server owns the drones and pirates, so it generates them
        self.world = World(random.randrange(2 ** 31), with_npcs=True, settings=self.settings)
        for slot in self.players.values():
            slot.reset_for_match()
            slot.ready = False
            cs = slot.callsign
            print(cs)
            self.world.spawn_ship(slot.player_id, callsign=cs, ship_type=slot.ship_class)
        self.roster_version += 1
        self.phase += 1
        self.tick = 0
        self.accumulator = 0.0
        self.recent_events = []
        print(f"[SERVER] Launching with {len(self.players)} players")

    def apply_settings(self, wire):
        """The host changed the world's parameters. Only in the lobby."""
        if self.started:
            return
        settings = WorldSettings.from_wire(wire)
        if settings == self.settings:
            return
        self.settings = settings
        print(f"[SERVER] Settings: {settings.summary()}")

    def return_to_lobby(self):
        if not self.started:
            return
        self.world = None
        self.phase += 1
        print(f"[SERVER] Match over, back to lobby (phase {self.phase})")

    def run_match(self, dt):
        self.accumulator += dt
        steps = 0
        while self.accumulator >= TICK_DT and steps < MAX_STEPS_PER_RUN:
            self.step()
            self.accumulator -= TICK_DT
            steps += 1

        if steps == MAX_STEPS_PER_RUN:
            self.accumulator = 0.0
        if steps > 0:
            self.broadcast()

    def run_lobby(self, dt):
        self.broadcast_timer += dt
        if self.broadcast_timer >= BROADCAST_DT:
            self.broadcast_timer %= BROADCAST_DT
            self.broadcast()

    def handle_message(self, message, address):
        kind = message.get('type')
        slot = self.players.get(address)

        if kind == 'hello':
            new = slot is None
            if new:
                if len(self.players) >= self.max_players:
                    self.network.send({'type': 'full'}, address)
                    return
                slot = self.add_player(address)
            self.heard_from(slot, message)

            if (new or not self.started) and message.get('callsign') != slot.wanted_callsign:
                slot.wanted_callsign = message.get('callsign')
                self.set_callsign(slot, slot.wanted_callsign)
            if not self.started:
                self.set_ready(slot, bool(message.get('ready', False)))
                if 'team' in message:  # older clients don't send one and mustn't clear it
                    self.set_team(slot, message['team'])
                if 'ship_class' in message:  # older clients don't send one and mustn't clear it
                    self.set_ship(slot, message['ship_class'])

            self.network.send({'type': 'welcome', 'player_id': slot.player_id}, address)

        elif kind == 'input' and slot is not None:
            self.heard_from(slot, message)
            seq = message.get('seq', 0)
            if seq > slot.last_seq:
                slot.last_seq = seq
                slot.move = message.get('move')
                slot.laser_target = message.get('laser_target')
                slot.laser_heading = message.get('laser_heading')
                slot.jammer = message.get('jammer')
                slot.power = message.get('power')
            for action in message.get('actions', []):
                if action.get('aid', 0) > slot.last_action_id:
                    slot.last_action_id = action['aid']
                    # Acked either way, but actions pressed in the lobby are thrown away
                    if self.started:
                        slot.queued_actions.append(action)

        elif kind == 'match_over' and slot is not None:
            self.heard_from(slot, message)
            # Only the host (the game running on this machine, which joins via loopback) may send everyone back
            if address[0] == HOST_ADDRESS:
                self.return_to_lobby()

        elif kind == 'settings' and slot is not None:
            self.heard_from(slot, message)
            if address[0] == HOST_ADDRESS:  # only the host sets the world's parameters
                self.apply_settings(message.get('settings'))

    def heard_from(self, slot, message):
        slot.last_heard = time.monotonic()
        # Only ever forward: an old packet arriving late mustn't make us resend
        slot.roster_version = max(slot.roster_version, int(message.get('rv', 0)))
        # dead_known counts the current match's log, so only trust it from a client that is in this phase
        if int(message.get('p', -1)) == self.phase:
            slot.dead_known = max(slot.dead_known, int(message.get('dk', 0)))

    def add_player(self, address):
        # taken = {slot.player_id for slot in self.players.values()}

        taken = []

        for slot in self.players.values():
            taken.append(slot.player_id)

        player_id = None
        for i in range(1, self.max_players + 1):
            if i not in taken:
                player_id = i

        if player_id is None:
            raise RuntimeError("Game is Full")

        slot = PlayerSlot(player_id)
        self.players[address] = slot

        if self.started:  # joining mid-match
            self.world.spawn_ship(player_id, ship_type=slot.ship_class)
        print(f"[SERVER] Player {player_id} joined from {address}")
        return slot

    def set_callsign(self, slot, wanted):
        """Give a player the callsign they asked for, or PILOT-n if it's empty or taken."""
        name = clean_callsign(wanted)
        others = {other.callsign for other in self.players.values() if other is not slot}
        if not name or name in others:
            name = f"PILOT-{slot.player_id}"
        if slot.callsign != name:
            slot.callsign = name
            self.roster_version += 1

        return slot.callsign

    def set_ready(self, slot, ready):
        if slot.ready != ready:
            slot.ready = ready
            self.roster_version += 1

    def set_team(self, slot, team):
        # Anything that isn't no-team or a team we know about leaves the pilot where they were
        if team in TEAM_CHOICES and slot.team != team:
            slot.team = team
            self.roster_version += 1

    def set_ship(self, slot, classification):
        if classification in SHIP_CHOICES:
            slot.ship_class = classification
            self.roster_version += 1

    def drop_silent_players(self):
        now = time.monotonic()
        for address, slot in list(self.players.items()):
            if now - slot.last_heard > PLAYER_TIMEOUT:
                del self.players[address]
                if self.started:
                    self.world.remove_ship(slot.player_id)
                self.roster_version += 1
                print(f"[SERVER] Player {slot.player_id} timed out")

    def step(self):
        commands = {}
        for slot in self.players.values():
            commands[slot.player_id] = {
                'move': slot.move,
                'actions': slot.queued_actions,
                'laser_target': slot.laser_target,
                'laser_heading' : slot.laser_heading,
                'jammer': slot.jammer,
                'power': slot.power,
            }
            slot.queued_actions = []
        self.world.step_world(commands, TICK_DT)
        self.tick += 1

        # world.events is cleared every step and we may step several times per
        # broadcast, so collect them here.
        # Each entry is (tick, [event_id, kind, *data], audience), where audience is the set
        # of player_ids it is for, or None for everyone.
        collected = [(None, event) for event in self.world.events]
        collected += [(audience, event) for audience, event in self.world.private_events]
        for audience, event in collected:
            self.recent_events.append((self.tick, [self.next_event_id, *event], audience))
            self.next_event_id += 1
        self.recent_events = [(tick, e, audience) for tick, e, audience in self.recent_events
                              if self.tick - tick <= EVENT_RESEND_TICKS]

    def broadcast(self):
        roster = [self.roster_version,
                  [[slot.player_id, slot.callsign, slot.ready, slot.team, slot.ship_class]
                   for slot in sorted(self.players.values(), key=lambda s: s.player_id)]]
        snapshot = make_snapshot(self.world) if self.started else None

        for address, slot in self.players.items():
            message = {
                'type': 'state',
                'phase': self.phase,
                'tick': self.tick,
                'started': self.started,
                'ack': slot.last_action_id,
                'settings': self.settings.to_wire(),
            }
            if slot.roster_version < self.roster_version:
                message['roster'] = roster
            if self.started:
                self.add_match_state(message, slot, snapshot)
            self.network.send(message, address)

    def add_match_state(self, message, slot, snapshot):
        message.update(snapshot)
        message['seed'] = self.world.seed
        teams = {other.player_id: other.team for other in self.players.values()}
        message['outcome'] = self.world.outcome_for(slot.player_id, teams)
        message['events'] = [event for _, event, audience in self.recent_events
                             if audience is None or slot.player_id in audience]
        dead_log = self.world.dead_asteroid_log
        if slot.dead_known < len(dead_log):
            message['dead'] = [slot.dead_known, *dead_log[slot.dead_known:]]

    def close(self):
        self.network.close()
