"""Менеджер состояний и простые экраны: меню, управление, пауза, конец игры."""
import pygame

import settings as cfg
from heroes import HERO_DEFS, HERO_ORDER, make_hero_image
from ui import draw_text, make_button_column
from utils import wrap_text


class State:
    """Базовый класс состояния игры."""

    overlay = False  # True - состояние рисуется поверх предыдущего (пауза)

    def __init__(self, game, manager):
        self.game = game
        self.manager = manager

    def handle_event(self, event):
        """Обработка одного события."""

    def update(self, dt):
        """Обновление логики."""

    def draw(self, screen):
        """Отрисовка."""


class StateManager:
    """Хранит стек состояний. Обновляется и получает события только верхнее."""

    def __init__(self, game):
        self.game = game
        self._registry = {}
        self._stack = []

    def register(self, name, state_class):
        self._registry[name] = state_class

    def _create(self, name, kwargs):
        return self._registry[name](self.game, self, **kwargs)

    def change(self, name, **kwargs):
        """Заменить все состояния одним новым."""
        self._stack = [self._create(name, kwargs)]

    def push(self, name, **kwargs):
        """Положить новое состояние поверх текущего (например, паузу)."""
        self._stack.append(self._create(name, kwargs))

    def pop(self):
        """Убрать верхнее состояние и вернуться к предыдущему."""
        if len(self._stack) > 1:
            self._stack.pop()

    @property
    def current(self):
        return self._stack[-1]

    def handle_event(self, event):
        self.current.handle_event(event)

    def update(self, dt):
        self.current.update(dt)

    def draw(self, screen):
        first = len(self._stack) - 1
        while first > 0 and self._stack[first].overlay:
            first -= 1
        for state in self._stack[first:]:
            state.draw(screen)


class MenuState(State):
    """Стартовое меню."""

    def __init__(self, game, manager):
        super().__init__(game, manager)
        items = [
            ("Играть", self.start_game),
            ("Управление", lambda: manager.push("controls")),
            ("Настройки", lambda: manager.push("settings")),
            ("Выход", self.quit_game),
        ]
        self.buttons = make_button_column(
            items, game.fonts["normal"], cfg.WINDOW_WIDTH // 2, cfg.MENU_BUTTONS_Y
        )

    def start_game(self):
        self.manager.change("hero_select")

    def quit_game(self):
        self.game.running = False

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                self.start_game()
            elif event.key == pygame.K_ESCAPE:
                self.quit_game()
            return
        for button in self.buttons:
            if button.handle_event(event):
                return

    def draw(self, screen):
        screen.fill(cfg.COLOR_BG)
        center_x = cfg.WINDOW_WIDTH // 2
        draw_text(screen, self.game.fonts["big"], "DOTA-LIKE", (center_x, cfg.MENU_TITLE_Y),
                  cfg.COLOR_ACCENT)
        draw_text(screen, self.game.fonts["small"], f"Рекорд: {self.game.high_score}",
                  (center_x, cfg.MENU_SUBTITLE_Y))
        for button in self.buttons:
            button.draw(screen)


class ControlsState(State):
    """Экран с правилами и управлением."""

    LINES = (
        "ПКМ по земле - идти, ПКМ по врагу - атаковать. F11 или Alt+Enter - полный экран",
        "Q W E R - способности, у Инвокера ещё D и F (заклинания, призванные клавишей R)",
        "Наведите мышь на способность или предмет внизу экрана - появится описание",
        "Лесные лагеря (по краям карты) дают золото и опыт. Рошан даёт Эгиду",
        "B - магазин, Tab - вкладка, 1-0 - купить. Из компонентов собираются улучшения",
        "1-6 (магазин закрыт) - применить активный предмет, U - выкуп после смерти",
        "Статусы над юнитами: жёлтый - оглушение, синий - замедление, зелёный - корни",
        "Уничтожьте обе башни врага, затем трон. P или Esc - пауза",
        "",
        "Esc или Enter - назад",
    )

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key in (
                pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_SPACE):
            self.manager.pop()
        elif event.type == pygame.MOUSEBUTTONDOWN:
            self.manager.pop()

    def draw(self, screen):
        screen.fill(cfg.COLOR_BG)
        center_x = cfg.WINDOW_WIDTH // 2
        draw_text(screen, self.game.fonts["big"], "УПРАВЛЕНИЕ", (center_x, cfg.MENU_TITLE_Y),
                  cfg.COLOR_ACCENT)
        for index, line in enumerate(self.LINES):
            y = cfg.MENU_SUBTITLE_Y + 20 + index * cfg.CONTROLS_LINE_HEIGHT
            draw_text(screen, self.game.fonts["small"], line, (center_x, y))


