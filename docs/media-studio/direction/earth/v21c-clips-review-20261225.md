# Earth version 6, lane C clips: independent review (25 December 2026)

Reviewer did not make these clips. **I cannot watch in real time or hear.** I judged decoded frames (stills, strips,
full size and 390 px wide, every cut) and frame-to-frame measurements. Sound, pacing by ear and real-time smoothness
are judged by nobody here. I formed the findings below before reading the maker's note.

Compared with `private-master-v20.mp4`; contract v14 (scenes es10, es11, es12, es15); captions v7.6.

## Verdicts

| Clip | Verdict | sha256 |
|---|---|---|
| Shot 48 | **PASS** | `c1de7150b23685cc48f66c5533c3bfebe8b5c1de0a3abc1b617bd183ade6c76e` |
| Shot 49 | **PASS** | `e5fc4a66be26e368274b3cc1de43f5cb917f84163e84de8294cbb0f4d8925530` |
| Shot 50 | **PASS** | `bbe0ec00077fb1e31c72698e55c0f29198578c90d6101a15e4903769eadac429` |
| Shot 51 | **PASS** | `f571d0eba31fbac7207069deb2ce3d8a848436e055f07e86d4f491c813dd856f` |
| Shot 52 | **SEND BACK** | `b3dfae9ddb07f0e216b37d99a0cb4b348b63c19095e62c1bcf569cbab448120a` |
| End sequence v9 | **PASS** | `25ad9e3ea04d9fdb04123b627739cf74c72a1f8a68929a2d991dd763e7ae09a8` |

## All five shots

- Hashes and frame counts match `master-v21c/inputs/picture-fixes.json` and the v20 edit list. 1920x1080, 24 fps, BT.709.
- No frozen span of 6 frames or more. No flicker or position jump in the frame differences. The one spike (52, frames
  131 to 135) is the text changing.
- Nothing with detail sits under the emblem box, apart from a faint mark in 49 frames 4 to 27 with no text.
- Text is complete and reads at 390 px. The small notes are about 9 px high there: readable, not comfortable.
- 48|49, 49|50, 50|51 and 51|52 keep the globe's place and size. 47|48 opens at shot 47's place and size, though the
  globe's look changes (cloudy night side to cloudless pole view). 52|53 changes look completely; 53 is not in this lane.

## Shot 48: PASS

Clearly better: a large, readable pole-on globe, so the direction of turning is visible. Seen from the north, the Moon
circles counter-clockwise, the bulge trails it, and the spin arrow grows counter-clockwise. The ground stays still. The
Moon steps inward smoothly (frames 210 to 250) inside the dashed original orbit. All es10 items for this shot are present.

Low, not blocking: "exaggerated" ends about 300 px from the lag wedge it labels.

## Shot 49: PASS

Clearly better: the thumbnail Earth is now a large globe with a ring centred on it, the marker on the equator, the
satellite radially over it, and "not to scale". The view turns with the ground, so globe and satellite hold still while
the night line advances from the east (about 25 to 30 degrees of longitude in the shot). That is correct for "Today".

Low, not blocking: the night line is the only real sign that Earth turns today, and it is slow. The old shot had motion
arrows. Restoring a pair of them (ground and ring) would make the contrast with 50 plain.

## Shot 50: PASS

Clearly better. Ground, marker and night line are still; the satellite makes one eastward lap; the lap ring fills in
step with its position. The lit places are on the equator. "Hovering" is struck out. All es11 items are present.

Low, not blocking: the three lit places are all on the western side, though the satellite passes every longitude.

## Shot 51: PASS

Clearly better: a very large globe turning eastward with an equator arrow, continuing from 50, with the question and the
energy figure over its night side. The figure and wording match captions 108 to 111. es12 items are present.

Low, not blocking: without clouds the globe looks more like a map than the old one did.

## Shot 52: SEND BACK

