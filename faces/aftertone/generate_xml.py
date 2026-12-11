#!/usr/bin/env python3
"""Authoring helper for faces/aftertone/watchface.xml.

Aftertone is a monochord: one string over a soundboard, with a movable bridge.
Each hour the bridge frets the string a semitone shorter and the string is
struck. The hour is the sounding length (and its pitch). The minutes are the
decay of that note: the vibration envelope, a luminous lens over the sounding
string, narrows from full width at :00 to a hairline at :59.

The generator expands the curve geometry into plain WFF v4 XML. The XML it
writes is the face; this script never runs on the watch.

    python3 faces/aftertone/generate_xml.py
"""
from __future__ import annotations

import math
from pathlib import Path

OUT = Path(__file__).with_name("watchface.xml")

# Palette: a dark spruce soundboard, a brass string, warm light for the note,
# cool light for its overtones, bone for the bridge, nut and saddle.
BOARD = "#0F0C09"
GRAIN = "#3A2A1A"
BRASS = "#D9B26A"
LIGHT = "#FFE3B0"
OVERTONE = "#A9C2F0"
BONE = "#EDE3CF"
DIM = "#8C7A5E"

# Geometry, in 450-unit design space.
NUT_X = 60.0          # open string (12 o'clock) is fretted here
SADDLE_X = 400.0      # the fixed end; every note sounds from the bridge to here
FULL = SADDLE_X - NUT_X
STRING_Y = 215.0
AMP = 95.0            # half-height of the lens at the strike (:00)
CANON_Y = 338.0       # the measuring rule under the string

H = "[HOUR_0_11]"
H24 = "[HOUR_0_23]"
MS = "[MINUTE_SECOND]"
# Sounding length: one semitone shorter each hour, half the string after twelve.
SOUND = f"pow(0.5, {H} / 12)"
BRIDGE_X = f"({SADDLE_X:g} - {FULL:g} * {SOUND})"
ANTINODE_X = f"({SADDLE_X:g} - {FULL / 2:g} * {SOUND})"
# Amplitude in decibels falls linearly with time, so the envelope drawn on a
# dB scale narrows by the same width every minute and is readable as minutes.
A = f"({AMP:g} * (60 - {MS}) / 60)"
# The light of the note fades like the sound pressure itself: half every 20 min.
FADE = f"pow(0.5, {MS} / 20)"

NOTES = ["C", "C♯", "D", "E♭", "E", "F", "F♯", "G", "A♭", "A", "B♭", "B"]
BASE_HZ = 130.8128  # C3: the open string. Afternoon sounds an octave higher.


def f(v: float) -> str:
    return f"{v:.2f}".rstrip("0").rstrip(".")


def fret_x(h: float) -> float:
    return SADDLE_X - FULL * 0.5 ** (h / 12)


def x_at(t: float) -> str:
    """Expression for the x of a point at fraction t from the bridge to the saddle."""
    c = FULL * (1 - t)
    return f"{SADDLE_X:g} - {f(c)} * {SOUND}" if c else f"{SADDLE_X:g}"


def curve(k: int, sign: int, segments: int, amp: str) -> list[str]:
    """Polyline of y = STRING_Y - sign * amp * sin(k * pi * t) over the sounding length."""
    out = []
    for i in range(segments):
        t0, t1 = i / segments, (i + 1) / segments
        s0, s1 = math.sin(k * math.pi * t0), math.sin(k * math.pi * t1)
        ys = []
        for s in (s0, s1):
            coeff = sign * s
            ys.append(f"{STRING_Y:g}" if abs(coeff) < 1e-9 else f"{STRING_Y:g} - {coeff:.4f} * {amp}")
        out.append(
            f'        <Line startX="{f(fret_x(0) + FULL * t0)}" startY="{f(STRING_Y)}" '
            f'endX="{f(fret_x(0) + FULL * t1)}" endY="{f(STRING_Y)}">\n'
            f'          <Transform target="startX" value="{x_at(t0)}" />\n'
            f'          <Transform target="startY" value="{ys[0]}" />\n'
            f'          <Transform target="endX" value="{x_at(t1)}" />\n'
            f'          <Transform target="endY" value="{ys[1]}" />\n'
            f'          STROKE\n'
            f'        </Line>')
    return out


def stroked(lines: list[str], color: str, thickness: float, cap: str = "ROUND") -> str:
    stroke = f'<Stroke color="{color}" thickness="{thickness:g}" cap="{cap}" />'
    return "\n".join(line.replace("STROKE", stroke) for line in lines)


def partdraw(body: str, alpha: str | None = None, static_alpha: int | None = None, comment: str = "") -> str:
    attr = f' alpha="{static_alpha}"' if static_alpha is not None else ""
    head = f"    <!-- {comment} -->\n" if comment else ""
    tf = f'      <Transform target="alpha" value="{alpha}" />\n' if alpha else ""
    return f'{head}    <PartDraw x="0" y="0" width="450" height="450"{attr}>\n{tf}{body}\n    </PartDraw>'


