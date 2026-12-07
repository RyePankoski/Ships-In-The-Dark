# Units: distances in world units (pixels), speeds in units per second,
# accelerations in units per second squared, angles in degrees, times in seconds.


# ---------------------------------------------------------------------------
# Flight window
# ---------------------------------------------------------------------------
VIEW_ZOOM = 0.8  # screen pixels per world unit in the flight window; smaller shows more space
SPECTATE_PAN_SPEED = 900  # world units per second the free camera moves at full zoom
SPECTATE_MIN_ZOOM = 0.5  # the free camera can zoom out to half the flight window's scale

# ---------------------------------------------------------------------------
# Ship handling
# ---------------------------------------------------------------------------
SHIP_CENTRE_OFFSET = 100  # the ship's rect is 200 square with (pos_x, pos_y) at its top-left, and collisions use its centre
SHIP_THRUST = 70  # acceleration along the nose while thrusting
SHIP_MAX_SPEED = 180
SPRINT_MAX_SPEED = SHIP_MAX_SPEED * 1.5
THROTTLED_SPEED = SHIP_MAX_SPEED / 2
RETRO_THRUST_FRACTION = 0.5
RADAR_CROSS_SECTION = 100

SHIP_TURN_RATE = 150  # top turn rate, degrees per second
SHIP_TURN_ACCEL = 600  # how quickly the turn rate eases toward its target, degrees per second squared
SHIP_TURN_SLOWDOWN = 0.4  # fraction of turn rate lost at full speed, so fast ships arc wider

FLIGHT_ASSIST_DRAG = 0.4  # coasting bleed per second with the dampener on
DRIFT_DRAG = 0.0  # coasting bleed per second with the dampener off (0 = pure drift, no speed loss)
BRAKE_DRAG = 1.0  # per second while braking (tab)

# ---------------------------------------------------------------------------
# Ship fuel and health
# ---------------------------------------------------------------------------
SHIP_MAX_FUEL = 501
SHIP_MAX_HEALTH = 100
LOW_FUEL_FRACTION = 0.1  # low-fuel warning when the tank falls to this fraction of SHIP_MAX_FUEL
BLINK_FUEL_THRESHOLD = 50  # blink drive needs more fuel than this to start a jump
FUEL_RATE = 20 / 45

# ---------------------------------------------------------------------------
# After-action replay
# ---------------------------------------------------------------------------
# How often each ship records its position for the after-action replay
POSITION_RECORD_SECONDS = 2
# A ship that moves farther than this between two frames has blinked. Same size as SNAP_DISTANCE,
# the gap the netcode treats as a teleport; SHIP_MAX_SPEED moves far less than this in a frame.
BLINK_JUMP_DISTANCE = 400

# ---------------------------------------------------------------------------
# Power draw
# ---------------------------------------------------------------------------
# Switches that change a ship's power draw. The owning player sets them; the server applies them.
POWER_FLAGS = ('laser_on', 'prox_scan_on', 'blinking', 'deep_field_on', 'dampening', 'material_assessor_on', 'radar_scan_on', 'range_bands_on', 'jamming', 'sprinting')

# Draw from ship systems
THRUST_DRAW = 2
BRAKING_DRAW = 2
DAMPENING_DRAW = 0.75
TURNING_DRAW = 0.25
BLINKING_DRAW = 50
JAMMING_DRAW = 5
MINING_DRAW = 2
SPRINT_DRAW = 6

# Draw from instruments
LASER_DRAW = 1
# this is a very strong instrument now
DEEP_FIELD_DRAW = 2
PROXIMITY_SCAN_DRAW = 0.1
RADAR_SCAN_DRAW = 0.25
RANGE_BANDS_DRAW = 0.8
MATERIAL_ASSESSOR_DRAW = 0.25

HIGH_USE = 8  # total draw at or above this shows the "WARNING, HIGH DRAW!" readout

# ---------------------------------------------------------------------------
# Sensors
# ---------------------------------------------------------------------------
# Be careful with these values, can cause major lag.
RADAR_PULSE_RANGE = 4000
RADAR_PULSE_SPEED = 40
CLOSE_RANGE_SCAN_RANGE = 800

CORRIDOR_DEPTH = 8000  # deep field scan configuration
CORRIDOR_WIDTH = 2000

LASER_RANGE = 5000  # laser assessor and material assessor
LASER_STEP = 4  # laser assessor sampling step
LASER_DWELL_TIME = 0.4

# ---------------------------------------------------------------------------
# Countermeasures
# ---------------------------------------------------------------------------
HALF_WIDTH = 10  # jammer: degrees either side of `angle`
JAMMING_RANGE = 1500  # jammer reach
JAMMING_VISIBILITY_FACTOR = 25
SPRITE_RANDOM_OFFSET = 100

# ---------------------------------------------------------------------------
# Blink drive
# ---------------------------------------------------------------------------
CHARGE_SECONDS = 5.5  # was 3: 2.5 seconds longer
ARRIVAL_SECONDS = 2

# ---------------------------------------------------------------------------
# Weapons: missiles
# ---------------------------------------------------------------------------
MISSILE_THRUST = 400
MISSILE_MAX_SPEED = 1000
MISSILE_FUEL = 25
MISSILE_FUEL_USE_RATE = 5
TOTAL_MISSILES = 10
MISSILE_DAMAGE = 51
MISSILE_COOLDOWN = 5

