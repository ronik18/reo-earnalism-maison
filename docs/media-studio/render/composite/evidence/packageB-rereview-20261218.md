# Package B, rebuilt clips: independent re-review (shots 26, 27, 46, 57)

Date: 18 December 2026. Reviewer: independent visual reviewer (sub-agent). This is a clip verdict only. It accepts no shot, no film and no reference row. Sound, sync and pacing are NOT ASSESSED because the reviewer cannot hear.

Frame numbers count from 0 within each clip. Positions are in 1920x1080 pixels. RGB values come from decoding tv bt709 to full range.

## 1. Integrity

| Shot | sha256 (manifest) | Frames, timing v5 | Tags | Unique pre-encode frames | Frame-to-frame step (min) | Y10 range |
|---|---|---|---|---|---|---|
| 26 | 7c343d88…171d, matches | 91 / 91 | ProRes HQ 422 10-bit, tv, bt709 x3, 24 fps | 91 of 91 | 0.78 | 62–888 |
| 27 | b0120614…3bce, matches | 41 / 41 | same | 41 of 41 | 0.68 | 62–888 |
| 46 | 9053ade9…fac9, matches | 115 / 115 | same | 115 of 115 | 0.49 | 62–889 |
| 57 | 1b120d09…86d8, matches | 82 / 82 | same | 82 of 82 | 0.50 | 62–892 |

- **Inputs.** Every frame's plate window was rebuilt from the frame records. The method was the maker's: the plate padded with the declared black extension, then a Lanczos resample to 1080. The rebuild was compared with the decoded frame away from overlays. The mean difference is 0.28–0.37 code values. The worst single pixels (24, 27, 40, 40) all sit on overlay strokes that are fading in, which the automatic mask does not catch:
  - 26: the 'about half the year' label at frame 44.
  - 27: the night limb at the right frame edge at frame 3.
  - 46 and 57: the ring and bulge annulus at radius 549–570 px around the globe centre, at frames 0–3.
  - The plate was not re-isolated with a ring-shaped mask, so these figures are an upper bound. None is visible as a plate fault.
- **No repeated or dropped frames.** Every pre-encode hash is unique. The window x moves by a constant step each frame (26: −0.844, 27: +1.124, 46: +0.467, 57: −0.375 plate px/frame) with no stall or jump.
- **Luma.** Y never goes below 62. Codes 62–63 are encoder noise on true black, as in the first review. The highest code is 892.

## 2. First-review findings: status

| Id | First review | Now | Evidence |
|---|---|---|---|
| R26-01 | High (ruling): no labelled latitude inset on es06 | **CHANGED, partly closed** | The labelled inset is present on 26 and 27 from frame 0, and both strings match es06 word for word. New issues are in R26-r2-03. |
| R26-02 | Medium: observer marker fixed on screen, slid from sea to land | **CLOSED** | The marker is anchored to the plate. It stays on the same land point (eastern Iberia) through frames 0–90 and moves with the drift (1143→1163 px). |
| R26-03 | Low: tag panel over the limb | **CLOSED** | The tag now sits on the black extension, more than 100 px from the limb. |
| R26-04 | Low: night-light twinkle | **STILL OPEN (Low)** | Median peak range is 16.5% (p90 22%) over 40 tracked lights, unchanged. |
| R27-01 | Medium: clock pops at the 26→27 cut | **CLOSED** | Clock, inset, tag and credit unit are identical pixel for pixel between 26 frame 90 and 27 frame 0 (max difference 0). |
| R27-02 | Low: tag touches the faint limb | **CLOSED** | The tag is on black, far from the limb. |
| R27-03 | Low: twinkle | **STILL OPEN (Low)** | Median 11.5% (p90 26%). |
| R46-01 | Medium: bulges invisible | **CLOSED** | The bulge outlines stand up to about 50 px outside the limb and about 28 px outside the dashed ring. They turn with the Moon (frames 3–114). |
| R46-02 | Medium (ruling): PL-6 ice credit missing | **CLOSED as wording, see R46-r2-02** | The credit unit now begins 'sea ice from a 2002 / composite, on a 2004 map'. |
| R46-03 | Low: no pull, static window | **CLOSED** | Steady drift toward the Moon side (centre 0.500→0.514) at zoom 1.05, as the plan row says. |
| R46-04 | Low: bulge line over the Moon marker | **CLOSED** | The Moon sits on the ring inside the bulge arc, with a dark knock-out. No crossing at frames 3–114. |
| R57-01 | High: Moon moves clockwise (retrograde) | **CLOSED** | The Moon moves counter-clockwise, (1768,559) at frame 20 to (1775,459) at frame 81. That is prograde for the pole-on view, the same sense as 46 and 48. |
| R57-02 | High: trailing bulge invisible, 'exaggerated' unattached | **CLOSED as drawn, legibility INSUFFICIENT EVIDENCE** | The bulge peak measures at −25° (frame 20) to −15° (frame 81) while the Moon goes −2° to +8°. That is a lag of about 22°, trailing, the correct side for prograde motion. The spin arrow is counter-clockwise, which is correct. The 'exaggerated' leader ends on the far-side arc at 164°, beside its peak (165°). Whether a first viewer reads the lag is not shown by stills (see section 6). |
| R57-03 | Medium: ice credit missing | **CLOSED as wording, see R46-r2-02** | Same unit as 46. |
| R57-04 | Low: bulge drawn over the Moon | **CLOSED** | Constant 5 px gap between the Moon disc and the bulge arc at frames 20–81. No crossing. |
| Cut 25→26 and 27→28 | Low: navy-to-black step | **STILL OPEN (Low)** | This is lane-wide and unchanged. |
| Cut 56→57 | Low: credit unit jumps | **CHANGED (Low)** | Two lines are now added above the shared lines. The shared lines 'rendered from satellite data, / not a live view or a photograph' move down about 90 px at the cut. |

