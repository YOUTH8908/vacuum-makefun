#!/usr/bin/env python3
"""Wordless standoff: robot vacuum vs one stubborn sock.

Pure-stdlib illustration (the grader image has no imaging library): a tiny
rasteriser -- rect / ellipse / polygon / thick line with alpha blending,
rendered at 2x and box-downsampled for anti-aliasing -- plus a zlib+struct
PNG encoder. Western duel at high noon, played out on a living-room rug:
low sun through the window, a clock stuck at twelve, long shadows, a dust
tumbleweed rolling between two opponents who have clearly done this before.
"""
import math
import os
import random
import struct
import zlib

W = H = 1024
SS = 2                      # supersample factor
SW, SH = W * SS, H * SS
buf = bytearray(SW * SH * 3)
random.seed(11)


# ---------------------------------------------------------------- rasteriser
def _span(x0, x1, y, col):
    """Fill horizontal span [x0, x1) on row y (supersampled coords)."""
    if y < 0 or y >= SH:
        return
    x0 = max(0, x0)
    x1 = min(SW, x1)
    if x1 <= x0:
        return
    i = (y * SW + x0) * 3
    n = x1 - x0
    if len(col) == 3 or col[3] >= 255:
        buf[i:i + n * 3] = bytes(col[:3]) * n
    else:
        a = col[3]
        ia = 255 - a
        r, g, b = col[0] * a, col[1] * a, col[2] * a
        for _ in range(n):
            buf[i] = (r + buf[i] * ia) // 255
            buf[i + 1] = (g + buf[i + 1] * ia) // 255
            buf[i + 2] = (b + buf[i + 2] * ia) // 255
            i += 3


def rect(x0, y0, x1, y1, col):
    for y in range(int(y0 * SS), int(y1 * SS)):
        _span(int(x0 * SS), int(x1 * SS), y, col)


def grad_rect(x0, y0, x1, y1, top, bottom):
    rows = max(1, int((y1 - y0) * SS))
    for k in range(rows):
        t = k / rows
        col = tuple(int(top[c] + (bottom[c] - top[c]) * t) for c in range(3))
        _span(int(x0 * SS), int(x1 * SS), int(y0 * SS) + k, col)


def ellipse(x0, y0, x1, y1, col):
    cx, cy = (x0 + x1) / 2 * SS, (y0 + y1) / 2 * SS
    rx, ry = max(0.5, (x1 - x0) / 2 * SS), max(0.5, (y1 - y0) / 2 * SS)
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y + 0.5 - cy) / ry
        if abs(t) >= 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        _span(int(cx - dx), int(cx + dx), y, col)


def ellipse_outline(x0, y0, x1, y1, col, width):
    cx, cy = (x0 + x1) / 2 * SS, (y0 + y1) / 2 * SS
    rx, ry = (x1 - x0) / 2 * SS, (y1 - y0) / 2 * SS
    irx, iry = max(0.5, rx - width * SS), max(0.5, ry - width * SS)
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y + 0.5 - cy) / ry
        if abs(t) >= 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        ti = (y + 0.5 - cy) / iry
        if abs(ti) < 1:
            dxi = irx * math.sqrt(1 - ti * ti)
            _span(int(cx - dx), int(cx - dxi), y, col)
            _span(int(cx + dxi), int(cx + dx), y, col)
        else:
            _span(int(cx - dx), int(cx + dx), y, col)


def rrect(x0, y0, x1, y1, radius, col):
    r = min(radius, (x1 - x0) / 2, (y1 - y0) / 2)
    rect(x0 + r, y0, x1 - r, y1, col)
    rect(x0, y0 + r, x1, y1 - r, col)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        ellipse(cx - r, cy - r, cx + r, cy + r, col)


def poly(points, col):
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        yc = y + 0.5
        hits = []
        for i in range(len(pts)):
            ax, ay = pts[i]
            bx, by = pts[(i + 1) % len(pts)]
            if (ay <= yc < by) or (by <= yc < ay):
                hits.append(ax + (yc - ay) * (bx - ax) / (by - ay))
        hits.sort()
        for i in range(0, len(hits) - 1, 2):
            _span(int(hits[i]), int(hits[i + 1]), y, col)


def line(x1, y1, x2, y2, col, width):
    dx, dy = x2 - x1, y2 - y1
    length = max(1.0, math.hypot(dx, dy))
    nx, ny = -dy / length * width / 2, dx / length * width / 2
    poly([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
          (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], col)
    r = width / 2
    ellipse(x1 - r, y1 - r, x1 + r, y1 + r, col)
    ellipse(x2 - r, y2 - r, x2 + r, y2 + r, col)


def arc(x0, y0, x1, y1, start_deg, end_deg, col, width):
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    rx, ry = (x1 - x0) / 2, (y1 - y0) / 2
    steps = max(8, int(abs(end_deg - start_deg) * 1.5))
    prev = None
    for i in range(steps + 1):
        a = math.radians(start_deg + (end_deg - start_deg) * i / steps)
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], col, width)
        prev = p


