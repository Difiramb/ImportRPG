import math
import pygame


def draw_skill_icon(screen, rect, key, color):
    icon = pygame.Surface((64, 64), pygame.SRCALPHA)
    pygame.draw.rect(icon, (24, 25, 36), (1, 1, 62, 62), border_radius=8)
    pygame.draw.circle(icon, (*color, 45), (32, 30), 25)
    pygame.draw.circle(icon, (*color, 110), (32, 30), 22, 1)
    white = (245, 245, 225)
    if key == 'arc':
        pygame.draw.arc(icon, color, (10, 9, 44, 44), -1.1, 1.2, 5)
        pygame.draw.line(icon, white, (17, 42), (45, 17), 3)
    elif key == 'cross':
        pygame.draw.polygon(icon, color, [(35, 6), (20, 31), (30, 30), (25, 52), (46, 24), (35, 25)])
        pygame.draw.line(icon, white, (33, 10), (25, 25), 2)
    elif key == 'dash':
        pygame.draw.polygon(icon, color, [(46, 13), (52, 33), (38, 28), (20, 47), (15, 42), (32, 22), (27, 15)])
        pygame.draw.line(icon, white, (9, 48), (22, 35), 2)
    elif key == 'spin':
        for angle in (0, 2.1, 4.2):
            p = [(32 + math.cos(angle + i * .12) * (5 + i), 30 + math.sin(angle + i * .12) * (5 + i)) for i in range(20)]
            pygame.draw.lines(icon, color, False, p, 4)
    elif key == 'bolt':
        pygame.draw.lines(icon, color, False, [(8, 40), (21, 25), (27, 32), (38, 14), (43, 22), (54, 12)], 4)
        for pos in [(8, 40), (27, 32), (54, 12)]:
            pygame.draw.circle(icon, white, pos, 3)
    elif key == 'pulse':
        for radius in (8, 15, 23):
            pygame.draw.circle(icon, color, (32, 30), radius, 3)
        pygame.draw.circle(icon, white, (32, 30), 4)
    elif key == 'frost':
        for angle in (0, math.pi / 3, 2 * math.pi / 3):
            dx, dy = math.cos(angle) * 22, math.sin(angle) * 22
            pygame.draw.line(icon, color, (32 - dx, 30 - dy), (32 + dx, 30 + dy), 4)
        pygame.draw.circle(icon, white, (32, 30), 5)
    elif key == 'pierce':
        pygame.draw.line(icon, color, (13, 49), (48, 14), 5)
        pygame.draw.polygon(icon, white, [(53, 8), (46, 27), (38, 19)])
        pygame.draw.line(icon, color, (12, 25), (24, 13), 2)
    elif key == 'siphon':
        pygame.draw.circle(icon, color, (25, 24), 10)
        pygame.draw.circle(icon, color, (39, 24), 10)
        pygame.draw.polygon(icon, color, [(15, 26), (49, 26), (32, 48)])
        pygame.draw.lines(icon, white, False, [(20, 30), (27, 30), (30, 23), (34, 37), (37, 30), (44, 30)], 2)
    elif key == 'gravity':
        for i in range(3):
            a = i * math.tau / 3
            x, y = 32 + math.cos(a) * 19, 30 + math.sin(a) * 19
            pygame.draw.line(icon, color, (x, y), (32, 30), 4)
            pygame.draw.circle(icon, white, (round(x), round(y)), 3)
        pygame.draw.circle(icon, color, (32, 30), 7)
    elif key == 'execute':
        pygame.draw.line(icon, color, (16, 14), (47, 45), 5)
        pygame.draw.line(icon, color, (48, 14), (17, 45), 5)
        pygame.draw.polygon(icon, white, [(32, 22), (40, 30), (32, 38), (24, 30)])
    elif key == 'ward':
        pygame.draw.polygon(icon, color, [(14, 11), (50, 11), (48, 35), (32, 51), (16, 35)])
        pygame.draw.polygon(icon, (37, 45, 40), [(20, 17), (44, 17), (42, 32), (32, 42), (22, 32)])
        pygame.draw.line(icon, white, (32, 19), (32, 38), 3)
    scaled = pygame.transform.smoothscale(icon, rect.size)
    screen.blit(scaled, rect)


def draw_upgrade_icon(screen, rect, kind):
    x, y = rect.center
    if kind == 'book':
        pygame.draw.polygon(screen, (225, 197, 137), [(x-22,y-17),(x-4,y-20),(x,y-16),(x+4,y-20),(x+22,y-17),(x+22,y+15),(x+4,y+12),(x,y+16),(x-4,y+12),(x-22,y+15)])
        pygame.draw.line(screen, (95, 65, 50), (x, y-15), (x, y+15), 2)
        for yy in (-9, -3, 3):
            pygame.draw.line(screen, (130, 95, 65), (x-18, y+yy), (x-5, y+yy-1), 1)
            pygame.draw.line(screen, (130, 95, 65), (x+5, y+yy-1), (x+18, y+yy), 1)
    else:
        pygame.draw.circle(screen, (255, 220, 100), (x, y-6), 15)
        pygame.draw.circle(screen, (255, 248, 190), (x-4, y-10), 5)
        pygame.draw.rect(screen, (180, 165, 130), (x-8, y+7, 16, 9), border_radius=2)
        pygame.draw.line(screen, (250, 235, 175), (x-6, y+19), (x+6, y+19), 3)
        for dx, dy in [(-22, -6), (22, -6), (0, -28)]:
            pygame.draw.circle(screen, (255, 225, 130), (x+dx, y+dy), 2)
