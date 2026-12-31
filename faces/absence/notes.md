# Absence

Daily watch-face idea from 2026-12-28; Patrick asked to build it
2026-12-30 ("Build Absence. It has to look as stunning as your
gallery."). The gallery sample (10:09: deep indigo nautical chart,
diagonal pale searched lanes, large amber contour refuge upper
right, smaller one lower left, short ivory lane probing the large
refuge from the southwest) is the design target.

## Reading the time

- Hour: concentration. Searched lanes sweep the chart dark
  (fraction searched ≈ hour/12), refuges are eliminated one by
  one (8 at midnight → 2 at 10 → 1 at 11), and survivors burn
  fiercer as probability renormalises onto them.
- Minutes: the ivory search lane lengthening into that hour's
  refuge, sqrt(minutes) growth, reaching the core on the hour.

## Implementation

generate_xml.py keys every alpha transform off PHI, the search
progress in degrees. Shipped as vector contour/glow art because
the GitHub connector push is UTF-8-only and rejects PNGs (same
blocker as Heartwood v2); make_assets.py + assets/ hold a
PIL-painted version that renders near-identically, ready if a
binary push path opens. Status draft until device validation.
