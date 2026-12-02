import os
from types import SimpleNamespace

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame

from asset_handlers.draw_ui import DrawUI
from config.constants import SPECTATE_MIN_ZOOM
from config.keybinds import Keybinds
from core.main_scene import MainScene
from simulation.world import World

pygame.init()


class _SilentAudio:
    def __getattr__(self, name):
        return lambda *args, **kwargs: None


def _dead_pilot_scene():
    screen = pygame.display.set_mode((1600, 900))
    world = World(seed=3, with_npcs=False)
    for player_id, alive in {1: False, 2: True, 3: True}.items():
        world.spawn_ship(player_id, is_ai=False, x=500 + player_id * 200, y=500)
        world.get_ship(player_id).alive = alive
    world.outcome = 'dead'
    config = SimpleNamespace(my_id=1, local=False, is_host=False)
    binds = Keybinds()
    return MainScene(screen, _SilentAudio(), world, config, DrawUI(screen, binds), binds)


def test_free_camera_starts_where_our_ship_died():
    scene = _dead_pilot_scene()
    scene.update(0.016, [])
    assert (scene.spectate_x, scene.spectate_y) == scene.player_ship.rect.center
    assert scene.spectate_zoom == 1.0


def test_zoom_out_stops_at_the_minimum_and_zoom_in_stops_at_full():
    scene = _dead_pilot_scene()
    scene.update(0.016, [])
    for _ in range(40):
        scene.zoom_spectate(-1)
    assert scene.spectate_zoom == SPECTATE_MIN_ZOOM
    for _ in range(40):
        scene.zoom_spectate(1)
    assert scene.spectate_zoom == 1.0


def test_mouse_wheel_zooms_out():
    scene = _dead_pilot_scene()
    scene.update(0.016, [])
    scene.update(0.016, [pygame.event.Event(pygame.MOUSEWHEEL, x=0, y=-1)])
    assert scene.spectate_zoom < 1.0


def test_zoomed_out_world_draws_and_restores_the_window():
    scene = _dead_pilot_scene()
    window = scene.draw_ui.screen
    scene.update(0.016, [])
    scene.zoom_spectate(-1)
    scene.draw()
    assert scene.draw_ui.screen is window
    assert scene.draw_game.screen is window
