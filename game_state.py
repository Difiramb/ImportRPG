import pygame
import math
import random
import saves
from assets import get_sprite, get_tinted_sprite, get_font, \
    set_player_appearance, get_player_appearance
from states import BaseState
from ui import Button, key_display_name
import audio
from settings import STATS_CONFIG, STAT_DESCRIPTIONS, STAT_NAMES_RU


# ---------------------------------------------------------------------------
# Локальные игровые константы
# ---------------------------------------------------------------------------
SPRINT_MULTIPLIER = 1.5
CHARGE_MIN_TIME = 0.15
HEAVY_CHARGE_DURATION = 0.40
LIGHT_ATTACK_COOLDOWN = 0.30
HEAVY_ATTACK_COOLDOWN = 0.70
LIGHT_ATTACK_DAMAGE_MULT = 0.70
HEAVY_ATTACK_DAMAGE_MULT = 1.60
LIGHT_ATTACK_RADIUS = 70
HEAVY_ATTACK_RADIUS = 100
LIGHT_ATTACK_ARC = math.radians(80)
HEAVY_ATTACK_ARC = math.radians(130)

SKILLS = {
    'arc': {
        'name': 'Горизонтальная дуга',
        'type': 'arc',
        'focus_cost': 20,
        'cooldown': 3.0,
        'damage_mult': 1.8,
        'radius': 105,
        'arc': math.radians(140),
        'color': (255, 220, 100),
    },
    'cross': {
        'name': 'Вертикальный крест',
        'type': 'circle',
        'focus_cost': 25,
        'cooldown': 4.5,
        'damage_mult': 1.5,
        'radius': 95,
        'color': (180, 220, 255),
    },
    'dash': {
        'name': 'Линейный рывок',
        'type': 'dash',
        'focus_cost': 30,
        'cooldown': 5.0,
        'damage_mult': 1.4,
        'dash_distance': 220,
        'color': (255, 150, 150),
    },
    'spin': {
        'name': 'Вихрь',
        'type': 'circle',
        'focus_cost': 35,
        'cooldown': 6.0,
        'damage_mult': 2.0,
        'radius': 120,
        'color': (255, 150, 255),
    },
    'bolt': {
        'name': 'Молния',
        'type': 'dash',
        'focus_cost': 40,
        'cooldown': 7.0,
        'damage_mult': 2.2,
        'dash_distance': 300,
        'color': (200, 255, 100),
    },
}

SKILL_SOUND_MAP = {
    'arc': 'skill1', 'cross': 'skill2', 'dash': 'skill3',
    'spin': 'skill2', 'bolt': 'skill3',
}

STAT_COLORS = {
    "strength":  (255, 130, 100),
    "agility":   (130, 255, 130),
    "speed":     (255, 240, 100),
    "mana":      (130, 180, 255),
    "knowledge": (200, 130, 255),
    "vitality":  (255, 100, 130),
}


def _draw_diamond(surface, cx, cy, size, color):
    pts = [(cx, cy - size), (cx + size, cy), (cx, cy + size), (cx - size, cy)]
    pygame.draw.polygon(surface, color, pts)
    pygame.draw.polygon(surface, (15, 10, 10), pts, 1)


class Camera:
    def __init__(self, screen_w, screen_h):
        self.x = 0.0
        self.y = 0.0
        self.screen_w = screen_w
        self.screen_h = screen_h

    def follow(self, tx, ty, world_w, world_h):
        self.x = tx - self.screen_w / 2
        self.y = ty - self.screen_h / 2
        if world_w > self.screen_w:
            self.x = max(0, min(world_w - self.screen_w, self.x))
        else:
            self.x = (world_w - self.screen_w) / 2
        if world_h > self.screen_h:
            self.y = max(0, min(world_h - self.screen_h, self.y))
        else:
            self.y = (world_h - self.screen_h) / 2
        self.x = int(self.x)
        self.y = int(self.y)


def _dir_from_vec(dx, dy, fallback='down'):
    if abs(dx) < 0.001 and abs(dy) < 0.001:
        return fallback
    if abs(dx) > abs(dy):
        return 'right' if dx > 0 else 'left'
    return 'down' if dy > 0 else 'up'


class Particle:
    def __init__(self, x, y, z, vx, vy, vz, color, size, life,
                 gravity=260.0, drag=1.5, bounce=0.35):
        self.x = x
        self.y = y
        self.z = z
        self.vx = vx
        self.vy = vy
        self.vz = vz
        self.color = color
        self.size = size
        self.life = life
        self.max_life = life
        self.gravity = gravity
        self.drag = drag
        self.bounce = bounce
        self.alive = True

    def update(self, dt):
        self.life -= dt
        if self.life <= 0:
            self.alive = False
            return
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.z += self.vz * dt
        self.vz -= self.gravity * dt
        damp = max(0.0, 1.0 - self.drag * dt)
        self.vx *= damp
        self.vy *= damp
        if self.z < 0:
            self.z = 0
            if self.bounce > 0 and abs(self.vz) > 20:
                self.vz = -self.vz * self.bounce
            else:
                self.vz = 0
                self.bounce = 0
            self.vx *= 0.65
            self.vy *= 0.65

    def draw(self, screen, camera):
        sx = int(self.x - camera.x)
        sy = int(self.y - camera.y - self.z)
        alpha = int(255 * max(0.0, min(1.0, self.life / self.max_life)))
        if alpha <= 4:
            return
        size = max(1, int(self.size * (0.5 + 0.5 * self.life / self.max_life)))
        surf = pygame.Surface((size * 2 + 2, size * 2 + 2), pygame.SRCALPHA)
        r, g, b = self.color[:3]
        col_alpha = self.color[3] if len(self.color) > 3 else 255
        a = int(col_alpha * alpha / 255)
        pygame.draw.circle(surf, (r, g, b, a), (size + 1, size + 1), size)
        screen.blit(surf, (sx - size - 1, sy - size - 1))


