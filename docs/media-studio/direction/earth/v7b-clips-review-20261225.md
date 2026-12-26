# Earth version 7, lane B: rendered-clip review (shots 30, 33, 35, 41, 60, 63)

Reviewer: an AI model sub-agent (Claude Sonnet 5.6) that did not make these clips. **Decoded frames only:** it did not watch
any clip in real time and heard nothing. Word times come from `timing/timing-v7.json`, not from listening. Clips are
`media/diagram-master-v22b/`, each compared with the build the v21 edit list uses.

## Verdicts

| Shot | sha256 | Verdict |
|---|---|---|
| 30 | 227e1d7b56e2e3201694479d224ecae3f9060e9bbaf7eb0f7651d1f40fce6d3a | SEND BACK |
| 33 | c6b2fa2c0177bc286abffacf6b561d190b20799b84d8118c7b7241200cc181b7 | ACCEPT AS CLIP |
| 35 | 9f0dbaa0794cf394e879e634f3795c48ab8d9feb76a598a76f2661718f042a21 | ACCEPT AS CLIP |
| 41 | 014aa60b514b4eebb996037fcada7a74936cf6f185f3f8ed46491021721bc03b | SEND BACK |
| 60 | 70676358b4882c77c3d7f9dfd7077dcf1c855f620660bd11290b801f89c411ce | ACCEPT AS CLIP |
| 63 | 7dee96281b411abc5badaeed0cb8609969ed12f37cf8cfe39ebd6a21766711b0 | ACCEPT AS CLIP |

Both send-backs are one layout fault: a note set below the 5 % title-safe floor (x 96 to 1824, y 54 to 1026 at 1920x1080).
Nothing is clipped and both notes read at full size.

## Checks on all six

- Frame counts 381, 234, 208, 295, 306, 238 match the edit list. Full decode, no errors. 1920x1080, 24 fps, H.264,
  yuv420p, BT.709. Manifest clip and code hashes match the files.
- No first frame is empty. Nothing lies in the emblem area (x 1730 to 1920, y 0 to 180) on any frame.
- No text overlaps other text in the frames sampled (every 24th, plus chosen frames).
- No pop or flicker found by frame differences over every frame. One small single-frame step at frame 250 (shots 30, 41,
  60) is the encoder's second keyframe. The high pixel changes in shot 30, frames 102 to 138, are the Moon's intended move.

## Send-backs

### Shot 30 (3:53.8)

- **Title-safe, all 381 frames.** The new note `rendered from NASA lunar data, / not a photograph` reaches y about 1047
  and x 1832. `almost no air` reaches y about 1043 from frame 94; that one is unchanged from the replaced clip.
- **Fix.** Note baselines 985 and 1038 to 960 and 1012, right anchor 1835 to 1824. Set `almost no air` on baseline 1012,
  making room with a Moon radius of about 324 (from 340) and the tick moved with it. Same words and cues.
- All es07 must-shows present: rendered Moon lit from one side, day line moving the waning way, day bar, both
  temperatures `at the Moon's equator`, `almost no air`, case tag. No temperature colour.
- Against the replaced clip: better (Moon and title stand at frame 0, the note says it is rendered). Nothing else worse.

### Shot 41 (5:21.9)

- **Title-safe, all 295 frames.** `drawings, not photographs · sizes not to scale` sits on baseline 1050 and reaches
  y 1059: most of the line is below 1026, 21 px from the frame edge. **Worse than the replaced clip** (baseline 1025,
  bottom about 1034).
- **Fix.** Note baseline to about 1012. Make room by moving both text columns up about 36 px (name 710, `turns once in`
  770, figure 877, last line 950), globes radius 256 to 236 and centre y 418 to 400, divider end about 955. Same words,
  cues and note size.
- Must-shows present: both columns with their words and figures, case tag, note on every frame from frame 0.
- Against the replaced clip: far better as worlds. Mercury especially could pass as a photograph; the strengthened note
  is what prevents that, so it must stay on every frame.

## Accepted shots

### Shot 33 (4:19.7)

One cell, both end labels, `textbook picture: no rotation`, `back and forth`, case tag, no heat band. The globe's
geography does not move between frames 0 and 233, so the no-spin picture does not turn. Text inside title-safe. Larger
globe and heavier loop; nothing worse.

### Shot 35 (4:35.9)

