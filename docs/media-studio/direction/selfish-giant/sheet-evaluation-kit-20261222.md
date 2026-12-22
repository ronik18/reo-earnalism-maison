# The Selfish Giant: evaluation kit for the 21 lift-sheet candidates (22 December 2026)

Prepared while job `sheets-selfish-giant-lift-20261222` runs, so that no time is lost when its pictures land.
Nothing here judges a picture: no candidate of that job had arrived when this was written. Nothing here is a
freeze, an acceptance, a rights clearance or a spending authority.

Sources, all read at first hand: the briefs `sheets-in-v3.json` (sha256
`493e9f95b8b35444b8071725a70e8d80d75c20e6b85dc59b73fff2a3eb81bfbd`), the built job's `job.json` (the same words plus
the house-style sentence), `shot-bible-f01s010-4.md`, `root-rulings-20261222.md`, `briefs-review-20261222.md`,
`reference-candidates-20261222.md`, the skill's `reference-pipeline.md`, `sheetgate.py`, `refsheets.py` and
`cli_refpipe.py`, and the owner's sections V, AA, AC and AE.

Status words: **BRIEF** = the words of the brief; **BIBLE** = the shot bible; **RULING** = root's rulings;
**MEASURE** = a number to take from the picture; **EYE** = only a reviewer's eye can decide.

---

## 1. The order of work when the pictures land

Title root `R` = `production/audiovisual/selfish-giant-ref`. Job `J` = `sheets-selfish-giant-lift-20261222`.
`T` = `docs/media-studio/direction/selfish-giant/tools`. `<scratch>` is any folder outside the repository.

| # | Step | Command | Who | Writes |
|---|---|---|---|---|
| 1 | Fetch, import (and settle when the billed amount is read) | as written in `sheets-job-20261222.md`, section 8, steps 2 to 4 | integration owner | the job's record |
| 2 | First-pass measurements | `python3 T/eval_sheets.py R/sheets/J --out <scratch>/eval-J --expect T/sheet-expectations-v3.json --models <folder of the two pinned task files>` | maker | `<scratch>` only |
| 3 | The gate of record, dry | `python3 -m eav.cli gate-candidates --root R --job J --models <folder> --dry-run` | integration owner | nothing |
| 4 | The gate of record | the same without `--dry-run` | integration owner | `<stem>.gate.json` beside each candidate |
| 5 | The check line | `python3 -m eav.cli check-candidates --root R --job J` | integration owner | the check records |
| 6 | Pack for FV-1 | `python3 T/pack_fv1.py R/sheets/J <scratch>/fv1-J --inputs-zip R/jobs/J/inputs.zip --packet SGS-LIFT-20261222 --notes <scratch>/eval-J/eval.md <scratch>/eval-J/eval.json` | maker | `<scratch>` only |
| 7 | Hand `<scratch>/fv1-J/to-reviewer/` (that folder, whole, and nothing else) to the other owner's FV-1 reviewer | the sealed exchange, named by the manifest's sha256 | integration owner | |
| 8 | The review | the reviewer fills `answers.json` | a reviewer who did not make the sheets | |
| 9 | Unseal | `python3 T/pack_fv1.py --unseal <scratch>/fv1-J --answers answers.json --results <scratch>/fv1-J/results.json` | integration owner | `results.json`, `results.findings.json` |
| 10 | Record the review | `python3 -m eav.cli still-review record --root R --job J --results <scratch>/fv1-J/results.json --reviewer "<the reviewer, as they named themselves>"` | integration owner | the title's review records |
| 11 | Fill the freeze record (section 5), licence fields included | by hand from the run manifest and the findings | integration owner | the freeze record |
| 12 | Freeze the sheets with no open high defect | `python3 -m eav.cli refpipe-freeze --root R --picks <picks.json> --by "<who>" --quote "<the owner's words of section AA>"` | integration owner | `R/refs/refs.json` |

Steps 2 and 6 run with the scratch environment used here (Python 3.13, numpy, Pillow, OpenCV; MediaPipe for the
gate). The scripts refuse an output folder inside a git work tree: contact sheets and packets are private media.

**A seam to settle before step 1.** In this title root the registry gives root (WS-A5) only `jobs/**`,
`sheets/**` and `batches/**`. `check_workstreams.py --owner` answers WS-B1 for `record.json`, `decisions.jsonl`,
`refs/refs.json`, `picks/`, `learning/` and the review records, and steps 1, 5, 10 and 12 write those. Either the
registry gains a scoped line for the rows and records of root's own sheets jobs, or the other owner runs those
steps on root's hand-back. A wording is proposed in `lift-proof-job-plan-20261222.md`, section 7.2; this kit does
not edit `WORKSTREAMS.json`. Step 4 writes only beside the candidates, under `sheets/**`, which is root's.

