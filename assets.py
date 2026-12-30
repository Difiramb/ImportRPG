import os
import sys
import pygame

_fonts = {}
_sprites = {}
_tinted_cache = {}
_FONT_PATH = os.path.join(getattr(sys, '_MEIPASS', os.path.dirname(__file__)), "fonts", "Gabriela-Regular.ttf")


def get_font(size, bold=False):
    key = (size, bold)
    if key in _fonts:
        return _fonts[key]
    if os.path.exists(_FONT_PATH):
        try:
            font = pygame.font.Font(_FONT_PATH, size)
            if bold:
                font.set_bold(True)
        except Exception:
            font = pygame.font.SysFont("serif", size, bold=bold)
    else:
        font = pygame.font.SysFont("serif", size, bold=bold)
    _fonts[key] = font
    return font


# ---------------------------------------------------------------------------
#  Внешность игрока
# ---------------------------------------------------------------------------
_player_appearance = {
    'hair': (212, 178, 108),
    'eyes': (74, 132, 198),
    'clothes': (46, 82, 152),
    'shoes': (58, 42, 36),
}


def set_player_appearance(app):
    global _player_appearance
    if not app:
        return
    for k in ('hair', 'eyes', 'clothes', 'shoes'):
        if k in app and app[k] is not None:
            _player_appearance[k] = tuple(app[k])


def get_player_appearance():
    return dict(_player_appearance)


def _app_key():
    a = _player_appearance
    return (tuple(a['hair']), tuple(a['eyes']), tuple(a['clothes']), tuple(a['shoes']))


def _shade(c, f):
    return (max(0, min(255, int(c[0] * f))),
            max(0, min(255, int(c[1] * f))),
            max(0, min(255, int(c[2] * f))))


def _lighten(c, f):
    return (min(255, int(c[0] + (255 - c[0]) * f)),
            min(255, int(c[1] + (255 - c[1]) * f)),
            min(255, int(c[2] + (255 - c[2]) * f)))


def _mix(a, b, t):
    return (int(a[0] + (b[0] - a[0]) * t),
            int(a[1] + (b[1] - a[1]) * t),
            int(a[2] + (b[2] - a[2]) * t))


