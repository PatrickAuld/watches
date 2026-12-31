#!/usr/bin/env python3
"""Absence: a Bayesian search chart for something lost at sea.

PHI is the search progress in degrees: 0 at midnight, 4320 at the
next midnight (360 per hour). Everything keys off it:
- the broad amber probability haze fades as water is searched;
- diagonal searched lanes sweep across the chart, one band per
  ~19 minutes, so the dark searched fraction is the hour;
- eight probability refuges are searched away one by one (the last
  two standing at 10 are the sample's large upper-right and small
  lower-left), while the survivors' cores intensify -- renormalised
  probability concentrating into ever fiercer refuges;
- each hour a fresh ivory search lane probes into a refuge, its
  length growing as sqrt(minutes) so it is a visible stub by :09
  and reaches the core on the hour. That lane is the minutes.
"""
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
PHI = "(([HOUR_0_23] % 12) * 360 + [MINUTE_SECOND] * 6)"
H12 = "([HOUR_0_23] % 12)"
BG = "#030614"

# (x, y, radius, death PHI or None, sprite)
REFUGES = [
    (332, 128, 96, None, "refuge_a"),   # large survivor (sample)
    (138, 348, 62, 3960, "refuge_b"),   # small survivor, dies 11 (sample)
    (112, 116, 56, 360, "refuge_c"),
    (240, 202, 64, 900, "refuge_a"),
    (366, 322, 58, 1440, "refuge_b"),
    (152, 240, 52, 1980, "refuge_c"),
    (268, 352, 54, 2520, "refuge_a"),
    (196, 96, 48, 3060, "refuge_b"),
]
# refuge probed by the ivory lane in each hour, and approach heading (deg,
# direction of travel; -45 = heading NE, lane trailing to the SW as sampled)
LANE_TARGET = [2, 3, 4, 4, 5, 6, 6, 7, 7, 0, 0, 1]
LANE_HEADING = [35, -120, 160, -60, 80, -170, 20, 120, -95, -45, -45, -135]


def f(v):
    return f"{v:.2f}".rstrip("0").rstrip(".")


def group(name, ambient_alpha, inner, alpha=None):
    a = f' alpha="{alpha}"' if alpha is not None else ""
    return "\n".join([
        f'    <Group x="0" y="0" width="450" height="450" name="{name}"{a}>',
        f'      <Variant mode="AMBIENT" target="alpha" value="{ambient_alpha}" />',
        inner,
        "    </Group>"])


def argb(a, rgb):
    return "#%02X%02X%02X%02X" % (max(0, min(255, round(a))), *rgb)


def ellipse(cx, cy, rx, ry, color, stroke=None):
    if stroke:
        return (f'        <Ellipse x="{f(cx-rx)}" y="{f(cy-ry)}" width="{f(2*rx)}" '
                f'height="{f(2*ry)}"><Stroke color="{color}" thickness="{stroke}" /></Ellipse>')
    return (f'        <Ellipse x="{f(cx-rx)}" y="{f(cy-ry)}" width="{f(2*rx)}" '
            f'height="{f(2*ry)}"><Fill color="{color}" /></Ellipse>')


