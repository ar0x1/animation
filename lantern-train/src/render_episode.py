#!/usr/bin/env python3
"""Deterministic code-only 2.5D anime renderer for Episode 001: The Last Lantern Train.

Specs:
- 1080 x 1920 (vertical 9:16), 30 fps, 600 frames (20.0 seconds)
- Zero image/video-generation models: 100% procedural code-authored art.
- One master clock: every animated value is a pure function of integer frame index.
- Character acting on twos (floor(frame / 2) * 2); smooth camera/parallax at 30 fps.
"""

from pathlib import Path
import math
import subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import imageio_ffmpeg

W, H = 1080, 1920
FPS = 30
TOTAL_FRAMES = 600


# ---------------------------------------------------------------------------
# Deterministic helpers
# ---------------------------------------------------------------------------

def clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if x < lo else (hi if x > hi else x)


def smoothstep(t: float) -> float:
    t = clamp(t)
    return t * t * (3.0 - 2.0 * t)


def ease_in_out(t: float) -> float:
    t = clamp(t)
    return 0.5 - 0.5 * math.cos(math.pi * t)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def hash_u32(n: int) -> int:
    x = (n ^ 0x9E3779B9) & 0xFFFFFFFF
    x ^= x >> 16
    x = (x * 0x7FEB352D) & 0xFFFFFFFF
    x ^= x >> 15
    x = (x * 0x846CA68B) & 0xFFFFFFFF
    x ^= x >> 16
    return x


def seeded_unit(seed: int, index: int) -> float:
    return hash_u32(seed * 73856093 ^ index * 19349663) / 4294967296.0


def load_font(size: int, bold: bool = False):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


FONT_TITLE = load_font(54, bold=True)
FONT_SUB = load_font(28, bold=False)
FONT_HOOK = load_font(40, bold=True)


# ---------------------------------------------------------------------------
# Precomputed static sky & atmospheric layers
# ---------------------------------------------------------------------------

def build_sky_gradient(width: int = W, height: int = H) -> Image.Image:
    """Multi-stop twilight sky gradient: deep indigo -> royal violet -> rose -> amber."""
    stops = [
        (0.00, np.array([13, 17, 38], dtype=np.float32)),
        (0.32, np.array([26, 32, 68], dtype=np.float32)),
        (0.56, np.array([72, 52, 98], dtype=np.float32)),
        (0.73, np.array([164, 96, 110], dtype=np.float32)),
        (0.86, np.array([224, 152, 112], dtype=np.float32)),
        (1.00, np.array([42, 34, 62], dtype=np.float32)),
    ]
    y = np.linspace(0.0, 1.0, height, dtype=np.float32)
    rgb = np.zeros((height, 3), dtype=np.float32)
    for i in range(len(stops) - 1):
        p0, c0 = stops[i]
        p1, c1 = stops[i + 1]
        mask = (y >= p0) & (y <= p1)
        t = (y[mask] - p0) / (p1 - p0)
        rgb[mask] = c0 + (c1 - c0) * t[:, None]
    arr = np.repeat(rgb[:, None, :], width, axis=1).astype(np.uint8)
    return Image.fromarray(arr, mode="RGB").convert("RGBA")


SKY_BASE = build_sky_gradient()

# Precomputed star field
STARS = [
    (
        seeded_unit(101, i) * W,
        seeded_unit(202, i) * H * 0.56,
        1.0 + seeded_unit(303, i) * 2.4,
        seeded_unit(404, i) * math.tau,
        0.4 + seeded_unit(505, i) * 0.6,
    )
    for i in range(95)
]

# Precomputed glowing embers / fireflies for Shot 4
EMBERS = [
    (
        seeded_unit(701, i),
        seeded_unit(802, i),
        2.0 + seeded_unit(903, i) * 4.2,
        0.35 + seeded_unit(1004, i) * 0.85,
        seeded_unit(1105, i) * math.tau,
    )
    for i in range(48)
]


# ---------------------------------------------------------------------------
# Reusable visual primitives
# ---------------------------------------------------------------------------

