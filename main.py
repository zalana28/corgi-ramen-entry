#!/usr/bin/env python3
"""Corgi Astronaut Slurping Ramen in Zero Gravity.

Stdlib-only procedural illustration. Renders at 2x and box-downsamples
to a deterministic 1024x1024 PNG at /output/entry.png (falling back to
./entry.png when /output is not writable, e.g. local preview).
"""
import math, os, struct, zlib

W = 1024
SS = 2
S = W * SS
buf = bytearray(S * S * 3)
CLIP = None  # (cx, cy, r) in output coords


def C(hexs):
    h = hexs.lstrip('#')
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def span(y, x0, x1, col, alpha=255):
    """Fill horizontal span on supersampled row y, x in SS coords."""
    if y < 0 or y >= S:
        return
    if CLIP is not None:
        cx, cy, r = CLIP[0] * SS, CLIP[1] * SS, CLIP[2] * SS
        dy = y - cy
        if abs(dy) >= r:
            return
        dx = math.sqrt(r * r - dy * dy)
        x0 = max(x0, int(cx - dx))
        x1 = min(x1, int(cx + dx))
    x0 = max(0, x0); x1 = min(S - 1, x1)
    if x1 < x0:
        return
    base = (y * S + x0) * 3
    n = x1 - x0 + 1
    if alpha >= 255:
        buf[base:base + n * 3] = bytes(col) * n
    else:
        a = alpha / 255.0; ia = 1.0 - a
        r, g, b = col
        for i in range(base, base + n * 3, 3):
            buf[i] = int(buf[i] * ia + r * a)
            buf[i + 1] = int(buf[i + 1] * ia + g * a)
            buf[i + 2] = int(buf[i + 2] * ia + b * a)


def rect(x, y, w, h, col, alpha=255):
    for yy in range(int(y * SS), int((y + h) * SS)):
        span(yy, int(x * SS), int((x + w) * SS) - 1, col, alpha)


def ellipse(cx, cy, rx, ry, col, alpha=255):
    y0 = int((cy - ry) * SS); y1 = int((cy + ry) * SS)
    for yy in range(y0, y1 + 1):
        t = ((yy / SS) - cy) / ry
        if abs(t) >= 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        span(yy, int((cx - dx) * SS), int((cx + dx) * SS), col, alpha)


def circle(cx, cy, r, col, alpha=255):
    ellipse(cx, cy, r, r, col, alpha)


def ring(cx, cy, r, width, col, alpha=255, a0=0, a1=360):
    steps = max(24, int(abs(a1 - a0) * r / 90))
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        circle(cx + r * math.cos(a), cy + r * math.sin(a), width / 2, col, alpha)


def ellipse_ring(cx, cy, rx, ry, width, col, alpha=255, a0=0, a1=360):
    steps = max(36, int(abs(a1 - a0) * max(rx, ry) / 80))
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        circle(cx + rx * math.cos(a), cy + ry * math.sin(a), width / 2, col, alpha)


def poly(pts, col, alpha=255):
    ys = [p[1] for p in pts]
    y0 = int(min(ys) * SS); y1 = int(max(ys) * SS)
    n = len(pts)
    for yy in range(y0, y1 + 1):
        y = yy / SS
        xs = []
        for i in range(n):
            x1, y1p = pts[i]; x2, y2p = pts[(i + 1) % n]
            if (y1p <= y < y2p) or (y2p <= y < y1p):
                xs.append(x1 + (y - y1p) * (x2 - x1) / (y2p - y1p))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(yy, int(xs[i] * SS), int(xs[i + 1] * SS), col, alpha)


def line(x1, y1, x2, y2, width, col, alpha=255):
    dist = math.hypot(x2 - x1, y2 - y1)
    steps = max(1, int(dist / max(1.5, width * 0.35)))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, width / 2, col, alpha)


def polyline(pts, width, col, alpha=255):
    for i in range(len(pts) - 1):
        line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], width, col, alpha)


def bez(p0, p1, p2, p3, width, col, alpha=255):
    pts = []
    for i in range(41):
        t = i / 40; u = 1 - t
        x = u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0]
        y = u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1]
        pts.append((x, y))
    polyline(pts, width, col, alpha)
    return pts


