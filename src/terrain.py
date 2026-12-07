"""Местность: текстуры травы и земли, река с мостом, базы, лагеря и лес."""
import math
import random

import pygame

import settings as cfg
from art import mix, shade
from sprites import prop_sprite
from utils import make_glow_circle

TILE = 256
_BUILT = {}


def _wrapped_draw(draw, x, y, margin=8):
    """Рисует элемент текстуры и его копии за краями, чтобы плитки стыковались без швов."""
    for ox in (-TILE, 0, TILE):
        for oy in (-TILE, 0, TILE):
            if -margin <= x + ox <= TILE + margin and -margin <= y + oy <= TILE + margin:
                draw(x + ox, y + oy)


def grass_tile(rng):
    tile = pygame.Surface((TILE, TILE))
    tile.fill(cfg.GRASS)
    for _ in range(46):
        radius = rng.randint(18, 44)
        color = shade(cfg.GRASS, rng.choice((0.9, 0.94, 1.07, 1.12)))
        _wrapped_draw(lambda x, y, r=radius, c=color: pygame.draw.circle(tile, c, (x, y), r),
                      rng.randint(0, TILE), rng.randint(0, TILE), 44)
    for _ in range(900):
        color = shade(cfg.GRASS, rng.uniform(0.72, 1.35))
        length = rng.randint(3, 7)
        lean = rng.randint(-2, 2)
        _wrapped_draw(lambda x, y, c=color, n=length, d=lean:
                      pygame.draw.line(tile, c, (x, y), (x + d, y - n)),
                      rng.randint(0, TILE), rng.randint(0, TILE), 8)
    return tile


def dirt_tile(rng):
    tile = pygame.Surface((TILE, TILE))
    tile.fill(cfg.DIRT)
    for _ in range(40):
        radius = rng.randint(16, 40)
        color = shade(cfg.DIRT, rng.choice((0.96, 0.98, 1.03, 1.05)))
        _wrapped_draw(lambda x, y, r=radius, c=color: pygame.draw.circle(tile, c, (x, y), r),
                      rng.randint(0, TILE), rng.randint(0, TILE), 40)
    for _ in range(700):
        color = shade(cfg.DIRT, rng.uniform(0.8, 1.2))
        _wrapped_draw(lambda x, y, c=color: pygame.draw.circle(tile, c, (x, y), 1),
                      rng.randint(0, TILE), rng.randint(0, TILE), 2)
    for _ in range(60):
        gray = rng.randint(120, 160)
        w, h = rng.randint(3, 7), rng.randint(2, 5)
        px, py = rng.randint(0, TILE), rng.randint(0, TILE)
        _wrapped_draw(lambda x, y, g=gray, a=w, b=h: (
            pygame.draw.ellipse(tile, (g - 30, g - 34, g - 40), pygame.Rect(x, y + 1, a, b)),
            pygame.draw.ellipse(tile, (g, g - 4, g - 10), pygame.Rect(x, y, a, b))),
            px, py, 8)
    return tile


def _tile_fill(surface, tile, rect):
    """Заливает прямоугольник rect плиткой."""
    for x in range(rect.x, rect.right, TILE):
        for y in range(rect.y, rect.bottom, TILE):
            area = pygame.Rect(0, 0, min(TILE, rect.right - x), min(TILE, rect.bottom - y))
            surface.blit(tile, (x, y), area)


