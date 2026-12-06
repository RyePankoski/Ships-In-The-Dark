import math
import random
import string
from typing import TypedDict

from objects.asteroid import Asteroid
from objects.chaff import Chaff
from objects.decoy import Decoy
from objects.drone import Drone
from objects.interference_zone import InterferenceZone
from objects.mining_vessel import MiningVessel
from objects.missile import Missile
from objects.derelict import Derelict
from objects.ship import Ship
from simulation.contacts import Contacts
from simulation.flight_record import FlightRecord
from simulation.grid import Grid
from simulation.settings import WorldSettings
from ai.ai import AI
from utility.geometry import in_front, is_clear_ship_spot, is_empty_space, squared_distance, is_empty_space_derelict
from config.constants import *
from utility.timer import Timer


class Command(TypedDict):
    move: object
    actions: list
    laser_target: object
    power: object
    jammer: object


class World:

    def __init__(self, seed, with_npcs=True, settings=None):

        self.ai_list = []
        self.seed = seed
        self.with_npcs = with_npcs  # generate drones and pirates here (False: they arrive in snapshots)
        self.settings = settings or WorldSettings()
        self.width = self.height = self.settings.size

        self.ships = []
        self.derelicts = []
        self.missiles = []
        self.decoys = []
        self.bullets = []
        self.lasers = []
        self.chaff_list = []
        self.interference_zones = []
        self.asteroids = Grid()
        self.drones = Grid()
        self.pirates = Grid()

        self.dead_asteroid_ids = set()
        # Same ids in the order they died. The server sends each client only the
        # part of this it hasn't confirmed yet (see netcode/server.py).
        self.dead_asteroid_log = []

        # player_id -> callsign, for every pilot in this world
        self.callsigns = {}
        # player_id -> FlightRecord, for every pilot who has flown here. Kept by player, not on
        # the ship, so a pilot's history survives them leaving (remove_ship only drops the ship).
        self.flight_records = {}
        # net_ids of the missiles and decoys already put in a flight record (see core/replay.py)
        self.launches_recorded = set()

        # Things that happened during the last step, for the client to react to
        # (sounds etc). Only meaningful when the world is stepped locally.
        self.events = []
        # Same, but only for some pilots: [(player_ids, event), ...]. The server sends each
        # one only to those pilots.
        self.private_events = []

        self.time = 0.0
        self.oob_timer = Timer()
        # How the match stands for one pilot: 'playing', 'dead' or 'won' (see outcome_for).
        # Set by whoever owns the truth: the local step, or the server's snapshot.
        self.outcome = 'playing'

        # How sensors look at everything above (see simulation/contacts.py)
        self.contacts = Contacts(self)

        self._next_id = FIRST_OBJECT_ID
        # Gameplay randomness (spawn points, decoy drift, blink) has its own stream, apart
        # from the one that generates the world, so a seeded match can be replayed in tests.
        self.rng = random.Random(None if seed is None else f"{seed}:gameplay")
        self._generate(random.Random(seed))

    # STEPPERS
    def step(self, commands, dt):
        """Advance the world by dt. commands = {player_id: command dict}."""
        self.events = []
        self.private_events = []
        alive_before = {ship.player_id: ship.alive for ship in self.ships}
        self.time += dt

        for ship in self.ships:
            command = commands.get(ship.player_id)
            if command is None or not ship.alive:
                continue
            if command.get('move') is not None:
                ship.apply_inputs(command['move'], dt)
            if command.get('power') is not None:
                for name in POWER_FLAGS:
                    setattr(ship, name, bool(command['power'][name]))
            # Charging a blink breaks any lock on the ship; the blink action clears it once they've jumped
            if ship.blinking:
                ship.drop_lock = True
            for action in command.get('actions', []):
                self.do_action(ship, action)

        self._update_painted(commands)
        self._update_jammed(commands)

        self._step_ships(dt)
        self._step_missiles(dt)
        self._update_missile_threats()
        self._step_decoys(dt)
        self._step_chaff(dt)
        self._step_mining(dt)  # before the asteroid sweep, so a mined-out rock goes this step
        self._step_asteroids()
        self._step_mining_lasers(dt)
        self._step_drones(dt)
        self._step_pirates(dt)
        self._step_bullets(dt)
        self._step_ai(dt)

        # Whatever did it (missile, bullet, collision), every pilot hears that a ship went down
        for ship in self.ships:
            if alive_before.get(ship.player_id) and not ship.alive:
                self.events.append(('ship_destroyed', ship.player_id))

    def predict(self, my_id, command, dt):
        """A client's guess at the next dt, between snapshots. Only motion: our own
        ship answers our keys, everything else coasts. Hits, damage, firing and
        events are the server's call, and the next snapshot corrects any drift."""
        mine = self.get_ship(my_id)
        if mine is not None and mine.alive and command.get('move') is not None:
            mine.apply_inputs(command['move'], dt)

        for ship in self.ships:
            if ship.alive:
                ship.coast(dt)
                ship.ease_correction(dt)
                ship.update_rect()

        for missile in self.missiles:
            missile.run(dt, self.asteroids, authoritative=False)
            missile.ease_correction(dt)

        for decoy in self.decoys:
            decoy.ease_correction(dt)

        for chaff in self.chaff_list:
            chaff.run_chaff(dt)
            chaff.ease_correction(dt)

    # ACTIONS
    def do_action(self, ship, action):
        kind = action.get('type')
        if kind == 'fire':
            target = self.find(action.get('target'))
            if target is not None and target is not ship and ship.can_fire_missile():
                self.fire_missile(ship, target)
                ship.fire()

        elif kind == 'decoy':
            if ship.can_deploy_decoy():
                ship.deploy_decoy()
                decoy = Decoy(ship.rect.center[0], ship.rect.center[1], self.rng.randint(-1, 1), self.rng.randint(-1, 1), self.rng.randint(20, 25), ship.player_id)
                decoy.net_id = self.new_id()
                self.decoys.append(decoy)

        elif kind == 'chaff':
            if ship.can_deploy_chaff():
                ship.deploy_chaff()
                chaff = Chaff(ship.rect.center[0], ship.rect.center[1], ship.dir_x, ship.dir_y, ship.speed)
                chaff.net_id = self.new_id()
                self.chaff_list.append(chaff)
                self.shake_lock(ship)



        elif kind == 'cloak_up':
            ship.increase_cloaking()

        elif kind == 'cloak_down':
            ship.decrease_cloaking()

        elif kind == 'blink':
            attempts = 50
            for _ in range(attempts):
                ship.pos_x, ship.pos_y = self.random_clear_ship_spot()
                if is_empty_space_derelict(self.derelicts, ship.pos_x, ship.pos_y):
                    break
                else:
                    ship.pos_x, ship.pos_y = self.random_clear_ship_spot()

            ship.update_rect()
            ship.drop_lock = False

            for missile in self.missiles:
                if isinstance(missile.target, Ship):
                    if missile.target.player_id == ship.player_id:
                        missile.target = None
                        missile.alive = False

        elif kind == 'dfs_scan':
            # Only the pilot who was swept hears about it
            for player_id in action.get('targets', []):
                target = self.get_ship(player_id)
                if target is not None and target is not ship and target.alive:
                    self.private_events.append(({player_id}, ('dfs_scanned', player_id)))

        elif kind == 'mine':
            self._start_mining(ship, action.get('target'))

        elif kind == 'mine_off':
            _drop_mining(ship)

    def shake_lock(self, ship):
        for missile in self.missiles:
            if not isinstance(missile.target, Ship):
                continue

            if missile.target.player_id == ship.player_id:
                if self.rng.uniform(0, SHAKE_CHANCE) < 1:
                    missile.target = None

    # SETTERS
    def new_id(self):
        object_id = self._next_id
        self._next_id += 1
        return object_id

    def setup_derelict(self, rng):
        # Takes the generation rng, so server and client place it identically from the seed
        margin = 400
        attempts = 50

        x = rng.randint(0 + margin, self.width - margin)
        y = rng.randint(0 + margin, self.height - margin)
        angle = rng.randint(0, 360)

        derelict = Derelict(x, y, angle)

        if x is None or y is None:
            for _ in range(attempts):
                x, y = self.random_clear_ship_spot()
                if all(squared_distance((x, y), derelict.center) > 3000 ** 2 for derelict in self.derelicts):
                    break

        interference_zone = InterferenceZone(x, y)
        self.interference_zones.append(interference_zone)
        self.derelicts.append(derelict)

        for asteroid in self.asteroids:
            if squared_distance((x, y), asteroid.center) < (derelict.radar_cross_section + 400) ** 2:
                asteroid.alive = False

    def setup_single_player(self, callsign, player_id=1, enemy_id=2, enemy_callsign="UNKNOWN"):
        """The single-player scenario: the player and one AI opponent near each other."""
        # The fixed spots are kept when a rock isn't on them; otherwise we'd start inside one.
        px, py = self._clear_spot(SINGLE_PLAYER_SPAWN)
        self.spawn_ship(player_id, x=px, y=py, callsign=callsign)
        ex, ey = self._clear_spot(SINGLE_PLAYER_ENEMY_SPAWN)
        self.spawn_ship(enemy_id, is_ai=True, x=ex, y=ey)
        self.callsigns = {player_id: callsign or f"PILOT-{player_id}", enemy_id: enemy_callsign}

    def setup_tutorial(self, callsign, player_id=1):
        """The tutorial scenario: just the player, no opponent."""
        px, py = self._clear_spot(SINGLE_PLAYER_SPAWN)
        self.spawn_ship(player_id, x=px, y=py)
        self.callsigns = {player_id: callsign}

    def spawn_ship(self, player_id, is_ai=False, x=None, y=None, callsign=None):
        attempts = 50

        if x is None or y is None:
            for _ in range(attempts):
                x, y = self.random_clear_ship_spot()
                if all(squared_distance((x, y), ship.center) > 3000 ** 2 for ship in self.ships):
                    break

        ship = Ship(x, y, player_id=player_id, is_ai=is_ai, callsign=callsign)

        if is_ai:
            ai = AI(ship, self.width, self.height)
            self.ai_list.append(ai)

        self.ships.append(ship)

        return ship

    def fire_missile(self, ship, target):
        missile = Missile(ship.rect.center[0], ship.rect.center[1], 0, 0, target, ship.player_id)
        missile.net_id = self.new_id()
        self.missiles.append(missile)
        return missile

    def flight_record_for_ship(self, player_id):
        """The flight record for this pilot, made the first time it is needed."""
        if player_id not in self.flight_records:
            callsign = self.callsigns.get(player_id, f"PILOT-{player_id}")
            self.flight_records[player_id] = FlightRecord(callsign)
        return self.flight_records[player_id]

    def remove_ship(self, player_id):
        """A player left: their ship and callsign go with them."""
        self.ships = [ship for ship in self.ships if ship.player_id != player_id]
        self.callsigns.pop(player_id, None)

    def remove_asteroids(self, asteroid_ids):
        """Destroy asteroids by id (a client catching up with the server's world)."""
        gone = {i for i in asteroid_ids if i not in self.dead_asteroid_ids}
        if not gone:
            return
        for rock in self.asteroids:
            if rock.net_id in gone:
                self._bury_asteroid(rock)
                gone.discard(rock.net_id)
        # Ids for rocks this world never had still count as dead.
        for net_id in gone:
            self.dead_asteroid_ids.add(net_id)
            self.dead_asteroid_log.append(net_id)

    # GETTERS
    def get_ship(self, player_id):
        return next((ship for ship in self.ships if ship.player_id == player_id), None)

    def find(self, net_id):
        """Any world object by id, or None."""
        if net_id is None:
            return None
        return self.contacts.find(net_id)

    def random_empty_point(self):
        while True:
            x = self.rng.randint(0, self.width)
            y = self.rng.randint(0, self.height)
            if is_empty_space(self.asteroids, x, y):
                return x, y

    def random_clear_ship_spot(self):
        while True:
            x = self.rng.randint(0, self.width)
            y = self.rng.randint(0, self.height)
            if is_clear_ship_spot(self.asteroids, x, y):
                return x, y

    # 'dead' if my ship is gone; 'won' if there were other pilots and no enemy is still flying;
    # otherwise 'playing'. Dead wins over won. teams is {player_id: team} from the server; a pilot
    # with no team (or no teams given) has every other pilot as an enemy.
    def outcome_for(self, my_id, teams=None):
        teams = teams or {}
        mine = self.get_ship(my_id)
        if mine is None or not mine.alive:
            return 'dead'
        my_team = teams.get(my_id)
        others = [ship for ship in self.ships if ship.player_id != my_id]
        enemies_flying = [ship for ship in others
                          if ship.alive and (my_team is None or teams.get(ship.player_id) != my_team)]
        if others and not enemies_flying:
            return 'won'
        return 'playing'

    # PRIVATE STEPPERS
    def _step_ships(self, dt):
        for ship in self.ships:
            if not ship.alive:
                continue

            ship.run_ship(dt, self.width, self.height)
            self._die_on_asteroids(ship, announce=True)
            self.handle_interference(ship)
            self.handle_derelict(ship)
            self.handle_oob(ship, dt)

    def _step_missiles(self, dt):
        for missile in list(self.missiles):
            # We pass asteroids here for guidance, not targeting/removal.
            missile.run(dt, self.asteroids)

            if missile.pos_x > self.width or missile.pos_y > self.height:
                missile.alive = False
            if missile.pos_x < 0 or missile.pos_y < 0:
                missile.alive = False

            if missile.target is not None and squared_distance(missile.target.center, missile.center) < 50 ** 2:
                missile.alive = False
                missile.reached_target = True

                if hasattr(missile.target, 'alive'):
                    print(type(missile.target), missile.target.alive)

                    if isinstance(missile.target, Ship):
                        missile.target.health -= 90
                    else:
                        missile.target.alive = False

                    missile.exploded_on_type = type(missile.target)

            for asteroid in self.asteroids:
                if squared_distance(missile.center, asteroid.center) < (asteroid.size + 10) ** 2:
                    missile.alive = False
                    asteroid.alive = False
                    missile.exploded_on_type = type(asteroid)

            if not missile.alive:
                if missile.reached_target:
                    if isinstance(missile.target, Ship):
                        self.events.append(('missile_damage', missile.target.player_id))
                    # Contact is the shooter's news; being hit is the victim's
                    self.private_events.append(({missile.owner}, ('missile_contact', missile.pos_x, missile.pos_y)))
                    target_id = getattr(missile.target, 'player_id', None)
                    if target_id is not None:
                        self.private_events.append(({target_id}, ('player_hit_by_missile', missile.pos_x, missile.pos_y)))
                # Explosions are public. A missile that hit nothing (fuel out, out of bounds) makes none.
                if missile.exploded_on_type is not None:
                    self.events.append(('missile_exploded', missile.pos_x, missile.pos_y,
                                        missile.exploded_on_type.__name__, missile.exploded_on_player))
                self.missiles.remove(missile)

    def _step_decoys(self, dt):
        for decoy in list(self.decoys):
            decoy.run(dt)
            if decoy.alive is False:
                self.decoys.remove(decoy)

    def _step_chaff(self, dt):
        for chaff in list(self.chaff_list):
            chaff.run_chaff(dt)
            if chaff.alive is False:
                self.chaff_list.remove(chaff)

    def _step_ai(self, dt):
        for ai in self.ai_list:
            for action in ai.run(dt, self.ships, self.asteroids, self.drones, self.bullets, self.lasers):
                self.do_action(ai.ship, action)

    def _step_asteroids(self):
        for asteroid in self.asteroids:
            if not asteroid.alive:
                self._bury_asteroid(asteroid)

    def _step_mining(self, dt):
        for ship in self.ships:
            if not ship.alive or not ship.mining_on or ship.mining_target is None:
                _drop_mining(ship)
                continue

            rock = self.find(ship.mining_target)
            if rock is None or not _can_mine(ship, rock):
                _drop_mining(ship)
                continue

            ship.mining_progress += dt / MINING_TIME
            if ship.mining_progress >= 1.0:
                self._finish_mining(ship, rock)
                _drop_mining(ship)

    def _step_mining_lasers(self, dt):
        for laser in list(self.lasers):
            laser.time_left -= dt
            if laser.time_left < 0:
                self.lasers.remove(laser)
                if laser.asteroid is not None:
                    laser.asteroid.alive = False

    def _step_drones(self, dt):
        for drone in self.drones:
            drone.run_drone(self.asteroids, dt)

            if drone.alive is False:
                self.drones.remove(drone)
            else:
                self.drones.move(drone)

    def _step_pirates(self, dt):
        for pirate in self.pirates:
            pirate.run(self.ships, self.bullets, self.lasers, self.asteroids, dt, self.width, self.height)
            self.pirates.move(pirate)

    def _step_bullets(self, dt):
        bullets_to_remove = []
        for bullet in self.bullets:
            bullet.run(dt, self.width, self.height)

            for ship in self.ships:
                if squared_distance(ship.rect.center, (bullet.pos_x, bullet.pos_y)) < BULLET_HIT_RADIUS ** 2:
                    ship.health -= BULLET_DAMAGE
                    ship.took_damage = True
                    self.events.append(('bullet_damage', ship.player_id))
                    bullets_to_remove.append(bullet)
                if bullet.alive is False:
                    bullets_to_remove.append(bullet)

            # Rocks are at most 100 across and cells 500 wide, so the bullet's own cell
            # plus its neighbours holds every rock it could touch.
            for asteroid in self.asteroids.near(bullet.pos_x, bullet.pos_y, reach=1):
                if squared_distance((bullet.pos_x, bullet.pos_y), (asteroid.pos_x, asteroid.pos_y)) < asteroid.size ** 2:
                    bullets_to_remove.append(bullet)

        for bullet in bullets_to_remove:
            if bullet in self.bullets:
                self.bullets.remove(bullet)

    def handle_interference(self, ship):
        for zone in self.interference_zones:
            if zone.is_point_inside(ship.rect.center):
                ship.in_interference_zone = True
                break
            else:
                ship.in_interference_zone = False

    def handle_oob(self, ship, dt):
        if not (ship.rect.center[0] < 0
                or ship.rect.center[1] < 0
                or ship.rect.center[0] > self.width
                or ship.rect.center[1] > self.height):
            self.oob_timer.stop()
            ship.oob = False
            ship.time_oob = TIME_OOB
            return

        ship.oob = True
        ship.time_oob -= dt
        ship.health -= dt * 5

        if ship.time_oob <= 0:
            ship.alive = False

    def handle_derelict(self, ship, announce=False):
        for derelict in self.derelicts:
            if derelict.near_core(ship.rect.center):
                print("objective got")

            if derelict.hits_point(ship.rect.center[0], ship.rect.center[1]):
                if ship.speed > 70 and not ship.is_ai:
                    ship.alive = False
                ship.dir_x *= -1.1
                ship.dir_y *= -1.1
                ship.took_damage = True
                ship.health -= 80 if not ship.is_ai else 0
                if announce:
                    ship.getting_token = True
                    self.events.append(('asteroid_damage', ship.player_id))

    def _die_on_asteroids(self, ship, announce=False):
        for asteroid in self.asteroids.near(ship.rect.center[0], ship.rect.center[1]):
            if squared_distance(ship.rect.center, (asteroid.pos_x, asteroid.pos_y)) < asteroid.size ** 2:
                if ship.speed > 70 and not ship.is_ai:
                    ship.alive = False
                    ship.took_damage = True
                else:
                    ship.health -= AI_ROCK_DAMAGE if ship.is_ai else 50
                    if announce:
                        self.events.append(('asteroid_damage', ship.player_id))
                    ship.dir_x *= -1.1
                    ship.dir_y *= -1.1

    # PRIVATE UPDATERS
    def _update_painted(self, commands):
        # A ship is painted while another player's laser is touching it.
        for ship in self.ships:
            ship.painted = any(
                command.get('laser_target') == ship.player_id
                for player_id, command in commands.items()
                if player_id != ship.player_id
            )

    def _update_missile_threats(self):
        # A ship is locked while a missile in flight is aimed at it. Catastrophic is a lock that is close.
        for ship in self.ships:
            ship.locked_on_by_missile = False
            ship.catastrophic_warning = False

        for missile in self.missiles:
            if not isinstance(missile.target, Ship):
                continue
            target = missile.target
            target.locked_on_by_missile = True
            if squared_distance(target.rect.center, (missile.pos_x, missile.pos_y)) < 800 ** 2:
                target.catastrophic_warning = True

    def _update_jammed(self, commands):
        # A ship is jammed while another pilot's jammer is on, reaches it, and it is inside the cone.
        for ship in self.ships:
            ship.jammed = False
        for player_id, command in commands.items():
            jammer = command.get('jammer')
            jamming_ship = self.get_ship(player_id)
            if not jammer or not jammer['on'] or jamming_ship is None:
                continue
            origin = jamming_ship.rect.center
            for ship in self.ships:
                if ship is jamming_ship:
                    continue
                if (in_front(origin[0], origin[1], jammer['angle'], ship.rect.center, HALF_WIDTH)
                        and squared_distance(origin, ship.rect.center) < JAMMING_RANGE ** 2):
                    ship.jammed = True

    # PRIVATE MINING
    def _start_mining(self, ship, target_id):
        """Switch the beam on and lock it onto the rock, if the ship can mine it from here."""
        rock = self.find(target_id)
        if rock is None or not ship.alive or not _can_mine(ship, rock):
            return
        ship.mining_on = True
        ship.mining_target = rock.net_id
        ship.mining_progress = 0.0

    def _finish_mining(self, ship, mineable_object):

        if mineable_object.material == 'advanced_composite_type_n':
            _refill_entirely(ship)
        else:
            for resource in MINING_YIELD[mineable_object.material]:
                _give_yield(ship, resource)

        mineable_object.alive = False
        if hasattr(mineable_object, 'wreckage_alive'):
            mineable_object.wreckage_alive = False

        # _step_asteroids removes it and tells the clients
        ship.mining_on = False  # the beam switches itself off once the rock is burned out
        self.events.append(('mined', ship.player_id, mineable_object.material))

    # PRIVATE SETTERS
    def _generate(self, rng):
        centers = [(rng.randint(0, self.width), rng.randint(0, self.height)) for _ in range(max(3, self.settings.asteroids // 50))]

        if self.settings.layout == 'belt':
            self._generate_asteroid_belt(rng)
        else:
            for _ in range(self.settings.asteroids):
                if self.settings.layout == 'clustered':
                    pos_x, pos_y = self._clustered_point(rng, centers)
                else:
                    pos_x = rng.randint(0, self.width)
                    pos_y = rng.randint(0, self.height)

                self._add_asteroid(pos_x, pos_y, rng)

        for _ in range(self.settings.derelicts):
            self.setup_derelict(rng)

        if not self.with_npcs:
            return

        for _ in range(self.settings.drones):
            pos_x = rng.randint(0, self.width)
            pos_y = rng.randint(0, self.height)
            drone = Drone(pos_x, pos_y)
            drone.net_id = self.new_id()
            self.drones.add_to_grid(drone)

        for _ in range(self.settings.pirates):
            x, y = self.random_empty_point()
            pirate = MiningVessel(x, y, speed=40)
            pirate.net_id = self.new_id()
            self.pirates.add_to_grid(pirate)

    def _generate_asteroid_belt(self, rng):
        points_on_belt = 20
        belt, distance_between_points = _make_belt(self.width, self.height, points_on_belt, rng)
        random_offset = math.floor(distance_between_points / 2)

        # Round down so we don't go over the no of asteroids.
        asteroids_per_point = math.floor(self.settings.asteroids / len(belt))

        for i in range(len(belt)):
            for j in range(asteroids_per_point):
                belt_point = belt[i]
                x = belt_point[0]
                y = belt_point[1]

                x += rng.randint(-random_offset, random_offset)
                y += rng.randint(-random_offset, random_offset)
                self._add_asteroid(x, y, rng)

    def _add_asteroid(self, pos_x, pos_y, rng):
        asteroid = Asteroid(pos_x, pos_y, rng.randint(MIN_ROCK_RADIUS, MAX_ROCK_RADIUS), rng)
        asteroid.net_id = self.new_id()

        asteroid.id_for_ui = _generate_asteroid_names(rng)
        self.asteroids.add_to_grid(asteroid)

    def _bury_asteroid(self, rock):
        """The one place a destroyed asteroid is removed and recorded as dead."""
        self.asteroids.remove(rock)
        self.dead_asteroid_ids.add(rock.net_id)
        self.dead_asteroid_log.append(rock.net_id)

    # PRIVATE GETTERS
    def _clear_spot(self, spot):
        """`spot` if no rock is on it, otherwise a random clear ship spot."""
        if is_clear_ship_spot(self.asteroids, spot[0], spot[1]):
            return spot
        return self.random_clear_ship_spot()

    def _clustered_point(self, rng, centers):
        """A point in a belt: near one of the cluster centres, kept inside the world."""
        cx, cy = rng.choice(centers)
        spread = self.width / 15
        x = min(max(round(rng.gauss(cx, spread)), 0), self.width)
        y = min(max(round(rng.gauss(cy, spread)), 0), self.height)
        return x, y


def empty_command() -> Command:
    """What a player sends the world each tick.

    move:         held movement keys, or None to leave the ship's steering alone
                  (inputs locked during FTL).
    actions:      one-off requests, e.g. {'type': 'fire', 'target': 1004}.
    laser_target: net_id of whatever this player's laser is touching, or None.
    power:        the ship's power switches (POWER_FLAGS), or None to leave them alone.
    jammer:       {'on': bool, 'angle': degrees} for this player's jammer, or None.
    """
    return {'move': None, 'actions': [], 'laser_target': None, 'power': None, 'jammer': None}


def _make_belt(width, height, points_on_belt, rng):
    belt = []

    start_point_x = rng.randint(0, 100)
    start_point_y = rng.randint(0, height)
    end_point_x = rng.randint(width - 100, width)
    end_point_y = rng.randint(0, height)

    belt.append((start_point_x, start_point_y))

    x_dir = (end_point_x - start_point_x) / points_on_belt
    y_dir = (end_point_y - start_point_y) / points_on_belt

    # Make a line of points between start and end
    for _ in range(points_on_belt):
        x, y = belt[-1]

        x += int(x_dir)
        y += int(y_dir)

        belt.append((x, y))

    distance = math.sqrt(((end_point_x - start_point_x) ** 2 + (end_point_y - start_point_y) ** 2))
    distance /= points_on_belt
    random_offset = distance / 3

    # Mutate points on the line
    for i in range(len(belt)):
        # Dont mutate start or end points
        if i == 0 or i == len(belt) - 1:
            continue

        mutation = belt[i]

        x = mutation[0]
        y = mutation[1]

        x += rng.randint(int(-random_offset), int(random_offset))
        y += rng.randint(int(-random_offset), int(random_offset))
        mutation = x, y

        belt[i] = mutation

    return belt, distance


def _generate_asteroid_names(rng):
    length = rng.randint(1, 3)
    name = ""
    for _ in range(length):
        name += (rng.choice(string.ascii_lowercase))

    length = rng.randint(1, 3)

    for _ in range(length):
        name += str(rng.randint(0, 9))
    return name


def _can_mine(ship, mineable_object):
    # Reject things that aren't asteroids or ships.
    if getattr(mineable_object, 'kind', None) != 'asteroid' and getattr(mineable_object, 'kind', None) != 'ship':
        return False

    # If it doesnt have a material in the yield, return.
    if mineable_object.material not in MINING_YIELD:
        return False

    # If the asteroid is not alive, return.
    if isinstance(mineable_object, Asteroid):
        if not mineable_object.alive:
            return False

    # If the ship has already been mined, return.
    if isinstance(mineable_object, Ship):
        if mineable_object.alive:
            return False
        if not mineable_object.wreckage_alive:
            return False

    cx, cy = ship.center
    if squared_distance((cx, cy), mineable_object.center) > MINING_RANGE ** 2:
        return False
    return any(_has_room_for(ship, resource) for resource in MINING_YIELD[mineable_object.material])


def _has_room_for(ship, resource):
    if resource == 'fuel':
        return ship.fuel < SHIP_MAX_FUEL
    if resource == 'missile':
        return ship.total_missiles < TOTAL_MISSILES
    if resource == 'hull':
        return ship.health < SHIP_MAX_HEALTH
    if resource == 'decoy':
        return ship.total_decoys < TOTAL_DECOYS
    if resource == 'chaff':
        return ship.total_chaff < TOTAL_CHAFF
    return False


def _refill_entirely(ship):
    ship.fuel = SHIP_MAX_FUEL
    ship.total_missiles = TOTAL_MISSILES
    ship.total_decoys = TOTAL_DECOYS
    ship.health = SHIP_MAX_HEALTH
    ship.total_chaff = TOTAL_CHAFF


def _give_yield(ship, resource):
    if resource == 'fuel':
        ship.fuel = min(SHIP_MAX_FUEL, ship.fuel + MINING_FUEL_YIELD)
    if resource == 'missile':
        ship.total_missiles = min(TOTAL_MISSILES, ship.total_missiles + MINING_MISSILE_YIELD)
    if resource == 'decoy':
        ship.total_decoys = min(TOTAL_DECOYS, ship.total_decoys + MINING_DECOY_YIELD)
    if resource == 'hull':
        ship.health = SHIP_MAX_HEALTH
    if resource == 'chaff':
        ship.total_chaff = min(TOTAL_CHAFF, ship.total_chaff + MINING_CHAFF_YIELD)


def _drop_mining(ship):
    ship.mining_on = False
    ship.mining_target = None
    ship.mining_progress = 0.0
