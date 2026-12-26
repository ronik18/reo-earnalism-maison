# Independent review: tide shots rebuilt on the corrected geometry (Earth flagship shots 43, 45, 46 and the shot 57 variant)

Reviewer: independent visual reviewer (did not make the clips). Date: 18 December 2026. Read only; nothing in the repository was edited.
A clip verdict here is never a shot acceptance, a film acceptance or a rights clearance. The maker's figures were treated as claims; every
figure below was measured on the decoded files.

## Verdicts

| Clip (repository path, sha256) | Verdict | Open findings |
|---|---|---|
| `media/composite-packageE-r2/shot-43.mov` (04e3b24f…) | **ACCEPT AS CLIP** | Low only: R43-02 (carried), R43-r2-01, X-r2-01 |
| `media/composite-packageE-r2/shot-45.mov` (324ce4a8…) | **ACCEPT AS CLIP** | Low only: R45-04 (carried), R45-r2-01, R45-r2-02; contract note C-01 for root |
| `media/composite-packageB-rev4/shot-46.mov` (cd9d6962…) | **SEND BACK** | R46-r4-01 Medium (outline drawn 4.5 s with no schematic/exaggerated tag); one-line fix; C-01 |
| `media/composite-packageB-rev4/shot-57-tide.mov` (a11a0349…), variant of accepted 57 (99181b51…) | **REPLACE** | Low only: R57t-01, R57t-02, R57t-03 |

(Paths are under `production/audiovisual/earth-stops/`.)

## Integrity

- sha256 of all four files equal the order's values; the neighbours used for the cuts equal `assembly/source-rulings.json` / `review-state.json`:
  42 `composite-packageE/shot-42.mov` 703ecb23…, 44 `diagram-clips-fix5/shot-44-finished.mp4` 9c4d8224…, 47 `diagram-clips-fix5/shot-47-finished.mp4`
  1cd157a1…, 56 `composite-rollout-r3/shot-56-variant.mov` c88afe58…, accepted 57 `composite-packageB-rev3/shot-57.mov` 99181b51…,
  58 `diagram-clips-rollout2/shot-58-finished.mp4` 51e9e3c4… (shot 58 is accepted in `review-state.json`; `source-rulings.json` has no row for it).
- Frame counts 211, 267, 115, 82 equal timing v5 (shots 43, 45, 46, 57). All four: ProRes 422 HQ, 1920x1080, yuv422p10le, 24 fps, tagged tv range,
  bt709 primaries, transfer and matrix.
- Levels (10-bit, every frame): Y 62 to 899, U 311 to 650, V 324 to 602. The 62 is the same 1-2 code encode undershoot at sharp light-on-black edges
  judged invisible in the last review; no new level problem.
