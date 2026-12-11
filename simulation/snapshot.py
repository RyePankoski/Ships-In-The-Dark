import math

from objects.deployables.chaff import Chaff
from objects.deployables.decoy import Decoy
from objects.ships.lurker import Lurker
from objects.world_objects.drone import Drone
from objects.world_objects.fog import Fog
from objects.world_objects.mining_vessel import MiningVessel
from objects.deployables.weapons.missiles.missile import Missile
from objects.deployables.weapons.rockets.rocket import Rocket
from objects.ships.ship import Ship
from objects.ships.dirge import Dirge
from objects.ships.ledger import Ledger
from objects.ships.prowler import Prowler
from objects.ships.hex import Hex
from objects.ships.lacuna import Lacuna
from objects.ships.sparrow import Sparrow

from config.constants import SNAP_DISTANCE, LOCAL_VELOCITY_BLEND

INT = 'int'
BOOL = 'bool'
STR = 'str'

# The fields a client keeps moving itself between snapshots; see apply_snapshot
MOTION_FIELDS = {'pos_x', 'pos_y', 'dir_x', 'dir_y', 'vel_x', 'vel_y', 'speed', 'heading'}

SHIP_FIELDS = (
    ('pos_x', 1), ('pos_y', 1), ('dir_x', 3), ('dir_y', 3), ('speed', 1), ('heading', 1),
    ('thrusting', BOOL), ('health', 1), ('health_low', BOOL), ('total_decoys', INT),
    ('alive', BOOL), ('wreckage_alive', BOOL),
    ('painted', BOOL), ('locked_on_by_missile', BOOL), ('catastrophic_warning', BOOL),
    ('jammed', BOOL), ('took_damage', BOOL), ('mining_vessel_sees_you', BOOL), ('blinking', BOOL),
    ('fuel', 1), ('current_draw', 2), ('low_fuel', BOOL), ('total_chaff', INT),
    ('mining_on', BOOL), ('mining_target', INT), ('mining_progress', 2),
    ('drop_lock', BOOL), ('visibility', INT), ('cloaking_value', 1), ('shrink', INT),
    ('in_interference_zone', BOOL), ('callsign', STR), ('sprinting', BOOL),
    ('oob', BOOL), ('time_oob', 0), ('ship_class', STR), ('laser_heading', INT), ('close_range_scan_range', INT),
    ('fog_level', INT), ('killed_by', STR)
)

# Client-side ship class for each class name the server sends
SHIP_CLASSES = {
    'dirge': Dirge,
    'ledger': Ledger,
    'prowler': Prowler,
    'hex': Hex,
    'lacuna': Lacuna,
    'sparrow': Sparrow,
    'lurker': Lurker,
}
MISSILE_FIELDS = (
    ('pos_x', 1), ('pos_y', 1), ('vel_x', 3), ('vel_y', 3), ('heading', 1), ('speed', 1),
    ('fuel', 1), ('owner', INT), ('alive', BOOL), ('health', INT),
)
ROCKET_FIELDS = (
    ('pos_x', 1), ('pos_y', 1), ('vel_x', 3), ('vel_y', 3), ('heading', 1),
    ('fuel', 1), ('player_id', INT), ('alive', BOOL), ('kind', STR)
)

DECOY_FIELDS = (('pos_x', 1), ('pos_y', 1), ('dir_x', 3), ('dir_y', 3), ('speed', 1), ('owner', INT), ('health', INT))
CHAFF_FIELDS = (('pos_x', 1), ('pos_y', 1), ('dir_x', 3), ('dir_y', 3), ('speed', 1), ('lifetime', 1))

# Drones and pirates are sent as positions only: they are slow, and the client just places them
DRONE_FIELDS = (('pos_x', 1), ('pos_y', 1), ('am_mining', BOOL), ('health', INT))
PIRATE_FIELDS = (('pos_x', 1), ('pos_y', 1), ('heading', 1), ('resting', BOOL))
FOG_FIELDS = (('pos_x', 1), ('pos_y', 1), ('dir_x', 1), ('dir_y', 1), ('speed', INT))


