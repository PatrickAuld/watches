"""Paint Wormhole's PNG assets: dial, worm segments, heads, halos and voids.

Everything that moves is assembled from these sprites by WFF transforms in
generate_xml.py; nothing here runs on the watch. Run this before
generate_xml.py (which imports the shared geometry below).
"""
from pathlib import Path
import math

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

HERE = Path(__file__).parent
ASSETS = HERE / "assets"
SIZE = 450
C = SIZE / 2

# ---- shared geometry (generate_xml.py imports these) -----------------------
HOUR_TIP = 112        # radius of the hour void
MINUTE_TIP = 170      # radius of the minute void
SECOND_TIP = 190      # radius of the second void
HUB_R = 21            # event-horizon radius of the centre void
VOID_EXTENT = 2.4     # sprite half-size / event-horizon radius

# ---- palette: "abyssal" -----------------------------------------------------
HOUR = np.array([0.10, 0.88, 0.64])
MINUTE = np.array([0.58, 0.95, 1.00])
SECOND = np.array([1.00, 0.24, 0.47])
RING = np.array([0.74, 0.54, 1.00])
DISK = np.array([0.46, 0.30, 0.96])
MARKER = np.array([0.46, 0.76, 0.92])
OUTLINE = np.array([0.012, 0.008, 0.03])
# each worm in a braid gets its own shade so the strands read apart
WORM_COLORS = {
    "hour": [HOUR, np.array([0.30, 0.92, 0.40]), np.array([0.04, 0.70, 0.78])],
    "minute": [MINUTE, np.array([0.78, 0.86, 1.00]), np.array([0.45, 1.00, 0.85])],
}


def grid(n):
    """Normalised coordinates in [-1, 1] for an n x n sprite."""
    v = (np.arange(n) + 0.5) / n * 2 - 1
    y, x = np.meshgrid(v, v, indexing="ij")
    return x, y, np.hypot(x, y), np.arctan2(y, x)


def save(name, rgb, alpha, size=None):
    rgb = np.clip(rgb, 0, 1)
    alpha = np.clip(alpha, 0, 1)
    arr = np.dstack([rgb, alpha[..., None]]) if rgb.ndim == 3 else None
    img = Image.fromarray((arr * 255 + 0.5).astype(np.uint8), "RGBA")
    if size:
        img = img.resize((size, size), Image.LANCZOS)
    img.save(ASSETS / f"{name}.png", optimize=True)


def over(dst_rgb, dst_a, src_rgb, src_a):
    """Porter-Duff source-over on straight (non-premultiplied) colour."""
    a = src_a + dst_a * (1 - src_a)
    safe = np.maximum(a, 1e-6)[..., None]
    rgb = (src_rgb * src_a[..., None] + dst_rgb * (dst_a * (1 - src_a))[..., None]) / safe
    return rgb, a


def smooth_noise(n, scale, seed):
    rng = np.random.default_rng(seed)
    z = gaussian_filter(rng.random((n, n)), scale, mode="wrap")
    return (z - z.min()) / (z.max() - z.min())


# ---- worm parts -------------------------------------------------------------
def bead(name, col, n=96, deep=False):
    """One body segment: a translucent-looking disc with a luminous spine
    and a thin darker rim.

    Segments overlap by about two thirds of a diameter along the body, so
    only the leading arc of each rim shows -- a fine annelid ring -- and the
    spines merge into one glowing core. The deep variant is the same
    segment seen at the back of the braid: opaque but sunk into the murk."""
    x, y, r, _ = grid(n * 3)
    edge = np.clip((1 - r) * n * 1.5, 0, 1)
    rim = np.clip((r - 0.80) / 0.14, 0, 1) ** 1.5
    spine = np.exp(-(r / 0.48) ** 2)
    sheen = np.exp(-((x + 0.12) ** 2 + (y + 0.28) ** 2) / 0.025)
    lit = col * 0.40 + (col * 0.75 + 0.25) * spine[..., None] * 0.85 + sheen[..., None] * 0.15
    lit = lit * (1 - rim[..., None]) + (col * 0.10 + OUTLINE) * rim[..., None]
    if deep:
        lit = lit * 0.36 + np.array([0.03, 0.015, 0.08])
    save(name, lit, edge, n)


