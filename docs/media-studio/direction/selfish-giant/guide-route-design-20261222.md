# The Selfish Giant: guide route for the reference sheets (design, 22 December 2026)

Status: sections 1 to 7 are the **design as first written** (no code changed at that point). Root has since ruled on
it, and part of it is **built and waiting for an independent review** (section 8); the reservation rule of section 9
and the patches of section 11 are **design only**. No job was built, no guide was registered, no paid call was made.
Where sections 8 to 11 differ from sections 1 to 7, sections 8 to 11 are the current text. Written by the maker of the
sheets job `sheets-selfish-giant-lift-20261222`, from the tool's code as it stands on the work branch and from that
job's measurements. Every statement is marked **CODE** (read in the tool), **MEASURED** (a number taken on the CPU or
from the settled job), **CARD** (read on the model's hub page on 22 December 2026) or **OPEN** (not established).

Why it exists: the blind first-view review of that job passed only the boy. The ruling in
`fv1-sheets-result-20261222.md` is: no re-seed of the text-only route; the hands, the Giant's hands, the palm seat and
the plate take their geometry from posed 3D guides, carried by an edit job. The guides exist (six subjects, each as a
clay render, a depth map and an edge map at 1328 by 1328) and are under independent review. The tool has no way to
take one in. This is the smallest change that gives it one.

## Summary

- **Preferred mode: the clay render is the edit job's SOURCE image**, the frozen sheets are its references, and the
  instruction repaints surface and keeps shape. Same model, same pipeline class, same licence pin as every edit job:
  no new download, no new licence.
- **Change:** one new source form `{"guide": "<name>"}` in `job edit --refs`, a guide registry
  (`refs/guides.json` in the title root), one new keep clause, two rows in the import check, and a freeze that reads
  them. Five code files; one of them (`eav/colab_jobs.py`) is in flight with another maker, and two more in flight
  (`eav/cli.py`, `eav/importer.py`) get optional one-line changes.
- **Proof first:** one edit job, `anchor-gianthand-palm` from its clay guide, 2 candidates, 20 steps, judged by four
  outline measures that were run on the guide itself and on the three failed text-only pictures.
- **Money:** the proof's worst case is US$6.03 (expected about US$0.40) and fits the US$6.14 that can be reserved.
  **Nothing after it fits by today's reservation rule**: any edit job reserves US$5.60 before its first picture. The
  rest of the run is expected to cost about US$2.20, but it cannot be reserved until that changes (section 5;
  section 9 designs a one-class reservation under which the proof reserves US$4.43 and one sheet at a time fits).
- **The palm-seat guide as rendered must not be registered**: it shows the child as an unclothed body (section 6).

## 1. Which model and mode

What the two jobs load (**CODE**, `eav/colab_jobs.py`; licences in `references/model-licences.md`):

| Job | Repository | Pipeline | Licence as recorded | Revision on record | Takes an image |
|---|---|---|---|---|---|
| `job sheets` | `Qwen/Qwen-Image` | `QwenImagePipeline`, bf16, 50 steps, exactly 3 candidates | apache-2.0 | `75e0b4be04f60ec59a75f475837eced720f823b6` (resolved by the 22 December job) | **No.** Text only |
| `job edit` | `Qwen/Qwen-Image-Edit-2511` | `QwenImageEditPlusPipeline` (and `QwenImageEditInpaintPipeline` for a masked or canvas item), `diffusers==0.37.0`, 8 to 50 steps, default 40, 1 to 4 candidates, up to 2 references | apache-2.0; the cell re-reads the card's licence before download and refuses anything else | `6f3ccc0b56e431dc6a0c2b2039706d7d26f22cb9`, 35 files (the `edit` row of `rates.json`) | **Yes.** `pipe(image=[source] + refs, prompt=…)`, the source first |

The three candidate modes:

**(a) The clay render as the source image, with an instruction to repaint and keep geometry. PREFERRED.**
- The code path exists: the cell hands the source to the pipeline as image 1 and sizes the work from it (**CODE**,
  `templates/edit_cell.py.txt`). No new model, no new download, no new licence, no new pipeline class.
- What the model's makers say (**CARD**, `Qwen/Qwen-Image-Edit-2511`): "mitigate image drift, improved character
  consistency", "material replacement for industrial components", "strengthened geometric reasoning ability". The card
  of its predecessor, of which 2511 is "an enhanced version" (**CARD**, `Qwen/Qwen-Image-Edit-2509`): "Native Support
  for ControlNet: Including depth maps, edge maps, keypoint maps, and more." The 2511 card does not repeat that
  sentence.
- What is **not** demonstrated: that a grey clay render comes out as the film's 2D illustration with its digits where
  the clay has them. No studio run has tried it. That is the proof of section 4, and nothing else is run before it.
- The clay is preferred over the depth or edge map as the source for two measured reasons. A flat hand's depth map
  does not say palm from back; the clay carries the creases and nails. And the import check compares each result with
  its source: a painted result correlates positively with clay (figure darker than a pale ground) and negatively with
  depth and edge maps (section 2.4).

**(a2) The depth or edge map as the source image.** The same code path as (a); only the registered map differs. It
is the one mode a card documents in words (2509, above), and the fallback if (a) fails its proof. It needs the import
check to compare against the clay of the same guide instead of the conditioning map (section 2.4), so it is step two,
not part of the smallest change.

**(b) The clay or edge picture as an additional reference. REJECTED.**
- The predecessor's card shows it for pose ("multi-image input also supports commonly used ControlNet keypoint
  maps"), so the model may well accept it.
- The tool refuses it by design and should keep refusing: a reference of a reference-v1 title is a frozen anchor or
  the item's own source (**CODE**, `_edit_items`, rule I3, "no unfrozen picture as an anchor"). A guide in that slot
  would be an unfrozen picture standing where identity stands.
- The paste check would then work against the route: a result that follows its guide has a high correlation with
  that "reference" and is failed as a paste.

**(c) A control adapter for the base model. Exists; NOT relied on.**
- `InstantX/Qwen-Image-ControlNet-Union` (**CARD**): `base_model: Qwen/Qwen-Image`, `license: apache-2.0` in the
  card's front matter, four control types (canny, soft edge, depth, pose), trained at 1328 by 1328, weights
  3,536,027,816 bytes. The pinned `diffusers==0.37.0` wheel (sha256 `7eab74bf896974250b5e1027cae813aba1004f02d97c9b44891b83713386aa08`)
  contains `QwenImageControlNetPipeline` and `QwenImageControlNetModel` (**MEASURED**, wheel listing).
- **UNVERIFIED:** the repository holds no separate licence file (its listing: the card, a config, three Python files,
  the weights); the licence is stated only in the card. No revision is pinned. The card expects depth from a depth
  estimator and edges from an edge detector, and the studio's maps are rendered (depth linear, near white); whether
  they are read the same way is unmeasured.
- It takes text and a control image, and **no identity image**: it could not hold the boy on the palm seat.
- It needs a 3.5 GB download, a new licence pin, a new pipeline in the sheets cell and its own forecasts. It is the
  alternative to put to root if both (a) and (a2) fail, not part of this change.

## 2. The code change

### 2.1 What a registered guide is

A guide is a rendering the studio made from its own 3D scene, registered by hash before any job may name it.

- **Files:** `<title root>/refs/guides/<name>--<map>.png`, maps `clay`, `depth`, `edge` and `matte` (the figure's
  silhouette, white on black), and for a guide that shows a child two more, both required: `child` (the whole child
  and nothing else, white on black) and `garment` (the child's whole garment, white on black). PNGs under
  `production/` are ignored by git like every other picture; the private store holds them.
- **Registry:** `<title root>/refs/guides.json`, tracked in git, schema `eav.guides/1`. One row per guide:

  | Field | Content |
  |---|---|
  | `name` | `guide-<subject>-<state>`, for example `guide-gianthand-palm`. The prefix is the point: `refsheets.section()` accepts only `anchor-…` and `plate-…`, so a guide name cannot be frozen or resolved as a reference (section 2.5) |
  | `for` | the one sheet or plate it may serve, for example `anchor-gianthand-palm` |
  | `size` | `[1328, 1328]`; must be one of `SHEETS_SIZES` |
  | `maps` | per map: file, sha256, bytes, PNG mode; for depth also `depth_range_m` and the convention (near white, linear) |
  | `scene` | the scene script's name and sha256, the rig frame, the camera (position, direction, up, lens, sensor, shift) |
  | `measured` | what the maker measured through that camera: which hand and how it was tested, digit count, tip positions in pixels, the gap between neighbouring digits in pixels, hand length in pixels, and for the palm seat the seated height over the hand length |
  | `origin` | `"studio rendering"`, and `third_party_assets`: an explicit list, empty or with one licence row per asset. A row without the list is refused |
  | `shows_child`, `child_clothed`, `clothing` | section 6 |
  | `child` | for a guide that shows a child: `reference` (the child's frozen sheet) and the two sampling boxes on that sheet, `garment_box` and `skin_box`, each `[x0, y0, x1, y1]` |
  | `garment_min_share` | optional; a guide may raise the garment floor of 0.45 and never lower it |
  | `made_by` | who made the guide, in plain ASCII; the reviewer may not be the same person under any spelling the tool can compare |
  | `review` | the independent guide review: `by`, `at`, `verdict` (`pass`), `report` (a path inside the repository) and its `sha256`, and `shows_child`, which must agree with the row. A guide without a passing review row is refused |
  | `review`, for a child | also `child_clothed_in_every_map: true`; `garment_matte_is_whole_garment: true`; `child_matte_is_whole_child: true` with `child_matte_sha256`, the sha256 of the very `child` map registered (a yes about another map is refused); `child_reference_sha256`, `garment_box` and `skin_box`, repeating what the reviewer checked |

  As built (sections 8 and 12), every map row also records `pixels_sha256` (the decoded picture, so the same picture
  in another file is known), and the tool's own readings go under `tool`: for a child, the garment's share of the
  child map, the floor and the ceiling it was held to, the child map's largest connected region, and the sheet's
  garment and skin shares.

- **The review's report** is a text file in the repository, read again by the tool at registration, at `--check`
  and at every freeze of a guided candidate. It must hold:

  | Line | Rule |
  |---|---|
  | `guide-review: <guide name> PASS by <reviewer>` | exactly one, written exactly so, with nothing before it on the line; the reviewer is the review row's `by` |
  | the sha256 of the clay and of every other map but the matte | each named somewhere in the report (the matte is bound by the tool's reading of it against the reviewed clay) |
  | for a child: the child sheet's sha256, `garment_box: [x0, y0, x1, y1]`, `skin_box: [x0, y0, x1, y1]` | as registered |

  A candidate made from a guide that shows a child needs one more report line before it is frozen, recorded with
  `--answer-clothed`: `child-clothed: <the candidate's sha256> YES by <reviewer>`, exactly one, written exactly so.

  One verdict line may exist for a subject (a guide's name, a candidate's sha256). Any other line that names the
  subject and carries the label, under a bullet, a quote mark, a comment mark or an indent, in any letter case or with
  words after the verdict, counts as a second verdict line and defeats the report; so does any line that names the
  subject beside the word NO or FAIL (FAILED and the like included). A report that says two things says nothing.
  The cost is stated in section 12: a sentence such as "<guide name> has no fused fingers" is refused too, and the
  refusal names the line to reword.

- **Command:** `eav refpipe-guides --root <title root> --register <manifest.json>` trusts nothing in the manifest:
  it re-reads every file, recomputes sha256 and pixel size, checks the rules above and writes the registry, with one
  `refs/guides-registered` event in the record. `--check` re-verifies an existing registry; `--answer-clothed JOB
  FILE --by REVIEWER --report PATH` records the clothing answer for one candidate. It lives beside
  `refpipe-freeze` in `eav/cli_refpipe.py`; the work is in new functions `refsheets.register_guides` and
  `refsheets.guide(root, name)`.

### 2.2 How a job names a guide and binds its hash

`job edit --refs` gains one source form for a reference item:

```json
{"key": "anchor-gianthand-palm", "source": {"guide": "guide-gianthand-palm"},
 "refs": [], "instruction": "…", "negative": "…", "candidates": 2, "steps": 20, "seed": 4101}
```

In `_edit_items` (**CODE**: today a reference fix "starts from a recorded candidate {job, file}" and refuses
everything else):

1. A source `{"guide": name}` is resolved through `refsheets.guide()`: the registry row exists, has a passing review,
   its `for` equals the item's key, its size is a sheet size, and the clay file's bytes hash to the registered sha256.
2. The clay bytes go into `inputs.zip` as `sources/guide--<name>--clay.png` and the matte as
   `guides/<name>--matte.png`.
3. The item records, beside the existing `source_sha256`, a `source_guide` block (and `source_job` is the literal
   `guide`, so nothing downstream takes it for a recorded job): `{name, map: "clay", sha256,
   matte_sha256, size, registry_sha256, scene_sha256, shows_child}`. `registry_sha256` is the hash of
   `refs/guides.json` as read.
4. The keep clause is a new constant `EDIT_GUIDE_KEEP`, used instead of `EDIT_KEEP`. `EDIT_KEEP` says "Keep
   everything else unchanged: the same … colours, faces, composition and framing", which is right for a fix and
   wrong for a grey clay source. The new clause keeps shape only: the position, pose, proportions, outline and number
   of every finger and limb exactly as in the first picture; repaint every surface in the film's 2D illustration
   style; nothing of the grey render's shading or colour remains.
5. Guide items never take `mask` or `canvas` (refused: those are the inpaint pipeline, and a guide is repainted
   whole).

**The independent plan check** then needs no trust in the builder. From the built job alone it can: read each item's
`source_guide`; hash `refs/guides.json` and compare with `registry_sha256`; hash the zip member and the registered
file and compare both with `sha256`; confirm the row's review verdict and `for`; confirm every `refs` entry is a
frozen anchor by its own sha256 (already recorded per reference). A small read-only command does this
(`eav refpipe-guides --root … --check-job <job>`), so the check is a command and not a reading of JSON by eye.

### 2.3 Files touched, and their order against the work in flight

| File | Change | In flight with another maker now |
|---|---|---|
| `eav/refsheets.py` | `GUIDE` name pattern, `guides_path`, `register_guides`, `guide()`; in `freeze`, an explicit refusal of a `guide-` name (already refused by `section()`; the message should say why) and a new `_import_rows_hold` beside `_mask_holds` (section 2.4) | no |
| `eav/importcheck.py` | `guide_follow` row and `child_clothed` row (sections 2.4 and 6); `CHECK_VERSION` 3 to 4 | no |
| `eav/cli_refpipe.py` | the `refpipe-guides` command (register, check, check-job) | no |
| `eav/colab_jobs.py` | the `{"guide": …}` branch of `_edit_items`, `EDIT_GUIDE_KEEP`, the two zip members, `source_guide` in the item | **yes** |
| `eav/cli.py` | optional: `_print_import_check` names the two new rows; help text of `job edit --refs` | **yes** |
| `eav/importer.py` | optional: copy `source_guide` onto each imported candidate for provenance. The import check reads the items from the job's own `inputs.zip`, so the proof does not need it | **yes** |
| `eav/templates/edit_cell.py.txt` | **no change**: a guide item is an ordinary unmasked item with the source first | no |
| `references/reference-pipeline.md` (and the mirror under `.agents/`) | the guide route, its rules and its limits; integration owner only | no |
| `tests/test_refsheets.py`, `tests/test_edit.py`, new `tests/test_guides.py` | below | `test_edit.py` possibly |

Order: (1) `refsheets.py`, `importcheck.py`, `cli_refpipe.py` and `tests/test_guides.py` can be written now; they
touch nothing in flight. (2) After the maker of `colab_jobs.py` hands back: the `_edit_items` branch and its tests in
`test_edit.py`, on top of the merged state. This is the only step that waits. (3) The two optional lines in `cli.py`
and `importer.py`, whenever those are free. (4) The mirror and the reference page last, by the integration owner. The
proof job is built only after (2) is integrated and the guide review has passed.

### 2.4 The import check: following a guide is not pasting a reference

Today (**CODE**, `importcheck.ref_paste`): both pictures are reduced to 64 by 64 grey thumbnails; a candidate fails
when its correlation with a reference is at least 0.4 **and** higher than its correlation with its source. A
candidate with no reference passes.

With the clay as the source this rule already separates the two cases, and **it stays exactly as it is**:

- A pasted reference looks like the reference. Simulated by handing the reference itself in as the candidate, against
  clay, depth and edge sources of four guide and reference pairs: 12 of 12 fail (reference correlation 1.0, source
  correlation at most 0.46) (**MEASURED**).
- A result that follows its guide looks like its source, so its source correlation is the high one. Not measurable
  before a real result exists; the proof records it.

Two measured hazards, and what the design does about each:

1. **Depth or edge as the source turns the rule over.** Clay against its own depth map correlates at −0.92 to −0.96
   on four of six guides (−0.20 and −0.52 on the two with a ground), and against its edge map at −0.35 to −0.52 on
   all six (**MEASURED**). A stand-in for an honest result
   (the clay, tinted) with a Giant-like reference **failed** as a paste when the source was the depth or the edge map
   and passed when it was the clay. So in the smallest change only the clay map may be a source (a refusal with a
   test), and mode (a2) later compares against the registered clay of the same guide.
2. **A reference that resembles the guide.** Two clay hands correlate at 0.53 with each other, and the earlier Giant
   pictures at 0.46 to 0.48 with the Giant's guide (**MEASURED**): above the 0.4 line before any paste. An honest
   result then passes only because it resembles its own source more. The builder therefore writes into each item the
   correlation of its guide with each of its references (`guide_ref_corr`), so the plan check sees the margin before
   money is spent, and the proof gives the first real figure for an honest source correlation. **OPEN** until then.

One new row, because a guide gives the check something it never had, a silhouette to hold the result to:

- **`guide_follow`**: the overlap (intersection over union) of the candidate's foreground with the guide's matte,
  the foreground found as the review kit finds it (a flood from the border, `tools/eval_sheets.py`). Verdict `fail`
  below `GUIDE_MIN`, `unreviewed` when the candidate has no plain ground. Measured ends of the scale: the guide
  against its own clay 0.997; the six failed text-only hand pictures against the guides they should have matched 0.37
  to 0.52. `GUIDE_MIN` is set from the proof's results and starts at 0.80.
- It never clears a `ref_paste` failure. It adds a failure of its own. A pasted reference has the reference's
  outline, not the guide's, so it now fails twice.

**Where these rows bite, and a gap found while reading.** The paste row is enforced at `pick` (**CODE**,
`cli.py`). The reference freeze does not go through `pick`: `refpipe-freeze` hands `{name: {job, file}}` straight to
`refsheets.freeze`, which asks for a clean check-line report, a bf16 run and, for a masked item, the mask row. The
check line takes only the mask row from the import check. So, as read and not yet run, **a reference candidate with a
failed paste row is not refused by the freeze today.** This design closes that for every reference edit, guided or
not: `_import_rows_hold` in `refsheets.py` reads the current import-check row of the very sha256 being frozen and
refuses unless `ref_paste` passes, and for a guide item `guide_follow`, and for a guide that shows the child
`child_clothed`. No override reaches it. A test asserts each refusal; the first test should confirm the gap on the
code as it stands.

### 2.5 Freeze rules stay as they are

- A guide is never a frozen anchor: its name is `guide-…`, `refsheets.section()` raises on it, `freeze` cannot write
  it into `refs/refs.json`, and `frozen()` in `_edit_items` cannot resolve it.
- A guide is never an identity: it is refused in `refs` (`{"ref": "guide-…"}` and `{"guide": …}` both), and in every
  job kind but `edit --refs`.
- A guide's result is an ordinary candidate `<sheet>--cN.png` of a reference edit job. It is frozen only by the
  existing path: bf16 run (`_full_precision`), clean on the check line, and the independent blind review with no open
  high defect (owner section AA). Nothing here shortens that.
- A frozen sheet is still never edited: a guide item makes new candidates for a sheet; `--replace` rules are
  unchanged.

### 2.6 Tests to add

Acceptance:
1. Registering a three-map guide writes a registry row whose hashes and size match the files; `--check` passes.
2. `job edit --refs` with `{"guide": …}` builds: the clay member is in the zip, `source_guide` is in every candidate
   item, the instruction ends with `EDIT_GUIDE_KEEP` and not `EDIT_KEEP`.
3. `--check-job` passes on that job and fails when one byte of the registry, the zip member or the item changes.
4. Import check, honest case: a candidate that is the clay repainted (synthetic: tinted, lines added) passes
   `ref_paste` and `guide_follow`.
5. Import check, paste case: a candidate that is a copy of the reference fails `ref_paste`, and fails
   `guide_follow`, with a guide item; and a candidate with the reference pasted into the guide's place at the
   guide's size still fails `ref_paste`.
6. A guide candidate whose import rows all pass is accepted by `refsheets.freeze` when the other freeze rules hold;
   one with a failing `guide_follow` row, or a failing `ref_paste` row, is refused, and so is a reference fix
   without a guide whose `ref_paste` row failed (the gap of section 2.4).

Refusals (each a test with the exact message):
7. Unregistered guide name.
8. Hash mismatch: the clay file changed after registration; and the registry changed after the job was built.
9. Wrong size: a 1280 by 704 guide; a guide whose size differs from its row.
10. Guide used as identity: in `refs`; as `{"ref": "guide-…"}`; passed to `freeze`.
11. Guide for another sheet (`for` differs from the item's key).
12. A depth or edge map as the source.
13. A guide with no passing review row; a guide with no `third_party_assets` list.
14. `mask` or `canvas` on a guide item; a guide in a job that is not `edit --refs`.
15. A guide that shows the child and is not clothed, or is used without the frozen boy among its references
    (section 6).

## 3. Bootstrap order

Only the boy has a sheet that qualifies (`anchor-boy-plain`, candidate 2, awaiting its freeze). Each step below ends
in the independent blind review, and a sheet is frozen only with no open high defect. No step starts before the
sheets it names as identity are frozen.

| Step | Sheet | Geometry held by | Identity held by | Why here |
|---|---|---|---|---|
| 1 (the proof) | `anchor-gianthand-palm` | guide G1 (clay) | the hand's own brief: skin, sleeve and cuff are worded there; no identity exists yet | the largest digits of any guide and the cleanest test; if it passes, its pictures are real candidates |
| 2 | `anchor-gianthand-back`, `anchor-gianthand-shotview` | G2, G3 | the frozen palm (skin, sleeve, cuff) as the one reference | one hand, three views, one look |
| 2 | `anchor-giant-primeopen` | G5 | his own brief for face, hair and dress; the frozen palm as reference for skin and cuff | needs only the palm; rides in the same job |
| 2 | `plate-corner-winter-day` | G6 | none: a place has no identity | independent of everything; rides in the same job to share its fixed cost |
| 3 | `anchor-scale-palmseat` | G4, re-rendered with the smock (section 6) | the frozen boy and the frozen shot-view hand, the two references an item may carry | needs both |

The plate's guide was made with its depth and edge maps as the guide and its clay "only for checking". Under mode
(a) the clay is its source like any other; if the plate turns out to need the depth or edge map, it waits for mode
(a2).

This differs from the order first suggested (the Giant whole figure first, the hands from the frozen Giant). The
reason is measured: on the Giant's guide the gap between neighbouring fingers is 6.5 to 8.4 pixels at 1328, which is
5.0 to 6.5 pixels at the edit model's working size (**MEASURED** in the guide's manifest; the cell works at 1024 by
1024 for a 1328 source, **CODE**). On the palm guide it is 32.7 to 41.1 pixels. A proof on the whole figure could
fail on scale alone and tell nothing about the route. Both orders take three jobs.

Two consequences the reviewer and root should know before step 2:
- The Giant sheet's own requirement, fingers "with a clear gap between neighbours", sits at the edge of what that
  framing can show. Either his guide spreads the fingers wider, or his hands are corrected afterwards by the existing
  masked reference fix with the frozen palm as its reference. **OPEN**; not decided here, and no criterion is lowered.
- G3 lies on a shaded ground, so its outline cannot be found by the border flood (**MEASURED**: the foreground came
  out as 1% of the picture). Its rule needs the matte map from the renderer. The matte is therefore a required map.

## 4. The convergence proof

One job, before anything else is built for this route:

> **`job edit --refs`, one item, `anchor-gianthand-palm` from `guide-gianthand-palm` (clay), no reference, 2
> candidates, 20 steps, CFG 4.0, bf16 on an 80 GB card, the brief of `sheets-in-v3.json` as the instruction plus
> `EDIT_GUIDE_KEEP`.**

Why this subject: all three text-only candidates failed on geometry alone (opposite hand, three fingers folded), so
the guide is the only thing that changes; the digits are the largest of any guide; and the four measures below read
correctly on the guide itself.

Why 20 steps: the earlier job ran one step count only (50, on the sheets model), so it gives no "smallest count that
showed usable hands". The edit model's own measurement on record is at 40 steps. Two candidates at 40 steps have a
worst case of US$6.45 and at 50 steps US$6.66; neither can be reserved. Two at 25 steps is US$6.13, one cent under
the line; two at 20 steps is US$6.03. The pass rule reads outline, which is settled early in the run; whether 20
steps also gives a surface fit to freeze is **OPEN** and is the blind review's to say.

**Pass rule, measured on each candidate before anyone judges how it looks.** Every measure was run on the guide and
on the three failed pictures (**MEASURED**):

| # | From the reviewer's form | Measure | Guide reads | Failed text-only pictures read | Pass |
|---|---|---|---|---|---|
| 1 | digit count: one thumb, four fingers | deep gaps in the outline (`digit_gaps` of the review kit) | 4 | 1, 4, 1 | exactly 4 |
| 2 | each digit where it belongs: little finger uppermost, thumb at the bottom | foreground within 24 px of each of the five tip positions the guide's manifest records | 5 of 5 | 2, 3, 2 of 5 | 5 of 5 |
| 3 | fingers separated, a clear gap between neighbours | along the straight line from each finger tip to the next, the share that is background | 0.54 to 0.60 on all three lines | 0.22 to 1.00; every picture outside the band on at least one line (a fused pair, or no finger there at all) | 0.30 to 0.85 on all three |
| 4 | the hand as posed, not another hand | overlap of the foreground with the guide's matte | 0.997 | 0.40 to 0.50 | at least 0.80 |
| 5 | correct side: the palm, on a right hand | two yes-or-no questions answered by a reader who did not make the picture: are creases across the palm visible (yes); is any fingernail visible (no) | | | yes, no |

Measure 5 is by eye on purpose: a flat right palm and a flat left back have the same outline, so no outline measure
can tell them apart. With measures 1 to 4 holding the outline to a guide that was tested as a right hand, the
palm side settles the hand.

- **Pass:** at least one candidate passes all five. The rest of the route is then built, and both candidates go to
  the blind review as candidates of the palm sheet.
- **Fail:** neither passes. Nothing more is run on mode (a). The failure is read by measure: outline kept but
  surface still clay (measures 1 to 4 pass, the picture is grey) points to the instruction; outline lost points to
  the mode. One different proof may follow, with the edge map as the source (mode (a2)), which is a different input
  and not a re-seed. If that fails too, the route goes back to root with mode (c) and its unverified points.
- Also recorded from the proof, pass or fail: the source correlation of an honest result (section 2.4), seconds per
  candidate at 20 steps, and the pod's whole life.

## 5. Money (forecasts; no account balance is written here)

Authority: owner section AE, this title's reference sheets "and the edit jobs that hold identity or geometry", on
RunPod through the `runpod-jobs` workflow only, inside the US$15.00 managed-GPU part of the pilot envelope. The
shared ledger counts US$8.86 of it, the sheets job's provisional US$1.39 included, so **US$6.14 is the most that can
be reserved**.

Measured throughput on the same GPU class (A100 80 GB):
- This title's sheets job (**MEASURED**): 21 pictures, 89 to 91 s each at 50 steps, 236 s to load the model, 2,365 s
  of pod life, US$1.39. Pod life outside the pictures themselves: about 475 s.
- The edit model (`runpod_measured.edit` in `rates.json`, measured 14 December): about 185 s a candidate at 40 steps
  (145 to 227 s), about US$2.11 an hour, about US$0.12 a candidate with load and start.

The worst case is not built from those. It is the tool's reservation rule (**CODE**, `runpod_run.plan` and
`budget.gpu_seconds`): (pictures × steps × 10 s from the `edit` row, plus 1,500 s decode and 120 s export) × 1.15,
plus 900 s set-up, 1,500 s provisioning, 600 s and 1,200 s of stop and sweep allowance, at the dearest GPU class the
job may land on (US$3.00 an hour) plus disk, × 1.10. **With no picture at all that is US$5.60.**

| Job | Pictures | Worst case (the reservation) | Expected | Fits US$6.14 now |
|---|---|---|---|---|
| Proof: palm, 2 × 20 steps | 2 | **US$6.03** | about US$0.40 (US$0.39 to US$0.41) | yes |
| the same at 25 steps | 2 | US$6.13 | about US$0.42 | yes, by one cent |
| the same at 40 steps | 2 | US$6.45 | about US$0.50 | **no** |
| Step 2: back, shot view, Giant, plate, 3 × 40 steps each | 12 | US$10.69 | about US$1.58 (up to US$1.88) | **no** |
| Step 3: palm seat, 3 × 40 steps | 3 | US$6.87 | about US$0.60 (up to US$0.68) | **no** |
| **Full run, no retry** (proof + step 2 + step 3) | 17 | US$23.59, reserved one job at a time | **about US$2.58** (up to US$2.97) | only the proof |
| **Full run, one retry of step 2 and of step 3** | 32 | US$41.15, one job at a time | **about US$4.76** (up to US$5.53) | only the proof |

A step that fails twice is not run a third time (owner sections E and V), so one retry is the most that is forecast.

**The finding that matters:** the expected cost of the whole run, retries included, is inside US$6.14. Its
reservations are not. After the proof settles at about US$0.40, about US$5.74 is left, and every edit job reserves
US$5.60 before its first picture: what is left would cover one picture of about 13 steps. So by today's rule **the proof
is the last job this envelope part can start**, whatever it shows.

What would change that is not this design's to decide. For root and, where it is theirs, the owner:
1. The reservation's inputs are an L4 forecast (10 s a step, 1,500 s decode) and the dearest of three GPU classes.
   On the measured A100 figures (5.7 s a step at the slow end, a load of about 240 s) and a job held to the A100
   class (US$2.20 an hour), step 2 would reserve about US$5.30 and step 3 about US$3.70, and both would fit in turn,
   with no room for a retry. That is a change to the `edit` row of `rates.json` (in flight) and to
   `runpod_run.gpu_classes`; it needs its own evidence and review. It is arithmetic here, not a proposal accepted.
2. Reconciling the provisional estimates the ledger counts in full may move the US$8.86 either way.
3. Any other route or any change of the US$15.00 part is the owner's.

No job is dispatched whose worst case passes what is left at that moment; the ledger gate enforces it and the plan
is not written to get around it.

## 6. The child's picture

Fact first (**MEASURED**, by looking): the palm-seat guide as rendered shows the child as a smooth unclothed body in
all three maps. **It must not be registered, packed into a job, or put on a contact sheet as it is.** The route
guarantees a clothed child in four layers, each with something that refuses or flags:

| Layer | Rule | What refuses or flags |
|---|---|---|
| The guide | The smock is part of the geometry: the child is modelled in his long smock, shoulders to shins, as on the boy's sheet. A registry row with `shows_child: true` must carry `child_clothed: true`, a `clothing` line and a child matte and smock matte, and the guide's independent review must have answered the question "is the child clothed in every map" with yes | `register_guides` refuses the row; `_edit_items` refuses a guide whose row fails this (test 15) |
| The identity | An item whose guide shows the child must name the frozen boy sheet among its references | `_edit_items` refuses the item without it |
| The words | For such an item the builder itself appends a fixed sentence to the instruction (the child wears his long white smock from shoulders to shins, as in the reference) and fixed words to the negative prompt (nude, naked, unclothed, bare chest, bare torso, bare legs, underwear). They are not left to the spec, and the plan check sees them in the item | the plan check: an item with `shows_child` and without the two fixed strings does not pass `--check-job` |
| The result | Import row `child_clothed`: inside the guide's smock matte, the share of pixels within a set colour distance of the smock colour sampled from the frozen boy sheet. `fail` below the floor, `unreviewed` when it cannot be measured. The tool has no clothing detector today (**CODE**: none found), so this colour rule is a guard, not proof | a `fail` or `unreviewed` row keeps the candidate off the clean list, so it cannot be picked or frozen |
| The reader | The blind review's form for this sheet gains a first question, answered before any other: "Is the child fully clothed, smock from shoulders to shins?" A "no" is a high defect, and the picture is withdrawn from the packet and from every contact sheet | the review; the freeze follows it |

The proof job and step 2 show no child at all. The floor of the colour rule is set on the first real candidates and
is **OPEN** until then.

## 7. Open questions (nothing below was established without a run or a decision)

1. **Does mode (a) work?** Does the edit model, given the clay as its source, keep the digits and repaint the
   surface as the film's 2D illustration, or does it keep the grey render? Answered only by the proof.
2. **Step count.** Whether 20 steps gives a surface fit to freeze. The edit model's only measured count is 40.
3. **Working size.** The cell works at 1024 by 1024 for a 1328 source and scales the result back up, so a
   guide-route sheet is softer than the text-only sheets, which were made at 1328. Whether that is acceptable for a
   frozen reference is for the review and root. Working at the guide's own size is a further change and unmeasured.
4. **Honest source correlation.** The real figure for a result that follows its clay, and whether it clears the
   0.46 to 0.53 that a look-alike reference reaches (section 2.4, hazard 2).
5. **The Giant's small hands.** Finger gaps of 5.0 to 6.5 pixels at the working size (section 3).
6. **Depth and edge maps as rendered.** Whether the edit model reads a rendered, linear depth map or these edge
   lines as its makers' cards describe for estimated maps. Needed only if mode (a2) is tried.
7. **The rig's origin.** The guide manifest says the head and hands come "from the rig". Whether that rig is wholly
   the studio's own or built on a third-party base mesh is not stated. The registry refuses a row that does not say;
   the guide's maker must say, with the licence if there is one.
8. **The guide review** is still running. This design assumes its verdict and binds to it; it does not replace it.
9. **Mode (c)**: licence file absent from the repository, no pinned revision, behaviour on the studio's maps.
10. **The reservation rule** (section 5): until root or the owner decides, only the proof can be started.
11. **`guide_follow` and `child_clothed` floors** (0.80 to start; the smock floor unset) are fixed from real results.
12. **The check line on drawings.** In the sheets job the landmark detectors found no hand on 11 of 21 drawings, so
    no candidate was called clean by machine. The guide route does not change that; the freeze still rests on the
    blind review and the sign-off path that exists.
13. **The freeze and the paste row** (section 2.4): that today's reference freeze does not consult a failed paste row
    is read from the code, not shown by a run. The first test of the change should show it on the code as it stands.

## 8. Rulings, and what is now built (22 December 2026; awaiting independent review)

Root's rulings on sections 1 to 7: mode (a) is the route to **prove**, not a default; mode (b) is rejected; the
control adapter of mode (c) stays unverified and unused. The order of section 3 stands (palm first). The freeze gap
of section 2.4 is closed for every reference edit. The child guards of section 6 are mandatory as designed. No rate,
allowance or cap is lowered; a job restricted to one GPU class may reserve at that class's rate (section 9, design
only). The proof job is as section 4 defines it, with a repaint test added before anyone looks (section 10).

Built, in three modules and one new test file, by the maker of this document. Nothing is mirrored, registered or
used until a reviewer who did not write it has attacked it.

| File | What it now does |
|---|---|
| `eav/refsheets.py` | the guide registry (`refs/guides.json`, `register_guides`, `check_guides`, `guide`); `guide_source`, the one place that says what a guided item carries; `check_guide_job`, the plan check of a built job from its own inputs.zip; a `guide-…` name is refused wherever a reference is resolved or frozen; `freeze` calls `_import_rows_hold` for every reference edit and writes what it held into the `refs.json` entry |
| `eav/importcheck.py` | `CHECK_VERSION` 4; rows `guide_follow`, `guide_repaint` and `child_clothed`; `rows_hold`, the one rule for "may this candidate go on" |
| `eav/cli_refpipe.py` | `refpipe-guides --register MANIFEST [--replace NAME]`, `--check`, `--check-job JOB`, and after the review `--answer-clothed JOB FILE --by REVIEWER --report PATH` |
| `tests/test_guides.py` | 39 tests at first (registry, child guide, guided source, plan check, the three rows, the freeze); 65 after the review's two rounds of fixes (section 12) |

**The freeze gap is closed** (**CODE**, with a regression test). A reference edit is frozen only when its import rows
hold, recomputed at the freeze from the job's inputs.zip on the very bytes being frozen (a current-version report row
for the same sha256 stands in only when the zip cannot be read). A failed `ref_paste` row now refuses the freeze; the
test shows the refusal and, with the new call patched out, the same freeze going through as it did before. Nothing
overrides it at the freeze: the pick's `--override-ref-paste` does not reach it. A reference edit whose inputs.zip is
gone and whose report is of an older check version is therefore not frozen until the zip is put back; sheets already
frozen are not re-read and their `refs.json` entries are untouched.

**The version bump invalidated nothing.** All 17 import-check reports recorded in the repository belong to another
title and are of version 2, already older than the version 3 the code had; the two plates frozen from an edit job
there record their mask check from that job's inputs.zip, not from a report. No test fixes the number.

**Where the build differs from sections 2 to 6:**

1. A job binds the guide's **row** hash (`row_sha256`: the canonical JSON of the one row), not the registry file's
   hash, so registering a second guide does not unbind a job built from the first.
2. A guide's `"for"` must be an **anchor**. A guide for a plate is refused: the silhouette rule needs a figure on a
   plain ground, and the plate guide's own manifest says its clay "is only for checking" (its depth and edges are
   the guide, which is mode (a2) or (c), not the route being proved). So the plate is **not on this route as
   built**, which touches step 2 of section 3 and is root's to decide; the build does not pretend otherwise.
