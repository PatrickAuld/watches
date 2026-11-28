"""Author Wormhole: an analog face whose hands are braids of living worms,
anchored by voids that tick.

Writes watchface.xml from the sprites painted by generate_assets.py (run that
first). Nothing here runs on the watch; every motion is a WFF transform.

How a hand is built
-------------------
Each hand is two groups turned to the hand angle about the dial centre:

  voids  the hand's event horizons -- one at the tip, smaller ones along
         it. This group turns in discrete ticks (second each second, minute
         each minute, hour by half a degree each minute), so the voids jump.
  worms  a braid of segmented worms laid along the hand. This group turns
         to the same tick angle but with an ease-out-back lag, so after
         every jump the worms surge after their void, overshoot slightly
         and settle. Their slither amplitude spikes on the tick and decays.

A worm is a chain of bead sprites (dark rim, glowing spine) from the hub
outward, ending in a head with feelers. Bead j at body fraction s sits at
radius r(s) along the hand with a lateral offset

  lat = A env(s) J (sin(k r + phi + w1 T) + 0.28 sin(k2 r + phi2 - w2 T))
          (1 + 0.3 sin(phi3 + w3 T)) + curl(s) sin(phi4 + w4 T)

T is a one-hour clock in seconds with milliseconds. The main wave runs
inward, so each worm swims outward against it like an eel. All worms of a
hand share the wave number and are phase-offset by 2 pi / n, so they wind
as a braid, but each has a slightly different w1 so the braid slowly
re-plaits itself. Along the body a small longitudinal wave (peristalsis)
bunches and stretches the segments; the whole worm creeps in and out and
its tail end curls. Every angular rate is a whole number of cycles per hour,
so T can wrap at 3600 s without a seam.

Over-under: depth is cos of the main wave's phase (the helix the braid
projects from). Every bead is emitted twice: a back copy drawn first,
visible while depth < 0.15, and a front copy drawn after all back copies,
visible while depth > -0.15. That makes worms pass behind and in front of
each other at crossings, and the back copies dim into the murk.

Ambient replaces the live worms with static dim filaments (no expressions)
and keeps the voids and markers.
"""
from pathlib import Path
import math
import xml.etree.ElementTree as ET

import numpy as np

from generate_assets import (C, HOUR_TIP, MINUTE_TIP, SECOND_TIP, HUB_R, VOID_EXTENT,
                             PALETTES, tether_box)

HERE = Path(__file__).parent
SIZE = 450

T = "([SECONDS_SINCE_EPOCH] % 3600 + [MILLISECOND] / 1000)"
TWO_PI = 2 * math.pi


def w(n):
    """Angular rate (rad/s) of n whole cycles per hour."""
    return TWO_PI * n / 3600


def f(v):
    s = f"{v:.3f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def ease(u):
    """Ease-out-back on u in [0, 1]: overshoots ~10% then settles."""
    return f"(1 + 2.70158 * ({u} - 1) * ({u} - 1) * ({u} - 1) + 1.70158 * ({u} - 1) * ({u} - 1))"


MS_MIN = "([SECOND] * 1000 + [MILLISECOND])"
U_SEC = "clamp([MILLISECOND] / 420, 0, 1)"
U_MIN = f"clamp({MS_MIN} / 950, 0, 1)"
HOUR_BASE = "(([HOUR_0_23] % 12) * 30)"

ANGLES = {
    "hour": (f"{HOUR_BASE} + [MINUTE] * 0.5", f"{HOUR_BASE} + ([MINUTE] - 1 + {ease(U_MIN)}) * 0.5"),
    "minute": ("[MINUTE] * 6", f"([MINUTE] - 1 + {ease(U_MIN)}) * 6"),
    "second": ("[SECOND] * 6", f"([SECOND] - 1 + {ease(U_SEC)}) * 6"),
}
JOLT = {
    "hour": f"(1 + 0.45 * pow(1 - clamp({MS_MIN} / 1600, 0, 1), 2))",
    "minute": f"(1 + 0.9 * pow(1 - clamp({MS_MIN} / 1600, 0, 1), 2))",
    "second": "(1 + 1.1 * pow(1 - clamp([MILLISECOND] / 700, 0, 1), 2))",
}