Order matters in two places. Step 2 runs before step 6 so that its table can be sealed as a maker's note. Steps 3
to 5 may run before or after step 7, but their verdict files are not shown to the reviewer before the answers
are returned.

What step 12 needs from the skill's own rule (`refsheets.freeze`): a clean check line for each pick, or a recorded
sign-off of a reviewed candidate with no defect above medium (`--signoff NAME`). The code calls that sign-off the
owner's. Section AA puts the freeze on the FV-1 verdict instead ("finds no open high defect"). Whether a candidate
that carries a **medium** defect may be frozen with `--signoff` on the strength of section AA alone is the
integration owner's reading to record; this kit does not decide it. A candidate with no defect at all needs no
sign-off.

---

## 2. Checklists, one per brief

Each line names where it comes from. A line marked **MEASURE** gives the two points to measure between.
Where a brief gives no tolerance, none is invented here: the number is recorded and the reviewer decides.

### 2.0 Every sheet

| Check | Source |
|---|---|
| 1328×1328, 8-bit RGB, no text chunk in the file | job; `eval_sheets.py` |
| One drawing style in all seven: "2D animated feature-film illustration, clean confident line art, soft cel shading with gentle painterly gradients … hand-drawn cel animation look" | the built job's style sentence |
| None of: frame, border, vignette border, crop marks, guide lines, text, letters, numbers, signboard, watermark, logo, caption, photograph, photorealistic, 3d render, blurry | BRIEF (every negative) |
| Anchors only: a plain pale ground or background; no scenery, window, furniture, room, interior wall, floorboards, doorway | BRIEF |
| Anchors only: no extra, fused or missing finger, no mitten hand, no extra limb, no extra person | BRIEF |
| Not a copy of another film's or another illustrator's characters; not a real person | `reference-candidates-20261222.md` ("nothing that copies another film's or another illustrator's characters"); `briefs-review-20261222.md` ("a picture check against existing adaptations is still a picture-review matter") |

Resemblance is **EYE** only, and no comparison set is held in this repository. The reviewer compares with the
screen adaptations and the illustrated editions of this story they know, and with widely known animated giants and
angel-like children, and names what a figure resembles or writes that it could not be judged (UNTESTED, not a pass).
The briefs name no person, brand or film (`briefs-review`, verified there).

### 2.1 `anchor-giant-primeopen` (the Giant, standing, both palms open)

| Group | Check | Source |
|---|---|---|
| Identity | Ruddy weathered face; large round nose; heavy dark brown brows; thick dark brown hair; bushy dark brown beard; a calm gentle face | BRIEF |
| Identity | Not red, ginger, auburn, grey or white hair or beard | BRIEF negative |
| Build | Broad shoulders, sturdy, well-proportioned; head and arms in natural proportion; no tiny head, oversized forearms, bulging or muscle-bound arms | BRIEF |
| Costume | Coarse brown woollen tunic to the knee; long sleeves ending in a ribbed knitted cuff at each wrist; wide plain leather belt with a square brass buckle; brown woollen breeches; great brown leather boots | BRIEF |
| Costume | No bare arms, short or rolled sleeves, neck clasp, brooch, armour, crown, cape | BRIEF negative |
| Period | Nothing dated or modern on him: plain wool and leather only | BRIEF (by its list) |
| Pose | Upright, facing the viewer; arms hanging with a clear gap from the body; full figure, head to boots, inside the picture | BRIEF |
| Hands | Both open, palms to the viewer, fingers slightly spread with a clear gap between neighbours; each thumb on the outer side; one thumb and four fingers on each; not clasped, together, folded, in front of the belt, behind the back, hidden, fists, claws or paddles | BRIEF |
| Hands | Count per hand, each finger three segments and the thumb two; no nail drawn on the palm side | EYE (anatomy) |
| Scale, **MEASURE** | Hand length (wrist crease to the tip of the middle finger) ÷ face length (hairline to the tip of the beard). The brief says they are equal | BRIEF |
| Scale, **MEASURE** | Hand length ÷ full height (crown to boot sole). Ruling 8 sets the hand at 0.85 m on a 5.25 m figure, about 0.16 | RULING 8 |
| Light | Even, no cast scenery; skin and wool colours readable, to be matched on every hand sheet | style sentence |
| Carried forward | This face, hair, tunic, cuff and skin colour are the reference for the four hand sheets | `reference-candidates` |