def rrect(cx, cy, w, h, r, col, alpha=255):
    rect(cx - w / 2 + r, cy - h / 2, w - 2 * r, h, col, alpha)
    rect(cx - w / 2, cy - h / 2 + r, w, h - 2 * r, col, alpha)
    for sx in (-1, 1):
        for sy in (-1, 1):
            circle(cx + sx * (w / 2 - r), cy + sy * (h / 2 - r), r, col, alpha)


def sparkle(cx, cy, r, col, alpha=255):
    poly([(cx, cy - r), (cx + r * 0.22, cy - r * 0.22), (cx + r, cy),
          (cx + r * 0.22, cy + r * 0.22), (cx, cy + r),
          (cx - r * 0.22, cy + r * 0.22), (cx - r, cy),
          (cx - r * 0.22, cy - r * 0.22)], col, alpha)


# tiny stroke font, unit box, y down
FONT = {
    'R': [[(0, 1), (0, 0), (.7, 0), (.85, .25), (.7, .5), (0, .5)], [(.45, .5), (.9, 1)]],
    'A': [[(0, 1), (.5, 0), (1, 1)], [(.25, .62), (.75, .62)]],
    'M': [[(0, 1), (0, 0), (.5, .55), (1, 0), (1, 1)]],
    'E': [[(.85, 0), (0, 0), (0, 1), (.85, 1)], [(0, .5), (.7, .5)]],
    'N': [[(0, 1), (0, 0), (1, 1), (1, 0)]],
    'S': [[(.85, .15), (.5, 0), (.15, .2), (.2, .45), (.8, .55), (.85, .8), (.5, 1), (.15, .85)]],
    'L': [[(0, 0), (0, 1), (.85, 1)]],
    'U': [[(0, 0), (0, .8), (.5, 1), (1, .8), (1, 0)]],
    'P': [[(0, 1), (0, 0), (.75, 0), (.9, .25), (.75, .5), (0, .5)]],
    '!': [[(.5, 0), (.5, .7)]],
    ' ': [],
}


def text(s, x, y, size, col, width=5):
    cx = x
    for ch in s:
        for stroke in FONT.get(ch, []):
            polyline([(cx + px * size * 0.72, y + py * size) for px, py in stroke], width, col)
        if ch == '!':
            circle(cx + size * 0.36, y + size * 0.95, width * 0.75, col)
        cx += size * 0.88


def droplet(cx, cy, r, col=C('#f2a541')):
    circle(cx, cy, r, col)
    poly([(cx - r * 0.72, cy - r * 0.35), (cx, cy - r * 1.75), (cx + r * 0.72, cy - r * 0.35)], col)
    circle(cx - r * 0.34, cy - r * 0.25, r * 0.30, C('#fff3d6'))
    circle(cx + r * 0.30, cy + r * 0.38, r * 0.16, C('#ffd98a'))


def bone(cx, cy, length, angle, col=C('#fff4dc')):
    dx, dy = math.cos(angle), math.sin(angle)
    px, py = -dy, dx
    line(cx - dx * length / 2, cy - dy * length / 2,
         cx + dx * length / 2, cy + dy * length / 2, length * 0.34, col)
    for s in (-1, 1):
        for t in (-1, 1):
            circle(cx + s * dx * length / 2 + t * px * length * 0.17,
                   cy + s * dy * length / 2 + t * py * length * 0.17,
                   length * 0.21, col)


