from objects.deployables.weapons.launchers.bullet_launcher import BulletLauncher
from objects.deployables.weapons.launchers.missile_launcher import MissileLauncher
from objects.deployables.weapons.launchers.rocket_launcher import RocketLauncher
from objects.ships.ship import Ship
from config.constants import *


class Sparrow(Ship):
    ship_class = 'sparrow'
    # Turn rate is 28 degrees/s

    max_health = SHIP_MAX_HEALTH / 2.5

    max_fuel = SHIP_MAX_FUEL / 3
    max_decoys = TOTAL_DECOYS - 2
    max_chaff = int(TOTAL_CHAFF / 3)

    max_speed = SHIP_MAX_SPEED * 2.8
    thrust = max_speed / 1.2

    radar_cross_section = RADAR_CROSS_SECTION * 1.5
    throttled_speed = max_speed / 3
    ship_rotate_rate = SHIP_ROTATE_RATE * 2.5

    has_dfs = False
    has_blink = False
    has_cloaking = False

    launchers = (
        (MissileLauncher, int(TOTAL_MISSILES - 7), MISSILE_COOLDOWN - 3),
        (BulletLauncher, 200, 0.04)
    )
