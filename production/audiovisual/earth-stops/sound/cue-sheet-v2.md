# Cue sheet v2: music and sound design for What Would Happen If Earth Stopped Rotating?

Status: PAPER PLAN, written 17 December 2026. It is `cue-sheet-v1.md` (untouched) with every time re-derived from the measured
narration, `timing/timing-v1.json`. Nothing here has been composed, generated, synthesised, mixed or heard, and no provider was
called. The tables between `retime:begin` and `retime:end` markers are written by `sound/retime_cues.py` (`--write`) and checked by
`--check`; they are never edited by hand. When a take changes, re-run `python3 -I retime_cues.py --timing <new timing file> --write`.
Everything that needs ears is the owner's (section 7).

## 0. What changed against v1

Basis of the times:

<!-- retime:begin basis -->
Timing file `timing-v1.json` sha256 `d9cad2cf0a7ca157`; 65 shots, 1393 words; master 553.50 s = 9:13.50 (the 150 words a minute plan was 576.20 s = 9:36.20). Every time below is a master time read from the word times; "v1" is the same anchor on the 150 words a minute grid, and "shift" is measured minus v1.
<!-- retime:end basis -->

1. **Times only, as v1 asked.** Every cue is an anchor: a shot's first spoken word, a manifest cue at its plan offset (on the word
   nearest that offset, the rule `make_timing.py` uses), the start or end of a measured pause, or the end card. The same anchors on
   the 150 words a minute grid reproduce every time printed in v1 (`--check` proves it), so nothing was re-read by hand. Sound
   follows the voice: a shot's v1 start is the first word at offset 0.0, so v2 uses the first word. The picture's shot starts 0.2 s
   earlier (timing rule `shot_start`); cue times are therefore not picture frame boundaries.
2. **A v1 instruction that cannot be honoured at the measured timing: P11 (shot 59).** v1 holds the music "at floor, no swell" for a
   1.0 s pause between "much gentler" and the next sentence. The voice leaves 0.08 s there (`timing-v1-report.md`: "P11 falls inside
   a passage ... audio not cut; the shortfall is 0.92 s"), so there is no pause. This sheet does not resolve it. Root's options, each
   with its cost: (a) keep the audio and let the rise to level 3 begin on the first word of shot 60, 0.08 s after the last word of
   shot 59, which hides the rise under speech but gives the music no moment of floor; (b) re-place the take with a gap inside
   passage p12, which breaks the "audio not cut" rule of the timing file, moves every later time and needs a new timing file; (c) re-voice the
   passage with a pause, which spends narration credits (the contract's ceiling and the owner's "spend judiciously" apply).
   The other eleven pauses measure at their planned length (P12 at 2.0 s against 1.5 s, root's override, which keeps v1's
   "fully off" and only lengthens it).
3. **Two non-time statements of v1 that the repository has since overtaken** (facts, not instructions): v1 section 3.1 said the
   contract's compute budget is `colab_cu_max` 0 and `modal_usd_max` 0, so ACE-Step "cannot run inside the contract"; the frozen
   `prove/contract-v1.json` says `colab_cu_max` 60 and `modal_usd_max` 0. And v1 section 6 quoted the skill's prose ("stays down
   across pauses under 1 s") and concluded that the music would begin to rise in every pause; the code (`cue.py:139`
   `DUCK_BRIDGE_S = 1.7`, `cue.py:164-187`) keeps the score ducked across any pause shorter than 1.7 s, so only P12 (2.0 s) is long enough to
   let a running score rise. The "fully off" and "at floor" treatments still have to be made by the arrangement; the ducker does
   not make silence.
4. **A v1 rule applied at new times, not merged.** v1: two readouts less than 2 s apart share one tick. At the measured times two
   ticks fall under 2 s apart (section 8); v1 does not say which time a shared tick takes, so none is merged here.
5. Unchanged: principles, energy scale, mood, roles, effect rules, licence condition, mix targets, what only ears can decide.