def _soft_blob(surface, center, radius, color, alpha):
    for factor in (1.0, 0.72, 0.45):
        glow = make_glow_circle(int(radius * factor), color, max(2, alpha // 3))
        surface.blit(glow, glow.get_rect(center=center))


def _ragged_edge(surface, rng, points, grass_colors, size_range):
    """Вдоль линии points рисует неровный край из кустиков травы."""
    for x, y in points:
        radius = rng.randint(*size_range)
        color = rng.choice(grass_colors)
        pygame.draw.circle(surface, color, (x + rng.randint(-4, 4), y + rng.randint(-5, 5)), radius)


class Terrain:
    """Готовый фон мира и список деревьев. Строится один раз за запуск игры."""

    def __init__(self):
        rng = random.Random(cfg.MAP_SEED)
        self.background = pygame.Surface((cfg.WORLD_WIDTH, cfg.WORLD_HEIGHT))
        self.river_rect = pygame.Rect(cfg.RIVER_X - cfg.RIVER_WIDTH // 2, 0,
                                      cfg.RIVER_WIDTH, cfg.WORLD_HEIGHT)
        self.props = []  # (картинка, x, y основания)
        self._build(rng)
        self.minimap = pygame.transform.smoothscale(self.background, cfg.MINIMAP_SIZE)

    # ------------------------------------------------------------ сборка
    def _build(self, rng):
        bg = self.background
        grass, dirt = grass_tile(rng), dirt_tile(rng)
        _tile_fill(bg, grass, bg.get_rect())
        for _ in range(110):
            center = (rng.randint(0, cfg.WORLD_WIDTH), rng.randint(0, cfg.WORLD_HEIGHT))
            dark = rng.random() < 0.55
            _soft_blob(bg, center, rng.randint(90, 260),
                       (22, 60, 36) if dark else (120, 170, 80), 40 if dark else 26)
        self._draw_lane(bg, dirt, rng)
        self._draw_river(bg, rng)
        self._draw_bridge(bg)
        for team in (cfg.TEAM_RADIANT, cfg.TEAM_DIRE):
            self._draw_base(bg, team)
        for pos in cfg.CAMP_POSITIONS:
            self._draw_camp(bg, dirt, rng, pos)
        self._draw_pit(bg, rng)
        for pos in cfg.RUNE_SPOTS:
            self._draw_rune_spot(bg, pos)
        self._scatter_ground_details(bg, rng)
        self._place_props(bg, rng)
        self._draw_vignette(bg)

    def _is_free(self, x, y, margin=0):
        """Свободно ли место для дерева (не дорога, не река, не база, не лагерь)."""
        if abs(y - cfg.LANE_Y) < cfg.LANE_HALF_WIDTH + cfg.TREE_LANE_CLEARANCE + margin:
            return False
        if abs(x - cfg.RIVER_X) < cfg.RIVER_WIDTH // 2 + 40 + margin:
            return False
        for pos in cfg.ANCIENT_POS.values():
            if math.hypot(x - pos[0], y - pos[1]) < cfg.BASE_ZONE_RADIUS + 30:
                return False
        for pos in cfg.CAMP_POSITIONS:
            if math.hypot(x - pos[0], y - pos[1]) < cfg.CAMP_RADIUS + 26:
                return False
        return math.hypot(x - cfg.ROSHAN_POS[0], y - cfg.ROSHAN_POS[1]) > cfg.ROSHAN_PIT_RADIUS + 30

    def _draw_lane(self, bg, dirt, rng):
        top = cfg.LANE_Y - cfg.LANE_HALF_WIDTH
        lane = pygame.Rect(0, top, cfg.WORLD_WIDTH, cfg.LANE_HALF_WIDTH * 2)
        _tile_fill(bg, dirt, lane)
        for edge_y, direction in ((top, -1), (lane.bottom, 1)):
            xs = [(x, edge_y) for x in range(0, cfg.WORLD_WIDTH, 8)]
            for x, y in xs:
                pygame.draw.circle(bg, shade(cfg.DIRT, 0.72), (x, y - direction * 5),
                                   rng.randint(5, 9))
            _ragged_edge(bg, rng, [(x, y + direction * 2) for x, y in xs],
                         [shade(cfg.GRASS, f) for f in (0.85, 0.95, 1.05, 1.15)], (6, 12))
        for offset in (-60, 60):                                    # колеи
            points = [(x, cfg.LANE_Y + offset + math.sin(x / 140 + offset) * 9)
                      for x in range(0, cfg.WORLD_WIDTH + 40, 40)]
            pygame.draw.lines(bg, shade(cfg.DIRT, 0.86), False, points, 4)

    def _draw_river(self, bg, rng):
        rect = self.river_rect
        for x in range(rect.x - 22, rect.right + 22, 7):           # илистые берега
            for y in range(0, cfg.WORLD_HEIGHT, 18):
                pygame.draw.circle(bg, shade(cfg.MUD, rng.uniform(0.85, 1.15)),
                                   (x + rng.randint(-5, 5), y + rng.randint(-6, 6)),
                                   rng.randint(8, 13))
        for offset in range(rect.width):                            # вода: центр светлее
            t = abs(offset - rect.width / 2) / (rect.width / 2)
            color = mix(cfg.WATER_CENTER, cfg.WATER_EDGE, min(1.0, t ** 1.6))
            pygame.draw.line(bg, color, (rect.x + offset, 0), (rect.x + offset, cfg.WORLD_HEIGHT))
        for side in (rect.x, rect.right):                           # пена и камни по берегам
            for y in range(0, cfg.WORLD_HEIGHT, 14):
                pygame.draw.circle(bg, (190, 225, 240), (side + rng.randint(-3, 6), y), rng.randint(2, 4))
            for y in range(rng.randint(0, 60), cfg.WORLD_HEIGHT, 70):
                px = side + rng.randint(-26, 26) - (14 if side == rect.x else -14)
                pygame.draw.ellipse(bg, (84, 88, 96), pygame.Rect(px, y, 17, 11))
                pygame.draw.ellipse(bg, (140, 144, 152), pygame.Rect(px + 2, y + 1, 11, 6))

    def _draw_bridge(self, bg):
        rect = self.river_rect
        top = cfg.LANE_Y - cfg.LANE_HALF_WIDTH + 70
        height = cfg.LANE_HALF_WIDTH * 2 - 140
        for index, x in enumerate(range(rect.x - 28, rect.right + 28, 12)):
            color = (150, 110, 70) if index % 2 else (134, 98, 62)
            pygame.draw.rect(bg, color, pygame.Rect(x, top, 11, height))
            pygame.draw.line(bg, (86, 60, 38), (x, top), (x, top + height))
        for y in (top - 6, top + height):
            pygame.draw.rect(bg, (96, 66, 40), pygame.Rect(rect.x - 36, y, rect.width + 72, 7))
        for x in range(rect.x - 30, rect.right + 40, 56):
            for y in (top - 6, top + height + 1):
                pygame.draw.circle(bg, (70, 48, 30), (x, y + 3), 6)

    def _draw_base(self, bg, team):
        center = cfg.ANCIENT_POS[team]
        radius = cfg.BASE_ZONE_RADIUS
        dire = team == cfg.TEAM_DIRE
        stone = (74, 60, 66) if dire else (160, 168, 182)
        tc, light = cfg.TEAM_COLOR[team], cfg.TEAM_LIGHT_COLOR[team]
        pygame.draw.circle(bg, shade(stone, 0.6), center, radius + 8)
        pygame.draw.circle(bg, stone, center, radius)
        for ring in range(radius, 20, -34):                         # плитка по кругам
            pygame.draw.circle(bg, shade(stone, 0.9 if (ring // 34) % 2 else 1.06), center, ring)
        for angle in range(0, 360, 15):
            rad = math.radians(angle)
            end = (center[0] + math.cos(rad) * radius, center[1] + math.sin(rad) * radius)
            pygame.draw.line(bg, shade(stone, 0.72), center, end, 1)
        pygame.draw.circle(bg, tc, center, radius - 12, 4)           # руны команды
        for angle in range(0, 360, 20):
            rad = math.radians(angle)
            inner = (center[0] + math.cos(rad) * (radius - 30), center[1] + math.sin(rad) * (radius - 30))
            outer = (center[0] + math.cos(rad) * (radius - 14), center[1] + math.sin(rad) * (radius - 14))
            pygame.draw.line(bg, light, inner, outer, 3)
        pygame.draw.circle(bg, (60, 56, 64) if dire else (120, 128, 142), center, 104)
        pygame.draw.circle(bg, shade(cfg.WATER_EDGE, 0.8) if not dire else (110, 36, 40), center, 96)
        pygame.draw.circle(bg, cfg.WATER_CENTER if not dire else (200, 70, 60), center, 80)
        pygame.draw.circle(bg, light, center, 56, 2)
        for angle in range(45, 360, 90):                             # колонны
            rad = math.radians(angle)
            px = center[0] + math.cos(rad) * (radius - 52)
            py = center[1] + math.sin(rad) * (radius - 52)
            pygame.draw.ellipse(bg, shade(stone, 0.55), pygame.Rect(px - 8, py - 2, 26, 12))
            pygame.draw.rect(bg, shade(stone, 0.8), pygame.Rect(px - 9, py - 24, 18, 30))
            pygame.draw.rect(bg, shade(stone, 1.15), pygame.Rect(px - 9, py - 24, 7, 30))
            pygame.draw.circle(bg, light, (px, py - 28), 6)
            pygame.draw.circle(bg, tc, (px, py - 28), 4)

    def _draw_camp(self, bg, dirt, rng, pos):
        radius = cfg.CAMP_RADIUS
        pygame.draw.circle(bg, shade(cfg.DIRT, 0.7), pos, radius + 6)
        pygame.draw.circle(bg, cfg.DIRT, pos, radius)
        pygame.draw.circle(bg, shade(cfg.DIRT, 1.08), pos, radius - 22)
        for _ in range(26):
            angle = rng.uniform(0, 2 * math.pi)
            reach = rng.uniform(radius - 18, radius + 4)
            x, y = pos[0] + math.cos(angle) * reach, pos[1] + math.sin(angle) * reach
            pygame.draw.circle(bg, shade(cfg.GRASS, rng.uniform(0.9, 1.2)), (x, y), rng.randint(5, 9))
        for _ in range(9):                                           # камни и кости
            angle = rng.uniform(0, 2 * math.pi)
            reach = rng.uniform(radius - 34, radius - 6)
            x, y = pos[0] + math.cos(angle) * reach, pos[1] + math.sin(angle) * reach
            pygame.draw.ellipse(bg, (92, 94, 102), pygame.Rect(x - 8, y - 5, 17, 11))
            pygame.draw.ellipse(bg, (146, 150, 158), pygame.Rect(x - 6, y - 4, 11, 6))
        for _ in range(7):
            x, y = pos[0] + rng.randint(-40, 40), pos[1] + rng.randint(-34, 34)
            pygame.draw.line(bg, (236, 230, 214), (x, y), (x + rng.randint(-8, 8), y + rng.randint(-4, 4)), 3)

    def _draw_pit(self, bg, rng):
        pos, radius = cfg.ROSHAN_POS, cfg.ROSHAN_PIT_RADIUS
        pygame.draw.circle(bg, shade(cfg.MUD, 0.55), pos, radius + 10)
        pygame.draw.circle(bg, (58, 48, 44), pos, radius)
        pygame.draw.circle(bg, (36, 30, 30), pos, radius - 24)
        for index in range(14):                                      # зубцы скал вокруг ямы
            angle = 2 * math.pi * index / 14
            x, y = pos[0] + math.cos(angle) * (radius + 6), pos[1] + math.sin(angle) * (radius + 6)
            height = rng.randint(14, 24)
            pygame.draw.polygon(bg, (96, 98, 108), [(x - 9, y + 6), (x, y - height), (x + 9, y + 6)])
            pygame.draw.polygon(bg, (150, 154, 164), [(x - 9, y + 6), (x, y - height), (x - 1, y + 6)])

    def _draw_rune_spot(self, bg, pos):
        radius = cfg.RUNE_SPOT_RADIUS
        pygame.draw.circle(bg, (70, 90, 96), pos, radius + 4)
        pygame.draw.circle(bg, (112, 140, 146), pos, radius)
        pygame.draw.circle(bg, (60, 78, 84), pos, radius - 8)
        pygame.draw.circle(bg, (190, 255, 235), pos, radius - 3, 2)
        for angle in range(0, 360, 60):
            rad = math.radians(angle)
            pygame.draw.line(bg, (190, 255, 235),
                             (pos[0] + math.cos(rad) * 8, pos[1] + math.sin(rad) * 8),
                             (pos[0] + math.cos(rad) * (radius - 4), pos[1] + math.sin(rad) * (radius - 4)), 1)

    def _scatter_ground_details(self, bg, rng):
        """Цветы, пучки травы и мелкие камни в лесу."""
        for _ in range(900):
            x, y = rng.randint(0, cfg.WORLD_WIDTH), rng.randint(0, cfg.WORLD_HEIGHT)
            if not self._is_free(x, y, -20):
                continue
            kind = rng.random()
            if kind < 0.4:                                           # цветок
                color = rng.choice(((250, 240, 120), (255, 150, 190), (190, 160, 255), (255, 255, 255)))
                for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
                    pygame.draw.circle(bg, color, (x + dx, y + dy), 1)
                pygame.draw.circle(bg, (255, 190, 60), (x, y), 1)
            elif kind < 0.85:                                        # пучок травы
                color = shade(cfg.GRASS, rng.uniform(1.15, 1.5))
                for dx in (-3, 0, 3):
                    pygame.draw.line(bg, color, (x + dx, y), (x + dx * 2, y - rng.randint(6, 10)), 2)
            else:                                                    # камешек
                pygame.draw.ellipse(bg, (110, 114, 122), pygame.Rect(x, y, 9, 6))
                pygame.draw.ellipse(bg, (160, 164, 172), pygame.Rect(x + 1, y + 1, 5, 3))

    def _place_props(self, bg, rng):
        """Деревья и кусты. Густой лес по краям карты. Тени рисуются сразу в фон."""
        placed = []
        shadow = pygame.Surface((60, 24), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (0, 0, 0, 75), pygame.Rect(0, 0, 60, 24))
        attempts = 0
        while len(placed) < cfg.TREE_COUNT and attempts < 12000:
            attempts += 1
            x, y = rng.randint(10, cfg.WORLD_WIDTH - 10), rng.randint(10, cfg.WORLD_HEIGHT - 10)
            border = min(y, cfg.WORLD_HEIGHT - y) < cfg.TREE_BORDER_BAND
            if not border and not self._is_free(x, y):
                continue
            spacing = cfg.TREE_SPACING * (0.6 if border else 1.0)
            if any(math.hypot(x - px, y - py) < spacing for px, py in placed):
                continue
            placed.append((x, y))
            kind = "pine" if rng.random() < 0.7 else "oak"
            image = prop_sprite(kind, rng.randint(0, 2))
            bg.blit(shadow, (x - 30, y - 12))
            self.props.append((image, x, y + 6))
        for _ in range(140):
            x, y = rng.randint(10, cfg.WORLD_WIDTH - 10), rng.randint(10, cfg.WORLD_HEIGHT - 10)
            if self._is_free(x, y, -10):
                kind = "bush" if rng.random() < 0.65 else "rock"
                self.props.append((prop_sprite(kind, rng.randint(0, 1)), x, y + 6))
        self.props.sort(key=lambda prop: prop[2])

    def _draw_vignette(self, bg):
        """Тёмные края карты, чтобы мир не обрывался резко."""
        depth = 90
        horizontal = pygame.Surface((cfg.WORLD_WIDTH, depth), pygame.SRCALPHA)
        vertical = pygame.Surface((depth, cfg.WORLD_HEIGHT), pygame.SRCALPHA)
        for i in range(depth):
            alpha = int(200 * (1 - i / depth) ** 1.7)
            pygame.draw.line(horizontal, (6, 14, 10, alpha), (0, i), (cfg.WORLD_WIDTH, i))
            pygame.draw.line(vertical, (6, 14, 10, alpha), (i, 0), (i, cfg.WORLD_HEIGHT))
        bg.blit(horizontal, (0, 0))
        bg.blit(pygame.transform.flip(horizontal, False, True), (0, cfg.WORLD_HEIGHT - depth))
        bg.blit(vertical, (0, 0))
        bg.blit(pygame.transform.flip(vertical, True, False), (cfg.WORLD_WIDTH - depth, 0))


def get_terrain():
    """Местность строится один раз и переиспользуется при перезапуске боя."""
    if "terrain" not in _BUILT:
        _BUILT["terrain"] = Terrain()
    return _BUILT["terrain"]
