# Independent review: vector lane, tranche 2 (18 shots), 17 December 2026

Reviewer: an independent Claude sub-agent that did not make this work. No file was edited, nothing rendered, no provider called.

## What was reviewed
Repository HEAD b8d655bb. Specs (sha256 of `shots/shot-NN.json` as read):

| shot | spec sha256 | mp4 sha256 (first 16) |
|---|---|---|
| 06 | f8db6f650e4299d9b941bc24fbd61d8877ee2f33cda13d00fe742af72753c97a | 7a433018a966edf4 |
| 09 | 019a979a902b3f1f7f4cc7f294ccec9e52848e0c49c0e6a8b4e2605bffeb747c | 2808c0dc1a0bf690 |
| 10 | 624e577bdc622f422987e5b6ddb8d3353bab585061925b11d1ea56b49c2e7b41 | 803bd694519ca7c0 |
| 11 | 0b0b088913dc0852a707df8f7e507ba07b0eafc3a03f3a029c3dc55642cbc674 | 2e2758e786ba9973 |
| 12 | 47a9ef03c338b4cb7a2ef1afe09f82be12c705631d8c03b57e26261b0168fb77 | b06a14aa73e1879a |
| 14 | 7dd5aa2af112ea3f75bde205478ea07cfd36d83397c27ddf4a1646aee980bbbb | 679c2fb6474d5616 |
| 17 | db2999d2f57fee28a344cdb7760fe43f3d30a544656480be5afa392680bb59c6 | 46fbe39f0d335e1a |
| 20 | d3131bd280723ad868faf3fdcfaee530fd7570728bda886b24650623d1591191 | da6d84d0990e849d |
| 21 | 0782e664f706c29438de47185d96fda884a2de504fa5e2b5e80d3fe3cdd5ec99 | ec449d89f0997532 |
| 25 | dfe8d141f23016e43950eda26a0a3210b92053d885a4a25f95640468e7bf85d8 | 069808793df3b9d9 |
| 30 | e76cb9ed3b7579a9424b3926c0ff131784f03dbbca55d291c25f096d1691fd91 | a919f3401f8b1dc2 |
| 32 | 88a89c30151c86bf81bdf952d3171fbeb52aa72f2d0d401e517555512813684e | 33a358815273eb7f |
| 33 | 3e51bdce677cb5e61e309956f6a6aa97b9c9cda61ec6370f2901a08c04381010 | f73b9e765a52d7ec |
| 35 | e6be6cd9091b421cc0958ee8782a78b0714239891e528e18b97a24d342af0b25 | 3c1b47f91730c476 |
| 39 | f126d037ff29f39897ce79954e8afacfa5e8f6ffc45659e000aa425472c8de22 | a1f73f8535052b4a |
| 51 | 2437c4402faac3222447bb018388661a80735531ea698c4dff5c3845588027a1 | f180e874171d60e3 |
| 60 | 07f520cc1928305da3cd9eac92c5a5da5e5b6c7558c511ff38174a1c71af9254 | 1544b1d65eab500e |
| 62 | 1c7573b67d6a5dfbfb234a1adc8ac56872cecf4510a4fce73d863465ed3a4d3d | da5db6dbda6905d9 |

How: the existing renders (scratch `render/vector_out`, written 08:12 to 08:15, after the last spec and kit change at 08:10; not re-rendered; all 1920 x 1080, 24 fps, within one frame of plan length). 138 stills decoded at 1920 x 1080 (0.3 s, every cue + 0.75 s, last frame; 6 to 10 per shot) and inspected as contact sheets and full-resolution crops; 14 extra stills on shots 06 and 21 around their motion beats; every frame of all 18 videos (4,665) decoded at 480 x 270 grey to measure empty time (share of non-background pixels, tag zone masked) and still runs (max pixel change < 6/255); the 18 final frames viewed at 480 x 270. Bar lengths measured in pixels by colour on full frames. Judged against `script-v7-reading.md`, `direction-manifest-v4.md` (tables 1, 2, on-screen numbers) and `contract-v1.json` (es03 to es14), and, for standard, the private reference pack's master contract, section brief 02 and references S01, S02, R01 (ids only).

