# Independent review: look roll-out, half A (shots 62, 25, 10, 12, 32, 60, 30; fixes 14, 21), 17 December 2026

Reviewer: an independent Claude sub-agent that did not make this work. Written 2026-12-17T20:52Z. No repository file other
than this one was written; nothing was re-rendered, no provider was called, nothing was committed. Private reference
images are cited by id only.

Defect ids: the brief gives half A V49 to V79, but V49 and V50 are already taken in the v6 review (shots 11 and 14). To
avoid two meanings for one id, this review starts at V51.

## 1. What was reviewed and how
- Clips in scratch `look/rollout/clips/` (62, 25, 10, 12, 32, 60, 30) and `look/rollout/fix/` (14, 21). sha256 checked
  first: all nine equal the README "Look roll-out" table (`198506...`, `8d4d21...`, `007c22...`, `c94a7f...`, `7d1d36...`,
  `8e5998...`, `c56c2c...`, `9bf903...`, `7c0a95...`). ffprobe `-count_frames`: 140, 151, 234, 166, 167, 332, 380, 284,
  263 frames, each 1920 x 1080 at 24 fps, equal to the table (timing v3). Frame numbers are 0-based.
- Every frame decoded and measured by script (one process, `nice -n 10`): max luma in rows 929-1079 and outside x 96-1824;
  mean absolute frame difference (MAD) and the largest 8 x 8 block difference at 640 x 360; 99.5th-percentile luma of each
  label's box on every frame (fade-in against `timing-v3.json` word ends); planet turn direction by polar
  cross-correlation of the globe between frames; ground-dot track in 30; dark share of the title-safe area.
- Looked at: every 6th frame of all nine clips as 640 x 360 sheets; full size the last frame of each and event frames
  (62: 138; 25: 24, 150; 10: 228; 12: 162; 32: 102, 162; 60: 330; 30: 378, 137-139); 21 every frame 180-207 and 14
  every frame 206-232 at full size. 14 and 21 also diffed frame by frame against the v6 clips (`look/v6/raw/`).
- Judged against `look-spec-v1.md` sections 7, 8, 11; plan v4 table 2 rows 10, 12, 14, 21, 25, 30, 32, 60, 62;
  amendments 1 and 2 (3 and 4 do not touch these shots); `script-v7.4.md` wording via the timing words; the v6 scale.
- Reference ids compared, by attribute: R01, R04 (globe finish, colour), R05, R06 (night side), S01 (labels and arrows
  living inside one illustrated picture, hierarchy), S02 (motion that carries the subject).

All nine, every frame: caption zone max luma 95.7-106.7, outside x 96-1824 max 84.5-90.5 (both under 120). MAD max
1.36-2.81, medians 0.95-1.25; no global flicker. Every label measured is at 90 per cent or more of its level by its cue
word's end (worst: 60 `about 2 ms` 90 % at 70, word ends 70; 32 `a year` 98 % at 12, word ends 12). Every on-screen
string is a plan or amendment string. Planets turn counter-clockwise (62 +8.25 deg/s, 25 +9.0, 10 +6.0, 60 +6.0; 12
+8.0 then 0 after `ground held still`). No gap longer than 6 s without change in any shot (longest 60: 111-197, 3.6 s).

## 2. Per shot

Scale (v6): MEETS = at the reference on look and truth, no high; NEAR = at most one attribute below, no high; BELOW =
anything else. Severity: high = a wrong fact, unreadable or clipped text, a visible glitch.

**62 Tides (BELOW, finish).** Good base: lit pole-on Earth turning CCW, Moon lit from the same side (Sun 150 deg for
both), tide arrows converge on the Moon axis from both sides, amber brake arrow opposes the blue spin arrow on the same
side, `biggest influence` leader lands on the Moon. Below on two attributes: V58 (scale) and V54 (colour). V67 low.
Maker's items: "lower right empty" is a low defect (V67); "Moon distance not drawn" is a defect only because the shot
carries no `not to scale` (V58, medium).

**25 Today: 24-hour day (BELOW, design).** Labels and order right; `24-hour day` amber hero, check after it.
V56 and V57 medium. Maker's items: "Earth not touched by the bars" and "lower right empty" are V57 (medium, design).
README's "a sliver of about 4 px" is wrong: the drift is 1150 x 235.9 / 86400 = 3.1 px (V68).

**10 Equator speed against wind (NEAR).** Facts true: one zero rule, equator bar 1,253 px against wind bar 270 px in the
final frame (2.688 px per m/s within camera scale), equator bar cut into 4 whole wind-length pieces plus a 0.65 part, so
`more than 4x` is what is drawn; ring arrows CCW; the card replaces the bracket; `forecast` is underlined, not struck
(spec 7). One attribute below: layout density and spacing (V64, low). The underline is orange-yellow (V54, minor here).
Maker's "dense; bar and label close": a low defect (V64).

