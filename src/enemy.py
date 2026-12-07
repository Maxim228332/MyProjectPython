"""Крипы, башни, трон, нейтралы (лагеря и Рошан) и призванные существа."""
import random

import pygame

import settings as cfg
from sprites import (ancient_sprite, creep_sprite, neutral_sprite, roshan_sprite, spirit_sprite,
                     tower_sprite, ward_sprite)
from unit import Unit


class Creep(Unit):
    """Крип идёт по линии к вражескому трону и сражается с тем, кто рядом."""

    def __init__(self, pos, team, ranged=False, scale=1.0):
        radius = cfg.RANGED_RADIUS if ranged else cfg.MELEE_RADIUS
        super().__init__(
            pos, team, creep_sprite(team, ranged), radius,
            max_hp=(cfg.RANGED_HP if ranged else cfg.MELEE_HP) * scale,
            damage=(cfg.RANGED_DAMAGE if ranged else cfg.MELEE_DAMAGE) * scale,
            attack_range=cfg.RANGED_RANGE if ranged else cfg.MELEE_RANGE,
            attack_interval=cfg.RANGED_INTERVAL if ranged else cfg.MELEE_INTERVAL,
            armor=cfg.CREEP_ARMOR,
            speed=cfg.RANGED_SPEED if ranged else cfg.MELEE_SPEED,
            ranged=ranged,
        )
        self.sprite_offset = (0, -6)
        self.bar_offset = 32
        self.click_radius = 22
        self.xp_reward = cfg.CREEP_XP
        self.gold_reward = cfg.CREEP_GOLD
        self.score_reward = cfg.CREEP_SCORE
        enemy_ancient_x = cfg.ANCIENT_POS[cfg.ENEMY_TEAM[team]][0]
        lane_offset = random.uniform(-cfg.CREEP_LANE_SPREAD, cfg.CREEP_LANE_SPREAD)
        self.goal = pygame.Vector2(enemy_ancient_x, cfg.LANE_Y + lane_offset)

    def update(self, dt, world):
        if self.tick(dt):
            target = self.forced_target() or world.nearest_enemy(self, cfg.CREEP_AGGRO_RANGE)
            if target is None:
                self.move_towards(self.goal, dt)
            elif self.can_attack(target):
                if self.attack_cooldown <= 0 and self.can_hit:
                    self.attack(target, world)
            else:
                self.move_towards(target.pos, dt)
        self.rect.center = self.pos


class Tower(Unit):
    """Башня: неподвижна, стреляет по ближайшему врагу (крипов бьёт в первую очередь)."""

    is_structure = True

    def __init__(self, pos, team):
        super().__init__(
            pos, team, tower_sprite(team), cfg.TOWER_RADIUS,
            max_hp=cfg.TOWER_HP, damage=cfg.TOWER_DAMAGE, attack_range=cfg.TOWER_RANGE,
            attack_interval=cfg.TOWER_INTERVAL, armor=cfg.TOWER_ARMOR, ranged=True,
        )
        self.sprite_offset = (0, -64)
        self.bar_offset = 152
        self.click_radius = 60
        self.xp_reward = cfg.TOWER_XP
        self.gold_reward = cfg.TOWER_GOLD
        self.score_reward = cfg.TOWER_SCORE

    def update(self, dt, world):
        self.tick(dt)
        if self.attack_cooldown > 0:
            return
        target = world.nearest_enemy(self, self.attack_range, prefer_creeps=True)
        if target is not None:
            self.attack(target, world)


class Ancient(Unit):
    """Трон. Пока стоят башни команды, он неуязвим. Уничтожен - команда проиграла."""

    is_structure = True

    def __init__(self, pos, team):
        super().__init__(
            pos, team, ancient_sprite(team), cfg.ANCIENT_RADIUS,
            max_hp=cfg.ANCIENT_HP, damage=0, attack_range=0, attack_interval=1.0,
            armor=cfg.ANCIENT_ARMOR,
        )
        self.sprite_offset = (0, -80)
        self.bar_offset = 188
        self.click_radius = 90
        self.invulnerable = True
        self.xp_reward = 0
        self.score_reward = cfg.ANCIENT_SCORE


class NeutralUnit(Unit):
    """Нейтрал: стоит у себя дома и дерётся только с тем, кто его ударил."""

    def __init__(self, pos, image, radius, leash, **stats):
        super().__init__(pos, cfg.TEAM_NEUTRAL, image, radius, **stats)
        self.home = pygame.Vector2(pos)
        self.leash = leash

    def update(self, dt, world):
        if self.tick(dt):
            target = self.forced_target() or self.last_attacker
            if target is not None and (
                    not target.is_alive or target.pos.distance_to(self.home) > self.leash):
                self.last_attacker = target = None
            if target is None:
                self.move_towards(self.home, dt)
                self.heal(self.max_hp * cfg.ROSHAN_REGEN * dt)
            elif self.can_attack(target):
                if self.attack_cooldown <= 0 and self.can_hit:
                    self.attack(target, world)
            else:
                self.move_towards(target.pos, dt)
        self.rect.center = self.pos


