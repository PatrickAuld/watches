# Palimpsest

Traditional clocks erase the past to show the present: once the hand leaves 2:00 for 3:00, 2:00 vanishes without a trace. Lived time is cumulative and irreversible—every hour leaves a stain, a tint, a memory that overlaps what came before.

## How it reads

- **Accumulation (the weight of the day):** At midnight, the warm cotton-rag paper begins nearly bare, holding only whisper-faint bleached ghosts of yesterday's final hours (20:00–23:00) that dissolve by dawn. Each completed hour stamps a translucent pigmented wash onto the dial and stays there for the rest of the day, fading softly as it ages (`34 + 206 * 0.875^(H - h)`).
- **AM & PM overprinting:** Morning hours (`00..11`) stamp along an inner pass (`r ≈ 113 px`), while afternoon and evening hours (`12..23`) overprint slightly outward (`r ≈ 124 px`) using `MULTIPLY` blending—so afternoon Prussian blue and sienna mix naturally over faded morning ochre and sage like real risograph ink.
- **Current hour & minute:** The current hour is always the single vivid **vermilion** impression. At `:00`, its crisp dark-crimson rim lands on the paper with a small wet pool of pigment at its center; over the sixty minutes, the vermilion blooms smoothly outward (`scale 0.34 → 1.00`) until it fills the ring at `:59`. A tiny vermilion ink drop glides along the twelve engraved graphite margin dots (`r = 200 px`) for the exact minute.
- **Ambient mode:** Drops the paper and accumulated washes to pure `#000000`, keeping only the twelve subtle pale dots, a thin coral outline of the current hour's ring, and the dimmed minute drop.

## Palette arc

| Hours | Pigment |
| --- | --- |
| 00–02 | Pre-dawn indigo-slate |
| 03–05 | Misty blue-grey |
| 06–08 | Warm ochre |
| 09–11 | Botanical sage |
| 12–14 | Terracotta |
| 15–17 | Prussian blue |
| 18–20 | Burnt sienna |
| 21–23 | Twilight plum-indigo |
| Now | Fresh cinnabar-vermilion |

## Regenerating

```bash
python3 faces/palimpsest/generate.py
```
