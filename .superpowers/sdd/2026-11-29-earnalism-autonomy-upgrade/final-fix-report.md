# Final fix wave: earnalism autonomy upgrade (base 7da33b89)

Scope: `skills/earnalism-audiovisual` (mirrored byte-identical to `.agents/skills/earnalism-audiovisual` with tar) and
`docs/COORDINATION.md` (Spending/Colab only). Every new test was written first and seen failing.

## Findings

- **I-A fixed.** `orchestrate._built_here` collects the job ids (and chunk groups) of `job` builds orchestrate
  journalled itself (`step_finished`, exit 0, `--job-id <id>`). `_run_steps` routes only those. Any other built,
  unimported job of the scene becomes an operator step, `held`: "held: job X was built outside orchestrate; import,
  close or supersede it yourself". It gets no modal-request and no Colab prompt. Tests: a hand-built `-r1` job is not
  routed (no modal-request, no colab_queued, no prompt file; listed for the operator); an orchestrated job next to a
  hand-built one is still routed. The test fixture `Title.job` now journals its build by default (`orchestrated=False`
  is a hand build).
- **I-B fixed (ruling: rule plus reminder).** The rule is in `references/new-title-runbook.md` and in
  `docs/COORDINATION.md` under Spending/Colab: Colab bookings through orchestrate happen in one checkout at a time;
  pull the ledger before `orchestrate --run`, and commit and push it right after. `orchestrate.run` returns
  `colab_reserved` (a `job` build exited 0), and `cmd_orchestrate` then prints `orchestrate.LEDGER_REMINDER`. The
  orchestrate docstring no longer claims that the ledger is safe across checkouts. Tests: the reminder prints when CU
  was reserved, and not otherwise; a cap-stopped build (exit 3) does not count as reserved; the docs carry the rule.
- **I-C fixed (ruling).** `shotplan.wan_limit` = min(orchestrate.json `max_wan_shots_per_scene`, rates.json
  `film_max_wan_shots_per_scene`, or 1 when rates.json lacks it). A higher title value raises a ValueError, which
  plan-shots turns into exit 2. The message says the value "may only lower" the limit and points to
  `--allow-wan-over ... --reason`. The scene-14 helper `_title` no longer writes 2 into orchestrate.json. It writes a
  title rates file with `film_max_wan_shots_per_scene` and has orchestrate.json name it. The CLI tests were adjusted to
  match. Docs: the runbook, film-recipe.md and SKILL.md now say the title value may only lower the limit. Tests: a
  lower value is used, a higher one is refused with the message (unit and CLI).
- **I-D fixed.** `colab_prompt_written` {batch, prompt} is journalled after the batch file is written, both for a new
  batch and after a repair. A batch is repaired only while it has no such event. The file is written only if it is
  missing, and the event is journalled then, so a crash between the write and the event still repairs, without
  rewriting the file. The waiting line, in step text and summary, is now "Colab batch <file> handed over; import its
  results when the Codex run reports back. Do not hand it over again." Runbook lines added: "A used prompt stays in
  codex-prompts/ until its jobs are imported or closed", and the hand-built job rule. Tests: a used prompt that was
  deleted is not rewritten and the new wording shows; the case of a crash after the write and before the event leaves
  the file byte-identical and journals the event; the old crash-before-write test still repairs.
- **Minor 1 fixed (stills pricing).** `cli._scene_usd` prices `STILLS_CANDIDATES_PER_SHOT` (3) × shots. Test: a spy on
  `derive_compute` sees 3 × shots for stills.
- **Minor 2 fixed (plan hash).** `approve` records `plan_sha256` = sha256 of the canonical JSON of `shots` (sort_keys,
  compact separators, UTF-8). `require_approved` refuses a mismatch only when the approval carries the hash. The check
  runs after the rule checks, so rule violations are still named first. Older approvals, scene 14's among them, pass
  unchanged. Tests: both cases.
- **Minor 3 fixed (abbreviated flags).** `check_argv` also refuses any `--` argument longer than 3 characters that is a
  prefix of a refused flag or refused prefix. Argparse takes a unique prefix as the full flag, which is why. Test:
  `--allow-wan`, `--appro`, `--void-k`, `--feedb`, `--acc`, `--overr` and `--allow-wan=2` are all refused; the real
  cue and job argvs still pass.
- **Minor 4 left (orphan pending row after a SIGKILL'd modal-request).** It needs a new summary section that
  cross-checks `pending_modal_runs` against the request files. That is more than a two-line change, and it is safe as
  it stands: both rows count against the caps.
- **Minor 5 left (a transient error moves a job to Colab for good).** It needs a new routing state ("cannot be checked"
  held for the owner) and a change to the design of `choose_route`. That is not a two-line change, and it is safe for
  spend.
- **Minor 6 fixed.** A refused or ended Modal request step now shows the request's `error` text. Test added.
- **Minor 7 fixed.** The summary's Drive-copy operator line now ends with "commit <prompt> with record.json". Test
  added.
- **SKILL.md held-film row fixed.** "Maison film path not built yet" is replaced by "Maison film held", with the facts
  of the 29 Nov 2026 integration line:
  - Live main has no film player, no private-R2 film grant, no `attach_audiovisual_film` and no `VIDEO_PROVIDER`.
    This branch adds the R2 film path.
  - Until it is merged and deployed, and the owner has approved the title's video clearance: run film-score and qc,
    send the owner a private review copy, and stage nothing on Maison.
  - After that: the per-title video clearance, then stage, then publish on the owner's instruction ("Yes, on Watch").

  The "Do not" column is unchanged. Test added.

## Checks

- test_orchestrate, test_shotplan, test_skill_files: 132 passed.
- test_cli plan-shots tests (`-k plan_shots`): 4 passed.
- Full eav suite, run once: 1441 passed, 409 subtests passed, 0 failed (19 min 29 s). The two test_modal_run timer tests
  passed in the full run, so no separate re-run was needed.
- Mirror: `diff -rq` between canonical and `.agents` copy is empty; .pytest_cache and __pycache__ removed.
