#!/usr/bin/env python3
"""Corgi astronaut slurping ramen in zero gravity - pure stdlib PNG."""
import math, os, struct, zlib

S = 2                 # supersampling
W = H = 1024
CW, CH = W * S, H * S
buf = bytearray(CW * CH * 3)

def C(hexs):
    return tuple(int(hexs[i:i+2], 16) for i in (0, 2, 4))

CLIP = None  # (cx, cy, r) in output coords

def blend(px, py, col, a=1.0):
    if CLIP is not None:
        cx, cy, r = CLIP
        if (px / S - cx) ** 2 + (py / S - cy) ** 2 > r * r:
            return
    if 0 <= px < CW and 0 <= py < CH:
        i = (py * CW + px) * 3
        if a >= 0.999:
            buf[i:i+3] = bytes(col)
        else:
            buf[i]   = int(buf[i]   * (1-a) + col[0] * a)
            buf[i+1] = int(buf[i+1] * (1-a) + col[1] * a)
            buf[i+2] = int(buf[i+2] * (1-a) + col[2] * a)

def span(y, x0, x1, col, a=1.0):
    if CLIP is not None:
        cx, cy, r = CLIP
        dy = y - cy
        if abs(dy) > r: return
        dx = math.sqrt(r * r - dy * dy)
        x0 = max(x0, cx - dx); x1 = min(x1, cx + dx)
    y = int(round(y * S)); x0 = int(round(x0 * S)); x1 = int(round(x1 * S))
    if y < 0 or y >= CH: return
    x0 = max(0, x0); x1 = min(CW - 1, x1)
    if x1 < x0: return
    if a >= 0.999:
        i = (y * CW + x0) * 3
        buf[i:i + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)
    else:
        for x in range(x0, x1 + 1):
            blend(x, y, col, a)

def rect(x0, y0, x1, y1, col, a=1.0):
    for yy in range(int(y0 * S), int(y1 * S)):
        span(yy / S, x0, x1, col, a)

def ellipse(cx, cy, rx, ry, col, a=1.0, rot=0.0):
    if abs(rot) < 1e-6:
        for yy in range(int((cy - ry) * S), int((cy + ry) * S) + 1):
            y = yy / S
            t = (y - cy) / ry
            if abs(t) > 1: continue
            dx = rx * math.sqrt(1 - t * t)
            span(y, cx - dx, cx + dx, col, a)
    else:
        cr, sr = math.cos(rot), math.sin(rot)
        R = max(rx, ry)
        for yy in range(int((cy - R) * S), int((cy + R) * S) + 1):
            y = yy / S
            for xx in range(int((cx - R) * S), int((cx + R) * S) + 1):
                x = xx / S
                u = (x - cx) * cr + (y - cy) * sr
                v = -(x - cx) * sr + (y - cy) * cr
                if (u / rx) ** 2 + (v / ry) ** 2 <= 1:
                    blend(xx, yy, col, a)

def ring(cx, cy, rx, ry, wdt, col, a=1.0, a0=0.0, a1=2 * math.pi):
    steps = max(60, int(max(rx, ry) * 3))
    for i in range(steps + 1):
        t = a0 + (a1 - a0) * i / steps
        ellipse(cx + rx * math.cos(t), cy + ry * math.sin(t), wdt/2, wdt/2, col, a)

def poly(pts, col, a=1.0):
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys) * S), int(max(ys) * S) + 1):
        y = yy / S; xs = []
        n = len(pts)
        for i in range(n):
            x0, y0 = pts[i]; x1, y1 = pts[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(y, xs[i], xs[i+1], col, a)

def line(x0, y0, x1, y1, wdt, col, a=1.0):
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy) or 1
    nx, ny = -dy / L * wdt / 2, dx / L * wdt / 2
    poly([(x0+nx, y0+ny), (x1+nx, y1+ny), (x1-nx, y1-ny), (x0-nx, y0-ny)], col, a)
    ellipse(x0, y0, wdt/2, wdt/2, col, a)
    ellipse(x1, y1, wdt/2, wdt/2, col, a)

