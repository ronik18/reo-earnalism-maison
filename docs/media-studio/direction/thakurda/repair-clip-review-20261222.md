# Thakurda: independent review of the isolated repair clips (22 December 2026)

**Reviewer.** An independent agent running on Claude Opus 5.6 (`claude-opus-5-6`), which made none of these clips. It read the
makers' records before looking, so this is not a blind review.
**Scope.** Clip verdicts only. Nothing here accepts a cut, a scene or the film, and no register row closes on it. Section S was
not judged.
**CURES** means: in its own slot, the clip removes the fault the register row states and carries no high defect of its own.

## Method and limits

- Every file's sha256 was computed and matches the record. Every frame was decoded; all frame counts match.
- Every frame was compared with a separate bicubic resample of the named still at the recipe's rectangle (source hashes also
  checked). Mean difference 1.45 to 1.56 of 255 levels; the worst 24-pixel block on any frame is 5.0. So each clip is its still
  under a camera move on every frame: no hand, face or object changes inside a clip, and what is wrong in the still is wrong on
  every frame.
- No flicker: the largest frame-to-frame change of mean luma is 0.28. No dropped or repeated frame (`S5b` is still on purpose).
- Looked at by eye: slot-first, middle and slot-last frames of the clips, hands and marks enlarged, and samples at 400 to 640 pixels wide.
- **INSUFFICIENT EVIDENCE, all clips:** real-time viewing, how a move feels, rhythm against the voice, sound, and every join
  with cut j's own frames (cut j is not in the container). Neighbour comparisons below use the stills behind j's shots.

## Verdicts

| Clip | sha256 | Row | Verdict |
|---|---|---|---|
| `THK-F2-W2-twoshot` | `1815244b4838d461cedfb08433f2cabc67ff0b346ce2b9812a98eb183f439960` | F2, F2-N1 | **CURES** (used with B) |
| `THK-F2-B-giver` | `d44711bb0899ab97b454518324aa2e6cfd14b585fe4c6d4afd1a946e26680257` | F2, F2-N1 | **CURES** (used with W2) |
| `THK-F3-S2-sandals` | `8163d5701f0fbb95ab09e55f0beea28cd51b98ba8c44afa47e08fe517135e243` | F3-I, 09:19.250-09:21.708 | **CURES** its part |
| `THK-F3-S3-invitation` | `95d2afbfc9577c7681ab1f08b5d18f1ed62bfcb03ac93cce65c7c5e4f5b6466a` | F3-I, 09:21.708-09:28.583 | **DOES NOT CURE**: right man, but a six-digit hand on every frame |
| `THK-F6-S4-balance-ext` | `49f199624678dcd548d327ad12ea9ee69211dceef169423defcb9425001833cb` | F6 | **CURES** its part |
| `THK-F6-S5a-face-canon` | `9c4babbb87710f866d8f8c40240cf5bd11179dc68565186ab1bb7a67d8018360` | F6 | **CURES** its part, on the condition below |
| `THK-F6-S5a-face-jfamily` | `842b0b5a9afb87257fdf1b3889840f0420d2f3ec47471e551dbc8c2c5d48afe2` | F6 | **DOES NOT CURE** |
| `THK-F6-S5b-youngman` | `0bddb51c3fef32a4fe595459de2fac4ca06bac4c2077bf84dd06c2b09f7b4c8e` | F6 | **CURES** its part |
| `THK-F6-S6-speaker-canon` | `d3499d2124ebcdff3c625ea35ed619be2bfebfb114e675412c36cf0cd7aff96d` | F6 | **CURES** its part, on the condition below |
| `THK-F6-S6-speaker-jfamily` | `4e702c2fd8e69f6828970cc59b3a7124c97cc29144fa6c8faeb722b9c7299ae3` | F6 | **DOES NOT CURE** |

Variants also decoded: `THK-F2-A-listener` (`917c68fb…`) **CANNOT JUDGE**, because it depends on the animated clip's frames
before it, which are not here; no hand is in its frame. `THK-F3-S3e-invitation-early` (`f454feb8…`) **DOES NOT CURE**: same
picture and same hand as `THK-F3-S3-invitation`, held longer.

## Findings

Frames are clip frames, counted from 0; the slot starts at frame 12. Pixels are 1920x1080.

### F2 and F2-N1

One giver, one packet, one screen direction across both clips. The visible hand is sound: a thumb and separate finger knuckles,
the same on every frame. The seated man's hands never enter: the lowest source row shown is 548 (W2, first frame) and the
bottom edge there holds sleeve only. F2-N1 is cured in both clips.

