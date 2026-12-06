from objects.ships.ship import Ship
from config.constants import *


class Lacuna(Ship):
    ship_class = 'lacuna'
    max_fuel = SHIP_MAX_FUEL * 1.2
    max_speed = SHIP_MAX_SPEED / 1.2
    max_decoys = TOTAL_DECOYS + 2
    max_missiles = TOTAL_MISSILES - 5
    max_chaff = TOTAL_CHAFF + 20
    max_health = SHIP_MAX_HEALTH / 1.8
    thrust = SHIP_THRUST / 1.8
    radar_cross_section = RADAR_CROSS_SECTION / 5
