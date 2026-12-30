import math
import random
import pygame

import audio
from assets import get_font, get_sprite
from game_state import Enemy, GameState, Obstacle, Player
from ui import key_display_name
from skeleton_art import draw_skeleton


ROOM_EDGE = [(350, 145), (1050, 145), (1260, 325), (1260, 680),
             (1080, 850), (320, 850), (140, 680), (140, 325)]
ROOM_WALK = [(360, 185), (1040, 185), (1220, 345), (1220, 660),
             (1060, 810), (340, 810), (180, 660), (180, 345)]


def inside_room(x, y):
    signs = []
    for (ax, ay), (bx, by) in zip(ROOM_WALK, ROOM_WALK[1:] + ROOM_WALK[:1]):
        signs.append((bx - ax) * (y - ay) - (by - ay) * (x - ax))
    return all(v >= 0 for v in signs) or all(v <= 0 for v in signs)


INTRO = [
    ('Герой', 'Где я? Последнее, что я помню, — неизвестное приложение в App Store...'),
    ('Костёр', 'Ты в поле нулевой точки. Приложение привело тебя сюда, но путь ещё не окончен.'),
    ('Костёр', 'Слушай внимательно: смерть здесь означает смерть в твоём настоящем мире.'),
    ('Герой', 'Тогда мне придётся научиться защищаться. Ты поможешь?'),
    ('Костёр', 'Конечно. Начнём с простого: приготовься к бою и следуй моим подсказкам.'),
]