def draw_glow(img: Image.Image, cx: float, cy: float, radius: float, color: tuple, alpha: float):
    """Add soft radial glow."""
    if alpha <= 0.005 or radius < 2:
        return
    r = int(radius)
    overlay = Image.new("RGBA", (r * 2, r * 2), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    steps = 12
    for i in range(steps, 0, -1):
        frac = i / steps
        rad = int(r * frac)
        a = int(255 * alpha * ((1.0 - frac) ** 1.7) * 0.42)
        if a > 0:
            od.ellipse([r - rad, r - rad, r + rad, r + rad], fill=(color[0], color[1], color[2], a))
    img.alpha_composite(overlay, (int(cx - r), int(cy - r)))


def draw_stars(draw: ImageDraw.ImageDraw, frame: int, cam_x: float = 0.0, cam_y: float = 0.0):
    t = frame / FPS
    for sx, sy, rad, phase, bright in STARS:
        x = (sx - cam_x * 0.08) % W
        y = sy - cam_y * 0.05
        twinkle = 0.55 + 0.45 * math.sin(t * 2.1 + phase)
        a = int(220 * bright * twinkle)
        c = (255, 248, 228, a)
        draw.ellipse([x - rad, y - rad, x + rad, y + rad], fill=c)


def draw_crescent_moon(img: Image.Image, cx: float, cy: float, r: float):
    draw_glow(img, cx, cy, r * 3.8, (255, 232, 180), 0.34)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 244, 212, 245))
    ld.ellipse([cx - r * 0.45, cy - r * 1.15, cx + r * 1.35, cy + r * 0.65], fill=(0, 0, 0, 0))
    img.alpha_composite(layer)


def draw_mountains(draw: ImageDraw.ImageDraw, base_y: float, amp: float, freq: float,
                   phase: float, color: tuple, offset_x: float):
    pts = [(0, H)]
    step = 24
    for x in range(-step, W + step * 2, step):
        u = (x + offset_x) * freq + phase
        h = (
            math.sin(u) * amp * 0.62
            + math.sin(u * 2.3 + 1.1) * amp * 0.25
            + math.cos(u * 4.7 - 0.5) * amp * 0.13
        )
        pts.append((x, base_y - h))
    pts.append((W, H))
    draw.polygon(pts, fill=color)


def draw_mist_band(img: Image.Image, y: float, height: float, color: tuple, alpha: float, shift: float):
    band = Image.new("RGBA", (W, int(height)), (0, 0, 0, 0))
    bd = ImageDraw.Draw(band)
    for i in range(7):
        bx = ((i * 230 + shift) % (W + 460)) - 230
        bw = 380 + (i % 3) * 90
        bh = height * (0.55 + 0.15 * (i % 2))
        by = (height - bh) * 0.5
        bd.ellipse([bx, by, bx + bw, by + bh], fill=(color[0], color[1], color[2], int(255 * alpha * 0.35)))
    band = band.filter(ImageFilter.GaussianBlur(radius=28))
    img.alpha_composite(band, (0, int(y)))


def draw_hanging_lantern(img: Image.Image, draw: ImageDraw.ImageDraw, x: float, y: float,
                         sway: float, scale: float = 1.0):
    """Warm amber paper lantern hanging on a cord with subtle sway."""
    cord_len = 54 * scale
    lx = x + math.sin(sway) * cord_len
    ly = y + math.cos(sway) * cord_len
    draw.line([(x, y), (lx, ly)], fill=(26, 22, 34, 240), width=max(2, int(3 * scale)))

    # Glow bloom behind lantern
    draw_glow(img, lx, ly + 22 * scale, 115 * scale, (255, 178, 72), 0.42)

    lw = 24 * scale
    lh = 38 * scale
    # Lantern body
    draw.rounded_rectangle(
        [lx - lw, ly + 2 * scale, lx + lw, ly + 2 * scale + lh],
        radius=int(14 * scale),
        fill=(255, 198, 92, 245),
        outline=(118, 62, 26, 230),
        width=max(1, int(2 * scale)),
    )
    # Bright core highlight
    draw.ellipse(
        [lx - lw * 0.55, ly + 10 * scale, lx + lw * 0.55, ly + lh * 0.78],
        fill=(255, 244, 198, 220),
    )
    # Top and bottom caps
    draw.rectangle([lx - lw * 0.58, ly - 3 * scale, lx + lw * 0.58, ly + 5 * scale], fill=(42, 28, 28, 255))
    draw.rectangle([lx - lw * 0.52, ly + lh, lx + lw * 0.52, ly + lh + 7 * scale], fill=(42, 28, 28, 255))
    # Horizontal bamboo ribs
    for ry in (0.33, 0.66):
        yy = ly + 2 * scale + lh * ry
        draw.line([(lx - lw + 2, yy), (lx + lw - 2, yy)], fill=(158, 86, 36, 150), width=1)


# ---------------------------------------------------------------------------
# Hana Kisaragi — Code-authored 2.5D Anime Character
# ---------------------------------------------------------------------------

