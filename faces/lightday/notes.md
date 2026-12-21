# Lightday

A day is the physical radius of human reach in the universe.

Right around November 2026, Voyager 1 crosses **one light-day** from Earth (~173 AU, 86,400 light-seconds). A photon emitted from Earth at midnight passes the Sun at `00:08:19`, Jupiter at `00:43:15`, Pluto at `05:28:30`, the Heliopause at `16:38`, and reaches Voyager 1 just as the day ends.

## Scale & physics

Light-travel time `t` (in seconds, using 1 AU = 499.005 light-seconds) maps to dial radius via a smooth power law:

```text
r(t) = 14 + 180 * (t / 86400)^0.32
```

| Landmark | Light-travel time | Dial radius (px) |
| --- | ---: | ---: |
| Earth (origin) | 0 s | 0 |
| Sun (1.00 AU) | 8m 19s | 48.6 |
| Jupiter (5.20 AU) | 43m 15s | 72.7 |
| 1 Light-Hour (dotted horizon) | 1h 00m | 79.3 |
| Pluto (39.5 AU) | 5h 28m | 126.2 |
| Heliopause (120 AU) | 16h 38m | 174.1 |
| 1 Light-Day (24h reference) | 24h 00m | 194.0 |
| Voyager 1 (drifting live) | ~24h (late 2026, +1,777 s/yr) | ~194.1 |

## Visual & reading model

- **Radius = reach:** The warm burnished-gold wave shows where midnight's light has reached across the 24-hour day; the cool starlight-silver wave shows where the current hour's light has reached across the inner 1 light-hour zone.
- **Azimuth = clock:** A faceted gold diamond rides the day wave at the 12-hour analog hour angle (`([HOUR_0_23] % 12) * 30 + [MINUTE_SECOND] * 0.5`), and a silver bead rides the hour wave at the 60-minute angle (`[MINUTE_SECOND] * 6`). Radius separates AM from PM without adding numerals or hands.
- **Crossing resonance:** Each landmark orbit glows softly when a wavefront sweeps across its radius.
- **Ambient mode:** Drops the obsidian plate and halos to pure `#000000`, keeping hairline orbits, crisp thin gold/silver wave outlines, 12 subtle ticks, and dimmed markers.

## Regenerating

```bash
python3 faces/lightday/generate.py
```
