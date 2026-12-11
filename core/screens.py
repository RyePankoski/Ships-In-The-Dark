"""The screens the Client switches between. Each is a small class whose run(events) draws
itself, handles input, and returns an action string (or None) for the Client to act on."""
import pygame

from config.constants import CALLSIGN_MAX, TEAM_CHOICES, SHIPS
from core.replay import record_flights
from objects.ships.dirge import Dirge
from objects.ships.hex import Hex
from objects.ships.lacuna import Lacuna
from objects.ships.ledger import Ledger
from objects.ships.lurker import Lurker
from objects.ships.prowler import Prowler
from objects.ships.sparrow import Sparrow
from simulation.settings import LAYOUT_NAMES
from utility.text_input import blink_cursor, edit_text

SHIP_TYPES = {'dirge': Dirge, 'prowler': Prowler, 'sparrow': Sparrow, 'hex': Hex, 'lacuna': Lacuna, 'ledger': Ledger, 'lurker': Lurker}


def _stat_text(value):
    if isinstance(value, float):
        return f"{value:.2f}".rstrip('0').rstrip('.')
    return str(value)


# (ammo, cooldown) of the launcher of this kind on a ship type, or (0, 0) if it has none
def _launcher_spec(ship_type, kind):
    for launcher_class, ammo, cooldown in ship_type.launchers:
        if launcher_class.kind == kind:
            return ammo, cooldown
    return 0, 0


# The class variables of a ship type, as (label, number) pairs in the order the ship select screen shows them
def ship_stat_values(ship_type):
    missile_ammo, missile_cooldown = _launcher_spec(ship_type, 'missile')
    rocket_ammo, rocket_cooldown = _launcher_spec(ship_type, 'rocket')
    return [
        ("MAX HULL", ship_type.max_health),
        ("MAX FUEL", ship_type.max_fuel),
        ("DECOYS", ship_type.max_decoys),
        ("MISSILES", missile_ammo),
        ("ROCKETS", rocket_ammo),
        ("CHAFF", ship_type.max_chaff),
        ("TOP SPEED", ship_type.max_speed),
        ("THRUST", ship_type.thrust),
        ("RADAR X-SECTION", ship_type.radar_cross_section),
        ("MISSILE COOLDOWN", missile_cooldown),
        ("ROCKET COOLDOWN", rocket_cooldown),
        ("THROTTLED SPEED", ship_type.throttled_speed),
        ("FUEL REGEN", ship_type.fuel_regen),
        ("TURN RATE", ship_type.ship_rotate_rate),
    ]


# The rows the ship select screen draws: (label, value text, bar fill from 0 to 1).
# The fill is the value against the largest value of that stat across all ship types,
# so the bars compare ships with each other. Higher numbers are not always better
# (cooldowns, radar cross-section): the bar shows the size of the number, not good or bad.
def ship_stat_rows(ship_type):
    every_ship = [ship_stat_values(t) for t in SHIP_TYPES.values()]
    rows = []
    for i, (label, value) in enumerate(ship_stat_values(ship_type)):
        largest = max(ship[i][1] for ship in every_ship)
        rows.append((label, _stat_text(value), value / largest))
    return rows


class Screen:
    def __init__(self, session, draw_ui, audio):
        self.session = session
        self.draw_ui = draw_ui
        self.audio = audio

    def typing_click(self):
        self.audio.play_sfx('typing_click', force=True)

    def edit_callsign(self, events):
        """Type into the session's callsign."""
        text = edit_text(events, self.session.callsign,
                         lambda c: c.isalnum() or c == '-' or c == ' ',
                         CALLSIGN_MAX, self.typing_click)
        self.session.set_callsign(text)

    def get_actions(self, events, keys):
        actions = self.draw_ui.buttons.clicked_actions(events)
        if actions:
            self.audio.play_sfx('keyboard_clack', force=True)
        for event in events:
            if event.type == pygame.KEYDOWN and event.key in keys:
                actions.append(keys[event.key])
        return actions


class MenuScreen(Screen):
    """Returns 'single', 'tutorial', 'host', 'join', 'callsign' or 'quit'."""
    KEYS = {pygame.K_s: 'single', pygame.K_t: 'tutorial', pygame.K_h: 'host', pygame.K_j: 'join',
            pygame.K_c: 'callsign', pygame.K_q: 'quit'}
    BUTTONS = [("SINGLE PLAYER", "S", 'single'),
               ("TUTORIAL", "T", 'tutorial'),
               ("HOST GAME", "H", 'host'),
               ("JOIN GAME", "J", 'join'),
               ("CHANGE CALLSIGN", "C", 'callsign'),
               ("QUIT", "Q", 'quit')]

    def run(self, events):
        for action in self.get_actions(events, self.KEYS):
            return action
        self.draw_ui.draw_main_menu("SHIPS IN THE DARK", self.session.callsign, self.BUTTONS, footer=self.session.status)
        return None