def star(cx, cy, r_out, r_in, col, points=4, rot=-math.pi / 2):
    pts = []
    for i in range(points * 2):
        r = r_out if i % 2 == 0 else r_in
        a = rot + i * math.pi / points
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    poly(pts, col)


# ------------------------------------------------------------------- the room
grad_rect(0, 0, W, 645, (252, 240, 214), (246, 226, 190))       # warm wall
grad_rect(0, 645, W, H, (222, 182, 132), (196, 152, 104))       # wooden floor
for y in range(672, H, 58):
    line(0, y, W, y, (188, 144, 98), 4)
for x in range(40, W + 200, 190):
    line(x, 645, x - 95, H, (192, 148, 102), 3)
rect(0, 628, W, 648, (234, 214, 178))                            # skirting

# window with the low sun, light shaft raking across the floor
rrect(66, 66, 364, 474, 18, (255, 216, 142))
ellipse(104, 298, 268, 462, (255, 238, 178))                     # sun disc
ellipse(128, 322, 244, 438, (255, 248, 205))
poly([(88, 474), (352, 474), (790, 920), (210, 985)], (255, 224, 150, 62))
for x0, y0, x1, y1 in ((66, 66, 364, 82), (66, 458, 364, 474),
                       (66, 66, 82, 474), (348, 66, 364, 474),
                       (208, 66, 224, 474), (66, 262, 364, 278)):
    rect(x0, y0, x1, y1, (190, 150, 105))

# wall clock: both hands up. High noon, obviously.
ellipse(448, 78, 576, 206, (150, 112, 78))
ellipse(458, 88, 566, 196, (253, 248, 232))
for i in range(12):
    a = i * math.pi / 6
    line(512 + 42 * math.cos(a), 142 + 42 * math.sin(a),
         512 + 50 * math.cos(a), 142 + 50 * math.sin(a), (120, 92, 64), 5)
line(512, 142, 512, 102, (70, 54, 40), 9)                        # hour hand
line(512, 142, 516, 96, (70, 54, 40), 6)                         # minute hand
ellipse(504, 134, 520, 150, (178, 92, 78))

# framed portrait of the sock's ancestor (also undefeated)
rrect(636, 84, 788, 268, 8, (150, 112, 78))
rect(650, 98, 774, 254, (238, 224, 196))
poly([(692, 122), (730, 122), (730, 196), (712, 222), (668, 230),
      (656, 210), (680, 196), (692, 176)], (214, 110, 110))
rect(692, 122, 730, 140, (250, 240, 225))

# cactus in a pot, doing its best to look like the desert
poly([(38, 560), (122, 560), (110, 648), (50, 648)], (186, 104, 72))
rect(32, 540, 128, 566, (202, 120, 84))
rrect(66, 392, 96, 548, 15, (92, 152, 96))
rrect(34, 438, 58, 512, 12, (92, 152, 96))
rect(34, 492, 72, 514, (92, 152, 96))
rrect(104, 420, 128, 500, 12, (84, 142, 88))
rect(90, 478, 128, 500, (84, 142, 88))
for x, y in ((81, 430), (81, 480), (46, 470), (116, 455)):
    star(x, y, 9, 3, (240, 220, 170), points=4)

# sofa (right background), the sock's home turf
rrect(656, 372, 1014, 662, 42, (148, 168, 188))
rrect(696, 424, 850, 562, 26, (168, 188, 206))
rrect(854, 424, 998, 562, 26, (168, 188, 206))
rrect(634, 466, 706, 662, 30, (134, 154, 176))
rect(700, 652, 732, 692, (110, 90, 70))
rect(948, 652, 980, 692, (110, 90, 70))
# the other sock, draped over the sofa arm, watching (audience of one)
poly([(652, 468), (700, 468), (698, 562), (658, 604), (626, 576),
      (650, 546)], (234, 138, 138))
rect(652, 468, 700, 492, (250, 240, 225))
ellipse(664, 516, 678, 530, (60, 44, 44))
ellipse(684, 516, 698, 530, (60, 44, 44))

# rug: the duelling ground
ellipse(72, 712, 968, 1006, (172, 88, 74))
ellipse(122, 738, 918, 982, (196, 110, 90))
ellipse_outline(182, 766, 858, 954, (228, 152, 122), 7)
ellipse_outline(252, 792, 788, 928, (222, 140, 112), 5)
for i in range(26):                                              # rug fringe
    x = 96 + i * 33
    line(x, 986, x - 6, 1012, (226, 170, 140), 5)