def halo(name, col, n=64):
    _, _, r, _ = grid(n * 2)
    a = np.exp(-(r / 0.48) ** 2) * 0.55 * np.clip(1 - r, 0, 1)
    save(name, np.broadcast_to(col, a.shape + (3,)), a, n)


def head(name, col, n=128):
    """Head pointing up: a swollen segment, a dark ringed maw and three
    feelers ending in bioluminescent bulbs."""
    s = n * 3
    x, y, r, _ = grid(s)
    rgb = np.zeros((s, s, 3))
    a = np.zeros((s, s))
    # feelers first, under the head
    fe = np.zeros((s, s))
    for k, (spread, length) in enumerate(((-0.62, 0.78), (0.0, 0.92), (0.62, 0.78))):
        for t in np.linspace(0, 1, 400):
            ang = spread * t + 0.25 * math.sin(t * 5 + k) * t
            fx = math.sin(ang) * length * t * 0.95
            fy = -0.18 - math.cos(ang) * length * t * 0.88
            w = 0.022 * (1 - 0.6 * t)
            fe = np.maximum(fe, np.exp(-((x - fx) ** 2 + (y - fy) ** 2) / w ** 2))
        bx, by = math.sin(spread) * length * 0.95, -0.18 - math.cos(spread) * length * 0.88
        fe = np.maximum(fe, np.exp(-((x - bx) ** 2 + (y - by) ** 2) / 0.045 ** 2) * 1.0)
    glow = gaussian_filter(fe, s * 0.02)
    rgb, a = over(rgb, a, np.broadcast_to(col * 0.9 + 0.1, rgb.shape), np.clip(fe * 1.2 + glow * 0.6, 0, 1))
    # head body
    hr = np.hypot(x / 0.40, (y - 0.12) / 0.46)
    edge = np.clip((1 - hr) * s * 0.02, 0, 1)
    inner = np.clip((0.82 - hr) * s * 0.02, 0, 1)
    spine = np.exp(-(hr / 0.5) ** 2)
    lit = col * 0.30 + (col * 0.8 + 0.2) * spine[..., None] * 0.75
    body = OUTLINE * (1 - inner[..., None]) + lit * inner[..., None]
    # maw: dark mouth near the front with a glowing lip
    mr = np.hypot(x / 0.16, (y + 0.12) / 0.12)
    lip = np.exp(-((mr - 1) / 0.25) ** 2)
    body = body * (1 - np.clip((1 - mr) * 8, 0, 1)[..., None]) + (col * 0.6 + 0.4) * lip[..., None] * 0.8 * edge[..., None]
    rgb, a = over(rgb, a, body, edge)
    save(name, rgb, a, n)


# ---- voids --------------------------------------------------------------------
def void(name, n=192):
    """Event horizon: an opaque core that drinks the light around it, a
    thin photon ring and a violet corona. The sprite's half-size is
    VOID_EXTENT horizon radii."""
    x, y, r, ang = grid(n * 2)
    rn = r * VOID_EXTENT                      # in horizon radii
    rgb = np.zeros(r.shape + (3,))
    shadow = np.clip(1.0 - (rn - 0.92) / 0.75, 0, 1) ** 1.6
    a = np.clip(shadow, 0, 1) * np.clip((VOID_EXTENT - rn) * 4, 0, 1)
    core = np.clip((0.97 - rn) * 30, 0, 1)
    a = np.maximum(a, core)
    corona = np.exp(-((rn - 1.0) / 0.32) ** 2) * 0.45 + np.exp(-((rn - 1.0) / 0.9) ** 2) * 0.12
    ring = np.exp(-((rn - 1.0) / 0.055) ** 2)
    glow_rgb = (RING * 0.75 + 0.25) * ring[..., None] + RING * corona[..., None]
    glow_a = np.clip(ring * 0.95 + corona, 0, 1)
    rgb, a = over(rgb, a, glow_rgb / np.maximum(glow_a, 1e-6)[..., None], glow_a)
    save(name, rgb, a, n)


