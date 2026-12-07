#!/usr/bin/env python3
"""Astral Age Sprint — 80s New Age space magic fantasy pilot.

Everything is generated procedurally on this machine: nebula skies,
chrome geometry, glowing runes and a hooded traveller are drawn frame by
frame with numpy + PIL; the synth pad score is synthesised with numpy.
No stock footage, music, images, real people or borrowed characters.

Output: video.mp4 (720x1280, 24 fps, 45 s, H.264 + AAC).

The video is 8 shots of 5.625 s each, so the 8 keyframe samples at
(i+0.5)*duration/8 land in the middle of each shot.
"""
import math
import subprocess
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 720, 1280
FPS = 24
DUR = 45
NFRAMES = FPS * DUR
NSHOTS = 8
SHOT = NFRAMES // NSHOTS  # 135 frames per shot


# ---------------------------------------------------------------- helpers
def smooth_noise(rng, w, h, cw, ch):
    """Low-res random field upscaled to smooth cloudy noise, values 0..1."""
    small = rng.random((ch, cw)).astype(np.float32)
    img = Image.fromarray((small * 255).astype(np.uint8)).resize(
        (w, h), Image.BICUBIC)
    arr = np.asarray(img).astype(np.float32) / 255.0
    return (arr - arr.min()) / (arr.max() - arr.min() + 1e-6)


def make_nebula(rng, palette, seed_scale=1.0):
    """palette: list of (weight, (r, g, b)) colour stops for the clouds."""
    n1 = smooth_noise(rng, W, H, 24, 42)
    n2 = smooth_noise(rng, W, H, 48, 84)
    n3 = smooth_noise(rng, W, H, 96, 170)
    field = 0.55 * n1 + 0.30 * n2 + 0.15 * n3
    field = np.clip(field, 0, 1) ** 1.4
    # vertical sky gradient: deep top, lighter horizon band
    y = np.linspace(0, 1, H)[:, None]
    grad = 0.55 + 0.45 * np.sin(np.clip(y * 1.4, 0, 1) * math.pi)
    field = field * grad
    img = np.zeros((H, W, 3), np.float32)
    for weight, (r, g, b) in palette:
        mask = np.clip(field * weight, 0, 1)[..., None]
        img += mask * np.array([r, g, b], np.float32)
    return np.clip(img, 0, 255).astype(np.uint8)


def make_stars(rng, count=420):
    """Return (layer, positions) — layer is a float brightness map."""
    layer = np.zeros((H, W), np.float32)
    xs = rng.integers(0, W, count)
    ys = rng.integers(0, H, count)
    br = rng.uniform(0.25, 1.0, count)
    sz = rng.choice([1, 1, 1, 2], count)
    for x, y, b, s in zip(xs, ys, br, sz):
        r = int(s)
        x0, x1 = max(0, x - r), min(W, x + r + 1)
        y0, y1 = max(0, y - r), min(H, y + r + 1)
        layer[y0:y1, x0:x1] += b
    return np.clip(layer, 0, 1), (xs, ys, br, sz)


def add_stars(img_arr, stars, twinkle):
    layer, _ = stars
    tw = 0.75 + 0.25 * twinkle
    add = (layer * tw * 255)[..., None]
    return np.clip(img_arr.astype(np.float32) + add, 0, 255).astype(np.uint8)


def chrome_strip():
    """Vertical chrome gradient strip (dark-silver-cyan-white-magenta-dark)."""
    stops = [(0.00, (8, 10, 30)), (0.18, (120, 130, 170)), (0.32, (235, 245, 255)),
             (0.45, (90, 220, 235)), (0.58, (250, 250, 255)), (0.72, (255, 110, 220)),
             (0.85, (70, 60, 120)), (1.00, (8, 10, 30))]
    arr = np.zeros((256, 1, 3), np.uint8)
    for i in range(256):
        t = i / 255
        for j in range(len(stops) - 1):
            t0, c0 = stops[j]
            t1, c1 = stops[j + 1]
            if t0 <= t <= t1:
                f = (t - t0) / (t1 - t0 + 1e-9)
                arr[i, 0] = [int(c0[k] + (c1[k] - c0[k]) * f) for k in range(3)]
                break
    return Image.fromarray(arr, "RGB").resize((64, 512))


