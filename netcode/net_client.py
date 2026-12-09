import time

from netcode.network_layer import NetworkLayer
from config.constants import *
from simulation.settings import WorldSettings

HELLO_INTERVAL = 0.5
TIMEOUT = 5.0


class NetClient:
    """The client's side of the conversation with the server.

    Knows nothing about the game: it says hello (with our callsign) until it's
    welcomed and as a heartbeat after, keeps the newest state the server sent, and
    sends commands (resending one-off actions until the server acknowledges them).
    """

    def __init__(self, server_ip, callsign="", port=PORT):
        self.settings = WorldSettings()
        self.network = NetworkLayer(server=False)
        self.network.start()

        self.phase = 0
        self.match_over_pending = False
        self.since_report = HELLO_INTERVAL

        self.input_seq = 0
        self.next_action_id = 1
        self.unacked_actions = []

        self.since_sent = HELLO_INTERVAL  # say hello on the first update
        self.last_heard = time.monotonic()

        self.server_address = (server_ip, port)
        self.player_id = None
        self.callsign = callsign  # what we'd like to be called; the server has the final say
        self.rejected = False

        self.latest_state = None
        self.latest_tick = -1
        self.has_new_state = False

        # World events not yet handed to the game, and the newest id seen
        self.pending_events = []
        self.last_event_id = 0

        self.roster = {}
        self.teams = {}
        self.ship_classes = {}# player_id -> team number, from the same roster
        self.roster_version = 0
        self.ready_pids = set()  # pilots in the lobby who have readied up
        self.ready = False  # our own READY UP light, sent to the server with each hello
        self.team = None
        self.ship_class = 'ledger'
        self.pending_dead = []
        self.dead_known = 0

        # Which phase the server is in. Bumps on every launch and every return to the lobby.

    def update(self, dt):
        # Hello until welcomed, then as a keep-alive whenever no input is going out
        # (in the lobby, or if the game stops sending for a moment)
        self.since_sent += dt
        if self.since_sent >= HELLO_INTERVAL:
            self.send({'type': 'hello', 'callsign': self.callsign, 'ready': self.ready, 'team': self.team})

        if self.match_over_pending:
            self.since_report += dt
            if self.since_report >= HELLO_INTERVAL:
                self.since_report = 0.0
                self.send({'type': 'match_over'})

        for message, address in self.network.receive_all():
            sender_port = address[1]
            server_port = self.server_address[1]

            if sender_port != server_port:
                continue
            self.last_heard = time.monotonic()
            kind = message.get('type')

            if kind == 'welcome':
                self.player_id = message['player_id']
            elif kind == 'full':
                self.rejected = True
            elif kind == 'state' and self.welcomed:
                self.receive_state(message)

    def report_match_over(self):
        """Our game ended. Tell the server (repeatedly, until it has gone back to the lobby)."""
        self.match_over_pending = True
        self.since_report = HELLO_INTERVAL

    def set_ready(self, ready):
        """Our READY UP light. Sent at once; the server's roster tells everyone else."""
        self.ready = ready
        self.send({'type': 'hello', 'callsign': self.callsign, 'ready': ready, 'team': self.team})

    def set_team(self, team):
        """Our team, picked in the lobby. Sent at once; the server's roster tells everyone else."""
        self.team = team
        self.send({'type': 'hello', 'callsign': self.callsign, 'ready': self.ready, 'team': team})

    def set_ship(self, classification):
        self.ship_class = classification
        self.send({'type' : 'hello', 'callsign': self.callsign, 'ready' : self.ready, 'team' : self.team, 'ship_class': classification})

    def is_ally(self, player_id):
        """True if this pilot is on our team. Ourselves never count as an ally."""
        if player_id == self.player_id or self.player_id not in self.teams:
            return False
        mine = self.teams[self.player_id]
        return mine is not None and self.teams.get(player_id) == mine

    def set_settings(self, settings):
        """Host only (the server ignores everyone else): ask for new world parameters in the lobby.
        Shown straight away; the server's next state confirms or corrects it."""
        self.settings = settings
        self.send({'type': 'settings', 'settings': settings.to_wire()})

    def receive_state(self, message):
        phase = message.get('phase', 0)
        if phase < self.phase:
            return  # left over from a phase that has already ended
        if 'settings' in message:
            self.settings = WorldSettings.from_wire(message['settings'])
        if phase > self.phase:
            # A new phase: the tick, events and asteroid log all start again
            self.phase = phase
            self.match_over_pending = False
            self.latest_tick = -1
            self.pending_events = []
            self.pending_dead = []
            self.dead_known = 0

        # Events, the roster and dead asteroids are taken from every state that
        # arrives, even one that's out of order or superseded before the game
        # reads it, so none of them can be lost.
        for event_id, *event in message.get('events', []):
            if event_id > self.last_event_id:
                self.last_event_id = event_id
                self.pending_events.append(tuple(event))

        if 'roster' in message:
            version, entries = message['roster']
            if version > self.roster_version:
                self.roster_version = version
                self.roster = {pid: callsign for pid, callsign, _ready, _team, _ship in entries}
                self.teams = {pid: team for pid, _callsign, _ready, team, _ship in entries}
                self.ship_classes = {pid: ship for pid, _callsign, _ready, _team, ship in entries}
                self.ready_pids = {pid for pid, _callsign, ready, _team, _ship in entries if ready}

        if 'dead' in message:
            start, *ids = message['dead']
            if start <= self.dead_known < start + len(ids):
                new = ids[self.dead_known - start:]
                self.pending_dead.extend(new)
                self.dead_known += len(new)

        ack = message.get('ack', 0)
        self.unacked_actions = [a for a in self.unacked_actions if a['aid'] > ack]

        # UDP can deliver out of order: the world state only ever moves forward
        if message['tick'] < self.latest_tick:
            return
        self.latest_tick = message['tick']
        self.latest_state = message
        self.has_new_state = True

    def take_state(self):
        """The newest state, once. None if nothing new arrived since last time."""
        if not self.has_new_state:
            return None
        self.has_new_state = False
        return self.latest_state

    def take_events(self):
        """World events received since last call, each once, as (kind, *data)."""
        events, self.pending_events = self.pending_events, []
        return events

    def take_dead_asteroids(self):
        """Asteroid ids destroyed since last call, each once."""
        dead, self.pending_dead = self.pending_dead, []
        return dead

    def send_command(self, command):
        for action in command['actions']:
            self.unacked_actions.append(dict(action, aid=self.next_action_id))
            self.next_action_id += 1

        self.input_seq += 1
        self.send({
            'type': 'input',
            'seq': self.input_seq,
            'move': command['move'],
            'laser_target': command['laser_target'],
            'laser_heading' : command['laser_heading'],
            'jammer': command['jammer'],
            'power': command['power'],
            'actions': self.unacked_actions,
        })

    def send(self, message):
        # Every packet tells the server what we already have, so it can stop resending
        message['rv'] = self.roster_version
        message['dk'] = self.dead_known
        message['p'] = self.phase
        self.network.send(message, self.server_address)
        self.since_sent = 0

    def close(self):
        self.network.close()

    @property
    def welcomed(self):
        return self.player_id is not None

    @property
    def timed_out(self):
        return time.monotonic() - self.last_heard > TIMEOUT
