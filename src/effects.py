"""Визуальные эффекты: всплывающий текст и расходящееся кольцо."""
import math
import random

import pygame

import settings as cfg
from utils import make_glow_circle


class FloatingText(pygame.sprite.Sprite):
    """Текст (например, число урона), который поднимается вверх и тает."""

    def __init__(self, pos, text, color, font):
        super().__init__()
        self.image = font.render(text, True, color)
        self.pos = pygame.Vector2(pos)
        self.life = cfg.FLOAT_TEXT_TIME
        self.rect = self.image.get_rect(center=pos)

    def update(self, dt):
        self.life -= dt
        if self.life <= 0:
            self.kill()
            return
        self.pos.y -= cfg.FLOAT_TEXT_SPEED * dt
        self.rect.center = self.pos
        self.image.set_alpha(int(255 * self.life / cfg.FLOAT_TEXT_TIME))

    def draw(self, screen, camera):
        screen.blit(self.image, self.image.get_rect(center=camera.to_screen(self.pos)))


class RingEffect(pygame.sprite.Sprite):
    """Кольцо, быстро расширяющееся до max_radius (для взрыва и рывка)."""

    def __init__(self, pos, max_radius, color):
        super().__init__()
        self.pos = pygame.Vector2(pos)
        self.max_radius = max_radius
        self.color = color
        self.life = cfg.RING_TIME

    def update(self, dt):
        self.life -= dt
        if self.life <= 0:
            self.kill()

    def draw(self, screen, camera):
        progress = 1 - self.life / cfg.RING_TIME
        radius = max(2, int(self.max_radius * progress))
        width = max(1, int(cfg.RING_WIDTH * (1 - progress)) + 1)
        pygame.draw.circle(screen, self.color, camera.to_screen(self.pos), radius, width)


class Particle(pygame.sprite.Sprite):
    """Маленькая частица для взрывов: разлетается, замедляется и уменьшается."""

    def __init__(self, pos, velocity, color):
        super().__init__()
        self.pos = pygame.Vector2(pos)
        self.velocity = pygame.Vector2(velocity)
        self.color = color
        self.total_life = cfg.PARTICLE_LIFE * random.uniform(0.6, 1.0)
        self.life = self.total_life

    def update(self, dt):
        self.life -= dt
        if self.life <= 0:
            self.kill()
            return
        self.pos += self.velocity * dt
        self.velocity *= max(0.0, 1 - cfg.PARTICLE_DAMPING * dt)

    def draw(self, screen, camera):
        size = max(1, int(cfg.PARTICLE_SIZE * self.life / self.total_life))
        pygame.draw.circle(screen, self.color, camera.to_screen(self.pos), size)


def _position(obj):
    """Точка для луча: юнит (следим за ним) или обычная точка."""
    return obj.pos if hasattr(obj, "pos") else pygame.Vector2(obj)