# ---------------------------------------------------------------------------
#  ИГРОК (56x64) — 4 направления, idle/walk(1,2)/attack
# ---------------------------------------------------------------------------
def _make_player(direction='down', frame=0, state='idle', app=None):
    app = app or _player_appearance
    hair_col = tuple(app['hair'])
    eye_col = tuple(app['eyes'])
    clothes_col = tuple(app['clothes'])
    shoe_col = tuple(app['shoes'])

    W, H = 56, 64
    surf = pygame.Surface((W, H), pygame.SRCALPHA)

    walking = (state == 'walk')
    attacking = (state == 'attack')

    bob = 0
    if walking:
        bob = -1 if frame == 1 else (-2 if frame == 2 else 0)

    lx = 0
    ly = 0
    if attacking:
        if direction == 'left':
            lx = -2
        elif direction == 'right':
            lx = 2
        elif direction == 'up':
            ly = -2
        else:
            ly = 1

    pygame.draw.ellipse(surf, (0, 0, 0, 95), (8, 48, 40, 12))

    skin = (236, 206, 176)
    skin_sh = (202, 172, 142)
    hair = hair_col
    hair_d = _shade(hair_col, 0.55)
    hair_hl = _lighten(hair_col, 0.35)
    stubble = _mix(skin, hair_col, 0.38)
    eyes = eye_col
    eye_d = _shade(eye_col, 0.5)
    clothes = clothes_col
    clothes_d = _shade(clothes_col, 0.62)
    clothes_hl = _lighten(clothes_col, 0.28)
    coat = (238, 235, 226)
    coat_sh = (198, 195, 186)
    coat_d = (158, 154, 146)
    shoes = shoe_col
    shoes_d = _shade(shoe_col, 0.6)
    leather = (58, 42, 36)
    gold = (218, 178, 88)
    pants = _mix(clothes_d, (22, 22, 32), 0.55)

    # -----------------------------------------------------------------------
    # Плащ-халат ПОЗАДИ тела — только для down/left/right.
    # Для 'up' плащ рисуется позже, ПОВЕРХ спины (см. ниже).
    # -----------------------------------------------------------------------
    if direction == 'down':
        pygame.draw.polygon(surf, coat_sh,
                            [(12, 24 + bob), (8, 52 + bob),
                             (22, 50 + bob), (20, 26 + bob)])
        pygame.draw.polygon(surf, coat_sh,
                            [(44, 24 + bob), (48, 52 + bob),
                             (34, 50 + bob), (36, 26 + bob)])
    elif direction == 'left':
        pygame.draw.polygon(surf, coat_sh,
                            [(28 + lx, 20 + bob + ly),
                             (46 + lx, 24 + bob + ly),
                             (46 + lx, 50 + bob + ly),
                             (26 + lx, 48 + bob + ly)])
    elif direction == 'right':
        pygame.draw.polygon(surf, coat_sh,
                            [(28 + lx, 20 + bob + ly),
                             (10 + lx, 24 + bob + ly),
                             (10 + lx, 50 + bob + ly),
                             (30 + lx, 48 + bob + ly)])

    # Ноги
    if direction in ('down', 'up'):
        l_leg_y = 42 + bob
        r_leg_y = 42 + bob
        l_leg_x = 19 + lx
        r_leg_x = 30 + lx
        if walking:
            if frame == 1:
                l_leg_y -= 4
                r_leg_y += 1
            elif frame == 2:
                r_leg_y -= 4
                l_leg_y += 1
        pygame.draw.rect(surf, pants, (l_leg_x, l_leg_y, 8, 10))
        pygame.draw.rect(surf, pants, (r_leg_x, r_leg_y, 8, 10))
        pygame.draw.rect(surf, shoes, (l_leg_x, l_leg_y + 9, 8, 5),
                         border_radius=2)
        pygame.draw.rect(surf, shoes, (r_leg_x, r_leg_y + 9, 8, 5),
                         border_radius=2)
        pygame.draw.line(surf, shoes_d, (l_leg_x, l_leg_y + 13),
                         (l_leg_x + 7, l_leg_y + 13), 1)
        pygame.draw.line(surf, shoes_d, (r_leg_x, r_leg_y + 13),
                         (r_leg_x + 7, r_leg_y + 13), 1)
    else:
        l_x = 23 + lx
        r_x = 28 + lx
        if walking:
            if frame == 1:
                l_x -= 5
                r_x += 3
            elif frame == 2:
                r_x -= 4
                l_x += 3
        pygame.draw.rect(surf, pants, (l_x, 42 + bob, 7, 10))
        pygame.draw.rect(surf, pants, (r_x, 42 + bob, 7, 10))
        pygame.draw.rect(surf, shoes, (l_x, 51 + bob, 7, 5), border_radius=2)
        pygame.draw.rect(surf, shoes, (r_x, 51 + bob, 7, 5), border_radius=2)

    # Торс: рубаха + белый халат по бокам
    tx = 16 + lx
    ty = 20 + bob + ly
    pygame.draw.rect(surf, clothes, (tx, ty, 24, 24), border_radius=4)
    pygame.draw.rect(surf, clothes_d, (tx + 16, ty + 2, 7, 20), border_radius=2)
    pygame.draw.rect(surf, clothes_hl, (tx + 3, ty + 3, 8, 16), border_radius=2)

    if direction == 'down':
        pygame.draw.polygon(surf, skin,
                            [(tx + 8, ty), (tx + 16, ty), (tx + 12, ty + 8)])

    pygame.draw.rect(surf, coat, (tx - 1, ty + 1, 7, 23), border_radius=3)
    pygame.draw.rect(surf, coat, (tx + 18, ty + 1, 7, 23), border_radius=3)
    pygame.draw.line(surf, coat_sh, (tx + 5, ty + 2), (tx + 5, ty + 23), 1)
    pygame.draw.line(surf, coat_sh, (tx + 19, ty + 2), (tx + 19, ty + 23), 1)

    pygame.draw.rect(surf, leather, (tx, ty + 17, 24, 4))
    pygame.draw.rect(surf, gold, (tx + 10, ty + 17, 5, 4))

    # -----------------------------------------------------------------------
    # UP: халат на спине + ПЛАЩ ПОВЕРХ халата
    # -----------------------------------------------------------------------
    if direction == 'up':
        # 1) Халат на спине (светлый)
        pygame.draw.rect(surf, coat, (tx - 1, ty + 1, 26, 22), border_radius=4)
        pygame.draw.line(surf, coat_sh, (tx + 6, ty + 3), (tx + 6, ty + 22), 2)
        pygame.draw.line(surf, coat_d, (tx + 12, ty + 2), (tx + 12, ty + 22), 1)
        pygame.draw.line(surf, coat_sh, (tx + 19, ty + 3), (tx + 19, ty + 22), 2)
        pygame.draw.line(surf, coat_d, (tx, ty + 21), (tx + 24, ty + 21), 2)

        # 2) ПЛАЩ ПОВЕРХ спины — рисуется ПОСЛЕ халата, поэтому виден
        #    Широкий плащ: перекрывает спину от плеч до колен
        cloak_color = _mix(coat_sh, clothes_d, .24)
        cloak_dark = _shade(cloak_color, .72)
        # Левая половина плаща
        pygame.draw.polygon(surf, cloak_color, [
            (tx - 2, ty + 4),
            (tx + 6, ty + 2),
            (tx + 12, ty + 26),
            (tx - 4, ty + 26),
        ])
        # Правая половина плаща
        pygame.draw.polygon(surf, cloak_color, [
            (tx + 18, ty + 2),
            (tx + 26, ty + 4),
            (tx + 28, ty + 26),
            (tx + 12, ty + 26),
        ])
        # Верхняя часть плаща (воротник на плечах)
        pygame.draw.polygon(surf, cloak_color, [
            (tx - 2, ty + 4),
            (tx + 26, ty + 4),
            (tx + 24, ty + 8),
            (tx, ty + 8),
        ])
        # Складки плаща (тёмные линии)
        pygame.draw.line(surf, cloak_dark,
                         (tx + 8, ty + 8), (tx + 6, ty + 25), 1)
        pygame.draw.line(surf, cloak_dark,
                         (tx + 16, ty + 8), (tx + 18, ty + 25), 1)
        pygame.draw.line(surf, cloak_dark,
                         (tx + 12, ty + 8), (tx + 12, ty + 25), 2)
        # Блик по центру плаща (объём)
        pygame.draw.line(surf, _lighten(cloak_color, 0.25),
                         (tx + 11, ty + 8), (tx + 11, ty + 22), 1)
        sway = (-2 if frame == 1 else 2) if walking else 0
        pygame.draw.lines(surf, coat, False, [(tx-1, ty+6), (tx+2+sway, ty+22),
                                             (tx+6+sway, ty+25)], 2)
        pygame.draw.lines(surf, coat, False, [(tx+25, ty+6), (tx+22+sway, ty+22),
                                             (tx+18+sway, ty+25)], 2)

    # Руки
    arm = 0
    if walking:
        arm = -2 if frame == 1 else 2
    if direction in ('down', 'up'):
        pygame.draw.rect(surf, coat, (tx - 5, ty + 3 + arm, 6, 16),
                         border_radius=3)
        pygame.draw.rect(surf, coat, (tx + 23, ty + 3 - arm, 6, 16),
                         border_radius=3)
        pygame.draw.circle(surf, skin, (tx - 2, ty + 19 + arm), 3)
        pygame.draw.circle(surf, skin, (tx + 26, ty + 19 - arm), 3)
    elif direction == 'left':
        pygame.draw.rect(surf, coat_sh, (tx + 19, ty + 4 - arm, 6, 15),
                         border_radius=3)
        pygame.draw.rect(surf, coat, (tx - 4, ty + 4 + arm, 7, 16),
                         border_radius=3)
        pygame.draw.circle(surf, skin, (tx - 1, ty + 20 + arm), 3)
    else:
        pygame.draw.rect(surf, coat_sh, (tx - 1, ty + 4 - arm, 6, 15),
                         border_radius=3)
        pygame.draw.rect(surf, coat, (tx + 21, ty + 4 + arm, 7, 16),
                         border_radius=3)
        pygame.draw.circle(surf, skin, (tx + 25, ty + 20 + arm), 3)

    # Голова
    hx = 18 + lx
    hy = 6 + bob + ly

    if direction == 'down':
        pygame.draw.ellipse(surf, skin, (hx, hy, 20, 17))
        pygame.draw.circle(surf, skin_sh, (hx - 1, hy + 8), 3)
        pygame.draw.circle(surf, skin_sh, (hx + 21, hy + 8), 3)
        pygame.draw.polygon(surf, stubble, [(hx+1,hy+10), (hx+19,hy+10),
                                          (hx+16,hy+18), (hx+4,hy+18)])
        pygame.draw.ellipse(surf, skin, (hx + 3, hy + 4, 14, 9))
        pygame.draw.line(surf, _shade(stubble, 0.75),
                         (hx + 8, hy + 14), (hx + 12, hy + 14), 1)
        pygame.draw.line(surf, hair_d, (hx + 4, hy + 6), (hx + 8, hy + 6), 2)
        pygame.draw.line(surf, hair_d, (hx + 12, hy + 6), (hx + 16, hy + 6), 2)
        pygame.draw.rect(surf, (250, 250, 250), (hx + 5, hy + 8, 4, 3))
        pygame.draw.rect(surf, (250, 250, 250), (hx + 11, hy + 8, 4, 3))
        pygame.draw.rect(surf, eyes, (hx + 6, hy + 8, 2, 3))
        pygame.draw.rect(surf, eyes, (hx + 12, hy + 8, 2, 3))
        pygame.draw.rect(surf, eye_d, (hx + 6, hy + 10, 2, 1))
        pygame.draw.rect(surf, eye_d, (hx + 12, hy + 10, 2, 1))
        pygame.draw.line(surf, skin_sh, (hx + 10, hy + 9), (hx + 10, hy + 12), 1)
        pygame.draw.rect(surf, hair_d, (hx - 1, hy + 1, 3, 9), border_radius=1)
        pygame.draw.rect(surf, hair_d, (hx + 18, hy + 1, 3, 9), border_radius=1)
        pygame.draw.ellipse(surf, hair, (hx + 1, hy - 4, 18, 9))
        pygame.draw.ellipse(surf, hair_hl, (hx + 4, hy - 4, 10, 4))
        pygame.draw.polygon(surf, hair,
                            [(hx + 3, hy - 2), (hx + 5, hy - 6), (hx + 9, hy - 3)])
        pygame.draw.polygon(surf, hair,
                            [(hx + 9, hy - 3), (hx + 12, hy - 7), (hx + 15, hy - 3)])
        pygame.draw.line(surf, hair_hl, (hx + 6, hy - 4), (hx + 13, hy - 5), 1)

    elif direction == 'up':
        pygame.draw.ellipse(surf, skin, (hx, hy, 20, 17))
        pygame.draw.circle(surf, skin_sh, (hx - 1, hy + 8), 3)
        pygame.draw.circle(surf, skin_sh, (hx + 21, hy + 8), 3)
        pygame.draw.rect(surf, skin_sh, (hx + 3, hy + 12, 14, 5), border_radius=2)
        pygame.draw.ellipse(surf, hair_d, (hx - 1, hy + 5, 22, 12))
        pygame.draw.ellipse(surf, hair, (hx - 1, hy - 4, 22, 13))
        pygame.draw.ellipse(surf, hair_hl, (hx + 4, hy - 3, 11, 5))
        pygame.draw.line(surf, hair_d, (hx + 8, hy + 9), (hx + 10, hy + 15), 2)
        pygame.draw.line(surf, hair_d, (hx + 13, hy + 9), (hx + 12, hy + 15), 2)

    elif direction == 'left':
        pygame.draw.ellipse(surf, skin, (hx - 2, hy, 16, 17))
        pygame.draw.circle(surf, skin_sh, (hx + 12, hy + 8), 3)
        pygame.draw.ellipse(surf, stubble, (hx - 2, hy + 10, 13, 6))
        pygame.draw.ellipse(surf, skin, (hx, hy + 4, 11, 8))
        pygame.draw.polygon(surf, skin,
                            [(hx - 5, hy + 8), (hx - 1, hy + 9), (hx - 1, hy + 12)])
        pygame.draw.line(surf, hair_d, (hx, hy + 6), (hx + 4, hy + 6), 2)
        pygame.draw.rect(surf, (250, 250, 250), (hx + 1, hy + 8, 4, 3))
        pygame.draw.rect(surf, eyes, (hx + 1, hy + 8, 2, 3))
        pygame.draw.rect(surf, eye_d, (hx + 1, hy + 10, 2, 1))
        pygame.draw.rect(surf, hair_d, (hx + 9, hy + 1, 5, 9), border_radius=2)
        pygame.draw.ellipse(surf, hair, (hx - 3, hy - 4, 17, 9))
        pygame.draw.ellipse(surf, hair_hl, (hx + 1, hy - 4, 9, 4))
        pygame.draw.polygon(surf, hair,
                            [(hx - 2, hy - 1), (hx - 6, hy - 5), (hx, hy - 4)])

    else:  # right
        pygame.draw.ellipse(surf, skin, (hx + 6, hy, 16, 17))
        pygame.draw.circle(surf, skin_sh, (hx + 4, hy + 8), 3)
        pygame.draw.ellipse(surf, stubble, (hx + 5, hy + 10, 13, 6))
        pygame.draw.ellipse(surf, skin, (hx + 5, hy + 4, 11, 8))
        pygame.draw.polygon(surf, skin,
                            [(hx + 23, hy + 8), (hx + 19, hy + 9),
                             (hx + 19, hy + 12)])
        pygame.draw.line(surf, hair_d, (hx + 12, hy + 6), (hx + 16, hy + 6), 2)
        pygame.draw.rect(surf, (250, 250, 250), (hx + 11, hy + 8, 4, 3))
        pygame.draw.rect(surf, eyes, (hx + 13, hy + 8, 2, 3))
        pygame.draw.rect(surf, eye_d, (hx + 13, hy + 10, 2, 1))
        pygame.draw.rect(surf, hair_d, (hx + 2, hy + 1, 5, 9), border_radius=2)
        pygame.draw.ellipse(surf, hair, (hx + 2, hy - 4, 17, 9))
        pygame.draw.ellipse(surf, hair_hl, (hx + 6, hy - 4, 9, 4))
        pygame.draw.polygon(surf, hair,
                            [(hx + 18, hy - 1), (hx + 22, hy - 5),
                             (hx + 16, hy - 4)])

    if direction in ('left', 'right'):
        narrow = pygame.transform.smoothscale(surf, (46, H))
        result = pygame.Surface((W, H), pygame.SRCALPHA)
        result.blit(narrow, (5, 0))
        surf = result
    return surf


