# Thakurda: independent retest of repair clips, batch h2 (23 December 2026)

**Reviewer.** An independent agent on Claude Opus 5.6 (`claude-opus-5-6`) that made none of these clips. Nine frames of every clip were looked at before the maker's notes were read; full-size frames, frame steps and enlargements after.
**Scope.** The six clips of `repair-assets-20261223h2.md`, as assets only, against the conditions of `repair-clip-review-h-20261223.md`. Nothing here accepts a cut, closes a register row or accepts the film.

## Checks
- All six match the recorded sha256 and size. All are 1920x1080, 24 fps, silent, and decode in full with the stated frame counts.
- **Edge width** is in pixels at slot start / middle / end (lower is sharper), measured by this reviewer's own script on v1 and v2 alike. The enlargement is sharpened, so a lower figure means cleaner lines, not more drawn detail.
- **UNTESTED:** real-time motion (judged from frame steps and measured positions only), sound, Bengali speech, placement on the voice, and every join in the actual cut, which is not here.

## Verdicts
| Clip (THK-) | sha256 | Frames | Edge width v1 | Edge width v2 | Verdict | Replace v1 in the cut? |
|---|---|---|---|---|---|---|
| F4-S21-10-guest-v2 | `5ae7240b` | 203 | 4.8 / 3.3 / 2.6 | 1.8 / 1.5 / 1.4 | **CURE WITH CONDITIONS** | **Yes** |
| F4-S12-run-v2 | `6d970b7e` | 228 | S12a 3.2 / 3.3 / 3.6; S12b 2.1 / 2.3 / 3.4 | 1.5 / 1.6 / 1.6 | **CURE WITH CONDITIONS** | **Yes**, for S12a and S12b, private cut only until the run is changed |
| F4-S9-canon-v2 | `332abde4` | 156 | 2.1 / 2.3 / 2.5 | 1.3 / 1.3 / 1.4 | **CURE** | **Yes** |
| F4-S10-ganesh-v2 | `7e79d291` | 207 | 2.9 / 3.2 / 3.4 | 1.6 / 1.7 / 1.8 | **CURE WITH CONDITIONS** | **Yes**, private cut; clean the eye before a master |
| F4-S13-bow-v2 | `928b94ce` | 118 | 2.4 / 2.6 / 2.8 | 1.9 / 2.0 / 2.0 | **CURE WITH CONDITIONS** | **Yes**, as the interim clip of record |
| F1-title-collage-v2 | `245c20e3` | 111 | 1.3 / 1.3 / 1.3 | 1.4 / 1.1 / 1.2 | **CURE WITH CONDITIONS** | **Yes** |

## The first review's conditions
| Id | Condition | Status | Evidence |
|---|---|---|---|
| H-01 | S9 robe lifted and cooled | **FIXED** | Robe now 232, 232, 229 (was about 192, 180, 158). Skin and lines look unchanged |
| H-01 | Blue line on the shoulder | **FIXED** | Gone. Two or three pin-point specks remain where it crossed other lines, seen only when enlarged |
| H-01 | Lay the scene 20 clips together | **UNTESTED** | No cut here. S9 and S12 whites now agree |
| H-01 | Staring eyes (noted, no fix asked) | **OPEN** | Unchanged, low |
| H-02 | S10 ear fleck and lever handle | **FIXED** | Neither is visible |
| H-02 | Eyes brown | **FIXED** | Very dark brown, no blue-green |
| H-02 | Spectacles, only if his other pictures have them | **FIXED** in identity | Both frozen servant sheets show no spectacles. The removal left a new blemish: R-01 |
| H-02 | End near 2.1x; softness | **FIXED** | Edge width almost halved. The background stays soft and reads as depth |
| H-02 | Fuller hair, no forehead mark | **OPEN** | Low. Brows are now grey, nearer the sheet |
| H-03 | S12 no closer than about 2x; speck; loose white triangle | **FIXED** | All three confirmed. A faint pink patch stays in the moustache, low |
| H-04 | Keep him in frame, or cut to a doorway crop | **FIXED** | In frame from first to last; the shot ends on him with the open door |
| H-04 | "Do not describe the move as his run" | **OPEN** | The clip now stages a run, and it does not read as one: R-02 |
| H-05 | S13 walls, light, handle | **FIXED** | Pale walls, brighter, no handle. The dark door behind him still differs from S12's daylight; that join is UNTESTED |
| H-05 | The gesture is a salaam | **OPEN** | The wrong gesture is out of frame, but no salaam is shown |
| H-05 | A Bengali viewer's opinion | **UNTESTED** | None asked |
| H-06 | S21-10 opening no tighter than about 2x | **FIXED** | The guest is sharp from the first frame; the old man is present at once |
| H-06 | Dark brow | **FIXED** | Now pale. Its outline is rough and slightly blue when enlarged, low |
| H-06 | No moustache in profile; two painting styles | **OPEN** | Stays with R-FACES |
| H-07 | Title pictures lifted | **FIXED** | Mean brightness 49 to 44 of 255 (v1: 24 to 27). Lower corners readable |
| H-07 | Skyline of Bengal | **FIXED** | Thatched huts, coconut palms and a pond. No tower, no hills |
| H-07 | Compare with the cut's own collage | **UNTESTED** | Not here |

