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

## 4b. Dashboard for both agents, 2026-12-18T08:26Z (eighth pass; asked for by the owner, mandate J item 10 and section K; replaces 4a where they differ)

**Addendum, 11:07 UTC 18 December (newest; the 10:36 addendum and the reading below stand where this does not differ).** (a) Owner mandate O (model-independent studio, four phases) is recorded, reconciled against the plan (`RECONCILIATION_O_20261218.md`: 55 clauses, 2 not covered) and carried in the one task ledger: every package has a phase and eleven packages were added (M1 to M4, K1, K2, T1 to T3, G4, G5); the architecture is `stack/model-independence-spec.md`. Nothing of it is built and no cheaper route is qualified. Films first. (b) Moving clips. MV-1 (1920x1080, this container): frame 257 of 370; rate fell to about 290 s a frame while four workers share the four cores (106 to 122 s when alone), so the remaining 114 frames need about 3.6 to 9 hours. MV-3 (2560x1440, second host): frames 3 to 33 made by 10:58Z at 61 to 66 s a frame warm, about 8.5 GB free there by Codex's reading; frames provisional under the six admission conditions; reference frames 30 and 150 are rendered here and single-frame upload entries are issued; comparison on arrival. MV-2 (238 frames): transferred whole to the second host on Codex's acceptance; starts only after MV-3; this container renders no MV-2 film frame. (c) Diagrams: roll-out 2 filed as maker's state (14 clips stored; lane suite 689 passed on root's run; seven untagged clips declared by hash in the assembly's rulings); card 65 revision 2 (the 2012 composite's credit on the end card, row R-E8) in work; two independent reviews owed. (d) Composites: shots 23 and 56 revision 2 re-encode and shot 34 build in work; then one independent re-review of 23, 56 and 24 and the finished-shot review of 34. (e) Release gate: Codex's follow-up (PR 144) reviewed independently: merge after fixes, no P0; CR4-02 blocks the merge. The music run's model revision and weight hashes are bound from the run's own manifest; music rows stay HOLD for the other reasons. (f) Estimate unchanged and conditional: candidate master evening of 19 December to 20 December (UTC); publication needs the owner's release decision, a person's listen, the rights rows and the publication authorisation. No film is accepted.

**Addendum, 10:36 UTC 18 December (newer than the ninth reading below where they differ).** (a) Contract v4 is FROZEN (root, 10:29:19Z, frozen sha256 `d1501cb7acea…b021f3`; v2 and v3 untouched; `prove-check` clean on 3 and 4). It accepts no picture. Amendment 8 is the adopted plan of shot 34; the composite build is ordered next. (b) MV-3 on the second host: frame 430 arrived and was compared here; the stills rule is not met by one pixel of 3,686,400 and stays unchanged; an independent reviewer ruled ADMIT ON EQUIVALENCE for MV-3 only with six conditions, so the run continues and its frames stay provisional until two more frames (30 and 150, references rendering here) and a 24-frame temporal check pass. (c) The Colab single frame was never dispatched; its 1.6-unit reservation is released unused. (d) The composite's credit, the non-endorsement sentence and the package checker now agree with the release gate's own rules; the composite's rights row stays HOLD. (e) Mix 3, shots 23 and 56 revision 2 and the diagram batch are with their workers. Decision rows `contract_freeze`, `rights_record_fix`, `second_host_admission`.

**Addendum, ninth reading (2026-12-18T10:16Z; asked for by the owner in section M of `OWNER_AMENDMENTS_20261218B.md`; newer than every line below where they differ).** (a) **Storage, verified by root on the owner's computer (`df -k`, data volume):** 3.0 GiB free at 10:00Z, 2.96 GiB at 10:03:46Z, 2.93 GiB at 10:08:35Z, then, after Codex's owner-authorised cleanup, 7.62 GiB at 10:11:59Z and 8.14 GiB at 10:14:44Z (guard 6 GiB; restart figure 8 GiB). Root deleted nothing there. This container: 16 GB free at 10:12Z. (b) **Frame counts as they are:** MV-3 (430 frames, 2560x1440, the second host's, exclusive): 2 frames made, none since the declared pause of 08:53Z; NOT yet resumed at this reading (restart terms acknowledged by Codex, PR 136 comment 7837106464: `df` at 8 GiB or more immediately before the start, production-input frame 430 first, then the first missing frame, frames 1 and 2 kept). MV-1 (370 frames, 1920x1080, this container): 241 made at 10:15Z, queue never stopped. MV-2 (238 frames, 2560x1440, this container's queue behind MV-1): 0. (c) **Measured throughput:** this container, MV-1, from `queue.log`: frames 223 to 231 took 156 to 281 s each (load 10 to 12, three workers on four cores); frames 232 to 241 took 102 to 123 s each, mean 110 s (load about 7). The second host's only MV-3 measurement is still the cold frame of 08:41Z (58.87 s surface, 107.91 s atmosphere); its warm rate at 2560x1440 is NOT measured and is asked for with the restart. MV-2's rate here is not measured either (1.8 times the 1080 rate is an assumption). (d) **Colab:** the single-frame qualification of MV-3 (reservation row of 09:54Z, ceiling 1.6 units, no RunPod fallback) is NOT dispatched, because the owner allows it only 'If sufficient stable storage cannot be reclaimed' and storage was reclaimed; the reservation stays reserved and unused until MV-3 is admitted on the second host, then it is released. No full clip goes to Colab without the frame's independent admission and a second forecast with its own ceiling. (e) **Hand-offs:** nine upload entries (frame 430 and eight batches of 54 frames) issued to Codex's new certificate at 10:15Z (PR 136 comment 7837372902); the NASA conditions archive was received and verified at 09:54Z. (f) **Shot 34 and R04 (owner, sections M and N):** NASA's 2012 satellite composite is approved for shot 34 and R04 is judged by its named attributes at the film's own framing; movement only on real MV-3 footage; an attribute that cannot be judged is INSUFFICIENT EVIDENCE. Contract v4 revision 2 is drafted (maker's state; `prove-check` asks for the owner's quote on three changed items, as it should) and is with an independent reader; it is NOT frozen. The composite's rights row stays HOLD. R04 does not pass until MV-3 footage exists, so MV-3 is on the critical path twice. (g) **Since the eighth pass (see decisions.jsonl for each):** Codex's gate (PR 143) merged and the whole suite is green in CI on `160d784b`; rights rows moved to the merged schema (45 rows; every gate HOLD, none FAIL); finished shots 23 and 56 judged COMPARABLE for R-ref-R02 with Medium overlay defects, revision 2 in build; shot 24 revision 3 built and stored, re-review pending; mix 2 handed back in maker's state (loudness and margin rows met by meter; the strict word-error row not met on three of four recogniser runs, mostly number forms; one possible masked phrase at 178.8 s; nobody has listened). (h) **Revised estimate (planning figures, not promises):** MV-1's remaining 129 frames at 110 to 185 s end between about 14:10Z and 16:50Z on 18 December. MV-3 on the second host, if it restarts by about 10:30Z: 428 frames at 60 to 120 s (assumed until measured) end between about 17:40Z on 18 December and 00:50Z on 19 December. MV-2 in this container after MV-1 at an assumed 200 to 330 s a frame ends between about 03:25Z and 14:40Z on 19 December; if the second host's measured warm rate is 90 s or less, root offers it MV-2 whole after MV-3 (before this container's frame 1 of MV-2, never both), which would end MV-2 hours earlier and free this container's cores for the composite and diagram workers. After the last clip: overlays, review and one fix pass of the moving-frame shots, 3 to 8 h; then assembly, mix 3, the whole-film independent review, timestamped corrections and a second review, 8 to 16 h. Candidate master: between the evening of 19 December and 20 December (UTC), against the earlier 20 to 21 December; the composite and diagram roll-out of the shots that have no clip yet (the board below is of 08:26Z and is refreshed at the workers' next hand-backs) and the review rounds can move it later, and nothing is accepted to meet it. Publication window 22 to 24 December unchanged; it still needs the owner's release decision, a person's listen, the rights rows and the publication authorisation.