def swirl(name, n=192, arms=3):
    """Accretion arms that rotate around a void (a separate layer so the
    XML can spin it). Brighter on one side, like a Doppler-boosted disk."""
    x, y, r, ang = grid(n * 2)
    rn = r * VOID_EXTENT
    phase = arms * ang + 5.0 * np.log(np.maximum(rn, 1e-3))
    armv = (0.5 + 0.5 * np.sin(phase)) ** 5
    band = np.exp(-((rn - 1.55) / 0.42) ** 2) * (rn > 1.02)
    dop = 0.45 + 0.55 * (0.5 + 0.5 * np.cos(ang + 0.6))
    a = np.clip(armv * band * dop * 0.95 + band * 0.08, 0, 1)
    fine = (0.5 + 0.5 * np.sin(phase * 3 + 2.0)) ** 3 * band * 0.35
    a = np.clip(a + fine * dop, 0, 1)
    rgb = DISK * (1 - armv[..., None] * 0.5) + (RING * 0.6 + 0.4) * armv[..., None] * 0.5
    save(name, rgb, a, n)


def shock(name, n=160):
    _, _, r, _ = grid(n * 2)
    a = np.exp(-((r - 0.86) / 0.035) ** 2) * 0.9 + np.exp(-((r - 0.80) / 0.12) ** 2) * 0.3
    a = np.clip(a, 0, 1)
    save(name, np.broadcast_to(RING * 0.7 + 0.3, a.shape + (3,)), a, n)


def scar(name, n=96):
    """What a departing void leaves: a bruise of dimmed space and a faint ring."""
    _, _, r, _ = grid(n * 2)
    rn = r * VOID_EXTENT
    dark = np.clip(1 - rn / 1.4, 0, 1) ** 1.5 * 0.75
    ring = np.exp(-((rn - 1.05) / 0.12) ** 2) * 0.8
    rgb, a = over(np.zeros(r.shape + (3,)), dark, np.broadcast_to(RING, r.shape + (3,)), ring)
    save(name, rgb, a, n)


def tether_box(radius, step_deg=6, pad=12):
    """Bounding box (x, y, w, h) of the arc a void jumps along, in the
    hand's own frame (current position at 12 o'clock, previous behind it)."""
    angs = np.radians(np.linspace(-step_deg, 0, 50))
    xs = C + radius * np.sin(angs)
    ys = C - radius * np.cos(angs)
    x0, x1 = math.floor(xs.min() - pad), math.ceil(xs.max() + pad)
    y0, y1 = math.floor(ys.min() - pad), math.ceil(ys.max() + pad)
    return x0, y0, x1 - x0, y1 - y0


def tether(name, radius, step_deg=6):
    """Spray of motes along the arc between the old and new tick position,
    brightening toward the new one."""
    x0, y0, w, h = tether_box(radius, step_deg)
    k = 4
    W, H = w * k, h * k
    rng = np.random.default_rng(int(radius))
    acc = np.zeros((H, W))
    yy, xx = np.mgrid[0:H, 0:W] / k
    for i in range(140):
        u = i / 139
        a = math.radians(-step_deg * (1 - u))
        rr = radius + rng.normal(0, 2.2 * (1 - u) + 0.4)
        px = C + rr * math.sin(a) - x0
        py = C - rr * math.cos(a) - y0
        s = 0.45 + 0.9 * u
        acc += np.exp(-((xx - px) ** 2 + (yy - py) ** 2) / s ** 2) * (0.25 + 0.75 * u)
    acc = acc + gaussian_filter(acc, 2.5 * k) * 1.5
    a = np.clip(acc * 0.8, 0, 1)
    img = Image.fromarray((np.dstack([np.broadcast_to(RING * 0.6 + 0.4, a.shape + (3,)), a[..., None]]) * 255).astype(np.uint8), "RGBA")
    img.resize((w * 2, h * 2), Image.LANCZOS).save(ASSETS / f"{name}.png", optimize=True)


def mote(name, n=32):
    _, _, r, _ = grid(n * 2)
    a = np.exp(-(r / 0.22) ** 2) + np.exp(-(r / 0.6) ** 2) * 0.25
    save(name, np.broadcast_to(MARKER * 0.6 + 0.4, a.shape + (3,)), np.clip(a, 0, 1), n)


