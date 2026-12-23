# Thakurda: independent retest of repair batch g5 (Kusum, scene 23), 23 December 2026

**Reviewer.** An independent agent on Claude Opus 5.6 (`claude-opus-5-6`) that made none of these clips. The frames of shots 4 to 7 were judged before the maker's notes were read; the notes were opened while S10, K2a and S14 were being looked at. The task text and the two earlier reviews had already named the faults, so this is not fully blind.
**Scope.** Eight clips as assets, beside S8-v3, S9-v3, K1-v5, S13-v2, S10-v7, K2a-v6, the frozen sheet (`cc18c7cb`), the source stills and the private draft of film frames 32500 to 33260. Nothing here accepts a cut or the film.

## Checks
- All eight clips and the painted still match the sha256 prefixes given. Every clip is 1920x1080, 24 fps, with 88, 84, 86, 112, 91, 114, 87 and 162 frames (S4, S5a, S5b, S6, S7, S10, K2a, S14). Less 12 frames at each end, each fills its slot exactly.
- **UNTESTED:** real-time motion, sound, Bengali speech, captions, and the clips laid in the cut.
- **UNTESTED: the picture now in the cut at 32325 to 32499.** No copy of those frames was found: the drafts on hand begin at 32500, and the older context clip begins later still. The picked still for shot 4 (`50a77cd4`) shows her on her back with dry, open eyes. Whether the cut uses it is not known by sight.

## Verdicts
| Clip | Verdict | Main reason |
|---|---|---|
| S4-wide-v1 `c2a8ed05` | **CURE WITH CONDITIONS** (N-01 to N-03) | A girl lying on a bed with her face hidden, for the first time |
| S5a-wide-v1 `c95c42d5` | **CURE WITH CONDITIONS** (same) | Continues S4 without a break |
| S5b-detail-v2 `fd1684da` | **CURE WITH CONDITIONS** (N-04) | Reads only because the wide comes before it |
| S6-wide-v1 `35449d57` | **CURE WITH CONDITIONS** (N-01 to N-03) | The largest view, so its drawing faults show most |
| S7-v5 `f09de560` | **CURE WITH CONDITIONS** (N-05) | Standing, wet from the first frame, angry |
| S10-v8 `05a69c73` | **CURE WITH CONDITIONS** (N-07) | Colour now matches; the streams are thick |
| K2a-v7 `a5019b1e` | **CURE** | Trousers match, nothing else changed |
| S14-nocable-v1 `db57d795` | **CURE WITH CONDITIONS**, for the cable only (N-08) | Cable and switch gone; still the wrong girl, not weeping |

No clip is rejected.

## 1. Shots 4 to 6

**Cold reading, full size.** A dark-haired girl in a teal sari lies along a bed in a small room, seen through a doorway. Her face is hidden from us.
- *What says so:* the back of the head with no face, the plait over the shoulder, the long body on the cloth, the soles at the far end, the bed's rail and posts, and the hand gripping the edge.
- *Face down?* Only partly. The silhouette dips at the waist and rises to a high hip. That is the outline of a person **on her side with her back to us**. Someone lying prone has a low, nearly level back. The voice says উপুড় হইয়া, so most viewers will accept it, but the picture alone does not settle it.
- *Sobbing?* The hidden face and the grip suggest distress. The heave is real but small.

**Phone size (390 px).** Girl, bed and plait read at once. The bare waist is one of the clearest marks in the picture. The sob is about 2.5 px high there and may be missed.

**Sob, measured** (top of the shoulders against the top of the hip, 1080p):

| Clip | Travel | Rhythm |
|---|---|---|
| S4 | 12 px | up in about 4 frames, down in about 12; one every 18 or so |
| S5a | 13 px | same, with a shallow breath between |
| S6 | 13 to 16 px, then a hold | from about clip frame 76 the shoulders and head lift by about 27 px as she hears him |

It is true movement: hip and bed stay still. The last lift in S6 is a good idea and leads into the standing shot.