# ---------------------------------------------------------------------------
#  СКЕЛЕТ (48x58) — 4 направления, idle/walk(1,2)/attack
# ---------------------------------------------------------------------------
def _make_skeleton(direction='down', frame=0, state='idle'):
    W, H = 48, 58
    surf = pygame.Surface((W, H), pygame.SRCALPHA)

    walking = (state == 'walk')
    attacking = (state == 'attack')

    bob = 0
    if walking:
        bob = -1 if frame == 1 else (-2 if frame == 2 else 0)

    lx = 0
    ly = 0
    if attacking:
        if direction == 'left':
            lx = -2
        elif direction == 'right':
            lx = 2
        elif direction == 'up':
            ly = -2
        else:
            ly = 1

    bone = (228, 222, 200)
    bone_sh = (172, 165, 145)
    dark = (35, 30, 40)
    cloth = (72, 62, 86)
    cloth_dark = (48, 40, 60)
    rust = (156, 136, 118)
    rust_dark = (108, 88, 74)

    pygame.draw.ellipse(surf, (0, 0, 0, 90), (4, 44, 40, 12))

    pygame.draw.polygon(surf, cloth_dark,
                        [(12 + lx, 32 + bob + ly), (36 + lx, 32 + bob + ly),
                         (40 + lx, 44 + bob + ly), (8 + lx, 44 + bob + ly)])
    pygame.draw.polygon(surf, cloth,
                        [(16 + lx, 33 + bob + ly), (30 + lx, 33 + bob + ly),
                         (27 + lx, 42 + bob + ly), (19 + lx, 42 + bob + ly)])

    if direction in ('down', 'up'):
        l_y = 40 + bob
        r_y = 40 + bob
        if walking:
            if frame == 1:
                l_y -= 4
            elif frame == 2:
                r_y -= 4
        pygame.draw.rect(surf, bone, (18 + lx, l_y, 4, 12), border_radius=2)
        pygame.draw.rect(surf, bone, (26 + lx, r_y, 4, 12), border_radius=2)
        pygame.draw.circle(surf, bone_sh, (20 + lx, l_y + 6), 3)
        pygame.draw.circle(surf, bone_sh, (28 + lx, r_y + 6), 3)
        pygame.draw.rect(surf, bone_sh, (17 + lx, l_y + 11, 6, 3),
                         border_radius=1)
        pygame.draw.rect(surf, bone_sh, (25 + lx, r_y + 11, 6, 3),
                         border_radius=1)
    else:
        l_x = 22 + lx
        r_x = 26 + lx
        if walking:
            if frame == 1:
                l_x -= 5
            elif frame == 2:
                r_x += 4
        pygame.draw.rect(surf, bone, (l_x, 40 + bob, 4, 12), border_radius=2)
        pygame.draw.rect(surf, bone_sh, (r_x, 40 + bob, 4, 12), border_radius=2)
        pygame.draw.rect(surf, bone_sh, (l_x - 1, 51 + bob, 6, 3),
                         border_radius=1)
        pygame.draw.rect(surf, bone_sh, (r_x, 51 + bob, 6, 3), border_radius=1)

    cx = 24 + lx
    ty = 18 + bob + ly

    pygame.draw.rect(surf, bone_sh, (cx - 2, ty, 4, 17), border_radius=1)
    if direction in ('down', 'up'):
        for i in range(4):
            ry = ty + 2 + i * 4
            w = 10 if i % 2 == 0 else 9
            pygame.draw.ellipse(surf, bone, (cx - w, ry, w * 2, 3), 1)
            pygame.draw.line(surf, bone_sh, (cx - w + 1, ry + 1),
                             (cx + w - 1, ry + 1), 1)
    else:
        for i in range(4):
            ry = ty + 2 + i * 4
            pygame.draw.rect(surf, bone, (cx - 6, ry, 12, 2), border_radius=1)

    arm_off = 0
    if walking:
        arm_off = -2 if frame == 1 else 2

    if direction == 'left':
        pygame.draw.rect(surf, bone_sh, (cx + 6, ty + 3 - arm_off, 4, 13),
                         border_radius=2)
        pygame.draw.rect(surf, bone, (cx - 10, ty + 3 + arm_off, 4, 13),
                         border_radius=2)
        if attacking:
            pygame.draw.line(surf, rust, (cx - 10, ty + 14),
                             (cx - 26, ty + 10), 4)
            pygame.draw.line(surf, (235, 235, 245), (cx - 26, ty + 10),
                             (cx - 30, ty + 9), 2)
        else:
            pygame.draw.line(surf, rust_dark, (cx - 10, ty + 14),
                             (cx - 16, ty + 26), 3)
    elif direction == 'right':
        pygame.draw.rect(surf, bone_sh, (cx - 10, ty + 3 - arm_off, 4, 13),
                         border_radius=2)
        pygame.draw.rect(surf, bone, (cx + 6, ty + 3 + arm_off, 4, 13),
                         border_radius=2)
        if attacking:
            pygame.draw.line(surf, rust, (cx + 10, ty + 14),
                             (cx + 26, ty + 10), 4)
            pygame.draw.line(surf, (235, 235, 245), (cx + 26, ty + 10),
                             (cx + 30, ty + 9), 2)
        else:
            pygame.draw.line(surf, rust_dark, (cx + 10, ty + 14),
                             (cx + 16, ty + 26), 3)
    else:
        pygame.draw.rect(surf, bone, (cx - 14, ty + 3 + arm_off, 4, 13),
                         border_radius=2)
        pygame.draw.rect(surf, bone, (cx + 10, ty + 3 - arm_off, 4, 13),
                         border_radius=2)
        if attacking and direction == 'down':
            pygame.draw.line(surf, rust, (cx + 12, ty + 14),
                             (cx + 16, ty + 30), 4)
            pygame.draw.line(surf, (235, 235, 245), (cx + 16, ty + 30),
                             (cx + 17, ty + 34), 2)
        elif attacking and direction == 'up':
            pygame.draw.line(surf, rust, (cx + 12, ty + 10),
                             (cx + 14, ty - 6), 4)
        else:
            pygame.draw.line(surf, rust_dark, (cx + 12, ty + 14),
                             (cx + 15, ty + 26), 3)

    sx = 14 + lx
    sy = 4 + bob + ly

    if direction == 'down':
        pygame.draw.ellipse(surf, bone, (sx, sy, 20, 16))
        pygame.draw.rect(surf, bone, (sx + 3, sy + 12, 14, 6), border_radius=2)
        pygame.draw.rect(surf, dark, (sx + 4, sy + 6, 4, 5), border_radius=1)
        pygame.draw.rect(surf, dark, (sx + 12, sy + 6, 4, 5), border_radius=1)
        pygame.draw.polygon(surf, dark,
                            [(sx + 9, sy + 10), (sx + 11, sy + 10),
                             (sx + 10, sy + 12)])
        for i in range(3):
            pygame.draw.line(surf, dark, (sx + 6 + i * 4, sy + 15),
                             (sx + 6 + i * 4, sy + 18), 1)
    elif direction == 'up':
        pygame.draw.ellipse(surf, bone, (sx, sy, 20, 16))
        pygame.draw.line(surf, bone_sh, (sx + 6, sy + 2), (sx + 10, sy + 9), 2)
        pygame.draw.line(surf, bone_sh, (sx + 13, sy + 3), (sx + 11, sy + 10), 2)
        pygame.draw.rect(surf, bone_sh, (sx + 3, sy + 12, 14, 6),
                         border_radius=2)
    elif direction == 'left':
        pygame.draw.ellipse(surf, bone, (sx - 2, sy, 17, 16))
        pygame.draw.rect(surf, bone, (sx - 2, sy + 12, 11, 6), border_radius=2)
        pygame.draw.rect(surf, dark, (sx + 1, sy + 6, 4, 5), border_radius=1)
        pygame.draw.line(surf, dark, (sx - 1, sy + 15), (sx - 1, sy + 18), 1)
        pygame.draw.line(surf, dark, (sx + 3, sy + 15), (sx + 3, sy + 18), 1)
    else:
        pygame.draw.ellipse(surf, bone, (sx + 2, sy, 17, 16))
        pygame.draw.rect(surf, bone, (sx + 6, sy + 12, 11, 6), border_radius=2)
        pygame.draw.rect(surf, dark, (sx + 11, sy + 6, 4, 5), border_radius=1)
        pygame.draw.line(surf, dark, (sx + 14, sy + 15), (sx + 14, sy + 18), 1)
        pygame.draw.line(surf, dark, (sx + 10, sy + 15), (sx + 10, sy + 18), 1)

    return surf


