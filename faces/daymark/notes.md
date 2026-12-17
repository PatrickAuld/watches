# Daymark

The fixed amber line marks the end of the current solar phase. During daylight
it marks sunset. At night it marks the upcoming sunrise. The waterline travels
from the foreground to the horizon each phase. The contours below it fall into
shadow as the hours pass.

The bright hour number belongs to the last whole-hour contour. The lit dot on
the sounding line shows the waterline's progress between that contour and the
next one, with the minute printed beside the waterline. At sunrise or sunset
between whole hours, the corresponding end of the sounding line meets the
foreground or horizon. The hour stays readable during those partial intervals.

The solar model uses the US Naval Observatory's approximate solar coordinates
and an apparent sunrise/sunset altitude of −0.833°. The model computes events for
Alameda, California, as on Sundial II. It uses yesterday's sunset before dawn
and tomorrow's sunrise after dusk. The contours label civil hours in the watch's
local timezone. The projection blends linear and cubic depth according to the
phase length, increasing the compression toward the horizon on shorter days.

The same solar coordinates drive the clear-sky colors. The sky shifts gradually
with the Sun's elevation, with a peach horizon at dawn, a warmer coral horizon
at dusk, and cooler colors through twilight. The lighting crossfades through
sunrise and sunset as the waterline resets for the next solar phase.

The canonical XML is generated with `python3 faces/daymark/generate_xml.py`.
Solar calculations use on-screen reference sources behind the seascape, so the
watch does not discard offscreen intermediate values. Run
`node faces/daymark/test_solar.mjs` to check transitions and reference ranges.
The picker image shows 10:09 on December 11, 2026 in Alameda.
