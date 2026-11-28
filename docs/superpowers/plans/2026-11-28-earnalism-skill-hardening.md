# Earnalism Audiovisual Skill Hardening Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make the next book cheaper and faster through the `earnalism-audiovisual` skill alone, by removing the five failure classes scene 14 hit: no A100, no SFX source, period mistakes in the look book, no cost picture per title, and uncalibrated gates with deferred minors.

**Architecture:** Changes stay inside `skills/earnalism-audiovisual` (package `eav`), mirrored byte-identically to `.agents/skills/earnalism-audiovisual`. Each task adds or changes one command or one job behaviour, with its docs in SKILL.md and `references/`. Nothing in this plan runs a GPU, Colab or ElevenLabs.

**Tech Stack:** Python 3.13, the existing `eav` CLI, pytest, ffmpeg, OpenCV (already pinned), Colab notebook templates under `eav/templates/`.

**Spec:** `docs/superpowers/specs/2026-11-27-earnalism-cinematic-film-design.md` (binding), plus the owner's 28 Nov approval of the five hardening items (recorded in `.superpowers/sdd/2026-11-27-earnalism-cinematic-film/progress.md`) and the scene 14 acceptance record `production/audiovisual/bicharak/pilot/v5/ACCEPTANCE.md` (evidence for every task).

## Global Constraints

- No spend: no Colab, GPU, ElevenLabs or paid call while implementing. Tests use synthetic media only.
- Budget caps unchanged: Colab ≤100 CU per month; বিচারক lifetime 100 CU; ElevenLabs ≤60k credits per month. Every job still reserves before it runs.
- Licences fail closed: models MIT or Apache-2.0 only; SFX CC0 or author-released public domain only, with a licence record.
- "Do not change the source book's transcript."
- No signed URLs and no `exchange.json` in tracked files.
- `skills/` and `.agents/` stay byte-identical (`tests/test_skill_files.py`).
- Docs describe only what the code does (`test_docs_claim_nothing_beyond_the_code` style).
- Interface English-only; the official logo's pixels are never altered.
- Commit trailers: `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_018Zyit9apD5NEqK4Low8btd`.

## Review Focus

1. A job built for an A100 that lands on an L4 must run, not stop at the preflight — and its reservation must already cover the slower L4 run (scene 14: door-r2 stopped on L4; fix-r2 ran twice and settled 3.43 CU against 2.13).
2. An SFX record whose licence text is only "Public domain" (no author release) must be refused, as the pilot's motion-pilot4 records were.
3. A look book that names an anachronism must be caught before any stills job is built, including the house style itself ("large luminous eyes" made an adult look childlike).
4. A per-scene cost estimate must count reruns and failed runs that were settled, not only forecasts.
5. Calibrating a threshold must never silently loosen it past a labelled known-bad example (9p's double pupil, take 3's jerk).

---

### Task 1: Every GPU job carries an L4 fallback

**Files:**
- Modify: `eav/colab_jobs.py` (GPU preflight cell near :270–290; `min_vram_gib` :461; film_clips forecast near :634 and `film_min_vram` :939; notebook metadata `gpuType` :536)
- Modify: `references/compute-budget.md`, `references/colab-exchange.md`, SKILL.md
- Test: `tests/test_colab_jobs.py` (or the file that tests job building)

**Interfaces:**
- Produces: spec field `"gpu_fallback": "l4" | "none"` (default `"l4"` for film_clips and stills); built job metadata `{"gpu": {"preferred": "a100"|"l4", "fallback": "l4"|null, "l4_settings": {...}}}`; forecast = the larger of the preferred and fallback runs.

- [ ] Write failing tests:
  - `test_a100_film_clips_job_runs_on_l4_with_fallback_settings`: a film_clips spec with `min_vram_gib: 30` builds a notebook whose preflight, on a reported 22.5 GiB GPU, selects the L4 settings (the motion-pilot6/door-r3 settings: Wan2.2-TI2V-5B, 1280×704, 121 frames) instead of raising.
  - `test_forecast_reserves_the_slower_of_preferred_and_fallback`: the forecast equals the L4 forecast when that is larger.
  - `test_gpu_fallback_none_keeps_the_hard_stop`: `"gpu_fallback": "none"` keeps today's refusal.
  - `test_t4_is_still_refused`: a 15 GiB GPU is refused before any download.
