# Earth V15 master: speech-recognition and caption check (24 December 2026)

- **File:** `production/audiovisual/earth-stops/master-v15/media/private-master-v15.mp4`, sha256 `0db88f85ca8a94ad6f29eb340d1ebefaa59be675e851e2ca72015c7151d629a5` (verified), 555.125 s.
- **Decoded audio:** sha256 `60b38ca0f903cd6f1bcbdaa638f702d8f0cf07db2ab09a2cc82564ea3e157a3f` (106,586,112 bytes), from `ffmpeg -nostdin -v error -i <master> -map 0:a -f s16le - | sha256sum`, ffmpeg 6.1.1. A successor with this hash (same ffmpeg) has identical sound.
- **Recogniser:** local faster-whisper 1.2.1, `small.en`, CPU int8, word times. Three passes: master mix, mix with voice-activity filter, narration master alone (it sits in the mix at a constant 14.9 ms offset).
- **Limits:** nobody listened. No paid, metered or network call. The checker made no part of the film. Full figures: the JSON beside this file.

## Verdicts

| Row (contract v10) | Verdict | Basis |
|---|---|---|
| R-F1, caption text equals narration | **PASS** | 140 cues, 1,362 words equal to script v7.7 including punctuation; muxed track equals the packaged SRT cue for cue |
| R-F1, timing within 200 ms of onsets | **NOT SHOWN** (one cue) | 139 cues within 200 ms on the combined evidence below; cue 130 unsettled |
| R-F1, Gemini word check | **NOT CHECKED** | The packaged v15 result reports no difference. Not re-run; its controls not verified here. Its audio matches this master (correlation 0.9986, no lag) |
| R-C1, word error rate at most 3 % | **PASS**, see caveat | 1.02 % (second pass 0.80 %) with transcript written in the script's forms. The strict tool figure is **3.36 %** (3.14 %), above 3 % |
| R-C4, pronunciation | **NOT SHOWN** | A recogniser cannot establish it |
| X-C5, audio and captions | **NOT SHOWN** | Pronunciation and the other-reviewer clauses are not established here |
| X-C7, release review | **NOT SHOWN** | Only the transcription and audio measurement of this exact file were done here |
| R-E5, narration and caption file only | **PASS** | No agency name in either; on-screen strings not checked |
| R-D5 | **NOT CHECKED** | It is about picture coherence, not words or captions |

## Script against what was recognised

Every script sentence was aligned. After written forms (digits, "km", "cm", "x", US spelling), 14 word errors remain on the mix. None is shown to be a narration error.

| What | Why it is not counted as a narration error |
|---|---|
| "breaks / break / breaking" for brakes, brake, braking (4) | Same sound; the recogniser chose the other spelling |
| Extra "it" (112.7 s), "is" (249.0 s), "that" (408.3 s) | Probability 0.09 to 0.21, very short, not reproduced in short-window reruns. At 249 s the sound is the unbroken tail of "Celsius" |
| "around" for "round" (363.4 s) | Recogniser unstable: the same audio gives "round" or "around" by window. **Not settled** |
| "kmh" for "kilometres an hour" (3 words) | Written form the table does not map |
| "Thanks for watching!" (553.7 s) | Invented over the closing music; the narration file ends at 536.6 s |

The narration-alone pass invents other short repeats in other places. A splice fault or stutter cannot be ruled out by a recogniser, only not reproduced.

**Caveat on R-C1:** the mapping is the film team's pre-registered table (`sound/r_c1_forms.py`); I checked what it left over. The contract asks for the script's written forms; someone who reads it as "the tool's normalisation only" gets 3.36 %, a fail. The team's second recogniser was not run.

**Pronunciation list:** every spoken number on it was recognised with the right value (1,674; 1,184; 45; 6,378; 6,357; 23 h 56; 24; 27; 29.5; -178 and +117; 30,000; 243; 59; 12 h 25; 13.7; 3.8; 35,786; 2.14 x 10^29; 360 million; 2024; 2015; 1.3; 86,400). The law names, planet names and "Celsius" were recognised. This does **not** show vowels, stress, one stress for "kilometres", or "read", "record", "wind". The two authors' names, the moon of Mars, agency names, 1820 and WGS 84 are not spoken in v7.7.

## Caption timing (all 140 cues)

The recogniser alone does **not** meet 200 ms: on the mix, 33 cue starts differ from its word times by more (worst 810 ms; 26 on the narration alone). Its word times are loose around pauses, so onsets were also measured on the narration's own silences (-50 dBFS, pause of 80 ms or more).

