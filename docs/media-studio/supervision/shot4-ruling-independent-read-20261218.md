# Independent read: shot 4 (f01s008) at a 16:9 native size, and how it is judged

Read-only. Sources: the work branch at 6015a92b, `origin/codex/literary-v2-20261217` (called LIT below), `origin/codex/thakurda-section-s-20261219` at ac23c9c4 (SJOB), and commit 9d13f1fd (the proposals folder). No network, no paid call, nothing in the repository changed.

## Verdict: OWNER'S DECISION (for items 1 and 2), with changes required before the question is asked

The substance holds. A 16:9 native generation is probably the best use of the single run, and it does not weaken R-PLAT-01. But root's ruling has four problems:

1. **Authority.** It rewrites a criterion that the owner's one-time exception adopted by name as "predefined". The delegation it cites does not reach it: "Wan beat and resolution" is about Wan clips.
2. **Wrong premise.** "1344×768 is what `edit_size` returns for a 16:9 source" is false.
3. **The paste test gets weaker.** Criterion 4's SSIM test becomes close to useless at a 16:9 size unless it is restated.
4. **Not unchanged.** "Hashes unchanged" is not true at the binding level.

Ask the owner one consolidated line, or stay inside root's authority with route (ii) or (i) plus (iv). Item 3 holds once the moment of measurement and the daylight view are fixed. Item 4 holds.

## A. Is 1 + 2 a relaxation, and whose decision is it?

**Frozen contract** (`thakurda/prove/contract-v1.json`, LIT; frozen sha b484b28f…). No row sets a native size or limits upscaling.
- R-PLAT-01 (line 256–261) reads: "H.264 1920x1080 at 24 fps, AAC 48 kHz stereo, no black bars, plays to the end". `glide.cover` fills the frame from either a square or a 16:9 still, so either is compliant.
- R-VIS-01, R-VIS-02 and R-VIS-04 (lines 103–137) are full-size reviews. A 16:9 still does not change them.
- R-VIS-03 ("One drawing style throughout", not mandatory, line 121) is the only row the size can affect, through line weight (see F4).
- `budget.iterations_max` 3 (line 755) is the term section S waives once.

So this is **not a waiver or relaxation of the frozen contract**.

**Section 4** (`docs/media-studio/supervision/literary-paper-edit-review-20261218.md` line 166; the same text is in `proposals/section-s-20261219/FIXED_SECTION4_CRITERIA.md` line 9, at 9d13f1fd): "Delivery: native generation at the scene's still size (1328×1328)."
- A 1344×768 candidate fails the literal text. The restatement changes a test.
- What the clause protects is "not an upscaled or pasted crop". The restatement keeps that, and the native pixels the viewer actually sees go up slightly: about 1328×747 visible of a square against about 1344×756 of 1344×768.
- On picture quality it is therefore not a relaxation. On paste detection it *becomes* one unless the SSIM test is restated (F3).

**Section S** (`OWNER_AMENDMENTS_20261218B.md` line 503 on) decides the authority. The owner wrote: "Independently evaluate both candidates against the **predefined** rejection criteria in section 4". The owner also wrote that the plan may be regenerated "under existing delegated authority", but that wording covers the plan and its approval hashes, not the criteria. Section 4 itself says: "Authority (unchanged): the paid leg needs the owner's own words".

Root's cited delegation (AGENTS.md, 5 December: "a scene's breath_min and cut_at, Wan beat and resolution, …") names Wan-clip resolution among paper-edit calls. It does not name the generation size of a still under a one-time owner exception. The same amendment keeps "deviation from the approved design baseline" and "the owner's own picks, reviews and approvals" with the owner.

**My reading:** changing a predefined criterion of the owner's one-time exception, after the authorisation, is the owner's decision, however sound the change. The answer would differ only if root could show a record that section 4's size clause was root's own tooling parameter rather than part of what the owner approved. I found none: the owner's text cites section 4 as a whole.

The question is cheap: one line, with the evidence below. A judgement made under a self-restated criterion would be contestable (F7).

## B. The advice's arithmetic, checked independently