def curve(pts, wdt, col, a=1.0):
    for i in range(len(pts) - 1):
        line(pts[i][0], pts[i][1], pts[i+1][0], pts[i+1][1], wdt, col, a)

def bez(p0, p1, p2, p3, n=40):
    out = []
    for i in range(n + 1):
        t = i / n; u = 1 - t
        out.append((u**3*p0[0] + 3*u*u*t*p1[0] + 3*u*t*t*p2[0] + t**3*p3[0],
                    u**3*p0[1] + 3*u*u*t*p1[1] + 3*u*t*t*p2[1] + t**3*p3[1]))
    return out

def star(cx, cy, r, col, a=1.0):
    poly([(cx, cy-r), (cx+r*0.22, cy-r*0.22), (cx+r, cy), (cx+r*0.22, cy+r*0.22),
          (cx, cy+r), (cx-r*0.22, cy+r*0.22), (cx-r, cy), (cx-r*0.22, cy-r*0.22)], col, a)

# palette
NAVY, NAVY2 = C("0b1030"), C("1b2450")
CREAM, WHITE = C("fff6e8"), C("ffffff")
ORANGE, ORANGE_D, TAN = C("e8913a"), C("c96a1e"), C("f7c873")
PINK, RED, TEAL = C("ffb3c1"), C("e63946"), C("2ec4b6")
BLUE, GREEN = C("2a7fd4"), C("43b581")
GREY, GREY_D, INK = C("c9d2e0"), C("5a6a86"), C("2b2118")
GOLD, NOODLE = C("ffd166"), C("ffe29a")

def background():
    for y in range(H):
        t = y / H
        col = tuple(int(NAVY[i] + (NAVY2[i] - NAVY[i]) * t) for i in range(3))
        rect(0, y, W, y + 1, col)
    # nebula washes
    ellipse(180, 150, 300, 150, C("3a2a6e"), 0.35, -0.4)
    ellipse(880, 860, 340, 180, C("14406e"), 0.35, 0.3)
    ellipse(760, 120, 240, 120, C("5e2a5e"), 0.25, 0.2)
    # stars (deterministic pseudo-random)
    seed = 1234567
    for _ in range(260):
        seed = (seed * 1103515245 + 12345) % (2**31)
        x = seed % W
        seed = (seed * 1103515245 + 12345) % (2**31)
        y = seed % H
        r = 1 + (seed % 3)
        ellipse(x, y, r, r, WHITE, 0.35 + (seed % 60) / 100)
    for (x, y, r) in [(90,90,14),(940,80,11),(120,880,12),(950,940,15),(60,520,9)]:
        star(x, y, r, GOLD, 0.9)

