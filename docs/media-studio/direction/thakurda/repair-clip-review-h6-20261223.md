# Thakurda: independent retest of repair batch h6, scene 20 (23 December 2026)

**Reviewer.** An agent that made none of these clips. It read the earlier context review and the batch JSON (which carries the maker's claims) before decoding, so this is not blind. The maker's `.md` was not read. Verdicts rest on decoded frames and measurements. Asset level only: nothing is accepted.

## Files
All five match the stated sha256 prefix and the JSON byte count: 1920x1080, 24 fps, yuv420p.

| Clip | sha256 begins | Bytes | Frames |
|---|---|---|---|
| S9 v3 | 998a87433bf9 | 4001939 | 156 |
| S10 v4 | edef131f512b | 3951244 | 207 |
| S12a v4 | 49e930b84646 | 3303790 | 174 |
| S13 v3 | 4bc1ecf7fa86 | 2356712 | 118 |
| S14 v4 | 44cf0b86ce6a | 3456490 | 148 |

## Verdicts
| Clip | Verdict | Replaces | Against the old version | Lay |
|---|---|---|---|---|
| S9 v3 | **CURE WITH CONDITIONS** | S9 v2 | Better | frames 12-143 on 28628-28759 |
| S10 v4 | **CURE** | S10 v3 | Better (light only) | 12-194 on 28760-28942 |
| S12a v4 | **CURE WITH CONDITIONS** | S12a v3 | Better | 12-149 on 28943-29080 |
| S13 v3 | **CURE WITH CONDITIONS** | S13 v2 | Better | 12-80 on 29147-29215 |
| S14 v4 | **CURE WITH CONDITIONS** | S14 v3 (not yet laid) | Better, with one new patch | 12-135 on 29216-29339 |

The timeline owner should lay all five. None of the conditions is bad enough to keep an earlier version. S12b v5 is unchanged. Lay S13 and S14 together.

## Earlier findings
| Id | Status | Evidence |
|---|---|---|
| J4H-7, three faces | **OPEN**, narrowed | See identity below |
| J4H-8, tan garment | **FIXED** | White in S13 v3, with the gold edge light kept |
| J4H-8 and R-04, small dip | **OPEN**, improved | Turban top travels 40 px against 20 px. It is still a dip, with no bow from the waist and no salaam |
| J4H-9, S12a still at the start | **FIXED** on measurement | Mean frame-to-frame change, frames 13-82: 1.23 against 0.46 |
| J4H-10, light | **OPEN**, much improved | Join table below |
| T-04, guest eyes | **OPEN** | The near eye is brown. The far eye has a new fault (H6-3) |
| T-04, mark under the ear | **OPEN** | The smudge is now a flat black block (H6-4) |
| T-04, beard, collar, tie | **OPEN** | Unchanged |
| H-02, Ganesh's hair and mark | **OPEN** | Only the light changed |

## Changes outside the intended corrections
Mid-slot frame, mean absolute RGB difference of 255 against the old version.

| Clip | Whole frame | Where it changed |
|---|---|---|
| S9 | 25.2 | Room, eyes, moustache. The body is otherwise near zero difference |
| S10 | 16.1 | An even lift of the whole picture; the bright doorway barely moves. No redraw seen |
| S12a | 5.3 | Face, moustache, collar. Figure outlines also differ, consistent with the earlier breathing. The wall is unchanged |
| S13 | 12.0 | Face tone, garment, and the deeper dip (which moves outlines). The wall is nearly unchanged |
| S14 | 20.2 | The lift of everything except the black hat, coat and beard; eyes; ear |

No largest frame-to-frame luma step exceeds 0.26 of 255 in any new clip.

## Identity of the old man (S9, S12a, S13, sheet side by side)
- **Now shared:** brown eyes, white pagri, brows, one moustache shape with turned-up points, close skin tone. It reads as one man by costume and moustache.
- **S9:** narrow, gaunt, seen from the front, with round staring eyes. The nose is long and straight.
- **S12a:** the nose is shorter than before but still long and bulbous. The neck is thin. The eyes are now open and round, where v3 was heavy-lidded. The turban is flat and tilted.
- **S13:** nearest the sheet: almond eyes, broad nose. It is younger and smoother, with an open neck and no band collar.
- **All three:** the turban has no top knot and each is built differently. The head shapes differ.

A viewer would probably accept one man. It is not the sheet's face three times.

## Artifacts, 1080p and phone size (390 px wide)
| Id | Clip | Sev. | Finding | Fix |
|---|---|---|---|---|
| H6-1 | S9 | low | Darkening the room left a light rim 1-2 px wide round the figure. At the turban edge it is about 30 levels above the wall (old: about 8). Faint at 1080p, not seen at phone size | Take the mask up to the ink line |
| H6-2 | S12a | low | The far eye is a small round iris filling a thick ring, with little white. It reads a little like a lens | Narrow the opening; show white at one side |
| H6-3 | S14 | medium | The far eye is now a brown disc with a pale ring and no white, unlike the near eye. It reads as a glass eye or monocle at 1080p; barely visible at phone size | Paint an almond with sclera, matching the near eye |
| H6-4 | S14 | low | A flat black block with straight edges, about 15 px wide, sits under the ear | Follow the hair outline, soften the edge |

No halo or hard mask edge was found on S13, or on the S14 hat and coat edges. Blinks sampled in S9, S12a, S13 and S14 close cleanly. S13 cuts away with the eyes shut at frame 80 (low).

## Joins, mean luma of first and last laid frames
Neighbours are decoded from the J4-h5 draft, all by one method.

| Join | With old clips | With h6 |
|---|---|---|
| Door shot to S9 (28628) | +111.9 | +86.0 |
| S9 to S10 (28760) | -72.1 | -30.2 |
| S10 to S12a (28943) | +38.3 | +21.9 |
| S12a to S12b (29081) | +11.5 | +11.1 |
| S12b to S13 (29147) | -1.7 | +2.7 |
| S13 to S14 (29216) | -43.1 | -26.7 |
| S14 to shot 15 (29340) | not measured | not measured: not in the draft |

The darkened S9 room is now grey-olive, between a dark hall and S10's brown and S12a's peach. The luma steps shrank; the three wall colours still differ.

## History, dress, ambiguity
Nothing unclothed and no new anachronism seen. The bow still does not show the salaam the narration names, and it is still on screen for "ইংরাজবেশধারী" until S14 takes over. Both are as before.

## UNTESTED
Real-time viewing, sound, speech and word timing, subtitles, and the clips laid in the cut.
