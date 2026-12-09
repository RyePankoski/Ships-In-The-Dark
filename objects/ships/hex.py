from objects.deployables.weapons.launchers.missile_launcher import MissileLauncher
from objects.deployables.weapons.launchers.rocket_launcher import RocketLauncher
from objects.ships.ship import Ship
from config.constants import *


class Hex(Ship):
    ship_class = 'hex'

    max_health = int(SHIP_MAX_HEALTH * 0.6)

    max_fuel = int(SHIP_MAX_FUEL / 1.5)
    max_decoys = int(TOTAL_DECOYS - 1)
    max_chaff = int(TOTAL_CHAFF / 2)

    max_speed = int(SHIP_MAX_SPEED * 1.8)
    thrust = int(max_speed / 1.5)

    radar_cross_section = int(RADAR_CROSS_SECTION * 1.2)
    throttled_speed = int(max_speed / 1.5)
    ship_rotate_rate = int(SHIP_ROTATE_RATE * 1.5)

    launchers = (
        (MissileLauncher, int(TOTAL_MISSILES / 2), int(MISSILE_COOLDOWN - 2)),
        (RocketLauncher, int(TOTAL_ROCKETS / 2), 0.3),
    )
