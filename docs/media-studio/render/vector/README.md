# Vector lane (Manim, deterministic)

## Package 5, item B: phone-legible latitude parts (18 December 2026)

Both are in `limbparts.py`; the composite lane takes them as arrays (do not read the code). Both are RGBA uint8, straight alpha,
transparent ground (the box has a panel fill at alpha 205). Paste unscaled.

- **B1 `lat_glyph(width=170, reveal=1.0)`**: the equal-area latitude box only (sine of latitude, band within 66.56 degrees
  shaded, two hatched polar caps, dashed equator line). No text, no leader, no compass mark. Output size `(round(1.30 * width) + 4)`
  high by `(width + 4)` wide: 225 x 174 at 170. The hatch is coarser than `lat_inset`'s so the caps still show as strips at 390 px.
  The inset's heading, 'sets in the east' and the year clock are the composite lane's. Test: `test_B1_*` in `tests/test_limbparts.py`
  (no `_text` call in the drawing, no transparent gap inside the box, polar strips hatched, reveal 0 is empty, deterministic).
  Stills: `evidence/lat-glyph-1920-20261218.jpg`, `evidence/lat-glyph-390-20261218.png`.
- **B2 `lat_inset_phone(width=330, reveal=1.0, labels=1.0)` returns `(rgba, layout)`**: for shot 26. Size 786 x 493 at width 330
  (`layout['w']`, `layout['h']`). Labels, all in the kit's `credit` role at scale 1.0 (cap 32 px in the 1920 frame = 6.5 px at 390 px):
  'rises in the / western half / of the horizon' in the band above the dashed line (the plan string 'western half of the horizon'
  is inside it), 'equator' just under the dashed line, 'schematic' under the box, and 'at some longitudes, / depends on how /
  Earth stopped' to the right with a bracket from the two caps. The bracket is drawn inside the tile; no arrow, no leader leaves it.
  Only the polar label is beside a hatched strip. `layout['labels']` lists each label's text, anchor, role and `cap_px`. Place it
  unscaled; a smaller placement lowers the cap height in proportion (least ratio 0.92). Test: `test_B2_*` measure the cap height from
  the pixels (the capital E of 'Earth stopped', at least 29.5 px) and check wording, placement and containment. Stills:
  `evidence/lat-phone-1920-20261218.jpg`, `evidence/lat-phone-390-20261218.png`.
  Open: the plan gives 'schematic' to other shots; for shot 26 the composite lane should confirm it may stand (amendment 1 rule 2
  covers it only where a spec cites it). `lat_inset` itself is unchanged.

**B3, the latitude globe (18 December 2026).** `limbparts.lat_globe(diameter=150, reveal=1.0)` returns an RGBA uint8 array of (diameter + 4) square on a transparent ground, with no text: the same latitude bands on a small globe disc seen from the equator plane (orthographic), so latitude circles are horizontal chords at y = centre -/+ R sin(66.56 deg). The band inside 66.56 degrees is shaded as in `lat_glyph`, the two polar caps (true thin slivers, never widened) are hatched with steep strokes on a 20 px pitch, the equator is dashed and the limb is an outline in the lane's line colour; flat shading only (no day or night side, no coastline, no specular, no glow). `lat_glyph` is unchanged. Tests (`tests/test_limbparts.py`): no text call, disc round within 1 px, cap edges at R sin(66.56) within 1 px, at least two hatch maxima per cap in the 390 px reduction, equator dashed, reveal 0 empty, deterministic. Stills in `evidence/lat-globe-1920-20261218.jpg` and `evidence/lat-globe-390-20261218.png` (the globe in a 624 x 284 dark box; the 390 px view with a 8x zoom). Open: at 390 px the caps are about 1.3 px thick, so the hatch shows as two or three light flecks, not as clear strokes; that is what true geometry allows without widening a cap. I viewed both stills.

**B3 tilt variant.** `lat_globe(diameter, reveal, tilt_deg=0.0)`: with a tilt t the globe is seen from t degrees north of the equator plane and every pixel is shaded from the true latitude of the surface point it shows, asin(y cos t + z sin t). The north cap (latitude above 66.56) is a hatched ellipse-bounded region near the top, the band below is shaded as in the level view, the south cap is only what true geometry leaves visible (hidden at 24 degrees, nothing is faked), the equator is a dashed arc on the front side, the two 66.56 parallels are thin solid arcs. `globe_regions()` returns the masks of what is shaded (used by the area test). Tilt 0 is the level globe, unchanged. Tests: cap area within 3 per cent of the ellipse pi (R cos 66.56)^2 sin t, at least three hatch strokes across the cap after the 390 px reduction, equator dashed with its lowest point R sin 24 below the centre. Stills `evidence/lat-globe-tilt24-1920-20261218.jpg` and `evidence/lat-globe-tilt24-390-20261218.png` (viewed).

## Package 5, items C and A, and the encode change (18 December 2026; maker's state, nothing here is accepted)

