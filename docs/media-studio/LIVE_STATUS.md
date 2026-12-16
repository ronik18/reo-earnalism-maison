# Live status — 16 December 2026, 12:05 UTC

Package ids are those of `EXECUTION_PLAN.md`.

| State | Package | Note |
|---|---|---|
| Done | A0 discovery, register, checkpoints | committed |
| Validation pending | A1 close the audiovisual upgrade | gate recorded not satisfied, reports committed, release-step fix pushed, then shown on a GPU not to free the model (see A4); stronger step implemented, GPU check pending; CI on the later heads still queued |
| Partially verified | A2 traceability rows for the mandate | 514 rows added, 546 in all; parses; sampled, not checked line by line |
| Partially verified | A4 GPU validation | resume verified; placement measured on a 95 GiB card on 16 Dec (six plates, identical to the resumed run); the release check ran from a job built before the fix and failed, so the fix is still unconfirmed on a GPU: release2 ran 16 Dec 12:30 UTC: resume confirmed again, but the release step left 38.33 GiB on the card (second pass 77.46 GiB). A stronger step is implemented and unit-tested; its GPU check (job release3) is staged and waits for the owner to allow the runner's restart |
| Partially verified | B2, B3, C1 revenue model, evidence register, backlog and 90-day calendar | script reruns; backlog source links not opened; scores are judgement |
| Partially verified | D1 stack evidence: prices, licences, platform API rules | 105 rows, many from search excerpts; prices to be read first-hand before spend |
| Tested (offline) | S2 Gemini reviewer in the canonical CLI | `eav gemini-review`; 97 tests with a fake transport; every reservation holds the model's input ceiling; independently checked offline by the supervisor on `4a355e8b`; live reviewer BLOCKED (owner, 16 Dec: no additional paid calls) |
| Blocked | B1 channel baseline | no channel linked for analytics |
| Blocked | D2 benchmark | benchmark design review (D1). Runway balance read and receipt written (ledger open inside US$50); Gemini ready for `gemini-3.1-flash-lite` inside the ledger; no live review authorised (owner, 16 Dec: not now) |
| Blocked | E2 unattended GPU | Runpod key and funded balance (Runpod chosen 16 Dec; host allowed) |
| Blocked | F1 YouTube adapter | API consent |
| Blocked | G3 Thakurda Version 2, one scene | owner approval of reference sheets by name |
| Pending | A3, C2, D3, D4, E1, F2–F4, G1, G2, H1, I1, Z1 | see plan |
| Failed | — | placement job ran out of memory once on 16 Dec (cause fixed in code, fix not yet confirmed on a GPU) |

Nothing is deployed, scheduled, published or purchased. Thakurda Version 1: REJECTED, 41 reasons.
Running now: nothing in the background. Done on 16 Dec: provider spend ledger (S1, VERIFIED), Gemini smoke tests (four of four passed), rendering lane test shots (D4, TESTED), flagship script v5 (review-v4 fixes applied, checker passes; independent review of v5 not run, contract still draft), Gemini reviewer adapter (S2, TESTED offline, not exercised live), ledger fix for incomplete usage (C-018). Supervisor: Codex; findings and dispositions in `supervision/CODEX_FINDINGS.md`.

Owner actions: `PREREQUISITES.md`, ten items. Item 10 is answered: full films go on YouTube for all four pillars (AD-14). Runway and Gemini keys are stored and answer; Gemini passed its smoke tests; the Runpod key is the next to store.
