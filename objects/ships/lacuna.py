from objects.deployables.weapons.launchers.missile_launcher import MissileLauncher
from objects.deployables.weapons.launchers.rocket_launcher import RocketLauncher
from objects.ships.ship import Ship
from config.constants import *


class Lacuna(Ship):
    ship_class = 'lacuna'

    max_health = SHIP_MAX_HEALTH * 0.7

    max_fuel = SHIP_MAX_FUEL * 2
    max_decoys = TOTAL_DECOYS * 2
    max_chaff = int(TOTAL_CHAFF / 2)

    max_speed = SHIP_MAX_SPEED / 1.5
    thrust = max_speed / 2.2

    radar_cross_section = RADAR_CROSS_SECTION / 5
    throttled_speed = max_speed / 2
    ship_rotate_rate = SHIP_ROTATE_RATE / 1.2

    launchers = (
        (MissileLauncher, int(TOTAL_MISSILES - 6), MISSILE_COOLDOWN + 1),
        (RocketLauncher, 3, 1.2),
    )
