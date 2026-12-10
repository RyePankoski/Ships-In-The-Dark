from config.constants import CALLSIGN_CHARS, CALLSIGN_MAX
import win32clipboard
import pygame


def key_pressed(events, *keys):
    return any(event.type == pygame.KEYDOWN and event.key in keys for event in events)


def copy_paste():
    win32clipboard.OpenClipboard()
    data = win32clipboard.GetClipboardData()
    win32clipboard.CloseClipboard()
    return data


def key_held(*keys):
    pressed = pygame.key.get_pressed()
    return any(pressed[key] for key in keys)


def held_movement(brake_key):
    # 'tab' is the brake input the server reads; it follows the player's brake binding
    return {'up': key_held(pygame.K_w), 'down': key_held(pygame.K_s),
            'left': key_held(pygame.K_a), 'right': key_held(pygame.K_d),
            'left_shift': key_held(pygame.K_LSHIFT), 'tab': key_held(brake_key)}


def clean_callsign(text):
    """Upper case, letters/digits/dashes only, at most CALLSIGN_MAX long."""
    text = str(text or "").upper()
    return "".join(c for c in text if c in CALLSIGN_CHARS)[:CALLSIGN_MAX].strip('-')
