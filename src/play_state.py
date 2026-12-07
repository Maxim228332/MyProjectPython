"""Основной игровой процесс: ввод игрока, камера, отрисовка мира."""
import pygame

import settings as cfg
from camera import Camera
from hud import draw_hud, inventory_slot_rects
from map_view import MapView
from shop import Shop
from states import State
from world import World

RIGHT_MOUSE_BUTTON = 3
ABILITY_KEYS = {pygame.K_q: "q", pygame.K_w: "w", pygame.K_e: "e", pygame.K_r: "r",
                pygame.K_d: "d", pygame.K_f: "f"}
NUMBER_KEYS = (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_5, pygame.K_6,
               pygame.K_7, pygame.K_8, pygame.K_9, pygame.K_0)


class PlayState(State):
    """Связывает ввод игрока с миром и рисует всё на экране."""

    def __init__(self, game, manager):
        super().__init__(game, manager)
        self.world = World(game.audio, game.fonts, game.settings["difficulty"], game.selected_hero,
                           avoid_bot=game.last_bot_hero)
        game.last_bot_hero = self.world.bot.hero_def.key
        self.camera = Camera()
        self.map_view = MapView()
        self.shop = Shop()
        self.camera.follow(self.world.hero.pos)
        self.click_pos = None
        self.click_timer = 0.0

    # ------------------------------------------------------------ события
    def handle_event(self, event):
        hero = self.world.hero
        item = self.shop.handle_click(event)
        if item is not None:
            self._buy(item)
            return
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_b:
                self.shop.toggle()
            elif event.key == pygame.K_ESCAPE and self.shop.is_open:
                self.shop.toggle()
            elif event.key in (pygame.K_ESCAPE, pygame.K_p):
                self.manager.push("pause")
            elif event.key == pygame.K_TAB and self.shop.is_open:
                self.shop.next_tab()
            elif event.key == pygame.K_u:
                if hero.buyback():
                    self.game.audio.play("levelup")
            elif event.key in NUMBER_KEYS:
                number = NUMBER_KEYS.index(event.key)
                if self.shop.is_open and event.mod & pygame.KMOD_SHIFT:
                    if hero.sell(number):
                        self.game.audio.play("pickup")
                elif self.shop.is_open:
                    item = self.shop.item_by_number(number)
                    if item is not None:
                        self._buy(item)
                elif number < cfg.HERO_ITEM_SLOTS:
                    point = self.camera.to_world(pygame.mouse.get_pos())
                    hero.use_item(number, point, self.world)
            elif event.key in ABILITY_KEYS:
                point = self.camera.to_world(pygame.mouse.get_pos())
                hero.cast(ABILITY_KEYS[event.key], point, self.world)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == RIGHT_MOUSE_BUTTON:
            slots = inventory_slot_rects()
            for index, slot in enumerate(slots):
                if slot.collidepoint(event.pos):  # клик по инвентарю - не приказ герою
                    if self.shop.is_open and hero.sell(index):
                        self.game.audio.play("pickup")
                    return
            if hero.dead:
                return
            point = self.camera.to_world(event.pos)
            enemy = self.world.unit_at(point, hero.team)
            if enemy is not None:
                hero.order_attack(enemy)
            else:
                hero.order_move(point)
                self.click_pos = point
                self.click_timer = cfg.CLICK_MARKER_TIME

    def _buy(self, item):
        if self.world.hero.buy(item):
            self.game.audio.play("pickup")

    # ------------------------------------------------------------ обновление
    def update(self, dt):
        self.click_timer = max(0.0, self.click_timer - dt)
        self.map_view.update(dt)
        self.world.update(dt)
        if self.world.shake > 0:
            self.camera.shake(self.world.shake)
            self.world.shake = 0.0
        self.camera.follow(self.world.hero.pos, dt)
        if self.world.winner is not None:
            self._finish_game()

    def _finish_game(self):
        victory = self.world.winner == self.world.hero.team
        score = self.world.final_score()
        is_record = self.game.register_score(score)
        self.game.last_bot_hero = self.world.bot.hero_def.key
        self.game.audio.play("levelup" if victory else "game_over")
        hero = self.world.hero
        minutes, seconds = divmod(int(self.world.elapsed), 60)
        details = (f"Убийств: {hero.kills}   Смертей: {hero.deaths}   Уровень: {hero.level}"
                   f"   Время: {minutes:02d}:{seconds:02d}")
        self.manager.change("game_over", score=score, is_record=is_record,
                            victory=victory, details=details)

    # ------------------------------------------------------------ отрисовка
    def draw(self, screen):
        self.map_view.draw_ground(screen, self.camera)
        self._draw_click_marker(screen)
        for zone in self.world.zones:
            zone.draw(screen, self.camera)
        for rune in self.world.runes:
            rune.draw(screen, self.camera)
        self._draw_objects(screen)
        for projectile in self.world.projectiles:
            projectile.draw(screen, self.camera)
        for effect in self.world.effects:
            effect.draw(screen, self.camera)
        self._draw_flash(screen)
        draw_hud(screen, self.game.fonts, self)
        self.shop.draw(screen, self.game.fonts, self.world.hero)

    def _draw_objects(self, screen):
        """Юниты и деревья рисуются вперемешку: кто ниже на экране, тот ближе к зрителю."""
        drawables = [(unit.pos.y, 0, unit) for unit in self.world.units]
        drawables += [(depth, 1, (image, x, y))
                      for depth, image, x, y in self.map_view.visible_props(self.camera)]
        drawables.sort(key=lambda item: (item[0], item[1]))
        for _, kind, obj in drawables:
            if kind == 0:
                obj.draw(screen, self.camera)
            else:
                image, x, y = obj
                sx, sy = self.camera.to_screen((x, y))
                screen.blit(image, (sx - image.get_width() // 2, sy - image.get_height()))

    def _draw_flash(self, screen):
        if self.world.flash > 0:
            alpha = int(cfg.FLASH_ALPHA * self.world.flash / cfg.FLASH_TIME)
            overlay = pygame.Surface((cfg.WINDOW_WIDTH, cfg.WINDOW_HEIGHT), pygame.SRCALPHA)
            overlay.fill((255, 255, 255, alpha))
            screen.blit(overlay, (0, 0))

    def _draw_click_marker(self, screen):
        if self.click_timer > 0 and self.click_pos is not None:
            ratio = self.click_timer / cfg.CLICK_MARKER_TIME
            radius = int(cfg.CLICK_MARKER_RADIUS * ratio) + 2
            pygame.draw.circle(screen, cfg.COLOR_CLICK, self.camera.to_screen(self.click_pos),
                               radius, cfg.CLICK_MARKER_WIDTH)
