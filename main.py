#!/usr/bin/env python3
"""One Image: The Fridge at 3 A.M. -- "Sunbathing Under the Bulb".

Pure-stdlib procedural render (math / os / struct / zlib only -- no Pillow,
no network, no external assets, no text anywhere in the image).

Scene: at 3 a.m. the food treats the fridge bulb as the sun and goes on
holiday on the shelf. An egg lies on a red/white striped beach towel wearing
oversized black sunglasses; a carrot stands under a tiny striped cocktail
umbrella; a milk carton sits up with a white sunscreen stripe across its
face and a tiny sunscreen bottle beside it. An analog wall clock (hands at
3:00, no digits) anchors the hour. Deep-navy fridge interior, warm amber
bulb-as-sun top centre with rays and a warm light pool on the shelf.

Output: exactly one file, $MAKEFUN_OUTPUT_DIR/entry.png (1024x1024),
deterministic (fixed constants, no randomness, no time).
"""

import math
import os
import struct
import zlib

W = 1024
H = 1024

OUT_DIR = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
OUT_PATH = os.path.join(OUT_DIR, "entry.png")

# ---------------------------------------------------------------- rasterizer

buf = bytearray(W * H * 3)


def _idx(x, y):
    return (y * W + x) * 3


def fill_row(x0, x1, y, color, alpha=1.0):
    """Fill one horizontal run [x0, x1] on row y (clamped)."""
    if y < 0 or y >= H:
        return
    x0 = max(0, x0)
    x1 = min(W - 1, x1)
    if x1 < x0:
        return
    n = x1 - x0 + 1
    i = _idx(x0, y)
    if alpha >= 1.0:
        buf[i:i + n * 3] = bytes(color) * n
    elif alpha > 0.0:
        ia = 1.0 - alpha
        r, g, b = color
        for k in range(n):
            j = i + k * 3
            buf[j] = int(r * alpha + buf[j] * ia + 0.5)
            buf[j + 1] = int(g * alpha + buf[j + 1] * ia + 0.5)
            buf[j + 2] = int(b * alpha + buf[j + 2] * ia + 0.5)


def fill_rect(x0, y0, x1, y1, color, alpha=1.0):
    for y in range(max(0, y0), min(H - 1, y1) + 1):
        fill_row(x0, x1, y, color, alpha)


def vgrad(x0, y0, x1, y1, top, bottom):
    """Vertical linear gradient fill of a rectangle."""
    span = max(1, y1 - y0)
    for y in range(max(0, y0), min(H - 1, y1) + 1):
        t = (y - y0) / span
        c = tuple(int(top[k] + (bottom[k] - top[k]) * t + 0.5) for k in range(3))
        fill_row(x0, x1, y, c)


def fill_ellipse(cx, cy, rx, ry, color, alpha=1.0):
    for y in range(max(0, cy - ry), min(H - 1, cy + ry) + 1):
        dy = (y - cy) / ry
        dx = rx * math.sqrt(max(0.0, 1.0 - dy * dy))
        fill_row(int(math.ceil(cx - dx)), int(math.floor(cx + dx)), y, color, alpha)


def fill_circle(cx, cy, r, color, alpha=1.0):
    fill_ellipse(cx, cy, r, r, color, alpha)


def fill_poly(pts, color, alpha=1.0):
    """Scanline polygon fill (even-odd)."""
    ys = [p[1] for p in pts]
    y0 = max(0, int(math.ceil(min(ys))))
    y1 = min(H - 1, int(math.floor(max(ys))))
    n = len(pts)
    for y in range(y0, y1 + 1):
        xs = []
        for i in range(n):
            x0, yp0 = pts[i]
            x1, yp1 = pts[(i + 1) % n]
            if (yp0 <= y < yp1) or (yp1 <= y < yp0):
                t = (y - yp0) / (yp1 - yp0)
                xs.append(x0 + t * (x1 - x0))
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            fill_row(int(math.ceil(xs[k])), int(math.floor(xs[k + 1])), y, color, alpha)


def rounded_rect(x0, y0, x1, y1, r, color, alpha=1.0):
    fill_rect(x0 + r, y0, x1 - r, y1, color, alpha)
    fill_rect(x0, y0 + r, x1, y1 - r, color, alpha)
    fill_circle(x0 + r, y0 + r, r, color, alpha)
    fill_circle(x1 - r, y0 + r, r, color, alpha)
    fill_circle(x0 + r, y1 - r, r, color, alpha)
    fill_circle(x1 - r, y1 - r, r, color, alpha)


def thick_line(x0, y0, x1, y1, w, color, alpha=1.0):
    """Thick line drawn as stamped circles along the segment."""
    dx = x1 - x0
    dy = y1 - y0
    length = math.hypot(dx, dy)
    steps = max(1, int(length / max(2.0, w / 3.0)))
    r = w / 2.0
    ri = int(math.ceil(r))
    for s in range(steps + 1):
        t = s / steps
        fill_circle(int(x0 + dx * t), int(y0 + dy * t), ri, color, alpha)