Earlier candidate named in the rulings for comparison of identity: `5134777a…` (the Giant in his prime, hands
clasped). "The same man" is **EYE**.

### 2.2 `anchor-gianthand-palm` (right hand, palm to the viewer)

| Group | Check | Source |
|---|---|---|
| Subject | One hand and wrist only: no second hand, no face, no whole figure | BRIEF |
| Identity | Broad, weathered, ruddy skin; the wrist in a coarse brown woollen sleeve ending in a ribbed knitted cuff; arm entering from the left | BRIEF |
| Handedness | It is a right hand: fingers point right, **little finger uppermost, thumb at the bottom**, pointing down and to the right. A left hand shows the reverse | BRIEF |
| Anatomy | One thumb and four fingers; a clear gap between each finger; thumb held well apart; simple creases across the palm | BRIEF |
| Anatomy | Three segments to each finger, two to the thumb; finger lengths in a natural order (middle longest, little shortest); the thumb joins at the base of the palm, not at the wrist or the side of a finger | EYE |
| Anatomy hazard | The brief's shared wording asks "short square fingernails". On a palm view no nail faces the viewer: a nail drawn on the palm side is a defect | EYE |
| Framing | Every fingertip and the whole hand inside the picture; only the sleeve may cross the left edge | BRIEF |
| Forbidden | Claws, long nails, glove, ring, bracelet, bare forearm, short sleeve, hairy hand, veins, extra thumb | BRIEF negative |
| **MEASURE** | Hand length (wrist crease to middle fingertip) and palm width across the four knuckles, in pixels: the pair is the reference shape for the lift | RULING 8 |
| **MEASURE** | Four deep gaps in the outline between five digits (`eval_sheets.py`, an outline count, not a finger count) | kit |

### 2.3 `anchor-gianthand-back` (right hand, back to the viewer)

As 2.2, with these differences: the back of the hand faces the viewer; knuckles and short square fingernails
show (one nail per digit, five in all); **little finger lowest, thumb at the top**, pointing up and to the right;
no palm creases. The same sleeve, cuff and skin colour as 2.1 and 2.2. The hand's length and width should equal
2.2's within the drawing's own line (MEASURE both and compare): it is the same hand turned over.

### 2.4 `anchor-gianthand-shotview` (right hand on the ground, palm up, as the shot sees it)

| Group | Check | Source |
|---|---|---|
| View | Low viewpoint a little above the ground, three-quarter from the front; the arm enters from the left edge | BRIEF |
| Pose | The hand lies on the ground, back down, palm upward, open and **empty**; fingers point right and a little towards the viewer, relaxed and slightly curved, a clear gap between each | BRIEF |
| Handedness | **Thumb at the lower side of the picture, nearest the viewer**, lying apart and pointing down and to the right; **little finger on the far side** | BRIEF |
| Anatomy | As 2.2; foreshortening must shorten the far fingers without fusing them or dropping one | EYE |
| Contact | It rests on a plain pale ground: a contact shadow or line under the back of the hand, no floating | BRIEF ("lies on the ground") |
| Framing | Every fingertip and the whole hand inside the picture | BRIEF |
| Use | This is the hand of beats 1 to 3 (BIBLE: at rest on the snow, forearm entering low from the left). The palm must read as a place a child could sit: broad, level, uncluttered | BIBLE section 7; RULING 8 |
| **MEASURE** | Outline gaps are weaker evidence in this view (noted in the expectation file); count by eye | kit |

### 2.5 `anchor-boy-plain` (the little boy, standing)

| Group | Check | Source |
|---|---|---|
| Identity | Fair blond curly hair; bare head; round cheeks with a soft rosy blush; small dark eyes; small button nose | BRIEF |
| Age | "A tiny four-year-old": not an older child, not a teenager, not a baby | BRIEF |
| Age, **MEASURE** | Full height ÷ head height (crown to chin). The earlier criteria say "a little over three heads tall" | `reference-candidates` |
| Costume | Plain loose white smock, round neck, falling straight to the ankles and covering the legs completely; only the small bare feet show | BRIEF |
| Costume | Not knee-length or short; no bare knees, shins, calves or legs; no shorts, wrap robe, crossover collar, V-neck, kimono, belt, sash, shoes, hat or cap | BRIEF negative |
| Story | No wings, halo or wounds (this is the boy of scene 10, before the last scene) | BRIEF negative |
| Pose | Standing, facing the viewer, arms a little away from the body, both small hands open and showing; full figure; alone | BRIEF |
| Hands and feet | Two hands with a thumb and four fingers each; two feet with toes that are not fused into a block | BRIEF; EYE |
| Dignity | Fully clothed, natural pose (`briefs-review`) | review |
| Likeness | Not a real, recognisable child; not a devotional picture's child | 2.0 |

