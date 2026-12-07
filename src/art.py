"""Инструменты для рисования моделей: сглаживание через суперсэмплинг и простые приёмы."""
import pygame

SUPERSAMPLE = 4  # модель рисуется в 4 раза крупнее, а потом уменьшается (получается гладко)


def shade(color, factor):
    """Делает цвет светлее (factor > 1) или темнее (factor < 1)."""
    return tuple(max(0, min(255, int(channel * factor))) for channel in color[:3])


def mix(first, second, amount):
    """Смешивает два цвета: amount=0 - первый, 1 - второй."""
    return tuple(int(first[i] + (second[i] - first[i]) * amount) for i in range(3))


class Painter:
    """Холст в «логических» пикселях. Всё рисуется крупно и в конце сжимается до нужного размера."""

    def __init__(self, width, height, scale=1):
        self.width = width
        self.height = height
        self.scale = scale
        self.k = SUPERSAMPLE * scale
        self.surface = pygame.Surface((int(width * self.k), int(height * self.k)), pygame.SRCALPHA)

    def _pt(self, point):
        return (point[0] * self.k, point[1] * self.k)

    def _outline_width(self):
        return max(1, int(self.k * 0.9))

    def circle(self, color, center, radius, outline=True):
        pygame.draw.circle(self.surface, color, self._pt(center), radius * self.k)
        if outline:
            pygame.draw.circle(self.surface, shade(color, 0.4), self._pt(center),
                               radius * self.k, self._outline_width())

    def ring(self, color, center, radius, width):
        pygame.draw.circle(self.surface, color, self._pt(center), radius * self.k,
                           max(1, int(width * self.k)))

    def ellipse(self, color, center, rx, ry, outline=True):
        rect = pygame.Rect((center[0] - rx) * self.k, (center[1] - ry) * self.k,
                           rx * 2 * self.k, ry * 2 * self.k)
        pygame.draw.ellipse(self.surface, color, rect)
        if outline:
            pygame.draw.ellipse(self.surface, shade(color, 0.4), rect, self._outline_width())

    def ellipse_ring(self, color, center, rx, ry, width):
        rect = pygame.Rect((center[0] - rx) * self.k, (center[1] - ry) * self.k,
                           rx * 2 * self.k, ry * 2 * self.k)
        pygame.draw.ellipse(self.surface, color, rect, max(1, int(width * self.k)))

    def poly(self, color, points, outline=True):
        pts = [self._pt(p) for p in points]
        pygame.draw.polygon(self.surface, color, pts)
        if outline:
            pygame.draw.polygon(self.surface, shade(color, 0.4), pts, self._outline_width())

    def rect(self, color, x, y, w, h, radius=0, outline=True):
        rect = pygame.Rect(x * self.k, y * self.k, w * self.k, h * self.k)
        pygame.draw.rect(self.surface, color, rect, border_radius=int(radius * self.k))
        if outline:
            pygame.draw.rect(self.surface, shade(color, 0.4), rect, self._outline_width(),
                             border_radius=int(radius * self.k))

    def line(self, color, start, end, width=1.0):
        pygame.draw.line(self.surface, color, self._pt(start), self._pt(end),
                         max(1, int(width * self.k)))

    def lines(self, color, points, width=1.0):
        pygame.draw.lines(self.surface, color, False, [self._pt(p) for p in points],
                          max(1, int(width * self.k)))

    def ball(self, color, center, radius):
        """Круг с объёмом: тёмный край, основной цвет и блик."""
        self.circle(shade(color, 0.75), center, radius)
        self.circle(color, (center[0] - radius * 0.12, center[1] - radius * 0.12),
                    radius * 0.82, outline=False)
        self.circle(shade(color, 1.35), (center[0] - radius * 0.3, center[1] - radius * 0.3),
                    radius * 0.35, outline=False)

    def glow(self, color, center, radius, alpha=110, steps=14):
        """Мягкое свечение: полупрозрачные круги накладываются на уже нарисованное."""
        size = int(radius * 2 * self.k)
        layer = pygame.Surface((size, size), pygame.SRCALPHA)
        for i in range(steps, 0, -1):
            part = i / steps
            level = int(alpha * (1 - part) ** 1.6)
            pygame.draw.circle(layer, (*color[:3], level), (size // 2, size // 2),
                               int(radius * self.k * part))
        self.surface.blit(layer, (center[0] * self.k - size / 2, center[1] * self.k - size / 2))

    def shadow(self, center, rx, ry, alpha=95):
        pygame.draw.ellipse(self.surface, (0, 0, 0, alpha), pygame.Rect(
            (center[0] - rx) * self.k, (center[1] - ry) * self.k, rx * 2 * self.k, ry * 2 * self.k))

    def finish(self):
        """Сжимает холст до итогового размера (с учётом scale) со сглаживанием."""
        size = (int(self.width * self.scale), int(self.height * self.scale))
        return pygame.transform.smoothscale(self.surface, size)
