#!/usr/bin/env python3
"""Authoring helper for faces/heartwood/watchface.xml.

Heartwood is a tree-trunk cross-section that tells time with its own
anatomy. There are no hands and no numerals:

- The HOUR is a large wood knot riding an inner track (radius 94),
  gliding continuously. The MINUTE is a smaller knot riding an outer
  track (radius 150). Both knots are built the way the concept images
  (Patrick's pick: the knot design from the "ants" preview) draw them:
  a rough, dark burl core wrapped in tight eccentric swirl rings, with
  a wide, flat, faint halo of "bent grain" around each so the knot
  reads as grown into the trunk, not pasted on. The halo's long axis
  stays tangent to the knot's track as it travels.
- The SECONDS are a small amber beetle crawling the inner edge of the
  bark rim (radius 196), trailing a short dotted path behind it. It
  glides continuously, driven by the fractional part of MINUTE_SECOND.
- AMBIENT is night in the wood: the trunk dims, the beetle hides, and
  a glowworm takes over the seconds -- a soft green glow at the rim
  on the same track, the knots still faintly readable.

The trunk itself is ~49 growth-ring discs drawn largest-first around
an off-centre pith, so each visible band is one ring; tones run from
dark walnut sapwood outside to warm honey heartwood inside, with a
darker latewood band every few rings, three jagged cracks, and a bark
rim built from ~120 short radial strokes.

WFF v4 has no gradient fill and the renderer does not evaluate
expressions in x/y attributes, so all static geometry is baked here;
only angle and alpha transforms carry expressions (the Perihelion /
Arachne construction). The face is asset-free; this XML is all of it.

    python3 faces/heartwood/generate_xml.py
"""
from __future__ import annotations

import math
import random
from pathlib import Path

OUT = Path(__file__).with_name("watchface.xml")

CENTRE = 225
PITH = (233, 216)            # growth-ring centre, deliberately off-centre
RIM = 206                    # wood face radius (bark lives outside this)

HOUR_TRACK = 94
MIN_TRACK = 150
BEETLE_TRACK = 196

BG = "#1D1108"

HOUR_ANGLE = "(([HOUR_0_23] % 12) * 30 + [MINUTE_SECOND] * 0.5)"
MIN_ANGLE = "([MINUTE_SECOND] * 6)"
SEC_ANGLE = "(([MINUTE_SECOND] - [MINUTE]) * 360)"

rng = random.Random(20261201)


def f(v: float) -> str:
    return f"{v:.2f}".rstrip("0").rstrip(".")


def argb(alpha: int, rgb) -> str:
    return f"#{alpha:02X}{rgb[0]:02X}{rgb[1]:02X}{rgb[2]:02X}"


