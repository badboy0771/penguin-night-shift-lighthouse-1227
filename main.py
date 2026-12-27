#!/usr/bin/env python3
"""Nightcap, Cocoa, One Flipper on the Lamp.

Pure-stdlib rasteriser: draws one 1024x1024 PNG of a sleepy penguin
keeping a tiny lighthouse lit for drowsy boats.
"""
import math, os, struct, zlib

W = 1024
S = 2
N = W * S
OUT = os.path.join(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"), "entry.png")

# --- palette -------------------------------------------------------------
INK    = (16, 22, 38)
SKY_T  = (8, 20, 48)
SKY_B  = (34, 66, 104)
SEA_T  = (16, 52, 82)
SEA_B  = (6, 26, 48)
CREAM  = (255, 243, 214)
LAMP   = (255, 205, 92)
BEAM   = (255, 214, 120)
RED    = (214, 58, 58)
RED_D  = (160, 34, 44)
WHITE  = (250, 248, 240)
SNOW   = (226, 238, 250)
ROCK   = (72, 86, 108)
ROCK_D = (46, 58, 80)
PENG   = (34, 44, 66)
PENG_D = (22, 30, 48)
BEAK   = (245, 158, 52)
CHEEK  = (244, 150, 150)
WOOD   = (140, 88, 52)
WOOD_D = (104, 62, 36)
TEAL   = (52, 150, 150)
COCOA  = (110, 66, 40)

buf = bytearray(N * N * 3)

def _span(y, x0, x1, col, alpha=255):
    if y < 0 or y >= N:
        return
    x0 = max(0, int(x0)); x1 = min(N - 1, int(x1))
    if x1 < x0:
        return
    i = (y * N + x0) * 3
    n = x1 - x0 + 1
    if alpha >= 255:
        buf[i:i + n * 3] = bytes(col) * n
    else:
        a = alpha / 255.0; b = 1.0 - a
        r, g, bl = col
        for k in range(i, i + n * 3, 3):
            buf[k] = int(buf[k] * b + r * a)
            buf[k + 1] = int(buf[k + 1] * b + g * a)
            buf[k + 2] = int(buf[k + 2] * b + bl * a)

def rect(x, y, w, h, col, alpha=255):
    for yy in range(int(y * S), int((y + h) * S)):
        _span(yy, x * S, (x + w) * S - 1, col, alpha)

def ellipse(cx, cy, rx, ry, col, alpha=255):
    cy2, ry2 = cy * S, ry * S
    for yy in range(int(cy2 - ry2), int(cy2 + ry2) + 1):
        t = (yy - cy2) / ry2
        if abs(t) > 1:
            continue
        dx = rx * S * math.sqrt(1 - t * t)
        _span(yy, cx * S - dx, cx * S + dx, col, alpha)

def circle(cx, cy, r, col, alpha=255):
    ellipse(cx, cy, r, r, col, alpha)

def poly(pts, col, alpha=255):
    p = [(x * S, y * S) for x, y in pts]
    ys = [q[1] for q in p]
    for yy in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        for i in range(len(p)):
            x1, y1 = p[i]; x2, y2 = p[(i + 1) % len(p)]
            if (y1 <= yy < y2) or (y2 <= yy < y1):
                xs.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(yy, xs[i], xs[i + 1], col, alpha)

def line(x1, y1, x2, y2, w, col, alpha=255):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * S / 2))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, col, alpha)

def polyline(pts, w, col, alpha=255, close=False):
    seq = list(pts) + ([pts[0]] if close else [])
    for a, b in zip(seq, seq[1:]):
        line(a[0], a[1], b[0], b[1], w, col, alpha)

def arc(cx, cy, r, a0, a1, w, col, alpha=255):
    steps = max(8, int(abs(a1 - a0) * r / 3))
    prev = None
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        pt = (cx + r * math.cos(a), cy + r * math.sin(a))
        if prev:
            line(prev[0], prev[1], pt[0], pt[1], w, col, alpha)
        prev = pt

