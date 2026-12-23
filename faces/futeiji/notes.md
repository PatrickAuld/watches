# Futeiji

Time as daylight shared out. Futeiji (不定時法, "unfixed hours") is the
system Japan kept until 1873: the day from sunrise to sunset is divided into
six hours and the night from sunset to sunrise into six more. A winter day
hour is short and a winter night hour long; in summer it is the other way
round. The face challenges the idea that an hour has a fixed length.

## December 2026: first version

From the nightly proposal of December 22, built at Patrick's request.

![10:09](preview.png)

### Reading the face

- **The pillar.** Twelve plates from top to bottom, one Edo day from sunrise to
  the next sunrise. The six amber plates are the day hours, the six indigo
  plates the night hours. The pillar's length is always the same, so the
  boundary between amber and indigo slides with the seasons and the plates
  are re-spaced each day.
- **The pointer.** The red pointer moves steadily down the pillar. The plate it
  sits in is the present Edo hour; its zodiac name on the left is lit.
- **Counts.** Each plate shows its Edo count: 6 at sunrise (明け六つ), then 5,
  4, 9 at noon, 8, 7; 6 again at sunset (暮れ六つ), then 5, 4, 9 at midnight,
  8, 7. Temple bells struck these counts.
- **Names.** Rabbit, Dragon, Snake, Horse, Sheep and Monkey from sunrise;
  Rooster, Dog, Boar, Rat, Ox and Tiger from sunset.
- **Clock time.** Beside the pointer, with the name of the Edo hour under it.
  Each plate's start time by the clock is printed to its right, so the
  unequal lengths can be read directly. The captions at top and bottom give
  today's day hour and night hour in minutes.

### Design choices where the proposal left room

- **Sunrise and sunset, not twilight.** Historical practice often counted the
  day from first light (about civil dawn), which makes day hours a little
  longer. The face uses sunrise and sunset because they are what people
  recognise.
- **Location.** Watch Face Format has no location source, so the face uses
  Alameda, California, like Daymark and Sundial II. Elsewhere the plates
  will be off by however much local sunrise and sunset differ from Alameda's.
- **The Edo day starts at dawn.** Before sunrise the pillar still shows the
  previous day: the night that began at yesterday's sunset.
- **Time zone.** Solar times are computed in UTC; the watch's own offset (from
  its clock against the epoch) converts the plate times, so daylight saving
  is handled without a table.
- **Ambient.** Black ground. Plate outlines stay faintly, the present plate a
  little brighter, with the present hour's name, the pointer and the clock.

### Implementation

`python3 faces/futeiji/generate_xml.py` writes the canonical XML. The solar
model is Daymark's (USNO approximate coordinates, −0.833° altitude), kept as
References encoded in the rotation of tiny sources behind the ground.
`node faces/futeiji/test_edo.mjs` checks reference sunrise and sunset and,
for a full year at ten-minute steps, that the pointer always sits in the plate
that names the hour. The picker image shows 10:09 on December 22, 2026.

### To check on the watch

- That the serif names and counts stay legible on the shortest plates
  (summer nights and winter days, about 23 px tall).
- That the pointer and plate boundaries move at the expected times around
  sunrise and sunset.
