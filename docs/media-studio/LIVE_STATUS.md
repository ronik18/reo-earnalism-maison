# Live status — 16 December 2026, 12:10 UTC

Package ids are those of `EXECUTION_PLAN.md`.

| State | Package | Note |
|---|---|---|
| Done | A0 discovery, register, checkpoints | committed |
| Validation pending | A1 close the audiovisual upgrade | gate recorded not satisfied, reports committed, release-step fix pushed; waiting for a green CI run on the fix |
| Partially verified | A2 traceability rows for the mandate | 514 rows added, 546 in all; parses; sampled, not checked line by line |
| Running | A4 GPU validation | resume verified; placement and release check wait for a large-memory Colab card (asking until 23:40 UTC) |
| Partially verified | B2, B3, C1 revenue model, evidence register, backlog and 90-day calendar | script reruns; backlog source links not opened; scores are judgement |
| Partially verified | D1 stack evidence: prices, licences, platform API rules | 105 rows, many from search excerpts; prices to be read first-hand before spend |
| Blocked | B1 channel baseline | no channel linked for analytics |
| Blocked | D2 benchmark | Gemini: sign-in verified (one `models.list`, HTTP 200, 16 Dec); generation waits for the owner's prepay approval and the provider ledger (S1) |
| Blocked | E2 unattended GPU | Runpod key and funded balance (Runpod chosen 16 Dec; host allowed) |
| Blocked | F1 YouTube adapter | API consent |
| Blocked | G3 Thakurda Version 2, one scene | owner approval of reference sheets by name |
| Pending | A3, C2, D3, D4, E1, F2–F4, G1, G2, H1, I1, Z1 | see plan |
| Failed | — | placement job ran out of memory once on 16 Dec (cause fixed in code, fix not yet confirmed on a GPU) |

Nothing is deployed, scheduled, published or purchased. Thakurda Version 1: REJECTED, 41 reasons.
Running now: S1 (provider spend ledger and readiness gates, supervisor finding C-003, P0), G1 (script v3 is written and checked by the principal; a narrow independent re-review is running), D4 (rendering lane). Supervisor: Codex; findings and dispositions in `supervision/CODEX_FINDINGS.md`.

Owner actions: `PREREQUISITES.md`, ten items. Item 10 is answered: full films go on YouTube for all four pillars (AD-14). Runway and Gemini keys are stored and answer; Gemini generation waits for your prepay decision; the Runpod key is the next to store.
