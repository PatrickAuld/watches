#!/usr/bin/env python3
"""Generate assets and canonical WFF v4 XML for faces/lightday.

Lightday renders time as the distance light travels outward from Earth across
the Solar System:

  r(t) = R_MIN + R_SPAN * (t / 86400)^P

where t is elapsed light-travel time in seconds, R_MIN = 14, R_SPAN = 180,
P = 0.32 (so 24h = 1 light-day lands at r = 194, leaving room to r = 201 for
Voyager 1's ongoing drift past one light-day).

Two wavefronts radiate from Earth:
  - Day wavefront (burnished gold): leaves Earth at midnight, reaches Pluto
    around dawn (5h 28m), the Heliopause in late afternoon (16h 38m), and
    Voyager 1 near midnight (~24h). A faceted gold diamond rides this wave at
    the 12-hour analog hour angle.
  - Hour wavefront (starlight silver): leaves Earth at :00, crosses the Sun
    at :08:19 and Jupiter at :43:15, and finishes at the 1 light-hour ring at
    :59:59. A silver bead rides this wave at the 60-minute analog angle.

Voyager 1's own orbit drifts slowly outward over the years via
[SECONDS_SINCE_EPOCH], crossing 1.000 light-day in late 2026.

Run:
    python3 faces/lightday/generate.py
"""
from __future__ import annotations

import base64
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
OUT_XML = ROOT / "watchface.xml"

C = 225.0
R_MIN = 14.0
R_SPAN = 180.0
P = 0.32
DAY_SEC = 86400.0

# Real mean light-travel times from Earth (seconds, 1 AU = 499.005 s)
ORBITS = [
    ("sun", "SUN", 499.0),                  # 8m 19s
    ("jupiter", "JUPITER", 2595.0),         # 43m 15s (5.20 AU)
    ("pluto", "PLUTO", 19710.0),            # 5h 28m 30s (39.5 AU)
    ("heliopause", "HELIOPAUSE", 59880.0),  # 16h 38m (120 AU)
]
ONE_HOUR_SEC = 3600.0

# Voyager 1 crosses 1.000 light-day (~173.1 AU) around Nov 15, 2026
# Epoch: 2026-11-15T00:00:00Z = 1794700800; speed ~3.56 AU/yr = 1776.5 s/yr = 5.629e-5 s/s
VOYAGER_EPOCH = 1794700800
VOYAGER_RATE = 0.00005629


def light_radius(seconds: float) -> float:
    return R_MIN + R_SPAN * ((seconds / DAY_SEC) ** P)


def fmt(v: float) -> str:
    s = f"{v:.3f}".rstrip("0").rstrip(".")
    return "0" if s == "-0" else s


