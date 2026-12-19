# Thakurda f01s008 shot 4: how the 1328 square reaches the 1920x1080 frame, and whether plans A and B survive it

Read-only advice to root. No edit, no commit, no paid call, no generation. Sources: branch `codex/literary-v2-20261217`
at a2de61fa (code, contract, decisions, PAPER_PLAN_APPROVAL.json), the approved plans at 9d13f1fd, and the section S job
code at `codex/thakurda-section-s-20261219` ac23c9c4. The stills were measured in the checkout. The mock-ups are drawings of
the cover band and glide windows on the adopted stills. They are scratch evidence and nothing in the repository changed.

## Verdict in one paragraph

The implementer's arithmetic is correct. The conclusion it points to needs a stronger response than "judge in the viewer's frame". The film
shows only the central 1328x725 band of a square (start of the glide), shrinking to 1328x700 at the end. That is 53–55 %
of the square's height. The figure in section 4, "face height 35–60 % of the frame height", maps to 64–114 % of the
viewer's frame when it is read on the square. The two readings do not overlap, so no value inside the approved range gives a natural
head-and-shoulders close-up on screen. Plan B's "waist-up ... the carved chouki's edge in frame" composed for a square
will not fit a band 53 % as tall. This is not new to shot 4. Three of the scene's adopted people stills (shots 1, 7, 9) already
lose the top of a head in the viewer's frame under the same route. I found no record that any Version 2 f01s008 shot has
been reviewed at 1920x1080. **Recommendation: route (iii), generate both candidates natively at 1344x768.** That is the title's own
established film-still size (945 of the title's stills are 1344x768). It is exactly what the edit wrapper's own sizing gives a 16:9
source. Its on-screen scale (1.4286) is within 1.2 % of the neighbouring squares (1.4458), so line weight matches. The compiled
instruction bytes and the approved plan bytes stay unchanged. Only the native-size parameter changes; it is still "proposed, not approved". Three hard-coded 1328
checks also change, and so does the size clause of section 4 criterion 4. Root records the criterion change before dispatch, after an independent read. If root holds that
criterion 4's "1328×1328" cannot be clarified without the owner, use route (i) plus the free window fix in (iv). Expect a
materially lower chance for B.

## 1. How the scene's stills reach 1920x1080 today

- Renderer. `film.render_shot` passes a glide shot's camera to `glide.render` (`eav/film.py` 849–851, 891–894;
  `_glide_options` 657–659; `GLIDE_KEYS` 611). `glide.render` covers the still to 1920x1080
  (`eav/glide.py` 24 `W, H = 1920, 1080`; `cover` 41–46, scale `max(w/sw, h/sh)`, Lanczos, centred crop; called at 127).
  There is no per-shot vertical offset. The 16:9 window is always the vertical centre of the still, plus any `pan_y`
  *motion*. A pull-back below cover is refused (`film.py` 662–670), and edges would otherwise reflect (`glide.py` 159–160).
- Square to frame. s = 1920/1328 = **1.44578**. The covered band is 1328 x 747 native rows (y 290.5–1037.5). **581 rows, 43.75 % of
  the square, are never shown.** Horizontally nothing is cut.
- Glide of shot 4 (both plans: `drift`, zoom 0.03, pan_x -0.04, ease both; not flat). `pan_x` is in **pixels at 1080p**
  (`glide.py` docstring line 6, used unscaled at 159–161), so -0.04 is a 0.048-px drift: no visible pan. The base overscan is
  1.03/(1 − 2·0.04·1.2/1920) = **1.03005** (`glide.py` 76–88, 144). The far layer grows by 1.03 and the near layer by
  1 + 0.03·1.2 = 1.036 (`glide.py` 157–158; `near_gain` 1.2 is the "default near 1.2" in the claim, not a 1.2 zoom). The visible native
  window is therefore:

  | moment | magnification on screen | native window (w x h) | native rows shown |
  |---|---|---|---|
  | start | 1.4892 | 1289 x **725.2** | 301–1027 |
  | end, far layer | 1.5339 | 1252 x **704.1** | 312–1016 |
  | end, near layer | 1.5429 | 1244 x **700.0** | 314–1014 |

  All the implementer's figures (1.44578, 747, about 725, 704, 700) reproduce exactly.
