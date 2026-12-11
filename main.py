#!/usr/bin/env python3
"""One Image: The Fridge at 3 A.M. — "Sunbathing Under the Bulb".

Procedural entry image, drawn entirely at runtime with Pillow.
No network, no external assets, no randomness, no text.

The joke: the fridge bulb is the food's sun. At 3 a.m. the food is on
holiday on the shelf — an egg sunbathing on a striped beach towel in
oversized sunglasses, a carrot under a cocktail umbrella, and a milk
carton with a sunscreen stripe on its face. A small analog clock on the
back wall reads 3:00.

Output: 1024x1024 PNG to ./entry.png and /output/entry.png.
Deterministic: identical bytes on every run.
"""

import math
import os

from PIL import Image, ImageDraw, ImageFilter

S = 2  # supersampling factor; draw at 2048, downscale to 1024
W = 1024 * S
H = 1024 * S

# Palette (locked by the brief)
NAVY_DEEP = (8, 16, 32)
NAVY = (11, 22, 38)
NAVY_WALL = (18, 35, 58)
NAVY_WALL_LIT = (38, 60, 88)
AMBER = (255, 196, 107)
AMBER_DEEP = (255, 158, 61)
BULB_CORE = (255, 240, 200)
RED = (228, 87, 46)
WHITE = (255, 255, 255)
CREAM = (255, 246, 232)
ORANGE = (244, 132, 43)
ORANGE_DARK = (214, 104, 26)
GREEN = (74, 160, 90)
BLUE = (52, 120, 180)
BLACK = (10, 10, 14)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def vgrad(draw, box, top, bottom):
    """Vertical gradient fill inside box."""
    x0, y0, x1, y1 = box
    for y in range(y0, y1):
        t = (y - y0) / max(1, y1 - y0)
        draw.line([(x0, y), (x1, y)], fill=lerp(top, bottom, t))


def soft_ellipse(base, box, color, alpha, blur=0):
    """Draw a translucent ellipse onto base image."""
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.ellipse(box, fill=color + (alpha,))
    if blur:
        layer = layer.filter(ImageFilter.GaussianBlur(blur))
    base.alpha_composite(layer)


def soft_poly(base, points, color, alpha, blur=0):
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.polygon(points, fill=color + (alpha,))
    if blur:
        layer = layer.filter(ImageFilter.GaussianBlur(blur))
    base.alpha_composite(layer)


def draw_clock(d, cx, cy, r):
    """Small analog wall clock, hands at 3:00. No digits, no text."""
    # rim + face
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(30, 42, 60),
              outline=(200, 210, 225), width=6 * S)
    d.ellipse([cx - r + 10 * S, cy - r + 10 * S, cx + r - 10 * S,
               cy + r - 10 * S], fill=(235, 240, 245))
    # tick marks
    for i in range(12):
        a = math.radians(i * 30)
        r1 = r - 22 * S
        r2 = r - 34 * S
        w = 5 * S if i % 3 == 0 else 3 * S
        d.line([(cx + r1 * math.sin(a), cy - r1 * math.cos(a)),
                (cx + r2 * math.sin(a), cy - r2 * math.cos(a))],
               fill=(40, 50, 65), width=w)
    # hour hand -> 3 o'clock (right), minute hand -> 12 (up)
    d.line([(cx, cy), (cx + (r - 45 * S), cy)], fill=(25, 32, 45),
           width=9 * S)
    d.line([(cx, cy), (cx, cy - (r - 35 * S))], fill=(25, 32, 45),
           width=7 * S)
    d.ellipse([cx - 9 * S, cy - 9 * S, cx + 9 * S, cy + 9 * S],
              fill=(25, 32, 45))


