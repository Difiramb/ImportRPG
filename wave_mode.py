import math
import random

import pygame
import audio

from assets import get_font
from chapter_one import MeadowEnemy, MONSTERS
from game_state import GameState, Player, Obstacle
from meadow_boss import MeadowBoss
from wave_weapons import WavePlayer, WeaponProjectile, WEAPONS
from wave_bosses import WaveBoss, BOSSES, MAIN_BOSSES
from weapon_art import draw_weapon
from wave_enemies import VARIANTS, WaveVariant


DIFFICULTIES = {
    'easy': {'name': 'Лёгкая', 'hp': .75, 'damage': .75, 'count': .8},
    'normal': {'name': 'Обычная', 'hp': 1.0, 'damage': 1.0, 'count': 1.0},
    'hard': {'name': 'Сложная', 'hp': 1.4, 'damage': 1.3, 'count': 1.2},
}
ARENA_CENTER = (1400, 1100)
ARENA_RADIUS = 730
THEMES = [
    ('Летняя поляна', (58, 102, 66), (88, 130, 77)),
    ('Осеннее болото', (83, 73, 52), (120, 98, 63)),
    ('Снежная вершина', (93, 113, 125), (152, 174, 183)),
]


class WaveState(GameState):
    arena_center = ARENA_CENTER
    arena_radius = ARENA_RADIUS
    disable_mana_regen = True

    def __init__(self, game, slot_index=None, save_data=None):
        super().__init__(game, slot_index, save_data)
        data = save_data or {}
        wave_data = data.get('waves', {})
        self.wave = max(1, int(wave_data.get('wave', 1)))
        self.difficulty = data.get('difficulty', 'normal')
        if self.difficulty not in DIFFICULTIES:
            self.difficulty = 'normal'
        self.upgrade_pending = bool(wave_data.get('upgrade_pending', False))
        self.victory = bool(wave_data.get('victory', False))
        self.endless = bool(wave_data.get('endless', False))
        self.final_defeated = bool(wave_data.get('final_defeated', False))
        saved_boss = wave_data.get('boss_kind')
        self.boss_kind = saved_boss if saved_boss in BOSSES else None
        if self.wave == 100:
            self.boss_kind = 'final'
        elif self.wave % 10 == 0 and self.boss_kind not in MAIN_BOSSES:
            self.boss_kind = random.choice(MAIN_BOSSES)
        elif self.wave % 10 != 0:
            self.boss_kind = None
        self.weapon_choice_pending = bool(wave_data.get('weapon_choice_pending', False))
        weapon = wave_data.get('weapon', 'sword')
        weapon = weapon if weapon in WEAPONS else 'sword'
        slots = wave_data.get('weapon_slots', [weapon, 'shield'])
        if not isinstance(slots, list) or len(slots) != 2 or any(k not in WEAPONS for k in slots):
            slots = [weapon, 'shield']
        self.weapon_slots = slots[:]
        owned = wave_data.get('owned_weapons', slots)
        self.owned_weapons = list(dict.fromkeys(k for k in owned if k in WEAPONS)) if isinstance(owned, list) else slots[:]
        for key in slots:
            if key not in self.owned_weapons:
                self.owned_weapons.append(key)
        self.shop_open = False
        self.mana_potions = max(0, int(wave_data.get('mana_potions', 0)))
        self.weapon_inventory_open = False
        self.bonus_waves = max(0, int(wave_data.get('bonus_waves', 0)))
        self.bonus_damage = max(0, int(wave_data.get('bonus_damage', 0)))
        self.break_timer = max(0.0, float(wave_data.get('break_timer', 30.0)))
        self.active_slot = 1 if wave_data.get('active_slot') == 1 else 0
        self.weapon_levels = {key: max(1, int(value)) for key, value in wave_data.get('weapon_levels', {}).items() if key in WEAPONS}
        self.player.weapon = self.weapon_slots[self.active_slot]
        self.secondary_held = False
        self.secondary_cooldown = 0.0
        self.player.weapon_state = self
        self.spear_projectile = None
        spear = wave_data.get('spear_location')
        if isinstance(spear, list) and len(spear) == 2:
            self.spear_projectile = WeaponProjectile(self, float(spear[0]), float(spear[1]), 0, 0, 'spear')
            self.spear_projectile.landed = True
            self.effects.append(self.spear_projectile)
        self.queue = []
        self.spawn_timer = 0.7
        self.wave_started = False
        self.player.mode = 'combat'
        self.player.x, self.player.y = ARENA_CENTER
        self.camera.follow(*ARENA_CENTER, self.world['width'], self.world['height'])
        if not self.upgrade_pending and not self.weapon_choice_pending and not self.victory and not wave_data.get('intermission', False):
            self._start_wave()

    def _generate_world(self):
        self.world = {'width': 2800, 'height': 2200, 'wall': 100}
        self.player = WavePlayer(*ARENA_CENTER)
        self.obstacles = [Obstacle(ARENA_CENTER[0]+dx, ARENA_CENTER[1]+dy, 'barrel')
                          for dx, dy in ((-310,-220), (300,-230), (-300,250), (320,240))]
        self.enemies = []
        self.effects, self.particles, self.floating_texts = [], [], []
        self.coins, self.energy_concentrates = [], []

    def _collect_save(self):
        data = super()._collect_save()
        data['game_mode'] = 'waves'
        data['difficulty'] = self.difficulty
        data['waves'] = {'wave': self.wave, 'upgrade_pending': self.upgrade_pending,
                         'weapon_choice_pending': self.weapon_choice_pending,
                         'weapon': self.player.weapon, 'weapon_slots': list(self.weapon_slots),
                         'active_slot': self.active_slot, 'weapon_levels': dict(self.weapon_levels),
                         'owned_weapons': list(self.owned_weapons), 'break_timer': self.break_timer,
                         'bonus_waves': self.bonus_waves, 'bonus_damage': self.bonus_damage,
                         'mana_potions': self.mana_potions,
                         'intermission': not self.wave_started and not self.victory,
                         'victory': self.victory, 'endless': self.endless,
                         'boss_kind': self.boss_kind, 'final_defeated': self.final_defeated,
                         'spear_location': ([self.spear_projectile.x, self.spear_projectile.y]
                                            if self.spear_projectile else None)}
        data['chapter'] = f'Волны — {THEMES[((self.wave-1)//10) % len(THEMES)][0]}'
        data['progress'] = self.wave
        return data

    def _start_wave(self):
        self.wave_started = True
        self.spawn_timer = .8
        count = max(3, min(30, int((4 + self.wave * .8) * DIFFICULTIES[self.difficulty]['count'])))
        pool = list(MONSTERS) + (list(VARIANTS) if self.wave >= 5 else [])
        self.queue = [random.choice(pool) for _ in range(count)]
        if self.wave % 10 == 0 and not (self.wave == 100 and self.final_defeated):
            if self.wave == 100:
                self.boss_kind = 'final'
            elif self.boss_kind not in MAIN_BOSSES:
                self.boss_kind = random.choice(MAIN_BOSSES)
            self.queue.append('boss')
        elif self.wave % 10 != 0:
            self.boss_kind = None
        audio.play_category('waves', self.game.settings.music_volume, force=True)
        self.toast = f'Волна {self.wave}' + (' — босс!' if self.wave % 10 == 0 else '')
        self.toast_timer = 2.0

    def _spawn_enemy(self, kind):
        angle = random.uniform(0, math.tau)
        x = ARENA_CENTER[0] + math.cos(angle) * (ARENA_RADIUS - 45)
        y = ARENA_CENTER[1] + math.sin(angle) * (ARENA_RADIUS - 45)
        config = DIFFICULTIES[self.difficulty]
        scale = 1 + .10 * (self.wave-1)
        if kind == 'boss':
            audio.play_category('boss', self.game.settings.music_volume)
            enemy = WaveBoss(x, y, self.boss_kind or random.choice(MAIN_BOSSES))
            enemy.origin = ARENA_CENTER
            enemy.max_hp = enemy.hp = int(900 * config['hp'] * (1 + .045 * (self.wave-10)))
            enemy.damage_multiplier = config['damage'] * (1 + .025 * (self.wave-1))
        else:
            enemy = (WaveVariant(x, y, kind, ARENA_CENTER) if kind in VARIANTS
                     else MeadowEnemy(x, y, kind, ARENA_CENTER))
            enemy.leash_radius = ARENA_RADIUS + 50
            enemy.max_hp = enemy.hp = int(enemy.max_hp * config['hp'] * scale)
            enemy.damage = max(1, int(enemy.damage * config['damage'] * (1 + .035 * (self.wave-1))))
            enemy.enemy_level = min(1 + self.wave // 5, 20)
        self.enemies.append(enemy)

    def _kill_enemy(self, enemy):
        super()._kill_enemy(enemy)
        if isinstance(enemy, WaveBoss) and enemy.kind == 'final' and not self.final_defeated:
            self.final_defeated = True
            self.toast, self.toast_timer = 'Архонт побеждён! Осталось зачистить арену.', 3.0
            self._save_game(toast=False)

    def _choose_upgrade(self, index):
        if index == 0:
            self.player.stat_bonuses['strength'] = self.player.stat_bonuses.get('strength', 0) + 2
        elif index == 1:
            self.player.stat_bonuses['vitality'] = self.player.stat_bonuses.get('vitality', 0) + 2
        elif index == 2:
            self.player.stat_bonuses['knowledge'] = self.player.stat_bonuses.get('knowledge', 0) + 2
        else:
            return
        self.player.recalculate_stats()
        self.player.hp = min(self.player.max_hp, self.player.hp + self.player.max_hp * .2)
        self.upgrade_pending = False
        if (self.wave - 1) % 3 == 0:
            self.weapon_choice_pending = True
        self._save_game(toast=False)

    def _weapon_secondary(self, held):
        p = self.player
        p.blocking = held and p.weapon == 'shield'
        pressed = held and not self.secondary_held
        self.secondary_held = held
        if not pressed or self.secondary_cooldown > 0 or p.weapon == 'shield':
            return
        mx, my = pygame.mouse.get_pos()
        p.aim_angle = math.atan2(my + self.camera.y - p.y, mx + self.camera.x - p.x)
        if p.weapon == 'spear':
            if self.spear_projectile is not None:
                self.toast, self.toast_timer = 'Подбери копьё', 1.2
                return
            self.spear_projectile = WeaponProjectile(self, p.x, p.y, p.aim_angle,
                                                    int(p.base_damage * 1.8), 'spear')
            self.effects.append(self.spear_projectile)
        elif p.weapon == 'bow':
            for offset in (-.17, 0, .17):
                self.effects.append(WeaponProjectile(self, p.x, p.y, p.aim_angle + offset,
                                                     int(p.base_damage * .75), 'arrow'))
        elif p.weapon in ('katana', 'rapier'):
            if not p.dash_state and not p.roll_state:
                p.dash_state = {'dirx': math.cos(p.aim_angle), 'diry': math.sin(p.aim_angle),
                                'remaining': 145 if p.weapon == 'katana' else 100,
                                'speed': 650.0, 'hit': set(), 'damage': int(p.base_damage * 1.1),
                                'empower': True}
        else:
            radius = 135 if p.weapon == 'hammer' else 110
            effect, hits = p._do_attack(self.enemies, self.obstacles, 1.8 if p.weapon == 'hammer' else 1.3,
                                        radius, math.tau, effect_color=WEAPONS[p.weapon]['color'], effect_dur=.4)
            self.effects.append(effect)
            self._apply_hits(hits)
        self.secondary_cooldown = 3.0

    def _buy(self, action):
        prices = {'health': 6, 'mana': 6, 'temporary': 12, 'strength': 25}
        price = prices.get(action, 20 if action not in self.owned_weapons else 20 + 10 * self.weapon_levels.get(action, 1))
        if self.gold < price:
            self.toast, self.toast_timer = 'Недостаточно монет', 2.0
            return
        if action == 'health':
            self.player.potion_count += 1
        elif action == 'mana':
            self.mana_potions += 1
        elif action == 'temporary':
            self.bonus_damage += 1
            self.bonus_waves = max(self.bonus_waves, 3)
        elif action == 'strength':
            self.player.stat_bonuses['strength'] += 1
            self.player.recalculate_stats()
        elif action in WEAPONS:
            if action not in self.owned_weapons:
                self.owned_weapons.append(action)
            else:
                self.weapon_levels[action] = self.weapon_levels.get(action, 1) + 1
        else:
            return
        self.gold -= price
        self.toast, self.toast_timer = 'Покупка совершена', 1.5
        self._save_game(toast=False)

    def _panel_layout(self):
        w, h = self.game.screen.get_size()
        box = pygame.Rect(w//2-440, h//2-260, 880, 520)
        items = [pygame.Rect(box.x+20+(i%4)*210, box.y+70+(i//4)*115, 198, 100) for i in range(4)]
        weapons = [pygame.Rect(box.x+20+(i%4)*210, box.y+200+(i//4)*115, 198, 100) for i in range(7)]
        close = pygame.Rect(box.right-125, box.bottom-48, 105, 32)
        return box, items, weapons, close

    def _select_slot(self, index):
        self.active_slot = index
        self.player.weapon = self.weapon_slots[index]
        self.player.weapon_combo = 0
        self.player.blocking = False

    def _equip(self, index):
        if index < 0 or index >= len(self.owned_weapons):
            return
        key = self.owned_weapons[index]
        other = 1-self.active_slot
        if self.weapon_slots[other] == key:
            self.weapon_slots[other] = self.weapon_slots[self.active_slot]
        self.weapon_slots[self.active_slot] = key
        self._select_slot(self.active_slot)
        self._save_game(toast=False)

    def handle_event(self, event):
        if self.shop_open:
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                self.player.lmb_pressed = True
                _, items, weapons, close = self._panel_layout()
                if close.collidepoint(event.pos):
                    self.shop_open = False
                    audio.play_category('waves', self.game.settings.music_volume)
                for rect, action in zip(items, ('health', 'mana', 'temporary', 'strength')):
                    if rect.collidepoint(event.pos):
                        self._buy(action)
                for rect, action in zip(weapons, WEAPONS):
                    if rect.collidepoint(event.pos):
                        self._buy(action)
                return
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.shop_open = False
                    audio.play_category('waves', self.game.settings.music_volume)
                elif event.key == pygame.K_SPACE:
                    self.shop_open = False
                    self.break_timer = 0
                    audio.play_category('waves', self.game.settings.music_volume)
                elif pygame.K_1 <= event.key <= pygame.K_4:
                    self._buy(('health', 'mana', 'temporary', 'strength')[event.key-pygame.K_1])
                elif pygame.K_F1 <= event.key <= pygame.K_F7:
                    self._buy(list(WEAPONS)[event.key-pygame.K_F1])
            return
        if self.weapon_inventory_open:
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                self.player.lmb_pressed = True
                box, items, weapons, close = self._panel_layout()
                if close.collidepoint(event.pos):
                    self.weapon_inventory_open = False
                for i in range(2):
                    if items[i].collidepoint(event.pos):
                        self._select_slot(i)
                for i, rect in enumerate(weapons):
                    if rect.collidepoint(event.pos):
                        self._equip(i)
                return
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_ESCAPE, pygame.K_t):
                    self.weapon_inventory_open = False
                elif event.key in (pygame.K_1, pygame.K_2):
                    self._select_slot(event.key - pygame.K_1)
                elif pygame.K_F1 <= event.key <= pygame.K_F7:
                    index = event.key - pygame.K_F1
                    self._equip(index)
            return
        if (not self.paused and not self.debug_open and not self.stat_choice_menu and not self.skill_choice_menu
                and event.type == pygame.KEYDOWN and event.key == pygame.K_f):
            if self.mana_potions > 0 and self.player.focus < self.player.focus_max:
                self.mana_potions -= 1
                self.player.focus = min(self.player.focus_max, self.player.focus + 50)
                self.toast, self.toast_timer = 'Зелье маны: +50', 1.5
            else:
                self.toast, self.toast_timer = 'Нет зелья маны или мана полная', 1.5
            return
        if (not self.paused and not self.debug_open and not self.stat_choice_menu and not self.skill_choice_menu
                and event.type == pygame.KEYDOWN and event.key == pygame.K_i):
            self.inventory_open = not self.inventory_open
            return
        if (not self.paused and not self.debug_open and not self.stat_choice_menu and not self.skill_choice_menu
                and not self.inventory_open and event.type == pygame.KEYDOWN and event.key == pygame.K_t):
            self.weapon_inventory_open = True
            return
        if (not self.wave_started and not self.upgrade_pending and not self.weapon_choice_pending
                and not self.paused and not self.debug_open and self.debug_password is None
                and not self.inventory_open and not self.stat_choice_menu and not self.skill_choice_menu
                and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
                and math.hypot(self.player.x-ARENA_CENTER[0], self.player.y-ARENA_CENTER[1]) < 150
                and pygame.Rect(ARENA_CENTER[0]-self.camera.x-45, ARENA_CENTER[1]-self.camera.y-85, 90, 100).collidepoint(event.pos)):
            self.shop_open = True
            audio.play_category('shop', self.game.settings.music_volume)
            return
        if (not self.wave_started and not self.victory and event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE
                and not self.paused and not self.debug_open and self.debug_password is None
                and not self.inventory_open and not self.stat_choice_menu and not self.skill_choice_menu):
            self.upgrade_pending = self.weapon_choice_pending = False
            self.break_timer = 0
            return
        if self.victory and not self.paused:
            if event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN:
                self.victory = False
                self.endless = True
                self.wave = 101
                self.break_timer = 30.0
                self.upgrade_pending = True
                self._save_game(toast=False)
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                super().handle_event(event)
            return
        if self.weapon_choice_pending and not self.paused and not self.debug_open and self.debug_password is None:
            index = None
            if event.type == pygame.KEYDOWN and pygame.K_1 <= event.key <= pygame.K_7:
                index = event.key - pygame.K_1
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                w, h = self.game.screen.get_size()
                for i in range(len(WEAPONS)):
                    if pygame.Rect(w//2-365, h//2-181+i*48, 730, 48).collidepoint(event.pos):
                        index = i
                        break
            if index is not None:
                chosen = list(WEAPONS)[index]
                if chosen in self.weapon_slots:
                    self.weapon_levels[chosen] = self.weapon_levels.get(chosen, 1) + 1
                    self.active_slot = self.weapon_slots.index(chosen)
                else:
                    self.weapon_slots[self.active_slot] = chosen
                if chosen not in self.owned_weapons:
                    self.owned_weapons.append(chosen)
                self._select_slot(self.active_slot)
                self.weapon_choice_pending = False
                if self.wave == 1:
                    self._start_wave()
                self._save_game(toast=False)
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                super().handle_event(event)
            return
        if self.upgrade_pending and not self.paused and not self.debug_open and self.debug_password is None:
            if event.type == pygame.KEYDOWN and event.key in (pygame.K_1, pygame.K_2, pygame.K_3):
                self._choose_upgrade(event.key - pygame.K_1)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                w, h = self.game.screen.get_size()
                for i in range(3):
                    if pygame.Rect(w//2-305, h//2-85+i*50, 610, 45).collidepoint(event.pos):
                        self._choose_upgrade(i)
                        break
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                super().handle_event(event)
            return
        if (event.type == pygame.KEYDOWN and self._matches_key(event, 'quick_weapon')
                and not self.paused and not self.debug_open and self.debug_password is None
                and not self.inventory_open and not self.stat_choice_menu and not self.skill_choice_menu):
            self._select_slot(1 - self.active_slot)
            self.toast, self.toast_timer = WEAPONS[self.player.weapon]['name'], 1.0
            return
        super().handle_event(event)

    def _sync_cursor(self):
        visible = bool(self.shop_open or self.weapon_inventory_open or self.upgrade_pending
                       or self.weapon_choice_pending or self.victory or not self.wave_started
                       or self.inventory_open or self.stat_choice_menu or self.skill_choice_menu
                       or self.paused or self.debug_open or self.debug_password is not None)
        if visible != self._mouse_visible:
            pygame.mouse.set_visible(visible)
            self._mouse_visible = visible

    def update(self, dt):
        self._sync_cursor()
        if self.victory and not self.paused:
            return
        if not self.wave_started and not self.paused and not self.debug_open and self.debug_password is None:
            self.break_timer = max(0.0, self.break_timer - dt)
            if self.break_timer <= 0:
                self.upgrade_pending = self.weapon_choice_pending = False
                self.shop_open = False
                self.weapon_inventory_open = False
                self._start_wave()
                self._sync_cursor()
                self._save_game(toast=False)
            elif self.upgrade_pending or self.weapon_choice_pending:
                return
        if self.stat_choice_menu or self.skill_choice_menu or self.inventory_open or self.weapon_inventory_open:
            if not self._mouse_visible:
                pygame.mouse.set_visible(True)
                self._mouse_visible = True
            if not self.wave_started:
                return
        self.secondary_cooldown = max(0, self.secondary_cooldown - dt)
        previous_inventory = self.inventory_open
        if self.weapon_inventory_open or self.shop_open:
            self.inventory_open = True
        try:
            super().update(dt)
        finally:
            self.inventory_open = previous_inventory
            self._sync_cursor()
        if self.paused or self.debug_open or self.debug_password is not None or self.next_state:
            return
        dx, dy = self.player.x-ARENA_CENTER[0], self.player.y-ARENA_CENTER[1]
        distance = math.hypot(dx, dy)
        if distance > ARENA_RADIUS:
            self.player.x = ARENA_CENTER[0] + dx / distance * ARENA_RADIUS
            self.player.y = ARENA_CENTER[1] + dy / distance * ARENA_RADIUS
            self.player.dash_state = self.player.roll_state = None
            self.camera.follow(self.player.x, self.player.y, self.world['width'], self.world['height'])
        self.spawn_timer -= dt
        if self.queue and self.spawn_timer <= 0:
            if self.queue[0] == 'boss':
                self._save_game(toast=False)
            self._spawn_enemy(self.queue.pop(0))
            self.spawn_timer = .55
        for boss in [e for e in self.enemies if isinstance(e, MeadowBoss) and e.alive]:
            if boss.summons_due:
                boss.summons_due = 0
                if sum(isinstance(e, MeadowEnemy) and e.alive for e in self.enemies) < 8:
                    self._spawn_enemy(boss.config['minion'] if isinstance(boss, WaveBoss) else 'thorn')
        self.enemies = [e for e in self.enemies if e.alive]
        if self.wave_started and not self.queue and not self.enemies:
            self.wave_started = False
            self.gold += 5 + (self.wave + 1) // 5
            if self.wave == 100:
                self.victory = True
                self.upgrade_pending = False
            else:
                if self.bonus_waves > 0:
                    self.bonus_waves -= 1
                    if self.bonus_waves == 0:
                        self.bonus_damage = 0
                self.wave += 1
                self.boss_kind = None
                self.upgrade_pending = True
                self.break_timer = 30.0
            self._save_game(toast=False)

    def _draw_floor(self, screen):
        screen.fill((12, 17, 23))
        name, dark, light = THEMES[((self.wave-1)//10) % len(THEMES)]
        x, y = int(ARENA_CENTER[0]-self.camera.x), int(ARENA_CENTER[1]-self.camera.y)
        pygame.draw.circle(screen, dark, (x, y), ARENA_RADIUS+32)
        pygame.draw.circle(screen, light, (x, y), ARENA_RADIUS+20, 4)
        pygame.draw.circle(screen, light, (x, y), 130, 2)
        glow = pygame.Surface((180, 180), pygame.SRCALPHA)
        for radius, alpha in ((85, 15), (60, 25), (35, 45)):
            pygame.draw.circle(glow, (70, 165, 255, alpha), (90, 90), radius)
        screen.blit(glow, (x-90, y-90))
        pygame.draw.ellipse(screen, (48, 55, 64), (x-27, y-9, 54, 18))
        pygame.draw.line(screen, (125, 100, 85), (x-20, y), (x+20, y-4), 5)
        flicker = int(pygame.time.get_ticks()/180) % 5
        pygame.draw.polygon(screen, (65, 145, 255), [(x-12,y-3),(x-7,y-24),(x,y-38-flicker),(x+12,y-3)])
        pygame.draw.polygon(screen, (180, 240, 255), [(x-5,y-3),(x,y-23),(x+6,y-3)])
        for i in range(8):
            a = i * math.tau / 8
            points = [(int(x+math.cos(a)*135), int(y+math.sin(a)*135)),
                      (int(x+math.cos(a+.12)*175), int(y+math.sin(a+.12)*175)),
                      (int(x+math.cos(a-.12)*175), int(y+math.sin(a-.12)*175))]
            pygame.draw.polygon(screen, light, points, 2)
        for i in range(64):
            a = i * 2.4
            r = 230 + (i * 71) % 450
            px, py = int(x+math.cos(a)*r), int(y+math.sin(a)*r)
            pygame.draw.ellipse(screen, light, (px, py, 5 + i % 7, 3))
        for i in range(24):
            a = i*math.tau/24
            p = (int(x+math.cos(a)*(ARENA_RADIUS+15)), int(y+math.sin(a)*(ARENA_RADIUS+15)))
            pygame.draw.circle(screen, light, p, 5)

    def _draw_walls(self, screen):
        pass

    def draw(self, screen):
        super().draw(screen)
        if self.paused or self.debug_open or self.debug_password is not None:
            return
        name = THEMES[((self.wave-1)//10) % len(THEMES)][0]
        remaining = len(self.queue) + sum(1 for e in self.enemies if e.alive)
        text = f'Волна {self.wave}  •  {name}  •  Врагов: {remaining}  •  {DIFFICULTIES[self.difficulty]["name"]}'
        label = get_font(18, bold=True).render(text, True, (255, 235, 190))
        rect = label.get_rect(midtop=(screen.get_width()//2, 72)).inflate(24, 12)
        pygame.draw.rect(screen, (25, 25, 33), rect, border_radius=6)
        pygame.draw.rect(screen, (185, 150, 95), rect, 2, border_radius=6)
        screen.blit(label, label.get_rect(center=rect.center))
        weapon_text = 'Q: ' + ' / '.join(('▶ ' if i == self.active_slot else '') + WEAPONS[key]['name'] + f' ур.{self.weapon_levels.get(key, 1)}' for i, key in enumerate(self.weapon_slots))
        if self.player.weapon == 'spear' and self.spear_projectile:
            weapon_text += ' — копьё вне руки'
        text = get_font(16, bold=True).render(weapon_text, True, (255, 230, 175))
        screen.blit(text, text.get_rect(midbottom=(screen.get_width()//2, screen.get_height()-125)))
        if not self.wave_started and not self.victory:
            hint = get_font(16, bold=True).render(f'Передышка: {self.break_timer:.0f}с • ЛКМ по костру — магазин • ПРОБЕЛ — начать', True, (195, 235, 255))
            screen.blit(hint, hint.get_rect(center=(screen.get_width()//2, 115)))
        if self.shop_open or self.weapon_inventory_open:
            overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 190))
            screen.blit(overlay, (0, 0))
            box, items, weapons, close = self._panel_layout()
            pygame.draw.rect(screen, (24, 32, 47), box, border_radius=12)
            pygame.draw.rect(screen, (100, 190, 230), box, 3, border_radius=12)
            title = (f'Синий костёр • монеты: {self.gold} • {self.break_timer:.0f}с' if self.shop_open
                     else 'Инвентарь: выбери слот, затем оружие')
            screen.blit(get_font(21, bold=True).render(title, True, (210, 235, 250)), (box.x+24, box.y+20))
            for i, rect in enumerate(items):
                if not self.shop_open and i >= 2:
                    continue
                pygame.draw.rect(screen, (42, 54, 72), rect, border_radius=8)
                pygame.draw.rect(screen, (235, 204, 130) if not self.shop_open and i == self.active_slot else (105, 160, 185), rect, 2, border_radius=8)
                if self.shop_open:
                    names = [('Зелье HP', '6 монет'), ('Зелье маны', '6 монет'), ('Урон на 3 волны', '12 монет'), ('Сила навсегда', '25 монет')]
                    pygame.draw.circle(screen, ((235,90,95), (85,160,245), (255,180,80), (220,200,130))[i], (rect.centerx, rect.y+25), 12)
                    line1, line2 = names[i]
                else:
                    key = self.weapon_slots[i]
                    draw_weapon(screen, (rect.centerx, rect.y+27), key, -.5, .65)
                    line1, line2 = f'Слот {i+1}', WEAPONS[key]['name']
                for j, text in enumerate((line1, line2)):
                    label = get_font(15).render(text, True, (225,235,245))
                    screen.blit(label, label.get_rect(center=(rect.centerx, rect.y+55+j*20)))
            keys = list(WEAPONS) if self.shop_open else self.owned_weapons
            for i, (rect, key) in enumerate(zip(weapons, keys)):
                pygame.draw.rect(screen, (42,54,72), rect, border_radius=8)
                pygame.draw.rect(screen, (105,160,185), rect, 1, border_radius=8)
                draw_weapon(screen, (rect.centerx, rect.y+28), key, -.5, .7)
                level = self.weapon_levels.get(key, 1)
                price = 20 if key not in self.owned_weapons else 20+10*level
                text = f'{WEAPONS[key]["name"]} ур.{level}' if key in self.owned_weapons else WEAPONS[key]['name']
                sub = (f'Улучшить: {price}' if key in self.owned_weapons else f'Купить: {price}') if self.shop_open else 'Нажми для экипировки'
                for j, value in enumerate((text, sub)):
                    label = get_font(14).render(value, True, (225,235,245))
                    screen.blit(label, label.get_rect(center=(rect.centerx, rect.y+56+j*20)))
            pygame.draw.rect(screen, (70,90,110), close, border_radius=5)
            text = get_font(15).render('Закрыть', True, (255,255,255))
            screen.blit(text, text.get_rect(center=close.center))
            return
        if self.victory:
            overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 190))
            screen.blit(overlay, (0, 0))
            title = get_font(36, bold=True).render('С Новым Годом, брат!', True, (255, 220, 145))
            hint = get_font(19).render('Enter — бесконечные волны • Esc — меню сохранения', True, (235, 225, 210))
            screen.blit(title, title.get_rect(center=(screen.get_width()//2, screen.get_height()//2-20)))
            screen.blit(hint, hint.get_rect(center=(screen.get_width()//2, screen.get_height()//2+35)))
            return
        if self.weapon_choice_pending:
            overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 200))
            screen.blit(overlay, (0, 0))
            box = pygame.Rect(screen.get_width()//2-390, screen.get_height()//2-235, 780, 470)
            pygame.draw.rect(screen, (31, 28, 39), box, border_radius=10)
            pygame.draw.rect(screen, (215, 180, 110), box, 3, border_radius=10)
            title = get_font(21, bold=True).render(f'1–7: выбрать оружие • осталось {self.break_timer:.0f}с • пробел: пропуск', True, (255, 220, 130))
            screen.blit(title, (box.x+25, box.y+20))
            for i, (key, info) in enumerate(WEAPONS.items()):
                y = box.y+78+i*48
                draw_weapon(screen, (box.x+55, y), key, -.45, .8)
                rank = f' ур.{self.weapon_levels.get(key, 1)}' if key in self.weapon_slots else ''
                label = get_font(16).render(f'{i+1}. {info["name"]}{rank}: {info["desc"]}', True, (235, 225, 205))
                screen.blit(label, (box.x+100, y-10))
            return
        if self.upgrade_pending:
            overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 190))
            screen.blit(overlay, (0, 0))
            box = pygame.Rect(screen.get_width()//2-330, screen.get_height()//2-160, 660, 320)
            pygame.draw.rect(screen, (31, 28, 39), box, border_radius=10)
            pygame.draw.rect(screen, (215, 180, 110), box, 3, border_radius=10)
            lines = [f'Волна {self.wave-1} пройдена • {self.break_timer:.0f}с • пробел: пропуск',
                     '1  Сила +2: повышает урон атак и навыков',
                     '2  Живость +2: повышает здоровье и броню',
                     '3  Знание +2: быстрее перезарядка навыков',
                     'После выбора восстанавливается 20% здоровья. Мана не регенерирует.']
            for i, line in enumerate(lines):
                color = (255, 220, 130) if i == 0 else (235, 225, 205)
                label = get_font(19 if i < 4 else 16).render(line, True, color)
                screen.blit(label, (box.x+25, box.y+30+i*50))
