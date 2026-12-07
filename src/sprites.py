"""Модели героев, крипов, зданий и предметов окружения. Рисуются кодом при запуске."""
import settings as cfg
from art import Painter, shade

HERO_CANVAS = (76, 76)
SKIN = (238, 200, 165)
GOLD = (236, 190, 70)
_CACHE = {}


def _cached(key, builder):
    if key not in _CACHE:
        _CACHE[key] = builder()
    return _CACHE[key]


def _ground(p, team, rx=17, cx=38, cy=64):
    """Тень и кольцо команды под ногами."""
    p.shadow((cx, cy), rx, rx * 0.32)
    p.ellipse_ring((*cfg.TEAM_COLOR[team], 230), (cx, cy), rx + 3, (rx + 3) * 0.34, 1.6)


# ------------------------------------------------------------------ герои
def _invoker(p, team):
    tc = cfg.TEAM_COLOR[team]
    _ground(p, team)
    p.poly((62, 36, 110), [(26, 32), (50, 32), (57, 63), (19, 63)])           # плащ сзади
    p.poly((122, 84, 196), [(30, 32), (46, 32), (52, 62), (24, 62)])           # роба
    p.poly((156, 118, 226), [(30, 32), (36, 32), (34, 62), (24, 62)], False)   # свет слева
    p.poly((92, 56, 152), [(42, 32), (46, 32), (52, 62), (43, 62)], False)     # тень справа
    p.poly(GOLD, [(36, 32), (40, 32), (41, 62), (35, 62)])                     # золотая полоса
    p.line(GOLD, (24, 61.5), (52, 61.5), 1.6)
    p.rect(GOLD, 29, 46, 18, 3, 1)
    p.ellipse((104, 68, 172), (27, 44), 4, 9)                                  # рукава
    p.ellipse((104, 68, 172), (49, 44), 4, 9)
    p.circle(SKIN, (25, 52), 2.8)
    p.circle(SKIN, (51, 52), 2.8)
    p.circle(tc, (29, 34), 5)                                                  # наплечники
    p.circle(tc, (47, 34), 5)
    p.circle(cfg.TEAM_LIGHT_COLOR[team], (27.5, 32.5), 1.6, False)
    p.circle(cfg.TEAM_LIGHT_COLOR[team], (45.5, 32.5), 1.6, False)
    p.circle((96, 60, 164), (38, 24), 12.5)                                    # капюшон
    p.circle((250, 224, 190), (38, 25), 8.6)
    p.poly((238, 238, 250), [(31, 28), (45, 28), (43, 37), (38, 40), (33, 37)])  # борода
    p.poly((238, 238, 252), [(29, 19), (33, 10), (38, 17), (43, 10), (47, 19), (38, 15)])
    p.circle((110, 235, 255), (34.5, 24), 1.7, False)
    p.circle((110, 235, 255), (41.5, 24), 1.7, False)
    p.glow((110, 235, 255), (38, 24), 9, 60)


def _pudge(p, team):
    tc = cfg.TEAM_COLOR[team]
    _ground(p, team, 21)
    p.ellipse((70, 58, 62), (30, 60), 5, 6)                                    # ноги
    p.ellipse((70, 58, 62), (46, 60), 5, 6)
    p.ellipse((118, 138, 96), (38, 44), 20, 19)                                # тело
    p.ellipse((146, 164, 118), (35, 41), 14, 13, False)                        # свет
    p.ellipse((176, 190, 150), (38, 47), 11, 9)                                # живот
    for x in (32, 38, 44):
        p.line((90, 56, 60), (x, 41), (x + 1, 52), 1.1)                        # швы
    p.ellipse((150, 40, 40), (30, 36), 4, 3, False)                            # кровь
    p.ellipse((150, 40, 40), (46, 52), 5, 3, False)
    p.poly(tc, [(28, 48), (48, 48), (46, 62), (30, 62)])                       # фартук
    p.line(shade(tc, 0.7), (38, 48), (38, 62), 1)
    p.ellipse((106, 126, 86), (16, 42), 5, 9)                                  # руки
    p.ellipse((106, 126, 86), (60, 42), 5, 9)
    p.circle((190, 205, 160), (14, 52), 3.4)
    p.circle((190, 205, 160), (62, 52), 3.4)
    p.rect((96, 66, 46), 11, 40, 4, 14, 1)                                     # рукоять тесака
    p.poly((200, 205, 215), [(2, 22), (9, 18), (13, 40), (8, 42), (3, 34)])    # лезвие тесака
    p.poly((226, 230, 240), [(3, 23), (8, 20), (9, 30), (5, 30)], False)
    p.lines((170, 175, 185), [(60, 38), (68, 30), (70, 20), (64, 14), (58, 18)], 2.4)  # крюк
    p.circle((120, 125, 135), (58, 19), 1.8, False)
    p.circle((122, 142, 100), (38, 25), 8.5)                                   # голова
    p.poly((60, 50, 44), [(31, 19), (34, 13), (38, 18), (42, 12), (46, 19)])
    p.circle((255, 230, 90), (34.5, 25), 1.6, False)
    p.circle((255, 230, 90), (41.5, 25), 1.6, False)
    p.line((70, 40, 36), (33, 30), (43, 30), 1.2)
    p.circle(tc, (21, 36), 4.5)                                                # наплечник
    p.line(tc, (22, 36), (50, 52), 2.6)                                        # лямка


