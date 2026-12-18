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

## 4b. Dashboard for both agents, 2026-12-18T07:45Z (seventh pass; asked for by the owner, mandate J item 10; replaces 4a where they differ)

**Since this dashboard (2026-12-18T08:01Z):** contract v3 frozen (`34192c2d…`); music job running on a Colab L4 session (fifth counted attempt); nine 4K plates received and verified, review at that size running; shot 24 built and under independent finished-shot review; the other implementer's gate implementation (`d176d0a3`) under adversarial re-attack; composite and diagram roll-outs started. Details: `CONTINUATION.md` section 1, first bullet.

Sources: `CHECKPOINT.json`, `WORKSTREAMS.json`, `supervision/CODEX_FINDINGS.md`, pull requests 136 and 142, the Earth
title's `decisions.jsonl` (187 rows at 07:33Z), the provider ledger, `CONTINUATION.md` (the durable checkpoint) and, for the
shot board, the files named under it. Remote head before this pass `fe006a2c`; one commit is local (`dcb581ce`: the owner's
accelerated production mandate J recorded, shot 24's corner tag 'Today', draft contract v3 scene items, music job dispatch
started) and is pushed with the commit that carries this pass. Nothing below is an acceptance unless it says ACCEPTED, a
clip verdict is never film acceptance, and a test count is never an acceptance of footage.

