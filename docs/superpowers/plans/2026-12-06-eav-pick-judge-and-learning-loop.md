# eav pick judge and learning loop Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Let root pick the best still or clip take itself, from a blind multi-reviewer critique with a measured decision rule (Phase A), then learn from the outcomes and run a bounded rebuild loop (Phase B).

**Architecture:** `eav choose` is a two-phase file handshake like `critique --judge`: it writes a relabelled, shuffled request and sheets, root's read-only sub-agents write review files, and `choose --apply` applies a pure decision rule and records the pick through the existing `pick` path or `clip-picks.json`. Phase B adds an append-only learning ledger, bounded policy tuning checked by a backtest, and a thin resumable `evolve` driver over `orchestrate` and `critique-loop`.

**Tech Stack:** Python 3 (stdlib, PIL, numpy as already used), pytest, ffmpeg for frame strips, the existing `eav` CLI (`skills/earnalism-audiovisual/software/eav`).

**Spec:** `docs/superpowers/specs/2026-12-06-eav-pick-judge-and-learning-loop-design.md` (approved by the owner, 6 Dec 2026).

## Global Constraints

- Code in `skills/earnalism-audiovisual/software/eav/`, tests in `software/tests/` (synthetic fixtures under `tmp_path`, never `production/audiovisual`). Every changed file is copied to the same relative path under `.agents/skills/earnalism-audiovisual/` in the same commit (`tests/test_skill_files.py::SkillFileTests::test_mirror_identical`). Remove any `.pytest_cache` under the skill before running it; run pytest with `-p no:cacheprovider`.
- `SKILL.md` has 259 lines and must stay under 260: add no lines to it; fold the pointer into an existing line. All command docs go in `references/`.
- No title, slug or language literal in `eav/` code (`tests/test_title_literals.py`).
- `eav choose` itself makes no provider call and spends nothing. No publishing. Never commit `production/audiovisual/*.lock`. No git reset, stash or force push. Production data is touched only in the final operational tasks.
- A candidate with a certain-fail (`gate` `pass` false and `needs_review` false; motion `pass` false; facegate or identitygate red) is ineligible. `--override-fail` is never used by root.
- Decision rule values (starting policy, `references/choose-policy.json`, `eav.choose-policy/1`, version 1): dimensions `composition`, `anatomy`, `period`, `identity`, `motion`, `story` scored 0 to 4; weights 0.20, 0.25, 0.20, 0.15, 0.10, 0.10 (stills drop `motion` and renormalise); `min_dimension` 2; `margin` 0.4; `min_reviewers` 2; evidence required for any score under 3; bounds for tuning: margin 0.2 to 1.0, `min_dimension` 2 to 3, weight 0.05 to 0.40.
- Defaults taken: `packaging-pick` is recommendation only; vidIQ is not called; one in four autonomous picks of the first film goes to the owner as a one-line glance; stills `--apply` is enabled only after a backtest of at least 70 percent agreement on owner picks made from three or more candidates.
- Every autonomous decision is logged with `scripts/decide.py` kind `pick` (add `pick` to its KIND list in Task 5).

## Review Focus

1. Stale request: a candidate file changed after the request was written; `--apply` must refuse (Task 3 test `test_apply_refuses_changed_candidate_file`).
2. A review that cites a label not in the request, omits evidence for a score under 3, or comes from a single reviewer; the decision must be `needs_owner`, never a pick (Task 4).
3. Every candidate is a certain fail: result `no_pick_redo`, nothing written (Task 4, Task 5).
4. A shot with only one take: no reviewers needed, recorded as `only_eligible` and flagged in the report (Task 4).
5. Re-running `--apply` twice, or applying after the owner's own later pick: no duplicate or overwrite of the owner's choice (Task 5).

---

## Phase A

### Task 1: Policy file and loader

**Files:**
- Create: `skills/earnalism-audiovisual/references/choose-policy.json`, `skills/earnalism-audiovisual/software/eav/choose_policy.py`
- Test: `skills/earnalism-audiovisual/software/tests/test_choose_policy.py`