def draw_hana_medium(img: Image.Image, cx: float, base_y: float, scale: float,
                     f2: int, alert_t: float, lantern_lift: float = 0.0):
    """Medium/full character shot of Hana Kisaragi holding the signal lantern.
    Animated on twos via f2."""
    t2 = f2 / FPS
    breath = math.sin(t2 * 1.9) * 3.5 * scale
    wind = math.sin(t2 * 3.4) * 0.5 + 0.5

    draw = ImageDraw.Draw(img, "RGBA")

    # Ground contact shadow
    draw.ellipse(
        [cx - 95 * scale, base_y - 16 * scale, cx + 95 * scale, base_y + 18 * scale],
        fill=(12, 10, 24, 130),
    )

    # Flowing teal scarf tail (behind body)
    scarf_pts = []
    for i in range(9):
        u = i / 8.0
        sx = cx - (22 + u * 210) * scale - math.sin(t2 * 4.2 - u * 3.2) * (10 + u * 22) * scale
        sy = base_y - 430 * scale + breath + (u * 55 + math.sin(t2 * 3.6 - u * 2.8) * 18 * u) * scale
        scarf_pts.append((sx, sy))
    scarf_poly = []
    for i, (sx, sy) in enumerate(scarf_pts):
        w = (22 + i * 3.2) * scale
        scarf_poly.append((sx, sy - w * 0.5))
    for i in range(len(scarf_pts) - 1, -1, -1):
        sx, sy = scarf_pts[i]
        w = (22 + i * 3.2) * scale
        scarf_poly.append((sx, sy + w * 0.5))
    draw.polygon(scarf_poly, fill=(24, 102, 106, 245))
    # Scarf highlight ribbon
    draw.line(scarf_pts, fill=(58, 158, 154, 160), width=max(2, int(6 * scale)))

    # Back hair mass
    hair_sway = (12 + wind * 16) * scale
    back_hair = [
        (cx - 56 * scale, base_y - 548 * scale + breath),
        (cx + 58 * scale, base_y - 548 * scale + breath),
        (cx + 76 * scale, base_y - 438 * scale + breath),
        (cx + 54 * scale - hair_sway * 0.2, base_y - 365 * scale + breath),
        (cx - 72 * scale - hair_sway, base_y - 375 * scale + breath),
        (cx - 88 * scale - hair_sway * 0.7, base_y - 458 * scale + breath),
    ]
    draw.polygon(back_hair, fill=(26, 22, 42, 255))

    # Skirt / lower silhouette
    skirt = [
        (cx - 54 * scale, base_y - 250 * scale + breath * 0.4),
        (cx + 56 * scale, base_y - 250 * scale + breath * 0.4),
        (cx + 96 * scale, base_y),
        (cx - 98 * scale, base_y),
    ]
    draw.polygon(skirt, fill=(22, 26, 46, 255))
    # Subtle warm rim on right skirt edge
    draw.line([skirt[1], skirt[2]], fill=(255, 198, 128, 95), width=max(2, int(4 * scale)))

    # Cream blouse core
    blouse = [
        (cx - 46 * scale, base_y - 425 * scale + breath),
        (cx + 46 * scale, base_y - 425 * scale + breath),
        (cx + 52 * scale, base_y - 252 * scale + breath * 0.4),
        (cx - 52 * scale, base_y - 252 * scale + breath * 0.4),
    ]
    draw.polygon(blouse, fill=(239, 230, 213, 255))

    # Cropped navy haori-jacket (left & right panels)
    left_j = [
        (cx - 74 * scale, base_y - 418 * scale + breath),
        (cx - 18 * scale, base_y - 422 * scale + breath),
        (cx - 24 * scale, base_y - 250 * scale + breath * 0.4),
        (cx - 82 * scale, base_y - 250 * scale + breath * 0.4),
    ]
    right_j = [
        (cx + 18 * scale, base_y - 422 * scale + breath),
        (cx + 76 * scale, base_y - 418 * scale + breath),
        (cx + 88 * scale, base_y - 248 * scale + breath * 0.4),
        (cx + 26 * scale, base_y - 248 * scale + breath * 0.4),
    ]
    draw.polygon(left_j, fill=(32, 42, 74, 255))
    draw.polygon(right_j, fill=(28, 36, 66, 255))
    # Warm lantern rim highlight on jacket lapel
    draw.line([right_j[0], right_j[3]], fill=(255, 200, 120, 120), width=max(2, int(4 * scale)))

    # Neck
    draw.rectangle(
        [cx - 15 * scale, base_y - 472 * scale + breath, cx + 15 * scale, base_y - 425 * scale + breath],
        fill=(238, 206, 184, 255),
    )

    # Scarf collar wrap
    draw.rounded_rectangle(
        [cx - 48 * scale, base_y - 442 * scale + breath, cx + 48 * scale, base_y - 404 * scale + breath],
        radius=int(18 * scale),
        fill=(31, 122, 122, 255),
        outline=(18, 74, 78, 255),
        width=max(2, int(3 * scale)),
    )

    # Head base (anime stylized jawline)
    hx = cx
    hy = base_y - 520 * scale + breath
    head_pts = [
        (hx - 48 * scale, hy - 32 * scale),
        (hx + 48 * scale, hy - 32 * scale),
        (hx + 52 * scale, hy + 16 * scale),
        (hx + 28 * scale, hy + 52 * scale),
        (hx + 2 * scale, hy + 62 * scale),
        (hx - 28 * scale, hy + 52 * scale),
        (hx - 52 * scale, hy + 16 * scale),
    ]
    draw.polygon(head_pts, fill=(246, 223, 201, 255))
    # Gentle cheek blush
    draw.ellipse([hx - 42 * scale, hy + 18 * scale, hx - 18 * scale, hy + 30 * scale], fill=(238, 158, 148, 85))
    draw.ellipse([hx + 18 * scale, hy + 18 * scale, hx + 42 * scale, hy + 30 * scale], fill=(238, 158, 148, 85))

    # Eyes (slightly shifting gaze right toward approaching train)
    gaze = lerp(2.0, 7.0, alert_t) * scale
    blink = 1.0
    if 34 <= (f2 % 90) <= 37:
        blink = 0.2
    for ex_off in (-21, 21):
        ex = hx + ex_off * scale
        ey = hy + 8 * scale
        eh = 11 * scale * blink
        draw.ellipse([ex - 11 * scale, ey - eh, ex + 11 * scale, ey + eh], fill=(250, 248, 246, 255))
        if blink > 0.4:
            draw.ellipse(
                [ex - 7 * scale + gaze * 0.4, ey - eh * 0.88, ex + 7 * scale + gaze * 0.4, ey + eh * 0.88],
                fill=(48, 118, 156, 255),
            )
            draw.ellipse(
                [ex - 3.5 * scale + gaze * 0.4, ey - eh * 0.45, ex + 3.5 * scale + gaze * 0.4, ey + eh * 0.45],
                fill=(18, 28, 48, 255),
            )
            # Highlight spark
            draw.ellipse(
                [ex - 2 * scale + gaze * 0.3, ey - eh * 0.6, ex + 3 * scale + gaze * 0.3, ey - eh * 0.1],
                fill=(255, 248, 224, 245),
            )
        # Upper lash line
        draw.line(
            [(ex - 13 * scale, ey - eh * 0.85), (ex + 13 * scale, ey - eh * 0.85)],
            fill=(22, 18, 32, 255),
            width=max(2, int(4 * scale)),
        )

    # Brows (shift up slightly when alert)
    brow_y = hy - (12 + 4 * alert_t) * scale
    draw.line([(hx - 32 * scale, brow_y + 2 * scale), (hx - 10 * scale, brow_y)], fill=(38, 32, 56, 255), width=max(2, int(3 * scale)))
    draw.line([(hx + 10 * scale, brow_y), (hx + 32 * scale, brow_y + 2 * scale)], fill=(38, 32, 56, 255), width=max(2, int(3 * scale)))

    # Small mouth
    my = hy + 38 * scale
    if alert_t < 0.5:
        draw.line([(hx - 8 * scale, my), (hx + 8 * scale, my)], fill=(156, 98, 92, 220), width=max(2, int(2.5 * scale)))
    else:
        draw.ellipse([hx - 5 * scale, my - 3 * scale, hx + 5 * scale, my + 5 * scale], fill=(176, 98, 96, 220))

    # Front hair & layered bangs
    crown = [
        (hx - 56 * scale, hy - 14 * scale),
        (hx - 50 * scale, hy - 62 * scale),
        (hx, hy - 78 * scale),
        (hx + 52 * scale, hy - 62 * scale),
        (hx + 58 * scale, hy - 10 * scale),
        (hx + 44 * scale, hy + 26 * scale),
        (hx + 38 * scale, hy - 22 * scale),
        (hx + 18 * scale, hy - 8 * scale),
        (hx + 4 * scale, hy - 28 * scale),
        (hx - 14 * scale, hy - 6 * scale),
        (hx - 34 * scale, hy - 22 * scale),
        (hx - 48 * scale, hy + 28 * scale),
    ]
    draw.polygon(crown, fill=(30, 27, 46, 255))
    # Cool violet hair sheen arc
    draw.arc([hx - 40 * scale, hy - 58 * scale, hx + 40 * scale, hy - 18 * scale], 200, 340,
             fill=(96, 86, 138, 175), width=max(2, int(5 * scale)))

    # Golden crescent hairpin
    px = hx + 28 * scale
    py = hy - 34 * scale
    draw.ellipse([px - 9 * scale, py - 9 * scale, px + 9 * scale, py + 9 * scale], fill=(245, 196, 81, 255))
    draw.ellipse([px - 4 * scale, py - 11 * scale, px + 11 * scale, py + 4 * scale], fill=(30, 27, 46, 255))

    # Near arm + hand holding signal lantern
    lift_y = lantern_lift * 115 * scale
    shoulder = (cx + 58 * scale, base_y - 398 * scale + breath)
    elbow = (cx + 96 * scale, base_y - 332 * scale + breath - lift_y * 0.45)
    hand = (cx + 122 * scale, base_y - 318 * scale + breath - lift_y)
    draw.line([shoulder, elbow, hand], fill=(30, 40, 72, 255), width=max(6, int(24 * scale)))
    draw.ellipse([hand[0] - 12 * scale, hand[1] - 12 * scale, hand[0] + 12 * scale, hand[1] + 12 * scale],
                 fill=(246, 223, 201, 255))

    # Signal lantern swinging gently from Hana's hand
    sway = math.sin(t2 * 2.5) * 0.14
    draw_hanging_lantern(img, draw, hand[0], hand[1] + 4 * scale, sway, scale=0.88 * scale)