def _maiden(p, team):
    tc = cfg.TEAM_COLOR[team]
    _ground(p, team)
    p.ellipse((255, 232, 150), (38, 38), 12, 22)                               # волосы сзади
    p.poly((120, 190, 240), [(32, 32), (44, 32), (54, 63), (22, 63)])          # платье
    p.poly((160, 215, 255), [(32, 32), (38, 32), (36, 63), (22, 63)], False)
    p.poly((80, 140, 210), [(42, 32), (44, 32), (54, 63), (44, 63)], False)
    p.poly(tc, [(33, 44), (43, 44), (44, 49), (32, 49)])                       # пояс
    p.poly((250, 252, 255), [(22, 61), (54, 61), (55, 65), (21, 65)])          # мех по подолу
    p.ellipse((250, 252, 255), (38, 33), 9, 4)                                 # меховой воротник
    p.ellipse((120, 190, 240), (29, 42), 3.4, 8)
    p.ellipse((120, 190, 240), (47, 42), 3.4, 8)
    p.circle(SKIN, (28, 50), 2.6)
    p.circle(SKIN, (48, 50), 2.6)
    p.circle(SKIN, (38, 25), 8)
    p.poly((255, 232, 150), [(29, 22), (33, 14), (38, 17), (43, 14), (47, 22), (44, 19), (38, 20), (32, 19)])
    p.circle((70, 120, 200), (35, 25), 1.5, False)
    p.circle((70, 120, 200), (41, 25), 1.5, False)
    p.line((235, 110, 130), (36, 30), (40, 30), 1.1)
    p.poly((200, 240, 255), [(38, 13), (41, 17), (35, 17)])                    # диадема
    p.line((150, 110, 70), (58, 20), (58, 63), 2.2)                            # посох
    p.glow((150, 230, 255), (58, 14), 10, 120)
    p.poly((190, 245, 255), [(58, 5), (63, 14), (58, 23), (53, 14)])
    p.poly((235, 252, 255), [(58, 6), (60, 14), (58, 18), (56, 14)], False)


