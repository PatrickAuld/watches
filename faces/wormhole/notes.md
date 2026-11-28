# Wormhole

An analog face whose hands are alive: braids of slender, ringed worms that
slither around one another, anchored by voids that tick. Two palettes,
Abyssal and Spore.

## November 2026: first build

Patrick's brief: an analog clock whose hands are made of voids and worm-like
creatures that slither and crawl around each other, staying close to where
the hands should be and evolving as they move. All the hands tick, and the
voids have to jump to the new position. Eerie, sci-fi, organic and flowing.
He approved concept stills first (an "abyssal" palette with a "spore"
alternative), then asked for the implementation.

## November 2026: polish and Spore

Patrick found the first build "a little campy" and asked for the Spore
palette. The campy parts were the cartoon heads (a ringed maw and three
feelers with glowing bulbs), neon pink-white photon rings with bright violet
accretion swirls, chunky glowing marker dots, bead-necklace bodies with
black outlines, and a bright red zigzag for seconds. The polish pass:

- **Worms** are slimmer and lit from within: soft-shouldered segments that
  melt into one tube with a faint ring at each segment, low contrast, and a
  body that is thin where it leaves the hub, fullest a third of the way out
  and tapering to a blunt tip. No heads.
- **Voids** are mostly darkness: a wide gradient of swallowed light, one
  hair-thin photon ring a little brighter on one side, and faint inflowing
  filaments that turn slowly (a few degrees a second instead of tens).
- **Dial**: hairline ticks (longer at the quarters) and pinpricks instead of
  glowing dots, a dimmer nebula, finer veins, fewer and fainter motes.
- **Ticks** keep their structure but whisper: a thinner ripple, a fainter
  scar and a finer smear of motes.
- **Second hand**: two hair-thin filaments in deep crimson (amber in Spore).
- **Spore** is the second palette: lichen-green hour worms, bone minute
  worms, an amber second filament and amber-rimmed voids on olive-black.

## The face

- **Reading it.** Time is read from the voids. The hour void (r 112) is the
  largest, the minute void sits at r 170 and the small second void at r 190,
  just inside the ticks. A smaller void sits along each of the hour and
  minute hands, and a void at the hub is where the worms emerge.
- **The worms.** Three worms braid along the hour hand, three along the
  minute hand, each strand a slightly different shade, and two filaments
  along the second hand. They cross over and under each other; strands at
  the back of the braid sink into the murk.
- **How they move.** A slow wave runs down each body so the worm swims
  outward against it. Segments bunch and stretch (peristalsis), each worm
  creeps in and out along the hand, tails curl, and the amplitude breathes.
  The worms of a braid run at slightly different rates, so the braid
  re-plaits itself over about ten minutes and never repeats within the hour.
- **The tick.** Voids snap; worms follow. Every second the old second void
  collapses into a fading scar, a faint smear of motes crosses the arc, and
  the void opens at the next mark (with a little overshoot) inside a ripple.
  The second worms surge after it with an ease-out-back, overshoot and
  settle, and their slither spikes and calms. The minute hand does the same
  at each minute change; the hour void opens too, and its worms flinch half
  a degree.
- **The abyss.** Near-black nebula and dust, faint veins that turn once an
  hour and breathe, and motes that spiral slowly into the hub.
- **Ambient.** Everything alive goes. What's left is the hour and minute
  worms as still, dim filaments (no expressions), the voids, and dimmed
  ticks.

![Abyssal, 10:09:32](previews/default.png)
![Spore, 10:09:32](previews/spore.png)
![Abyssal motion, 10:09:31–37](previews/motion.webp)
![Spore motion](previews/motion-spore.webp)
![Second jump](previews/second-jump.png)
![Minute change: 10:10:00.15 and .50](previews/minute-jump.png)
![Four times, both palettes](previews/times.png)
![Ambient, both palettes](previews/ambient.png)

## Source

`generate_assets.py` paints every sprite once per palette in `assets/`
(`wormhole_<part>_<palette>.png`; run it first). `generate_xml.py` writes
`watchface.xml` and `strings.xml` and imports the shared geometry and
palettes from it. Edit the generators, then rerun both.

- **Palettes.** One `ListConfiguration` (`wormhole_palette`) with a flavor
  per palette. Each `ListOption` holds one Group with the whole scene built
  from that palette's sprites and colours; this is the scene-level pattern
  Radial Moiré already runs on the watch, and the one the site preview
  supports. Adding a palette is one entry in `PALETTES`.
- **Clock.** `T = [SECONDS_SINCE_EPOCH] % 3600 + [MILLISECOND] / 1000`.
  Every rate is a whole number of cycles per hour, so the wrap at 3600 s is
  seamless.
- **A worm** is `beads` segment sprites from r0 to its tip. Segment i has a
  lateral offset `A env(s) J (sin(k r + phi + w1 T) + 0.28 sin(k2 r + phi2 -
  w2 T)) (1 + 0.3 sin(phi3 + w3 T)) + curl`, and a radial offset for
  peristalsis, creep and the tail curl. `J` is the tick jolt. Worms of a
  hand share k and are offset by 2 pi / n, which makes the braid. Segments
  are drawn at 1.4x the body width because their soft shoulder is clear.
- **Over and under.** Depth is `cos` of the main phase. Each segment is
  emitted twice: a deep copy (darkened sprite) drawn first and switched on
  while depth < 0.3, and a lit copy drawn after every deep copy that fades
  in from depth -0.1.
- **Hands.** Void groups turn in ticks (`[SECOND] * 6`, `[MINUTE] * 6`,
  `([HOUR_0_23] % 12) * 30 + [MINUTE] * 0.5`). Worm groups turn to the
  previous tick plus `easeOutBack(u)` of a step, u over 420 ms for seconds
  and 950 ms for the minute change.
- **Second worms** are chained round-capped `Line`s (dark sheath, lit core)
  with transformed endpoints.
- Every moving sprite is a `PartImage` inside a `Group` that carries the
  transforms. Group transforms are what the promoted faces already run on
  the watch, and the vendored wff-web ignores transforms on `PartImage`
  (the first renders showed every worm frozen at T = 0 because of this).
  wff-web also treats a scale of exactly 0 as unset, so the collapsing
  void never goes below 0.02. A `ListOption` may hold only one child.
- Layout attributes are integers and the XML validates against the official
  WFF v4 XSD (XSD 1.1 via `xmlschema`). About 1.3 MB for both palettes; per
  palette 469 images, 274 lines and 1,767 transforms; the longest
  expression is about 430 characters.

Previews are wff-web renders of the canonical XML (headless Chrome, UTC).

## Device checks still needed

It stays `draft` until it has run on the watch.

- **Frame rate.** About 360 segment groups each carry x, y and alpha
  expressions. If it stutters, reduce in this order: drop the halos
  (`halo_layer`), cut `beads` (hour 26 → 20, minute 34 → 26), then make the
  braids two worms each.
- That the unselected palette costs nothing at runtime (the whole scene is
  duplicated in the XML), and that switching palettes in the editor is quick.
- That `[MILLISECOND]`-driven ripples, scars and smears land on the tick
  and not a frame late.
- That ambient shows the still tip voids (the live ones are mid-pop at
  second 0, which is when ambient renders) and that its lit-pixel load is
  acceptable.
- That groups with alpha 0 cost nothing (back/front copies switch off half
  the segments at any moment).