## 1. Principles this plan follows

- A calm, precise film: the music supports the voice and never competes with a number or a name.
- No drums, no vocals, no melody that asks to be hummed (the skill's rule for narration: "No drums or vocals under narration;
  silence at turns").
- The picture is silent planet-scale imagery and schematic graphics, so no sound is invented for the world. No rumble for the stop,
  no wind or ocean for the moving air and sea, no Moon, tide or satellite sound, no hum of space, no impact. The film's own
  sentences say the effects of the stop on the air and sea are unknown; silence is the honest sound there.
- Where the script itself says "not modelled", "no answer" or that no source tells us ([unknown] sentences S15, S33, S50, shots 13,
  29, 42), the music goes out entirely. The three silences are a deliberate signature: unknown means nothing is added to it.
- In every pause the music never swells.
- Effects are interface sounds that belong to the graphics layer (a readout appears, a title arrives). They are never offered as
  the sound of anything real.

Energy scale (a design level, not a loudness; the real level is set by the 12 LU rule in section 5): 0 = no music. 1 = one quiet
sustained tone, barely there. 2 = a quiet bed with slow movement. 3 = the fullest the film goes: two or three quiet layers, still
far under the voice. Levels 4 and 5 are not used.

## 2. Score arc by section

### 2.1 Times and energy

<!-- retime:begin sections -->
| Section | Shots | Start | End | Length | Energy (v1 design level) | v1 start | shift |
|---|---|---|---|---|---|---|---|
| Hook | 01-02 | 0:00.00 | 0:15.21 | 15.21 s | 2, then 1 after the rest | 0:00.00 | +0.00 |
| The question | 03-04 | 0:15.21 | 0:33.49 | 18.28 s | 1 | 0:14.80 | +0.41 |
| Case one: the ground stops | 05-14 | 0:33.49 | 1:59.47 | 85.98 s | 2, 1, 0 (shot 13), 1 rising to 2 (shot 14) | 0:31.50 | +1.99 |
| Case two: the slow fade | 15-19 | 1:59.47 | 2:57.83 | 58.36 s | 2 falling to 1 | 2:03.40 | -3.93 |
| Case three opens | 20 | 2:57.83 | 3:06.35 | 8.52 s | 1 | 3:02.10 | -4.27 |
| Case three: the sky | 21-32 | 3:06.35 | 4:24.17 | 77.82 s | 2, 0 (shot 29), 1 (shots 30 to 32) | 3:09.10 | -2.75 |
| Case three: the weather | 33-35 | 4:24.17 | 4:56.94 | 32.77 s | 1 | 4:39.30 | -15.13 |
| Case three: the magnetic field | 36-42 | 4:56.94 | 5:50.71 | 53.77 s | 2, 1, 0 (shot 42) | 5:13.10 | -16.16 |
| Case three: the sea and the Moon | 43-48 | 5:50.71 | 6:46.23 | 55.52 s | 2, then 1 from shot 48 | 6:07.30 | -16.59 |
| Case three: the satellites | 49-50 | 6:46.23 | 7:11.06 | 24.83 s | 2 | 7:06.70 | -20.47 |
| Case three: could anything do this | 51-52 | 7:11.06 | 7:36.88 | 25.82 s | 1, out from the card swap | 7:28.10 | -17.04 |
| The answer | 53-58 | 7:36.88 | 8:18.48 | 41.60 s | 2, 0 (shot 58) | 7:53.20 | -16.32 |
| The real Earth | 59-63 | 8:18.48 | 9:00.80 | 42.32 s | up to 3, then 2 | 8:40.00 | -21.52 |
| Ending | 64-65 | 9:00.80 | 9:13.50 | 12.70 s | 1 falling to 0 | 9:23.00 | -22.20 |
<!-- retime:end sections -->

### 2.2 Mood, silence on purpose and the tightest 12 LU margin (no times: see the tables)

| Section | Mood in plain words | Silence on purpose | Where 12 LU under speech matters most |
|---|---|---|---|
| Hook | Wide, still, a little awe: a very large thing turning smoothly, then stopping. | The 0.4 s music rest on "stops": the music stops dead as the ground does. | The opening words carry "1,674". |
| The question | Neutral and exact; no tension. The conditions of the question must be heard precisely. | P1: music and effects fully off. | The whole passage ("not the Sun", "three cases"). |
| Case one: the ground stops | Forward but dry: speed without a pulse; honest blankness at "not modelled"; a gentle resolve at "spin is conserved". | Shot 13 (S15, "No model we could open says ...") is [unknown]: music out. P2 fully off. | Shots 10 to 12 hold the number comparisons (465 m/s, 24 x, a third of a percent): floor level. Shot 08 has "1,184". |
| Case two: the slow fade | Softer and rounder; a slow easing. The bed loses energy as the spin dial falls. | P3 fully off. | Shot 16 "6,378 ... 6,357 ... twenty-one". |
| Case three opens | A change of state: colder, emptier, a new low steady tone. | P4: music at its floor. | The three words "core, sea, air". |
| Case three: the sky | Spacious, patient, geometric: slow orbits. | Shot 29 (S33, "Nothing we could open tells us how hot and how cold") is [unknown]: music out. P5 at floor. | Shot 21 "23 hours 56 minutes ... 24 hours"; shot 30 "29.5 days ... minus 178 ... plus 117". |
| Case three: the weather | Dry and plain. A textbook picture does not apply, so nothing should sound like an answer. | P6 at floor. | NOAA's name and "heated as ours is today". |
| Case three: the magnetic field | Deeper in register, careful, not ominous. | Shot 42 (S50, "the pages we read give no answer about the field") is [unknown]: music out through P7. | Shot 39 "Deguen and Lasbleis ... 30,000 years" and shot 41 "243 ... 59". |
| Case three: the sea and the Moon | A slow rise and fall like the tide the words describe, with nothing that sounds like water. | P8 at floor. | Shot 45 "13.7 days", shot 47 "3.8 centimetres", shot 48 (41 words, "Phobos"): shot 48 at floor so the longest sentence stays clear. |
| Case three: the satellites | Clean, geometric, steady. | P9 at floor. | "35,786", "23 hours 56 minutes", "Kepler". |
| Case three: could anything do this | Sober and small. The energy figure is large; the music must not make it bigger than the sentence does. | Music out from the card swap at shot 52 ("This film does not claim any way to make it happen") through P10. | "2.14 times ten to the twenty-ninth joules ... 360 million years ... 2024" (shot 51). |
| The answer | Collected. A recap that recalls the three cases' tones in turn: the hook's tone for case one (shot 54), the round soft tone for case two (55), the cold low tone for case three (56 to 57). | Shot 58 (S69, "None of this is a forecast"): music out. | Shot 54 repeats "1,674". |
| The real Earth | Gentler and warmer: the one place the bed warms, matching "The real Earth is doing something much gentler". | P11 at floor, no swell (cannot be kept as written: section 0, item 2). | Shot 60 "two milliseconds ... 86,400 ... 1820", shot 63 "1.78", "1.09". |
| Ending | Thins to the floor on the last sentence; the end card is quiet. | P12: fully off, "not at a standstill" stays on screen. The end card: one optional soft tone (cue M14), or silence; the owner hears both. | The last sentence, "Left alone, that braking would end only when a day matched a lengthened month". |

### 2.3 The 12 pauses

<!-- retime:begin pauses -->
| Mark | Shot | Start | End | Measured | v1 plan | Treatment (music and effects), v1 |
|---|---|---|---|---|---|---|
| P1 | 04 | 0:31.99 | 0:33.49 | 1.50 s | 1.50 s | fully off |
| P2 | 14 | 1:57.97 | 1:59.47 | 1.50 s | 1.50 s | fully off |
| P3 | 19 | 2:56.33 | 2:57.83 | 1.50 s | 1.50 s | fully off |
| P4 | 20 | 3:05.35 | 3:06.35 | 1.00 s | 1.00 s | music at floor; one soft whoosh (E2) in the last 0.6 s |
| P5 | 32 | 4:23.17 | 4:24.17 | 1.00 s | 1.00 s | music at floor; whoosh |
| P6 | 35 | 4:55.94 | 4:56.94 | 1.00 s | 1.00 s | music at floor; whoosh |
| P7 | 42 | 5:49.71 | 5:50.71 | 1.00 s | 1.00 s | inside the shot 42 music-out span; fully off, no whoosh |
| P8 | 48 | 6:45.23 | 6:46.23 | 1.00 s | 1.00 s | music at floor; whoosh |
| P9 | 50 | 7:10.06 | 7:11.06 | 1.00 s | 1.00 s | music at floor, no effect |
| P10 | 52 | 7:35.38 | 7:36.88 | 1.50 s | 1.50 s | inside the shot 52 music-out span; fully off |
| P11 | 59 | 8:21.44 | 8:21.52 | 0.08 s | 1.00 s | music at floor, no swell |
| P12 | 64 | 9:06.98 | 9:08.98 | 2.00 s | 1.50 s | fully off: the silent closing hold |
<!-- retime:end pauses -->

All pauses are the voice's room tone, never digital zero (the skill: "Digital zero is never allowed"); a music or effects silence is
silence on those buses, not on the master. Measured gaps run from the end of the last word to the start of the next; the
alignment's word ends include the voice's decay (`timing-v1-report.md`), so the audible silence is a little longer.

### 2.4 The other silences

<!-- retime:begin silences -->
| Mark | Where | Start | End | Length | Treatment | v1 start |
|---|---|---|---|---|---|---|
| Rest at "stops" | shot 02 | 0:11.76 | 0:12.16 | 0.40 s | music rest (0.4 s) | 0:11.20 |
| [unknown] S15 | shot 13 | 1:41.57 | 1:47.81 | 6.24 s | music out | 1:41.10 |
| [unknown] S33 | shot 29 | 3:54.83 | 3:59.07 | 4.24 s | music out | 4:03.50 |
| [unknown] S50 | shot 42 | 5:45.02 | 5:50.71 | 5.69 s | music out (includes P7) | 5:59.90 |
| Card swap | shot 52 | 7:32.46 | 7:36.88 | 4.42 s | music out (includes P10) | 7:47.30 |
| "None of this is a forecast" | shot 58 | 8:16.56 | 8:18.48 | 1.92 s | music out | 8:37.60 |
| End card | shot 65 | 9:09.00 | 9:13.50 | 4.50 s | optional soft tone, or silence | 9:31.70 |
<!-- retime:end silences -->

The music-out spans are narration-only passages. They are what the contract's "narration-only short-term no lower than -18 LUFS"
tests, so they matter twice.

## 3. Cue list (music)

Cue ids M01 to M14. In and out are master times. Each cue has its own stems (the skill: "Never borrow another scene's cue or slice a stem
to fill a gap"). Roles are the skill's stem roles: drone, solo, phrase (instrumental, no percussion or vocals).

<!-- retime:begin music -->
| Cue | In | Out | Length | Shots | Energy (level from time) | v1 in | v1 out |
|---|---|---|---|---|---|---|---|
| M01 | 0:00.00 | 0:11.76 | 11.76 s | 01-02 | 2 from 0:00.00 | 0:00.00 | 0:11.20 |
| M02 | 0:12.16 | 0:31.99 | 19.83 s | 02-04 | 1 from 0:12.16 | 0:11.60 | 0:30.00 |
| M03 | 0:33.49 | 1:41.57 | 68.08 s | 05-12 | 2 from 0:33.49, 1 (floor) from 1:17.33 | 0:31.50 | 1:41.10 |
| M04 | 1:47.81 | 1:57.97 | 10.16 s | 14 | 1 from 1:47.81, 2 from 1:56.17 | 1:48.70 | 2:01.90 |
| M05 | 1:59.47 | 2:56.33 | 56.86 s | 15-19 | 2 from 1:59.47, falling to 1 (no anchor in v1) | 2:03.40 | 3:00.60 |
| M06 | 2:57.83 | 3:54.83 | 57.00 s | 20-28 | 1 from 2:57.83, 2 from 3:06.35 | 3:02.10 | 4:03.50 |
| M07 | 3:59.07 | 4:56.94 | 57.87 s | 30-35 | 1 from 3:59.07 | 4:09.50 | 5:13.10 |
| M08 | 4:56.94 | 5:45.02 | 48.08 s | 36-41 | 2 from 4:56.94, 1 from 5:15.34 | 5:13.10 | 5:59.90 |
| M09 | 5:50.71 | 6:46.23 | 55.52 s | 43-48 | 2 from 5:50.71, 1 (floor) from 6:31.11 | 6:07.30 | 7:06.70 |
| M10 | 6:46.23 | 7:11.06 | 24.83 s | 49-50 | 2 from 6:46.23 | 7:06.70 | 7:28.10 |
| M11 | 7:11.06 | 7:32.46 | 21.40 s | 51-52 | 1 from 7:11.06 | 7:28.10 | 7:47.30 |
| M12 | 7:36.88 | 8:16.56 | 39.68 s | 53-57 | 2 from 7:36.88 | 7:53.20 | 8:37.60 |
| M13 | 8:18.48 | 9:06.98 | 48.50 s | 59-64 | 2 from 8:18.48, 3 from 8:21.52, 2 from 8:50.64, thinning to 0 from 9:00.80 | 8:40.00 | 9:30.20 |
| M14 | 9:09.00 | 9:13.50 | 4.50 s | 65 | 1 (optional), fading to 0 from 9:09.00 | 9:31.70 | 9:36.20 |
<!-- retime:end music -->

| Cue | Purpose | Roles |
|---|---|---|
| M01 | Scale and stillness; ends on the rest at "stops" | drone, a very quiet solo |
| M02 | Keep the question clear at the floor; out before P1 | drone |
| M03 | Case one body: dry forward motion, no pulse, down to the floor for the number comparisons (shot 10 on) | drone, phrase |
| M04 | "spin is conserved": a gentle resolve, rising from 1 to 2 as the east arrow grows (shot 14, offset 10.0) | drone, solo |
| M05 | Case two: the bed loses energy with the falling spin dial | drone, solo |
| M06 | Case three: a cold steady low tone and wide, slow orbit-scale movement; P4 at the floor | drone, phrase |
| M07 | The Moon's long day and the weather: dry floor bed | drone |
| M08 | Magnetic field: deeper register; level 2 until shot 39, then 1 | drone, solo |
| M09 | The tide idea: slow rise and fall; floor from shot 48; P8 at the floor | drone, phrase |
| M10 | Satellites: steady, geometric; P9 at the floor | drone, phrase |
| M11 | The energy question: sober, small; out at the card swap | drone |
| M12 | The answer: the three cases' tones return in turn | drone, solo, phrase |
| M13 | The real Earth: the warmest bed, level 3 from shot 60 to shot 63, thinning from shot 64 into the closing hold | drone, solo, phrase |
| M14 | Optional single soft tone across the end card; fades to silence by the end | drone |

How the stems are made, their licence, their cost and the mix: `music-route-v1.md`. The cue list is the same on any route.

## 4. Sound-effect list

Only sounds a silent planet-scale picture can honestly carry. `soundcue-lexicon.json` maps spoken words to sounds for a Bengali
folk-tale; none of its sounds fits a science film, so no lexicon name is used and `sound-cues` places nothing. File names follow
`software/scripts/fx_from_plan.py` (lower case, hyphens, `.wav`). These sounds are placed by shot and time in an `fx.json`, not
triggered by a word.

| Id | Proposed file | What it is | Where it goes |
|---|---|---|---|
| E1 | `interface-tick.wav` | One short, soft, dry tick (a readout or label appears) | The readouts of the ticks table |
| E2 | `soft-whoosh.wav` | A soft graphic transition, about 0.6 s, no pitch, no impact | The last 0.6 s of P4, P5, P6 and P8, as each section title arrives |
| E3 | `low-drone.wav` | A very low steady tone, no movement, not offered as the sound of anything. Only needed if the score route cannot supply a drone role | Under the stopped-globe case-three plates (E3 table); never in the music-out spans |

Rules for E1 to E3:

- None is placed on a moment the script calls unknown, and none sits in a pause of 1.5 s or longer. `--check` lists any that does (section 8).
- E1 sits on the word the readout is tied to (the manifest's own offsets), so each tick moves with the voice. Two readouts less than
  2 s apart share one tick. The lexicon's default for word-triggered foley is a 6 s gap and 3 sounds in 10 s; those numbers belong
  to the word-triggered tool and these hand-placed ticks are denser in shots 10, 16 and 51, which the owner's listen decides.
- No sound for the stop (shot 02), the moving air and sea (shots 01, 02, 07, 13), the tides (43 to 46), the Moon's inward step (48),
  the satellite's lap (50) or the energy figure (51). R4 of the film recipe ("every visible sound source is heard") is for a picture
  with sound sources; this picture has none.
- E1 to E3 are original synthesis written for this film, not recordings (recipe in `music-route-v1.md`, section 5).

### E1 ticks

<!-- retime:begin ticks -->
| # | Time | Shot | Readout | v1 time | shift |
|---|---|---|---|---|---|
| 1 | 0:03.20 | 01 | 1,674 km/h | 0:04.40 | -1.20 |
| 2 | 1:02.69 | 08 | 1,184 km/h marker | 1:00.30 | +2.39 |
| 3 | 1:18.29 | 10 | equator bar 465 m/s | 1:14.70 | +3.59 |
| 4 | 1:19.97 | 10 | "more than 4x" | 1:16.70 | +3.27 |
| 5 | 1:31.21 | 11 | "24 x" | 1:28.30 | +2.91 |
| 6 | 1:39.97 | 12 | "about a third of a percent" | 1:39.50 | +0.47 |
| 7 | 2:10.51 | 16 | 6,378 km | 2:13.40 | -2.89 |
| 8 | 2:15.07 | 16 | 6,357 km | 2:15.80 | -0.73 |
| 9 | 2:19.99 | 16 | "about 21 km" | 2:19.00 | +0.99 |
| 10 | 3:10.91 | 21 | 23 h 56 min | 3:13.10 | -2.19 |
| 11 | 3:14.99 | 21 | 24 h | 3:16.30 | -1.31 |
| 12 | 3:40.11 | 25 | 24-hour day (the check sum) | 3:46.30 | -6.19 |
| 13 | 4:04.91 | 30 | 29.5 days | 4:17.10 | -12.19 |
| 14 | 4:09.15 | 30 | -178 C and +117 C (one tick for the pair) | 4:23.10 | -13.95 |
| 15 | 4:18.39 | 32 | "about 12 x" | 4:31.50 | -13.11 |
| 16 | 5:25.06 | 39 | 30,000 years | 5:40.70 | -15.64 |
| 17 | 5:34.38 | 41 | 243 Earth days | 5:49.50 | -15.12 |
| 18 | 5:40.18 | 41 | 59 Earth days | 5:55.10 | -14.92 |
| 19 | 6:05.75 | 44 | every 12 h 25 min | 6:23.30 | -17.55 |
| 20 | 6:17.35 | 45 | "today" row and "about every 13.7 days" (one tick for the pair) | 6:36.90 | -19.55 |
| 21 | 6:28.55 | 47 | 3.8 cm a year | 6:47.70 | -19.15 |
| 22 | 6:49.43 | 49 | altitude 35,786 km | 7:09.10 | -19.67 |
| 23 | 7:04.31 | 50 | lap clock 23 h 56 min | 7:21.50 | -17.19 |
| 24 | 7:16.02 | 51 | 2.14 x 10^29 J | 7:32.50 | -16.48 |
| 25 | 7:20.62 | 51 | roughly 360 million years | 7:36.10 | -15.48 |
| 26 | 7:25.34 | 51 | at the 2024 rate | 7:40.50 | -15.16 |
| 27 | 7:46.64 | 54 | 1,674 km/h | 8:03.20 | -16.56 |
| 28 | 8:25.24 | 60 | about 2 ms | 8:48.20 | -22.96 |
| 29 | 8:35.64 | 60 | since around 1820 | 8:55.80 | -20.16 |
| 30 | 8:52.12 | 63 | 1.78 ms per century | 9:13.00 | -20.88 |
| 31 | 8:58.48 | 63 | 1.09 ms per century | 9:21.00 | -22.52 |
<!-- retime:end ticks -->

### E2 whooshes

<!-- retime:begin whoosh -->
| Id | Time | In pause | Shot title arriving | Pause length | v1 time |
|---|---|---|---|---|---|
| E2 | 3:05.75 | P4 | 21 | 1.00 s | 3:08.50 |
| E2 | 4:23.57 | P5 | 33 | 1.00 s | 4:38.70 |
| E2 | 4:56.34 | P6 | 36 | 1.00 s | 5:12.50 |
| E2 | 6:45.63 | P8 | 49 | 1.00 s | 7:06.10 |
<!-- retime:end whoosh -->

### E3 spans (conditional)

<!-- retime:begin e3 -->
| Id | Shots | Start | End | v1 start |
|---|---|---|---|---|
| E3 (only if the score has no drone) | 20 | 2:57.83 | 3:06.35 | 3:02.10 |
| E3 (only if the score has no drone) | 23-24 | 3:30.27 | 3:37.19 | 3:33.90 |
| E3 (only if the score has no drone) | 26-27 | 3:43.71 | 3:49.39 | 3:49.10 |
| E3 (only if the score has no drone) | 36 | 4:56.94 | 5:03.66 | 5:13.10 |
| E3 (only if the score has no drone) | 40 | 5:27.26 | 5:32.78 | 5:41.50 |
| E3 (only if the score has no drone) | 43-46 | 5:50.71 | 6:24.55 | 6:07.30 |
| E3 (only if the score has no drone) | 56-57 | 8:06.16 | 8:16.56 | 8:24.40 |
<!-- retime:end e3 -->

### Licence condition for every effect (and every music stem)

The skill requires CC0 or author-released public domain, with a record: `cue --fx` "refuses a file without one (CC0 or
author-released public domain only)" and copies the record into `mix.json`. For original synthesis the record is, per
`film-recipe.md`, `{"<file>": {"title", "licence": "CC0-1.0", "author", "basis": {"rule": "cc0-synthesis"}}}` in a `licences.json`
beside the file, plus a declaration in `sfx/README.md`; `production/audiovisual/bicharak/pilot/v5/sfx/licences.json` is the
repository's own example. A bare "public domain" label, a country-limited public domain and any CC-BY are refused. Dedicating a work
to CC0 is a rights statement, so the owner confirms it. Every music stem needs its own row too (R-E1, X-EF-H6): for ACE-Step the
revision, seed, prompt and output hashes and the licence as the repository records it; for VCSL the CC0 kit and the
owned-composition record. No NASA material is used as sound, and nothing in the score implies NASA endorsement.

## 5. Mix targets (copied from the contract) and the check for each

| Target (contract wording) | Requirement | The check |
|---|---|---|
| Integrated loudness | R-C2: "integrated -14 LUFS +/- 1" | `eav audio-check --master` (`audiocheck.master_loudness`, which wraps `mix.measure`) |
| True peak | R-C2: "true peak no higher than -1 dBTP" | the same measurement |
| Narration floor | R-C2: "narration-only passages no lower than -18 LUFS short-term" | `eav audio-check --narration` over 3 s windows that are at least half speech (`audiocheck.narration_short_term`); the narration-only spans are the music-out table above |
| Music and effects under speech | R-C3: "at least 12 LU below narration while speech is present" | `eav audio-check --narration N --music MU`: narration short-term minus music-and-effects short-term over the same speech windows (`audiocheck.music_under_speech`); `MU` is one stem holding music and effects |
| Platform's own loudness | R-C2: "The platform's own loudness figure has not been read at first hand." | Not checked; the target is the production's own. |

Conflict to settle before a master is built, unchanged from v1: the skill's film route masters at -16 LUFS +/- 1 with a true peak
at most -1.5 dBTP (`cli.py:400` `FILM_LUFS`; `film-recipe.md` R10; `cue.scene_mix` fixes -16.0 inside its code); the contract says -14 +/- 1 and
-1 dBTP, which is the skill's reel figure (`REEL_LUFS`, `cli.py:400`). Root decides how the master is built; `music-route-v1.md`
section 4 says what the existing code allows.

## 6. Where the 12 LU margin is tightest

All speech, but in this order of risk: numbers read aloud in a row (shots 10, 11, 12; 16; 21; 30; 41; 51; 54; 60; 63), the two surname
pairs ("Deguen and Lasbleis", shot 39), "Phobos" (shot 48), every effect tick (they land on a spoken number by design), and the quiet
words after a pause where the ducker is recovering.

## 7. What this plan does not decide

- The owner's listening: whether the rest at "stops" lands as drama or as a glitch; whether the three music-out spans read as honest
  silence or as dropouts; whether the ticks help or clutter; whether the end-card tone is wanted; the warmth of shots 59 to 63;
  whether the whole score is too restrained. The skill is explicit that no ASR score, waveform or successful run is a listening
  result (X-C5, X-EF-H7).
- The actual tracks: route, stems, seeds, key, timbres, real levels. None exists.
- P11 (section 0, item 2) and the shared-tick rule (item 4).
- The master's loudness target (-14 against the skill's -16) and the use of a pipeline other than `cue` (`music-route-v1.md`).
- The CC0 dedication of the synthesised effects, music rights and the R-E1 rows: the owner's rights call.
- Whether the `[unknown]` signature should extend to the first words of S15, S33 and S50 or begin one word later.
- The synthetic-voice disclosure (R-E3), captions (R-F1) and publication (R-E4): other lines of the contract.

## 8. Conflicts and rule checks (generated)

CONFLICT: a v1 instruction the measured timing cannot honour. NOTE: a fact to read. RULE: a v1 rule evaluated at the measured times.
HARD: breaks `--check`.

<!-- retime:begin findings -->
- CONFLICT P11 (shot 59): v1 plans 1.0 s and treats it as "music at floor, no swell"; the measured gap is 0.08 s (0.92 s short), so there is no pause to hold the music at its floor in.
- NOTE P12: 2.00 s is longer than the 1.7 s the `cue` ducker bridges (cue.py:139), so a score left running would start to rise in it; v1 treats it as fully off, which the arrangement must do itself.
- NOTE P12: the closing hold is 2.00 s against v1's 1.5 s (root's override in timing-overrides.json); v1's "fully off" holds, only longer.
- RULE ticks 3 and 4 (equator bar 465 m/s / "more than 4x") are 1.68 s apart, under v1's 2 s: v1's rule says they share one tick; v1 does not say which time the shared tick takes (it kept the first in shot 30 and the last in shot 45). Not merged here; root decides.
- RULE longest music cue M03 68.08 s; limit 240 s per `job music` item.
- RULE shortest music cue before the end card M04 10.16 s.
<!-- retime:end findings -->
