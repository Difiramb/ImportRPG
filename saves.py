import json
import os
import time

SAVE_DIR = "saves"
SLOT_COUNT = 3


def _slot_path(index):
    return os.path.join(SAVE_DIR, f"slot{index + 1}.json")


def ensure_dir():
    try:
        os.makedirs(SAVE_DIR, exist_ok=True)
    except Exception as e:
        print(f"[saves] Ошибка создания папки: {e}")


def list_slots():
    ensure_dir()
    result = []
    for i in range(SLOT_COUNT):
        p = _slot_path(i)
        if os.path.exists(p):
            try:
                with open(p, "r", encoding="utf-8") as f:
                    result.append(json.load(f))
            except Exception as e:
                print(f"[saves] Ошибка чтения слота {i + 1}: {e}")
                result.append(None)
        else:
            result.append(None)
    return result


def load_slot(index):
    p = _slot_path(index)
    if not os.path.exists(p):
        return None
    try:
        with open(p, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        print(f"[saves] Ошибка загрузки: {e}")
        return None


def save_slot(index, data):
    ensure_dir()
    try:
        with open(_slot_path(index), "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return True
    except Exception as e:
        print(f"[saves] Ошибка сохранения: {e}")
        return False


def delete_slot(index):
    p = _slot_path(index)
    try:
        if os.path.exists(p):
            os.remove(p)
    except Exception as e:
        print(f"[saves] Ошибка удаления: {e}")


def default_save(name, appearance):
    clean = (name or "").strip()[:16]
    return {
        "version": 1,
        "name": clean or "Герой",
        "appearance": {
            "hair": list(appearance["hair"]),
            "eyes": list(appearance["eyes"]),
            "clothes": list(appearance["clothes"]),
            "shoes": list(appearance["shoes"]),
        },
        "dead": False,
        "created": time.time(),
        "chapter": "Акт 0 — Пробуждение",
        "progress": 0,
        "act0": {"stage": "intro", "dialogue_index": 0, "completed": False},
        "gold": 0,
        "level": 1,
        "xp": 0,
        "xp_next": 100,
        "hp": 100.0,
        "max_hp": 100.0,
        "focus": 100.0,
        "focus_max": 100.0,
        "stats": {"str": 1, "agi": 1, "spd": 1, "mana": 1, "know": 1, "vit": 1},
        "stat_points": 0,
        "playtime": 0.0,
        "quick_potion": None,   # быстрый слот зелья
    }