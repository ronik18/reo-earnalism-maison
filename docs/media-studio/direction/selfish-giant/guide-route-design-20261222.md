# The Selfish Giant: guide route for the reference sheets (design, 22 December 2026)

Status: **design only**. No code was changed, no job was built, no paid call was made. Written by the maker of the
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
  rest of the run is expected to cost about US$2.20, but it cannot be reserved until that changes (section 5).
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
  silhouette, white on black). PNGs under `production/` are ignored by git like every other picture; the private
  store holds them.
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
  | `review` | the independent guide review: reviewer, time, verdict, report path and sha256. A guide without a passing review row is refused |

- **Command:** `eav refpipe-guides --root <title root> --register <manifest.json>` trusts nothing in the manifest:
  it re-reads every file, recomputes sha256 and pixel size, checks the rules above and writes the registry, with one
  `refs/guides-registered` event in the record. `--check` re-verifies an existing registry. It lives beside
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
