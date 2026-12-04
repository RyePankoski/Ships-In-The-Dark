from utility.timer import Timer
from utility.geometry import *
from simulation.world import *
from config.constants import *


class AI:
    def __init__(self, ship, width, height):
        self.chaff_timer = Timer()
        self.ai_messages = []
        self.ai_messages.append("Hello, I'm an AI!")

        self.heading = None
        self.rotating = False
        self.ship = ship
        self.world_width = width
        self.world_height = height

        self.actions = []
        self.inputs = {'left_shift': False, 'left': False, 'right': False, 'up': False, 'down': False, 'tab': False}
        self.directions = ['left', 'right']

        self.commited_direction = None
        self.player_ship = None

        self.en_route = False

        # Asteroid avoidance
        self.avoid_asteroid = False
        self.chosen_direction = None
        self.asteroid_to_avoid = None

        self.current_destination = None

        self.ambushing = False
        self.ambush_timer = Timer(10)

        self.dfs_scan_result = None
        self.dfs_scan_lifetime = Timer(10)

        self.painted_duration = False
        self.decoy_deployed = False

        self.time_since_last_painted = 0

    def run(self, dt, ships, asteroids, drones, bullets, lasers):
        if self.player_ship is None:
            self._find_player(ships)

        self._reset_inputs()
        self.actions = []
        self._read_and_consume_messages()

        self.reason(asteroids, dt)

        self.damp_sideways_drift(dt)

        if self.current_destination and not self.ambushing:
            self.are_we_there_yet(dt)

            self.find_heading()
            blocker = self.feel_toward_destination(asteroids)

            if blocker:
                self.steer_around_blocker(blocker, asteroids)
            else:
                self.finish_avoiding()
                self.point_at_heading(self.heading)

        self._apply_inputs_to_ship(dt)
        return self.actions

    # BRAIN
    # ----------------------------------------------------------

    def reason(self, asteroids, dt):
        # Take a "scan" of the player every 10 seconds and pick a point in that direction.
        if not self.dfs_scan_lifetime.is_running():
            self.dfs_scan_lifetime.start(15)
        if self.dfs_scan_lifetime.update(dt):
            print("picking new point")
            self.dfs_scan_result = cardinal_direction(self.ship.rect.center, self.player_ship.rect.center)
            self._get_cardinal_point(asteroids)

        # self.jam_player()
        self.deploy_decoys(dt)
        self.deploy_chaff(dt)
        self.hide()

        # Decide whether to ambush the player
        # if not self.ship.painted:
        #     self.time_since_last_painted += dt
        # if self.time_since_last_painted > 15 and self._distance_to_player() < 1500 ** 2 and not self.ambushing:
        #     self.ambushing = True
        #     print("Starting ambush")
        #
        # self.ambush(dt)

    # BEHAVIORS
    # -----------------------------------------------------------

    def ambush(self, dt):
        if not self.ambush_timer.is_running():
            self.ambush_timer.start(10)

        if self.ambush_timer.update(dt):
            self.ambushing = False
            self.ship.cloaking_value = 0
            print("I am out of ambush")
        else:
            self.brake()
            self.ship.cloaking_value = 5

    def deploy_decoys(self, dt):
        if self.ship.painted:
            self.painted_duration += dt
        else:
            self.painted_duration = 0
            self.decoy_deployed = False

        # If the player is painting me, deploy decoy.
        if self.painted_duration > 1 and not self.decoy_deployed:
            # If the player is close, always deploy the decoy.
            if self._distance_to_player() < 1000 ** 2:
                self.actions.append({'type': 'decoy'})
                self.decoy_deployed = True
            else:
                # If the player is far, don't always launch a decoy.
                if random.uniform(0, 2.5) < 1:
                    self.actions.append({'type': 'decoy'})
                    self.decoy_deployed = True
                else:
                    # So it doesnt constantly re-roll.
                    self.decoy_deployed = True

    def deploy_chaff(self, dt):
        if not self.ship.locked_on_by_missile:
            return
        if not self.chaff_timer.is_running():
            self.chaff_timer.start(0.2)
        if self.chaff_timer.update(dt):
            if self.player_ship.can_deploy_chaff():
                self.actions.append({'type': 'chaff'})

    def jam_player(self):
        if self._distance_to_player() < 800 ** 2:
            self.player_ship.jammed = True

    def hide(self):
        if self.player_ship is None:
            return

        edge = 700
        step = 100
        distance_squared = squared_distance((self.ship.pos_x, self.ship.pos_y), self.player_ship.rect.center)

        if distance_squared < (edge - (step * 5)) ** 2:
            self.ship.cloaking_value = 5
        elif distance_squared < (edge - (step * 4)) ** 2:
            self.ship.cloaking_value = 4
        elif distance_squared < (edge - (step * 3)) ** 2:
            self.ship.cloaking_value = 3
        elif distance_squared < (edge - (step * 2)) ** 2:
            self.ship.cloaking_value = 2
        elif distance_squared < edge ** 2:
            self.ship.cloaking_value = 1
        else:
            self.ship.cloaking_value = 0

    # NAVIGATION
    # -------------------------------------------------------------

    def brake(self):
        self.inputs['tab'] = True
        self.inputs['up'] = False

    def find_heading(self):
        if self.current_destination:
            self.heading = heading_to((self.ship.pos_x, self.ship.pos_y), (self.current_destination[0], self.current_destination[1]))

    def point_at_heading(self, target_heading):
        if not target_heading:
            return

        error = (target_heading - self.ship.heading + 180) % 360 - 180

        self.inputs['left'] = error > 4
        self.inputs['right'] = error < -4

        if -2 < error < 2:
            self.inputs['left'] = False
            self.inputs['right'] = False

    def are_we_there_yet(self, dt):
        distance_squared = squared_distance((self.ship.pos_x, self.ship.pos_y), self.current_destination)
        if distance_squared < 100 ** 2:
            print("I made it to my destination, finding a new one")
            self.current_destination = None
            self.dfs_scan_result = None
        else:
            self.inputs['up'] = True

    def damp_sideways_drift(self, dt):
        # Bleed only the velocity component across the nose, so thrust along the nose still carries the ship forward.
        rx, ry = self.ship.right_vector()
        lateral = self.ship.vel_x * rx + self.ship.vel_y * ry
        lateral_after = lateral * math.exp(-AI_SIDEWAYS_DRAG * dt)
        change = lateral_after - lateral
        self.ship.set_velocity(self.ship.vel_x + rx * change, self.ship.vel_y + ry * change)

    def feel_toward_destination(self, asteroids):
        if self.heading is None:
            return None

        # The feeler always points at the destination and ignores rocks past LOOKAHEAD.
        # While avoiding, it uses the wider AVOID_MARGIN so the ship doesn't resume the moment a rock slips past the edge.
        margin = AVOID_MARGIN if self.asteroid_to_avoid else 0

        for asteroid in asteroids.near(self.ship.pos_x, self.ship.pos_y, 1):
            if ray_hits_circle(self.ship.rect.center, self.heading, LOOKAHEAD, (asteroid.pos_x, asteroid.pos_y), asteroid.size + margin):
                return asteroid
        return None

    def steer_around_blocker(self, asteroid, asteroids):
        self.asteroid_to_avoid = asteroid
        if self.see_asteroids(asteroids):
            self.brake()
            if self.commited_direction is None:
                side = which_side(self.ship.rect.center, self.ship.heading, (asteroid.pos_x, asteroid.pos_y))
                self.commited_direction = 'right' if side == 'left' else 'left'

            self.inputs[self.commited_direction] = True
        else:
            self.ship.turn_speed = 0
            self.inputs['up'] = True
            self.commited_direction = None

            if not in_front(self.ship.rect.center[0], self.ship.rect.center[1], self.ship.heading, (asteroid.pos_x, asteroid.pos_y), AVOID_FRONT_ANGLE):
                self.finish_avoiding()

    def finish_avoiding(self):
        if self.asteroid_to_avoid:
            self.ship.turn_speed = 0
            self.asteroid_to_avoid = None
            self.commited_direction = None

    def see_asteroids(self, asteroids):
        near_asteroids = asteroids.near(self.ship.pos_x, self.ship.pos_y, 1)
        for asteroid in near_asteroids:
            if ray_hits_circle(self.ship.rect.center, self.ship.heading, LOOKAHEAD, (asteroid.pos_x, asteroid.pos_y), asteroid.size):
                return True
        return False

    # PRIVATE
    # --------------------------------------------------------------------------------------------------------------

    def _last_painted_timer(self, dt):
        if not self.ship.painted:
            self.time_since_last_painted += dt
        else:
            self.time_since_last_painted = 0

    def _get_cardinal_point(self, asteroids):
        while True:
            horizontal, vertical = self.dfs_scan_result or (None, None)
            x = self.ship.center[0]
            y = self.ship.center[1]

            h = self.world_height
            w = self.world_width

            if horizontal == 'left':

                first = min(0, x)
                second = max(0, x)

                x = random.randint(first, second)
            elif horizontal == 'right':
                first = min(w, x)
                second = max(w, x)

                x = random.randint(first, second)

            if vertical == 'up':
                first = min(0, y)
                second = max(0, y)

                y = random.randint(first, second)
            elif vertical == 'down':
                first = min(h, y)
                second = max(h, y)

                y = random.randint(first, second)

            if not is_clear_ship_spot(asteroids, x, y):
                continue
            else:
                self.current_destination = (x, y)
                break

    def _reset_inputs(self):
        self.inputs = {'left_shift': False, 'left': False, 'right': False, 'up': False, 'down': False, 'tab': False}

    def _apply_inputs_to_ship(self, dt):
        self.ship.apply_inputs(self.inputs, dt)

    def _find_player(self, ships):
        for ship in ships:
            if ship.is_ai:
                continue
            self.player_ship = ship
            return ship
        return None

    def _queue_message(self, message):
        self.ai_messages.append(message)

    def _read_and_consume_messages(self):
        for message in self.ai_messages:
            print(message)
        self.ai_messages = []

    def _pick_random_destination(self):
        if self.current_destination is None:
            self._queue_message("I have no destination, so I will choose a new one, and find its heading")

            margin = 100
            self.current_destination = random.randint(margin, self.world_width - margin), random.randint(margin, self.world_height - margin)

            self._queue_message(f"I have chosen a new destination: {self.current_destination} and found its heading. Heading there")
            self.en_route = True

    def _distance_to_player(self):
        return squared_distance(self.ship.rect.center, self.player_ship.rect.center)
