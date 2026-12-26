# Independent review, package C group A: shots 15, 16 and 19 (finished composite clips) and their cuts

Reviewer A, 18 December 2026. A clip verdict is not a shot acceptance, a film acceptance or a rights clearance. The maker's numbers were treated as claims to test.

## Inputs verified

| shot | folder | sha256 (verified) | frames (timing v5) | format |
|---|---|---|---|---|
| 15 | composite-packageC-r2 | d803b2aa...a2105 | 169 (169) | ProRes 422 HQ, 1920x1080, 24 fps, yuv422p10le, tv, bt709 |
| 16 | composite-packageC-group1 | c5d9ce93...5ff7c (= `.media.json`) | 362 (362) | same |
| 19 | composite-packageC-group1 | 92737443...24cd (= `.media.json`) | 279 (279) | same |

Plates: PL-4 5228644c...c11ca and PL-5 18b36044...4ac9, hashes verified. Neighbours (accepted clips, hashes verified against `review-state.json`): 14 diagram-clips-fix2 4957711...; 17 diagram-clips-rollout2 7a7674a...; 18 composite-proofs-fix4 a20e87c...; 20 diagram-clips-fix5 7b4b474....

Integrity spot check: the plate window rebuilt from the manifest boxes with Lanczos (plate padded with black past its edge) against the decoded clip, away from overlays: shot 15 frame 168 mean 0.54, p99.9 10, max 22 code values; shot 16 frame 0 mean 0.54, p99.9 10, max 31; shot 19 frame 0 mean 0.47, p99.9 9, max 16; mean level within 0.4 of the rebuild. No level or colour shift; the sky beyond the plate edge is the plate's own level 0 with no seam. The maker's integrity claim holds on the frames tested.

## Verdicts