- [ ] Run and confirm they fail.
- [ ] Implement: the preflight chooses settings by measured GiB; the session hard stop and resume use the chosen GPU's deadline; the run log prints `gpu chosen: <name> (<GiB>) settings: <preferred|fallback>`.
- [ ] Run the tests and the full suite.
- [ ] Mirror to `.agents/`, then commit `eav: every GPU job carries an L4 fallback and reserves for the slower run`.

### Task 2: A CPU-only Colab sound-effect job

**Files:**
- Modify: `eav/colab_jobs.py` (new kind `sfx`; reuse `eav/templates/sfx_cell.py.txt` and `_film_sfx` validation :1021)
- Modify: `eav/importer.py` (import an `sfx` job into `sfx/<job>/` with `licences.json`), `eav/cli.py` (`job sfx`, `Next:` after import points at `cue --fx`)
- Modify: `production/audiovisual/rates.json` only if a CPU rate is missing (no change to existing rates)
- Modify: `references/film-recipe.md`, `references/free-stack.md`, SKILL.md
- Test: `tests/test_colab_jobs.py`, `tests/test_importer.py`, `tests/test_cli.py`

**Interfaces:**
- Consumes: the licence rule in `eav/cue.py` (`licence_ok`), the sfx spec shape `{"sfx": {"<name>": "<search words>"}}`.
- Produces: `job sfx --spec <file>`; notebook metadata `"accelerator": "NONE"`; imported `sfx/<job>/<name>.wav` plus `sfx/<job>/licences.json` entries that `cue --fx` accepts unchanged.

- [ ] Write failing tests:
  - `test_sfx_job_has_no_gpu_cell_and_cpu_runtime`;
  - `test_sfx_job_forecast_uses_the_cpu_rate` (not zero unless the rate is zero);
  - `test_sfx_import_refuses_plain_public_domain_without_author_release` (the motion-pilot4 record text);
  - `test_imported_sfx_licences_satisfy_cue_fx`.
- [ ] Run and confirm they fail.
- [ ] Implement the kind, the import and the `Next:` route.
- [ ] Run the tests and the full suite.
- [ ] Mirror, then commit `eav: CPU-only Colab sound-effect job with fail-closed licences`.

### Task 3: Look-book period check before any stills

**Files:**
- Create: `eav/periodcheck.py`, `references/period-lexicons.json`
- Modify: `eav/colab_jobs.py` (`HOUSE_STYLE` :125; stills build calls the check), `eav/cli.py` (`lookbook-check` command), `references/visual-style.md`, SKILL.md
- Test: `tests/test_periodcheck.py`

**Interfaces:**
- Produces: `periodcheck.check(texts: dict[str, str], lexicon: dict) -> list[dict]` (each `{"where", "term", "reason", "suggest"}`); `lexicon` keyed by period id (first entry `"bengal-1880s"`); world-bible field `"period": "bengal-1880s"` selects it; `lookbook-check --root R [--bible F]` prints findings and exits 1 on any; `job stills` refuses on findings unless `picks/gate-overrides.json` has `"period:<term>": "<reason>"`.

