"""Руны на реке: лечение или золото. Их может подобрать любой герой."""
import pygame

import settings as cfg
from utils import make_circle_image

KIND_HEAL = "heal"
KIND_GOLD = "gold"
RUNE_COLORS = {KIND_HEAL: cfg.COLOR_RUNE_HEAL, KIND_GOLD: cfg.COLOR_RUNE_GOLD}


class Rune(pygame.sprite.Sprite):
    """Руна: kind = 'heal' (восстанавливает HP и ману) или 'gold' (даёт золото)."""

    def __init__(self, pos, kind):
        super().__init__()
        self.kind = kind
        self.radius = cfg.RUNE_RADIUS
        self.pos = pygame.Vector2(pos)
        self.image = make_circle_image(self.radius, RUNE_COLORS[kind], cfg.COLOR_TEXT, 2)
        self.rect = self.image.get_rect(center=pos)

    def apply(self, hero):
        """Применяет эффект к герою и убирает руну. Возвращает текст для всплывашки."""
        self.kill()
        if self.kind == KIND_HEAL:
            hero.heal(hero.max_hp * cfg.RUNE_HEAL_RATIO)
            hero.mana = min(float(hero.max_mana), hero.mana + hero.max_mana * cfg.RUNE_HEAL_RATIO)
            return "Лечение!"
        hero.earn(cfg.RUNE_GOLD)
        return f"+{cfg.RUNE_GOLD} золота"

    def draw(self, screen, camera):
        if camera.is_visible(self.pos):
            screen.blit(self.image, self.image.get_rect(center=camera.to_screen(self.pos)))
