# ElevenLabs narration for the 16 live titles: implementation and production plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task by task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Every live title gets one ElevenLabs narration, heard and approved in full by the owner, and goes on Play story (Audio only, then Film | Audio only) with its score, spoken title, author and closing. The same takes feed the films. All of this fits within the Creator plan's monthly credits.

**Design:** `docs/superpowers/specs/2026-11-30-elevenlabs-narration-design.md` (sections §1–§13 are cited below).

**Architecture:**
1. `eav split-takes` writes the take scripts.
2. The root session generates them through the ElevenLabs connector, under a reserve/settle credit ledger.
3. `eav import-take --manifest` imports a multi-voice job (take manifest v2).
4. `eav score` gates it (engine-aware).
5. The owner listens in full.
6. `bundle-audio --narration-only` builds the audiobook with score and frames.
7. Clearance evidence goes to the Monday page.
8. `attach_audiovisual_audio` runs stage, then a browser report, then publish.
9. `eav scene-voice` cuts the film voices from the same takes.

**Tech stack:** Python 3.13 stdlib + numpy + ffmpeg (eav), the ElevenLabs connector (`creative_generate_speech`, `creative_get_flow_run_status`, `creative_list_voices`, `creative_get_model_schema`, `account_get_usage`), Django 5.2, PostgreSQL replica, Playwright Chromium, Render one-off jobs, private R2.

## Owner decisions (binding, quoted)

- 30 Nov 2026, `docs/OWNER_TASKS.md:65`: "I approve the below voices for playback voiceover as the owner of Earnalism: 1. bicharak-elevenlabs-v4-passages-1-4 2. selfish-giant-elevenlabs-v4-passages-1-3 but with a little more tempo. Basically, the ElevenLabs voices seem to be much more premium and natural. As audio and video are the primary component for our revenue making, my decision would be to go with these two voices."
  - Bengali: "Subhajit – Grounded Bengali Storyteller", `j5PhP1QJv2DvlhRv3mEv`, `eleven_v3`.
  - English: "Sakshi – Warm Bedtime Storyteller", `XdbTvfQSkW1sgZYKdZdF`, `eleven_v3`, "with a slightly faster pace".
  - "This supersedes the Parler narration as the playback voice, and the films' "C: Cinematic + Parler" choice for the narration engine."
- 30 Nov 2026, `docs/OWNER_TASKS.md:71-73`:
  - **"Withdraw them"**: "the 7 Parler narration-only Listen items on the Monday page are withdrawn and not published. Each story gets ElevenLabs narration and comes to the owner once."
  - **"Monthly allowance only"**: "narrate within the plan's monthly credits, then continue after the reset. No overage."
  - **"Subhajit plus character voices"**: "Subhajit narrates, and dialogue uses other ElevenLabs Bengali voices, auditioned for the owner first."
- 30 Nov 2026, `docs/OWNER_TASKS.md:74`: "ElevenLabs Creator plan, 363,000 credits a month, 41,401 used on 30 Nov, resets about 23 Dec. বিচারক used 14,956 credits for 21 minutes."
- 30 Nov 2026, `docs/OWNER_TASKS.md:64`, **One "Play story" button**: "Film when the title has an approved film, Audio only otherwise or on low-data/screen-off."
- 29 Nov 2026, `docs/OWNER_TASKS.md:51`, **Films for every live Read/Listen title**: "Live titles first", "Ask per title".
- 29 Nov 2026, `docs/OWNER_TASKS.md:55`, **Later music**: "Add replace later — ship narration-only now, then design a safe way to swap in a music version later, for your approval then."
- Earlier owner wish ("full audiobook"): dramatic, emotion-rich narration, a theme-matched background score and instrumental music, punctuation-aware pauses, natural breathing.

## Global Constraints

- **Binding documents:**
  - `AGENTS.md`: approved design binding; adults only; six active regions IN, US, GB, SG, PH, TH; Modal US$42.50/month, US$6/title.
  - `docs/BOOK_PUBLICATION_POLICY.md`.
  - `skills/earnalism-audiovisual/SKILL.md`: gates and non-negotiables; `:182-184`, ElevenLabs as the only credit-spending connector.
  - The design spec above.
- **ElevenLabs is called only by the root (integration) session**, through the connector. Lanes never generate (`docs/COORDINATION.md` on `origin/claude/great-gates-tpoz8n`: "ElevenLabs. Only the integration line, for narration.").
  - Every generation has `generations_count: 1`. A call is never repeated to "retry". An unknown status is polled with `creative_get_flow_run_status` until it resolves.
- **Credits:**
  - Within the monthly allowance, no overage, never below a **15,000-credit floor**.
  - Every generation is reserved in `production/audiovisual/elevenlabs-ledger.json` before it runs and settled after it, with `account_get_usage` read before and after each batch.
  - A key (model, voice, settings, exact script) is generated once. A redo needs a recorded voicecheck failure or an owner note, and is capped at round 3.
- **Words are the book's, exactly.** Tags are delivery only, at most one per sentence (`references/earnalism-voice.md:16-20`, `:479-487`).
- **No line ships unheard:** the owner hears every title in full before its approval. An approval binds the full `takes_set_sha256`, and any take change voids it.
- **No other spend:** no Modal or Colab spend unless a task names it and it stays within the Modal caps. VCSL scores run on local CPU at US$0. No new service or provider.
- **Lane ownership:**
  - Root (this session): `operations/`, `docs/`, `production/`, `skills/` docs and references, the connector, the ledger, all commits.
  - Audiovisual lane: the eav core files **`skills/earnalism-audiovisual/software/eav/cli.py`, `budget.py`, `colab_jobs.py`, `importer.py`**, plus `quality.py`, `take.py`, `passages.py` and `narration_bundle.py`. **These are shared: the lane implements, root reviews and commits.** Agreed rule from 29 Nov: each `cli.py` diff is parser flags plus a dispatch line, and the logic lives in its own module. This plan touches neither `budget.py` nor `importer.py` (the ledger is a new module, `eav/eleven.py`). It touches `colab_jobs.py` only if Task 3 enables the Whisper words cell.
  - Frontend (`client/`, `web/`, `templates/`, `static/`), backend (`accounts/`, `reader/`, `core/`) and media/commerce (`library/`, `billing/`, `learning/`): **not edited.** Play story already reads published audio.