def draw_hana_closeup(img: Image.Image, frame: int, f2: int, progress: float):
    """Expressive anime close-up of Hana Kisaragi in Shot 3 with golden light sweep."""
    t2 = f2 / FPS
    t = frame / FPS
    cx = W * 0.50 + math.sin(t * 0.8) * 10
    cy = H * 0.52 - progress * 24
    s = 2.65 + progress * 0.14

    draw = ImageDraw.Draw(img, "RGBA")

    # Back hair silhouette extending cleanly to bottom edge
    wind = math.sin(t2 * 3.8) * 14
    draw.polygon([
        (cx - 245, cy - 235),
        (cx + 255, cy - 235),
        (cx + 305, H),
        (cx - 325 - wind, H),
    ], fill=(24, 20, 38, 255))

    # Shoulders / cropped navy haori-jacket grounded to bottom of frame
    draw.polygon([
        (cx - 420, H),
        (cx - 310, cy + 250),
        (cx + 310, cy + 250),
        (cx + 420, H),
    ], fill=(30, 40, 72, 255))
    # Scarf wrapped across neck & shoulders
    draw.rounded_rectangle(
        [cx - 265, cy + 175, cx + 265, cy + 325],
        radius=58,
        fill=(26, 108, 110, 255),
    )

    # Neck
    draw.rectangle([cx - 56, cy + 120, cx + 56, cy + 250], fill=(235, 202, 180, 255))

    # Face contour
    face_pts = [
        (cx - 190, cy - 150),
        (cx + 190, cy - 150),
        (cx + 205, cy + 40),
        (cx + 128, cy + 155),
        (cx, cy + 198),
        (cx - 128, cy + 155),
        (cx - 205, cy + 40),
    ]
    draw.polygon(face_pts, fill=(246, 223, 201, 255))

    # Soft cheek blush
    draw.ellipse([cx - 165, cy + 45, cx - 80, cy + 92], fill=(240, 154, 144, 92))
    draw.ellipse([cx + 80, cy + 45, cx + 165, cy + 92], fill=(240, 154, 144, 92))

    # Subtle nose shadow
    draw.line([(cx + 4, cy + 38), (cx - 4, cy + 68)], fill=(208, 168, 148, 180), width=4)

    # Golden glint sweep progress (crosses eyes around progress 0.25..0.75)
    glint_t = clamp((progress - 0.15) / 0.65)
    smile_t = smoothstep((progress - 0.45) / 0.45)

    # Expressive large anime eyes
    for side, ex in ((-1, cx - 86), (1, cx + 86)):
        ey = cy + 6
        draw.ellipse([ex - 52, ey - 38, ex + 52, ey + 38], fill=(252, 250, 248, 255))
        # Upper iris
        draw.ellipse([ex - 36, ey - 34, ex + 36, ey + 34], fill=(42, 108, 148, 255))
        # Lower luminous iris band
        draw.ellipse([ex - 28, ey + 2, ex + 28, ey + 30], fill=(98, 182, 212, 230))
        # Pupil
        draw.ellipse([ex - 16, ey - 16, ex + 16, ey + 16], fill=(16, 24, 44, 255))
        # Golden reflection of approaching Lantern Train
        ref_a = int(190 * math.sin(glint_t * math.pi))
        if ref_a > 5:
            draw.ellipse([ex - 20, ey - 6, ex + 20, ey + 18], fill=(255, 206, 98, ref_a))
        # Crisp white highlights
        draw.ellipse([ex - 24, ey - 24, ex - 4, ey - 4], fill=(255, 250, 236, 250))
        draw.ellipse([ex + 10, ey + 10, ex + 20, ey + 20], fill=(255, 250, 236, 230))
        # Thick upper eyelash
        draw.line([(ex - 56, ey - 30), (ex, ey - 40), (ex + 56, ey - 30)], fill=(20, 16, 30, 255), width=12)

    # Brows: surprised -> relaxed determined
    brow_lift = lerp(18, 6, smile_t)
    draw.line([(cx - 135, cy - 66 - brow_lift), (cx - 48, cy - 76 - brow_lift * 0.6)], fill=(38, 32, 56, 255), width=8)
    draw.line([(cx + 48, cy - 76 - brow_lift * 0.6), (cx + 135, cy - 66 - brow_lift)], fill=(38, 32, 56, 255), width=8)

    # Mouth: small 'o' surprise -> gentle confident smile
    if smile_t < 0.35:
        draw.ellipse([cx - 18, cy + 114, cx + 18, cy + 144], fill=(176, 96, 94, 220))
    else:
        draw.arc([cx - 34, cy + 92, cx + 34, cy + 146], 20, 160, fill=(162, 86, 84, 240), width=6)

    # Front hair bangs with gentle wind offset on twos
    bang_sway = math.sin(t2 * 4.0) * 10
    bangs = [
        (cx - 220, cy - 60),
        (cx - 205, cy - 260),
        (cx, cy - 318),
        (cx + 210, cy - 255),
        (cx + 225, cy - 45),
        (cx + 180, cy + 100),
        (cx + 145, cy - 115),
        (cx + 90 + bang_sway, cy - 25),
        (cx + 30 + bang_sway * 0.6, cy - 125),
        (cx - 25 + bang_sway * 0.8, cy - 10),
        (cx - 90 + bang_sway * 0.4, cy - 118),
        (cx - 145, cy - 32),
        (cx - 185, cy + 115),
    ]
    draw.polygon(bangs, fill=(28, 25, 44, 255))
    # Hair highlight sheen
    draw.arc([cx - 160, cy - 245, cx + 160, cy - 105], 200, 340, fill=(112, 98, 162, 180), width=14)

    # Golden crescent hairpin (gleams with train light)
    px, py = cx + 122, cy - 155
    draw_glow(img, px, py, 95, (255, 212, 102), 0.25 + 0.35 * math.sin(glint_t * math.pi))
    draw.ellipse([px - 30, py - 30, px + 30, py + 30], fill=(248, 204, 88, 255))
    draw.ellipse([px - 10, py - 38, px + 38, py + 10], fill=(28, 25, 44, 255))

    # Diagonal golden light sweep overlay across the frame
    if 0.0 < glint_t < 1.0:
        sweep_x = lerp(-360, W + 360, glint_t)
        sweep = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sweep)
        sd.polygon([
            (sweep_x - 120, 0),
            (sweep_x + 120, 0),
            (sweep_x - 280, H),
            (sweep_x - 520, H),
        ], fill=(255, 216, 128, int(48 * math.sin(glint_t * math.pi))))
        img.alpha_composite(sweep)


