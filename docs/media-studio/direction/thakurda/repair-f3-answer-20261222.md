# Thakurda, repair packet THK-F3: the direction's answer to the held edit (22 December 2026)

**What this is.** The repair director's answer, item by item, to the timeline owner's held edit proposal
`production/audiovisual/thakurda/proposals/repair-f3-20261222/edit.HOLD.json` (literary branch at `c7053e58`;
packet THK-F3, master sha256 `8df59ffc…cdbbb`, state HOLD, dispatch false, three proposals none written).
It is a proposal to the timeline owner (WS-B2), who decides the cut. Nothing in it is acceptance of the film,
a review verdict or a native-language judgement. Every asset is PROPOSED: the maker does not approve its own
output. No generation and no paid call: each clip is one resample of a picture the title already has.

**Clock.** Frames are zero based on the original j clock, end exclusive, frame N shown at N/24 + 0.021 s
(pts 258 + 512 N at 1/12288), the same clock as the held file. The direction does not hold cut j. Every join
below is measured against j's own pictures re-rendered at the framing of the j plans (commit `edf4a7cc`), not
against j's frames; where a real cut frame of j matters, the timeline owner's reading of j wins.

## 1. Dispositions

| Item | Held instruction | Disposition | Delivered |
|---|---|---|---|
| S2 | "S2 fallback excluded. Request the clean parent, preserve all three pairs, branding and cue. No loop or stretch." | **SUPPLIED** (PROPOSED). The clean parent is found and verified; the insert is built from it. The hold fallback is withdrawn. | `THK-F3-S2-sandals`, sha256 `8163d5701f0fbb95ab09e55f0beea28cd51b98ba8c44afa47e08fe517135e243`, 1,324,492 bytes, 83 frames; clip frames [12, 71) for j [13422, 13481) |
| S3 | "S3 compare an entry 57 frames earlier with exit fixed at 13646. Verify inviter and both joins first." | **RECOMMENDED: the later entry, j 13481**, with the sandals insert before it. The earlier entry is built for the comparison and is the fallback if the sandals insert is not taken. | `THK-F3-S3e-invitation-early`, sha256 `f454feb8efed5b429ac9608f7625ea558075939664cb56ba708a555c3ffff11e`, 4,372,231 bytes, 248 frames; clip frames [14, 236) for j [13424, 13646), or [12, 236) for j [13422, 13646). The later entry is the clip already filed: `THK-F3-S3-invitation`, sha256 `95d2afbfc9577c7681ab1f08b5d18f1ed62bfcb03ac93cce65c7c5e4f5b6466a`, 3,315,034 bytes, clip frames [12, 177) |
| S6 | "S6 keep out until the repeated preceding action is resolved. No weather insert or substitute." | **AGREED HOLD.** `THK-F3-S6-sky-tumbler` stays out; nothing is supplied for j [13895, 14002). | none |

## 2. S2: the sandals insert from the clean parent

**The clean parent.** The picture j uses for scene f01s009 shot 14 is the adopted sandals picture, sha256
`fc642625683c09a3e195160be301ec334192faad509221c29dc7377ae8ba937e` (1344x768, 842,616 bytes; adoption
`adopt-f01s009-stills-9b1eade87c`, picked on 13 December as the candidate with "exactly three matched pairs").
No media index lists it under its own name, but its bytes are in the store: it is the member `f01s009-14.png`
of the inputs archive of the depth job that used it, indexed at
`production/audiovisual/thakurda/jobs/film-clips-thakurda-depth-ownerfix-20261213v/.media.json` (archive sha256
`0567a20c…2a32a0`, 7,722,814 bytes). Pulled by index, the member's sha256 equals the adoption's. So nothing has
to be requested and nothing generated. Not checked: the picture against j's frame 13284 (the held file's
footwear frame), because the direction has no j frame; the timeline owner can make that comparison.

**The clip.** `THK-F3-S2-sandals`: 1920x1080, 24 fps, H.264 crf 15, yuv420p, no audio, no caption, no logo;
12 handle frames, 59 slot frames, 12 handle frames. Source rectangle of the parent, in its own pixels:
(239, 255)-(1151, 768) at the first slot-side frame easing to (250, 267.4)-(1140, 768), anchored on the bottom
edge: a slow push in, where j's shot at 09:11.8 pulls out. The recipe is in `repair-f3-answer-20261222.json`
and renders with `repair-tools/render_repairs.py`.