def _juggernaut(p, team):
    tc = cfg.TEAM_COLOR[team]
    _ground(p, team, 18)
    p.poly((140, 50, 40), [(28, 46), (48, 46), (52, 63), (24, 63)])            # хакама
    p.poly((176, 76, 50), [(28, 46), (38, 46), (36, 63), (24, 63)], False)
    p.rect((210, 120, 60), 28, 30, 20, 18, 4)                                  # торс
    p.rect((236, 150, 80), 29, 31, 8, 16, 3, False)
    p.poly(tc, [(28, 42), (48, 42), (47, 46), (29, 46)])                       # пояс
    p.circle((226, 140, 70), (26, 34), 7)                                      # наплечники
    p.circle((226, 140, 70), (50, 34), 7)
    p.ring(tc, (26, 34), 5, 1.4)
    p.ring(tc, (50, 34), 5, 1.4)
    p.ellipse((160, 70, 50), (21, 46), 3.4, 8)
    p.ellipse((160, 70, 50), (55, 46), 3.4, 8)
    p.circle(SKIN, (20, 54), 2.8)
    p.circle(SKIN, (56, 54), 2.8)
    p.poly((120, 30, 30), [(46, 20), (58, 22), (54, 34), (50, 28)])            # хвост
    p.circle((245, 230, 200), (38, 22), 9.5)                                   # маска
    p.circle((220, 205, 170), (38, 24), 7, False)
    p.line((170, 40, 40), (32, 17), (44, 17), 1.4)
    p.line((50, 30, 30), (32, 22), (36, 23), 1.6)
    p.line((50, 30, 30), (44, 22), (40, 23), 1.6)
    p.line((170, 40, 40), (38, 25), (38, 30), 1.2)
    p.poly((200, 60, 50), [(30, 15), (34, 8), (38, 13), (42, 8), (46, 15)])    # гребень
    p.poly((226, 232, 242), [(64, 8), (66, 10), (50, 50), (47, 49)])           # катана
    p.line((240, 246, 255), (64, 9), (49, 49), 0.9)
    p.rect((90, 50, 40), 44, 46, 8, 3, 1)
    p.rect(GOLD, 44, 45, 8, 1.6, 0, False)


def _zeus(p, team):
    tc = cfg.TEAM_COLOR[team]
    _ground(p, team, 19)
    for cx, cy, r in ((26, 62, 7), (50, 62, 7), (38, 64, 9)):                  # облако
        p.circle((235, 240, 252), (cx, cy), r, False)
    p.poly((70, 100, 200), [(26, 32), (50, 32), (56, 62), (20, 62)])           # плащ
    p.poly((240, 244, 255), [(30, 32), (46, 32), (50, 62), (26, 62)])          # тога
    p.poly((200, 214, 240), [(40, 32), (46, 32), (50, 62), (42, 62)], False)
    p.poly(tc, [(28, 32), (34, 32), (48, 56), (42, 56)])                       # перевязь
    p.rect(GOLD, 29, 46, 18, 3, 1)
    p.ellipse((240, 244, 255), (27, 42), 3.6, 8)
    p.ellipse((240, 244, 255), (49, 42), 3.6, 8)
    p.circle(SKIN, (25, 50), 2.8)
    p.circle(SKIN, (51, 50), 2.8)
    p.circle(SKIN, (38, 25), 8.4)
    p.poly((246, 246, 252), [(30, 27), (46, 27), (44, 40), (38, 44), (32, 40)])  # борода
    p.poly((246, 246, 252), [(29, 21), (33, 12), (38, 16), (43, 12), (47, 21), (38, 17)])
    for i in range(5):                                                         # лавры
        p.circle(GOLD, (29 + i * 4.5, 17 - (1.5 if 0 < i < 4 else 0)), 1.6, False)
    p.circle((70, 130, 220), (34.5, 24), 1.5, False)
    p.circle((70, 130, 220), (41.5, 24), 1.5, False)
    p.glow((255, 240, 130), (59, 38), 11, 130)
    p.poly((255, 232, 90), [(58, 20), (63, 20), (60, 34), (66, 34), (56, 56), (59, 40), (54, 40)])
    p.poly((255, 252, 200), [(58, 22), (60, 22), (58, 34), (60, 34), (57, 48)], False)