ASSET_JS = r"""(cfg) => {
  const images = {};
  const C = 225;

  function makeCanvas(w, h, scale = 2) {
    const canvas = document.createElement('canvas');
    canvas.width = w * scale;
    canvas.height = h * scale;
    const g = canvas.getContext('2d');
    g.scale(scale, scale);
    return { canvas, g, w, h, scale };
  }

  function exportPng(name, srcCanvas, outW, outH) {
    const out = document.createElement('canvas');
    out.width = outW;
    out.height = outH;
    const og = out.getContext('2d');
    og.imageSmoothingEnabled = true;
    og.imageSmoothingQuality = 'high';
    og.drawImage(srcCanvas, 0, 0, outW, outH);
    images[name] = out.toDataURL('image/png').split(',')[1];
  }

  function mulberry32(seed) {
    let a = seed >>> 0;
    return function() {
      a |= 0; a = a + 0x6D2B79F5 | 0;
      let t = Math.imul(a ^ a >>> 15, 1 | a);
      t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
      return ((t ^ t >>> 14) >>> 0) / 4294967296;
    };
  }

  function measureTracked(g, text, tracking) {
    const chars = [...text];
    return chars.reduce((s, ch) => s + g.measureText(ch).width, 0) + tracking * Math.max(0, chars.length - 1);
  }

  function drawTrackedText(g, text, x, y, tracking) {
    const chars = [...text];
    const widths = chars.map(ch => g.measureText(ch).width);
    const total = widths.reduce((a, b) => a + b, 0) + tracking * Math.max(0, chars.length - 1);
    let cursor = x - total / 2;
    for (let i = 0; i < chars.length; i++) {
      g.fillText(chars[i], cursor + widths[i] / 2, y);
      cursor += widths[i] + tracking;
    }
    return total;
  }

  // -------------------------------------------------------------------------
  // 1. Obsidian engraved plate (450x450, rendered at 2x) - orbits & bezel only
  {
    const { canvas, g } = makeCanvas(450, 450, 2);

    // Deep obsidian base with subtle recessed bowl shading
    const bg = g.createRadialGradient(C, C - 10, 8, C, C, 225);
    bg.addColorStop(0.00, '#0C0E14');
    bg.addColorStop(0.45, '#08090D');
    bg.addColorStop(0.84, '#06070A');
    bg.addColorStop(0.93, '#0B0D12');
    bg.addColorStop(0.985, '#040507');
    bg.addColorStop(1.00, '#020305');
    g.fillStyle = bg;
    g.fillRect(0, 0, 450, 450);

    // Delicate matte anodized obsidian grain
    const rng = mulberry32(4217);
    for (let i = 0; i < 4200; i++) {
      const a = rng() * Math.PI * 2;
      const r = Math.sqrt(rng()) * 222;
      const x = C + Math.cos(a) * r;
      const y = C + Math.sin(a) * r;
      g.fillStyle = rng() > 0.5 ? 'rgba(218, 198, 160, 0.017)' : 'rgba(0, 0, 0, 0.14)';
      g.fillRect(x, y, 0.9, 0.9);
    }

    // Whisper-fine astrolabe crosshairs (broken cleanly around Earth and top meridian)
    g.save();
    g.strokeStyle = 'rgba(196, 162, 102, 0.075)';
    g.lineWidth = 0.7;
    g.beginPath();
    g.moveTo(C - 202, C); g.lineTo(C - 16, C);
    g.moveTo(C + 16, C);  g.lineTo(C + 202, C);
    g.moveTo(C, C + 16);  g.lineTo(C, C + 202);
    g.stroke();
    g.restore();

    // Faint dotted 1-light-hour reference circle (broken cleanly at top so JUPITER stays crisp)
    g.save();
    g.strokeStyle = 'rgba(182, 200, 222, 0.22)';
    g.lineWidth = 0.85;
    g.setLineDash([1.6, 4.4]);
    const hrGap = 0.44;
    g.beginPath();
    g.arc(C, C, cfg.rHour, -Math.PI / 2 + hrGap, Math.PI * 1.5 - hrGap);
    g.stroke();
    g.restore();

    // Subtle 24-hour (1 Light-Day) dashed reference circle (broken cleanly at top)
    g.save();
    g.strokeStyle = 'rgba(196, 162, 102, 0.16)';
    g.lineWidth = 0.8;
    g.setLineDash([2.2, 5.4]);
    const dayGap = 0.24;
    g.beginPath();
    g.arc(C, C, cfg.rDay, -Math.PI / 2 + dayGap, Math.PI * 1.5 - dayGap);
    g.stroke();
    g.restore();

    // Engraved brass landmark orbits with clean label breaks at 12 o'clock
    g.font = '500 8.5px Georgia, "Times New Roman", serif';
    for (const orb of cfg.orbits) {
      const r = orb.r;
      const textW = measureTracked(g, orb.label, 1.65);
      const halfAngle = Math.min(0.82, (textW * 0.5 + 9.0) / r);

      g.save();
      g.strokeStyle = 'rgba(202, 166, 104, 0.34)';
      g.lineWidth = 0.95;
      g.beginPath();
      g.arc(C, C, r, -Math.PI / 2 + halfAngle, Math.PI * 1.5 - halfAngle);
      g.stroke();

      g.strokeStyle = 'rgba(255, 228, 176, 0.08)';
      g.lineWidth = 0.5;
      g.beginPath();
      g.arc(C, C, r - 0.9, -Math.PI / 2 + halfAngle, Math.PI * 1.5 - halfAngle);
      g.stroke();
      g.restore();
    }

    // Outer engraved antique-brass chapter ring & 24 perimeter ticks
    g.save();
    g.strokeStyle = 'rgba(196, 160, 98, 0.34)';
    g.lineWidth = 1.05;
    g.beginPath();
    g.arc(C, C, 214, 0, Math.PI * 2);
    g.stroke();

    g.strokeStyle = 'rgba(196, 160, 98, 0.13)';
    g.lineWidth = 0.6;
    g.beginPath();
    g.arc(C, C, 217.5, 0, Math.PI * 2);
    g.stroke();

    for (let i = 0; i < 24; i++) {
      const a = (i * 15 - 90) * Math.PI / 180;
      const isCardinal = (i % 6 === 0);
      const isHour = (i % 2 === 0);
      const rOut = 214;
      const rIn = isCardinal ? 202.5 : (isHour ? 206.5 : 210.0);
      g.strokeStyle = isCardinal
        ? 'rgba(228, 194, 130, 0.78)'
        : (isHour ? 'rgba(202, 168, 108, 0.50)' : 'rgba(182, 148, 92, 0.25)');
      g.lineWidth = isCardinal ? 1.55 : (isHour ? 1.05 : 0.7);
      g.beginPath();
      g.moveTo(C + Math.cos(a) * rIn, C + Math.sin(a) * rIn);
      g.lineTo(C + Math.cos(a) * rOut, C + Math.sin(a) * rOut);
      g.stroke();
    }
    g.restore();

    exportPng('plate', canvas, 450, 450);
  }

  // -------------------------------------------------------------------------
  // 2. Micro-engraved orbit labels rendered ABOVE wavefronts (with feathered
  //    obsidian clearing so passing wavefronts part cleanly around each word)
  {
    const { canvas, g } = makeCanvas(160, 210, 2);
    const ox = 80; // corresponds to dial x = 225 (offset x = 145, y = 15)
    const oy = 210; // corresponds to dial y = 225
    g.font = '500 8.5px Georgia, "Times New Roman", serif';
    g.textAlign = 'center';
    g.textBaseline = 'middle';

    for (const orb of cfg.orbits) {
      const ly = oy - orb.r;
      const textW = measureTracked(g, orb.label, 1.65);
      const rx = textW * 0.5 + 11;
      const ry = 7.2;

      // Soft feathered obsidian clearing pill behind the word
      g.save();
      g.translate(ox, ly);
      g.scale(rx / ry, 1);
      const mask = g.createRadialGradient(0, 0, ry * 0.35, 0, 0, ry);
      mask.addColorStop(0.0, 'rgba(7, 8, 12, 0.94)');
      mask.addColorStop(0.68, 'rgba(7, 8, 12, 0.82)');
      mask.addColorStop(1.0, 'rgba(7, 8, 12, 0.0)');
      g.fillStyle = mask;
      g.beginPath();
      g.arc(0, 0, ry, 0, Math.PI * 2);
      g.fill();
      g.restore();

      g.fillStyle = 'rgba(222, 190, 132, 0.84)';
      drawTrackedText(g, orb.label, ox, ly + 0.3, 1.65);
    }

    exportPng('labels', canvas, 160, 210);
  }

  // -------------------------------------------------------------------------
  // 3. Voyager 1 floating micro-label (sits ABOVE wavefronts and breaks its ring)
  {
    const { canvas, g } = makeCanvas(94, 16, 2);
    const cx = 47, cy = 8;
    const rx = 44, ry = 7.2;
    g.save();
    g.translate(cx, cy);
    g.scale(rx / ry, 1);
    const pill = g.createRadialGradient(0, 0, ry * 0.38, 0, 0, ry);
    pill.addColorStop(0.0, 'rgba(7, 8, 12, 0.95)');
    pill.addColorStop(0.70, 'rgba(7, 8, 12, 0.84)');
    pill.addColorStop(1.0, 'rgba(7, 8, 12, 0.0)');
    g.fillStyle = pill;
    g.beginPath();
    g.arc(0, 0, ry, 0, Math.PI * 2);
    g.fill();
    g.restore();

    g.font = '500 8.5px Georgia, "Times New Roman", serif';
    g.textAlign = 'center';
    g.textBaseline = 'middle';
    g.fillStyle = 'rgba(235, 202, 138, 0.90)';
    drawTrackedText(g, 'VOYAGER 1', cx, cy + 0.3, 1.55);
    exportPng('voyager_label', canvas, 94, 16);
  }

  // -------------------------------------------------------------------------
  // 4. Earth center pearl (36x36)
  {
    const { canvas, g } = makeCanvas(36, 36, 2);
    const cx = 18, cy = 18;
    const halo = g.createRadialGradient(cx, cy, 2, cx, cy, 17);
    halo.addColorStop(0.00, 'rgba(255, 248, 232, 0.56)');
    halo.addColorStop(0.32, 'rgba(220, 206, 178, 0.20)');
    halo.addColorStop(0.70, 'rgba(180, 168, 144, 0.04)');
    halo.addColorStop(1.00, 'rgba(180, 168, 144, 0.0)');
    g.fillStyle = halo;
    g.fillRect(0, 0, 36, 36);

    const core = g.createRadialGradient(cx - 1.1, cy - 1.1, 0.5, cx, cy, 4.5);
    core.addColorStop(0.00, '#FFFFFF');
    core.addColorStop(0.65, '#F4ECE0');
    core.addColorStop(1.00, '#C9BEAA');
    g.fillStyle = core;
    g.beginPath();
    g.arc(cx, cy, 4.3, 0, Math.PI * 2);
    g.fill();
    exportPng('earth', canvas, 36, 36);
  }

  // -------------------------------------------------------------------------
  // 5. Day wavefront gold faceted diamond marker (36x36)
  {
    const { canvas, g } = makeCanvas(36, 36, 2);
    const cx = 18, cy = 18;
    const glow = g.createRadialGradient(cx, cy, 1, cx, cy, 17);
    glow.addColorStop(0.00, 'rgba(255, 236, 178, 0.88)');
    glow.addColorStop(0.35, 'rgba(244, 178, 72, 0.36)');
    glow.addColorStop(0.72, 'rgba(220, 138, 36, 0.09)');
    glow.addColorStop(1.00, 'rgba(220, 138, 36, 0.0)');
    g.fillStyle = glow;
    g.fillRect(0, 0, 36, 36);

    const rOuter = 6.8;
    const rSide = 5.2;
    g.fillStyle = '#FFF5D8';
    g.beginPath();
    g.moveTo(cx, cy - rOuter);
    g.lineTo(cx, cy + rOuter);
    g.lineTo(cx - rSide, cy);
    g.closePath();
    g.fill();

    g.fillStyle = '#E6A640';
    g.beginPath();
    g.moveTo(cx, cy - rOuter);
    g.lineTo(cx + rSide, cy);
    g.lineTo(cx, cy + rOuter);
    g.closePath();
    g.fill();

    g.fillStyle = '#FFFFFF';
    g.beginPath();
    g.arc(cx - 0.5, cy - 0.5, 1.35, 0, Math.PI * 2);
    g.fill();

    exportPng('day_diamond', canvas, 36, 36);
  }

  // -------------------------------------------------------------------------
  // 6. Hour wavefront starlight silver bead (28x28)
  {
    const { canvas, g } = makeCanvas(28, 28, 2);
    const cx = 14, cy = 14;
    const glow = g.createRadialGradient(cx, cy, 1, cx, cy, 13.5);
    glow.addColorStop(0.00, 'rgba(244, 250, 255, 0.92)');
    glow.addColorStop(0.35, 'rgba(178, 210, 245, 0.36)');
    glow.addColorStop(0.72, 'rgba(130, 174, 224, 0.08)');
    glow.addColorStop(1.00, 'rgba(130, 174, 224, 0.0)');
    g.fillStyle = glow;
    g.fillRect(0, 0, 28, 28);

    const bead = g.createRadialGradient(cx - 0.8, cy - 0.8, 0.4, cx, cy, 3.7);
    bead.addColorStop(0.00, '#FFFFFF');
    bead.addColorStop(0.65, '#E4EFFA');
    bead.addColorStop(1.00, '#9EB8D4');
    g.fillStyle = bead;
    g.beginPath();
    g.arc(cx, cy, 3.6, 0, Math.PI * 2);
    g.fill();

    exportPng('hour_bead', canvas, 28, 28);
  }

  // -------------------------------------------------------------------------
  // 7. Ambient minimal frame (ultra-low OPR, crisp hairline ticks + faint orbits)
  {
    const { canvas, g } = makeCanvas(450, 450, 2);
    for (const orb of cfg.orbits) {
      g.strokeStyle = 'rgba(180, 152, 102, 0.16)';
      g.lineWidth = 0.8;
      g.beginPath();
      g.arc(C, C, orb.r, 0, Math.PI * 2);
      g.stroke();
    }
    for (let i = 0; i < 12; i++) {
      const a = (i * 30 - 90) * Math.PI / 180;
      const isCardinal = (i % 3 === 0);
      const rOut = 214;
      const rIn = isCardinal ? 203 : 207.5;
      g.strokeStyle = isCardinal ? 'rgba(206, 176, 122, 0.58)' : 'rgba(172, 146, 100, 0.34)';
      g.lineWidth = isCardinal ? 1.4 : 0.9;
      g.beginPath();
      g.moveTo(C + Math.cos(a) * rIn, C + Math.sin(a) * rIn);
      g.lineTo(C + Math.cos(a) * rOut, C + Math.sin(a) * rOut);
      g.stroke();
    }
    g.fillStyle = 'rgba(232, 224, 210, 0.72)';
    g.beginPath();
    g.arc(C, C, 3.2, 0, Math.PI * 2);
    g.fill();
    exportPng('ambient_frame', canvas, 450, 450);
  }

  return images;
}"""