- Plate windows match the manifests and the specs (43 and 57-variant zoom 1.05; 45 zoom 0.774 static; 46 eases from 45's window to zoom 1.05).
  Frame-to-frame differences: no spike other than the planned moves (45 none; 46 a smooth ease, mean per-frame difference rising 1.1 to 5.7 and
  back to 1.3 over frames 6 to 42; 43 and 57 variant small steady values). No pop or flicker.

## Geometry measured on the pixels (question 1)

Method: on every frame, the blue outline stroke was isolated by colour and an ellipse fitted to it (the spin arrow of shot 57 masked out); the
Moon marker was found as the grey disc blob (area 922 px, the r19 marker); from those, the Moon's angle about the outline's centre, its
distance from that centre, the outline's axis angle, and the Moon centre's shortest distance to the outline. "Halo gap" = that distance minus 24
(the marker's dark halo); "visible gap" = clear dark space between the marker's rim (r about 20) and the stroke's outer edge (half width 2).

| Shot | R (ring / 1.23) | Outline a, b (fit) | Ring (Moon distance) | Min halo gap | Min visible gap | Axis vs Moon | Moon room to frame edge (halo) |
|---|---|---|---|---|---|---|---|
| 43 | 515.5 | 572.5, 518.0 (1.11 R, 1.005 R) | 634.0 | 37.1 px (f147) | 39 px | 0.1-1.2 deg (lag 0) | 248 px |
| 45 | 380 | 421.8, 381.8 | 467.4 | 21.1 px (f99) | 23 px | 0.0-0.4 deg (lag 0) | 48.3 px (f244, top) |
| 46 | 380 -> 515.5 | 421.8 -> 572.5 | 467.4 -> 634.0 | 21.5 px (f7) | 23.5 px | 0.0-0.4 deg (lag 0) | 173 px |
| 57 variant | 515.5 | 572.4, 517.8 | 634.0 | 47.3 px (f26) | 49 px | 23.7-23.9 deg trailing (lag 24, intended) | 50.3 px (right edge) |
| 57 accepted (for comparison) | 515.5 (old ring 545, not 1.23 R) | 572.1, 521.8 | 545.0 | **Moon 18 px inside the outline** | none | 23.7-23.9 deg | 121 px |

- Two bulges, one toward the Moon and one away, aligned with the Moon on every frame where the outline shows (45 and 46 as the Moon moves; 43 fixed
  at 155 deg; the 57 variant trails by the intended 24 deg, which is the physics of that shot: a lagging bulge spinning Earth up prograde, with
  the spin arrow counter-clockwise like the Moon).
- The Moon is outside the outline on every frame of 43, 45, 46 and the 57 variant. Root's working figures are met: at least 20 px at the wide view
  (45: 21.1, a 1 px margin) and at least 30 px where R is 450 or more (43: 37.1; 46 after the push: 61 px centre-to-outline, 37 halo; 57 variant 47).
  At 390 px wide the gap in 45 is about 5 px and the Moon still reads as separate from the outline (checked on the 390 still at frames 105 and 246).
- The light fill between the limb and the outline now makes the lobes read as two crescents of water, toward and away from the Moon, at 1920 and
  at 390. This is the change that closes the old Medium findings.
- Nothing implies the real tide is that tall: 43 carries 'not to scale' (from f45) and 'exaggerated' (from f103, the frame the outline appears);
  45 carries 'schematic' from f39 (the frame the outline appears) to the end; the 57 variant carries 'exaggerated' from f20. Exception: shot 46
  (R46-r4-01) and the first 0.8 s of the 57 variant (R57t-01).

## Closure of the last review's findings (question 2)

| Finding (last review) | Status now | Evidence |
|---|---|---|
| R43-01 Medium: bulges read as brackets; Moon inside the water outline; illegible at 390 | **CLOSED** | Moon outside by 37 px of halo gap on every frame; filled crescents read as two lobes at 1920 and 390. |
| R43-02 Low: 'far side' 1.0 s before 'far' | **OPEN, unchanged** | Still frame 169 for the word at frame 193 (reading-tail rule; recorded in the manifest's retime log). Acceptable as anticipation. |
| R43-03 Low: 'far side' leader ends on the clipped arc end | **CLOSED** | The leader now ends on the far tip (about 1716, 782), which lies inside the drawn band. |
| R45-01 Medium: Moon halo on the limb, Moon inside the outline, ellipse reads as an orbit | **CLOSED** | Ring 1.23 R, Moon 21-23 px clear of the outline on every frame, 85 px clear of the limb; fill reads as water, dashed ring as the orbit. |
| R45-02 Low: nothing marks a bulge meeting the coast | **CLOSED** | Gold pulse on the coast marker at f105-112 (Moon passes the coast's direction, 184.4 deg, at f104.7; word 'meet' f105) and f200-207 (far tip passes it at f199.4; 'about' f201). |
| R45-03 Low: 'schematic' read into the credit | **CLOSED as stated**; replaced by R45-r2-01 | The tag now sits under 'coast' (see question 4). |
| R45-04 Low: Moon passes over the coast leader | **OPEN** | Moon centre within the halo radius of the leader on f102-105 (closest 7.4 px at f103). Four frames, during the meet pulse. |
| R45-05 Low: Moon halo about 6 px from top and bottom edges | **CLOSED** | Halo at least 48.3 px inside every edge (f244, top). |
| X-03 Low: credit breaks after 'a' | **CLOSED in these clips**; new cut effect X-r2-01 | 'sea ice added from / a separate composite' on 43, 45, 46 and the 57 variant. |
| 45-to-46 continuity conditions (last review, question 1) | **MET** | See question 5. |
| Plan departures on 45 (no push; 1.07 laps) | unchanged, recorded | Window still static; Moon a0 107 deg, about 1.07 laps. |

## Findings

Frames are clip frames from 0; seconds = frame / 24.

### Shot 43

- **R43-r2-01 Low, frames 169-210 (7.0-8.8 s): the 'far side' leader is long and runs inside the far lobe.** Label at top right, two lines,
  text box x 1727-1817, y 64-199 (inside title safe, 7 px from its right limit). The leader leaves (1772, 166), crosses the dashed ring at about
  y 225, enters the lobe at about (1740, 450) and runs 330 px down inside the fill, 25 px left of the outline, to end with its dot on the far tip
  (1716, 782). It reads: the eye follows a white line to a dot on the tip of the far crescent, and white against blue does not confuse the
  ring or the outline. The crossing of the ring is not a defect. The run inside the lobe slightly splits the crescent at 390 px. Optional fix:
  enter the lobe nearer the tip (label lower in the right margin, about y 650-700), so the leader is short and crosses the outline once.
- **R43-02 Low (carried):** see the table above.

Timing: title at f5, retires f151-159; ring, Moon and 'not to scale' at 'Moon' (f45); outline, fill and 'exaggerated' at 'two' (f103); near-lobe
highlight at 'one' (f143); 'near side' at 'near' (f153); 'far side' and far highlight at f169. Items on screen at most 5 (f153-159 and f169-210:
'not to scale', 'exaggerated', 'near side', 'far side' as one statement with a leader, credit unit).

### Shot 45

- **R45-r2-01 Low, frames 91-266 (question 4): 'schematic' reads as a sub-caption of 'coast'.** 'coast' (cap band y about 510-560, label size)
  and 'schematic' (y about 590-632, smaller) sit 30 px apart at the same x, 600 px from the outline. A viewer reads "coast / schematic" as one
  label, the marker being schematic, rather than as the tag that declares the tide outline exaggerated. Not wrong in what it says, but the
  outline itself is never labelled in this shot. Smallest fix: put the tag beside the outline (for example right of the ring at about
  x 1780, y 1000, or above the ring's top), or add 'exaggerated' there, as 43 and 44 do.
- **R45-r2-02 Low, frames 216-266 (question 4): row 2 at full strength for 1.9 s.** 'today: / every 12 h 25 min' is full from about f190 to the end
  (3.2 s, plus about 0.3 s fading in 46). 'stopped Earth: / about every 13.7 days' fades in from f216 ('13.7'), is full from about f222 to f266
  (1.9 s), and fades out over 46's first 8 frames. The narration speaks the same words ('a high tide about every 13.7 days', f180-265), so the
  reading load is shared with the ear. At 390 px both rows read (cap height about 7 px). I judge it sufficient; it needs a person's real-time
  viewing. The reading-tail rule is met (2.1 s from the cue to the end).
- **R45-04 Low (carried):** see the table above.
- **C-01, contract note for root (not a clip defect):** R-D4 counts a shot's seconds toward the 35 per cent plate share "only when the rendered
  planet fills at least a third of the frame area". At R 380 the disc covers 21.9 per cent of the frame (a third needs R of about 469). Shot 45's
  11.1 s therefore no longer count, and shot 46's first 28 frames (about 1.2 s, until the push brings R past 469) do not count either. Under the
  first build 45 counted (36.5 per cent). Root's lane total must be recomputed before the master. If the total falls under 35 per cent, root
  must decide whether the wide view stays.

Timing: coast marker f13 ('stopped'); ring, outline, fill, Moon and 'schematic' f39 ('bulges'); the Moon is still to f57, ramps over 0.6 s,
then turns steadily at 45.6 deg/s counter-clockwise (prograde seen from above the north pole); coast pulse f92-99 ('coast'); meet pulses as
above; rows at 'high' (f184) and '13.7' (f216). Items on screen at most 4 (two panel statements, 'coast', credit unit; 'schematic' is a tag).
Moon room to every frame edge at least 48 px of halo.

### Shot 46

- **R46-r4-01 Medium, frames 8-114 (0.33-4.79 s): the tide outline is drawn with no 'schematic' or 'exaggerated' tag.** 'schematic' retires with
  45's carried items (fading out from about f1 to f8), and nothing replaces it. Meanwhile the push (frames 6-42) enlarges the lobes to their
  largest in the sequence (57 px between the limb and the tip), and the words are "the water follows the Moon". The order's own criterion
  (exaggeration declared wherever the outline is drawn) fails for 96 per cent of the shot. Smallest fix: do not retire `c_sch` (it can stay at
  110, 632, alone once 'coast' leaves), or add 'exaggerated' at the outline; nothing else in the clip needs to change.
- Everything else reads well:
  - The opening is a true state match (question 5).
  - The push is a smooth ease. Mean per-frame difference rises from 1.1 to 5.7 and falls back to 1.3, with no steps. The zoom grows 36 per cent
    in 1.5 s while the Moon decelerates from 45.6 to 1.5 deg/s. A person should check this combined motion in real time; I did not find a defect.
  - The old panels fade before 'assumes the water / follows the Moon,' arrives at 'assumes' (f12), in the same slot.
  - 'ignores the / Sun's tides' arrives at 'ignores' (f68), and the dashed Sun marker strikes through from f68.
  - At most 3 items are on screen.
  - The credit unit stays in the same place as in 45.
  - The ring stays 27 px or more from the credit, and 77 px or more from the panels.

### 57 variant

- **R57t-01 Low, frames 0-19 (0-0.8 s):** the outline fades in from frame 0, and 'exaggerated' arrives at 'tides' (f20). The accepted 57 has the
  same opening. Fix: bring the outline in at f20 with its label, or bring 'exaggerated' in at frame 0.
- **R57t-02 Low (plan departure):** the window holds still; the plan row asks for "slow crop drift" (accepted 57 drifts 14 px). Declared in the
  spec, to keep the ring clear of the credit and the Moon 48 px inside the right edge. Only the Moon (3.3 deg over the shot) and the spin arrow
  move. The shot lasts 3.4 s, so R-D1 is met.
- **R57t-03 Low:** the credit is set in 6 short lines at y 640 ('rendered from / satellite data, / not a live view / or a photograph'), against 4 lines in
  43-46. It is legible and inside the safe area. The choppier breaks are the price of the ring's room.

## Questions 3 to 7

**3. Shot 43's 'far side' label and leader.** It reads, and the leader's crossing of the ring and the outline is not a defect: the line is white and
thin, ends in a dot on the far tip, and the label is two short lines in the clear top-right corner. The only weakness is the 330 px run inside the
lobe (R43-r2-01, Low).

**4. Shot 45's 'schematic' under 'coast', and the panel times.** They read as one label pair ("coast / schematic"), not as two separate things
(R45-r2-01, Low). Panel times are covered in R45-r2-02.

**5. Cuts (measured on the decoded last and first frames; mean luma 8-bit, Rec. 709).**

| Cut | Mean luma | Measurement | Judgment |
|---|---|---|---|
| 42 (accepted) to 43 | 28.5 to 26.1 | Window identical to the first build of 43. The limb on rows 540 and 800 is the same within 1 px (700/1739 against 701/1738; 114/1669 both). | Clean geometric match; the overlays change completely (new section). **X-r2-01 Low:** the credit's line break changes at this cut: 42 shows 'sea ice added from a / separate composite', 43 'sea ice added from / a separate composite'. The word 'a' jumps between lines in a block that should stand still. Fix: re-break 42's credit (and the earlier package E shots 36 and 40 that share it) or accept the step. |
| 43 to 44 (accepted) | 30.3 to 9.5 | Section change to the vector diagram. | Clean. The two depictions now agree: the Moon outside an elongated bulge in both, which closes last round's inconsistency. |
| 44 to 45 | 11.4 to 15.6 | Vector "Today" Earth and Moon, then the wide pole-on view. | Clean section change; same relationship (Moon outside the bulge). |
| 45 to 46 | 22.1 to 22.1 | Plate, text, panels, credit and coast marker identical. Pixels differing by more than 8 levels (8-bit) outside a box round the Moon's two positions: 9,867 (more than 1 level: 13,365; more than 0.5: 22,252). All of them lie on the outline and fill, which rotate by one frame step (1.9 deg), plus one dot at the coast marker (about 1004, 560). The Moon moves from 130.9 to 132.8 deg, one frame step at 45's rate. | **A true state match: the action continues across the cut.** My counts differ from the maker's 6,262 only by threshold and box; the cause is the same, the intended one-step motion. |
| 46 to 47 (accepted) | 32.2 to 8.6 | Section change to the vector "Today" Earth. | Clean. |
| 56 (accepted variant) to 57 variant | 34.3 to 26.8 | Accepted 57 gives 34.3 to 26.3. | Same as the accepted cut: sunrise limb to the pole-on globe. Clean. |
| 57 variant to 58 (accepted) | 29.2 to 6.1 | Accepted 57 gives 27.7 to 6.1. | Same as the accepted cut. Clean. |

**6. 57 variant against accepted 57: REPLACE.**
- **Same row rule:** 3 items in both ('exaggerated', 'direction only', credit unit).
- **Same captions:** both carry 'exaggerated' and 'direction only' and the same credit wording; only the variant's line breaks differ.
- **Same timing:** 'exaggerated' at 'tides' (f20); 'direction only', its leader and the spin arrow at 'begin' (f37).
- **Same physics:** a bulge lagging 24 deg, a counter-clockwise spin arrow, and the Moon moving from -4 to 8 deg.

The variant is the better shot for the film:
1. In the accepted 57 the Moon sits 18 px inside the water outline on every frame. That is the same reversed relationship root ruled out after
   the package E review. The variant puts it 47 px of halo outside.
2. After the rebuilt 43, 45 and 46 (and the vector 44, 47 and 48), the accepted 57 would be the one shot in the film where the Moon is inside
   the water. The variant draws the same schematic as all the others.
3. The filled lobes make the trailing bulge (the subject of the line "the Moon's tides would begin to spin Earth back up") readable as water
   behind the Moon. In the accepted shot it is a stroke almost on top of the ring.
4. Its credit break matches 43-46.

It loses the slow drift and takes a 6-line credit (R57t-02, R57t-03). Neither outweighs a reversed physical relationship, so it is not merely equal.

**7. Row count, safe areas, 390-wide legibility, tags, levels, frame counts.**
- **Row count:** the most items at once are 5 in 43, 4 in 45, 3 in 46 and 3 in the 57 variant, all within the R7 limit. The credit unit counts
  as one item (a); panel and leader statements count as one each (b), never more than two at once; 'schematic' counts as a tag (c).
- **Safe areas:** all text is inside title safe; 'far side' in 43 is the tightest, 7 px from the right limit. The Moon marker's halo stays at
  least 48 px inside every frame edge in 45 and at least 50 px in the 57 variant.
- **Legibility at 390 px wide:** checked on 43 f193, 45 f105 and 45 f246. Every label and panel reads; panel caps are about 7 px tall and the
  credit about 6.5 px.
- **Colour tags and levels:** see Integrity.
- **Frame counts:** they equal timing v5.

## What I did not assess

- Sound, narration, sync by ear and pacing.
- A person's real-time viewing, which is still owed for:
  - 46's push combined with the decelerating Moon;
  - 45's row 2 at 1.9 s of full strength;
  - 43's 'far side' arriving 1.0 s early;
  - whether a first-time viewer takes 45's 'schematic' as the label of the outline.
- Pre-encode frames.
- R-A2 register rows for '12 h 25 min' and '13.7 days'.
- Rights rows.
- The R-D4 lane total (C-01 names the change, but I did not recompute the film's 35 per cent share).
- The master and any platform encode.
