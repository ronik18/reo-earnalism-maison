# Reference pipeline (reference-v1): the operator guide

**No person in the review loop (owner, 24 December 2026; [autonomy](autonomy.md)).** Where this file says the owner or a person reviews, listens, watches, picks or signs off creative work, that step is met by an independent review (`review/independent/*.json`, `eav.independent-review/1`, `eav/indreview.py`): a reviewer that did not make the work, named as itself, bound to the sha256; a model is said to have heard only through a validated audio check for that language, else the record says `listening: nobody` and the publish verdict says so. Publishing, spending, rights, waivers and scores below a pass mark stay the owner's own words.

The design is `docs/superpowers/specs/2026-12-14-eav-reference-pipeline-design.md` (owner, 14 Dec 2026). This page says
how to run it, which gates stop a title and why, and the measured figures behind the numbers. It carries the 20 lessons
of the Thakurda 14 Dec 2026 RunPod batch: each one is a gate in code (a test names it in
[lessons registry](lessons-registry.json), LR-010 to LR-026 and LR-028) or, where no code can judge it or the owner must
decide, an open entry (LR-027, LR-029) and a checklist line below.

## 1. What reference-v1 is

- `eav init` writes `"pipeline": "reference-v1"` into record.json for every new title; `--pipeline legacy` keeps the
  older route. A record without the key is legacy.