- Native sizes. All ten adopted Version 2 f01s008 stills, and every Version 2 edit output in the checkout (208 files), are
  1328x1328. The **Version 1 film's stills are 1344x768** (945 files; decisions.jsonl line 116 records letterbox bands
  trimmed and "cover-fit back to 1344x768"). A ~1.43x upscale of a **16:9** still is therefore the title's reviewed
  presentation. Covering a **square**, losing 44 % of its height, is new with Version 2. Shot 4 would not be the first square,
  but I found no decision row (lines 600–667: glide, 1920, assemble, crop, frame, viewer) showing that any Version 2 f01s008 shot
  was rendered or reviewed at 1920x1080.
- Contract (`thakurda/prove/contract-v1.json`, sha 76fc5a4c, unchanged). R-PLAT-01 (line 256): "H.264 1920x1080 at
  24 fps, AAC 48 kHz stereo, no black bars, plays to the end". R-VIS-02 (line 112): "Full-size review of every shot".
  R-ACC-01 (line 238): captions at least 4 % of frame height inside the 5 % safe margin. **No row limits upscaling or sets a
  minimum native resolution.** I searched for 1920, resolution, upscal, framing, frame, black bar, letterbox, pixel and sharp.
  The only size rule for shot 4 is section 4 criterion 4 ("native generation at the scene's still size (1328×1328)"). The
  section S job enforces it in code: `colab_jobs.py` 833–837 (`section_s_size`, exact 1328), 941 (cell receipt);
  `importer.py` 352; tests `test_thakurda_section_s_job.py` 39, 226, 354–361, 599–604, 627–640.

## 2. Plans A and B in the viewer's frame

