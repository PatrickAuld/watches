#!/usr/bin/env python3
"""Authoring helper for faces/arachne-meridian/watchface.xml.

Arachne Meridian is a spider's orb web built as a 24-hour clock. The
web's frame is a regular instrument: 24 radial spokes, one per hour --
midnight at the top, 06:00 at the right, noon at the bottom, 18:00 at
the left, the four cardinal spokes woven stronger -- and four
concentric rings that quarter every hour-sector into 15-minute bands.
The whole frame always exists as faint ghost silk. Through the day the
spider weaves it for real, clockwise from midnight: spokes brighten as
the weaving front reaches them, and each ring is drawn as 96 chord
segments (one per 15 minutes of the day) whose alpha fills
progressively as the front crosses their quarter-hour, so the bright
woven web grows until, just before midnight, it is complete -- and at
midnight it dissolves and she begins again. The spider herself rides
the outer ring at the weaving front: her angle is the exact time.

WFF v4 evaluates angle and alpha transforms but not expressions in
x/y attributes (probed 2026-11-27), so every spoke and ring segment is
emitted with absolute coordinates computed here, and time enters only
through transforms: the continuous day angle

    DAY = [HOUR_0_23] * 15 + [MINUTE_SECOND] * 0.25     (degrees)

gates each woven piece with a clamp() alpha transform, exactly the
Perihelion tail idiom. The face is asset-free; this XML is all of it.

    python3 faces/arachne-meridian/generate_xml.py
"""
from __future__ import annotations

import math
from pathlib import Path

OUT = Path(__file__).with_name("watchface.xml")

BG = "#060A1C"
CENTRE = 225
R_OUT = 196                      # outer ring radius
R_IN = 20                        # hub radius; spokes start here
RINGS = (52, 100, 148, 196)      # the four quarter-hour band rings
DAY = "([HOUR_0_23] * 15 + [MINUTE_SECOND] * 0.25)"

GOLD_DEEP = (198, 172, 110)
GOLD = (232, 217, 160)
GOLD_BRIGHT = (246, 232, 186)
BONE = "#EDE4C8"


def f(v: float) -> str:
    return f"{v:.2f}".rstrip("0").rstrip(".")


def argb(alpha: int, rgb: tuple[int, int, int]) -> str:
    return f"#{alpha:02X}{rgb[0]:02X}{rgb[1]:02X}{rgb[2]:02X}"


def pt(radius: float, deg: float) -> tuple[float, float]:
    """Point at angle deg (clockwise from top) on a circle."""
    a = math.radians(deg)
    return CENTRE + radius * math.sin(a), CENTRE - radius * math.cos(a)


def ellipse(cx, cy, r, color):
    return (f'          <Ellipse x="{f(cx - r)}" y="{f(cy - r)}" width="{f(2 * r)}" height="{f(2 * r)}">'
            f'<Fill color="{color}" /></Ellipse>')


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
        color = argb(round(a * 255),
                     tuple(round(deep[c] + (bright[c] - deep[c]) * (1 - frac) ** color_exp)
                           for c in range(3)))
        out.append(
            f'          <Ellipse x="{f(cx + jx - r)}" y="{f(cy + jy - r)}" width="{f(2 * r)}" height="{f(2 * r)}">'
            f'<Fill color="{color}" /></Ellipse>')
    return out


# ---------------------------------------------------------------- sky

def washes():
    """Two barely-there indigo washes so the dark has depth."""
    parts = [
        '    <Group x="0" y="0" width="450" height="450" name="washes">',
        '      <Variant mode="AMBIENT" target="alpha" value="0" />',
        '      <PartDraw x="0" y="0" width="450" height="450">']
    for cx, cy, r, deep, bright, peak in [
            (140, 120, 210, (16, 22, 62), (30, 40, 102), 0.14),
            (330, 330, 200, (26, 18, 58), (48, 34, 96), 0.10)]:
        parts += layered_disc(cx, cy, r, 10,
                              lambda t, p=peak: p * (1 - t) ** 1.6,
                              deep, bright, jitter=2.0)
    parts += ['      </PartDraw>', '    </Group>']
    return "\n".join(parts)


# ------------------------------------------------------------- the web

