# Thakurda: independent review of repair clips, batch h (23 December 2026)

**Reviewer.** An independent agent on Claude Opus 5.6 (`claude-opus-5-6`) that made none of these clips. The task named the clips and gave the maker's enlargement figures and the two film places. One full-size frame of each clip (first and last for the embrace) and the frozen sheets were looked at before the maker's notes were read. The start and end frames, the enlarged details and the neighbouring stills were looked at after.
**Scope.** The nine clips of `repair-assets-20261223h.md`, as assets only. Nothing here accepts a cut, closes a register row or accepts the film.

## Method and limits
- All nine clips and both derived stills match their recorded sha256 and size. All are 1920x1080, 24 fps, silent, and decode in full with the stated frame counts.
- Every frame was measured for change against the frame before and for brightness. Frames looked at by eye: slot start, middle and slot end of each clip (the title at 6, 55, 60 and 98), and steps through S12b and S21-10.
- **Softness** is the median width in pixels of the strongest edges at full size, at slot start / middle / end. It depends partly on the drawing, so it is a guide, not a pass mark. The title collage, which is reduced and not enlarged, measures 1.5.
- **UNTESTED:** real-time motion, sound, the Bengali speech, caption timing, and every join in the actual cut. Cut j is not here. Placement on the words rests on the maker's estimates.

## Verdicts (clip frames count from 0; the slot starts at frame 12, except the title at 0)
| Clip (THK-) | sha256 | Frames | Edge width | Verdict | Why |
|---|---|---|---|---|---|
| F4-S9-canon | `95320d7e` | 156 | 2.2 / 2.4 / 2.6 | **CURE WITH CONDITIONS** | Canon white moustache, brows and side hair, clean chin. Robe is grey-beige where the words say white (H-01) |
| F4-S10-ganesh | `e718db9e` | 207 | 2.9 / 3.1 / 3.3 | **CURE WITH CONDITIONS** | Removes the wrong turbaned man. Soft; the servant is off his sheet (H-02) |
| F4-S12a-face | `83c986e8` | 142 | 3.4 / 3.5 / 3.7 | **CURE WITH CONDITIONS** | Goatee, wall lettering and hand smear are gone and the fear reads. Visibly soft (H-03) |
| F4-S12b-door | `547cadb0` | 110 | 2.1 / 2.3 / 3.2 | **CURE WITH CONDITIONS** | Same three faults gone, but the move leaves him behind (H-04) |
| F4-S13-bow | `5ecd8ff0` | 118 | 2.5 / 2.6 / 2.8 | **CURE WITH CONDITIONS** | Goatee gone, canon face, both hands sound. The gesture is not a salaam (H-05) |
| F4-S21-10-guest | `6ee973d5` | 203 | 4.8 / 3.1 / 2.5 | **CURE WITH CONDITIONS** | The fish and two-mouthed pot are gone and the guest matches the friend's sheet. The opening is too soft (H-06) |
| F1-W2-elder-canon | `93e65e46` | 197 | 2.4 / 2.5 / 2.7 | **CURE** (its part of F1) | The canon face, clear and warm, no blemish seen. Best picture of the batch |
| F1-title-collage | `3ca3707c` | 111 | 1.5 / 1.5 / 1.5 | **CURE WITH CONDITIONS** | Same elder as W2, title and author's name spelled correctly and legible. Two conditions (H-07) |
| F6-S5c-embrace | `2e657837` | 252 | 2.1 / 2.3 / 2.5 | **REJECT** | Not an embrace, and visibly a paste-up (H-08 to H-10) |

## The embrace: is this picture acceptable as the film's emotional end?
**No.**
- **The staging says the opposite of the words.** The full composite shows the young man's profile pointing right, away from the old man, who stands behind his shoulder and looks out past us. The crop hides most of that profile, but the ear and jaw still show which way he faces. Nobody is held: no arm, no hand, no cheek on a shoulder, no weight. The heads only overlap. It reads as an old man leaning in behind someone who has turned away.
- **It looks assembled.** Thick, even black outlines run round the head, the hair and the shoulders beside the fine brown lines of the old face. The collar has a ragged grey edge, a ghost of the old wrap and lines that stop in mid-cloth. The pale garment is flat, with almost no folds. The young man has a yellow rim light that the old man lacks. All this shows at full size without enlarging.
- **The tears are over-stated at this size.** Three thick glassy tubes are already complete on the first frame, but the words bring his tears only later, at shot 8. Held 9.5 seconds and unmoving, they look like plastic.
- **Dress:** a tan coat with a grey neck stripe, not the frozen cream panjabi and shawl.
- What is right: the old man's face is the canon man, and his joy is real.