# name, worms, beads, diameter, amplitude, r0, r1 (tips), cycles along body, base rate (cycles/hour)
HANDS = {
    "hour": dict(n=3, beads=26, d=10.0, amp=19.0, r0=18, tips=(104, 96, 88), cycles=0.95, rate=800, curl=8),
    "minute": dict(n=3, beads=34, d=7.0, amp=13.0, r0=18, tips=(160, 150, 140), cycles=1.15, rate=1000, curl=10),
    "second": dict(n=2, beads=26, d=3.0, amp=4.5, r0=16, tips=(180, 170), cycles=1.9, rate=1620, curl=6),
}


class Worm:
    def __init__(self, hand, j):
        h = HANDS[hand]
        rng = np.random.default_rng(100 * len(hand) + j)
        self.hand, self.j = hand, j
        self.N = h["beads"]
        self.r0, self.r1 = h["r0"], h["tips"][j]
        L = self.r1 - self.r0
        self.k = TWO_PI * h["cycles"] / L
        self.k2 = 2.3 * self.k
        self.phi = TWO_PI * j / h["n"] + rng.random() * 0.4
        self.phi2, self.phi3, self.phi4, self.phi5 = rng.random(4) * TWO_PI
        self.w1 = w(h["rate"] + 6 * j)            # braid re-plaits once per 10 min per step
        self.w2 = w(int(h["rate"] * 0.46) + 3 * j)
        self.w3 = w(170 + 23 * j)                  # amplitude breathing
        self.w4 = w(260 + 37 * j)                  # tail curl
        self.w5 = w(90 + 17 * j)                   # creep in and out
        self.kp = TWO_PI * 2.6 / L                 # peristalsis
        self.wp = w(1800 + 60 * j)
        self.amp = h["amp"] * (0.85 + 0.3 * rng.random())
        self.curl = h["curl"]
        self.d = h["d"] * (0.9 + 0.2 * rng.random())
        self.jolt = JOLT[hand]

    def s(self, i):
        return i / (self.N - 1)

    def radius(self, i):
        return self.r0 + self.s(i) * (self.r1 - self.r0)

    def diameter(self, i):
        s = self.s(i)
        # thin where it leaves the hub, fullest a third of the way out,
        # tapering to a blunt tip
        return self.d * (0.38 + 0.62 * math.sin(math.pi * (0.06 + 0.88 * s)) ** 0.8)

    def env(self, i):
        s = self.s(i)
        return min(1.0, s / 0.25) ** 0.8 * (1 - 0.3 * s)

    def curlw(self, i):
        return min(1.0, max(0.0, (self.s(i) - 0.72) / 0.28)) ** 2

    def main_phase(self, i):
        return f"({f(self.k * self.radius(i) + self.phi)} + {f(self.w1)} * {T})"

    def lat_expr(self, i):
        r = self.radius(i)
        a = self.amp * self.env(i)
        e = (f"{f(a)} * {self.jolt} * (sin{self.main_phase(i)} + 0.28 * sin({f(self.k2 * r + self.phi2)} - {f(self.w2)} * {T}))"
             f" * (1 + 0.3 * sin({f(self.phi3)} + {f(self.w3)} * {T}))")
        cw = self.curlw(i)
        if cw > 0:
            e += f" + {f(self.curl * cw)} * sin({f(self.phi4)} + {f(self.w4)} * {T})"
        return e

    def rad_expr(self, i):
        """Offset toward the hub (positive = inward)."""
        r = self.radius(i)
        peri = 1.7 * min(1.0, self.s(i) / 0.2)
        e = (f"{f(peri)} * sin({f(self.kp * r)} - {f(self.wp)} * {T})"
             f" + 5 * sin({f(self.phi5)} + {f(self.w5)} * {T})")
        cw = self.curlw(i)
        if cw > 0:
            e += f" + {f(0.6 * self.curl * cw)} * (1 + cos({f(self.phi4)} + {f(self.w4)} * {T}))"
        return e

    def depth_expr(self, i):
        return f"cos{self.main_phase(i)}"

    def slope_expr(self, i):
        """d(lat)/dr from the main wave, for pointing the head."""
        a = self.amp * self.env(i) * self.k
        return f"{f(a)} * {self.jolt} * cos{self.main_phase(i)}"

    # static pose at T = 0 for ambient
    def static_point(self, i):
        r = self.radius(i)
        lat = self.amp * self.env(i) * (math.sin(self.k * r + self.phi) + 0.28 * math.sin(self.k2 * r + self.phi2)) \
            * (1 + 0.3 * math.sin(self.phi3)) + self.curl * self.curlw(i) * math.sin(self.phi4)
        return C + lat, C - r


