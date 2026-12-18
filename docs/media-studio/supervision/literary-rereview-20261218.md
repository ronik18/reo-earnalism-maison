# Re-review: literary remediation on `codex/literary-v2-20261217` (pull request 142), findings LR-01 to LR-12

**Verdict: ACCEPT AFTER CHANGES** (records only; the changes asked are P3 record corrections, and none of them blocks integrating the corrected records).

- Head reviewed: `68a3026ff2b8a76a9d66350732787982d845036d`. This is **later** than the announced `e4b4de7c`. The only change after `e4b4de7c` is a new file, `production/audiovisual/the-selfish-giant/recovery/check_pr142_remediation.py` (an offline metadata checker that uses only the standard library and git). It was read but not run.
- Delta reviewed: `a0ae406b..68a3026f`, 3 commits, 14 files (5 added, 9 modified).
- Started 2026-12-18 04:32:41 UTC. Finished 2026-12-18 04:35:50 UTC (both times read from `date -u`).
- Method: read-only. I used `git fetch` of the branch, `git show`, `git diff` and `git grep`, and read the main skill code in the working checkout with grep. Python ran with `-I` only, on data extracted into the scratch folder. No branch code was imported or run. No checkout, edit, commit, push or paid call was made.
- **This review accepts no film, still, reference, estimate, reservation or spending.** It covers records only.

## LR table