class CallsignScreen(Screen):
    KEYS = {pygame.K_RETURN: 'done', pygame.K_ESCAPE: 'done'}
    BUTTONS = [("CONFIRM", "ENTER", 'done')]
    footer = "ERGOT SYSTEMS // CALLSIGN EDITOR"

    def run(self, events):
        self.edit_callsign(events)
        for action in self.get_actions(events, self.KEYS):
            return action
        self.draw_ui.draw_text_screen("CALLSIGN", ["ENTER PILOT DESIGNATION:", self.session.callsign + blink_cursor()], header="ERGOT SYSTEMS // CALLSIGN EDITOR")
        return None


class IpScreen(Screen):
    """Types the server address. Returns 'connect' (with a non-empty address) or 'back'."""
    KEYS = {pygame.K_RETURN: 'connect', pygame.K_ESCAPE: 'back'}
    BUTTONS = [("CONNECT", "ENTER", 'connect'), ("BACK", "ESC", 'back')]
    ip_text = "127.0.0.1"

    def run(self, events):
        self.ip_text = edit_text(events, self.ip_text, lambda c: c.isalnum() or c in '.-:', 60, self.typing_click)
        for action in self.get_actions(events, self.KEYS):
            return action
        self.draw_ui.draw_text_screen("JOIN GAME", ["SERVER ADDRESS:", self.ip_text + blink_cursor()], header="ERGOT SYSTEMS // NET LINK CONNECT")
        return None

    @property
    def address(self):
        return self.ip_text.strip()


class LobbyScreen(Screen):
    KEYS = {pygame.K_ESCAPE: 'cancel', pygame.K_RETURN: 'confirm', pygame.K_F5: 'launch', pygame.K_F6: 'settings', pygame.K_F7: 'team', pygame.K_F8: 'ship'}

    def run(self, events):
        session = self.session
        net = session.net
        if net is None:  # no connection to wait on: we are not in a lobby
            return 'cancel'
        if net.rejected:
            return 'refused'
        if net.welcomed:
            self.edit_callsign(events)

        for action in self.get_actions(events, self.KEYS):
            if action == 'cancel':
                return 'cancel'
            if action == 'confirm':
                session.commit_callsign()  # ENTER: the typed callsign goes out with our next hello
            if action == 'launch':
                session.launch()  # commits the callsign first
            if action == 'ready':
                net.set_ready(not net.ready)
            if action == 'team':
                net.set_team(TEAM_CHOICES[(TEAM_CHOICES.index(net.team) + 1) % len(TEAM_CHOICES)])
            if action == 'settings' and session.is_host:
                return 'settings'
            if action == 'ship':
                return 'ship_select'

        lobby_state = net.take_state()  # consumed once; only this line reads it for the start check
        if session.is_match_started(lobby_state):
            session.build_world_and_config('online', lobby_state)
            net.set_ready(False)  # the server clears everyone's ready at launch; so do we
            return 'started'

        if not net.welcomed:
            lines = [session.status]
            if net.timed_out:
                lines.append("NO CARRIER. CHECK ADDRESS / PORT FORWARD")
            self.draw_ui.draw_text_screen("ESTABLISHING LINK", lines, buttons=[("CANCEL", "ESC", 'cancel')], header="ERGOT SYSTEMS // SYS-LINK")
            return None

        self._draw_lobby()
        return None

    def _draw_lobby(self):
        session = self.session
        net = session.net
        # pid = player_id
        roster = [(pid, name, net.ready if pid == net.player_id else pid in net.ready_pids,
                   net.team if pid == net.player_id else net.teams.get(pid))
                  for pid, name in sorted(net.roster.items())]
        settings_lines = session.settings.summary().split("  //  ")

        # The status block shows only its first two lines, so the ready line goes first
        status = ["YOU ARE READY" if net.ready else "YOU ARE NOT READY"]
        team_text = f"TEAM {net.team}" if net.team else "NO TEAM"
        buttons: list[tuple] = [("READY UP", None, 'ready', True, net.ready), (team_text, "F7", 'team'), ("CHOOSE SHIP", "F8", 'ship')]

        if session.is_host:
            ready = session.can_launch
            status.append(f"HOSTING ON {session.host_address}")
            if not ready:
                status.append("NEED 2 OR MORE PILOTS TO LAUNCH")
            buttons.append(("LAUNCH", "F5", 'launch', ready))
            buttons.append(("WORLD SETTINGS", "F6", 'settings'))
        else:
            status.append("AWAITING HOST LAUNCH")
        buttons.append(("LEAVE", "ESC", 'cancel'))
        self.draw_ui.draw_lobby_screen(session.callsign, net.player_id, roster, settings_lines,
                                       status, buttons, net.ship_class)