- **Shot 15: ACCEPT AS A CLIP**, with R15-01 (Medium, plate limit; principal's ruling) and the Lows below; R16-02 (the cut 15 to 16) is fixed in 15 or 16.
- **Shot 16: FIX NEEDED** (R16-01 Medium, R16-02 Medium).
- **Shot 19: FIX NEEDED** (R19-01 High, R19-02 Medium, R19-03 Medium, R19-04 Medium).

## Findings

### Shot 15

- **R15-01 Medium (plate limit, principal's ruling).** The independent 4K review admits PL-4 only with "dither before use" (P4K-03, 1-level contour bands in the Gulf of Guinea). The build applies no dither (its docstring says so). At 8x gain the open Atlantic south of West Africa (output x 560 to 1040, y 480 to 780, frame 80) shows concentric 1-level contours; at 1x on the ProRes they are not seen, and the push makes them slide. The risk is the platform 8-bit encode, which was not tested. Smallest fix: the lane's own plus-or-minus one level seeded dither on the plate layer (this ends the "0 differing pixels" identity, so the integrity test needs a tolerance), or a recorded ruling that the limit is waived on the evidence of a platform-encode test. Applies equally to shot 16 (same plate).
- **R15-02 Low.** The credit is broken 'rendered from satellite / data, not a live view / or a photograph', not after 'satellite data,' as amendment 6 reading 1 and the lane's disclosure rule require ("the break is the same on every plate shot"). Shots 18 and 19 break it after the comma, so the same credit is drawn two ways inside the scene. Fix: the 18/19 break.
- **R15-03 Low.** The dial (56 px radius) is about 22 px across at 390 px wide; it reads as a gauge, the fall from 1.0 to about 0.55 is a small needle move at that size. Acceptable; noted for the person's viewing.
- **R15-04 Low.** Frames 0 to about 31: the tile's left border runs about 15 px inside the limb's bright glow ring at the left, a near-tangent of two light lines that looks unplanned at 1920 (not visible at 390 px). Smallest fix: move the tile's start centre about 60 px right (c0 x 790 to about 850) so its edge sits clearly inside the disc, or clearly over the sky.
- Q1 (the opening after the cut from 14): it reads cleanly. Shot 14 ends on the cut-away with 'Case 1: the ground stops' at top left; 15 opens on the full PL-4 globe with the large tile 'Case 2: a slow fade' over the ocean, the tile's left border (x 360 to 363 at row 540, frame 0) about 15 px inside the limb's glow ring (x 345 to 352) (R15-04). The voice says "Case" at 0.21 s, so the tile leads its word by 5 frames, which suits a section card. The shrink (frames 31 to 44) is smooth, ends exactly on the corner tag's size and place (x 110 to 702, y 68 to 148, the same box as in 16 to 19), with no pop; the dial arrives on the same cue in the opposite corner, so for 0.55 s the eye has two things moving, acceptable for one cue. The sky steps from the vector lane's navy with stars (mean RGB about 4, 9, 19) to the plate's black (0, 0, 0) at the cut: see X-01.

### Shot 16

- **R16-01 Medium.** 'about 21 km' (inset label, ink y 550 to 591) and 'schematic, not to scale' (caption, ink y 617 to 657) are 26 px apart, both right-hand, both near-white; at 1920 and at 390 px they read as one block "about 21 km / schematic, not to scale". Amendment 6 reading 10 asks for at least 40 px and a difference of role "so that they cannot read as one phrase". Frames 320 to 361. Smallest fix: put 'about 21 km' at the right of the inset beside the bulge (with the leader shortened), or move the caption down 20 px or more and keep it in the caption's grey.
- **R16-02 Medium (cut 15 to 16).** Same plate, same view: at the cut the globe shrinks by about 3.6 per cent (vertical extent at x 800: 8 to 1071 in 15 frame 168, 27 to 1052 in 16 frame 0) while its left limb stays (313 to 310 at row 540): a visible pop of the planet on an otherwise continuous picture, under continuous narration. Cause: 15 pushes to zoom 1.04, 16 starts at zoom 1.0. Smallest fix: start 16 on 15's last window and drift from there (checking the inset's clearance), or drop 15's push.
- **R16-03 Low.** The leader of 'about 21 km' starts on a dot 6 px below the equatorial radius line, inside the bulge band; a small bracket from the dashed circle to the outline would say "the difference" more exactly. Optional.
- R15-01 and R15-02 apply (PL-4, credit break).
- Checked and acceptable: cues on their words ('perfect' 1.25 s, 'equatorial' 2.69, '6,378' 4.13, 'polar' 7.57, '6,357' 8.61, 'bulges' 12.13, 'twenty-one' moved 0.07 s earlier by the reading tail to 13.33, then 1.75 s on screen); 5 items at the densest frame (tag not counted); numbers equal the plan's and are registered (R-A2 row F-08.3, A2.3; 6,378 minus 6,357 is 21); digit height 34 px (6.9 px at 390 px); the inset's exaggerated flattening (0.14) only inside the captioned inset, the plate untouched.

### Shot 19

- **R19-01 High (science).** From the cue 'heaped' (3.62 s, frame 87) the inset's sea is redistributed over 1.5 s from uniform depth to deeper at the equator and thinner at the poles (`sigma` 0 to +1: depth at the equator rises by 80 per cent), and only from 'then'/'tend' does it slide back toward the poles. A viewer sees the water flow toward the equator while the spin is falling, then reverse. A falling spin never drives the sea equatorward relative to the land; the narration says the spin-down "would leave the sea heaped at the equator", that is, it stays where it was (on the rock's bulge) with less to hold it. Frames about 87 to 176. Smallest fix: keep the sea's depth unchanged at 'heaped' (sigma 0) and mark the existing equatorial heap instead (a tint or pulse of the sea over the rock bulge, which 'less to hold it there' already points to), then the poleward slide from 'then' as built.
- **R19-02 Medium (cut 18 to 19, the inset drawn two ways).** The plan row says "same inset disc". Shot 18 ends on the vector kit's shaded cut-away ball (textured blue sea outside, brown rock cut faces, orange core, dashed circle) centred about (1560, 388); shot 19 opens on a flat tan disc in a dark-blue ring, no core, a different size, centred (1532, 428). The declared reason (the kit ball has one flattening for all shells) is real, and the caption change marks a new case, but at the cut the inset reads as a different object. Needs the principal's ruling; smallest fixes: draw 19's section in 18's language (same centre and size, the kit's shell colours and shading, its dashed circle), or a 0.3 to 0.5 s dissolve from 18's ball to the section at the head of 19.
- **R19-03 Medium (cut 18 to 19, position step and reversal).** The globe is the same PL-5 picture (1080 file in 18, its 4K source in 19; after registration they match to 0.2 levels mean) but jumps 32 px left at the cut (18 ends at plate centre 0.64, 19 starts at 0.65625), and then moves the other way: 18 drifts left, 19 drifts right and pushes in. A twitch on a still planet. Smallest fix: start 19's window at 18's last centre (0.64 of the plate width, zoom 1.0) and push from there.
- **R19-04 Medium (cut 18 to 19, dial and credit drawn two ways).** The dial changes drawing and place at the cut: 18 has an open arc with a glowing segment and a thin needle with a hub dot, above the inset; 19 (and 15) has a closed gauge with ticks, a filled arc and a thick needle, at bottom right (1766, 692). Its reading also resets from 18's low value to full, which the new caption explains but nothing else does. The credit grows about 24 per cent (line 'rendered from satellite data,' 467 px wide in 18, 580 px in 19) and moves from centred at x 1560 to right-aligned at x 1820. Smallest fix: one dial drawing across 15, 18 and 19 (whichever the principal keeps), placed where 18's is; the unit at 18's size and place.
- **R19-05 Low.** 'relative to the land' ends 36 px from the dial and the dial 26 px above the credit: a crowded lower-right cluster at 390 px. Moving the dial (R19-04) cures it.
- Checked and acceptable: caption string word for word, from frame 0 (fading in over the first frames, so no frame shows the section uncaptioned in a way a viewer can read); cues on their words ('faster' 0.98, 'rock' 1.62, 'heaped' 3.62, 'less' 5.14 retired at 'tend' 7.34 after 2.2 s, 'then' 6.66, 'poles' 8.50, 'land' 9.86 with 1.77 s to the end); 5 items at the densest frame; poleward arrows point from the equator toward both poles and stand outside the inset, 84 px or more from the planet, never on the plate; the plate does not change; 'night side lightened' carried; the final sea is thin at the equator and deep at the poles without exposing the rock, which is a fair schematic of "tend to move toward the poles".

### Continuity with the other accepted neighbours

- **X-01 Low (film-wide, principal).** Every cut between the vector lane and these plate shots (14 to 15, 16 to 17) steps the sky from navy with stars (mean RGB 4, 9, 19) to pure black and back. Not a fault of these clips.
- **X-02 Medium (cut 16 to 17; the fix is not in 16 alone).** 16 ends on the cloud-free PL-4 globe at 95 per cent of the frame height over Africa; the accepted 17 opens on the same Africa view drawn by the vector kit, with clouds, brighter and at about 57 per cent of the height, on the starry navy. The same Earth is drawn two ways in the same place: the planet shrinks and gains clouds at the cut. Smallest fix: a framing in 17 different enough to read as a new view, or the principal's ruling that the scene accepts it.
- 19 to 20 (card): not compared in detail; a section turn to a card, no shared element.

## Declared items of the maker (group A)

| item | judgment |
|---|---|
| Flat 2D sections for 16 and 19 instead of the kit's 3D ball | Acceptable for 16 (no neighbour inset to match). For 19 a defect at the cut (R19-02), principal's ruling. |
| Exaggerated outline (flattening 0.14) only in the captioned inset; plate at true flattening | Acceptable as built under contract v4 es04 must_show item 6 and amendment 6 reading 8; R-B1's "labelled with its factor" is the principal's reading for insets. |
| Shot 15 tile on its own card, full alpha from frame 0, shrinking to exactly the corner tag; tile excluded from the 24 px clearance | Acceptable as built (smooth, exact landing, case label on every frame). |
| Window reaching past the plate edge onto the plate's own black (15, 16, 19) | Acceptable: level 0 continued with no seam (measured 0,0,0 on both sides). |
| Sea model sigma +1 at 'heaped', -1 at 'poles' (19) | Defect, R19-01 High. |
| Kit dial in 15 and 19 | Acceptable alone; the clash with 18's dial is R19-04. |
| No dither on the plate layer | R15-01, Medium, principal's ruling. |
| Unit set in the 'credit' role, three lines | Size accepted as the lane's "one step above the floor"; the line break of 15/16 is R15-02. |

## Contract v4, scene es04 (shots 15 to 19), clauses carried by group A

| clause | carried by | verdict |
|---|---|---|
| must_show: tile shrinking to the corner tag, spin dial falling slowly, no numbers | 15 | PASS (the dial has ticks, no figures) |
| must_show: inset 'schematic, not to scale' with '6,378 km', '6,357 km', 'about 21 km' | 16 | PASS on content; layout defect R16-01 |
| must_show: fast case caption, sea heaping and sliding poleward inside the inset only, 'relative to the land' | 19 | NOT MET as drawn: the heap is shown as equatorward flow (R19-01) |
| must_show: no cloud layer; plate at true WGS 84 flattening; exaggeration only in the captioned inset | 15, 16, 19 | no cloud: PASS; exaggeration only in the inset: PASS; plate flattening: INSUFFICIENT EVIDENCE (about 3.6 px over the disc at this size, not measured; the plate review did not measure it either) |
| must_show: credit 'night side lightened' where it is | 19 (and 18) | PASS |
| must_show: corner tag 'Case 2: a slow fade' on every shot | 15 (tile then tag on every frame), 16, 19 | PASS |
| must_not_show: map after the water moves; sea moving on the plate; section without caption; mixing the cases; radius difference other than 21 km; generative shot; wrong or missing tag | 15, 16, 19 | none seen |
| R-A2 numbers registered | 16 | PASS (row F-08.3, A2.3) |

Items 'centrifugal arrow and 600 million years marker' (shot 17) and 'slow spin-down inset' (shot 18) are carried by accepted neighbours, not judged here.

## Not assessed

Sound, narration sync by ear, pacing and real-time viewing (a person's watch is still owed); the platform encode of PL-4's flat sea (R15-01); the plate's WGS 84 flattening; calibrated or HDR display; motion judged only from frame sequences and contact sheets, not played; shot 19 to 20 in detail; rights (not a clearance of anything).