def chart():
    p = ['      <PartDraw x="0" y="0" width="450" height="450">']
    # indigo depth: layered washes, lighter toward upper right
    for i in range(16):
        t = i / 15
        r = 330 - 215 * t
        p.append(ellipse(255 - 30 * t, 195 + 30 * t, r, r,
                         argb(16 + 26 * t, (14, 26, 62))))
    # graticule
    for k in range(-4, 5):
        off = k * 56
        a = 52 if k == 0 else 30
        p.append(f'        <Line startX="{225+off}" startY="-10" endX="{225+off}" endY="460">'
                 f'<Stroke color="{argb(a, (150,175,220))}" thickness="1" /></Line>')
        p.append(f'        <Line startX="-10" startY="{225+off}" endX="460" endY="{225+off}">'
                 f'<Stroke color="{argb(a, (150,175,220))}" thickness="1" /></Line>')
    for rr in (74, 148, 222):
        p.append(ellipse(225, 225, rr, rr, argb(30, (150, 175, 220)), stroke="1"))
    # rim + ticks
    p.append(ellipse(225, 225, 222, 222, argb(150, (232, 226, 205)), stroke="1.2"))
    p.append(ellipse(225, 225, 216, 216, argb(55, (232, 226, 205)), stroke="1"))
    for m in range(60):
        a = math.radians(m * 6)
        big = m % 5 == 0
        r0 = 225 - (13 if big else 8)
        p.append(f'        <Line startX="{f(225+r0*math.sin(a))}" startY="{f(225-r0*math.cos(a))}" '
                 f'endX="{f(225+221*math.sin(a))}" endY="{f(225-221*math.cos(a))}">'
                 f'<Stroke color="{argb(130 if big else 70, (232,226,205))}" thickness="1.2" /></Line>')
    p.append("      </PartDraw>")
    return group("chart", 105, "\n".join(p))


def haze():
    p = ['      <Group x="0" y="0" width="450" height="450" name="haze-fade">',
         f'        <Transform target="alpha" value="(clamp(1 - {PHI} / 3600, 0, 1) * 235)" />',
         '        <PartDraw x="0" y="0" width="450" height="450">']
    for (x, y, rad, _d, _s) in REFUGES:
        for i in range(10):
            t = i / 9
            r = rad * 1.9 * (1 - 0.82 * t)
            p.append(ellipse(x, y, r, r * 0.94,
                             argb(7 + 20 * t ** 1.6, (255, 150 + round(50 * t), 45))))
    p += ["        </PartDraw>", "      </Group>"]
    return group("haze", 0, "\n".join(p))


def veil():
    inner = "\n".join([
        '      <PartDraw x="0" y="0" width="450" height="450">',
        f'        <Transform target="alpha" value="({PHI} / 4320 * 105)" />',
        '        <Ellipse x="-20" y="-20" width="490" height="490">'
        '<Fill color="#FF02040F" /></Ellipse>',
        "      </PartDraw>"])
    return group("searched-dark", 0, inner)


def lanes():
    # Diagonal searched stripes precomputed in dial coords (direction
    # 32 deg, like the sample); each reveals as the sweep passes it.
    parts = []
    n = 38
    a = math.radians(32)
    dx, dy = math.cos(a), math.sin(a)
    nx, ny = -math.sin(a), math.cos(a)
    for i in range(n):
        d = -314 + i * 17
        cx, cy = 225 + nx * d, 225 + ny * d
        th = i / n * 4320 * 0.97
        x0, y0 = cx - dx * 390, cy - dy * 390
        x1, y1 = cx + dx * 390, cy + dy * 390
        parts += [
            '      <PartDraw x="0" y="0" width="450" height="450">',
            f'        <Transform target="alpha" value="(clamp(({PHI} - {f(th)}) / 200, 0, 1) * 255)" />',
            f'        <Line startX="{f(x0)}" startY="{f(y0)}" endX="{f(x1)}" endY="{f(y1)}">'
            '<Stroke color="#402E4A75" thickness="7" /></Line>',
            "      </PartDraw>"]
    return group("searched-lanes", 70, "\n".join(parts))


def refuge_art(x, y, rad, seed):
    """Vector refuge: layered amber glow, dense contour ellipse rings
    tightening to a white-hot core, centres wandering for organic feel."""
    p = ['        <PartDraw x="0" y="0" width="450" height="450">']
    for i in range(15):  # glow
        t = i / 14
        r = rad * (1 - 0.9 * t)
        p.append(ellipse(x, y, r, r * 0.94,
                         argb(5 + 42 * t ** 2.0,
                              (255, 125 + round(85 * t), 30 + round(90 * t ** 3)))))
    rings = 27
    for i in range(rings):  # contours, log-spaced toward core
        t = i / (rings - 1)
        r = rad * 0.98 * (0.045 ** t) ** 0.62
        jx = 6.5 * math.sin(seed + i * 1.7) * (r / rad)
        jy = 6.5 * math.cos(seed * 2 + i * 1.3) * (r / rad)
        a = 30 + 125 * math.sin(math.pi * min(1, t * 1.15)) ** 0.7
        p.append(ellipse(x + jx, y + jy, r, r * (0.86 + 0.13 * math.sin(seed + i * 0.9)),
                         argb(a, (255, 140 + round(95 * t), 35 + round(120 * t ** 2.5))),
                         stroke="1.15"))
    for i in range(7):  # core
        t = i / 6
        r = rad * 0.16 * (1 - 0.85 * t)
        p.append(ellipse(x, y, r, r * 0.94,
                         argb(60 + 195 * t, (255, 215 + round(40 * t), 150 + round(105 * t)))))
    p.append("        </PartDraw>")
    return "\n".join(p)