NOT checked: audio, sync to real narration (cue times are paper times at 150 wpm), compositing over plates, colour-vision simulation, text cap heights beyond spot checks (one line measured: source line in shot 39, 35 px ascender height), the render-time checks and tests in `tests/` (not run), any shot outside the 18, `sources.md` rows behind each figure (figures checked against script and manifest only).

## Summary table
| shot | accuracy | experience | worst defect |
|---|---|---|---|
| 06 | D01, D02 | BELOW | brake payoff is a 0.35 s twitch; no 'east' label left at the end |
| 09 | D04 | BELOW | 'east' arrow sits under the stopped ground, not on the glyphs |
| 10 | OK (bars 0.2148 vs 0.2151) | BELOW | strike-through makes the card read 'not a ~~forecast~~' |
| 11 | OK (24.4 : 1 measured) | BELOW | correct but a slide; 2.8 s of title only |
| 12 | D08 | NEAR | zoom box covers 6.4 % of the bar for a 0.33 % rise, unlabelled |
| 14 | D10 | BELOW | 'ground: stopped' stays while the ground gains an east arrow |
| 17 | OK | BELOW | right half empty 4.4 s; spin arrow touches the case tag |
| 20 | OK | BELOW | outline pulse round an empty box at 1.6 s |
| 21 | OK | NEAR | flat disc and dots; the one diagram whose motion explains |
| 25 | D15 | BELOW | Sun's drift drawn at 15 % of a day (true 0.27 %), no 'not to scale' |
| 30 | OK | BELOW | 3.8 s empty; bars with no reference or zero |
| 32 | OK (12.2 : 1 measured) | BELOW | discs unlabelled: which is the Moon, which Earth |
| 33 | D21 | BELOW | right-pointing 'rising' arrow breaks right = east; ends unlabelled |
| 35 | OK | BELOW | 4.2 s heading only; word tiles |
| 39 | D24 | BELOW | '30,000 years' on screen 0.8 s at the very end |
| 51 | OK | BELOW | text slide; 'J' raised against the line |
| 60 | D27 | BELOW | 'since around 1820' on screen 0.4 s |
| 62 | D29 | BELOW | 'Tides: the main brake' on screen 0.4 s; arcs cross |

Counts: high 5, medium 19, low 9. BELOW 16, NEAR 2, MEETS 0.

