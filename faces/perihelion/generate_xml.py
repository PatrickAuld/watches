#!/usr/bin/env python3
"""Authoring helper for faces/perihelion/watchface.xml.

Perihelion is a single comet on a night-sky dial. The comet rides a
circular orbit once per twelve hours: its bright head sits on the orbit
at the hour position, exactly where an hour hand's tip would be, and
its tail trails behind it along the orbit. The tail's arc length is
the minutes: at :00 there is no tail at all, just the head; the tail
grows six degrees per minute behind the head, so by :59 it wraps
almost the whole dial and its violet tip nearly touches the head from
behind. One body carries both readings.

WFF v4 has no gradient fill, so every soft thing here is nested
ellipses whose per-layer alphas are solved to hit a target composite
profile (the Syzygy construction). The tail is 118 dust particles, one
every three degrees of trail behind the head. The tail rotates with the
head, while each particle has a fixed angular offset. Its visibility is an
alpha transform on the minutes: clamp((minutes*6 - offset) / 8) --
particles further back than the current minute count are simply not
there yet, and the last eight degrees feather in. Particle size,
brightness and colour decay along the tail (cyan-white at the head,
teal in the middle, violet dust at the tip), with a deterministic
radial/tangential jitter and a hard white speck in the nearer
particles for the concept image's glitter.

The dial furniture is a starfield (deterministic pseudo-random stars,
a dozen with sparkle crosses), three faint nebula washes, and the
orbit frame: a hairline ring on the comet's path with a small star at
each hour, so the head's position reads against it. The face is
asset-free; this XML is all of it.

    python3 faces/perihelion/generate_xml.py
"""
from __future__ import annotations

import math
from pathlib import Path

OUT = Path(__file__).with_name("watchface.xml")

BG = "#050914"
BONE = "#dfe9f5"

CENTRE = 225
ORBIT = 168

# Continuous time: the head glides with the minutes, and the tail
# grows with the seconds inside the minute.
HEAD_ANGLE = "(([HOUR_0_23] % 12) * 30 + [MINUTE_SECOND] * 0.5)"
TAIL_SPAN = "([MINUTE_SECOND] * 6)"

TAIL_STEP = 3                 # degrees between dust particles
TAIL_MAX = 354                # span at :59
FEATHER = 8                   # degrees over which a particle fades in


def f(v: float) -> str:
    return f"{v:.2f}".rstrip("0").rstrip(".")


def argb(alpha: int, rgb: tuple[int, int, int]) -> str:
    return f"#{alpha:02X}{rgb[0]:02X}{rgb[1]:02X}{rgb[2]:02X}"