CHROME = chrome_strip()


def chrome_poly(base, points, glow_color=(120, 220, 255)):
    """Fill a polygon with the chrome gradient + soft glow."""
    mask = Image.new("L", (W, H), 0)
    md = ImageDraw.Draw(mask)
    md.polygon(points, fill=255)
    grad = CHROME.resize((W, H))
    base.paste(grad, (0, 0), mask)
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.polygon(points, outline=glow_color, width=3)
    glow = glow.filter(ImageFilter.GaussianBlur(6))
    base.paste(Image.blend(base, glow, 0.0), (0, 0))  # no-op keeps type
    return Image.blend(base, Image.fromarray(
        np.clip(np.asarray(base).astype(int) + np.asarray(glow).astype(int),
                0, 255).astype(np.uint8)), 0.55)


def glow_circle(layer_draw, cx, cy, r, color, width=4):
    layer_draw.ellipse([cx - r, cy - r, cx + r, cy + r],
                       outline=color, width=width)


RUNES = ["ᚠ", "ᚱ", "ᚢ", "ᛟ", "ᛉ", "ᛊ", "ᛏ", "ᛒ", "ᛗ", "ᛚ"]


def draw_rune_ring(img, cx, cy, rx, ry, angle, n, color, glow=10):
    """Ellipse of rune glyphs + ring, with a blurred glow copy."""
    layer = Image.new("RGB", (W, H), (0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], outline=color, width=3)
    d.ellipse([cx - rx * 0.86, cy - ry * 0.86, cx + rx * 0.86, cy + ry * 0.86],
              outline=color, width=2)
    for k in range(n):
        a = angle + 2 * math.pi * k / n
        x = cx + rx * 0.92 * math.cos(a)
        y = cy + ry * 0.92 * math.sin(a)
        g = RUNES[k % len(RUNES)]
        d.text((x, y), g, fill=color, anchor="mm")
    blurred = layer.filter(ImageFilter.GaussianBlur(glow))
    arr = np.clip(np.asarray(img).astype(int) + np.asarray(blurred).astype(int),
                  0, 255).astype(np.uint8)
    out = Image.fromarray(arr)
    od = ImageDraw.Draw(out)
    od.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], outline=color, width=2)
    return out


def draw_traveller(img, x, y, s, rim=(110, 230, 255), cloak=(10, 10, 26),
                   staff=True, flip=False):
    """Hooded traveller silhouette, s = height in px. Returns the image."""
    d = ImageDraw.Draw(img, "RGBA")
    fx = -1 if flip else 1
    # cloak body
    body = [(x - 0.30 * s * fx, y + 0.52 * s),
            (x - 0.20 * s * fx, y + 0.05 * s),
            (x - 0.13 * s * fx, y - 0.28 * s),
            (x + 0.13 * s * fx, y - 0.28 * s),
            (x + 0.20 * s * fx, y + 0.05 * s),
            (x + 0.30 * s * fx, y + 0.52 * s)]
    d.polygon(body, fill=cloak + (255,))
    # hood: pointed cowl
    hood = [(x - 0.16 * s, y - 0.26 * s),
            (x - 0.13 * s, y - 0.52 * s),
            (x, y - 0.62 * s),
            (x + 0.13 * s, y - 0.52 * s),
            (x + 0.16 * s, y - 0.26 * s)]
    d.polygon(hood, fill=cloak + (255,))
    # face shadow with two glowing eyes
    d.ellipse([x - 0.09 * s, y - 0.47 * s, x + 0.09 * s, y - 0.30 * s],
              fill=(2, 2, 8, 255))
    for ex in (-0.035, 0.035):
        d.ellipse([x + ex * s - 3, y - 0.40 * s - 3,
                   x + ex * s + 3, y - 0.40 * s + 3],
                  fill=(150, 240, 255, 255))
    # rim light on the cloak edge
    rim_pts = [(x - 0.20 * s * fx, y + 0.05 * s),
               (x - 0.13 * s * fx, y - 0.28 * s),
               (x - 0.13 * s, y - 0.52 * s)]
    d.line(rim_pts, fill=rim + (255,), width=3)
    # staff with glowing orb
    if staff:
        sx = x + 0.34 * s * fx
        d.line([(sx, y + 0.52 * s), (sx, y - 0.55 * s)],
               fill=(40, 40, 70, 255), width=5)
        d.ellipse([sx - 12, y - 0.62 * s - 12, sx + 12, y - 0.62 * s + 12],
                  fill=(190, 250, 255, 255))
    return img