From frame 0 to about frame 96 (4 s) the globe spins, with the spin arrow, under the tag **"Case 3: no spin left"**.
Motion of the continents is steady to about frame 60, then slows. The wind-down illustrates the sentence, but the tag
and the picture disagree, which es12 forbids. After it stops there is only a slow push, which is fine. Otherwise the
shot is clearly better than the one it replaces.

**Smallest fix:** hold the globe still from frame 0 and remove the arrow; keep the push, text and framing. The 51|52 cut
then goes from turning to still exactly where the tag changes.

**Or, if the wind-down is wanted,** a new contract version would need wording such as this in es12:

> Shot 52 may open on the turning globe with its equator arrow and wind down to rest while the narration says the spin
> would have to be taken away. The tag "Case 3: no spin left" may show during that wind-down. The globe is at rest and
> the arrow gone before the words "take that spin away" end.

## End sequence v9: PASS

- Order is as the owner set it: hold 2 s, next-film glimpse 6 s, logo video 3 s, Like and Subscribe 8 s.
- The logo step matches the approved `landscape.mp4` frames, resampled to 24 fps.
- All five es15 credit lines are on the held card word for word, with the night-lights credit as well.
- The glimpse globe is smaller than in v20 and now clear of the emblem and of "Coming next".
- New: frames 180 to 191 dissolve from the glimpse into the logo video. No jump.
- Nothing is under the emblem box in the hold or glimpse. The pointer hand briefly covers letters of "Like" and
  "Subscribe" and runs off the bottom edge, as in v20.
- The sound stream decodes identically to v8. Not heard.

For the build: keep the emblem off the Like and Subscribe frames (192 to 455 of this file), as v20 did. The v9 record
says `lay_on` includes `cta`, but the held picture is the logo itself.

## Contract wording

None needed for 48 to 51 or the end sequence. Only 52, and only if the wind-down stays (above).

Not judged here: the held card still carries the "Some clouds estimated" line (finding F01 of the full-master review),
which es15 requires word for word and which belongs to shot 65. Rights rows, the build inputs and the gates were not
checked.

## Retest: shot 52, second render (25 December 2026)

**PASS.** sha256 `b693c0cabbaa0a2319eeaaea0ebb3f5ce2c0de76194bb30feea51b64a682fe11`; the file matches its pending row.
238 frames, 1920x1080, 24 fps, BT.709. Same limits as above: decoded frames and measurements only; not watched in real
time or heard.

- The spin and the arrow are gone from frame 0. From first frame to last the only motion is one even, slow push.
- 51|52: the globe keeps its place and size (within 2 px). The arrow stops and the tag changes on the same frame.
- 52|53: still a plain cut to a different look ("Today", clouds, captions); 53 is unchanged and not in this lane.
- No frozen or jumping frame; the one peak (frame 133) is the text changing. Nothing with detail is under the emblem box.
- Text is complete and in the same order as before. es12 items for this shot are present.

The first-round SEND BACK is closed. No new contract wording is needed.

## Build rows (current hashes)

Reviewer: independent clip-review agent, Claude Sonnet 5.6 (an AI model; did not make these clips; decoded frames only, not watched in real time or heard)

| Shot | sha256 | Verdict |
|---|---|---|
| 48 | c1de7150b23685cc48f66c5533c3bfebe8b5c1de0a3abc1b617bd183ade6c76e | ACCEPT AS CLIP |
| 49 | e5fc4a66be26e368274b3cc1de43f5cb917f84163e84de8294cbb0f4d8925530 | ACCEPT AS CLIP |
| 50 | bbe0ec00077fb1e31c72698e55c0f29198578c90d6101a15e4903769eadac429 | ACCEPT AS CLIP |
| 51 | f571d0eba31fbac7207069deb2ce3d8a848436e055f07e86d4f491c813dd856f | ACCEPT AS CLIP |
| 52 | b693c0cabbaa0a2319eeaaea0ebb3f5ce2c0de76194bb30feea51b64a682fe11 | ACCEPT AS CLIP |
