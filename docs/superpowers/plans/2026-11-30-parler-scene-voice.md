# Parler scene voice for cinematic films: implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task by task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The live titles' films use the owner-approved Parler narration (decision C, 30 Nov 2026). The changes:
- `eav scene-voice` builds every scene voice and its timing from the approved take set.
- status, scene_state and orchestrate accept that voice instead of asking for Eleven v4.
- Scene timing and plan-shots meet R1–R3 and R12 at Parler pace.
- `eav film-estimate` puts the exact per-title figure in front of the owner before any GPU job.

**Spec:** `docs/superpowers/specs/2026-11-30-parler-scene-voice-design.md`.

**Architecture:**
- New pure module `eav/scenevoice.py`: slicing, in-unit timing, cut candidates and the deterministic R1-minimum plan.
- New module `eav/filmestimate.py`: the batched estimate.
- Thin commands and flow changes in `eav/cli.py`.
- One `ALLOWED` entry and an owner hold in `eav/orchestrate.py`.
- `shotplan.py` gains the tail shot.

**Tech stack:** Python 3 stdlib + numpy + ffmpeg (existing), unittest.

## Global Constraints

- **Code and docs only; no spend.** No `job`, `modal-*`, `import`, `import-take`, `exchange-*` or `score` runs against real titles. No Modal, Colab or ElevenLabs. Tests use the synthetic fixtures in `tests/` only.
- **Never write into `production/`.** Read-only checks against `production/audiovisual/thakurda` go through `status` and `film-estimate` without `--record`. The scene-voice smoke run uses a copy in `$TMPDIR` (Task 9).
- **Mirror:** after every task, copy the skill with tar:
  `tar -C skills -cf - --exclude=__pycache__ earnalism-audiovisual | tar -C .agents/skills -xf -`
  Then check `diff -r -x __pycache__ skills/earnalism-audiovisual .agents/skills/earnalism-audiovisual` is empty.
- **`skills/earnalism-audiovisual/SKILL.md` stays under 260 lines.** It is 259 today, so every added line replaces one. Check with `wc -l`.
- **English only** in code, messages and docs. The Bengali appears only as quoted book or test text.
- **Never print or commit** signed URLs or any `exchange.json`.
- **Git:** no reset, stash, force or delete (no `git rm`, no `rm` of tracked files). Commit by explicit path. Every message ends with the session attribution lines.
- **The book's text is never changed or re-spoken.** Every timing row must spell the scene text; this is `shotplan.beats`' existing check.
- **Commands:**
  - `$EAV <modules>` = `(cd skills/earnalism-audiovisual/software && python3 -m unittest <modules>)`.
  - Full suite: `python3 -m unittest discover -s skills/earnalism-audiovisual/software/tests -t skills/earnalism-audiovisual/software`.

## File map

| File | Change |
|---|---|
| `software/eav/scenevoice.py` (new) | `scene_units`, `split_unit_at`, `slice_scene`, `unit_rows`, `cut_candidates`, `r1_min` |
| `software/eav/filmestimate.py` (new) | `estimate(plans, rates, candidates, wan_res)` |
| `software/eav/shotplan.py` | `"beats": "tail"` final shot; `TAIL_CUT_S = 0.3`; `long_stretches()` |
| `software/eav/cli.py` | `_approved_take_set`, `cmd_scene_voice`, `cmd_film_estimate`, scene-timing manifest branch, `_cinematic`, `scene_state`, usage text, parser |
| `software/eav/orchestrate.py` | `ALLOWED += ("scene-voice",)`, voice step, film-estimate owner hold |
| `software/tests/test_scenevoice.py`, `test_scene_voice_cli.py`, `test_filmestimate.py` (new) | tests below |
| `software/tests/test_shotplan.py`, `test_orchestrate.py` | added tests |
| `SKILL.md`, `references/earnalism-voice.md`, `references/film-recipe.md` | the Parler route |

All paths below are relative to `skills/earnalism-audiovisual/`.

---

### Task 1: scene units and slicing (`eav/scenevoice.py`)

**Interfaces:**
- `scene_units(scene: dict, units: list) -> list`: the scene's units in order (key prefix `scene_id + "-"`).
  - Raises `ValueError(f"scene {sid}: its units do not spell its text")` when `shotplan._words` of the joined unit texts differs from the scene text.
