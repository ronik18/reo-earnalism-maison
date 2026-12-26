# Independent re-review C: rebuilt diagram clips 06, 09, 20, 25, 30, 32, 60 (fix pass 1) and 17, 35 (roll-out 2)

Earth flagship, "What would happen if Earth stopped rotating?". 1920 x 1080, 24 fps, no audio track.
Reviewer: an independent review agent that did not make these clips. Written 2026-12-18. Read only on the repository; nothing
re-rendered, committed or sent anywhere. All figures below are my own measurements on decoded frames, not the maker's.

## Read this first
- This review accepts or rejects single clips only. It is not acceptance of a scene, the cut or the film, and not a release decision.
- Frame numbers are 0-based (t = frame / 24).

## Clips and encoding
| Clip | sha256 (first 16) | Frames (decoded) = spec | Colour tags | Declared in `assembly/source-rulings.json` |
|---|---|---|---|---|
| `media/diagram-clips-fix1/shot-06-finished.mp4` | 9ad0edd11df87cd6 | 258 = 258 | none | yes (BT.601, tv) |
| `.../diagram-clips-fix1/shot-09-finished.mp4` | ef9c187e5938b759 | 185 = 185 | none | yes |
| `.../diagram-clips-fix1/shot-20-finished.mp4` | ecbdd86fd19394a5 | 204 = 204 | none | yes |
| `.../diagram-clips-fix1/shot-25-finished.mp4` | e3fb76896c16f9b7 | 152 = 152 | none | yes |
| `.../diagram-clips-fix1/shot-30-finished.mp4` | 0a4976cb60dd2792 | 381 = 381 | none | yes |
| `.../diagram-clips-fix1/shot-32-finished.mp4` | 42f2ffe38681265b | 166 = 166 | none | yes |
| `.../diagram-clips-fix1/shot-60-finished.mp4` | 72356bda8ae1185e | 332 = 332 | none | yes |
| `.../diagram-clips-rollout2/shot-17-finished.mp4` | 7a7674add596c489 | 278 = 278 | tv, bt709 x3 | not needed (tagged) |
| `.../diagram-clips-rollout2/shot-35-finished.mp4` | 2ee21bd56454f0fb | 208 = 208 | tv, bt709 x3 | not needed (tagged) |

All seven fix-pass-1 hashes match the README "Fix pass 1" table and each has a colour row in `source-rulings.json`; the
missing tags are therefore not a defect. The roll-out-2 hashes of 17 and 35 differ from the README "Fix pass 4" values
(`1a8af909...`, `c63313d0...`), consistent with the stated BT.709 re-encode; I checked the re-encode against the fix-3 clip of 35
(each decoded with its own matrix, same frame): amber text median RGB 230,161,46 against 231,162,46, tag-box ground 19,26,37
against 19,26,36. No colour shift. Note: a folder `diagram-clips-rollout2-rev2` exists (shot 65 only); not in scope.

## Method
- Each clip decoded once (niced, one process) for every-frame metrics: max luma at y >= 929 (caption zone), max luma outside x 96-1824,
  mean absolute frame step and largest 8 x 8 block step at 640 x 360, dark share of title-safe.
- Extracted at 1920: every 12th frame, every cue frame from the spec and frames around each finding; contact sheets with the
  title-safe box drawn; full-size views of end frames and finding frames; a 390 px wide sheet of one late frame per clip.
- Timing checked against `timing/timing-v5.json` word times (shot-relative) and the spec cues; shot 60 also against timing-v4.
- 17 and 35 compared with `diagram-clips-fix3` on frames 0, 48, 96, 144, 180, 225, 277 (17) and 0, 48, 96, 128, 160, 207 (35).

Whole-clip results (all nine): caption zone max luma 49-106 (all under 120); outside x 96-1824 nothing at 120 or more except
shot 06 (63 frames, max 239: the block and the bus entering at the left edge, objects not text, carried V86). Mean frame step
medians 1.35-1.75, max 1.6-3.2; large block steps occur only in sustained runs where a bar grows or an object moves (25: 45-66
and 84-97; 32: 2-33; 30: 138-234; 06: 15-57), never as a single-frame spike. No still stretch near 5.6 s (longest seen: 60,
frames 111-197, 3.6 s). No banding or blocking seen on the sky and ground gradients of 06 and 09 or on the dark fields.

