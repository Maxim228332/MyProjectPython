"""Снаряды: самонаводящиеся (по цели) и летящие по прямой, с разным видом."""
import math

import pygame

import settings as cfg
from utils import make_circle_image, make_glow_circle

CHAIN_COLOR = (150, 110, 70)


class Projectile(pygame.sprite.Sprite):
    """Снаряд команды team.

    Есть цель - летит к ней (обычная атака). Иначе летит по прямой и вызывает on_hit(unit)
    у каждого задетого врага (если pierce=True - не исчезает после первого попадания).
    style: orb, arrow, hook (цепь к владельцу), tornado, wave.
    """

    def __init__(self, pos, damage, team, owner=None, target=None, direction=None,
                 speed=cfg.PROJECTILE_SPEED, color=cfg.TEAM_COLOR[cfg.TEAM_RADIANT],
                 radius=cfg.PROJECTILE_RADIUS, max_distance=None, on_hit=None,
                 pierce=False, style="orb", tether=None, trail=False):
        super().__init__()
        self.radius = radius
        self.pos = pygame.Vector2(pos)
        self.damage = damage
        self.team = team
        self.owner = owner
        self.target = target
        self.direction = pygame.Vector2(direction).normalize() if direction else None
        self.speed = speed
        self.color = color
        self.max_distance = max_distance
        self.on_hit = on_hit
        self.pierce = pierce
        self.style = style
        self.tether = tether
        self.trail = trail
        self.travelled = 0.0
        self.age = 0.0
        self.hit_ids = set()
        self.image = make_circle_image(radius, color)
        self.rect = self.image.get_rect(center=pos)

    def update(self, dt, world):
        self.age += dt
        step = self.speed * dt
        if self.target is not None:
            self._fly_to_target(step, world)
        elif self.direction is not None:
            self._fly_straight(step, world)
        else:
            self.kill()
        self.rect.center = self.pos
        if self.trail and self.alive():
            world.trail_particle(self.pos, self.color)

    def _fly_to_target(self, step, world):
        if not self.target.is_alive:
            self.kill()
            return
        to_target = self.target.pos - self.pos
        distance = to_target.length()
        if distance <= step + self.target.radius:
            dealt = self.target.take_damage(self.damage, self.owner)
            if self.owner is not None:
                self.owner.on_attack_hit(self.target, dealt, world)
            self.kill()
        else:
            self.pos += to_target / distance * step

    def _fly_straight(self, step, world):
        self.pos += self.direction * step
        self.travelled += step
        for unit in world.enemies_of(self.team):
            if id(unit) in self.hit_ids:
                continue
            if self.pos.distance_to(unit.pos) <= unit.radius + self.radius:
                self.hit_ids.add(id(unit))
                if self.on_hit is not None:
                    self.on_hit(unit)
                else:
                    unit.take_damage(self.damage, self.owner)
                if not self.pierce:
                    self.kill()
                    return
        if self.max_distance is not None and self.travelled >= self.max_distance:
            self.kill()

    # ------------------------------------------------------------ отрисовка
    def draw(self, screen, camera):
        if not camera.is_visible(self.pos):
            return
        center = camera.to_screen(self.pos)
        if self.style == "orb" or self.direction is None:
            glow = make_glow_circle(self.radius * 3, self.color, 90)
            screen.blit(glow, glow.get_rect(center=center))
            screen.blit(self.image, self.image.get_rect(center=center))
        elif self.style == "arrow":
            tail = (center[0] - self.direction.x * 26, center[1] - self.direction.y * 26)
            pygame.draw.line(screen, self.color, tail, center, 4)
            pygame.draw.circle(screen, cfg.COLOR_TEXT, center, 3)
        elif self.style == "hook":
            if self.tether is not None:
                pygame.draw.line(screen, CHAIN_COLOR, camera.to_screen(self.tether.pos), center, 3)
            pygame.draw.circle(screen, self.color, center, self.radius)
            pygame.draw.circle(screen, cfg.COLOR_TEXT, center, self.radius, 2)
        elif self.style == "tornado":
            self._draw_tornado(screen, center)
        elif self.style == "wave":
            self._draw_wave(screen, center)

    def _draw_tornado(self, screen, center):
        for i in range(6):
            angle = self.age * 9 + i * 1.05
            reach = self.radius * (i + 1) / 6
            point = (center[0] + math.cos(angle) * reach, center[1] + math.sin(angle) * reach * 0.6)
            pygame.draw.circle(screen, self.color, point, 4 + i // 2)
        pygame.draw.circle(screen, self.color, center, self.radius, 2)

    def _draw_wave(self, screen, center):
        side = pygame.Vector2(-self.direction.y, self.direction.x)
        points = []
        for s in (-1, -0.5, 0, 0.5, 1):
            offset = side * s * self.radius - self.direction * abs(s) * self.radius * 0.6
            points.append((center[0] + offset.x, center[1] + offset.y))
        pygame.draw.lines(screen, self.color, False, points, 5)
        pygame.draw.lines(screen, cfg.COLOR_TEXT, False, points, 2)