- **Mirror rule:** `skills/earnalism-audiovisual/` and `.agents/skills/earnalism-audiovisual/` stay byte-identical. Sync with `rsync -a --exclude __pycache__ skills/earnalism-audiovisual/ .agents/skills/earnalism-audiovisual/`.
- **Commands:**
  - `$EAV <modules>` = `(cd skills/earnalism-audiovisual/software && python3 -m unittest <modules>)`.
  - `EAVCLI` = `(cd skills/earnalism-audiovisual/software && python3 -m eav.cli …)`.
  - `$TEST <labels>` = `MAISON_ENV=test MAISON_TEST_DB_NAME=maison_test_eleven_<task> DATABASE_URL='postgres://maison@127.0.0.1:55433/maison?sslmode=disable' .venv/bin/python manage.py test <labels> --noinput`.
- **Disk:**
  - Takes are about 1 MB per minute (MP3 as downloaded), so the 15 titles come to about 0.6 GB.
  - Unit WAVs at 44.1 kHz mono are about 5 MB per minute, about 3 GB. They are freed after archiving, as for বিচারক (`takes/narration-elevenlabs-0bca7520-takes.archive.json`).
  - Check `df -h /home/user` before each title, and stop under 5 GB free.
- **Commits:** root only, on this branch. Every message ends with the session's attribution lines.

## Title order and credits (design §3)

The estimate is ⌈source characters × 1.12⌉ + 60, measured at 1.000 credit per billed character (বিচারক: 14,956 characters = 14,956 credits; Selfish Giant: 9,550 = 9,550). The reserve is 10%.

| # | Title (slug) | Source chars | Est. | +Reserve | Cumulative | Cycle |
|---|---|---:|---:|---:|---:|---|
| 1 | The Selfish Giant (`the-selfish-giant`) | 8,532 | 9,616 | 962 | 10,578 | now |
| 2 | ঠাকুর্দ্দা (`thakurda`) **first Bengali** | 17,889 | 20,096 | 2,010 | 32,684 | now |
| 3 | শাস্তি (`shasti`) | 18,558 | 20,845 | 2,085 | 55,614 | now |
| 4 | দিদি (`didi`) | 19,180 | 21,542 | 2,155 | 79,311 | now |
| 5 | মানভঞ্জন (`manbhanjan`) | 19,182 | 21,544 | 2,155 | 103,010 | now |
| 6 | আপদ (`apad`) | 19,998 | 22,458 | 2,246 | 127,714 | now |
| 7 | ক্ষুধিত পাষাণ (`kshudhita-pashan`) | 24,601 | 27,614 | 2,762 | 158,090 | now |
| 8 | নিশীথে (`nishithe`) | 22,274 | 25,007 | 2,501 | 185,598 | now |
| 9 | মধ্যবর্ত্তিনী (`madhyabartini`) | 22,670 | 25,451 | 2,546 | 213,595 | now |
| 10 | প্রায়শ্চিত্ত (`prayashchitta`) | 24,629 | 27,645 | 2,765 | 244,005 | now |
| 11 | সমাপ্তি (`samapti`) | 36,181 | 40,583 | 4,059 | 288,647 | now |
| 12 | প্রতিহিংসা (`pratihingsa`) | 26,230 | 29,438 | 2,944 | 32,382 | after ≈23 Dec |
| 13 | অতিথি (`atithi`) | 32,971 | 36,988 | 3,699 | 73,069 | after reset |
| 14 | The Hungry Stone (`kshudhita-pashan-en`) | 28,590 | 32,081 | 3,209 | 108,359 | after reset |
| 15 | মেঘ ও রৌদ্র (`megh-o-roudra`) | 48,886 | 54,813 | 5,482 | 168,654 | after reset |
| 16 | বিচারক (`bicharak`) | 13,581 | 0 (reuse `0bca7520`) | – | – | after the replace step |

**This cycle:**
- 321,599 credits are available.
- Minus the auditions (about 1,900), that is 319,699.
- Minus titles 1–11 (288,647), that is 31,052, which keeps the 15,000 floor with 16,052 to spare.
- প্রতিহিংসা moves up only if the measured remainder after সমাপ্তি is at least 32,382 + 15,000.

**Next cycle:** 168,654 of 363,000.

**How the order was chosen:**
- Cheapest first, with prominence as the tie-breaker. There is no per-title traffic data in the checkout.
- ক্ষুধিত পাষাণ and সমাপ্তি moved forward as filmed classics.
- The Selfish Giant pilots the tempo, and ঠাকুর্দ্দা pilots the character voices.

## What exists today (facts the tasks rely on)

- **The বিচারক ElevenLabs job is complete:** `production/audiovisual/bicharak/jobs/narration-elevenlabs-0bca7520/take-manifest.json` has 19 scene takes, 108 units, 1,279.4 s, `eleven_v3`, Subhajit, 14,956 credits, and no estimated boundaries. The MP3s are in `takes/`. There is no v4 passage job on either line.
- **The Selfish Giant job is complete:** `narration-elevenlabs-db5b38b5` exists only on `origin/claude/great-gates-tpoz8n`. It has 15 takes, 893 s, Sakshi, 9,550 credits.
- **How both were generated:** by the root session through the connector on 24 Nov, one call per scene, whole tagged scene script, default settings. Session ids are in `production/audiovisual/<slug>/takes/sessions.json`. Commits: `e73665e` (scripts), `32f2998` (import).
- **An imported take cannot be scored today:**
  - `_job_units` reads only `inputs.zip` (`eav/cli.py:653-668`).
  - So `_expressive` is False (`:1250`), `_quality_state` returns None (`:1320`), and `_score_job` stops.
  - Parler-only thresholds would misfire on ElevenLabs takes: `quality.py:44`, `:179-180` (the 29 s cap), and `:50-53` (DROPOUT_S, LEAD_S, TRAIL_S).