class HeroSelectState(State):
    """Выбор героя: карточки с эмблемой, ролью и списком способностей."""

    def __init__(self, game, manager):
        super().__init__(game, manager)
        width, height = cfg.HERO_CARD_SIZE
        total = len(HERO_ORDER) * width + (len(HERO_ORDER) - 1) * cfg.HERO_CARD_GAP
        left = (cfg.WINDOW_WIDTH - total) // 2
        self.cards = [pygame.Rect(left + i * (width + cfg.HERO_CARD_GAP), cfg.HERO_CARD_TOP,
                                  width, height) for i in range(len(HERO_ORDER))]
        self.emblems = [make_hero_image(HERO_DEFS[key], cfg.TEAM_RADIANT, 2) for key in HERO_ORDER]

    def select(self, index):
        self.game.selected_hero = HERO_ORDER[index]
        self.manager.change("play")

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.manager.change("menu")
            else:
                for index in range(len(HERO_ORDER)):
                    if event.key == pygame.K_1 + index:
                        self.select(index)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for index, card in enumerate(self.cards):
                if card.collidepoint(event.pos):
                    self.select(index)
                    return

    def draw(self, screen):
        screen.fill(cfg.COLOR_BG)
        draw_text(screen, self.game.fonts["big"], "ВЫБОР ГЕРОЯ",
                  (cfg.WINDOW_WIDTH // 2, 54), cfg.COLOR_ACCENT)
        draw_text(screen, self.game.fonts["small"], "Клик или цифры 1-7. Esc - назад",
                  (cfg.WINDOW_WIDTH // 2, 104))
        mouse = pygame.mouse.get_pos()
        for index, key in enumerate(HERO_ORDER):
            self._draw_card(screen, index, HERO_DEFS[key], self.cards[index].collidepoint(mouse))

    def _draw_card(self, screen, index, hero_def, hovered):
        card = self.cards[index]
        color = cfg.COLOR_BUTTON_HOVER if hovered else cfg.COLOR_PANEL
        pygame.draw.rect(screen, color, card, border_radius=cfg.BUTTON_BORDER_RADIUS)
        pygame.draw.rect(screen, hero_def.color, card, 2, border_radius=cfg.BUTTON_BORDER_RADIUS)
        emblem = self.emblems[index]
        screen.blit(emblem, emblem.get_rect(midtop=(card.centerx, card.y + cfg.HUD_MARGIN)))
        y = card.y + cfg.HUD_MARGIN + emblem.get_height() + cfg.BAR_GAP
        fonts = self.game.fonts
        draw_text(screen, fonts["small"], f"{index + 1}. {hero_def.name}", (card.centerx, y + 10),
                  cfg.COLOR_ACCENT)
        draw_text(screen, fonts["tiny"], hero_def.role, (card.centerx, y + 32))
        y += 48
        stats = f"HP {hero_def.hp}  MP {hero_def.mana}  ATK {hero_def.damage}"
        draw_text(screen, fonts["tiny"], stats, (card.centerx, y))
        y += 20
        for ability in hero_def.abilities:
            line = f"{ability.key.upper()}: {ability.name[:17]}"
            screen.blit(fonts["tiny"].render(line, True, ability.color), (card.x + 10, y))
            y += fonts["tiny"].get_height() + 1
        y += cfg.BAR_GAP
        for line in wrap_text(hero_def.description, fonts["tiny"], card.width - 20):
            screen.blit(fonts["tiny"].render(line, True, cfg.COLOR_TEXT), (card.x + 10, y))
            y += fonts["tiny"].get_height()


class SettingsState(State):
    """Настройки: громкость музыки и звуков, сложность. Сохраняются в файл."""

    KEYS = ("music", "sfx", "difficulty", "fullscreen")

    def __init__(self, game, manager):
        super().__init__(game, manager)
        items = [(key, lambda key=key: self._cycle(key)) for key in self.KEYS]
        items.append(("Назад", manager.pop))
        self.buttons = make_button_column(
            items, game.fonts["normal"], cfg.WINDOW_WIDTH // 2, cfg.MENU_BUTTONS_Y
        )
        self._refresh_labels()

    def _cycle(self, key):
        self.game.cycle_setting(key)
        self._refresh_labels()

    def _refresh_labels(self):
        settings = self.game.settings
        difficulty = cfg.DIFFICULTIES[settings["difficulty"]]["name"]
        labels = (
            f"Музыка: {int(settings['music'] * 100)}%",
            f"Звуки: {int(settings['sfx'] * 100)}%",
            f"Сложность: {difficulty}",
            "Полный экран: " + ("вкл" if settings["fullscreen"] else "выкл"),
        )
        for button, label in zip(self.buttons, labels):
            button.text = label

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.manager.pop()
            return
        for button in self.buttons:
            if button.handle_event(event):
                return

    def draw(self, screen):
        screen.fill(cfg.COLOR_BG)
        draw_text(screen, self.game.fonts["big"], "НАСТРОЙКИ",
                  (cfg.WINDOW_WIDTH // 2, cfg.MENU_TITLE_Y), cfg.COLOR_ACCENT)
        for button in self.buttons:
            button.draw(screen)


class PauseState(State):
    """Пауза. Рисуется поверх игры, сама игра при этом не обновляется."""

    overlay = True

    def __init__(self, game, manager):
        super().__init__(game, manager)
        items = [
            ("Продолжить", manager.pop),
            ("В главное меню", lambda: manager.change("menu")),
        ]
        self.buttons = make_button_column(
            items, game.fonts["normal"], cfg.WINDOW_WIDTH // 2, cfg.MENU_BUTTONS_Y
        )

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_p):
            self.manager.pop()
            return
        for button in self.buttons:
            if button.handle_event(event):
                return

    def draw(self, screen):
        overlay = pygame.Surface((cfg.WINDOW_WIDTH, cfg.WINDOW_HEIGHT), pygame.SRCALPHA)
        overlay.fill(cfg.COLOR_OVERLAY)
        screen.blit(overlay, (0, 0))
        draw_text(screen, self.game.fonts["big"], "ПАУЗА",
                  (cfg.WINDOW_WIDTH // 2, cfg.MENU_TITLE_Y), cfg.COLOR_ACCENT)
        for button in self.buttons:
            button.draw(screen)


class GameOverState(State):
    """Экран завершения: счёт, рекорд и возможность сыграть заново."""

    def __init__(self, game, manager, score=0, is_record=False, victory=False, details=""):
        super().__init__(game, manager)
        self.score = score
        self.is_record = is_record
        self.victory = victory
        self.details = details
        items = [
            ("Играть снова", lambda: manager.change("play")),
            ("В главное меню", lambda: manager.change("menu")),
        ]
        self.buttons = make_button_column(
            items, game.fonts["normal"], cfg.WINDOW_WIDTH // 2, cfg.MENU_BUTTONS_Y + 40
        )

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_r, pygame.K_RETURN):
                self.manager.change("play")
            elif event.key in (pygame.K_ESCAPE, pygame.K_m):
                self.manager.change("menu")
            return
        for button in self.buttons:
            if button.handle_event(event):
                return

    def draw(self, screen):
        screen.fill(cfg.COLOR_BG)
        center_x = cfg.WINDOW_WIDTH // 2
        title = "ПОБЕДА!" if self.victory else "ПОРАЖЕНИЕ"
        draw_text(screen, self.game.fonts["big"], title, (center_x, cfg.MENU_TITLE_Y),
                  cfg.COLOR_ACCENT)
        draw_text(screen, self.game.fonts["normal"], f"Ваш счёт: {self.score}",
                  (center_x, cfg.MENU_SUBTITLE_Y))
        record_text = "НОВЫЙ РЕКОРД!" if self.is_record else f"Рекорд: {self.game.high_score}"
        draw_text(screen, self.game.fonts["small"], record_text,
                  (center_x, cfg.MENU_SUBTITLE_Y + 40), cfg.COLOR_ACCENT)
        draw_text(screen, self.game.fonts["small"], self.details,
                  (center_x, cfg.MENU_SUBTITLE_Y + 76))
        for button in self.buttons:
            button.draw(screen)
