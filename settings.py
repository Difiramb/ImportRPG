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
}


class Settings:
    def __init__(self):
        self.music_volume = 0.5
        self.sound_volume = 0.5
        self.fullscreen = True
        self.keybinds = dict(DEFAULT_KEYBINDS)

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
            except Exception as e:
                print(f"Settings load error: {e}")
        return self

    def save(self):
        try:
            with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
                json.dump({
                    "music_volume": self.music_volume,
                    "sound_volume": self.sound_volume,
                    "fullscreen": self.fullscreen,
                    "keybinds": self.keybinds,
                }, f, indent=2, ensure_ascii=False)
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