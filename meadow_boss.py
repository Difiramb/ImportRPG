import math
import pygame
from assets import get_font
from game_state import Enemy


class MeadowBoss(Enemy):
    def __init__(self, x, y):
        super().__init__(x, y)
        self.display_name = 'Хранитель летнего цветения'
        self.max_hp = self.hp = 900
        self.enemy_level = 4
        self.origin = (x, y)
        self.stage = 1
        self.timer = 2.0
        self.action = 'idle'
        self.angle = 0.0
        self.summons_due = 0
        self.bullets = []
        self.volley_timer = 0.0
        self.last_damage = 0
        self.damage_multiplier = 1.0

    def take_damage(self, amount, from_x=None, from_y=None):
        if self.stage == 3 and self.action == 'barrage':
            amount = max(1, int(amount * .1))
        super().take_damage(amount, from_x, from_y)

    def update(self, dt, player, entities):
        self.did_hit_player = False
        self.hurt_timer = max(0, self.hurt_timer-dt)
        self.slow_timer = max(0, self.slow_timer-dt)
        if self.slow_timer <= 0:
            self.slow_factor = 1.0
        if not self.alive:
            return False
        dist_home = math.hypot(player.x-self.origin[0], player.y-self.origin[1])
        if dist_home > 650:
            self.bullets.clear()
            self.x, self.y = self.origin
            self.action, self.timer = 'idle', 2.0
            return False
        ratio = self.hp / self.max_hp
        stage = 1 if ratio > .68 else 2 if ratio > .34 else 3
        if stage != self.stage:
            self.stage = stage
            self.action, self.timer = 'idle', 1.0
            self.bullets.clear()
        self.timer -= dt
        dx, dy = player.x-self.x, player.y-self.y
        distance = math.hypot(dx, dy)
        self.is_moving = False
        if self.stage == 1:
            if distance < 220 and distance > 1:
                self.x -= dx / distance * 48 * self.slow_factor * dt
                self.y -= dy / distance * 48 * self.slow_factor * dt
                self.is_moving = True
            if self.timer <= 0:
                self.summons_due = 1
                self.timer = 6.0
        elif self.stage == 2:
            if self.action == 'windup':
                if self.timer <= 0:
                    self.action, self.timer = 'rush', .55
                    self.rush_hit = False
            elif self.action == 'rush':
                self.x += math.cos(self.angle)*280*self.slow_factor*dt
                self.y += math.sin(self.angle)*280*self.slow_factor*dt
                self.is_moving = True
                if not self.rush_hit and math.hypot(player.x-self.x, player.y-self.y) < 55:
                    self._hit(player, 24)
                    self.rush_hit = True
                if self.timer <= 0:
                    self.action, self.timer = 'recover', 1.5
            elif self.action == 'recover':
                if self.timer <= 0:
                    self.action, self.timer = 'idle', .6
            elif self.timer <= 0:
                self.angle = math.atan2(dy, dx)
                self.action, self.timer = 'windup', .8
        else:
            if self.action == 'barrage':
                self.volley_timer -= dt
                if self.volley_timer <= 0:
                    self.volley_timer = .7
                    angle_offset = (6-self.timer)*.75
                    for i in range(10):
                        angle = angle_offset + i*math.tau/10
                        self.bullets.append([self.x, self.y, math.cos(angle)*130, math.sin(angle)*130, 4.0])
                if self.timer <= 0:
                    self.action, self.timer = 'recover', 2.5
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
        self.bullets = [b for b in self.bullets if b[4] > 0]
        self.x = max(self.origin[0]-350, min(self.origin[0]+350, self.x))
        self.y = max(self.origin[1]-350, min(self.origin[1]+350, self.y))
        return self.did_hit_player

    def _hit(self, player, damage):
        damage *= self.damage_multiplier
        if player.roll_state or player.dash_state:
            return
        if player.blocking:
            damage *= getattr(player, 'block_multiplier', .5)
        if player.ward_timer > 0:
            damage *= .5
        self.last_damage = max(1, int(damage-player.armor*.5))
        player.hp -= self.last_damage
        self.did_hit_player = True

    def draw(self, screen, camera):
        x, y = int(self.x-camera.x), int(self.y-camera.y)
        if self.action == 'windup':
            end = (int(x+math.cos(self.angle)*170), int(y+math.sin(self.angle)*170))
            pygame.draw.line(screen, (255, 130, 90), (x,y), end, 5)
        for bx, by, _, _, _ in self.bullets:
            pos = (int(bx-camera.x), int(by-camera.y))
            pygame.draw.circle(screen, (245, 125, 175), pos, 10)
            pygame.draw.circle(screen, (255, 230, 200), pos, 4)
        pygame.draw.ellipse(screen, (38, 56, 41), (x-55,y-14,110,30))
        pygame.draw.ellipse(screen, (116, 145, 83), (x-42,y-75,84,75))
        for i in range(8):
            a = i*math.tau/8
            pygame.draw.circle(screen, (245, 160, 178), (int(x+math.cos(a)*38),int(y-55+math.sin(a)*28)), 14)
        pygame.draw.circle(screen, (248, 215, 105), (x,y-55), 25)
        for offset in (-9, 9):
            pygame.draw.circle(screen, (55, 55, 55), (x+offset,y-58), 4)
        if self.stage == 3 and self.action == 'barrage':
            pygame.draw.circle(screen, (180, 210, 245), (x,y-42), 60, 3)
        w = 140
        pygame.draw.rect(screen, (42, 30, 35), (x-w//2,y-120,w,10), border_radius=3)
        pygame.draw.rect(screen, (225, 110, 125), (x-w//2,y-120,int(w*max(0,self.hp/self.max_hp)),10), border_radius=3)
        phase = ('Призыв', 'Натиск', 'Лепестковая буря')[self.stage-1]
        label = get_font(15, bold=True).render(f'{phase} • {self.stage}/3', True, (255, 225, 200))
        screen.blit(label, label.get_rect(center=(x, y-137)))
