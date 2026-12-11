from objects.deployables.weapons.launchers.missile_launcher import MissileLauncher
from objects.deployables.weapons.launchers.rocket_launcher import RocketLauncher
from objects.ships.ship import Ship
from config.constants import *


class Prowler(Ship):
    ship_class = 'prowler'

    max_health = SHIP_MAX_HEALTH * 1.6

    max_fuel = SHIP_MAX_FUEL * 2
    max_decoys = TOTAL_DECOYS * 2
    max_chaff = int(TOTAL_CHAFF * 2)

    max_speed = SHIP_MAX_SPEED / 1.5
    thrust = max_speed / 2.5

    radar_cross_section = RADAR_CROSS_SECTION * 2
    throttled_speed = max_speed / 1.2
    ship_rotate_rate = SHIP_ROTATE_RATE / 2

    launchers = (
        (MissileLauncher, int(TOTAL_MISSILES * 2), MISSILE_COOLDOWN),
        (RocketLauncher, TOTAL_ROCKETS * 3, 0.3),
    )
