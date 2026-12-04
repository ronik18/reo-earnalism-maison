# eav critique: module contract (parallel build)

Status: binding for the four workers below until the build lands. Owner, 4 Dec 2026: "Build the critique step for iterative evaluation of
the outcome and stop not until the critique's all expectations are met." The loop is bounded (see Stops); `met` is a proposal for the
owner's G5 watch, never an approval. No provider calls, no spending outside the existing caps, no posting, never touch
`production/audiovisual/**`, never commit `*.lock`. Python package: `skills/earnalism-audiovisual/software/eav`, tests in
`software/tests`. Pure and deterministic like `rubric.py` / `retention.py` (no clock in findings, no network imports).

## File ownership (disjoint; nobody edits another worker's files)

| Worker | Owns (create/edit only these) |
|---|---|
| W1 checks | `eav/critique_checks.py`, `tests/test_critique_checks.py` |
| W2 expectations | `references/critique-expectations.json`, `eav/critique_expect.py`, `tests/test_critique_expect.py` |
| W3 core (agent ab38fe91adeab2989) | `eav/critique.py`, the `critique` / `critique-loop` subparsers and handler in `eav/cli.py`, `tests/test_critique_loop.py` |
| W4 docs + rubric | `references/critique.md`, the critique section of `SKILL.md` (keep its pinned line count), advisory item `critique.expectations` in `eav/rubric.py` and `references/quality-rubric.json`/`.md`, `tests/test_rubric_critique.py` |
| Root (orchestrator) | mirror into `.agents/skills/earnalism-audiovisual/`, full-suite run, commit, push |

## Shared shapes

`Check` (dict): `{"id": str, "dimension": str, "status": "pass"|"fail"|"not_run"|"advisory", "measured": any, "threshold": any, "evidence": [relative paths], "note": str}`.
`not_run` is never a pass. Label/licence/rights checks are never auto-fixable and never waivable.

`Expectation` (dict, from the JSON): `{"id": str, "dimension": str, "how": "machine"|"judged", "checks": [check ids], "label": bool, "blocking": bool}`.
Dimensions (fixed list, W2 exports it as `DIMENSIONS`): `voice`, `score`, `transitions`, `picture`, `retention`, `packaging`, `continuity`,
`captions`, `labels`.

`Finding` (dict): `{"id": str, "expectation": str, "check": str, "severity": "blocker"|"major"|"minor", "evidence": [str], "fix": {"kind": "auto"|"owner"|"operator"|"root", "action": str, "command": str|None, "est_usd": float, "within_reserve": bool}}`.

## Interfaces (signatures are binding; internals are the owner's)

W1, `eav/critique_checks.py`:
- `load_facts(root: Path, film: int) -> dict`: reads only files the pipeline already wrote (shot plans, `qc/report.json`, retention plan, WebVTT, cue mixes, rubric report); missing input leaves the key absent.
- `CHECKS: dict[str, Callable[[dict], Check]]`, keyed by check id. Required ids: `shot_length_band`, `loop_reuse`, `voice_music_margin`, `transition_gaps`, `caption_cps`, `hook_first_30s`, `ending_line`, plus thin wrappers `rubric_report`, `retention_plan`, `benchmark_targets` that call the existing `rubric.py`, `retention.check`, `benchmark.py` and return one Check each.
- `run_all(root: Path, film: int, only: Iterable[str] | None = None) -> list[Check]`.

W2, `eav/critique_expect.py` + JSON:
- `DIMENSIONS: tuple[str, ...]`; `load(path: Path | None = None) -> list[Expectation]` (validates; unknown keys, unknown dimensions, a duplicated id, a `label` item that is not `blocking`, or a threshold written as a bare number instead of a reference string `"module.CONSTANT"` all raise `ValueError`); `resolve_ref(ref: str)` (reuse `rubric.resolve_ref` where it fits).
- The JSON must cover every dimension with at least one expectation and map `checks` only to ids W1 defines (list above) or to `judged:<name>` ids for items only root can answer.

W3, `eav/critique.py`:
- `run_round(root, film, round_n, *, judge=False, expectations=None, checks_fn=None, review=None) -> dict` (round report: `findings`, `by_expectation`, `verdict` `met`|`open`, `stops`).
- `request_path` / `review_path` helpers: eav writes `make/critique/round-NN/request.json` (contact sheets, transcript excerpts, checklist) only with `judge=True`; only root writes `critique-review-NN.json`; critique reads it. A judged item without a review is `not_run`.
- `apply_fixes(...)`: allowlist only (regenerate named shots through the existing automatic-fix route while `budget.reserve_used` allows; re-mix; re-cut/re-time; re-run a deterministic stage). If wiring a subprocess safely is not possible it emits the exact command list and says so. Never edits creative inputs, approves, waives, or exceeds Modal US$6/title, US$42.50/month, Colab or ElevenLabs caps.
- `loop(root, film, *, max_rounds=3, ...) -> dict`; writes `make/critique/report.json`.
- Stops (each names its reason): `met`; `round_limit`; `no_progress` (same finding-id set twice); `over_reserve_or_cap`; `needs_owner` / `needs_root` / `needs_operator`.
- Tests use fakes for `checks_fn` and the expectations so W3 never depends on W1/W2 finishing.

W4: docs and the advisory rubric item only. The rubric item is advisory, waivable, `"when": "critique"` (listed only when `make/critique` exists), never blocking, changes no existing item or golden.

## Verification (every worker)

Run only your own test files plus `tests/test_skill_files.py` for the mirror/line-count test. Do not run the whole suite (root does that once, after all four land and the tree is stable). Report: pass/fail counts, files touched, one line each for what you skipped, where you deviated and why, and risks. Stop clause: if any part of this contract is impossible or contradicts the code, STOP and say so rather than working around it.