def window_earth():
    global CLIP
    cx, cy, R = 735, 335, 265
    # cabin wall panel behind window
    ellipse(cx, cy, R + 58, R + 58, C("39466b"))
    CLIP = (cx, cy, R)
    # space inside
    ellipse(cx, cy, R, R, C("070d2b"))
    seed = 987654
    for _ in range(90):
        seed = (seed * 1103515245 + 12345) % (2**31); ang = (seed % 628) / 100
        seed = (seed * 1103515245 + 12345) % (2**31); rad = (seed % 100) / 100 * (R - 12)
        x, y = cx + rad * math.cos(ang), cy + rad * math.sin(ang)
        if y < cy + 40:
            ellipse(x, y, 2, 2, WHITE, 0.85)
    # Earth: big sphere low in window, clipped by drawing then re-ring
    ex, ey, er = cx - 10, cy + 330, 330
    ellipse(ex, ey, er, er, BLUE)
    # continents (only upper limb visible)
    ellipse(ex - 165, ey - 225, 82, 42, GREEN, 1, -0.35)
    ellipse(ex + 35, ey - 282, 98, 46, GREEN, 1, 0.18)
    ellipse(ex + 215, ey - 185, 64, 38, C("7ac74f"), 1, 0.5)
    ellipse(ex - 45, ey - 200, 50, 28, C("7ac74f"), 1, -0.2)
    ellipse(ex + 130, ey - 225, 42, 24, C("e8d28a"), 1, 0.3)
    # clouds
    for (x, y, rx, ry, rot) in [(ex-180,ey-270,90,20,-0.3),(ex+20,ey-300,120,22,0.1),
                                (ex+180,ey-240,85,18,0.4),(ex-60,ey-225,70,15,-0.1),
                                (ex+110,ey-205,60,14,0.2)]:
        ellipse(x, y, rx, ry, WHITE, 0.85, rot)
    # atmosphere glow + terminator shade
    ring(ex, ey, er - 4, er - 4, 14, C("8fd8ff"), 0.55, math.pi * 1.05, math.pi * 1.95)
    ellipse(cx + R - 60, cy + 90, 130, 210, C("050818"), 0.22, 0.4)
    # glass shine (still clipped)
    curve(bez((cx-190, cy-150), (cx-120, cy-230), (cx+10, cy-245), (cx+90, cy-205)), 16, WHITE, 0.16)
    curve(bez((cx-205, cy-90), (cx-165, cy-150), (cx-110, cy-185), (cx-55, cy-195)), 9, WHITE, 0.12)
    CLIP = None
    ring(cx, cy, R + 46, R + 46, 26, GREY)
    ring(cx, cy, R + 30, R + 30, 9, GREY_D)
    ring(cx, cy, R + 4, R + 4, 8, C("8fa3c4"))
    # rivets
    for i in range(12):
        t = i * math.pi / 6
        x, y = cx + (R + 46) * math.cos(t), cy + (R + 46) * math.sin(t)
        ellipse(x, y, 9, 9, GREY_D); ellipse(x - 3, y - 3, 3.5, 3.5, WHITE, 0.8)

