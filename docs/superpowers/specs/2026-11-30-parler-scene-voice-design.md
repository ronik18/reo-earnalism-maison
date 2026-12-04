# Parler scene voice for cinematic films: design amendment

Date: 30 Nov 2026. Amends `2026-11-27-earnalism-cinematic-film-design.md` (section 9 "Voice", "The model is Eleven v4").

## Owner decision

30 Nov 2026: **"C: Full films, approved Parler voice"**. The films of the live Read/Listen titles take the cinematic route (`eav orchestrate`: scene voice, scene timing, plan-shots, stills, at most one Wan clip chain per scene, cue, `film --shots`, qc). They are narrated with the owner-approved Parler narration already made for Listen (`docs/OWNER_TASKS.md:49`, "Approve all", take-set prefixes). No ElevenLabs narration is made and no credits are spent. The source book's transcript is never changed and nothing is re-recorded.

For these titles this replaces section 9's Eleven v4 passages. Eleven v4 (`split-passages`, `import-take`) stays available for titles without an approved Parler narration.

## What the thakurda pilot measured (production/audiovisual/thakurda, read-only)

- The current narration is `narration-90d5e987`, with redo `narration-90d5e987-u1` supplying units f01s016-006, f01s027-002 and f01s027-004 (`narration/unit_replaced`). Its score is 97.9 (fresh). `takes_set_sha256` is `9a4960843607933425eb1ce307ff1602f70e89ae42e76bf075bad3e60116db4a`: the same value in `quality/narration-90d5e987.json`, `maison/narration-only-approval.json` and the OWNER_TASKS prefix.
- The film has 178 voice units in 28 scenes. Unit keys are scene-scoped (`f01sNNN-MMM`, built per scene by `voice_units`), and each scene's units spell its text exactly (28 of 28). **So no scene boundary falls inside a unit.**
- The film track (`_measured_track`, the same levelled, tidied, room-tone track Listen uses) runs 1511.1 s. 117 units are longer than 6 s. With a 0.85 s lead-in and 2 s tail per scene, the 28 scene voices total 1555.6 s.
- Why the gaps exist today:
  - Only `import-take` writes `film/film-01/voice/<scene>.wav`.
  - `cli.scene_state` returns state `voice` with an Eleven v4 / `voice.json` / `split-passages` text whenever that WAV is missing (cli.py `scene_state`, the first branch).
  - `_cinematic` switches the title to that flow as soon as `film/film-01/shots/` or `voice/` exists. Until then, status shows the main flow ("Write the world bible ... job stills").
  - `scene-timing` treats a hand-placed WAV as one passage and stops on any punctuation mark without a measured pause (`_passage_clauses`). Parler does not pause at most commas, so it stopped on 21 of 28 scenes.

## A. `eav scene-voice <narration job> --root <title> --film N`

**Refusals** (exit 2 unless stated; nothing is written on any refusal):
1. The job is not the film's current narration (`_latest_job(rec, "narration", film-NN)`). A redo job, a chunk or a retired job named directly is refused, because redo takes are applied through `_replacements`.
2. `_quality_state(rec, job, actual=True)` is None (not expressive) or not `fresh` (stale). With code 5: the score is below 80.
3. The current digest (actual takes, replaced units included) differs from `quality/<job>.json` `takes_set_sha256`.
4. The owner's record (`docs/OWNER_TASKS.md`, found above the root as `narration_bundle._owner_record` finds it) has no line with the job id and the digest's first 12 hex characters.
5. When `maison/narration-only-approval.json` exists, it does not name this job with the full digest.
6. A scene's units do not spell its text. On mismatch the in-unit rule applies, and that scene is refused when it fails: "scene X: boundary inside unit U has no measured pause of at least 0.15 s within tolerance of its text position".