## Defects
D01 · 06 · 11.6-12.0 s · medium. The bus brakes at 11.6 and the shot ends at 12.0. Measured on 480 px frames: the passenger dot moves 15 px (60 px at 1080p) forward inside the bus in the last 0.35 s and ends inside it; the 'east' label of the bus fades as it brakes. Script: "like passengers when a bus brakes"; plan: "passenger dot keeps going east". The payoff of the analogy is not readable. Fix: start the brake at 10.8 (or let the dot's travel run 1 s into shot 07's head), move the dot clearly forward to the windscreen, keep 'east' on the dot.
D02 · 06 · whole shot · medium (accuracy against contract). es03 asks for "east to the right and arrows labelled 'east'". Air and sea arrows are never labelled 'east'; the block's 'east' goes at 4.4 and the bus's at 11.6, so the last frame has no 'east' at all. Also the ground the air and sea move over is an unlabelled thick bar with air above and sea below it (sea under the ground); three different ground lines are on screen. Fix: one labelled ground bar ('ground: stopped'), air and sea both above it, one persistent 'east' key arrow.
D03 · 06, 10, 21, 25, 30, 33, 35, 51 · opening · medium. Measured runs with under 2 % non-background pixels (tag masked): 06 0-2.2 s, 10 0-1.4, 21 0-1.5, 25 0-2.2, 30 0-3.8, 33 0-1.4, 35 0-4.2, 51 0-2.6; 11 (0-2.8) and 14 (0-2.4) are title or one box only. Nearly empty for over 1.5 s in eight shots. Fix in kit (K1).
D04 · 09 · 0-8.4 s · medium. The only 'east' arrow (290 px) sits below the ground bar, under nothing; it reads as the ground moving east, the opposite of the point (the ground has stopped). The ground carries no 'stopped' label. The three per-glyph arrows (equal length, correct) arrive only with the slide; glyphs move 1 unit (about 135 px) in 2.8 s, so the motion is a creep. Fix: label the bar 'ground: stopped'; put the 'east' key above the glyph row; make the slide 3-4 units.
D05 · 09 · 7.6-8.4 s · low. 'same starting speed' arrives in the last 0.8 s and is placed on the title line, so the top line means a heading in other shots and a payoff label here.
D06 · 10 · 10.4-10.8 s · high (looks broken, inverts meaning). An amber strike line through 'forecast' on the card 'A starting speed, not a forecast'. A viewer reads a correction: 'not a ~~forecast~~'. The plan cue says the word is struck out, but the card text already negates it. Fix: drop the strike; instead dim 'forecast' or underline 'starting speed'; raise with the principal as a plan correction.
D07 · 10 · from 4.4 s · medium. The wind label starts at x 164, the same column as the y-axis line: the 'f' sits on the axis (0 px gap, crop checked). The 'more than 4x' brace spans the whole equator bar from zero, so it reads 'this bar is 4x'; the dashed tick at the wind length is 10 px wide and easy to miss. The right end of the axis shows only 'm/s' where 465 would be. Fix: indent labels 20 px from the axis; draw the wind bar's length repeated 4.65 times along the equator bar, or bracket the difference; put 'm/s' under the axis title, not at its end.
D08 · 12 · 5.2-8.8 s · medium (misleading schematic). The zoom frame on the weight bar is 102 px of a 1,586 px bar (6.4 %), placed inside the bar's end; the rise is 0.33 % and is an addition beyond 100 %, not part of it. The spec note says the width is exaggerated; nothing on screen says so. The zoomed axis has four unlabelled ticks (0 and 0.5 only in the caption). Rise bar 447/670 of the zoom axis = 0.333 %: correct. Also 'per cent' and 'percent' in one frame (both are plan wording). Fix: put the zoom box just past the bar end with a '+' and caption 'zoom box not to scale'; label the zoom axis ends 0 and 0.5 %.
D09 · 12 · 0-3.2 s · low. A full blue bar with no label for 3.2 s ('weight at the equator' comes at 3.2).
D10 · 14 · 10.0-14.7 s · medium (contradiction on screen). 'ground: stopped' stays inside the ground box while an east arrow grows in the same box with 'spin is conserved'. Air, sea and core arrows keep full length (500 px each) throughout, so nothing is handed back; the plan's motion is "arrows hand a share back to the ground bar". Order is air, sea, core, ground from the top, so the core sits above the ground. Fix: shorten the three arrows as the ground arrow grows, dim 'stopped' to 'ground: picking up spin' only if the principal allows wording beyond the plan, else fade it; order the layers air, sea, ground, core.
D11 · 14 · 0-2.4 s · low. Only an empty box at the bottom of the frame.
D12 · 17 · 4.0 s on · medium. The spin arrow's top edge reaches y 142 against the case tag's bottom edge at y 145, in the same x range (crop checked): it touches the tag. 0-4.4 s the right half of the frame is empty (two-column layout with one column). The timeline has a 600-million-years marker at its left end and an arrow, but no 'today' end, so its direction is unstated. Fix: drop the diagram 40 px; bring the timeline in at 0 s, empty; mark the arrow end 'today' (wording needs plan approval) or show the marker on an unlabelled line with no arrow.
D13 · 20 · 1.6-2.4 s · medium. The 'outline pulse round all three labels' fires on an empty outlined box; the labels arrive at 2.4. It reads as a placeholder. The settled corner tag is bold while all 17 other tags are regular (no clipping seen on the last frame). Fix: pulse after 'air' arrives (still on 'whole' if retimed) or drop it; use the kit's regular tag face.
D14 · 21 · whole shot · low. The plan asks for a "top-down real Earth"; this is a flat disc (contract says "top-down diagram", so it meets the contract). The Sun sits inside the star field at three Earth radii with no 'not to scale' (only the angle is labelled). Direction of turn checked: counter-clockwise, one turn 2.0-4.0 s, then on to the Sun line by 7.4 s: correct.
D15 · 25 · 0-6.8 s · high (misleading chart, unlabelled exaggeration). Measured: today's spin 1,352 px, Sun's drift 238 px, sum 1,590 px: the drift is drawn as 15 % of the day. True: about 4 min of 24 h, 0.27 %, about 55 times smaller. Science brief hard gate: "no unlabelled time/scale exaggeration". Fix: caption 'not to scale' (or 'drift enlarged'); better, show the true sliver with a magnifier callout.
D16 · 25 · 0-2.0 s · medium. The first element is a 30 px yellow block appearing alone at the top right; reading starts at the wrong corner; label placement changes (above, above, below).
D17 · 30 · whole shot · medium. The day bar 'about 29.5 of our days' has nothing to compare against, so its length says nothing; the temperature bar is a flat grey box with no zero mark, so -178 to +117 does not show where freezing or 0 C is. 0-3.8 s title only. Fix: put a 1-day tick (Earth today) at the bar's start; mark 0 C on the temperature bar.
D18 · 32 · whole shot · medium. Grey and blue discs carry no 'Moon' / 'Earth' word; 'take the Moon only' (title line) and 'a sense of scale only' (bottom) split one sentence across the frame. Ratio checked: 1,416 / 116 px = 12.2. Fix: label the discs (needs plan approval, the plan has no such text) or place the discs inside the bar labels.
D19 · 33 · 8.0-12.8 s · medium. At the equator end the rising air is a horizontal arrow pointing right (radially outward on a quarter section). Every other shot uses right = east; here right = up. Fix: a curved up-and-over arrow at the equator end, or rotate the quarter so the equator is at the bottom and rising is drawn up.
D20 · 33 · whole shot · medium. Pole and equator ends are rings with no words; only the amber band and a white cap tell them apart. The NOAA label breaks after 'no' ('textbook picture: no / rotation, ...'). At the equator end two arrowheads and the ring overlap. Fix: 'pole', 'equator' in the credit role (plan amendment); break the label after 'picture:'.
D21 · 33 · accuracy · low. The drawing shows rising at the equator and sinking at the pole; the script says only "between the poles and the equator in a simple back-and-forth pattern". It is NOAA's textbook single cell (F-17.4), so consistent, but the sense of the loop is an unscripted detail.
D22 · 35 · 0-4.2 s and 8.8 s on · medium. Heading only for 4.2 s; four text tiles; after the 'rotation rate' tile moves, a tile-sized hole stays in the row and reads as a missing element; dimmed tiles are near-invisible on the phone frame.
D23 · 39 · 0-8.8 s · medium. An empty outlined bar for 8.8 s, frame fully still 5.4-9.0 s (3.6 s, longest still run of the 18). 'no motion in the core' repeats the tag's own words. The bar fills in bright blue, which reads as something growing while the words say fading. Fix: start the bar full and drain it ('fade away'), keep both end markers from the first frame.
D24 · 39 · 11.2-12.0 s · high (required number unreadable). '30,000 years' appears at 11.2 with a 0.5 s fade and the shot ends at 12.0. es09: the tag "from the first frame of the timescale bar, with the end markers '0' and '30,000 years'". Fix: show '30,000 years' with the bar at 0 s.
D25 · 51 · 12.4-13.2 s · medium. 'at the 2024 rate' is on screen 0.8 s; the energy line reads incomplete until then. In '2.14 x 10^29 J' the 'J' is set about 25 px above cap height, tight to the superscript, with no space and a letter 'x' for times: it looks like an error. Fix: '2.14 × 10²⁹ J' with a space and baseline J.
D26 · 51 · whole shot · low. A lone '=' at the left for 0.8 s (7.2-8.0) before its line arrives.
D27 · 60 · 11.6-12.0 s · high (required text unreadable). 'since around 1820' and its dot arrive at 11.6 in a 12.0 s shot: under 0.4 s, inside the fade. es14 requires the mark. At the same moment 'not exactly 86,400 s' jumps from the right middle to under the 1820 label. Bar checked: 2.0 on the 0-3 axis. Fix: show the 1820-2015 timeline complete at 7.6 and highlight 1820 at its word; keep 'not exactly' in one place.
D28 · 60 · 5.6 s on · low. '86,400 s' in the zoom note turns amber, the plotted-quantity colour, so the whole day reads as the plotted value. Frame still 4.5-7.7 s (3.2 s).
D29 · 62 · 7.2-7.6 s · high (required text unreadable). 'Tides: the main brake' fades in at 7.2 in a 7.6 s shot (0.4 s); it is also placed top right, off the title line. Fix: bring it in at 2.8 ('main brake') and hold.
D30 · 62 · 2.8 s on · medium (looks broken). The amber brake arc crosses the blue spin arc twice and covers the spin arrow's head (crop checked). The Moon is a grey disc with only 'biggest influence'; no 'not to scale' although the manifest says the Moon is labelled schematic. Fix: put the brake arc on a larger radius; label 'Moon' if the principal allows; add 'not to scale'.
D31 · all with bars (10, 11, 12, 25, 30, 32, 39) · low. Blue is the README's motion/direction colour and is also every bar; amber is the plan's colour for shot 60 and is also force, braces, rise, heat, brake, box outlines and 'not final'.
D32 · phone (480 x 270 finals) · medium. No longer comfortably readable: every case tag; 'zoomed: 0 to 0.5 per cent' (12); 'fastest wind NASA lists for today's Earth: 100 m/s' (10); the three-line NOAA label (33); 'Deguen and Lasbleis, lecture notes' (39); 'at the Moon's equator (NASA)' (30); 'excess over 86,400 s, milliseconds' and the zoom note (60); 'ground: stopped' (14); 'schematic, not to scale' (17); the dimmed tiles (35, by intent). Headlines, numbers in hero role and bar labels remain readable.
D33 · 11 · whole · low. '24 x' brace spans the escape bar from zero, read as 'this bar is 24x'; the 65 px ground bar arrives 2.4 s later. Ratio measured 1,592 / 65 = 24.5 (1 px rounding).