- `slice_scene(track: np.ndarray, rate: int, timing: list, keys: list, room: dict, sid: str) -> tuple[np.ndarray, list]`:
  - Returns `LEAD` room tone, then `track[start(keys[0]):end(keys[-1])]` unchanged, then `TAIL` room tone.
  - Also returns `[{"unit_key", "start", "end"}]` in scene-WAV seconds.
  - `LEAD = passages.LEAD_IN_S` and `TAIL = passages.TAIL_S`. The tone is `narration_join.room_tone(n, rate, room["dbfs"], expressive.gap_seed(f"{sid}:lead"|":tail"), room["fade_ms"], room["smooth_ms"])`.

- [ ] **Step 1: write failing tests** in `software/tests/test_scenevoice.py`:
  - `test_scene_units_tile_the_scene_text`: two scenes, five units. It asserts the keys returned for scene 2, and that a unit with one word changed raises `ValueError` with "do not spell".
  - `test_slice_keeps_inner_samples_exactly`: synthetic track of 3 units with known pauses. It asserts that `out[int(0.85*rate):-int(2.0*rate)]` equals the track slice (`np.array_equal`), the length is `span + 0.85 + 2.0` s ±1 sample, and unit offsets are shifted by exactly 0.85.
  - `test_slice_is_deterministic`: two calls give byte-equal arrays, and different `sid` give different tone.
- [ ] **Step 2:** `$EAV tests.test_scenevoice`: FAIL (no module).
- [ ] **Step 3:** implement both functions; no I/O.
- [ ] **Step 4:** `$EAV tests.test_scenevoice`: PASS. Mirror. Commit `eav: scene voice slicing from the Listen track`.

### Task 2: in-unit boundary guard and in-unit timing rows

**Interfaces:**
- `split_unit_at(text: str, char_pos: int, pauses: list, bounds: tuple) -> float`.
  - Returns the midpoint of the measured pause (at least `shotplan.BREATH_MIN_S`) that `retime.match_pauses` places nearest the position, within its `tol_s`.
  - Otherwise raises `ValueError("boundary inside unit … has no measured pause … within tolerance")`.
- `unit_rows(text: str, start: float, end: float, pauses: list) -> tuple[list, list]` returns `(rows, breaths)`:
  - `rows` is `[{start, end, text, split}]`. Boundaries that `match_pauses` matches give `split: "pause"`; unmatched punctuation boundaries merge their clauses.
  - Every remaining pause of at least 0.15 s cuts a row. Its text split is the word boundary (a space) nearest `start + (pause_mid - start) * chars / dur`, with `split: "position"`.
  - `breaths` lists those pauses.

- [ ] **Step 1: failing tests:**
  - `test_split_unit_at_nearest_pause`: pauses at 1.2 and 2.6 s, position estimate 2.5 s. Asserts the return is the 2.6 pause midpoint.
  - `test_split_unit_at_refuses_without_pause`: no pause within tol. `assertRaises(ValueError)` with "no measured pause".
  - `test_unit_rows_merge_unmatched_commas`: text with 2 commas, one pause near comma 2. Asserts 2 rows, the first holding comma 1 inside, both `split == "pause"`.
  - `test_unit_rows_breath_split_by_position`: 10-word text, no punctuation, one 0.2 s pause at 60% of the duration. Asserts 2 rows, the row texts joined equal the text (`shotplan._words`), and `rows[1]["split"] == "position"`.
  - `test_unit_rows_ignore_short_pause`: a 0.12 s pause gives 1 row.
- [ ] **Steps 2–4:** run (FAIL), implement, run (PASS). Mirror. Commit `eav: in-unit timing rows at measured pauses`.

### Task 3: approved take set (`cli._approved_take_set`)

**Interface:** `_approved_take_set(rec, job_id: str, film: int) -> dict` returns `{job, digest, score, quality_path}`. It raises `Stop` for each spec refusal 1–5:
- not the current job;
- not expressive or stale;
- below 80, with `code=5`;
- digest differs from `quality/<job>.json`;
- no owner line with the job id and the 12-hex prefix (`narration_bundle._owner_record(rec.root, "docs/OWNER_TASKS.md")`);
- narration-only approval names another digest.