**Build** (deterministic, no listening by ear):
- Render the whole film track once with `_measured_track`, the function Listen's `bundle-audio` uses. Tidy, room tone and the pauses inside and between units are identical to Listen. Listen renders per source chapter and levels toward the median of each chapter's units, so the levelling is identical to Listen per chapter: for a film of one chapter (all 13 approved titles) the film track is Listen's render; for a film spanning several chapters the whole-film render may level some units differently.
- Slice each scene from its first unit's start to its last unit's end. Every pause inside a scene is kept sample for sample.
- Add `passages.LEAD_IN_S` (0.85 s) before and `passages.TAIL_S` (2.0 s) after, as room tone from `narration_join.room_tone`. It uses the title's `expressive.room_tone` settings, seeded with `expressive.gap_seed("<scene>:lead")` and `("<scene>:tail")`.
- In-unit boundary rule (guard): split at the measured pause (−38 dBFS, at least 0.15 s) whose midpoint is nearest the boundary's position estimate (`retime.match_pauses`), and only within its tolerance. Otherwise refuse that scene. The text is never re-cut or re-spoken.

**Writes:**
- `film/film-NN/voice/<scene>.wav`.
- `voice/<scene>.scene-voice.json`: schema `earnalism.audiovisual-scene-voice.v1`, with job_id, takes_set_sha256, quality score, the units (key, source job, wav sha256, offset in the scene WAV, whether replaced), lead_in_s, tail_s, track sha256 and wav sha256.
- `shots/<scene>.timing.json`, the existing `TIMING_SCHEMA`, built from the unit offsets (see B).
- Artifacts `scene_voice` and `scene_timing` (meta: target, scene, job_id, takes_set_sha256), and one event `scene_voice/built` with {target, job_id, takes_set_sha256, score, scenes, track_sha256}.

**Re-running:**
- On unchanged takes it rewrites nothing; the bytes are verified to be identical.
- After a take change (a new redo or a retire), the approval no longer matches (refusal 3 or 4). Every scene voice whose manifest digest differs from the current one is stale.

**Flow changes (cli.py):**
- `_cinematic(rec, root, t)` is also true when `maison/narration-only-approval.json` names the film's current job. This makes status' `Next:` for thakurda the scene-voice command, not "Write the world bible".
- `scene_state` returns state `voice` with the text `eav scene-voice <job> --root … --film N (owner-approved Parler narration, takes <12 hex>)` when an approved Parler narration exists. It returns the Eleven text only when none exists.
- A voice WAV with a `.scene-voice.json` manifest whose wav sha256 or digest is not current is state `voice` (rebuild), never `timing`.
- `scene-voice` joins `orchestrate.ALLOWED`. State `voice` with an approved Parler narration is a local step that orchestrate runs once per film; it takes no owner flag. Without one, `WAITS["voice"]` stays OPERATOR.
- `bundle-audio` is unchanged: a title with a Parler job keeps `_measured_track`, so Listen and the film use the same samples (per chapter; see the whole-film render above).

## B. R1 at Parler pace

R1–R3 as written stay. R1: no stretch over 6 s without a new subject, action or composition, and a glide alone does not count. R2: at least ceil(s/6) shots, none over 8 s unless Wan, none over 12 s. R3: a peak at 70–85% in a shot of at least 4 s, planted. R12: at most 1 Wan shot per scene.

**Timing** (scene-voice writes it; scene-timing re-derives it from the manifest, idempotent):
- Unit edges are exact, from the track.
- Inside a unit, a clause boundary is a timing boundary only when `retime.match_pauses` matches it to a measured pause. An unmatched boundary merges its clauses; it is not a stop.
- A measured unpunctuated pause of at least `shotplan.BREATH_MIN_S` (0.15 s, −38 dBFS) is a breath boundary.
  - Its audio position is measured.
  - Its text split is the word boundary nearest its position estimate by the unit's local characters per second. This is recorded `"split": "position"`, so plan review checks the vo column.

**Cut candidates:**
- Unit boundaries, matched clause pauses and breaths. This is the existing `shotplan.beats` rule, unchanged.
- Plus one new tail cut at `speech_end + 0.3 s`, inside the R4 tail with no words. The input names it as a final shot with `"beats": "tail"` (vo empty).
- No cut is ever placed mid-word or without a measured pause.