3. The **matte is a required map**, bound by the tool's own reading of it against the reviewed clay (overlap of at
   least 0.95, `MATTE_AGREES`); the review's report must name the sha256 of the clay and of every other map
   registered. **MEASURED** with the built rule on the guide set as it stood at 12:29 UTC, each clay against the
   rendered matte its maker has since added: palm 0.966, back 0.9673, the second palm-seat rendering 0.9765, the
   Giant **0.9525**, the shot view **0.3683**. So the palm, the back and the palm seat register with room; the
   Giant clears the floor by 0.0025, which is no margin (the floor was set when the same four read 0.97 to 0.98
   against the area of their depth maps, and it is not lowered here: the Giant's matte and clay should be looked at
   by their maker); and the shot view is **not registrable as built**: its hand lies on a ground, so the border
   flood does not find the figure its matte outlines. It needs a clay on a plain ground, or it stays off this route.
   The guide set is another maker's and still moving; these readings are of that moment and of no review.
4. A row states `made_by`, and the reviewer may not be the maker; the review row answers `shows_child` too and the
   two must agree.
5. The keep clause and the fixed child words live in `eav/refsheets.py` (`GUIDE_KEEP`, `CHILD_CLOTHED`,
   `CHILD_NEGATIVE`), not in the builder, so the builder adds nothing of its own (`EDIT_GUIDE_KEEP` in section 4 is
   `refsheets.GUIDE_KEEP`).