def ellipse_ring_xml(r_expr: str, color: str, thickness: float, offset: float = 0.0, indent: str = "        ") -> str:
    r = f"clamp(({r_expr}) + ({fmt(offset)}), 2, 212)" if offset != 0.0 else f"({r_expr})"
    return (
        f'{indent}<Ellipse x="125" y="125" width="200" height="200">\n'
        f'{indent}  <Transform target="x" value="225 - ({r})" />\n'
        f'{indent}  <Transform target="y" value="225 - ({r})" />\n'
        f'{indent}  <Transform target="width" value="2 * ({r})" />\n'
        f'{indent}  <Transform target="height" value="2 * ({r})" />\n'
        f'{indent}  <Stroke color="{color}" thickness="{fmt(thickness)}" />\n'
        f'{indent}</Ellipse>'
    )


def build_xml() -> str:
    t_day = "([HOUR_0_23] * 3600 + [MINUTE_SECOND] * 60)"
    t_hr = "([MINUTE_SECOND] * 60)"
    r_day = f"{fmt(R_MIN)} + {fmt(R_SPAN)} * pow(clamp({t_day}, 1, 86400) / 86400, {fmt(P)})"
    r_hr = f"{fmt(R_MIN)} + {fmt(R_SPAN)} * pow(clamp({t_hr}, 0.5, 3600) / 86400, {fmt(P)})"
    t_voy = f"clamp(86400 + ([SECONDS_SINCE_EPOCH] - {VOYAGER_EPOCH}) * {VOYAGER_RATE:.8f}, 60000, 100000)"
    r_voy = f"{fmt(R_MIN)} + {fmt(R_SPAN)} * pow(({t_voy}) / 86400, {fmt(P)})"

    hour_angle = "(([HOUR_0_23] % 12) * 30 + [MINUTE_SECOND] * 0.5)"
    minute_angle = "([MINUTE_SECOND] * 6)"

    day_alpha = f"round(255 * clamp({t_day} / 20, 0.25, 1))"
    hr_alpha = f"round(255 * clamp({t_hr} / 8, 0.20, 1) * clamp((3600 - {t_hr}) / 2.5, 0.25, 1))"

    # Resonant orbit crossing shimmer (active only)
    orbit_shimmers = []
    for _slug, _label, sec in ORBITS:
        ro = light_radius(sec)
        prox_day = f"pow(clamp(1 - abs(({r_day}) - {fmt(ro)}) / 6.0, 0, 1), 2)"
        if sec <= ONE_HOUR_SEC:
            prox_hr = f"pow(clamp(1 - abs(({r_hr}) - {fmt(ro)}) / 5.0, 0, 1), 2)"
            alpha_expr = f"round(clamp(({prox_day} * 185 + {prox_hr} * 145), 0, 205))"
            ring_color = "#FFE8B8"
        else:
            alpha_expr = f"round(clamp({prox_day} * 185, 0, 195))"
            ring_color = "#FFE4A6"
        d = 2.0 * ro
        xy = C - ro
        orbit_shimmers.append(
            f'      <PartDraw x="0" y="0" width="450" height="450" alpha="0">\n'
            f'        <Transform target="alpha" value="{alpha_expr}" />\n'
            f'        <Ellipse x="{fmt(xy)}" y="{fmt(xy)}" width="{fmt(d)}" height="{fmt(d)}">\n'
            f'          <Stroke color="{ring_color}" thickness="2.0" />\n'
            f'        </Ellipse>\n'
            f'      </PartDraw>'
        )

    # Silky band-free optical day wavefront (soft inward wake + bright leading filament)
    day_wave_layers = "\n".join([
        ellipse_ring_xml(r_day, "#09D88A28", 18.0, offset=-7.0),
        ellipse_ring_xml(r_day, "#0FE09230", 14.0, offset=-5.0),
        ellipse_ring_xml(r_day, "#16E89C38", 10.5, offset=-3.2),
        ellipse_ring_xml(r_day, "#24F0AA46", 7.2, offset=-1.6),
        ellipse_ring_xml(r_day, "#40F6BE5C", 4.6, offset=-0.4),
        ellipse_ring_xml(r_day, "#78FAD07A", 2.8, offset=0.0),
        ellipse_ring_xml(r_day, "#ECFFDF9A", 1.6, offset=0.0),
        ellipse_ring_xml(r_day, "#FFFFF8E6", 0.75, offset=0.0),
    ])

    # Silky band-free cool silver hour wavefront
    hr_wave_layers = "\n".join([
        ellipse_ring_xml(r_hr, "#0A9CC0EA", 14.0, offset=-4.8),
        ellipse_ring_xml(r_hr, "#13ACCFF4", 10.0, offset=-3.0),
        ellipse_ring_xml(r_hr, "#22C0DEFA", 6.5, offset=-1.4),
        ellipse_ring_xml(r_hr, "#4AD6EAFF", 3.6, offset=-0.2),
        ellipse_ring_xml(r_hr, "#D8EEF7FF", 1.7, offset=0.0),
        ellipse_ring_xml(r_hr, "#FFFFFFFF", 0.75, offset=0.0),
    ])

    voyager_ring = ellipse_ring_xml(r_voy, "#80D6B06C", 1.1, offset=0.0, indent="        ")
    amb_day_ring = ellipse_ring_xml(r_day, "#BCE4B86C", 1.4, offset=0.0, indent="        ")
    amb_hr_ring = ellipse_ring_xml(r_hr, "#A8C6D8EC", 1.2, offset=0.0, indent="        ")

    return f'''<?xml version="1.0" encoding="utf-8"?>
<WatchFace width="450" height="450" clipShape="CIRCLE">
  <Metadata key="CLOCK_TYPE" value="ANALOG" />
  <Metadata key="PREVIEW_TIME" value="17:15:00" />
  <Scene backgroundColor="#000000">
    <!-- Active obsidian astronomical plate, glowing wavefronts & engraved labels -->
    <Group name="active_scene" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0" />

      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="plate" />
      </PartImage>

      <!-- Live Voyager 1 orbit (drifting outward with [SECONDS_SINCE_EPOCH]) -->
      <PartDraw x="0" y="0" width="450" height="450">
{voyager_ring}
      </PartDraw>

      <!-- Subtle resonant shimmer when light crosses a landmark orbit -->
{chr(10).join(orbit_shimmers)}

      <!-- Day wavefront: warm burnished gold, midnight to 1 light-day -->
      <PartDraw x="0" y="0" width="450" height="450">
        <Transform target="alpha" value="{day_alpha}" />
{day_wave_layers}
      </PartDraw>

      <!-- Hour wavefront: starlight silver, :00 to 1 light-hour -->
      <PartDraw x="0" y="0" width="450" height="450">
        <Transform target="alpha" value="{hr_alpha}" />
{hr_wave_layers}
      </PartDraw>

      <!-- Engraved meridian labels above wavefronts so light parts cleanly around them -->
      <PartImage x="145" y="15" width="160" height="210">
        <Image resource="labels" />
      </PartImage>
      <PartImage x="178" y="23" width="94" height="16">
        <Transform target="y" value="225 - ({r_voy}) - 8" />
        <Image resource="voyager_label" />
      </PartImage>

      <!-- Earth at the center -->
      <PartImage x="207" y="207" width="36" height="36">
        <Image resource="earth" />
      </PartImage>
    </Group>

    <!-- Ambient pure-black minimal frame & hairline wavefronts -->
    <Group name="ambient_scene" x="0" y="0" width="450" height="450" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255" />

      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="ambient_frame" />
      </PartImage>

      <PartDraw x="0" y="0" width="450" height="450">
{amb_day_ring}
{amb_hr_ring}
      </PartDraw>
    </Group>

    <!-- Hour azimuth diamond riding the gold day wavefront (12-hour analog angle) -->
    <Group name="day_diamond_dim" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="185" />
      <Group name="day_diamond_rot" x="0" y="0" width="450" height="450" pivotX="0.5" pivotY="0.5">
        <Transform target="angle" value="{hour_angle}" />
        <PartImage x="207" y="207" width="36" height="36">
          <Transform target="y" value="225 - ({r_day}) - 18" />
          <Image resource="day_diamond" />
        </PartImage>
      </Group>
    </Group>

    <!-- Minute azimuth bead riding the silver hour wavefront (60-minute angle) -->
    <Group name="hour_bead_dim" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="170" />
      <Group name="hour_bead_rot" x="0" y="0" width="450" height="450" pivotX="0.5" pivotY="0.5">
        <Transform target="angle" value="{minute_angle}" />
        <PartImage x="211" y="211" width="28" height="28">
          <Transform target="y" value="225 - ({r_hr}) - 14" />
          <Image resource="hour_bead" />
        </PartImage>
      </Group>
    </Group>
  </Scene>
</WatchFace>
'''


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    cfg = {
        "orbits": [{"slug": s, "label": lbl, "r": light_radius(sec)} for s, lbl, sec in ORBITS],
        "rHour": light_radius(ONE_HOUR_SEC),
        "rDay": light_radius(DAY_SEC),
    }
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
        page = browser.new_page()
        images = page.evaluate(ASSET_JS, cfg)
        browser.close()

    for name, b64 in images.items():
        (ASSETS / f"{name}.png").write_bytes(base64.b64decode(b64))
        print(f"wrote assets/{name}.png ({(ASSETS / f'{name}.png').stat().st_size} bytes)")

    xml = build_xml()
    OUT_XML.write_text(xml, encoding="utf-8")
    print(f"wrote {OUT_XML.name} ({len(xml)} bytes)")


if __name__ == "__main__":
    main()
