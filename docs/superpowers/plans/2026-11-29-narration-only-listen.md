# Narration-only Listen for the 13 recast Bengali stories: implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task by task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Put the 13 owner-approved recast narrations on Maison Listen now, as narration only (no film, no background score). Each title goes through its own owner-approved clearance record, `attach_audiovisual_audio stage`, a fresh browser acceptance and `publish`.

**Architecture:**
- `eav` gains one owner-approved path: `bundle-audio --narration-only`, implemented in a new module `eav/narration_bundle.py`. It skips the film/qc precondition only. It keeps the narration score gate (≥80, fresh) and the truncation gate. It adds a gate that a recorded owner approval names exactly the current take set.
- On the Django side, nothing changes in library/, web/ or templates/. In `operations/`, two small root-owned additions apply decision D8 (Monday-page approval bound to the file hash) to the audio clearance record. Everything else is the existing stage → browser report → publish path used for বিচারক on 28 Nov.

**Tech stack:** Python 3.13 stdlib + ffmpeg (eav), Django 5.2, PostgreSQL (local replica for tests and browser acceptance), Playwright Chromium, Render one-off jobs, private R2 via `library.storage.put_private_file`.

## Owner decisions (binding, quoted)

- 29 Nov 2026, `docs/OWNER_TASKS.md:49`, **"Approve all"**: the 13 recast stories (full stories, 4-voice cast, expressive style, each ≥80 on `eav score`) are approved. "The approval covers the takes current at review (`takes_set_sha256` prefixes: ঠাকুর্দ্দা 9a4960843607, মধ্যবর্তিনী fbec83170cc2, অতিথি 4293d7ec0832, মেঘ ও রৌদ্র 8a6325fcf7b4, সমাপ্তি 5d79848f8739, প্রায়শ্চিত্ত af1f7b6213a8, আপদ 3307627acf35, মানভঞ্জন 43779369d292, দিদি f69bceb3c42b, নিশীথে 6d75103a46b7, ক্ষুধিত পাষাণ c413d6a6eb51, প্রতিহিংসা f0d20816f747, শাস্তি 8b988b02f5dd), including the lines the check left as "listen"."
- 29 Nov 2026, `docs/OWNER_TASKS.md:50`, **"Go with second"**. The option offered was: "bundle-audio has a narration-only mode, without the background music, so Listen could go out sooner; that changes the order the toolkit enforces." The 13 approved narrations "go on Listen without waiting for their films and without the background score (the toolkit's narration-only bundle, an owner-approved change to its film-first order) … per-title evidence comes to the Monday page as usual."
- বিচারক already has its approved, live audio bundle (`docs/evidence/audiovisual-clearance-bicharak-20261128.json`, live revision `67ad5cee`). Leave it untouched.

## Global Constraints

- **Binding documents:** `AGENTS.md` (approved design is binding; six active regions IN, US, GB, SG, PH, TH; adults only), `docs/BOOK_PUBLICATION_POLICY.md` (exact-edition clearance in every active region for every offered format; the 23 Nov clearance "does not cover downloads, audio, video"), and `skills/earnalism-audiovisual/SKILL.md` (gates, non-negotiables).
- **Narration-only changes one thing:** only the film/qc precondition is waived, and only for a title whose take set the owner approved. The narration score gate stays (≥80, fresh, on the actual takes). `--accept-score` is refused on this path. The suspect-truncation gate stays (`--accept-qc` only for units the owner named). The exact-text check stays (`_write_audio_bundle`: every paragraph reproduced exactly). The -16 LUFS / -1 dBTP master stays (`mix.master`).
- **The approval binds a full sha256:** the approval binds the full 64-hex `takes_set_sha256` from the title's latest `quality/scored` event. It must start with the prefix recorded in `docs/OWNER_TASKS.md`. Any take change voids it, and there is no re-approval by Claude.
- **Zero spend:** no Modal, Colab, paid connector or new provider. Bundling is local ffmpeg.
- **No Stream/video:** the bundle holds only `timing.json` and `unit-NNN.mp3`. `attach_audiovisual_audio` refuses anything else.
- **Clearance is the owner's:** Claude pre-fills the per-title audio record from facts already on file. The record is approved only by the owner on the Monday page, bound to the file hash. Claude never writes `owner_approval` on the owner's behalf for these 13.
- **Publish needs a fresh browser report:** a pass on the exact staged `content_sha256`.
- **Lane ownership:**
  - Root: `operations/`, `docs/`, `production/`, `skills/` and all commits.
  - Frontend: `web/`, `templates/`, `static/`. **This plan does not edit them.**
  - Media/commerce: `library/`, `billing/`, `learning/`. **Not edited.**
- **Shared core file:** `skills/earnalism-audiovisual/software/eav/cli.py` is also being edited by the audiovisual lane (`origin/claude/great-gates-tpoz8n`, PR into this branch soon). Agreed rule: the `cli.py` diff is exactly one parser flag plus one dispatch call. All logic lives in `eav/narration_bundle.py`.
- **Mirror rule:** `skills/earnalism-audiovisual/` and `.agents/skills/earnalism-audiovisual/` stay byte-identical (`tests/test_skill_files.py::test_mirror_is_byte_identical` or equivalent). Sync with `rsync -a --exclude __pycache__ skills/earnalism-audiovisual/ .agents/skills/earnalism-audiovisual/`.
- **Disk:**
  - Bundle per title: about 0.72 MB per minute of narration plus pauses.
  - Temp WAVs during bundling: up to about 1.3 GB for মেঘ ও রৌদ্র, in `$TMPDIR`, freed per title.
  - Run titles serially. Check `df -h /home/user` before each, and stop under 5 GB free.
