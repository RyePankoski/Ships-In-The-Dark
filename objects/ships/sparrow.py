from objects.ships.ship import Ship
from config.constants import *


class Sparrow(Ship):
    ship_class = 'sparrow'
    max_fuel = SHIP_MAX_FUEL / 2
    max_speed = SHIP_MAX_SPEED * 3
    max_decoys = TOTAL_DECOYS - 2
    max_missiles = TOTAL_MISSILES - 8
    max_chaff = TOTAL_CHAFF - 80
    max_health = SHIP_MAX_HEALTH / 3
    thrust = SHIP_THRUST * 3
    radar_cross_section = RADAR_CROSS_SECTION / 2
