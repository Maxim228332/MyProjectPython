"""Герои и их способности (данные). Поведение способностей - в spells.py."""
from dataclasses import dataclass, field

import settings as cfg
from sprites import hero_sprite


@dataclass(frozen=True)
class AbilityDef:
    """Описание способности: цена, перезарядка, поведение и параметры."""

    key: str
    name: str
    mana: int
    cooldown: float
    behavior: str
    color: tuple
    desc: str
    unlock_level: int = 1
    params: dict = field(default_factory=dict)


@dataclass(frozen=True)
class HeroDef:
    """Описание героя: характеристики, эмблема, способности и пассивки."""

    key: str
    name: str
    role: str
    color: tuple
    description: str
    hp: int
    mana: int
    damage: int
    armor: int
    speed: int
    attack_range: int
    attack_interval: float
    ranged: bool
    hp_per_level: int
    mana_per_level: int
    damage_per_level: int
    abilities: tuple
    passives: dict = field(default_factory=dict)


EMPTY_SLOT = AbilityDef("", "—", 0, 0.0, "none", (60, 66, 80),
                        "Пустой слот: призовите заклинание (R)")

INVOKER_SPELLS = {
    "QQQ": AbilityDef("", "Холодный захват", 100, 12.0, "target_status", (120, 210, 255),
                      "Оглушает цель на 1.4 с и поджигает льдом.",
                      params={"range": 650, "damage": 70, "sound": "ice",
                              "statuses": (("stun", 1.4, 0), ("burn", 3.0, 45))}),
    "QQW": AbilityDef("", "Призрачный шаг", 80, 25.0, "self_buff", (190, 200, 255),
                      "5 с невидимость и ускорение.",
                      params={"statuses": (("invisible", 5.0, 0), ("haste", 5.0, 0.35))}),
    "EQQ": AbilityDef("", "Ледяная стена", 120, 20.0, "zone", (150, 220, 255),
                      "Область льда: сильно замедляет и ранит.",
                      params={"range": 450, "radius": 150, "duration": 6.0, "dps": 25,
                              "slow": 0.6, "sound": "ice"}),
    "WWW": AbilityDef("", "ЭМИ", 120, 25.0, "delayed_strike", (200, 100, 255),
                      "Через 2 с сжигает ману героев и бьёт по области.",
                      params={"range": 850, "delay": 2.0, "radius": 240, "damage": 140,
                              "mana_burn": 160, "burn_ratio": 0.7, "sound": "zap"}),
    "QWW": AbilityDef("", "Торнадо", 100, 18.0, "skillshot", (180, 255, 230),
                      "Смерч подбрасывает врагов в циклон на 1.8 с.",
                      params={"speed": 520, "range": 1000, "radius": 45, "damage": 80,
                              "style": "tornado", "pierce": True, "sound": "whoosh",
                              "statuses": (("cyclone", 1.8, 0),)}),
    "EWW": AbilityDef("", "Проворство", 80, 18.0, "self_buff", (255, 200, 100),
                      "8 с: скорость атаки +100% и +45 урона (себе и союзным героям).",
                      params={"ally_radius": 600,
                              "statuses": (("attack_speed", 8.0, 1.0), ("damage", 8.0, 45))}),
    "EEE": AbilityDef("", "Солнечный удар", 100, 20.0, "delayed_strike", (255, 150, 60),
                      "Через 1.7 с луч с неба в ЛЮБУЮ точку карты.",
                      params={"range": 99999, "delay": 1.7, "radius": 140, "damage": 280,
                              "pillar": True, "sound": "destroy"}),
    "EEQ": AbilityDef("", "Дух кузницы", 100, 30.0, "summon", (255, 170, 90),
                      "Призывает двух огненных духов на 20 с.",
                      params={"range": 300, "count": 2, "unit": {
                          "hp": 260, "damage": 42, "speed": 290, "duration": 20.0,
                          "radius": 14, "color": (255, 170, 90)}}),
    "EEW": AbilityDef("", "Хаотический метеор", 140, 22.0, "meteor", (255, 120, 40),
                      "Метеор падает и катится вперёд, сжигая всё на пути.",
                      params={"range": 700, "delay": 1.3, "radius": 140, "damage": 90,
                              "roll_distance": 650, "roll_speed": 450, "dps": 70}),
    "EQW": AbilityDef("", "Оглушающий взрыв", 150, 28.0, "skillshot", (230, 230, 255),
                      "Волна отталкивает врагов и лишает атаки на 3 с.",
                      params={"speed": 900, "range": 850, "radius": 90, "damage": 110,
                              "knockback": 160, "style": "wave", "pierce": True,
                              "sound": "whoosh", "statuses": (("disarm", 3.0, 0),)}),
}