**Changed method.** Do not repaint this composite: the young man's pose is the cause. Make the one new still already specified as NA-28-EMBRACE in the repair direction: seen from behind the young man's shoulder, he faces the old man, whose cheek rests on the shoulder with eyes shut; at most one whole hand flat on the shawl. That needs the owner's decision on generation. **Until then use the reviewed canon route:** S4-balance-ext, S5a-face-canon at its full length, S5b-youngman, S6-canon-v2, with S3, S8-v2 and S15-v2. It does not show the embrace either, but it does not contradict it. F6-G stays OPEN.

## Findings and conditions
| Id | Clip | Sev. | Finding | Condition or smallest fix |
|---|---|---|---|---|
| H-01 | S9 | medium | Robe measures about 192, 180, 158 (RGB) while the words say "শুভ্র"; the hair beside it is pure white, so the cloth reads as grey. A blue line crosses the shoulder. Round staring eyes suit fear more than dressing up | Lift and cool the cloth only. Lay all five scene 20 clips together |
| H-02 | S10 | medium | Against the servant's sheet: spectacles, near-black brows, blue-green eyes, fuller hair, no forehead mark. Small white fleck at the ear lobe. Modern lever handle on the door. Softness shows at full size, chiefly in the door, less in the face | Paint out the fleck and the handle; tint eyes brown. The spectacles are already in cut j: keep them only if his other pictures there have them. Hold the end near 2.1x |
| H-03 | S12a | medium | Softest face of the set, plain at full size beside S9. A white tooth-like speck under the moustache; the side whisker is a detached white triangle. Western shirt collar where S9 has a band collar | Re-render no closer than about 2x; remove the speck. Collar: accept for this short slot |
| H-04 | S12b | **medium** | "ছুটিয়া দ্বারে গিয়া" says he runs to the door. Here he stands still, slides out at the right edge by about frame 96, and the shot ends on a bare wall and an empty door | Keep him in frame with a smaller push, or cut on "ছুটিয়া" to a doorway crop. Do not describe the move as his run |
| H-05 | S13 | **medium** | The words are "সেলাম করিতে করিতে"; joined palms are a namaskar. The gesture was already in j's still. S12b leaves pale walls and daylight; S13 arrives at cracked ochre walls in low light, in a plain wrapped garment. Lever handle on the door | Usable for the face. Grade towards S12b and remove the handle. A Bengali viewer must say whether the gesture jars; a true salaam needs a new picture |
| H-06 | S21-10 | medium | At slot start the guest is 2.9x enlarged and plainly blurred for about the first second. The old man enters from about frame 42 and is clear by about 78, so "তিনি" is not badly misplaced. In profile he shows no moustache and has a dark grey brow, unlike the canon; j already uses this still, now held 7.5 s. The guest is painted more realistically than he is | Re-render starting no tighter than about 2x. The profile fault goes to R-FACES, OPEN |
| H-07 | Title | low | Pictures are very dark (mean brightness 24 to 27 of 255) and the lower corners nearly vanish on a phone. The skyline has rocky hills and a lantern tower that do not look like Bengal | Lift the pictures slightly and swap or crop the skyline. Compare with j's collage before replacing it |
| H-08 | S5c | **high** | The young man faces away and there is no clasp | New picture, as above |
| H-09 | S5c | **high** | Visible paste-up: outline weight, torn collar, flat cloth, mismatched light | As above |
| H-10 | S5c | medium | Heavy unmoving tears before the words bring them; wrong coat | As above |

## Motion
Each clip is a camera move on one still, except the title, where several stills slide. No face, hand, cloth or flame moves in the frames seen. Changes are smooth, with a largest brightness step of 0.7 of 255 (S12b). Eased clips have 6 to 15 almost still frames, from the ease at their ends. So these are clean slides, not living shots; the longest holds are S10 (7.6 s), S21-10 (7.5 s) and S5c (9.5 s). Whether the pace holds is UNTESTED.

## What this means
- **Ready as an asset:** W2-elder-canon, in place of the earlier W2-elder. Its use beside the title needs both to carry this elder.
- **Better than what they replace, and usable in a private cut now, with the conditions met before a master:** S9, S10, S12a, S12b, S13 (all five together), S21-10 and the title collage.
- **Not to be laid:** S5c-embrace.
- From 20:24 scene 21 still shows a goateed old man with black brows, so the scene 20 cure moves the face change to that cut. R-FACES stays OPEN.
- The possible repeated word at 20:10 (row F4) is a sound question and is UNTESTED here.