def ghost_web():
    """The full frame, always present, in faint ghost silk: 24 spokes
    and the four rings, so the unwoven part of the day is still a web
    you can read the shape of."""
    parts = [
        '    <Group x="0" y="0" width="450" height="450" name="ghost-web">',
        '      <Variant mode="AMBIENT" target="alpha" value="120" />',
        '      <PartDraw x="0" y="0" width="450" height="450">']
    for r in RINGS:
        parts.append(
            f'        <Ellipse x="{CENTRE - r}" y="{CENTRE - r}" width="{2 * r}" height="{2 * r}">'
            f'<Stroke color="{argb(44, GOLD)}" thickness="1.6" /></Ellipse>')
    parts.append(
        f'        <Ellipse x="{CENTRE - 206}" y="{CENTRE - 206}" width="412" height="412">'
        f'<Stroke color="{argb(30, GOLD)}" thickness="1.2" /></Ellipse>')
    for k in range(24):
        x1, y1 = pt(R_IN, 15 * k)
        x2, y2 = pt(R_OUT, 15 * k)
        w = 2.6 if k % 6 == 0 else 1.5
        parts.append(
            f'        <Line startX="{f(x1)}" startY="{f(y1)}" endX="{f(x2)}" endY="{f(y2)}">'
            f'<Stroke color="{argb(48, GOLD)}" thickness="{f(w)}" /></Line>')
    parts += ['      </PartDraw>', '    </Group>']
    return "\n".join(parts)


def woven_spokes():
    """Each spoke again in bright silk, gated by an alpha transform:
    it fades in over the last 7.5 degrees before the weaving front
    reaches it, and stays woven for the rest of the day."""
    parts = ['    <Group x="0" y="0" width="450" height="450" name="woven-spokes">',
             '      <Variant mode="AMBIENT" target="alpha" value="0" />']
    for k in range(24):
        a = 15 * k
        if k == 0:
            # The midnight spoke wraps the day boundary: it fades in
            # over the day's first 7.5 degrees and dissolves at 0.
            vis = f"(clamp({DAY} / 7.5, 0, 1) * 255)"
        else:
            vis = f"(clamp(({DAY} - {a} + 7.5) / 7.5, 0, 1) * 255)"
        x1, y1 = pt(R_IN, a)
        x2, y2 = pt(R_OUT, a)
        cardinal = k % 6 == 0
        w = 3.8 if cardinal else 2.1
        color = argb(190 if cardinal else 165, GOLD_BRIGHT if cardinal else GOLD)
        parts += [
            '      <PartDraw x="0" y="0" width="450" height="450">',
            f'        <Transform target="alpha" value="{vis}" />',
            f'        <Line startX="{f(x1)}" startY="{f(y1)}" endX="{f(x2)}" endY="{f(y2)}">'
            f'<Stroke color="{color}" thickness="{f(w)}" /></Line>',
            '      </PartDraw>']
    parts += ['    </Group>']
    return "\n".join(parts)


def woven_rings():
    """Each ring as 96 chord segments, one per 15 minutes of the day.
    A segment's alpha is the fraction of its quarter-hour the front
    has crossed, so the rings fill smoothly and the woven front is a
    clean radial edge sweeping the dial once a day."""
    parts = ['    <Group x="0" y="0" width="450" height="450" name="woven-rings">',
             '      <Variant mode="AMBIENT" target="alpha" value="0" />']
    for r in RINGS:
        for j in range(96):
            s = j * 3.75
            vis = f"(clamp(({DAY} - {f(s)}) / 3.75, 0, 1) * 255)"
            x1, y1 = pt(r, s)
            x2, y2 = pt(r, s + 3.75)
            parts += [
                '      <PartDraw x="0" y="0" width="450" height="450">',
                f'        <Transform target="alpha" value="{vis}" />',
                f'        <Line startX="{f(x1)}" startY="{f(y1)}" endX="{f(x2)}" endY="{f(y2)}">'
                f'<Stroke color="{argb(160, GOLD)}" thickness="2.0" /></Line>',
                '      </PartDraw>']
    parts += ['    </Group>']
    return "\n".join(parts)


def hub():
    """The hub the spider starts from at midnight: a small woven
    spiral, drawn as dots along an Archimedean coil, always present."""
    parts = [
        '    <Group x="0" y="0" width="450" height="450" name="hub">',
        '      <Variant mode="AMBIENT" target="alpha" value="90" />',
        '      <PartDraw x="0" y="0" width="450" height="450">']
    steps = 46
    for i in range(steps):
        th = i / (steps - 1) * 3.5 * 2 * math.pi
        r = 1.5 + th * 0.62
        x = CENTRE + r * math.cos(th)
        y = CENTRE + r * math.sin(th)
        parts.append(ellipse(x, y, 1.15, argb(150, GOLD)))
    parts.append(ellipse(CENTRE, CENTRE, 2.2, argb(220, GOLD_BRIGHT)))
    parts += ['      </PartDraw>', '    </Group>']
    return "\n".join(parts)