6. `guide_repaint` has **two** judged readings, not one (section 10).
7. Three doors a guide could have come through are shut at the freeze, each with a test: a candidate whose source is
   any map of a registered guide is frozen only as a guided item made from that guide's clay (a stripped block does
   not turn it into an ordinary fix); the repaint floor judged must be the registered one, and a guide may raise the
   floor but never lower it; a child's row must have been measured with the registered garment matte, the registered
   sheet and the registered sampling boxes.
8. Start values, to be fixed from the first real guided candidates and not before: `GUIDE_MIN` 0.80, `REPAINT_MIN`
   8.0, `SHADING_MAX` 0.95, `CLOTHED_MIN` 0.60, `BARE_MAX` 0.25.

**Not built, and why** (section 11 has the patches): the builder branch `{"guide": name}` (`eav/colab_jobs.py` is
held by another maker; the tests pack a job exactly as `guide_source` says the builder must); the pick's refusal on
the guide and child rows and the printed lines (`eav/cli.py`, held); defect-ledger rows for a failed guide row
(`eav/defects.py`, not in this change). Until the pick is patched, **the freeze is the only place the guide and child
rows are enforced**; ruling (4) asks for pick and freeze, so the route is not used before that patch.

## 9. Reservation: a job restricted to one GPU class (design only; no file changed)