- **What `import-take` does with `eleven_v3`** (`cli.py:3513`):
  - One voice id (`:3582`). It never retimes (`:3534`).
  - It has no tempo field. The per-passage route is v4-only (`:3704`).
- **`scene-voice`** (#91, branch `cli.py` `cmd_scene_voice`, gate `_approved_take_set` and `_owner_approval`): an existing `maison/narration-only-approval.json` naming another job blocks every new job of that title.
- **`bundle-audio`:**
  - `--profile audiobook` (default) needs `--frame-dir` (`cli.py:310` `FRAME_UNITS`, `:9484-9488`). It masters at −18 LUFS ±1, ≤ −2 dBTP, LRA 4–8, 64 kbps mono (`mix.py:218-233`, `:334`), with the bed only at the opening, part changes and closing (`references/publishing.md:26-28`).
  - `--narration-only` (`eav/narration_bundle.py`) refuses a score bed.
- **`attach_audiovisual_audio`:**
  - It accepts 64 kbps mono plus `chapters`/`sentences` (`:14-33`).
  - It needs `music` unless `dry_narration` (`:390-395`).
  - It refuses replacing live audio (`:554`, `:643`).
- **Cast annotations:** `production/audiovisual/<slug>/specs/cast.json` (`eav.cast/1`) exists for the 13 recast titles and marks the speaker per segment. বিচারক and the English titles have none.
- **Existing scores:** বিচারক `music/music-film-01-r4` (ACE-Step, live), ক্ষুধিত পাষাণ `music/music-kshudhita-film-01-r2` ("Music approved", 28 Nov). None for the others.
- **The 7 withdrawn drafts:** `docs/evidence/audiovisual-clearance-{apad,madhyabartini,manbhanjan,megh-o-roudra,prayashchitta,samapti,thakurda}-20261130.json`, all `DRAFT_PENDING_OWNER_APPROVAL`, never staged. All 13 titles have a v1 `maison/narration-only-approval.json` naming their Parler job.

---

### Task 0: Preflight (Root, read-only; 0 credits)

**Files:** none modified.

- [ ] **Step 1: Account.** Call `account_get_usage`. Record the tier, `used`, `limit`, `next reset` and `current overage`.
  - **Stop if usage-based billing or overage is possible.** Ask the owner to switch it off in ElevenLabs settings.
  - Compute `remaining = limit − used` and compare it with 321,599.
- [ ] **Step 2: Speed.** Call `creative_get_model_schema` for `eleven_v3` speech and look for a `speed` (or `voice_settings.speed`) field settable by `creative_update_node`. Record the answer: B ("speed") or C ("atempo fallback").
- [ ] **Step 3: The owner's sample.** Find which audio "bicharak-elevenlabs-v4-passages-1-4" and "selfish-giant-elevenlabs-v4-passages-1-3" were. Check the root session's 30 Nov review files and the ElevenLabs flow history (`creative_get_generations`, read-only) for v4 generations this cycle.
  - If they were cuts of `0bca7520`/`db5b38b5` scenes 1–4 and 1–3, record that.
  - If they were separate v4 takes, record their generation ids and credits. They account for part of the 16,895 unexplained credits.
  - Either way the model for production stays `eleven_v3`, as the owner's record states (`OWNER_TASKS.md:69`).
- [ ] **Step 4: Sync with the lane.** `git fetch origin claude/great-gates-tpoz8n` and confirm:
  - that #91 (`scene-voice`) has merged or is about to merge;
  - the current line numbers of `cmd_import_take`, `_job_units`, `_quality_state`, `_score_job`, `_owner_approval` and `narration_bundle.cmd`.

  Send the lane the take-manifest v2 shape (design §8) and the gate (design §9). This answers its five questions of 30 Nov.
- [ ] **Step 5: Check The Hungry Stone.** Its manifest `rights_note` says its clearance is pending. Run a read-only Render job, `python manage.py export_audiovisual_source kshudhita-pashan-en --out /tmp/hs.json`, and record its state. If it is not live, title 14 is held: no credits and no production root.

**Gate:** account and overage known, speed route known, sample identity recorded. **No credits spent.**

### Task 1: Credit ledger and take planning, `eav/eleven.py` (audiovisual lane implements, root reviews; new module)

**Files:**
- Create: `skills/earnalism-audiovisual/software/eav/eleven.py`
- Modify (shared): `skills/earnalism-audiovisual/software/eav/cli.py`, parsers and dispatch only, for `split-takes`, `eleven reserve`, `eleven settle` and `eleven status`.
- Test: `skills/earnalism-audiovisual/software/tests/test_eleven.py`

**Interfaces:**
- `eav split-takes film-01 --root R --out DIR [--min-s 20 --max-s 45 --cps 10.6]`:
  - It reads `source.json`, `plan.json`, `specs/cast.json` and `specs/cast-voices.json` (when present), and `references/voices-elevenlabs.json`.
  - It writes `DIR/<take_id>.txt`: the untagged exact text, with each take a contiguous same-voice run, narrator runs split at sentence ends within min/max, never across a speaker change.
  - It writes `DIR/frames/{title,author,closing}.txt`.
  - It writes `DIR/takes-plan.json`: `{schema: "eav.takes-plan/1", job_draft, title_slug, model, voices, takes: [{take_id, scene, voice, role, speaker, spans:[{unit_key, segment}], chars, est_s}], cast_sha256, cast_voices_sha256, roster_sha256}`.
  - It refuses to overwrite.
- `eav split-takes --assign-voices`: writes `specs/cast-voices.json` once, following the design §5.2 rule (most dialogue characters takes primary, alternation, same-gender neighbours differ).
- `eav eleven reserve --ledger L --plan P --scripts DIR --remaining N [--redo TAKE_ID=reason …]` reserves one row per tagged script that has no `generated` row for its key. It prints the batch's billed characters. It refuses, with exit 2, when any of these holds:
  - a tagged script fails `passages.check_passage_scripts` or the exact-text check;
  - a key is already generated and the take is not listed under `--redo`;
  - a redo would reach round 4;
  - the sum of open reservations is greater than `N − 15000`.
- `eav eleven settle --ledger L --take TAKE_ID --generation-id … --flow-id … --session-id … --credits C --usage-after U` marks a row `generated` and records the settled credits. A batch whose settled credits differ from its billed characters by more than 2% blocks the next reserve until `--explain` is given.

- [ ] **Step 1: Failing tests:**
  - `test_split_keeps_speakers_apart`: for ঠাকুর্দ্দা `f01s005-008`, the narrator text and "ভাল ত?" fall into different takes.
  - `test_split_joins_back_exactly`: all take texts, joined in order with the seam separators, give the scene text exactly.
  - `test_narrator_runs_within_bounds`: every narrator take is 20–45 s at 10.6 cps, unless it is bounded by dialogue or is one long sentence.
  - `test_assign_voices_deterministic`: the same inputs give the same `cast-voices.json`, and the top speaker gets the primary voice.
  - `test_reserve_refuses_duplicate_key`.
  - `test_reserve_refuses_round_4`.
  - `test_reserve_respects_floor`: remaining 20,000 with a 6,000-character batch → exit 2.
  - `test_settle_mismatch_blocks_next`.
- [ ] **Step 2:** `$EAV tests.test_eleven` → FAIL.
- [ ] **Step 3:** Implement. Reuse `eav.text.sentences`, `passages.split_passages` (with `cps`, `min_s`, `max_s`) and `passages.check_passage_scripts`. The ledger writes atomically (temp file + rename).
- [ ] **Step 4:** `$EAV tests.test_eleven tests.test_passages tests.test_cli`, then the full suite → PASS.
- [ ] **Step 5: Commit** (root): `git add …/eav/eleven.py …/eav/cli.py …/tests/test_eleven.py && git commit -m "eav: split-takes (one take per same-voice run) and the ElevenLabs credit ledger (reserve/settle, never twice, 15k floor)"`.

### Task 2: `import-take --manifest`, a multi-voice take manifest v2 (audiovisual lane; shared `cli.py`, `take.py`)

**Files:**
- Create: `skills/earnalism-audiovisual/software/eav/eleven_import.py`
- Modify (shared): `cli.py` (an `import-take --manifest PLAN` flag plus a 3-line dispatch at the top of `cmd_import_take`; `_job_units` reads `take-manifest.json` `units`/`cast` when there is no `inputs_zip`). `take.py` only if `slice_take` needs a sub-unit `spans` argument.
- Test: `skills/earnalism-audiovisual/software/tests/test_eleven_import.py`

**Interfaces:**
- `import-take film-01 --root R --manifest DIR/takes-plan.json --scripts DIR --audio TAKES --engine elevenlabs --model eleven_v3 --ledger L`:
  1. Each take's voice id comes from the plan's voices, never from `--voice-id`.
  2. Speed and atempo come from the ledger row's settings. `post.atempo` is applied once, and the source sha256 is kept.
  3. Each take is sliced by `spans`; units are assembled with `passages.join_passages` seams; each take is voicechecked against a per-voice profile at `film/film-01/voice/takes/voicecheck-profile.<voice>.json`.
  4. It writes `jobs/<job_id>/take-manifest.json` in exactly the design §8 shape, files the narration job with `credits` = the ledger sum, and records an `import/accepted` event and a `takes_checked` event (with credits).
  5. A failed take blocks only its scene's units and lists its codes. A rerun with redone takes adds `replaced_takes`.
- A v1 manifest (`schema …v1`, e.g. `0bca7520`) is read by `_job_units` through a v1 adapter: `units` from `scenes[].units`, one voice, `cast {"gated": true}`.

- [ ] **Step 1: Failing tests** (fixtures: generated sine/noise "takes" with real silences, as `test_take.py` does):
  - `test_v2_manifest_shape`: every key in design §8 is present, with sha256 values that match the files.
  - `test_mixed_unit_joined`: `f01s005-008` = narrator piece + seam + character piece; `segment_gaps_ms` holds the seam.
  - `test_voice_ids_from_plan_not_flags`.
  - `test_failed_take_blocks_scene_only`.
  - `test_job_units_reads_manifest`: `cli._job_units` returns the rows and `cast.gated`.
  - `test_v1_adapter`: the `0bca7520` manifest gives 108 rows.
  - `test_redo_changes_takes_set_sha256`.
- [ ] **Step 2:** `$EAV tests.test_eleven_import` → FAIL.
- [ ] **Step 3:** Implement.
- [ ] **Step 4:** Run `$EAV tests.test_eleven_import tests.test_take tests.test_cli tests.test_chunks`, then the full suite → PASS.
- [ ] **Step 5: Commit** (root): `"eav: import-take --manifest (ElevenLabs take manifest v2: several voices, per-unit voice map, per-voice voicecheck); _job_units reads take manifests"`.

### Task 3: The engine-aware score gate for ElevenLabs jobs (audiovisual lane; `quality.py`, shared `cli.py`)

**Files:**
- Modify: `eav/quality.py` (`score_narration(..., engine="parler")`, plus an `ENGINE_LIMITS` table).
- Modify (shared): `cli.py`:
  - `_expressive` → `_gated` (true for `cast.expressive` or `cast.gated`);
  - `_score_job` passes `engine`;
  - `_quality_job` accepts imported ElevenLabs jobs.
- Optional (shared `colab_jobs.py`): enable `templates/words_cell.py.txt` for ElevenLabs takes. Free Colab, owner-run.
- Test: `tests/test_quality.py` (extend).

**Interfaces** (design §9):
- For `engine == "elevenlabs"`:
  - no `TRUNCATION_CAP_S`; `DROPOUT_S` 2.5 (4.0 at a tagged pause or heading); `LEAD_S` 1.2; `TRAIL_S` 1.5 → 2.0;
  - measured raw;
  - same weights and `QUALITY_MIN = 80`;
  - `quality/<job>.json` and the `quality/scored` event are unchanged in shape.

- [ ] **Step 1: Failing tests:**
  - `test_eleven_long_line_not_truncation`: a 37.6 s unit is not flagged.
  - `test_eleven_tagged_long_pause_ok`.
  - `test_eleven_untagged_3s_silence_flagged`.
  - `test_eleven_job_is_gated`: `_quality_state` is not None for a v2 job.
  - `test_parler_unchanged`: the existing `test_quality` cases pass byte for byte.
  - `test_score_bicharak_v1_runs`: on a fixture of `0bca7520`.
- [ ] **Step 2:** FAIL. **Step 3:** Implement.
- [ ] **Step 4:** Run `$EAV tests.test_quality tests.test_cli tests.test_narration_bundle`, then the full suite → PASS.
- [ ] **Step 5: Commit:** `"eav: score gates ElevenLabs jobs (engine-aware truncation, dropout and edge limits; QUALITY_MIN 80 kept)"`.

### Task 4: Approval v2 and the before-film bundle with a score (audiovisual lane; `narration_bundle.py`, `mix.py` only if Q1 = b)

**Files:**
- Modify: `eav/narration_bundle.py`:
  - accept `APPROVAL_SCHEMA` v1 or v2;
  - with v2 `score_bed`, allow `--score-dir/--score-route` and `--frame-dir` with `--profile audiobook`;
  - check `owner_listen.listened_in_full is True` and that `file_sha256` is the review mix's hash;
  - add `--review`: with no approval needed, it writes the full review mix and its sha256 to `--out` but never `maison/bundle` or an evidence draft. That review mix is the file the owner listens to, and its hash is what the approval names.
- Modify (shared): `cli.py` `_owner_approval` accepts v2. **No other change.**
- Modify only after the owner's **Q1 = (b)**: `eav/mix.py` `master_audiobook` gets `cues["under"]`, a continuous bed at `BED_UNDER_VOICE_LU` with ducking `BED_DUCK_DB` / attack / hold / release, never under the title or author.
- Test: `tests/test_narration_bundle.py` (extend), `tests/test_mix.py` (if Q1 = b).

- [ ] **Step 1: Failing tests:**
  - `test_v2_with_score_bed_builds_audiobook`: the evidence draft has `dry_narration False`, `music.route`, and the frames' hashes.
  - `test_v2_refuses_without_full_listen`.
  - `test_review_writes_mix_only`: `--review` writes the mix and its sha256, with no `maison/bundle` and no draft.
  - `test_v1_still_refuses_score` (regression).
  - `test_stale_takes_refused`.
  - If Q1 = b: `test_under_bed_24lu_below_voice` and `test_master_gates_still_hold`.
- [ ] **Step 2:** FAIL. **Step 3:** Implement. **Step 4:** run the eav suite → PASS.
- [ ] **Step 5: Commit:** `"eav: narration approval v2 (ElevenLabs, owner full listen) and the before-film audiobook with score and frames"`.

### Task 5: Skill docs, roster file and mirror (Root)

**Files:**
- Create: `skills/earnalism-audiovisual/references/voices-elevenlabs.json` (`eav.voices/2`, design §5.2). Its status stays `"audition pending"` until Task 7.
- Modify:
  - `skills/earnalism-audiovisual/SKILL.md`: stage 3 row, the Commands list (`split-takes`, `eleven`, `import-take --manifest`), and the ElevenLabs paragraph at `:174-184`.
  - `references/earnalism-voice.md`: "Owner decision, 30 November 2026", which replaces the 60,000/month rule at `:462` with "monthly allowance, no overage, 15,000 floor" and adds the emotion→tag table, measured cps, the ledger and the gate.
  - `references/publishing.md`: the before-film audiobook.
  - `references/film-recipe.md:140-150`: scene voice from the ElevenLabs job.
- Mirror: `.agents/skills/earnalism-audiovisual/**`.
- Test: `tests/test_skill_files.py`, plus `test_elevenlabs_route_documented`.

- [ ] **Step 1:** Write the failing test. **Step 2:** Write the docs. **Step 3:** rsync, then `$EAV tests.test_skill_files`, then `diff -r --exclude __pycache__ skills/earnalism-audiovisual .agents/skills/earnalism-audiovisual` → empty.
- [ ] **Step 4: Commit:** `"earnalism-audiovisual: ElevenLabs narration route (owner 30 Nov): roster, ledger, multi-voice takes, gate; mirror"`.

> **Task 0 result (30 Nov 2026, root):**
> - **Account:** Creator, 41,401 of 363,000 used, reset unix 1798028894, current overage 0 INR. The connector can't show whether usage-based billing is switched on, so the owner is asked to confirm it is off.
> - **Speed:** route C (atempo). `creative_get_model_schema` for eleven_v3 and eleven_v4 tts lists no speed setting, only stability (and similarity on v4).
> - **Task 6 is therefore 0 credits:** A at 1.00 plus atempo 1.05, 1.08 and 1.12, cut at 30.75 s from `db5b38b5` `takes/f01s001.mp3`, sent to the owner as sakshi-tempo-ab.zip.

### Task 6: English tempo A/B (Root; about 330 credits) → **Owner checkpoint 1**

**Files:** `production/audiovisual/the-selfish-giant/auditions/tempo-ab/{a-1.00.mp3,b-speed-1.08.mp3,c-atempo-1.08.mp3,ab.json}`.

The audition audio is committed as with earlier auditions (about 1.5 MB).

- [ ] **Step 1: Pick the passage.** Take Selfish Giant `f01s001`'s opening sentences up to about 30 s at 1.00 (about 290 characters), cut at a sentence end. Its tagged text is the existing script's first lines, byte for byte.
- [ ] **Step 2: A and C (0 credits).**
  - A = that span cut from `db5b38b5` `takes/f01s001.mp3`.
  - C = A through `ffmpeg -af atempo=1.08`.
- [ ] **Step 3: B (only if Task 0 found `speed`).**
  1. `eav eleven reserve`.
  2. `creative_create_flow`.
  3. Add the speech node and set `speed 1.08` with `creative_update_node`.
  4. `estimate_only`.
  5. Run once (`generations_count 1`).
  6. Poll `creative_get_flow_run_status`.
  7. Download from `elevenlabsusercontent.com`.
  8. `eav eleven settle`.
- [ ] **Step 4: Monday page.** Add one review item, "English tempo: A 1.00 / B speed 1.08 / C atempo 1.08", with the three files bound by sha256 and their durations.
- [ ] **Step 5: Commit:** `"The Selfish Giant: tempo A/B for the owner (A 1.00, B speed 1.08, C atempo 1.08)"`.

**Gate (owner):** the owner picks B or C, or another number. Record it in `voices-elevenlabs.json` `en.narrator.settings` and in `docs/OWNER_TASKS.md`. No English title is generated before this.

### Task 7: Bengali character-voice audition (Root; about 1,200 credits) → **Owner checkpoint 2**

**Files:** `production/audiovisual/elevenlabs-audition-<id>/{candidates.json, scripts/*.txt, clips/*.mp3, audition.json}`.

- [ ] **Step 1: List the candidates** (0 credits). Call `creative_list_voices(languages=["bn"], use_cases=["characters_animation"])` and `["narrative_story"]`, filtered by gender and age.
  - Exclude Subhajit, `voice_category "famous"`, and any voice described as imitating a real person.
  - Shortlist 6: male old / adult / young, female young / adult / old.
  - Record their ids, names, descriptions and preview URLs in `candidates.json`.
- [ ] **Step 2: Scripts** (design §5.2), about 150 characters each, using real `cast.json` lines with one emotion tag.
  - Older male: কৈলাস বাবু (`thakurda f01s005-008..010`) + রামলোচন (`shasti`).
  - Male: অপূর্ব্ব (`samapti`).
  - Young female: মৃন্ময়ী (`samapti`).
  - Adult female: চন্দরা (`shasti`).
  - Older female: অপূর্ব্বর মা (`samapti`).
  - Subhajit context: two narrator sentences from the same units, generated once.
- [ ] **Step 3: Generate.** `eav eleven reserve`, then `estimate_only`; stop if the estimate is above 1,500. Run 7 generations with `generations_count 1`, then poll, download and settle.
- [ ] **Step 4: Monday page.** One review item with six clips, each "Subhajit context → candidate line(s)", bound by sha256.
- [ ] **Step 5: Commit:** `"Bengali character-voice audition for the owner: six ElevenLabs library voices, real cast lines (<credits> credits)"`.

**Gate (owner):** the owner picks male [primary, secondary] and female [primary, secondary].
- Record the pick in `voices-elevenlabs.json` (`status "chosen"`, `chosen_by`, `chosen_at`, audition record) and in `docs/OWNER_TASKS.md`.
- Commit: `"Owner pick: ElevenLabs Bengali character voices (<names>)"`.

### Task 8: Retire the Parler artefacts without deleting them (Root)

**Files:** `production/audiovisual/<13 slugs>/maison/narration-only-approval.json` (moved), and `docs/evidence/audiovisual-clearance-<7 slugs>-20261130.json` (status only).

- [ ] **Step 1: Move the approval files, per title and only when that title's ElevenLabs approval v2 exists (spec §10, lane check 30 Nov).** Do it in the same commit as the v2 approval. Never move all 13 up front. For each slug: `git mv production/audiovisual/<slug>/maison/narration-only-approval.json production/audiovisual/<slug>/maison/archive/narration-only-approval.parler-20261129.json`.
- [ ] **Step 2: Mark the 7 drafts withdrawn.** In each of the 7 drafts, set `"status": "WITHDRAWN_BY_OWNER_2026-11-30_ELEVENLABS"` and add `"withdrawn": {"quote": "Withdraw them", "recorded_in": "docs/OWNER_TASKS.md"}`. `owner_approval` stays null, so `stage` keeps refusing them.
- [ ] **Step 3: Regression check.** Run `$EAV tests.test_narration_bundle`, then `EAVCLI status --root production/audiovisual/thakurda`. It shows no approval and the Parler job still on record.
- [ ] **Step 4: Commit:** `"Parler Listen withdrawn (owner 30 Nov): approval files archived, 7 clearance drafts marked withdrawn; nothing deleted"`.

### Task 9: The per-title pipeline (Root drives; repeat for each title in the order table)

Run titles serially. Before each title:
- `df -h`;
- `account_get_usage`;
- confirm that the remaining credits are at least the title's est. + reserve + 15,000. Otherwise **stop and carry the title to the next cycle.**

**Files per title:**
- `production/audiovisual/<slug>/specs/cast-voices.json`;
- `takes/eleven-<date>/{scripts/*.txt, takes-plan.json, frames/}`;
- `jobs/<job_id>/…`, `narration/<job_id>/*.wav` (archived);
- `quality/<job_id>.json`, `maison/narration-only-approval.json` (v2), `maison/bundle/`;
- `docs/evidence/audiovisual-clearance-<slug>-<date>.json`, `docs/evidence/publication-browser-<date>-<slug>-audio.json`;
- `production/audiovisual/elevenlabs-ledger.json`.

- [ ] **Step 1: Edition check** (read-only Render job): `export_audiovisual_source <slug>` must match `source.json` (`revision_id`, `content_sha256`, state `live`) and list no `audio_chapter`. A mismatch stops the title (the 29 Nov plan, Task 3). For The Hungry Stone, first run `eav init` from the export (its production root does not exist yet).
- [ ] **Step 2: Voices.** Bengali titles with a `cast.json`: `EAVCLI split-takes film-01 --root R --assign-voices` writes `specs/cast-voices.json`. Commit it.
- [ ] **Step 3: Split.** `EAVCLI split-takes film-01 --root R --out R/takes/eleven-<date> --min-s 20 --max-s 45 --cps 10.6` (English: `--cps 10.4`).
- [ ] **Step 4: Direct.** Tag each take script per design §7:
  - the mood from `narration_moods` and segment `emotion`;
  - one tag per sentence at most;
  - the opening tag carried across seams;
  - `[long pause]` before a পরিচ্ছেদ heading;
  - breathing tags only where the text has the breath.

  About 1 tag per 100 characters. `check_passage_scripts` must pass for every script.
- [ ] **Step 5: Reserve and estimate.**
  - `EAVCLI eleven reserve --ledger … --plan … --scripts … --remaining <usage>` gives the billed characters, which must be ≤ est.
  - `creative_generate_speech(estimate_only=true)` on the first scene's takes checks credits per character = 1.0. If it is not, stop and re-estimate.
- [ ] **Step 6: Generate, scene by scene** (root session only).
  - Per take: the voice id from the plan, model `eleven_v3`, `generations_count 1`, and the Task 6 tempo for English.
  - Poll each flow until complete. Download as `<take_id>.mp3` with no conversion. `eleven settle` each.
  - After each scene, re-read `account_get_usage`. A difference over 2% from the settled sum stops the run.
- [ ] **Step 7: Import.** `EAVCLI import-take film-01 --root R --manifest …/takes-plan.json --scripts … --audio … --engine elevenlabs --model eleven_v3 --ledger …`.
  - A failing take is regenerated **once per round**, only for a voicecheck redo code, as `--redo <take_id>=<codes>` (rounds ≤ 3, from the reserve).
  - After round 3, the take goes to the owner's listen list (`--accept` only on the owner's word).
