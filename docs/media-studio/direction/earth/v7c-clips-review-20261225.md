# Earth, version 7c: clip review of seven re-rendered clips (25 December 2026)

Reviewer: an AI model (Claude) working as a separate reviewer agent. I did not make these clips. I judged decoded frames
only (frame counts, full decode, stills, frame strips and pixel differences, against the narration's word timings). I did
not watch anything in real time and I heard nothing. This is a clip check, not acceptance of the film.

Clips: `production/audiovisual/earth-stops/media/diagram-master-v22c/`. Compared with the version 6 sources named in
`master-v21/edl/edl-v21-master.json`. Frame numbers below are local to the shot, 24 fps, first frame 0.

| Shot | sha256 | Verdict |
|---|---|---|
| 15 | bbc5f8e4e6193b94b472c5fe7686994b2e6461373ae02139f86efcb999a99e67 | ACCEPT AS CLIP |
| 16 | f5ff4b17118a95fd31880070d39647b32deecaa89c0ca458448c9ea3ae729619 | SEND BACK |
| 48 | 906c5ad0f16468aacd1be433ad89157bd540320ddef698ad5e583c4e87bc2e2c | ACCEPT AS CLIP |
| 49 | e6ed2a3fd91330ca99f37f66e9f9c9c02e2746ab8b55f0f0c40ae139ef25e9ca | SEND BACK |
| 50 | cddafdf3e6940644d6281faf5d8a1ad7d8209a9b5517b128d9721e256ea4cd19 | SEND BACK |
| 51 | 838d40bd3fb4d99f6cb68160877d89ce022533ca6cab1448f9ecb78b5429bcc6 | ACCEPT AS CLIP |
| 52 | 2627167cefa892018503c2ee31e29a3e840853268d0164fa1a00e68551e712b6 | ACCEPT AS CLIP |

## Checks all seven pass

- Frame counts equal the edit list (169, 362, 306, 234, 362, 382, 238). h264, yuv420p, BT.709, 24 fps. Full decode with
  no errors.
- First frame not empty.
- Nothing under the emblem area at top right.
- No isolated jump, flicker spike or repeated frame found between consecutive frames.
- The contract's must-shows for these shots are present (15 and 16 have no cloud layer; the dial has no numbers).
- Earth turns east where it turns (15, 16, 51). It holds in 48, 50 and 52. In 48 the Moon moves prograde and the bulge
  trails it.
- All text is inside title-safe (the "hovering" chip in 50 ends near y 1018). Overlap: see shot 50.

## Rule used for "no word before it is spoken"

A label or line may appear from its own first spoken word, with about 6 frames allowed for its 0.3 s fade. Lines that
build word by word, start on time and then run ahead of the voice are noted, not failed. A strict word-by-word reading
would also fail 51 and 52, whose timing is the same as version 6.

## Send backs

### Shot 16

- "about 21 km" fades in at frames 304 to 312. "about" is spoken at 316 and "twenty-one" at 322. **Worse than version 6**,
  where it appeared from about frame 318.
- Fix: in `shot16`, `d = ease(t, 12.6, 13.0)` to `ease(t, 13.1, 13.45)`.
- Fix in the same pass: see "Corner tag size" below.

### Shot 49

- "altitude / 35,786 km" appears at frames 60 to 67; "35,786" is spoken at 82.
- "hovers over / one spot" appears at frames 136 to 144; "hovers" is spoken at 186 (about 2 s early).
- A dot travels down the tether. It reads as a signal, which the narration does not claim.
- All three are carried over from version 6, so none is a new regression.
- Fix: altitude and figure `ease(t, 2.4, 2.8)` to `ease(t, 3.35, 3.75)`; "hovers over one spot" `ease(t, 5.6, 6.0)` to
  `ease(t, 7.65, 8.0)`; call `tether` with no `pulse`.
- Move "not to scale" together with shot 50 (below), so it does not jump at the 49 to 50 cut.

### Shot 50

1. **The satellite runs through "not to scale".** Frames 37 to 61, worst about 45 to 57: the solar panel and body cross
   the words. **New in this version** (version 6 was clear).
   Fix: in shots 49 and 50, put the note at the top centre, `not_to_scale(img, a, 1092, 130)`. That box is empty on every
   frame of both current clips.
2. **"hovering" comes early.** It appears at about frame 302 and is struck by about 311. "instead of hovering" is spoken
   from 318, "hovering" at 330. **Worse than version 6**, which showed it from about frame 338.
   Fix: `h = ease(t, 13.25, 13.5)` and `strike = ease(t, 13.6, 13.9)`. That leaves it on screen about 1.8 s. The still-stage
   request for about 2.5 s cannot be met together with this rule inside a 362-frame shot; if the longer hold is to win,
   that is a decision to record, not something this review passes.

Otherwise 50 is good: "ground: not turning", the lap clock (from frame 211), "passing place after place" (from about
frame 280) and the lit equator read clearly.

## Accepted, with notes (none blocking)

- **15.** "depends on how slowly" fades in at frames 121 to 130 ("depends" 126). "how" is spoken at 141, so the end of the
  line leads slightly. Later than version 6, so better.
- **48.** On-screen "runs backwards" drops the narration's "would"; the case tag frames it. "exaggerated" stays at the left
  while the wedge it describes moves to the bottom (about frames 240 to 305); only the amber colour links them.
- **51.** The question is complete before "this?" (frame 48), and "at the 2024 rate" runs ahead of the voice. Both as
  version 6.
- **52.** "planet" and "Earth" lead the voice by up to about 16 frames inside their lines, as version 6. The globe now has
  clouds under "Case 3: no spin left" with no "for place only" note. No contract row read here asks for one on this shot;
  worth a look in the whole-film review.
- **50 layout.** The "passing place after place" chip sits about 7 px below the case tag. They do not overlap.

## Corner tag size (15 and 16)

The "Case 2: a slow fade" tag is about 8% smaller than in version 6 and than the same tag on shot 17 (box right edge about
x 649 against 703), so it changes size at the 16 to 17 cut. 15 is accepted as it stands. If the tag is corrected, do it in
both 15 and 16 so the 15 to 16 cut stays matched; a new 15 then needs its new hash checked.

## The four joins the maker reported, against version 6

Luminance is the mean of the whole frame (0 to 255), last frame to first frame.

| Join | Against version 6 | What changes |
|---|---|---|
| 14 to 15 | same | Globe size and brightness are closer to 14; the globe's centre jumps further. (New 38.8 to 27.7; v6 38.8 to 18.9.) |
| 16 to 17 | slightly worse | Globe size and position are closer to 17, but the light step is larger (35.9 to 18.9; v6 27.2 to 18.9) and the case tag changes size. Judged against the version 6 shot 17 and the new v22a shot 17; same result. |
| 47 to 48 | same | Cloud cover now matches 47; size and position match. (15.5 to 21.8; v6 15.5 to 18.7.) |
| 52 to 53 | same | Better surface match (clouds on both sides), worse light step (36.1 to 22.9; v6 20.5 to 22.9). |

## Anything that got worse, compared with the replaced clips

- 15: smaller corner tag.
- 16: "about 21 km" earlier; smaller corner tag.
- 50: the satellite crosses "not to scale"; "hovering" appears before it is spoken.
- 48, 49, 51, 52: nothing found that is worse.

## Retest: shots 15, 16, 49 and 50 after the fixes

Same reviewer, same limits: decoded frames only, nothing watched in real time, nothing heard. The rows below are for the
re-rendered files. 48, 51 and 52 still have the hashes in the first table.

| Shot | sha256 | Verdict |
|---|---|---|
| 15 | 5937d63c676ee58f4a436a528ce6cc18d2805ce877a09193280075be38740579 | ACCEPT AS CLIP |
| 16 | 1411ed5c4b7ef3f1c03c42fc50e126721572ae4cfb8ae44a7d8c28870e66e5be | ACCEPT AS CLIP |
| 49 | 01e181fad532f1074b23abe7d4e9c2cf5fe58d67bf17010f0a18b6d7c11f3349 | ACCEPT AS CLIP |
| 50 | ded510d7527b62770bb984d600cbdb672ddaffd657a485970450fe11a9f39dc9 | ACCEPT AS CLIP |

All four: frame counts 169, 362, 234 and 362; full decode with no errors; first frame not empty; emblem area clear; no
jump or identical consecutive frame found; text inside title-safe.

| First-round finding | Seen on the new frames |
|---|---|
| 16, "about 21 km" early | Fixed: appears at frames 316 to 317 ("about" 316). |
| 15 and 16, corner tag small | Fixed: box right edge at 703 as on shot 17. The text sits about 5 px to the right of 17's. |
| 49, altitude early | Fixed: frames 82 to 85 ("35,786" 82). |
| 49, "hovers over one spot" early | Fixed: frames 185 to 188 ("hovers" 186); on screen about 2 s. |
| 49, dot on the tether | Fixed: gone. |
| 50, satellite over "not to scale" | Fixed: note at top centre in 49 and 50; the satellite does not cross it or any other fixed label. |
| 50, "hovering" early | Fixed: fades in from about frame 319 ("instead" 318), full by 324, struck by 333 ("hovering" 330). |

Further cues: 15 "spin" now appears at frames 28 to 31 (spoken 31). 49 "The satellites" at frames 8 to 10 (spoken from
11). Both pass.

Notes, none blocking:

- **50.** "hovering" is on screen about 1.7 s, struck for about 1.2 s: longer than version 6, shorter than the still-stage
  request of about 2.5 s.
- **50.** From about frame 276 "not to scale" sits about 15 px above the "passing place after place" chip and could be read
  as belonging to it. They do not overlap.
- **49.** The tether's dashes still creep toward the spot at about 1 px a frame, as in version 6. I did not raise this in
  the first round. It is much weaker than the dot that was removed; if 49 is rendered again, holding them still would
  remove the last hint of a signal.

Joins: 16 to 17 now reads **same** as version 6 (the tag no longer changes size; the light step is still larger, 36.0 to
18.9). 14 to 15 is unchanged from the first round, 15 to 16 matches, and "not to scale" holds in place across 49 to 50.