- [ ] **Step 1: failing tests** in `software/tests/test_scene_voice_cli.py`. The class reuses `tests.test_quality.GateTests` setUp/init_and_plan/build/fake_outputs/imported and `tests.test_narration_bundle.NarrationOnlyTests.approve`, as test_narration_bundle does.
  - `test_refuses_a_redo_job_named_directly` asserts "current narration".
  - `test_refuses_stale_score`: change one take's bytes after scoring; asserts "stale".
  - `test_refuses_score_below_80`: patch the scored score to 79.0; asserts exit code 5.
  - `test_refuses_quality_json_of_other_takes`: edit `quality/narration-x1.json` takes_set_sha256; asserts "quality".
  - `test_refuses_without_owner_line`: `approve(line=False)`; asserts the 12-hex prefix in the message.
  - `test_honours_replaced_units`: a `unit_replaced` redo, rescored and approved. Asserts the returned digest equals `_takes_digest` of the takes with the redo take.
- [ ] **Steps 2–4:** FAIL, implement, PASS. Mirror. Commit `eav: approved take-set gate for scene voices`.

### Task 4: `eav scene-voice <job> --root <title> --film N`

**Interface:** `cmd_scene_voice(args)`:
1. `_approved_take_set`.
2. `voice_units` per scene (as `narration_bundle.cmd` builds them).
3. `_measured_track` into a temp WAV, read with `retime.read`.
4. For each scene: `scene_units`, `slice_scene` and `retime.write` to `film/film-NN/voice/<sid>.wav`.
5. Pauses from `retime.detect_pauses(wav, -38, shotplan.BREATH_MIN_S)`. `unit_rows` per unit, offset into the scene, gives the timing written to `_timing_path` with `TIMING_SCHEMA` keys plus `"source": "scene_voice"`.
6. Manifest `voice/<sid>.scene-voice.json`.
7. Artifacts `scene_voice` and `scene_timing`; event `scene_voice/built`.
8. It prints the film-estimate line (Task 8) when `--rates` is given.

Every scene is checked before any file is written.

- [ ] **Step 1: failing tests:**
  - `test_builds_every_scene_voice_and_timing`:
    - Asserts per scene that the WAV exists and the manifest `takes_set_sha256` equals the scored digest.
    - Asserts `unit offsets[0].start == 0.85` and `length - speech_end == 2.0` (±1 ms).
    - Asserts that the timing rows' words equal the scene text, and that `shotplan.beats(scene_text, timing)` does not raise.
  - `test_inner_pauses_equal_listen`: the scene WAV's inner samples equal the same span of `_measured_track`'s output (`np.array_equal`).
  - `test_rerun_rewrites_nothing`: mtimes and sha256 unchanged, and no second `scene_voice/built` event.
  - `test_refusal_writes_nothing`: approval missing means `film/film-01/voice` does not exist afterwards.
  - `test_never_writes_text`: patch `scenevoice.scene_units` to check the scene texts it is given against plan.json before and after; plan.json and source.json sha256 unchanged.
- [ ] **Steps 2–4:** FAIL, implement plus parser entry (`add("scene-voice", …)` with positional `job`, `--root`, `--film`, optional `--rates`), COMMANDS entry and usage text after the `scene-timing` block. PASS. Mirror. Commit `eav: scene-voice builds film voices from the approved Parler narration`.

### Task 5: scene-timing reads the scene-voice manifest

- [ ] **Step 1: failing tests:**
  - `test_scene_timing_rederives_scene_voice_timing`: after scene-voice, delete nothing; run `scene-timing --film 1 --scene S`. Asserts the timing.json bytes are unchanged and the exit code is 0 (it no longer stops on unpaused commas).
  - `test_scene_timing_refuses_edited_scene_voice`: flip one sample. Asserts the Stop message names the scene-voice manifest.
- [ ] **Steps 2–4:** in `cmd_scene_timing`, a `<sid>.scene-voice.json` branch comes before the passages branch and calls the same `scenevoice.unit_rows` path. FAIL, implement, PASS. Mirror. Commit.

