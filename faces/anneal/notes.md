# Anneal

The reference at 10:09 has nine copper fields meeting a pale inclusion just below and right of center. Preserve the uninterrupted metal surface, directional brushing, hot seams and absence of hands or type.

The local clock selects 120, 91, 69, 52, 40, 31, 24, 19, 15, 12, 9 or 6 base crystals starting at midnight and noon. These are hourly snapshots. Removing Voronoi sites lets neighboring crystals expand while retaining their finish. The gold inclusion occupies a junction, contracts linearly in width from minute 1 to 59 and disappears at minute 0. Its size is relative to the surrounding grains. The dial gives an approximate visual reading.

Ambient keeps the boundaries on black and dims the inclusion. The only clock inputs change once a minute or less. Run `python faces/anneal/generate.py` with NumPy, SciPy and Pillow to rebuild the XML and baked assets. Refresh the picker preview at 10:09 if the artwork changes.

## Checking the cycle

Compare 10:01, 10:09, 10:30 and 10:59 against 10:00. The five seams beneath the gold grain should be progressively exposed without moving the surrounding brush marks. At 11:00 three copper grains are absorbed. At 12:00 the field resets. The same sequence repeats in the evening.

For a rough reading, compare the grain's width to its full span at the beginning of that hour. At quarter past it retains about 78%, at half past 55%, and at quarter to 33%. Read width across the same two edges, since area decreases faster.