TIME_OOB = 10

# seconds of fuel = missile_fuel/missile_fuel_use_rate
#

# Missile obstacle avoidance (single-feeler steering)
MISSILE_FEELER_LENGTH = 200  # how far ahead the missile looks for rocks
MISSILE_FEELER_STEP = 25  # sample spacing; keep < GRID_SIZE so no cell is skipped
MISSILE_AVOID_CLEARANCE = 250  # berth given to a rock; tune to visible missile size
MISSILE_AVOID_WEIGHT = 1.0  # 1.0 = up to ~45 deg deflection from straight-at-target
MISSILE_AVOID_SMOOTH = 0.15  # 0.1 = heavy smoothing (gliding), 0.4 = snappier
MISSILE_TURN_RATE = 120  # max heading change in degrees per second

# ---------------------------------------------------------------------------
# Weapons: bullets
# ---------------------------------------------------------------------------
BULLET_SPEED = 600
BULLET_LIFETIME = 2
BULLET_DAMAGE = 2
BULLET_HIT_RADIUS = 25  # a pirate bullet hurts a ship it passes within this many pixels of its center

# ---------------------------------------------------------------------------
# Decoys
# ---------------------------------------------------------------------------
TOTAL_DECOYS = 3
DECOY_LIFETIME = 30

# ---------------------------------------------------------------------------
# Chaff
# ---------------------------------------------------------------------------
TOTAL_CHAFF = 100
CHAFF_LIFETIME = 4

# 1/n in this case
SHAKE_CHANCE = 20

# ---------------------------------------------------------------------------
# Enemy AI
# ---------------------------------------------------------------------------
LOOKAHEAD = 200  # how far the AI's feeler reaches for rocks
AI_ROCK_DAMAGE = 5  # health an AI ship loses each step it touches a rock; it bounces off instead of dying
AVOID_FRONT_ANGLE = 165  # half-width of the cone in front of the AI; a rock stays "in front" until it's nearly behind
AI_SIDEWAYS_DRAG = 3.0  # per second bleed of the AI's sideways drift, stronger than the player's dampener
AVOID_MARGIN = 40  # extra clearance a rock needs before the AI stops avoiding it, so it doesn't re-detect on the next frame

# ---------------------------------------------------------------------------
# Mining laser: locks the nearest mine able rock in range and burns it away
# ---------------------------------------------------------------------------
MINING_RANGE = 200  # center to center, world units
MINING_TIME = 8.0  # seconds of beam on one rock
MINING_FUEL_YIELD = SHIP_MAX_FUEL / 2  # fuel from an icy rock
MINING_MISSILE_YIELD = 1
MINING_DECOY_YIELD = 1
MINING_CHAFF_YIELD = 20

# What each mine able material pays out. Anything not listed can't be mined.
MINING_YIELD = {'icy': ['fuel'], 'metallic': ['missile', 'decoy'], 'semi-metallic': ['hull', 'chaff'], 'advanced_composite_type_n': ['hull', 'missile', 'decoy', 'fuel', 'chaff']}

# ---------------------------------------------------------------------------
# World
# ---------------------------------------------------------------------------
# World size, rock count, drones and pirates are per match: see simulation/settings.py
GRID_SIZE = 500

# Asteroid radii are rolled between these when the world is generated
MIN_ROCK_RADIUS = 50
MAX_ROCK_RADIUS = 100

# Ids below this are player ships (1, 2, ...). Everything else the world creates
# gets an id from FIRST_OBJECT_ID upwards.
FIRST_OBJECT_ID = 1000

SINGLE_PLAYER_SPAWN = (500, 500)
SINGLE_PLAYER_ENEMY_SPAWN = (500, 600)

# ---------------------------------------------------------------------------
# Networking and timing
# ---------------------------------------------------------------------------

MAX_MESSAGE_BYTES = 65536
PORT = 27015
# Team numbers a pilot can pick in the lobby. A team only changes the compass and the
# green dots; it doesn't change who can hit whom. Every pilot starts with no team (None).
TEAMS = (1, 2, 3)
SHIPS = ('dirge', 'frigate', 'sparrow', 'interceptor', 'lacuna', 'fighter')
TEAM_CHOICES = (None, *TEAMS)
SHIP_CHOICES = (None, *SHIPS)
TICK_RATE = 25  # server simulation steps per second
BROADCAST_RATE = 25
TICK_DT = 1 / TICK_RATE
# server state snapshots sent per second (independent of the frame rate)
REF_HZ = 60  # the frame rate the per-step ship handling constants were tuned at

# Client-side prediction (see simulation/snapshot.py)
SNAPSHOT_AGE = 0.06  # how old a snapshot is on arrival: one tick plus a LAN trip, roughly
SNAP_DISTANCE = 400  # a gap bigger than this (blink, respawn) is a teleport, not an error to ease out
CORRECTION_RATE = 10  # per second; the smaller the gap after a snapshot, the sooner it's gone
LOCAL_VELOCITY_BLEND = 0.25  # how far our own ship's heading/speed is pulled to the server's per snapshot

# ---------------------------------------------------------------------------
# Players
# ---------------------------------------------------------------------------
CALLSIGN_MAX = 20
CALLSIGN_CHARS = set("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-")

# The least visible your own ship can be to you (alpha 0-255). Enemies see the true visibility.
SELF_MIN_ALPHA = 25
