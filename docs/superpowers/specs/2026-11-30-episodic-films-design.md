# Episodic films: 3–5 minute episodes on one film per title, with a score-driven visual loop

**Status: draft for the owner, revised 30 Nov 2026.** The owner has made decisions 2 and 4. Root made decision 1 on the owner's delegation. Decision 3 (the score loop) is specified here. The owner then answered four questions (see "Owner answers (30 Nov 2026)"), and two builder checks (the audiovisual lane's and root's) found gaps. This revision applies all of them. §11 lists what still needs the owner.

Date: 30 November 2026. Author: Root Integration (Claude). Code references are to `10d60ec` on `claude/wonderful-bardeen-s9k90x`, unless a reference names `origin/claude/great-gates-tpoz8n` (PR #91 at `b39dad3`, not yet merged here; "PR #91" below means that branch). Cost figures were recomputed for this revision with PR #91's own pricing functions (`eav/filmestimate.py`) and `production/audiovisual/rates.json`. Spend to date was read from `production/audiovisual/allowance-ledger.json` (last changed in `63557ee`, the same on both branches) with PR #91's `budget.Ledger`.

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
| 3 | **A score-driven visual loop.** Each shot gets a score from 0 to 100, and shots below 75 are regenerated inside a reserve the owner approves with the title's figure. Each episode gets its own score. `film-score` is extended to `film --shots` cuts. The owner approves once per title. | Owner (intent, and answers 3 and 4 below); this design (mechanism) | The request above |
| 4 | **Narration source: ElevenLabs.** Subhajit narrates Bengali, with auditioned character voices. Sakshi narrates English at a faster tempo. One narration per title serves both Audio only and the film, through `eav scene-voice`. A quiet continuous score bed sits under the narration. | Owner | `docs/superpowers/specs/2026-11-30-elevenlabs-narration-design.md:5-13`. Q1 "Quiet bed throughout" (`:443`), Q3 "Sakshi alone" (`:445`) |

**This amends an approved design, and the owner approved the amendment by picking option 2.**
- The approved audiovisual spec splits a film into a "chapter-by-chapter series" only past about 40 minutes (`docs/superpowers/specs/2026-11-23-earnalism-audiovisual-design.md:182`). The film recipe says the same (`skills/earnalism-audiovisual/references/film-recipe.md:24-25`), and so does the skill (`SKILL.md:56`, "series past 40 min").
- Making 3–5 minute episodes for **every** title replaces that 40-minute rule for how the viewer experiences a film.
- This is a deviation from the approved baseline under `AGENTS.md:16` ("Obtain explicit owner approval before any deviation"). The owner approved it in his request ("break every book into a series of 3-5 minutes duration videos … automatically played in sequence") and in his choice ("Go with 'Episode markers on one film per title'").
- The code rule in `eav/scenes.py:9,107-108` (`SERIES_S = 2400.0`) can stay as it is. Every live title is a single Maison unit, and for a one-unit title the series branch produces one film anyway (`scenes.py:105-109`). Only the documents change (§9).

## Owner answers (30 Nov 2026)

The owner answered the four questions root put after the builder checks. They are recorded at `docs/OWNER_TASKS.md:92-96`. Each answer is quoted verbatim, followed by what it means for this design.

### Answer 1: "Add-film step"

- **Meaning.** Root builds a reviewed operations step that attaches a film to a revision that already offers live audio. Audio goes live first, and films follow title by title.
- **Why a new step is needed.** Today `attach_audiovisual_film stage` refuses both cases:
  - it refuses to stage onto a live revision that already offers audio (`refuse_other_live_media`, `operations/management/commands/attach_audiovisual_audio.py:573-583`, called at `attach_audiovisual_film.py:256`; the reason is in its docstring: the clone copies the audio "without its clearance, measurement evidence or timing maps");
  - it refuses to replace a live film (`attach_audiovisual_film.py:250-255`).
- **Scope.** The add-film step is for adding a film where **no film is live**. It is designed in §7.8 as Root's Phase 1 operations work.
- **Not designed here.** Replacing a live film or live audio (for example বিচারক's) is a separate, owner-approved **replace step**. It is listed in §10 and §11 and is not designed in this document.

### Answer 2: "Switch now"

- **Paid film runs pause.** Paid film runs under the 29 Nov plan (`docs/superpowers/plans/2026-11-29-films-for-live-titles.md`) stop now. That plan is **superseded by this design for films**. Root marks it so (§9).
- **What is reused (0 CU), where it fits:**
  - stills already made and owner-picked, adopted with `eav adopt` where an approved shot plan matches (`film-recipe.md:343-363`);
  - the world bibles and their look-books (`lookbook-check`), for example `production/audiovisual/thakurda/specs/world-bible.json` and `production/audiovisual/kshudhita-pashan/specs/world-bible.json` on PR #91;
  - anchor specs, peak lists and music briefs (for example `thakurda/specs/stills-film-01-anchors.json`, `peaks.json`, `music-film-01.json` on PR #91).
- **What is not reused as it stands.** Parler-timed shot plans are re-timed on the ElevenLabs narration. Their cut points sit on Parler's measured pauses (`scenevoice.cut_candidates`), which move with a new voice. An example is the thakurda pilot plan `thakurda/specs/shot-plan-pilot/f01s017.*` on PR #91, and the 345-shot `r1_min` plan behind thakurda's figure (`docs/superpowers/specs/2026-11-30-parler-scene-voice-design.md:76` on PR #91).
- **বিচারক** gets a new episodic film later, on its ElevenLabs narration. It already has a live film, so that work goes through the replace step, not the add-film step.
- **Spend to date** (the ledger at `63557ee`, read with PR #91's `Ledger.modal_title_usd` and `Ledger.spent`). Remaining = cap − spent.

  | Title | Modal spent / cap (US$) | Modal left | CU spent / title cap | CU left |
  |---|---|---|---|---|
  | The Selfish Giant | 0.00 / 6 | 6.00 | 13.90 / 60 | 46.10 |
  | বিচারক | 4.62 / 6 | 1.38 | 53.24 / 100 | 46.76 |
  | ঠাকুর্দ্দা | 0.66 / 6 | 5.34 | 0.00 / 60 | 60.00 |
  | শাস্তি | 0.89 / 6 | 5.11 | 0.00 / 60 | 60.00 |
  | দিদি | 1.10 / 6 | 4.90 | 0.00 / 60 | 60.00 |
  | মানভঞ্জন | 1.98 / 6 | 4.02 | 0.00 / 60 | 60.00 |
  | আপদ | 1.29 / 6 | 4.71 | 0.00 / 60 | 60.00 |
  | নিশীথে | 1.66 / 6 | 4.34 | 0.00 / 60 | 60.00 |
  | মধ্যবর্ত্তিনী | 1.59 / 6 | 4.41 | 0.00 / 60 | 60.00 |
  | ক্ষুধিত পাষাণ | 2.13 / 6 | 3.87 | 0.00 / 60 | 60.00 |
  | প্রায়শ্চিত্ত | 1.19 / 6 | 4.81 | 0.00 / 60 | 60.00 |
  | প্রতিহিংসা | 2.32 / 6 | 3.68 | 0.00 / 60 | 60.00 |
  | অতিথি | 2.71 / 7 | 4.29 | 0.00 / 60 | 60.00 |
  | সমাপ্তি | 2.06 / 7 | 4.94 | 0.00 / 60 | 60.00 |
  | মেঘ ও রৌদ্র | 1.92 / 7 | 5.08 | 0.00 / 60 | 60.00 |
  | The Hungry Stone | no ledger entries (no production record here) | 6.00 | 0.00 / 60 | 60.00 |

  - The caps come from `rates.json:78-81` (US$6, or US$7 for atithi, samapti and megh-o-roudra) and `production/audiovisual/title-caps.json` (100 CU for বিচারক, 60 by default, `eav/budget.py:41`).
  - The shared months so far (November 2026): US$26.11 of the US$42.50 Modal month cap, and 67.14 of the 100 CU Colab month cap.
- **No title's remaining Modal cap covers its film.** The largest remaining Modal cap is US$6.00, and the smallest film figure is about US$14 (§7.2.3). For every title, the Modal share is only the leading jobs that fit what is left, and **the rest goes on Colab**, under the owner's earlier ruling "Keep the caps; rest on Colab" (`docs/superpowers/specs/2026-11-30-parler-scene-voice-design.md:136` and `docs/COORDINATION.md:87` on PR #91). For বিচারক, US$1.38 is less than one batched job (about US$2.28), so its whole film goes to Colab.

### Answer 3: "Yes, within reserve"

- **One decision covers two parts.** The owner's one `film-estimate --record` decision per title covers the first pass **plus a 25 % remake reserve**.
- **What it authorises.** Automatic `-rN` fix jobs inside the reserve. A guard stops fix jobs when the reserve is used up.
- **The reserve is inside the hashed figure.** It is priced as part of the estimate the owner sees, so the `estimate_sha256` the owner records covers it (§7.2.3).
- **The finished film still needs the owner's approval** (§7.7).

### Answer 4: "Yes, count it"

- **Meaning.** The Claude vision review of each still (or of each Wan take's frames) against its shot-plan line counts in the shot score as the 20-point adherence component (§7.2.1).
- **No extra cost.** It runs in the root session, which already looks at every candidate. No API key, connector or new service is involved.
- **How it is handed over.** `orchestrate` writes contact sheets and enters a wait state. The root session reviews them in batches and writes a review record, and then the loop resumes (§7.2.4).
- **How many batches.** About 11 for ঠাকুর্দ্দা's first pass, and at most about 17 with every fix round (§7.2.4).

**Root's own builder check is closed by these answers.** Its question 1 (audio-first staging) is answered by answer 1, question 2 (in-flight films) by answer 2, and question 3 (the adherence hand-off) by answer 4.

## 3. Goals, non-goals, anti-goals

**Goals**
1. Every title's film is watched as numbered 3–5 minute episodes that play straight through, with a cancellable countdown at each episode end, like a premium streaming service.
2. Each episode opens with a hook in its first 10 s, contains a peak, and ends on a turn. The last episode ends with the story's ending.
3. Pictures stay accurately synced to the narration: every cut sits in a narration pause, and captions stay within 100 ms.
4. A per-shot score and a per-episode score drive regeneration, so that money is spent only on failing shots, inside a reserve that the owner approves with the title's figure and inside the existing Modal and Colab caps.
5. Zero change to the data model, Progress, timing maps, OpenAPI or delivery. Episodes are derived from `position_ms`.
6. The owner approves once per title: the film, the episode names, the markers and the score report together.
7. A title's film can be added after its audio is live, without touching that audio (answer 1).

**Non-goals**
- Separate media files per episode (§6, option B).
- Social reels and trailers. They are a later phase that needs outside clearance and a vertical budget (§5).
- Paid motion generators (§6, option C).
- Episode-level analytics events. The funnel spec is approved but not built (play-story §9). An event such as `episode_started` is a later owner decision.
- Autoplay from one title into another title.
- Episode titles burned into the picture. Titles live only in the player, so a renamed episode never needs a re-render.
- Changing film access. Films stay free (play-story Q2), and the Pass and offers are unchanged.
- Video downloads, which remain refused (`library/services.py:180-181`, cited at play-story §6).
- Replacing a live film or live audio. That is the separate replace step (answer 1).

**Anti-goals: these must not happen**
- **Inventing hooks or cliffhangers.** The narration never changes. The film speaks the book's exact text, every unit once (`SKILL.md:169`). There are no cold opens, no reordered scenes and no invented teasers. Hooks come from where the cuts fall and how the peaks are placed, never from new words.
- **Dark patterns.**
  - a countdown that cannot be cancelled or reached by keyboard;
  - autoplay under Save-Data or low data;
  - sound starting on page load;
  - false urgency.
- **Gaming the score.** That means rewriting a plan's numbers to pass, lowering a gate or the 75 threshold, or calling an unmeasured component a pass. "Not judged is never a pass" (`film-recipe.md:463`).
- **Paying to fix free problems.** A sync or framing fault is fixed by retiming, re-planning or re-cropping at US$0, never by regenerating a picture.
- **Spending outside the caps or the reserve.** That includes splitting a job to slip under a cap (`SKILL.md:146`), and building a fix job once the reserve is used up.
- **Posting a full film or a full episode to any social platform** (`references/publishing.md:15-16`).
- **Changing live audio while adding a film** (§7.8).

## 4. Constraints

- **The approved design is binding** (`AGENTS.md:16-21`). The film standard is R1–R12 (`film-recipe.md:91-104`), the house style and the gates. This design adds rules and does not loosen any.
- **Six active regions and adults only** (`AGENTS.md:40`). Publication still needs the title's per-title video clearance and the owner's instruction (`SKILL.md:151`).
- **Money:**
  - Modal is capped at US$42.50 a month across everything and US$6 per title for its whole life, or US$7 for atithi, samapti and megh-o-roudra (`production/audiovisual/rates.json:76-81`). It runs only through the `modal-jobs` workflow (`SKILL.md:185-205`).
  - Colab is capped at 60 CU per title for life and 100 CU per calendar month (`eav/budget.py:41-42`). বিচারক's cap is 100 CU (`production/audiovisual/title-caps.json`).
  - **The title CU cap counts Modal work too.** `film-estimate` checks the whole film's CU, Modal jobs included, against the title's CU cap, and only the Colab part against the month cap (`_cu_over`, `eav/cli.py:9019-9023` on PR #91).
  - The owner's ruling on film budgets is "Keep the caps; rest on Colab" (`docs/superpowers/specs/2026-11-30-parler-scene-voice-design.md:136` on PR #91).
  - Each title's spend to date is in "Owner answers", answer 2.
  - ElevenLabs credits are spent only on narration and only by root. The film reuses the narration at 0 credits (narration spec `:170`, `:402`).
- **Licences:** only the pinned open models (`SKILL.md:179-184`). CLIP is barred because its model card puts deployed use out of scope (`SKILL.md:180`, `film-recipe.md:182`). No paid generator or credit-spending connector may be used, not even for one test (`SKILL.md:182-184`).
- **Disclosure (R9):** no AI notice and no narration-voice credit appears on screen in any film or reel. The disclosure stays in the mp4 metadata and in Maison's title page and player (`film-recipe.md:101`, `client/video.tsx:195`). The Hungry Stone keeps its "AI translation" label (`web/i18n.py:584`, `templates/web/title.html:1`, `templates/web/reader.html:2`).
- **Low data wins** (play-story §4.2 rule 3). No film bytes are fetched on a Save-Data start (`client/story.tsx:258-260`). This design adds that the player never auto-continues at a marker under low data (§7.3).
- **Lanes** (`AGENTS.md`, active ownership, and `docs/COORDINATION.md`):
  - Frontend owns `client/`, `web/`, `templates/` and `static/`.
  - Backend owns `accounts/`, `reader/` and `core/`.
  - Media/commerce owns `library/`, `billing/` and `learning/`.
  - **The audiovisual lane** owns film production and `orchestrate` runs, and implements `eav` film, stills, clips, glide, cue, identity gate, orchestrate and calibrate (`docs/COORDINATION.md:26`). The shared core (`eav/cli.py`, `budget.py`, `colab_jobs.py`, `importer.py`) is edited by both sides, each pulling the other's latest first (`COORDINATION.md:27`).
  - **The skill lane** (`claude/great-gates-tpoz8n`, "audiovisual and skill lane", `COORDINATION.md:11`) owns edits to `skills/earnalism-audiovisual/SKILL.md` and `references/film-recipe.md`.
  - **Root** owns `config/`, `operations/`, `contracts/`, the integration tests, docs and commits. Root also does the adherence review, through the hand-off in §7.2.4.
  - Interfaces are agreed directly between lanes, and only root commits.
- **Contracts first.** The episode cue list is the only coupling between eav, operations, library and web. Its JSON schema goes into `contracts/` before any client or web work starts (§7.4, §8).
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

**Inputs.** The measured ElevenLabs narration, not estimates.
- `eav scene-voice` cuts the approved ElevenLabs job into `film/film-NN/voice/<scene>.wav` at 0 new credits (`origin/claude/great-gates-tpoz8n` `eav/cli.py:8883` `cmd_scene_voice`; narration spec §10 `:402`).
- `scene-timing` measures every scene (`eav/cli.py:8389`; `film-recipe.md:55-60`).
- Scenes are 30–90 s at natural boundaries, and a heading opens a scene (`eav/scenes.py:6-7`, `film-recipe.md:21-23`).
- So a scene end always exists within any 120 s window, except at a scene flagged `over_90s_sentence`.

**Partition (new `eav episodes --plan`, audiovisual lane).** This runs once every scene of the film has timing and before any `plan-shots` approval. It writes `film/film-NN/episodes.plan.json`.
- An episode is a run of whole scenes. A marker is a scene start, so an episode never cuts a scene, a sentence or a word.
- **Length:**
  - Target 180–300 s.
  - Hard bounds 150–360 s. A partition outside them is refused. (This is a refusal of the partition, which re-partitioning always fixes for free. It never refuses a scene's shot plan.)
  - Inside the hard bounds and outside the target, the length check (E4, §7.2.2) loses points.
- **Acts (পরিচ্ছেদ chapters):** a chapter heading (as recognised in `eav/film.py:1024-1028`) is an act boundary, and episodes nest inside acts.
  - Act lengths measured on the sources at 10.6 chars/s range from about 2 to about 25 minutes. For example ঠাকুর্দ্দা has 13.0 + 15.1, অতিথি has six acts of 4.7–12.1, and মধ্যবর্ত্তিনী has acts of 1.9 and 2.3.
  - An act shorter than 150 s joins the episode next to it. That episode then crosses one heading, and the heading keeps its own caption cue (`film.py:1024`).
  - Titles with no headings have no acts: The Selfish Giant, আপদ, ক্ষুধিত পাষাণ, নিশীথে, The Hungry Stone.
- **Choice:** a dynamic programme over scene ends that minimises the summed squared distance from 240 s. It forces act boundaries where allowed and prefers ends after a scene whose peak can close an episode (§7.2.2, E3). The builder owns the exact weights.
- **Output:** for each episode, `n`, `act`, its scenes, and `episode_end: true` on its last scene. Episode names are proposed later, at assembly (§7.4).

**Counts.** These are estimates at about 10.6 characters per second. The real lengths come from the measured ElevenLabs takes.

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
- Each shot carries the sha256 of its media and of every input it read: `gate.json`, `face.json`, `motion.json`, the identity record and the adherence review record.
- It runs on picked stills and imported Wan takes before `film --shots`, and again on the media recorded in the cut. A shot whose media and plan line are unchanged reuses its review by sha256, so the cut does not need a second review.

| Component | Points | Stills: measured by (existing code) | Wan takes: measured by | Scoring |
|---|---|---|---|---|
| **Identity** against the anchor | 20 | The identity gate: YuNet and SFace, earring size and torso red against the bible's `anchor_file` (`eav/identitygate.py:5-14,61`; `film-recipe.md:442-461`). DINOv2-small person-crop cosine from the stills gate (`eav/colab_jobs.py:149-159`). SFace cosine (advisory) | The identity gate on frames at 10 %, 50 % and 90 % (`identitygate.py:20,75`). DINOv2 does not run on takes: it is recorded as `not_applicable` for the take, which is allowed because it is advisory | Gate pass 20, review 10, fail 0. Both cosines are recorded and **advisory** until calibrated: DINOv2 is marked UNCALIBRATED (`colab_jobs.py:153-154`), and SFace did not separate the labelled set (`identitygate.py:5-6`). After `calibrate` on the pilot's owner-labelled shots, they may move points, but only through a recorded threshold file, as the other gates do (`film-recipe.md:491-516`). See "Identity rules" below for not-applicable and not-run. |
| **Period** | 15 | OWLv2 with eight labels in the stills gate: six anachronism labels, plus utility pole and modern high-rise (`film-recipe.md:176-181`). The period lexicon (`eav/periodcheck.py:10`, `references/period-lexicons.json`) | OWLv2 runs only in the paid stills job (`film-recipe.md:176`), not on takes. A take is image-to-video from its picked still (the item's `image`, `film-recipe.md:218`), so the take **inherits its start still's OWLv2 verdict**. Anything the motion adds is judged by the adherence review of the take's frames, which records a period finding. The component takes the lower of the two | Clean 15, `needs_review` 8, certain detection 0. A take with no recorded period finding in its review is `review` (8), never clean. The lexicon is checked on the **shot's prompt before generation**, as `lookbook-check` does for the bible (`eav/cli.py:7786`). A lexicon hit is a $0 plan fix, never a scored defect. |
| **Anatomy** | 15 | Facegate: double or missing pupil, asymmetry, eye off the face, morph, glow (`eav/facegate.py:65`; `film-recipe.md:419-440`). MediaPipe hand count and detached hands (`film-recipe.md:178-179`) | Facegate on the clip's sampled frames (`facegate.check`, `facegate.py:675`; clip rules at `:23`). Motiongate on the take (`eav/motiongate.py:101`). MediaPipe hands do not run on takes, so **hands are judged by the adherence review** on the motion gate's contact sheet of every 4th frame, which exists for the "hands-and-eyes review" (`motiongate.py:14`) | Each check is pass full, review half, fail 0, and the component is split evenly over the checks that apply. `not_judged`, where the plan names a character, counts as review (`film-recipe.md:463-467`). A take whose review records no hands finding counts the hands check as review. |
| **Technical** | 15 | The thresholds `film-score` already uses: sharpness against the film's median Laplacian (`SOFT_RATIO 0.35`, dark stills exempt at `DARK_LUMA 0.18`), enlargement ≤ 1.5× (`STILL_MAX_UPSCALE`), and crop loss ≤ 30 % (`CROP_MAX_LOSS`) (`eav/film_quality.py:75-81`) | Sharpness against the median of the film's takes, and crop loss. Enlargement is **not applicable** to a take: an 896×512 take is about 2.1× to the 1920×1080 frame (`film.FRAME`, `film.py:443`) by the plan's approved `wan_res`, which no regeneration can change | 5 points each, split evenly over the checks that apply. For a glide, enlargement is the maximum over the move (zoom and overscan), and a pull-back below the `zoom0` rule is already refused (`film-recipe.md:205-207`). |
| **Sync** | 15 | The shot's in-cut sits in a narration pause of at least 120 ms within ±80 ms. Its caption cues sit within 100 ms of their clause. These are the existing limits `PAUSE_MIN_S`, `CUT_WINDOW_S` and `CUE_TOL_S` (`film_quality.py:52-54`) | The same | Cut 10, captions 5. Before assembly it is measured on the plan's cut times against `<scene>.timing.json`; on the cut, against the assembled film. |
| **Adherence** | 20 | **The Claude vision review of the still against its shot-plan line**: `subject`, `framing`, `layer`, `motion`, `bible_refs` and the scene's `fidelity` note (R7) (`film-recipe.md:61-68`). Done by the root session through the hand-off in §7.2.4 | The same review of 3 frames of the take (10 %, 50 %, 90 %) plus its motion contact sheet, which also gives the take's period and hands findings | Matches 20, partly matches (wrong framing or a missing named object) 10, contradicts the text or plan 0. It formalises the "look at every candidate at full size" step that is already required (`film-recipe.md:193-195`). Counted by owner answer 4. |

The six components total 100.
- A component that is **not applicable** is left out, and the total is scaled to 100 over the components that apply. Not applicable means only: identity for a shot whose plan line has empty `bible_refs`, motiongate on a still, and enlargement on a take.
- A component that **could not be measured** (a gate not run, no review recorded) puts the shot in `review`. It is never a pass and never a trigger for a paid redo. **Exception:** a gate whose not-run is already a `qc` failure stays a **block**: `not_run:identity` and `not_run:faces` (`film-recipe.md:456`, `:524`, `:528`).

**Identity rules (builder check B5).**
- **"No person in the shot" comes from the plan, not from the picture.** Identity is not applicable only when the shot's plan line has empty `bible_refs`. `plan-shots` requires the list, "empty when no bible character is on screen" (`eav/shotplan.py:224-226`).
- **"No face found" is never not applicable.** Where `bible_refs` names a character and the gate finds no face, the identity gate already calls it review (`identitygate.py:20`, `film-recipe.md:452-453`). The score gives it 10 and lists it for a person to look at.
- **An identity-gate `not_run` stays a block.** Missing weights, a character without `anchor_file`, a changed anchor or no anchor face make the gate `not_run:identity`, which fails `qc` (`film-recipe.md:454-456`). The score records the shot as `blocked`, not `review`, and no paid redo is built for it, because a new picture cannot fix a missing anchor. The fix is the free one: supply or repair the anchor and run the gate again.

**On the Claude review.**
- It spends no new money: it runs in the existing root session, the same session that already looks at every candidate. No API key, connector or new service is involved, and `eav` only reads the recorded review file.
- It does use that session's capacity. §7.2.4 sets the batch size and the number of batches.
- CLIP cannot stand in for it: CLIP is barred by licence.
- The owner has agreed that it counts (answer 4).

**Verdict per shot, and which fix it gets.** The free fixes always come first.

| Result | Action | Cost |
|---|---|---|
| ≥ 75 and no certain gate fail | pass | 0 |
| Lost points only in **sync** | Retime or re-plan the cut (`plan-shots` re-approval). Never a new picture | $0 |
| Lost points only in **technical** crop or enlargement | Re-frame (glide `zoom0`/`pan_y`) or re-plan the shot | $0 |
| A small local defect (a bindi, an earring, a glow, a stray letter) | `retouch`, `touchup`, `clip-touchup` (`SKILL.md:70-93`) | $0 |
| `blocked` (an identity or face gate not run) | Repair the anchor or the weights and run the gate again | $0 |
| < 75, or a certain fail, in identity, period, anatomy or adherence | **Regenerate** in the film's next automatic fix job (`-rN`, §7.2.3) with a changed prompt or seed. Then import, gate, review, score again | inside the reserve (§7.2.3) |
| Redo cap reached, or the reserve used up, and still < 75 | Re-plan the shot as a glide or a different composition (free). If that is impossible, the shot goes on the owner's list with its score. The owner may accept it with a recorded reason (`picks/gate-overrides.json`, as the existing gates allow) | $0 |
| Any other component unmeasured | `review`: a person looks. No paid redo until it is measured | $0 |

**Redo caps per shot:**
- **Still:** at most 2 fix rounds, so at most 3 images in all.
- **Wan shot:** the first pass budgets **2 takes** per Wan shot (§7.2.3). At most **1 extra take**, the third, comes from the reserve. That keeps inside the recipe's "Budget 2–3 seeds per action shot" (`film-recipe.md:227`).
- After the cap, the shot is re-planned or goes to the owner, as narration lines become `listen` lines after 3 redos (`SKILL.md:153`).

#### 7.2.2 The episode score (0–100; gate 80)

`episodes --score` writes `quality/episodes-NN.json` from the cut and its plan. **Every check is a score item.** None of them is a `plan-shots` refusal, so no check can make a scene infeasible: `scenevoice.r1_min`'s feasibility and `plan-shots`' R1–R3 and R12 refusals are unchanged (`eav/shotplan.py:336-356`). `plan-shots` only **prints** the E1 and E3 measurements for an episode's first and last scene, as advice.

| Check | Points | Rule |
|---|---|---|
| **E1 Hook** in the first 10 s | 25 | Narration starts within 2 s of the marker (the scene lead-in is 0.85 s), worth 5. At least two shots fall in the first 10 s, so the first cut comes by 5 s, worth 10. The opening shot's adherence review marks it a hook, for example a face reacting, an action, or a question in the words, worth 10. For episode 1 the 10 s are counted after the title card. A miss loses points; it never refuses the plan. |
| **E2 Peak placement and strength** | 25 | Replaces "peak present", which every episode won, because every scene has an R3 peak (`shotplan.py:341-354`). The episode's **main peak** is the latest R3 peak inside it. **Placement, 15:** full when the main peak lies at 55–90 % of the episode's length, falling linearly to 0 at 30 % and at 100 %. A peak early in the episode leaves its second half without a climb. **Strength, 10:** full when the main peak's shot scores ≥ 85, 5 at 75–84, 0 below 75. The peak shot is the picture the episode rests on. |
| **E3 Ends on a turn** | 30 | The last scene is `episode_end`, worth 10. Its peak lies at 75–85 % of the scene, inside R3's 70–85 % band, worth 10: a scene planned at 70–74 % keeps R3 and simply earns 0 here. The reviewer records that no shot after the peak resolves the turn, worth 10. The title's last episode is judged instead on ending with the story's last line, the credits and END. |
| **E4 Length** | 20 | Full points for 180–300 s, falling linearly to 0 at 150 s and at 360 s. |

- **Fixes:** re-partition (free), re-plan an episode's closing or opening scene (`plan-shots` re-approval, which voids that scene's approval: `film-recipe.md:124-126`), or re-pick the opening shot.
- **Below 80 after the fixes:** the owner may accept the exact score at title approval (`--accept-episode-score <n>`, recorded), as `--accept-film-score` works today (`SKILL.md:154`).
- **No cold open inside the chain.** Episodes 2..n start exactly where the previous one ended, in the book's order.

#### 7.2.3 The figure, the reserve and automatic fixes

**Batching decision: film-wide batched jobs, not per-scene jobs.**

The two shapes, priced with PR #91's own functions (`filmestimate._stills_jobs`, `_clips_jobs`, `_price`) on ঠাকুর্দ্দা's **measured 345-shot plan** (9 Wan shots of 2 chained clips, 336 glides, 28 scenes; `docs/superpowers/specs/2026-11-30-parler-scene-voice-design.md:76` on PR #91):

| Shape | 1 take per Wan shot | 2 takes per Wan shot (this design) |
|---|---|---|
| Film-wide batched jobs (`film-estimate` today) | US$17.61 / 16.8 CU: 4 stills jobs, 4 film_clips sessions | US$25.34 / 25.1 CU: 4 stills jobs, 7 film_clips sessions |
| One stills job and one film_clips job per scene (`orchestrate` today) | US$66.91 / 53.6 CU: 56 jobs | US$71.86 / 59.7 CU: 56 jobs |

- **The audiovisual lane's check is right that the two disagree.**
  - `film-estimate` prices film-wide batches (`filmestimate.py:35-47,71-89`).
  - `orchestrate` builds one job per scene and kind, `<slug>-<kind>-<scene>` (`orchestrate.py:291-294` on PR #91), and `scene_state` asks for a film_clips job in every scene, for its glides' depth maps even where there is no Wan shot (`cli.py:2085-2100` on PR #91).
  - Each job pays a set-up: about 0.80 CU for a stills job (`decode_s` 900 + `export_s` 120 + `gate_setup_s` 300 at 1.94 CU/h, `rates.json:11-22`) and about 0.74 CU for a film_clips job.
  - The lane's "about US$35" is the 28 per-scene stills jobs alone (US$35.23 / 25.9 CU). With the 28 per-scene film_clips jobs added, the per-scene total is US$66.91 / 53.6 CU at 1 take, as above.
- **Root picks film-wide batched jobs.** The reasons:
  - **Per-scene jobs do not fit the caps.** At 2 takes plus the 25 % reserve, per-scene ঠাকুর্দ্দা is 74.6 CU, over its 60 CU title cap, which counts Modal CU too (`_cu_over`, `cli.py:9019-9023` on PR #91). Batched, it is 31.4 CU.
  - **Batching changes nothing a viewer sees.** The images, gates, picks and plan approvals are the same. Only the set-ups are shared.
  - **The pieces mostly exist already.** A stills job is split into chunks of at most 3,600 s (`_build_chunks`, `cli.py:3539` on PR #91; chunk ids `<group>-c<i>of<n>`, `colab_jobs.py:1850`). A film_clips job is split into sessions `<id>-1..k` (`cli.py:3415-3417`). Item keys are already scene-prefixed, `<scene_id>-<k>` (`film-recipe.md:172-173`).
- **What the new job shape needs** (audiovisual lane, shared core):
  - **A film-wide spec.** `job stills|film_clips` accepts `"scenes": [<scene ids>]` in place of `"scene"`. The R11 approval check (`cli.py:3399-3405`) and `_film_clips_scene_spec` run for each listed scene, and the record's job row keeps the scene list.
  - **Scene lookups by membership.** `scene_state`'s job lookups (`j["scene"] == sid`, `cli.py:2067`) and `_pending_scene_jobs` match a scene that the job lists.
  - **One build per film and kind.** `orchestrate` builds the batch once every scene of the film is at `stills_build` (or `clips_build`). Contact sheets stay grouped by scene.
  - **Naming.** The first attempt is `<slug>-<kind>-f<NN>`, for example `thakurda-stills-f01` and `thakurda-film-clips-f01`; its chunks and sessions keep the existing suffixes. These ids cannot clash with per-scene ids such as `thakurda-stills-f01s001`: `_id_used` matches only `-c` and `-r` suffixes (`orchestrate.py:297-303`).
  - **Fix lineage.** Fix round *N* of a film's kind is `<slug>-<kind>-f<NN>-r<N>`, for example `thakurda-stills-f01-r1`. Its base, the first attempt, exists before any fix, so `_require_fix_base` accepts it as it stands (`cli.py:430-445`), and `earlier_attempt` already treats a split first attempt's parts as the base (`budget.py:1050-1070`). A fix job holds only the failing shots' keys.
  - **The estimate prices this shape.** The lane is fixing `film-estimate` in #91. Whatever lands, the estimate must price exactly the jobs `orchestrate` will build. Until the batched shape lands, an estimate of per-scene jobs is the honest one, and no title starts paid stages under this design before the batched shape lands (§10).

**The figure: what the owner's one decision covers.**
- **The first pass:**
  - 1 candidate per shot (`stills_candidates`, `cli.py:8930` on PR #91, owner 30 Nov "1 candidate per shot");
  - **2 takes per Wan shot**, each a full chain of the shot's clips (builder check B4). The recipe budgets 2–3 seeds per action shot (`film-recipe.md:227`), and the first pass takes the recipe's lower bound. `filmestimate` prices one chain per Wan shot today (`filmestimate.py:98-104`), so the lane adds the take count to it;
  - the depth map of every glide still;
  - Wan at 896×512;
  - the batched shape above;
  - music excluded, as today (VCSL at US$0 where ACE-Step would pass the cap).
- **The reserve.** It is 25 % of the first pass, in CU and in US$.
  - `filmestimate.estimate` returns it inside the same dict: `reserve: {share: 0.25, cu, usd}`, plus `figure_cu` and `figure_usd` (the first pass plus the reserve).
  - `filmestimate.sha256` hashes the whole dict (`filmestimate.py:131-132`), and `film_estimate_decided` matches that hash (`cli.py:9113` on PR #91). So the reserve is inside the figure the owner records, and any change to it is a new decision.
  - `film-estimate --record` writes `figure_usd`, `figure_cu` and the reserve beside the existing `usd` and `cu` (`cli.py:9104` on PR #91).
  - The Modal hold in `orchestrate` compares the **figure**, reserve included, with the Modal cap left (`_film_estimate_hold`, `orchestrate.py:544-584` on PR #91). The title-CU check compares `figure_cu` with the title's CU room (`_cu_over`).

**ঠাকুর্দ্দা, corrected** (the measured 345-shot plan; the real figure is re-made on its ElevenLabs timing):
- **First pass:** US$25.34 / 25.1 CU. That is 4 stills jobs (US$8.21 / 6.86 CU) and 7 film_clips sessions (US$17.13 / 18.23 CU).
- **Reserve (25 %):** US$6.34 / 6.27 CU.
- **Hashed figure:** **US$31.68 / 31.4 CU**. This replaces the earlier US$17.61 / 16.8 CU, which priced 1 take per Wan shot and no reserve.
- **Split as the owner ruled:**
  - Modal: US$4.55, the first two stills chunks, within the US$5.34 left.
  - Colab: 21.2 CU of the first pass. The reserve is spent Modal-first, but US$0.79 is left, which is below the smallest fix job (about US$1.48), so the reserve's 6.27 CU also lands on Colab. That makes 27.5 CU on Colab.
  - The title check: 31.4 of 60 CU. The month check: 27.5 of 100 CU.

**Automatic fix jobs (builder checks B1 and B3).**
- **Today** a fix id needs the owner: `orchestrate` holds a used id with "the orchestrator never names an -rN fix" (`orchestrate.py:500-507` on PR #91), and `SKILL.md:147` says "A re-run needs the owner first and a new fix id".
- **With answer 3**, `orchestrate` may name a fix id, under all of these conditions:
  - only ids of the film-level lineage `<slug>-<kind>-f<NN>-r<N>`;
  - stills: N ≤ 2. film_clips: N = 1 (the per-shot redo caps, §7.2.1);
  - only for shots whose current score is < 75 or that carry a certain gate fail, and that no free fix in §7.2.1 can repair;
  - only while a `film_estimate/owner_decided` event matches the current estimate's sha256, reserve included.
- **Everything else stays the owner's.** Legacy ids (`orchestrate.py:306-317`), per-scene ids, any `-r3` stills or `-r2` film_clips fix, and every flag in `REFUSED_FLAGS` (`orchestrate.py:48-50`) still wait on the owner.
- **The guard** (a new orchestrate check, audiovisual lane):
  - **Reserve used** = the sum, over the film's fix-lineage jobs, of each job's settled CU (or its reserved forecast while open), with Modal jobs counted by both their CU and their US$.
  - **The test.** A fix job is built only if its derived forecast fits in **reserve CU − reserve used**, and, if it is routed to Modal, its US$ fits in reserve US$ − Modal reserve used.
  - **When it does not fit,** no fix job is built. The step becomes an owner `cap` hold that says "reserve used", and the remaining shots below 75 go to the owner's list with their scores. `orchestrate` never asks for more money by itself.
  - **The usual cap checks still run.** `job` and `modal-request` still refuse past every cap (`SKILL.md:146`).
  - **Splitting a fix job to fit the reserve is refused,** just as splitting under a cap is.
- **Order of spending:** the lowest scores first, stills before Wan.
- **Stage order:** all still fix rounds finish before the owner's pick and before the first film_clips pass. So the depth maps are made once, in the first film_clips pass, for the final picks (`cli.py:2085-2086` asks for depth by the pick's sha256), and Wan takes start from final stills.

**Worked check of the reserve for ঠাকুর্দ্দা (6.27 CU).**
- Suppose 30 % of the 345 stills fail the first pass (104), half of those fail again (52), and some Wan shots need their third take.
- Stills `-r1`: 104 images, 1.90 CU (US$2.24). Stills `-r2`: 52 images, 1.35 CU (US$1.68).
- film_clips `-r1` with 3 retakes (2 clips each, one session): 2.77 CU.
- The total is 6.02 CU, which fits.
- A fourth retake would need a second session, 1.42 CU more, for 7.44 CU. The guard stops it, and that shot goes to the owner's list.

**Unit costs** (rates at `rates.json:11-22,61-71`, priced through `filmestimate`):
- one more still in a running stills job is about 0.011 CU (US$0.011);
- one more 896×512 clip is about 0.34 CU (US$0.27);
- a stills job's set-up is about 0.80 CU, and a film_clips set-up is about 0.74 CU. That is why fix rounds are film-wide.

**Every title, indicative.** These figures are scaled by minutes from ঠাকুর্দ্দা's measured plan (shots, scenes and Wan shots in proportion; batched; 1 candidate; 2 takes; plus the 25 % reserve). Each title's real figure comes from `film-estimate` on its ElevenLabs timing, and the owner records that figure.

| Title | First pass US$ / CU | Figure with reserve US$ / CU | Modal (leading jobs that fit what is left) | Colab (first pass + reserve) | Title CU check |
|---|---|---|---|---|---|
| The Selfish Giant | 11.56 / 11.4 | 14.45 / 14.2 | 4.03 | 10.9 | 14.2 of 46.1 left |
| বিচারক (new episodic film, via the replace step) | 19.10 / 19.0 | 23.88 / 23.8 | 0 (US$1.38 left is below one job) | 23.8 | 23.8 of 46.8 left |
| ঠাকুর্দ্দা (measured) | 25.34 / 25.1 | 31.68 / 31.4 | 4.55 | 27.5 | 31.4 of 60 |
| শাস্তি | 25.52 / 25.3 | 31.90 / 31.6 | 4.55 | 27.7 | fits |
| দিদি | 27.70 / 27.5 | 34.63 / 34.4 | 4.55 | 30.5 | fits |
| মানভঞ্জন | 27.70 / 27.5 | 34.63 / 34.4 | 2.28 | 32.5 | fits |
| আপদ | 27.90 / 27.7 | 34.87 / 34.6 | 4.55 | 30.8 | fits |
| নিশীথে | 30.69 / 30.4 | 38.36 / 38.1 | 2.28 | 36.1 | fits |
| মধ্যবর্ত্তিনী | 30.78 / 30.5 | 38.47 / 38.2 | 2.28 | 36.2 | fits |
| ক্ষুধিত পাষাণ | 33.30 / 33.1 | 41.62 / 41.4 | 2.28 | 39.5 | fits |
| প্রায়শ্চিত্ত | 33.30 / 33.1 | 41.62 / 41.4 | 4.55 | 37.5 | fits |
| প্রতিহিংসা | 35.72 / 35.6 | 44.65 / 44.5 | 2.28 | 42.6 | fits |
| The Hungry Stone | 39.47 / 39.1 | 49.34 / 48.9 | 4.55 | 45.0 | fits |
| অতিথি | 45.70 / 45.8 | 57.13 / 57.2 | 2.28 | 55.3 | 57.2 of 60: tight |
| সমাপ্তি | 48.74 / 48.8 | 60.93 / 60.9 | 4.55 | 57.1 | **over 60** |
| মেঘ ও রৌদ্র | 66.49 / 66.7 | 83.11 / 83.4 | 4.55 | 79.6 | **over 60, first pass alone** |

- **Fixed: the মেঘ ও রৌদ্র check.** The earlier draft said মেঘ ও রৌদ্র fits by taking the Modal share off its CU. That was wrong: the title CU cap counts Modal CU too (`_cu_over`). Its figure is about 83 CU against 60, and সমাপ্তি's is about 61. Neither fits as designed. This is an owner decision (§11, item 4). At 1 take per Wan shot they would be about 54.9 and 40.2 CU, but that is a deviation from the recipe's 2–3 seeds.
- **No title's Modal cap covers its film** (answer 2). Every film is mostly Colab.
- **Schedule.** Across the 16 titles the Colab part is about 610 CU, reserves included. At the 100 CU Colab month cap that is about six months of the shared allowance, with বিচারক and any other Colab work in the same months. The Modal parts total about US$54, inside the US$42.50 shared month cap over two months. This is a schedule, not new spending.

#### 7.2.4 The adherence review hand-off (owner answer 4)

The review is done by root. Film production and `orchestrate` runs belong to the audiovisual lane (`COORDINATION.md:26`). So the hand-off crosses lanes through files, and each file has one writer.

1. **orchestrate writes the request (audiovisual lane).** After a stills job, a fix job or a film_clips job is imported and gated, `orchestrate` writes contact sheets and the request `quality/shots/review-request-<job>-<k>.json` (`earnalism.audiovisual-review-request.v1`). Each entry holds:
   - the shot key, the image or take sha256 and the plan-line sha256;
   - the plan line itself (`subject`, `framing`, `layer`, `motion`, `bible_refs`, the scene's `fidelity` note);
   - the sheet path and tile position.

   It then enters a new wait state, `adherence_review`, which is waiting on root. No shot of that job is scored or fixed until the record exists.
2. **The sheets.**
   - A sheet tiles 6 shots, each at least 640 px wide, with its plan line printed beside it.
   - A Wan take's tile shows its frames at 10 %, 50 % and 90 %, and the request lists its motion contact sheet.
   - **A batch is 6 sheets, at most 36 shots.** That is small enough to judge each shot at a useful size in one pass.
3. **Root reviews and writes the record.** The root session reads the sheets and opens any tile at full size when it is unclear. It writes `quality/shots/review-<job>-<k>.json` (`earnalism.audiovisual-adherence-review.v1`). For each shot the record holds:
   - the adherence verdict (`match`, `partial`, `contradicts`) with notes;
   - the period finding and, for takes, the hands finding;
   - the `hook` flag that E1 uses;
   - the image sha256 and plan-line sha256 copied from the request;
   - the reviewer `"claude-root-session"`, the model id and the time.

   Only root writes review files. The audiovisual lane only reads them.
4. **The loop resumes.** On the next `orchestrate --run`, a review whose hashes match the request clears the wait. `shot-score` runs, and any fix job follows (§7.2.3). A review with a stale hash is ignored, and the shot is requested again. Files travel by the branches' normal merge, and root tells the audiovisual lane when a review has landed.
5. **The owner's pick comes after.** The `stills_pick` wait stays the owner's (`orchestrate.py:66-67` on PR #91). It now comes once, after the fix rounds, with each shot's score beside it.

**How many review batches a title needs.** The number is ⌈first-pass stills / 36⌉ + ⌈Wan takes / 36⌉ + the fix rounds' batches. Unchanged media in the cut reuses its review by sha256.
- **ঠাকুর্দ্দা's first pass:** 345 stills is 10 batches, and 18 takes (9 Wan shots × 2) is 1 batch, so **11 batches**.
- **With fix rounds** as in the worked check: `-r1` (104) is 3 batches, `-r2` (52) is 2, and the takes' `-r1` is 1. That is **at most about 17** for the title.
- **The range across the catalogue:** about 6 batches for The Selfish Giant and about 29 for মেঘ ও রৌদ্র, first pass only.

### 7.3 The player: rail, countdown, recap and end card (Frontend lane)

This all lives in `client/video.tsx` (`FilmPlayer`), with pure rules in `client/story-state.ts` plus tests, styles in `static/maison/app.css` and strings in `web/i18n.py`. The client reads the episode cue list in the shape fixed by `contracts/film-episodes.schema.json` (§7.4). That schema lands before this work starts.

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

**Contract first (root).** The cue list is the only coupling between the four lanes. So before any eav, library, client or web work, root lands:
- `contracts/film-episodes.schema.json`, the JSON Schema of `earnalism.audiovisual-film-episodes.v1`;
- a golden example beside it, for example `contracts/film-episodes.example.json`.

The schema fixes:
- the keys `unit_id`, `mp4_sha256` and `duration_ms`;
- `acts: [{n, title, start_ms}]` and `episodes: [{n, act, title, start_ms, end_ms, recap: {start_ms, end_ms} | null}]`;
- the bounds: contiguous episodes covering `[0, duration_ms]`, 150–360 s each, names of at most 60 characters, and a recap of 10–15 s inside an earlier episode.

eav writes to the schema. `library/film_episodes.py` validates against the same rules. The web boot passes the parsed list through unchanged. Each lane's tests load the golden example.

**How it works. Each step has a precedent in the code.**
1. **eav, audiovisual lane.**
   - `film --shots` writes `film/film-NN/film.episodes.json` from the approved episode plan and the frame-aligned starts (`cli.py:5751`), in the contract's shape.
   - `bundle-film` (`cli.py:7629`, `eav/film_bundle.py:63-84`) copies it into the bundle and lists it in the unit row as the optional pair `episodes` and `episodes_sha256`. This copies the optional `timing` and `timing_sha256` pair already accepted at `attach_audiovisual_film.py:24-31,76`.
2. **operations, root lane.** `read_film_bundle` accepts the second optional pair (`attach_audiovisual_film.py:155-161`). It:
   - checks the sha256;
   - folds it into `bundle_sha256` only when present, so older bundles keep their hash (the timing precedent is at `:218`);
   - validates it through the library reader before any upload;
   - stores the parsed list in `validation_evidence.media_assets[<video id>].episodes`, next to `timing_sha256` (`:374-390`).
   - The staging refuses a list whose `mp4_sha256` or `duration_ms` differs from the measured film.
3. **library, media lane.**
   - A new `library/film_episodes.py`, a pure validator modelled on `library/film_timing.py:22,39`, implementing the contract's rules.
   - It also provides `episodes_for(video_asset)`, which reads the evidence as `prepared_audio` does (`library/services.py:1219-1229`).
4. **web, frontend lane.** `_film_bootstrap` (`web/views.py:1146`) adds `episodes` and `acts` to each chapter dict (`:1188-1190`), or `null`. The exact-key test `web/test_video_film.py:54` is updated.

A published film cannot be replaced in place (`attach_audiovisual_film.py:250-255`). So episode names and markers are approved **before** staging, and a later rename needs a new revision through the replace step. That is acceptable, because none of these episodic films is live yet.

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

1. `scene-voice` on the owner-approved ElevenLabs narration, then `scene-timing` on every scene.
2. **`episodes --plan`.**
3. `plan-shots`. For an episode's first and last scene it **prints** the E1 and E3 measurements, as advice only (§7.2.2).
4. `lookbook-check`.
5. **`film-estimate`**: the first pass plus the 25 % reserve. The owner's `--record` is one decision per title (answer 3).
6. The film-wide stills job (1 candidate), gates, the **adherence review hand-off** (§7.2.4), **`shot-score`**, then automatic still fix rounds inside the reserve.
7. `pick` (the owner, with scores).
8. The film-wide `film_clips` job (2 takes per Wan shot, plus the depth maps), the review hand-off, `shot-score` on the takes, then the automatic takes fix inside the reserve.
9. music and `cue`.
10. `film --shots`, which also writes `timing.json` and `film.episodes.json`.
11. `qc`, then `film-score` (≥ 80), then **`episodes --score`** (≥ 80).
12. **Owner approval of the title.**
13. Root stages and publishes the film with the **add-film step** (§7.8), after the title's video clearance and the owner's instruction.

**The owner's one approval per title** works "as with narration": it is bound to sha256 values and recorded only on the owner's stated words (`review` and `film-estimate --record` work this way: `cli.py:8119`; `cli.py:9104` on PR #91).
- It covers:
  - the film mp4 sha256;
  - `film.episodes.json`, with its names, markers and recaps;
  - the shot-score report and its review records;
  - the episode score;
  - the spend against the figure and the reserve.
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

### 7.8 The add-film step (owner answer 1; Root, Phase 1 operations)

A new phase of `operations/management/commands/attach_audiovisual_film.py`: `add-film <slug> --publisher <public_id> --bundle <dir> --evidence <docs/evidence/...json>`. Publishing uses the existing `publish` phase. The step adds a film to an edition whose live revision offers reader and audio and has **no film**.

**What it validates, before any clone, upload or write:**
1. **The live revision fits the case.**
   - It offers `audio` and has `audio_chapter` assets with `validation_evidence.audiovisual_audio`.
   - It carries **no** `video` or `video_captions` asset, and `access_policy.video` is `deny`. Where a film is live, the step refuses and names the replace step.
   - It has passing public-domain clearance (`has_public_domain_evidence`, as at `attach_audiovisual_film.py:257-258`).
2. **The live audio is complete,** with the same checks a fresh audio publish passes:
   - every `audio_chapter` passes `prepared_audio` (`library/services.py:1219-1228`);
   - it has its `media_assets` entry, its `offline_piece_manifests` entry, and its measured timing maps (paragraph, and sentence where the audio has one) bound to its sha256 and the live text hash;
   - the live `publication_clearance` passes and covers `audio` in `format_evidence` (`record_clearance`, `attach_audiovisual_audio.py:912-940`).
   - If the live revision carries a public sample (`preview_audio`), its `audio_preview` evidence is complete too.
3. **The film bundle,** exactly as `stage` reads it:
   - `read_film_bundle` with its timing map and the `episodes` pair (§7.4);
   - the timing geometry check against the live text (`check_timing_geometry`, `attach_audiovisual_film.py:294-319`);
   - the episode list against `contracts/film-episodes.schema.json` and the measured film.
4. **The film evidence:**
   - `check_film_evidence` (`attach_audiovisual_film.py:224-233`), with `formats` naming `reader` and `video`;
   - **the same narration**: the film evidence names the narration job and its approved take-set digest, and the step refuses when it differs from the one named by the live audio's clearance evidence. The audiovisual lane adds that field to both bundles' evidence drafts (`bundle-audio`, `bundle-film`).

**How it keeps the live audio untouched.**
- **It never writes to the live revision.** It works on a clone (`clone_revision`, `library/services.py:1168-1211`). The clone copies every audio byte to a new private key with `copy_verified` at the same sha256 (`:1186-1193`), and copies the rights unapproved (`:1207-1209`).
- **It carries the audio's evidence onto the clone,** as `stage-preview` already does for a sample on a live audio revision (`attach_audiovisual_audio.py:673-760`):
  - the `audiovisual_audio` marker (`:690`);
  - each audio asset's `media_assets` entry, re-keyed to the copied asset (`:731`);
  - fresh `offline_piece_manifests` for the copied keys (`storage.prepare_audio_pieces`, `:706`);
  - **every** measured timing map of each audio asset, paragraph and sentence, with its `chapters`, re-anchored to the clone's paragraphs and checked with `validated_segments`. Here add-film is stricter than `stage-preview`, which copies only the first map per asset (`:654`) and does not copy `chapters` (`:740-741`). See §10;
  - the public sample and its `audio_preview` evidence, when one is live.
- **Only the film is new.** The film is attached as `stage` attaches it (`attach`, `attach_audiovisual_film.py:335-396`: the private R2 upload, the film timing map, `access_policy.video = "free"`).
- **Rights and clearance.**
  - `approve_rights` re-approves the copied audio and reader rights and adds video read rights (`attach_audiovisual_audio.py:942-961`).
  - The clearance records `format_evidence` with `audio` carried from the live clearance, and with `reader` and `video` from the film evidence. It binds every ready asset hash. This needs a small change to `record_clearance`, which today accepts prior evidence only from a draft of the same live revision (`:919-924`).
- **A check before the draft is offered for publishing.** The draft's set of `audio_chapter` sha256 values equals the live set. Each carried map's segments equal the live map's under the anchor translation. `prepared_audio` passes on every copied asset. `access_policy.audio` is unchanged. Any difference refuses, and the draft is left for review.

**Browser acceptance** (publish):
- `publish` already demands a passing browser report for the draft's exact `content_sha256` that covers **every** medium on the draft (`attach_audiovisual_audio.py:598-607`). On an add-film draft that is `audio_playback` and `video_playback`, plus `audio_preview` when a sample is carried.
- The report is made on the staff draft path (`?mode=film`, play-story §3.2) and records:
  - Audio only plays from the carried timing, with follow-along on the same sentences as the live revision;
  - the film plays with captions, the episode rail and the countdown;
  - Film↔Audio handover both ways lands at the mapped place (`switch_position`);
  - a Save-Data start fetches no film bytes;
  - the grant expiry is renewed and playback resumes.
- **Integration test (root):** `integration_tests/test_film_playback.py` gains an add-film case on PostgreSQL with its own `MAISON_TEST_DB_NAME`. A fixture edition is live with reader and audio. The test runs `add-film`, asserts the live revision's rows, maps and evidence are byte-for-byte unchanged, asserts the draft's audio equals the live audio, then publishes with a report and plays both media.

**What listeners and readers see when it publishes.** Publishing retires the old revision (`library/services.py:1139`). Saved places on a retired revision resume at the same chapter's start (`reader/services.py:403-415`, "LLD 7, 10"). Every live title is one unit, so **that is the start of the story**.
- Only a text-correction revision moves readers' places (`move_reader_state`, `library/services.py:1068-1082`; `operations/revision_remap.py:63-93`), and no path moves audio places.
- Because the text and the audio bytes are unchanged, a carry would be exact. The add-film step would record a media-addition map (old unit and anchor to new). The media lane's `move_reader_state` and root's `remap_reader_state` would then move reader places and audio places when the unit's audio sha256 is unchanged.
- This changes behaviour stated in the approved LLD, so it waits for the owner (§11, item 5).

**Rollback.**
- **Before publish:** leave the draft unpublished. Nothing public has changed. The draft's private objects stay, because nothing is deleted.
- **After publish:** a reviewed `rollback-film <slug>` phase builds a reader-and-audio revision from the live one without its film. That needs `clone_revision` to skip given asset kinds (`video`, `video_captions`), an interface change for the media lane, so nothing is deleted from a clone. The phase then carries the audio as above, sets `access_policy.video` to `deny`, records reader and audio clearance, and publishes after a browser report covering `audio_playback`. The film revision is retired, not deleted. Its private R2 objects stay, so the film can be added again later with the same bundle.
- **Rehearsal:** both directions run in the integration test before the first real title.

**Not designed here: the replace step.** This is replacing a live film or live audio, for example বিচারক's live film, and its audio when its ElevenLabs narration replaces the live narration. It needs its own owner-approved design (§11, item 6).

## 8. Rollout

1. **Phase 0 (no spend).**
   - The owner's four answers are recorded (`docs/OWNER_TASKS.md:92-96`).
   - **Paid film runs under the 29 Nov plan are paused now.** Root marks that plan superseded for films (§9).
   - The spend to date per title is recorded (answer 2).
   - The owner approves this revision and answers §11.
   - Root amends the documents in §9, except the skill and recipe text, which the skill lane edits.
2. **Phase 1 (no spend; lanes in parallel, contract first).**
   - **Root, first:** `contracts/film-episodes.schema.json` and its golden example (§7.4). No client or web work starts before it lands.
   - **Root:** the `episodes` pair in `read_film_bundle`, the **add-film step** and `rollback-film` (§7.8), and the integration tests. `integration_tests/test_film_playback.py` gains:
     - a fixture film with an episode list, showing the countdown and Cancel by keyboard, no auto-continue under Save-Data, the recap only after a gap, and Progress written only outside the recap;
     - the add-film and rollback cases (§7.8).

     `e2e/production/accessibility.spec.mjs` gains the overlay checks.
   - **eav (audiovisual lane):**
     - `episodes`, `shotscore`, the `film-score` extension and the bundle pair;
     - the film-wide job shape, the film-level fix lineage and the reserve guard (§7.2.3);
     - the reserve inside `filmestimate` and its hash;
     - the `adherence_review` wait and the review request (§7.2.4);
     - the narration digest in both bundles' evidence (§7.8);
     - unit tests for all of the above.
   - **Skill lane:** the `SKILL.md` and `film-recipe.md` edits in §9.
   - **Media lane:** `film_episodes.py`, and the `clone_revision` skip-kinds option for rollback.
   - **Frontend:** rail, countdown, recap, end card and low-data behaviour, with `story-state` tests.
   - Use PostgreSQL and a separate `MAISON_TEST_DB_NAME` per lane (`AGENTS.md`).
3. **Phase 2: one pilot title, then the owner.**
   - **Which title:** the first title whose ElevenLabs narration is scored and owner-approved, in the narration order (narration spec §3, "Keep the order").
     - **The Selfish Giant** comes first: 3 episodes, English, about 13.8 minutes at speed 1.08 (narration spec `:184`). It tests the rail, countdown, recap and end card cheaply. Its existing first-pass stills may be adopted at 0 CU where an approved shot plan matches (`film-recipe.md:343-363`).
     - If its tempo retake is approved after ঠাকুর্দ্দা's narration, **ঠাকুর্দ্দা** (2 acts, about 7 episodes, character voices) is the pilot. It keeps the narration spec's answer to the film lane (`:144`).
   - **Before any paid stage:** PR #91 has merged, the batched job shape and the reserve guard have landed, and the owner has recorded the pilot's figure with its reserve.
   - **The owner reviews the pilot** on the staff draft path (`?mode=film` on a draft, play-story §3.2):
     - the episodes as played;
     - the names;
     - the shot and episode score reports;
     - the spend against the figure and the reserve.
     - Calibration of the score weights is recorded from that review.
   - The pilot goes live through the add-film step after its audio, on the owner's instruction.
   - Nothing else starts its paid stages before that review.
4. **Phase 3:** the remaining titles in narration order. Audio goes live first, and each film follows through the add-film step. Each is approved once by the owner. The per-title video clearance and the owner's instruction are required before publish (`SKILL.md:151`). বিচারক waits for the replace step.
5. **Phase 4 (later, owner decisions):** 1–2 vertical trailer reels per title, after outside clearance and a vertical budget.

## 9. Changes by lane, and approved documents amended

| Lane | Files | Change |
|---|---|---|
| Root | `contracts/film-episodes.schema.json` and its example (first), `operations/management/commands/attach_audiovisual_film.py` (the `episodes` pair, `add-film`, `rollback-film`), `operations/management/commands/attach_audiovisual_audio.py` (`record_clearance` carrying audio evidence), `integration_tests/test_film_playback.py`, `e2e/production/accessibility.spec.mjs`, the docs below, `docs/OWNER_TASKS.md` | The contract, the add-film step and its rollback, browser and accessibility checks, and the adherence review records (written by the root session) |
| Audiovisual (eav, `orchestrate`) | `eav/episodes.py` (new), `eav/shotscore.py` (new), `eav/filmestimate.py`, `eav/film_quality.py`, `eav/film_bundle.py`, `eav/shotplan.py` (advisory E1/E3 prints only), `eav/cli.py`, `eav/orchestrate.py`, `eav/colab_jobs.py`, `eav/budget.py`, tests | Partition, shot and episode scores, `--shots` film-score, the bundle pair, the film-wide job shape, the fix lineage and reserve guard, the reserve in the figure and its hash, the review request and wait, the owner approval record. Production and `orchestrate` runs. |
| Skill | `skills/earnalism-audiovisual/SKILL.md`, `references/film-recipe.md` | The skill and recipe text listed below |
| Media/commerce | `library/film_episodes.py` (new) plus tests; `library/services.py` (`clone_revision` skip-kinds for rollback) | Validator and `episodes_for`. No migration. `billing/` unchanged. |
| Frontend | `client/video.tsx`, `client/story.tsx`, `client/story-state.ts` and its tests, `web/views.py` (`_film_bootstrap`, a story-boot checkout flag), `web/i18n.py`, `web/test_video_film.py`, `static/maison/app.css` | Rail, countdown, recap, end card, low-data stop at markers, strings. They start after the contract lands. |
| Backend | none (unless the owner approves the place carry, §11 item 5) | Progress, preferences and core are unchanged |

**Approved documents this design amends** (root edits them once the owner approves this design; the skill lane edits the skill and recipe):
- **`docs/superpowers/specs/2026-11-23-earnalism-audiovisual-design.md:182`, "Long books":** the 40-minute series rule gives way to 3–5 minute episodes on one film per unit, for every title.
- **`skills/earnalism-audiovisual/references/film-recipe.md`** (skill lane):
  - §1 (`:24-25`): series past about 40 minutes becomes episodes for every title;
  - §3: add `episode_end` to the paper edit;
  - §5 (`:227`): the first pass budgets 2 takes per Wan shot, and a third comes only from the reserve;
  - §9: assembly writes `timing.json` and `film.episodes.json`;
  - §10: the shot and episode scores, the review hand-off and the automatic fixes inside the reserve;
  - §14 (`:643-681`): film-score covers `--shots`.
- **`skills/earnalism-audiovisual/SKILL.md`** (skill lane):
  - `:47`, stage order;
  - `:56`, "series past 40 min";
  - `:147`, a film-level `-rN` fix inside a recorded reserve is built by `orchestrate`, and every other fix id still needs the owner;
  - `:154`, the film-score row now covers `--shots` cuts.
- **`docs/superpowers/specs/2026-11-30-play-story-design.md`:**
  - **§3.2**, film-only row: no auto-continue at markers under low data;
  - **§3.3**, inside the player: the part list becomes the episode rail, plus the countdown, recap and end card;
  - **§4.2**, rule 3: low data also stops at every marker;
  - **§7**, accessibility: keyboard, live region, reduced motion and fullscreen for the overlays;
  - **§8**, language: new strings (`episode`, `next_episode_in`, `cancel_autoplay`, `previously`, `skip_recap`, `watched`, `read_the_story`, `hear_full_narration`) and Bengali names kept as `lang="bn"`;
  - **§11**: add that the episode list rides in evidence with no new asset kind, under `contracts/film-episodes.schema.json`;
  - **§12**: files above.
  - **Unchanged:** §4.1, §4.3, §4.4, §5, §6, §9 and §10. Their texts stay as approved.
- **`docs/superpowers/specs/2026-11-27-earnalism-cinematic-film-design.md`:** R1–R12 are unchanged. The episode rules E1–E4 and the shot score are **added**, not substituted. The owner approves each finished film, which becomes one approval per title covering film, episodes and scores (`:363`).
- **`docs/superpowers/plans/2026-11-29-films-for-live-titles.md`:** marked **superseded for films** by this design (answer 2). Its reusable inputs (world bibles, look-books, anchors, peaks, music briefs, picked stills) carry over.
- **`docs/superpowers/specs/2026-11-30-parler-scene-voice-design.md` (PR #91), §C:** its thakurda figure (US$17.61 / 16.8 CU) is superseded by §7.2.3. The cost of `scene-voice` and the R1-minimum search are unchanged.
- **`docs/COORDINATION.md`:** add that the adherence review records are written by root, and that the audiovisual lane only reads them.
- **Not amended:** `references/publishing.md` (it already says reels and trailers only, `:15-16`) and the ElevenLabs narration spec.

## 10. Dependencies and risks

- **Audio goes live before the film: answered by the add-film step.** It is Root's Phase 1 work (§7.8), and every film in Phase 3 depends on it.
- **The replace step is separate and not designed.** বিচারক's new episodic film, and its ElevenLabs audio replacing its live narration, both wait for a replace design the owner approves.
- **The 1 GiB film limit.**
  - The cinematic encode is CRF 16 (`film.py:920-921`). A 77-minute film may exceed 1 GiB (`film_bundle.py:66-67`).
  - The pilot measures bytes per minute.
  - If a long title would pass the limit, the fix is an encode setting or a limit change for root and the owner. Splitting into episode files is not the answer (§6, option B).
- **PR #91 must merge first.** `scene-voice`, `film-estimate` and `stills_candidates` exist only on `origin/claude/great-gates-tpoz8n`. Phase 2 cannot start before it merges.
- **The batched job shape must land before paid stages.** Until it does, `orchestrate` builds per-scene jobs, which cost about 2.4× the batched figure in CU and 2.8× in US$ at 2 takes per Wan shot (§7.2.3). No title starts its paid stages under this design before the shape and the reserve guard land.
- **সমাপ্তি and মেঘ ও রৌদ্র do not fit their 60 CU title caps** with the figure and the reserve (§7.2.3). This is an owner decision (§11, item 4). অতিথি is tight at about 57 of 60.
- **The figures before ElevenLabs timing are indicative.** Every title's figure apart from ঠাকুর্দ্দা's measured plan is scaled by minutes, and even ঠাকুর্দ্দা's plan is Parler-timed. Each owner decision is made on `film-estimate`'s figure from the ElevenLabs timing, and a changed plan is a new decision (`film_estimate_decided`, `cli.py:9113` on PR #91).
- **The score's weights are uncalibrated until the pilot.** The 75 threshold applies from the start. The cosine inputs stay advisory until `calibrate --record` on owner-labelled pilot shots. A gate's code change re-requires calibration (`film-recipe.md:503-507`).
- **The review uses root session capacity:** about 11 batches for ঠাকুর্দ্দা's first pass and up to about 29 for মেঘ ও রৌদ্র (§7.2.4). A title waits in `adherence_review` until root clears it, so the batches are scheduled with root's other work.
- **Places reset on add-film** unless the owner approves the carry (§7.8, §11 item 5).
- **A gap found in `stage-preview`.** It copies only the first measured timing map of each chapter and drops its `chapters` (`attach_audiovisual_audio.py:654`, `:740-741`). A sample staged on an audio revision with sentence maps would publish without them. This is root's own lane. Root fixes it with the add-film step's carry code, before any title with sentence maps stages a sample.
- **The score route for films** is ACE-Step within the cap, otherwise VCSL (`docs/superpowers/plans/2026-11-29-films-for-live-titles.md:238`). `cue` mixes only imported ACE-Step stems bound to the scene (`film-recipe.md:241-246`), so a VCSL bed under a `--shots` film is a separate audiovisual-lane item. Episodes do not change it.

## 11. Open items for the owner

Answered on 30 Nov 2026: the Claude review counts (answer 4). The add-film step, the switch, and automatic fixes inside a reserve are answers 1–3. These remain:

1. **Episode names.**
   - The format would be "Episode *n* · <a phrase in the book's own words from that episode's first half>".
   - The names would be approved by you at each title's approval, together with the film and markers.
   - Confirm the format, or name another.
2. **Vertical trailer reels and outside clearance (a later phase).**
   - 1–2 vertical story reels per title for Shorts and Reels, each linking to the title page.
   - Each needs a per-title clearance outside Earnalism and a vertical budget within the caps. Nothing is posted without you.
   - Approve the phase in principle now, or later.
3. **A paid-motion pilot (Kling, Veo or Luma, about US$21+ per title).**
   - Root recommends **no for now**.
   - If ever, only a one-episode pilot under a budget you set, outside the US$6/US$7 caps.
4. **সমাপ্তি and মেঘ ও রৌদ্র are over their 60 CU title caps.**
   - Their figures with the reserve are about 61 and 83 CU (মেঘ ও রৌদ্র's first pass alone is about 67).
   - The choices:
     - (a) raise their caps in `production/audiovisual/title-caps.json`, as বিচারক's is 100. That would be about 65 and 90 CU, all free Colab allowance, at the cost of months in the schedule;
     - (b) approve 1 take per Wan shot for these two titles, a deviation from the recipe's 2–3 seeds, which gives about 40 and 55 CU;
     - (c) hold them until their ElevenLabs timing gives the real figure, and decide then.
   - Root recommends (c), then (a) if the real figure is still over.
5. **Saved places when a film is added.**
   - Publishing the add-film revision sends every listener and reader of that title back to the start of the story. That is today's approved behaviour for a new revision, because every title is one unit.
   - Root recommends a carry, since the text and audio are unchanged and the carry would be exact. The carry needs the media lane's `move_reader_state` and root's `remap_reader_state`.
   - Approve the carry, or accept the reset.
6. **The replace step** (বিচারক's live film, and its narration when the ElevenLabs version replaces it).
   - It needs its own design.
   - Say when to write it. Root suggests after the pilot goes live.

## 12. Left to the builder

- **The partition's exact weights:**
  - the cost around 240 s;
  - the preference for strong peak scenes at episode ends;
  - how far an act may be merged.
- **Shot-score internals:**
  - each check's curve between the full, review and fail points;
  - the record's file layout, within the schemas named in §7.2.1 and §7.2.4.
  The calibration procedure follows `calibrate` (`film-recipe.md:491-516`).
- **E2's curve shape** between the stated points, if the pilot shows the 55–90 % band is too wide or too narrow.
- **The recap threshold:** 12 hours unless the pilot shows otherwise. Also the recap span's exact snapping to shot and clause boundaries within 10–15 s.
- **Overlay styling within `DESIGN.md` tokens:** positions, timings (a 4 s title overlay) and the fullscreen-container approach on desktop. An optional client-built `<track kind="chapters">` only if it needs no new asset or Content-Security-Policy change.
- **Modal and Colab routing of the film-wide jobs and fix rounds** within the caps, as `orchestrate` already routes jobs (`filmestimate.split`, `filmestimate.py:117-128`).
- **Test design** for every lane, including PostgreSQL integration tests with a fixture film. Fixtures never become release media (`SKILL.md:236`).

## Owner answers, second round (30 Nov 2026)

- **Long titles:** "Raise their caps". `production/audiovisual/title-caps.json` sets সমাপ্তি to 65 CU and মেঘ ও রৌদ্র to 85 CU. Shot density is unchanged.
- **Place across revisions:** "Start again". Publishing a new revision (add-film or replace) keeps today's behaviour: readers and listeners restart. No place carry-over is built.
- **Episode names:** "Number + phrase". The format is "Episode N · <short phrase from that part of the text>". Root proposes the names at title approval and the owner approves them.
