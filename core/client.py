import logging

from core.main_scene import MainScene
from core.screens import CallsignScreen, IpScreen, LobbyScreen, MenuScreen, PlayScreen, WorldSettingsScreen, ShipSelectScreen
from core.session import Session
from core.tutorial import Tutorial

log = logging.getLogger(__name__)


class Client:
    def __init__(self, screen, draw_ui, audio_manager, binds):
        # Passed in references
        self.screen = screen
        self.draw_ui = draw_ui
        self.audio = audio_manager
        self.audio.play_menu_audio()
        self.binds = binds

        # Init here
        self.session = Session()
        args = (self.session, draw_ui, audio_manager)
        self.menu_screen = MenuScreen(*args)
        self.callsign_screen = CallsignScreen(*args)
        self.ip_screen = IpScreen(*args)
        self.lobby_screen = LobbyScreen(*args)
        self.settings_screen = WorldSettingsScreen(*args)
        self.menu_screen = MenuScreen(*args)
        self.callsign_screen = CallsignScreen(*args)
        self.ip_screen = IpScreen(*args)
        self.lobby_screen = LobbyScreen(*args)
        self.ship_select_screen = ShipSelectScreen(*args)
        self.settings_screen = WorldSettingsScreen(*args)

        # States and Flags
        self.active = self.menu_screen
        self.exit_requested = False
        self.tutorial = False
        self.tutorial_screen = None
        self.play_screen = None

    def run_client(self, dt, events):

        self.session.update(dt)

        if self.active is self.menu_screen:
            action = self.menu_screen.run(events)
            if action:
                self.after_menu(action)
        elif self.active is self.callsign_screen:
            action = self.callsign_screen.run(events)
            if action:
                self.after_callsign()
        elif self.active is self.ip_screen:
            action = self.ip_screen.run(events)
            if action:
                self.after_ip(action)
        elif self.active is self.lobby_screen:
            action = self.lobby_screen.run(events)
            if action:
                self.after_lobby(action)
        elif self.active is self.settings_screen:
            action = self.settings_screen.run(events)
            if action:
                self.active = self.lobby_screen
        elif self.active is self.play_screen:
            action = self.play_screen.run_play_screen(events, dt)
            if action:
                self.after_play(action)
        elif self.active is self.ship_select_screen:
            action = self.ship_select_screen.run(events, dt)
            if action:
                self.after_ship_select(action)
        else:
            raise RuntimeError(f"Client.run has no branch for screen {self.active!r}")

    def after_menu(self, action):
        session = self.session
        if action == 'single':
            config = self.session.build_world_and_config('single')
            self.start_game(config)
        elif action == 'host':
            if session.host(): self.active = self.lobby_screen
        elif action == 'join':
            self.active = self.ip_screen
        elif action == 'callsign':
            self.active = self.callsign_screen
        elif action == 'tutorial':
            config = self.session.build_world_and_config('tutorial')
            self.start_game(config, tutorial=True)
        elif action == 'quit':
            self.exit_requested = True

    def after_callsign(self):
        self.session.commit_callsign()  # every way out of this screen confirms the name
        self.active = self.menu_screen

    def after_ship_select(self, action):
        if action == 'back' or action == 'confirm':
            self.active = self.lobby_screen

    def after_ip(self, action):
        if action == 'connect':
            self.session.join(self.ip_screen.address)
            self.active = self.lobby_screen
        else:
            self.active = self.menu_screen

    def after_lobby(self, action):
        self.session.commit_callsign()  # every way out of this screen confirms the name
        if action == 'started':
            self.start_game(self.session.config)
        elif action == 'refused':
            self.leave("LINK REFUSED: NO FREE SLOT")
        elif action == 'settings':
            self.active = self.settings_screen
        elif action == 'ship_select':
            self.active = self.ship_select_screen
        else:
            self.leave()

    def after_play(self, action):
        if action == 'lobby':
            self.play_screen = None
            self.session.end_game()
            self.active = self.lobby_screen
        elif action == 'lost':
            self.leave("CARRIER LOST")
        else:
            self.leave()
        self.audio.play_menu_audio()

    def start_game(self, config, tutorial=False):
        scene = MainScene(self.screen, self.audio, self.session.world, config, self.draw_ui, self.binds)
        lesson = Tutorial(self.audio, self.draw_ui, self.session, scene, self.binds) if tutorial else None
        self.play_screen = PlayScreen(self.session, self.draw_ui, self.audio, scene, lesson)
        self.active = self.play_screen

    def leave(self, status=""):
        self.play_screen = None
        self.session.leave(status)
        self.active = self.menu_screen