def draw():
    global CLIP
    # ---- cabin wall ----
    top, bot = C('#10263f'), C('#1d4a63')
    for yy in range(S):
        t = yy / S
        col = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
        span(yy, 0, S - 1, col)
    # wall panels + rivets
    for x in (64, 300, 940):
        line(x, 0, x, 1024, 3, C('#0a1a2c'), 110)
    for y in (120, 880):
        line(0, y, 1024, y, 3, C('#0a1a2c'), 110)
    for x in range(40, 1024, 92):
        for y in (42, 982):
            circle(x, y, 5, C('#7fa3b8')); circle(x - 1.5, y - 1.5, 2, C('#cfe4ef'))
    # soft warm cabin glow behind corgi
    for r, a in ((430, 26), (340, 30), (255, 34)):
        circle(400, 540, r, C('#ffcf8a'), a)
    # hanging cable + little cabin lights, top-left
    bez((30, -10), (120, 130), (60, 210), (150, 300), 9, C('#0a1a2c'))
    bez((30, -10), (120, 130), (60, 210), (150, 300), 4, C('#e86a4e'))
    for i, col in enumerate(('#ffcf5c', '#7ee2a0', '#ff8a7a')):
        circle(70 + i * 44, 82, 11, C('#0a1a2c'))
        circle(70 + i * 44, 82, 7, C(col))
    # caution stripe along the bottom
    rect(0, 966, 1024, 58, C('#0d2236'))
    for x in range(-40, 1060, 72):
        poly([(x, 1024), (x + 34, 966), (x + 68, 966), (x + 34, 1024)], C('#f2b33d'))

    # ---- big round window over Earth ----
    wx, wy = 722, 318
    circle(wx + 10, wy + 16, 292, C('#081626'), 160)          # drop shadow
    circle(wx, wy, 292, C('#8fa9ba'))
    circle(wx, wy, 278, C('#d7e5ee'))
    circle(wx, wy, 262, C('#5d7d92'))
    CLIP = (wx, wy, 252)
    circle(wx, wy, 252, C('#050b1d'))
    # stars in space
    seed = 1234567
    for _ in range(150):
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        sx = wx - 245 + (seed % 490)
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        sy = wy - 245 + (seed % 490)
        if math.hypot(sx - wx, sy - wy) < 246:
            r = 1.4 + (seed % 3)
            circle(sx, sy, r, C('#ffffff'), 140 + seed % 115)
    sparkle(560, 150, 17, C('#ffffff'))
    sparkle(905, 205, 13, C('#cfeaff'))
    sparkle(838, 96, 10, C('#ffffff'))
    # Earth limb rising into the window
    circle(wx + 30, wy + 430, 420, C('#1b6fc4'))
    circle(wx + 30, wy + 430, 420, C('#2b8fe0'), 0)
    ring(wx + 30, wy + 430, 414, 10, C('#7fd4ff'), 200, 180, 360)
    # continents
    for (ex, ey, rx, ry, col) in [
            (600, 470, 105, 52, '#3fae6a'), (655, 520, 80, 44, '#57bd74'),
            (820, 500, 118, 58, '#3fae6a'), (905, 455, 62, 34, '#8fce62'),
            (720, 565, 96, 42, '#2f9e5f'), (560, 545, 58, 30, '#e8cf8f'),
            (880, 560, 70, 36, '#e8cf8f')]:
        ellipse(ex, ey, rx, ry, C(col))
    # clouds
    for (ex, ey, rx, ry) in [(590, 445, 95, 20), (760, 475, 130, 24),
                              (900, 530, 90, 18), (665, 545, 110, 20),
                              (830, 430, 70, 15)]:
        ellipse(ex, ey, rx, ry, C('#ffffff'), 205)
        ellipse(ex - rx * 0.3, ey - 9, rx * 0.45, ry * 0.8, C('#ffffff'), 205)
    for (ex, ey, rx, ry) in [(640, 520, 70, 30), (845, 545, 80, 32), (745, 500, 55, 22)]:
        ellipse(ex, ey, rx, ry, C('#1b6fc4'), 200)
    ellipse(wx + 190, wy + 300, 210, 190, C('#06264d'), 90)   # terminator shade
    for (ex, ey, rx) in [(620, 490, 60), (800, 465, 75), (710, 540, 65)]:
        ellipse_ring(ex, ey, rx, rx * 0.28, 7, C('#ffffff'), 170, 15, 200)
    # glass sheen
    poly([(520, 560), (700, 70), (790, 70), (640, 560)], C('#bfe6ff'), 42)
    poly([(655, 560), (800, 120), (835, 120), (705, 560)], C('#bfe6ff'), 30)
    CLIP = None
    ring(wx, wy, 258, 7, C('#eaf4fa'))
    for i in range(12):
        a = i * math.pi / 6
        bx, by = wx + 275 * math.cos(a), wy + 275 * math.sin(a)
        circle(bx, by, 10, C('#5d7d92'))
        circle(bx - 3, by - 3, 4, C('#eaf4fa'))

    # ---- floating props behind corgi ----
    bone(128, 238, 96, -0.6)
    bone(128, 238, 96, -0.6, C('#fff4dc'))
    droplet(205, 150, 13)
    droplet(920, 660, 15)
    droplet(150, 640, 11)
    sparkle(240, 330, 14, C('#ffe9a8'))
    sparkle(940, 860, 16, C('#ffe9a8'))
    sparkle(90, 470, 11, C('#ffffff'))

    # ---- corgi: backpack + suit body (tilted, floating) ----
    # oxygen backpack peeking out on the left
    rrect(185, 650, 130, 250, 42, C('#2e7d8c'))
    rrect(185, 650, 104, 224, 34, C('#3a97a8'))
    ellipse(160, 590, 26, 78, C('#cfe4ef'))
    ellipse(212, 590, 26, 78, C('#a9c9da'))
    circle(160, 512, 15, C('#e86a4e')); circle(212, 512, 15, C('#f2b33d'))
    bez((230, 560), (300, 520), (300, 640), (345, 665), 13, C('#5d7d92'))
    bez((230, 560), (300, 520), (300, 640), (345, 665), 6, C('#9fc2d4'))

    # legs kicking in zero-g (drawn before torso)
    # left leg bent down-left, right leg kicked right
    polyline([(320, 800), (250, 875), (185, 860)], 74, C('#e8eef2'))
    polyline([(320, 800), (250, 875), (185, 860)], 74, C('#000000'), 0)
    polyline([(470, 815), (565, 880), (640, 845)], 74, C('#e8eef2'))
    line(232, 872, 208, 867, 76, C('#f28c3c'))   # orange cuff
    line(592, 868, 618, 855, 76, C('#f28c3c'))
    ellipse(168, 858, 52, 34, C('#e86a4e'))      # boots
    ellipse(168, 850, 46, 26, C('#f28c3c'))
    ellipse(662, 838, 54, 34, C('#e86a4e'))
    ellipse(662, 830, 48, 26, C('#f28c3c'))
    line(140, 872, 196, 872, 9, C('#8c3b24'))
    line(634, 852, 690, 852, 9, C('#8c3b24'))

    # torso
    ellipse(392, 695, 205, 178, C('#dbe6ee'))
    ellipse(392, 682, 205, 178, C('#f4f8fb'))
    ellipse(392, 735, 150, 118, C('#e8eef2'))    # belly shading
    ellipse(392, 722, 150, 118, C('#ffffff'))
    ellipse_ring(392, 688, 203, 176, 6, C('#a9c2d2'), 200, 0, 360)
    # suit seams + orange waist stripe
    ring(392, 682, 196, 5, C('#b9ccd8'), 255, 20, 160)
    bez((215, 760), (330, 815), (460, 815), (565, 745), 16, C('#f28c3c'))
    # chest control panel
    rrect(392, 698, 168, 128, 22, C('#173f5f'))
    rrect(392, 698, 150, 110, 18, C('#1d527a'))
    circle(345, 670, 21, C('#0d2236')); circle(345, 670, 16, C('#cfeaff'))
    line(345, 670, 356, 658, 5, C('#e86a4e'))
    for i, col in enumerate(('#ff5d4d', '#ffd23d', '#57d977', '#4db2ff')):
        circle(398 + i * 30, 670, 11, C('#0d2236'))
        circle(398 + i * 30, 670, 8, C(col))
        circle(395 + i * 30, 667, 3, C('#ffffff'))
    for i in range(4):
        rrect(345 + i * 34, 718, 24, 14, 6, C('#7fd4ff') if i % 2 else C('#ffcf5c'))
    text('SS', 352, 732, 20, C('#cfeaff'), 4)
    # mission patch: bone badge
    circle(268, 668, 34, C('#e86a4e'))
    circle(268, 668, 28, C('#ffd23d'))
    bone(268, 668, 38, -0.5, C('#8c3b24'))

    # left arm waving out for balance
    polyline([(240, 640), (150, 590), (108, 505)], 66, C('#e8eef2'))
    line(134, 556, 124, 532, 68, C('#f28c3c'))
    circle(104, 488, 40, C('#e8862e'))           # paw
    circle(104, 488, 34, C('#f6a83e'))
    for (tx, ty) in [(76, 462), (104, 452), (132, 462)]:
        circle(tx, ty, 15, C('#f6a83e'))
    ellipse(104, 498, 17, 13, C('#ffd9a8'))      # paw pad
    for (tx, ty) in [(82, 478), (104, 472), (126, 478)]:
        ellipse(tx, ty, 7, 9, C('#e88ca0'))

    # ---- head inside helmet ----
    # ears (big corgi triangles, rounded)
    poly([(278, 420), (252, 238), (268, 212), (300, 228), (368, 348)], C('#e8862e'))
    poly([(492, 420), (518, 238), (502, 212), (470, 228), (402, 348)], C('#e8862e'))
    poly([(292, 390), (278, 262), (292, 250), (338, 340)], C('#f6a83e'))
    poly([(478, 390), (492, 262), (478, 250), (432, 340)], C('#f6a83e'))
    poly([(298, 368), (290, 282), (326, 338)], C('#f4a7b9'))
    poly([(472, 368), (480, 282), (444, 338)], C('#f4a7b9'))
    # face
    ellipse(385, 448, 162, 142, C('#e8862e'))
    ellipse(385, 440, 162, 142, C('#f6a83e'))
    # cream blaze up the forehead
    poly([(385, 300), (425, 400), (415, 500), (355, 500), (345, 400)], C('#fff1da'))
    ellipse(385, 340, 42, 52, C('#fff1da'))
    # cream cheeks / muzzle
    ellipse(300, 505, 78, 62, C('#fff1da'))
    ellipse(470, 505, 78, 62, C('#fff1da'))
    ellipse(385, 522, 92, 66, C('#fff6e6'))
    # blush
    ellipse(272, 492, 30, 17, C('#ff9d9d'), 190)
    ellipse(498, 492, 30, 17, C('#ff9d9d'), 190)
    # happy raised brows
    bez((292, 402), (318, 384), (348, 384), (366, 400), 9, C('#8c4a1d'))
    bez((408, 400), (428, 384), (458, 384), (482, 402), 9, C('#8c4a1d'))
    # eyes looking right, toward the noodles
    for ex in (330, 442):
        ellipse(ex, 448, 30, 36, C('#ffffff'))
        ellipse(ex + 7, 450, 24, 32, C('#2b1a12'))
        circle(ex + 15, 436, 9, C('#ffffff'))
        circle(ex - 2, 462, 5, C('#ffffff'), 220)
    # nose
    ellipse(385, 502, 30, 22, C('#2b1a12'))
    ellipse(376, 494, 11, 7, C('#7a5a4a'))
    # open slurping mouth + tongue reaching for noodles
    ellipse(400, 552, 46, 34, C('#7a2e22'))
    ellipse(400, 560, 38, 26, C('#a83a2a'))
    ellipse(408, 578, 30, 17, C('#ff8fa3'))       # tongue
    ellipse(408, 572, 30, 12, C('#ffb3c2'))
    rect(372, 526, 20, 16, C('#ffffff'))          # tooth
    rect(398, 526, 18, 13, C('#ffffff'))
    # freckles
    for (fx, fy) in [(322, 520), (340, 532), (448, 520), (432, 534)]:
        circle(fx, fy, 4, C('#c97a35'))

    # helmet glass bubble over the head
    circle(385, 428, 216, C('#bfe6ff'), 34)
    ring(385, 428, 216, 13, C('#cfeaff'), 235)
    ring(385, 428, 207, 4, C('#ffffff'), 160)
    # collar ring at helmet base
    bez((205, 575), (300, 640), (475, 640), (565, 575), 30, C('#8fa9ba'))
    bez((205, 568), (300, 632), (475, 632), (565, 568), 12, C('#d7e5ee'))
    for bx in (255, 385, 515):
        circle(bx, 612 if bx == 385 else 592, 10, C('#5d7d92'))
        circle(bx - 3, (612 if bx == 385 else 592) - 3, 4, C('#eaf4fa'))
    # glass highlights
    bez((240, 330), (265, 262), (330, 228), (395, 222), 17, C('#ffffff'), 205)
    bez((252, 372), (262, 330), (282, 300), (305, 282), 9, C('#ffffff'), 150)
    circle(545, 330, 9, C('#ffffff'), 190)

    # ---- right arm + chopsticks ----
    polyline([(545, 650), (640, 610), (668, 545)], 66, C('#e8eef2'))
    line(650, 592, 660, 568, 68, C('#f28c3c'))
    # chopsticks first (paw grips over them)
    line(700, 470, 505, 545, 11, C('#8c5a2b'))
    line(712, 500, 512, 562, 11, C('#a06a33'))
    line(700, 470, 505, 545, 4, C('#c98d4e'))
    circle(672, 538, 40, C('#e8862e'))
    circle(672, 538, 34, C('#f6a83e'))
    for (tx, ty) in [(646, 512), (674, 503), (700, 514)]:
        circle(tx, ty, 15, C('#f6a83e'))
    ellipse(672, 548, 16, 12, C('#ffd9a8'))

    # ---- escaping noodles: cup -> chopsticks -> mouth ----
    noodle = C('#ffd23d'); noodle_d = C('#e8a91c')
    # main slurp strand into the mouth (over helmet glass = the gag:
    # it is stuck to the OUTSIDE of the bubble, tongue inside)
    bez((540, 520), (500, 500), (465, 520), (425, 548), 13, noodle_d)
    bez((540, 520), (500, 500), (465, 520), (425, 548), 8, noodle)
    bez((548, 545), (505, 545), (470, 560), (432, 562), 12, noodle_d)
    bez((548, 545), (505, 545), (470, 560), (432, 562), 7, noodle)
    # big loop drifting up and around the helmet
    bez((760, 640), (700, 470), (640, 380), (560, 330), 12, noodle_d)
    bez((760, 640), (700, 470), (640, 380), (560, 330), 7, noodle)
    bez((560, 330), (500, 285), (430, 300), (405, 345), 12, noodle_d)
    bez((560, 330), (500, 285), (430, 300), (405, 345), 7, noodle)
    circle(405, 352, 10, noodle)
    # strands from cup to chopstick tips
    bez((735, 655), (665, 600), (600, 560), (540, 532), 13, noodle_d)
    bez((735, 655), (665, 600), (600, 560), (540, 532), 8, noodle)
    bez((770, 650), (720, 575), (640, 540), (552, 552), 12, noodle_d)
    bez((770, 650), (720, 575), (640, 540), (552, 552), 7, noodle)
    bez((710, 660), (640, 650), (585, 610), (548, 575), 11, noodle_d)
    bez((710, 660), (640, 650), (585, 610), (548, 575), 6, noodle)
    # one rogue strand floating free, top right
    bez((835, 560), (880, 500), (845, 450), (890, 405), 11, noodle_d)
    bez((835, 560), (880, 500), (845, 450), (890, 405), 6, noodle)
    # broth droplets escaping with the noodles
    droplet(625, 455, 14); droplet(575, 395, 10); droplet(695, 520, 11)
    droplet(520, 470, 9); droplet(815, 600, 12); droplet(455, 300, 9)

    # ---- floating ramen cup ----
    cx, cy = 778, 742
    ellipse(cx + 8, cy + 128, 118, 26, C('#081626'), 90)   # soft shadow blob
    # cup body (slightly tilted trapezoid)
    poly([(cx - 118, cy - 78), (cx + 118, cy - 92), (cx + 88, cy + 118),
          (cx - 82, cy + 128)], C('#d63a2e'))
    poly([(cx - 118, cy - 78), (cx - 30, cy - 84), (cx - 22, cy + 124),
          (cx - 82, cy + 128)], C('#e8503f'))
    # white label band + text
    poly([(cx - 104, cy + 6), (cx + 106, cy - 8), (cx + 98, cy + 62),
          (cx - 96, cy + 74)], C('#fff6e6'))
    text('RAMEN', cx - 82, cy + 8, 44, C('#d63a2e'), 7)
    # little paw print on the cup
    ellipse(cx + 58, cy + 92, 17, 13, C('#ffd23d'))
    for (px, py) in [(cx + 36, cy + 76), (cx + 56, cy + 70), (cx + 76, cy + 76)]:
        ellipse(px, py, 8, 10, C('#ffd23d'))
    # rim + broth surface
    ellipse(cx, cy - 84, 122, 40, C('#8c241b'))
    ellipse(cx, cy - 88, 122, 40, C('#fff6e6'))
    ellipse(cx, cy - 88, 108, 33, C('#f2a541'))
    ellipse(cx, cy - 90, 108, 33, C('#f7b955'))
    # noodle mound
    for (nx, ny, nr) in [(cx - 55, cy - 98, 34), (cx, cy - 108, 40),
                         (cx + 55, cy - 98, 34), (cx - 25, cy - 118, 30),
                         (cx + 28, cy - 116, 30)]:
        circle(nx, ny, nr, noodle)
        ring(nx, ny, nr * 0.55, 6, noodle_d, 255, 200, 520)
    # half egg with yolk
    ellipse(cx - 62, cy - 112, 30, 22, C('#ffffff'))
    circle(cx - 62, cy - 114, 13, C('#ff9d1c'))
    circle(cx - 66, cy - 118, 4, C('#ffd98a'))
    # narutomaki swirl
    circle(cx + 66, cy - 118, 21, C('#ffffff'))
    ring(cx + 66, cy - 118, 12, 7, C('#ff8fa3'), 255, 0, 300)
    circle(cx + 66, cy - 118, 5, C('#ff8fa3'))
    # green onions
    for (gx, gy) in [(cx - 15, cy - 132), (cx + 18, cy - 128), (cx - 38, cy - 92),
                     (cx + 42, cy - 92), (cx + 2, cy - 100)]:
        ring(gx, gy, 7, 5, C('#3fae6a'))
    # steam curls (they drift sideways in zero-g)
    for (sx, sy) in [(cx - 60, cy - 165), (cx + 5, cy - 180), (cx + 65, cy - 160)]:
        bez((sx, sy + 34), (sx - 26, sy + 8), (sx + 26, sy - 14), (sx + 4, sy - 44),
            9, C('#ffffff'), 120)

    # ---- foreground sparkle + motion arcs ----
    ring(385, 560, 330, 6, C('#ffffff'), 70, 130, 175)
    ring(778, 742, 185, 6, C('#ffffff'), 70, -40, 25)
    sparkle(620, 240, 15, C('#ffe9a8'))
    sparkle(180, 830, 13, C('#ffffff'))
    # escaped toppings drifting away on their own
    circle(905, 330, 20, C('#ffffff'))
    ring(905, 330, 11, 7, C('#ff8fa3'), 255, 0, 300)
    circle(905, 330, 5, C('#ff8fa3'))
    ring(255, 120, 10, 6, C('#3fae6a'))
    ring(660, 140, 9, 6, C('#3fae6a'))
    ring(120, 760, 10, 6, C('#57bd74'))
    droplet(512, 268, 10)          # broth bead stuck to the helmet glass
    droplet(238, 430, 8)
    droplet(880, 800, 10)
    droplet(300, 180, 9)


def save_png(path):
    raw = bytearray()
    for y in range(W):
        raw.append(0)
        r0 = (2 * y) * S * 3
        r1 = (2 * y + 1) * S * 3
        for x in range(W):
            i0 = r0 + 6 * x; i1 = r1 + 6 * x
            raw.append((buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2)
            raw.append((buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] + buf[i1 + 4]) >> 2)
            raw.append((buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] + buf[i1 + 5]) >> 2)

    def chunk(tag, data):
        c = struct.pack('>I', len(data)) + tag + data
        return c + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)

    png = (b'\x89PNG\r\n\x1a\n'
           + chunk(b'IHDR', struct.pack('>IIBBBBB', W, W, 8, 2, 0, 0, 0))
           + chunk(b'IDAT', zlib.compress(bytes(raw), 9))
           + chunk(b'IEND', b''))
    with open(path, 'wb') as f:
        f.write(png)
    return len(png)


def main():
    draw()
    try:
        os.makedirs('/output', exist_ok=True)
        n = save_png('/output/entry.png')
        print(f'wrote /output/entry.png ({n} bytes)')
    except OSError:
        n = save_png('entry.png')
        print(f'wrote entry.png ({n} bytes)')


if __name__ == '__main__':
    main()