class TrainingSkeleton(Enemy):
    def __init__(self, x, y):
        super().__init__(x, y)
        self.state = 'approach'
        self.state_timer = 0.0
        self.attack_angle = 0.0
        self.blocked_hit = False
        self.speed = 90
        self.display_name = 'Первый скелет'

    def take_damage(self, amount, from_x=None, from_y=None):
        if self.state == 'guard':
            self.blocked_hit = True
            return
        super().take_damage(amount, from_x, from_y)

    def _hit(self, player, damage):
        if player.roll_state or player.dash_state:
            return False
        if player.blocking:
            damage = max(1, damage // 2)
        if player.ward_timer > 0:
            damage = max(1, damage // 2)
        damage = max(1, int(damage - player.armor * 0.5))
        player.hp -= damage
        self.last_damage = damage
        return True

    def update(self, dt, player, entities):
        self.did_hit_player = False
        if not self.alive:
            return False
        self.hurt_timer = max(0, self.hurt_timer - dt)
        self.attack_anim = max(0, self.attack_anim - dt)
        self.damage_timer = max(0, self.damage_timer - dt)
        if self.slow_timer > 0:
            self.slow_timer -= dt
            if self.slow_timer <= 0:
                self.slow_factor = 1.0
        if self.stun_timer > 0 and self.state != 'guard':
            self.stun_timer -= dt
            self.is_moving = False
            return False
        dx, dy = player.x - self.x, player.y - self.y
        distance = math.hypot(dx, dy)
        self.facing = 'right' if abs(dx) > abs(dy) and dx > 0 else 'left' if abs(dx) > abs(dy) else 'down' if dy > 0 else 'up'
        self.state_timer = max(0.0, self.state_timer - dt)
        self.is_moving = False
        if self.state == 'guard':
            if self.state_timer <= 0:
                self.state = 'approach'
        elif self.state == 'charge':
            if self.state_timer <= 0:
                along = dx * math.cos(self.attack_angle) + dy * math.sin(self.attack_angle)
                across = abs(dx * math.sin(self.attack_angle) - dy * math.cos(self.attack_angle))
                if 0 <= along <= 155 and across <= 35:
                    self.did_hit_player = self._hit(player, 22)
                self.attack_anim = 0.3
                self.state = 'guard'
                self.state_timer = 2.0
        elif distance < 55 and self.damage_timer <= 0:
            self.did_hit_player = self._hit(player, 8)
            self.damage_timer = 0.8
            self.attack_anim = 0.2
        elif distance <= 160:
            self.state = 'charge'
            self.state_timer = 1.4
            self.attack_angle = math.atan2(dy, dx)
        elif distance > 1:
            step = min(distance - 145, self.speed * self.slow_factor * dt)
            nx, ny = self.x + dx / distance * step, self.y + dy / distance * step
            rect = pygame.Rect(int(nx) - 10, int(ny) - 6, 20, 12)
            if not any(e is not self and e.alive and rect.colliderect(e.collision_rect()) for e in entities):
                self.x, self.y = nx, ny
                self.is_moving = True
                self.walk_phase += dt * 8
        return self.did_hit_player

    def draw(self, screen, camera):
        x, y = int(self.x - camera.x), int(self.y - camera.y)
        draw_skeleton(screen, x, y, self.walk_phase, self.is_moving,
                      self.state, self.attack_anim, self.hurt_timer > 0)
        if self.state == 'charge':
            pygame.draw.rect(screen, (35, 20, 20), (x - 27, y - 83, 54, 8))
            pygame.draw.rect(screen, (255, 100, 70), (x - 26, y - 82, int(52 * (1 - self.state_timer / 1.4)), 6))
            end = (int(x + math.cos(self.attack_angle) * 155), int(y + math.sin(self.attack_angle) * 155))
            pygame.draw.line(screen, (210, 95, 70), (x, y), end, 3)
            pygame.draw.circle(screen, (210, 95, 70), end, 35, 2)
        elif self.state == 'guard':
            pygame.draw.ellipse(screen, (160, 190, 220), (x - 25, y - 60, 50, 58), 3)


class ActZeroState(GameState):
    def __init__(self, game, slot_index=None, save_data=None):
        self.fist_controls = True
        super().__init__(game, slot_index, save_data)
        data = (save_data or {}).get('act0', {})
        self.stage = data.get('stage', 'intro')
        if self.stage not in ('intro', 'combat', 'attack', 'roll', 'break', 'skeleton', 'exit'):
            self.stage = 'intro'
        self.dialogue_index = min(max(0, int(data.get('dialogue_index', 0))), len(INTRO) - 1)
        pos = data.get('position')
        if isinstance(pos, list) and len(pos) == 2:
            self.player.x = max(150, min(1250, float(pos[0])))
            self.player.y = max(150, min(850, float(pos[1])))
        if not inside_room(self.player.x, self.player.y):
            self.player.x, self.player.y = 620, 500
        self.training_barrel = self.obstacles[0]
        if self.stage in ('attack', 'roll', 'break', 'skeleton', 'exit'):
            self.player.mode = 'combat'
        if self.stage == 'skeleton':
            self._spawn_training_skeleton()
        self.camera.follow(self.player.x, self.player.y, self.world['width'], self.world['height'])

    def _generate_world(self):
        self.world = {'width': 1400, 'height': 1000, 'wall': 120}
        self.player = Player(620, 500)
        self.obstacles = [Obstacle(830, 500, 'barrel'), Obstacle(350, 280, 'cart'),
                          Obstacle(1050, 720, 'cart'), Obstacle(1050, 300, 'barrel')]
        self.enemies = []
        self.effects, self.particles, self.floating_texts = [], [], []
        self.coins, self.energy_concentrates = [], []
        self.floor_art = self._make_floor_art()

    def _make_floor_art(self):
        rng = random.Random(812)
        surface = pygame.Surface((1400, 1000))
        surface.fill((20, 20, 30))
        tile = 48
        for y in range(0, 1000, tile):
            for x in range(0, 1400, tile):
                shade = rng.randint(-5, 6)
                rect = pygame.Rect(x + 2, y + 2, tile - 4, tile - 4)
                pygame.draw.rect(surface, (40 + shade, 39 + shade, 51 + shade), rect, border_radius=3)
                pygame.draw.line(surface, (58 + shade, 55 + shade, 67 + shade),
                                 (x + 5, y + 4), (x + tile - 6, y + 4), 2)
                pygame.draw.line(surface, (25, 24, 35), (x + 5, y + tile - 5),
                                 (x + tile - 5, y + tile - 5), 2)
                if rng.random() < .16:
                    px, py = x + rng.randrange(10, 30), y + rng.randrange(10, 30)
                    pygame.draw.lines(surface, (25, 25, 35), False,
                                      [(px, py), (px+7, py+4), (px+4, py+10), (px+11, py+16)], 1)
                if rng.random() < .10:
                    pygame.draw.circle(surface, (71, 68, 75),
                                       (x + rng.randrange(8, 39), y + rng.randrange(8, 39)), 1)
        for _ in range(55):
            x, y = rng.randrange(180, 1220), rng.randrange(180, 820)
            pygame.draw.ellipse(surface, (31, 30, 39), (x, y, rng.randint(5, 16), rng.randint(3, 7)))
        return surface

    def _collect_save(self):
        data = super()._collect_save()
        data['act0'] = {'stage': self.stage, 'dialogue_index': self.dialogue_index,
                        'position': [self.player.x, self.player.y], 'completed': False}
        data['chapter'] = 'Акт 0 — Пробуждение'
        return data

    def _advance(self, stage):
        self.stage = stage
        if stage == 'break' and not self.training_barrel.alive:
            positions = [(self.player.x + dx, self.player.y + dy) for dx, dy in
                         ((100, 0), (-100, 0), (0, 100), (0, -100))]
            x, y = next(((x, y) for x, y in positions if inside_room(x, y)), (830, 500))
            self.training_barrel = Obstacle(x, y, 'barrel')
            self.obstacles.append(self.training_barrel)
        if stage == 'skeleton':
            self._spawn_training_skeleton()
        self._save_game(toast=False)

    def _spawn_training_skeleton(self):
        positions = [(self.player.x + dx, self.player.y + dy)
                     for dx, dy in ((240, 0), (-240, 0), (0, 240), (0, -240), (120, 0), (-120, 0))]
        x, y = next(((x, y) for x, y in positions if inside_room(x, y)), (700, 500))
        self.training_skeleton = TrainingSkeleton(x, y)
        self.enemies.append(self.training_skeleton)

    def _apply_hits(self, hits):
        normal = []
        for entity, killed, obstacle, damage in hits:
            if isinstance(entity, TrainingSkeleton) and entity.state == 'guard' and entity.blocked_hit:
                entity.blocked_hit = False
                from game_state import FloatingText
                self.floating_texts.append(FloatingText(entity.x, entity.y - 55, 'Защита!', (160, 210, 255)))
            else:
                normal.append((entity, killed, obstacle, damage))
        super()._apply_hits(normal)

    def _kill_enemy(self, enemy):
        super()._kill_enemy(enemy)
        if isinstance(enemy, TrainingSkeleton) and self.stage == 'skeleton':
            if self.player.level < 2 and self.player.add_xp(self.player.xp_next - self.player.xp):
                self._on_level_up()
            self._advance('exit')

    def handle_event(self, event):
        if (self.stage == 'exit' and self.player.level >= 2 and not self.paused
                and not self.inventory_open and not self.stat_choice_menu and not self.skill_choice_menu
                and not self.debug_open and self.debug_password is None
                and self.player.mode == 'travel' and event.type == pygame.MOUSEBUTTONDOWN
                and event.button == 1
                and pygame.Rect(1180 - self.camera.x, 410 - self.camera.y, 100, 180).collidepoint(event.pos)
                and math.hypot(self.player.x - 1200, self.player.y - 500) < 110):
            data = self._collect_save()
            if data.get('game_mode') == 'waves':
                from wave_mode import WaveState
                data['waves'] = {'wave': 1, 'upgrade_pending': False, 'weapon_choice_pending': True}
                self.next_state = WaveState(self.game, self.slot_index, data)
            else:
                from act_corridor import CorridorState
                data['act0'].update({'stage': 'corridor', 'position': [260, 450]})
                self.next_state = CorridorState(self.game, self.slot_index, data)
            self.next_state._save_game(toast=False)
            return
        if self.stage == 'intro' and not self.paused and not self.debug_open and self.debug_password is None:
            if event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                self.dialogue_index += 1
                if self.dialogue_index >= len(INTRO):
                    self.dialogue_index = len(INTRO) - 1
                    self._advance('combat')
                else:
                    self._save_game(toast=False)
                return
            if (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE) or (
                    event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
                    and self._lock_rect().collidepoint(event.pos)):
                super().handle_event(event)
            return
        super().handle_event(event)

    def update(self, dt):
        if self.stage == 'intro' and not self.paused and not self.debug_open:
            return
        if self.paused or self.debug_open or self.debug_password is not None:
            super().update(dt)
            return
        if self.stage == 'combat' and self.player.mode == 'combat':
            self._advance('attack')
        if self.stage == 'roll' and self.player.roll_state:
            self._advance('break')
        old_x, old_y = self.player.x, self.player.y
        super().update(dt)
        if not inside_room(self.player.x, self.player.y):
            if inside_room(self.player.x, old_y):
                self.player.y = old_y
            elif inside_room(old_x, self.player.y):
                self.player.x = old_x
            else:
                self.player.x, self.player.y = old_x, old_y
            self.player.roll_state = None
            self.player.dash_state = None
            self.camera.follow(self.player.x, self.player.y, self.world['width'], self.world['height'])
        if self.stage == 'attack' and self.player.attack_anim > 0:
            self._advance('roll')
        if self.stage == 'break' and not self.training_barrel.alive:
            self._advance('skeleton')

    def _draw_floor(self, screen):
        screen.blit(self.floor_art, (-self.camera.x, -self.camera.y))
        light = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        cx, cy = int(700 - self.camera.x), int(350 - self.camera.y)
        pygame.draw.polygon(light, (170, 190, 230, 12), [(cx-45, cy-230), (cx+45, cy-230), (cx+190, cy+210), (cx-190, cy+210)])
        pygame.draw.ellipse(light, (200, 210, 235, 15), (cx-190, cy+120, 380, 130))
        screen.blit(light, (0, 0))
        x, y = int(540 - self.camera.x), int(500 - self.camera.y)
        glow = pygame.Surface((320, 260), pygame.SRCALPHA)
        for radius in (140, 110, 80, 50):
            layer = pygame.Surface(glow.get_size(), pygame.SRCALPHA)
            pygame.draw.ellipse(layer, (255, 125, 45, 12), (160-radius, 130-radius//2, radius*2, radius))
            glow.blit(layer, (0, 0))
        screen.blit(glow, (x - 160, y - 130))
        pygame.draw.ellipse(screen, (70, 52, 42), (x - 30, y - 8, 60, 18))
        pygame.draw.line(screen, (115, 72, 42), (x - 22, y + 4), (x + 20, y - 3), 6)
        pygame.draw.line(screen, (115, 72, 42), (x - 20, y - 3), (x + 22, y + 4), 6)
        flicker = int(pygame.time.get_ticks() / 160) % 5
        pygame.draw.polygon(screen, (245, 120, 40), [(x-13,y), (x-8,y-18), (x,y-32-flicker), (x+7,y-15), (x+13,y)])
        pygame.draw.polygon(screen, (255, 220, 110), [(x-6,y), (x,y-20-flicker), (x+7,y)])
        tick = pygame.time.get_ticks()
        for i in range(6):
            age = (tick * .025 + i * 13) % 65
            sx = int(x + math.sin(i * 3 + age * .07) * (5 + age * .15))
            sy = int(y - 20 - age)
            pygame.draw.circle(screen, (255, 150 + i * 12, 75), (sx, sy), 2 if age < 35 else 1)
        for wx, wy in ((450, 250), (950, 260), (380, 740), (1010, 755)):
            px, py = int(wx - self.camera.x), int(wy - self.camera.y)
            pygame.draw.ellipse(screen, (25, 25, 32), (px-32, py-8, 64, 20))
            pygame.draw.ellipse(screen, (76, 74, 82), (px-27, py-22, 38, 25))
            pygame.draw.ellipse(screen, (99, 96, 103), (px-22, py-22, 28, 12))
            pygame.draw.ellipse(screen, (60, 61, 70), (px, py-16, 26, 18))
            pygame.draw.polygon(screen, (94, 155, 166), [(px+2,py-14), (px+8,py-37), (px+15,py-17)])
            pygame.draw.line(screen, (177, 226, 224), (px+8,py-34), (px+8,py-19), 2)
        for wx, wy in ((440, 550), (930, 610), (690, 270)):
            px, py = int(wx-self.camera.x), int(wy-self.camera.y)
            pygame.draw.ellipse(screen, (30, 29, 34), (px-16, py-5, 32, 10))
            pygame.draw.rect(screen, (205, 195, 170), (px-3, py-16, 6, 14), border_radius=2)
            pygame.draw.ellipse(screen, (255, 190, 85), (px-3, py-24, 6, 9))
        for bx, by in ((380, 650), (980, 420)):
            bx, by = int(bx - self.camera.x), int(by - self.camera.y)
            pygame.draw.line(screen, (165, 155, 135), (bx - 18, by - 5), (bx + 18, by + 5), 4)
            pygame.draw.line(screen, (165, 155, 135), (bx - 10, by + 12), (bx + 10, by - 12), 4)
            pygame.draw.circle(screen, (180, 170, 145), (bx + 24, by - 9), 8)
            pygame.draw.circle(screen, (35, 30, 30), (bx + 22, by - 10), 2)
            pygame.draw.circle(screen, (35, 30, 30), (bx + 27, by - 10), 2)

    def _draw_walls(self, screen):
        cam = self.camera
        points = [(int(x - cam.x), int(y - cam.y)) for x, y in ROOM_EDGE]
        outside = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        outside.fill((8, 9, 16, 255))
        pygame.draw.polygon(outside, (0, 0, 0, 0), points)
        screen.blit(outside, (0, 0))
        wall_rect = pygame.Rect(int(350 - cam.x), int(65 - cam.y), 700, 80)
        pygame.draw.rect(screen, (27, 26, 36), wall_rect, border_radius=6)
        for row in range(4):
            by = 69 + row * 18
            for bx in range(350 - (20 if row % 2 else 0), 1050, 40):
                left, right = max(354, bx + 2), min(1046, bx + 38)
                if right <= left:
                    continue
                shade = (bx * 7 + row * 11) % 9
                rect = pygame.Rect(left - cam.x, by - cam.y, right - left, 15)
                pygame.draw.rect(screen, (55+shade, 51+shade, 61+shade), rect, border_radius=2)
                pygame.draw.line(screen, (87+shade, 79+shade, 83+shade), rect.topleft, rect.topright, 1)
                pygame.draw.line(screen, (24, 23, 32), rect.bottomleft, rect.bottomright, 2)
        for wx in (480, 920):
            x, y = int(wx-cam.x), int(87-cam.y)
            pygame.draw.rect(screen, (26, 25, 35), (x-20, y, 40, 53), border_radius=17)
            pygame.draw.arc(screen, (116, 105, 109), (x-23, y-4, 46, 48), 0, math.pi, 3)
            pygame.draw.line(screen, (95, 86, 94), (x-23,y+17), (x-23,y+52), 3)
            pygame.draw.line(screen, (95, 86, 94), (x+23,y+17), (x+23,y+52), 3)
        pygame.draw.lines(screen, (19, 19, 28), True, points, 44)
        pygame.draw.lines(screen, (68, 65, 78), True, points, 29)
        pygame.draw.lines(screen, (100, 94, 106), True, points, 5)
        for x, y in points:
            pygame.draw.circle(screen, (68, 65, 78), (x, y), 14)
            pygame.draw.circle(screen, (110, 101, 112), (x, y), 7)
        for wx in (440, 700, 960):
            x, y = int(wx - cam.x), int(145 - cam.y)
            pygame.draw.circle(screen, (165, 158, 153), (x, y), 5)
            for i in range(6):
                pygame.draw.ellipse(screen, (135, 132, 137), (x - 5, y + i * 9, 10, 14), 2)
            pygame.draw.ellipse(screen, (190, 180, 165), (x - 8, y + 48, 16, 22), 3)
        for wx, wy in ((360, 170), (1040, 170), (200, 470), (1200, 470)):
            x, y = int(wx - cam.x), int(wy - cam.y)
            glow = pygame.Surface((100, 100), pygame.SRCALPHA)
            pygame.draw.circle(glow, (255, 153, 65, 28), (50, 50), 46)
            pygame.draw.circle(glow, (255, 170, 75, 45), (50, 50), 28)
            screen.blit(glow, (x - 50, y - 65))
            pygame.draw.line(screen, (84, 64, 56), (x, y+8), (x, y-15), 7)
            pygame.draw.polygon(screen, (250, 125, 45), [(x-9,y-14), (x-5,y-28), (x,y-36), (x+8,y-14)])
            pygame.draw.polygon(screen, (255, 225, 145), [(x-4,y-14), (x,y-27), (x+4,y-14)])
        if self.stage == 'exit':
            x, y = int(1225 - cam.x), int(500 - cam.y)
            pygame.draw.rect(screen, (25, 25, 35), (x - 18, y - 67, 45, 134), border_radius=18)
            pygame.draw.rect(screen, (210, 166, 95), (x - 18, y - 67, 45, 134), 4, border_radius=18)
            pygame.draw.rect(screen, (230, 190, 115), (x - 4, y - 44, 22, 88), 2, border_radius=9)
        for wx, wy in ((270, 350), (1130, 350), (260, 670), (1140, 670)):
            x, y = int(wx - cam.x), int(wy - cam.y)
            pygame.draw.ellipse(screen, (25, 24, 32), (x-33, y-12, 66, 26))
            pygame.draw.rect(screen, (53, 50, 62), (x-21, y-70, 42, 64), border_radius=7)
            pygame.draw.rect(screen, (99, 91, 99), (x-21, y-70, 42, 64), 3, border_radius=7)
            pygame.draw.rect(screen, (119, 108, 110), (x-25, y-76, 50, 12), border_radius=5)
            pygame.draw.line(screen, (135, 120, 120), (x-10, y-58), (x-10, y-18), 2)

    def _draw_foreground(self, screen):
        cam = self.camera
        for wx, wy in ((340, 850), (1060, 850)):
            x, y = int(wx - cam.x), int(wy - cam.y)
            pygame.draw.ellipse(screen, (17, 18, 26), (x-42, y-18, 84, 35))
            pygame.draw.rect(screen, (43, 42, 53), (x-27, y-105, 54, 110), border_radius=10)
            pygame.draw.rect(screen, (79, 74, 86), (x-27, y-105, 54, 110), 3, border_radius=10)
            pygame.draw.rect(screen, (99, 91, 100), (x-31, y-109, 62, 15), border_radius=5)
            pygame.draw.line(screen, (105, 95, 105), (x-14, y-84), (x-14, y-15), 2)

    def draw(self, screen):
        super().draw(screen)
        if self.paused or self.debug_open or self.debug_password is not None:
            return
        if self.stage == 'intro':
            self._draw_dialogue(screen)
            return
        prompts = {
            'combat': 'Костёр: перейди в боевой режим — ' + key_display_name(self.game.settings.keybinds.get('toggle_mode', 'left ctrl')),
            'attack': 'Костёр: удар — ' + key_display_name(self.game.settings.keybinds['attack']) +
                      ', блок — удерживай ' + key_display_name(self.game.settings.keybinds['block']) + '.',
            'roll': 'Костёр: уклонись — ' + key_display_name(self.game.settings.keybinds.get('roll', 'space')),
            'break': 'Костёр: разбей отмеченную бочку.',
            'skeleton': 'Костёр: уклоняйся от заряда и атакуй после защиты скелета!',
            'exit': 'Костёр: режим путешествия — подойди и нажми ЛКМ на проход.',
        }
        text = get_font(18, bold=True).render(prompts[self.stage], True, (255, 228, 175))
        box = text.get_rect(midtop=(screen.get_width() // 2, 70)).inflate(24, 14)
        pygame.draw.rect(screen, (30, 25, 34), box, border_radius=6)
        pygame.draw.rect(screen, (210, 165, 90), box, 2, border_radius=6)
        screen.blit(text, text.get_rect(center=box.center))
        if self.stage == 'break' and self.training_barrel.alive:
            x = int(self.training_barrel.x - self.camera.x)
            y = int(self.training_barrel.y - self.camera.y - 70)
            pygame.draw.polygon(screen, (255, 220, 100), [(x-8,y-12), (x+8,y-12), (x,y)])

    def _draw_dialogue(self, screen):
        w, h = screen.get_size()
        box = pygame.Rect(100, h - 230, w - 200, 190)
        pygame.draw.rect(screen, (22, 19, 29), box, border_radius=12)
        pygame.draw.rect(screen, (215, 180, 105), box, 3, border_radius=12)
        speaker, text = INTRO[self.dialogue_index]
        if speaker == 'Герой':
            portrait = pygame.transform.scale(get_sprite('player', 'down', 0, 'idle'), (112, 128))
            screen.blit(portrait, (box.x + 18, box.y + 20))
        else:
            pygame.draw.circle(screen, (240, 135, 55), (box.x + 74, box.y + 78), 38)
            pygame.draw.polygon(screen, (255, 220, 120), [(box.x+48,box.y+100),(box.x+74,box.y+35),(box.x+100,box.y+100)])
        screen.blit(get_font(21, bold=True).render(speaker, True, (255, 215, 130)), (box.x + 150, box.y + 20))
        font = get_font(20)
        words, line, y = text.split(), '', box.y + 58
        for word in words:
            candidate = (line + ' ' + word).strip()
            if font.size(candidate)[0] > box.width - 180 and line:
                screen.blit(font.render(line, True, (235, 230, 215)), (box.x + 150, y))
                line, y = word, y + 27
            else:
                line = candidate
        if line:
            screen.blit(font.render(line, True, (235, 230, 215)), (box.x + 150, y))
        hint = get_font(14).render('Enter / пробел — далее', True, (185, 175, 155))
        screen.blit(hint, (box.right - hint.get_width() - 20, box.bottom - 30))