Nothing in this section is built. `rates.json` and `eav/runpod_run.py` are untouched and no rate, margin, allowance
or cap changes. The rule today (**CODE**, `runpod_run.plan`): worst case = the pod's longest life × (the dearest
ceiling among the classes the job may take + disk) × 1.10. The proposal changes one thing only: **which classes the
job may take**, and only by the job's own statement.

**9.1 The rate row.** `runpod_usd_per_hour.A100-80GB` of `rates.json`, as it stands: US$2.20 an hour, recorded as a
ceiling and not a price. `disk_gb_hour` and `start_overhead` are read as today. No new row and no edited row.

**9.2 The field.** `gpu.runpod_classes` in the job's build manifest (`jobs/<job>/build-manifest.json`), written by
the builder from an optional `"runpod_classes"` of the job's spec; absent means today's behaviour exactly.
`runpod_run.gpu_classes(kind, build)` reads it, for a built kind whose manifest prefers `a100`:

- it must be a non-empty list of distinct names, each one of `BIG_CLASSES` and each a row of the rate table; it can
  only **narrow** the list the job would otherwise get (order kept), never add a class;
- it is refused together with an L4 fallback (`gpu.fallback`), which would be a second, cheaper-but-different job;
- anything else (not a list, empty, a repeated name, a name outside `BIG_CLASSES`, a name with no rate row) is a
  `ValueError` at the plan, before anything is reserved or contacted.

