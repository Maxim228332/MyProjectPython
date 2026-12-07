"""Герой: характеристики из HeroDef, приказы, способности, уровни, предметы, смерть."""
import math
import random

import pygame

import settings as cfg
import spells
from effects import FloatingText, RingEffect
from heroes import INVOKER_SPELLS, make_hero_image
from unit import Unit
from utils import make_glow_circle


class Ability:
    """Способность героя: описание (AbilityDef) и текущая перезарядка."""

    def __init__(self, defn):
        self.defn = defn
        self.remaining = 0.0

    @property
    def mana_cost(self):
        return self.defn.mana

    @property
    def unlock_level(self):
        return self.defn.unlock_level

    @property
    def ready(self):
        return self.remaining <= 0

    @property
    def ratio(self):
        """Доля оставшейся перезарядки от 0 до 1 (для рисования)."""
        return self.remaining / self.defn.cooldown if self.defn.cooldown else 0.0

    def update(self, dt):
        self.remaining = max(0.0, self.remaining - dt)

    def trigger(self):
        self.remaining = self.defn.cooldown


class Hero(Unit):
    """Герой команды. ПКМ по земле - идти, ПКМ по врагу - атаковать."""

    is_hero = True

    def __init__(self, pos, team, hero_def, brain=None):
        super().__init__(
            pos, team, make_hero_image(hero_def, team), cfg.HERO_RADIUS,
            max_hp=hero_def.hp, damage=hero_def.damage, attack_range=hero_def.attack_range,
            attack_interval=hero_def.attack_interval, armor=hero_def.armor,
            speed=hero_def.speed, ranged=hero_def.ranged,
        )
        self.hero_def = hero_def
        self.brain = brain  # None - героем управляет игрок, иначе - ИИ
        self.spawn_pos = pygame.Vector2(pos)
        self.move_target = pygame.Vector2(pos)
        self.attack_target = None
        self.max_mana = hero_def.mana
        self.mana = float(self.max_mana)
        self.level = 1
        self.xp = 0
        self.dead = False
        self.respawn_timer = 0.0
        self.gold = float(cfg.GOLD_START)
        self.items = []
        self.item_cooldowns = {}
        self.kills = 0
        self.deaths = 0
        self.power = 1.0  # множитель силы (для сложности бота)
        self.gold_multiplier = 1.0
        self.has_aegis = False
        self.orbs = []  # сферы Инвокера (самая старая - первая)
        self.souls = 0  # души Шадоу Финда
        self.sprite_offset = (0, -14)
        self.bar_offset = 54
        self.click_radius = 32
        self.spell_cooldowns = {}  # перезарядки призванных заклинаний по имени
        self.anim_time = 0.0
        self.hp_regen = cfg.HERO_HP_REGEN
        self.mana_regen = cfg.HERO_MANA_REGEN
        self.lifesteal = 0.0
        self.item_spell_power = 0.0
        self.abilities = {a.key: Ability(a) for a in hero_def.abilities}
        self.magic_resist = cfg.MAGIC_RESIST_BASE

    # ------------------------------------------------------------ свойства
    @property
    def is_moving(self):
        return self.pos.distance_to(self.move_target) > 0.5

    @property
    def xp_needed(self):
        return int(cfg.XP_BASE_TO_LEVEL * cfg.XP_LEVEL_GROWTH ** (self.level - 1))

    @property
    def spell_power(self):
        base = 1 + cfg.SPELL_POWER_PER_LEVEL * (self.level - 1) + self.item_spell_power
        return base * self.power

    @property
    def crit_chance(self):
        return self.hero_def.passives.get("crit_chance", 0.0)

    # ------------------------------------------------------------ приказы
    def order_move(self, pos):
        self.move_target = pygame.Vector2(pos)
        self.attack_target = None

    def order_attack(self, unit):
        self.attack_target = unit

    # ------------------------------------------------------------ опыт, уровни, предметы
    def gain_xp(self, amount):
        """Добавляет опыт. Возвращает True, если герой получил новый уровень."""
        if self.level >= cfg.HERO_MAX_LEVEL:
            return False
        self.xp += amount
        leveled_up = False
        while self.xp >= self.xp_needed and self.level < cfg.HERO_MAX_LEVEL:
            self.xp -= self.xp_needed
            self.level += 1
            self.recalc_stats()
            leveled_up = True
        return leveled_up

    def _bonus(self, field):
        return sum(getattr(item, field) for item in self.items)

    def recalc_stats(self):
        """Пересчитывает характеристики из героя, уровня, предметов и сфер Инвокера.

        Если максимум здоровья или маны вырос, текущее значение растёт на столько же.
        """
        d = self.hero_def
        steps = self.level - 1
        quas, wex, exort = (self.orbs.count(letter) for letter in "QWE")
        old_hp, old_mana = self.max_hp, self.max_mana
        self.max_hp = d.hp + d.hp_per_level * steps + self._bonus("max_hp")
        self.max_mana = d.mana + d.mana_per_level * steps + self._bonus("max_mana")
        base_damage = (d.damage + d.damage_per_level * steps + self._bonus("damage")
                       + exort * cfg.ORB_EXORT_DAMAGE
                       + self.souls * d.passives.get("souls", 0.0))
        self.damage = base_damage * self.power
        self.armor = d.armor + self._bonus("armor")
        self.speed = d.speed + self._bonus("speed") + wex * cfg.ORB_WEX_SPEED
        self.hp_regen = cfg.HERO_HP_REGEN + self._bonus("hp_regen") + quas * cfg.ORB_QUAS_REGEN
        self.mana_regen = cfg.HERO_MANA_REGEN + self._bonus("mana_regen")
        self.magic_resist = min(0.8, cfg.MAGIC_RESIST_BASE + self._bonus("magic_resist"))
        attack_speed = self._bonus("attack_speed") + wex * cfg.ORB_WEX_ATTACK_SPEED
        self.attack_interval = d.attack_interval / (1 + attack_speed)
        self.lifesteal = self._bonus("lifesteal")
        self.item_spell_power = self._bonus("spell_power")
        if not self.dead:  # мёртвому герою здоровье не прибавляем (иначе он «оживёт»)
            self.hp += self.max_hp - old_hp
            self.mana += self.max_mana - old_mana

    def quote(self, item):
        """Цена предмета с учётом компонентов в инвентаре. Возвращает (цена, список компонентов)."""
        pool = list(self.items)
        used = []
        discount = 0
        for key in item.components:
            for owned in pool:
                if owned.key == key:
                    pool.remove(owned)
                    used.append(owned)
                    discount += owned.cost
                    break
        return item.cost - discount, used

    def price_of(self, item):
        return self.quote(item)[0]

    def can_buy(self, item):
        price, used = self.quote(item)
        slots_after = len(self.items) - len(used) + 1
        return self.gold >= price and slots_after <= cfg.HERO_ITEM_SLOTS

    def buy(self, item):
        """Покупка. Компоненты из инвентаря расходуются (это и есть улучшение предмета)."""
        if not self.can_buy(item):
            return False
        price, used = self.quote(item)
        self.gold -= price
        for owned in used:
            self.items.remove(owned)
        self.items.append(item)
        self.recalc_stats()
        return True

    def add_souls(self, amount):
        """Шадоу Финд: души увеличивают урон."""
        cap = self.hero_def.passives.get("soul_cap", 0)
        if cap:
            self.souls = min(cap, self.souls + amount)
            self.recalc_stats()

    def sell(self, index):
        """Продаёт предмет из ячейки index за часть цены. Возвращает полученное золото (0 - не вышло)."""
        if self.dead or not 0 <= index < len(self.items):
            return 0
        item = self.items.pop(index)
        gold = int(item.cost * cfg.SELL_RATIO)
        self.gold += gold
        self.recalc_stats()
        return gold

    def switch_hero(self, hero_def):
        """Меняет героя на другого (так делает ИИ после возрождения): уровень и предметы остаются."""
        self.hero_def = hero_def
        self.image = make_hero_image(hero_def, self.team)
        self.attack_range = hero_def.attack_range
        self.ranged = hero_def.ranged
        self.abilities = {a.key: Ability(a) for a in hero_def.abilities}
        self.orbs = []
        self.souls = 0
        self.spell_cooldowns.clear()
        self.item_cooldowns.clear()
        self.recalc_stats()
        self.hp = float(self.max_hp)
        self.mana = float(self.max_mana)

    def earn(self, amount):
        """Получить золото (с учётом множителя сложности)."""
        self.gold += amount * self.gold_multiplier

    def use_item(self, index, point, world):
        """Активное умение предмета в ячейке index."""
        if self.dead or index >= len(self.items):
            return False
        item = self.items[index]
        if not item.active or self.item_cooldowns.get(item.key, 0.0) > 0:
            return False
        if item.active != "bkb" and not self.can_cast:
            return False
        if not spells.ITEM_ACTIVES[item.active](self, item, pygame.Vector2(point), world):
            return False
        self.item_cooldowns[item.key] = item.cooldown
        if item.consumable:
            del self.items[index]
            self.recalc_stats()
        return True

    def use_aegis(self):
        """Эгида Рошана: герой сразу возрождается с частью здоровья."""
        self.has_aegis = False
        self.hp = self.max_hp * cfg.AEGIS_HP_RATIO

    # ------------------------------------------------------------ смерть
    def die(self):
        self.dead = True
        self.deaths += 1
        self.attack_target = None
        self.statuses.clear()
        self.souls = int(self.souls * 0.8)
        self.respawn_timer = cfg.HERO_RESPAWN_BASE + cfg.HERO_RESPAWN_PER_LEVEL * self.level

    def respawn(self):
        self.dead = False
        self.recalc_stats()
        self.hp = float(self.max_hp)
        self.mana = float(self.max_mana)
        self.pos = pygame.Vector2(self.spawn_pos)
        self.move_target = pygame.Vector2(self.spawn_pos)
        self.rect.center = self.pos

    def buyback_cost(self):
        return cfg.BUYBACK_BASE + cfg.BUYBACK_PER_LEVEL * self.level

    def buyback(self):
        """Выкуп: мгновенное возрождение за золото."""
        if not self.dead or self.gold < self.buyback_cost():
            return False
        self.gold -= self.buyback_cost()
        self.respawn()
        return True

    # ------------------------------------------------------------ обновление
    def update(self, dt, world):
        if self.dead:
            self.respawn_timer -= dt
            if self.respawn_timer <= 0:
                self.respawn()
            return
        self.anim_time += dt
        can_act = self.tick(dt)
        for ability in self.abilities.values():
            ability.update(dt)
        for key in list(self.item_cooldowns):
            self.item_cooldowns[key] = max(0.0, self.item_cooldowns[key] - dt)
        self._regenerate(dt)
        self._update_aura(dt, world)
        if can_act:
            if self.brain is not None:
                self.brain.think(self, world, dt)
            self._follow_orders(dt, world)
        self.keep_inside_world()

    def _regenerate(self, dt):
        self.heal(self.hp_regen * dt)
        mana_gain = self.mana_regen + self.status_value("mana_regen")
        self.mana = min(float(self.max_mana), self.mana + mana_gain * dt)
        if self.pos.distance_to(cfg.ANCIENT_POS[self.team]) <= cfg.BASE_ZONE_RADIUS:
            self.heal(self.max_hp * cfg.FOUNTAIN_REGEN * dt)
            fountain_mana = self.max_mana * cfg.FOUNTAIN_REGEN * dt
            self.mana = min(float(self.max_mana), self.mana + fountain_mana)

    def _update_aura(self, dt, world):
        """Аура вокруг героя (гниль Пуджа, вихрь клинков): урон и замедление."""
        aura = self.statuses.get("aura")
        if aura is None:
            return
        radius = aura["extra"].get("radius", 150)
        slow = aura["extra"].get("slow", 0.0)
        for unit in world.enemies_of(self.team):
            if self.pos.distance_to(unit.pos) - unit.radius <= radius:
                unit.dot_damage(aura["value"] * dt, self)
                if slow:
                    unit.apply_status("slow", 0.3, slow, self)

    def _follow_orders(self, dt, world):
        target = self.forced_target() or self.attack_target
        if target is not None and not target.is_alive:
            self.attack_target = target = None
        if target is not None:
            self._attack_or_chase(target, dt, world)
        elif self.is_moving:
            self.move_towards(self.move_target, dt)
        else:
            enemy = world.nearest_enemy(self, self.attack_range + self.status_value("range"))
            if enemy is not None and self.attack_cooldown <= 0 and self.can_hit:
                self.attack(enemy, world)

    def _attack_or_chase(self, target, dt, world):
        if self.can_attack(target):
            self.move_target = pygame.Vector2(self.pos)
            if self.attack_cooldown <= 0 and self.can_hit:
                self.attack(target, world)
        else:
            self.move_towards(target.pos, dt)

    # ------------------------------------------------------------ атака, пассивки
    def attack(self, target, world, damage=None):
        base = self.damage + self.status_value("damage")
        chance = self.crit_chance
        if chance and random.random() < chance:
            base *= self.hero_def.passives["crit_mult"]
            pos = (target.pos.x, target.pos.y - target.radius - cfg.FLOAT_TEXT_OFFSET * 2)
            world.effects.add(FloatingText(pos, "КРИТ!", cfg.COLOR_CRIT, world.fonts["small"]))
        super().attack(target, world, damage=base)
        world.play_sound("shoot", self.pos)

    def on_attack_hit(self, target, dealt, world):
        """Вампиризм предметов и пассивка «хэдшот» Снайпера."""
        steal = self.lifesteal + self.status_value("lifesteal")
        if steal and dealt:
            self.heal(dealt * steal)
        passives = self.hero_def.passives
        if passives.get("headshot_chance") and random.random() < passives["headshot_chance"]:
            target.take_damage(passives["headshot_damage"], self, kind="physical")
            target.apply_status("stun", passives["headshot_stun"], 0, self)
            pos = (target.pos.x, target.pos.y - target.radius - cfg.FLOAT_TEXT_OFFSET * 2)
            world.effects.add(FloatingText(pos, "ХЭДШОТ!", cfg.COLOR_CRIT, world.fonts["small"]))

    # ------------------------------------------------------------ способности
    def cast(self, key, point, world):
        """Применяет способность по ключу слота (q, w, e, r, d, f). Возвращает True при успехе."""
        ability = self.abilities.get(key)
        if self.dead or ability is None or not ability.ready:
            return False
        defn = ability.defn
        if not self.can_cast or self.level < ability.unlock_level or self.mana < defn.mana:
            return False
        if defn.behavior == "orb":
            done = self.add_orb(defn.params["orb"], world)
        elif defn.behavior == "invoke":
            done = self.invoke(world)
        else:
            done = spells.cast(self, defn, point, world)
        if not done:
            return False
        self.mana -= defn.mana
        ability.trigger()
        if key in ("d", "f"):
            self.spell_cooldowns[defn.name] = ability.remaining
        return True

    def add_orb(self, letter, world):
        """Инвокер: добавляет сферу; больше трёх не держится - самая старая пропадает."""
        self.orbs.append(letter)
        if len(self.orbs) > cfg.ORB_MAX:
            self.orbs.pop(0)
        self.recalc_stats()
        world.effects.add(RingEffect(self.pos, self.radius * 2, cfg.ORB_COLORS[letter]))
        return True

    def invoke(self, world):
        """Инвокер: по трём сферам вызывает заклинание в слот D (старое уходит в F)."""
        if len(self.orbs) < cfg.ORB_MAX:
            return False
        defn = INVOKER_SPELLS["".join(sorted(self.orbs))]
        current = self.abilities["d"]
        if current.defn.name != defn.name:
            fresh = Ability(defn)
            fresh.remaining = self.spell_cooldowns.get(defn.name, 0.0)
            self.abilities["f"] = current
            self.abilities["d"] = fresh
        world.effects.add(RingEffect(self.pos, self.radius * 3, defn.color))
        world.play_sound("levelup", self.pos)
        return True

    # ------------------------------------------------------------ отрисовка
    def draw(self, screen, camera):
        if self.dead or not camera.is_visible(self.pos):
            return
        self._draw_aura(screen, camera)
        super().draw(screen, camera)
        self._draw_orbs(screen, camera)
        if self.has_aegis:
            x, y = camera.to_screen(self.pos)
            pygame.draw.ellipse(screen, cfg.COLOR_ACCENT, pygame.Rect(
                x - self.radius - 10, y - 6, (self.radius + 10) * 2, self.radius), cfg.SHIELD_WIDTH)

    def _draw_orbs(self, screen, camera):
        center = camera.to_screen(self.pos)
        center = (center[0], center[1] - 24)
        for index, letter in enumerate(self.orbs):
            angle = self.anim_time * cfg.ORB_SPIN + index * 2 * math.pi / cfg.ORB_MAX
            reach = self.radius + cfg.ORB_ORBIT + 6
            point = (center[0] + math.cos(angle) * reach, center[1] + math.sin(angle) * reach)
            pygame.draw.circle(screen, cfg.ORB_COLORS[letter], point, cfg.ORB_RADIUS)
            pygame.draw.circle(screen, cfg.COLOR_TEXT, point, cfg.ORB_RADIUS, 1)

    def _draw_aura(self, screen, camera):
        aura = self.statuses.get("aura")
        if aura is None:
            return
        center = camera.to_screen(self.pos)
        radius = aura["extra"].get("radius", 150)
        color = aura["extra"].get("color", cfg.COLOR_TEXT)
        if aura["extra"].get("style") == "blades":
            for i in range(4):
                angle = self.anim_time * 12 + i * math.pi / 2
                tip = (center[0] + math.cos(angle) * radius, center[1] + math.sin(angle) * radius)
                pygame.draw.line(screen, color, center, tip, 4)
            pygame.draw.circle(screen, color, center, int(radius), 2)
        else:
            glow = make_glow_circle(int(radius), color, cfg.ZONE_ALPHA)
            screen.blit(glow, glow.get_rect(center=center))
            pygame.draw.circle(screen, color, center, int(radius), 2)
