#!/usr/bin/env python3
"""Authoring helper for faces/arachne-meridian/watchface.xml.

Arachne Meridian is a spider's orb web built as a 24-hour clock. The
frame is a regular instrument: 24 radial spokes, one per hour --
midnight at the top, 06:00 at the right, noon at the bottom, 18:00 at
the left, the four cardinal spokes stronger -- quartered by four
concentric rings. The frame exists all day as ghost silk, dew on the
spokes. The spider starts at midnight on the outer rim and spends the
day spiralling inward: one full loop per hour, 24 loops rim to hub,
laying a bright spiral thread as she goes. The woven spiral is the
day made visible -- a few golden turns near the rim in the morning,
a full 24-loop web by night. Her angle within the current loop is the
minutes (one revolution per hour, like a minute hand); the loops she
has completed are the hours; her shrinking radius is the day's
progress at a glance. At midnight she reaches the hub, the web
dissolves, and she begins again at the rim.

WFF v4 evaluates angle and alpha transforms but not expressions in
x/y attributes (probed 2026-11-27), so all geometry is computed here
as absolute coordinates and time enters only through transforms,
keyed to the swept angle

    PHI = [HOUR_0_23] * 360 + [MINUTE_SECOND] * 6    (degrees, 0..8640)

The spiral is 1440 chord segments, one per 6 degrees of sweep, each
gated by a clamp() alpha transform on PHI (the Perihelion tail
idiom). The spider's radius cannot be an expression, so she exists
24 times -- one copy per loop, parked at that loop's mid radius in a
single group rotated by the minute angle -- and an alpha step on PHI
shows only the current loop's copy. The face is asset-free.

    python3 faces/arachne-meridian/generate_xml.py
"""
from __future__ import annotations

import math
from pathlib import Path

OUT = Path(__file__).with_name("watchface.xml")

BG = "#060A1C"
CENTRE = 225
R_OUT = 196                      # outer rim; the spider starts here
R_HUB = 24                       # hub radius; she ends here at midnight
SWEEP = 8640                     # total swept degrees in a day (24 * 360)
STEP = 6                         # degrees of sweep per spiral segment
FADE = 24                        # sweep degrees over which silk fades in
PHI = "([HOUR_0_23] * 360 + [MINUTE_SECOND] * 6)"

GOLD = (232, 217, 160)
GOLD_BRIGHT = (246, 232, 186)
BONE = "#EDE4C8"
SPIDER_DARK = (26, 19, 24)


def f(v: float) -> str:
    return f"{v:.2f}".rstrip("0").rstrip(".")


def argb(alpha: int, rgb: tuple[int, int, int]) -> str:
    return f"#{alpha:02X}{rgb[0]:02X}{rgb[1]:02X}{rgb[2]:02X}"


def pt(radius: float, deg: float) -> tuple[float, float]:
    """Point at angle deg (clockwise from top) on a circle."""
    a = math.radians(deg)
    return CENTRE + radius * math.sin(a), CENTRE - radius * math.cos(a)


def radius_at(phi: float) -> float:
    return R_OUT - (R_OUT - R_HUB) * phi / SWEEP


def spiral_pt(phi: float) -> tuple[float, float]:
    return pt(radius_at(phi), phi % 360)


def ellipse(cx, cy, r, color):
    return (f'          <Ellipse x="{f(cx - r)}" y="{f(cy - r)}" width="{f(2 * r)}" height="{f(2 * r)}">'
            f'<Fill color="{color}" /></Ellipse>')


def line(x1, y1, x2, y2, color, w):
    return (f'        <Line startX="{f(x1)}" startY="{f(y1)}" endX="{f(x2)}" endY="{f(y2)}">'
            f'<Stroke color="{color}" thickness="{f(w)}" /></Line>')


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

