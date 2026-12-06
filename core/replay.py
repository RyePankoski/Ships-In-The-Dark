import math

from config.constants import BLINK_JUMP_DISTANCE, POSITION_RECORD_SECONDS

# Flight seconds per real second while playing: two samples a second, as before
PLAYBACK_SPEED = 2 * POSITION_RECORD_SECONDS


# A FlightRecord (world.flight_records) holds two lists and a dict, all in time order. 't' is in
# seconds of world time, taken from world.time when the entry is made:
#   positions: {'t', 'pos'}                    a sample of where the ship was
#   actions:   {'t', 'type': 'blink', 'from', 'to'}  a jump, from its departure to its landing
#              {'t', 'type': 'missile', 'pos'}        a missile fired (World.fire_missile)
#              {'t', 'type': 'decoy', 'pos'}          a decoy launched (World.do_action)
#   missile_positions: net_id -> [{'t', 'pos'}]  the path of each missile this pilot fired

# A jump is any frame where the ship's centre moved farther than BLINK_JUMP_DISTANCE.
# The charge flag is not used: a cancelled charge never moves the ship, and online the
# jump only shows up in a snapshot, so the move is the one thing that is always true.
def record_flights(world, dt):
    record_launches(world)
    record_missiles(world)
    for ship in world.ships:
        record = world.flight_record_for_ship(ship.player_id)
        center = ship.rect.center
        record.callsign = world.callsigns.get(ship.player_id, record.callsign)
        if record.last_center is not None and math.dist(record.last_center, center) > BLINK_JUMP_DISTANCE:
            record.actions.append({'t': world.time, 'type': 'blink', 'from': record.last_center, 'to': center})
        record.sample(center, dt, world.time)
        record.last_center = center


def record_missiles(world):
    for missile in world.missiles:
        record = world.flight_record_for_ship(missile.owner)
        path = record.missile_positions.setdefault(missile.net_id, [])
        path.append({'t': world.time, 'pos': (missile.pos_x, missile.pos_y)})


# A missile or decoy goes in its owner's record the first frame it is seen, whether this world
# launched it or a snapshot brought it. Ids are remembered so each launch is recorded once.
def record_launches(world):
    for missile in world.missiles:
        if missile.net_id not in world.launches_recorded:
            world.launches_recorded.add(missile.net_id)
            world.flight_record_for_ship(missile.owner).actions.append(
                {'t': world.time, 'type': 'missile', 'pos': (missile.pos_x, missile.pos_y)})
    for decoy in world.decoys:
        if decoy.net_id not in world.launches_recorded:
            world.launches_recorded.add(decoy.net_id)
            world.flight_record_for_ship(decoy.owner).actions.append(
                {'t': world.time, 'type': 'decoy', 'pos': (decoy.pos_x, decoy.pos_y)})


def _shifted(entries, start):
    return [{**entry, 't': entry['t'] - start} for entry in entries]


class ReplayState:
    def __init__(self, world):
        self.asteroids = list(world.asteroids)
        self.derelicts = list(world.derelicts)
        self.width = world.width
        self.height = world.height
        # Copies, with time counted from the first entry so the replay starts at 0 seconds
        records = list(world.flight_records.values())
        paths = [path for record in records for path in record.missile_positions.values()]
        entries = [entry for record in records for entry in record.positions + record.actions]
        entries += [entry for path in paths for entry in path]
        start = min((entry['t'] for entry in entries), default=0.0)
        self.pilots = [(record.callsign, _shifted(record.positions, start), _shifted(record.actions, start))
                       for record in records]
        self.missile_paths = [_shifted(path, start) for path in paths]
        self.end_time = max((entry['t'] for _, positions, actions in self.pilots for entry in positions + actions),
                            default=0.0)
        missile_end = max((path[-1]['t'] for path in self.missile_paths if path), default=0.0)
        self.end_time = max(self.end_time, missile_end)
        self.progress = 0.0  # seconds into the replay
        self.playing = False

    def update(self, dt):
        if not self.playing:
            return
        self.progress = min(self.progress + dt * PLAYBACK_SPEED, self.end_time)
        if self.progress >= self.end_time:
            self.playing = False

    def play_pause(self):
        if self.progress >= self.end_time:
            self.progress = 0.0  # a finished replay starts again from the top
        self.playing = not self.playing

    def step_forward(self):
        self.playing = False
        index = math.floor(self.progress / POSITION_RECORD_SECONDS) + 1
        self.progress = min(index * POSITION_RECORD_SECONDS, self.end_time)

    def step_back(self):
        self.playing = False
        index = math.ceil(self.progress / POSITION_RECORD_SECONDS) - 1
        self.progress = max(index * POSITION_RECORD_SECONDS, 0.0)
