from objects.ships.ship import Ship
from config.constants import *


class Frigate(Ship):
    ship_class = 'frigate'

    max_health = SHIP_MAX_HEALTH * 2
    max_fuel = SHIP_MAX_FUEL * 2
    max_decoys = TOTAL_DECOYS * 2
    max_missiles = int(TOTAL_MISSILES * 2)
    max_chaff = int(TOTAL_CHAFF * 2)
    max_speed = SHIP_MAX_SPEED
    thrust = SHIP_THRUST / 1.5
    radar_cross_section = RADAR_CROSS_SECTION * 2
    missile_cooldown = MISSILE_COOLDOWN + 2
    throttled_speed = max_speed / 1.2
    max_rockets = TOTAL_ROCKETS * 3
    rocket_cooldown = 0.3
    ship_turn_rate = SHIP_TURN_RATE / 2