def outlined_ellipse(cx, cy, rx, ry, col, ow=7):
    ellipse(cx, cy, rx + ow, ry + ow, INK)
    ellipse(cx, cy, rx, ry, col)

def outlined_poly(pts, col, ow=7):
    poly(pts, col)
    polyline(pts, ow, INK, close=True)

def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

def background():
    horizon = 664
    for y in range(horizon):
        rect(0, y, W, 1, lerp(SKY_T, SKY_B, y / horizon))
    for y in range(horizon, W):
        rect(0, y, W, 1, lerp(SEA_T, SEA_B, (y - horizon) / (W - horizon)))
    # deterministic stars
    seed = 1234567
    for _ in range(190):
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        x = seed % W
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        y = seed % 600
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        r = 1.6 + (seed % 3)
        circle(x, y, r, CREAM, 200)
        if seed % 9 == 0:
            line(x - 9, y, x + 9, y, 2.4, CREAM, 150)
            line(x, y - 9, x, y + 9, 2.4, CREAM, 150)
    # crescent moon, top right
    circle(906, 118, 58, CREAM)
    circle(936, 100, 50, lerp(SKY_T, SKY_B, 0.16))
    # distant headland silhouettes
    poly([(0, 664), (0, 612), (120, 580), (250, 622), (330, 664)], (18, 38, 66))
    poly([(760, 664), (880, 606), (1024, 630), (1024, 664)], (18, 38, 66))
    # sea sparkle dashes
    seed = 987654
    for _ in range(90):
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        x = seed % W
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        y = 690 + seed % 310
        ln = 14 + seed % 30
        line(x, y, x + ln, y, 3.2, (120, 180, 215), 90)

def beam_and_glow():
    # big warm beam sweeping down-right to the boats, drawn under them
    poly([(432, 292), (1024, 520), (1024, 856), (438, 380)], BEAM, 96)
    poly([(432, 306), (1024, 580), (1024, 796), (438, 368)], (255, 226, 150), 92)
    # reflection path on the water
    poly([(520, 700), (1024, 760), (1024, 900), (560, 860)], LAMP, 42)
    for i in range(16):
        y = 706 + i * 17
        x = 560 + (i * 53) % 380
        line(x, y, x + 46 + (i % 4) * 16, y, 5, LAMP, 110)
    # lamp halo
    for r, a in ((150, 26), (112, 38), (80, 55)):
        circle(408, 332, r, LAMP, a)

def island():
    # rocky islet with a snowy cap
    outlined_poly([(28, 846), (84, 742), (180, 700), (360, 688), (492, 716),
                   (548, 786), (520, 852), (430, 884), (150, 886), (52, 874)], ROCK, 8)
    poly([(84, 742), (180, 700), (360, 688), (492, 716), (470, 742),
          (330, 724), (170, 730), (104, 758)], SNOW)
    poly([(150, 886), (430, 884), (520, 852), (500, 878), (300, 906), (170, 904)], ROCK_D)
    # foam ring
    for cx, cy, rx in ((120, 892, 90), (300, 906, 120), (480, 886, 84), (580, 846, 60)):
        ellipse(cx, cy, rx, 15, SNOW, 170)
    # snow patches + cracks so the rock is not a blank slab
    for x, y, rx in ((150, 812, 66), (330, 838, 84), (452, 792, 44)):
        ellipse(x, y, rx, 15, SNOW, 150)
    # little path of footprints in the snow
    for i, (x, y) in enumerate(((150, 760), (196, 748), (244, 758), (292, 746))):
        ellipse(x, y, 13, 6, (180, 205, 232))

