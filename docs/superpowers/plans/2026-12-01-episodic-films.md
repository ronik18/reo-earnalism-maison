# Episodic films (markers on one film per title, score-driven visual loop) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Every title's film plays as numbered 3–5 minute episodes on one film per unit (rail, cancellable countdown, recap after a gap, end card), produced by a score-driven shot loop that regenerates only failing shots inside an owner-approved 25 % reserve, and added to a title whose audio is already live without touching that audio.

**Architecture:** One contract (`contracts/film-episodes.schema.json`) couples the four lanes. eav plans episodes on the measured ElevenLabs scene timing, prices and builds film-wide batched jobs, scores shots (gates + root's adherence review) and episodes, and writes `film.episodes.json` into the film bundle. Root's new `add-film` phase stores the cue list in the video asset's `validation_evidence`; library validates and reads it; the Play story film player derives episodes from `position_ms`. No migration, no new asset kind, no OpenAPI change.

**Tech Stack:** Python 3.13 stdlib + numpy + ffmpeg/OpenCV (eav), Django 5.2 on PostgreSQL, React 19 + TypeScript islands (esbuild, `node --test`), Playwright Chromium, Colab and Modal (`modal-jobs` workflow) for GPU jobs only.

**Spec:** `docs/superpowers/specs/2026-11-30-episodic-films-design.md` (cited as `design §n`). Also read: `docs/superpowers/reviews/2026-11-30-episodic-films-builder-check.md` (cited `builder B1–B5`), `docs/superpowers/plans/2026-11-30-elevenlabs-narration.md` (cited `narration plan Task n`), `docs/superpowers/specs/2026-11-30-play-story-design.md` (cited `play-story §n`), `docs/COORDINATION.md`, `AGENTS.md`.

**Commands used below**
- `$EAV <modules>` = `(cd skills/earnalism-audiovisual/software && python3 -m unittest <modules>)`
- `EAVCLI` = `(cd skills/earnalism-audiovisual/software && python3 -m eav.cli …)`
- `$TEST <labels>` = `MAISON_ENV=test MAISON_TEST_DB_NAME=maison_test_epi_<task> DATABASE_URL='postgres://maison@127.0.0.1:55433/maison?sslmode=disable' .venv/bin/python manage.py test <labels> --noinput` (a unique `<task>` per concurrent run; PostgreSQL always)
- `$CLIENT` = `npm run check`; `$BUILD` = `npm run build`
- `$BROWSER` = `MAISON_REQUIRE_BROWSER=1 $TEST integration_tests.test_film_playback`
- `$MIRROR` = `rsync -a --exclude __pycache__ skills/earnalism-audiovisual/ .agents/skills/earnalism-audiovisual/` (the two trees stay byte-identical)

## Global Constraints

**Owner answers (binding, quoted from design "Owner answers" and `docs/OWNER_TASKS.md:88-100`).**
- Decision 2: "Go with 'Episode markers on one film per title'".
- Answer 1, "Add-film step": "a reviewed step attaches a film to a story that already has live audio. Audio goes live first."
- Answer 2, "Switch now": "paid film runs under the 29 Nov films plan pause, and anything that fits is reused. বিচারক gets a new episodic film on its ElevenLabs narration later."
- Answer 3, "Yes, within reserve": "one film-estimate approval per title also authorises automatic remakes inside its 25% reserve. The finished film still comes to the owner."
- Answer 4, "Yes, count it": "a Claude review of each image against the story text counts in the shot score."
- Second round, "Raise their caps": "the title CU caps are now সমাপ্তি 65 and মেঘ ও রৌদ্র 85". Shot density unchanged.
- Second round, "Start again": "a new published revision starts readers and listeners from the beginning. Places do not carry over, as today." No place carry is built.
- Second round, "Number + phrase": "episodes are named "Episode N · <phrase from the text>". The names are proposed by root and approved by the owner with each title."
- Decision 4: narration is ElevenLabs (Subhajit for Bengali with auditioned character voices, Sakshi faster for English), one narration per title for Audio only and the film, via `eav scene-voice`, with a quiet continuous score bed.

**Money and caps.**
- Modal: US$42.50 a month shared by all sessions; US$6 per title for its life, US$7 for atithi, samapti and megh-o-roudra (`production/audiovisual/rates.json:76-81`). Modal runs only through the integration line's `modal-jobs` workflow.
- Colab: 100 CU per calendar month (`eav/budget.py:42`); title lifetime CU caps from `production/audiovisual/title-caps.json`: bicharak 100, samapti 65, megh-o-roudra 85, every other title 60 (`budget.TITLE_CAP`). The title CU cap counts Modal CU too (`_cu_over`, `eav/cli.py:9062-9066`).
- Route: Modal for the leading jobs that fit what is left of the title's Modal cap, the rest on Colab ("Keep the caps; rest on Colab").
- **No GPU spend for a title before the owner's `film-estimate --record` on that title's figure (first pass + 25 % reserve, inside `estimate_sha256`).** Automatic `-rN` fix jobs run only inside that recorded reserve; the guard stops them when it is used. Nothing is split to fit a cap or the reserve.
- **Paid film runs under `docs/superpowers/plans/2026-11-29-films-for-live-titles.md` stay paused until this plan's pilot (Task 21) is owner-approved.** Reuse at 0 CU (`eav adopt`) is allowed where an approved shot plan matches.
- ElevenLabs credits are never spent for films; the film reuses the approved narration at 0 credits. Only the integration line calls ElevenLabs.
- No paid generator or credit-spending connector (Kling, Veo, Luma, Runway, Canva, Adobe) is used, not even for one test. CLIP is barred.

**Narration source.** The Parler narration artefacts (approval files, `narration-*` Parler jobs, Parler-timed shot plans such as `thakurda/specs/shot-plan-pilot/*`) are **not** the film's voice. Scene voices come only from an owner-approved ElevenLabs job (narration plan Task 9 Step 18). Parler-timed shot plans are re-timed, never reused as they stand.

**Owner approval gates.**
- Per title: the film-estimate figure (`film-estimate --record`), then the finished film with its episode names, markers, recaps, shot and episode score reports and spend (`episodes --approve --by <owner> --quote "<owner's words>"`), then the title's video clearance and the owner's instruction before `add-film` publish.
- The pilot's review (Task 21) gates every other title's paid stages.
- `orchestrate` never passes `--by`, `--approve`, `--accept*` or `--override*` (`REFUSED_FLAGS`, `eav/orchestrate.py:46-50`).

**Lanes (COORDINATION.md, AGENTS.md active ownership) and commits.**
- Root Integration: `contracts/`, `operations/`, `config/`, `integration_tests/`, `e2e/`, `docs/`, `production/` evidence, the adherence review records, provider/publish actions, **all commits**.
- Audiovisual lane (`claude/great-gates-tpoz8n`): `eav` film modules (`episodes.py`, `shotscore.py`, `adherence.py`, `filmestimate.py`, `film_quality.py`, `film_bundle.py`, `shotplan.py`, `orchestrate.py`), Colab bookings, film production runs. Shared core `eav/cli.py`, `budget.py`, `colab_jobs.py`, `importer.py`: pull the other line's latest before editing; each `cli.py` diff is parser flags plus a dispatch line, logic in its own module.
- Skill lane (same branch): `skills/earnalism-audiovisual/SKILL.md`, `references/film-recipe.md`, then `$MIRROR`.
- Media/commerce: `library/`, `billing/`, `learning/`. Frontend: `client/`, `web/`, `templates/`, `static/`, package/build files. Backend (`accounts/`, `reader/`, `core/`): **no change**.
- Lanes implement and test; they never commit or push. Root reviews and commits each task with the message given, ending with the session's attribution lines.

**Zero change to approved rights and policy.** `contracts/publication-policy.json` (six active regions IN, US, GB, SG, PH, TH; adults only), rights rows, access policy semantics (films free, Pass = reader + audio), the browser-report publish gate and R1–R12 are unchanged. No AI notice or narrator credit on screen (R9). The Hungry Stone keeps its "AI translation" label.

**Never:** invent hooks or reorder the text; autoplay under Save-Data or `low_data_mode`; a countdown that cannot be cancelled by keyboard; lower the 75 shot threshold, the 80 film or episode gates, or call an unmeasured component a pass; pay to fix a sync or framing fault; post a full film or episode to a social platform; change live audio while adding a film.

## Review Focus

1. **Seeking across a marker** (scrub forward past it, scrub back into the last 5 s before it, seek while the countdown shows): the countdown appears only on continuous playback into `[marker − 5 s, marker)`, a seek clears it and any Cancel, and Cancel never pauses at a marker the viewer skipped. → Task 15 tests `countdown_clears_on_seek`, `cancel_targets_only_the_next_marker`.
2. **Bengali names and the 60-character bound**: eav (Python `len`), library (Python `len`) and the client must count Unicode code points the same way, and never truncate a name. → Task 0 case `title_61_code_points`, Task 4 and Task 10 run it; Task 16 renders names whole.
3. **A cue list that no longer matches its film** (re-encoded mp4, a different `duration_ms`, edited evidence): the server never ships it; the player falls back to the plain film with no rail. → Task 10 `episodes_for_returns_none_on_sha_mismatch`, Task 14 boot test.
4. **Recap edge cases**: saved place inside episode 1, exactly on a marker, inside the first 15 s of an episode, an episode whose `recap` is null, `updated_at` null or 11:59 h old, a Film↔Audio handover with `start`. The recap plays only when every condition in design §7.3 holds, and Progress is never written from inside it. → Task 15 `recap_plan_*` tests.
5. **The fix guard with an open reservation and a chunked first attempt**: a fix job's forecast must count open (unsettled) fix rows as used, a chunked or session-split `-f01` must count as the fix base, and a fix that would need splitting is refused, not split. → Task 3 tests `guard_counts_open_forecast`, `fix_base_accepts_chunk_group`, `fix_never_split`.

## Design ↔ code disagreements found (and how this plan resolves them)

| # | Design says | Code says | Resolution |
|---|---|---|---|
| D1 | `film-estimate` prices film-wide batched jobs (design §7.2.3, citing `filmestimate.py:35-47,71-89`) | Since `c8ac23d` it prices **one job per scene and kind**: `eav/filmestimate.py:4-12` ("Nothing is batched across scenes"), `:102-112`; `_film_estimate_text` says so (`eav/cli.py:9074-9078`). Estimate and `orchestrate` (`orchestrate.py:291-295`) now agree on per-scene | Tasks 1 and 2 move **both** to the film-wide shape together; Task 2's test asserts the estimate's job list equals the ids `orchestrate` builds. No paid stage before both land. |
| D2 | The owner's one `--record` per title precedes any spend (design §7.7 step 5) | `_film_estimate_hold` lets builds through **without** a decision when `est["usd"] - own` fits the Modal cap left (`eav/orchestrate.py:579`) | Task 2: an episodic film builds no GPU job until `film_estimate_decided` is true, whatever the cap. |
| D3 | 2 Wan takes per shot and a 25 % reserve inside the hashed figure (design §7.2.3) | One chain per Wan shot, seed 0 (`filmestimate.py:53-58`); no reserve in the dict or the `--record` event (`filmestimate.py:115-120`, `cli.py:9147-9150`) | Task 1. |
| D4 | One owner approval per title (design §7.7) | Every scene waits on an owner `review` of its own scene film (`_scene_after_mix`, `eav/cli.py:2168-2200`; `WAITS["owner_review"] = OWNER`, `orchestrate.py:66`) | Task 7: for a film with an approved `episodes.plan.json`, a scene ends at `scene_ready` once its scene cut passes `qc`; the owner approves the whole film once with `episodes --approve`. Older films keep per-scene review. |
| D5 | `scene-voice` cuts the ElevenLabs narration (design §7.1) | `_approved_take_set` accepts only an expressive (Parler-scored) job and refuses an ElevenLabs one: `_expressive` is false for it (`eav/cli.py:1272-1275`, `:1429-1460`) | Not changed here. The pilot gate (Task 19) requires narration plan Tasks 3–4 (engine-aware score, approval v2) merged, which make `scene-voice` engine-neutral (COORDINATION.md:91-92). |
| D6 | `film-score` on `--shots`: "sync and mix unchanged" (design §7.6) | `score_film` measures intelligibility from a film `narration.wav` (`film_quality.py:284-292`); `film --shots` writes none, nor `timing.json` (`cli.py:5946-6047`); static shots trip `freezedetect` (`film_quality.py:71-72`) | Task 6: `film --shots` also writes `narration.wav` (scene voices joined on the same frame-aligned starts) and `timing.json`; freeze events inside plan-`static` shot spans are exempt. |
| D7 | Episodes 150–360 s on scene runs (design §7.1) and contiguous `[0, duration_ms]` (design §7.4) | The film timeline adds `film.TITLE_S` 4.0 s before episode 1 and `film.CREDITS_S` 5.0 s plus the END card after the last (`eav/film.py:442`, `assemble_shots`) | The contract's bounds apply to the **film timeline**. Task 4's partition adds `head_s` to episode 1 and `tail_s` to the last before checking bounds. |
| D8 | Stills candidates are 1 for every film (COORDINATION.md:93-94) | `stills_candidates` defaults to 3 unless the title is "Parler" (`eav/cli.py:8973-8990`); `_parler_title` is true once any scene-voice manifest exists | No code change: `scene-voice` precedes `film-estimate` in the flow. Task 1 pins `candidates == 1` after `scene-voice` with a test. |
| D9 | Line references (design written at `10d60ec`/`b39dad3`) | Moved on this branch: frame-aligned starts `cli.py:5989` (design 5751), film-score shots skip `cli.py:1811-1813` (1547,1641-1643), `_cu_over` `cli.py:9062` (9019), `--record` `cli.py:9147` (9104), `film_estimate_decided` `cli.py:9157` (9113), part list `client/video.tsx:203` (202), `ended` `video.tsx:150` (149) | Tasks cite current lines. No behavioural effect. |
| D10 | `_require_fix_base` accepts a batched first attempt "as it stands" (design §7.2.3) | True only through the chunk-group rows `_jobs` adds (`eav/cli.py:594-598`); `budget.earlier_attempt`'s split rule covers `-1/-2` sessions, not `-c1of4` chunks | Kept; Task 3 pins it with `fix_base_accepts_chunk_group`. |

## File map

| Lane | Create | Modify |
|---|---|---|
| Root | `contracts/film-episodes.schema.json`, `contracts/film-episodes.example.json`, `contracts/film-episodes.cases.json`, `operations/test_film_episodes_contract.py`, `operations/test_add_film.py` | `operations/management/commands/attach_audiovisual_film.py`, `operations/management/commands/attach_audiovisual_audio.py`, `integration_tests/test_film_playback.py`, `e2e/production/accessibility.spec.mjs`, docs listed in Task 0b, `docs/OWNER_TASKS.md` |
| Audiovisual | `eav/episodes.py`, `eav/shotscore.py`, `eav/adherence.py`, `tests/test_episodes.py`, `tests/test_shotscore.py`, `tests/test_adherence.py`, `tests/test_film_jobs.py`, `tests/test_fix_guard.py` | `eav/filmestimate.py`, `eav/orchestrate.py`, `eav/film_quality.py`, `eav/film_bundle.py`, `eav/shotplan.py` (advisory prints), shared `eav/cli.py`, `eav/budget.py`, `eav/colab_jobs.py`, `eav/narration_bundle.py`; tests `test_filmestimate.py`, `test_orchestrate.py`, `test_film_quality.py`, `test_film_score_cli.py`, `test_film_bundle.py` |
| Skill | – | `skills/earnalism-audiovisual/SKILL.md`, `references/film-recipe.md`, mirror |
| Media | `library/film_episodes.py`, `library/test_film_episodes.py` | `library/services.py` (`clone_revision` skip kinds), `library/test_film_delivery.py` |
| Frontend | `client/episodes.ts`, `client/episodes.test.ts` | `client/video.tsx`, `client/story.tsx`, `client/state.test.ts` (register test), `web/views.py`, `web/i18n.py`, `web/test_video_film.py`, `static/maison/app.css` |

(`eav/` and `tests/` above are under `skills/earnalism-audiovisual/software/`.)

## Phases, lanes, sizes and compute

| Phase | Tasks | Lane | Size | Compute / spend |
|---|---|---|---|---|
| 0 Contract and records | 0a, 0b | Root | S | code/docs only |
| 1A eav coupling (sequential, shared core) | 1, 2, 3 | Audiovisual | L (1 M, 2 L, 3 M) | code only; tests use fakes |
| 1B eav scoring and assembly (parallel with 1A after Task 2's interfaces) | 4, 5, 6, 7, 8 | Audiovisual | L (4 M, 5 L, 6 M, 7 M, 8 S) | code only; CPU fixtures |
| 1C Media | 10, 11 | Media | S | code only |
| 1D Root operations | 9, 12, 13 | Root | L (9 L, 12 M, 13 M) | local PostgreSQL + Playwright only |
| 1E Frontend | 14, 15, 16 | Frontend | L (14 S, 15 M, 16 L) | code only; local browser |
| 1F Skill docs | 17 | Skill | S | docs only |
| 2 Pilot | 18 (preflight), 19 (plan and figure), 20 (paid production), 21 (assembly, owner review, add-film) | Root drives; Audiovisual runs `eav`/Colab; Root reviews adherence | L | **19: 0 CU** (CPU). **20: paid** (Modal within the title cap left, rest Colab, inside the recorded figure). 21: CPU + local/staging browser |
| 3 Roll-out | 22 (template, once per title) | as Phase 2 | M per title | paid per title, inside its recorded figure |

**Can start now without compute:** 0a, 0b; then 1, 4, 10, 11, 15 in parallel; 2, 3, 5, 6, 7, 8, 9, 12, 14, 16, 17 as their dependencies land. Nothing in Phases 0–1 needs a GPU, a provider call or money.

---

## Phase 0 — Root: the contract first

### Task 0a: Episode cue list contract

**Lane:** Root. **Depends on:** nothing. **Gate:** no eav episode writer, library validator, web or client episode work starts before this commit.

**Files:**
- Create: `contracts/film-episodes.schema.json` (JSON Schema 2020-12, `$id` `earnalism.audiovisual-film-episodes.v1`)
- Create: `contracts/film-episodes.example.json` (golden: 3 acts-less episodes like The Selfish Giant) and a second golden inside the cases file with 2 acts
- Create: `contracts/film-episodes.cases.json` (`[{"case", "doc", "rule"}]`: valid cases have `"rule": null`)
- Test: `operations/test_film_episodes_contract.py`

**Interfaces — Produces (every lane uses these names):**
- Document keys: `schema` (const `"earnalism.audiovisual-film-episodes.v1"`, following the `film_timing` precedent), `unit_id` (uuid string), `mp4_sha256` (64 hex), `duration_ms` (int ≥ 1), `acts: [{n, title, start_ms}]` (`[]` for a title with no headings), `episodes: [{n, act, title, start_ms, end_ms, recap}]` with `act` int or null, `recap` `{start_ms, end_ms}` or null. No other keys (`additionalProperties: false` everywhere).
- `title` is the **phrase only** (book's words, edition language); the client composes "Episode n · title". 1–60 Unicode code points, no leading/trailing space, no newline.
- Cross-field rules, listed in the schema under `"x-rules"` with these exact codes (JSON Schema cannot express them; each validator implements them):
  - `E-NUMBERING`: `n` runs 1..N; acts `n` 1..A; every `act` names an existing act or is null when `acts` is empty.
  - `E-CONTIGUOUS`: `episodes[0].start_ms == 0`, `episodes[k].end_ms == episodes[k+1].start_ms`, `episodes[-1].end_ms == duration_ms`.
  - `E-LENGTH`: every episode `150000 <= end_ms - start_ms <= 360000` (film timeline, title card and credits included: D7).
  - `E-ACTS`: `acts[0].start_ms == 0` when acts exist; every act start equals some episode's `start_ms`, or lies inside an episode that crosses at most one act heading (design §7.1 merge rule); act starts strictly increase.
  - `E-RECAP`: episode 1's `recap` is null; a non-null recap lasts 10000–15000 ms and lies inside an earlier episode.
  - `E-TITLE`: the title rule above.
- Bounds are checked in code points (`len()` in Python, `[...s].length` in TS).

- [ ] **Step 1: Write the failing test** `operations/test_film_episodes_contract.py`:

```python
class FilmEpisodesContract(SimpleTestCase):
    def test_schema_declares_id_and_rule_codes(self):
        s = load("contracts/film-episodes.schema.json")
        self.assertEqual(s["$id"], "earnalism.audiovisual-film-episodes.v1")
        self.assertEqual(set(s["x-rules"]), {"E-NUMBERING", "E-CONTIGUOUS", "E-LENGTH", "E-ACTS", "E-RECAP", "E-TITLE"})
    def test_schema_uses_only_the_subset_keywords(self):  # so the stdlib subset check below is complete
        self.assertLessEqual(keywords(load("contracts/film-episodes.schema.json")), SUBSET)
    def test_example_is_structurally_valid(self):
        self.assertEqual(structural_errors(load("contracts/film-episodes.example.json")), [])
    def test_every_case_names_a_known_rule_or_none(self):
        for c in load("contracts/film-episodes.cases.json"):
            self.assertIn(c["rule"], {None, *load(SCHEMA)["x-rules"]}, c["case"])
    def test_cases_cover_every_rule_and_the_bengali_title(self):
        cases = load("contracts/film-episodes.cases.json")
        self.assertTrue({c["rule"] for c in cases} >= set(load(SCHEMA)["x-rules"]))
        self.assertIn("title_61_code_points", {c["case"] for c in cases})
        self.assertIn("title_60_bengali_code_points_valid", {c["case"] for c in cases})
```

`SUBSET` = `{"$schema","$id","title","description","x-rules","type","required","properties","additionalProperties","items","minItems","minimum","maximum","minLength","maxLength","pattern","const","anyOf","null"}`; `structural_errors` is a ~40-line stdlib walker in the test module for exactly that subset.

- [ ] **Step 2: Run** `$TEST operations.test_film_episodes_contract` → FAIL (files missing).
- [ ] **Step 3: Write the schema, example and cases.** Cases include at least: valid 3-episode, valid 2-act with a merged short act, gap between episodes, overlap, first start ≠ 0, last end ≠ duration, 149 999 ms episode, 360 001 ms episode, recap on episode 1, recap 9 999 ms, recap in a later episode, act start not on a boundary, `title_61_code_points`, `title_60_bengali_code_points_valid`, empty title, extra key.
- [ ] **Step 4: Run** `$TEST operations.test_film_episodes_contract` → PASS.
- [ ] **Step 5: Commit** `"Contract: film episode cue list (earnalism.audiovisual-film-episodes.v1) with golden example and rule cases"`.

### Task 0b: Records and approved-document amendments

**Lane:** Root (docs). **Depends on:** nothing. Docs only.

**Files (modify):** `docs/superpowers/plans/2026-11-29-films-for-live-titles.md` (banner: superseded for films by the episodic design, answer 2; reusable inputs listed), `docs/superpowers/specs/2026-11-23-earnalism-audiovisual-design.md:182`, `docs/superpowers/specs/2026-11-30-play-story-design.md` (§3.2, §3.3, §4.2 rule 3, §7, §8, §11, §12 as design §9 lists; §4.1, §4.3, §4.4, §5, §6, §9, §10 untouched), `docs/superpowers/specs/2026-11-27-earnalism-cinematic-film-design.md` (E1–E4 and the shot score added; one approval per title at `:363`), `docs/superpowers/specs/2026-11-30-parler-scene-voice-design.md` §C (thakurda figure superseded), `docs/COORDINATION.md` (adherence review records: root writes, the audiovisual lane reads; paid film runs paused until the pilot is approved), `docs/OWNER_TASKS.md` (pause recorded).

- [ ] **Step 1:** Make each amendment as design §9 words it; quote the owner answers verbatim; change no other text.
- [ ] **Step 2: Check** `git diff --stat` touches only the files above; `$EAV tests.test_skill_files` → PASS (no skill file changed).
- [ ] **Step 3: Commit** `"Docs: episodic films amend the approved film, Play story and cinematic specs; 29 Nov films plan superseded for films; paid film runs paused until the pilot"`.

---

## Phase 1A — Audiovisual lane: film-wide jobs, the figure and the reserve (shared core; one at a time)

### Task 1: `film-estimate` prices the film-wide shape, 2 takes and the reserve

**Lane:** Audiovisual (`eav/filmestimate.py`; shared `eav/cli.py` for `_film_estimate_text` and `--record`). **Depends on:** nothing. **Gate:** Task 2 lands in the same review cycle; no paid stage between them.

**Files:**
- Modify: `skills/earnalism-audiovisual/software/eav/filmestimate.py` (`estimate`, `_clips_job`, new `_film_jobs`), `eav/cli.py:9010-9040` (`_film_estimate`), `:9069-9096` (`_film_estimate_text`), `:9112-9154` (`cmd_film_estimate` record)
- Test: `skills/earnalism-audiovisual/software/tests/test_filmestimate.py`

**Interfaces — Produces:**
- `filmestimate.RESERVE_SHARE = 0.25`, `filmestimate.WAN_TAKES = 2`.
- `filmestimate.estimate(plans: dict, rates: dict, candidates: int = 1, wan_res: str = "896x512", takes: int = WAN_TAKES, film: int = 1, slug: str = "") -> dict` returns the existing keys plus `takes`, `shape: "film"`, `reserve: {"share": 0.25, "cu": float, "usd": float}`, `figure_cu`, `figure_usd`; `jobs` are now the film-wide jobs, each `{"scenes": [...], "job": <id>, "kind", "seconds", "usd", "cu"}` with ids `f"{slug}-stills-f{film:02d}"` (chunks `-c<i>of<n>`) and `f"{slug}-film-clips-f{film:02d}"` (sessions `-<k>`).
- Each Wan shot contributes `takes` full chains (keys `<key>`, `<key>-t2`, continuation `-c<k>` per take); every glide still contributes one depth map; all scenes' stills go into one stills job split by `colab_jobs.chunk_sizes`; all chains and depth maps into film_clips sessions by `FILM_SESSION_S`.
- `filmestimate.sha256(est)` unchanged (hashes the whole dict, reserve included).
- `film_estimate/owner_decided` event detail adds `figure_usd`, `figure_cu`, `reserve`, `takes`; `film_estimate_decided` also requires `takes` to match.

- [ ] **Step 1: Write the failing tests:**

```python
def test_film_wide_shape_ids_and_counts(self):
    est = filmestimate.estimate(PLANS_3_SCENES, RATES, candidates=1, film=1, slug="thakurda")
    self.assertEqual({j["job"].split("-c")[0] for j in est["jobs"] if j["kind"] == "stills"}, {"thakurda-stills-f01"})
    self.assertTrue(all(j["job"].startswith("thakurda-film-clips-f01") for j in est["jobs"] if j["kind"] == "film_clips"))
    self.assertEqual(est["shape"], "film")
def test_two_takes_double_the_clips(self):
    one = filmestimate.estimate(PLANS_WAN, RATES, takes=1); two = filmestimate.estimate(PLANS_WAN, RATES, takes=2)
    self.assertEqual(two["wan_clips"], 2 * one["wan_clips"]); self.assertGreater(two["clips_usd"], one["clips_usd"])
def test_reserve_is_a_quarter_and_inside_the_hash(self):
    est = filmestimate.estimate(PLANS_3_SCENES, RATES)
    self.assertAlmostEqual(est["reserve"]["cu"], round(0.25 * est["cu"], 3))
    self.assertAlmostEqual(est["figure_usd"], round(est["usd"] + est["reserve"]["usd"], 4))
    changed = {**est, "reserve": {**est["reserve"], "cu": est["reserve"]["cu"] + 1}}
    self.assertNotEqual(filmestimate.sha256(est), filmestimate.sha256(changed))
def test_batched_is_cheaper_than_per_scene_setups(self):  # 28 scenes: one set-up per kind, not 56
    self.assertLess(filmestimate.estimate(PLANS_28, RATES)["cu"], PER_SCENE_CU_28)
def test_record_writes_the_figure(self): ...  # cmd_film_estimate --record: detail has figure_usd, figure_cu, reserve, takes
def test_candidates_is_one_after_scene_voice(self): ...  # D8: a title root with a scene-voice manifest prices 1 candidate
def test_estimate_text_states_figure_and_reserve(self): ...  # "first pass US$x / y CU + 25 % reserve US$a / b CU = figure"
```

- [ ] **Step 2: Run** `$EAV tests.test_filmestimate` → FAIL.
- [ ] **Step 3: Implement** the signature above; `split()` routes the figure's jobs Modal-first then Colab exactly as today; `_cu_over` checks `figure_cu` against the title room and the Colab part of the figure against the month room; `_film_estimate_text` names "film-wide batched jobs" instead of "one job per scene".
- [ ] **Step 4: Run** `$EAV tests.test_filmestimate tests.test_scene_voice_cli` → PASS.
- [ ] **Step 5: Commit** `"eav film-estimate: film-wide batched jobs, 2 takes per Wan shot and the 25% reserve inside the hashed figure"`.

### Task 2: The film-wide job shape in `job`, `scene_state` and `orchestrate`; decision always required

**Lane:** Audiovisual (shared `eav/cli.py`, `eav/colab_jobs.py`; `eav/orchestrate.py`). **Depends on:** Task 1.

**Files:**
- Modify: `eav/cli.py:3411-3500` (`cmd_job`: R11 per listed scene, `_film_clips_scene_spec` per scene), `:2031-2035` (`_pending_scene_jobs`), `:2037-2165` (`scene_state` job lookups by membership), parser (`--film-wide`)
- Modify: `eav/colab_jobs.py` (spec accepts `"scenes"`; job row keeps the list)
- Modify: `eav/orchestrate.py:291-295` (`_film_job_id`), `:475-517` (BUILD once per film and kind), `:544-588` (`_film_estimate_hold`)
- Test: `tests/test_film_jobs.py` (new), `tests/test_orchestrate.py`

**Interfaces — Produces:**
- `job stills|film_clips --film N --rates R --film-wide --job-id <slug>-<kind>-fNN`: composes one spec from every scene's `specs/<sid>.<kind>.json` (refuses naming the scenes whose spec is missing), keys stay `<sid>-<n>`; writes the composed spec beside the job; `--spec` with `"scenes": [...]` is accepted too. Job rows carry `"scenes": [...]` and no `"scene"`.
- `cli._job_scenes(job: dict) -> list[str]` (the job's `scenes`, or `[scene]`); every scene lookup uses membership.
- `orchestrate._film_job_id(slug: str, kind: str, film: int) -> str` → `"thakurda-stills-f01"`, `"thakurda-film-clips-f01"`.
- BUILD steps for a film are emitted once, as one step with `scene=None`, when **every** scene of the film is in that BUILD state (stills: `stills_build`; clips: `clips_build`); otherwise the scenes already there wait with text "waiting for the film's other scenes".
- `_film_estimate_hold`: for a film with `film/film-NN/episodes.plan.json`, holds every BUILD step until `film_estimate_decided(rec, i, est)`, whatever the Modal room (D2); compares `est["figure_usd"] - own` with the Modal room and `figure_cu` with the title room in its text.

- [ ] **Step 1: Write the failing tests:**

```python
def test_film_wide_spec_binds_every_scene_and_checks_r11(self): ...   # an unapproved scene in "scenes" refuses (exit 2)
def test_scene_state_finds_its_shots_in_a_film_wide_job(self): ...    # imported film-wide stills job -> each scene at stills_pick
def test_orchestrate_builds_one_stills_job_per_film(self):
    steps = orchestrate.scan(ROOT_ALL_AT_STILLS_BUILD, CONFIG_DECIDED)
    builds = [s for s in steps if s.state == "stills_build" and s.argv]
    self.assertEqual([s.job_id for s in builds], ["thakurda-stills-f01"])
def test_waits_until_every_scene_is_ready_to_build(self): ...
def test_no_build_without_owner_decision_even_when_modal_fits(self):    # D2
    steps = orchestrate.scan(ROOT_CHEAP_FILM, CONFIG_UNDECIDED)
    self.assertFalse([s for s in steps if s.state in orchestrate.BUILD and s.argv])
    self.assertIn("film-estimate", next(s.text for s in steps if s.state == "cap"))
def test_estimate_jobs_equal_built_ids(self):   # D1: the figure prices exactly what orchestrate builds
    self.assertEqual(estimate_ids(ROOT), {s.job_id for s in built_steps(ROOT)} | chunk_and_session_ids(ROOT))
def test_film_ids_do_not_clash_with_per_scene_ids(self): ...           # thakurda-stills-f01s001 used -> f01 still free
```

- [ ] **Step 2: Run** `$EAV tests.test_film_jobs tests.test_orchestrate` → FAIL.
- [ ] **Step 3: Implement** the interfaces; per-scene jobs of older films keep working (their rows still carry `"scene"`).
- [ ] **Step 4: Run** `$EAV tests.test_film_jobs tests.test_orchestrate tests.test_colab_jobs tests.test_cli tests.test_chunks` → PASS.
- [ ] **Step 5: Commit** `"eav: film-wide stills and film_clips jobs (<slug>-<kind>-fNN), built once per film; episodic films build nothing before the owner's figure decision"`.

### Task 3: Automatic film-level fix jobs and the reserve guard

**Lane:** Audiovisual (`eav/orchestrate.py`; shared `eav/budget.py`). **Depends on:** Task 2, Task 5 (shot scores). **Gate:** no `-rN` is ever named by `orchestrate` without a matching `film_estimate/owner_decided` event.

**Files:**
- Modify: `eav/orchestrate.py` (new `_fix_steps`, stage order), `eav/budget.py` (new `reserve_used`)
- Test: `tests/test_fix_guard.py` (new)

**Interfaces:**
- Consumes: `shotscore.read_scores(root, film) -> dict[key, ShotScore]` (Task 5), `shotscore.fix_spec(...)` (Task 5).
- Produces:
  - `budget.reserve_used(ledger, title: str, film_ids: set[str]) -> {"cu": float, "usd": float, "modal_usd": float}`: settled CU of every fix-lineage job of the film, plus the reserved forecast of open ones; Modal rows by CU and US$.
  - `orchestrate.FIX_ROUNDS = {"stills": 2, "film_clips": 1}`.
  - `orchestrate._fix_steps(rec, root, config, i, ledger, rates) -> list[Step]`: one `job <kind> --film i --spec specs/fNN.<kind>-rN.json --job-id <slug>-<kind>-fNN-rN` step, only when: the lineage is `<slug>-<kind>-f<NN>-r<N>` with N within `FIX_ROUNDS`; the keys are shots with score < 75 or a certain gate fail that no free fix repairs (`shotscore` verdict `regenerate`); `film_estimate_decided` matches the current estimate; the job's forecast fits `reserve.cu − used.cu` and, when routed to Modal, `reserve.usd − used.modal_usd`.
  - When it does not fit: one owner `cap` step "reserve used" listing the remaining shots below 75 with scores; nothing is built, nothing split.
  - Order: lowest scores first; stills before Wan; every stills fix round finishes before `stills_pick`, and `stills_pick` before the first film_clips pass.
  - Legacy ids, per-scene ids, stills `-r3`, film_clips `-r2` and every `REFUSED_FLAGS` route still wait on the owner.

- [ ] **Step 1: Write the failing tests:** `test_fix_built_inside_reserve`, `test_guard_counts_open_forecast`, `test_guard_stops_at_reserve_with_owner_cap_step`, `test_fix_never_split` (a fix whose forecast needs two chunks over the reserve is refused whole), `test_no_fix_without_decision`, `test_stills_r3_and_clips_r2_wait_on_owner`, `test_fix_base_accepts_chunk_group` (base `thakurda-stills-f01` built as `-c1of4..-c4of4`: `cli._require_fix_base` passes for `-r1`), `test_lowest_scores_first`, `test_pick_waits_for_still_fix_rounds`, `test_sync_or_crop_loss_never_regenerates` (verdict `retime`/`reframe` builds no job).
- [ ] **Step 2: Run** `$EAV tests.test_fix_guard` → FAIL.
- [ ] **Step 3: Implement** the interfaces.
- [ ] **Step 4: Run** `$EAV tests.test_fix_guard tests.test_orchestrate tests.test_budget tests.test_modal_guards` → PASS.
- [ ] **Step 5: Commit** `"eav orchestrate: automatic film-level -rN fix jobs inside the recorded 25% reserve, with a guard that stops at the reserve"`.

---

## Phase 1B — Audiovisual lane: episodes, scores, assembly

### Task 4: `episodes --plan`, the cue list writer and the bundle pair

**Lane:** Audiovisual (`eav/episodes.py` new, `eav/film_bundle.py`; shared `eav/cli.py`; advisory print in `eav/shotplan.py`). **Depends on:** Task 0a.

**Files:**
- Create: `eav/episodes.py`; Test: `tests/test_episodes.py`
- Modify: `eav/cli.py` (parser + dispatch `episodes --plan|--score|--approve`; `_film_shots` calls the writer after assembly), `eav/film_bundle.py:63-84` (`build(..., episodes=None)`), `cmd_bundle_film` (`eav/cli.py:7874`), `eav/shotplan.py` (`check` prints E1/E3 measurements for an episode's first/last scene; never a refusal)

**Interfaces — Produces:**
- `episodes.TARGET_S = (180.0, 300.0)`, `episodes.HARD_S = (150.0, 360.0)`, `episodes.CENTER_S = 240.0`, `episodes.SCHEMA = "earnalism.audiovisual-film-episodes.v1"`.
- `episodes.partition(scenes: list[dict], head_s: float, tail_s: float) -> list[dict]`: `scenes` are `{"scene_id", "seconds", "act": int|None, "peak_ok": bool}` in order (seconds frame-aligned via `film.scene_frames`); returns `[{"n", "act", "scenes": [ids], "seconds"}]`. Dynamic programme over scene ends minimising Σ(len − 240)², forcing act boundaries, merging an act shorter than 150 s into its neighbour (crossing at most one heading), preferring ends on `peak_ok` scenes; episode 1 counts `head_s`, the last counts `tail_s` (D7). `ValueError` when no partition meets `HARD_S` (free to fix by re-scening).
- `episodes.plan_film(root, film: int) -> dict` reads scene timing and `film._is_heading`, writes `film/film-NN/episodes.plan.json` `{schema: "eav.episodes-plan/1", film, head_s, tail_s, episodes: [{n, act, scenes, seconds}], scenes: {sid: {"episode": n, "episode_end": bool}}}`.
- `episodes.cue_list(plan: dict, starts_s: list[float], duration_ms: int, unit_id: str, mp4_sha256: str, names: dict[int, str], acts: list[dict], recaps: dict[int, tuple[int,int]]) -> dict` in the contract shape; `episodes.validate(doc: dict) -> list[str]` returns rule codes, implementing all `x-rules`.
- `film --shots` (whole film) writes `film/film-NN/film.episodes.json` when `episodes.plan.json` exists, names from `film/film-NN/episode-names.json` (`{"1": "<phrase>", ...}`, written by root; placeholder `"Episode n"` refused at bundle time), recaps snapped to clause ends inside 10–15 s of the previous episode's last peak shot.
- `film_bundle.build(mp4, srt, unit_id, out, episodes: Path | None = None)` copies it as `film.episodes.json` and adds `"episodes": "film.episodes.json", "episodes_sha256": <hex>` to the unit row; `end_ms` of the last episode must equal the row's `duration_ms` (refuse otherwise).

- [ ] **Step 1: Write the failing tests:** `test_partition_selfish_giant_three_episodes` (13.4 min, no acts → 3), `test_partition_thakurda_two_acts_seven_episodes`, `test_short_act_merges_once`, `test_head_and_tail_count_on_film_timeline` (a 358 s last run plus 5 s credits and a 3 s END is re-partitioned), `test_infeasible_raises_value_error`, `test_cue_list_passes_every_contract_case` (loads `contracts/film-episodes.cases.json`; `validate` returns exactly each case's `rule`), `test_bundle_pair_and_hash`, `test_bundle_refuses_end_ms_not_duration`, `test_bundle_refuses_placeholder_names`, `test_plan_shots_prints_e1_e3_advice_never_refuses`.
- [ ] **Step 2: Run** `$EAV tests.test_episodes tests.test_film_bundle tests.test_shotplan` → FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `$EAV tests.test_episodes tests.test_film_bundle tests.test_shotplan tests.test_film` → PASS.
- [ ] **Step 5: Commit** `"eav episodes --plan: 3-5 minute episodes on scene ends (acts from headings), film.episodes.json in the contract shape and the bundle's episodes pair"`.

### Task 5: Shot score and the adherence review hand-off

**Lane:** Audiovisual (`eav/shotscore.py`, `eav/adherence.py` new; `eav/orchestrate.py`; shared `eav/cli.py`). **Depends on:** Task 2.

**Files:**
- Create: `eav/adherence.py`, `eav/shotscore.py`; Tests: `tests/test_adherence.py`, `tests/test_shotscore.py`
- Modify: `eav/orchestrate.py` (`ALLOWED` adds `"shot-score"`; new wait `adherence_review`; `ROOT = "root"` waiter), `eav/cli.py` (parser + dispatch `shot-score`)

**Interfaces — Produces:**
- `adherence.REQUEST_SCHEMA = "earnalism.audiovisual-review-request.v1"`, `adherence.REVIEW_SCHEMA = "earnalism.audiovisual-adherence-review.v1"`, `adherence.SHOTS_PER_SHEET = 6`, `adherence.SHEETS_PER_BATCH = 6`, `adherence.TILE_MIN_W = 640`.
- `adherence.write_requests(root, job_id: str, shots: list[dict]) -> list[Path]`: contact sheets (6 tiles ≥ 640 px wide, plan line printed beside each; a Wan take shows frames at 10/50/90 % and lists its motion contact sheet) and `quality/shots/review-request-<job>-<k>.json` per batch of ≤ 36 shots; each entry `{key, media_sha256, plan_line_sha256, plan_line: {subject, framing, layer, motion, bible_refs, fidelity}, sheet, tile}`.
- `adherence.read_review(root, job_id, k) -> dict | None`: the record `quality/shots/review-<job>-<k>.json`; per shot `{key, media_sha256, plan_line_sha256, adherence: "match"|"partial"|"contradicts", notes, period: "clean"|"review"|"anachronism", hands: "ok"|"review"|"defect"|null, hook: bool}` and `{reviewer: "claude-root-session", model, at}`. Entries whose hashes differ from the request are ignored (stale → re-requested).
- `adherence.pending(root, job_id) -> list[int]` (batches without a matching record).
- `shotscore.THRESHOLD = 75`, `shotscore.WEIGHTS = {"identity": 20, "period": 15, "anatomy": 15, "technical": 15, "sync": 15, "adherence": 20}`, `shotscore.SCHEMA = "earnalism.audiovisual-shot-score.v1"`.
- `shotscore.score_shot(inputs: dict) -> dict` → `{key, total, components: {name: {points, max, state}}, status: "pass"|"review"|"blocked"|"fail", verdict: "pass"|"retime"|"reframe"|"retouch"|"repair_anchor"|"regenerate"|"replan_or_owner"|"review", inputs_sha256: {...}}`, implementing design §7.2.1 exactly: not-applicable only for identity with empty `bible_refs`, motiongate on a still, enlargement on a take (total rescaled to 100); unmeasured → `review`; `not_run:identity` / `not_run:faces` → `blocked` (never `review`, never a paid redo); a take inherits its still's OWLv2 verdict and takes the lower of it and the review's period finding; no hands finding on a take → hands `review`.
- `shot-score --film N --scene <id>` writes `quality/shots/<scene>.json`; `--fix-spec --kind stills|film_clips --round N` writes `specs/fNN.<kind>-rN.json` holding only `regenerate` keys with a changed seed and the review notes appended to the prompt; `shotscore.read_scores(root, film)` and `shotscore.fix_spec(...)` are what Task 3 consumes. A shot whose media and plan line are unchanged reuses its review by sha256.
- `orchestrate`: after a stills, fix or film_clips job is imported and gated, `adherence_review` (waiting on `root`) until `adherence.pending` is empty; only then `shot-score` steps; the summary lists the request files for root. `--by`/`--approve` stay refused.

- [ ] **Step 1: Write the failing tests** (`test_shotscore.py`): `test_full_marks_is_100`, `test_identity_not_applicable_only_from_plan_bible_refs`, `test_no_face_found_scores_review_not_na` (builder B5), `test_identity_not_run_is_blocked_and_never_regenerated`, `test_unmeasured_component_is_review_not_pass`, `test_take_inherits_still_owl_and_takes_lower_period`, `test_take_without_hands_finding_is_review`, `test_sync_only_loss_verdict_retime`, `test_crop_only_loss_verdict_reframe`, `test_below_75_in_adherence_verdict_regenerate`, `test_review_reused_by_sha256`, `test_fix_spec_holds_only_regenerate_keys`. (`test_adherence.py`): `test_batches_of_36_and_sheets_of_6`, `test_tile_at_least_640_wide`, `test_stale_review_ignored`, `test_orchestrate_waits_on_root_until_review`.

```python
def test_identity_not_run_is_blocked_and_never_regenerated(self):
    s = shotscore.score_shot(inputs(identity={"state": "not_run:identity"}))
    self.assertEqual((s["status"], s["verdict"]), ("blocked", "repair_anchor"))
```

- [ ] **Step 2: Run** `$EAV tests.test_shotscore tests.test_adherence` → FAIL.
- [ ] **Step 3: Implement** with the existing gates as inputs only (`identitygate`, `facegate`, `motiongate`, stills `gate.json`, `film_quality` thresholds `SOFT_RATIO`, `DARK_LUMA`, `STILL_MAX_UPSCALE`, `CROP_MAX_LOSS`, `PAUSE_MIN_S`, `CUT_WINDOW_S`, `CUE_TOL_S`); no gate's threshold changes.
- [ ] **Step 4: Run** `$EAV tests.test_shotscore tests.test_adherence tests.test_orchestrate tests.test_identitygate tests.test_facegate tests.test_motiongate` → PASS.
- [ ] **Step 5: Commit** `"eav shot-score: 0-100 per shot from the existing gates and root's adherence review (contact sheets, review request and record, adherence_review wait)"`.

### Task 6: `film-score` on `film --shots` cuts

**Lane:** Audiovisual (`eav/film_quality.py`; shared `eav/cli.py`). **Depends on:** Task 2.

**Files:** Modify `eav/film_quality.py:284` (`score_film(..., mode="stills"|"shots", shots=None)`), `:71-72` freeze rule, `:581` delivery fps; `eav/cli.py:5946-6047` (`_film_shots` writes `film/film-NN/timing.json` and `film/film-NN/narration.wav`), `:1796-1813` (`_film_score_gate` lifts the `mode == "shots"` filter). Tests: `tests/test_film_quality.py`, `tests/test_film_score_cli.py`.

**Interfaces — Produces:** `score_film(film_mp4, timing_json, plan_scenes, stills_dir, mix_wav=None, narration_wav=None, srt=None, delivery="youtube", size=(1920,1080), mode="stills", shots=None)`; in `"shots"` mode: picture media from the cut's recorded `face_media`; delivery at `film.SHOT_FPS` 24; pacing by R1/R2 limits from `shotplan` (6/8/12 s) instead of 20 s / 2.5 s spans; duration rule `narration end + TITLE_S + CREDITS_S + END`; freeze events wholly inside a `motion: "static"` shot span are exempt (D6); sync and mix checks unchanged. `timing.json` is the film-timeline clause timing (offset `TITLE_S`); `narration.wav` joins `voice/<scene>.wav` with `film.join_scene_mixes` on the same frame-aligned starts. Gate stays `FILM_QUALITY_MIN = 80`.

- [ ] **Step 1: Failing tests:** `test_shots_mode_uses_24fps_delivery`, `test_shots_mode_pacing_uses_r1_r2`, `test_static_shot_freeze_exempt_but_glide_freeze_counts`, `test_intelligibility_measured_from_joined_narration`, `test_gate_now_scores_shots_cuts` (qc exits 2 on an unscored `--shots` film, 5 below 80, passes with `--accept-film-score <exact>`).
- [ ] **Step 2:** `$EAV tests.test_film_quality tests.test_film_score_cli` → FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4:** `$EAV tests.test_film_quality tests.test_film_score_cli tests.test_film tests.test_qc` → PASS.
- [ ] **Step 5: Commit** `"eav film-score covers film --shots cuts (timing.json and joined narration written at assembly; static shots exempt from freeze)"`.

### Task 7: `episodes --score`, `episodes --approve` and the title-level flow

**Lane:** Audiovisual (`eav/episodes.py`, `eav/orchestrate.py`; shared `eav/cli.py`). **Depends on:** Tasks 4, 5, 6.

**Interfaces — Produces:**
- `episodes.GATE = 80`; `episodes.score(plan, cut_meta, shot_scores, reviews, timing) -> dict` writes `quality/episodes-NN.json` with per episode `E1` (25: onset ≤ 2 s → 5, ≥ 2 shots in first 10 s → 10, opening shot `hook` → 10; episode 1 counted after the title card), `E2` (25: placement 15 full at 55–90 % of the episode, linear to 0 at 30 % and 100 %; strength 10: main-peak shot ≥ 85 → 10, 75–84 → 5), `E3` (30: last scene `episode_end` 10, its peak at 75–85 % 10, review "no shot after the peak resolves the turn" 10; last episode judged on the story's last line, credits, END), `E4` (20: full 180–300 s, linear to 0 at 150 s and 360 s). Never a `plan-shots` refusal.
- `episodes --approve --film N --by <owner> --quote "<words>" [--accept-episode-score <n>]` records `episodes/owner_approved` bound to `{mp4_sha256, episodes_sha256, shot_score_report_sha256, episode_score_sha256, spend: {figure, reserve, used}}`; refuses on any stale hash or a missing `film-score` ≥ 80 (or its recorded acceptance). `orchestrate` never runs it (`--by` refused).
- D4: for a film with an approved `episodes.plan.json`, `scene_state` after the scene cut's `qc` returns `scene_ready` (waiting on nobody); when every scene is `scene_ready`, `orchestrate` emits title steps in order: `film --film N --shots` (whole film), `qc`, `film-score`, `episodes --score`, then an owner wait `episodes_approve` with paths (mp4, `film.episodes.json`, score reports). `ALLOWED` adds `"episodes"`, `"film-score"`.

- [ ] **Step 1: Failing tests:** `test_e2_placement_curve_points`, `test_e3_peak_70_74_keeps_r3_scores_zero`, `test_e4_curve`, `test_last_episode_judged_on_ending`, `test_approve_binds_all_hashes_and_refuses_stale`, `test_orchestrate_never_approves`, `test_episodic_scene_needs_no_owner_scene_review`, `test_legacy_film_keeps_scene_review`, `test_title_steps_in_order`.
- [ ] **Step 2:** `$EAV tests.test_episodes tests.test_orchestrate` → FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4:** `$EAV tests.test_episodes tests.test_orchestrate tests.test_cli` → PASS.
- [ ] **Step 5: Commit** `"eav episodes --score and --approve: episode score E1-E4 and one owner approval per title bound to the film, cue list and score reports"`.

### Task 8: Narration digest in both bundles' evidence drafts

**Lane:** Audiovisual (shared `eav/cli.py` `cmd_bundle_film`, `eav/narration_bundle.py`). **Depends on:** Task 4.

**Interfaces — Produces:** both evidence drafts (`maison/audiovisual-clearance-evidence.draft.json`) carry `"narration": {"job_id": <id>, "takes_set_sha256": <hex>}` — for `bundle-audio --narration-only`, the approved job; for `bundle-film`, the job named by the film's scene-voice manifests (refuse if scenes name different jobs or digests).

- [ ] **Step 1: Failing tests** in `tests/test_narration_bundle.py` and `tests/test_film_bundle.py`: `test_audio_draft_names_narration_digest`, `test_film_draft_names_scene_voice_digest`, `test_film_draft_refuses_mixed_scene_voices`.
- [ ] **Step 2:** `$EAV tests.test_narration_bundle tests.test_film_bundle` → FAIL. **Step 3:** implement. **Step 4:** same → PASS.
- [ ] **Step 5: Commit** `"eav bundles: the narration job and takes digest in the audio and film evidence drafts (add-film checks they match)"`.

---

## Phase 1C — Media lane

### Task 10: `library/film_episodes.py`

**Lane:** Media. **Depends on:** Task 0a.

**Files:** Create `library/film_episodes.py`, `library/test_film_episodes.py`.

**Interfaces — Produces:**
- `class FilmEpisodesError(ValueError)` with `.rule` (one of the contract codes, or `"E-SHAPE"`).
- `read_film_episodes(raw: bytes, *, unit_id: str, mp4_sha256: str, duration_ms: int) -> dict` (modelled on `library/film_timing.py:39`): ≤ 1 048 576 bytes, UTF-8 JSON, exact keys, every `x-rules` rule; returns `{"acts": [...], "episodes": [...]}`.
- `episodes_for(video_asset) -> dict | None`: reads `revision.validation_evidence["media_assets"][str(asset.id)]` keys `episodes`, `acts`, `episodes_sha256`, `sha256`; returns `{"acts", "episodes"}` only when the entry's `sha256 == asset.sha256` and `duration_ms` matches and the stored list re-validates; else `None` (never raises to the view).

- [ ] **Step 1: Failing tests:** `test_every_contract_case` (each case → no error or `FilmEpisodesError` with `.rule == case["rule"]`), `test_wrong_mp4_sha_or_duration_refused`, `test_episodes_for_returns_none_on_sha_mismatch`, `test_episodes_for_returns_none_without_evidence`.
- [ ] **Step 2:** `$TEST library.test_film_episodes` → FAIL. **Step 3:** implement. **Step 4:** `$TEST library.test_film_episodes library.test_film_delivery` → PASS.
- [ ] **Step 5: Commit** `"library: film episode cue list validator and episodes_for (evidence only, no migration)"`.

### Task 11: `clone_revision` skip kinds

**Lane:** Media. **Depends on:** nothing.

**Interfaces — Produces:** `clone_revision(source_id, *, skip_kinds: tuple[str, ...] = ()) -> Revision` (`library/services.py:1168`): assets whose `kind` is in `skip_kinds` are not copied; `skip_kinds` may contain only `"video"` and `"video_captions"` (else `DomainError("invalid_skip_kinds", …, 400)`); default behaviour byte-identical.

- [ ] **Step 1: Failing tests** in `library/test_film_delivery.py`: `test_clone_skips_video_and_captions`, `test_clone_default_copies_everything`, `test_clone_refuses_other_skip_kinds`.
- [ ] **Step 2:** `$TEST library.test_film_delivery` → FAIL. **Step 3:** implement. **Step 4:** same plus `library.test_film_switch` → PASS.
- [ ] **Step 5: Commit** `"library: clone_revision can skip video and captions (for rollback-film); nothing is deleted"`.

---

## Phase 1D — Root operations

### Task 9: `read_film_bundle` episodes pair and the `add-film` phase

**Lane:** Root (`operations/`). **Depends on:** Tasks 0a, 10. (Task 8's evidence field is read here; until it lands, tests use fixture evidence.)

**Files:**
- Modify: `operations/management/commands/attach_audiovisual_film.py:76` (`EPISODE_KEYS = {"episodes", "episodes_sha256"}`), `:141-222` (`read_film_bundle`), `:236-396` (new `add_film`), `operations/management/commands/attach_audiovisual_audio.py:517` (phase choices add `"add-film"`, `"rollback-film"`), `:632-760` (shared carry helper; fix of the `stage-preview` gap), `:912-940` (`record_clearance(..., carried=None)`)
- Test: `operations/test_add_film.py` (new), `operations/test_audiovisual_commands.py`

**Interfaces — Produces:**
- `read_film_bundle`: the optional `episodes`/`episodes_sha256` pair (together or neither); sha256 checked; parsed with `library.film_episodes.read_film_episodes` against the **measured** mp4 sha and duration before any upload; folded into `bundle_sha256` only when present (older bundles keep their hash); unit item gains `"episodes": {"sha256", "parsed"}` or `None`.
- `stage` and `add-film` store `media_assets[<video id>]` keys `episodes`, `acts`, `episodes_sha256` next to `timing_sha256`.
- `attach_audiovisual_film add-film <slug> --publisher <public_id> --bundle <dir> --evidence <docs/evidence/...json>`: validates design §7.8 items 1–4 **before any clone, upload or write** (live offers audio with `audiovisual_audio` evidence, no `video`/`video_captions`, `access_policy.video == "deny"`, public-domain clearance; every `audio_chapter` passes `prepared_audio` with `media_assets`, `offline_piece_manifests` and every measured map bound to its sha and the live text hash; live clearance covers `audio`; preview evidence complete when a sample is live; bundle as `stage` reads it; film evidence `formats` ⊇ {reader, video}; `evidence["narration"]` equals the live audio clearance evidence's `narration`). A live film → refuse naming the replace step.
- `carry_audio(live, draft) -> dict` (one helper used by `add-film`, `rollback-film` and `stage-preview`): `audiovisual_audio` marker, re-keyed `media_assets`, fresh `offline_piece_manifests` (`storage.prepare_audio_pieces`), **every** measured map (paragraph and sentence) with `chapters`, re-anchored and checked with `validated_segments`, and the sample with its `audio_preview` evidence.
- `record_clearance(actor, live, current, evidence_ref, now, carried: dict | None = None)`: `carried` `{format: evidence_ref}` taken from the live clearance's `format_evidence` (audio) is accepted alongside this run's formats.
- Pre-offer check: draft `audio_chapter` sha set == live set; each carried map's segments equal the live map's under the anchor translation; `prepared_audio` passes on every copy; `access_policy.audio` unchanged — any difference refuses and leaves the draft.
- `publish` unchanged: the browser report must cover `audio_playback`, `video_playback` (and `audio_preview` when carried).

- [ ] **Step 1: Failing tests** (`operations/test_add_film.py`, fake storage as the existing command tests use):

```python
def test_add_film_leaves_live_revision_byte_identical(self):
    before = snapshot(self.live)                     # rows, maps, validation_evidence, rights, access_policy
    call_command("attach_audiovisual_film", "add-film", self.slug, **ARGS)
    self.assertEqual(snapshot(Revision.objects.get(pk=self.live.pk)), before)
def test_draft_audio_equals_live_audio(self): ...    # same sha set, maps equal under anchor translation, chapters kept
def test_refuses_when_a_film_is_live_and_names_replace_step(self): ...
def test_refuses_incomplete_live_audio_before_any_write(self): ...   # missing sentence map / offline manifest / prepared flag
def test_refuses_other_narration_digest(self): ...
def test_refuses_episodes_with_wrong_mp4_sha_or_duration(self): ...
def test_bundle_without_episodes_keeps_old_bundle_sha(self): ...
def test_episodes_stored_in_media_assets_evidence(self): ...
def test_clearance_format_evidence_carries_audio(self): ...
def test_stage_preview_carries_every_map_with_chapters(self): ...  # the gap at attach_audiovisual_audio.py:654,740-741
def test_publish_requires_audio_and_video_checks(self): ...
```

- [ ] **Step 2:** `$TEST operations.test_add_film operations.test_audiovisual_commands` → FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4:** `$TEST operations.test_add_film operations.test_audiovisual_commands library.test_film_delivery library.test_audio_preview` → PASS.
- [ ] **Step 5: Commit** `"operations: attach_audiovisual_film add-film (film onto a live audio revision, audio carried byte-for-byte), episodes pair in the film bundle, stage-preview carries every timing map"`.

### Task 12: `rollback-film`

**Lane:** Root. **Depends on:** Tasks 9, 11.

**Interfaces — Produces:** `attach_audiovisual_film rollback-film <slug> --publisher <public_id> --evidence <reader+audio clearance json>`: refuses unless the live revision carries a film and audio; clones with `skip_kinds=("video","video_captions")`; `carry_audio`; `access_policy.video = "deny"`; reader and audio clearance; leaves a draft for `publish` with a report covering `audio_playback` (and `audio_preview` when carried). The film revision is retired by publish, never deleted; its R2 objects stay.

- [ ] **Step 1: Failing tests** in `operations/test_add_film.py`: `test_rollback_draft_has_no_film_and_same_audio`, `test_rollback_refuses_without_live_film`, `test_rollback_then_add_film_again_with_same_bundle`.
- [ ] **Step 2:** `$TEST operations.test_add_film` → FAIL. **Step 3:** implement. **Step 4:** same → PASS.
- [ ] **Step 5: Commit** `"operations: attach_audiovisual_film rollback-film (reader and audio revision without the film; nothing deleted)"`.

### Task 13: Integration and accessibility acceptance

**Lane:** Root (`integration_tests/`, `e2e/`). **Depends on:** Tasks 9, 12, 16.

**Files:** Modify `integration_tests/test_film_playback.py`, `e2e/production/accessibility.spec.mjs`.

- [ ] **Step 1: Failing tests** (PostgreSQL, own `MAISON_TEST_DB_NAME`, fixture film with a 3-episode cue list, test media only — fixtures never become release media):
  - `test_add_film_then_publish_plays_both_media`: a live reader+audio edition; `add-film`; live rows/maps/evidence byte-identical; publish with a report; Audio only follows the same sentences; film plays with captions, rail and countdown; Film↔Audio handover lands at the mapped place; grant renewal resumes.
  - `test_rollback_film_round_trip`.
  - `test_countdown_and_cancel_by_keyboard` (Tab to Cancel, Enter → paused at exactly the next `start_ms`; progress saved there).
  - `test_save_data_start_fetches_no_film_bytes_and_stops_at_marker`.
  - `test_recap_only_after_gap_and_progress_untouched_inside_it` (seed `updated_at` 13 h old in episode 2).
  - `test_end_card_read_only_while_free_access_on`.
  - `accessibility.spec.mjs`: axe clean with the countdown, recap and end card visible; overlays reachable by Tab; reduced motion has no animation.
- [ ] **Step 2:** `$BUILD && $BROWSER` → FAIL. **Step 3:** fixtures and assertions as needed (no product code here). **Step 4:** `$BUILD && $BROWSER` → PASS; `$TEST operations.test_add_film integration_tests.test_read_listen` → PASS.
- [ ] **Step 5: Commit** `"Integration: add-film and rollback round trip, episode rail/countdown/recap/end card and Save-Data acceptance on PostgreSQL"`.

---

## Phase 1E — Frontend lane

### Task 14: Boot data and strings

**Lane:** Frontend (`web/views.py`, `web/i18n.py`, `web/test_video_film.py`). **Depends on:** Tasks 0a, 10.

**Interfaces — Produces:**
- `_film_bootstrap` (`web/views.py:1146`): each chapter dict gains `"episodes"` and `"acts"` from `library.film_episodes.episodes_for(asset)` (both `None` when absent).
- `play()` bootstrap gains `"checkout_on": bool` = not `FREE_ACCESS_ENABLED` and the Pass can sell for this member, computed by the logic that already decides the Pass panel (no new rule).
- `web/i18n.py` keys (English, second slot repeats English): `episode` "Episode", `next_episode_in` "Next episode in {s} s", `cancel_autoplay` "Cancel", `previously` "Previously", `skip_recap` "Skip recap", `watched` "Watched", `read_the_story` "Read the story", `hear_full_narration` "Hear the full narration", `play_episode` "Play".
- Progress GET already returns `updated_at` (OpenAPI unchanged).

- [ ] **Step 1: Failing tests** in `web/test_video_film.py`: update the exact-key test (`:54`) to `{'asset_id','unit_id','duration_ms','title','provider','sha256','captions_url','episodes','acts'}`; `test_episodes_in_boot_from_evidence`; `test_episodes_null_when_evidence_sha_mismatch`; `test_checkout_on_false_under_free_access`.
- [ ] **Step 2:** `$TEST web.test_video_film` → FAIL. **Step 3:** implement. **Step 4:** `$TEST web.test_video_film web.test_play_story web.test_video` → PASS.
- [ ] **Step 5: Commit** `"Play story boot: episode cue list and acts per film part, checkout flag, episode strings"`.

### Task 15: Pure episode rules

**Lane:** Frontend (`client/episodes.ts`, `client/episodes.test.ts`; register in `client/state.test.ts` next to `import "./story-state.test.ts";` — do not touch `client/test.mjs`). **Depends on:** Task 0a.

**Interfaces — Produces** (`client/episodes.ts`):
- `type Episode = {n:number; act:number|null; title:string; start_ms:number; end_ms:number; recap:{start_ms:number;end_ms:number}|null}`
- `episodeAt(eps: Episode[], position_ms: number): Episode`
- `countdown(eps, prev_ms: number, now_ms: number, seeking: boolean): {show: boolean; seconds: number; next: Episode|null}` — shows only on continuous playback into `[marker − 5000, marker)`; a seek clears it.
- `markerAction(s: {lowData: boolean; cancelled: boolean; crossed: Episode|null}): "continue"|"pause_and_offer"|"pause_at_marker"` — low data → `pause_and_offer`; Cancel → `pause_at_marker`; else `continue` (no new `play()`).
- `recapPlan(s: {eps; saved_ms: number; updated_at: string|null; now: number; handover: boolean; lowData: boolean}): {from_ms:number; to_ms:number; resume_ms:number}|null` — only when `updated_at` is more than 12 h old, saved place in episode ≥ 2, not handover, not low data, recap non-null.
- `endCardActions(s: {audioReady: boolean; checkoutOn: boolean; entitledAudio: boolean}): Array<"read"|"hear_handover"|"hear_pass">`.
- `watched(eps, position_ms): Set<number>`.

- [ ] **Step 1: Failing tests** (`client/episodes.test.ts`): `countdown_shows_in_last_5s`, `countdown_clears_on_seek`, `cancel_targets_only_the_next_marker`, `low_data_pauses_and_offers_at_every_marker`, `recap_plan_needs_12h_gap`, `recap_plan_never_on_episode_1`, `recap_plan_never_after_handover`, `recap_plan_null_recap_skips`, `recap_plan_updated_at_null_skips`, `end_card_read_only_until_checkout_on`, `end_card_handover_when_entitled`, `episode_at_exact_marker_is_next_episode`.
- [ ] **Step 2:** `$CLIENT` → FAIL. **Step 3:** implement. **Step 4:** `$CLIENT` → PASS.
- [ ] **Step 5: Commit** `"Client: pure episode rules (rail position, countdown, marker action, recap plan, end card) with tests"`.

### Task 16: Rail, countdown, recap, end card in the film player

**Lane:** Frontend (`client/video.tsx`, `client/story.tsx`, `static/maison/app.css`). **Depends on:** Tasks 14, 15.

**Interfaces — Consumes:** Task 14 boot keys, Task 15 functions. **Produces:** DOM the Task 13 tests drive: `.episode-rail` `<ol>` of `<button>` named "Episode n · <title> · m:ss" (`aria-current="true"` on the current, "Watched" before it, act headings `lang` from the edition), `.episode-countdown` with a Cancel `<button>`, `.episode-recap` with "Previously" and a Skip recap `<button>`, `.episode-endcard` with the actions.

- [ ] **Step 1: Failing check:** `integration_tests/` is root's; send root the DOM contract above so Task 13 asserts it. In the frontend lane, add `client/episodes.test.ts` cases `rail_label_has_number_title_length` and `rail_label_keeps_full_bengali_title` for the exported `railLabel(ep: Episode, locale: string): string` helper, and run `$CLIENT` → FAIL.
- [ ] **Step 2: Implement:**
  - Rail replaces the part list (`video.tsx:203`) when the part has `episodes`; choosing seeks the same `<video>` (`currentTime = start_ms/1000`) and calls `save()`.
  - Countdown text changes visually; the live region (`video.tsx:199`) announces once; at the marker "Episode n · <title>" shows 4 s and is announced. Cancel pauses at exactly `start_ms` and saves.
  - Low data (`boot.low_data` or `navigator.connection.saveData` at that marker): pause at the marker and offer "Episode n · <title> · Play".
  - Recap: `point()` (`video.tsx:50`) returns the saved place while recapping; Skip recap seeks to the saved place.
  - End card on `ended` (`video.tsx:150`): "Read the story" → `reader_url`; "Hear the full narration" per `endCardActions` (handover to Audio only at the part start through the existing switch, or `pass_url`).
  - Overlays top-left in the safe area, never over captions; 4.5:1 with the caption halo; `prefers-reduced-motion` removes the ring and fades; focus is never moved or trapped; nothing renders in native fullscreen/PiP and the rail returns on exit. No AI text on any overlay.
  - `Progress` type gains `updated_at: string|null`.
- [ ] **Step 3:** `$CLIENT && $BUILD` → PASS, then `$BROWSER` → the existing film cases still PASS (the new episode cases arrive with Task 13).
- [ ] **Step 4: Commit** `"Play story film: episode rail, cancellable next-episode countdown, recap after a gap, end card; low data stops at every marker"`.

---

## Phase 1F — Skill lane

### Task 17: SKILL.md and film recipe

**Lane:** Skill. **Depends on:** Tasks 1–7 merged (names final).

**Files:** `skills/earnalism-audiovisual/SKILL.md` (`:47` stage order as design §7.7; `:56` "series past 40 min" → episodes for every title; `:147` a film-level `-rN` inside a recorded reserve is built by `orchestrate`, every other fix id still needs the owner; `:154` film-score covers `--shots`), `references/film-recipe.md` (§1 `:24-25`, §3 `episode_end`, §5 `:227` 2 takes first pass + 1 from reserve, §9 `timing.json` and `film.episodes.json`, §10 shot/episode scores, review hand-off, automatic fixes inside the reserve, §14 `--shots`).

- [ ] **Step 1:** Edit; then `$MIRROR`.
- [ ] **Step 2:** `$EAV tests.test_skill_files` → PASS; `diff -r skills/earnalism-audiovisual .agents/skills/earnalism-audiovisual -x __pycache__` → no output.
- [ ] **Step 3: Commit** `"Skill: episodic films stage order, film-level fixes inside the reserve, film-score on --shots, 2 takes per Wan shot"`.

---

## Phase 2 — Pilot title, then the owner

**Pilot title:** the first title whose ElevenLabs narration is owner-approved (approval v2) **and** live as Audio only, in narration order. If both are ready, **The Selfish Giant** (3 episodes, English; existing picked stills may be adopted at 0 CU where an approved shot plan matches); otherwise **ঠাকুর্দ্দা** (2 acts, about 7 episodes, character voices).

### Task 18: Pilot preflight (Root; read-only, 0 CU)

**Depends on:** Tasks 0–17 merged on the integration line.

- [ ] **Step 1:** Confirm, and record in `docs/OWNER_TASKS.md`: narration plan Tasks 3–4 merged (D5); the title's ElevenLabs approval v2 exists and its Audio only is live (narration plan Task 9 Step 17); Tasks 1–3 merged (batched shape and guard); `$EAV` full suite and `$TEST operations library web integration_tests` pass on the integration line.
- [ ] **Step 2:** `EAVCLI status --root production/audiovisual/<slug>` shows no open GPU job and no build pending; ledger pulled.
- [ ] **Step 3: Commit** `"<title>: episodic film pilot preflight recorded"`.

### Task 19: Pilot plan and figure (Audiovisual runs eav; 0 CU) → **Owner checkpoint: figure**

**Depends on:** Task 18.

- [ ] **Step 1:** `EAVCLI scene-voice <job> --root R --film 1`; `scene-timing` for every scene (orchestrate does both).
- [ ] **Step 2:** `EAVCLI episodes --plan --root R --film 1` → `film/film-01/episodes.plan.json`; root checks counts against design §7.1.
- [ ] **Step 3:** paper edits and `plan-shots` with an independent reviewer per scene (prints E1/E3 advice); `lookbook-check`; `adopt` only where an approved plan matches.
- [ ] **Step 4:** `EAVCLI film-estimate --root R --film 1 --rates production/audiovisual/rates.json` → the figure (first pass + reserve, Modal/Colab split, title and month CU checks). Root sends the owner the exact line.
- [ ] **Step 5 (owner):** only on the owner's stated words: `film-estimate … --record --by <owner> --quote "<words>"`. Commit `"<title>: owner decision on the episodic film figure (US$x / y CU incl. 25% reserve)"`.

### Task 20: Pilot production (**paid**: inside the recorded figure)

**Depends on:** Task 19 Step 5. Modal only through `modal-jobs`; Colab through the owner's batch prompt; ledger pulled before and pushed after every `orchestrate --run`.

- [ ] **Step 1:** `orchestrate --run` builds `<slug>-stills-f01` (1 candidate); import; gates.
- [ ] **Step 2 (Root):** review each `quality/shots/review-request-*.json` batch (≤ 36 shots), write `review-*.json`, commit `"<title>: adherence review batch <job>-<k>"`, tell the lane.
- [ ] **Step 3:** `shot-score`; automatic still `-r1`/`-r2` inside the reserve; Steps 2–3 repeat until no `regenerate` remains or the guard stops.
- [ ] **Step 4 (owner):** `pick` with scores beside each shot.
- [ ] **Step 5:** `<slug>-film-clips-f01` (2 takes per Wan shot + depth maps); review; `shot-score`; at most one takes fix inside the reserve.
- [ ] **Step 6:** music (VCSL at US$0 unless ACE-Step fits the cap) and `cue` per scene; per-scene cut and `qc` → `scene_ready`.
- [ ] **Step 7:** Commit evidence after each stage: `"<title>: episodic film <stage> (spend US$a Modal, b CU Colab; reserve used c of d CU)"`.

### Task 21: Pilot assembly, owner review and add-film → **Owner checkpoint: pilot**

**Depends on:** Task 20.

- [ ] **Step 1:** Root proposes episode names (book's words, first half of each episode, ≤ 40 characters, edition language) in `film/film-01/episode-names.json`.
- [ ] **Step 2:** `film --film 1 --shots` → `qc` → `film-score` ≥ 80 → `episodes --score` ≥ 80; measure MB per minute against the 1 GiB limit and record it.
- [ ] **Step 3:** `bundle-film`; root stages with `add-film` on staging; browser report on the staff draft (`?mode=film`).
- [ ] **Step 4 (owner):** reviews the episodes as played, names, shot and episode score reports, spend vs figure and reserve; on his words: `episodes --approve --film 1 --by <owner> --quote "<words>"`; score-weight calibration recorded (`calibrate --record` on owner-labelled shots).
- [ ] **Step 5 (owner):** video clearance approved and the instruction to publish; `attach_audiovisual_film publish <slug> --browser-report …`; live checks (asset ready, presigned 206, sha match, rail and countdown on `/en/play/<edition>/`).
- [ ] **Step 6: Commit** `"<title>: episodic film approved by the owner and live on Play story (add-film)"`. **No other title starts paid stages before this commit.** After it, root lifts the 29 Nov pause note for films in `docs/COORDINATION.md`.

## Phase 3 — Roll-out

### Task 22 (template, once per title, in narration order; বিচারক excluded until the replace step exists)

**Depends on:** Task 21; the title's ElevenLabs Audio only live.

- [ ] **Step 1:** Task 18 checks for the title (no open jobs, narration approval v2, audio live, ledger pulled; caps from `title-caps.json`: 60, or 65 samapti, 85 megh-o-roudra; Modal 6, or 7 atithi/samapti/megh-o-roudra).
- [ ] **Step 2:** Task 19 Steps 1–4; **owner `--record`** on the figure (Step 5). If the figure is over the title CU cap, stop: owner decision.
- [ ] **Step 3:** Task 20 Steps 1–7 (paid inside the figure; reserve guard).
- [ ] **Step 4:** Task 21 Steps 1–5 (names → owner approval → clearance → add-film publish on instruction).
- [ ] **Step 5: Commit** `"<title>: episodic film live on Play story"`.

---

## Open items for the owner (only these remain)

1. **Vertical trailer reels (Phase 4):** approve in principle the 1–2 reels per title for Shorts and Reels, each needing a per-title clearance outside Earnalism and a vertical budget within the caps.
2. **The replace step for বিচারক:** when root should write its design (replacing a live film and its live narration with the ElevenLabs version). Root suggests after the pilot is live.
3. **A paid-motion pilot (Kling, Veo or Luma, about US$21+ per title):** root recommends no for now; if ever, a one-episode pilot under a budget the owner sets.

(Conditional, not asked now: if the pilot's MB per minute shows a long title would exceed the 1 GiB film limit, root brings an encode-setting or limit change to the owner.)
