# Quotient

Use the watch face editor to set a valid Gregorian birth date and time in UTC, including the historical offset at birth. The public preview uses 2000-01-01 00:00 UTC. The five settings deliberately keep personal data out of source control. Years run from 1928 through 2025.

The readout is 144,000 divided by elapsed minutes, rounded to seven decimal places. A day here is always 24 hours. The expression counts from March 1, 1928 (15,281 days before the Unix epoch), moving January and February to the end of the preceding year so leap days fall at year end. A four-year leap cycle holds throughout the selectable interval.

The gradient follows local wall time, dropping 0.3125 design pixels per minute. It passes the center at noon and refills at local midnight. The broad gold wedge tracks the hour continuously in minute steps. The longer ivory wedge marks minutes and fits inside the gold base at conjunction. Ambient removes the gradient and retains both hands and the percentage.

## A life in days

Keep the percentage visually primary, with the ordinal beneath it. The original gradient and digits felt impersonal. Each completed 24-hour interval now contributes a point to the intertwined streams, with one sun for the day in progress. This counter advances at the UTC birth minute, independently of the local midnight reset. Ambient keeps the two threads and a ringed point on black.

The elapsed angle stores completed days divided by 200. Rounding back to whole days gives the count for 16 binary layers. Each layer contains exactly its weight in points, which can overlap. A carry redistributes points. Each layer drifts a few degrees over the local day in minute steps. No per-point watch transforms are needed.

Run `python faces/quotient/export.py` with Playwright and Chromium to regenerate the geometric assets. Set CHROMIUM to use a local browser executable. Render the canonical XML at 10:09 with default settings for the picker.
