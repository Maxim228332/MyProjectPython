"""Поведение способностей (по ключу behavior) и активных предметов.

Каждая функция получает героя, параметры способности, точку (курсор) и мир и
возвращает True, если способность сработала (тогда списываются мана и перезарядка).
"""
import math
import random

import pygame

import settings as cfg
from effects import BeamEffect, PillarEffect, RingEffect, WarningCircle, Zone
from enemy import Summon
from projectile import Projectile

UNLIMITED_RANGE = 9999


# ---------------------------------------------------------------- вспомогательное
def _clamp_point(hero, point, max_range):
    """Ограничивает точку применения дальностью способности."""
    delta = pygame.Vector2(point) - hero.pos
    if max_range < UNLIMITED_RANGE and delta.length() > max_range:
        return hero.pos + delta.normalize() * max_range
    return pygame.Vector2(point)


def _enemies_in_radius(world, team, center, radius):
    return [unit for unit in world.enemies_of(team)
            if unit.pos.distance_to(center) - unit.radius <= radius]


def apply_effects(target, hero, params, scale=1.0):
    """Урон способности и накладываемые статусы."""
    damage = params.get("damage", 0) * hero.spell_power * scale
    if damage:
        target.take_damage(damage, hero, kind=params.get("kind", "magic"))
    for entry in params.get("statuses", ()):
        name, duration, value = entry[:3]
        target.apply_status(name, duration, value, hero)


def _splash(world, pos, color, radius, count=cfg.PARTICLE_COUNT):
    world.effects.add(RingEffect(pos, radius, color))
    world.burst(pos, color, count)


def _push(unit, vector):
    if unit.is_structure:
        return
    unit.pos += vector
    unit.keep_inside_world()


def _nearest_to_point(world, hero, point, reach, heroes_first=False):
    """Враг, ближайший к курсору, в пределах досягаемости героя."""
    candidates = [
        unit for unit in world.enemies_of(hero.team)
        if not unit.is_structure and hero.edge_distance(unit) <= reach
    ]
    if heroes_first and any(unit.is_hero for unit in candidates):
        candidates = [unit for unit in candidates if unit.is_hero]
    if not candidates:
        return None
    return min(candidates, key=lambda unit: unit.pos.distance_to(point))


# ---------------------------------------------------------------- поведения
def skillshot(hero, p, point, world):
    """Снаряд по прямой: урон, статусы, притягивание (pull), отталкивание (knockback)."""
    direction = point - hero.pos
    if direction.length() < 1:
        return False
    push_direction = direction.normalize()

    def on_hit(unit):
        apply_effects(unit, hero, p)
        if p.get("pull"):
            away = unit.pos - hero.pos
            if away.length() > 0:
                gap = hero.radius + unit.radius + 6
                _push(unit, hero.pos + away.normalize() * gap - unit.pos)
        if p.get("knockback"):
            _push(unit, push_direction * p["knockback"])
        world.burst(unit.pos, p["color"] if "color" in p else cfg.COLOR_TEXT, 6)

    world.projectiles.add(Projectile(
        hero.pos, 0, hero.team, owner=hero, direction=direction, speed=p["speed"],
        color=p.get("color", cfg.COLOR_TEXT), radius=p["radius"], max_distance=p["range"],
        on_hit=on_hit, pierce=p.get("pierce", False), style=p.get("style", "orb"),
        tether=hero if p.get("tether") else None, trail=True,
    ))
    world.play_sound(p.get("sound", "shoot"), hero.pos)
    return True


def nova(hero, p, point, world):
    """Взрыв вокруг героя или (at_point) в точке курсора."""
    center = hero.pos
    if p.get("at_point"):
        center = _clamp_point(hero, point, p["range"])
    for unit in _enemies_in_radius(world, hero.team, center, p["radius"]):
        apply_effects(unit, hero, p)
    for entry in p.get("self_statuses", ()):
        hero.apply_status(entry[0], entry[1], entry[2], hero)
    _splash(world, center, p["color"], p["radius"])
    world.play_sound(p.get("sound", "nova"), hero.pos)
    return True


