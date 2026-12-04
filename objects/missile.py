import math

from objects.asteroid import Asteroid
from config.constants import *

from objects.base import WorldObject
from objects.ship import Ship
from simulation.settings import WorldSettings
from utility.geometry import squared_distance


class Missile(WorldObject):
    kind = 'missile'

    def __init__(self, x, y, vel_x, vel_y, target, owner):
        self.fuel = MISSILE_FUEL
        self.pos_x = x
        self.pos_y = y
        self.speed = 0
        self.vel_x = vel_x
        self.vel_y = vel_y

        self.target = target
        self.owner = owner  # player_id of whoever fired it

        self.heading = 0
        self.alive = True
        self.reached_target = False
        self.radar_cross_section = 30

        self.exploded_on_type = None
        self.exploded_on_player = False

        # Smoothed avoidance vector (eases toward the feeler's push instead of
        # snapping, so on/off transitions glide rather than jerk).
        self.avoid_x = 0.0
        self.avoid_y = 0.0

        self.fuse_timer = 0

    def run(self, dt, asteroids, authoritative=True):
        # authoritative=False is a client guessing between snapshots: it flies the
        # same way but never decides a hit (the server does, and tells us)
        self.move(dt)
        if authoritative:
            self.collide(asteroids)

        if self.fuel > 0:
            self.propel(dt)

        if self.target is not None and self.fuel > 0:
            self.steer()
        else:
            self.fuse(dt)

    def fuse(self, dt):
        self.fuse_timer += dt

        if self.fuse_timer > 10:
            self.alive = False

    def steer(self):
        target_x, target_y = self.target.center
        dx = target_x - self.pos_x
        dy = target_y - self.pos_y

        distance = math.hypot(dx, dy)

        # Seek: unit vector straight at the target
        tx, ty = dx / distance, dy / distance
        d = math.hypot(tx, ty) or 1.0

        self.vel_x = (tx / d) * self.speed
        self.vel_y = (ty / d) * self.speed

    def collide(self, asteroids):
        for asteroid in asteroids:
            if squared_distance(self.center, asteroid.center) < asteroid.size ** 2:
                self.alive = False

    def move(self, dt):
        self.pos_x += self.vel_x * dt
        self.pos_y += self.vel_y * dt

        angle = math.atan2(self.vel_y, -self.vel_x)
        angle = math.degrees(angle) + 90
        self.heading = angle

    def propel(self, dt):
        self.speed += MISSILE_THRUST * dt
        if self.speed > MISSILE_MAX_SPEED:
            self.speed = MISSILE_MAX_SPEED
        self.fuel -= MISSILE_FUEL_USE_RATE * dt