class BeamEffect(pygame.sprite.Sprite):
    """Луч между двумя точками или юнитами (молния, цепь, удар). jagged - зигзаг."""

    def __init__(self, start, end, color, life=0.25, width=5, jagged=False, alive_check=None):
        super().__init__()
        self.start = start
        self.end = end
        self.color = color
        self.total_life = life
        self.life = life
        self.width = width
        self.jagged = jagged
        self.alive_check = alive_check
        self.offsets = [random.uniform(-1, 1) for _ in range(cfg.BEAM_SEGMENTS)]

    def update(self, dt):
        self.life -= dt
        if self.life <= 0 or (self.alive_check is not None and not self.alive_check()):
            self.kill()

    def draw(self, screen, camera):
        a = pygame.Vector2(_position(self.start))
        b = pygame.Vector2(_position(self.end))
        points = [a]
        if self.jagged and a != b:
            side = (b - a).normalize()
            side = pygame.Vector2(-side.y, side.x)
            for i in range(1, cfg.BEAM_SEGMENTS):
                base = a + (b - a) * i / cfg.BEAM_SEGMENTS
                points.append(base + side * self.offsets[i] * cfg.BEAM_JITTER)
        points.append(b)
        screen_points = [camera.to_screen(p) for p in points]
        ratio = max(0.2, self.life / self.total_life)
        width = max(1, int(self.width * ratio))
        pygame.draw.lines(screen, self.color, False, screen_points, width)
        pygame.draw.lines(screen, cfg.COLOR_TEXT, False, screen_points, max(1, width // 3))


class WarningCircle(pygame.sprite.Sprite):
    """Предупреждение об ударе: круг, внутри которого сжимается кольцо."""

    def __init__(self, pos, radius, color, life):
        super().__init__()
        self.pos = pygame.Vector2(pos)
        self.radius = int(radius)
        self.color = color
        self.total_life = life
        self.life = life

    def update(self, dt):
        self.life -= dt
        if self.life <= 0:
            self.kill()

    def draw(self, screen, camera):
        center = camera.to_screen(self.pos)
        glow = make_glow_circle(self.radius, self.color, cfg.WARNING_ALPHA)
        screen.blit(glow, glow.get_rect(center=center))
        pygame.draw.circle(screen, self.color, center, self.radius, 2)
        progress = 1 - self.life / self.total_life
        inner = max(3, int(self.radius * (1 - progress)))
        pygame.draw.circle(screen, cfg.COLOR_TEXT, center, inner, 2)


class PillarEffect(pygame.sprite.Sprite):
    """Столб света с неба в точку pos (Sun Strike, молния)."""

    def __init__(self, pos, color, life=0.35, width=cfg.PILLAR_WIDTH):
        super().__init__()
        self.pos = pygame.Vector2(pos)
        self.color = color
        self.total_life = life
        self.life = life
        self.width = width

    def update(self, dt):
        self.life -= dt
        if self.life <= 0:
            self.kill()

    def draw(self, screen, camera):
        x, y = camera.to_screen(self.pos)
        ratio = max(0.0, self.life / self.total_life)
        width = max(2, int(self.width * ratio))
        outer = pygame.Rect(0, 0, width, int(y) + 10)
        outer.midbottom = (x, y)
        pygame.draw.rect(screen, self.color, outer)
        inner = pygame.Rect(0, 0, max(1, width // 2), int(y) + 10)
        inner.midbottom = (x, y)
        pygame.draw.rect(screen, cfg.COLOR_TEXT, inner)


class Zone(pygame.sprite.Sprite):
    """Область на земле: наносит урон, замедляет, накладывает статусы. Может двигаться."""

    def __init__(self, pos, radius, duration, team, owner, color, dps=0.0, slow=0.0,
                 velocity=(0, 0), statuses=()):
        super().__init__()
        self.pos = pygame.Vector2(pos)
        self.radius = int(radius)
        self.life = duration
        self.team = team
        self.owner = owner
        self.color = color
        self.dps = dps
        self.slow = slow
        self.velocity = pygame.Vector2(velocity)
        self.statuses = statuses
        self.age = 0.0

    def update(self, dt, world):
        self.life -= dt
        self.age += dt
        if self.life <= 0:
            self.kill()
            return
        self.pos += self.velocity * dt
        for unit in world.enemies_of(self.team):
            if unit.pos.distance_to(self.pos) - unit.radius > self.radius:
                continue
            if self.dps:
                unit.dot_damage(self.dps * dt, self.owner)
            if self.slow:
                unit.apply_status("slow", 0.3, self.slow, self.owner)
            for name, duration, value in self.statuses:
                unit.apply_status(name, duration, value, self.owner)
        if self.velocity.length() > 0:
            world.trail_particle(self.pos, self.color)

    def draw(self, screen, camera):
        if not camera.is_visible(self.pos, margin=self.radius):
            return
        center = camera.to_screen(self.pos)
        glow = make_glow_circle(self.radius, self.color, cfg.ZONE_ALPHA)
        screen.blit(glow, glow.get_rect(center=center))
        pygame.draw.circle(screen, self.color, center, self.radius, 2)
        for i in range(7):
            angle = self.age * 1.5 + i * 0.9
            reach = self.radius * (0.25 + 0.65 * ((i * 37) % 10) / 10)
            point = (center[0] + math.cos(angle) * reach, center[1] + math.sin(angle) * reach)
            pygame.draw.circle(screen, cfg.COLOR_TEXT, point, 2)
