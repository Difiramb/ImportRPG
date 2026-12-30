import math
import random
import pygame

from assets import get_font
from meadow_boss import MeadowBoss


BOSSES = {
    'bloom': {'name': 'Хранитель цветения', 'color': (240, 150, 170), 'pattern': 'spiral', 'minion': 'thorn', 'rush': 270, 'count': 10, 'speed': 125},
    'boar': {'name': 'Вепрь бурелома', 'color': (194, 133, 84), 'pattern': 'fans', 'minion': 'boar', 'rush': 380, 'count': 7, 'speed': 150},
    'storm': {'name': 'Король духов', 'color': (130, 195, 245), 'pattern': 'aimed', 'minion': 'wisp', 'rush': 310, 'count': 7, 'speed': 180},
    'mire': {'name': 'Сердце трясины', 'color': (116, 170, 119), 'pattern': 'rings', 'minion': 'slime', 'rush': 235, 'count': 12, 'speed': 110},
    'shell': {'name': 'Король скелетов', 'color': (142, 164, 187), 'pattern': 'cross', 'minion': 'beetle', 'rush': 300, 'count': 8, 'speed': 155},
    'frost': {'name': 'Морозный страж', 'color': (185, 225, 245), 'pattern': 'alternating', 'minion': 'wisp', 'rush': 320, 'count': 12, 'speed': 135},
    'final': {'name': 'Архонт нулевой точки', 'color': (218, 150, 255), 'pattern': 'final', 'minion': 'beetle', 'rush': 345, 'count': 12, 'speed': 150},
}
MAIN_BOSSES = tuple(key for key in BOSSES if key != 'final')


