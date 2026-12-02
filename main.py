import sys

import pygame
from core.root import Root
from asset_handlers.crt import crt
from config import theme
from config.constants import REF_HZ
from utility.paths import asset_dir


def shutdown():
    pygame.quit()
    sys.exit()


def main():
    pygame.init()
    clock = pygame.time.Clock()

    pygame.display.set_caption("Ships In The Dark")
    pygame.display.set_icon(pygame.image.load(str(asset_dir() / "pngs" / "ico.png")))

    size = 1920, 1080
    screen = pygame.display.set_mode()
    root = Root(screen)

    while True:
        dt = clock.tick(REF_HZ) / 1000
        events = pygame.event.get()

        for event in events:
            if event.type == pygame.QUIT:
                shutdown()
            if event.type == pygame.KEYDOWN and event.key == theme.CRT_TOGGLE_KEY:
                crt.toggle()

        root.run_root(dt, events, clock.get_fps())

        if root.exit_requested:
            shutdown()


if __name__ == "__main__":
    main()
