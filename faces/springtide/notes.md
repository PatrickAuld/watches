# Springtide

The sea surface at night, with the time carried by two wave trains
crossing it.

## December 2026: first version

- **The waves.** A slow golden swell completes one turn every twelve
  hours; a fast silver ripple completes one every hour. Both are
  rotating spiral waves around the dial centre, the way a real tide
  rotates around an amphidromic point. They wind in opposite
  directions -- the swell clockwise inward, the ripple counter-clockwise
  -- so the swell's crest travels outward and the ripple's inward, and
  the two trains genuinely cross.
- **Reading it.** Each train has one crest (angular mode 1), so each
  meets the fixed rim at exactly one point. That point is the phase:
  the gold breaker is the hour, the silver breaker the minutes, read
  against a rim of sixty ticks with the hours longer. No numerals, no
  hands. The sample time is 10:09.
- **Interference.** Where crest meets crest the water flares into a
  bright diamond. The crossings are exact, not approximated: they form
  a ladder of radii that slides inward as the minute crest laps the
  hour crest, about six on the dial at once. At 12:00 the first
  crossing sits on the rim, under both breakers.
- **The moon.** Flare brightness and size, and the swell's glow, follow
  the spring-neap cycle (14.77 days, from the moon's age). Springs at
  new and full moon flare wide; the neaps at the quarters are quiet.
  Because the fortnight does not divide twelve hours, the face never
  repeats exactly.
- **Ambient.** Sea, glow and flares go; the two crests and their
  breakers stay, dimmed, with the tick rim.

## Source and validation

`generate_xml.py` uses CairoSVG to rasterize each fixed glow, crest, and
ambient spiral into its own 450×450 PNG. The canonical XML retains the
hour and minute rotations, lunar brightness, and live flare positions.
Regenerate the XML and assets together after editing the generator.
The face stays `draft` pending testing on a physical watch.
