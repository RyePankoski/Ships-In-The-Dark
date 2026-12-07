from objects.ships.ship import Ship
from config.constants import *


class Interceptor(Ship):
    ship_class = 'interceptor'

    max_health = SHIP_MAX_HEALTH / 1.5
    max_fuel = SHIP_MAX_FUEL / 1.5
    max_decoys = TOTAL_DECOYS - 1
    max_missiles = int(TOTAL_MISSILES / 2)
    max_chaff = int(TOTAL_CHAFF / 2)
    max_speed = SHIP_MAX_SPEED * 1.8
    thrust = SHIP_THRUST * 2
    radar_cross_section = RADAR_CROSS_SECTION * 1.2
    missile_cooldown = MISSILE_COOLDOWN - 2
    throttled_speed = max_speed / 1.5
    max_rockets = int(TOTAL_ROCKETS / 2)
    rocket_cooldown = 0.3
    ship_turn_rate = SHIP_TURN_RATE * 1.5