# ---------------------------------------------------------------------------
#  Прочие спрайты
# ---------------------------------------------------------------------------
def _make_barrel():
    surf = pygame.Surface((40, 48), pygame.SRCALPHA)
    pygame.draw.ellipse(surf, (0, 0, 0, 90), (2, 36, 36, 12))
    pygame.draw.rect(surf, (120, 80, 40), (4, 12, 32, 28))
    pygame.draw.rect(surf, (95, 62, 30), (22, 12, 14, 28))
    pygame.draw.ellipse(surf, (150, 100, 50), (4, 4, 32, 16))
    pygame.draw.ellipse(surf, (100, 70, 35), (8, 8, 24, 10))
    pygame.draw.line(surf, (60, 40, 20), (4, 22), (36, 22), 2)
    pygame.draw.line(surf, (60, 40, 20), (4, 32), (36, 32), 2)
    pygame.draw.rect(surf, (150, 145, 140), (3, 20, 34, 4))
    pygame.draw.rect(surf, (150, 145, 140), (3, 30, 34, 4))
    return surf


def _make_cart():
    surf = pygame.Surface((90, 70), pygame.SRCALPHA)
    pygame.draw.ellipse(surf, (0, 0, 0, 100), (3, 48, 84, 20))
    pygame.draw.rect(surf, (110, 75, 40), (10, 20, 70, 30))
    pygame.draw.rect(surf, (82, 55, 28), (10, 36, 70, 14))
    for i in range(4):
        pygame.draw.line(surf, (70, 45, 25), (10, 24 + i * 7), (80, 24 + i * 7), 1)
    pygame.draw.circle(surf, (60, 40, 20), (20, 50), 8, 3)
    pygame.draw.circle(surf, (60, 40, 20), (70, 50), 8, 3)
    pygame.draw.circle(surf, (140, 135, 130), (20, 50), 3)
    pygame.draw.circle(surf, (140, 135, 130), (70, 50), 3)
    pygame.draw.polygon(surf, (30, 20, 10), [(75, 15), (88, 25), (80, 40)])
    pygame.draw.line(surf, (70, 50, 30), (10, 28), (0, 40), 3)
    return surf