def corgi():
    # tail + back leg behind body
    ellipse(205, 660, 52, 40, ORANGE, 1, -0.6)
    ellipse(185, 645, 30, 24, CREAM, 1, -0.6)
    # backpack behind body
    poly([(205, 545), (285, 520), (300, 705), (218, 725)], C("9fb2cc"))
    poly([(205, 545), (240, 533), (250, 715), (218, 725)], C("7e93b5"))
    ellipse(238, 590, 15, 15, TEAL); ellipse(244, 645, 12, 12, GOLD)
    line(255, 520, 235, 455, 7, GREY_D); ellipse(233, 448, 11, 11, RED)
    # body in puffy suit, tilted floating
    ellipse(390, 640, 185, 150, WHITE, 1, -0.28)
    ellipse(390, 640, 185, 150, C("dbe6f5"), 0.0)
    ring(390, 640, 178, 143, 7, GREY, 0.7)
    # suit shading + seams
    ellipse(320, 715, 120, 62, C("d7e3f2"), 0.75, -0.28)
    curve(bez((255, 575), (340, 640), (430, 680), (540, 650)), 6, GREY, 0.8)
    # legs: short suit legs kicking
    line(300, 740, 235, 830, 74, WHITE); ellipse(228, 842, 46, 34, RED, 1, -0.5)
    line(470, 750, 520, 845, 74, WHITE); ellipse(528, 858, 46, 34, RED, 1, 0.4)
    curve(bez((228, 772), (262, 792), (292, 790), (312, 768)), 7, GREY, 0.9)
    curve(bez((462, 782), (496, 802), (528, 798), (546, 774)), 7, GREY, 0.9)
    # chest control panel
    poly([(400, 585), (505, 610), (490, 700), (385, 675)], C("33415e"))
    poly([(408, 596), (496, 618), (484, 688), (394, 668)], C("eaf2ff"))
    for (x, y, col) in [(430,625,RED),(462,633,TEAL),(430,655,GOLD),(462,663,GREEN)]:
        ellipse(x, y, 13, 13, col); ellipse(x-4, y-4, 4, 4, WHITE, 0.85)
    # mission patch
    ellipse(315, 640, 34, 34, TEAL); ellipse(315, 640, 27, 27, NAVY)
    star(315, 635, 15, GOLD)
    ellipse(315, 655, 16, 7, BLUE)
    # left arm waving / balancing
    curve(bez((270, 600), (185, 560), (150, 480), (175, 410)), 66, WHITE)
    curve(bez((270, 600), (185, 560), (150, 480), (175, 410)), 66, WHITE)
    ellipse(178, 398, 42, 42, ORANGE)
    for dx in (-24, 0, 24):
        ellipse(178 + dx, 362, 15, 22, ORANGE)
        ellipse(178 + dx, 358, 8, 12, PINK)
    ellipse(178, 405, 20, 16, PINK)
    # right arm reaching to chopsticks
    curve(bez((520, 600), (600, 575), (645, 540), (675, 500)), 64, WHITE)
    ellipse(682, 492, 40, 40, ORANGE)
    # ears
    poly([(255, 300), (235, 150), (345, 215)], ORANGE)
    poly([(268, 272), (258, 185), (322, 228)], PINK)
    poly([(475, 215), (575, 140), (555, 300)], ORANGE)
    poly([(492, 228), (545, 182), (535, 272)], PINK)
    # head
    ellipse(405, 365, 175, 155, ORANGE, 1, -0.06)
    ellipse(405, 425, 128, 98, CREAM, 1, -0.06)      # muzzle/cheeks
    ellipse(405, 300, 62, 78, CREAM, 0.95)           # forehead blaze
    ellipse(285, 430, 52, 40, TAN, 0.8, 0.4)
    ellipse(525, 430, 52, 40, TAN, 0.8, -0.4)
    # blush
    ellipse(282, 452, 30, 17, PINK, 0.75, 0.3)
    ellipse(528, 452, 30, 17, PINK, 0.75, -0.3)
    # happy closed-ish shiny eyes looking toward noodles (right)
    ellipse(330, 365, 27, 34, INK); ellipse(480, 365, 27, 34, INK)
    ellipse(340, 352, 10, 13, WHITE); ellipse(490, 352, 10, 13, WHITE)
    ellipse(322, 378, 5, 6, WHITE, 0.9); ellipse(472, 378, 5, 6, WHITE, 0.9)
    curve(bez((300, 318), (332, 300), (360, 302), (370, 318)), 9, ORANGE_D)
    curve(bez((448, 318), (466, 300), (498, 300), (514, 316)), 9, ORANGE_D)
    # nose + cheerful open slurping mouth (smile, tongue out)
    ellipse(405, 435, 34, 24, INK)
    ellipse(393, 426, 11, 7, WHITE, 0.75, -0.4)
    curve(bez((405, 458), (405, 472), (388, 484), (362, 480)), 8, INK)
    curve(bez((405, 458), (408, 472), (428, 486), (452, 478)), 8, INK)
    ellipse(410, 498, 40, 30, C("7a2e2e"))           # open mouth
    ellipse(410, 511, 27, 16, PINK)                  # tongue
    ellipse(410, 481, 34, 10, WHITE)                 # teeth strip
    # helmet bubble over head (ears inside)
    ellipse(405, 345, 238, 228, C("bfe6ff"), 0.06)
    ring(405, 345, 238, 228, 10, C("bfe6ff"), 0.85)
    curve(bez((230, 240), (275, 158), (375, 122), (460, 136)), 15, WHITE, 0.4)
    curve(bez((215, 320), (222, 245), (260, 190), (310, 162)), 8, WHITE, 0.3)
    # helmet collar: slim rounded band under chin
    ellipse(405, 570, 150, 32, GREY)
    ellipse(405, 561, 150, 28, C("e8eef8"))
    ellipse(405, 566, 24, 13, RED)
    ellipse(305, 566, 10, 10, GREY_D); ellipse(505, 566, 10, 10, GREY_D)

