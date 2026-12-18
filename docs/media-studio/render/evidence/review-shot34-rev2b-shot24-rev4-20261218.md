Independent finished-shot review by a model reviewer (not the owner, not an audience, not a person watching in real time). It judges two clips on the picture only. It accepts no shot and no film, and it clears no rights.

# Shot 34 revision 2b (NASA's 2012 composite of satellite observations) and shot 24 revision 4 (NASA photograph ISS071-E-067117)

Written 18 December 2026, after 14:00 UTC. Nothing in the repository was edited; no network, no paid call. Decoding ran at low priority on one core; frame dumps were deleted afterwards.

## 0. What was checked, and hashes

| Item | sha256 | Result |
|---|---|---|
| shot-34.mov (rev 2b) | a689ea05...321579 | matches the brief; ProRes 422 HQ, yuv422p10le, 1920x1080, 24 fps, 156 frames, 6.5 s; tags bt709 / bt709 / bt709, range tv |
| shot-34.frames.sha256 | 9e3b36b6...40ecdd | equals the manifest's; all 156 unpacked lossless frames pass it; both tars (a0f2e6ee..., 6560ab71...) hold exactly those 156 files with the same hashes |
| source bluemarbleearth_npp_8000.jpg | a2d98cb0...1cdedd2 | equals contract row R-ref-R04 framing, R-E8 and rights row `nasa-bm2012-west-8000` |
| shot-34-390.mp4 | dcc3ef5b...dc84d6 | equals the manifest; 390x220 H.264, 156 frames |
| shot-24.mov (rev 4) | 6481dc10...91f32 | matches; ProRes 422 HQ, 88 frames, tags bt709, tv |
| shot-24.frames.sha256 / tar | 06165817... / 402bb52e... | all 88 lossless frames pass |
| ISS071-E-067117 source | cd0151a9...a9dd | equals R-E7 |
| shot 33 neighbour | diagram-clips-fix2/shot-33-finished.mp4, 6a971498...c35f | the only (so newest) folder holding shot 33; untagged, decoded as root's colour ruling says (BT.601, tv). No shot ruling for 33 exists in assembly/source-rulings.json, only the colour declaration. |
| shot 35 neighbour | diagram-clips-rollout2/shot-35-finished.mp4, 2ee21bd5...7544 | equals root's ruling (newest by time; fix2/3/4 copies differ and are older) |
| shot 23 / shot 25 neighbours | composite-rollout1-rev2b/shot-23.mov d2163e07...; diagram-clips-fix1/shot-25-finished.mp4 e3fb7689... (only folder holding 25; untagged, BT.601 by ruling) | used for the cuts |

## PART 1: shot 34 revision 2b

### 1. Photographic integrity

