"""Небольшие вспомогательные функции и генераторы картинок."""
import pygame


def clamp(value, low, high):
    """Ограничивает value диапазоном [low, high]."""
    return max(low, min(high, value))


def make_circle_image(radius, color, outline_color=None, outline_width=3):
    """Создаёт прозрачную поверхность с нарисованным кругом."""
    surface = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
    center = (radius, radius)
    pygame.draw.circle(surface, color, center, radius)
    if outline_color is not None:
        pygame.draw.circle(surface, outline_color, center, radius, outline_width)
    return surface


_GLOW_CACHE = {}


def make_glow_circle(radius, color, alpha):
    """Полупрозрачный закрашенный круг (кэшируется, чтобы не создавать каждый кадр)."""
    key = (radius, color, alpha)
    if key not in _GLOW_CACHE:
        surface = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
        pygame.draw.circle(surface, (*color, alpha), (radius, radius), radius)
        _GLOW_CACHE[key] = surface
    return _GLOW_CACHE[key]


def wrap_text(text, font, max_width):
    """Разбивает текст на строки, чтобы каждая влезала в max_width пикселей."""
    lines, current = [], ""
    for word in text.split():
        candidate = f"{current} {word}".strip()
        if font.size(candidate)[0] <= max_width or not current:
            current = candidate
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines
