# Watch face performance audit

The audit covers all 23 canonical WFF v4 faces, including drafts. The baseline is `watches` commit `a9ac6a4`. The source profiler, Chromium workload replay, and signed resource-only APK preflight come from the same `wff_web` revision that the gallery vendors. [Pinned tool version](https://github.com/PatrickAuld/wff_web/tree/9201d2af6749cd39230c777e7e822da5c199cbae)

## Changes

- Springtide draws its fixed spiral glow and crest layers from six PNGs. WFF still drives rotation, lunar brightness, and the moving flares. The XML shrank from 13,722 elements to 578.
- Arachne Meridian and Arachne Nocturne draw completed turns from cropped bitmaps and keep drawing the individual fading spans at the weaving front. The source inventory includes both branches, so its declared expression count increases even though fewer spans are painted during replay.
- Scanimation shares each moving sheet and mask across frames and crops the hour windows and hand cap. Subsecond-dependent fields fell from 349 to 173.
- SplitFlap skips old flaps after the minute ripple, and its re-encoded WebP files have identical decoded RGBA frames and durations. The original encoding failed in Google's memory evaluator.
- Perihelion rotates its whole tail with one expression and uses the WFF `Rectangle` tag for its sparkle crosses. Required group names and integer positions repaired WFF v4 validation for Arachne Nocturne, Heartwood, and Penrose Gear Train.
- The gallery loads and paints thumbnails as they come into view. Gallery and face pages skip duplicate paints within a second for scenes driven by whole-second inputs. Time and appearance controls still refresh the face, and subsecond animation retains its existing cadence.

## Results by face

The columns show Canvas paint calls at 480×480 before and after the changes. **Steady** is the subsecond sample before rollover. **Peak** is the largest count at any step, including rollover and ambient. Both include offscreen Canvas calls. Memory is Google's estimated active and ambient footprint for the post-audit resource-only APK, in MiB.

| Face | Steady calls | Peak calls | Active MiB | Ambient MiB |
| --- | ---: | ---: | ---: | ---: |
| apiary | 87 | 134 | 3.11 | 0.77 |
| arachne-meridian | 1,256 → 617 | 1,256 → 617 | 2.77 | 0.77 |
| arachne-nocturne | 1,205 → 134 | 1,205 → 134 | 3.49 | 0.77 |
| book-of-hours-ii | 174 | 175 | 5.38 | 0.77 |
| book-of-hours | 176 | 177 | 3.76 | 0.77 |
| crosshatch | 40 | 40 | 5.41 | 0.77 |
| hadal | 307 | 307 | 0.78 | 0.77 |
| heartwood | 11 | 16 | 1.72 | 0.77 |
| interfence-morph | 283 | 283 | 0.77 | 0.77 |
| non-circular-gears | 14 | 14 | 4.26 | 0.77 |
| pendulum | 79 | 79 | 0.00 | 0.77 |
| penrose-gear-train | 80 | 80 | 14.27 | 0.77 |
| perihelion | 923 → 945 | 923 → 945 | 0.00 | 0.77 |
| radar | 222 | 222 | 3.09 | 0.77 |
| radial-moire | 25 | 25 | 5.41 | 0.77 |
| scanimation | 17 | 17 | 37.76 | 0.77 |
| split-flap | 599 → 371 | 888 | 33.99 | 0.77 |
| springtide | 6,079 → 235 | 6,079 → 235 | 3.09 | 0.77 |
| sundial-ii | 88 | 88 | 0.00 | 0.77 |
| sundial | 26 | 26 | 0.77 | 1.93 |
| syzygy | 298 | 298 | 0.00 | 0.77 |
| thread-portrait | 1,038 | 1,041 | 6.06 | 0.77 |
| wormhole | 405 | 411 | 3.24 | 0.77 |

All 23 faces passed Google’s WFF v4 schema validation, bitmap decoding, and APK preflight within the 100 MiB active and 10 MiB ambient budgets. The browser replay passed at 426×426 and 480×480, and all 23 gallery thumbnails and face pages rendered in Chromium. Scanimation and SplitFlap matched the baseline pixel for pixel in the three sampled screenshots. The prerendered spiral artwork in Springtide and the Arachne faces can differ in antialiasing from the original vectors.

Cloud browser frame times vary with the host, so the table reports paint counts. Thread Portrait still has the largest paint count at rollover. Physical-watch frame pacing and battery use remain unverified.

## Reproduce

From the pinned `wff_web` checkout, install dependencies, build the renderer, and run the source and browser workloads against the `watches` checkout.

```bash
watches=/path/to/watches
python3 -m pip install 'Pillow>=10,<14'
pnpm install --frozen-lockfile
pnpm build
pnpm exec playwright install chromium
mkdir -p /tmp/watches-audit/source
for face in "$watches"/faces/*; do
  python3 scripts/source_profile.py "$face" --output "/tmp/watches-audit/source/${face##*/}.json"
done
pnpm preview:face --workload --size 480 --output /tmp/watches-audit/browser "$watches"/faces/*
```

The APK preflight also requires Java, Android SDK 36 build tools, the pinned Google validator and memory evaluator, and a debug keystore. [Preflight and physical-watch profiling commands](https://github.com/PatrickAuld/wff_web/blob/9201d2af6749cd39230c777e7e822da5c199cbae/docs/native-performance.md)