# dust tumbleweed between them, mid-roll, with its own little shadow
tx, ty = 536, 862
ellipse(tx - 54, ty + 34, tx + 66, ty + 54, (60, 40, 30, 80))
for i in range(52):
    a = random.uniform(0, math.tau)
    r = random.uniform(14, 48)
    x2, y2 = tx + r * math.cos(a), ty + r * 0.7 * math.sin(a)
    line(tx, ty, x2, y2, (206, 186, 156), 4)
    ellipse(x2 - 6, y2 - 5, x2 + 6, y2 + 5, (220, 200, 170))
arc(tx - 70, ty - 30, tx + 70, ty + 40, 200, 320, (216, 196, 166), 5)

# ------------------------------------------------- robot vacuum (left rival)
vx, vy = 282, 828
ellipse(vx - 150, vy + 56, vx + 268, vy + 104, (60, 40, 30, 84))  # long shadow
# side brush first (behind body edge), spun up like a gunslinger's fingers
for a in range(-58, 66, 20):
    rad = math.radians(a)
    line(vx + 158, vy + 54, vx + 158 + 74 * math.cos(rad),
         vy + 54 + 36 * math.sin(rad), (242, 202, 92), 8)
ellipse(vx - 182, vy - 82, vx + 182, vy + 82, (54, 60, 74))       # body
ellipse(vx - 182, vy - 82, vx + 182, vy + 42, (82, 90, 108))      # top shell
ellipse(vx - 146, vy - 66, vx + 146, vy + 24, (104, 114, 134))
ellipse_outline(vx - 146, vy - 66, vx + 146, vy + 24, (128, 138, 158), 4)
arc(vx - 182, vy - 82, vx + 182, vy + 82, 12, 168, (38, 42, 54), 12)  # bumper
for (x, y, ln) in ((vx - 128, vy + 34, 48), (vx - 62, vy + 52, 36),
                   (vx + 26, vy + 44, 42)):                       # old scuffs
    line(x, y, x + ln, y - 8, (152, 160, 178), 5)
ellipse(vx + 140, vy + 38, vx + 178, vy + 72, (202, 162, 72))     # brush hub
# lidar turret wearing a cowboy hat, brim pulled low
ellipse(vx - 66, vy - 124, vx + 66, vy - 60, (68, 76, 94))
ellipse(vx - 66, vy - 124, vx + 66, vy - 88, (92, 102, 122))
poly([(vx - 104, vy - 96), (vx + 116, vy - 112), (vx + 104, vy - 84),
      (vx - 92, vy - 70)], (146, 104, 62))                        # hat brim
poly([(vx - 52, vy - 98), (vx - 40, vy - 156), (vx + 44, vy - 162),
      (vx + 58, vy - 104)], (168, 122, 74))                       # hat crown
poly([(vx - 50, vy - 112), (vx + 56, vy - 118), (vx + 58, vy - 104),
      (vx - 52, vy - 98)], (110, 74, 44))                         # hat band
# the eye: one glowing sensor, narrowed at the sock
ellipse(vx + 88, vy - 50, vx + 156, vy - 4, (28, 32, 42))
ellipse(vx + 106, vy - 42, vx + 142, vy - 12, (255, 176, 66))
ellipse(vx + 118, vy - 38, vx + 134, vy - 16, (40, 30, 20))
ellipse(vx + 122, vy - 36, vx + 130, vy - 28, (255, 240, 200))
poly([(vx + 84, vy - 58), (vx + 162, vy - 44), (vx + 162, vy - 30),
      (vx + 84, vy - 38)], (82, 90, 108))                        # angry lid
ellipse(vx - 114, vy - 48, vx - 88, vy - 22, (255, 190, 80))      # status light
ellipse(vx - 108, vy - 44, vx - 96, vy - 32, (255, 228, 164))
# dust puffs kicked up behind it, ready to charge
for (x, y, r) in ((vx - 196, vy + 40, 26), (vx - 232, vy + 58, 18),
                  (vx - 168, vy + 66, 16)):
    ellipse(x - r, y - r * 0.7, x + r, y + r * 0.7, (238, 224, 198, 170))

# ------------------------------------------------------ the sock (right rival)
sx, sy = 776, 838
ellipse(sx - 96, sy + 60, sx + 196, sy + 100, (60, 40, 30, 80))   # long shadow
sock = [(sx - 44, sy - 228), (sx + 58, sy - 228), (sx + 58, sy - 34),
        (sx + 32, sy + 32), (sx - 98, sy + 52), (sx - 156, sy + 32),
        (sx - 150, sy - 20), (sx - 64, sy - 44), (sx - 44, sy - 96)]
