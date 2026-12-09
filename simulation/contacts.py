import math


class Contacts:
    def __init__(self, world):
        self.world = world

    def _lists(self):
        return self.world.ships, self.world.derelicts

    def _grids(self):
        return self.world.asteroids, self.world.drones, self.world.pirates, self.world.decoys, self.world.missiles, self.world.rockets

    def all(self, exclude=None):
        """Every contact. `exclude` is usually your own ship."""
        for group in self._lists():
            for obj in group:
                if obj is not exclude:
                    yield obj
        for grid in self._grids():
            yield from grid

    def within(self, x, y, radius, exclude=None):
        """Contacts whose center is closer than `radius` to (x, y)."""
        for obj in self.all(exclude):
            ox, oy = obj.center
            if math.hypot(ox - x, oy - y) < radius:
                yield obj

    def near(self, x, y, cell_reach=0, exclude=None):
        for group in self._lists():
            for obj in group:
                if obj is not exclude:
                    yield obj
        for grid in self._grids():
            yield from grid.near(x, y, cell_reach)

    def find(self, net_id):
        for obj in self.all():
            if obj.net_id == net_id:
                return obj
        return None

    def clear_painted(self, exclude=None):
        for obj in self.all(exclude):
            obj.painted = False
