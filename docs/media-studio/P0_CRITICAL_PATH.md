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

## 4b. Dashboard for both agents, 2026-12-18T07:16Z (asked for by the owner; replaces 4a where they differ)

Sources: `CHECKPOINT.json`, `WORKSTREAMS.json`, `supervision/CODEX_FINDINGS.md`, pull requests 136 and 142, the Earth
title's `decisions.jsonl`, the provider ledger, `CONTINUATION.md` (the durable checkpoint). Remote head before this pass `cf536529`; two commits are local (`ad5899ed`, `bb49fe7b`) and are pushed with the commit that carries this pass.
Nothing below is an acceptance unless it says ACCEPTED, and a test count is never an acceptance of footage.

| Workstream | Owner | Branch (head) | Now |
|---|---|---|---|
| WS-A1 Earth flagship | Claude | `claude/wonderful-bardeen-s9k90x` (`cf536529`) | PL-7 (R02): COMPARABLE on all seven attributes at 1080 and at 4K, the qualifying plate (not re-made; finished shots 23 and 56 still to be judged); PL-8 (R03): BELOW, rendered route stopped after round 12; shot 24 on the NASA photograph approved by the owner (about 07:14Z, six conditions; rights row, build and skill rule in work; R03 stays BELOW until the finished shot is judged and contract v3 is frozen); composite fix pass 4 committed (`bb49fe7b`), review 5 running, amendment 6 revision 4 a draft; eleven diagram clips accepted as clips; moving clips rendering (MV-1 about 158 of 370 at 07:14Z, MV-2 and MV-3 queued) |
| WS-A2 shared state, skill, mirror | Claude | same | gate rules version 2 and the music and AI-origin rights fields committed (`2f53f78d`), no independent review of them yet; skill backlog finished (`f9560246`, pushed): prove-freeze refuses an all-zero budget or open holds and an attribute row must keep the standard procedure (353 tests passed in five files; closes LR-02 on the skill's side; no independent review yet); music stems job built, not dispatched (blocked on six Colab attempts; the owner's computer stopped answering at 04:52Z and signed off at 06:36Z, no machine attached); contract v3 stays a draft |
| WS-A3 release gate | Claude, then Codex | same | gate, its tests, `release-compliance.md` and the publishing boundary files passed to WS-F (Codex) at `2f53f78d` (commit `d2374021`); the mirror, `eav/cli.py` and the Earth rights records stay with the integration owner; Earth's read is HOLD, no FAIL |
| WS-A4 acceptance of literary deliveries | Claude | same | Codex's hand-back `e4b4de7c` re-reviewed: ACCEPT AFTER CHANGES, records only; record corrections LR2-01 to LR2-05 owed by Codex |
| WS-B1 The Selfish Giant | Codex | `codex/literary-v2-20261217` | hand-back re-reviewed (ACCEPT AFTER CHANGES, records only); contract draft unfrozen; no Version 2 media accepted |
| WS-B2 Thakurda pilot scene | Codex | same | scene f01s008 HELD (shot 4 high defect); no media accepted |
| WS-C reference fixes | Codex | integrated at 85a24186 | detector thresholds synthetic: VALIDATION PENDING |
| WS-D release infrastructure | Codex | integrated at 223ec184 | offline only; nothing activated |
| WS-E Earth support (second host) | Codex | `codex/earth-support-20261217` (`5868b9c2`; no new comment or push since 05:27Z) | admitted for whole stills; the second agent works on the owner's computer, signed off at 06:36Z, so its items wait: nine finished 4K stills (upload link expired; a new one on request), one 1920x1080 proof of the R04 matched close view (R04 BELOW), the patch for `tests/test_release_origin.py` (the only failing test in CI; PR 136 comment 7832046248), NASA's archive originals (comment 7832765334); PL-7 4K plate exists (made here); only PL-01 received |
| WS-F compliance contract and evidence | Codex | `codex/release-compliance-20261218` | records at `60181e06` independently reviewed: ACCEPT AFTER CHANGES, records only (2 P0, 9 P1, 9 P2, 5 P3; CRR-01 to CRR-25); owns the gate module and publishing boundary files since `d2374021`; implementation branch owed, then the principal re-attacks it |