**12 Weight at the equator (NEAR).** Bar leaves the person dot on the limb; planet turns until `ground held still` and
then stands still (measured 0 deg over frames 70-94 and 130-160); rise bar on the zoomed ruler is 0.333/0.5 = two thirds
of the ruler, which is right (README says "a third of the ruler", wrong: V68). One attribute below: the amber rise bar
renders lemon yellow beside amber text (V54). Lows V65, V70. Maker's "zoom panel wordy" is not a defect (two plan
strings); "weight bar has no scale marks" is not a defect (it is the 100 per cent bar).

**32 A day twelve times the Moon's (BELOW, finish).** Bars true (1280 px against 103.5 px, 12 whole pieces plus a 0.37
part, `about 12 x`), Moon and Earth at the true radius ratio (41/150 = 0.273). V52 high, V59 medium. Maker's items: "Moon
small" is the true ratio, not a defect; "`take the Moon only` and the month label close" is minor beside V59.

**60 Not exactly 86,400 s (BELOW, finish).** Axis 0-3 ms, bar to 2, zoom note, `86,400 s` turns amber at 111 and stays,
`2015` at 195-200, `since around 1820` at 278-284. V53 high, V54 and V55 medium, V66 low. The four amber elements follow
the plan row ("chart in one colour (amber)"), so the amber-once exemption is right. Maker's "most crowded" is V66 (low);
the maker did not see V53.

