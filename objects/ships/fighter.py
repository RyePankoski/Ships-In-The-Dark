from config.constants import SHIP_MAX_SPEED, SHIP_TURN_RATE
from objects.ships.ship import Ship


class Fighter(Ship):
    ship_class = 'fighter'
    rocket_cooldown = 0.6
    max_speed = SHIP_MAX_SPEED * 1.3
    ship_turn_rate = SHIP_TURN_RATE

