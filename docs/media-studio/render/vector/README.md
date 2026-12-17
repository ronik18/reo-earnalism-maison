# Vector lane (Manim, deterministic): tranche 1

Made by the vector worker, 17 December 2026. Nothing here is accepted or verified; an independent reviewer judges the frames. Text only (no LaTeX), DejaVu Sans, no generative model, no GPU, no network.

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
`tokens.py` constants (frame, palette, text roles, safe box) · `kit.py` Ctx, reveal/cue animations, corner tag, lower third, credit line, arrow/bar helpers, render-time checks · `templates.py` T3, T4, T5, T6, T7, T9 builders · `scene.py` · `render.py`/`render.sh` · `spec.py` validator · `shots/shot-NN.json` · `tests/` · `evidence/tranche1-contact.jpg` (24 frames from the rendered mp4s: first cue, middle, last cue, final frame).

## Spec format
One JSON per shot. Keys (anything else is refused): `shot, template, duration, case_tag, plan_row, plan_text, strings, cues, params, chart, timing, notes, credit`.
- `plan_text`: every string the plan allows on screen for that shot (copied from table 2). `strings`: key -> text actually shown; each must be in `plan_text`, each must be shown by a cue (or be the case tag). The scene looks text up by key; no text or number is in Python. After building, the strings really put on screen are checked against `plan_text` again.
- `cues`: `{t, anchor, action, text?, args?, dur?}`. `t` in seconds from shot start at 150 words a minute. Retiming to measured word times = edit the `t` values only (keep order; `t + dur` must be within `duration`; the validator refuses otherwise). `pulse` actions are highlights and do not count as a change.
- Refused: unknown key, missing/invalid case tag, cue beyond duration or out of order, string not in plan, unknown action for the template, chart axis not from zero without a `zoomed_label` string, a gap over 5.6 s between counted changes (plan pacing rule).

## Style choices
Dark slate ground, soft off-white ink, quiet grey structure; amber for the day-excess chart (plan), teal reserved for shot 63, sky blue for motion/direction arrows, warm yellow for the Sun. Hues differ in lightness as well as colour (colour-blind safe; contrast of every text colour on the ground checked >= 4.5 in tests). Facts are set at 28 to 44 Manim font units (capital height 3.4 to 5.7 per cent of frame height); case tag 26; credit 22 (2.6 per cent, never carries a quantity). The contract names no numeric legibility threshold: these floors are the lane's own. Safe box about 6 per cent each side; render-time check fails on text outside it or overlapping other text on screen at the same time. Elements fade in over 0.4 to 1.0 s starting at the cue (opacity/eased, small rise or slide only where nothing else moves the same object); bars grow from zero; no flashes. Corner tag top-left (kit constant; compositing may move it). Cards (T9) carry a very faint dot field drifting slowly and constantly.

## Measured on this machine (4 CPUs, 1920 x 1080, 24 fps, one at a time, other worker rendering)
shot 09: 4.6 s · 11: 4.0 s · 17: 5.6 s · 20: 5.1 s · 21: 4.8 s · 60: 7.1 s (wall clock, includes ffmpeg). Video lengths are whole frames: 8.417, 8.000, 11.208, 7.000, 9.625, 12.000 s.

## Built / not built
Built: 09 (T3), 11 (T7), 17 (T5), 20 (T9), 21 (T6), 60 (T4). Not built: T3 shots 06, 14, 33, 35, 54, 62 (shot 06 needs a bus pictogram and block animation: new actions); T4 shot 63 (teal, same template); T5 shots 16, 18, 19, 37, 38, 55 (inset discs over plates, spin-down inset, fast-case inset); T6 shots 22, 28, 43 to 50, 57 (pole-on Moon/bulge/ring diagrams, satellite lap); T7 shots 10, 12, 25, 30, 32, 39, 51; T9 shots 41, 52, 58, 65. T1/T2 plates and T8 insets are other lanes' or later. Kit pieces ready but unused in this tranche: lower-third panel, credit line.

## Plan vs contract
- The brief calls shot 09 the cosine curve; in plan table 2 the cosine curve is shot 08 (a plate inset, T1+T2) and shot 09 is the car/boulder/person glyphs. Built as the plan row and contract es03 describe (glyphs). The cosine inset is not built.
- Shot 17: plan cue says label 'about a 22-hour day'; contract es04 says 'about 22-hour day'. Contract wording used.
- Plan gives no text for the centrifugal and spin arrows, so they are unlabelled.

## Known weaknesses
- Cue 11.6 of shot 60 leaves 0.4 s: 'since around 1820' appears in 0.4 s and the last frame is the first fully settled one.
- Shot 60: 'NASA, 2015' has no cue time in the plan; shown with the timeline at 7.6. The chart is modest in size beside the timeline.
- Shot 21 and 17 are plain schematics (flat disc, no map); no 'schematic' caption on 21 because the plan gives none. Star dots are a seeded scatter.
- Shot 09 glyphs are simple; person has stubby legs. Arrows float above rather than attach to the glyphs.
- Cue-time fades start at the cue, so an element is fully visible 0.4 to 1.0 s after its word.
- Not looked at on a phone; legibility is judged from full-frame stills only. Frame-difference stillness was not measured; pacing is checked on cue times, not pixels.