### Task 6: flow accepts the scene voice (`_cinematic`, `scene_state`, orchestrate)

- [ ] **Step 1: failing tests:**
  - `test_status_names_scene_voice_not_eleven` (test_scene_voice_cli): imported, scored and approved. Asserts `next_action` contains `scene-voice narration-x1` and does not contain "Eleven" or "voice.json".
  - `test_cinematic_when_narration_only_approval_names_job`: asserts `_cinematic(rec, root, "film-01")` is True with the approval and False without it (main flow kept).
  - `test_scene_state_after_scene_voice_is_paper_edit`: asserts the state is `paper_edit` (the timing exists).
  - `test_stale_scene_voice_is_voice_state`: a new redo is imported and rescored. Asserts state `voice` and the text says rebuild.
  - `test_without_approval_eleven_text_stays`: asserts the old text contains "Eleven v4" (backward compatibility).
  - `test_orchestrate_runs_scene_voice` (test_orchestrate): asserts `_scene_steps` gives argv `["scene-voice", "narration-x1", "--root", …, "--film", "1"]` and that `"scene-voice" in ALLOWED`.
- [ ] **Steps 2–4:** FAIL, implement, PASS. Mirror. Commit `eav: cinematic flow accepts the approved Parler scene voice`.

### Task 7: R1 at Parler pace (`shotplan`, `scenevoice.cut_candidates`, `scenevoice.r1_min`)

**Interfaces:**
- `shotplan.TAIL_CUT_S = 0.3`.
- An input shot `{"beats": "tail", …}` may only be last. The previous shot ends at `speech_end + TAIL_CUT_S`, the tail shot ends at `length_s`, and `sound.vo` is `""`.
- `shotplan.long_stretches(sp) -> list[(start, end)]`: R1 stretches over 6 s.
- `scenevoice.cut_candidates(timing: dict) -> list[float]`: 0, the midpoint of every beat pause (`shotplan.beats`), `speech_end + 0.3`, and `length_s`.
- `scenevoice.r1_min(cands, length, wan_limit=1) -> dict | None`: an exhaustive DP. It minimises Wan clips, then shots under 4 s, then shots, subject to R1, R2, R3 (a ≥4 s shot spanning 70–85%) and R12. It returns `{shots: [(start, end, motion, clips)], stills, wan_clips}`.

- [ ] **Step 1: failing tests:**
  - `test_tail_shot_layout`: asserts the shot ends, `vo == ""`, and that `check()` has no R1 for a 6.8 s last stretch split by the tail.
  - `test_tail_shot_must_be_last` raises `ValueError`.
  - `test_r1_min_uses_wan_only_where_forced`: candidates with one 7.2 s unsplittable stretch. Asserts exactly one wan shot with `clips == 2`, and that every glide is ≤ 6.0.
  - `test_r1_min_none_when_two_forced_stretches`: two stretches over 6 s in one scene return None (R12).
  - `test_plan_shots_prints_forced_stretch`: a cli run on a plan with a 7.0 s beat. Output contains "no legal cut" and "the scene's Wan shot (2 actions)".
  - `test_r1_wording_unchanged`: `shotplan.GAP_S == 6.0`, `WAN_LIMIT_DEFAULT == 1`, `PEAK_LO, PEAK_HI, PEAK_MIN_S == 0.70, 0.85, 4.0`.
- [ ] **Steps 2–4:** FAIL, implement, PASS. Mirror. Commit `eav: tail cut and the deterministic R1 minimum at Parler pace`.

### Task 8: `eav film-estimate` and the orchestrate owner hold

**Interfaces:**
- `filmestimate.estimate(plans: dict, rates: dict, candidates: int = 3, wan_res: str = "896x512") -> dict` returns `{stills_usd, clips_usd, usd, cu, stills_jobs, clips_jobs, shots, wan_clips}`.
  - Stills are chunked until `budget.gpu_seconds ≤ colab_jobs.MAX_CHUNK_SECONDS`.
  - film_clips are split into `colab_jobs.FILM_SESSION_S` sessions.
  - Pricing uses `modal_run.usd_estimate`, and the depth maps of glide stills are included.