**Item C, roll-out 2.** Twelve new rolled-out shots in `rollout2.py` (registered by an import at the end of `rollout.py`): shots 22, 28, 38, 44, 47, 48, 55, 63 and cards 41, 52, 58, 65. Specs are `shots/shot-NN.json` (retimed to timing-v5), generic tests in `tests/test_rollout.py` (eleven per shot) and shot facts in `tests/test_rollout2.py` (ten tests). Frame counts: 22 302, 28 133, 38 131, 41 295, 44 196, 47 156, 48 306, 52 238, 55 216, 58 44, 63 238, 65 192; each clip was decoded and checked (frame count equals the spec, no luma of 120 or more below y 929 or in the outer 60 px side margins, largest mean frame step 3.9 to 5.4 of 255). Open points are in each spec's `notes`; the main ones: shot 22 draws the Sun's screen speed hugely exaggerated; 28, 38 have no labels for the markers/core (the plan gives none); 44 splits its label into two cue strings; 48 has the tagline under the corner tag and no Phobos inset (amendment 2); 52 draws the cue strings, not the plan heading; 55 anchors on 'faster' (the plan's 'only' is not a word of the shot) and does not reuse the shot 18 inset; 58 has 44 frames; 63's axis has no numerals; card 41 adds two 'turns once in' cues; card 65 carries the plan/disclosure credits plus NASA's courtesy line, one line at a time (5.6 s still-gap rule), the photo number is not on the card, and the researchers' citation is in shot 39 (amendment 4).

**Item A, bigger discs.** The amber takeaway and the `schematic` note moved into the right-hand column. Shot 17: R 308 (was 280), centre (559, 590), column x 1027; the right-hand limit is the width of 'about 22-hour day' against the right margin, so R stops near 309. Shot 35: R 315 (was 215), centre (490, 607), column x 945, the takeaway on two lines ('change the rotation' / 'and the pattern changes'); R is bound by the heading box above (the turn arrow must clear it) and the caption zone below. Both are at or above the target R of 300; the 24 px limb-clearance test (V108) and every framing test pass. Shots 33 (R 270) and 51 (R 300) were not changed: 51 already meets the target, and 33's layout was left as the reviewer saw it. Shot 35's specification has 208 frames.

**Encode change.** From 18 December 2026 (about 09:34 UTC) every clip is converted RGB to YUV with the BT.709 matrix, limited range, and written with `-colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv` (`finish.ENC_TAGS`, used by `pictures.py` and `finish.py`; `grounds.py` carries the same flags). Tests: `tests/test_encode.py` (the four tags on a freshly encoded clip, a flat #5BB8F0 card decoded with the BT.709 matrix within 1 code value, every encoder uses the conversion). Clips made before it keep the converter's default (BT.601, limited, no tags) and stay as they are: all earlier delivered clips, and in this batch shots 22, 28, 38, 44, 47, 48 and 55. Tagged BT.709 in this batch: 63, 41, 52, 58, 65 and the rebuilt 17 and 35. Re-encoding the old ones would need a re-render (frames are not kept), or a second lossy generation from a clip, so it was not done.

**Card 65, revision 2 (18 December 2026, contract v4 row R-E8).** The end card carries a fifth credit line, the 2012 satellite composite of shot 34. Its text is read at build time from `production/audiovisual/earth-stops/rights/assets.json`, row `nasa-bm2012-west-8000`, field `attribution` (`rollout2.composite_credit()`); that field already begins with the wording `disclosure.json` `on_screen_credits` entry 6 uses, so no prefix is added twice. The spec string `strings.composite` is a script copy of the row; `test_card_65_composite_credit_is_the_rights_row_and_nothing_typed_by_hand` fails if the spec string or the drawn lines differ from the row. The line enters at 5.5 s (cue `composite`, 2.5 s fully on screen to the end); the other four lines and their order are as before; the card moved up (hero baseline 250) to make room and the type is unchanged. Clip in scratch `look/rollout2/clips-rev2/`; proof stills `evidence/card65-rev2-1920-20261218.jpg` and `evidence/card65-rev2-390-20261218.png` (viewed). BT.709 tagged. No logo, no endorsement wording.

## Fix pass 4 (18 December 2026): the carried lows

Maker's own check; nothing here is reviewed or accepted. Reviews: `evidence/review-fix3-clips-20261218.md`, composite review 5 (18-L6).

| Finding | Answer | Measured |
|---|---|---|
| V118 (shot 35) | Fixed: the amber takeaway moved up 12 px (baseline 890, was 902). | Descenders end about 915, 14 px above the caption zone (were 2). About 52 px under `schematic`'s baseline to the takeaway's cap top (the review asked for 50). |
| V119 and V99 (shots 35, 17) | Not fixed; answered. Shot 35's disc cannot grow without breaking V107 or V118: the vertical room is the heading and turn arrow above (disc top no higher than y 295) and, below, `schematic` 24 px clear of the limb plus 50 px to the takeaway, which must stay above y 915. That leaves a disc diameter of about 430 (R 215). Shot 17 is bound the same way (R 280: the spin arrow under the tag above, `schematic` and the caption zone below). A larger planet needs the takeaway moved into the right column or a second line, which is a plan-string and layout ruling for root. The V99 target (R 320 to 340) stays open at Medium, partly. | R 215 (35), 280 (17), 270 (33), 300 (51). |
| V120 (shot 62) | Note corrected: the title-to-limb gap is 30 px at the last frame, not 65 (my figure was the geometry at the title's end; the camera moves in by the last frame). No clip change. | Reviewer's measure stands. |
| V121 (shot 17) | Fixed: the spin arrow is flatter (ellipse height 6, was 28) with a smaller head (18, was 26) and sits higher (40 px over the pole limb, was 34). The 40 px tag clearance is why it cannot sit higher: the box is 202 to 248, 13 px above the limb (was -3, touching). | Framing and tag tests pass on every frame. |
| 18-L6 (inset 18) | The inset is drawn here (`cutaway.py`), so it is answered here. Since 18-H2 the tint (`_section_ball`) lights only the equatorial bulge: the sea's surface band (Gaussian in latitude, 0.38 rad) and the sea and rock regions that lie outside the round body. The review measured an older build (the cue at 4.26 s lifting the whole ball). Measured now, same time (5.5 s), tint 0 against tint 1, rows by latitude: poles 0 to 0.3 levels (cap above 0.75: 3.2), mid-latitudes 2 to 19, equator rows 10 to 38. The map is in the scratch folder, not the repo. No change to the drawing. New test `test_18_L6_the_bulge_tint_lights_the_equatorial_bulge_not_the_whole_ball`. | See left. |

Clips rebuilt (v5 specs, proof rate, `nice -n 10`, one process): 17 (278 frames, `1a8af909fe69001eae7ad63e103379c52855a161b8a66096bf03de3a59d3ab44`) and
35 (208, `c63313d0e3bd5aeba705c8593baae262e78386a3f2116f1bb433a7fcee854ebf`); caption zone and side margins clear, largest mean frame step under 5. The edits are
confined to `scene_17` and `scene_35`, so no other clip changes; nothing was written to `production/audiovisual/earth-stops/media/`.

## Fix pass 3 (18 December 2026): the review of the eleven fix-pass-2 clips

Maker's own check; nothing here is reviewed or accepted. Review: `evidence/review-fix2-clips-20261218.md`.

| Finding | What changed | Measured |
|---|---|---|
| V105 (shot 17) | The globe is drawn at the WGS 84 flattening: `oblateness_schematic` = 1 - 1/298.257223563 = 0.99664718933 (shot spec and the T5 default). No factor and no new text. The `schematic, not to scale` note stays; the arrows carry the meaning. | `side_img` extents before 560 x 516 px (ratio 0.921), after 560 x 558 (0.9964; WGS 84 gives 0.99665, within 1 px). Test `test_17_the_flattening_is_wgs84_not_exaggerated_and_not_labelled` measures a rendered `side_img`. Other users of `oblateness_schematic`: none; the only other squashed realistic globes would be shots 33, 35, 51, which pass 1.0 (round). Only shot 17 changed. The Manim T5 template (`templates.py`) has the same default, with the globe drawn 2.1 units wide so its spin arrow still clears the tag. |
| V106 (shot 17) | The two centrifugal arrows are 60 px long (were 92) and the timeline column starts at x 1020 (was 1010). Reading order kept. | Right arrow head ends at x 946; `600 million years ago`, `one estimate` and `about 22-hour day` start at x 1020: 74 px clear (was 15). `about 22-hour day` still ends inside title-safe. |
| V64 (shot 10) | The unit `m/s` is right-aligned 86 px left of the rule start (was 64), so it ends 24 px before the `0`. | Gap 3 px before, 24 px after. Tests: `test_V64_a_unit_label_never_sits_within_20px_of_a_tick_label` (every roll-out shot, sampled times, a `unit` text against any `zero`/`tick` text on the same row) and `test_V64_shot_10_unit_is_clear_of_the_zero`. |
| V107 (shot 35) | The disc is a little smaller and higher (R 215 at y 510; was R 230 at y 540), `schematic` is 70 px under the limb (was 46), the amber line is at baseline 902 (was 880), the heading label and its leader and the turn arrow moved with the disc. | `schematic` baseline about y 805, the amber line's cap top about y 869: 64 px apart (was 23). `schematic` ink 24 px or more below the limb (it was 2 px, see V108). Caption zone and margins hold. The disc is 15 px smaller, which works against V99 (open). |
| V108 (shot 62) | The Earth moved 110 px right and 12 px down (E62 960, 532; the title ends at about x 845). `biggest influence` and its leader moved up (baseline y 172) so the arrows do not cross it. | The limb is about 65 px below the title's baseline where the title ends (was 26; the review saw 5 to 10 px with the glow). New test `test_V108_no_title_or_label_stands_within_24px_of_a_planet_limb` covers every word of shots 17, 35 and 62, titles included (24 px, every 4th frame); it also showed shot 35's `schematic` was 2 px from the limb, now fixed. |
| V109 (shot 51) | The README claim of fix pass 2 was wrong and is withdrawn (see below). The rule is in `pictures.framing_problems` (look spec 11.5): 'every visible mark and label ... inside 90 per cent title-safe ... Picture elements (Earth, Sun, cut-away, stars) are not marks and may bleed.' So the 96 px margin applies to marks and labels, not to the planet picture. No framing change. | The review measured the planet's left edge at about x 44 on all 382 frames. No mark or label is outside the box (framing test on every frame passes; clip check below). |
| V116 and V117 (inset 18) | New proof `evidence/inset18-proof-20261218-b.jpg` (true 390 px wide panels with time stamps, and crops; part called as the composite lane calls it: `captions=False, dial=False, rock_label=True, head=False`, the label gone 0.35 s before `pace`). The old `evidence/inset18-proof-20261218.jpg` is SUPERSEDED (it showed the removed head, `rock can flow` on the last panel and about 195 px thumbnails). | At the composite lane's placement (width 440, centre x 1584, y 389) the ball and the label overlap the PL-5 limb at plan times 3 and 9 (gap 0; 8 px at 14.8). The planet's drift is modelled as the plate moving 100 px left over the shot (a stated assumption; the real drift is the compositor's). A placement that holds at least 34 px at every sampled time from 1.5 to 14.8 s: width 360, centre x 1655, y 389 (43, 81, 117 px at 3, 9, 14.8). That is a change to `composite/shots/shot-18.json`, which this lane does not own; it is offered to the composite lane. At 390 px the label is about 7 px high: legible only just. |

Clips rebuilt (v5 specs, `nice -n 10`, each with the spec's frame count; caption zone clear, side margins clear, largest mean frame step under 5):
17 (278 frames, `1f9426e952e2eb995b2b82a291366cc9e692815367022cd3c8c5535fc14801f0`), 10 (234, `193d68fdff4fe2098292df80ec8b0bdf4aa7949d3f7f6a7fd16e41f7407866cb`),
35 (208, `15a017dabdd7ca2caa90cd3ad03c14a9461fa99a4de7cc58142bcbf9cec3d5ae`), 62 (140, `8902d7e48c586f685390f2752ac23dc0e38f478368a9f9dbe9b44de170810b4f`).
Not rebuilt, and unchanged: 12, 14, 33, 39, 51, 11, 21 (the edit is confined to `scene_10`, `scene_17`, `scene_35`, `scene_62` and their own constants plus the T5 template default; no shared function changed; `git diff` shows only those hunks).

Open lows, with the reason: V104 (shot 51 word fades trail the voice) touches the shared `words_in` timing and so every accepted clip that uses it; V103 (hyphen in `22-hour`) needs a kerning change in the shared text setter; V102 (no `today` label on the timeline) needs a plan string; V70 (`per cent` and `percent`) is root's ruling on plan strings; V67 (empty lower right of 62) and V96 (fill bar bloom and empty middle left of 39) are composition changes, not one-line fixes, and would reopen accepted clips; V99 stays partly open (R 280, 270, 215, 300; 35 is smaller than before).

## Fix pass 2 (18 December 2026): shot 18's inset, the limb parts for shots 23, 24 and 56, the nine missing clips

Everything below is the maker's own check; nothing is reviewed or accepted.

### A. Shot 18's cut-away inset (`cutaway.py`, section "Shot 18's inset"; tests `tests/test_inset18.py`, 12)

`section_inset(width=520, t)` returns an RGBA tile (straight alpha, 520 x 816 at the default width) the compositor pastes in place of its
flat disc (`section_layout(width)` gives the ball centre, dial and caption rows; `section_schedule(t)` what is on screen). The ball is
two nested oblate spheroids (sea on top, rock below, a small core) ray-cast in numpy with the shot 14 cut-away's removed octant, lit and
textured: the rock's grain swirls slowly (a roll on the walls, a differential turn on the floor), the sea turns faster, the core glows, the
outer sea's glints drift east. The flattening is a drawing factor (0.28 at most; exact equal volume, a^2 c = r^3, one flattening for core, rock and sea), never a figure; the caption carries the exaggeration. Cues (plan row 18): 0.0 appears with 'schematic, not to scale';
1.2 'rock can flow' (leader to the rock on the floor); 3.6 the dial starts to fall; 4.8 the bulges are REVEALED (18-H2: the body is oblate from frame 0, today's shape; the cue only adds the lighter tint, nothing changes shape); 6.0 rock, cut faces and sea round off together (to 0.70 of the drawn flattening by 7.2, 0.60 by 12.8); 7.2 'slow spin-down' is added above 'schematic, not to scale' (amendment 6
reading 7); 8.8 the dial falls slowly; 12.8 both shrink together to round by 14.4. The dial is 120 px at the default, unlabelled (the plan
gives it no string), and part of the tile. Three text lines in the tile. Measured: the widest ink line 480 px at width 520 (443 at 480); no
flat 12 px block in the ball (under 2 per cent with a luma deviation below 0.6); 5th to 95th percentile luma range over 60; no runs of
identical 8-bit values along a sea row (fixed dither); frame-to-frame change at 1/24 s: 99.9th percentile under 60 (sum of three channels),
only the silhouette edge moves when the flattening changes; about 1.2 to 1.6 s a frame at width 520. Proof:
`evidence/inset18-proof-20261218.jpg` (SUPERSEDED by `inset18-proof-20261218-b.jpg`, fix pass 3: it shows the removed head, `rock can flow` on the last panel and about 195 px thumbnails; t 3.0, 6.2, 14.8 over PL-5, full size and 390 px wide: legible at 390 px). The dashed outline is today's oblate silhouette held from frame 0 to the end (visible outside the ball as it rounds). Interface kept; new optional arguments: `rock_label=None|True|False` (True draws ONLY 'rock can flow' with its leader when `captions=False`), `head=False` ('slow spin-down' is off by default after root's ruling; `head=True` restores it); `section_layout` adds `rock_label_box` (ink box, tile px) and `ball_top`; `section_schedule` keys: `bulge` is now the fade (not the reveal), the reveal is `tint`. Only shot 18 uses this; shots 14, 20, 39 use `render()`, untouched. Open: on PL-5 the planet's
limb at the ball's row is at about x 1450 at frame 0, so a ball centred at x 1590 touches it until the drift opens the gap (18-L3 is the
compositor's crop decision); the plate itself (PL-5, banding) is not this lane's.

### B. Limb parts for shots 23, 24 and 56 (`limbparts.py`; tests `tests/test_limbparts.py`, 8)

Ruling from the coordinator (18 December): PL-7 (shots 23 and 56) is being re-authored to look WEST at a Sun just above the horizon and
PL-8 (shot 24) to look EAST at a Sun just set, so these parts take their size and position as arguments (the compositor pastes each tile
where it likes); shots 23 and 56 have a 'west' horizon label only (no 'east' label is built: a view looking west cannot show the east
horizon); the Sun arrow rises from the horizon at the Sun's position (its `tail` is the anchor); shot 24 has 'sets in the east'; the
plates carry no stars and no star element was built. Parts: `lat_inset` (sine-of-latitude vertical scale, tested: each hatched polar strip
is (1 - sin 66.56 deg) / 2 of the height; shaded band 'western half of the horizon'; one label 'at some longitudes, depends on how Earth
stopped' joined to both strips by a bracket; 4 text lines with wrap, 2 without), `year_clock` (one lap, ticks, no label), `sun_arrow`
(filled head, grows then heads), `horizon_label` ('west', highlight), `limb_label` ('sets in the east'), `spin_dial` (value 0 for shot 56).
Proofs over the stand-in plates: single frames of PL-7 and PL-8 with every part placed (scratch `look/fix2/p/limb_pl-07.png`, `limb_pl-08.png`).
Open: nothing is placed or timed here; the cue timing is the compositor's.
### C. Timing v5 and the clips (scratch `look/fix2/clips/`, not in the repository)

`retime.py` now reads `timing-v5.json` (sha256 `66f22aa0e159...`); `retime.py --check` prints "all 18 specs match timing-v5.json". Of the specs,
only 33 (229 to 234 frames), 35 (184 to 208), 39 (272 to 273), 51 (383 to 382), 62 (141 to 140) changed length and 60 (332, same) moved
cues by under one frame (16 ms); 06 to 32 are unchanged apart from the timing label and hash. Tests name timing-v5 (513 earlier; the suite
is now 513 + 3 new, see E). Clips rendered with `nice -n 19`, one process at a time, v5 specs, each with the spec's frame count (ffprobe
decode), no pixel at luma 120 or more below y 929, side margins clear for every mark and label (51: the review measured the planet picture's left edge at about x 44 on all 382 frames, inside the 96 px margin; the earlier note here, 'one pixel at x 59 in frames 348 to 381', was wrong and is withdrawn. The rule is `pictures.framing_problems`, look spec 11.5: 'every visible mark and label ... inside 90 per cent title-safe ... Picture elements (Earth, Sun, cut-away, stars) are not marks and may bleed', so the planet picture is outside it; see fix pass 3, V109):
33 (234, 646 s, `6a9714984027`), 35 (208, 488 s, `c79d29f5e879`), 12 (166, `d322f9141d43`), 17 (278, `4a801c3a4864`), 14 (283, `495771096c8c`),
51 (382, 1320 s, `45c95a29f08b`), 10 (234, `7c400c5fd23b`), 11 (157, `2cafe5ea96da`), 21 (263, `ef0038a0f92b`); also rebuilt for v5 (length changed):
62 (140, 395 s, `2e6ed7defdd1`), 39 (273, 812 s, `e7a0fac9ec0d`). The first renders of 33 and 35 (v4 length) were discarded. NOT rebuilt: 60 (cue
shift under one frame; its fix-pass-1 clip stands, a rebuild was started and stopped at the time box). Shots 06 to 32 and 20, 25, 30, 32, 06, 09
clips from fix pass 1 are untouched. Contact sheet of the nine: `evidence/fix2-contact-20261218.jpg` (
33 f200, 35 f150, 12 f150, 17 f240, 14 f250, 51 f330, 10 f200, 11 f140, 21 f240). Seen on the sheet, not fixed (outside the pass): the
shot 10 label reads `m/s0` (V64 still open).

### D. Open items of fix pass 1

Not attempted (the render queue held the machine and a spec edit during it would have changed the clips in it): V67, V93, V104, V82 (shot 09).

### E. Tests

`tests/test_inset18.py` 15 (schedule, physics 18-H2, material motion, captions, options), `tests/test_limbparts.py` 8; whole suite 513 passed
before the 18-H2 and option changes (which added 3); `retime.py --check` and every `pictures.py N --check` pass.


## Fix pass 1 (17 December 2026): the 15 roll-out shots and 14, 21, 11, answering the two independent reviews of the roll-out

Reviews: `evidence/review-look-rollout-A-20261217.md` (V51 to V70) and `evidence/review-look-rollout-B-20261217.md` (V80 to V104).
Nothing here is accepted; the dispositions are the maker's, and each row names the frames to open. Frame numbers are of the
finished clips at timing-v4.

### A. Re-timed to timing-v4

`retime.py` now reads `production/audiovisual/earth-stops/timing/timing-v4.json` (sha256 `a237a9870a70...`, 12738 frames) and
rewrote all 18 specs; `retime.py --check` prints "all 18 specs match timing-v4.json". Shot 39's spoken anchors are `A` and `all`
(amendment 4; the word `no` is not in its v4 sentence); its tag stays pinned to frame 0. Frame counts that changed: 09 185,
17 278, 20 204, 25 152, 30 381, 32 166, 33 229, 35 184, 39 272, 51 383, 62 141, 11 157, 14 283 (06 258, 10 234, 12 166, 21 263,
60 332 unchanged). `tests/test_vector.py` and `tests/test_rollout.py` now name timing-v4.

### B. Strings added (amendment 1 rule 3 only; no other on-screen string was added, removed or reworded)

| Shot | String | Where |
|---|---|---|
| 20 | `schematic, not to scale` | lower right under the cutaway, every frame from 0 |
| 39 | `schematic, not to scale` | centred under the cutaway, every frame from 0; the source line below it is unchanged (on to the last frame, caption size, never covered) |
| 25 | `not to scale` | beside the enlarged drift piece, in both rows |
| 62 | `not to scale` | centred under the Moon, every frame from 0 |
| 30 | `-178 C` typeset with a true minus (U+2212); the spec string is unchanged | temperature bar |

### C. Per defect (maker's disposition)

High

| Id | Shot | Disposition | Before | After | Open |
|---|---|---|---|---|---|
| V51 | 30 | FIXED | ground dot turned clockwise on screen | every frame-to-frame step counter-clockwise (screen angle), one turn across the day bar, starting at the lit limb and going down first (`ang = 180 + 360 g`); test `test_V51_...` | 150, 190, 250 |
| V52 | 32 | FIXED | the planet turned through the shot | `rot` is 0.0 on all 166 frames; test `test_V52_...` | 0, 90, 165 |
| V53 | 60 | FIXED | timeline sat in the bar's column, crossing it | timeline on its own row at y 820, 100 px under the 0 tick, from x 900 (92 px right of the bar's edge at 808) to 1705; test `test_V53_V55_...` | 197, 260, 331 |
| V80 | 06 | FIXED | block and force still on screen when the ground bar came | block last visible frame 136, ground bar first frame 142; test `test_V80_V83_...` | 130, 142, 166 |
| V81 | 09 | FIXED | ground bar ended in an east arrow that read as the ground moving | ground bar headless at alpha 0.6, no ground arrow; `east` is its own marker 300 px or more above the ground; test `test_V81_...` | 0, 120, 184 |

Medium

| Id | Shot | Disposition | Before | After | Open |
|---|---|---|---|---|---|
| V54 | 62, 12, 60, 10 (kit) | FIXED | amber stroke cores clipped to R 255 and went yellow-white | kit rule `amber_rolloff` in `pictures.py`: inside an amber mask (amber primitives grown by 48 px plus their glow), warm pixels over 0.85 are scaled as a whole toward 0.935, so the hue is kept. Pixels at R 255 on the last frame: 10 3908 to 0, 12 9443 to 2, 17 2976 to 0, 51 4405 to 0, 60 5682 to 0, 62 240 to 0. Core hue (G, B at R 255): 60 182.3, 62.4 to 178.2, 51.4; 12 184.0, 63.0 to 179.8, 53.8; 62 196, 70 to 181.7, 55.0; rendered amber text measures 179.8, 54.0 (within 12 levels). Regression on the same specs, old kit against new: 14 (212, 230, 282) and 21 (190, 200) 0 pixels changed; 21 262 9727 pixels changed, all inside the amber text plus 6 px (R 255 7955 to 103, text cores); 10, 12, 17, 51, 62 0 changed pixels outside amber strokes and glow; 60 only the bar's own glow at x 671 to 709 (at most 28 levels). Tests `test_V54_...` (unit rule and a rendered frame of 60) | 60 331, 12 165, 62 140, 21 262 |
| V55 | 60 | FIXED | thin capped amber line with a wide flat halo on the axis | a 48 px block 40 px clear of the axis, no caps, glow width 62 px at 0.7 | 120, 331 |
| V56 | 25 | FIXED | drift drawn true at 3.1 px, unreadable once the spin bar joins | drift drawn enlarged as a 72 px piece in both rows with `not to scale` beside it (amendment 1 rule 3); spec notes say 3.1 px true | 42, 100, 151 |
| V57 | 25 | PARTLY | bars on an empty field, never touching the planet | dashed leads from the limb to each bar's start in both rows; the field below is still mostly dark (not measured again) | 60, 151 |
| V58 | 62 | FIXED | Moon read as at scale distance | `not to scale` under the Moon from frame 0 (amendment 1 rule 3) | 0, 140 |
| V59 | 32 | FIXED | the takeaway dimmed with the rest | `dim = 1.0`; ratio and Earth full on the last frame; test `test_V52_...` | 120, 165 |
| V82 | 06, 09 | FIXED (06), 09 AS SHOWN (see Fix pass 5 below) | 06 on a bare floor slab | 06 is a horizon section: sky gradient with stars thinning to the horizon, haze, a sea band with depth and a lit surface line, ground with strata to the frame foot. 09's base, as the accepted clip shows it, is a sky gradient over a ground band, with no dark star field under a slab; this row used to say 09 kept its slab, which was wrong | 06 0, 150, 257 |
| V83 | 06 | FIXED | force arrow stayed after the block stopped | force arrow last frame 114; block at rest at 114.96 (force + 0.9 s) | 100, 114, 115 |
| V84 | 06 | PARTLY (ruling) | passenger drift on screen under 1 s | the bus brakes 0.20 s before its cue word `brakes`, exactly at the start of the word `bus` (9.69 s); passenger drift on screen 1.02 s. Reaching 1.5 s would need braking 0.48 s before `bus` begins, which the ruling forbids; air, sea and ground hold full to 8.6 s; test `test_V84_...` | 232, 245, 257 |
| V89 | 20 | PARTLY | `ft` and the halo of `le` on the globe limb for about 7.8 s | globe moved 110 px right (centre 1260, 480): the card's last letter now clears the globe's disc by about 5 px but still sits on the outer atmosphere glow | 60, 150 |
| V90 | 20, 39 | FIXED | cutaway with no scale statement | `schematic, not to scale` on every frame (amendment 1 rule 2 cited in both specs); test `test_V90_...` | 20 0, 204; 39 0, 271 |
| V91 | 39 | FIXED | air and sea flowed and stopped as if the case stops them | air, sea and ground flow 0 on every frame; only the core moves and stops; test `test_V91_...` | 0, 100, 271 |
| V97 | 33 | FIXED | four arrows with four corner heads, `up` head pointing east | one rounded closed loop with two heads (mid-aloft poleward, mid-surface back to the equator); rings off the heads | 160, 200, 228 |
| V99 | 17, 33, 35, 51 | PARTLY | planet R 200 to 240 at the left | R 280 (17), 270 (33), 230 (35), 300 (51), centred nearer x 560; the brief's R 320 to 340 does not fit the text columns of 17, 33 and 51 inside title-safe (51 needs about 1075 px of text) | last frames |
| V100 | 35 | FIXED | plain flat banded disc | the nine bands lie over the lit side Earth (tint 0.55) | 0, 100, 183 |

Low

| Id | Shot | Disposition | Before | After | Open |
|---|---|---|---|---|---|
| V60 | 14 | FIXED | leader slid from the old name to the new | the old leader fades with the old name and the new one fades in over 0.15 s; the test's exemption is removed; no leader starts more than 18 px past visible text | 212, 214, 216 |
| V61 | 30 | FIXED | dot popped in | dot fades in over 0.3 s; test `test_V61_...` | 137, 138, 145 |
| V62 | 30 | FIXED | leader not attached | vertical leader from 9 px above the label to 3 px past the limb | 100, 379 |
| V63 | 30 | FIXED | hyphen for minus | U+2212 in `-178 C` (typeset only) | 264, 379 |
| V64 | 10 | PARTLY | descenders 4 px from the bar glow; `m/s` read as the wind bar's label | equator label set 56 px above the bar; `m/s` right-aligned beside the 0; five text blocks remain | 100, 233 |
| V65 | 12 | FIXED | leader ended on the lower-right limb | leader ends at the person dot at 3 o'clock | 41, 165 |
| V66 | 60 | PARTLY | note broken mid-phrase, crowded column | a 26 px paragraph gap after "plotted,"; the column is still one column | 331 |
| V67 | 62 | NOT ATTEMPTED | lower right empty | - | - |
| V68 | README, specs | FIXED | 25 "about 4 px", 12 "a third of the ruler", 62 "cut by the frame" | rows and comments corrected (3.1 px enlarged to 72 px; two thirds of the ruler; Moon whole in frame) | - |
| V70 | 12 | NO CHANGE (ruling) | - | - | - |
| V85 | 06 | FIXED | force arrow amber | force arrow white (amber kept for the takeaway) | 100 |
| V86 | 06 | PARTLY | block fades in while entering across x < 96 | block opaque from its first frame on screen; the bus still fades in near the left edge | 8, 205 |
| V88 | 09 | FIXED | slide eased to a stop before the end | constant speed from the `slide_all` cue to the last frame (slide 0.115, 0.392, 0.668, 0.945 at frames 120, 140, 160, 180: equal steps); test `test_V88_...` | 111, 150, 184 |
| V93 | 20 | NOT ATTEMPTED | card dissolves while the tag fades in | - | 176, 197 |
| V94 | 20 | FIXED | core arrow a bright blob | glow 0.22 | 84, 160 |
| V96 | 39 | FIXED | fill bar glow heavy | glow 0.25 | 180, 271 |
| V98 | 33 | FIXED | end label popped | fades in over 0.3 s | 168, 228 |
| V101 | 35 | FIXED | `schematic` 210 px from the disc on a 340 px leader | centred 46 px under the disc, no leader | 30, 183 |
| V103 | 17 | PARTLY | spin arrow 40 to 60 px above the pole; amber twice | spin arrow centre 34 px above the axis top; marker dot white (amber once); the `22`/`-hour` gaps not changed | 96, 277 |
| V104 | 51 | NOT ATTEMPTED | word fades trail the voice | - | - |
| V69, V87, V92, V95, V102 | - | NOT ATTEMPTED (brief: leave) | - | - | - |

### D. Clips (1920x1080, 24 fps, in scratch `look/fix1/clips/`, not in the repository)

Rendered with `pictures.py N --out look/fix1/clips` at `nice -n 10`, at most two renders at once, on a 4-core machine shared
with the Earth lane (load average 6 to 16 through the pass), so the seconds are wall clock under that load. Each clip has the
timing-v4 frame count (ffprobe decode count) and was checked for the caption zone (no pixel at luma 120 or more below y 929 on
any frame), the side margins and frame-to-frame pops.

| Shot | Frames | Seconds (wall) | sha256 | Caption zone | Side margins | Pops |
|---|---|---|---|---|---|---|
| 30 | 381 | 2188 | `0a4976cb60dd27928375f57dfa03e49e2634bed7c6de3b51a384e0d9e3b8c355` | clear | clear | none |
| 32 | 166 | 705 | `42f2ffe38681265be628405852fe5d800ad930782852e9d2b25c23a734b5d868` | clear | clear | none |
| 60 | 332 | 2171 | `72356bda8ae1185ec411db3e6b54c1fd285c3bf509b45238c54fdaa4e34c6f73` | clear | clear | none |
| 06 | 258 | 1112 | `9ad0edd11df87cd6c8b058b853239be68b8c36ac308d5cdf3cb543e771802a7c` | clear | 63 frames: the block and the bus entering at the left edge (objects, V86) | none |
| 09 | 185 | 843 | `ef9c187e5938b7597eee7f73ec1b7b7092c25ea549a10c09fbdb5395d5605805` | clear | clear | none |
| 39 | 272 | 1673 | `a11d00299c302f1fc540a34ef01f85ae5ba29faf11eb14bf3de989eef97f1968` | clear | clear | none |
| 20 | 204 | 1800 | `ecbdd86fd19394a5c13163614349642c1c218c218675af92cf4e67fd06b0b7a4` | clear | clear | none |
| 25 | 152 | 1088 | `e3fb76896c16f9b725bcf641279a53c159cd1213122a4ad3a822f0f43f96b64a` | clear | clear | none |
| 62 | 141 | 1086 | `6a42240eefcce0bcb8af04c6a94d589cb30050231507aca9957016883dd44feb` | clear | clear | none |

Not re-rendered as clips in the time box (the shared machine ran at about four times the expected seconds per frame): 33, 35,
12, 17, 14, 51, 10, 11, 21. Their changes are in the code and the specs, covered by the tests, and were checked on rendered
stills (`look/fix1/st/`); the bloom regression above was measured on stills of 10, 12, 14, 17, 21, 51, 60 and 62. They need one
render each (`pictures.py N`) before review. A contact sheet of six re-rendered clips is `evidence/fix1-contact-20261217.jpg`
(30 f250, 32 f165, 60 f331, 06 f180, 09 f184, 39 f271).

### E. Tests

New in `tests/test_rollout.py`: V51 (direction measured on the dot's screen angle), V61, V52/V59, V53/V55, V80/V83, V84 (the
brake against the word `bus` in timing-v4), V81, V88, V91, V90, V58, and two for the amber rule (the unit rule, and a rendered
frame of 60 comparing the bar's core hue with its label's within 12 levels and no channel at 255). Changed: the 25 test (drift
enlarged, `not to scale` in both rows), the 39 test (air and sea flow 0), the 06 test (passenger from `brake06`), the 14 leader
tests (no exemption; cross-fade). Whole suite: 493 passed, none skipped.

## Look roll-out (17 December 2026): the other 15 diagram shots

Scope: shots 06, 09, 10, 12, 17, 20, 25, 30, 32, 33, 35, 39, 51, 60 and 62 now stand on a rendered, lit base picture, the way 21, 14 and 11 do (look-spec section 11). No on-screen string, number, label, cue word or timing was changed: `retime.py --check` still prints `all 18 specs match timing-v3.json`, and every clip has the exact timing-v3 frame count. The code is `rollout.py` (shot builders and the stage, cutaway and planet kits); `pictures.py` routes shots outside 21, 14 and 11 to it, and each spec's `finish` block is `{"ground": "G-space", "picture": "rollout", "camera": [...]}` with a camera scale of at most 1.03. Everything below is the maker's own check: the frames were looked at by the maker and are not reviewed.

### V47 and V48 (shots 14 and 21)

- V48 (21) fixed: the Sun line now arrives first (cue minus 0.30 s), then the arc (minus 0.15 s), then the `angle exaggerated` note (minus 0.05 s). Seen in frames 182, 187, 191, 196 and 200 of the new render.
- V47 (14) fixed, with one residual: the leader of `ground` now starts on the name and reels in from its old start while `stopped` fades, so it is attached to the name or to the visible word on every frame (new test). For the 0.3 s of the fade (about frames 210 to 217) the leader glides across the half-faded word `stopped`. That one pair is exempt in the no-line-through-label test and is still a visible flaw.

### Plan by builder

Ground is `G-space` for all of them. "Truth rule" is what the picture must not misstate.

| Builder | Shot | Subject | Base picture | What moves | Truth rule |
|---|---|---|---|---|---|
| planet_pole | 62 | Tides brake the spin | Pole-on lit Earth plus a lit Moon at the true size ratio (0.2725), direction only | Tide arrows converge on the Moon axis; a spin arrow and an amber brake arrow oppose each other | No distance is claimed: `not to scale` stands under the Moon (fix pass 1); the Moon is lit from the Sun side the Earth is |
| planet_pole | 25 | Today: 24-hour day | Lit Earth | Two bars, the Sun's drift against today's spin, a sum row, a check | The drift is 3.1 px at true scale; since fix pass 1 it is drawn enlarged as a 72 px piece with `not to scale` beside it in both rows |
| planet_pole | 10 | Equator speed against wind | Lit Earth with a turn ring | Equator bar of 465 m/s cut into 4 whole 100 m/s wind pieces plus a part; wind bar of 100 m/s | Both bars from one zero at one scale (2.688 px per m/s); `more than 4x` is read off the pieces |
| planet_pole | 12 | Weight at the equator | Lit Earth held still | Weight bar, then a zoom panel with a ruler of 0 to 0.5 per cent and an amber rise bar | The rise (about a third of a per cent) is two thirds of the 0 to 0.5 per cent ruler; the weight bar is not squeezed to suggest the rise |
| planet_pole | 32 | The Moon's month against a year | Lit Earth and Moon at the true radius ratio | Month bar 29.53 against year bar 365.25, cut into 12 whole pieces plus a part | The pieces are equal and whole; `about 12 x` matches the count |
| planet_pole | 60 | The day is not exactly 86,400 s | Lit Earth with a dashed day ring | A feed line into a 0 to 3 ms axis, an amber bar, then a timeline 1820 to 2015 | The bar is the excess only, and the note says so; this shot is exempt from amber-once because two facts carry it |
| moon | 30 | A real long day: the Moon | Pole-on lit Moon, ground dot turning once | Day bar 29.5 days against a temperature bar -178 C to +117 C | One full counter-clockwise turn of the dot spans the day bar, starting at the lit limb; `almost no air` has its own leader |
| planet_side | 17 | A slow fade: about 22-hour day | Oblate side Earth | Centrifugal arrows both ways, a spin arrow, a timeline of 600 million years | The oblate shape is drawn, the arrows are equal and opposite, and `schematic, not to scale` stays |
| planet_side | 33 | Weather with no rotation | Cloudless, unturning side Earth | One cell on the limb: up at the equator end, poleward aloft, down at the pole, back along the surface | Beads follow the cell path; `no rotation` turns amber on its cue |
| planet_side | 35 | Today's wind belts | Plain banded disc, nine equal bands | The bands dim to about 0.45 and a turn arrow carries a leader to `the planet's turning` | `schematic` stays; since fix pass 1 the bands lie over the lit side Earth; the picture claims no real band positions |
| planet_side | 51 | Energy in the spin | Spinning lit Earth | The sentence builds word by word; the figure is `2.14 x 10^29 J` with a raised exponent | The amber figure is the only amber; nothing is drawn to scale |
| cutaway | 20 | Case 3: layers stop | Cutaway Earth with core, sea and air | Flows ease to rest at `final_label`; the card dissolves into the tag | Core, sea and air all stop; `spin: none` is amber; `schematic, not to scale` stands under the cutaway (fix pass 1) |
| cutaway | 39 | Limiting case, core | Cutaway Earth | Core flow stops; a timescale bar from 0 to 30,000 years | Only the core moves (air and sea are still: the ground still turns in this case); the bar has a 0 marker and a source credit; `schematic, not to scale` (fix pass 1) |
| stage | 06 | Newton's first law | A horizon section (sky, sea, ground) since fix pass 1, a block, a bus | The block slides at constant speed, a white force arrow stops it west and goes when it is at rest; air and sea arrows carry on east; a bus brakes and the passenger carries on east | The one west arrow is the force; the passenger offset is capped at 110 px |
| stage | 09 | Same starting speed | A floor slab, a car, a boulder and a person (no faces) | All three slide 380 px east | The three arrows are the same length and at the same height; since fix pass 1 the ground bar is headless and dim and `east` is its own marker, and the slide runs at constant speed to the last frame |

### Checks run on every finished clip

For each clip: start, middle, end and event frames were viewed at full size, and per frame: no pixel at luma 120 or more in the caption rows 929 to 1080; none outside x 96 to 1824 (see the two notes below); no line through a label; labels inside the frame; and no pop in the mean absolute frame difference (a pop is a step above three times the local median plus 0.8; the median step is about 4 because of film grain, and no clip has a pop). Each drawn fact was checked against the plan row; none is wrong.

Notes on the side check: the first render of shot 06 had its floor's top edge above luma 120 across the full width; the edge was dimmed in `stage_base` and shot 06 was rendered again (shot 09 shares the kit and was clean). Shot 32's Earth crossed x 96 on its last frames because of the camera push; the planet and Moon were moved right by 22 px and the clip rendered again. In shot 06 the block slides in from the left edge, so frames 14 to 25 touch x below 96; that is an object entering, not text.

### Clips (1920x1080, 24 fps, in scratch, not in the repository)

Contact sheets: `evidence/look-rollout-A.jpg` (62, 25, 10), `-B` (12, 32, 60), `-C` (30, 17, 33), `-D` (35, 51, 06), `-E` (09, 20, 39), `-F` (the 14 and 21 fixes). Start, middle and end frames, maker's frames, not reviewed.

| Shot | Frames | sha256 | Base picture | What I judge still wrong |
|---|---|---|---|---|
| 06 | 258 | f267493030a171294973f425fc1f43c163ab844a83167ee3275482e6ea43d6a5 | stage floor slab, block, bus | The sea arrow runs through the block; the block, bus and passenger are simple glyphs |
| 09 | 184 | a56bb4ae7f9061598956dbc67c7c909a4dbc637082a129cf091bf475a1e3eba6 | stage floor slab, car, boulder, person | Simple glyphs; the person has no face by design |
| 10 | 234 | 007c22486c015e4ffbf425af5188c82ad2bbb251a4e30dda61d64249f41f0fb7 | pole Earth | Dense: five text blocks; the bar and its label sit close |
| 12 | 166 | c94a7fc3168bd0e1003c3e253bd21eef22c1bd9e1a88430f0e06237aee222efb | pole Earth | The zoom panel is wordy; the weight bar has no scale marks |
| 17 | 277 | 79984085f4a52153893ae5fa5a25d52cb5b35b6510a0fd96892be3e95192da78 | oblate side Earth | The spin arrow above the pole reads as a hat; the timeline has no tick for today |
| 20 | 205 | 038065cdac26359c53981574c84a5715cf77791732907c6ad323339bd9e8f063 | cutaway Earth | The big card's last letters overlap the globe limb for a few seconds before it dissolves (legible, lower contrast); the layers are synthetic fills |
| 25 | 151 | 8d4d219d7945f6ade81ee61b88bb973f1e1ce82a0fdfdc6af5f14f20c1544d6d | pole Earth | The Earth is not touched by the bars; the lower right is empty |
| 30 | 380 | c56c2c1812b2b419af048a9ee2faddaf5db3e86a197eba9f656fd08cb19996e5 | pole-on lit Moon | The leader of `almost no air` is thin; the Moon is a shaded disc, not a real map |
| 32 | 167 | 7d1d36aa518cafd147423e3163d789f10ffc7a6d0b523117375f28435534c53e | lit Earth and Moon | The Moon is small; `take the Moon only` and the month label are close |
| 33 | 228 | 44bc81c5689cf4cf26d0943cdf8b7657ee85e7cf728fc0c2f7674ec268cbc254 | cloudless side Earth | The cell's arrowheads and beads are clumsy |
| 35 | 183 | 6f0e7504553cde521a831f99bd7f83d1035c158ecf0cbb2b98e83da5111c6602 | banded disc | The disc is plain, not a lit Earth, by plan (`schematic`); the leader is long |
| 39 | 273 | ba21d0d09f81a7c1a7f7f4433203782acde64fa6a173f020160b0491e553ec7b | cutaway Earth | Synthetic section fills; the timescale bar sits apart from the Earth |
| 51 | 382 | 24a463e111b6a69f03a49246c8c0debefe3dfec07182d1e8f868ccb34066f5c9 | lit Earth | The Earth is small beside the text |
| 60 | 332 | 8e5998f72711ac5e4d1b5dc2e3d0abf7a8aea81d6bdd5af61a99d04106cb3f1f | pole Earth | The most crowded frame of the set: four text blocks and a chart |
| 62 | 140 | 198506344a6544e688276017447254b8e40a9ccefe21649c1257235884ca4abe | pole Earth and Moon | The lower right is empty; the Moon distance is not drawn |
| 14 (V47) | 284 | 9bf903f2dbb053a64410097c6a0f8bb344edf83d43a378f0ed993b825447a7bb | cutaway Earth | The 0.3 s leader glide over the fading `stopped` |
| 21 (V48) | 263 | 7c0a954b22643821808ecde39b755fbd792e3170cd08ab3a9c6bc92fd70015b9 | lit Earth | None found beyond the v6 list |

All 15 shots are done to the quality bar I could check (no wrong fact, unreadable or clipped text, or visible glitch). Not done, because the maker cannot judge it: nothing was checked on a phone screen, and nothing was judged against the private reference pack beyond the five rules of look-spec section 11. These are maker's frames and still need the independent review.

### Tests

`tests/test_rollout.py` is new: for each of the 15 shots the frame count equals timing-v3, the finish block uses `rollout`, framing holds on every frame, nothing is in the caption zone, no line crosses a label, labels are full 0.25 s after their cue (0.9 s for one that opens the shot) and absent 0.4 s before it, every plan string is shown, role sizes are valid, there is one title role, and there is no alpha pop; plus per-shot fact tests (bar proportions, the force pointing west, the passenger carrying east, the core stopping, nine bands that dim, the rise being a third of the ruler, and so on). `tests/test_pictures.py` has two new tests for V47 and V48. The whole suite is 480 passed with none skipped.

Tests changed in kind, with the reason:

- V48: the old "the note is in before the angle" now reads "Sun line first, then arc, then note", with a per-frame monotone alpha test, because that is the order the fix gives.
- V47: in the no-line-through-label test for shot 14, the pair `ground` with `leader-ground` and `leader-halo-ground` is exempt during the 0.3 s fade of `stopped`, because the reeling leader passes over the fading word; the new attachment test requires the leader to stay on the name or the visible word on every frame.

## Look proof v6 (17 December 2026): shots 14, 21, 11 again, answering the independent review of v5 (V38 to V46 and the open rows)

Frame counts are the re-timed ones (14 = 284, 21 = 263, 11 = 158); defects were located by what happens on screen, not by the review's frame numbers. No spec string or cue word changed (`retime.py --check`: 18 of 18 match timing-v3). The owner's reference pack stays outside the repository; nothing from it is copied here.

### Per defect (maker's disposition; "fixed" means I saw it fixed in the final render, not that it passed a test)

| Id | Result | What was done, or why not |
|---|---|---|
| V38 | fixed | Shot 14 ground label reads `ground: stopped` until the hand-off. From the hand-off, `stopped` fades over 0.3 s and the name `ground` stays to the last frame; the arrows and the ground arrow start only after the fade. Frames 207 to 234 viewed one by one. |
| V39 | partly | Each layer now gives 12 degrees times the hand-off, so the ground arrow ends the smallest in degrees (36 against 64 for air and sea). In pixels the core arrow is still shorter (68 px against 132 for ground), because it sits on a 0.165-radius shell. |
| V41 | fixed | Cause in `Layer`: drawing an RGBA mark with `ImageDraw` on an RGBA image replaces pixels, so a copy block laid at near-zero alpha wiped the unit block and the arrowhead; the glow was replaced as well. Each primitive is now drawn on its own tile and alpha-composited, the glow is merged by maximum, and the escape head is drawn after the copies. Every frame of the laying (61 to 87) viewed: block and head whole. |
| V43 | fixed | Cause was vector code, not the source maps: `earth_v2` used ambient 0.012, a wide terminator and an orange terminator tint. Now ambient 0.0003, exposure 1.4, terminator softness 0.3, no tint, light power 1.5 (an optional new `light_pow` parameter, default unchanged). Night half is dark with city lights; no mauve band. Night luma median about 10 at worst. |
| V42 | partly | The upper leader of the travelled-path arrow is now a short stub, so star line 1 visibly starts at the start dot. The path was not moved closer to the disc (the existing test requires it clear of the disc), and its lower stub still sits on the centre row left of the Earth. |
| V44 | fixed | `angle exaggerated` (21), the labels air, sea and core (14) and the bracket (11) fade in a short lead before their cue and are full by the end of their word; a test checks this against timing-v3. |
| V45 | fixed | The conclusion brightening is on the stroke colour; the glow barely moves. |
| V40 | fixed | Arrowheads in 14 and 21 grow with the shaft's chord length and alpha; no full-size triangle pops in alone. |
| V09 | not fixed | Moving the figure into the empty upper right needs a composition change (bracket across the planet for the first blocks, or a leader across the bar); the camera and spec are outside this brief. The upper right of shot 11 is still empty. |
| V17 | not fixed | Leaders to inner shells must cross the outer surface; labels inside the picture would be a redesign. |
| V18 | not fixed | The section walls are still synthetic fills; a real section needs a 3D render. |
| V22 | answered | The ground's slow turn is the narrated hand-off itself (about 3 px per 0.75 s, measurable, not visible); it now starts after the 0.3 s fade. |
| V24 | not fixed | The sea shell stays complete; a break would be an unsourced new drawing, and the `schematic, not to scale` credit stays. |
| V34 | not fixed | `not final` is plan copy; a fuller string is a plan change, and the narration carries it. |
| V46 | fixed | The v5 section's misnumbered ids are relabelled, V20 is marked superseded by V38, and the "lowest luma 222, no dips" claim is withdrawn (the review found dips). |

### Tests changed in kind (reason each)

- Ground arrow length (V39): the v5 "arrows visibly shorten" test now also requires the ground arrow to end at most 0.6 of a giver, layers at most 0.88 of their start, sum conserved.
- `ground: stopped` on every frame (V38) is replaced by two tests: `stopped` is never drawn while the ground arrow has length; `ground` is visible on every frame after it first appears and stays in place.
- Conclusion glow (V45): colour luma rises by more than 25, glow rises by at most 0.12.
- Shot 11 bracket (V44): absent before its lead, and the notch is at least as opaque as the figure just after the cue.
- Added: faint mark over bright mark, whole block and head on every laying frame (fails on the old `Layer`), heads grow with shafts, labels full by the end of their word, path-start stub, night side dark with no mauve.

### Clips (1920x1080, 24 fps, in scratch, not in the repository)

| Shot | Frames | sha256 |
|---|---|---|
| 14 | 284 | 9eb8b5a2410033937369b4b60f9c332b2800f00ffea3f09553caaf2547d4763a |
| 21 | 263 | c08cbd37c39101ea91c986898cb4540ced168f53b36abd8c1e13d7fef47d04d2 |
| 11 | 158 | 4e728af820d5fb8b1abaa5bedd71808ba8e0eca40655e1d09486b7afcf43cb39 |

Caption zone and outside-safe-box check: 0 frames over luma 120 in all three. Contact sheet: `evidence/look-proof-v6.jpg`. Shared drawing code is used only by shots 11, 14 and 21; the other 15 shots render through Manim and are untouched.

### What still looks wrong to the maker

- 11: the upper right of the frame is empty and the figure sits low (V09).
- 14: the core arrow is the shortest in pixels, the walls are flat fills, the ground arrow is thin.
- 21: the lower stub of the path arrow still crosses the Earth's centre row; the terminator is soft but the night side shows only the city-light map.
- Nothing here is a review; none of it is accepted quality.

## Look proof v5 (17 December 2026): shots 14, 21, 11 again, answering the reviewer's five fixes and the open defects

Maker's notes. **Not reviewed.** Nothing here is accepted or verified. Same three shots, same pipeline. Where this section and "Look proof v4" below disagree about a shot, this section is current. Evidence sheet: `evidence/look-proof-v5.jpg` (rows 14, 21, 11; first, middle, last frame). No balance, figure or model name is written here.

### Work item 0: re-timing refuses an unmeasured spoken cue
`retime.py` now raises `ValueError` naming shot, cue and anchor when a spoken cue's anchor is not a word of its shot. A cue that carries `"unmeasured_ok": "<reason>"` keeps its plan offset, is listed in the spec key `unmeasured_cues`, and the `timing` note names it. `--check` and a plain run exit 1 on a missing anchor and write nothing. The 18 specs are byte-identical (sha256 of every `shots/*.json` compared before and after; `retime.py --check` still reports 18 of 18 matching timing v2). Tests: the reproducer (shot-06 `body` cue anchor replaced by `DELIBERATELY_ABSENT_TOKEN`), the `--check` exit code, and the `unmeasured_ok` path.

### Per defect (maker's disposition)
| Id | Status | How |
|---|---|---|
| V31 (21: arc end) | fixed | the arc is centred on the crossing of the Sun line and star line 2 and runs from the star line to the Sun line; test checks both ends within 1 px at 1920x1080 |
| V31, second half (21: label on a line; this table first called it V32, which is the v4 review's id for the first star line) | fixed | `23 h 56 min` sits below star line 2, clear of every line (test: gap of at least 12 px on the last frame); V01 is carried inside it |
| V26 (21: travelled path) | fixed, to be judged | the path is the orbit shifted left by 270 px with one head, ending level with the Earth's centre, so it never points into the disc; V06 is merged into it |
| V32 (21: first star line; first numbered V33 here, which is the v4 review's id for the hand-off glow) | fixed, to be judged | star line 1 starts at the start dot, and both lines end in a small still star mark beyond the arrowhead |
| V20 (14: ground name) | fixed as asked, then superseded by V38 (high) | label and leader fully visible from first appearance to the last frame; that kept the false word `stopped` on screen beside the growing ground arrow for 2.9 s (review V38); see "Look proof v6" |
| V33 (14: hand-off glow; first numbered V15 here, a different v4 defect) | fixed, to be judged | the glow is a thin pale line (4.5 px) and every arrowhead is drawn above it |
| V35 (11: blocks) | fixed | all 24 copies have the same colour, alpha and glow |
| V36 (11: laying) | fixed | steady laying over about 1.08 s, last copy lands on `twenty-four` |
| V37 (21: `24 h`) | fixed | 14 to 17 px under star line 1 |
| V09 (11: bracket and figure) | partly | bracket spans all 24 blocks and `24 x` hangs from its notch; it sits below the bar because above it would cross the planet; the middle of the frame (about x 700-1300, y 250-700) is still empty; planet 2.4 % smaller to keep the label in the safe box |
| V18 (14: walls) | partly | walls lifted (0.78 to 0.92) and stronger strata; fills are still synthetic |
| V29 (11: bar legibility) | fixed | claim withdrawn (review V46): the lowest luma 222 "no dips" was not what the clip shows; at 640x360 the 24 blocks are separated by 23 dips (luma 116 to 135 against peaks of 237), so they are separable |
| V17 (14: leaders cross the globe) | not fixed | the core and ground leaders have no route to the labels that avoids the sphere |
| V24 (14: sea shell) | not fixed | would need a new, unsourced drawing |
| V22 (14: ground texture rate) | not fixed | low; kept so the ground does not turn faster than the other layers |
| V34 | not fixed | acceptable with the narration |
| V08, V19, V21, V23, V25, V27, V28, V30 | unchanged | held from v4 |

### Tests changed in kind (reason each)
- 21 chevron test became `test_21_travelled_path_runs_beside_the_earth_and_its_head_never_points_into_the_disc`: the chevron no longer exists.
- 11 alternating-lightness assertion became "all copies identical": the request is the same lightness for all 24.
- 11 "figure in the upper right" assertion became "figure under the bracket, right of the unit label": the figure moved with the bracket.
- v4 `test_14_crust_identifiable_until_its_own_arrow_names_it` (weakened) replaced by `test_14_ground_is_named_on_every_frame_after_it_first_appears` (the v3 requirement restored).
- New: arc ends on its lines, no line crosses a label on any sampled frame of 14, 21, 11 (plus a test that the check catches a line through a label), hand-off glow thin and below arrows, 11 copies laid over about a second under a bracket, star line 1 start and star marks.

### Clips (1920x1080, 24 fps, in scratch, not in the repository)
| Shot | Frames | Render | sha256 |
|---|---|---|---|
| 14 | 279 | 1603 s | `1dab80d3d9b8091f22e347bc92301d64b043d050d662d63fd5041c7b0f566296` |
| 21 | 266 | 1418 s | `a4d2fd717fcdfff3ddb6a126f98080e765a0d52d07a67f82092020c3daf07330` |
| 11 | 169 | 1034 s | `6e3c980fbc292f511a518a5bff70b1eabb118ff1e8f3e399e0509eb69107df92` |

Caption zone and outside-safe-box check: 0 frames over luma 120 in all three.

### What still looks wrong to the maker
- 11: the middle of the frame is empty; the bracket is below the bar, not above it.
- 14: `ground: stopped` sits beside a growing arrow (a false statement for 2.9 s, review V38); leaders to core and ground cross the globe; wall fills are plain.
- 21: the star marks are small still marks, not a drawn star field.

## Look proof v4 (17 December 2026): shots 14, 21, 11 again, answering the independent review of v3 (V19 to V30 and the open v2 rows)

Maker's notes. **Not reviewed.** Nothing here is accepted or verified; an independent reviewer judges the clips (bar: look spec v1
section 11, each shot NEAR or better with no high defect, at least one MEETS). The review is
`evidence/review-look-proof-v3-20261217.md` (not edited here). Same three shots, same pipeline (`pictures.py`, `cutaway.py`);
the shot specs, the timing (timing-v2, `retime.py --check` passes, 18 of 18) and the other fifteen shots are untouched. Frame
counts are unchanged: 14 279, 21 266, 11 169. Where this section and "Look proof v3" below disagree about a shot, this section
is current.

### What changed per reviewed defect (maker's disposition)
| id | status | what was done; what was measured |
|---|---|---|
| V25 (high) | fixed (to be judged) | Nothing that stands for the star moves on screen any more. The glyph is gone (a star at infinity has no finite place, as the review says). The star's direction is two parallel dashed lines running off frame to the right, each ending in an arrowhead at the safe edge: one from where the Earth began (there from `today`), one from where the Earth stands as the turn ends (arrives during the turn, full by `23 h 56 min`). Both are fixed in the picture for the whole shot (test: one (x, y) each over every frame). Measured on the clip: frame 66 star line rows 371-373, Sun centre y 372.4; frame 114 star line rows 367-369, Sun centre y 367.7 (the 4 px is the gentle camera push, which moves the Sun by the same 4.7 px); the second line is absent at 66 and at rows 655-657 at 114. Relative to the Sun the line did not move (0 px); in v3 the glyph moved 283 px. At frame 114 the mark's bar (rows 653-658) lies on the second line (rows 655-657). |
| V26 (medium) | partly | The travelled path is the orbit itself, brightened from the start dot to the Earth's trailing edge, plain at the disc (no head there); one chevron half way along it points the way the Earth travels (test: along the counter-clockwise tangent, 40 px or more clear of the disc). Not done as the review words it: no arrowhead sits beside the Earth. The step is 308 px, the Earth is 380 px wide, so only about 100 px of the path is outside the disc, and an arrowhead beyond the leading limb would sit below the caption line (y 929). The path still enters the Earth from above, so it can still read as something dropping onto it; that is for the reviewer. |
| V27 (low) | fixed | The first line is kept on purpose as the first of the two parallel star directions (same ink, arrowhead off frame); nothing is left as a faint ghost. |
| V28 (low) | fixed | The start dot is drawn only once the Earth's disc has left it (test, every frame). |
| V19 (medium) | fixed (to be judged) | `not final` is no longer the eyebrow. It is the first line of one statement, in the label role (lower case, the same face and ink as `spin cannot vanish`), then `spin cannot vanish`, then `spin is conserved` (amber), one left edge, 84 px pitch. Shot 14 has no eyebrow now; the plan row has no title, the corner tag is its heading (test changed, see below). |
| V20 (medium) | fixed (option b of the review) | `spin is conserved` is the third line of that statement, no longer on the ground's leader. When it lands all four arrows (air, sea, core, ground) glow together (test: glow of each rises by 0.2 or more). No brace was drawn: a brace spanning the four arrows would put its label over the planet's lit surface or outside title-safe. The ground is named by `ground: stopped` until the hand-off, and afterwards by its own arrow between sea and core. |
| V15, V23 (medium, low) | fixed (to be judged) | The radial comets are gone. On `hand` a glow runs east along the interfaces: air-sea, sea-ground and core-ground (three passes each, 34 degrees long, 1.5 s, staggered; test: every point lies on the boundary radius, runs east). It crosses no arrow (the nearest, the air arrow, is 22 px from the air-sea interface). The three arrows still shorten by 22 of 76 degrees and the ground arrow grows by the sum. Whether the glow reads as a transfer is for the reviewer. |
| V22 (low) | fixed (renderer level) | The ground's rock grain on the floor is drawn in (radius, angle) and carried round by the ground's own turn: 0 before `hand`, then 6 degrees a second times the arrow's growth (a drawing choice, no figure), 14.5 degrees by the end (v3: 3). Measured on the renderer's own output (no overlay): 0.5, 1, 2, 3 degrees of ground turn move the rock +2, +4, +8, +12 px east (correlation 0.99 to 0.89), as expected. Measured on the clip, region below the arrow, camera drift removed with the static wall: relative shift -2 and -1 px before `hand` (still), +5 px over frames 266-278; grain and the hand-off glow make the clip measurement noisy below about 10 px, so it is not a clean confirmation. |
| V18 (medium) | partly | Viewpoint lowered from 78 to 50 degrees above the equator (`cutaway.ELEV`): the walls face the viewer about three times more (cosine 0.45, was 0.15) and read as a section with thickness, not a flat slice. Not a Blender section: the wall faces are still dark flat fills with faint strata. |
| V21 (low) | fixed | The streak texture was not periodic: it jumped where the angle closes, a seam down the centre line on the first frames. Streak and rock textures are now built periodic in the angle (circular blur). Column difference at x 1100-1200, rows 520-800, frames 0-8: maximum 5.7 to 6.8 against a median of 4.8 to 5.5 (ratio 1.13 to 1.23, v3: 3.8). Test: the join is no larger than three steps. |
| V24 (low) | not fixed | The sea is still a complete shell under the continents; `schematic, not to scale` stays on screen for the whole shot. Thinning or breaking it would be a new drawing with no source behind it. |
| V17 (low) | not fixed | Ground and core leaders still cross the globe's surface (no outside route reaches an inner shell); air and sea leaders end on the cut as before. |
| V09 (medium) | partly | The planet is a little larger (radius 250, was 240) and sits higher; the figure `24 x` moved from the middle of the frame to the upper right (centre x about 1450, above the long arrow's head), where the frame was empty. The planet cannot be much larger: it, the long arrow below it and the two-line unit label under that must fit between the eyebrow and the caption line (y 929). The middle of the frame between the planet and `24 x` is still empty. |
| V29 (low) | fixed (to be judged) | Blocks are 16 px tall (v3: 8), neighbours alternate in lightness, the thin shaft fades out as the blocks are laid so no line shows through the gaps, and the arrowhead is larger. Measured on the last frame scaled to 640 x 360 and to 480 x 270: 22 of the 23 gaps between the 24 blocks are found as separate dips in both (the last gap merges with the arrowhead). |
| V30 (low) | fixed | `escape speed` is anchored right of the planet; its box never comes within 34 px of the limb ring (test, every frame). |
| V08 (low) | fixed | A dimension mark exactly the unit's length (end ticks, 3.5 px) sits under the unit, so the unit is picked out from the first block, and the label hangs from it. |

Other changes: shot 21's `24 h` moved to sit above the Sun line at the Earth's shoulder (it would otherwise be struck through by the
first star line); shot 21's `23 h 56 min` hangs under the second star line.

### What I did NOT fix, and one thing I could not do
- V26 as worded (arrowhead beside the Earth): see above, geometry and the caption line forbid it; a chevron mid-path was drawn instead.
- V24, V17: see the table.
- An 18 px offset at the end of 21: the Earth keeps moving 1.5 degrees of orbit after the turn (the tested law phi = theta x rot / (360 + theta)),
  so in the last 2.5 s it stands 18 px lower than the second star line, which stays where the Earth was as the turn ended (there the mark
  meets it: frame 114, mark rows 653-658 against line rows 655-657). The angle arc at the end is drawn from the Earth's final place and so
  starts 18 px below that line. A line that followed the Earth would move, which is what V25 forbids.
- No sound, no platform re-encode, nothing judged against the owner's references by the maker.

### Clips (scratch; 1920 x 1080, 24 fps, H.264 crf 16, video only)
| Shot | File | Frames | sha256 | Render time |
|---|---|---|---|---|
| 14 | /tmp/claude-0/s/225564268549/scratchpad/look/v4/shot-14.mp4 | 279 | `e9a52da19b95a0f9a3422ba06137ba44b29951028aeb53141ae18486a8cead75` | 999 s |
| 21 | /tmp/claude-0/s/225564268549/scratchpad/look/v4/shot-21.mp4 | 266 | `2a908a96f6ab9cf1b8c9b285e57deba1c6ff6317afdb3f3e20f3cda5fb2db16c` | 861 s |
| 11 | /tmp/claude-0/s/225564268549/scratchpad/look/v4/shot-11.mp4 | 169 | `37311809865bc53c5f9418338c677ceb4861c736a7b79577cf5570f51642ea1b` | 506 s |

Frame counts equal timing-v2 (ffprobe `-count_frames`). Render times are wall clock with the three shots running together, niced, on a
4-core machine shared with another lane's tests. Evidence: `evidence/look-proof-v4.jpg` (first, middle and last frame of each shot).

### Tests
`pytest tests` from this folder: 286 passed (v3 state: 280). Changed, not weakened in kind: the v3 test that required a star glyph
beyond the Sun (V01) is replaced by one that requires two still parallel lines running off frame and no glyph (V25); the crust test
(label alpha at least 0.4 at every frame) now holds until the ground's own arrow names it, then requires that arrow (V20); the title
test requires an eyebrow in 11 and 21 and forbids one in 14 (V19). New: 21 travelled path on the orbit and chevron clear of the disc
and along the tangent, start dot only after the Earth has left; 14 statement in the label role with three lines, conclusion amber and
all four arrows glow together, hand-off glow lies on the boundaries and runs east, ground material turns only with its arrow, periodic
textures and ELEV at most 55; 11 block height, alternating lightness, no shaft, label clear of the planet, figure in the upper right,
dimension mark as long as the unit.

### What the maker still sees wrong (not a review)
- 21: the Earth enters the 308 px step with the path hidden for most of its length; the star lines are two long dashes across the frame.
- 14: the walls are still plain fills; the glow along the boundaries is faint on the thin sea band; the leaders of the ground and the core cross the globe.
- 11: the area between the planet and `24 x` is empty; the planet is still about 23 per cent of the frame height.


## Look proof v3 (17 December 2026): shots 14, 21, 11 again, answering the independent review of v2 (V01 to V18)

Maker's notes. **Not reviewed.** Nothing here is accepted or verified; an independent reviewer judges the clips
(look spec v1 section 9; bar: section 11, each shot NEAR or better with no high defect, at least one MEETS). The review is
`evidence/review-look-proof-v2-20261217.md` (not edited here). Same three shots, same pipeline (`pictures.py`, `cutaway.py`,
`insets.py`); the other fifteen shots are untouched except for the re-timing below.

### A. Re-timed to timing-v2 (plan v4 amendment 2 clause 4 to 6)
- `retime.py` now pins `production/audiovisual/earth-stops/timing/timing-v2.json` (sha256 `be7a40ad16e33e405bf341715a8af36aa1176b2f3543da31d5725d7e62f7fd25`)
  as its default and refuses the default file if the hash differs; `python3 retime.py --check` passes (18 of 18 specs).
  Tests that pinned v1 (`tests/test_vector.py` TIMING path; comment in `tests/test_pictures.py`) now read v2.
- New frame counts (v1 to v2): 21 267 to 266 (turn cue moved 7 frames), 25 156 to 161, 30 361 to 367, 32 168 to 161, 33 338 to 334,
  35 293 to 269, 39 286 to 263, 51 382 to 383, 60 371 to 355, 62 146 to 154; 06, 09, 10, 11, 12, 14, 17, 20 unchanged. Cue moves of
  more than 12 frames: 30 (39 frames), 32 (31), 33 (40), 35 (26), 39 (30), 51 (40), 60 (29), 62 (39). The three proof shots: 14 and 11
  unchanged (279, 169 frames, no cue moved), 21 now 266 frames with its cues moved by up to 7 frames.
- Shot 30: its figure `about 29.5 of our days` read the old value; it is now `about 29.5 Earth days` (`plan_text` and `strings`);
  `at the Moon's equator (NASA)` already read as the clause asks and is unchanged. The plan row (table 2) still has the old
  words, so `tests/test_vector.py` lists the new string under `ALLOWED_EXTRA[30]` with the amendment as the reason. Shot 32's
  `about 29.5 days` was not named by the clause and is unchanged.
- `retime.py` changes beyond the pin: (1) a text cue is held back so that 2.2 s remain (was 2.1): shot 62's 'moon' label has a
  0.7 s entrance and failed the 1.5 s dwell check at 2.1; (2) an anchor word that is not in the shot's word range no longer stops
  the run: the cue keeps its plan offset and `retime_log` says so.
- **Finding for root: timing-v2.json's shot rows from shot 31 on count words two too early.** Shot 30's script text is 43 words
  (plan 41); `make_timing.py` still counts 41 for it, so `first_word` of every later shot points two words before its first real
  word (shot 39 row: first_word 806 is "the", the shot's first word "One" is word 808; shot 62 row starts at "unpredictable", the
  shot's text starts at "Tidal"). Shot start frames come from those rows, so shots 31 onward start up to about 1.4 s early and
  shot 30 ends two words early. Anchors outside the wrong range (39, 51, 60, 62) fall back to plan offsets (see their
  `retime_log`). Shots 32, 33, 35, 39, 51, 60, 62 should be re-timed after the timing file is corrected; 06 to 25 are unaffected.

### B. What changed per reviewed defect (maker's disposition)
| id | status | what was done; frame checked |
|---|---|---|
| V01 | fixed | A fixed-star glyph (cross with four spikes, white-blue, no text) at the far end of the star line, beyond the Sun (x 1690 against the Sun at 1300); it sits on the line from the Earth, so it slides down with the line while the Earth steps along its orbit (the line is a direction, the glyph its end). Frames 100, 133 (5.54 s), 265. |
| V02 | fixed | The ghost outline of the starting Earth is gone (a 6 px dot marks the start); the orbit arc and the travelled arrow stop 14 px outside the limb. No circle crosses the Earth in frames 100, 133, 265. |
| V03 | partly | The turn now takes the planned 2.0 s (starts 0.32 s before the word 'turn', ends as `23 h 56 min` lands at 4.743 s), ramp 0.2 s, peak 8 degrees a frame; blur is a 90-degree shutter (was 180). Surface texture reads at frame 100; it is still a fast turn (peak 200 degrees a second) and the limb smears at the peak. |
| V04 | fixed (to be judged) | Terminator is a smooth step about 0.5 R wide with a faint warm band (`term_soft`, `term_tint*` in `finish-params.json`, `insets.earth_pole`); no hard line in frames 0, 100, 265. Shot 11's Earth picks it up as well. |
| V05 | partly | The Sun line is pale (#FFF4D6) and dashed, not the warm yellow; `24 h` stays amber and was moved 20 px up and left of it. Both are still warm at 640 x 360; hue separation is by lightness and dash only. |
| V06 | partly | The travelled arrow follows the true orbit arc about the Sun, but only about 100 px of the 308 px step is outside the Earth, so over that length it is nearly straight. Curvature shows in the dashed orbit (frame 265). Not made more curved: that would draw a false path. |
| V07 | fixed | `not to scale` is a credit, lower right (cap 32 px), like shot 14's, not beside the Sun. Frame 265. |
| V08 | fixed | The unit's label is two lines (`speed of the ground` / `at the equator`) under the planet's foot, left-aligned at the unit, with a short leader to it; `escape speed` is above the long arrow's head, right-aligned. Neither runs under the other bar. Frame 168. |
| V09 | partly | Ground-speed arrows ride the limb all round the equator (counter-clockwise, one unit long each, from frame 0); the long arrow leaves the planet from the unit at 6 o'clock; the blocks start on the limb. The planet is smaller (R 240, was 285) and the right half above the arrow is still empty except `24 x`. |
| V10 | fixed | The ring pulse is removed (test). On `equator` the ring arrows brighten, which is the word's own picture. |
| V11 | fixed | Limb and halo start at x 152 (safe box x 96); the framing check passes every frame. |
| V12 | fixed | Unit and each copy are crisp square-ended blocks of the same length (48 px, pitch 54); test. |
| V13 | fixed (to be judged) | Rebuilt: view 78 degrees above the equator, wedge apex = planet centre (C 1150, 480), core, ground, sea and air shells all about C; the air shell is the disc's outer edge (R 420, solid sphere R / 1.12), so every cut end is inside the disc; test `shell_centres` and a pixel test (disc symmetric about C within 2 px, shell colours change at the shell radii). Frames 0, 150, 226, 278. |
| V14 | fixed | The crust stays brown: no blue glint on the rock, the band glow is warm. Frames 150 to 278. |
| V15 | partly | Six comets per layer run from air, sea and core into the ground band over 1.4 s each; each of the three arrows loses 22 of 76 degrees (29 per cent) and thins, the ground arrow grows to 66 degrees (the sum, test at every frame), its width grows too. The comets are small bright streaks; whether this reads as a transfer is for the reviewer. Frames 226, 278. |
| V16 | fixed | Texture blends to a polar mean above 70 degrees north; no radial streaks at the apex in frames 150, 226, 278. |
| V17 | partly | Air and sea leaders run outside the globe and end on the cut at the lower-left rim (under 140 px across it); the ground and core leaders still cross the surface (about 250 and 380 px), drawn thin with a dark halo. No outside route exists for the inner shells. |
| V18 | partly | Cut faces carry occlusion in the creases, a darker fall-off toward the rim and a lit lip along the cut on the surface; the walls are plain dark fills with the strata faint. Flat-ish compared with a Blender section. |


### Clips (scratch; 1920 x 1080, 24 fps, H.264 crf 16)
| Shot | File | Frames | sha256 | Render time |
|---|---|---|---|---|
| 14 | /tmp/claude-0/s/225564268549/scratchpad/look/v3/shot-14-finished.mp4 | 279 | `506a598a8dd8b374bbf9b88940837faa626024c8d4aa0bffcb2bbd38445bd20d` | 1196 s |
| 21 | /tmp/claude-0/s/225564268549/scratchpad/look/v3/shot-21-finished.mp4 | 266 | `cadb62962e908cefd5c0853b199806eccdd02fa0bc26c4c5568e9f4650749c7c` | 1083 s |
| 11 | /tmp/claude-0/s/225564268549/scratchpad/look/v3/shot-11-finished.mp4 | 169 | `07d78f18f5c2536c51fc94ec262bec5cd5342eb33cb3caa2bb21a6a1d2451301` | 724 s |

Frame counts equal timing-v2 (ffprobe). Shot 21 was rendered at 266 frames (v2: 267).

Evidence: `evidence/look-proof-v3.jpg` (start, middle and end frame of each shot, labelled). Renders ran three at a time, niced,
on a 4-core machine shared with another render.

### Tests
`pytest tests` from this folder: 280 passed (v2 state: 271). New: 21 star glyph, no ghost outline, 2.0 s turn with light blur, `not to scale`
as a credit; 11 unit block and ring, label placement and limb inside safe; 14 shell centres (analytic and pixel), arrows shorten and
the sum is conserved at every frame, crust glint zero, comets, leaders. Changed: the old 21 test that forbade any star glyph
(V01 reverses it); 11's copy count (one block each, was six streak parts); 14's conservation test (every frame, not only the end).

### What the maker still sees wrong (not a review)
- 21: the turn is still fast and the limb smears at its peak; the orbit arrow is short and nearly straight; the right half of the
  frame at frame 0 is the Sun alone; the star glyph slides with the line.
- 11: the planet is small and half in night; the right half above the arrow is empty apart from `24 x`; the long arrow is a thin line
  with 24 blocks on it, still a diagram beside a planet.
- 14: the leaders of ground and core cross the globe; the cut walls are dark and plain; the hand-off comets are small; the globe is
  seen from 78 degrees above the equator, so it is a pole-on view (consistent with 21 and 11), not a side view; the sea is a shell
  under the surface (schematic); a seam shows at the foot of the cut at frame 0.
- All: no sound, no platform re-encode test, nothing judged against the owner's references by the maker.


## Look proof v2 (17 December 2026): shots 21, 11, 14 drawn as pictures (look spec v1 section 11)

Maker's notes. Nothing here is accepted or verified; an independent reviewer judges the clips (look spec section 9).
Answers `evidence/review-look-proof-v1-20261217.md` (L01 to L26) under look spec section 11 and plan v4 amendment 1 (third
clarification: the geometry of 21; clarification 2: counters). The other fifteen shots are untouched and still render on
the v1 path; their tests pass.

### Current state
- The three proof shots are no longer a Manim layer over a ground. `pictures.py` draws each whole frame: a rendered, lit
  picture of the subject, the marks and labels on it (strokes drawn at 2x with a real additive glow), then the same
  finishing pass as v1 (`finish.finish_frame`: shadow and bloom; `finish.post`: vignette and grain). The corner tag and the
  eyebrow sit outside the camera. Strings come from the specs by key; cue times are the measured ones (`retime.py --check`
  passes, unchanged). `finish.py N` and `finish.py N --check` hand these shots to `pictures.py` (spec key
  `finish.picture`: `earth-orbit`, `earth-escape`, `cutaway`).
- No Earth lane still is used as a base picture (option (b) not taken), and no Blender render was made (option (c) not
  taken): the Earth discs are drawn per frame from the Earth lane's maps (`insets.earth_pole` with the v2 parameter set
  `insets.earth_v2`), the cut-away of 14 is ray-cast in numpy (`cutaway.py`), and the star field is a new ground
  `G-space` (G-orbit without the limb arc, so no edge-on limb under a pole view).
- Kit: `pictures.framing_problems` checks every frame (tests and `pictures.py N --check`, which a render runs first and
  refuses to start on): every mark and label at least 40 px clear of the tag box, inside the 90 per cent title-safe box
  x 96 to 1824, y 54 to 929 (so nothing enters the caption zone), measured after the camera; stacked text lines at least
  0.25 em apart (a label that turns into the next one in the same place is exempt, 14's ground row). One title role for
  all three: the eyebrow (Inter SemiBold capitals, letter-spaced, cap 35 px), top-left, 48 px under the tag. No `title`
  or `heading` role is used in these shots (test).

### Pipeline
```
python pictures.py N --check        # input sha256 + framing check on every frame
python pictures.py N --out DIR      # -> DIR/shot-NN-finished.mp4 (1920x1080, 24 fps, H.264 crf 16, the spec's frame count)
python pictures.py N --stills 0 90  # finished PNG frames
```
Render venv python (numpy, Pillow with raqm; no new dependency). Time on this machine, niced, beside a Blender render:
see the clip table.

### The three shots
- **21 (G-space, `earth-orbit`).** The Sun stays put; the Earth, seen from above the North Pole, moves along a faint
  dashed arc of its orbit (centre the Sun) while it turns. One law ties the two: the Sun's direction from the Earth is
  theta x rot / (360 + theta), theta = `params.sun_offset_deg` = 24 (the drawn angle, labelled `angle exaggerated`). So:
  at frame 0 mark, star line and Sun lie on one line; the turn (3.18 to 4.74 s, trapezoid, peak 11.9 deg a frame) ends
  with the mark on the star direction exactly as `23 h 56 min` starts to fade in (4.743 s); the Earth has then moved
  22.4 deg round the Sun, so the Sun stands off the mark; after the Sun line and `angle exaggerated` arrive (8.18 s) the
  Earth turns the extra 24 deg and the mark meets the Sun direction as `24 h` arrives (8.823 s). The Earth steps 308 px
  along its orbit; its start is kept as a faint ring and the travelled arc is a blue arrow; the start line (mark, star,
  Sun) stays as a faint ghost until the Sun line arrives. The star direction is a dashed line running past the Sun to the
  frame edge (a star at infinity, no star disc drawn nearer than the Sun). The Sun is a light: a hot white core, a warm
  corona, and a wide spill added after the marks, so it lights the type near it. The Earth is lit from the Sun's
  current direction, so its terminator turns 24 deg with the orbit; the night side carries the Earth lane's own night
  lights (`night_lights.jpg`, gain 0.35, under the clouds); no lit rim on the night limb. The spin is motion-blurred
  (180-degree shutter: up to 8 sub-frame Earth renders and 10 mark positions per frame).
- **11 (G-space, `earth-escape`).** The Earth from above the North Pole; its limb is the equator, and at the bottom of
  the disc the ground moves right (east). The ground's speed at the equator is a short luminous streak (58 px) along the
  ground there, in the base picture from frame 0. On 'escape' a long streak leaves the planet from the same point, 24 x 58
  = 1,392 px, its label riding at its head; copies of the short streak are laid end to end along it, the 24th landing on
  the word 'twenty-four' (3.752 s) as `24 x` arrives (held 2.9 s). No passing count is shown (clarification 2 allows one
  only if true; at 24 values in 0.8 s it would flicker, L17); the test checks that `24 x` is never on screen with fewer
  than 24 copies drawn and that every copy drawn is counted. On 'ground' the label arrives under the short streak and the
  copies light up one after another (the same unit); on 'equator' the shared start point pulses (zero).
- **14 (G-space, `cutaway`).** A lit, textured planet (the Earth lane's colour and cloud maps, its water mask for sea
  glints) seen from 50 deg above the equator, north up, with the octant facing the viewer removed: the floor (equatorial
  plane) and the two walls show core, ground (rock), sea and, outside the solid, air as curved shells (schematic
  thicknesses; `schematic, not to scale` sits as a credit lower right, cap 32 px, 2.96 per cent). Motion is in the
  material: on the floor the air, the sea and the core flow east as advected streak textures from frame 0; on the
  outer surface the clouds move east over still land and the sea glints drift east; the rock is still. The arrows are the
  key: curved arcs along each shell, pointing east, arriving at their words. On 'hand' a glowing packet travels from each
  of air, sea and core into the ground band, which lights up; each of the three arrows gives the same share (10 deg) and
  the ground's own arrow grows by their sum (30 deg); the rock texture and the surface start to turn slowly (the ground
  gains some spin, the three keep most of theirs, as the narration says "hand some of it back"). The ground row keeps a
  leader to the rock band throughout: `ground: stopped` dims at 'hand' and turns into `spin is conserved` (amber, the
  takeaway) at the same place. `not final` is the eyebrow; `spin cannot vanish` a label 34 px under it.

### Inputs (read only; sha256 checked by `pictures.py --check`)
| file (Earth lane data, scratch) | sha256 | used for |
|---|---|---|
| `render/data/land_shallow_topo_3840.jpg` (NASA Blue Marble) | 2259add157c46894faab34646ec1a4cb3c3bd3ca9de4753300a58899ef2fbdf6 | colour of the Earth in 21, 11, 14 |
| `render/data/clouds_map.png` | 1b577b30699c5485c99c9882a91b275978c041e19d32f8bb25fd0c2a3ceade59 | clouds in 21, 11, 14 |
| `render/data/night_lights.jpg` (NASA, The Earth at night) | b4fdd3f53133ca2352d7fb7902ec97e292fa5f61226e22387adfa32bf77b16bb | night side of 21 and 11 |
| `render/data/water_mask.png` | 0effdef30924cbe8836375b6dee5d2e401564c7cd4aa6f04c5aa0220d7aab85f | sea glints on the surface in 14 |

Fonts: the Inter files listed under v1 below (unchanged). Paths and sha256 are in `finish-params.json` (`insets.earth_v2`,
`cutaway`). Rights of the Earth lane's maps were not checked here (as v1).

### Clips (scratch)
All 1920 x 1080, 24 fps, frame counts equal to timing-v1 (checked with ffprobe). Drawn per frame by `pictures.py`;
no base still and no Blender render was used. Scratch folder: `/tmp/claude-0/s/225564268549/scratchpad/look/v2/`.

| Shot | File | Frames | sha256 | Render time |
|---|---|---|---|---|
| 21 | `shot-21-finished.mp4` | 267 | `8937235e977a1cff4e43efac99e6b83e0cdc5c95f5f107aecf0341dbc7e14f11` | 723 s |
| 11 | `shot-11-finished.mp4` | 169 | `60a21849229d8cfad3ad11342a82875d33e781784d675e70e19822af4695c0e0` | 475 s |
| 14 | `shot-14-finished.mp4` | 279 | `184cb53c4d8804e619025ce360424690976f5dd1983d9c791eed0ac8a6eac979` | 793 s |

Evidence: `evidence/look-proof-v2.jpg`: per shot the v1 final frame, five v2 frames (index and time printed on each) and
the v2 final frame at 480 x 270 at true size.

### v1 review defects (maker's disposition, not acceptance)
| id | sev | status | what was done, what was measured |
|---|---|---|---|
| L01 | high | fixed (tests) | Amendment 1 geometry: at frame 0 mark, star line and Sun direction agree (0.0 deg); the Earth steps 308 px along a drawn orbit arc while it turns; at 4.743 s rot = 360.0 deg, mark on the star direction; at 8.823 s rot = 384.0 deg, mark on the Sun direction, which has turned +24.0 deg (counter-clockwise, the spin direction), the labelled angle. `test_21_*` check each within 1 deg (0.5 deg for the angle). |
| L02 | medium | fixed | G-space ground: no limb; test that the shot's ground has no `limb_still`. |
| L03 | medium | fixed (to be judged) | Sun = white-hot core (sigma 16 px), warm corona (46 px), wide spill (170 and 420 px) added after the marks, so it lights `not to scale` and the nearby frame. No flare. |
| L04 | medium | partly | Night side carries the Earth lane's night lights (gain 0.35, dimmed under clouds); the lit rim and halo are now zero on the night limb. At 480 x 270 the lights are faint; the night half still reads mostly as dark. |
| L05 | medium | partly | 180-degree shutter on the spin (up to 8 sub-frame Earth renders, 10 mark positions) and on the orbital move; trapezoid turn, peak 11.9 deg a frame. The turn still lasts 1.56 s (bounded by the cues 'turn' and '23'); it reads as a fast whirl, not a strobe. |
| L06 | medium | fixed | No star disc is drawn; the star direction is a dashed line running past the Sun to the frame edge (star at infinity). `not to scale` stays beside the Sun (it qualifies the Sun's size and distance). |
| L07 | low | fixed (test) | `23 h 56 min` starts to fade in at 4.743 s, the frame the mark reaches 360 deg; before that its alpha is 0. |
| L08 | low | fixed | Sun and Earth are the base picture from frame 0; title at 0.18 s, `not to scale` at 0.63 s, mark and star line at 1.90 s. |
| L09 | low | fixed | One title role (eyebrow) in all three shots, top-left under the tag; test forbids `title`/`heading` roles. |
| L10 | low | partly | `24 h` sits above the Sun line near the Earth, about 240 px from the Sun; the Sun line is still warm yellow and the figure amber; they are separated in space, not in hue. |
| L11 | high | fixed in kind (to be judged) | The ratio is drawn on a lit Earth from above the pole: the ground's speed at the equator is a luminous streak along the ground, escape speed a long streak leaving the planet from the same point. It is still a line diagram on a picture; see below. |
| L12 | medium | fixed | No empty outlines; the unit streak is in the base picture at frame 0. |
| L13 | medium | fixed (tests) | Unit present from frame 0; 24 copies laid along the long streak, the 24th at 3.752 s, the start of 'twenty-four', as `24 x` arrives; `24 x` is never on screen with fewer than 24 copies drawn. |
| L14 | medium | changed | No lift: the copies issue from the unit's own length and, on 'ground', light up one after another; the unit's label arrives at 4.94 s and is fully visible about 1.6 s; nothing crosses a label. |
| L15 | medium | fixed (check) | Framing check on every frame: long streak ends at x 1,722 (head 1,746), inside title-safe after the camera; tag clearance 40 px. |
| L16 | medium | fixed | Title is the eyebrow; `24 x` the only hero. |
| L17 | low | fixed | No passing count values. |
| L18 | low | partly | Streaks carry an additive glow (two blurs, 5 and 16 px); no platform re-encode test was run. |
| L19 | high | fixed in kind (to be judged) | Shot 14 is a lit, textured cut-away planet with curved shells and moving material (streak flow on the floor in air, sea and core from frame 0; clouds and sea glints moving east on the surface; rock still). |
| L20 | medium | partly | On 'hand' a glowing packet travels from each of air, sea and core into the ground band, which lights up; their arrows shorten by 10 deg each and the ground arrow grows by 30 deg (sum conserved, test); the rock and the surface start to turn slowly. The packets are small (12 px strokes) and fast (1 s). |
| L21 | medium | fixed (test) | The ground row keeps its leader throughout; `ground: stopped` dims, then turns into `spin is conserved` at the same place; label alpha never below 0.4 (sum during the cross-fade). |
| L22 | medium | partly | The picture moves from frame 0 (material flow), but the arrows still arrive at their words (4.75 s on); the first 4.7 s carry the picture, the eyebrow and one label. |
| L23 | medium | fixed (check) | Eyebrow and `spin cannot vanish` 34 px apart (over 0.25 em); credit lower right; framing check passes every frame. |
| L24 | medium | fixed | `schematic, not to scale` as a credit, lower right, cap 32 px (2.96 per cent), #AEB8C6 on the dark field (contrast well above 4.5 : 1). |
| L25 | low | fixed | Arrows are curved along the shells, pointing east. |
| L26 | low | fixed | `not final` is the eyebrow; `spin is conserved` is the amber takeaway (amber once, test). |

### What the maker still sees wrong
Watched in order at full size and at 480 x 270 beside S01, S02, W01, R05, R06 (by id). Unsparing list:
- 21: still a diagram laid over a picture: a dashed orbit arc, a start ring, a ghost line, the travelled arc, the star
  line, the Sun line and the angle arc are seven thin graphics around a 380 px Earth on a large dark field. The turn is
  1.56 s (the cues 'turn' and '23' allow no more), so even blurred it reads as a whirl, and the textured disc smears.
  From 4.9 s to 8.2 s nothing moves but the camera push and the grain (3.3 s). No star point marks the star direction;
  the dashed line simply leaves the frame. The night lights are faint; the Earth is a numpy render with no specular sea
  or scattering, softer than the Earth lane's Blender plates (not compared side by side; the cut is not built).
- 11: reads as a dotted line along the bottom of a lit Earth, with labels: better than bars on a gradient, still a
  chart idiom. The upper right half of the frame is empty star field. The unit is 58 px (the 24 : 1 ratio across the
  frame forces it); at 480 x 270 the copies merge into a dashed line and the unit is not distinct from them. The eyebrow
  (a whole sentence in spaced capitals) is 1,224 px long. Half the disc is night.
- 14: the strongest of the three, but the cut-away is flat-shaded (no occlusion, noise texture for rock); the flow on the
  floor is visible at full size and weak at 480 x 270; the walls do not show flow (it runs through them); the sea shell
  sits under a textured land surface (schematic, but a reviewer may read it as land on top of the sea); the air outside
  the solid is a pale band; the hand-off packets are small and fast.
- All: no sound, no re-encode test, about 2.5 s a frame to render here.

## Look proof v1 (17 December 2026): finishing pass, grounds, type, proved on shots 21, 11, 14

Maker's notes. Nothing here is accepted or verified; an independent reviewer judges the frames (look spec v1 section 9).
Implements `docs/media-studio/flagship/earth-stops/look-spec-v1.md` sections 2 to 7 and section 10 steps 1 and 2 on three shots
only. The other fifteen shots still render on the old look (they pick up the new type and colour values but have no finish
block, no ground plate and no redesign).

### Pipeline
```
./render.sh N --transparent          # diagram layer: $VECTOR_OUT/shot-NN-alpha.mov (qtrle argb) + shot-NN-tracks.json
python finish.py N --check           # finish block, inputs and their sha256, layer frame count
python finish.py N                   # -> $VECTOR_OUT/shot-NN-finished.mp4 (1920x1080, 24 fps, H.264, exact frame count)
python finish.py N --stills 0 100    # finished PNG frames instead of the video
python grounds.py G-orbit 96 out.mp4 # a ground plate on its own
```
Use the render venv's python (numpy, Pillow; no new dependency). `finish.py` per frame: ground plate (its own drift plus the
camera at the parallax rate) -> soft shadow of the object layer -> object layer (raster insets under the diagram, through the
camera; the corner tag stays fixed) -> bloom from bright strokes -> corner vignette -> grain from a fixed seed per frame.

### Files added
`finish.py` compositor · `finish-params.json` the one parameter set · `grounds.py` G-deep, G-horizon, G-orbit plates ·
`insets.py` the pole-on Earth · `tests/test_look.py`. Spec format: new optional key `finish` = `{ground, camera[], insets[]}`
(camera keys: `cue` index or `t` seconds or `"end"`, `scale`, `look` [x, y] in Manim units, optional `delay`).

### Finish parameters chosen (finish-params.json; tuned once on the three shots, used for all)
Shadow blur 12 px, 35 per cent, offset 7 px down. Bloom threshold 0.6 of luminance, blurs 6 and 18 px at gains 0.18 and 0.10.
Grain 1.5 per cent luma (sigma), new per frame from seed 20261217 and the frame index. Corner vignette 12 per cent. Ground
parallax 0.4 of the camera; a 0.6 per cent linear push under every camera so no frame is still. H.264 crf 16, preset medium,
yuv420p. Ground drift 1.8 to 2.4 per cent of the frame over the shot.

### Grounds
- G-deep: blue-black vertical gradient, a soft light upper left, darker corners (vignette), smooth value-noise texture.
- G-horizon: a section through the outer Earth: layered sky with three haze layers toward the horizon, a lit sea-surface line,
  the sea darkening with depth, the ground (crust) with fine texture and a lit top edge, a dark depth gap, then a deep warm
  core glow. Band rows (`bands`: sea top 492 px, ground top 640, gap top 790) are read by shot 14's template, so its rows sit
  in their bands.
- G-orbit: dark field, 95 invented star points (seed 303, no constellation), and the limb and airglow arc cut from the Earth
  lane's own rendered still `/tmp/claude-0/s/225564268549/scratchpad/render/final2/ref-r03_0001.png` (sha256 a81f95ab...8246,
  checked), rows 560 to 1080, blurred 24 px, screened low in the frame. No synthesised limb was needed.

### Earth inset (shot 21)
Not a crop of a rendered still: the Earth lane has no pole-on still, and turning its equator-on still (ref-r01) in the picture
plane would show the wrong spin axis. `insets.earth_pole` draws the planet per frame, orthographic from above the North Pole,
from the Earth lane's own inputs (`data/land_shallow_topo_3840.jpg`, the NASA Blue Marble map, sha256 2259add1...bf6, and its
`clouds_map.png`, sha256 1b577b30...de59), lit from the Sun's direction in the shot (26 degrees) with a soft terminator and a
thin blue rim and halo. It turns with the mark: the template writes the mark's angle per frame (`shot-21-tracks.json`) and the
inset turns by it, east counter-clockwise. No surface detail is added.

### Type and colour (look spec 4, 5)
Inter and Inter Display (SIL OFL 1.1), from `/usr/share/fonts/opentype/inter/`. Files used:

| file | sha256 |
|---|---|
| Inter-Regular.otf | be6d709dcb730ddaf050cbdae6fe89bd56d5d14dc66885639bbf6f06bd03521b |
| Inter-Medium.otf | 1e65171fccd6f445b7742728454620ec2867356c849af78e71bf2c4f0e3d97ba |
| Inter-SemiBold.otf | bd68706b7bf8b3c580ae57685a2116bb1704b3a9998309ccfec7cd486f8a593e |
| Inter-Bold.otf | 00fd6f4691ee8884a33b46bf45851b341927c37c30064f558e1befb242971c49 |
| InterDisplay-SemiBold.otf | 12aec2b9f93d2c7a977dad5dac3427516b15e7041b578052b0aba9f9a9b0774f |
| InterDisplay-Bold.otf | 4253eed76d9014a469d7449934e54250497ee007f4d58dab4ddefe9f759b1970 |

Roles: hero Inter Display Bold 76 (cap 9.6 per cent), tabular figures; unit Inter Medium at 0.55 of the hero after a thin space
(never below the body floor: a unit after a label-size figure is 26); title and heading Inter Display SemiBold; eyebrow Inter
SemiBold, letter-spaced capitals (kept at the 3.2 per cent body floor, larger than the spec's 2.4); label and note Inter
Medium; credit Inter Regular. All text is set through Pango markup with tabular figures; a hyphen before a digit is set as a
true minus. Floors: body 3.2 per cent (unchanged), credit raised from 2.2 to 2.4 per cent, dwell 1.5 s, clearance 12 px,
fill, allowed strings: unchanged or raised. Colours: ink warm off-white #F3EFE6; motion sky blue #5BB8F0; data at rest
#8FA6BF; takeaway amber #F0A830 (once per shot); Sun #F7D46A (Sun only); stopped or absent: dim outline #6A7586.

### Scale labels (plan v4 amendment 1)
`spec.py` reads the amendment: its rule 2 strings are allowed in the shots its rule 3 names (12, 21, 25, 62), in a shot whose
plan row already has them, and in any other shot whose notes cite "amendment 1 rule 2". Shot 21 uses `not to scale` (beside
the Sun); shot 14 uses `schematic, not to scale` (cited in its notes).

### The three proof shots (scratch outputs; old renders of the same shots, made before any change, in `look/old/`)
| shot | ground | finished mp4 | sha256 |
|---|---|---|---|
| 21 | G-orbit | /tmp/claude-0/s/225564268549/scratchpad/look/new/shot-21-finished.mp4 (267 frames) | 174760b3c9b0a2ea67d29c44bbab2cf394b97acb22bb4ed74335d22c7b7de9c4 |
| 11 | G-deep | /tmp/claude-0/s/225564268549/scratchpad/look/new/shot-11-finished.mp4 (169 frames) | d134ced87e6d9f4915c6775a4f8152283c31ef2a7922f7e28ed529c6ed602f3f |
| 14 | G-horizon | /tmp/claude-0/s/225564268549/scratchpad/look/new/shot-14-finished.mp4 (279 frames) | e301c484a39aee3abe1427d35b150d1571cd2bc8aaa920966e5700751fe05b75 |

Evidence: `evidence/look-proof-v1.jpg`, one row per shot: the OLD final frame (rendered before any change), four NEW frames
at 0, 33, 66 and 100 per cent of the shot, and the new final frame at 480 x 270 at its true size. Finish times on this machine
(shared with a Blender render): 21 436 s, 11 144 s, 14 227 s.

### What the maker still sees wrong (not a review)
- 21: the edge-on limb glow low in the frame contradicts the pole-on view of the Earth above it; the night half of the Earth
  merges into the dark field; the Sun is a small disc with a weak glow; the eyebrow floats alone at the top; the lower right
  quarter is empty; 'stars invented' is not on screen (no allowed string for this shot).
- 11: still reads as a chart on a gradient; the slots at frame 0 look like empty boxes; the passing counts are not plan
  strings; the lift onto the first block has under 1 s before the cut; the short bar label is far from its tiny bar.
- 14: the section is flat stripes with arrows on top; the hero, heading and scale label are stacked tight; 'schematic, not to
  scale' is small at 480 x 270; the arrows are thin lines, not objects; air, sea and core show no motion of their own; the
  ground plate and the diagram drift apart by up to about 6 px at the end of the push.
- All: no automatic check yet that the camera keeps content out of the corner-tag box and the caption zone (chosen by hand);
  finishing is about 0.8 to 1.6 s a frame; the other fifteen shots are not finished.

What changed, by shot (review defects fixed in brackets):
- 21: pole-on lit Earth inset turning with the mark (D14 flat disc); Sun as a glow with `not to scale` beside it from its
  first frame (D14 unscaled Sun); invented stars moved to the moving ground; eyebrow title; '24 h' as the hero figure in amber,
  '23 h 56 min' in figure style with smaller units; camera pushes in on the Earth through the turn and pulls back to the Sun
  when the Sun line arrives; Earth, star and Sun on screen from frame 0 or the title cue (D03 opening).
- 11: lit bars with depth on G-deep, both empty slots and the zero rule from frame 0 (D03, K2); on 'twenty-four' the long bar
  divides into 24 blocks each the length of the short bar while the hero counts them (K6, D33: no brace from zero); on
  'equator' a copy of the short bar lifts onto the first block; camera pulls back as the long bar grows and pushes in at the
  end. The passing counts '1 x' to '23 x' (about 45 ms each) are not plan strings: flagged for the reviewer.
- 14: rows in plan order air, sea, ground, core, each in its band of the G-horizon section (D10 order, D11 empty box); on
  'hand' air, sea and core each give the same share and the ground arrow grows by their sum (D10 nothing handed back);
  'ground: stopped' fades as the ground arrow starts (D10 contradiction); `schematic, not to scale`.

## Earlier: tranche 3 work (same 18 shots, measured timing, partial kit fixes)

Made by the vector worker, 17 December 2026 (tranche 1: six shots; tranche 2: composition pass on those six, plus twelve new shots on the improved kit). Nothing here is accepted or verified; an independent reviewer judges the frames. Text only (no LaTeX), DejaVu Sans, no generative model, no GPU, no network.

## Render
```
./render.sh 9                      # video, no audio -> $VECTOR_OUT (default /tmp/claude-0/s/225564268549/scratchpad/render/vector_out)/shot-09.mp4
./render.sh 9 --still 0.5 4 8.3    # PNG frames at those seconds, no video
./render.sh 9 --scale 0.5          # half-size preview, same layout
./render.sh 9 --check              # validate spec + layout only
./render.sh 9 --transparent        # QuickTime Animation (qtrle, argb) .mov with real alpha -> shot-09-alpha.mov; ambient dots and stars left out
python3 retime.py [--check]        # set duration and cue times from the measured timing file; --check exits 1 if a spec is stale
```
Python with manim: `VECTOR_PY` (default the scratch render venv). Tests (no manim needed):
`/tmp/claude-0/s/225564268549/scratchpad/venv/bin/python -m pytest -p no:cacheprovider --basetemp=<scratch> tests`.

Frame: the plan's Basis gives 24 fps for moving clips and 1920 x 1080 as the clip minimum (stills up to 3840 x 2160); it states no separate master size. Lane default: 1920 x 1080, 24 fps (`tokens.py`; `--scale 2` gives 3840 x 2160 with identical layout).

## Files
`tokens.py` constants (frame, palette, text roles, safe box) · `kit.py` Ctx, reveal/cue animations, corner tag, lower third, credit line, arrow/bar helpers, render-time checks · `templates.py` T3 (glyph, newton, spin, cell, tiles, tides variants), T4, T5, T6, T7 (ratio, speeds, zoom, sum, moon, daybars, timescale, line variants), T9 builders · `scene.py` · `render.py`/`render.sh` · `spec.py` validator · `shots/shot-NN.json` · `tests/` · `evidence/tranche1-contact.jpg` (the before picture: six shots, old kit) · `retime.py` · `evidence/tranche3-contact.jpg` (all 18 built shots, four frames each, current kit and timing) · `evidence/tranche2-contact.jpg` (all 18 shots, four frames each: first cue, middle, last cue, final frame; the "shotNN t=" stamps exist only on this sheet, never in the render).

## Spec format
One JSON per shot. Keys (anything else is refused): `shot, template, duration, case_tag, plan_row, plan_text, strings, cues, params, chart, timing, notes, credit`.
- `plan_text`: every string the plan allows on screen for that shot (copied from table 2). `strings`: key -> text actually shown; each must be in `plan_text`, each must be shown by a cue (or be the case tag). The scene looks text up by key; no text or number is in Python. After building, the strings really put on screen are checked against `plan_text` again.
- `cues`: `{t, anchor, action, text?, args?, dur?}`. `t` in seconds from shot start at 150 words a minute. Retiming to measured word times = edit the `t` values only (keep order; `t + dur` must be within `duration`; the validator refuses otherwise). `pulse` actions are highlights and do not count as a change.
- Refused: unknown key, missing/invalid case tag, cue beyond duration or out of order, string not in plan, unknown action for the template, chart axis not from zero without a `zoomed_label` string, a gap over 5.6 s between counted changes (plan pacing rule).

## Layout rules (tranche 2) and why
Measured, not guessed: a Manim font unit is 1.367 px of capital height at 1080p, so the kit sets sizes in roles (hero 64, title 46, heading 40, label 36, note 32, tag 28, credit 26).
- Grid inside the safe box (|x| <= 6.3, |y| <= 3.5 units): tag zone top-left, one title line at the same place in every shot (y 2.4), main block between y 1.75 and -2.95, footer line at -3.2. Every shot uses the same title place so the eye does not hunt.
- Text: body labels and facts have a capital height of at least 3.2 per cent of frame height (about 35 px), small credits at least 2.2 per cent. Floors are `CAP_BODY_MIN`, `CAP_CREDIT_MIN`; the render-time check reads every text object and fails below them.
- Fill: at the shot's final cue the union bounding box of all content (corner tag, credit line, ambient dots and stars excluded) must span at least 70 per cent of the safe width and 60 per cent of its height, and its centre must be within 8 per cent of the frame centre horizontally unless the spec declares `"layout": "two_column"` (shots 17 and 33). Reason: the first tranche left the main picture small in one quarter of the frame. `render.py N --check --report FILE` writes the measured numbers; without `--report` a violation stops the run. The same rule is a test for all 18 shots.
- Line weights: axis 5, outline 5, line 7, arrow 10, thin 3 px-units, so they survive a phone-sized frame. Labels sit next to what they label (left/right label helpers, ratio brace under the pair it measures).
- Motion: every entrance is an eased fade with a short travel (0.25 unit), run clamped to 0.4 to 0.6 s; no pops. Fades-out and dims are lazy (they capture the opacity when they start) because Manim starts every animation of a group at time 0.

## Composition pass on the first six (measured)
The old kit had no fill metric, so "before" is a pixel bounding box of the frame at the last cue (tag and credit zones masked) and "after" is the kit's own union box. The two are not the same instrument and the pixel box includes the title and footer, so it overstates the old fill; what changed most is the size of the main block, which the box does not show.
| shot | before W / H | after W / H (centre offset) |
|---|---|---|
| 09 | 0.98 / 0.90 | 1.00 / 0.79 (0.000) |
| 11 | 0.94 / 0.81 | 0.94 / 0.79 (0.000) |
| 17 | 0.92 / 0.96 | 0.96 / 0.91 (+0.003, two column) |
| 20 | 0.87 / 0.85 | 0.98 / 0.64 (0.000) |
| 21 | 0.95 / 0.95 | 0.86 / 0.77 (+0.042) |
| 60 | 0.97 / 0.81 | 0.98 / 0.84 (-0.008) |
Changes: bigger label roles; shot 09 glyphs scaled 1.25 with an arrow grown from each glyph then travelling east, a better person glyph, a longer 'east' arrow tied to the ground bar; shot 11 bars and brace re-spaced; shot 60 chart enlarged; shot 20 tiles on the grid with the case tag settling into the corner at 28 units; shot 21 stars kept clear of labels.

## Other style choices

Dark slate ground, soft off-white ink, quiet grey structure; amber for the day-excess chart (plan), teal reserved for shot 63, sky blue for motion/direction arrows, warm yellow for the Sun. Hues differ in lightness as well as colour (colour-blind safe; contrast of every text colour on the ground checked >= 4.5 in tests). The contract names no numeric legibility threshold: the floors above are the lane's own. The render-time check also fails on text outside the safe box or overlapping other text on screen at the same time. Bars grow from zero; no flashes. Corner tag top-left (kit constant; compositing may move it). Cards (T9) carry a very faint dot field drifting slowly and constantly.

## Measured timing (retime.py)
`production/audiovisual/earth-stops/timing/timing-v1.json` (sha256 recorded in every spec as `timing_sha256`, now d9cad2cf0a7c...) gives each shot's frames. `duration` = frames / 24 written floored to four decimals (Manim makes ceil(duration x 24) frames, so rounding up gives one frame too many); `frames` is stored beside it. A spoken cue (anchor is a word) moves to the start of that word (the repeat nearest the plan's 0.4 s per word); an unspoken cue (anchor "t") keeps its plan offset, scaled with the shot if order or tail would break. The 150-wpm values stay beside them as `t_plan`, `dur_plan`, `duration_plan`. A cue that shows text is held back so at least 2.1 s remain (0.6 s entrance + 1.5 s fully visible, K3); the spec validator refuses a later one. A spoken cue whose anchor is not a word of its shot is refused (look proof v5, review VT-01): `retime()` raises `ValueError` naming the shot, the cue and the anchor, and `retime.py` and `retime.py --check` exit 1 without writing anything; only a cue that carries `"unmeasured_ok": "<reason>"` in its spec is kept at its plan offset, and it is then listed under `unmeasured_cues` and named in the spec's `timing` note. `retime.py --check` exits 1 if any spec is stale. Shot 39's tag cue is pinned to frame 0 (anchor "t") on purpose: the plan puts it at 0.0 on 'one', which at measured timing is 0.215 s.
Frame check: all 18 videos rendered, ffprobe frame count equals `frames` for every shot (0 mismatches): 06 271, 09 194, 10 248, 11 169, 12 165, 14 279, 17 278, 20 205, 21 267, 25 156, 30 361, 32 168, 33 338, 35 293, 39 286, 51 382, 60 371, 62 146.

## Measured render times (this machine, shared with the Blender render, 1920 x 1080, 24 fps, one at a time, niced; wall clock incl. ffmpeg)
06: 12 s · 09: 8 · 10: 11 · 11: 9 · 12: 9 · 14: 8 · 17: 7 · 20: 11 · 21: 10 · 25: 5 · 30: 12 · 32: 7 · 33: 14 · 35: 18 · 39: 10 · 51: 13 · 60: 16 · 62: 7.

## Transparent render
`render.sh N --transparent`: transparent background, ambient dots and stars left out (they are registered `ambient`). Container: QuickTime .mov, codec qtrle (Animation), pix_fmt argb. Checked on shot 62: 146 frames, a decoded frame has alpha 0 to 255 and 84 per cent fully transparent pixels. ProRes 4444 was not used (the Manim 0.22 transparent path writes qtrle). Only shot 62 was checked.

## Text layout: plain hyphen (opt-in)
All text is drawn and measured with tabular figures (tnum), which also widens a hyphen (about 31 px against 22 px at label size). `pictures.plain_hyphen()` (a context manager; or `pictures.set_plain_hyphen(True/False)`, which returns the previous setting) is OFF by default, so every existing spec is unchanged.
With it ON a hyphen between two letters is drawn and measured without tnum (`_pieces`, shared by `_advance` and `Layer._paint`, so boxes stay true); digits, a hyphen between digits, a minus sign and everything else keep tnum.
A builder uses it for a shot whose spec carries `"plain_hyphen": true`: `with pictures.plain_hyphen(bool(spec.get("plain_hyphen"))): ...` around the measuring and drawing. No vector spec turns it on.

## Fix pass 5: roll-out 2 fixes (18 December 2026; maker's state, nothing here is accepted)
Ordered by the root from reviews A, B and C of roll-out 2. New clips are in scratch `look/rollout2/clips-fix4/` (nothing overwritten); specs stay matched to timing-v5. Shots 28, 41, 58, 09, 25, 30, 32, 60, 17 and 35 stand as accepted clips and were not rebuilt. Eleven were rebuilt: 22, 38, 44, 47, 48, 52, 55, 63, 65, 06, 20.

Rules applied to every rebuilt clip: the base picture is complete at frame 0 (whatever stood at 0 is the base: no fade-in of the first marks), and the camera is one eased curve over the shot, `finish.camera` = two keys (t 0, scale 1.0) to (end, scale 1.025, look 0.1/-0.1), so there is no change of speed at cue 1. Shots 06 and 20 use the same two keys with no look shift: the look shift put 06's bus arrow outside title-safe and 20's card within 40 px of the tag.

| id | shot | what changed |
|---|---|---|
| M22-1, M22-2 | 22 | the orbit arrow is a loop round the Sun marker at the `circle` cue (Earth's path round the Sun); the note "sped up, not to scale" stands from the `sun` cue |
| H38-1, M38-1 | 38 | the interior is a lit, textured, curved cut-away (crust, mantle with slow shimmer, outer core streaming along the columns, inner core, light falloff); labels "liquid iron", "columns", "axis" are words of narration passage 8 |
| M44-1 | 44 | note "exaggerated, not to scale" for the tide ellipse |
| M47-1 | 47 | note "not to scale" with the 3.8 cm label |
| H48-1, M48-1, L48-1 | 48 | the Moon keeps orbiting to the last frame (speed eases to 14 degrees a second, never zero); the inward step is 44 px (was 16); "exaggerated" fades in with its leader; the word stands at the left of the orbit so its leader never crosses the Earth |
| M52-1 | 52 | the first card carries the plan row's whole sentence ("would have to take that spin away") |
| H55-1, M55-1 | 55 | "a faster collapse" (script v7.5 change C30 removed "only"); rock, sea and poles labelled; "the rock keeps pace" is led to the rock and leaves before the collapse starts |
| M63-1, M63-2 | 63 | the numeral 2 on the axis at the dashed line; "a little under 2" at the end of bar A with a leader; label B nearer bar B than bar A |
| M65-1, L65-3 | 65 | the courtesy line is the whole `attribution` of rights row nasa-iss071e067117, word for word, built from the row by code (`rollout2.iss_credit`); lines enter at 0, 0.6, 1.3, 2.0 and 2.7 s so each is on screen for 4 s or more of the 8 s |
| V84, VC1 | 06 | the passenger's forward drift leaves a ghost ring and a trail on screen after the motion; the sea arrow and label sit 30 px lower, clear of the sea line |
| V89 | 20 | the globe sits 140 px further right so the card clears its glow |

Not done or not seen: no clip was watched in motion by the maker; the Moon's motion in 48, the interior shimmer in 38 and the ghost in 06 were checked on stills and by tests only. The ghost in 06 is small at 390 px. Contract and rights records were not touched.

## Fix pass 6: five diagram clips (18 December 2026; maker's state, nothing here is accepted)
Ordered by the root after two independent reviews of fix pass 5. New clips are in scratch `look/rollout2/clips-fix6/` (nothing overwritten); specs stay matched to timing-v5; no numeric factor was added; the pass-5 strings are adopted as plan strings. Shots 38, 44, 47, 55, 65 and 20 are accepted as clips and were not touched: `test_accepted_clips_still_produce_the_same_drawing_commands` pins one sampled frame of each by drawing-command hash.

| id | shot | what changed | maker's measurement |
|---|---|---|---|
| M22-2 | 22 | the loop round the Sun is gone. At the `circle` cue a small panel tagged 'schematic' shows the Sun fixed at the centre, a dashed orbit ring and an Earth dot moving counter-clockwise (seen from above the Sun) with an arrowhead on its path; one label, 'Earth circles the Sun'. 'sped up, not to scale' stays. The panel sits inside title-safe, clear of the star ring, the tag and the other labels | framing and label-gap tests pass on every frame; looked at as a 390 px still |
| L22 | 22 | the Sun marker has a dark disc under it, so it no longer merges with star dots (frames 96 to 120) | looked at on a still at frame 110 |
| V84 | 06 | the bus appears only after `air` and `sea` have finished fading (gone at 8.25 s, bus fading in 8.25 to 8.6 s) and sits inside title-safe; it is drawn 1.45 times larger; passenger 140 px forward at 1920, ghost ring and trail with arrowhead hold to the last frame. Bus and passenger are on screen and still relative to each other for 1.09 s before the brake (brake not earlier than the word `bus`, as ruled) | last frame: displacement 140 px = 28.4 px at 390; ghost ring 76 px across = 15.4 px at 390; passenger dot 52 px = 10.6 px at 390. Frame of largest speed (frame 234 at 24 fps, 436 px/s at 1920): displacement so far 26.6 px = 5.4 px at 390 |
| M48 | 48 | the Moon's glow stays clear of the tag line on every frame; the 'exaggerated' leader ends on the lag-angle arc between the bulge axis and the Moon (with a tick on each axis), from entry to the last frame; the spin-up arrow hugs the limb | Moon centre to the tag-line box at least 88.6 px (least at f135); leader tip to the Moon centre at least 91.9 px (least at f240) |
| M52-2 | 52 | 'would have to take that spin away' holds at full brightness | 1.58 s (3.79 to 5.33 s); cues unchanged |
| M63-2, M63-3 | 63 | label B sits nearer its own bar than bar A; the axis title is on its own line with the numerals ('0' at the origin, '2' at the dashed line) in a row above it | final frame, from the render: gap above label B about 42 px, below about 10 px (ratio about 4 to 1); numerals clear of ticks and title |

Not done: L63-2 (the marker label on a row of its own) was not cheap; the spin-up arrow's attachment in 48 was judged on stills only. Shot 06's block enters from the left edge as in earlier passes, so 33 early frames have bright pixels in the 60 px side margin (the plan's entering block; nothing else). No clip was watched in motion by the maker.

## Fix pass 7: shots 48 and 22 (18 December 2026; maker's state, nothing here is accepted)
Two small jobs after the fix pass 6 review. New clips are in scratch `look/rollout2/clips-fix7/` (only 22 and 48; nothing overwritten, the fix-pass-6 build of 22 stays the accepted clip unless the new one passes a narrow re-check). Shots 06, 52, 63 and the other accepted clips were not rebuilt.

| id | shot | what changed | maker's measurement |
|---|---|---|---|
| M48-3 | 48 | the word `exaggerated` stands above the orbit (it was at the left of the orbit, where the Moon passes). Its leader leaves the foot of the word, follows the orbit on its outside as a thin line and runs in along the radius of the lag arc's middle, so it meets the arc from outside and crosses neither the bulge nor the Earth. The Moon is always ahead of the arc, so it never meets the leader | walked on every frame the word is visible: Moon centre to the word's box at least 190 px (least at f153), to the leader's foot at least 218 px, to the leader's whole line at least 90 px (about 60 px beyond the Moon's glow; least at f283); the test requires 40, 40 and 30 px beyond a 28 px glow |
| L48 (b) | 48 | the lag arc, its two ticks and the arrowhead are drawn thicker (4.5 px lines, was 3) | judged on a 390 px still only |
| L48 (a) | 48 | NOT changed: the spin-up arrow stays below and parallel to the Moon's arrow. Moving it risks the Earth-limb and Moon clearances, so it was left | |
| contract wording | 22 | the arrow label string `east` is now `eastward`; the three cue-timed pieces read 'a little less than one degree a day', 'eastward', 'against the fixed stars'. The longer word ran 5 px past title-safe, so only that label moved 20 px left | frames match the fix-pass-6 build until f237 (the label's cue); after that, of the pixels that differ by more than 40 luma levels 325,080 are inside x 1536 to 1806, y 455 to 502 (the label) and 252 in all (at most 27 on a frame) lie elsewhere, which is encoder drift |

Tests added: `test_48_moon_track_keeps_clear_of_the_word_exaggerated_and_its_leader_on_every_frame` (walks every frame) and `test_22_arrow_label_reads_eastward_so_the_three_pieces_give_the_contract_label`.

## Fix pass 8: shot 48, the word `exaggerated` without a leader (18 December 2026; maker's state, nothing here is accepted)
Change of method after three leader designs failed review (M48-4: the leader round the orbit read as a trail or a second orbit; M48-5: the word stood on the tag line's row). New clip in scratch `look/rollout2/clips-fix8/` (shot 48 only). The Moon's path, speeds, inward step, spin-up arrow, tag line and cues are unchanged.

| id | what changed | maker's measurement |
|---|---|---|
| M48-4 | the leader, the elbow, the lag arc and its ticks are gone. The lag is a translucent amber wedge (the only amber in the shot) between the bulge axis and the Earth-Moon line, with an edge line on each radius; it travels with the Moon and grows with the `tides` cue. It runs from 64 px from the Earth's centre to the bulge's tip (186 px) on the bulge axis and to 160 px on the Earth-Moon line | wedge to the Moon's glow at least 46 px on every frame (least at f303; the ruling asked 45); at 390 px the wedge is about 25 px deep and about 19 px across |
| M48-5 | `exaggerated` is the key of the wedge: a small amber swatch of the same shape with two edge lines, then the word in amber, fixed at the left of the orbit level with the planet's centre (key box x 395 to 836, y 556 to 613) | Moon glow to the key at least 46 px (least at f206; 40 asked); key right edge 74 px left of the dashed orbit's leftmost point; 287 px below the tag line's box and 126 px below `runs backwards`; inside title-safe; nowhere near the caption zone |

Deviation to note: the ruling asked the wedge to start just outside the limb. With the Moon at its inner radius (236 px) and a 45 px margin from its glow, the wedge can reach only 160 px from the centre, which is 10 px beyond the limb, so a wedge starting at the limb would be about 2 px deep at 390 px. It therefore starts inside the planet (64 px from its centre) and is translucent over the surface.

Tests: the two leader tests of passes 6 and 7 are replaced by `test_48_moon_keeps_clear_of_the_tag_line` and `test_48_the_lag_is_an_amber_wedge_keyed_by_the_word_and_nothing_is_a_leader` (every frame: key and wedge clearances, key inside title-safe and off the tag line's row, the wedge's edges are the bulge axis and the Earth-Moon direction, no leader/elbow/arc/tick element). `pictures.py` gained an optional `fill` (and `fill_only`) on a closed line primitive.

## Built / not built
Built (18): T3 06, 09, 14, 33, 35, 62 · T4 60 · T5 17 · T6 21 · T7 10, 11, 12, 25, 30, 32, 39, 51 · T9 20. NOT built in this pass (no time after the kit work; no spec exists): T3 54 is a plate shot; T4 63; T5 38, 55; T6 22, 28, 44, 47, 48; T9 41, 52, 58, 65. Shot 58 (1.92 s) was therefore not built and it is not known whether it reads in that time. Plate shots (T1 Plate + overlay), not built here, listed: 54, 16, 18, 19, 37, 43, 45, 46, 49, 50, 57; each needs the Blender plate and a T2/T8 overlay or inset made against the plate camera.

## Plan vs contract (contract followed; also noted in each spec's `notes`)
- Shot 09: the brief says cosine curve; in the plan that is shot 08 (a plate inset). Built the glyph row of the plan row and contract es03.
- Shot 17: plan 'about a 22-hour day', contract 'about 22-hour day'; contract used.
- Shot 10: the contract's longer wind label ('fastest wind NASA lists for today's Earth: 100 m/s') used; the plan cue is shorter. The bracket comes before the wind bar as in the plan; the dashed mark stands for 100 m/s.
- Shot 25: contract 'the Sun's drift' vs plan 'the same drift'; contract used. Bar lengths are schematic and unlabelled.
- Shots 30, 33, 35, 39: text per contract where the wording differs from the plan row.
- Shot 06: the force arrow on the block points west (a force on a block, not on air or sea); the ground bar is unlabelled.
- Shot 14: arrows drawn straight east, not "turning".
- Shot 51: the sentence runs over five rows with a typeset superscript for 10^29; the raw string is still registered for the string check.

## Review defect table (review-tranche2-20261217.md; maker's disposition, not acceptance)
Kit items: K2 (base picture from frame 0) NOT done; K3 dwell DONE (spec rule plus render-time check, at measured timing, all 18 pass); K4 clearance DONE (text/line/arc, tag, 12 px; ring-mark and emphasis underline are exempt on purpose); K5 colour grammar NOT done; K6 ratio idiom NOT done; K7 reading grammar NOT done; K8 'not to scale' NOT done (the plan has no such string for shots 21, 25, 62, so those need a plan change, nothing was invented); K9 DONE in part (roles raised: note 34, tag 32, credit 30; not checked on a phone-size render).
| id | disposition |
|---|---|
| D01 06 bus brake short | not fixed (not reached) |
| D02 06 'east' labels | not fixed |
| D03 empty openings | not fixed (needs K2) |
| D04 09 east arrow under nothing | not fixed |
| D05 09 'same starting speed' late | partly: retimed to measured word time; still on the title line |
| D06 10 strike line | fixed: replaced by an amber word and an amber underline (no strike) |
| D07 10 wind label on axis, brace | label moved off the axis (fixed); brace still spans the bar from zero (not fixed) |
| D08 12 zoom box | not fixed |
| D09 12 unlabelled bar | not fixed |
| D10 14 'ground: stopped' vs east arrow | not fixed |
| D11 14 empty box | not fixed |
| D12 17 spin arrow touches tag | fixed: body smaller, arrow lower, clearance check passes; right half still empty early (not fixed) |
| D13 20 pulse on empty box; bold tag | not fixed |
| D14 21 flat disc / no 'not to scale' | not fixed (no allowed string) |
| D15 25 drift drawn 15 per cent | not fixed (needs true-scale redraw) |
| D16 25 reading order | not fixed |
| D17 30 unscaled bars | not fixed |
| D18 32 discs unlabelled | not fixed |
| D19 33 rising arrow horizontal | not fixed |
| D20 33 rings, NOAA label break | ring and arrow clearance fixed (rings smaller, arcs moved); label break and wordless rings not fixed |
| D21 33 textbook cell | not fixed (accuracy note only) |
| D22 35 tile hole, dim tiles | dashed empty slots added (fixed in part); dim level not changed |
| D23 39 empty bar, still run | not fixed |
| D24 39 '30,000 years' unreadable | fixed: end marker held back by the K3 rule, so it is fully visible at least 1.5 s; tag pinned to frame 0 |
| D25 51 'J' set high, short 'at the 2024 rate' | not fixed; the line now arrives at measured time with the K3 tail |
| D26 51 lone '=' | not fixed |
| D27 60 'since around 1820' late | fixed: K3 pulls it to 13.5 s of 15.5 s; 'not exactly' jump and amber '86,400 s' (D28) not fixed |
| D28 60 amber '86,400 s' | not fixed |
| D29 62 title late, off title line | fixed: title at the shared title place (earlier defect) and held back by K3 so it is visible about 2 s |
| D30 62 arcs cross | fixed: brake arc on its own radius and angle, clearance passes; Moon 'not to scale' not fixed (no allowed string, blocked on a plan change) |
| D31 colour grammar | not fixed |
| D32 phone legibility | partly (K9 role sizes); not measured on a 480 x 270 render |
| D33 11 ratio idiom | zero rule overshoot shortened; brace idiom not changed (not fixed) |

## Known weaknesses (maker's own list; nothing here is accepted)
- Shot 10 strike, shot 20 pill clipping, shot 62 title place and centring, shot 35 left-heavy row, shot 33 label gap: changed this pass (see the table); the frames were looked at as stills only.
- Not fixed: everything marked so in the defect table above, in particular the K2 empty openings and the unlabelled exaggerations in shots 21, 25 and 62.
- Fill rule remains a bounding box; shot 62 fill width is 0.756 (floor 0.70).
- Shots 17 and 21 are plain schematics. Shot 09 glyphs are simple.
- Not looked at on a phone; legibility is judged from full-frame stills and the cap-height rule only.
- Transparent render checked on one shot only.