def blink(hero, p, point, world):
    """Рывок к курсору на distance."""
    return _blink(hero, p["distance"], point, world)


def _blink(hero, distance, point, world):
    direction = point - hero.pos
    length = direction.length()
    if length < 1:
        return False
    world.effects.add(RingEffect(hero.pos, hero.radius * 2, cfg.COLOR_TEXT))
    hero.pos += direction / length * min(length, distance)
    hero.keep_inside_world()
    hero.move_target = pygame.Vector2(hero.pos)
    world.effects.add(RingEffect(hero.pos, hero.radius * 2, cfg.COLOR_TEXT))
    world.play_sound("dash", hero.pos)
    return True


def target_status(hero, p, point, world):
    """Способность по одной цели: урон и статусы (оглушение, корни, поджог...)."""
    target = _nearest_to_point(world, hero, point, p["range"], heroes_first=True)
    if target is None:
        return False
    apply_effects(target, hero, p)
    color = p.get("color", cfg.COLOR_TEXT)
    world.effects.add(BeamEffect(hero.pos, target, color, 0.3, 5, jagged=p.get("jagged", False)))
    _splash(world, target.pos, color, target.radius * 2.5)
    world.play_sound(p.get("sound", "nova"), hero.pos)
    return True


def delayed_strike(hero, p, point, world):
    """Предупреждающий круг, а через delay секунд удар по области (с маной-ожогом)."""
    center = _clamp_point(hero, point, p["range"])
    color = p["color"]
    world.effects.add(WarningCircle(center, p["radius"], color, p["delay"]))

    def land():
        if p.get("pillar"):
            world.effects.add(PillarEffect(center, color))
        _splash(world, center, color, p["radius"], cfg.PARTICLE_COUNT * 2)
        world.request_shake(cfg.SHAKE_ULTIMATE)
        for unit in _enemies_in_radius(world, hero.team, center, p["radius"]):
            if p.get("mana_burn") and unit.is_hero:
                burned = min(unit.mana, p["mana_burn"])
                unit.mana -= burned
                unit.take_damage(burned * p.get("burn_ratio", 0.6) * hero.spell_power, hero,
                                 kind="magic")
                for entry in p.get("statuses", ()):
                    unit.apply_status(entry[0], entry[1], entry[2], hero)
            else:
                apply_effects(unit, hero, p)
        world.play_sound(p.get("sound", "nova"), center)

    world.schedule(p["delay"], land)
    return True


def zone(hero, p, point, world):
    """Область на земле на несколько секунд (лёд, шрапнель)."""
    center = _clamp_point(hero, point, p["range"])
    world.zones.add(Zone(center, p["radius"], p["duration"], hero.team, hero, p["color"],
                         dps=p.get("dps", 0) * hero.spell_power, slow=p.get("slow", 0.0)))
    _splash(world, center, p["color"], p["radius"])
    world.play_sound(p.get("sound", "nova"), hero.pos)
    return True


def meteor(hero, p, point, world):
    """Метеор падает в точку, наносит урон и катится вперёд, оставляя огонь."""
    center = _clamp_point(hero, point, p["range"])
    direction = center - hero.pos
    direction = direction.normalize() if direction.length() > 0 else pygame.Vector2(1, 0)
    world.effects.add(WarningCircle(center, p["radius"], p["color"], p["delay"]))

    def land():
        _splash(world, center, p["color"], p["radius"], cfg.PARTICLE_COUNT * 2)
        world.request_shake(cfg.SHAKE_ULTIMATE)
        for unit in _enemies_in_radius(world, hero.team, center, p["radius"]):
            apply_effects(unit, hero, p)
        duration = p["roll_distance"] / p["roll_speed"]
        world.zones.add(Zone(center, p["radius"], duration, hero.team, hero, p["color"],
                             dps=p["dps"] * hero.spell_power,
                             velocity=direction * p["roll_speed"]))
        world.play_sound("destroy", center)

    world.schedule(p["delay"], land)
    return True


