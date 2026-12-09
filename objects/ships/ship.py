import math

import pygame
from config.constants import *
from objects.base import DirectionSteered
from utility.geometry import map_to_range_linear, map_to_range_log
from utility.timer import Timer


class Ship(DirectionSteered):
    kind = 'ship'
    material = 'advanced_composite_type_n'
    ship_class = ''
    max_health = SHIP_MAX_HEALTH
    max_fuel = SHIP_MAX_FUEL
    max_decoys = TOTAL_DECOYS
    max_missiles = TOTAL_MISSILES
    max_chaff = TOTAL_CHAFF
    max_speed = SHIP_MAX_SPEED
    thrust = max_speed / 2
    radar_cross_section = RADAR_CROSS_SECTION
    missile_cooldown = MISSILE_COOLDOWN
    rocket_cooldown = ROCKET_COOLDOWN
    throttled_speed = THROTTLED_SPEED
    fuel_regen = FUEL_REGEN_RATE
    max_rockets = TOTAL_ROCKETS
    ship_rotate_rate = SHIP_ROTATE_RATE

    close_range_scan_range = CLOSE_RANGE_SCAN_RANGE

    has_radar = True
    has_dfs = True
    has_range_bands = True
    has_blink = True
    has_jammer = True
    has_laser_assessor = True
    has_material_assessor = True
    has_cloaking = True
    has_decoys = True
    has_rockets = True
    has_missiles = True

    # The turn rate of the ship can be calculated as max_speed/max_thrust = x radians

    def __init__(self, x=None, y=None, player_id=None, is_ai=False, callsign=None):
        self.speed_cap = self.max_speed
        self.screen_width, self.screen_height = pygame.display.get_desktop_sizes()[0]

        # State and identity
        self.is_ai = is_ai
        self.ally = False
        self.player_id = player_id
        self.alive = True
        self.wreckage_alive = True
        self.getting_token = False
        self.callsign = callsign

        # Positional and movement
        self.pos_x = x
        self.pos_y = y
        self.dir_x = 0
        self.dir_y = 0
        self.speed = 0
        self.heading = 0
        self.turn_speed = 0.0
        self.braking = False  # tab held; drives the BRAKE readout (set from local input)
        self.dampening = True

        # Power draw flags / state flags
        self.turning = False
        self.laser_on = False
        self.mining_on = False
        self.blinking = False
        self.prox_scan_on = False
        self.deep_field_on = False
        self.radar_scan_on = False
        self.material_assessor_on = False
        self.range_bands_on = False
        self.jamming = True
        self.thrusting = False
        self.retro_thrust = False
        self.rotate_left = False
        self.rotate_right = False
        self.translate_left = False
        self.translate_right = False
        self.go_silent = False
        self.health_low = False
        self.sprinting = False
        self.oob = False

        # Power / Fuel specifics
        self.fuel = self.max_fuel
        self.current_draw = 0
        self.fuel_acknowledge = False
        self.low_fuel = False

        # Ship contents
        self.total_decoys = self.max_decoys
        self.total_missiles = self.max_missiles
        self.total_rockets = self.max_rockets
        self.total_chaff = self.max_chaff
        self.laser_heading = None

        # Physical characteristics
        self.health = self.max_health
        self.rect = pygame.Rect(self.pos_x, self.pos_y, 200, 200)

        self.visibility = 0
        self.cloaking_value = 0.0
        self.radiation_buildup = 0.0
        self.time_not_moving = 0.0
        self.repair_rate = 1

        # Mining
        self.mining_target = None  # net_id of the rock being mined
        self.mining_progress = 0.0  # 0.0 to 1.0

        # Timer / Cooldown
        self.missile_cooling_down = False
        self.missile_cooldown_timer = 0

        self.rockets_cooling_down = False
        self.rocket_cooldown_timer = 0

        self.damage_cooldown = 0.2
        self.damage_timer = Timer(self.damage_cooldown)
        self.called_print = 0

        self.shrink_timer = Timer()
        self.shrink = 0
        self.time_oob = TIME_OOB

        self.sprint_cooldown_timer = Timer()

        # Relationship to the world
        self.mining_vessel_sees_you = False
        self.painted = False  # someone else's laser is on this ship
        self.locked_on_by_missile = False  # a live missile is aimed at this ship
        self.catastrophic_warning = False  # that missile is close enough to be dangerous
        self.jammed = False
        self.took_damage = False

        self.in_interference_zone = False

        # Instrument related
        self.enemy_radar_ping_coordinates = []

    def run_ship(self, dt):
        self.calculate_draw_and_use_fuel(dt)
        self.regen_fuel(dt)
        self.cloak_fuel_clamp()
        self.calculate_visibility()

        if self.fuel <= 0:
            self.speed_cap = self.throttled_speed
            self.cloaking_value = 0.0
        elif self.sprinting:
            self.speed_cap = self.max_speed * 2
        else:
            self.speed_cap = self.max_speed

        if self.took_damage:
            self.damage_timer.arm()
            if self.damage_timer.update(dt):
                self.took_damage = False
                self.health -= 1

        if self.health < 20:
            self.health_low = True
            self.health += 1 * dt
        else:
            self.health_low = False

        if self.health <= 0:
            self.alive = False
            return

        self.move(dt)
        self.handle_shrink(dt)
        self.cooldowns(dt)
        self.update_rect()

        if not self.thrusting:
            self.dampen(dt)

    def calculate_visibility(self):
        self.visibility = map_to_range_log(self.cloaking_value, 0, 5, 255, 20, 0.08)

    def calculate_draw_and_use_fuel(self, dt):
        if self.is_ai:
            return

        if self.fuel < self.max_fuel * LOW_FUEL_FRACTION:
            self.low_fuel = True
        else:
            self.low_fuel = False

        self.current_draw = 0

        cloak_draw = map_to_range_linear(self.cloaking_value, 0, 5, 0, 10)
        self.current_draw += cloak_draw

        if self.thrusting:
            self.current_draw += THRUST_DRAW
        if self.braking:
            self.current_draw += BRAKING_DRAW  # Up from 0.5
        if self.dampening:
            self.current_draw += DAMPENING_DRAW  # Down from 1
        if self.turning:
            self.current_draw += TURNING_DRAW  # Down from 0.5

        if self.laser_on:
            self.current_draw += LASER_DRAW
        if self.deep_field_on:
            self.current_draw += DEEP_FIELD_DRAW  # Down from 1
        if self.prox_scan_on:
            self.current_draw += PROXIMITY_SCAN_DRAW
        if self.radar_scan_on:
            self.current_draw += RADAR_SCAN_DRAW

        if self.material_assessor_on:
            self.current_draw += MATERIAL_ASSESSOR_DRAW  # Down from 0.5
        if self.range_bands_on:
            self.current_draw += RANGE_BANDS_DRAW  # Up from 0.5

        if self.mining_on and self.mining_target is not None:
            self.current_draw += MINING_DRAW
        if self.blinking:
            self.current_draw += BLINKING_DRAW
        if self.jamming:
            self.current_draw += JAMMING_DRAW
        if self.sprinting:
            self.current_draw += SPRINT_DRAW

        use = self.current_draw * FUEL_RATE * dt
        self.fuel -= use

    def on_radar_ping(self, angle):
        self.enemy_radar_ping_coordinates.append(angle)

    def coast(self, dt):
        self.move(dt)
        self.update_rect()

        if not self.thrusting:
            self.dampen(dt)

    def can_deploy_decoy(self):
        if self.total_decoys > 0:
            return True
        return False

    def can_deploy_chaff(self):
        if self.total_chaff > 0:
            return True
        return False

    def can_fire_missile(self):
        if self.missile_cooling_down:
            return False
        return self.total_missiles > 0

    def can_fire_rocket(self):
        if self.rockets_cooling_down:
            return False
        return self.total_rockets > 0

    def cooldowns(self, dt):
        if self.missile_cooling_down:
            self.missile_cooldown_timer += dt
            if self.missile_cooldown_timer > self.missile_cooldown:
                self.missile_cooling_down = False
                self.missile_cooldown_timer = 0
        if self.rockets_cooling_down:
            self.rocket_cooldown_timer += dt
            if self.rocket_cooldown_timer > self.rocket_cooldown:
                self.rockets_cooling_down = False
                self.rocket_cooldown_timer = 0

    def handle_shrink(self, dt):
        if self.speed < self.speed_cap / 4:
            if not self.shrink_timer.is_running():
                self.shrink_timer.start(12)
        else:
            self.shrink_timer.stop()
            self.shrink = 0

        if self.shrink_timer.update(dt):
            self.shrink += 1
            self.shrink_timer.start(6)
            print(self.shrink)

    def regen_fuel(self, dt):
        if self.current_draw == 0:
            self.fuel += self.fuel_regen * dt

    def move(self, dt):
        if self.speed > self.speed_cap:
            self.speed *= 0.997

        self.pos_x += self.vel_x * dt
        self.pos_y += self.vel_y * dt

    def facing(self):
        rad = math.radians(self.heading)
        return -math.sin(rad), -math.cos(rad)

    def right_vector(self):
        rad = math.radians(self.heading)
        return math.cos(rad), -math.sin(rad)

    def apply_inputs(self, inputs, dt):
        translate = inputs['left_shift']
        speed_cap = self.speed_cap

        if self.health < 20:
            speed_cap = self.throttled_speed
        if self.low_fuel:
            speed_cap = self.throttled_speed

        # Turning: left and right set a turn rate that eases toward its target,
        # so the nose swings up to speed and settles out smoothly. With shift held
        # left and right, slide the ship sideways instead, so the nose doesn't turn.

        if self.sprinting:
            thrust_inputs = 0
            if inputs['up']:
                thrust_inputs = 2
            elif inputs['down']:
                self.retro_thrust = True
                thrust_inputs = -1
            else:
                self.retro_thrust = False
        else:
            turn_input = 0 if translate else (1 if inputs['left'] else 0) - (1 if inputs['right'] else 0)
            slowdown = 1 - SHIP_TURN_SLOWDOWN * min(1.0, self.speed / self.speed_cap)
            target = turn_input * self.ship_rotate_rate * slowdown
            step = SHIP_TURN_ACCEL * dt
            self.turn_speed += max(-step, min(step, target - self.turn_speed))
            self.heading = (self.heading + self.turn_speed * dt) % 360

            self.rotate_left = bool(inputs['left']) and not translate
            self.rotate_right = bool(inputs['right']) and not translate
            self.turning = self.rotate_left or self.rotate_right

            thrust_inputs = 0.0
            if inputs['up']:
                thrust_inputs = 1.0
            elif inputs['down']:
                self.retro_thrust = True
                thrust_inputs = -RETRO_THRUST_FRACTION
            else:
                self.retro_thrust = False

        slide_input = 0
        if translate:
            slide_input = (1 if inputs['right'] else 0) - (1 if inputs['left'] else 0)
            self.translate_left = slide_input < 0
            self.translate_right = slide_input > 0
        else:
            self.translate_left = False
            self.translate_right = False

        self.thrusting = thrust_inputs != 0 or slide_input != 0

        if thrust_inputs != 0:
            accel = self.thrust * 1 * thrust_inputs
            fx, fy = self.facing()
            # Never let thrust add speed beyond the cap, but don't cut a ship that is already over it
            self.set_velocity(self.vel_x + fx * accel * dt,
                              self.vel_y + fy * accel * dt,
                              max(speed_cap, self.speed))

        if slide_input != 0:
            accel = self.thrust * slide_input
            rx, ry = self.right_vector()
            self.set_velocity(self.vel_x + rx * accel * dt,
                              self.vel_y + ry * accel * dt,
                              max(speed_cap, self.speed))

        if inputs['tab']:
            self.brake_ship(dt)

        # Brakes: a hard, frame-rate independent bleed of velocity

    def brake_ship(self, dt):
        factor = math.exp(-RETRO_THRUST_FRACTION * dt)
        self.set_velocity(self.vel_x * factor, self.vel_y * factor, max(self.speed_cap, self.speed))

    def dampen(self, dt):
        k = FLIGHT_ASSIST_DRAG if self.dampening else DRIFT_DRAG
        factor = math.exp(-k * dt)
        self.set_velocity(self.vel_x * factor, self.vel_y * factor, max(self.speed_cap, self.speed))

    def set_velocity(self, vx, vy, max_speed=SHIP_MAX_SPEED):
        """Store a velocity vector as (dir, speed), clamped to max_speed."""
        s = math.hypot(vx, vy)
        if s > max_speed:
            vx *= max_speed / s
            vy *= max_speed / s
            s = max_speed
        self.speed = s
        if s > 0:
            self.dir_x = vx / s
            self.dir_y = vy / s
        else:
            self.dir_x = 0
            self.dir_y = 0

    def update_rect(self):
        self.rect.x = self.pos_x
        self.rect.y = self.pos_y

    def handle_changing_cloak(self, intent):
        if intent == 'cloak_up':
            self.cloaking_value += 1
            self.cloaking_value = min(5, int(self.cloaking_value))
        if intent == 'cloak_down':
            self.cloaking_value -= 1
            self.cloaking_value = max(0.0, self.cloaking_value)

    def cloak_cap(self):
        if self.fuel >= self.max_fuel / 3:
            return 5
        if self.fuel >= self.max_fuel / 4:
            return 4
        if self.fuel >= self.max_fuel / 5:
            return 3
        if self.fuel >= self.max_fuel / 6:
            return 2
        return 1

    def jammer_fuel_low(self):
        return self.fuel < self.max_fuel / 5

    def dfs_fuel_low(self):
        return self.fuel < self.max_fuel / 5

    def cloak_fuel_clamp(self):
        cap = self.cloak_cap()
        if self.cloaking_value > cap:
            self.cloaking_value = cap

    @property
    def net_id(self):
        return self.player_id

    @property
    def center(self):
        return self.rect.center