def arc(cx, cy, rx, ry, a0deg, a1deg, w, color, alpha=1.0):
    """Arc (angles in degrees, 0 = +x, positive = clockwise in screen space)."""
    steps = max(4, int(abs(a1deg - a0deg) / 6.0))
    prev = None
    for s in range(steps + 1):
        a = math.radians(a0deg + (a1deg - a0deg) * s / steps)
        px = int(cx + rx * math.cos(a))
        py = int(cy + ry * math.sin(a))
        if prev is not None:
            thick_line(prev[0], prev[1], px, py, w, color, alpha)
        prev = (px, py)


def glow(cx, cy, rx, ry, color, strength):
    """Radial warm wash: analytic (1 - d^2)^2 falloff inside a bounded box."""
    x0 = max(0, cx - rx)
    x1 = min(W - 1, cx + rx)
    y0 = max(0, cy - ry)
    y1 = min(H - 1, cy + ry)
    r, g, b = color
    for y in range(y0, y1 + 1):
        dy = (y - cy) / ry
        base = y * W
        for x in range(x0, x1 + 1):
            dx = (x - cx) / rx
            d2 = dx * dx + dy * dy
            if d2 >= 1.0:
                continue
            f = 1.0 - d2
            a = f * f * strength
            ia = 1.0 - a
            i = (base + x) * 3
            buf[i] = int(r * a + buf[i] * ia + 0.5)
            buf[i + 1] = int(g * a + buf[i + 1] * ia + 0.5)
            buf[i + 2] = int(b * a + buf[i + 2] * ia + 0.5)


def vignette():
    """Darken the corners with a cheap linear falloff (full-image pass)."""
    for y in range(H):
        ny = (y - 512) / 512.0
        row = y * W
        for x in range(W):
            nx = (x - 512) / 512.0
            nd = nx * nx + ny * ny
            if nd <= 0.5:
                continue
            f = 1.0 - 0.32 * (nd - 0.5)
            i = (row + x) * 3
            buf[i] = int(buf[i] * f)
            buf[i + 1] = int(buf[i + 1] * f)
            buf[i + 2] = int(buf[i + 2] * f)


# ---------------------------------------------------------------- palette

NAVY_TOP = (10, 20, 36)
NAVY_BOT = (26, 46, 71)
WALL = (8, 16, 29)
SHELF = (29, 50, 73)
SHELF_HI = (46, 74, 102)
SHELF_FACE = (24, 42, 62)
LOWER = (13, 25, 42)
SEAL = (36, 56, 79)
SEAL_HI = (58, 86, 116)
JAR = (14, 28, 46)
JAR_LID = (27, 48, 73)
AMBER = (255, 196, 107)
AMBER_DEEP = (255, 158, 61)
BULB_CORE = (255, 210, 122)
BULB_HOT = (255, 233, 168)
FIXTURE = (42, 54, 70)
RED = (228, 87, 46)
RED_DARK = (180, 60, 40)
WHITE = (255, 246, 232)
CREAM = (237, 230, 214)
BLACK = (17, 17, 17)
ORANGE = (244, 132, 43)
ORANGE_DARK = (217, 106, 26)
LEAF = (74, 140, 74)
LEAF_DARK = (52, 110, 60)
BLUE = (42, 111, 168)
CARTON = (244, 241, 232)
CARTON_SHADE = (232, 228, 216)
BLUSH = (244, 150, 130)


# ---------------------------------------------------------------- scene pieces

def draw_jar(x, base_y, w, h):
    """Dark jar silhouette sitting on a shelf (base_y = shelf top)."""
    rounded_rect(x, base_y - h, x + w, base_y, 10, JAR)
    fill_rect(x + 3, base_y - h - 12, x + w - 3, base_y - h, JAR_LID)
    fill_rect(x + 6, base_y - h + 6, x + 9, base_y - 6, (38, 62, 88), 0.55)


def draw_clock(cx, cy, r):
    """Analog wall clock, hands at 3:00 (minute up, hour right). No digits."""
    fill_circle(cx, cy, r + 6, (31, 42, 56))
    fill_circle(cx, cy, r, CREAM)
    for k in range(12):
        a = math.radians(k * 30.0)
        x0 = int(cx + (r - 10) * math.sin(a))
        y0 = int(cy - (r - 10) * math.cos(a))
        x1 = int(cx + (r - 3) * math.sin(a))
        y1 = int(cy - (r - 3) * math.cos(a))
        thick_line(x0, y0, x1, y1, 3, (31, 42, 56))
    # minute hand: up (12). hour hand: right (3).
    thick_line(cx, cy, cx, cy - r + 16, 6, BLACK)
    thick_line(cx, cy, cx + r - 26, cy, 8, BLACK)
    fill_circle(cx, cy, 6, BLACK)