def _sniper(p, team):
    tc = cfg.TEAM_COLOR[team]
    _ground(p, team, 16)
    p.ellipse((70, 50, 36), (31, 62), 5, 4)                                    # сапоги
    p.ellipse((70, 50, 36), (45, 62), 5, 4)
    p.ellipse((150, 100, 60), (38, 47), 15, 17)                                # куртка
    p.ellipse((184, 130, 76), (34, 43), 10, 11, False)
    p.rect((90, 62, 40), 24, 50, 28, 4, 1)                                     # ремень
    p.rect(GOLD, 35, 49, 6, 6, 1)
    p.poly(tc, [(28, 32), (48, 32), (46, 38), (30, 38)])                       # шарф
    p.ellipse((150, 100, 60), (23, 46), 4, 8)
    p.ellipse((150, 100, 60), (53, 46), 4, 8)
    p.circle(SKIN, (22, 54), 2.8)
    p.circle(SKIN, (52, 52), 2.8)
    p.rect((60, 60, 70), 8, 46, 56, 5, 2)                                      # винтовка
    p.rect((120, 100, 70), 8, 47, 18, 3, 1, False)
    p.rect((50, 52, 60), 28, 40, 18, 4, 2)                                     # прицел
    p.circle((140, 200, 255), (47, 42), 1.8, False)
    p.circle(SKIN, (38, 28), 7.6)
    p.poly((226, 150, 70), [(31, 31), (45, 31), (43, 41), (38, 43), (33, 41)])  # борода
    p.circle((60, 70, 80), (34, 28), 3.4)                                      # очки
    p.circle((60, 70, 80), (42, 28), 3.4)
    p.circle((150, 215, 255), (34, 28), 2, False)
    p.circle((150, 215, 255), (42, 28), 2, False)
    p.line((40, 40, 46), (37, 28), (39, 28), 1.4)
    p.ellipse((120, 84, 50), (38, 20), 17, 5)                                  # шляпа
    p.poly((140, 96, 56), [(26, 20), (50, 20), (46, 8), (30, 8)])
    p.rect(tc, 28, 15, 20, 3, 0, False)


def _shadow_fiend(p, team):
    tc = cfg.TEAM_COLOR[team]
    _ground(p, team, 18)
    p.glow((255, 90, 30), (38, 36), 32, 70)
    p.poly((200, 60, 20), [(30, 34), (4, 14), (10, 30), (2, 40), (14, 44), (28, 50)])   # крылья из пламени
    p.poly((200, 60, 20), [(46, 34), (72, 14), (66, 30), (74, 40), (62, 44), (48, 50)])
    p.poly((255, 150, 40), [(30, 36), (12, 20), (16, 32), (10, 40), (22, 44), (29, 48)], False)
    p.poly((255, 150, 40), [(46, 36), (64, 20), (60, 32), (66, 40), (54, 44), (47, 48)], False)
    p.poly((255, 220, 90), [(30, 38), (20, 28), (22, 36), (28, 44)], False)
    p.poly((255, 220, 90), [(46, 38), (56, 28), (54, 36), (48, 44)], False)
    p.ellipse((34, 28, 36), (31, 60), 5, 5)                                    # ноги
    p.ellipse((34, 28, 36), (45, 60), 5, 5)
    p.ellipse((44, 36, 46), (38, 44), 11, 17)                                  # тело
    p.ellipse((70, 56, 64), (35, 40), 6, 11, False)
    p.poly(tc, [(30, 30), (46, 30), (44, 36), (32, 36)])                       # шипы-наплечники
    p.poly(shade(tc, 1.2), [(26, 32), (30, 22), (34, 32)])
    p.poly(shade(tc, 1.2), [(42, 32), (46, 22), (50, 32)])
    p.ellipse((44, 36, 46), (29, 42), 3.4, 9)
    p.ellipse((44, 36, 46), (47, 42), 3.4, 9)
    for x in (26, 28, 30):                                                     # когти
        p.line((220, 220, 230), (x, 52), (x - 1, 58), 1.1)
    for x in (46, 48, 50):
        p.line((220, 220, 230), (x, 52), (x + 1, 58), 1.1)
    p.circle((40, 32, 40), (38, 25), 8.8)                                      # голова
    p.poly((255, 200, 60), [(30, 20), (31, 6), (35, 15), (38, 3), (41, 15), (45, 6), (46, 20)])
    p.poly((255, 110, 30), [(32, 20), (33, 11), (36, 17), (38, 8), (40, 17), (43, 11), (44, 20)], False)
    p.circle((255, 60, 40), (34.5, 26), 2.1, False)
    p.circle((255, 60, 40), (41.5, 26), 2.1, False)
    p.glow((255, 70, 40), (38, 26), 7, 90)
    p.line((255, 150, 120), (35, 32), (41, 32), 1.2)


HERO_BUILDERS = {
    "invoker": _invoker, "pudge": _pudge, "maiden": _maiden, "juggernaut": _juggernaut,
    "zeus": _zeus, "sniper": _sniper, "shadow_fiend": _shadow_fiend,
}


