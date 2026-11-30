# Episodic films: 3–5 minute episodes on one film per title, with a score-driven visual loop

**Status: draft for the owner, 30 Nov 2026.** The owner has already made decisions 2 and 4. Root made decision 1 on the owner's delegation. Decision 3 (the score loop) is specified here for the first time, and §11 lists the parts of it that still need the owner.

Date: 30 November 2026. Author: Root Integration (Claude). Code references are to `b00548a` on `claude/wonderful-bardeen-s9k90x`, unless a reference names `origin/claude/great-gates-tpoz8n` (PR #91, not yet merged here).

---

## 1. The request and why it matters

The owner's request (30 Nov 2026), verbatim:

> "In the same manner, use the score-driven feedback loop for the visual representation(video) of the books accurately synced with the narrated content and themed on the content itself and make it produce premium and extraordinary viewers experience. … design the length of the visuals per book - whether it is required to break every book into a series of 3-5 minutes duration videos so that it helps to retain user's attention and excitement. The series should be automatically played in sequence like any premium streaming platform when the user continues to watch. But, I myself feel as an user that retaining interest opening a long video is hardly a thing I do."

"In the same manner" points to the narration quality loop. Narration is scored, the failing lines are redone a capped number of times, and the rest go to the owner (`skills/earnalism-audiovisual/SKILL.md:153`). This design applies the same loop to the pictures.

**Why this matters.**
- **Long films lose viewers.** Our films are long: the 16 live titles run from about 13 to about 77 minutes. Today they are one continuous film per unit with no structure inside (`client/video.tsx:202` lists only "parts", and every live title is one unit). The owner says he would not open a long video himself.
- **Episodes give a sense of progress.** Episodes of 3–5 minutes give a viewer a small, finishable promise, and each episode ends on a turn. Continuous playback with a cancellable countdown removes the decision point at each episode end.
- **Quality has to scale.** It is checked shot by shot today, by gates plus a person looking. The score turns those checks into one number per shot and per episode. Money is spent only on the shots that need it, within the caps the owner set.

**Why the film exists commercially.**
- Revenue comes from the audio Pass. The Pass formats are `['audio', 'reader']` (`billing/market_pass.py:22`, `billing/founding.py:60`).
- Films are free (Play story owner answer Q2, `docs/superpowers/specs/2026-11-30-play-story-design.md`, final section).
- So the film's job is engagement and sign-in, and the film should lead toward the paid narration.
- Short social video is a discovery channel that earns little income (`docs/superpowers/specs/2026-11-24-earnalism-revenue-strategy-design.md:46-56`, §2.3 conclusion).
- Traffic is the bottleneck, which is why §5 keeps the episodes on Earnalism.

## 2. Decisions (as made)

| # | Decision | Who | Words |
|---|---|---|---|
| 1 | **Audience: C, a members-first funnel led by Earnalism.** Full episodes are for members, inside Play story on Earnalism. YouTube Shorts and Instagram Reels carry only 1–2 vertical story reels per title, as trailers that link to the title page. Full films are never posted to social platforms. Reels are a later phase. | Root, on the owner's delegation | Owner: "decide wisely". Recorded at `docs/OWNER_TASKS.md:88-91` |
| 2 | **Build: episode markers on one film per title.** Each title keeps one film per unit and gets an episode cue list of 3–5 minute episodes, cut at scene ends. The player gets an episode rail, a "Next episode in 5 s · Cancel" countdown, a recap shown only on resume after a gap, and an end card. | Owner | "Go with 'Episode markers on one film per title'" (`docs/OWNER_TASKS.md:91`) |
| 3 | **A score-driven visual loop.** Each shot gets a score from 0 to 100, and shots below 75 are regenerated within a capped redo budget. Each episode gets its own score. `film-score` is extended to `film --shots` cuts. The owner approves once per title. | Owner (intent); this design (mechanism) | The request above |
| 4 | **Narration source: ElevenLabs.** Subhajit narrates Bengali, with auditioned character voices. Sakshi narrates English at a faster tempo. One narration per title serves both Audio only and the film, through `eav scene-voice`. A quiet continuous score bed sits under the narration. | Owner | `docs/superpowers/specs/2026-11-30-elevenlabs-narration-design.md:5-13`. Q1 "Quiet bed throughout" (`:443`), Q3 "Sakshi alone" (`:445`) |

**This amends an approved design, and the owner approved the amendment by picking option 2.**
- The approved audiovisual spec splits a film into a "chapter-by-chapter series" only past about 40 minutes (`docs/superpowers/specs/2026-11-23-earnalism-audiovisual-design.md:182`). The film recipe says the same (`skills/earnalism-audiovisual/references/film-recipe.md:24-25`), and so does the skill (`SKILL.md:56`, "series past 40 min").
- Making 3–5 minute episodes for **every** title replaces that 40-minute rule for how the viewer experiences a film.
- This is a deviation from the approved baseline under `AGENTS.md:16` ("Obtain explicit owner approval before any deviation"). The owner approved it in his request ("break every book into a series of 3-5 minutes duration videos … automatically played in sequence") and in his choice ("Go with 'Episode markers on one film per title'").
- The code rule in `eav/scenes.py:9,107-108` (`SERIES_S = 2400.0`) can stay as it is. Every live title is a single Maison unit, and for a one-unit title the series branch produces one film anyway (`scenes.py:105-109`). Only the documents change (§9).

## 3. Goals, non-goals, anti-goals

**Goals**
1. Every title's film is watched as numbered 3–5 minute episodes that play straight through, with a cancellable countdown at each episode end, like a premium streaming service.
2. Each episode opens with a hook in its first 10 s, contains a peak, and ends on a turn. The last episode ends with the story's ending.
3. Pictures stay accurately synced to the narration: every cut sits in a narration pause, and captions stay within 100 ms.
4. A per-shot score and a per-episode score drive regeneration, so that money is spent only on failing shots, inside the existing Modal and Colab caps.
5. Zero change to the data model, Progress, timing maps, OpenAPI or delivery. Episodes are derived from `position_ms`.
6. The owner approves once per title: the film, the episode names, the markers and the score report together.

**Non-goals**
- Separate media files per episode (§6, option B).
- Social reels and trailers. They are a later phase that needs outside clearance and a vertical budget (§5).
- Paid motion generators (§6, option C).
- Episode-level analytics events. The funnel spec is approved but not built (play-story §9). An event such as `episode_started` is a later owner decision.
- Autoplay from one title into another title.
- Episode titles burned into the picture. Titles live only in the player, so a renamed episode never needs a re-render.
- Changing film access. Films stay free (play-story Q2), and the Pass and offers are unchanged.
- Video downloads, which remain refused (`library/services.py:180-181`, cited at play-story §6).

**Anti-goals: these must not happen**
- **Inventing hooks or cliffhangers.** The narration never changes. The film speaks the book's exact text, every unit once (`SKILL.md:169`). There are no cold opens, no reordered scenes and no invented teasers. Hooks come from where the cuts fall and how the peaks are placed, never from new words.
- **Dark patterns.**
  - a countdown that cannot be cancelled or reached by keyboard;
  - autoplay under Save-Data or low data;
  - sound starting on page load;
  - false urgency.
- **Gaming the score.** That means rewriting a plan's numbers to pass, lowering a gate or the 75 threshold, or calling an unmeasured component a pass. "Not judged is never a pass" (`film-recipe.md:463`).
- **Paying to fix free problems.** A sync or framing fault is fixed by retiming, re-planning or re-cropping at US$0, never by regenerating a picture.
- **Spending outside the caps.** That includes splitting a job to slip under a cap (`SKILL.md:146`).
- **Posting a full film or a full episode to any social platform** (`references/publishing.md:15-16`).

## 4. Constraints

- **The approved design is binding** (`AGENTS.md:16-21`). The film standard is R1–R12 (`film-recipe.md:91-104`), the house style and the gates. This design adds rules and does not loosen any.
- **Six active regions and adults only** (`AGENTS.md:40`). Publication still needs the title's per-title video clearance and the owner's instruction (`SKILL.md:151`).
- **Money:**
  - Modal is capped at US$42.50 a month across everything and US$6 per title for its whole life, or US$7 for atithi, samapti and megh-o-roudra (`production/audiovisual/rates.json:76-81`). It runs only through the `modal-jobs` workflow (`SKILL.md:185-205`).
  - Colab is capped at 60 CU per title for life and 100 CU per calendar month (`eav/budget.py:41-42`). বিচারক's cap is 100 CU (`production/audiovisual/title-caps.json`).
  - The owner's ruling on film budgets is "Keep the caps; rest on Colab" (`docs/OWNER_TASKS.md:136`).
  - ElevenLabs credits are spent only on narration and only by root. The film reuses the narration at 0 credits (narration spec `:170`, `:402`).
- **Licences:** only the pinned open models (`SKILL.md:179-184`). CLIP is barred because its model card puts deployed use out of scope (`SKILL.md:180`, `film-recipe.md:182`). No paid generator or credit-spending connector may be used, not even for one test (`SKILL.md:182-184`).
- **Disclosure (R9):** no AI notice and no narration-voice credit appears on screen in any film or reel. The disclosure stays in the mp4 metadata and in Maison's title page and player (`film-recipe.md:101`, `client/video.tsx:195`). The Hungry Stone keeps its "AI translation" label (`web/i18n.py:584`, `templates/web/title.html:1`, `templates/web/reader.html:2`).
- **Low data wins** (play-story §4.2 rule 3). No film bytes are fetched on a Save-Data start (`client/story.tsx:258-260`). This design adds that the player never auto-continues at a marker under low data (§7.3).
- **Lanes** (`AGENTS.md`, active ownership):
  - Frontend owns `client/`, `web/`, `templates/` and `static/`.
  - Backend owns `accounts/`, `reader/` and `core/`.
  - Media/commerce owns `library/`, `billing/` and `learning/`.
  - Root owns `config/`, `operations/`, `contracts/`, `skills/`, docs and commits.
  - The audiovisual lane implements `eav`.
  - Interfaces are agreed directly between lanes, and only root commits.
- **The bundle size limit:** one film MP4 is at most 1 GiB (`eav/film_bundle.py:15,66-67`, `operations/management/commands/attach_audiovisual_film.py:77`). Keeping one film per title keeps this limit; see the risk in §10.

## 5. Audience (decision 1, root's call on the owner's delegation)

The owner delegated this question ("decide wisely"). Root weighed three audiences.

| Option | What it means | Why not / why |
|---|---|---|
| A. Public episodes on YouTube | Upload the 3–5 minute episodes as a public series | Breaks standing policy: full films are never posted to social platforms (`publishing.md:15-16`). It gives away the free product that drives sign-in. Bengali long-form ad yield is unmeasured and low (revenue spec §2.3). |
| B. Social-first full episodes as Shorts or Reels | Vertical versions of every episode | Needs a vertical recomposition of every shot (a second film per title), which no cap covers. Short video earns little income (§2.3). It also needs outside clearance. |
| **C. Members-first funnel (chosen)** | Full episodes only inside Play story on Earnalism. 1–2 vertical story reels per title on Shorts and Reels, as trailers linking to the title page | Revenue is the audio Pass. The film is free and exists for engagement and sign-in. Social short video is for discovery. Traffic is the bottleneck, so social carries a hook and Earnalism carries the story. |

The reel side is **out of scope here** except as a later phase.
- It needs an outside-Earnalism clearance per title and a vertical budget, and both are owner decisions.
- Nothing is posted without the owner (`SKILL.md:226`).
- The reel recipe already exists (`references/reel-recipe.md`). Reel clips run only on Colab (`SKILL.md:204`).

## 6. Approaches considered (decision 2: the owner picked A)

### A. Episode markers on one film per title (chosen)

Each title keeps one film per unit (one MP4, one captions track, one timing map). An episode cue list marks 3–5 minute episodes at scene ends, and the player presents them as episodes.

- **Gains:**
  - Nothing in the data model, Progress, timing maps, grants, OpenAPI or bundle units changes.
  - Playback continues straight through at a marker, so the browser's autoplay policy can never block the next episode. There is no new media element and no new `play()` call.
  - Audio↔film switching and Read here keep working unchanged, because an episode is a range of `position_ms` (§7.5).
  - The narration and the quiet score bed flow across episode boundaries exactly as reviewed.
- **Costs:**
  - One large file per title (see the 1 GiB risk in §10).
  - No per-episode analytics without new client events.
  - The overlays (countdown, rail) cannot be drawn in iOS native fullscreen or Picture-in-Picture. There, playback simply continues, which is the owner's intended behaviour anyway.
  - Episode names live in the revision's evidence JSON, so renaming after publication needs a new revision (§7.4).

### B. Separate files per episode (rejected)

Each episode is its own MP4.

- **The data model is one film per unit:**
  - `Asset` ties a video to a unit (`library/models.py:149-150`).
  - The bundle refuses more than one film per unit ("one film per distinct unit", `attach_audiovisual_film.py:166-167`).
  - The boot builds one "chapter" per video asset (`web/views.py:1188-1190`).
  - Progress is one `video` row per edition, `{unit_id, position_ms}` (`reader/models.py:7-22`, `client/video.tsx:58`).
  - Film timing maps must cover their unit's text (`attach_audiovisual_film.py:295-319`).
- **So episodes as files would need one of two things:**
  - new text units, which would split the book in the reader; or
  - several video assets per unit, which would change the bundle, the timing-map geometry, the boot, Progress semantics and `switch_position` (`library/timing.py:131`).
- That is a data-model, OpenAPI, progress and bundling change across three lanes.
- Its gains (smaller files, natural per-episode analytics) do not outweigh that.

### C. Paid motion clips from Kling, Veo or Luma (rejected)

- About US$21+ per title for motion clips.
- It is a new paid service that the skill forbids even for "just one test" (`SKILL.md:182-184`), and it breaks the US$6/US$7 title caps.
- If ever tried, it would be only as a **one-episode pilot with the owner's budget approval**. Root recommends no for now (§11).

## 7. The design

### 7.1 Episode plan: lengths, cut points, acts and counts

**Inputs.** The measured narration, not estimates.
- `eav scene-voice` cuts the approved ElevenLabs job into `film/film-NN/voice/<scene>.wav` at 0 new credits (`origin/claude/great-gates-tpoz8n` `eav/cli.py:8883` `cmd_scene_voice`; narration spec §10 `:402`).
- `scene-timing` measures every scene (`eav/cli.py:8389`; `film-recipe.md:55-60`).
- Scenes are 30–90 s at natural boundaries, and a heading opens a scene (`eav/scenes.py:6-7`, `film-recipe.md:21-23`).
- So a scene end always exists within any 120 s window, except at a scene flagged `over_90s_sentence`.

**Partition (new `eav episodes --plan`, audiovisual lane).** This runs once every scene of the film has timing and before any `plan-shots` approval. It writes `film/film-NN/episodes.plan.json`.
- An episode is a run of whole scenes. A marker is a scene start, so an episode never cuts a scene, a sentence or a word.
- **Length:**
  - Target 180–300 s.
  - Hard bounds 150–360 s. A partition outside them is refused.
  - Inside the hard bounds and outside the target, the length check (E4, §7.2.2) loses points.
- **Acts (পরিচ্ছেদ chapters):** a chapter heading (as recognised in `eav/film.py:1024-1028`) is an act boundary, and episodes nest inside acts.
  - Act lengths measured on the sources at 10.6 chars/s range from about 2 to about 25 minutes. For example ঠাকুর্দ্দা has 13.0 + 15.1, অতিথি has six acts of 4.7–12.1, and মধ্যবর্ত্তিনী has acts of 1.9 and 2.3.
  - An act shorter than 150 s joins the episode next to it. That episode then crosses one heading, and the heading keeps its own caption cue (`film.py:1024`).
  - Titles with no headings have no acts: The Selfish Giant, আপদ, ক্ষুধিত পাষাণ, নিশীথে, The Hungry Stone.
- **Choice:** a dynamic programme over scene ends that minimises the summed squared distance from 240 s. It forces act boundaries where allowed and prefers ends after a scene whose peak can close an episode (§7.2.2, E3). The builder owns the exact weights.
- **Output:** for each episode, `n`, `act`, its scenes, and `episode_end: true` on its last scene. Episode names are proposed later, at assembly (§7.4).

**Counts.** These are estimates at about 10.6 characters per second. The real lengths come from the measured takes.

| Title | Minutes | Episodes |
|---|---|---|
| The Selfish Giant | 13.4 | 3 |
| বিচারক | 21.4 | 5 |
| ঠাকুর্দ্দা | 28.1 | 7 |
| শাস্তি | 29.2 | 7 |
| দিদি | 30.2 | 8 |
| মানভঞ্জন | 30.2 | 7 |
| আপদ | 31.4 | 7 |
| নিশীথে | 35.0 | 8 |
| মধ্যবর্ত্তিনী | 35.6 | 9 |
| ক্ষুধিত পাষাণ | 38.7 | 9 |
| প্রায়শ্চিত্ত | 38.7 | 9 |
| প্রতিহিংসা | 41.2 | 10 |
| অতিথি | 51.8 | 12 |
| সমাপ্তি | 56.9 | 13 |
| মেঘ ও রৌদ্র | 76.9 | 18 |
| The Hungry Stone | about 45 | about 11 |

The rows sum to about 143 episodes: 132 for the 15 titles with sources here, plus about 11 for The Hungry Stone. The figure of "about 135" in the brief was an undercount. The partition fixes the real numbers per title.

**Where markers land on the film.**
- `film --shots` already computes frame-aligned scene starts (`eav/cli.py:5751`) and places the title card first (`film.TITLE_S = 4.0`, `film.py:442`).
- Episode 1 starts at 0 ms (the title card).
- Episode *k*'s start is `TITLE_S + starts[first scene of k]`.
- The last episode ends at the film's duration, which includes the credits and the END card.
- Each scene join already carries a 2 s room-tone tail and a 0.85 s lead-in (`film-recipe.md:145-146`), so every marker falls inside a breath of about 2.85 s.

### 7.2 The score-driven loop

This mirrors the narration loop: score, redo the failing items a capped number of times, then the owner (`SKILL.md:153`). The score never replaces the gates. A certain gate fail stays a block (`film-recipe.md:187-188`, `:518-528`), and the score only decides what to redo and in which order.

#### 7.2.1 The shot score (0–100; pass at 75)

New module `eav/shotscore.py` and command `shot-score --film N --scene <id>` (audiovisual lane).
- It writes `quality/shots/<scene>.json` (`earnalism.audiovisual-shot-score.v1`).
- Each shot carries the sha256 of its media and of every input it read: `gate.json`, `face.json`, `motion.json`, the identity record and the adherence review.
- It runs on picked stills and imported Wan takes before `film --shots`, and again on the media recorded in the cut.

| Component | Points | Measured by (existing code) | Scoring |
|---|---|---|---|
| **Identity** against the anchor | 20 | The identity gate: YuNet and SFace, earring size and torso red against the bible's `anchor_file` (`eav/identitygate.py:5-14,61`; `film-recipe.md:442-461`). DINOv2-small person-crop cosine from the stills gate (`eav/colab_jobs.py:149-159`). SFace cosine (advisory) | Gate pass 20, review 10, fail 0. Both cosines are recorded and **advisory** until calibrated: DINOv2 is marked UNCALIBRATED (`colab_jobs.py:153-154`), and SFace did not separate the labelled set (`identitygate.py:5-6`). After `calibrate` on the pilot's owner-labelled shots, they may move points, but only through a recorded threshold file, as the other gates do (`film-recipe.md:491-516`). N/A for a shot with no person. |
| **Period** | 15 | OWLv2 with eight labels in the stills gate: six anachronism labels, plus utility pole and modern high-rise (`film-recipe.md:179-181`). The period lexicon (`eav/periodcheck.py:10`, `references/period-lexicons.json`) | Clean 15, `needs_review` 8, certain detection 0. The lexicon is checked on the **shot's prompt before generation**, as `lookbook-check` does for the bible (`eav/cli.py:7786`). A lexicon hit is a $0 plan fix, never a scored defect. |
| **Anatomy** | 15 | Facegate: double or missing pupil, asymmetry, eye off the face, morph, glow (`eav/facegate.py:65`; `film-recipe.md:419-440`). MediaPipe hand count and detached hands (`film-recipe.md:178-179`). Motiongate for Wan takes (`eav/motiongate.py:101`) | Each check is pass full, review half, fail 0, and the component is split evenly over the checks that apply. `not_judged`, where the plan names a character, counts as review (`film-recipe.md:463-467`). |
| **Technical** | 15 | The thresholds `film-score` already uses: sharpness against the film's median Laplacian (`SOFT_RATIO 0.35`, dark stills exempt at `DARK_LUMA 0.18`), enlargement ≤ 1.5× (`STILL_MAX_UPSCALE`), and crop loss ≤ 30 % (`CROP_MAX_LOSS`) (`eav/film_quality.py:75-81`) | 5 points each. For a glide, enlargement is the maximum over the move (zoom and overscan), and a pull-back below the `zoom0` rule is already refused (`film-recipe.md:205-207`). |
| **Sync** | 15 | The shot's in-cut sits in a narration pause of at least 120 ms within ±80 ms. Its caption cues sit within 100 ms of their clause. These are the existing limits `PAUSE_MIN_S`, `CUT_WINDOW_S` and `CUE_TOL_S` (`film_quality.py:52-54`) | Cut 10, captions 5. Before assembly it is measured on the plan's cut times against `<scene>.timing.json`; on the cut, against the assembled film. |
| **Adherence** | 20 | **A Claude vision review of the still (or 3 frames of a take) against its shot-plan line**: `subject`, `framing`, `layer`, `motion`, `bible_refs` and the scene's `fidelity` note (R7) (`film-recipe.md:61-68`). The review is done by the **root session itself** and recorded per shot in `quality/shots/<scene>.review.json`, with the image sha256, the plan-line sha256, the reviewer `"claude-root-session"`, the model id and the notes | Matches 20, partly matches (wrong framing or a missing named object) 10, contradicts the text or plan 0. It formalises the "look at every candidate at full size" step that is already required (`film-recipe.md:193-195`). |

The six components total 100.
- A component that is **not applicable** (identity with no person, motiongate on a still) is left out, and the total is scaled to 100 over the components that apply.
- A component that **could not be measured** (a gate not run, no review recorded) puts the shot in `review`. It is never a pass and never a trigger for a paid redo.

**On the Claude review.**
- It spends no new money: it runs in the existing root session, the same session that already looks at every candidate. No API key, connector or new service is involved, and `eav` only reads the recorded review file.
- It does use that session's capacity. About 280 shots for a 28-minute title, plus any regenerated shots, are reviewed as contact sheets of 6–9 shots at a time. The builder owns the batching.
- CLIP cannot stand in for it: CLIP is barred by licence.
- Whether a model's judgement may count toward an automated score at all is **an owner decision** (§11, item 1). If the owner says no, adherence becomes a reviewer-only item, as R7 and R8 already are (`film-recipe.md:99-100`), and the score runs over the other 80 points scaled to 100.

**Verdict per shot, and which fix it gets.** The free fixes always come first.

| Result | Action | Cost |
|---|---|---|
| ≥ 75 and no certain gate fail | pass | 0 |
| Lost points only in **sync** | Retime or re-plan the cut (`plan-shots` re-approval). Never a new picture | $0 |
| Lost points only in **technical** crop or enlargement | Re-frame (glide `zoom0`/`pan_y`) or re-plan the shot | $0 |
| A small local defect (a bindi, an earring, a glow, a stray letter) | `retouch`, `touchup`, `clip-touchup` (`SKILL.md:70-93`) | $0 |
| < 75, or a certain fail, in identity, period, anatomy or adherence | **Regenerate**: a new stills or `film_clips` fix job (`-rN`, `SKILL.md:147`) with a changed prompt or seed. Then import, gate, score again | within the redo budget (§7.2.3) |
| Redo cap reached and still < 75 | Re-plan the shot as a glide or a different composition (free). If that is impossible, the shot goes on the owner's list with its score. The owner may accept it with a recorded reason (`picks/gate-overrides.json`, as the existing gates allow) | $0 |
| Any component unmeasured | `review`: a person looks. No paid redo until it is measured | $0 |

**Redo caps per shot:**
- **Still:** at most 2 redo rounds, so at most 3 images in all.
- **Wan shot:** at most 1 extra take beyond the seeds the plan budgets (`film-recipe.md:227`).
- After the cap, the shot is re-planned or goes to the owner, as narration lines become `listen` lines after 3 redos (`SKILL.md:153`).

#### 7.2.2 The episode score (0–100; gate 80)

`episodes --score` writes `quality/episodes-NN.json` from the cut and its plan.

| Check | Points | Rule |
|---|---|---|
| **E1 Hook** in the first 10 s | 25 | Narration starts within 2 s of the marker (the scene lead-in is 0.85 s), worth 5. At least two shots fall in the first 10 s, so the first cut comes by 5 s; this is a tighter R1, worth 10. The opening shot's adherence review marks it a hook, for example a face reacting, an action, or a question in the words, worth 10. For episode 1 the 10 s are counted after the title card. |
| **E2 Peak present** | 25 | At least one approved R3 peak lies inside the episode (`eav/shotplan.py:54,340-354`). |
| **E3 Ends on a turn** | 30 | The last scene is `episode_end`. Its peak lies at 75–85 % of the scene: this is inside R3's 70–85 % band, and `plan-shots` checks it for `episode_end` scenes only. The marker falls in the scene-join pause. The reviewer records that no shot after the peak resolves the turn. The title's last episode is judged instead on ending with the story's last line, the credits and END. |
| **E4 Length** | 20 | Full points for 180–300 s, falling linearly to 0 at 150 s and at 360 s. |

- **Fixes:** re-partition (free), re-plan an episode-closing scene (`plan-shots` re-approval, which voids that scene's approval: `film-recipe.md:124-126`), or re-pick the opening shot.
- **Below 80 after the fixes:** the owner may accept the exact score at title approval (`--accept-episode-score <n>`, recorded), as `--accept-film-score` works today (`SKILL.md:154`).
- **No cold open inside the chain.** Episodes 2..n start exactly where the previous one ended, in the book's order.

#### 7.2.3 Redo budget per title (inside the existing caps)

- **The baseline is the title's `eav film-estimate` figure** (`origin/claude/great-gates-tpoz8n` `eav/cli.py:9068`).
  - For ঠাকুর্দ্দা it is **US$17.61 / 16.8 CU** at 1 candidate per shot, with Wan at 896×512.
  - Split as the owner ruled ("Keep the caps; rest on Colab"): US$4.55 on Modal within the US$5.34 left, and 12.9 CU on Colab (`docs/OWNER_TASKS.md:93-95`, from the PR #91 spec).
- **One candidate per shot, then targeted regeneration.**
  - Each title's `orchestrate.json` sets `stills_candidates: 1` (`origin/claude/great-gates-tpoz8n` `eav/cli.py:8927-8961`).
  - Without the key, a title that is not on Parler narration defaults to 3 candidates, the dearer US$30.71 row in the PR #91 spec.
  - The score loop is what makes 1 candidate safe: it regenerates only the shots that fail, instead of buying three of every shot.
- **The redo reserve is 25 % of the title's first-pass estimate** (for ঠাকুর্দ্দা, about 4.2 CU).
  - The reserve is shown to the owner with the estimate, so the owner's "exact figure first" rule still holds.
  - It is spent Modal-first while the title's Modal cap has room, then on Colab.
  - It never goes past the 60 CU title cap, the 100 CU month cap, or the US$6 (US$7) and US$42.50 Modal caps. `job` and `modal-request` still refuse past every cap (`SKILL.md:146`).
- **Unit costs** from the measured rates in `production/audiovisual/rates.json:11-22,56-64`:
  - one regenerated still is about 18 s (11.9 s FLUX plus 6 s gate), or about 0.01 CU;
  - one 896×512 Wan clip is 435 s on an L4, or about 0.29 CU;
  - each fix job pays a 900 s set-up (about 0.5 CU), so redo rounds are batched per film, not per scene.
- **A worked check for ঠাকুর্দ্দা:** about 280 shots. Suppose 30 % fail, each takes 2 rounds, and 25 % of Wan shots get 1 retake. That costs about 1.6 + 2.6 CU of compute plus 2–3 set-ups, so about 5 CU, close to the 4.2 CU reserve.
- **Order of spending:** the lowest-scoring shots first, stills before Wan. When the reserve is spent, the loop stops, and the remaining shots below 75 go to the owner's list with their scores. It never asks for more money by itself.
- **The biggest title fits.** For মেঘ ও রৌদ্র (about 2.7× ঠাকুর্দ্দা): about 46 CU plus 11.5 CU reserve, less the US$7 Modal share, leaves about 51 CU on Colab, within its 60 CU.
- **Schedule:**
  - The whole catalogue, about 604 film minutes, is about 450 CU of compute at ঠাকুর্দ্দা's rate plus the reserve.
  - After Modal's share, that is about four months of the 100 CU Colab month cap.
  - That is a schedule, not new spending.

### 7.3 The player: rail, countdown, recap and end card (Frontend lane)

This all lives in `client/video.tsx` (`FilmPlayer`), with pure rules in `client/story-state.ts` plus tests, styles in `static/maison/app.css` and strings in `web/i18n.py`.

- **Episode rail.**
  - When the current part has `episodes`, the rail replaces today's part list (`client/video.tsx:202`, shown only when there is more than one chapter). Every live title is one part.
  - It is an `<ol>` of buttons: "Episode 2 · <name> · 4:12". The current episode has `aria-current="true"`, and episodes before the current place show "Watched", derived from `position_ms`.
  - Acts appear as group headings in `lang="bn"`.
  - Choosing an episode **seeks inside the same `<video>`** (`currentTime = start_ms / 1000`), with no new grant, then saves progress through the existing `save()` (`video.tsx:53-67`).
- **Countdown.**
  - While playing, when `currentTime` enters `[marker − 5 s, marker)`, the overlay shows "Next episode in 5 s · Cancel". The digits change visually, and the live region announces it once.
  - **Playback continues straight through**, with no pause and no new request.
  - At the marker, an overlay shows "Episode 3 · <name>" for 4 s and announces it in the existing `role="status"` region (`video.tsx:198`).
  - **Cancel** stops at the marker: the player pauses at exactly `start_ms` of the next episode and saves.
  - The overlays sit top-left in the safe area. The logo is top-right (`film-recipe.md:379`), and captions are at the bottom.
- **Low data and Save-Data: no autoplay of the film.**
  - Under `Preferences.low_data_mode` or `navigator.connection.saveData`, the player shows no countdown at a marker. It pauses at the marker and offers "Episode 3 · <name> · Play".
  - This extends play-story's rule that low data "does not autoplay" (play-story §3.2, film-only row) to every episode start.
- **Recap (skippable, 10–15 s).**
  - **When it shows:** only when the member *resumes after a gap*. The saved `video` progress has `updated_at` more than 12 hours old (`reader/services.py:98` returns `updated_at`), and the saved place is inside episode 2 or later.
  - **When it never shows:**
    - during back-to-back playback;
    - after a Film | Audio only handover, which passes `start` (`client/story.tsx:124-145`);
    - under low data;
    - on episode 1.
  - **What plays:** the episode's `recap` span from the cue list, a 10–15 s span of the previous episode covering its turn, with its own captions. It is labelled "Previously" and offers "Skip recap". Then the player seeks to the saved place.
  - **No new media.** The recap is a span of the same film.
  - **Progress is never written from inside the recap:** `point()` returns the saved place while recapping (`video.tsx:49-52`).
- **End card on the last episode.**
  - On `ended` (today it only saves, `video.tsx:149`), a card offers "Read the story", which goes to `reader_url` (`video.tsx:204`).
  - **"Hear the full narration"** appears only when Audio only is ready for the title **and** checkout is on. "Checkout is on" means free access is off (`config/settings.py:341`, `FREE_ACCESS_ENABLED`) and the Pass page can sell.
  - The story boot gains one boolean computed from the logic that already shows the Pass panel (play-story §3.2).
  - If the member is entitled to audio, the button hands over to Audio only at the start of the part; otherwise it opens `pass_url` (`client/story.tsx:39`).
  - Until checkout is on, only "Read the story" shows.
- **Accessibility** (amends play-story §7):
  - **Keyboard:** Cancel, Skip recap, the rail buttons and the end-card actions are reachable with Tab and work with Enter or Space. An overlay never takes focus from the video or a control, and focus is never trapped.
  - **Screen readers:** each overlay is announced once through the existing polite live region. The rail buttons' names include the episode number, name and length.
  - **`prefers-reduced-motion`:** no countdown ring, no fades and no slide-ins. The text appears and disappears.
  - **Contrast and captions:** overlay text holds at least 4.5:1, using the caption halo treatment (`film-recipe.md:380-382`), and never covers the captions track.
  - **Fullscreen and Picture-in-Picture:** where overlays cannot render (iOS native fullscreen, Picture-in-Picture), playback simply continues and the rail is restored on exit.
- **Disclosure:** no overlay carries AI text. The player's existing `ai_disclosure_film` line stays (`video.tsx:195`), and The Hungry Stone keeps its "AI translation" label on the title page and in the reader. Episode names for The Hungry Stone are phrases from that AI translation's text.

### 7.4 Where the episode cue list lives (decided: bundle → revision evidence → boot)

The three candidates, judged against the code and the lanes:

| Option | What it needs | Verdict |
|---|---|---|
| A chapters WebVTT next to the captions | A new `Asset.KINDS` entry (`library/models.py:146`), a check constraint like `maison_video_captions_bounds` (`:172`), a **migration**, a delivery endpoint like `content/video-captions` (`library/views.py:234`, `library/urls.py:14`, `library/services.py:825`), and so an **OpenAPI path**. Also attach changes and boot changes. Native `<track kind="chapters">` UI is inconsistent across browsers. | Rejected: schema and contract change across three lanes |
| Chapter notes inside the captions VTT (`NOTE` blocks) | No schema change | Rejected: it puts a navigation contract inside an accessibility file whose sha256 is bound into clearance evidence. Uncaptioned parts would lose episodes. |
| **`film.json` (eav bundle) → the video asset's evidence written by `attach_audiovisual_film` → the boot** | No migration, no new asset kind, no OpenAPI change (web page data is not in the API contract: play-story §10) | **Chosen** |

**How it works. Each step has a precedent in the code.**
1. **eav, audiovisual lane.**
   - `film --shots` writes `film/film-NN/film.episodes.json` (`earnalism.audiovisual-film-episodes.v1`) from the approved episode plan and the frame-aligned starts (`cli.py:5751`). It holds `unit_id`, `mp4_sha256`, `duration_ms`, and `acts: [{n, title, start_ms}]`.
   - It also holds `episodes: [{n, act, title, start_ms, end_ms, recap: {start_ms, end_ms} | null}]`.
   - `bundle-film` (`cli.py:7629`, `eav/film_bundle.py:63-84`) copies it into the bundle and lists it in the unit row as the optional pair `episodes` and `episodes_sha256`. This copies the optional `timing` and `timing_sha256` pair already accepted at `attach_audiovisual_film.py:24-31,76`.
2. **operations, root lane.** `read_film_bundle` accepts the second optional pair (`attach_audiovisual_film.py:155-161`). It:
   - checks the sha256;
   - folds it into `bundle_sha256` only when present, so older bundles keep their hash (the timing precedent is at `:218-219`);
   - validates it through the library reader before any upload;
   - stores the parsed list in `validation_evidence.media_assets[<video id>].episodes`, next to `timing_sha256` (`:374-390`).
   - The staging refuses a list whose `mp4_sha256` or `duration_ms` differs from the measured film.
3. **library, media lane.**
   - A new `library/film_episodes.py`, a pure validator modelled on `library/film_timing.py:22,39`. It checks contiguous episodes covering `[0, duration_ms]`, 150–360 s each, names of at most 60 characters, and a recap inside an earlier episode of 10–15 s.
   - It also provides `episodes_for(video_asset)`, which reads the evidence as `prepared_audio` does (`library/services.py:1219-1229`).
4. **web, frontend lane.** `_film_bootstrap` (`web/views.py:1146`) adds `episodes` and `acts` to each chapter dict (`:1188-1190`), or `null`. The exact-key test `web/test_video_film.py:54` is updated.

A published film cannot be replaced in place (`attach_audiovisual_film.py:251-255`). So episode names and markers are approved **before** staging, and a later rename needs a new revision. That is acceptable, because none of these films is live yet.

### 7.5 What does not change (verified)

- **Progress:** one `video` row per edition: `{unit_id, position_ms}` (`reader/models.py:7-22`; the PUT body at `client/video.tsx:58`). The episode is derived from `position_ms`.
- **Timing and switching:** film timing maps and switching use `_film_maps` (`library/timing.py:88`), `_segment_at_ms` (`:121-127`) and `switch_position` (`:131`). A handover lands at the mapped place, wherever the episode is.
- **Delivery and access:** grants, captions delivery, R2 keys, access policy, the Pass, rights, the six-region whitelist, the browser-report publish gate and the service worker.
- **The film's picture and sound:** markers add nothing to the film. The scene cue mixes join as today (`film-recipe.md:247-251`, "no fade on the scene's end"), so the quiet bed runs straight across episode boundaries.

### 7.6 `film-score` on `film --shots` cuts (audiovisual lane)

`film-score` today scores only pre-cinematic films: the `--shots` cut writes no film `timing.json`, and the gate skips it (`eav/cli.py:1547,1641-1643`; `film-recipe.md:666-668`). The extension:

- `film --shots` writes `film/film-NN/timing.json` from the clause timing it already builds (`cli.py:5754-5756`), on the film timeline plus `TITLE_S`.
- `score_film` (`eav/film_quality.py:284`) takes a mode:
  - **picture:** reads the shot media recorded in the cut (`face_media`, `cli.py:5801`) instead of `stills_by_key`;
  - **delivery:** checks 24 fps (`film.SHOT_FPS`, `film.py:438`) instead of `film.FPS` 25 (`film_quality.py:581`);
  - **pacing:** uses R1/R2's 6/8/12 s limits (`shotplan.py:49-51`) instead of the 20 s / 2.5 s still spans.
  - **sync and mix:** unchanged.
- The gate stays at 80 (`FILM_QUALITY_MIN`, `film_quality.py:35`). `qc`'s cinematic gates still run as well (`film-recipe.md:398-405`).

### 7.7 Stage order and the owner's single approval per title

The film flow (`SKILL.md:47`) becomes:

1. `scene-voice`, then `scene-timing` on every scene.
2. **`episodes --plan`.**
3. `plan-shots`. An `episode_end` scene gets the 75–85 % peak check (§7.2.2, E3).
4. `lookbook-check`.
5. stills (1 candidate) and gates, then **`shot-score`**, then the redo loop.
6. `pick`.
7. `film_clips`, then `shot-score` on the takes, then the redo loop.
8. music and `cue`.
9. `film --shots`, which also writes `timing.json` and `film.episodes.json`.
10. `qc`, then `film-score` (≥ 80), then **`episodes --score`** (≥ 80).
11. **Owner approval of the title.**

**The owner's one approval per title** works "as with narration": it is bound to sha256 values and recorded only on the owner's stated words (`review` and `film-estimate --record` work this way: `cli.py:8119`; PR #91 spec).
- It covers four things:
  - the film mp4 sha256;
  - `film.episodes.json`, with its names, markers and recaps;
  - the shot-score report;
  - the episode score.
- It runs as `episodes --approve --film N --by <owner> --quote "<owner's words>"`.
- `orchestrate` can never pass `--by`.
- Plan-shots approval by Claude plus an independent reviewer per scene stays (`film-recipe.md:52-53`; cinematic spec `:363`).

**Episode names.**
- **Format:** "Episode *n* · <phrase>". "Episode" is an English interface label (play-story §8).
- **The phrase:**
  - is the book's own words, at most about 6 words (40 characters);
  - comes from the first half of that episode, so it never gives away the episode's turn;
  - stays in the edition's language (Bengali stays Bengali, `lang="bn"`).
- **Who:** the root session proposes the names, and the **owner approves them at title approval**.

## 8. Rollout

1. **Phase 0 (no spend).**
   - The owner approves this design and answers §11.
   - Root amends the documents in §9.
2. **Phase 1 (no spend; lanes in parallel).**
   - **eav:** `episodes`, `shotscore`, the `film-score` extension and the bundle pair, with unit tests.
   - **library:** `film_episodes.py`.
   - **operations:** the attach pair.
   - **Frontend:** rail, countdown, recap, end card and low-data behaviour, with `story-state` tests.
   - **Root:** `integration_tests/test_film_playback.py` gains a fixture film with an episode list. It must show:
     - the countdown and Cancel by keyboard;
     - no auto-continue under Save-Data;
     - the recap only after a gap;
     - Progress written only outside the recap.
   - `e2e/production/accessibility.spec.mjs` gains the overlay checks.
   - Use PostgreSQL and a separate `MAISON_TEST_DB_NAME` per lane (`AGENTS.md`).
3. **Phase 2: one pilot title, then the owner.**
   - **Which title:** the first title whose ElevenLabs narration is scored and owner-approved, in the narration order (narration spec §3, "Keep the order").
     - **The Selfish Giant** comes first: 3 episodes, English, about 13.8 minutes at speed 1.08 (narration spec `:184`). It tests the rail, countdown, recap and end card cheaply. Its existing first-pass stills may be adopted at 0 CU where an approved shot plan matches (`film-recipe.md:343-363`).
     - If its tempo retake is approved after ঠাকুর্দ্দা's narration, **ঠাকুর্দ্দা** (2 acts, about 7 episodes, character voices) is the pilot. It keeps the narration spec's answer to the film lane (`:144`).
   - **The owner reviews the pilot** on the staff draft path (`?mode=film` on a draft, play-story §3.2):
     - the episodes as played;
     - the names;
     - the shot and episode score reports;
     - the spend against the redo reserve.
     - Calibration of the score weights is recorded from that review.
   - Nothing else starts its paid stages before that review.
4. **Phase 3:** the remaining titles in narration order, each approved once by the owner. The per-title video clearance and the owner's instruction are required before publish (`SKILL.md:151`).
5. **Phase 4 (later, owner decisions):** 1–2 vertical trailer reels per title, after outside clearance and a vertical budget.

## 9. Changes by lane, and approved documents amended

| Lane | Files | Change |
|---|---|---|
| Audiovisual (eav) | `eav/episodes.py` (new), `eav/shotscore.py` (new), `eav/film_quality.py`, `eav/film_bundle.py`, `eav/shotplan.py`, `eav/cli.py`, `eav/orchestrate.py`, tests | Partition, shot and episode scores, `--shots` film-score, bundle pair, `episode_end` peak check, the redo loop inside the caps, owner approval record |
| Root | `operations/management/commands/attach_audiovisual_film.py`, `integration_tests/test_film_playback.py`, `e2e/production/accessibility.spec.mjs`, `skills/earnalism-audiovisual/SKILL.md`, `references/film-recipe.md`, docs below, `docs/OWNER_TASKS.md` | The optional `episodes` pair, browser and accessibility checks, the skill and recipe text |
| Media/commerce | `library/film_episodes.py` (new) plus tests | Validator and `episodes_for`. No migration. `billing/` unchanged. |
| Frontend | `client/video.tsx`, `client/story.tsx`, `client/story-state.ts` and its tests, `web/views.py` (`_film_bootstrap`, a story-boot checkout flag), `web/i18n.py`, `web/test_video_film.py`, `static/maison/app.css` | Rail, countdown, recap, end card, low-data stop at markers, strings |
| Backend | none | Progress, preferences and core are unchanged |

**Approved documents this design amends** (root edits them once the owner approves this design):
- **`docs/superpowers/specs/2026-11-23-earnalism-audiovisual-design.md:182`, "Long books":** the 40-minute series rule gives way to 3–5 minute episodes on one film per unit, for every title.
- **`skills/earnalism-audiovisual/references/film-recipe.md`:**
  - §1 (`:24-25`): series past about 40 minutes becomes episodes for every title;
  - §3: add `episode_end` to the paper edit;
  - §9: assembly writes `timing.json` and `film.episodes.json`;
  - §10: the shot and episode scores;
  - §14 (`:643-681`): film-score covers `--shots`.
- **`skills/earnalism-audiovisual/SKILL.md`:**
  - `:47`, stage order;
  - `:56`, "series past 40 min";
  - `:154`, the film-score row now covers `--shots` cuts.
- **`docs/superpowers/specs/2026-11-30-play-story-design.md`:**
  - **§3.2**, film-only row: no auto-continue at markers under low data;
  - **§3.3**, inside the player: the part list becomes the episode rail, plus the countdown, recap and end card;
  - **§4.2**, rule 3: low data also stops at every marker;
  - **§7**, accessibility: keyboard, live region, reduced motion and fullscreen for the overlays;
  - **§8**, language: new strings (`episode`, `next_episode_in`, `cancel_autoplay`, `previously`, `skip_recap`, `watched`, `read_the_story`, `hear_full_narration`) and Bengali names kept as `lang="bn"`;
  - **§11**: add that the episode list rides in evidence with no new asset kind;
  - **§12**: files above.
  - **Unchanged:** §4.1, §4.3, §4.4, §5, §6, §9 and §10. Their texts stay as approved.
- **`docs/superpowers/specs/2026-11-27-earnalism-cinematic-film-design.md`:** R1–R12 are unchanged. The episode rules E1–E4 and the shot score are **added**, not substituted. The owner approves each finished film, which becomes one approval per title covering film, episodes and scores (`:363`).
- **Not amended:** `references/publishing.md` (it already says reels and trailers only, `:15-16`) and the ElevenLabs narration spec.

## 10. Dependencies and risks

- **Audio goes live before the film.** `attach_audiovisual_film stage` refuses a live revision that already offers audio. Audio and film must be staged together from a reader-only revision (`attach_audiovisual_audio.py:573-583`, `attach_audiovisual_film.py:44-46`). The ElevenLabs titles are planned to go live on Audio only first, so their films could not then be staged. This is not caused by episodes, but it blocks every film. Root must choose before Phase 3:
  - stage each title's ElevenLabs audio and film together; or
  - write a reviewed "add a film to a live audio revision" design.
- **The 1 GiB film limit.**
  - The cinematic encode is CRF 16 (`film.py:920-921`). A 77-minute film may exceed 1 GiB (`film_bundle.py:66-67`).
  - The pilot measures bytes per minute.
  - If a long title would pass the limit, the fix is an encode setting or a limit change for root and the owner. Splitting into episode files is not the answer (§6, option B).
- **PR #91 must merge first.** `scene-voice`, `film-estimate` and `stills_candidates` exist only on `origin/claude/great-gates-tpoz8n`. Phase 2 cannot start before it merges.
- **The score's weights are uncalibrated until the pilot.** The 75 threshold applies from the start. The cosine inputs stay advisory until `calibrate --record` on owner-labelled pilot shots. A gate's code change re-requires calibration (`film-recipe.md:503-507`).
- **The Claude review uses session capacity.** About 280 shots per 28 minutes, plus redos. Contact sheets keep it manageable. If the owner declines item 1 in §11, the score runs without adherence.
- **The score route for films** is ACE-Step within the cap, otherwise VCSL (`docs/superpowers/plans/2026-11-29-films-for-live-titles.md:238`). `cue` mixes only imported ACE-Step stems bound to the scene (`film-recipe.md:241-246`), so a VCSL bed under a `--shots` film is a separate audiovisual-lane item. Episodes do not change it.

## 11. Open items for the owner (four)

1. **May the Claude vision review count in the score?**
   - Adherence would be 20 of 100 points per shot, judged by the root session against the shot plan.
   - It costs no new money (the existing session) but uses session capacity.
   - If not, adherence stays a reviewer-only check, and the score runs over the other 80 points scaled to 100.
2. **Episode names.**
   - The format would be "Episode *n* · <a phrase in the book's own words from that episode's first half>".
   - The names would be approved by you at each title's approval, together with the film and markers.
   - Confirm the format, or name another.
3. **Vertical trailer reels and outside clearance (a later phase).**
   - 1–2 vertical story reels per title for Shorts and Reels, each linking to the title page.
   - Each needs a per-title clearance outside Earnalism and a vertical budget within the caps. Nothing is posted without you.
   - Approve the phase in principle now, or later.
4. **A paid-motion pilot (Kling, Veo or Luma, about US$21+ per title).**
   - Root recommends **no for now**.
   - If ever, only a one-episode pilot under a budget you set, outside the US$6/US$7 caps.

## 12. Left to the builder

- **The partition's exact weights:**
  - the cost around 240 s;
  - the preference for strong peak scenes at episode ends;
  - how far an act may be merged.
- **Shot-score internals:**
  - each check's curve between the full, review and fail points;
  - contact-sheet batching for the review;
  - the record's file layout.
  The calibration procedure follows `calibrate` (`film-recipe.md:491-516`).
- **The recap threshold:** 12 hours unless the pilot shows otherwise. Also the recap span's exact snapping to shot and clause boundaries within 10–15 s.
- **Overlay styling within `DESIGN.md` tokens:** positions, timings (a 4 s title overlay) and the fullscreen-container approach on desktop. An optional client-built `<track kind="chapters">` only if it needs no new asset or Content-Security-Policy change.
- **How the redo loop is batched into fix jobs** inside one Colab session (4200 s, `film-recipe.md:228-235`). Also the order of Modal and Colab routing within the caps, as `orchestrate` already does.
- **Test design** for every lane, including PostgreSQL integration tests with a fixture film. Fixtures never become release media (`SKILL.md:236`).
