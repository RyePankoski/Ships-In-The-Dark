from config.constants import POSITION_RECORD_SECONDS
from utility.timer import Timer


# One pilot's flight. The World keeps these by player_id, not the ship, so the history
# is still there after the pilot leaves and their ship is removed. The entry types are
# described in core/replay.py.
class FlightRecord:
    def __init__(self, callsign):
        self.callsign = callsign
        self.positions = []  # {'t', 'pos'}, one every POSITION_RECORD_SECONDS
        self.actions = []
        self.missile_positions = {}  # net_id -> [{'t', 'pos'}], one path per missile
        self.last_center = None
        self.sample_timer = Timer()

    def sample(self, center, dt, t):
        if not self.sample_timer.is_running():
            self.sample_timer.start(POSITION_RECORD_SECONDS)
            self.positions.append({'t': t, 'pos': center})
        else:
            self.sample_timer.update(dt)
