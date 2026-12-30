import math
import pygame


def draw_weapon(screen, center, key, angle=0, scale=1.0):
    x, y = center
    dx, dy = math.cos(angle), math.sin(angle)
    nx, ny = -dy, dx
    def point(along, side=0):
        return (round(x + (dx*along + nx*side)*scale), round(y + (dy*along + ny*side)*scale))
    def line(color, a, b, width):
        pygame.draw.line(screen, color, point(*a), point(*b), max(1, round(width*scale)))
    def poly(color, coords):
        pygame.draw.polygon(screen, color, [point(*p) for p in coords])
    if key == 'shield':
        poly((65, 76, 105), [(-12,-14),(8,-16),(22,0),(8,16),(-12,14)])
        pygame.draw.lines(screen, (220, 210, 160), True, [point(*p) for p in [(-12,-14),(8,-16),(22,0),(8,16),(-12,14)]], max(1, round(2*scale)))
        line((220, 220, 210), (0,-8), (0,8), 2)
        line((220, 220, 210), (-6,0), (8,0), 2)
    elif key == 'bow':
        pygame.draw.lines(screen, (155, 103, 58), False, [point(-8,-19),point(8,-12),point(14,0),point(8,12),point(-8,19)], max(1,round(3*scale)))
        line((235,225,190), (-8,-19), (-8,19), 1)
        line((235,225,180), (-12,0), (22,0), 2)
    else:
        length = {'sword': 30, 'katana': 34, 'spear': 44, 'hammer': 26, 'rapier': 38}.get(key, 30)
        line((95, 64, 49), (-15,0), (5,0), 4)
        if key == 'hammer':
            line((139, 113, 80), (-12,0), (length,0), 5)
            poly((164, 177, 184), [(length-6,-12),(length+7,-12),(length+7,12),(length-6,12)])
            line((235, 235, 210), (length+4,-9), (length+4,9), 2)
        elif key == 'spear':
            line((145, 102, 62), (-15,0), (length-10,0), 4)
            poly((190, 225, 225), [(length-12,-5),(length,0),(length-12,5)])
        else:
            width = 2 if key == 'rapier' else 5
            poly((194, 216, 231), [(3,-width),(length-6,-width),(length,0),(length-6,width),(3,width)])
            line((250, 248, 225), (5,-1), (length-7,-1), 1)
            line((220, 183, 104), (2,-9), (2,9), 3)
