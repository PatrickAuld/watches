#!/usr/bin/env python3
"""Absence assets: nautical chart, probability haze, contour refuges.

Everything is painted with PIL + numpy at 2x and downscaled, so glow
falloff and contour lines are smooth rather than flat-shape hard.
Refuge sprites are transparent PNGs with feathered edges; the XML
only crossfades their alpha over the 12-hour search.
"""
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "assets")
SS = 2  # supersample

# Refuge sites in dial coords (450 space): (x, y, radius)
REFUGES = [
    (332, 128, 96),   # large survivor, upper right (sample)
    (138, 348, 62),   # small survivor, lower left (sample)
    (112, 116, 56),
    (240, 202, 64),
    (366, 322, 58),
    (152, 240, 52),
    (268, 352, 54),
    (196, 96, 48),
]


def save(img, name, size):
    img = img.resize((size, size), Image.LANCZOS)
    img.save(os.path.join(ASSETS, name))
    print(name, img.size)


def chart():
    S = 450 * SS
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float64)
    cx = cy = S / 2
    r = np.hypot(xx - cx, yy - cy) / (S / 2)
    # deep indigo, slightly lighter toward upper right like the sample
    lift = np.clip(0.5 + (xx - yy) / S, 0, 1)
    base = np.zeros((S, S, 3))
    deep = np.array([3, 6, 20.0])
    mid = np.array([16, 30, 68.0])
    t = np.clip(1 - r, 0, 1) ** 1.4 * 0.75 + lift * 0.18
    for c in range(3):
        base[:, :, c] = deep[c] + (mid[c] - deep[c]) * t
    rng = np.random.default_rng(7)
    base += rng.normal(0, 2.2, (S, S, 1))  # paper grain
    img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    d = ImageDraw.Draw(img, "RGBA")
    faint = (150, 175, 220, 52)
    fainter = (150, 175, 220, 32)
    # graticule: gently curved meridians / parallels (spherical chart feel)
    for k in range(-4, 5):
        off = k * 56 * SS
        pts = []
        for y in range(0, S + 1, 8):
            bow = 26 * SS * math.sin(math.pi * y / S) * (1 if k >= 0 else -1) * min(abs(k), 2) / 2
            pts.append((cx + off + bow * (abs(k) / 4), y))
        d.line(pts, fill=faint if k == 0 else fainter, width=SS)
        pts = []
        for x in range(0, S + 1, 8):
            bow = 20 * SS * math.sin(math.pi * x / S) * (1 if k >= 0 else -1) * min(abs(k), 2) / 2
            pts.append((x, cy + off + bow * (abs(k) / 4)))
        d.line(pts, fill=faint if k == 0 else fainter, width=SS)
    # range rings
    for rr in (74, 148, 222):
        d.ellipse([cx - rr * SS, cy - rr * SS, cx + rr * SS, cy + rr * SS],
                  outline=fainter, width=SS)
    # rim + minute ticks
    d.ellipse([3 * SS, 3 * SS, S - 3 * SS, S - 3 * SS],
              outline=(232, 226, 205, 150), width=SS)
    d.ellipse([9 * SS, 9 * SS, S - 9 * SS, S - 9 * SS],
              outline=(232, 226, 205, 55), width=SS)
    for m in range(60):
        a = math.radians(m * 6)
        big = m % 5 == 0
        r0 = (225 - (13 if big else 8)) * SS
        r1 = 221 * SS
        d.line([cx + r0 * math.sin(a), cy - r0 * math.cos(a),
                cx + r1 * math.sin(a), cy - r1 * math.cos(a)],
               fill=(232, 226, 205, 130 if big else 70), width=SS)
    # vignette
    vig = np.clip((r - 0.72) / 0.28, 0, 1) ** 2 * 120
    arr = np.asarray(img).astype(np.float64)
    arr[:, :, :3] -= vig[:, :, None]
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
    save(img, "chart.png", 450)


