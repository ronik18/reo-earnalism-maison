# Independent review: look proof v6 (shots 14, 21, 11), 17 December 2026

Reviewer: an independent Claude sub-agent that did not make this work. No repository file other than this one was written.
Nothing was re-rendered, no provider was called, nothing was committed. Private reference images are cited by id only.

## 1. What was reviewed and how
- Clips in the maker's scratch folder `look/v6/raw/`: `shot-14-finished.mp4`, `shot-21-finished.mp4`, `shot-11-finished.mp4`.
  sha256 checked first and equal to the README "Look proof v6" table (`9eb8b5a2...`, `c08cbd37...`, `4e728af8...`).
  ffprobe `-count_frames`: 284, 263, 158 frames; 1920 x 1080, 24 fps. Frame numbers below are 0-based (t = frame / 24).
- Same method as the v5 review. Every frame decoded and measured by script: luma above 120 in rows 929-1079 and outside
  x 96-1824; mean absolute frame difference (MAD) at 640 x 360; 8 x 8 block difference at 640 x 360; label fade curves
  (99.5th percentile luma of each label's box, every frame); block runs along the bar in 11; colour of the night side and
  terminator. Every frame kept at full size and at 640 x 360; every 6th frame looked at as a sheet; every frame or every
  2nd frame looked at full size around the events (21: 60-126 and 186-230, path head 66-83, arc 196-206; 14: 200-236;
  11: 58-93 laying, 96-156 bracket and labels). Last frames of all three looked at full size.
- Word times from `timing-v3.json` (shot-relative frames). Judged against `look-spec-v1.md` sections 7, 8, 11, plan v4
  rows 11, 14, 21, amendment 1 (third clarification), the v5 review (same ids and scale) and the README claims.
- Reference ids compared, by attribute: R01, R04 (globe finish, naturalistic colour), R02, R03, R05, R06 (day-night
  boundary, night lights), S01 (labels in a layered picture, hierarchy), S02 (motion informed by the subject).
  Maker's contact sheet not relied on.

Scale as before: MEETS = at the reference on look and truth with no high defect; NEAR = at most one attribute below, no
high defect; BELOW = anything else.

Checked on every frame of all three: no pixel above luma 120 in the caption zone (max 99.7, 99.7, 106.7 in 11, 14, 21) or
outside x 96-1824 (max 87.5). MAD max 2.18 (11, frames 84-86, the last blocks), 1.43 (14, 235-240, the hand-off glow),
2.77 (21, 198-202, Sun line, arc and the mark's last turn); medians 1.1-1.2; no global flicker, no isolated spike. Every
on-screen string is a plan string or the root-decided `ground` (V38 decision). All labels inside the frame.

## 2. Status of the v5 open defects and the maker's list
| id | v5 sev | status | frames; what I measured |
|---|---|---|---|
| V38 | high | FIXED | 14: `stopped` at full level (luma 203-207) to 211, fading 212-216, at background (16-17) from 217. First cyan on the ground floor at 224-226 (a few px), growing to a full arrow by 236. No frame shows `stopped` while the ground arrow has length. `ground` box p99.5 200-209 on every frame 196-283; `ground: stopped` present on every sampled frame 0-210 |
| V39 | medium | PARTLY, now low | 14 frame 283: shafts about air 445 px, sea 380, ground 155, core 90. The ground arrow is clearly smaller than air and sea and grows as they shorten; the core arrow is the smallest on screen. Plan's "small east arrow" is met in reading; the core still looks like the one that gave most |
| V40 | low | FIXED | 21: path head first a dot at 68, grows with the shaft 69-83 (crops every frame); 14: ground head grows with its shaft 226-236. No full-size head alone |
| V41 | high | FIXED | 11: every frame 58-93 cropped at full size: unit block and head whole on each. Unit block RGB (248, 254, 255) on 80, 87, 88, 157; no dark wedge, no split |
| V42 | low | PARTLY (low) | 21: upper stub now 300-330 px at y 355, so star line 1 reads from the start dot (573, 355). Lower stub at y 665 still points at the Earth's left limb; it reads as "this path belongs to the Earth", acceptable. The path still floats 270 px off the orbit it stands for |
| V43 | medium | FIXED | 21 frame 96 box x 590-640, y 480-560: RGB of luma 15-70 pixels (33, 31, 32), magenta share 0.0 % (v5: 51, 34, 40). 21 frame 262 and 11 frame 157: night medians luma 8-10, mid-tones slightly blue, 0.0 % magenta. Night side dark with city lights, comparable to R05/R06 in kind |
| V44 | low | FIXED | 21 `angle exaggerated` full at 194 (`Sun` ends 196.6); `24 h` full 217 (`24` ends 221.6); `23 h 56 min` full 124. 14 `air` full 118 (word ends 125.8), `sea` 135 (141.1), `core` 160 (160.3), `spin is conserved` 243 (`ground.` ends 252.5); `not final` 242 at 50 against word end 49.0 (90 % at 48, one frame, negligible). 11 bracket notch full at 89, `24 x` full at 95 (`twenty-four` ends 97.3); the figure no longer hangs from an undrawn notch |
| V45 | low | FIXED | 14 frame 250 at 640 x 360: air and sea arrows separate; brightening stays in the stroke. Residual in V50 |
| V46 | low | FIXED | README v5 table relabelled (V20 marked superseded by V38; V29 claim withdrawn) |
| V09 | medium | NOT FIXED | 11 frame 157: 85.4 % of the title-safe area below luma 30 (frame 0: 93.6 %); x 700-1900, y 250-650 p99.9 luma 17. Upper right and lower right empty; for 2.5 s (0-60) the frame is a small planet in the upper left and a title |
| V17 | low | NOT FIXED | 14: core and ground leaders still cross the globe; the core leader ends on the core arrow's tail (283) |
| V18 | low | NOT FIXED | 14: walls mottled synthetic fills (283) |
| V22 | low | NOT FIXED (answered) | not re-measured; maker's account consistent with v5's measurement |
| V24 | low | NOT FIXED | 14: sea shell complete; `schematic, not to scale` on every frame |
| V34 | low | NOT FIXED | `not final` still a fragment; carried by the narration |

## 3. New defects
| id | shot | sev | frames | what I see | what to do |
|---|---|---|---|---|---|
| V47 | 14 | low | 217-230 | When `stopped` fades, the `ground` leader's left end stays where `stopped` ended and then slides left to the word over 12 frames: gap between `ground` (right edge about x 347) and the line 286 px at 218, 253 at 220, 200 at 222, 133 at 224, 66 at 226, 23 at 228, 11 at 230. For half a second a grey line hangs unattached in the frame | move the leader's end with the fade (same 0.3 s) or draw the leader from `ground`'s edge from frame 0 with `: stopped` placed after it, so only the words fade |
| V48 | 21 | low | 189-201 | The arc and `angle exaggerated` arrive first (arc and label from 189, full 195), the Sun line only from 193 (full 201): for about 6 frames the arc hangs with one bounding line, and three elements arrive within 0.5 s (spec 7: at most one new element in any 0.4 s; the plan itself pairs the line and the label) | draw the Sun line first (lead 6-8 frames), then the arc along it, then the label; keep the label full by 196 |
| V49 | 11 | low | 62-157 | The lower-right spin arrow on the planet ends 5-10 px above the 2nd-3rd copy of the bar; its glow meets the bar's glow, so at viewing size the spin arrow seems to run into the bar | shorten or rotate that one dash so it stops at least 20 px clear of the bar, or drop the dash nearest the bar |
| V50 | 14 | low | 0-283; 245-283 | `ground` is drawn dimmer and greyer (p99.5 luma 200-209) than air, sea, core (255), so the subject of the shot reads as secondary; at the conclusion the core arrow turns into a white blob in the core and is hard to read as an arrow at 640 x 360 (frame 250) | give `ground` the label ink of the others once `stopped` is gone; keep the core arrow's shape visible when it brightens (narrower glow, or keep a cyan edge) |

## 4. Verdicts
| shot | verdict | what keeps it from the next level |
|---|---|---|
| 21 | MEETS (low end) | The fact is drawn right on every checked frame: at 54-70 the mark lies on the Sun line with the star line through the Sun; the mark turns east through 360 degrees over 72-114 and lies on star line 2 at 114; the Earth advances counter-clockwise on an orbit centred on the Sun (frame 262: Earth centre about (641, 666), Sun (1340, 355), distance 766 px against 767 at the start dot); the final mark angle 23.4 degrees against the Sun direction 23.9 degrees, extra angle in the sense of the spin and labelled `angle exaggerated`. Globe finish and night side now at R01/R04/R06 for a diagram at this scale; hierarchy clear (S01). Not higher: lows V42 and V48 |
| 14 | NEAR | No high defect; the label is now true on every frame. One attribute below: the base picture's finish (V18 synthetic walls, with V17 leaders across the globe) against S01/R04. Lows V39, V47, V50 |
| 11 | NEAR | No high defect; 24 equal blocks (frame 157: 24 runs, lengths 48-50 px, pitch 55-56 px, copies RGB about (180, 254, 254), the last run merged with the head), bar laid 62-88, `24 x` only after the last block, so the count is true of what is drawn. One attribute below: composition (V09, medium): the frame is 85-94 % empty and the planet sits in one corner |

## 5. Section 11 bar
**Met: yes.** All three shots are NEAR or better, no high defect is open, and shot 21 MEETS.

## 6. Remaining work, and finish against design
The bar is met, so no change is needed for roll-out. What remains, cheapest first:
1. 14: V47 (leader moves with the fade) and V50 (`ground` in full label ink): string-free finish changes, one render.
2. 21: V48 (Sun line before arc and label): a cue reorder, one render.
3. 11: V49 (one spin dash clear of the bar).

On the maker's NOT FIXED list (V09, V17, V18, V24, V34): none keeps a shot below NEAR, and since 21 MEETS none keeps
every shot from MEETS. They are what keeps 11 and 14 from MEETS, and that gap is design, not finish: 11's emptiness
(85-94 % of the safe area dark in every round since v3, while every finish defect has closed) needs a different
composition, the cheapest being a larger planet centred left with the bar crossing it as a chord from the equator
(the "two speeds drawn on the planet" of section 11.2), which fills the middle without new strings; 14's flat walls and
crossing leaders need a rendered section (3D) or labels placed inside the cut. A seventh round of finish on the current
compositions would not lift 11 or 14 to MEETS; it is not needed for the bar.

Roll-out note: what is rolled out is 21's level of finish (real lit globe, dark night side, eased heads, labels full
before their word ends); the empty-frame pattern of 11 should not be copied to other ratio shots.

Open defects at current severity: high 0; medium 1 (V09); low 11 (V17, V18, V22, V24, V34, V39, V42, V47, V48, V49,
V50).