**Interfaces:**
- Produces: `POLICY_SCHEMA = "eav.choose-policy/1"`; `load_policy(path: Path | None = None) -> dict` (default the file above; raises `ValueError` naming the field on a missing key, a weight sum that is not 1.0 within 1e-6, or a value outside its own `bounds`); `weights_for(policy: dict, kind: str) -> dict[str, float]` where `kind` is `"still"` or `"clip"`, `still` drops `motion` and renormalises to sum 1.

- [ ] **Step 1: Write failing tests:** `test_default_policy_loads_version_1`, `test_weights_sum_to_one_for_still_and_clip` (still has no `motion` key, both sum to 1.0), `test_out_of_bounds_margin_rejected` (margin 1.5 raises `ValueError` mentioning `margin`).
- [ ] **Step 2: Run** `python3 -m pytest -q -p no:cacheprovider tests/test_choose_policy.py` from `software/`; expect FAIL (module missing).
- [ ] **Step 3: Implement** the JSON (values from Global Constraints) and the two functions.
- [ ] **Step 4: Run again**; expect PASS.
- [ ] **Step 5: Mirror both source files and the test, then commit** `feat(choose): policy file and loader`.

### Task 2: Candidate sets and machine evidence

**Files:**
- Create: `eav/choose_evidence.py`
- Test: `tests/test_choose_evidence.py`

**Interfaces:**
- Produces: `@dataclass Candidate(key: str, label_hint: str, files: list[Path], sha256: dict[str, str], level: str | None, why: str | None, eligible: bool, kind: str)` where `kind` is `"still"` or `"clip"`, `level` is `None`, `"review"` or `"fail"`; `still_level(png: Path) -> tuple[str | None, str | None]` (reads `<stem>.gate.json`: pass false and needs_review false is `"fail"`; needs_review true is `"review"`; unreadable is `"review"`; same semantics as `cli._gate_of`, re-implemented here so this module imports nothing from `cli`); `clip_level(mp4: Path) -> tuple[str | None, str | None]` (reads `<stem>.motion.json`: `pass` false is `"fail"`, `needs_review` true is `"review"`; a chain's level is its worst segment); `stills_candidates(files: dict[str, dict[int, Path]]) -> dict[str, list[Candidate]]` (input shape of `cli._candidate_files`); `clip_candidates(chains: list[list[Path]]) -> list[Candidate]` (one candidate per take chain, key = the chain's last item stem).

- [ ] **Step 1: Write failing tests** with `tmp_path` files: `test_still_fail_when_gate_pass_false`, `test_still_review_when_needs_review`, `test_missing_gate_json_is_none_when_ungated` (no file means level `None`), `test_clip_chain_level_is_worst_segment` (segment 1 review, segment 2 fail gives `"fail"`, eligible False), `test_ineligible_candidate_excluded_from_eligible_set`.
- [ ] **Step 2: Run, expect FAIL. Step 3: Implement. Step 4: Run, expect PASS.**
- [ ] **Step 5: Mirror and commit** `feat(choose): candidate sets and machine evidence`.

### Task 3: Request writer (blind, relabelled, sheets)

**Files:**
- Create: `eav/choose_request.py`
- Test: `tests/test_choose_request.py`

**Interfaces:**
- Consumes: `Candidate` from Task 2, `load_policy` from Task 1.
- Produces: `write_request(scope_dir: Path, scope: str, kind: str, candidates: list[Candidate], context: dict, policy: dict) -> Path` writing `scope_dir/request.json` (schema `eav.choose-request/1`; keys `scope`, `kind`, `rubric` (the dimension names and one-line meanings), `labels` (`["A","B",…]`, deterministic shuffle seeded by the sha256 of the sorted candidate sha256s), `sheets` per label, `context` (shot intent, narration text, bible entries, neighbour picks as text and paths), `request_sha256`), `scope_dir/labels.private.json` (label to candidate key, never in the request), and sheets under `scope_dir/sheets/`; `verify_request(scope_dir: Path, candidates: list[Candidate]) -> None` raises `StaleRequest` if any candidate file sha256 differs from the one recorded.
- The request carries no gate level, score or machine note.

