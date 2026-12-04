# Films for the live Read/Listen titles: Implementation and Production Plan

> **Superseded for films (amended 1 Dec 2026).** The owner's answer 2 on the episodic films design (30 Nov 2026) was "Switch now", recorded as: "paid film runs under the 29 Nov films plan pause, and anything that fits is reused. বিচারক gets a new episodic film on its ElevenLabs narration later." (`docs/OWNER_TASKS.md`, "Owner answers on the episodic films design").
> - This plan is **superseded for films** by `docs/superpowers/specs/2026-11-30-episodic-films-design.md` (design §9) and its plan `docs/superpowers/plans/2026-12-01-episodic-films.md`.
> - **Paid film runs under this plan are paused** until the episodic films pilot (that plan's Task 21) is owner-approved. Nothing below starts a paid stage.
> - **Reusable inputs carry over** at 0 CU, where they fit: the world bibles and their look-books (`lookbook-check`); anchor specs, peak lists and music briefs (for example `thakurda/specs/stills-film-01-anchors.json`, `peaks.json`, `music-film-01.json`); and stills already made and owner-picked, adopted with `eav adopt` where an approved shot plan matches (`references/film-recipe.md:343-363`, as cited in design answer 2).
> - **Not reused as they stand:** Parler-timed shot plans (for example `thakurda/specs/shot-plan-pilot/*`). They are re-timed on the owner-approved ElevenLabs narration, because their cut points sit on Parler's measured pauses.
> - The text below is kept unchanged as the record of this plan as approved.

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task by task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make one owner-reviewable audiobook film (stills with slow camera glides, Earnalism Voice narration, score, subtitles, film score ≥ 80) for every LIVE Read/Listen title that has none. These are the 13 recast Bengali Tagore stories, **The Hungry Stone** (edition `793553c3-b137-481d-9d27-8aa309a9373e`) and **The Selfish Giant** (edition `55a3f5e3-f713-40b2-a873-942cd97bb1b7`). বিচারক is done and is skipped. Films stay private until the owner reviews them. They reach the edition's Watch only after the owner approves, the title's video clearance exists, and the owner instructs it.

**Architecture:** This plan only RUNS `eav` (`skills/earnalism-audiovisual/software`) and writes per-title production data under `production/audiovisual/<slug>/specs/`: `world-bible.json`, the stills specs (FLUX prompts), `music-film-01.json` and shot-plan settings. It never edits the film/Watch modules (film, stills, clips, touchup, glide, cue, identitygate, orchestrate, calibrate). Those belong to the audiovisual lane (branch `claude/great-gates-tpoz8n`), and so does `production/audiovisual/bicharak/**`. A needed fix there is sent to that lane as a request.

**Tech stack:** `eav` CLI (Python 3, standard library plus ffmpeg), FLUX.1-schnell stills (Modal L40S), ACE-Step cues (Modal L4) or the VCSL editorial score ($0, local), and Wan 2.x clips on Colab only for peak beats. Modal is reached only through the integration line's `modal-jobs` workflow (`modal-request` → workflow → `modal-fetch` → `import`).

**Authority:** `AGENTS.md` (29 Nov amendment), `skills/earnalism-audiovisual/SKILL.md`, `references/film-recipe.md`, `docs/COORDINATION.md` and `references/modal-route.md` on `origin/claude/great-gates-tpoz8n`, and `docs/OWNER_TASKS.md` line 51.

## Owner decisions (binding, quoted)

- 29 Nov 2026 (docs/OWNER_TASKS.md): "**Films for every live Read/Listen title** … 15 titles (the 13 recast stories, The Hungry Stone and The Selfish Giant; বিচারক is done). Budget: **"Live titles first"** — November's remaining Modal allowance now, December's US$42.50 on these films, Aesop films move to January. **"Ask per title"** — a title whose film would take it past the US$6 lifetime cap comes to you with its exact figure first. Disk: "Yes, remove them"."
- 29 Nov 2026: the 13 recast narrations are owner-approved ("Approve all", commit 6a1ce22).
- 29 Nov 2026, film budget (COORDINATION.md "Go with C plus B"):
  - "**C: cheaper films.** Films are mostly slow camera glides over stills, with only a few animated (Wan) clips for key beats. Target cost is about US$1–2 a scene, or about US$20–40 a film."
  - "**B: Modal plus free Colab.** Modal is used within its caps: US$42.50 a month shared, and US$6 a title. Everything beyond those caps is finished on Colab's free monthly allowance, through one batched Codex prompt at a time. `eav orchestrate` routes jobs this way."
  - "**Owner gates are unchanged.** No title goes over its US$6 Modal cap without the owner's approval."
- 24 Nov 2026 (publishing.md on their branch): "Full films go to Maison from private R2 … replaces the earlier Cloudflare Stream route, which stays unprovisioned." "Full films are not posted to social platforms."
- Modal: US$42.50 a month shared by all sessions, US$6 per title lifetime, through the `modal-jobs` workflow only (AGENTS.md).

## Global Constraints

- **No GPU work before the audiovisual lane's PR into `claude/wonderful-bardeen-s9k90x` lands.** That PR brings:
  - the Modal guard port (cap read from rates.json: `modal_month_cap_usd` 42.5, `modal_title_cap_usd` 6);
  - the `film_clips`, `retouch` and `edit` request kinds;
  - the identity gate, cue feedback, `film --shots`, `plan-shots` and glide;
  - later, `eav orchestrate` and a "cheap film" plan-shots setting (Wan-clip budget per scene). Those two are not on their branch yet: they come after their autonomy Tasks 2–3.
  - Until it lands, our `eav/budget.py:31-32` enforces **US$30/month** (US$4.86 left in November) and US$6/title. Never work around either cap.
- **Phase 1 spends nothing:** no `job`, `modal-request`, Colab or provider call.
- **Lanes:** never edit `eav/{film,stills,clips,touchup,glide,cue,identitygate,orchestrate,calibrate}.py`, their templates, or `production/audiovisual/bicharak/**`. The shared core (`cli.py`, `budget.py`, `colab_jobs.py`, `importer.py`) is not edited by this plan either. Narration, voice and Modal-runner files belong to the integration line.
- **Spending:**
  - Every Modal job goes `modal-request <job> --root R --colab-units 0`. Root commits the request with the ledger and pushes the integration branch.
  - After each run: `modal-settle <job> --root R --usd <billed>`. At least weekly, and before each title's full stills set: `modal-reconcile --root R --usd <month to date> --month YYYY-MM`.
  - Requests run one at a time, and the next one for a title waits until the previous one is settled. The cap check counts every open pending row at its worst case.
  - Never split, shrink or lower a job to fit a cap (SKILL.md red flags). Over a cap, the job goes to Colab (B) or to the owner with the exact figure ("Ask per title").
- **Gates (never lowered):** narration score ≥ 80 (all 13 Bengali pass: 81.5–97.9), film score ≥ 80, `qc` pass, and the identity gate. The identity gate needs an `anchor_file {path, sha256, face_box}` for every character with `bible_refs`, else it reports `not_run` and fails `qc`.
- **Models:** FLUX.1-schnell, ACE-Step, VCSL and Wan 2.x only. No paid or credit-spending generator.
- **Privacy:** films stay private (private R2 and owner review). Reels and social only if the owner asks, and private staging first.
- **Commits:** root commits on `claude/wonderful-bardeen-s9k90x`. Subagents never commit or push. Messages end with the session attribution lines.
- `$EAV` = `cd skills/earnalism-audiovisual/software && python3 -m eav.cli`. `R` = `production/audiovisual/<slug>`. Rates: `--rates production/audiovisual/rates.json`.

## Dependencies on the audiovisual lane's branch (wait for their PR: yes)

| Feature | Needed for | Without it |
|---|---|---|
| Modal guard port (cap 42.5 from rates.json, fail-closed spend, `running_at`, `settled_at`) | every Phase 2 request | US$30 month cap; November would be capped at US$4.86 |
| identity gate (`identitygate.py`) and world-bible `anchor_file` | `qc` of every film with recurring characters | none: required for C+B films |
| glide, `plan-shots`, `film --shots`, cue feedback | C (glide-led films, a few Wan beats) | push-in-only films (the old recipe) |
| `film_clips` request kind | Wan peaks on Modal (optional) | Wan on Colab only (the default under B anyway) |
| `bundle-film`, `attach_audiovisual_film`, `private_r2_film` (Maison Watch from R2) | Watch attachment | films are produced and reviewed, not offered on Maison |
| `eav orchestrate`, "cheap film" setting | routing Modal vs Colab and the batched Codex prompt | manual routing by this plan's table |

## Measured basis for the estimates

- **FLUX stills on Modal L40S, measured runs:**
  - ক্ষুধিত পাষাণ: 138 stills, 1582 s, US$1.07.
  - বিচারক r6: 77 stills, 901 s, US$0.61.
  - বিচারক r7-candidates: 87 stills, 1240 s, US$0.84.
  - So a run costs ≈ **US$0.10 + 0.0078 × stills**. An 8-still anchor run costs about US$0.11–0.16.
- **Music (ACE-Step, L4):** US$0.11–0.17 per run. The allowance is US$0.30 (one run plus one fix). VCSL is US$0.
- **Stills count** = max(plan keyframes, measured narration seconds ÷ 15). The pacing check fails a still on screen for more than 20 s, and বিচারক's approved median is 16.2 s.
  - Measured narration (sum of imported WAVs; it includes redo takes, so it is an upper bound) runs 1.16–1.32 × the plan's estimate.
  - Replacements: 30% of the set in one job.
- **Worst-case pending row** = (deadline + 900 s) × US$0.000542 × 1.25.
  - deadline = (12·n + 1020) × 1.15.
  - Jobs over 3600 s are built as chunks.
  - Each request is checked as: title spent so far + this worst case ≤ US$6.
- **Under C, Wan peak clips:** 1–3 a film, on Colab (0.31 CU each, measured l4-balanced-v2: 500 s × 1.15). Modal only if the title's remaining cap covers the `film_clips` worst case.
- **Local disk per title:** about 0.26 GB stills, 0.35 GB music and 1.3 GB film folder (bবিচারক: mp4 228 MB; mix.wav, score.wav, mix.score-ducked.wav and narration.wav are about 1.1 GB).

## Per-title estimates and order

Spent = Modal to date (ledger, verified). Est. = stills, anchors, replacements and music on Modal. Peak = the largest "spent + worst case" any single request in the sequence will be checked against.

| # | Title (slug) | Narration (min, measured) | Scenes | Stills | Spent | Est. film (Modal) | Lifetime | Peak request check | Route |
|---|---|---|---|---|---|---|---|---|---|
| 1 | ক্ষুধিত পাষাণ (`kshudhita-pashan`) | 36 | 36 | 138 exist (+~44 replacements) | 2.02 | 0.44 | 2.46 | 4.77 | Modal; film from existing stills and music |
| 2 | ঠাকুরদা (`thakurda`) | 26 | 28 | 106 | 0.66 | 1.74 | 2.40 | 3.45 | Modal |
| 3 | শাস্তি (`shasti`) | 32 | 35 | 128 | 0.82 | 1.96 | 2.78 | 3.85 | Modal |
| 4 | দিদি (`didi`) | 34 | 35 | 136 | 1.10 | 2.04 | 3.14 | 4.21 | Modal |
| 5 | আপদ (`apad`) | 32 | 32 | 127 | 1.29 | 1.95 | 3.24 | 4.31 | Modal |
| 6 | মানভঞ্জন (`manbhanjan`) | 32 | 30 | 128 | 1.98 | 1.96 | 3.94 | 5.01 | Modal |
| 7 | মধ্যবর্তিনী (`madhyabartini`) | 39 | 42 | 158 | 1.59 | 2.27 | 3.86 | 4.94 | Modal |
| 8 | প্রায়শ্চিত্ত (`prayashchitta`) | 41 | 41 | 164 | 1.19 | 2.33 | 3.52 | 4.60 | Modal |
| 9 | নিশীথে (`nishithe`) | 42 | 40 | 168 | 1.29 | 2.37 | 3.66 | 4.74 | Modal |
| 10 | প্রতিহিংসা (`pratihingsa`) | 44 | 42 | 175 | 1.89 | 2.44 | 4.33 | 5.41 | Modal; little room for fixes |
| 11 | অতিথি (`atithi`) **FLAG** | 50 | 45 | 201 (2 chunks) | 2.71 | 2.70 | 5.41 | chunk 2 ≈ 6.11 → refused | Modal chunk 1, then Colab or ask |
| 12 | সমাপ্তি (`samapti`) **FLAG** | 64 | 58 | 256 (2 chunks) | 2.06 | 3.26 | 5.32 | chunk 2 ≈ 6.08 → refused | Modal chunk 1, then Colab or ask; VCSL score |
| 13 | মেঘ ও রৌদ্র (`megh-o-roudra`) **FLAG** | 73 | 72 | 293 (2 chunks) | 1.92 | 3.63 | 5.55 | chunk 2 ≈ 6.11 → refused | Modal chunk 1, then Colab or ask; VCSL score |
| 14 | The Selfish Giant (new root) | ~12 (est.) | ~10 | ~50 | 0 | narration ~0.6 + film ~1.0 | ~1.9 | <3 | Modal, after narration approval |
| 15 | The Hungry Stone (new root) | ~40 (est.) | ~36 | ~160 | 0 | narration ~1.8 + film ~2.4 | ~4.2 | ~5 | Modal, after narration approval |

- **Total Modal:** about US$35. November has US$17.36 (only after the guard port merges) and December US$42.50 (shared with the audiovisual lane's বিচারক remix and any other session).
- **November plan (≈ US$10):** row 1, then 8-still anchor runs for rows 2–6, then full sets for rows 2–6 in order. Stop at about US$1.50 left in the month: a run that may spill into December is checked against both months.
- **December:** rows 7–15, with replacements and Wan-on-Colab peaks for rows 1–6.
- **"Ask per title":** rows 11–13 come to the owner with the exact figure from `modal-request`'s refusal before any Modal spend past US$6. Any title whose replacement round would cross US$6 also goes to the owner, and its overflow goes to Colab (B).
- Under C the US$20–40 a film target is the ceiling for all compute together (Modal plus Colab), not a Modal spend. These films sit well under it because they are still-and-glide films with 1–3 Wan beats.

## Phase 1: per-title data, no spend (now)

### Task 1: English roots (Root, needs the server)

**Files:** create `production/audiovisual/the-hungry-stone/` and `production/audiovisual/the-selfish-giant/` (`source.json`, `record.json`, `plan.json`).

- [ ] **Step 1:** On the server (root, read-only DB access), export each source:
  - `python manage.py export_audiovisual_source <slug> --out src-<slug>.json`
  - Confirm edition ids `793553c3-…373e` and `55a3f5e3-…b7b7`, `public_domain_evidence` true, language `en`, and the text hash.
- [ ] **Step 2:** `$EAV init src-<slug>.json --root R --slug <slug>`, then `$EAV plan --root R`, then `$EAV status --root R`. Read the flags; a series is flagged past 40 min.
- [ ] **Step 3:** Cast. Write `specs/cast.json` from `references/voices-en.json` and `expressive-en.json` (narrator `en_tisha::story`, character voices from the roster only; `eav audition` only when the owner asks).
  - The Hungry Stone keeps the same characters as ক্ষুধিত পাষাণ: narrator, relative, storyteller, Meher Ali, the Persian woman.
  - The Selfish Giant: the Giant, the children, the little boy.
- [ ] **Step 4: Commit** `git add production/audiovisual/the-hungry-stone production/audiovisual/the-selfish-giant && git commit -m "Films for live titles: init and plan The Hungry Stone and The Selfish Giant (English)"`
- **Gate:** English narration (Phase 2, Task 6) needs score ≥ 80 and the owner's listen before any film spend.

### Task 2: World bible, stills spec and music brief per title (one subagent per title, creative)

**Files per title (R = `production/audiovisual/<slug>`):**
- Create: `R/specs/world-bible.json` (ক্ষুধিত পাষাণ: modify the existing one).
- Create: `R/specs/stills-film-01-anchors.json` (8 items: the 2–3 anchor stills per recurring character plus key places).
- Create: `R/specs/stills-film-01.json` (one item per key `<scene_id>-<k>`; count from the table).
- Create: `R/specs/music-film-01.json` (ACE-Step brief, `"lyrics": "[instrumental]"`, cues spread like ক্ষুধিত পাষাণ's), or `R/specs/score-route.json` recording VCSL for rows 12–13.
- Create: `R/specs/peaks.json`: the 1–3 beats where motion carries the story (a scene id and a one-line reason each), for the "cheap film" plan-shots setting when it lands.

**What the subagent reads (all of it, before writing):**
1. `R/source.json` (the full story text). It reads the whole work: speakers, turns, reveals, ending.
2. `R/plan.json` (scene ids, blocks, keyframes) and the measured narration length per scene where `timing.json` or imported narration allows. Each scene gets keys up to ⌈measured scene s ÷ 15⌉; stills on screen stay between 2.5 and 20 s.
3. `R/specs/cast.json` (who speaks, recurring characters).
4. `skills/earnalism-audiovisual/references/film-recipe.md` §§2–4, 7: the style clause at the front of every prompt, fixed character signatures word for word, exclusions said positively, keys `<scene_id>-<k>`, 1344×768, a seed family per character.
5. The approved reference: `production/audiovisual/bicharak/specs/world-bible.json` and `stills-film-01-r7.json` (read only), and the identity-gate contract (`anchor_file`, `bible_refs`) in `identitygate.py` on `origin/claude/great-gates-tpoz8n` (read only).
6. `skills/earnalism-audiobook-score` for the music brief. No drums or vocals under narration.

**Rules:**
- Every prompt shows what the text says at that beat and never contradicts it.
- Period: Bengal in the 1890s–1900s for the Tagore stories. The Selfish Giant: a Victorian English garden, children, seasons.
- Characters with `bible_refs` list the anchor key they will come from. `anchor_file` is filled in Phase 2 after the anchor import, because it needs a real file, sha256 and face_box.
  - ক্ষুধিত পাষাণ already has imported stills, so its subagent fills `anchor_file` now from `stills/stills-kshudhita-film-01-r2/` (path, sha256, face_box measured on the file).
- The subagent never runs `job` and never writes a `compute` block (it is derived).

- [ ] **Step 1:** Dispatch one subagent per title, at most 4 at a time, in table order. Each writes only its own `R/specs/`.
- [ ] **Step 2: Mechanical check (Root).**
  - JSON validates.
  - Keys equal the plan's scene ids with k = 1..n.
  - No prompt names an excluded thing ("no text", "watermark", "modern").
  - Every character sheet appears word for word in its prompts.
  - Item counts match the table.
  - `$EAV status --root R` shows no error.
- [ ] **Step 3: Review gate (per title, before any spend).** A fresh reviewer subagent reads the story and the spec. It checks every prompt against its beat (contradictions, period errors, identity drift in the wording, missing characters), and checks the music brief against the story's turns. Findings are fixed by the author subagent. The spec is frozen when the reviewer passes it.
- [ ] **Step 4: Commit per title** `git add production/audiovisual/<slug>/specs && git commit -m "Films for live titles: <title> world bible, stills spec, music brief (reviewed, no spend)"`

### Task 3: Phase 1 hand-off (Root)

- [ ] **Step 1:** Message the audiovisual lane: the 15 titles are ready, plus the requests listed below. Ask them to tell this lane when their PR lands.
- [ ] **Step 2:** Update `docs/OWNER_TASKS.md` with the per-title table and the three flagged titles.
- [ ] **Commit** `git commit -m "Films for live titles: Phase 1 complete; Phase 2 waits for the audiovisual PR"`

## Phase 2: runs (after the audiovisual PR merges into our branch)

### Task 4: Preflight (Root)

- [ ] **Step 1:** `git log` shows their PR merged. `production/audiovisual/rates.json` has `modal_month_cap_usd` 42.5 and `modal_title_cap_usd` 6. Run the full eav suite: `python3 -m unittest discover -s skills/earnalism-audiovisual/software/tests -t skills/earnalism-audiovisual/software` PASS.
- [ ] **Step 2:** Run `$EAV modal-reconcile --root production/audiovisual/thakurda --usd <November bill> --month 2026-11` with the owner's billed month-to-date from the Modal usage page. The owner confirms the workspace spend limit is ≤ US$42.50.
- [ ] **Step 3:** For each title, `$EAV status --root R` and record its `Next:` line and its Modal title spend. They should match the "Spent" column.

### Task 5: Per-title pipeline (repeat per title, in table order; one title at a time on Modal)

Steps are mechanical unless marked creative. Each step follows the CLI's `Next:` line, and a non-zero exit is a decision, not a glitch.

1. **Anchors (mechanical):**
   - `$EAV job stills --film 1 --spec R/specs/stills-film-01-anchors.json --rates production/audiovisual/rates.json --root R`
   - `$EAV modal-request <job> --root R --colab-units 0`; root commits the request with the ledger and pushes the integration branch.
   - The workflow runs. Then `$EAV modal-fetch <job> --root R`, `$EAV import <job> --root R`, and `$EAV modal-settle <job> --root R --usd <billed>`.
2. **Anchor review (creative, then owner checkpoint A for the first title only):** look at each anchor. Fill `anchor_file {path, sha256, face_box}` for every character in `world-bible.json`. Commit `"<title>: anchors imported, anchor_file recorded"`.
3. **Full set (mechanical):** `job stills --film 1 --spec R/specs/stills-film-01.json` → `modal-request` → fetch → import → settle. For chunked titles, one chunk at a time, settling in between. A refusal (exit 3) stops that title: record the figure and route per B or "Ask per title".
4. **Still review (creative):** check anatomy, identity drift, stray text and continuity against the text. Fix only the failing keys:
   - a new small replacement stills job with new prompts and seeds;
   - or `retouch <key> --film 1 --region … --reason …` for small defects ($0).
5. **Music (mechanical):** `job music --film 1 --spec R/specs/music-film-01.json` → `modal-request` → fetch → import → settle. Rows 12–13 use the VCSL route ($0, local).
6. **Shots (creative, under C):** `plan-shots` per scene with the "cheap film" setting once it lands. Glides by default. The Wan beats from `peaks.json` are built as `film_clips` for Colab (B), unless orchestrate shows the title's remaining Modal cap covers the worst case. Colab work is booked before it runs and goes into the one batched Codex prompt.
7. **Film (mechanical):** `$EAV film --film 1 --root R --logo <approved lockup> --end-card <approved END> --cues-job <music job>` (or `--score-route vcsl`), plus `--shots` once available. It prints the advisory film score.
8. **Film score (gate ≥ 80):** `$EAV film-score 1 --root R`. Fix the findings without being asked (`regenerate_still:<key>`, remix, retime, rerender), then `film` again.
9. **QC:** `$EAV qc --root R`. It needs a film score ≥ 80 for this exact mp4 and the identity gate run (not `not_run`). Look at the contact sheet.
10. **Owner checkpoint B (per title):** deliver for review (Task 7). Record the owner's words in `R/deliverables.json` status.
11. **Reels and social:** only if the owner asks, and private staging only.
12. **Commit per title** (specs, record, ledger, quality and deliverables; media is gitignored): `"Films for live titles: <title> film-01 assembled, film score <x>, qc pass, sent for owner review"`

### Task 6: English narration (The Selfish Giant first, then The Hungry Stone)

- [ ] Run `$EAV job narration --root R --rates production/audiovisual/rates.json`, then `modal-request`, `modal-fetch`, `import` (it scores the narration) and `modal-settle`.
- [ ] Run `$EAV score <job> --root R --rates … --redo` until the score is ≥ 80; a unit is redone at most 3 times.
- [ ] **Owner checkpoint:** the owner listens and approves. Then Task 2's specs for that title are frozen and Task 5 runs.
- [ ] **Commit** `"<title>: English narration, score <x>, owner approved <date>"`

### Task 7: Delivery for review, Watch attachment and disk release (Root)

- [ ] **Review copy:** upload `film-01.mp4` and `film-01.srt` to the private bucket `reo-earnalism-maison-private` under `deliverables/<slug>/<date>/`, as বিচারক was done. Write `R/deliverables.json` (schema `earnalism.deliverables.v1`, sha256 and bytes per file, read back and verified). Send the owner a short-lived private link. There is no upload command on our line: use the audiovisual lane's route, or ask them for one (request below).
- [ ] **Watch (only after owner approval and instruction):**
  - `$EAV bundle-film --root R --film film-01 --unit-id <Maison unit UUID> --out <dir>`;
  - draft the title's `video` clearance evidence (owner approves it, never Claude);
  - root stages with `attach_audiovisual_film stage`, and later `publish` only on the owner's instruction naming the destination.
  - This requires the R2 film delivery path (`private_r2_film`, player, grant) to be merged and deployed.
- [ ] **Disk release (after the deliverable is verified in R2, `qc` passed and the owner approved):**
  - Delete `R/film/film-01/{mix.wav,score.wav,mix.score-ducked.wav,narration.wav}` (gitignored, rebuilt by `film`), about 1.1 GB.
  - Keep the mp4 until it is staged on Maison, then delete the local copy; it is in R2.
  - Keep `timing.json`, `quality/`, `record.json` and stills until the owner's final approval, then delete the stills folders, which can be fetched again from the job's R2 prefix.
  - Check `df -h` before every film: stop below 8 GB free.

## Requests to the audiovisual lane (not edited here)

1. Land the PR (guard port, kinds, identity gate, glide, `plan-shots`, `film --shots`, `bundle-film`, Watch from R2), then orchestrate and the "cheap film" setting.
2. The identity gate needs a real anchor still, so `anchor_file` can only be filled after the anchor stills job: confirm that this sequence (anchor job → `anchor_file` → full set) is the intended one.
3. A supported command to upload a reviewed film deliverable to private R2 with read-back verification, as বিচারক's `deliverables.json` was. Delete-after-upload stays with root.
4. Update our SKILL.md and `publishing.md` wording ("Maison video stays held (Stream cost)") to the 24 Nov R2 decision when their branch merges.
5. Confirm the size figure: publishing.md says the বিচারক film is "about 13 MB", but `deliverables.json` records 238,833,515 bytes. This matters for R2 storage across 15 films (about 4–5 GB).

## Open questions for the owner

1. **Flagged long titles:** অতিথি, সমাপ্তি and মেঘ ও রৌদ্র cannot finish their stills on Modal under the worst-case rule. Finish them on Colab (B), or approve a figure above US$6 per title?
2. **Score route for the long titles:** VCSL ($0) instead of ACE-Step for সমাপ্তি and মেঘ ও রৌদ্র to save money, or ACE-Step for all, matching বিচারক?
3. **Watch on Maison:** approve per-title `video` clearance and the deploy of the R2 film delivery path? Video on Maison needs no Stream cost now, but R2 storage of about 4–5 GB may pass R2's free 10 GB along with the other media.
4. **English narration:** the cast and voices for The Selfish Giant and The Hungry Stone, from the `voices-en.json` roster only, with an audition only if the owner wants one.
5. **November window:** start Phase 2 on 30 Nov if the PR lands in time? Otherwise all spend moves to December and January.

### Critical Files for Implementation
- /home/user/reo-earnalism-maison/skills/earnalism-audiovisual/SKILL.md
- /home/user/reo-earnalism-maison/skills/earnalism-audiovisual/references/film-recipe.md
- /home/user/reo-earnalism-maison/production/audiovisual/allowance-ledger.json
- /home/user/reo-earnalism-maison/production/audiovisual/rates.json
- /home/user/reo-earnalism-maison/production/audiovisual/kshudhita-pashan/specs/world-bible.json (the model for the other titles' bibles; also origin/claude/great-gates-tpoz8n:production/audiovisual/bicharak/specs/world-bible.json for the `anchor_file` form)

## Owner answers to the open questions (29 Nov 2026)

1. **Long titles:** "Allow up to US$7". The Modal lifetime cap is US$7 for অতিথি, সমাপ্তি and মেঘ ও রৌদ্র; US$6 for every other title.
3. **Watch:** "Yes, on Watch". After the owner approves a film, it gets its own `video` clearance for owner approval, and is then staged and published on the title's Watch.
- **Rulings (Claude, changeable):**
  - **2. Score route:** ACE-Step where the title stays within its cap, otherwise VCSL.
  - **4. English voices:** from `voices-en.json`, picked by Claude; the owner hears the result.
  - **5. November window:** Phase 2 starts as soon as the audiovisual PR lands.