def hero_sprite(hero_key, team, scale=1):
    """Модель героя (кэшируется). scale > 1 - для портретов."""
    def build():
        painter = Painter(*HERO_CANVAS, scale=scale)
        HERO_BUILDERS[hero_key](painter, team)
        return painter.finish()
    return _cached(("hero", hero_key, team, scale), build)


# ------------------------------------------------------------------ крипы
RADIANT_ARMOR = (196, 206, 228)
DIRE_ARMOR = (86, 66, 78)


def _melee_creep(p, team):
    dire = team == cfg.TEAM_DIRE
    tc = cfg.TEAM_COLOR[team]
    armor = DIRE_ARMOR if dire else RADIANT_ARMOR
    p.shadow((23, 40), 12, 4)
    p.ellipse((60, 50, 56), (18, 38), 3.4, 4)
    p.ellipse((60, 50, 56), (28, 38), 3.4, 4)
    p.ellipse(armor, (23, 28), 10, 11)                                         # тело
    p.ellipse(shade(armor, 1.2), (20, 25), 5, 6, False)
    p.rect(tc, 14, 31, 18, 3, 1)                                               # пояс
    p.circle(SKIN if not dire else (120, 150, 110), (23, 15), 6.6)             # лицо
    helmet = shade(armor, 0.8)
    p.poly(helmet, [(15, 15), (31, 15), (29, 7), (17, 7)])
    p.rect(tc, 21, 3, 4, 7, 1)                                                 # гребень шлема
    if dire:
        p.poly((200, 190, 180), [(15, 10), (11, 3), (18, 8)])                  # рога
        p.poly((200, 190, 180), [(31, 10), (35, 3), (28, 8)])
    p.circle((255, 235, 120) if not dire else (255, 70, 60), (20.5, 16), 1.1, False)
    p.circle((255, 235, 120) if not dire else (255, 70, 60), (25.5, 16), 1.1, False)
    p.circle(tc, (11, 28), 7)                                                  # щит
    p.circle(shade(tc, 1.35), (11, 28), 3.2, False)
    p.line((215, 220, 230), (35, 34), (37, 14), 2.0)                           # меч
    p.line((250, 252, 255), (36, 33), (37.5, 15), 0.8)


def _ranged_creep(p, team):
    dire = team == cfg.TEAM_DIRE
    tc = cfg.TEAM_COLOR[team]
    robe = (70, 50, 90) if dire else (110, 150, 215)
    p.shadow((23, 40), 11, 3.6)
    p.poly(robe, [(15, 18), (31, 18), (35, 40), (11, 40)])                     # роба
    p.poly(shade(robe, 1.25), [(15, 18), (22, 18), (20, 40), (11, 40)], False)
    p.rect(tc, 15, 28, 16, 3, 1)
    p.circle(shade(robe, 0.8), (23, 14), 8.4)                                  # капюшон
    p.circle((50, 40, 50) if dire else (245, 215, 185), (23, 15), 5.6)
    p.circle((255, 80, 70) if dire else (60, 90, 160), (21, 15), 1.1, False)
    p.circle((255, 80, 70) if dire else (60, 90, 160), (26, 15), 1.1, False)
    p.line((140, 100, 60), (38, 10), (38, 40), 1.8)                            # посох
    p.glow(shade(tc, 1.3), (38, 8), 8, 150)
    p.ball(shade(tc, 1.35), (38, 8), 3.4)


def creep_sprite(team, ranged):
    def build():
        painter = Painter(46, 46)
        (_ranged_creep if ranged else _melee_creep)(painter, team)
        return painter.finish()
    return _cached(("creep", team, ranged), build)