**Thakurda, measured:**
- Unit edges alone leave long stretches in all 28 scenes; the longest is 16.2 s.
- With breaths and the tail cut, 9 stretches of 6.1–7.5 s remain in 9 scenes: f01s002, 003, 004, 005, 010, 022, 024, 025 and 028. Each lies inside one unpunctuated clause with no pause of 0.15 s or more.
- Punctuation-matched weak pauses (−32 dBFS, 0.10 s) remove none of them.
- In each of these 9 scenes the stretch becomes that scene's single Wan shot (R12 holds): 2 chained clips, each with its own `actions` text. That is R1's performed action, already accepted by `shotplan.check`.
- A deterministic search over these candidates finds a plan in all 28 scenes that meets R1, R2, R3 and R12: 345 shots, 9 Wan shots, 18 clips, the other 19 scenes all glides. It runs as `shotplan.r1_min`, the input to the estimate and to plan-shots' feasibility message.

**What plan-shots adds:**
- For a planner input whose beats leave a stretch over 6 s, plan-shots prints the exact stretches and the legal cut times inside them.
- When no legal cut exists, it names that stretch as the only place for the scene's Wan shot.

**The spec's "4–8 s per shot"** (27 Nov reconciliation) is not code. It cannot hold at this pace: with cuts only at measured pauses, a 4 s floor fails in 23 of 28 scenes. The plan above has 88 shots under 4 s. This needs owner approval (point 1).

## C. Cost for thakurda

> **Amended 1 Dec 2026 (episodic films design §9).** The thakurda figure in this section (the first US$17.61 / 16.8 CU, and the corrected US$66.91 / 53.6 CU of one job per scene) is **superseded** by `docs/superpowers/specs/2026-11-30-episodic-films-design.md` §7.2.3: film-wide batched jobs, 2 takes per Wan shot and a 25 % reserve inside the hashed figure, US$31.68 / 31.4 CU on the measured 345-shot plan, re-made on thakurda's ElevenLabs timing before the owner records it. The cost of `scene-voice` and the R1-minimum search are unchanged. The text below is kept as the record.

All figures are stills plus film_clips at the rates in `production/audiovisual/rates.json`, priced with the forecast functions the `job` build uses (`derive_compute`, `budget.forecast`, `gpu_seconds`, `usd_estimate`). orchestrate builds one job per scene and kind (`<slug>-<kind>-<scene>`), so each scene's stills job (cut into chunks of at most 3,600 s only where one scene needs it) and its film_clips job (sessions of at most 70 minutes, a depth-only job for a scene of glides) is priced with its own set-up: decode, export, the stills gate and the depth model, about 0.7 CU on an L4 per job. Nothing is batched across scenes.

| Plan (345 shots, 9 Wan shots / 18 clips) | Modal US$ | Colab CU |
|---|---|---|
| Spec as written: 3 candidates per shot, Wan 1280×704 | 79.56 | 67.4 |
| 3 candidates, Wan 896×512 | 74.33 | 61.0 |
| `eav film-estimate` as built (1 candidate per shot, Wan 896×512; 28 stills jobs, 28 film_clips jobs, one per scene) | 66.91 | 53.6 |

- The tool's figure is the one the owner sees: US$66.91 / 53.6 CU (30 Nov 2026, read-only, corrected). Split as the owner ruled ("Keep the caps; rest on Colab"): US$4.97 on Modal (4 jobs) within the US$5.34 left, the rest 49.5 CU on Colab (52 jobs). The title's CU check counts the whole film's 53.6 CU, Modal jobs included: it fits the title's 60 CU. The month's 100 CU had 67.1 CU used in November 2026, so the Colab part waits for a month with room or the owner decides.
- Correction (30 Nov 2026): the first figure, US$17.61 / 16.8 CU, priced 4 stills jobs and 4 film_clips sessions batched across scenes. orchestrate never builds those: it builds one job per scene and kind, each paying its own set-up, so that figure understated the cost about 3×. An owner decision recorded on the old figure does not bind the new one (its `estimate_sha256` differs).

- Pricing each scene alone is now the estimate itself: `plan-shots` prints the same per-scene figure, and every job pays the 900 s decode set-up plus export (and the stills gate or depth model).
- Music is excluded. 28 ACE-Step scene jobs of 3 cues would be US$35.35 (26.0 CU). The owner's score route ("ACE-Step where the title stays within its cap, otherwise VCSL") makes it VCSL at US$0.
- **Thakurda has US$5.34 left** of its US$6 Modal cap (US$0.66 spent).
- No compliant film fits. R2's floor alone (1,556 s / 6 = 260 shots) is US$6.18 of stills at one candidate.
- Reusing one still across adjacent breath cuts with a changed glide is rejected. It fails R1 ("a glide alone does not count"), qc `new_info` and the holds gate (stills that share a file hash).
- The integration line's US$5–11 a title does not hold for thakurda's 28 scenes. The owner's "C" target was US$20–40 a film.