- **Commands:**
  - `$EAV <modules>` = `(cd skills/earnalism-audiovisual/software && python3 -m unittest <modules>)`. The full eav suite is `python3 -m unittest discover -s skills/earnalism-audiovisual/software/tests -t skills/earnalism-audiovisual/software`.
  - `$TEST <labels>` = `MAISON_ENV=test MAISON_TEST_DB_NAME=maison_test_listen_<task> DATABASE_URL='postgres://maison@127.0.0.1:55433/maison?sslmode=disable' .venv/bin/python manage.py test <labels> --noinput`.
  - `EAVCLI` = `(cd skills/earnalism-audiovisual/software && python3 -m eav.cli …)`.
- **Commits:** root only, on this branch. End every message with the session's attribution lines.

## Title map (verified 29 Nov from `production/audiovisual/<slug>/record.json` `source` and `source.json`)

Each folder's `source.json` (from `export_audiovisual_source`) and `record.json.source` name the exact edition: `edition_id`, `revision_id`, `content_sha256` (and `unit_id`/`anchor_id` per paragraph, which become the `timing.json` ids). The slug is also the Maison edition slug (`record.json.title_slug`).

For 12 titles, `source.json.state` is "draft": they were exported from the replica before the 26 Nov publish, which kept the deterministic ids, and their `content_sha256` equals the 26 Nov browser report sha256. ক্ষুধিত পাষাণ was rebased (`rebase_source` event, owner-approved scan correction) to live revision `335dd363`, state "live". Task 3 re-confirms all 13 against production.

| Folder / slug | Live title | edition_id | revision_id | content_sha256 (12) | Approved job | Score | takes (12) | Est. narration / MP3 |
|---|---|---|---|---|---|---|---|---|
| thakurda | ঠাকুর্দ্দা | 96b09e3c… | bde56df5… | 0da978c62a97 | narration-90d5e987 | 97.9 | 9a4960843607 | 26 min / ~22 MB |
| madhyabartini | মধ্যবর্ত্তিনী | f415e7a7… | 4d5fe6a6… | 9c0cb606566e | narration-f382d0a6 | 96.1 | fbec83170cc2 | 38 min / ~31 MB |
| atithi | অতিথি | cf7ae583… | de617d98… | 5c08b67509d8 | narration-8ce6fba8 | 96.0 | 4293d7ec0832 | 50 min / ~41 MB |
| megh-o-roudra | মেঘ ও রৌদ্র | 899f8c17… | 3dac775e… | 49d3c6c63ce7 | narration-d0eb4dd7 | 94.1 | 8a6325fcf7b4 | 73 min / ~61 MB |
| samapti | সমাপ্তি | 2be3bc99… | 4fc616f0… | 56ae47a79cda | narration-4d5c214c | 93.2 | 5d79848f8739 | 61 min / ~50 MB |
| prayashchitta | প্রায়শ্চিত্ত | 82a2e6d1… | b3657c17… | 265a285b5928 | narration-0ef4dd52 | 92.9 | af1f7b6213a8 | 40 min / ~33 MB |
| apad | আপদ | 439e8f15… | 9c0978d5… | 97ca7a18f11d | narration-35c43644 | 92.8 | 3307627acf35 | 31 min / ~25 MB |
| manbhanjan | মানভঞ্জন | 906f2df9… | d9b3b9fb… | 1b5ac907fea4 | narration-23e7ceb3 | 92.6 | 43779369d292 | 31 min / ~26 MB |
| didi | দিদি | 93565d7b… | dcd1d8cc… | 50a9dfffce66 | narration-953c72e0 | 91.0 | f69bceb3c42b | 33 min / ~27 MB |
| nishithe | নিশীথে | e9734480… | c8fac00e… | 4679bc61283c | narration-0df5c98d | 87.1 | 6d75103a46b7 | 40 min / ~33 MB |
| kshudhita-pashan | ক্ষুধিত পাষাণ | 54f37caa… | 335dd363… | 7514f67a8462 | narration-f3c9b58d | 83.5 | c413d6a6eb51 | 36 min / ~30 MB |
| pratihingsa | প্রতিহিংসা | 89d6ff7e… | af7bf8f4… | e7c0f5784530 | narration-6bbdcca8 | 83.3 | f0d20816f747 | 42 min / ~35 MB |
| shasti | শাস্তি | 7c832e44… | 161a991c… | 9ce6a04ab248 | narration-7e6b3c2c | 81.5 | 8b988b02f5dd | 32 min / ~26 MB |

Total is about 450 MB of MP3. Durations are summed WAVs of the approved job's chunk folders. The MP3 estimate is 96 kbps CBR × 1.15 for joins and pauses, calibrated on বিচারক (20.9 min → 15.0 MB). Every title is one unit, one planned film, expressive, with `specs/cast.json`.

## What exists today (facts the tasks rely on)

