import os
from types import SimpleNamespace

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame

from asset_handlers.draw_ui import DrawUI
from core.replay import PLAYBACK_SPEED, ReplayState, record_flights
from simulation.flight_record import FlightRecord
from simulation.snapshot import apply_snapshot, make_snapshot
from config.constants import BLINK_JUMP_DISTANCE, POSITION_RECORD_SECONDS
from simulation.world import World, empty_command

pygame.display.init()  # Ship reads the desktop size on construction


def _sample(t, x, y):
    return {'t': t, 'pos': (x, y)}


def _blink(t, frm, to):
    return {'t': t, 'type': 'blink', 'from': frm, 'to': to}


def _action(t, kind, x, y):
    return {'t': t, 'type': kind, 'pos': (x, y)}


def _world(pilots):
    """pilots: a list of (positions, actions), one per pilot."""
    records = {}
    for i, (positions, actions) in enumerate(pilots):
        records[i] = FlightRecord(f"PILOT-{i}")
        records[i].positions = positions
        records[i].actions = actions
    return SimpleNamespace(asteroids=[], derelicts=[], width=1000, height=1000, flight_records=records)


def _flying_world():
    world = World(seed=1, with_npcs=False)
    world.asteroids.clear()
    world.spawn_ship(1, is_ai=False, x=500, y=500)
    return world


def _types(entries):
    return [entry['type'] for entry in entries]


def _timeline(positions, actions=()):
    return DrawUI._timeline(positions, list(actions))


def test_end_time_is_the_last_entry():
    replay = ReplayState(_world([([_sample(0, 0, 0), _sample(4, 9, 9)], [_action(7, 'missile', 1, 1)])]))
    assert replay.end_time == 7


def test_replay_starts_at_zero_seconds_whatever_the_world_clock_says():
    replay = ReplayState(_world([([_sample(100, 0, 0), _sample(104, 9, 9)], [])]))
    assert replay.pilots[0][1] == [_sample(0, 0, 0), _sample(4, 9, 9)]
    assert replay.end_time == 4


def test_replay_copies_the_records():
    world = _world([([_sample(0, 0, 0)], [])])
    replay = ReplayState(world)
    world.flight_records[0].positions.append(_sample(9, 99, 99))
    assert replay.pilots[0][1] == [_sample(0, 0, 0)]


def test_update_moves_the_progress_by_flight_time():
    replay = ReplayState(_world([([_sample(0, 0, 0), _sample(100, 1, 1)], [])]))
    replay.play_pause()
    replay.update(1.0)
    assert replay.progress == PLAYBACK_SPEED


def test_step_forward_and_back_land_on_sample_times():
    replay = ReplayState(_world([([_sample(0, 0, 0), _sample(20, 1, 1)], [])]))
    replay.progress = 3.0
    replay.step_forward()
    assert replay.progress == 2 * POSITION_RECORD_SECONDS
    replay.step_back()
    assert replay.progress == POSITION_RECORD_SECONDS
    replay.step_back()
    replay.step_back()
    assert replay.progress == 0


def test_step_forward_stops_at_the_end():
    replay = ReplayState(_world([([_sample(0, 0, 0), _sample(5, 1, 1)], [])]))
    for _ in range(10):
        replay.step_forward()
    assert replay.progress == replay.end_time == 5


def test_play_stops_at_the_end_and_play_again_restarts():
    replay = ReplayState(_world([([_sample(0, 0, 0), _sample(5, 1, 1)], [])]))
    replay.play_pause()
    replay.update(10.0)
    assert replay.progress == replay.end_time
    assert replay.playing is False
    replay.play_pause()
    assert replay.progress == 0.0
    assert replay.playing is True


def test_head_is_interpolated_by_time():
    timeline = _timeline([_sample(0, 0, 0), _sample(2, 100, 0), _sample(4, 100, 100)])
    assert DrawUI._track_runs(timeline, 0.0) == ([[(0, 0)]], [])
    assert DrawUI._track_runs(timeline, 1.0) == ([[(0, 0), (50, 0)]], [])
    assert DrawUI._track_runs(timeline, 3.0) == ([[(0, 0), (100, 0), (100, 50)]], [])
    assert DrawUI._track_runs(timeline, 4.0) == ([[(0, 0), (100, 0), (100, 100)]], [])


