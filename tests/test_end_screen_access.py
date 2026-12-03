import os
from types import SimpleNamespace

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame

from asset_handlers.draw_ui import DrawUI
from config.keybinds import Keybinds
from core.main_scene import MainScene
from simulation.world import World

pygame.init()  # Ship reads the desktop size; DrawUI loads fonts


class _SilentAudio:
    def __getattr__(self, name):
        return lambda *args, **kwargs: None


def _multiplayer_scene(alive_by_id):
    screen = pygame.display.set_mode((1600, 900))
    world = World(seed=3, with_npcs=False)
    for player_id, alive in alive_by_id.items():
        world.spawn_ship(player_id, is_ai=False, x=500 + player_id * 200, y=500)
        world.get_ship(player_id).alive = alive
    world.outcome = 'dead'
    config = SimpleNamespace(my_id=1, local=False, is_host=False)
    binds = Keybinds()
    return MainScene(screen, _SilentAudio(), world, config, DrawUI(screen, binds), binds)


def test_dead_pilot_spectates_while_two_others_fly():
    scene = _multiplayer_scene({1: False, 2: True, 3: True})
    scene.update(0.016, [])
    assert scene.view == 'spectate'


def test_dead_pilot_gets_replay_when_one_other_is_left():
    scene = _multiplayer_scene({1: False, 2: False, 3: True})
    scene.update(0.016, [])
    assert scene.view == 'replay'


def test_replay_starts_playing_by_itself_at_match_end():
    scene = _multiplayer_scene({1: False, 2: False, 3: False})
    scene.update(0.016, [])
    scene.draw()
    assert scene.replay is not None
    assert scene.replay.playing is True


def test_host_replay_screen_offers_back_to_lobby():
    scene = _multiplayer_scene({1: False, 2: False, 3: False})
    scene.is_host = True
    scene.update(0.016, [])
    scene.update_replay(0.016, [], clicks=('return_to_lobby',))
    assert scene.outcome == 'lobby'


def test_non_host_replay_screen_leaves_to_menu_only():
    scene = _multiplayer_scene({1: False, 2: False, 3: False})
    scene.update(0.016, [])
    scene.update_replay(0.016, [], clicks=('return_to_lobby',))
    assert scene.outcome is None
    scene.update_replay(0.016, [], clicks=('return_to_menu',))
    assert scene.outcome == 'menu'