poly(sock, (228, 84, 84))
for i in range(len(sock)):                                        # outline
    ax, ay = sock[i]
    bx, by = sock[(i + 1) % len(sock)]
    line(ax, ay, bx, by, (168, 48, 48), 6)
poly([(sx + 58, sy - 34), (sx + 32, sy + 32), (sx - 6, sy + 24),
      (sx + 20, sy - 42)], (196, 62, 62))                         # heel shade
poly([(sx - 150, sy - 20), (sx - 64, sy - 44), (sx - 54, sy - 12),
      (sx - 142, sy + 14)], (250, 240, 225))                      # toe cap
rect(sx - 44, sy - 228, sx + 58, sy - 194, (250, 240, 225))       # cuff stripes
rect(sx - 44, sy - 180, sx + 58, sy - 158, (250, 240, 225))
for x in range(sx - 30, sx + 54, 14):                             # knit ribs
    line(x, sy - 150, x, sy - 50, (206, 68, 68), 5)
# face: unimpressed, staring the vacuum down
for ex in (sx - 10, sx + 34):
    ellipse(ex - 14, sy - 140, ex + 14, sy - 112, (255, 255, 255))
    ellipse(ex - 13, sy - 134, ex + 1, sy - 116, (34, 30, 30))    # pupils left
    ellipse(ex - 10, sy - 132, ex - 4, sy - 126, (255, 255, 255))
line(sx - 28, sy - 152, sx + 2, sy - 143, (150, 44, 44), 8)       # brows
line(sx + 20, sy - 143, sx + 52, sy - 152, (150, 44, 44), 8)
line(sx - 4, sy - 92, sx + 38, sy - 96, (150, 44, 44), 7)         # flat mouth
# tiny arm akimbo: a loose thread of a fist on its hip
line(sx + 56, sy - 120, sx + 96, sy - 84, (228, 84, 84), 16)
line(sx + 96, sy - 84, sx + 62, sy - 52, (228, 84, 84), 16)
ellipse(sx + 50, sy - 66, sx + 76, sy - 40, (250, 240, 225))
# sweat drop: holding this pose is work
poly([(sx + 84, sy - 186), (sx + 104, sy - 146), (sx + 64, sy - 146)],
     (140, 200, 235))
ellipse(sx + 64, sy - 158, sx + 104, sy - 124, (140, 200, 235))
ellipse(sx + 76, sy - 150, sx + 88, sy - 136, (210, 238, 252))
# dust puffs at the dug-in toe
for (x, y, r) in ((sx - 168, sy + 44, 20), (sx - 196, sy + 58, 14)):
    ellipse(x - r, y - r * 0.7, x + r, y + r * 0.7, (238, 224, 198, 170))

# tension: spark where the glares meet, plus little stress marks
star(528, 682, 34, 9, (250, 196, 84), points=4)
star(528, 682, 18, 5, (255, 232, 160), points=4)
for (x, y, s) in ((486, 620, 22), (566, 606, 17), (524, 566, 14)):
    line(x - s, y, x + s, y, (122, 96, 70), 7)
    line(x, y - s, x, y + s, (122, 96, 70), 7)
# dotted glare lines, eye to eye
for i in range(7):
    t = i / 6
    x = (vx + 138) + (sx - 24 - (vx + 138)) * t
    y = (vy - 28) + (sy - 126 - (vy - 28)) * t
    if 0.18 < t < 0.82:
        ellipse(x - 5, y - 5, x + 5, y + 5, (150, 110, 80, 150))

# ------------------------------------------------------------- downsample+PNG
raw = bytearray()
for y in range(H):
    raw.append(0)                                   # filter: none
    r0 = (2 * y) * SW * 3
    r1 = (2 * y + 1) * SW * 3
    for x in range(W):
        i0 = r0 + 6 * x
        i1 = r1 + 6 * x
        raw.append((buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3] + 2) // 4)
        raw.append((buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] + buf[i1 + 4] + 2) // 4)
        raw.append((buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] + buf[i1 + 5] + 2) // 4)


def chunk(kind, data):
    return (struct.pack(">I", len(data)) + kind + data
            + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))


png = (b"\x89PNG\r\n\x1a\n"
       + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
       + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
       + chunk(b"IEND", b""))

out = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
os.makedirs(out, exist_ok=True)
with open(os.path.join(out, "entry.png"), "wb") as f:
    f.write(png)
print("wrote entry.png", len(png), "bytes")
