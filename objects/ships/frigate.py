from objects.ships.ship import Ship
from config.constants import *


class Frigate(Ship):
    ship_class = 'frigate'

    max_fuel = SHIP_MAX_FUEL * 2
    max_speed = SHIP_MAX_SPEED / 2
    max_decoys = TOTAL_DECOYS * 2
    max_missiles = TOTAL_MISSILES * 2
    max_chaff = TOTAL_CHAFF * 2
    max_health = SHIP_MAX_HEALTH * 1.5
    radar_cross_section = RADAR_CROSS_SECTION * 2
