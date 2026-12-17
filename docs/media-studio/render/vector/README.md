# Vector lane (Manim, deterministic): tranche 3 work (same 18 shots, measured timing, partial kit fixes)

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
`production/audiovisual/earth-stops/timing/timing-v1.json` (sha256 recorded in every spec as `timing_sha256`, now d9cad2cf0a7c...) gives each shot's frames. `duration` = frames / 24 written floored to four decimals (Manim makes ceil(duration x 24) frames, so rounding up gives one frame too many); `frames` is stored beside it. A spoken cue (anchor is a word) moves to the start of that word (the repeat nearest the plan's 0.4 s per word); an unspoken cue (anchor "t") keeps its plan offset, scaled with the shot if order or tail would break. The 150-wpm values stay beside them as `t_plan`, `dur_plan`, `duration_plan`. A cue that shows text is held back so at least 2.1 s remain (0.6 s entrance + 1.5 s fully visible, K3); the spec validator refuses a later one. `retime.py --check` exits 1 if any spec is stale. Shot 39's tag cue is pinned to frame 0 (anchor "t") on purpose: the plan puts it at 0.0 on 'one', which at measured timing is 0.215 s.
Frame check: all 18 videos rendered, ffprobe frame count equals `frames` for every shot (0 mismatches): 06 271, 09 194, 10 248, 11 169, 12 165, 14 279, 17 278, 20 205, 21 267, 25 156, 30 361, 32 168, 33 338, 35 293, 39 286, 51 382, 60 371, 62 146.

## Measured render times (this machine, shared with the Blender render, 1920 x 1080, 24 fps, one at a time, niced; wall clock incl. ffmpeg)
06: 12 s · 09: 8 · 10: 11 · 11: 9 · 12: 9 · 14: 8 · 17: 7 · 20: 11 · 21: 10 · 25: 5 · 30: 12 · 32: 7 · 33: 14 · 35: 18 · 39: 10 · 51: 13 · 60: 16 · 62: 7.

## Transparent render
`render.sh N --transparent`: transparent background, ambient dots and stars left out (they are registered `ambient`). Container: QuickTime .mov, codec qtrle (Animation), pix_fmt argb. Checked on shot 62: 146 frames, a decoded frame has alpha 0 to 255 and 84 per cent fully transparent pixels. ProRes 4444 was not used (the Manim 0.22 transparent path writes qtrle). Only shot 62 was checked.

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