def dew():
    """Dew drops on the silk: deterministic tiny beads along a few
    spokes, pale blue-white, catching the light."""
    parts = [
        '    <Group x="0" y="0" width="450" height="450" name="dew">',
        '      <Variant mode="AMBIENT" target="alpha" value="0" />',
        '      <PartDraw x="0" y="0" width="450" height="450">']
    drops = [(0, 84), (0, 150), (45, 118), (90, 66), (90, 172), (135, 128),
             (150, 88), (180, 156), (210, 104), (225, 66), (270, 138),
             (300, 92), (315, 168), (30, 176)]
    for deg, r in drops:
        x, y = pt(r, deg)
        parts.append(ellipse(x, y, 2.3, argb(120, (206, 230, 248))))
        parts.append(ellipse(x - 0.7, y - 0.7, 0.9, argb(200, (240, 250, 255))))
    parts += ['      </PartDraw>', '    </Group>']
    return "\n".join(parts)


# -------------------------------------------------------------- spider

def spider():
    """The spider at the weaving front: a pale moonlit body riding the
    outer ring in a group rotated by the day angle, over a soft gold
    halo so she reads against the dark. Eight legs, static within the
    group, splayed along the ring."""
    cy = CENTRE - 190
    parts = [
        '    <Group x="0" y="0" width="450" height="450" name="spider">',
        '      <Variant mode="AMBIENT" target="alpha" value="0" />',
        f'      <Transform target="angle" value="{DAY}" />',
        '      <PartDraw x="0" y="0" width="450" height="450">']
    # halo
    parts += layered_disc(CENTRE, cy, 19, 8,
                          lambda t: 0.26 * (1 - t) ** 1.8,
                          (150, 128, 74), (232, 217, 160), jitter=0.3)
    # legs: thin tapered lines splayed from the body, computed absolute
    for side in (-1, 1):
        for i, (ang, ln) in enumerate([(52, 21), (24, 24), (-6, 24), (-36, 20)]):
            a = math.radians(side * ang)
            x1 = CENTRE + side * 3.5
            y1 = cy + 1.5
            x2 = x1 + ln * math.sin(a) + side * 2
            y2 = y1 - ln * math.cos(a) * 0.55 + (i - 1.5) * 2.2
            parts.append(
                f'        <Line startX="{f(x1)}" startY="{f(y1)}" endX="{f(x2)}" endY="{f(y2)}">'
                f'<Stroke color="{argb(235, (216, 205, 170))}" thickness="1.7" /></Line>')
    # abdomen (below, away from centre of dial = outward) and thorax
    parts.append(ellipse(CENTRE, cy + 8.5, 7.6, argb(245, (206, 194, 158))))
    parts.append(ellipse(CENTRE, cy + 9.5, 5.2, argb(160, (120, 108, 74))))
    parts.append(ellipse(CENTRE, cy + 1.0, 4.6, argb(250, (226, 214, 178))))
    parts.append(ellipse(CENTRE - 1.4, cy - 0.6, 1.0, argb(230, (24, 20, 34))))
    parts.append(ellipse(CENTRE + 1.4, cy - 0.6, 1.0, argb(230, (24, 20, 34))))
    parts += ['      </PartDraw>', '    </Group>']
    return "\n".join(parts)


def ambient_front():
    """Ambient keeps the front's position: a faint bone ring on the
    outer ring where the spider rides."""
    cy = CENTRE - R_OUT
    return "\n".join([
        '    <Group x="0" y="0" width="450" height="450" name="ambient-front" alpha="0">',
        '      <Variant mode="AMBIENT" target="alpha" value="160" />',
        f'      <Transform target="angle" value="{DAY}" />',
        '      <PartDraw x="0" y="0" width="450" height="450">',
        f'        <Ellipse x="{CENTRE - 10}" y="{f(cy - 10)}" width="20" height="20">',
        f'          <Stroke color="{BONE}" thickness="2" />',
        '        </Ellipse>',
        '      </PartDraw>',
        '    </Group>'])


def build() -> str:
    parts = [
        '<?xml version="1.0" encoding="utf-8"?>',
        '<!-- Generated by faces/arachne-meridian/generate_xml.py. Edit the generator, then regenerate. -->',
        '<WatchFace width="450" height="450" clipShape="CIRCLE">',
        '  <Metadata key="CLOCK_TYPE" value="ANALOG" />',
        '  <Metadata key="PREVIEW_TIME" value="17:42:00" />',
        f'  <Scene backgroundColor="{BG}">',
        washes(),
        ghost_web(),
        woven_rings(),
        woven_spokes(),
        hub(),
        dew(),
        spider(),
        ambient_front(),
        '  </Scene>',
        '</WatchFace>',
    ]
    return "\n".join(parts) + "\n"


if __name__ == "__main__":
    OUT.write_text(build())
    print(f"wrote {OUT}")