- [ ] **Step 8: Score.** Run `EAVCLI score <job_id> --root R`. It must be ≥ 80 and fresh.
  - Below 80: redo only the `redo` lines (round ≤ 3), then rescore.
  - Still below 80: the title goes to the owner with its flagged lines, and is never shipped on an accepted score without the owner's word.
- [ ] **Step 9: Score bed and frames.**
  - **Bed:** বিচারক and ক্ষুধিত পাষাণ reuse their approved ACE-Step cues, re-placed on the new clock. All other titles use a VCSL editorial bed (`earnalism-audiobook-score`, CC0, local CPU) matched to `tone.atmosphere`. Write the per-chapter `<unit_id>.wav` into `R/score/`.
  - **Frames:** `title.wav`, `author.wav` and `closing.wav` from the frame takes (generated in Step 6).
- [ ] **Step 10: Review mix** (0 credits). `EAVCLI bundle-audio --root R --out R/review/<date> --narration-only --review --score-dir R/score --score-route vcsl|ace-step:<job> --frame-dir R/takes/eleven-<date>/frames`. Task 4's `--review` writes the mix and its sha256 only, never `maison/bundle`.
  - Check the master gate: −18 LUFS ±1, ≤ −2 dBTP, LRA 4–8, on the encoded file.
- [ ] **Step 11: Owner listen — Owner checkpoint 3 (per title).** Add one Monday-page item: the full review mix, the list of flagged and accepted lines with timestamps, the score, and the credits. The owner listens in full and answers one of:
  - "Approve";
  - "Redo <time/line>": a redo round from the reserve, then back to Step 8;
  - "Hold".
