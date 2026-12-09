import random

import pygame
import pygame.constants

from objects.deployables.decoy import Decoy
from utility.timer import Timer
from config.tutorial_messages import build_steps


class Tutorial:
    def __init__(self, audio_manager, draw_ui, session, main_scene, binds):
        self.chimed = False
        self.audio = audio_manager
        self.draw = draw_ui
        self.session = session
        self.main_scene = main_scene
        self.text_timer = Timer()
        self.binds = binds
        self.steps = build_steps(binds)

        # Temp construct for debugging
        self.index = 15
        self.hide_unrevealed_panels()

        self.satisfied_inputs = {}
        self.required_inputs = []
        self.actions = []

        self.decoy_spawned = False

        self.splash = True

        if self.splash:
            self.audio.play_sfx('tutorial_splash')

    def run_tutorial(self, events, dt):
        if self.splash:
            if self.draw.draw_tutorial_splash(dt):
                self.splash = False
                return

        if self.steps[self.index][3] == 'menu':
            self.main_scene.outcome = 'menu'
            return

        self.main_scene.hud_hidden -= self.steps[self.index][2]
        self.apply_step_effects()
        self.check_current_step(events, dt)
        self.draw.draw_viewport_banner(self.steps[self.index][0], font_size=30)
        self.oob()

    def check_current_step(self, events, dt):
        required_inputs = self.steps[self.index][1]

        if required_inputs is None:
            self.timed_messages(dt)
        elif not self.satisfied_inputs:
            self.satisfied_inputs = {key: False for key in required_inputs}

        if self.satisfied_inputs:
            for event in events:
                if event.type == pygame.KEYDOWN and event.key in self.satisfied_inputs:
                    self.satisfied_inputs[event.key] = True

            if all(self.satisfied_inputs.values()):
                self.index += 1
                self.audio.play_sfx('tutorial_proceed')
                self.satisfied_inputs = {}
                print(self.index)

    def timed_messages(self, dt):
        if self.text_timer.is_running() is False:
            self.text_timer.start(3.5)

        if self.text_timer.update(dt):
            self.index += 1
            self.audio.play_sfx('tutorial_proceed')

    # Hides every panel that some step reveals, then re-reveals those from steps already passed.
    def hide_unrevealed_panels(self):
        self.main_scene.hud_hidden = set()
        for _, _, reveals, _ in self.steps:
            self.main_scene.hud_hidden |= reveals

        for _, _, reveals, _ in self.steps[:self.index]:
            self.main_scene.hud_hidden -= reveals

    def apply_step_effects(self):
        if self.steps[self.index][3] == 'spawn_decoy':
            if not self.decoy_spawned:
                self.decoy_spawned = True
                x = random.randint(-30, 30)
                y = random.randint(-30, 30)

                n, m = self.main_scene.player_ship.rect.center

                x += n
                y += m

                decoy = Decoy(self.main_scene.player_ship.rect.center[0], self.main_scene.player_ship.rect.center[1], 1, 0, 20,
                              self.main_scene.player_ship.player_id)
                decoy.net_id = self.main_scene.world.new_id()
                self.main_scene.world.decoys.add_to_grid(decoy)

        if self.steps[self.index][3] == 'spawn_asteroid':
            self.main_scene.world.add_asteroid(self.main_scene.world.width / 2, self.main_scene.world.height / 2, random.Random(self.main_scene.world.seed))
            self.main_scene.player_ship.pos_x, self.main_scene.player_ship.pos_y = self.main_scene.world.width / 2 + 100, self.main_scene.world.height / 2 + 100

        if self.steps[self.index][3] == 'set_low_fuel':
            self.main_scene.player_ship.fuel = 20
        if self.steps[self.index][3] == 'set_fuel_half':
            self.main_scene.player_ship.fuel = 200
        if self.steps[self.index][3] == 'set_fuel_normal':
            self.main_scene.player_ship.fuel = 500
        if self.steps[self.index][3] == 'show_certificate':
            self.draw.draw_certificate("New Hire")
            if not self.chimed:
                self.audio.play_sfx('tutorial_complete')
                self.chimed = True

    def oob(self):
        if (self.main_scene.player_ship.rect.center[0] > self.main_scene.world.width
                or self.main_scene.player_ship.rect.center[0] < 0
                or self.main_scene.player_ship.rect.center[1] > self.main_scene.world.height
                or self.main_scene.player_ship.rect.center[1] < 0):
            (self.main_scene.player_ship.pos_x, self.main_scene.player_ship.pos_y) = (self.main_scene.world.width / 2, self.main_scene.world.height / 2)


