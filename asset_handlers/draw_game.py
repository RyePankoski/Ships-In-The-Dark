import math
import random
import pygame
import sys
import os

from config import theme
from config.constants import SELF_MIN_ALPHA, VIEW_ZOOM, SPRITE_RANDOM_OFFSET, BLINK_JUMP_DISTANCE
from asset_handlers import fonts
from asset_handlers.ui_scale import px
from config import ui_constants as ui
from objects.world_objects.explosion import FLASH_COLOR, phosphor_color
from utility.geometry import world_to_view
from pathlib import Path

# Below this speed a turning ship uses the rotate-in-place sprites
ROTATE_SPRITE_MAX_SPEED = 10

# Asteroid (outline, body) colours by material; rocky is the default in theme
ASTEROID_COLORS = {
    'metallic': theme.ASTEROID_METALLIC,
    'semi-metallic': theme.ASTEROID_SEMI_METALLIC,
    'icy': theme.ASTEROID_ICY,
}


def generate_stars(size, star_count=100000, world_width=100000, world_height=100000):
    """Generate random stars across the world"""
    import random
    stars = []

    star_count = math.floor(size / 5)

    for _ in range(star_count):
        x = random.randint(0, world_width)
        y = random.randint(0, world_height)
        brightness = random.randint(100, 255)
        size = random.randint(1, 3)
        stars.append((x, y, brightness, size))
    return stars


# Sprites are drawn for a zoom of 1, so they are shrunk once here as they load
def load_sprite(path):
    return pygame.transform.rotozoom(pygame.image.load(path), 0, VIEW_ZOOM)


# A frame from the ship class's folder, or the ledger's copy when that class has no file for it
def load_ship_frame(class_folder, ledger_folder, name):
    path = class_folder / f"{name}.png"
    if not path.exists():
        path = ledger_folder / f"{name}.png"
    return load_sprite(str(path))


# The movement frames for one ship class, read from pngs/<ship_class>/
class ShipSprites:
    def __init__(self, class_folder, ledger_folder):
        self.ship = load_ship_frame(class_folder, ledger_folder, "ship")
        self.forward = load_ship_frame(class_folder, ledger_folder, "ship_forward")
        self.backward = load_ship_frame(class_folder, ledger_folder, "ship_backward")
        self.forward_left = load_ship_frame(class_folder, ledger_folder, "ship_forward_left")
        self.forward_right = load_ship_frame(class_folder, ledger_folder, "ship_forward_right")
        self.backward_left = load_ship_frame(class_folder, ledger_folder, "ship_backward_left")
        self.backward_right = load_ship_frame(class_folder, ledger_folder, "ship_backward_right")
        self.rotate_left = load_ship_frame(class_folder, ledger_folder, "ship_rotate_left")
        self.rotate_right = load_ship_frame(class_folder, ledger_folder, "ship_rotate_right")
        self.translate_left = load_ship_frame(class_folder, ledger_folder, "ship_translate_left")
        self.translate_right = load_ship_frame(class_folder, ledger_folder, "ship_translate_right")
        self.invisible = load_ship_frame(class_folder, ledger_folder, "ship_invisible")
        self.ally_ship = load_ship_frame(class_folder, ledger_folder, "ally_ship")
        self.enemy_ship = load_ship_frame(class_folder, ledger_folder, "enemy_ship")


def is_visible_to_camera(obj, camera_x, camera_y, screen_width, screen_height, extra_margin=0):
    # Get object position
    if hasattr(obj, 'rect'):
        obj_x, obj_y = obj.rect.center
    else:
        obj_x, obj_y = obj.pos_x, obj.pos_y

    # Viewport bounds: the console panels, less a 100 px margin so that objects partly
    # showing past a panel edge are still drawn
    panel_width = px(ui.PANEL_WIDTH) - 100 + extra_margin
    thin_height = px(ui.THIN_HEIGHT) - 100 + extra_margin

    world_left = panel_width
    world_right = screen_width - panel_width
    world_top = thin_height
    world_bottom = screen_height - thin_height

    # Convert to screen space
    screen_x, screen_y = world_to_view(obj_x, obj_y, camera_x, camera_y)

    # Check if within the viewport
    return (world_left < screen_x < world_right and
            world_top < screen_y < world_bottom)


