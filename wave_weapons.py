import math
import pygame

from game_state import Player, STATS_CONFIG
from weapon_art import draw_weapon


WEAPONS = {
    'sword': {'name': 'Меч', 'desc': 'ЛКМ: комбо; ПКМ: круговой удар.', 'radius': 100, 'arc': 100, 'damage': 1.0, 'cooldown': .38, 'color': (245, 220, 155)},
    'spear': {'name': 'Копьё', 'desc': 'ПКМ: бросок замедляет; подбери копьё.', 'radius': 160, 'arc': 42, 'damage': 1.1, 'cooldown': .5, 'color': (160, 225, 220)},
    'katana': {'name': 'Катана', 'desc': 'ЛКМ: быстрое комбо; ПКМ: рывок.', 'radius': 100, 'arc': 85, 'damage': .8, 'cooldown': .24, 'color': (255, 175, 185)},
    'shield': {'name': 'Щит', 'desc': 'ЛКМ: толчок; удержание ПКМ: сильный блок.', 'radius': 75, 'arc': 140, 'damage': .65, 'cooldown': .45, 'color': (170, 200, 235)},
    'bow': {'name': 'Лук', 'desc': 'ЛКМ: стрела; ПКМ: веер из трёх стрел.', 'radius': 430, 'arc': 8, 'damage': 1.15, 'cooldown': .58, 'color': (200, 225, 130)},
    'hammer': {'name': 'Молот', 'desc': 'ЛКМ: оглушает; ПКМ: круговой удар.', 'radius': 110, 'arc': 130, 'damage': 1.7, 'cooldown': .85, 'color': (255, 170, 100)},
    'rapier': {'name': 'Рапира', 'desc': 'ЛКМ: выпад сильнее вблизи; ПКМ: рывок.', 'radius': 140, 'arc': 28, 'damage': .95, 'cooldown': .3, 'color': (220, 200, 255)},
}


class WeaponProjectile:
    def __init__(self, state, x, y, angle, damage, kind):
        self.state = state
        self.x, self.y = x, y
        self.angle, self.damage, self.kind = angle, damage, kind
        self.speed = 700 if kind == 'arrow' else 600
        self.remaining = 430 if kind == 'arrow' else 360
        self.alive = True
        self.landed = False

    def update(self, dt):
        if self.landed:
            if math.hypot(self.state.player.x-self.x, self.state.player.y-self.y) < 35:
                self.state.spear_projectile = None
                self.alive = False
                self.state.toast, self.state.toast_timer = 'Копьё возвращено в руку', 1.2
            return
        step = min(self.remaining, self.speed*dt)
        ax, ay = self.x, self.y
        self.x += math.cos(self.angle)*step
        self.y += math.sin(self.angle)*step
        self.remaining -= step
        vx, vy = self.x-ax, self.y-ay
        hits = []
        targets = [(e, False) for e in self.state.enemies] + [(o, True) for o in self.state.obstacles]
        candidates = []
        for entity, obstacle in targets:
            if not entity.alive:
                continue
            t = max(0, min(1, ((entity.x-ax)*vx + (entity.y-ay)*vy) / max(1, vx*vx+vy*vy)))
            if math.hypot(entity.x-(ax+vx*t), entity.y-(ay+vy*t)) < 24:
                candidates.append((t, entity, obstacle))
        if candidates:
            t, entity, obstacle = min(candidates, key=lambda item: item[0])
            self.x, self.y = ax+vx*t, ay+vy*t
            entity.take_damage(self.damage, self.state.player.x, self.state.player.y)
            if self.kind == 'spear' and not obstacle:
                entity.slow_timer = max(entity.slow_timer, 3.0)
                entity.slow_factor = min(entity.slow_factor, .5)
                self.state.player.dash_empower_timer = 3.0
            hits.append((entity, not entity.alive, obstacle, self.damage))
            self.state._apply_hits(hits)
            self.remaining = 0
        if self.remaining <= 0:
            if self.kind == 'spear':
                cx, cy = self.state.arena_center
                dx, dy = self.x-cx, self.y-cy
                distance = math.hypot(dx, dy)
                limit = self.state.arena_radius - 25
                if distance > limit:
                    self.x, self.y = cx + dx / distance * limit, cy + dy / distance * limit
                self.landed = True
            else:
                self.alive = False

    def draw(self, screen, camera):
        x, y = self.x-camera.x, self.y-camera.y
        length = 25 if self.kind == 'arrow' else 38
        dx, dy = math.cos(self.angle)*length, math.sin(self.angle)*length
        color = (215, 235, 160) if self.kind == 'arrow' else (170, 235, 225)
        pygame.draw.line(screen, color, (x-dx, y-dy-12), (x, y-12), 4)
        pygame.draw.circle(screen, (255, 250, 225), (int(x), int(y-12)), 4)


class WavePlayer(Player):
    def __init__(self, x, y):
        super().__init__(x, y)
        self.weapon = 'sword'
        self.weapon_combo = 0
        self.weapon_state = None

    @property
    def block_multiplier(self):
        return .25 if self.weapon == 'shield' else .5

    def attack_light(self, enemies, obstacles):
        if self.weapon_state and self.weapon_state.spear_projectile is not None and self.weapon == 'spear':
            return None, []
        if self.attack_cooldown > 0:
            return None, []
        info = WEAPONS[self.weapon]
        self.attack_cooldown = info['cooldown'] / (1 + self._stat_total('speed') * STATS_CONFIG['attack_speed_per_speed'])
        self.attack_anim = .22
        self.weapon_combo += 1
        multiplier = info['damage'] * (1 + .2 * (self.weapon_state.weapon_levels.get(self.weapon, 1) - 1) + .15 * self.weapon_state.bonus_damage)
        if self.weapon in ('sword', 'katana') and self.weapon_combo % 3 == 0:
            multiplier *= 1.7
        if self.weapon == 'bow':
            damage = int(self.base_damage * multiplier)
            if self.dash_empower_timer > 0:
                damage = int(damage * 1.5)
                self.dash_empower_timer = 0
            return WeaponProjectile(self.weapon_state, self.x, self.y, self.aim_angle, damage, 'arrow'), []
        if self.weapon == 'rapier':
            closest = min((math.hypot(e.x-self.x, e.y-self.y) for e in enemies if e.alive
                           and abs((math.atan2(e.y-self.y, e.x-self.x)-self.aim_angle+math.pi)
                                   % (2*math.pi)-math.pi) < math.radians(info['arc']/2)), default=9999)
            if closest < 70:
                multiplier *= 1.5
        eff, hits = self._do_attack(enemies, obstacles, multiplier, info['radius'], math.radians(info['arc']),
                                    effect_color=info['color'], effect_dur=.24, effect_thick=7)
        if self.weapon == 'hammer':
            for entity, _, obstacle, _ in hits:
                if not obstacle and entity.alive:
                    entity.stun_timer = max(entity.stun_timer, .45)
        return eff, hits

    def draw(self, screen, camera):
        super().draw(screen, camera)
        if self.weapon == 'spear' and self.weapon_state and self.weapon_state.spear_projectile:
            return
        x, y = self.x-camera.x, self.y-camera.y-25
        draw_weapon(screen, (x+math.cos(self.aim_angle)*18, y+math.sin(self.aim_angle)*18), self.weapon, self.aim_angle)
