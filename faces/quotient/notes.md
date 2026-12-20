# Quotient

Use the watch face editor to set a valid Gregorian birth date and time in UTC, including the historical offset at birth. The public preview uses 2000-01-01 00:00 UTC. The five settings deliberately keep personal data out of source control. Years run from 1928 through 2025.

The readout is 144,000 divided by elapsed minutes, rounded to seven decimal places. A day here is always 24 hours. The expression counts from March 1, 1928 (15,281 days before the Unix epoch), moving January and February to the end of the preceding year so leap days fall at year end. A four-year leap cycle holds throughout the selectable interval.

## The horizon

Keep a single number and a single moving light. The former particle field, day counter and sun competed with the readout. The slender numerals are drawn specifically for this dial. The smaller gold percent sign leaves room for all seven decimal places.

The warm field measures the portion of the local day remaining by height. Within the 390-pixel inner dial the horizon descends by 390/1440 pixels each minute. Its right intersection with the circle is the gold point. The same minute fraction controls both so the point passes three o’clock at noon. Local midnight refills the dial. The hour is the shorter gold triangle and the minute is the long ivory one. Ambient keeps the numerals, hands and twelve indices on black.

Run `python faces/quotient/export.py` with Playwright and Chromium to regenerate the dial artwork and bitmap numerals. Set CHROMIUM to use a local browser executable. Render the canonical XML at 10:09 with default settings for the picker.