The approved plan text has **no percentage**. The figures are in section 4 (FIXED_SECTION4_CRITERIA.md at 9d13f1fd; my
review's section 4). Plan A's subject asks for "in head-and-shoulders close-up ... looking screen-right and slightly up toward
the established chouki side". Plan B's asks for "seated naturally on the established carved chouki, seen waist-up in
three-quarter view, the carved chouki's edge in frame, looking screen-left and slightly down". Both plans have framing
"close-up" for shot 4 (B's plan word for the subject is "medium close-up"; the job test sets framing "close-up", test line 141).

**Plan A, face height (chin to crown) F as a share of the square, and the same face on screen:**

| F in the square | native px | on screen, start (÷725) | on screen, end (÷700) | what is left above and below if the face is centred |
|---|---|---|---|---|
| 22 % | 292 | 40 % | 42 % | 217 rows each side at the end: head and shoulders |
| 30 % | 398 | 55 % | 57 % | 151 rows: head and collar, top of shoulders |
| **35 % (low end)** | 465 | **64 %** | **66 %** | 118 rows: chin to collar only, no shoulders |
| 47.5 % (mid) | 631 | 87 % | 90 % | 35 rows: crown or chin touches an edge |
| **60 % (high end)** | 797 | **110 %** | **114 %** | negative: crown and chin both cut |

A natural head-and-shoulders close-up on a 16:9 screen has the face at about 35–55 % of the frame height. In the square that is about
**18–30 %**. The plan's range starts at 35 %, so **no part of 35–60 % gives a natural close-up on screen.** The low end is a
big close-up with no shoulders, and only if the generator centres the face vertically. Square compositions from this pipeline do
not centre it:

- Shot 1 ("close-up", the principal seated): the head sits high. On screen the frame's top edge runs through the
  forehead. The bald crown, one of his identity cues, is lost.
- Shot 9 ("close-up", the elder): the face is about 55–57 % of the square, about 108 % of the screen height at the end. The top of the hair is
  cut, and the chin sits at about 90 % of the frame height, which overlaps the caption band.
- Shot 7 (medium): the elder's crown touches or crosses the top edge at the end of the glide.
- Shots 3 and 5 survive. In shot 3 both heads are in and the crossed legs are cut. In shot 5 the ceiling and the standing men's feet are cut.

These are visual estimates from the mock-ups (about ±5 % of the square). They are not detector measurements.

**Plan B**, seated waist-up with the chouki edge in frame: crown to seat needs about 75–90 % of a square framed for that size.
Only 53–55 % of the square is on screen. The likely result is the crown cut, the waist and chouki edge cut, or both, unless the
generator happens to compose the figure small and centred. The plan's own words "the carved chouki's edge in frame" can
then fail in the delivered film while passing on the native square.

**Eyelines and screen direction.** The cover crop removes nothing horizontally. The glide removes 19–42 native columns per side, and the pan is
0.05 px. A screen-right look (A) or screen-left look (B) in the square is the same on screen. The geography 3→4→5 is decided
by the generated composition, not by the crop. One caveat: shot 3's chouki post at the right edge is half cut at the end of its glide.
That is fine, but it is the cue A's "toward the established chouki side" leans on.

## 3. Section 4 criteria under route (i)

| criterion | where it has to be judged | route (i) outcome |
|---|---|---|
| 1 canon review | native and viewer | unaffected by framing |
| 2 daylight L* ≥ 65 | native, like the 67–78 reference set | unaffected; also report the viewer-band mean |
| 3 style, blind reviewer | viewer (that is what is seen), plus native | unaffected |
| 4 native 1328, SSIM ≤ 0.85 vs crop | native | passes as written |
| 5 one visible face, no artefacts | native (stricter: the crop can hide a bad hand) | unaffected |
| 6 timed 3→4→5 strip | viewer, rendered glide frames | **at risk**: a crown cut or an extreme close-up between two well-framed shots breaks the address |
| A hair L*, identity, look right/up | native, look also in viewer | unaffected |
| A "face height 35–60 % of the frame height" | ambiguous: "frame" is not defined | **cannot pass both readings**. On the square it passes and the screen shows 64–114 %. On the screen it needs 18–33 % of the square, which fails the square reading |
| B carved chouki, look left/down | viewer (the plan says "in frame") and native | **at risk**: chouki edge or crown off screen |

There is no range of the approved figures that works on screen without changing anything. One honest clarification is free and is not a
relaxation: record **before dispatch** that, for framing criteria, "frame" means the delivered 1920x1080 picture at the start and
end of the shot's glide. With the square route, though, that only moves the failure from the criterion to the generator.

## 4. Routes

**(i) Keep the square and judge in the viewer's frame; compiled instruction unchanged.** Cost: nothing paid, no new hashes.
Risk: high for B and moderate-to-high for A. The words "head-and-shoulders" and "waist-up ... chouki's edge in frame" will be composed for
a square, and this scene's own close-ups show where that lands. Because the run is spent on the first returned image, a framing
failure cannot be repaired inside section S. Usable only if combined with (iv).

**(ii) Keep the square and amend the framing sentences for the central band** (for example "the whole head and shoulders inside
the middle half of the picture, plain wall above and floor below"). Cost: corrected plans, a fresh independent plan review,
new approval hashes, nothing paid. Risk: the edit model's compliance with positional layout words is unproven here. The 900-character
instruction limit (`colab_jobs.py` `MAX_INSTRUCTION`) leaves little room. Even if it complies, 44 % of the generated pixels
are thrown away. This is the weakest trade.

**(iii) Generate natively at a 16:9 size. Recommended: 1344x768.**
- Why this size. It is the title's Version 1 film-still size (945 stills). It is exactly what the edit wrapper's own `edit_size`
  (`templates/edit_cell.py.txt` 27–33, 1 MP area, multiple of 32) returns for a 16:9 source. It is a multiple of 16 for the
  pipeline. On screen: scale 1.4286, 12 native rows trimmed in total, no column trimmed. Its line weight matches the neighbouring squares' 1.4458 within
  1.2 %. 1.03 MP against the square's 1.76 MP, so the job is cheaper per image.
- Alternatives. 1328x752: identical scale to the neighbours, 1.0 MP, but not a multiple of 32 and not on any list here.
  1664x928 is on the toolkit's size list for this model family (`colab_jobs.py` 109, `SHEETS_SIZES`), but its 1.1638 scale draws
  lines about 20 % thinner than shots 3 and 5. That is an R-VIS-03 risk in the 3→4→5 strip.
- What changes. The candidates' `native_width`/`native_height`, which are still under `parameters_proposed_not_approved`, so no approved hash moves. The
  three hard-coded 1328 checks and their tests (section 1) change, under the existing temporary claim and with root integrating. Criterion 4's size
  clause becomes "native at the film's 16:9 still size 1344x768, not upscaled or pasted", with its SSIM test unchanged. **Unchanged**: plan bytes
  f302d2f7…/865b2257…, the instruction text and its hash, references, seed, steps, CFG, pin, and the two-candidate, one-run rule.
- What the generator then composes is what the viewer sees, minus about 3–7 % for the glide. "Head-and-shoulders" and "waist-up with the
  chouki edge" mean on screen what they say.
- Cost: nothing paid. A code change in three places, tests, a re-run of the dispatch checks, and a recorded pre-dispatch decision with an
  independent read.
- Risk: the pinned revision's quality at 1344x768 with square or portrait references is **not established in the repository**. Only the
  multiple-of-16 constraint is known. Version 1's 1344x768 stills may come from a different generator, which I did not establish.
- Other shots. Shot 4 would be the only 16:9-native still in a scene of squares. On screen the difference is limited to the 1.2 % scale. It does not
  fix shots 1, 7 and 9.

**(iv) Better, and free, alongside any route: a documented per-shot window.** Version 1 already used derived still copies
(`film.trim_still_bands`, `film.py` 78–123: crop, cover-fit, original untouched, depth map cut the same way). A recorded vertical window for a square still is
a crop only, with no alteration of pixels. It would put shots 1, 7 and 9's heads back on screen without regeneration. It is a scene-level fix that the scene needs anyway
(R-VIS-02, R-CONS-01 identity cue on shot 1). With route (i) it also rescues an A candidate whose face is at most about 40 % of the square,
wherever the face sits. It cannot rescue A at 47–60 % or a B that fills the square: a 747-row window is the hard limit. Adding the
window to the renderer is a change to root's integration path. Doing it with derived files on the Version 1 precedent needs no renderer change.

**Which route gives the best chance that both candidates are usable?** (iii) at 1344x768, with (iv) applied to the scene's other shots.
Second choice: (i) plus (iv). With that choice, A is plausible only if the generator makes a modest face, and B is unlikely.

**Free checks before dispatch.**
1. Render shots 1, 3, 5, 7 and 9 with `glide.render` on CPU at their planned cameras, flat if a depth map is missing. Read the first and last frames
   at full size. This confirms or corrects the mock-up findings above.
2. A 3→4→5 strip on the rendered frames, with shot 4 as a placeholder box in each candidate geometry: the 1344x768 canvas for route (iii), or the
   central 1328x700 band for route (i). Draw A's 35–55 %-of-screen face box and B's crown-to-seat box. Burn the shot's real caption to
   check that the chin clears the 5 % margin and the caption band.
3. Dry-build the section S job after the size change. Confirm that the instruction sha and plan hashes are unchanged and the receipt and importer expect
   the new size. Run the job tests, including a deliberate wrong-size refusal.
4. Record, before dispatch, the clarifications for criteria 4 and "frame", the route, and the window decision. They then stay predefined.

## 5. Native image, viewer's frame, or both

Use both, each for what it can show, as fixed in the table in section 3.
- **"Native-resolution inspection"** is the native image at 100 %: identity, hair and moustache L*, artefacts, one face,
  native size and the SSIM test. Section S's words name this inspection, and the crop can hide defects.
- **"Timed shot 3→4→5 continuity assessment"** happens in the viewer's frame, on rendered glide frames at the plan's times.
  That is the only place where cuts, eyelines and geography exist.
- **"Emotional storytelling impact"** is judged in the viewer's frame, in motion, with the narration line. A reaction cut at the forehead
  reads differently from the same face uncropped.
- Framing criteria (face share, "in frame") are judged in the viewer's frame at the tightest moment, the end of the glide (1328x700 of
  a square, or the near-layer window of the chosen size). A candidate passes only when both views pass their own items.

## Claims in PR 136 comment 7855193727, tested

- R-PLAT-01 is 1920x1080, 24 fps, no black bars: **confirmed** (contract line 256).
- A 1328 square covered keeps a 1328x747 band at 1.44578x: **confirmed** (`glide.cover`).
- About 725 rows at the start and 704 (far) / 700 (near) at the end: **confirmed** (overscan 1.03005; near gain 1.2).
- 35–60 % becomes about 62–107 % before the extra zoom: **arithmetic confirmed** (÷747). With the glide it is 64–110 % at the start and 66–114 % at the end. The
  35–60 % is in the section 4 criteria, not in the plan text.
- Plan B needs waist and seat inside the viewport: **agreed**. The plan's own words require the chouki edge in frame.
- No black bars, no composite, no prompt rewrite, approved paper bytes exact: **agreed**. Route (iii) also keeps those bytes exact. It
  changes only the unapproved native-size parameter, the size checks and criterion 4's size clause.

## What I could not establish

- How the pinned edit-model revision behaves at 1344x768, or any non-square size, with these references. That cannot be tested here without a paid run.
- Which generator made Version 1's 1344x768 stills.
- Whether a Version 2 f01s008 cut was rendered and reviewed somewhere outside the decisions file and the checkout.
- Exact face boxes. Figures for shots 1, 7 and 9 are eye estimates from drawn mock-ups, not detections.
- Whether shot 4's depth map would put the face in the near layer (3.6 % growth) or the far layer (3.0 %). The difference is 4 rows.
- Whether root's delegated authority covers clarifying criterion 4's "1328×1328" before dispatch, or whether that is the owner's. The substance is not
  relaxed: the candidate must still be native and not an upscaled or pasted crop.