def lighthouse():
    # TINY tower: base y=716, lamp centre y=332 -- barely taller than the penguin
    cx = 408
    # tapered striped body (trapezoid bands, clipped by hand via widths)
    bands = [(716, 64, WHITE), (656, 59, RED), (596, 54, WHITE),
             (536, 49, RED), (476, 45, WHITE), (424, 41, RED)]
    top_y = 386
    prev_y, prev_hw = 716, 66
    for i, (y0, hw, col) in enumerate(bands):
        y1 = bands[i + 1][0] if i + 1 < len(bands) else top_y
        hw1 = bands[i + 1][1] if i + 1 < len(bands) else 38
        poly([(cx - hw, y0), (cx + hw, y0), (cx + hw1, y1), (cx - hw1, y1)], col)
    polyline([(cx - 66, 716), (cx - 38, top_y), (cx + 38, top_y), (cx + 66, 716)], 8, INK)
    line(cx - 66, 716, cx + 66, 716, 8, INK)
    # glowing window + arched door
    outlined_ellipse(cx, 560, 17, 24, LAMP, 5)
    line(cx, 538, cx, 582, 4, INK)
    poly([(cx - 22, 716), (cx - 22, 664), (cx, 640), (cx + 22, 664), (cx + 22, 716)], WOOD_D)
    polyline([(cx - 22, 716), (cx - 22, 664), (cx, 640), (cx + 22, 664), (cx + 22, 716)], 6, INK)
    circle(cx + 12, 688, 4.5, LAMP)
    # gallery deck + railing
    rect(cx - 58, 372, 116, 16, INK)
    for dx in range(-52, 56, 16):
        line(cx + dx, 372, cx + dx, 352, 4, INK)
    line(cx - 56, 352, cx + 56, 352, 5, INK)
    # lamp room: warm glass the penguin is holding on to
    rect(cx - 40, 292, 80, 62, INK)
    rect(cx - 32, 300, 64, 46, LAMP)
    circle(cx, 323, 20, (255, 240, 190))
    line(cx, 300, cx, 346, 5, INK)
    # roof cap with a ball finial
    outlined_poly([(cx - 52, 294), (cx, 246), (cx + 52, 294)], RED_D, 7)
    circle(cx, 240, 11, RED)
    polyline([(cx, 240)], 1, INK)
    # snow on the roof edge
    poly([(cx - 52, 294), (cx - 18, 262), (cx + 6, 280), (cx - 24, 294)], SNOW)

