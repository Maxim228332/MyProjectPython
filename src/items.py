"""Предметы: базовые, улучшения из компонентов (рецепты), расходуемые, с активными умениями."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Item:
    """Предмет. components - из чего собирается (улучшение); active - ключ активного умения."""

    key: str
    name: str
    cost: int
    tier: int = 1
    speed: int = 0
    damage: int = 0
    armor: int = 0
    max_hp: int = 0
    max_mana: int = 0
    hp_regen: float = 0.0
    mana_regen: float = 0.0
    attack_speed: float = 0.0
    magic_resist: float = 0.0
    lifesteal: float = 0.0
    spell_power: float = 0.0
    components: tuple = ()
    active: str = ""
    active_text: str = ""
    cooldown: float = 0.0
    power: float = 0.0  # параметр активного умения (дальность рывка и т. п.)
    consumable: bool = False

    @property
    def category(self):
        if self.consumable:
            return "consumable"
        return "basic" if self.tier == 1 else "upgrade"

    def stats_text(self):
        labels = (
            ("speed", "скорость", "{:g}"), ("damage", "урон", "{:g}"), ("armor", "броня", "{:g}"),
            ("max_hp", "HP", "{:g}"), ("max_mana", "мана", "{:g}"),
            ("hp_regen", "реген HP", "{:g}"), ("mana_regen", "реген маны", "{:g}"),
            ("attack_speed", "ск. атаки", "{:.0%}"), ("magic_resist", "защита от магии", "{:.0%}"),
            ("lifesteal", "вампиризм", "{:.0%}"), ("spell_power", "сила умений", "{:.0%}"),
        )
        parts = []
        for field, label, fmt in labels:
            value = getattr(self, field)
            if value:
                parts.append("+" + fmt.format(value) + " " + label)
        return ", ".join(parts)

    def description(self):
        """Полное описание: бонусы, активное умение, из чего собирается."""
        parts = [self.stats_text()] if self.stats_text() else []
        if self.active_text:
            parts.append(f"Активно: {self.active_text}")
        if self.components:
            names = " + ".join(ITEMS_BY_KEY[key].name for key in self.components)
            recipe = self.cost - sum(ITEMS_BY_KEY[key].cost for key in self.components)
            parts.append(f"Из: {names} + рецепт {recipe}")
        return ". ".join(parts)


ITEMS = (
    # --- Базовые ---
    Item("boots", "Сапоги скорости", 300, speed=45),
    Item("sword", "Боевой меч", 450, damage=20),
    Item("plate", "Латы", 400, armor=5),
    Item("ring", "Кольцо жизни", 500, max_hp=240, hp_regen=2.0),
    Item("crystal", "Кристалл маны", 350, max_mana=90, mana_regen=2.0),
    Item("gloves", "Перчатки скорости", 400, attack_speed=0.25),
    Item("cloak", "Плащ", 350, magic_resist=0.2),
    Item("blink", "Клинок блинка", 700, active="blink", cooldown=12.0, power=700,
         active_text="рывок к курсору на 700"),
    # --- Улучшения (tier 2) ---
    Item("treads", "Сапоги-ходоки", 900, tier=2, speed=60, attack_speed=0.3, damage=8,
         components=("boots", "gloves")),
    Item("claymore", "Клеймор", 1200, tier=2, damage=60, components=("sword", "sword")),
    Item("heavy_plate", "Тяжёлые латы", 1250, tier=2, armor=14, max_hp=120,
         components=("plate", "plate")),
    Item("heart", "Сердце", 1700, tier=2, max_hp=700, hp_regen=6.0, components=("ring", "ring")),
    Item("scepter", "Скипетр мага", 1050, tier=2, damage=25, max_mana=150, mana_regen=3.0,
         spell_power=0.15, components=("crystal", "sword")),
    Item("bkb", "Мантия мага (BKB)", 1500, tier=2, armor=6, max_hp=280, damage=15,
         components=("plate", "ring"), active="bkb", cooldown=70.0,
         active_text="6 с иммунитет к магии и снятие эффектов"),
    Item("vampire", "Маска вампира", 1050, tier=2, damage=20, lifesteal=0.18, magic_resist=0.1,
         components=("sword", "cloak")),
    Item("eul", "Вихревой жезл", 950, tier=2, mana_regen=4.0, speed=25, max_mana=100,
         components=("crystal", "cloak"), active="cyclone", cooldown=22.0,
         active_text="циклон на себя на 2.5 с (неуязвимость)"),
    # --- Улучшения (tier 3) ---
    Item("satanic", "Сатаник", 3600, tier=3, damage=40, max_hp=600, hp_regen=5.0, lifesteal=0.25,
         components=("vampire", "heart"), active="rage", cooldown=35.0,
         active_text="5 с вампиризм +50%"),
    Item("rapier", "Рапира", 3000, tier=3, damage=140, components=("claymore", "claymore")),
    # --- Расходуемые ---
    Item("salve", "Целебная мазь", 100, active="salve", consumable=True,
         active_text="лечит 30 HP/с в течение 10 с"),
    Item("clarity", "Кларити", 90, active="clarity", consumable=True,
         active_text="+14 маны/с в течение 12 с"),
)
ITEMS_BY_KEY = {item.key: item for item in ITEMS}
ITEMS_BY_CATEGORY = {
    category: tuple(item for item in ITEMS if item.category == category)
    for category in ("basic", "upgrade", "consumable")
}