- **Drift, measured.** Dashes were unprojected to latitude and longitude and correlated every 12 frames. All seven rows
  (from 29 S to 64 N) move 0.1448 to 0.1449 degrees a frame against 0.1449 for the globe's coded turn (30 degrees over
  207 frames): ratio 0.999 to 1.000. No drift of their own.
- **Geography.** None: one ocean tone with light, rim and nine plain latitude bands. No arrowhead on the belts, no belt
  name, no number, no second pattern. `schematic`, the labelled turn arrow, the dimmed bands and the closing line are present.
- **Low, not blocking.** With a featureless globe the turn shows only through the dashes, so a viewer may read all belts
  as winds blowing east, including the tropical ones, above all before the turn arrow arrives at frame 94. The replaced
  clip carried its streaks at the same rate, and es08 allows marks that are carried by the globe.
- Against the replaced clip: better (stands at frame 0; reads as a drawing, not as clouds). The dimmed dashes are faint.

### Shot 60 (8:05.5)

- **The removed dot: nothing required is lost.** es14 asks for no dot or seam. Axis 0 to 3, bar at 1.3, `about 1.3 ms`,
  zoom note, `2015`, source line, `In 2015` tag, and the 2020 to 2025 group below zero are all present.
- **Low.** The dashed link now starts on the dashed day ring with no marked point, so the join is a little less distinct.
  The ring and link still lead to the axis zero, and no mark can now be read as a data point.
- Against the replaced clip: better (chart frame and ring at frame 0, larger globe). Nothing else worse.

### Shot 63 (8:30.5)

`1.09 ms per century` and its bar now arrive at frame 148 (was 184), 36 frames earlier as asked. Bar lengths, figures,
labels and tag are unchanged, and the first and last frames read the same. The figure now lights about 1.5 s before
`though a shorter modern record` (frame 183); this is the intended G08 change.

## Words ahead of the voice (low, not send-back reasons)

All are unchanged from the replaced clips, except that titles now stand at frame 0 by the version 7 direction.

| Shot | On screen | Spoken |
|---|---|---|
| 30, 35 | title from frame 0 | begins frame 5; the title's last words at frame 38 (shot 30) and 33 (shot 35) |
| 33 | `no rotation` by frame 72 | `without rotation` from frame 98 |
| 41 | `a field, weaker than ours` from frame 225 | `field` 249, `weaker` 266 |
| 60 | `86,400 s` in the axis title from frame 0; `slightly shorter` from frame 252 | 138; 268 to 280 |
| 63 | `1.78 ms per century` well before frame 102 | `a little under two thousandths` from frame 102 |

No on-screen word adds a claim or contradicts its case tag.

## Retest (shots 30 and 41, re-rendered)

Same reviewer and limits: decoded frames only, not watched in real time, nothing heard. The rows and findings above are
the first round and stand for the builds they name.

| Shot | sha256 | Verdict |
|---|---|---|
| 30 | 996914bbae6d7220dd4cba4e13ad217503ea8c9daebc5fbb3b150bd949db5071 | ACCEPT AS CLIP |
| 41 | bc54915d739ba541c3f40722a22cb846c5e16255f16738a9c3dd1af1671274ab | ACCEPT AS CLIP |

Both: 381 and 295 frames, full decode with no errors, manifest clip and code hashes match, first frame not empty, emblem
area clear on every frame, no frame-difference step other than the keyframe at frame 250.

- **Shot 30: fixed.** The note now spans x 1162 to 1821, y 926 to 1021; `almost no air` ends at y 1013; the right-hand
  temperature ends at x 1821. All inside title-safe. The Moon is a little smaller; it, its tick, the label and the note do
  not collide in the sampled frames, including the move to the left. Words, must-shows and cue order read as before.
  One antialiased pixel column of the amber bar's end mark touches x 1824 from frame 316; it is not text and not a fault.
- **Shot 41: fixed.** The note now ends at y 1021 (spans x 471 to 1449, y 979 to 1021), with a clear gap below the last
  text line (ends y 961). No pixel brighter than the background lies outside title-safe on any frame. The globes are
  slightly smaller and higher and clear the case tag and the planet names. Words and cue order read as before.
- Against the first-round builds, nothing got worse beyond the slightly smaller Moon and planets. The low observations on
  words ahead of the voice are unchanged.
