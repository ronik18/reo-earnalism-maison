# Film recipe: the cinematic audiobook film

**No person in the review loop (owner, 24 December 2026; [autonomy](autonomy.md)).** Where this file says the owner or a person reviews, listens, watches, picks or signs off creative work, that step is met by an independent review (`review/independent/*.json`, `eav.independent-review/1`, `eav/indreview.py`): a reviewer that did not make the work, named as itself, bound to the sha256; a model is said to have heard only through a validated audio check for that language, else the record says `listening: nobody` and the publish verdict says so. Publishing, spending, rights, waivers and scores below a pass mark stay the owner's own words.

Landscape 1920×1080 at **24 fps** for Maison review and YouTube. The full text, unchanged, read in the
Earnalism Voice over a hand-made animated short of the story: one picture per phrase group, a camera
that always moves, real animation only where the text names an action, a cue written for each scene
and sound under every picture. It never claims character acting: it is illustrated cinema.

Authority: `docs/superpowers/specs/2026-11-27-earnalism-cinematic-film-design.md` (approved 27 Nov
2026; it wins over `2026-11-23-earnalism-audiovisual-design.md` for the film, the narration and the
score). The owner rated the first বিচারক film 6/10: too static, narration still mechanical. This
recipe is the standard that fixes both. The spec says what; this page says which command does it.