def el(parent, tag, **attrs):
    e = ET.SubElement(parent, tag)
    for k, v in attrs.items():
        e.set(k.rstrip("_"), v if isinstance(v, str) else f(v))
    return e


def transform(parent, target, value):
    el(parent, "Transform", target=target, value=value)


def box(x, y, w_, h):
    """The XSD wants integer x/y/width/height on Groups and Parts."""
    return dict(x=str(round(x)), y=str(round(y)), width=str(max(1, round(w_))), height=str(max(1, round(h))))


def group(parent, name, x=0, y=0, w_=SIZE, h=SIZE, **attrs):
    return el(parent, "Group", name=name, **box(x, y, w_, h), **attrs)


PAL = None  # palette being emitted; every image resource is per palette


def image(parent, resource, x, y, w_, h, **attrs):
    p = el(parent, "PartImage", **box(x, y, w_, h), **attrs)
    el(p, "Image", resource=f"{resource}_{PAL}")
    return p


def sprite(parent, name, resource, x, y, w_, h, x_expr=None, y_expr=None, alpha_expr=None):
    """A moving image. Transforms live on a wrapping Group, never on the
    PartImage: Group transforms are proven on the watch, and wff-web ignores
    PartImage transforms entirely."""
    g = group(parent, name, x, y, w_, h)
    if x_expr:
        transform(g, "x", x_expr)
    if y_expr:
        transform(g, "y", y_expr)
    if alpha_expr:
        transform(g, "alpha", alpha_expr)
    image(g, resource, 0, 0, w_, h)
    return g


def ambient(parent, alpha):
    el(parent, "Variant", mode="AMBIENT", target="alpha", value=str(alpha))


# ---- worms --------------------------------------------------------------------
def bead_layer(parent, worm, resource, front):
    """Back copies use the deep sprite and are simply switched on and off;
    front copies cross-fade over it as the segment rises in the braid."""
    for i in range(worm.N):
        # drawn larger than the body's nominal width: the sprite's soft
        # shoulder is transparent, and neighbours must overlap to read as one tube
        d = 2 * round(worm.diameter(i) * 1.4 / 2)
        x0, y0 = worm.static_point(i)
        c = worm.depth_expr(i)
        if front:
            alpha = f"255 * clamp(({c} + 0.1) * 2.2, 0, 1)"
        else:
            alpha = f"255 * clamp((0.3 - {c}) * 8, 0, 1)"
        sprite(parent, f"{worm.hand}{worm.j}{'f' if front else 'b'}{i}", resource, x0 - d / 2, y0 - d / 2, d, d,
               f"{f(C - d / 2)} + {worm.lat_expr(i)}",
               f"{f(C - worm.radius(i) - d / 2)} + {worm.rad_expr(i)}", alpha)


def halo_layer(parent, worm, resource, every=3, scale=3.4, strength=120):
    for i in range(2, worm.N, every):
        d = 2 * round(worm.diameter(i) * scale / 2)
        x0, y0 = worm.static_point(i)
        sprite(parent, f"{worm.hand}{worm.j}h{i}", resource, x0 - d / 2, y0 - d / 2, d, d,
               f"{f(C - d / 2)} + {worm.lat_expr(i)}",
               f"{f(C - worm.radius(i) - d / 2)} + {worm.rad_expr(i)}",
               f"{strength} * (0.45 + 0.55 * (0.5 + 0.5 * {worm.depth_expr(i)}))")


