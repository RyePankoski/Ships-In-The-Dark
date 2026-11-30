import math

from instruments.instrument import Instrument
from config.constants import MINING_RANGE, MINING_YIELD
from objects.ship import Ship
from utility.geometry import squared_distance


class MiningLaser(Instrument):
    """Switch the mining laser on near an asteroid and it burns the nearest one in range.
    No laser paint needed. The switch lives on the server: this sends 'mine' and 'mine_off' and shows whatever the ship says (see
    simulation/world.py: _start_mining, _step_mining). It also draws the beam."""

    @property
    def on(self):
        return self.ship.mining_on

    # --- Instrument ---------------------------------------------------------
    def toggle(self):
        if self.on:
            self.shared_references.outbox.append({'type': 'mine_off'})
        else:
            mineable_object = self._nearest_mineable_object()
            if mineable_object is None:
                self.shared_references.sfx('cancel')
                return
            self.shared_references.outbox.append({'type': 'mine', 'target': mineable_object.net_id})

    def console_buttons(self):
        return [("MINING LASER", 'toggle_mining', dict(key="1", lit=self.on, sub="CUT ASTEROIDS FOR ORE"))]

    def status_line(self):
        if not self.on:
            return "MINING LASER [OFF]", False
        if self.ship.mining_target is None:
            return "MINING LASER [STANDBY]", True
        return f"MINING LASER [{self.ship.mining_progress * 100:.0f}%]", True

    def draw_overlay(self, ui, camera_x, camera_y):
        if not self.ship.mining_on or self.ship.mining_target is None:
            return
        rock = self.world.find(self.ship.mining_target)
        if rock is not None:
            ui.draw_mining_beam(self.ship, rock, self.ship.mining_progress, camera_x, camera_y)

    # --- Designation --------------------------------------------------------
    def _nearest_mineable_object(self):
        cx, cy = self.ship.center
        candidates = [obj for obj in self.contacts.within(cx, cy, MINING_RANGE, exclude=self.ship)
                      if (obj.kind == 'asteroid' and obj.alive and obj.material in MINING_YIELD)
                      or (obj.kind == 'ship' and not obj.alive and obj.wreckage_alive)]



        nearest = None
        nearest_distance = None
        for candidate in candidates:
            distance = squared_distance((cx, cy), candidate.center)
            if nearest_distance is None or distance < nearest_distance:
                nearest = candidate
                nearest_distance = distance

        return nearest
