from config.constants import *
from objects.deployables.weapons.launchers.bullet_launcher import BulletLauncher
from objects.deployables.weapons.launchers.missile_launcher import MissileLauncher
from objects.deployables.weapons.launchers.rocket_launcher import RocketLauncher
from objects.ships.ship import Ship


class Dirge(Ship):
    ship_class = 'dirge'
    max_health = SHIP_MAX_HEALTH * 2.6
    max_fuel = SHIP_MAX_FUEL * 3
    max_decoys = TOTAL_DECOYS * 3
    max_chaff = int(TOTAL_CHAFF * 3)

    max_speed = SHIP_MAX_SPEED / 3
    thrust = max_speed / 2

    radar_cross_section = RADAR_CROSS_SECTION * 3
    throttled_speed = max_speed
    ship_rotate_rate = SHIP_ROTATE_RATE / 3

    launchers = (
        (MissileLauncher, int(TOTAL_MISSILES * 3), MISSILE_COOLDOWN - 3),
        (RocketLauncher, TOTAL_ROCKETS * 10, 0.2),
        (BulletLauncher, 2000, 0.001)
    )
