#!/usr/bin/env python3
"""Authoring helper for faces/arachne-meridian/watchface.xml.

Arachne Meridian is a spider's orb web that tells the time on a
standard 12-hour dial. The frame is 12 radial spokes, one per hour,
midnight/noon at the top -- but it is a web, not a chart: the spokes
sit a degree or so off true, their lengths vary, and the capture
spiral the spider lays is no perfect Archimedean curve. Real orb
webs sag: each span of spiral thread droops between the two spokes
it hangs from, the spacing between turns is uneven, and the whole
thing wobbles a little. So does this one.

The spider starts at the top of the cycle on the outer rim and
spirals inward, one full loop per hour, 12 loops rim to hub, laying
bright thread as she goes. The loops she has completed are the
hours; her angle within the current loop is the minutes (one
revolution per hour, like a minute hand); her shrinking radius is
the cycle's progress at a glance. At the cycle's end she reaches
the hub, the web dissolves, and she begins again at the rim. The
frame exists throughout as ghost silk, dew on the spokes, with the
full spiral plan dotted faintly underneath.

WFF v4 evaluates angle and alpha transforms but not expressions in
x/y attributes (probed 2026-11-27), so all geometry -- sag, pitch
irregularity and jitter included -- is computed here as absolute
coordinates, and time enters only through transforms, keyed to the
swept angle

    PHI = ([HOUR_0_23] % 12) * 360 + [MINUTE_SECOND] * 6   (0..4320)

The spiral is 864 chord segments, one per 5 degrees of sweep. At the
weaving front, each segment fades in based on PHI. A completed turn
draws one rasterized spiral instead. The spider's radius cannot be an expression, so she exists
12 times -- one copy per loop, parked at that loop's mid radius in
a single group rotated by the minute angle -- and an alpha step on
PHI shows only the current loop's copy.

    python3 -m pip install CairoSVG Pillow
    python3 faces/arachne-meridian/generate_xml.py
"""
from __future__ import annotations

import math
from io import BytesIO
from pathlib import Path

from cairosvg import svg2png
from PIL import Image

OUT = Path(__file__).with_name("watchface.xml")
ASSETS = OUT.parent / "assets"

BG = "#060A1C"
CENTRE = 225
R_OUT = 196                      # outer rim; the spider starts here
R_HUB = 24                       # hub radius; she ends here
SWEEP = 4320                     # swept degrees in 12 hours (12 * 360)
STEP = 5                         # degrees of sweep per spiral segment
FADE = 24                        # sweep degrees over which silk fades in
PHI = "(([HOUR_0_23] % 12) * 360 + [MINUTE_SECOND] * 6)"

GOLD = (232, 217, 160)
GOLD_BRIGHT = (246, 232, 186)
BONE = "#EDE4C8"
SPIDER_DARK = (26, 19, 24)


def f(v: float) -> str:
    return f"{v:.2f}".rstrip("0").rstrip(".")


def argb(alpha: int, rgb: tuple[int, int, int]) -> str:
    return f"#{alpha:02X}{rgb[0]:02X}{rgb[1]:02X}{rgb[2]:02X}"


def hash01(n: float) -> float:
    """Deterministic pseudo-random in [0, 1)."""
    x = math.sin(n * 127.1) * 43758.5453
    return x - math.floor(x)


def pt(radius: float, deg: float) -> tuple[float, float]:
    """Point at angle deg (clockwise from top) on a circle."""
    a = math.radians(deg)
    return CENTRE + radius * math.sin(a), CENTRE - radius * math.cos(a)


# ------------------------------------------------------- web geometry
# Twelve spokes, each a degree or so off its true hour angle and a
# few units off a common length -- a web, not a chart.
SPOKES = []
for _k in range(12):
    _ang = 30 * _k + (hash01(_k * 3.7 + 1.0) - 0.5) * 2.4
    _len = R_OUT - 6 + hash01(_k * 9.1 + 4.0) * 10
    SPOKES.append((_ang, _len))

# Uneven loop pitch: twelve weights, normalised so the loops still
# span rim to hub exactly.
_w = [1 + 0.38 * math.sin(L * 2.7 + 1.3) + 0.22 * math.sin(L * 5.1)
      for L in range(12)]
_s = sum(_w)
PITCH = [(R_OUT - R_HUB) * wi / _s for wi in _w]
LOOP_R = [R_OUT]
for _p in PITCH:
    LOOP_R.append(LOOP_R[-1] - _p)