def self_buff(hero, p, point, world):
    """Накладывает статусы на героя (и на союзных героев рядом, если задан ally_radius)."""
    receivers = [hero]
    if p.get("ally_radius"):
        receivers += [ally for ally in world.heroes
                      if ally is not hero and ally.team == hero.team and not ally.dead
                      and ally.pos.distance_to(hero.pos) <= p["ally_radius"]]
    for receiver in receivers:
        for entry in p["statuses"]:
            name, duration, value = entry[:3]
            extra = entry[3] if len(entry) > 3 else {}
            receiver.apply_status(name, duration, value, hero, **extra)
        ring_color = p.get("color", cfg.COLOR_TEXT)
        world.effects.add(RingEffect(receiver.pos, receiver.radius * 3, ring_color))
    world.play_sound(p.get("sound", "levelup"), hero.pos)
    return True


def summon(hero, p, point, world):
    """Призывает существ (духов, тотемы) рядом с точкой."""
    center = _clamp_point(hero, point, p["range"])
    for index in range(p["count"]):
        angle = 2 * math.pi * index / p["count"]
        offset = pygame.Vector2(math.cos(angle), math.sin(angle)) * 26
        world.units.add(Summon(center + offset, hero, p["unit"]))
    _splash(world, center, p["unit"]["color"], 60)
    world.play_sound("levelup", hero.pos)
    return True


def chain(hero, p, point, world):
    """Молния перескакивает между ближайшими врагами."""
    target = _nearest_to_point(world, hero, point, p["range"], heroes_first=True)
    if target is None:
        return False
    visited = []
    start = hero
    scale = 1.0
    for _ in range(p["bounces"]):
        apply_effects(target, hero, p, scale)
        world.effects.add(BeamEffect(start, target, p["color"], 0.35, 6, jagged=True))
        world.burst(target.pos, p["color"], 5)
        visited.append(target)
        start = target
        scale *= p.get("falloff", 1.0)
        options = [unit for unit in world.enemies_of(hero.team)
                   if unit not in visited and not unit.is_structure
                   and unit.pos.distance_to(target.pos) <= p["bounce_range"]]
        if not options:
            break
        target = min(options, key=lambda unit: unit.pos.distance_to(target.pos))
    world.play_sound(p.get("sound", "zap"), hero.pos)
    return True


def channel_field(hero, p, point, world):
    """Герой стоит на месте и N секунд обрушивает удары на случайные точки вокруг."""
    hero.apply_status("channel", p["duration"], 0, hero)
    center = pygame.Vector2(hero.pos)
    world.zones.add(Zone(center, p["radius"], p["duration"], hero.team, hero, p["color"],
                         slow=p["slow"]))

    def make_strike():
        def strike():
            if hero.dead or not hero.has_status("channel"):
                return
            angle = random.uniform(0, 2 * math.pi)
            reach = p["radius"] * math.sqrt(random.random())
            spot = center + pygame.Vector2(math.cos(angle), math.sin(angle)) * reach
            _splash(world, spot, p["color"], p["strike_radius"], 6)
            for unit in _enemies_in_radius(world, hero.team, spot, p["strike_radius"]):
                apply_effects(unit, hero, {"damage": p["damage"]})
        return strike

    steps = int(p["duration"] / p["interval"])
    for index in range(1, steps + 1):
        world.schedule(index * p["interval"], make_strike())
    world.play_sound(p.get("sound", "ice"), hero.pos)
    return True