- *All three pairs.* The six sandals and their shadows are inside the frame at the first, middle and last
  frame (looked at; `proof-F3-S2-caption-and-logo.png`). By the plan's numbers, j's own start framing of this picture
  crops the toes at the bottom edge; here nothing is cropped.
- *No loop, no stretch.* Every one of the 83 frames is rendered at its own position of one continuous move
  (largest frame-to-frame step of mean level 0.117); no frame of j is reused, held or re-timed.
- *Branding and cue.* Read here as the lockup and the burned caption of the master: the clip is clean and
  both are burned by the timeline owner's own assembly, as for every clip. Measured with the film's caption
  code at 1080 rows: the lockup box (x 1508-1872, y 48-157) lies on the dark door leaf at the upper right;
  cue 169 ("সকলে বিদায় লইবার কালে বৃদ্ধ", 09:19.266-09:21.572, wholly inside this span) as a bottom caption occupies rows 955-1025, over the
  sandals' cast shadows, and overlaps the toes by about 12 rows. The plan's own `caption: "top"` would put it
  at rows 76-146 over the lane, clear of everything; that choice is the timeline owner's. If "branding" meant
  the framed wall plate with illegible lettering at the upper left of the parent: this framing leaves it out,
  deliberately; say so and a wider framing follows.
- *Honest look.* The doorway arch, the lane beyond in warm light, three pairs of brown sandals across the
  bottom third. It is the softest of the three pictures around it (sharpness measure about 30, against 63 for
  the end of shot 1 and 95 for the invitation), because the picture is enlarged 2.16x to bring the sandals up;
  the same picture at j's own framing measures 43 to 47. It is also darker: see the joins in section 3.

**The hold fallback.** `THK-F3-S2-hold-fallback` (sha256 `81b88533…`) is withdrawn. The direction agrees with
its exclusion: it put two different drawings of the old man back to back at 1.3x.

## 3. S3: the two entries

| | Later entry (A) | Earlier entry (B) |
|---|---|---|
| Clip | `THK-F3-S3-invitation` (`95d2afbf…`) | `THK-F3-S3e-invitation-early` (`f454feb8…`) |
| j span | [13481, 13646), 165 frames, 6.875 s | [13424, 13646), 222 frames, 9.25 s (the clip also covers [13422, 13424)) |
| Picture and move | `stills/stills-thakurda-identity-redo/f01s010-3--c2.png` (`ffab5e45…`), full frame to a 5 per cent push | the same picture, the same first and last framing, the move spread over the longer hold |
| Words under the first frames | the gap after cue 169; "হঠাৎ বলিয়া উঠিতেন," starts 09:21.830, three frames after the cut | "সকলে বিদায় লইবার কালে বৃদ্ধ" (09:19.266-09:21.572): the gesture is on screen about 2.4 s before "হঠাৎ বলিয়া উঠিতেন," |
| What fills [13422, 13481) | `THK-F3-S2-sandals` | the invitation picture itself |

The exit is the same in both: the last frames differ by a mean of 0.806 of 255 levels.

**The inviter.** In both entries the person on screen is the old man of the scene's own family of pictures
(white hair, large white moustache, clean chin, white wrap), leaning forward with both hands held out, palms
up, toward screen right, in frame for the whole span. The words under [13481, 13646) in the j timing rows are
"হঠাৎ বলিয়া উঠিতেন," (09:21.830-09:23.750), "সে যেন হল," (09:24.438-09:25.660) and "তোমরা কবে আমার এখানে খাবে বলদেখি ভাই?" (09:25.820-09:28.168): the man gesturing is the man
the narration has just named and whose invitation it then gives. No other face is on screen. Read from the
title's script and timing rows; whether the picture and the line sit rightly together in Bengali is the
native listener's question, not settled here. One flag carried with the picture: his eyes read light
hazel-green here and dark in shots 1 and 4; the title's own review of 12 December set this shot's still aside
for the shorts for that reason. It is j's picture for this shot and stays the direction's; the independent
reviewer should see it at full size.

**The joins** (frame before and frame after; `proof-F3-joins.png`).

