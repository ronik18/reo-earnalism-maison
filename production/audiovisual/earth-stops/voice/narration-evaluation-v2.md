# Narration evaluation, selected takes (version 2)

Written 2026-12-17T11:46Z. Script: `script-v7.1-reading.md` (script v7 with the owner's lunar-day sentence). Takes: twelve passages,
selection in `takes-20261217/takes-v2.json` (p06 take 2, p08 take 3, the first take elsewhere). Machine record:
`takes-20261217/narration-verification-v2.json`, made by `verify_narration.py`. Timing: `../timing/timing-v2.json`.

**Status: NOT ACCEPTED. Measured checks pass; the parts only an ear can judge are open.** Nobody and nothing that hears
has listened to these takes. The owner's note on clip A is recorded as a note on clip A, not as approval.

## What was checked, and how

| Dimension the owner named | How it was checked | Result |
|---|---|---|
| Pronunciation and intelligibility | two independent local recognisers (Whisper small.en, Parakeet TDT 0.6b v2) transcribe each selected take; every difference from the script is listed and classed | 10 passages clean; 1 with two proper names no recogniser knows; 1 with a one-recogniser difference (below); no difference heard by both |
| Scientific accuracy of what is said | the script text is checked by `check-script-v7.1.py` (every factual sentence tagged to a source row); the takes are compared with that text word for word | checker: no problems; all numbers and units heard as written by both recognisers (number and unit spellings differ only in form) |
| Pacing | words a minute per passage and per sentence from the generator's word times | overall 155.6 wpm; passages 119.7 to 170.6; p05 (-23%), p10 (-18%) and p02 (-13%) are slower than the overall pace, p06 is the fastest (170.6) |
| Pauses | planned pauses against measured, in the timing report | 11 of 12 set to the plan; P11 falls inside a passage and is 0.92 s short (audio not cut) |
| Consistency of level | integrated loudness and peak per take | -25.8 to -23.6 LUFS (2.2 LU apart); peaks -4.7 to -1.0 dBFS; the mix must level the passages before the -14 LUFS master gate |
| Consistency of voice at the one join | level, pitch and long-term spectrum of the re-made sentence in p08 against the take around it | level within 0.4 dB; spectrum correlation 0.994; median pitch 119.5 Hz against 116.7 Hz for the sentence it replaces; silence at the join -76 dB |
| Naturalness, emotional expression, storytelling | **not checked: no tool here hears** | OPEN |

## The two items the owner raised

- **"of hours" (clip A).** The second recogniser also hears "of hours" in the old take, as the owner did. The sentence is
  replaced by the owner's wording, "A lunar solar day lasts about twenty-nine and a half Earth days." Source: NASA,
  "Top Moon Questions" ("29.5 days to change from new moon to new moon"), row F-39 of `sources.md`; the phrase "lunar
  solar day" is the owner's, no NASA sentence with those words was found on the pages opened. Only passage 6 was
  re-recorded (573 credits). Both recognisers hear the new sentence as written. Two edits followed from the new
  sentence and are for the owner to see: the old sentence's colon and ", and" became full stops, and "its equator"
  became "the Moon's equator" so the subject is still clear.
- **"core" heard as "call".** One recogniser heard "call", the other "core", in the first take and again in a full
  re-make of the passage (360 credits, no change, kept as a record). The final sentence alone was then made with a
  comma after "core" in the prompt (37 credits; the words are unchanged) and joined into the first take in the silent
  gap before it. Both recognisers hear "core" in the joined take.

## Open differences

| Where | What | Judgement |
|---|---|---|
| p08, "Deguen and Lasbleis" | heard as "Deguin", "Lasplace", "Lasplice" | proper names of two researchers; a recogniser cannot confirm how a name should sound. UNVERIFIED: needs a listener who knows the names, or the sentence can cite the lecture notes without speaking the two surnames (a script change, the owner's call; the names stay in the on-screen source line either way). |
| p12, "the spin still held" | one recogniser hears "spins still" | the next word begins with the same sound; the other recogniser hears "spin". Not re-made. For a listener. |

## What acceptance still needs

1. A hearing of the whole narration for naturalness, emotional expression and storytelling. Either the owner listens to
   `preview/narration-preview-v2.mp4` (9 min 10 s) and says so, or the owner authorises one review by an audio-capable
   model (the Gemini reviewer is built and stays blocked until the owner lifts that block in their own words).
2. A decision on the two names in p08.
3. The owner's re-confirmation of commercial use for the narration voice (recorded as open in the voice reference).

Credits: 4,729 for takes (3,759 first takes, 970 for the corrections), 4,916 for the title with the audition, against
the contract's ceiling of 11,700. Included plan credits only.