def apply_glow(img, glow_img, strength=0.6):
    arr = np.clip(np.asarray(img).astype(int)
                  + np.asarray(glow_img).astype(int) * strength,
                  0, 255).astype(np.uint8)
    return Image.fromarray(arr)


def vignette(img, strength=0.35):
    yy, xx = np.mgrid[0:H, 0:W]
    dx = (xx - W / 2) / (W / 2)
    dy = (yy - H / 2) / (H / 2)
    r = np.clip(np.sqrt(dx * dx + dy * dy), 0, 1.4)
    fall = 1 - strength * np.clip((r - 0.55) / 0.85, 0, 1) ** 2
    arr = (np.asarray(img).astype(np.float32)
           * fall[..., None]).astype(np.uint8)
    return Image.fromarray(arr)


def grain(img, rng, amount=6):
    noise = rng.integers(-amount, amount + 1, (H, W, 1)).astype(np.int16)
    arr = np.clip(np.asarray(img).astype(np.int16) + noise, 0, 255).astype(np.uint8)
    return Image.fromarray(arr)


# ---------------------------------------------------------------- shots
def shot0(bg, stars, t, rng):
    """Opening: traveller on a ridge under a ringed planet, rune circle."""
    img = Image.fromarray(add_stars(bg, stars, math.sin(t * 1.3)))
    d = ImageDraw.Draw(img, "RGBA")
    # ringed planet
    px, py, pr = 500, 300, 150
    d.ellipse([px - pr, py - pr, px + pr, py + pr], fill=(235, 150, 190, 255))
    d.ellipse([px - pr, py - pr, px + pr, py + pr], outline=(255, 210, 230, 255), width=3)
    d.ellipse([px - pr * 1.7, py - pr * 0.28, px + pr * 1.7, py + pr * 0.28],
              outline=(255, 190, 220, 255), width=6)
    # ridge
    ridge = [(0, 1280), (0, 1010), (180, 960), (360, 990), (540, 940),
             (720, 980), (720, 1280)]
    d.polygon(ridge, fill=(16, 10, 34, 255))
    # slow push-in: traveller grows slightly
    s = 300 + 26 * t
    img = draw_traveller(img, 360, 880, s)
    img = draw_rune_ring(img, 360, 1080, 210, 62, t * 0.25, 10,
                         (120, 235, 255))
    return img


