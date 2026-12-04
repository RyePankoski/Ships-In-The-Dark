import math
import random

from instruments.instrument import Instrument
from config.constants import CORRIDOR_WIDTH, CORRIDOR_DEPTH
from utility.geometry import in_sector, world_to_view
from utility.timer import Timer

# Contacts the DFS reports when moving: enemy ships and their decoys, nothing else
REPORTED_KINDS = ('ship', 'decoy')
# The reported range is off by up to this fraction of the true range, either way
RANGE_ERROR = 0.4


class DeepFieldScan(Instrument):
    """Long, narrow-ish cone in one of eight directions. Slow to point, hears everything in it."""

    # The sound played while we are being swept. None until one is added: put its name
    # in audio_manager's sound list (or use an existing one, e.g. 'dfs_scan_warning').

    def __init__(self, shared_references):
        super().__init__(shared_references)
        self.on = False
        self.direction_index = 0  # 0-7 representing 0°, 45°, 90°, etc.
        self.directions = [0, 45, 90, 135, 180, 225, 270, 315]
        self.corridor_width = CORRIDOR_WIDTH
        self.corridor_depth = CORRIDOR_DEPTH

        # Last scan's result: has_result once a scan has run, reported_range is the
        # (fuzzed) distance to the nearest mover, or None if nothing moved
        self.has_result = False
        self.reported_range = None
        self.turn_sound = Timer(0.2)  # how long the turning sound lasts after a turn
        self.dir_change_timer = Timer()

    # --- Instrument ---------------------------------------------------------
    def update(self, dt, held_button):
        if self.on:
            if self.dir_change_timer.is_running():
                if self.dir_change_timer.update(dt):
                    self.turn(1)
                    self.scan()
            else:
                self.dir_change_timer.start(0.4)

    def mark_scanned(self):
        self.shared_references.sfx('dfs_scanned_warning', force=True)

    def toggle(self):
        if self.ship.dfs_fuel_low():
            return
        self.on = not self.on
        self.shared_references.sfx('dfs_toggle')
        self.clear_result()

    def clear_result(self):
        self.has_result = False
        self.reported_range = None

    def scan(self):
        if self.on:
            in_sweep = self.contacts_in_sweep()
            self.reported_range = self.nearest_mover_range(in_sweep)
            self.has_result = True
            # Ships caught in the sweep are told they were scanned (the world routes it to them)
            ships = [getattr(c, 'player_id', None) for _, c in in_sweep if c.kind == 'ship']
            ships = [pid for pid in ships if pid is not None]
            if ships:
                self.shared_references.outbox.append({'type': 'dfs_scan', 'targets': ships})

    def turn(self, step):
        if self.on:
            self.direction_index = (self.direction_index + step) % 8
            self.turn_sound.start()
            self.clear_result()

    def draw_panel(self, ui):
        ui.draw_deep_field_panel(self.has_result, self.reported_range, self.direction_index, self.on,
                                 jammed=self.ship.jammed, blocked=self.ship.dfs_fuel_low())

    def draw_overlay(self, ui, camera_x, camera_y):
        if not self.on:
            return
        centre = world_to_view(*self.ship.center, camera_x, camera_y)
        ui.draw_dfs_octagon(centre, self.moving_sides())

    def moving_sides(self):
        """The octagon sides (0-7, side i faces 45 * i degrees) that have a moving contact
        within scanner reach on their side. Each contact lights only the side nearest its bearing."""
        player_x, player_y = self.ship.center
        sides = set()
        for contact in self.contacts.within(player_x, player_y, CORRIDOR_DEPTH, exclude=self.ship):
            if contact.moving:
                cx, cy = contact.center
                angle = math.degrees(math.atan2(cy - player_y, cx - player_x))
                sides.add(round(angle / 45) % 8)
        return sides

    # --- The scan -----------------------------------------------------------
    def contacts_in_sweep(self):
        """(distance, contact) for everything in the pointed sector, nearest first."""
        direction_deg = self.directions[self.direction_index]
        player_x, player_y = self.ship.center
        # cardinals scan a half-plane, diagonals a quadrant
        half_width = 90 if direction_deg % 90 == 0 else 45
        found = [(math.dist((player_x, player_y), c.center), c)
                 for c in self.contacts.all(exclude=self.ship)
                 if in_sector(player_x, player_y, direction_deg, c.center, half_width)]
        return sorted(found, key=lambda f: f[0])

    @staticmethod
    def nearest_mover_range(in_sweep):
        """The distance to the nearest moving enemy or decoy, off by up to RANGE_ERROR
        either way. None if nothing of that sort is moving."""
        for distance, contact in in_sweep:
            if contact.kind in REPORTED_KINDS and contact.moving:
                if not contact.alive:
                    return None
                return distance * (1 + random.uniform(-RANGE_ERROR, RANGE_ERROR))
        return None