**As one beat.** The order works: find her, come closer, detail, back to her, she stirs. S4 runs into S5a with no visible join. It is no longer a set of unrelated pictures. It still looks partly like a **cut-out laid on a painting**:
- *Scale:* right for the bed.
- *Contact:* a soft shadow lies under the body, but there is none under the head, forearm or fist, and the cloth does not dent.
- *Light:* the window and the bright patch on the cloth do not touch her. She is evenly dark.
- *Perspective:* the bed is seen from the front and slightly above. Her back is shown almost flat to us, which also pushes the reading toward lying on her side.
- *Line:* her outline is heavier and more even than the room's.

**Clothing.** She is dressed, and a bare strip at the waist is ordinary with a sari. But the strip is large (about 100 by 145 px in S6), sits beside a raised hip, and is the brightest colour on her. On a crying girl whom a young man has walked in on, this gives the picture a tone it must not have. See N-01.

**Same girl?** Black plait, teal sari and sleeved blouse with a pale edge agree with S7. The sheet's bangles and white sari border are missing. No face is shown, so identity is not denied, only not proved.

## 2. Shot 7
- She **stands** from the first frame, beside the bed. J4G-7 is cured.
- Both lids are full and one short tear is out from frame 0. The brows are drawn down and the mouth is set: anger leads. The double lid and the hairline notch of v4 are gone.
- The camera opens out quickly at the start and settles within about a second. That gives some of the energy of springing up. After that the face is one held drawing.
- **Into S8-v3:** posture, water, dress and room carry over (+3.3 of 255). It is a cut straight in to the same drawing about 1.6 times larger, and her face jumps about 470 px to the right. It is not a continuity fault, but it may feel like a hop.
- **Sameness of S7, S8 and S9:** yes, a medium problem. S7's last frame and S9's first are almost the same framing. The run is wide, near, wide on one unchanged face for about 9.5 seconds. It is better than a different girl, but it can look like one still re-used.
- **From S6:** the plaster room with a daylight window becomes a dark wooden room with a candle and an orange doorway, and the bed is another bed. This break is inherited.

## 3. S10-v8 and K2a-v7

**S10-v8 against v7: better.** Median tear colour is 125,143,154. S9 measures 126,147,158 by the same method and v7 measured 120,134,143. The beading is gone; each stream has one long light. All changed pixels lie between x 928 and 1602 and y 411 and 827, that is eyes to cheeks. Face, chin and push are unchanged. The cost: the streams are now opaque and wide, and look a little like pale ribbons.

**K2a-v7 against v6: better.** He is now in one pale outfit, close to S9. At most 2 pixels outside the trousers changed by more than 16 of 255. The ink edge of the trouser legs is ragged when enlarged; it does not show at normal size. Shawl, moustache and trouser cut still differ from S9.

## 4. S14-nocable-v1
- Cable, switch and their shadow are gone at full and phone size.
- In the still, 14,690 pixels changed, all inside x 806 to 856, y 22 to 496. **Outside that box the difference is exactly zero.**
- Enlarged three times, thin leftover outlines of the cable remain beside her hair, near clip positions x 1215-1240, y 90-150 and y 340-385. They are faint and do not read as a cable.
- The clip lacks the draft's small depth movement (left of the cable it differs from the draft by 1.7 to 6.6 of 255) and is about 1 darker there. Putting the **painted still** through the film's own move is the better route.
- Draft frames past 33260 were not available, so the end of this slot is untested.
- Not cured, as the maker says: no bindi, short plait, sleeveless red blouse, dry face, no cloth at her mouth.