## 1. Fix-pass-1 findings (shots 06, 09, 20, 25, 30, 32, 60)
| Finding | Shot | Status | My measurement |
|---|---|---|---|
| V51 (High) | 30 | CLOSED | Dot centroid: (196,564) at 139, (208,640) at 150; sheet track left limb 144, bottom 168, lower right 180, upper right 192, top 204, left 228. Down from the lit limb then round: counter-clockwise on screen, one turn ending at 228-234, as the day bar completes. |
| V61 | 30 | CLOSED | Amber dot pixels 0 (136-138), 338 (139), 402 (140), 685 (142): a 3-4 frame ramp, not the 0.3 s the README states, but no single-frame pop. |
| V62 | 30 | CLOSED | Leader runs from the limb (about y 780) down to just above `almost no air` (frame 380): attached at both ends. |
| V63 | 30 | CLOSED | `−178 C` set with a true minus, no wide gap (frame 380, and readable at 390 px). |
| V69 (Low) | 30 | NOT CLOSED (carried, not attempted) | Lit half still flat, no limb darkening. |
| V52 (High) | 32 | CLOSED | Earth crops at 0, 40, 90, 165 show the same surface features in the same place; only the slow camera drift moves it. No spin under `Case 3: no spin left`. |
| V59 | 32 | CLOSED | Nothing dims at `take the Moon only`; Earth row, bracket and amber `about 12 x` full to frame 165. See VC3 for the qualifier. |
| V53 (High) | 60 | CLOSED | Timeline row at y about 820, from x about 885 to 1710; the bar's ink ends at x about 795 and its base at y 718: about 90 px right and 100 px below, own end ticks. It no longer reads as the chart's x axis. |
| V55 | 60 | CLOSED | Bar is a shaded block (x about 740-795) with soft glow; on row 600 the axis is at x 698-700 and the bar's glow starts at 735 (35 px clear). Feed line ends on the axis at 0. |
| V54 | 60 | CLOSED | Frame 331 medians: bar 238,166,47; `about 2 ms` 229,164,52; `86,400 s` 229,164,54; timeline 237,167,53. One amber hue, no lemon core. |
| V66 (Low) | 60 | PARTLY | Note still breaks `zoomed: only / the excess is plotted,`; a paragraph gap now follows `plotted,`. |
| Timing v4 against v5 | 60 | Not visibly off | Every word of the shot is 0.01 s later in v5 than in v4 (0.24 frame), shot length unchanged (332). Cue frames seen: bar grows from 37, `about 2 ms` full by 72 (`two` 66-70), `86,400 s` amber at 111 (word 111-122), `2015` with timeline at 197 (`estimate` 197), `not exactly 86,400 s` 240 (word 240), `since around 1820` from 279 (word `since` 291; moved earlier by the 1.5 s rule). |
| V80 (High) | 06 | CLOSED | Block fading at 132, gone by 137; ground bar first seen 142-144; air from 151, sea from 164. Nothing of the block when air and sea draw. |
| V83 | 06 | CLOSED | Force arrow (white, pointing west) on at 96-110, block at rest and arrow gone by 120. |
| V85 | 06 | CLOSED | Force arrow white; amber not used for it. |
| V82 | 06 | CLOSED | Horizon section: sky gradient darkening upward, sea band with lit surface line, brown ground to the frame foot; no stars under the floor. |
| V84 (Medium) | 06 | NOT CLOSED | Bus at rest from about 245; passenger offset from the bus's left edge +85 px (half-size crop) at 205-232, +90 at 237, +115 at 245, +140 at 250, +144 at 257: forward drift from about 237 to 257, under 1 s on screen. The maker records it as bounded by the plan (brake on the word `bus`); that is a root ruling, not a fix. |
| V86 (Low) | 06 | PARTLY | Block opaque on entry; the bus still enters across x < 96 at 204-215. |
| V81 (High) | 09 | CLOSED | Ground bar headless and dim on every sampled frame; `east` is its own small arrow and word at the top right, about 630 px above the ground. |
| V88 | 09 | CLOSED | Car left edge every 12 frames from 132 to 180 advances by near-equal steps (about 30 px each at full size) to the last frame; no ease to a stop. |
| V82 | 09 | CLOSED as seen | The base in this clip is a sky gradient over a ground band, no dark star field under a slab. The README records 09 as "not attempted": the record and the clip disagree; the clip is what I judged. |
| V89 (Medium) | 20 | NOT CLOSED | Frame 160 (and 24-175 on the sheet): the `t` of `left` ends at about x 885, inside the atmosphere glow and within roughly 10 px of the disc (by eye, full size). The card still sits on the planet for about 7 s. |
| V90 | 20 | CLOSED | `schematic, not to scale` on every frame from about 5 (fading in) to 203. |
| V93 (Low) | 20 | NOT CLOSED (not attempted) | Card dissolves in place 180-197 while the corner tag fades in. |
| V94 | 20 | CLOSED | Core arrow is a faint cyan stroke inside the core, no blob. |
| V56 (Medium) | 25 | CLOSED | Drift drawn as a white piece of about 75 px (x 630-705) at the left of both rows, `not to scale` under it in both rows, readable at 1920 and just at 390 px. |
| V57 (Medium) | 25 | CLOSED to the minimum the earlier review offered | Dashed leads from the limb to the start of both rows (frame 151). Residual, low: title-safe still 83 % dark on the last frame, the lower third empty. |
| V68 (Low) | 25 | CLOSED | Spec and README now say 3.1 px true, 72 px drawn. |