# ---------------------------------------------------------------------------
# Shot Renderers
# ---------------------------------------------------------------------------

def render_shot_1(frame: int) -> Image.Image:
    """Shot 1 (0-149): Establishing wide coastal platform with floating lanterns & title."""
    p = frame / 149.0
    cam_y = lerp(40.0, -36.0, ease_in_out(p))
    cam_x = lerp(-18.0, 22.0, ease_in_out(p))
    t = frame / FPS

    img = SKY_BASE.copy()
    draw = ImageDraw.Draw(img, "RGBA")
    draw_stars(draw, frame, cam_x, cam_y)
    draw_crescent_moon(img, 760 - cam_x * 0.15, 380 - cam_y * 0.12, 74)

    # Multi-layer parallax mountains
    draw_mountains(draw, 1140 - cam_y * 0.25, 95, 0.0055, 0.8, (36, 38, 72, 255), cam_x * 0.2)
    draw_mist_band(img, 1080 - cam_y * 0.35, 190, (158, 124, 152), 0.50, t * 22)
    draw_mountains(draw, 1290 - cam_y * 0.45, 72, 0.0072, 2.4, (24, 24, 48, 255), cam_x * 0.45)

    # Distant rails silhouette
    rail_y = 1470 - cam_y * 0.65
    draw.rectangle([0, rail_y, W, H], fill=(18, 18, 34, 255))
    draw.line([(0, rail_y + 18), (W, rail_y + 18)], fill=(120, 108, 138, 150), width=4)
    draw.line([(0, rail_y + 38), (W, rail_y + 38)], fill=(96, 86, 118, 130), width=3)

    # Wooden station canopy silhouette
    canopy_y = 920 - cam_y * 0.85
    draw.polygon([(0, canopy_y - 110), (W, canopy_y - 60), (W, canopy_y + 20), (0, canopy_y + 20)],
                 fill=(20, 18, 34, 255))
    for px in (150, 540, 930):
        draw.rectangle([px - 14, canopy_y + 18, px + 14, rail_y + 40], fill=(22, 20, 36, 255))

    # Hanging lanterns swaying in twilight breeze
    for i, lx in enumerate((195, 420, 660, 885)):
        sway = math.sin(t * 1.8 + i * 1.2) * 0.11
        draw_hanging_lantern(img, draw, lx - cam_x * 0.3, canopy_y + 18, sway, scale=1.05)

    # Title card (gentle fade-in, hold, fade-out)
    ta = smoothstep(p / 0.22) * (1.0 - smoothstep((p - 0.78) / 0.20))
    if ta > 0.01:
        draw.text((W * 0.5, 590), "THE LAST LANTERN TRAIN", font=FONT_TITLE,
                  fill=(255, 240, 210, int(255 * ta)), anchor="mm")
        draw.text((W * 0.5, 650), "PLATFORM 7  •  TWILIGHT", font=FONT_SUB,
                  fill=(228, 186, 132, int(220 * ta)), anchor="mm")

    return img