## 3a. Off-centre globe and black extension (46, 57, and also 26, 27)

- **Framing as a viewer.**
  - 46 and 57: the pole-on globe sits right of centre (centre x about 1190–1236). The empty left third holds the tag, the credit unit and, on 57, 'exaggerated'. It reads as a deliberate composition, not a mistake. The globe stays wholly in frame (top about 19 px, bottom about 1061 px, right edge at most 1757 px), and nothing important is cropped.
  - 26 and 27: the same off-centre layout, with the inset column on the left.
- **Extension edge.**
  - The plate edge lands on screen at x 184–228 (46, 57) and x 328–378 (26, 27).
  - In every overlay-free area checked (rows 0–60, 600–740 and 940–1080 left of the globe, and between the panels), decoded RGB is 0 on both sides of the edge. The single exception is a value of 1 at one place on 46 and 57.
  - A 10x lift of 57 frame 81 shows no edge, band or step.
  - The plate's own sky is exactly constant black, so no seam is possible, and none is seen at normal level or lifted.
- **R-D4 on the geometric disc** (centre from the window geometry; radius from the limb on the centre row):

| Shot | Disc radius | Disc in frame | Frame area filled | Lit fraction of disc (RGB max > 40) | Overlay cover of disc |
|---|---|---|---|---|---|
| 26 | about 526 px | whole | 0.42 | about 0.41 (day half) | tiny: clock edge frames 0–22, observer marker, Sun arrow tip |
| 27 | about 521 px | whole | 0.41 | lights only; night disc mostly dark | tiny |
| 46 | about 521 px | whole | 0.41 | 0.50–0.51 | under 0.05: lower third over the dark top edge, Sun marker off-disc |
| 57 | about 521 px | whole | 0.41 | about 0.5 | under 0.05: spin arrow and 'direction only' leader end |

All four meet 'at least a third of the frame' and 'overlays under half the planet' on the geometric disc. R-D4's master-level 35 per cent count is not judged here.

## 3b. Credit unit on 46 and 57

- **Text:** 'sea ice from a 2002 / composite, on a 2004 map / rendered from satellite data, / not a live view or a photograph'.
- **One unit:** yes. It has one block, one leading and one colour, with no gap between the ice lines and the rendering lines.
- **Truthful:** yes, as far as this reviewer can check. It matches the plate review's wording that the ice is a 2002 composite on a 2004 base. The line break after 'map' can also be read as 'a 2004 map rendered from satellite data', which is still true.
- **Agency names:** none. Nothing names NASA or any other agency in this unit.
- **Readable in the shot's time:** 19 words are on screen for 4.8 s (46) and again for 3.4 s (57). On 46 they compete with the 11-word lower third. At 390 px wide the cap height is at the 6 px floor and still legible.
- **R46-r2-02:** see the findings below. The years are on-screen numbers.

## 3c. es06 items on 26 and 27