- [ ] Write failing tests:
  - `test_bengal_1880s_flags_scene14_terms`: the pre-28-Nov bible text flags "green wooden shutters", "gas lamps on wooden posts"; prompts flag "electric", "cable", "wire", "pole", "house number", "signboard", "pitched tiled roof", "chimney".
  - `test_negated_terms_are_not_flagged` ("no wires" is still refused by the builder's no-negatives rule — assert the check reports it once, not twice).
  - `test_house_style_does_not_force_large_eyes`: `HOUSE_STYLE` no longer contains "large luminous eyes"; it asks for eyes in natural proportion to each character's age.
  - `test_stills_build_refuses_period_findings_without_override`.
- [ ] Run and confirm they fail.
- [ ] Implement with word-boundary matching over the bible's `period_and_place`, `clean_frame`, character lines and each stills prompt, and record `checked_lexicon` and its sha256 in the job manifest.
- [ ] Run the tests and the full suite.
- [ ] Mirror, then commit `eav: look-book period check before stills; house style keeps eyes age-true`.

### Task 4: New-title runbook with per-scene costs from the ledger

**Files:**
- Create: `references/new-title-runbook.md`
- Modify: `eav/budget.py` (cost summary), `eav/cli.py` (`cost-report`), SKILL.md
- Test: `tests/test_budget.py`, `tests/test_skill_files.py` (runbook commands exist in the CLI)

**Interfaces:**
- Produces: `budget.cost_summary(entries: list, title: str) -> dict` returning per job kind `{"jobs", "settled_cu", "forecast_cu", "overrun_cu", "reruns"}` and per scene `{"scene", "settled_cu"}`; `cost-report --ledger L --title T [--scenes N]` prints the table and an estimate `N × median settled per scene`, labelled with how many scenes it is based on.

- [ ] Write failing tests:
  - `test_cost_summary_counts_settled_reruns_and_zero_cost_retirements` (fixture with a job settled at 0 because it never ran, one settled above its forecast, one resume);
  - `test_cost_report_estimate_says_how_many_scenes_it_rests_on`;
  - `test_runbook_names_only_real_commands` (every `python3 -m eav.cli <cmd>` in the runbook is a registered subcommand).
- [ ] Run and confirm they fail.
- [ ] Implement, then write the runbook: one page, from book import through Read and Listen (platform import), Watch (plan-shots → period check → stills → picks/adopt → film_clips with L4 fallback → sfx → cue → film --shots → qc with faces → owner review), with the owner gates and where each cost is reserved. Use real numbers from `cost-report` on the বিচারক ledger, marked as one scene's evidence.
- [ ] Run the tests and the full suite.
- [ ] Mirror, then commit `eav: cost-report and the new-title runbook`.

### Task 5: Clear deferred minors and calibrate thresholds on labelled evidence

**Files:**
- Create: `eav/calibrate.py`, `references/calibration/scene14-labels.json` (paths + sha256 + true verdict per item; media stays gitignored)
- Modify: `eav/facegate.py`, `eav/motiongate.py`, `eav/voicecheck.py`, `eav/cli.py`, `eav/touchup.py`, `eav/budget.py`, `eav/shotplan.py` and docs, as each listed minor requires
- Test: `tests/test_calibrate.py` plus the existing test files of each module touched

**Interfaces:**
- Produces: `calibrate.evaluate(gate: str, labels: list[dict], thresholds: dict) -> dict` (`{"tp","fp","tn","fn","missed": [...]}`); `calibrate --gate face|motion --labels F [--propose]`; a threshold is recorded as calibrated only when `fn == 0` on the labels, with `calibrated_on: <labels sha256>`.

- [ ] Write the labels from the acceptance records: face — 9p and 9q fail (double pupil), `f01s014-9.png` fail, `f01s014-9-onepupil.png` pass, 14y frame 68 pass, 9r frames 78–120 pass (pot handle), Selfish Giant `f01s002-2--c1` fail; motion — take 3 fail at frame 102, 12a pass, 9q fail (stutter), 13s/13t/14x pass.
- [ ] Write failing tests:
  - `test_calibration_never_accepts_a_missed_known_bad` (a proposal that drops 9p is refused);
  - `test_gate_records_calibrated_on_when_labels_pass`.
- [ ] Clear these deferred minors, each with its own test:
  - facegate's brightened re-judge counting a bed or pillow as a face;
  - facegate's pot handle read as "eye off face" (9r);
  - the mangled `THRESHOLDS` comment;
  - `relative_to` raising `ValueError` for a pick outside the root;
  - a legacy cut passing `faces` on current picks — it must say `not_run` until rebuilt;
  - no test for the OpenCV-missing refusal;
  - touch-up test monkeypatching `cli._touchup_items`;
  - N2: a resume reserved in a later month booked to the job's first month;
  - N3: a pre-fix `motion.json` without a hash being trusted;
  - the motion gate's misleading "looks like motion" note on borderline glitch or jump spikes;
  - no test for the motion gate's "jump" kind;
  - the voicecheck long-pause window, sized from the measured pause (~0.5 × pause, ≤1.2 s);
  - the dead `abs(error_s) > tol_s` branch;
  - a scratch-root ledger entry written only into a worktree, as happened at clips-f01s014-fix-r1: `exchange-collect` must name the missing reservation and the ledger path it read.
- [ ] Run `calibrate` on the scene 14 labels for both gates, keep thresholds that give `fn == 0` and the fewest false positives, and record `calibrated_on`.
- [ ] Run the full suite.
- [ ] Mirror, then commit in logical pieces (`eav: calibrate face and motion gates on labelled scene 14 evidence`; `eav: clear deferred minors …`).

### Task 6: Final whole-branch review of the hardening

- [ ] Follow `superpowers:subagent-driven-development` `references/final-review.md` over this plan's commits, with the ledger extract of rulings and deferred minors, then finish the branch.