| Join | Colour step (delta E) | Lightness step | Sharpness before / after |
|---|---|---|---|
| B entry: end of shot 1 to the invitation | 4.32 | +3.83 | 63.5 / 95.1 |
| A, first cut: end of shot 1 to the sandals | 15.2 | -10.05 | 63.5 / 30.6 |
| A, second cut: the sandals to the invitation | 18.34 | +13.67 | 29.2 / 95.1 |
| for scale, j's own cut: end of shot 1 to the bearded man | 7.8 | +6.69 | 63.5 / 129.7 |
| exit, both: the invitation to shot 4 (13645 to 13646) | 5.74 | +0.76 | 85.9 / 115.7 |

- *B entry (direct).* Position: his face stays near the centre top (about 0.53 of the width in shot 1, 0.55
  in the invitation) and grows from a wide seated figure to a medium close one. Look: toward the camera in
  both. Light: the same warm lamp-lit room; the smallest step of all. What the numbers do not show: it is a
  cut in on the same man between two different drawings of him. The chair turns from orange to dark red, the
  face from narrow and grey to round and white, the hookah is gone, the lean changes side. With no picture
  between them the eye compares the two directly.
- *A entry (through the sandals).* Two cuts between unlike subjects, each a larger step in colour and
  lightness than j's own cut here (the threshold floor is darker than either room picture), neither out of
  the film's range. Position: the bright doorway sits centre and right, and the invitation's gesture and its
  bright opening are on the right, so the eye lands where his hands point. The two drawings of the old man
  are 59 frames apart and are not compared.