| es06 item | On screen | Word for word | Meaning |
|---|---|---|---|
| Inset band 'western half of the horizon' | 'rises in the western / half of the horizon', leader ending inside the shaded band (northern mid-latitude) | contains the contract string, with 'rises in the' added | true; the leader ends on the band it names |
| Polar caps 'at some longitudes, depends on how Earth stopped' | same string, leader to the **south** cap only; the north cap is hatched but has no leader | yes | see R26-r2-03 |
| 'schematic' heading, hatched caps, dashed equator | present; caps are strips about 7–8 px tall (the sine-of-latitude scale, by design under N-4) | — | see R26-r2-03 for size and consistency with shot 56 |
| Year clock 'lit for about half the year and then the other half' | 26: upper half fills yellow (from about frame 52 to frame 85) with 'about half / the year'; 27: lower half fills grey-blue at 'down'…'half.' | 'about half the year' matches the register (A2.12) | true |
| 'composite built from satellite data, not a live view' | present on 26 and 27 (two lines) | yes | true |
| 'today's lights, for place only' | present on 26 and 27 | yes | true |
| 'night side lightened' (27) | present on 27, and also on 26 | yes | true for both, since PL-9 is also recorded as night-lightened |
| Corner tag 'Case 3: no spin left' | 26 and 27 | yes | correct case |
| Must not show: a polar cap presented as certainly rising west or east | the north cap carries no west label; the west leader ends in the band | — | no breach |

**Reading load.** Everything in the inset column and the credit unit is on screen from 26 frame 0: about 47 words at the densest frame (44), with the tag. 26 runs 3.8 s and 27 runs 1.7 s. 27 adds no new words, so its 41 frames carry no new reading. On 26 a first viewer meets the inset's two statements, the clock label and a five-line credit while the narration runs. The manifest uses exception (b), which needs a reading at 1920, 480 and 390 px (done here: all strings are legible at 480 and at 390) **and a person's real-time viewing (not done; INSUFFICIENT EVIDENCE)**.

## 4. Cuts

- **26→27:** a hard cut from the day-and-night plate (PL-9) to the night plate (PL-10).
  - Disc position is matched (centre 1386 px on both sides of the cut). Size changes by 1 per cent (radius 526→521 px), which is not noticeable.
  - All overlays are identical across the cut, except that the 'about half the year' label, the Sun arrow and the observer marker end at the cut.
  - The drift reverses at the cut: 26 drifts right at about 0.45 px/frame, 27 drifts left at about 0.59 px/frame. The direction manifest asks for this. At a plate change it reads as a new shot. Low observation only; judging it in real time is NOT ASSESSED.
- **25→26 and 27→28:** different diagram scenes on navy against black. The tag position is matched. The navy-to-black step is still open (Low, lane-wide).
- **46→47:** a cut from the large off-centre pole-on globe to a small diagram Earth at the left on navy. There is no matched framing, nor any need for one. Navy-to-black step as above.
- **56→57:** the credit jump (Low), as in section 2.
- **57→58:** a cut to a navy 'Today' opening. No issue beyond the navy step.
- **45→46: NOT ASSESSED.** The shot 45 clip is not on disk.

## 5. Verdicts

### Shot 26: FIX NEEDED

| Id | Severity | Frames | What a viewer sees | Smallest fix |
|---|---|---|---|---|
| R26-r2-01 | Medium | 0–22 (overlap), 23–about 85 (under 24 px) | The year clock's dark disc and ring sit on top of the lit limb and its blue atmosphere. The overlap is about 10 px at frame 0, visible at normal level while the clock fades in. After that the clock hugs the limb, under the 24 px clearance, until near the end of the drift. | Move the clock about 35–40 px left (or up-left), or shrink its radius, so that it clears the limb by 24 px or more at frame 0. Keep the same place on 27 so that 26→27 stays identical. |
| R26-r2-02 | Medium | 46–90 | The yellow Sun arrow (y 585, x 480→770) runs directly under 'on how Earth stopped'. At 1920 and at phone size it reads as a pointer from the cap statement to the globe, and so as part of statement A. | Lower the arrow (for example to y ≥ 610, between the statement and the credit, with clear space on both sides), or shorten it to start right of the statement's last word. Or attach a small sun glyph at its tail so that it reads as sunlight, not a leader. |
| R26-r2-03 | Low | 0–90 (and 27) | The polar caps are slivers about 7 px tall. Only the south cap has the statement A leader, while es06 labels the polar caps (plural). At 390 px wide the hatching is invisible and the caps read as thin white rims. Shot 56, which gives the same answer later, draws the inset as a tilted globe with a large, visible hatched north cap, so the two insets do not look like the same diagram. | Give statement A a second short leader to the north cap, or a bracket spanning both. Consider the shot 56 drawing for continuity. The cap size itself follows N-4 and is not a defect. |
| R26-04 | Low | throughout | Night lights twinkle (median 16.5%). | As in the first review. |
| R26-r2-04 | Low (records) | — | The spec's plan_row still says 'the labelled latitude inset is not on this clip', which contradicts the build. | Update the text. No re-render. |

