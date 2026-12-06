import pygame

from config.constants import VIEW_ZOOM
from objects.base import WorldObject
from utility.geometry import squared_distance
from utility.paths import asset_dir


class Derelict(WorldObject):
    kind = 'derelict'
    material = 'advanced_composite_type_p'

    def __init__(self, x, y, angle):
        self.pos_x = x
        self.pos_y = y
        self.angle = angle
        self.open = True

        self.radar_cross_section = 500

        # Scaled the same way the drawer scales it, then turned to match. The mask is the opaque pixels of that image.
        if self.open:
            sprite = pygame.transform.rotozoom(pygame.image.load(str(asset_dir() / "pngs" / "world" / "derelict_open.png")), 0, VIEW_ZOOM)
        else:
            sprite = pygame.transform.rotozoom(pygame.image.load(str(asset_dir() / "pngs" / "world" / "derelict.png")), 0, VIEW_ZOOM)
        self.image = pygame.transform.rotate(sprite, angle)
        self.mask = pygame.mask.from_surface(self.image)

    def near_core(self, pos):
        return squared_distance(pos, (self.pos_x, self.pos_y)) < 25 ** 2

    # True if the world point (x, y) lands on an opaque pixel of the hull.
    # The image is centred on pos_x, pos_y and is VIEW_ZOOM pixels per world unit.
    def hits_point(self, x, y):
        px = int((x - self.pos_x) * VIEW_ZOOM + self.image.get_width() / 2)
        py = int((y - self.pos_y) * VIEW_ZOOM + self.image.get_height() / 2)
        if not (0 <= px < self.image.get_width() and 0 <= py < self.image.get_height()):
            return False
        return self.mask.get_at((px, py)) == 1
