import pygame

from asset_handlers.draw_game import DrawGame
from config.constants import VIEW_ZOOM, SHIP_MAX_FUEL, SPECTATE_PAN_SPEED, SPECTATE_MIN_ZOOM, HIGH_USE
from config.keybinds import Keybinds
from core.pause_menu import PauseMenu
from core.replay import ReplayState
from core.session import MatchConfig
from core.tactical_map_state import TacticalMapState
from instruments.jammer import Jammer
from objects.explosion import Explosion
from instruments.blink_drive import BlinkDrive
from instruments.close_range_scan import CloseRangeScan
from instruments.deep_field_scan import DeepFieldScan
from instruments.instrument import SharedInstrumentReferences
from instruments.laser_assessor import LaserAssessor
from instruments.mining_laser import MiningLaser
from instruments.material_assessor import MaterialAssessor
from instruments.radar_system import RadarSystem
from instruments.range_bands import RangeBands
from simulation.world import POWER_FLAGS, empty_command
from utility.geometry import squared_distance
from utility.input import held_movement, key_held, key_pressed
from utility.timer import Timer


class MainScene:

    def __init__(self, screen, audio_manager, world, config: MatchConfig, draw_ui, binds):
        # Classes
        self.binds = binds
        self.audio_manager = audio_manager
        self.draw_game = DrawGame(screen, world.width, world.height, world.derelicts)
        draw_ui.set_world(world)
        self.draw_ui = draw_ui

        # World + who we are in it
        self.world = world
        self.my_id = config.my_id
        self.local = config.local
        self.player_ship = world.get_ship(config.my_id)

        # Threat warnings, worked out each frame by update_threats
        self.enemy_has_missile_solution = False
        self.catastrophic_warning = False

        # Outgoing actions (blink, instruments, decoy, fire) all queue here. handle_inputs drains it into the command, so there is only one list to track.
        self._outbox = []
        # The command from the last frame that made one. The client resends it on screens that return none (see update).
        self.last_command = empty_command()
        # Purely visual
        self.explosions = []

        # Instruments: add a new sensor or system by adding it to this list (see instruments/instrument.py). The order is the order they draw in.
        self.shared_references = SharedInstrumentReferences(
            self.player_ship, world.contacts, audio_manager,
            world=world,
            outbox=self._outbox,
        )

        self.radar_system = RadarSystem(self.shared_references)
        self.range_bands = RangeBands(self.shared_references)
        self.deep_field_scan = DeepFieldScan(self.shared_references)
        self.laser_assessor = LaserAssessor(self.shared_references)
        self.material_assessor = MaterialAssessor(self.shared_references, self.laser_assessor)
        self.mining_laser = MiningLaser(self.shared_references)
        self.close_range_scan = CloseRangeScan(self.shared_references)
        self.radar_system.prox_scan = self.close_range_scan
        self.blink = BlinkDrive(self.shared_references)
        self.jammer = Jammer(self.shared_references)
        self.instruments = [self.radar_system, self.range_bands, self.deep_field_scan, self.laser_assessor,
                            self.material_assessor, self.mining_laser, self.close_range_scan,
                            self.blink, self.jammer]

        # UI stuff
        self.map = TacticalMapState()
        self._end_sound_played = False  # the game over sound plays once, on the first end screen frame
        self.grid_on = True
        self.vectors_on = False  # heading / velocity overlay on the ship (H / VECTORS button)
        self.pause = PauseMenu(self.binds)  # the operator console (Esc)

        # HUD elements to skip drawing this frame, by name. The tutorial fills this in.
        self.hud_hidden = set()

        # Control
        self.lock_inputs = False
        # Where the pilot leaves this scene, or None while the match is still on screen. 'menu' or 'lobby'. The client (PlayScreen) reads this and nothing else.
        self.outcome = None
        self.view = 'play'  # what draw() shows: play, spectate, end or replay
        self.end_message = None
        self.is_host = config.is_host  # the host decides whether the match goes back to the lobby
        # Free camera after our ship is gone: a world position and a zoom (1.0 is the flight window's scale)
        self.spectate_x = 0
        self.spectate_y = 0
        self.spectate_zoom = 1.0
        self._spectate_surface = None  # offscreen world surface, rebuilt when the zoom changes
        self.replay = None  # a ReplayState while the after-action replay is on screen (from the end screen)

        # Fun cinematic type stuff
        self.ftl_traveling = False
        self.ftl_travel_timer = 0
        self.ftl_travel_cooldown = 5

        self.ftl_arriving = False
        self.ftl_arrival_timer = 0
        self.ftl_arrival_cooldown = 2

        # Missile contact: starts on any missile hit. Ship destroyed: banner for another pilot's loss.
        self.missile_contact = Timer(1.5)
        self.ship_destroyed = Timer(2.0)
        self.ship_destroyed_name = ""

        self.chaff_timer = Timer(0.1)

    def update(self, dt, events=()):
        buttons = self.draw_ui.buttons
        clicks = buttons.clicked_actions(events)
        held = buttons.held_action()

        self.draw_ui.set_hull_damage(self.player_ship.health)
        self._update_explosions(dt)
        self.timers(dt)

        if self.replay is not None:
            self.update_replay(dt, events, clicks)
            return None

        if self.world.outcome != 'playing':
            self.handle_outcome(dt, clicks, events)
            return None

        self.handle_laser()

        if self.pause.is_open:
            self.handle_pause(events, clicks)
        else:
            self.handle_inputs(events, dt, clicks, held)
            self.laser_assessor.aim_at_mouse(self.draw_ui)
            self.jammer.aim_at_mouse(self.draw_ui)

        for instrument in self.instruments:
            instrument.update(dt, held)

        self.update_threats()
        self._update_ship_power_use()
        self.handle_general_sound_effects()

        self.last_command = self.make_command()
        return self.last_command

    def handle_laser(self):
        target = self.laser_assessor.current_target
        if target is not None and target.drop_lock:
            self.laser_assessor.current_target = None

    def handle_outcome(self, dt, clicks, events):
        # The World decides the outcome (locally, or by the server's snapshot); here we only show it
        if self.world.outcome == 'dead':
            # Nothing we send matters anymore; stop repeating the last command
            self.last_command = empty_command()
            # Two or more others still flying: float a free camera over the match instead of the debrief screen. With one left that pilot has won, so the match is over for everyone.
            if not self.local and len(self.spectate_targets()) > 1:
                if self.view != 'spectate':
                    self.start_spectate()
                self.update_spectate(dt, clicks, events)
            else:
                self.view = 'end'
                self.end_message = ("SIGNAL LOST", "SYNCHRONIZATION LOST. DEBUG:42*1a2", 'death_screen')
                self.update_end(clicks, events)
        if self.world.outcome == 'won':
            self.view = 'end'
            self.end_message = ("TARGET DESTROYED", "HOSTILE SIGNAL TERMINATED", 'retro_beep')
            self.update_end(clicks, events)

    def handle_pause(self, events, clicks):
        if clicks:
            self.audio_manager.play_sfx('keyboard_clack')
        outcome = self.pause.handle(events, clicks)
        if outcome == 'resume':
            self.audio_manager.play_sfx('resume')
        elif outcome == 'quit':
            self.outcome = 'menu'
        return ()

    def handle_inputs(self, events, dt, clicks=(), held=None):
        keys = pygame.key.get_pressed()
        if self.lock_inputs:
            return
        if key_pressed(events, self.binds.cloak_up):
            self._cloak_up()
        if key_pressed(events, self.binds.cloak_down):
            self._cloak_down()
        if key_pressed(events, self.binds.silent):
            self.set_to_silent()
        if key_pressed(events, self.binds.decoy):
            self._decoy()
        if key_pressed(events, self.binds.fire_missile):
            self._fire_missile()
        if key_pressed(events, self.binds.debug_missile):
            self._debug_enemy_fire()
        if key_pressed(events, self.binds.debug_enemy_cloak):
            self._debug_enemy_visibility()
        if key_pressed(events, self.binds.open_map):
            self._toggle_map()
        if key_pressed(events, self.binds.toggle_dampening):
            self._toggle_dampening()
        if key_pressed(events, self.binds.toggle_vectors):
            self._toggle_vectors()
        if key_pressed(events, self.binds.escape):
            self._escape()
        if key_pressed(events, self.binds.toggle_laser):
            self.laser_assessor.toggle_laser()
        if key_pressed(events, self.binds.lock_laser):
            self.laser_assessor.toggle_lock()
        if key_pressed(events, self.binds.blink):
            self.blink.press()
        if key_pressed(events, self.binds.toggle_crs):
            self.close_range_scan.toggle()
        if key_pressed(events, self.binds.material_assessor):
            self.material_assessor.start_scan()
        if key_pressed(events, self.binds.mining_laser):
            self.mining_laser.toggle()
        if key_pressed(events, self.binds.radar_sweep):
            self.radar_system.sweep()
        if key_pressed(events, self.binds.toggle_bands):
            self.range_bands.toggle()
        if key_pressed(events, self.binds.toggle_dfs):
            self.deep_field_scan.toggle()
        if key_pressed(events, self.binds.toggle_jammer):
            self._toggle_jammer()
        if keys[self.binds.brake]:
            self.player_ship.braking = True
            self.player_ship.brake_ship(dt)
        else:
            self.player_ship.braking = False

        if keys[self.binds.chaff] or held == 'chaff':
            self._chaff(dt)
            self.shared_references.sfx('deploy_chaff')
        else:
            self.shared_references.stop_sfx('deploy_chaff')

        # When the player clicks on a button on their screen
        for action in clicks:
            self.handle_button_click(action)

    def set_to_silent(self):
        self.laser_assessor.on = False
        self.close_range_scan.on = False
        self.blink.interrupt()
        self.deep_field_scan.on = False
        self.radar_system.scanning = False
        self.range_bands.on = False
        self.player_ship.dampening = False
        if self.mining_laser.on:
            self.mining_laser.toggle()
        self.jammer.on = False
        self.player_ship.cloaking_value = 0

    # This function bundles everything the player wants to do, so it can be sent to the server or world.
    def make_command(self):
        ship = self.player_ship
        command = empty_command()
        command['move'] = held_movement()
        command['laser_target'] = self.laser_assessor.hit_id
        command['actions'] = self._drain_outbox()
        command['jammer'] = {'on': self.jammer.on, 'angle': self.jammer.angle}
        command['power'] = {
            'jamming': ship.jamming,
            'laser_on': ship.laser_on,
            'prox_scan_on': ship.prox_scan_on,
            'blinking': ship.blinking,
            'deep_field_on': ship.deep_field_on,
            'dampening': ship.dampening,
            'material_assessor_on': ship.material_assessor_on,
            'radar_scan_on': ship.radar_scan_on,
            'range_bands_on': ship.range_bands_on,
        }
        return command

    def handle_button_click(self, action):
        # What each console button does. A new button needs a branch here. Keys are in handle_inputs.
        if action == 'toggle_laser':
            self.laser_assessor.toggle_laser()
        elif action == 'laser_lock':
            self.laser_assessor.toggle_lock()
        elif action == 'material_scan':
            self.material_assessor.start_scan()
        elif action == 'toggle_mining':
            self.mining_laser.toggle()
        elif action == 'radar_sweep':
            self.radar_system.sweep()
        elif action == 'toggle_range_bands':
            self.range_bands.toggle()
        elif action == 'toggle_prox_scan':
            self.close_range_scan.toggle()
        elif action == 'toggle_dfs':
            self.deep_field_scan.toggle()
        elif action == 'blink':
            self.blink.press()

        # Ship
        elif action == 'fire_missile':
            self._fire_missile()
        elif action == 'decoy':
            self._decoy()
        elif action == 'toggle_jammer':
            self._toggle_jammer()
        elif action == 'toggle_dampening':
            self._toggle_dampening()
        elif action == 'silent':
            self.set_to_silent()
        elif action == 'cloak_up':
            self._cloak_up()
        elif action == 'cloak_down':
            self._cloak_down()
        elif action == 'fuel_acknowledge':
            self._fuel_acknowledge()

        # Displays
        elif action == 'toggle_vectors':
            self._toggle_vectors()
        elif action == 'toggle_map':
            self._toggle_map()
        elif action == 'marker_add':
            self._marker_add()
        elif action == 'marker_place':
            self._marker_place()
        elif action == 'marker_cancel':
            self._marker_cancel()
        elif action == 'marker_clear':
            self._marker_clear()
        elif action.startswith('marker_shape_'):
            self.map.choose_shape(action[len('marker_shape_'):])
            self.audio_manager.play_sfx('map_marker')

    def update_threats(self):
        self.enemy_has_missile_solution = False
        self.catastrophic_warning = False

        for missile in self.world.missiles:
            if missile.owner == self.my_id or missile.target is not self.player_ship:
                continue
            self.enemy_has_missile_solution = True
            if squared_distance(self.player_ship.rect.center, (missile.pos_x, missile.pos_y)) < 800 ** 2:
                self.catastrophic_warning = True

    def handle_general_sound_effects(self):
        ship = self.player_ship
        audio = self.audio_manager

        audio.play_while('thrust', key_held(pygame.K_w, pygame.K_a, pygame.K_s, pygame.K_d))
        audio.play_while('dfs_hum', self.deep_field_scan.on)

        laser = self.laser_assessor
        audio.play_while('laser_dir_change', laser.turning)
        if laser.tracking_lost:
            audio.play_sfx('laser_lock_lost')
            laser.tracking_lost = False
        # The beam hums while it has a rock locked. The world drops the lock when the
        # rock is mined out or the beam is switched off, so the hum stops with it.
        audio.play_while('mining_laser', ship.mining_target is not None, loops=-1)
        audio.play_while('enemy_missile_lock', self.enemy_has_missile_solution)
        audio.play_while('catastrophic_warning', self.catastrophic_warning)
        audio.play_while('laser_warning', ship.painted)
        audio.play_while('pirate_warning', ship.mining_vessel_sees_you)
        audio.play_while('low_health', ship.health_low and ship.alive)
        audio.play_while('ftl_jumping', self.ftl_traveling)
        audio.play_while('ftl_arrival', self.ftl_arriving)
        audio.play_while('enemy_on_laser', self.laser_assessor.see_enemy)
        audio.play_while('jammer', self.jammer.on)

        # Not stopped when it turns false, so the warning finishes
        if ship.low_fuel and not ship.fuel_acknowledge:
            audio.play_sfx('low_fuel')

    def handle_world_events(self, events):
        for kind, *data in events:
            if kind == 'bullet_damage':
                player_id = data[0]
                if player_id == self.my_id:
                    self.audio_manager.play_sfx('damage_taken')
            elif kind == 'asteroid_damage':
                player_id = data[0]
                if player_id == self.my_id:
                    self.audio_manager.play_sfx('asteroid_damage')
                    self.draw_ui.impact_asteroid()
            elif kind == 'missile_damage':
                player_id = data[0]
                if player_id == self.my_id:
                    self.draw_ui.impact_missile()
            elif kind == 'player_hit_by_missile':
                self.audio_manager.play_sfx('player_hit_by_missile')
            elif kind == 'missile_contact':
                self.audio_manager.play_sfx('missile_contact', force=True)
                self.missile_contact.start()
            elif kind == 'ship_destroyed':
                self.audio_manager.play_sfx('enemy_ship_destroyed')
                player_id = data[0]
                # Our own loss gets the debrief screen instead
                if player_id != self.my_id:
                    self.ship_destroyed_name = self.world.callsigns.get(player_id, f"PILOT-{player_id}")
                    self.ship_destroyed.start()
            elif kind == 'missile_exploded':
                x, y, hit_type, on_player = data
                self.explosions.append(Explosion(x, y, kind=hit_type, big=on_player))
            elif kind == 'mined':
                player_id = data[0]
                if player_id == self.my_id:
                    self.audio_manager.play_sfx('material_scan_complete')

    def timers(self, dt):
        self.missile_contact.update(dt)
        self.ship_destroyed.update(dt)

        if self.ftl_traveling:
            self.lock_inputs = True
            self.ftl_travel_timer += dt
            if self.ftl_travel_timer > self.ftl_travel_cooldown:
                self.ftl_traveling = False
                self.ftl_arriving = True
                self.lock_inputs = False

        if self.ftl_arriving:
            self.ftl_arrival_timer += dt
            if self.ftl_arrival_timer > self.ftl_arrival_cooldown:
                self.ftl_arriving = False
                self.ftl_arrival_timer = 0

    # END SCREEN AND SPECTATE
    # --------------------------------------
    def end_options(self, key_hints=True):
        """What the pilot can do from the game over (or spectate) screen."""
        if self.lobby_allowed:
            options = [('return_to_lobby', "BACK TO LOBBY", "ENTER" if key_hints else None),
                       ('return_to_menu', "BACK TO MENU", "ESC" if key_hints else None)]
        else:
            options = [('return_to_menu', "RETURN TO MENU", "ENTER" if key_hints else None)]
        return options

    def check_leave_match(self, clicks, events=()):
        enter = key_pressed(events, pygame.K_RETURN)
        escape = key_pressed(events, pygame.K_ESCAPE)

        if self.lobby_allowed:
            if 'return_to_lobby' in clicks or enter:
                self.outcome = 'lobby'
            elif 'return_to_menu' in clicks or escape:
                self.outcome = 'menu'
        elif 'return_to_menu' in clicks or enter or escape:
            self.outcome = 'menu'

    def update_end(self, clicks=(), events=()):
        if 'replay' in clicks or key_pressed(events, pygame.K_r):
            self.replay = ReplayState(self.world)
        self.check_leave_match(clicks, events)
        if not self._end_sound_played:
            self.audio_manager.stop_all()
            self.audio_manager.play_sfx(self.end_message[2])
            self._end_sound_played = True

    def update_replay(self, dt, events, clicks):
        """Buttons and keys drive the replay; ESC or EXIT REPLAY returns to the end screen."""
        replay = self.replay
        if 'replay_exit' in clicks or key_pressed(events, pygame.K_ESCAPE):
            self.replay = None
            self.view = 'end'
            return
        self.view = 'replay'
        # The client resends last_command every frame; a replay must not repeat old actions
        self.last_command = empty_command()
        if 'replay_play' in clicks or key_pressed(events, pygame.K_SPACE):
            replay.play_pause()
        if 'replay_forward' in clicks or key_pressed(events, pygame.K_RIGHT):
            replay.step_forward()
        if 'replay_back' in clicks or key_pressed(events, pygame.K_LEFT):
            replay.step_back()
        replay.update(dt)

    def spectate_targets(self):
        """Living pilots other than us, in player_id order."""
        return sorted((ship for ship in self.world.ships if ship is not self.player_ship and ship.alive),
                      key=lambda ship: ship.player_id)

    def start_spectate(self):
        self.view = 'spectate'
        self.spectate_x, self.spectate_y = self.player_ship.rect.center
        self.spectate_zoom = 1.0

    def update_spectate(self, dt, clicks, events):
        """Free camera after our ship is gone: WASD or the arrows pan, the mouse wheel or 5 and Y zoom."""

        # Continue to predict otherwise nothing moves on spectators' screens.

        self.world.predict(self.my_id, None, dt)
        self.last_command = empty_command()
        for event in events:
            if event.type == pygame.MOUSEWHEEL:
                self.zoom_spectate(event.y)
        if key_pressed(events, pygame.K_y):
            self.zoom_spectate(1)
        if key_pressed(events, pygame.K_5):
            self.zoom_spectate(-1)

        # Zoomed out, the same screen speed covers more of the world
        step = SPECTATE_PAN_SPEED * dt / self.spectate_zoom
        if key_held(pygame.K_w, pygame.K_UP):
            self.spectate_y -= step
        if key_held(pygame.K_s, pygame.K_DOWN):
            self.spectate_y += step
        if key_held(pygame.K_a, pygame.K_LEFT):
            self.spectate_x -= step
        if key_held(pygame.K_d, pygame.K_RIGHT):
            self.spectate_x += step
        self.spectate_x = min(max(self.spectate_x, 0), self.world.width)
        self.spectate_y = min(max(self.spectate_y, 0), self.world.height)

        self.check_leave_match(clicks, events)

    def zoom_spectate(self, direction):
        """direction is +1 to zoom in, -1 to zoom out. Each step is the same factor, so in and out cancel."""
        self.spectate_zoom = min(max(self.spectate_zoom * 1.25 ** direction, SPECTATE_MIN_ZOOM), 1.0)

    # DRAW STUFF
    # --------------------------------------
    def draw_replay(self):
        replay = self.replay
        self.draw_ui.buttons.begin_frame()
        self.draw_ui.draw_replay_map(replay.asteroids, replay.derelicts, replay.pilots, replay.width, replay.height,
                                     replay.progress, replay.playing, replay.last_sample)
        self.draw_ui.buttons.end_frame()

    def draw(self):
        if self.view == 'play':
            self.draw_scene()
        elif self.view == 'spectate':
            self.draw_spectate()
        elif self.view == 'end':
            message, subtitle, _ = self.end_message
            self.draw_ui.draw_debrief_screen(message, subtitle, [('replay', "REPLAY FLIGHT", "R")] + self.end_options())
        elif self.view == 'replay':
            self.draw_replay()

    def draw_spectate(self):
        self.draw_ui.buttons.begin_frame()

        self.draw_spectate_world()
        self.draw_ui.draw_spectate_hud(self.world.callsigns.get(self.my_id), self.spectate_zoom,
                                       self.end_options(key_hints=False))
        self.draw_ui.draw_ship_destroyed(self.ship_destroyed.remaining, self.ship_destroyed.duration, self.ship_destroyed_name)

        self.draw_ui.buttons.end_frame()

    def draw_spectate_world(self):
        """The world from the free camera. Zooming out shows more than the window holds, so it is drawn onto a bigger surface and scaled down into the window."""
        window = self.draw_ui.screen
        surface = self.spectate_surface()
        # The draw code draws to draw_game.screen and draw_ui.screen, so both point at the surface while the world is drawn
        self.draw_game.screen = surface
        self.draw_ui.screen = surface
        camera_x = self.spectate_x - surface.get_width() / 2 / VIEW_ZOOM
        camera_y = self.spectate_y - surface.get_height() / 2 / VIEW_ZOOM
        surface.fill((0, 0, 0))
        self.draw_world(camera_x, camera_y)
        self.draw_ui.draw_world_grid(camera_x, camera_y, self.grid_on)
        self.draw_game.screen = window
        self.draw_ui.screen = window
        pygame.transform.scale(surface, window.get_size(), window)

    def spectate_surface(self):
        window_width, window_height = self.draw_ui.screen.get_size()
        size = (round(window_width / self.spectate_zoom), round(window_height / self.spectate_zoom))
        if self._spectate_surface is None or self._spectate_surface.get_size() != size:
            self._spectate_surface = pygame.Surface(size)
        return self._spectate_surface

    def draw_scene(self):
        world = self.world

        self.draw_ui.buttons.begin_frame()

        camera_x, camera_y = self.find_camera()

        self.draw_world(camera_x, camera_y)

        if self.ftl_arriving:
            self.draw_game.draw_ftl_arrival(self.player_ship.rect.center, self.ftl_arrival_timer, camera_x, camera_y, self.ftl_arrival_cooldown)
        self.blink.draw_effects(self.draw_game, camera_x, camera_y)

        self.draw_ui.draw_world_grid(camera_x, camera_y, self.grid_on)
        self.draw_ui.draw_ui_layout()
        self.draw_ui.draw_callsign_plate(world.callsigns.get(self.my_id), self.my_id,
                                         len(world.callsigns), self.local)
        if 'power' not in self.hud_hidden:
            self.draw_ui.draw_power_readout(self.player_ship)
        self.draw_ui.draw_blink_panel(self.player_ship, blink_busy=self.blink.busy,
                                      charge=self.blink.charge_fraction, show='blink' not in self.hud_hidden)
        self.draw_ui.draw_warning_panel(
            laser_painted=self.player_ship.painted,
            jammed=self.player_ship.jammed,
            hostile_gun=self.player_ship.mining_vessel_sees_you,
            hull_critical=self.player_ship.health_low,
            radiation=any(ship.alive and ship.shrink > 0 for ship in world.ships),
            low_fuel=self.player_ship.low_fuel and not self.player_ship.fuel_acknowledge,
            high_draw=self.player_ship.current_draw >= HIGH_USE and not self.player_ship.fuel_acknowledge,
            fuel_depleted=self.player_ship.fuel <= 0)
        if 'navcom' not in self.hud_hidden:
            self.draw_ui.draw_navcom(self.player_ship)
        if 'cloaking' not in self.hud_hidden:
            self.draw_ui.draw_cloaking_level(self.player_ship)
        if 'ship_info' not in self.hud_hidden:
            self.draw_ui.draw_ship_info(self.player_ship, self.laser_assessor.missile_target,
                                        self.enemy_has_missile_solution,
                                        [line for line in (i.status_line() for i in self.instruments) if line])
        if self.vectors_on:
            self.draw_ui.draw_ship_vectors(self.player_ship, camera_x, camera_y)
        if 'control_banks' not in self.hud_hidden:
            self.draw_ui.draw_control_banks(self.player_ship, self.laser_assessor.missile_target,
                                            vectors_on=self.vectors_on,
                                            hidden_buttons=self.hud_hidden,
                                            sensor_buttons=[b for i in self.instruments
                                                            if not self.instrument_hidden(i)
                                                            for b in i.console_buttons()])
        self.draw_ui.draw_missile_lock_warning(self.enemy_has_missile_solution)
        self.draw_ui.draw_team_compass(self.player_ship, world.ships, world.callsigns)

        for instrument in self.instruments:
            if self.instrument_hidden(instrument):
                continue
            instrument.draw_panel(self.draw_ui)
        self.draw_ui.draw_catastrophe_warning(self.catastrophic_warning)

        self.draw_ui.draw_missile_contact(self.missile_contact.remaining, self.missile_contact.duration)
        self.draw_ui.draw_ship_destroyed(self.ship_destroyed.remaining, self.ship_destroyed.duration, self.ship_destroyed_name)
        for instrument in self.instruments:
            if self.instrument_hidden(instrument):
                continue
            instrument.draw_overlay(self.draw_ui, camera_x, camera_y)
        for instrument in self.instruments:
            if self.instrument_hidden(instrument):
                continue
            instrument.draw_controls(self.draw_ui)
        self.draw_ui.draw_tactical_map(self.map.is_open, self.player_ship, self.world.ships,
                                       self.close_range_scan.get_contacts(),
                                       markers=self.map.markers, marker_mode=self.map.marker_mode)
        self.draw_ui.draw_corpo_miner_fire_warning(self.player_ship.mining_vessel_sees_you)
        self.draw_ui.draw_bullet_damage_glitch(self.player_ship.took_damage)

        # Last, so the console sits on top of everything else
        self.draw_ui.draw_pause_console(self.pause)

        self.draw_ui.buttons.end_frame()

    def draw_world(self, camera_x, camera_y):
        """Everything in space, seen from the camera (no cockpit overlays)."""
        world = self.world
        if self.ftl_traveling:
            self.draw_game.draw_ftl_jump_tunnel(self.ftl_traveling)
        else:
            self.draw_game.draw_stars(camera_x, camera_y)
            self.draw_game.draw_asteroids(world.asteroids, camera_x, camera_y)
            self.draw_game.draw_ships(world.ships, camera_x, camera_y, self.player_ship, self.close_range_scan.on)
            self.draw_game.draw_derelicts(world.derelicts, camera_x, camera_y)
            self.draw_game.draw_drones(world.drones, camera_x, camera_y)
            self.draw_game.draw_pirates(world.pirates, camera_x, camera_y)
            self.draw_game.draw_decoys(world.decoys, camera_x, camera_y)
            self.draw_game.draw_chaff(world.chaff_list, camera_x, camera_y)
            self.draw_game.draw_bullets(world.bullets, camera_x, camera_y)
            self.draw_game.draw_missiles(world.missiles, camera_x, camera_y)
            self.draw_game.draw_explosions(self.explosions, camera_x, camera_y)

        self.draw_game.draw_laser(world.lasers, (camera_x, camera_y))

    def instrument_hidden(self, instrument):
        if instrument is self.radar_system:
            return 'radar' in self.hud_hidden
        if instrument is self.deep_field_scan:
            return 'dfs' in self.hud_hidden
        if instrument is self.laser_assessor:
            return 'laser' in self.hud_hidden
        if instrument is self.material_assessor:
            return 'material' in self.hud_hidden
        if instrument is self.jammer:
            return 'jammer' in self.hud_hidden
        return False

    def find_camera(self):
        focus = self.player_ship.rect.center
        view_width, view_height = self.draw_ui.view_size()
        # The camera is the world position of the screen's top-left corner
        camera_x = focus[0] - view_width / 2 / VIEW_ZOOM
        camera_y = focus[1] - view_height / 2 / VIEW_ZOOM
        return camera_x, camera_y

    # PRIVATE FUNCTIONS
    # --------------------------------------

    def _append_outbox(self, string, dt):
        self._outbox.append({'type': string})

    def _cloak_up(self):
        self._outbox.append({'type': 'cloak_up'})

    def _cloak_down(self):
        self._outbox.append({'type': 'cloak_down'})

    def _decoy(self):
        if self.player_ship.can_deploy_decoy():
            self._outbox.append({'type': 'decoy'})
            self.audio_manager.play_sfx('deploy_decoy')

    def _toggle_jammer(self):
        if not self.player_ship.jammer_fuel_low():
            self.jammer.toggle()

    def _chaff(self, dt):
        if not self.chaff_timer.is_running():
            self.chaff_timer.start(0.2)

        if self.chaff_timer.update(dt):
            if self.player_ship.can_deploy_chaff():
                self._outbox.append({'type': 'chaff'})

    def _fire_missile(self):
        target_id = getattr(self.laser_assessor.missile_target, 'net_id', None)
        if self.player_ship.can_fire_missile() and target_id is not None and self.laser_assessor.on:
            self.laser_assessor.on = False
            self._outbox.append({'type': 'fire', 'target': target_id})
            self.audio_manager.play_sfx('fire_missile')
            self.audio_manager.play_sfx('missile_en_route')

    def _debug_enemy_fire(self):
        # The debug "enemy fires at me" key only exists in single-player
        if self.local and self.enemy_ships:
            enemy = self.enemy_ships[0]
            enemy.fire()
            self.world.fire_missile(enemy, self.player_ship)

    def _debug_enemy_visibility(self):
        if self.local and self.enemy_ships:
            enemy = self.enemy_ships[0]
            enemy.current_draw += 0.5
            if enemy.current_draw > 5:
                enemy.current_draw = 0

    def _toggle_dampening(self):
        self.player_ship.dampening = not self.player_ship.dampening
        self.audio_manager.play_sfx('inertial_dampener')

    def _fuel_acknowledge(self):
        self.player_ship.fuel_acknowledge = not self.player_ship.fuel_acknowledge
        self.audio_manager.play_sfx('fuel_fault_acknowledge')

    def _toggle_vectors(self):
        self.vectors_on = not self.vectors_on
        self.audio_manager.play_sfx('map_open' if self.vectors_on else 'map_close')

    def _toggle_map(self):
        self.map.toggle()
        self.audio_manager.play_sfx('map_open' if self.map.is_open else 'map_close')

    def _marker_add(self):
        self.map.start_marker()
        self.audio_manager.play_sfx('map_marker')

    def _marker_place(self):
        if self.map.place(self.draw_ui.marker_from_click(self.map.marker_mode)):
            self.audio_manager.play_sfx('map_marker_place')

    def _marker_cancel(self):
        self.map.cancel_marker()
        self.audio_manager.play_sfx('cancel')

    def _marker_clear(self):
        self.map.clear_markers()
        self.audio_manager.play_sfx('map_marker_delete')

    def _escape(self):
        if self.map.placing:
            self.map.cancel_marker()
        elif self.map.is_open:
            self.map.close()
        else:
            self.pause.open()
            self.audio_manager.play_sfx('pause')

    def _drain_outbox(self):
        actions = list(self._outbox)
        # Cleared, not replaced: the instruments append to this same list
        self._outbox.clear()
        return actions

    def _update_explosions(self, dt):
        for explosion in self.explosions:
            explosion.update(dt)
        self.explosions = [explosion for explosion in self.explosions if not explosion.finished]

    def _update_ship_power_use(self):
        self.player_ship.laser_on = self.laser_assessor.on
        self.player_ship.prox_scan_on = self.close_range_scan.on
        self.player_ship.blinking = self.blink.charging
        self.player_ship.deep_field_on = self.deep_field_scan.on
        self.player_ship.radar_scan_on = self.radar_system.scanning
        self.player_ship.material_assessor_on = self.material_assessor.scanning is not None
        self.player_ship.range_bands_on = self.range_bands.on
        self.player_ship.jamming = self.jammer.on

        if self.player_ship.fuel < SHIP_MAX_FUEL / 2:
            self.material_assessor.on = False
        if self.player_ship.fuel < SHIP_MAX_FUEL / 4:
            self.range_bands.on = False
        if self.player_ship.dfs_fuel_low():
            self.deep_field_scan.on = False
        if self.player_ship.jammer_fuel_low():
            self.jammer.on = False

    # PROPERTIES
    # ---------------------------------------------
    @property
    def lobby_allowed(self):
        return self.is_host and not self.local

    @property
    def enemy_ships(self):
        return [ship for ship in self.world.ships if ship is not self.player_ship]