def draw_bulb(d, base, cx, cy):
    """Bulb fixture + glowing bulb + sun rays. Brightest element."""
    # ceiling fixture mount
    d.rounded_rectangle([cx - 150 * S, cy - 150 * S, cx + 150 * S,
                         cy - 105 * S], radius=18 * S, fill=(38, 48, 62))
    d.rectangle([cx - 90 * S, cy - 108 * S, cx + 90 * S, cy - 78 * S],
                fill=(22, 30, 44))
    # sun rays (short, warm, behind the bulb)
    for i in range(12):
        a = math.radians(i * 30 + 15)
        r1 = 118 * S
        r2 = 168 * S if i % 2 == 0 else 148 * S
        tip_w = 26 * S
        px, py = math.sin(a), -math.cos(a)
        qx, qy = math.cos(a), math.sin(a)
        base_xy = (cx + px * r1, cy + py * r1)
        tip = (cx + px * r2, cy + py * r2)
        left = (base_xy[0] + qx * tip_w, base_xy[1] + qy * tip_w)
        right = (base_xy[0] - qx * tip_w, base_xy[1] - qy * tip_w)
        soft_poly(base, [left, tip, right], AMBER_DEEP, 200)
    # halo: layered translucent ellipses
    for rr, al in ((260, 26), (210, 40), (165, 60)):
        soft_ellipse(base, [cx - rr * S, cy - rr * S, cx + rr * S,
                            cy + rr * S], AMBER, al, blur=18 * S)
    # bulb glass: outer glow ring + bright core
    d.ellipse([cx - 105 * S, cy - 105 * S, cx + 105 * S, cy + 105 * S],
              fill=AMBER_DEEP)
    d.ellipse([cx - 88 * S, cy - 88 * S, cx + 88 * S, cy + 88 * S],
              fill=AMBER)
    d.ellipse([cx - 62 * S, cy - 62 * S, cx + 62 * S, cy + 62 * S],
              fill=BULB_CORE)
    # filament hint
    d.arc([cx - 34 * S, cy - 30 * S, cx + 34 * S, cy + 34 * S],
          start=200, end=340, fill=(255, 170, 60), width=7 * S)
    # socket neck
    d.rectangle([cx - 42 * S, cy - 118 * S, cx + 42 * S, cy - 88 * S],
                fill=(52, 62, 78))


def draw_umbrella(d, x, top_y, stick_bottom):
    """Striped cocktail umbrella: scalloped canopy + thin stick."""
    # stick
    d.line([(x, top_y), (x, stick_bottom)], fill=(210, 180, 140),
           width=8 * S)
    r = 150 * S
    cx, cy = x, top_y
    # canopy: alternating red/white pie wedges
    for i in range(8):
        a0 = 180 + i * 22.5
        col = RED if i % 2 == 0 else WHITE
        d.pieslice([cx - r, cy - r, cx + r, cy + r], start=a0,
                   end=a0 + 22.5, fill=col)
    # scalloped rim: small circles along the arc
    for i in range(9):
        a = math.radians(180 + i * 22.5)
        sx = cx + r * math.cos(a)
        sy = cy + r * math.sin(a) * 0.96
        d.ellipse([sx - 16 * S, sy - 12 * S, sx + 16 * S, sy + 12 * S],
                  fill=RED if i % 2 == 0 else WHITE)
    # canopy outline + tip
    d.arc([cx - r, cy - r, cx + r, cy + r], start=180, end=360,
          fill=(120, 50, 30), width=6 * S)
    d.ellipse([cx - 10 * S, cy - r - 16 * S, cx + 10 * S, cy - r + 16 * S],
              fill=(120, 50, 30))


