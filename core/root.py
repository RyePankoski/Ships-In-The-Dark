import pygame

from asset_handlers import fonts
from config.keybinds import Keybinds
from utility.input import key_pressed
from asset_handlers.crt import crt
from .client import Client
from asset_handlers.draw_ui import DrawUI
from asset_handlers.audio_manager import AudioManager

SPLASH_SCREEN_DURATION = 5


class Root:
    def __init__(self, screen):
        self.screen = screen
        self.binds = Keybinds()
        self.draw = DrawUI(screen, self.binds)
        self.audio = AudioManager()
        self.client = Client(self.screen, self.draw, self.audio, self.binds)
        self.splashing = False
        self.ergot_eye = False
        self.ergot_timer = 0
        self.splash_screen_timer = 0
        self.crt_frame = 2

    @property
    def exit_requested(self):
        return self.client.exit_requested

    def run_root(self, dt, events=(), fps=0.0):

        self.screen.fill((0, 0, 0))

        if self.ergot_eye:
            self.ergot(dt)
        elif self.splashing:
            self.splash(dt, events)
        else:
            self.client.run_client(dt, events)

        self.fps_counter(fps)
        crt.apply(self.screen)

        pygame.display.flip()

    def fps_counter(self, fps):
        label = fonts.font(20).render(f"{fps:.0f} FPS", True, (255, 255, 0), (0, 0, 0))
        self.screen.blit(label, (10, 10))

    def ergot(self, dt):
        self.ergot_timer += dt

        if self.ergot_timer > 5:
            self.ergot_eye = False
            self.splashing = True

        self.draw.draw_ergot_splash()

    def splash(self, dt, events=()):
        self.splash_screen_timer += dt

        if self.splash_screen_timer > SPLASH_SCREEN_DURATION:
            if key_pressed(events, pygame.K_RETURN):
                self.splashing = False
                self.audio.play_sfx('keyboard_clack')

        self.draw.draw_splash_screen(self.splashing, self.splash_screen_timer)