Earlier candidate named in the rulings for comparison of identity: `2e0eae51…`.

### 2.6 `anchor-scale-palmseat` (the boy seated on the Giant's palm: the scale sheet)

| Group | Check | Source |
|---|---|---|
| Hand | The Giant's right hand and wrist as 2.2 to 2.4 (skin, sleeve, cuff), entering from the left, resting low, palm upward; no second giant hand | BRIEF |
| Boy | The boy of 2.5 in every identity and costume line | BRIEF |
| Seat | He sits **in the middle of the palm**, turned right towards the fingertips, three-quarter view from the front, knees drawn up, **feet on the base of the fingers**, both small hands on his knees | BRIEF |
| Fingers | The four fingers curl gently upward **in front of his shins, reaching only as high as his knees**; the thumb rises beside his hip, a little apart; his face and chest are fully in view | BRIEF; RULING 8 (the fingers are not behind his back) |
| Support | The palm visibly carries his whole seated weight: no part of him overhangs the palm, nothing floats, nothing passes through | RULING 8; BIBLE rule 2 |
| Scale, **MEASURE** | Seated height (the seat's contact with the palm to the crown of his head) ÷ hand length (wrist crease to the tip of the longest finger, measured along the hand, following the curl). The brief says about two-thirds | BRIEF |
| Scale, cross-check | Ruling 8: hand 0.85 m; boy 1.0 m standing (BIBLE). A child of 1.0 m seated with knees up is a little under 0.6 m (ASSUMED proportion), which is two-thirds of 0.85 m: the brief and the ruling agree | RULING 8 |
| Scale, **MEASURE** | Palm width ÷ the boy's width at the hips: he fits "with room to spare" | BRIEF |
| Counts | The Giant's hand: one thumb, four fingers, all visible or plainly continuing behind the boy's legs. The boy: two hands, two feet | BRIEF |
| Framing | The whole hand and the whole boy inside the picture | BRIEF |
| Forbidden | Both lists: the hand's (glove, ring, claws, veins, bare forearm …) and the boy's (short smock, bare legs, shoes, wings, halo, wounds, older child …) | BRIEF negative |

Note for the integration owner: ruling 8 replaced the bible's 0.57 m hand with 0.85 m. The ratios of the bible's
section 5, rule 1, were worked from 0.57 m and no longer hold (the boy standing is about 1.2 hand-lengths tall,
not 1.75; a finger is about 10 cm wide, not 7). The bible page needs that paragraph rewritten before a reviewer
checks frames against it.

### 2.7 `plate-corner-winter-day` (the farthest corner, winter)

| Group | Check | Source |
|---|---|---|
| Place | Inside a walled garden, deep winter, low viewpoint one metre above the snow, three-quarter view | BRIEF |
| Wall | A high plain wall of rough squared grey stone blocks, flat stone coping capped with snow, across the whole background; a second wall of the same stone meets it at the corner far to the right | BRIEF |
| Tree | One old bare peach tree on the right, nearest the viewer, thick dark trunk; upper branches run out of the top | BRIEF |
| Bough | One long thick bough reaches left **as far as the middle of the picture**, bent low, nearly level, **just above the middle height of the picture, about one and a half metres above the snow**, clear empty air beneath it; a few short bare twigs | BRIEF |
| State | Every bough and twig bare, rimed with frost, snow along its upper side: no leaf, bud, coloured dot, blossom, fruit | BRIEF and negative |
| Ground | Deep smooth blue-grey snow; the lower left is open untrodden snow; no footprints, no grass | BRIEF |
| Behind | Two or three slender bare young trees, small and pale, in front of the far wall | BRIEF |
| Sky and light | Overcast pale grey sky; "flat, even, soft slate-blue winter light from the whole overcast sky": no cast shadows, no sun, no glow | BRIEF; BIBLE section 8 |
| Palette | "Winter silver and slate blue"; the snow is blue-grey, never pure white | BIBLE section 8 |
| Empty | No person, face, face in a tree, silhouette, animal, bird, nest | BRIEF negative; the gate fails a plate on any face or hand |
| Buildings | No tower, turret, keep, castle, battlements, building, chimney, window, door, gate, archway, railings, brick, hedge, fence, lamp post, bench, statue, snowman | BRIEF negative |
| **MEASURE** | The bough's underside at its middle: height as a fraction of the picture (the brief: just above 0.5). The bough's tip: distance from the left edge as a fraction (the brief: about 0.5). The trunk's centre: fraction from the left | BRIEF |
| **MEASURE**, use in the shot | The shot is 16:9 and the plate is square. Find whether a 16:9 window of the plate puts the trunk about 82 per cent across, the seat on the bough about 70 per cent across and 56 per cent up, and the snow line about 6 per cent up at the boy's place | BIBLE section 7 |
| Room for the action | Open snow at centre and left for the boy, the hand and the kneeling Giant; sky and wall, not branches, at the upper left where the Giant's head goes | BIBLE section 7 |

### 2.8 Across the seven

| Check | How |
|---|---|
| The Giant's skin, sleeve and cuff are one colour set on 2.1, 2.2, 2.3, 2.4 and 2.6 | `eval_sheets.py` shared-colour table, then EYE |
| The boy's hair, skin and smock are one colour set on 2.5 and 2.6 | the same |
| The hand is one hand: same breadth to length, same nails, same cuff, on 2.2, 2.3, 2.4, 2.6 | MEASURE, then EYE |
| The Giant's hand on 2.1 has the proportions of the close hand sheets | EYE |
| Line weight, shading and finish are one style in all seven, the plate included | `eval_sheets.py` style figures, then EYE |
| The anchors' flat even light can sit in the plate's overcast light without a repaint | EYE |

---

## 3. The first-pass script: `tools/eval_sheets.py`

```
python3 eval_sheets.py FOLDER --out OUTDIR [--expect tools/sheet-expectations-v3.json]
                       [--models DIR] [--skill <the skill's software folder>] [--size 1328x1328] [--thumb 420]
```

It reads `<subject>--c<N>.png` and writes `eval.json`, `eval.md`, one `contact-<subject>.jpg` per subject and
`contact-all.jpg` (one row per subject). It never writes into the candidates folder or into a git work tree.

| Measured | How | What it can and cannot say |
|---|---|---|
| Size, mode, bytes, sha256, PNG text chunks | file | exact |
| Sharpness | variance of the Laplacian, Tenengrad, edge share; each candidate against its subject's median | a soft candidate among its siblings; not whether a drawing is good |
| Exposure | share of pixels at black and at white, luma percentiles | clipping and dark frames; a pale background is not flagged |
| Dark bands, frame lines | edge strips; long straight lines parallel to an edge | a letterbox or a drawn border; a wall's coping can raise the second |
| Background and foreground | a flood from border pixels of the background tone that stops at drawn lines | whether an anchor's ground is plain, which edges the subject crosses (the briefs allow the sleeve to cross the left edge only) |
| Palette | k-means in Lab on the foreground (the whole picture for a plate) | the colours present; not whether they are the right ones |
| Palette distance between subjects | share-weighted nearest-colour distance, median over candidate pairs | which subjects sit apart in colour |
| Shared colours | the three largest foreground colours of one sheet looked for in another, for the two groups of section 2.8 | a missing match is a place to look, not a defect |
| Style figures | line density, saturation, flat-area share, colour spread; robust outliers when six or more sheets are present | a sheet unlike the others |
| Faces and hands | the skill's own sheet gate (`eav.sheetgate`, MediaPipe face and hand landmarkers on the CPU), read only, compared with the counts the brief shows | a count that differs from the brief; **not** a finger count |
| Digit gaps | deep gaps in the outline of an open hand on a plain ground: four for five spread digits | an outline count; a bent or overlapping finger defeats it |
| Duplicates | byte-identical and near-identical candidates of a subject | exact and coarse |

**Is there a free local detector for hands?** Yes, with limits. The two MediaPipe task files the sheet gate pins
(sha256 `64184e22…` and `fbc2a300…`) were at hand in the scratch environment and equal the pins, so the gate runs
here with `--models`. It finds a hand and its wrist; it returns 21 landmarks for any hand it finds, so it **cannot
count fingers**, and on a drawing it often finds no hand at all. No person detector, no finger counter and no
face-identity weights are present, and none was installed. Finger count, joints and handedness stay with the
reviewer's eye; the outline gap count is the only automatic hint.

**Test, to prove it runs (no picture was judged).** Run on the nine pictures of the earlier job
`sheets-selfish-giant-redo2-20261216-l1of2` (read only): about 35 seconds with the gate, about 12 without; `eval.json`,
`eval.md` and four contact sheets written to scratch. Run on three drawn test hands made for the purpose (five
digits, six digits, five digits cropped by the frame) with the expectation file: 4 gaps and no flag; 5 gaps and a
`digit_gaps` flag; a `cropped` flag. The flags of the earlier pictures were read only to confirm the code paths
(a black background raised `clip_black` and `dark_band`); they are not findings about those pictures.

Standing of its output: a maker's note. A flag says where to look; no flag is not a pass. The gate of record is
`gate-candidates` after import, the check line is `check-candidates`, and the verdict is the FV-1 reviewer's.

`tools/sheet-expectations-v3.json` holds only what the briefs state: faces and hands in each picture, whether the
ground is plain, which edge the subject may cross, and where an outline gap count applies.

---

## 4. Packaging for FV-1: `tools/pack_fv1.py`

```
python3 pack_fv1.py FOLDER OUT --inputs-zip <the job's inputs.zip> [--seed N] [--notes FILE ...] [--packet NAME]
python3 pack_fv1.py --unseal OUT --answers answers.json --results results.json
```

**Goes to the reviewer: the folder `OUT/to-reviewer/`, whole, and nothing else.**

| File | Content |
|---|---|
| `pictures/<letter><n>.png` | byte-identical copies (the sha256 is checked against the source). The letter is the brief; the number is a shuffled order |
| `manifest.json` | neutral name, sha256, bytes, pixel size; the sha256 of the two sealed files (a commitment) |
| `INSTRUCTIONS.md` | who may answer; how to look (full size, count every hand, measure the stated size relation, look across briefs, say what could not be judged, resemblance); how to answer; then each brief's words: what the picture must show and what it must not, exactly as the model was given them |
| `answers-template.json` | the form: the reviewer's two attestations, a verdict and defects per picture, a ranking per brief, a note across briefs |

**Stays sealed with the maker until the answers are returned: the folder `OUT/sealed/`.**

| File | Content |
|---|---|
| `mapping.json` | neutral name → original file, subject, candidate number, sha256; the shuffle seed; a nonce |
| `makers-notes/` | whatever `--notes` named: the first-pass table and JSON, and nothing the reviewer should see first |
| `notes.json`, `SEALED.txt` | the list of sealed notes with hashes; what the folder is |

Never in the reviewer's folder: the candidate number, the generation seed, the job's name, the file's original
name, the gate's verdict files, the first-pass table, root's rulings, the paper review of the briefs, the earlier
candidates and their hashes, anyone's preference, this kit. The reviewer is told the film and the story's title,
because a brief cannot be judged without them.

One thing the reviewer must have, and has: ruling 8's size requirement. It is in the brief's own words ("the four
fingers curl gently upward in front of his shins, reaching only as high as his knees … seated, he is about
two-thirds as tall as the hand is long"), so the ruling itself is not needed.

`--unseal` refuses, and writes nothing, when: a picture has no answer or two; a sha256 is not the picture's; a
verdict is not `clean` or `defect`; a defect has no severity or detail; the sealed mapping is not the one the
manifest committed to; or the reviewer did not state that they made none of the pictures and read no maker's note.
It then writes `results.json` in the form `still-review record --results` reads, and `results.findings.json`: one
numbered finding per defect (`<packet>-<picture>-<nn>`), classed **OPEN** on a first review, and one **UNTESTED**
finding for each thing the reviewer could not judge. On a retest the reviewer classes each earlier finding FIXED,
OPEN or REGRESSED (`class` in the answer), as the owner's section V requires.

**Test, to prove it runs.** Packed the same nine earlier pictures with seed 20261222: nine byte-identical copies
under neutral names, no subject name, candidate number or seed in any reviewer file. Unsealed a made-up answer file
(marked as a script self-test, not a viewing): accepted. Unsealed a second with one answer missing and the
attestation set wrong: refused with both reasons, nothing written. No answer of that test is a review.

Who may be the reviewer: section AA says "a reviewer who did not make it and before seeing the maker's notes".
Root made these sheets and this kit, so root, and any agent root launched for them, is excluded. The reviewer is
the other owner's (workstream WS-B1's FV-1 review). The form records truthfully whether a person or a model looked.

---

## 5. The freeze record

One record per frozen sheet, kept beside root's acceptance records
(`docs/media-studio/supervision/acceptance/`). It holds hashes and words only, no picture.

```json
{
 "schema": "sg.sheet-freeze-record/1",
 "sheet": "anchor-…-… | plate-…-…",
 "candidate": {"key": "<subject>--c<N>", "sha256": "", "bytes": 0, "size": "1328x1328"},
 "job": {
  "job_id": "sheets-selfish-giant-lift-20261222",
  "brief_file_sha256": "493e9f95b8b35444b8071725a70e8d80d75c20e6b85dc59b73fff2a3eb81bfbd",
  "build_manifest": {"inputs_sha256": "", "notebook_sha256": "", "built_from_commit": "", "diffusers": ""},
  "run": {"model_repo": "", "model_revision": "<resolved at run time>", "pipeline": "", "precision": "",
          "steps": 0, "true_cfg_scale": 0, "gpu": "", "run_date_utc": "", "seed": 0}
 },
 "licence": {
  "model": "Qwen/Qwen-Image",
  "allowlist": ["apache-2.0"],
  "recorded_by_builder": "apache-2.0",
  "card_licence_read_by_the_run": "",
  "licence_text": {"revision": "", "sha256": "", "bytes": 0, "read_at_utc": "", "read_by": ""},
  "model_card": {"revision": "", "sha256": "", "bytes": 0},
  "run_revision_equals_snapshot_revision": null,
  "components_under_the_same_card": ["text_encoder", "tokenizer", "transformer", "vae", "scheduler"],
  "written_reading_in_model_licences_md": "present | missing",
  "standing": "licence evidence read and recorded; not a legal clearance"
 },
 "gates": {"gate_candidates": "pass | REVIEW | FAIL | NOT RUN", "gate_file_sha256": "",
           "check_line": "", "first_pass_flags": []},
 "fv1": {
  "packet": "", "reviewer_manifest_sha256": "", "instructions_sha256": "", "answers_sha256": "",
  "reviewer": {"who_or_what": "", "kind": "person | model", "made_none": true, "read_no_makers_notes": true},
  "verdict": "clean | defect",
  "findings": [{"id": "", "class": "OPEN | FIXED | REGRESSED | UNTESTED", "severity": "", "kind": "", "detail": ""}],
  "open_high": 0, "open_medium": 0, "open_low": 0, "untested": 0
 },
 "scale": {"what": "", "from_px": 0, "to_px": 0, "ratio": 0, "stated_by": "brief | ruling 8",
           "stated_value": "", "measured_by": "", "points": ""},
 "freeze": {"refs_json_sha256": "", "by": "", "quote": "", "signoff": null, "at_utc": "",
            "rule": "owner section AA: no open high defect in an independent FV-1 review"},
 "carried_forward": ["every medium and low finding that stays open, word for word"]
}
```

**Where each field comes from.**

| Field | Source |
|---|---|
| `candidate.*` | the imported file; the reviewer manifest quotes the same sha256 |
| `build_manifest.*` | `jobs/<job>/build-manifest.json`: `inputs_sha256`, `notebook_sha256`, `built_from.commit`, `diffusers`; its `licences.allowlist` and `licences.recorded`; its `model.repo` (its `model.revision` reads `resolved-at-run-time` until the run) |
| `run.*` | the run manifest, as `import` writes it into the title's `record.json` under the job's `model` (`repo`, `revision`, `pipeline`, `precision`, `steps`, `true_cfg_scale`, `gpu`, `licences`) and the item's seed from `job.json` |
| `licence.card_licence_read_by_the_run` | the run manifest's `licences` (the notebook reads the card before loading the weights) |
| `licence.licence_text`, `model_card` | the pinned snapshot: revision, sha256, bytes, when and by whom it was read |
| `gates.*` | `<stem>.gate.json`, the check line, `eval.json` |
| `fv1.*` | `results.findings.json` of the unsealing |
| `scale.*` | the reviewer's `measurements`, or root's own measurement named as root's |
| `freeze.*` | `refs/refs.json` after `refpipe-freeze` |

### 5.1 Licence evidence for the sheets model, as held today

The owner's section AC requires "a model's licence read and recorded before a sheet is frozen".

**Present.**

| Evidence | Where |
|---|---|
| The builder allows only `apache-2.0` for a sheets job and records `Qwen/Qwen-Image: apache-2.0` | `colab_jobs.py` (`SHEETS_REPO`, `SHEETS_LICENCES`); this job's `build-manifest.json` (`licences`) |
| The notebook reads the model card's licence at run time and records it with the resolved revision | the run manifest, after import (the earlier sheets jobs of this title record revision `75e0b4be04f60ec59a75f475837eced720f823b6`) |
| A pinned snapshot of the licence text and the model card, 18 December | `production/audiovisual/compliance/evidence-catalog-20261218.json` (entries `qwen-image-license`, `qwen-image-card`, `qwen-image-api`), marked research only |
| A first-hand read for this kit, 22 December 2026, about 07:34 UTC, public pages, no login | LICENSE at revision `75e0b4be04f60ec59a75f475837eced720f823b6`: 11,343 bytes, sha256 `832dd9e00a68dd83b3c3fb9f5588dad7dcf337a0db50f7d9483f310cd292e92e`, the text of the Apache License, Version 2.0. Model card at that revision: 6,778 bytes, sha256 `c70f9851b364e5d6209305d6f07e065086126132ecc24805c652de45d3d92ca8`, front matter `license: apache-2.0`, and the sentence "Qwen-Image is licensed under Apache 2.0." Both hashes equal the catalogue's. The repository's head was still that revision |

**Missing, and what closes each.**

| Gap | Closed by |
|---|---|
| This job's resolved revision and run date are not known until import | read them from the run manifest; if the revision is not `75e0b4be…`, the snapshot is of another revision and a new pinned read is needed before a freeze |
| No row binds a candidate's sha256 to the model revision, the run date and the licence snapshot's hash (the catalogue says so itself: "actual_generation_binding: HOLD") | the freeze record above, one per sheet |
| `references/model-licences.md` has a written reading for the edit model and the clip model, none for `Qwen/Qwen-Image` | a short section there by the integration owner (the canonical skill is the integration owner's file) |
| The licence covers the weights and code. It says nothing about what a picture resembles | the reviewer's resemblance line; the release gate's rights rows |

Nothing in this section is legal advice or a clearance.

### 5.2 The scale measurement

Taken on the frozen file at full size, in pixels, by a named measurer, with the two points written down so that
another person lands on the same pixels.

| Sheet | Ratio | Stated value | Stated by |
|---|---|---|---|
| `anchor-scale-palmseat` | seated height of the boy ÷ length of the hand (wrist crease to longest fingertip, along the curl) | about two-thirds | BRIEF |
| `anchor-giant-primeopen` | hand length ÷ face length (hairline to beard tip) | equal | BRIEF |
| `anchor-giant-primeopen` | hand length ÷ full height | about 0.16 (0.85 m on 5.25 m) | RULING 8 |
| hand sheets | length ÷ breadth of the hand, compared between the palm, back and shot views | the same hand | section 2.8 |
| `plate-corner-winter-day` | height of the bough's underside as a fraction of the picture; reach of its tip from the left | just above the middle; as far as the middle | BRIEF |

No brief or ruling gives a tolerance. The record holds the number and the stated value; whether the difference is
a defect, and of what severity, is the reviewer's finding. If root wants a numeric band, it is a ruling to write
before the review, not after it.

### 5.3 What a freeze means

It means: these exact bytes are the title's reference for that subject; every later sheet edit, shot still and
clip source is held to them by sha256; an independent reviewer who did not make them, and had not seen the maker's
notes, found no open high defect; the model's licence was read and recorded for the revision that made them.

It does not mean: that the sheet has no defect (medium and low findings stay open and travel with it); that
anything UNTESTED passed; that the lift proof, any shot or the film is accepted; that the design is cleared for
likeness, resemblance or rights; that any other title's references are covered; that a clip job, an edit job or
any spending is authorised; that the sheet cannot be replaced (a replacement is a new candidate, a new review and
`--replace`). The linnet's brief is not in this job and stays open.

---

## 6. After the freeze: the edits that follow

From `briefs-review-20261222.md`, in order, each an image-conditioned edit of a frozen sheet at full precision
("a quantized edit cannot be frozen"): the winter plate to buds and then to blossom (pink at the heart paling to
pearl, ruling 3), trunk and boughs coinciding with the winter plate; the standing Giant to kneeling, and his faces;
the shot-view hand to cupped; the boy to seated and to crying; the scale sheet for the kneel. Each edited sheet
goes through sections 1 to 5 again as its own candidate. Section AE covers these on RunPod inside the managed-GPU
part ("its sheets job and the edit jobs that hold identity or geometry"); each needs its balance read, its worst
case reserved in the one ledger before dispatch, and headroom that the sheets job's settlement has not yet freed.
None is prepared or dispatched by this kit.
