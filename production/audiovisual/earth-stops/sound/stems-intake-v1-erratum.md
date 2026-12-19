# Erratum to `stems-intake-v1.md` and `stems-intake-v1.json`: the 43.07 Hz line

Written 18 December 2026. The two intake files are cited by other records, so they are not edited; this file stands beside them and says what to read instead.

## What was claimed

1. `stems-intake-v1.md` (the reading under its Table 3, and the column "43.07 Hz line: over neighbours dB / below total dB") says that "a line at 43.07 Hz (= 44,100 / 1,024, a frame rate of a 44.1 kHz model: read as a probable vocoder line, not a note) is present in many stems", names round-phrase (7.7 dB), deep-solo (7.6), warm-solo (5.9) and round-solo (5.3) as the strongest, and says the mix chain has no high-pass and none was added.
2. The first look at the stems in the mix 1 round put the same line at 10 to 19 dB over its neighbours at 43.2 Hz in five stems (and two more at 86.4 Hz), and that led to the plan of a notch at 43 Hz.

## Why it was wrong

- **The 10 to 19 dB figures (claim 2) were a measurement error.** The neighbour slice was written `k-60:k-8`. With the line at bin 59 the start index is negative, so the slice is empty, and the line was compared only with the bins above it. The spectrum of every stem falls with frequency, so a one-sided comparison against higher bins reads high by the tilt of the spectrum. Measured on both sides (bins 2.5 to 12 Hz away) at 262,144 points (0.18 Hz a bin), no stem stands 10 dB or more over its neighbours at 43.07 Hz.
- **The intake's own figures (claim 1) are not that error, but they do not support its reading.** `stems_intake.py` takes a 1 Hz Welch spectrum and compares the three bins at 42 to 44 Hz with the median of the bins 4 to 9 Hz away on both sides, so the 5 to 8 dB it printed are real for that measure. That measure cannot tell a narrow line from a bass note whose energy is spread over a few hertz. At 0.18 Hz a bin the largest figure at 43.07 Hz is 6.1 dB (deep-phrase), and the intake's own tonal table lists a peak at 43.0 to 43.2 Hz in six stems (round-solo, round-phrase, cold-solo, deep-solo, deep-phrase, warm-solo) as F, 17 to 26 cents flat (F1 is 43.65 Hz), which is a note. So "a probable vocoder line, not a note" is not established by the intake; it is not refuted either, since the line and the note fall within 0.1 Hz of each other. Treat it as unproven, and "present in many stems" as "a bass peak near 43 Hz at 3 to 6 dB over its neighbours in most stems".

## Corrected figures (both-sided, 262,144 points, tolerance 0.45 Hz, neighbours 2.5 to 12 Hz away)

- At 43.07 Hz: no stem is at 10 dB. The largest is deep-phrase at 6.1 dB. The per-stem table is `arrange-mix-proof-v2.json`, key `the_43_hz_line.per_stem_over_neighbours_db_before` (21 stems, both lines, with the peak frequency each).
- At 86.13 Hz: warm-drone 17.1 dB and deep-drone 12.0 dB, both at 86.06 Hz, are over 10 dB and are notched (Q 40) in mixes 2 and 3; the next are warm-phrase and round-solo at 9.5 dB, below the threshold, not notched.
- Mixes 2 and 3 therefore carry no notch at 43 Hz, a notch at 86.06 Hz in two stems, and a 25 Hz high-pass on the whole bed.

## Which later files use the right reading

`arrange_mix2.py` and `arrange_mix3.py` (function `line_over_neighbours_db`, two-sided, 262,144 points), `measure_mix2.py`, `arrange-mix-proof-v2.json` (key `the_43_hz_line`), `arrange-mix-proof-v3.json`, and section 8 of `README.md`. Anything that cites 10 to 19 dB at 43.2 Hz should be read as superseded by this file.

Whether a 43 Hz peak is audible as a rumble, and whether it is a note or an artefact, still needs a listener.
