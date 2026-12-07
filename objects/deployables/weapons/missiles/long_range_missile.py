from config.constants import MISSILE_FUEL, MISSILE_MAX_SPEED
from objects.deployables.weapons.missiles.missile import Missile


class LongRangeMissile(Missile):
    missile_class = 'long_range'
    fuel = MISSILE_FUEL * 2
    max_speed = MISSILE_MAX_SPEED * 1.5
    radar_cross_section = 40

