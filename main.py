import sys

import pygame
from core.root import Root
from asset_handlers.crt import crt
from config import theme
from config.constants import REF_HZ
from utility.paths import asset_dir
from utility.paths import setup_logging
import logging


def shutdown():
    pygame.quit()
    sys.exit()


def main():
    setup_logging()
    pygame.init()
    clock = pygame.time.Clock()

    pygame.display.set_caption("Ships In The Dark")
    pygame.display.set_icon(pygame.image.load(str(asset_dir() / "pngs" / "game" / "ico.png")))

    size = 1920, 1080
    screen = pygame.display.set_mode()
    root = Root(screen)

    try:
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

    except Exception:
        logging.exception("Crash")
        raise


if __name__ == "__main__":
    main()
