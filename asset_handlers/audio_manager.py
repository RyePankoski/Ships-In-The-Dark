import pygame
import os

from utility.paths import asset_dir


class AudioManager:
    # Channel 0 is reserved for looping ambience. Each SFX gets its own
    # dedicated channel starting from FIRST_SFX_CHANNEL, so distinct sounds
    # never share a channel (they can all play at once) and "is this sound
    # already playing?" is just that channel's busy state.
    AMBIENCE_CHANNEL = 0
    FIRST_SFX_CHANNEL = 1
    OVERLAP_POOL_SIZE = 8

    def __init__(self, assets_path=None):
        """Initialize audio manager and load all sounds"""
        self.overlap_channels = []
        self.next_overlap = 0
        pygame.mixer.init()

        self.sounds = {}
        self.sfx_channels = {}  # name -> dedicated pygame.Channel
        self.master_volume = 0.2
        self.current_ambience = None

        self.assets_path = assets_path or asset_dir()
        self._load_all_sounds(self.assets_path)
        self._assign_channels()

        self.ambience_channel = pygame.mixer.Channel(self.AMBIENCE_CHANNEL)

    def stop_all(self):
        """Immediately cut all audio -- every SFX channel and ambience."""
        pygame.mixer.stop()  # every channel: SFX, overlap pool and ambience
        pygame.mixer.music.stop()
        self.current_ambience = None

    def _load_all_sounds(self, assets_path):
        sound_files = {
            # Ambience & music
            'ambience': 'sounds/ambience2.ogg',
            'startup_theme': 'sounds/startup_theme.ogg',

            # Ship movement & FTL / blink
            'thrust': 'sounds/thrust.ogg',
            'ftl_jumping': 'sounds/ftl_jumping.ogg',
            'ftl_arrival': 'sounds/ftl_arrival.ogg',
            'blink': 'sounds/blink.ogg',
            'blink_arrival': 'sounds/blink_arrival.ogg',
            'inertial_dampener': 'sounds/inertial_dampener_toggle.ogg',
            'sprinting': 'sounds/sprinting.ogg',

            # Lasers
            'laser': 'sounds/laser_toggle.ogg',
            'laser_dir_change': 'sounds/laser_dir_change.ogg',
            'laser_warning': 'sounds/laser_warning.ogg',
            'laser_locked': 'sounds/laser_locked.ogg',
            'laser_turn_off': 'sounds/laser_turn_off.ogg',
            'laser_lock_lost': 'sounds/laser_lock_lost.ogg',
            'material_scan': 'sounds/material_scanner.ogg',
            'material_scan_complete': 'sounds/material_scan_complete.ogg',
            'scan_interrupt': 'sounds/scan_interrupt.ogg',
            'mining_laser': 'sounds/mining_laser.ogg',
            'enemy_on_laser': 'sounds/enemy_on_laser.ogg',
            'friendly_on_laser': 'sounds/friendly_on_laser.ogg',

            # DFS scanner
            'dfs_toggle': 'sounds/dfs_toggle.ogg',
            'dfs_scan': 'sounds/dfs_scan.ogg',
            'dfs_dir_change': 'sounds/dfs_dir_change.ogg',
            'dfs_scan_warning': 'sounds/dfs_scan_warning.ogg',
            'dfs_hum': 'sounds/dfs_hum.ogg',

            # Missiles, radar & combat
            'fire_missile': 'sounds/fire_missile.ogg',
            'missile_en_route': 'sounds/missile_en_route.ogg',
            'enemy_missile_lock': 'sounds/enemy_missile_lock.ogg',
            'missile_contact': 'sounds/missile_contact.ogg',
            'deploy_decoy': 'sounds/deploy_decoy.ogg',
            'radar': 'sounds/radar.ogg',
            'jammer': 'sounds/jammer.ogg',
            'launch_rocket': 'sounds/launch_rocket.ogg',

            # Map & map markers
            'map_open': 'sounds/map_open.ogg',
            'map_close': 'sounds/map_close.ogg',
            'map_marker': 'sounds/map_marker.ogg',
            'map_marker_place': 'sounds/map_marker_place.ogg',
            'map_marker_delete': 'sounds/map_marker_delete.ogg',

            # Warnings, damage & death
            # "Static Burst 2" by Silverillusionist for Asteroid Damage sfx
            'catastrophic_warning': 'sounds/catastrophic_warning.ogg',
            'pirate_warning': 'sounds/pirate_warning.ogg',
            'damage_taken': 'sounds/damage_taken.ogg',
            'asteroid_damage': 'sounds/asteroid_damage.ogg',
            'low_health': 'sounds/low_health.ogg',
            'death_screen': 'sounds/death_screen.ogg',
            'low_fuel': 'sounds/low_fuel.ogg',
            'blink_denied': 'sounds/blink_denied.ogg',
            'player_hit_by_missile': 'sounds/player_hit_by_missile.ogg',
            'dfs_scanned_warning': 'sounds/dfs_scanned_warning.ogg',

            # UI
            # "Glitch (Faulty Core) 9" by Dylan Kelk/SilverIllusionist for fuel acknowledge
            'retro_beep': 'sounds/retro_beep.ogg',
            'close_range_toggle': 'sounds/close_range_toggle.ogg',
            'cancel': 'sounds/cancel.ogg',
            'typing_click': 'sounds/typing_click.ogg',
            'pause': 'sounds/pause.ogg',
            'resume': 'sounds/resume.ogg',
            'fuel_fault_acknowledge': 'sounds/fuel_fault_acknowledge.ogg',
            'enemy_ship_destroyed': 'sounds/enemy_ship_destroyed.ogg',
            'tutorial_proceed': 'sounds/tutorial_proceed.ogg',
            'ship_select': 'sounds/ship_select.ogg',

            # Misc
            'keyboard_clack': 'sounds/keyboard_clack.ogg',
            'startup': 'sounds/startup.ogg',
            'tutorial_splash': 'sounds/tutorial_splash.ogg',
            'tutorial_complete': 'sounds/tutorial_complete.ogg',
            'deploy_chaff': 'sounds/deploy_chaff.ogg',
            'fire_bullet' : 'sounds/fire_bullet.ogg',
            'minigun': 'sounds/minigun.ogg'
        }

        for name, filename in sound_files.items():
            filepath = os.path.join(assets_path, filename)
            try:
                sound = pygame.mixer.Sound(filepath)
                sound.set_volume(self.master_volume)
                self.sounds[name] = sound
            except Exception as e:
                print(f"[AUDIO ERROR] Failed to load {filename}: {e}")

    def _assign_channels(self):
        sfx_names = [n for n in self.sounds if n != 'ambience']

        overlap_start = self.FIRST_SFX_CHANNEL + len(sfx_names)
        needed = overlap_start + self.OVERLAP_POOL_SIZE
        if pygame.mixer.get_num_channels() < needed:
            pygame.mixer.set_num_channels(needed)

        for i, name in enumerate(sfx_names):
            self.sfx_channels[name] = pygame.mixer.Channel(self.FIRST_SFX_CHANNEL + i)

        self.overlap_channels = [
            pygame.mixer.Channel(overlap_start + i) for i in range(self.OVERLAP_POOL_SIZE)
        ]

    def play_overlapping(self, name, loops=0, volume=1.0):
        sound = self.sounds.get(name)
        if sound is None:
            print(f"[AUDIO] Sound not found: {name}")
            return

        channel = self.overlap_channels[self.next_overlap]
        self.next_overlap = (self.next_overlap + 1) % self.OVERLAP_POOL_SIZE
        channel.set_volume(volume)
        channel.play(sound, loops=loops)

    def play_sfx(self, name, force=False, loops=0, volume=1.0):
        channel = self.sfx_channels.get(name)
        if channel is None:
            print(f"[AUDIO] Sound not found: {name}")
            return

        # Same sound already playing -> leave it alone.
        if not force and channel.get_busy():
            return

        channel.set_volume(volume)
        channel.play(self.sounds[name], loops=loops)

    def set_sfx_volume(self, name, volume):
        """Change the volume of a sound that is already playing."""
        channel = self.sfx_channels.get(name)
        if channel is not None:
            channel.set_volume(volume)

    def stop_sfx(self, name):
        """Stop one specific sound effect (only its own channel)."""
        channel = self.sfx_channels.get(name)
        if channel is not None:
            channel.stop()

    def play_while(self, name, active, loops=0):
        if active:
            self.play_sfx(name, loops=loops)
        else:
            self.stop_sfx(name)

    def is_playing(self, name):
        """True if this specific sound is currently playing."""
        channel = self.sfx_channels.get(name)
        return channel.get_busy() if channel is not None else False

    def play_ambience(self, name, loops=-1):
        if name not in self.sounds:
            print(f"[AUDIO] Sound not found: {name}")
            return

        self.ambience_channel.stop()
        self.current_ambience = name
        self.ambience_channel.play(self.sounds[name], loops=loops)

    def play_menu_audio(self):
        """Cut everything, then play the startup sting and menu ambience."""
        self.stop_all()
        self.play_sfx('startup')
        self.play_ambience('ambience')

    def stop_ambience(self):
        self.ambience_channel.stop()
        self.current_ambience = None

    def set_master_volume(self, volume):
        self.master_volume = max(0.0, min(1.0, volume))
        for sound in self.sounds.values():
            sound.set_volume(self.master_volume)
        pygame.mixer.music.set_volume(self.master_volume)
