import pygame
from assets import get_font


def draw_frame(screen, rect, bg_color=(50, 40, 60), border_color=(180, 150, 80)):
    pygame.draw.rect(screen, (15, 12, 20), rect.inflate(8, 8), border_radius=10)
    pygame.draw.rect(screen, border_color, rect.inflate(4, 4), border_radius=8)
    pygame.draw.rect(screen, bg_color, rect, border_radius=6)
    pygame.draw.rect(screen, (255, 255, 255), rect.inflate(-6, -6), 1, border_radius=4)


class Button:
    def __init__(self, rect, text, callback, font_size=28):
        self.rect = pygame.Rect(rect)
        self.text = text
        self.callback = callback
        self.font = get_font(font_size, bold=True)
        self.hovered = False

    def handle_event(self, event):
        if event.type == pygame.MOUSEMOTION:
            self.hovered = self.rect.collidepoint(event.pos)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos):
                self.callback()
                return True
        return False

    def draw(self, screen):
        if self.hovered:
            bg = (80, 60, 90)
            border = (240, 200, 100)
        else:
            bg = (50, 40, 60)
            border = (180, 150, 80)
        draw_frame(screen, self.rect, bg, border)
        text_surf = self.font.render(self.text, True, (245, 230, 200))
        text_rect = text_surf.get_rect(center=self.rect.center)
        screen.blit(text_surf, text_rect)


class Slider:
    def __init__(self, x, y, w, value, label):
        self.x = x
        self.y = y
        self.w = w
        self.value = value
        self.label = label
        self.dragging = False

    @property
    def rect(self):
        return pygame.Rect(self.x, self.y, self.w, 16)

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.inflate(0, 20).collidepoint(event.pos):
                self.dragging = True
                self._update(event.pos[0])
                return True
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            if self.dragging:
                self.dragging = False
                return True
        elif event.type == pygame.MOUSEMOTION and self.dragging:
            self._update(event.pos[0])
            return True
        return False

    def _update(self, mx):
        rel = (mx - self.x) / self.w
        self.value = max(0.0, min(1.0, rel))

    def draw(self, screen):
        font = get_font(22)
        label_surf = font.render(f"{self.label}: {int(self.value * 100)}%", True, (245, 230, 200))
        screen.blit(label_surf, (self.x, self.y - 30))
        pygame.draw.rect(screen, (30, 25, 40), self.rect, border_radius=8)
        fill_w = int(self.w * self.value)
        if fill_w > 0:
            pygame.draw.rect(screen, (180, 150, 80), (self.x, self.y, fill_w, 16), border_radius=8)
        hx = self.x + fill_w
        pygame.draw.circle(screen, (240, 230, 210), (hx, self.y + 8), 10)
        pygame.draw.circle(screen, (100, 80, 40), (hx, self.y + 8), 10, 2)


def key_display_name(name):
    if name.startswith("mouse_"):
        return {"mouse_left": "ЛКМ", "mouse_right": "ПКМ", "mouse_middle": "СКМ"}.get(name, name)
    special = {
        "space": "ПРОБЕЛ", "return": "ENTER", "escape": "ESC",
        "tab": "TAB", "shift": "SHIFT", "ctrl": "CTRL", "alt": "ALT",
        "backspace": "BKSP", "delete": "DEL", "insert": "INS",
        "home": "HOME", "end": "END", "pageup": "PGUP", "pagedown": "PGDN",
        "f5": "F5",
    }
    if name in special:
        return special[name]
    return name.upper()


ACTION_NAMES = {
    "up": "Вверх",
    "down": "Вниз",
    "left": "Влево",
    "right": "Вправо",
    "attack": "Атака",
    "block": "Блок",
    "skill1": "Навык 1 (дуга)",
    "skill2": "Навык 2 (крест)",
    "skill3": "Навык 3 (рывок)",
    "save": "Быстрое сохранение",
    "ui_toggle": "Скрыть интерфейс",
}