**30 The Moon's long day (BELOW, finish).** Strings right (`about 29.5 Earth days`, `at the Moon's equator`, `-178 C`,
`+117 C` amber); the dot goes once round during the day bar (back at the lit limb at 230-234), sunlit half fixed. V51
high; V61, V62, V63, V69 low. Maker's "leader thin" is V62 (low; it is detached, not only thin); "shaded disc, not a
real map" is required by look-spec 3 (no invented lunar detail), so it is not a defect of the shot, only V69 (finish).

### Defects (new)
| id | shot | sev | frames | cause, in one line | smallest fix |
|---|---|---|---|---|---|
| V51 | 30 | high | 138-234 | Ground dot goes round clockwise on screen (track: left (195,556) at 138, top (471,337) at 170, lower right (617,675) at 190, lower left (278,743) at 210): the code uses `ang = 180 - 360 g`. Every other pole view in the film turns counter-clockwise, and no south-pole view is stated, so the Moon reads as spinning the wrong way | `ang = 180 + 360 g` (dot goes down from the lit limb) |
| V52 | 32 | high | 0-166 | Under the tag `Case 3: no spin left`, the Earth turns at 7.75 deg/s (measured 0-24), 50 deg over the shot; the bar it labels is "a year" because it no longer spins | `ROT32 = 0` (hold the planet still, as 12 does after `ground held still`) |
| V53 | 60 | high | 197-331 | The timeline (y 830, x 700-1705) starts at the chart's vertical axis 30 px under the bar's base, so it reads as the chart's x axis: the `about 2 ms` bar (the 2015 value) stands over `since around 1820`, and `2015` sits under empty axis | give the timeline its own row away from the chart (start right of the bar, e.g. x >= 900, gap >= 80 px under the 0 tick, own end ticks), or put the bar over `2015` |
| V54 | 62, 12, 60 (10) | medium | all frames with amber strokes | Additive bloom clips amber strokes to lemon yellow: cores RGB (255,250,90) 62 brake arrow, (254,252,115) 12 rise bar, (255,255,83) 60 bar, (255,246,79) 60 since-bar, (254,215,78) 10 underline, against amber text (242,175,62). Yellow is the Sun's colour (spec 5) and the same "amber" shows two hues in one frame | hue-preserving bloom (scale RGB together when it exceeds 255) or lower the core and glow of amber strokes; one kit change, re-render 62, 12, 60, 10 |
| V55 | 60 | medium | 37-331 | The bar is an 84 px stroke whose glow is a flat, hard-edged rectangle about 40 px wide on both sides: it reads as a second, darker bar, covers the vertical axis and the 0-2 ticks, and the feed line ends inside it at about 0.3 ms | draw it with `block()` like the other bars (shaded fill, soft glow) and end the feed line on the axis at 0 |
| V56 | 25 | medium | 43-150 | The drift is drawn true at 3.1 px. Alone (0-42) it is a readable tick; once the spin bar joins it, it is a 3 px white cap on a 1150 px bar (about 1 px at 640 x 360), so the two rows read "today's spin = 24-hour day". Amendment 1 rule 2 asks for `not to scale` with an enlarged element where a quantity is under about 4 px, and names shot 25 | draw the drift as a visible piece (e.g. 60-80 px) with `not to scale` beside it in both rows, or a zoom tick as in 12 |
| V57 | 25 | medium | 0-150 | Bars on an empty field beside a planet they never touch (spec 1, 11.2); title-safe area 85-90 % dark, lower right 80-100 % dark (same pattern as V09 in 11) | draw the two quantities on the planet (a turn arc of 360 deg plus the drift as an exaggerated extra angle, as in 21) or at least lead both bars out of the globe |
| V58 | 62 | medium | 0-139 | The Moon is drawn at the true size ratio 0.2725 fully inside the frame at 3.2 Earth radii from the Earth (true distance about 60): read as a picture, it states a distance. Spec note says "not to scale", amendment 1 rule 3 allows the string in 62, but nothing is on screen; the code comment "cut by the frame" is not what was rendered | add `not to scale` (credit style) near the Moon, or let the frame cut the Moon as the comment intends |
| V59 | 32 | medium | 90-166 | At `take the Moon only` the Earth row, the bracket and the amber hero `about 12 x` fade to 30 %: the shot's one takeaway is held full only 40-90 (2.1 s), and the bright `take the Moon only` beside a dimmed Earth reads as "ignore the Earth", not the spoken "take the Moon only as a sense of scale" | do not dim; let `a sense of scale only` arrive beside `take the Moon only` in the same style so the two read as one sentence |
| V61 | 30 | low | 137-138 | The ground dot appears at full alpha in one frame (0 to 496 amber pixels; block difference 105) | fade the dot in over 0.3 s from `day_bar` |
| V62 | 30 | low | 93-379 | The `almost no air` leader is a 65 px vertical stub (x about 285, y 757-822) that touches neither the label nor the Moon's limb (about 35 px gaps both ends) | run it from the label's top edge to the limb |
| V63 | 30 | low | 264-379 | `-178 C` uses an ASCII hyphen, set short and spaced ("- 178"); look-spec 4 asks for a true minus | typeset U+2212 (same string meaning) |
| V64 | 10 | low | 31-233 | `equator speed ...` descenders about 4 px from the bar glow; `fastest wind ...` sits just under the wind bar; `m/s` beside the wind bar reads as its label; five text blocks in the final frame | raise the equator label 15-20 px, move `m/s` to the rule's top beside `0` |
| V65 | 12 | low | 41-165 | `ground held still` leader ends on the lower-right limb, not on the person dot at 3 o'clock; the weight bar runs outward from the person, which can read as an outward force | end the leader at the dot; optionally start the bar a little clear of the dot |
| V66 | 60 | low | 0-331 | Crowded: axis title, four-line note broken as "zoomed: only / the excess is plotted, / ...", `not exactly 86,400 s`, the timeline and its labels; 84-88 % of the safe area is still dark because all text is packed in one column | break the note after "plotted," into two lines; with V53 the timeline row frees the column |
| V67 | 62 | low | 0-139 | Lower right empty (title-safe 88-90 % dark, lower-right quadrant 97 %) | push the camera toward the Earth-Moon pair or move both 80-120 px down |
| V68 | README, specs | low | - | Claims not true of the render: 25 "about 4 px" (3.1); 12 "the rise is a third of the ruler" (two thirds, drawing right); 62 Moon "cut by the frame" (code comment; not cut); spec notes of 25 (`drift_share 0.15`, "schematic") and 32 ("plain discs") describe an older build | correct the README rows and spec notes |
| V69 | 30 | low | 0-379 | The Moon is a half-lit disc with a straight soft terminator and no limb darkening on the lit side: correct by look-spec 3, but below R01/R04 in finish | add limb darkening and a slight elevation of the light so it reads as a sphere (no surface detail) |
| V70 | 12 | low | 99-165 | Plan strings `zoomed: 0 to 0.5 per cent` and `about a third of a percent` spell the word two ways in one panel | root decision on the plan strings (no maker change) |

## 3. Shots 14 and 21
- **V48 (21): FIXED.** Frames 184-201 measured: Sun line 98 at 186, full 188-189; arc from 189, full 192; `angle
  exaggerated` from 191, full 195 (word `Sun` ends 197). Order line, arc, label, as v6 asked (line leads the label by 6
  frames). Residual, not a defect: all three still arrive within 185-195 (0.42 s), which the plan's pairing of line and
  label makes unavoidable. Diff against v6: only frames 186-199 changed, nothing else regressed. Still MEETS (low end).
- **V47 (14): PARTLY.** The hanging gap of v6 is gone, but the new reel-in draws the leader across `stopped` while it is
  still visible: at 212 the line crosses the final `d` at full level, at 214 it runs through `pped` at about 60 %, at 216
  through a faint ghost; from 218 it is attached to `ground`. For about 0.25 s this reads as a strike-through on the word,
  which look-spec 7 forbids; the test exemption for that pair is therefore not right. Severity low (V60). Diff against v6:
  only frames 211-228 changed; V50 (`ground` greyer than air, sea, core) is unchanged, as it was not in scope. Still NEAR.

| id | shot | sev | frames | cause | smallest fix |
|---|---|---|---|---|---|
| V60 | 14 | low | 212-216 | Leader slides across the half-faded `stopped` (a strike-through look) | cross-fade instead of sliding: fade the old leader out with `stopped` and fade a new leader in from `ground`'s edge, no motion |

## 4. Table
| shot | verdict | highs | mediums | lows | fit for the film as it is |
|---|---|---|---|---|---|
| 62 | BELOW | 0 | 2 (V54, V58) | 1 (V67) | no |
| 25 | BELOW | 0 | 2 (V56, V57) | 1 (V68) | no |
| 10 | NEAR | 0 | 0 (V54 minor here) | 1 (V64) | yes |
| 12 | NEAR | 0 | 1 (V54) | 3 (V65, V68, V70) | yes |
| 32 | BELOW | 1 (V52) | 1 (V59) | 1 (V68) | no |
| 60 | BELOW | 1 (V53) | 2 (V54, V55) | 1 (V66) | no |
| 30 | BELOW | 1 (V51) | 0 | 4 (V61, V62, V63, V69) | no |
| 14 | NEAR | 0 | 0 | V60 plus v6 lows V17, V18, V24, V34, V39, V50 | yes |
| 21 | MEETS (low end) | 0 | 0 | v6 low V42 | yes |

New ids: high 3 (V51, V52, V53); medium 6 (V54 to V59); low 11 (V60 to V70). V54 is counted once though it touches four
shots.

## 5. Shortest path to the bar, in order of value
1. **30, V51 (+V61):** `ang = 180 + 360 g` and a 0.3 s fade-in of the dot. Finish, one render. Brings 30 to NEAR (V69 the
   only attribute below).
2. **32, V52 + V59:** `ROT32 = 0`; remove the dimming at `take the Moon only`. Finish, one render. Brings 32 to NEAR or
   better.
3. **Kit, V54:** hue-preserving bloom for amber strokes. One kit change; re-render 62, 12, 60, 10. Lifts 12 to MEETS
   candidate and removes one of 62's two mediums.
4. **60, V53 + V55 (+V66):** timeline in its own row off the chart's baseline; bar drawn as a block with soft glow; note
   in two lines. Finish (a layout move inside the same elements), one render with step 3. Brings 60 to NEAR.
5. **62, V58 (+V67):** `not to scale` beside the Moon (allowed by amendment 1), camera or layout fills the lower right.
   Finish, same render as step 3. Brings 62 to NEAR.
6. **25, V56 + V57:** design, not finish: the shot needs another composition, either the day drawn on the planet as a
   turn plus an exaggerated drift angle (reusing 21's mark and Sun line, with `not to scale` or `angle exaggerated` as
   amendment 1 allows), or at minimum an enlarged drift piece with `not to scale` and both bars leaving the globe. One more
   pass on the current layout fixes V56 only and leaves 25 at NEAR at best.
7. **14, V60:** cross-fade the leader. Finish.
8. Lows: V62, V63, V64, V65, V68 (README and spec notes); V70 to root.

After steps 1-5 and 7, every shot of half A except 25 is at NEAR or better with no high; 25 needs step 6.

## 6. Not verified
- Against the narration audio itself: fades were checked against `timing-v3.json` word times, not by listening; the
  timing-v4 one-frame shifts were not checked (out of scope).
- Every 6th frame was looked at as 640 x 360 sheets; at full size only the end frames and the event frames listed in
  section 1 (plus every frame around the 14 and 21 fixes). 480 x 270 was not viewed separately.
- Turn direction was measured on 62, 25, 10, 12, 32, 60 by correlation and on 30 by the dot's track; the Moon's own map
  orientation in 62 and 32 (plain discs) was not checked.
- Label boxes were placed by hand from end frames; a label that moves with the camera by more than the box margin could
  read late by a frame or two.
- Physics of the tide arrows in 62 was judged as a schematic (flows toward the Moon axis on both sides), not against a
  tidal model; nothing on screen claims more.