## Kit-wide findings (largest lift first)
K1. It looks like a slide deck. Flat rectangles, flat discs, one weight of DejaVu Sans, no depth, texture, lighting or camera; motion is fade-and-slide of whole items. Against S01 (illustrated, layered scene with labels integrated into the picture) and the brief's "camera movement should reveal meaning", every shot is BELOW. Lift: a real typographic system (display face for headlines, tabular figures for numbers, a units style), soft gradient ground and subtle glow, illustrated pictograms, the rendered Earth (or its alpha inset) in place of flat discs in 17, 21, 33, 62, and transforms (morph, grow, hand-off) rather than fades.
K2. Build the base picture at frame 0. Eight shots open nearly empty for 1.4-4.2 s (D03). Draw axes, ground, planet and empty bars under the title from the first frame; reveal only facts on cue.
K3. Minimum dwell for any required fact. Four required texts are on screen 0.4-0.8 s at a shot end (D24, D27, D29, D25) and the bus payoff 0.35 s (D01). Add a validator rule: a fact string must be fully visible at least 1.5 s, by early reveal or by carrying into the next shot.
K4. Collision check for non-text objects. Label on axis (D07), arrow on tag (D12), crossing arcs (D30), arrowheads in rings (D20): extend the render-time overlap check from text-text to text-line, line-tag and arc-arc with a 12 px margin.
K5. One colour grammar: blue = motion, one neutral data colour for bars, amber only for shot 60 and one accent for emphasis; no colour reused for force, brace and brake (D31).
K6. One ratio idiom: show 'N x' by repeating the short bar N times along the long one (10, 11, 32), not a brace on the long bar from zero (D07, D33).
K7. Fixed reading grammar: title line only for titles; labels always above-left of their bar; right = east everywhere (D16, D05, D19).
K8. 'Not to scale' caption as a kit component whenever a spec declares an exaggeration (D08, D15, D30).
K9. Phone floor: raise the credit and note roles so the case tag and source lines survive 480 x 270 (D32).

## Closest to the standard
- 21: the only diagram whose motion explains the idea (one turn to the star, a further turn to the Sun, labels landing on the beat); held back by flat shapes and the unscaled Sun.
- 12: the zoom panel is the right idea for a 0.33 % change and the rise is to scale; held back by D08.
- 32: clean, true 12 : 1 bars and a clear hero ratio; held back by unlabelled discs and slide look.

## Furthest from the standard
- 51: five lines of text and no picture for 13.2 s; the unit typesetting looks wrong.
- 35: 4.2 s of a heading on an empty card, then word tiles; nothing about winds is shown.
- 25: the one chart that misstates proportion (15 % for 0.27 %), unlabelled, opening on a lone block in a corner.