def make_snapshot(world):
    return {
        # Each ship's weapons go on the end, see _weapons_state
        'ships': [_pack(ship, SHIP_FIELDS, ship.player_id) + [_weapons_state(ship)] for ship in world.ships],
        # The missile's target id goes on the end
        'missiles': [
            _pack(m, MISSILE_FIELDS, m.net_id) + [getattr(m.target, 'net_id', None)]
            for m in world.missiles
        ],
        'rockets': [_pack(m, ROCKET_FIELDS, m.net_id) for m in world.rockets],
        'decoys': [_pack(d, DECOY_FIELDS, d.net_id) for d in world.decoys],
        'drones': [_pack(d, DRONE_FIELDS, d.net_id) for d in world.drones],
        'pirates': [_pack(p, PIRATE_FIELDS, p.net_id) for p in world.pirates],
        'chaff_list': [_pack(p, CHAFF_FIELDS, p.net_id) for p in world.chaff_list],
        'fog': [_pack(p, FOG_FIELDS, p.net_id) for p in world.fogs],

    }


def apply_snapshot(world, snapshot, age=0.0, my_id=None):
    ships = [_unpack(row, SHIP_FIELDS) for row in snapshot['ships']]
    _sync_list(world.ships, ships, SHIP_FIELDS,
               lambda d: SHIP_CLASSES.get(d['ship_class'], Ship)(d['pos_x'], d['pos_y'], player_id=d['id']),
               key='player_id',
               age=age, mine=my_id)

    for ship in world.ships:
        ship.update_rect()

    for data in ships:
        ship = world.get_ship(data['id'])
        if ship is not None:
            _apply_weapons(ship, data['extra'][0], is_mine=(data['id'] == my_id))

    chaff = [_unpack(row, CHAFF_FIELDS) for row in snapshot['chaff_list']]

    _sync_list(world.chaff_list, chaff, CHAFF_FIELDS,
               lambda d: Chaff(d['pos_x'], d['pos_y'], d['dir_x'], d['dir_y'], d['speed']),
               age=age)

    decoys = [_unpack(row, DECOY_FIELDS) for row in snapshot['decoys']]
    _sync_grids(world.decoys, decoys, DECOY_FIELDS,
                lambda d: Decoy(d['pos_x'], d['pos_y'], d['dir_x'], d['dir_y'], d['speed'], d['owner']),
                age=age)

    fogs = [_unpack(row, FOG_FIELDS) for row in snapshot['fog']]
    _sync_list(world.fogs, fogs, FOG_FIELDS, lambda d: Fog(d['pos_x'], d['pos_y'], d['dir_x'], d['dir_y'], d['speed']),
               age=age)

    missiles = [_unpack(row, MISSILE_FIELDS) for row in snapshot['missiles']]

    targets = {d['id']: d['extra'][0] for d in missiles}

    _sync_grids(world.missiles, missiles, MISSILE_FIELDS,
                lambda d: Missile(d['pos_x'], d['pos_y'], 0, 0, None, d['owner']),
                age=age)
    for missile in world.missiles:
        missile.target = world.find_object_by_id(targets[missile.net_id])

    rockets = [_unpack(row, ROCKET_FIELDS) for row in snapshot['rockets']]
    _sync_grids(world.rockets, rockets, ROCKET_FIELDS,
                lambda d: Rocket(d['pos_x'], d['pos_y'], d['vel_x'], d['vel_y'], d['heading'], d['player_id']),
                age=age)

    _sync_npcs(world.drones, snapshot.get('drones', []), DRONE_FIELDS, lambda d: Drone(d['pos_x'], d['pos_y']))
    _sync_npcs(world.pirates, snapshot.get('pirates', []), PIRATE_FIELDS,
               lambda d: MiningVessel(d['pos_x'], d['pos_y'], speed=40))


def _weapons_state(ship):
    """[index of the equipped launcher, [ammo, cooling_down, timer] for each launcher in order]"""
    launchers = [[weapon.ammo, 1 if weapon.cooling_down else 0, round(weapon.timer, 2)]
                 for weapon in ship.available_weapons]
    return [ship.weapon_index, launchers]


def _apply_weapons(ship, state, is_mine):
    index, launchers = state
    # Our own selection is ours: the wheel changes it at once, and the server catches up
    if not is_mine and ship.available_weapons:
        ship.weapon_index = index
        ship.equipped_weapon = ship.available_weapons[index]
    for weapon, (ammo, cooling_down, timer) in zip(ship.available_weapons, launchers):
        weapon.ammo = ammo
        weapon.cooling_down = bool(cooling_down)
        weapon.timer = timer


