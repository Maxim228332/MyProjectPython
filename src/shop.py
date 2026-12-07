"""Окно магазина: вкладки, список предметов, покупка кликом или цифрами, улучшения."""
import pygame

import settings as cfg
from items import ITEMS_BY_CATEGORY
from ui import draw_text

LEFT_MOUSE_BUTTON = 1
HEADER_HEIGHT = 104
TABS = (("basic", "Базовые"), ("upgrade", "Улучшения"), ("consumable", "Расходуемые"))
TAB_HEIGHT = 30


class Shop:
    """Панель магазина. Игра при открытом магазине продолжается (как в Dota)."""

    def __init__(self):
        self.is_open = False
        self.tab = 0
        rows = max(len(items) for items in ITEMS_BY_CATEGORY.values())
        height = HEADER_HEIGHT + rows * cfg.SHOP_ROW_HEIGHT + cfg.SHOP_PADDING
        self.rect = pygame.Rect(0, cfg.SHOP_TOP, cfg.SHOP_WIDTH, height)
        self.rect.centerx = cfg.WINDOW_WIDTH // 2

    def toggle(self):
        self.is_open = not self.is_open

    def next_tab(self):
        self.tab = (self.tab + 1) % len(TABS)

    @property
    def items(self):
        return ITEMS_BY_CATEGORY[TABS[self.tab][0]]

    def _tab_rect(self, index):
        width = (self.rect.width - cfg.SHOP_PADDING * 2) // len(TABS)
        return pygame.Rect(self.rect.x + cfg.SHOP_PADDING + index * width,
                           self.rect.y + HEADER_HEIGHT - TAB_HEIGHT - cfg.BAR_GAP,
                           width - cfg.BAR_GAP, TAB_HEIGHT)

    def _row_rect(self, index):
        top = self.rect.y + HEADER_HEIGHT + index * cfg.SHOP_ROW_HEIGHT
        return pygame.Rect(self.rect.x + cfg.SHOP_PADDING, top,
                           self.rect.width - cfg.SHOP_PADDING * 2,
                           cfg.SHOP_ROW_HEIGHT - cfg.BAR_GAP)

    def item_at(self, pos):
        for index, item in enumerate(self.items):
            if self._row_rect(index).collidepoint(pos):
                return item
        return None

    def item_by_number(self, number):
        """Предмет по номеру строки (0 - первая) на текущей вкладке или None."""
        return self.items[number] if 0 <= number < len(self.items) else None

    def handle_click(self, event):
        """Левый клик: переключает вкладку (возвращает None) или возвращает предмет."""
        if not (self.is_open and event.type == pygame.MOUSEBUTTONDOWN
                and event.button == LEFT_MOUSE_BUTTON):
            return None
        for index in range(len(TABS)):
            if self._tab_rect(index).collidepoint(event.pos):
                self.tab = index
                return None
        return self.item_at(event.pos)

    def draw(self, screen, fonts, hero):
        if not self.is_open:
            return
        radius = cfg.BUTTON_BORDER_RADIUS
        pygame.draw.rect(screen, cfg.COLOR_PANEL, self.rect, border_radius=radius)
        pygame.draw.rect(screen, cfg.COLOR_ACCENT, self.rect, 2, border_radius=radius)
        draw_text(screen, fonts["normal"], "Магазин",
                  (self.rect.centerx, self.rect.y + cfg.SHOP_PADDING + 12), cfg.COLOR_ACCENT)
        draw_text(screen, fonts["small"], f"Золото: {int(hero.gold)}",
                  (self.rect.centerx, self.rect.y + 44), cfg.COLOR_GOLD)
        draw_text(screen, fonts["tiny"],
                  "Клик или цифры 1-0 - купить, Tab - вкладка, B - закрыть. "
                  "ПКМ по предмету в инвентаре (или Shift+1-6) - продать за 50%.",
                  (self.rect.centerx, self.rect.y + 66))
        for index, (_, label) in enumerate(TABS):
            tab_rect = self._tab_rect(index)
            color = cfg.COLOR_BUTTON_HOVER if index == self.tab else cfg.COLOR_ROW
            pygame.draw.rect(screen, color, tab_rect, border_radius=cfg.BAR_GAP)
            draw_text(screen, fonts["small"], label, tab_rect.center)
        hovered = self.item_at(pygame.mouse.get_pos())
        for index, item in enumerate(self.items):
            self._draw_row(screen, fonts, hero, index, item, item is hovered)

    def _draw_row(self, screen, fonts, hero, index, item, hovered):
        row = self._row_rect(index)
        affordable = hero.can_buy(item)
        if not affordable:
            color = cfg.COLOR_ROW_DISABLED
        else:
            color = cfg.COLOR_BUTTON_HOVER if hovered else cfg.COLOR_ROW
        pygame.draw.rect(screen, color, row, border_radius=cfg.BUTTON_BORDER_RADIUS)
        text_color = cfg.COLOR_TEXT if affordable else cfg.MINIMAP_BORDER
        number = (index + 1) % 10
        title = fonts["small"].render(f"{number}. {item.name}", True,
                                      cfg.ITEM_TIER_COLORS[item.tier] if affordable else text_color)
        screen.blit(title, (row.x + cfg.SHOP_PADDING, row.y + 2))
        description = item.description()
        if len(description) > 78:
            description = description[:75] + "..."
        desc = fonts["tiny"].render(description, True, text_color)
        screen.blit(desc, (row.x + cfg.SHOP_PADDING, row.y + 2 + title.get_height()))
        price = hero.price_of(item)
        label = f"{price} з" + (" (улучш.)" if price < item.cost else "")
        cost = fonts["small"].render(label, True, cfg.COLOR_GOLD if affordable else text_color)
        screen.blit(cost, (row.right - cost.get_width() - cfg.SHOP_PADDING, row.y + 2))
