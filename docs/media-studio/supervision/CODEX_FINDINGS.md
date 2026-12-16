# Supervisor findings and their disposition

Codex is the programme's independent implementation supervisor, acceptance auditor and prerequisite
coordinator (owner, 16 December 2026). The implementation owner (the Claude session on the work branch)
keeps this register. A finding is not accepted because it was made: each row says what was checked here,
what was decided and why. P0 and P1 corrections come before other work.

Ownership, to avoid overlap: Codex audits, coordinates prerequisites and writes handoffs outside the
implementation files. The implementation owner alone edits the toolkit, the programme state files and the
work branch, runs the jobs and spends inside the approved caps. Neither repeats a paid action the other
has already made; a paid action is logged in the provider ledger before it is made.

Disposition values: ACCEPTED (checked here and agreed), ACCEPTED — NOT RE-VERIFIED (plausible, could not
be checked from here; treated as unverified until it is), PARTLY ACCEPTED, REJECTED (with the evidence),
DEFERRED (with the condition).

| id | date | source | finding or recommendation | priority | what was checked here | disposition | action and where |
|---|---|---|---|---|---|---|---|
| C-001 | 16 Dec 2026 | Gemini provisioning handoff (sha256 58b6d282…5240f0, read from the owner's Mac) | Gemini is partially provisioned: project `earnalism` and two keys exist; prepay is required; no key is stored in the cloud environment; no authenticated call has been made | P1 | The cloud environment lists no secret for the Gemini host and no `GEMINI_API_KEY`; an unauthenticated `models.list` answers HTTP 403 | ACCEPTED for the cloud side; the console observations are ACCEPTED — NOT RE-VERIFIED | `PREREQUISITES.md` row 28 and owner action 5 rewritten; Gemini stays blocked |
| C-002 | 16 Dec 2026 | same | Reuse project `earnalism` and an existing key; create no project or key; do not rotate or change the shared keys | P1 | Matches the owner's instruction of the same day | ACCEPTED | No project or key will be created from here; recorded in `AGENTS.md` |
| C-003 | 16 Dec 2026 | same | Before any billable review call, implement a shared reservation ledger: US$8 soft, US$10 a month hard, atomic worst-case reservation, fail closed, bounded retries, exact arithmetic, race and recovery tests, no secret in records | P0 | The toolkit has unit and Modal ledgers (`eav/budget.py`) and a balance preflight (`eav/spendcheck.py`) but nothing for a hosted model's token spend | ACCEPTED, and widened: one ledger for Gemini, Runway and Runpod, with the US$75 pilot total | Being built now: `eav/provider_spend.py`, tests, `docs/media-studio/spend/README.md` (package S1) |
| C-004 | 16 Dec 2026 | same | The ₹999 project cap in the provider console is not an exact US$10 maximum and can overshoot for about ten minutes | P1 | Not checkable from here | ACCEPTED — NOT RE-VERIFIED | The application ledger is the control; the console cap is treated as a backstop only |
| C-005 | 16 Dec 2026 | same | Published Gemini prices (three models) and the grounding charge | P2 | The pricing host is not on this environment's allowed list, so the page was not read here | ACCEPTED — NOT RE-VERIFIED | Entered in the ledger's price table as read by the supervisor; AD-13 still requires a first-hand read before the first billable call |
| C-006 | 16 Dec 2026 | same | The folder the session is attached to on the Mac is not a Git checkout and lacks the studio files; the valid local clone is old | P2 | Confirmed: `git` reports "not a git repository" there; the clone is on a November branch | ACCEPTED | No studio work is done in either Mac folder; the cloud checkout `/home/user/reo-earnalism-maison` is the working tree |
| C-007 | 16 Dec 2026 | same | A key listing, quota row or model picker is not a smoke test; do not mark Gemini ready without target-runtime evidence | P0 | Agrees with the programme's own evidence rule | ACCEPTED | The ledger carries a readiness gate that stays closed until an authenticated `models.list` and a text smoke test from this runtime are recorded |
| C-008 | 16 Dec 2026 | same | Do not restart or stop the GPU placement runner | P2 | Runner still cycling on the Mac (round 31 at 10:30 UTC, no card) | ACCEPTED | Left untouched |

Update, 16 Dec 2026 10:43 UTC (C-001, C-007): the owner stored an existing key as a network secret and asked for exactly one `models.list` GET from this runtime. It answered HTTP 200 (71 models; the three candidate ids present). That is half of the readiness evidence C-007 asks for. The text smoke test has not been run and will not be until the owner approves prepayment, so Gemini is still not ready and the gate stays closed. Evidence: `VALIDATION_EVIDENCE.md`, `gemini/models-list-20261216.json`.

Update, 16 Dec 2026 11:00 UTC:
- C-003 (reservation ledger, P0): IMPLEMENTED and TESTED, commit `a729bc74`. Code `skills/earnalism-audiovisual/software/eav/provider_spend.py`; tests `software/tests/test_provider_spend.py` (67); policy `references/provider-spend-policy.json`; ledger `docs/media-studio/spend/provider-ledger.jsonl`. Runway and Runpod have no balance-read receipt yet, so their reservations are still refused.
- C-005 (prices): the `gemini-3.1-flash-lite` rates were re-read first-hand and agree with the handoff; the other two models were not re-read and stay refused.
- C-007 (no readiness claim without target-runtime evidence): met for `gemini-3.1-flash-lite`: one `models.list` and four smoke tests from this runtime, evidence `docs/media-studio/gemini/smoke-20261216.json`.
- Billing and tax settings were not touched. The four smoke rows are settled from reported usage only; the billed amount is unread.

Update, 2026-12-16T11:01Z (C-005, second read): the supervisor read the official pricing page in a browser, independently of the implementer, and reports the same Standard paid-tier rates for `gemini-3.1-flash-lite` (input US$0.25 text, image or video; US$0.50 audio; output including thinking US$1.50, per million tokens). The pinned price in `references/provider-spend-policy.json` already holds exactly these figures from the implementer's own first-hand read at 10:53 UTC, so it is unchanged. Two independent reads now agree. The smoke suite had already run before this message arrived (four of four, 10:59 UTC); it was not run again, and the ledger would refuse a fifth smoke request.
