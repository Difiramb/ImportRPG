import math
import pygame
from chapter_one import MeadowEnemy


VARIANTS = {
    'ember': ('Пепельный огонёк', 'wisp', (255, 145, 90)),
    'charger': ('Бешеный клыкач', 'boar', (190, 100, 95)),
    'crystal': ('Кристальный жук', 'beetle', (155, 200, 235)),
    'skeleton': ('Падший скелет', 'boar', (220, 220, 195)),
    'knight': ('Заблудший рыцарь', 'beetle', (125, 150, 180)),
    'spirit': ('Блуждающий дух', 'wisp', (165, 205, 250)),
    'demon': ('Бес', 'boar', (205, 95, 105)),
    'angel': ('Осколок ангела', 'wisp', (250, 230, 165)),
}


class WaveVariant(MeadowEnemy):
    def __init__(self, x, y, kind, home):
        name, base, color = VARIANTS[kind]
        super().__init__(x, y, base, home)
        self.variant = kind
        self.display_name = name
        self.color = color
        self.speed *= 1.2 if kind == 'charger' else .9 if kind == 'crystal' else 1.05
        self.max_hp = self.hp = int(self.max_hp * (1.3 if kind == 'crystal' else .85))
        self.ember_timer = 2.0
        self.mark = None

    def update(self, dt, player, entities):
        hit = super().update(dt, player, entities)
        if self.variant == 'ember' and self.alive:
            self.ember_timer -= dt
            if self.mark is not None and self.ember_timer <= 0:
                if math.hypot(player.x-self.mark[0], player.y-self.mark[1]) < 45:
                    hit = self._damage_player(player, self.damage) or hit
                self.mark = None
                self.ember_timer = 3.0
            elif self.mark is None and self.ember_timer <= 0:
                self.mark = (player.x, player.y)
                self.ember_timer = 1.0
        return hit

    def draw(self, screen, camera):
        if self.mark:
            pygame.draw.circle(screen, (255, 125, 70),
                               (int(self.mark[0]-camera.x), int(self.mark[1]-camera.y)), 45, 2)
        if self.variant not in ('skeleton', 'knight', 'spirit', 'demon', 'angel'):
            super().draw(screen, camera)
            return

        x, y = int(self.x-camera.x), int(self.y-camera.y)
        if self.action == 'windup':
            if self.species == 'boar':
                end = (int(x+math.cos(self.angle)*160), int(y+math.sin(self.angle)*160))
                pygame.draw.line(screen, (255, 150, 100), (x, y), end, 4)
            else:
                target = (int(self.target[0]-camera.x), int(self.target[1]-camera.y))
                pygame.draw.circle(screen, (255, 135, 110), target, 65, 2)
        pygame.draw.ellipse(screen, (32, 55, 39), (x-24, y-8, 48, 16))
        bob = int(abs(math.sin(self.walk_phase))*4) if self.is_moving else 0
        y -= bob
        color = (255, 180, 160) if self.hurt_timer > 0 else self.color
        dark = (45, 48, 58)

        if self.variant == 'skeleton':
            for side in (-1, 1):
                pygame.draw.line(screen, color, (x+side*5, y-18), (x+side*10, y-3), 4)
                pygame.draw.line(screen, color, (x+side*7, y-31), (x+side*17, y-19), 4)
                pygame.draw.line(screen, color, (x+side*17, y-19), (x+side*20, y-10), 3)
            pygame.draw.line(screen, color, (x, y-32), (x, y-13), 4)
            for height in (-28, -23, -18):
                pygame.draw.line(screen, color, (x-9, y+height), (x+9, y+height), 3)
            pygame.draw.circle(screen, color, (x, y-41), 12)
            pygame.draw.rect(screen, color, (x-7, y-35, 14, 7))
            for side in (-1, 1):
                pygame.draw.circle(screen, dark, (x+side*5, y-42), 3)
            pygame.draw.line(screen, dark, (x-5, y-31), (x+5, y-31), 1)
        elif self.variant == 'knight':
            for side in (-1, 1):
                pygame.draw.line(screen, dark, (x+side*8, y-15), (x+side*10, y-2), 7)
            pygame.draw.polygon(screen, color, [(x-17, y-32), (x+17, y-32), (x+13, y-12), (x, y-7), (x-13, y-12)])
            pygame.draw.circle(screen, color, (x, y-40), 12)
            pygame.draw.rect(screen, dark, (x-10, y-42, 20, 5))
            pygame.draw.line(screen, (210, 225, 230), (x, y-49), (x, y-34), 2)
            pygame.draw.polygon(screen, (100, 125, 155), [(x-25, y-30), (x-12, y-32), (x-12, y-10), (x-19, y-5), (x-26, y-14)])
            pygame.draw.line(screen, (225, 230, 220), (x+20, y-45), (x+20, y-10), 3)
            pygame.draw.line(screen, dark, (x+15, y-16), (x+25, y-16), 3)
        elif self.variant == 'spirit':
            pygame.draw.polygon(screen, color, [(x-15, y-34), (x+15, y-34), (x+15, y-8), (x+8, y-14), (x, y-6), (x-8, y-14), (x-15, y-8)])
            pygame.draw.circle(screen, color, (x, y-35), 15)
            for side in (-1, 1):
                pygame.draw.ellipse(screen, (55, 85, 120), (x+side*6-2, y-38, 4, 7))
            pygame.draw.ellipse(screen, (225, 245, 255), (x-9, y-46, 9, 4))
        elif self.variant == 'demon':
            pygame.draw.polygon(screen, (125, 55, 75), [(x-13, y-29), (x-29, y-38), (x-24, y-16), (x-14, y-20)])
            pygame.draw.polygon(screen, (125, 55, 75), [(x+13, y-29), (x+29, y-38), (x+24, y-16), (x+14, y-20)])
            pygame.draw.line(screen, color, (x+12, y-12), (x+25, y-5), 3)
            pygame.draw.polygon(screen, color, [(x+25, y-5), (x+30, y-10), (x+30, y-2)])
            pygame.draw.ellipse(screen, color, (x-14, y-34, 28, 27))
            pygame.draw.circle(screen, color, (x, y-38), 12)
            for side in (-1, 1):
                pygame.draw.polygon(screen, (235, 205, 165), [(x+side*5, y-46), (x+side*14, y-54), (x+side*12, y-40)])
                pygame.draw.circle(screen, (255, 225, 95), (x+side*5, y-39), 2)
        else:
            for side in (-1, 1):
                pygame.draw.polygon(screen, (235, 240, 235), [(x+side*8, y-32), (x+side*31, y-45), (x+side*26, y-23), (x+side*13, y-17)])
                pygame.draw.line(screen, (190, 205, 210), (x+side*13, y-26), (x+side*26, y-37), 2)
            pygame.draw.polygon(screen, color, [(x-9, y-31), (x+9, y-31), (x+16, y-7), (x-16, y-7)])
            pygame.draw.circle(screen, color, (x, y-39), 10)
            pygame.draw.ellipse(screen, (255, 235, 125), (x-13, y-57, 26, 8), 2)
            for side in (-1, 1):
                pygame.draw.circle(screen, (100, 90, 75), (x+side*4, y-39), 2)
        if self.action == 'guard':
            pygame.draw.ellipse(screen, (190, 225, 245), (x-27, y+bob-44, 54, 45), 3)