def radius_at(phi: float) -> float:
    """The clean spiral radius at swept angle phi (no sag/jitter)."""
    loop = min(int(phi // 360), 11)
    frac = (phi - 360 * loop) / 360
    return LOOP_R[loop] - PITCH[loop] * frac


def spiral_pt(phi: float) -> tuple[float, float]:
    """A point on the real web: clean radius, minus the sag of the
    span it hangs in, plus a whisper of wobble. The sag peaks
    mid-span between spokes and scales with radius -- long outer
    spans droop more than short inner ones."""
    theta = phi % 360
    sector = int(theta // 30)
    frac_s = (theta - 30 * sector) / 30
    r = radius_at(phi)
    sag = 0.028 * r * math.sin(math.pi * frac_s)
    sag *= 0.85 + 0.3 * hash01((phi // 30) * 7.3 + 2.0)
    r -= sag
    r += 1.1 * math.sin(phi * 0.9) * math.sin(phi * 0.13 + 2.0)
    return pt(r, theta)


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
    """The frame she lays at the cycle's start, present throughout
    in ghost silk: the full spiral plan dotted faintly underneath,
    rings at the 3/6/9-hour spiral radii, and the twelve spokes,
    each a soft under-stroke plus a fine core so the silk has body."""
    parts = [
        '    <Group x="0" y="0" width="450" height="450" name="ghost-frame">',
        '      <Variant mode="AMBIENT" target="alpha" value="120" />',
        '      <PartDraw x="0" y="0" width="450" height="450">']
    for j in range(0, SWEEP, 12):
        x, y = spiral_pt(j)
        parts.append(ellipse(x, y, 0.9, argb(26, GOLD)))
    for r in (LOOP_R[3], LOOP_R[6], LOOP_R[9], R_OUT):
        parts.append(
            f'        <Ellipse x="{f(CENTRE - r)}" y="{f(CENTRE - r)}" width="{f(2 * r)}" height="{f(2 * r)}">'
            f'<Stroke color="{argb(44, GOLD)}" thickness="1.6" /></Ellipse>')
    parts.append(
        f'        <Ellipse x="{CENTRE - 206}" y="{CENTRE - 206}" width="412" height="412">'
        f'<Stroke color="{argb(30, GOLD)}" thickness="1.2" /></Ellipse>')
    for k, (ang, ln) in enumerate(SPOKES):
        x1, y1 = pt(20, ang)
        x2, y2 = pt(ln, ang)
        cardinal = k % 3 == 0
        parts.append(line(x1, y1, x2, y2, argb(30, GOLD), 4.6 if cardinal else 3.4))
        parts.append(line(x1, y1, x2, y2, argb(74 if cardinal else 58, GOLD),
                          1.7 if cardinal else 1.2))
    parts += ['      </PartDraw>', '    </Group>']
    return "\n".join(parts)


def woven_spiral():
    """The cycle's work: 864 chord segments of sagging, uneven
    spiral, each gated by an alpha transform on the swept angle. A
    segment is half-lit the moment she reaches it and full 12
    degrees behind her, so the front glows softly where she works.
    Older loops are deeper gold; the newest thread is brightest."""
    parts = ['    <Group x="0" y="0" width="450" height="450" name="woven-spiral">',
             '      <Variant mode="AMBIENT" target="alpha" value="0" />']
    ASSETS.mkdir(exist_ok=True)
    for start in range(0, SWEEP, 360):
        resource = f'silk_turn_{start // 360}'
        segments, live = [], []
        for j in range(start, start + 360, STEP):
            vis = f"(clamp(({PHI} - {j} + 12) / {FADE}, 0, 1) * 255)"
            x1, y1 = spiral_pt(j)
            x2, y2 = spiral_pt(j + STEP)
            t = j / SWEEP
            alpha = round(150 + 85 * t)
            seg_color = argb(alpha, tuple(round(a + (b - a) * t)
                                          for a, b in [(216, 246), (194, 232), (130, 186)]))
            segments.append(f'<line x1="{f(x1)}" y1="{f(y1)}" x2="{f(x2)}" y2="{f(y2)}" '
                            f'stroke="#{seg_color[3:]}" stroke-opacity="{alpha / 255}" stroke-width="1.7" />')
            live += [
                '          <PartDraw x="0" y="0" width="450" height="450">',
                f'            <Transform target="alpha" value="{vis}" />',
                '            ' + line(x1, y1, x2, y2, seg_color, 1.7).strip(),
                '          </PartDraw>']
        svg = '<svg xmlns="http://www.w3.org/2000/svg" width="450" height="450">'
        with Image.open(BytesIO(svg2png(bytestring=(svg + ''.join(segments) + '</svg>').encode()))) as image:
            x, y, right, bottom = image.getbbox()
            image.crop((x, y, right, bottom)).save(ASSETS / f'{resource}.png')
        # Keep both turns eligible across the hour boundary until the
        # last span of the previous turn has faded fully into view.
        finished = start + 360 - STEP + FADE - 12
        parts += [
            '      <Condition>',
            '        <Expressions>',
            f'          <Expression name="complete">{PHI} &gt;= {finished}</Expression>',
            f'          <Expression name="weaving">{PHI} &gt; {start - 12}</Expression>',
            '        </Expressions>',
            '        <Compare expression="complete">',
            f'          <PartImage x="{x}" y="{y}" width="{right - x}" height="{bottom - y}">',
            f'            <Image resource="{resource}" />',
            '          </PartImage>',
            '        </Compare>',
            '        <Compare expression="weaving">',
            *live,
            '        </Compare>',
            '      </Condition>']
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
    drops = [(0, 84), (2, 150), (88, 66), (91, 172), (179, 156), (268, 138),
             (32, 176), (118, 96), (207, 118), (331, 104), (148, 168), (297, 158)]
    for deg, r in drops:
        x, y = pt(r, deg)
        parts.append(ellipse(x, y, 2.3, argb(120, (206, 230, 248))))
        parts.append(ellipse(x - 0.7, y - 0.7, 0.9, argb(200, (240, 250, 255))))
    parts += ['      </PartDraw>', '    </Group>']
    parts.append('    <Group x="0" y="0" width="450" height="450" name="dew-spiral">')
    parts.append('      <Variant mode="AMBIENT" target="alpha" value="0" />')
    for phi in (200, 700, 1200, 1800, 2400, 3000, 3500, 4000):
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
    """One spider, parked at loop h's mid radius, facing her
    direction of travel (+x in group space; the group rotates by
    the minute angle). Visible only while the swept angle is inside
    her loop: an alpha step on PHI. Dark body on a soft gold halo --
    a silhouette in moonlight."""
    lo, hi = 360 * h, 360 * (h + 1)
    vis = (f"(clamp(({PHI} - {lo} + 1) / 1, 0, 1) * "
           f"clamp(({hi} - {PHI}) / 1, 0, 1) * 255)")
    cx, cy = CENTRE, CENTRE - radius_at(lo + 180) + 2.5
    parts = [
        '      <PartDraw x="0" y="0" width="450" height="450">',
        f'        <Transform target="alpha" value="{vis}" />']
    parts += layered_disc(cx, cy, 24, 6,
                          lambda t: 0.34 * (1 - t) ** 1.8,
                          (150, 128, 74), (232, 217, 160), jitter=0.3)
    for s in (-1, 1):
        for (ax, ay, tx, ty) in [(2, 1.5, 17, 15), (3, 1.0, 20, 5),
                                 (-2, 1.5, -9, 17), (-3, 1.0, -17, 7)]:
            parts.append('        ' + line(cx + ax, cy + s * ay,
                                           cx + tx, cy + s * ty,
                                           argb(245, SPIDER_DARK), 2.1).strip())
    parts.append('        ' + ellipse(cx - 10, cy, 9.6, argb(250, (30, 21, 26))).strip())
    parts.append('        ' + ellipse(cx - 11, cy + 2.0, 6.0, argb(150, (74, 54, 44))).strip())
    parts.append('        ' + ellipse(cx - 10, cy - 3.6, 2.0, argb(210, GOLD_BRIGHT)).strip())
    parts.append('        ' + ellipse(cx + 1.5, cy, 5.6, argb(250, (38, 27, 32))).strip())
    parts.append('        ' + ellipse(cx + 7.0, cy, 2.6, argb(250, SPIDER_DARK)).strip())
    parts += ['      </PartDraw>']
    return "\n".join(parts)


def spiders():
    """All 12 spiders in one group rotated by the minute angle
    ([MINUTE_SECOND] * 6 -- one revolution per hour). Only the
    current loop's copy is lit."""
    parts = [
        '    <Group x="0" y="0" width="450" height="450" name="spider">',
        '      <Variant mode="AMBIENT" target="alpha" value="0" />',
        '      <Transform target="angle" value="([MINUTE_SECOND] * 6)" />']
    parts += [spider_copy(h) for h in range(12)]
    parts += ['    </Group>']
    return "\n".join(parts)


def ambient_front():
    """Ambient keeps the spider's position: a faint bone ring at her
    loop radius and minute angle."""
    parts = [
        '    <Group x="0" y="0" width="450" height="450" name="ambient-front" alpha="0">',
        '      <Variant mode="AMBIENT" target="alpha" value="160" />',
        '      <Transform target="angle" value="([MINUTE_SECOND] * 6)" />']
    for h in range(12):
        lo, hi = 360 * h, 360 * (h + 1)
        vis = (f"(clamp(({PHI} - {lo} + 1) / 1, 0, 1) * "
               f"clamp(({hi} - {PHI}) / 1, 0, 1) * 255)")
        cy = CENTRE - radius_at(lo + 180) + 2.5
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
        '  <Metadata key="PREVIEW_TIME" value="10:09:00" />',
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