**REGRESSED:** none of the old conditions. New faults are below.

## New findings
| Id | Clip | Sev. | Finding | Smallest fix |
|---|---|---|---|---|
| R-01 | S10 | medium | Where the spectacles were, a dark smear runs from the far eye to the far ear and across the nose bridge, with a pale fleck on the nose. It is visible at full size without enlarging, looks like a bruise, and is held 7.6 s. The near ear lobe's lower edge also lost its outline | Redraw it by hand on the still: one clean lower lid, plain skin to the ear, one nose line, the lobe outline. Same camera |
| R-02 | S12 | **medium** | The run is a glide. From about frame 130 to 214 he crosses about 0.4 of a frame width in 3.5 s, with a side sway of about 25 px and a bob of about 10 px. That is a shuffle's pace. Shoulders and arms are rigid, his blank look does not change, he does not face the door, and he stops well short of it though the words say he reached it | See below |
| R-03 | S12 | low | Jagged tone patches on the wall at right, from about frame 175 to the end | Smooth that wall area |
| R-04 | S13 | low | Each bow is a dip of about 28 px of 1080: a nod, not "সন্নতদেহে". Garment is tan (203, 188, 162) beside the white of S9 and S12 | About double the dip if no edge shows; whiten the garment as in S9 |
| R-05 | Title | low | The dark panel behind the name ends as a straight band across the pond sky | Fade it over a longer distance, or darken that sky evenly |

## Does the added movement read as life?
- **S9, S10:** yes in the steps seen. Breathing is small and no face warps. Blinks last a few frames. S10's lids are slightly paler than his skin.
- **S21-10:** yes. Drift and candle flicker are slight.
- **S13:** the nod with closing eyes is the most lifelike movement of the batch.
- **S12-run:** the panting and trembling before the run are acceptable. The run itself looks like a **puppet being slid**.

### S12: is the cut-out acceptable, or does it need tighter framing?
The legs are not the fault: he is framed from mid-chest throughout, so none are missing on screen. Tighter framing would not help, because the stiff shoulders and the slow travel give it away, and it would bring the softness back. It is still better than v1, where he slid out of frame.

**Changed method before a master:** do not show the crossing. Hold the panting to "ছুটিয়া", then cut hard to the open doorway from the same still, without him, with a quick push towards the light, about 1 to 1.5 s. Then cut to him already at the door. The words carry the run and nothing false is drawn. If one take must be kept, finish the crossing in about 1.2 s, with a stronger bob, and end with him at the door frame.

## S13: which clip of record?
**v2, as the interim.** v1 shows a plain namaskar while the voice says "সেলাম", so its picture contradicts the word. It also shows ochre walls, a cream pagri and a lever handle. v2 shows only a man bowing twice with lowered eyes: true to "বারম্বার", silent about the hands, and nearer S9 and S12. It loses some of the stoop. This differs from the maker's proposal to keep v1. It does not close the salaam.

**Truthful alternative without a generator:** shorten S13-v2 to the bowing words and cut to the guest on "ইংরাজবেশধারী". The existing still `f01s020-14--c1` shows him in top hat, black coat and gloves in a doorway, head lowered. Crop out the red lamp and the plate on the wall, which look modern. A doorway insert with the waiting carriage (`f01s020-15--c1`) is the second choice. Both show what the sentence says and neither pretends to show the gesture. First check they are not already used next to this slot. A true salaam still needs a new picture, which is the owner's decision.

## Title lettering
"ঠাকুর্দ্দা" and "রবীন্দ্রনাথ ঠাকুর" are correctly formed and legible. The author's name is thin and small, and its last letter touches the panel divider at mid-clip. A Bengali reader's confirmation is UNTESTED.

## What to lay
All six v2 clips are better than their v1 in a private cut. Lay S9, S10, S12-run and S13 together. Before a master: R-01, R-02 and the salaam decision. R-03 to R-05 are finishing work. R-FACES stays OPEN.