def ghost_frame():
    """The frame she lays at midnight, present all day in ghost silk:
    24 spokes (each a soft under-stroke plus a fine core, so the silk
    has body), four rings at the 6-hour spiral bands, the rim, and the
    full 24-loop spiral plan dotted faintly underneath everything."""
    parts = [
        '    <Group x="0" y="0" width="450" height="450" name="ghost-frame">',
        '      <Variant mode="AMBIENT" target="alpha" value="120" />',
        '      <PartDraw x="0" y="0" width="450" height="450">']
    # the spiral plan: dots every 12 degrees of sweep
    for j in range(0, SWEEP, 12):
        x, y = spiral_pt(j)
        parts.append(ellipse(x, y, 0.9, argb(26, GOLD)))
    # rings at the 6/12/18-hour spiral radii, plus the rim
    for r in (radius_at(2160), radius_at(4320), radius_at(6480), R_OUT):
        parts.append(
            f'        <Ellipse x="{f(CENTRE - r)}" y="{f(CENTRE - r)}" width="{f(2 * r)}" height="{f(2 * r)}">'
            f'<Stroke color="{argb(44, GOLD)}" thickness="1.6" /></Ellipse>')
    parts.append(
        f'        <Ellipse x="{CENTRE - 206}" y="{CENTRE - 206}" width="412" height="412">'
        f'<Stroke color="{argb(30, GOLD)}" thickness="1.2" /></Ellipse>')
    # spokes: soft body + bright core
    for k in range(24):
        x1, y1 = pt(20, 15 * k)
        x2, y2 = pt(R_OUT, 15 * k)
        cardinal = k % 6 == 0
        parts.append(line(x1, y1, x2, y2, argb(30, GOLD), 4.6 if cardinal else 3.4))
        parts.append(line(x1, y1, x2, y2, argb(74 if cardinal else 58, GOLD),
                          1.7 if cardinal else 1.2))
    parts += ['      </PartDraw>', '    </Group>']
    return "\n".join(parts)


def woven_spiral():
    """The day's work: 1440 chord segments of Archimedean spiral,
    each gated by an alpha transform on the swept angle. A segment is
    half-lit the moment she reaches it and full 12 degrees behind
    her, so the front glows softly where she works."""
    parts = ['    <Group x="0" y="0" width="450" height="450" name="woven-spiral">',
             '      <Variant mode="AMBIENT" target="alpha" value="0" />']
    for j in range(0, SWEEP, STEP):
        vis = f"(clamp(({PHI} - {j} + 12) / {FADE}, 0, 1) * 255)"
        x1, y1 = spiral_pt(j)
        x2, y2 = spiral_pt(j + STEP)
        t = j / SWEEP
        seg_color = argb(round(150 + 85 * t),
                         tuple(round(a + (b - a) * t)
                               for a, b in [(216, 246), (194, 232), (130, 186)]))
        parts += [
            '      <PartDraw x="0" y="0" width="450" height="450">',
            f'        <Transform target="alpha" value="{vis}" />',
            '        ' + line(x1, y1, x2, y2, seg_color, 1.7).strip(),
            '      </PartDraw>']
    parts += ['    </Group>']
    return "\n".join(parts)


def hub():
    """The hub she spirals into: a small woven coil, always present."""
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
    """Dew: static drops on the frame's spokes, and drops on the
    spiral that appear only once she has woven past them."""
    parts = [
        '    <Group x="0" y="0" width="450" height="450" name="dew-frame">',
        '      <Variant mode="AMBIENT" target="alpha" value="0" />',
        '      <PartDraw x="0" y="0" width="450" height="450">']
    drops = [(0, 84), (0, 150), (45, 118), (90, 66), (90, 172), (135, 128),
             (150, 88), (180, 156), (210, 104), (225, 66), (270, 138),
             (300, 92), (315, 168), (30, 176), (60, 140), (255, 178)]
    for deg, r in drops:
        x, y = pt(r, deg)
        parts.append(ellipse(x, y, 2.3, argb(120, (206, 230, 248))))
        parts.append(ellipse(x - 0.7, y - 0.7, 0.9, argb(200, (240, 250, 255))))
    parts += ['      </PartDraw>', '    </Group>']
    parts.append('    <Group x="0" y="0" width="450" height="450" name="dew-spiral">')
    parts.append('      <Variant mode="AMBIENT" target="alpha" value="0" />')
    for phi in (300, 900, 1500, 2100, 2900, 3600, 4300, 5100, 5800, 6500, 7200, 7900):
        vis = f"(clamp(({PHI} - {phi}) / 12, 0, 1) * 255)"
        x, y = spiral_pt(phi)
        parts += [
            '      <PartDraw x="0" y="0" width="450" height="450">',
            f'        <Transform target="alpha" value="{vis}" />',
            '        ' + ellipse(x, y, 2.5, argb(140, (206, 230, 248))).strip(),
            '        ' + ellipse(x - 0.8, y - 0.8, 1.0, argb(220, (240, 250, 255))).strip(),
            '      </PartDraw>']
    parts += ['    </Group>']
    return "\n".join(parts)


# -------------------------------------------------------------- spider