Glide values were read from the approved plans at 9d13f1fd (`A_NEIGHBOUR.plan.UNAPPROVED.json` and `B_KAILAS.plan.UNAPPROVED.json`, shot n=4): `drift`, zoom 0.03, pan_x −0.04, ease both, 15.489–19.163 s. The code is `eav/glide.py`: `cover` at lines 41–46, `overscan` at 76–87, and the per-frame zoom at 157–158.

| quantity | advice | mine |
|---|---|---|
| cover scale 1920/1328 | 1.44578 | 1.445783 |
| visible band | 1328×747, rows 290.5–1037.5 | 1080/1.445783 = 747.0 |
| unseen share | 43.75 % | 581/1328 = 43.75 % |
| overscan | 1.03005 | 1.03/(1−2·0.04·1.2/1920) = 1.030052 |
| start window | 1289×725.2 | 1289.3×725.2 |
| end, far / near | 704.1 / 700.0 | 704.1 / 700.0 (z = 1.06095 / 1.06713) |
| face 35 % → screen | 64 % / 66 % | 64.1 % / 66.4 % |
| face 60 % → screen | 110 % / 114 % | 109.9 % / 113.8 % |
| 1344×768 cover | scale 1.4286, 12 native rows trimmed | max(1.42857, 1.40625) = 1.42857; 1097→1080 px gives 11.9 native rows |

Every figure reproduces. **One figure differs, and it is a premise, not arithmetic.** The advice says 1344×768 is "exactly what the edit wrapper's own `edit_size` returns for a 16:9 source". That is false. `edit_size(1920,1080)` returns **1376×768**. It returns 1344×768 only for a 1344×768 source, whose aspect is 7:4 (1.75), not 16:9. (`templates/edit_cell.py.txt` lines 29–35; I computed it.) 1344×768 is still a sound choice, for the reasons in C, but it is not "16:9". The ruling's "16:9 size (W×H as dispatched)" must name the exact W×H before dispatch.