def board() -> list[str]:
    """Faint spruce grain running with the string."""
    lines = []
    out = [partdraw(f'      <Rectangle x="0" y="0" width="450" height="450"><Fill color="{BOARD}" /></Rectangle>', comment="Soundboard")]
    for i, y in enumerate(range(40, 440, 23)):
        wobble = 3 * math.sin(i * 1.7)
        lines.append(f'      <Line startX="0" startY="{f(y + wobble)}" endX="450" endY="{f(y - wobble)}">'
                     f'<Stroke color="{GRAIN}" thickness="{1 + (i % 3) * 0.5:g}" cap="BUTT" /></Line>')
    return out + [partdraw("\n".join(lines), static_alpha=90, comment="Soundboard grain")]


def canon() -> list[str]:
    """The measuring rule: a fret mark for every hour, narrowing toward the octave."""
    body = [f'      <Line startX="{f(NUT_X)}" startY="{f(CANON_Y)}" endX="{f(fret_x(12))}" endY="{f(CANON_Y)}">'
            f'<Stroke color="{BONE}" thickness="1" cap="BUTT" /></Line>']
    for h in range(13):
        x = fret_x(h)
        length = 9 if h % 3 == 0 else 5
        body.append(f'      <Line startX="{f(x)}" startY="{f(CANON_Y - length)}" endX="{f(x)}" endY="{f(CANON_Y + length)}">'
                    f'<Stroke color="{BONE}" thickness="{1.6 if h % 3 == 0 else 1.1:g}" cap="ROUND" /></Line>')
    # The octave: half the string. Two dots, as on a fingerboard's twelfth fret.
    ox = fret_x(12)
    for dy in (-16, 16):
        body.append(f'      <Ellipse x="{f(ox - 1.8)}" y="{f(CANON_Y + dy - 1.8)}" width="3.6" height="3.6"><Fill color="{BONE}" /></Ellipse>')
    out = [partdraw("\n".join(body), static_alpha=110, comment="Canon: the measuring rule, one fret per hour")]
    # The other half of the string, which the bridge never reaches.
    out.append(partdraw(
        f'      <Line startX="{f(fret_x(12))}" startY="{f(CANON_Y)}" endX="{f(SADDLE_X)}" endY="{f(CANON_Y)}">'
        f'<Stroke color="{BONE}" thickness="1" cap="BUTT" dashIntervals="1 5" /></Line>\n'
        f'      <Line startX="{f(SADDLE_X)}" startY="{f(CANON_Y - 5)}" endX="{f(SADDLE_X)}" endY="{f(CANON_Y + 5)}">'
        f'<Stroke color="{BONE}" thickness="1.1" cap="ROUND" /></Line>',
        static_alpha=55, comment="The unfretted half"))

    # The rule to the right of the octave stays empty: the half the bridge never reaches.
    # Quiet landmark numerals at 12, 3, 6, 9, hidden when the lit hour is beside them.
    for k in (0, 3, 6, 9):
        near = " || ".join(f"{H} == {h}" for h in range(12) if abs(fret_x(h) - fret_x(k)) < 20)
        label = 12 if k == 0 else k
        x = fret_x(k)
        out.append(
            f'    <PartText x="{round(x - 14)}" y="{round(CANON_Y + 12)}" width="28" height="18">\n'
            f'      <Transform target="alpha" value="{near} ? 0 : 95" />\n'
            f'      <Text align="CENTER"><Font family="serif" size="13" color="{BONE}">{label}</Font></Text>\n'
            f'    </PartText>')
    # The struck hour, bright under its fret.
    for h in range(12):
        label = 12 if h == 0 else h
        x = fret_x(h)
        out.append(
            f'    <PartText x="{round(x - 16)}" y="{round(CANON_Y + 11)}" width="32" height="22">\n'
            f'      <Transform target="alpha" value="{H} == {h} ? 255 : 0" />\n'
            f'      <Text align="CENTER"><Font family="serif" size="18" color="{LIGHT}">{label}</Font></Text>\n'
            f'    </PartText>')
    return out


def pitch() -> list[str]:
    """The note now sounding: its name, register and frequency."""
    out = []
    for h24 in range(24):
        h = h24 % 12
        octave = 3 if h24 < 12 else 4
        hz = BASE_HZ * 2 ** (h / 12) * (1 if h24 < 12 else 2)
        out.append(
            f'    <PartText x="125" y="58" width="200" height="40">\n'
            f'      <Transform target="alpha" value="{H24} == {h24} ? 235 : 0" />\n'
            f'      <Text align="CENTER"><Font family="serif" size="30" color="{BONE}">{NOTES[h]}{octave}</Font></Text>\n'
            f'    </PartText>\n'
            f'    <PartText x="150" y="94" width="150" height="18">\n'
            f'      <Transform target="alpha" value="{H24} == {h24} ? 120 : 0" />\n'
            f'      <Text align="CENTER"><Font family="serif" size="12" color="{BONE}">{hz:.0f} Hz</Font></Text>\n'
            f'    </PartText>')
    return out