**ACCEPTED (independently verified, in the stated scope):**

| Item | Scope and limit |
|---|---|
| Reference views R01, R05, R06 | comparable to their references; not re-made |
| Script v7.5 factual verification | PASS, 53 of 53 rows SUPPORTED (S43 independent read; S64 by Codex's primary-source receipt and root's arithmetic). Editorial approval, originality, ownership and legal release stay HOLD |
| Narration take (passage 7) by two recognisers and the meters | machine-verified; the validated panel model found no defect; feeling is NOT judged (a person must listen) |
| Composite shot 31 | FIT by the third and fourth independent reviews (picture only; not sound, not the phone, not the platform's re-encode). Rebuilt since in fix pass 4 (`bb49fe7b`) for the new clearance rule; the rebuilt clip is NOT re-reviewed (review 5 running) |
| Diagram clips 10, 11, 12, 14, 17, 21, 33, 35, 39, 51, 62 | ACCEPT AS A CLIP by independent review (`27ba818a` for 10, 17, 35, 62); a clip verdict is not film acceptance |
| Sunrise plate PL-7 (R-ref-R02) | COMPARABLE on all seven attributes at 1080 (`a5a3d11d`) and at 4K (`ad5899ed`); records sound; a plate, not a finished shot; counts only when contract v3 is frozen; shot 56 push limit about 1.1x at 4K |
| Moving clip MV-1 motion | FIT on proof and on full-size frames 1 to 28; no High defect in MV-1, MV-2, MV-3 proofs |
| Second host as a source of whole stills | admitted; R01 rebuilt from root's reference and the 712 signed rows (RGB sha256 equal). Each still needs its own review |
| Frozen contract | v2 stays the frozen contract |

**MADE BUT NOT ACCEPTED:**

| Item | State |
|---|---|
| Limb plate PL-8 (R03) and shot 24 | PL-8 BELOW; the rendered route is STOPPED after rounds 10, 11 and 12 (`3b97bc04`); the threshold is not lowered. Redesign APPROVED by the owner at about 07:14Z (`OWNER_AMENDMENTS_20261218B.md` section I; `47d8e535`): the real NASA photograph `iss071e067117` (ISS, 8 May 2024), 5120 px window reduced to 3840, crop and resampling only; the proxy verdict (COMPARABLE on all five attributes, two Medium notes: pale cool band, block churn in a low-rate clip) does NOT count. Six owner conditions: verified source, provenance, commercial-use and territory evidence with URL, hash and attribution in the rights ledger; the owner's caption on every frame; no misrepresentation as a stopped Earth (hypotheticals in the schematic inset); photograph unaltered beyond crop and resampling, no NASA endorsement; independent review of the finished shot against all R03 attributes, accuracy and the unchanged threshold; compression, continuity and licensing defects resolved. Amendment 7 revision 2 and the draft contract (R-ref-R03 re-framed, new mandatory row R-E7) are committed as drafts (`767138da`); not frozen. In work: rights row `nasa-iss071e067117` (the approval is not a rights clearance; usage outside the United States and commercial use HOLD until evidenced), the composite lane's shot 24 build with a full-rate encode, the skill's standing photograph rule. NASA's archive host is not reachable from here; the owner is asked to allow it, and the second agent was asked for the original |
| Composite shots 29, 31 and 18 | review 4 (`bc5a568e`): shot 31 fit; 18 and 29 fit after fixes; amendment 6 revision 3 not adoptable as it stood. Fix pass 4 (`bb49fe7b`; lane tests 179 passed): shot 18 dial and inset on one spin schedule, 'rock can flow' set by the composite lane, clearance from the visible atmosphere edge, credit record keyed to the render's sha256, inset labels and phone-size rule, lit-face test for 'night side'; shot 29 whole-line entrance; shot 31 nudged. Clips in `composite-proofs-fix4` (shot 18 288 frames, 29 101, 31 74); NOT reviewed, review 5 running; amendment 6 revision 4 DRAFT; shot 53's clip unjudged (waits for MV-1 frame 358) |
| Diagram shots (18) | eleven clips accepted as clips (10, 11, 12, 14, 17, 21, 33, 35, 39, 51, 62); fix pass 3 (`d9e5e36f`) fixed V105 (WGS 84 flattening, no factor label; frozen row R-B1 as written), clearances on 10, 35, 62, a new shot 18 inset proof; lane tests 535 passed; a clip verdict is not film acceptance; shot 60 not rebuilt for timing v5; V67, V93, V104, V82 not attempted; low 18-L6 to go with the next batch |
| PL-01 at 3840x2160 and the held R04 proof from the second host | received, NOT reviewed |
| Contract v3 | draft (untracked on purpose, not frozen); its freeze waits for the finished shot 24 to be judged, amendment 7 (revision 2, draft) and a short independent re-read, then the owner's quotes of amendment sections D, F and G item 1 |
| Narration master v5, timing v5, captions v5, cue sheet v4 | built and machine-checked; no listen; captions need human review |
| Moving clips | MV-1 about 158 of 370 frames at 07:14Z, none accepted as a clip |
| Plan amendment 6 | DRAFT (revision 3 not adoptable as it stood; revision 4 is a draft under review 5); amendments 5 and 7 are drafts |
| Codex's literary hand-back `e4b4de7c` | re-reviewed: ACCEPT AFTER CHANGES, records only; not accepted as media |

**NOT STARTED:** R04 passing evidence (R04 is BELOW; the matched close-view shot file is committed at `d1673e87`; a 1080 matched-view proof is asked of the second agent); music stems (the job `music-4285f52d` is BUILT
and not dispatched: six Colab attempts come first and the owner's computer, which runs them, stopped answering at 04:52Z; RunPod
only after the sixth answer); the mix; the master; assembly; the whole-film review; any The Selfish Giant or Thakurda Version 2
media accepted; the release decision.

Technical tests are not media acceptance: the lanes' suites pass (for example Earth 404 passed with 17 skipped at round
12, diagram 535, composite 179) and say only that the code does what it was written to do.

