# Earth-stops interface sounds: declaration

Written 17 December 2026 (UTC, from `date -u`). The three effects of `cue-sheet-v3.md` section 4 are made by `make_sfx.py`:

| File | Cue-sheet id | What it is | Length | Peak | sha256 |
|---|---|---|---|---|---|
| `interface-tick.wav` | E1 | one short, soft, dry tick (1.9 kHz body, 3.8 kHz overtone, 8 ms decay, 0.8 ms attack) | 0.060 s | -10.0 dBFS | `2258a58bfa96a4acc75138700c07985b3e6cce391998446a1084a231ca234d4e` |
| `soft-whoosh.wav` | E2 | pitchless filtered noise, cut-off sweeping 600 to 3200 to 900 Hz, 0.38 s up and 0.22 s down | 0.600 s | -12.0 dBFS | `ee6451259c5b0c64029223431c43224b267fe4aec54b63a5e6f3d2a579813cf4` |
| `low-drone.wav` | E3 | steady A1 (55 Hz) with a quiet octave and a quiet 165 Hz partial, no movement; only for a score with no drone | 36.0 s | -14.0 dBFS | `9be677941a242b5d8b5491445a45d47f71a7ef4db8fc5c6e520bc782cb99c55c` |

## Declaration

- Original synthesis: sums of sine tones and filtered noise from numpy's seeded generator (seed 20261217 plus a per-file offset). No recording, no sample, no
  third-party file, no model output and no input of any kind went in. Rebuild with `python3 -I make_sfx.py --out DIR`: the same numpy gives the same bytes (checked
  by building twice); the sha256 above and in `licences.json` are those bytes.
- Corrected 23 December 2026: the CC0 1.0 dedication stated here and in `licences.json` until today was never made by the owner and is withdrawn. The files are
  made by the Earnalism pipeline and used under the owner's authorisation of 18 December 2026 (section G item 3); no licence or public-domain dedication is made.
- `licences.json` holds one record per file (`origin` script_synthesised, `ownership_claim` owner_authorised_use, `basis.rule` "script-synthesised").
  `cue.licence_ok` accepts only CC0 or an author's public-domain release, so `cue --fx` refuses these files until the owner decides on a dedication; this
  title's mix is made by `arrange_mix*.py`.
- The wav files are private media and are not in git. They sit in a folder beside a copy of `licences.json` (the skill looks for it beside the file).
- No sound is offered as the sound of anything real (cue-sheet principles): the tick and the whoosh are graphic, the drone is a plain tone.

## Measured by the script (it exits 1 when a check fails; "listened" here means measured, not heard)

- First and last sample exactly 0.0 in all three (raised-cosine fades: 0.8 ms and 12 ms tick, 10 ms whoosh, 0.5 s drone): no click at the start or the end.
- DC offset over peak: 6.8e-06, 1.2e-05 and 0.0 (limit 1e-3). Peak below -6 dBFS in all three (limit -6.0).
- The tick's own attack is 0.8 ms by design, so its first 2 ms hold its peak (0.316 of full scale): that is the tick, not a click, because it rises from exactly zero.
- Not measured: whether a tick helps or clutters, how the whoosh sounds against the section title, whether E3 is wanted. Those are the owner's listening (X-C5, X-EF-H7).

## Levels in the mix

The arranger places each file at its length and scales it by `fx_db` (default -14 dB: a tick peaks at -24 dBFS before the final gain). Under the ducker an effect
that sits on a spoken number would be lowered by the full 19 dB, so the default `--fx-mode after-duck` keeps effects out of the ducker (README.md, step 6).