| Start class | Cues | Result |
|---|---|---|
| A: starts in quiet, or within 40 ms of the voice starting | 91 | Within 200 ms (earliest 130 ms before the voice) |
| B: starts 41 to 300 ms **after** the voice has resumed | 35 | Largest 194 ms (cue 77; 224 ms at a -55 dBFS setting, within 200 ms by the recogniser) |
| C: no pause at the boundary (continuous speech) | 14 | Cannot be measured from silence; recogniser and maker's alignment only, table below |

So **49 cues appear while a word is already being spoken**. No contract row forbids this: R-F1 limits only the distance from the onset (200 ms). The count depends on the definition: 30 to 64 across silence levels -40 to -55 dBFS and pauses of 40 to 120 ms. A second reader's figure of 34 is therefore one definition's count, not a fixed property.

**Class B** (cue, ms the voice leads the caption): 5 +85, 10 +50, 11 +46, 12 +135, 13 +65, 24 +45, 25 +170, 28 +60, 31 +145, 35 +105, 36 +175, 37 +80, 38 +90, 51 +90, 56 +85, 59 +190, 61 +60, 64 +70, 66 +150, 71 +50, 77 +194, 80 +85, 83 +51, 86 +41, 100 +45, 101 +90, 107 +60, 109 +50, 113 +85, 116 +50, 124 +65, 125 +45, 127 +105, 133 +175, 140 +93.

Some B leads read 205 to 295 ms at one or another of the other settings (cues 5, 54, 77, 88, 107; also 19, 26, 81 where the setting makes them B); the recogniser puts each within 200 ms.

**Class C** (cue start minus the word's start, ms; plus means the caption is late):

| Cue | narration pass | mix pass | maker's alignment |
|---|---|---|---|
| 17 | -25 | -30 | 0 |
| 19 | +115 | +130 | 0 |
| 26 | +175 | +170 | 0 |
| 29 | -165 | +270 | -160 |
| 43 | +94 | +89 | -1 |
| 54 | +35 | +30 | 0 |
| 58 | -123 | -128 | -138 |
| 81 | +125 | +140 | +4 |
| 97 | +195 | +190 | 0 |
| 104 | +195 | +210 | 0 |
| 106 | +75 | -210 | 0 |
| 111 | +205 | +200 | 0 |
| 117 | +145 | +160 | 0 |
| 130 | +324 | +319 | 0 |

- Cues 29 (+270) and 106 (-210) exceed 200 ms on the mix pass only; the narration pass puts both within.
- **Cue 130** ("than 86,400 seconds,", 490.959 s): the recogniser puts "than" at 490.64 s. Cutting the audio at 490.66 s shows the previous word is not yet finished, so 490.64 s is too early; "than" is still heard by the recogniser after a cut at the cue start. The true onset lies between: the lead is somewhere from 0 to about 300 ms. **Not shown.**
- **Cue 111:** 0 to about 205 ms (at the limit). **Cue 104:** the whole word survives a cut at the cue start, so it is treated as within.
- The maker's alignment is not independent evidence; it is what the captions were timed from.

**Cue 17** ("a boulder, a person, would start out moving east over the ground at that speed.", 70.230 to 75.220 s): the start is **right**. The previous cue ends at 70.190 s on "car"; after a very short dip its own first word begins at about 70.21 s, 20 ms before the caption. The recogniser would even call the cue 25 to 30 ms early. It is in class C only because the dip is too short to be a pause. Not limited by any contract row, but visible: it stays about 385 ms after the voice stops, ends 95 ms after the shot 9 to 10 cut (timing file), and splits a spoken list after its first item. Layout is within limits (two lines, 4.99 s, about 16 characters a second).

**Cue ends** (the contract names onsets only): where a pause follows (124 cues at -50 dBFS), 97 captions stay more than 200 ms after the voice stops (median 335 ms, largest 726 ms). The team's checker passes ends within 200 ms of its own alignment's word ends, which run later than the audible end.

## Layout limits (project rules; contract v10 states none of these)

At most 2 lines and 42 characters: met. Duration 1.03 to 6.88 s (rule 1 to 7): met. No overlap; smallest gap 40 ms. Reading speed: 7 cues over 17 characters a second (22, 23, 29, 44, 121, 123, 128; largest 18.22, none over 20), which the project checker excuses as speech-limited. The team's `check_captions_v75.py` passes.

## Still open

1. A listening or phoneme-level check of pronunciation, "round" at 363 s, and the three places with invented words.
2. Cue 130: a forced alignment independent of the captions' own. Or start it about 120 ms earlier (ending cue 129 before it): that is within 200 ms for any onset from 490.66 to 490.96 s, and leaves the audio untouched.
3. A decision on whether the strict or the form-mapped R-C1 figure governs.