Readiness: Earth, not ready (pictures: 17 of 65 shots have clips, eleven diagram clips accepted as clips, none accepted as a film; no music, mix or master);
The Selfish Giant, not ready (hand-back not reviewed; contract not frozen); Thakurda, not ready (pilot scene held).

P0 blockers, Earth: (1) R02 comparable on the PL-7 plate but not yet judged on the finished shots 23 and 56, R03 below its reference (PL-8 BELOW, rendered route stopped; the shot 24 photograph redesign is approved and in build), (2) R04 BELOW (matched-view proof owed), (3) 48
shots without a finished clip and none accepted, (4) moving clips still rendering, (5) music not made (job built; waits on the
six Colab attempts), (6) narration needs a person's listen, (7) release-gate rows on HOLD (music rights, editorial, originality,
ownership and legal release of the script, the owner's label and voice-use confirmations, tool colour-data licence file), (8)
compliance: records reviewed (ACCEPT AFTER CHANGES; ten of fifteen obligations map to gates that do not read them, CRR-01; routes
around the gate open until Codex's implementation is pushed and re-attacked, CRR-02), and the gate rules version 2 not yet
independently reviewed (nor the prove-freeze refusals of `f9560246`).

Spend counted in the shared ledger this month (counted amounts against caps, not balances; unchanged this stretch): Gemini
US$1.21 of the US$10 hard limit (US$8 soft; US$2 kept for final-master reviews); managed GPU US$7.47 of US$15; Runway US$0 of
US$50. The title stands at 8,715 of 11,700 narration credits. The music job reserves 4.85 Colab units of 60 and, on RunPod, up
to US$2.97 by the code's worst-case rule. The session's own usage allowance is not observable from inside the session.

ETA, measured where it can be and not a promise: 933 moving frames remained at 05:35Z. Measured under load: 215 s a frame on
average since 02:30Z, 130 s over the last 40, 89 s over the last 20 (MV-1 had about 158 of 370 frames at 07:14Z). Estimate for the three clips about 36 to 53 hours (MV-1 7
to 10, MV-2 11 to 16, MV-3 19 to 28, taking 1440p as 1.8 times 1080p); about 50 s per 1080p frame and 90 s per 1440p frame
when the machine is quiet. A candidate master is not realistic before 20 to 21 December, mainly because of render time, and
also depends on the limb plates converging, the second host, the music and the owner's decisions. For The Selfish Giant and
Thakurda there is no measured basis for a date.

Stale or conflicting records found at this read (sixth pass: the fifth pass's statements on round 12, fix pass 3 and review 4 as running were replaced above): the 03:03Z version of this section (S43 hedge and script v7.5 listed as
open; S64 as undelivered), the S64 and S43 rows of `CONTINUATION.md` (corrected in its third pass), and the table rows of
`LIVE_STATUS.md` before 4b (history; marked). No overlapping ownership (`check_workstreams.py`: no problems) and no
duplicated work found.

Owner decisions recorded (18 December: NASA photograph approved for shot 24 with six conditions; photographic alternatives standing rule). Owner decisions needed now: none that blocks the work in hand. Practical items: the owner is asked to allow NASA's archive host (eol.jsc.nasa.gov) for the cloud session; the owner's computer, which runs the Colab
attempts, stopped answering at 04:52Z and signed off at 06:36Z; the music job and the second agent's items wait for it (it needs Claude open there, awake and online). Later, at the
candidate master: the listen, the YouTube label, the voice-use and sound confirmations, the freeze words for contract v3, the
release decision. Rule: `OWNER_AMENDMENTS_20261218.md` is bound by hash and is never edited again; a later owner message goes
into a new file.

## 4a. Dashboard for both agents, 2026-12-17T20:11Z (asked for by the owner; replaces the 17:06Z dashboard)

Written by the principal from the files named, the remote branch heads, the pull requests and the shared ledger.
Head at writing: `99160725` on the remote plus this push. A status here is what the evidence shows; nothing is
called accepted because a test passed.

**1. Who owns what, and what is happening now** (`WORKSTREAMS.json`; checker: 8 workstreams, no path overlap)

| Workstream | Writer | State now |
|---|---|---|
| WS-A1 Earth flagship (P0-01 to P0-13) | Claude | script v7.4 (owner's passage 8 wording); twelve takes machine-verified and heard by two validated models, hearing HOLD on feeling only; timing version 4 (master 8:50.75); plan amendment 4 drafted (shot 39 citation); Earth round 8 part one reviewed (bar not met: R05, R06 COMPARABLE; R01, R02 BELOW narrowly; R03, R04 BELOW; one high, R03's dull gradient); part two running since 19:21Z; diagram look passed its roll-out bar at proof v6 and the roll-out to the other diagram shots is running |
| WS-A2 shared state, skill, mirror | Claude | active; Gemini reviewer hardened (GQ-06, GQ-07) and Codex's 11 acceptance probes integrated; this push |
| WS-A3 release gate (PASS, HOLD or FAIL) | Claude | module built and reviewed by Codex; no title has a decision; the flagship's narration record reads HOLD |
| WS-A4 acceptance of the literary films | Claude | waiting: no media has been handed back for a verdict; one review of the Selfish Giant proof draft is queued |
| WS-B1 The Selfish Giant | Codex | draft PR 142 at `a0ae406b`: 60 of 62 historical still slots observed natively, 22 holds kept; contract draft unfrozen; a one-shot proof proposed (an estimate, not a job); no new media |
| WS-B2 Thakurda Version 2, scene f01s008 | Codex | HELD at shot 4 (same high defect after five rounds); no sixth paid retry |
| WS-C reference fixes, patch detection, reviewer acceptance tests | Codex | integrated (`85a24186`; test file at `447c7eb0`); detector thresholds synthetic: VALIDATION PENDING |
| WS-D release queue, record, analytics | Codex | integrated (`223ec184`, F1 lock fix `62de423a`); offline only, nothing activated |

**2. Done, independently verified, remaining**

- Done and independently checked: script wording through v7.3 (two independent factual reads; the owner's editorial
  approval of each wording); plan v4 with amendment 2; release gate (Codex review); WS-C and WS-D code (principal's
  review and re-probe); F1 offline core (four review rounds); narration verifier after VN-01; the Gemini reviewer
  (Codex re-ran 299 tests and its 11 adversarial probes at `99160725`; GQ-01 to GQ-07 closed); the diagram look
  (independent review of proof v6: roll-out bar met, no high defect).
- Done, maker's state only: script v7.4's one changed sentence (owner's wording; its independent factual read is
  queued); the twelve takes (recognisers 12 CLEAN, meters inside limits, both models find no defect in each take and
  in the joined narration; feeling and storytelling unjudged; passage 10's pace flagged for a listener); timing v4;
  plan amendment 4 (draft, not adopted); Earth round 8 part one; Selfish Giant contract (draft).
- First-film gates: P0-03 (wording) verified through v7.3, v7.4 sentence queued; P0-04 contract v2 frozen for
  v7.3, contract v3 for v7.4 not drafted. P0-02 has two open sentences (S43 paraphrase unverified; S64: Codex
  reports the primary report opened and the figure supported, to be confirmed by the independent reader).
  Everything from P0-05 on is open.
- Remaining for the flagship, in order: Earth stills to the bar (round 8 part two, then a fresh independent
  comparison); diagram roll-out hand-back and its independent review; re-timing of both lanes from timing v4;
  amendment 4 read, clearance second pass, asset and disclosure records; contract v3; moving clips (a faster route
  than the measured 220 CPU hours); music; mix; assembly and captions; independent whole-film review; a person's
  listening; gate decision; the owner's release decision.

**3. Production readiness of the three titles**

| Title | Script | Voice | Picture | Music, mix | Master | Release gate |
|---|---|---|---|---|---|---|
| Earth flagship | v7.4, wording approved; facts: the changed sentence and S43 await their independent read; originality, ownership, legal: HOLD | recorded, machine-checked, heard by two validated models (defects only): clean; feeling unjudged | Earth stills: 2 of 6 views pass after 8 reviewed rounds; diagram look proved on 3 shots, roll-out running, none reviewed; no moving clip | none | none | would HOLD today |
| The Selfish Giant V2 | public-domain text confirmed against Gutenberg | surviving components only | 60 of 62 historical stills observed, 22 held; no accepted shot | not assessed | none (old masters unrecoverable) | not applicable yet |
| Thakurda V2 | existing | existing V1 narration; a Bengali listener still needed | pilot scene held: 9 of 10 shots have a candidate without a high defect, shot 4 does not | not started | none (V1 REJECTED, 41 reasons) | not applicable yet |

**4. Open P0 defects and release blockers**

- Earth picture: R01 and R02 BELOW narrowly, R03 BELOW with one high defect (dull, soft twilight gradient; the
  reviewer names grade and Sun position as the route), R04 BELOW and not judgeable at its reference view without
  NASA's 8192 px cloud file, which NASA's host does not serve; how R04 is judged otherwise is the owner's decision.
- Narration: hearing HOLD on feeling and storytelling quality only (no model could tell a pitch-flattened control
  from the take); passage 10's pace is 15.9 per cent under the median (limit 15), inside the 110 to 190 words a
  minute range, flagged for the listener. It does not block the mix.
- S43 needs an independent SUPPORTED verdict or a rewording under the standing refinement authority if meaning is
  unchanged (passage 7 would be recorded again); the v7.4 sentence needs its factual read.
- Clearance record is for script v7.1 (five decisions, all HOLD); `rights/assets.json` and `rights/disclosure.json`
  unwritten. Contract v3 for v7.4 not drafted.
- No music, no moving clips, no assembly.
- Literary: Thakurda shot 4; Selfish Giant has no accepted shot and no frozen contract; the full-film remake does
  not fit the title's 60-unit cap (LC-03 open).
- Patch detector unvalidated on real patches (one severe real patch goes unflagged).

**5. Branches and what waits for integration**

- `claude/wonderful-bardeen-s9k90x` (draft PR 136 into main): everything of Claude's and every integrated Codex delivery.
- `codex/literary-v2-20261217` (draft PR 142 into the work branch, head `a0ae406b`): not integrated; waits for a
  frozen contract and reviewed media.
- `codex/reference-fixes-20261217`, `codex/release-automation-20261217`, `codex/f1-concurrency-20261217`,
  `codex/gemini-qa-acceptance-20261217` (`447c7eb0`): integrated; nothing pending on them.
- In the working tree, not committed: the two running workers' files (Earth lane and vector lane); committed by
  path after each hand-back and check.
- Not part of this programme: PR 140 (another session, one website test).

**6. Media acceptance against test completion**

- Media accepted: none. No shot, scene, narration, mix or master of any of the three titles is accepted.
- Tests: CI green on `fdde499d` (both jobs); `99160725` was still running when read at 20:08Z (`772f73c9` went out
  with one failing test, corrected in `99160725`). Locally at `99160725`: 299 reviewer, ledger, gate and skill-file
  tests, 50 voice, 29 timing; Codex re-ran the 299. These show the tools work; they say nothing about quality.

**7. Allowances** (figures of provider accounts are not written here; see the chat report)

- Narration: title at 8,537 of 11,700 credits; the account's usage was read at 20:11Z and covers the remainder.
- Managed GPU (RunPod part of the pilot envelope): US$7.47 counted of US$15, none reserved; bills not reconciled.
- Gemini: US$1.202212 counted for December (narration rounds r1 to r14, two claims calibrations, four smoke calls),
  of US$10 hard (US$8 soft; US$2 kept for release reviews); nothing open or unknown. Runway: unused.
- Colab: Selfish Giant edition 37.57 of 60 lifetime units counted.
- The session's own model allowance cannot be read from inside the session (`USAGE_BUDGET.json`).

**8. When each film could be ready, from the evidence**

- Earth flagship: no date is supported. Eight reviewed Earth rounds have brought two of six views to the bar; round
  8's review says R02 is one grading round away and R03 needs grade and Sun position, outcome not known; R04 has no
  source at its reference view. The diagram look took six rounds to pass on three shots; its roll-out is unreviewed.
  After both pictures pass, the remaining chain (re-timing, clips on a GPU, music, mix, assembly, whole-film review)
  is two to four working days. The listening is the owner's and can run in parallel.
- The Selfish Giant V2: unknown. The first measurable step is the one-shot proof (about 1.8 compute hours once its
  contract is frozen and references qualify). A full-film plan that fits the cap does not exist yet.
- Thakurda V2: unknown. One scene of the film is held on one shot; no route to a clean shot 4 is proven.

**9. Owner decisions needed now**

- None blocks today's work. Open and the owner's, in the order they will be needed: a listen to the narration for
  feeling and storytelling quality (`narration-preview-v4.mp3`, private store); how R04 is judged without NASA's
  8192 px cloud file (the PL-11 decision); the freeze words for contract v3 once it is drafted.
- At the release step, not today: ownership statement, voice licence confirmation, synthetic-content disclosure,
  the publication authorisation, the merge of PR 136.

**Duplicated work, stale records, conflicts found**

- Duplicated work: none. Codex made no paid call; the one ledger and the one reviewer stayed in this session.
- Conflicting ownership: none (`check_workstreams.py`: no problems). Codex's test file was imported unchanged.
- Stale and corrected in this push: `WORKSTREAMS.json` (WS-A1, WS-B1 status), `CHECKPOINT.json`,
  `narration-verification.json` (`overall_wpm` still carried the v3 value), this section. PR 142's description
  names its head correctly; the 17:06Z dashboard's head for it was four commits behind.
- Still stale and marked so: the P0 table in section 3 (rows P0-05, P0-08, P0-12) and the rows of `LIVE_STATUS.md`
  from 16 Dec; `TASK_LEDGER.json` package statuses are unchanged since 16 Dec and still correct at package level.
- Historical, not wrong: contracts v1 and v2 are frozen for scripts v7 and v7.3 and stay untouched.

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