def render_shot_2(frame: int) -> Image.Image:
    """Shot 2 (150-299): Medium shot of Hana holding her lantern as headlight approaches."""
    local = frame - 150
    p = local / 149.0
    f2 = (frame // 2) * 2
    t = frame / FPS

    img = SKY_BASE.copy()
    draw = ImageDraw.Draw(img, "RGBA")
    draw_stars(draw, frame, p * 40, -p * 20)
    draw_crescent_moon(img, 240, 320, 56)

    draw_mountains(draw, 1180, 90, 0.0058, 1.5, (32, 34, 66, 255), p * 55)
    draw_mist_band(img, 1080, 240, (148, 118, 148), 0.55, t * 28)

    # Approaching distant train headlight piercing the mist (grows strongly in second half)
    head_t = smoothstep((p - 0.35) / 0.65)
    if head_t > 0.01:
        hx = lerp(980, 810, head_t)
        hy = 1260
        draw_glow(img, hx, hy, 90 + head_t * 360, (255, 214, 112), 0.25 + head_t * 0.62)
        r = 8 + head_t * 26
        draw.ellipse([hx - r, hy - r, hx + r, hy + r], fill=(255, 248, 218, int(220 * head_t)))

    # Platform floor
    draw.rectangle([0, 1490, W, H], fill=(20, 18, 34, 255))
    draw.line([(0, 1490), (W, 1490)], fill=(255, 198, 118, 110), width=4)

    # Platform railing
    draw.line([(0, 1340), (W, 1340)], fill=(38, 34, 58, 255), width=10)
    for rx in range(60, W, 160):
        draw.line([(rx, 1340), (rx, 1490)], fill=(32, 28, 50, 255), width=8)

    # Hana Kisaragi (smooth camera dolly scale at 30fps, acting on twos)
    scale = lerp(1.62, 1.78, ease_in_out(p))
    alert_t = smoothstep((p - 0.45) / 0.40)
    draw_hana_medium(img, W * 0.46, 1675, scale, f2, alert_t=alert_t, lantern_lift=alert_t * 0.25)

    return img


def render_shot_3(frame: int) -> Image.Image:
    """Shot 3 (300-449): Emotional close-up of Hana's eyes & golden glint sweep."""
    local = frame - 300
    p = local / 149.0
    f2 = (frame // 2) * 2
    t = frame / FPS

    img = SKY_BASE.copy()
    draw = ImageDraw.Draw(img, "RGBA")
    draw_stars(draw, frame, p * 20, 0)
    draw_mist_band(img, 960, 420, (198, 132, 116), 0.42, t * 42)
    draw_glow(img, W * 0.85, H * 0.42, 420, (255, 196, 98), 0.28 + 0.16 * p)

    draw_hana_closeup(img, frame, f2, p)

    # Subtle wind speed lines brushing past on the right
    for i in range(9):
        ly = 220 + i * 175
        lx = ((W + 400) - (t * (520 + (i % 3) * 140) + i * 190) % (W + 700))
        draw.line([(lx, ly), (lx + 150 + (i % 3) * 60, ly + 8)],
                  fill=(255, 240, 208, 65), width=2)

    return img


def render_shot_4(frame: int) -> Image.Image:
    """Shot 4 (450-599): Dynamic finale — The Lantern Train glides past as Hana raises her lantern."""
    local = frame - 450
    p = local / 149.0
    f2 = (frame // 2) * 2
    t = frame / FPS

    img = SKY_BASE.copy()
    draw = ImageDraw.Draw(img, "RGBA")
    draw_stars(draw, frame, p * 60, -20)
    draw_crescent_moon(img, 820, 290, 58)
    draw_mountains(draw, 1140, 88, 0.0055, 0.4, (30, 32, 62, 255), p * 90)
    draw_mist_band(img, 1020, 250, (162, 118, 128), 0.52, t * 55)

    # The Lantern Train gliding right-to-left across midground
    train_y = 1040
    train_h = 310
    train_x = lerp(W + 120, -560, ease_in_out(p))
    car_w = 520
    gap = 26

    for c in range(4):
        cx0 = train_x + c * (car_w + gap)
        cx1 = cx0 + car_w
        if cx1 < -40 or cx0 > W + 40:
            continue
        # Main silhouette body
        draw.rounded_rectangle([cx0, train_y, cx1, train_y + train_h], radius=24, fill=(18, 18, 32, 255))
        # Roof warm rim
        draw.line([(cx0 + 18, train_y + 2), (cx1 - 18, train_y + 2)], fill=(255, 206, 122, 165), width=4)
        # Glowing arched windows
        for w_idx in range(4):
            wx0 = cx0 + 42 + w_idx * 112
            wx1 = wx0 + 82
            wy0 = train_y + 68
            wy1 = train_y + 205
            draw_glow(img, (wx0 + wx1) * 0.5, (wy0 + wy1) * 0.5, 110, (255, 188, 82), 0.28)
            draw.rounded_rectangle([wx0, wy0, wx1, wy1], radius=16, fill=(255, 212, 120, 248))
            draw.rectangle([wx0 + 10, wy0 + 14, wx1 - 10, wy1 - 24], fill=(255, 242, 198, 220))
        # Undercarriage glow strip
        draw.rectangle([cx0 + 24, train_y + train_h - 14, cx1 - 24, train_y + train_h - 6],
                       fill=(255, 176, 72, 180))

    # Platform floor
    draw.rectangle([0, 1490, W, H], fill=(16, 14, 28, 255))
    draw.line([(0, 1490), (W, 1490)], fill=(255, 204, 116, 150), width=5)

    # Hana raising her signal lantern to answer the train
    lift = smoothstep(p / 0.55)
    draw_hana_medium(img, W * 0.30, 1760, 1.38, f2, alert_t=1.0, lantern_lift=lift)

    # Seeded drifting golden embers
    for ex, ey, er, speed, phase in EMBERS:
        px = (ex * W - t * 240 * speed) % W
        py = (ey * H + math.sin(t * 2.4 + phase) * 28) % (H * 0.85) + 120
        a = int(170 * (0.5 + 0.5 * math.sin(t * 4.0 + phase)))
        draw.ellipse([px - er, py - er, px + er, py + er], fill=(255, 216, 124, a))

    # Next-part hook card
    ha = smoothstep((p - 0.35) / 0.25)
    if ha > 0.01:
        draw.text((W * 0.5, 480), "NEXT: PLATFORM ZERO", font=FONT_HOOK,
                  fill=(255, 240, 206, int(255 * ha)), anchor="mm")

    # Gentle fade-out at end of episode
    fade = smoothstep((p - 0.86) / 0.14)
    if fade > 0.01:
        dark = Image.new("RGBA", (W, H), (8, 8, 18, int(255 * fade)))
        img.alpha_composite(dark)

    return img


def render_frame(frame: int) -> Image.Image:
    if frame < 150:
        return render_shot_1(frame)
    elif frame < 300:
        return render_shot_2(frame)
    elif frame < 450:
        return render_shot_3(frame)
    else:
        return render_shot_4(frame)


def main():
    out_dir = Path("lantern-train/renders/ep-001/final")
    preview_dir = Path("lantern-train/renders/ep-001/preview")
    out_dir.mkdir(parents=True, exist_ok=True)
    preview_dir.mkdir(parents=True, exist_ok=True)

    mp4_path = out_dir / "the-last-lantern-train.mp4"
    wav_path = out_dir / "soundtrack.wav"
    poster_path = out_dir / "poster.png"
    sheet_path = preview_dir / "contact-sheet.png"

    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [
        ffmpeg_exe, "-y",
        "-f", "rawvideo",
        "-vcodec", "rawvideo",
        "-s", f"{W}x{H}",
        "-pix_fmt", "rgb24",
        "-r", str(FPS),
        "-i", "-",
        "-i", str(wav_path),
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "20",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "192k",
        "-ar", "48000",
        "-movflags", "+faststart",
        "-shortest",
        str(mp4_path),
    ]

    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    sheet_indices = {60, 225, 375, 520}
    sheet_thumbs = []

    for frame in range(TOTAL_FRAMES):
        img = render_frame(frame).convert("RGB")
        proc.stdin.write(img.tobytes())

        if frame == 225:
            img.save(poster_path)
        if frame in sheet_indices:
            thumb = img.resize((270, 480), Image.Resampling.LANCZOS)
            sheet_thumbs.append((frame, thumb))

        if (frame + 1) % 100 == 0:
            print(f"Rendered {frame + 1}/{TOTAL_FRAMES} frames...")

    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg exited with code {rc}")

    # Save 4-panel contact sheet for visual QA
    sheet = Image.new("RGB", (270 * 4, 480), (10, 10, 20))
    for i, (_, th) in enumerate(sorted(sheet_thumbs, key=lambda x: x[0])):
        sheet.paste(th, (i * 270, 0))
    sheet.save(sheet_path)

    print(f"Final MP4: {mp4_path}")
    print(f"Poster: {poster_path}")
    print(f"Contact sheet: {sheet_path}")


if __name__ == "__main__":
    main()
