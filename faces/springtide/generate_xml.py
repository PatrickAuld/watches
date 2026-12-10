#!/usr/bin/env python3
"""Authoring helper for faces/springtide/watchface.xml.

Springtide is the sea surface at night with two wave trains crossing it.
Both are rotating spiral waves around the dial centre, the way a real
tide rotates around an amphidromic point:

  swell   gold, long wavelength, one turn every 12 hours, winds clockwise
          inward from the rim
  ripple  silver, short wavelength, one turn every hour, winds
          counter-clockwise inward from the rim

Each train has a single crest (angular mode 1), so its crest meets the
fixed rim at exactly one point: that point is the reading. Phase is set
so the crest touches the rim at the hand angle, i.e. a point at depth
u = R - r below the rim is on the swell crest when its angle is

    theta = H + u * 360 / LAMBDA_S          (degrees, clockwise from 12)

and on the ripple crest when

    theta = M - u * 360 / LAMBDA_R.

Opposite chirality means the two crests always cross. Setting the two
equal gives the crossings in closed form: with D = (M - H) mod 360,

    u_j = (D + 360 j) / K,   K = 360 / LAMBDA_S + 360 / LAMBDA_R
    theta_j = H + u_j * 360 / LAMBDA_S

-- exactly one crossing per j, a ladder of radii that slides inward as
the minute crest laps the hour crest. Each crossing gets a diamond flare
positioned by x/y Transforms, so the flares sit precisely where the
drawn crests meet. At 12:00, D = 0 and the first flare sits on the rim.

The flares breathe with the moon: brightness and size follow the
spring-neap cycle, cos(2 pi * age / 14.765 days), with the moon's age
counted from the new moon of 2000-01-06 18:14 UTC. Spring tides (new
and full moon) flare widest; neaps are quiet. The swell itself also
swells a little at springs. Because 14.77 days does not divide 12 hours,
the face never repeats exactly.

The crests are polylines of short segments, and their glow is a stack of
parallel thin spirals offset in depth with a Gaussian alpha profile. The
generator rasterizes these fixed layers once. WFF rotates the resulting
images and drives the swell brightness and flares from the current time.

    python3 -m pip install CairoSVG
    python3 faces/springtide/generate_xml.py
"""
from __future__ import annotations

import math
from pathlib import Path

from cairosvg import svg2png

OUT = Path(__file__).with_name("watchface.xml")
ASSETS = OUT.parent / "assets"

C = 225                 # dial centre
R = 196                 # wave rim: where crests meet the dial's edge
R_MIN = 12              # crests fade out before the centre
LAMBDA_S = 140.0        # swell wavelength, px per turn (1.4 turns across)
LAMBDA_R = 44.0         # ripple wavelength, px per turn (4.5 turns across)
K = 360 / LAMBDA_S + 360 / LAMBDA_R   # degrees of relative phase per px of depth
FLARES = 7              # R * K / 360 = 5.85 crossings at most, plus one spare

TICK_IN, TICK_OUT, RIM = 203, 212, 216

SEA_EDGE = (2, 5, 12)
SEA_CORE = (8, 22, 44)
GOLD_CORE = (255, 232, 170)
GOLD_GLOW = (224, 164, 64)
SILVER_CORE = (238, 244, 255)
SILVER_GLOW = (150, 176, 214)
BONE = (196, 208, 228)

HOUR = "(([HOUR_0_23] % 12) * 30 + [MINUTE_SECOND] * 0.5)"
MINUTE = "([MINUTE_SECOND] * 6)"
DELTA = f"(({MINUTE} - {HOUR} + 720) % 360)"
# Spring-neap factor 0..1: 1 at new and full moon, 0 at the quarters.
MOON_AGE = "(([SECONDS_SINCE_EPOCH] - 947182440) / 86400)"
SPRING = f"(0.5 + 0.5 * cos({MOON_AGE} * 0.425540))"   # 2 pi / 14.7653