- Crop law in the frame records: window [x0, 840, x0+3328, 2712] in source pixels (3328 x 1872, 1.7333 source px per output px on every frame), x0 = 128 i/155, so x0 runs 0 to 128 at a constant 0.826 source px per frame (0.476 output px per frame: the planet slides left about 74 px). y and size fixed. Never enlarged.
- My rebuild: Pillow 13.0.0, `Image.resize((1920,1080), LANCZOS, box=record crop_box)` on the source, 16 frames (0, 1, 13, 26, 39, 52, 65, 77, 78, 91, 104, 117, 130, 143, 154, 155; the drift is constant, so these span it evenly). Every frame's PNG hash equals its record. **0 differing pixels** outside the overlay boxes grown by 4 px, on all 16 frames (largest difference 0). All differing pixels (189,455 per frame) lie inside x 96-825, y 52-544, i.e. inside the tag, caption and the opaque inset panel. The maker's 0 of 293,909,460 is consistent with this.
- Share of the picture: the frame is 54 % disc at frame 0 and 58 % at frame 155 (luminance at least 40/255; revision 1's window: 57 %). The window holds about 10 % of the disc area of the 8000 px source.
- Defects D1 to D5 of the stills review, carried by the recorded transform (frame y = crop-E y + 55.4; frame x = crop-E x - x0/1.733): D1 (limb streaks) and D2 (wide glow) wholly in frame on every frame and uncovered; D3 (fleck field, source y from about 2,794) now **outside** the window (window bottom 2,712); the maker's D3 box share of 0.31 is box geometry, the flecks themselves are out. D4 (brushed thin cloud) about 72 % in frame, at frame y 935-1080, x about 636-1160, and **no longer covered** (revision 1 hid most of it under the lower-third panel; revision 2 removed that panel). D5 (JPEG blocking in smooth ocean) in frame at about (1006-1200, 775-855).
- Does the 96 px move mislead? No. It adds a strip of black space and upper limb at the top and removes a strip of southern Baja, the lowest limb band and the fleck field at the bottom. It is a crop of the same picture, same region, same scale; no content is altered or composed. What it changes for the viewer: D4 is now visible (finding S34-05) and D3 is gone.

### 2. Encode (rev 2b against the lossless frames)

Measured in the codec's own domain: decoded Y'CbCr 10-bit against Y'CbCr computed from the lossless RGB with BT.709 limited-range coefficients, all 156 frames, regions in frame pixels.

| Region (frame px) | max abs dY (10-bit) | mean abs dY | max abs dCb | frame-to-frame churn of the error (mean / max) | 8-px boundary ratio before / after (luma, frame-grid aligned, H) |
|---|---|---|---|---|---|
| black beside inset 100-500, 560-760 | 0.44 | 0.44 (rounding of code 1) | 1.0 | 0 / 0 | flat |
| caption zone 336-858, 24-258 | 3.7 | 0.47 | 3.5 | 0 / 0 | 1.12 / 1.12 |
| inset 96-613, 252-544 | 4.3 | 0.38 | 3.7 | 0.006 / 0.07 | 0.82 / 0.82 |
| ocean D5 1008-1200, 776-856 | 4.2 | 0.45 | 3.5 | 0.50 / 0.52 | 0.93 / 0.95 |
| ocean 1040-1160, 640-760 | 4.1 | 0.50 | 3.4 | 0.62 / 0.64 | 0.98 / 0.99 |
| cloud 860-1000, 560-920 | 3.5 | 0.50 | 4.1 | 0.63 / 0.64 | 1.00 / 1.00 |
| limb D1 600-800, 496-696 | 3.5 | 0.47 | 4.3 | 0.43 / 0.53 | 0.94 / 0.95 |
| D4 704-1152, 936-1080 | 4.2 | 0.50 | 4.4 | 0.64 / 0.65 | 0.98 / 1.00 |
| glow D2 976-1288, 88-248 | 3.5 | 0.46 | 4.1 | 0.35 / 0.43 | 0.99 / 1.00 |
| land 1400-1800, 304-600 | 3.5 | 0.51 | 3.9 | 0.66 / 0.66 | 1.00 / 1.01 |

- A luma error of 4 in 10-bit is about one 8-bit code. Per-frame mean error is flat across the shot (cloud 0.498-0.508), so no temporal flicker or breathing. There is no push in this shot (scale is 1.7333 on every frame); the motion is a lateral drift.
- Shimmer under the sub-pixel drift (the stills review asked for this at D1 and D5): frames 0-23 shifted back by the drift and stacked; residual frame-to-frame change after compensation 0.43-1.46 grey levels (8-bit), ratio to local gradient 0.12-0.23, highest at the limb streaks (0.77 levels). Not a visible shimmer by my reading.
- Levels: 10-bit luma 65 to 941 over the whole clip; 0 pixels below 64; 3 pixels at 941 (one code over 940). Tags bt709, tv. Black space is code 1 in the source and stays code 1 after decoding.
- Banding: the glow gradient at gain 5, lossless and decoded side by side, shows a smooth ramp in both; no contour steps. Black space has no gradient to band.
- By eye at native pixels (frame 100, lossless above decoded; cloud, D4, limb, ocean): indistinguishable.
- The inset's amber text ("about 1.33 after encode against 1.13 before"): **not reproduced**. On the frame grid the luma boundary ratio is 0.816 before and 0.818 after; on the maker's own RGB-grey measure, grid-aligned, frame 140, 0.92 / 0.93 (statements) and 1.04 / 1.04 (lower lines). The maker's function takes block columns relative to each crop's own origin, not the codec's grid, and averages over boxes that are flat panel on most frames (the 'day' statement before frame 115), where the ratio is unstable. The RGB difference beside the amber glyphs (up to 47 of 255 after an interpolating decode) sits on glyph edges, in R and B: it is 4:2:2 chroma at a saturated edge, not blocking; luma error there is at most 4 in 10-bit. Viewed at 1x and 3x, lossless above decoded: no blocks, no ringing, edges marginally softer in colour only. I could not play a real-time loop; I looked at single frames, a difference at gain 8, and the temporal churn (inset 0.006 mean, 0.07 max in 10-bit luma). **Rating: none visible.**

### 3. R-E8 clause by clause (picture)

| Clause | Finding | Verdict |
|---|---|---|
| Caption on every frame | 13,754 caption ink pixels on all 156 lossless frames (constant); in all decoded and 390 frames sampled | MET |
| Caption says composite of satellite observations, 4 January 2012, NASA, today's rotating Earth | "NASA composite of satellite observations, 4 January 2012 — today's rotating Earth." in four lines; equals the working string and the rights row's on-screen credit (string compare) | MET |
| Not a single photograph / not live / not the stopped Earth | caption says composite and dated 2012; tag 'Today'; 'rotating Earth'; nothing in the frame says photograph, live or stopped | MET |
| Size, 'Source and credit' role; cap height at 390 px >= 6 | measured on the frame: caption cap 32 px (6.5 at 390); inset 'd' ascender 32 (6.5); inset heading ascender 30 (6.1); tag cap 42 (8.5); at 480x270 caption cap 8 px | MET |
| Never covered | nothing overlaps the caption on any frame | MET |
| Corner tag 'Today' | on every frame at (110, 67)-(332, 149); same place and size as the neighbours' tags | MET |
| Struck-through textbook lower third in a marked inset in black space, clear of disc and glow on every frame | opaque panel, heading 'textbook picture' and the textbook-cell glyph; Euclidean distance from the inset box to the nearest picture pixel above code 2: 94 px at frame 0 falling to 38 px at frame 155 (to luminance 6: 108 to 49 px); caption unit 150 to 98 px; tag 562 to 505 px (my figures from the rebuilt picture under the boxes, 13 frames) | MET (rule 24 px) |
| Contrast | caption ink on black 18.2:1; inset ink on panel 14.6:1; amber on panel 8.3:1; tag 14.9:1 | MET |
| Cue timing against timing v5 | shot start 269.4167 s; 'planet' (word 709) 1.373 s, amber visible from frame 34-36; 'not' (715) 3.813 s, strike wipe begins at frame 90 (3.75 s) and completes about frame 100; 'day' (720) 4.933 s, statement appears at frame 115 (4.79 s), the recorded forced move to 4.75 s for the 1.5 s reading tail | MET (as recorded) |
| Crop and resampling only, pixel identity before encoding | 0 differing pixels on 16 frames; no grade, sharpening, glow or stars added (the soft glow is in NASA's file, per the rights row's notes) | MET |
| Encode defects (block churn, banding, ringing) | none visible; figures in section 2 | MET |
| D1, D2, D4, D5 recorded with prove-defect at severity, timestamp, 1920 and 390 | my severities below; recording with prove-defect is root's | for root to file |
| Cuts 33-34 and 34-35 judged | section 7 | judged, Low findings |
| Phone width 390 | section 8 | MET |
| First-time-viewer question | section 5 | 'no' on the picture; sound NOT ASSESSED |
| No insignia, no endorsement wording | none on screen; caption names NASA as source only | MET on screen; description and end card not seen |
| Plan credits 'rendered from satellite data, not a photograph' and 'stars invented' absent | absent from the frame (string compare on the caption; no other text) | MET |
| Rights row carries source URL, sha256, credit | present; the description credit equals the attribution's credit part and is found word for word in a stored page capture (compliance snapshot 4e53300a...), compared in code | present; the row is HOLD (commercial use unverified, regions empty) |
| Description and end card carry the credits; regions and platforms evidenced | not assessed (outside the picture); the decisions log says the end card does not yet carry the composite's credit | NOT ASSESSED; the release gate holds |

### 4. Crowding

Densest frames 115-155 (4.79-6.5 s). On screen: tag 'Today'; caption, 4 baselines (11 words); inset heading 'textbook picture' (2 words); statement 1, 2 baselines, struck, second line amber (10 words); statement 2, 2 baselines (9 words). 9 baselines without the tag, 32 words (33 with the tag; the maker's 33 agrees).

My count by the rule as root ruled it (decisions row 13:57:35Z, rules.py R7): the tag is a pill, not counted; each inset statement is one item under exception (b) (two baselines, tight leading, enclosed in one panel; two such statements); the heading is two words, so not exception (c), one item; the caption is four baselines and no exception covers it (exception (a) is the plate shots' disclosure unit, and photo.py says a photograph has none). **Items: 4 + 1 + 1 + 1 = 7, against 5. By the letter, the frame does not meet the rule.** If root extended exception (a) to this shot's standing credit-and-truth caption, the count would be 4 and the frame would meet it; that would be root's ruling to record, not mine.

My reading, cold: at 1920 every text reads at a glance; at 480x270 and at 390 every text is legible (caption and statements at 6.5 px cap at 390; struck amber is the hardest line, as intended). Separate statements read as separate: yes, but by the strike and the amber, not by spacing: the pitch between the two statements is 48 px against 44 px inside each, so before the second statement's colour and the strike differ there is almost no gap. The caption reads as one block, distinct from the panelled inset. Nothing can be dropped without losing a truth label or plan text: the 'Today' tag overlaps "today's" in the caption, but both are required by R-E8; the heading marks the inset as the textbook picture (it is what stops the struck words being read as about the satellite picture). The reading load is the issue more than the layout: the second statement has 1.5 s fully on screen before the cut (the lane's minimum), while the narration runs. **Crowding: Medium** (layout clean and legible; seven items and 32 words in the top-left quadrant; reading time at the minimum). Flag for the person's real-time viewing.

### 5. First-time viewer (picture only; sound NOT ASSESSED)

A viewer who has seen nothing else would take this for a real satellite view of the western United States and the eastern Pacific, made by NASA from satellite observations on 4 January 2012, shown as the present-day ('Today'), rotating Earth; the panel at upper left reads as a diagram card about a textbook picture that is crossed out for "a day that lasts a year". Single photograph: unlikely, the caption says composite (though the picture looks photographic, and a viewer who skips the caption would assume a photo). Live: no, it is dated 2012. Stopped Earth: no, 'Today' and 'rotating Earth'. One Low risk: from the strike (frame 90) to the second statement (frame 115), about one second, the struck words "a picture of a planet heated as ours is today" sit beside a picture tagged 'Today', and can be momentarily read as saying the picture is not of today's Earth; the heading and the second statement resolve it (S34-02). On the picture alone my answer to the R-E8 question is 'no' for all three; the row requires the answer with sound, which is not given here.

### 6. R-ref-R04 on the finished shot (still attributes)

Judged on the finished frames at 1920 (lossless and decoded, whole frame and 1:1 crops) and at 390 (the encoded 390 copy), against the reference at its own size, attribute by attribute. Only shot 34 was judged; the row takes the lowest verdict over every host shot (MV-3 shots 37, 59, 61, 64 and plate PL-1 shot 31), which I did not see.

| Attribute | Verdict on shot 34 | Evidence at 1920 | At 390 |
|---|---|---|---|
| Global cloud patterns | COMPARABLE | real one-day weather from data: frontal band along the limb, open cells, cumulus clusters off California with inner structure, cirrus fields, broken cloud and snow over the interior; structure at three scales; white cloud (saturation < 0.12, luminance > 0.55) 22.6 % of disc, a cloudier regime than the reference's, not a fault | frontal band, clusters and cloud fields read clearly |
| Planetary staging | COMPARABLE (narrowly) | the staging the row names holds (diagonal close-limb view, planet on the right, front-lit, no terminator); against: planet larger after the window move (disc 54-58 % of frame), rim is a broad soft glow (D2), no stars, and the tag, caption and inset now fill about a quarter of the black space (the comparison's detail is in the reviewer's private notes) | staging reads; glow reads as soft haze |
| Separate layers | COMPARABLE (narrowly) | cloud over surface without glint or land texture in it; thin cloud shows sea through it; cloud strands off California and the thin cloud line over the south-west carry faint offset shadows at 1:1 and 2x; against: at the limb, where the eye goes, no distinct atmosphere shell, cloud runs into the soft glow (D2) and the outer band is streaked (D1) | not judgeable (shadows sub-pixel) |
| Consistent cloud morphology | COMPARABLE (narrowly) | mid-disc real fine structure, no blobs, no combed deck; against: limb streaks (D1, Medium at 1920) visible along the whole limb on every frame, and the brushed patch (D4) now uncovered at the bottom centre, reading as cirrus at 1x and as combed strokes at 2x | streaks and D4 not visible |
| Restrained optical depth | COMPARABLE | 0.0019 % of disc pixels clipped (below the reference's share); white cloud luminance median 0.667, p95 0.836 (both below the reference's); thin cloud translucent; ocean teal and flat (D6, Low) | holds |
| Movement | NOT ASSESSED HERE | judged only on MV-3 moving footage (contract and owner section N); this shot's 2D drift is not evidence for or against | - |

Still attributes on shot 34: no attribute BELOW, three narrowly COMPARABLE. 3840 was not judged (the build refuses a 4K still). Row verdict: not decidable here; it cannot pass until movement is judged on MV-3 and the other host shots are judged.

### 7. Cuts

- 33 to 34 (shot 33 frame 233 to shot 34 frame 0, at 269.4167 s of timing v5): diagram on a navy ground with grain (about RGB 11, 16, 25) to a photograph on neutral black (1, 1, 1) without grain; the corner tag stays in place and changes from 'Case 3: no spin left' to 'Today' (intended). Shot 33's last frames are static (no global shift); shot 34 starts its 0.48 px per frame leftward drift. Level step of about 10-15 codes in the ground and a texture change from grain to none: reads as a hard cut from schematic to photograph. Low (S34-08).
- 34 to 35 (shot 34 frame 155 to shot 35 frame 0, 275.9167 s): neutral black to navy (about 4, 5, 12) with grain, a small globe with wind-belt stripes; tag 'Today' continuous at the same place and size. Shot 35's first frames are static. Low (S34-08).
- Shot 35 first frame: the horizontal stripes on the globe are the designed wind belts (they are labelled in later frames), not banding. In the navy ground, at gain 8, there are faint broad contour steps of about one 8-bit code (36 distinct blue values over a 1000x200 region); at 1x I see none. Low, record only (S34-09).

### 8. Mobile (390 copy)

390x220 H.264 at about 0.8 Mbit/s. Black space decodes at 1/255 as in the master (not crushed, not lifted); the disc's spatial detail survives (standard deviation of the disc 42-45 against 42-45 for a Lanczos reduction of the lossless frame; mean absolute difference 2.7-3.5 levels). All texts legible at 6.5 px cap; the strike and amber read; D1, D4, D5 invisible; D2 reads as haze. Eight frames sampled across the shot; I did not watch it at phone size in real time.

### Findings, shot 34

| Id | Severity | What | Where | Evidence |
|---|---|---|---|---|
| S34-01 | Medium | Rows: 7 items by the rule as ruled (caption's four baselines not covered by an exception), 9 baselines, 32 words; legible at 1920, 480, 390; reading time at the minimum | frames 115-155 (4.79-6.5 s), x 96-828, y 54-544 | section 4; f140_480.png, s390_sheet.png |
| S34-02 | Low | Struck "a picture of a planet heated as ours is today" beside a 'Today' picture can be momentarily read as negating the picture, until the second statement appears | frames 90-114 (3.75-4.75 s), inset 96-613, 340-440 | section 5 |
| S34-03 (D1) | Medium at 1920; not visible at 390 | Limb scan-line streaks and torn tatters, outer limb band | every frame, along the limb from about (1290, 0) to (420, 1080), inward 40-60 px strong | d1_f155_1x.png, top_f155_1x.png |
| S34-04 (D2) | Medium at 1920; Low at 390 | Wide soft glow beyond the limb (in NASA's file) | every frame, whole limb, e.g. 976-1288, 88-248 | glow_gain5.png |
| S34-05 (D4) | Low at 1920 (reads as cirrus); Medium at 2x; not visible at 390 | Brushed thin cloud, now uncovered after the window move and panel removal | every frame, about 636-1160, 935-1080 | d4_f0_1x.png, d4_f0_2x.png |
| S34-06 (D3, D5) | None | D3 out of the window; D5 not visible (ocean boundary ratio 0.95 after) | - | rebuild34.json, enc34.json |
| S34-07 | None (Info) | Maker's inset block ratio 1.33 not reproduced; RGB differences are 4:2:2 chroma on glyph edges | inset | inset_amber_3x.png, inset_1x_lossless_decoded_diffx8.png |
| S34-08 | Low | Ground level and grain change at both cuts (navy with grain / black without) | 269.4167 s and 275.9167 s | cuts_sheet.png |
| S34-09 | Low (record) | Shot 35 frame 0: faint one-code contour steps in the navy ground, visible only at gain 8 | shot 35 frame 0, ground | s35_f0_gain8.png |
| S34-10 | Info (outside the picture) | Rights row `nasa-bm2012-west-8000`: 'used_in' still says planned, not built, proposed, draft; 'licence' says the conditions were read while 'regions_basis' says no record is on file; commercial_use unverified, regions empty | rights/assets.json | - |

## PART 2: shot 24 revision 4

(a) Windows. Per-frame crop boxes run x 1952 to 1568 linearly (largest deviation from the line 5e-7 px); y 1524, size 5120 x 2880 constant; revision 3's manifest records 1568 to 1952 by the same law, so the set of windows equals revision 3's in reverse order. Content check: revision 3's decoded frame j against revision 4's lossless frame 87-j outside the overlays, 19 pairs: mean luma difference 0.50 (10-bit, rounding level), largest 25-37 (revision 3's plain prores-hq error in the bright band). Same framing content, so the R-ref-R03 verdict carries over. Measured drift: +13.2 px over 8 frames, 1.65 px per frame, picture moving right (frames 0-8 and 83-87 agree).

(b) Rebuild from the source, 11 frames (0, 1, 12, 25, 38, 44, 50, 63, 75, 86, 87): PNG hashes equal the records; 0 differing pixels outside the overlay boxes; all differences (217,382 px per frame) inside x 110-1824, y 56-899 (tag, inset, caption).

(c) R24-01, the black beside the caption: luma error at most 3.9 in 10-bit (under one 8-bit code), mean 0.04, churn 0.06-0.08, in the zone right of and below the caption; RGB 8-bit largest 5, on glyph edges. At gain 16, lossless above decoded, the photograph's own sensor noise is identical and there is no block halo round the text. **CLOSED.** (Dark areas have boundary ratios up to 2.1 after encoding, on denominators under one code: not visible.) The clip has 405,374 luma samples below 64 (minimum 62) in near-black photograph areas, 0 % outside 20-984: within the EBU tolerance; Info (R24-04).

(d) R24-02, cut 23 to 24: shot 23's last frames drift right at 0.65 px per frame (5.2 px over 8 frames, measured on the band); shot 24 starts right at 1.65. **Direction continuous: CLOSED.** The speed step (about 2.5x, 16 to 40 px per second at 1920) is, on stills and measurement, a gentle drift picking up across a hard cut between a rendered limb and a photograph at a similar horizon height; I do not expect it to read as a jolt, but I could not watch it in real time. New Low R24-03, for the person's viewing.

(e) Cut 24 to 25 (shot 25 from diagram-clips-fix1, the only folder holding it): black (0, 0, 0) to navy with grain (about 5, 10, 20), small globe; 'Today' tag continuous; shot 25's first frames static. Low, as at shot 34's cuts.

(f) R-E7 on-screen clauses on revision 4: caption, word for word the owner's, on all 88 frames (14,816-14,817 ink pixels), legible at 390 (6.5 px cap) in the 390 copy at frames 0 and 87; 'sets in the east' and the year clock only inside the inset marked 'schematic: a stopped Earth', 'sets in the east' visible from frame 0; tag 'Today'; no label, arrow or leader on or into the photograph; nothing says 'rendered from satellite data, not a photograph'. All MET. Sound clauses (no pointing words, conditional mood, the words heard while the label shows, the first-time viewer with sound): NOT ASSESSED.

## Three lines

- Shot 34 revision 2b: can be taken as the clip: yes on the picture (integrity, encode, captions, clearances, cuts and phone width hold), with one open condition: the row rule is not met by the letter (7 items against 5); root must either rule that the caption counts as one unit or have it reset (for example fewer caption lines), and the crowding goes to the person's real-time viewing.
- R-ref-R04 on the finished shot, still attributes: COMPARABLE on shot 34 (cloud patterns and optical depth COMPARABLE; staging, layers and morphology narrowly COMPARABLE; none BELOW); movement not assessed here (MV-3).
- Shot 24 revision 4: can replace revision 3 as the clip: yes (R24-01 closed, R24-02 closed on direction, new Low R24-03 on speed).

## Not assessed

Sound and narration (every sound clause of R-E7 and R-E8, and the first-time-viewer question with sound); real-time playback by a person at any size; the master and the delivery encode; 3840; R04 on the other host shots and movement on MV-3; rights rows, regions, platforms, licences, the description and the end card; whether D4 is resampling or real cirrus; colour on a calibrated or HDR display. A clip verdict here is not a shot acceptance, a film acceptance or a rights clearance.

Scripts and evidence pictures stay in the reviewer's working folder and are not filed; the private reference was viewed and not copied. Filed by root with three reference figures of section 6 replaced by words (the figures are in the reviewer's private notes); nothing else changed.