# ------------------------------------------------------------------ здания
def _tower(p, team):
    dire = team == cfg.TEAM_DIRE
    tc = cfg.TEAM_COLOR[team]
    light = cfg.TEAM_LIGHT_COLOR[team]
    stone = (92, 78, 84) if dire else (176, 182, 194)
    p.shadow((50, 122), 34, 10, 110)
    p.poly(shade(stone, 0.8), [(14, 122), (86, 122), (80, 100), (20, 100)])    # основание
    for x in range(22, 80, 12):
        p.line(shade(stone, 0.5), (x, 101), (x - 2, 121), 0.8)
    p.poly(stone, [(24, 104), (76, 104), (68, 52), (32, 52)])                  # ствол
    p.poly(shade(stone, 1.15), [(24, 104), (40, 104), (38, 52), (32, 52)], False)
    p.poly(shade(stone, 0.78), [(62, 104), (76, 104), (68, 52), (62, 52)], False)
    for y in (66, 80, 94):
        p.line(shade(stone, 0.55), (28, y + 4), (72, y + 4), 0.8)
    for y in (62, 84):
        p.rect(shade(tc, 1.4), 45, y, 10, 10, 2)                               # светящиеся окна
        p.glow(light, (50, y + 5), 9, 90)
    p.poly(shade(stone, 0.9), [(24, 56), (76, 56), (80, 46), (20, 46)])        # площадка
    p.rect(shade(stone, 1.1), 22, 40, 56, 8, 2)
    roof = shade(tc, 0.8)
    p.poly(roof, [(22, 40), (78, 40), (50, 6)])                                # крыша
    p.poly(shade(tc, 1.15), [(22, 40), (50, 40), (50, 6)], False)
    if dire:
        for x in (28, 40, 60, 72):                                             # шипы
            p.poly((40, 30, 36), [(x - 3, 42), (x, 30), (x + 3, 42)])
    else:
        p.line(GOLD, (24, 41), (76, 41), 1.6)
    p.glow(light, (50, 6), 16, 150)
    p.poly(light, [(50, 0), (56, 9), (50, 19), (44, 9)])                       # кристалл
    p.poly((255, 255, 255), [(50, 2), (53, 9), (50, 13), (47, 9)], False)
    p.line((90, 70, 50), (78, 44), (78, 24), 1.4)                              # флаг
    p.poly(tc, [(78, 24), (92, 29), (78, 34)])


def tower_sprite(team):
    def build():
        painter = Painter(100, 130, scale=1.3)
        _tower(painter, team)
        return painter.finish()
    return _cached(("tower", team), build)


def _ancient(p, team):
    dire = team == cfg.TEAM_DIRE
    tc = cfg.TEAM_COLOR[team]
    light = cfg.TEAM_LIGHT_COLOR[team]
    stone = (96, 80, 88) if dire else (186, 192, 204)
    p.shadow((85, 168), 66, 17, 120)
    p.ellipse(shade(stone, 0.7), (85, 160), 64, 20)                            # постамент
    p.ellipse(stone, (85, 154), 58, 17)
    p.ellipse(shade(stone, 1.15), (85, 150), 40, 11, False)
    p.ellipse_ring(tc, (85, 152), 48, 13, 2.4)
    p.glow(light, (85, 84), 62, 130)
    # кристалл-трон: грани
    top, left, right, bottom = (85, 8), (46, 66), (124, 66), (85, 150)
    p.poly(shade(tc, 0.7), [top, right, (112, 100), bottom, (85, 142)])
    p.poly(tc, [top, left, (58, 100), bottom, (85, 142)])
    p.poly(shade(tc, 1.3), [top, (85, 142), (96, 72)], False)
    p.poly(light, [top, (70, 70), (80, 58)], False)
    p.line(shade(tc, 0.5), top, (85, 142), 1.0)
    p.line(shade(tc, 0.5), left, right, 1.0)
    if dire:
        for x, y, h in ((40, 118, 34), (52, 128, 26), (118, 118, 34), (106, 128, 26)):
            p.poly((52, 36, 42), [(x - 6, y + 20), (x, y - h), (x + 6, y + 20)])
    else:
        for x, y in ((38, 96), (132, 96), (30, 124), (140, 124)):             # парящие осколки
            p.poly(light, [(x, y - 14), (x + 6, y), (x, y + 14), (x - 6, y)])
    p.circle((255, 255, 255), (85, 84), 5, False)


def ancient_sprite(team):
    def build():
        painter = Painter(170, 180, scale=1.15)
        _ancient(painter, team)
        return painter.finish()
    return _cached(("ancient", team), build)


