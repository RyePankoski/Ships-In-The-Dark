"""Pre-baked panel textures: a stencilled panel ID and corner rivets on a frame.

Each panel is rendered once (per screen size) into an opaque surface.
Blitting four opaque surfaces per frame is as cheap as the old rect fills.
"""
import pygame

from config import theme
from asset_handlers.ui_scale import px, ui_font


def _stencil(surf, label):
    """Stencilled panel ID in the bottom-right corner."""
    w, h = surf.get_size()
    t = ui_font(13).render_steady(label, True, theme.AMBER_FAINT)
    x, y = w - t.get_width() - px(18), h - t.get_height() - px(14)
    surf.blit(t, (x, y))


def _rivets(surf):
    w, h = surf.get_size()
    near, far = px(14), px(15)
    for x, y in ((near, near), (w - far, near), (near, h - far), (w - far, h - far)):
        pygame.draw.circle(surf, (0, 0, 0), (x + px(1), y + px(1)), px(3))
        pygame.draw.circle(surf, (24, 22, 14), (x, y), px(3))
        pygame.draw.line(surf, (8, 8, 5), (x - px(2), y + px(1)), (x + px(2), y - px(1)), px(1))  # screw slot
        surf.set_at((x - px(1), y - px(2)), (50, 45, 25))  # glint


def build_panel(size, label, border):
    """One panel's texture: background, stencil and rivets, then the frame."""
    w, h = size
    surf = pygame.Surface((w, h))
    surf.fill(theme.BG)

    if theme.GRIME_ENABLED:
        _stencil(surf, label)
        _rivets(surf)
    pygame.draw.rect(surf, border, surf.get_rect(), px(2))
    return surf