| Clip | Where | Sev. | Finding | Smallest fix |
|---|---|---|---|---|
| W2, B | all frames | medium | The fist and packet sit low (W2 about rows 830-1080, x 320-520; B about rows 770-1080, x 1020-1250). A bottom caption at rows 955-1025 will cross the fist wherever its line is wide enough, and the packet is the point of the scene. | Set cues 149 and 150 to the top position, then look at the burned frame |
| B | all frames | low | The fist is cut by the bottom edge throughout. The asset record says "the whole fist"; that is not so. | Correct the record. A lower frame would lose his head and a wider one would let the seated hands in |
| W2 | all frames | low | The back of the giver's hair is cut by the left edge. The record says "both heads whole". | Accept, or correct the record |
| W2, B | all frames | low | Soft against neighbouring full-frame pictures (enlarged 2.35x and 2.48x). Lines stay clean at full size and it does not show at phone width. | Accept, or enlarge the still cleanly |

Not caused by these clips: the man who answers at 08:20.9 has a short beard, so the old man still changes there (row R-FACES).

### F3-I

| Clip | Where | Sev. | Finding | Smallest fix |
|---|---|---|---|---|
| S3 invitation | all 189 frames; slot-last frame x about 1330-1690, y about 730-985 | **high** | The hand at screen right has **six digits**: four fingers, a thumb across the palm, and a second thumb-like digit with its own nail at the outer edge. It is plain at full size and noticeable at 640 wide. The fault is in the still, so j's own shot 3 has it too; this repair holds it longer (6.9 s against about 4.5 s). | Re-render from the same still without hands: source rectangle about (245, 10)-(1107, 494.9), pushing to about (266.5, 22)-(1085.5, 482.7), 2.2x. A test of the first rectangle shows head and shoulders with no hand. Every frame needs a new check. It loses the open-handed gesture |
| S3 invitation | all frames | low | Green-hazel eyes; dark in the neighbouring pictures of him. | A colour correction of the irises only, or accept |
| S2 sandals | all 83 frames, about x 635-745, y 165-270 | low | The door plate carries lettering-like marks that spell nothing. The makers' record says the illegible plate is out of frame; that is the wall plate, and this is a second one. Very dark and not readable at phone width. | Flatten the marks inside the plate on the still, then re-render |
| S2 sandals | all frames | low | A bottom caption would touch the toes, as the makers say. | Set cue 169 to the top position |

The sandals clip shows six whole sandals in three pairs on every frame, and no person, so the bearded stranger is gone from that
span. In the invitation clip the man is white-haired with a large moustache and a clean chin, of the same general type as shots
1 and 4 though drawn differently. The wrong-face fault is therefore gone; the hand is what blocks the clip.

### F6

| Clip | Where | Sev. | Finding | Smallest fix |
|---|---|---|---|---|
| S5a and S6 jfamily, as a pair | all frames | **high** | They do not read as one man: S5a has black eyebrows, no cap and a grey jacket; S6 has white eyebrows, a red cap and a dark wrap. F6 asks for the same old man. Both also have a goatee, against the clean-chin ruling. | Do not use the pair; use the canon pair |
| S6 jfamily | all frames; at slot end about x 1330-1440, y 915-1000 | medium | Leftover strokes of a half-removed signature, with a smudge on the post edge beside them. | Clean the still; moot if the clip is dropped |
| S6 canon | cut S5b to S6 (27:21.167) | medium | Same face, but the white kurta and window room of S5a have become a dark wrap and an outdoor gate, 2.5 s later. Same man, different place and dress in one embrace (row F6-N1). | Not curable by framing alone. Owner accepts it, or a new picture |
| S5a, S6 canon | against shots 3, 8 and 15 | condition | The pair cures F6 **only if** shots 3, 8 and 15 also carry the canon pictures. Beside j's goateed shots 3 and 8, the changing old man returns. | Change all five together |
| S6 canon | all frames, about x 968, y 55 at slot start | low | A single drop hangs on his forehead, above the eyes, like a stray tear. | Paint out the drop on the still, then re-render |
| S6 canon | whole slot | low | He weeps heavily about 10 s before the narration says his tears fall (27:31). | Timeline owner's choice; a listener should judge it |
| S5a canon | slot-last frame 118 | low | The push reaches about 1.17x at the cut, not the 1.22x stated: the fastest part lies in the tail handle. | Re-time the move to finish at the slot's last frame |
| S5b | all frames, about x 1530, y 368 | low | A broken white mark on the ear, neither earring nor highlight. | Paint out on the still, then re-render |
| S4 | all frames | low | The balance does not work as an object: its right beam end is empty and the right pan stands on the base. It is in j's own picture and is now held 1.7 s longer. | Accept, or replace the still later |

