# Mix 6: the Earth flagship's new score (24 December 2026)

Owner: "Make the background instrumental very attractive to grab and retain user's interest." (section BU) and
"Incorporate this background score mixing strategy for each AV content on Earnalism." (section BV). After the previews:
"Use the new mix." (section BX). Sections are in `docs/media-studio/OWNER_AMENDMENTS_20261223.md`.

**Nobody has listened to the whole mix.** The meters below are not a listening verdict, a word check, acceptance or a
rights clearance.

## The mix

`media/sound-mix6/mix6-master-24bit.wav`, 536.625 s, 48 kHz stereo 24-bit (private store; `.media.json` beside it),
sha256 `a44fa7e439d5c068706e453a08b1a2936d3ac66778a408bf9c891b61752c75d3`. A drop-in for mix 5: same length, same narration
samples, silent after the last word. The previews the owner heard were cut from this file (rebuild byte-identical).

Integrated -13.9 LUFS, true peak -2.1 dBTP, LRA 2.5 (mix 5: -14.0, -2.2, 2.5). `eav audio-check` against contract v7:
R-C2 pass (narration short-term never under -18 LUFS), R-C3 pass (lowest margin 12.9 LU, floor 12; mix 5: 12.8).
R-C1 (word error rate): **not run**, no recogniser model is in the container. R-C4 and every listening row: open.

## What changed from mix 5

- The same 18 ACE-Step stems (AI-generated music); a second stem layer added or raised in eight cues (`arc-earth-v1.json`, `layers`).
- 51 accents made by our own code (`eav/scoreaccents.py`): impacts, risers, shimmers, a short motif and soft pulses.
- The music sits about 14 LU under the voice instead of about 16, so it is 1 to 3 dB louder (table).
- Music and accents stay out of the three "no answer" passages, "This film does not claim any way", "None of this is a
  forecast" and the rest on "stops".
- There is now sound in the section pauses at cases one, two and three, the sea and Moon and the answer, where mix 5 was silent.
  Cue sheet v4 (a plan, not a contract) had those silent, with no impacts and no swells; sections BU and BV now govern.
- The music carries through the last sentence and fades on its last word; mix 5 had faded out before it.

## Per section (voice margin in LU, median / lowest; levels in LUFS)

| Section | From s | Margin mix 5 | Margin mix 6 | Music mix 5 | Music mix 6 | Pause peaks mix 5 | Pause peaks mix 6 |
|---|---|---|---|---|---|---|---|
| hook | 0.00 | 16.1 / 15.1 | 14.1 / 12.9 | -30.5 | -27.8 | | |
| question | 15.11 | 17.7 / 16.2 | 14.3 / 13.0 | -33.1 | -29.5 | | |
| case one | 33.39 | 16.6 / 14.6 | 14.9 / 13.0 | -31.1 | -29.2 | silent | -26.6 |
| case two | 116.25 | 16.6 / 14.9 | 14.6 / 13.0 | -31.0 | -29.0 | silent | -26.5 |
| case three, the sky | 173.57 | 16.4 / 12.9 | 14.5 / 12.9 | -30.8 | -28.9 | silent, -23.6 | -27.1, -23.4 |
| weather | 259.87 | 17.6 / 12.9 | 14.7 / 13.0 | -32.2 | -30.0 | -23.5 | -23.2 |
| magnetic field | 284.78 | 16.8 / 12.9 | 14.7 / 13.0 | -32.0 | -29.7 | -22.7 | -22.4 |
| sea and Moon | 340.51 | 16.0 / 13.4 | 14.2 / 13.0 | -30.5 | -28.7 | silent | -25.9 |
| satellites | 392.63 | 15.9 / 12.9 | 14.1 / 13.0 | -30.4 | -28.8 | -23.6 | -23.3 |
| could anything do this | 417.46 | 17.3 / 13.1 | 14.0 / 12.9 | -32.4 | -29.2 | -25.8 | -25.1 |
| the answer | 443.28 | 16.0 / 14.9 | 13.8 / 12.9 | -30.5 | -28.3 | silent | -27.0 |
| the real Earth | 482.88 | 14.9 / 12.9 | 14.3 / 12.9 | -29.6 | -28.5 | | |

Full figures, the silences and each accent's level: `mix6-sections.json`. Where the voice speaks, mix 6 is nowhere more
than 3 dB under mix 5 (both audible).

## Weak spot, left as previewed

The builder turns an accent down when it would crowd the voice. The turns at weather (-8 dB), the sky (-8), satellites
(-9), case three (-6), the answer (-6) and cases one and two (-5) were turned down, so they may be faint. At weather,
magnetic field and satellites the pause is within 0.3 dB of mix 5. The owner picked this mix, so it is not retuned.

## Rebuild

1. A fresh `eav media-pull` gives the original stems; first run `master-v7/derive_staged_stems.py` (seven notched copies;
   see `master-v7/records/mix-stems-stage-provenance-20261222.json`).
2. Reproduce mix 5 into `DIR` with `master-v7/mix5.py`: `arrange_mix` into `DIR/stage1` (`--bed-lufs -32`), its effects stem
   as in `measure_mix.py` (`build_bed` effects times the stage 1 master gain), then `arrange_mix3 --fast-gap-at 416.46` into
   `DIR/mix5` with a fresh output folder. `mix5-master-24bit.wav` must be `22d1c07c…`.
3. `python -B build_mix6.py --repro DIR --out OUT`, then `python -B measure_mix6.py --repro DIR --mix6 OUT`.

Files: `arc-earth-v1.json` (the film's score spec), `build_mix6.py`, `measure_mix6.py`, `mix6-record.json`,
`mix6-sections.json`, `provenance.json`.

## Still open

- Word check of the mixed audio by two recognisers (`sound/asr_wer.py`), R-C1.
- A listen by someone who did not make the mix (score.md), and the independent review.
- `rights/assets.json` (not edited here): music `used_in` times describe mix 5; no row yet for the code-made accents.
- Platform copyright check of the AI music on the private upload.
- The end sequence's music bridge still comes from the mix 3 music stem (`master-v14/join_end.py`).
