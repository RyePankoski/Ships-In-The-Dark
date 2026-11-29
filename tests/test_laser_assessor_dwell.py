from types import SimpleNamespace

from instruments.instrument import SharedInstrumentReferences
from instruments.laser_assessor import LaserAssessor


class _Silent:
    def __getattr__(self, name):
        return lambda *args, **kwargs: None


def _assessor():
    ship = SimpleNamespace(center=(0, 0), jammed=False)
    return LaserAssessor(SharedInstrumentReferences(ship, None, _Silent()))


def _contact(moving):
    return SimpleNamespace(kind='ship', center=(300, 400), moving=moving)


def test_moving_ship_held_on_same_pixel_still_reads_as_enemy():
    assessor = _assessor()
    contact = _contact(moving=True)
    results = [assessor.assess_target(300, 400, contact, 0.1)[0] for _ in range(10)]
    assert results[-1] == "ENEMY SHIP"
    assert assessor.see_enemy is True


def test_parked_ship_reads_as_static_and_resets_dwell():
    assessor = _assessor()
    contact = _contact(moving=False)
    results = [assessor.assess_target(300, 400, contact, 0.1)[0] for _ in range(10)]
    assert set(results) == {"STATIC"}
    assert assessor.dwell_timer == 0