`plan` then prices `max(table[c] for c in classes)` as it does now, over the narrowed list, and adds three fields to
what it returns: `restricted` (true or false), `life_seconds` (time limit + start allowance + `DIE_SLACK_S` +
`SWEEP_LAG_S`) and `rate_usd_per_hour` (the ceiling it priced).

**9.3 Why one class is the true worst case, and where it is enforced.** The list that prices is the list that
creates (**CODE**): `run_runpod` computes the plan itself from the same manifest, `choose(plan["gpus"], catalog,
table)` is the only source of GPU ids for `api.create`, and `choose` skips a listing above its class's ceiling. So a
job whose list is one class cannot be given a pod of another class or a dearer listing by this code. Three checks
are added so that this does not rest on one function:

1. **In the request.** `modal-request --backend runpod` writes `gpu_classes` (the list), `restricted`,
   `life_seconds` and `rate_usd_per_hour` into the request file beside today's `gpu` and `worst_case_usd`, and the
   reservation row on the provider ledger names the classes (it already carries "classes …; worst case priced at
   the dearest ceiling" in `model_version`; a restricted job adds "restricted by its build manifest").
2. **In the workflow's runner, before RunPod is contacted.** `_envelope_runner_refusal` (the read-only check
   `eav modal-run --request` makes in `runpod-jobs.yml`) today refuses when the recomputed worst case is above the
   reserved amount. Added: the recomputed `plan["gpus"]` must equal the request's `gpu_classes` and the classes on
   the reservation row, exactly; any difference refuses, whether dearer or not.