def penguin():
    cx = 222
    # feet first (behind body bottom)
    outlined_ellipse(cx - 78, 748, 52, 20, BEAK, 6)
    outlined_ellipse(cx + 82, 748, 52, 20, BEAK, 6)
    # right flipper reaching UP to hold the lamp on (drawn before body top)
    line(322, 540, 374, 356, 66, INK)
    line(322, 540, 374, 356, 50, PENG)
    line(374, 356, 386, 330, 34, INK)
    line(374, 356, 386, 330, 24, PENG)
    # big round body -- nearly as tall as the whole lighthouse
    outlined_ellipse(cx, 538, 142, 208, PENG, 9)
    # white belly
    ellipse(cx + 8, 586, 96, 142, WHITE)
    # white face patch
    ellipse(cx, 428, 86, 74, WHITE)
    # sleepy-but-determined eyes: heavy droopy lids, pupils up at the lamp
    for ex in (cx - 38, cx + 40):
        ellipse(ex, 428, 18, 15, WHITE)
        circle(ex + 7, 424, 8.5, INK)
        circle(ex + 10, 420, 3, WHITE)
        # thick upper lid sagging halfway down, curved lash line under it
        arc(ex, 416, 19, math.pi * 0.95, math.pi * 2.05, 13, PENG_D)
        arc(ex, 424, 18, math.pi * 1.08, math.pi * 1.92, 5, INK)
        # tired bag under each eye
        arc(ex, 438, 13, math.pi * 0.15, math.pi * 0.85, 3.5, (170, 185, 205))
    # soft raised brows (worried-awake, not angry)
    arc(cx - 38, 404, 20, math.pi * 1.15, math.pi * 1.85, 6, INK)
    arc(cx + 40, 404, 20, math.pi * 1.15, math.pi * 1.85, 6, INK)
    # beak, small open yawn-ish smile
    outlined_poly([(cx - 24, 452), (cx + 26, 452), (cx + 1, 482)], BEAK, 5)
    # rosy cheeks
    ellipse(cx - 66, 462, 17, 11, CHEEK, 190)
    ellipse(cx + 68, 462, 17, 11, CHEEK, 190)
    # striped BLUE nightcap flopped to the left, pompom dangling
    cap = (58, 110, 190)
    outlined_poly([(cx - 84, 378), (cx - 30, 300), (cx + 62, 316), (cx + 88, 372),
                   (cx + 30, 356), (cx - 40, 362)], cap, 7)
    poly([(cx - 58, 340), (cx - 6, 306), (cx + 26, 318), (cx - 24, 354)], CREAM)
    poly([(cx + 34, 322), (cx + 72, 340), (cx + 84, 366), (cx + 44, 352)], CREAM)
    line(cx - 40, 322, cx - 104, 384, 44, INK)
    line(cx - 40, 322, cx - 104, 384, 32, cap)
    line(cx - 72, 352, cx - 92, 378, 30, CREAM)
    circle(cx - 112, 396, 24, INK)
    circle(cx - 112, 396, 18, CREAM)
    # cap brim
    polyline([(cx - 86, 380), (cx, 362), (cx + 90, 374)], 20, INK)
    polyline([(cx - 86, 380), (cx, 362), (cx + 90, 374)], 13, CREAM)
    # knitted red scarf with stripes + hanging tail
    polyline([(cx - 96, 508), (cx, 528), (cx + 98, 506)], 40, INK)
    polyline([(cx - 96, 508), (cx, 528), (cx + 98, 506)], 30, RED)
    for dx in (-64, -24, 18, 58):
        line(cx + dx, 508, cx + dx + 2, 522, 6, CREAM)
    outlined_poly([(cx + 62, 524), (cx + 104, 516), (cx + 112, 606), (cx + 72, 614)], RED, 6)
    line(cx + 70, 566, cx + 108, 560, 10, CREAM)
    for dx in (76, 90, 104):
        line(cx + dx, 610, cx + dx, 632, 6, RED_D)
    # left flipper cradling a big mug of cocoa
    line(112, 548, 158, 648, 62, INK)
    line(112, 548, 158, 648, 46, PENG)
    # mug
    outlined_poly([(150, 622), (252, 622), (242, 712), (162, 712)], TEAL, 7)
    ellipse(201, 622, 51, 14, INK)
    ellipse(201, 622, 44, 10, COCOA)
    circle(186, 620, 8, CREAM); circle(214, 624, 7, CREAM)  # marshmallows
    arc(258, 666, 26, -math.pi / 2, math.pi / 2, 13, INK)
    arc(258, 666, 26, -math.pi / 2, math.pi / 2, 7, TEAL)
    # heart on the mug
    circle(188, 664, 13, RED); circle(214, 664, 13, RED)
    poly([(176, 668), (226, 668), (201, 698)], RED)
    # steam curls
    for sx in (178, 206, 232):
        arc(sx, 588, 13, math.pi * 0.9, math.pi * 2.1, 6, (150, 175, 200), 230)
        arc(sx, 556, 10, math.pi * 1.1, math.pi * 2.3, 5, (150, 175, 200), 190)
    # flipper tip over the mug rim
    ellipse(158, 646, 24, 34, PENG)
    arc(158, 646, 24, math.pi * 0.6, math.pi * 1.7, 6, INK)
    # flipper-tip grip lines on the lamp glass: he is holding it lit by hand
    for dy in (-16, 0, 16):
        line(378, 330 + dy, 398, 326 + dy, 6, INK)

def zzz(x, y, s, col=CREAM):
    for i, (dx, dy, k) in enumerate(((0, 0, 1.0), (34, -34, 0.78), (62, -62, 0.58))):
        w = s * k
        polyline([(x + dx, y + dy), (x + dx + w, y + dy),
                  (x + dx, y + dy + w), (x + dx + w, y + dy + w)], max(4, w * 0.18), col)