_EMPTY = (60, 66, 80)

HERO_DEFS = {
    "invoker": HeroDef(
        "invoker", "Инвокер", "Маг, 10 заклинаний", (110, 80, 200),
        "Копит три сферы (Q/W/E) и по R призывает заклинание в слоты D/F. "
        "Сочетания сфер дают 10 разных заклинаний.",
        hp=420, mana=320, damage=34, armor=0, speed=275, attack_range=450, attack_interval=1.0,
        ranged=True, hp_per_level=50, mana_per_level=30, damage_per_level=3,
        abilities=(
            AbilityDef("q", "Квас", 0, 0.0, "orb", cfg.ORB_COLORS["Q"],
                       "Ледяная сфера: +1.5 к регену HP за сферу.", params={"orb": "Q"}),
            AbilityDef("w", "Векс", 0, 0.0, "orb", cfg.ORB_COLORS["W"],
                       "Сфера бури: ускоряет атаку и движение.", params={"orb": "W"}),
            AbilityDef("e", "Экзорт", 0, 0.0, "orb", cfg.ORB_COLORS["E"],
                       "Огненная сфера: +7 к урону за сферу.", params={"orb": "E"}),
            AbilityDef("r", "Инвок", 60, 5.0, "invoke", (255, 230, 120),
                       "Призвать заклинание по трём сферам. Оно встаёт в слот D."),
            AbilityDef("d", "—", 0, 0.0, "none", _EMPTY, EMPTY_SLOT.desc),
            AbilityDef("f", "—", 0, 0.0, "none", _EMPTY, EMPTY_SLOT.desc),
        ),
    ),
    "pudge": HeroDef(
        "pudge", "Пудж", "Танк, крюк", (120, 150, 90),
        "Живучий боец ближнего боя. Крюк подтягивает врага, гниль жжёт всех рядом.",
        hp=700, mana=300, damage=54, armor=2, speed=265, attack_range=6, attack_interval=1.0,
        ranged=False, hp_per_level=80, mana_per_level=12, damage_per_level=6,
        abilities=(
            AbilityDef("q", "Мясной крюк", 50, 8.0, "skillshot", (150, 190, 110),
                       "Крюк летит к курсору и притягивает первого врага. Урон 130.",
                       params={"speed": 1200, "range": 800, "radius": 14, "damage": 130,
                               "pull": True, "tether": True, "style": "hook",
                               "sound": "whoosh"}),
            AbilityDef("w", "Гниль", 30, 14.0, "self_buff", (110, 180, 70),
                       "6 с ядовитое облако: 60 урона/с и замедление вокруг.",
                       params={"statuses": (("aura", 6.0, 60, {
                           "radius": 180, "slow": 0.25, "style": "rot",
                           "color": (110, 180, 70)}),)}),
            AbilityDef("e", "Мясной щит", 60, 22.0, "self_buff", (200, 80, 80),
                       "8 с: +8 брони и лечение 25 HP/с.",
                       params={"statuses": (("armor", 8.0, 8), ("regen", 8.0, 25))}),
            AbilityDef("r", "Расчленение", 120, 45.0, "target_status", (200, 60, 60),
                       "Оглушает цель на 3 с и наносит 90 урона в секунду.", unlock_level=4,
                       params={"range": 260, "sound": "destroy",
                               "statuses": (("stun", 3.0, 0), ("burn", 3.0, 90))}),
        ),
    ),
    "maiden": HeroDef(
        "maiden", "Ледяная дева", "Поддержка, лёд", (130, 200, 235),
        "Замораживает и замедляет врагов, помогает союзникам маной. Ультимейт - ледяное поле.",
        hp=460, mana=360, damage=38, armor=0, speed=270, attack_range=480, attack_interval=0.95,
        ranged=True, hp_per_level=55, mana_per_level=28, damage_per_level=3,
        abilities=(
            AbilityDef("q", "Кристальная нова", 90, 9.0, "nova", (140, 220, 255),
                       "Взрыв льда в точке курсора: 120 урона и замедление 50%.",
                       params={"at_point": True, "range": 650, "radius": 230, "damage": 120,
                               "sound": "ice", "statuses": (("slow", 3.5, 0.5),)}),
            AbilityDef("w", "Ледяной плен", 100, 12.0, "target_status", (170, 235, 255),
                       "Сковывает цель на 2.5 с и замедляет.",
                       params={"range": 620, "damage": 60, "sound": "ice",
                               "statuses": (("root", 2.5, 0), ("slow", 3.0, 0.3))}),
            AbilityDef("e", "Аура маны", 40, 20.0, "self_buff", (110, 150, 255),
                       "10 с: +14 маны/с вам и союзным героям рядом.",
                       params={"ally_radius": 700, "statuses": (("mana_regen", 10.0, 14),)}),
            AbilityDef("r", "Ледяное поле", 200, 70.0, "channel_field", (170, 235, 255),
                       "6 с ледяной шторм: удары по случайным точкам, героиня стоит на месте.",
                       unlock_level=4,
                       params={"duration": 6.0, "radius": 400, "interval": 0.3,
                               "strike_radius": 100, "damage": 70, "slow": 0.45,
                               "sound": "ice"}),
        ),
    ),
    "juggernaut": HeroDef(
        "juggernaut", "Джаггернаут", "Керри, клинки", (200, 120, 60),
        "Боец ближнего боя с критами (25%, x2.2). Вихрь клинков даёт иммунитет к магии.",
        hp=640, mana=220, damage=62, armor=3, speed=290, attack_range=6, attack_interval=0.85,
        ranged=False, hp_per_level=70, mana_per_level=14, damage_per_level=6,
        passives={"crit_chance": 0.25, "crit_mult": 2.2},
        abilities=(
            AbilityDef("q", "Вихрь клинков", 60, 16.0, "self_buff", (220, 220, 240),
                       "4 с вращение: 95 урона/с вокруг, иммунитет к магии.",
                       params={"statuses": (
                           ("aura", 4.0, 95, {"radius": 160, "slow": 0.0, "style": "blades",
                                              "color": (220, 220, 240)}),
                           ("immune", 4.0, 0), ("haste", 4.0, 0.15))}),
            AbilityDef("w", "Целебный тотем", 80, 30.0, "summon", (110, 230, 140),
                       "Ставит тотем на 10 с: лечит союзников рядом на 6% HP/с.",
                       params={"range": 500, "count": 1, "unit": {
                           "hp": 260, "damage": 0, "speed": 0, "duration": 10.0, "radius": 16,
                           "color": (110, 230, 140), "heal_ratio": 0.06, "heal_radius": 320}}),
            AbilityDef("e", "Рывок", 40, 9.0, "blink", (255, 200, 120),
                       "Быстрый рывок к курсору на 330.", params={"distance": 330}),
            AbilityDef("r", "Омнислэш", 120, 55.0, "omnislash", (255, 255, 255),
                       "Прыжки между врагами: 7 ударов по 120, пока вы неуязвимы.",
                       unlock_level=4,
                       params={"radius": 520, "hits": 7, "interval": 0.2, "damage": 120}),
        ),
    ),
    "zeus": HeroDef(
        "zeus", "Зевс", "Маг, молнии", (90, 130, 230),
        "Бьёт молниями по цепочке и с неба. Ультимейт ранит всех героев врага на карте.",
        hp=440, mana=380, damage=36, armor=0, speed=275, attack_range=480, attack_interval=1.0,
        ranged=True, hp_per_level=50, mana_per_level=30, damage_per_level=3,
        abilities=(
            AbilityDef("q", "Дуга молний", 70, 6.0, "chain", (150, 200, 255),
                       "Молния прыгает по 5 врагам, нанося 90 урона.",
                       params={"range": 600, "bounces": 5, "bounce_range": 360, "damage": 90,
                               "falloff": 0.9, "sound": "zap"}),
            AbilityDef("w", "Молния", 90, 9.0, "delayed_strike", (200, 225, 255),
                       "Удар с неба в точку курсора: 160 урона и оглушение 0.9 с.",
                       params={"range": 900, "delay": 0.3, "radius": 100, "damage": 160,
                               "pillar": True, "sound": "zap",
                               "statuses": (("stun", 0.9, 0),)}),
            AbilityDef("e", "Разряд", 70, 12.0, "nova", (255, 255, 150),
                       "Вспышка вокруг: 95 урона и молчание на 2.5 с.",
                       params={"radius": 210, "damage": 95, "sound": "zap",
                               "statuses": (("silence", 2.5, 0),)}),
            AbilityDef("r", "Гнев Громовержца", 250, 80.0, "global_strike", (230, 240, 255),
                       "300 урона всем героям врага на всей карте.", unlock_level=4,
                       params={"damage": 300, "sound": "zap"}),
        ),
    ),
    "sniper": HeroDef(
        "sniper", "Снайпер", "Керри, дальний бой", (170, 140, 90),
        "Стреляет дальше всех, с шансом 35% оглушает хэдшотом. Ультимейт бьёт по цели издалека.",
        hp=410, mana=190, damage=56, armor=0, speed=255, attack_range=700, attack_interval=1.0,
        ranged=True, hp_per_level=48, mana_per_level=18, damage_per_level=5,
        passives={"headshot_chance": 0.35, "headshot_damage": 45, "headshot_stun": 0.4},
        abilities=(
            AbilityDef("q", "Шрапнель", 70, 11.0, "zone", (255, 210, 120),
                       "Градом осколков накрывает область на 6 с: урон и замедление.",
                       params={"range": 950, "radius": 230, "duration": 6.0, "dps": 45,
                               "slow": 0.35, "sound": "nova"}),
            AbilityDef("w", "Прицел", 40, 20.0, "self_buff", (255, 230, 150),
                       "7 с: дальность атаки +260 и скорость атаки +40%.",
                       params={"statuses": (("range", 7.0, 260), ("attack_speed", 7.0, 0.4))}),
            AbilityDef("e", "Отскок", 40, 10.0, "blink", (200, 200, 160),
                       "Рывок к курсору на 300.", params={"distance": 300}),
            AbilityDef("r", "Убийственный выстрел", 150, 40.0, "locked_strike", (255, 80, 80),
                       "Через 1.8 с бьёт выбранного героя за 420 урона и оглушает.",
                       unlock_level=4,
                       params={"range": 1500, "delay": 1.8, "damage": 420,
                               "statuses": (("stun", 0.6, 0),)}),
        ),
    ),
    "shadow_fiend": HeroDef(
        "shadow_fiend", "Шадоу Финд", "Керри, души", (60, 40, 50),
        "Собирает души убитых: каждая даёт +1 к урону. Три теневых взрыва перед собой "
        "и Реквием душ - волна, которая сильнее с каждой душой.",
        hp=520, mana=270, damage=50, armor=1, speed=285, attack_range=420, attack_interval=0.9,
        ranged=True, hp_per_level=60, mana_per_level=20, damage_per_level=5,
        passives={"souls": 1.0, "soul_cap": 150},
        abilities=(
            AbilityDef("q", "Тень ближняя", 40, 3.5, "raze", (255, 90, 50),
                       "Взрыв тьмы в 200 перед героем: 80 урона. Повторные попадания "
                       "копят метки (+50 урона за метку).",
                       params={"distance": 200, "radius": 105, "delay": 0.45, "damage": 80,
                               "stack_bonus": 50}),
            AbilityDef("w", "Тень средняя", 40, 3.5, "raze", (255, 90, 50),
                       "То же, но в 450 перед героем.",
                       params={"distance": 450, "radius": 105, "delay": 0.45, "damage": 80,
                               "stack_bonus": 50}),
            AbilityDef("e", "Тень дальняя", 40, 3.5, "raze", (255, 90, 50),
                       "То же, но в 700 перед героем.",
                       params={"distance": 700, "radius": 105, "delay": 0.45, "damage": 80,
                               "stack_bonus": 50}),
            AbilityDef("r", "Реквием душ", 150, 60.0, "requiem", (220, 30, 40),
                       "Волна душ во все стороны: 140 урона + 3 за каждую душу, замедление.",
                       unlock_level=4,
                       params={"radius": 480, "damage": 140, "soul_damage": 3, "lines": 16,
                               "slow": 0.5}),
        ),
    ),
}
HERO_ORDER = ("invoker", "pudge", "maiden", "juggernaut", "zeus", "sniper", "shadow_fiend")


def make_hero_image(hero_def, team, scale=1):
    """Модель героя (рисуется в sprites.py)."""
    return hero_sprite(hero_def.key, team, scale)
