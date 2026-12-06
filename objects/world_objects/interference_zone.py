from objects.base import WorldObject
from utility.geometry import squared_distance


class InterferenceZone(WorldObject):
    def __init__(self, x, y):
        self.pos_x = x
        self.pos_y = y
        self.pos_y = y
        self.pos_y = y
        self.size = 1000

    def is_point_inside(self, point):
        if squared_distance(point, (self.pos_x, self.pos_y)) < self.size ** 2:
            return True
        else:
            return False


        # x, y = point
        # half = self.size / 2
        #
        # if x < self.pos_x - half:
        #     return False
        # if x > self.pos_x + half:
        #     return False
        # if y < self.pos_y - half:
        #     return False
        # if y > self.pos_y + half:
        #     return False
        #
        # return True
