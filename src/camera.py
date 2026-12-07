"""Камера: следит за героем и переводит мировые координаты в экранные."""
import random

import pygame

import settings as cfg
from utils import clamp


class Camera:
    """Смещение окна просмотра относительно большого игрового мира."""

    def __init__(self):
        self.offset = pygame.Vector2(0, 0)
        self.shake_amount = 0.0

    def shake(self, amount):
        """Запускает тряску камеры (в пикселях); затухает сама."""
        self.shake_amount = max(self.shake_amount, amount)

    def follow(self, pos, dt=0.0):
        """Ставит камеру так, чтобы pos был в центре экрана (не выходя за карту)."""
        max_x = cfg.WORLD_WIDTH - cfg.WINDOW_WIDTH
        max_y = cfg.WORLD_HEIGHT - cfg.WINDOW_HEIGHT
        self.offset.x = clamp(pos[0] - cfg.WINDOW_WIDTH / 2, 0, max_x)
        self.offset.y = clamp(pos[1] - cfg.WINDOW_HEIGHT / 2, 0, max_y)
        if self.shake_amount > 0:
            self.offset.x += random.uniform(-self.shake_amount, self.shake_amount)
            self.offset.y += random.uniform(-self.shake_amount, self.shake_amount)
            self.shake_amount = max(0.0, self.shake_amount - cfg.SHAKE_DECAY * dt)
            self.offset.x = clamp(self.offset.x, 0, max_x)
            self.offset.y = clamp(self.offset.y, 0, max_y)

    def to_screen(self, pos):
        return (pos[0] - self.offset.x, pos[1] - self.offset.y)

    def to_world(self, screen_pos):
        return pygame.Vector2(screen_pos) + self.offset

    def is_visible(self, pos, margin=cfg.OFFSCREEN_MARGIN):
        x, y = self.to_screen(pos)
        return (-margin <= x <= cfg.WINDOW_WIDTH + margin
                and -margin <= y <= cfg.WINDOW_HEIGHT + margin)