def thread(parent, worm, color_dark, color_lit):
    """Second-hand worms are thin filaments: chained round-capped lines,
    a dark sheath under a bright core."""
    draw = el(parent, "PartDraw", x=0, y=0, width=SIZE, height=SIZE)
    pts = [(f"{f(C)} + {worm.lat_expr(i)}", f"{f(C - worm.radius(i))} + {worm.rad_expr(i)}") for i in range(worm.N)]
    stat = [worm.static_point(i) for i in range(worm.N)]
    for color, base, k in ((color_dark, 2.8, 1.0), (color_lit, 1.1, 1.0)):
        for i in range(worm.N - 1):
            s = worm.s(i)
            th = base * (0.55 + 0.45 * math.sin(math.pi * (0.1 + 0.8 * s)))
            line = el(draw, "Line", startX=stat[i][0], startY=stat[i][1], endX=stat[i + 1][0], endY=stat[i + 1][1])
            transform(line, "startX", pts[i][0])
            transform(line, "startY", pts[i][1])
            transform(line, "endX", pts[i + 1][0])
            transform(line, "endY", pts[i + 1][1])
            el(line, "Stroke", color=color, thickness=th, cap="ROUND")


def ambient_filaments(parent, hand, color, width):
    """Static, expression-free outline of the worms for ambient."""
    draw = el(parent, "PartDraw", x=0, y=0, width=SIZE, height=SIZE)
    for j in range(HANDS[hand]["n"]):
        worm = Worm(hand, j)
        pts = [worm.static_point(i) for i in range(worm.N)]
        for i in range(worm.N - 1):
            line = el(draw, "Line", startX=pts[i][0], startY=pts[i][1], endX=pts[i + 1][0], endY=pts[i + 1][1])
            el(line, "Stroke", color=color, thickness=width, cap="ROUND")


# ---- voids ----------------------------------------------------------------------
def void(parent, name, cx, cy, horizon, spin, swirl=True):
    """A void sprite with its accretion swirl spinning around it."""
    s = 2 * round(horizon * VOID_EXTENT)
    if swirl:
        ss = 2 * round(s * 0.6)
        sg = group(parent, f"{name}Swirl", cx - ss / 2, cy - ss / 2, ss, ss, pivotX="0.5", pivotY="0.5")
        ambient(sg, 0)
        transform(sg, "angle", f"{f(spin)} * {T}")
        image(sg, "wormhole_swirl", 0, 0, ss, ss)
    image(parent, "wormhole_void", cx - s / 2, cy - s / 2, s, s)


def popping_void(parent, name, radius, horizon, spin, u):
    """Tip void that blooms into its new tick position (scale 0.3 -> 1 with overshoot)."""
    s = 2 * round(horizon * VOID_EXTENT * 1.6)
    # ambient renders at second 0, mid-pop, so it gets its own still copy
    still = group(parent, f"{name}Still", C - s / 2, C - radius - s / 2, s, s, alpha="0")
    ambient(still, 255)
    void(still, f"{name}StillVoid", s / 2, s / 2, horizon, 0, swirl=False)
    g = group(parent, f"{name}Pop", C - s / 2, C - radius - s / 2, s, s, pivotX="0.5", pivotY="0.5")
    ambient(g, 0)
    pop = f"(0.3 + 0.7 * {ease(u)})"
    transform(g, "scaleX", pop)
    transform(g, "scaleY", pop)
    void(g, name, s / 2, s / 2, horizon, spin)


