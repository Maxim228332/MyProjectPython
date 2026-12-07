"""Чтение и запись лучшего результата (High Score) в JSON-файл."""
import json

import settings as cfg


def load_high_score():
    """Возвращает сохранённый рекорд или 0, если файла нет или он повреждён."""
    try:
        data = json.loads(cfg.HIGHSCORE_FILE.read_text(encoding="utf-8"))
        return int(data["high_score"])
    except (OSError, ValueError, KeyError, TypeError):
        return 0


def save_high_score(score):
    """Записывает рекорд на диск (папка data создаётся автоматически)."""
    cfg.DATA_DIR.mkdir(exist_ok=True)
    cfg.HIGHSCORE_FILE.write_text(json.dumps({"high_score": int(score)}), encoding="utf-8")


def load_settings():
    """Читает настройки (громкость, сложность); недостающее берёт из значений по умолчанию."""
    settings = dict(cfg.DEFAULT_SETTINGS)
    try:
        data = json.loads(cfg.SETTINGS_FILE.read_text(encoding="utf-8"))
        for key in ("music", "sfx"):
            settings[key] = min(1.0, max(0.0, float(data[key])))
        if data["difficulty"] in cfg.DIFFICULTIES:
            settings["difficulty"] = data["difficulty"]
        settings["fullscreen"] = bool(data.get("fullscreen", False))
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return settings


def save_settings(settings):
    cfg.DATA_DIR.mkdir(exist_ok=True)
    cfg.SETTINGS_FILE.write_text(json.dumps(settings), encoding="utf-8")