| Id | Status | Evidence |
|---|---|---|
| LR-01 audio figures | CLOSED (as records) | `the-selfish-giant/prove/contract-v1.json` `R-score.threshold` (the machine-read threshold field, not a note) reads: -16 LUFS +/-1; true peak <= -1.5 dBTP; narration short-term >= -18 LUFS; voice >= 15 dB over all non-voice sound per scene; cue 17 dB, range 16-18. These match main: `qc.py:170` RESIDUAL_MARGIN_MIN 15.0, `qc.py:173` LUFS -16 +/-1, `film.py:20` SHOT_TP_MAX -1.5, `cue.py:47-48` MARGIN_DB 17 and range (16, 18). The procedure now names `eav qc`. LC-02 is marked REOPENED in the notes, `contract-revision-20261217.json` and the README. No standard is lower than the house rule or the earlier draft. The exact-master measurements are still owed, as the record says. |
| LR-02 a freeze would go through | OPEN (accepted pre-freeze condition) | `frozen` is null and `budget` is still all zero except `iterations_max` 1. `prove.freeze` (main, `prove.py:803-855`) checks only `validate_contract`, the version and `by`. It needs no owner quote for v1 and reads no notes. The delivery's own validation says "contract-v1.json: no problems". **Nothing in the contract or the code would stop `prove-freeze` today.** Only the notes "LC-03 OPEN … No paid dispatch or freeze is authorised" stand in the way. The skill backlog item (a `prove-check` warning on an all-zero budget) is not done on main. |
| LR-03 historical reports rewritten | CLOSED (one wording item, LR2-02) | No historical file was changed in this delta: `git diff --name-status a0ae406b FETCH_HEAD` shows `M` only on two `decisions.jsonl` files, the draft contracts, the estimate, the README and `controlled-proof-20261217.md`. `revalidation-20261217.json` hashes `c3fd79f2…` at both a0ae406b and the head, and the correction record binds that same value. All **17** `before_sha256` values in `thakurda/review/revalidation-provenance-correction-20261218.json` equal the bytes at `b3a61bc4`, all nine v2 rows included (a v2 file at b3a61bc4 has `check_version: 2`). All 16 `after_sha256` values equal the bytes at the head. The blocked in-job report is unchanged (`5398add3…`). Both `decisions.jsonl` diffs add lines only (0 removed). The new Thakurda row names the jobs, code commit `973f765f`, and the before and after hashes. The record says it supersedes "provenance only of" the old file and that the reports and verdicts are unchanged. Both statements are true. |
| LR-04 frozen reference blur flag | PARTLY; the visual judgement CANNOT be verified here | `thakurda/review/native-patch-review-LR04-20261218.json` binds the candidate `07e483d3…f41` and the source `fe68c024…03a` in full, with size 1328x1328, the import report hash `04d7af19…`, the refs.json blob, and the viewed regions (the full frame, plus a 260x360 native crop box [650,440,910,800] that covers the grown mask box). It states `original_asset_creator: false` and `human_review: false`. It claims no acceptance ("not human acceptance, a new quality PASS or re-approval"), and the freeze is unchanged. What remains: (a) the reviewer is an automated image-capable model of the implementing party, not a human; (b) nothing was written to `thakurda/learning/defects.jsonl`, which root's disposition asked for; (c) whether the model downsampled internally is unstated. I saw no image. |
| LR-05 stale matrix | CLOSED (as records) | `recovery/remediation-matrix-20261218.csv` has 62 rows: 22 historical holds; of the 40 unheld rows, 14 are conditional still reuse, 23 HOLD-type verdicts, 1 `CONDITIONAL_POSE_REFERENCE_ONLY` and 2 missing originals. That gives 48 rows marked `HOLD` and 14 marked conditional-pending. All 38 `native_review_state` values equal the verdicts in `unheld-native-review-20261217.json`, with no hash mismatch. The old matrix is unchanged (`b61ce721…` at both commits). |
| LR-06 still-stage rate | CLOSED (as records; timing unmeasured, and the record says so) | `resource-estimate-20261217.json` `still_stage`: route G4 bf16 at 12.4 CU/h. Recomputed: 3243 s x 12.4 / 3600 = 11.170333; plus motion 2.746667 = **13.917000** CU. 37.569728 + 14 = 51.569728, under 60. Sensitivity recomputed: 46 x 11.170333 + 15 x 2.746667 = **555.035323** CU, and 46 x 3243 + 15 x 3090 = 195,528 s. All figures match. The six-attempt HOLD and the RunPod quote condition are stated. The record says the 3243 s duration is an assumption, not a measurement. Nothing is marked reserved, accepted or approved: "unaccepted", "proposed … not an allocation", `fits_existing_title_cap: false`. |
| LR-07 house gates not named | CLOSED (as records) | New mandatory row `R-house-film` (in its threshold field) names: film-score >= 80 and narration score >= 80; R1, R2, R3, R4 and R10; peak silence < -80 dBFS; digital zero over 50 ms (with the 1.6 s fade tail, as in main `qc.py:415-426, 576`); and no score overrides. `R-captions` gains <= 2 lines, <= 42 characters, 1-7 s per cue and <= 20 cps (English `caption_cps` 20.0 in `languages.json`). The scorecard 90/80 is unchanged. |
| LR-08 stale Gemini wording | CLOSED | Estimate `.md`/`.json` and the proof draft `R-budget` now say "Gemini QA only through eav gemini-review and the shared budget". No "blocked" wording remains in either title folder. |
| LR-09 proof draft wording | PARTLY | (a) The excerpt scope is fixed. (b) `R-motion`, `R-independent` and `R-ST-H4` are now `subjective`. (d) The estimate is now called "unaccepted". (e) The six allocation attempts are now separated from generation retries. **(c) is still open**: the note "LR-09 TIMING HOLD remains OPEN" is there, and the blossom/birds timing is not bound. |
| LR-10 contradictory dispositions | PARTLY | LC-02 and LC-03 are updated, and a dated `current_review_disposition` was added. But `dispositions.LC-01` still reads "CORRECTED, awaiting independent review" while `reciprocal_review_scope` says LC-01 is CLOSED. |
| LR-11 untested claims | OPEN (not claimed) | `identity-negative-checks.json` and `background-proof-recipe.py` were not touched. |
| LR-12 self-reviewed stills | OPEN (not claimed) | The 14 conditional inputs are `CONDITIONAL_STILL_ONLY_RECIPROCAL_REVIEW_PENDING`. No reciprocal review was recorded. |