def jump_effects(parent, hand, radius, horizon, step, u_expr, u_scale):
    """What a jump leaves behind: the old void collapsing into a scar, a
    spray of motes along the arc it crossed, and a shockwave where it lands."""
    fx = group(parent, f"{hand}JumpFx")
    ambient(fx, 0)
    # scar at the previous position, in a frame turned back one step
    prev = group(fx, f"{hand}Scar", pivotX="0.5", pivotY="0.5", angle=-step)
    s = 2 * round(horizon * VOID_EXTENT * 1.1)
    sprite(prev, f"{hand}ScarMark", "wormhole_scar", C - s / 2, C - radius - s / 2, s, s,
           alpha_expr=f"200 * pow(1 - clamp({u_expr} / {u_scale * 1.3}, 0, 1), 2)")
    # the old void itself implodes
    cs = 2 * round(horizon * VOID_EXTENT)
    cg = group(prev, f"{hand}Collapse", C - cs / 2, C - radius - cs / 2, cs, cs, pivotX="0.5", pivotY="0.5")
    # never scale to exactly 0: wff-web (and possibly the watch) treats it as unset
    left = f"(1 - clamp({u_expr} / {u_scale * 0.5}, 0, 1))"
    transform(cg, "scaleX", f"0.02 + 0.98 * {left} * {left}")
    transform(cg, "scaleY", f"0.02 + 0.98 * {left} * {left}")
    transform(cg, "alpha", f"255 * {left}")
    image(cg, "wormhole_void", 0, 0, cs, cs)
    # tether of motes along the arc
    x0, y0, tw, th = tether_box(radius, step)
    sprite(fx, f"{hand}Tether", f"wormhole_tether_{hand}", x0, y0, tw, th,
           alpha_expr=f"255 * pow(1 - clamp({u_expr} / {u_scale}, 0, 1), 1.4)")
    # shockwave
    ss = 2 * round(horizon * 3.5)
    sg = group(fx, f"{hand}Shock", C - ss / 2, C - radius - ss / 2, ss, ss, pivotX="0.5", pivotY="0.5")
    grow = f"(0.35 + 1.1 * (1 - pow(1 - clamp({u_expr} / {u_scale * 1.4}, 0, 1), 3)))"
    transform(sg, "scaleX", grow)
    transform(sg, "scaleY", grow)
    transform(sg, "alpha", f"255 * pow(1 - clamp({u_expr} / {u_scale * 1.4}, 0, 1), 1.5)")
    image(sg, "wormhole_shock", 0, 0, ss, ss)


# ---- scene ----------------------------------------------------------------------
def motes(parent, count=10):
    g = group(parent, "motes")
    rng = np.random.default_rng(5)
    period = 72                                    # seconds per fall; 50 falls an hour
    for m in range(count):
        ph = rng.random()
        th0 = rng.random() * 360
        spinr = rng.choice([-1, 1]) * (2 + 4 * rng.random())
        frac = f"(({T} / {period} + {f(ph)}) - floor({T} / {period} + {f(ph)}))"
        mg = group(g, f"mote{m}", pivotX="0.5", pivotY="0.5", angle=th0)
        transform(mg, "angle", f"{f(th0)} + {f(spinr)} * {T} / 60 + 160 * {frac}")
        sz = int(4 + 5 * rng.random())
        sprite(mg, f"mote{m}Dot", "wormhole_mote", C - sz / 2, 30, sz, sz,
               y_expr=f"{f(C - sz / 2)} - (28 + 175 * (1 - {frac}))",
               alpha_expr=f"150 * sin(3.14159 * {frac})")