def draw_egg(d, cx, cy, rx, ry):
    """Egg lying on its side, oversized sunglasses, tiny smile."""
    # soft contact shadow under egg
    d.ellipse([cx - rx, cy + ry - 26 * S, cx + rx, cy + ry + 26 * S],
              fill=(0, 0, 0, 0))  # placeholder no-op keep order
    # body
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=CREAM,
              outline=(214, 190, 160), width=5 * S)
    # warm rim light on the bulb side (top)
    d.arc([cx - rx + 12 * S, cy - ry + 10 * S, cx + rx - 12 * S,
           cy + ry - 30 * S], start=200, end=340, fill=(255, 205, 140),
          width=14 * S)
    # oversized sunglasses: two big black lenses + bridge + arms
    ly = cy - ry * 0.42
    lw, lh = 118 * S, 82 * S
    gap = 34 * S
    for sx in (cx - gap - lw, cx + gap):
        d.rounded_rectangle([sx, ly - lh / 2, sx + lw, ly + lh / 2],
                            radius=34 * S, fill=BLACK)
        # lens shine
        d.line([(sx + 22 * S, ly + lh / 2 - 18 * S),
                (sx + lw - 30 * S, ly - lh / 2 + 22 * S)],
               fill=(120, 130, 145), width=9 * S)
    d.line([(cx - gap, ly), (cx + gap, ly)], fill=BLACK, width=14 * S)
    d.line([(cx - gap - lw, ly), (cx - gap - lw - 52 * S, ly - 26 * S)],
           fill=BLACK, width=12 * S)
    d.line([(cx + gap + lw, ly), (cx + gap + lw + 52 * S, ly - 26 * S)],
           fill=BLACK, width=12 * S)
    # tiny contented smile below the glasses
    d.arc([cx - 46 * S, cy + ry * 0.18, cx + 46 * S, cy + ry * 0.62],
          start=15, end=165, fill=(150, 110, 85), width=8 * S)


def draw_carrot(d, cx, base_y):
    """Carrot standing upright, green leafy top."""
    top_y = base_y - 300 * S
    # leaves
    for dx, tilt, ln in ((-52, -28, 120), (-14, -8, 150), (26, 12, 140),
                         (58, 30, 105)):
        lx = cx + dx * S
        d.polygon([(lx, top_y + 30 * S),
                   (lx + tilt * S, top_y - ln * S),
                   (lx + 26 * S, top_y + 26 * S)], fill=GREEN)
    d.polygon([(cx - 30 * S, top_y + 44 * S), (cx + 30 * S, top_y + 44 * S),
               (cx + 12 * S, top_y + 6 * S), (cx - 12 * S, top_y + 6 * S)],
              fill=(46, 120, 66))
    # tapered body
    d.polygon([(cx - 78 * S, top_y + 40 * S), (cx + 78 * S, top_y + 40 * S),
               (cx + 16 * S, base_y), (cx - 16 * S, base_y)],
              fill=ORANGE)
    # ridge lines
    for i, yy in enumerate((0.35, 0.55, 0.75)):
        y = top_y + (base_y - top_y) * yy
        half = 78 * S * (1 - yy) + 16 * S * yy
        d.line([(cx - half + 18 * S, y), (cx + half - 18 * S, y)],
               fill=ORANGE_DARK, width=7 * S)
    # happy closed eyes + smile
    ey = top_y + 108 * S
    for ex in (cx - 34 * S, cx + 34 * S):
        d.arc([ex - 16 * S, ey - 12 * S, ex + 16 * S, ey + 12 * S],
              start=180, end=360, fill=(120, 60, 10), width=7 * S)
    d.arc([cx - 26 * S, ey + 26 * S, cx + 26 * S, ey + 58 * S],
          start=15, end=165, fill=(120, 60, 10), width=7 * S)


def draw_milk(d, x0, y0, x1, y1):
    """Milk carton with a white sunscreen stripe across its face.

    All features placed as fractions of the carton height so they
    always land on the carton body.
    """
    h = y1 - y0
    # gable top
    d.polygon([(x0, y0 + 0.14 * h), (x1, y0 + 0.14 * h),
               ((x0 + x1) / 2 + 60 * S, y0),
               ((x0 + x1) / 2 - 60 * S, y0)], fill=(225, 235, 245))
    d.polygon([(x0, y0 + 0.14 * h), (x1, y0 + 0.14 * h),
               ((x0 + x1) / 2 + 60 * S, y0)],
              fill=(205, 218, 232))
    # body
    d.rectangle([x0, y0 + 0.14 * h, x1, y1], fill=(245, 248, 252),
                outline=(190, 200, 212), width=4 * S)
    # blue band
    d.rectangle([x0, y0 + 0.22 * h, x1, y0 + 0.34 * h], fill=BLUE)
    # face: eyes above the stripe, smile below
    cx = (x0 + x1) / 2
    ey = y0 + 0.52 * h
    for ex in (cx - 52 * S, cx + 52 * S):
        d.ellipse([ex - 13 * S, ey - 15 * S, ex + 13 * S, ey + 15 * S],
                  fill=(30, 40, 55))
    # sunscreen stripe: thick white band across the "nose"
    sy = y0 + 0.62 * h
    d.rounded_rectangle([x0 + 22 * S, sy, x1 - 22 * S, sy + 0.10 * h],
                        radius=24 * S, fill=WHITE,
                        outline=(200, 205, 210), width=3 * S)
    d.arc([cx - 34 * S, sy + 0.13 * h, cx + 34 * S, sy + 0.21 * h],
          start=15, end=165, fill=(30, 40, 55), width=7 * S)
    # warm rim light on the bulb side
    d.line([(x0 + 6 * S, y0 + 0.16 * h), (x0 + 6 * S, y1 - 10 * S)],
           fill=(255, 205, 140), width=8 * S)