def string() -> list[str]:
    """Tuning pin, nut, the muted length behind the bridge, the sounding length, saddle, tail pin."""
    muted = (f'      <Line startX="{f(NUT_X)}" startY="{f(STRING_Y)}" endX="{f(NUT_X)}" endY="{f(STRING_Y)}">\n'
             f'        <Transform target="endX" value="{BRIDGE_X}" />\n'
             f'        <Stroke color="{BRASS}" thickness="1.4" cap="BUTT" />\n'
             f'      </Line>')
    fixed = [
        f'      <Line startX="30" startY="{f(STRING_Y)}" endX="{f(NUT_X)}" endY="{f(STRING_Y)}"><Stroke color="{BRASS}" thickness="1.4" cap="BUTT" /></Line>',
        f'      <Line startX="{f(SADDLE_X)}" startY="{f(STRING_Y)}" endX="422" endY="{f(STRING_Y)}"><Stroke color="{BRASS}" thickness="1.4" cap="BUTT" /></Line>',
        f'      <Ellipse x="24" y="{f(STRING_Y - 5)}" width="10" height="10"><Stroke color="{DIM}" thickness="1.5" /></Ellipse>',
        f'      <Ellipse x="419" y="{f(STRING_Y - 4)}" width="8" height="8"><Fill color="{DIM}" /></Ellipse>',
        f'      <RoundRectangle x="{f(NUT_X - 3)}" y="{f(STRING_Y - 1)}" width="6" height="16" cornerRadiusX="1.5" cornerRadiusY="1.5"><Fill color="{DIM}" /></RoundRectangle>',
        f'      <RoundRectangle x="{f(SADDLE_X - 3)}" y="{f(STRING_Y - 1)}" width="6" height="16" cornerRadiusX="1.5" cornerRadiusY="1.5"><Fill color="{BONE}" /></RoundRectangle>',
    ]
    sounding = (f'      <Line startX="{f(NUT_X)}" startY="{f(STRING_Y)}" endX="{f(SADDLE_X)}" endY="{f(STRING_Y)}">\n'
                f'        <Transform target="startX" value="{BRIDGE_X}" />\n'
                f'        <Stroke color="{BRASS}" thickness="1.6" cap="BUTT" />\n'
                f'      </Line>')
    return [
        partdraw("\n".join(fixed), static_alpha=150, comment="Pins, nut and saddle"),
        partdraw(muted, static_alpha=70, comment="Muted string behind the bridge"),
        partdraw(sounding, static_alpha=200, comment="Sounding string at rest"),
    ]


def bridge() -> list[str]:
    """The movable bridge, with a plumb line down to its fret on the canon."""
    plumb = (f'      <Line startX="{f(NUT_X)}" startY="{f(STRING_Y + 24)}" endX="{f(NUT_X)}" endY="{f(CANON_Y - 12)}">\n'
             f'        <Transform target="startX" value="{BRIDGE_X}" />\n'
             f'        <Transform target="endX" value="{BRIDGE_X}" />\n'
             f'        <Stroke color="{BONE}" thickness="1" cap="BUTT" dashIntervals="2 4" />\n'
             f'      </Line>')
    block = (f'      <RoundRectangle x="{f(NUT_X - 5)}" y="{f(STRING_Y - 1)}" width="10" height="22" cornerRadiusX="2" cornerRadiusY="2">\n'
             f'        <Transform target="x" value="{BRIDGE_X} - 5" />\n'
             f'        <Fill color="{BONE}" />\n'
             f'      </RoundRectangle>\n'
             f'      <Ellipse x="{f(NUT_X - 2.5)}" y="{f(STRING_Y - 2.5)}" width="5" height="5">\n'
             f'        <Transform target="x" value="{BRIDGE_X} - 2.5" />\n'
             f'        <Fill color="{LIGHT}" />\n'
             f'      </Ellipse>')
    return [partdraw(plumb, static_alpha=90, comment="Plumb line from the bridge to its fret"),
            partdraw(block, comment="The movable bridge")]


