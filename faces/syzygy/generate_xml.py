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
not a feathered ghost. Two stroked ellipses per disc add the glowing rim
the concept image has. The face is asset-free; this XML is all of it.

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

from pathlib import Path

OUT = Path(__file__).with_name("watchface.xml")

BG = "#07080a"
BONE = "#e8e2d4"

CENTRE = 225
ORBIT = 80
DISC_R = 116
LAYERS = 110

GLOW_R = 100
GLOW_LAYERS = 48
GLOW_PARK = 66
HALO_R = 195
HALO_LAYERS = 16

HOUR_ANGLE = "(([HOUR_0_23] % 12) * 30 + [MINUTE] * 0.5)"
MINUTE_ANGLE = "([MINUTE_SECOND] * 6)"
BISECTOR = f"(({HOUR_ANGLE} + {MINUTE_ANGLE}) / 2)"
DELTA_RAD = f"(({MINUTE_ANGLE} - {HOUR_ANGLE}) * 0.0174532925)"
CLOSENESS = f"((1 + cos({DELTA_RAD})) / 2)"
GLOW_ALPHA = f"185 + pow(clamp({CLOSENESS}, 0, 1), 1.6) * 65"


def f(v: float) -> str:
    return f"{v:.2f}".rstrip("0").rstrip(".")


def argb(alpha: int, rgb: tuple[int, int, int]) -> str:
    return f"#{alpha:02X}{rgb[0]:02X}{rgb[1]:02X}{rgb[2]:02X}"


def lerp3(a: tuple[int, int, int], b: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def layered_disc(cx: float, cy: float, radius: float, layers: int,
                 profile, deep: tuple[int, int, int],
                 bright: tuple[int, int, int]) -> list[str]:
    """Nested ellipses, largest first, with per-layer alphas solved so the
    composite alpha at each layer's edge matches profile(radius fraction)."""
    out = []
    transparency = 1.0
    for i in range(layers):
        frac = 1 - i / layers                    # 1.0 rim -> ~0 core
        target = profile(frac)
        a = 1 - (1 - target) / transparency if transparency > 0 else 1.0
        a = min(max(a, 0.004), 1.0)
        transparency *= (1 - a)
        r = radius * frac
        color = argb(round(a * 255), lerp3(deep, bright, 1 - frac))
        out.append(
            f'          <Ellipse x="{f(cx - r)}" y="{f(cy - r)}" width="{f(2 * r)}" height="{f(2 * r)}">'
            f'<Fill color="{color}" /></Ellipse>')
    return out


def disc_profile(t: float) -> float:
    return 0.82 + 0.16 * (1 - t) ** 1.5


def glow_profile(t: float) -> float:
    return 0.25 + 0.73 * (1 - t) ** 1.6


def halo_profile(t: float) -> float:
    return 0.26 * (1 - t) ** 2


def disc_group(angle: str, name: str, deep, bright, rim, halo) -> str:
    cy = CENTRE - ORBIT
    return "\n".join([
        f'      <Group x="0" y="0" width="450" height="450" name="{name}">',
        f'        <Transform target="angle" value="{angle}" />',
        '        <PartDraw x="0" y="0" width="450" height="450">',
        *layered_disc(CENTRE, cy, DISC_R, LAYERS, disc_profile, deep, bright),
        '        </PartDraw>',
        '        <PartDraw x="0" y="0" width="450" height="450">',
        f'          <Ellipse x="{f(CENTRE - DISC_R - 3)}" y="{f(cy - DISC_R - 3)}" width="{f(2 * (DISC_R + 3))}" height="{f(2 * (DISC_R + 3))}">',
        f'            <Stroke color="{halo}" thickness="12" />',
        '          </Ellipse>',
        f'          <Ellipse x="{f(CENTRE - DISC_R + 1)}" y="{f(cy - DISC_R + 1)}" width="{f(2 * (DISC_R - 1))}" height="{f(2 * (DISC_R - 1))}">',
        f'            <Stroke color="{rim}" thickness="5" />',
        '          </Ellipse>',
        '        </PartDraw>',
        '      </Group>'])


def glow_group() -> str:
    cy = CENTRE - GLOW_PARK
    return "\n".join([
        '      <Group x="0" y="0" width="450" height="450" name="lens-glow">',
        f'        <Transform target="angle" value="{BISECTOR}" />',
        '        <PartDraw x="0" y="0" width="450" height="450">',
        f'          <Transform target="alpha" value="{GLOW_ALPHA}" />',
        *layered_disc(CENTRE, cy, HALO_R, HALO_LAYERS, halo_profile,
                      (255, 170, 60), (255, 190, 96)),
        '        </PartDraw>',
        '        <PartDraw x="0" y="0" width="450" height="450">',
        f'          <Transform target="alpha" value="{GLOW_ALPHA}" />',
        *layered_disc(CENTRE, cy, GLOW_R, GLOW_LAYERS, glow_profile,
                      (255, 170, 54), (255, 246, 220)),
        '        </PartDraw>',
        '      </Group>'])


def ring_group(angle: str, name: str) -> str:
    cy = CENTRE - ORBIT
    return "\n".join([
        f'      <Group x="0" y="0" width="450" height="450" name="{name}">',
        f'        <Transform target="angle" value="{angle}" />',
        '        <PartDraw x="0" y="0" width="450" height="450">',
        f'          <Ellipse x="{CENTRE - DISC_R}" y="{cy - DISC_R}" width="{2 * DISC_R}" height="{2 * DISC_R}">',
        f'            <Stroke color="{BONE}" thickness="2" />',
        '          </Ellipse>',
        '        </PartDraw>',
        '      </Group>'])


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
        disc_group(MINUTE_ANGLE, "minute-disc", (26, 138, 122), (128, 232, 208),
                   "#D1F7EC", "#5957C9B4"),
        disc_group(HOUR_ANGLE, "hour-disc", (222, 106, 28), (255, 182, 84),
                   "#FFE3B0", "#59FFB35C"),
        glow_group(),
        '    </Group>',
        '    <!-- Ambient: only the two disc outlines, as faint bone rings -->',
        '    <Group x="0" y="0" width="450" height="450" name="ambient-rings" alpha="0">',
        '      <Variant mode="AMBIENT" target="alpha" value="150" />',
        ring_group(MINUTE_ANGLE, "minute-ring"),
        ring_group(HOUR_ANGLE, "hour-ring"),
        '    </Group>',
        '  </Scene>',
        '</WatchFace>',
    ]
    return "\n".join(parts) + "\n"


if __name__ == "__main__":
    OUT.write_text(build())
    print(f"wrote {OUT}")
