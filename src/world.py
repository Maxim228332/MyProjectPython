"""Игровой мир: юниты, герои, снаряды, руны, волны крипов, награды, победа."""
import math
import random

import pygame

import settings as cfg
from ai import BotBrain
from effects import FloatingText, Particle, RingEffect
from enemy import Ancient, Creep, NeutralCreep, Roshan, Tower
from heroes import HERO_DEFS, HERO_ORDER
from items import ITEMS_BY_KEY
from pickups import KIND_GOLD, KIND_HEAL, Rune
from player import Hero


class World:
    """Содержит всё, что происходит на поле боя. Не знает про ввод и HUD."""

    def __init__(self, audio, fonts, difficulty="normal", hero_key="invoker", avoid_bot=None):
        self.audio = audio
        self.fonts = fonts
        self.units = pygame.sprite.Group()
        self.projectiles = pygame.sprite.Group()
        self.effects = pygame.sprite.Group()
        self.zones = pygame.sprite.Group()
        self.scheduled = []  # [секунд до вызова, функция]
        self.flash = 0.0  # белая вспышка на весь экран (ультимейт Зевса)
        self.runes = pygame.sprite.Group()
        self.elapsed = 0.0
        self.wave_timer = cfg.WAVE_FIRST_DELAY
        self.rune_timer = cfg.RUNE_FIRST_DELAY
        self.score = 0
        self.winner = None
        self.wave_number = 0
        self.shake = 0.0  # запрос тряски камеры; его забирает PlayState
        self.roshan = None
        self.roshan_timer = cfg.ROSHAN_FIRST_SPAWN
        self.ancients = {}
        bot_key = self._pick_bot_hero(hero_key, avoid_bot)
        self.notice = [f"Враг играет за: {HERO_DEFS[bot_key].name}", cfg.NOTICE_TIME]
        self._bot_was_dead = False
        self.hero = Hero(cfg.HERO_SPAWN_POS[cfg.TEAM_RADIANT], cfg.TEAM_RADIANT,
                         HERO_DEFS[hero_key])
        self.bot = Hero(cfg.HERO_SPAWN_POS[cfg.TEAM_DIRE], cfg.TEAM_DIRE, HERO_DEFS[bot_key],
                        brain=BotBrain())
        self.camps = [{"pos": pygame.Vector2(pos), "units": [], "timer": cfg.CAMP_FIRST_DELAY,
                       "waiting": True} for pos in cfg.CAMP_POSITIONS]
        profile = cfg.DIFFICULTIES[difficulty]
        self.bot.power = profile["bot_power"]
        self.bot.gold_multiplier = profile["bot_gold"]
        self.bot.recalc_stats()
        self.heroes = (self.hero, self.bot)
        self.bot_purchases = 0
        self.units.add(*self.heroes)
        self._build_structures()

    def _build_structures(self):
        for team in (cfg.TEAM_RADIANT, cfg.TEAM_DIRE):
            ancient = Ancient(cfg.ANCIENT_POS[team], team)
            self.ancients[team] = ancient
            self.units.add(ancient)
            for x in cfg.TOWER_XS[team]:
                self.units.add(Tower((x, cfg.LANE_Y), team))

    def play_sound(self, name, pos=None):
        """Проигрывает звук; звуки с позицией слышны только рядом с героем игрока."""
        if pos is None or self.hero.pos.distance_to(pos) <= cfg.HEARING_RANGE:
            self.audio.play(name)

    @staticmethod
    def _pick_bot_hero(player_key, *avoid):
        """Случайный герой для бота: не герой игрока, не Инвокер (ИИ не умеет собирать сферы)."""
        banned = {player_key, "invoker", *avoid}
        return random.choice([key for key in HERO_ORDER if key not in banned])

    def _swap_bot_hero(self):
        """После возрождения враг берёт другого героя."""
        key = self._pick_bot_hero(self.hero.hero_def.key, self.bot.hero_def.key)
        self.bot.switch_hero(HERO_DEFS[key])
        self.notice = [f"Враг сменил героя на: {HERO_DEFS[key].name}", cfg.NOTICE_TIME]
        self.effects.add(RingEffect(self.bot.pos, self.bot.radius * 4, cfg.TEAM_COLOR[self.bot.team]))
        self.burst(self.bot.pos, cfg.TEAM_COLOR[self.bot.team], cfg.PARTICLE_COUNT)

    def schedule(self, delay, callback):
        """Вызвать callback() через delay секунд (отложенные удары, серии прыжков)."""
        self.scheduled.append([delay, callback])

    def trail_particle(self, pos, color):
        """След от летящего снаряда или метеора."""
        spread = cfg.TRAIL_SPEED
        velocity = (random.uniform(-spread, spread), random.uniform(-spread, spread))
        self.effects.add(Particle(pos, velocity, color))

    def request_shake(self, amount):
        self.shake = max(self.shake, amount)

    def burst(self, pos, color, count=cfg.PARTICLE_COUNT):
        """Взрыв частиц в точке pos."""
        for _ in range(count):
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(0.3, 1.0) * cfg.PARTICLE_SPEED
            velocity = (math.cos(angle) * speed, math.sin(angle) * speed)
            self.effects.add(Particle(pos, velocity, color))

    # ------------------------------------------------------------ запросы
    def enemies_of(self, team):
        """Все живые юниты, враждебные команде team."""
        return [unit for unit in self.units if unit.team != team and unit.is_alive]

    def nearest_enemy(self, unit, max_distance, prefer_creeps=False):
        """Ближайший враг в радиусе max_distance (по краям). None, если никого нет.

        Нейтралов (Рошана) никто не атакует сам - только по прямому приказу игрока.
        """
        candidates = [
            enemy for enemy in self.enemies_of(unit.team)
            if enemy.team != cfg.TEAM_NEUTRAL and not enemy.has_status("invisible")
            and unit.edge_distance(enemy) <= max_distance
        ]
        if prefer_creeps:
            creeps = [enemy for enemy in candidates if not enemy.is_hero]
            candidates = creeps or candidates
        if not candidates:
            return None
        return min(candidates, key=unit.edge_distance)

    def unit_at(self, point, team):
        """Враг команды team, по которому кликнули в точке мира point."""
        for unit in self.enemies_of(team):
            center = unit.pos + pygame.Vector2(unit.sprite_offset)
            if center.distance_to(point) <= unit.click_radius:
                return unit
        return None

    def towers_alive(self, team):
        return sum(1 for unit in self.units
                   if unit.team == team and isinstance(unit, Tower) and unit.is_alive)

    # ------------------------------------------------------------ обновление
    def update(self, dt):
        self.elapsed += dt
        self.flash = max(0.0, self.flash - dt)
        self._run_scheduled(dt)
        self._update_waves(dt)
        self._update_gold(dt)
        self._update_roshan(dt)
        self._bot_shopping()
        self._update_camps(dt)
        self.units.update(dt, self)
        if self._bot_was_dead and not self.bot.dead:
            self._swap_bot_hero()
        self.zones.update(dt, self)
        self._separate_creeps()
        self.projectiles.update(dt, self)
        self.effects.update(dt)
        self._update_runes(dt)
        self._update_ancient_shields()
        self._show_damage_numbers()
        self._remove_dead_units()
        self._bot_was_dead = self.bot.dead
        self.notice[1] = max(0.0, self.notice[1] - dt)

    def _run_scheduled(self, dt):
        due = []
        for entry in self.scheduled:
            entry[0] -= dt
            if entry[0] <= 0:
                due.append(entry)
        for entry in due:
            self.scheduled.remove(entry)
            entry[1]()

    def _update_camps(self, dt):
        """Нейтральные лагеря: когда крипов перебили, через время появляются новые."""
        for camp in self.camps:
            camp["units"] = [unit for unit in camp["units"] if unit.is_alive]
            if camp["units"]:
                continue
            if not camp["waiting"]:
                camp["waiting"] = True
                camp["timer"] = cfg.CAMP_RESPAWN
            camp["timer"] -= dt
            if camp["timer"] <= 0:
                camp["waiting"] = False
                for index in range(cfg.CAMP_SIZE):
                    angle = 2 * math.pi * index / cfg.CAMP_SIZE
                    offset = pygame.Vector2(math.cos(angle), math.sin(angle)) * cfg.CAMP_SPREAD
                    creep = NeutralCreep(camp["pos"] + offset)
                    camp["units"].append(creep)
                    self.units.add(creep)

    def _update_waves(self, dt):
        self.wave_timer -= dt
        if self.wave_timer > 0:
            return
        self.wave_timer = cfg.WAVE_INTERVAL
        for team in (cfg.TEAM_RADIANT, cfg.TEAM_DIRE):
            self._spawn_wave(team)
        self.wave_number += 1

    def _spawn_wave(self, team):
        ancient_x = cfg.ANCIENT_POS[team][0]
        direction = cfg.TEAM_DIRECTION[team]
        extra = min(cfg.WAVE_GROWTH_MAX, self.wave_number // cfg.WAVE_GROWTH_EVERY)
        scale = 1 + cfg.CREEP_SCALE_PER_WAVE * self.wave_number
        kinds = [False] * (cfg.WAVE_MELEE_COUNT + extra) + [True] * cfg.WAVE_RANGED_COUNT
        for index, ranged in enumerate(kinds):
            x = ancient_x + direction * (cfg.CREEP_SPAWN_DISTANCE + index * cfg.CREEP_SPAWN_SPACING)
            y = cfg.LANE_Y + random.uniform(-cfg.CREEP_LANE_SPREAD, cfg.CREEP_LANE_SPREAD)
            self.units.add(Creep((x, y), team, ranged=ranged, scale=scale))

    def _update_gold(self, dt):
        for hero in self.heroes:
            if not hero.dead:
                hero.earn(cfg.GOLD_PER_SECOND * dt)

    def _update_roshan(self, dt):
        if self.roshan is not None:
            return
        self.roshan_timer -= dt
        if self.roshan_timer <= 0:
            self.roshan = Roshan(cfg.ROSHAN_POS)
            self.units.add(self.roshan)

    def _bot_shopping(self):
        order = cfg.BOT_BUY_ORDER
        item = ITEMS_BY_KEY[order[self.bot_purchases % len(order)]]
        if self.bot.buy(item):
            self.bot_purchases += 1

    def _separate_creeps(self):
        """Крипы не должны сливаться друг с другом: расталкиваем пересекающихся."""
        creeps = [unit for unit in self.units if isinstance(unit, Creep)]
        for i, first in enumerate(creeps):
            for second in creeps[i + 1:]:
                offset = first.pos - second.pos
                distance = offset.length()
                min_distance = first.radius + second.radius
                if 0 < distance < min_distance:
                    push = offset / distance * (min_distance - distance) / 2
                    first.pos += push
                    second.pos -= push

    def _update_runes(self, dt):
        self.rune_timer -= dt
        if self.rune_timer <= 0:
            self.rune_timer = cfg.RUNE_INTERVAL
            if len(self.runes) < cfg.RUNE_MAX_ON_MAP:
                kind = random.choice((KIND_HEAL, KIND_GOLD))
                self.runes.add(Rune(random.choice(cfg.RUNE_SPOTS), kind))
        for rune in self.runes:
            for hero in self.heroes:
                if hero.dead or hero.pos.distance_to(rune.pos) > hero.radius + rune.radius:
                    continue
                pos = (rune.pos.x, rune.pos.y - rune.radius)
                text = rune.apply(hero)
                self.effects.add(FloatingText(pos, text, cfg.COLOR_ACCENT, self.fonts["small"]))
                if hero is self.hero:
                    self.audio.play("pickup")
                break

    def _update_ancient_shields(self):
        for team, ancient in self.ancients.items():
            ancient.invulnerable = self.towers_alive(team) > 0

    def _show_damage_numbers(self):
        font = self.fonts["small"]
        kind_colors = {"physical": cfg.COLOR_DAMAGE_TEXT, "magic": cfg.COLOR_DAMAGE_MAGIC,
                       "pure": cfg.COLOR_DAMAGE_PURE}
        for unit in self.units:
            shown = unit is self.hero or unit.last_attacker is self.hero
            if shown:
                for amount, kind in unit.damage_log:
                    color = cfg.COLOR_HERO_DAMAGE_TEXT if unit is self.hero else kind_colors[kind]
                    pos = (unit.pos.x, unit.pos.y - unit.radius - cfg.FLOAT_TEXT_OFFSET)
                    self.effects.add(FloatingText(pos, str(int(amount)), color, font))
            unit.damage_log.clear()

    # ------------------------------------------------------------ смерть и награды
    def _remove_dead_units(self):
        for unit in self.units:
            if unit.is_alive:
                continue
            if unit.is_hero:
                if unit.has_aegis:
                    unit.use_aegis()
                    self.effects.add(RingEffect(unit.pos, unit.radius * 4, cfg.COLOR_ACCENT))
                    self.play_sound("levelup", unit.pos)
                elif not unit.dead:
                    self._hero_died(unit)
            else:
                self._unit_died(unit)

    def _hero_died(self, hero):
        hero.die()
        self.effects.add(RingEffect(hero.pos, hero.radius * 3, cfg.TEAM_COLOR[hero.team]))
        self.burst(hero.pos, cfg.TEAM_COLOR[hero.team], cfg.PARTICLE_COUNT * 2)
        if hero is self.hero:
            self.request_shake(cfg.SHAKE_HERO)
        self.play_sound("game_over", hero.pos)
        killer = hero.last_attacker
        if killer is None or not killer.is_hero or killer.team == hero.team:
            return
        if hero.since_hit > cfg.KILL_CREDIT_WINDOW:
            return
        killer.kills += 1
        killer.add_souls(3)
        killer.earn(cfg.HERO_KILL_GOLD + cfg.HERO_KILL_GOLD_PER_LEVEL * hero.level)
        killer.gain_xp(cfg.HERO_KILL_XP + cfg.HERO_KILL_XP_PER_LEVEL * hero.level)
        if killer is self.hero:
            self.score += cfg.HERO_KILL_SCORE

    def _unit_died(self, unit):
        self._give_rewards(unit)
        self.effects.add(RingEffect(unit.pos, unit.radius * 2.5, cfg.TEAM_COLOR[unit.team]))
        particles = cfg.PARTICLE_COUNT * (3 if unit.is_structure else 1)
        self.burst(unit.pos, cfg.TEAM_COLOR[unit.team], particles)
        if unit.is_structure:
            self.play_sound("destroy", unit.pos)
            self.request_shake(cfg.SHAKE_ANCIENT if isinstance(unit, Ancient) else cfg.SHAKE_TOWER)
        if isinstance(unit, Ancient):
            self.winner = cfg.ENEMY_TEAM[unit.team]
        if isinstance(unit, Roshan):
            self._roshan_died(unit)
        unit.kill()

    def _roshan_died(self, roshan):
        self.roshan = None
        self.roshan_timer = cfg.ROSHAN_RESPAWN
        killer = roshan.last_attacker
        if killer is not None and killer.is_hero:
            killer.has_aegis = True
            pos = (killer.pos.x, killer.pos.y - killer.radius * 2)
            self.effects.add(FloatingText(pos, "ЭГИДА!", cfg.COLOR_ACCENT, self.fonts["normal"]))

    def _give_rewards(self, dead_unit):
        """Опыт получают герои врага рядом; золото - тот, кто добил (за башню - все)."""
        for hero in self.heroes:
            if hero.team == dead_unit.team or hero.dead:
                continue
            last_hit = dead_unit.last_attacker is hero
            near = hero.pos.distance_to(dead_unit.pos) <= cfg.XP_SHARE_RANGE
            if not (last_hit or near):
                continue
            if last_hit or dead_unit.is_structure:
                hero.earn(dead_unit.gold_reward)
            if last_hit:
                hero.add_souls(1)
            leveled = hero.gain_xp(dead_unit.xp_reward)
            if hero is self.hero:
                self.score += dead_unit.score_reward
                if leveled:
                    self._announce_level_up(hero)

    def _announce_level_up(self, hero):
        self.audio.play("levelup")
        pos = (hero.pos.x, hero.pos.y - hero.radius * 2)
        text = f"УРОВЕНЬ {hero.level}!"
        self.effects.add(FloatingText(pos, text, cfg.COLOR_ACCENT, self.fonts["normal"]))

    def final_score(self):
        """Итоговые очки: при победе добавляются бонусы за победу и скорость."""
        if self.winner != self.hero.team:
            return self.score
        time_bonus = max(0, int(cfg.VICTORY_TIME_LIMIT - self.elapsed))
        return self.score + cfg.VICTORY_SCORE + time_bonus
