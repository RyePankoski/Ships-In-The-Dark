import math

from config.constants import *
from objects.base import WorldObject
from utility.timer import Timer


class Rocket(WorldObject):
    kind = 'rocket'
    thrust = ROCKET_THRUST
    max_speed = ROCKET_MAX_SPEED
    fuel = ROCKET_FUEL
    use_rate = ROCKET_FUEL_USE_RATE
    radar_cross_section = 15
    damage = 21

    def __init__(self, x, y, vel_x, vel_y, heading, player_id=None):
        self.pos_x = x
        self.pos_y = y
        self.vel_x = vel_x
        self.vel_y = vel_y
        self.heading = heading
        rad = math.radians(heading)
        self.dir_x = -math.sin(rad)
        self.dir_y = -math.cos(rad)
        self.alive = True
        self.player_id = player_id
        self.painted = False
        self.speed = None
        self.health = 10


        self.wait = Timer()
        self.wait.start(0.3)

    def run(self, dt):
        self.wait.update(dt)
        if self.wait.is_running():
            self.fuel = 0
            return
        else:
            self.fuel = ROCKET_FUEL


        self.propel(dt)
        self.move(dt)

    def propel(self, dt):
        if self.fuel > 0:
            self.vel_x += self.dir_x * self.thrust * dt
            self.vel_y += self.dir_y * self.thrust * dt
            speed = math.hypot(self.vel_x, self.vel_y)
            if speed > self.max_speed:
                scale = self.max_speed / speed
                self.vel_x *= scale
                self.vel_y *= scale
            self.fuel -= self.use_rate * dt

    def move(self, dt):
        self.pos_x += self.vel_x * dt
        self.pos_y += self.vel_y * dt


    @property
    def center(self):
        return self.pos_x, self.pos_y
