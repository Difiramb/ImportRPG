import math
import pygame


def draw_skeleton(screen, x, y, phase, moving, state, attack_anim, hurt):
    scale = 3
    surf = pygame.Surface((72 * scale, 92 * scale), pygame.SRCALPHA)

    def pt(p):
        return tuple(round(v * scale) for v in p)

    def line(color, a, b, width):
        pygame.draw.line(surf, color, pt(a), pt(b), round(width * scale))
        pygame.draw.circle(surf, color, pt(a), round(width * scale / 2))
        pygame.draw.circle(surf, color, pt(b), round(width * scale / 2))

    def ellipse(color, rect):
        pygame.draw.ellipse(surf, color, tuple(round(v * scale) for v in rect))

    def poly(color, points):
        pygame.draw.polygon(surf, color, [pt(p) for p in points])

    swing = math.sin(phase * 1.6) if moving else math.sin(pygame.time.get_ticks() * .004) * .12
    bob = abs(swing) * 2 if moving else math.sin(pygame.time.get_ticks() * .003) * .7
    lean = -4 if state == 'charge' else 2 if attack_anim else 0
    bone = (245, 224, 191) if not hurt else (255, 159, 146)
    shadow = (143, 125, 118)
    dark = (46, 43, 54)
    ellipse((20, 20, 27, 95), (12, 78, 48, 10))
    poly((49, 47, 65), [(23+lean, 41-bob), (48+lean, 41-bob), (52, 73), (38, 69), (23, 75), (19, 68)])
    for side in (-1, 1):
        hip = (36 + side*7, 62-bob)
        knee = (36 + side*9 + swing*side*5, 72-bob)
        foot = (36 + side*10 + swing*side*8, 82)
        line(shadow, hip, knee, 7)
        line(bone, hip, knee, 4)
        line(shadow, knee, foot, 6)
        line(bone, knee, foot, 3.5)
        ellipse((83, 72, 77), (foot[0]-5, foot[1]-3, 11, 5))
    poly((84, 84, 102), [(22+lean, 35-bob), (50+lean, 35-bob), (45+lean, 60-bob), (27+lean, 60-bob)])
    line(shadow, (36+lean, 38-bob), (36+lean, 62-bob), 7)
    for yy in (41, 47, 53):
        line(bone, (25+lean, yy-bob), (47+lean, yy-bob), 3)
    for side in (-1, 1):
        shoulder = (36+lean+side*15, 38-bob)
        if state == 'guard':
            elbow = (36+side*12, 47-bob)
            hand = (36+side*5, 40-bob)
        elif state == 'charge':
            elbow = (36+lean+side*20, 45-bob)
            hand = (36+lean+side*15, 28-bob)
        elif attack_anim > 0:
            elbow = (36+lean+side*21, 35-bob)
            hand = (36+lean+side*28, 30-bob)
        else:
            elbow = (36+lean+side*20, 51-bob + swing*side*3)
            hand = (36+lean+side*21, 61-bob + swing*side*6)
        line(shadow, shoulder, elbow, 7)
        line(bone, shoulder, elbow, 4)
        line(shadow, elbow, hand, 6)
        line(bone, elbow, hand, 3.5)
        ellipse(bone, (hand[0]-4, hand[1]-4, 8, 8))
    ellipse((34, 33, 43), (19+lean, 8-bob, 34, 33))
    ellipse(shadow, (20+lean, 8-bob, 32, 30))
    ellipse(bone, (21+lean, 7-bob, 30, 28))
    poly(bone, [(25+lean, 28-bob), (47+lean, 28-bob), (44+lean, 38-bob), (28+lean, 38-bob)])
    for xx in (27, 41):
        ellipse(dark, (xx+lean-4, 20-bob, 8, 7))
        ellipse((120, 220, 235), (xx+lean-1, 22-bob, 2, 2))
    poly(shadow, [(36+lean, 25-bob), (33+lean, 30-bob), (39+lean, 30-bob)])
    line(shadow, (29+lean, 34-bob), (43+lean, 34-bob), 1)
    for xx in (32, 36, 40):
        line(shadow, (xx+lean, 32-bob), (xx+lean, 36-bob), 1)
    image = pygame.transform.smoothscale(surf, (72, 92))
    screen.blit(image, (int(x-36), int(y-84)))