def draw_bulb(cx, cy):
    """Fridge bulb as the sun: fixture, 12 rays, glowing bulb."""
    for k in range(12):
        a = math.radians(k * 30.0)
        x0 = int(cx + 82 * math.cos(a))
        y0 = int(cy + 82 * math.sin(a))
        x1 = int(cx + 140 * math.cos(a))
        y1 = int(cy + 140 * math.sin(a))
        thick_line(x0, y0, x1, y1, 10, AMBER, 0.85)
    rounded_rect(cx - 50, cy - 110, cx + 50, cy - 56, 10, FIXTURE)
    fill_rect(cx - 20, cy - 64, cx + 20, cy - 44, (30, 40, 54))
    fill_circle(cx, cy, 58, AMBER_DEEP)
    fill_circle(cx, cy, 40, BULB_CORE)
    fill_circle(cx, cy, 24, BULB_HOT)
    fill_circle(cx - 18, cy - 20, 10, WHITE, 0.9)


def draw_towel():
    """Striped beach towel in shallow perspective on the shelf."""
    top_l, top_r = (250, 712), (774, 712)
    bot_l, bot_r = (164, 950), (860, 950)
    bands = 7
    for i in range(bands):
        t0 = i / bands
        t1 = (i + 1) / bands

        def lerp(p, q, t):
            return (int(p[0] + (q[0] - p[0]) * t), int(p[1] + (q[1] - p[1]) * t))

        quad = [lerp(top_l, bot_l, t0), lerp(top_r, bot_r, t0),
                lerp(top_r, bot_r, t1), lerp(top_l, bot_l, t1)]
        fill_poly(quad, RED if i % 2 == 0 else WHITE)
    thick_line(top_l[0], top_l[1], top_r[0], top_r[1], 6, RED_DARK)
    thick_line(bot_l[0], bot_l[1], bot_r[0], bot_r[1], 6, RED_DARK)
    thick_line(top_l[0], top_l[1], bot_l[0], bot_l[1], 6, RED_DARK)
    thick_line(top_r[0], top_r[1], bot_r[0], bot_r[1], 6, RED_DARK)


def draw_egg(cx, cy):
    """Egg lying on the towel, oversized black sunglasses, tiny smile."""
    fill_ellipse(cx, cy, 100, 64, WHITE)
    fill_ellipse(cx, cy + 18, 78, 38, (232, 217, 184), 0.35)
    # sunglasses
    fill_ellipse(cx - 50, cy - 16, 40, 30, BLACK)
    fill_ellipse(cx + 50, cy - 16, 40, 30, BLACK)
    thick_line(cx - 10, cy - 16, cx + 10, cy - 16, 8, BLACK)
    thick_line(cx - 90, cy - 16, cx - 108, cy - 24, 7, BLACK)
    thick_line(cx + 90, cy - 16, cx + 108, cy - 24, 7, BLACK)
    fill_ellipse(cx - 62, cy - 26, 10, 6, WHITE, 0.85)
    fill_ellipse(cx + 38, cy - 26, 10, 6, WHITE, 0.85)
    # blush + tiny smile
    fill_ellipse(cx - 76, cy + 12, 12, 7, BLUSH, 0.6)
    fill_ellipse(cx + 76, cy + 12, 12, 7, BLUSH, 0.6)
    arc(cx, cy + 24, 16, 10, 15, 165, 5, BLACK)


def draw_carrot(bx, base_y):
    """Carrot standing under a striped cocktail umbrella."""
    # leaves
    thick_line(bx, base_y - 210, bx - 26, base_y - 258, 12, LEAF)
    thick_line(bx, base_y - 210, bx, base_y - 266, 12, LEAF_DARK)
    thick_line(bx, base_y - 210, bx + 26, base_y - 256, 12, LEAF)
    # body: tapered, tip at the bottom
    fill_poly([(bx - 27, base_y - 212), (bx + 27, base_y - 212),
               (bx + 13, base_y - 32), (bx, base_y), (bx - 13, base_y - 32)],
              ORANGE)
    arc(bx, base_y - 110, 24, 9, 200, 340, 6, ORANGE_DARK, 0.85)
    arc(bx, base_y - 70, 18, 8, 200, 340, 6, ORANGE_DARK, 0.85)
    # umbrella: pole + striped fan canopy
    thick_line(bx, base_y - 212, bx, base_y - 330, 6, (120, 90, 60))
    ax, ay, rx, ry = bx, base_y - 330, 118, 62
    for i in range(8):
        a0 = 180 + i * 22.5
        a1 = 180 + (i + 1) * 22.5
        pts = [(ax, ay)]
        for s in range(5):
            a = math.radians(a0 + (a1 - a0) * s / 4.0)
            pts.append((int(ax + rx * math.cos(a)), int(ay + ry * math.sin(a))))
        fill_poly(pts, RED if i % 2 == 0 else WHITE)
        # scalloped rim bead at the wedge edge
        a = math.radians(a1)
        fill_circle(int(ax + rx * math.cos(a)), int(ay + ry * math.sin(a)),
                    9, RED if i % 2 == 0 else WHITE)
    fill_circle(bx, ay - ry, 7, RED)