def spider_copy(h: int) -> str:
    """One spider, parked at loop h's mid radius, facing her direction
    of travel (+x in group space; the group rotates by the minute
    angle). Visible only while the swept angle is inside her loop:
    an alpha step on PHI, crossfading in under a degree of sweep.
    Dark body on a soft gold halo -- a silhouette in moonlight."""
    lo, hi = 360 * h, 360 * (h + 1)
    vis = (f"(clamp(({PHI} - {lo} + 1) / 1, 0, 1) * "
           f"clamp(({hi} - {PHI}) / 1, 0, 1) * 255)")
    cx, cy = CENTRE, CENTRE - radius_at(lo + 180)
    parts = [
        '      <PartDraw x="0" y="0" width="450" height="450">',
        f'        <Transform target="alpha" value="{vis}" />']
    parts += layered_disc(cx, cy, 24, 6,
                          lambda t: 0.34 * (1 - t) ** 1.8,
                          (150, 128, 74), (232, 217, 160), jitter=0.3)
    # legs: four per side, fanned forward and back
    for s in (-1, 1):
        for (ax, ay, tx, ty) in [(2, 1.5, 17, 15), (3, 1.0, 20, 5),
                                 (-2, 1.5, -9, 17), (-3, 1.0, -17, 7)]:
            parts.append('        ' + line(cx + ax, cy + s * ay,
                                           cx + tx, cy + s * ty,
                                           argb(245, SPIDER_DARK), 2.1).strip())
    # abdomen behind, thorax ahead, a gold glint on her back
    parts.append('        ' + ellipse(cx - 10, cy, 9.6, argb(250, (30, 21, 26))).strip())
    parts.append('        ' + ellipse(cx - 11, cy + 2.0, 6.0, argb(150, (74, 54, 44))).strip())
    parts.append('        ' + ellipse(cx - 10, cy - 3.6, 2.0, argb(210, GOLD_BRIGHT)).strip())
    parts.append('        ' + ellipse(cx + 1.5, cy, 5.6, argb(250, (38, 27, 32))).strip())
    parts.append('        ' + ellipse(cx + 7.0, cy, 2.6, argb(250, SPIDER_DARK)).strip())
    parts += ['      </PartDraw>']
    return "\n".join(parts)


def spiders():
    """All 24 spiders in one group rotated by the minute angle
    ([MINUTE_SECOND] * 6 -- one revolution per hour). Only the
    current loop's copy is lit."""
    parts = [
        '    <Group x="0" y="0" width="450" height="450" name="spider">',
        '      <Variant mode="AMBIENT" target="alpha" value="0" />',
        '      <Transform target="angle" value="([MINUTE_SECOND] * 6)" />']
    parts += [spider_copy(h) for h in range(24)]
    parts += ['    </Group>']
    return "\n".join(parts)


def ambient_front():
    """Ambient keeps the spider's position: a faint bone ring at her
    loop radius and minute angle."""
    parts = [
        '    <Group x="0" y="0" width="450" height="450" name="ambient-front" alpha="0">',
        '      <Variant mode="AMBIENT" target="alpha" value="160" />',
        '      <Transform target="angle" value="([MINUTE_SECOND] * 6)" />']
    for h in range(24):
        lo, hi = 360 * h, 360 * (h + 1)
        vis = (f"(clamp(({PHI} - {lo} + 1) / 1, 0, 1) * "
               f"clamp(({hi} - {PHI}) / 1, 0, 1) * 255)")
        cy = CENTRE - radius_at(lo + 180)
        parts += [
            '      <PartDraw x="0" y="0" width="450" height="450">',
            f'        <Transform target="alpha" value="{vis}" />',
            f'        <Ellipse x="{CENTRE - 9}" y="{f(cy - 9)}" width="18" height="18">',
            f'          <Stroke color="{BONE}" thickness="2" />',
            '        </Ellipse>',
            '      </PartDraw>']
    parts += ['    </Group>']
    return "\n".join(parts)


def build() -> str:
    parts = [
        '<?xml version="1.0" encoding="utf-8"?>',
        '<!-- Generated by faces/arachne-meridian/generate_xml.py. Edit the generator, then regenerate. -->',
        '<WatchFace width="450" height="450" clipShape="CIRCLE">',
        '  <Metadata key="CLOCK_TYPE" value="ANALOG" />',
        '  <Metadata key="PREVIEW_TIME" value="17:42:00" />',
        f'  <Scene backgroundColor="{BG}">',
        washes(),
        ghost_frame(),
        woven_spiral(),
        hub(),
        dew(),
        spiders(),
        ambient_front(),
        '  </Scene>',
        '</WatchFace>',
    ]
    return "\n".join(parts) + "\n"


if __name__ == "__main__":
    OUT.write_text(build())
    print(f"wrote {OUT}")