- *Exit (both).* Unchanged in kind from j's own cut from shot 3 to shot 4 (the same two pictures; shot 4 is
  `stills/stills-thakurda-identity-redo/f01s010-4--c3.png`, `d46c2e16…`, by the pick of 8 December, not checked against j): he goes
  from seated and reaching to standing in a passage with two neighbours behind him, face a little left of
  centre, looking at the camera, eyes dark. Light is level. The only difference from j is this side's framing
  (j's shot 3 ends on its widest frame; these clips end 5 per cent in). It is an existing seam of the scene,
  not made worse and not repaired by either entry.

**Recommendation: A, entry at 13481, exit 13646, with `THK-F3-S2-sandals` in [13422, 13481).**

1. The line is "হঠাৎ বলিয়া উঠিতেন,". With A the cut to the old man arrives three frames before that word and performs
   it; with B he has been holding the gesture for 2.4 s when the narrator says it.
2. A keeps the two unlike drawings of him apart; B sets them against each other in one cut.
3. A holds one still for 6.9 s; B holds it for 9.25 s, through four cues, with nothing else to look at.
4. The sandals are what the words of cue 169 describe, and the viewer saw them as the guests' sandals at
   09:11.8.

**If the sandals insert is not taken**, B is right and the hold fallback is not: enter at j's real cut from
shot 1 to shot 2 and nowhere later. By the j plan that cut is frame 13422 (shot 1 ends at 5.725 s of a scene
starting at 553.541 s); the held file asks for 13424. The direction cannot see which is j's real cut. If it is
13422, an entry at 13424 leaves two frames of the bearded man on screen, a flash; the early clip carries 14
head frames so that either entry can be cut from it.

## 4. S6: agreed, it stays out

**What repeats what.** As the direction reads the instruction: the proposed frames [13895, 14002) repeat the
frames just before them, j's shot 5 at about [13765, 13895). Both are the same picture
(`stills/stills-ed96d9b7-c1of4/f01s010-5--c1.png`, `d51b917f…`: the hazy sky through the barred window, the
brass tumbler on the sill) under the same kind of slow push; the proposal only steps in 1.26x. The viewer
gets one still for 9.9 s with a jump in the middle. If the timeline owner meant a different repeat, this
section answers the wrong question and should be sent back.

**Agreed, for these reasons.** The step in is too small to read as a new shot and too large to be invisible;
the picture halves in sharpness across it (108 before, 56 after) and jumps +9 in lightness; the tumbler it
was meant to show stays small. The direction's own hand-off flagged this cut. `THK-F3-S6-sky-tumbler`
(`317e51de…`) is withdrawn until the slot is reopened.

**Can existing footage resolve it?** Not with the sky: the scene has one sky picture and shot 5 uses it, so
any second use beside it is the repeat, whatever the framing. Rendering shots 5 and 6 as one move would remove
the cut and still leave 9.9 s on one still with no face, and it is the weather picture in that slot; not
proposed. The other scene-10 pictures in the title's folders were looked at again: the unused candidates of
the old man carry a goatee (`f01s010-1` c1 and c2, `f01s010-3` c1 and c3, `f01s010-4` c2 of the identity-redo
set) against the clean-chin ruling of 9 December, or show a different-looking face in a crowd (`f01s010-4`
c1); the plan's own picture for the shot is the bearded man. What existing footage can truthfully give this
slot is therefore only a return to a picture of the right man already seen in the scene, the speaker at rest
while he gives his reason ("ঠাণ্ডা হোক্‌," 09:39.120-09:39.885, "নইলে এ গরমে গুরু ভোজনটা কিছু নয়।" 09:40.451-09:42.907). That is a substitute; under the
hold it is neither built nor proposed here. It is named so the timeline owner knows what the direction would
bring if asked.

**What the hold costs.** With S6 out, j's own frames stay in [13895, 14002): the grey-bearded man with the
fan (`512eb91b…`), a different face from the old man of the rest of the scene. The scene's defect is then
repaired for the invitation and open for the reply. The viewer test of the direction (same old man
throughout?) should be read with that in mind.

## 5. The scene if the recommendation is taken

| j frames | j time | Picture | Words (j timing rows) |
|---|---|---|---|
| [13285, 13422) | 09:13.542-09:19.250 | shot 1 as in j | |
| [13422, 13481) | 09:19.250-09:21.708 | `THK-F3-S2-sandals`, clip frames [12, 71) | সকলে বিদায় লইবার কালে বৃদ্ধ |
| [13481, 13646) | 09:21.708-09:28.583 | `THK-F3-S3-invitation`, clip frames [12, 177) | হঠাৎ বলিয়া উঠিতেন, / সে যেন হল, / তোমরা কবে আমার এখানে খাবে বলদেখি ভাই? |
| [13646, 13895) | 09:28.583-09:38.958 | shots 4 and 5 as in j | |
| [13895, 14002) | 09:38.958-09:43.417 | as in j (held; open) | ঠাণ্ডা হোক্‌, / নইলে এ গরমে গুরু ভোজনটা কিছু নয়। |
| 14002 on | 09:43.417 | as in j | |

Sound and captions are untouched in every row.

## 6. Files, checks, and what is not established

| File | sha256 | Bytes |
|---|---|---|
| `repair-f3-answer-20261222/clips/THK-F3-S2-sandals.mp4` | `8163d5701f0fbb95ab09e55f0beea28cd51b98ba8c44afa47e08fe517135e243` | 1,324,492 |
| `repair-f3-answer-20261222/clips/THK-F3-S3e-invitation-early.mp4` | `f454feb8efed5b429ac9608f7625ea558075939664cb56ba708a555c3ffff11e` | 4,372,231 |
| `repair-f3-answer-20261222/proofs/proof-F3-S2-caption-and-logo.png` | `a3ef5c676406c82d05d711f661f5a1ff3d9ae678e015938dab78aaca38ba335d` | 1,450,352 |
| `repair-f3-answer-20261222/proofs/proof-F3-joins.png` | `e86997c048f46938ea43c1915059f2a132be8989bfc3c55e00596b1225005298` | 3,630,361 |
| `repair-f3-answer-20261222/proofs/proof-F3-sandals-framings.png` | `8ae12b78caa951e8fb6261454644e7a25a2eb35b50f2ef8aa44c7726d78d67df` | 2,801,678 |

The media are in the private store by the two indexes of that folder (`clips/.media.json`,
`proofs/.media.json`) and are not in git. Recipes: `repair-f3-answer-20261222.json`. Measurements:
`repair-f3-answer-20261222.results.json`.

Checked by the maker: both clips decode to their expected frame counts (83 and 248) at 1920x1080 and
24 fps; largest frame-to-frame step 0.117 and 0.098 of 255; first, middle and last frames looked at; the
parent's hash equals the adoption record's.

Not established:

- j's real cut frames at 13422 or 13424 and at 13646, and every join against j's actual frames (no cut j here).
- Why the held file asks for 57 frames rather than the 59 the plan arithmetic gives.
- Whether the timeline owner's "branding" and "repeated preceding action" mean what sections 2 and 4 take them
  to mean.
- How the sandals read at phone size under the bottom caption, and whether the softness shows in motion.
- Anything about sound: none of this was heard.

State of the finding in the feedback cycle: UNTESTED for the invitation (nothing is cut, no viewer has seen
it) and OPEN for the reply at [13895, 14002).