## 5. Brightness at the joins
| Join | Step of 255 |
|---|---|
| S4 to S5a | 0.0 |
| S5a to S5b | +4.5 |
| S5b to S6 | -2.1 |
| S6 to S7-v5 | -8.3 |
| S7-v5 to S8-v3 | +3.3 |
| S8-v3 to S9-v3 | -5.2 |
| S9-v3 to S10-v8 | -6.2 |
| S10-v8 to K1-v5 | +0.3 |
| K1-v5 to K2a-v7 | +1.0 |
| K2a-v7 to S13-v2 (not adjacent) | -1.9 |
| S13-v2 to S14 | **+28.2** |

The -40 step that stood at 32599 in the draft would fall to -8.3. The step into S14 remains.

## Findings
| Id | Clip | Sev. | Finding | Fix |
|---|---|---|---|---|
| N-01 | S4, S5a, S6 | **high** | Bare waist beside a raised hip gives a crying girl the wrong tone | Paint the strip as sari cloth. Lower the hip and fill the waist so the back runs nearly level. This also cures N-02 |
| N-02 | S4, S5a, S6 | medium | Reads as lying on her side as easily as face down | As N-01; turn the soles up and press the head into the forearm |
| N-03 | S4, S5a, S6 | medium | The near elbow has a square notch and an open outline, plainest in S6. The far forearm is a brown oval that could be a cushion. Stray lines radiate from the fist. No shadow under head or arm | Close and round the elbow; add a wrist or fingers to the far arm; remove the rays; add contact shadows |
| N-04 | S5b | medium | The wide shows a closed fist at the bed's edge before a plaster wall. The detail shows a large open hand on a smooth slab before dark wood | Redraw the wide's hand open, and tint the detail's background to the plaster |
| N-05 | S7, S8, S9 | medium | One face, three framings | Give S8 or S9 a changed brow, mouth or eyeline; do not add more framings of this drawing |
| N-06 | S6 to S7 | medium | Room, bed and time of day change at the cut | Grade the window of shots 4 to 6 down to dusk; the rest needs a new picture |
| N-07 | S10 | low | Streams opaque and thick | Let some skin show through; narrow them by about a third |
| N-08 | S14 | low | Faint outlines beside the hair; flat move | Clean the two spots; use the painted still in the film's own move |

## What the timeline owner lays (private draft)
Trim 12 frames at each end, hard cuts, no retiming.

| Film frames | Lay | Replaces |
|---|---|---|
| 32325-32388 | S4-wide-v1, **PROVISIONAL** | The original shot 4. First look at what is there: if she already lies face down, keep it, start at 32389 and send those frames for review |
| 32389-32448 | S5a-wide-v1, **PROVISIONAL** | First part of original shot 5 |
| 32449-32510 | S5b-detail-v2, **PROVISIONAL** | Rest of original shot 5, or S5-v1 if laid |
| 32511-32598 | S6-wide-v1, **PROVISIONAL** | Original shot 6, or S6-v2 if laid |
| 32599-32665 | S7-v5 | S7-v3 |
| 32828-32917 | S10-v8 | S10-v6 in the draft (or v7) |
| 32995-33057 | K2a-v7 | K2a-v5 in the draft (or v6) |
| 33161-33298 | The painted still `df32eea0` through the film's own move; the clip only if that cannot be done | Original shot 14 |

- S8-v3, S9-v3, K1-v5 and S13-v2 stay.
- Lay shots 4 to 6 together or not at all. PROVISIONAL means the private working draft only. **They must not go into a master, or to any viewer outside the team, until N-01 is fixed and retested.** They are advised now because the pictures seen in the draft at shots 5 and 6 contradict the text and show another girl.

## Is E-02 corrected at asset level?
| Shot | Answer |
|---|---|
| 4 | **Not yet.** The right staging exists; N-01 to N-03 are open. What the cut shows today is UNTESTED |
| 5 | **Not yet**, same reason |
| 6 | **Not yet**, same reason. The other girl and the dry face are gone |
| 7 | **Yes**, through S7-v5 |
| 14 | **No.** Only the cable is cured |

One repaint of the drawn figure should settle shots 4 to 6; no generator is needed. In the cut, E-02 stays UNTESTED for every new clip.