def test_an_action_does_not_change_the_line_or_its_speed():
    positions = [_sample(0, 0, 0), _sample(2, 100, 0), _sample(4, 200, 0)]
    plain = DrawUI._track_runs(_timeline(positions), 3.0)
    with_missile = DrawUI._track_runs(_timeline(positions, [_action(2.5, 'missile', 110, 0)]), 3.0)
    assert with_missile == plain == ([[(0, 0), (100, 0), (150, 0)]], [])


def test_jump_splits_the_line_and_pairs_both_sides():
    timeline = _timeline([_sample(0, 0, 0), _sample(2, 100, 0), _sample(4, 600, 500)],
                         [_blink(3, (120, 0), (500, 500))])
    runs, gaps = DrawUI._track_runs(timeline, 4.0)
    assert runs == [[(0, 0), (100, 0), (120, 0)], [(500, 500), (600, 500)]]
    assert gaps == [((120, 0), (500, 500))]


def test_head_runs_toward_the_departure_before_a_jump():
    timeline = _timeline([_sample(0, 0, 0), _sample(2, 100, 0), _sample(4, 600, 500)],
                         [_blink(3, (120, 0), (500, 500))])
    runs, gaps = DrawUI._track_runs(timeline, 2.5)
    assert runs == [[(0, 0), (100, 0), (110, 0)]]
    assert gaps == []


def test_gap_waits_for_its_landing_before_pairing():
    timeline = _timeline([_sample(0, 0, 0), _sample(2, 100, 0)], [_blink(3, (120, 0), (500, 500))])
    runs, gaps = DrawUI._track_runs(timeline, 3.0)
    assert runs == [[(0, 0), (100, 0), (120, 0)], [(500, 500)]]
    assert gaps == [((120, 0), (500, 500))]


def test_each_jump_gets_its_own_pair():
    timeline = _timeline([_sample(0, 0, 0)],
                         [_blink(1, (0, 0), (10, 10)), _blink(3, (20, 20), (30, 30))])
    _, gaps = DrawUI._track_runs(timeline, 5.0)
    assert gaps == [((0, 0), (10, 10)), ((20, 20), (30, 30))]


def test_action_marks_appear_once_the_progress_reaches_them():
    actions = [_action(2, 'missile', 50, 0), _action(4, 'decoy', 70, 0)]
    assert DrawUI._action_marks(actions, 'missile', 1.0) == []
    assert DrawUI._action_marks(actions, 'missile', 2.0) == [(50, 0)]
    assert DrawUI._action_marks(actions, 'decoy', 3.0) == []
    assert DrawUI._action_marks(actions, 'decoy', 4.0) == [(70, 0)]


def test_track_runs_handles_empty_flight():
    assert DrawUI._track_runs([], 3.0) == ([], [])


def test_a_move_farther_than_the_jump_distance_is_recorded_as_a_blink():
    world = _flying_world()
    ship = world.get_ship(1)
    world.time = 0.0
    record_flights(world, 0.05)
    departure = ship.rect.center
    ship.pos_x += BLINK_JUMP_DISTANCE + 1
    ship.update_rect()
    world.time = 1.0
    record_flights(world, 0.05)
    assert world.flight_records[1].actions == [
        {'t': 1.0, 'type': 'blink', 'from': departure, 'to': ship.rect.center}]


def test_a_cancelled_charge_records_no_jump():
    world = _flying_world()
    ship = world.get_ship(1)
    for _ in range(5):  # charging for a while...
        ship.blinking = True
        record_flights(world, 0.05)
    ship.blinking = False  # ...then cancelled: the ship never moved
    record_flights(world, 0.05)
    assert world.flight_records[1].actions == []


def test_history_survives_the_pilot_leaving():
    world = _flying_world()
    record_flights(world, 0.05)
    world.remove_ship(1)
    record_flights(world, 0.05)
    assert world.get_ship(1) is None
    assert len(world.flight_records[1].positions) == 1


