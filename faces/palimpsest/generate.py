#!/usr/bin/env python3
"""Generate assets and canonical WFF v4 XML for faces/palimpsest.

Palimpsest treats the dial as a sheet of warm cotton rag paper that records
every elapsed hour of the day without erasing the past.

  - Each completed hour stamps a translucent pigmented watercolor/risograph
    wash disc at its clock angle (AM on an inner pass around r ~ 112, PM
    overprinting slightly outward around r ~ 125).
  - Overlapping discs use MULTIPLY blending so pigments deepen organically
    where morning and afternoon layers cross.
  - Older hours fade smoothly into the paper grain with elapsed age, while
    just after midnight faint scraped ghosts of yesterday's final hours linger
    before vanishing into fresh paper.
  - The current hour sits at its slot as a fresh cinnabar-vermilion wash
    whose wet pigment blooms organically from a pale damp blush at :00 to
    full rich saturation at :59, paired with a tiny vermilion ink drop
    gliding along the twelve engraved perimeter dots for the exact minute.

Run:
    python3 faces/palimpsest/generate.py
"""
from __future__ import annotations

import base64
import math
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
OUT_XML = ROOT / "watchface.xml"

C = 225.0
R_DOT = 200.0
STAMP_SIZE = 104  # px (rendered at 2x, exported 104x104)

# 8 risograph / mineral watercolor ink families spanning the 24-hour arc
# (slug, fillRGB, edgeRGB, seed)
INK_SPECS = [
    ("ink_night",     (72, 98, 126),   (48, 68, 92),    101),  # 00-02: pre-dawn slate indigo
    ("ink_dawn",      (118, 144, 158), (82, 108, 122),  207),  # 03-05: misty blue-grey
    ("ink_early",     (184, 146, 92),  (142, 106, 56),  313),  # 06-08: pale warm ochre
    ("ink_morning",   (126, 152, 118), (86, 112, 80),   419),  # 09-11: botanical sage
    ("ink_noon",      (204, 122, 92),  (162, 82, 56),   521),  # 12-14: warm terracotta
    ("ink_afternoon", (58, 98, 134),   (36, 68, 98),    631),  # 15-17: Prussian blue
    ("ink_evening",   (158, 92, 60),   (118, 60, 34),   743),  # 18-20: burnt sienna
    ("ink_late",      (84, 74, 108),   (56, 48, 78),    857),  # 21-23: twilight plum-indigo
]


