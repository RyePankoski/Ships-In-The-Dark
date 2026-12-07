from objects.ships.ship import Ship
from config.constants import *


class Sparrow(Ship):
    ship_class = 'sparrow'

    max_health = SHIP_MAX_HEALTH / 3
    max_fuel = SHIP_MAX_FUEL / 3
    max_decoys = TOTAL_DECOYS - 2
    max_missiles = int(TOTAL_MISSILES - 7)
    max_chaff = int(TOTAL_CHAFF / 3)
    max_speed = SHIP_MAX_SPEED * 3
    thrust = SHIP_THRUST * 3
    radar_cross_section = RADAR_CROSS_SECTION * 1.5
    missile_cooldown = MISSILE_COOLDOWN / 2
    throttled_speed = max_speed / 3
    max_rockets = int(TOTAL_ROCKETS / 5)
    rocket_cooldown = 0.5
    ship_turn_rate = SHIP_TURN_RATE * 2