**`eav bundle-audio`** (`eav/cli.py:3770-3955`) writes:
- `<out>/unit-NNN.mp3` per source unit: ffmpeg libmp3lame, 96 kbps CBR, stereo, 48 kHz, mastered with `mix.master` at -16 LUFS when `--dry`, `mix.duck_and_master` with a score bed otherwise.
- `<out>/timing.json` `{units:[{unit_id, mp3, segments:[{anchor_id, start/end_offset_chars, start_ms, end_ms}]}], provenance:{method, measured_with, narration_job_id, units:{<unit_id>:{narration_job_id, wav_sha256, chapter_wav_sha256, mastered_with, score_sha256, mp3_sha256, mp3_duration_ms, encoder, voice_unit_pauses_ms, cast/unit_voices/expressive, replaced_units, narration_chunk_job_ids}}}}`.
- `<root>/maison/audiovisual-clearance-evidence.draft.json` (schema `earnalism.audiovisual-clearance-evidence.v1`, status `DRAFT_NOT_APPROVED…`, `dry_narration: bool(args.dry)`, `music: null` when dry, `owner_approval: null`), registered as an `evidence_draft` artifact.
- A `bundle_audio/drafted` event in `record.json` with the quality detail.

**`attach_audiovisual_audio`** (`operations/management/commands/attach_audiovisual_audio.py`):
- `stage`:
  - It reads the bundle (timing.json + MP3s only, MP3 at exactly 48/96 kbps by ffprobe).
  - It requires `--evidence` under `docs/evidence/`, with schema v1 and matching `edition_slug`. The status must not start "DRAFT", and `owner_approval {by, at}` must be present. Territories must cover the active whitelist and formats must be exactly `["reader","audio"]`. `source_content_sha256` must equal the live revision, and `audio_sha256` must equal the bundle MP3 hashes. `term_per_territory` must cover every active territory, plus `text_source_licence` and `cover_provenance`. Music is required unless `dry_narration` is true, and `dry_narration` is refused if the provenance shows a score mixed in.
  - It clones the live revision and puts each MP3 privately to R2 (`put_private_file`, key `revisions/<draft>/<asset>.mp3`) as an `audio_chapter` asset. It creates a measured TimingMap and sets access `audio=free`. It re-approves reader rights, adds audio read rights for the whitelist (no audio preview) and records `publication_clearance` for reader+audio.
  - The clone stays a draft.
- `publish --browser-report` needs `status: pass`, `sha256` equal to the staged `content_sha256` and `checks.audio_playback: true`. Replacing live audio is refused.

**Monday page:**
- `operations/review.py` and `web/views.py:_review_detail` show clearance items with `status`, `territories` and `formats`, and `item.summary.title` beside the ref.
- `queue_intake_packets` queues only `library/intake/<slug>/` packets.
- `attach_audiovisual_audio` does not consult `approved_for`.
- `.dockerignore` ships `docs/evidence/audiovisual-clearance-*.json` and `publication-browser-*.json` into the image.

**বিচারক precedent** (`docs/evidence/release-20261125-revenue-phases-5-9.md` "#80 deploy…", `production/audiovisual/bicharak/maison/`):
- The bundle (`bundle/unit-001.mp3`, 15,031,053 B, and `timing.json`) and the draft were committed.
- `docs/evidence/audiovisual-clearance-bicharak-20261128.json` was the approved record.
- Stage ran as a Render job. `staged-67ad5cee-ids.json` is a read-only export of the staged draft's ids for an exact local replica.
- `docs/evidence/publication-browser-20261128-bicharak-audio.json` holds the replica browser checks: playback advances 3 s, seek 07:31, Switch to Read lands on the timing paragraph, MP3 200/206 audio/mpeg, no overflow, no errors.
- Then `publish` ran as Render job `job-dc566a8u01pc738rej20`.
- Live checks were a read-only job (asset ready, presigned GET 206, sha256 match), signed-out title page 200, and `/en/listen/<edition>/` redirecting to sign-in.

---

### Task 0: Sync with the audiovisual lane (Root)

**Files:** none modified.

- [ ] **Step 1:** `git fetch origin claude/great-gates-tpoz8n` and `git log --oneline HEAD..FETCH_HEAD | wc -l`.
- [ ] **Step 2:** `git show FETCH_HEAD:skills/earnalism-audiovisual/software/eav/cli.py | grep -n "^def cmd_bundle_audio\|^def _write_audio_bundle\|^def _quality_state\|^def _accept_qc\|^def _truncation_gate\|^def _latest_job\|^def _film_target\|--profile\|--frame-dir"`.
  - Record the helper names and signatures that `narration_bundle.py` will import. As of 29 Nov they exist on both lines.
  - On the branch, `bundle-audio --profile` defaults to `audiobook` and needs `--frame-dir` with title/author/closing WAVs. The approved takes have no frame units, so the new path pins `profile="film"`.
- [ ] **Step 3:** `git diff --stat HEAD...FETCH_HEAD -- operations/management/commands/attach_audiovisual_audio.py operations/management/commands/queue_intake_packets.py` notes what the branch changes (attach: +334 lines, sentence timing; queue: none).
- [ ] **Step 4:** Message the audiovisual lane with the exact `cli.py` hunk from Task 1 Step 3, so its PR leaves room for it. Agree that the PR merges first if it lands before Task 6.

Merge-easing rules:
- The `cli.py` hunk is the parser flag plus a 3-line dispatch at the top of `cmd_bundle_audio`. No other `cli.py` line changes.
- `narration_bundle.py` imports `cli` lazily inside its function, so no circular import, and it calls only the helpers listed above.
- Its tests run against both lines: re-run `$EAV tests.test_narration_bundle` after the merge.

### Task 1: `bundle-audio --narration-only` in a separate module (Root, shared core file)