def _sync_npcs(grid, rows, fields, create):
    """Rebuild a grid-keyed group of drones or pirates from the server's list. These don't
    ease between snapshots: they're slow, so placing them where the server says is close enough."""
    existing = {obj.net_id: obj for obj in grid}
    grid.clear()
    for row in rows:
        data = _unpack(row, fields)
        obj = existing.get(data['id'])
        if obj is None:
            obj = create(data)
            obj.net_id = data['id']
        for name, _ in fields:
            setattr(obj, name, data[name])
        if hasattr(obj, 'update_rect'):
            obj.update_rect()
        grid.add_to_grid(obj)


def _pack(obj, fields, object_id):
    row = [object_id]
    for name, kind in fields:
        value = getattr(obj, name)
        if kind == BOOL:
            row.append(1 if value else 0)
        elif kind == INT or kind == STR:
            row.append(value)
        else:
            row.append(round(value, kind))
    return row


def _unpack(row, fields):
    """[id, v, v, ...] -> {'id': id, name: value, ..., 'extra': [anything after]}"""
    data = {'id': row[0]}
    for (name, kind), value in zip(fields, row[1:]):
        data[name] = bool(value) if kind == BOOL else value
    data['extra'] = row[1 + len(fields):]
    return data


def _sync_list(objects, dicts, fields, create, key='net_id', age=0.0, mine=None):
    existing = {getattr(obj, key): obj for obj in objects}
    seen = set()
    for data in dicts:
        obj = existing.get(data['id'])
        if obj is None:
            obj = create(data)
            if key == 'net_id':
                obj.net_id = data['id']
            objects.append(obj)
            _copy_fields(obj, data, fields)
        else:
            _reconcile(obj, data, fields, age, is_mine=(data['id'] == mine and key == 'player_id'))
        seen.add(data['id'])
    objects[:] = [obj for obj in objects if getattr(obj, key) in seen]


def _sync_grids(grid, dicts, fields, create, age=0.0):
    existing = {obj.net_id: obj for obj in grid}
    seen = set()
    for data in dicts:
        obj = existing.get(data['id'])
        if obj is None:
            obj = create(data)
            obj.net_id = data['id']
            _copy_fields(obj, data, fields)
            grid.add_to_grid(obj)
        else:
            _reconcile(obj, data, fields, age, is_mine=False)
            grid.move(obj)
        seen.add(data['id'])
    for obj in existing.values():
        if obj.net_id not in seen:
            grid.remove(obj)


def _copy_fields(obj, data, fields):
    for name, _ in fields:
        setattr(obj, name, data[name])
    obj.err_x = obj.err_y = 0.0


def _reconcile(obj, data, fields, age, is_mine):
    # Where the server says it is now: its position, carried on by the snapshot's age
    if 'vel_x' in data:
        vel_x, vel_y = data['vel_x'], data['vel_y']
    else:
        vel_x, vel_y = data['dir_x'] * data['speed'], data['dir_y'] * data['speed']
    target_x = data['pos_x'] + vel_x * age
    target_y = data['pos_y'] + vel_y * age

    # Whatever isn't about motion is simply the server's
    for name, _ in fields:
        if name not in MOTION_FIELDS:
            setattr(obj, name, data[name])

    gap_x, gap_y = target_x - obj.pos_x, target_y - obj.pos_y
    if math.hypot(gap_x, gap_y) > SNAP_DISTANCE:
        for name in MOTION_FIELDS & data.keys():
            setattr(obj, name, data[name])
        obj.pos_x, obj.pos_y = target_x, target_y
        obj.err_x = obj.err_y = 0.0
        return

    obj.err_x, obj.err_y = gap_x, gap_y
    for name in MOTION_FIELDS - {'pos_x', 'pos_y'}:
        if name not in data:
            continue
        if is_mine and name == 'heading':
            # Same idea as the steering fields, but an angle, so blend the short way round
            diff = (data[name] - obj.heading + 180) % 360 - 180
            obj.heading = (obj.heading + diff * LOCAL_VELOCITY_BLEND) % 360
        elif is_mine and name in ('dir_x', 'dir_y', 'speed'):
            # We're steering this one: ease toward the server instead of adopting it
            current = getattr(obj, name)
            setattr(obj, name, current + (data[name] - current) * LOCAL_VELOCITY_BLEND)
        else:
            setattr(obj, name, data[name])
