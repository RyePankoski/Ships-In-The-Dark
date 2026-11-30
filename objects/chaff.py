import math
import random

from objects.base import WorldObject
from config.constants import CHAFF_LIFETIME

PUFF_DOTS = 12
PUFF_MIN_SPEED = 40   # world units per second each dot is thrown outward
PUFF_MAX_SPEED = 90
PUFF_DAMPING = 1.0    # how fast the dots slow down: they travel about speed / damping in total


class Chaff(WorldObject):
    kind = 'chaff'

    def __init__(self, pox_x, pos_y, dir_x, dir_y, speed):
        self.pos_x = pox_x
        self.pos_y = pos_y
        self.dir_x = dir_x
        self.dir_y = dir_y

        self.dir_x += random.uniform(-0.2, 0.2)
        self.dir_y += random.uniform(-0.2, 0.2)

        self.alive = True
        self.lifetime = 0
        # Each dot starts at the release point and is thrown outward in its own direction.
        self.puff = []

        for _ in range(PUFF_DOTS):
            angle = random.uniform(0, 2 * math.pi)
            puff_speed = random.uniform(PUFF_MIN_SPEED, PUFF_MAX_SPEED)
            self.puff.append({'x': 0.0, 'y': 0.0, 'vx': math.cos(angle) * puff_speed, 'vy': math.sin(angle) * puff_speed})
        self.max_lifetime = CHAFF_LIFETIME

        self.vel_x = dir_x * speed
        self.vel_y = dir_y * speed

        pass

    def run_chaff(self, dt):


        # Chaff will look cooler if it ballons out behind the player.
        drag = 0.95
        self.pos_x += (self.vel_x * dt) * drag
        self.pos_y += (self.vel_y * dt) * drag

        damping = math.exp(-PUFF_DAMPING * dt)
        for dot in self.puff:
            dot['x'] += dot['vx'] * dt
            dot['y'] += dot['vy'] * dt
            dot['vx'] *= damping
            dot['vy'] *= damping

        self.lifetime += dt
        if self.lifetime > CHAFF_LIFETIME:
            self.alive = False
