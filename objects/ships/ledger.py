from config.constants import *
from objects.deployables.weapons.launchers.bullet_launcher import BulletLauncher
from objects.deployables.weapons.launchers.missile_launcher import MissileLauncher
from objects.deployables.weapons.launchers.rocket_launcher import RocketLauncher
from objects.ships.ship import Ship


class Ledger(Ship):
    ship_class = 'ledger'

    max_speed = SHIP_MAX_SPEED * 1.3
    thrust = max_speed / 2

    max_health = SHIP_MAX_HEALTH * 1.1
    ship_rotate_rate = SHIP_ROTATE_RATE

    launchers = (
        (MissileLauncher, 10, 2),
        (RocketLauncher, 10, 0.5),
        (BulletLauncher, 100, 0.14)
    )