**Files:**
- Create: `skills/earnalism-audiovisual/software/eav/narration_bundle.py`
- Modify: `skills/earnalism-audiovisual/software/eav/cli.py`, exactly two hunks: the `bundle-audio` parser (near line 4502) and the first lines of `cmd_bundle_audio` (line 3770). **Shared with the audiovisual lane.**
- Test: `skills/earnalism-audiovisual/software/tests/test_narration_bundle.py`

**Interfaces:**
- `narration_bundle.APPROVAL_FILE = "narration-only-approval.json"` (read from `<root>/maison/`), `APPROVAL_SCHEMA = "earnalism.narration-only-approval.v1"`.
- The approval document:

```json
{"schema": "earnalism.narration-only-approval.v1", "edition_slug": "<record title_slug>",
 "jobs": [{"job_id": "narration-8ce6fba8", "takes_set_sha256": "<64 hex>", "score": 96.0}],
 "narration_approval": {"quote": "Approve all", "recorded_in": "docs/OWNER_TASKS.md"},
 "release_decision": {"quote": "Go with second", "option": "bundle-audio has a narration-only mode, without the background music, so Listen could go out sooner; that changes the order the toolkit enforces", "recorded_in": "docs/OWNER_TASKS.md"},
 "by": "owner (Earnalism)", "at": "2026-11-29"}
```

- `narration_bundle.cmd(args) -> None`, the bundle-audio flow without the film/qc precondition:
  1. Refuse a non-empty `--out`.
  2. Refuse `--score-dir`, `--score-route` and `--accept-score` (exit 2: "narration-only takes no score bed and no accepted score: the owner approved takes that pass the gate").
  3. Find the latest narration job per planned film (`cli._latest_job(rec, "narration", cli._film_target(i))`). Refuse if any is missing (`cli.next_action`).
  4. Run `st = cli._quality_state(rec, job, actual=True)`.
     - `None` (not expressive) → refuse, exit 2, "narration-only needs a narration quality score".
     - Not fresh → Stop with `score <job> --redo`.
     - Not passed → exit 5.
  5. Load the approval file. Refuse (exit 2, naming the file and the expected value) unless all of these hold:
     - The schema matches and `edition_slug == rec.data["title_slug"]`.
     - `jobs` lists exactly the current job ids.
     - Each `takes_set_sha256` equals `st["digest"]` in full.
     - `round(score,1) == round(st["score"],1)`.
     - `narration_approval.recorded_in` and `release_decision.recorded_in` resolve, from the nearest ancestor of `rec.root` that contains that path, to a file with one line holding both the title's job id and `takes_set_sha256[:12]`.
  6. Run `args.qc_accepted = cli._accept_qc(args, all_units)` and `args.suspect_truncated = cli._truncation_gate(rec, groups, args.qc_accepted, "bundle-audio --narration-only")`.
  7. Set `args.dry = True`, `args.score_dir = args.score_route = None`, `args.profile = "film"`, `args.frame_dir = None`, and `args.quality = {job_id: {"score", "takes_set_sha256", "accepted": False}}`.
  8. Call `cli._write_audio_bundle(...)` inside the same empty-on-failure cleanup as `cmd_bundle_audio`.
  9. Add to the evidence draft: `"narration_only_release": {"approval_file": "maison/narration-only-approval.json", "approval_sha256": <sha>, "jobs": [...], "films_required": false, "score_bed": null, "decision": <release_decision.quote>}`. Re-register `evidence_draft` with meta `{"narration_only": true}`.
  10. Record the event `rec.event("bundle_audio", "narration_only", {bundle, audio_sha256, timing_json_sha256, approval_sha256, jobs, suspect_truncated, qc_accepted})`.
  11. Print the same `Maison audio:` next step as `bundle-audio`.

- [ ] **Step 1: Write failing tests** in `tests/test_narration_bundle.py`. Class `NarrationOnlyTests` reuses `test_quality.GateTests` fixtures (`setUp`, `build`, `fake_outputs`, `imported`), the same way `GateTests` borrows from `test_expressive`. A helper `approve(digest=None, score=None, line=True)` writes the approval file and a tmp `docs/OWNER_TASKS.md` above the root.
  - `test_builds_without_films_or_qc`: no film/qc events. `run("bundle-audio", "--root", root, "--out", d/"b", "--narration-only")` → 0. `b/unit-001.mp3` and `b/timing.json` exist. Provenance `mastered_with == "eav.mix.master"` and `score_sha256` is None. Draft `dry_narration is True`, `music is None`, `narration_only_release.jobs[0].takes_set_sha256 == digest`. The last event is `bundle_audio/narration_only`.
  - `test_refuses_without_approval_file`: exit 2, the message names `maison/narration-only-approval.json`, and `b` does not exist.
  - `test_refuses_approval_of_other_takes`: digest `"0"*64` → exit 2. Then approve the real digest and change one WAV on disk (as `test_gate_refuses_missing_then_stale_score` does) → exit 2, "other takes than the current ones".
  - `test_refuses_prefix_missing_from_owner_record`: `line=False` → exit 2.
  - `test_score_below_gate_refused_even_when_approved`: mock `quality.score_narration` low (`test_quality.low_result`), rescore, approve that digest → exit 5. With `--accept-score <score>` → exit 2 (refused on this path).
  - `test_refuses_score_bed_options`: `--score-dir x` → exit 2. `--score-route vcsl` → exit 2.
  - `test_suspect_truncated_still_needs_accept_qc`: mirror `test_cli.test_bundle_audio_refuses_suspect_truncated_until_owner_accepts` with `--narration-only`.
  - `test_plain_dry_still_needs_films`: `bundle-audio --dry` without the flag → nonzero, "qc" in the output (regression).
