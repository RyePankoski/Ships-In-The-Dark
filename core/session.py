import math
import random
from dataclasses import dataclass

from netcode.net_client import NetClient
from netcode.network_layer import local_ip
from netcode.server import Server
from config.constants import SNAPSHOT_AGE, TICK_DT

MAX_TICKS_PER_FRAME = 5  # single player: the most steps one frame may run (as the server's cap)
from utility.input import clean_callsign
from simulation.settings import WorldSettings
from simulation.snapshot import apply_snapshot
from simulation.world import World
from utility.profanity import check_for_profanity, REPLACEMENTS

CALLSIGN_WORDS = ("GHOST", "VIPER", "WRAITH", "NOMAD", "RAVEN", "JACKAL", "SPECTER",
                  "HALO", "ORBIT", "MOTH", "DEADBAND", "BLACKOUT", "GHOSTLINE", "NULL", "GRAVESHIFT",
                  "STATIC", "COLDWIRE", "REDSHIFT", "VANDAL",
                  "DEADLOCK", "NIGHTFALL", "IRONCLAD", "RATCHET", "PHANTOM",
                  "BLACKBOX", "ZERO HOUR", "CINDER", "OUTCAST",
                  "DUST-DEVIL", "BURNWIRE", "MEATLOCKER", "CROWBAR", "DARKSTAR",
                  "FALLOUT", "RUSTBUCKET", "MALFUNCTION", "HOLLOWPOINT", "GRIMJACK",
                  "WIDOW-MAKER", "PAPERCLIP", "STATIC DOG", "REDLINE", "BONEYARD",
                  "SHOCK TROOPER", "ASHFALL", "CUTOFF", "DEATHWISH", "TINMAN", "WANCER",
                  "LION", "GWYN LOCK",
                  )


@dataclass(frozen=True)
class MatchConfig:
    """Everything that differs between a single-player and an online match."""
    local: bool  # simulated entirely here (single player) rather than mirrored from a server
    my_id: int  # our ship's id in the world
    is_host: bool  # we run the server, so we decide when the match returns to the lobby

    @property
    def with_npcs(self):
        return self.local  # online, the server owns the NPCs


class Session:
    """Who we are and what we are connected to: the callsign, the (optional) server we
    host, our connection to it, and our copy of the world. Knows nothing about screens."""

    def __init__(self):
        self.callsign = f"{random.choice(CALLSIGN_WORDS)}-{random.randint(1, 9)}"
        self.status = ""

        self.server = None
        self.net = None
        self.world = None
        self.phase_joined = None  # the server's phase number when our current game started
        self.config = None  # the MatchConfig of the game in progress
        self._queued_actions = []  # single player: one-off actions waiting for the next tick

    # ------------------------------------------------------------------
    # Connection
    # ------------------------------------------------------------------
    def update(self, dt):
        if self.server:
            self.server.run(dt)
        if self.net:
            self.net.update(dt)

    def step(self, command, dt):
        my_id = self.config.my_id
        if not self.config.local:
            self.world.predict(my_id, command, dt)
            return []

        self._queued_actions.extend(command.get('actions', []))
        if dt <= 0:
            return []
        steps = min(MAX_TICKS_PER_FRAME, max(1, math.ceil(dt / TICK_DT - 1e-9)))
        step_dt = min(dt, MAX_TICKS_PER_FRAME * TICK_DT) / steps  # fell badly behind: don't catch up
        events = []
        for _ in range(steps):
            actions, self._queued_actions = self._queued_actions, []
            self.world.step_world({my_id: {**command, 'actions': actions}}, step_dt)

            # No server here, so this world is the authority on how the match stands
            self.world.outcome = self.world.outcome_for(my_id)
            events += self.world.events
            events += [event for audience, event in self.world.private_events
                       if audience is None or my_id in audience]
            if self.world.outcome != 'playing':
                break
        return events

    def host(self):
        try:
            self.server = Server()
        except OSError as error:
            self.status = f"HOST FAULT: {str(error).upper()}"
            return False
        self.join('127.0.0.1')
        return True

    def join(self, ip):
        self.net = NetClient(ip, callsign=self.callsign)
        self.status = f"CONTACTING {ip} ..."

    def leave(self, status=""):
        if self.net:
            self.net.close()
        if self.server:
            self.server.close()

        self.net = self.server = self.world = self.config = None
        self.status = status

    def end_game(self):
        self.world = self.config = None

    def launch(self):
        self.commit_callsign()
        if self.server:
            self.server.launch()

    def change_setting(self, name):
        if self.is_host and self.net:
            self.net.set_settings(self.settings.cycled(name))

    def set_callsign(self, text):
        self.callsign = text.upper()

    def commit_callsign(self):
        if check_for_profanity(self.callsign):
            self.callsign = random.choice(REPLACEMENTS)
        self.callsign = clean_callsign(self.callsign)
        if self.net:
            self.net.callsign = self.callsign

    def build_world_and_config(self, mode, state=None):
        self._queued_actions = []
        if mode == 'single':
            config = MatchConfig(local=True, my_id=1, is_host=False)
            self.world = World(random.randrange(2 ** 31), with_npcs=config.with_npcs, settings=WorldSettings(derelicts=0))
            self.world.setup_single_player(self.callsign)
        elif mode == 'tutorial':
            config = MatchConfig(local=True, my_id=1, is_host=False)
            tutorial_settings = WorldSettings(size=3000, asteroids=0, drones=0, pirates=0, derelicts=0)
            self.world = World(random.randrange(2 ** 31), with_npcs=False, settings=tutorial_settings)
            self.world.setup_tutorial(f"NEWBIE: {self.callsign}")
        elif mode == 'online':
            config = MatchConfig(local=False, my_id=self.net.player_id, is_host=self.is_host)
            self.world = World(state['seed'], with_npcs=config.with_npcs, settings=self.net.settings)
            self.sync_world(state)
            self.phase_joined = self.net.phase
        else:
            raise ValueError(f"unknown match mode: {mode}")
        self.config = config

        return config

    def is_match_started(self, state):
        # While our last game's end is still being reported, a 'started' state is the old match
        net = self.net

        if not net.welcomed:
            return False
        if state is None:
            return False
        if not state['started']:
            return False
        if net.match_over_pending:
            return False

        return True

    def sync_world(self, state):
        """Bring our copy of the world up to date with what the server sent."""
        net = self.net
        apply_snapshot(self.world, state, age=SNAPSHOT_AGE, my_id=net.player_id)
        # Team is ours to work out: the snapshot is the same for everyone, so it can't carry it
        for ship in self.world.ships:
            ship.ally = net.is_ally(ship.player_id)
        self.world.time = state['tick'] * TICK_DT
        # The server's verdict for us; the client only displays it
        self.world.outcome = state.get('outcome', 'playing')
        self.world.remove_asteroids(net.take_dead_asteroids())
        if self.world.callsigns != net.roster:
            self.world.callsigns = dict(net.roster)

    @property
    def settings(self):
        """The world parameters for the match being set up (the server's, once we are connected)."""
        return self.net.settings if self.net else WorldSettings()

    @property
    def host_address(self):
        """'LAN_IP:PORT' for other pilots to join, or None if we are not hosting."""
        if not self.server:
            return None
        return f"{local_ip()}:{self.server.network.port}"

    @property
    def is_host(self):
        if self.server is None:
            return False
        else:
            return True

    @property
    def can_launch(self):
        """We host and the server has enough pilots to start a match."""
        return bool(self.server and self.server.can_launch)
