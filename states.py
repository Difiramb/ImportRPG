import pygame
import math
import random
import saves
from assets import get_font, get_sprite, set_player_appearance, get_player_appearance
from ui import Button, Slider, key_display_name, ACTION_NAMES


# ---------------------------------------------------------------------------
#  Базовое состояние
# ---------------------------------------------------------------------------
class BaseState:
    def __init__(self, game):
        self.game = game
        self.next_state = None

    def handle_event(self, event): pass
    def update(self, dt): pass
    def draw(self, screen): pass


# ---------------------------------------------------------------------------
#  Заставка
# ---------------------------------------------------------------------------
class SplashState(BaseState):
    def __init__(self, game):
        super().__init__(game)
        self.timer = 0.0
        self.duration = 2.5

    def handle_event(self, event):
        if event.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
            self.next_state = MenuState(self.game)

    def update(self, dt):
        self.timer += dt
        if self.timer >= self.duration:
            self.next_state = MenuState(self.game)

    def draw(self, screen):
        screen.fill((0, 0, 0))
        t = self.timer / self.duration
        if t < 0.25:
            alpha = int(255 * (t / 0.25))
        elif t < 0.75:
            alpha = 255
        else:
            alpha = int(255 * ((1 - t) / 0.25))
        alpha = max(0, min(255, alpha))

        font = get_font(56, bold=True)
        text = font.render("ВасютинGAmes представляет", True, (255, 255, 255))
        text.set_alpha(alpha)
        rect = text.get_rect(center=(screen.get_width() // 2, screen.get_height() // 2))
        screen.blit(text, rect)


# ---------------------------------------------------------------------------
#  Размытый фон
# ---------------------------------------------------------------------------
def _make_blurred_background(screen_size):
    w, h = screen_size
    scale = 4
    sw, sh = w // scale, h // scale
    small = pygame.Surface((sw, sh))
    small.fill((25, 22, 30))

    tile = 16
    for x in range(0, sw, tile):
        for y in range(0, sh, tile):
            if (x // tile + y // tile) % 2 == 0:
                pygame.draw.rect(small, (35, 30, 40), (x, y, tile, tile))

    wall = 24
    pygame.draw.rect(small, (80, 65, 55), (0, 0, sw, wall))
    pygame.draw.rect(small, (80, 65, 55), (0, 0, wall, sh))
    pygame.draw.rect(small, (80, 65, 55), (sw - wall, 0, wall, sh))
    pygame.draw.rect(small, (80, 65, 55), (0, sh - wall, sw, wall))

    rng = random.Random(42)
    for _ in range(25):
        x = rng.randint(wall + 10, sw - wall - 10)
        y = rng.randint(wall + 10, sh - wall - 10)
        c = rng.choice([(130, 90, 45), (100, 70, 35), (160, 110, 60)])
        pygame.draw.circle(small, c, (x, y), rng.randint(3, 6))

    for _ in range(8):
        x = rng.randint(wall + 20, sw - wall - 20)
        y = rng.randint(wall + 20, sh - wall - 20)
        pygame.draw.circle(small, (200, 200, 180), (x, y), 4)
        pygame.draw.circle(small, (200, 200, 180), (x, y - 5), 3)

    px, py = sw // 2, sh // 2
    pygame.draw.circle(small, (70, 90, 140), (px, py), 5)
    pygame.draw.circle(small, (230, 200, 170), (px, py - 5), 3)

    return pygame.transform.smoothscale(small, (w, h))


# ---------------------------------------------------------------------------
#  Главное меню
# ---------------------------------------------------------------------------
class MenuState(BaseState):
    def __init__(self, game):
        super().__init__(game)
        pygame.mouse.set_visible(True)
        self.time = 0.0
        w, h = game.screen.get_size()
        self.background = _make_blurred_background((w, h))
        import audio
        audio.init_audio()
        audio.play_category('menu', self.game.settings.music_volume)

        self.title_surf = get_font(72, bold=True).render("Ильинские Бродилки", True, (240, 210, 130))
        self.title_shadow = get_font(72, bold=True).render("Ильинские Бродилки", True, (20, 15, 10))

        cx = w // 2
        bw, bh = 360, 64
        self.buttons = [
            Button((cx - bw // 2, 340, bw, bh), "Играть", self._start_game),
            Button((cx - bw // 2, 420, bw, bh), "Настройки", self._open_settings),
            Button((cx - bw // 2, 500, bw, bh), "Выход", self._quit),
        ]

    def _start_game(self):
        self.next_state = SaveSelectState(self.game)

    def _open_settings(self):
        self.next_state = SettingsState(self.game)

    def _quit(self):
        self.game.running = False

    def handle_event(self, event):
        for b in self.buttons:
            b.handle_event(event)

    def update(self, dt):
        self.time += dt

    def draw(self, screen):
        screen.blit(self.background, (0, 0))

        overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 80))
        screen.blit(overlay, (0, 0))

        w, h = screen.get_size()
        pygame.draw.rect(screen, (160, 130, 80), (24, 24, w-48, h-48), 2, border_radius=22)
        pygame.draw.rect(screen, (80, 95, 120), (31, 31, w-62, h-62), 1, border_radius=18)
        for i in range(28):
            px = int((i*137 + self.time*(8+i%3)) % w)
            py = int((i*79 - self.time*(12+i%4)) % h)
            pygame.draw.circle(screen, (125+i%3*20, 145+i%4*15, 170+i%3*20), (px, py), 1+i%2)
        subtitle = get_font(18).render('Путь сквозь сто волн', True, (195, 205, 220))
        screen.blit(subtitle, subtitle.get_rect(center=(w//2, 235)))
        angle = math.sin(self.time * 1.5) * 5
        bob = math.sin(self.time * 2.0) * 4

        rot_shadow = pygame.transform.rotate(self.title_shadow, angle)
        screen.blit(rot_shadow, rot_shadow.get_rect(center=(w // 2 + 3, 150 + bob + 3)))

        rot_title = pygame.transform.rotate(self.title_surf, angle)
        screen.blit(rot_title, rot_title.get_rect(center=(w // 2, 150 + bob)))

        for b in self.buttons:
            b.draw(screen)

        vtext = get_font(16).render("Демо-версия 0.2", True, (150, 140, 120))
        screen.blit(vtext, (20, h - 30))


# ---------------------------------------------------------------------------
#  Настройки
# ---------------------------------------------------------------------------
class SettingsState(BaseState):
    def __init__(self, game):
        super().__init__(game)
        pygame.mouse.set_visible(True)
        self.time = 0.0
        w, h = game.screen.get_size()
        self.background = _make_blurred_background((w, h))

        s = game.settings
        cx = w // 2

        title_y = 28
        music_y = 108
        sound_y = 154
        fullscreen_y = 198
        rows_start_y = 238
        row_h = 26
        row_step = 29
        back_h = 44
        hint_y = h - 22

        self._title_y = title_y
        self._hint_y = hint_y

        slider_w = min(420, w - 200)
        self.music_slider = Slider(cx - slider_w // 2, music_y, slider_w,
                                   s.music_volume, "Громкость музыки")
        self.sound_slider = Slider(cx - slider_w // 2, sound_y, slider_w,
                                   s.sound_volume, "Громкость звуков")

        self.fullscreen_rect = pygame.Rect(cx - 250, fullscreen_y, 500, row_h)

        self.rebinding = None
        self.action_order = ["up", "down", "left", "right", "attack", "block",
                             "skill1", "skill2", "skill3", "save", "ui_toggle"]
        self.key_rows = []
        y = rows_start_y
        for action in self.action_order:
            self.key_rows.append((action, pygame.Rect(cx - 250, y, 500, row_h)))
            y += row_step

        last_row_bottom = self.key_rows[-1][1].bottom
        back_y = max(h - back_h - 50, last_row_bottom + 22)

        self.back_button = Button((cx - 150, back_y, 300, back_h),
                                  "Назад", self._back)

    def _back(self):
        s = self.game.settings
        s.music_volume = self.music_slider.value
        s.sound_volume = self.sound_slider.value
        self.next_state = MenuState(self.game)

    def handle_event(self, event):
        if self.rebinding is not None:
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.rebinding = None
                else:
                    self.game.settings.keybinds[self.rebinding] = pygame.key.name(event.key)
                    self.rebinding = None
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    self.game.settings.keybinds[self.rebinding] = "mouse_left"
                elif event.button == 2:
                    self.game.settings.keybinds[self.rebinding] = "mouse_middle"
                elif event.button == 3:
                    self.game.settings.keybinds[self.rebinding] = "mouse_right"
                self.rebinding = None
            return

        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self._back()
            return

        self.music_slider.handle_event(event)
        self.sound_slider.handle_event(event)
        self.back_button.handle_event(event)

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.fullscreen_rect.collidepoint(event.pos):
                self._toggle_fullscreen()
                return
            for action, rect in self.key_rows:
                if rect.collidepoint(event.pos):
                    self.rebinding = action
                    return

    def _toggle_fullscreen(self):
        s = self.game.settings
        s.fullscreen = not s.fullscreen
        flags = pygame.SCALED
        if s.fullscreen:
            flags |= pygame.FULLSCREEN
        try:
            self.game.screen = pygame.display.set_mode((1280, 720), flags)
        except pygame.error:
            self.game.screen = pygame.display.set_mode((1280, 720), pygame.SCALED)

    def update(self, dt):
        self.time += dt

    def draw(self, screen):
        screen.blit(self.background, (0, 0))
        overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 140))
        screen.blit(overlay, (0, 0))

        w, h = screen.get_size()
        title = get_font(44, bold=True).render("Настройки", True, (240, 210, 130))
        screen.blit(title, title.get_rect(center=(w // 2, self._title_y)))

        self.music_slider.draw(screen)
        self.sound_slider.draw(screen)

        s = self.game.settings
        fs_font = get_font(19)
        fs_rect = self.fullscreen_rect
        hovered = fs_rect.collidepoint(pygame.mouse.get_pos())
        bg = (80, 60, 90) if hovered else (50, 40, 60)
        pygame.draw.rect(screen, bg, fs_rect, border_radius=6)
        pygame.draw.rect(screen, (180, 150, 80), fs_rect, 2, border_radius=6)
        fs_text = fs_font.render(
            f"Полноэкранный режим: {'ВКЛ' if s.fullscreen else 'ВЫКЛ'}",
            True, (245, 230, 200))
        screen.blit(fs_text, fs_text.get_rect(center=fs_rect.center))

        row_font = get_font(17)
        for action, rect in self.key_rows:
            if self.rebinding == action:
                bg, border, val_text = (120, 80, 40), (255, 200, 100), "..."
            else:
                hov = rect.collidepoint(pygame.mouse.get_pos())
                bg = (70, 55, 80) if hov else (50, 40, 60)
                border = (180, 150, 80)
                val_text = key_display_name(s.keybinds[action])

            pygame.draw.rect(screen, bg, rect, border_radius=6)
            pygame.draw.rect(screen, border, rect, 2, border_radius=6)

            name_surf = row_font.render(ACTION_NAMES[action], True, (245, 230, 200))
            screen.blit(name_surf, (rect.x + 15,
                                    rect.centery - name_surf.get_height() // 2))

            val_surf = row_font.render(val_text, True, (255, 220, 120))
            screen.blit(val_surf, (rect.right - val_surf.get_width() - 15,
                                   rect.centery - val_surf.get_height() // 2))

        self.back_button.draw(screen)

        hint = get_font(14).render(
            "Кликните строку, чтобы переназначить. ESC — отмена.",
            True, (170, 160, 140))
        screen.blit(hint, hint.get_rect(center=(w // 2, self._hint_y)))


# ---------------------------------------------------------------------------
#  Выбор сохранения (3 слота, как в Terraria)
# ---------------------------------------------------------------------------
class SaveSelectState(BaseState):
    ROW_W = 860
    ROW_H = 112

    def __init__(self, game):
        super().__init__(game)
        pygame.mouse.set_visible(True)
        self.time = 0.0
        w, h = game.screen.get_size()
        self.background = _make_blurred_background((w, h))
        self.slots = saves.list_slots()

        self.row_rects = []
        cx = w // 2
        start_y = 186
        gap = 22
        for i in range(saves.SLOT_COUNT):
            rect = pygame.Rect(cx - self.ROW_W // 2,
                               start_y + i * (self.ROW_H + gap),
                               self.ROW_W, self.ROW_H)
            self.row_rects.append(rect)

        self.delete_rects = []
        for rect in self.row_rects:
            dr = pygame.Rect(rect.right - 48, rect.y + 10, 32, 32)
            self.delete_rects.append(dr)

        self.back_button = Button((cx - 140, h - 70, 280, 48), "Назад", self._back)
        self.confirm_delete = None
        self.message = None
        self.message_timer = 0.0

    def _back(self):
        self.next_state = MenuState(self.game)

    def _refresh(self):
        self.slots = saves.list_slots()

    def _select_slot(self, i):
        data = self.slots[i]
        if data is None:
            self.next_state = AvatarCreateState(self.game, i)
            return
        if data.get("dead"):
            self.message = "Герой этого сохранения погиб — слот можно только удалить"
            self.message_timer = 2.0
            return
        if data.get('game_mode') == 'waves' and 'waves' in data:
            from wave_mode import WaveState
            self.next_state = WaveState(self.game, slot_index=i, save_data=data)
        elif 'chapter1' in data and data.get('act0', {}).get('completed'):
            from chapter_one import ChapterOneState
            self.next_state = ChapterOneState(self.game, slot_index=i, save_data=data)
        elif 'act0' in data:
            if data['act0'].get('stage') in ('corridor', 'farewell', 'complete'):
                from act_corridor import CorridorState
                self.next_state = CorridorState(self.game, slot_index=i, save_data=data)
            else:
                from act_zero import ActZeroState
                self.next_state = ActZeroState(self.game, slot_index=i, save_data=data)
        else:
            from game_state import GameState
            self.next_state = GameState(self.game, slot_index=i, save_data=data)

    def _delete_slot(self, i):
        saves.delete_slot(i)
        self.confirm_delete = None
        self._refresh()
        self.message = "Слот удалён"
        self.message_timer = 1.5

    def handle_event(self, event):
        if self.confirm_delete is not None:
            w, h = self.game.screen.get_size()
            cx, cy = w // 2, h // 2
            yes_rect = pygame.Rect(cx - 190, cy + 20, 170, 48)
            no_rect = pygame.Rect(cx + 20, cy + 20, 170, 48)
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                self.confirm_delete = None
                return
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if yes_rect.collidepoint(event.pos):
                    self._delete_slot(self.confirm_delete)
                    return
                if no_rect.collidepoint(event.pos):
                    self.confirm_delete = None
                    return
                self.confirm_delete = None
            return

        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self._back()
            return

        self.back_button.handle_event(event)

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for i, rect in enumerate(self.row_rects):
                data = self.slots[i]
                if data is not None and self.delete_rects[i].collidepoint(event.pos):
                    self.confirm_delete = i
                    return
                if rect.collidepoint(event.pos):
                    self._select_slot(i)
                    return

    def update(self, dt):
        self.time += dt
        if self.message_timer > 0:
            self.message_timer -= dt
            if self.message_timer <= 0:
                self.message = None

    def draw(self, screen):
        screen.blit(self.background, (0, 0))
        overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 120))
        screen.blit(overlay, (0, 0))

        w, h = screen.get_size()
        title = get_font(50, bold=True).render("Выбор персонажа", True, (240, 210, 130))
        screen.blit(title, title.get_rect(center=(w // 2, 76)))

        sub = get_font(18).render("Выберите сохранение или создайте нового героя",
                                  True, (190, 175, 150))
        screen.blit(sub, sub.get_rect(center=(w // 2, 122)))

        mouse = pygame.mouse.get_pos()
        for i, rect in enumerate(self.row_rects):
            data = self.slots[i]
            dead = bool(data and data.get("dead"))
            hov = rect.collidepoint(mouse)

            if data is None:
                bg = (62, 52, 78) if hov else (45, 38, 58)
                border = (205, 175, 95) if hov else (140, 115, 70)
            elif dead:
                bg = (54, 52, 56) if hov else (48, 46, 50)
                border = (120, 115, 120)
            else:
                bg = (72, 60, 92) if hov else (52, 44, 66)
                border = (235, 200, 110) if hov else (175, 145, 80)

            pygame.draw.rect(screen, (12, 10, 16), rect.inflate(8, 8), border_radius=12)
            pygame.draw.rect(screen, border, rect.inflate(4, 4), border_radius=10)
            pygame.draw.rect(screen, bg, rect, border_radius=8)

            preview_rect = pygame.Rect(rect.x + 16, rect.y + 12, 80, 88)
            pygame.draw.rect(screen, (25, 22, 32), preview_rect, border_radius=6)
            pygame.draw.rect(screen, border, preview_rect, 1, border_radius=6)

            if data is not None:
                old_app = get_player_appearance()
                set_player_appearance(data.get("appearance", {}))
                spr = get_sprite('player', 'down', 0, 'idle')
                set_player_appearance(old_app)

                if dead:
                    spr = spr.copy()
                    spr.fill((72, 72, 72), special_flags=pygame.BLEND_RGB_MULT)

                scale = 1.35
                sw = int(spr.get_width() * scale)
                sh = int(spr.get_height() * scale)
                spr = pygame.transform.scale(spr, (sw, sh))
                screen.blit(spr, (preview_rect.centerx - sw // 2,
                                  preview_rect.bottom - sh + 6))

                name_font = get_font(28, bold=True)
                name_color = (150, 148, 152) if dead else (240, 225, 190)
                name_txt = name_font.render(data.get("name", "Герой"), True, name_color)
                screen.blit(name_txt, (rect.x + 116, rect.y + 16))

                ch_font = get_font(17)
                ch_color = (130, 128, 134) if dead else (205, 190, 160)
                ch_txt = ch_font.render(data.get("chapter", "Акт 0 — Пробуждение"),
                                        True, ch_color)
                screen.blit(ch_txt, (rect.x + 116, rect.y + 58))

                right_x = rect.right - 66
                if dead:
                    st_font = get_font(22, bold=True)
                    st_txt = st_font.render("Погиб", True, (175, 85, 85))
                    screen.blit(st_txt, st_txt.get_rect(right=right_x, centery=rect.centery))
                else:
                    pct = int(round(data.get("progress", 0)))
                    pr_font = get_font(20, bold=True)
                    progress_text = (f"Волна: {data.get('waves', {}).get('wave', 1)}"
                                     if data.get('game_mode') == 'waves' else f"Прогресс: {pct}%")
                    pr_txt = pr_font.render(progress_text, True, (255, 220, 130))
                    screen.blit(pr_txt, pr_txt.get_rect(right=right_x, top=rect.y + 22))

                    lvl_font = get_font(15)
                    lvl_txt = lvl_font.render(f"Ур. {data.get('level', 1)}",
                                              True, (190, 200, 220))
                    screen.blit(lvl_txt, lvl_txt.get_rect(right=right_x, top=rect.y + 56))
            else:
                plus_font = get_font(40, bold=True)
                plus = plus_font.render("+", True, (205, 178, 112))
                screen.blit(plus, plus.get_rect(center=preview_rect.center))

                name_font = get_font(26, bold=True)
                name_txt = name_font.render("Пустой слот", True, (195, 180, 155))
                screen.blit(name_txt, (rect.x + 116, rect.y + 24))

                hint_font = get_font(16)
                hint_txt = hint_font.render("Нажмите, чтобы создать персонажа",
                                            True, (150, 138, 120))
                screen.blit(hint_txt, (rect.x + 116, rect.y + 62))

            if data is not None:
                dr = self.delete_rects[i]
                dh = dr.collidepoint(mouse)
                pygame.draw.rect(screen, (120, 45, 45) if dh else (72, 32, 32),
                                 dr, border_radius=6)
                pygame.draw.rect(screen, (215, 110, 110) if dh else (145, 75, 75),
                                 dr, 2, border_radius=6)
                col = (255, 215, 215)
                lx1, ly1 = dr.x + 10, dr.y + 10
                lx2, ly2 = dr.right - 10, dr.bottom - 10
                pygame.draw.line(screen, col, (lx1, ly1), (lx2, ly2), 3)
                pygame.draw.line(screen, col, (lx2, ly1), (lx1, ly2), 3)

        self.back_button.draw(screen)

        if self.message:
            m_font = get_font(18)
            mt = m_font.render(self.message, True, (255, 220, 140))
            screen.blit(mt, mt.get_rect(center=(w // 2, h - 92)))

        if self.confirm_delete is not None:
            idx = self.confirm_delete
            dim = pygame.Surface((w, h), pygame.SRCALPHA)
            dim.fill((0, 0, 0, 170))
            screen.blit(dim, (0, 0))

            cx, cy = w // 2, h // 2
            box = pygame.Rect(cx - 240, cy - 110, 480, 220)
            pygame.draw.rect(screen, (12, 10, 16), box.inflate(8, 8), border_radius=12)
            pygame.draw.rect(screen, (200, 165, 90), box.inflate(4, 4), border_radius=10)
            pygame.draw.rect(screen, (48, 40, 60), box, border_radius=8)

            data = self.slots[idx]
            nm = data.get("name", "Герой") if data else ""
            q_font = get_font(24, bold=True)
            q1 = q_font.render("Удалить сохранение?", True, (245, 230, 200))
            screen.blit(q1, q1.get_rect(center=(cx, cy - 54)))
            s_font = get_font(18)
            q2 = s_font.render(f"«{nm}» — удаление необратимо", True, (220, 150, 150))
            screen.blit(q2, q2.get_rect(center=(cx, cy - 18)))

            yes_rect = pygame.Rect(cx - 190, cy + 20, 170, 48)
            no_rect = pygame.Rect(cx + 20, cy + 20, 170, 48)
            mouse = pygame.mouse.get_pos()

            for r, label, col, col_h in [
                (yes_rect, "Удалить", (110, 40, 40), (150, 55, 55)),
                (no_rect, "Отмена", (60, 50, 75), (80, 65, 100)),
            ]:
                hov = r.collidepoint(mouse)
                pygame.draw.rect(screen, col_h if hov else col, r, border_radius=8)
                pygame.draw.rect(screen, (200, 165, 90), r, 2, border_radius=8)
                t = get_font(20, bold=True).render(label, True, (245, 230, 200))
                screen.blit(t, t.get_rect(center=r.center))


# ---------------------------------------------------------------------------
#  Создание персонажа
# ---------------------------------------------------------------------------
HAIR_COLORS = [
    ("Блонд", (212, 178, 108)),
    ("Светлый", (196, 168, 126)),
    ("Русый", (150, 115, 80)),
    ("Каштан", (110, 70, 45)),
    ("Тёмный", (52, 40, 36)),
    ("Чёрный", (24, 22, 26)),
    ("Рыжий", (185, 92, 42)),
    ("Седой", (208, 208, 212)),
    ("Белый", (242, 240, 234)),
    ("Синий", (60, 95, 165)),
    ("Зелёный", (66, 140, 80)),
    ("Розовый", (220, 130, 165)),
]

EYE_COLORS = [
    ("Синий", (74, 132, 198)),
    ("Голубой", (110, 180, 225)),
    ("Зелёный", (72, 150, 88)),
    ("Карий", (110, 74, 44)),
    ("Серый", (128, 134, 142)),
    ("Янтарь", (205, 150, 50)),
    ("Красный", (190, 50, 50)),
    ("Лиловый", (130, 80, 175)),
]

CLOTHES_COLORS = [
    ("Синяя", (46, 82, 152)),
    ("Белая", (225, 222, 212)),
    ("Красная", (150, 45, 45)),
    ("Зелёная", (55, 115, 70)),
    ("Лиловая", (95, 60, 140)),
    ("Коричн.", (110, 76, 48)),
    ("Тёмная", (42, 42, 52)),
    ("Бирюза", (40, 120, 125)),
    ("Золотая", (170, 130, 50)),
]

SHOE_COLORS = [
    ("Коричн.", (58, 42, 36)),
    ("Тёмные", (38, 36, 44)),
    ("Серые", (95, 95, 102)),
    ("Красные", (130, 45, 45)),
    ("Белые", (225, 222, 212)),
    ("Чёрные", (24, 22, 28)),
    ("Зелёные", (55, 100, 62)),
]

NAME_MAX = 16


class AvatarCreateState(BaseState):
    def __init__(self, game, slot_index):
        super().__init__(game)
        pygame.mouse.set_visible(True)
        self.slot_index = slot_index
        self.time = 0.0
        w, h = game.screen.get_size()
        self.background = _make_blurred_background((w, h))

        self.name_text = ""
        self.name_active = True
        self.game_mode = 'story'
        self.difficulty = 'normal'

        self.palettes = {
            'hair': HAIR_COLORS,
            'eyes': EYE_COLORS,
            'clothes': CLOTHES_COLORS,
            'shoes': SHOE_COLORS,
        }
        self.indices = {'hair': 0, 'eyes': 0, 'clothes': 0, 'shoes': 0}

        cx = w // 2
        self.panel_x = cx + 30
        self.row_start_y = 200
        self.row_h = 46
        self.row_step = 56
        self.row_order = [
            ('hair', 'Цвет волос'),
            ('eyes', 'Цвет глаз'),
            ('clothes', 'Цвет одежды'),
            ('shoes', 'Цвет обуви'),
        ]

        self.name_rect = pygame.Rect(self.panel_x, 140, 420, 44)
        self.mode_rect = pygame.Rect(self.panel_x, 430, 420, 45)
        self.difficulty_rect = pygame.Rect(self.panel_x, 484, 420, 45)

        self.arrow_rects = {}
        for idx, (key, label) in enumerate(self.row_order):
            y = self.row_start_y + idx * self.row_step
            lrect = pygame.Rect(self.panel_x + 420 - 112, y + 6, 30, 34)
            rrect = pygame.Rect(self.panel_x + 420 - 44, y + 6, 30, 34)
            self.arrow_rects[key] = (lrect, rrect)

        self.back_button = Button((60, h - 72, 220, 48), "Назад", self._back)
        self.create_button = Button((w - 280, h - 72, 220, 48), "Создать", self._create)

    def _current_appearance(self):
        return {k: self.palettes[k][self.indices[k]][1]
                for k in ('hair', 'eyes', 'clothes', 'shoes')}

    def _back(self):
        self.next_state = SaveSelectState(self.game)

    def _create(self):
        app = self._current_appearance()
        name = self.name_text.strip() or "Герой"
        data = saves.default_save(name, app)
        data['game_mode'] = self.game_mode
        data['difficulty'] = self.difficulty
        saves.save_slot(self.slot_index, data)
        from act_zero import ActZeroState
        self.next_state = ActZeroState(self.game, slot_index=self.slot_index,
                                       save_data=data)

    def _cycle(self, key, delta):
        n = len(self.palettes[key])
        self.indices[key] = (self.indices[key] + delta) % n

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self._back()
                return
            if self.name_active:
                if event.key == pygame.K_BACKSPACE:
                    self.name_text = self.name_text[:-1]
                elif event.key == pygame.K_RETURN:
                    self.name_active = False
                elif event.unicode and event.unicode.isprintable() and len(self.name_text) < NAME_MAX:
                    if event.unicode not in "\r\n\t":
                        self.name_text += event.unicode
                return

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.name_rect.collidepoint(event.pos):
                self.name_active = True
                return
            else:
                self.name_active = False

            if self.mode_rect.collidepoint(event.pos):
                self.game_mode = 'waves' if self.game_mode == 'story' else 'story'
                return
            if self.difficulty_rect.collidepoint(event.pos):
                choices = ('easy', 'normal', 'hard')
                self.difficulty = choices[(choices.index(self.difficulty) + 1) % len(choices)]
                return
            for key, (lrect, rrect) in self.arrow_rects.items():
                if lrect.collidepoint(event.pos):
                    self._cycle(key, -1)
                    return
                if rrect.collidepoint(event.pos):
                    self._cycle(key, +1)
                    return

        self.back_button.handle_event(event)
        self.create_button.handle_event(event)

    def update(self, dt):
        self.time += dt

    def draw(self, screen):
        screen.blit(self.background, (0, 0))
        overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 130))
        screen.blit(overlay, (0, 0))

        w, h = screen.get_size()
        title = get_font(46, bold=True).render("Создание персонажа", True, (240, 210, 130))
        screen.blit(title, title.get_rect(center=(w // 2, 58)))

        preview_box = pygame.Rect(70, 130, 360, 470)
        pygame.draw.rect(screen, (12, 10, 16), preview_box.inflate(8, 8), border_radius=14)
        pygame.draw.rect(screen, (190, 160, 90), preview_box.inflate(4, 4), border_radius=12)
        pygame.draw.rect(screen, (40, 34, 52), preview_box, border_radius=10)

        old_app = get_player_appearance()
        set_player_appearance(self._current_appearance())
        bob = int(math.sin(self.time * 3.0) * 3)
        spr = get_sprite('player', 'down', 0, 'idle')
        scale = 4
        spr = pygame.transform.scale(spr, (spr.get_width() * scale,
                                           spr.get_height() * scale))
        set_player_appearance(old_app)

        pygame.draw.ellipse(screen, (24, 20, 30),
                            (preview_box.centerx - 110,
                             preview_box.bottom - 96, 220, 26))
        screen.blit(spr, spr.get_rect(center=(preview_box.centerx,
                                              preview_box.centery + bob - 10)))

        label_font = get_font(18)
        lbl = label_font.render("Имя героя", True, (220, 200, 160))
        screen.blit(lbl, (self.name_rect.x, self.name_rect.y - 26))

        name_border = (255, 210, 110) if self.name_active else (160, 135, 80)
        pygame.draw.rect(screen, (14, 12, 20), self.name_rect.inflate(6, 6), border_radius=8)
        pygame.draw.rect(screen, name_border, self.name_rect, 2, border_radius=6)
        pygame.draw.rect(screen, (32, 28, 44), self.name_rect, border_radius=6)

        nf = get_font(24, bold=True)
        if not self.name_text and not self.name_active:
            ph = nf.render("Введите имя...", True, (120, 110, 100))
            screen.blit(ph, (self.name_rect.x + 12,
                             self.name_rect.centery - ph.get_height() // 2))
        else:
            txt = nf.render(self.name_text, True, (245, 235, 215))
            screen.blit(txt, (self.name_rect.x + 12,
                              self.name_rect.centery - txt.get_height() // 2))
            if self.name_active and int(self.time * 2) % 2 == 0:
                cw = txt.get_width()
                cx_line = self.name_rect.x + 14 + cw
                pygame.draw.line(screen, (245, 235, 215),
                                 (cx_line, self.name_rect.y + 10),
                                 (cx_line, self.name_rect.bottom - 10), 2)

        row_font = get_font(18, bold=True)
        val_font = get_font(16)
        mouse = pygame.mouse.get_pos()

        for idx, (key, label) in enumerate(self.row_order):
            y = self.row_start_y + idx * self.row_step
            row_rect = pygame.Rect(self.panel_x, y, 420, self.row_h)
            pygame.draw.rect(screen, (32, 28, 44), row_rect, border_radius=8)
            pygame.draw.rect(screen, (120, 100, 60), row_rect, 1, border_radius=8)

            lsurf = row_font.render(label + ":", True, (230, 215, 185))
            screen.blit(lsurf, (row_rect.x + 12,
                                row_rect.centery - lsurf.get_height() // 2))

            cname, cval = self.palettes[key][self.indices[key]]
            vsurf = val_font.render(cname, True, (255, 220, 130))
            screen.blit(vsurf, (row_rect.x + 12 + lsurf.get_width() + 8,
                                row_rect.centery - vsurf.get_height() // 2))

            lrect, rrect = self.arrow_rects[key]

            swatch = pygame.Rect(row_rect.right - 80, y + 11, 28, 24)
            pygame.draw.rect(screen, cval, swatch, border_radius=4)
            pygame.draw.rect(screen, (220, 205, 170), swatch, 2, border_radius=4)

            for r, direction_sign in ((lrect, -1), (rrect, 1)):
                hov = r.collidepoint(mouse)
                bg = (85, 68, 105) if hov else (52, 42, 68)
                pygame.draw.rect(screen, bg, r, border_radius=6)
                pygame.draw.rect(screen, (180, 150, 80), r, 2, border_radius=6)
                cxr, cyr = r.center
                if direction_sign < 0:
                    pts = [(cxr + 5, cyr - 8), (cxr - 5, cyr), (cxr + 5, cyr + 8)]
                else:
                    pts = [(cxr - 5, cyr - 8), (cxr + 5, cyr), (cxr - 5, cyr + 8)]
                pygame.draw.polygon(screen, (245, 230, 200), pts)

        difficulty = {'easy': 'Лёгкая', 'normal': 'Обычная', 'hard': 'Сложная'}[self.difficulty]
        for rect, text in ((self.mode_rect, 'Режим: ' + ('Сюжет' if self.game_mode == 'story' else 'Волны')),
                           (self.difficulty_rect, 'Сложность волн: ' + difficulty)):
            pygame.draw.rect(screen, (32, 28, 44), rect, border_radius=8)
            pygame.draw.rect(screen, (180, 150, 80), rect, 2, border_radius=8)
            label = row_font.render(text + '  ↻', True, (240, 220, 165))
            screen.blit(label, (rect.x + 12, rect.centery - label.get_height() // 2))
        self.back_button.draw(screen)
        self.create_button.draw(screen)

        hint = get_font(14).render(
            "Кликните по полю имени и введите имя. Стрелки — смена цвета. ESC — назад.",
            True, (160, 150, 130))
        screen.blit(hint, hint.get_rect(center=(w // 2, h - 24)))