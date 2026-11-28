"""Paint Wormhole's PNG assets for each palette: dial, worm segments,
halos and voids.

Everything that moves is assembled from these sprites by WFF transforms in
generate_xml.py; nothing here runs on the watch. Run this before
generate_xml.py (which imports the shared geometry and palettes below).

Every sprite is painted once per palette as wormhole_<part>_<palette>.png.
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
HUB_R = 16            # event-horizon radius of the centre void
VOID_EXTENT = 2.4     # sprite half-size / event-horizon radius


def rgb(*v):
    return np.array(v, dtype=float)


# ---- palettes ----------------------------------------------------------------
# Restraint is the point: low saturation, most of the dial near black, light
# only where something is alive. Each braid has three close shades so the
# strands read apart without turning into a rainbow.
PALETTES = {
    "abyssal": dict(
        label="Abyssal",
        bg_in=rgb(0.008, 0.009, 0.020), bg_out=rgb(0.020, 0.016, 0.040), cloud=rgb(0.045, 0.040, 0.105),
        vein=rgb(0.30, 0.26, 0.55), marker=rgb(0.56, 0.62, 0.72), dust=rgb(0.50, 0.58, 0.72),
        hour=[rgb(0.30, 0.72, 0.62), rgb(0.40, 0.74, 0.50), rgb(0.24, 0.60, 0.68)],
        minute=[rgb(0.70, 0.84, 0.86), rgb(0.78, 0.80, 0.88), rgb(0.60, 0.82, 0.78)],
        second=rgb(0.80, 0.18, 0.28), second_dark="#E8140308",
        second_lit=("#FFC8304A", "#FF8E2236"),
        ring=rgb(0.70, 0.66, 0.90), disk=rgb(0.34, 0.27, 0.60),
        deep=rgb(0.020, 0.012, 0.050), outline=rgb(0.010, 0.008, 0.022),
        sleep=("#FF1D5149", "#FF41606A"),
    ),
    "spore": dict(
        label="Spore",
        bg_in=rgb(0.010, 0.011, 0.006), bg_out=rgb(0.026, 0.026, 0.012), cloud=rgb(0.070, 0.072, 0.028),
        vein=rgb(0.48, 0.46, 0.20), marker=rgb(0.72, 0.68, 0.50), dust=rgb(0.70, 0.66, 0.42),
        hour=[rgb(0.62, 0.72, 0.24), rgb(0.72, 0.66, 0.22), rgb(0.50, 0.66, 0.30)],
        minute=[rgb(0.88, 0.84, 0.62), rgb(0.82, 0.86, 0.66), rgb(0.92, 0.80, 0.56)],
        second=rgb(0.95, 0.50, 0.14), second_dark="#E8120802",
        second_lit=("#FFE88A2A", "#FFA05A1C"),
        ring=rgb(0.96, 0.76, 0.42), disk=rgb(0.58, 0.34, 0.10),
        deep=rgb(0.030, 0.026, 0.008), outline=rgb(0.014, 0.012, 0.004),
        sleep=("#FF4E5A1E", "#FF6A6446"),
    ),
}


def grid(n):
    """Normalised coordinates in [-1, 1] for an n x n sprite."""
    v = (np.arange(n) + 0.5) / n * 2 - 1
    y, x = np.meshgrid(v, v, indexing="ij")
    return x, y, np.hypot(x, y), np.arctan2(y, x)


def save(name, color, alpha, size=None):
    color = np.clip(np.broadcast_to(color, alpha.shape + (3,)), 0, 1)
    alpha = np.clip(alpha, 0, 1)
    img = Image.fromarray((np.dstack([color, alpha[..., None]]) * 255 + 0.5).astype(np.uint8), "RGBA")
    if size:
        img = img.resize(size if isinstance(size, tuple) else (size, size), Image.LANCZOS)
    img.save(ASSETS / f"{name}.png", optimize=True)


def over(dst_rgb, dst_a, src_rgb, src_a):
    """Porter-Duff source-over on straight (non-premultiplied) colour."""
    src_rgb = np.broadcast_to(src_rgb, dst_rgb.shape)
    a = src_a + dst_a * (1 - src_a)
    safe = np.maximum(a, 1e-6)[..., None]
    out = (src_rgb * src_a[..., None] + dst_rgb * (dst_a * (1 - src_a))[..., None]) / safe
    return out, a


def smooth_noise(n, scale, seed):
    rng = np.random.default_rng(seed)
    z = gaussian_filter(rng.random((n, n)), scale, mode="wrap")
    return (z - z.min()) / (z.max() - z.min())


# ---- worm parts -------------------------------------------------------------
def bead(name, col, p, n=96, deep=False):
    """One body segment.

    Segments overlap by about two thirds of a diameter, so only the leading
    arc of each soft rim shows -- a faint annular ring -- and the cores merge
    into one dim inner light. Contrast is kept low on purpose: the body
    should read as wet tissue lit from within, not a string of beads. The
    deep variant is the same segment at the back of the braid, sunk into
    the murk."""
    x, y, r, _ = grid(n * 3)
    # soft shoulder: neighbouring segments melt into one tube
    alpha = np.clip((1 - r) / 0.30, 0, 1) ** 1.3
    rim = np.exp(-((r - 0.80) / 0.07) ** 2)
    core = np.exp(-(r / 0.50) ** 2)
    sheen = np.exp(-((x + 0.08) ** 2 + (y + 0.32) ** 2) / 0.02)
    lit = col * (0.20 + 0.68 * core[..., None]) + col * sheen[..., None] * 0.10
    lit = lit * (1 - 0.45 * rim[..., None]) + p["outline"] * 0.45 * rim[..., None]
    if deep:
        lit = lit * 0.30 + p["deep"]
    save(name, lit, alpha, n)


def halo(name, col, n=64):
    _, _, r, _ = grid(n * 2)
    a = np.exp(-(r / 0.50) ** 2) * 0.36 * np.clip(1 - r, 0, 1)
    save(name, col, a, n)


# ---- voids --------------------------------------------------------------------
def void(name, p, n=192):
    """Event horizon: an opaque core inside a wide gradient of light being
    swallowed, with one hair-thin photon ring that is a little brighter on
    one side (as if the light were moving). Nothing neon."""
    x, y, r, ang = grid(n * 2)
    rn = r * VOID_EXTENT
    shadow = np.clip(1.0 - (rn - 0.95) / 1.1, 0, 1) ** 1.8 * 0.92
    a = shadow * np.clip((VOID_EXTENT - rn) * 3, 0, 1)
    a = np.maximum(a, np.clip((0.985 - rn) * 40, 0, 1))
    out = np.zeros(r.shape + (3,))
    side = 0.35 + 0.65 * (0.5 + 0.5 * np.cos(ang + 2.2)) ** 2
    ring = np.exp(-((rn - 1.0) / 0.040) ** 2) * (0.30 + 0.45 * side)
    corona = np.exp(-((rn - 1.08) / 0.30) ** 2) * 0.10 * side
    ga = np.clip(ring + corona, 0, 1)
    out, a = over(out, a, p["ring"] * 0.85, ga)
    save(name, out, a, n)


def swirl(name, p, n=192, arms=3):
    """Faint inflowing filaments around a void (spun by the XML)."""
    x, y, r, ang = grid(n * 2)
    rn = r * VOID_EXTENT
    phase = arms * ang + 6.0 * np.log(np.maximum(rn, 1e-3))
    armv = (0.5 + 0.5 * np.sin(phase)) ** 9
    band = np.exp(-((rn - 1.5) / 0.38) ** 2) * np.clip((rn - 1.05) * 6, 0, 1)
    fade = 0.35 + 0.65 * (0.5 + 0.5 * np.cos(ang + 2.2))
    a = np.clip(armv * band * fade * 0.42, 0, 1)
    save(name, p["disk"] * 0.6 + p["ring"] * 0.4, a, n)


def shock(name, p, n=160):
    _, _, r, _ = grid(n * 2)
    a = np.exp(-((r - 0.86) / 0.022) ** 2) * 0.45 + np.exp(-((r - 0.80) / 0.10) ** 2) * 0.10
    save(name, p["ring"], a, n)


def scar(name, p, n=96):
    """What a departing void leaves: a bruise of dimmed space and a faint ring."""
    _, _, r, _ = grid(n * 2)
    rn = r * VOID_EXTENT
    dark = np.clip(1 - rn / 1.5, 0, 1) ** 1.5 * 0.6
    ring = np.exp(-((rn - 1.0) / 0.08) ** 2) * 0.35
    out, a = over(np.zeros(r.shape + (3,)), dark, p["ring"], ring)
    save(name, out, a, n)


def tether_box(radius, step_deg=6, pad=12):
    """Bounding box (x, y, w, h) of the arc a void jumps along, in the
    hand's own frame (current position at 12 o'clock, previous behind it)."""
    angs = np.radians(np.linspace(-step_deg, 0, 50))
    xs = C + radius * np.sin(angs)
    ys = C - radius * np.cos(angs)
    x0, x1 = math.floor(xs.min() - pad), math.ceil(xs.max() + pad)
    y0, y1 = math.floor(ys.min() - pad), math.ceil(ys.max() + pad)
    return x0, y0, x1 - x0, y1 - y0


def tether(name, p, radius, step_deg=6):
    """A fine smear of motes along the arc between the old and new tick
    position, thickening toward the new one."""
    x0, y0, w, h = tether_box(radius, step_deg)
    k = 4
    rng = np.random.default_rng(int(radius))
    acc = np.zeros((h * k, w * k))
    yy, xx = np.mgrid[0:h * k, 0:w * k] / k
    for i in range(110):
        u = i / 109
        a = math.radians(-step_deg * (1 - u))
        rr = radius + rng.normal(0, 1.6 * (1 - u) + 0.3)
        px = C + rr * math.sin(a) - x0
        py = C - rr * math.cos(a) - y0
        s = 0.35 + 0.5 * u
        acc += np.exp(-((xx - px) ** 2 + (yy - py) ** 2) / s ** 2) * (0.15 + 0.55 * u)
    acc = acc + gaussian_filter(acc, 2.0 * k) * 1.2
    save(name, p["ring"], np.clip(acc * 0.6, 0, 1), (w * 2, h * 2))


def mote(name, p, n=32):
    _, _, r, _ = grid(n * 2)
    a = np.exp(-(r / 0.20) ** 2) * 0.9 + np.exp(-(r / 0.55) ** 2) * 0.15
    save(name, p["dust"], a, n)


# ---- dial -------------------------------------------------------------------
def abyss(name, p, n=SIZE * 2):
    yy, xx = np.mgrid[0:n, 0:n] / n * SIZE
    d = np.hypot(xx - C, yy - C) / C
    base = p["bg_in"] * (1 - d[..., None]) + p["bg_out"] * d[..., None]
    cloud = 0.6 * smooth_noise(n, n / 9, 3) + 0.4 * smooth_noise(n, n / 26, 4)
    cloud = np.clip((cloud - 0.45) * 2.2, 0, 1) ** 2.2
    base = base + cloud[..., None] * p["cloud"] * 0.7
    rng = np.random.default_rng(11)
    dust = np.zeros((n, n))
    for _ in range(170):
        x, y = rng.random(2) * n
        if math.hypot(x - n / 2, y - n / 2) < n * 0.47:
            dust[int(y), int(x)] = rng.random() ** 3 * 2.5
    dust = gaussian_filter(dust, 1.3)
    base = base + dust[..., None] * p["dust"] * 0.45
    base = base * np.clip(1.08 - d ** 6 * 0.6, 0, 1)[..., None]
    img = Image.fromarray((np.clip(base, 0, 1) * 255).astype(np.uint8), "RGB")
    img.resize((SIZE, SIZE), Image.LANCZOS).save(ASSETS / f"{name}.png", optimize=True)


def veins(name, p, n=SIZE * 2):
    """Faint capillaries in the dark, turned slowly by the XML."""
    v = smooth_noise(n, n / 30, 7)
    w2 = smooth_noise(n, n / 13, 8)
    yy, xx = np.mgrid[0:n, 0:n] / n * SIZE
    d = np.hypot(xx - C, yy - C) / C
    lines = np.exp(-((v - 0.5) / 0.006) ** 2) + 0.5 * np.exp(-((w2 - 0.5) / 0.005) ** 2)
    lines = gaussian_filter(lines, 0.6)
    a = np.clip(lines * 0.10 * (0.2 + 0.8 * d) * (d < 0.96), 0, 1)
    save(name, p["vein"], a, SIZE)


def markers(name, p, n=SIZE * 2):
    """Hairline ticks: sixty pinpricks, twelve short radial strokes, the
    quarters a little longer. A faint membrane at the rim."""
    k = n / SIZE
    yy, xx = np.mgrid[0:n, 0:n] / k
    acc = np.zeros((n, n))
    rad = np.hypot(xx - C, yy - C)
    ang = np.arctan2(xx - C, -(yy - C))
    for i in range(60):
        a0 = 2 * math.pi * i / 60
        da = np.angle(np.exp(1j * (ang - a0)))
        lateral = np.abs(da) * rad
        if i % 5:
            x, y = C + 211 * math.sin(a0), C - 211 * math.cos(a0)
            acc += np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / 0.8 ** 2) * 0.35
        else:
            L = 11 if i % 15 == 0 else 7
            inside = np.clip((rad - (214 - L)) * 2, 0, 1) * np.clip((214 - rad) * 2, 0, 1)
            acc += np.exp(-(lateral / (0.75 if i % 15 else 0.9)) ** 2) * inside * (np.abs(da) < 0.2) * 0.85
    glow = gaussian_filter(acc, 2.5 * k) * 0.6
    membrane = np.exp(-((rad - 221.5) / 0.7) ** 2) * 0.12 * (0.6 + 0.4 * np.sin(np.arctan2(yy - C, xx - C) * 19))
    a = np.clip(acc + glow + membrane, 0, 1)
    save(name, p["marker"], a, SIZE)


def paint(pal):
    p = PALETTES[pal]
    s = f"_{pal}"
    abyss("wormhole_abyss" + s, p)
    veins("wormhole_veins" + s, p)
    markers("wormhole_markers" + s, p)
    for hand in ("hour", "minute"):
        for j, col in enumerate(p[hand]):
            bead(f"wormhole_bead_{hand}{j}{s}", col, p)
            bead(f"wormhole_bead_{hand}{j}_deep{s}", col, p, deep=True)
        halo(f"wormhole_halo_{hand}{s}", p[hand][0])
    halo("wormhole_halo_second" + s, p["second"])
    void("wormhole_void" + s, p)
    swirl("wormhole_swirl" + s, p)
    shock("wormhole_shock" + s, p)
    scar("wormhole_scar" + s, p)
    tether("wormhole_tether_second" + s, p, SECOND_TIP)
    tether("wormhole_tether_minute" + s, p, MINUTE_TIP)
    mote("wormhole_mote" + s, p)


def main():
    ASSETS.mkdir(exist_ok=True)
    for old in ASSETS.glob("*.png"):
        old.unlink()
    for pal in PALETTES:
        paint(pal)


if __name__ == "__main__":
    main()
