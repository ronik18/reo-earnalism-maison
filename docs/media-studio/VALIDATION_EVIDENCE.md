# Validation evidence

Only what was actually run. A prepared notebook, a mock or a plan is never listed as a result.

| Date | What | Result | Where the evidence is |
|---|---|---|---|
| 16 Dec 2026 | Targeted tests, 17 files | 627 passed, 0 failed | pull request #136 text |
| 16 Dec 2026 | Full regression suite on `deae4fef` | running; failures showing at 64%, not yet read | scratch log of the session; to be recorded in the title's regression gate |
| 16 Dec 2026 | Colab GPU, edit resume after an interrupt | VERIFIED: six pictures byte-identical to the uninterrupted run, 0 pixels outside the mask, 1.87 units | `skills/earnalism-audiovisual/references/colab-profiles.md` §7 |
| 16 Dec 2026 | Colab GPU, placement on the card | FAILED once (out of memory after a stopped run); re-queued | same file; title `decisions.jsonl` |
| 16 Dec 2026 | Stopped-run memory release | VALIDATED on CPU by test (5 tests); not yet run on a GPU | `software/tests/test_stopped_run_release.py` |
| 16 Dec 2026 | Thakurda acceptance, Version 1 | REJECTED, 41 reasons; contract v1 frozen and unchanged | `production/audiovisual/thakurda/prove/report-v1.md` |
| 16 Dec 2026 | Requirement traceability, tasks 1–12 | 29 rows, no problem | `production/audiovisual/thakurda/prove/traceability-20261216.json` |
| 16 Dec 2026 | Service checks for the media studio | see register | `docs/media-studio/PREREQUISITES.md` |