## 2. Roll-out-2 shots 17 and 35
| Finding | Shot | Status | My measurement |
|---|---|---|---|
| V121 | 17 | CLOSED | Frame 277: the flat spin arrow sits at y about 230-245, the top limb at about 277: about 30-40 px clear, glow does not touch. |
| V118 | 35 | CLOSED | Takeaway moved into the right column on two lines; its lowest ink is about y 835, roughly 95 px above the caption zone. |
| V99 (Medium, earlier) | 17 | Met | Frame 277: limb at x about 222 (left) and about 862 (faint night side), top about 277, bottom about 905: R about 315-320. At the low edge of the asked 320-340. |
| V99 | 35 | Met | Frame 207: limb about x 148 to 800 on row 610 and top about 290 to bottom about 932: R about 322-326. The lowest few rows of the planet picture reach y 932 (a picture element; caption-zone max luma 99). |
| V120 | 62 | Not in scope | Note only (README corrected). |

Compared with the accepted fix-3 clips (frames listed in Method): the globe is larger in both, the turn arrow, leaders and cue
order are unchanged in kind, and every cue still lands where it did (17: `600 million years ago` full by 137, `one estimate`
173, `about 22-hour day` 225; 35: heading 5-12, `schematic` 36, `the planet's turning` 94, takeaway 155-160, all on or before
their words in timing-v5). Colour is unchanged (see Encoding). What changed for the worse is the placement of the scale notes
(VC4, VC5) and, in 35, the arrow on the limb (VC6); all low.