def haze():
    """Broad amber probability field at midnight: soft gaussians at every
    refuge site plus a general wash, with faint contour structure."""
    S = 450 * SS
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float64)
    dens = np.zeros((S, S))
    for (x, y, rad) in REFUGES:
        q2 = ((xx - x * SS) ** 2 + (yy - y * SS) ** 2) / (rad * 1.9 * SS) ** 2
        dens += np.exp(-2.0 * q2)
    r = np.hypot(xx - S / 2, yy - S / 2) / (S / 2)
    dens += 0.35 * np.clip(1 - r ** 2, 0, 1)
    dens = dens / dens.max()
    # faint contours of the density field
    lev = np.abs(np.sin(dens * 22 * math.pi))
    contour = np.clip(1 - lev, 0, 1) ** 6 * np.clip(dens * 2.2, 0, 1)
    glow = dens ** 1.6
    alpha = np.clip(glow * 78 + contour * 45, 0, 255)
    alpha *= np.clip((1 - r) / 0.06, 0, 1)  # feather at rim
    col = np.zeros((S, S, 4))
    col[:, :, 0] = 255
    col[:, :, 1] = 150 + 60 * dens
    col[:, :, 2] = 40 + 60 * dens ** 2
    col[:, :, 3] = alpha
    img = Image.fromarray(col.astype(np.uint8), "RGBA").filter(
        ImageFilter.GaussianBlur(1.2 * SS))
    save(img, "haze.png", 450)


def refuge(name, seed, size=256):
    """One probability refuge: wobbly amber contour rings around a
    white-hot core, transparent and feathered at the edge."""
    S = size * SS
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float64)
    cx = cy = S / 2
    dx, dy = (xx - cx) / (S / 2), (yy - cy) / (S / 2)
    r = np.hypot(dx, dy)
    th = np.arctan2(dy, dx)
    rng = np.random.default_rng(seed)
    wob = np.ones_like(r)
    for k in range(2, 8):
        wob += (0.032 / k ** 0.7) * np.sin(k * th + rng.uniform(0, 6.28))
    # slight elliptical squash, rotated per seed
    rot = rng.uniform(0, 6.28)
    ex = dx * math.cos(rot) + dy * math.sin(rot)
    ey = -dx * math.sin(rot) + dy * math.cos(rot)
    q = np.hypot(ex, ey / 0.94) * wob  # noisy normalised radius
    dens = np.exp(-2.6 * q ** 2)
    # contour rings: many, tightening toward the core (log spacing)
    phase = -np.log(np.maximum(dens, 1e-4)) * 8.2
    ring = np.clip(1 - np.abs(np.sin(phase * math.pi)), 0, 1) ** 4
    ring *= np.clip(dens * 3.0, 0, 1) * np.clip((1.02 - q) / 0.25, 0, 1)
    glow = dens ** 1.35
    core = np.exp(-95 * q ** 2)
    alpha = np.clip(glow * 132 + ring * 175 + core * 255, 0, 255)
    alpha *= np.clip((1.0 - q) / 0.18, 0, 1) ** 0.7  # feather
    col = np.zeros((S, S, 4))
    heat = np.clip(dens ** 0.85, 0, 1)
    col[:, :, 0] = 255
    col[:, :, 1] = 105 + 105 * heat ** 1.6 + 45 * core
    col[:, :, 2] = 18 + 70 * heat ** 3.2 + 165 * core ** 0.8
    col[:, :, 3] = alpha
    img = Image.fromarray(col.astype(np.uint8), "RGBA").filter(
        ImageFilter.GaussianBlur(0.7 * SS))
    save(img, name, size)


if __name__ == "__main__":
    os.makedirs(ASSETS, exist_ok=True)
    chart()
    haze()
    refuge("refuge_a.png", seed=11)
    refuge("refuge_b.png", seed=23)
    refuge("refuge_c.png", seed=37)