- [ ] **Step 12: Record the approval.**
  - Write `maison/narration-only-approval.json` v2 (job id, full `takes_set_sha256`, score, voices, `score_bed`, frames, `owner_listen {listened_in_full: true, review_item, file_sha256}`).
  - Add the `docs/OWNER_TASKS.md` line with the job id and the 12-hex prefix.
  - Commit: `"<title>: owner approved the ElevenLabs narration (<job_id>, takes <prefix>, score <s>, <credits> credits)"`.
- [ ] **Step 13: Bundle.** `EAVCLI bundle-audio … --narration-only --score-dir … --frame-dir … --out R/maison/bundle`. The approval gate passes. Commit the bundle and the evidence draft.
- [ ] **Step 14: Evidence.** Fill `docs/evidence/audiovisual-clearance-<slug>-<date>.json` from the draft:
  - territories IN, US, GB, SG, PH, TH;
  - `formats ["reader","audio"]`;
  - `term_per_territory`, `text_source_licence`, `cover_provenance`;
  - `music {route, licence, source_and_licence}`;
  - a `narration` block (engine, model, job, takes digest, voices, credits).

  Status `DRAFT_PENDING_OWNER_APPROVAL`. Put it on the Monday page, bound to the file hash.
- [ ] **Step 15: Owner checkpoint 4 (per title).** The owner approves the clearance record on the Monday page. Root writes `owner_approval {by, at}` from that approval only.
- [ ] **Step 16: Stage.**
  1. Render one-off job: `python manage.py attach_audiovisual_audio stage <slug> --bundle … --evidence docs/evidence/audiovisual-clearance-<slug>-<date>.json`.
  2. Export the staged ids for the replica.
  3. Run browser acceptance on the replica, on the exact `content_sha256`: playback advances, seek, Read handoff at the timing paragraph, sentence highlight, MP3 200/206 `audio/mpeg`, Play story shows Audio only, Low data plays 48 kbps where provided, no console errors, no overflow at 375 px.
  4. Write `docs/evidence/publication-browser-<date>-<slug>-audio.json` with `status: pass` and `checks.audio_playback: true`.
