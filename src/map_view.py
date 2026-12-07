"""Отрисовка карты: готовый фон из terrain.py, анимированная вода, руны, фонтаны, лес."""
import math

import pygame

import settings as cfg
from terrain import get_terrain
from utils import clamp, make_glow_circle

RIPPLE_COLOR = (200, 232, 248)
RUNE_GLOW = (190, 255, 235)


class MapView:
    """Рисует фон мира. Деревья и камни - объекты, которые рисуются вместе с юнитами по глубине."""

    def __init__(self):
        self.terrain = get_terrain()
        self.time = 0.0

    def update(self, dt):
        self.time += dt

    def draw_ground(self, screen, camera):
        area = pygame.Rect(int(camera.offset.x), int(camera.offset.y),
                           cfg.WINDOW_WIDTH, cfg.WINDOW_HEIGHT)
        screen.blit(self.terrain.background, (0, 0), area)
        self._draw_ripples(screen, camera)
        self._draw_fountains(screen, camera)
        self._draw_rune_glow(screen, camera)

    def _draw_ripples(self, screen, camera):
        rect = self.terrain.river_rect
        for index in range(cfg.RIVER_RIPPLES):
            x = rect.x + 14 + (index * 37) % (rect.width - 40)
            y = (index * 131 + self.time * cfg.RIPPLE_SPEED * (1 + index % 3 * 0.3)) % cfg.WORLD_HEIGHT
            start = camera.to_screen((x, y))
            length = 10 + index % 4 * 4
            pygame.draw.line(screen, RIPPLE_COLOR, start, (start[0] + length, start[1]), 2)

    def _draw_fountains(self, screen, camera):
        for team, pos in cfg.ANCIENT_POS.items():
            if not camera.is_visible(pos, margin=cfg.BASE_ZONE_RADIUS):
                continue
            center = camera.to_screen(pos)
            for phase in (0.0, 0.5):
                progress = (self.time * 0.5 + phase) % 1.0
                color = cfg.TEAM_LIGHT_COLOR[team]
                pygame.draw.circle(screen, color, center, int(24 + 52 * progress), 2)

    def _draw_rune_glow(self, screen, camera):
        pulse = 1 + math.sin(self.time * 3) * 0.12
        for pos in cfg.RUNE_SPOTS:
            if camera.is_visible(pos):
                radius = int(cfg.RUNE_SPOT_RADIUS * 1.6 * pulse)
                glow = make_glow_circle(radius, RUNE_GLOW, 46)
                screen.blit(glow, glow.get_rect(center=camera.to_screen(pos)))

    def visible_props(self, camera):
        """Деревья и камни в поле зрения: (глубина, картинка, x, y основания)."""
        margin = cfg.PROP_SORT_MARGIN
        left, top = camera.offset.x - margin, camera.offset.y - margin
        right, bottom = left + cfg.WINDOW_WIDTH + margin * 2, top + cfg.WINDOW_HEIGHT + margin * 2 + 80
        return [(y, image, x, y) for image, x, y in self.terrain.props
                if left <= x <= right and top <= y <= bottom]


def world_to_minimap(pos, rect):
    """Переводит точку мира в точку на миникарте rect."""
    x = rect.x + clamp(pos[0] / cfg.WORLD_WIDTH, 0, 1) * rect.width
    y = rect.y + clamp(pos[1] / cfg.WORLD_HEIGHT, 0, 1) * rect.height
    return (x, y)
