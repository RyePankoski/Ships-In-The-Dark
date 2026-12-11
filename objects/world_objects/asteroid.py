import math
import random

from config.constants import *


def make_outline(x, y, size):
    # The shape is seeded from the rock's position (not the world rng), so every
    # client draws the same rock without it being sent, and world generation
    # order is untouched. Radii stay close to `size` so the circular collision
    # still matches what the player sees.
    rng = random.Random(f"{x},{y}")
    count = rng.randint(9, 13)
    step = 2 * math.pi / count
    outline = []
    for i in range(count):
        angle = i * step + rng.uniform(-0.3, 0.3) * step
        radius = size * rng.uniform(0.78, 1.05)
        outline.append((math.cos(angle) * radius, math.sin(angle) * radius))
    return outline


from objects.base import WorldObject


class Asteroid(WorldObject):
    kind = 'asteroid'

    def __init__(self, x, y, size, rng=random):
        self.pos_x = x
        self.pos_y = y
        self.size = size
        self.outline = make_outline(x, y, size)
        self.painted = False
        self.radar_cross_section = self.size
        self.id_for_ui = None

        self.alive = True
        self.health = 100
        self.material = 'rocky'

        # rng is the world's seeded generator, so every client rolls the same material
        # chance = rng.uniform(0, 1)
        #
        # metallic_chance = 0.1
        # semi_metallic_chance = 0.15
        # icy_chance = 0.20
        #
        # if chance < metallic_chance:
        #     self.material = 'metallic'
        # elif metallic_chance < chance < semi_metallic_chance:
        #     self.material = 'semi-metallic'
        # elif semi_metallic_chance < chance < icy_chance:
        #     self.material = 'icy'
        # else:
        #     self.material = 'rocky'
        #
        # self.kind = 'asteroid'
