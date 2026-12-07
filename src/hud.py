"""Интерфейс поверх игрового поля: полоски героя, счёт, способности, миникарта."""
import pygame

import settings as cfg
from map_view import world_to_minimap
from ui import draw_bar, draw_text, draw_tooltip


def _panel(screen, rect, alpha=140):
    """Полупрозрачная тёмная подложка, чтобы текст читался на любом фоне."""
    layer = pygame.Surface(rect.size, pygame.SRCALPHA)
    pygame.draw.rect(layer, (8, 12, 18, alpha), layer.get_rect(), border_radius=cfg.BUTTON_BORDER_RADIUS)
    screen.blit(layer, rect)


def draw_hud(screen, fonts, play):
    """Рисует весь HUD. play - состояние PlayState."""
    world = play.world
    _panel(screen, pygame.Rect(6, 6, 470, 138))
    _panel(screen, pygame.Rect(cfg.WINDOW_WIDTH - 196, 6, 190, 88))
    _panel(screen, pygame.Rect(6, cfg.WINDOW_HEIGHT - 26, 700, 22), 120)
    _draw_hero_bars(screen, fonts, world.hero)
    _draw_ancient_bars(screen, fonts, world)
    draw_notice(screen, fonts, world)
    _draw_stats(screen, fonts, play)
    tooltip = _draw_abilities(screen, fonts, world.hero) or _draw_items(screen, fonts, world.hero, play.shop.is_open)
    _draw_minimap(screen, play)
    if world.hero.dead:
        hero = world.hero
        _panel(screen, pygame.Rect(cfg.WINDOW_CENTER[0] - 330, cfg.WINDOW_CENTER[1] - 34, 660, 100), 170)
        text = f"Вы погибли. Возрождение через {int(hero.respawn_timer) + 1} с"
        draw_text(screen, fonts["normal"], text, cfg.WINDOW_CENTER, cfg.COLOR_ACCENT)
        buyback = f"Выкуп (U): {hero.buyback_cost()} золота"
        color = cfg.COLOR_GOLD if hero.gold >= hero.buyback_cost() else cfg.COLOR_BAR_BACK
        draw_text(screen, fonts["small"], buyback,
                  (cfg.WINDOW_CENTER[0], cfg.WINDOW_CENTER[1] + cfg.HUD_MARGIN * 2), color)
    hint = fonts["tiny"].render(
        "ПКМ идти/атаковать | Q W E R D F умения | 1-6 предметы | B магазин | P пауза | F11 экран",
        True, cfg.COLOR_TEXT)
    screen.blit(hint, (cfg.HUD_MARGIN, cfg.WINDOW_HEIGHT - 24))
    if tooltip is not None:
        draw_tooltip(screen, fonts, *tooltip)


def _draw_hero_bars(screen, fonts, hero):
    width, height = cfg.HP_BAR_SIZE
    x = y = cfg.HUD_MARGIN
    hp_bar = pygame.Rect(x, y, width, height)
    draw_bar(screen, hp_bar, hero.hp / hero.max_hp, cfg.COLOR_HP)
    draw_text(screen, fonts["small"], f"{max(0, int(hero.hp))} / {hero.max_hp}", hp_bar.center)

    mana_bar = pygame.Rect(x, hp_bar.bottom + cfg.BAR_GAP, width, cfg.MANA_BAR_HEIGHT)
    draw_bar(screen, mana_bar, hero.mana / hero.max_mana, cfg.COLOR_MANA)
    draw_text(screen, fonts["small"], f"{int(hero.mana)} / {hero.max_mana}", mana_bar.center)

    xp_bar = pygame.Rect(x, mana_bar.bottom + cfg.BAR_GAP, width, cfg.XP_BAR_HEIGHT)
    draw_bar(screen, xp_bar, hero.xp / hero.xp_needed, cfg.COLOR_XP)
    label = f"{hero.hero_def.name}  Ур. {hero.level}"
    if hero.hero_def.passives.get("souls"):
        label += f"  Души: {hero.souls}"
    if hero.has_aegis:
        label += "  Эгида"
    level_text = fonts["small"].render(label, True, cfg.COLOR_ACCENT)
    screen.blit(level_text, (x, xp_bar.bottom + cfg.BAR_GAP))
    gold_text = fonts["small"].render(
        f"Золото: {int(hero.gold)}   Убийств: {hero.kills}   Смертей: {hero.deaths}",
        True, cfg.COLOR_GOLD)
    screen.blit(gold_text, (x, xp_bar.bottom + cfg.BAR_GAP + level_text.get_height() + 2))