class NeutralCreep(NeutralUnit):
    """Лесной крип из нейтрального лагеря: золото и опыт для тех, кто фармит лес."""

    def __init__(self, pos):
        super().__init__(
            pos, neutral_sprite(), cfg.NEUTRAL_RADIUS, cfg.NEUTRAL_LEASH,
            max_hp=cfg.NEUTRAL_HP, damage=cfg.NEUTRAL_DAMAGE, attack_range=cfg.NEUTRAL_RANGE,
            attack_interval=cfg.NEUTRAL_INTERVAL, armor=cfg.NEUTRAL_ARMOR,
            speed=cfg.NEUTRAL_SPEED,
        )
        self.sprite_offset = (0, -6)
        self.bar_offset = 32
        self.click_radius = 24
        self.xp_reward = cfg.NEUTRAL_XP
        self.gold_reward = cfg.NEUTRAL_GOLD
        self.score_reward = cfg.NEUTRAL_SCORE


class Roshan(NeutralUnit):
    """Нейтральный босс. Награда за убийство - Эгида (одна мгновенная «жизнь»)."""

    def __init__(self, pos):
        super().__init__(
            pos, roshan_sprite(), cfg.ROSHAN_RADIUS, cfg.ROSHAN_LEASH,
            max_hp=cfg.ROSHAN_HP, damage=cfg.ROSHAN_DAMAGE, attack_range=cfg.ROSHAN_RANGE,
            attack_interval=cfg.ROSHAN_INTERVAL, armor=cfg.ROSHAN_ARMOR, speed=cfg.ROSHAN_SPEED,
        )
        self.sprite_offset = (0, -40)
        self.bar_offset = 98
        self.click_radius = 64
        self.xp_reward = cfg.ROSHAN_XP
        self.gold_reward = cfg.ROSHAN_GOLD
        self.score_reward = cfg.ROSHAN_SCORE


class Summon(Unit):
    """Призванное существо героя (дух, тотем). Живёт ограниченное время."""

    def __init__(self, pos, owner, spec):
        radius = spec["radius"]
        is_ward = spec["speed"] == 0
        image = ward_sprite(spec["color"]) if is_ward else spirit_sprite(spec["color"])
        super().__init__(
            pos, owner.team, image, radius, max_hp=spec["hp"], damage=spec["damage"],
            attack_range=cfg.MELEE_RANGE, attack_interval=cfg.MELEE_INTERVAL, armor=1,
            speed=spec["speed"],
        )
        self.sprite_offset = (0, -16) if is_ward else (0, -6)
        self.bar_offset = 50 if is_ward else 30
        self.click_radius = 28
        self.owner = owner
        self.life = spec["duration"]
        self.heal_ratio = spec.get("heal_ratio", 0.0)
        self.heal_radius = spec.get("heal_radius", 0)

    def update(self, dt, world):
        self.life -= dt
        if self.life <= 0:
            self.hp = 0.0  # исчез по времени (наград за него нет)
            return
        if self.tick(dt):
            if self.heal_ratio:
                self._heal_allies(dt, world)
            elif self.speed > 0:
                self._act(dt, world)
        self.rect.center = self.pos

    def _heal_allies(self, dt, world):
        for unit in world.units:
            if unit.team == self.team and unit.is_alive and not unit.is_structure:
                if self.pos.distance_to(unit.pos) <= self.heal_radius:
                    unit.heal(unit.max_hp * self.heal_ratio * dt)

    def _act(self, dt, world):
        target = world.nearest_enemy(self, cfg.SUMMON_AGGRO)
        if target is not None:
            if self.can_attack(target):
                if self.attack_cooldown <= 0 and self.can_hit:
                    self.attack(target, world)
            else:
                self.move_towards(target.pos, dt)
        elif self.owner.is_alive:
            if self.pos.distance_to(self.owner.pos) > cfg.SUMMON_FOLLOW_DISTANCE:
                self.move_towards(self.owner.pos, dt)

    def draw(self, screen, camera):
        super().draw(screen, camera)
        if self.heal_ratio and camera.is_visible(self.pos):
            pygame.draw.circle(screen, cfg.COLOR_HP, camera.to_screen(self.pos),
                               self.heal_radius, 1)
