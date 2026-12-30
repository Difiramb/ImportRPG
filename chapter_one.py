import math
import random

import pygame

from assets import get_font
from game_state import Enemy, GameState, Player
from meadow_boss import MeadowBoss


MERCHANT = (1150, 770)
QUEST_GIVER = (1300, 770)
ARENA_CENTER = (2450, 900)
SECOND_ARENA = (4700, 900)
SECOND_MERCHANT = (3650, 770)
BOSS_CENTER = (6200, 900)
QUEST_GOAL = 3
MONSTERS = {
    'slime': ('Росистый слизень', (105, 205, 175), 105, 80, 10),
    'boar': ('Луговой клыкач', (166, 110, 80), 150, 100, 15),
    'wisp': ('Искра поляны', (145, 190, 255), 85, 78, 12),
    'thorn': ('Колючий росток', (128, 176, 74), 120, 65, 9),
    'beetle': ('Панцирный жук', (95, 138, 160), 180, 70, 13),
}


class MeadowEnemy(Enemy):
    def __init__(self, x, y, species='slime', home=ARENA_CENTER):
        super().__init__(x, y)
        self.home = home
        self.leash_radius = 600
        self.species = species
        self.display_name, self.color, self.max_hp, self.speed, self.damage = MONSTERS[species]
        self.hp = self.max_hp
        self.enemy_level = 2
        self.action = 'chase'
        self.action_timer = 0.0
        self.action_cooldown = 1.0
        self.target = (x, y)
        self.angle = 0.0

    def take_damage(self, amount, from_x=None, from_y=None):
        if self.species == 'beetle' and self.action == 'guard':
            amount = max(1, int(amount * .3))
        super().take_damage(amount, from_x, from_y)

    def _damage_player(self, player, damage):
        if player.roll_state or player.dash_state:
            return False
        if player.blocking:
            damage *= getattr(player, 'block_multiplier', .5)
        if player.ward_timer > 0:
            damage *= .5
        self.last_damage = max(1, int(damage - player.armor * .5))
        player.hp -= self.last_damage
        return True

    def update(self, dt, player, entities):
        self.did_hit_player = False
        self.hurt_timer = max(0.0, self.hurt_timer-dt)
        self.action_cooldown = max(0.0, self.action_cooldown-dt)
        self.action_timer = max(0.0, self.action_timer-dt)
        self.slow_timer = max(0.0, self.slow_timer-dt)
        if self.slow_timer <= 0:
            self.slow_factor = 1.0
        self.stun_timer = max(0.0, self.stun_timer-dt)
        self.is_moving = False
        if not self.alive or self.stun_timer > 0:
            return False
        dx, dy = player.x-self.x, player.y-self.y
        dist = math.hypot(dx, dy)
        safe = math.hypot(player.x-self.home[0], player.y-self.home[1]) > self.leash_radius
        if safe:
            self.action = 'chase'
            dx, dy = self.home[0]-self.x, self.home[1]-self.y
            dist = math.hypot(dx, dy)
            if dist < 180:
                return False
        if self.action == 'guard':
            if self.action_timer <= 0:
                self.action = 'chase'
        elif self.action == 'windup':
            if self.action_timer <= 0:
                if self.species == 'boar':
                    self.action, self.action_timer = 'rush', .45
                else:
                    tx, ty = self.target
                    if math.hypot(player.x-tx, player.y-ty) < 65 and not safe:
                        self.did_hit_player = self._damage_player(player, self.damage)
                        if self.species == 'thorn' and self.did_hit_player:
                            player.stamina = max(0, player.stamina-20)
                    self.action = 'chase'
        elif self.action == 'rush':
            step = 350 * dt
            self.x += math.cos(self.angle) * step
            self.y += math.sin(self.angle) * step
            self.is_moving = True
            if not safe and math.hypot(player.x-self.x, player.y-self.y) < 35 and not getattr(self, 'rush_hit', False):
                self.did_hit_player = self._damage_player(player, self.damage)
                self.rush_hit = True
            if self.action_timer <= 0:
                self.action = 'chase'
        elif not safe and self.action_cooldown <= 0 and dist < (280 if self.species == 'wisp' else 145):
            if self.species == 'beetle':
                self.action, self.action_timer = 'guard', 1.4
            else:
                self.action, self.action_timer = 'windup', .8
                self.target = (player.x, player.y)
                self.angle = math.atan2(dy, dx)
                self.rush_hit = False
            self.action_cooldown = 3.2
        elif dist > 30:
            if self.species == 'wisp' and not safe and dist < 170:
                dx, dy = -dx, -dy
            step = self.speed * self.slow_factor * dt
            self.x += dx / dist * step
            self.y += dy / dist * step
            self.is_moving = True
            self.walk_phase += dt * 8
        if not safe and dist < 36 and self.action == 'chase' and self.damage_timer <= 0:
            self.did_hit_player = self._damage_player(player, self.damage)
            self.damage_timer = 1.0
        self.damage_timer = max(0.0, self.damage_timer-dt)
        self.x = max(self.home[0]-self.leash_radius, min(self.home[0]+self.leash_radius, self.x))
        self.y = max(160, min(1640, self.y))
        return self.did_hit_player

    def draw(self, screen, camera):
        x, y = int(self.x-camera.x), int(self.y-camera.y)
        if self.action == 'windup':
            if self.species == 'boar':
                end = (int(x+math.cos(self.angle)*160), int(y+math.sin(self.angle)*160))
                pygame.draw.line(screen, (255, 150, 100), (x, y), end, 4)
            else:
                pygame.draw.circle(screen, (255, 135, 110), (int(self.target[0]-camera.x), int(self.target[1]-camera.y)), 65, 2)
        pygame.draw.ellipse(screen, (32, 55, 39), (x-24, y-8, 48, 16))
        bob = int(abs(math.sin(self.walk_phase))*4) if self.is_moving else 0
        color = (255, 180, 160) if self.hurt_timer > 0 else self.color
        if self.species == 'wisp':
            pygame.draw.circle(screen, color, (x, y-27-bob), 16)
            pygame.draw.polygon(screen, color, [(x-13,y-20-bob), (x,y-4-bob), (x+13,y-20-bob)])
        elif self.species == 'thorn':
            pygame.draw.ellipse(screen, color, (x-20, y-32-bob, 40, 30))
            for offset in (-14, 0, 14):
                pygame.draw.polygon(screen, (85, 130, 60), [(x+offset-5,y-27-bob),(x+offset,y-45-bob),(x+offset+5,y-27-bob)])
        else:
            pygame.draw.ellipse(screen, color, (x-22, y-34-bob, 44, 34))
            if self.species == 'boar':
                pygame.draw.polygon(screen, (225, 210, 170), [(x-21,y-20),(x-29,y-28),(x-22,y-12)])
                pygame.draw.polygon(screen, (225, 210, 170), [(x+21,y-20),(x+29,y-28),(x+22,y-12)])
            if self.species == 'beetle':
                pygame.draw.line(screen, (55, 75, 85), (x,y-33-bob), (x,y-5-bob), 3)
        pygame.draw.arc(screen, (225, 230, 200), (x-16, y-32-bob, 24, 14), .2, 2.5, 2)
        for offset in (-7, 7):
            pygame.draw.circle(screen, (35, 38, 42), (x+offset, y-21-bob), 4)
            pygame.draw.circle(screen, (245, 245, 220), (x+offset-1, y-22-bob), 1)
        if self.species == 'slime':
            pygame.draw.ellipse(screen, (195, 245, 220), (x-13, y-28-bob, 9, 5))
        elif self.species == 'beetle':
            for offset in (-1, 1):
                pygame.draw.line(screen, (60, 80, 85), (x+offset*15, y-8), (x+offset*25, y-2), 2)
                pygame.draw.line(screen, (70, 90, 90), (x+offset*8, y-33), (x+offset*15, y-42), 2)
        elif self.species == 'boar':
            pygame.draw.ellipse(screen, (210, 165, 140), (x-7, y-15-bob, 14, 8))
        if self.action == 'guard':
            pygame.draw.ellipse(screen, (190, 225, 245), (x-27, y-44, 54, 45), 3)


