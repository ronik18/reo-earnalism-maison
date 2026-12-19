# Thakurda: final acceptance report (PROVE, 16 Dec 2026)

Title root `production/audiovisual/thakurda`. Contract v1, sha256 `b484b28f62fa…`, frozen before any correction.
Nothing was published, scheduled or uploaded. No threshold was lowered at any point.

## 1. What was produced

No new film. The master delivered on 14 Dec 2026 (28 min 28 s, 1080p) was registered as **Version 1, the immutable
baseline**, and judged under the contract. No Version 2 exists.

## 2. The contract

34 requirements (22 mandatory), 9 rejection criteria, 7 gates, a 10-dimension scorecard with a threshold of 90, and
a budget of 60 Colab units, no Modal, no hosted credits, 96 hours. Two approved spoken corrections are a closed
list in the contract.

## 3. Version 1 baseline

sha256 `8df59ffc…`, 1707.65 s. It predates the contract and is recorded as such.

## 4. Independent review, and what was not inspected

Three reviewers who took no part in making the film. **They saw sampled frames only**: one frame every 4 to 8
seconds, and 48 seconds of motion out of 1,708. **Nobody listened to the film and nobody watched it play through.**
The loudness, format and caption figures are machine measurements. No human viewer has reviewed it under the contract.

## 5. Test results

PASS 6, FAIL 14, NOT TESTED 23 of 43 requirements and rejection criteria. The full table, in the form
`TEST ID | REQUIREMENT | EXPECTED RESULT | ACTUAL RESULT | EVIDENCE | PASS/FAIL/NOT TESTED`, is in
`prove/report-v1.md` (48 rows, negative tests included).

- **Pass:** exact text of the captions (and it fails with one letter removed), loudness and true peak, sidecar files, caption readability, delivery format.
- **Fail:** anatomy, stray lettering, style, pictures against words, period objects, character and place consistency, motion, speech over music (9.2 dB against 10), the opening, the turn.
- **Not tested:** among others, caption cue offsets on this cut and the narration audio against the text. Both were first recorded as PASS without support and were corrected to NOT TESTED after review.

## 6. Defect ledger

137 defects, each with a timestamp and a root cause (`prove/defects.jsonl`, `prove/root-cause-v1.md`): 23 critical,
73 high, 35 medium and 5 low open; one high closed as a duplicate. Every one of the 28 scenes has a critical or
high defect. The main root causes: shots were generated without frozen character references; no period check; no
frame-level review before delivery.

## 7. Permanent fixes made in the skill

Listed with their tests in the traceability matrix. The ones this run caused directly: the verdict above the score;
the source comparison before a manuscript change; the reachable freeze bar with the owner's sign-off; fail-closed
check line and freeze; the stopped-run memory release; the hardened protocol.

## 8. Revalidation on unseen input

**FAILED.** A science explainer ("What would happen if Earth stopped rotating?") taken cold stopped at stage 1 of 9:
the pipeline has no draft route for an original script and no claim was verified from an opened page. 22 friction
points recorded; two fixed. One success on one title would not have validated the pipeline; this shows it does not
yet generalise.

## 9. Iterations and budget

One version registered. Colab units settled today on validation jobs: 2.90. Version 1's own spend was not recorded
under the contract, and the verdict says so.

## 10. Publication package

Not prepared. The film is rejected.

## 11. Post-publication experiment

Not started. Five draft hypotheses with windows at 24 hours, 72 hours, 7, 28 and 90 days are in
`prove/measure-hypotheses-draft-20261216.json`. Nothing is published, so there is no data.

## 12 to 15. Status of each enhancement

`prove/traceability-20261216.json`, 29 rows, validated. Summary:

| Status | Rows |
|---|---|
| VERIFIED IN REAL PRODUCTION | heal gate; exact-text check; verdict above the score; source comparison |
| VERIFIED THROUGH SEPARATE TESTING | viewer coverage; resume code; audit fixes; yield report; command-line fixes; sign-off; stopped-run release; protocol review |
| PARTIALLY VERIFIED | pixel preservation; bf16-only fixes; check line; learning loop; GPU resume and speed; Colab layer; improvement loop; PROVE as a whole |
| IMPLEMENTED — VALIDATION PENDING | mask preview; freeze; audience evidence; adaptive routing; revenue model; sheet gate |
| FAILED | unseen-input run |
| NOT EXERCISED | MEASURE |
| BLOCKED | Version 2 |

## 16. Blockers

- The owner's sign-off, by name, of the proposed reference sheets (`review/freeze-proposal-20261216.md`, 18 picks). Two subjects have no qualifying candidate.
- A decision on the style pack's "candle-warm" wording, which keeps drawing candles into daylight plates.
- GPU availability for the placement benchmark and the release check (queued on the owner's Mac until 23:40 UTC).
- A whole-film remake needs a budget decision and a new contract version.

## 17. The nine verdicts

| Verdict | Result | Basis |
|---|---|---|
| Architectural correctness | **Sound, with one stated limit** | Protocol survived an adversarial review after 14 fixes; owner quotes are recorded, not authenticated |
| Production reliability | **Not established** | The reference pipeline has never completed on a real title |
| GPU and Colab readiness | **Partly verified** | Edit resume verified on a GPU; placement speed, retouch resume and the memory release are not |
| Factual and editorial accuracy | **Text verified; pictures fail** | Manuscript equals the source; captions equal the manuscript; narration audio not compared; period objects fail |
| Audiovisual excellence | **Fail** | 23 critical defects; the lead is a different man from shot to shot |
| Speed and cost | **Measured in part** | About 70 s a picture at bf16, 1.87 units for six; full-GPU placement not measured |
| Human viewer acceptance | **Pending** | No human has reviewed the film under the contract |
| YouTube publication readiness | **Not ready** | The film is rejected; no package |
| Actual commercial effectiveness | **Pending** | Stays pending until enough real publication data exists |

**Overall: Version 1 is REJECTED (41 reasons). The pipeline is not yet proven to make an acceptable film.**

## Addendum, 16 December 2026, after the full test runs

- Regression gate for Version 1: recorded **not satisfied** (`prove/gates.jsonl`).
- Full suite on `deae4fef`: local 15 failed, 5,330 passed, 9 skipped; CI 18 failed, 5,320 passed, 16 skipped. All failures had one cause: the stopped-run memory-release step added that day woke lazy objects and assumed a complete GPU library.
- Fixed in `26a0e2a9` (exact type check; the cache call is best-effort) with two regression tests; the affected files then passed (429 tests). The CI full run on the fixed commit had not finished when this was written.
- The release step has still not run on a GPU. The release-check job staged for Colab was built before this fix and must be rebuilt before its result is trusted.