def draw_milk(x0, y_top, x1, y_bot):
    """Milk carton sitting up, white sunscreen stripe, tiny smile."""
    rounded_rect(x0, y_top, x1, y_bot, 12, CARTON)
    # gable roof
    mx = (x0 + x1) // 2
    fill_poly([(x0, y_top), (x1, y_top), (mx, y_top - 54)], CARTON_SHADE)
    thick_line(mx, y_top - 54, mx, y_top, 3, (201, 194, 178))
    # blue label band
    fill_rect(x0, y_bot - 52, x1, y_bot - 18, BLUE)
    # face: eyes, sunscreen stripe across the "nose", smile
    fill_circle(mx - 17, y_top + 42, 6, BLACK)
    fill_circle(mx + 17, y_top + 42, 6, BLACK)
    fill_poly([(x0 + 7, y_top + 62), (x1 - 7, y_top + 56),
               (x1 - 7, y_top + 82), (x0 + 7, y_top + 88)], WHITE)
    arc(mx, y_top + 112, 16, 10, 15, 165, 5, BLACK)


def draw_sunscreen(x0, y0, x1, y1):
    """Tiny sunscreen bottle beside the milk carton."""
    rounded_rect(x0, y0, x1, y1, 8, WHITE)
    fill_rect(x0 + 10, y0 - 16, x1 - 10, y0 + 2, ORANGE)
    fill_rect(x0, y0 + 26, x1, y0 + 44, RED)


def draw_scene():
    # back wall: deep-navy vertical gradient + darker side walls
    vgrad(0, 0, W - 1, H - 1, NAVY_TOP, NAVY_BOT)
    fill_poly([(0, 0), (96, 0), (64, H - 1), (0, H - 1)], WALL)
    fill_poly([(W - 1, 0), (928, 0), (960, H - 1), (W - 1, H - 1)], WALL)
    # door-seal edge, right
    fill_rect(988, 0, W - 1, H - 1, SEAL)
    fill_rect(984, 0, 988, H - 1, SEAL_HI)

    # upper shelf + jar silhouettes in shadow
    fill_rect(0, 330, W - 1, 354, SHELF)
    fill_rect(0, 330, W - 1, 334, SHELF_HI)
    draw_jar(120, 330, 52, 78)
    draw_jar(190, 330, 60, 96)
    draw_jar(265, 330, 48, 66)
    draw_jar(760, 330, 56, 88)
    draw_jar(835, 330, 50, 70)
    draw_jar(905, 330, 62, 100)

    # main shelf: face band + lower dark wall + shadow jars at the edges
    fill_rect(0, 700, W - 1, 756, SHELF_FACE)
    fill_rect(0, 700, W - 1, 706, SHELF_HI)
    fill_rect(0, 756, W - 1, H - 1, LOWER)
    draw_jar(48, 700, 56, 60)
    draw_jar(920, 700, 60, 72)

    # the beach: striped towel on the shelf
    draw_towel()

    # warm light pool on the shelf under the bulb
    glow(512, 830, 400, 120, (255, 180, 90), 0.30)
    # warm glow wash from the bulb over the upper wall
    glow(512, 160, 340, 330, (255, 179, 92), 0.42)

    # 3 a.m. anchor: analog clock, top-left
    draw_clock(150, 150, 60)

    # the sun: fridge bulb, top centre
    draw_bulb(512, 168)

    # the holidaymakers
    draw_milk(255, 700, 355, 880)
    draw_sunscreen(200, 822, 240, 880)
    draw_egg(455, 838)
    draw_carrot(715, 878)

    vignette()


# ---------------------------------------------------------------- PNG encoder

def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    return out + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)


def png_bytes():
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    raw = bytearray()
    for y in range(H):
        raw.append(0)  # filter: None
        raw += buf[y * W * 3:(y + 1) * W * 3]
    idat = zlib.compress(bytes(raw), 6)
    return (b"\x89PNG\r\n\x1a\n"
            + _chunk(b"IHDR", ihdr)
            + _chunk(b"IDAT", idat)
            + _chunk(b"IEND", b""))


def main():
    draw_scene()
    data = png_bytes()
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(OUT_PATH, "wb") as f:
        f.write(data)
    os.chmod(OUT_PATH, 0o644)


if __name__ == "__main__":
    main()