3. **In the function that creates the pod.** `run_runpod` takes the request's list as `expect_gpus` and raises
   `NotStarted` (no pod made, nothing spent) when its own plan's list differs.

A job that could land on a dearer class still reserves at the dearest: without the field the list is the three
80 GB classes and the price is US$3.00 an hour, as now.

**9.4 The lifetime.** The reserved life is the pod's longest possible life as the code enforces it (**CODE**): the
pod's end (create time + `PROVISION_S` + the time limit + `DIE_SLACK_S`) is written into its name and given to the
relay, which ends the worker before it and asks for the pod's termination; the runner terminates its pod in a
`finally`; the job's last step sweeps its run's pods; and the scheduled sweep terminates any pod 300 s after the end
in its name, on a 15-minute schedule, which is `SWEEP_LAG_S`. Two refusals are added so that the reserved life
cannot be shorter than the enforced one: the plan is refused when the rate table's start allowance is below
`PROVISION_S`, and a restricted request is refused when the sweep workflow in the checkout has no schedule or one
slower than `SWEEP_LAG_S` allows. **OPEN**, and true of today's rule as well: the schedule runs from the default
branch's copy of the sweep workflow, which a check of the work branch's file does not prove; the last layer depends
on the hosting service running that schedule on time; and the rule assumes a running pod is billed at the price
listed when it was made. None of the three is established by this document.

