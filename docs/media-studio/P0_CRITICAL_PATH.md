# P0 critical path to the first verified release (owner's mandate of 17 December 2026)

Reading of `MANDATE_P0_20261217.md` against the programme's state. Written 2026-12-17T04:34Z by the principal from a
read-only inventory of the repository at `dd76d1c6` (made by a worker on a cheaper model, spot-checked here) and from
the reference pack. This file does not replace `TASK_LEDGER.json`, `CHECKPOINT.json` or `LIVE_STATUS.md`: package
states live there. It says which work is P0, who holds it and what proves it.

Nothing in this file is a claim of completion. No frame of the flagship film exists beyond test shots; no narration,
no master, no publication.

## 1. What the mandate settles

| Question that was open | Settled as | Source |
|---|---|---|
| Which "29 items" | The 29 rows of `production/audiovisual/thakurda/prove/traceability-20261216.json`. No other 29-item list was found in the repository; the supervisor keeps 29 private parent rows of its own, which are a different list | mandate section 1; supervisor's relay of 17 Dec |
| The "fifth line of videos" | Six sections: the Earth flagship as a cross-cutting benchmark, the four pillars, and Mythology as the sixth. No fifth pillar is invented | mandate section 3; reference pack `START_HERE.md` |
| Shares of the pillars | The earlier 40/25/20/15 stay a prior. Mythology has no share set; none is invented here. Rebalancing waits for capacity and evidence | pack `START_HERE.md` |
| The owner's visual references | Received on 17 Dec as the reference pack (ZIP sha256 `877ccaceea687fd65e20073e46f462bd1cc9076ce4f145ba47f16564b88186e6`, 42 files: 19 reference images, 6 boards, briefs, contract, manifests). Private: kept outside this repository, referenced by hash and image id | owner's relay |
| RunPod bill reconciliation | A backlog item. Estimates stay provisional and counted in full; it blocks nothing except a request the balance cannot cover | mandate section 5 |
| Gemini live review | AUTHORISED for quality reviews by the owner on 17 Dec (amendments file, section C); US$8 soft and US$10 monthly unchanged, one shared ledger, US$2 kept for release reviews; every other Gemini use stays blocked | owner, 17 Dec |

## 2. Decisions taken here (recorded in `ARCHITECTURE_DECISIONS.md`, AD-18 to AD-21)

1. **One pipeline, six profiles (AD-18).** The six sections are profiles of the existing acceptance machinery
   (`eav/prove.py`), not six pipelines. The pack's rubric (25/20/20/15/10/10, pass at 90 with every dimension at 80% or
   more, every hard gate passed, no regression against the best approved baseline) seeds a contract through
   `prove-init --section`. Uncalibrated starting values.
2. **First cut is deterministic first (AD-19).** Every shot that states or shows a physical fact is rendered from data
   (Blender, Manim). The draft manifest's generative share (about 42% of runtime) is not on the critical path: the
   benchmark that would choose those models is blocked and no hosted-video adapter exists. Shots planned for those
   lanes are redesigned for the deterministic lane or left out of the first cut. This is a scope reduction of the kind
   the mandate allows; it lowers no gate. It can be reversed when the benchmark clears a model.
3. **The first publication does not wait for the upload adapter (AD-20).** Publishing stays with the owner until a
   standing authorisation exists, so the first accepted film can be uploaded by the owner by hand from a release
   package. The upload and reconciliation core is built in parallel (assigned to the supervisor as an offline module,
   section 6).
4. **Sound needs a listener (AD-21).** A transcript match is not an audio acceptance. The sound gate is passed by a
   person's listen-through or by a live multimodal review, which is blocked today. One of the two is an owner action
   at that stage.

## 3. P0: the dependency-complete path for "What Would Happen If Earth Stopped Rotating?"

Status words: NOT_STARTED, IN_PROGRESS, BLOCKED, IMPLEMENTED_UNVERIFIED, VERIFIED (the pack's dashboard vocabulary;
the ledger keeps its own). "Writer" is who changes the files; "check" is who verifies, never the writer.