class WaveBoss(MeadowBoss):
    def __init__(self, x, y, kind):
        super().__init__(x, y)
        self.kind = kind
        self.config = BOSSES[kind]
        self.display_name = {'shell': 'Король скелетов', 'storm': 'Король духов'}.get(kind, self.config['name'])
        self.volley_index = 0
        self.hit_cooldown = 0.0
        self.dash_hit = False
        self.rush_count = 0
        self.orbit_direction = random.choice((-1, 1))
        self.impact_timer = 0.0
        self.impact_x, self.impact_y = x, y
        self.phase_one_shot = 2.0

    def _hit(self, player, damage):
        if self.hit_cooldown > 0:
            return
        super()._hit(player, damage)
        if self.did_hit_player:
            self.hit_cooldown = .28

    def update(self, dt, player, entities):
        self.did_hit_player = False
        if not self.alive:
            return False
        self.hurt_timer = max(0, self.hurt_timer-dt)
        self.slow_timer = max(0, self.slow_timer-dt)
        if self.slow_timer <= 0:
            self.slow_factor = 1.0
        self.hit_cooldown = max(0, self.hit_cooldown-dt)
        if self.impact_timer > 0:
            self.impact_timer -= dt
            if self.impact_timer <= 0 and math.hypot(player.x-self.impact_x, player.y-self.impact_y) < 145:
                self._hit(player, 16)
        ratio = self.hp / max(1, self.max_hp)
        stage = 1 if ratio > .68 else 2 if ratio > .34 else 3
        if stage != self.stage:
            self.stage = stage
            self.action, self.timer = 'idle', 1.1
            self.bullets.clear()
            self.rush_count = 0
        self.timer -= dt
        dx, dy = player.x-self.x, player.y-self.y
        distance = math.hypot(dx, dy)
        self.is_moving = False
        if self.stage == 1:
            if distance < 245 and distance > 1:
                direction = math.atan2(dy, dx) + self.orbit_direction*.65
                self.x -= math.cos(direction)*55*self.slow_factor*dt
                self.y -= math.sin(direction)*55*self.slow_factor*dt
                self.is_moving = True
            elif distance > 330 and distance > 1:
                self.x += dx / distance * 95 * self.slow_factor * dt
                self.y += dy / distance * 95 * self.slow_factor * dt
                self.is_moving = True
            self.phase_one_shot -= dt
            if self.phase_one_shot <= 0:
                self.phase_one_shot = 2.8
                aim = math.atan2(dy, dx)
                for off in (-.18, 0, .18):
                    self.bullets.append([self.x, self.y, math.cos(aim+off)*135, math.sin(aim+off)*135, 4.0])
            if self.timer <= 0:
                self.summons_due += 1
                self.timer = 4.5 if self.kind == 'final' else 6.0
                self.orbit_direction *= -1
        elif self.stage == 2:
            if self.action == 'windup':
                if self.timer <= 0:
                    self.action, self.timer, self.dash_hit = 'rush', .5, False
            elif self.action == 'rush':
                self.x += math.cos(self.angle)*self.config['rush']*self.slow_factor*dt
                self.y += math.sin(self.angle)*self.config['rush']*self.slow_factor*dt
                self.is_moving = True
                if not self.dash_hit and math.hypot(player.x-self.x, player.y-self.y) < 55:
                    self._hit(player, 24)
                    self.dash_hit = True
                if self.timer <= 0:
                    self.rush_count += 1
                    if self.kind in ('boar', 'final') and self.rush_count % 2 == 1:
                        self.angle = math.atan2(player.y-self.y, player.x-self.x)
                        self.action, self.timer = 'windup', .45
                    else:
                        if self.kind == 'mire':
                            self.impact_x, self.impact_y = self.x, self.y
                            self.impact_timer = .55
                        self.action, self.timer = 'recover', 1.6
            elif self.action == 'recover':
                if self.timer <= 0:
                    self.action, self.timer = 'idle', .5
            elif self.timer <= 0:
                self.angle = math.atan2(dy, dx)
                self.action, self.timer = 'windup', .85
        else:
            if self.action == 'barrage':
                self.volley_timer -= dt
                if self.volley_timer <= 0:
                    self.volley_timer = .52
                    self._volley(player)
                if self.timer <= 0:
                    self.action, self.timer = 'recover', 2.8
            elif self.timer <= 0:
                self.action, self.timer = 'barrage', 6.0
                self.volley_timer = 0.0
        for bullet in self.bullets:
            bullet[0] += bullet[2]*dt
            bullet[1] += bullet[3]*dt
            bullet[4] -= dt
            if bullet[4] > 0 and math.hypot(player.x-bullet[0], player.y-bullet[1]) < 18:
                self._hit(player, 12)
                bullet[4] = 0
        self.bullets = [bullet for bullet in self.bullets if bullet[4] > 0]
        self.x = max(self.origin[0]-350, min(self.origin[0]+350, self.x))
        self.y = max(self.origin[1]-350, min(self.origin[1]+350, self.y))
        return self.did_hit_player

    def _volley(self, player):
        self.volley_index += 1
        cfg = self.config
        pattern = cfg['pattern']
        if pattern == 'final':
            pattern = ('spiral', 'aimed', 'cross')[self.volley_index % 3]
        aim = math.atan2(player.y-self.y, player.x-self.x)
        if pattern == 'aimed':
            angles = [aim + (i-(cfg['count']-1)/2)*.14 for i in range(cfg['count'])]
        elif pattern == 'fans':
            angles = [aim + offset + i*.18 for offset in (0, math.pi) for i in range(-3, 4)]
        elif pattern == 'cross':
            angles = [i*math.pi/2 + offset + self.volley_index*.18 for i in range(4) for offset in (-.15, .15)]
        else:
            offset = self.volley_index * (.28 if pattern == 'spiral' else math.pi/cfg['count'] if pattern == 'alternating' and self.volley_index % 2 else 0)
            angles = [offset+i*math.tau/cfg['count'] for i in range(cfg['count'])]
        for angle in angles:
            speed = cfg['speed'] * (1.25 if pattern == 'rings' and self.volley_index % 2 else 1)
            self.bullets.append([self.x, self.y, math.cos(angle)*speed, math.sin(angle)*speed, 4.5])

    def draw(self, screen, camera):
        x, y = int(self.x-camera.x), int(self.y-camera.y)
        color = self.config['color']
        if self.impact_timer > 0:
            pygame.draw.circle(screen, (245, 155, 95),
                               (int(self.impact_x-camera.x), int(self.impact_y-camera.y)), 145, 3)
        if self.action == 'windup':
            end = (int(x+math.cos(self.angle)*180), int(y+math.sin(self.angle)*180))
            pygame.draw.line(screen, (255, 120, 95), (x, y), end, 5)
            pygame.draw.circle(screen, (255, 180, 120), end, 14, 2)
        for bx, by, _, _, _ in self.bullets:
            pos = (int(bx-camera.x), int(by-camera.y))
            pygame.draw.circle(screen, color, pos, 9)
            pygame.draw.circle(screen, (255, 245, 225), pos, 4)
        pygame.draw.ellipse(screen, (26, 27, 34), (x-55, y-14, 110, 30))
        pygame.draw.ellipse(screen, color, (x-45, y-80, 90, 80))
        if self.kind in ('boar', 'shell'):
            pygame.draw.polygon(screen, (235, 225, 190), [(x-40,y-50),(x-67,y-73),(x-48,y-35)])
            pygame.draw.polygon(screen, (235, 225, 190), [(x+40,y-50),(x+67,y-73),(x+48,y-35)])
        elif self.kind in ('storm', 'frost', 'final'):
            for i in range(5):
                a = i*math.tau/5 + pygame.time.get_ticks()*.001
                pygame.draw.circle(screen, (235, 240, 255), (int(x+math.cos(a)*55), int(y-40+math.sin(a)*35)), 5)
        else:
            for i in range(6):
                a = i*math.tau/6
                pygame.draw.circle(screen, (230, 205, 160), (int(x+math.cos(a)*40), int(y-40+math.sin(a)*30)), 10)
        if self.kind == 'shell':
            pygame.draw.ellipse(screen, (230, 224, 205), (x-32, y-78, 64, 55))
            pygame.draw.polygon(screen, (220, 175, 75), [(x-30,y-77),(x-32,y-98),(x-18,y-86),(x,y-103),(x+18,y-86),(x+32,y-98),(x+30,y-77)])
            for offset in (-14, 14):
                pygame.draw.ellipse(screen, (40,35,50), (x+offset-7,y-60,14,12))
            for offset in (-12, -4, 4, 12):
                pygame.draw.rect(screen, (90,85,85), (x+offset,y-33,3,7))
        elif self.kind == 'storm':
            pygame.draw.ellipse(screen, (200, 240, 255), (x-36, y-70, 72, 65))
            pygame.draw.arc(screen, (250, 245, 190), (x-38, y-95, 76, 25), 0, math.tau, 4)
            for offset in (-12, 12):
                pygame.draw.circle(screen, (65,90,145), (x+offset,y-48), 6)
        else:
            for offset in (-13, 13):
                pygame.draw.circle(screen, (35, 35, 45), (x+offset, y-48), 5)
        if self.stage == 3 and self.action == 'barrage':
            pygame.draw.circle(screen, (180, 210, 245), (x,y-42), 60, 3)
        elif self.action == 'recover':
            pygame.draw.circle(screen, (255, 225, 140), (x,y-42), 60, 2)
        pygame.draw.rect(screen, (35, 25, 32), (x-80,y-125,160,10), border_radius=3)
        pygame.draw.rect(screen, color, (x-80,y-125,int(160*max(0,self.hp/self.max_hp)),10), border_radius=3)
        label = get_font(15, bold=True).render(f'{self.display_name} • фаза {self.stage}/3', True, (255, 230, 205))
        screen.blit(label, label.get_rect(center=(x, y-145)))
