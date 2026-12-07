"""Базовый класс боевой единицы: герой, крип, башня, трон, призванное существо."""
import math

import pygame

import settings as cfg
from projectile import Projectile
from utils import clamp

NEGATIVE_STATUSES = frozenset(
    ("stun", "root", "slow", "silence", "disarm", "taunt", "burn", "cyclone")
)
BLOCKS_MOVE = ("stun", "root", "cyclone", "channel")
BLOCKS_ATTACK = ("stun", "disarm", "cyclone", "channel")
BLOCKS_CAST = ("stun", "silence", "cyclone", "channel")
NO_ACTION = ("stun", "cyclone")
INVULNERABLE = ("cyclone", "invuln")


class Unit(pygame.sprite.Sprite):
    """Общие свойства: команда, здоровье, броня, атака, статусы, движение, отрисовка."""

    is_hero = False
    is_structure = False

    def __init__(self, pos, team, image, radius, max_hp, damage, attack_range,
                 attack_interval, armor=0, speed=0, ranged=False):
        super().__init__()
        self.team = team
        self.radius = radius
        self.pos = pygame.Vector2(pos)
        self.image = image
        self.rect = self.image.get_rect(center=pos)
        self.max_hp = max_hp
        self.hp = float(max_hp)
        self.damage = damage
        self.armor = armor
        self.magic_resist = 0.0
        self.speed = speed
        self.attack_range = attack_range
        self.attack_interval = attack_interval
        self.attack_cooldown = 0.0
        self.ranged = ranged
        self.invulnerable = False
        self.statuses = {}  # имя -> {"time", "value", "source", "extra"}
        self.dot_accum = 0.0
        self.last_attacker = None
        self.damage_log = []  # (урон, тип) - ещё не показанный на экране
        self.since_hit = cfg.KILL_CREDIT_WINDOW * 10  # секунд с последнего полученного удара
        self.xp_reward = 0
        self.gold_reward = 0
        self.score_reward = 0
        self.sprite_offset = (0, 0)  # на сколько картинка сдвинута относительно центра юнита
        self.bar_offset = radius + cfg.UNIT_BAR_OFFSET  # высота полоски здоровья над центром
        self.click_radius = radius + cfg.CLICK_PICK_PADDING
        self.anim = 0.0
        self.phase = (id(self) % 97) / 15

    # ------------------------------------------------------------ состояние
    @property
    def is_alive(self):
        return self.hp > 0

    def edge_distance(self, other):
        """Расстояние между краями двух юнитов."""
        return self.pos.distance_to(other.pos) - self.radius - other.radius

    def can_attack(self, target):
        reach = self.attack_range + self.status_value("range")
        return self.edge_distance(target) <= reach

    def heal(self, amount):
        if self.hp <= 0:  # погибший юнит не воскресает от лечения
            return
        self.hp = min(float(self.max_hp), self.hp + amount)

    # ------------------------------------------------------------ статусы
    def has_status(self, *names):
        return any(name in self.statuses for name in names)

    def status_value(self, name):
        status = self.statuses.get(name)
        return status["value"] if status else 0.0

    def apply_status(self, name, duration, value=0.0, source=None, **extra):
        """Накладывает статус. Иммунитет к магии блокирует вредные эффекты."""
        if name in NEGATIVE_STATUSES and "immune" in self.statuses:
            return False
        current = self.statuses.get(name)
        if current is not None:
            duration = max(duration, current["time"])
            value = max(value, current["value"])
        self.statuses[name] = {"time": duration, "value": value, "source": source, "extra": extra}
        return True

    def clear_negative_statuses(self):
        for name in list(self.statuses):
            if name in NEGATIVE_STATUSES:
                del self.statuses[name]

    @property
    def can_move(self):
        return not self.has_status(*BLOCKS_MOVE)

    @property
    def can_hit(self):
        return not self.has_status(*BLOCKS_ATTACK)

    @property
    def can_cast(self):
        return not self.has_status(*BLOCKS_CAST)

    @property
    def speed_multiplier(self):
        if not self.can_move:
            return 0.0
        slow = min(0.8, self.status_value("slow"))
        return (1 - slow) * (1 + self.status_value("haste"))

    def forced_target(self):
        """Цель, к которой юнит принуждён статусом 'насмешка' (или None)."""
        status = self.statuses.get("taunt")
        if status and status["source"] is not None and status["source"].is_alive:
            return status["source"]
        return None

    def take_damage(self, amount, attacker=None, kind="physical"):
        """Получить урон. kind: physical (броня), magic (сопротивление магии), pure."""
        if self.hp <= 0 or self.invulnerable or self.has_status(*INVULNERABLE):
            return 0.0
        if kind == "physical":
            armor = max(0, self.armor + self.status_value("armor"))
            dealt = amount / (1 + cfg.ARMOR_FACTOR * armor)
        elif kind == "magic":
            dealt = amount * (1 - self.magic_resist)
        else:
            dealt = amount
        self.hp -= dealt
        self.since_hit = 0.0
        if attacker is not None:
            self.last_attacker = attacker
        self.damage_log.append((dealt, kind))
        return dealt

    def dot_damage(self, amount, source, kind="magic"):
        """Урон по времени: числа на экране показываются порциями, а не каждый кадр."""
        if self.hp <= 0 or self.invulnerable or self.has_status(*INVULNERABLE):
            return
        dealt = amount * (1 - self.magic_resist) if kind == "magic" else amount
        self.hp -= dealt
        self.since_hit = 0.0
        if source is not None:
            self.last_attacker = source
        self.dot_accum += dealt
        if self.dot_accum >= cfg.DOT_NUMBER_STEP:
            self.damage_log.append((self.dot_accum, "pure"))
            self.dot_accum = 0.0

    # ------------------------------------------------------------ действия
    def tick(self, dt):
        """Перезарядка, статусы, урон и лечение по времени.

        Возвращает False, если юнит оглушён и в этот кадр ничего делать не может.
        """
        self.attack_cooldown = max(0.0, self.attack_cooldown - dt)
        self.since_hit += dt
        self.anim += dt
        for name in list(self.statuses):
            status = self.statuses[name]
            if name == "burn":
                self.dot_damage(status["value"] * dt, status["source"])
            elif name == "regen":
                self.heal(status["value"] * dt)
            status["time"] -= dt
            if status["time"] <= 0:
                del self.statuses[name]
        return not self.has_status(*NO_ACTION)

    def on_attack_hit(self, target, dealt, world):
        """Вызывается после удачной обычной атаки (для вампиризма и т. п.)."""

    def attack(self, target, world, damage=None):
        """Атака цели: ближняя бьёт сразу, дальняя пускает снаряд."""
        if damage is None:
            damage = self.damage + self.status_value("damage")
        if self.ranged:
            world.projectiles.add(Projectile(
                self.pos, damage, self.team, owner=self, target=target,
                color=cfg.TEAM_LIGHT_COLOR[self.team],
            ))
        else:
            dealt = target.take_damage(damage, self)
            self.on_attack_hit(target, dealt, world)
        speed_bonus = 1 + self.status_value("attack_speed")
        self.attack_cooldown = self.attack_interval / speed_bonus

    def move_towards(self, destination, dt):
        """Шаг к точке destination без перелёта (с учётом замедления и оглушения)."""
        delta = pygame.Vector2(destination) - self.pos
        distance = delta.length()
        step = self.speed * self.speed_multiplier * dt
        if distance <= step:
            self.pos = pygame.Vector2(destination)
        elif distance > 0:
            self.pos += delta / distance * step

    def keep_inside_world(self):
        self.pos.x = clamp(self.pos.x, self.radius, cfg.WORLD_WIDTH - self.radius)
        self.pos.y = clamp(self.pos.y, self.radius, cfg.WORLD_HEIGHT - self.radius)
        self.rect.center = self.pos

    # ------------------------------------------------------------ отрисовка
    def draw(self, screen, camera):
        if not camera.is_visible(self.pos):
            return
        x, y = camera.to_screen(self.pos)
        image = self.image
        bob = math.sin(self.anim * 5 + self.phase) * 1.5 if self.speed > 0 else 0.0
        if self.has_status("cyclone"):
            y -= cfg.CYCLONE_LIFT
            shadow = pygame.Rect(0, 0, self.radius * 2, self.radius)
            shadow.center = (x, y + cfg.CYCLONE_LIFT + self.radius // 2)
            pygame.draw.ellipse(screen, cfg.COLOR_BORDER, shadow)
        if self.has_status("invisible"):
            image = image.copy()
            image.set_alpha(cfg.INVISIBLE_ALPHA)
        offset_x, offset_y = self.sprite_offset
        screen.blit(image, image.get_rect(center=(x + offset_x, y + offset_y + bob)))
        self._draw_health_bar(screen, x, y)
        self._draw_status_icons(screen, x, y)
        if self.invulnerable:
            pygame.draw.ellipse(screen, cfg.COLOR_SHIELD, pygame.Rect(
                x - self.radius - 8, y - 6, (self.radius + 8) * 2, self.radius), cfg.SHIELD_WIDTH)
        elif self.has_status("immune", "invuln"):
            pygame.draw.ellipse(screen, cfg.STATUS_COLORS["immune"], pygame.Rect(
                x - self.radius - 6, y - 4, (self.radius + 6) * 2, self.radius), 2)

    def _draw_health_bar(self, screen, x, y):
        width = max(cfg.UNIT_BAR_MIN_WIDTH, self.radius * 2)
        rect = pygame.Rect(0, 0, width, cfg.UNIT_BAR_HEIGHT)
        rect.midbottom = (x, y - self.bar_offset)
        pygame.draw.rect(screen, cfg.COLOR_BAR_BACK, rect)
        fill = rect.copy()
        fill.width = int(width * max(0.0, self.hp) / self.max_hp)
        color = cfg.COLOR_HP if self.team == cfg.TEAM_RADIANT else cfg.TEAM_COLOR[self.team]
        pygame.draw.rect(screen, color, fill)

    def _draw_status_icons(self, screen, x, y):
        """Маленькие цветные квадратики над полоской здоровья: какие эффекты действуют."""
        names = [name for name in self.statuses if name in cfg.STATUS_COLORS]
        if not names:
            return
        size = cfg.STATUS_ICON_SIZE
        total = len(names) * (size + cfg.STATUS_ICON_GAP)
        left = x - total // 2
        top = y - self.bar_offset - cfg.UNIT_BAR_HEIGHT - size - 3
        for index, name in enumerate(names):
            icon = pygame.Rect(left + index * (size + cfg.STATUS_ICON_GAP), top, size, size)
            pygame.draw.rect(screen, cfg.STATUS_COLORS[name], icon)