def lerp3(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def ellipse(cx, cy, rx, ry, color):
    return (f'          <Ellipse x="{f(cx - rx)}" y="{f(cy - ry)}" '
            f'width="{f(2 * rx)}" height="{f(2 * ry)}">'
            f'<Fill color="{color}" /></Ellipse>')


def line(x1, y1, x2, y2, color, thickness):
    return (f'          <Line startX="{f(x1)}" startY="{f(y1)}" '
            f'endX="{f(x2)}" endY="{f(y2)}">'
            f'<Stroke color="{color}" thickness="{f(thickness)}" /></Line>')


# ---------------------------------------------------------------- trunk

def wood_tone(r: float):
    """Colour of the growth ring whose outer edge is at radius r."""
    t = r / 216.0                       # 1 = rim, 0 = pith
    if t > 0.68:                        # outer: dark walnut sapwood
        base = lerp3((122, 84, 46), (96, 62, 34), (t - 0.68) / 0.32)
    elif t > 0.32:                      # middle: honey
        base = lerp3((172, 124, 66), (140, 98, 52), (t - 0.32) / 0.36)
    else:                               # heart: warm tan
        base = lerp3((190, 148, 90), (174, 128, 72), t / 0.32)
    j = rng.uniform(-0.09, 0.09)
    return tuple(max(0, min(255, round(c * (1 + j)))) for c in base)


def trunk():
    parts = [
        '    <Group x="0" y="0" width="450" height="450" name="trunk">',
        '      <Variant mode="AMBIENT" target="alpha" value="85" />',
        '      <PartDraw x="0" y="0" width="450" height="450">',
        # bark base: full-dial disc under everything
        ellipse(CENTRE, CENTRE, 225, 225, argb(255, (30, 18, 9))),
    ]
    # growth rings, largest first; the band left visible is the ring.
    # Each ring's centre random-walks a few px off the last, so the set
    # never reads as a perfect target.
    radii = []
    r = 205.0
    while r > 7:
        radii.append(r)
        r -= rng.uniform(2.8, 6.0)
    cx, cy = PITH
    for i, r in enumerate(radii):
        tone = wood_tone(r)
        if i % 6 == 5:                  # latewood: a darker, harder band
            tone = tuple(round(c * 0.72) for c in tone)
        elif i % 11 == 7:               # an occasional pale ring
            tone = tuple(min(255, round(c * 1.07)) for c in tone)
        parts.append(ellipse(cx, cy, r, r, argb(255, tone)))
        cx += rng.uniform(-1.6, 1.6)
        cy += rng.uniform(-1.6, 1.6)
        cx = PITH[0] + max(-6, min(6, cx - PITH[0]))
        cy = PITH[1] + max(-6, min(6, cy - PITH[1]))
    # pith
    parts.append(ellipse(PITH[0], PITH[1], 4.5, 4.5, argb(255, (52, 32, 15))))
    parts.append(ellipse(PITH[0], PITH[1], 2.0, 2.0, argb(255, (30, 18, 8))))
    # broad warm washes over the rings, to break the flat banding
    for wx, wy, wr, tone, peak in [(170, 150, 150, (214, 164, 96), 26),
                                   (300, 320, 170, (120, 74, 34), 22),
                                   (320, 130, 120, (226, 182, 110), 16)]:
        for k in range(6):
            frac = 1 - k / 6
            parts.append(ellipse(wx, wy, wr * frac, wr * frac,
                                 argb(round(peak * (1 - frac)), tone)))
    # medullary rays: faint radial lines running pith-to-bark, the
    # feature that makes a real cut log stop reading as a target
    for i in range(46):
        a = rng.uniform(0, 2 * math.pi)
        r0 = rng.uniform(15, 130)
        r1 = r0 + rng.uniform(35, 95)
        tone = rng.choice([(226, 192, 128), (150, 106, 58), (104, 68, 34)])
        parts.append(line(PITH[0] + r0 * math.cos(a), PITH[1] + r0 * math.sin(a),
                          PITH[0] + r1 * math.cos(a), PITH[1] + r1 * math.sin(a),
                          argb(rng.randint(13, 28), tone), rng.uniform(0.8, 1.2)))
    # faint grain streaks: short segments roughly tangent to the rings
    for i in range(42):
        a = rng.uniform(0, 2 * math.pi)
        rr = rng.uniform(30, 195)
        gx, gy = PITH[0] + rr * math.cos(a), PITH[1] + rr * math.sin(a)
        ta = a + math.pi / 2 + rng.uniform(-0.2, 0.2)
        ln = rng.uniform(9, 26)
        tone = rng.choice([(226, 186, 118), (96, 60, 30)])
        parts.append(line(gx, gy, gx + ln * math.cos(ta), gy + ln * math.sin(ta),
                          argb(rng.randint(30, 64), tone), rng.uniform(1.0, 1.8)))
    parts.append('      </PartDraw>')
    parts.append('    </Group>')

    # cracks: short, wandering, and never from the exact centre, so
    # they cannot be mistaken for hands. Two start a little way out
    # from the pith; one is a rim check running inward.
    crack = [
        '    <Group x="0" y="0" width="450" height="450" name="cracks">',
        '      <Variant mode="AMBIENT" target="alpha" value="85" />',
        '      <PartDraw x="0" y="0" width="450" height="450">']
    starts = []
    for ang_deg, off, length, width in [(128, 17, 74, 2.3), (262, 21, 58, 1.8)]:
        a0 = math.radians(ang_deg)
        starts.append((PITH[0] + off * math.cos(a0), PITH[1] + off * math.sin(a0),
                       ang_deg, length, width))
    a0 = math.radians(203)
    starts.append((CENTRE + 200 * math.cos(a0), CENTRE + 200 * math.sin(a0),
                   203 - 180, 46, 1.9))
    for sx, sy, ang_deg, length, width in starts:
        x, y = sx, sy
        ang = math.radians(ang_deg)
        steps = 8
        for s in range(steps):
            seg = length / steps
            ang += rng.uniform(-0.34, 0.34)
            nx = x + seg * math.cos(ang)
            ny = y + seg * math.sin(ang)
            crack.append(line(x, y, nx, ny, argb(140, (22, 12, 5)),
                              width * (1 - s / (steps + 1))))
            x, y = nx, ny
    crack.append('      </PartDraw>')
    crack.append('    </Group>')

    # bark rim: a dense mass of strokes in the band outside the wood
    bark = [
        '    <Group x="0" y="0" width="450" height="450" name="bark">',
        '      <Variant mode="AMBIENT" target="alpha" value="120" />',
        '      <PartDraw x="0" y="0" width="450" height="450">']
    for i in range(170):
        a = rng.uniform(0, 2 * math.pi)
        r0 = rng.uniform(199, 209)
        r1 = r0 + rng.uniform(11, 25)
        tone = rng.choice([(24, 13, 6), (40, 24, 12), (54, 34, 17), (18, 10, 4),
                           (72, 48, 24)])
        bark.append(line(CENTRE + r0 * math.cos(a), CENTRE + r0 * math.sin(a),
                         CENTRE + r1 * math.cos(a), CENTRE + r1 * math.sin(a),
                         argb(rng.randint(170, 255), tone), rng.uniform(2.5, 5.0)))
    bark.append('      </PartDraw>')
    bark.append('    </Group>')
    return parts + crack + bark


# ---------------------------------------------------------------- knots

def knot(name: str, track: float, size: float, angle_expr: str):
    """One knot hand, parked at the top of its track inside a rotating
    full-dial group. `size` is the swirl radius."""
    cx, cy = CENTRE, CENTRE - track
    parts = [
        f'    <Group x="0" y="0" width="450" height="450" name="{name}">',
        '      <Variant mode="AMBIENT" target="alpha" value="165" />',
        f'      <Transform target="angle" value="{angle_expr}" />',
        '      <PartDraw x="0" y="0" width="450" height="450">']
    # bent-grain halo: wide flat faint ellipses, long axis tangent
    for frac, alpha in [(2.1, 60), (1.7, 80), (1.35, 100)]:
        parts.append(ellipse(cx, cy, size * frac, size * frac * 0.58,
                             argb(alpha, (146, 102, 54))))
    # feather rings: the swirl melts into the trunk's own rings
    for frac, alpha in [(1.28, 52), (1.14, 88)]:
        parts.append(ellipse(cx, cy, size * frac, size * frac * 0.94,
                             argb(alpha, (88, 56, 28))))
    # swirl: eccentric rings closing on the core; the centre drifts in
    # a slow spiral so the rings read as a swirl, not a target
    layers = 9
    for i in range(layers):
        frac = 1 - i / layers
        rr = size * (0.35 + 0.65 * frac)
        drift = size * 0.30 * frac
        da = i * 2.35
        tone = (66, 40, 20) if i % 2 == 0 else (44, 25, 12)
        parts.append(ellipse(cx + drift * math.cos(da), cy + drift * math.sin(da),
                             rr, rr * rng.uniform(0.76, 1.0), argb(242, tone)))
    # burl core: overlapping dark blobs, rough and off-centre
    for dx, dy, rr, tone in [(-0.10, -0.05, 0.32, (34, 19, 9)),
                             (0.13, 0.09, 0.27, (24, 13, 6)),
                             (0.02, -0.15, 0.23, (42, 25, 12)),
                             (-0.06, 0.11, 0.19, (18, 10, 4)),
                             (0.16, -0.08, 0.15, (28, 16, 7)),
                             (-0.17, 0.03, 0.13, (38, 22, 10))]:
        parts.append(ellipse(cx + dx * size, cy + dy * size,
                             rr * size, rr * size * 0.9, argb(255, tone)))
    parts.append('      </PartDraw>')
    parts.append('    </Group>')
    return parts


# ---------------------------------------------------------------- beetle

def beetle():
    cx, cy = CENTRE, CENTRE - BEETLE_TRACK   # parked at top, faces +x
    parts = [
        '    <Group x="0" y="0" width="450" height="450" name="beetle">',
        '      <Variant mode="AMBIENT" target="alpha" value="0" />',
        f'      <Transform target="angle" value="{SEC_ANGLE}" />',
        '      <PartDraw x="0" y="0" width="450" height="450">']
    # dotted trail behind (counter-clockwise of) the beetle
    for k in range(1, 12):
        a = math.radians(-k * 6.5)
        tx = CENTRE + BEETLE_TRACK * math.sin(a)
        ty = CENTRE - BEETLE_TRACK * math.cos(a)
        fade = 1 - k / 12
        parts.append(ellipse(tx, ty, 1.1 + 1.6 * fade, 1.1 + 1.6 * fade,
                             argb(round(40 + 120 * fade), (222, 172, 84))))
    # legs, three a side, swept back
    for sx in (-8, 0, 8):
        for sy in (-1, 1):
            parts.append(line(cx + sx, cy + sy * 7,
                              cx + sx - 4, cy + sy * 13,
                              argb(255, (38, 20, 6)), 1.7))
    # body: layered shell, long axis tangential
    parts.append(ellipse(cx, cy, 15.5, 9, argb(255, (110, 58, 14))))
    parts.append(ellipse(cx - 1, cy - 1, 12.5, 7, argb(255, (146, 82, 22))))
    parts.append(ellipse(cx - 2, cy - 2, 8.5, 4.6, argb(255, (178, 112, 34))))
    parts.append(ellipse(cx - 4, cy - 3, 4.2, 2.2, argb(210, (238, 186, 92))))
    # shell split
    parts.append(line(cx - 13, cy, cx + 9, cy, argb(200, (58, 30, 6)), 1.4))
    # head + antennae
    parts.append(ellipse(cx + 15, cy, 5.6, 5, argb(255, (46, 24, 8))))
    parts.append(line(cx + 19, cy - 3, cx + 26, cy - 8, argb(255, (38, 20, 6)), 1.3))
    parts.append(line(cx + 19, cy + 3, cx + 26, cy + 8, argb(255, (38, 20, 6)), 1.3))
    parts.append('      </PartDraw>')
    parts.append('    </Group>')
    return parts


# ---------------------------------------------------------------- glowworm

def layered_glow(cx, cy, radius, layers, peak, rgb):
    out = []
    transparency = 1.0
    for i in range(layers):
        frac = 1 - i / layers
        target = peak * (1 - frac) ** 1.7
        a = 1 - (1 - target) / transparency if transparency > 0 else 1.0
        a = min(max(a, 0.004), 1.0)
        transparency *= (1 - a)
        r = radius * frac
        out.append(ellipse(cx, cy, r, r, argb(round(a * 255), rgb)))
    return out


def glowworm():
    cx, cy = CENTRE, CENTRE - BEETLE_TRACK
    parts = [
        '    <Group x="0" y="0" width="450" height="450" name="glowworm" alpha="0">',
        '      <Variant mode="AMBIENT" target="alpha" value="255" />',
        f'      <Transform target="angle" value="{SEC_ANGLE}" />',
        '      <PartDraw x="0" y="0" width="450" height="450">']
    parts += layered_glow(cx, cy, 21, 9, 0.7, (110, 240, 140))
    # the worm itself: a small dark olive grub under its own light
    parts.append(ellipse(cx, cy, 6.5, 3.6, argb(255, (52, 62, 26))))
    parts.append(ellipse(cx + 2.5, cy, 3.2, 2.6, argb(255, (216, 255, 190))))
    parts.append('      </PartDraw>')
    parts.append('    </Group>')
    return parts


# ---------------------------------------------------------------- document

def build():
    parts = [
        '<?xml version="1.0" encoding="utf-8"?>',
        '<!-- Generated by faces/heartwood/generate_xml.py. Edit the generator, then regenerate. -->',
        '<WatchFace width="450" height="450" clipShape="CIRCLE">',
        '  <Metadata key="CLOCK_TYPE" value="ANALOG" />',
        '  <Metadata key="PREVIEW_TIME" value="10:09:00" />',
        f'  <Scene backgroundColor="{BG}">',
    ]
    parts += trunk()
    parts += knot("knot-hour", HOUR_TRACK, 30, HOUR_ANGLE)
    parts += knot("knot-minute", MIN_TRACK, 19, MIN_ANGLE)
    parts += beetle()
    parts += glowworm()
    parts += ['  </Scene>', '</WatchFace>', '']
    OUT.write_text("\n".join(parts), encoding="utf-8")
    print(f"wrote {OUT} ({OUT.stat().st_size} bytes)")


if __name__ == "__main__":
    build()