class ChapterOneState(GameState):
    def __init__(self, game, slot_index=None, save_data=None):
        super().__init__(game, slot_index, save_data)
        data = (save_data or {}).get('chapter1', {})
        pos = data.get('position', [300, 900])
        if isinstance(pos, list) and len(pos) == 2:
            self.player.x = max(160, min(6640, float(pos[0])))
            self.player.y = max(160, min(1640, float(pos[1])))
        self.merchant_open = False
        self.quest_open = False
        quest = data.get('quest', {})
        self.quest_status = quest.get('status', 'available')
        if self.quest_status not in ('available', 'active', 'ready', 'complete'):
            self.quest_status = 'available'
        self.quest_kills = max(0, min(QUEST_GOAL, int(quest.get('kills', 0))))
        self.boss_defeated = bool(data.get('boss_defeated', False))
        self.boss = None
        self.spawn_timers = [0.0, 0.0]
        self.spawn_index = 0
        self.shop_location = MERCHANT
        self.camera.follow(self.player.x, self.player.y, self.world['width'], self.world['height'])

    def _generate_world(self):
        self.world = {'width': 6800, 'height': 1800, 'wall': 120}
        self.player = Player(300, 900)
        self.obstacles, self.enemies = [], []
        self.effects, self.particles, self.floating_texts = [], [], []
        self.coins, self.energy_concentrates = [], []
        rng = random.Random(417)
        self.flowers = [(rng.randrange(150, 6650), rng.randrange(150, 1650), rng.randrange(3))
                        for _ in range(650)]
        self.trees = [(x, y) for x in range(500, 6600, 500) for y in (450, 1350)]

    def _collect_save(self):
        data = super()._collect_save()
        data['chapter1'] = {'position': [self.player.x, self.player.y],
                            'quest': {'status': self.quest_status, 'kills': self.quest_kills},
                            'boss_defeated': self.boss_defeated}
        data['chapter'] = 'Глава 1 — Летние луга'
        return data

    def _kill_enemy(self, enemy):
        if isinstance(enemy, MeadowBoss):
            if not self.boss_defeated:
                self.boss_defeated = True
                self.gold += 60
                self.player.stat_bonuses['vitality'] = self.player.stat_bonuses.get('vitality', 0) + 2
                self.player.recalculate_stats()
                self.player.hp = self.player.max_hp
                if self.player.add_xp(150):
                    self._on_level_up()
                self.toast, self.toast_timer = 'Сердце цветения: +2 живости, 60 монет и 150 опыта!', 4.0
                self._spawn_hit_sparks(enemy.x, enemy.y-35, 20, (255, 190, 150))
                self._save_game(toast=False)
            return
        if not isinstance(enemy, MeadowEnemy):
            super()._kill_enemy(enemy)
            return
        self._spawn_hit_sparks(enemy.x, enemy.y-15, 12, enemy.color)
        self._spawn_coins(enemy.x, enemy.y)
        if self.player.add_xp(40):
            self._on_level_up()
        if self.quest_status == 'active':
            self.quest_kills = min(QUEST_GOAL, self.quest_kills + 1)
            if self.quest_kills == QUEST_GOAL:
                self.quest_status = 'ready'
                self.toast, self.toast_timer = 'Поручение выполнено — вернись к разведчице.', 3.0
            else:
                self.toast, self.toast_timer = f'Угроза на поляне: {self.quest_kills}/{QUEST_GOAL}', 2.0
            self._save_game(toast=False)

    def handle_event(self, event):
        if self.quest_open:
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                self.quest_open = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_1:
                if self.quest_status == 'available':
                    self.quest_status = 'active'
                    self.toast, self.toast_timer = 'Поручение принято', 2.0
                elif self.quest_status == 'ready':
                    self.quest_status = 'complete'
                    self.gold += 20
                    if self.player.add_xp(60):
                        self._on_level_up()
                    self.toast, self.toast_timer = 'Награда: 20 монет и 60 опыта', 3.0
                self.quest_open = False
                self._save_game(toast=False)
            return
        if self.merchant_open:
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                self.merchant_open = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_1:
                if self.gold >= 5:
                    self.gold -= 5
                    self.player.potion_count += 1
                    self.toast, self.toast_timer = 'Получено зелье здоровья', 2.0
                    self._save_game(toast=False)
                else:
                    self.toast, self.toast_timer = 'Недостаточно монет', 2.0
            return
        if (not self.paused and not self.inventory_open and not self.stat_choice_menu
                and not self.skill_choice_menu and not self.debug_open and self.debug_password is None
                and self.player.mode == 'travel' and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1):
            qx, qy = QUEST_GIVER
            quest_rect = pygame.Rect(qx-self.camera.x-35, qy-self.camera.y-90, 70, 110)
            if quest_rect.collidepoint(event.pos):
                if math.hypot(self.player.x-qx, self.player.y-qy) <= 120:
                    self.quest_open = True
                else:
                    self.toast, self.toast_timer = 'Подойди ближе к разведчице.', 1.5
                return
            for mx, my in (MERCHANT, SECOND_MERCHANT):
                rect = pygame.Rect(mx-self.camera.x-35, my-self.camera.y-90, 70, 110)
                if rect.collidepoint(event.pos):
                    if math.hypot(self.player.x-mx, self.player.y-my) <= 120:
                        self.shop_location = (mx, my)
                        self.merchant_open = True
                    else:
                        self.toast, self.toast_timer = 'Подойди ближе к торговцу.', 1.5
                    return
        super().handle_event(event)

    def update(self, dt):
        if self.merchant_open or self.quest_open:
            return
        super().update(dt)
        if self.paused or self.debug_open or self.debug_password is not None or self.next_state:
            return
        for i, home in enumerate((ARENA_CENTER, SECOND_ARENA)):
            self.spawn_timers[i] -= dt
            alive = sum(1 for e in self.enemies if isinstance(e, MeadowEnemy) and e.alive and e.home == home)
            if self.spawn_timers[i] <= 0 and alive < 4:
                self.spawn_timers[i] = 6.0
                angle = random.uniform(0, math.tau)
                distance = random.uniform(120, 280)
                species = list(MONSTERS)[self.spawn_index % len(MONSTERS)]
                self.spawn_index += 1
                enemy = MeadowEnemy(home[0] + math.cos(angle)*distance,
                                    home[1] + math.sin(angle)*distance, species, home)
                if i == 1:
                    enemy.max_hp = enemy.hp = int(enemy.max_hp * 1.3)
                    enemy.enemy_level = 3
                self.enemies.append(enemy)
        if not self.boss_defeated and self.boss is None and math.hypot(
                self.player.x-BOSS_CENTER[0], self.player.y-BOSS_CENTER[1]) < 500:
            self.boss = MeadowBoss(*BOSS_CENTER)
            self.enemies.append(self.boss)
            self.toast, self.toast_timer = 'Хранитель цветения пробудился!', 3.0
        if self.boss and self.boss.alive and self.boss.summons_due:
            self.boss.summons_due = 0
            count = sum(1 for e in self.enemies if isinstance(e, MeadowEnemy) and e.home == BOSS_CENTER and e.alive)
            if count < 3:
                self.enemies.append(MeadowEnemy(self.boss.x-90, self.boss.y+90, 'thorn', BOSS_CENTER))
        self.enemies = [e for e in self.enemies if e.alive]

    def _draw_floor(self, screen):
        cam = self.camera
        screen.fill((46, 83, 62))
        tile = 100
        for x in range(int(cam.x)//tile*tile, int(cam.x+cam.screen_w)+tile, tile):
            for y in range(int(cam.y)//tile*tile, int(cam.y+cam.screen_h)+tile, tile):
                shade = ((x//tile*13 + y//tile*7) % 9)
                pygame.draw.rect(screen, (52+shade, 91+shade, 64+shade), (x-cam.x, y-cam.y, tile, tile))
        pygame.draw.rect(screen, (154, 135, 98), (-cam.x, 800-cam.y, 6800, 200), border_radius=55)
        pygame.draw.rect(screen, (179, 157, 111), (-cam.x, 810-cam.y, 6800, 180), border_radius=55)
        for home, color in ((ARENA_CENTER, (77, 111, 65)), (SECOND_ARENA, (91, 115, 66)),
                            (BOSS_CENTER, (100, 120, 78))):
            pygame.draw.ellipse(screen, color, (home[0]-330-cam.x, home[1]-320-cam.y, 660, 640))
        pygame.draw.ellipse(screen, (210, 180, 142), (BOSS_CENTER[0]-330-cam.x, BOSS_CENTER[1]-320-cam.y, 660, 640), 4)
        for x, y, col in self.flowers:
            sx, sy = int(x-cam.x), int(y-cam.y)
            if -10 < sx < cam.screen_w+10 and -10 < sy < cam.screen_h+10 and not 795 < y < 1005:
                pygame.draw.line(screen, (39, 106, 55), (sx,sy+4), (sx,sy), 2)
                pygame.draw.circle(screen, [(245, 225, 170), (240, 155, 165), (175, 190, 240)][col], (sx,sy), 3)
        for x, y in self.trees:
            sx, sy = int(x-cam.x), int(y-cam.y)
            pygame.draw.ellipse(screen, (37, 64, 45), (sx-50, sy-12, 100, 25))
            pygame.draw.rect(screen, (92, 64, 43), (sx-10, sy-85, 20, 85), border_radius=5)
            for dx, dy, r in ((-25,-90,32), (20,-95,37), (0,-115,40)):
                pygame.draw.circle(screen, (37, 105, 62), (sx+dx, sy+dy), r)
                pygame.draw.circle(screen, (65, 143, 76), (sx+dx-6, sy+dy-7), r-10)
        self._draw_village(screen)

    def _draw_village(self, screen):
        cam = self.camera
        for x, y in ((950, 650), (1320, 650), (3450, 650), (3820, 650)):
            sx, sy = int(x-cam.x), int(y-cam.y)
            pygame.draw.ellipse(screen, (66, 75, 55), (sx-100, sy-15, 200, 35))
            pygame.draw.rect(screen, (192, 170, 125), (sx-70, sy-105, 140, 105), border_radius=5)
            pygame.draw.polygon(screen, (124, 78, 65), [(sx-85, sy-105), (sx, sy-175), (sx+85, sy-105)])
            pygame.draw.rect(screen, (84, 62, 50), (sx-15, sy-52, 30, 52), border_radius=4)
            pygame.draw.rect(screen, (170, 218, 205), (sx+30, sy-80, 25, 25))
        for mx, my in (MERCHANT, SECOND_MERCHANT):
            x, y = int(mx-cam.x), int(my-cam.y)
            pygame.draw.ellipse(screen, (40, 54, 40), (x-20, y-7, 40, 14))
            pygame.draw.circle(screen, (225, 189, 150), (x, y-42), 12)
            pygame.draw.rect(screen, (127, 86, 110), (x-14, y-29, 28, 30), border_radius=8)
            name = get_font(15, bold=True).render('Торговец', True, (255, 235, 175))
            screen.blit(name, name.get_rect(center=(x, y-70)))
        x, y = int(QUEST_GIVER[0]-cam.x), int(QUEST_GIVER[1]-cam.y)
        pygame.draw.ellipse(screen, (40, 54, 40), (x-20, y-7, 40, 14))
        pygame.draw.circle(screen, (225, 189, 150), (x, y-42), 12)
        pygame.draw.rect(screen, (65, 105, 130), (x-14, y-29, 28, 30), border_radius=8)
        label = get_font(15, bold=True).render('Разведчица', True, (240, 235, 195))
        screen.blit(label, label.get_rect(center=(x, y-70)))
        mark = '!' if self.quest_status in ('available', 'ready') else '?' if self.quest_status == 'active' else ''
        if mark:
            symbol = get_font(24, bold=True).render(mark, True, (255, 220, 95))
            screen.blit(symbol, symbol.get_rect(center=(x, y-95)))

    def _draw_walls(self, screen):
        pass

    def draw(self, screen):
        super().draw(screen)
        if self.quest_open:
            w, h = screen.get_size()
            dim = pygame.Surface((w, h), pygame.SRCALPHA)
            dim.fill((0, 0, 0, 165))
            screen.blit(dim, (0, 0))
            box = pygame.Rect(w//2-340, h//2-130, 680, 260)
            pygame.draw.rect(screen, (38, 34, 40), box, border_radius=10)
            pygame.draw.rect(screen, (215, 185, 115), box, 3, border_radius=10)
            if self.quest_status == 'available':
                lines = ['Разведчица: Дорога к поляне стала опасной.',
                         'Помоги другим игрокам: победи трёх существ на востоке.',
                         'Награда: 20 монет и 60 опыта.', '1 — принять поручение']
            elif self.quest_status == 'active':
                lines = ['Разведчица: Будь осторожен — здесь всё по-настоящему.',
                         f'Побеждено существ: {self.quest_kills}/{QUEST_GOAL}.',
                         'Арена находится к востоку от деревни.']
            elif self.quest_status == 'ready':
                lines = ['Разведчица: Ты вернулся! Дорога стала безопаснее.',
                         'Спасибо. Держи обещанную награду.', '1 — получить награду']
            else:
                lines = ['Разведчица: Спасибо за помощь. Береги себя за пределами деревни.']
            for i, line in enumerate(lines):
                label = get_font(18).render(line, True, (245, 225, 190))
                screen.blit(label, (box.x+25, box.y+25+i*38))
            screen.blit(get_font(15).render('Esc — закрыть', True, (190, 180, 160)), (box.x+25, box.bottom-32))
        elif self.merchant_open:
            w, h = screen.get_size()
            overlay = pygame.Surface((w, h), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 150))
            screen.blit(overlay, (0, 0))
            box = pygame.Rect(w//2-260, h//2-100, 520, 200)
            pygame.draw.rect(screen, (38, 34, 40), box, border_radius=10)
            pygame.draw.rect(screen, (215, 185, 115), box, 3, border_radius=10)
            for i, text in enumerate(('Торговец деревни', '1 — зелье здоровья: 5 монет', 'Esc — закрыть')):
                label = get_font(21 if i < 2 else 16).render(text, True, (245, 225, 180))
                screen.blit(label, (box.x+30, box.y+25+i*48))
        elif not self.paused and not self.debug_open:
            if self.quest_status == 'active':
                text = f'Поручение: существа на поляне {self.quest_kills}/{QUEST_GOAL} — арена к востоку.'
            elif self.quest_status == 'ready':
                text = 'Поручение выполнено — вернись к разведчице в деревню.'
            elif self.player.x > 5600 and not self.boss_defeated:
                text = 'Впереди — Хранитель цветения. В третьей фазе уворачивайся от снарядов!'
            elif self.player.x > 5600:
                text = 'Хранитель побеждён. Дальше будет путь к тронному залу.'
            elif self.player.x > 3200:
                text = 'Вторая деревня и восточная арена. Впереди — Хранитель цветения.'
            else:
                text = 'Летний луг: деревня у дороги, арена на востоке. В путешествии нажимай ЛКМ на NPC.'
            label = get_font(16, bold=True).render(text, True, (255, 239, 200))
            bg = label.get_rect(midtop=(screen.get_width()//2, 75)).inflate(20, 12)
            pygame.draw.rect(screen, (37, 46, 36), bg, border_radius=6)
            screen.blit(label, label.get_rect(center=bg.center))
