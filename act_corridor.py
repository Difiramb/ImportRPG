import math
import random

import pygame

import saves
from assets import get_font
from game_state import GameState, Player


DEAD_HERO_RULE = 'latest'
MEMORIAL_NAMES = ['Мира', 'Рен', 'Акира', 'Тома', 'Лина', 'Юки', 'Ник', 'Сора']
TORCHES = [('Алый', (240, 80, 80)), ('Золотой', (255, 205, 80)),
           ('Лазурный', (90, 195, 255)), ('Фиолетовый', (190, 120, 255))]
GATE_SEQUENCE = (1, 3, 0, 2)
TORCH_POSITIONS = [(3020, 355), (3160, 355), (3300, 355), (3440, 355)]
CORRIDOR_END = 3500
GATE_X = 3240
FAREWELL = [
    'Дальше мой огонь не сможет сопровождать тебя.',
    'Но ты уже научился сражаться и находить путь в темноте.',
    'Береги себя и помни тех, кто не дошёл до этих ворот. Удачи, друг.',
]


def memorial_names(slots, current_slot=None):
    names = list(MEMORIAL_NAMES)
    dead = [(i, slot) for i, slot in enumerate(slots)
            if i != current_slot and isinstance(slot, dict) and slot.get('dead') and slot.get('name')]
    if dead:
        if DEAD_HERO_RULE == 'latest':
            _, chosen = max(dead, key=lambda pair: (pair[1].get('died_at', 0), pair[1].get('created', 0), pair[0]))
        else:
            _, chosen = random.choice(dead)
        names[len(names) // 2] = str(chosen['name'])[:16]
    return names


class CorridorState(GameState):
    def __init__(self, game, slot_index=None, save_data=None):
        super().__init__(game, slot_index, save_data)
        data = (save_data or {}).get('act0', {})
        self.stage = data.get('stage', 'corridor')
        if self.stage not in ('corridor', 'farewell', 'complete'):
            self.stage = 'corridor'
        self.sequence = list(data.get('gate_sequence_progress', []))
        if self.sequence != list(GATE_SEQUENCE[:len(self.sequence)]):
            self.sequence = []
        self.dialogue_index = min(max(0, int(data.get('farewell_index', 0))), len(FAREWELL) - 1)
        self.gate_open = self.stage in ('farewell', 'complete')
        self.memory_time = 0.0
        self.lit = set()
        names = data.get('memorial_names')
        if not isinstance(names, list) or len(names) != len(MEMORIAL_NAMES):
            names = memorial_names(saves.list_slots(), slot_index)
        self.memories = [{'name': str(name)[:16], 'x': 520 + i * 300,
                          'side': -1 if i % 2 == 0 else 1, 'time': None}
                         for i, name in enumerate(names)]
        pos = data.get('position', [260, 450])
        if isinstance(pos, list) and len(pos) == 2:
            x = float(pos[0])
            if not data.get('corridor_layout_version') and x >= 1850:
                x += 1000
            self.player.x = max(150, min(CORRIDOR_END, x))
            self.player.y = max(330, min(570, float(pos[1])))
        self.camera.follow(self.player.x, self.player.y, self.world['width'], self.world['height'])

    def _generate_world(self):
        self.world = {'width': 3700, 'height': 900, 'wall': 100}
        self.player = Player(260, 450)
        self.player.speed = 160
        self.obstacles, self.enemies = [], []
        self.effects, self.particles, self.floating_texts = [], [], []
        self.coins, self.energy_concentrates = [], []

    def _collect_save(self):
        data = super()._collect_save()
        data['act0'] = {'stage': self.stage, 'position': [self.player.x, self.player.y],
                        'corridor_layout_version': 2,
                        'gate_sequence_progress': list(self.sequence),
                        'memorial_names': [entry['name'] for entry in self.memories],
                        'farewell_index': self.dialogue_index,
                        'completed': self.stage == 'complete'}
        data['chapter'] = 'Акт 0 — Завершён' if self.stage == 'complete' else 'Акт 0 — Коридор памяти'
        data['progress'] = max(int(data.get('progress', 0)), 1 if self.stage == 'complete' else 0)
        return data

    def _interact(self, torch_index=None):
        if self.player.level < 2:
            self.toast, self.toast_timer = 'Для выхода нужен второй уровень.', 2.0
            return
        closest = torch_index if torch_index is not None else min(range(len(TORCHES)), key=lambda i: math.hypot(
            self.player.x - TORCH_POSITIONS[i][0], self.player.y - TORCH_POSITIONS[i][1]))
        x, y = TORCH_POSITIONS[closest]
        if math.hypot(self.player.x - x, self.player.y - y) > 100:
            self.toast, self.toast_timer = 'Подойди к одному из цветных факелов.', 1.5
            return
        if closest != GATE_SEQUENCE[len(self.sequence)]:
            self.sequence = []
            self.toast, self.toast_timer = 'Последовательность сброшена. Подсказка над воротами.', 2.5
        else:
            self.sequence.append(closest)
            self.toast, self.toast_timer = f'Зажжён факел: {TORCHES[closest][0]}', 1.5
            if len(self.sequence) == len(GATE_SEQUENCE):
                self.gate_open = True
                self.stage = 'farewell'
                self.dialogue_index = 0
        self._save_game(toast=False)

    def handle_event(self, event):
        if (self.stage == 'complete' and not self.paused and not self.inventory_open
                and not self.stat_choice_menu and not self.skill_choice_menu and not self.debug_open
                and self.debug_password is None and self.player.mode == 'travel'
                and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
                and pygame.Rect(GATE_X - self.camera.x - 180, 155 - self.camera.y, 360, 190).collidepoint(event.pos)
                and math.hypot(self.player.x - GATE_X, self.player.y - 330) < 180):
            from chapter_one import ChapterOneState
            data = self._collect_save()
            data['chapter1'] = {'position': [300, 900]}
            self.next_state = ChapterOneState(self.game, self.slot_index, data)
            self.next_state._save_game(toast=False)
            return
        if self.stage == 'farewell' and not self.paused and not self.debug_open and self.debug_password is None:
            if event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                self.dialogue_index += 1
                if self.dialogue_index >= len(FAREWELL):
                    self.dialogue_index = len(FAREWELL) - 1
                    self.stage = 'complete'
                self._save_game(toast=False)
                return
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                super().handle_event(event)
            return
        if (self.stage == 'corridor' and not self.paused and not self.inventory_open
                and not self.stat_choice_menu and not self.skill_choice_menu and not self.debug_open
                and self.debug_password is None and self.player.mode == 'travel'
                and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1):
            for i, (x, y) in enumerate(TORCH_POSITIONS):
                rect = pygame.Rect(x - self.camera.x - 35, y - self.camera.y - 85, 70, 120)
                if rect.collidepoint(event.pos):
                    self._interact(i)
                    return
        super().handle_event(event)

    def update(self, dt):
        if self.stage == 'farewell' and not self.paused and not self.debug_open:
            return
        if self.paused or self.debug_open or self.debug_password is not None:
            super().update(dt)
            return
        super().update(dt)
        self.player.x = max(150, min(CORRIDOR_END, self.player.x))
        self.player.y = max(330, min(570, self.player.y))
        self.camera.follow(self.player.x, self.player.y, self.world['width'], self.world['height'])
        self.memory_time += dt
        for i, memory in enumerate(self.memories):
            if self.player.x >= memory['x'] - 250:
                self.lit.add(i)
            if memory['time'] is None and self.player.x >= memory['x'] - 100:
                memory['time'] = 0.0
            if memory['time'] is not None:
                memory['time'] += dt

    def _draw_floor(self, screen):
        screen.fill((9, 10, 17))
        cam = self.camera
        pygame.draw.rect(screen, (21, 21, 31), (100-cam.x, 300-cam.y, 3500, 300))
        for x in range(100, 3600, 50):
            for y in range(300, 600, 50):
                xx, yy = x-cam.x, y-cam.y
                shade = ((x // 50 * 13 + y // 50 * 7) % 8)
                pygame.draw.rect(screen, (25+shade, 25+shade, 35+shade), (xx+2, yy+2, 46, 46), border_radius=3)
                pygame.draw.line(screen, (42+shade, 40+shade, 49+shade), (xx+5, yy+4), (xx+45, yy+4), 1)
        for x in range(100, 3600, 300):
            for y in (285, 610):
                xx, yy = int(x-cam.x), int(y-cam.y)
                pygame.draw.rect(screen, (62, 59, 70), (xx-18, yy-23, 36, 50), border_radius=7)
                pygame.draw.rect(screen, (104, 96, 104), (xx-18, yy-23, 36, 50), 2, border_radius=7)
        for i, memory in enumerate(self.memories):
            x = int(memory['x']-cam.x)
            for y in (305, 595):
                sy = int(y-cam.y)
                if i in self.lit:
                    glow = pygame.Surface((120, 100), pygame.SRCALPHA)
                    pygame.draw.circle(glow, (250, 140, 60, 30), (60, 50), 48)
                    pygame.draw.circle(glow, (255, 160, 70, 35), (60, 50), 26)
                    screen.blit(glow, (x-60, sy-50))
                    pygame.draw.polygon(screen, (255, 169, 75), [(x-7,sy), (x,sy-24), (x+7,sy)])
                    pygame.draw.polygon(screen, (255, 229, 155), [(x-3,sy), (x,sy-14), (x+3,sy)])
                else:
                    pygame.draw.rect(screen, (75, 60, 58), (x-3, sy-12, 6, 15))

    def _draw_walls(self, screen):
        cam = self.camera
        for y in (265, 600):
            pygame.draw.rect(screen, (13, 13, 22), (100-cam.x, y-cam.y, 3500, 35))
            for row in range(2):
                for x in range(100, 3600, 45):
                    xx = x + (22 if row else 0) - cam.x
                    yy = y + row * 17 - cam.y
                    pygame.draw.rect(screen, (43, 41, 52), (xx+1, yy+1, 42, 14), border_radius=2)
                    pygame.draw.line(screen, (67, 62, 72), (xx+4, yy+2), (xx+39, yy+2), 1)
        self._draw_gate(screen)
        self._draw_memories(screen)

    def _draw_memories(self, screen):
        cam = self.camera
        font = get_font(19, bold=True)
        for m in self.memories:
            t = m['time']
            if t is None or t > 6.5:
                continue
            x = int(m['x']-cam.x)
            y = int((350 if m['side'] < 0 else 515)-cam.y)
            alpha = int(245 * min(1, max(0, (6.5-t)/1.5)))
            glow = pygame.Surface((250, 130), pygame.SRCALPHA)
            pygame.draw.ellipse(glow, (195, 175, 150, alpha // 9), (4, 6, 242, 118))
            pygame.draw.ellipse(glow, (235, 212, 170, alpha // 8), (32, 20, 186, 90))
            pygame.draw.ellipse(glow, (255, 225, 185, alpha // 9), (57, 32, 136, 66))
            screen.blit(glow, (x - 125, y - 48))
            if t < 3.0:
                label = font.render(m['name'], True, (218, 210, 220))
                label.set_alpha(alpha)
                screen.blit(label, label.get_rect(center=(x, y)))
                self._heart(screen, x, y+25, 0, alpha)
            else:
                for j, char in enumerate(m['name']):
                    letter = font.render(char, True, (218, 210, 220))
                    letter.set_alpha(alpha)
                    offset = (j - len(m['name']) / 2) * 10
                    screen.blit(letter, (x + offset * (1 + (t-3.0)*.35), y + (t-3.0)**2*12))
                self._heart(screen, x, y+25, (t-3.0)*6, alpha)

    def _heart(self, screen, x, y, split, alpha):
        heart = pygame.Surface((50, 45), pygame.SRCALPHA)
        for direction in (-1, 1):
            offset = direction * split
            points = [(25+offset, 34), (25+direction*17+offset, 19),
                      (25+direction*17+offset, 11), (25+direction*12+offset, 6),
                      (25+direction*5+offset, 6), (25+offset, 12)]
            pygame.draw.polygon(heart, (240, 65, 90, alpha), points)
        screen.blit(heart, (x-25, y-20))

    def _draw_gate(self, screen):
        cam = self.camera
        x, y = int(GATE_X-cam.x), int(300-cam.y)
        pygame.draw.rect(screen, (20, 20, 28), (x-180, y-130, 360, 145), border_radius=14)
        pygame.draw.rect(screen, (110, 98, 108), (x-180, y-130, 360, 145), 8, border_radius=14)
        if self.gate_open:
            pygame.draw.polygon(screen, (107, 106, 93), [(x-80,y-80),(x+80,y-80),(x+160,y+230),(x-160,y+230)])
            pygame.draw.rect(screen, (66, 53, 59), (x-165, y-115, 65, 120))
            pygame.draw.rect(screen, (66, 53, 59), (x+100, y-115, 65, 120))
        else:
            for side in (-1, 1):
                rect = pygame.Rect(x-155 if side < 0 else x+5, y-110, 150, 110)
                pygame.draw.rect(screen, (82, 66, 68), rect, border_radius=4)
                pygame.draw.rect(screen, (160, 140, 125), rect, 3, border_radius=4)
                pygame.draw.circle(screen, (210, 187, 135), (x+side*18, y-48), 5)
        for i, (wx, wy) in enumerate(TORCH_POSITIONS):
            tx, ty = int(wx-cam.x), int(wy-cam.y)
            pygame.draw.ellipse(screen, (20, 20, 27), (tx-21, ty-7, 42, 14))
            pygame.draw.rect(screen, (105, 95, 94), (tx-8, ty-35, 16, 34), border_radius=4)
            pygame.draw.ellipse(screen, (165, 145, 130), (tx-15, ty-40, 30, 12))
            color = TORCHES[i][1]
            pygame.draw.circle(screen, color, (tx, ty-50), 9, 2)
            if i in self.sequence or self.gate_open:
                pygame.draw.polygon(screen, color, [(tx-10,ty-45), (tx,ty-72), (tx+10,ty-45)])
                pygame.draw.polygon(screen, (255, 245, 220), [(tx-4,ty-46), (tx,ty-60), (tx+4,ty-46)])
            label = get_font(14).render(TORCHES[i][0], True, color)
            screen.blit(label, label.get_rect(center=(tx, ty+18)))

    def draw(self, screen):
        super().draw(screen)
        if self.paused or self.debug_open or self.debug_password is not None:
            return
        if self.stage == 'farewell':
            box = pygame.Rect(100, screen.get_height()-200, screen.get_width()-200, 150)
            pygame.draw.rect(screen, (24, 20, 30), box, border_radius=10)
            pygame.draw.rect(screen, (210, 170, 100), box, 3, border_radius=10)
            screen.blit(get_font(23, bold=True).render('Костёр', True, (255, 200, 110)), (box.x+28, box.y+20))
            screen.blit(get_font(19).render(FAREWELL[self.dialogue_index], True, (235, 225, 210)), (box.x+28, box.y+62))
            screen.blit(get_font(14).render('Enter / пробел — далее', True, (190, 180, 160)), (box.x+28, box.bottom-28))
            return
        if self.stage == 'complete':
            message = 'Акт 0 завершён. В режиме путешествия нажми ЛКМ на открытые ворота.'
        elif self.player.x > 2800:
            message = 'В режиме путешествия подойди к факелу и нажми на него ЛКМ.'
        else:
            message = 'Костёр: иди вперёд и помни тех, кто не вернулся.'
        label = get_font(18, bold=True).render(message, True, (255, 225, 175))
        rect = label.get_rect(midtop=(screen.get_width()//2, 70)).inflate(24, 14)
        pygame.draw.rect(screen, (27, 23, 32), rect, border_radius=6)
        pygame.draw.rect(screen, (180, 145, 95), rect, 2, border_radius=6)
        screen.blit(label, label.get_rect(center=rect.center))
        if self.stage == 'corridor' and self.player.x > 2800:
            font = get_font(16, bold=True)
            labels = [font.render(f'{order+1}. {TORCHES[index][0]}', True, TORCHES[index][1])
                      for order, index in enumerate(GATE_SEQUENCE)]
            gap = 24
            width = sum(label.get_width() for label in labels) + gap * (len(labels) - 1)
            x = (screen.get_width() - width) // 2
            panel = pygame.Rect(x - 12, 111, width + 24, 30)
            pygame.draw.rect(screen, (27, 23, 32), panel, border_radius=6)
            for label in labels:
                screen.blit(label, (x, 116))
                x += label.get_width() + gap