def lens_fill(steps: int = 72) -> list[str]:
    """The body of the lens: thin columns from crest to trough, a stepped half sine."""
    body = []
    for j in range(steps):
        t0, t1 = j / steps, (j + 1) / steps
        s = math.sin(math.pi * (t0 + t1) / 2)
        body.append(
            f'      <Rectangle x="{f(fret_x(0) + FULL * t0)}" y="{f(STRING_Y)}" width="{f(FULL / steps)}" height="1">\n'
            f'        <Transform target="x" value="{x_at(t0)}" />\n'
            f'        <Transform target="width" value="{FULL / steps:.4f} * {SOUND}" />\n'
            f'        <Transform target="y" value="{STRING_Y:g} - {s:.4f} * {A}" />\n'
            f'        <Transform target="height" value="{2 * s:.4f} * {A}" />\n'
            f'        <Fill color="{LIGHT}" />\n'
            f'      </Rectangle>')
    return [partdraw("\n".join(body), alpha=f"14 + 44 * {FADE}", comment="The lens: the struck string's vibration envelope")]


def lens_edges() -> list[str]:
    """The rims of the lens, where a vibrating string lingers and looks brightest."""
    out = []
    lines = curve(1, 1, 40, A) + curve(1, -1, 40, A)
    out.append(partdraw(stroked(lines, LIGHT, 7), alpha=f"18 + 70 * {FADE}", comment="Rim glow"))
    out.append(partdraw(stroked(lines, LIGHT, 1.6), alpha=f"150 + 95 * {FADE}", comment="Rim"))
    return out


def overtones() -> list[str]:
    """Harmonic ghost lines: partials 2 to 5, narrower and fading faster than the note."""
    out = []
    for k in (2, 3, 4, 5):
        amp = f"({A} / {k} * pow(0.5, {k - 1} * {MS} / 45))"
        lines = curve(k, 1, 12 * k, amp) + curve(k, -1, 12 * k, amp)
        alpha = f"{150 // k + 30} * pow(0.5, {k - 1} * {MS} / 25)"
        out.append(partdraw(stroked(lines, OVERTONE, 1.1), alpha=alpha, comment=f"Partial {k}"))
    return out


def ladder() -> list[str]:
    """Minute marks at the antinode, where the envelope is measured: one every five minutes."""
    body = []
    for m in range(0, 60, 5):
        amp = AMP * (60 - m) / 60
        half = 7 if m % 15 == 0 else 4
        for sign in (1,):
            y = STRING_Y - sign * amp
            body.append(
                f'      <PartDraw x="0" y="0" width="450" height="450">\n'
                f'        <Transform target="alpha" value="{MS} &lt;= {m} ? 210 : 70" />\n'
                f'        <Line startX="{f(fret_x(6) - half)}" startY="{f(y)}" endX="{f(fret_x(6) + half)}" endY="{f(y)}">\n'
                f'          <Transform target="startX" value="{ANTINODE_X} - {half}" />\n'
                f'          <Transform target="endX" value="{ANTINODE_X} + {half}" />\n'
                f'          <Stroke color="{BONE}" thickness="{1.6 if m % 15 == 0 else 1.1:g}" cap="ROUND" />\n'
                f'        </Line>\n'
                f'      </PartDraw>')
    return ["    <!-- Minute ladder at the antinode: the crest of the lens sits on the minute -->",
            '    <Group x="0" y="0" width="450" height="450" name="ladder">',
            *body,
            "    </Group>"]


def build() -> str:
    active = [*lens_fill(), *lens_edges(), *overtones()]
    parts = [
        '<?xml version="1.0" encoding="utf-8"?>',
        '<!-- Generated by faces/aftertone/generate_xml.py. Edit the generator, then regenerate. -->',
        '<WatchFace width="450" height="450" clipShape="CIRCLE">',
        '  <Metadata key="CLOCK_TYPE" value="ANALOG" />',
        '  <Metadata key="PREVIEW_TIME" value="10:09:00" />',
        '  <Scene backgroundColor="#000000">',
        '    <Group x="0" y="0" width="450" height="450" name="board">',
        '      <Variant mode="AMBIENT" target="alpha" value="0" />',
        *board(),
        '    </Group>',
        *canon(),
        *pitch(),
        *string(),
        '    <Group x="0" y="0" width="450" height="450" name="sound">',
        '      <Variant mode="AMBIENT" target="alpha" value="0" />',
        *active,
        '    </Group>',
        '    <!-- Ambient: only the outline of the envelope, thin and dim -->',
        '    <Group x="0" y="0" width="450" height="450" name="ambient-rim" alpha="0">',
        '      <Variant mode="AMBIENT" target="alpha" value="255" />',
        partdraw(stroked(curve(1, 1, 40, A) + curve(1, -1, 40, A), BONE, 1.2), static_alpha=170),
        '    </Group>',
        *ladder(),
        *bridge(),
        '  </Scene>',
        '</WatchFace>',
    ]
    return "\n".join(parts) + "\n"


if __name__ == "__main__":
    OUT.write_text(build())
    print(f"wrote {OUT}")