def lerp3(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def ramp3(stops, t):
    """Three-stop colour ramp: stops = (near, mid, far), t in [0, 1]."""
    if t < 0.5:
        return lerp3(stops[0], stops[1], t * 2)
    return lerp3(stops[1], stops[2], (t - 0.5) * 2)


def layered_disc(cx, cy, radius, layers, profile, deep, bright,
                 color_exp=1.0, jitter=1.1):
    """Nested ellipses, largest first, per-layer alphas solved so the
    composite alpha at each layer's edge matches profile(radius
    fraction). Deterministic jitter melts the steps into grain."""
    out = []
    transparency = 1.0
    for i in range(layers):
        frac = 1 - i / layers
        target = profile(frac)
        a = 1 - (1 - target) / transparency if transparency > 0 else 1.0
        a = min(max(a, 0.004), 1.0)
        transparency *= (1 - a)
        r = radius * frac
        jx = jy = 0.0
        if i > 0:
            r *= 1 + 0.005 * math.sin(i * 78.233)
            jx = jitter * math.sin(i * 12.9898)
            jy = jitter * math.cos(i * 78.233)
        color = argb(round(a * 255), lerp3(deep, bright, (1 - frac) ** color_exp))
        out.append(
            f'          <Ellipse x="{f(cx + jx - r)}" y="{f(cy + jy - r)}" width="{f(2 * r)}" height="{f(2 * r)}">'
            f'<Fill color="{color}" /></Ellipse>')
    return out


def ellipse(cx, cy, r, color):
    return (f'          <Ellipse x="{f(cx - r)}" y="{f(cy - r)}" width="{f(2 * r)}" height="{f(2 * r)}">'
            f'<Fill color="{color}" /></Ellipse>')


# ---------------------------------------------------------------- sky

def nebula():
    """Three huge, barely-there washes so the black has depth."""
    parts = [
        '    <Group x="0" y="0" width="450" height="450" name="nebula">',
        '      <Variant mode="AMBIENT" target="alpha" value="0" />',
        '      <PartDraw x="0" y="0" width="450" height="450">']
    for cx, cy, r, deep, bright, peak in [
            (150, 138, 195, (26, 38, 96), (44, 66, 138), 0.16),
            (318, 306, 215, (16, 62, 84), (30, 96, 116), 0.13),
            (336, 116, 150, (52, 34, 96), (84, 56, 132), 0.11)]:
        parts += layered_disc(cx, cy, r, 12,
                              lambda t, p=peak: p * (1 - t) ** 1.6,
                              deep, bright, jitter=2.0)
    parts += ['      </PartDraw>', '    </Group>']
    return "\n".join(parts)


def starfield():
    """Deterministic stars: a hashed scatter, denser nowhere, a dozen
    bright ones given a four-point sparkle cross."""
    parts = [
        '    <Group x="0" y="0" width="450" height="450" name="starfield">',
        '      <Variant mode="AMBIENT" target="alpha" value="70" />',
        '      <PartDraw x="0" y="0" width="450" height="450">']
    n = 0
    i = 0
    while n < 175:
        i += 1
        hx = math.sin(i * 127.1) * 43758.5453
        hy = math.sin(i * 311.7) * 12543.1234
        fx, fy = hx - math.floor(hx), hy - math.floor(hy)
        x, y = 14 + fx * 422, 14 + fy * 422
        if math.hypot(x - CENTRE, y - CENTRE) > 208:
            continue
        bright_seed = math.sin(i * 74.7) * 9182.33
        b = bright_seed - math.floor(bright_seed)
        r = 0.7 + 1.1 * b
        alpha = round(46 + 150 * b * b)
        tint = (214, 230, 250) if b < 0.75 else (255, 240, 214)
        parts.append(ellipse(x, y, r, argb(alpha, tint)))
        if b > 0.93:
            # sparkle cross on the brightest few
            L = 6.5
            parts.append(
                f'          <Rectangle x="{f(x - L)}" y="{f(y - 0.7)}" width="{f(2 * L)}" height="1.4">'
                f'<Fill color="{argb(round(alpha * 0.8), tint)}" /></Rectangle>')
            parts.append(
                f'          <Rectangle x="{f(x - 0.7)}" y="{f(y - L)}" width="1.4" height="{f(2 * L)}">'
                f'<Fill color="{argb(round(alpha * 0.8), tint)}" /></Rectangle>')
        n += 1
    parts += ['      </PartDraw>', '    </Group>']
    return "\n".join(parts)


def orbit_frame():
    """A hairline ring on the comet's path, with a star at each hour.
    The head rides the ring, so its position reads against the stars."""
    parts = [
        '    <Group x="0" y="0" width="450" height="450" name="orbit-frame">',
        '      <Variant mode="AMBIENT" target="alpha" value="120" />',
        '      <PartDraw x="0" y="0" width="450" height="450">',
        f'        <Ellipse x="{CENTRE - ORBIT}" y="{CENTRE - ORBIT}" width="{2 * ORBIT}" height="{2 * ORBIT}">',
        '          <Stroke color="#2EDFE9F5" thickness="2" />',
        '        </Ellipse>']
    for k in range(12):
        a = math.radians(30 * k)
        cx = CENTRE + ORBIT * math.sin(a)
        cy = CENTRE - ORBIT * math.cos(a)
        cardinal = k % 3 == 0
        r = 3.2 if cardinal else 2.1
        color = "#8FDFE9F5" if cardinal else "#57DFE9F5"
        parts.append(ellipse(cx, cy, r, color))
    parts += ['      </PartDraw>', '    </Group>']
    return "\n".join(parts)


# -------------------------------------------------------------- comet

TAIL_OUTER = ((96, 214, 244), (44, 160, 200), (116, 72, 205))
TAIL_INNER = ((196, 250, 255), (118, 218, 238), (158, 110, 240))


def tail_particle(k: int) -> str:
    """One dust mote at trail offset k*STEP degrees behind the head.
    Parked at the top of its own rotated group, like the Syzygy discs:
    the group's angle carries it around the orbit."""
    delta = k * TAIL_STEP
    t = delta / TAIL_MAX                       # 0 at head -> 1 at tip
    decay = (1 - t)
    r_out = 8.5 + 14.5 * decay ** 0.9
    jr = 5.0 * math.sin(k * 39.7)              # radial scatter
    jt = 5.0 * math.sin(k * 17.3)              # tangential scatter
    px, py = CENTRE + jt, CENTRE - ORBIT - jr
    # Each mote is a small solved-profile glow, not a flat disc: a flat
    # ellipse shows its hard edge and the tail reads as beads. Five
    # layers with a soft profile composite into gas, and the ribbon's
    # brightness comes from the motes accumulating along the orbit.
    peak = 0.42 + 0.22 * decay ** 0.9
    vis = f"(clamp((({TAIL_SPAN}) - {delta}) / {FEATHER}, 0, 1) * 255)"
    parts = [
        f'      <Group x="0" y="0" width="450" height="450" angle="{-delta}" name="tail-{k}">',
        f'        <Transform target="alpha" value="{vis}" />',
        '        <PartDraw x="0" y="0" width="450" height="450">']
    parts += layered_disc(px, py, r_out, 5,
                          lambda tt, p=peak: p * (1 - tt) ** 1.6,
                          ramp3(TAIL_OUTER, t), ramp3(TAIL_INNER, t),
                          color_exp=0.8, jitter=0.4)
    if k <= 70:
        # a hard white speck, offset from the mote's centre: glitter
        sx = px + 7.0 * math.sin(k * 91.7)
        sy = py + 7.0 * math.cos(k * 57.3)
        parts.append(ellipse(sx, sy, 1.3, argb(round(70 + 130 * decay), (235, 250, 255))))
    parts += ['        </PartDraw>', '      </Group>']
    return "\n".join(parts)


def tail():
    parts = [
        '    <Group x="0" y="0" width="450" height="450" name="tail">',
        '      <Variant mode="AMBIENT" target="alpha" value="0" />',
        f'      <Transform target="angle" value="{HEAD_ANGLE}" />']
    parts += [tail_particle(k) for k in range(1, TAIL_MAX // TAIL_STEP + 1)]
    parts += ['    </Group>']
    return "\n".join(parts)


def head():
    """The comet head: cyan halo, bright coma, and a warm white-gold
    heart -- the concept image's nucleus is warm inside the cyan."""
    cy = CENTRE - ORBIT
    parts = [
        '    <Group x="0" y="0" width="450" height="450" name="comet-head">',
        '      <Variant mode="AMBIENT" target="alpha" value="0" />',
        f'      <Transform target="angle" value="{HEAD_ANGLE}" />',
        '      <PartDraw x="0" y="0" width="450" height="450">']
    parts += layered_disc(CENTRE, cy, 56, 14,
                          lambda t: 0.02 + 0.34 * (1 - t) ** 2.0,
                          (70, 180, 225), (165, 242, 255), color_exp=0.8)
    parts += layered_disc(CENTRE, cy, 31, 14,
                          lambda t: 0.22 + 0.74 * (1 - t) ** 1.7,
                          (58, 186, 224), (216, 251, 255), color_exp=0.7)
    parts += layered_disc(CENTRE, cy, 12, 10,
                          lambda t: 0.45 + 0.55 * (1 - t) ** 1.4,
                          (255, 205, 130), (255, 252, 240), color_exp=0.6)
    # the glint: a small four-point sparkle on the nucleus
    parts.append(
        f'          <Rectangle x="{f(CENTRE - 15)}" y="{f(cy - 0.9)}" width="30" height="1.8">'
        f'<Fill color="#BFFFFFFF" /></Rectangle>')
    parts.append(
        f'          <Rectangle x="{f(CENTRE - 0.9)}" y="{f(cy - 15)}" width="1.8" height="30">'
        f'<Fill color="#BFFFFFFF" /></Rectangle>')
    parts += ['      </PartDraw>', '    </Group>']
    return "\n".join(parts)


def ambient_head():
    """Ambient keeps only the head's position: a faint bone ring on
    the orbit where the comet rides."""
    cy = CENTRE - ORBIT
    return "\n".join([
        '    <Group x="0" y="0" width="450" height="450" name="ambient-head" alpha="0">',
        '      <Variant mode="AMBIENT" target="alpha" value="170" />',
        f'      <Transform target="angle" value="{HEAD_ANGLE}" />',
        '      <PartDraw x="0" y="0" width="450" height="450">',
        f'        <Ellipse x="{CENTRE - 13}" y="{f(cy - 13)}" width="26" height="26">',
        f'          <Stroke color="{BONE}" thickness="2" />',
        '        </Ellipse>',
        ellipse(CENTRE, cy, 2.5, "#D9DFE9F5"),
        '      </PartDraw>',
        '    </Group>'])


def build() -> str:
    parts = [
        '<?xml version="1.0" encoding="utf-8"?>',
        '<!-- Generated by faces/perihelion/generate_xml.py. Edit the generator, then regenerate. -->',
        '<WatchFace width="450" height="450" clipShape="CIRCLE">',
        '  <Metadata key="CLOCK_TYPE" value="ANALOG" />',
        '  <Metadata key="PREVIEW_TIME" value="10:09:00" />',
        f'  <Scene backgroundColor="{BG}">',
        nebula(),
        starfield(),
        tail(),
        orbit_frame(),
        head(),
        ambient_head(),
        '  </Scene>',
        '</WatchFace>',
    ]
    return "\n".join(parts) + "\n"


if __name__ == "__main__":
    OUT.write_text(build())
    print(f"wrote {OUT}")
