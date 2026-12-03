import pygame
from utility.input import copy_paste
from utility.timer import Timer

backspace_timer = Timer()


def blink_cursor():
    return "_" if pygame.time.get_ticks() // 500 % 2 == 0 else " "


def edit_text(events, text, allowed, max_len, on_type=None):
    """Apply this frame's typing to `text`: backspace, plus characters `allowed` accepts.
    `on_type` is called (no args) for each accepted keystroke."""

    # Handle copy-paste
    keys = pygame.key.get_pressed()
    if keys[pygame.K_LCTRL] and keys[pygame.K_v]:
        data = copy_paste()
        for c in data:
            if allowed(c):
                continue
            else:
                return "[INVALID ENTRY, RETRY]"
        return data

    # Otherwise, handle typing.
    for event in events:
        if event.type != pygame.KEYDOWN:
            continue
        if event.key == pygame.K_BACKSPACE:
            text = text[:-1]
            if on_type:
                on_type()
        elif event.unicode and allowed(event.unicode) and len(text) < max_len:
            text += event.unicode
            if on_type:
                on_type()

    return text