The line-weight comparison (1.4286 against the neighbours' 1.4458, "within 1.2 %") uses the wrong baseline; see F4.

## C. Which size: what the records show

**Every recorded run of `Qwen/Qwen-Image-Edit-2511` in this title worked at about 1 MP.**
- The wrapper's `edit_size` uses area 1024², and the visual-style reference says so (LIT `skills/earnalism-audiovisual/references/visual-style.md` line 210: "It edits at about one megapixel at the source's aspect ratio").
- The V2 f01s008 rounds that made the adopted neighbours, for example `jobs/edit-thakurda-v2-f01s008-round3d-20261217/edit.ipynb` and `…round4b…/edit.ipynb` (LIT, notebook lines 936–975), call `edit_size(*src.size)` on the 1328 square. That gives **1024×1024**, which is then `fit_back` (Lanczos) to 1328.
- So the scene's "1328×1328" stills are themselves 1024² generations upscaled about 1.30×. Section S's 1328 native size (SJOB `colab_jobs.py` 833–837, 1007–1010) is 1.76 MP, **a size this edit model has no recorded output at**. 1328×1328 is the text-to-image sibling's size (`SHEETS_SIZES`, SJOB `colab_jobs.py` 109, for `Qwen/Qwen-Image`), not the edit model's.

**Non-square evidence that exists:**
- The Version 1 film edits ran at 1344×768. Their sources were 1344×768 film stills, and `edit_size(1344,768)` = 1344×768.
  - LIT decisions.jsonl line 240: "edit route currently resizes outputs back to 1344x768".
  - Lines 478–486: the batch of 14 December, 12 legs. Line 486: "picked 29 of 52 items on the independent canon reviews".
  - Lines 512–519: round 2.
  - Line 450: model audit, "17 Qwen-Image-Edit-2511" film stills, with all 23 owner-flagged defects traced to FLUX, not to this model.
  - Review: LIT `review/batch-20261214-canon/legs-01-04.md` lines 3–17. Coordinates are "in the 1344x768 still".
  - The references there were 1344×768 stills (`f01s005-4--c1`). Line 461 used an anchor (`anchor-kailas-2 c3`) whose size I did not establish.
  - The documented failure mode is **whole-reference paste**: "the model returned the reference picture f01s005-4--c1 instead of editing the source" in 13 candidates across 10 items (legs-01-04.md, finding 1). Decision 486 counts 16 of 22 for the moustache items.
- Portrait 720×1280 went only through a padded canvas outpaint (decisions 246 and 261; visual-style.md lines 213 on), never through a plain edit at a different output aspect.

**What does not exist:**
- Any run of this model whose output aspect differs from its first input image in the plain (non-canvas) path.
- Any run at 1664×928 or 1328×1328.
- Any run with the pinned section S revision. Version 1 recorded "resolved-at-run-time" (round3d `build-manifest.json`), so revision equality is unknown.

This matters because the first images here are **not 16:9**:
- A's only conditioning image is a 265×320 portrait crop (9d13f1fd `A_NEIGHBOUR.candidate.json`: `"dimensions": [265, 320]`).
- B conditions on the square anchor and the square plate (`B_KAILAS.candidate.json`).

**Ranking of sizes on the evidence:** 1344×768 is the only one of the three generation sizes in question (1328², 1344×768, 1664×928) with accepted outputs of this model, at its own 1 MP working area. 1376×768 (true 16:9, multiple of 32) is equally at about 1 MP but has no record. 1664×928 (1.54 MP) and 1328² (1.76 MP) are both outside every recorded edit run.

## D. Risk-ranked order with exactly one run

Lowest risk first:

1. **(iii-a) 1344×768.**
   - Framing is composed for what is shown (3–8 % glide trim).
   - It is the only size with this model's accepted outputs.
   - It is closest to the neighbours' generated-pixel scale (F4).
   - Residual unknowns: output aspect differs from a portrait or square first image; the pinned revision.
   - Needs the owner's line (A).
2. **(iii-b) 1664×928.** Framing as for iii-a, but 1.54 MP is unproven for the edit model, and it has the largest line-weight gap to the neighbours (1.16 screen px per generated px against their 1.875).
3. **(ii) Square, plan framing words restated for the central band.**
   - Inside root's delegated authority: section S allows the plan to be regenerated with fresh approval hashes, and it costs nothing.
   - But it keeps the unprecedented 1.76 MP, depends on unproven compliance with layout words, and works within the 900-character limit.
4. **(i) Square, judged on screen.**
   - Unchanged authority.
   - Highest framing risk: no value of 35–60 % works on screen (B), and B's "chouki's edge in frame" is likely lost.
   - Also at 1.76 MP.

If the owner declines (iii), use (ii) with (iv), ahead of (i) with (iv).

**Free tests that leave the one run untouched** (CPU only):
1. Render shots 3, 5, 7 and 9 through `glide.render` (flat if no depth map) and read the first and last frames at full size, to confirm the band losses.
2. A 3→4→5 strip with shot-4 placeholder boxes at 1344×768 and in the central band, with the real caption burned in.
3. **Power test of the paste check** (F3): synthesise "pasted" 16:9 outputs (the crop or the plate centred or letterboxed in a 1344×768 frame) and confirm the restated SSIM test catches them, using the stills and plates in the checkout. The identity-crop file is not present, but its pixels reproduce from `97fe4147` bbox [865,295,1130,615].
4. Dry-build the section S job at the new size. Run its tests with a deliberate wrong-size refusal. Run the importer, the adopt step, the depth job, the facegate and the identity QC on a 1344×768 dummy to find any other hidden 1328 assumption.
5. Re-run the forecast at the new size (`rates.json` `edit.native_size` is bound; SJOB `colab_jobs.py` 2859).

None of these tests how the model behaves at a mismatched aspect. Only the run itself can.

## E. Item 3: is it a change of threshold, or only of where it is measured?

**For a 16:9 native** it is only a change of place, and nearly neutral. Delivered rows: start 756/1.03005 ≈ 734; end near 756/1.06713 ≈ 708. A native face share f therefore reads as f·1.046 at the start and f·1.084 at the end. Edge cases flip:
- **Fail → pass.** A face of 32.3–35 % of the native frame passes if it is read at the end of the glide.
- **Pass → fail.** A face of 55.4–60 % of the native frame fails at the end.

**Fix:** state before dispatch that the face share must sit within 35–60 % on *both* the first and the last delivered frame. Equivalently, about 33.5–55.4 % of native height.

**For the square route** the same move is a de facto threshold change. Read on screen, 35–60 % corresponds to about 18–33 % of the square. A candidate at 35–60 % of the square passes the natural reading and fails on screen, and the reverse also holds. Item 3 must say which reading the section 4 authors meant ("frame" is undefined). That is again a clarification of a predefined criterion.

**Daylight L* ≥ 65** is not assigned to a view in item 3. Its 67–78 benchmark was measured on whole squares, including rows no viewer sees.
- Fix: measure it on the native image, as the benchmark was, and also report it on the delivered frame.
- A dark band in the visible region could otherwise pass on the native image while failing on screen, or the reverse.

"Exactly one visible face" judged on the native image is stricter for a square, where a second face in hidden rows fails, and neutral for 16:9. Keep it on native.

## F. What root has missed

1. **The criterion's own premise is false for this scene.** The scene's "1328×1328" stills are 1024² generations upscaled (C). "Native generation at the scene's still size" was never how the scene was made. This strengthens the case to the owner and should be said in the question.
2. **The `edit_size` premise is wrong** (B). Name the W×H, 1344×768 or 1376×768, before dispatch. "W×H as dispatched" lets the size be chosen after the criteria are fixed.
3. **The paste test is defanged.** "SSIM ≤ 0.85 against the crop resized to the same box" already stretches the 265×320 crop to a square (about 1.2× anisotropy). Into 1344×768 the stretch is about 2.1×. A genuine paste, centred or letterboxed, would score low SSIM against a stretched crop and pass.
   - This is this model's documented failure mode (C).
   - Restate the test, without loosening it: maximum SSIM over aspect-preserving placements of the crop, and of the plate and anchor for B, scaled to the box height and slid across it; reject at > 0.85. Apply the same to the square route.
4. **The line-weight baseline is wrong.** The neighbours were drawn at 1024² and shown at 1920/1024 = 1.875 screen px per generated px. The options compare as:
   - 1344×768: 1.43
   - 1328²: 1.446
   - 1664×928: 1.16

   Every route differs from the neighbours. 1344×768 is about as close as the square. The advice's "within 1.2 %" compares the wrong things. This is an R-VIS-03 and criterion 3 risk for every route, so the blind style review in the 3→4→5 strip matters.
5. **"Hashes unchanged" is not true at the binding level.**
   - `section_s_item_sha256` hashes the whole item, including `native_size` (SJOB `colab_jobs.py` 1981–1984).
   - The plan's `approved.section_s` binding stores that hash (SJOB test lines 146–155).
   - The native size is also hard-coded in `colab_jobs.py` 836, 941, 1007, 1010 and 2859, in `importer.py` 352, in `rates.json` `edit.native_size`, and in the job tests.

   Plan text and instruction bytes can stay the same, but new approval bindings, re-reviewed job code and a new forecast are required. Section S allows the bindings and hashes "under existing delegated authority".
6. **Aspect mismatch of the first image.** A plain edit whose output aspect differs from its first image has no precedent (C). Optionally, give B a crop-only 16:9 derivative of the plate as its source, as Version 1's `trim_still_bands` precedent did. That is a crop, not an alteration, but it changes the item hash and the source, so it needs its own independent read. For A, the portrait crop is an approved design. Record that its behaviour at 16:9 is unknown.
7. **Contestability.** The same party that runs the one exception run would be restating its criteria. Record the restatements (size, SSIM placement, measurement moments, daylight view) before dispatch, with this read and the owner's answer, so that nothing is chosen after the images exist.
8. **Scene coherence.** Shot 4 would be the only 16:9-native still in a scene of squares. That is invisible on screen, but `adopt`, depth and QC tools that assume 1328 must be checked (D, free test 4).
9. **Funding route.** The contract's notes say "RunPod spend is not authorised by this contract" (contract notes). Section S lets the run proceed "within existing authorized budgets". Make sure the forecast names the route the standing GPU rule allows, and re-forecast at the new size.

## What I could not establish

- How the pinned revision behaves at any size or aspect with these inputs. Only the run can show it.
- Whether the Version 1 runs used the same revision as the section S pin.
- The size of `anchor-kailas-2 c3`, used in decision 461.
- Whether any tool after import (adopt, depth, facegate, identity QC) assumes 1328. I checked only the section S job and the importer.
- Exact face boxes on the scene's stills. The advice's shot 1/7/9 figures are its own eye estimates, and I did not re-measure them.
- Whether the owner meant section 4's size clause as a binding term or as root's parameter. I found no record either way. The text of section S cites section 4 whole.