class ShipSelectScreen(Screen):
    KEYS = {pygame.K_RIGHT: 'next', pygame.K_LEFT: 'previous', pygame.K_RETURN: 'confirm', pygame.K_ESCAPE: 'back'}
    ship = 'ledger'

    def run(self, events, dt):
        session = self.session
        net = session.net

        for action in self.get_actions(events, self.KEYS):
            self.audio.play_sfx('keyboard_clack')
            if action == 'back':
                return action
            if action == 'next':
                self.ship = (SHIPS[(SHIPS.index(self.ship) + 1) % len(SHIPS)])
                # net.set_ship(SHIPS[(SHIPS.index(net.ship_class) + 1) % len(SHIPS)])
            if action == 'previous':
                self.ship = (SHIPS[(SHIPS.index(self.ship) - 1) % len(SHIPS)])
                # net.set_ship(SHIPS[(SHIPS.index(net.ship_class) - 1) % len(SHIPS)])

            if action == 'confirm':
                net.set_ship(self.ship)
                self.audio.play_sfx('ship_select')
                return action

        self.draw_ui.draw_ship_select_screen(self.ship, ship_stat_rows(SHIP_TYPES[self.ship]))
        return None


class WorldSettingsScreen(Screen):
    """Host only, from the lobby: the world's parameters. Each button moves one to its next option.
    Returns 'back'."""
    KEYS = {pygame.K_F1: 'size', pygame.K_F2: 'asteroids', pygame.K_F3: 'layout',
            pygame.K_F4: 'drones', pygame.K_F5: 'pirates', pygame.K_ESCAPE: 'back'}

    def run(self, events):
        session = self.session
        if not session.is_host:  # only the host sets the world; anyone else goes straight back
            return 'back'
        for action in self.get_actions(events, self.KEYS):
            if action == 'back':
                return 'back'
            session.change_setting(action)

        s = session.settings
        self.draw_ui.draw_settings_screen(
            s.summary().split("  //  "),
            parameters=[(f"WORLD SIZE    {s.size} X {s.size}", "F1", 'size'),
                        (f"ASTEROIDS     {s.asteroids}", "F2", 'asteroids'),
                        (f"ASTEROID LAYOUT   {LAYOUT_NAMES[s.layout]}", "F3", 'layout'),
                        (f"DRONES        {s.drones}", "F4", 'drones'),
                        (f"PIRATES       {s.pirates}", "F5", 'pirates'),
                        (f"DERELICTS     {s.derelicts}", "F6", 'derelicts'),
                        (f"DUST CLOUDS {s.fog}", "F7", 'fog')
                        ],

            back=("BACK", "ESC", 'back'),
            notice_lines=["EVERY PILOT SEES THESE. THEY TAKE EFFECT FOR THE NEXT MATCH."])
        return None


class PlayScreen(Screen):
    """A game in progress. Returns 'lobby' (back to the lobby, connection kept),
    'menu' (leave) or 'lost' (the server stopped answering)."""

    def __init__(self, session, draw_ui, audio, scene, tutorial=None):
        super().__init__(session, draw_ui, audio)

        # At the moment this just means main_scene.
        self.scene = scene
        self.tutorial = tutorial

    def run_play_screen(self, events, dt):
        session = self.session
        net = session.net
        scene = self.scene

        if net:
            if net.timed_out:
                return 'lost'
            if net.phase != session.phase_joined:
                return 'lobby'
            state = net.take_state()
            if state is not None:
                session.sync_world(state)

        record_flights(session.world, dt)
        command = scene.update(dt, events)

        # The scene decides where the pilot goes (game over screen, pause console, or spectate)
        if scene.outcome == 'lobby':
            if net:
                net.report_match_over()
            return 'lobby'
        if scene.outcome == 'menu':
            return 'menu'

        # One place for both modes: the session steps the world (or predicts ours, online),
        # and the events it produced, local or relayed by the server, go to the scene.
        world_events = session.step(command, dt) if command is not None else []
        if net:
            world_events += net.take_events()
        scene.handle_world_events(world_events)

        if net:
            net.send_command(scene.last_command)

        scene.draw()

        if self.tutorial:
            self.tutorial.run_tutorial(events, dt)

        return None
