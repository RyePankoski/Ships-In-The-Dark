from objects.deployables.weapons.launchers.bullet_launcher import BulletLauncher
from objects.ships.ship import Ship
from config.constants import *


class Lurker(Ship):
    ship_class = 'lurker'
    max_health = SHIP_MAX_HEALTH * 1.6
    max_fuel = SHIP_MAX_FUEL / 1.5
    max_decoys = int(TOTAL_DECOYS + 1)
    max_chaff = int(TOTAL_CHAFF * 1.5)
    max_speed = SHIP_MAX_SPEED * 1.5
    thrust = max_speed / 3
    radar_cross_section = RADAR_CROSS_SECTION * 1.3

    throttled_speed = THROTTLED_SPEED
    fuel_regen = FUEL_REGEN_RATE
    ship_rotate_rate = SHIP_ROTATE_RATE * 1.5

    close_range_scan_range = CLOSE_RANGE_SCAN_RANGE * 3.5
    has_radar = True
    has_dfs = True
    has_range_bands = False
    has_blink = False
    has_jammer = False
    has_laser_assessor = True
    has_material_assessor = False
    has_cloaking = False
    has_decoys = True
    has_rockets = True
    has_missiles = True

    launchers = (
        (BulletLauncher, 600, 0.05),
    )
