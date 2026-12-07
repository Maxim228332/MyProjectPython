"""Элементы интерфейса: кнопки, текст, полоски."""
import pygame

import settings as cfg
from utils import wrap_text

LEFT_MOUSE_BUTTON = 1


class Button:
    """Кнопка с текстом. Срабатывает по клику левой кнопкой мыши."""

    def __init__(self, text, center, callback, font):
        self.text = text
        self.callback = callback
        self.font = font
        self.rect = pygame.Rect(0, 0, *cfg.BUTTON_SIZE)
        self.rect.center = center

    def handle_event(self, event):
        """Возвращает True, если по кнопке кликнули (и вызван callback)."""
        if (event.type == pygame.MOUSEBUTTONDOWN and event.button == LEFT_MOUSE_BUTTON
                and self.rect.collidepoint(event.pos)):
            self.callback()
            return True
        return False

    def draw(self, screen):
        hovered = self.rect.collidepoint(pygame.mouse.get_pos())
        color = cfg.COLOR_BUTTON_HOVER if hovered else cfg.COLOR_BUTTON
        pygame.draw.rect(screen, color, self.rect, border_radius=cfg.BUTTON_BORDER_RADIUS)
        draw_text(screen, self.font, self.text, self.rect.center)


def make_button_column(items, font, center_x, start_y):
    """Строит вертикальный список кнопок из пар (текст, действие)."""
    buttons = []
    step = cfg.BUTTON_SIZE[1] + cfg.BUTTON_GAP
    for index, (text, callback) in enumerate(items):
        center = (center_x, start_y + index * step)
        buttons.append(Button(text, center, callback, font))
    return buttons


def draw_text(screen, font, text, center, color=cfg.COLOR_TEXT):
    """Рисует текст так, чтобы center был его центром."""
    image = font.render(text, True, color)
    screen.blit(image, image.get_rect(center=center))


def draw_bar(screen, rect, ratio, color, back_color=cfg.COLOR_BAR_BACK):
    """Полоска (здоровье, опыт и т. п.): ratio от 0 до 1."""
    ratio = max(0.0, min(1.0, ratio))
    pygame.draw.rect(screen, back_color, rect)
    fill = rect.copy()
    fill.width = int(rect.width * ratio)
    pygame.draw.rect(screen, color, fill)


def draw_tooltip(screen, fonts, title, body, anchor):
    """Всплывающая подсказка над прямоугольником anchor."""
    font = fonts["tiny"]
    lines = wrap_text(body, font, cfg.TOOLTIP_WIDTH)
    pad = cfg.TOOLTIP_PADDING
    title_image = fonts["small"].render(title, True, cfg.COLOR_ACCENT)
    width = cfg.TOOLTIP_WIDTH + pad * 2
    height = pad * 2 + title_image.get_height() + len(lines) * font.get_height()
    rect = pygame.Rect(0, 0, width, height)
    rect.midbottom = (anchor.centerx, anchor.top - pad)
    rect.x = max(4, min(cfg.WINDOW_WIDTH - width - 4, rect.x))
    rect.y = max(4, rect.y)
    pygame.draw.rect(screen, cfg.COLOR_PANEL, rect, border_radius=cfg.BAR_GAP)
    pygame.draw.rect(screen, cfg.COLOR_ACCENT, rect, 1, border_radius=cfg.BAR_GAP)
    screen.blit(title_image, (rect.x + pad, rect.y + pad))
    y = rect.y + pad + title_image.get_height()
    for line in lines:
        screen.blit(font.render(line, True, cfg.COLOR_TEXT), (rect.x + pad, y))
        y += font.get_height()