def _make_crosshair():
    surf = pygame.Surface((32, 32), pygame.SRCALPHA)
    cx, cy = 16, 16
    pygame.draw.circle(surf, (0, 0, 0), (cx, cy), 11, 2)
    pygame.draw.circle(surf, (255, 255, 255), (cx, cy), 9, 2)
    pygame.draw.line(surf, (0, 0, 0), (cx, 0), (cx, 10), 3)
    pygame.draw.line(surf, (0, 0, 0), (cx, 22), (cx, 32), 3)
    pygame.draw.line(surf, (0, 0, 0), (0, cy), (10, cy), 3)
    pygame.draw.line(surf, (0, 0, 0), (22, cy), (32, cy), 3)
    pygame.draw.line(surf, (255, 255, 255), (cx, 2), (cx, 9), 1)
    pygame.draw.line(surf, (255, 255, 255), (cx, 23), (cx, 30), 1)
    pygame.draw.line(surf, (255, 255, 255), (2, cy), (9, cy), 1)
    pygame.draw.line(surf, (255, 255, 255), (23, cy), (30, cy), 1)
    pygame.draw.circle(surf, (255, 255, 255), (cx, cy), 2)
    return surf


def _make_coin():
    surf = pygame.Surface((18, 22), pygame.SRCALPHA)
    pygame.draw.ellipse(surf, (0, 0, 0, 80), (2, 16, 14, 6))
    pygame.draw.ellipse(surf, (200, 155, 60), (3, 3, 12, 14))
    pygame.draw.ellipse(surf, (240, 200, 90), (4, 4, 10, 12))
    pygame.draw.ellipse(surf, (170, 120, 40), (5, 6, 8, 10), 1)
    pygame.draw.circle(surf, (255, 255, 220), (8, 7), 2)
    pygame.draw.line(surf, (255, 240, 180), (6, 5), (8, 5), 1)
    return surf


def get_sprite(kind, direction='down', frame=0, state='idle'):
    if kind == 'player':
        key = ('player', direction, frame, state, _app_key())
        if key not in _sprites:
            _sprites[key] = _make_player(direction, frame, state, _player_appearance)
        return _sprites[key]

    if kind == 'skeleton':
        key = ('skeleton', direction, frame, state)
        if key not in _sprites:
            _sprites[key] = _make_skeleton(direction, frame, state)
        return _sprites[key]

    if kind not in _sprites:
        makers = {
            'barrel': _make_barrel,
            'cart': _make_cart,
            'crosshair': _make_crosshair,
            'coin': _make_coin,
        }
        _sprites[kind] = makers[kind]()
    return _sprites[kind]


def get_tinted_sprite(kind, direction='down', frame=0, state='idle',
                      tint=(190, 110, 110)):
    app_key = _app_key() if kind == 'player' else None
    key = (kind, direction, frame, state, tint, app_key)
    if key not in _tinted_cache:
        base = get_sprite(kind, direction, frame, state).copy()
        base.fill(tint, special_flags=pygame.BLEND_RGB_ADD)
        _tinted_cache[key] = base
    return _tinted_cache[key]