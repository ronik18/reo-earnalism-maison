# Validation evidence

Only what was actually run. A prepared notebook, a mock or a plan is never listed as a result.

| Date | What | Result | Where the evidence is |
|---|---|---|---|
| 16 Dec 2026 | Targeted tests, 17 files | 627 passed, 0 failed | pull request #136 text |
| 16 Dec 2026 | Full regression suite on `deae4fef` | FAILED: local 15 failed, 5,330 passed, 9 skipped; CI 18 failed, 5,320 passed. One cause (the new memory-release step), fixed in `26a0e2a9`; affected files then 429 passed. No clean full run on the fix yet (CI queued) | title regression gate `production/audiovisual/thakurda/prove/gates.jsonl`; pull request #136 |
| 16 Dec 2026 | Colab GPU, edit resume after an interrupt | VERIFIED: six pictures byte-identical to the uninterrupted run, 0 pixels outside the mask, 1.87 units | `skills/earnalism-audiovisual/references/colab-profiles.md` §7 |
| 16 Dec 2026 | Colab GPU, placement on the card | FAILED once (out of memory after a stopped run); re-queued | same file; title `decisions.jsonl` |
| 16 Dec 2026 | Stopped-run memory release | VALIDATED on CPU by test (5 tests); not yet run on a GPU | `software/tests/test_stopped_run_release.py` |
| 16 Dec 2026 | Thakurda acceptance, Version 1 | REJECTED, 41 reasons; contract v1 frozen and unchanged | `production/audiovisual/thakurda/prove/report-v1.md` |
| 16 Dec 2026 | Requirement traceability, tasks 1–12 | 29 rows, no problem | `production/audiovisual/thakurda/prove/traceability-20261216.json` |
| 16 Dec 2026 | Service checks for the media studio | see register | `docs/media-studio/PREREQUISITES.md` |
| 16 Dec 2026 | Runway key and balance | VERIFIED: organisation call HTTP 200, balance read and covers the pilot cap (figure not kept in the repository), 0 generations today. Nothing generated, nothing spent | `PREREQUISITES.md` row 16; `USAGE_BUDGET.json` |
| 16 Dec 2026 | Flagship research, pass 1 | PARTIALLY VERIFIED: 29 claims, 0 read at source (hosts were blocked), 6 not found; script v0 1,368 words; lane mix 55.2/23.1/21.7. Arithmetic for rotational energy rerun by script | `docs/media-studio/flagship/earth-stops/` |
| 16 Dec 2026 | Database job failure on superseded commit `1eabc756` | NOT THIS CHANGE: 4 statement timeouts on small inserts inside 90 s; twin job on the same commit passed; no website code changed | pull request #136 comment |
| 16 Dec 2026 | Full regression suite on the fix commit `26a0e2a9` (CI) | PASSED: 5,340 passed, 16 skipped, 0 failed, 27 min 58 s; database acceptance job passed twice | CI jobs 153308474809 and 153308421915; `production/audiovisual/thakurda/prove/gates.jsonl` (gate still not satisfied: GPU part) |
| 16 Dec 2026 | Runway prices | READ FIRST-HAND: US$0.01 per credit; e.g. gen4_turbo 5, gen4.5 12, veo3.1_fast 10 or 15 (audio), wan3 5 to 20 credits per second. Six values spot-checked against the live page by the principal. Not checked against the account billing page | `docs/media-studio/stack/runway-prices-firsthand.md` |
| 16 Dec 2026 | Five reference-fix deficiencies re-verified (mandate U3) | Four PARTIALLY VERIFIED, one TESTED; 196 tests in 9 files pass; none fully resolved. Two facts spot-checked by the principal | `docs/media-studio/A3-reference-fix-verification.md` |
| 16 Dec 2026 | Flagship research, pass 2 | PARTIALLY VERIFIED: 35 of 63 register rows read at source; script v1 has 43 of 70 factual sentences on opened rows and 27 unverified. NASA constants and the 1,674.4 km/h figure re-read by the principal. Not recordable yet | `docs/media-studio/flagship/earth-stops/sources.md`, `script-v1.md` |
| 16 Dec 2026 | Flagship script v2 | TESTED by its own checker (every cited row exists and is read at source; 0 unverified sentences; 1,484 words). Principal recomputed wind speeds by latitude, tide interval, geostationary radius and angular momentum: all agree. Independent review not finished; not accepted | `docs/media-studio/flagship/earth-stops/script-v2.md`, `check-script-v2.py` |
| 16 Dec 2026 | Flagship script v2, independent review (second model) | REVISE on facts and on story: 4 high, 12 medium, 15 low findings; every derived number recomputed correctly; about 30 quotations re-fetched and matched. Script v2 is not accepted | `docs/media-studio/flagship/earth-stops/review-v2.md` |
| 16 Dec 2026 | Gemini and Runpod access from this runtime | NOT VERIFIED: no key for either is stored here; Gemini answers 403 and Runpod returns no account without one. No authenticated call, no smoke test, nothing spent | `PREREQUISITES.md` rows 28 and 31; `supervision/CODEX_FINDINGS.md` |