def _draw_ancient_bars(screen, fonts, world):
    width, height = cfg.ANCIENT_BAR_SIZE
    center_x = cfg.WINDOW_WIDTH // 2 + cfg.ANCIENT_BAR_SHIFT
    left = pygame.Rect(center_x - cfg.ANCIENT_BAR_GAP // 2 - width, cfg.HUD_MARGIN, width, height)
    right = pygame.Rect(center_x + cfg.ANCIENT_BAR_GAP // 2, cfg.HUD_MARGIN, width, height)
    for team, rect in ((cfg.TEAM_RADIANT, left), (cfg.TEAM_DIRE, right)):
        ancient = world.ancients[team]
        draw_bar(screen, rect, ancient.hp / ancient.max_hp, cfg.TEAM_COLOR[team])
        label = "защищён" if ancient.invulnerable else str(int(ancient.hp))
        draw_text(screen, fonts["small"], f"{cfg.TEAM_NAME[team]}: {label}", rect.center)


def _draw_stats(screen, fonts, play):
    world = play.world
    minutes, seconds = divmod(int(world.elapsed), 60)
    lines = (
        f"Очки: {world.score}",
        f"Рекорд: {max(play.game.high_score, world.score)}",
        f"Время: {minutes:02d}:{seconds:02d}",
    )
    y = cfg.HUD_MARGIN
    for line in lines:
        image = fonts["small"].render(line, True, cfg.COLOR_TEXT)
        screen.blit(image, (cfg.WINDOW_WIDTH - image.get_width() - cfg.HUD_MARGIN, y))
        y += image.get_height() + 2


def _dim(color, factor=0.45):
    return tuple(int(channel * factor) for channel in color)


def _draw_abilities(screen, fonts, hero):
    """Иконки способностей (с подсказкой при наведении). Возвращает подсказку или None."""
    size = cfg.ABILITY_ICON_SIZE
    gap = cfg.ABILITY_ICON_GAP
    abilities = list(hero.abilities.items())
    total_width = len(abilities) * size + (len(abilities) - 1) * gap
    x = (cfg.WINDOW_WIDTH - total_width) // 2
    y = cfg.WINDOW_HEIGHT - size - cfg.HUD_MARGIN - 18
    mouse = pygame.mouse.get_pos()
    tooltip = None
    if hero.orbs or hero.hero_def.key == "invoker":
        _draw_orb_slots(screen, hero, (cfg.WINDOW_WIDTH // 2, y - cfg.HUD_MARGIN - 4))
    for key, ability in abilities:
        defn = ability.defn
        rect = pygame.Rect(x, y, size, size)
        locked = hero.level < ability.unlock_level
        if locked:
            color = cfg.COLOR_LOCKED
        elif hero.mana < defn.mana:
            color = _dim(defn.color, 0.3)
        else:
            color = _dim(defn.color)
        pygame.draw.rect(screen, color, rect, border_radius=cfg.BUTTON_BORDER_RADIUS)
        pygame.draw.rect(screen, defn.color, rect, 2, border_radius=cfg.BUTTON_BORDER_RADIUS)
        screen.blit(fonts["tiny"].render(key.upper(), True, cfg.COLOR_ACCENT),
                    (rect.x + cfg.BAR_GAP, rect.y + 2))
        draw_text(screen, fonts["tiny"], defn.name[:8], rect.center)
        if locked:
            draw_text(screen, fonts["tiny"], f"Ур.{ability.unlock_level}",
                      (rect.centerx, rect.bottom - cfg.BAR_GAP * 2), cfg.COLOR_ACCENT)
        else:
            if defn.mana:
                draw_text(screen, fonts["tiny"], str(defn.mana),
                          (rect.centerx, rect.bottom - cfg.BAR_GAP * 2), cfg.COLOR_MANA)
            if not ability.ready:
                cover = pygame.Rect(rect.x, rect.y, rect.width, int(rect.height * ability.ratio))
                pygame.draw.rect(screen, cfg.COLOR_COOLDOWN, cover)
                draw_text(screen, fonts["normal"], f"{ability.remaining:.1f}", rect.center)
        if rect.collidepoint(mouse):
            text = f"Мана {defn.mana}, перезарядка {defn.cooldown:g} с. {defn.desc}"
            tooltip = (defn.name, text, rect)
        x += size + gap
    return tooltip


def _draw_orb_slots(screen, hero, center):
    """Три слота для сфер Инвокера: заполненные показывают цвет сферы."""
    for index in range(cfg.ORB_MAX):
        pos = (center[0] + (index - 1) * 30, center[1])
        pygame.draw.circle(screen, cfg.COLOR_ABILITY_BG, pos, 11)
        if index < len(hero.orbs):
            pygame.draw.circle(screen, cfg.ORB_COLORS[hero.orbs[index]], pos, 9)
        pygame.draw.circle(screen, cfg.MINIMAP_BORDER, pos, 11, 1)


def inventory_slot_rects():
    """Прямоугольники шести ячеек инвентаря (две строки по три) - для рисования и кликов."""
    size = cfg.ITEM_SLOT_SIZE
    columns = cfg.HERO_ITEM_SLOTS // 2
    left = cfg.HUD_MARGIN
    top = cfg.WINDOW_HEIGHT - cfg.HUD_MARGIN * 3 - size * 2 - cfg.BAR_GAP - 4
    return [pygame.Rect(left + (i % columns) * (size + cfg.BAR_GAP),
                        top + (i // columns) * (size + cfg.BAR_GAP), size, size)
            for i in range(cfg.HERO_ITEM_SLOTS)]


def _draw_items(screen, fonts, hero, shop_open):
    """Ячейки инвентаря: клавиши 1-6 применяют активные предметы, в магазине ПКМ продаёт."""
    mouse = pygame.mouse.get_pos()
    tooltip = None
    for index, rect in enumerate(inventory_slot_rects()):
        pygame.draw.rect(screen, cfg.COLOR_ABILITY_BG, rect, border_radius=cfg.BAR_GAP)
        border = cfg.MINIMAP_BORDER
        if index < len(hero.items):
            item = hero.items[index]
            border = cfg.ITEM_TIER_COLORS[item.tier]
            draw_text(screen, fonts["tiny"], item.name[:3], rect.center, border)
            remaining = hero.item_cooldowns.get(item.key, 0.0)
            if item.active and remaining > 0:
                cover = pygame.Rect(rect.x, rect.y, rect.width,
                                    int(rect.height * remaining / item.cooldown))
                pygame.draw.rect(screen, cfg.COLOR_COOLDOWN, cover)
            if rect.collidepoint(mouse):
                text = item.description() or "Без особых свойств"
                if shop_open:
                    text += f" ПКМ - продать за {int(item.cost * cfg.SELL_RATIO)} золота."
                tooltip = (item.name, text, rect)
        pygame.draw.rect(screen, border, rect, 1, border_radius=cfg.BAR_GAP)
        screen.blit(fonts["tiny"].render(str(index + 1), True, cfg.COLOR_ACCENT),
                    (rect.x + 3, rect.y + 1))
    return tooltip


def _draw_minimap(screen, play):
    width, height = cfg.MINIMAP_SIZE
    rect = pygame.Rect(0, 0, width, height)
    rect.bottomright = (cfg.WINDOW_WIDTH - cfg.HUD_MARGIN, cfg.WINDOW_HEIGHT - cfg.HUD_MARGIN)
    screen.blit(play.map_view.terrain.minimap, rect)

    for unit in play.world.units:
        if unit.is_hero and unit.dead:
            continue
        size = cfg.MINIMAP_BUILDING_SIZE if unit.is_structure else cfg.MINIMAP_UNIT_SIZE
        color = cfg.COLOR_TEXT if unit is play.world.hero else cfg.TEAM_COLOR[unit.team]
        dot = pygame.Rect(0, 0, size, size)
        dot.center = world_to_minimap(unit.pos, rect)
        pygame.draw.rect(screen, color, dot)
        pygame.draw.rect(screen, cfg.COLOR_BORDER, dot, 1)

    view = pygame.Rect(0, 0, cfg.WINDOW_WIDTH * width // cfg.WORLD_WIDTH,
                       cfg.WINDOW_HEIGHT * height // cfg.WORLD_HEIGHT)
    view.topleft = world_to_minimap(play.camera.offset, rect)
    pygame.draw.rect(screen, cfg.COLOR_TEXT, view, 1)
    pygame.draw.rect(screen, cfg.MINIMAP_BORDER, rect, 2)


def draw_notice(screen, fonts, world):
    """Сообщение сверху экрана (например, смена героя врагом)."""
    text, remaining = world.notice
    if remaining <= 0:
        return
    image = fonts["normal"].render(text, True, cfg.COLOR_ACCENT)
    rect = image.get_rect(midtop=(cfg.WINDOW_WIDTH // 2 + cfg.ANCIENT_BAR_SHIFT, cfg.HUD_MARGIN * 3 + 12))
    back = rect.inflate(cfg.HUD_MARGIN * 2, cfg.BAR_GAP * 2)
    panel = pygame.Surface(back.size, pygame.SRCALPHA)
    pygame.draw.rect(panel, (0, 0, 0, 150), panel.get_rect(), border_radius=cfg.BAR_GAP)
    screen.blit(panel, back)
    screen.blit(image, rect)