def refuge(i, x, y, rad, death, sprite):
    alive = "1" if death is None else f"clamp(({death} - {PHI}) / 260, 0, 1)"
    layers = []
    for scale, alpha in ((1.52, f"({alive} * (150 - 95 * {PHI} / 4320))"),
                         (1.06, f"({alive} * (20 + 235 * {PHI} / 4320))")):
        layers += [
            f'      <Group x="0" y="0" width="450" height="450" name="refuge-{i}-{scale}">',
            f'        <Transform target="alpha" value="{alpha}" />',
            refuge_art(x, y, rad * scale, seed=i * 2.39 + scale),
            "      </Group>"]
    return group(f"refuge-{i}", 150, "\n".join(layers))


def ivory_lane():
    parts = []
    segs = 26
    for h in range(12):
        x, y, rad, _, _ = REFUGES[LANE_TARGET[h]]
        a = math.radians(LANE_HEADING[h])
        ux, uy = math.cos(a), math.sin(a)
        sx, sy = x - ux * (rad + 58), y - uy * (rad + 58)
        ex, ey = x - ux * 5, y - uy * 5
        match = f"clamp(1 - abs({H12} - {h}), 0, 1)"
        for i in range(segs):
            t0, t1 = i / segs, (i + 1.15) / segs
            gate = 60 * ((i + 0.5) / segs) ** 2
            alpha = (f"({match} * clamp(([MINUTE_SECOND] - {f(gate)}) / 1.4, 0, 1) * 255)")
            x0, y0 = sx + (ex - sx) * t0, sy + (ey - sy) * t0
            x1, y1 = sx + (ex - sx) * t1, sy + (ey - sy) * t1
            parts += [
                '      <PartDraw x="0" y="0" width="450" height="450">',
                f'        <Transform target="alpha" value="{alpha}" />',
                f'        <Line startX="{f(x0)}" startY="{f(y0)}" endX="{f(x1)}" endY="{f(y1)}">'
                '<Stroke color="#59FFF3D6" thickness="8" /></Line>',
                f'        <Line startX="{f(x0)}" startY="{f(y0)}" endX="{f(x1)}" endY="{f(y1)}">'
                '<Stroke color="#F5FFF8E8" thickness="3.1" /></Line>',
                "      </PartDraw>"]
    return group("ivory-lane", 0, "\n".join(parts))


def build():
    parts = [
        '<?xml version="1.0" encoding="utf-8"?>',
        "<!-- Generated by faces/absence/generate_xml.py. Edit the generator, then regenerate. -->",
        '<WatchFace width="450" height="450" clipShape="CIRCLE">',
        '  <Metadata key="CLOCK_TYPE" value="ANALOG" />',
        '  <Metadata key="PREVIEW_TIME" value="10:09:00" />',
        f'  <Scene backgroundColor="{BG}">',
        chart(),
        haze(),
        veil(),
        lanes(),
    ]
    parts += [refuge(i, *r) for i, r in enumerate(REFUGES)]
    parts += [ivory_lane(), "  </Scene>", "</WatchFace>", ""]
    return "\n".join(parts)


if __name__ == "__main__":
    with open(os.path.join(HERE, "watchface.xml"), "w") as fh:
        fh.write(build())
    print("watchface.xml written")
