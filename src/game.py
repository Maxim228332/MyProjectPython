"""Главный класс игры: окно, шрифты, игровой цикл и менеджер состояний."""
import pygame

import settings as cfg
import storage
from audio import Audio
from heroes import HERO_ORDER
from play_state import PlayState
from states import (ControlsState, GameOverState, HeroSelectState, MenuState, PauseState,
                    SettingsState, StateManager)


class Game:
    """Версия 8: герои (в т. ч. Инвокер), улучшение предметов, полный экран."""

    def __init__(self):
        pygame.init()
        self.settings = storage.load_settings()
        self.screen = None
        self._apply_display()
        pygame.display.set_caption(cfg.TITLE)
        self.clock = pygame.time.Clock()
        self.fonts = {
            "tiny": pygame.font.Font(None, cfg.FONT_SIZE_TINY),
            "small": pygame.font.Font(None, cfg.FONT_SIZE_HUD),
            "normal": pygame.font.Font(None, cfg.FONT_SIZE_NORMAL),
            "big": pygame.font.Font(None, cfg.FONT_SIZE_BIG),
        }
        self.running = True
        self.selected_hero = HERO_ORDER[0]
        self.last_bot_hero = None
        self.audio = Audio(self.settings["music"], self.settings["sfx"])
        self.audio.start_music()
        self.high_score = storage.load_high_score()
        self.manager = StateManager(self)
        for name, state_class in (
            ("menu", MenuState),
            ("controls", ControlsState),
            ("hero_select", HeroSelectState),
            ("settings", SettingsState),
            ("play", PlayState),
            ("pause", PauseState),
            ("game_over", GameOverState),
        ):
            self.manager.register(name, state_class)
        self.manager.change("menu")

    def _apply_display(self):
        """Создаёт окно: масштабируемое (SCALED) и, если включено, полноэкранное."""
        flags = pygame.SCALED
        if self.settings["fullscreen"]:
            flags |= pygame.FULLSCREEN
        self.screen = pygame.display.set_mode((cfg.WINDOW_WIDTH, cfg.WINDOW_HEIGHT), flags)

    def toggle_fullscreen(self):
        self.settings["fullscreen"] = not self.settings["fullscreen"]
        self._apply_display()
        storage.save_settings(self.settings)

    def cycle_setting(self, key):
        """Переключает настройку на следующее значение, применяет и сохраняет её."""
        if key == "fullscreen":
            self.toggle_fullscreen()
            return
        if key == "difficulty":
            order = cfg.DIFFICULTY_ORDER
            index = order.index(self.settings[key])
            self.settings[key] = order[(index + 1) % len(order)]
        else:
            bigger = [step for step in cfg.VOLUME_STEPS if step > self.settings[key] + 1e-9]
            self.settings[key] = bigger[0] if bigger else cfg.VOLUME_STEPS[0]
        self.audio.set_volumes(self.settings["music"], self.settings["sfx"])
        storage.save_settings(self.settings)

    def register_score(self, score):
        """Сохраняет рекорд, если он побит. Возвращает True при новом рекорде."""
        if score > self.high_score:
            self.high_score = score
            storage.save_high_score(score)
            return True
        return False

    @staticmethod
    def _is_fullscreen_hotkey(event):
        """F11 или Alt+Enter."""
        if event.type != pygame.KEYDOWN:
            return False
        alt_enter = event.key == pygame.K_RETURN and event.mod & pygame.KMOD_ALT
        return event.key == pygame.K_F11 or bool(alt_enter)

    def run(self):
        """Главный игровой цикл."""
        while self.running:
            dt = min(self.clock.tick(cfg.FPS) / 1000, cfg.MAX_DT)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                elif self._is_fullscreen_hotkey(event):
                    self.toggle_fullscreen()
                else:
                    self.manager.handle_event(event)
            self.manager.update(dt)
            self.manager.draw(self.screen)
            pygame.display.flip()
        pygame.quit()
