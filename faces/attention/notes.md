# Attention

The question behind this face was what a clock takes from you when
you ask it for the time. The act of reading has to change the answer.
A short glance buys you the hour and minute. Stay with it and you
gradually lose that information. What you get in exchange is a count
of the seconds you just spent.

Four digits make the first four strokes possible. The fifth stroke
turns them into a tally. It travels across all four places, where a
colon used to separate hours from minutes. At six seconds the watch
returns to civil time. Tap to make the exchange again.

## Performance

The trigger is visibility or a tap. There is no gaze detection or
stored history. Ambient keeps the quiet 24-hour print and hides the
animation. On the web, tap the canvas to replay if the page has been
open longer than six seconds.

Run `python3 faces/attention/generate.py` with NumPy, Pillow with WebP
support, and URW Base 35 installed. The generator prints the figures
from Nimbus Sans Narrow Bold. The lossless WebP contains the black
erasures and vermilion strokes only. The four figures behind them
follow local time throughout, including across midnight.

The picker captures 18:42 after two strokes. The looping preview in
`previews/` samples the canonical XML at each animation frame. On the
watch the piece runs once per trigger.