def scene_content(parent, pal):
    """Everything on the dial, painted with one palette's sprites."""
    global PAL
    PAL = pal
    p = PALETTES[pal]

    abyss = group(parent, "abyss")
    ambient(abyss, 0)
    image(abyss, "wormhole_abyss", 0, 0, SIZE, SIZE)
    vg = group(abyss, "veins", pivotX="0.5", pivotY="0.5")
    transform(vg, "angle", f"0.1 * {T}")
    sprite(vg, "veinsBreath", "wormhole_veins", 0, 0, SIZE, SIZE,
           alpha_expr=f"185 + 70 * sin({f(w(30))} * {T})")
    motes(abyss)

    mk = group(parent, "markers")
    ambient(mk, 130)
    image(mk, "wormhole_markers", 0, 0, SIZE, SIZE)

    # ambient filaments (hidden while interactive)
    amb = group(parent, "ambientWorms", alpha="0")
    ambient(amb, 255)
    for hand, color, width in (("hour", p["sleep"][0], 1.8), ("minute", p["sleep"][1], 1.2)):
        hg = group(amb, f"{hand}Sleep", pivotX="0.5", pivotY="0.5")
        transform(hg, "angle", ANGLES[hand][0])
        ambient_filaments(hg, hand, color, width)

    # live worms
    live = group(parent, "worms")
    ambient(live, 0)
    for hand in ("hour", "minute", "second"):
        hg = group(live, f"{hand}Worms", pivotX="0.5", pivotY="0.5")
        transform(hg, "angle", ANGLES[hand][1])
        worms = [Worm(hand, j) for j in range(HANDS[hand]["n"])]
        halos = group(hg, f"{hand}Halos")
        if hand == "second":
            for wm in worms:
                halo_layer(halos, wm, "wormhole_halo_second", every=3, scale=6, strength=90)
            for wm in worms:
                thread(hg, wm, p["second_dark"], p["second_lit"][wm.j])
            continue
        for wm in worms:
            halo_layer(halos, wm, f"wormhole_halo_{hand}")
        back = group(hg, f"{hand}Back")
        for wm in worms:
            bead_layer(back, wm, f"wormhole_bead_{hand}{wm.j}_deep", front=False)
        front = group(hg, f"{hand}Front")
        for wm in worms:
            bead_layer(front, wm, f"wormhole_bead_{hand}{wm.j}", front=True)

    # voids, above every worm
    voids = group(parent, "voids")
    ambient(voids, 190)
    hv = group(voids, "hourVoids", pivotX="0.5", pivotY="0.5")
    transform(hv, "angle", ANGLES["hour"][0])
    void(hv, "hourMid", C, C - 58, 5.5, -12)
    popping_void(hv, "hourTip", HOUR_TIP, 13, 8, U_MIN)
    mv = group(voids, "minuteVoids", pivotX="0.5", pivotY="0.5")
    transform(mv, "angle", ANGLES["minute"][0])
    jump_effects(mv, "minute", MINUTE_TIP, 10, 6, MS_MIN, 700)
    void(mv, "minuteMidA", C, C - 104, 4, 14)
    popping_void(mv, "minuteTip", MINUTE_TIP, 10, -10, U_MIN)
    sv = group(voids, "secondVoids", pivotX="0.5", pivotY="0.5")
    ambient(sv, 0)
    transform(sv, "angle", ANGLES["second"][0])
    jump_effects(sv, "second", SECOND_TIP, 6, 6, "[MILLISECOND]", 420)
    popping_void(sv, "secondTip", SECOND_TIP, 6, 18, U_SEC)
    void(voids, "hub", C, C, HUB_R, -6)


def build():
    root = ET.Element("WatchFace", width="450", height="450", clipShape="CIRCLE")
    el(root, "Metadata", key="CLOCK_TYPE", value="ANALOG")
    el(root, "Metadata", key="PREVIEW_TIME", value="10:09:32")
    pals = list(PALETTES)
    uc = el(root, "UserConfigurations")
    lc = el(uc, "ListConfiguration", id="wormhole_palette", displayName="wormhole_palette", defaultValue="0")
    for i, pal in enumerate(pals):
        el(lc, "ListOption", id=str(i), displayName=f"palette_{pal}")
    flavors = el(uc, "Flavors", defaultValue="0")
    for i, pal in enumerate(pals):
        fl = el(flavors, "Flavor", id=str(i), displayName=PALETTES[pal]["label"])
        el(fl, "Configuration", id="wormhole_palette", optionId=str(i))
    scene = el(root, "Scene", backgroundColor="#000000")
    sc = el(scene, "ListConfiguration", id="wormhole_palette")
    for i, pal in enumerate(pals):
        scene_content(group(el(sc, "ListOption", id=str(i)), pal), pal)

    ET.indent(root, "  ")
    xml = '<?xml version="1.0" encoding="utf-8"?>\n' + ET.tostring(root, encoding="unicode") + "\n"
    (HERE / "watchface.xml").write_text(xml)
    strings = ['<resources>', '  <string name="watch_face_name">Wormhole</string>',
               '  <string name="wormhole_palette">Palette</string>']
    strings += [f'  <string name="palette_{pal}">{PALETTES[pal]["label"]}</string>' for pal in pals]
    (HERE / "strings.xml").write_text("\n".join(strings + ["</resources>", ""]))
    print(f"watchface.xml: {len(xml) / 1024:.0f} KB, {xml.count('<Transform')} transforms, "
          f"{xml.count('<PartImage')} images, {xml.count('<Line')} lines")


if __name__ == "__main__":
    build()