With S4, S5a canon, S5b and S6 canon, no picture shows two men apart under the embrace line, and the full-bearded man is gone.
**The embrace is still not shown** (row F6-G stays open). Whether the push into his face reads as being drawn in is
INSUFFICIENT EVIDENCE: the acceleration is measured, the feeling is not.

## What this means for the register

- F2 and F2-N1: clips usable; caption position to be settled on the cut.
- F3-I: the sandals clip is usable. The invitation needs the hands-free re-render and a new independent look before it is laid in.
- F6: use the canon set only, with shots 3, 8 and 15 changed in the same edit.
- Every row still needs the repaired cut itself reviewed, with sound and in real time.

## Addendum, 22 December 2026: the hands-free invitation clip

`THK-F3-S3-invitation-nohand`, sha256 `3fda50c3f578a24c6ef5f815c345ecbb4501108681c3d07e00cb10a9c59d1f34`, row F3-I,
09:21.708-09:28.583. It replaces `95d2afbf…`, whose verdict above stands. Same reviewer and method. **The rectangles used are the
ones this review suggested**, so the reviewer did not make the clip but is not at arm's length from the framing choice.

**Verdict: CURES** its part of F3-I. No high defect.

- **Every frame:** 189 of 189 decoded and compared with the still at the recorded rectangles (mean difference 1.44, worst
  24-pixel block 3.7 of 255). Largest luma step 0.10, no repeated frame.
- **Hands:** none on any frame. The first frame's rectangle contains all the later ones; its lowest source row is 494.9, and both
  hands begin below it. Looked at full size at the first and slot-last frames: only sleeve, collar and neck at the bottom edge.
- **Identity:** the same man as in `95d2afbf…`: white hair, large white moustache, clean chin, white wrap. No beard, no other face.
- **Does it still answer the finding without the gesture?** Yes. The finding is that another man speaks the invitation, and here
  the right man is alone on screen for all of it. He leans in with an earnest, raised-brow look.

| Where | Sev. | Finding | Smallest fix |
|---|---|---|---|
| all frames | medium | His green-yellow eyes are now larger and show even at 640 wide; the next picture of him (shot 4) has dark brown eyes. | Recolour only the irises to dark brown on the still, re-render, new check |
| all frames | low | The picture alone no longer says "invitation"; the voice and caption must carry it. | Accept, and ask it in the viewer test T-F3 |
| all frames | low | Softer: enlarged 2.23x to 2.34x, sharpness 28 against 84 for the clip it replaces. Outlines stay clean and it does not show at phone width. | Accept, or enlarge the still cleanly |

INSUFFICIENT EVIDENCE, as before: whether 6.9 s on one close face feels like a stall, sound, and the joins with cut j's own frames.
F3-I stays open until the cut is reviewed; F3-R (the reply about rain) is untouched.

## Addendum 2, 22 December 2026: the brown-iris invitation clip

`THK-F3-S3-invitation-nohand-browniris`, sha256 `b4e10ac95234331be7174f6cdb6319858546cee56f8d945a7073cb6eeb9e8785`, row F3-I, same
slot. **Verdict: CURES** its part of F3-I, and the medium eye-colour finding on `3fda50c3…` is **FIXED**. Prefer this clip.
The recolour was this review's suggestion; another worker made it.

- **Only the irises differ.** The recoloured still differs from the original in 645 pixels, all inside the two iris circles. All
  189 frames were compared with the same frame of `3fda50c3…`: outside the eyes no pixel differs by more than 15 of 255 (mean at
  most 1.0), which is encoding noise. Framing, hands (none) and face are unchanged, so the first addendum's other points stand.
- **Colour.** Dark brown in both eyes on every frame (mean RGB about 87, 47, 35 and 82, 43, 30, varying by at most 2.4 levels
  over the clip). It reads as the same brown eyes beside the still behind shot 4, at full size and at 400 wide.
- **Flicker.** None: iris colour moves at most 1.4 levels between frames; largest whole-frame luma step 0.13.
- **Low, all frames:** the outer rim of each iris is slightly stepped on its right side when enlarged about four times. Not seen at
  normal size. Accept, or feather the mask by one pixel at any later re-render.

INSUFFICIENT EVIDENCE as before: real-time feel, sound, and the joins with cut j's own frames. F3-I stays open until the cut is reviewed.