def global_strike(hero, p, point, world):
    """Удар молнии по всем героям врага на карте."""
    targets = [unit for unit in world.enemies_of(hero.team) if unit.is_hero]
    if not targets:
        return False
    for target in targets:
        world.effects.add(PillarEffect(target.pos, cfg.COLOR_TEXT, 0.5, cfg.PILLAR_WIDTH))
        world.effects.add(BeamEffect(hero.pos, target, cfg.COLOR_TEXT, 0.5, 6, jagged=True))
        apply_effects(target, hero, p)
        _splash(world, target.pos, cfg.COLOR_TEXT, 80, cfg.PARTICLE_COUNT)
    world.flash = cfg.FLASH_TIME
    world.request_shake(cfg.SHAKE_ULTIMATE)
    world.play_sound(p.get("sound", "zap"), hero.pos)
    return True


def omnislash(hero, p, point, world):
    """Серия прыжков по ближайшим врагам; пока она идёт, герой неуязвим."""
    pool = sorted(
        (unit for unit in world.enemies_of(hero.team)
         if not unit.is_structure and unit.team != cfg.TEAM_NEUTRAL
         and unit.pos.distance_to(hero.pos) <= p["radius"]),
        key=lambda unit: unit.pos.distance_to(hero.pos),
    )
    if not pool:
        return False
    hero.apply_status("invuln", p["hits"] * p["interval"] + 0.1, 0, hero)

    def make_hit(target):
        def hit():
            if hero.dead or not target.is_alive:
                return
            world.effects.add(BeamEffect(hero.pos, target, cfg.COLOR_TEXT, 0.2, 5))
            hero.pos = target.pos + pygame.Vector2(target.radius + hero.radius, 0)
            hero.keep_inside_world()
            hero.move_target = pygame.Vector2(hero.pos)
            target.take_damage(p["damage"] * hero.spell_power, hero, kind="physical")
            _splash(world, target.pos, cfg.COLOR_TEXT, target.radius * 2, 6)
            world.play_sound("shoot", target.pos)
        return hit

    for index in range(p["hits"]):
        world.schedule(index * p["interval"], make_hit(pool[index % len(pool)]))
    return True


def locked_strike(hero, p, point, world):
    """Прицеливание: через delay секунд мощный выстрел по выбранной цели."""
    target = _nearest_to_point(world, hero, point, p["range"], heroes_first=True)
    if target is None:
        return False
    hero.apply_status("channel", p["delay"], 0, hero)
    color = p["color"]
    world.effects.add(BeamEffect(hero, target, color, p["delay"], 2,
                                 alive_check=lambda: hero.has_status("channel")))

    def fire():
        if hero.dead or not target.is_alive:
            return
        if hero.pos.distance_to(target.pos) > p["range"] * 1.3:
            return
        world.effects.add(BeamEffect(hero.pos, target, color, 0.4, 10))
        apply_effects(target, hero, p)
        _splash(world, target.pos, color, 90, cfg.PARTICLE_COUNT * 2)
        world.request_shake(cfg.SHAKE_ULTIMATE)
        world.play_sound("destroy", target.pos)

    world.schedule(p["delay"], fire)
    return True


def raze(hero, p, point, world):
    """Теневой взрыв на расстоянии distance перед героем (в сторону курсора)."""
    direction = point - hero.pos
    direction = direction.normalize() if direction.length() > 1 else pygame.Vector2(1, 0)
    center = hero.pos + direction * p["distance"]
    center.x = max(0, min(cfg.WORLD_WIDTH, center.x))
    center.y = max(0, min(cfg.WORLD_HEIGHT, center.y))
    world.effects.add(WarningCircle(center, p["radius"], p["color"], p["delay"]))

    def land():
        _splash(world, center, p["color"], p["radius"], cfg.PARTICLE_COUNT * 2)
        world.burst(center, (30, 20, 34), cfg.PARTICLE_COUNT)
        world.request_shake(cfg.SHAKE_HERO)
        for unit in _enemies_in_radius(world, hero.team, center, p["radius"]):
            stacks = int(unit.status_value("raze_stack"))
            damage = (p["damage"] + p["stack_bonus"] * stacks) * hero.spell_power
            unit.take_damage(damage, hero, kind="magic")
            unit.apply_status("raze_stack", 6.0, stacks + 1, hero)
        world.play_sound("nova", center)

    world.schedule(p["delay"], land)
    return True