**Where the figure surfaces:**
- `eav film-estimate --root <title> --film N --rates <rates.json> [--candidates 1|3]` is read-only. It prints the `shotplan.r1_min` plan's shots, clips, US$ and CU against the title's remaining Modal cap (budget.modal_caps; US$7 for atithi, samapti and megh-o-roudra) and the title and month CU caps. scene-voice prints the same line at its end.
- When the estimate passes the remaining title cap, orchestrate puts the title in its summary's owner section with the exact figure. It builds no stills, film_clips or music job for that film until an owner event exists: `film-estimate … --record --by <owner> --quote "<owner's words>"` writes `film_estimate/owner_decided` with the figure and its sha256.
- orchestrate refuses `--by`, so it can never record that event itself.
- Controller ruling (30 Nov 2026): the film-estimate hold applies to every title, because the owner's rule is an exact figure before spend. It fails closed: until every scene of a film has timing and the film can be priced, orchestrate builds none of its stills, film_clips or music jobs, an operator wait (`estimate_hold`, exit 0). The owner hold (`cap`, exit 3) compares the film's figure less its own spend so far with the title's Modal cap left.
- `job` and modal-request still refuse past the caps, as they do today.

## What Phase 1 prepares (per title, hand-written before orchestrate)

**No longer written per title:** `voice.json`, split-passages, tagging, Eleven takes, credits and hand timing. scene-voice replaces all of them.

**Unchanged:** the world bible (`specs/world-bible.json`), look-book, music brief (`specs/music-film-01.json`), anchors spec (`stills-film-01-anchors.json`) and `peaks.json`.

**Changed:**
- The paper edits plan about 12 shots a scene, not the plan's 4 keyframes (thakurda: 345 shots against 105 keyframes). The stills prompts scale with that.
- The 9 R1-forced Wan shots replace or join the `peaks.json` beats: a scene has one Wan shot only. Where a forced stretch and a peak fall in different scenes, both are kept. Where they fall in the same scene, the forced stretch wins, or the planner shows a legal cut.
- The thakurda pilot's brief-defect report (`.superpowers/sdd/2026-11-29-films-for-live-titles/task-2-thakurda-report.md`) is not in this checkout and is not folded in here.

## Owner approval points

1. **Shot floor.** At Parler pace, shots may be shorter than the 27 Nov "4–8 s per shot" text, down to the spacing of measured pauses (88 of 345 in thakurda). R1–R3 and R12 are unchanged.
2. **Thakurda's film figure, under "Ask per title".**
   - US$16.51–37.60 of GPU work against US$5.34 of Modal cap left.
   - Choose: the remainder on Colab under "B" (16.6–37.2 CU of the title's 60 CU), or more Modal.
   - Optionally approve 1 candidate per glide shot (section 2 says three), which halves the figure.
   - Corrected 30 Nov 2026 (one job per scene, section C): the figures as asked were batched across scenes. The
     real range is US$66.91–79.56 / 53.6–67.4 CU; at 1 candidate per shot, US$66.91 / 53.6 CU, within the title's
     60 CU. The owner sees the corrected figure before any spend.

## Owner decisions (30 Nov 2026, answered in the audiovisual session)

1. **Shot floor:** "Yes, allow shorter shots". The 27 Nov "4–8 s per shot" is replaced for these films. R1 (new visual
   information at least every 6 s), R2, R3 and R12 (at most one Wan shot per scene) are unchanged.
2. **Candidates:** "1 candidate per shot". Stills jobs for these films draw 1 candidate per shot instead of 3. A shot
   whose candidate fails a gate or the owner's pick is redrawn on its own (a recorded `-rN` fix job).
3. **Budget:** "Keep the caps; rest on Colab". Each title uses its Modal cap (US$6; US$7 for atithi, samapti and
   megh-o-roudra) and finishes on the monthly Colab units through the batched Codex prompt, live titles first. No
   new money. `eav film-estimate` shows each title's exact figure before any job runs.
