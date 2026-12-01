from simulation.snapshot import apply_snapshot, make_snapshot
from simulation.world import World


def test_interference_flag_reaches_clients():
    server = World(seed=12345, with_npcs=True)
    zone = server.interference_zones[0]
    server.spawn_ship(1, x=zone.pos_x, y=zone.pos_y)
    server.spawn_ship(2, x=50, y=50)
    server.step({}, 0.016)

    client = World(seed=12345, with_npcs=False)
    apply_snapshot(client, make_snapshot(server), age=0.0, my_id=1)

    assert client.get_ship(1).in_interference_zone is True
    assert client.get_ship(2).in_interference_zone is False