## Other checks

- **Scope.** `check_workstreams.py --owner` was run on all 14 changed paths. 4 returned WS-B2 (all `thakurda/…`) and 10 returned WS-B1 (all `the-selfish-giant/…`). No path is outside the Codex claims. No skill, shared ledger, rates or traceability file was touched. Note: the merge base with `origin/main` (`8642491b`) is 330 commits back and shows `M` on many skill and Thakurda review files. Those changes come from the integration line, not from this delta, and were not judged here.
- **Privacy.** The diff has no signed-link fragment, `/Users/` or `/home/` path, or key-like string. The only matches for "balance" are diff context lines 6 and 7 of `delivery.diff` (existing `thakurda/decisions.jsonl` rows, not added by this delivery). The only URL is the public BTO linnet page.
- **New claims.** No rights clearance, public-domain status, release readiness or new owner approval is claimed. The only owner quote is the 16 December Thakurda sign-off, which `AGENTS.md` records word for word. Every status says it is not AV acceptance.

## New findings

| Id | Sev | Where | Change asked |
|---|---|---|---|
| LR2-01 | P3 | `recovery/resource-estimate-20261217.json` / `.md` | The estimate was rewritten in place under its 17 December name. Its prior hash `900fc041…` is now recorded nowhere on the branch; it is findable only in git. Add `superseded_sha256: 900fc041705386acc7f62ff3965062cfdb30f571c088142c1e6e4ea7bd1b69f9` (with commit `a0ae406b`) to the file's revision fields or to the 18 December decisions row. Alternatively, write future revisions as a new dated file. |
| LR2-02 | P3 | correction record `provenance_correction.historical_report_rewrite_policy`; `controlled-proof-20261217.md`; validation `remaining[0]` | These say "integration-owner confirmation pending". Root already ruled in `CODEX_FINDINGS.md` (LR-03 row): in-place reruns are allowed with a decisions row and true before values. Cite that ruling and state that both conditions are now met. |
| LR2-03 | P3 | `recovery/pr142-remediation-validation-20261218.json` | (a) `remaining` still says LR-04 was "not inspected", which is stale after `e4b4de7c`. (b) `root_independent_rerun` should name which agent ran it, so it is not read as the integration owner's independent check. |
| LR2-04 | P3 | `thakurda/learning/defects.jsonl`; LR-04 record | Record the LR-04 outcome as an observation in the defect ledger, as root's disposition asked (advisory metric, no new high defect found in a model viewing, no human viewing). Also state whether the viewing model resized its input. |
| LR2-05 | P3 | `recovery/contract-revision-20261217.json` `dispositions.LC-01` (and LC-04 to LC-07 if they carry the same text) | Bring the dispositions in line with `reciprocal_review_scope`, or mark them as historical. |

LR-02 is not a new finding. It stays a P1 pre-freeze condition, and the machine guard belongs to the integration owner's skill backlog.

## Not verified

- No media was seen. The LR-04 visual judgement, the still verdicts and every listening or visual claim are the implementer's.
- `check_pr142_remediation.py` was not run. It reads the working tree, which is not at the branch head. I did not reproduce the delivery's 7 mutation tests or its `validate_contract` run.
- The CU rate 12.4/h and the 37.569728 counted spend were taken from the records. I did not check them against the shared ledger.

## Root's own spot checks and dispositions (2026-12-18T04:37Z)

Root re-ran three of the reviewer's checks on head `68a3026f`: the changed-path list (14 paths, all under
`production/audiovisual/thakurda/` and `production/audiovisual/the-selfish-giant/`); the "before" and "after" hashes of
the two `import-check-edit-thakurda-reffix-20261215-l{1,2}of2.json` reports against the bytes at `b3a61bc4` and at the
head (all four equal the correction record); both decisions files only gained lines; the draft contract is unfrozen and its
`R-score` threshold carries the house figures. Dispositions are in `CODEX_FINDINGS.md` under the same date.