- [ ] **Step 2: Run** `$EAV tests.test_narration_bundle` → FAIL (unrecognised `--narration-only`).
- [ ] **Step 3: Implement.** In `cli.py`, parser:
  `s.add_argument("--narration-only", action="store_true", help="owner-approved narration only (no films, qc or score bed): needs maison/narration-only-approval.json naming the current takes; see eav/narration_bundle.py")`
  Dispatch as the first statement of `cmd_bundle_audio`:
  ```python
      if getattr(args, "narration_only", False):  # owner decision 29 Nov 2026; logic in eav/narration_bundle.py
          from eav import narration_bundle
          return narration_bundle.cmd(args)
  ```
  Write `narration_bundle.py` per the interface.
- [ ] **Step 4: Run** `$EAV tests.test_narration_bundle tests.test_quality tests.test_cli tests.test_chunks tests.test_redo_units`, then the full eav suite → PASS.
- [ ] **Step 5: Commit** `git add skills/earnalism-audiovisual/software/eav/narration_bundle.py skills/earnalism-audiovisual/software/eav/cli.py skills/earnalism-audiovisual/software/tests/test_narration_bundle.py && git commit -m "eav: bundle-audio --narration-only for owner-approved take sets (no films or score; score gate and exact-takes approval kept)"` (mirror follows in Task 2, same PR).

### Task 2: Skill docs and mirror (Root)

**Files:**
- Modify: `skills/earnalism-audiovisual/SKILL.md` (Commands list; stage 9 row; the "Audio format not cleared" stop row; a "Narration-only release" paragraph)
- Modify: `skills/earnalism-audiovisual/references/publishing.md` (narration-only section)
- Mirror: `.agents/skills/earnalism-audiovisual/**`
- Test: `skills/earnalism-audiovisual/software/tests/test_skill_files.py` (extend)

- [ ] **Step 1: Failing test** `test_narration_only_is_documented`. SKILL.md contains `--narration-only`, `narration-only-approval.json`, "the owner approved the exact take set" and "score gate still applies".
- [ ] **Step 2: Write the docs.** Narration-only is allowed only on an owner instruction that names it. It needs a passing, fresh score on the approved take set and has no `--accept-score`. The evidence draft records `dry_narration: true` and `narration_only_release`. Once live, the audio cannot be replaced by a later score-mixed bundle, because `attach_audiovisual_audio` refuses replacing audio (see O2). Add a red flag: "The owner approved these takes last week, so a re-take is covered." (It is not: the digest must match.)
- [ ] **Step 3:** `rsync -a --exclude __pycache__ skills/earnalism-audiovisual/ .agents/skills/earnalism-audiovisual/`, then `$EAV tests.test_skill_files` → PASS. Also `diff -r --exclude __pycache__ skills/earnalism-audiovisual .agents/skills/earnalism-audiovisual` gives no output.
- [ ] **Step 4: Commit** `git add skills/earnalism-audiovisual .agents/skills/earnalism-audiovisual && git commit -m "earnalism-audiovisual: document the owner-approved narration-only Listen path; mirror"`.

### Task 3: Confirm each title's live edition (Root, read-only production)

**Files:** none modified in git. The job outputs go into the release notes in Task 9.

- [ ] **Step 1:** For each of the 13 slugs, run a Render one-off job `python manage.py export_audiovisual_source <slug> --out /tmp/<slug>.json` (read-only). Its `MAISON_OUT` line gives `revision_id`, `state`, `content_sha256`, `units`, `paragraphs`.
- [ ] **Step 2:** Each must equal the folder's `source.json` `revision_id`/`content_sha256`, with state `live`, and the paragraph count from the title map. A mismatch means the live text moved on: **stop that title**. It needs `rebase-source`, which makes the approved narration stale, and so a new owner approval. Report it; do not bundle.
- [ ] **Step 3:** Each export's `assets` must list no `audio_chapter` (no live audio yet). Otherwise `stage` would refuse it as replacement.

### Task 4: Record the owner's approval per title (Root)

**Files:**
- Create: `production/audiovisual/<slug>/maison/narration-only-approval.json` × 13

- [ ] **Step 1:** For each title, copy `job_id`, the full `takes_set_sha256` and `score` from the last `quality/scored` event in `record.json`, and check that the digest starts with the prefix in `docs/OWNER_TASKS.md:49`. Write the file per the Task 1 schema, quoting "Approve all" and "Go with second" verbatim, with `at` `2026-11-29`.
- [ ] **Step 2:** `for s in …; do EAVCLI status --root ../../../production/audiovisual/$s; done` shows the quality line unchanged (sanity).
- [ ] **Step 3: Commit** `git add production/audiovisual/*/maison/narration-only-approval.json && git commit -m "Narration-only Listen: record the owner's 29 Nov approval of the 13 exact take sets"`.

### Task 5: Build the 13 narration-only bundles (Root, local, serial)

