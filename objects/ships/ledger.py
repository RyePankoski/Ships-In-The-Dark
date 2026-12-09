from config.constants import *
from objects.ships.ship import Ship


class Ledger(Ship):
    ship_class = 'ledger'
    rocket_cooldown = 0.6

    max_speed = SHIP_MAX_SPEED * 1.2
    thrust = max_speed / 2
    missile_cooldown = MISSILE_COOLDOWN - 1

    max_health = SHIP_MAX_HEALTH * 1.1
    ship_rotate_rate = SHIP_ROTATE_RATE