class DrawGame:
    STAR_BUCKET_SIZE = 1000  # world units per bucket side

    def __init__(self, screen, world_width, world_height, derelicts):
        self.font_ftl = None
        self.ftl_particles = None
        self.player_trail = []

        self.screen = screen
        if getattr(sys, "frozen", False):
            base_path = Path(sys._MEIPASS)  # noqa
        else:
            base_path = Path(__file__).resolve().parent.parent

        asset_path = base_path / "assets"
        pngs = asset_path / "pngs"
        ledger_folder = pngs / "ledger"
        self.ship_sprites = {
            "ledger": ShipSprites(ledger_folder, ledger_folder),
            "hex": ShipSprites(pngs / "hex", ledger_folder),
            "prowler": ShipSprites(pngs / "prowler", ledger_folder),
            "lacuna": ShipSprites(pngs / "lacuna", ledger_folder),
            "sparrow": ShipSprites(pngs / "sparrow", ledger_folder),
            "dirge": ShipSprites(pngs / "dirge", ledger_folder),
            "lurker": ShipSprites(pngs / "lurker", ledger_folder),
        }

        self.ship_debris = load_sprite(os.path.join(asset_path, "pngs/world/ship_debris.png"))
        self.missile_sprite = load_sprite(os.path.join(asset_path, "pngs/base_missile/missile.png"))
        self.missile_no_fuel_sprite = load_sprite(os.path.join(asset_path, "pngs/base_missile/missile_no_fuel.png"))

        self.rocket_sprite = load_sprite(os.path.join(asset_path, "pngs/base_rocket/rocket.png"))
        self.rocket_no_fuel = load_sprite(os.path.join(asset_path, "pngs/base_rocket/rocket_no_fuel.png"))

        self.drone_sprite = load_sprite(os.path.join(asset_path, "pngs/world/drone.png"))
        self.drone_mining_sprite = load_sprite(os.path.join(asset_path, "pngs/world/drone_mining.png"))
        self.decoy_sprite = load_sprite(os.path.join(asset_path, "pngs/world/decoy.png"))
        self.pirate_sprite = load_sprite(os.path.join(asset_path, "pngs/world/pirate.png"))
        self.pirate_ambushing_sprite = load_sprite(os.path.join(asset_path, "pngs/world/pirate_ambushing.png"))
        self.bullet_sprite = load_sprite(os.path.join(asset_path, "pngs/bullet.png"))

        # One ready-to-blit image per derelict, in the same order as world.derelicts. Derelicts never move or turn.
        self.derelict_images = [derelict.image.convert_alpha() for derelict in derelicts]

        self.font_asteroid_name = fonts.font(14)

        # Generate starfield, then sort it into square world-space buckets so draw_stars
        # only visits the buckets the camera can see
        self.stars = generate_stars(world_width, 5000, world_width, world_height)
        self.stars_lower = generate_stars(world_width, 5000, world_width, world_height)

        self.star_buckets = {}
        self.star_lower_bucket = {}
        for star in self.stars:
            key = (star[0] // self.STAR_BUCKET_SIZE, star[1] // self.STAR_BUCKET_SIZE)
            self.star_buckets.setdefault(key, []).append(star)
        for star in self.stars_lower:
            key = (star[0] // self.STAR_BUCKET_SIZE, star[1] // self.STAR_BUCKET_SIZE)
            self.star_lower_bucket.setdefault(key, []).append(star)

    def draw_fog(self, fog_level):
        level = max(0, min(100, fog_level))
        alpha = round(level / 100 * 255)
        fog_surface = pygame.Surface(self.screen.get_size(), pygame.SRCALPHA)
        fog_surface.fill((180, 190, 200, alpha))
        self.screen.blit(fog_surface, (0, 0))
        if level > 5:
            warning_surf = fonts.font(32).render("[DANGER! DUST CLOUD DETECTED]", True, theme.RED)
            window_top = px(ui.THIN_HEIGHT)
            warning_rect = warning_surf.get_rect(center=(self.screen.get_width() // 2, window_top + px(30)))
            background_rect = warning_rect.inflate(px(24), px(12))
            pygame.draw.rect(self.screen, (0, 0, 0), background_rect)
            self.screen.blit(warning_surf, warning_rect)

    def class_sprites(self, ship):
        """The sprite set for a ship's class, falling back to the ledger's."""
        return self.ship_sprites.get(ship.ship_class, self.ship_sprites["ledger"])

    def pick_player_sprite(self, ship):
        """Choose the player's sprite from a thrust direction, turn input and speed."""
        # Retro is checked first: ship.thrusting is also True during a reverse burn

        sprites = self.class_sprites(ship)

        if ship.cloaking_value >= 5:
            return sprites.invisible

        if ship.translate_left:
            return sprites.translate_left
        elif ship.translate_right:
            return sprites.translate_right

        if ship.retro_thrust:
            if ship.rotate_left:
                return sprites.backward_left
            if ship.rotate_right:
                return sprites.backward_right
            return sprites.backward

        if ship.thrusting:
            if ship.rotate_left:
                return sprites.forward_left
            if ship.rotate_right:
                return sprites.forward_right
            return sprites.forward

        # Turning on the spot: no thrust and nearly stopped
        if not ship.thrusting and not ship.retro_thrust:
            if ship.rotate_left:
                return sprites.rotate_left
            if ship.rotate_right:
                return sprites.rotate_right

        return sprites.ship

    def draw_stars(self, camera_x, camera_y, show=True):
        """Draw starfield with camera offset"""
        if not show:
            return
        screen_width = self.screen.get_width()
        screen_height = self.screen.get_height()
        tint = theme.STAR_TINT

        # World-space range covered by the screen, plus the same 10 px margin as the per-star check
        margin = 10 / VIEW_ZOOM
        first_bucket_x = math.floor((camera_x - margin) / self.STAR_BUCKET_SIZE)
        last_bucket_x = math.floor((camera_x + screen_width / VIEW_ZOOM + margin) / self.STAR_BUCKET_SIZE)
        first_bucket_y = math.floor((camera_y - margin) / self.STAR_BUCKET_SIZE)
        last_bucket_y = math.floor((camera_y + screen_height / VIEW_ZOOM + margin) / self.STAR_BUCKET_SIZE)

        for bucket_x in range(first_bucket_x, last_bucket_x + 1):
            for bucket_y in range(first_bucket_y, last_bucket_y + 1):
                for star_x, star_y, brightness, size in self.star_buckets.get((bucket_x, bucket_y), []):
                    screen_x, screen_y = world_to_view(star_x, star_y, camera_x, camera_y)

                    # Only draw if on screen
                    if -10 < screen_x < screen_width + 10 and -10 < screen_y < screen_height + 10:
                        color = (brightness * tint[0] // 255, brightness * tint[1] // 255, brightness * tint[2] // 255)
                        pygame.draw.circle(self.screen, color, (screen_x, screen_y), size)

        camera_y *= 1.2
        camera_x *= 1.2

        for bucket_x in range(first_bucket_x, last_bucket_x + 1):
            for bucket_y in range(first_bucket_y, last_bucket_y + 1):
                for star_x, star_y, brightness, size in self.star_lower_bucket.get((bucket_x, bucket_y), []):
                    screen_x, screen_y = world_to_view(star_x, star_y, camera_x, camera_y)

                    # Only draw if on screen
                    if -10 < screen_x < screen_width + 10 and -10 < screen_y < screen_height + 10:
                        color = (brightness * tint[0] // 255, brightness * tint[1] // 255, brightness * tint[2] // 255)
                        pygame.draw.circle(self.screen, color, (screen_x, screen_y), size)

    def draw_asteroids(self, asteroids, camera_x, camera_y, show=True):
        if not show:
            return
        for asteroid in asteroids:
            if not is_visible_to_camera(asteroid, camera_x, camera_y, self.screen.get_width(), self.screen.get_height()):
                continue

            screen_x, screen_y = world_to_view(asteroid.pos_x, asteroid.pos_y, camera_x, camera_y)
            outline_color, fill_color = ASTEROID_COLORS.get(
                asteroid.material, (theme.ASTEROID, theme.ASTEROID_FILL))
            points = [(screen_x + ox * VIEW_ZOOM, screen_y + oy * VIEW_ZOOM) for ox, oy in asteroid.outline]
            pygame.draw.polygon(self.screen, fill_color, points)
            pygame.draw.polygon(self.screen, outline_color, points, 2)

            if asteroid.id_for_ui is not None:
                name_surf = self.font_asteroid_name.render(str(asteroid.id_for_ui), True, outline_color)
                self.screen.blit(name_surf, name_surf.get_rect(center=(screen_x, screen_y)))

    def draw_explosions(self, explosions, camera_x, camera_y, show=True):
        """Vector-style explosions: a flash, expanding rings and debris lines, in one phosphor colour."""
        if not show:
            return
        for explosion in explosions:
            centre = world_to_view(explosion.x, explosion.y, camera_x, camera_y)
            flash_radius = explosion.flash_radius() * VIEW_ZOOM
            if flash_radius >= 1:
                pygame.draw.circle(self.screen, FLASH_COLOR, centre, int(flash_radius))
            ring_color = phosphor_color(explosion.colour, explosion.fade)
            for radius in explosion.ring_radii():
                if radius >= 1:
                    pygame.draw.circle(self.screen, ring_color, centre, int(radius * VIEW_ZOOM), 1)
            for x, y, tail_x, tail_y, piece_fade in explosion.debris_points():
                color = phosphor_color(explosion.colour, piece_fade)
                pygame.draw.line(self.screen, color,
                                 world_to_view(tail_x, tail_y, camera_x, camera_y),
                                 world_to_view(x, y, camera_x, camera_y))

    def draw_missiles(self, missiles, camera_x, camera_y, show=True):
        if not show:
            return
        for missile in missiles:
            screen_x, screen_y = world_to_view(missile.pos_x, missile.pos_y, camera_x, camera_y)
            if missile.fuel > 0:
                rotated_sprite = pygame.transform.rotate(self.missile_sprite, missile.heading)
                rotated_rect = rotated_sprite.get_rect(center=(screen_x, screen_y))
                self.screen.blit(rotated_sprite, rotated_rect)
            else:
                rotated_sprite = pygame.transform.rotate(self.missile_no_fuel_sprite, missile.heading)
                rotated_rect = rotated_sprite.get_rect(center=(screen_x, screen_y))
                self.screen.blit(rotated_sprite, rotated_rect)

    def draw_rockets(self, rockets, camera_x, camera_y, show=True):
        if not show:
            return
        for rocket in rockets:
            screen_x, screen_y = world_to_view(rocket.pos_x, rocket.pos_y, camera_x, camera_y)
            if rocket.kind == 'bullet':
                rotated_sprite = pygame.transform.rotate(self.bullet_sprite, rocket.heading)
                rotated_rect = rotated_sprite.get_rect(center=(screen_x, screen_y))
                self.screen.blit(rotated_sprite, rotated_rect)
            elif rocket.fuel > 0:
                rotated_sprite = pygame.transform.rotate(self.rocket_sprite, rocket.heading)
                rotated_rect = rotated_sprite.get_rect(center=(screen_x, screen_y))
                self.screen.blit(rotated_sprite, rotated_rect)
            else:
                rotated_sprite = pygame.transform.rotate(self.rocket_no_fuel, rocket.heading)
                rotated_rect = rotated_sprite.get_rect(center=(screen_x, screen_y))
                self.screen.blit(rotated_sprite, rotated_rect)

    def draw_drones(self, drones, camera_x, camera_y, show=True):
        if not show:
            return
        for drone in drones:
            if is_visible_to_camera(drone, camera_x, camera_y, self.screen.get_width(), self.screen.get_height()):
                screen_x, screen_y = world_to_view(drone.pos_x, drone.pos_y, camera_x, camera_y)

                if drone.am_mining:
                    self.screen.blit(self.drone_mining_sprite, (screen_x, screen_y))
                else:
                    self.screen.blit(self.drone_sprite, (screen_x, screen_y))

    def draw_decoys(self, decoys, camera_x, camera_y, show=True):
        if not show:
            return
        for decoy in decoys:
            screen_x, screen_y = world_to_view(decoy.pos_x, decoy.pos_y, camera_x, camera_y)
            self.screen.blit(self.decoy_sprite, (screen_x, screen_y))

    def draw_chaff(self, chaff_list, camera_x, camera_y, show=True):
        if not show:
            return
        for chaff in chaff_list:
            if not is_visible_to_camera(chaff, camera_x, camera_y, self.screen.get_width(), self.screen.get_height()):
                continue
            t = chaff.lifetime / chaff.max_lifetime
            fade = max(0.0, 1.0 - t * t)
            color = (int(255 * fade), int(255 * fade), int(255 * fade))
            screen_x, screen_y = world_to_view(chaff.pos_x, chaff.pos_y, camera_x, camera_y)
            for dot in chaff.puff:
                pygame.draw.circle(self.screen, color,
                                   (screen_x + dot['x'] * VIEW_ZOOM, screen_y + dot['y'] * VIEW_ZOOM), 1)

    def draw_derelicts(self, derelicts, camera_x, camera_y, show=True):
        if not show:
            return
        for derelict, image in zip(derelicts, self.derelict_images):
            # add some extra width and height so the derelict doesn't pop in and out of existence since its so large
            if is_visible_to_camera(derelict, camera_x, camera_y, self.screen.get_width(), self.screen.get_height(), -800):
                screen_x, screen_y = world_to_view(derelict.pos_x, derelict.pos_y, camera_x, camera_y)
                image_rect = image.get_rect(center=(screen_x, screen_y))
                self.screen.blit(image, image_rect)

    def draw_player_name(self, ship, screen_x, screen_y):
        if not ship.callsign:
            return
        print()
        text_surf = fonts.font(15).render(ship.callsign, True, theme.GREEN)
        self.screen.blit(text_surf, text_surf.get_rect(center=(screen_x, screen_y - 30)))

    def draw_player_trail(self, ship, camera_x, camera_y):
        # Faint phosphor tracer of the player's recent path. Stationary frames add zero-length
        # segments, which are skipped, so the trail only shows where the ship has actually been.
        here = ship.rect.center
        trail = self.player_trail
        # A jump this big is a blink, not a path: start the trail again from the new spot
        if trail and math.hypot(here[0] - trail[-1][0], here[1] - trail[-1][1]) > BLINK_JUMP_DISTANCE:
            trail.clear()
        trail.append(here)
        if len(trail) > theme.SHIP_TRAIL_POINTS:
            del trail[0]

        segments = len(trail) - 1
        for i in range(segments):
            if trail[i] == trail[i + 1]:
                continue
            # Newest segment is brightest, the oldest fades toward black
            fade = theme.SHIP_TRAIL_BRIGHTNESS * (i + 1) / segments
            color = tuple(int(c * fade) for c in theme.GREEN)
            pygame.draw.line(self.screen, color,
                             world_to_view(trail[i][0], trail[i][1], camera_x, camera_y),
                             world_to_view(trail[i + 1][0], trail[i + 1][1], camera_x, camera_y), 1)

    def draw_ships(self, ships, camera_x, camera_y, player_ship, prox_scan, show=True, spectating=False):
        if not show:
            return

        for ship in ships:
            screen_x, screen_y = world_to_view(*ship.rect.center, camera_x, camera_y)

            # If we are spectating, we just skip all the junk below.
            if spectating:
                self.draw_player_name(ship, screen_x, screen_y)

                # Draw the wreckage of ships
                if not ship.alive and ship.wreckage_alive:
                    sprite = pygame.transform.rotate(self.ship_debris, ship.heading)
                    rotated_rect = sprite.get_rect(center=(screen_x, screen_y))
                    self.screen.blit(sprite, rotated_rect)
                    continue

                # Dont draw the wreckage of ships if its been mined.
                if not ship.alive and not ship.wreckage_alive:
                    continue

                if ship.ally and ship.alive and ship.wreckage_alive:
                    rotated_sprite = pygame.transform.rotate(self.class_sprites(ship).ally_ship, ship.heading)
                    rotated_sprite.set_alpha(ship.visibility)
                    rotated_rect = rotated_sprite.get_rect(center=(screen_x, screen_y))
                    self.screen.blit(rotated_sprite, rotated_rect)
                    continue
                else:
                    rotated_sprite = pygame.transform.rotate(self.class_sprites(ship).enemy_ship, ship.heading)
                    rotated_sprite.set_alpha(ship.visibility)
                    rotated_rect = rotated_sprite.get_rect(center=(screen_x, screen_y))
                    self.screen.blit(rotated_sprite, rotated_rect)
                    continue

            # DEAD SHIPS
            if not ship.alive and ship.wreckage_alive:
                sprite = pygame.transform.rotate(self.ship_debris, ship.heading)
                rotated_rect = sprite.get_rect(center=(screen_x, screen_y))
                self.screen.blit(sprite, rotated_rect)
                continue
            elif not ship.wreckage_alive:
                continue

            # PLAYER SHIP
            if ship.player_id == player_ship.player_id:
                self.draw_player_trail(ship, camera_x, camera_y)
                # Never fainter than SELF_MIN_ALPHA, so you can always find your own ship
                sprite = self.pick_player_sprite(ship)
                rotated_sprite = pygame.transform.rotate(sprite, ship.heading)
                rotated_sprite.set_alpha(max(ship.visibility, SELF_MIN_ALPHA))
                rotated_rect = rotated_sprite.get_rect(center=(screen_x, screen_y))
                self.screen.blit(rotated_sprite, rotated_rect)
                continue


            # OTHER SHIPS
            elif prox_scan:
                if ship.ally:
                    rotated_sprite = pygame.transform.rotate(self.class_sprites(ship).ally_ship, ship.heading)
                    rotated_sprite.set_alpha(ship.visibility)
                    rotated_rect = rotated_sprite.get_rect(center=(screen_x, screen_y))
                    self.screen.blit(rotated_sprite, rotated_rect)
                    continue

                rotated_sprite = pygame.transform.rotate(self.class_sprites(ship).enemy_ship, ship.heading)

                if player_ship.in_interference_zone and not player_ship.jammed:
                    if random.uniform(0, 3) < 1:
                        continue
                    random_offset_x = random.randint(-10, 10)
                    random_offset_y = random.randint(-10, 10)
                    screen_x += random_offset_x
                    screen_y += random_offset_y

                    rotated_sprite.set_alpha(ship.visibility)
                    rotated_rect = rotated_sprite.get_rect(center=(screen_x, screen_y))
                    self.screen.blit(rotated_sprite, rotated_rect)
                    continue

                elif player_ship.jammed:
                    if random.uniform(0, 1.5) < 1:
                        continue

                    # Make the enemy sprite jump around.
                    random_offset_x = random.randint(-SPRITE_RANDOM_OFFSET, SPRITE_RANDOM_OFFSET)
                    random_offset_y = random.randint(-SPRITE_RANDOM_OFFSET, SPRITE_RANDOM_OFFSET)
                    screen_x += random_offset_x
                    screen_y += random_offset_y

                    rotated_sprite.set_alpha(ship.visibility)
                    rotated_rect = rotated_sprite.get_rect(center=(screen_x, screen_y))
                    self.screen.blit(rotated_sprite, rotated_rect)
                else:
                    rotated_sprite.set_alpha(ship.visibility)
                    rotated_rect = rotated_sprite.get_rect(center=(screen_x, screen_y))
                    self.screen.blit(rotated_sprite, rotated_rect)

    def draw_pirates(self, pirates, camera_x, camera_y, show=True):
        if not show:
            return
        for pirate in pirates:
            screen_x, screen_y = world_to_view(*pirate.rect.center, camera_x, camera_y)

            if pirate.resting:
                rotated_sprite = pygame.transform.rotate(self.pirate_ambushing_sprite, pirate.heading)
                rotated_rect = rotated_sprite.get_rect(center=(screen_x, screen_y))
                self.screen.blit(rotated_sprite, rotated_rect)
            else:
                rotated_sprite = pygame.transform.rotate(self.pirate_sprite, pirate.heading)
                rotated_rect = rotated_sprite.get_rect(center=(screen_x, screen_y))
                self.screen.blit(rotated_sprite, rotated_rect)

    def draw_ftl_jump_tunnel(self, ftl_jumping, show=True):
        """Draw a hyperspace warp effect implying FTL speed, with a retro UI."""
        if not show:
            return
        if not ftl_jumping:
            # Clear the particle system when FTL ends
            self.ftl_particles = None
            return

        screen_width = self.screen.get_width()
        screen_height = self.screen.get_height()
        center_x = screen_width // 2
        center_y = screen_height // 2
        max_radius = math.hypot(center_x, center_y)

        # 1. Initialize the particle system (Unchanged)
        if self.ftl_particles is None:
            self.ftl_particles = []
            for _ in range(150):
                angle = random.uniform(0, 2 * math.pi)
                radius = random.uniform(10, max_radius)
                speed = random.uniform(2, 10)
                color = random.choice([
                    theme.WHITE,
                    theme.GREEN_BRIGHT,
                    theme.GREEN_DIM,
                ])
                self.ftl_particles.append([angle, radius, speed, color])

        # 2. Update and draw the warp streaks (Unchanged)
        for p in self.ftl_particles:
            angle, radius, speed, color = p

            tail_length = speed * 2.5
            tail_radius = max(1, radius - tail_length)

            x1 = center_x + math.cos(angle) * tail_radius
            y1 = center_y + math.sin(angle) * tail_radius
            x2 = center_x + math.cos(angle) * radius
            y2 = center_y + math.sin(angle) * radius

            thickness = int((radius / max_radius) * 4) + 1
            pygame.draw.line(self.screen, color, (int(x1), int(y1)), (int(x2), int(y2)), thickness)

            p[2] *= 1.08
            p[1] += p[2]

            if p[1] > max_radius * 1.2:
                p[0] = random.uniform(0, 2 * math.pi)
                p[1] = random.uniform(1, 15)
                p[2] = random.uniform(1, 4)

        # 3. Dashboard Text - Low-fidelity terminal styling
        self.font_ftl = fonts.font(44)

        # Hard on/off blink every 500ms instead of a smooth sine wave
        is_blink_on = (pygame.time.get_ticks() // 500) % 2 == 0

        if is_blink_on:
            ui_color = theme.GREEN

            # Antialiasing set to False (the middle argument) for pixelated edges
            ftl_text = self.font_ftl.render("JUMP SOLUTION: FIXED", True, ui_color)

            text_x = center_x - ftl_text.get_width() // 2
            text_y = screen_height - (screen_height // 4)

            # Calculate bounding box with padding
            pad_x, pad_y = 24, 12
            box_rect = pygame.Rect(
                text_x - pad_x,
                text_y - pad_y,
                ftl_text.get_width() + (pad_x * 2),
                ftl_text.get_height() + (pad_y * 2)
            )

            # Draw solid black background to block out warp streaks, then draw border
            pygame.draw.rect(self.screen, theme.BLACK, box_rect)
            pygame.draw.rect(self.screen, ui_color, box_rect, width=3)

            # Blit the text on top
            self.screen.blit(ftl_text, (text_x, text_y))

    def draw_ftl_arrival(self, ship_position, arrival_timer, camera_x, camera_y, max_duration=1.0, show=True):
        """Draw a high-impact FTL arrival: rupture flash, spike burst, and stacked shock waves."""
        if not show:
            return
        if arrival_timer <= 0.0 or arrival_timer >= max_duration:
            return

        progress = max(0.0, min(1.0, arrival_timer / max_duration))

        sx, sy = world_to_view(*ship_position, camera_x, camera_y)

        alpha = int(255 * (1.0 - progress))
        if alpha <= 0:
            return

        screen_w = self.screen.get_width()
        screen_h = self.screen.get_height()

        # --- 0. Rupture flash: brief full-frame wash as the ship tears in ---
        # Only in the first ~15% so it reads as the moment of arrival, not a fade.
        if progress < 0.15:
            flash_p = 1.0 - (progress / 0.15)
            flash_alpha = int(220 * flash_p)
            flash = pygame.Surface((screen_w, screen_h), pygame.SRCALPHA)
            flash.fill((*theme.WHITE, flash_alpha))
            self.screen.blit(flash, (0, 0))

        # Canvas for the radial elements
        max_reach = 260
        surf_size = max_reach * 2 + 20
        surf = pygame.Surface((surf_size, surf_size), pygame.SRCALPHA)
        center = (surf_size // 2, surf_size // 2)

        # --- 1. Impact core: hot flash that lingers longer than before ---
        if progress < 0.4:
            core_p = progress / 0.4
            core_radius = int(40 * math.sin(core_p * math.pi))
            if core_radius > 0:
                pygame.draw.circle(surf, (*theme.WHITE, alpha), center, core_radius)
                pygame.draw.circle(surf, (*theme.GREEN, int(alpha * 0.7)), center, core_radius + 12, width=3)
                pygame.draw.circle(surf, (*theme.GREEN_DIM, int(alpha * 0.35)), center, core_radius + 24, width=2)

        # --- 2. Exploding spike lines with bright leading heads ---
        num_spikes = 26
        for i in range(num_spikes):
            rng = random.Random(i * 307)
            angle = rng.uniform(0, math.tau)
            max_length = rng.uniform(120, max_reach)
            speed = rng.uniform(0.85, 1.15)
            color_choice = rng.choice([theme.WHITE, theme.GREEN, theme.GREEN_BRIGHT, theme.WHITE])

            eased_p = math.sin((progress * speed) * (math.pi / 2))
            dist_head = eased_p * max_length
            # Longer tails for a stronger sense of speed
            dist_tail = max(0.0, dist_head - (55 * (1.0 - progress)))

            x1 = center[0] + int(math.cos(angle) * dist_tail)
            y1 = center[1] + int(math.sin(angle) * dist_tail)
            x2 = center[0] + int(math.cos(angle) * dist_head)
            y2 = center[1] + int(math.sin(angle) * dist_head)

            line_alpha = int(alpha * rng.uniform(0.7, 1.0))
            if line_alpha > 0 and dist_head > dist_tail:
                pygame.draw.line(surf, (*color_choice, line_alpha), (x1, y1), (x2, y2), width=2)
                # Bright head dot at the leading tip
                pygame.draw.circle(surf, (*theme.WHITE, line_alpha), (x2, y2), 2)

        # --- 3. Stacked shock waves: three rings released in sequence ---
        for wave in range(3):
            wave_delay = wave * 0.12
            wave_p = (progress - wave_delay) / (1.0 - wave_delay) if progress > wave_delay else -1.0
            if 0.0 < wave_p < 1.0:
                shock_r = int(wave_p * max_reach)
                shock_alpha = int(alpha * (1.0 - wave_p) * 0.6)
                if shock_r > 0 and shock_alpha > 0:
                    pygame.draw.circle(surf, (*theme.GREEN_BRIGHT, shock_alpha), center, shock_r, width=2)

        self.screen.blit(surf, (sx - center[0], sy - center[1]))

    def draw_blink_arrival(self, ship_position, arrival_timer, camera_x, camera_y, max_duration=1.0, show=True):
        """Blink exit: a reticle closes on the ship, one ring pings out, and a readout confirms the lock."""
        if not show:
            return
        if arrival_timer <= 0.0 or arrival_timer >= max_duration:
            return

        progress = max(0.0, min(1.0, arrival_timer / max_duration))

        sx, sy = world_to_view(*ship_position, camera_x, camera_y)

        alpha = int(255 * (1.0 - progress))
        if alpha <= 0:
            return

        surf_size = 400
        surf = pygame.Surface((surf_size, surf_size), pygame.SRCALPHA)
        center = (surf_size // 2, surf_size // 2)

        # 1. Reticle: four corner brackets close from wide to tight on the ship over the first 40%
        close_p = min(1.0, progress / 0.4)
        ease = 1.0 - (1.0 - close_p) ** 3
        half = int(90 - 50 * ease)
        arm = 12
        for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            cx = center[0] + dx * half
            cy = center[1] + dy * half
            pygame.draw.line(surf, (*theme.WHITE, alpha), (cx, cy), (cx + arm * -dx, cy), 2)
            pygame.draw.line(surf, (*theme.WHITE, alpha), (cx, cy), (cx, cy + arm * -dy), 2)

        # 2. One thin ping ring expanding outwardly and fading
        ring_r = int(40 + progress * 150)
        pygame.draw.circle(surf, (*theme.GREEN, int(alpha * 0.6)), center, ring_r, width=1)

        self.screen.blit(surf, (sx - center[0], sy - center[1]))

        # 3. Readout below the reticle: plain text like the charge meter, holds then fades out
        text_alpha = 255 if progress < 0.6 else int(255 * (1.0 - (progress - 0.6) / 0.4))
        if text_alpha > 0:
            text_surf = fonts.font(16).render("BLINK COMPLETE // POS LOCKED", True, theme.GREEN)
            text_surf.set_alpha(text_alpha)
            self.screen.blit(text_surf, text_surf.get_rect(midtop=(sx, sy + 100)))

    def draw_laser(self, lasers, camera, show=True):

        if not show:
            return
        camera_x, camera_y = camera

        # Hotter color profile: white core, vibrant inner red, deep outer red glow
        LASER_CORE = theme.WHITE
        LASER_GLOW_INNER = theme.RED_BRIGHT
        LASER_GLOW_OUTER = theme.RED_DIM

        for laser in lasers:
            ship, end, t = laser.vessel, laser.end, laser.time_left

            sx, sy = world_to_view(*ship.rect.center, camera_x, camera_y)
            ex, ey = world_to_view(*end, camera_x, camera_y)

            # Beam: 3 layers for a richer, more intense gradient
            pygame.draw.line(self.screen, LASER_GLOW_OUTER, (sx, sy), (ex, ey), 8)
            pygame.draw.line(self.screen, LASER_GLOW_INNER, (sx, sy), (ex, ey), 4)
            pygame.draw.line(self.screen, LASER_CORE, (sx, sy), (ex, ey), 2)

            # Impact animation
            pulse = (t * 3) % 1.0  # 0 -> 1, repeating
            radius = int(4 + pulse * 12)  # grows slightly larger now (4 -> 16 px)
            alpha = int(255 * (1.0 - pulse))  # fades as it grows

            # Surface expanded slightly to accommodate the larger radius
            ring = pygame.Surface((40, 40), pygame.SRCALPHA)

            # Impact ring
            pygame.draw.circle(ring, (*LASER_GLOW_INNER, alpha), (20, 20), radius, 2)

            # Impact flare: a crosshair that shrinks/flickers as the ring expands
            flare_size = 6 - int(pulse * 4)
            if flare_size > 0:
                pygame.draw.line(ring, (*LASER_CORE, alpha), (20 - flare_size, 20), (20 + flare_size, 20), 1)
                pygame.draw.line(ring, (*LASER_CORE, alpha), (20, 20 - flare_size), (20, 20 + flare_size), 1)

            self.screen.blit(ring, (ex - 20, ey - 20))

            # Two-tone hot spot at the exact contact point
            pygame.draw.circle(self.screen, LASER_GLOW_INNER, (ex, ey), 4)
            pygame.draw.circle(self.screen, LASER_CORE, (ex, ey), 2)