**Addendum after the eighth pass (2026-12-18T08:42Z; newer than every line below where they differ).** (a) Moving clips: the second host (the owner's machine, operated by Codex) is ASSIGNED MV-3 whole (430 frames) and then MV-2 whole (238 frames), admission pending; this container renders MV-1 only and no frame of those two (PR 136 comment 7835227819; decision row `moving_clip_ownership`; `WORKSTREAMS.json` WS-E). Basis: its one cold MV-3 frame took 58.87 s surface and 107.91 s atmosphere, and the atmosphere figure is a first-frame cost, so a warm frame there is about a minute; here a 1080 frame is at 240 to 290 s under the present load. Admission is the stills rule on MV-3 frame 430 (its PNG `3543af4a` against a reference being rendered here in scratch `moving/ref-mv3-f430/`); MV-2 leaves this queue only when admission passes; 90 minutes without a new frame count returns the clip in work to this container. (b) Two upload entries were issued to Codex as ciphertext (evidence archive v2 `11f84a5d`, 95,621,120 bytes, with the new matched R04 proof `2e288c3e` and the cloud map's provenance record; the frame-430 PNG); nothing has arrived yet (decision row `private_transfer`). (c) Shot 24 revision 2 (clip `35f79779`) PASSED its independent re-review: R-ref-R03 COMPARABLE on all seven attributes, every on-screen R-E7 clause PASS, the photograph equal on all 88 frames, S24-01 closed; three blind readers all read today's Earth (`render/composite/evidence/shot24-finished-review2-20261218.md`, `shot24-rev2-blind-readings-20261218.md`, record `render/evidence/attr-record-R-ref-R03-shot24-rev2-20261218.json`). Not accepted: revision 3 makes three Low fixes (globe glyph, heading brightness, label whole from frame 0; amendment 7 revision 6; ruling sent to the composite worker) and is reviewed once more; a person's watch with sound is still owed. So every 'shot 24 reviewed NOT FIT' line below describes revision 1. (d) The third adversarial review of Codex's gate (`supervision/compliance-review3-20261218.md`, PR 143 at `d176d0a3`) IS filed and dispositioned in `supervision/CODEX_FINDINGS.md` and PR 136 comment 7834871010: ACCEPT AFTER CHANGES, no P0, three P1 (CR3-01, CR3-02, CR3-03) block integration; Codex's newer head `4a697a45` does not yet carry them. Root re-runs probes Q04, P15 and P02 (scratch `compliance-review3/probes/`) on the fixing commit, then merges, syncs the mirror, runs the suite and fixes CR-01 and CRR-10. Codex's Earth-support head is `1bc49009`. (e) The assembly worker was told to declare every input clip's colour range and tag the master (the diagram clips are untagged, which is the cause of the black-level step at the cut 24 to 25).

**Eighth pass (2026-12-18T08:26Z), the owner's six parallel items of section K as the frame ('now' column).** (1) 4K hand-offs: nine 3840x2160 plates received and verified (`plates_4k_received`), independently reviewed at that size (`plates_4k_reviewed`): PL-5, PL-10, PL-12 fit to build on; PL-1, 3, 4, 6, 9 fit with limits; PL-11 NOT FIT. The R04 evidence archive (104 members) has an upload entry issued by root (`private_transfer`, comment 7834708970 at 08:18Z); nothing has arrived yet. (2) R03 and R04 acceptance: shot 24 built, stored and independently reviewed: R-ref-R03 COMPARABLE on all seven attributes for that clip, row R-E7 FAILS on one clause (S24-01, high); NOT accepted; revision 2 is in work. R04 is still BELOW; Codex's matched proof exists (one 1920x1080 render) and travels in the archive. (3) Motion and composite production: MV-1 208 of 370 frames at 08:15Z; the container's disk allowance filled at about 08:16Z to 08:21Z and a render run ended with an error at frame 209 (no finished frame lost); the queue restarted at 08:24:04Z as `mv-1:370 mv-2:238`. MV-3 is not in this container's queue and is offered whole to the second host on a condition (below). Composite worker: shot 24 revision 2, then 23, 56, 26, 27, 46, 57, then plate shots inside the plate limits. Diagram worker: shots 22, 28, 38, 44, 47, 48, 55, 63 and cards 41, 52, 58, 65, then the V99 layout of 17 and 35. (4) Music: job `music-4285f52d` DONE on Colab (L4, fifth counted attempt, 448 s, 21 stems, 42 files verified; 0.6 units settled against 4.85 reserved; session stopped; RunPod not used). The stems are generated material, not accepted music: a sound worker is building the first real mix (not handed back); nobody has listened. (5) CRR-01, CRR-02 and the release-origin test: pull request 143 (draft, head `3f435bae`, code `d176d0a3`) is under adversarial re-attack by an independent reviewer for root (not handed back); integration by root after the verdict. (6) Final contract freeze: DONE. Contract v3 is FROZEN (07:58:50Z, sha256 `34192c2d2a5b0ec7fc6842b90f77c7732277fcdcf6f28b0e38074fc182b2d96c`, row `contract_v3_frozen`, commit `16236f09`); contract v2 and v3 are both frozen files and are never edited; the freeze accepts no shot. Whole-film review and release preparation wait on a candidate master.

Sources: `CHECKPOINT.json`, `WORKSTREAMS.json`, `supervision/CODEX_FINDINGS.md`, pull requests 136 and 142, the Earth
title's `decisions.jsonl` (197 rows at 08:22Z), the provider ledger, `CONTINUATION.md` (the durable checkpoint) and, for the
shot board, the files named under it. Remote head at 08:24Z `8f5a9e8f`; one commit is local (`97083c64`: shot 24 finished-shot review filed, music job settled) and is pushed with the commit that carries this pass. Nothing below is an acceptance unless it says ACCEPTED, a
clip verdict is never film acceptance, and a test count is never an acceptance of footage.