- Pictures are composed, never drawn freely: plates and character sheets come from Qwen-Image, shot stills and fixes are
  Qwen-Image-Edit-2511 items (the plate is the source, at most 2 frozen anchors are the refs). FLUX stills jobs, SDXL
  inpainting and Wan `film_clips` are refused for such a title by what the job loads. A depth-only `film_clips` job (the
  glide camera's depth maps) and local CPU retouch are allowed.
- Motion is the camera glide, plus hosted image-to-video clips for at most 1 shot in 10 per film (section 6).

## 2. The order of a title

| Step | Command | Who |
|---|---|---|
| 1 | `init` (reference-v1), `plan`, narration as today | root |
| 2 | `refpipe-sheets-spec --input SHEETS_IN.json` then `job sheets --spec` (3 candidates per anchor or plate) | root |
| 3 | `check-candidates --job <sheets job>` and `still-review sheet --job <sheets job>` (independent reviewer) | root |
| 4 | Sheet picks, voice and pronunciation list by independent review (`review/independent/*.json`); the quote is the owner's: `owner-sitting --quote "..." --by <owner>` | independent reviewer; quote **owner** |
| 5 | `refpipe-freeze --picks PICKS.json --independent-review` (each pick needs a clean check line, or `--signoff NAME` of a reviewed candidate with no defect above medium, and a review accepting its sha256 as `reference_sheet`); it binds each anchor into the world bible; rewrite each character's appearance text to describe the frozen image. `--by`/`--quote` only for picks the owner made | root |
| 6 | `plan-shots --approve` per scene (V2, V3, V4 hard; V1?, V3?, V4?, V5? advice; unheard splits listed), then `heard` for each split | root and a listener |
| 7 | `refpipe-compose --shots` (learned guards applied), `refpipe-batches`; for any item edited from an existing still, the source canon pass first (`still-review sheet`/`record` over each source, section 6, S10); then the **pilot** edit job (section 4) | root and an independent reviewer |
| 8 | `preflight-spend --runpod-requests`, then `modal-request --backend runpod` (spend facts printed) | spend: **owner's** authority |
| 9 | `import`, the import check (ref_paste, black_bands), `check-candidates`, the canon review per leg, `pick` (root picks the clean candidate with the best `shot-score`), `adopt` per scene | root |
| 10 | fix rounds (`fix-next`, at most 2 per shot, then the fallback), `film --shots`, `qc`, `still-review` on the cut, `film-score` | root |
| 11 | Independent review of the finished cut; the owner only publishes | independent reviewer |

The owner's gates, which no command and no agent passes for them: the sheet picks, the freeze quote, any spend past the
caps or a new provider, the sitting, and the watch. `orchestrate` stops at each.

## 3. Measured rates (14 Dec 2026, A100 80GB PCIe on RunPod)

| What | Figure | Where it is used |
|---|---|---|
| Qwen-Image-Edit candidate | about **US$0.12** and **185 s** each (145-227 s) | `rates.json` `runpod_measured.edit`: the expected cost printed beside the worst case |
| Model load | about **200 s** per job | the same row (`load_s`) |
| A100 80GB on RunPod | about **US$2.11/h** | `runpod_usd_per_hour`; [GPU cost routing](gpu-cost-routing.md) |
| Route limit | worst case at most `FUNCTION_TIMEOUT_S - 60` = **10740 s** a leg | `job edit` names the leg count (18 candidates were 11043 s: 2 legs of 17) and refuses before reserving |

The expected figure is what the owner reads; the worst case is the reservation the caps see. Per-title caps stand
(US$10, and the title overrides in `rates.json`).

## 4. Pilot first (lesson 2)

An edit batch of more than **20** candidates is built only after a pilot. The pilot is an edit job of at most **6** shots
that covers each instruction kind in the batch (identity head, hand removal, object removal, recolour, composition). The
batch spec names it:

```json
"pilot": {"job": "edit-<title>-pilot", "review": "review/<pilot>-canon.json"}
```

The review file is schema `eav.batch-canon-review/1`: `{schema, items: [{key, job, candidates: [{c, verdict, notes}]}]}`,
written by an independent reviewer against the bible. It must cover every shot of the pilot, and at least **0.8** of the
shots must have a candidate with verdict `pass`. `job edit` refuses the batch otherwise (nothing is reserved), and the
pilot's id is written into the batch's job.json (`pilot`).

Checklist (the reviewer's, not code): the pilot holds one item of every instruction kind the batch uses.

## 5. The check line before every pick (lessons 1, 9, 11, 17)

- **Import check (lessons 1 and 9).** On import of an edit job, `review/import-check-<job>.json` judges each candidate:
  - `ref_paste`: the candidate is closer to a ref image than to its source layout (the anchor was pasted). `pick`
    refuses it unless `--override-ref-paste KEY="reason"` records why (the override is kept with the pick).
  - `black_bands`: letterbox bars or a dark edge strip. `pick` prints the fix recipe `centre_crop_rescale` (local CPU).
  Both become rows of `learning/defects.jsonl`.
- **Detectors** (`check-candidates`): hands, faces, identity, extra figure, lettering, edges, blood-like red, black
  bands; sheets run all but edges. A detector the environment cannot run reports `unreviewed`, which is never clean.
  Needs: OpenCV; `pytesseract` with the tesseract binary (lettering); the pinned YuNet and SFace weights
  (`fetch-models`: faces, identity, extra figure); the stills gate's `<stem>.gate.json` (hands).
- **Gate that did not run (lesson 17).** A stills job whose gate was intended but whose `<key>.gate.json` says "face
  check did not run", "hand check did not run", "period check did not run" or "anchor similarity did not run" prints
  `GATE NOT RUN` at import, and `pick` and `adopt` refuse those candidates (calibrated or not) until the gate is rerun
  or a reviewer looks and records `--override KEY="<what you saw>"`. The stills cell now keeps each loader's exception
  in the manifest (`model.gate.load_errors`), since a RunPod pod keeps no stdout. On the 14 Dec RunPod job MediaPipe
  installed and imported and the face `.task` file downloaded (its sha256 is recorded); `FaceLandmarker` creation then
  raised, and the hand model was never reached. Read `load_errors` of the next RunPod stills job before trusting its
  hands and faces.
- **Canon review per leg (lesson 11).** Each leg's candidates are reviewed against the bible by an independent reviewer
  before any pick (`still-review sheet --job <job>`, then `still-review record --job <job>`), in schema
  `eav.batch-canon-review/1` for a batch. A candidate is clean only with no high and no medium defect.
- **Pick.** Root picks the clean candidate with the best `shot-score`. An edit pick writes
  `picks/<job>.adopt-<scene>.json` and prints the `adopt` command (lesson 4): `film --shots` uses an edit pick only once it
  is adopted into the scene, and warns about a newer unadopted one.

## 6. Writing the specs (lessons 1, 6, 7, 8, 15, 16, 18, 19)

The builder lints every edit spec against the world bible before it reserves (`S` codes):

- **S1.** An identity or costume fix of an existing still is text-only, in the bible's words for the character's head
  and costume state. A ref image on an existing still needs `"refs_purpose"` naming what to take from image 2 ("the face
  and costume of the man in image 2"). On reference-v1, refs are frozen anchors only.
- **S7.** An instruction that names a character carries the words of the scene's costume state (the bible's
  `costume_states`: state id, words, scenes), or the item carries that state's frozen anchor.
- **S8.** An instruction never keeps or adds an item of that character's `review_list`.
- **Anchors (lesson 6).** An anchor is the owner's frozen pick; `refpipe-freeze` writes `anchor_files` and `anchor_file`
  (path and sha256) into the bible. Then rewrite the appearance text to describe that image, and read both before any
  batch spec is built (checklist).
- **Source canon pass (lesson 19, S10).** Legs r2-01/02 passed review at 0.4: most failures were canon faults the
  source still already had (Kailas with a full head of hair, a cap, black eyebrows) while the instruction fixed
  something else (a passer-by, the hands). Before any edit batch, canon-review every source still against the bible
  for every character in it (`still-review sheet`, then `still-review record`, over the source's sha256). The builder
  refuses an item whose source has an open fault the item does not list: fold the fix into the instruction and list the
  fault (its detail, or `kind: detail`) in `"source_faults"`, or list it in `"source_faults_later"` and fix it in a
  second, sequenced edit job on the pick (one item per still a job). On reference-v1 a source with no canon review is
  refused; a frozen plate needs none. There is no bypass: a known fault is fixed or the shot is not edited from that
  source. The Selfish Giant runs this pass before its first edit batch.
- **Words the model draws as objects (lesson 15).** "A bald crown with a fringe of short white hair" drew a gold king's
  crown in 3 of 7 candidates. The words are listed, each with its evidence and what to say instead, in
  [lexical hazards](lexical-hazards.json) (first: crown; say "the top of his head, smooth bare skin"). The stills,
  sheets and edit builders, `refpipe-compose` and the bible check (S9) refuse a listed word unless the item (or the
  bible character) carries a `"lexical_ok"` reason. An edit that changes a head (head, bald, scalp, hairline ...) needs
  `crown, king's crown, tiara` in its negative; `refpipe-compose` adds it. Add a word to the list only with a candidate
  that drew the object; keep the list short.
- **One candidate count (lesson 16).** `job stills` refuses a spec item whose own `"candidates"` differs from the
  job's count (`--candidates` or the title's `stills_candidates`), naming each item: before, it built `c1` only for an
  item that asked 3. Make them agree, or build the items of another count as their own job.
- **Face-free close-ups (lesson 18, open; the owner decides).** FLUX.1-schnell drew a hands-only close-up photoreal.
  The stills cell already encodes the house style first (`look_first`), so the style was not cut off at the prompt's
  tail. A lead medium phrase in positive words ("A hand-drawn 2D animated film frame, clean ink outlines and flat cel
  colours.") would change the house style or the content-only prompt rule ([visual style](visual-style.md)), which
  the owner approved. Until the owner decides, look at every face-free close-up candidate for its medium and, as a
  belief to measure, add no surface-texture words of your own ("thin lined hands") to such a prompt; the confirmed
  style pack's words stay. Never write "photograph", even negated: the builder refuses it.
- **A shared pack's light that is wrong for one title: the owner's per-title override.** The confirmed style pack's
  prefix goes on plates (and film stills) unchanged; classic-literature's "candle-warm amber light" put lit candles in
  every Kabuliwala plate, daylight lane included (15 Dec 2026, 54 of 54 rejected). Changing the pack changes every
  title that uses it, so the owner chose `<root>/style-override.json` (`eav.style-override/1`): the pack id and the
  pack sha256 it was approved for, `replace` {exact phrase of the prefix: new phrase}, `approved_by: "owner"` and
  `approved_on`. The builders apply it to every use of the prefix and record its sha256 as `style_pack.override_sha256`
  in the job. A changed pack, a phrase the prefix does not hold exactly once, or a file without the owner's approval
  is refused. Root proposes the wording; the owner approves each override (a design choice, not a paper edit).
- **Composed shots: name the place first, and each character by visible traits (17 Dec 2026).** `refpipe-compose`
  opens a shot with `Picture 1 is <the place's name>; this shot is inside it, by plain bright daylight.` (a day plate
  only; the name is the words before the first colon of the bible's `places` entry, else "the <location>"). Where
  two sheets are placed it names each character as `<Name>, the <shot_noun> of picture N with <shot_traits>`; the
  bible character carries `shot_traits` (one phrase of visible traits, at most 120 characters, e.g. "white side
  hair, a full white moustache, a white kurta and a striped white chadar") and optionally `shot_noun` (default
  "person", e.g. "old man"). Two placed sheets with a missing `shot_traits` refuse, naming the character and the
  field; one sheet uses the field when present. Also in the instruction text: name the sky in a window ("with bright
  blue daytime sky between its bars"); avoid "over his shoulder" and "smiles down" (see lessons, 17 Dec 2026). The wording is measured only in the hand edits of one scene; the template itself has not been run on a GPU.
- **Clean chins (belief, measure on the next batch).** Beards crept back in 4 of 16 pilot candidates despite the
  negative. For a clean chin say "his chin and jaw bare skin, the same colour as his cheeks", not only "no beard" in
  the negative; record the beard rate of the next batch against this wording.

## 7. Shot plans (lessons 5 and 10)

- `plan-shots` stops when the embedded `timing` of `<scene>.input.json` differs from `<scene>.timing.json` (rows, words,
  or start/end by more than 1 ms): refresh the input first.
- On reference-v1 the hard V-rules (V2 more than 3 faces, V3 animal groups over 2, V4 lettering, pointed weapons,
  wounds or blood-coloured stains) and the hosted cap (M1) refuse approval. The codes that end in `?` are advice only:
  V1? (hands in action without a close framing), V3?, V4? and V5? (a horse and carriage without side view and horse
  count).
- Approval lists each cut that falls between words with less than `breath_min` of silence as an unheard split. `qc`
  fails `heard_splits` until each is marked: `heard --film N --scene S --shot K --by <listener>` after listening, or the
  cut is moved.

## 8. Hosted motion (at most 1 in 10)

At most floor(0.1 x shots) hosted shots per film, each naming its role: Kling 4 for hands, props and two people; Veo 3.1
Lite for a facial expression or gesture close-up (bought with ElevenLabs credits it is still Veo 3.1 Lite and counts in
the cap); Seedance 2.5 for background motion without close faces. Image-to-video only, from the shot's picked still
([hosted clips](hosted-clips.md)).

## 9. Spend facts (lesson 14)

- `preflight-spend --root R --runpod-requests` reads the RunPod balance and takes the need from every open RunPod request
  (`worst_case_usd`); a request without it is refused. `--require` defaults to every provider with a need; an unread
  balance never passes. The vidIQ balance comes from the vidIQ connector's balance read, passed as `--vidiq-balance N`.
- `modal-request --backend runpod` prints the expected cost at the measured rate, the worst case, and the need with the
  other open RunPod requests, and stops when a read balance is short. The runpod-jobs workflow's preflight step reads
  the balance before any paid step and refuses an unread or short one.
- A balance top-up, a cap change or a new provider is the owner's.

## 10. CPU retouch or GPU edit (lessons 12 and 20)

| Defect | Route |
|---|---|
| Lettering, small marks, thin rods, cables, a stray line | local `retouch` (0 CU), `:text` or `:ink` for lettering; at most 3% of the frame per region and 6% in all (`retouch.MAX_REGION_FRAC`, `MAX_TOTAL_FRAC`) |
| Dark bands or letterbox bars | `centre_crop_rescale` (local CPU) |
| A face, a hand, fingers, a figure, an animal | GPU edit (text-only on an existing still), then re-compose from the anchors, then reframe, then swap the shot |
| A recolour (a blood-like stain, a wrong costume colour) | GPU edit; never a CPU fill |
| Hair or another light band along a character's outline, against a background of another colour (lesson 20) | not CPU; GPU edit: the inpaint smeared skin tone into the wall and left the grey hair |
| A glow inside the white of an eye, next to the iris (lesson 20) | not CPU; GPU edit: the inpaint pulled the iris colour into the white as speckle |

CPU retouch suits a small isolated mark inside one flat area (a dot on a forehead, thin sky wires masked by tile). A
region that touches an outline, an eye or two areas of different colour goes to the GPU edit.

## 11. Next: after a build (lesson 13)

The `Next:` line after `job` names the job just built. If it names another job, read `status` before acting on it.

## 12. Fixing a near-miss sheet or plate (reference fixes, 15 Dec 2026)

The design is `docs/superpowers/specs/2026-12-15-eav-reference-fixes-design.md` (owner-approved route, 15 Dec 2026).
The Thakurda sheets redo returned 1 clean candidate of 30, most of the rest with one localized fault. Re-rolling the
whole sheet brings new faults, so fix the one region and keep every pixel the review passed. Two routes, chosen by
what the fault is; both make `<name>--cN.png` candidates in a job whose target is `refs`.

| Fault | Route | Cost | Limit |
|---|---|---|---|
| An object to remove on **flat, evenly lit, low-texture** ground (a frame on a bare wall, a figure against plain sky) | `touchup --refs`, op `"heal"` (retouch's harmonic + ring-texture fill, seeded from the image's sha256) | $0, CPU, deterministic | eligible ground only (`patchgate.heal_eligibility`, measured before drawing); 3% of the image an op, 6% an item (`retouch.MAX_REGION_FRAC`, `MAX_TOTAL_FRAC`) |
| A face, facial hair, a prop or clothing on an anchor | `job edit --refs`, items with `"mask"` (QwenImageEditInpaintPipeline repaints the grown boxes; the source is pasted back outside them) | an edit candidate (about 185 s on an A100) | the grown boxes at most 25% of the picture (`colab_jobs.EDIT_MASK_MAX_SHARE`), 1-12 boxes |

Plates, local heal (boxes are source pixels `[x0, y0, x1, y1]`, x1 and y1 exclusive):

```
python3 -m eav.cli touchup --root R --refs --spec specs/plate-heal.json --job-id touchup-<slug>-plates-<date>
```

```json
{"items": [{"key": "plate-narrator-house-day",
            "source": {"job": "sheets-<slug>-redo-l4of4", "file": "plate-narrator-house-day--c1.png"},
            "ops": [{"op": "heal", "box": [698, 488, 854, 740], "note": "empty picture frame on the right wall"}]}]}
```

Anchors, masked edit (`grow` 0-64 px, default 16; `feather` 0-48 px, default 12; not with `"canvas"`):

```
python3 -m eav.cli job edit --root R --rates RATES --refs --spec specs/sheet-fixes.json --job-id edit-<slug>-sheetfix-<date>
```

```json
{"items": [{"key": "anchor-father-default",
            "source": {"job": "sheets-<slug>-redo-l1of4", "file": "anchor-father-default--c3.png"},
            "source_faults": ["off-canon: Father has a grey moustache; canon requires a clean-shaven face"],
            "instruction": "Remove his moustache so his face is completely clean-shaven with a bare upper lip",
            "negative": "moustache, beard, stubble", "seed": 1503, "candidates": 2, "steps": 40,
            "true_cfg_scale": 4.0,
            "mask": {"boxes": [[672, 365, 775, 420]], "grow": 16, "feather": 12}}]}
```

What a heal can and cannot do (review of 15 Dec 2026; `eav/patchgate.py`,
`docs/superpowers/specs/2026-12-15-eav-reference-fixes-review.md`). A harmonic fill is decided by its boundary alone:
it reproduces a flat or evenly graded ground and nothing else. The three Thakurda plate heals of 15 Dec were all
rejected for that reason (a ramp across a sunlight edge, grainy rectangles over a doorway, soft pillars where a lamp's
glow was wider than its box). So the ground is measured before anything is drawn, on the band just outside the
selection:

| Measure | Refuses | Limit |
|---|---|---|
| `plane_p95`: the band's distance from its own best-fit plane | an edge, a second surface, a shadow, a glow | 8 levels |
| `jump_p99`: local contrast along the band | any structure that crosses the boundary, however short | 14 levels |
| `texture_p75`: mid-scale detail that plain grain does not explain | wood grain, planks, hatching, weave | 0.75 levels |

An ineligible heal stops `touchup` before a pixel is drawn (nothing is written, the source stays as it was), leaves one
`heal_patch` row in `learning/defects.jsonl` with what was measured, and names the route: a masked edit of the same
box. The limits and every sample behind them are in `references/calibration/heal-eligibility.json` (89 recorded
fills, the 5 rejected boxes, 13 controls); the gate is strict on purpose and "eligible" only permits the review, it
never replaces it. Statistics of the finished patch (sharpness, grain, lost contrast) were tried and do not separate
accepted from rejected fills, so they are reported for the reviewer and decide nothing.

What the code holds:
- A key is a sheet or plate name (`anchor-<name>-<state>`, `plate-<location>-<tod>`), never a film still key; its source
  is a recorded `<key>--cN.png` of an imported, un-ended `refs` job (sheets, or an earlier refs touchup or edit, for a
  sequenced fix), checked by sha256 against the record. A frozen reference is never a source.
- A masked edit's refs are frozen anchors (`{"ref": "anchor-..."}`) or its own source, as for a composed shot; the
  source canon pass (S10, lesson 19) applies: every recorded fault of the source is in `source_faults` (folded into the
  instruction) or `source_faults_later` (a sequenced fix on the pick).
- The notebook repaints only the boxes grown by `grow`; the output is the source outside them, the model inside, and a
  linear ramp of `feather` px between. The manifest records each item's boxes, grow, feather and changed-pixel share.
  The import check (`mask_outside`) verifies that every pixel beyond the ramp equals the source: exactly, in every
  channel, both files as decoded (a candidate of another size, mode or bit depth, or one that is not a PNG, fails; the
  builder refuses a masked item whose source is not an 8-bit RGB PNG). A masked item always has a verdict, and only
  "pass" passes: `pick` refuses a fail, an unchecked or a missing row with no override; the check line's `fix_outside`
  detector carries the same verdict into `check-<job>.json`; and `refpipe-freeze` compares the very file being frozen
  with its source once more (from the job's `inputs.zip`, or the current import-check row of the same sha256 when the
  zip is not in the checkout). A leak is one `mask_leak` row of `learning/defects.jsonl` per candidate: both sha256,
  the mask's identity, how many pixels and where, the stage, the model, the recovery. The notebook counts the same
  leak before it writes a file and never writes one that leaked.
- The check line judges a fix by two more detectors: `heal_ground` (a touch-up's recorded ops replayed on its recorded
  source, so a heal made before the gate is caught too) and `fix_outside` (the candidate equals its source outside the
  touch-up's review mask or the edit's mask). A `<key>--mask.png`, an overlay or a temporary file is never listed as
  a candidate, by the check line, the still review, the import check or `pick`.
- **GPU status (15 Dec 2026): the pixel guarantee is validated at bf16; picture acceptance is low.** The 18-candidate
  batch ran on an L4 at NF4 (18 of 18 exact outside the mask, 0 usable) and, rebuilt as
  `edit-thakurda-reffix-bf16-20261215`, on an RTX PRO 6000 Blackwell at bf16 (18 of 18 exact outside the mask; an
  independent review accepted 2 of 18, both the same plate with two small figures removed; 0 of 12 anchors). Use a
  masked edit to remove a small object from a simple ground; regenerate a character from a corrected brief instead of
  editing a face. Figures and what remains: [colab profiles](colab-profiles.md), section 5.
- **A reference fix runs bf16 only.** `job edit` with target `refs` refuses a spec whose `min_vram_gib` is below 70,
  and `refpipe-freeze` refuses a candidate of an edit job that ran quantized (`transformer_precision` not bf16).
- **Look at the masks before the run.** `mask-preview <job> --root <title>` writes each masked source with the region
  the model may repaint left bright (`review/mask-preview-<job>/`); a box is pixel coordinates typed by hand.
- `refpipe-freeze` accepts a clean candidate of a sheets job, or of a touchup or edit job whose target is `refs`.
- **The owner's sign-off (owner, 16 Dec 2026: "No high defect, you sign off").** A candidate the check line does not
  call clean is frozen only when all of these hold: the owner names that sheet (`--signoff NAME`, once per name, with
  the usual `--by` and `--quote`); a reviewer looked at that very picture (`review/still-review.json` holds a record
  of its sha256); and the record holds no defect above medium (a high, critical or unknown severity is never signed
  off). The freeze prints, and keeps in `refs.json` (`signed_off`) and in the record, the reviewer's medium and low
  defects and the check line's own rows that did not pass (`fail:<detector>`, `unreviewed:<detector>`), so the owner
  sees what the sign-off carries. A picture nobody reviewed is never frozen; a check report older than the review is
  run again first; the mask, heal and precision rules take no sign-off. A name not signed off still needs a clean
  candidate, and a clean candidate on which a reviewer has since recorded a medium or high defect is refused until the
  check line is run again. `clean` itself is unchanged: a signed-off sheet is not called clean anywhere.
- A reference sheet's hands and faces rows are read only from the sheet gate's own verdict of that very file
  (`gate-candidates`: schema `eav.sheet-gate/1` and the file's sha256). A hand-written or notebook verdict is no gate
  of a sheet, and a verdict that says it could not judge (`needs_review`) is unreviewed, never a pass.

Review steps, as for a sheets candidate: open every `<key>--c1.png` (and a touchup's `<key>--mask.png`) at full size,
`check-candidates --job <fix job>`, the independent canon review (`still-review sheet --job <fix job>`, then `record`),
the owner's sitting (the fix is shown as a fix of its named source candidate), then `refpipe-freeze` of the pick. A heal
on ground it cannot reproduce (a box across a light edge, a warm lamp pool, a doorway, a wooden wall) is refused before
it is drawn and moves to the masked edit; one that was drawn and still shows moves there too. Never retouch the identity,
pose or composition of a frozen anchor: a new pick replaces it (`refpipe-freeze --replace`). An unfrozen candidate's
face fix is allowed only as a masked edit, reviewed at the sitting. GPU SDXL retouch stays refused on reference-v1.
