import math

# Samples per second while playing. One sample is POSITION_RECORD_SECONDS of flight.
PLAYBACK_SAMPLES_PER_SECOND = 2.0


# Each entry in ship.position_record is a dict with a 'type' and a 'pos':
#   {'type': 'pos', 'pos': (x, y)}          a sample of where the ship was
#   {'type': 'blink_start', 'pos': (x, y)}  where the ship jumped from
#   {'type': 'blink_end', 'pos': (x, y)}    where the ship landed
#   {'type': 'missile_fired', 'pos': (x, y)} where the ship fired a missile (added in World.fire_missile)

def record_flights(world, dt):
    for ship in world.ships:
        if ship.was_blinking and not ship.blinking:
            # The jump happened between the last frame and this one, so the departure is last frame's centre
            ship.position_record.append({'type': 'blink_start', 'pos': ship.last_center})
            ship.position_record.append({'type': 'blink_end', 'pos': ship.rect.center})
        ship.was_blinking = ship.blinking
        ship.record_position(dt)
        ship.last_center = ship.rect.center


class ReplayState:
    def __init__(self, world):
        self.asteroids = list(world.asteroids)
        self.derelicts = list(world.derelicts)
        self.width = world.width
        self.height = world.height
        # Copies: the records are ours to show now, even if the world is replaced later
        self.pilots = [(world.callsigns.get(ship.player_id, f"PILOT-{ship.player_id}"), list(ship.position_record))
                       for ship in world.ships]
        self.last_sample = max((len(path) for _, path in self.pilots), default=1) - 1
        self.progress = 0.0
        self.playing = False

    def update(self, dt):
        if not self.playing:
            return
        self.progress = min(self.progress + dt * PLAYBACK_SAMPLES_PER_SECOND, self.last_sample)
        if self.progress >= self.last_sample:
            self.playing = False

    def play_pause(self):
        if self.progress >= self.last_sample:
            self.progress = 0.0  # a finished replay starts again from the top
        self.playing = not self.playing

    def step_forward(self):
        self.playing = False
        self.progress = min(math.floor(self.progress) + 1, self.last_sample)

    def step_back(self):
        self.playing = False
        self.progress = max(math.ceil(self.progress) - 1, 0)
