from config.constants import *
import math

from objects.deployables.weapons.rockets.rocket import Rocket


class Bullet(Rocket):
    kind = 'bullet'
    fuel = 0
    damage = 2

    def __init__(self, x, y, vel_x, vel_y, heading, player_id=None):
        super().__init__(x, y, 0, 0, heading, player_id)
        self.launch_speed = 2000
        self.vel_x = self.dir_x * self.launch_speed
        self.vel_y = self.dir_y * self.launch_speed
        self.health = 1

    def run(self, dt):
        self.move(dt)

    def move(self, dt):
        self.pos_x += self.vel_x * dt
        self.pos_y += self.vel_y * dt