def f(v: float) -> str:
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return "0" if s == "-0" else s


def argb(alpha: float, rgb) -> str:
    a = max(0, min(255, round(alpha * 255)))
    return f"#{a:02X}{rgb[0]:02X}{rgb[1]:02X}{rgb[2]:02X}"


def lerp3(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def polar(r: float, deg: float) -> tuple[float, float]:
    a = math.radians(deg)
    return C + r * math.sin(a), C - r * math.cos(a)


# --------------------------------------------------------------------------
# Spiral crests

def spiral_points(wavelength: float, sign: int, offset: float, step: float = 4.0):
    """Points along one crest, from the rim inward, in the group's own
    frame (crest meets the rim at angle 0). offset shifts depth (px)."""
    pts = []
    u = max(0.0, offset)
    end = R - R_MIN
    while u <= end:
        r = R - u
        theta = sign * (u - offset) * 360 / wavelength
        pts.append((r, theta))
        dtheta_du = 2 * math.pi * r / wavelength       # arc px per px depth
        u += step / math.sqrt(1 + dtheta_du * dtheta_du)
    return pts


def depth_fade(r: float) -> float:
    """Crests carry more moonlight out at the rim than at the centre."""
    t = max(0.0, (r - R_MIN) / (R - R_MIN))
    return (0.30 + 0.70 * t ** 0.7) * min(1.0, (r - R_MIN) / 18)


def sea_rgb(r: float):
    """The sea's colour at radius r, matching sea() below."""
    t = min(1.0, max(0.0, (225 - r) / (225 - 30)))
    return lerp3(SEA_EDGE, SEA_CORE, t ** 1.3)


def spiral_lines(wavelength, sign, offset, thickness, alpha, rgb_out, rgb_in,
                 step=4.0, cap="BUTT", opaque=False, bg=None) -> list[str]:
    """One crest polyline. opaque=True pre-blends the colour against the
    sea instead of using alpha, so round caps can overlap at the joints
    without beading."""
    pts = spiral_points(wavelength, sign, offset, step)
    out = []
    for (r0, t0), (r1, t1) in zip(pts, pts[1:]):
        rm = (r0 + r1) / 2
        a = alpha * depth_fade(rm)
        if a < 0.012:
            continue
        x0, y0 = polar(r0, t0)
        x1, y1 = polar(r1, t1)
        rgb = lerp3(rgb_in, rgb_out, (rm - R_MIN) / (R - R_MIN))
        color = argb(1, lerp3(bg or sea_rgb(rm), rgb, a)) if opaque else argb(a, rgb)
        out.append(
            f'<line x1="{f(x0)}" y1="{f(y0)}" x2="{f(x1)}" y2="{f(y1)}" '
            f'stroke="#{color[3:]}" stroke-opacity="{int(color[1:3], 16) / 255}" '
            f'stroke-width="{f(thickness)}" stroke-linecap="{cap.lower()}" />')
    return out


def wave_image(resource, segments, ambient, swell_alpha=None):
    svg = '<svg xmlns="http://www.w3.org/2000/svg" width="450" height="450">'
    svg2png(bytestring=(svg + ''.join(segments) + '</svg>').encode(),
            write_to=str(ASSETS / f'{resource}.png'))
    lines = [f'      <PartImage x="0" y="0" width="450" height="450" alpha="{0 if ambient else 255}">']
    if swell_alpha:
        lines.append(f'        <Transform target="alpha" value="{swell_alpha}" />')
    lines += [f'        <Variant mode="AMBIENT" target="alpha" value="{255 if ambient else 0}" />',
              f'        <Image resource="{resource}" />',
              '      </PartImage>']
    return lines


def wave_group(name, angle, wavelength, sign, glow_spacing, glow_lead, glow_trail,
               glow_peak, glow_rgb, core_layers, core_rgb_out, core_rgb_in,
               bead_r, bead_rgb, swell_alpha=None, trail_dir=+1) -> str:
    """glow_lead / glow_trail are the Gaussian widths (px of depth) of the
    wave's steep leading face and long trailing back; trail_dir says which
    way (deeper +1, shallower -1) is behind the crest as it travels."""
    glow = []
    n_lead = int(glow_lead * 2.5 / glow_spacing)
    n_trail = int(glow_trail * 2.5 / glow_spacing)
    for k in range(-n_lead, n_trail + 1):
        if k == 0:
            continue
        sigma = glow_trail if k > 0 else glow_lead
        off = k * glow_spacing
        a = glow_peak * math.exp(-0.5 * (off / sigma) ** 2)
        glow += spiral_lines(wavelength, sign, off * trail_dir, glow_spacing * 1.02, a,
                             glow_rgb, lerp3(glow_rgb, SEA_CORE, 0.35), step=8.0)
    core = []
    for thick, a, cap in core_layers:
        core += spiral_lines(wavelength, sign, 0, thick, a, core_rgb_out, core_rgb_in,
                             step=5.0, cap=cap, opaque=a >= 0.5)
    # Ambient keeps only the crest, pre-dimmed against black: alpha on a
    # group would bead where the round caps overlap.
    ambient = spiral_lines(wavelength, sign, 0, core_layers[-1][0] * 0.8, 0.55,
                           core_rgb_out, core_rgb_in, step=5.0, cap="ROUND",
                           opaque=True, bg=(0, 0, 0))
    bx, by = polar(R, 0)
    bead = []
    for rr, a in ((bead_r * 2.6, 0.10), (bead_r * 1.7, 0.22), (bead_r, 0.95)):
        bead.append(f'          <Ellipse x="{f(bx - rr)}" y="{f(by - rr)}" width="{f(2 * rr)}" height="{f(2 * rr)}">'
                    f'<Fill color="{argb(a, bead_rgb)}" /></Ellipse>')
    core_r = bead_r * 0.45
    bead.append(f'          <Ellipse x="{f(bx - core_r)}" y="{f(by - core_r)}" width="{f(2 * core_r)}" height="{f(2 * core_r)}">'
                f'<Fill color="#FFFFFFFF" /></Ellipse>')
    lines = [
        f'    <Group x="0" y="0" width="450" height="450" name="{name}">',
        f'      <Transform target="angle" value="{angle}" />',
        *wave_image(f'{name}_glow', glow, ambient=False, swell_alpha=swell_alpha),
        *wave_image(f'{name}_crest', core, ambient=False),
        *wave_image(f'{name}_ambient', ambient, ambient=True),
        f'      <PartDraw x="0" y="0" width="450" height="450" name="{name}-breaker">',
        '        <Variant mode="AMBIENT" target="alpha" value="170" />',
        *bead,
        '      </PartDraw>',
        '    </Group>',
    ]
    return "\n".join(lines)


# --------------------------------------------------------------------------
# Sea, rim, flares

def sea() -> str:
    out = ['    <PartDraw x="0" y="0" width="450" height="450" name="sea">',
           '      <Variant mode="AMBIENT" target="alpha" value="0" />']
    n = 36
    for i in range(n):
        t = i / (n - 1)
        r = 225 * (1 - t) + 30 * t
        rgb = lerp3(SEA_EDGE, SEA_CORE, t ** 1.3)
        out.append(f'      <Ellipse x="{f(C - r)}" y="{f(C - r)}" width="{f(2 * r)}" height="{f(2 * r)}">'
                   f'<Fill color="{argb(1, rgb)}" /></Ellipse>')
    # A faint scatter of moonlit glints on the water, deterministic.
    for k in range(70):
        r = 30 + 170 * math.sqrt((math.sin(k * 12.9898) * 43758.5453) % 1)
        a = (math.sin(k * 78.233) * 24634.6345) % 1 * 360
        x, y = polar(r, a)
        w = 1.2 + 2.2 * ((math.sin(k * 3.7) * 9123.1) % 1)
        al = 0.10 + 0.16 * ((math.sin(k * 5.1) * 3711.7) % 1)
        out.append(f'      <Line startX="{f(x - w)}" startY="{f(y)}" endX="{f(x + w)}" endY="{f(y)}">'
                   f'<Stroke color="{argb(al, BONE)}" thickness="0.9" cap="ROUND" /></Line>')
    out.append('    </PartDraw>')
    return "\n".join(out)


def rim() -> str:
    out = ['    <PartDraw x="0" y="0" width="450" height="450" name="rim">',
           '      <Variant mode="AMBIENT" target="alpha" value="150" />',
           f'      <Ellipse x="{C - RIM}" y="{C - RIM}" width="{2 * RIM}" height="{2 * RIM}">'
           f'<Stroke color="{argb(0.30, BONE)}" thickness="1" /></Ellipse>',
           f'      <Ellipse x="{C - R}" y="{C - R}" width="{2 * R}" height="{2 * R}">'
           f'<Stroke color="{argb(0.07, BONE)}" thickness="1" /></Ellipse>']
    for k in range(60):
        deg = k * 6
        if k % 5 == 0:
            r0, a, th = TICK_IN - 5, 0.70, 2.0
            if k == 0:
                th, a = 3.0, 0.95
        else:
            r0, a, th = TICK_IN + 3, 0.32, 1.0
        x0, y0 = polar(r0, deg)
        x1, y1 = polar(TICK_OUT, deg)
        out.append(f'      <Line startX="{f(x0)}" startY="{f(y0)}" endX="{f(x1)}" endY="{f(y1)}">'
                   f'<Stroke color="{argb(a, BONE)}" thickness="{th}" cap="ROUND" /></Line>')
    out.append('    </PartDraw>')
    return "\n".join(out)


def flare_shape() -> list[str]:
    """A diamond flare in a 60x60 box: layered 45-degree squares (the
    diamond), a long thin four-point glint, and a white-hot core."""
    out = ['        <Group x="0" y="0" width="60" height="60" angle="45" name="diamond">',
           '          <PartDraw x="0" y="0" width="60" height="60">']
    for half, a, rgb in ((15, 0.10, GOLD_GLOW), (10.5, 0.20, GOLD_CORE),
                         (6.5, 0.45, SILVER_CORE), (3.6, 0.85, (255, 255, 255))):
        out.append(f'            <Rectangle x="{f(30 - half)}" y="{f(30 - half)}" width="{f(2 * half)}" height="{f(2 * half)}">'
                   f'<Fill color="{argb(a, rgb)}" /></Rectangle>')
    out += ['          </PartDraw>', '        </Group>',
            '        <PartDraw x="0" y="0" width="60" height="60" name="glint">']
    for length, thick, a in ((28, 2.4, 0.18), (22, 1.1, 0.55)):
        out.append(f'          <Line startX="{30 - length}" startY="30" endX="{30 + length}" endY="30">'
                   f'<Stroke color="{argb(a, (255, 248, 230))}" thickness="{thick}" cap="ROUND" /></Line>')
        out.append(f'          <Line startX="30" startY="{30 - length * 0.8}" endX="30" endY="{30 + length * 0.8}">'
                   f'<Stroke color="{argb(a, (255, 248, 230))}" thickness="{thick}" cap="ROUND" /></Line>')
    out.append('          <Ellipse x="27" y="27" width="6" height="6"><Fill color="#FFFFFFFF" /></Ellipse>')
    out.append('        </PartDraw>')
    return out


def flares() -> str:
    shape = flare_shape()
    out = ['    <Group x="0" y="0" width="450" height="450" name="flares">',
           '      <Variant mode="AMBIENT" target="alpha" value="0" />']
    for j in range(FLARES):
        u = f"(({DELTA} + {360 * j}) / {K:.6f})"
        rho = f"({R} - {u})"
        theta = f"(({HOUR} + {u} * {360 / LAMBDA_S:.6f}) * 0.0174532925)"
        x = f"{C - 30} + {rho} * sin({theta})"
        y = f"{C - 30} - {rho} * cos({theta})"
        # Fade in from the centre, hold to the rim; brightness and size
        # breathe with the spring-neap cycle. Inner crossings are a little
        # dimmer, the way the crests themselves are.
        alpha = (f"255 * clamp(({rho} - {R_MIN + 6}) / 26, 0, 1)"
                 f" * (0.55 + 0.45 * clamp({rho} / {R}, 0, 1))"
                 f" * (0.58 + 0.42 * {SPRING})")
        scale = f"(0.55 + 0.45 * clamp({rho} / {R}, 0, 1)) * (0.72 + 0.42 * {SPRING})"
        out += [f'      <Group x="{C - 30}" y="{C - 30}" width="60" height="60" name="flare-{j}">',
                f'        <Transform target="x" value="{x}" />',
                f'        <Transform target="y" value="{y}" />',
                f'        <Transform target="alpha" value="{alpha}" />',
                f'        <Transform target="scaleX" value="{scale}" />',
                f'        <Transform target="scaleY" value="{scale}" />',
                *shape,
                '      </Group>']
    out.append('    </Group>')
    return "\n".join(out)


def build() -> str:
    swell = wave_group(
        "swell", HOUR, LAMBDA_S, +1,
        glow_spacing=2.5, glow_lead=4.0, glow_trail=17.0, trail_dir=+1,
        glow_peak=0.16, glow_rgb=GOLD_GLOW,
        core_layers=[(5.0, 0.30, "BUTT"), (2.4, 1.0, "ROUND")],
        core_rgb_out=GOLD_CORE, core_rgb_in=lerp3(GOLD_GLOW, SEA_CORE, 0.2),
        bead_r=7.5, bead_rgb=GOLD_CORE,
        swell_alpha=f"175 + 80 * {SPRING}")
    ripple = wave_group(
        "ripple", MINUTE, LAMBDA_R, -1,
        glow_spacing=2.0, glow_lead=2.0, glow_trail=6.5, trail_dir=-1,
        glow_peak=0.14, glow_rgb=SILVER_GLOW,
        core_layers=[(2.8, 0.20, "BUTT"), (1.3, 0.88, "ROUND")],
        core_rgb_out=SILVER_CORE, core_rgb_in=lerp3(SILVER_GLOW, SEA_CORE, 0.25),
        bead_r=5.0, bead_rgb=SILVER_CORE)
    parts = [
        '<?xml version="1.0" encoding="utf-8"?>',
        '<!-- Generated by faces/springtide/generate_xml.py. Edit the generator, then regenerate. -->',
        '<WatchFace width="450" height="450" clipShape="CIRCLE">',
        '  <Metadata key="CLOCK_TYPE" value="ANALOG" />',
        '  <Metadata key="PREVIEW_TIME" value="10:09:00" />',
        '  <Scene backgroundColor="#FF000000">',
        sea(),
        rim(),
        '    <!-- Silver ripple: one turn an hour; its crest meets the rim at the minute -->',
        ripple,
        '    <!-- Gold swell: one turn in twelve hours; its crest meets the rim at the hour -->',
        swell,
        '    <!-- Crest-on-crest interference flares, breathing with the spring-neap cycle -->',
        flares(),
        '  </Scene>',
        '</WatchFace>',
    ]
    return "\n".join(parts) + "\n"


if __name__ == "__main__":
    ASSETS.mkdir(exist_ok=True)
    OUT.write_text(build())
    print(f"wrote {OUT} ({OUT.stat().st_size // 1024} KB)")