# ---- dial -------------------------------------------------------------------
def background(n=SIZE * 2):
    yy, xx = np.mgrid[0:n, 0:n] / n * SIZE
    d = np.hypot(xx - C, yy - C) / C
    base = np.zeros((n, n, 3))
    a, b, neb = np.array([0.018, 0.012, 0.05]), np.array([0.045, 0.02, 0.09]), np.array([0.10, 0.05, 0.24])
    base += a * (1 - d[..., None]) + b * d[..., None]
    cloud = 0.6 * smooth_noise(n, n / 9, 3) + 0.4 * smooth_noise(n, n / 30, 4)
    cloud = np.clip((cloud - 0.42) * 2.1, 0, 1) ** 2
    base += cloud[..., None] * neb * 0.55
    rng = np.random.default_rng(11)
    dust = np.zeros((n, n))
    for _ in range(260):
        x, y = rng.random(2) * n
        if math.hypot(x - n / 2, y - n / 2) < n * 0.48:
            dust[int(y), int(x)] = rng.random() ** 2 * 4
    dust = gaussian_filter(dust, 1.6)
    base += dust[..., None] * (MARKER * 0.5 + 0.2) * 0.8
    base *= np.clip(1.12 - d ** 5 * 0.55, 0, 1)[..., None]
    img = Image.fromarray((np.clip(base, 0, 1) * 255).astype(np.uint8), "RGB")
    img.resize((SIZE, SIZE), Image.LANCZOS).save(ASSETS / "wormhole_abyss.png", optimize=True)


def veins(n=SIZE * 2):
    """Membrane veins: a slowly turning overlay so the abyss itself flows."""
    v = smooth_noise(n, n / 32, 7)
    w = smooth_noise(n, n / 14, 8)
    yy, xx = np.mgrid[0:n, 0:n] / n * SIZE
    d = np.hypot(xx - C, yy - C) / C
    lines = np.exp(-((v - 0.5) / 0.010) ** 2) + 0.6 * np.exp(-((w - 0.5) / 0.008) ** 2)
    lines = gaussian_filter(lines, 0.7)
    a = np.clip(lines * 0.17 * (0.25 + 0.75 * d) * (d < 0.985), 0, 1)
    rgb = np.broadcast_to(np.array([0.36, 0.22, 0.70]), a.shape + (3,))
    save("wormhole_veins", rgb, a, SIZE)


def markers(n=SIZE * 2):
    yy, xx = np.mgrid[0:n, 0:n] / n * SIZE
    acc = np.zeros((n, n))
    for i in range(60):
        ang = 2 * math.pi * i / 60
        rr = 210
        x, y = C + rr * math.sin(ang), C - rr * math.cos(ang)
        rad = 4.6 if i % 15 == 0 else 2.9 if i % 5 == 0 else 1.0
        val = 1.0 if i % 5 == 0 else 0.45
        acc += np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / rad ** 2) * val
    glow = gaussian_filter(acc, 3.2 * n / SIZE) * 2.2
    d = np.hypot(xx - C, yy - C)
    ang = np.arctan2(yy - C, xx - C)
    membrane = np.exp(-((d - 222) / 1.1) ** 2) * 0.35 * (0.55 + 0.45 * np.sin(ang * 23 + 2 * np.sin(ang * 5)))
    a = np.clip(acc * 0.9 + glow + membrane, 0, 1)
    rgb = MARKER * 0.75 + 0.25 * np.clip(acc, 0, 1)[..., None]
    save("wormhole_markers", rgb, a, SIZE)


def main():
    ASSETS.mkdir(exist_ok=True)
    background()
    veins()
    markers()
    for hand, cols in WORM_COLORS.items():
        for j, col in enumerate(cols):
            bead(f"wormhole_bead_{hand}{j}", col)
            bead(f"wormhole_bead_{hand}{j}_deep", col, deep=True)
    halo("wormhole_halo_hour", HOUR)
    halo("wormhole_halo_minute", MINUTE)
    halo("wormhole_halo_second", SECOND)
    head("wormhole_head_hour", HOUR)
    head("wormhole_head_minute", MINUTE)
    void("wormhole_void")
    swirl("wormhole_swirl")
    shock("wormhole_shock")
    scar("wormhole_scar")
    tether("wormhole_tether_second", SECOND_TIP)
    tether("wormhole_tether_minute", MINUTE_TIP)
    mote("wormhole_mote")


if __name__ == "__main__":
    main()