def requiem(hero, p, point, world):
    """Волна душ: лучи во все стороны, урон растёт с числом душ героя."""
    center = pygame.Vector2(hero.pos)
    damage = (p["damage"] + p["soul_damage"] * hero.souls) * hero.spell_power
    for index in range(p["lines"]):
        angle = 2 * math.pi * index / p["lines"]
        end = center + pygame.Vector2(math.cos(angle), math.sin(angle)) * p["radius"]
        world.effects.add(BeamEffect(center, end, p["color"], 0.8, 8, jagged=True))
    for step in range(1, 4):
        world.schedule(step * 0.15, lambda r=p["radius"] * step / 3:
                       world.effects.add(RingEffect(center, r, p["color"])))
    for unit in _enemies_in_radius(world, hero.team, center, p["radius"]):
        unit.take_damage(damage, hero, kind="magic")
        unit.apply_status("slow", 3.0, p["slow"], hero)
    world.burst(center, p["color"], cfg.PARTICLE_COUNT * 3)
    world.flash = cfg.FLASH_TIME / 2
    world.request_shake(cfg.SHAKE_ULTIMATE)
    world.play_sound("ultimate", center)
    return True


BEHAVIORS = {
    "raze": raze, "requiem": requiem,
    "skillshot": skillshot, "nova": nova, "blink": blink, "target_status": target_status,
    "delayed_strike": delayed_strike, "zone": zone, "meteor": meteor, "self_buff": self_buff,
    "summon": summon, "chain": chain, "channel_field": channel_field,
    "global_strike": global_strike, "omnislash": omnislash, "locked_strike": locked_strike,
}


def cast(hero, defn, point, world):
    """Применяет способность по её поведению. Цвет способности добавляется к параметрам."""
    handler = BEHAVIORS.get(defn.behavior)
    if handler is None:
        return False
    params = dict(defn.params)
    params.setdefault("color", defn.color)
    return handler(hero, params, pygame.Vector2(point), world)


# ---------------------------------------------------------------- активные предметы
def _item_blink(hero, item, point, world):
    return _blink(hero, item.power, point, world)


def _item_bkb(hero, item, point, world):
    hero.clear_negative_statuses()
    hero.apply_status("immune", 6.0, 0, hero)
    _splash(world, hero.pos, cfg.STATUS_COLORS["immune"], hero.radius * 3)
    world.play_sound("levelup", hero.pos)
    return True


def _item_cyclone(hero, item, point, world):
    hero.apply_status("cyclone", 2.5, 0, hero)
    _splash(world, hero.pos, cfg.STATUS_COLORS["cyclone"], hero.radius * 3)
    world.play_sound("whoosh", hero.pos)
    return True


def _item_salve(hero, item, point, world):
    hero.apply_status("regen", 10.0, 30, hero)
    world.effects.add(RingEffect(hero.pos, hero.radius * 2, cfg.COLOR_HP))
    return True


def _item_clarity(hero, item, point, world):
    hero.apply_status("mana_regen", 12.0, 14, hero)
    world.effects.add(RingEffect(hero.pos, hero.radius * 2, cfg.COLOR_MANA))
    return True


def _item_rage(hero, item, point, world):
    hero.apply_status("lifesteal", 5.0, 0.5, hero)
    _splash(world, hero.pos, cfg.COLOR_CRIT, hero.radius * 3)
    world.play_sound("levelup", hero.pos)
    return True


ITEM_ACTIVES = {
    "blink": _item_blink, "bkb": _item_bkb, "cyclone": _item_cyclone,
    "salve": _item_salve, "clarity": _item_clarity, "rage": _item_rage,
}
