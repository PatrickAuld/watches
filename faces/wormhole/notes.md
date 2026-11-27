# Wormhole

An analog face whose hands are alive: braids of segmented, glowing worms
that slither around one another, anchored by voids that tick.

## November 2026: first build

Patrick's brief: an analog clock whose hands are made of voids and worm-like
creatures that slither and crawl around each other, staying close to where
the hands should be and evolving as they move. All the hands tick, and the
voids have to jump to the new position. Eerie, sci-fi, organic and flowing.
He approved concept stills first (an "abyssal" palette with a "spore"
alternative), then asked for the implementation.

- **Reading it.** Time is read from the voids. Each hand ends in a black
  void with a violet photon ring: the hour void is the largest (r 112), the
  minute void sits at r 170 and the small second void at r 190, just inside
  sixty spore markers on a membrane rim. Smaller voids sit along the hour
  and minute hands, and a large void at the hub is where the worms emerge.
- **The worms.** Three teal/jade worms braid along the hour hand, three pale
  cyan worms along the minute hand, and two thin red filaments along the
  second hand. Each worm is a chain of segments with a glowing spine and a
  fine dark rim (so it reads as ringed, like an annelid), ending in a head
  with a dark maw and three luminous feelers. The worms cross over and under
  each other, and the strands at the back of the braid sink into the murk.
- **How they move.** A slow wave runs down each body so the worm swims
  outward against it. Segments bunch and stretch (peristalsis), each worm
  creeps in and out along the hand, tails curl, and the amplitude breathes.
  The worms of a braid run at slightly different rates, so the braid
  re-plaits itself over about ten minutes and never repeats within the hour.
- **The tick.** Voids snap; worms follow. Every second the old second void
  implodes into a fading scar, a spray of motes streaks along the arc it
  crossed, and the void blooms at the next mark (with a little overshoot)
  inside a shockwave ring. The second worms surge after it with an
  ease-out-back, overshoot and settle, and their slither spikes and calms.
  The minute hand does the same at each minute change; the hour void blooms
  too, and its worms flinch half a degree.
- **The abyss.** Dark indigo nebula, dust, faint membrane veins that rotate
  once an hour and breathe, and motes that spiral slowly into the hub.
- **Ambient.** Everything alive goes: the background, glows, swirls, second
  hand and effects. What's left is the hour and minute worms as still, dim
  filaments (no expressions), the voids as rings, and dimmed markers.

![10:09:32](previews/default.png)
![Motion, 10:09:31–37](previews/motion.webp)
![Second jump](previews/second-jump.png)
![Minute change: 10:10:00.15 and .50](previews/minute-jump.png)
![Four times](previews/times.png)
![Ambient](previews/ambient.png)

## Source

`generate_assets.py` paints every sprite in `assets/` (run it first);
`generate_xml.py` writes `watchface.xml` and imports the shared geometry
from it. Edit the generators, then rerun both.

- **Clock.** `T = [SECONDS_SINCE_EPOCH] % 3600 + [MILLISECOND] / 1000`.
  Every rate is a whole number of cycles per hour, so the wrap at 3600 s is
  seamless.
- **A worm** is `beads` segment sprites from r0 to its tip. Segment i has a
  lateral offset `A env(s) J (sin(k r + phi + w1 T) + 0.28 sin(k2 r + phi2 -
  w2 T)) (1 + 0.3 sin(phi3 + w3 T)) + curl`, and a radial offset for
  peristalsis, creep and the tail curl. `J` is the tick jolt. Worms of a
  hand share k and are offset by 2 pi / n, which makes the braid.
- **Over and under.** Depth is `cos` of the main phase. Each segment is
  emitted twice: a deep copy (darkened sprite) drawn first and switched on
  while depth < 0.3, and a lit copy drawn after every deep copy that fades
  in from depth -0.1. Heads point along `atan` of the main wave's slope.
- **Hands.** Void groups turn in ticks (`[SECOND] * 6`, `[MINUTE] * 6`,
  `([HOUR_0_23] % 12) * 30 + [MINUTE] * 0.5`). Worm groups turn to the
  previous tick plus `easeOutBack(u)` of a step, u over 420 ms for seconds
  and 950 ms for the minute change.
- **Second worms** are chained round-capped `Line`s (dark sheath, bright
  core) with transformed endpoints.
- Every moving sprite is a `PartImage` inside a `Group` that carries the
  transforms. Group transforms are what the promoted faces already run on
  the watch, and the vendored wff-web ignores transforms on `PartImage`
  (the first renders showed every worm frozen at T = 0 because of this).
  wff-web also treats a scale of exactly 0 as unset, so the collapsing
  void never goes below 0.02.
- Layout attributes are integers and the XML validates against the official
  WFF v4 XSD (XSD 1.1 via `xmlschema`). About 650 KB: 514 groups, 480
  images, 274 lines, 1,797 transforms; the longest expression is about 430
  characters.

Previews are wff-web renders of the canonical XML (headless Chrome, UTC).

## Device checks still needed

It stays `draft` until it has run on the watch.

- **Frame rate.** About 360 segment groups each carry x, y and alpha
  expressions. If it stutters, reduce in this order: drop the halos
  (`halo_layer`), cut `beads` (hour 26 → 20, minute 34 → 26), then make the
  braids two worms each.
- That `[MILLISECOND]`-driven pops, scars and shockwaves land on the tick
  and not a frame late.
- That ambient shows the still tip voids (the live ones are mid-pop at
  second 0, which is when ambient renders) and that its lit-pixel load is
  acceptable.
- That groups with alpha 0 cost nothing (back/front copies switch off half
  the segments at any moment).

## Ideas not built yet

- The "spore" palette from the concept stills (sickly green and amber) as a
  second style. It needs a second sprite set; `generate_assets.py` already
  takes colours as parameters.
