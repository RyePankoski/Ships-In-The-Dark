import math

import pygame

from instruments.instrument import Instrument
from config.constants import JAMMING_RANGE, HALF_WIDTH


class Jammer(Instrument):
    # Which ships get jammed is worked out in simulation/world.py (_update_jammed) from the
    # on/angle this sends each tick, so the server and single player agree.

    def __init__(self, shared_references):
        super().__init__(shared_references)
        self.on = False
        self.angle = 0.0

    def aim_at_mouse(self, ui):
        if not self.on or not pygame.mouse.get_focused() or not pygame.mouse.get_pressed()[2]:
            return
        pos = pygame.mouse.get_pos()
        if ui.buttons.is_over_button(pos):
            return
        # The camera keeps our ship in the middle of the screen
        width, height = ui.view_size()
        dx, dy = pos[0] - width / 2, pos[1] - height / 2
        if dx == 0 and dy == 0:
            return
        self.angle = math.degrees(math.atan2(-dy, dx)) % 360
        self.angle -= 90

    def toggle(self):
        self.on = not self.on

    def console_buttons(self):
        return [("JAMMER", 'toggle_jammer', dict(key="L-ALT", lit=self.on, enabled=not self.ship.jammer_fuel_low(),
                                                 sub="NARROW INTERFERENCE CONE"))]

    def draw_panel(self, ui):
        ui.draw_jammer_panel(self.on, self.angle, HALF_WIDTH, JAMMING_RANGE, blocked=self.ship.jammer_fuel_low())
        if self.on:
            ui.draw_jammer_cone(self.angle, HALF_WIDTH, JAMMING_RANGE)

    def draw_overlay(self, ui, camera_x, camera_y):
        if self.on:
            ui.draw_jammer_window(self.ship.center, self.angle, HALF_WIDTH, JAMMING_RANGE, camera_x, camera_y)