# ------------------------------------------------------------------ нейтралы и призванные
def _neutral(p):
    fur = (152, 118, 76)
    p.shadow((24, 42), 13, 4)
    p.ellipse(shade(fur, 0.8), (16, 40), 4, 4)
    p.ellipse(shade(fur, 0.8), (32, 40), 4, 4)
    p.ellipse(fur, (24, 29), 14, 13)
    p.ellipse(shade(fur, 1.25), (21, 26), 8, 7, False)
    p.ellipse((206, 178, 130), (24, 35), 8, 5)
    p.poly((230, 220, 200), [(12, 20), (8, 8), (17, 17)])                      # рога
    p.poly((230, 220, 200), [(36, 20), (40, 8), (31, 17)])
    p.circle((255, 255, 240), (19, 24), 4)
    p.circle((255, 255, 240), (29, 24), 4)
    p.circle((190, 40, 30), (19.5, 24.5), 2.2, False)
    p.circle((190, 40, 30), (28.5, 24.5), 2.2, False)
    p.poly((255, 255, 250), [(20, 33), (22, 38), (24, 33)], False)
    p.poly((255, 255, 250), [(24, 33), (26, 38), (28, 33)], False)


def neutral_sprite():
    return _cached(("neutral",), lambda: _finish(Painter(48, 48), _neutral))


def _roshan(p):
    hide = (116, 104, 140)
    p.shadow((60, 108), 40, 11, 120)
    p.ellipse(shade(hide, 0.7), (36, 98), 11, 8)
    p.ellipse(shade(hide, 0.7), (84, 98), 11, 8)
    p.ellipse(hide, (60, 68), 38, 34)                                          # туша
    p.ellipse(shade(hide, 1.25), (48, 58), 22, 18, False)
    p.ellipse((196, 184, 214), (60, 82), 22, 14)
    p.poly(GOLD, [(30, 66), (90, 66), (86, 74), (34, 74)])                     # пояс
    p.ellipse(hide, (20, 70), 9, 18)
    p.ellipse(hide, (100, 70), 9, 18)
    for x in (14, 20, 26):
        p.line((240, 236, 226), (x, 84), (x - 1, 94), 2)
    for x in (94, 100, 106):
        p.line((240, 236, 226), (x, 84), (x + 1, 94), 2)
    p.circle(shade(hide, 1.1), (60, 32), 22)                                   # голова
    p.poly((236, 228, 210), [(40, 24), (28, 4), (46, 16)])                     # рога
    p.poly((236, 228, 210), [(80, 24), (92, 4), (74, 16)])
    p.glow((255, 80, 60), (60, 32), 22, 70)
    for x in (51, 69):
        p.circle((255, 235, 210), (x, 30), 5)
        p.circle((220, 40, 30), (x, 30.5), 2.8, False)
    p.poly((255, 255, 245), [(50, 44), (53, 52), (56, 44)], False)
    p.poly((255, 255, 245), [(64, 44), (67, 52), (70, 44)], False)
    p.line(shade(hide, 0.55), (52, 41), (68, 41), 1.4)


def roshan_sprite():
    return _cached(("roshan",), lambda: _finish(Painter(120, 116), _roshan))


def _spirit(p, color):
    p.shadow((22, 38), 10, 3)
    p.glow(color, (22, 24), 20, 130)
    p.poly(shade(color, 0.9), [(22, 3), (34, 22), (30, 36), (22, 40), (14, 36), (10, 22)])
    p.poly(shade(color, 1.3), [(22, 10), (29, 24), (26, 34), (22, 36), (18, 34), (15, 24)], False)
    p.poly((255, 245, 200), [(22, 20), (26, 28), (22, 34), (18, 28)], False)
    p.circle((40, 20, 20), (18, 24), 2, False)
    p.circle((40, 20, 20), (26, 24), 2, False)


def spirit_sprite(color):
    return _cached(("spirit", color), lambda: _finish(Painter(44, 44), _spirit, color))