def draw_sunscreen_bottle(d, x, base_y):
    """Tiny sunscreen bottle beside the milk carton."""
    w, h = 64 * S, 120 * S
    d.rounded_rectangle([x, base_y - h, x + w, base_y], radius=16 * S,
                        fill=WHITE, outline=(190, 195, 200), width=4 * S)
    d.rectangle([x + 16 * S, base_y - h - 34 * S, x + w - 16 * S,
                 base_y - h + 6 * S], fill=(255, 140, 60))
    d.rectangle([x + 8 * S, base_y - h + 34 * S, x + w - 8 * S,
                 base_y - h + 62 * S], fill=(255, 140, 60))


def build():
    img = Image.new("RGBA", (W, H), NAVY_DEEP + (255,))
    d = ImageDraw.Draw(img)

    # --- back wall gradient (colder at edges, warmer near bulb) ---
    vgrad(d, (0, 0, W, H), (10, 20, 38), (16, 30, 52))
    soft_ellipse(img, [W * 0.18, -H * 0.12, W * 0.82, H * 0.42],
                 (70, 105, 150), 60, blur=60 * S)

    # --- side walls: darker, with a door-seal edge on the right ---
    d.polygon([(0, 0), (150 * S, 0), (110 * S, H), (0, H)], fill=(6, 12, 24))
    d.polygon([(W, 0), (W - 150 * S, 0), (W - 110 * S, H), (W, H)],
              fill=(6, 12, 24))
    d.line([(W - 150 * S, 0), (W - 110 * S, H)], fill=(60, 74, 96),
           width=5 * S)
    d.line([(W - 128 * S, 0), (W - 92 * S, H)], fill=(30, 40, 58),
           width=10 * S)

    # --- upper shelf line + dark jar silhouettes on it ---
    shelf_y = 430 * S
    d.rectangle([120 * S, shelf_y, W - 140 * S, shelf_y + 26 * S],
                fill=(26, 40, 60))
    d.line([(120 * S, shelf_y), (W - 140 * S, shelf_y)],
           fill=(90, 108, 132), width=4 * S)
    # jars in shadow on the upper shelf (left + right edges only)
    for jx, jw, jh in ((210, 120, 150), (W - 420 * S, 110, 170),
                       (W - 270 * S, 130, 140)):
        d.rounded_rectangle([jx, shelf_y - jh * S, jx + jw * S, shelf_y],
                            radius=18 * S, fill=(13, 24, 42))

    # --- analog clock, top-left, hands at 3:00 ---
    draw_clock(d, 300 * S, 300 * S, 105 * S)

    # --- bulb / sun, top centre ---
    bulb_cx, bulb_cy = W // 2, 190 * S
    # big warm glow wash over the whole upper middle
    soft_ellipse(img, [bulb_cx - 620 * S, -80 * S, bulb_cx + 620 * S,
                       700 * S], AMBER, 46, blur=50 * S)
    draw_bulb(d, img, bulb_cx, bulb_cy)

    # --- main shelf ("the beach") ---
    shelf_top = 700 * S
    d.rectangle([100 * S, shelf_top, W - 120 * S, shelf_top + 34 * S],
                fill=(30, 46, 68))
    d.line([(100 * S, shelf_top), (W - 120 * S, shelf_top)],
           fill=(120, 140, 168), width=5 * S)
    # warm light pool on the shelf under the bulb (drawn after the
    # dark shelf face so the towel zone glows, not the dark below it)
    d.rectangle([100 * S, shelf_top + 34 * S, W - 120 * S, H],
                fill=(10, 19, 34))
    soft_ellipse(img, [bulb_cx - 640 * S, shelf_top - 60 * S,
                       bulb_cx + 640 * S, shelf_top + 300 * S],
                 AMBER, 110, blur=40 * S)

    # --- beach towel: bold red/white stripes, shallow perspective ---
    top_l, top_r = 300 * S, W - 300 * S
    bot_l, bot_r = 210 * S, W - 210 * S
    top_y, bot_y = shelf_top + 34 * S, 905 * S
    towel = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    td = ImageDraw.Draw(towel)
    td.polygon([(top_l, top_y), (top_r, top_y), (bot_r, bot_y),
                (bot_l, bot_y)], fill=WHITE)
    # stripes: 7 bands across the trapezoid
    for i in range(7):
        t0, t1 = i / 7, (i + 1) / 7
        if i % 2 == 0:
            continue
        x0t = top_l + (top_r - top_l) * t0
        x1t = top_l + (top_r - top_l) * t1
        x0b = bot_l + (bot_r - bot_l) * t0
        x1b = bot_l + (bot_r - bot_l) * t1
        td.polygon([(x0t, top_y), (x1t, top_y), (x1b, bot_y),
                    (x0b, bot_y)], fill=RED)
    # fringe at the near edge
    for i in range(24):
        fx = bot_l + (bot_r - bot_l) * (i + 0.5) / 24
        td.line([(fx, bot_y), (fx, bot_y + 22 * S)], fill=RED, width=6 * S)
    img.alpha_composite(towel)
    # towel outline
    d.line([(top_l, top_y), (top_r, top_y), (bot_r, bot_y),
            (bot_l, bot_y), (top_l, top_y)], fill=(150, 60, 40),
           width=5 * S)

    # --- characters on the towel ---
    shelf_floor = 880 * S
    # carrot (left) + cocktail umbrella
    carrot_x = 470 * S
    draw_carrot(d, carrot_x, shelf_floor)
    draw_umbrella(d, carrot_x, 560 * S, 640 * S)
    # egg (centre, hero) lying on the towel
    draw_egg(d, W // 2 + 10 * S, 800 * S, 195 * S, 125 * S)
    # milk carton (right) + sunscreen bottle
    draw_milk(d, 1400, 560 * S, 1630, shelf_floor)
    draw_sunscreen_bottle(d, 1670, shelf_floor)

    # --- vignette: corners fall to near-black ---
    vig = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    vd = ImageDraw.Draw(vig)
    vd.ellipse([-W * 0.25, -H * 0.25, W * 1.25, H * 1.25],
               outline=(0, 0, 0, 0))
    # darken corners with four translucent black ellipses
    for box in ([-W * 0.45, -H * 0.45, W * 0.28, H * 0.28],
                [W * 0.72, -H * 0.45, W * 1.45, H * 0.28],
                [-W * 0.45, H * 0.72, W * 0.28, H * 1.45],
                [W * 0.72, H * 0.72, W * 1.45, H * 1.45]):
        soft_ellipse(vig, box, (0, 0, 0), 110, blur=40 * S)
    img.alpha_composite(vig)

    # downscale to final 1024x1024 and save (no metadata -> deterministic)
    out = img.convert("RGB").resize((1024, 1024), Image.LANCZOS)
    return out


def main():
    out = build()
    out.save("entry.png", format="PNG")
    os.makedirs("/output", exist_ok=True)
    out.save("/output/entry.png", format="PNG")
    print("wrote entry.png and /output/entry.png")


if __name__ == "__main__":
    main()