**Stage order for a film (per scene, as the CLI's `Next:` line walks it):** voice (v4 passages, each
retimed and `voicecheck`ed inside `import-take`) → `scene-timing` → `plan-shots` (approved) → stills +
gates → `pick` → `film_clips` (the Wan shots and the glide stills' depth maps) → the scene's own `job music`
→ `cue` → then `film --shots` → `qc` → independent review. The paper edit needs the measured narration, so the
voice comes first.

## 1. Plan (`plan`)

- Scenes of 30–90 s at natural boundaries (paragraph ends; a heading opens a scene). A paragraph
  longer than 90 s splits at sentence boundaries; a single sentence longer than 90 s stays one scene
  and is flagged `over_90s_sentence`.
- A chapter heading closes the scene before it and opens the next (a heading is always a scene's first line).
  If one sits inside a scene where jobs already exist, `plan` refuses; `episodes --plan` names the scene and the
  route is `rebase-source` (the owner decides how the scene is split).
- **Episodes for every title** (not only long ones): `episodes --root R --film N --plan` partitions the measured
  scenes into 3-5 minute episodes of whole scenes, with acts from chapter headings, into
  `film/film-NN/episodes.plan.json` (each scene gets `episode_end`: true on an episode's last scene). Run it after
  `scene-timing` and before `plan-shots`; it is refused once the owner has approved the title (only the owner's
  `episodes --supersede --by --reason` withdraws that). A long chapter-by-chapter series is not a separate route.
- Read the flags `plan` prints. A flagged scene is reviewed, not silently re-split.
- The old "one keyframe per 8–15 s" is gone: the shot plan decides the picture count (R2, below).

## 2. World bible (before any still)

Write it once per title (`<root>/specs/world-bible.json`) and reuse it in every prompt:

- **Period and place**: era, region, architecture, clothing, objects that must be right.
- **Palette and light**: 3–5 colours, one light family (e.g. "late afternoon, warm low sun").
- **Lens and look**: the house style ([visual-style.md](visual-style.md)); the job builder appends it
  to every stills prompt, so never write a second style.
- **Character sheets** for every recurring person, parents included: one fixed line (age, face,
  hair, clothing, one distinguishing detail such as eye colour, mole, jewellery, sari border),
  repeated word for word in every prompt. Named minors (Hem, 14) appear only in dignified close-ups;
  "daughters" in general are drawn as grown young women unless the text requires a child.
- **Anchor stills** per person, generated first and reviewed; the character-lock gate compares
  against them (R6).
- **Review list** (checked on imported stills, never written into a prompt: FLUX.1-schnell runs at
  guidance 0 with no negative prompt and draws what a negative names): text, letters, logos, watermarks,
  extra fingers, modern objects. Say exclusions positively, naming what is there instead: "bare plaster
  wall", "plain white borderless widow's sari, bare wrists and ears", "1880s men's dhoti and chador",
  "unlettered paper".

## 3. The paper edit: `plan-shots` (R11, before anything is generated)

Each scene's **two-column AV script** (time | audio | visual), shot list and compute estimate is
approved before any stills, clips or cues are built. Claude and an independent reviewer approve each
scene; an independent review accepts the reference scene and each finished film (24 Dec 2026).

0. Parler titles: `scene-voice` (section 5) writes the scene timing from the unit edges; the shots are planned at
   **Parler pace** (owner, 30 Nov 2026). Cut candidates are unit boundaries, matched clause pauses, measured breaths
   (0.15 s at -38 dBFS) and one **tail cut** at speech end + 0.3 s, in the R4 tail with no words (the input names it
   a final shot with `"beats": "tail"` and empty vo). No cut falls mid-word or without a measured pause. Shots may be
   **shorter than 4 s** (the 27 Nov 4-8 s floor is replaced for these films); R1 (new information at least every 6 s),
   R2's 6 s density and 12 s ceiling, R3 and R12 (one Wan shot per scene) are unchanged. A stretch over 6 s inside one
   unpunctuated clause becomes the scene's single Wan shot (chained clips, each with its own `actions`). For an input
   whose beats leave a stretch over 6 s, `plan-shots` prints the exact stretches and the legal cut times; the
   deterministic search is `shotplan.r1_min`. Shots with `split: "position"` rows are checked by the reviewer. A clause with no 0.15 s pause that no plan can cut within R1 and R12 is root's call under the standing delegation (references/autonomy.md; the owner granted the first ones in person): a scene's input may carry `breath_min {seconds (0.05-0.15), reason}` (who allowed it and how the shorter pauses were measured; `software/scripts/grant_breath.py` writes it), which lets those pauses be cut on for that scene only; the plan records it and the standard stays 0.15 s for every other scene. A shot may also carry `cut_at` (seconds): the cut before it then sits at that time instead of the middle of the measured pause, which must contain it (no word is cut); use it only where the middle leaves the shot before a few milliseconds over R1 and a pause longer than 0.15 s allows an earlier cut.
1. Narration for the scene is imported and re-timed (section 5). Then `scene-timing --film N --scene <id>`
   measures it: each retimed passage's pauses are mapped in order to its punctuation (`retime.clauses`), placed
   on the scene by the join's recorded offsets, and written to `film/film-NN/shots/<scene>.timing.json`
   (`timing` `[{start, end, text}]`, `length_s`, `lead_in_s`, `tail_s`). A passage whose pause count does
   not match its punctuation stops with both counts (tune `--min-pause`/`--threshold-db`, or time it by ear
   into the input's `timing`); nothing is guessed.
2. Write the planner input `film/film-NN/shots/<scene>.input.json`: `spine` (one sentence),
   `fidelity` (the reviewer's R7 note), `motifs` (R8), `shots` (`beats: [first, last]`, `subject`, `framing`,
   `motion` `wan|glide|static|hosted|sketch`, `layer` `present|memory|imagined`, `transition_in` `cut|dissolve|match` (`slide`, opt-in, below),
   `bible_refs`, `camera` for glides, `wan_res` `1280x704|896x512` for Wan, `actions` for a Wan shot over 6 s,
   `sound`, `plants`) and `peak {shot, at}`. Without its own `timing` the input uses the `scene-timing` file
   (its `length_s` too: the last shot runs into the tail, captions end with the words), and the approval
   records that file's sha256 as well. A glide's `camera` may carry `zoom0`, `pan_y`, `near_gain`, `flat`,
   `sweep`, `drain`; the plan passes them through, type-checked.
3. `python3 -m eav.cli plan-shots --root R --film N --scene <id> [--bible world-bible.json]` writes
   `<scene>.json` and the AV script, prints rule codes, and exits 1 while a hard rule (R1–R3, and R12: the Wan limit) fails; it also prints the scene's
   estimated US$.
4. Approve: `plan-shots … --approve --by Claude --reviewer <name>` (a plan over the Wan limit also needs the owner's
   `--allow-wan-over <N> --reason "<why>"`, section 4). The reviewer must be a different
   person; the approval records the **sha256 of the input file**, so editing the input afterwards
   voids it. A job or `cue` built for a scene whose plan is not approved is refused.

Cut points are punctuation boundaries, plus measured breaths of at least 0.15 s inside long clauses.
Cuts fall in the middle of the pause between beats, about 0.3 s before the key noun or verb, never
mid-word. Coverage per scene: an establishing wide, a close-up of whoever perceives or acts, at least
one insert of a concrete noun the text names, imagined/remembered/future material bracketed by the
perceiver's face, a reaction on emotional verbs. Layers of time (present, memory, imagined) each get
a grade; dissolves only between layers; hard cuts or match cuts inside a layer; the last shot of a
scene matches the first light of the next.

## 4. The rules, R1–R11 (the owner's 27 Nov re-review) and the R12 cost limit: what the code enforces and what it does not

The middle column is the spec's standard. The right column names only the code that enforces it; anything
marked **reviewer only (not enforced)** is checked by Claude, the independent reviewer and the owner, and no
command claims it.

| Rule | Standard | Enforced by (and what is not) |
|---|---|---|
| **R1** New information | No stretch longer than 6 s without a new subject, action or composition. A camera glide alone adds none | `plan-shots`: a non-Wan shot over 6 s, and a Wan shot over 6 s with fewer `actions` than one per 6 s (each a continuation's own action); `qc new_info` (frame similarity on the film) |
| **R2** Shot density | At least one shot per 6 s of narration (shots = max(ceil(s/6), beats)); 4–8 s per shot (Parler films: shorter shots allowed, 30 Nov 2026), up to 12 s only for a performed action | `plan-shots`: shot count ceil(s/6), non-Wan over 8 s, any shot over 12 s. **Not enforced:** the 4 s minimum and the `beats` term (reviewer only) |
| **R3** Peak | One marked peak per scene at 70–85% of the way through, a planted preceding shot that motivates it, at least 4 s on screen, a mark in the sound (silence or a synced effect) | `plan-shots` (position, length, plant); `cue` silences the music there and `qc peak_silence` checks it |
| **R4** Sound matches picture | Every visible sound source is heard; day/night ambience matches; each scene ends with a J- or L-cut into the next | `qc sound_on_picture` (every sfx a shot lists has a placed entry over that shot); the join leaves a 2 s room-tone tail. **Not enforced:** day/night match and the J/L-cut itself (reviewer only) |
| **R5** Captions | On by default, muxed as a track (burned-in on request); ≤ 2 lines, ≤ 42 characters per line, 1–7 s per cue, ≤ 15 characters per second for Bengali | `film --shots` writes them within the limits; `qc captions` re-checks the written file |
| **R6** Character lock | Every on-screen person has a bible entry and an anchor still; automatic check of eye colour/count, mole, jewellery, sari border | `plan-shots` (bible refs exist); the still gate checks eye count, hands, anachronisms and DINOv2 similarity to the anchor; the `identity` gate (`qc`, `film --shots`) enforces earring size and torso red against the bible's `anchor_file` and the scene's other shots. `eav identity-film --root <title>` rolls the per-scene identity reports up over the whole film (`qc/identity-film.json`): a scene where half or more of a character's judged shots are off the anchor on earring size or torso red is named (a whole scene drifting together is only `review` in its own gate), a scene whose median anchor cosine is a robust outlier among at least four is listed as an advisory face drift, and scenes with no judged shot are listed. Verdict `pass`, `review` or `not_run`, never `fail`: advice for the reviewer, not a gate. **Not enforced:** eye colour, mole, jewellery other than earring size, sari border, age and build (reviewer only, at full size; the identity sheet shows ears and torso) |
| **R7** Fidelity | No frame contradicts the current or neighbouring scene's text (a "shut carriage" has no open window) | reviewer only: the `fidelity` note, `R7?` flag when absent |
| **R8** Motifs | Each scene reuses at least one earlier motif, changed (the empty bed, the birdcage, the slats) | `plan-shots` flags `R8?` when a scene declares no `motifs`; `retention` warns when a scene after the first declares none or none an earlier scene declared (`retention.motif_chain`, advice only). Whether the motif is *changed* is reviewer only |
| **R9** Opener, closer, disclosure | 0.5–1 s of breath before the first word; a title card; closing credits naming the author only, before the logo lockup. No AI notice and no narration-voice credit appears in any film or reel (owner, 28 Nov 2026): the disclosure lives off-screen (Maison's title page and player, and each media file's metadata) | `import-take` joins each scene with a 0.85 s lead-in; `scene-timing` measures and warns outside 0.5–1 s; `retention` also warns (advice) when the cold-open line lands after the first 10 s (`retention.hook_window`; the 30 s `cold_open` rule stays the gate); `film --shots --title --author` makes the cards (`--narrator` is still accepted, never rendered, and prints a notice); every film mp4 carries `comment` and `description` = "Illustrations and narration are AI-generated (Earnalism)." |
| **R10** Audio and safety | Master −16 LUFS ±1, true peak ≤ −1.5 dBTP; ≤ 3 flashes a second; luminance jumps over 25% only on a deliberate cut | `film --shots` and `qc` (loudness, true peak, flashes against the planned cuts) |
| **R11** Paper edit first | Each scene's AV script, shot list and compute budget approved with a stopwatch pass before generation | `plan-shots --approve`; jobs declaring `"scene"`, `cue` and `film --shots` refuse unapproved scenes |
| **R12** Cheap film (owner, 29 Nov 2026, "C plus B") | A film is mostly slow camera glides over stills; Wan clips only for a scene's key beat(s), so a scene costs about US$1–2 | `plan-shots`: more `motion: "wan"` shots than the limit is a refusal that names the shots and the limit. The limit is `rates.json` `film_max_wan_shots_per_scene` (owner-set), else 1; the title's `orchestrate.json` `max_wan_shots_per_scene` may only lower it (a higher value is refused). Only the owner may allow more, at approval (below). Not applied to a plan that is already approved |

**R12 in practice (C plus B).** Plan a scene as slow glides over stills, with Wan for the one beat the narration
turns on. Glides give no new information by themselves (R1), so a glide-led plan still cuts to a new shot at least
every 6 s: a shot that is not Wan may run at most 6 s (R1), and R2's 8 s is only the ceiling for a Wan shot's
performed action. A Wan shot over 6 s needs one declared action per 6 s. `plan-shots` prints, with the rules, the
scene's Wan count against its limit and "estimated Modal cost per scene: US$X (estimate, each job priced alone;
batching lowers it)": the stills job and the `film_clips` job priced alone from `rates.json` (`budget.gpu_seconds` and
the `modal_usd_per_hour` table, the forecast functions the jobs use), with every clip of every Wan shot counted,
continuations included; jobs that batch several scenes share the fixed set-up, so batching lowers it. Without a rates.json
(`--rates`, or the one `orchestrate.json` names) the limit is 1 and the cost is "not estimated".

R12 limits Wan *shots*, not clips: a long Wan shot is a chain of clips and costs more, which is why the estimate
counts every clip. The override is the owner's alone: only the owner gives it, the coordinator (`orchestrate`) can never
pass `--allow-wan-over`, and `--by` is free text as everywhere in this CLI. `plan-shots … --approve --by <name> --reviewer <name> --allow-wan-over <N> --reason
"<the owner's words>"` approves a plan with exactly N Wan shots and records `approved.wan_over {limit, allowed,
wan_shots, by, reason}` (also printed under the AV script). It needs `--approve`, `--by` and `--reason`, and it is
refused when the plan is within the limit or when N differs from the plan's Wan count (the recorded ceiling is exactly
what was allowed). An approval also records its `wan_shots` (the shot numbers); a job refuses a stored plan whose Wan
shots differ from them. Plans approved before R12 (scene 14 of বিচারক has two Wan shots and four clips with the
continuations) have no such record and are not re-judged: the limit applies at the next `plan-shots` run. Note that
any `plan-shots` run, refused or not, rewrites `<scene>.json` and so drops an existing approval (a plan, once
approved, is re-run only to be changed); a re-plan of scene 14 needs the override or a lower count.

Layer grades: each shot is colour-graded by its `layer` after it is rendered (`film.render_shot`, filters in
`references/layer-grades.json`): present is the house look and is left alone, memory is muted and warm, imagined is
cooler and lifted. The looks are the implementer's defaults, not yet reviewed by the owner; changing a filter
re-renders that layer's cached shots. The grade applies to still, glide and Wan shots alike; the reviewer still checks the light. `plan-shots` also prints advice-only `L1?`–`L7?` lines from recurring reviewer findings (`software/eav/shotlint.py`; never a refusal): L1 dissolve only between layers and a layer change needs one; L2 more than one layer flip per 12 s; L3 a lettered object (ledger, petition, cheque…) with no plain/unlettered qualifier; L4 the same camera move three shots running, or fewer than 3 distinct moves in 8+ glides; L5 a visible flame with no flame sound; L6 a person word with empty `bible_refs`; L7 neighbouring shots whose subjects overlap by half or more. The `?`-suffixed codes (`R7?`, `R8?`) are
reviewer flags, never refusals. Every enforced rule is a refusal: do not rewrite the plan's numbers to pass,
change the shot.

**No holds.** A picture that contradicts its words, including a still borrowed from a neighbouring
shot, is a failure. A failed still is regenerated or the shot re-planned, never filled with a
neighbour. `qc` (`hold_hashes`) flags a scene that reuses one still file within the scene with no animated beat between (it does not catch borrowing across scenes). (The CLI's `hold` command is the old pre-cinematic stopgap that shows a neighbouring still;
never use it on a cinematic film.)

## 5. Voice first (details: [earnalism-voice.md](earnalism-voice.md))

**Parler titles** with an approved narration use `eav scene-voice <job> --root R --film N` instead (details in
[earnalism-voice.md](earnalism-voice.md)): the scene wavs are cut from the approved take set, and `status`, the cinematic
flow and `orchestrate` offer `scene-voice` as the voice step (orchestrate runs it once per film; no owner flag). Re-run
it after any redo or retire. **Before any GPU job**, `eav film-estimate --root R --film N --rates rates.json
[--candidates 1|3]` prices the R1-minimum plan (shots, Wan shots, clips, US$ and CU) as the jobs orchestrate builds: one
per scene and kind (`<slug>-<kind>-<scene>`), each with its own set-up (stills chunks and film_clips sessions only where
one scene needs them; nothing batched across scenes), with the forecast functions `job` reserves by. It is set against
the title's remaining Modal
cap (Modal within what is left, the rest in Colab CU: the month's 100 CU by the Colab part, the title's CU cap by the
whole film's CU, Modal jobs included as the ledger charges them); read-only. The hold applies to **every title** and
fails closed (controller ruling: the owner's rule is an exact figure before spend). Until every scene of the film has
timing and the film can be priced, orchestrate builds no stills, film_clips or music job: that is an operator wait
(`estimate_hold`, listed under the operator with the untimed scenes or the error and the next command; exit 0), so an
Eleven title's stills wait for its last scene's timing. Once priced, the film's figure less its own stills, film_clips
and music spend so far is compared with the title's Modal cap left; past it, orchestrate lists the film in its owner
section (`cap`, exit 3) and builds none of those jobs until `film-estimate ... --record --by <owner> --quote "<words>"`
records `film_estimate/owner_decided` for exactly this figure (its `estimate_sha256`; a changed figure is a new
decision; orchestrate refuses `--by`). The hold prices the
candidate count and Wan limit of the config the build uses (orchestrate's `--config` included). `stills_candidates` in `orchestrate.json`
(1 to 3) defaults to **1 for a Parler title** (owner, 30 Nov 2026: a shot whose candidate fails a gate or pick is
redrawn on its own as an `-rN` fix job) and 3 otherwise.

For other titles the standard is Eleven v4, one take per **passage** of 15–30 s: `split-passages film-NN` writes the
passages, then `import-take` (model id from the title's `voice.json`, `eleven_v4`) retimes each passage
(punctuation pauses matched by position, with real room tone; `--no-retime` keeps an already-retimed,
owner-endorsed take as it is, on record), runs `voicecheck` on it (a scene with a failed passage is listed for redo and not
joined; only the failures are redone, at most 3 different takes of a passage, then the tool holds it for the
owner; `--accept PID=reason` joins it on a recorded reason), and joins the scene over room tone with 40 ms
crossfades, a 0.85 s lead-in before the first word (R9) and a 2 s room-tone tail (R4). The uncalibrated
absolute voicecheck limits (no_breath, pitch spread, monotone, tail, clicks) warn with the measured value until
calibrated on accepted v4 takes; they never ask for a credit-spending redo. The voice goes to
`film/film-NN/voice/<scene>.wav`, which `scene-timing` and `cue` read. Still available: one `eleven_v3` take per scene via `import-take`
(then `retime`, `voicecheck`), or a pre-retimed scene wav placed there by hand (`scene-timing` times it as one
passage).

`scene-timing` matches each clause boundary to its pause **by position** (not by count), within a window of 10
characters at the local speaking rate (0.3–0.6 s; 1.5× for a pause already as long as its punctuation pause),
recorded per boundary (`tol_s`) in `<scene>.timing.json`: an unpunctuated breath stays inside its clause (listed as
`breaths`), and a boundary with no pause in its window stops with the clause named, never paired with a breath;
nothing is guessed.

## 6. Stills and their gates (`job stills --film N --spec stills.json`)

```json
{"scene": "f01s014",
 "items": [{"key": "f01s014-3", "prompt": "<character lines first>. <what the text shows at this beat>. <period, palette, light>",
            "seed": 101, "width": 1344, "height": 768, "candidates": 3}]}
```

- **Composition-first prompts, character lines first.** The builder prefixes the house style, and
  FLUX.1-schnell's T5 encoder cuts at 256 tokens: whatever is last is silently dropped (stills-pilot5
  lost the veil, sari and age that way). `job stills` refuses an item whose house-style-first prompt
  is estimated over **180 tokens**; keep an item prompt to about 85–90 words. Prompts are positive-only
  (the builder refuses `no`, `not`, `without`, …).
- Candidates per shot: the title's `stills_candidates` (1 for a Parler title, else 3) whenever it is set, applied by
  every route (orchestrate passes `--candidates N`; a manual `job stills` of a spec with `"scene"` applies the title's
  count over each item's own `"candidates"`, and a 1-candidate shot is still `<key>--c1`, so pick takes it). A title
  with neither keeps each item's count (`"candidates": 3`, up to 4): `<key>--c1..c3.png`; keys are
  `<scene_id>-<k>`. A spec carrying a top-level `"scene"` is shot-plan-driven and is refused until that
  scene's plan is approved (R11); a spec without it builds as a pilot or legacy round, so **every
  new-film job declares `"scene"`**.
- **Gates run in Colab next to the stills** (Apache-2.0 models, licence re-read from each Hub card before
  any download, declared `apache-2.0` for MediaPipe, which has no Hub card; a card that cannot be read means the model is not loaded and its checks become
  `needs_review`): MediaPipe Face/Hand Landmarker (eye count and both eyes visible; hand count,
  detached hands), OWLv2 open-vocabulary detection with eight labels (the six anachronism labels plus
  utility pole and modern high-rise building; gas cylinders, AC boxes, cables, modern glasses/belts,
  spotlights, letterbox bars), and DINOv2-small similarity of the person-box crop against the anchor
  still. CLIP is **not** used (its card puts any deployed use out of scope). Each candidate gets a
  `gate.json` and a contact sheet; an unclear result is `needs_review`, never a pass.
- **The film uses only picks.** For every glide and static shot `film --shots` takes the operator's recorded
  pick of a stills (or retouch, touchup, edit) job bound to that scene (`"scene"` in its spec), linked as
  `<scene>-<n>`. A shot with no pick stops the film; nothing falls back to an older still with the same key.
- `pick` refuses a candidate whose gate is a **certain fail**; `--override-fail KEY=reason` records a
  deliberate exception. `needs_review` is **advisory** (warned and recorded, not blocking) until
  `production/audiovisual/<title>/gate-calibration.json` exists (from approved stills); after that
  `--override KEY=reason` is required. Single stills use `picks/gate-overrides.json`. Gate seconds
  (`gate_s`, ESTIMATE: 300 s + 6 s per still) are part of the stills forecast; the gate is skipped
  (keys listed ungated) when the job runs short of time, so a paid run is never lost to it.
- After import look at every candidate at full size: anatomy, identity drift, stray text,
  continuity. Fixes: a different candidate, a crop or touch-up/retouch/edit; regenerate only when
  those fail.

## 7. Motion

- **Depth glide (`eav glide`, CPU, free).** Depth Anything V2 **Small** depth maps (computed by the
  `film_clips` job: for a scene it fills `depth_stills` in from the scene's picks, one `<scene>-<n>.png` per
  non-flat glide shot whose picked still has no map yet, so a glide uses the map of exactly its picked still;
  a scene with no Wan shot left gets a depth-only job), edge-aware (guided filter), two layers split by Otsu, Telea-inpainted occlusions,
  overscan derived from the move, ease `in|out|both|none` (so motion carries through dissolves),
  `--flat` single layer for faces and close-ups (no neck shear), optional `--sweep` of sunlight and
  `--drain` warm-to-cold. A **pull-back** (negative zoom) needs `zoom0` high enough that
  `zoom0 · (1 + min(0, zoom) · near_gain) ≥ 1`, or the shot is refused (no edge band); scene 14's
  pull-back needs `zoom0` of about 1.17 or more.
- **Animated beat (`job film_clips`, Wan 2.2 TI2V-5B).** Only for a named action, life in the frame
  or a climax gesture: about 25–35% of shots. 121 frames at **24 fps** (5.04 s), 24 steps,
  near-lossless, played at native 24 fps with no interpolation; `wan_res` 1280×704 for faces, hands
  and climax beats, 896×512 for environments. A continuation clip (`continue_from`) starts from the
  previous clip's last frame when an action must last longer than 5 s: every take's chain must cover its
  shot's render length (its span plus its transition halves; a chain of k clips plays 120 k + 1 frames) with a
  1-frame margin (so plan and assembly rounding never leave a chain short), or
  `job film_clips` refuses it, and `film --shots` refuses a chain shorter than its shot instead of freezing
  on the last frame. A Wan shot over 6 s also declares one `actions` entry per 6 s in the paper edit (R1).
  `job film_clips --film N --spec clips.json` items carry `key`, `shot` (the plan's Wan shot number;
  every Wan shot needs at least one item in an active job of the scene, several takes are allowed), `image` (a `.png` in `art_dir`)
  or `continue_from`, `prompt`, `seed`, `width`, `height`; an optional `sfx` map
  `{"<name>": "<search words>"}` fetches CC0 sound (below). The compute block is derived, never
  written. With a top-level `"scene"` the job is bound to that scene's approved plan: every item
  names a Wan shot of the plan at that shot's `wan_res`, and every Wan shot has an item; an
  unapproved plan is refused. The depth work is in the forecast (`depth_s`, ESTIMATE 90 s + 4 s per image).
- **Prompt rules for clips.** One concrete physical action; "static locked-off camera" (camera moves
  come from the glide); the builder's negative prompt lists detached or extra hands, floating objects,
  blink, closed eyes, morphing eyelids, transparent cloth and camera movement. Emotional close-ups of
  faces get the glide unless an HD take passes the face gate. The first pass is **2 takes per Wan shot**; a third take (and any redo) comes only from the 25 % reserve
  recorded by `film-estimate --record`.
- **One session per job, resume reserved first.** A job's forecast must fit one Colab session (4200 s, the
  notebook's own hard stop): `job film_clips` splits a longer spec into several jobs (a chain stays in one
  job; the depth stills and the sound fetch ride in the first), each reserved within the caps. `done.json`
  in the Drive job folder records the sha256 of each finished clip and the sound stage runs **before** the
  clips, so a hard stop never discards finished work. A job a hard stop cut short (manifest `INCOMPLETE`) is
  resumed with `job film_clips --resume <job_id> --from <the partial download>`: the remaining items'
  forecast is reserved first as a ledger entry linked to the job, and the resume notebook's hard stop is
  that reservation; the job then imports (or closes) with the CU of all its sessions, settled together.
  Settling refuses actual units past the title or month cap: the owner holds. A100 is preferred when offered.
- Reel rules (≤ 5 clips, 2,700 s, a signed authority file) stay for reels only.

## 8. Score and sound

Every film's music also follows [the score arc](score.md) (owner, 24 December 2026): write its spec before mixing.

- **One cue per scene** from ACE-Step stems (`job music` with `"scene"`, each item's `"role"` `drone`,
  `solo` or `phrase`): instrumental, no percussion or vocals, three seeds per stem type. `cue` refuses a
  stems folder that is not an imported music job bound to that scene, and a job another scene's mix already
  used. `cue --scene <id> --pick --tonic <note> --stems <music job>` measures and saves the pick within each
  family (tonic, onset rate, pulse, low end; a stem's role is its item's `role`, else the word in its key);
  then `cue --film N --scene <id> --stems <job> --fx fx.json` writes `audio/<scene>.mix.wav` and `.mix.json`.
- The cue places stems at the plan's cut times, high-passed at 90 Hz, **music silent for 0.4 s on the
  peak** (recorded; `qc` requires the music bus below −80 dBFS there), ducked **smoothly** (it looks ahead: the score is
  fully down as a word starts after a 0.25 s raised-cosine fall, stays down across pauses under 1 s, and recovers over
  1.4 s; looped stems crossfade 1.5 s at the wrap; `film-quality` warns, unscored, when the score swells in a short pause), scaled so voice sits **17 dB over the music** in speech (refused outside
  16–18 dB), stereo throughout, −16 LUFS, ≤ −1.5 dBTP. No fade on the scene's end: the film's last
  scene fades in assembly. **Never borrow another scene's cue or slice a stem to fill a gap**: a scene
  without its own cue is not mixed.
- **Feedback and KEEP.** Every mix also writes its pre-master bed (the ducked music bus plus the ducked
  ambience and foley, float32 stereo 48 kHz) as `audio/<scene>.bed.<sha12>.wav`, and its `mix.json` records
  `seconds`, `bed`, `bed_sha256`, `voice_sha256`, `lineage` (the reviewed mixes it descends from), `feedback`
  (the sha256 of each record applied), `keep`, `steer` and `listening: "unassessed"`. The owner's notes on a
  mix are recorded with `cue --film N --scene <id> --feedback F.json`, which validates them, writes
  `audio/feedback/<scene>-<mix sha12>.json` (never overwritten: a second record on the same mix is `-2`), logs
  `cue/feedback_recorded` and writes no mix. The schema reuses the audiobook-score vocabulary:

  ```json
  {"schema": "earnalism.audiovisual-cue-feedback.v1", "scene": "f01s014",
   "candidate_sha256": "<sha256 of audio/f01s014.mix.wav as reviewed>",
   "base_plan_sha256": "<sha256 of its f01s014.mix.json>",
   "reviewed_media_sha256": "<optional: sha256 of the scene film the owner watched>",
   "reviewer": "owner", "method": "listening", "reviewed_at": "2026-11-29T10:00:00Z",
   "feedback": "Actual timestamped feedback and the intended fix/preserve scope",
   "keep":  [{"start_ms": 2000, "end_ms": 9500, "note": "the opening drone"}],
   "notes": [{"start_ms": 41000, "end_ms": 47000, "target": "solo", "ask": "replace_stem", "text": "too bright"}]}
  ```

  It is refused (exit 2, nothing written) unless `candidate_sha256` is the current mix and
  `base_plan_sha256` its `mix.json`; spans are whole ms inside the scene with start < end; KEEP spans overlap
  no other KEEP of the record, and every note stays at least 50 ms clear of every KEEP (its joins), whether the
  KEEP is in this record, in an earlier record on the same mix, or already carried by the mix (a second record
  on the same mix may not note a span the first kept, or keep a span the first noted; the refusal names that
  record); `replace_stem` names a stem role and `no_music` the target `music`; `reviewed_media_sha256`, when
  given, is a sha256. A target `voice` or `narration` is refused: score feedback never changes
  narration (narration goes through `import-take`). The next `cue` of the scene applies every record whose
  candidate is in its lineage, deterministically, from the oldest:

  | ask | target | effect |
  |---|---|---|
  | `replace_stem` | drone/solo/phrase | the reviewed stem key is excluded from `cue --pick` on the reviewed stems job only (a `-rN` fix job may reuse the key name); `cue` refuses a saved pick that still names it. A family left empty stops with "build a fix music job (owner approves the -rN id)". |
  | `quieter` / `louder` | a stem | that role's `STEM_DB` offset moves −2 / +2 dB, kept within ±6 dB (a replacement stem in the role keeps the offset) |
  | `quieter` / `louder` | `music` | the margin target moves +1 / −1 dB, kept within 16–18 dB |
  | `no_music` | `music` | the music bus is exact zeros over the span, with 300 ms fades outside it |
  | `other`, or any ask on ambience/foley | — | not applied: `cue` prints it as an `Operator:` line (edit `fx.json`) |

  A KEEP span is copied sample for sample from the reviewed bed into every later bed (the bed is built, then
  each kept span replaces it; the joins are 50 ms raised-cosine crossfades just outside the span). The master
  is still one linear gain, and the margin (16–18 dB), the peak silence and the true peak are measured on the
  spliced result; a mix that fails a gate is not written. `cue` refuses a KEEP when the voice sha256 or the
  scene length differs from the kept mix's ("narration changed: earlier KEEP spans are void; review the new
  mix"). Only on the owner's word, `cue --stems <job> --void-keeps --by <name> --reason <text>` voids the
  KEEPs of the earlier narration: it is refused when every carried KEEP is of the current narration ("nothing to
  void"); the voided spans go to `mix.json` `voided_keep` (with `voided_for_voice_sha256`, `by`, `reason`, `at`),
  are carried forward and never applied again, the event `cue/keeps_voided` is logged, and the feedback records
  stay as written. The other steering (exclusions, offsets, margin, silences) still applies. `cue` only reads
  the voice file. Listening stays `unassessed` unless a validated audio check heard it.
- **Ambience and foley in every scene** (`--fx`: `{ambience: [...], foley: [...]}` timed to the
  picture). Sources: CC0 or worldwide-public-domain recordings fetched in Colab by the `film_clips`
  sfx stage, or original synthesis dedicated to CC0 recorded in `sfx/README.md`. **Every fx file needs its
  licence record** in a `licences.json` beside it (the imported `film_clips/<job>/sfx/licences.json`, or for
  synthesis `{"<file>": {"title", "licence": "CC0-1.0", "author", "basis": {"rule": "cc0-synthesis"}}}`):
  `cue --fx` refuses a file without one (CC0 or author-released public domain only) and copies it into
  `mix.json`. The sfx stage runs
  first with an 8-minute budget, never fails the job, keeps a file only if a word of the alternative
  searched is a whole word in its title and its licence is CC0 or public domain **by the author's own release** (Commons
  categories checked); country-limited or age-based PD (PD-US, PD-old, PD-Art …), incomplete category
  lists and Commons "Public domain" labels without the author's release are refused (the 47-region
  policy needs worldwide status). Freesound is not used.
  **How the Commons search runs.** A query is split on `|` into alternatives (`"crow cawing|raven"`), tried in
  turn until two files are kept for that sound. For each alternative two searches run, `<alt> filetype:audio
  hastemplate:"Cc-zero"` and `<alt> filetype:audio hastemplate:"PD-self"` (namespace File, `srlimit` 50): CirrusSearch
  ANDs every word, so keep an alternative to one or two words (`horse hooves walking` finds nothing; use
  `horse|hooves`). The two result lists are merged in order, duplicates dropped, and every merged title goes to the
  `imageinfo` query in batches of at most 50 titles, best matches first, until two files are kept (or the budget is used); a
  failed `imageinfo` call is reported as "imageinfo failed", not "kept 0". The template only narrows the search; every file still passes
  the per-file licence check above. Unfiltered results are mostly CC BY-SA (xeno-canto birds), which is why the
  template filter is used. Lingua Libre and language-prefixed pronunciation recordings (`LL-Q1860 (eng)-…`,
  `Nl-wind in.ogg`, `(pgu)-tonga.wav`) are never kept. A 429 from the API waits 20 s and is retried twice; it
  is reported as a failed search, not as "no results". A 429 on a file download (upload.wikimedia.org) gets the
  same wait and two retries, only while the wait fits in the 8-minute budget; a download that still fails prints its HTTP status (`HTTPError 429`). Polite pacing stays (1 s between the two searches and after each download).
  A run that keeps **no** sound writes an **INCOMPLETE** manifest (reason `no sounds kept`; `sfx-licences.json`
  alone is not an output worth importing): `import` and `exchange-collect` hold it, the reservation stays
  open, and the job is closed with `close --units <CU shown in Colab> --reason ...`; widen the `|` alternatives
  and build a new job instead of re-running it.
- **Sounds alone: `job sfx [--film N] --rates <rates.json> --spec sfx.json`** (`{"sfx": {"<name>": "<search words>"}}`, `|` separates alternatives,
  optional `"scene"`), a CPU-only Colab job with no model: the same fetch and the same licence rule, run
  without Wan, then each kept sound converted to WAV (44.1 kHz mono, at most 120 s). Its notebook sets the
  accelerator to NONE (Runtime > Change runtime type > CPU) and has no GPU or model-access cell; it carries
  the same re-run guard as every notebook. It reserves its seconds (480 s fetch, 120 s set-up, 120 s
  conversion, 1.15 margin) at `units_per_hour_cpu`, a top-level key of `rates.json`; **the job refuses to be
  built while that key is missing**. `import` places the files in `sfx/<job>/<name>-<n>.wav` with
  `licences.json` beside them and holds the whole import when any sound lacks a record `cue.licence_ok`
  accepts: CC0, or public domain with the author's own release; a bare Commons "Public domain" label
  (the motion-pilot4 records) is refused. A sound whose record's title (and description, where a record has
  one; the Commons fetch records the title only) names none of its search words is imported but flagged for review (`sfx_review` in the import event, `needs_review` on its artifact):
  a licence says nothing about the content, so listen before it goes into `fx.json`. After the import
  the Next line points at `cue --fx`.

### Adoption: media the owner already picked (`adopt --spec adopt.json`, 0 CU)

Stills, Wan takes, depth maps and a music job that already exist are bound to one scene's **approved** shots
instead of being generated again. `adopt.json`:
`{"scene", "sources": {"<job id>": {"root": <title root>} | {"folder": <pilot job folder>}}, "stills": {"<scene>-<n>":
{"job", "file"} | {"file", "reason", "from"?}}, "clips": {"<n>": {"job", "takes": [take, continuation…], "art"?:
{"file", "reason"}}}, "depth": {"<scene>-<n>": {"job", "file": "<stem>.depth.png"}}, "music": {"job", "keys"?,
"roles"?}}`. A job not named in `sources` is one of this record. Every file is verified by sha256: against the
output sha256 eav recorded when it imported the job, or, for a pilot job folder eav never imported, against that
job's own outputs `manifest.json` (COMPLETE, `input_zip_sha256` equal to its `inputs.zip`). No manifest is ever
written or edited. A hand-copied file needs the operator's `reason`; its sha256 is recorded and its provenance
traced (byte-identical to a job's output or input image), or a declared `from` derivation is recorded as declared
(it inherits the licence of a source verified at adoption, with a warning naming it). A hand copy no gated job output
vouches for has no gate verdict: `film --shots` refuses it until `picks/gate-overrides.json` records a reason. An
untraced file's licence is None: it is warned and carried as a **release blocker** into the film's meta, the `qc`
report (a failing `licences` check) and the clearance draft (`release_blockers`). A take chain must continue as its job built it,
match the shot's `wan_res` and cover the shot with the 1-frame margin; a take without a recorded motion verdict
is gated on adoption, and a clear fail needs a reason in `picks/gate-overrides.json`. A depth map is adopted only
for the exact still it was made from (same image sha256; its job must record Depth Anything V2 Small, or its
own notebook name it); a glide still with no matching map still refuses at assembly. Licences and provenance go
into `jobs/<adopted job>/adoption.json`; the stills get a recorded pick. The same adoption again changes nothing.

Hosted clips (the vidIQ route, owner-approved 7 Dec 2026 for MiniMax H3 768p and Veo 3.1 Lite/Fast 720p; the model terms are still to be recorded by the owner): a `hosted` shot's clip is imported by `import-hosted`, never by `adopt` (`adopt` still binds its start still): [hosted clips](hosted-clips.md).

### Sketch shots

Owner decision, 7 Dec 2026: "Sketch has to be a 3D real face sketch". A real person may be shown as a realistic pencil
portrait **drawn on screen** from a rights-clear photograph, labelled on screen `<NAME> / pencil illustration`; never
an invented face, never a photograph shown as a drawing. Put `"motion": "sketch", "sketch": {"person": "<bible id or
plain name>", "label": "NAME|pencil illustration"}` on a shot of the planner input: no picked still, no `camera`, no
`wan_res` or `hosted_res`. It is approved only by `plan-shots --approve --by --reviewer`, which records
`approved.sketch_shots`; `require_approved` refuses a stored plan whose sketch shots differ from that list. It is never a
Wan, Colab or Modal job item, R12 does not count it, it costs 0 CU, 0 credits and US$0, and R1/R2 hold it to the
ordinary limit (6 s). Root draws the clip LOCALLY: `python3 software/scripts/sketch_reveal.py PHOTO.jpg s1.mp4 --photo
--seconds <shot + 1 s> --label "NAME|pencil illustration" --seed 7` (1280x720; keep the label inside the 48 px x 27 px
overscan the encoder crops), then `eav import-sketch --root R --spec sketch.json` (0 CU, no network, never run by
`orchestrate`; the scene state before it is `sketch_import`, waiting on the operator):

```
{"schema": "eav.sketch-clips/1", "scene": "<scene id>",
 "clips": [{"shot": 1, "person": "...", "label": "NAME|pencil illustration", "seed": 7, "file": "s1.mp4",
            "sha256": "<of the mp4>", "key"?: "<scene>-1s",
            "photo": {"title": "...", "author": "...", "source_url": "https://...", "licence": "CC0",
                      "retrieved_at": "2026-12-07T05:00:00Z", "sha256": "<of the source photo file>"}}]}
```

Hard refusals (nothing written): a licence other than `CC0`, `CC0 1.0`, `Public domain` or `PDM` (CC BY and the like
need an on-screen credit, and no attribution is drawn); a label without the `pencil illustration` line, or a person or
label other than the approved plan's; a size other than 1280x720; a measured fps outside 23.5–60.5; a clip that does not
cover its shot plus `shotplan.CHAIN_MARGIN` frame at 24 fps by its measured fps (the reveal holds its last frame about
1.2 s; a longer shot is re-planned or redrawn, never looped or frozen); a sha256 mismatch; a `file` that is not a
relative path inside the spec's folder (no `..`, no symlink); a shot that is not a sketch shot of the approved plan.
There is **no motion gate, face gate or identity gate** (an illustration is not a photographic face; the adoption
records `"gates": "skipped: illustration"`, `qc` lists the clip in the cut's media without judging it, and `shot-score`
scores a sketch take on its review, sync and technical checks only). The import writes the adoption like a hosted clip
(`jobs/<id>/adoption.json`, an adopted `film_clips` job; a copy at `film_clips/<id>/clips/<key>.mp4` that `film --shots`
re-hashes before it renders), one `decisions.jsonl` row (kind `sketch`, facts only) and a row per photo in
`film/film-NN/sketch-rights.json` (title, author, source_url, licence, retrieved_at, sha256) for the rights sign-off. A
CC0 or public-domain photo needs no on-screen credit, so the end card adds none. Derived languages import their own
sketch clip (the label is in the picture).

| motion | picture | made by | gates | cost |
|---|---|---|---|---|
| `glide` | picked still + depth map | `eav glide` (local) | still gate | stills job |
| `static` | picked still | local encode | still gate | stills job |
| `wan` | Wan 2.2 clip chain | `job film_clips` | motion, face, identity | CU (R12 limit) |
| `hosted` | one vidIQ clip from the picked still | `import-hosted` | motion, face, drift, identity | vidIQ credits |
| `sketch` | one pencil-portrait clip from a CC0/PD photo | `sketch_reveal.py --photo`, `import-sketch` | none (illustration) | 0 |

## 9. Assembly (`film --film N --shots --logo … --end-card … --title T --author A [--burn]`)

Every scene needs its **approved** plan (`film/film-NN/shots/<scene>.json`) and its scene mix. Each
shot renders by `eav.film.render_shot` (glide from its picked still `<scene>-<n>` and the depth map made of
exactly that still, the imported Wan clip chain, or a static still) into `film/film-NN/shots-cache`, keyed by the sha256 of the
shot, its input files and the code version, so a rerun re-renders only what changed (never a whole
film for one shot). The cut also writes `timing.json` (clause timing on the film's timeline, as section 14) and
`film.episodes.json` (each episode's names, start/end markers and recap, measured on the cut; `bundle-film`
carries it, checked against `contracts/film-episodes.schema.json`). A Wan shot with several takes needs `film/film-NN/clip-picks.json`
(`{"<scene>/<n>": "<take's last key>"}`). A Wan take that holds still before it acts (qc `new_info` over its
first seconds) can play from later in its chain: `film/film-NN/clip-in.json` `{"<scene>/<n>": seconds}` (root's
call, logged) skips that much of the chain's start; the rest must still cover the shot, or film stops. A still whose `gate.json` is a certain fail is refused
unless a pick/override records a reason.

`assemble_shots` joins at 24 fps with one xfade per transition (dissolve 0.8 s; a cut or match is a
one-frame xfade); frame-aligned scene mixes; the title card (with room tone under it, never digital
zero), the credits card (the author's name only, with its gold rule, in the Maison fonts: no narration-voice
credit and no AI line) and the approved END last; the AI disclosure goes into the mp4's metadata (`comment` and
`description`: "Illustrations and narration are AI-generated (Earnalism).", the burned rendition too); the logo top-right; captions as WebVTT (`mov_text`) **and** SRT (`--burn` also writes
`<film>.burned.mp4`: ivory text with a thin dark outline, a soft dark halo and a subtle translucent band, so
each line holds at least 4.5:1 against its surround on any picture; at the bottom, or at the top while a shot
whose plan says `"caption": "top"` is on screen, e.g. a falling object in the lower frame; the text never
changes). Captions follow R5: a cue over 15 cps may start up to 0.3 s early and end up
to 1.0 s late, then merge with a neighbour if still too fast; **no merge crosses a chapter heading**
(a fast unit before a heading may extend up to 1.5 s into the chapter-break pause). Master −16 LUFS,
true peak ≤ **−1.5 dBTP**, 1.6 s end-of-picture fade.

Two opt-in capabilities (C4, C5 of [sekalnama-study.md](sekalnama-study.md); a plan that uses neither keeps its exact
shot cache keys and filter graph, pinned by `tests/test_callouts.py`):

- **Slide.** `transition_in: "slide"` joins a shot to the one before it with ffmpeg `xfade=transition=slideleft` over
  `film.SLIDE_S` = 0.6 s (a hard vertical edge; the new picture pushes the old one off to the left), laid out by
  `edit_lengths` exactly as a dissolve is (centred on the planned cut, limited to half the shorter shot, 14 frames at 24
  fps). Use it between sets; the advisory lint `L1?` still reads a layer change as wanting a dissolve. qc's hitch gate
  was checked on slides over flat, blob and gradient pictures and passes them.
- **Callouts.** A shot may carry `callouts: [{"text", "at", "dur", "pos"}]`: `text` one line of at most 24 characters,
  `at` and `dur` seconds from the shot's start (the label must lie inside the shot; `dur` at least 1 s; at most 3 a
  shot), `pos` `upper-left|upper-right|lower-left|lower-right`. The one default style: a rounded label with a dark red
  fill, a gold border and white text, in the caption fonts (`eav/callouts.py`). Rule **R14** (hard) keeps the box inside
  the 5 % title-safe area and clear of both caption bands and the logo, and refuses two labels that overlap in time and
  place; the render re-measures the real text and refuses a label that would leave the area. `film --shots` draws them
  with the picture (both the plain and the `--burn` rendition), under the burned captions. The callouts are part of
  the shot's cache key (so a changed label re-renders that shot's clip) and of no other shot's.

One scene alone (a reference scene): `status --scene <ID>` walks only that scene's route, and `film --shots
--scene <ID>` assembles it into `film/film-NN/film-NN-<ID>.mp4` (its own `scene_film` artifact; `qc` checks it
with the film gates); the whole film's route and record are unchanged by it.

The pre-cinematic assembly (`film` without `--shots`: slow push-in per still, ducked score, SRT) still
exists for old films only: it is refused for a film that has any shot plan. Card and end fades run at
16 bits and the master keeps every small residual, so a fade advances every frame (`qc hitches`).

## 10. QC and review (`qc`)

`qc` on a `--shots` film runs the cinematic gates and **fails when any gate cannot run** (`not_run:<gate>`
is a failure, never a pass): R1 new-information gaps, R4 sound on picture, R5 captions, R10 flashes,
loudness and true peak, black bars, hold hashes, one-frame hitches inside dissolves, per-scene
voice-over-music margin (16–18 dB music-only, ≥ 15 dB over everything that is not voice), digital
zero on the **delivered** film (only the last 1.6 s fade tail is exempt) and silence at peaks.
It writes a contact sheet: look at it. Then the candidate-bound review, frame by frame (picture,
motion, sound): opening, every join, the climax and the full ending. Anything not reviewed stays `unassessed`.

**Scores, review hand-off, approval (episodic films).** `shot-score --root R --film N [--scene ID]` scores every
still and take 0-100 (pass 75; identity, period, anatomy, technical, adherence). Root reads the request it writes
(`--request --kind stills|film_clips`) and records the adherence/period/hands review before the score counts; a
`regenerate` verdict (below 75 or a certain fail) is a fix. Inside the 25 % reserve of the recorded
`film-estimate`, `orchestrate` builds those fixes itself (`<slug>-stills-fNN-r1/-r2`, `<slug>-film-clips-fNN-r1`)
while the whole job fits what is left; past it, it stops with a `cap` hold and the owner decides. Any other fix
id still needs the owner. After `film --shots`, `qc` and `film-score`, `episodes --score` writes
`quality/episode-review-request-NN.json`; root reads it and writes `quality/episode-review-NN.json`
(schema `earnalism.audiovisual-episode-review.v1`), then reruns `episodes --score`: E1-E4 per episode, gate 80 (the lowest
episode counts). In a derived language's child root of a P6-aware title, an adopted shot takes the source root's shot
score and hook mark only when its adoption binding's sha256 is the picture the source scored; any other stays unscored
and its finding says why. The owner approves the whole title once: `episodes --approve --by <owner> --quote "<words>"`
(add `--accept-episode-score <n>` only after the owner reviewed a below-80 score). It is bound to the mp4,
`film.episodes.json`, the shot score report, the episode score and the spend; any change voids it, and only
`--supersede` withdraws it. `orchestrate` never runs it. Older films keep the per-scene owner `review`.

**Per-clip motion gate (built: `eav/motiongate.py`, `motiongate` command).** Every imported `film_clips` take is
gated at import: periodic near-duplicate frames (stutter) and isolated difference spikes (an outlier frame or a
jump) beside it as `<key>.motion.json` (recorded with its sha256) and a contact sheet of every 4th frame. A clear
fail (`pass` false) blocks `film --shots` unless `picks/gate-overrides.json` records a reason for that take;
`needs_review` (borderline, nearly static, undecodable) is advisory: `film --shots` prints every such take,
records it in the film's meta and `qc` lists it in the report. A borderline outlier frame or isolated jump is noted
as such ("borderline isolated jump ... under the clear-fail level"), never as motion. A missing, unreadable or edited
`motion.json`, one with no `motion_gate` record (a job imported before the record), or one whose `sha256` names
another clip never passes silently: the take is gated again on demand. The thresholds are calibrated on the
labelled scene 14 takes only (see **Gate calibration** below); `motion.json` records `thresholds_calibrated` and
`calibrated_on`. The standalone `motiongate <clips>` gates any folder without a record.

**Face and eye gate (built 28 Nov 2026: `eav/facegate.py`, `facegate` command; owner: "review these minute anomalies
very cautiously").** Scene 14 v7 shot 11 (take f01s014-9p, about 0:51 of the cut) showed the veiled mother with two
pupils in one eye and nothing caught it: MediaPipe's eye-openness check and the motion gate cannot see a malformed
eye. The face gate is classical OpenCV on the flat house style (no model, no download, runs on CPU here): per still
and every 2nd frame of a take it finds eye whites ringed by dark outline with skin round them (the warm house browns
and fair skin: hue 5–22, or 5–16 when pale), the round near-black pupils inside, and flags **double pupil** (two
pupils in one eye, sclera between them: an extra eyeball), **missing pupil** (an open eye of a convincing pair, or a
lone close-up eye, with no dark iris mass), **asymmetry** (the pair's whites or clearly measured pupils differ
strongly), **eye off the face** (takes only, held over 3 samples), **morph** (a tracked eye's white jumps in size
between samples, blinks excluded) and **glow** (a small pale cyan light, LED-like, in a warm palette). A frame where
no face eye is found is judged again light-normalised (stretched for night, re-balanced to the house palette for
moonlight); `face.json` records which. A light-normalised frame counts as judged only with a measured pupil in an
eye-like white (no taller than 1.5 times its width: a stretched bed or pillow is not a face). One eye filling the
frame (an extreme close-up, up to 25% of it) is judged on its own, unless the frame also shows a convincing eye pair
and the lone white is more than 10 times their size (take 14y's leaf). An eye off the face must be eye-like too
(take 9r's brass pot handle measured 1.71 tall for its width). `<key>.face.json` keeps every measurement, the
thresholds, `thresholds_calibrated` and `calibrated_on` (calibrated on the labelled scene 14 set only).
A double or missing pupil on a still (held for the whole shot), or held over 3 (missing: 4) sampled frames of a take,
is a **fail**; everything else is needs_review. Sampling every 2nd frame means a defect shorter than about 6 frames
(0.25 s) is at most a review, and a one-frame defect on an odd frame is not seen. **Identity and age drift is not
measured** by the face gate: the identity gate below measures earrings and blouse colour, and identity, age and
marks are judged on the sheets.

**Character-consistency (identity) gate (built 29 Nov 2026: `eav/identitygate.py`; owner: scene 14 shot 11's mother
wore a large disc earring and a red blouse against shot 7's small studs and ivory blouse with red trim).** CPU only:
YuNet (MIT) finds each face and its landmarks, SFace (Apache-2.0) assigns faces to the shot's `bible_refs` and gives
an advisory cosine. Each world-bible character on screen needs `"anchor_file": {"path": "<repo-relative>", "sha256",
"face_box": [x, y, w, h]}` (the anchor's face is the detected face with the highest IoU with `face_box`, at least
0.3). Per shot (a still, or a take at frames 10%, 50% and 90%, the median over frames with a face) it measures, from
the face box, the largest gold blob beside the ears (`ear_gold`, ÷ w²) and the red fraction of the torso
(`torso_red`); bindi, torso hue, face ratio and the SFace cosine are printed only. A shot **fails** when `ear_ratio`
(≥ 4.0, floored at 0.003) or `torso_red_delta` (≥ 0.06) is off against the anchor **and** against more than half of
the character's other judged shots in the scene (with one other shot, that one too; with none, the anchor alone);
off against only some is **review**, as is a shot any of whose media (a still, or any take of a chain) shows
no face, or a take with fewer than 2 judged frames; an unreadable file or a decoder or model error is a review reason
(on the anchor: not run), never a pass. `qc/identity/cache/<scene>/` keeps only the measurements of the last run. Missing or mismatched
weights (`eav fetch-models`), a character without `anchor_file`, a changed anchor file or no anchor face make the
gate `not_run:identity`, a `qc` failure. `film --shots` runs it before rendering and refuses a fail (exit 5);
`qc` runs it on the media recorded in the cut. A fail stands only on the owner's reason in
`picks/gate-overrides.json`: `{"identity:<scene>-<shot>:<character>": "<reason>"}`, or tied to the exact media
`{"identity:<scene>-<shot>:<character>": {"reason": "...", "sha256": "<the shot's media sha256>"}}`. Outputs:
`qc/identity/<scene>.json` (`earnalism.audiovisual-identity.v1`) and the sheet `qc/identity/<scene>-<character>.jpg`.
It does not measure moles, eye colour or age.

**Not judged is never a pass.** Where no eye on a face is found (eyes under about 60 px of white, closed eyes,
backs and profiles, lighting the normalisation cannot recover) the gate says so: `not_judged` in `face.json`. When
the shot plan names a character there (`bible_refs`, or a close-up or medium framing) a still with no judged face,
or a take judged in under half its samples, is a review finding `not_judged`, listed by `qc` (`faces.not_judged`,
`advisory_only`, `FACE NOT JUDGED`) and on the sheet. Look at those shots yourself.

`qc` judges **the media in the cut**: `film --shots` records each shot's take or still (path and sha256) in the
cut's meta (`face_media`), and `qc` runs the gate on exactly those files (cached by sha256 in `qc/faces/<scene>/`).
A pick changed after assembly is reported (`faces.stale`, `FACE STALE`) and fails `faces` until `film --shots`
rebuilds the cut; a recorded file that changed or vanished is `not_run:faces`. A cut assembled before the record
existed is `not_run:faces` (a failure) until `film --shots` rebuilds it: its current picks are still judged and
listed, but they need not be what the cut shows, so they never pass it. A picked file outside the title root is
recorded by its absolute path and judged like any other. `qc` draws the **face close-up sheet**
`qc/<scene>-faces.jpg`: face crops enlarged about 3×, every 4th frame of each take plus every flagged frame,
flagged frames boxed in red (fail) or orange (review); a take or still with no face found shows whole frames
instead. `film --shots` draws the same sheet and prints its path and every finding. A fail fails `qc` (`faces`)
unless `picks/gate-overrides.json` records `{"faces:<key>": "<reason>"}` or, tied to the very file the owner looked
at, `{"faces:<key>": {"reason": "...", "sha256": "..."}}` (`<key>` is the take's key, or a still's shot key
`<scene>-<n>`; the owner's word, after looking); a shot whose media cannot be found is `not_run:faces`, a failure.
Calibration (28 Nov): 9p is flagged as a fail in 53 of 61 sampled frames (0–106, covering the 0:51 frame); its
start still `pilot/v6/art/f01s014-9.png` carries the **same** double pupil (FLUX drew it, Wan kept it) and is
flagged, while its touch-up `f01s014-9-onepupil.png` passes; takes 12a, 13s, 13t, 14x and the scene's other picked
stills raise nothing; the pale cyan LED in the original take 12a and in `anchor-hem.png` is listed as a glow.
Fix round 1 (28 Nov): a face eye is judged in 71% of the r9 still candidates of both titles (55% before), and in
every scene 14 shot whose plan names a character (shots 4, 5, 7, 8, 10, 11, 12). Hardening (28 Nov): with the
stricter light-normalised re-judge, 251 of the 384 r9 candidates are judged (271 before; no fail or review changed);
the other 20 now say not judged instead of counting a bed, a landscape or a pupil-less dark mass as a face.

**Gate calibration (`eav/calibrate.py`, `calibrate` command).** `references/calibration/scene14-labels.json` lists
owner- and controller-reviewed media by path, sha256 and true verdict (frames where a review named them): face, 9p,
9q, the start still `f01s014-9.png` and Selfish Giant `f01s002-2--c1` fail (double pupil), the one-pupil still,
14y frames 66–70 and 9r frames 78–120 pass; motion, take 3 fails at frame 102 (the figure jerks), 9q fails
(stutter), 12a, 13s, 13t and 14x pass. `calibrate --gate face|motion|identity --labels F --base <repo root>` counts tp, fp,
tn and fn (a review counts as a false alarm on a known-good item; only a fail catches a known-bad one; the
identity gate is the exception: its items are shots of a **set** judged together with the anchor, a labelled pass
predicted review is counted in `reviews`, not as a false alarm, and its record needs fp 0 and pins the weights'
sha256 as `models`);
`--propose` tries a small grid of the clear-fail thresholds and keeps the fewest false alarms among candidates that
miss nothing (a candidate that misses a known-bad item is refused, whatever it saves); `--record` writes
`references/calibration/<gate>-thresholds.json` only when fn is 0 and every labelled file is present unchanged.
The record also pins the gate's code: `code_sha256` is the sha256 of `facegate.py`, `motiongate.py` or
`identitygate.py`. A gate
reports `thresholds_calibrated: true` and `calibrated_on: <labels sha256>` only while its thresholds equal that
record, the labels file is unchanged and the gate's source still has that sha256; any change to the gate's code
needs `calibrate --record` again. When the labelled files are no longer anywhere (the owner's local tree lost them, 7 Dec 2026), a
gate edit that does not touch detection is carried over instead: `scripts/gate_equivalence.py --old-commit <sha the record pins> --out M.json MEDIA...`
runs the old and the current face gate on real clips and stills in both modes and `calibrate --gate face --carry-over M.json` appends
one link to the record's `carried_over` chain, only when every compared verdict is identical (`pairs` > 0; the old and new code shas
must be the record's and the gate's). The verdicts then say `calibration_basis: carried_over`; the labelled result, `calibrated_on` and
`code_sha256` stay what was measured, and any later edit breaks the chain until it is carried again or re-recorded. Result on 28 Nov: face tp 4, fp 0, tn 3, fn 0; motion tp 2, fp 1
(12a's performed motion goes to review), tn 3, fn 0; the grids kept the current values (motion `spike_rel` 7 would
miss take 3). Identity (29 Nov, YuNet and SFace at their pinned sha256; anchor `film-01/stills/f01s013-3.png`, the
mother's face box `[909, 87, 172, 210]`): set A (shot 7 still, shot 10 take 13s, the owner-rejected shot 11
`touchup-f01s014-11-noteapot`) and set B (the same with the v14 shot 11 `touchup-f01s014-11-onepot`) give tp 1, fp 0,
tn 2, fn 0 and 3 reviews (A-7 and A-10 are off only against the rejected shot 11; shot 7 is off against the anchor in
both sets, whose scene 13 mother wears larger earrings); all 9 grid points miss nothing, so 4.0 and 0.06 are kept.
Adding the identity items changed the labels file, so the face and motion records were recorded again on it. Not labelled, and not certified by either gate: take 9r's morphing pot, detached foot and lurch,
14y's growing leaf, gaze and earrings (shape, anatomy and continuity, outside both gates), and the two moons of the
shot 1 to 2 dissolve (a transition, not one clip or still). Nothing beyond the labelled evidence is calibrated.

**How each gate treats "not run", "unclear" and a fail:**

| Gate | Not run | Unclear | Clear fail | Calibration |
|---|---|---|---|---|
| Still gate (Colab) | needs_review | needs_review: advisory until `gate-calibration.json`, then `--override` | blocks unless `--override-fail` / `gate-overrides.json` | presence of `gate-calibration.json` |
| Motion gate (import) | gated on demand by `film --shots` | needs_review: printed, recorded, listed by `qc` | blocks unless `gate-overrides.json` | calibrated on the labelled scene 14 takes only (`calibrated_on`) |
| Face gate (`qc`, `film --shots`) | `not_run:faces` = fail; a stale cut or one predating the face media record fails | needs_review, and not judged where a character is planned: on the sheet, listed by `qc` | fails `qc` unless `gate-overrides.json` has `faces:<key>` | calibrated on the labelled scene 14 set only (`calibrated_on`) |
| Voicecheck words | `pass: None`, joins, NOT RUN listed by `qc` | provisional ceiling: warning | redo | median of accepted takes |
| Voicecheck absolute limits | n/a | warning with the measured value | warning until calibrated (`calibrated_limits`), then redo; 3 takes, then the owner | owner-calibrated |
| Voicecheck relative and signal checks | n/a | n/a | redo; 3 takes, then the owner; `--accept PID=reason` | profile of the book |
| QC (film) | `not_run:<gate>` = fail | n/a | fail | — |

## 11. The reference scene: বিচারক scene 14 v4

The standard every scene is held to. **Spine:** Hem, sleepless in a shut carriage, realises that
morning will bring shame to her home. 55.5 s in 11 shots (about one per 4.7 s); the voice starts
0.85 s in. Hem's **own bed, empty** is planted early; sunlight later crawls onto the empty pillow
and motivates the peak: the mother drops the pot on a hard cut into silence.

Shots: the night lane; a daughter asleep; Hem's empty bed; Hem's close-up in the shut carriage with
slats of moonlight (animated: she turns into the light, one slow blink); the mother sweeping,
pausing toward Hem's door (animated); the paan-making place from scene 13 with Hem's place empty;
Hem's eye at the slat, match-cut to the sunrise wall; sunlight onto the empty pillow; the mother's
discovery (peak); neighbours gathering with murmur and a distant wail, colour draining, carriage
wheels bridging into scene 15. New material: 4 stills, 2–3 animated clips, own ambience (night
beds, broom, pot drop, crowd, wheels). The pilot files and the AV script are kept in
`production/audiovisual/bicharak/pilot/`; scene 14 v4 is built first with these commands as the
acceptance test and passes the owner before the next scene.

## 12. Audiobook and bundles

The audiobook has its own master, chapters and sentence timing (`bundle-audio`, default
`--profile audiobook`): see [publishing.md](publishing.md). `bundle-film` packages a `--shots` film.

## 13. The pre-cinematic film (`film` without `--shots`)

A film whose narration is imported Parler narration and that has none of the cinematic markers (a
`voice.json`, a shot plan or scene voice of the film, an imported take, a `--shots` film) is built by this
earlier flow: `Next:` and `film` choose it by those markers, and a film with shot plans is refused here. A film
with no imported narration yet follows the cinematic flow above (narration a `rebase-source` made stale
still counts as imported).

### 13.1 Stills (per-key rule)

- Keys are `<scene_id>-<k>` (k = 1..keyframes): `film` finds stills by scene id and
  spreads them evenly across the scene.
- Each prompt shows what the text says at that beat; never contradict the text. Same seed
  family per character for stability.
- After import, look at every still: anatomy, identity drift, stray text, continuity.
  Regenerate only failing stills (a new small stills job with new seeds), never the whole set.
  Per-key rule: `film`, the reel stills step and `status` take each key's still from the most
  recently **imported**, non-retired stills job (plain job or chunk) that provides it, so a small
  replacement job replaces exactly its keys; `status` lists which job supplies each key and the
  film artifact records it (`stills_by_key`). Retiring the replacement brings the earlier stills
  back. A chunk that ran but was closed needs its keys from a newer job (`--replace-chunk`, or a
  new stills job with new prompts); `film` refuses while any expected key has no imported still.
- Do not "pick a seed and regenerate it": FLUX re-runs with the same seed are not reproducible
  across batches (another batch, chunk or GPU gives another picture), so a still that was nearly
  right is not recovered that way. Fix the prompt, or retouch a small defect (13.2).

### 13.2 Retouch (`retouch`: a local fill for small defects)

Some defects survive every regeneration: a bindi dot on a widow's forehead, a small earring, a
scrawled signature or lettering in a corner or on a plaster wall. Paint them over locally, at $0:

```
python3 -m eav.cli retouch <key> --root <title root> --film N \
    --region x,y,w,h[:ellipse|rect] [--region ...] --reason "<what is removed>"
```

Map and chart lettering (garbled labels the image model invents on a map, a chart or paper) is the
second use. Use `:text`, not `:rect`:

```
python3 -m eav.cli retouch <key> --root <title root> --film N \
    --region x,y,w,h:text [--region ...] --reason "map lettering removed"
```

- `:ink` masks only the dark glyph strokes inside the box (found against a local closing of the
  luminance, with a threshold that adapts to the paper grain); rivers, route lines, coastlines and
  the paper are left alone. `:text` is `ink`, and falls back to the whole box when more than 20% of
  the box is still dark after the ink mask (red or blue lettering, or letters joined to a line).
  A `:rect` fill over a label leaves a smudge and cuts through the map lines nearby; keep `:rect`
  for a defect that is not lettering. An ink/text box may be at most 12% of the image; the 3% and
  6% limits count the pixels actually masked, so one call can carry many label boxes. A box with
  no stroke is allowed as long as another box in the call has some.
- Work from the **original pick**: `retouch-undo` the older links, then retouch once with every
  label box (a call that would mask more than about 5% is split into a chain). Look at the result
  at full size and run a residual scan (a detector for dark clusters, numbered boxes on a contact
  sheet): label boxes you missed are added as new `:text` regions, never painted by hand.
- The residual scan is `python3 scripts/lettering_scan.py --out DIR still.png ...` (in `software/`): it
  writes numbered contact sheets with a 100 px grid and `boxes.json`. View every sheet, pick the labels
  that are still large, and retouch them. `:text` decides "red or joined to a line" by the share of the
  box that stays dark, so keep a box tight around a red word (a loose box falls below the 20% limit and
  the word stays); a word rotated about 45 degrees is larger than a letter group (60x200 px) and is
  skipped by `:ink`: use `:rect` with a tight box on flat paper.
- Left on purpose: tiny fine print, labels lying on a route line, real printed props (a book cover,
  a compass rose, a poster) and anything the shot needs to be readable.

- Coordinates are the still's own pixels; `ellipse` is the default shape (`rect`, `ink`, `text` too). Each region is at most
  3% of the image and all of them at most 6%; the CLI refuses a region outside the image, a larger
  one, and an empty reason. Use it **only** for small defects; never to change a character, a face,
  clothing, a pose or the composition (that is a new prompt and a stills job for that key).
- The source is the still that currently supplies the key under the per-key rule. The fill is
  deterministic (numpy + Pillow): harmonic (Laplace) inpainting from the region's boundary, then
  texture sampled from a ring of untouched pixels around it with a generator seeded from the
  source's sha256, and a 3 px feathered edge; every other pixel is copied byte for byte. The same
  source and regions always give the same file.
- It writes `stills/retouch/<key>-<n>.png` and records a `still_retouch` artifact and a
  `retouch`/`applied` event: source path, sha256 and job id, the regions, the method (with its
  iteration count and noise seed), the output sha256 and the reason.
- The retouch supplies its key in place of its source while that source is still the key's current
  import. A newer stills import of the key makes it **stale**: it is no longer used and `status`
  says so (retouch the new still if it needs it). A second retouch of a key starts from the first.
  `retouch-undo <key> --root ... --film N --reason "..."` retires the newest (kept on record); the
  key falls back to the retouch before it, else to the import. A retouched file that no longer
  matches its recorded sha256 stops `film`.
- `--job <stills job id>` (on `retouch` and `retouch-undo`) works on that job's file instead of the key's
  newest import. Use it when the film's pick for the key is from an older job (the film takes the scene's
  picked file): `retouch` on the newest import then never reaches the film. Check with a preview or
  `status`; a retouch whose source job the film picks is not reported stale.
- Look at the retouched still before the film uses it. `status` lists the retouched keys; the film
  artifact's `stills_by_key` gives a retouched key as `{job_id, retouch: {path, sha256, n, reason,
  source_path, source_sha256, ...}}` and `retouched_keys` lists them.

### 13.3 Score

Default: the cleared VCSL original-composition route of `earnalism-audiobook-score`
(`editorial_score.py`), cues at measured boundaries. Richer colour (strings, flute,
tanpura/sitar textures): ACE-Step instrumental cues from a theme brief (`job music`,
`"lyrics": "[instrumental]"`), arranged at scene starts with `film --cues-job <id>`.
No drums or vocals under narration; silence at turns.

### 13.4 Assembly (`film --film N --logo ... --end-card ... --score ...`)

What the CLI does, in order:

0. Refuses a narration group with a `suspect_truncated` unit (≥ 29.0 s, or > 1.6 x the
   job's median characters per second: Parler's ~30 s cut-off) unless the owner listened
   and names it with `--accept-qc <unit_key,...>` (see `earnalism-voice.md`).
1. Concatenates the imported narration WAVs with the voice pauses and **measures** every
   unit boundary (`eav.film.narration_track`, ffprobe) → `film/film-NN/timing.json` with
   a provenance block (method, measured_with, WAV hashes, narration job id).
2. Writes SRT subtitles from that measured timing.
3. Trims the score bed to the narration and masters with `eav.mix.duck_and_master`:
   score ducked 19 dB under speech, −16 LUFS integrated, true peak ≤ −1 dBTP. A miss is a
   QC failure, not a warning.
4. `eav.film.assemble`: slow push-in on each still, cross-dissolves on narration
   boundaries, the approved Earnalism logo lockup top-right (from `earnalism-video`, no
   backing box), the approved END card once.

### 13.5 Review

`qc` checks loudness and peak and writes a contact sheet; look at it. It also lists any
`suspect_truncated` narration units (advisory, with the owner's `--accept-qc` list). Then the
candidate-bound review: opening, every join, the climax and the full ending. No AI notice is
shown on screen (R9): the disclosure is in each media file's metadata and on Maison.

## 14. Film score (gate ≥ 80, every film)

`eav.film_quality.score_film(film_mp4, timing_json, plan_scenes, stills_dir, mix_wav, narration_wav,
srt, delivery="youtube", size, mode="stills"|"shots", shots=None)` scores an assembled film 0–100 before the owner sees it; the gate is
`FILM_QUALITY_MIN = 80`. It reads what `film` wrote (`film-NN.mp4`, `timing.json`, `film-NN.srt`,
`mix.wav` with its `mix.score-ducked.wav` stem, `narration.wav`), the film's scenes and the exact
stills it used (`stills_map(root, <film artifact>.stills_by_key)`). Six categories, each split
evenly over its checks; a check loses its points linearly from no failures to its zero point:

| Category (points) | Checks | Fix |
|---|---|---|
| sync (20) | each scene cut sits in a narration pause ≥ 120 ms within ±80 ms; each SRT cue within 100 ms of its timing.json unit (zero point: 10% off) | `retime` |
| mix (20) | speech ≥ 10 dB over the music in voiced frames (per 1 s window; 10%); no level jump > 8 dB between adjacent 3 s windows away from a scene cut (5%); true peak ≤ −1 dBTP; integrated loudness of the film within ±1 LU of the delivery target (−16 LUFS for YouTube and the site, the toolkit's film master) | `remix` |
| picture (25) | black frames ≥ 0.25 s and frozen video ≥ 2.5 s outside the END card (3 events); stills soft (< 0.35 × the film's median Laplacian variance), enlarged > 1.5× to cover the frame, or losing > 30% to the aspect crop (10% of stills). A dark still (mean luminance < 0.18: a night shot, smooth rather than soft) is left out of the soft check and its median; a smooth one is a `listen` finding | `regenerate_still:<key>` / `rerender` / `listen` |
| pacing (15) | a still on screen > 20 s or < 2.5 s; a scene with no still change > 26 s (20%). (Orchestrator ruling: the owner approved বিচারক with stills of 13.6–19.3 s, median 16.2 s) | `regenerate_still:<scene>-<next k>` / `retime` |
| consistency (10) | adjacent stills of a scene > 3 × the film's median mean-Lab distance apart (and ≥ 6 ΔE): possible drift (30%) | `listen` |
| delivery (10) | h264 yuv420p at 25 fps and the requested size, AAC 48 kHz; length = narration end + END card ± 0.5 s; moov before mdat (faststart) | `rerender` |

A check whose input is missing (no narration, mix or SRT) earns no points, is listed under
`unmeasured` and gets a `listen` finding: an unmeasured check is never full points. The score is
signal-level: it cannot see a still that contradicts the text or hear a wrong word, so the owner's
review stays the approval.

**CLI.** `film` (without `--shots`) scores the film it just assembled and prints the score (advisory:
the film stands). A `film --shots` cut does not score itself: it writes `film/film-NN/timing.json` (the clause timing
on the film's timeline, offset by the 4 s title card) and `narration.wav` (the scenes' `voice/<scene>.wav` joined on the same
frame-aligned starts as the scene mixes; not written, and the sync and intelligibility checks then unmeasured, while a
scene's voice file is absent), records every shot's span in the cut, and `film-score` scores it with `mode="shots"`: 24 fps
delivery; pacing by shotplan's own limits (a glide or static shot at most 6 s, a Wan shot at most 12 s, at least one shot
per 6 s of a scene); the duration rule is the picture end + the credits card + the END card; the closing fade, title, credits and
END cards are not picture defects; a freeze wholly inside a `static` shot is exempt (D6), a frozen glide counts; subtitle cues
must be on screen for each spoken clause (the captions hold and merge cues). qc's film gates (section 10) still apply on top.
`film-score <film_id> --root <dir>` (`1`, `01` or `film-01`; it covers the `--shots` cut, as `qc` and `social` require) scores the latest assembled
cut again: it writes `quality/film-NN.json` (the result plus `film_sha256`), records the event
`quality/film_scored` (score, categories, mp4 sha256, findings per fix) and prints the score, the
categories and the findings grouped by fix; `Next:` names the fixes or the next step. Fix the
findings (a stills job for each `regenerate_still:<key>`, remix, retime, rerender), run `film`
again and it scores the new cut.

**Gate.** `qc` (which hands the package to the independent review) and `social` (the YouTube film
description, the hand-off to posting) refuse while the latest film (also a `--shots` cut) of any target has no film score
(exit 2), a score of another cut (the mp4's sha256 differs: exit 2) or a score below 80 (exit 5).
After the owner has reviewed the findings, `--accept-film-score <score>` (the exact current score,
repeatable per film) lets that command through and is recorded as `quality/film_accepted`; a value
that is not a below-gate film's current score is refused. `reel`, `bundle-audio` and `preview`
ship no film (reels are their own clips; the bundle and preview are audio) and are not gated here.

**বিচারক calibration.** The approved film-01 scored 86.0 at the first thresholds (14 s stills, no
dark-still rule). Its masked-speech findings at 420–450, 533–570, 841–870 and 960–990 s were a
mastering bug, not the score: `eav.mix._gain_for` indexed samples in float32, which stops
advancing past 2²⁴ samples (~350 s at 48 kHz), so each 30 s chunk after that took the duck gain
of its first sample (fixed: float64 index; `tests/test_mix.py` LongFilmDuckingTests). At the rulings
above it scores 93.5 (pacing 15/15) and passes the gate; its shipped mix still carries the
un-ducked spans until the film is re-mixed with the fixed `mix.py`.