| Workstream | Owner | Branch (head) | Now |
|---|---|---|---|
| WS-A1 Earth flagship | Claude | `claude/wonderful-bardeen-s9k90x` (remote `8f5a9e8f`, plus `97083c64` local) | the shot board below is the picture state. PL-7 (R02): COMPARABLE on all seven attributes at 1080 and at 4K, not re-made; finished shots 23 and 56 not built (23 has an uncommitted spec). Shot 24 on the NASA photograph: clip revision 1 built, stored (`media/composite-shot24-photo`) and independently reviewed: R-ref-R03 COMPARABLE on all seven attributes for that clip, row R-E7 FAILS (S24-01, high: a first-time viewer could take the real sunset for the stopped Earth's); NOT accepted; revision 2 under the redesign of draft amendment 7 revision 5 is with the composite worker; the labelled latitude inset moves to shot 26. PL-8 (R03): rendered route stopped. Composite review 5 filed: shots 18, 29, 31 FIT, accepted as clips by root; amendment 6 revision 4 ADOPTABLE WITH CHANGES (revision 5 with the composite worker; not adopted). Diagram lane: fix pass 4 rebuilt clips 17 and 35 (not re-reviewed); specs for 22, 28, 38, 44, 47, 48, 55, 63 and cards 41, 52, 58, 65 are in the worker's tree, uncommitted. Moving clips: MV-1 208 of 370 at 08:15Z, restarted at frame 209 at 08:24Z |
| WS-A2 shared state, skill, mirror | Claude | same | contract v3 FROZEN (`34192c2d…`, 07:58:50Z, `16236f09`; ten changed lines with the owner's words; R-E7 is new; the freeze accepts no shot). Skill: the photograph rule (`3dfc5e62`, mirror identical); gate rules version 2 (`2f53f78d`) and the prove-freeze refusals (`f9560246`) have no independent review yet. Music job `music-4285f52d` DONE and settled on Colab (0.6 units against 4.85 reserved; RunPod not used); the stems are intake-measured by the sound worker, not accepted, not heard. Disk: see `CONTINUATION.md` section 6 (check `df -h /` before a render or an assembly) |
| WS-A3 release gate | Claude, then Codex | same | gate, its tests, `release-compliance.md` and the publishing boundary files passed to WS-F (Codex) at `2f53f78d` (commit `d2374021`); the mirror, `eav/cli.py` and the Earth rights records stay with the integration owner; Earth's read is HOLD, no FAIL |
| WS-A4 acceptance of literary deliveries | Claude | same | Codex's hand-back `e4b4de7c` re-reviewed: ACCEPT AFTER CHANGES, records only; record corrections LR2-01 to LR2-05 owed by Codex |
| WS-B1 The Selfish Giant | Codex | `codex/literary-v2-20261217` | hand-back re-reviewed (ACCEPT AFTER CHANGES, records only); contract draft unfrozen; no Version 2 media accepted |
| WS-B2 Thakurda pilot scene | Codex | same | scene f01s008 HELD (shot 4 high defect); no media accepted |
| WS-C reference fixes | Codex | integrated at 85a24186 | detector thresholds synthetic: VALIDATION PENDING |
| WS-D release infrastructure | Codex | integrated at 223ec184 | offline only; nothing activated |
| WS-E Earth support (second host) | Codex | `codex/earth-support-20261217` (`c64bcd01`, pushed since 05:27Z) | CONNECTED AND WORKING (its comments of 07:56Z, 08:05Z and 08:22Z on PR 136; the earlier 'Codex disconnected / owner's computer signed off' line was true from 06:36Z to 07:29Z only and is retired). Admitted for whole stills only. Nine 3840 plates delivered, verified and reviewed (see above). R04 matched proof exists (one 1920x1080 render) and travels in the 104-member evidence archive: root's upload entry issued at 08:18Z, nothing has arrived. Package P5 (one whole moving clip on the second host) is CONDITIONAL and not admitted: MV-3 (430 frames, 2560x1440) if the measured warm time of its frame 2 on that host is under 200 s, else MV-2 (238 frames); nothing renders there until root has compared a two-frame proof by the stills rule (no pixel over 2 levels, mean under 0.01 level, no structure at 4x gain); the earlier split of MV-3 across hosts is withdrawn. Codex's own comment (08:22Z): no moving frame has been rendered there, and the input PNG byte pins differ from root's (to be dispositioned by decoded pixels) |
| WS-F compliance contract and evidence | Codex | `codex/release-compliance-20261218` (`3f435bae`, pull request 143, draft; code at `d176d0a3`) | gate implementation pushed. Under adversarial re-attack by an independent reviewer for root (its working file `supervision/compliance-review3-20261218.md` is in the tree, uncommitted; not handed back, no disposition yet); integration (mirror, `eav/cli.py`) by root after the verdict. Codex reports one further P1 fixed locally (a script row retaining a human, non-AI basis) and one portability test failing on its machine; CI on PR 143 shows one unrelated website test failure (its comment of 08:22Z; not verified here). CRR-01 and CRR-02 stay open until the re-attack passes |

**ACCEPTED (independently verified, in the stated scope):**

| Item | Scope and limit |
|---|---|
| Reference views R01, R05, R06 | comparable to their references; not re-made |
| Script v7.5 factual verification | PASS, 53 of 53 rows SUPPORTED (S43 independent read; S64 by Codex's primary-source receipt and root's arithmetic). Editorial approval, originality, ownership and legal release stay HOLD |
| Narration take (passage 7) by two recognisers and the meters | machine-verified; the validated panel model found no defect; feeling is NOT judged (a person must listen) |
| Composite clips 18, 29, 31 | FIT by the fifth independent review (`render/composite/evidence/review5-fix4-20261218.md`; clips in `composite-proofs-fix4`; picture only: not sound, not shot 53, not the phone, not the platform's re-encode, not plate fitness); accepted as clips by root. A clip verdict is not film acceptance |
| Diagram clips 10, 11, 12, 14, 21, 33, 39, 51, 62 | ACCEPT AS A CLIP by independent review (`review-fix2-clips-20261218.md`, `review-fix3-clips-20261218.md`); a clip verdict is not film acceptance. Clips 17 and 35 were accepted as clips on fix pass 3 and are now REBUILT SINCE REVIEW (fix pass 4, `media/diagram-clips-fix4`): they need a re-review before they count again |
| Sunrise plate PL-7 (R-ref-R02) | COMPARABLE on all seven attributes at 1080 and at 4K; records sound; a plate, not a finished shot; counts only when contract v3 is frozen; shot 56 push limit about 1.1x at 4K |
| Moving clip MV-1 motion | FIT on proof and on full-size frames 1 to 28; no High defect in MV-1, MV-2, MV-3 proofs |
| Second host as a source of whole stills | admitted; R01 rebuilt from root's reference and the 712 signed rows (RGB sha256 equal). Each still needs its own review. Nine 3840 plates received and independently reviewed at that size (plate level only; no shot built on them yet) |
| Frozen contracts | v2 (sha256 `1dd57bdd…4b9a`) and v3 (`34192c2d…d96c`, frozen 07:58:50Z; v3 governs the Earth flagship). Neither is ever edited |

That is 12 clips accepted as clips (9 diagram, 3 composite), 108.1 s of the 535.6 s master (20 per cent of the running time). No film is accepted.

**MADE BUT NOT ACCEPTED:**

| Item | State |
|---|---|
| Shot 24 on the NASA photograph | owner-approved with six conditions (`OWNER_AMENDMENTS_20261218B.md` section I); rights row committed with evidence (United States only; the other five regions and worldwide social platforms open and on hold in the gate). Clip revision 1 (sha256 `799cff36…eb7a`, 1920x1080, 88 frames) stored; independent finished-shot review (`render/composite/evidence/shot24-finished-review-20261218.md`): R-ref-R03 COMPARABLE on all seven attributes for that clip; R-E7 FAIL on one clause (S24-01, high). NOT accepted. Revision 2 (draft amendment 7 revision 5: the inset keeps its heading, a text-free latitude-band glyph, 'sets in the east' and the year clock; 'Today' and the caption from the first frame) is in work with the composite worker, then a re-review, a blind reading and later a person's watch with sound. The proxy verdict of round 13 does not count |
| Limb plate PL-8 (R03) | BELOW; rendered route STOPPED after rounds 10, 11 and 12 (`3b97bc04`); threshold not lowered |
| Diagram clips 6, 9, 17, 20, 25, 30, 32, 35, 60 | 6, 9, 20, 25, 30, 32, 60 rebuilt in fix pass 1 (`diagram-clips-fix1`) after the roll-out reviews judged them BELOW (shots 6, 9, 30, 32, 60 each had a High); not re-reviewed since; shot 60 not rebuilt for timing v5 (cue shift under one frame); V82 (shot 9) never attempted. 17 and 35 rebuilt in fix pass 4 (V118, V121 fixed; V120 was a wrong figure; V99 planet size stays open at Medium); both had been accepted as clips before the rebuild |
| Composite shot 53 | spec only; the stale fix-pass-1 proof is on plate frame 355; waits for MV-1 frame 358 |
| Nine 3840x2160 plates from the second host; the R04 matched proof | plates: received, verified, reviewed at plate level (`render/evidence/earth-plates-4k-review-20261218.md`); R04 proof: the record is read, the picture and its evidence archive have not arrived |
| Contract v3 | FROZEN (07:58:50Z, `34192c2d…`); R-ref-R02, R-ref-R03, R-ref-R04 and R-E7 are still open: no finished shot is accepted under it |
| Narration master v5, timing v5, captions v5, cue sheet v4 | built and machine-checked; no listen; captions need human review |
| Music stems (21, job `music-4285f52d`) | generated and collected (42 files verified); intake measurement report in the sound worker's tree (uncommitted); nobody has listened; rights rows not filled; no mix |
| Moving clips | MV-1 at 208 of 370 frames at 08:15Z (the run ended in an error at frame 209 when the disk allowance filled; restarted 08:24Z); MV-2 and MV-3 not started; none accepted as a clip |
| Plan amendments 5, 6 (revision 4), 7 (revision 5) | DRAFTS, not adopted; amendment 4 is adopted |
| Codex's literary hand-back `e4b4de7c` | re-reviewed: ACCEPT AFTER CHANGES, records only; not accepted as media |

### Shot board (reconciled 2026-12-18T08:26Z)

Built from the files, not from earlier summaries: the plan `direction-manifest-v4.md` (65 rows; amendment 4 adopted; 5, 6, 7
drafts), the diagram lane (`render/vector/shots/*.json`, README, `evidence/`), the composite lane (`render/composite/shots/*.json`,
README, `evidence/`), the Earth lane (`render/shots/`, README), every stored `media/*/.media.json` and `ffprobe` of the stored
clips, `decisions.jsonl` (the latest row that speaks of a shot wins), `timing/timing-v5.json` (durations) and the moving queue's
`queue.log`. The film is delivered at 1920x1080 (contract row R-F4: 1920x1080 or larger); every stored clip is 1920x1080 at 24 fps,
so it is at delivery size. A plate's 3840 size matters only for a push past 1.0 native (plan v4, `render/README.md` section '3840 needs').
No shot spec exists in any lane for a shot marked NOT STARTED. At 08:26Z fourteen shots have a spec and no clip (SPEC ONLY): 53 (committed) and thirteen uncommitted spec files in the workers' trees (composite 23; diagram 22, 28, 38, 44, 47, 48, 55, 63; cards 41, 52, 58, 65), written at 08:03Z to 08:16Z and not yet built or committed. Shots 41, 52, 58 and 65 are cards: the diagram lane has the T9
template (its shot 20 uses it). Template names are those of table 2 of the plan.

| Shot | Template; lane | Picture inputs and whether they exist (1080 = 1920x1080 film delivery size) | State | Blocks it now | s (frames) |
|---|---|---|---|---|---|
| 01 | T1 Plate + T2 Overlay; moving + overlay | MV-1 frames 1-251: 208 of 370 MV-1 frames exist at 08:15Z (1080; 1-48 stored); frames 209-251 missing (queue restarted at frame 209 at 08:24Z) | NOT STARTED (no overlay spec) | MV-1 frames 209-251 | 10.46 (251) |
| 02 | T1 Plate + T2 Overlay; moving + overlay | MV-1 frames 252-358: none exist | NOT STARTED (no overlay spec) | MV-1 frames 252-358 | 4.46 (107) |
| 03 | T1 Plate + T2 Overlay; composite | PL-2 = MV-1 frame 358 (not rendered; frame 355 of an older timing was made, stale, not stored) | NOT STARTED | MV-1 frame 358 | 9.21 (221) |
| 04 | T1 Plate + T2 Overlay; composite | PL-2 = MV-1 frame 358 (as shot 3) | NOT STARTED | MV-1 frame 358 | 9.08 (218) |
| 05 | T1 Plate + T2 Overlay; moving + overlay | MV-2 frames 1-103 (2560x1440; none exist; queued here behind MV-1, or whole on the second host if MV-3 is too slow there); crop <=1.25x (draft am. 7 item 7) | NOT STARTED (no overlay spec) | MV-2 not started in the queue; am. 7 draft | 4.29 (103) |
| 06 | T3 Vector; diagram | vector only; clip 1080 `diagram-clips-fix1` | REBUILT SINCE REVIEW (not re-reviewed); roll-out review BELOW (1 High V80, 3 Medium, 3 Low), `render/vector/evidence/review-look-rollout-B-20261217.md` | independent re-review | 10.75 (258) |
| 07 | T1 Plate + T2 Overlay; moving + overlay | MV-2 frames 1-226 (2560x1440; none exist; queued here behind MV-1, or whole on the second host if MV-3 is too slow there) | NOT STARTED (no overlay spec) | MV-2 | 9.42 (226) |
| 08 | T1 Plate + T2 Overlay; composite | PL-3 1080 stored (fit at plate level, round 8b); 3840 stored (`plates-4k-second-host-20261218`; FIT WITH LIMITS: land sharp to a 1920 window; open sea shows 8-bit bands, dither before any push past about 1.5x); 9.75 s drift | NOT STARTED | none on the input; composite lane capacity; dither first | 9.75 (234) |
| 09 | T3 Vector; diagram | vector only; clip 1080 `diagram-clips-fix1` | REBUILT SINCE REVIEW (not re-reviewed); roll-out review BELOW (1 High V81, 1 Medium); V82 never attempted | independent re-review; V82 | 7.71 (185) |
| 10 | T7 Comparison; diagram | vector only; clip 1080 `diagram-clips-fix3` | REVIEWED: ACCEPT AS A CLIP (`review-fix3-clips-20261218.md`) | none (lows only) | 9.75 (234) |
| 11 | T7 Comparison; diagram | vector only; clip 1080 `diagram-clips-fix2` | REVIEWED: ACCEPT AS A CLIP (`review-fix2-clips-20261218.md`) | none (lows only) | 6.54 (157) |
| 12 | T7 Comparison; diagram | vector only; clip 1080 `diagram-clips-fix2` | REVIEWED: ACCEPT AS A CLIP (`review-fix2-clips-20261218.md`) | none (lows only) | 6.92 (166) |
| 13 | T1 Plate + T2 Overlay; moving + overlay | MV-2 frames 39-180 (reuse; 2560x1440; none exist; queued here behind MV-1, or on the second host as shot 5); crop <=1.25x (draft am. 7) | NOT STARTED (no overlay spec) | MV-2; am. 7 draft | 5.92 (142) |
| 14 | T3 Vector; diagram | vector only; clip 1080 `diagram-clips-fix2` | REVIEWED: ACCEPT AS A CLIP (`review-fix2-clips-20261218.md`) | none (lows only) | 11.79 (283) |
| 15 | T1 Plate + T2 Overlay; composite | PL-4 1080 stored (re-rendered 8g; not in the round 8b review); 3840 stored (FIT WITH LIMITS, judged from scratch: faint vertical stripes in the Gulf of Guinea, dither first); 7.04 s push | NOT STARTED | none on the input; dither first | 7.04 (169) |
| 16 | T1 Plate + T5 Cross-section; composite | PL-4 1080 stored; 3840 stored (FIT WITH LIMITS as shot 15); T5 oblate inset part not built; 15.08 s drift | NOT STARTED | inset part; dither first | 15.08 (362) |
| 17 | T5 Cross-section; diagram | vector only; clip 1080 `diagram-clips-fix4` (278 frames; sha256 `1a8af909…ab44`) | REBUILT SINCE REVIEW (not re-reviewed): accepted as a clip on fix pass 3 (`review-fix3-clips-20261218.md`); fix pass 4 fixed V118 and V121 | independent re-review; V99 (planet size) open at Medium | 11.58 (278) |
| 18 | T1 Plate + T5 Cross-section; composite | PL-5 1080 stored (the 8g plate); vector lane inset part; clip 1080 ProRes `composite-proofs-fix4` | REVIEWED: FIT (`render/composite/evidence/review5-fix4-20261218.md`; accepted as a clip by root) | none (18-L6 Low is the diagram lane's) | 12.00 (288) |
| 19 | T1 Plate + T5 Cross-section; composite | PL-5 1080 stored; 3840 stored (FIT TO BUILD ON, under the 'night side lightened' credit; window to 1920); inset part = shot 18's (exists); 11.62 s push | NOT STARTED | shot 19 lag judged on its own (review 5); none on the input | 11.62 (279) |
| 20 | T9 Title card; diagram (T9 card) | vector only; clip 1080 `diagram-clips-fix1` | REBUILT SINCE REVIEW (not re-reviewed); roll-out review BELOW (2 Medium, 4 Low), `review-look-rollout-B-20261217.md` | independent re-review | 8.50 (204) |
| 21 | T6 Orbit; diagram | vector only (Earth inset); clip 1080 `diagram-clips-fix2` | REVIEWED: ACCEPT AS A CLIP (`review-fix2-clips-20261218.md`) | none (lows only) | 10.96 (263) |
| 22 | T6 Orbit; diagram | vector only | SPEC ONLY (uncommitted spec `render/vector/shots/shot-22.json`, 08:16Z; no clip; T6) | diagram worker: build, then independent review | 12.58 (302) |
| 23 | T1 Plate + T8 Inset; composite | PL-7 1080 and 3840 both stored (`limb-round12`, `limb-round12-4k`); limb parts exist (`limbparts.py`) | SPEC ONLY (uncommitted spec `render/composite/shots/shot-23.json`, 08:03Z; no clip) | composite worker (after shot 24 revision 2); am. 7 draft; R02 judged on the finished shot | 3.12 (75) |
| 24 | T1 Plate + T8 Inset; composite (photograph) | NASA photograph ISS071-E-067117: source 8256x5504 stored (`shot24-photo-proof`); clip revision 1 1920x1080 ProRes 88 frames sha256 `799cff36…eb7a` in `composite-shot24-photo` (with its 3840 still); limb parts exist | REVIEWED: NOT FIT (`render/composite/evidence/shot24-finished-review-20261218.md`): R-ref-R03 COMPARABLE on all seven attributes for revision 1; R-E7 FAIL on S24-01 (high); revision 2 in work with the composite worker (draft am. 7 revision 5) | S24-01; revision 2, then re-review, a blind reading and a person's watch with sound; rights open outside the US | 3.67 (88) |
| 25 | T7 Comparison; diagram | vector only; clip 1080 `diagram-clips-fix1` | REBUILT SINCE REVIEW (not re-reviewed); roll-out review BELOW (2 Medium, 1 Low), `review-look-rollout-A-20261217.md` | independent re-review | 6.33 (152) |
| 26 | T1 Plate + T8 Inset; composite | PL-9 1080 stored (R06 passes); 3840 stored (FIT WITH LIMITS: window at least 2560 px wide); T8 inset part: shot 24's labelled latitude inset moves here (draft am. 7 revision 5), the diagram lane's variant is in work (proof images `render/vector/evidence/lat-*`); 3.79 s | NOT STARTED | inset part (labelled latitude inset); draft am. 7 revision 5 | 3.79 (91) |
| 27 | T1 Plate + T8 Inset; composite | PL-10 1080 stored (R05 passes); 3840 stored (FIT TO BUILD ON, window to 1920); T8 inset part not established; 1.71 s | NOT STARTED | none for a 1080 build within native scale | 1.71 (41) |
| 28 | T6 Orbit; diagram | vector only | SPEC ONLY (uncommitted spec `render/vector/shots/shot-28.json`, 08:16Z; no clip; T6) | diagram worker: build, then independent review | 5.54 (133) |
| 29 | T1 Plate + T2 Overlay; composite | PL-9 then PL-10, 1080 stored; clip 1080 ProRes `composite-proofs-fix4` | REVIEWED: FIT (`review5-fix4-20261218.md`; accepted as a clip by root) | none (29-N5 is an amendment 6 adoption step) | 4.21 (101) |
| 30 | T7 Comparison; diagram | vector only; clip 1080 `diagram-clips-fix1` | REBUILT SINCE REVIEW (not re-reviewed); roll-out review BELOW (1 High V51, 4 Low), `review-look-rollout-A-20261217.md` | independent re-review | 15.88 (381) |
| 31 | T1 Plate + T2 Overlay; composite | PL-1 1080 stored (R01 passes); clip 1080 ProRes `composite-proofs-fix4` | REVIEWED: FIT (`review5-fix4-20261218.md`; accepted as a clip by root) | none (PL-1 3840 from the second host reviewed: FIT WITH LIMITS, window at least 2560 px where cloud fills it; the clip stays within native) | 3.08 (74) |
| 32 | T7 Comparison; diagram | vector only; clip 1080 `diagram-clips-fix1` | REBUILT SINCE REVIEW (not re-reviewed); roll-out review BELOW (1 High V52, 1 Medium, 1 Low), `review-look-rollout-A-20261217.md` | independent re-review | 6.92 (166) |
| 33 | T3 Vector; diagram | vector only; clip 1080 `diagram-clips-fix2` | REVIEWED: ACCEPT AS A CLIP (`review-fix2-clips-20261218.md`) | none (lows only) | 9.75 (234) |
| 34 | T1 Plate + T2 Overlay; composite | PL-11 1080 stored but not fit (R04 BELOW, frozen row, matched-view proof owed); 3840 stored and also NOT FIT (a full disc, not the oblique view; its Sun stands at 33.7 N, which no date allows) | NOT STARTED | R04 (matched close view); PL-11 re-render after that decision; shot 34 is not built on PL-11 | 6.50 (156) |
| 35 | T3 Vector; diagram | vector only; clip 1080 `diagram-clips-fix4` (208 frames; sha256 `c63313d0…4ebf`) | REBUILT SINCE REVIEW (not re-reviewed): accepted as a clip on fix pass 3 (`review-fix3-clips-20261218.md`); fix pass 4 fixed V118 and V121; V120 was a wrong figure in the note | independent re-review; V99 (planet size) open at Medium | 8.67 (208) |
| 36 | T1 Plate + T2 Overlay; composite | PL-6 crop (PL-13 dropped, draft am. 6 reading 11) then PL-5; 1080 stored; 3840 stored for both (PL-6 FIT WITH LIMITS: a window with the pole, the ice edge, Greenland or the Arctic islands at least 3200 px wide; PL-5 FIT) | NOT STARTED | PL-6 window limit; draft am. 6 reading 11 | 6.62 (159) |
| 37 | T1 Plate + T5 Cross-section; moving + overlay | MV-3 frames 70-209 (2560x1440; none exist; not in this container's queue since 08:24Z; offered whole to the second host on a condition, else it is queued here again); T5 cross-section inset part not built | NOT STARTED (no overlay spec) | MV-3; inset part | 5.83 (140) |
| 38 | T5 Cross-section; diagram | vector only | SPEC ONLY (uncommitted spec `render/vector/shots/shot-38.json`, 08:16Z; no clip; T5) | diagram worker: build, then independent review | 5.46 (131) |
| 39 | T7 Comparison; diagram | vector only; clip 1080 `diagram-clips-fix2` | REVIEWED: ACCEPT AS A CLIP (`review-fix2-clips-20261218.md`; am. 4 met) | none (lows only) | 11.38 (273) |
| 40 | T1 Plate + T2 Overlay; composite | PL-6 crop (PL-13 dropped); 1080 stored; 3840 stored (FIT WITH LIMITS, window at least 3200 px where ice shows); 5.92 s | NOT STARTED | PL-6 window limit; draft am. 6 reading 11 | 5.92 (142) |
| 41 | T9 Title card; card | vector only (T9) | SPEC ONLY (uncommitted card spec `render/vector/shots/shot-41.json`, 08:16Z; no clip) | diagram worker: build, then review | 12.29 (295) |
| 42 | T1 Plate + T2 Overlay; composite | PL-6 to PL-6 crops with a 1.0 s dissolve (draft am. 6 reading 11); 1080 stored; 3840 stored (FIT WITH LIMITS, window at least 3200 px where ice shows) | NOT STARTED | PL-6 window limit; draft am. 6 reading 11 | 6.08 (146) |
| 43 | T1 Plate + T6 Orbit; composite | PL-6 1080 stored; 3840 stored (FIT WITH LIMITS; a 2 px seam line near the pole at 3 levels, P4K-07); T6 inset part not built; 8.79 s | NOT STARTED | PL-6 window limit; inset part | 8.79 (211) |
| 44 | T6 Orbit; diagram | vector only | SPEC ONLY (uncommitted spec `render/vector/shots/shot-44.json`, 08:16Z; no clip; T6) | diagram worker: build, then independent review | 8.17 (196) |
| 45 | T1 Plate + T6 Orbit; composite | PL-6 1080 stored; 3840 stored (FIT WITH LIMITS, ice-edge steps grow with a push, P4K-02); T6 inset part not built; 11.12 s push | NOT STARTED | PL-6 window limit; inset part | 11.12 (267) |
| 46 | T1 Plate + T6 Orbit; composite | PL-6 1080 stored; black border allows a pull; T6 inset part not built; 4.79 s | NOT STARTED | none for a 1080 build; inset part | 4.79 (115) |
| 47 | T6 Orbit; diagram | vector only | SPEC ONLY (uncommitted spec `render/vector/shots/shot-47.json`, 08:16Z; no clip; T6) | diagram worker: build, then independent review | 6.50 (156) |
| 48 | T6 Orbit; diagram | vector only | SPEC ONLY (uncommitted spec `render/vector/shots/shot-48.json`, 08:16Z; no clip; T6) | diagram worker: build, then independent review | 12.75 (306) |
| 49 | T1 Plate + T6 Orbit; composite | PL-12 1080 stored (planet 2.6 % of frame; not in the round 8b review); 3840 stored (FIT TO BUILD ON, globe 24 per cent of the height, window to 1920); T6 inset part not built | NOT STARTED | inset part | 9.75 (234) |
| 50 | T1 Plate + T6 Orbit; composite | PL-12 1080 stored; 3840 stored (FIT TO BUILD ON); T6 inset part not built; 15.08 s hold | NOT STARTED | inset part | 15.08 (362) |
| 51 | T7 Comparison; diagram | vector only; clip 1080 `diagram-clips-fix2` | REVIEWED: ACCEPT AS A CLIP (`review-fix2-clips-20261218.md`) | none (lows only) | 15.92 (382) |
| 52 | T9 Title card; card | vector only (T9) | SPEC ONLY (uncommitted card spec `render/vector/shots/shot-52.json`, 08:16Z; no clip) | diagram worker: build, then review | 9.92 (238) |
| 53 | T1 Plate + T2 Overlay; composite | PL-2 = MV-1 frame 358 (not rendered); 1080 spec; the fix-pass-1 proof in `composite-proofs-fix1` is on the stale frame 355 | SPEC ONLY (the stale proof was judged FIT AFTER FIXES in review 2; no current clip; clip UNJUDGED) | MV-1 frame 358 | 3.79 (91) |
| 54 | T1 Plate + T3 Vector; composite | PL-3 1080 stored; 3840 stored (FIT WITH LIMITS as shot 8); T3 vector part not established; 14.92 s push | NOT STARTED | dither before a push past about 1.5x over sea; T3 vector part: not established | 14.92 (358) |
| 55 | T5 Cross-section; diagram | vector only | SPEC ONLY (uncommitted spec `render/vector/shots/shot-55.json`, 08:16Z; no clip; T5) | diagram worker: build, then independent review | 9.00 (216) |
| 56 | T1 Plate + T8 Inset; composite | PL-7 1080 and 3840 stored; limb parts exist; 6.62 s push (about 1.1x at 4K, reviewer's limit) | NOT STARTED (no composite spec) | none technical; am. 7 draft; R02 judged on the finished shot | 6.62 (159) |
| 57 | T1 Plate + T6 Orbit; composite | PL-6 1080 stored; 3840 none; T6 inset part not built; 3.42 s | NOT STARTED | none for a 1080 build; inset part | 3.42 (82) |
| 58 | T9 Title card; card | vector only (T9); 1.83 s | SPEC ONLY (uncommitted card spec `render/vector/shots/shot-58.json`, 08:16Z; no clip) | none (does it read in 1.83 s: not known) | 1.83 (44) |
| 59 | T1 Plate + T2 Overlay; moving + overlay | MV-3 frames 1-69 (2560x1440; none exist; not in this container's queue since 08:24Z; offered whole to the second host on a condition, else queued here again) | NOT STARTED (no overlay spec) | MV-3 | 2.88 (69) |
| 60 | T4 Chart; diagram | vector only; clip 1080 `diagram-clips-fix1` (v4 cue times; under one frame off v5) | REBUILT SINCE REVIEW (not re-reviewed); roll-out review BELOW (1 High V53, 2 Medium, 1 Low), `review-look-rollout-A-20261217.md` | independent re-review; not rebuilt for v5 | 13.83 (332) |
| 61 | T1 Plate + T2 Overlay; moving + overlay | MV-3 frames 70-223 (2560x1440; none exist; not in this container's queue since 08:24Z; offered whole to the second host on a condition, else queued here again) | NOT STARTED (no overlay spec) | MV-3 | 6.42 (154) |
| 62 | T3 Vector; diagram | vector only; clip 1080 `diagram-clips-fix3` | REVIEWED: ACCEPT AS A CLIP (`review-fix3-clips-20261218.md`) | none (carried: V67 Low) | 5.83 (140) |
| 63 | T4 Chart; diagram | vector only | SPEC ONLY (uncommitted spec `render/vector/shots/shot-63.json`, 08:16Z; no clip; T4) | diagram worker: build, then independent review | 9.92 (238) |
| 64 | T1 Plate + T2 Overlay; moving + overlay | MV-3 frames 224-419 (2560x1440; none exist; not in this container's queue since 08:24Z; offered whole to the second host on a condition, else queued here again; 1.33x headroom for the 1.08 crop) | NOT STARTED (no overlay spec) | MV-3 | 8.17 (196) |
| 65 | T9 Title card; card | vector only (T9 end card; 8.00 s) | SPEC ONLY (uncommitted card spec `render/vector/shots/shot-65.json`, 08:16Z; no clip) | none to build; draft am. 5 adopts only after a phone-size view | 8.00 (192) |

**Counts per state (65 shots, 08:26Z).**

| State | Shots | Which |
|---|---|---|
| REVIEWED: ACCEPT AS A CLIP | 9 | 10, 11, 12, 14, 21, 33, 39, 51, 62 (diagram) |
| REVIEWED: FIT | 3 | 18, 29, 31 (composite; accepted as clips by root on review 5) |
| REVIEWED: NOT FIT (standing) | 1 | 24 (clip revision 1; S24-01 high open; revision 2 in work) |
| REBUILT SINCE REVIEW (not re-reviewed) | 9 | 6, 9, 20, 25, 30, 32, 60 (diagram, `diagram-clips-fix1`); 17, 35 (diagram, `diagram-clips-fix4`, accepted as clips before the rebuild) |
| PROOF CLIP BUILT | 0 | none (shot 24's proof became a stored, reviewed clip) |
| SPEC ONLY | 14 | 53 (committed spec; waits for MV-1 frame 358); uncommitted specs in the workers' trees, no clip: 23 (composite); 22, 28, 38, 44, 47, 48, 55, 63 (diagram); 41, 52, 58, 65 (cards) |
| NOT STARTED (no shot spec in any lane) | 29 | 3, 4, 8, 15, 16, 19, 26, 27, 34, 36, 40, 42, 43, 45, 46, 49, 50, 54, 56, 57 (composite, 20); 1, 2, 5, 7, 13, 37, 59, 61, 64 (moving + overlay, 9) |

Total 9 + 3 + 1 + 9 + 0 + 14 + 29 = 65. Changes since the 07:45Z board: shots 17 and 35 moved from ACCEPT AS A CLIP to REBUILT SINCE REVIEW (decision row `diagram_fix_pass4`: the board of 07:45Z had not applied it); shot 24 moved from PROOF CLIP BUILT to REVIEWED: NOT FIT (`shot24_finished_review`); thirteen shots moved from NOT STARTED to SPEC ONLY (spec files in the workers' trees, uncommitted: they are not a build and not a review).

**Counts per lane.** Diagram 26 shots (9 accepted as clips, 9 rebuilt and not re-reviewed, 8 spec only; shot 20 is a T9 card built by this lane and counted here). Composite 26 (3 FIT, 1 NOT FIT, 2 spec only, 20 not started). Moving clip plus overlay 9 (all not started). Cards 4 (all spec only). Together 65.

**Clip size.** 21 shots have a current clip, and every one is 1920x1080 at 24 fps, the film's delivery size (18 diagram, stored as H.264 mp4; 3 composite, stored as ProRes 422 HQ mov); shot 24's revision 1 is a 22nd stored clip, also 1920x1080, and is being replaced by revision 2. None is at 3840 (the film is not delivered at 3840; 3840 matters for plates pushed past native). The files record no clip of a shot at a size below 1920x1080; the reduced-size items are plate and motion proofs (PL-8 at 960x540, the R04 close view at 480, MV proofs), not shots. 44 of 65 shots have no current clip (43 if shot 24's revision 1 is counted). Running time covered: 12 accepted clips 108.1 s, the 9 rebuilt clips 90.2 s, so 198.3 s of 535.6 s (37 per cent) has a clip at all (shot 24's 3.67 s not counted).

**Plate sizes that exist.** 1080: PL-1, 3, 4, 5, 6, 7, 8 (not used), 9, 10, 11, 12 (`plates-1080-round8g`; PL-7 also `limb-round12`). 3840: PL-7 (`limb-round12-4k`, COMPARABLE) and, from the second host, PL-1, 3, 4, 5, 6, 9, 10, 11, 12 (`plates-4k-second-host-20261218`, received 07:57Z and reviewed at plate level: PL-5, PL-10, PL-12 fit to build on; PL-1, 3, 4, 6, 9 fit with limits; PL-11 NOT FIT). The limits are binding on the composite lane as written (a window of at least 2560 px on PL-1 and PL-9 where cloud fills it; dither before any push past about 1.5x on PL-3 and PL-4; a window of at least 3200 px on PL-6 wherever the pole, the ice edge, Greenland or the Arctic islands show, else one re-render with the ice layer smoothed). PL-2 (frame 358 of MV-1) does not exist; PL-13 is dropped (draft amendment 6 reading 11). Moving clips: MV-1 frames 1 to 208 exist at 1080 (1 to 48 stored in `moving-mv1-run1`); no MV-2 or MV-3 frame yet.

**Shots with no blocker that a lane could build today.**
- Diagram lane, vector only, specs in its tree, builds in work: 22, 28, 38, 44, 47, 48, 55, 63 (8 shots).
- Cards, T9 template exists, specs in the tree, builds in work: 41, 52, 58, 65 (4; the end card 65 follows draft amendment 5, adopted only after a phone-size view; 58 is 1.83 s and it is not known whether it reads).
- Composite lane with plates that exist at film size: 23 (spec in the tree) and 56 (PL-7, 3840 stored; amendment 7 is a draft; R02 judged on the finished shots); 26, 27, 46, 57 (1080 plates within native scale; the T8 and T6 inset parts for 26, 27, 46 and 57 are not built, and shot 26 now receives shot 24's labelled latitude inset).
- Newly possible on the 3840 plates inside their limits (no longer waiting on the file): 8, 15, 19, 40, 42, 54 and 36 (PL-6 and PL-5; 36, 40, 42 also under draft amendment 6 reading 11); 16, 43, 45, 49, 50 also need an unbuilt inset part.
- Review only, no build: the nine rebuilt diagram clips (6, 9, 17, 20, 25, 30, 32, 35, 60); shot 24 revision 2 when it exists; the carried lows batch (V99, V121 and others).

**Shots waiting on an input (13), grouped.**
- MV-1 frames (208 of 370 at 08:15Z; 1080; restarted at frame 209 at 08:24Z): 1 (needs frames up to 251), 2, 3 and 4 (PL-2 is frame 358), 53 (PL-2) = 5 shots, 37.0 s.
- MV-2 (none; 2560x1440, queued behind MV-1 here unless the second host takes it whole): 5, 7, 13 = 3 shots, 19.6 s; draft amendment 7 item 7 sets their crops.
- MV-3 (none; 2560x1440; not in this container's queue; offered whole to the second host if its measured warm time for frame 2 is under 200 s, else it goes back into this queue): 37, 59, 61, 64 = 4 shots, 23.3 s; 37 also needs a T5 inset part.
- R04 (and a re-render of PL-11, which is NOT FIT): 34.
- Waiting on amendment adoption besides an input or alone (draft amendments): 5 and 13 (am. 7 item 7 crops), 23, 24, 56 (am. 7), 26 (am. 7 revision 5, the inset moves there), 36, 40, 42 (am. 6 reading 11), 65 (am. 5). A draft amendment does not stop a proof build; it stops acceptance.
- Waiting on the music: none of the 65 clips; the mix and the master wait on it.

**Found while building the board (two tool gaps; an assembly worker is on them, not handed back).** `production/audiovisual/earth-stops/assembly/plan.py` line 16 still reads `timing-v4.json` (12,738 frames) while the narration, captions and lanes are on timing v5 (12,854 frames), so `assemble.py` would refuse v5 clips until it is re-pointed. `assemble.py` accepts only H.264 mp4 clips (`bad.append(... not h264)`), and the three composite clips are ProRes mov; they need an H.264 conversion step (or a ruling on a codec exception) before assembly. Both are small tooling items for the assembly package (`CONTINUATION.md` section 10).

**NOT STARTED:** 29 shot builds with no spec, plus 14 specs without a clip (the board); R04 passing evidence (R04 is BELOW; the matched close-view shot file is committed at `d1673e87`; Codex's 1920x1080 matched proof exists and travels in its 104-member evidence archive, whose upload entry root issued at 08:18Z; nothing has arrived); the mix (the stems exist and are intake-measured, not heard); the master; assembly; the whole-film review; any The Selfish Giant or Thakurda Version 2 media accepted; the release decision.

Technical tests are not media acceptance: the lanes' suites pass (for example Earth 404 passed with 17 skipped at round 12, diagram 536, composite 194, the principal's or the makers' runs, as the decision rows say) and say only that the code does what it was written to do.

Readiness: Earth, not ready (pictures: 21 of 65 shots have a current clip, 12 accepted as clips, 9 rebuilt and not re-reviewed, 44 without a current clip; shot 24 reviewed and not fit; no film accepted; stems made but not heard, no mix or master); The Selfish Giant, not ready (hand-back not reviewed as media; contract not frozen); Thakurda, not ready (pilot scene held).

P0 blockers, Earth: (1) R02 comparable on the PL-7 plate but not yet judged on the finished shots 23 and 56 (not built); R03: shot 24 revision 1 is COMPARABLE on its attributes but fails R-E7 (S24-01), revision 2 in work; contract v3 is frozen, so the finished shots now count once they pass; (2) R04 BELOW (the matched proof is Codex's one render, not yet seen by the reviewer; the shot may need a redesign if the cloud map's provenance cannot be evidenced to a commercial-use standard); (3) 44 shots without a current clip, 9 rebuilt and not re-reviewed, none accepted as a film; (4) moving clips rendering (MV-1 208 of 370; MV-2 and MV-3 not started); (5) music: stems made, not heard, rights rows not filled, no mix; (6) narration needs a person's listen; (7) release-gate rows on HOLD (music rights, editorial, originality, ownership and legal release of the script, the owner's label and voice-use confirmations, tool colour-data licence file, the photograph's use outside the United States); (8) compliance: PR 143 under re-attack (CRR-01, CRR-02 open until it passes), the gate rules version 2 not yet independently reviewed (nor the prove-freeze refusals of `f9560246`); (9) assembly tool gaps above.

Spend counted in the shared ledger this month (counted amounts against caps, not balances; the last read is the 04:25Z one; no Gemini or RunPod call since): Gemini US$1.21 of the US$10 hard limit (US$8 soft; US$2 kept for final-master reviews); managed GPU US$7.47 of US$15 (RunPod not used for the music job); Runway US$0 of US$50. The title stands at 8,715 of 11,700 narration credits. The music job settled 0.6 Colab units against 4.85 reserved, of the title's 60. The session's own usage allowance is not observable from inside the session.

**Revised estimate (eighth pass; an estimate, not a commitment).** Measured, not assumed:
- Moving clips. `queue.log`: MV-1 frame 208 finished at 08:15:14Z; the run ended in an error at frame 209 at 08:18:56Z (the disk allowance was full from about 08:16Z to 08:21Z); the queue restarted at 08:24:04Z at frame 209, as `mv-1:370 mv-2:238`. Frames left here: MV-1 162, MV-2 238, MV-3 430 (MV-3 only if the second host does not take it). Seconds per 1080p frame measured here: median 93 over 207 frames of MV-1 (10th percentile 49, 90th 204), 53 to 77 for frames 202 to 205 and 187 to 194 for frames 206 to 208 (the disk incident); the earlier quiet-machine figure is about 50. Assume 70 to 120 s per 1080p frame, and 1440p at 1.8 times (the earlier assumption, not measured at full size for MV-2 or MV-3). MV-1: 3.2 to 5.4 h; MV-2: 8.3 to 14.3 h; MV-3: 15.1 to 25.8 h.
  - Assumption A, no second host: this container renders all three: 26.5 to 45.5 h from 08:24Z, that is about 10:55Z on 19 December to about 05:55Z on 20 December; a quiet machine (50 s at 1080p, 90 s at 1440p) about 19 h, about 03:20Z on 19 December.
  - Assumption B, the second host takes MV-3 whole (conditional on its measured warm time for frame 2 being under 200 s, then a two-frame proof compared by root; Codex has not answered with a time, so the start is assumed no earlier than about 10:30Z on 18 December): this container finishes MV-1 and MV-2 in 11.5 to 19.7 h, about 19:55Z on 18 December to about 04:05Z on 19 December; the host needs 430 times its frame time: 14.3 h at 120 s, 23.9 h at the 200 s limit, so the moving clips end between about 01:00Z on 19 December and about 10:30Z on 19 December. If the host's number is 200 s or more, it takes MV-2 instead and this container does MV-1 and MV-3 (18.2 to 31.2 h, about 02:40Z to 15:35Z on 19 December). The second host's speed at 1440p is NOT established (its earlier figures, 118 and 150 s, are for 1080p stills).
- Lane pace (unchanged from the seventh pass): the shots buildable now plus re-reviews are about 12 to 20 h of lane time with the lanes in parallel, from about 08:00Z, so to about 20:00Z on 18 December to 04:00Z on 19 December; two build-review-fix cycles per shot is the measured pattern. The lanes are not the critical path under assumption A and are co-critical under assumption B.
- After the last clip: overlay builds, review and one fix pass of the 12 moving-frame shots, 3 to 8 h after their frames exist (MV-3's shots last); then assembly (the two tool gaps first), the mix, whole-film independent review with `--purpose release`, timestamped defects, corrections and a second review: 8 to 16 h.
- Candidate master (a rendered, assembled film that can be reviewed whole, not an accepted film). Assumption A: about 22:00Z on 19 December at the earliest (10:55Z plus 3 plus 8 h), central about the middle of 20 December, worst case about 06:00Z on 21 December (05:55Z on 20 December plus 8 plus 16 h; two fix passes, loaded pace). Assumption B: not before about noon on 19 December (the moving clips could end by about 01:00Z, plus 3 plus 8 h; the lanes' work, reviews, the untested mix and the listen also gate, and a date earlier than that is not supported by the files) and, at the host's 200 s limit, about 10:30Z on 20 December. The disk incident cost this container about 30 minutes of rendering and moves neither edge by more than that. Publication, planned 22 to 24 December, depends on things render speed cannot move: a person's listen to the narration and the mix, the independent judgement of the finished shots 23, 24 and 56 against R02 and R03 and of R04 (BELOW; no passing evidence yet), the HOLD rows of the release gate (music rights, script editorial, originality, ownership and legal release, the photograph's use outside the United States, the YouTube label), CRR-01 and CRR-02 closed by Codex's implementation and the principal's re-attack, the platform eligibility checks, and the owner's release decision. Things that could move the estimate: the second host's answer; R04 not converging or its cloud map failing the rights standard; a second fix cycle on the moving-frame shots; another full disk or a container restart (every process dies; the queue restarts from the PNGs that exist); the machine's load. 'Never manufacture completion or compromise quality to meet them' (owner, mandate J): no date here is a commitment. For The Selfish Giant and Thakurda there is no measured basis for a date.

Stale or conflicting records found at this read (eighth pass): the 07:45Z board counted shots 17 and 35 as accepted as clips although fix pass 4 (`diagram_fix_pass4`, 07:57Z) had rebuilt them (now 12 accepted as clips, not 14); 'contract v3 is a draft' and 'music job running' lines (frozen 07:58:50Z; settled at 08:07Z); 'Codex disconnected / owner's computer signed off' (true 06:36Z to 07:29Z only); 'MV-3 split across hosts' and 'P4a withdrawn' (the split is withdrawn, P4a's withdrawal is reversed, package P5 is the conditional whole-clip offer); 'MV-1 at frame 181 of 370' (208 at 08:15Z); 'the 3840 plates are waiting on the second host' (received and reviewed). The brief for this pass said Codex's three comments were of 07:56Z to 08:06Z; the files give 07:56Z, 08:05Z and 08:22Z (comment 7834816683). The brief said the R04 upload entry was issued at 08:17Z; the decision row is stamped 08:19Z and the comment that carries it is 08:18:04Z. The 17-of-65 figure of mandate J's baseline is still not reproduced by the files. No overlapping ownership (`check_workstreams.py`: problems none) and no duplicated paid work found.

Owner decisions recorded (18 December: NASA photograph approved for shot 24 with six conditions; photographic alternatives standing rule; accelerated production mandate J at about 07:28Z, saved word for word in `OWNER_AMENDMENTS_20261218B.md` section J). Owner decisions needed now: none that blocks the work in hand. Practical items: the owner's computer is attached (since 07:29Z); the music job needed no owner action; NASA's archive original of the shot 24 photograph was fetched and verified by root (07:26Z). Later, at the candidate master: the listen, the YouTube label, the voice-use and sound confirmations, the release decision (contract v3's freeze is done). Rule: `OWNER_AMENDMENTS_20261218.md` is bound by hash and is never edited again; a later owner message goes into a new file.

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
