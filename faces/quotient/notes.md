# Quotient

Choose four Gregorian birth dates in the watch editor, by position. The dates in the public version are examples. The center reuses the original date settings. Check the calendar date if the previous UTC conversion shifted it by a day.

The primary percentage sits at the center, with the second adult slightly smaller above it. Keep seven decimal places for both. Below them the two children share a line, oldest on the left. Use %.2g for two significant digits, including trailing zeros. Keep the dial unlabeled in active and ambient modes.

Each reading is 100 divided by the number of calendar days since birth. It changes at local midnight. Both dates are counted from March 1, 1928. The birth month and day settings are zero-based. The current year uses completed years through December 31 plus the one-based day of year, correcting for non-leap centuries. Birth years run from 1928 through 2025.

## The horizon

The warm field measures the portion of the local day remaining by height. Within the 390-pixel inner dial the horizon descends by 390/1440 pixels each minute. Its right intersection with the circle is the gold point. The same minute fraction controls both so the point passes three o’clock at noon. Local midnight refills the dial. The hour is the shorter gold triangle and the minute is the long ivory one. Ambient keeps the numerals, hands and twelve indices on black.

Run `python faces/quotient/export.py` with Playwright and Chromium to regenerate the dial artwork and bitmap numerals. Set CHROMIUM to use a local browser executable. Render the canonical XML at 10:09 with default settings for the picker.