- **Not judged here:** exception (b) real-time viewing by a person, which is INSUFFICIENT EVIDENCE.
- **Passes on what was checked:** integrity, the extension, R-D4 fill, the es06 strings and the tag.

### Shot 27: ACCEPT AS A CLIP

- **Open Lows:** R27-03 twinkle, and the drift reversal at the cut (observation).
- **Clock clearance:** 34→11 px over the night limb, which is not visible at normal level because that side is dark. No finding.
- **Shared items:** 27 carries the same inset and Sun-free layout as 26. If R26-r2-01 or R26-r2-03 move the clock or add a leader, 27 must be rebuilt to match, or the cut will pop.
- **INSUFFICIENT EVIDENCE:** the person's real-time viewing that exception (b) requires.

### Shot 46: FIX NEEDED

| Id | Severity | Frames | What a viewer sees | Smallest fix |
|---|---|---|---|---|
| R46-r2-01 | High | 96–114 (last 0.8 s, from 'tides.') | As the Moon reaches +25°, the far-side bulge outline (blue, solid) swings into the credit block. It runs through the 'h' of 'photograph' and touches the line above. The dashed ring passes about 10 px from the same word. The maker's declared clearance (39.8 px at frame 114) measures the limb, not these strokes. | Clip the bulge and ring strokes at a keep-out box around the credit unit (24 px margin), as is already done at the top and bottom bands. Or move the credit unit up or left by about 40 px, or end the Moon's sweep a few degrees earlier. |
| R46-r2-02 | Medium (ruling) | 0–114 (and 57) | The years '2002' and '2004' are on screen. R-A2 requires every on-screen number to have a register row. The section 'On-screen numbers and their rows (R-A2)' of direction-manifest-v4.md lists neither, and neither does sources.md. | Records only: the principal adds a row (as was done for '400 km, 5 N', a film property), or rules that dates inside an imagery credit are outside R-A2. No re-render. |
| R46-r2-03 | Low | 3–114 | The bulge outline and the dashed orbit ring run about 27 px apart. Both are clipped at the same top and bottom bands, so they read as two brackets more than as a lobe, and the lobe shape is subtle. | Optional: lower the ring's opacity, or widen the bulge contrast. |

- **Passes on what was checked:** integrity, the extension, R-D4 fill, Moon direction, bulges visible and turning with the Moon, the struck-through dashed Sun, the lower-third wording, the tag, and no agency named.

### Shot 57: FIX NEEDED (records-only)

| Id | Severity | Frames | What a viewer sees | Smallest fix |
|---|---|---|---|---|
| R46-r2-02 (same) | Medium (ruling) | 0–81 | The credit years are not in the R-A2 register. | The same records fix. No re-render. |
| R57-r2-01 | Low | cut 56→57 | The credit lines jump down about 90 px and two lines appear above them. | Optional. |

- **No visual defect found:**
  - The Moon moves prograde.
  - The trailing bulge lags about 22° on the correct side.
  - 'exaggerated' is attached to the bulge outline.
  - 'direction only' is attached to the tail of the spin arrow.
  - The spin arrow turns counter-clockwise (prograde) and grows from 'spin'.
  - The credit block is clear of every stroke at all frames (0 blue pixels within 6 px of the text).
  - The extension is invisible.
  - R-D4 fill is met.
- If the principal rules that R46-r2-02 is not a defect, this clip is ACCEPT AS A CLIP.

## 6. Not assessed, insufficient evidence, doubts

- **NOT ASSESSED:**
  - Sound, sync and pacing.
  - Real-time playback impressions (the drift reversal at 26→27, the clock fill speed).
  - The cut 45→46 (no clip).
  - The master-level R-D4 percentage.
- **INSUFFICIENT EVIDENCE:**
  - Exception (b) needs a person's real-time viewing on 26 and 27.
  - Whether a first viewer actually reads the lag as 'trailing' on 57. The bulge exceeds the ring by at most about 29 px, about 6 px at 390 wide.
  - R05 and R06 keep their frozen side-by-side matched-view procedure, which these finished full-disc shots cannot satisfy.
- **Doubts:**
  - es06 calls the inset 'equal-area (sine of latitude)'. Both drawings use the sine scale vertically, but a disc is not area-true horizontally. N-4 accepts the thin caps, so this is not raised as a finding.
  - es10 asks for 'a trailing bulge with the lag labelled exaggerated'. The label points at the far-side outline rather than at the lag angle. The reading is reasonable, but the principal may want the leader nearer the lag.
  - The integrity maxima are an upper bound, as in section 1.
