import json
import pygame

from utility.paths import config_dir


class Keybinds:
    # Actions the player can change from the controls screen. Escape is left out:
    # the console's own Esc handling is fixed.
    REBINDABLE = (
        'cloak_down', 'cloak_up', 'silent', 'decoy', 'fire_missile', 'open_map',
        'toggle_dampening', 'toggle_vectors', 'toggle_laser', 'lock_laser', 'radar_sweep',
        'blink', 'toggle_crs', 'toggle_bands', 'toggle_dfs', 'toggle_jammer', 'chaff',
        'brake', 'material_assessor', 'mining_laser', 'toggle_crt', 'toggle_sprint', 'fire_rocket'
    )

    # Default key for each rebindable action. Every key here must be different.
    DEFAULTS = [
        ('cloak_down', pygame.K_MINUS),
        ('cloak_up', pygame.K_EQUALS),
        ('silent', pygame.K_b),
        ('decoy', pygame.K_z),
        ('fire_missile', pygame.K_SPACE),
        ('open_map', pygame.K_m),
        ('toggle_dampening', pygame.K_q),
        ('toggle_vectors', pygame.K_v),
        ('toggle_laser', pygame.K_e),
        ('lock_laser', pygame.K_c),
        ('radar_sweep', pygame.K_r),
        ('blink', pygame.K_t),
        ('toggle_crs', pygame.K_f),
        ('toggle_bands', pygame.K_3),
        ('toggle_dfs', pygame.K_4),
        ('toggle_jammer', pygame.K_LALT),
        ('chaff', pygame.K_LCTRL),
        ('brake', pygame.K_TAB),
        ('material_assessor', pygame.K_2),
        ('mining_laser', pygame.K_1),
        ('toggle_crt', pygame.K_BACKQUOTE),
        ('toggle_sprint', pygame.K_5),
        ('fire_rocket', pygame.K_x)
    ]

    SHORT_LABELS = {
        'space': 'SPC', 'left ctrl': 'CTRL', 'right ctrl': 'CTRL', 'left alt': 'ALT',
        'right alt': 'ALT', 'left shift': 'SHIFT', 'right shift': 'SHIFT', 'return': 'ENTER',
        'escape': 'ESC', 'left': '<-', 'right': '->',
    }

    def __init__(self):
        self.set_to_defaults()
        self.load()

        self.escape = pygame.K_ESCAPE
        self.debug_missile = pygame.K_p
        self.debug_enemy_cloak = pygame.K_SLASH

    def set_to_defaults(self):
        # DEFAULTS has no repeated keys, so plain assignment can't create a clash.
        for name, key in self.DEFAULTS:
            setattr(self, name, key)

    # Short uppercase text for a button's key hint, e.g. 'SPC' or 'CTRL'.
    def label(self, name):
        key_name = pygame.key.name(getattr(self, name))
        return self.SHORT_LABELS.get(key_name, key_name).upper()

    def rebind(self, name, key):
        # If another rebindable action already uses this key, it takes the old key
        # so no two actions share one.
        old = getattr(self, name)
        for other in self.REBINDABLE:
            if other != name and getattr(self, other) == key:
                setattr(self, other, old)
        setattr(self, name, key)

    def load(self):
        try:
            with open(config_dir() / "keybinds.json", 'r') as f:
                d = json.load(f)
        except FileNotFoundError:
            print("Config file not found")
            return
        except json.JSONDecodeError:
            print("Config is Invalid")
            return

        for key, value in d.items():
            # Convert the string stored in the dict to an actual pygame event key.
            try:
                value = pygame.key.key_code(value)
            except ValueError:
                print(f"Unknown key for {key} : {value!r}, keeping default")
                continue
            self.rebind(key, value)

    def save(self):
        d = {name: pygame.key.name(getattr(self, name)) for name in self.REBINDABLE}
        try:
            with open(config_dir() / "keybinds.json", 'w') as f:
                json.dump(d, f, indent=2)
        except OSError as e:
            print(f"Could not save keybinds: {e}")