def boat(cx, cy, s, hull, sail_col=CREAM):
    # hull with a sleepy closed eye, sail wearing a nightcap
    outlined_poly([(cx - 92 * s, cy), (cx + 92 * s, cy), (cx + 62 * s, cy + 52 * s),
                   (cx - 58 * s, cy + 52 * s)], hull, 7)
    line(cx - 92 * s, cy, cx + 92 * s, cy, 10 * s, WOOD_D)
    arc(cx - 34 * s, cy + 22 * s, 17 * s, math.pi * 0.12, math.pi * 0.88, 6 * s, INK)
    arc(cx + 36 * s, cy + 22 * s, 17 * s, math.pi * 0.12, math.pi * 0.88, 6 * s, INK)
    ellipse(cx + 2 * s, cy + 38 * s, 12 * s, 6 * s, CHEEK, 180)
    # mast + droopy sail
    line(cx, cy, cx, cy - 128 * s, 9 * s, WOOD_D)
    outlined_poly([(cx + 6 * s, cy - 124 * s), (cx + 78 * s, cy - 14 * s),
                   (cx + 6 * s, cy - 14 * s)], sail_col, 6)
    outlined_poly([(cx - 6 * s, cy - 108 * s), (cx - 58 * s, cy - 14 * s),
                   (cx - 6 * s, cy - 14 * s)], SNOW, 6)
    # nightcap on the mast top
    line(cx, cy - 128 * s, cx - 40 * s, cy - 104 * s, 26 * s, INK)
    line(cx, cy - 128 * s, cx - 40 * s, cy - 104 * s, 18 * s, RED)
    circle(cx - 46 * s, cy - 100 * s, 13 * s, INK)
    circle(cx - 46 * s, cy - 100 * s, 9 * s, CREAM)
    # warm lantern at the bow, foam at the waterline
    circle(cx + 84 * s, cy - 16 * s, 10 * s, LAMP)
    ellipse(cx, cy + 58 * s, 96 * s, 11 * s, SNOW, 165)

def props():
    # alarm clock on the rock: deep night, still on duty
    outlined_ellipse(508, 756, 34, 34, CREAM, 6)
    circle(508, 756, 4, INK)
    line(508, 756, 508, 734, 6, INK)
    line(508, 756, 524, 764, 6, INK)
    circle(482, 724, 12, RED); circle(534, 724, 12, RED)
    line(490, 782, 478, 798, 7, INK); line(526, 782, 538, 798, 7, INK)
    # spare thermos by the penguin's foot
    outlined_poly([(330, 726), (366, 726), (366, 792), (330, 792)], TEAL, 6)
    rect(336, 708, 24, 20, RED)
    line(330, 752, 366, 752, 8, CREAM)
    # scattered snowballs
    for x, y, r in ((84, 806, 17), (118, 820, 12), (452, 820, 14)):
        outlined_ellipse(x, y, r, r * 0.8, SNOW, 5)

def draw():
    background()
    beam_and_glow()
    island()
    lighthouse()
    penguin()
    props()
    # three drowsy boats following the beam home
    boat(700, 742, 1.0, RED)
    zzz(742, 596, 30)
    boat(896, 838, 0.82, TEAL)
    zzz(928, 716, 24)
    boat(592, 884, 0.62, WOOD)
    zzz(642, 884, 18)
    # foreground wave scallops
    for cx, cy in ((90, 962), (210, 986), (350, 960), (500, 990), (760, 978), (920, 956)):
        arc(cx, cy, 44, math.pi * 1.08, math.pi * 1.92, 7, (130, 195, 225), 150)
        arc(cx + 58, cy + 6, 30, math.pi * 1.08, math.pi * 1.92, 6, (130, 195, 225), 110)

def write_png(path):
    raw = bytearray()
    for y in range(W):
        raw.append(0)
        for x in range(W):
            acc = [0, 0, 0]
            for dy in range(S):
                base = ((y * S + dy) * N + x * S) * 3
                for dx in range(S):
                    i = base + dx * 3
                    acc[0] += buf[i]; acc[1] += buf[i + 1]; acc[2] += buf[i + 2]
            raw += bytes((acc[0] // 4, acc[1] // 4, acc[2] // 4))
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, W, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    os.chmod(path, 0o644)

if __name__ == "__main__":
    draw()
    write_png(OUT)