| Workstream | Owner | Branch (head) | Now |
|---|---|---|---|
| WS-A1 Earth flagship | Claude | `claude/wonderful-bardeen-s9k90x` (`fe006a2c`, plus `dcb581ce` local) | the shot board below is the picture state. PL-7 (R02): COMPARABLE on all seven attributes at 1080 and at 4K, not re-made; finished shots 23 and 56 not built yet. PL-8 (R03): rendered route stopped; shot 24 is the owner-approved NASA photograph `iss071e067117`: rights row `nasa-iss071e067117` committed (`85278390`; the archive file, the www.nasa.gov file and the copy held are the same bytes; United States only, IN, GB, SG, PH, TH and worldwide social platforms open and on hold in the gate), corner tag 'Today' (draft amendment 7 revision 3), a first build exists in the composite worker's scratch (07:30Z), not stored, not reviewed. Composite review 5 filed: shots 18, 29, 31 FIT, accepted as clips by root; amendment 6 revision 4 ADOPTABLE WITH CHANGES (seven wording changes, with the composite worker for revision 5; not adopted); roll-out of the lane rules GO WITH CHANGES. Diagram lane: a batch of carried lows (V118 to V121, V99, 18-L6) in work. Moving clips: MV-1 at frame 180 of 370 at 07:39Z, MV-2 (238) and MV-3 (430) queued |
| WS-A2 shared state, skill, mirror | Claude | same | skill: the owner's standing rule on photographs in place of renders, reference comparison for photographs and two lessons committed (`3dfc5e62`, mirror identical); gate rules version 2 (`2f53f78d`) and the prove-freeze refusals (`f9560246`) have no independent review yet; draft contract v3 regenerated (scene es06 names the photograph; R-E7 has the corner-tag clause; `prove-check --contract 3` prints eight 'changed' lines: the seven of before and scene es06); an independent re-read of contract v3 is running (it writes nothing in the repository), freeze only if it says so and then with the owner's quotes. Music job `music-4285f52d`: dispatch started (the owner's computer attached again at 07:29Z): Colab attempt 1 at 07:29:55Z, attempt 2 at about 07:33:25Z (a request started by mistake at 07:31:12Z was stopped and is not counted); six attempts 3.5 minutes apart, then RunPod through the runpod-jobs workflow. Outcome: in progress, see `production/audiovisual/earth-stops/decisions.jsonl` for the outcome |
| WS-A3 release gate | Claude, then Codex | same | gate, its tests, `release-compliance.md` and the publishing boundary files passed to WS-F (Codex) at `2f53f78d` (commit `d2374021`); the mirror, `eav/cli.py` and the Earth rights records stay with the integration owner; Earth's read is HOLD, no FAIL |
| WS-A4 acceptance of literary deliveries | Claude | same | Codex's hand-back `e4b4de7c` re-reviewed: ACCEPT AFTER CHANGES, records only; record corrections LR2-01 to LR2-05 owed by Codex |
| WS-B1 The Selfish Giant | Codex | `codex/literary-v2-20261217` | hand-back re-reviewed (ACCEPT AFTER CHANGES, records only); contract draft unfrozen; no Version 2 media accepted |
| WS-B2 Thakurda pilot scene | Codex | same | scene f01s008 HELD (shot 4 high defect); no media accepted |
| WS-C reference fixes | Codex | integrated at 85a24186 | detector thresholds synthetic: VALIDATION PENDING |
| WS-D release infrastructure | Codex | integrated at 223ec184 | offline only; nothing activated |
| WS-E Earth support (second host) | Codex | `codex/earth-support-20261217` (`5868b9c2`; no new push since 05:27Z) | admitted for whole stills only. Requests on PR 136 comment 7833614430, NO ANSWER YET: package P5 (MV-3 whole on the second host, with this container's queue as the fallback), the R04 matched proof at 1080 first, delivery of the nine 3840 plates by the private transfer, the gate implementation for CRR-01 and CRR-02, the patch for `tests/test_release_origin.py`. Received so far: the PL-01 3840 candidate and the held R04 proof, NOT reviewed |
| WS-F compliance contract and evidence | Codex | `codex/release-compliance-20261218` (still `60181e06`, the commit already reviewed) | records reviewed: ACCEPT AFTER CHANGES, records only (2 P0, 9 P1, 9 P2, 5 P3; CRR-01 to CRR-25); owns the gate module and publishing boundary files since `d2374021`; implementation branch owed, then the principal re-attacks it |

**ACCEPTED (independently verified, in the stated scope):**

| Item | Scope and limit |
|---|---|
| Reference views R01, R05, R06 | comparable to their references; not re-made |
| Script v7.5 factual verification | PASS, 53 of 53 rows SUPPORTED (S43 independent read; S64 by Codex's primary-source receipt and root's arithmetic). Editorial approval, originality, ownership and legal release stay HOLD |
| Narration take (passage 7) by two recognisers and the meters | machine-verified; the validated panel model found no defect; feeling is NOT judged (a person must listen) |
| Composite clips 18, 29, 31 | FIT by the fifth independent review (`render/composite/evidence/review5-fix4-20261218.md`; clips in `composite-proofs-fix4`; picture only: not sound, not shot 53, not the phone, not the platform's re-encode, not plate fitness); accepted as clips by root. A clip verdict is not film acceptance |
| Diagram clips 10, 11, 12, 14, 17, 21, 33, 35, 39, 51, 62 | ACCEPT AS A CLIP by independent review (`review-fix2-clips-20261218.md`, `review-fix3-clips-20261218.md`); a clip verdict is not film acceptance |
| Sunrise plate PL-7 (R-ref-R02) | COMPARABLE on all seven attributes at 1080 and at 4K; records sound; a plate, not a finished shot; counts only when contract v3 is frozen; shot 56 push limit about 1.1x at 4K |
| Moving clip MV-1 motion | FIT on proof and on full-size frames 1 to 28; no High defect in MV-1, MV-2, MV-3 proofs |
| Second host as a source of whole stills | admitted; R01 rebuilt from root's reference and the 712 signed rows (RGB sha256 equal). Each still needs its own review |
| Frozen contract | v2 stays the frozen contract |

That is 14 clips accepted as clips (11 diagram, 3 composite), 128.4 s of the 535.6 s master (24 per cent of the running time). No film is accepted.

**MADE BUT NOT ACCEPTED:**

| Item | State |
|---|---|
| Shot 24 on the NASA photograph | owner-approved with six conditions (`OWNER_AMENDMENTS_20261218B.md` section I); rights row committed with evidence (United States only; the other five regions and worldwide social platforms open and on hold in the gate); `rights/disclosure.json` says shot 24 is a real photograph of today's Earth; the first build is in the composite worker's scratch only; R-ref-R03 stays BELOW until the finished shot is judged and contract v3 is frozen; the earlier proxy verdict (COMPARABLE on five attributes) does not count |
| Limb plate PL-8 (R03) | BELOW; rendered route STOPPED after rounds 10, 11 and 12 (`3b97bc04`); threshold not lowered |
| Diagram clips 6, 9, 20, 25, 30, 32, 60 | rebuilt in fix pass 1 (`diagram-clips-fix1`) after the roll-out reviews judged them BELOW (shots 6, 9, 30, 32, 60 each had a High); not re-reviewed since; shot 60 not rebuilt for timing v5 (cue shift under one frame); V82 (shot 9) never attempted |
| Composite shot 53 | spec only; the stale fix-pass-1 proof is on plate frame 355; waits for MV-1 frame 358 |
| PL-01 at 3840x2160 and the held R04 proof from the second host | received, NOT reviewed |
| Contract v3 | draft (untracked on purpose, not frozen); freeze waits for the finished shot 24 to be judged, amendment 7 (revision 3, draft), the re-read now running, then the owner's quotes of amendment sections D, F and G item 1 |
| Narration master v5, timing v5, captions v5, cue sheet v4 | built and machine-checked; no listen; captions need human review |
| Moving clips | MV-1 at 180 of 370 frames, none accepted as a clip |
| Plan amendments 5, 6 (revision 4), 7 (revision 3) | DRAFTS, not adopted; amendment 4 is adopted |
| Codex's literary hand-back `e4b4de7c` | re-reviewed: ACCEPT AFTER CHANGES, records only; not accepted as media |

### Shot board (reconciled 2026-12-18T07:45Z)

Built from the files, not from earlier summaries: the plan `direction-manifest-v4.md` (65 rows; amendment 4 adopted; 5, 6, 7
drafts), the diagram lane (`render/vector/shots/*.json`, README, `evidence/`), the composite lane (`render/composite/shots/*.json`,
README, `evidence/`), the Earth lane (`render/shots/`, README), every stored `media/*/.media.json` and `ffprobe` of the stored
clips, `decisions.jsonl` (the latest row that speaks of a shot wins), `timing/timing-v5.json` (durations) and the moving queue's
`queue.log`. The film is delivered at 1920x1080 (contract row R-F4: 1920x1080 or larger); every stored clip is 1920x1080 at 24 fps,
so it is at delivery size. A plate's 3840 size matters only for a push past 1.0 native (plan v4, `render/README.md` section '3840 needs').
No shot spec exists in any lane for a shot marked NOT STARTED. Shots 41, 52, 58 and 65 are cards: the diagram lane has the T9
template (its shot 20 uses it) and no spec for them. Template names are those of table 2 of the plan.

| Shot | Template; lane | Picture inputs and whether they exist (1080 = 1920x1080 film delivery size) | State | Blocks it now | s (frames) |
|---|---|---|---|---|---|
| 01 | T1 Plate + T2 Overlay; moving + overlay | MV-1 frames 1-251: 181 of 370 MV-1 frames exist at 07:41Z (1080; 1-48 stored); frames 182-251 missing | NOT STARTED (no overlay spec) | MV-1 frames 182-251 | 10.46 (251) |
| 02 | T1 Plate + T2 Overlay; moving + overlay | MV-1 frames 252-358: none exist | NOT STARTED (no overlay spec) | MV-1 frames 252-358 | 4.46 (107) |
| 03 | T1 Plate + T2 Overlay; composite | PL-2 = MV-1 frame 358 (not rendered; frame 355 of an older timing was made, stale, not stored) | NOT STARTED | MV-1 frame 358 | 9.21 (221) |
| 04 | T1 Plate + T2 Overlay; composite | PL-2 = MV-1 frame 358 (as shot 3) | NOT STARTED | MV-1 frame 358 | 9.08 (218) |
| 05 | T1 Plate + T2 Overlay; moving + overlay | MV-2 frames 1-103 (2560x1440 queued; none exist); crop <=1.25x (draft am. 7 item 7) | NOT STARTED (no overlay spec) | MV-2 not started in the queue; am. 7 draft | 4.29 (103) |
| 06 | T3 Vector; diagram | vector only; clip 1080 `diagram-clips-fix1` | REBUILT SINCE REVIEW (not re-reviewed); roll-out review BELOW (1 High V80, 3 Medium, 3 Low), `render/vector/evidence/review-look-rollout-B-20261217.md` | independent re-review | 10.75 (258) |
| 07 | T1 Plate + T2 Overlay; moving + overlay | MV-2 frames 1-226 (2560x1440; none exist) | NOT STARTED (no overlay spec) | MV-2 | 9.42 (226) |
| 08 | T1 Plate + T2 Overlay; composite | PL-3 1080 stored (fit at plate level, round 8b); 3840 none; 9.75 s drift | NOT STARTED | 3840 PL-3 (plan asks 3840) | 9.75 (234) |
| 09 | T3 Vector; diagram | vector only; clip 1080 `diagram-clips-fix1` | REBUILT SINCE REVIEW (not re-reviewed); roll-out review BELOW (1 High V81, 1 Medium); V82 never attempted | independent re-review; V82 | 7.71 (185) |
| 10 | T7 Comparison; diagram | vector only; clip 1080 `diagram-clips-fix3` | REVIEWED: ACCEPT AS A CLIP (`review-fix3-clips-20261218.md`) | none (lows only) | 9.75 (234) |
| 11 | T7 Comparison; diagram | vector only; clip 1080 `diagram-clips-fix2` | REVIEWED: ACCEPT AS A CLIP (`review-fix2-clips-20261218.md`) | none (lows only) | 6.54 (157) |
| 12 | T7 Comparison; diagram | vector only; clip 1080 `diagram-clips-fix2` | REVIEWED: ACCEPT AS A CLIP (`review-fix2-clips-20261218.md`) | none (lows only) | 6.92 (166) |
| 13 | T1 Plate + T2 Overlay; moving + overlay | MV-2 frames 39-180 (reuse; 2560x1440; none exist); crop <=1.25x (draft am. 7) | NOT STARTED (no overlay spec) | MV-2; am. 7 draft | 5.92 (142) |
| 14 | T3 Vector; diagram | vector only; clip 1080 `diagram-clips-fix2` | REVIEWED: ACCEPT AS A CLIP (`review-fix2-clips-20261218.md`) | none (lows only) | 11.79 (283) |
| 15 | T1 Plate + T2 Overlay; composite | PL-4 1080 stored (re-rendered 8g; not in the round 8b review); 3840 none; 7.04 s push | NOT STARTED | 3840 PL-4 | 7.04 (169) |
| 16 | T1 Plate + T5 Cross-section; composite | PL-4 1080 stored; 3840 none; T5 oblate inset part not built; 15.08 s drift | NOT STARTED | 3840 PL-4; inset part | 15.08 (362) |
| 17 | T5 Cross-section; diagram | vector only; clip 1080 `diagram-clips-fix3` | REVIEWED: ACCEPT AS A CLIP (`review-fix3-clips-20261218.md`) | none (carried: V99 Medium, V121 Low) | 11.58 (278) |
| 18 | T1 Plate + T5 Cross-section; composite | PL-5 1080 stored (the 8g plate); vector lane inset part; clip 1080 ProRes `composite-proofs-fix4` | REVIEWED: FIT (`render/composite/evidence/review5-fix4-20261218.md`; accepted as a clip by root) | none (18-L6 Low is the diagram lane's) | 12.00 (288) |
| 19 | T1 Plate + T5 Cross-section; composite | PL-5 1080 stored; 3840 none; inset part = shot 18's (exists); 11.62 s push | NOT STARTED | 3840 PL-5; shot 19 lag judged on its own (review 5) | 11.62 (279) |
| 20 | T9 Title card; diagram (T9 card) | vector only; clip 1080 `diagram-clips-fix1` | REBUILT SINCE REVIEW (not re-reviewed); roll-out review BELOW (2 Medium, 4 Low), `review-look-rollout-B-20261217.md` | independent re-review | 8.50 (204) |
| 21 | T6 Orbit; diagram | vector only (Earth inset); clip 1080 `diagram-clips-fix2` | REVIEWED: ACCEPT AS A CLIP (`review-fix2-clips-20261218.md`) | none (lows only) | 10.96 (263) |
| 22 | T6 Orbit; diagram | vector only | NOT STARTED (no spec; T6) | none | 12.58 (302) |
| 23 | T1 Plate + T8 Inset; composite | PL-7 1080 and 3840 both stored (`limb-round12`, `limb-round12-4k`); limb parts exist (`limbparts.py`) | NOT STARTED (no composite spec) | none technical; am. 7 draft; R02 judged on the finished shot | 3.12 (75) |
| 24 | T1 Plate + T8 Inset; composite (photograph) | NASA photograph ISS071-E-067117: source 8256x5504 stored (`shot24-photo-proof`), 1080 shot built; limb parts exist | PROOF CLIP BUILT (maker's scratch only, 07:30Z, not stored, not reviewed; spec uncommitted) | independent review; full-rate encode check; rights open outside the US | 3.67 (88) |
| 25 | T7 Comparison; diagram | vector only; clip 1080 `diagram-clips-fix1` | REBUILT SINCE REVIEW (not re-reviewed); roll-out review BELOW (2 Medium, 1 Low), `review-look-rollout-A-20261217.md` | independent re-review | 6.33 (152) |
| 26 | T1 Plate + T8 Inset; composite | PL-9 1080 stored (R06 passes); 3840 none; T8 inset part: limb parts exist for 23, 24, 56 only; 3.79 s | NOT STARTED | none for a 1080 build within native scale; 3840 for the plan's push | 3.79 (91) |
| 27 | T1 Plate + T8 Inset; composite | PL-10 1080 stored (R05 passes); 3840 none; T8 inset part not established; 1.71 s | NOT STARTED | none for a 1080 build within native scale | 1.71 (41) |
| 28 | T6 Orbit; diagram | vector only | NOT STARTED (no spec; T6) | none | 5.54 (133) |
| 29 | T1 Plate + T2 Overlay; composite | PL-9 then PL-10, 1080 stored; clip 1080 ProRes `composite-proofs-fix4` | REVIEWED: FIT (`review5-fix4-20261218.md`; accepted as a clip by root) | none (29-N5 is an amendment 6 adoption step) | 4.21 (101) |
| 30 | T7 Comparison; diagram | vector only; clip 1080 `diagram-clips-fix1` | REBUILT SINCE REVIEW (not re-reviewed); roll-out review BELOW (1 High V51, 4 Low), `review-look-rollout-A-20261217.md` | independent re-review | 15.88 (381) |
| 31 | T1 Plate + T2 Overlay; composite | PL-1 1080 stored (R01 passes); clip 1080 ProRes `composite-proofs-fix4` | REVIEWED: FIT (`review5-fix4-20261218.md`; accepted as a clip by root) | none (PL-1 3840 candidate from the second host received, not reviewed; the clip stays within native) | 3.08 (74) |
| 32 | T7 Comparison; diagram | vector only; clip 1080 `diagram-clips-fix1` | REBUILT SINCE REVIEW (not re-reviewed); roll-out review BELOW (1 High V52, 1 Medium, 1 Low), `review-look-rollout-A-20261217.md` | independent re-review | 6.92 (166) |
| 33 | T3 Vector; diagram | vector only; clip 1080 `diagram-clips-fix2` | REVIEWED: ACCEPT AS A CLIP (`review-fix2-clips-20261218.md`) | none (lows only) | 9.75 (234) |
| 34 | T1 Plate + T2 Overlay; composite | PL-11 1080 stored but not fit (R04 BELOW, frozen row, matched-view proof owed); 3840 none | NOT STARTED | R04; 3840 PL-11 | 6.50 (156) |
| 35 | T3 Vector; diagram | vector only; clip 1080 `diagram-clips-fix3` | REVIEWED: ACCEPT AS A CLIP (`review-fix3-clips-20261218.md`) | none (carried: V99 Medium, V118-V120 Low) | 8.67 (208) |
| 36 | T1 Plate + T2 Overlay; composite | PL-6 crop (PL-13 dropped, draft am. 6 reading 11) then PL-5; 1080 stored; 3840 none | NOT STARTED | 3840 PL-6 and PL-5 | 6.62 (159) |
| 37 | T1 Plate + T5 Cross-section; moving + overlay | MV-3 frames 70-209 (2560x1440; none exist); T5 cross-section inset part not built | NOT STARTED (no overlay spec) | MV-3; inset part | 5.83 (140) |
| 38 | T5 Cross-section; diagram | vector only | NOT STARTED (no spec; T5) | none | 5.46 (131) |
| 39 | T7 Comparison; diagram | vector only; clip 1080 `diagram-clips-fix2` | REVIEWED: ACCEPT AS A CLIP (`review-fix2-clips-20261218.md`; am. 4 met) | none (lows only) | 11.38 (273) |
| 40 | T1 Plate + T2 Overlay; composite | PL-6 crop (PL-13 dropped); 1080 stored; 3840 none; 5.92 s | NOT STARTED | 3840 PL-6 | 5.92 (142) |
| 41 | T9 Title card; card | vector only (T9) | NOT STARTED (no spec) | none | 12.29 (295) |
| 42 | T1 Plate + T2 Overlay; composite | PL-6 to PL-6 crops with a 1.0 s dissolve (draft am. 6 reading 11); 1080 stored; 3840 none | NOT STARTED | 3840 PL-6 | 6.08 (146) |
| 43 | T1 Plate + T6 Orbit; composite | PL-6 1080 stored; 3840 none; T6 inset part not built; 8.79 s | NOT STARTED | 3840 PL-6; inset part | 8.79 (211) |
| 44 | T6 Orbit; diagram | vector only | NOT STARTED (no spec; T6) | none | 8.17 (196) |
| 45 | T1 Plate + T6 Orbit; composite | PL-6 1080 stored; 3840 none; T6 inset part not built; 11.12 s push | NOT STARTED | 3840 PL-6; inset part | 11.12 (267) |
| 46 | T1 Plate + T6 Orbit; composite | PL-6 1080 stored; black border allows a pull; T6 inset part not built; 4.79 s | NOT STARTED | none for a 1080 build; inset part | 4.79 (115) |
| 47 | T6 Orbit; diagram | vector only | NOT STARTED (no spec; T6) | none | 6.50 (156) |
| 48 | T6 Orbit; diagram | vector only | NOT STARTED (no spec; T6) | none | 12.75 (306) |
| 49 | T1 Plate + T6 Orbit; composite | PL-12 1080 stored (planet 2.6 % of frame; not in the round 8b review); 3840 none; T6 inset part not built | NOT STARTED | 3840 PL-12; inset part | 9.75 (234) |
| 50 | T1 Plate + T6 Orbit; composite | PL-12 1080 stored; 3840 none; T6 inset part not built; 15.08 s hold | NOT STARTED | 3840 PL-12; inset part | 15.08 (362) |
| 51 | T7 Comparison; diagram | vector only; clip 1080 `diagram-clips-fix2` | REVIEWED: ACCEPT AS A CLIP (`review-fix2-clips-20261218.md`) | none (lows only) | 15.92 (382) |
| 52 | T9 Title card; card | vector only (T9) | NOT STARTED (no spec) | none | 9.92 (238) |
| 53 | T1 Plate + T2 Overlay; composite | PL-2 = MV-1 frame 358 (not rendered); 1080 spec; the fix-pass-1 proof in `composite-proofs-fix1` is on the stale frame 355 | SPEC ONLY (the stale proof was judged FIT AFTER FIXES in review 2; no current clip; clip UNJUDGED) | MV-1 frame 358 | 3.79 (91) |
| 54 | T1 Plate + T3 Vector; composite | PL-3 1080 stored; 3840 none; T3 vector part; 14.92 s push | NOT STARTED | 3840 PL-3 | 14.92 (358) |
| 55 | T5 Cross-section; diagram | vector only | NOT STARTED (no spec; T5) | none | 9.00 (216) |
| 56 | T1 Plate + T8 Inset; composite | PL-7 1080 and 3840 stored; limb parts exist; 6.62 s push (about 1.1x at 4K, reviewer's limit) | NOT STARTED (no composite spec) | none technical; am. 7 draft; R02 judged on the finished shot | 6.62 (159) |
| 57 | T1 Plate + T6 Orbit; composite | PL-6 1080 stored; 3840 none; T6 inset part not built; 3.42 s | NOT STARTED | none for a 1080 build; inset part | 3.42 (82) |
| 58 | T9 Title card; card | vector only (T9); 1.83 s | NOT STARTED (no spec) | none (does it read in 1.83 s: not known) | 1.83 (44) |
| 59 | T1 Plate + T2 Overlay; moving + overlay | MV-3 frames 1-69 (2560x1440; none exist) | NOT STARTED (no overlay spec) | MV-3 | 2.88 (69) |
| 60 | T4 Chart; diagram | vector only; clip 1080 `diagram-clips-fix1` (v4 cue times; under one frame off v5) | REBUILT SINCE REVIEW (not re-reviewed); roll-out review BELOW (1 High V53, 2 Medium, 1 Low), `review-look-rollout-A-20261217.md` | independent re-review; not rebuilt for v5 | 13.83 (332) |
| 61 | T1 Plate + T2 Overlay; moving + overlay | MV-3 frames 70-223 (2560x1440; none exist) | NOT STARTED (no overlay spec) | MV-3 | 6.42 (154) |
| 62 | T3 Vector; diagram | vector only; clip 1080 `diagram-clips-fix3` | REVIEWED: ACCEPT AS A CLIP (`review-fix3-clips-20261218.md`) | none (carried: V67 Low) | 5.83 (140) |
| 63 | T4 Chart; diagram | vector only | NOT STARTED (no spec; T4) | none | 9.92 (238) |
| 64 | T1 Plate + T2 Overlay; moving + overlay | MV-3 frames 224-419 (2560x1440; none exist; 1.33x headroom for the 1.08 crop) | NOT STARTED (no overlay spec) | MV-3 | 8.17 (196) |
| 65 | T9 Title card; card | vector only (T9 end card; 8.00 s) | NOT STARTED (no spec) | none to build; draft am. 5 adopts only after a phone-size view | 8.00 (192) |

**Counts per state (65 shots).**

| State | Shots | Which |
|---|---|---|
| REVIEWED: ACCEPT AS A CLIP | 11 | 10, 11, 12, 14, 17, 21, 33, 35, 39, 51, 62 (diagram) |
| REVIEWED: FIT | 3 | 18, 29, 31 (composite; accepted as clips by root on review 5) |
| REVIEWED: NOT FIT (standing) | 0 | the seven BELOW roll-out verdicts belong to clips since rebuilt (next row) |
| REBUILT SINCE REVIEW (not re-reviewed) | 7 | 6, 9, 20, 25, 30, 32, 60 (diagram, `diagram-clips-fix1`) |
| PROOF CLIP BUILT | 1 | 24 (maker's scratch only, 07:30Z; not stored, not reviewed) |
| SPEC ONLY | 1 | 53 |
| NOT STARTED (no shot spec in any lane) | 42 | 22, 28, 38, 44, 47, 48, 55, 63 (diagram); 41, 52, 58, 65 (cards); 23, 26, 27, 56, 46, 57, 3, 4, 8, 15, 16, 19, 34, 36, 40, 42, 43, 45, 49, 50, 54 (composite); 1, 2, 5, 7, 13, 37, 59, 61, 64 (moving + overlay) |

**Counts per lane.** Diagram 26 shots (11 accepted as clips, 7 rebuilt and not re-reviewed, 8 not started; shot 20 is a T9 card
built by this lane and counted here). Composite 26 (3 FIT, 1 proof clip, 1 spec only, 21 not started). Moving clip plus overlay 9
(all not started). Cards 4 (all not started). Together 65.

**Clip size.** 21 shots have a current clip, and every one is 1920x1080 at 24 fps, the film's delivery size (18 diagram, stored as
H.264 mp4; 3 composite, stored as ProRes 422 HQ mov); with shot 24's scratch build that is 22. None is at 3840 (the film is not
delivered at 3840; 3840 matters for plates pushed past native). The files record no clip of a shot at a size below 1920x1080;
the reduced-size items are plate and motion proofs (PL-8 at 960x540, the R04 close view at 480, MV proofs), not shots. 44 of 65
shots have no current clip (43 if shot 24's scratch build is counted). Running time covered: 14 accepted clips 128.4 s, the 7
rebuilt clips 69.9 s, so 198.3 s of 535.6 s (37 per cent) has a clip at all.

**Plate sizes that exist.** 1080: PL-1, 3, 4, 5, 6, 7, 8 (not used), 9, 10, 11, 12 (`plates-1080-round8g`; PL-7 also `limb-round12`).
3840: PL-7 only (`limb-round12-4k`, reviewed COMPARABLE); the PL-01 3840 candidate from the second host is received and not
reviewed. PL-2 (frame 358 of MV-1) does not exist; PL-13 is dropped (draft amendment 6 reading 11, root's ruling of 17 December).
Moving clips: MV-1 frames 1 to 181 exist at 1080 (1 to 48 stored in `moving-mv1-run1`); no MV-2 or MV-3 frame yet.

**Shots with no blocker that a lane could build today (18 not-started shots, plus re-reviews).**
- Diagram lane, vector only, no input needed: 22, 28, 38, 44, 47, 48, 55, 63 (8 shots).
- Cards, T9 template exists: 41, 52, 58, 65 (4; the end card 65 follows draft amendment 5, adopted only after a phone-size view; 58 is 1.83 s and it is not known whether it reads).
- Composite lane with plates that exist at film size: 23 and 56 (PL-7, 3840 stored; amendment 7 is a draft; R02 judged on the finished shots); 26, 27, 46, 57 (1080 plates within native scale: each is 5 s or shorter; the T8 and T6 inset parts for 26, 27, 46 and 57 are not built; PL-9 and PL-10 pass R06 and R05, PL-6 is fit provisionally under its ice credit).
- Review only, no build: the seven rebuilt diagram clips (6, 9, 20, 25, 30, 32, 60); shot 24's first build when it is stored; the carried lows batch (V118 to V121, V99, 18-L6) is in work.

**Shots waiting on an input (25), grouped.**
- MV-1 frames (181 of 370 at 07:41Z; 1080): 1 (needs frames up to 251), 2, 3 and 4 (PL-2 is frame 358), 53 (PL-2) = 5 shots, 37.0 s.
- MV-2 (none; 2560x1440, queued behind MV-1): 5, 7, 13 = 3 shots, 19.6 s; draft amendment 7 item 7 sets their crops.
- MV-3 (none; 2560x1440, queued behind MV-2): 37, 59, 61, 64 = 4 shots, 23.3 s; 37 also needs a T5 inset part.
- A 3840 plate from the second host or this container (PL-3: 8, 54; PL-4: 15, 16; PL-5: 19, 36; PL-6: 36, 40, 42, 43, 45; PL-12: 49, 50), 12 shots; 36 needs both PL-6 and PL-5. Inset parts for 16, 43, 45, 49, 50 are also unbuilt.
- R04 (and a 3840 PL-11): 34.
- Waiting on amendment adoption besides an input or alone (draft amendments): 5 and 13 (am. 7 item 7 crops), 23, 24, 56 (am. 7), 36, 40, 42 (am. 6 reading 11), 65 (am. 5). A draft amendment does not stop a proof build; it stops acceptance.
- Waiting on the music: none of the 65 clips; the mix and the master wait on it.

**Found while building the board (two tool gaps, not fixed here).** `production/audiovisual/earth-stops/assembly/plan.py` line 16 still reads
`timing-v4.json` (12,738 frames) while the narration, captions and lanes are on timing v5 (12,854 frames), so `assemble.py` would
refuse v5 clips until it is re-pointed. `assemble.py` accepts only H.264 mp4 clips (`bad.append(... not h264)`), and the three composite clips are ProRes
mov; they need an H.264 conversion step (or a ruling on a codec exception) before assembly. Both are small tooling items for the
assembly package (section 6 of `CONTINUATION.md` item 10).

**NOT STARTED:** 42 shot builds (the board); R04 passing evidence (R04 is BELOW; the matched close-view shot file is committed at `d1673e87`; a 1080 matched-view proof is asked of the second agent, PR 136 comment 7833614430, no answer yet); music stems (the job is dispatched: six Colab attempts first, RunPod only after the sixth unanswered one; outcome in progress, see `decisions.jsonl`); the mix; the master; assembly; the whole-film review; any The Selfish Giant or Thakurda Version 2 media accepted; the release decision.

Technical tests are not media acceptance: the lanes' suites pass (for example Earth 404 passed with 17 skipped at round 12, diagram 535, composite 179, the principal's runs) and say only that the code does what it was written to do.

Readiness: Earth, not ready (pictures: 21 of 65 shots have a current clip, 14 accepted as clips, 7 rebuilt and not re-reviewed, 44 without a clip; no film accepted; no music, mix or master); The Selfish Giant, not ready (hand-back not reviewed as media; contract not frozen); Thakurda, not ready (pilot scene held).

P0 blockers, Earth: (1) R02 comparable on the PL-7 plate but not yet judged on the finished shots 23 and 56 (not built); R03 BELOW until the finished shot 24 on the photograph is judged (first build exists in scratch, not reviewed) and contract v3 is frozen; (2) R04 BELOW (matched-view proof owed); (3) 44 shots without a current clip, 7 rebuilt and not re-reviewed, none accepted as a film; (4) moving clips rendering (MV-1 181 of 370); (5) music not made (job dispatched, outcome not known); (6) narration needs a person's listen; (7) release-gate rows on HOLD (music rights, editorial, originality, ownership and legal release of the script, the owner's label and voice-use confirmations, tool colour-data licence file, the photograph's use outside the United States); (8) compliance: records reviewed (ACCEPT AFTER CHANGES; ten of fifteen obligations map to gates that do not read them, CRR-01; routes around the gate open until Codex's implementation is pushed and re-attacked, CRR-02), and the gate rules version 2 not yet independently reviewed (nor the prove-freeze refusals of `f9560246`); (9) assembly tool gaps above.

Spend counted in the shared ledger this month (counted amounts against caps, not balances; no paid call since the sixth pass other than whatever the music job settles): Gemini US$1.21 of the US$10 hard limit (US$8 soft; US$2 kept for final-master reviews); managed GPU US$7.47 of US$15; Runway US$0 of US$50. The title stands at 8,715 of 11,700 narration credits. The music job reserves 4.85 Colab units of 60 and, on RunPod, up to US$2.97 by the code's worst-case rule. The session's own usage allowance is not observable from inside the session.

**Revised estimate (seventh pass; an estimate, not a commitment).** Measured, not assumed:
- Moving clips. `queue.log`: MV-1 frame 181 of 370 at 07:41Z. Seconds per 1080p frame: 87 over the last 10, 76 over the last 20, 72 over the last 40, 100 over the last 80, 116 on average since the restart at 02:27Z (frame 20; the container shares four cores with the lanes' builds and the music job's staging; load average about 6). Assume 70 to 120 s per 1080p frame and 1440p at 1.8 times (the earlier assumption, not measured at full size for MV-2 or MV-3): MV-1 189 frames left, 3.7 to 6.3 h; MV-2 (238), 8.3 to 14.3 h; MV-3 (430), 15.1 to 25.8 h; the three together 27 to 46 h from 07:42Z, that is between about 10:45Z on 19 December and about 06:00Z on 20 December. A quiet machine (50 s at 1080p, 90 s at 1440p) would need about 19 h (about 03:00Z on 19 December). The earlier figure '36 to 53 hours from 05:35Z' (end 17:35Z on 19 December to 10:35Z on 20 December) is replaced by this range; it is shorter because the last hours ran at 70 to 90 s a frame, not the 215 s average the earlier figure used. If the second host takes MV-3 whole (package P5, no answer yet) this container finishes MV-1 and MV-2 in 12 to 21 h, about 19:40Z on 18 December to 04:20Z on 19 December; the second host's speed is not established. The nine 3840 plates cost about 3.5 h of four quiet cores here, 3.5 to 7 h at today's load, if the second host does not deliver them.
- Lane pace on 17 and 18 December (from the commit history and `decisions.jsonl`): the diagram lane went from the first roll-out review (20:46Z on 17 December) to eleven clips accepted as clips (05:50Z and 07:01Z on 18 December) in about 10 h, through two fix passes and three reviews; seven of its 18 shots are still unreviewed after their one fix pass. The composite lane went from three proofs (22:23Z on 17 December) to three FIT clips (07:26Z on 18 December) in about 9 h, through four fix passes and five reviews. In all, 14 clips accepted as clips by 07:26Z on 18 December, none on 17 December: about one per hour once a lane's rules were settled, and about two build-review-fix cycles per shot. The 18 shots buildable today plus 7 re-reviews and shot 24's review are about 12 to 20 h of lane time with lanes in parallel (measured build wall time: composite 74 to 572 s a clip for 74 to 288 frames, diagram 705 to 2,188 s for 166 to 381 frames under load; reviews took about 1 to 2 h per batch, from the timestamps of the decisions rows); that is work for the rest of 18 December and the morning of 19 December, and it is not the critical path.
- Critical path: moving frames, then the overlay builds, review and one fix pass of the 12 moving-frame shots (the MV-3 shots 37, 59, 61, 64 last), 3 to 8 h after their frames exist. The 3840 plates and the 12 shots that wait on them can run in parallel if the second host delivers, else they take CPU from the queue.
- After the last clip: assembly (the two tool gaps above first), the mix (the music stems job; if Colab does not allocate in six attempts, RunPod takes a few hours), whole-film independent review with `--purpose release`, timestamped defects, corrections and a second review: 8 to 16 h.
- Candidate master (a rendered, assembled film that can be reviewed whole, not an accepted film): best case late on 19 December (everything on this container's quiet-machine pace, one fix pass per shot, the second host delivering MV-3 and the plates); central 20 December; worst case morning of 21 December (loaded pace, two fix passes, no second host). That agrees with the earlier planning figure of 20 to 21 December: the new evidence moves the early edge, by about half a day, and not the late edge. Publication, planned 22 to 24 December, depends on things render speed cannot move: a person's listen to the narration and the mix, the freeze of contract v3 on the owner's quotes and the independent judgement of the finished shots 23, 24 and 56 against R02 and R03, R04 (BELOW; no passing evidence yet), the HOLD rows of the release gate (music rights, script editorial, originality, ownership and legal release, the photograph's use outside the United States, the YouTube label), CRR-01 and CRR-02 closed by Codex's implementation and the principal's re-attack, the platform eligibility checks, and the owner's release decision. Things that could move the estimate: the second host's answer on P5 and the 3840 plates; the music job's Colab allocation; R04 not converging; a second fix cycle on the 12 moving-frame shots; a container restart (every process dies; the queue restarts from the PNGs that exist); the machine's load. 'Never manufacture completion or compromise quality to meet them' (owner, mandate J): no date here is a commitment. For The Selfish Giant and Thakurda there is no measured basis for a date.

Stale or conflicting records found at this read (seventh pass): the sixth pass's 'about 158 of 370 frames', 'eleven diagram clips accepted' (now 14 clips with the composite three), '48 of 65 shots without a clip' (now 44 without a current clip, by a count from the files), 'review 5 running' (filed), 'rights row in work' (committed), 'music job not dispatched' (dispatch started), and the ETA '36 to 53 hours from 05:35Z' (replaced above). The 17-of-65 figure of mandate J's baseline is not reproduced by the files: they give 21 current clips (14 accepted as clips). No overlapping ownership (`check_workstreams.py`: no problems) and no duplicated work found.

Owner decisions recorded (18 December: NASA photograph approved for shot 24 with six conditions; photographic alternatives standing rule; accelerated production mandate J at about 07:28Z, saved word for word in `OWNER_AMENDMENTS_20261218B.md` section J). Owner decisions needed now: none that blocks the work in hand. Practical items: the owner's computer is attached again (07:29Z) and runs the six Colab attempts of the music job; NASA's archive original of the shot 24 photograph was fetched and verified by root (07:26Z). Later, at the candidate master: the listen, the YouTube label, the voice-use and sound confirmations, the freeze words for contract v3, the release decision. Rule: `OWNER_AMENDMENTS_20261218.md` is bound by hash and is never edited again; a later owner message goes into a new file.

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