| Id | Requirement | Package | Writer / check | Status | Evidence today | Next step |
|---|---|---|---|---|---|---|
| P0-01 | Reference pack read; six section profiles, common hard gates and rubric in the skill; contracts seeded from them | D3 (part), new | worker / principal, then supervisor | IMPLEMENTED_UNVERIFIED | `eav/sections.py`, `references/section-profiles.json`, `prove-init --section`; 185 tests pass on the principal's run (17 Dec, `VALIDATION_EVIDENCE.md`); no film scored against a profile yet | the supervisor's independent read; first use is the flagship contract (P0-04) |
| P0-02 | Facts closed for script v6: every factual sentence in class S, D, P or M with an opened source; the two sentences the contract draft names (rock keeps pace; the Moon's tides spin Earth back up) either supported at first hand or reworded | G1 | worker / principal; supervisor's source QA as a second read | DONE (independently reviewed twice; approved by the owner, see P0-03) | `freeze-readiness-v6.md` (17 Dec): 41 of 51 factual sentences ready, 10 not; `script-v7-proposed.md` rewords ten and re-tags two, with a derivation for the tidal torque direction (A2.19) and for where the Sun rises (A2.20); both checkers exit 0 on the principal's run; independent review `review-v7.md` (accept with fixes, 0 high, 3 medium, 6 low); principal's dispositions in `review-v7-response.md`; corrected text `script-v7.md`, 1,393 words after a second independent read (`review-manifest-v2.md` part 1; rows C17 to C20), 51 factual sentences (S 15, D 22, P 12, M 2), checker exit 0 | none before the owner's reading; the supervisor's source QA stays welcome as a second read |
| P0-03 | Script approved by the owner | G1 | owner | DONE for v7 (owner, 17 Dec: "Approve script v7"); v7.1 = v7 with the owner's own replacement sentence for the lunar day (17 Dec) and two consequential edits the owner has not yet seen named (a colon and ", and" became full stops; "its equator" became "the Moon's equator"). Editorial approval only: facts, originality, ownership and legal release are separate decisions (clearance record not yet written) | `script-v7.md`, 1,393 words, about 9:17 at 150 words a minute; reviews v2 to v7 and a second read on file; reading copy `script-v7-reading.md` | none; a changed word needs the owner again |
| P0-04 | Acceptance contract frozen before production, with the pack's rubric, the section's hard gates and one requirement per reference R01 to R06 | G1 | principal / supervisor | DONE (v1 frozen 17 Dec 2026 07:34Z for script v7; v2 frozen 17:40Z for script v7.3 on the owner's words "Freeze contract v2", sha256 1dd57bdd05df, and governs) | `production/audiovisual/earth-stops/prove/contract-v1.json`, frozen, sha256 808ae39304cb (`prove-check`: no problem): rubric 90 with floor 80, gates c1 to c7, R01 to R06, 9 journey lines and 15 scenes from shot plan v4, budget from estimates. The journey and scenes were checked by an independent reader before the freeze and corrected (`prove/journey-scenes-review.md`: 18 findings, 3 high, then 2 wording points). A frozen contract proves nothing about the film: nothing has been rendered, recorded or judged against it | none; a change is a new contract version, and a lowered standard or a raised budget figure needs the owner's words |
| P0-05 | Earth scene at the level of R01 to R06 at 1920x1080: real cloud data, night lights, thin atmosphere, ocean glint, WGS 84 flattening; reusable scene driven by a shot file | D4 | worker / independent reviewer, then supervisor | IN_PROGRESS (round 5 rendered, makers' state, under independent review; round 6 running with NASA's own cloud map at 2048x1024, fetched from a NASA host and hashed; NASA's 8192 cloud file not obtained: host reset twice, mirror 404) | 17 Dec: reusable scene (`render/earth_scene.py`, `earth_spec.py`, shot files in `render/shots/`; 61 spec tests pass on the principal's run); real day map, a cloud layer estimated from NASA's composite, night lights, scattering atmosphere, WGS 84 flattening measured in frame; six 1920x1080 stills (`render/evidence/earth-ref-stills-contact.jpg`). Maker's notes: R04 at its reference, R05 at it on restraint only, R01, R02, R03, R06 BELOW (small disc and blown glint; no warm limb layer or Sun; soft terminator). The principal looked at the sheet and the R02 pair and agrees. The 8k map and NASA's own cloud layer could not be fetched. Independent comparison (`render/evidence/earth-ref-stills-review-20261217.md`): R01 to R04 BELOW, R05 and R06 COMPARABLE; 5 high, 9 medium, 7 low defects | correction round (Sun, warm limb layer and thinner glow; glint; clouds; grain; terminator blend; highlight roll-off; R01 framing), then a fresh independent comparison |
| P0-06 | Direction manifest re-timed to v6 and every shot bound to a deterministic template with a shot file; claim-to-shot map | G1 | worker / principal | IMPLEMENTED (v4 adopted as the working plan after two independent reviews; 17 Dec 08:16Z re-timed to the measured voice: master 9:13.5, every plan rule holds at the measured timing, `production/audiovisual/earth-stops/timing/`; shot files not yet written for every shot) | `direction-manifest-v2-proposed.md`: 50 shots summing to the narration's 569.4 s at an assumed 145 words a minute, 9 templates, no generative shot, claim-to-shot map; a plan, nothing rendered; 17 Dec: v2 reviewed independently (2 high, 13 medium, 14 low), all accepted; `direction-manifest-v3.md`: 63 shots, 9:34.7 at 150 words a minute (10:14.5 at 140, which would fail the runtime requirement), rendered-Earth share 46.6 per cent, 28.2 s of moving render, 12 still views, every reference R01 to R06 exposed; its mechanical check reports no problem | independent review of v3; measure the voice pace at the audition; shot files for the 12 views |
| P0-07 | Render capacity for about ten minutes at 1080p: measured seconds per frame, CPU hours, and whether a GPU is needed | D4, E2 | worker measures / principal decides | DECIDED (to be confirmed on the first clip) | measured 17 Dec on four CPUs (Cycles, denoised): 1080p stills 81 to 241 s at 40 samples; a moving full-disc shot 55.9 s a frame at 24 samples, and at that setting consecutive frames differ by about as much as two seeds of one frame, so it would flicker. Sixty seconds of globe: about 22 CPU hours at 24 samples, 32 at 40, 58 to 96 for limb and close views | decision 17 Dec: eleven still renders and three short moving clips (28.2 s, about 680 frames) instead of minutes of moving globe; stills on CPU are feasible (minutes each), the clips go to a GPU of any class, Colab first; samples or temporal denoising set from the correction round's flicker measurement |
| P0-08 | Narration: a voice from the current voice bank, pronunciation list, takes within the plan's credits | G2 | worker / listener | IN_PROGRESS, NOT ACCEPTED (17 Dec 19:42Z: script v7.4, the owner's passage 8 wording; take p08-t05 regenerated; two recognisers 12 CLEAN; meters inside limits; both Gemini models clean per take and on the whole narration after a known-defect control; hearing HOLD only for feeling and storytelling quality, which needs a person. Earlier: 17 Dec 11:20Z: the lunar-day passage re-recorded to the owner's sentence and the "core" passage re-made, one generation each; two local recognisers over all 12 selected takes: 10 clean, 1 with two surnames no recogniser can confirm, 1 heard differently by one recogniser only, 0 defects; 4,916 of 11,700 title credits. 18:54Z: two Gemini models validated on known-answer controls heard all twelve v7.3 takes whole and found no defect; meters inside limits; hearing HOLD on the two surnames of passage 8; tone and feeling not judged by any validated hearer; corrected clips and the whole narration sent to the owner) | 17 Dec: `production/audiovisual/earth-stops/voice/audition-plan.md` (shortlist, pronunciation list, pace table, credits); one take in the owner's stated English documentary voice measured 164.4 words a minute (master about 8:47), 187 credits, not yet listened to (`voice/audition-20261217/README.md`) | the owner listens and confirms the voice; then passages after the script approval |
| P0-09 | Music and sound design from cleared sources; mix to the contract's loudness gates | G2 | worker / listener | BLOCKED on the title's production record (series source, fact check and rights record in the skill's format; the rights record needs the script clearance, which is not written); route and cue sheet on paper only; nothing generated or heard | 17 Dec: `production/audiovisual/earth-stops/sound/cue-sheet-v1.md` against shot plan v4; nothing generated or heard. `eav audio-check` built the same day for the three measured audio requirements (22 tests; measures, does not transcribe or listen). Open: the skill's film gates differ from the contract's loudness figures | music route and its compute budget; a transcript source for the word error rate; a listener |
| P0-10 | Assembly: 1920x1080 master, human-reviewed captions, description with sources | G2 | worker / principal | NOT_STARTED | `film.py`, `qc` | after 05 to 09 |
| P0-11 | Independent review of the actual master: decoded picture and motion by an independent reviewer; sound by a listener (AD-21); timestamped defects; only failed shots re-rendered | G2 | reviewer, listener / principal verdict | NOT_STARTED | PROVE machinery proved on Thakurda (verdict REJECTED there) | after 10 |
| P0-12 | Rights ledger: every dataset, font, track and voice with its licence and notice; NASA material without implied endorsement; synthetic-content disclosure decided | G1, G2 | worker records / owner clears | IN_PROGRESS (17 Dec: NASA media-usage policy page fetched and hashed, credit line recorded; `render/assets.md` being rewritten by the round 6 worker; the release-decision interface with eleven mandatory gates is committed, `references/release-compliance.md`; the gate module, the script clearance record, `rights/assets.json` and `rights/disclosure.json` do not exist yet) | `render/assets.md`: "licence recorded, clearance pending" | extend to the new datasets; put the clearance question to the owner with the film |
| P0-13 | Release package and the owner's release decision | F3 | principal / owner | NOT_STARTED | policy in `references/publishing.md` | after an ACCEPTED verdict |

**Mandate section 4, the five reference-fix deficiencies.** None is fully resolved (`A3-reference-fix-verification.md`).
The flagship's deterministic lane uses neither heal nor masked edits, so they are not on its critical path; they stay
P0 for every film that repairs generated pictures. Open, in order: (a) no detector looks inside a repainted region for
a visible patch (one was tried and rejected); (b) the out-of-mask ledger row has never been written by a real leak: a
deliberate leak fixture through the real `import` closes it; (c) two rows of the 29-row matrix still said the GPU
release check was "queued" although it ran on 16 Dec: corrected on 17 Dec, and the stopped-run row is now partial with its limit stated; (d) heal: the gate avoids bad heals, it
does not make a patch invisible, and Thakurda's rejected heal plates stay rejected.

**Necessary P1 and P2 inside this phase:** the freeze-readiness audit's findings (P1); correcting the stale statements
the inventory found (Modal ceilings in three files, the matrix rows above, `EXECUTION_PLAN.md` "Now") (P2); CI on the
head that carries these changes (P1).

**Not on the first film's path, kept in the backlog (`TASK_LEDGER.json`):** vertical masters, Shorts and Instagram
adaptations, titles and thumbnails (P1, made from the accepted master before release); D2 benchmark and D3 routing
for generative lanes; E1 durable runtime; F1 adapter and F2 analytics; H1, I1; the other five sections' pilot
previews; Thakurda Version 2 (held, section 5).

## 4a. Dashboard for both agents, 2026-12-17T17:06Z (asked for by the owner; replaces the 11:56Z checkpoint)

Written by the principal from the files named, the remote branch heads, the pull requests and the supervisor's
private queue (read-only). Head at writing: `24116515` on the remote plus this push. A status here is what the
evidence shows; nothing is called accepted because a test passed.

**1. Who owns what, and what is happening now** (`WORKSTREAMS.json`; checker: 8 workstreams, no path overlap)

| Workstream | Writer | State now |
|---|---|---|
| WS-A1 Earth flagship (P0-01 to P0-13) | Claude | 17:50Z: Earth round 7 reviewed, bar not met (R05, R06 COMPARABLE; R01 to R04 BELOW; 5 high defects); round 8 part one (a new limb atmosphere) running; look round 6 running; timing version 3 and contract v2 done |
| WS-A2 shared state, skill, mirror | Claude | active; this push |
| WS-A3 release gate (PASS, HOLD or FAIL) | Claude | module built and reviewed by Codex (RG-01 to RG-03 closed); no title has a decision; earth-stops records unwritten |
| WS-A4 acceptance of the literary films | Claude | waiting: no media has been handed back for a verdict |
| WS-B1 The Selfish Giant | Codex | draft PR 142 at `5718cd9c`: recovery, unfrozen contract draft, bounded one-shot proof proposed; no new media |
| WS-B2 Thakurda Version 2, scene f01s008 | Codex | HELD at shot 4 (same high defect after five rounds); a controlled pose solution is being worked on paper |
| WS-C reference fixes, patch detection | Codex | integrated (`85a24186`, merge `dd0a2d0f`); detector thresholds synthetic: VALIDATION PENDING |
| WS-D release queue, record, analytics | Codex | integrated (`223ec184`, merge `14ea73fd`; F1 lock fix `62de423a`); offline only, nothing activated |

**2. Done, independently verified, remaining**

- Done and independently checked: script wording through v7.3 (two independent factual reads, owner's editorial approval of
  each wording; S41 found SUPPORTED); plan v4 with amendment 2 (independent read, six changes applied); release gate
  (Codex review); WS-C and WS-D code (principal's review and re-probe); F1 offline core (four review rounds); narration
  verifier after VN-01 (fixed here, 50 regression cases; Codex's re-check pending).
- Done, maker's state only: twelve narration takes for script v7.4 (recognisers agree with the script; each heard whole, and the joined narration heard whole, by two Gemini models validated on known-answer controls; metered: clean; feeling and storytelling quality unjudged); Earth round 7 (reviewed 17:45Z: two of six views pass); Selfish Giant contract (draft).
- First-film gates for the current script: P0-03 (wording) verified; P0-04 done again at 17:40Z: contract v2 frozen on
  the owner's words (Codex's check of the freeze pending). P0-02 has two open sentences (S43 paraphrase unverified; S64 primary report
  unopened). Everything from P0-05 on is open.
- Remaining for the flagship, in order: timing v3 and six diagram re-specs; clearance second pass, asset and
  disclosure records; contract v2 freeze; Earth scene and diagram look to their bars; moving clips (a faster route
  than the measured 220 CPU hours); music; mix; assembly and captions; independent whole-film review; hearing; gate
  decision; the owner's release decision.

**3. Production readiness of the three titles**

| Title | Script | Voice | Picture | Music, mix | Master | Release gate |
|---|---|---|---|---|---|---|
| Earth flagship | v7.4, wording approved; facts: the changed sentence and one other await their independent read; originality, ownership, legal: HOLD | recorded, machine-checked, heard by two validated models (defects only); feeling unjudged | stills near but below bar after 6 reviewed rounds; diagrams at round 5: 1 NEAR, 2 BELOW (two new high defects, both fixable), 0 MEETS; no moving clip | none | none | would HOLD today |
| The Selfish Giant V2 | public-domain text confirmed against Gutenberg | surviving components only | 26 of 62 recovered stills observed, 22 held; no accepted shot | not assessed | none (old masters unrecoverable) | not applicable yet |
| Thakurda V2 | existing | existing V1 narration; a Bengali listener still needed | pilot scene held: 9 of 10 shots have a candidate without a high defect, shot 4 does not | not started | none (V1 REJECTED, 41 reasons) | not applicable yet |

**4. Open P0 defects and release blockers**

- Earth picture: after round 7, R05 and R06 COMPARABLE, R01 to R04 BELOW, 5 high defects (review file of round 7). R03 needs a different atmosphere model (round 8, running). R04 cannot be judged at its reference view without NASA's 8192 px cloud file, which NASA's host does not serve (17:44Z); how R04 is judged otherwise is the owner's decision. Diagram look below its roll-out bar (round 6 running).
- Narration hearing HOLD on one item (18:54Z): the two surnames in passage 8 cannot be confirmed (R-C4). Everything else heard is clean. Not judged by any validated hearer: delivery fitted to the meaning, feeling, storytelling quality, the joins between takes.
- S43 needs an independent SUPPORTED verdict or an owner-approved rewording (passage 7 would be recorded again).
- Clearance record is for script v7.1 (five decisions, all HOLD); `rights/assets.json` and `rights/disclosure.json` unwritten.
- No music, no moving clips, no assembly.
- Literary: Thakurda shot 4; Selfish Giant has no accepted shot and no frozen contract; the full-film remake at the
  sensitivity case does not fit the title's 60-unit cap.
- Patch detector unvalidated on real patches (one severe real patch goes unflagged).

**5. Branches and what waits for integration**

- `claude/wonderful-bardeen-s9k90x` (draft PR 136 into main): everything of Claude's and every integrated Codex delivery.
- `codex/literary-v2-20261217` (draft PR 142 into the work branch): not integrated; waits for a frozen contract and reviewed media.
- `codex/reference-fixes-20261217`, `codex/release-automation-20261217`, `codex/f1-concurrency-20261217`,
  `codex/youtube-release-offline-20261217`: integrated; nothing pending on them.
- Not part of this programme: PR 140 (another session, one website test).

**6. Media acceptance against test completion**

- Media accepted: none. No shot, scene, narration, mix or master of any of the three titles is accepted.
- Tests: CI green on `cd3f487b` (both jobs); `24116515` was still running when read. Locally: 298 vector, 71 timing
  and verifier, 170 skill (prove, audio-check, media store). These show the tools work; they say nothing about quality.

**7. Allowances** (figures of provider accounts are not written here; see the chat report)

- Narration: title at 8,175 of 11,700 credits (154 of them for one known-answer control take on 17 Dec); the account's included credits cover the remainder.
- Managed GPU (RunPod part of the pilot envelope): 7.47 of 15 counted, none reserved; bills not reconciled.
- Gemini: US$1.202212 counted for December after narration rounds r1 to r14 and two claims-path calibration requests, of US$10 hard (US$8 soft; US$2 kept for release reviews). Runway: unused.
- Colab: Selfish Giant edition 37.57 of 60 lifetime units counted.
- The session's own model allowance cannot be read from inside the session.

**8. When each film could be ready, from the evidence**

- Earth flagship: no date is supported. Seven reviewed Earth rounds and five look rounds have not met their bars. Round 7
  passed two of six views; the limb views now need a new atmosphere model (round 8, three to four hours, outcome not
  known) and R04 has no source at its reference view. The 21 to 23 December figure given at 17:06Z no longer stands. After
  both pictures pass, the remaining chain (roll-out, clips on a GPU, music, mix, assembly, whole-film review) is two to
  four working days. The hearing is the owner's and can run in parallel.
- The Selfish Giant V2: unknown. The first measurable step is the one-shot proof (about 1.8 compute hours once its
  contract is frozen and references qualify). A full-film plan that fits the cap does not exist yet.
- Thakurda V2: unknown. One scene of the film is held on one shot; no route to a clean shot 4 is proven.

**9. Owner decisions needed now**

- ANSWERED 17:55Z (Gemini authorised for quality reviews) and 19:16Z (passage 8: the two surnames are no longer spoken; the owner's wording is script v7.4, change C36; minor narration refinements are standing, amendments section D). Still the owner's, at or before release: a listen to the narration for feeling and storytelling quality (no model can judge it: a pitch-flattened control passed both), and the freeze of contract v3 for script v7.4.
- ANSWERED 17:40Z ("Freeze contract v2"; frozen, sha256 `1dd57bdd05df`). The question was: say whether contract version 2 may be frozen (added 17:20Z): the freeze rule lists twelve mandatory rows changed
  against the frozen version 1, all following the approved v7.3 wording, and takes only the owner's own words.
- Everything else (ownership statement, voice licence confirmation, disclosure, publication consent, merge) is
  needed at the release step, not today.

**Duplicated work, stale records, conflicts found**

- Duplicated work: none active. (The second RunPod adapter of 16 Dec was withdrawn then.)
- Conflicting ownership: none; Codex found VN-01 in a Claude path and did not edit it.
- Stale and now corrected in this push: `WORKSTREAMS.json` (WS-A1, WS-A3, WS-B1, WS-B2 status and heads),
  `CHECKPOINT.json`, `LIVE_STATUS.md` running line, this section. Still stale and marked so: the P0 table in section 3
  (rows P0-05, P0-08, P0-12 describe the morning's state) and the top rows of `LIVE_STATUS.md` from 16 Dec.
- Historical, not wrong: `prove/contract-v1.json` is frozen for script v7 and stays untouched; contract v2 replaces
  it only when frozen.

## 4. Dashboard (2026-12-17T04:34Z; superseded where 4a differs)

| Item | Value |
|---|---|
| Branch and commit | `claude/wonderful-bardeen-s9k90x`; see `HEARTBEAT.json` for the head at the last milestone |
| Requirements (`REQUIREMENTS_TRACEABILITY.csv`, 637 rows before this mandate's rows) | VERIFIED 8, VALIDATED 1, TESTED 2, PARTIALLY VERIFIED 6, IMPLEMENTED 9, ACTIVE 17 (standing rules), RUNNING 5, BLOCKED 1, PENDING 588 |
| The 29-row audiovisual matrix | verified in real production 4; verified through separate testing 7; partially verified 11; implemented, validation pending 5; not exercised 1; failed 1 |
| P0 items above | 13: IMPLEMENTED_UNVERIFIED 1, IN_PROGRESS 5, NOT_STARTED 5, BLOCKED 2, VERIFIED 0 |
| Tests | last full CI run read green: head `3a7c22d2`. Later heads: read separately, see `LIVE_STATUS.md` |
| GPU proof | masked-edit resume and placement on real cards (16 Dec); stopped-run release measured on an A100 (16 Dec). No GPU work for the flagship |
| Audiovisual acceptance | Thakurda Version 1 REJECTED; Version 2 one scene, stills only, nothing accepted. Flagship: nothing to accept yet |
| Model and effort | the session's configured model at high effort for decisions and acceptance; workers on a cheaper model for builds and inventories. Served model per agent is recorded only where the agent reports it; otherwise unknown |
| Spend | RunPod: US$7.07 counted of the US$15 part, all at workflow estimates except one reconciled row; nothing open. Gemini: four smoke calls on 16 Dec; narration reviews and two claims calibration requests on 17 Dec, US$1.202212 counted for the month. Runway: none. Colab: 0 units on 17 Dec |
| ETA | contract freeze: one to two working sessions after the owner approves the script (medium confidence). Render and master: not estimated until P0-07 is measured. No date is given for acceptance or publication |

## 5. Held, honestly

- **Thakurda Version 2, scene f01s008.** Nine of ten shots have a picture without a high defect; none is clean; shot 4
  carries one. The owner's retry of shot 4 is built and held: Colab had no A100 in six attempts and the RunPod request
  was refused at the balance check before any pod. Nothing was spent. It needs a Colab card or a funded RunPod account.
- **Runway generation, the paid benchmark stages:** blocked as before. **Gemini quality reviews:** authorised (owner, 17 Dec), through `eav gemini-review` and the shared ledger only.

## 6. Who writes what

| Party | Owns | Does not touch |
|---|---|---|
| Principal (this session) and its workers | every file in the repository on the work branch, except the two files below once the supervisor starts them | the supervisor's private folder |
| Supervisor (Codex) | private reference-integrity validation, source QA, independent acceptance receipts; **assigned 17 Dec:** `skills/earnalism-audiovisual/software/eav/youtube_release.py` and `software/tests/test_youtube_release.py`, offline only, to the interface in `supervision/F1_YOUTUBE_RELEASE_INTERFACE.md`, delivered on its own branch | the CLI, shared state files, the mirror (the principal mirrors on integration), any network or live upload |

## 7. Owner actions, only the unavoidable ones

| When | Action | Blocks |
|---|---|---|
| after P0-02 | approve the script text | narration, contract freeze |
| with the master | clear the rights ledger (NASA data notices, music) and decide the synthetic-content disclosure | release |
| with the master | listen to the film, or allow one live multimodal review | the sound gate |
| done 17 Dec ("Runpod balance has been added too.") | fund the RunPod account | the shot 4 retry ran; GPU rendering of the flagship clips stays inside the US$15 part, of which US$7.47 is counted |
| at release | upload by hand, or give the YouTube consent and a standing authorisation | publication |

Billing reconciliation, the usage reading and the older clarifications are backlog items and block nothing.