- `cmd_film_estimate(args)` is read-only:
  - It uses the timing files when present, otherwise the scene-voice build in memory. It prints the figure against `budget.modal_caps(...)["title"]` minus `ledger.modal_title_usd`.
  - `--record --by <owner> --quote "<words>"` writes `film_estimate/owner_decided` with `{film, usd, cu, candidates, estimate_sha256}`.
- In orchestrate, a film whose latest estimate passes the remaining cap without a matching owner event gets one `Step(…, "cap", OWNER, "<exact figure>")` and no BUILD step.

- [ ] **Step 1: failing tests** (`test_filmestimate.py`, rates copied from `production/audiovisual/rates.json` into the test):
  - `test_estimate_matches_scene_usd_for_one_scene`: a one-scene plan. Asserts `usd` equals `cli._scene_usd` within US$0.01.
  - `test_batched_is_cheaper_than_per_scene`: 28 scenes of 12 shots. Asserts `estimate(...)["usd"] < sum(_scene_usd)`.
  - `test_candidates_scale_stills`: asserts the stills_usd with 3 candidates is greater than with 1, and clips_usd is equal.
  - `test_cli_film_estimate_is_read_only`: record.json sha256 unchanged without `--record`.
  - `test_orchestrate_holds_over_cap_film`: estimate US$9 against US$5.34 left. Asserts one owner `cap` step that contains "US$9" and no `job` argv. With the owner event recorded, the BUILD step appears.
- [ ] **Steps 2–4:** FAIL, implement, PASS. Mirror. Commit `eav: per-title film estimate before any GPU job`.

### Task 8b: one candidate per shot (owner, 30 Nov 2026: "1 candidate per shot")

**Files:** `software/eav/cli.py` (the cinematic `job stills` build for a scene), `software/eav/orchestrate.py` (config),
`software/eav/filmestimate.py`, tests in `test_cli.py`, `test_orchestrate.py`, `test_filmestimate.py`.

- A title's `orchestrate.json` key `stills_candidates` (int, 1 to 3; default 3 so বিচারক and existing titles are
  unchanged) sets the candidates per shot of the scene stills jobs orchestrate builds. A value outside 1..3, a bool or
  a non-int is refused (exit 2) with the key named.
- A title whose scene voice comes from `scene-voice` (a `voice/<scene>.scene-voice.json` exists) defaults to 1 when
  the key is absent (the owner's decision for the Parler films).
- `film-estimate` uses the same resolved candidate count by default (its `--candidates` overrides for comparison only).
- Tests: `test_stills_candidates_from_orchestrate_json`, `test_parler_title_defaults_to_one_candidate`,
  `test_bad_stills_candidates_refused`, `test_estimate_uses_resolved_candidates`.
- Check how the stills job forecast counts candidates, so the Colab/Modal forecast falls with the count.

### Task 9: docs, mirror and the read-only thakurda check

- [ ] **Step 1:**
  - `SKILL.md`: replace the Eleven-only voice line with one line naming `scene-voice` for titles with an approved Parler narration. Check `wc -l SKILL.md` < 260.
  - `references/earnalism-voice.md`: a "Parler scene voice (decision C, 30 Nov 2026)" section, at most 15 lines.
  - `references/film-recipe.md`: the tail shot, breath cuts, the shot floor approval point and `film-estimate`.
- [ ] **Step 2:** `test_skill_files` gains `test_scene_voice_is_documented`, which asserts SKILL.md names `scene-voice` and `film-estimate`. Run `$EAV tests.test_skill_files`: PASS.
- [ ] **Step 3: smoke run on a copy** (never production):
  - `cp -r production/audiovisual/thakurda "$TMPDIR/thakurda-copy"`, then run `scene-voice narration-90d5e987 --root "$TMPDIR/thakurda-copy" --film 1 --rates production/audiovisual/rates.json`.
  - Expect 28 scene WAVs totalling about 1555.6 s, and an estimate line of US$30.71 (3 candidates, 896×512), ±US$0.50.
  - Then `status --root "$TMPDIR/thakurda-copy"` shows `paper_edit` for f01s001.
  - `git status --short production` must be empty.
- [ ] **Step 4:** full suite PASS. Mirror diff empty. Commit `docs: Parler scene voice route` by explicit paths.