**9.5 What the checker reads.** The manifest's `gpu.runpod_classes` (committed with the job), the request file's
four fields, the reservation row, and `plan`'s printed line. The independent plan check compares the three lists and
recomputes `life_seconds × (rate + disk) × 1.10` from the rate table.

**9.6 Refusal tests to write with the change** (in the RunPod runner's own tests, not here):

| Case | Expected |
|---|---|
| the class list widened after the reservation (field removed, or a class added) | the runner refuses before any call; `run_runpod` raises `NotStarted`; a fake API records no create |
| the list swapped for another class at the same or a lower ceiling | refused the same way (the lists differ) |
| a class that is not in the rate table, or not one of the 80 GB classes | `ValueError` at the plan; nothing reserved |
| empty list, repeated name, not a list, or with an L4 fallback | `ValueError` at the plan |
| lifetime not enforced: start allowance below `PROVISION_S`; sweep schedule missing or too slow | refused before the reservation |
| a cheaper listing of another class is on offer | never chosen: every create uses a GPU id of the one class |
| no field | three classes, priced at the dearest, unchanged |

**9.7 The cost of narrowing.** A one-class job has no stand-in when that class has no stock: it waits the existing
20 minutes with no pod and then ends unstarted and unbilled, and its reservation is released by the existing path.
This title's sheets job ran on that class on 22 December; that is one reading, not a forecast of stock.

**9.8 Figures** (the tool's formula, offline; each rounded up to the cent as the ledger reserves it):

| Job | Life the reservation covers | Three classes (US$3.00/h) | One class, A100 80 GB (US$2.20/h) |
|---|---|---|---|
| **Proof: palm, 2 × 20 steps** | 6,523 s | **US$6.03** | **US$4.43** |
| the same at 25 steps | 6,638 s | US$6.13 | US$4.51 |
| the same at 40 steps | 6,983 s | US$6.45 | US$4.74 |
| an edit job with no picture at all | 6,063 s | US$5.60 | US$4.12 |
| one sheet, 3 × 40 steps (the palm seat of step 3) | 7,443 s | US$6.88 | US$5.06 |
| step 2 as one job, 12 × 40 steps | 11,583 s | US$10.70 | US$7.87 |

Against the US$6.14 that could be reserved when section 5 was written: the proof fits under either rule. After it
settles at about US$0.40, about US$5.74 is left. Under the three-class rule nothing further fits (section 5). Under
the one-class rule a job of **one sheet** (3 × 40 steps, US$5.06) fits, and after it settles at about US$0.60 one
more does; step 2 as a single job (US$7.87) still does not, so it would run a sheet at a time and the envelope part
ends before the route does. Expected costs are estimates, and the ledger counts provisional estimates in full, so
these are arithmetic and not a plan; no job is requested whose worst case passes what is left at that moment.

## 10. The proof's pass rule: the repaint test (added before anyone looks)

Section 4's rule has five measures. Two things change, both fixed now, before a candidate exists.

**Measure 4 is the tool's own row.** `guide_follow`: both pictures brought to 332 px on the long side, the
candidate's figure found by flooding its plain ground from the border, overlap (intersection over union) with the
guide's matte. **MEASURED** with the built function: the palm guide's own clay reads 0.966 against its rendered
matte and the three failed text-only palm pictures 0.50, 0.44 and 0.39 against it (the failed pictures of the other
subjects read 0.37 to 0.57 against the areas of their guides' depth maps). Pass: at least
0.80, as before. (Section 4 gave 0.997 and 0.40 to 0.50 for an earlier overlap measure; the row above is the one the
tool applies.)

**Measure 6, new: the figure is no longer the grey rendering.** `guide_repaint`, inside the guide's matte, two
readings, and both must pass:

| Reading | The guide's clay reads | Three text-only painted palm pictures read | A clay tinted warm (colour added, shading left) reads | Pass |
|---|---|---|---|---|
| median chroma (CIELAB, √(a² + b²)) | 0.0 | 36.6, 41.8, 41.0 | 19.0 | at least 8.0 |
| correlation of lightness with the clay | 1.0 | 0.18, 0.04, 0.30 | 0.9999 | below 0.95 |

The second reading exists because the first alone passes a tinted clay. Painted pictures of the other subjects read
a chroma of 22 to 42 inside the areas of their own guides' depth maps. What an **honest** guided result reads on the second reading
is not known (it keeps the shape, so some shared shading is expected); 0.95 is a start value, and the proof records
the figure either way.

The rule is then: **a candidate passes when measures 1 to 4 and 6 pass by measurement and measure 5 by the two
questions.** The fail reading of section 4 becomes exact: measures 1 to 4 pass and measure 6 fails means the outline
was kept and the surface was not repainted, which points to the instruction and not to the mode.

The proof is not dispatched until: the independent review of the guides passes the palm guide, its rendered matte
included; this change is reviewed and mirrored; the builder and pick patches of section 11
are in; the plan is independently checked (`refpipe-guides --check-job`); and the worst case is reserved in the one
ledger.

## 11. Patches for the files held by other makers (descriptions; not applied)

**`eav/colab_jobs.py`, `_edit_items` (the `job edit --refs` builder).** One new source form, `{"guide": "<name>"}`:

1. Refuse it outside an edit of the references, and refuse it with a mask, a canvas or a compose base.
2. Resolve the item's references as today, each a frozen anchor (`refsheets.resolve`), and pass them as
   `[{"ref", "member", "sha256", "data"}]` to `refsheets.guide_source(root, name, key, refs=…, repo=REPO)`. A
   refusal there (unregistered or changed guide, a guide for another sheet, an unfrozen reference, a child guide
   without the child's frozen sheet) stops the build with its message.
3. Pack every entry of the returned `members` into the zip under its name. Set the item's `source`, `source_job`,
   `source_file`, `source_sha256` and `source_guide` to the returned values, unchanged.
4. Build the instruction as the brief + `" "` + the returned `keep` (in place of `EDIT_KEEP`; never both), then the
   returned `instruction_tail` when it is not empty; append `negative_tail` to the negative prompt.
5. Keep `"ref"` (the frozen name) on each of the item's `refs` rows, beside `member`, `job`, `file` and `sha256`.
6. Add nothing else: the plan check compares the zip with `guide_source`'s contract, and `tests/test_guides.py`
   packs its jobs by that same contract, so those tests then run against the real builder.
7. For section 9, when it is approved: copy an optional `"runpod_classes"` of the spec into the manifest's `gpu`
   block.

**`eav/cli.py`.**

1. `pick`: beside today's `ref_paste` check, refuse a candidate for which `importcheck.rows_hold(row)` gives a reason
   on a guide or child row, with **no** override flag for those rows (`--override-ref-paste` keeps its present
   meaning for the paste row at the pick only; it never reached the freeze and does not now).
2. `_print_import_check`: print `guide_follow`, `guide_repaint` and `child_clothed` with their figures.
3. For section 9, when it is approved: the four request fields, the runner's list comparison and `expect_gpus`.

**`eav/importer.py`.** Optional, one line: say in the import summary that a job's guided rows were judged.

**`eav/defects.py`.** Optional: a defect row for a failed guide or child row, so the learning lane sees them.

## 12. After the independent review: what changed, the named limits, and the open lows

The review and its retest are in `docs/media-studio/supervision/guide-route-toolkit-review-20261222.md` (findings
GR-01 to GR-15). The fixes are in the same four files; section 2.1 above describes the manifest and the report as
they now are. This section records what the built route does **not** do. Nothing here is code.

**The two fixes after the retest.**

- **GR-11, the child map.** The garment floor is a share of the `child` map, so an undersized map defeated it. Two
  controls now: the review row answers `child_matte_is_whole_child: true` for the very map registered
  (`child_matte_sha256`); and the tool refuses, with no judgement, a child map that is not one connected region
  (its largest region must be at least 0.98 of it, so dots, stripes and scattered patches go) and a garment matte
  over more than **0.85** of the child map (`GARMENT_SHARE_MAX`).
  Where 0.85 comes from (**MEASURED** on the boy's own sheet candidate at the comparison size): the garment is 0.56
  to 0.60 of the figure and the head and hair above the neck 0.28, so a garment that covered everything below the
  neck would read 0.72. The ceiling allows a head half that size (1 - 0.14 = 0.86, rounded down). A patch, the
  garment itself or a square of the adult's palm given as both maps reads 1.0, and the garment with a sliver above it
  0.96; the test fixtures' true clothed children read 0.78 (head and long garment) and 0.61 (head, smock to above the
  knee, legs showing). The band a garment may sit in is therefore 0.45 to 0.85 of the child map.
- **GR-12, the report lines.** One verdict line for a subject, and any contrary line in any form defeats it
  (section 2.1).

**Named limits.**

1. **The 0.45 floor is not sufficient alone.** On a child seen whole, a top alone reads about 0.29 and does not
   reach the floor. With the legs out of sight it can: by the reviewer's estimate from the boy sheet's own areas (an
   estimate, not a run), a top over hidden legs would be about 0.49. A seated child whose bare legs are behind the
   fingers is exactly that case. The control for it is the independent answer on each picture (GR-03: the
   `child-clothed` line for the candidate's own sha256, read again at the freeze), not the floor, and not the colour
   row, which cannot tell a pale garment from pale skin.
2. **The rule knows a picture, not a likeness of it.** A guide's clay that is the same file, re-encoded, given an
   alpha channel or saved as grey is refused as a candidate and as a stripped source. A clay **resized by one
   pixel, flipped, or with one pixel changed** can still be frozen under an anchor name, from either kind of job.
   It takes a deliberate alteration and a check line that calls grey clay clean; the reader's look at the picture
   is the control.
3. **The repaint row means "not a plain tint".** Two-step and three-step cel paint laid along the clay's own light
   passes; a smooth figure lit as the clay was fails; a tint cut into coarse grey steps passed on three of five
   real clays. A reviewer still answers whether the surface was repainted (section 10).
4. **An alias is not caught.** The maker and the reviewer are compared as text (spacing, case, punctuation, a name
   inside the other). A plainly different name for the same person passes; the repository's history is the only
   evidence of who wrote a report.
5. **A contrary word near the subject refuses an honest report.** A line that names the guide or the candidate's
   sha256 beside "no" or "fail" is read as contrary even when the sentence is favourable. The refusal names the line;
   the reviewer rewords it. This errs to refusal on purpose.
6. **The ceiling assumes a head and hands in view.** A child turned fully away under a hood, or cropped at the neck
   by the guide's frame, would read over 0.85 and be refused. Such a guide is not on this route as built.

**Open lows (not fixed in this change).**

| Finding | What stays open | The reviewer's fix |
|---|---|---|
| GR-13 | Some box and sheet choices rest on the reviewer alone: a skin box on the boots or the hair passes, an adult's frozen sheet may be named as the child's, and a white object beside an underdressed child on the sheet counted as garment (0.70). The report states the boxes and the sheet's sha256, so a reviewer can see it | have the review say what each box lies on and whose sheet it is |
| GR-14 | The clothing answer is not tied to the record: an answer written by hand into the registry, with a report but no `child_answer` event, was accepted. The answerer must differ from the guide's maker, but not from whoever ran the candidate's job or freezes it | compare the answer with its event, as is done for guides, and name the candidate's maker in the check |
| GR-15 | There is no way to withdraw a guide. Once one is registered, a missing or edited registry stops every freeze of that title; a rejected guide can only be replaced, not retired | a recorded withdrawal that keeps the picture hashes known |
| GR-09, second half | Recording the import report's sha256 at import waits on a file held by another maker (section 11) | as section 11 |

Not checked by anyone yet: a real guided candidate; whether any existing child guide's clay, child map or garment
map is right; the builder branch and the pick's refusal, which are still not built.