- [ ] **Step 1: Failing tests:** `test_request_has_no_machine_scores` (the request text contains neither `needs_review` nor the candidate keys), `test_labels_deterministic_for_same_candidates`, `test_labels_private_file_maps_back`, `test_apply_refuses_changed_candidate_file` (change one byte, `verify_request` raises `StaleRequest`), `test_clip_sheet_has_strip_per_segment_and_join_strip` (a fake ffmpeg runner records the frame extractions: about 12 frames per segment, extra frames around each join).
- [ ] **Step 2: Run, FAIL. Step 3: Implement** (sheets via PIL for stills; frame strips for clips through an injected `runner` callable defaulting to `subprocess.run` of ffmpeg). **Step 4: PASS. Step 5: Mirror, commit** `feat(choose): blind request writer`.

### Task 4: Review schema and decision rule (pure)

**Files:**
- Create: `eav/choose_decide.py`
- Test: `tests/test_choose_decide.py`

**Interfaces:**
- Consumes: policy dict (Task 1), candidates (Task 2).
- Produces: `REVIEW_SCHEMA = "eav.choose-review/1"` (review JSON: `schema`, `scope`, `request_sha256`, `reviewer`, `role` of `"critic"` or `"devils_advocate"`, `scores` {label: {dimension: int 0-4}}, `evidence` {label: {dimension: str}}, `winner` label, `runner_up_wins_if` str); `load_review(path: Path, request: dict) -> dict` (raises `ReviewError` on a wrong `request_sha256`, a label not in the request, a score outside 0-4, or a score under 3 without evidence); `decide(candidates: list[Candidate], reviews: list[dict], labels: dict[str, str], policy: dict, kind: str) -> Decision` where `Decision(status: str, winner: str | None, scores: dict[str, float], margin: float | None, reasons: list[str])` and `status` is one of `"pick"`, `"needs_owner"`, `"no_pick_redo"`, `"only_eligible"`.
- Rule (from the spec): ineligible candidates are removed; none left gives `no_pick_redo`; exactly one left gives `only_eligible` with no reviews needed; otherwise `pick` only if the weighted-mean score leader's lowest judged dimension is at least `min_dimension`, its lead over the runner-up is at least `margin`, at least `min_reviewers` reviews exist, and every review names the same winner (the devil's advocate's winner may differ only if the critics agree and the advocate's `runner_up_wins_if` is recorded in `reasons`); anything else is `needs_owner` with the failing condition named.

- [ ] **Step 1: Failing tests,** each with hand-built reviews: `test_clear_winner_two_reviewers_is_pick`, `test_single_reviewer_is_needs_owner`, `test_reviewers_disagree_is_needs_owner`, `test_margin_too_small_is_needs_owner`, `test_low_dimension_blocks_pick` (winner has anatomy 1), `test_all_certain_fail_is_no_pick_redo`, `test_single_take_is_only_eligible`, `test_missing_evidence_rejected_by_load_review`, `test_unknown_label_rejected`, `test_wrong_request_sha_rejected`, `test_certain_fail_never_wins_even_if_scored_highest`.
- [ ] **Step 2: Run, FAIL. Step 3: Implement** the loader and the pure rule. **Step 4: PASS. Step 5: Mirror, commit** `feat(choose): review schema and decision rule`.

### Task 5: Apply, record, log and revert

**Files:**
- Create: `eav/choose_apply.py`
- Modify: `eav/cli.py` (`cmd_pick`: write `decided_by` when `getattr(args, "decided_by", None)` is set, in the pick file and the `pick` event), `scripts/decide.py` (add `pick` to the KIND list in the docstring)
- Test: `tests/test_choose_apply.py`, `tests/test_pick_decided_by.py`