def ramen():
    # floating cup, tilted, front right of corgi
    cx, cy = 745, 690
    # noodle mound first (behind rim front)
    ellipse(cx, cy - 78, 118, 46, NOODLE)
    for i in range(9):
        x = cx - 95 + i * 24
        curve(bez((x, cy-95), (x+18, cy-125), (x+34, cy-80), (x+16, cy-62)), 9, GOLD)
    # egg + narutomaki + onions on top
    ellipse(cx - 62, cy - 92, 34, 25, WHITE, 1, -0.3)
    ellipse(cx - 62, cy - 92, 17, 14, C("ff9f1c"))
    ellipse(cx + 58, cy - 88, 27, 27, WHITE)
    ring(cx + 58, cy - 88, 15, 15, 8, PINK)
    ring(cx + 58, cy - 88, 6, 6, 6, RED)
    for (x, y) in [(cx-15,cy-108),(cx+22,cy-100),(cx-88,cy-70),(cx+92,cy-66)]:
        ring(x, y, 9, 9, 6, GREEN)
    # cup body trapezoid
    poly([(cx-128, cy-70), (cx+128, cy-70), (cx+92, cy+128), (cx-92, cy+128)], RED)
    poly([(cx-128, cy-70), (cx-40, cy-70), (cx-58, cy+128), (cx-92, cy+128)], C("c1273a"))
    poly([(cx-118, cy-28), (cx+118, cy-28), (cx+108, cy+28), (cx-108, cy+28)], CREAM)
    ellipse(cx, cy, 44, 34, GOLD)
    star(cx, cy, 24, RED)
    # rim, then broth + toppings redrawn on top so they read
    ring(cx, cy - 70, 128, 34, 13, CREAM)
    ellipse(cx, cy - 72, 112, 25, C("f4a259"))
    ellipse(cx - 58, cy - 82, 32, 22, WHITE, 1, -0.3)
    ellipse(cx - 58, cy - 82, 16, 13, C("ff9f1c"))
    ellipse(cx + 52, cy - 80, 25, 25, WHITE)
    ring(cx + 52, cy - 80, 14, 14, 8, PINK)
    ring(cx + 52, cy - 80, 5, 5, 6, RED)
    for (x, y) in [(cx-8,cy-92),(cx+24,cy-70),(cx-95,cy-66)]:
        ring(x, y, 9, 9, 6, GREEN)
    for i in range(7):
        x = cx - 84 + i * 27
        curve(bez((x, cy-78), (x+14, cy-98), (x+28, cy-72), (x+12, cy-60)), 7, NOODLE)
    # lifted noodles: sagging wavy strands from cup up to mouth (zero-g comedy)
    for k in range(7):
        off = k * 12 - 36
        sag = 26 + (k % 3) * 22
        pts = bez((cx+30+off, cy-85), (cx-70+off, cy-250), (565+off, 505+sag), (452, 498), 44)
        curve(pts, 8, NOODLE)
        curve(pts, 3, GOLD)
    # one heroic strand loops over the nose into the mouth
    curve(bez((452, 498), (478, 430), (440, 398), (408, 452)), 9, NOODLE)
    curve(bez((408, 452), (398, 478), (420, 492), (448, 500)), 9, NOODLE)
    ellipse(405, 448, 10, 8, GOLD)  # noodle blob on nose tip
    # chopsticks ON TOP, from paw grip down into the cup
    line(660, 470, 800, 612, 14, C("8a5a2b"))
    line(690, 452, 838, 596, 14, C("b07a3f"))
    ellipse(682, 492, 38, 38, ORANGE)          # paw gripping sticks
    for dx, dy in [(-26,-16),(0,-26),(26,-14)]:
        ellipse(682+dx, 492+dy, 14, 14, ORANGE)
    ellipse(682, 500, 17, 13, PINK)
    # broth droplets floating
    for (x, y, r) in [(620,430,13),(655,380,9),(585,355,8),(860,520,12),
                      (900,610,9),(640,760,11),(575,690,8),(880,760,10)]:
        ellipse(x, y, r, r*1.25, C("ffb703"), 0.92)
        ellipse(x-r*0.35, y-r*0.4, r*0.32, r*0.32, WHITE, 0.9)
    # stray noodle loops in zero-g
    curve(bez((150, 250), (220, 205), (275, 260), (215, 300)), 8, NOODLE)
    curve(bez((880, 150), (935, 190), (900, 250), (845, 215)), 8, NOODLE)
    # floating spoon + seasoning packet
    line(150, 760, 215, 700, 11, GREY)
    ellipse(228, 688, 30, 20, GREY, 1, -0.7)
    ellipse(228, 688, 20, 12, C("e8eef8"), 1, -0.7)
    poly([(858, 838), (938, 815), (952, 885), (872, 908)], TEAL)
    star(905, 862, 20, GOLD)
    # steam curls + happy sparkles
    for x0 in (cx - 70, cx, cx + 70):
        curve(bez((x0, cy-130), (x0-22, cy-175), (x0+24, cy-205), (x0, cy-245)), 8, WHITE, 0.35)
    for (x, y, r) in [(150,150,13),(625,205,11),(95,640,11),(930,420,12)]:
        star(x, y, r, GOLD, 0.95)

