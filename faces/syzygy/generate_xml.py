#!/usr/bin/env python3
"""Authoring helper for faces/syzygy/watchface.xml.

Syzygy is two luminous discs orbiting the dial centre: the amber disc's
centre sits at the hour position, the teal disc's centre at the minute
position. Each disc rides in a full-dial Group whose angle transform is
its hand angle, with the disc parked one orbit radius above centre, so
the group's rotation carries the disc centre around the dial exactly
like a hand, except the hand is a disc.

WFF v4 has no gradient fill, so each disc is built from nested ellipses
whose per-layer alphas are solved so the composite follows a target
profile: nearly opaque with a defined edge (82% at the rim, 98% at the
core), deep-coloured at the rim and bright at the core -- a lit sphere,
not a feathered ghost. Two slightly larger hot ellipses behind
each disc peek out as its glowing rim. The face is asset-free; this XML is all of it.

The lens glow rides a third group rotated to the bisector of the two
hand angles, parked at a fixed offset of 66 (the true midpoint offset is
80 * cos(delta/2); the glow is 100 units in radius and hot only near the
middle, so the offset error never shows). Its alpha is mostly constant
(185 of 255) with a closeness bonus on top -- closeness = (1 +
cos(delta)) / 2, which is cos^2(delta/2) -- because in the concept the
lens burns bright even at wide separations; convergence only adds the
last flare. A
second, wider and fainter gold halo in the same group gives the light
spill around the lens.

    python3 faces/syzygy/generate_xml.py
"""
from __future__ import annotations

import math
from pathlib import Path

OUT = Path(__file__).with_name("watchface.xml")

BG = "#07080a"
BONE = "#e8e2d4"

CENTRE = 225
ORBIT = 80
DISC_R_H = 124                      # hour disc: the larger body
DISC_R_M = 102                      # minute disc: the smaller body
LAYERS = 110

GLOW_R = 100
GLOW_LAYERS = 48
GLOW_PARK = 40
HALO_R = 195
HALO_LAYERS = 16

HOUR_ANGLE = "(([HOUR_0_23] % 12) * 30 + [MINUTE] * 0.5)"
MINUTE_ANGLE = "([MINUTE_SECOND] * 6)"
# Bisector via the signed smallest difference: (h + m) / 2 points the
# wrong way whenever the two angles straddle 0 degrees (e.g. 10:10,
# hour 305, minute 60: the naive mean is 182.5, the true bisector 2.5).
SIGNED_DELTA = f"((({MINUTE_ANGLE} - {HOUR_ANGLE}) + 540) % 360 - 180)"
BISECTOR = f"({HOUR_ANGLE} + {SIGNED_DELTA} / 2)"
DELTA_RAD = f"(({MINUTE_ANGLE} - {HOUR_ANGLE}) * 0.0174532925)"
CLOSENESS = f"((1 + cos({DELTA_RAD})) / 2)"
GLOW_ALPHA = f"205 + pow(clamp({CLOSENESS}, 0, 1), 1.6) * 50"


def f(v: float) -> str:
    return f"{v:.2f}".rstrip("0").rstrip(".")


def argb(alpha: int, rgb: tuple[int, int, int]) -> str:
    return f"#{alpha:02X}{rgb[0]:02X}{rgb[1]:02X}{rgb[2]:02X}"