def _ward(p, color):
    p.shadow((24, 58), 14, 4)
    p.poly((120, 82, 50), [(15, 56), (33, 56), (30, 18), (18, 18)])            # столб
    p.poly((150, 108, 66), [(15, 56), (22, 56), (21, 18), (18, 18)], False)
    p.rect((100, 66, 40), 13, 14, 22, 6, 2)
    p.rect(shade(color, 0.7), 16, 26, 16, 5, 1)
    p.glow(color, (24, 12), 14, 150)
    p.circle(color, (24, 12), 5)
    p.circle((230, 255, 230), (24, 12), 2, False)
    p.circle((255, 255, 255), (19, 36), 1.6, False)
    p.circle((255, 255, 255), (29, 36), 1.6, False)
    p.line((255, 255, 255), (20, 42), (28, 42), 1.2)


def ward_sprite(color):
    return _cached(("ward", color), lambda: _finish(Painter(48, 64), _ward, color))


def _finish(painter, drawer, *args):
    drawer(painter, *args)
    return painter.finish()


# ------------------------------------------------------------------ лес и камни
def _pine(p, variant):
    greens = ((26, 82, 52), (30, 92, 58), (36, 100, 52))[variant]
    p.shadow((32, 96), 18, 5, 90)
    p.rect((98, 70, 44), 28, 78, 8, 18, 1)
    for top, base_y, half, shade_factor in ((46, 88, 28, 0.85), (26, 66, 24, 1.0), (4, 44, 19, 1.15)):
        color = shade(greens, shade_factor)
        p.poly(color, [(32, top), (32 - half, base_y), (32 + half, base_y)])
        p.poly(shade(color, 1.28), [(32, top), (32 - half, base_y), (32, base_y)], False)
        p.line(shade(color, 0.55), (32 - half, base_y), (32 + half, base_y), 1.0)


def _oak(p, variant):
    greens = ((52, 118, 56), (70, 132, 52), (44, 104, 62))[variant]
    p.shadow((40, 88), 24, 6, 90)
    p.poly((104, 74, 46), [(34, 88), (46, 88), (44, 56), (36, 56)])
    p.line((70, 50, 30), (40, 70), (28, 56), 2.2)
    p.circle(shade(greens, 0.8), (24, 46), 17)
    p.circle(shade(greens, 0.8), (56, 46), 17)
    p.circle(shade(greens, 0.92), (40, 54), 18)
    p.circle(greens, (40, 28), 22)
    p.circle(shade(greens, 1.22), (34, 22), 10, False)
    p.circle(shade(greens, 1.15), (22, 40), 6, False)


def _bush(p, variant):
    greens = (56, 128, 62)
    p.shadow((22, 26), 15, 4, 80)
    p.circle(shade(greens, 0.85), (13, 17), 9)
    p.circle(shade(greens, 0.95), (31, 17), 9)
    p.circle(greens, (22, 13), 10)
    p.circle(shade(greens, 1.25), (19, 9), 4, False)
    if variant:
        for x, y in ((14, 16), (26, 11), (30, 19)):
            p.circle((220, 60, 70), (x, y), 1.8, False)


def _rock(p, variant):
    gray = (128, 132, 140)
    p.shadow((24, 28), 17, 4, 90)
    p.poly(shade(gray, 0.85), [(4, 26), (10, 12), (22, 6), (36, 10), (44, 26)])
    p.poly(shade(gray, 1.2), [(10, 12), (22, 6), (24, 18), (14, 22)], False)
    p.poly(shade(gray, 0.65), [(30, 12), (36, 10), (44, 26), (28, 26)], False)
    if variant:
        p.poly(gray, [(28, 24), (34, 16), (42, 20), (46, 28), (30, 28)])


PROP_BUILDERS = {
    "pine": (_pine, (64, 100)), "oak": (_oak, (80, 94)),
    "bush": (_bush, (44, 30)), "rock": (_rock, (48, 32)),
}
PROP_SCALES = {0: 0.9, 1: 1.1, 2: 1.35}


def prop_sprite(kind, variant=0):
    """Картинка дерева, куста или камня. Возвращает (картинка, высота над точкой привязки)."""
    def build():
        drawer, size = PROP_BUILDERS[kind]
        scale = PROP_SCALES[variant % 3] if kind in ("pine", "oak") else 1.0
        painter = Painter(*size, scale=scale)
        drawer(painter, variant % 3)
        return painter.finish()
    return _cached(("prop", kind, variant % 3), build)