FONT = {
 'Z': ["11111","00010","00100","01000","10000","10000","11111"],
 'E': ["11111","10000","10000","11110","10000","10000","11111"],
 'R': ["11110","10001","10001","11110","10100","10010","10001"],
 'O': ["01110","10001","10001","10001","10001","10001","01110"],
 'G': ["01110","10001","10000","10111","10001","10001","01111"],
 'A': ["01110","10001","10001","11111","10001","10001","10001"],
 'M': ["10001","11011","10101","10101","10001","10001","10001"],
 'N': ["10001","11001","10101","10011","10001","10001","10001"],
 '-': ["00000","00000","00000","01110","00000","00000","00000"],
 ' ': ["00000"] * 7,
}
def text(x, y, s, scale, col):
    for ch in s:
        glyph = FONT.get(ch, FONT[' '])
        for r, row in enumerate(glyph):
            for c, bit in enumerate(row):
                if bit == '1':
                    rect(x + c*scale, y + r*scale, x + (c+1)*scale, y + (r+1)*scale, col)
        x += 6 * scale

def sign():
    poly([(36, 36), (330, 24), (338, 92), (44, 104)], C("22304f"))
    poly([(44, 44), (322, 33), (328, 84), (50, 95)], C("2e4470"))
    text(66, 48, "ZERO-G RAMEN", 4, GOLD)
    ellipse(52, 58, 6, 6, RED); ellipse(318, 52, 6, 6, TEAL)

def foreground():
    # cabin floor / panel strip at bottom
    poly([(0, 955), (1024, 925), (1024, 1024), (0, 1024)], C("2c3757"))
    line(0, 955, 1024, 925, 6, GREY_D)
    for x in range(70, 1024, 150):
        ellipse(x, 982, 8, 8, GREY_D)
    # warm glow behind corgi
    ellipse(405, 520, 330, 330, GOLD, 0.0)

def main():
    background()
    window_earth()
    for rr, aa in [(360, 0.04), (300, 0.05), (240, 0.06)]:
        ellipse(400, 540, rr, rr, GOLD, aa)   # warm cabin glow, soft edge
    sign()
    corgi()
    ramen()
    foreground()
    # downsample 2x2
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        r0 = (2*y) * CW * 3; r1 = (2*y + 1) * CW * 3
        for x in range(W):
            i0 = r0 + 6*x; i1 = r1 + 6*x
            raw.append((buf[i0] + buf[i0+3] + buf[i1] + buf[i1+3]) // 4)
            raw.append((buf[i0+1] + buf[i0+4] + buf[i1+1] + buf[i1+4]) // 4)
            raw.append((buf[i0+2] + buf[i0+5] + buf[i1+2] + buf[i1+5]) // 4)
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    out = os.environ.get("OUTPUT_PATH", "/output/entry.png")
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "wb") as f:
        f.write(png)
    print(out, len(png))

if __name__ == "__main__":
    main()