**Files:**
- Create per title: `production/audiovisual/<slug>/maison/bundle/{unit-001.mp3,timing.json}` (committed, like বিচারক's) and `production/audiovisual/<slug>/maison/audiovisual-clearance-evidence.draft.json`
- Modify per title: `production/audiovisual/<slug>/record.json` (artifact + event)

- [ ] **Step 1:** `df -h /home/user` shows ≥5 GB free.
- [ ] **Step 2:** Per title, in table order: `EAVCLI bundle-audio --root <repo>/production/audiovisual/<slug> --out <repo>/production/audiovisual/<slug>/maison/bundle --narration-only`.
  - Exit 0: note the MP3 bytes and duration from `timing.json` provenance. Compare with the table; more than ±25% off means check for a join defect before going on.
  - Exit 2 or 5: fix nothing by hand. Exit 5 on a suspect unit means listing the unit keys for the owner (O5); never pass `--accept-qc` for a unit nobody heard.
- [ ] **Step 3:** Spot-check each MP3 with `ffprobe` (one stream, mp3, 96 kbps, 48 kHz). Run `ffmpeg -i unit-001.mp3 -af ebur128 -f null -`, which should read about -16 LUFS.
- [ ] **Step 4: Commit** each title separately, to keep pushes under GitHub's limits: `git add production/audiovisual/<slug>/maison production/audiovisual/<slug>/record.json && git commit -m "<slug>: narration-only Maison audio bundle from the owner-approved takes (<job_id>, takes <prefix>)"`.

Committed: bundle MP3 + timing.json, draft and record. Not committed: temp WAVs (tempdir). Uploaded to private R2: nothing by us. `attach_audiovisual_audio stage` streams each committed, deployed MP3 into the private R2 bucket under `revisions/<draft_id>/<asset_id>.mp3`.

### Task 6: Monday-page approval of an audio clearance record (Root, `operations/`, shared with the audiovisual lane's PR)

Do this after the great-gates PR is merged into this branch, or rebase onto it. Keep it to a new function plus one call-site change.

**Files:**
- Modify: `operations/management/commands/attach_audiovisual_audio.py` (new `monday_audio_approval(ref, doc_sha, doc, slug)`; in `stage`, call it before `check_evidence`; carry the review item into `evidence_ref`). **Shared: also edited on `claude/great-gates-tpoz8n`.**
- Modify: `operations/management/commands/queue_intake_packets.py` (also queue `docs/evidence/audiovisual-clearance-<slug>-*.json` whose status is exactly `DRAFT_PENDING_OWNER_APPROVAL`, kind `clearance`, summary `{edition_slug, title}`)
- Test: `operations/test_audiovisual_commands.py`, `operations/test_queue_intake_packets.py`

**Interfaces:**
- `monday_audio_approval(ref, doc_sha, doc, slug) -> (doc_for_checks, review_item | None)`.
  - Status `DRAFT_PENDING_OWNER_APPROVAL` with `owner_approval` null: requires `operations.review.approved_for("clearance", ref, doc_sha)` with `summary.edition_slug == slug` (standing approvals never count), else `CommandError("MONDAY_APPROVAL_MISSING…")`. It returns an in-memory copy with `status="APPROVED_ON_MONDAY_PAGE"` and `owner_approval={"by": "owner (Monday page review item <id>, decided_by <public_id>)", "at": decided_at}`. The file bytes are never changed.
  - Any other status: returns `(doc, None)`, and the existing rules apply unchanged.
- `evidence_ref` becomes `<ref>#sha256=<sha>;review_item=<id>;decided_by=<public_id>`, as in `publish_cleared_editions.evidence_ref_for`.
- Queued `summary.title` (shown on the Monday page beside the ref; no template change): `"<Bengali title>: Listen, narration only (no background score), <mm:ss>, score <s>, takes <prefix12>"`.

- [ ] **Step 1: Failing tests:**
  - `test_stage_accepts_monday_approved_pending_audio_record`
  - `test_stage_refuses_pending_audio_record_without_review_item`
  - `test_stage_refuses_record_changed_after_approval` (hash differs)
  - `test_stage_ignores_standing_approval`
  - `test_stage_evidence_ref_names_review_item`
  - `test_dry_narration_record_with_score_mixed_still_refused` (regression)
  - `test_queues_pending_audio_clearance_records` and `test_skips_approved_or_non_pending_audio_records` (queue)
- [ ] **Step 2: Run** `$TEST operations.test_audiovisual_commands operations.test_queue_intake_packets operations.test_review` → FAIL.
- [ ] **Step 3: Implement**, then run the same labels plus `$TEST operations library web` → PASS.
- [ ] **Step 4: Commit** `git add operations/management/commands/attach_audiovisual_audio.py operations/management/commands/queue_intake_packets.py operations/test_audiovisual_commands.py operations/test_queue_intake_packets.py && git commit -m "Audio clearance: a Monday-page approval bound to the record's hash approves stage (D8); queue pending audio records"`.

If O1 is answered "no", skip this task. The owner then approves each record in the session and root writes `owner_approval` quoting it, as for বিচারক.

### Task 7: Per-title audio clearance records, deploy, queue (Root)

**Files:**
- Create: `docs/evidence/audiovisual-clearance-<slug>-20261130.json` × 13 (the name matches `.dockerignore`'s `!docs/evidence/audiovisual-clearance-*.json`)

What is pre-filled (facts on file only) and what the owner approves:
- **Copied from the eav draft:**
  - `schema`, `edition_slug`, `edition_id`, `source_revision_id`, `source_content_sha256`
  - `formats ["reader","audio"]`, `audio_sha256`, `timing_json_sha256`
  - `generators` (Indic Parler-TTS revision, Apache-2.0, job/chunk/redo ids), plus `cast`: the four voices from `timing.json` provenance `cast`/`unit_voices`
  - `dry_narration: true`, `music: null`, `narration_only_release`
- **`territories`:** `["IN","US","GB","SG","PH","TH"]` (the active whitelist).
- **`term_per_territory`:** from `docs/evidence/publication-clearance-<slug>-draft.json` `books.<slug>.territory_terms` (Monday-approved 26 Nov), keeping the six active codes with rule, source and expiry. For ক্ষুধিত পাষাণ, use the clearance record its live revision `335dd363` cites (`publication-clearance-kshudhita-pashan*.json`; confirm from the 27 Nov release notes).
- **`text_source_licence`:** the same record's `books.<slug>.text_source_licence` (Bengali Wikisource, CC BY-SA 4.0, attribution, contributors URL).
- **`cover_provenance`:** `{"ref": "library/intake/<slug>/cover_provenance.json", "sha256": <file sha>, "note": "the audio release reuses the edition's Monday-approved covers; no new artwork"}`.
- **Approval fields:** `owner_decisions` (both quotes verbatim), `status: "DRAFT_PENDING_OWNER_APPROVAL"`, `owner_approval: null`.

The owner approves, per title on the Monday page: offering this exact narration-only audio (the listed MP3 hashes) as Listen for this exact edition, in the six territories, on the stated term, licence and cover evidence. The 13 items appear as one clearance group, ticked and approved together or individually.

- [ ] **Step 1:** Write the 13 files with a short throwaway script in the scratchpad, never in the repo. Validate each against `check_record_complete` by running `$TEST operations.test_audiovisual_commands` plus a one-off `python manage.py shell -c` that imports `check_record_complete` and runs it on each doc. Apply it to a copy with `dry_narration` true; it must pass apart from approval.
- [ ] **Step 2: Commit** `git add docs/evidence/audiovisual-clearance-*-20261130.json && git commit -m "Listen narration-only: per-title audio clearance records for the Monday page (13 titles, pending owner approval)"`.
- [ ] **Step 3:** Open the PR, wait for CI to pass, merge, and deploy to Render. No migrations.
- [ ] **Step 4:** Run the Render job `python manage.py queue_intake_packets --dry-run`, then without `--dry-run`. It queues 13 pending clearance items. Note the job id.

### Task 8: Owner approval on the Monday page (OWNER)

- [ ] The owner opens the review page, reads each item (ref, title line, status, six territories, formats reader+audio) and approves it, or rejects it with a note. Nothing below runs for a title without its approved item.
- [ ] Root marks the item in `docs/OWNER_TASKS.md` with the decision time.

### Task 9: Stage, browser acceptance, publish, live check (Root)

**Files:**
- Create: `production/audiovisual/<slug>/maison/staged-<rev8>-ids.json`, `docs/evidence/publication-browser-20261130-<slug>-audio.json` (× 13)
- Modify: `docs/evidence/release-<date>-narration-only-listen.md` (new), `docs/OWNER_TASKS.md`

- [ ] **Step 1 (stage, production write):** Per approved title, run the Render job `python manage.py attach_audiovisual_audio stage <slug> --publisher 649b8725-9f77-4dfd-bad9-74eacd7a973c --bundle production/audiovisual/<slug>/maison/bundle --evidence docs/evidence/audiovisual-clearance-<slug>-20261130.json`. Record `revision_id`, `content_sha256`, the asset ids and the `evidence_ref` with its review item.
- [ ] **Step 2 (read-only):** Run `export_audiovisual_source <slug> --revision <staged id> --out …`. Save the ids as `staged-<rev8>-ids.json` in বিচারক's format.
- [ ] **Step 3 (replica browser acceptance, local only):** Use a local PostgreSQL replica with `MAISON_AUDIO`/`MAISON_FREE_ACCESS` on and local private storage, reproducing the live revision by `publish_cleared_editions import/evidence/publish`. Run the real `stage` with clone ids answered from `staged-<rev8>-ids.json`, exactly as the বিচারক report's `method`; the recomputed `content_sha256` must equal production.
  Chromium (Playwright), desktop 1440×900 and mobile 390×844, a verified adult **member** (non-staff), signed in, request territory **IN**, plus one run in **GB** set the way `web/test_free_pass.py` sets `request.territory`. Checks:
  - The title page shows **Listen** (`listen_edition`) and no "Listen sample" (no `preview_audio`: the evidence approves no clip).
  - `/en/listen/<edition>/` loads the player. The chapter MP3 answers 200/206 `audio/mpeg`, playback advances ≥3 s after play, and seeking to the middle works.
  - Switch to Read at that point lands on the paragraph `timing.json` maps to.
  - Every paragraph renders in order with its exact anchor and text. No horizontal overflow, no page or console errors.
  - Signed out, `/en/listen/<edition>/` redirects to sign-in with `return_to`.
  - The Reader preview is unchanged (same preview paragraphs as before).
  - A request territory of BR (deferred) gets the region-unavailable response.
  Write `publication-browser-20261130-<slug>-audio.json` with schema `earnalism.publication-browser-acceptance.v1`, `sha256` = staged `content_sha256`, `status`, `scope`, `checks.audio_playback: true`, and the other checks named as above.
- [ ] **Step 4:** Commit the reports and ids files, PR, CI, merge, deploy. `git commit -m "Listen narration-only: browser acceptance of the 13 staged audio drafts"`.
- [ ] **Step 5 (publish, production write):** Run the Render job `attach_audiovisual_audio publish <slug> --publisher 649b8725-… --browser-report docs/evidence/publication-browser-20261130-<slug>-audio.json` per title.
- [ ] **Step 6 (live check, read-only):** Run a Render job, as for বিচারক, that finds the live asset ready with prepared-audio evidence. A 120 s presigned R2 GET returns 206 `audio/mpeg` for two byte ranges, and the full bytes match `audio_sha256`. Signed out, the title page returns 200 and `/en/listen/<edition>/` redirects to sign-in.
- [ ] **Step 7:** Write the release notes (job ids, revisions, hashes, what is not certified: signed-in playback on production with a real member account). Update `docs/OWNER_TASKS.md`. `git commit -m "Listen narration-only: 13 titles live (release notes, owner tasks)"`.

## Who does what

- **Owner:**
  - Task 8, the Monday-page approval of the 13 audio clearance records.
  - Answers to O1–O7.
  - Any unit listen named under O5.
- **Root:**
  - Tasks 0–7 and 9, including every Render job (read-only exports, `queue_intake_packets`, stage, publish, live checks), deploys, replica browser tests and commits.
  - Root never writes owner approvals for these records (Task 6 path).
  - US$0 spend.

## Files touched and lane flags

- Shared with the audiovisual lane: `skills/earnalism-audiovisual/software/eav/cli.py` (2 hunks only) and `operations/management/commands/attach_audiovisual_audio.py`.
- Root-only:
  - `eav/narration_bundle.py`
  - `tests/test_narration_bundle.py`
  - `tests/test_skill_files.py`
  - `SKILL.md`
  - `references/publishing.md`
  - `.agents/skills/earnalism-audiovisual/**`
  - `queue_intake_packets.py`
  - `operations/test_*.py`
  - `docs/evidence/*`
  - `production/audiovisual/<slug>/maison/*`
  - `record.json`
  - `docs/OWNER_TASKS.md`
- **Not touched:** `web/`, `templates/`, `static/`, `library/`, `billing/`, `accounts/`. The Monday page shows the new items through the existing clearance group and `summary.title`.

## Open questions (not designed around)

- **O1. Monday approval as the audio approval.** `attach_audiovisual_audio` today requires `owner_approval` inside a non-DRAFT record. Task 6 extends D8 ("Monday-page approval unlocks publishing") to audio records. Is that acceptable, or should the owner approve each record in the session, as for বিচারক?
- **O2. No later replacement.** Once narration-only audio is live, the planned film-era narration-plus-score audio cannot replace it: `stage` refuses "replacing audio is not supported here". Does the owner accept narration-only as the lasting Listen audio, or should a reviewed replace path be designed later? That would be a design change.
- **O3. Public samples.** These 13 get no public "Listen sample" (`stage-preview`). Each clip needs its own owner approval naming its exact hash. Should previews come to a later Monday page?
- **O4. The audiobook profile.** The audiovisual lane's new `bundle-audio` default `--profile audiobook` adds spoken title/author/closing and sentence timing. The approved takes have none, so this plan pins the film-level master. Is the plain chapter master acceptable for this release?
- **O5. Suspect-truncated units.** If any title stops on suspect-truncated units, does "Approve all" (full stories listened to, "including the lines the check left as listen") count as having heard those exact units? Until the owner says so, root lists them and does not pass `--accept-qc`.
- **O6. Repository and image size.** About 450 MB of MP3 goes into git and the deployed image (বিচারক precedent; narration WAVs, about 5 GB, are already in git and not in `.dockerignore`). There is no cost, but say if the owner prefers a different handoff. That would need an `attach_audiovisual_audio` change.
- **O7. A doc mismatch noticed:** SKILL.md still states the Modal monthly cap as US$30, while AGENTS.md and OWNER_TASKS record US$42.50 since 29 Nov. It is not used here (no Modal), but should be reconciled by the audiovisual lane.

### Critical Files for Implementation
- /home/user/reo-earnalism-maison/skills/earnalism-audiovisual/software/eav/cli.py (lines 1085-1119 `_quality_gate`, 979-999 `_quality_state`, 3761-3955 `_qc_passed`/`cmd_bundle_audio`/`_write_audio_bundle`, 4497-4507 parser)
- /home/user/reo-earnalism-maison/skills/earnalism-audiovisual/software/tests/test_quality.py (`GateTests` fixtures to reuse)
- /home/user/reo-earnalism-maison/operations/management/commands/attach_audiovisual_audio.py (`check_approved`, `check_evidence`, `check_record_complete`, `stage`, `publish_staged`)
- /home/user/reo-earnalism-maison/operations/management/commands/queue_intake_packets.py and /home/user/reo-earnalism-maison/operations/review.py (`approved_for`, `queue`)
- /home/user/reo-earnalism-maison/docs/evidence/audiovisual-clearance-bicharak-20261128.json and /home/user/reo-earnalism-maison/docs/evidence/publication-browser-20261128-bicharak-audio.json (templates for record and report)

## Owner answers to the open questions (29 Nov 2026)

- **O1:** "Monday page". Task 6 stands.
- **O2:** "Add replace later". Ship narration-only now. A reviewed replace path (swap a live narration-only bundle for a score-mixed one, with its own clearance and browser acceptance) is a later design change for the owner's approval. It is not part of this plan.
- **Rulings (Claude, changeable):**
  - **O3:** no samples now.
  - **O4:** plain chapter master (`profile="film"`).
  - **O5:** a suspect unit comes to the owner to hear before its title is bundled; no `--accept-qc` without that.
  - **O6:** commit the bundles, following the বিচারক precedent.
  - **O7:** handed to the audiovisual lane.