def lerp3(a: tuple[int, int, int], b: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def layered_disc(cx: float, cy: float, radius: float, layers: int,
                 profile, deep: tuple[int, int, int],
                 bright: tuple[int, int, int], color_exp: float = 1.0) -> list[str]:
    """Nested ellipses, largest first, with per-layer alphas solved so the
    composite alpha at each layer's edge matches profile(radius fraction).
    From layer 1 on, centres and radii carry a whisper of deterministic
    jitter: perfectly concentric steps ring visibly (moiré), jittered ones
    melt into grain, the way the concept image is grained."""
    out = []
    transparency = 1.0
    for i in range(layers):
        frac = 1 - i / layers                    # 1.0 rim -> ~0 core
        target = profile(frac)
        a = 1 - (1 - target) / transparency if transparency > 0 else 1.0
        a = min(max(a, 0.004), 1.0)
        transparency *= (1 - a)
        r = radius * frac
        jx = jy = 0.0
        if i > 0:
            r *= 1 + 0.005 * math.sin(i * 78.233)
            jx = 1.1 * math.sin(i * 12.9898)
            jy = 1.1 * math.cos(i * 78.233)
        color = argb(round(a * 255), lerp3(deep, bright, (1 - frac) ** color_exp))
        out.append(
            f'          <Ellipse x="{f(cx + jx - r)}" y="{f(cy + jy - r)}" width="{f(2 * r)}" height="{f(2 * r)}">'
            f'<Fill color="{color}" /></Ellipse>')
    return out


def disc_profile(t: float) -> float:
    return 0.62 + 0.35 * (1 - t) ** 1.4


def glow_profile(t: float) -> float:
    return 0.07 + 0.91 * (1 - t) ** 2.2


def halo_profile(t: float) -> float:
    return 0.26 * (1 - t) ** 2


def nucleus_profile(t: float) -> float:
    return 0.15 + 0.80 * (1 - t) ** 1.5


def disc_group(angle: str, name: str, radius: int, deep, bright,
               nucleus_deep, nucleus_bright, nucleus_r: int) -> str:
    cy = CENTRE - ORBIT
    return "\n".join([
        f'      <Group x="0" y="0" width="450" height="450" name="{name}">',
        f'        <Transform target="angle" value="{angle}" />',
        '        <PartDraw x="0" y="0" width="450" height="450">',
        *layered_disc(CENTRE, cy, radius, LAYERS, disc_profile, deep, bright, color_exp=0.75),
        # A small soft nucleus at the exact centre: the point you read.
        *layered_disc(CENTRE, cy, nucleus_r, 8, nucleus_profile,
                      nucleus_deep, nucleus_bright),
        '        </PartDraw>',
        '      </Group>'])


def glow_group() -> str:
    # Bisector group, glow parked at a fixed offset of 40. The true
    # midpoint offset is 80 * cos(delta/2): 80 at convergence (where the
    # hot core, radius ~55 of 105, still covers the disc centre from 40
    # short), 57 at a 90-degree split (17 off), 0 at opposition (40 past
    # centre, but the lens straddles the centre and stays inside the hot
    # core). x/y attribute expressions would give the exact midpoint,
    # but wff-web does not evaluate them (probed 2026-11-27: the part
    # lands at 0,0), so the park is the honest approximation.
    cy = CENTRE - GLOW_PARK
    return "\n".join([
        '      <Group x="0" y="0" width="450" height="450" name="lens-glow">',
        f'        <Transform target="angle" value="{BISECTOR}" />',
        '        <PartDraw x="0" y="0" width="450" height="450">',
        f'          <Transform target="alpha" value="{GLOW_ALPHA}" />',
        *layered_disc(CENTRE, cy, GLOW_R, GLOW_LAYERS, glow_profile,
                      (255, 170, 54), (255, 246, 220), color_exp=0.5),
        '        </PartDraw>',
        '      </Group>'])


def ring_group(angle: str, name: str, radius: int) -> str:
    cy = CENTRE - ORBIT
    return "\n".join([
        f'      <Group x="0" y="0" width="450" height="450" name="{name}">',
        f'        <Transform target="angle" value="{angle}" />',
        '        <PartDraw x="0" y="0" width="450" height="450">',
        f'          <Ellipse x="{CENTRE - radius}" y="{cy - radius}" width="{2 * radius}" height="{2 * radius}">',
        f'            <Stroke color="{BONE}" thickness="2" />',
        '          </Ellipse>',
        '        </PartDraw>',
        '      </Group>'])


def orbit_frame() -> str:
    """The dial's only furniture: a hairline ring on the orbit the disc
    centres travel, with a faint star at each hour. The centres ride the
    ring, so position reads against it at a glance."""
    parts = [
        '      <Group x="0" y="0" width="450" height="450" name="orbit-frame">',
        '        <Variant mode="AMBIENT" target="alpha" value="110" />',
        '        <PartDraw x="0" y="0" width="450" height="450">',
        f'          <Ellipse x="{CENTRE - ORBIT}" y="{CENTRE - ORBIT}" width="{2 * ORBIT}" height="{2 * ORBIT}">',
        '            <Stroke color="#30E8E2D4" thickness="2" />',
        '          </Ellipse>']
    for k in range(12):
        a = math.radians(30 * k)
        cx = CENTRE + ORBIT * math.sin(a)
        cy = CENTRE - ORBIT * math.cos(a)
        cardinal = k % 3 == 0
        r = 3.4 if cardinal else 2.2
        color = "#8CE8E2D4" if cardinal else "#59E8E2D4"
        parts.append(
            f'          <Ellipse x="{f(cx - r)}" y="{f(cy - r)}" width="{f(2 * r)}" height="{f(2 * r)}">'
            f'<Fill color="{color}" /></Ellipse>')
    parts += ['        </PartDraw>', '      </Group>']
    return "\n".join(parts)

def build() -> str:
    parts = [
        '<?xml version="1.0" encoding="utf-8"?>',
        '<!-- Generated by faces/syzygy/generate_xml.py. Edit the generator, then regenerate. -->',
        '<WatchFace width="450" height="450" clipShape="CIRCLE">',
        '  <Metadata key="CLOCK_TYPE" value="ANALOG" />',
        '  <Metadata key="PREVIEW_TIME" value="10:22:00" />',
        f'  <Scene backgroundColor="{BG}">',
        '    <!-- The two discs and their lens; all of it hides in ambient -->',
        '    <Group x="0" y="0" width="450" height="450" name="discs">',
        '      <Variant mode="AMBIENT" target="alpha" value="0" />',
        disc_group(MINUTE_ANGLE, "minute-disc", DISC_R_M, (32, 150, 132), (128, 232, 208),
                   (170, 245, 228), (240, 255, 250), 13),
        disc_group(HOUR_ANGLE, "hour-disc", DISC_R_H, (232, 118, 36), (255, 186, 88),
                   (255, 214, 150), (255, 246, 224), 17),
        glow_group(),
        '    </Group>',
        '    <!-- Ambient: only the two disc outlines, as faint bone rings -->',
        '    <Group x="0" y="0" width="450" height="450" name="ambient-rings" alpha="0">',
        '      <Variant mode="AMBIENT" target="alpha" value="150" />',
        ring_group(MINUTE_ANGLE, "minute-ring", DISC_R_M),
        ring_group(HOUR_ANGLE, "hour-ring", DISC_R_H),
        '    </Group>',
        orbit_frame(),
        '  </Scene>',
        '</WatchFace>',
    ]
    return "\n".join(parts) + "\n"


if __name__ == "__main__":
    OUT.write_text(build())
    print(f"wrote {OUT}")