class FloatingText:
    def __init__(self, x, y, text, color=(255, 240, 200), life=0.7, font_size=18):
        self.x = x
        self.y = y
        self.text = text
        self.color = color
        self.life = life
        self.max_life = life
        self.alive = True
        self.font = get_font(font_size, bold=True)

    def update(self, dt):
        self.life -= dt
        self.y -= 38 * dt
        if self.life <= 0:
            self.alive = False

    def draw(self, screen, camera):
        alpha = int(255 * max(0.0, min(1.0, self.life / self.max_life)))
        if alpha <= 4:
            return
        surf = self.font.render(self.text, True, self.color)
        shadow = self.font.render(self.text, True, (15, 10, 10))
        surf.set_alpha(alpha)
        shadow.set_alpha(alpha)
        sx = int(self.x - camera.x - surf.get_width() // 2)
        sy = int(self.y - camera.y - 36)
        screen.blit(shadow, (sx + 1, sy + 1))
        screen.blit(surf, (sx, sy))


class HitFlash:
    def __init__(self, x, y, color=(255, 245, 210), radius_start=8,
                 radius_end=42, duration=0.18):
        self.x = x
        self.y = y
        self.color = color
        self.radius_start = radius_start
        self.radius_end = radius_end
        self.duration = duration
        self.time = 0.0
        self.alive = True

    def update(self, dt):
        self.time += dt
        if self.time >= self.duration:
            self.alive = False

    def draw(self, screen, camera):
        t = self.time / self.duration
        radius = int(self.radius_start + (self.radius_end - self.radius_start) * t)
        alpha = int(220 * (1.0 - t))
        size = radius * 2 + 4
        surf = pygame.Surface((size, size), pygame.SRCALPHA)
        cx = cy = size // 2
        r, g, b = self.color
        pygame.draw.circle(surf, (r, g, b, alpha), (cx, cy), radius,
                           max(2, int(4 * (1 - t))))
        pygame.draw.circle(surf, (255, 255, 255, int(alpha * 0.7)),
                           (cx, cy), max(2, int(radius * 0.5)))
        sx = int(self.x - camera.x - cx)
        sy = int(self.y - camera.y - 24 - cy)
        screen.blit(surf, (sx, sy))


class SkillEffect:
    def __init__(self, x, y, angle, radius, arc, color, duration=0.4, thick=6):
        self.x = x
        self.y = y
        self.angle = angle
        self.radius = radius
        self.arc = arc
        self.color = color
        self.time = 0.0
        self.duration = duration
        self.alive = True
        self.thick = thick

    def update(self, dt):
        self.time += dt
        if self.time >= self.duration:
            self.alive = False

    def draw(self, screen, camera):
        t = self.time / self.duration
        alpha = int(255 * (1.0 - t))
        size = int(self.radius * 2 + 60)
        surf = pygame.Surface((size, size), pygame.SRCALPHA)
        cx = cy = size // 2
        r, g, b = self.color
        n = max(8, int(math.degrees(self.arc) / 3))
        for i in range(n + 1):
            frac = i / n
            a = self.angle - self.arc / 2 + self.arc * frac
            px = cx + math.cos(a) * self.radius
            py = cy + math.sin(a) * self.radius
            pygame.draw.circle(surf, (r, g, b, alpha), (int(px), int(py)), self.thick)
        for i in range(0, n + 1, 2):
            frac = i / n
            a = self.angle - self.arc / 2 + self.arc * frac
            px = cx + math.cos(a) * (self.radius - 10)
            py = cy + math.sin(a) * (self.radius - 10)
            pygame.draw.circle(surf, (255, 255, 255, int(alpha * 0.75)),
                               (int(px), int(py)), max(2, self.thick // 2))
        sx = int(self.x - camera.x - cx)
        sy = int(self.y - camera.y - 26 - cy)
        screen.blit(surf, (sx, sy))


class Coin:
    def __init__(self, x, y, vx, vy, value=1):
        self.x = x
        self.y = y
        self.z = 20.0
        self.vx = vx
        self.vy = vy
        self.vz = 140.0
        self.value = value
        self.alive = True
        self.pickup_delay = 0.4
        self.bob_phase = random.uniform(0, math.tau)
        self.life = 30.0

    def update(self, dt, player):
        if not self.alive:
            return False
        self.life -= dt
        if self.life <= 0:
            self.alive = False
            return False
        if self.pickup_delay > 0:
            self.pickup_delay -= dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.z += self.vz * dt
        self.vz -= 400.0 * dt
        damp = max(0.0, 1.0 - 3.0 * dt)
        self.vx *= damp
        self.vy *= damp
        if self.z < 0:
            self.z = 0
            if abs(self.vz) > 30:
                self.vz = -self.vz * 0.4
            else:
                self.vz = 0
            self.vx *= 0.5
            self.vy *= 0.5
        self.bob_phase += dt * 4.0
        if self.pickup_delay <= 0:
            dx = player.x - self.x
            dy = player.y - self.y
            if dx * dx + dy * dy < 32 * 32:
                self.alive = False
                return True
        return False

    def draw(self, screen, camera):
        sprite = get_sprite('coin')
        bob = math.sin(self.bob_phase) * 2 if self.z < 1 else 0
        sx = int(self.x - camera.x - sprite.get_width() // 2)
        sy = int(self.y - camera.y - sprite.get_height() - self.z + bob)
        screen.blit(sprite, (sx, sy))


class EnergyConcentrate:
    def __init__(self, x, y, mana_amount=15):
        self.x = x
        self.y = y
        self.z = 20.0
        self.vx = random.uniform(-60, 60)
        self.vy = random.uniform(-60, 60)
        self.vz = 140.0
        self.mana_amount = mana_amount
        self.alive = True
        self.pickup_delay = 0.3
        self.bob_phase = random.uniform(0, math.tau)
        self.life = 30.0

    def update(self, dt, player):
        if not self.alive:
            return False
        self.life -= dt
        if self.life <= 0:
            self.alive = False
            return False
        if self.pickup_delay > 0:
            self.pickup_delay -= dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.z += self.vz * dt
        self.vz -= 400.0 * dt
        damp = max(0.0, 1.0 - 3.0 * dt)
        self.vx *= damp
        self.vy *= damp
        if self.z < 0:
            self.z = 0
            if abs(self.vz) > 30:
                self.vz = -self.vz * 0.4
            else:
                self.vz = 0
            self.vx *= 0.5
            self.vy *= 0.5
        self.bob_phase += dt * 4.0
        if self.pickup_delay <= 0:
            dx = player.x - self.x
            dy = player.y - self.y
            if dx * dx + dy * dy < 34 * 34:
                player.focus = min(player.focus_max, player.focus + self.mana_amount)
                self.alive = False
                return True
        return False

    def draw(self, screen, camera):
        bob = math.sin(self.bob_phase) * 2 if self.z < 1 else 0
        sx = int(self.x - camera.x)
        sy = int(self.y - camera.y - self.z + bob)
        glow = pygame.Surface((48, 48), pygame.SRCALPHA)
        pygame.draw.circle(glow, (100, 200, 255, 70), (24, 24), 22)
        pygame.draw.circle(glow, (150, 220, 255, 190), (24, 24), 13)
        pygame.draw.circle(glow, (255, 255, 255, 230), (24, 24), 6)
        screen.blit(glow, (sx - 24, sy - 24))


class Entity:
    def __init__(self, x, y, kind, sprite_kind=None):
        self.x = x
        self.y = y
        self.kind = kind
        self.sprite_kind = sprite_kind or kind
        self.alive = True
        self.hp = 100
        self.max_hp = 100
        self.walk_phase = 0.0
        self.is_moving = False
        self.facing = 'down'
        self.hurt_timer = 0.0
        self.shake_timer = 0.0
        self.enemy_level = 1

    def collision_rect(self):
        return pygame.Rect(int(self.x) - 12, int(self.y) - 8, 24, 16)

    def take_damage(self, amount, from_x=None, from_y=None):
        self.hp -= amount
        self.hurt_timer = 0.16
        if self.hp <= 0:
            self.alive = False

    def _anim_frame(self):
        if self.is_moving:
            return 1 if int(self.walk_phase / 1.4) % 2 == 0 else 2
        return 0

    def draw(self, screen, camera):
        state = 'walk' if self.is_moving else 'idle'
        if getattr(self, 'attack_anim', 0.0) > 0:
            state = 'attack'
        frame = self._anim_frame() if state == 'walk' else 0
        if self.hurt_timer > 0:
            sprite = get_tinted_sprite(self.sprite_kind, self.facing, frame,
                                       state, (210, 120, 120))
        else:
            sprite = get_sprite(self.sprite_kind, self.facing, frame, state)
        bob = int(math.sin(self.walk_phase * 2.0) * 1.5) if self.is_moving else 0
        sx = int(self.x - camera.x - sprite.get_width() // 2)
        sy = int(self.y - camera.y - (sprite.get_height() - 8)) + bob
        if self.shake_timer > 0:
            sx += random.randint(-2, 2)
            sy += random.randint(-2, 2)
        screen.blit(sprite, (sx, sy))


class Obstacle(Entity):
    def __init__(self, x, y, kind):
        super().__init__(x, y, kind)
        if kind == 'barrel':
            self.hp = 30
            self.max_hp = 30
        elif kind == 'cart':
            self.hp = 80
            self.max_hp = 80

    def collision_rect(self):
        if self.kind == 'barrel':
            return pygame.Rect(int(self.x) - 12, int(self.y) - 6, 24, 12)
        if self.kind == 'cart':
            return pygame.Rect(int(self.x) - 40, int(self.y) - 12, 80, 20)
        return super().collision_rect()

    def take_damage(self, amount, from_x=None, from_y=None):
        self.hp -= amount
        self.hurt_timer = 0.12
        self.shake_timer = 0.18
        if self.hp <= 0:
            self.alive = False

    def update(self, dt):
        if self.hurt_timer > 0:
            self.hurt_timer -= dt
        if self.shake_timer > 0:
            self.shake_timer -= dt

    def draw(self, screen, camera):
        sprite = get_sprite(self.sprite_kind)
        if self.hurt_timer > 0:
            sprite = get_tinted_sprite(self.sprite_kind, tint=(120, 90, 70))
        sx = int(self.x - camera.x - sprite.get_width() // 2)
        sy = int(self.y - camera.y - (sprite.get_height() - 8))
        if self.shake_timer > 0:
            sx += random.randint(-2, 2)
            sy += random.randint(-1, 1)
        screen.blit(sprite, (sx, sy))


class Enemy(Entity):
    def __init__(self, x, y):
        super().__init__(x, y, 'skeleton')
        self.speed = 55
        self.damage_timer = 0.0
        self.attack_anim = 0.0
        self.kb_vx = 0.0
        self.kb_vy = 0.0
        self.did_hit_player = False
        self.display_name = "Скелет-воин"
        self.enemy_level = 1
        self.last_damage = 8

    def collision_rect(self):
        return pygame.Rect(int(self.x) - 10, int(self.y) - 6, 20, 12)

    def take_damage(self, amount, from_x=None, from_y=None):
        self.hp -= amount
        self.hurt_timer = 0.18
        if from_x is not None:
            ang = math.atan2(self.y - from_y, self.x - from_x)
            self.kb_vx = math.cos(ang) * 210
            self.kb_vy = math.sin(ang) * 210
        if self.hp <= 0:
            self.alive = False

    def update(self, dt, player, entities):
        self.did_hit_player = False
        if not self.alive:
            return False
        if self.hurt_timer > 0:
            self.hurt_timer -= dt
        if self.attack_anim > 0:
            self.attack_anim -= dt
        if self.damage_timer > 0:
            self.damage_timer -= dt
        if abs(self.kb_vx) > 1 or abs(self.kb_vy) > 1:
            nx = self.x + self.kb_vx * dt
            ny = self.y + self.kb_vy * dt
            test_rect = pygame.Rect(int(nx) - 10, int(ny) - 6, 20, 12)
            blocked = False
            for ob in entities:
                if ob is self or not ob.alive:
                    continue
                if test_rect.colliderect(ob.collision_rect()):
                    blocked = True
                    break
            if not blocked:
                self.x, self.y = nx, ny
            else:
                self.kb_vx = 0
                self.kb_vy = 0
            damp = max(0.0, 1.0 - 10.0 * dt)
            self.kb_vx *= damp
            self.kb_vy *= damp
        dx = player.x - self.x
        dy = player.y - self.y
        dist = math.hypot(dx, dy)
        self.facing = _dir_from_vec(dx, dy, self.facing)
        if dist > 30:
            dx /= dist
            dy /= dist
            nx = self.x + dx * self.speed * dt
            ny = self.y + dy * self.speed * dt
            test_rect = pygame.Rect(int(nx) - 10, int(ny) - 6, 20, 12)
            blocked = False
            for ob in entities:
                if ob is self or not ob.alive:
                    continue
                if test_rect.colliderect(ob.collision_rect()):
                    blocked = True
                    break
            if not blocked:
                self.x, self.y = nx, ny
                self.walk_phase += dt * 8.0
                self.is_moving = True
            else:
                self.is_moving = False
        else:
            self.is_moving = False
        if dist < 35 and self.damage_timer <= 0:
            dmg = 8
            if getattr(player, 'blocking', False):
                dmg = max(1, dmg // 2)
            armor = getattr(player, 'armor', 0.0)
            dmg = max(1, int(dmg - armor * 0.5))
            player.hp -= dmg
            self.last_damage = dmg
            self.damage_timer = 0.7
            self.attack_anim = 0.25
            self.did_hit_player = True
        return self.did_hit_player


class SlashEffect:
    def __init__(self, x, y, angle):
        self.x = x
        self.y = y
        self.angle = angle
        self.time = 0
        self.duration = 0.22
        self.alive = True
        self.arc_width = math.radians(105)
        self.radius = 66

    def update(self, dt):
        self.time += dt
        if self.time >= self.duration:
            self.alive = False

    def draw(self, screen, camera):
        t = self.time / self.duration
        sweep = -self.arc_width / 2 + self.arc_width * t
        current = self.angle + sweep
        alpha = int(255 * (1 - t))
        size = int(self.radius * 2 + 48)
        surf = pygame.Surface((size, size), pygame.SRCALPHA)
        cx = cy = size // 2
        for i in range(-10, 11):
            a = current + i * 0.045
            px = cx + math.cos(a) * self.radius
            py = cy + math.sin(a) * self.radius
            pygame.draw.circle(surf, (255, 255, 255, alpha), (int(px), int(py)), 4)
        for i in range(-7, 8):
            a = current + i * 0.045
            px = cx + math.cos(a) * (self.radius - 8)
            py = cy + math.sin(a) * (self.radius - 8)
            pygame.draw.circle(surf, (255, 235, 165, int(alpha * 0.85)),
                               (int(px), int(py)), 3)
        tip_x = cx + math.cos(current + 0.3) * self.radius
        tip_y = cy + math.sin(current + 0.3) * self.radius
        pygame.draw.circle(surf, (255, 250, 220, alpha), (int(tip_x), int(tip_y)), 6)
        sx = int(self.x - camera.x - cx)
        sy = int(self.y - camera.y - 26 - cy)
        screen.blit(surf, (sx, sy))


class Player(Entity):
    def __init__(self, x, y):
        super().__init__(x, y, 'player')
        self.speed = 240
        self.aim_angle = 0.0
        self.attack_cooldown = 0.0
        self.attack_cooldown_max = 0.38
        self.attack_anim_duration = 0.22
        self.attack_anim = 0.0
        self.step_dust_timer = 0.0

        self.level = 1
        self.xp = 0
        self.xp_next = 100
        self.base_damage = 60
        self.focus = 100.0
        self.focus_max = 100.0
        self.focus_regen = 14.0
        self.skill_cooldowns = {k: 0.0 for k in SKILLS}
        self.max_skill_cooldowns = {k: SKILLS[k]['cooldown'] for k in SKILLS}
        self.dash_state = None
        self.display_name = "Герой"

        self.stamina = 100.0
        self.max_stamina = 100.0
        self.stamina_exhausted = False

        self.mode = "travel"
        self.weapon = "fists"
        self.quick_potion = None
        self.potion_count = 3

        self.roll_state = None
        self.roll_cooldown = 0.0
        self.is_sprinting = False
        self.blocking = False
        self.lmb_pressed = False

        self.rmb_pressed = False
        self.rmb_press_time = 0.0
        self.charge_progress = 0.0

        cfg = STATS_CONFIG["base_stats"]
        self.strength = cfg["strength"]
        self.agility = cfg["agility"]
        self.speed_stat = cfg["speed"]
        self.mana_stat = cfg["mana"]
        self.knowledge = cfg["knowledge"]
        self.vitality = cfg["vitality"]
        self.stat_bonuses = {k: 0 for k in cfg}

        self.armor = 0.0
        self.dash_distance = 180.0

        # ВАЖНО: пустые навыки на старте
        self.pending_stat_choices = 0
        self.pending_skill_choices = 1        # подарок-туториал (лампочка видна сразу)
        self.learned_skills = {}
        self.equipped_skills = {'skill1': None, 'skill2': None, 'skill3': None}

        self.recalculate_stats()
        self.hp = self.max_hp
        self.focus = self.focus_max
        self.stamina = self.max_stamina

        self.quick_potion = {'type': 'health', 'amount': 30}

    def _stat_total(self, key):
        base = getattr(self, key if key != 'speed' else 'speed_stat')
        return base + self.stat_bonuses.get(key, 0)

    def recalculate_stats(self):
        cfg = STATS_CONFIG
        vit = self.vitality + self.stat_bonuses.get("vitality", 0)
        agi = self.agility + self.stat_bonuses.get("agility", 0)
        str_ = self.strength + self.stat_bonuses.get("strength", 0)
        spd = self.speed_stat + self.stat_bonuses.get("speed", 0)
        mana_s = self.mana_stat + self.stat_bonuses.get("mana", 0)
        know = self.knowledge + self.stat_bonuses.get("knowledge", 0)

        self.max_hp = cfg["hp_base"] + vit * cfg["hp_per_vitality"]
        self.armor = vit * cfg["armor_per_vitality"]
        self.max_stamina = cfg["stamina_base"] + agi * cfg["stamina_per_agility"]
        self.dash_distance = cfg["dash_base"] + agi * cfg["dash_per_agility"]
        self.base_damage = cfg["damage_base"] + str_ * cfg["damage_per_strength"]
        self.focus_max = cfg["mana_base"] + mana_s * cfg["mana_per_mana_stat"]
        self.focus_regen = cfg["mana_regen_base"] * (1 + know * cfg["mana_regen_per_knowledge"])

        divisor = 1 + spd * cfg["cooldown_divisor_speed"] + know * cfg["cooldown_divisor_knowledge"]
        self.max_skill_cooldowns = {k: SKILLS[k]["cooldown"] / divisor for k in SKILLS}

        if self.hp > self.max_hp:
            self.hp = self.max_hp
        if self.focus > self.focus_max:
            self.focus = self.focus_max
        if self.stamina > self.max_stamina:
            self.stamina = self.max_stamina

    def collision_rect(self):
        return pygame.Rect(int(self.x) - 12, int(self.y) - 8, 24, 16)

    def collides(self, entities):
        my_rect = self.collision_rect()
        for e in entities:
            if not e.alive or e is self:
                continue
            if my_rect.colliderect(e.collision_rect()):
                return True
        return False

    def take_damage(self, amount, from_x=None, from_y=None):
        reduced = max(1, amount - self.armor * 0.5)
        self.hp -= reduced
        self.hurt_timer = 0.16
        if self.hp <= 0:
            self.alive = False

    def add_xp(self, amount):
        self.xp += amount
        leveled = False
        while self.xp >= self.xp_next:
            self.xp -= self.xp_next
            self.level += 1
            self.xp_next = int(self.xp_next * 1.35)
            self.pending_stat_choices += 1
            if self.level % STATS_CONFIG["levels_per_skill_choice"] == 0:
                self.pending_skill_choices += 1
            leveled = True
        if leveled:
            self.recalculate_stats()
        return leveled

    def update_stamina(self, settings, dt, suppress_regen=False):
        self.max_stamina = settings.stamina_max
        if self.stamina > self.max_stamina:
            self.stamina = self.max_stamina
        if suppress_regen:
            return
        if self.stamina_exhausted:
            regen = settings.stamina_regen * settings.stamina_exhausted_regen_mult
            self.stamina = min(self.max_stamina, self.stamina + regen * dt)
            if self.stamina >= settings.stamina_exhaustion_threshold:
                self.stamina_exhausted = False
        else:
            self.stamina = min(self.max_stamina,
                               self.stamina + settings.stamina_regen * dt)

    def spend_stamina(self, settings, amount):
        self.stamina = max(0.0, self.stamina - amount)
        if self.stamina <= 0.0:
            self.stamina_exhausted = True

    def try_roll(self, settings, direction):
        if self.roll_state is not None or self.roll_cooldown > 0:
            return False
        if self.stamina < settings.roll_cost:
            return False
        self.spend_stamina(settings, settings.roll_cost)
        self.roll_state = {
            'dir': direction,
            'remaining': self.dash_distance,
            'speed': settings.roll_speed,
            'time': settings.roll_duration,
        }
        spd = self._stat_total('speed')
        self.roll_cooldown = STATS_CONFIG["roll_cooldown_base"] / (
            1 + spd * STATS_CONFIG["roll_cooldown_speed_divisor"])
        self.blocking = False
        self._reset_charge()
        return True

    def _reset_charge(self):
        self.rmb_pressed = False
        self.rmb_press_time = 0.0
        self.charge_progress = 0.0

    def start_sprint(self):
        if self.stamina <= 0.0:
            return False
        self.is_sprinting = True
        return True

    def stop_sprint(self):
        self.is_sprinting = False

    def toggle_mode(self):
        if self.mode == "travel":
            self.mode = "combat"
        else:
            self.mode = "travel"
            self.stop_sprint()
            self.blocking = False
            self._reset_charge()

    def _do_attack(self, enemies, obstacles, damage_mult, radius, arc,
                   effect_color=(255, 205, 150), effect_dur=0.16, effect_thick=5):
        hits = []
        dmg = int(self.base_damage * damage_mult)

        def in_arc(tx, ty):
            ex = tx - self.x
            ey = ty - self.y
            dist = math.hypot(ex, ey)
            if dist > radius:
                return False
            angle = math.atan2(ey, ex)
            diff = (angle - self.aim_angle + math.pi) % (2 * math.pi) - math.pi
            return abs(diff) < arc / 2

        for e in enemies:
            if not e.alive:
                continue
            if in_arc(e.x, e.y):
                e.take_damage(dmg, self.x, self.y)
                hits.append((e, not e.alive, False, dmg))
        for ob in obstacles:
            if not ob.alive:
                continue
            if in_arc(ob.x, ob.y):
                ob.take_damage(dmg)
                hits.append((ob, not ob.alive, True, dmg))
        eff = SkillEffect(self.x, self.y, self.aim_angle, radius, arc,
                          effect_color, duration=effect_dur, thick=effect_thick)
        return eff, hits

    def attack_light(self, enemies, obstacles):
        if self.attack_cooldown > 0:
            return None, []
        spd = self._stat_total('speed')
        self.attack_cooldown = LIGHT_ATTACK_COOLDOWN / (
            1 + spd * STATS_CONFIG["attack_speed_per_speed"])
        self.attack_anim = 0.18
        return self._do_attack(enemies, obstacles,
                               LIGHT_ATTACK_DAMAGE_MULT,
                               LIGHT_ATTACK_RADIUS,
                               LIGHT_ATTACK_ARC,
                               effect_color=(255, 205, 150),
                               effect_dur=0.14, effect_thick=5)

    def attack_charged(self, enemies, obstacles, charge_ratio=1.0):
        if self.attack_cooldown > 0:
            return None, []
        spd = self._stat_total('speed')
        self.attack_cooldown = HEAVY_ATTACK_COOLDOWN / (
            1 + spd * STATS_CONFIG["attack_speed_per_speed"])
        self.attack_anim = 0.32
        dmg_mult = (LIGHT_ATTACK_DAMAGE_MULT +
                    (HEAVY_ATTACK_DAMAGE_MULT - LIGHT_ATTACK_DAMAGE_MULT) * charge_ratio)
        radius = LIGHT_ATTACK_RADIUS + \
            (HEAVY_ATTACK_RADIUS - LIGHT_ATTACK_RADIUS) * charge_ratio
        arc = LIGHT_ATTACK_ARC + \
            (HEAVY_ATTACK_ARC - LIGHT_ATTACK_ARC) * charge_ratio
        return self._do_attack(enemies, obstacles, dmg_mult, radius, arc,
                               effect_color=(255, 160, 90),
                               effect_dur=0.24, effect_thick=7)

    def use_quick_potion(self):
        if not self.quick_potion or self.potion_count <= 0:
            return False
        amount = self.quick_potion.get('amount', 30) if isinstance(self.quick_potion, dict) else 30
        if isinstance(self.quick_potion, dict) and self.quick_potion.get('type') == 'mana':
            self.focus = min(self.focus_max, self.focus + amount)
        else:
            self.hp = min(self.max_hp, self.hp + amount)
        self.potion_count -= 1
        return True

    def use_skill(self, skill_key, enemies, obstacles):
        if self.skill_cooldowns.get(skill_key, 0) > 0:
            return None, [], 'cooldown'
        skill = SKILLS.get(skill_key)
        if not skill:
            return None, [], None
        if self.focus < skill['focus_cost']:
            return None, [], 'focus'

        self.focus -= skill['focus_cost']
        cd = self.max_skill_cooldowns.get(skill_key, skill['cooldown'])
        self.skill_cooldowns[skill_key] = cd
        dmg = int(self.base_damage * skill['damage_mult'])
        hits = []
        skill_type = skill.get('type', 'arc')

        if skill_type == 'arc':
            arc = skill['arc']
            radius = skill['radius']
            for e in enemies:
                if not e.alive:
                    continue
                ex, ey = e.x - self.x, e.y - self.y
                dist = math.hypot(ex, ey)
                if dist > radius:
                    continue
                ang = math.atan2(ey, ex)
                diff = (ang - self.aim_angle + math.pi) % (2 * math.pi) - math.pi
                if abs(diff) < arc / 2:
                    e.take_damage(dmg, self.x, self.y)
                    hits.append((e, not e.alive, False, dmg))
            for ob in obstacles:
                if not ob.alive:
                    continue
                ex, ey = ob.x - self.x, ob.y - self.y
                dist = math.hypot(ex, ey)
                if dist > radius:
                    continue
                ang = math.atan2(ey, ex)
                diff = (ang - self.aim_angle + math.pi) % (2 * math.pi) - math.pi
                if abs(diff) < arc / 2:
                    ob.take_damage(dmg)
                    hits.append((ob, not ob.alive, True, dmg))
            eff = SkillEffect(self.x, self.y, self.aim_angle, radius, arc,
                              skill['color'], duration=0.42, thick=6)
            return eff, hits, 'ok'

        elif skill_type == 'circle':
            radius = skill['radius']
            for e in enemies:
                if not e.alive:
                    continue
                if math.hypot(e.x - self.x, e.y - self.y) <= radius:
                    e.take_damage(dmg, self.x, self.y)
                    hits.append((e, not e.alive, False, dmg))
            for ob in obstacles:
                if not ob.alive:
                    continue
                if math.hypot(ob.x - self.x, ob.y - self.y) <= radius:
                    ob.take_damage(dmg)
                    hits.append((ob, not ob.alive, True, dmg))
            eff = SkillEffect(self.x, self.y, 0, radius, math.tau,
                              skill['color'], duration=0.48, thick=5)
            return eff, hits, 'ok'

        elif skill_type == 'dash':
            dx = math.cos(self.aim_angle)
            dy = math.sin(self.aim_angle)
            self.dash_state = {
                'dirx': dx, 'diry': dy,
                'remaining': skill['dash_distance'],
                'speed': 850.0,
                'hit': set(),
                'damage': dmg,
            }
            eff = SkillEffect(self.x, self.y, self.aim_angle, 45,
                              math.radians(50), skill['color'],
                              duration=0.25, thick=5)
            return eff, hits, 'ok'

        return None, [], None

    def update(self, dt):
        if self.hurt_timer > 0:
            self.hurt_timer -= dt
        if self.attack_anim > 0:
            self.attack_anim -= dt
        if self.roll_cooldown > 0:
            self.roll_cooldown -= dt
        if self.is_moving:
            self.walk_phase += dt * 10.0
        else:
            self.walk_phase = 0.0

    def draw(self, screen, camera):
        walking = self.is_moving
        attacking = self.attack_anim > 0
        state = 'attack' if attacking else ('walk' if walking else 'idle')
        if walking:
            frame = 1 if int(self.walk_phase / 1.5) % 2 == 0 else 2
        else:
            frame = 0
        if self.hurt_timer > 0:
            sprite = get_tinted_sprite('player', self.facing, frame,
                                       state, (220, 120, 120))
        else:
            sprite = get_sprite('player', self.facing, frame, state)
        sx = int(self.x - camera.x - sprite.get_width() // 2)
        sy = int(self.y - camera.y - (sprite.get_height() - 8))
        screen.blit(sprite, (sx, sy))

        px = self.x - camera.x
        py = self.y - camera.y - 28
        if attacking:
            t = 1.0 - max(0.0, self.attack_anim) / max(0.001, self.attack_anim_duration)
            swing = -0.95 + 1.9 * t
            fist_angle = self.aim_angle + swing
            fist_len = 24
            fist_w = 7
        else:
            fist_angle = self.aim_angle + 0.45
            fist_len = 16
            fist_w = 5
        cos_a = math.cos(fist_angle)
        sin_a = math.sin(fist_angle)
        fx = px + cos_a * (14 + fist_len)
        fy = py + sin_a * (14 + fist_len)
        pygame.draw.circle(screen, (240, 200, 160), (int(fx), int(fy)), fist_w)
        pygame.draw.circle(screen, (180, 130, 95), (int(fx), int(fy)), fist_w, 1)

        if self.blocking:
            bx = px + math.cos(self.aim_angle) * 28
            by = py + math.sin(self.aim_angle) * 28
            shield = pygame.Surface((56, 56), pygame.SRCALPHA)
            pygame.draw.circle(shield, (120, 180, 240, 150), (28, 28), 22)
            pygame.draw.circle(shield, (200, 230, 255, 220), (28, 28), 22, 3)
            pygame.draw.circle(shield, (255, 255, 255, 180), (28, 28), 14, 2)
            screen.blit(shield, (int(bx) - 28, int(by) - 28))


class GameState(BaseState):
    def __init__(self, game, slot_index=None, save_data=None):
        super().__init__(game)
        self._mouse_visible = False
        pygame.mouse.set_visible(False)

        self.slot_index = slot_index
        self.save_data = dict(save_data) if save_data else None

        w, h = game.screen.get_size()
        self.camera = Camera(w, h)
        self.ui_visible = True
        self.walk_sound_timer = 0.0
        self.shake_timer = 0.0
        self.shake_intensity = 0.0
        self.gold = 0
        self.skill_callout = None
        self.playtime = 0.0

        self.toast = None
        self.toast_timer = 0.0
        self.paused = False

        self._build_pause_buttons()

        self.world = {'width': 2400, 'height': 1600, 'wall': 120}
        self._generate_world()

        self.inventory_open = False
        self.stat_choice_menu = None
        self.skill_choice_menu = None
        self.energy_concentrates = []

        if self.save_data:
            self._apply_save(self.save_data)

        self._unbind_r_key()
        audio.init_audio()
        audio.play_music(self.game.settings.music_volume)

    def _unbind_r_key(self):
        kb = self.game.settings.keybinds
        for action, key in list(kb.items()):
            if key == 'r':
                kb[action] = ''

    def _build_pause_buttons(self):
        w, h = self.game.screen.get_size()
        cx = w // 2
        bw, bh = 320, 54
        self.pause_buttons = [
            Button((cx - bw // 2, h // 2 - 110, bw, bh), "Продолжить", self._resume),
            Button((cx - bw // 2, h // 2 - 42, bw, bh), "Сохранить", self._pause_save),
            Button((cx - bw // 2, h // 2 + 26, bw, bh), "Выйти к слотам", self._pause_exit),
        ]

    def _apply_save(self, data):
        app = data.get("appearance")
        if app:
            set_player_appearance(app)
        p = self.player
        p.display_name = data.get("name", "Герой")
        self.gold = int(data.get("gold", 0))
        p.level = int(data.get("level", 1))
        p.xp = int(data.get("xp", 0))
        p.xp_next = int(data.get("xp_next", 100))
        self.playtime = float(data.get("playtime", 0.0))

        st = data.get("stats")
        if st and isinstance(st, dict):
            p.strength = int(st.get("strength", p.strength))
            p.agility = int(st.get("agility", p.agility))
            p.speed_stat = int(st.get("speed_stat", p.speed_stat))
            p.mana_stat = int(st.get("mana_stat", p.mana_stat))
            p.knowledge = int(st.get("knowledge", p.knowledge))
            p.vitality = int(st.get("vitality", p.vitality))
            p.stat_bonuses = dict(st.get("bonuses", p.stat_bonuses))
            p.pending_stat_choices = int(st.get("pending_stat_choices", 0))
            p.pending_skill_choices = int(st.get("pending_skill_choices", 0))
            ls = st.get("learned_skills", {})
            if isinstance(ls, dict):
                p.learned_skills = {k: int(v) for k, v in ls.items() if k in SKILLS}
            es = st.get("equipped_skills", {})
            if isinstance(es, dict):
                p.equipped_skills = {slot: (es.get(slot) if es.get(slot) in SKILLS else None)
                                     for slot in ('skill1', 'skill2', 'skill3')}

        # Санити: снять с экипировки навыки, которых нет в learned
        for slot in ('skill1', 'skill2', 'skill3'):
            sk = p.equipped_skills.get(slot)
            if sk and sk not in p.learned_skills:
                p.equipped_skills[slot] = None

        p.recalculate_stats()
        p.hp = min(float(data.get("hp", p.max_hp)), p.max_hp)
        p.focus = min(float(data.get("focus", p.focus_max)), p.focus_max)
        p.stamina = min(float(data.get("stamina", p.max_stamina)), p.max_stamina)
        p.potion_count = int(data.get("potion_count", p.potion_count))
        qp = data.get("quick_potion", None)
        if isinstance(qp, dict):
            p.quick_potion = qp
        else:
            p.quick_potion = {'type': 'health', 'amount': 30}

    def _collect_save(self):
        p = self.player
        base = dict(self.save_data) if self.save_data else saves.default_save(
            p.display_name, get_player_appearance())
        base.update({
            "name": p.display_name,
            "appearance": {k: list(v) for k, v in get_player_appearance().items()},
            "gold": self.gold,
            "level": p.level,
            "xp": p.xp,
            "xp_next": p.xp_next,
            "hp": max(0.0, p.hp),
            "max_hp": p.max_hp,
            "focus": max(0.0, p.focus),
            "focus_max": p.focus_max,
            "stamina": max(0.0, p.stamina),
            "max_stamina": p.max_stamina,
            "playtime": self.playtime,
            "quick_potion": p.quick_potion,
            "potion_count": p.potion_count,
            "stats": {
                "strength": p.strength,
                "agility": p.agility,
                "speed_stat": p.speed_stat,
                "mana_stat": p.mana_stat,
                "knowledge": p.knowledge,
                "vitality": p.vitality,
                "bonuses": dict(p.stat_bonuses),
                "pending_stat_choices": p.pending_stat_choices,
                "pending_skill_choices": p.pending_skill_choices,
                "learned_skills": dict(p.learned_skills),
                "equipped_skills": dict(p.equipped_skills),
            },
        })
        return base

    def _save_game(self, toast=True):
        if self.slot_index is None:
            return
        data = self._collect_save()
        data["dead"] = bool(data.get("dead", False))
        saves.save_slot(self.slot_index, data)
        self.save_data = data
        if toast:
            self.toast = "Сохранено"
            self.toast_timer = 1.5

    def _resume(self):
        self.paused = False
        pygame.mouse.set_visible(False)
        self._mouse_visible = False

    def _pause_save(self):
        self._save_game(toast=True)

    def _pause_exit(self):
        self._save_game(toast=False)
        audio.stop_music()
        pygame.mouse.set_visible(True)
        from states import SaveSelectState
        self.next_state = SaveSelectState(self.game)

    def _on_player_death(self):
        data = self._collect_save()
        data["dead"] = True
        data["hp"] = 0.0
        if self.slot_index is not None:
            saves.save_slot(self.slot_index, data)
        audio.stop_music()
        pygame.mouse.set_visible(True)
        from states import SaveSelectState
        self.next_state = SaveSelectState(self.game)

    def _generate_world(self):
        rng = random.Random(12345)
        wall = self.world['wall']
        w = self.world['width']
        h = self.world['height']
        spawn = (w // 2, h // 2)
        self.player = Player(*spawn)
        avoid = [pygame.Rect(spawn[0] - 100, spawn[1] - 100, 200, 200)]
        self.obstacles = []
        self.enemies = []

        def try_place(sw, sh):
            for _ in range(60):
                x = rng.randint(wall + 40, w - wall - 40)
                y = rng.randint(wall + 40, h - wall - 40)
                r = pygame.Rect(x - sw // 2, y - sh // 2, sw, sh)
                if not any(r.colliderect(a) for a in avoid):
                    return x, y
            return None

        for _ in range(22):
            pos = try_place(50, 50)
            if pos:
                self.obstacles.append(Obstacle(pos[0], pos[1], 'barrel'))
                avoid.append(pygame.Rect(pos[0] - 30, pos[1] - 30, 60, 60))
        for _ in range(5):
            pos = try_place(100, 80)
            if pos:
                self.obstacles.append(Obstacle(pos[0], pos[1], 'cart'))
                avoid.append(pygame.Rect(pos[0] - 55, pos[1] - 45, 110, 90))
        for _ in range(10):
            pos = try_place(50, 50)
            if pos:
                e = Enemy(pos[0], pos[1])
                e.enemy_level = rng.randint(1, 3)
                e.max_hp = 100 + (e.enemy_level - 1) * 30
                e.hp = e.max_hp
                self.enemies.append(e)
                avoid.append(pygame.Rect(pos[0] - 30, pos[1] - 30, 60, 60))

        self.effects = []
        self.particles = []
        self.floating_texts = []
        self.coins = []
        self.energy_concentrates = []

    def _add_shake(self, intensity, duration=0.12):
        if intensity >= self.shake_intensity or self.shake_timer <= 0:
            self.shake_intensity = intensity
            self.shake_timer = duration

    def _spawn_dust(self, x, y):
        self.particles.append(Particle(
            x + random.uniform(-6, 6), y + random.uniform(-2, 2), 2,
            random.uniform(-18, 18), random.uniform(-12, 8),
            random.uniform(10, 26), (120, 112, 125, 150),
            random.uniform(2.5, 4.5), random.uniform(0.25, 0.45),
            gravity=40, drag=2.0, bounce=0))

    def _spawn_hit_sparks(self, x, y, count=6, color=(255, 240, 180)):
        for _ in range(count):
            ang = random.uniform(0, math.tau)
            spd = random.uniform(60, 190)
            self.particles.append(Particle(
                x, y, random.uniform(14, 30),
                math.cos(ang) * spd, math.sin(ang) * spd,
                random.uniform(40, 130), color,
                random.uniform(2, 4), random.uniform(0.18, 0.35),
                gravity=260, drag=1.5, bounce=0.2))

    def _spawn_bones(self, x, y, count=12):
        bone_colors = [(228, 222, 200), (195, 188, 165), (160, 152, 132)]
        for _ in range(count):
            ang = random.uniform(0, math.tau)
            spd = random.uniform(40, 170)
            self.particles.append(Particle(
                x + random.uniform(-8, 8), y + random.uniform(-6, 6),
                random.uniform(10, 28),
                math.cos(ang) * spd, math.sin(ang) * spd,
                random.uniform(70, 190), random.choice(bone_colors),
                random.uniform(2.5, 5), random.uniform(0.45, 0.8),
                gravity=320, drag=1.2, bounce=0.45))
        for _ in range(5):
            ang = random.uniform(0, math.tau)
            spd = random.uniform(15, 55)
            self.particles.append(Particle(
                x, y, random.uniform(15, 35),
                math.cos(ang) * spd, math.sin(ang) * spd,
                random.uniform(35, 80), (105, 70, 155, 190),
                random.uniform(4, 7), random.uniform(0.5, 0.85),
                gravity=-30, drag=1.5, bounce=0))

    def _spawn_wood(self, x, y, count=14, cart=False):
        colors = [(135, 90, 45), (105, 68, 32), (165, 115, 62), (90, 90, 95)]
        for _ in range(count):
            ang = random.uniform(0, math.tau)
            spd = random.uniform(45, 200)
            self.particles.append(Particle(
                x + random.uniform(-10, 10), y + random.uniform(-8, 8),
                random.uniform(6, 26),
                math.cos(ang) * spd, math.sin(ang) * spd,
                random.uniform(60, 180), random.choice(colors),
                random.uniform(3, 6) if cart else random.uniform(2.5, 5),
                random.uniform(0.35, 0.7), gravity=300, drag=1.2, bounce=0.35))

    def _spawn_coins(self, x, y):
        count = random.randint(1, 3)
        for i in range(count):
            ang = (i / max(1, count)) * math.tau + random.uniform(-0.4, 0.4)
            spd = random.uniform(50, 120)
            vx = math.cos(ang) * spd
            vy = math.sin(ang) * spd
            self.coins.append(Coin(x, y, vx, vy, value=1))

    def _kill_enemy(self, e):
        self._spawn_bones(e.x, e.y, 14)
        self._spawn_coins(e.x, e.y)
        if random.random() < STATS_CONFIG["energy_concentrate_chance"]:
            self.energy_concentrates.append(
                EnergyConcentrate(e.x, e.y, STATS_CONFIG["energy_concentrate_mana"]))
        audio.play('enemy_die', self.game.settings.sound_volume)
        self._add_shake(4.5, 0.14)
        leveled = self.player.add_xp(30 + (e.enemy_level - 1) * 10)
        if leveled:
            self._on_level_up()

    def _on_level_up(self):
        p = self.player
        audio.play('level_up', self.game.settings.sound_volume)
        self.floating_texts.append(
            FloatingText(p.x, p.y - 80, f"Уровень {p.level}!",
                         (255, 240, 120), life=1.5, font_size=28))
        for _ in range(24):
            ang = random.uniform(0, math.tau)
            spd = random.uniform(80, 220)
            self.particles.append(Particle(
                p.x, p.y - 20, random.uniform(20, 60),
                math.cos(ang) * spd, math.sin(ang) * spd,
                random.uniform(80, 180), (255, 220, 100, 220),
                random.uniform(3, 6), random.uniform(0.5, 0.9),
                gravity=200, drag=1.2, bounce=0.3))
        self.effects.append(HitFlash(p.x, p.y - 20, (255, 240, 150), 10, 90, 0.5))

        # Подсказки
        if p.pending_stat_choices > 0:
            self.floating_texts.append(FloatingText(
                p.x, p.y - 115, "L — выбор стата",
                (130, 255, 130), life=2.5, font_size=20))
        if p.pending_skill_choices > 0:
            self.floating_texts.append(FloatingText(
                p.x, p.y - 145, "K — выбор навыка",
                (255, 240, 100), life=2.5, font_size=20))

    def _apply_hits(self, hits):
        settings = self.game.settings
        for target, killed, is_obstacle, dmg in hits:
            if is_obstacle:
                self._spawn_wood(target.x, target.y, 6,
                                 cart=(target.kind == 'cart'))
                self._spawn_hit_sparks(target.x, target.y - 10, 4,
                                       (220, 180, 120))
                self.effects.append(
                    HitFlash(target.x, target.y, (230, 190, 120), 6, 32, 0.16))
                audio.play('break' if killed else 'hit', settings.sound_volume)
                if killed:
                    self._spawn_wood(target.x, target.y, 18,
                                     cart=(target.kind == 'cart'))
                    self._add_shake(3.5, 0.12)
            else:
                self._spawn_hit_sparks(target.x, target.y - 18, 7,
                                       (255, 240, 180))
                self.effects.append(
                    HitFlash(target.x, target.y - 12, (255, 245, 210),
                             9, 48, 0.19))
                self.floating_texts.append(
                    FloatingText(target.x, target.y - 20, f"-{dmg}",
                                 (255, 235, 180)))
                if killed:
                    self._kill_enemy(target)
                else:
                    audio.play('hit', settings.sound_volume)

    def _try_use_skill(self, slot_action):
        """Использование навыка. Работает в любом режиме (автопереключение в бой)."""
        p = self.player
        skill_key = p.equipped_skills.get(slot_action)
        if not skill_key:
            self.toast = "Слот пуст — открой T и назначь навык"
            self.toast_timer = 2.0
            return
        skill = SKILLS.get(skill_key)
        if not skill:
            return

        # Автопереключение в бой
        if p.mode != "combat":
            p.mode = "combat"

        eff, hits, status = p.use_skill(skill_key, self.enemies, self.obstacles)
        if status == 'cooldown':
            cd = p.skill_cooldowns.get(skill_key, 0)
            self.toast = f"Кулдаун: {cd:.1f}с"
            self.toast_timer = 1.0
            audio.play('focus_error', self.game.settings.sound_volume * 0.5)
            return
        if status == 'focus':
            self.floating_texts.append(
                FloatingText(p.x, p.y - 60, "Мало маны!",
                             (255, 110, 110), life=1.0, font_size=18))
            audio.play('focus_error', self.game.settings.sound_volume * 0.5)
            return
        if status == 'ok':
            if eff:
                self.effects.append(eff)
            audio.play(SKILL_SOUND_MAP.get(skill_key, 'skill1'),
                       self.game.settings.sound_volume)
            self.skill_callout = {
                'text': skill['name'],
                'color': skill['color'],
                'time': 0.9,
                'max_time': 0.9,
            }
            self._apply_hits(hits)
            self._add_shake(4.0, 0.12)

    def _matches_key(self, event, action):
        if event.type not in (pygame.KEYDOWN, pygame.KEYUP):
            return False
        kb_name = self.game.settings.keybinds.get(action)
        if not kb_name:
            return False
        return pygame.key.name(event.key) == kb_name

    def _compute_roll_direction(self, settings):
        dx = int(settings.is_held('right')) - int(settings.is_held('left'))
        dy = int(settings.is_held('down')) - int(settings.is_held('up'))
        if dx == 0 and dy == 0:
            return (-math.cos(self.player.aim_angle),
                    -math.sin(self.player.aim_angle))
        mag = math.hypot(dx, dy)
        return (dx / mag, dy / mag)

    # ------------------------------------------------------------------
    # Хелперы для иконок
    # ------------------------------------------------------------------
    def _book_rect(self):
        w, h = self.game.screen.get_size()
        size = 96
        return pygame.Rect(w - size - 20, h - size - 20, size, size)

    def _bulb_rect(self):
        w, h = self.game.screen.get_size()
        size = 96
        return pygame.Rect(w - size - 20, h - size - 20 - size - 14, size, size)

    def _potion_slot_rect(self):
        w, h = self.game.screen.get_size()
        return pygame.Rect(w // 2 + 240, h // 2 + 140, 140, 92)

    # ------------------------------------------------------------------
    # Меню выбора стата (книжка)
    # ------------------------------------------------------------------
    def _stat_menu_rects(self):
        if not self.stat_choice_menu:
            return []
        w, h = self.game.screen.get_size()
        btn_w, btn_h = 320, 78
        gap = 16
        n = len(self.stat_choice_menu['options'])
        total_h = n * btn_h + (n - 1) * gap
        start_x = w // 2 - btn_w // 2
        start_y = h // 2 - total_h // 2
        return [pygame.Rect(start_x, start_y + i * (btn_h + gap), btn_w, btn_h)
                for i in range(n)]

    def _open_stat_choice_menu(self):
        if self.player.pending_stat_choices <= 0:
            return
        stats = list(STATS_CONFIG["base_stats"].keys())
        options = random.sample(stats, min(4, len(stats)))
        self.stat_choice_menu = {'options': options}

    def _apply_stat_choice(self, stat_key):
        p = self.player
        p.stat_bonuses[stat_key] = p.stat_bonuses.get(stat_key, 0) + 1
        p.recalculate_stats()
        p.pending_stat_choices -= 1
        self.stat_choice_menu = None
        self.floating_texts.append(FloatingText(
            p.x, p.y - 80,
            f"+1 {STAT_NAMES_RU.get(stat_key, stat_key)}",
            (150, 255, 150), life=1.2, font_size=22))

    # ------------------------------------------------------------------
    # Меню выбора навыка (лампочка)
    # ------------------------------------------------------------------
    def _skill_menu_rects(self):
        if not self.skill_choice_menu:
            return []
        w, h = self.game.screen.get_size()
        btn_w, btn_h = 400, 92
        gap = 16
        n = len(self.skill_choice_menu['options'])
        total_h = n * btn_h + (n - 1) * gap
        start_x = w // 2 - btn_w // 2
        start_y = h // 2 - total_h // 2
        return [pygame.Rect(start_x, start_y + i * (btn_h + gap), btn_w, btn_h)
                for i in range(n)]

    def _open_skill_choice_menu(self):
        p = self.player
        if p.pending_skill_choices <= 0:
            self.toast = "Нет выборов навыка — повышай уровень!"
            self.toast_timer = 1.8
            return
        all_skills = list(SKILLS.keys())
        learned = list(p.learned_skills.keys())
        unlearned = [k for k in all_skills if k not in learned]

        options = []
        if learned:
            if unlearned:
                options.append({'type': 'new', 'key': random.choice(unlearned)})
            options.append({'type': 'upgrade', 'key': random.choice(learned)})
        else:
            if len(unlearned) >= 2:
                for s in random.sample(unlearned, 2):
                    options.append({'type': 'new', 'key': s})
            elif unlearned:
                options.append({'type': 'new', 'key': unlearned[0]})

        if not options:
            return
        self.skill_choice_menu = {'options': options}

    def _apply_skill_choice(self, option):
        p = self.player
        key = option['key']
        if option['type'] == 'new':
            p.learned_skills[key] = 1
            # Автоэкипировка в первый пустой слот
            for slot in ('skill1', 'skill2', 'skill3'):
                if p.equipped_skills.get(slot) is None:
                    p.equipped_skills[slot] = key
                    break
        else:
            p.learned_skills[key] = p.learned_skills.get(key, 1) + 1
        p.pending_skill_choices -= 1
        self.skill_choice_menu = None
        skill = SKILLS.get(key, {})
        self.toast = f"Навык: {skill.get('name', key)}"
        self.toast_timer = 1.8

    # ------------------------------------------------------------------
    # Инвентарь
    # ------------------------------------------------------------------
    def _inventory_skill_slot_rects(self):
        w, h = self.game.screen.get_size()
        slots = {}
        base_x = w // 2 - 200
        base_y = h // 2 + 140
        for i, action in enumerate(('skill1', 'skill2', 'skill3')):
            slots[action] = pygame.Rect(base_x + i * 140, base_y, 120, 92)
        return slots

    def _cycle_skill_slot(self, slot_action):
        p = self.player
        learned = list(p.learned_skills.keys())
        if not learned:
            return
        current = p.equipped_skills.get(slot_action)
        if current in learned:
            idx = learned.index(current)
            p.equipped_skills[slot_action] = learned[(idx + 1) % len(learned)]
        else:
            p.equipped_skills[slot_action] = learned[0]

    def _cycle_potion_type(self):
        p = self.player
        types = [
            {'type': 'health', 'amount': 30},
            {'type': 'mana', 'amount': 20},
            {'type': 'health', 'amount': 60},
        ]
        cur = p.quick_potion
        if not isinstance(cur, dict):
            p.quick_potion = types[0]
            return
        try:
            idx = types.index(cur)
            p.quick_potion = types[(idx + 1) % len(types)]
        except ValueError:
            p.quick_potion = types[0]

    # ------------------------------------------------------------------
    # Обработка событий
    # ------------------------------------------------------------------
    def handle_event(self, event):
        settings = self.game.settings
        p = self.player

        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            if self.stat_choice_menu:
                self.stat_choice_menu = None
                return
            if self.skill_choice_menu:
                self.skill_choice_menu = None
                return
            if self.inventory_open:
                self.inventory_open = False
                return
            if self.paused:
                self._resume()
            else:
                self.paused = True
                pygame.mouse.set_visible(True)
                self._mouse_visible = True
            return

        if self.paused:
            for b in self.pause_buttons:
                b.handle_event(event)
            return

        # --- Меню стата: клики ---
        if self.stat_choice_menu is not None:
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                rects = self._stat_menu_rects()
                for i, rect in enumerate(rects):
                    if rect.collidepoint(event.pos):
                        self._apply_stat_choice(
                            self.stat_choice_menu['options'][i])
                        return
                self.stat_choice_menu = None
                return
            return

        # --- Меню навыка: клики ---
        if self.skill_choice_menu is not None:
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                rects = self._skill_menu_rects()
                for i, rect in enumerate(rects):
                    if rect.collidepoint(event.pos):
                        self._apply_skill_choice(
                            self.skill_choice_menu['options'][i])
                        return
                self.skill_choice_menu = None
                return
            return

        # --- Клик по иконкам (книжка/лампочка) ---
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 \
                and not self.inventory_open:
            if p.pending_stat_choices > 0 and self._book_rect().collidepoint(event.pos):
                self._open_stat_choice_menu()
                return
            if p.pending_skill_choices > 0 and self._bulb_rect().collidepoint(event.pos):
                self._open_skill_choice_menu()
                return

        # --- L: книжка статов ---
        if event.type == pygame.KEYDOWN and event.key == pygame.K_l:
            if p.pending_stat_choices > 0:
                self._open_stat_choice_menu()
            else:
                self.toast = "Нет выборов стата — повышай уровень!"
                self.toast_timer = 1.5
            return

        # --- K: лампочка навыков ---
        if event.type == pygame.KEYDOWN and event.key == pygame.K_k:
            self._open_skill_choice_menu()
            return

        # --- T: инвентарь ---
        if event.type == pygame.KEYDOWN and event.key == pygame.K_t:
            self.inventory_open = not self.inventory_open
            return

        # --- Клики в инвентаре ---
        if self.inventory_open and event.type == pygame.MOUSEBUTTONDOWN \
                and event.button == 1:
            slots = self._inventory_skill_slot_rects()
            for action, rect in slots.items():
                if rect.collidepoint(event.pos):
                    self._cycle_skill_slot(action)
                    return
            if self._potion_slot_rect().collidepoint(event.pos):
                self._cycle_potion_type()
                return
            return

        # Кувырок
        if event.type == pygame.KEYDOWN and self._matches_key(event, 'roll'):
            if not self.inventory_open:
                direction = self._compute_roll_direction(settings)
                p.try_roll(settings, direction)
            return

        # Спринт
        if event.type == pygame.KEYDOWN and self._matches_key(event, 'sprint'):
            if not p.dash_state and not p.roll_state and not self.inventory_open:
                p.start_sprint()
            return
        if event.type == pygame.KEYUP and self._matches_key(event, 'sprint'):
            p.stop_sprint()
            return

        # Переключение режима
        if event.type == pygame.KEYDOWN and self._matches_key(event, 'toggle_mode'):
            p.toggle_mode()
            self.toast = "Режим: " + ("Бой" if p.mode == "combat" else "Путешествие")
            self.toast_timer = 1.0
            return

        # Q — смена оружия
        if event.type == pygame.KEYDOWN and self._matches_key(event, 'quick_weapon'):
            if p.mode != "combat":
                self.toast = "Смена оружия только в бою"
                self.toast_timer = 1.0
            else:
                self.toast = "Только кулаки"
                self.toast_timer = 1.0
            return

        # E — быстрое зелье
        if event.type == pygame.KEYDOWN and self._matches_key(event, 'quick_potion'):
            if not p.quick_potion or p.potion_count <= 0:
                self.toast = "Нет быстрого зелья"
                self.toast_timer = 1.2
            else:
                if p.use_quick_potion():
                    self.toast = "Зелье использовано"
                    self.toast_timer = 1.0
            return

        if event.type == pygame.KEYDOWN:
            key_name = pygame.key.name(event.key)
            if settings.keybinds.get('save') == key_name:
                self._save_game(toast=True)
                return
            if settings.keybinds.get('ui_toggle') == key_name:
                self.ui_visible = not self.ui_visible
                return
            for slot_action in ('skill1', 'skill2', 'skill3'):
                if settings.keybinds.get(slot_action) == key_name:
                    self._try_use_skill(slot_action)
                    return

    def _find_target(self):
        p = self.player
        best = None
        best_score = float('inf')
        for e in self.enemies:
            if not e.alive:
                continue
            ex = e.x - p.x
            ey = e.y - p.y
            dist = math.hypot(ex, ey)
            if dist > 300 or dist < 1:
                continue
            ang = math.atan2(ey, ex)
            diff = (ang - p.aim_angle + math.pi) % (2 * math.pi) - math.pi
            if abs(diff) > math.radians(35):
                continue
            score = dist * (1 + abs(diff) * 2)
            if score < best_score:
                best_score = score
                best = e
        return best

    def update(self, dt):
        settings = self.game.settings
        if self.toast_timer > 0:
            self.toast_timer -= dt
            if self.toast_timer <= 0:
                self.toast = None

        menu_open = bool(self.stat_choice_menu or self.skill_choice_menu
                         or self.inventory_open or self.paused)
        if menu_open != self._mouse_visible:
            pygame.mouse.set_visible(menu_open)
            self._mouse_visible = menu_open

        if self.paused:
            return
        self.playtime += dt
        p = self.player

        if self.shake_timer > 0:
            self.shake_timer -= dt
        for k in p.skill_cooldowns:
            if p.skill_cooldowns[k] > 0:
                p.skill_cooldowns[k] -= dt
        if p.focus < p.focus_max:
            p.focus = min(p.focus_max, p.focus + p.focus_regen * dt)
        if self.skill_callout:
            self.skill_callout['time'] -= dt
            if self.skill_callout['time'] <= 0:
                self.skill_callout = None

        dx = int(settings.is_held('right')) - int(settings.is_held('left'))
        dy = int(settings.is_held('down')) - int(settings.is_held('up'))

        sprint_active = p.is_sprinting and (dx != 0 or dy != 0) \
            and not p.dash_state and not p.roll_state and not self.inventory_open
        p.update_stamina(settings, dt, suppress_regen=sprint_active)

        if p.dash_state:
            ds = p.dash_state
            step = min(ds['speed'] * dt, ds['remaining'])
            dx_s = ds['dirx'] * step
            dy_s = ds['diry'] * step
            wall = self.world['wall']
            p.x = max(wall + 20, min(self.world['width'] - wall - 20, p.x + dx_s))
            p.y = max(wall + 20, min(self.world['height'] - wall - 20, p.y + dy_s))
            ds['remaining'] -= step
            for e in self.enemies:
                if not e.alive:
                    continue
                eid = id(e)
                if eid in ds['hit']:
                    continue
                if math.hypot(e.x - p.x, e.y - p.y) < 55:
                    e.take_damage(ds['damage'], p.x - dx_s, p.y - dy_s)
                    ds['hit'].add(eid)
                    self._spawn_hit_sparks(e.x, e.y - 18, 8, (255, 240, 180))
                    self.floating_texts.append(
                        FloatingText(e.x, e.y - 20, f"-{ds['damage']}",
                                     (255, 235, 180)))
                    audio.play('hit', settings.sound_volume)
                    if not e.alive:
                        self._kill_enemy(e)
            for _ in range(2):
                self.particles.append(Particle(
                    p.x + random.uniform(-10, 10), p.y + random.uniform(-6, 6),
                    random.uniform(10, 40),
                    random.uniform(-30, 30), random.uniform(-30, 30),
                    random.uniform(20, 60), (255, 180, 150, 200),
                    random.uniform(3, 6), random.uniform(0.25, 0.4),
                    gravity=80, drag=1.5, bounce=0.1))
            if ds['remaining'] <= 0:
                p.dash_state = None

        if p.roll_state:
            rs = p.roll_state
            step = min(rs['speed'] * dt, rs['remaining'])
            dx_r = rs['dir'][0] * step
            dy_r = rs['dir'][1] * step
            wall = self.world['wall']
            nx = max(wall + 20, min(self.world['width'] - wall - 20, p.x + dx_r))
            p.x = nx
            if p.collides(self.obstacles) or p.collides(self.enemies):
                p.x -= dx_r
            ny = max(wall + 20, min(self.world['height'] - wall - 20, p.y + dy_r))
            p.y = ny
            if p.collides(self.obstacles) or p.collides(self.enemies):
                p.y -= dy_r
            rs['remaining'] -= step
            rs['time'] -= dt
            if rs['remaining'] <= 0 or rs['time'] <= 0:
                p.roll_state = None

        if p.dash_state or p.roll_state:
            dx = dy = 0
        p.is_moving = bool(dx or dy)
        if p.is_moving:
            p.facing = _dir_from_vec(dx, dy, p.facing)
        p.update(dt)

        speed = p.speed
        if sprint_active:
            p.spend_stamina(settings, settings.sprint_cost * dt)
            if p.stamina <= 0.0:
                p.stop_sprint()
            else:
                speed = int(p.speed * SPRINT_MULTIPLIER)

        if dx or dy:
            mag = math.hypot(dx, dy)
            dx /= mag
            dy /= mag
            wall = self.world['wall']
            nx = max(wall + 20, min(self.world['width'] - wall - 20,
                                    p.x + dx * speed * dt))
            p.x = nx
            if p.collides(self.obstacles) or p.collides(self.enemies):
                p.x -= dx * speed * dt
            ny = max(wall + 20, min(self.world['height'] - wall - 20,
                                    p.y + dy * speed * dt))
            p.y = ny
            if p.collides(self.obstacles) or p.collides(self.enemies):
                p.y -= dy * speed * dt

        if p.is_moving:
            self.walk_sound_timer -= dt
            if self.walk_sound_timer <= 0:
                audio.play('step', settings.sound_volume)
                self.walk_sound_timer = 0.32
            p.step_dust_timer -= dt
            if p.step_dust_timer <= 0:
                self._spawn_dust(p.x, p.y)
                p.step_dust_timer = 0.16
        else:
            self.walk_sound_timer = 0.0

        mx, my = pygame.mouse.get_pos()
        wx = mx + self.camera.x
        wy = my + self.camera.y
        p.aim_angle = math.atan2(wy - (p.y - 24), wx - p.x)

        if p.attack_cooldown > 0:
            p.attack_cooldown -= dt

        if not p.dash_state and not p.roll_state and not menu_open:
            mouse_pressed = pygame.mouse.get_pressed()
            lmb = mouse_pressed[0]
            if lmb:
                p.lmb_pressed = True
                if p.mode == "combat":
                    p.blocking = True
            else:
                if p.lmb_pressed:
                    p.lmb_pressed = False
                    p.blocking = False
                else:
                    p.blocking = False

            rmb = settings.is_held('attack')
            if rmb:
                if not p.rmb_pressed:
                    p.rmb_pressed = True
                    p.rmb_press_time = 0.0
                p.rmb_press_time += dt
                if p.mode == "combat" and p.attack_cooldown <= 0:
                    p.charge_progress = min(1.0, p.rmb_press_time / HEAVY_CHARGE_DURATION)
                else:
                    p.charge_progress = 0.0
            else:
                if p.rmb_pressed:
                    if p.mode == "combat" and p.attack_cooldown <= 0:
                        if p.rmb_press_time < CHARGE_MIN_TIME:
                            eff, hits = p.attack_light(self.enemies, self.obstacles)
                            if eff:
                                self.effects.append(eff)
                                audio.play('slash', settings.sound_volume)
                                self._apply_hits(hits)
                        else:
                            charge_ratio = min(1.0, p.rmb_press_time / HEAVY_CHARGE_DURATION)
                            eff, hits = p.attack_charged(
                                self.enemies, self.obstacles, charge_ratio)
                            if eff:
                                self.effects.append(eff)
                                audio.play('slash', settings.sound_volume)
                                self._apply_hits(hits)
                                self._add_shake(1.5 + 2.0 * charge_ratio, 0.12)
                    p.rmb_pressed = False
                    p.rmb_press_time = 0.0
                    p.charge_progress = 0.0

        for ob in self.obstacles:
            if ob.alive:
                ob.update(dt)

        all_entities = self.obstacles + self.enemies
        for e in self.enemies:
            if e.alive:
                hit_player = e.update(dt, p, all_entities)
                if hit_player:
                    p.hurt_timer = 0.25
                    self._add_shake(5.0, 0.15)
                    self._spawn_hit_sparks(p.x, p.y - 20, 8, (255, 90, 90))
                    dmg = getattr(e, 'last_damage', 8)
                    self.floating_texts.append(
                        FloatingText(p.x, p.y - 20, f"-{dmg}", (255, 95, 95)))
                    audio.play('hit', settings.sound_volume * 0.8)

        for coin in self.coins:
            if coin.alive:
                if coin.update(dt, p):
                    self.gold += coin.value
                    self.floating_texts.append(
                        FloatingText(coin.x, coin.y - 8, f"+{coin.value}",
                                     (255, 220, 100)))
                    audio.play('pickup', settings.sound_volume)
        self.coins = [c for c in self.coins if c.alive]

        for c in self.energy_concentrates:
            if c.alive:
                if c.update(dt, p):
                    self.floating_texts.append(
                        FloatingText(c.x, c.y - 10,
                                     f"+{c.mana_amount} маны",
                                     (150, 220, 255), life=1.0, font_size=16))
                    audio.play('pickup', settings.sound_volume * 0.8)
        self.energy_concentrates = [c for c in self.energy_concentrates if c.alive]

        for eff in self.effects:
            eff.update(dt)
        self.effects = [e for e in self.effects if e.alive]
        for par in self.particles:
            par.update(dt)
        self.particles = [p_ for p_ in self.particles if p_.alive]
        for ft in self.floating_texts:
            ft.update(dt)
        self.floating_texts = [f for f in self.floating_texts if f.alive]

        self.enemies = [e for e in self.enemies if e.alive]
        self.obstacles = [o for o in self.obstacles if o.alive]

        if p.hp <= 0:
            p.hp = 0
            self._on_player_death()
            return

        self.camera.follow(p.x, p.y, self.world['width'], self.world['height'])

    # ------------------------------------------------------------------
    # Отрисовка
    # ------------------------------------------------------------------
    def draw(self, screen):
        cam = self.camera
        orig_x, orig_y = cam.x, cam.y
        if self.shake_timer > 0 and not self.paused:
            cam.x += random.randint(-int(self.shake_intensity),
                                    int(self.shake_intensity))
            cam.y += random.randint(-int(self.shake_intensity),
                                    int(self.shake_intensity))

        screen.fill((20, 18, 25))
        self._draw_floor(screen)
        self._draw_walls(screen)

        entities = [self.player]
        entities += [o for o in self.obstacles if o.alive]
        entities += [e for e in self.enemies if e.alive]
        entities += [c for c in self.coins if c.alive]
        entities.sort(key=lambda e: e.y)
        for e in entities:
            e.draw(screen, cam)
        for c in self.energy_concentrates:
            c.draw(screen, cam)

        if self.player.charge_progress > 0 and not self.paused:
            self._draw_charge_bar(screen, cam)

        target = self._find_target()
        if target is not None:
            self._draw_target(screen, target)

        for eff in self.effects:
            eff.draw(screen, cam)
        for par in self.particles:
            par.draw(screen, cam)
        for ft in self.floating_texts:
            ft.draw(screen, cam)

        cam.x, cam.y = orig_x, orig_y

        if self.ui_visible:
            self._draw_hud(screen)
            self._draw_stat_block(screen)
            self._draw_skill_slots(screen)
            self._draw_icons(screen)

        if self.toast:
            w, h = screen.get_size()
            tf = get_font(22, bold=True)
            ts = tf.render(self.toast, True, (255, 240, 180))
            tsh = tf.render(self.toast, True, (15, 10, 10))
            tr = ts.get_rect(center=(w // 2, 180))
            bg = pygame.Surface((ts.get_width() + 30, ts.get_height() + 14),
                                pygame.SRCALPHA)
            bg.fill((25, 20, 30, 220))
            screen.blit(bg, (tr.x - 15, tr.y - 7))
            pygame.draw.rect(screen, (200, 165, 90),
                             (tr.x - 15, tr.y - 7, bg.get_width(), bg.get_height()),
                             2, border_radius=8)
            screen.blit(tsh, (tr.x + 1, tr.y + 1))
            screen.blit(ts, tr)

        if self.stat_choice_menu is not None:
            self._draw_stat_menu(screen)
        if self.skill_choice_menu is not None:
            self._draw_skill_menu(screen)
        if self.inventory_open:
            self._draw_inventory(screen)

        if self.paused:
            self._draw_pause_overlay(screen)

        if not self.paused and not self.inventory_open \
                and self.stat_choice_menu is None and self.skill_choice_menu is None:
            ch = get_sprite('crosshair')
            mx, my = pygame.mouse.get_pos()
            screen.blit(ch, (mx - ch.get_width() // 2, my - ch.get_height() // 2))

    def _draw_charge_bar(self, screen, cam):
        p = self.player
        if p.charge_progress <= 0:
            return
        bar_w = 64
        bar_h = 9
        screen_x = int(p.x - cam.x)
        screen_y = int(p.y - 72 - cam.y)
        bar_x = screen_x - bar_w // 2
        bar_y = screen_y
        pygame.draw.rect(screen, (20, 15, 10),
                         (bar_x - 2, bar_y - 2, bar_w + 4, bar_h + 4),
                         border_radius=4)
        fill_w = int(bar_w * p.charge_progress)
        if fill_w > 0:
            r = 255
            g = int(210 - 130 * p.charge_progress)
            b = int(90 - 60 * p.charge_progress)
            pygame.draw.rect(screen, (r, g, b),
                             (bar_x, bar_y, fill_w, bar_h), border_radius=3)
            pygame.draw.rect(screen, (min(255, r + 20), min(255, g + 30), min(255, b + 30)),
                             (bar_x, bar_y, fill_w, max(2, bar_h // 2)), border_radius=3)
        pygame.draw.rect(screen, (220, 180, 90),
                         (bar_x - 2, bar_y - 2, bar_w + 4, bar_h + 4),
                         1, border_radius=4)

    def _draw_pause_overlay(self, screen):
        w, h = screen.get_size()
        dim = pygame.Surface((w, h), pygame.SRCALPHA)
        dim.fill((0, 0, 0, 165))
        screen.blit(dim, (0, 0))
        box = pygame.Rect(w // 2 - 240, h // 2 - 180, 480, 360)
        pygame.draw.rect(screen, (12, 10, 16), box.inflate(8, 8), border_radius=14)
        pygame.draw.rect(screen, (200, 165, 90), box.inflate(4, 4), border_radius=12)
        pygame.draw.rect(screen, (46, 38, 58), box, border_radius=10)
        title = get_font(40, bold=True).render("Пауза", True, (240, 210, 130))
        screen.blit(title, title.get_rect(center=(w // 2, box.y + 46)))
        for b in self.pause_buttons:
            b.draw(screen)
        hint = get_font(14).render(
            f"{key_display_name(self.game.settings.keybinds.get('save', 'f5'))} — быстрое сохранение | ESC — продолжить",
            True, (180, 168, 145))
        screen.blit(hint, hint.get_rect(center=(w // 2, box.bottom - 22)))

    def _draw_target(self, screen, target):
        cam = self.camera
        sx = int(target.x - cam.x)
        sy = int(target.y - cam.y)
        w, h = screen.get_size()
        if sx < -200 or sx > w + 200 or sy < -200 or sy > h + 200:
            return
        pulse = 1.0 + math.sin(pygame.time.get_ticks() * 0.008) * 0.08
        r = int(26 * pulse)
        ring_surf = pygame.Surface((r * 4 + 8, r * 2 + 12), pygame.SRCALPHA)
        cx = ring_surf.get_width() // 2
        cy = ring_surf.get_height() // 2
        pygame.draw.ellipse(ring_surf, (255, 200, 80, 220),
                            (cx - r * 2, cy - r, r * 4, r * 2), 3)
        pygame.draw.ellipse(ring_surf, (255, 220, 120, 120),
                            (cx - r * 2, cy - r, r * 4, r * 2), 1)
        screen.blit(ring_surf, (sx - cx, sy - cy))

        panel_w = 132
        panel_h = 38
        px_ = sx - panel_w // 2
        py_ = sy - 92
        if py_ < 0:
            py_ = sy + 14
        bg_surf = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
        bg_surf.fill((12, 10, 18, 230))
        screen.blit(bg_surf, (px_, py_))
        pygame.draw.rect(screen, (200, 165, 90), (px_, py_, panel_w, panel_h), 1)

        name_font = get_font(13, bold=True)
        level_font = get_font(11, bold=True)
        name_str = getattr(target, 'display_name', "Враг")
        name_txt = name_font.render(name_str, True, (240, 220, 160))
        screen.blit(name_txt, (px_ + 6, py_ + 3))
        level_str = f"Ур. {target.enemy_level}"
        lvl_txt = level_font.render(level_str, True, (255, 200, 100))
        screen.blit(lvl_txt, (px_ + panel_w - lvl_txt.get_width() - 6, py_ + 5))

        bar_x = px_ + 6
        bar_y = py_ + 21
        bar_w = panel_w - 12
        bar_h = 12
        pygame.draw.rect(screen, (40, 20, 20), (bar_x, bar_y, bar_w, bar_h), border_radius=2)
        ratio = max(0.0, min(1.0, target.hp / target.max_hp))
        if ratio > 0.5:
            c, chi = (90, 220, 100), (150, 250, 170)
        elif ratio > 0.25:
            c, chi = (240, 200, 60), (255, 230, 130)
        else:
            c, chi = (230, 75, 75), (255, 130, 130)
        fill = int(bar_w * ratio)
        if fill > 0:
            pygame.draw.rect(screen, c, (bar_x, bar_y, fill, bar_h), border_radius=2)
            pygame.draw.rect(screen, chi, (bar_x, bar_y, fill, bar_h // 2), border_radius=2)
        pygame.draw.rect(screen, (180, 150, 80), (bar_x, bar_y, bar_w, bar_h), 1, border_radius=2)

        hp_font = get_font(10, bold=True)
        hp_str = f"{int(target.hp)}/{int(target.max_hp)}"
        hpt = hp_font.render(hp_str, True, (255, 255, 255))
        hps = hp_font.render(hp_str, True, (10, 10, 10))
        screen.blit(hps, (bar_x + bar_w // 2 - hpt.get_width() // 2 + 1, bar_y + 1))
        screen.blit(hpt, (bar_x + bar_w // 2 - hpt.get_width() // 2, bar_y))

    def _draw_floor(self, screen):
        cam = self.camera
        tile = 64
        sx0 = (int(cam.x) // tile) * tile
        sy0 = (int(cam.y) // tile) * tile
        for x in range(sx0, int(cam.x + cam.screen_w) + tile, tile):
            for y in range(sy0, int(cam.y + cam.screen_h) + tile, tile):
                sx = x - cam.x
                sy = y - cam.y
                tx, ty = x // tile, y // tile
                color = (35, 32, 42) if (tx + ty) % 2 == 0 else (42, 38, 48)
                pygame.draw.rect(screen, color, (sx, sy, tile, tile))
                pygame.draw.rect(screen, (25, 22, 32), (sx, sy, tile, tile), 1)
                if (tx * 7 + ty * 13) % 17 == 0:
                    pygame.draw.circle(screen, (28, 25, 35), (sx + 18, sy + 22), 3)
                elif (tx * 11 + ty * 5) % 23 == 0:
                    pygame.draw.line(screen, (26, 23, 33),
                                     (sx + 10, sy + 40), (sx + 26, sy + 48), 2)

    def _draw_walls(self, screen):
        cam = self.camera
        wall = self.world['wall']
        ww, wh = self.world['width'], self.world['height']
        wall_color = (85, 70, 55)
        dark_color = (35, 28, 22)
        brick_hl = (100, 84, 66)
        pygame.draw.rect(screen, wall_color, (-cam.x, -cam.y, ww, wall))
        pygame.draw.rect(screen, dark_color, (-cam.x, wall - cam.y - 18, ww, 18))
        for bx in range(0, ww, 48):
            if -cam.x + bx + 48 > 0 and -cam.x + bx < cam.screen_w:
                pygame.draw.line(screen, brick_hl, (bx - cam.x, -cam.y),
                                 (bx - cam.x, wall - cam.y - 18), 2)
                pygame.draw.line(screen, brick_hl, (bx - cam.x + 24, -cam.y + 24),
                                 (bx - cam.x + 24, wall - cam.y - 18), 2)
        pygame.draw.rect(screen, wall_color, (-cam.x, -cam.y, wall, wh))
        pygame.draw.rect(screen, dark_color, (wall - cam.x - 18, -cam.y, 18, wh))
        for by in range(0, wh, 48):
            if -cam.y + by + 48 > 0 and -cam.y + by < cam.screen_h:
                pygame.draw.line(screen, brick_hl, (-cam.x, by - cam.y),
                                 (wall - cam.x - 18, by - cam.y), 2)
        pygame.draw.rect(screen, wall_color, (ww - wall - cam.x, -cam.y, wall, wh))
        pygame.draw.rect(screen, dark_color, (ww - wall - cam.x, -cam.y, 18, wh))
        for by in range(0, wh, 48):
            if -cam.y + by + 48 > 0 and -cam.y + by < cam.screen_h:
                pygame.draw.line(screen, brick_hl, (ww - wall - cam.x + 18, by - cam.y),
                                 (ww - cam.x, by - cam.y), 2)
        pygame.draw.rect(screen, wall_color, (-cam.x, wh - wall - cam.y, ww, wall))
        pygame.draw.rect(screen, dark_color, (-cam.x, wh - wall - cam.y, ww, 18))
        for bx in range(0, ww, 48):
            if -cam.x + bx + 48 > 0 and -cam.x + bx < cam.screen_w:
                pygame.draw.line(screen, brick_hl, (bx - cam.x, wh - wall - cam.y + 18),
                                 (bx - cam.x, wh - cam.y), 2)

    def _draw_hud(self, screen):
        w, h = screen.get_size()
        p = self.player

        if p.hurt_timer > 0:
            alpha = int(110 * min(1.0, p.hurt_timer / 0.25))
            vignette = pygame.Surface((w, h), pygame.SRCALPHA)
            pygame.draw.rect(vignette, (180, 20, 20, alpha), (0, 0, w, h), 18, border_radius=20)
            screen.blit(vignette, (0, 0))

        lvl_font = get_font(24, bold=True)
        lvl_txt = lvl_font.render(f"Ур. {p.level}", True, (240, 220, 160))
        lvl_sh = lvl_font.render(f"Ур. {p.level}", True, (20, 15, 10))
        screen.blit(lvl_sh, (33, 33))
        screen.blit(lvl_txt, (32, 32))

        xp_bar_x = 32
        xp_bar_y = 68
        xp_bar_w = 160
        xp_bar_h = 8
        pygame.draw.rect(screen, (15, 12, 20),
                         (xp_bar_x - 2, xp_bar_y - 2, xp_bar_w + 4, xp_bar_h + 4),
                         border_radius=3)
        xp_ratio = 0.0
        if p.xp_next > 0:
            xp_ratio = max(0.0, min(1.0, p.xp / p.xp_next))
        fill = int(xp_bar_w * xp_ratio)
        if fill > 0:
            pygame.draw.rect(screen, (110, 200, 255),
                             (xp_bar_x, xp_bar_y, fill, xp_bar_h), border_radius=2)
            pygame.draw.rect(screen, (200, 235, 255),
                             (xp_bar_x, xp_bar_y, fill, xp_bar_h // 2), border_radius=2)
        pygame.draw.rect(screen, (180, 150, 80),
                         (xp_bar_x - 2, xp_bar_y - 2, xp_bar_w + 4, xp_bar_h + 4),
                         1, border_radius=3)
        xp_font = get_font(11)
        xp_txt = xp_font.render(f"{p.xp}/{p.xp_next} XP", True, (200, 220, 240))
        screen.blit(xp_txt, (xp_bar_x, xp_bar_y + 12))

        gold_font = get_font(20, bold=True)
        gold_txt = gold_font.render(f"Монеты: {self.gold}", True, (255, 220, 100))
        gold_rect = gold_txt.get_rect(topright=(w - 30, 30))
        bg_rect = gold_rect.inflate(20, 10)
        pygame.draw.rect(screen, (20, 15, 15), bg_rect, border_radius=6)
        pygame.draw.rect(screen, (180, 150, 80), bg_rect, 2, border_radius=6)
        screen.blit(gold_txt, gold_rect)

        mode_text = "БОЙ" if p.mode == "combat" else "ПУТЕШЕСТВИЕ"
        mode_color = (255, 110, 110) if p.mode == "combat" else (130, 200, 255)
        mfont = get_font(20, bold=True)
        msurf = mfont.render(mode_text, True, mode_color)
        msh = mfont.render(mode_text, True, (15, 12, 10))
        mrect = msurf.get_rect(center=(w // 2, 40))
        bg_w = mrect.width + 30
        bg_h = mrect.height + 12
        bg_surf = pygame.Surface((bg_w, bg_h), pygame.SRCALPHA)
        bg_surf.fill((15, 12, 20, 210))
        screen.blit(bg_surf, (mrect.x - 15, mrect.y - 6))
        pygame.draw.rect(screen, mode_color,
                         (mrect.x - 15, mrect.y - 6, bg_w, bg_h), 2, border_radius=8)
        screen.blit(msh, (mrect.x + 1, mrect.y + 1))
        screen.blit(msurf, mrect)

        panel_x = 26
        hp_w, hp_h = 280, 26
        mana_w, mana_h = 280, 15
        stamina_h = 12
        stamina_y = h - 30
        mana_y = stamina_y - 4 - mana_h
        hp_y = mana_y - 6 - hp_h

        back = pygame.Rect(panel_x - 10, hp_y - 30, hp_w + 20,
                           hp_h + mana_h + stamina_h + 56)
        bg_s = pygame.Surface(back.size, pygame.SRCALPHA)
        bg_s.fill((10, 9, 16, 195))
        screen.blit(bg_s, back.topleft)
        pygame.draw.rect(screen, (170, 145, 80), back, 1, border_radius=6)

        name_font = get_font(16, bold=True)
        nt = name_font.render(f"{p.display_name} • Ур. {p.level}", True, (240, 220, 160))
        nsh = name_font.render(f"{p.display_name} • Ур. {p.level}", True, (15, 12, 10))
        screen.blit(nsh, (panel_x + 1, hp_y - 25))
        screen.blit(nt, (panel_x, hp_y - 26))

        pygame.draw.rect(screen, (35, 18, 18), (panel_x, hp_y, hp_w, hp_h), border_radius=5)
        hp_ratio = max(0.0, min(1.0, p.hp / p.max_hp))
        if hp_ratio > 0.5:
            c, chi = (75, 215, 100), (140, 245, 160)
        elif hp_ratio > 0.25:
            c, chi = (235, 195, 60), (255, 230, 120)
        else:
            c, chi = (230, 75, 75), (255, 130, 130)
        fill_w = int(hp_w * hp_ratio)
        if fill_w > 0:
            pygame.draw.rect(screen, c, (panel_x, hp_y, fill_w, hp_h), border_radius=4)
            pygame.draw.rect(screen, chi, (panel_x, hp_y, fill_w, hp_h // 2), border_radius=4)
        pygame.draw.rect(screen, (195, 165, 90), (panel_x, hp_y, hp_w, hp_h), 2, border_radius=5)
        hp_font = get_font(16, bold=True)
        hp_str = f"{max(0, int(p.hp))} / {int(p.max_hp)}"
        hp_sh = hp_font.render(hp_str, True, (15, 10, 10))
        hp_tx = hp_font.render(hp_str, True, (255, 250, 240))
        screen.blit(hp_sh, (panel_x + hp_w // 2 - hp_tx.get_width() // 2 + 1, hp_y + 3))
        screen.blit(hp_tx, (panel_x + hp_w // 2 - hp_tx.get_width() // 2, hp_y + 2))

        pygame.draw.rect(screen, (14, 18, 32), (panel_x, mana_y, mana_w, mana_h), border_radius=4)
        f_ratio = max(0.0, min(1.0, p.focus / p.focus_max))
        fw = int(mana_w * f_ratio)
        if fw > 0:
            pygame.draw.rect(screen, (80, 160, 235), (panel_x, mana_y, fw, mana_h), border_radius=3)
            pygame.draw.rect(screen, (165, 220, 255), (panel_x, mana_y, fw, mana_h // 2),
                             border_radius=3)
        pygame.draw.rect(screen, (110, 145, 200), (panel_x, mana_y, mana_w, mana_h),
                         1, border_radius=4)
        mana_font = get_font(11, bold=True)
        mana_str = f"{int(p.focus)}/{int(p.focus_max)}"
        mtxt = mana_font.render(mana_str, True, (220, 235, 255))
        screen.blit(mtxt, (panel_x + mana_w - mtxt.get_width() - 6, mana_y - 1))

        pygame.draw.rect(screen, (14, 22, 14), (panel_x, stamina_y, mana_w, stamina_h),
                         border_radius=4)
        st_ratio = max(0.0, min(1.0, p.stamina / max(1.0, p.max_stamina)))
        if p.stamina_exhausted:
            st_color, st_hi = (200, 90, 90), (255, 150, 150)
        else:
            st_color, st_hi = (100, 200, 100), (170, 245, 170)
        st_fw = int(mana_w * st_ratio)
        if st_fw > 0:
            pygame.draw.rect(screen, st_color, (panel_x, stamina_y, st_fw, stamina_h),
                             border_radius=3)
            pygame.draw.rect(screen, st_hi, (panel_x, stamina_y, st_fw, stamina_h // 2),
                             border_radius=3)
        pygame.draw.rect(screen, (120, 160, 120), (panel_x, stamina_y, mana_w, stamina_h),
                         1, border_radius=4)
        st_font = get_font(10, bold=True)
        st_str = f"{int(p.stamina)}/{int(p.max_stamina)}"
        if p.stamina_exhausted:
            st_str += " (истощ.)"
        st_txt = st_font.render(st_str, True, (220, 240, 220))
        screen.blit(st_txt, (panel_x + mana_w - st_txt.get_width() - 6, stamina_y - 1))

        if self.skill_callout:
            t = self.skill_callout['time'] / self.skill_callout['max_time']
            alpha = int(255 * min(1.0, t * 3))
            font = get_font(30, bold=True)
            col = self.skill_callout.get('color', (255, 240, 180))
            txt = font.render(self.skill_callout['text'], True, col)
            shd = font.render(self.skill_callout['text'], True, (15, 10, 10))
            txt.set_alpha(alpha)
            shd.set_alpha(alpha)
            rect = txt.get_rect(center=(w // 2, 110))
            screen.blit(shd, (rect.x + 2, rect.y + 2))
            screen.blit(txt, rect)

    def _draw_stat_block(self, screen):
        """Статы слева внизу под уровнем, с ромбами-идентификаторами и бонусами."""
        p = self.player
        font = get_font(15, bold=True)
        lines = [
            ("strength", p.strength, p.stat_bonuses.get("strength", 0)),
            ("agility", p.agility, p.stat_bonuses.get("agility", 0)),
            ("speed", p.speed_stat, p.stat_bonuses.get("speed", 0)),
            ("mana", p.mana_stat, p.stat_bonuses.get("mana", 0)),
            ("knowledge", p.knowledge, p.stat_bonuses.get("knowledge", 0)),
            ("vitality", p.vitality, p.stat_bonuses.get("vitality", 0)),
        ]
        x = 26
        h = screen.get_height()
        stamina_y = h - 30
        mana_y = stamina_y - 4 - 15
        hp_y = mana_y - 6 - 26
        line_h = 24
        y = hp_y - 30 - len(lines) * line_h - 10
        for i, (key, val, bonus) in enumerate(lines):
            cy = y + i * line_h + line_h // 2
            color = STAT_COLORS.get(key, (240, 220, 180))
            _draw_diamond(screen, x + 8, cy, 7, color)
            name = STAT_NAMES_RU.get(key, key)
            base_text = f"{name}: {val}"
            base_surf = font.render(base_text, True, color)
            screen.blit(base_surf, (x + 22, y + i * line_h))
            if bonus != 0:
                if bonus > 0:
                    bt = f" (+{bonus})"
                    bc = (100, 255, 100)
                else:
                    bt = f" ({bonus})"
                    bc = (255, 100, 100)
                bs = font.render(bt, True, bc)
                screen.blit(bs, (x + 22 + base_surf.get_width(), y + i * line_h))

    def _draw_skill_slots(self, screen):
        """HUD-слоты экипированных навыков внизу справа."""
        w, h = screen.get_size()
        p = self.player
        size = 64
        gap = 8
        sx0 = w - 30 - 3 * size - 2 * gap
        sy0 = h - 30 - size
        labels = {'skill1': 'C', 'skill2': 'V', 'skill3': 'B'}
        for i, action in enumerate(('skill1', 'skill2', 'skill3')):
            rect = pygame.Rect(sx0 + i * (size + gap), sy0, size, size)
            skill_key = p.equipped_skills.get(action)
            skill = SKILLS.get(skill_key) if skill_key else None

            bg = (40, 35, 50) if skill else (25, 22, 32)
            border = skill['color'] if skill else (80, 70, 60)
            pygame.draw.rect(screen, bg, rect, border_radius=8)
            pygame.draw.rect(screen, border, rect, 2, border_radius=8)

            # Клавиша
            kf = get_font(13, bold=True)
            kt = kf.render(labels[action], True, (255, 220, 100))
            screen.blit(kt, (rect.x + 5, rect.y + 3))

            if skill:
                # Цветной квадрат
                col_rect = pygame.Rect(rect.x + 5, rect.y + 22, 14, 14)
                pygame.draw.rect(screen, skill['color'], col_rect, border_radius=3)
                pygame.draw.rect(screen, (15, 10, 10), col_rect, 1, border_radius=3)
                # Название (сокращённое)
                nf = get_font(10)
                nm = skill['name']
                if len(nm) > 9:
                    nm = nm[:8] + "…"
                nt = nf.render(nm, True, skill['color'])
                screen.blit(nt, (rect.x + 5, rect.y + 40))
                # Кулдаун
                cd = p.skill_cooldowns.get(skill_key, 0)
                if cd > 0:
                    max_cd = max(0.1, p.max_skill_cooldowns.get(skill_key, 1))
                    ratio = min(1.0, cd / max_cd)
                    overlay = pygame.Surface(rect.size, pygame.SRCALPHA)
                    overlay.fill((0, 0, 0, int(200 * ratio)))
                    screen.blit(overlay, rect.topleft)
                    cf = get_font(18, bold=True)
                    ct = cf.render(f"{cd:.1f}", True, (255, 255, 255))
                    csh = cf.render(f"{cd:.1f}", True, (10, 10, 10))
                    cr = ct.get_rect(center=rect.center)
                    screen.blit(csh, (cr.x + 1, cr.y + 1))
                    screen.blit(ct, cr)
            else:
                nf = get_font(10)
                nt = nf.render("пусто", True, (120, 110, 100))
                screen.blit(nt, (rect.x + 5, rect.y + 40))

    def _draw_icons(self, screen):
        """Крупные иконки книжки (L) и лампочки (K) с анимацией."""
        p = self.player
        t = pygame.time.get_ticks() * 0.001

        # ---------- Книжка (L) ----------
        if p.pending_stat_choices > 0:
            rect = self._book_rect()
            pulse = 0.5 + 0.5 * math.sin(t * 4)
            glow_size = rect.w + 36
            glow = pygame.Surface((glow_size, glow_size), pygame.SRCALPHA)
            pygame.draw.rect(glow, (100, 255, 100, int(70 + 130 * pulse)),
                             (0, 0, glow_size, glow_size), border_radius=26)
            screen.blit(glow, (rect.x - 18, rect.y - 18))
            pygame.draw.rect(screen, (35, 28, 20), rect, border_radius=18)
            border_col = (120, 255, 120) if pulse > 0.5 else (200, 220, 100)
            pygame.draw.rect(screen, border_col, rect, 3, border_radius=18)

            # Раскрытая книга
            bx = rect.x + 14
            by = rect.y + 16
            bw = rect.w - 28
            bh = rect.h - 46
            half = bw // 2
            # Обложка
            pygame.draw.rect(screen, (110, 70, 30), (bx - 2, by - 2, bw + 4, bh + 4),
                             border_radius=4)
            # Страницы
            pygame.draw.rect(screen, (255, 248, 220), (bx, by, half - 2, bh),
                             border_radius=2)
            pygame.draw.rect(screen, (245, 238, 210), (bx + half + 2, by, half - 2, bh),
                             border_radius=2)
            # Корешок
            pygame.draw.line(screen, (110, 70, 30),
                             (bx + half, by), (bx + half, by + bh), 2)
            # Строки на страницах
            for i in range(4):
                ly = by + 10 + i * 8
                pygame.draw.line(screen, (160, 140, 110),
                                 (bx + 6, ly), (bx + half - 8, ly), 2)
                pygame.draw.line(screen, (160, 140, 110),
                                 (bx + half + 8, ly), (bx + bw - 6, ly), 2)
            # Закладка
            pygame.draw.rect(screen, (220, 50, 50),
                             (bx + half - 5, by + bh - 6, 8, 14),
                             border_radius=2)

            # Буква L внизу
            font = get_font(22, bold=True)
            lt = font.render("L", True, (255, 240, 180))
            lsh = font.render("L", True, (30, 20, 10))
            lr = lt.get_rect(center=(rect.centerx, rect.bottom - 12))
            screen.blit(lsh, (lr.x + 1, lr.y + 1))
            screen.blit(lt, lr)

            if p.pending_stat_choices > 1:
                bf = get_font(18, bold=True)
                bt = bf.render(f"×{p.pending_stat_choices}", True, (255, 255, 255))
                pw, ph = bt.get_width() + 14, bt.get_height() + 6
                pill = pygame.Surface((pw, ph), pygame.SRCALPHA)
                pygame.draw.rect(pill, (220, 50, 50, 245), (0, 0, pw, ph), border_radius=12)
                px = rect.right - pw - 4
                py = rect.top - 8
                screen.blit(pill, (px, py))
                screen.blit(bt, (px + 7, py + 3))

        # ---------- Лампочка (K) ----------
        if p.pending_skill_choices > 0:
            rect = self._bulb_rect()
            pulse = 0.5 + 0.5 * math.sin(t * 3)
            glow_size = rect.w + 44
            glow = pygame.Surface((glow_size, glow_size), pygame.SRCALPHA)
            cxg = glow_size // 2
            pygame.draw.circle(glow, (255, 240, 100, int(80 + 130 * pulse)),
                               (cxg, cxg), glow_size // 2 - 6)
            screen.blit(glow, (rect.x - 22, rect.y - 22))
            pygame.draw.rect(screen, (35, 30, 20), rect, border_radius=18)
            border_col = (255, 240, 100) if pulse > 0.5 else (220, 190, 80)
            pygame.draw.rect(screen, border_col, rect, 3, border_radius=18)

            cx = rect.centerx
            cy = rect.y + 30
            # Лучи
            for ang_deg in range(0, 360, 45):
                ang = math.radians(ang_deg)
                inner = 22
                outer = 28
                if ang_deg in (0, 180):
                    inner = 24
                    outer = 30
                x1 = cx + math.cos(ang) * inner
                y1 = cy + math.sin(ang) * inner
                x2 = cx + math.cos(ang) * outer
                y2 = cy + math.sin(ang) * outer
                pygame.draw.line(screen, (255, 230, 100), (x1, y1), (x2, y2), 2)
            # Стекло
            pygame.draw.circle(screen, (255, 250, 180), (cx, cy), 18)
            pygame.draw.circle(screen, (255, 230, 100), (cx, cy), 14)
            pygame.draw.circle(screen, (255, 255, 255), (cx - 5, cy - 5), 5)
            # Нить накала
            pygame.draw.line(screen, (180, 130, 60),
                             (cx - 4, cy + 2), (cx, cy - 3), 2)
            pygame.draw.line(screen, (180, 130, 60),
                             (cx, cy - 3), (cx + 4, cy + 2), 2)
            # Цоколь
            pygame.draw.rect(screen, (170, 140, 60), (cx - 9, cy + 16, 18, 10),
                             border_radius=3)
            for yy in range(2):
                pygame.draw.line(screen, (120, 100, 50),
                                 (cx - 6, cy + 19 + yy * 4),
                                 (cx + 6, cy + 19 + yy * 4), 2)

            # Буква K внизу
            font = get_font(22, bold=True)
            kt = font.render("K", True, (255, 240, 180))
            ksh = font.render("K", True, (30, 20, 10))
            kr = kt.get_rect(center=(rect.centerx, rect.bottom - 12))
            screen.blit(ksh, (kr.x + 1, kr.y + 1))
            screen.blit(kt, kr)

            if p.pending_skill_choices > 1:
                bf = get_font(18, bold=True)
                bt = bf.render(f"×{p.pending_skill_choices}", True, (255, 255, 255))
                pw, ph = bt.get_width() + 14, bt.get_height() + 6
                pill = pygame.Surface((pw, ph), pygame.SRCALPHA)
                pygame.draw.rect(pill, (220, 50, 50, 245), (0, 0, pw, ph), border_radius=12)
                px = rect.right - pw - 4
                py = rect.top - 8
                screen.blit(pill, (px, py))
                screen.blit(bt, (px + 7, py + 3))

    def _draw_stat_menu(self, screen):
        w, h = screen.get_size()
        dim = pygame.Surface((w, h), pygame.SRCALPHA)
        dim.fill((0, 0, 0, 110))
        screen.blit(dim, (0, 0))
        rects = self._stat_menu_rects()
        title_font = get_font(30, bold=True)
        name_font = get_font(22, bold=True)
        desc_font = get_font(14)
        title = title_font.render("Выбор характеристики", True, (240, 220, 160))
        screen.blit(title, title.get_rect(center=(w // 2, rects[0].y - 44)))
        sub = desc_font.render("Клик по карточке применит выбор", True, (180, 168, 145))
        screen.blit(sub, sub.get_rect(center=(w // 2, rects[0].y - 16)))

        for opt, rect in zip(self.stat_choice_menu['options'], rects):
            color = STAT_COLORS.get(opt, (200, 165, 90))
            pygame.draw.rect(screen, (40, 35, 50), rect, border_radius=10)
            pygame.draw.rect(screen, color, rect, 3, border_radius=10)
            _draw_diamond(screen, rect.x + 26, rect.centery, 12, color)
            name = STAT_NAMES_RU.get(opt, opt)
            desc = STAT_DESCRIPTIONS.get(opt, "")
            val = self.player.stat_bonuses.get(opt, 0)
            ns = name_font.render(f"{name}   ({val} → {val + 1})", True, color)
            ds = desc_font.render(desc, True, (180, 168, 145))
            screen.blit(ns, (rect.x + 50, rect.y + 10))
            screen.blit(ds, (rect.x + 50, rect.y + 44))

    def _draw_skill_menu(self, screen):
        w, h = screen.get_size()
        dim = pygame.Surface((w, h), pygame.SRCALPHA)
        dim.fill((0, 0, 0, 110))
        screen.blit(dim, (0, 0))
        rects = self._skill_menu_rects()
        title_font = get_font(30, bold=True)
        name_font = get_font(20, bold=True)
        desc_font = get_font(14)
        title = title_font.render("Выбор навыка", True, (240, 220, 160))
        screen.blit(title, title.get_rect(center=(w // 2, rects[0].y - 44)))

        for opt, rect in zip(self.skill_choice_menu['options'], rects):
            skill = SKILLS.get(opt['key'], {})
            is_new = opt['type'] == 'new'
            accent = (100, 255, 100) if is_new else (255, 200, 100)
            skill_color = skill.get('color', (200, 165, 90))

            pygame.draw.rect(screen, (40, 35, 50), rect, border_radius=10)
            pygame.draw.rect(screen, accent, rect, 3, border_radius=10)

            # Цветной квадрат скилла
            cq = pygame.Rect(rect.x + 14, rect.y + 16, 30, 30)
            pygame.draw.rect(screen, skill_color, cq, border_radius=6)
            pygame.draw.rect(screen, (15, 10, 10), cq, 2, border_radius=6)

            type_label = "НОВЫЙ НАВЫК" if is_new else "УЛУЧШЕНИЕ"
            tl = desc_font.render(type_label, True, accent)
            screen.blit(tl, (rect.x + 56, rect.y + 8))

            name = name_font.render(skill.get('name', '?'), True, skill_color)
            screen.blit(name, (rect.x + 56, rect.y + 26))

            if not is_new:
                lvl = self.player.learned_skills.get(opt['key'], 1)
                lvl_txt = desc_font.render(f"Ур. {lvl} → {lvl + 1}", True, (255, 200, 100))
                screen.blit(lvl_txt, (rect.right - 100, rect.y + 30))

            cost = skill.get('focus_cost', '?')
            dmg = skill.get('damage_mult', 1.0)
            info = f"Фокус: {cost}   |   Урон ×{dmg:.1f}"
            if 'radius' in skill:
                info += f"   |   Радиус: {skill['radius']}"
            elif 'dash_distance' in skill:
                info += f"   |   Рывок: {skill['dash_distance']}"
            inf = desc_font.render(info, True, (180, 220, 255))
            screen.blit(inf, (rect.x + 56, rect.y + 60))

    def _draw_inventory(self, screen):
        w, h = screen.get_size()
        dim = pygame.Surface((w, h), pygame.SRCALPHA)
        dim.fill((0, 0, 0, 170))
        screen.blit(dim, (0, 0))

        panel = pygame.Rect(w // 2 - 480, h // 2 - 280, 960, 560)
        pygame.draw.rect(screen, (25, 22, 32), panel, border_radius=14)
        pygame.draw.rect(screen, (200, 165, 90), panel, 2, border_radius=14)
        title = get_font(26, bold=True).render("Инвентарь", True, (240, 220, 160))
        screen.blit(title, title.get_rect(center=(panel.centerx, panel.y + 26)))

        cell = 48
        grid_x = panel.x + 24
        grid_y = panel.y + 70
        for row in range(3):
            for col in range(9):
                rect = pygame.Rect(grid_x + col * cell, grid_y + row * cell,
                                   cell - 4, cell - 4)
                pygame.draw.rect(screen, (60, 50, 70), rect, border_radius=4)
                pygame.draw.rect(screen, (180, 150, 80), rect, 1, border_radius=4)

        stats_x = grid_x + cell * 9 + 40
        stats_y = grid_y
        stat_font = get_font(15)
        p = self.player
        stat_lines = [
            ("HP", f"{int(p.hp)}/{int(p.max_hp)}", (255, 100, 130)),
            ("Мана", f"{int(p.focus)}/{int(p.focus_max)}", (130, 180, 255)),
            ("Урон", f"{p.base_damage}", (255, 130, 100)),
            ("Броня", f"{p.armor:.1f}", (200, 200, 220)),
            ("Сила", f"{p.strength} (+{p.stat_bonuses.get('strength', 0)})",
             STAT_COLORS['strength']),
            ("Ловкость", f"{p.agility} (+{p.stat_bonuses.get('agility', 0)})",
             STAT_COLORS['agility']),
            ("Скорость", f"{p.speed_stat} (+{p.stat_bonuses.get('speed', 0)})",
             STAT_COLORS['speed']),
            ("Мана (стат)", f"{p.mana_stat} (+{p.stat_bonuses.get('mana', 0)})",
             STAT_COLORS['mana']),
            ("Знание", f"{p.knowledge} (+{p.stat_bonuses.get('knowledge', 0)})",
             STAT_COLORS['knowledge']),
            ("Живость", f"{p.vitality} (+{p.stat_bonuses.get('vitality', 0)})",
             STAT_COLORS['vitality']),
        ]
        for i, (label, val, col) in enumerate(stat_lines):
            y = stats_y + i * 26
            _draw_diamond(screen, stats_x + 8, y + 10, 6, col)
            line = f"{label}: {val}"
            surf = stat_font.render(line, True, col)
            screen.blit(surf, (stats_x + 22, y))

        slots = self._inventory_skill_slot_rects()
        slot_font = get_font(14, bold=True)
        slot_small = get_font(12)
        labels = {'skill1': 'C', 'skill2': 'V', 'skill3': 'B'}
        for action, rect in slots.items():
            skill_key = p.equipped_skills.get(action)
            skill = SKILLS.get(skill_key) if skill_key else None
            bg = (40, 35, 50) if skill else (30, 26, 38)
            border = skill['color'] if skill else (120, 110, 90)
            pygame.draw.rect(screen, bg, rect, border_radius=8)
            pygame.draw.rect(screen, border, rect, 2, border_radius=8)
            key_lbl = slot_font.render(labels[action], True, (255, 220, 100))
            screen.blit(key_lbl, (rect.x + 6, rect.y + 4))

            if skill:
                cq = pygame.Rect(rect.x + rect.width - 20, rect.y + 4, 14, 14)
                pygame.draw.rect(screen, skill['color'], cq, border_radius=3)
                pygame.draw.rect(screen, (15, 10, 10), cq, 1, border_radius=3)
                nm = skill['name']
                if len(nm) > 14:
                    nm = nm[:12] + "…"
                ns = slot_small.render(nm, True, skill['color'])
                screen.blit(ns, (rect.x + 6, rect.y + 30))
                lvl = p.learned_skills.get(skill_key, 1)
                lv = slot_small.render(f"Ур. {lvl}", True, (255, 200, 100))
                screen.blit(lv, (rect.x + 6, rect.y + 50))
            else:
                ns = slot_small.render("пусто — клик", True, (140, 130, 120))
                screen.blit(ns, (rect.x + 6, rect.y + 30))

        potion_rect = self._potion_slot_rect()
        pygame.draw.rect(screen, (40, 35, 50), potion_rect, border_radius=8)
        pygame.draw.rect(screen, (200, 165, 90), potion_rect, 2, border_radius=8)
        key_lbl = slot_font.render("E", True, (255, 220, 100))
        screen.blit(key_lbl, (potion_rect.x + 6, potion_rect.y + 4))
        qp = p.quick_potion
        if isinstance(qp, dict):
            t = qp.get('type', 'health')
            amt = qp.get('amount', 30)
            nm = f"Зелье ({'HP' if t == 'health' else 'MP'}) +{amt}"
            col = (255, 130, 130) if t == 'health' else (130, 180, 255)
        else:
            nm = "нет"
            col = (150, 140, 130)
        ns = slot_small.render(nm, True, col)
        screen.blit(ns, (potion_rect.x + 6, potion_rect.y + 30))
        cnt = slot_small.render(f"x{p.potion_count}", True, (255, 200, 100))
        screen.blit(cnt, (potion_rect.x + 6, potion_rect.y + 50))

        hint = get_font(13).render(
            "Клик по слоту навыка — сменить | Клик по зелью — сменить тип | T — закрыть",
            True, (180, 168, 145))
        screen.blit(hint, hint.get_rect(center=(panel.centerx, panel.bottom - 22)))