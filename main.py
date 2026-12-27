#!/usr/bin/env python3
"""Wordless standoff: robot vacuum vs one stubborn sock. PIL illustration.

Western-duel composition: low sun through a window, long shadows,
a tumbleweed of dust, and two opponents who have clearly done this before.
"""
import os, math, random
from PIL import Image, ImageDraw

W = H = 1024
random.seed(11)
img = Image.new("RGB", (W, H), (246, 232, 205))
d = ImageDraw.Draw(img, "RGBA")

# ---- room: warm wall, wooden floor ----
d.rectangle([0, 0, W, 640], fill=(248, 234, 208))
d.rectangle([0, 640, W, H], fill=(214, 172, 122))
for y in range(664, H, 58):
    d.line([0, y, W, y], fill=(196, 152, 104), width=4)
for x in range(60, W, 190):
    d.line([x, 640, x - 90, H], fill=(200, 156, 108), width=3)
d.rectangle([0, 626, W, 644], fill=(232, 210, 175))  # skirting

# window with low sun (left), light shaft across the floor
d.rounded_rectangle([70, 70, 360, 470], radius=18, fill=(255, 214, 140))
d.rounded_rectangle([70, 70, 360, 470], radius=18, outline=(190, 150, 105), width=14)
d.line([215, 70, 215, 470], fill=(190, 150, 105), width=10)
d.line([70, 270, 360, 270], fill=(190, 150, 105), width=10)
d.ellipse([105, 300, 265, 460], fill=(255, 236, 175))  # sun disc low
d.polygon([(90, 470), (350, 470), (760, 900), (240, 960)], fill=(255, 222, 150, 70))

# sofa silhouette (right background), sock's home turf
d.rounded_rectangle([660, 380, 1010, 660], radius=40, fill=(150, 170, 190))
d.rounded_rectangle([640, 470, 700, 660], radius=30, fill=(136, 156, 178))
d.rounded_rectangle([700, 430, 850, 560], radius=26, fill=(168, 188, 206))
d.rounded_rectangle([855, 430, 995, 560], radius=26, fill=(168, 188, 206))
d.rectangle([700, 650, 730, 690], fill=(110, 90, 70))
d.rectangle([950, 650, 980, 690], fill=(110, 90, 70))
# the other sock, draped over the sofa arm, watching (audience of one)
d.polygon([(655, 470), (700, 470), (698, 560), (660, 600), (630, 575), (652, 545)],
          fill=(232, 120, 120))
d.rectangle([655, 470, 700, 492], fill=(250, 240, 225))

# rug: the duelling ground
d.ellipse([90, 720, 950, 1000], fill=(178, 92, 78))
d.ellipse([140, 748, 900, 972], fill=(198, 112, 92))
d.ellipse([200, 780, 840, 940], outline=(226, 150, 120), width=6)

# dust tumbleweed between them, mid-roll
tx, ty = 520, 845
for i in range(46):
    a = random.uniform(0, math.tau)
    r = random.uniform(18, 58)
    x2, y2 = tx + r * math.cos(a), ty + r * 0.72 * math.sin(a)
    d.line([(tx, ty), (x2, y2)], fill=(205, 185, 155), width=4)
    d.ellipse([x2 - 6, y2 - 5, x2 + 6, y2 + 5], fill=(218, 198, 168))
d.ellipse([tx - 60, ty + 38, tx + 70, ty + 58], fill=(0, 0, 0, 45))

# ---- robot vacuum (left), squinting sensor eye, brush bristling ----
vx, vy = 300, 845
d.ellipse([vx - 185, vy + 58, vx + 200, vy + 105], fill=(0, 0, 0, 60))  # long shadow
d.ellipse([vx - 175, vy - 78, vx + 175, vy + 78], fill=(58, 64, 78))     # body
d.ellipse([vx - 175, vy - 78, vx + 175, vy + 40], fill=(84, 92, 110))    # top shell
d.ellipse([vx - 140, vy - 62, vx + 140, vy + 22], fill=(104, 114, 134))
d.arc([vx - 175, vy - 78, vx + 175, vy + 78], start=15, end=165,
      fill=(40, 44, 56), width=10)                                        # bumper
