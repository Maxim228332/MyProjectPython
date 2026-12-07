"""Простой искусственный интеллект вражеского героя."""
import pygame

import settings as cfg


class BotBrain:
    """Каждые BOT_THINK_INTERVAL секунд решает: отступать, драться или идти за крипами."""

    def __init__(self):
        self.timer = 0.0
        self.retreating = False

    def think(self, hero, world, dt):
        self.timer -= dt
        if self.timer > 0:
            return
        self.timer = cfg.BOT_THINK_INTERVAL
        self._update_retreat_flag(hero)
        if self.retreating:
            self._retreat(hero, world)
            return
        self._use_items(hero, world)
        target = self._choose_target(hero, world)
        if target is not None:
            hero.order_attack(target)
            self._cast_spells(hero, target, world)
        else:
            hero.order_move(self._front_line(hero, world))

    def _update_retreat_flag(self, hero):
        ratio = hero.hp / hero.max_hp
        if ratio < cfg.BOT_RETREAT_HP_RATIO:
            self.retreating = True
        elif ratio >= cfg.BOT_RETURN_HP_RATIO:
            self.retreating = False

    @staticmethod
    def _home(hero):
        return pygame.Vector2(cfg.ANCIENT_POS[hero.team])

    def _retreat(self, hero, world):
        home = self._home(hero)
        hero.order_move(home)
        for key, ability in hero.abilities.items():
            if ability.defn.behavior == "blink":
                hero.cast(key, home, world)
        for index, item in enumerate(hero.items):
            if item.active == "blink":
                hero.use_item(index, home, world)

    def _choose_target(self, hero, world):
        """Цель: герой важнее крипов; под вражеские башни бот идёт только с поддержкой."""
        enemies = [
            enemy for enemy in world.enemies_of(hero.team)
            if enemy.team != cfg.TEAM_NEUTRAL and not enemy.has_status("invisible")
            and hero.edge_distance(enemy) <= cfg.BOT_AGGRO_RANGE
            and not enemy.invulnerable
            and (self._is_safe(hero, enemy, world))
        ]
        if not enemies:
            return None
        heroes = [enemy for enemy in enemies if enemy.is_hero]
        return min(heroes or enemies, key=hero.edge_distance)

    @staticmethod
    def _is_safe(hero, enemy, world):
        """Безопасно ли атаковать enemy: нет вражеской башни рядом или есть свои крипы."""
        danger = any(
            tower.pos.distance_to(enemy.pos) <= tower.attack_range + cfg.BOT_TOWER_MARGIN
            for tower in world.enemies_of(hero.team)
            if tower.is_structure and tower.damage > 0
        )
        if not danger:
            return True
        support = sum(
            1 for unit in world.units
            if unit.team == hero.team and not unit.is_hero and not unit.is_structure
            and unit.pos.distance_to(hero.pos) <= cfg.BOT_SUPPORT_RADIUS
        )
        return support >= cfg.BOT_SAFE_CREEPS

    @staticmethod
    def _enemy_units(hero, world):
        return [unit for unit in world.enemies_of(hero.team) if unit.team != cfg.TEAM_NEUTRAL]

    def _cast_spells(self, hero, target, world):
        """Подбирает способность под ситуацию по её поведению. За один раз - не больше одной."""
        enemies = self._enemy_units(hero, world)
        for key, ability in hero.abilities.items():
            defn = ability.defn
            if (not ability.ready or hero.mana < defn.mana or hero.level < ability.unlock_level
                    or defn.behavior in ("none", "orb", "invoke", "blink")):
                continue
            point = self._spell_point(hero, defn, target, enemies)
            if point is not None and hero.cast(key, point, world):
                return

    @staticmethod
    def _spell_point(hero, defn, target, enemies):
        """Куда применить способность, или None, если сейчас она не нужна."""
        behavior, p = defn.behavior, defn.params
        reach = p.get("range", 600)
        close = [e for e in enemies if hero.edge_distance(e) <= p.get("radius", 200)]
        in_reach = hero.edge_distance(target) <= reach
        if behavior in ("skillshot", "target_status", "chain", "delayed_strike", "zone",
                        "meteor", "locked_strike", "summon", "omnislash"):
            return target.pos if target.is_hero and in_reach else None
        if behavior == "nova":
            if p.get("at_point"):
                return target.pos if in_reach else None
            return hero.pos if close and (target.is_hero or len(close) >= 2) else None
        if behavior == "self_buff":
            return hero.pos if target.is_hero and hero.edge_distance(target) <= 500 else None
        if behavior == "channel_field":
            return hero.pos if len(close) >= 2 and hero.hp > hero.max_hp * 0.5 else None
        if behavior == "global_strike":
            weak = [e for e in enemies if e.is_hero and e.hp < e.max_hp * 0.6]
            return hero.pos if weak else None
        return None

    @staticmethod
    def _use_items(hero, world):
        """Предметы: BKB в бою, мазь при ранении, блинк при отступлении."""
        near_hero = any(e.is_hero and hero.edge_distance(e) <= cfg.BOT_AGGRO_RANGE
                        for e in world.enemies_of(hero.team))
        for index, item in enumerate(hero.items):
            if item.active == "bkb" and near_hero and hero.hp < hero.max_hp * 0.55:
                hero.use_item(index, hero.pos, world)
            elif item.active == "salve" and not near_hero and hero.hp < hero.max_hp * 0.6:
                hero.use_item(index, hero.pos, world)
            elif item.active == "rage" and near_hero:
                hero.use_item(index, hero.pos, world)

    @staticmethod
    def _front_line(hero, world):
        """Точка позади своих передовых крипов (или у башни, если крипов нет)."""
        direction = cfg.TEAM_DIRECTION[hero.team]
        allies = [unit for unit in world.units
                  if unit.team == hero.team and not unit.is_hero and not unit.is_structure]
        if allies:
            front = max(allies, key=lambda unit: unit.pos.x * direction)
            x = front.pos.x - direction * cfg.BOT_FOLLOW_DISTANCE
        else:
            x = cfg.TOWER_XS[hero.team][0] + direction * cfg.BOT_FOLLOW_DISTANCE
        return pygame.Vector2(x, cfg.LANE_Y)
