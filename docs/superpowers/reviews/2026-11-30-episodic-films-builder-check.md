# Builder check: episodic films design (draft c3dffde2)

Audiovisual lane, read-only. Draft: `origin/claude/wonderful-bardeen-s9k90x:docs/superpowers/specs/2026-11-30-episodic-films-design.md` (cited as `draft:N`).
Code: HEAD `59fb74e3` on `claude/great-gates-tpoz8n` (contains PR #91). `eav/` means `skills/earnalism-audiovisual/software/eav/`.
Note: the draft cites eav line numbers from `b00548a` on the integration line. Several have moved on HEAD, for example the film-score skip of `--shots` (now `cli.py:1794-1796`) and the frame-aligned starts (now `cli.py:5976`). The shot encode is CRF 15 (`film.py:500,521`), not CRF 16 (`draft:485`).

---

## 0. Blockers (answer or fix before a plan can be written)

**B1. The regenerate loop needs fix ids that only the owner may name.**
- The draft runs regeneration as an automatic loop: "Regenerate: a new stills or film_clips fix job (-rN)" (`draft:242`). Spending stops only when the reserve is spent (`draft:284`).
- The binding rules say otherwise:
  - "A re-run needs the owner first and a new fix id" (`SKILL.md:147`).
  - Orchestrate holds a used id for the owner: "a fix id needs the owner (the orchestrator never names an -rN fix)" (`eav/orchestrate.py:504-507`; legacy ids too at `:500-503`).
  - The owner's 30 Nov decision 2 is "redrawn on its own (a recorded -rN fix job)" (`parler-scene-voice-design.md:134-135`). It does not say who names the id.
- A precedent points the other way. The film-score row says "Fix the findings … yourself, without waiting to be asked: a new stills job for each regenerate_still" (`SKILL.md:155`).
- Without a ruling, each redo waits on the owner, so the "loop" is a queue.

**B2. The reserve and the worked check assume film-wide batched jobs that the build does not make.**
- `film-estimate` prices a whole film's stills as about 4 chunked jobs and its film_clips as about 4 sessions, batched across scenes (`eav/filmestimate.py:35-90`). The US$17.61 / 16.8 CU figure depends on that.
- Orchestrate builds one job per scene, with id `<slug>-<kind>-<scene>` (`eav/orchestrate.py:291-295,475-517`). A job spec binds exactly one `"scene"` (`eav/cli.py:3412-3414,3479-3480`).
- The PR #91 spec itself says per-scene pricing is "about twice as high" (`parler-scene-voice-design.md:89`). Each scene's job pays its own set-up. For stills that is decode 900 s + export 120 s + gate set-up 300 s ≈ 0.71 CU on an L4. For film_clips it is decode 900 s + export 120 s ≈ 0.68 CU (`production/audiovisual/rates.json:12-19,61-69`). The draft says about 0.5 CU (`draft:282`).
- **Redo cost.** The draft batches redo rounds per film into "2–3 set-ups" (`draft:282-283`). A film-wide fix job would need:
  - a new multi-scene job shape, because specs and the R11 check bind one scene;
  - a new naming rule, because a fix lineage is per base job (`eav/budget.py:1007-1083`; `cli.py:430-446`).

  With per-scene fix jobs, 30 % failing spread over 28 scenes × 2 rounds is about 40–56 fix jobs × about 0.7 CU, or about 30–40 CU of redo for ঠাকুর্দ্দা. That is far past the 4.2 CU reserve and close to the 60 CU title cap.
- **The মেঘ ও রৌদ্র check is wrong.**
  - The draft subtracts the Modal share from the title CU cap ("leaves about 51 CU on Colab, within its 60 CU", `draft:285`).
  - The code charges the whole film's CU against the title cap, Modal jobs included (`eav/cli.py:9049-9054`, `_cu_over`).
  - So the batched figure is 46 + 11.5 = 57.5 CU of 60, before music or any earlier spend. At per-scene pricing it is over the cap.

**B3. Nothing enforces the reserve, and `film-estimate` does not price it.**
- **The figure the owner records omits the reserve and the redo budget.** The owner records a decision with `film-estimate --record` (`eav/cli.py:9098-9140`). The decision binds the sha256 of the estimate dict (`film_estimate_decided`, `eav/cli.py:9143-9152`). That dict has no reserve and no redo budget.
- **The hold stops nothing after the first pass.** The hold compares `est.usd − own` with the Modal room left (`eav/orchestrate.py:574-577`). Once the first pass is spent, `own` grows and the hold passes, whatever the redo spends.
- **No check runs on the fix jobs either.** `-rN` fix jobs are never orchestrate builds, and `job` checks only the caps (`SKILL.md:146`).
- **So the "exact figure first" rule needs three things:**
  1. a reserve line inside the estimate dict, and so inside its sha256;
  2. a guard in `job` and orchestrate that refuses a film-kind fix job once the film's own spend plus the job would pass the recorded figure plus the reserve;
  3. a per-title record of redo spend.
- Without these, the draft's "never asks for more money by itself" (`draft:284`) is not code.

**B4. The Wan take count is undefined.**
- The estimate prices 1 take per Wan clip (`eav/filmestimate.py:50-69`: one item per clip, seed 0).
- The recipe budgets "2–3 seeds per action shot" (`film-recipe.md:257`).
- The draft adds "at most 1 extra take beyond the seeds the plan budgets" (`draft:248`).
- The owner's "1 candidate per shot" covers stills only (`parler-scene-voice-design.md:134`).
- So the Wan cost in the owner's figure could be 1 take, or 2–3, or up to 4. A ruling is needed before the reserve can be priced.

**B5. Not-run gates must stay a block.**
- The draft maps "a gate not run" to `review` ("a person looks", `draft:226,244`).
- When the identity gate is `not_run` (missing weights, no `anchor_file`, a changed anchor), it fails qc for the whole scene (`eav/identitygate.py:20-23`; `cli.py:5915-5916,7192-7193`). The same holds for any gate `not_run` (`SKILL.md:150`). A person looking cannot substitute for it.
- `shot-score` must propagate `not_run` as blocked, never as "review, 10 of 20".
- "Identity N/A for a shot with no person" (`draft:217`) must key on the plan's `bible_refs`, as `_scene_identity` does (`cli.py:5638-5642`). It must not key on "no face found", which the gate scores as review (`identitygate.py:18-20`). Otherwise a missing face scales the shot up to 100, which is gaming the score.

---

## 1. Buildability (eav work)

| Draft item | Exists today? | What must change | Size |
|---|---|---|---|
| **`episodes --plan`**: partition into 150–360 s runs of whole scenes, acts from পরিচ্ছেদ headings, a DP around 240 s (`draft:161-172`) | Partly. The scene plan, per-scene timing (`scene-timing`, `cli.py:8645`), heading recognition (`film._is_heading`, `film.py:1027`) and `scene_frames` (`film.py:1148`) exist. | New `eav/episodes.py`: the DP, act merging, the `episode_end` flag and `episodes.plan.json`. A `cli.py` command. Status and orchestrate stage order. It needs every scene timed first, as the estimate hold already does (`orchestrate.py:566-572`). | M |
| **Episode cue list in the cut**: `film --shots` writes `film.episodes.json` (`draft:345-346`) | The frame-aligned starts exist (`cli.py:5976`), and so does `TITLE_S` (`film.py:442`). | Write the JSON from the approved plan and the starts. `end_ms` of the last episode must equal `film_bundle`'s `round(format.duration*1000)` (`film_bundle.py:78`), or attach refuses it. Recap spans snapped to shots and clauses. | S |
| **Bundle pair** `episodes` / `episodes_sha256` (`draft:347`) | No. eav `bundle-film` writes only mp4, vtt and `film.json` (`film_bundle.py:63-84`). It writes **no timing pair either**: the "precedent" is attach-side only, and eav has no writer for `film.timing.json` on either branch. | Optional pair in `film_bundle.build` and `cmd_bundle_film` (`cli.py:7861`). | S |
| **`shot-score`** (0–100, six components, sha-bound `quality/shots/<scene>.json`, `draft:208-226`) | No. The inputs exist separately: stills-gate `gate.json` (GPU, recorded), `face.json`, `motion.json`, the identity JSON, and the film_quality thresholds. | New `eav/shotscore.py`. The pieces: per-shot media resolution before assembly (picks) and after it (`face_media`, `cli.py:6026-6027`); identity and face runs on picks before `film --shots` (`_scene_identity` already accepts "the current picks", `cli.py:5629-5631`); the sharpness median over the picks, not the cut; plan-cut sync; a schema and reader for the adherence review JSON; the N/A and not_run rules (B5); calibration hooks. | L |
| **Regenerate below 75, capped rounds, reserve** (`draft:234-249,266-289`) | No. Narration has the pattern (`quality.py:32-34,224-240`, `cmd_score --redo` at `cli.py:1615-1636`); stills have nothing like it. | A per-key redo-round counter for stills and Wan takes. Fix-spec generation (new seed, changed prompt) from the score. Film-wide batching across scenes (B2), or per-scene fix jobs. The reserve guard (B3). Lowest-score-first order. Modal-first then Colab inside the caps. Touches the shared core: `cli.py`, `budget.py`, `colab_jobs.py`. | L |
| **`film-estimate` prices the reserve** (`draft:275-276`) | No (`filmestimate.py:92-114`, `cli.py:9056-9072`). | Add a `reserve` and a `redo_budget` (stills rounds, Wan takes) to the dict, so the sha binds them. Print them in the estimate line and the owner hold. Price at per-scene or batched jobs, whichever the build really does (B2). | S–M |
| **`episodes --score`** E1–E4 (`draft:251-264`) | No. | New code over the cut, the plans and the reviews. E2 is always met: every scene must have an R3 peak (`shotplan.py:371-383`), and any episode of 150 s or more holds a whole scene, so E2 is 25 free points. Reweight it or drop it. | M |
| **`film-score` on `--shots`** (`draft:368-378`) | No. The gate filters `mode == "shots"` out (`cli.py:1794-1796`). `score_film` expects `timing.json`, `narration.wav` and the film's stills (`cli.py:1700-1711`; `film_quality.py:284-341`). | `film --shots` writes `timing.json` (it builds `timing` in memory, `cli.py:5978-5982`). A shots mode in `score_film`: media from `face_media` (Wan clips as well as stills), 24 fps for delivery (`film_quality.py:581`), R1/R2 pacing in place of the 20 s / 2.5 s spans (`:86-87`), and a duration rule with title, credits and END. **Freeze check:** `motion: "static"` shots will trip `freezedetect` at 2.5 s (`film_quality.py:71-72`, "zoompan stills always move"); static shots need an exemption. **Intelligibility:** there is no film-level `narration.wav` (scene voices are separate), so intelligibility is unmeasured until a joined voice track is written. Lift the filter in `_film_score_gate`. | M |
| **`episode_end` peak at 75–85 % in `plan-shots`** (`draft:259,386`) | R3 70–85 % exists (`shotplan.py:56,375-378`). | Read the episode plan in `check`. Re-partitioning changes which scenes are `episode_end`, and `require_approved` never re-judges an approved plan (`shotplan.py:31-33`). So decide whether this is a plan refusal or a score item (Q5). | S |
| **`episodes --approve --by --quote`** (`draft:396-404`) | The pattern exists (`film-estimate --record`, `cli.py:9100-9140`). | An owner event bound to the mp4 sha, the episodes sha, the shot-score report sha and the episode-score sha. Orchestrate refuses `--by`. | S |
| **Stage order in orchestrate** (`draft:382-394`) | Partly (`orchestrate.py:475-541`). | New states: `episodes_plan`, `shot_score`, `redo`, `episodes_score`, `episodes_approve`. The hold has to span the redo phase. | M |

**Rough total: L overall.** About 11 items: 3 L (shot-score, the redo loop with its reserve and batching, and B2's batching decision), 4 M and 4 S. Most of the risk and size is in the redo loop, which touches the shared core (`cli.py`, `budget.py`, `colab_jobs.py`).

---

## 2. Contradictions with binding rules

| Rule | Draft | Verdict |
|---|---|---|
| **R1–R3** (`cinematic-film-design.md:221-228`, `shotplan.py:336-383`) | Kept. It adds E1 "first cut by 5 s" (`draft:257`) and E3 "peak at 75–85 % on `episode_end` scenes" (`draft:259`). | No conflict while both are score-only. As a **hard** `plan-shots` check (`draft:386`), E3 can make a scene infeasible. Cuts sit only at measured pauses (`parler:64-68`), and the peak must land on its key words (`cinematic:124`). Then the scene either cannot be an episode end or must be re-split. |
| **R12** (`shotplan.py:53,384-388`) | Wan redo is "1 extra take" of the same shot, and the fallback is "re-plan as a glide". | Compatible. No new Wan shots. |
| **1 candidate per shot** (`parler:134-135`, `COORDINATION.md:87,93-94`) | Kept (`draft:271-274`). | Consistent. The draft's text "a title not on Parler defaults to 3" (`draft:273`) matches the code (`cli.py:8960-8976`, `film-recipe.md:163-165`). COORDINATION says 1 candidate applies to **every** film. The default is stale, but in practice the scene-voice manifest flips it to 1 before any build. Low risk. |
| **Per-title and monthly caps** (`rates.json:76-81`; `budget.MONTH_CAP` 100; title-caps 60/100) | "Never past any cap" (`draft:277-278`). | The intent holds, but the arithmetic does not (B2: per-scene set-ups, the মেঘ ও রৌদ্র title-cap error, the 0.5 vs 0.71 CU set-up). The worked check uses about 280 shots, but PR #91 measured **345** shots for ঠাকুর্দ্দা (`parler:13,51`); the US$17.61 figure is for 345. |
| **film-estimate hold: an exact figure before any GPU job** (`parler:95-101`; `orchestrate.py:544-588`) | The reserve is "shown to the owner with the estimate" (`draft:276`). | **Not built** (B3). The estimate also excludes music (`cli.py:9067`) and prices the R1-minimum plan, not the approved plan ("a larger approved plan may cost more"). E1's extra opening shots add shots that are not priced. `film-estimate` **must** price the reserve and the redo budget into the hashed figure. |
| **"-r1 means a fix"** (`SKILL.md:147`; `budget.py:1009-1014`; `cli.py:430-446`) | Automatic `-rN` fix jobs, batched per film. | Conflicts on two points. **Who names the id** (B1). **Lineage:** a cross-scene redo job has no single base job, so it would be either a first attempt named like a fix, or a new naming rule. |
| **3-round redo cap** (narration `quality.MAX_REDO_ROUNDS = 3`, `quality.py:34`; "after 3 failed takes … ask the owner", `SKILL.md:152`) | Stills: 2 redo rounds (3 images in all). Wan: 1 extra take. | Within the cap (3 images = 3 takes). `draft:249` calls this parity with narration's 3 redos; it is stricter, which is fine, but say so. No per-key counter exists for stills yet (§1). |
| **Never change the source text** (`SKILL.md:169`; `parler:7`) | Anti-goal kept (`draft:65`). Names use the book's words. The recap replays a span of the film in the player. | No conflict. The recap is player-only and the mp4 still speaks each unit once. |
| **Identity gate `not_run`** (`identitygate.py:20-23`; `cli.py:7192`) | "Unmeasured → review" (`draft:226`). | Conflict (B5). |
| **Lanes** (`COORDINATION.md:11,24-26`) | Root edits `SKILL.md` and `film-recipe.md` (`draft:450,457-466`). | COORDINATION calls great-gates the "audiovisual and **skill** lane". Agree who edits the skill docs (Q6). |

**Spend answer.**
- As specified, the regenerate loop fits the caps only if two things are true: redo jobs are batched across scenes (2–3 set-ups per film), and the first pass really costs the batched estimate. Neither is true of the code today.
- With per-scene jobs, ঠাকুর্দ্দা's redo alone is about 30–40 CU against a 4.2 CU reserve, and মেঘ ও রৌদ্র passes its 60 CU title cap.
- `film-estimate` must price the redo budget up front: the reserve, the still rounds and the Wan takes, inside the hashed figure. Otherwise the owner's "exact figure first" rule is broken by construction.

---

## 3. What the score needs that doesn't exist yet

**Automatic, CPU, free today** (these need wiring only):
- **Identity gate:** OpenCV YuNet and SFace, CPU (`identitygate.py:1-25`). Runs on picks via `_scene_identity`. The SFace cosine is advisory.
- **Face gate:** OpenCV, CPU, no model (`facegate.py:1-30`). Pupils, asymmetry, glow, morph.
- **Motion gate:** ffmpeg and numpy, CPU (`motiongate.py:1-20`). Wan takes only.
- **Technical:** Laplacian sharpness, upscale and crop (`film_quality.py:78-84`), on CPU.
- **Sync:** cut-in-pause and cue tolerance (`film_quality.py:52-54`). Before assembly this is mostly guaranteed by construction, because `shotplan` cuts mid-pause, so it earns near-free points.
- **Period lexicon** on prompts (`periodcheck.py`, `lookbook-check`).
- **E1** narration onset and shot count, **E2**, **E4**, and the **E3** peak position: arithmetic on plans and timing.

**Automatic but recorded by the paid GPU job** (free to read, paid to re-run):
- OWLv2 anachronisms, MediaPipe hand count and detached hands, and the DINOv2-small anchor cosine all run in the stills job's gate cell (`colab_jobs.py:146-159`; `rates.json` stills `gate_setup_s`).
- DINOv2 is **UNCALIBRATED** and advisory (`colab_jobs.py:153-157`).
- These do **not** run on Wan takes. So the period and hand checks of a Wan shot are unmeasured, which means `review` under the draft's rule.

**Needs a person, or the Claude session (no paid model; CLIP is barred):**
- Adherence (20 points).
- E1's "opening shot is a hook" (10 points).
- E3's "no shot after the peak resolves the turn".
- R7 and R8 (soft today, `shotplan.py:389-392`).
- Eye colour, mole and age (not measured, `identitygate.py:22-25`; `facegate.py:24-26`).
- Episode names.
- Calibration labels for DINOv2 and SFace (the owner's labelled pilot shots).

**New files the score needs:** the adherence review schema (`quality/shots/<scene>.review.json`), the shot-score record, the episode plan, the episodes JSON and a stills redo-round ledger.

---

## 4. Ownership seams

- **Audiovisual lane (us):**
  - new `eav/episodes.py` and `eav/shotscore.py`;
  - `film_quality.py`, `film.py` (only if the cue list needs it), `film_bundle.py`, `filmestimate.py`, `shotplan.py` and `orchestrate.py`;
  - tests.
- **Shared core:** `eav/cli.py`, `budget.py` and `colab_jobs.py` (`COORDINATION.md:26`).
  - The commands, reserve guard and fix batching all land here, while the integration line edits `cli.py` for its ElevenLabs tasks (HEAD's last 4 commits).
  - **This is the main collision.**
  - `episodes --plan` also depends on the integration line making `scenevoice.py` engine-neutral (`COORDINATION.md:91-92`). The integration line does not yet have `scenevoice.py` (PR #91 is unmerged there).
- **Root:**
  - `attach_audiovisual_film.py`, which gets the optional pair, with its sha folded only when present;
  - the integration and e2e tests;
  - `contracts/`: the `earnalism.audiovisual-film-episodes.v1` schema should live here before the lanes start;
  - docs. `SKILL.md` and `film-recipe.md` are claimed by both (Q6).
- **Media:**
  - `library/film_episodes.py` re-implements the same rules as eav: contiguity, 150–360 s, recap 10–15 s, names of 60 characters or fewer.
  - The two copies can drift. The first episode carries the 4 s title card, and the last carries the credits and the END card. Do the bounds apply to the film span or to the narration span?
  - One contract file fixes this.
- **Frontend:** `client/video.tsx`, `story-state.ts`, `story.tsx`, `web/views.py` `_film_bootstrap` (`web/views.py:1123`), `web/test_video_film.py`, `static/`.
  - **No file overlap with eav.**
  - The only coupling is the evidence → boot dict shape. Agree it once, through root's contract, and the client and eav work can run in parallel.

---

## 5. Open questions (minimal)

1. **Fix-id authority (B1).** Does the owner's one `film-estimate --record` of the figure plus the reserve authorise eav/orchestrate to name and run `-rN` stills and film_clips fix jobs inside that reserve? Or does each `-rN` still need the owner?
2. **Batching (B2).** Do we build film-wide stills and film_clips jobs, which needs a new multi-scene spec and fix-lineage rule and which the estimate already assumes? Or do we re-price `film-estimate` per scene (about 2×, so মেঘ ও রৌদ্র passes 60 CU)?
3. **Reserve and Wan takes (B3, B4).** Is the reserve a fixed 25 % inside the hashed figure, and a hard stop? How many Wan takes per clip go into the figure: 1, or the recipe's 2–3, plus the draft's +1?
4. **Who runs the shot loop and the adherence review?** The draft names the "root session" as reviewer. Colab booking and film production belong to the audiovisual lane (`COORDINATION.md:25,36`). Is that about 345 shots plus redos per title?
5. **E3 and E1:** are they score items only, or `plan-shots` refusals?
6. **Skill docs:** who edits `SKILL.md` and `film-recipe.md`, root (per the draft) or the skill lane (per COORDINATION)?