# lidar turret, tilted like a hat brim pulled low
d.ellipse([vx - 62, vy - 118, vx + 62, vy - 58], fill=(70, 78, 96))
d.ellipse([vx - 62, vy - 118, vx + 62, vy - 84], fill=(92, 102, 122))
d.ellipse([vx - 16, vy - 112, vx + 16, vy - 90], fill=(46, 52, 66))
# the eye: one glowing sensor, narrowed at the sock
d.ellipse([vx + 92, vy - 46, vx + 152, vy - 6], fill=(30, 34, 44))
d.ellipse([vx + 108, vy - 38, vx + 140, vy - 14], fill=(255, 176, 66))
d.ellipse([vx + 118, vy - 34, vx + 132, vy - 18], fill=(40, 30, 20))
d.polygon([(vx + 88, vy - 52), (vx + 158, vy - 40), (vx + 158, vy - 28), (vx + 88, vy - 34)],
          fill=(84, 92, 110))                                             # angry lid
# side brush, spun up and ready
for a in range(-50, 60, 22):
    rad = math.radians(a)
    x2, y2 = vx + 168 + 62 * math.cos(rad), vy + 52 + 30 * math.sin(rad)
    d.line([(vx + 168, vy + 52), (x2, y2)], fill=(240, 200, 90), width=7)
d.ellipse([vx + 152, vy + 36, vx + 186, vy + 68], fill=(200, 160, 70))
# scuffs from previous encounters
for (x, y, ln) in [(vx - 120, vy + 30, 46), (vx - 60, vy + 48, 34), (vx + 30, vy + 40, 40)]:
    d.line([(x, y), (x + ln, y - 8)], fill=(150, 158, 176), width=5)
# status light, steady amber (not blinking. never blinking)
d.ellipse([vx - 108, vy - 44, vx - 84, vy - 20], fill=(255, 190, 80))
d.ellipse([vx - 102, vy - 40, vx - 92, vy - 30], fill=(255, 226, 160))

# ---- the sock (right), standing its ground, toe dug in ----
sx, sy = 760, 850
d.ellipse([sx - 130, sy + 62, sx + 150, sy + 100], fill=(0, 0, 0, 55))
# body: upright L, heel planted, toe pointing at the vacuum like a boot
sock = [(sx - 40, sy - 215), (sx + 55, sy - 215), (sx + 55, sy - 30),
        (sx + 30, sy + 30), (sx - 95, sy + 48), (sx - 150, sy + 30),
        (sx - 145, sy - 18), (sx - 60, sy - 40), (sx - 40, sy - 90)]
d.polygon(sock, fill=(226, 84, 84))
# stripes: war paint
d.rectangle([sx - 40, sy - 215, sx + 55, sy - 182], fill=(250, 240, 225))
d.rectangle([sx - 40, sy - 168, sx + 55, sy - 146], fill=(250, 240, 225))
d.polygon([(sx - 145, sy - 18), (sx - 60, sy - 40), (sx - 52, sy - 12),
           (sx - 138, sy + 12)], fill=(250, 240, 225))                    # toe cap
d.polygon([(sx + 55, sy - 30), (sx + 30, sy + 30), (sx - 5, sy + 22),
           (sx + 18, sy - 38)], fill=(196, 62, 62))                       # heel shade
# knit ribs
for x in range(sx - 28, sx + 50, 14):
    d.line([(x, sy - 140), (x, sy - 46)], fill=(206, 68, 68), width=5)
# face: two eyes, unimpressed, staring down the vacuum
for ex in (sx - 8, sx + 34):
    d.ellipse([ex - 13, sy - 128, ex + 13, sy - 102], fill=(255, 255, 255))
    d.ellipse([ex - 12, sy - 122, ex + 2, sy - 106], fill=(34, 30, 30))   # pupils left
d.line([(sx - 24, sy - 140), (sx + 4, sy - 132)], fill=(150, 44, 44), width=7)   # brow
d.line([(sx + 20, sy - 132), (sx + 50, sy - 140)], fill=(150, 44, 44), width=7)
d.line([(sx - 2, sy - 84), (sx + 36, sy - 88)], fill=(150, 44, 44), width=6)     # flat mouth
# sweat drop of effort (holding this pose is work)
d.polygon([(sx + 78, sy - 170), (sx + 96, sy - 132), (sx + 60, sy - 132)],
          fill=(140, 200, 235))
d.ellipse([sx + 60, sy - 142, sx + 96, sy - 112], fill=(140, 200, 235))

# tension marks in the air between them
for (x, y, s) in [(500, 640, 26), (548, 600, 20), (470, 590, 17)]:
    d.line([(x - s, y), (x + s, y)], fill=(120, 95, 70), width=7)
    d.line([(x, y - s), (x, y + s)], fill=(120, 95, 70), width=7)

out = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
os.makedirs(out, exist_ok=True)
img.save(os.path.join(out, "entry.png"))
print("wrote entry.png")
