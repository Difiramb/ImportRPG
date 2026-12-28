import json
import os
import pygame

SETTINGS_FILE = "settings.json"

DEFAULT_KEYBINDS = {
    "up": "w",
    "down": "s",
    "left": "a",
    "right": "d",
    "attack": "mouse_right",
    "skill1": "c",
    "skill2": "v",
    "skill3": "b",
    "save": "f5",
    "ui_toggle": "tab",
    "roll": "space",
    "sprint": "left shift",
    "toggle_mode": "left ctrl",
    "quick_weapon": "q",
    "quick_potion": "e",
}

# --- Конфигурация выносливости ---
STAMINA_MAX = 100.0
STAMINA_REGEN = 20.0               # обычный реген в секунду
STAMINA_EXHAUSTED_REGEN_MULT = 0.33  # реген в 3 раза медленнее при истощении
STAMINA_EXHAUSTION_THRESHOLD = 20.0  # порог, ниже которого включается истощение
SPRINT_COST = 15.0                 # расход выносливости в секунду при спринте
ROLL_COST = 20.0                   # стоимость кувырка
ROLL_DISTANCE = 200.0
ROLL_SPEED = 600.0
ROLL_DURATION = 0.3


class Settings:
    def __init__(self):
        self.music_volume = 0.5
        self.sound_volume = 0.5
        self.fullscreen = True
        self.keybinds = dict(DEFAULT_KEYBINDS)

        # --- Параметры выносливости из конфига ---
        self.stamina_max = STAMINA_MAX
        self.stamina_regen = STAMINA_REGEN
        self.stamina_exhausted_regen_mult = STAMINA_EXHAUSTED_REGEN_MULT
        self.stamina_exhaustion_threshold = STAMINA_EXHAUSTION_THRESHOLD
        self.sprint_cost = SPRINT_COST
        self.roll_cost = ROLL_COST
        self.roll_distance = ROLL_DISTANCE
        self.roll_speed = ROLL_SPEED
        self.roll_duration = ROLL_DURATION

    def load(self):
        if os.path.exists(SETTINGS_FILE):
            try:
                with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                self.music_volume = float(data.get("music_volume", 0.5))
                self.sound_volume = float(data.get("sound_volume", 0.5))
                self.fullscreen = bool(data.get("fullscreen", True))
                kb = data.get("keybinds", {})
                for k in DEFAULT_KEYBINDS:
                    if k in kb and isinstance(kb[k], str):
                        self.keybinds[k] = kb[k]
                # загрузка параметров выносливости, если они есть в файле
                self.stamina_max = float(data.get("stamina_max", STAMINA_MAX))
                self.stamina_regen = float(data.get("stamina_regen", STAMINA_REGEN))
                self.stamina_exhausted_regen_mult = float(
                    data.get("stamina_exhausted_regen_mult", STAMINA_EXHAUSTED_REGEN_MULT)
                )
                self.stamina_exhaustion_threshold = float(
                    data.get("stamina_exhaustion_threshold", STAMINA_EXHAUSTION_THRESHOLD)
                )
                self.sprint_cost = float(data.get("sprint_cost", SPRINT_COST))
                self.roll_cost = float(data.get("roll_cost", ROLL_COST))
                self.roll_distance = float(data.get("roll_distance", ROLL_DISTANCE))
                self.roll_speed = float(data.get("roll_speed", ROLL_SPEED))
                self.roll_duration = float(data.get("roll_duration", ROLL_DURATION))
            except Exception as e:
                print(f"Settings load error: {e}")
        return self

    def save(self):
        try:
            with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
                json.dump(
                    {
                        "music_volume": self.music_volume,
                        "sound_volume": self.sound_volume,
                        "fullscreen": self.fullscreen,
                        "keybinds": self.keybinds,
                        "stamina_max": self.stamina_max,
                        "stamina_regen": self.stamina_regen,
                        "stamina_exhausted_regen_mult": self.stamina_exhausted_regen_mult,
                        "stamina_exhaustion_threshold": self.stamina_exhaustion_threshold,
                        "sprint_cost": self.sprint_cost,
                        "roll_cost": self.roll_cost,
                        "roll_distance": self.roll_distance,
                        "roll_speed": self.roll_speed,
                        "roll_duration": self.roll_duration,
                    },
                    f,
                    indent=2,
                    ensure_ascii=False,
                )
        except Exception as e:
            print(f"Settings save error: {e}")

    def is_held(self, action):
        name = self.keybinds.get(action)
        if not name:
            return False
        if name.startswith("mouse_"):
            idx = {"mouse_left": 0, "mouse_middle": 1, "mouse_right": 2}.get(name, 0)
            pressed = pygame.mouse.get_pressed()
            return bool(pressed[idx]) if idx < len(pressed) else False
        try:
            code = pygame.key.key_code(name)
            return bool(pygame.key.get_pressed()[code])
        except Exception:
            return False