- [ ] **Step 17: Publish.**
  1. `attach_audiovisual_audio publish <slug> --browser-report …` (Render job).
  2. Live checks, read-only: asset ready, presigned GET 206, sha256 match, signed-out title page 200, `/en/play/<edition>/` behaving per the Play story spec.
  3. Commit the evidence: `"<title>: ElevenLabs narration live on Play story (Audio only)"`.
- [ ] **Step 18: Hand-off to the film lane.** Message the audiovisual lane: job id, takes digest, approval path. The lane runs `eav scene-voice <job_id> --root R --film 1` (engine-neutral after #91). **No ElevenLabs credits are spent for films.**

**Gates per title:**
- the edition matches;
- ledger reservations are ≤ remaining − 15,000;
- every take voicechecked (pass or owner-accepted);
- score ≥ 80 and fresh;
- master loudness gate;
- the owner's full listen;
- the owner approves the clearance;
- a browser report pass on the staged sha;
- live checks.

**Pilot order:**
1. **ঠাকুর্দ্দা runs alone first.** After its Step 11, stop for a retrospective: credits per character, redo rate, voice mapping, seams. Change the tag density or passage bounds only with the owner's knowledge.
2. **The Selfish Giant** runs after Task 6, in parallel with ঠাকুর্দ্দা's review.

### Task 10: বিচারক (Root; 0 credits unless Q2 = b) → **Owner checkpoint 5**

**Files:** `production/audiovisual/bicharak/…`, `operations/management/commands/attach_audiovisual_audio.py` (a replace phase, root lane), and its tests.

- [ ] **Step 1: Score `0bca7520`** through the v1 adapter: `EAVCLI score narration-elevenlabs-0bca7520 --root production/audiovisual/bicharak`. It must be ≥ 80.
- [ ] **Step 2: Character voices, only if Q2 = (b).**
  1. Root annotates `specs/cast.json` for বিচারক (speakers and emotions, the same schema).
  2. `split-takes` for the dialogue runs only. The narrator runs reuse the `0bca7520` slices: `import-take --manifest` with `reuse_take: "0bca7520:<scene>"` rows. The lane adds that field in Task 2 if Q2 = b.
  3. Generate about 1,500 credits.
- [ ] **Step 3: Replace path.** Write `docs/superpowers/specs/<date>-audio-replace-design.md` for a reviewed `attach_audiovisual_audio replace` phase. It stages the new audio on a draft clone, keeps the old assets (never deleted), runs the browser report on the draft, and swaps on publish with a rollback.
  - Send it to the owner (the 29 Nov "Add replace later" answer).
  - **Build it only after the owner approves it.**
- [ ] **Step 4:** Steps 9–17 of Task 9, using `replace` instead of `stage`.

**Gate:** the owner approves the replace design and listens to বিচারক in full. Until then the live Parler audio stays.

### Task 11: Next cycle (Root; after the ≈23 Dec reset)

- [ ] **Step 1:** `account_get_usage` must show the reset (used close to 0, new period). Re-run Task 0 Step 1.
- [ ] **Step 2:** Titles 12–15 in table order through Task 9 (168,654 with reserves). Hold any reserve left over from cycle 1 for redos; nothing is spent in advance.
- [ ] **Step 3:** If Q3 = English character voices, run a Task 7-style English audition (about 1,000 credits) before The Hungry Stone.

### Task 12: Status, Monday page and owner record (Root; continuous)

**Files:** `docs/OWNER_TASKS.md`, `docs/evidence/release-<date>-elevenlabs-narration.md`.

- [ ] **Step 1:** After each title, add to the release note: job id, takes digest, score, credits (estimate, billed, settled), redo rounds, the owner listen and approval refs, the stage and publish job ids, and live checks.
- [ ] **Step 2:** Add a ledger summary per cycle: spent, reserved, remaining, floor.
- [ ] **Step 3: Commit** after each title: `"ElevenLabs narration: <title> evidence and ledger"`.

## Owner checkpoints

1. **English tempo** (Task 6): pick A, B or C, or a number.
2. **Character voices** (Task 7): two male and two female, primary first.
3. **Per title, the narration** (Task 9 Step 11): a full listen, then Approve, Redo or Hold.
4. **Per title, the clearance record** (Task 9 Step 15): Monday page, bound to the file hash.
5. **বিচারক** (Task 10): the replace design, then a full listen.
6. **Cycle boundary:** any title that does not fit this month moves to the next cycle automatically (no question). The owner sees it in the ledger summary.
7. **Q1–Q4** below, answered once, before Task 4 (Q1), Task 10 (Q2), Task 11 (Q3) and Task 9's first run (Q4).

## Open questions (owner only)

- **Q1. Score under the narration.**
  - (a) Keep the approved audiobook profile: music at the opening, part changes and closing only.
  - (b) Approve a continuous bed 24 LU under the voice, ducked under speech ("full audiobook").

  Either way VCSL (free), except বিচারক and ক্ষুধিত পাষাণ, which keep their approved ACE-Step scores.
- **Q2. বিচারক.** (a) The approved Subhajit-only take as it is (0 credits), or (b) annotate and re-voice only its dialogue with the character voices (about 1,500 credits). Either way it replaces the live Parler audio only after you approve the replace step.
- **Q3. English titles.** Sakshi alone (proposed), or also audition English character voices (about 1,000 credits, next cycle)?
- **Q4. Order.** Cheapest first, prominence as the tie-breaker: The Selfish Giant and ঠাকুর্দ্দা first, … সমাপ্তি last this month; প্রতিহিংসা, অতিথি, The Hungry Stone and মেঘ ও রৌদ্র after 23 Dec. Keep it, or name titles to move up?

## Addendum, 1 Dec 2026: findings from Task 3 on real data

- **বিচারক's `0bca7520` fails the new gate** (52.7/100: 16 redo and 5 listen units). It is also not film-01's current narration (that is the Parler job `narration-film-01-r4`). So বিচারক needs a **full new v2 narration job**, not only a dialogue re-voice. Credit estimate: about 17,000 (14,956 characters x 1.12 + 60, plus the 10% redo reserve), not the 1,500 planned.
- **The Selfish Giant's `db5b38b5` scores 33.2** under the gate and v1 has no redo route, so it is re-imported as v2, as the plan already assumed.
- **Credit impact (this cycle):** the plan's 11 titles use about 288,600 of the 321,600 credits left until the reset, plus about 1,900 for the audition. বিচারক's full job adds about 17,000, which does not fit above the 15,000-credit floor. **Ruling: বিচারক goes in after the reset, or সমাপ্তি (the last title this cycle) moves to after the reset. The owner picks when the order is presented.**
- **Import does not score.** After `import-take --manifest`, run `eav score <job> --root R`.
- **Redo route for ElevenLabs:** `eleven reserve --redo <take_id>=owner:score-<categories>`, then `import-take --manifest ... --redo-of <job>`. `score --redo` refuses ElevenLabs jobs.