**Interfaces:**
- Consumes: `Decision` (Task 4), `verify_request` (Task 3).
- Produces: `apply_stills(rec, job_id: str, decisions: dict[str, Decision], review_overrides: dict[str, str]) -> Path` (builds a choices file and calls `cli.cmd_pick` with `decided_by="root-autonomous"`, `override` for review-level winners with the reviewers' cited reason, never `override_fail`); `apply_clip(film_dir: Path, scene: str, n: int, winner_key: str, rec=None) -> Path` (writes `"<scene>/<n>": winner_key` into `clip-picks.json`, keeping other entries; refuses to overwrite an entry whose previous value was not written by a root-autonomous row); `log_decision(title_root: Path, scope: str, decision: Decision, report_path: Path, policy_version: int) -> None` (appends a `decisions.jsonl` row kind `pick`, authority `standing delegation + owner handover 6 Dec 2026`); `revert(rec, scope: str, key: str) -> None` (restores the previous pick file entry or `clip-picks.json` entry, appends an `outcome` row, marks the shot stale by touching nothing else).

- [ ] **Step 1: Failing tests:** `test_pick_file_records_decided_by`, `test_existing_pick_tests_unchanged` (run the old pick tests: `tests/test_pick*.py` stay green), `test_apply_stills_passes_review_override_not_fail_override`, `test_apply_clip_writes_clip_picks_entry`, `test_apply_clip_keeps_owner_entry` (an entry not written by a root-autonomous row is left alone and reported), `test_apply_twice_is_idempotent`, `test_revert_restores_previous_pick_and_logs_outcome`, `test_log_row_has_policy_version_and_report`.
- [ ] **Step 2: Run, FAIL. Step 3: Implement** (use `Path` JSON helpers already in `cli`: `_write_json`, `_latest_pick`). **Step 4: PASS plus the old pick tests. Step 5: Mirror, commit** `feat(choose): apply, record, log, revert`.

### Task 6: The `choose` command

**Files:**
- Modify: `eav/cli.py` (add `cmd_choose` thin wrapper, parser entry beside `critique`, `COMMANDS["choose"]`, add `"choose"` to `SELF_NEXT`)
- Test: `tests/test_choose_cli.py`

**Interfaces:**
- Produces: `python3 -m eav.cli choose --root R (--job JOB | --film N --shot SCENE/N) [--judge] [--apply] [--revert KEY]`. Without `--apply`: writes the request (and `Next:` names the review files root's sub-agents must write, `choose-review-NN-<reviewer>.json` in the scope folder). With `--apply`: loads reviews, runs `verify_request`, `decide`, writes `choose/<scope>/report.json`, applies and logs only when the policy gate (Task 8's `choose-state.json`, absent means stills apply disabled and clips enabled) allows it, otherwise prints the recommendation and records nothing.
- `scope` is `stills-<job>` or `film-<NN>-<scene>-<n>`; scope folder `<rec.root>/choose/<scope>/`.

- [ ] **Step 1: Failing tests,** with a synthetic record and a fake reviewer writing review files: `test_choose_writes_request_then_apply_records_pick`, `test_apply_without_reviews_says_what_is_missing`, `test_apply_needs_owner_records_nothing_and_prints_sheet_path`, `test_stills_apply_disabled_without_state_file_prints_recommendation_only`, `test_revert_flag_restores`.
- [ ] **Step 2: Run, FAIL. Step 3: Implement. Step 4: PASS. Step 5: Mirror, commit** `feat(choose): choose command`.

### Task 7: Backtest

**Files:**
- Create: `eav/choose_backtest.py`
- Modify: `eav/cli.py` (`choose --backtest` mode)
- Test: `tests/test_choose_backtest.py`

**Interfaces:**
- Produces: `historical_sets(rec, min_candidates: int = 3) -> list[tuple[str, str, dict]]` (job id, key, the owner's pick, from `picks/*.pick-N.json` of jobs whose key has at least `min_candidates` candidates; picks carrying `decided_by` are excluded); `agreement(owner: dict[str, int], judge: dict[str, int]) -> dict` returning `{n, agree, rate, disagreements}`; writes `choose/backtest/report.json` and `choose/backtest/<job>/request.json` per set so root can run the same blind reviewers; `choose --backtest --root R` then, after reviews exist, computes the rate and writes `choose-state.json` `{"stills_apply_enabled": rate >= 0.70, "backtest_rate": rate, "n": n, "policy_version": v}`.

- [ ] **Step 1: Failing tests:** `test_only_multi_candidate_owner_picks_counted`, `test_autonomous_picks_excluded`, `test_agreement_rate_and_disagreements`, `test_state_file_enabled_only_at_70_percent_or_better` (0.69 false, 0.70 true), `test_fewer_than_five_sets_reports_low_confidence`.
- [ ] **Step 2: FAIL. Step 3: Implement. Step 4: PASS. Step 5: Mirror, commit** `feat(choose): backtest against the owner's picks`.

### Task 8: Docs, brief and autonomy row

**Files:**
- Create: `references/choose.md`, `references/briefs/choose.md`
- Modify: `references/autonomy.md` (add the owner-handover row with the owner's words, remove `pick` from "Still the owner's" for stills and clip takes only), `SKILL.md` (fold a pointer into the existing "Recipes:" line, no new line), `tests/test_skill_files.py` (add the new reference to the linked-references list if one exists there)
- Test: `tests/test_skill_files.py` stays green

- [ ] **Step 1:** Run `test_skill_files.py` first to see it green.
- [ ] **Step 2: Write** `choose.md` (the command, files, decision rule, the revert, what stays with the owner), `briefs/choose.md` (the blind reviewer brief: rubric, the 0 to 4 scale, evidence for anything under 3, the devil's advocate role, the review file schema; read-only; no machine scores given), the autonomy row quoting the owner ("I want to stop spending my own time - make the eav-skill self-sufficient, autonomous…" and "Yes, go with A then B", 6 Dec 2026).
- [ ] **Step 3:** Run `test_skill_files.py`, `test_title_literals.py`; expect PASS and `wc -l SKILL.md` under 260.
- [ ] **Step 4: Mirror, commit** `docs(choose): command, brief and autonomy handover`.

### Task 9: Operational run (root, not code)

- [ ] Run `choose --backtest`, dispatch the blind reviewers (read-only sub-agents, one critic per model tier plus one devil's advocate, briefs from Task 8) for each historical set, write the review files, compute the rate, report it as measured.
- [ ] If the rate is at least 0.70, first real use: `choose` on stills job `stills-9a43086c` keys `f01s017-5`, `f01s017-8` and on the six clip shots (f01s005/11, f01s004/11, f01s001/12, f01s002/9, f01s006/5, f01s008/7); `--apply`; send the owner the one-line summaries and the one-in-four spot-audit glance. Otherwise record recommendations only and say so.
- [ ] Commit the resulting `choose/` reports, picks and log rows.

## Phase B

### Task 10: Learning ledger and `retro`

**Files:**
- Create: `eav/learn_ledger.py`
- Modify: `eav/cli.py` (`retro`)
- Test: `tests/test_learn_ledger.py`

**Interfaces:**
- Produces: `append(title_root: Path, row: dict) -> None` (append-only `learning/ledger.jsonl`, refuses a row that rewrites history); `collect_outcomes(rec, film: str) -> list[dict]` (one row per `decided_by: root-autonomous` pick: the decision row, later gate, qc and `film-score` findings that name its key (for example `regenerate_still:<key>`), critique findings, re-renders, and `overruled: bool` when the latest pick or clip-pick differs); `dimension_predictiveness(rows: list[dict]) -> dict[str, float]`.
- Command `retro --root R --film N` appends the rows, prints the overrule rate, the rework rate and a one-line lesson candidate for any pattern seen twice.

- [ ] **Step 1: Failing tests:** `test_overrule_detected_when_later_pick_differs`, `test_ledger_append_only`, `test_outcome_row_links_later_film_score_finding`, `test_pick_without_outcome_gets_pending_row`, `test_lesson_candidate_only_after_two_occurrences`.
- [ ] **Step 2: FAIL. Step 3: Implement. Step 4: PASS. Step 5: Mirror, commit** `feat(learn): ledger and retro`.

### Task 11: Bounded policy tuning

**Files:**
- Create: `eav/policy_tune.py`
- Test: `tests/test_policy_tune.py`

**Interfaces:**
- Produces: `propose(ledger_rows: list[dict], policy: dict) -> list[dict]` (changes as `{field, old, new, why}`, each inside the policy's `bounds`); `accept(change: dict, policy: dict, backtest_before: float, backtest_after: float) -> dict` (returns the new policy with `version` incremented and a `decide.py --kind tooling`-style row; raises `TuningRefused` if `backtest_after < backtest_before` or the change leaves its bounds); an owner overrule lowers confidence only (a proposal may raise `margin` or `min_dimension`, never lower them below the starting policy).

- [ ] **Step 1: Failing tests:** `test_proposal_stays_inside_bounds`, `test_worse_backtest_refuses`, `test_accept_increments_version`, `test_overrule_never_loosens_thresholds`.
- [ ] **Step 2: FAIL. Step 3: Implement. Step 4: PASS. Step 5: Mirror, commit** `feat(learn): bounded policy tuning`.

### Task 12: `evolve` driver

**Files:**
- Create: `eav/evolve.py`
- Modify: `eav/cli.py` (`evolve`)
- Test: `tests/test_evolve.py`

**Interfaces:**
- Produces: `run_round(rec, film: str, runner, state: dict) -> dict` and `evolve(root: Path, film: str, runner, max_rounds: int = 3) -> str`, returning one stop name: `met`, `round_limit`, `no_progress`, `over_reserve_or_cap`, `needs_owner`, `needs_root`. State in `evolve/state.json` (rounds, open blocker plus major finding counts, film score), resumable. `runner` is injected (the real one calls `orchestrate` and `critique-loop`; tests use a fake that records each argv). Gain = fewer open blocker and major findings, film score as tie-break; target = the existing film-score gate of 80. A Colab job needed means `needs_owner` with the prepared prompt path; no paid job runs unless priced within the caps through the existing routes.

- [ ] **Step 1: Failing tests:** `test_stops_met_when_no_blockers_and_score_at_least_80`, `test_stops_no_progress_after_two_flat_rounds`, `test_stops_round_limit_at_three`, `test_colab_job_needed_stops_needs_owner`, `test_state_resumes_after_restart`, `test_never_calls_provider` (the fake runner never sees a spend command).
- [ ] **Step 2: FAIL. Step 3: Implement. Step 4: PASS. Step 5: Mirror, commit** `feat(evolve): bounded resumable driver`.

### Task 13: Phase B docs and final checks

**Files:**
- Modify: `references/choose.md` (retro, tuning, evolve sections), `references/lessons.md` (the learning-loop rule), `references/autonomy.md` (self-learning loop step 5)
- Test: full set below

- [ ] **Step 1: Write the docs; mirror.**
- [ ] **Step 2: Run** `test_skill_files.py`, `test_title_literals.py`, every `test_choose_*.py`, `test_learn_ledger.py`, `test_policy_tune.py`, `test_evolve.py`, the old pick tests, and the 14 reference-reading files that passed before (492 passed, 6 skipped); expect all PASS.
- [ ] **Step 3: Commit** `docs(learn): retro, tuning and evolve`.

## Self-review notes

- Spec coverage: Phase A goals (Tasks 1 to 9), Phase B goals (10 to 13), measured criteria (Task 7 backtest, Task 4 and 5 tests for zero certain-fail picks and `--revert`), vidIQ and packaging defaults (Global Constraints), owner-only limits (Global Constraints and Task 5).
- Not in the code tasks: reviewer runs and the first real use (Task 9) are operational and depend on the backtest rate.
