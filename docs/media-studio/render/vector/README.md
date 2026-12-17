# Vector lane (Manim, deterministic): tranche 2 (18 shots)

Made by the vector worker, 17 December 2026 (tranche 1: six shots; tranche 2: composition pass on those six, plus twelve new shots on the improved kit). Nothing here is accepted or verified; an independent reviewer judges the frames. Text only (no LaTeX), DejaVu Sans, no generative model, no GPU, no network.

## Render
```
./render.sh 9                      # video, no audio -> $VECTOR_OUT (default /tmp/claude-0/s/225564268549/scratchpad/render/vector_out)/shot-09.mp4
./render.sh 9 --still 0.5 4 8.3    # PNG frames at those seconds, no video
./render.sh 9 --scale 0.5          # half-size preview, same layout
./render.sh 9 --check              # validate spec + layout only
```
Python with manim: `VECTOR_PY` (default the scratch render venv). Tests (no manim needed):
`/tmp/claude-0/s/225564268549/scratchpad/venv/bin/python -m pytest -p no:cacheprovider --basetemp=<scratch> tests`.

Frame: the plan's Basis gives 24 fps for moving clips and 1920 x 1080 as the clip minimum (stills up to 3840 x 2160); it states no separate master size. Lane default: 1920 x 1080, 24 fps (`tokens.py`; `--scale 2` gives 3840 x 2160 with identical layout).

## Files
`tokens.py` constants (frame, palette, text roles, safe box) · `kit.py` Ctx, reveal/cue animations, corner tag, lower third, credit line, arrow/bar helpers, render-time checks · `templates.py` T3 (glyph, newton, spin, cell, tiles, tides variants), T4, T5, T6, T7 (ratio, speeds, zoom, sum, moon, daybars, timescale, line variants), T9 builders · `scene.py` · `render.py`/`render.sh` · `spec.py` validator · `shots/shot-NN.json` · `tests/` · `evidence/tranche1-contact.jpg` (the before picture: six shots, old kit) · `evidence/tranche2-contact.jpg` (all 18 shots, four frames each: first cue, middle, last cue, final frame; the "shotNN t=" stamps exist only on this sheet, never in the render).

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

## Measured on this machine (4 CPUs shared with the Blender render, 1920 x 1080, 24 fps, one at a time, niced; wall clock including ffmpeg)
09: 8.3 s · 11: 7.6 · 17: 8.5 · 20: 6.1 · 21: 5.5 · 60: 10.0 · 06: 11.3 · 10: 10.0 · 12: 8.0 · 14: 12.6 · 25: 5.7 · 30: 13.3 · 32: 8.9 · 33: 14.6 · 35: 18.3 · 39: 11.3 · 51: 6.9 · 62: 5.1. All eighteen rendered at 1920 x 1080, 24 fps, within one frame of the plan duration (frame rounding).

## Built / not built
Built (18): T3 06, 09, 14, 33, 35, 62 · T4 60 · T5 17 · T6 21 · T7 10, 11, 12, 25, 30, 32, 39, 51 · T9 20. Not built: T3 shot 54; T4 shot 63; T5 shots 16, 18, 19, 37, 38, 55; T6 shots 22, 28, 43 to 50, 57; T9 shots 41, 52, 58, 65. T1/T2 plates and T8 insets are other lanes' or later.

## Plan vs contract (contract followed; also noted in each spec's `notes`)
- Shot 09: the brief says cosine curve; in the plan that is shot 08 (a plate inset). Built the glyph row of the plan row and contract es03.
- Shot 17: plan 'about a 22-hour day', contract 'about 22-hour day'; contract used.
- Shot 10: the contract's longer wind label ('fastest wind NASA lists for today's Earth: 100 m/s') used; the plan cue is shorter. The bracket comes before the wind bar as in the plan; the dashed mark stands for 100 m/s.
- Shot 25: contract 'the Sun's drift' vs plan 'the same drift'; contract used. Bar lengths are schematic and unlabelled.
- Shots 30, 33, 35, 39: text per contract where the wording differs from the plan row.
- Shot 06: the force arrow on the block points west (a force on a block, not on air or sea); the ground bar is unlabelled.
- Shot 14: arrows drawn straight east, not "turning".
- Shot 51: the sentence runs over five rows with a typeset superscript for 10^29; the raw string is still registered for the string check.

## Known weaknesses (maker's own list; nothing here is accepted)
- Shot 10, last frame: a strike line sits over the word 'forecast' on the card and reads as an error, not emphasis; the plan's strike cue is kept but should be looked at.
- Shot 20: the bold case-tag pill clips slightly on its right edge when it settles into the corner.
- Shot 62: the Moon is a plain disc and the planet sits left of centre (centre offset +0.038, within the rule); the 'Tides' title sits right of centre to clear the arcs, which breaks the same-title-place rule for this one shot.
- Shot 35: tile text is centred line by line by hand; the tile row is left-heavy until the fourth tile arrives.
- Shot 33: 'a simple back-and-forth pattern' sits close under the long label.
- Shot 60: cue 11.6 leaves 0.4 s; 'NASA, 2015' has no cue time in the plan.
- Shots 17 and 21 are plain schematics. Shot 09 glyphs are simple.
- Cue-time fades start at the cue, so an element is fully visible 0.4 to 0.6 s after its word.
- Not looked at on a phone; legibility is judged from full-frame stills and the cap-height rule only. Stillness was not measured in pixels. The fill rule is a bounding box: it cannot tell a well-balanced frame from a frame with only the edges occupied.