def hour_ink(h: int) -> str:
    return INK_SPECS[min(7, h // 3)][0]


def hour_layout(h: int) -> tuple[int, int, int]:
    """Deterministic hand-stamped (x, y, size) for hour h in 0..23."""
    j1 = math.sin(h * 2.39996 + 0.7)
    j2 = math.cos(h * 1.61803 + 1.4)
    is_pm = h >= 12
    base_r = 125.0 if is_pm else 112.0
    r = base_r + j1 * 3.2
    # Anchored cleanly on the clock hour ray with only whisper-subtle hand play
    deg = (h % 12) * 30.0 + j2 * 1.4
    rad = math.radians(deg)
    cx = C + r * math.sin(rad)
    cy = C - r * math.cos(rad)
    size = round(STAMP_SIZE + j1 * 3.5)
    x = round(cx - size / 2.0)
    y = round(cy - size / 2.0)
    return x, y, size


ASSET_JS = r"""(cfg) => {
  const images = {};
  const C = 225;

  function mulberry32(seed) {
    let a = seed >>> 0;
    return function() {
      a |= 0; a = a + 0x6D2B79F5 | 0;
      let t = Math.imul(a ^ a >>> 15, 1 | a);
      t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
      return ((t ^ t >>> 14) >>> 0) / 4294967296;
    };
  }

  function makeCanvas(w, h, scale = 2) {
    const canvas = document.createElement('canvas');
    canvas.width = w * scale;
    canvas.height = h * scale;
    const g = canvas.getContext('2d');
    g.scale(scale, scale);
    return { canvas, g };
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

  function makeNoise2D(seed, grid = 16) {
    const rng = mulberry32(seed);
    const vals = new Float32Array(grid * grid);
    for (let i = 0; i < vals.length; i++) vals[i] = rng();
    function at(ix, iy) {
      const x = ((ix % grid) + grid) % grid;
      const y = ((iy % grid) + grid) % grid;
      return vals[y * grid + x];
    }
    return (x, y) => {
      const fx = Math.floor(x), fy = Math.floor(y);
      const tx = x - fx, ty = y - fy;
      const ux = tx * tx * (3 - 2 * tx);
      const uy = ty * ty * (3 - 2 * ty);
      const a = at(fx, fy), b = at(fx + 1, fy);
      const c = at(fx, fy + 1), d = at(fx + 1, fy + 1);
      return (a * (1 - ux) + b * ux) * (1 - uy) + (c * (1 - ux) + d * ux) * uy;
    };
  }

  // -------------------------------------------------------------------------
  // 1. Warm cotton-rag paper plate with 12 engraved graphite pinpricks
  {
    const { canvas, g } = makeCanvas(450, 450, 2);

    const bg = g.createRadialGradient(C - 12, C - 18, 12, C, C, 230);
    bg.addColorStop(0.00, '#F5EFE3');
    bg.addColorStop(0.62, '#F0E8D9');
    bg.addColorStop(0.92, '#E7DEC9');
    bg.addColorStop(1.00, '#DDD2BA');
    g.fillStyle = bg;
    g.fillRect(0, 0, 450, 450);

    const rng = mulberry32(9021);
    for (let i = 0; i < 9500; i++) {
      const x = rng() * 450;
      const y = rng() * 450;
      const warm = rng() > 0.45;
      g.fillStyle = warm
        ? `rgba(148, 128, 98, ${(0.015 + rng() * 0.030).toFixed(3)})`
        : `rgba(255, 252, 244, ${(0.025 + rng() * 0.042).toFixed(3)})`;
      g.fillRect(x, y, 1.1, 1.1);
    }

    g.lineWidth = 0.55;
    for (let i = 0; i < 240; i++) {
      const x = rng() * 450;
      const y = rng() * 450;
      const ang = rng() * Math.PI * 2;
      const len = 2.5 + rng() * 5.5;
      g.strokeStyle = rng() > 0.35
        ? 'rgba(136, 118, 92, 0.08)'
        : 'rgba(102, 88, 70, 0.06)';
      g.beginPath();
      g.moveTo(x, y);
      g.lineTo(x + Math.cos(ang) * len, y + Math.sin(ang) * len);
      g.stroke();
    }

    // Ultra-faint blind-debossed registration hairline
    g.strokeStyle = 'rgba(62, 56, 48, 0.055)';
    g.lineWidth = 0.65;
    g.beginPath();
    g.arc(C, C, cfg.rDot, 0, Math.PI * 2);
    g.stroke();

    // Twelve engraved graphite pinpricks
    for (let i = 0; i < 12; i++) {
      const a = (i * 30 - 90) * Math.PI / 180;
      const x = C + Math.cos(a) * cfg.rDot;
      const y = C + Math.sin(a) * cfg.rDot;
      const isCard = (i % 3 === 0);
      const r = isCard ? 2.95 : 2.15;

      g.fillStyle = 'rgba(255, 252, 246, 0.55)';
      g.beginPath();
      g.arc(x + 0.4, y + 0.5, r, 0, Math.PI * 2);
      g.fill();

      g.fillStyle = isCard ? '#35322E' : '#4A4640';
      g.beginPath();
      g.arc(x, y, r, 0, Math.PI * 2);
      g.fill();
    }

    exportPng('paper', canvas, 450, 450);
  }

  // -------------------------------------------------------------------------
  // 2. Watercolor / Risograph translucent ink wash stamp generator
  //    Mode: 'wash' (elapsed hours), 'vermilion_blush' (full damp base),
  //          'vermilion_bloom' (soft wet inner bloom soaking outward)
  function renderInkStamp(name, rgb, edgeRgb, seed, mode = 'wash') {
    const S = cfg.stampSize;
    const scale = 2;
    const W = S * scale;
    const canvas = document.createElement('canvas');
    canvas.width = W;
    canvas.height = W;
    const g = canvas.getContext('2d');
    const img = g.createImageData(W, W);
    const data = img.data;

    const nLow = makeNoise2D(seed, 10);
    const nMid = makeNoise2D(seed + 37, 22);
    const nFine = makeNoise2D(seed + 91, 48);
    const rng = mulberry32(seed + 13);

    const h2 = (rng() - 0.5) * 0.024;
    const h3 = (rng() - 0.5) * 0.018;
    const p2 = rng() * Math.PI * 2;
    const p3 = rng() * Math.PI * 2;
    const tiltAngle = rng() * Math.PI * 2;

    const cx = W / 2, cy = W / 2;
    const R = W * 0.435;

    for (let py = 0; py < W; py++) {
      for (let px = 0; px < W; px++) {
        const dx = px - cx;
        const dy = py - cy;
        const dist = Math.hypot(dx, dy);
        const ang = Math.atan2(dy, dx);
        const rMod = R * (1 + h2 * Math.cos(2 * ang + p2) + h3 * Math.cos(3 * ang + p3));
        const u = dist / rMod;

        if (u > 1.05) continue;

        const nx = px / W, ny = py / W;
        const fbm = nLow(nx * 4.5, ny * 4.5) * 0.55
                  + nMid(nx * 11.0, ny * 11.0) * 0.30
                  + nFine(nx * 26.0, ny * 26.0) * 0.15;

        // Subtle directional pooling as if watercolor settled gently toward one edge
        const tilt = 0.85 + 0.30 * Math.cos(ang - tiltAngle);

        let edgeFade, density, edgeMix, maxAlpha;

        if (mode === 'vermilion_bloom') {
          // Soft wet pigment soaking outward into damp paper (no hard bullseye edge)
          edgeFade = u < 0.72 ? 1.0 : Math.max(0, Math.min(1, (1.02 - u) / 0.30));
          edgeFade = edgeFade * edgeFade * (3 - 2 * edgeFade);
          const body = 0.96 - 0.10 * u;
          density = Math.min(1.0, body * (0.86 + 0.22 * fbm));
          edgeMix = Math.min(1.0, 0.22 + (1 - fbm) * 0.28 + Math.pow(u, 2) * 0.22);
          maxAlpha = 0.90;
        } else if (mode === 'vermilion_blush') {
          // Pale damp full-circle blush present from :00
          edgeFade = u < 0.965 ? 1.0 : Math.max(0, Math.min(1, (1.02 - u) / 0.055));
          const rim = Math.exp(-Math.pow((u - 0.95) / 0.065, 2)) * (0.65 + 0.45 * fbm);
          density = Math.min(1.0, (0.58 + 0.18 * u) * (0.82 + 0.32 * fbm) + rim * 0.35);
          edgeMix = Math.min(1.0, rim * 0.65 + (1 - fbm) * 0.15);
          maxAlpha = 0.34;
        } else {
          // Elapsed hour risograph/watercolor wash with uneven organic capillary rim
          edgeFade = u < 0.965 ? 1.0 : Math.max(0, Math.min(1, (1.02 - u) / 0.055));
          const rimBand = Math.exp(-Math.pow((u - 0.945) / 0.068, 2)) * (0.55 + 0.55 * fbm) * tilt;
          const bodyProfile = 0.62 + 0.22 * Math.pow(u, 1.7);
          const gran = 0.76 + 0.42 * fbm;
          density = Math.min(1.0, bodyProfile * gran + rimBand * 0.38);
          edgeMix = Math.min(1.0, rimBand * 0.85 + (1 - fbm) * 0.18);
          maxAlpha = 0.72;
        }

        if (edgeFade <= 0) continue;

        const rCol = Math.round(rgb[0] * (1 - edgeMix) + edgeRgb[0] * edgeMix);
        const gCol = Math.round(rgb[1] * (1 - edgeMix) + edgeRgb[1] * edgeMix);
        const bCol = Math.round(rgb[2] * (1 - edgeMix) + edgeRgb[2] * edgeMix);
        const a = Math.round(255 * Math.min(1.0, edgeFade * density * maxAlpha));

        const idx = 4 * (py * W + px);
        data[idx] = rCol;
        data[idx + 1] = gCol;
        data[idx + 2] = bCol;
        data[idx + 3] = a;
      }
    }

    g.putImageData(img, 0, 0);
    exportPng(name, canvas, S, S);
  }

  for (const spec of cfg.inks) {
    renderInkStamp(spec.name, spec.rgb, spec.edgeRgb, spec.seed, 'wash');
  }

  renderInkStamp('vermilion_blush', [218, 66, 38], [156, 36, 20], 977, 'vermilion_blush');
  renderInkStamp('ink_vermilion',   [212, 52, 26], [134, 24, 14], 991, 'vermilion_bloom');

  // -------------------------------------------------------------------------
  // 3. Delicate hand-inked dark-crimson capillary contour for current hour
  {
    const S = cfg.stampSize;
    const { canvas, g } = makeCanvas(S, S, 2);
    const cx = S / 2, cy = S / 2;
    const R = S * 0.435;
    g.strokeStyle = 'rgba(84, 26, 18, 0.56)';
    g.lineWidth = 1.15;
    g.beginPath();
    g.arc(cx, cy, R, 0, Math.PI * 2);
    g.stroke();

    g.strokeStyle = 'rgba(186, 48, 24, 0.16)';
    g.lineWidth = 2.4;
    g.beginPath();
    g.arc(cx, cy, R - 1.2, 0, Math.PI * 2);
    g.stroke();

    exportPng('vermilion_rim', canvas, S, S);
  }

  // -------------------------------------------------------------------------
  // 4. Tiny vermilion ink bead for the exact minute on the perimeter dot ring
  {
    const { canvas, g } = makeCanvas(18, 18, 2);
    const cx = 9, cy = 9;
    g.fillStyle = 'rgba(242, 234, 220, 0.88)';
    g.beginPath();
    g.arc(cx, cy, 5.4, 0, Math.PI * 2);
    g.fill();

    g.fillStyle = '#C6321A';
    g.beginPath();
    g.arc(cx, cy, 3.8, 0, Math.PI * 2);
    g.fill();

    g.strokeStyle = 'rgba(66, 20, 14, 0.72)';
    g.lineWidth = 0.8;
    g.beginPath();
    g.arc(cx, cy, 3.8, 0, Math.PI * 2);
    g.stroke();

    exportPng('minute_bead', canvas, 18, 18);
  }

  // -------------------------------------------------------------------------
  // 5. Ambient minimal perimeter dots on black (ultra-low OPR)
  {
    const { canvas, g } = makeCanvas(450, 450, 2);
    for (let i = 0; i < 12; i++) {
      const a = (i * 30 - 90) * Math.PI / 180;
      const x = C + Math.cos(a) * cfg.rDot;
      const y = C + Math.sin(a) * cfg.rDot;
      const isCard = (i % 3 === 0);
      g.fillStyle = isCard ? 'rgba(218, 208, 192, 0.65)' : 'rgba(186, 176, 162, 0.36)';
      g.beginPath();
      g.arc(x, y, isCard ? 2.5 : 1.7, 0, Math.PI * 2);
      g.fill();
    }
    exportPng('ambient_dots', canvas, 450, 450);
  }

  // -------------------------------------------------------------------------
  // 6. Ambient thin coral-vermilion ring for the current hour
  {
    const S = cfg.stampSize;
    const { canvas, g } = makeCanvas(S, S, 2);
    const cx = S / 2, cy = S / 2;
    const R = S * 0.435;
    g.strokeStyle = 'rgba(224, 96, 68, 0.84)';
    g.lineWidth = 1.6;
    g.beginPath();
    g.arc(cx, cy, R, 0, Math.PI * 2);
    g.stroke();
    exportPng('ambient_ring', canvas, S, S);
  }

  // -------------------------------------------------------------------------
  // 7. Ambient minute bead
  {
    const { canvas, g } = makeCanvas(18, 18, 2);
    g.fillStyle = 'rgba(232, 108, 78, 0.88)';
    g.beginPath();
    g.arc(9, 9, 3.4, 0, Math.PI * 2);
    g.fill();
    exportPng('ambient_bead', canvas, 18, 18);
  }

  return images;
}"""


def build_xml() -> str:
    stamp_elements = []
    for h in range(24):
        x, y, size = hour_layout(h)
        ink = hour_ink(h)
        if h >= 20:
            alpha_expr = (
                f"([HOUR_0_23] &gt; {h}) ? round(34 + 206 * pow(0.875, [HOUR_0_23] - {h})) : "
                f"(([HOUR_0_23] &lt;= 4) ? round(38 * pow(0.68, [HOUR_0_23] + {24 - h})) : 0)"
            )
        else:
            alpha_expr = (
                f"([HOUR_0_23] &gt; {h}) ? round(34 + 206 * pow(0.875, [HOUR_0_23] - {h})) : 0"
            )
        stamp_elements.append(
            f'      <PartImage x="{x}" y="{y}" width="{size}" height="{size}" alpha="0" blendMode="MULTIPLY">\n'
            f'        <Transform target="alpha" value="{alpha_expr}" />\n'
            f'        <Image resource="{ink}" />\n'
            f'      </PartImage>'
        )

    def lookup_expr(values: list[int]) -> str:
        expr = str(values[-1])
        for h in range(len(values) - 2, -1, -1):
            expr = f"([HOUR_0_23] == {h} ? {values[h]} : {expr})"
        return expr

    v_xs = [round(hour_layout(h)[0] + hour_layout(h)[2] / 2.0 - STAMP_SIZE / 2.0) for h in range(24)]
    v_ys = [round(hour_layout(h)[1] + hour_layout(h)[2] / 2.0 - STAMP_SIZE / 2.0) for h in range(24)]
    cur_x_expr = lookup_expr(v_xs)
    cur_y_expr = lookup_expr(v_ys)

    # Organic wet ink bloom inside the damp blush (0.48 at :00 -> 1.02 at :59)
    bloom_scale = "(0.48 + 0.54 * pow([MINUTE_SECOND] / 60.0, 0.68))"
    bloom_alpha = "round(188 + 64 * ([MINUTE_SECOND] / 60.0))"
    minute_angle = "([MINUTE_SECOND] * 6)"

    return f'''<?xml version="1.0" encoding="utf-8"?>
<WatchFace width="450" height="450" clipShape="CIRCLE">
  <Metadata key="CLOCK_TYPE" value="ANALOG" />
  <Metadata key="PREVIEW_TIME" value="16:40:00" />
  <Scene backgroundColor="#000000">
    <!-- Active cotton-rag paper dial with irreversible ink-wash accumulation -->
    <Group name="active_scene" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0" />

      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="paper" />
      </PartImage>

      <!-- 24 elapsed hour stamps accumulating via MULTIPLY overprinting -->
{chr(10).join(stamp_elements)}

      <!-- Current hour: damp vermilion blush + wet pigment blooming outward -->
      <Group name="current_hour_stamp" x="0" y="0" width="{STAMP_SIZE}" height="{STAMP_SIZE}">
        <Transform target="x" value="{cur_x_expr}" />
        <Transform target="y" value="{cur_y_expr}" />
        <PartImage x="0" y="0" width="{STAMP_SIZE}" height="{STAMP_SIZE}" blendMode="MULTIPLY">
          <Image resource="vermilion_blush" />
        </PartImage>
        <PartImage x="0" y="0" width="{STAMP_SIZE}" height="{STAMP_SIZE}" pivotX="0.5" pivotY="0.5" blendMode="MULTIPLY">
          <Transform target="scaleX" value="{bloom_scale}" />
          <Transform target="scaleY" value="{bloom_scale}" />
          <Transform target="alpha" value="{bloom_alpha}" />
          <Image resource="ink_vermilion" />
        </PartImage>
        <PartImage x="0" y="0" width="{STAMP_SIZE}" height="{STAMP_SIZE}" blendMode="MULTIPLY">
          <Image resource="vermilion_rim" />
        </PartImage>
      </Group>

      <!-- Subtle vermilion pinpoint bead on the 12-dot margin for exact minutes -->
      <Group name="minute_bead_rot" x="0" y="0" width="450" height="450" pivotX="0.5" pivotY="0.5">
        <Transform target="angle" value="{minute_angle}" />
        <PartImage x="216" y="16" width="18" height="18">
          <Image resource="minute_bead" />
        </PartImage>
      </Group>
    </Group>

    <!-- Ambient pure-black minimal outline of current hour & minute bead -->
    <Group name="ambient_scene" x="0" y="0" width="450" height="450" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255" />

      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="ambient_dots" />
      </PartImage>

      <Group name="ambient_hour_ring" x="0" y="0" width="{STAMP_SIZE}" height="{STAMP_SIZE}">
        <Transform target="x" value="{cur_x_expr}" />
        <Transform target="y" value="{cur_y_expr}" />
        <PartImage x="0" y="0" width="{STAMP_SIZE}" height="{STAMP_SIZE}">
          <Image resource="ambient_ring" />
        </PartImage>
      </Group>

      <Group name="ambient_minute_rot" x="0" y="0" width="450" height="450" pivotX="0.5" pivotY="0.5">
        <Transform target="angle" value="{minute_angle}" />
        <PartImage x="216" y="16" width="18" height="18">
          <Image resource="ambient_bead" />
        </PartImage>
      </Group>
    </Group>
  </Scene>
</WatchFace>
'''


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    cfg = {
        "rDot": R_DOT,
        "stampSize": STAMP_SIZE,
        "inks": [
            {"name": name, "rgb": list(rgb), "edgeRgb": list(edge), "seed": seed}
            for name, rgb, edge, seed in INK_SPECS
        ],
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