def test_jump_is_recorded_at_the_landing_with_its_departure():
    world = World(seed=1, with_npcs=False)
    world.asteroids.clear()
    world.spawn_ship(1, is_ai=False, x=500, y=500)
    ship = world.get_ship(1)
    for frame in range(240):
        world.time = frame * 0.05
        record_flights(world, 0.05)
        if frame == 120:
            ship.pos_x, ship.pos_y = 3000, 3000  # the jump, as do_action('blink') does it
            ship.update_rect()
    blink = world.flight_records[1].actions[0]
    assert blink['from'] == (600, 600)  # the centre it jumped from
    assert blink['to'] == (3100, 3100)  # the centre it landed on


def test_firing_a_missile_adds_a_missile_action():
    world = World(seed=1, with_npcs=False)
    world.asteroids.clear()
    world.spawn_ship(1, is_ai=False, x=500, y=500)
    world.spawn_ship(2, is_ai=False, x=900, y=900)
    world.time = 3.0
    world.fire_missile(world.get_ship(1), world.get_ship(2))
    record_flights(world, 0.05)
    assert world.flight_records[1].actions == [{'t': 3.0, 'type': 'missile', 'pos': (600, 600)}]


def test_launching_a_decoy_adds_a_decoy_action():
    world = _flying_world()
    ship = world.get_ship(1)
    world.time = 2.0
    world.do_action(ship, {'type': 'decoy'})
    record_flights(world, 0.05)
    assert world.flight_records[1].actions == [{'t': 2.0, 'type': 'decoy', 'pos': (600, 600)}]


def test_a_launch_is_recorded_once():
    world = _flying_world()
    world.do_action(world.get_ship(1), {'type': 'decoy'})
    record_flights(world, 0.05)
    record_flights(world, 0.05)
    assert _types(world.flight_records[1].actions) == ['decoy']


def test_client_builds_flight_record_from_snapshots():
    server = World(seed=1, with_npcs=False)
    server.asteroids.clear()
    server.spawn_ship(1, is_ai=False, x=500, y=500)
    client = World(seed=1, with_npcs=False)
    client.asteroids.clear()

    for _ in range(int(35 / 0.05)):  # 35 seconds at 20 frames a second
        server.step({1: empty_command()}, 0.05)
        apply_snapshot(client, make_snapshot(server), age=0.0)
        client.time = server.time  # sync_world does this in the game
        record_flights(client, 0.05)

    samples = len(client.flight_records[1].positions)
    assert 35 // POSITION_RECORD_SECONDS <= samples <= 35 // POSITION_RECORD_SECONDS + 3
    assert not server.flight_records  # the server doesn't sample flights
    assert ReplayState(client).end_time >= 30


def test_client_sees_a_missile_and_a_decoy_from_the_snapshot():
    server = World(seed=1, with_npcs=False)
    server.asteroids.clear()
    server.spawn_ship(1, is_ai=False, x=500, y=500)
    server.spawn_ship(2, is_ai=False, x=900, y=900)
    client = World(seed=1, with_npcs=False)
    client.asteroids.clear()

    for frame in range(10):
        if frame == 3:
            server.fire_missile(server.get_ship(1), server.get_ship(2))
            server.do_action(server.get_ship(1), {'type': 'decoy'})
        server.step({1: empty_command(), 2: empty_command()}, 0.05)
        apply_snapshot(client, make_snapshot(server), age=0.0)
        client.time = server.time  # sync_world does this in the game
        record_flights(client, 0.05)

    actions = client.flight_records[1].actions
    assert _types(actions) == ['missile', 'decoy']
    assert all(action['pos'] is not None for action in actions)


def test_client_sees_a_blink_from_the_snapshot():
    server = World(seed=1, with_npcs=False)
    server.asteroids.clear()
    server.spawn_ship(1, is_ai=False, x=500, y=500)
    client = World(seed=1, with_npcs=False)
    client.asteroids.clear()

    for frame in range(60):
        if frame == 40:
            server_ship = server.get_ship(1)
            server_ship.pos_x, server_ship.pos_y = 2000, 2000  # the server jumps; the client only sees the snapshot
            server_ship.update_rect()
        server.step({1: empty_command()}, 0.05)
        apply_snapshot(client, make_snapshot(server), age=0.0)
        record_flights(client, 0.05)

    assert _types(client.flight_records[1].actions).count('blink') == 1
