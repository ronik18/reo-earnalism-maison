# Live status — 16 December 2026, 17:00 UTC

Package ids are those of `EXECUTION_PLAN.md`.

| State | Package | Note |
|---|---|---|
| Done | A0 discovery, register, checkpoints | committed |
| Validation pending | A1 close the audiovisual upgrade | gate recorded not satisfied, reports committed, release-step fix pushed, then shown on a GPU not to free the model (see A4); stronger step implemented, GPU check pending; CI green on every head up to `3ed86119` (read first-hand 16:06 UTC); `cbbaa8d7` and `9fd21a57` green when read at 16:39 UTC; `e4f3ab52` and `72cb531a` still running at 16:50 UTC, not called green. A whole-suite run on this machine stopped with the disk full (4 failed, 3247 passed): a resource failure, not repeated and not a pass; the affected tests and the four focused files passed afterwards (`VALIDATION_EVIDENCE.md`) |
| Partially verified | A2 traceability rows for the mandate | 514 rows added, 546 in all; parses; sampled, not checked line by line |
| Partially verified | A4 GPU validation | resume verified; placement measured on a 95 GiB card on 16 Dec; the first release step failed on a GPU (38.33 GiB left, second pass 77.46 GiB). A stronger step is implemented and unit-tested; its GPU check (job release3) is being run by one runner on the owner's Mac, restarted with the owner's approval at 14:25 UTC and still waiting for a card (both card types refused in every round so far) |
| Partially verified | B2, B3, C1 revenue model, evidence register, backlog and 90-day calendar | script reruns; backlog source links not opened; scores are judgement |
| Partially verified | D1 stack evidence: prices, licences, platform API rules | 105 rows, many from search excerpts; prices to be read first-hand before spend |
| Tested (offline) | S2 Gemini reviewer in the canonical CLI | `eav gemini-review`; 97 tests with a fake transport; every reservation holds the model's input ceiling; checked offline by the supervisor; CI green on its commit `4a355e8b` (read first-hand 14:38 UTC); live reviewer BLOCKED (owner, 16 Dec: no additional paid calls); review quality unverified |
| Blocked | B1 channel baseline | no channel linked for analytics |
| Blocked | D2 benchmark | design corrected and machine-checked on 16 Dec without spend (version 2; `eav bench-plan check`: arithmetic ok, runnable no, 7 gate lines). Video durations read first-hand: comparisons at 6 s. Verdict input validation fixed after the supervisor's audit (C-031; 94 tests). Fixtures (16 Dec, no spend): 24 development records written and reviewed, 14 held-out records reviewed three times by a second model, sealed and stored outside the repository (the principal has not read them); `eav bench-plan fixtures-check`: no errors, 47 tests; the set is a draft, `freezable: no` (one reference waits on the owner's approval of the Thakurda sheets, the Bengali line is unread by a Bengali speaker). Not run. Still blocked by its freeze gates: image tiers and edit limits, five ledger ids, rubric wording, anonymiser and rating packet, terms, the owner's go-ahead for a first paid stage (not requested), Runpod key; Gemini arm off |
| Blocked | E2 unattended GPU | Runpod key and funded balance (Runpod chosen 16 Dec; host allowed) |
| Blocked | F1 YouTube adapter | API consent |
| Blocked | G3 Thakurda Version 2, one scene | owner approval of reference sheets by name |
| Tested (local CPU) | D4 render lane | real NASA Blue Marble map (hash pinned, kept out of git), north up, west-to-east spin, 144 frames at 720p on four CPUs; re-checked by the principal. Not accepted for a film: procedural clouds, no 1080p render, no publication clearance |
| Partially verified | C2 first briefs | two draft briefs (Chicxulub, Antikythera) with opened sources; 20 of 20 sampled quotations found again by the principal; not yet a basis for a script (Wikipedia-only central figures, class D figures not computed); three films of the quarter still without a brief |
| Done | A3 re-verification of the five reference-fix deficiencies | checked by evidence on 16 Dec; finding: none of the five is fully resolved (`A3-reference-fix-verification.md`); the open parts sit in A4 and G3 |
| Running | G1 flagship pre-production | script at draft version 6 after four independent reviews; sources read first-hand; direction manifest and acceptance contract are drafts, not frozen; waits on the owner's visual references. No shot produced |
| Pending | D3, E1, F2–F4, G2, H1, I1, Z1 | see plan |
| Failed | — | placement job ran out of memory once on 16 Dec (cause fixed in code, fix not yet confirmed on a GPU) |

Nothing is deployed, scheduled, published or purchased. Thakurda Version 1: REJECTED, 41 reasons.
Running now: the A4 release-check runner on the owner's Mac (read only, never restarted or duplicated); no worker. Done on 16 Dec: provider spend ledger (S1, VERIFIED), Gemini smoke tests (four of four passed), rendering lane test shots (D4, TESTED), flagship script v6 (primary source read first-hand; contract still draft), Gemini reviewer adapter (S2, TESTED offline, CI green, not exercised live), ledger fix for incomplete usage (C-018), benchmark design version 2 with its plan check (D2, not run). Supervisor: Codex; findings and dispositions in `supervision/CODEX_FINDINGS.md` (C-001 to C-030).

Owner actions: `PREREQUISITES.md`. Gemini provisioning is done and needs nothing more; a live review would need your own go-ahead and is not asked for. Still yours: the Runpod key, the YouTube API consent, the channel link for analytics, where the visual references are, and approval of the Thakurda reference sheets by name.