## 3. New defects (ids VC1-VC7, to avoid clashing with other reviews)
| Id | Grade | Shot | Frames | What | Smallest fix |
|---|---|---|---|---|---|
| VC1 | Low | 06 | 164-206 | The sea surface line (y about 540) runs through the top of the `sea` label (ink about y 535-580). | Set `sea` 20-30 px lower inside the band, or above the band clear of the line. |
| VC2 | Low | 25 | 83-151 | `24-hour day` set as `24` / gap / `-` / gap / `hour day` (`24` ends about x 1415, hyphen 1435-1455, `hour` from 1475); reads "24 - hour". Same cause as V103. | Kern the hyphen to the figure (shared text setter). |
| VC3 | Low | 32 | 113-165 | `a sense of scale only` is credit size in the lower right, about 1100 px from `take the Moon only`; at 390 px about 5 px high. The spoken qualifier is nearly invisible on a phone and does not read as one sentence with `take the Moon only`. | Set it directly under `take the Moon only` at label size, or accept as a credit-style note by ruling. |
| VC4 | Low | 17 | 12-277 | `schematic, not to scale` moved from under the globe (as accepted in fix 3) into the text column, stacked under `one estimate` in the same grey: it now reads as a caveat on the timeline or estimate, not on the globe (amendment 1 rule 2: next to its element). Appears alone at about 12, floating about 170 px right of the limb. | Put it back under the globe, or under the globe's right-hand arrow. |
| VC5 | Low | 35 | 36-207 | Same for `schematic`: about 150 px right of the limb under `the planet's turning`, reading as that label's qualifier. Reopens V101 in a new form. | Under the disc, as in fix 3, if the vertical room allows. |
| VC6 | Low | 35 | 94-207 | Spin arrow core at y about 279-282 at x 430, the polar ice of the limb from about y 288-291: 6-9 px apart, glows merged. The V121 pattern, now on 35. | Raise the arrow 15-20 px (heading clears by about 35 px) or flatten it as in 17. |
| VC7 | Low | 17 | 225-277 | Right edge of `about 22-hour day` at x 1823, 1 px inside title-safe (fix 3: 1816). Inside the rule, no margin. | Set the column 10-20 px left or the takeaway at 0.97 scale. |

## 4. Per clip
| Clip | Verdict | High | Medium | Low (open) | First-time viewer, one sentence |
|---|---|---|---|---|---|
| 06 | FIX NEEDED (unless root records V84 as a plan-timing limit; then only lows remain) | 0 | V84 | V86, VC1 | A moving block keeps going until a force stops it; air and sea keep moving east over stopped ground, like a passenger when a bus brakes. |
| 09 | ACCEPT AS A CLIP | 0 | 0 | V87 (carried) | When the ground stops, a car, a boulder and a person all keep moving east at the same starting speed. |
| 20 | FIX NEEDED | 0 | V89 | V93, V92, V95 (carried) | In Case 3 the whole planet, core, sea and air, has no spin. |
| 25 | ACCEPT AS A CLIP | 0 | 0 | VC2, residual V57 | Today's spin plus the Sun's small drift makes the 24-hour day. |
| 30 | ACCEPT AS A CLIP | 0 | 0 | V69 | The Moon, with almost no air, has a day of about 29.5 Earth days and its equator swings from −178 C to +117 C. |
| 32 | ACCEPT AS A CLIP | 0 | 0 | VC3 | A spinless Earth's day would be a year, about 12 times the Moon's 29.5 days, as a sense of scale. |
| 60 | ACCEPT AS A CLIP | 0 | 0 | V66 | Today's day is about 2 ms longer than 86,400 s and has not been exactly 86,400 s since around 1820. |
| 17 | ACCEPT AS A CLIP | 0 | 0 (V99 met) | VC4, VC7, V102, V103 (carried) | Spin bulges the Earth; about 600 million years ago a day lasted about 22 hours, by one estimate. |
| 35 | ACCEPT AS A CLIP | 0 | 0 (V99 met) | VC5, VC6 | Today's wind belts depend partly on the planet's turning; change the rotation and the pattern changes. |

Phone (390 px wide sheet of one late frame each): every label and hero reads; the credit-size notes (`schematic, not to scale`
in 20, `not to scale` in 25, `a sense of scale only` in 32, `east` in 09) are at about 5-6 px cap height, readable only just.
The nine band edges of 35 are faint at 390 px; I did not re-measure their contrast.

## 5. What I could not judge
- Sound and narration sync by ear (word times only); cuts to neighbouring shots; grading against the plates.
- A real phone or television, a calibrated display, or a platform re-encode.
- Every frame by eye: I measured every frame by script and looked at every 12th frame, the cue frames and the finding frames.
- Precise text-to-limb distances in 20 (V89) were read by eye at full size, not by a fitted limb.
- Facts, sources, rights or clearance beyond checking the on-screen strings against the spec and timing-v5 words.
