from objects.ships.ship import Ship
from config.constants import *


class Interceptor(Ship):
    ship_class = 'interceptor'
    max_fuel = SHIP_MAX_FUEL / 0.8
    max_speed = SHIP_MAX_SPEED * 2
    max_decoys = TOTAL_DECOYS - 1
    max_missiles = TOTAL_MISSILES - 4
    max_chaff = TOTAL_CHAFF - 50
    max_health = SHIP_MAX_HEALTH / 2
    thrust = SHIP_THRUST * 2
    radar_cross_section = RADAR_CROSS_SECTION / 1.8