def shot1(bg, stars, t, rng):
    """Chrome pyramid over a star sea, synthwave sun, grid horizon."""
    img = Image.fromarray(add_stars(bg, stars, math.sin(t * 1.1 + 2)))
    d = ImageDraw.Draw(img, "RGBA")
    # synthwave sun with slits
    sx, sy, sr = 360, 430, 210
    sun = Image.new("RGB", (W, H), (0, 0, 0))
    sd = ImageDraw.Draw(sun)
    sd.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill=(255, 120, 80))
    for k, gap in enumerate([0, 14, 32, 56, 86]):
        sd.rectangle([sx - sr, sy + 40 + gap, sx + sr, sy + 48 + gap],
                     fill=(0, 0, 0))
    sun = sun.filter(ImageFilter.GaussianBlur(2))
    img = Image.fromarray(np.clip(np.asarray(img).astype(int)
                                  + np.asarray(sun).astype(int), 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img, "RGBA")
    # grid horizon
    d.rectangle([0, 780, 720, 1280], fill=(10, 6, 30, 255))
    for k in range(1, 12):
        yy = 780 + int((k / 12) ** 1.8 * 500)
        d.line([(0, yy), (720, yy)], fill=(255, 90, 200, 110), width=2)
    for k in range(-8, 9):
        d.line([(360, 780), (360 + k * 130, 1280)], fill=(255, 90, 200, 90),
               width=2)
    # floating chrome pyramid, gently bobbing
    bob = 8 * math.sin(t * 1.4)
    apex = (360, 330 + bob)
    base_y = 700 + bob
    img = chrome_poly(img, [apex, (150, base_y), (570, base_y)])
    d = ImageDraw.Draw(img, "RGBA")
    d.polygon([apex, (360, base_y), (570, base_y)],
              fill=(255, 255, 255, 60))
    d.line([apex, (360, base_y)], fill=(255, 255, 255, 160), width=2)
    return img


def shot2(bg, stars, t, rng):
    """Close-up: great rune ring turning around a floating crystal."""
    img = Image.fromarray(add_stars(bg, stars, math.sin(t * 0.9 + 4)))
    d = ImageDraw.Draw(img, "RGBA")
    # stone monolith slabs at the sides
    d.polygon([(0, 1280), (0, 420), (110, 500), (150, 1280)], fill=(22, 16, 44, 255))
    d.polygon([(720, 1280), (720, 420), (610, 500), (570, 1280)], fill=(22, 16, 44, 255))
    # floating crystal
    cx, cy = 360, 560 + 12 * math.sin(t * 1.2)
    img = chrome_poly(img, [(cx, cy - 190), (cx + 110, cy), (cx, cy + 190),
                            (cx - 110, cy)])
    d = ImageDraw.Draw(img, "RGBA")
    d.line([(cx, cy - 190), (cx, cy + 190)], fill=(255, 255, 255, 170), width=2)
    img = draw_rune_ring(img, cx, cy, 300, 300, t * 0.35, 12, (150, 240, 255))
    img = draw_rune_ring(img, cx, cy, 210, 210, -t * 0.5, 8, (255, 130, 220))
    return img


def shot3(bg, stars, t, rng):
    """Traveller walks through a glowing portal ring."""
    img = Image.fromarray(add_stars(bg, stars, math.sin(t * 1.5 + 1)))
    d = ImageDraw.Draw(img, "RGBA")
    cx, cy = 360, 560
    # portal: swirling interior
    swirl = Image.new("RGB", (W, H), (0, 0, 0))
    sw = ImageDraw.Draw(swirl)
    for k in range(26):
        a0 = t * 0.6 + k * 0.45
        r0 = 30 + k * 7
        x0 = cx + r0 * math.cos(a0)
        y0 = cy + r0 * 0.62 * math.sin(a0)
        x1 = cx + r0 * math.cos(a0 + 0.5)
        y1 = cy + r0 * 0.62 * math.sin(a0 + 0.5)
        col = (90 + k * 5, 140 + k * 3, 255 - k * 3)
        sw.line([(x0, y0), (x1, y1)], fill=col, width=7)
    swirl = swirl.filter(ImageFilter.GaussianBlur(3))
    img = Image.fromarray(np.clip(np.asarray(img).astype(int)
                                  + np.asarray(swirl).astype(int), 0, 255).astype(np.uint8))
    img = draw_rune_ring(img, cx, cy, 235, 235, t * 0.3, 12, (140, 235, 255))
    d = ImageDraw.Draw(img, "RGBA")
    # traveller approaching, growing as he nears the portal
    s = 210 + 60 * t
    img = draw_traveller(img, 360, 1000, s, flip=False)
    return img


def shot4(bg, stars, t, rng):
    """Chrome obelisk monolith in nebula clouds, floating shards."""
    img = Image.fromarray(add_stars(bg, stars, math.sin(t * 1.2 + 3)))
    d = ImageDraw.Draw(img, "RGBA")
    # cloud banks
    for (cy, cw, col) in [(980, 420, (70, 40, 110)), (1080, 520, (50, 30, 95)),
                          (880, 300, (90, 50, 130))]:
        d.ellipse([360 - cw, cy - 90, 360 + cw, cy + 90], fill=col + (255,))
    # obelisk
    ob = [(300, 1080), (310, 420), (360, 330), (410, 420), (420, 1080)]
    img = chrome_poly(img, ob)
    d = ImageDraw.Draw(img, "RGBA")
    d.polygon([(310, 420), (360, 330), (410, 420)], fill=(255, 255, 255, 90))
    # floating shards orbiting slowly
    for k in range(6):
        a = t * 0.4 + k * math.pi / 3
        x = 360 + 260 * math.cos(a)
        y = 700 + 130 * math.sin(a)
        r = 26 - k * 2
        img = chrome_poly(img, [(x, y - r), (x + r, y), (x, y + r), (x - r, y)])
    return img


def shot5(bg, stars, t, rng):
    """The traveller's hand reaches for a floating chrome icosahedron."""
    img = Image.fromarray(add_stars(bg, stars, math.sin(t * 1.4 + 5)))
    d = ImageDraw.Draw(img, "RGBA")
    # light rays from the crystal
    cx, cy = 360, 430
    rays = Image.new("RGB", (W, H), (0, 0, 0))
    rd = ImageDraw.Draw(rays)
    for k in range(12):
        a = k * math.pi / 6 + t * 0.15
        x1 = cx + 700 * math.cos(a)
        y1 = cy + 700 * math.sin(a)
        rd.line([(cx, cy), (x1, y1)], fill=(60, 90, 160), width=10)
    rays = rays.filter(ImageFilter.GaussianBlur(18))
    img = Image.fromarray(np.clip(np.asarray(img).astype(int)
                                  + np.asarray(rays).astype(int), 0, 255).astype(np.uint8))
    # chrome icosahedron (hexagon with inner facets), pulsing
    r = 150 + 14 * math.sin(t * 2.0)
    pts = [(cx + r * math.cos(k * math.pi / 3 + t * 0.2),
            cy + r * math.sin(k * math.pi / 3 + t * 0.2)) for k in range(6)]
    img = chrome_poly(img, pts)
    d = ImageDraw.Draw(img, "RGBA")
    for k in range(6):
        d.line([pts[k], (cx, cy)], fill=(255, 255, 255, 120), width=2)
    # traveller below, arm raised toward it
    img = draw_traveller(img, 360, 1050, 300, staff=False)
    d = ImageDraw.Draw(img, "RGBA")
    d.line([(400, 760), (360, 600)], fill=(10, 10, 26, 255), width=14)
    return img


def shot6(bg, stars, t, rng):
    """Wide shot: chrome temple city in the clouds under three moons."""
    img = Image.fromarray(add_stars(bg, stars, math.sin(t * 1.0 + 6)))
    d = ImageDraw.Draw(img, "RGBA")
    # three moons
    for (mx, my, mr, col) in [(150, 210, 55, (240, 230, 255)),
                              (560, 150, 38, (255, 200, 220)),
                              (600, 320, 24, (180, 240, 255))]:
        d.ellipse([mx - mr, my - mr, mx + mr, my + mr], fill=col + (255,))
        d.ellipse([mx - mr, my - mr, mx + mr, my + mr],
                  outline=(255, 255, 255, 200), width=2)
    # cloud sea
    d.ellipse([-100, 900, 820, 1120], fill=(60, 40, 110, 255))
    d.ellipse([-160, 1000, 880, 1280], fill=(40, 26, 80, 255))
    # temple city: chrome spires and domes
    for (bx, bw, bh) in [(80, 70, 420), (180, 50, 560), (280, 90, 380),
                         (400, 60, 620), (500, 80, 440), (610, 55, 520)]:
        img = chrome_poly(img, [(bx, 980), (bx + 8, 980 - bh),
                                (bx + bw // 2, 980 - bh - 60),
                                (bx + bw - 8, 980 - bh), (bx + bw, 980)])
    d = ImageDraw.Draw(img, "RGBA")
    # dome
    d.ellipse([300, 700, 420, 830], fill=(200, 220, 255, 255))
    # lit windows
    for k in range(30):
        wx = 60 + (k * 97) % 600
        wy = 700 + (k * 53) % 260
        d.rectangle([wx, wy, wx + 8, wy + 12], fill=(255, 220, 140, 230))
    return img


def shot7(bg, stars, t, rng):
    """Finale: the traveller returns, facing a radiant star gate."""
    img = Image.fromarray(add_stars(bg, stars, math.sin(t * 1.6)))
    d = ImageDraw.Draw(img, "RGBA")
    cx, cy = 360, 470
    # radiant star gate: concentric glowing rings + flare
    flare = Image.new("RGB", (W, H), (0, 0, 0))
    fd = ImageDraw.Draw(flare)
    for r, col in [(260, (40, 60, 140)), (190, (70, 100, 200)),
                   (120, (120, 160, 255)), (55, (220, 240, 255))]:
        fd.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col)
    flare = flare.filter(ImageFilter.GaussianBlur(24))
    img = Image.fromarray(np.clip(np.asarray(img).astype(int)
                                  + np.asarray(flare).astype(int), 0, 255).astype(np.uint8))
    img = draw_rune_ring(img, cx, cy, 250, 250, t * 0.3, 12, (160, 240, 255))
    # ridge and traveller, back again, cloak billowing
    d = ImageDraw.Draw(img, "RGBA")
    d.polygon([(0, 1280), (0, 1030), (720, 1000), (720, 1280)],
              fill=(14, 8, 32, 255))
    s = 320 + 20 * t
    img = draw_traveller(img, 360, 900, s, flip=True)
    img = draw_rune_ring(img, 360, 1100, 200, 58, -t * 0.25, 10,
                         (150, 235, 255))
    return img


SHOTS = [shot0, shot1, shot2, shot3, shot4, shot5, shot6, shot7]

PALETTES = [
    [(1.0, (30, 12, 60)), (0.7, (120, 40, 120)), (0.5, (235, 120, 170))],
    [(1.0, (12, 8, 50)), (0.7, (90, 30, 110)), (0.5, (255, 90, 140))],
    [(1.0, (10, 14, 55)), (0.7, (40, 60, 140)), (0.5, (90, 200, 230))],
    [(1.0, (16, 8, 55)), (0.7, (110, 50, 160)), (0.5, (150, 220, 255))],
    [(1.0, (14, 8, 48)), (0.7, (120, 40, 130)), (0.5, (255, 110, 190))],
    [(1.0, (10, 12, 50)), (0.7, (50, 70, 150)), (0.5, (140, 220, 255))],
    [(1.0, (12, 10, 52)), (0.7, (90, 50, 140)), (0.5, (230, 170, 255))],
    [(1.0, (20, 10, 55)), (0.7, (130, 60, 150)), (0.5, (255, 200, 120))],
]


def render_video():
    rng = np.random.default_rng(1986)
    bgs, star_layers = [], []
    for pal in PALETTES:
        bgs.append(make_nebula(rng, pal))
        star_layers.append(make_stars(rng))
    cmd = ["ffmpeg", "-y", "-v", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
           "-preset", "medium", "-movflags", "+faststart",
           "video_only.mp4"]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(NFRAMES):
        si = min(f // SHOT, NSHOTS - 1)
        t = (f % SHOT) / SHOT  # 0..1 inside the shot
        frame_rng = np.random.default_rng(1000 + f)
        img = SHOTS[si](bgs[si], star_layers[si], t, frame_rng)
        img = vignette(img)
        img = grain(img, frame_rng, amount=5)
        proc.stdin.write(np.asarray(img).tobytes())
        if f % 120 == 0:
            print(f"frame {f}/{NFRAMES}", flush=True)
    proc.stdin.close()
    proc.wait()
    if proc.returncode != 0:
        raise SystemExit("ffmpeg video encode failed")
    print("video_only.mp4 done", flush=True)


# ---------------------------------------------------------------- audio
def synth_audio():
    sr = 44100
    dur = DUR
    n = sr * dur
    t = np.arange(n) / sr
    # chord progression: Cmaj7 - Am7 - Fmaj7 - G6, one per ~11.25 s
    chords = [
        [130.81, 164.81, 196.00, 246.94, 293.66],   # Cmaj7
        [110.00, 130.81, 164.81, 196.00, 246.94],   # Am7
        [87.31, 130.81, 174.61, 220.00, 261.63],    # Fmaj7
        [98.00, 146.83, 196.00, 246.94, 293.66],    # G6
    ]
    audio = np.zeros(n)
    seg = n // 4
    for ci, chord in enumerate(chords):
        s0, s1 = ci * seg, min(n, (ci + 1) * seg)
        tt = t[s0:s1]
        # slow crossfade in/out
        env = np.minimum(1, np.arange(s1 - s0) / (sr * 2.0))
        env *= np.minimum(1, np.arange(s1 - s0)[::-1] / (sr * 2.0))
        env = np.clip(env, 0, 1) ** 0.7
        for note in chord:
            det = 1.0
            for mult, amp in [(1.0, 1.0), (2.0, 0.35), (3.0, 0.12)]:
                audio[s0:s1] += (amp * 0.16 * env
                                 * np.sin(2 * np.pi * note * mult * tt))
                audio[s0:s1] += (amp * 0.05 * env
                                 * np.sin(2 * np.pi * note * mult * 1.004 * tt))
        # sub bass on the root
        audio[s0:s1] += 0.22 * env * np.sin(2 * np.pi * chord[0] / 2 * tt)
    # sparkle arpeggio: C pentatonic plucks, one every 0.5 s
    pent = [523.25, 587.33, 659.25, 783.99, 880.00, 1046.50]
    rng = np.random.default_rng(7)
    for k in range(int(dur * 2)):
        start = int(k * 0.5 * sr)
        if start >= n:
            break
        length = int(0.9 * sr)
        end = min(n, start + length)
        tt = np.arange(end - start) / sr
        note = pent[rng.integers(0, len(pent))]
        decay = np.exp(-tt * 4.0)
        audio[start:end] += 0.10 * decay * np.sin(2 * np.pi * note * tt)
        audio[start:end] += 0.04 * decay * np.sin(2 * np.pi * note * 2 * tt)
    # gentle shimmer: slow tremolo on the whole mix
    audio *= 0.9 + 0.1 * np.sin(2 * np.pi * 0.11 * t)
    audio = np.clip(audio / np.max(np.abs(audio)) * 0.85, -1, 1)
    stereo = np.stack([audio, audio], axis=1)
    pcm = (stereo * 32767).astype(np.int16)
    with wave.open("audio.wav", "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())
    print("audio.wav done", flush=True)


def mux():
    subprocess.run(["ffmpeg", "-y", "-v", "error",
                    "-i", "video_only.mp4", "-i", "audio.wav",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "128k",
                    "-shortest", "video.mp4"], check=True)
    print("video.mp4 done", flush=True)


if __name__ == "__main__":
    render_video()
    synth_audio()
    mux()
