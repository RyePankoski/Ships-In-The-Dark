import math
from config.constants import *
from objects.base import WorldObject
from utility.geometry import squared_distance


class Missile(WorldObject):
    kind = 'missile'
    missile_class = 'standard'
    fuel = MISSILE_FUEL
    max_speed = MISSILE_MAX_SPEED
    max_turn = math.radians(MISSILE_TURN_RATE)
    radar_cross_section = MISSILE_RADAR_CROSS_SECTION
    detonation_range = MISSILE_DETONATION_RANGE

    def __init__(self, x, y, vel_x, vel_y, target, owner):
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

        self.exploded_on_type = None
        self.exploded_on_player = False

        # Smoothed avoidance vector (eases toward the feeler's push instead of
        # snapping, so on/off transitions glide rather than jerk).
        self.avoid_x = 0.0
        self.avoid_y = 0.0
        self.health = 2

        self.fuse_timer = 0
        self.just_spawned = True

    def run(self, dt):

        if self.just_spawned:
            _, dx, dy = self.find_target_heading_and_deltas()
            distance = math.hypot(dx, dy)

            self.vel_x = dx / distance
            self.vel_y = dy / distance
            self.just_spawned = False

        self.move(dt)

        if self.fuel > 0:
            self.propel(dt)

        if self.target is not None and self.fuel > 0:
            self.steer(dt)
        else:
            self.fuse(dt)

    def fuse(self, dt):
        self.fuse_timer += dt

        if self.fuse_timer > 10:
            self.alive = False

    def find_target_heading_and_deltas(self):
        target_x, target_y = self.target.center
        dx = target_x - self.pos_x
        dy = target_y - self.pos_y
        desired_heading = math.atan2(dy, dx)
        return desired_heading, dx, dy

    def steer(self, dt):

        desired_heading, dx, dy, = self.find_target_heading_and_deltas()
        distance = math.hypot(dx, dy)

        # Seek: unit vector straight at the target
        if distance == 0:
            return

        current_heading = math.atan2(self.vel_y, self.vel_x)

        diff = desired_heading - current_heading
        if diff > math.pi:
            diff -= 2 * math.pi
        elif diff < -math.pi:
            diff += 2 * math.pi

        max_input = self.max_turn * dt

        if diff > max_input:
            diff = max_input
        elif diff < -max_input:
            diff = -max_input

        heading = current_heading + diff

        self.vel_x = self.speed * math.cos(heading)
        self.vel_y = self.speed * math.sin(heading)

    def move(self, dt):
        self.pos_x += self.vel_x * dt
        self.pos_y += self.vel_y * dt

        angle = math.atan2(self.vel_y, -self.vel_x)
        angle = math.degrees(angle) + 90
        self.heading = angle

    def propel(self, dt):
        self.speed += MISSILE_THRUST * dt
        if self.speed > self.max_speed:
            self.speed = self.max_speed
        self.fuel -= MISSILE_FUEL_USE_RATE * dt
