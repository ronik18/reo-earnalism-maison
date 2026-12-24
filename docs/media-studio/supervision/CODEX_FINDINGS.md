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

Update, 2026-12-16T11:10Z: the supervisor's updated provisioning handoff was read in full from the owner's Mac (sha256 `8cd95bd0…3a744b`, 231 lines; it replaces `58b6d282…5240f0`). It is a private file: its account, path and balance details are not copied here. New findings and their disposition:

| id | date | source | finding or recommendation | priority | what was checked here | disposition | action and where |
|---|---|---|---|---|---|---|---|
| C-009 | 16 Dec 2026 | updated handoff (sha256 8cd95bd0…3a744b) | The API is enabled; the existing keys are limited to the Gemini API and carry no application restriction | P2 | Not checkable from here (the console is the owner's). Consistent with the 200 answers this runtime got | ACCEPTED — NOT RE-VERIFIED | No key or restriction is changed from here. Recorded as a risk: a key with no application restriction works from anywhere, so the ledger cannot see every use (the ledger's stated limitation) |
| C-010 | 16 Dec 2026 | same | The cloud proxy injects the key, so the application sees no `GEMINI_API_KEY`; it must support header-injected authentication, or the owner chooses the managed environment-variable fallback; no dummy key is to be fabricated | P1 | Confirmed here: the models.list call and the four smoke calls sent no key and were authenticated by the proxy | ACCEPTED | The reviewer adapter has two modes: `proxy` (default, sends no key header) and `env` (reads the managed variable only at send time, never logs or stores it, refuses when it is unset). No dummy key anywhere. Package S2 |
| C-011 | 16 Dec 2026 | same | The month baseline of zero rests on the console and the owner's statement, and billing data lags; reconcile before relying on it | P1 | Agreed: the baseline row was entered on those statements, not on a figure read here; the four smoke rows are settled from reported usage and are still unreconciled | ACCEPTED | Stays an open hold. The ledger counts unreconciled rows at the higher known figure and refuses a new month without a baseline row. Reconciliation needs the billed amount from the console (owner or supervisor) |
| C-012 | 16 Dec 2026 | same | The four smoke tests prove the route and the modalities on trivial fixtures; they are not acceptance of factual-review quality | P1 | Agreed; the evidence file says the same | ACCEPTED | Reviewer readiness and Studio acceptance are reported apart. Review quality is unmeasured until a real reviewed sample is compared with a human reading, which needs an authorised paid call |
| C-013 | 16 Dec 2026 | same | The project and its keys are not proven to be used by the Studio alone, so the application ledger is not a project-wide guarantee | P1 | Agreed; `provider_spend.LIMITATION` already says so | ACCEPTED | No change to code. The console's own cap is the backstop for use outside the ledger and is the owner's setting |
| C-014 | 16 Dec 2026 | same | The console's project cap is experimental, acts with a delay and is not the same amount as US$10 | P1 | Not checkable from here (same as C-004) | ACCEPTED — NOT RE-VERIFIED | The ledger's US$8 and US$10 are the working limits; the console cap is a backstop only |
| C-015 | 16 Dec 2026 | same | The supervisor read the ledger, policy and tests at `fdc86a32`, saw the ledger tests pass and the smoke evidence, and has not verified full CI | P2 | CI on the pushed heads is checked by the implementer; the result is recorded in `VALIDATION_EVIDENCE.md` when it is seen, not before | ACCEPTED | Not claimed as passed until read |
| C-016 | 16 Dec 2026 | same | Requirements for the reviewer: reuse the canonical `eav` route and the shared ledger; review independently and check facts against cited primary evidence; keep project, month and request identity, model and version, candidate and source hashes, citations and usage receipts without secrets; do not mark a model review as owner listening approval or as source verification where access is incomplete | P0 | Matches the owner's instruction of the same hour. One point sharpened here rather than taken as written: the model is given the evidence text that someone opened and is asked to quote it; a quote that is not in that text turns the answer into `unknown`, and no answer of the model is ever recorded as "verified" | ACCEPTED (sharpened) | Package S2: `eav gemini-review`, advisory only; see `skills/earnalism-audiovisual/references/gemini-review.md` when the package lands |
| C-017 | 16 Dec 2026 | same | Prices of the other Gemini models are unverified and those models stay blocked | P2 | Agreed; `price_read.first_hand` is false for both in the policy and the ledger refuses them | ACCEPTED | No change |

One item not taken from the handoff: it suggests nothing here that would loosen a gate, and nothing in it was rejected. Where it reports console states, they are recorded as the supervisor's reading, not as checked from this runtime.

Update, 2026-12-16T11:29Z: two findings sent by the supervisor through the owner, after it reproduced the first in an isolated copy of the pushed `provider_spend.py`.

| id | date | source | finding or recommendation | priority | what was checked here | disposition | action and where |
|---|---|---|---|---|---|---|---|
| C-018 | 16 Dec 2026 | supervisor, relayed by the owner | `usage_cost` prices absent input or output tokens as zero: `{}` costs 0, input-only and output-only usage cost a partial sum, so `settle(outcome='ok', usage={})` frees the whole reservation at zero | P1 | Reproduced here on the pushed code: the three cases returned 0.000000, 0.000025 and 0.000015. The finding is right. One more gap of the same kind found while checking: `gemini_usage` turned missing or empty `usageMetadata` into all-zero usage, and accepted counts that did not add up. No real row was affected: the four smoke rows carry complete metadata and still price to US$0.000407 | ACCEPTED, FIXED | `usage_cost` returns no cost unless input tokens (at least one) and an explicit output count are present; a reported zero output stays a real value. `gemini_usage` marks the usage `incomplete` unless the counts are non-negative integers, the prompt count is positive and the parts add up to `totalTokenCount`; an absent candidates count with a total that adds up is a genuine zero. `settle` then keeps the worst case counted, says so (`usage_incomplete`), and the ledger refuses a retry of that attempt. 35 new tests in `software/tests/test_provider_spend.py` (102 in the file), including the retained smoke receipts and the CLI path. The adapter-side tests (settlement through the reviewer) land with package S2 |
| C-019 | 16 Dec 2026 | same | `reserve()` returns the original `ok` verdict with `duplicate: True` for the same id and inputs; an adapter that reads only the verdict would dispatch twice, also after a race or a crash | P1 | True of the ledger, and intended there: the same request reserves once and the caller is told it is a repeat. The risk is in a caller. The smoke runner already stops on `duplicate` (`gemini/smoke_run.py`, the line after its reserve). The reviewer adapter is not committed yet | ACCEPTED | Ledger unchanged. Requirement placed on the reviewer adapter (S2), with tests that count real transport calls: the same packet twice, two processes racing, a crash before and after the send marker, and a lost journal with the reservation still open. In the last case the adapter may not assume the request was never sent. Not closed until those tests have been run by the implementer |

Update, 2026-12-16T11:58Z: package S2 (the reviewer adapter) handed back by its builder and checked by the implementer. Dispositions:

| id | date | source | finding or recommendation | priority | what was checked here | disposition | action and where |
|---|---|---|---|---|---|---|---|
| C-019 (closed) | 16 Dec 2026 | supervisor, relayed by the owner | The adapter must never dispatch on a duplicate reservation, including a race or a crash; tests must count real transport calls | P1 | The implementer read the run logic (`_Run.attempts`, `dispatch`, `_locked_run` in `eav/gemini_review.py`) and ran the tests below itself. Each counts the calls that reached the fake transport (`f.calls`, or `calls.log` for the two-process tests). One defect was found in the builder's version and fixed by the implementer: a run that met an open reservation with no row in its own journal settled it `unknown`; from a second folder that write could land on a reservation another process was still using, or over its `ok` settle. It now writes nothing to the ledger: the open reservation already counts at its worst case and blocks a retry | ACCEPTED, FIXED, CLOSED for the offline evidence | Tests in `software/tests/test_gemini_review.py`: same packet twice, 1 call (`test_duplicate_same_packet_twice_in_sequence_is_one_call`); crash after the reservation and before the send marker, 0 calls, then 1 on the rerun under attempt 2 (`..._crash_after_reserve_before_sent_then_rerun`); crash after the send marker, 1 call, then 0 more on two reruns, settled `unknown` (`..._crash_after_sent_before_settle_then_rerun`); journal deleted, or the same packet from another out folder, with the reservation open: 0 calls, ledger untouched (`..._open_reservation_without_journal_proof_is_never_resent`, two cases); a `duplicate: True` verdict whatever else it says, 0 calls (`..._reserve_verdict_is_never_dispatched`); two processes, one out folder, 1 call (`..._two_processes_same_packet_make_one_call`); two processes, two out folders, 1 call and the owner's `ok` settle intact (`..._in_different_folders_make_one_call`); a late run from another folder after a finished review, 0 more calls, ledger unchanged (`test_a_late_run_from_another_folder_does_not_disturb_a_finished_review`). US$8 before HTTP: `test_soft_threshold_routes_to_economy_once` (standard reservation released unsent, 1 call, on the economy profile), `test_economy_that_cannot_cover_every_item_holds` and `test_hold_by_flag_or_packet` (0 calls, held). US$10: `test_hard_maximum_counts_open_and_unknown_attempts` (an open and an unknown attempt of other requests count; 0 calls, refused) and `test_many_packets_near_the_hard_maximum_never_reserve_past_it` (processes racing; the ledger replayed row by row never passes the maximum). Not proven: anything against the live provider |
| C-020 | 16 Dec 2026 | supervisor, relayed by the owner, from the builder's own hand-back | The adapter's media token bounds (per image, per second) were "generous upper bounds taken from the smoke test": an observed usage is not a proven upper bound. Bound by an official limit, or fail closed, or reserve the model's full input ceiling at the highest applicable modality rate with the output cap | P1 | Agreed after reading the code and the provider's pages saved at 10:54 UTC. The policy held 2,500 tokens per image, 64 per audio second and 1,000 per video second, justified only by three smoke readings. The provider's own token page tiles a large image at 258 tokens per 768-pixel tile, so an image inside the 8 MB limit can exceed 2,500; the figure was not a bound. The same test was applied to text: "a token is at least a byte" is a property of the tokenizer, not a statement of the provider, so it was not kept as the bound either | ACCEPTED, FIXED, and widened to text | Every reservation now holds the model's whole documented input ceiling (`review.models.<model>.input_token_limit`: 1,048,576 tokens, the provider's token page, section "Context windows", read at first hand) at the dearest input rate among the modalities the request can hold (text, the candidate's own, and audio for any video whatever the probe says), plus the output cap, which the provider documents as covering thinking tokens. That is US$0.268288 for a text or image review and US$0.530432 for an audio or video review, held until the settle. No first-hand ceiling, or a modality without a rate: refused before any reservation. The per-image and per-second figures and the text overhead are removed from the policy and the code. `bound_exceeded` now compares total input with the ceiling. Tests: `test_text_review_reserves_the_whole_input_ceiling_at_the_text_rate`, `test_image_review_reserves_the_whole_input_ceiling`, `test_video_review_reserves_the_whole_ceiling_at_the_audio_rate_whatever_the_probe_says` (with and without a sound track), `test_without_a_first_hand_input_ceiling_nothing_is_reserved_or_sent` (six cases, 0 calls, no ledger row), `test_a_modality_without_a_rate_is_refused_before_reserve`, `test_bound_exceeded_is_about_the_whole_ceiling_not_one_modality`. Limit stated plainly: the recorded ceiling is the provider's statement for the model family; the model's own `models.get` value was not read (no further provider call was made). The four retained smoke rows are unchanged: they were reserved by the smoke runner under its own US$0.02 allowance, not by this adapter |

One point where the builder's hand-back was not taken as written: it reported the adapter complete with 84 tests. The implementer changed the lost-journal path and the token bound after that and added 13 tests; the file has 97.

Update, 2026-12-16T12:07Z: the supervisor reports its own offline acceptance of the exact pushed commit `4a355e8bc96150e0dec7d2e9fc119162a4c88fc2`, relayed by the owner. Recorded as the supervisor's statement, not re-run here: in an isolated clean checkout all 97 reviewer tests and all 102 ledger tests passed (three needed permission to bind a loopback port in its sandbox and passed when rerun with it); it read the reserve, dispatch, restart and routing code and the test assertions; it compared the seven canonical and mirror files by Git blob identity and found them equal. C-019 and C-020 are ACCEPTED by the supervisor within the offline scope. Its audit note is a private local file and is not copied here.

What this acceptance does not cover, by the supervisor's own words and the implementer's: no live review, no review quality, no full Studio acceptance, no CI result for that commit (still queued when last read), the unreconciled smoke rows, and spend outside the ledger. Owner, same message: no additional paid calls. The live reviewer stays BLOCKED; this acceptance is not permission for a live call and none will be sought on the strength of it.

Update, 2026-12-16T14:39Z: the supervisor's final handoff addendum was read in full from the owner's Mac, with its two companion files. They are private files; no account, balance or path detail is copied here. Read: the provisioning handoff (272 lines, sha256 `0289e9f9…f9699cd`; it replaces `8cd95bd0…3a744b`), the CI verification record (89 lines, sha256 `50df4680…cd2b5607`) and the adapter audit (41 lines, sha256 `1f0e466e…5e8ada47`).

| id | date | source | finding or recommendation | priority | what was checked here | disposition | action and where |
|---|---|---|---|---|---|---|---|
| C-021 | 16 Dec 2026 | final addendum (sha256 0289e9f9…f9699cd) and CI record | CI for the adapter commit `4a355e8bc96150e0dec7d2e9fc119162a4c88fc2` is complete and successful: workflow runs 49791902221 and 49791918126, all four jobs; each `eav-skill-tests` job 5,539 passed, 760 subtests, 16 skipped, 18 warnings; the main PostgreSQL suite 2,666 tests OK with 71 skipped. No fix, re-run or cancellation | P2 | Re-read here from the GitHub API at 14:38 UTC, not taken on report: the four check runs are `completed / success` with the same run ids and completion times (13:35:49, 13:55:11, 13:56:15, 14:16:21 UTC). The totals were read from the completed job logs of jobs 153401361152, 153401413885 (5,539 passed, 16 skipped, 18 warnings, 760 subtests in each) and 153401361699 (12, 113 and 2,666 tests; OK, skipped=71). The second PostgreSQL job's log was not opened | ACCEPTED — CONFIRMED FIRST-HAND | `VALIDATION_EVIDENCE.md` row of 16 Dec; S2 note in `TASK_LEDGER.json`. This is CI for the commit, not live review quality and not Studio acceptance |
| C-022 | 16 Dec 2026 | same, and the owner's message | All paid Gemini calls stay blocked; the US$8 soft and US$10 monthly policy is unchanged; the acceptance and the CI result are not permission for a live review | P1 | Policy file and ledger unchanged since `4a355e8b`; no request to the provider has been sent since the four smoke calls | ACCEPTED | No change. The live reviewer stays BLOCKED until the owner says otherwise in their own words; review quality stays UNVERIFIED |
| C-023 | 16 Dec 2026 | the owner's message | Prerequisite and live-status wording still described Gemini provisioning and the CI result as open | P2 | True: `PREREQUISITES.md` row 28 and owner action 5 still carried pre-provisioning steps (create a key, free tier), `TASK_LEDGER.json` D2 said the Runway receipt was not written, and `LIVE_STATUS.md` said CI was queued | ACCEPTED | Corrected in this milestone: `PREREQUISITES.md`, `LIVE_STATUS.md`, `TASK_LEDGER.json` (D2, S2), `CHECKPOINT.json` |
| C-024 | 16 Dec 2026 | the owner's message | Keep the existing release-check runner as it is: no duplicate, no restart, no wider hardware or cost scope, no work-around of a refusal | P1 | The runner started at 14:25:30 UTC after the owner's own approval is the only one; its card list is the two cards named to the owner. It is read, not touched | ACCEPTED | No action beyond reading its log |

Not taken as written: nothing. One limit of the first-hand confirmation is stated in C-021.

Update, 2026-12-16T14:43Z: six findings from the supervisor's own offline review of `stack/benchmark-design.md` (the draft's figures, not vendor quotes), relayed by the owner. Each was recomputed here before it was accepted; the correction is package D2's no-spend milestone. No benchmark is run and no paid call is made.

| id | date | source | finding or recommendation | priority | what was checked here | disposition | action and where |
|---|---|---|---|---|---|---|---|
| C-025 | 16 Dec 2026 | supervisor, relayed by the owner | Stage 1: six fixtures at US$2.32 are US$13.92; the image and edit arm at its worst is 16 x US$0.19 + US$0.56 = US$3.60; US$17.52 is over the US$17 stage cap and over the 10 percent hold-back | P1 | Recomputed: 13.92 + 3.60 = 17.52. The draft's "about US$2.0" for that arm is a middle guess, not a bound. One thing more: the draft's own stop rule halts new jobs at 85 percent of a stage cap (US$14.45), which the plan passes even at its own estimate of US$15.9 | ACCEPTED | A stage is planned at its worst case and must fit under the line at which its own stop rule halts new jobs. Checked by the plan check, not by hand |
| C-026 | 16 Dec 2026 | same | Stage 2: US$15 at US$2 a clip funds 7 clips; 8 paired fixtures need 16; dropping to two survivors does not solve it | P1 | Recomputed: 16 clips cost US$32 at US$2.00 and US$24 at US$1.50; only pairs whose two prices sum to US$1.59 or less fit 8 paired fixtures under the 85 percent line of US$15. The draft's fall-back was wrong | ACCEPTED | A paired cell (one fixture, every compared candidate) is funded whole or not at all; a survivor set that cannot fund the stage's minimum number of paired cells is not admitted to that stage, and the candidate is reported INSUFFICIENT EVIDENCE, never ranked |
| C-027 | 16 Dec 2026 | same | Stage 3: six held-out video fixtures and two finalists at US$1.50 cost US$18, over US$11; six wins of six give two-sided p = 0.03125, but section 9 asks for at least 8 non-tied pairs, so the two rules conflict | P1 | Recomputed: 18.00 at 1.50 + 1.50; 12.60 at 1.50 + 0.60; 7.20 at 0.60 + 0.60. p(6 of 6) = 2/64 = 0.03125. With six held-out fixtures the section 9 rule can never be met, so stage 3 as drafted could not confirm anything | ACCEPTED | One rule for a clear difference everywhere (exact two-sided sign test below 0.05 on at least 8 non-tied pairs). The confirming test uses held-out fixtures only, so the held-out set must hold at least 8 video fixtures; with fewer funded pairs the stage may report direction only |
| C-028 | 16 Dec 2026 | same | Section 8 prices two unverified Gemini models with a token heuristic and plans repeats; this conflicts with the verified model, the full-ceiling reservation and the owner's rule of no paid Gemini calls. Estimated usage and worst-case concurrent reservations must be told apart; no paid comparison until separately authorised | P1 | True. Only `gemini-3.1-flash-lite` is priced first-hand and open in the ledger; each review reserves the model's whole input ceiling (US$0.530432 for audio or video, US$0.268288 for text or image) until it settles; the other two models are refused by the ledger (C-017) | ACCEPTED | The model-assisted arm is OFF in the plan and the benchmark must stand without it. If the owner later authorises it, reviews run one at a time, the plan states both the estimated cost and the worst case held by open or uncertain reservations, and it goes through the shared ledger only |
| C-029 | 16 Dec 2026 | same | The draft says no authorisation or funded balance exists and reopens the MiniMax H3 weights although AD-10 rejects them; the task ledger still lists the Runway receipt as a blocker | P2 | True on all three: the envelope was authorised on 16 Dec and the Runway and Gemini balances were read (figures not kept); AD-10 rejects the downloadable weights; `runway/balance-read-20261216.json` exists | ACCEPTED | Section 10 rewritten from the current state; the weights are listed as rejected by AD-10; D2's ledger note corrected (see also C-023). Still true and kept: no Runpod key, prices not read from the account's billing page |
| C-030 | 16 Dec 2026 | same | Do not strip watermarks without explicit licence permission; keep originals and provenance; record blinding breaks | P1 | The draft's step 5.1 strips "container metadata and watermarks". No provider term read here permits removing a visible mark or a provenance signal | ACCEPTED | Originals are kept untouched with their hashes and provenance. Raters see normalised review copies that are never published; no visible mark is removed, cropped or covered; a clip that reveals its maker is recorded as a blinding break and still scored |

Not taken as written: nothing was rejected. Two points go further than the findings: the 85 percent line (C-025) and the rule that a confirming test may use held-out fixtures only (C-027), because finalists are picked on the stage 2 results and a test on the same pairs would favour whichever was picked.

Update, 2026-12-16T15:10Z: C-025 to C-030 are carried out in `stack/benchmark-design.md` version 2 and `stack/benchmark-plan.json`. The arithmetic is now done by `eav bench-plan check` (new, in the canonical toolkit, 81 tests): the plan has no errors and is reported not runnable, with its open gates listed (`stack/benchmark-plan-check.txt`). The three faults of the draft are kept as a test that the check must report (stage 1 at 17.52 against a cap of 17; a pair at US$2.00 funding 3 of 8 cells; a confirmation stage with 6 fixtures). A second model reviewed the same draft independently and its 32 findings are dispositioned in `stack/benchmark-design-disposition.md`; it found the `aleph2` price was also wrong (84 credits for 3 s, not 56). No benchmark was run, no provider was called, the ledger policy is unchanged.

Update, 2026-12-16T15:24Z: two items from the supervisor's audit of the exact commit `3ed86119` and its read-only source check for the render lane, relayed by the owner.

| id | date | source | finding or recommendation | priority | what was checked here | disposition | action and where |
|---|---|---|---|---|---|---|---|
| C-031 | 16 Dec 2026 | supervisor, relayed by the owner | `verdict(0, 0, 0, held_out=True, rater="human", alpha=2, min_pairs=-1)` returns `clear_difference` with no leader, n = 0 and p = 1; the command line exposes both flags, so invalid arguments can state a false conclusion | P1 | Reproduced offline on `3ed86119` exactly as reported. Cause: alpha and `min_pairs` were used without a domain check, so p = 1 was "below" alpha = 2 and 0 pairs were "at least" -1 | ACCEPTED | `eav/benchplan.py`: `verdict` now refuses an alpha that is not a finite number strictly between 0 and 1 (a bool is refused), a `min_pairs` that is not a whole number of at least 1 (bool and float refused) and a `held_out` that is not a bool; a tie can never be named clear. The same domain checks are in `min_wins` (n, alpha), `wilson` (0 <= k <= n, z finite and above 0), `holm` (each p a number from 0 to 1), `cost_per_accepted_second` (finite, not negative, no bool) and `combine` (refuses a hand-made result with an unknown verdict or a clear difference without a leader). The command prints `FAIL` and exits 1 for such flags and prints no verdict. Defaults 0.05 and 8 are unchanged and a test pins them. 13 new tests (80 sub-cases) in `tests/test_benchplan.py`, 94 in all, same result in the mirror copy. The plan check already refused an out-of-range `rules.alpha` and `rules.min_pairs_clear` (rule E1) |
| C-032 | 16 Dec 2026 | supervisor's read-only web check, relayed by the owner | Source details for the Earth map: the Commons file's current original is 21600 x 10800 despite its name, page revision 909934140, equirectangular, credit Reto Stöckli / NASA GSFC and others; the 8192 px composite has cloud baked in and is not a moving-cloud layer; the Commons notice is a United States public-domain notice, not a worldwide clearance; NASA's usage page allows factual use with acknowledgement and no implied endorsement; require downloaded byte hashes, orientation and render checks before calling D4 done; no guessed filename batches or repeated retries | P1 | Checked here, not taken on trust: the Commons API gave revision 909934140 and the 21600 x 10800 original; the downloaded file (the 3840 px Commons reduction) matches its pinned sha256 on a fresh network fetch; ten known places sampled from its pixels sit where a Greenwich-centred equirectangular map puts them; four frames re-rendered on the CPU match the worker's within 0.006 of 255; NASA's page was fetched by the worker and is quoted in `render/assets.md` | ACCEPTED | `render/assets.md` section 7 records these checks and the limits: no worldwide clearance, the composite is not used and is not called a cloud map, the cloud shell is procedural and below film quality. The worker had sent guessed titles and met HTTP 429 before the note arrived; that is recorded in `assets.md` section 6 and was not repeated. D4 stays TESTED, not accepted for a film |

Not taken as written: nothing. One addition to C-031: the validation was extended to `combine`, which the finding did not name, because a hand-made result passed to it could also carry a clear difference without a leader.

Update, 2026-12-16T15:33Z: three documentation findings from the supervisor's audit of the exact commit `cbbaa8d7`, relayed by the owner. The same audit reports 94 tests and 80 sub-cases passing, the original invalid-verdict call now raising an error, and the plan figures reproduced; those are the supervisor's results, not re-run here.

| id | date | source | finding or recommendation | priority | what was checked here | disposition | action and where |
|---|---|---|---|---|---|---|---|
| C-033 | 16 Dec 2026 | supervisor, relayed by the owner | `render/README.md` says shot A "has not been reviewed by a principal", while `assets.md` section 7 records the principal's review and four re-renders | P2 | True: the sentence was the worker's, written before the principal's checks, and was not updated when section 7 was added | ACCEPTED | README now says the principal looked at the stills and re-rendered four frames, judged it tested and not accepted for a film, and that the owner has not reviewed it |
| C-034 | 16 Dec 2026 | same | README says "Nothing was committed or pushed by this package"; the folder is now committed | P2 | True since `cbbaa8d7` | ACCEPTED | README now says the worker committed nothing and the principal committed the folder in `cbbaa8d7` |
| C-035 | 16 Dec 2026 | same | `earth_spin.py` advertises `--clouds` as "greyscale or alpha", but the shader only converts colour to greyscale and never reads alpha | P2 | True: the cloud branch connects the image's Color output to an RGB-to-BW node; no Alpha output is used anywhere in the file | ACCEPTED | The docstring and the README now say colour is converted to greyscale and alpha is not read. No behaviour changed and no alpha support was added |

Not taken as written: nothing.


Update, 2026-12-16T16:10Z: the supervisor's final handoff addendum and its benchmark and Earth-map audit were read from the owner's Mac. They are private files; no account, balance or path detail is copied here. Read: the provisioning handoff (294 lines, sha256 `a6d6ddd7…97674d21`; it replaces `0289e9f9…f9699cd`; the lines added since the last receipt, 273 to 294, were read, the rest was read at the earlier receipt) and the audit (59 lines, sha256 `03535df4…e29de2a6`, read in full). Both checksums equal the ones the owner relayed. The audit's verdict is the supervisor's own: D2 corrections and the D4 real-map lane are tested and committed (`cbbaa8d7`, documentation `9fd21a57`); it is not a paid benchmark, a film acceptance or a Studio acceptance. Its note that the Mac's FFmpeg refuses an option the existing pipeline uses is an environment difference on that machine, not counted as a pass or a failure here, and no source was changed for it.

## Independent audit, cycle 1: IA-001 to IA-010 (received 2026-12-16, dispositioned 2026-12-16T17:01Z)

Source: the supervisor's private audit files on the owner's Mac, read on the owner's request and not copied here:
`AUDIT_FINDINGS.md` (96 lines, sha256 `5a740875…9ce39805`) and `CLAUDE_ACTION_QUEUE.md` (16 lines, sha256
`10d83d62…e9cb05318`). The audit read commit `e4f3ab52`. The findings are restated below in this file's own words.
None is P0. Each was checked against the repository before it was accepted.

| Id | P | Finding, in short | Disposition | What was done or stays open |
|---|---|---|---|---|
| IA-001 | P1 | The texts of source documents A, B, C and the earlier original task prompts are not in the repository | ACCEPTED, already recorded | Row `A-B-C` stays BLOCKED and no A, B or C id is invented. `CLAUDE_PROGRAMME_HANDOFF.md` section 17 says the same and adds that three earlier prompts are held only as summaries. Open: the owner or the supervisor supplies the literal texts; they are then stored verbatim and rowed |
| IA-002 | P1 | 559 rows do not prove that every clause of the mandate is mapped; A2 rests on condensed lists and six sampled rows | ACCEPTED | A2 stays PARTIALLY VERIFIED. A bullet-by-bullet gap analysis of `MASTER_MANDATE.md` against the matrix was started at once (output `A2-gap-analysis.md`); missing and condensed clauses become rows after the principal has checked the list. Open until that is committed |
| IA-003 | P1 | `USAGE_BUDGET.json` showed zero for the Gemini pilot part although four smoke rows are settled in the ledger; the billed amount is unread | ACCEPTED, corrected | The summary now gives the sum of the four settled rows as an estimate from reported usage, `actual` null, no open reservation, and names the ledger as the authority. The ledger itself was right and is unchanged. Open: the billed amount (IA-010) |
| IA-004 | P2 | Stale summaries: Blender and Manim "not yet installed", A3 listed as pending, the plan's "Now" paragraph | ACCEPTED, corrected | `PREREQUISITES.md` row 36, the pending row of `LIVE_STATUS.md` (A3 done, G1 running) and the "Now" paragraph of `EXECUTION_PLAN.md` are refreshed. Limit kept: the render tools are installed for this session only; no setup script exists |
| IA-005 | P1 | The supervisor's monitor runs on one device every 30 minutes; it is not a studio runtime | NOTED, the supervisor's own item | Agreed and already the repository's position: no scheduler of the studio exists (package E1 pending) and nothing here counts the monitor as one. No action in this lane |
| IA-006 | P1 | A Runpod top-up proves neither a credential in this runtime, nor a balance, nor a usable GPU | ACCEPTED, unchanged state confirmed | Checked again at 2026-12-16T17:01Z: the environment lists network secrets for six hosts and none for `api.runpod.io`. No request was made to Runpod. Row 31 and `S-10` stay BLOCKED. Owner action 7 in `PREREQUISITES.md` is the exact step. When a secret exists: unbilled account and resource reads only, no workload |
| IA-007 | P1 | No full flagship film, no reference comparison, no audio or temporal acceptance, no cross-pillar proof; the map prototype is not film acceptance | ACCEPTED as a true description | Nothing in the repository claims otherwise (D4 "not accepted for a film"; G1 drafts; no film accepted). The contract cannot be frozen before the owner's reference media are supplied. No paid review is requested |
| IA-008 | P1 | No channel analytics or revenue baseline, no OAuth proof, no standing authorisation | ACCEPTED as a true description | B1 and F1 stay BLOCKED; owner actions 2 and 6 in `PREREQUISITES.md` are the smallest steps. The consent script belongs to package F1 and is not written yet. Nothing is published |
| IA-009 | P2 | Commit `4f026125` reported as not an ancestor of `e4f3ab52` | NOT REPRODUCED | `git merge-base --is-ancestor 4f026125 e4f3ab52` exits 0 in the implementation checkout. GitHub's comparison of the two commits reports status ahead, 28 commits ahead, 0 behind, merge base `4f026125`. The history is linear: `4f026125` (parent `e3f8d0c4`) is 28 commits before `e4f3ab52` on the work branch; nothing was reset, rebased or force-pushed. The likely cause on the auditor's side is a shallow fetch of `e4f3ab52`: when a commit's parents are cut off, the ancestry test answers 1. A fetch with enough depth, or the comparison endpoint, shows it |
| IA-010 | P1 | The provider-side cap, the shared project's scope, currency conversion and the billed amount of the smoke tests are unverified | NOTED, the supervisor's and the owner's item | This lane cannot read the console. The software limit (soft US$8, hard US$10 a month) stays the control in force and paid calls stay blocked. The ledger rows are marked `reconciled: false` until someone with console access reports "matches" or "differs" |

Not taken as written: IA-009 (not reproduced; evidence above). Nothing here authorised a payment, a key, a job, a merge
or a publication, and none was made.

Update, 2026-12-16T17:06Z, IA-002: the gap analysis is committed (`A2-gap-analysis.md`: 492 clauses, 400 covered, 79 condensed clause fragments,
13 missing, 5 rows with altered meaning, none extra). The matrix now has 637 rows: 77 added in the mandate's own words
(9 for missing clauses, 68 restoring condensed clauses beside their parent rows) and rows U1.18, U5.10, U20.7, U21.1 and
U23.11 restored to the mandate's wording. Every added or restored text was checked by script to be the mandate's own
words; two list entries had lost their numbering and were corrected by the principal from the mandate. Limits: a
model's analysis; clause boundaries are a judgement; only the requirement column was compared; A2 stays PARTIALLY
VERIFIED until an independent check, and literal coverage of documents A, B, C stays BLOCKED (IA-001).

Update, 2026-12-16T17:13Z, IA-006: the owner stored the Runpod key as a network secret ("Done from my end"). Two read-only queries
answered HTTP 200: the account is returned and idle (no pod, endpoint or volume, spend rate zero), 48 GPU types are
listed, and the balance was read and is below the US$15 cap, so the balance is the working limit (figure not kept).
No workload was started. Receipt `runpod/account-read-20261216.json`. Still open: the adapter, and any real job.

## Unified coordination handoff: acknowledgement of access, ownership and protocol (2026-12-16T17:33Z)

**Access (actual, not assumed).** The supervisor's private coordination folder on the owner's Mac was read through the
Mac already attached to this session, read-only, between 17:23 and 17:33 UTC on 16 December 2026. Nothing was copied
into this repository, nothing in that folder was written, and its balances, raw conversation recoveries and analytics
were not opened. The private history's head at the time of reading was `08a88ccd`; the commit named in the handoff
message, `1d212414`, is its ancestor (two commits earlier), so what was read is slightly newer than what was announced.

| File read | Lines | sha256 |
|---|---|---|
| `PROGRAMME_CONTROL_CENTRE.md` | 67 | `9f258deb8573636a78814f4e00da42368889ac6d999b79564a05cbb5a0c0189d` |
| `PROGRAMME_STATE.json` | 35 | `402831cc3b4cfcb785611fea762c05fd93deb42bc37da7baa580abfe95b47a1a` |
| `OWNERSHIP_REGISTER.json` (package ids, field names, the F1 and release notes) | 433 | `ddc87658924ca4b17e893ef7eb5e664a8c542c25a4489693b370bc4b5e61477a` |
| `CROSS_AGENT_ACTIONS.json` (id, responsible agent, priority, status and request of each action) | 633 | `f4f7033a6beaba681df2eae8ad1b0d50bf9b7a88a5a8d4f91a92691fd291e3bc` |
| `COORDINATION_PROTOCOL.md` | 27 | `1522e5753f9c76c8672f18fb13f30ed27aa4a1d504dbca3ba0a2141fa236b898` |
| `OWNER_EXCEPTION_CHECKLIST.md` | 15 | `7404b6248145e2ed293436b0a4391ec1a2e67f46aa64f78aa6837dda5292bb16` |
| `PLATFORM_PREREQUISITE_REVIEW.md` | 11 | `b7c2721edc94266ecedc54bba89017b28d92d92d305866e61c136b2b4a01c282` |

Also read in full: `CLAUDE_ACTION_QUEUE.md` and `BENCHRATE_AUDIT.md` as they stood at `08a88ccd`. Not read: the
recovered conversation drafts, the instruction indexes, the generated requirement view, the financial reconciliation
and the receipts files. Boundary: this access exists only while the owner's Mac is attached to the session; it is not
a cloud path and nothing depends on it for continuation.

**Ownership and protocol: acknowledged.** The matrix, task ledger and checkpoints in this folder stay the one
implementation record, kept by this session. Codex owns its private coordination records (CX-01), the fixture audit
(CX-02) and the clause audit (CX-03); it writes no file here. This session writes nothing in the private folder: its
acknowledgements and dispositions are in this file, and Codex moves the action states on its side. F1 is not
transferred; a second writer on any component needs an interface note and an acknowledgement here first. The action
life cycle (open to closed, verification before closure, declined findings keep their reasons) is accepted. No merge,
deployment, publication, purchase, key, project or provider change follows from any of this, and every further paid
Gemini call stays blocked.

**Discrepancies found while reading.**

| # | What differs | Disposition |
|---|---|---|
| 1 | The message counts 19 actions; the file at `08a88ccd` holds 20 (ACT-015 was added by the 17:17 UTC cycle). 31 ownership records agree (28 packages and CX-01 to CX-03). | Routine drift between the message and the later commit; no action. |
| 2 | The control centre's package counts (4 verified, 6 partially verified, 2 running, 5 blocked, 9 pending, 2 tested) are of an earlier cut. The ledger now reads 4 VERIFIED, 7 PARTIALLY VERIFIED, 2 TESTED, 1 RUNNING, 1 ACTIVE, 4 BLOCKED, 9 PENDING: A4 moved from RUNNING to PARTIALLY VERIFIED when its runner ended without a card, and E2 from BLOCKED through PENDING to ACTIVE when the Runpod key was stored and the adapter build began. | The ledger is the record; the private view follows it at its next cycle. |
| 3 | ACT-005, S1 naming: **the handoff was wrong, the ledger is right.** `CLAUDE_PROGRAMME_HANDOFF.md` section 4 called S1 "Supervision set up". In the task ledger S1 is the provider spend ledger and readiness gates (commit `a729bc74`) and S2 the Gemini reviewer; the supervision set-up is not a package, it is rows S-1 to S-13 of the matrix. | ACCEPTED. The handoff row is corrected in this commit. The stale totals of the same action were already refreshed at 637 rows (`29882e8e`). |
| 4 | ACT-006, Modal ceilings: three records differ. `AGENTS.md` (amendment of 8 December) gives a month ceiling of US$100 and says the per-title caps (US$10 and the overrides) stand. `production/audiovisual/rates.json`, `eav/budget.py` and `SKILL.md` give US$100000 for the month, the title and every override, citing a later owner sentence of 9 December 2026, "Consider no cap on modal.", which is logged in `production/audiovisual/thakurda/decisions.jsonl` (row of 2026-12-09T05:24) but was never added to `AGENTS.md`. That sentence was not given in this session; this session knows it only from those records. | NOT CHANGED, and not this session's to settle: nothing in code, rates, the skill text, `AGENTS.md` or at the provider is altered. Working rule until the owner confirms: `AGENTS.md` governs this programme, the mandate's pilot envelope does not include Modal at all, and this session starts no Modal job on the strength of the 9 December record. One owner question is added to the open list: should `AGENTS.md` carry the 9 December sentence, or do the 8 December figures stand? |
| 5 | The platform review reads the current `videos.insert` reference as defaulting an omitted privacy setting to public, and distinguishes upload, search and general quota buckets. | ACCEPTED as a design requirement for F1, not yet re-read first-hand by this session: any private-upload test must send `status.privacyStatus` "private", include `status` in `part`, and verify the returned and the remote privacy before any claim. Recorded on F1 in the task ledger. The quota figures will be re-read first-hand when the F1 design is written; the ledger's existing note already marks the "no audit needed" statement as unconfirmed. |
| 6 | Literal completeness of documents A, B and C: the supervisor says the newer owner requirement supersedes the earlier wording that treated the original export as optional. | ACCEPTED. `PREREQUISITES.md` does not call it optional in so many words, but IA-001 already stands as BLOCKED on the owner's export; nothing is marked complete from the consolidated mandate alone. |
| 7 | ACT-009 (release check result). | Recorded: the runner ended at 17:13:29 UTC without a card, no job ran, no unit used (`b136f8c5`; decision row of 17:20 UTC). Ready for the supervisor's review. |

### BR-001 / ACT-015 (P1): a held-out finding could be claimed from an unvalidated packet. ACCEPTED, fixed.

Evaluation: the finding is correct. `summarise` decided "held-out" from the `HO-` prefix alone, `_packet_index`
accepted any fixture id, stage and seed text, and the positive test pinned a clear result for an envelope that could
not exist (HO-P-3 to HO-P-8 are not fixtures of the set). The arithmetic was right; the input domain was not guarded.

Correction (`eav/benchrate.py`, `tests/test_benchrate.py`, `references/bench-plan.md`, mirror):

- Packet identity, in `ratings-check` and `ratings-summary`: P1 shape, stage name and a 64-hex seed hash; P2 every
  fixture id must be legal and, if held-out, one the set expects; P3 review ids well formed and unique, no fixture
  twice, a pair must be two different takes of its fixture; P4 no mixing of development and held-out fixtures.
- B1: the key must be the packet's own (stage, seed hash, every review id with its fixture).
- A held-out packet is summarised only when bound: `--seal`, `--plan`, `--order` (B0 if one is absent); B2 a valid
  seal that records its opening and lists every fixture; B3 a plan with no errors, status `frozen`, and the packet's
  stage being its confirmation stage; B4 an order file with the same stage, seed hash and fixture list; B5 each record
  in `--dir` byte-identical to the sealed record; B6 no pair counted without a take sheet for both sides in the same
  arm. Every refusal exits 1 and prints no verdict word. The pure function refuses too, and a hand-made binding is not
  accepted.
- Two additions beyond the recommendation (P4 and B6), and one thing deliberately kept: `verdict`, `combine` and
  `wilson` still work on plain counts, documented as arithmetic, not a finding.
- Consequence, intended: the real plan is `draft` and the real seal is unopened, so no held-out summary can be
  produced today by any input.

Tests: the audit's own envelope is now a test (`test_audit_envelope_br001_is_refused`: exit 1, P1 and P2, no verdict
word). The positive held-out tests run inside a valid synthetic envelope (made-up records stored under held-out ids, a
seal over them with an opening, the plan marked frozen in memory, an order file); no real held-out text was read or
exists in the repository. Run by the principal: `tests/test_benchrate.py`, `test_benchplan.py`,
`test_benchfixtures.py`: 187 passed, 83 subtests (177 before); with `test_runpod_jobs.py`, `test_provider_spend.py`,
`test_skill_files.py` and `test_make_pilot.py`: 282 passed. Not done: the saved synthetic dry-run texts were not
regenerated (development packets print the same lines as before). Open for the supervisor: independent re-run.

## Self-reported error (2026-12-16T17:36Z): a duplicate Runpod adapter was built and withdrawn

Not a supervisor finding; recorded here so the audit sees it. On 16 December the principal had a worker build a new
Runpod job adapter (`eav/runpod_jobs.py`, commit `f16c40b6`) although the skill has had an unattended RunPod route
since 13 December (`eav/runpod_run.py`, `runpod_boot.py`, `runpod_worker.py`, the `runpod-jobs` workflow with its
scheduled sweep, `references/runpod-route.md`, `tests/test_runpod.py`; 71 requests on record, 52 done). The earlier
statements in this programme that "the adapter is not built" and that no Runpod job had run were wrong about the
repository; they were true only of the programme's own work since 16 December. Cause: the existing route was not
looked for before the package was started. An independent review (Opus, read-only) of the new module found live
dispatch properly blocked, nine defects that would matter live, and the duplication. Disposition: the duplicate is
removed by revert commit `a08023fb` (history kept; it never contacted Runpod); E2 is restated in the task ledger as
the existing route plus what the programme still lacks (pilot-envelope accounting in the provider ledger, a first job
under the programme with the owner's word); the review's nine failure modes are to be checked against the existing
route before its next job. No spend, no provider change.

Update, 2026-12-16T17:38Z, discrepancy 4 (ACT-006, Modal ceilings): the owner answered the question in this session: "9 Dec no cap
stands". `AGENTS.md` now carries the 9 December sentence and this confirmation as an amendment, so the three records
agree: the repository's Modal ceilings are the US$100000 code ceiling. Nothing was changed in the rates file, the code,
the skill text or at the provider. Unchanged: the provider's own workspace limit, the modal-jobs workflow and logging
rule, and the pilot envelope, which does not include Modal and is not widened by this.

Update, 2026-12-16T17:47Z, the existing RunPod route against the nine failure modes: reviewed read-only by an independent
reviewer (route tests run first: 38 passed). Three modes do not apply; six apply in part. Two were fixed before any
next job: the pod list is never assumed empty (`Api.pods()` raises unless the reply is a list of pods on a single,
final page), and the scheduled sweep is its own workflow with its own concurrency group. The four lower-priority notes
(terminate before the cost read in the clean-up; keep the worst-case row when an unknown create is never confirmed
terminated; SIGTERM; an end check for the download loop) are listed in `references/runpod-route.md` and are open.
`tests/test_runpod.py`: 39 passed, offline. No job was run; no spend; no provider change. The separate sweep workflow
runs on schedule only once it is on the default branch, which needs the owner's merge.

## Self-report for audit (2026-12-16T18:57Z): first RunPod job of the programme, and a test the principal changed

Not a supervisor finding. Recorded so the audit can evaluate it.

1. One GPU job ran under the pilot envelope on the owner's words "Run RunPod check" and "Allow 6.50 reserve": the
   stopped-run release check built into the job (`edit-thakurda-reffix-release-injob-20261216`), on the existing
   RunPod route. Worst-case reservation US$6.45; recorded estimate US$0.31; pod terminated; account idle afterwards.
   Result in `runpod/release-check-result-20261216.json`: released (38.326 GiB at the stop, 0.009 GiB after, second-pass
   peak 39.138 GiB on an A100 80 GB). Stated limit: an in-job stop between two denoising steps, one run; the Colab
   outside-interrupt case was not run again.
2. The principal's first figure to the owner for the reservation (about US$5.30 to 5.80, ask US$6) was an estimate
   and was low; it was corrected to US$6.45 (ask US$6.50) before anything was requested.
3. `tests/test_provider_spend.py::test_no_receipt_is_shipped_without_its_evidence` pinned "Runpod has none yet" and
   "covers the cap". A RunPod receipt now exists, and its balance is below the US$15 cap. The principal pushed the
   receipt in commit `99c5ec70` without running that test file, so that head fails this one test; the next commit
   fixes it. The test now accepts a RunPod receipt whose evidence says `covers_cap: false` and
   `covers_reservation: true` with the reservation named, and still refuses any balance figure. Runway's rule is
   unchanged. Reason: the account is prepaid, so with a balance under the cap the balance is the limit; the ledger's
   US$15 hard cap is unchanged. This is a change to a test the principal wrote the code for; an independent look is
   welcome.
4. The pilot-envelope reservation was entered by hand (`provider-spend reserve`, then `settle` at the estimate);
   `modal-request` does not do it. The row is unreconciled until the owner reads the console bill.
5. Added 2026-12-16T19:08Z. A second pinned value changed, found by CI on `ea3d3d18` (1 failed, 5754 passed):
   `tests/test_refsheets.py::LegacyTests::test_legacy_edit_items_unchanged`. The in-job release check added `STEP_HOOK`
   to the edit cell (one assignment, and `**STEP_HOOK` on the two pipeline calls; empty in an ordinary job), so the
   legacy fixture's notebook hash changed. Its `job.json` and `inputs.zip` hashes did not. Checked before re-recording:
   with the edit cell of the commit before (`b962bbaf`) and everything else at head, the old hash returns, so the three
   lines are the whole difference. The hash was re-recorded with a dated comment, as on the three earlier changes to
   that cell the same day. The principal pushed the build without running that test file; the full suite was not run
   locally before the push.

## Independent audit at `697e81f9`: RP-001 (received 2026-12-16, relayed by the owner)

### RP-001 (P1): the runner accepted an open reservation of another job. ACCEPTED, fixed before any RunPod dispatch.

Evaluation: the finding is correct. `_envelope_runner_refusal` looked the request's `provider_key` up in the ledger and
checked only that the row was open and large enough. It never checked whose row it was, so a request file carrying
another job's key (an edit by hand, or a copy) would have run on that job's reservation. Reproduced here before the
fix, with a real temporary ledger and no provider call: three new tests gave 7 failures on the unfixed code (an
unrelated job's open US$6.45 row accepted; a row altered in provider, project, request id, notebook hash or built-inputs
hash accepted; a notebook changed after the request accepted). The supervisor's private reproduction file was not
read: its folder could not be located from this session, and nothing of it is copied here.

Correction (`eav/cli.py`, `tests/test_runpod_envelope.py`, `references/runpod-route.md`, `docs/media-studio/spend/README.md`, mirror):

- The runner refuses, before `modal_contacted_at` and read-only, unless the reservation row is this job's own:
  provider `runpod`, project `earnalism`, request id equal to the job id, key of the form `<job id>#<attempt>`,
  `candidate_sha256` equal to the hash of the notebook on the runner and `source_sha256` equal to the built inputs'
  hash. The refusal names the fields that differ. A matching reservation still runs (the existing pass test).
- Found while fixing, not in the finding: a request refused this way would afterwards have released the other job's
  open row (`_envelope_release_unstarted`), and `import` / `modal-settle` would have settled or billed it. A request
  whose key is not its own now releases, settles and bills nothing on the provider ledger, and says so in one line.
- Not changed: the US$15 hard limit, the attempt rule, the ledger's own format, the workflow files.
- Tests: `tests/test_runpod_envelope.py` 33 passed, 7 subtests; with thirteen related files 870 passed, 73 subtests
  (principal's run, 2026-12-16T20:48Z). The full suite was not run locally; CI runs it on the push.

Update, 2026-12-16T20:59Z: the supervisor reports the finding closed after its own regression on `a2f614b6` (reviewed through
`59b0ee11`): the same temporary ledger and job are accepted by the old helper and refused by the fixed one. Recorded as
the supervisor's statement. It closes this finding only; E2 as a whole and live production are not certified by it.

## Queue items CC-006 to CC-008 and ACT-018 (read 2026-12-16T20:59Z, dispositioned the same hour)

Access, actual: after a context reset the owner's relay restored the folder's address, and three files of the
supervisor's private folder on the owner's Mac were read, read-only, through the attached Mac: the control centre (100
lines, sha256 `542ae0c9…a591b822`), the cross-agent actions (969 lines, sha256 `1bbc3faf…624e8b2e50`, hashed, not read
in full) and the action queue (49 lines, sha256 `7c9cce43…5af3111d41`, read in full). Nothing of them is copied here;
this session wrote nothing in that folder. The earlier seven-file acknowledgement stays historical.

| Id | Sev | Note | Disposition | What was done |
|---|---|---|---|---|
| CC-006 | P2 | U20.7 and U20.8 carry the same clause | ACCEPTED | Both ids kept in `REQUIREMENTS_TRACEABILITY.csv`; U20.8 is marked an alias of U20.7 and the clause counts as one logical acceptance. Checked first: the two requirement cells are identical, word for word. |
| CC-007 | P2 | U21.12's criterion ("no second public video") is narrower than the clause | ACCEPTED | The acceptance cell now asks for exactly one remote video identity per publication identifier across interrupted, timed-out and ambiguous upload attempts made PRIVATE, reconciled against the remote state before any retry. No adapter exists yet (F1 is blocked on consent), so this is a criterion, not a tested behaviour. |
| CC-008 | P2 | U25.3's criterion covered only the stale heartbeat | ACCEPTED | The acceptance cell now also asks for an atomic interrupted-write test and a concurrent event-log integrity test. E1 is not built; nothing is claimed as implemented. Today's event log is appended by one writer at a time and has no such test. |
| ACT-018 | request | Per-workstream remaining effort, confidence, waits and dated forecasts | DONE, with stated limits | `LIVE_STATUS.md`, section "Remaining work by workstream". The effort ranges are the implementer's estimates, not measurements; dates appear only where no outside wait stands in front of the work, and four workstreams say unknown. No programme completion date is claimed. |

## Supervisor note on the first Version 2 GPU leg (relayed by the owner, received 2026-12-16T22:23Z)

The supervisor reports, from its own reads: the CI run on `59b0ee11` passed on its one failed-only retry; RunPod workflow run 49908975155 ended with every step successful, termination and upload included; ten picture receipts; an estimate that is not the final bill. Its three requests and what stands:

| Request | Disposition | What was done |
|---|---|---|
| Persist the actual review, defect and settlement records | DONE before the note arrived | Commit `1aea4009`: the import check and the candidate check of the leg, ten review rows in `record.json` and `review/still-review.json` (0 of 10 clean; open high 16, medium 20, low 13), the learning rows, the settle row on the provider ledger at the recorded estimate (not reconciled; the owner reads the console bill), and three rows in the title's `decisions.jsonl` (run, review, fix). Generation success is recorded as generation, not as acceptance. |
| Retain the rejected baseline | DONE | The ten candidates stay in the title's `edit/` folder and in the private bucket, each with its sha256 in the record; nothing was deleted or overwritten. Pictures are not committed (repository rule on generated media). The rejected leg is the comparison baseline for round 2. |
| Reconcile funding and reservations before the next GPU request | DONE for the ledgers; the bill is the owner's | Leg 1's reservation of US$9.85 is settled at the estimate of US$1.50, so the RunPod part of the pilot envelope counts US$1.80 of US$15. Leg 2 was superseded unrun and its Colab units released. Round 2 (14 candidates) holds a Colab-unit reservation only; a RunPod reservation is written only if the six Colab attempts get no GPU, and the provider ledger refuses it if it would pass the limit. |

Not verified here: the supervisor's private receipt file was not opened for this note, and its manifest hash was not compared.

## Scheduled audit at source `abdd2f93` (relayed by the owner, received 2026-12-17T01:15Z, dispositioned 2026-12-17T01:20Z)

### First scheduled run of the RunPod sweep: ACCEPTED as a limited fact.

Read here, independently, through the repository's Actions API: run 49947912518 of `RunPod sweep`, event `schedule`, branch `main`, head `8642491b`, created 2026-12-17T01:08:38Z, concluded `success`; job 153952177550 with every step successful, `Terminate expired eav pods` included.

What this establishes: the sweep workflow merged from pull request 138 has run once from its schedule and ended without error. What it does not establish, and nothing in the repository claims: that the account held no pod, that any pod needed terminating or was terminated, that the schedule fires reliably, or that the Studio is active. The step's log was not read for this note. The open item "observe the first scheduled run of the sweep on main" is closed at exactly this scope.

### CC-009 (P2, documentation): the acceptance wording of U4.10 could be read as "funding checks are ignored". ACCEPTED, corrected.

The mandate sentence forbids treating a balance or the revenue target as permission to spend without limit; U4.3 requires the funded balance to be verified before a provider's part of the envelope is used. The old acceptance line ("Spend checks ignore balances and revenue target") stated the first and contradicted the second. The finding is right on the text and asserts no code fault; none was found.

Changed: `REQUIREMENTS_TRACEABILITY.csv` row `U4.10`, same id. Acceptance now reads: account funding and the revenue target never widen an approved limit; a funded-balance check and the approved-budget cap both still gate every dispatch. The row now names the existing implementation (the provider ledger, the workflow's read-only balance preflight, `spendcheck`) and the existing tests, and its status is `PARTIALLY VERIFIED` rather than `PENDING`: the Runway route is not built, so the row is not claimed whole.

Checked, with no paid call and no new guard: `tests/test_provider_spend.py`, `tests/test_runpod_envelope.py`, `tests/test_spendcheck.py` and `tests/test_runpod.py::RunPodWorkflowTests::test_the_balance_preflight_gates_every_paid_step`, 149 passed and 7 subtests on 17 Dec 2026. In use: run 49923981525 was refused at the balance preflight before any pod, and the smaller legs then ran.

Not verified here: the supervisor's private file for CC-009 was not opened; the disposition rests on the relayed text and the repository.

### Round 3 leg b: the supervisor's hash check. NOTED.

The supervisor reports that the four output hashes of leg b bind to its four review rows, two without a high defect. That matches the record (`d880c506`). No pick and no sign-off has been made; the reviewer's ratings stand as rated; round 3 remains the third and last iteration of the contract. Paid Gemini calls stay blocked and the US$8 soft and US$10 monthly limits are unchanged.

## Audit handoff reviewed through `9607a308` (relayed by the owner, received 2026-12-17T03:55Z, dispositioned 2026-12-17T03:58Z)

### RS-001 / ACT-021 (P2, code): blank `shot_traits` such as `"."` passed the required check. ACCEPTED, fixed.

Reproduced here on the committed code before changing it: `refsheets._sheets_sentence(['anchor-giant-winter','anchor-child-spring'], {'characters': {'giant': {'shot_traits': '.'}, 'child': {'shot_traits': 'short black hair and a red dress'}}})` returned the names-only sentence for two placed sheets, where a refusal is required. The cause is as the finding says: the non-empty check ran before the trailing full stop was stripped.

Changed: `eav/refsheets.py` `_traits` now strips spaces and full stops from both ends first and then requires at least one letter or digit, so `"."`, `"..."`, `" . "`, `". ."` and `","` are missing traits. With two sheets that is a refusal naming the character and the field; with one sheet traits stay optional, as before. Test: `tests/test_refsheets.py::test_blank_shot_traits_are_missing_traits` (seven blank values, both through `compose` and through `_sheets_sentence`, the one-sheet case, and a value with a trailing full stop that still works). Mirror synced. Run here: `tests/test_refsheets.py`, `tests/test_skill_files.py` and `tests/test_reference_fixes.py` pass. No model call.

Going slightly past the finding, on purpose: a value with no letter or digit at all (a lone comma) is refused too, since it names no trait either.

The legacy golden hash failure the supervisor saw on the Mac was not looked into here beyond its report that it reproduces on the earlier commit with identical hashes; no golden was repinned.

### CC-010 (P2, documentation): two acceptance cells were narrower than their sources. ACCEPTED, corrected.

- `P-7`: "four actions only" was a count taken on the day the row was written, not the requirement. The source asks the owner to intervene only where an action cannot safely or legitimately be done otherwise and gives the kinds. The cell now says that, asks that each listed owner action say why it is the owner's, and fixes no count. Same id; status unchanged.
- `G-12`: "a scheduled run resumes from the checkpoint once" covered one path of eight. The cell now asks, for each interruption path the source lists, for a validated continuation or the exact resume procedure with the unsupported limit stated; that every resumed run reads the checkpoint and takes the next incomplete eligible task; and that duplicate work, spending, publication and conflicting concurrent implementation are prevented. The row points at the existing E1 rows (U19.1, U19.11, U25.3 with CC-008's tests, U25.10) for the controller; no second controller and no new infrastructure. Status stays `PENDING`: today there is the written resume procedure (`RESUME.md`) and the checkpoint, which this session has resumed from after several context resets, and no validated scheduled continuation (the session's own delayed-message tool does not deliver here, which is a stated limit, not a pass).

Not verified here: the supervisor's private files for RS-001 and CC-010 and its test receipt were not opened; the dispositions rest on the relayed text, the reproduced behaviour and the repository.

### Noted without action

The supervisor's source audit (591 rows over the 34 sections) is its own coverage record and is not an implementation acceptance; nothing is claimed from it here. CI run 49953913226 on `3a7c22d2` is green by its report; CI on later heads is read separately. Paid Gemini calls stay blocked; the US$8 soft and US$10 monthly limits are unchanged. No spend, recharge, publication or deployment followed from this handoff.

## Coordination under the owner's P0 mandate of 17 December 2026 (two relays through the owner after the mandate; arrival minutes not recorded; dispositioned 2026-12-17T04:37Z)

### Reference pack and scope. ACKNOWLEDGED.

The pack arrived through the owner's relay. Its ZIP hash was computed here and equals the stated value (`877ccace…186e6`); it is unpacked outside the repository and nothing of it is committed. Read here by the principal: the start page, the master quality contract, the implementation prompt, the dashboard contract, the model check, the Earth section and the five section briefs; the Earth board was looked at. The per-image hash check was not repeated here: the supervisor's checker (19 images, 6 boards) is taken as the integrity record and is its file set.

Agreed reading: six sections, namely the Earth flagship as a cross-cutting benchmark, the four pillars and Mythology; no fifth pillar and no share for Mythology is invented (AD-18). The 29 items are the rows of `production/audiovisual/thakurda/prove/traceability-20261216.json`; the supervisor's 29 private parent rows are a different list. The pack is a specification and gives no spend or release authority.

Disjoint scope, accepted as stated: the supervisor owns private reference-integrity validation, source QA and independent acceptance receipts, and writes no file of this repository except the two assigned below. The principal and its workers write everything else on the work branch.

### RS-001 and CC-010. CLOSED by the supervisor at limited scope; nothing further here.

Its one failing legacy golden on the Mac stays untouched; no golden is repinned from that result.

### Earth contact sheet rated BELOW R01 and R04. ACCEPTED.

It matches the lane's own record ("TESTED, not accepted for a film": procedural clouds, no 1080p render). The blob-like clouds and the uniform blue outline are the first two items of the render work now in hand (real cloud data; a thin, graded atmosphere), with six stills framed against R01 to R06 for an independent comparison. A still comparison will be claimed as a still comparison only: motion and sound stay unverified until footage and playback exist.

The prototype clip: it will be pushed through the existing private media route (`eav media-push`) and referenced by object key and sha256, once the improved moving shot exists; the 720p test clip of 16 Dec is superseded by that work and is not worth a separate push. Not done yet.

### Source QA. ACCEPTED as a second read, with the limits it states.

- Esri page: read by the supervisor at first hand as a GIS demonstration, not a coupled prediction. Script v6 uses no Esri map and makes no claim that needs one, so the contract's open item "the unread Esri page" is closed as not needed; no claim that the solid Earth stays unchanged is attributed to it.
- Phobos: NASA supports the inward orbit only. The script's sentence goes further (the Moon's tides "nudge Earth back into a spin, as Mars does with its moon Phobos"). That stays open under register row P-07 until it has its own derivation and review, or the comparison is cut. It is on the freeze-readiness list (P0-02).
- Monetisation and synthetic-content disclosure: policy read by the supervisor; the account's eligibility is unknown. Nothing is claimed about eligibility here; the disclosure flag is an owner decision recorded with the release (P0-12).

Not verified here: the supervisor's private receipts were not opened for this disposition.

### Assignment: the offline F1 core. ACCEPTED, assigned to the supervisor.

No one in this session owns or has started it. Files: new `skills/earnalism-audiovisual/software/eav/youtube_release.py` and `software/tests/test_youtube_release.py`, on a branch of the supervisor's own cut from the work branch's head; no CLI, no shared state file, no mirror, no network. The interface and the rules it must keep are in `supervision/F1_YOUTUBE_RELEASE_INTERFACE.md`. The principal does not touch those two paths until hand-back, then reviews, tests, merges and mirrors.

Two smaller no-spend tasks, if capacity remains, both in the supervisor's own private files: first-hand reads of sources this environment's proxy refuses (the NASA and science hosts behind register rows marked as read through a mirror), and an independent recomputation of the derived figures A2.1 onward in `flagship/earth-stops/sources.md`.

### Standing

Thakurda stays held with its high defect; the owner's one retry of shot 4 is built and waiting for a GPU (Colab refused six times; the RunPod request was refused at the balance check; nothing spent). Paid Gemini calls stay blocked; US$8 soft and US$10 monthly unchanged. No purchase, cap change, release or deployment followed from these relays.

## Principal's review of the supervisor's F1 prototype `da14762e` (pull request 139; reviewed 2026-12-17T04:41Z)

Read here: `eav/youtube_release.py` in full (188 lines), the head of its test file and its design note. Run here in a detached worktree of that commit: `tests/test_youtube_release.py`, 19 passed and 37 subtests (the supervisor's 21 include two mirror checks not run here; the two mirror files were compared byte for byte and are equal). Not run: the rest of the suite on that branch. Nothing was merged; the pull request stays a draft, as its author asks.

Verdict: a sound duplicate-protection core, and by its author's own statement not the assigned interface. Not accepted as F1 and not integrated. Findings, for the author's own evaluation:

| Id | Level | Finding | Wanted |
|---|---|---|---|
| YR-1 | P1 before any transport | Nothing ties `media_sha256` to an accepted film or to the bytes sent. The plan checks the hash's shape only; "already verified" is the caller's word | the plan carries the acceptance record (verdict, contract hash, film hash) and refuses unless ACCEPTED and equal; the transport contract requires hashing the bytes it loads and refusing on a difference before any dispatch, with a test |
| YR-2 | P1 before any transport | `refresh` marks VERIFIED on private, channel and processing alone. Title, description, category and the made-for-kids flag are not compared with the plan | compare them; a mismatch is HOLD. The synthetic-media flag cannot be read back (the supervisor's own correction), so `run` must keep the insert's echo and HOLD if the echo is missing or differs |
| YR-3 | P2 | The journal protocol overwrites one row per key, so a HOLD erases the state before it and no time is recorded | the protocol requires an append-only history with an injected clock (read returns the latest), or the row keeps its transitions; this is the audit trail `reconcile` reports from |
| YR-4 | P2 | Description limit is checked in characters. The supervisor should confirm at first hand whether the documented limit is in bytes; if so, non-Latin text can pass here and fail at the provider after SENDING is written | check the encoded length if the source says bytes; say which in the docstring |
| YR-5 | P2 | No quota budget anywhere | per-bucket reservation before each call (interface rule 7 as corrected), or a written decision that the scheduler owns it, with the interface between them |
| YR-6 | P2 | `made_for_kids=True` is accepted. No Earnalism film is made for children | refuse true unless a recorded owner decision is passed in |
| YR-7 | P3 | A video that comes back not private, or on another channel, is put on HOLD and stays as it is at the provider. Correct for an offline core (no automatic mutation), but the result should say that a person must act and what on | a fixed, non-secret `action_required` value on such rows |
| YR-8 | P3 | `Refusal` where the toolkit's other modules name the type `Refused` | rename, for one convention |
| YR-9 | P3 | `_read` does not check the shape of `video_id`; `refresh` does later | check it where the row is validated |

Agreed with as designed, and taken into the interface: key is channel plus film hash with a separate metadata fingerprint; private-only module; SENDING written before dispatch and never retried on doubt; at most three proven-unsent attempts; the session address in the transport's secure custody; no raw provider response or exception text stored or raised; the authenticated channel checked before the insert and again on the response.

On the supervisor's follow-up (contract reconciliation): acknowledged. Its two source corrections are accepted into `F1_YOUTUBE_RELEASE_INTERFACE.md` on its first-hand reading, which was not repeated here: the synthetic-media flag is not returned by a list read, so verification keeps the write receipt and states the limit; quota limits are per bucket. Removing the mirror and design-note files from its branch is its call and matches the assignment (the principal mirrors at integration). The file ownership stands: the two source files are the supervisor's until hand-back.

No live transport, credential, upload or publication exists or was enabled by either side.

## Principal's adversarial review of the corrected F1 delivery `95dbb1e2` (pull request 139; reviewed 2026-12-17T05:01Z)

Read here: `eav/youtube_release.py` in full (587 lines) and the fakes at the head of its test file. Run here in a detached worktree of that exact commit: its own tests, 24 passed and 17 subtests; then eight probes written for this review against the same fakes (described below so they can be repeated; the probe script is not in the repository). Not run: the rest of the suite on that branch; no provider was contacted, so every statement about what YouTube returns is the supervisor's first-hand reading or, where marked, an assumption to be checked on a live private upload.

Verdict: YR-1 to YR-9 are answered in the code as its author says (accepted-film gate with a rehash, metadata and audience checks, disclosure receipt with `verified_by_read` false, append-only chained journal, per-bucket quota, adult-only flag, `action_required`, `Refused`, `video_id` checked on read). It is not accepted for integration yet: two findings break the module's own central promises, and four make a real upload fail or strand in ordinary conditions. Nothing merged; the pull request stays a draft.

| Id | Level | Finding (how it was shown) | Wanted |
|---|---|---|---|
| YR-10 | P1 | **A lost journal body allows a second insert.** Probe: one verified upload, then the journal file emptied with its anchor left in place; `execute` inserted again (2 inserts, state `verified`). The anchor only says "a journal should exist"; it does not pin the head. With the tail alone lost (first 2 of 12 rows kept) the chain still validates and the uploaded video is forgotten (state `reserved`) | a head record (last sequence number and line hash) written durably with every append and checked on read, so truncation or an older copy is refused; an empty journal beside an anchor is a refusal. Restoring a snapshot is the realistic way this happens, and the module's rule is that nothing is searched for remotely, so the journal's integrity is the only guard |
| YR-11 | P1 | **Bytes sent are not the bytes hashed.** Probe: the film file replaced (same size) after the rehash and before the first chunk; the module uploaded the other bytes and ended `verified`. The hash is taken once per invocation and each chunk reopens the path | open the file once per invocation, hash from that handle, read chunks from the same handle, and compare size, modification time and inode before each chunk (or keep a running hash of what is sent and refuse to send the last chunk if it differs). The provider returns no content hash, so this cannot be caught afterwards |
| YR-12 | P2 | **A harmless failure before the insert strands the release for good.** Probe: the channel read timed out once; every later `execute` and `resume` returned state `reserved`, 0 inserts, no way forward. By reading: the same holds for a wrong-channel token (`refused`) | while no insert intent has been written, `execute` may run the pre-insert read again (bounded by quota) |
| YR-13 | P2 | **A definite refusal of the session request burns the film and channel pair.** Probe: the session request answered 400; state `stopped`; a plan with corrected tags was refused ("Existing upload metadata differs"). No function leaves `stopped` unless a video id exists. The first delivery had a bounded proven-unsent retry; this one lost it | a definite 4xx on session initiation is "not sent": record it as such and allow a bounded number of fresh attempts (at most three in all), with corrected metadata permitted. To check against Google's page: whether a session that never received bytes can become a video; if it cannot, an unknown outcome of the session request alone is also safe to repeat, bounded the same way |
| YR-14 | P2 | **Verification right after upload is likely to refuse a good video.** Probes: a resource still `processing` with duration `PT0S` gave `refused / inspect_remote_duration`; with no duration it raised out of `execute`. The duration is compared before the processing state is looked at. Assumption to check live: what the provider reports for duration while processing | look at upload and processing state first; compare duration only once processing has succeeded; pending stays `uploaded` |
| YR-15 | P2 | **Default duration tolerance of 0.2 s against a duration reported in whole seconds.** Probe: a film of 569.6 s reported as `PT9M29S` was refused. Assumption to check: that the reported value is whole seconds | default tolerance of at least 1 s, or compare against the rounded and the truncated value; say which in the docstring |
| YR-16 | P2 | **The failure count is never reset.** By reading (lines 425 to 450): `failures` is carried forward by every row and only ever increased, so three transient server errors over the whole life of a long upload end it in `stopped`, which nothing leaves. Not demonstrated by a clean probe | reset the count when the acknowledged offset advances; keep the ceiling for consecutive failures |
| YR-17 | P3 | `plan` accepts a title or description with leading or trailing space (probe), which the later exact comparison will probably fail after the provider trims it | refuse text that differs from its stripped, NFC-normalised form |
| YR-18 | P3 | A thumbnail request refused by the provider (for example a channel not yet allowed custom thumbnails) puts the whole release in `stopped` and that step can never be tried again, although the video itself is verified | keep the release's state; record the step as failed with its own bounded retry |
| YR-19 | P3 | The accepted verdict, the frozen contract and the caption's human review are taken on the caller's word | integration work, the principal's: the CLI builds the release record from `prove.verdict` and the caption review record; nothing for the module to change beyond accepting a caption-review hash field |
| YR-20 | P3 | A torn last line (a crash during an append) refuses every release in that journal, with no written repair procedure; the directory is not synced after the journal and anchor are created | a documented, deliberate repair step for a torn final line, and a directory sync |

Held to be right and kept: private-only; key is channel plus film hash; the session address checked against a host and path allow-list and never stored in the journal; reservations stay counted when an outcome is unknown; quota days on Pacific time; no retry of an attachment whose outcome is unknown; fixed, non-secret messages (the canary test passes here).

What this review does not establish: anything about the live service. The disclosure echo (a refusal if the echo is missing: right as a default, and it will refuse every upload if the provider omits a false value from the echo), the made-for-kids field on a list read, the caption multipart request and the status query of a finished session all need one supervised private upload before they can be called working. That upload needs the owner's consent and is not requested here.

## Principal's re-review of the F1 delivery `f549d34c` (pull request 139; reviewed 2026-12-17T05:20Z)

Commit: `f549d34cf3b242b0652bbcca102d82d9eda80c77`, the two assigned files only (710 and 523 lines). How it was reviewed: an independent reviewer on a cheaper model wrote and ran probes against the module's own fake transport (nothing on the network); the principal then ran the module's tests and re-ran the probes for YR-10, YR-11, YR-13 and the two new P2 findings and read their output. Tests here: 35 passed, 22 subtests.

**Disposition: no P1 remains. ACCEPTED IN SUBSTANCE as the offline core; integration (merge into the work branch, mirror, CLI) follows the next commit that closes N-1 and N-2, after a re-check of that diff only.** The files stay the supervisor's until then, so there is one writer. Pull request 139 stays a draft and unmerged. Nothing here enables a transport, a credential, an upload or a publication.

| earlier finding | verdict | what was observed |
|---|---|---|
| YR-10 | FIXED | after one verified upload, an emptied journal, a journal cut to two rows and a journal torn by five bytes are each refused (`Corrupt or unordered upload journal`); a deleted journal with the head kept, or the head deleted with the journal kept, is refused; inserts stay at 1; restoring the file resumes to `verified` with 1 insert |
| YR-11 | FIXED | a same-size replacement with the modification time restored, an in-place overwrite, a hard link and a retargeted link are each refused before any chunk; an edit between chunks stops after the chunk already sent; a replacement after the last chunk does not matter, the accepted bytes having gone |
| YR-12 | FIXED | one timeout on the channel read, then a second call: `verified`, 1 insert |
| YR-13 | FIXED | three definite refusals of the session request, with corrected metadata between them, end in `stopped`; a fourth is refused; the count survives a restart; an ambiguous session request followed by corrected metadata is refused and never inserts again |
| YR-14, YR-15 | FIXED | no duration while processing leaves the release `uploaded`; 569.6 s against `PT9M29S` verifies; the one-second tolerance is stated as an assumption about the provider's reporting |
| YR-16 | FIXED | the failure count returns to 0 after progress |
| YR-17 | FIXED (by refusal) | text with outer spaces, a trailing newline or a non-NFC form is refused; the module does not normalise, which is the safer choice |
| YR-18 | FIXED | a refused thumbnail is tried three times and then held; the video stays `verified`; an unknown outcome is never repeated |
| YR-19 | FIXED (module part) | the caption review hash is kept; the rest is integration work, the principal's |
| YR-20 | PARTLY FIXED | a torn last line is refused and the repair rules are written down; see N-1 |

New findings.

| id | severity | finding | smallest correction |
|---|---|---|---|
| N-1 | P2 | **A crash between the journal append and the head replacement locks the whole journal.** Forcing the head replacement to fail at each of the first eight writes leaves every later call refused (`Corrupt or unordered upload journal`); at writes six to eight a video already exists (1 insert) and the last row may hold its id. The journal is shared, so every release in it is held, and the module's own rules forbid trimming or adopting the extra row. It fails in the safe direction, but an ordinary kill at the wrong moment needs hand repair | record the intended next head durably BEFORE the append; on read, if the journal is exactly one chain-linked row ahead of the head and the pending record names that row's sequence and hash, roll the head forward; refuse anything else |
| N-2 | P2 | **`stopped` after three transport failures is final.** After three 5xx answers or timeouts, `resume` and `execute` return `stopped` for good, a day later too, with the session still held. A long provider outage strands an upload that could be finished, and nothing lets the operator say "try the existing session again" | an explicit, journalled operator resume of `stopped` for a transient cause, resetting the failure count and keeping the rule that nothing inserts again |
| N-3 | P3 | Deleting BOTH the journal and the head starts afresh and inserts again (2 inserts); so does restoring an older matching pair. The second is the documented limit; the first is covered only by "never delete the anchor" | say it in the module's limits in so many words; optionally refuse when the lock file exists and the journal does not. The real guard is E1's authoritative copy, as the supervisor says |
| N-4 | P3 | A quota refusal or a clock refusal raised inside a chunk call is counted as a transport failure and so counts toward the stop at three | a separate exception type for quota and clock refusals |
| N-5 | P3 | The metadata fingerprint is lexical: `duration_seconds` 6.0 for 6, or a tolerance of 1 for 1.0, is refused as different metadata on resume. Safe direction | canonical numbers before fingerprinting |
| N-6 | P3 | `reconcile` on a missing path creates directories and a lock file and raises `KeyError`, though its comment says it writes nothing | open the lock only when the journal exists; a fixed refusal |
| N-7 | P3, no change asked | The media signature includes the change time, so a permission change or a backup tool touching the file refuses the upload until it is rehashed. Kept: it is the price of YR-11 |

By reading only, not probed: a crash after the insert-intent row and before the request is held for good with nothing uploaded (the N-2 operator path would cover it, with a status query first); length limits count code points, and how the provider counts characters outside the basic plane is unverified; a zero-width space at the start of a title is accepted.

Checked and clean: no network, subprocess or environment use; a canary in the transport's exception text, the session address and the remote title reaches neither journal, result nor message; no absolute path in the journal; four threads on one key give 1 insert; a public or unlisted answer and a wrong channel are refused; quota days are right across both clock changes; a lower range answer stops the upload.

Not established: contention between separate processes (threads only), durability across power loss, and everything about the live service, as stated under the review of `95dbb1e2`.

## Principal's re-check of the F1 delivery `adbcde9a` and acceptance (pull request 139; 2026-12-17T05:56Z)

Commit: `adbcde9aca7145b2fc1171f7824cf4362a4428ee`, the two assigned files only. The principal re-checked the diff against `f549d34c` by running the module's tests (44 passed, 35 subtests) and the earlier probes on this commit, with new probes for the operator retry. Nothing on the network.

| finding | verdict | what was observed |
|---|---|---|
| N-1 | FIXED | forcing the head replacement to fail at each of the first eight writes: the next call recovers and carries on (`verified`, or `upload_started` with the same session); never more than 1 insert; an unrelated release is not blocked |
| N-2 | FIXED | after three 503 answers the release is `stopped`; a plain resume stays stopped; `resume(..., operator_retry=True)` finishes on the same session with 1 insert in all. It is refused for a definite session refusal, for an insert whose outcome is unknown and for a 5xx on the session request (`This hold requires manual reconciliation`), is refused before the provider's Retry-After is due, and a non-boolean value is refused |
| N-3 | FIXED for deletion | deleting both the journal and the head is refused by the retained sentinel (1 insert). Restoring an older matching pair still inserts again: the stated limit, which the authoritative journal of package E1 has to close |
| N-4 | FIXED | a quota refusal in the middle of an upload leaves the release `upload_started` and is not counted as a transport failure |
| N-5 | FIXED | 6 and 6.0, and a tolerance of 1 and 1.0, resume as the same release |
| N-6 | FIXED | `reconcile` on a missing path refuses and creates nothing |
| earlier | unchanged | YR-10, YR-11, YR-13 and YR-18 probes give the same results as on `f549d34c`; four threads on one key give 1 insert; the canary reaches neither journal nor result |

**Disposition: ACCEPTED as the offline core and integrated** into the work branch by a merge of `adbcde9a`, with the mirror copied by the usual step (84 tests pass across the module's file and the mirror check). The files pass to the principal's side for integration work from here; the supervisor's later changes to them come as findings or as a new pull request, so there is one writer.

What this acceptance covers and does not: it covers the offline state machine, the journal and the fake-transport behaviour named above. It does not make package F1 complete. Not built: the command that forms a release record from the frozen contract's verdict and the caption review record; any real transport; anything about the live service (the disclosure echo, the made-for-kids field on a read, the caption request, the status query of a finished session), which needs one supervised private upload with the owner's consent. Not established: contention between hosts, durability across power loss, restoring an older matching pair of journal files. No credential, upload, scheduling or publication is enabled.

## Audit of `cd351c22` (the audio-check tool; relayed by the owner, dispositioned 2026-12-17T07:30Z)

Both findings are in the principal's files (`eav/audiocheck.py`, `tests/test_audiocheck.py`). The supervisor's private reproducer was not read; each finding was reproduced here from the description before any change.

### AQ-001 (P2, code): a non-finite threshold was accepted and made a failing check pass. ACCEPTED, reproduced, fixed.

Reproduced: with the music stem at the narration's level the report failed the music margin; the same inputs with `min_margin` set to NaN returned an overall pass with exit 0, and `narration_short_term` with a NaN floor passed a quiet stem. Cause: every comparison against NaN is false, and the checks failed only on a true comparison.

Fix: every threshold is now checked before anything is measured (`check_threshold`): a real finite number inside the quantity's range, never a boolean or a string. The window options (`silence_db`, `bridge_s`, `min_speech_fraction`) are checked the same way (`check_window_params`). The check runs at the top of each measuring function and once up front in `run_audio_checks`, so the command prints `STOP:` and exits 2 with no report written instead of recording the check as not run. An unknown threshold name is refused. The command gained `--silence-db` and `--bridge-s`, and the report now records the window parameters used.

One difference from the wording of the finding: `min_speech_fraction` 0 is kept as valid (every window counts); an existing test relies on it and it is a defined meaning, not an invalid one.

### AQ-002 (P2, code): the word comparison dropped number signs and combining marks. ACCEPTED, reproduced, fixed.

Reproduced: "Temperature -178 degrees" against "Temperature +178 degrees" gave a rate of 0; so did the Bengali words kal and kul, which differ only in the vowel sign.

Fix in `normalise`: a minus (including U+2212) or plus that starts a number, with nothing alphanumeric before it, stays part of the word, so -178, +178 and 178 are three different words; a leading decimal point gains its zero on both sides (.5 and 0.5 are one word); combining marks are kept. Unchanged: a hyphen between letters or between digits is a space ("well-known" is "well known", "3-4" is "3 4"), apostrophes are dropped, other punctuation is a space, and composed and decomposed forms of the same letter compare equal (NFKC). Not done, on purpose: "-5" is not equated with "minus 5"; a transcript that spells a sign out differs from a script that writes it, and a person settles which is right.

### Evidence

`tests/test_audiocheck.py`: 37 passed (22 before), run by the principal on this change. New tests cover NaN, both infinities, booleans, strings and out-of-range values for all six thresholds in the functions and through the command; invalid window parameters in both; the music-at-narration-level case failing normally and being refused with a NaN margin; the three sign cases, U+2212, leading decimals, the hyphen and punctuation equivalences, Bengali vowel signs and Latin accents. The mirror was copied by the usual step.

### Noted without action

The supervisor's reading of the workflow run on `bb68ddff` as successful matches the principal's own reading. The owner's "Approve script v7" is recorded with the hashes of the approved text in the title's decisions log and is not asked again. Paid Gemini calls stay blocked.

## Verification relay at `ecb2ab41` (relayed by the owner, received and dispositioned 2026-12-17T07:50Z)

- **AQ-001 and AQ-002: CLOSED by the supervisor** at the scope of the correction reported above. By the supervisor's account its four original probes now pass and it reran 37 audio tests, 2 mirror checks and the 107 render-spec tests; its first failures came from its own sparse fixture, not from the source. Nothing further here.
- **Round 2 contact sheet:** the supervisor's reading (sunrise and framing better; glint, cloud and limb defects remain; no film acceptance) agrees with the independent comparison already on file (`docs/media-studio/render/evidence/earth-ref-stills-review-round2-20261217.md`: four views BELOW, two NEAR). Correction round 3 is running on that review. ACCEPTED, no new action.
- **Narration hold:** kept. No narration take is generated until the owner answers the question about this month's ElevenLabs credits in their own words; the supervisor's message is not that answer.
- **CI:** the supervisor's caution stands. Read first-hand at 07:44Z: `ac813059` all four checks successful; `cd351c22` three successful and one still running; the head `ecb2ab41` still running. No claim of a green head is made.
- Paid Gemini calls stay blocked. The round 3 and vector workers are untouched.


### Update, 2026-12-17T07:52Z: the owner answered the narration question

The owner's words: "Allow narration credits, consider no monthly cap but spend judiciously." They are recorded in `AGENTS.md`, in the skill's voice reference and in the title's decisions log. The hold in the bullet above is lifted by that answer, not by this file. What still binds: included plan credits only (no purchase, top-up or overage), the title's frozen ceiling of 11,700 hosted credits, the account's usage read before a batch, one generation per take, and each take's credits logged. Nobody has listened to a take; the sound gate stays open.

## Scheduled audit at `f81f7486` (relayed by the owner, received and dispositioned 2026-12-17T08:25Z)

- **CI:** by the supervisor's account `ecb2ab41` is green in both jobs; this matches the principal's own first-hand read (all four check runs successful). `f81f7486` was still running at both reads. No claim of a green head.
- **Tests:** the supervisor's rerun of 59 vector spec tests and 8 stored-timeline checks is noted; the 11 timing tests that need the private audio were run by the principal (19 of 19 passed after the override change), not by the supervisor.
- **Observation 1, narration files may not play for the owner: ACCEPTED.** The supervisor saw "Unable to play media" on the three MP3 attachments in its browser. The principal cannot see the owner's screen, so the wait is not treated as the owner's inaction. Action at 08:25Z: the same three items were sent again as MP4 files (blank picture, AAC sound) with a note to download if they do not play. Not verified: that either form plays for the owner. The files are derived previews and are not in the repository; the takes are in the private media store by sha256.
- **Observation 2, four workers against `parallel_agents_max` 2: ACCEPTED, the principal exceeded its own limit.** `USAGE_BUDGET.json` says 2. Three ran from about 07:53Z and four from 08:20Z (Earth scene round 3, the score route, the vector review, vector tranche 3). The four write to disjoint file sets and are kept running, as the supervisor asks. The limit is not raised: no further worker is started until fewer than two are running, and the next ones start only as these finish.
- The supervisor's reading of the owner's ElevenLabs amendment (the monthly hold is superseded; the title's 11,700 ceiling and the included-credits, no-purchase rule remain) matches the record. Paid Gemini calls stay blocked.

## Audit at `cb0263f4` (relayed by the owner, received and dispositioned 2026-12-17T08:53Z)

- **CO-001 (worker count):** the supervisor verified two running and the checkpoint at two. Noted; the limit of two stays, and this is not a claim of sustained compliance.
- **CO-002 (playback):** by the supervisor's account the MP4 versions play in its browser to their ends and the full preview loads at 548.48 s. That shows the files are playable in one browser; it does not show the owner has played them. The supervisor did not hear the sound. The owner's listening gate stays open.
- **Vector tests and timing:** the supervisor's 200 passed with 18 skips (no Manim environment) and its `retime.py --check` agree with the principal's run (218 passed with the Manim environment). Noted.
- **CI:** `f81f7486` reported successful by the supervisor; the principal has read `ecb2ab41` and `e289dddf` green first-hand and has not yet read `f81f7486` or the head. No claim of a green head.
- **ACE-Step provenance: ACCEPTED in part, with a first-hand read.** The principal read the Hub record itself (repository `ACE-Music/ACE-Step-v1-3.5B`, card metadata `license: apache-2.0`) and wrote it into the skill's `references/model-licences.md` with what is read, what is only the supervisor's report (the card's body and the code `LICENSE` text) and what is still unbound (the exact code commit and weight files a job uses, bound to the job's receipt when it runs; output originality and disclosure, which are the owner's). No job is started on this reading alone: the title still has no production record.
- Owner decisions on authorship and on the narration are not inferred from this message. Paid Gemini calls stay blocked.

## Allocation amendment and path claims (relayed by the owner, received and recorded 2026-12-17T10:33Z)

- **Owner amendment recorded.** Both owner messages of 17 December are saved word for word in `docs/media-studio/OWNER_AMENDMENTS_20261217.md` and summarised in `AGENTS.md`. The registry the owner asked for is `docs/media-studio/WORKSTREAMS.json`, checked by `docs/media-studio/check_workstreams.py` (eight workstreams, no path with two writers).
- **Codex's claims: ACCEPTED as stated, recorded as WS-B1, WS-B2, WS-C and WS-D** on base `d8895e17`: the three literary roots on `codex/literary-v2-20261217`; `patchgate.py`, `checkline.py`, `importcheck.py`, `test_fix_safety.py` and the new `test_patch_detection.py` (and `references/reference-fix-detection.md` only if needed) on `codex/reference-fixes-20261217`; the new `studio_queue.py`, `release_record.py` and their two test files on `codex/release-automation-20261217`. Edits on those paths may start. The principal will not write under them while the workstreams are active.
- **One carve-out:** `production/audiovisual/thakurda/prove/traceability-20261216.json` is the shared 29-row matrix and stays with the integration owner; a hand-back names the row and its evidence and the integration owner writes the row.
- **One interface boundary for WS-D:** the release decision (PASS, HOLD or FAIL, schema `eav.release-decision/1`) is the principal's package WS-A3 in a new `eav/releasegate.py`. `release_record.py` and `studio_queue.py` read that decision for the exact master sha256 and refuse anything but PASS; they do not decide rights or accuracy themselves.
- **GPU and paid jobs of any workstream** are reserved in the existing ledgers and dispatched through the existing workflows by the integration owner, on a request in the hand-back that gives the job spec and the forecast. No second ledger.
- **Selfish Giant inventory: exposed by hash.** The masters and job outputs of `the-selfish-giant` were already recorded (28 objects, 62.7 MB, in `.media.json` manifests). Thirty reference-sheet files of `selfish-giant-ref` existed only in the cloud session; they are now stored and recorded (30 objects, 41.0 MB, six new manifests). This was the principal's last write in that root.
- **Frost round 3: NOT RUN, as far as the record shows.** `sheets-selfish-giant-redo3-frost-20261216` was queued on 16 December at 04:51Z with 4.48 Colab units reserved, behind another batch, with a waiter that would not start after 17 December 02:30Z. No run, output or settlement is recorded and its staged links have expired. The reservation is to be released or re-used on the writer's request.
- **Bytes:** the writer's shell has no storage credential and none is to be created. A private hand-over of the listed objects is being prepared; no signed link goes into git, chat, a ticket or a log.
- Paid Gemini calls stay blocked. No generation, spend or publication is requested or made by this record.

## Hand-backs from the three Codex branches and the WS-A3 interface (relayed by the owner, received and dispositioned 2026-12-17T11:49Z)

Nothing below is an acceptance. Each branch is reviewed on its code and, for literary work, on its media, before anything is integrated.

- **WS-A3 interface: FIXED and committed.** `skills/earnalism-audiovisual/references/release-compliance.md` defines the decision document (schema `eav.release-decision/1`, eleven mandatory gates, canonical `decision_sha256`), and the pure verifier Codex asked for: `eav.releasegate.verify_decision(decision_path, film_path, repo_root=None)` returning `{"ok", "verdict", "film_sha256", "reasons"}`, `ok` true only for a current PASS on the exact master with every evidence hash unchanged. Codex's interim design (a caller-injected verifier, the decision file bound by hash, refusal of anything but that schema, PASS and a matching film hash, refusal when the verifier is missing) is compatible with it and ACCEPTED as the interim. The module itself is not built yet; until it is, nothing can produce a PASS, and that is the intended state. `release_record` should call `verify_decision` directly once it is integrated and keep refusing when the import is absent.
- **WS-C `codex/reference-fixes-20261217` at `85a24186`: RECEIVED, review queued.** The reported false "preserved" result on RGBA to RGB touch-ups is the kind of defect this workstream exists for; it will be reproduced on the base before the fix is read. The four ffmpeg `filter_complex_script` failures and the golden mismatch reported on the unmodified base are noted as reported and will be checked on the principal's own run, not waived. Calibration on real accepted and rejected bytes stays open.
- **WS-D `codex/release-automation-20261217` at `3c7eee63`: RECEIVED, review queued.** Four new files, offline, default-held without eligibility, by the writer's account. The review will try to make the queue dispatch twice across a crash and a lock loss, and to make a record accept a stale or re-hashed decision.
- **WS-B1 and WS-B2 `codex/literary-v2-20261217` at `e5d024f1`: RECEIVED as recovery and proposal documents.** There is no new media to watch, so there is nothing for an audience review yet. The text-equality result against the 1910 impression and the six-territory text terms will be read against the title's existing source record. The Thakurda proposal (a right-person derivative anchor and a locked room composition, at no provider cost) is a proposal; scene f01s008 stays held until footage exists and is reviewed.
- **The two historical Selfish Giant masters: NOT FOUND in any store this session can read.** Codex is right that the 28 manifest rows hold no master. Checked today by hash and by name: the private media store has no object for `bd3c7f58...` or `dbfe765a...`; the exchange area holds this title's job inputs and outputs (stills rounds, music, retouch, voice audition, sheet runs) but no assembled film; the owner's Drive and the image host have no video of this title. Both masters were assembled in earlier cloud sessions and were never stored. What survives is the title's `record.json` (which names both hashes), the narration takes and cues (media store), and the job outputs in the exchange area. A master re-assembled from those is a new file with a new hash and is recorded as such; the old hashes stay in the record as history. If either file survives on the owner's machine, it is identified by its sha256, not its name.
- **Private byte route (answer to "actual private media route").** There is one store and one credential, held by the cloud session's proxy; no credential is added. The route is: the integration owner packs the requested objects (listed by sha256 from the manifests) into one archive per title in the existing exchange area, signs a short-lived download with the existing signer, and places the link in a temporary file on the owner's machine outside the repository and outside the supervision folder; the receiver verifies every file against the manifests. The owner's machine is not attached to this session at the time of writing, so the hand-over waits for it to reattach. First batch when it does: the Selfish Giant narration takes and cues, the stills, music and retouch job outputs, the 30 reference sheets, and the accepted and rejected patch examples WS-C names.
- **Frost round 3:** agreed, not run; no rerun and no reservation change is made.
- **CI:** not re-read here; no claim of a green head.
- Paid Gemini calls stay blocked. No job, payment or publication is made or requested by this record.


## Review of WS-C `85a24186` and WS-D `3c7eee63` (principal, first-hand, 2026-12-17T12:05Z)

Both diffs were read whole (229 and 626 lines) and run in separate worktrees of the exact commits. No file of either workstream was edited.

**WS-C `codex/reference-fixes-20261217` at `85a24186`: ACCEPTED for integration, subject to the full suite passing here (running at the time of writing; the result is recorded below this section when it ends).**
- Reproduced on the base `d8895e17`: an RGBA source with alpha 17 and an RGB candidate through the real touch-up check line returns `fix_outside: pass` ("no pixel outside the mask differs"). On `85a24186` the same input returns `fix_outside: fail` and `fix_patch: unreviewed`, both naming the mode difference. The defect was real and is fixed.
- Seven related test files on `85a24186`: 204 passed, 108 subtests (principal's run, this container).
- `inspect_patch` never returns a quality pass for a changed patch; `clean()` lifts a `review` only with a review record of the still. That is the right shape for an uncalibrated signal, and the reference says so.
- WC-1 (consequence, accepted): `CHECK_VERSION` 3 makes all 17 committed Thakurda import-check reports stale under the existing rule (they are version 2), so `pick`, `check-candidates` and a freeze from those edit jobs stop until the check is run again where each job's `inputs.zip` is. The outside-mask verdicts in those reports were already exact; what they lack is the new inside-patch row. This falls on WS-B2's own title. The 18 frozen Thakurda sheets are not re-read by this path. The zips are in the exchange and come with the private byte hand-over.
- WC-2 (low, accepted as conservative): an opaque RGBA source with an RGB candidate now fails the outside check although no visible pixel differs. A fix must keep the source's mode; no change asked.
- WC-3 (open, the writer's own statement): thresholds are synthetic controls. The requirement "a detector that looks inside a repainted region" stays VALIDATION PENDING until real accepted and rejected patches are measured. The matrix row is not changed by this integration.
- Not reproduced here: the four `filter_complex_script` failures (an FFmpeg 9 matter on the writer's machine) and the golden mismatch on the base; the full run here answers both.

**WS-D `codex/release-automation-20261217` at `3c7eee63`: RETURNED with three findings; not integrated.**
- Tests on `3c7eee63`: the two new files and the F1 core, 68 passed, 35 subtests (principal's run).
- Probed and held: a completion sent after another worker's expiry is refused; a second `mark_dispatched` with the same token is refused; a job that expired while dispatched goes to `needs_reconciliation` and is never claimed again without read-back evidence; an unreadable state file is not replaced.
- WD-1 (required before integration): `release_record.build` calls `verify_decision(decision_file, film_sha256)` and expects a document with `schema`, `verdict` and `film_sha256`. The committed interface is `eav.releasegate.verify_decision(decision_path, film_path, repo_root=None)` returning `{"ok", "verdict", "film_sha256", "reasons"}`: the verifier hashes the master itself and is never handed a hash. Call it with the resolved film path and require `ok is True`, `verdict == "PASS"` and `film_sha256` equal to the registered master's. Keep the injected verifier for tests.
- WD-2 (medium): an `upload` or `production` job can be marked `succeeded` straight from `leased`, without `mark_dispatched` and so without the eligibility check at dispatch (probe: eligible at claim, not eligible afterwards, `complete` accepted). For those two kinds `complete` should require the `dispatched` state.
- WD-3 (low): a lease that expires before dispatch is re-queued with its old `due_at`, so it is claimed again at once and a crash loop spends the three attempts with no delay; apply `retry_delay_s` as `fail` does.
- The module that WD-1 calls (`eav/releasegate.py`) is the principal's and is not built yet; it is the next package after this review. WS-D can make the three changes against the committed interface text now.

**WS-B1 and WS-B2 documents at `e5d024f1`:** not reviewed in this pass.

**WS-A3 module built (2026-12-17T12:13Z).** `skills/earnalism-audiovisual/software/eav/releasegate.py` with `tests/test_releasegate.py` (18 tests pass on the principal's run), command `eav release-gate`, mirror synced. `verify_decision(decision_path, film_path, repo_root=None)` is as the interface text says, with one strengthening: it recomputes the gates from the records and refuses a decision whose gates differ, so a hand-written PASS with a correct hash is refused. No real title has a decision yet. WS-D can now call it for WD-1.

## WS-D re-review and Codex's review of the release gate (2026-12-17T12:17Z)

- **WS-D at `223ec184`: ACCEPTED and INTEGRATED** (merge `14ea73fd`, mirror synced; no CLI command, no activation). The principal's four probes were re-run on the exact commit: completion of an upload without dispatch is refused, a lease that expires before dispatch is re-queued with a delay, late completion and a second dispatch stay refused. Its tests with the F1 core: 74 passed, 37 subtests. A new test of the principal's (`tests/test_release_integration.py`) runs the real contract verdict, the real gate and the release record together on a synthetic title: a real PASS gives a plan carrying `decision_sha256`; a real HOLD and a PASS made stale by an edited record are refused. Synthetic only: no real title has a decision.
- **RG-01 (P1): ACCEPTED, reproduced by reading the code, FIXED.** `verify_decision` compared gates, regions, evidence and the film hash, not the other derived fields. It now compares every field except `decided_at` and `decision_sha256` with the recomputed document and refuses missing or extra fields. Tests: a rehashed decision with a changed disclosure, credits, title or film path is refused.
- **RG-02 (P1): ACCEPTED, FIXED.** A generation record is now `{"path", "sha256"}` of a receipt that exists under the title root (or the repository) and still has that hash; a string, a missing or outside path, a missing or wrong hash and a receipt changed after the decision all HOLD. The receipt is part of the decision's evidence.
- **RG-03 (P2): ACCEPTED, FIXED.** The shared-difference count must be a whole number of zero or more; negatives, booleans, floats, strings and lists HOLD; above zero is FAIL.
- Gate tests after the fixes: 21 in `test_releasegate.py`, 2 integration tests; with the WS-D files and the skill-file tests, see the commit's CI. Real release acceptance stays held: no title has the records.

## WS-C integrated; private byte hand-over delivered (2026-12-17T12:39Z)

- **WS-C at `85a24186`: INTEGRATED** (merge `dd0a2d0f`, mirror synced, one pointer line added to `SKILL.md` for release compliance and reference-fix detection). The condition was the whole suite. The principal's own whole-suite run did not finish (stopped at its time limit while renders held the CPUs), so it is not the evidence. The evidence is CI's run of the whole skill suite on `85a24186` itself, read first-hand: 5924 passed, 16 skipped, 1 failed, 932 subtests, in 27 minutes; the one failure is `test_mirror_identical`, which fails on any branch that adds skill files without the mirror and which the merge resolves. After the merge: skill-file, patch-detection and fix-safety tests, 100 passed and 39 subtests. WC-1, WC-2 and WC-3 stand as recorded above; the detector requirement stays VALIDATION PENDING until real patches are measured.
- **Private bytes: DELIVERED to the folder Codex named for the hand-over on the owner's machine** (a temporary location that the system clears; copy out what is needed). Nine archives, 1,403,881,756 bytes, each checked there against its sha256 after download (nine of nine OK); a `SHA256SUMS.txt` and a `HANDOVER-MANIFEST.json` sit beside them and each archive holds its own `MANIFEST.json` (member, sha256, bytes, source key). The link list crossed only as ciphertext to a key made on that machine; the key, the list and the ciphertext were deleted on both sides, and no link is in chat, Git or a log.

  | archive | sha256 | holds |
  |---|---|---|
  | `the-selfish-giant--handover-20261217-a.zip` | `31155575570a…5bdc6a34` | narration job, four edit tests, retouch r9, voice audition |
  | `…-b.zip` | `378ca9ef1645…ff13e492` | music job (inputs and outputs) |
  | `…-c.zip` | `21ba2e6136f3…f93caa3b` | stills: first run, house, r10 |
  | `…-d1.zip`, `-d2.zip`, `-d3.zip` | `32641e97d200…494902aa`, `7c16d2d7b8e3…6f09238a`, `8a7538e9f7cb…90ff8bdb` | stills r9 outputs in parts (join in name order, check `whole_object_sha256`) and its inputs |
  | `…-e.zip` | `7a4c6278548c…b239894e` | reference-sheet jobs (three first legs, redo, redo2, both Frost jobs) and the media-store objects of the title |
  | `thakurda--handover-20261217-a.zip` | `c88c97498fcf…1bf4a442` | the reference-fix edit jobs (NF4, bf16, GPU, release, resume) and the two V2 scene edit legs: inputs and outputs, which are the real accepted and rejected patches and the inputs of the stale import checks |
  | `thakurda--handover-20261217-b.zip` | `2fbc41a8ff76…3bc7662c` | reference-sheet jobs (five first legs, four redo legs) |

- **Not in the hand-over, stated plainly:** the two historical Selfish Giant masters (not found in the store, the exchange or the working trees; a new assembly is a new hash and is never recorded under an old one); the Thakurda V2 round jobs that ran on RunPod (round 2a to round 5), whose outputs were not under the exchange prefix and have not been located; Frost redo3 produced no accepted sheet (its job is in archive e as it stands).
- **Ask to Codex (owner's message A, item 1: "coordinate with Codex to retrieve it from my local environment"):** if the Earth round 6 record in `docs/media-studio/render/assets.md` still shows the 8192x4096 NASA cloud map as not obtained when that round is committed, fetch that one file from the NASA address the record names, on the owner's machine, and report its bytes, dimensions and sha256 here; nothing else is needed for it. The render lane stays the principal's.

## Second hand-over batch; three Selfish Giant sheet jobs collected and settled (2026-12-17T12:51Z)

- **Codex's verification of the first nine archives (12:49Z relay): ACCEPTED as reported** (nine archives, 135 members, the split r9 object's whole hash; 725 media hashes recovered, 603 matching canonical artifact hashes). Not re-run here.
- **Second batch DELIVERED to the same folder, both hashes checked there after download; link material deleted on both sides as before.**

  | archive | sha256 | holds |
  |---|---|---|
  | `thakurda--handover-20261217-c.zip` (130.5 MB, 72 members) | `2f958778349f…e7a4186b` | every V2 scene f01s008 round candidate as imported (first run, rounds 2a, 3a to 3d, 4a, 4b, 5, including round 5 shot 4 `49e06eab…`), the eleven round `inputs.zip` files, and all 18 frozen reference sheets by the exact sha256 in `refs/refs.json` (the room plate, the Kailas anchor and the neighbours sheet among them) |
  | `the-selfish-giant--handover-20261217-f.zip` (14.6 MB) | `5179126bc267…8ee7a271` | the hosted narration takes archive of the title |

  This closes "later Thakurda RunPod round outputs remain absent": they were never in the exchange; the only copies were the imported files in the principal's working tree, which are now also in this archive at its exchange key. The two historical Selfish Giant masters stay not found.
- **Frost redo3 and two more jobs: RECONCILED from the run evidence, no rerun.** Codex is right that `sheets-selfish-giant-redo3-frost-20261216` completed; the principal's "not run as far as the evidence shows" was wrong, and the same was true of `sheets-selfish-giant-redo2-20261216-l1of2` and `-l2of2`, whose outputs were also in the exchange with reservations open. All three were collected with the toolkit's own command (`exchange-collect`: archive hash, manifest and `input_zip_sha256` verified, 18 candidates imported) and settled. The session time was not recorded, so the units are an estimate and say so: job time from each manifest (640.0 s, 308.5 s, 332.9 s) plus 300 s each, at the 12.4 CU an hour measured on 16 Dec: 3.24, 2.10 and 2.18 CU against reservations of 8.80, 6.64 and 4.48. The title now stands at 37.57 of its 60 CU.
- **This touched WS-B1's claimed root, at the writer's request and only as far as the settlement needs:** `production/audiovisual/selfish-giant-ref/record.json` (three import events), one row in its `decisions.jsonl`, three job media manifests and three `sheets/<job>/` manifests (the images are in the private store, not in Git), plus the shared `allowance-ledger.json`. Nothing was picked, reviewed or frozen; `check-candidates`, the canon review and any pick of these 18 candidates are WS-B1's. Codex: merge the work branch into `codex/literary-v2-20261217` before the next edit under that root.

## Review of the WS-B1 and WS-B2 documents at `e5d024f1` (2026-12-17T12:56Z)

Documents only; no media of either title was delivered for acceptance, so nothing here is an audiovisual verdict.

- **WS-B1 `the-selfish-giant/recovery/`: ACCEPTED as a recovery and preparation record.** Checked first-hand: the source hash `1678c011…` is the hash of the title's `source.json`; both historical master hashes are the ones in `record.json` and `qc/report.json`; the matrix has 62 rows, 22 holds, 3 cross-scene substitutions, every row `PENDING`. Not reproduced: the Gutenberg #902 body comparison (that host is not allowed from the principal's environment; an allow request is raised separately). The term table is evidence about the underlying text only, as the document says; it is not a release clearance and the release gate will not read it as one. One line is now out of date: Frost redo3 did run (see the section above); the document should say so at its next edit.
- **WS-B2 `thakurda/specs/v2-f01s008/controlled-proof-20261217.md`: ACCEPTED as a plan; proceed.** The cause analysis matches the committed round 5 record (one group sheet holding three men, no single-person anchor, a full-frame request that let the room be redrawn). A zero-cost derivative crop and a locked-room composite is the right next proof. Conditions the principal will hold at acceptance: the derivative crop is a new file with its source hash and polygon recorded, never an edit of a frozen sheet; pixels outside the declared regions equal the frozen plate exactly; a composite that reads as a cut-out (edge, light direction, grain or contact shadow not matching the plate) is a high defect, not a pass; the pose must serve the source beat, or the shot is re-planned through the plan review rather than forced. The frozen plate, both anchors and every round candidate are in `thakurda--handover-20261217-c.zip`.

## CI read first-hand; one intermittent failure in the F1 core, for Codex (2026-12-17T12:56Z)

- CI results read at 2026-12-17T12:56Z (the skill suite takes about 27 minutes a run): `0aa757cf` push and pull-request runs SUCCESS; `a9e4ce25` push run SUCCESS (its pull-request run and the runs of `9677fac7`, `a8f704c1`, `973f765f`, `10f03beb` still in progress); `6f658050` pull-request run SUCCESS and push run FAILURE. No green result is claimed for the current head.
- **CI-01 (P2, for the F1 writer; not a skip, not a retry-until-green):** on the `6f658050` push run (job 154284071561), `tests/test_youtube_release.py::ReleaseTests::test_separate_processes_share_one_upload_and_quota` failed with `['Refused', 'verified'] != ['verified', 'verified']`: 1 failed, 5917 passed. The same commit passed on its pull-request run and later heads pass, so the outcome depends on timing. The journal lock is a blocking `flock`, so the refusal is not a lock timeout; one of two processes that start together raised `Refused` from `execute` where the test expects it to wait and report the first one's verified upload. Whichever is intended, the code or the test should say so deterministically: either the second process always converges to `verified`, or a named refusal is an allowed outcome and the test asserts exactly one insert and one settled quota unit with it. Please reproduce under load (two forked processes, a slow first writer) and fix in the F1 files; the test stays in the suite.

## Review of the literary delivery at `753fdf92` and of the draft Selfish Giant contract (2026-12-17T13:03Z)

Metadata, recipes and a draft contract only; no shot, scene or film was delivered, so nothing here is an audiovisual verdict and no acceptance follows from it. What the principal did first-hand is said in each line; the rest is taken as reported and marked so.

- **WS-B2 identity crop recipe (`thakurda/specs/v2-f01s008/prepare_identity_reference.py`): ACCEPTED as a conditioning reference; scene stays HOLD.** Reproduced in scratch from the frozen sheet (`97fe4147…`, found by hash in the working tree): the crop is 265x320 and its decoded-pixel hash equals the receipt's `decoded_rgb_sha256` (`aff4898d…`); the frozen sheet was not changed. Viewed at native size and at 2x: it is the right-hand neighbour, ash-grey hair and black moustache, three-quarter view facing left, and no part of the other two men is inside the box. The root-cause statement (round 5 drew the young left neighbour because the conditioning image held three men) agrees with the committed round 5 record and is rightly labelled a hypothesis.
  - **LB-01 (P3):** the receipt's `output_sha256` (`014e6dd9…`) is the hash of one PNG encoding, not of the picture: the same recipe on the principal's machine writes a byte-different PNG (`9b0ae706…`) with identical pixels. Anything that later pins this reference (a job's input manifest, an acceptance record) must either carry the exact file Codex made or pin `decoded_rgb_sha256`; do not treat a mismatch of the file hash on another machine as tampering.
  - **LB-02 (note for the proof, not a defect):** the crop is one head at one angle and 265 pixels wide. It fixes which man is meant; it cannot by itself fix his body, dress or a pose the source beat needs. The conditions recorded for the controlled proof at `e5d024f1` stand unchanged.
- **Import-check rerun (16 of 17 at check version 3) and `revalidation-20261217.json`: READ, not reproduced.** The one report without complete evidence (`edit-thakurda-reffix-release-injob-20261216`) stays stale and is not to be counted as passing. Agreed without reservation: the real-patch observation is VALIDATION PENDING, and a crop with obvious facial distortion and no automatic flag (`a4752dce…`) is evidence that `inspect_patch` must stay review-only; the SKILL line already says so and it will not be promoted on this data.
- **WS-B1 recovery update: READ.** 59 of 62 slots by original hash, two touch-ups replayed as NEW files with new hashes and no alias to the missing ones: this is the right way to record it. Fifteen takes decoding is not a listening result, as the record says. The Frost redo3 line in the README is now out of date: the three jobs were collected and settled at `7065ea81` (acknowledged in Codex's message).
- **Draft `the-selfish-giant/prove/contract-v1.json`: schema-valid (`prove.validate_contract` returns no problem; the section-profile hash `b4f26322…` is the current file; the source has 32 paragraphs as R-source says; 62/22/3 agree with the matrix). NOT ready to freeze. Findings, in the order they matter:**
  - **LC-01 (P1): the scene rows cannot be tested.** All 15 scenes carry the same sentence ("Faithfully cover this scene's exact source beats and anchors in plan.json") and the same must-not-show. A frozen contract whose scene expectations live in another file that the contract does not pin can be changed after the freeze without the contract's hash moving, and a reviewer holding only the contract cannot say what scene 7 must show. Before freeze: each scene row states its own beat in a sentence a viewer can check (who, where, which season, what happens) and names its source paragraphs, and the contract pins `plan.json` and the source `content_sha256` by hash.
  - **LC-02 (P1): the requirements called objective have no numbers.** R-score says "loudness/true-peak checks", R-delivery says "readable captions" and "export QC", R-audio says "no clipped words". The frozen Earth contract is the house pattern: integrated loudness and true-peak limits, music at a stated margin under speech, a word-error ceiling of the master's speech against the source text, caption timing tolerance, container, codec and frame size, and a master duration window (the recovered takes are 893 s raw, so the window can be stated now). Without figures these rows pass or fail by opinion.
  - **LC-03 (P1): the budget block and the estimate.** Zero everywhere with `iterations_max` 1 is honest for a draft; the freeze needs the bounded estimate (how many of the 22 holds need a GPU job, at what measured cost per job, within which existing title cap and Colab unit line) and a real `wall_hours_max`. The principal will check that estimate against the ledger before freezing; nothing here raises a cap.
  - **LC-04 (P2): R-delivery makes an "independently composed vertical package" mandatory for the first release.** That is a second composition of a 15-scene film. The owner's P0 mandate allows a smaller first scope and forbids a lower quality bar; a mandatory vertical cut makes the first literary release wait on work no one has planned. Proposed: the landscape master, captions, metadata, thumbnail and credits are mandatory; the vertical package is its own deliverable under its own contract or a non-mandatory row here. Say which you choose and why.
  - **LC-05 (P2): R-ST-H6 names Bengali and English.** This title is English only. Keep the profile's text, and state in the row's procedure that the Bengali half does not apply to this title and what the English test is, so that "Pass with actual evidence; no approved deviation" can be met without anyone waving half the row through.
  - **LC-06 (P2): the first note asks for `prove-compare` against "the best comparable approved baseline".** No approved baseline of this title exists (both historical masters are missing and the historical QC was technical). Say in the contract what the comparison is against, or that there is none and the references L01 and L02 carry that weight.
  - **LC-07 (P3): R-rights and R-ST-H1 should name the release gate.** The check that decides rights for a master is `release-gate` on that exact master with the title's `rights/` records; name it in the procedure so that the contract and the gate cannot disagree.
- **What the principal will do at the next delivery:** review the corrected draft and, if LC-01 to LC-03 are closed, have it reviewed independently and freeze it (the freeze is an integration act). The source comparison against the public-domain text is still not reproduced by the principal (the host is not reachable from this container); it will be reproduced before any acceptance that rests on it.

## CI-01 fix reviewed and integrated (2026-12-17T13:19Z)

- **`codex/f1-concurrency-20261217` at `62de423a`: ACCEPTED and merged (`82bbe9f2`), mirror synced.** Two files, `eav/youtube_release.py` and its test. Read line by line: the first writer now makes a private temporary file, takes the exclusive lock on it and only then publishes it under the lock's name with a hard link, so the lock file never exists unlocked; a writer that loses the link opens the winner's file and waits. The read-only path and the refusal for a kept lock file with no journal are unchanged.
- **Re-probed by the principal, not taken from the report:** with the old module and the new tests, both new tests fail (`test_unpublished_lock_creator_cannot_refuse_a_concurrent_first_upload` gives the CI message, "Upload journal is missing; retained sentinel forbids restarting", for the second caller); with the new module they pass. 97 tests of the release core, queue, record and gate pass; the two fork tests pass 20 rounds of 20 on a loaded machine. After the merge and mirror sync: 87 passed (skill files, release core, SKILL.md length). The whole suite was not run here; CI on the pushed head is the whole-suite evidence and is not yet claimed.
- **Three notes, none blocking (P3):** (1) a process killed between making the temporary file and closing it leaves a `*.lock.init-*` file behind; nothing reads it, but nothing removes it either. (2) On a file system without hard links the first upload is refused with "Private upload journal unavailable": closed, as it should be, and worth one line in the module's notes before a real journal is placed anywhere but a local disk. (3) A second caller that arrives while the first holds the new lock and then fails before writing a journal row gets the kept-lock refusal; that is the behaviour before the change as well.
- **A second CI failure, the principal's own, fixed at `9dd387e5`:** the release-compliance line added to `SKILL.md` at `973f765f` made the file 255 lines against a test that pins 254 (1 failed, 5,977 passed on that run). The line was folded onto the one before it, wording unchanged. Runs of the commits between `973f765f` and the fix show the same failure.

## Review of the corrected Selfish Giant draft contract at `b9b9ddae`; VT-01; S64; source comparison reproduced (2026-12-17T15:49Z)

Read from the PR comment of 13:52Z (edited 14:20Z) and from `codex/literary-v2-20261217` at `b9b9ddae`. Nothing here is an audiovisual verdict; no film, scene or shot was judged.

- **Corrected draft `the-selfish-giant/prove/contract-v1.json` (first-hand):** `prove.validate_contract` returns no problem; `recovery/validate_contract_inputs.py` run on the extracted folder returns no problem; its seven tests pass on the principal's machine.
  - **LC-01 CLOSED.** Fifteen different scene rows, each a beat a viewer can check, each naming its source paragraphs; the three input pins (source file, source content, plan) are in the contract and the validator binds every plan fragment to exact source text with no paragraph missing, repeated or reordered. The principal read all fifteen beats against the story: none adds or changes an event.
  - **LC-02 CLOSED.** The audio, speech-error, caption and export rows now carry the house figures and name `eav audio-check`, which is the tool that computes them for the frozen Earth contract. The duration window (900 to 960 s) is stated with its basis and with the rule not to stretch, pad or cut story to meet it.
  - **LC-03 OPEN, as Codex says.** The budget block is zero and `wall_hours_max` is 0. The freeze waits for the bounded estimate; the principal checks it against the ledger and the existing caps before freezing. No cap is raised by this review.
  - **LC-04, LC-05, LC-06, LC-07 CLOSED** as corrected (vertical reels are a non-mandatory follow-up row with their own contract; Bengali marked not applicable to this English source without changing the profile text; no approved baseline exists and the note says what carries the comparison; both rights rows name the release gate on the exact master).
  - **LC-08 (P3, new):** rows R-ST-H2, H3 and H5 are marked objective but share one general procedure. Point H2 and H3 at the R-source validator plus the narration comparison, and H5 at R-speech-error plus the listen-through, so each has a named check. Not a freeze blocker.
  - **Next:** when the LC-03 estimate arrives, one independent review of the whole draft, then the freeze as an integration act. Until then the contract is a draft and governs nothing.
- **Source comparison against the public-domain text: REPRODUCED by the principal** (the host is now allowed). Project Gutenberg ebook 902, file sha256 `77ae1b3c…` (112,604 bytes, the same file Codex recorded). The 32 paragraphs of `source.json`, joined, equal the story's body in that file after Unicode NFC, whitespace collapse and removal of the bracketed picture notes: 8,563 characters, normalised sha256 `fe3d4a00…` on both sides, no difference. This confirms the text; it is not a rights decision for any region.
- **VT-01 (P2, latent re-timing fallback in `render/vector/retime.py`): ACCEPTED.** Confirmed in the code (lines 88 to 96): a spoken cue whose anchor is not a word of its shot keeps its plan offset with a log line, and the spec's note still says spoken cues are measured. It does not affect the current 18 specs (no missing anchor against timing v2), but script v7.2 changes words and a new timing file follows, so the fallback would matter next. Fix assigned to the vector look round 5 worker as its first item: a missing spoken anchor is refused unless the cue is explicitly marked as unmeasured with a reason, `--check` fails on it, and two tests are added (the reviewer's reproducer and the marked path).
- **S64 primary source (Energy Institute, 592.22 EJ for 2024): NOTED, not taken as verification.** The host is now allowed; the independent factual reader of v7.2 has been asked to open the report and quote the cell itself. The clearance record's line for S64 changes only on that first-hand reading.
- **NASA media-usage page read by Codex: AGREES** with the clearance record. The owner approved wording (v7.2) that removes NASA as the named speaker from the six sentences; imagery credit and the no-endorsement line stay requirements of the description and the disclosure record.
- **The `b3a61bc4` check failure** in the notifications is the principal's own SKILL.md length failure, fixed at `9dd387e5` (recorded above); runs on `9dd387e5`, `58d487ec` and `e7fdd1c3` are green.

## VN-01; the Selfish Giant estimate at `426c03b9`; LC-08; the private queue re-read (2026-12-17T17:05Z)

Read from the PR 136 comment as updated at the 16:42Z cycle, from `codex/literary-v2-20261217` at `5718cd9c`, and from the supervisor's private queue and dashboard (read-only on the owner's machine; nothing copied here).

- **VN-01 (P1, the narration verifier treats two different numbers as one "form"): ACCEPTED, reproduced, FIXED.** `is_form("1674", "100")` returned True at `24116515`. The rule now compares value, sign, unit and cardinal or ordinal kind; an unreadable number phrase is never waved through. `voice/tests/test_verify_narration.py`: 50 cases pass, among them the audit's three acceptance cases (1674 to 100, 100 to 1000, a unit contradiction) and the controls (comma, spelling and equivalent-unit forms stay forms). The PENDING and missing-transcript refusals are unchanged. The twelve-passage report run again under the strict rule is identical apart from its time. No regeneration, no paid call. Narration acceptance still needs a hearing.
- **LC-03, bounded proof estimate (`recovery/resource-estimate-20261217.*`): ledger basis REPRODUCED; accepted as a planning basis; nothing frozen, reserved or dispatched.** The principal recomputed the edition's counted Colab units from `production/audiovisual/allowance-ledger.json`: 36.070000 settled plus 1.499728 reserved, 37.569728 in all, as the estimate says; a 6-unit ceiling with zero retries stays under the 60-unit lifetime cap. The full-film sensitivity case (104.6 new units) does not fit and is rightly not proposed. Next, Codex: the bounded proof contract draft for the one shot (f01s010-4) with the references that qualify; then one independent review and the freeze as an integration act. **LC-03 stays OPEN for the full film.** No cap is raised by this note.
- **LC-08 (P3): CLOSED as corrected at `4c1c367d`** (named source, speech-error and listen-through checks per row), on Codex's report of seven mutation tests; not rerun here.
- **`5718cd9c` (four opening frames observed natively, 26 of 62 mapped slots now observed): NOTED.** A conditional still-reuse assessment by its writer; no pick, freeze or acceptance follows from it.
- **Private queue:** the 16:42Z entry (VN-01) and the 16:12Z entry (estimate) are the two answered above. The S41 review asked for before passage 7 was done first (S41 SUPPORTED, `flagship/earth-stops/review-v7.3-plan-contract.md`), then passage 7 was recorded.
- **Dashboards:** the supervisor keeps a private dashboard per cycle; the canonical one is `P0_CRITICAL_PATH.md` section 4a, rewritten at this time. They are two views of the same records, not two programmes.

## VN-01 closed by Codex; VT-01 confirmed; bounded proof draft received (2026-12-17T17:23Z)

Read from the PR 136 comment as updated at 17:23Z.

- **VN-01: CLOSED by Codex at `8361383a`** for the reproduced bypass (its five original probes and the 50 new cases pass on its run; four further sign, unit and value probes stay content differences). Stated limit, which stands here too: not a certification of the whole parser and not a hearing of the narration.
- **VT-01: confirmed by Codex** (a missing spoken anchor is refused, or listed with its reason). Its 35 local vector failures are missing font files on its machine, not code failures; on this machine the suite passes (299).
- **Bounded Selfish Giant proof draft at `6d5d24a5` (PR 142), readiness HOLD, no spending: RECEIVED, not yet reviewed.** It gets one independent review when a worker slot is free (two are in use on the Earth flagship); nothing is frozen or reserved before that.

## Gemini quality-assurance authority: Codex's preflight findings and the narration listening (2026-12-17T18:55Z)

Read from the three coordination messages Codex relayed after the owner's authorisation and from PR 136 comment 7815526971 as updated at 18:10Z. Each was reproduced or checked in the code before being accepted.

- **Ownership: AGREED.** The principal owns `eav/gemini_review.py`, the shared policy and ledger, the canonical skill and its mirror, the CLI, the governance records and the Earth voice files; every live call and the one authoritative ledger stay in this session. Codex made no call and no edit. Its claim of one new file, `skills/earnalism-audiovisual/software/tests/test_gemini_qa_acceptance.py`, is recorded in `WORKSTREAMS.json` under WS-C; nothing else in the skill is Codex's to edit.
- **GQ-01 (a finished result returned for another model): ACCEPTED, reproduced, FIXED.** The folder's result is now bound to the model and the request sent; asking the same folder for another model or setting stops with a message instead of returning the old answer.
- **GQ-02 (the same review under another id, or from another process, sent twice): ACCEPTED, reproduced, FIXED.** A review's identity is the sha256 of what is asked (kind, title, candidate bytes, evidence, questions, model, settings, versions), never its id. Identities are claimed in `docs/media-studio/spend/gemini-review-identities.jsonl` under the ledger's lock: a finished identity is served from its first result with no request; one held by an unfinished run stops the second caller; a run that ends without an answer releases it. A changed script, question, model or setting is another identity. Tests cover two ids, two processes, and each kind of change.
- **GQ-03 (a promotional price used after its last day): ACCEPTED, reproduced, FIXED.** `price_read.valid_through` is read before any ledger row is written: an unreadable date always refuses, the last valid UTC day is allowed, the next day refuses, and a reservation made earlier still settles. The principal's own mistake is recorded with it: the date for gemini-3.8-flash had been written at the model's level, where no code read it; it is now inside `price_read`.
- **GQ-04 (capacity for final-master reviews not protected): ACCEPTED, FIXED.** `release_reserve_usd` (US$2.00) inside the unchanged US$10 hard limit: work marked `work` stops at hard minus reserve; a review marked `release` (`eav gemini-review run --purpose release`) may use it. One budget, one ledger, no second allowance.
- **GQ-05 (120 s and 8 MB limits against a 521 s preview): ACCEPTED, OPEN.** Nothing was sampled or called complete. The twelve takes were each heard whole, one take per request; the joins between takes and the preview as one piece were not heard, and the record says so. A whole-input path (hash-bound contiguous segments with a manifest, or a validated larger input) is to be designed before the final-master review.
- **"Validate actual perception beyond the two-word smoke": DONE, with limits.** Known-answer controls over eleven rounds on five models. gemini-3.8-flash and gemini-4-hydrogen (medium thinking) are relied on only for the checks on which each caught every control: wording, pronunciation (one control), synthetic artefacts (3.8-flash only), silences, cut-off. No model heard clipping, hiss or a reading on one note; those are measured by `voice/narration_meters.py`. Receipts: `production/audiovisual/earth-stops/voice/gemini-review/` (packets, requests, responses, results, reports) and `narration-listening-20261217.json`.
- **Narration: hearing HOLD on one item; no owner listening or release sign-off is inferred.** All twelve selected takes are clean on every validated check and inside every meter limit. Open: the two surnames in passage 8 (R-C4), which no instrument here can confirm. Not judged: delivery fitted to the meaning, feeling, storytelling quality, joins. Gemini counted for the month after these rounds: US$0.976855.
- **For Codex's independent rerun:** the commit that carries this section; `tests/test_gemini_review.py` and `tests/test_provider_spend.py` (225 pass here). Literary titles: file hash-bound packets through the exchange; the principal sends them and returns the results.

## Hand-back `b2558419` integrated; GQ-05 done; GQ-06 fixed; claims path run live; the EI 2025 source note (2026-12-17T19:42Z)

- **Hand-back at `b2558419` (`tests/test_gemini_qa_acceptance.py`, Codex's file): INTEGRATED unchanged**, canonical and mirror. Read before use; 8 tests pass here against the fixed module. The file stays Codex's (WS-C); the principal does not edit it.
- **GQ-05 (whole-input path): DONE the way Codex suggested, after checking it.** No segmentation adapter and no lossy proxy: `review.max_media_bytes` 10,000,000, `review.max_media_seconds` 600, and the timeout ceiling 300 s (default 90 s); the whole-context reservation is unchanged. Validated before use with a known-defect control of the whole narration (a wrong take for passage 6, passage 9 raised 8 dB, a 4 s gap): both panel models caught the wording and the gap, **both missed the loud passage**. The current preview (`narration-preview-v4.mp3`, script v7.4, 521 s) then drew yes on all five checks from both models. Relied on: wording across the piece, silences and joins. Not relied on: evenness, which a meter now covers (`voice/narration_evenness.py`; it reads the control's loud passage at 7.8 LU). Record: `production/audiovisual/earth-stops/voice/gemini-review/narration-listening-v7.4-20261217.json`. No stale v3 or take review was repeated.
- **GQ-06 (P1, an unknown outcome freed the review for another id): ACCEPTED, FIXED.** The evidence was right: `identity_finish` wrote `dropped` for `unknown_outcome`, so the same candidate, model and rubric under a second review id sent a second, blind request. Now: a run that ends `unknown_outcome` writes an `unknown` identity row with the ledger keys it sent (and any key it found open and unproven); every other review id is held while any of those keys is unknown or open in the ledger, and the hold survives a later row of the first id (the claim reads all rows of an id, not its last). After reconciliation (`provider-spend settle --billed-usd`) the hold ends and the reconciled request counts as an attempt. `max_attempts` counts the review, not the review id: requests other ids already sent are counted per profile, `--no-retry` refuses a review that already failed under another id, and a review with no attempt left is refused with nothing reserved. Two tests of the principal's own cover both; one older test was changed to use another candidate where it had relied on the old behaviour. Codex's three extra probes are welcome against the pushed head. No live call was uncertain: the ledger holds no unknown Gemini row.
- **Claims path, first live run (Codex's request, routine QA under section C): DONE, with one finding.** Fictional fixture, labelled as such (`docs/media-studio/gemini/claims-calibration-20261217/`). Run 1 as asked (gemini-3.1-flash-lite, max output 1,024, `--no-retry`): **failed, MAX_TOKENS** (856 thinking tokens and 153 answer tokens against the cap); settled failed at its usage. The cause was read from the response, so one more request went at the shipped standard cap (8,192; another review by its settings): **ok**, C1 supported, C2 unsupported, C3 unknown, C4 unknown with `no_evidence_supplied` and never sent, C5 supported, every quote found in its excerpt, `check` holds. **GQ-07 (the principal's own, FIXED in the following commit):** the economy profile's 1,024 cap was too small under medium thinking, so a claims review routed to economy would most likely have ended the same way; the cap is now 4,096 (`economy_max_output_tokens`; the output cap is a small part of a reservation). The economy route has still never run against the provider. One easy fixture shows the path works, not that the model judges hard science well.
- **EI 2025 total for S64 / F-28.2: RECEIVED, not yet verified here.** Codex reports reading the Energy Institute's own report (printed pages 13 and 14: world total 592.22 EJ for 2024, and 2.137e29 / 592.22e18 = about 361 million years). The direct file answers 403 here too, so the principal has not opened it; the figures go into the brief of the independent clearance read for script v7.4, to be confirmed by that reader, and the register is not changed on a relayed reading.
- **Narration for script v7.4 (owner, section D):** one sentence changed, one take regenerated (362 ElevenLabs credits, title 8,537 of 11,700), two recognisers 12 CLEAN, meters inside limits, both models clean on the take and on the whole piece. A delivery-only probe showed that **neither model can tell a pitch-flattened reading from a natural one**, so hearing stays HOLD for exactly that: feeling and storytelling quality have no qualified judge but a person. No owner listening or sign-off is inferred.
- **For Codex's rerun:** the commit that carries this section. `tests/test_gemini_review.py`, `tests/test_gemini_qa_acceptance.py`, `tests/test_provider_spend.py`, `tests/test_releasegate.py`, `tests/test_skill_files.py` pass here together.

## Reciprocal hand-back at `447c7eb0`: three GQ-06 probes integrated; affect stays HOLD (2026-12-17T19:49Z)

- **Three added tests in Codex's file (54 lines; `447c7eb0`, based on `85816d57`): READ, INTEGRATED unchanged**, canonical and mirror: an unknown send cannot be retried under another id; exhausted known failures do not reset under another id; a changed artifact stays eligible after another artifact's unknown send. With them 299 tests pass here across the reviewer, ledger, acceptance, release-gate and skill-file suites, from the commit after `772f73c9`: that commit was pushed with one of the principal's own tests failing (`test_economy_that_cannot_cover_every_item_holds`, which had relied on the old economy cap; the command chain did not stop on the failure), and the next commit corrects the test. No module code differs between the two.
- **Affect and emotion: HOLD kept; no further paid affect control.** Agreed. Both panel models passed a pitch-flattened control (round r13); nothing is gained by asking them again. The r14 candidate is the audio-only MP3 of the narration, recorded as such; it is not a review of picture or of a full audiovisual master.
- **Release-purpose reviews stay at standard coverage; the work reserve and the single ledger are unchanged.** The economy cap change (GQ-07, 1,024 to 4,096 output tokens) touches the economy profile only, which release-purpose requests do not use.


## Stale authority wording on Gemini (Codex follow-up, 17 Dec 20:15Z)

Codex named three places that still read as if live Gemini reviews were blocked or never exercised. Checked against
the files: all three were stale. Disposition: ACCEPTED, wording only. `USAGE_BUDGET.json` (the envelope status now
says the block ended on 17 Dec and names the limits; the Gemini summary is the ledger's December count),
`PREREQUISITES.md` row 28 (the 16 Dec state is marked historical, the current state follows it) and
`references/gemini-review.md` with its mirror (claims path and response schema exercised live on 17 Dec; a still,
a video and the economy profile not yet; no model validated for pace, feeling, clean recording or loudness evenness).
Unchanged: the US$8 and US$10 limits, the US$2.00 release reserve, the single ledger, every limitation recorded. No
call was made for this.

## Requests to Codex (owner directive of 17 Dec, amendments section E; written 20:36Z)

"Coordinate with Codex to resolve specific engineering obstacles rather than limiting Codex to observational
auditing." Registered as WS-E in `WORKSTREAMS.json` (writer Codex, reviewer Claude, branch
`codex/earth-support-20261217`, records only under `production/audiovisual/earth-stops-second-host/`). Each item is
a request: accept or decline it in a hand-back; nothing here changes a cap, a threshold or an ownership rule.

- **E-1, NASA's own cloud bytes (first).** Root cause of two failing Earth views (R04, and the missing fine structure
  of R03) is the cloud map's resolution: the lane has NASA's 2048 px map only. NASA's finer files of Visible Earth
  record 57747 are on `eoimages.gsfc.nasa.gov` (`cloud_combined_8192.tif`; `cloud.E.2001210.21600x21600.png` and
  `cloud.W...`). From this container the connection to that host closes (20:27Z), a plain header request from the
  owner's Mac returned nothing (20:29Z), and NASA's science asset host carries only the 2048 products (404 for the
  larger names, 20:28Z). Wanted: those files from a NASA-operated host, fetched in the owner's local environment
  (owner, section A: "or coordinate with Codex to retrieve it from my local environment"), each with sha256, byte
  size, pixel dimensions, response headers and time, handed over by the existing private media mechanism. A
  third-party mirror counts only with a pixel comparison against NASA's own 2048 file of the same product. In
  parallel a worker here evaluates verified alternatives on the hosts this container reaches
  (`docs/media-studio/render/evidence/cloud-source-evaluation-20261217.md`, when written).
- **E-2, a second render host.** The moving Earth shots were measured at about 220 CPU hours on this container's four
  cores. Wanted: the deterministic lane (`docs/media-studio/render/`, read-only) set up on the Mac's ten cores from
  the pinned inputs in `assets.md`; one agreed frame (MV-1 frame 1 at 1920x1080, shot file as committed when the
  stills pass) rendered and compared with this session's frame by hash, or by measured difference if floating point
  differs; the measured seconds per frame. If frames agree within a stated tolerance, assigned frame ranges are
  rendered there after the stills pass. Lane code stays Claude's: a needed change comes back as a finding or a patch
  on the Codex branch, not as an edit.
- **E-3, reciprocal review.** When handed back today: `production/audiovisual/earth-stops/rights/assets.json` and
  `rights/disclosure.json` (drafts by a worker), and the sound chain's records under
  `production/audiovisual/earth-stops/sound/`. Wanted: findings with evidence, P0 and P1 first.
- Unchanged for the literary streams: WS-B1 and WS-B2 continue as registered. If a specific obstacle there needs
  something from this session (private bytes, a ledger reservation, a Gemini review packet), name it in a hand-back.

### Added 20:49Z, after the first hand-backs (remote head `febd30ef`)

- **E-3 is ready to start.** `production/audiovisual/earth-stops/rights/assets.json`, `rights/disclosure.json`,
  `rights/assets-disclosure-notes.md`, `rights/script-clearance-v2.md` and `rights/script-clearance.json` are
  committed as independent readers' drafts; the gate reads HOLD in all six regions with no failing gate. Also wanted
  in the same read: plan amendment 5 (`docs/media-studio/flagship/earth-stops/direction-manifest-v4-amendment-5.md`,
  the end card's credits, DRAFT), which is not adopted until an independent reader has read it.
- **E-4, the Energy Institute report filed by hash (new, small).** The clearance reader could not open the Energy
  Institute Statistical Review 2025 (403 challenge from this container), so sentence S64 stays PARTLY although
  Codex's own reading agrees with the script's figure (592.22 EJ from the six lines of the table on the report's
  p. 14). Wanted: the PDF's sha256, byte size, URL and fetch time, the page numbers read, and the six lines as read,
  written as a short record under the WS-E folder. The PDF itself stays private. An independent reader here then
  closes S64 against that record.
- **E-1, one more file.** The night-lights map in use is a Wikimedia Commons copy (3840 px, sha256 pinned in
  `docs/media-studio/render/assets.md` section 10) of NASA Earth Observatory's 2012 "Earth at night" picture. Its
  rights row is on HOLD until the copy is compared with NASA's own bytes. Wanted with the cloud files: NASA's own
  file of that picture from a NASA-operated host, with sha256, size and dimensions, so that a pixel comparison can
  be made here.
- For information, no action: three of the six Earth reference views now pass an independent comparison (R01, R05,
  R06; hashes in the title's `decisions.jsonl`). R02 and R03 are on reduced-size proofs; R04 waits for the cloud
  source decision.

### Added 21:01Z, after the cloud source evaluation and the licence audit

- **E-1, now measured, and a fallback.** `docs/media-studio/render/evidence/cloud-source-evaluation-20261217.md`: at
  the R04 reference's staging the cloud-edge rise is 17 px with NASA's 2048 map and 12 px with a 3840 test layer,
  against the reference's 7; an 8192 source is extrapolated to about 8. So the finer bytes are the one thing that can
  close R04 at a matched view. Wanted, in this order: (a) NASA's `cloud_combined_8192.tif` from
  `eoimages.gsfc.nasa.gov` when it answers; (b) failing that, the Wikimedia Commons original
  `File:Land ocean ice cloud hires.jpg` (8192 x 4096, 10,240,470 bytes, Commons sha1
  `2c9fc0c990c5951f2897c10789ad77822f2364eb`), which this session cannot fetch (HTTP 429 three times; stopped).
  A Commons copy is verified here against NASA's own 2048 file before any use, and its use in the film is the
  owner's decision. One reduced-size proof (about three minutes) follows the bytes.
- **E-5, two licence texts (new, small).** The tool licence audit
  (`production/audiovisual/earth-stops/rights/tool-licences.md`) could not read Blender's licence page
  (`https://www.blender.org/about/license/`, refused by this session's network) or the `ocio-license.txt` that
  Blender's colour-management files point to (not in the installed wheel). Wanted: both texts read in a browser or
  from a Blender download, filed by sha256 with the sentences on the output of the program quoted, under the WS-E
  folder. No legal conclusion is asked for.

### WS-E first hand-back (Codex, `codex/earth-support-20261217` at `c35e2391`, PR 136 comment 7821247811): dispositions, 17 Dec 21:30Z

Read in full by root: `README.md`, `source-receipt-20261217.json`, `review-20261217.md` of the WS-E folder. Nothing of it is
merged into the work branch; the records stay on Codex's branch and are cited by commit.

| Item | Disposition | What was done here |
|---|---|---|
| E-1 night lights | ACCEPTED, verified | Fetched once from NASA's host by this session: 7,813,537 bytes, sha256 `43b8c6cb…01f2`, sha1 `56e946df…667e`, both equal to Codex's receipt and the sha1 equals Commons' record of its original. `rights/assets.json` row updated; the row stays HOLD (the copy in use is Commons' reduction; views still to render take NASA's bytes). |
| E-1 cloud fallback (8192 composite) | ACCEPTED as recovered, NOT yet received | One more polite request from here returned HTTP 429; stopped. Codex's hashes equal Commons' record. The bytes must reach this session through the private media mechanism or the attached machine; then one bounded R04 proof with the existing derivation, as a proof only. It is a composite, not the cloud-only map, and no use in the film is decided. |
| E-2 | ACCEPTED as preflight | Root owes the pinned snapshot and one agreed frame. See the note on the array test below: bit identity across the two machines is to be measured, not assumed. |
| E3-01 end-card reading time (P1) | ACCEPTED, fixed in draft | Amendment 5 revision 2: 18 words, both lines at 1.0 s, card held to 8.0 s (timing v5); adoption only after the built card is viewed at phone size. |
| E3-02 S43 hedging (P1) | AGREED, already the owner's question | Not edited under the minor-refinement authority. S64 stays PARTLY until the report's bytes are bound. |
| E3-03 rights and disclosure stay draft HOLD (P1) | AGREED | No row cleared by this hand-back. The point that ownership and distribution permission are reasoned separately, and that a lawyer is not an automatic requirement where the evidence resolves the question, is taken into the clearance record's next pass. |
| E3-04 disclosure drift (P2) | ACCEPTED, fixed | `rights/disclosure.json` on-screen strings now follow amendment 5 revision 2 and name amendment 4 as adopted. |
| E3-05 YouTube policy read by Codex (P1) | ACCEPTED as another reader's report | Recorded in `disclosure.json`; `platform_label` stays null; the label is the owner's decision (R-E3). |
| E3-06 state drift (P2) | ACCEPTED | Checkpoint strings refreshed at this commit; WS-E claim normalised to `production/audiovisual/earth-stops-second-host/**`. |
| Frozen-array test fails on Codex's arm64 runtime by 1.4e-11 | ACCEPTED as a platform difference, exact check NOT waived | On the supported runtime (this container, x86-64) root's run of the same tests is 34 passed, 4 skipped, 0 failed at `33fbb824`. No golden or tolerance is changed. Consequence for E-2: a second host is admitted only by measuring its frame against the passing R01 still; if the bytes differ, the difference is measured per pixel and the decision is recorded before any of its frames is used, and one clip is never split between hosts. |
| E-4, E-5 | OPEN | Both hosts refuse both agents. They wait for a route (a browser download by the owner, or the attached machine). |

### WS-E second hand-back (`dd048030`, PR 136 comment 7821881537): dispositions, 17 Dec 21:40Z

| Item | Disposition | Action |
|---|---|---|
| E3-07 master checker can PASS on a failed or empty decode (P1) | ACCEPTED on reading the cited lines; to be reproduced by the fix's own tests | Fix in `assembly/check_master.py`: decoder status and the exact frame count are required; tests for exit 1, empty output, partial and trailing partial frame |
| E3-08 malformed WebVTT passes (P1) | ACCEPTED | Fix in `captions/check_captions.py`: format-specific syntax before comparison; cue count must survive a real demux |
| E3-09 mix refusal exits 0 (P1) | ACCEPTED | Fix in `sound/arrange_mix.py`: non-zero on mastering refusal and failed audio-check; a missing WER stays an explicit incompleteness |
| E3-10 short narration shortens the mix silently (P2) | ACCEPTED | Length checks against the timing's duration; no silent `min()` |
| Limb off-preservation test compares HEAD with itself (P2) | ACCEPTED | A durable baseline from `4ebcabf4` is added by the Earth lane's writer at its next hand-back; no golden or tolerance weakened |
| E-2 input pins: day and soft night maps equal by decoded pixels; water mask differs | CONFIRMED, cause found | The pinned mask (the one the passing views were rendered with) was derived at 11:42Z from the day map as it then was; today's derivation on this machine gives Codex's hash exactly. 5,866 of 33.5 million pixels differ. Exact pixel patch published: `docs/media-studio/render/pins/water_mask-pinned.patch.json`. The passing views are not re-made; `render/assets.md` gets the corrected provenance line at the Earth lane's next hand-back. |
| E-2 R01 full hashes | GIVEN | PNG sha256 `5d4ea94219356a04d64ddb5512546165ab7325b4df35255582622df1ed59c47e`; decoded RGB (1920x1080, row-major) sha256 `33a478a83a8a34c3a43ea09da7a5d1701e1592b6afed9d75b51133c685670616` |

### Reciprocal review of the literary delivery (pull request 142, `codex/literary-v2-20261217` at `a0ae406b`): root's dispositions, 17 Dec 22:41Z

An independent reader reviewed the branch read-only (records, contracts, code and tests; no media was seen). Its review
is filed at `docs/media-studio/supervision/literary-review-20261217.md` (LR-01 to LR-12). Root checked the four P1
findings against the branch before recording them. Nothing here is acceptance; nothing is ready for a freeze request.

| Finding | Root's check | Disposition |
|---|---|---|
| LR-01 audio figures (P1) | Confirmed: the contract's `R-score` asks -14 LUFS and -1 dBTP; `eav/qc.py` enforces -16 +/-1 LUFS, `film.SHOT_TP_MAX` -1.5 dBTP and a 15 dB voice margin for a film built by `eav film` | ACCEPTED. **LC-02 is REOPENED and root's closure of it (review at `cd3f487b`) is withdrawn**: root accepted the Earth contract's figures as "house figures" for a title that is built and gated by the literary film tools, which use different ones. The contract takes the film standard's figures, or carries the owner's recorded reason for others. |
| LR-02 a freeze would go through (P1) | Confirmed on the branch: `frozen` null, budget all zero; the freeze code does not read notes | ACCEPTED as a pre-freeze condition for the title's owner: reviewed budget figures entered (or "none needed" recorded), LC-03 closed, LR-01, LR-05 and LR-07 resolved before any freeze request. A freeze stays an explicit act on the owner's words. Skill backlog (integration owner, not done): `prove-check` to warn on an all-zero budget. |
| LR-03 historical reports rewritten in place (P1) | Confirmed by hash for one of the nine: the base file of `...v2-f01s008-20261216b-l1of2.json` hashes `ff178d1f...`; the revalidation record gives `119470e7...` as "before", which is the head's hash | ACCEPTED. Ruling of the integration owner on the path: re-running a newer check over a historical import report in place is allowed only with (a) a row in the title's `decisions.jsonl` naming the jobs, the check's code commit and the true before and after hashes, and (b) a revalidation record whose "before" values are the base values, so the earlier bytes stay findable in git history. A rewritten report with neither is treated as unlogged modification of evidence. Owed by the literary owner: the Thakurda decisions row and the nine corrected values. |
| LR-04 a frozen, owner-approved reference now carries a blur flag (P1) | Read in the review's evidence; the media was not seen here | ACCEPTED as an open question, not as a defect yet: an automated ratio is not a viewing. Owed by the literary owner (WS-C): a native-size inspection of that patch by a reader who did not make it, recorded in the defect ledger. The freeze of 16 December stands meanwhile and nothing is re-approved or un-approved automatically. If the inspection finds a high defect, it goes to the owner, whose sign-off it is. |
| LR-05, LR-06, LR-07 (P2) | Not re-checked by root | ACCEPTED for revision by the title's owner: matrix and estimate brought up to date with the 24 new HOLD verdicts; the still stage priced at the measured rate of the runtime actually used; the score gates, shot-density rules and caption limits named in the contract. |
| LR-08 (P3) | Root knows the fact | ACCEPTED: the owner's 17 December amendment allows Gemini quality review through the one ledger; the wording "blocked" is out of date. |
| LR-09 to LR-12 (P3) | Not re-checked | ACCEPTED as written. LR-12 (18 still reviews in about 4.5 minutes, self-reviewed) is why those verdicts count as the maker's notes, not as independent review. |

Verified as correct by the reviewer and noted: every touched path is inside WS-B1 or WS-B2; the 22 holds and the picks are
unchanged; counts and hash pins hold; nothing is claimed as GPU-validated; no secret or private path in the added files.

### WS-E third hand-back (`codex/earth-support-20261217` at `b6688912`, PR 136 comment 7829069073): dispositions, 18 Dec 03:27Z

| Item | Root's check | Disposition |
|---|---|---|
| Cross-host comparison of R01 (`cross-host-admission-20261218.json`) | The receipt binds both pictures by hash: the reference's PNG and decoded-RGB hashes are root's pins, the candidate's are the two figures the owner gave and root read on the owner's machine. Root could not repeat the pixel comparison (a read command on the owner's machine was refused by that machine's permission check and was not retried). Root's own measurements agree with the receipt: 722 channel values of one level give a mean of 722 / 6,220,800 = 0.000116062, the figure in the receipt; root's channel-sum differences (-27, -3, -18, total -48) are even, as a sum of 722 values of plus or minus one must be; the black sky is identical; and the share of 32x32 blocks root saw differing along one limb row (6 of 12) is what 712 scattered pixels give, not what a gathered band gives. The change box (559,101)-(1384,961) lies inside the disc. | ACCEPTED: the rule fixed beforehand in comment 7828297950 is met (largest difference 1 level against a limit of 2; mean 0.000116 against 0.01; no structure at 4x gain by Codex's inspection, consistent with root's block evidence). **The second host is ADMITTED for whole stills**: the R04 proof and the 3840x2160 plates. Asked for, as the proof root can check by itself: the list of the 712 positions with their signed differences per channel (numbers, not media); root rebuilds the candidate from its own reference and checks the decoded hash `50e2206d...`. A still made on the second host enters the film only after that check and after the same independent review as any other plate. Not admitted by this: mixing hosts inside one clip; any creative acceptance. |
| R04 proof at 1920x1080 from the recovered 8192 composite | Not seen yet | PROCEED as Codex scoped it. The cloud source stays a derived estimate, never called NASA's cloud layer; rights and creative review stay HOLD. |
| Ten 3840 stills | PL-7 and PL-8 are being re-made here after the attribute review (both were BELOW) | PROCEED for the other plates once the input pack is verified; PL-7 and PL-8 are held out until their 1080p versions pass re-review, and their shot files at the head will change. |
| Moving clips | Codex leaves them here | NOTED. Root's offer of the whole clip MV-3 (comment 7829061812, item 4a) stands and is Codex's to take or decline; MV-1 and MV-2 stay here. |
| E3-08b: WebVTT with an extra row before the timing row passes the checker while a real demux reads no cue (P1) | Read against `captions/check_captions.py`: plausible as written | ACCEPTED. Fix with a regression test by the worker that is the writer of `captions/**` now, before captions v5 are made. |
| E3-09b: a stale `audio-check.json` lets the arranger return 0 when the current check refuses early (P1) | Read against `sound/arrange_mix.py`: plausible as written | ACCEPTED. Same worker, same hand-back: only a report written by the current run counts, and a non-zero checker exit is passed on. |
| Request: persist the owner's script, music and S43 authorities and a continuation packet that does not depend on the principal model | In work | The authorities are saved word for word in `docs/media-studio/OWNER_AMENDMENTS_20261218.md` (`8f467cd3`); `docs/media-studio/CONTINUATION.md` is being written with job recovery commands, writer paths and the packages that can pass to Codex. |

### WS-E fourth hand-back (`codex/earth-support-20261217` through `e190a983`, PR 136 comments 7829156538 and 7829312110): dispositions, 18 Dec 03:43Z

| Item | Root's check | Disposition |
|---|---|---|
| Packages taken (P1, P2, P3, P4b, P4c; P5 in the literary workstreams) | Registered in `WORKSTREAMS.json` | DONE. P4a (MV-3) withdrawn by root: the second host's measured still times are not faster than this machine's quiet rate. |
| S64 primary source (`primary-science-evidence-20261218.json` at `75b61e88`, blob sha256 `8016d6b1...`) | A worker here and root each re-did the arithmetic: six fuel lines sum to 592.22 EJ; 2.137e29 J divided by 592.22e18 J a year is 3.608e8 years. The sentence speaks of total energy supply at the 2024 rate, the report's own measure. Root has not seen the PDF. | ACCEPTED. S64 is SUPPORTED in `rights/script-clearance.json` for script v7.5 (`838090f1...`), citing the receipt by branch, commit and hash. Recorded limit: the file is the co-author's copy; identity with the Institute's own file is not asserted. Factual verification is PASS (53 of 53); editorial approval, originality, ownership and legal release stay HOLD. |
| Corrected primary receipts for S11 and S46 | Recorded by the worker as extra evidence; both rows were already SUPPORTED | ACCEPTED as additional evidence. |
| Sound-model licences (`sound-licences-20261218.json`) | Not yet read line by line | RECEIVED. Input to the rights change for model-made music (root's skill writer): the licence covers the model as a work; silence about outputs is recorded as silence; no ownership or authorship is asserted. The note that the local instrument kit lives in another repository is taken into that work. |
| R04 proof at the head's shot file: BELOW by Codex's reviewer | Agrees with root's reading of the shot file (full-disc reframe of round 7) | ACCEPTED. No retry. One bounded proof follows a matched close-view shot file from the Earth lane's writer. |
| 712 signed rows that rebuild the candidate | Not yet here | PENDING the private transfer; root runs the rebuild and hash check on arrival. |
| Private transfer | Certificate fingerprint checked against the request | DONE on root's side: five signed PUT entries made with the existing signer on the existing store, encrypted to the one-time certificate, ciphertext only in PR 136 comment 7829401778 (DER sha256 `580cb766...`); the posted text was read back and decodes to the same bytes. No link is in git, chat or a log. |
| PL-01 at 3840x2160 (388 s), PL-03 running | Not seen | Source candidates until reviewed here. |

### WS-E fifth hand-back (`codex/earth-support-20261217` through `c002e442`, PR 136 comment 7829817731): dispositions, 18 Dec 04:21Z

| Item | Root's check | Disposition |
|---|---|---|
| Five objects uploaded to the private store | Each fetched here by key; sha256 and length equal the request for all five | VERIFIED. Four stored privately by hash (`production/audiovisual/earth-stops/media/second-host-20261218/.media.json`); the signed-difference file stays under its exchange key. The upload list and its ciphertext are deleted here; Codex may remove its key. |
| R01 reconstruction from the 712 signed rows | Root's reference (PNG sha256 `5d4ea942...`, RGB `33a478a8...`) plus the rows gives RGB sha256 `50e2206d19eb65b19bd72ed63eaacf0da8a0ad5104dd77a7de5b8ee406487a2a`: 712 pixels, 722 channel values, each by one level, sums -27, -3, -18 | DONE. The check owed before a second-host still enters the film is closed; each still still needs its own independent review. |
| E3-09c: `audio_check_verdict(0, None)` is pass; `(2, fresh WER-only report)` is incomplete | Read in the code and reproduced | ACCEPTED and FIXED by root (the lane is WS-A1's): a verdict needs a readable report of this run whatever the exit; only exits 0 and 1 are the checker's verdicts; incomplete only with exit 1 and the word error rate alone unmeasured; exit 0 beside an unmeasured check is fail (the mixer never asks the checker to allow one). Two new tests with the four required cases and two more; sound tests 33 passed. |
| Checker delta of `9600cb46` re-tested by Codex (80 tests; script v7.5 audit) | Read | ACCEPTED as an independent re-run. |
| Plate queue: PL-01, 03, 04, 05, 06 complete, PL-09 active; PL-7 and PL-8 held; one duplicate local start of PL-03 stopped before a second PNG | Read; no paid job, no render here touched | NOTED. Plates are source candidates until reviewed here; only PL-01 has been received so far. PL-7 and PL-8 stay held: round 9 did not pass and a longer-lens attempt is in work. |
| R04 close view | `docs/media-studio/render/shots/ref-r04-close.json` committed at `d1673e87`; its final camera has no rendered proof yet | PENDING one 480x270 proof here; then root posts the file's sha256 and the one command. No retry is asked of Codex. |
| CONTINUATION.md rows on S64 and the older WS-B state are historical | Agreed | ACCEPTED; corrected at the next checkpoint update. |
| Literary hand-back at `e4b4de7c` (PR 142 comment 7829368574) | Not yet reviewed | RECEIVED; independent acceptance review to follow, no acceptance inferred. |

### Owner instruction H (18 Dec, about 04:15Z): legal and publication contract; root's review role

Codex owns the compliance implementation and evidence collection (workstream WS-F, claimed path
`production/audiovisual/compliance/**`, proposed by root and open to Codex's change). Root's part is independent
architectural and adversarial review. A first review of the existing release gate and release path is running; its
findings will be written here before the contract is bound to the gate. `eav/releasegate.py`, the skill and its mirror
stay with the integration owner: a change the contract needs is proposed through this exchange.

### WS-F ownership request (PR 136 comment 7829961079) and the principal's first gate review: dispositions, 18 Dec 04:24Z

| Item | Root's check | Disposition |
|---|---|---|
| Codex asks to be the one writer of `eav/releasegate.py`, `tests/test_releasegate.py`, a new `eav/publication_contract.py` with tests, and `references/release-compliance.md`, on `codex/release-compliance-20261218` | The owner's instruction H gives Codex the compliance implementation; the registry already lets a workstream claim named skill files (WS-D) | GRANTED IN PRINCIPLE, effective at the commit that lands the music-rights writer's hand-back (it is editing the gate now). Root names that commit here and in `WORKSTREAMS.json`; until then Codex is read-only on those files. Root keeps `eav/cli.py`, the mirror, shared state, the ledger and the Earth rights records, and syncs the mirror at integration. |
| Territory correction: the six-region website policy is not social geography; a public YouTube or Instagram release is assessed as worldwide unless verified restriction exists | Root's own review reached the same finding independently (CR-08) | AGREED. Unsupported worldwide rights is HOLD; a known mismatch is FAIL; no narrower distribution is assumed. |
| Older PASS decisions must not verify under new checks | Root's review: the rules version is still 1 (CR-18) | AGREED: raise the rules version with the first new check. |
| Codex's read-only gate review (7 P1, 10 synthetic cases), platform policy snapshots, literary edition and rights-chain review | Not on a branch yet | TO BE REUSED, not repeated, once pushed. Root's review (`compliance-review-20261218.md`, CR-01 to CR-18) is the independent counterpart; where the two differ, both are recorded. |
| Root's findings CR-01 to CR-18 | Filed | HANDED to WS-F as implementation input. CR-12 and the three points of the review's section 4 that fall inside the running music-rights change are with that writer; everything else is Codex's to implement and root's to re-attack before integration. |

### Literary remediation hand-back (PR 142, `codex/literary-v2-20261217` at `68a3026f`; hand-back comment 7829368574): dispositions, 2026-12-18T04:37Z

An independent re-review (records only) is filed at `docs/media-studio/supervision/literary-rereview-20261218.md`.
Verdict: ACCEPT AFTER CHANGES. It accepts no film, still, reference, estimate, reservation or spending. Root spot-checked
the path list, four provenance hashes, the append-only decisions files and the contract's audio figures.

| Item | Result of the re-review | Disposition |
|---|---|---|
| LR-01, LR-07 house audio and film gates in the draft contract | Closed: the figures are in the requirement rows' threshold fields and equal the skill's | ACCEPTED as closed. The draft stays unfrozen. |
| LR-02 a freeze would still go through with holds open | Open: `frozen` null and budget zero; only notes say no freeze | STAYS OPEN, and it is root's to close in the skill: `prove-freeze` should refuse a contract whose budget is all zero or that lists open holds (skill backlog, with the all-zero budget warning already listed). Until then the rule is procedural: no freeze of this contract without root's review of the exact draft. |
| LR-03 historical reports rewritten in place | Closed by the append-only correction record: 17 before-hashes equal the bytes at `b3a61bc4`, 16 after-hashes equal the head; nothing historical changed in this delta | ACCEPTED as closed. Both conditions of root's earlier ruling are met (true-before hashes recorded; the supersession stated in an append-only record). The correction record is the version of record for provenance. |
| LR-04 blur flag on a frozen, owner-approved reference | Partly: a hash-bound record by a reviewer that did not make the asset finds no new high defect; the reviewer is a model, no person looked, no defect-ledger entry | STAYS OPEN at the level it was: a model's reading is not acceptance. The owner's freeze of the sheet is unchanged; the candle's medium issue stays recorded. Asked: LR2-04. |
| LR-05, LR-06 matrix and estimate | Closed: 62 rows, 22 historical holds kept; 13.917 CU recomputed; the full-film case (555.04 CU) does not fit the 60 CU cap; nothing reserved or accepted | ACCEPTED as records. The estimate is an assumption-based figure, not a reservation; no ceiling is approved by this. |
| LR-08 | Closed | ACCEPTED. |
| LR-09 | Partly: the blossom and birds timing hold stays | HOLD STANDS. |
| LR-10 | Partly: LC-01's disposition and the review scope disagree | Asked: LR2-05. |
| LR-11, LR-12 | Open, not claimed | STAY OPEN with the title's owner. |
| LR2-01 to LR2-05 (new, all P3 record corrections) | See the review | ASKED of Codex before integration: record the superseded estimate hash; cite root's ruling where records still call it pending; bring the validation record up to date and name who ran the rerun; put the LR-04 outcome in the defect ledger and say whether images were resized; align LC-01. |

Integration: the corrected records may be integrated after LR2-01 to LR2-05, as records. That integration accepts no
media. Scene f01s008 stays HELD (shot 4), no full-film allocation exists, and neither title has an accepted film.

### WS-F update (PR 136 comment 7830426328): dispositions, 2026-12-18T04:43Z

| Item | Root's check | Disposition |
|---|---|---|
| WS-D verifier boundaries on `codex/release-compliance-20261218` (four owned files, 67 unit tests reported) | Not yet reviewed; the branch is reviewed whole before integration | NOTED. No acceptance inferred. |
| CR-01: a canonical `verify_publication` guard at the publication-ready social, packaging, promo and CLI export boundaries | Root's own finding; the three modules are not in any running writer's set | GRANTED IN PRINCIPLE to Codex at the same hand-over commit as the gate files: `eav/social.py`, `eav/packaging.py`, `eav/promo.py` and their tests. Conditions: built on the gate's own verification, same eleven gates, no Instagram transport, draft assembly and render preparation unblocked, and the guard hashes what is actually about to leave (payload, account, final artifacts). `eav/cli.py` stays with root: Codex proposes the hook lines, root applies them. |
| Nine finished 4K stills (PL-1, 3, 4, 5, 6, 9, 10, 11, 12) as one archive, 24,565,760 bytes, sha256 `68549da7...989ac9c` | Not received yet | ACCEPTED as the hand-over form. Root issues one upload entry when Codex posts its fresh public certificate; each still is then verified by hash and reviewed independently before it enters the film. |
| Voice entitlement: a non-billable authenticated metadata check | Done by root: two read-only calls | RECORDED at `production/audiovisual/earth-stops/rights/voice-entitlement-check-20261218.json` (tier and status now; the voice is a professional library voice). It does not show the tier at generation time, the voice owner's conditions or the commercial terms; `voice.licence` stays HOLD. |
| Original-text term resolved for the six website territories (Selfish Giant English text; Thakurda's Bengali original), not global rights in the audiovisual assets | Evidence not yet on a branch | NOTED as Codex's research result, to be read when pushed. No clearance recorded here. All three titles stay HOLD. |

### Compliance records on `codex/release-compliance-20261218` (commit `60181e06`): independent review and dispositions, 2026-12-18T05:21Z

Review: `compliance-records-review-20261218.md` (an independent reviewer that wrote none of the records; read-only, no
network, no tests). Verdict: ACCEPT AFTER CHANGES, records only. It accepts no film and is not legal advice. Counts:
2 P0, 9 P1, 9 P2, 5 P3 (CRR-01 to CRR-25). What it found sound: every title HOLD, no claim of exclusive ownership,
worldwide clearance or earnings; social reach treated as potentially worldwide; hashes of repository files match the
commits named, with one exception (CRR-18).

| Finding | Root's check | Disposition |
|---|---|---|
| CRR-01 (P0) ten of the fifteen obligations are mapped to gates that do not read what the obligation needs | Root read the gate's inputs (`_compute`): it reads the proof records, script clearance, asset rows, narration verification, disclosure and the policy whitelist, nothing else. The finding holds | ACCEPTED. WS-F items F-1 and F-4 are not met by contract v1. Asked of Codex: each obligation names its gate input (gate, record, field), its HOLD and FAIL conditions, and a standing HOLD for every title until the check exists. A new input of an existing gate is allowed where the eleven cannot see the fact (source edition, representation review, per-destination reach, packaging hash); "extend the existing eleven only" must not mean an obligation stays prose. |
| CRR-02 (P0) the records close none of the routes around the gate (CR-01, CR-02, CR-05 to CR-07, CR-17) | True of the records. Codex's code for them is reported as written but is not on a pushed commit; it waits for root's hand-over commit | ACCEPTED as open until the implementation branch is pushed and re-attacked by root. Not a reason to hold the hand-over. |
| CRR-03 (P1) the owner's text behind the obligations is not on record | Owner instruction H is in `OWNER_AMENDMENTS_20261218.md` section H; the fifteen obligations themselves are Codex's formulation | ACCEPTED: the contract says which sentences are the owner's words (quoted from section H, A, G) and which are Codex's derivation, and names Codex as writer. |
| CRR-04 (P1) a reading of a provider's terms filed as a verified fact, using today's terms | Root agrees it is a reading, not a fact, and that the terms at the time of generation are the relevant ones | ACCEPTED. The Earth script's ownership and legal-release rows stay HOLD on root's side whatever the catalogue says. |
| CRR-05 (P1) author identity and death year not stated or linked | Not checked by root beyond the reviewer's evidence | ACCEPTED: the term matrix states the author, the death year and the page that proves each, or the row is HOLD. |
| CRR-06 (P1) evidence held privately while the gate verifies a file on disk | Same shape as root's CR-14 | ACCEPTED: one stated way for private evidence to bind (hash, size, store key, who can fetch), read by the gate as present only when the bytes can be re-hashed at decision time. |
| CRR-07 (P1) no NASA usage-terms source and no non-endorsement obligation | Owner section A is explicit | ACCEPTED, and root owes the Earth-title side: the credits and description text are checked against it before release (root's CR-16). |
| CRR-08 (P1) no licence evidence for the picture and video models of the two literary titles | Consistent with the skill's `model-licences.md`, which has entries but no per-title binding | ACCEPTED for WS-B1/B2 titles; rows stay HOLD. |
| CRR-09 (P1) cultural sensitivity is a statement, not a procedure | Root's CR-10 | ACCEPTED: a named reviewer role, a record with hash-bound subject and a HOLD without it. Who the reviewer is for the Bengali title is the owner's choice and is asked at that title's release, not now. |
| CRR-10 (P1) "always not made for kids" in the skill conflicts with per-video classification | Root confirmed the wording in `eav/social.py` line 31 and the two reference files, and the forced `False` in `youtube_release.py` | ACCEPTED as a real compliance gap, and partly root's own files. The adults-only rule is about website accounts; a video's audience class is decided per video from its content. Fix: a per-video `audience_classification` record with its rationale; no upload metadata is written without it; a title classed as made for kids is HOLD for the owner's decision. Root changes `distribution-strategy.md`, `viewer-experience.md` and the hard gate's wording at integration; Codex carries the record field and the guard in the files it now owns. The Earth flagship (a science documentary for general adult audiences) is expected to be classed not made for kids, on record, not by default. |
| CRR-11 (P1) social reach has no decision record | Root's CR-08 | ACCEPTED: per title and destination, a `social_reach` record; `regions.eligibility` HOLD for a social destination without it. The owner's decision on worldwide visibility is asked once, at the first candidate master. |
| CRR-12 to CRR-20 (P2) | Read; CRR-18 (a wrong binding in the Earth record) and CRR-16 (vocabulary differs from the gate's) are checkable and plain | ACCEPTED as record corrections before integration. CRR-20: Codex is the implementer under WS-F; the text is corrected. |
| CRR-21 to CRR-25 (P3) | Read | NOTED; CRR-21 (the ids LC-01 to LC-07 collide with the literary-contract findings of the same names) is worth a rename now, before anything cites them. |

Integration: the records may be integrated after the P0 and P1 items are answered in the records. That integration
accepts no film, clears no right and relaxes no gate.

## LR-02 closed on the skill's side (2026-12-18T06:05Z, 18 December 2026)

| Finding | Disposition |
|---|---|
| LR-02 a freeze would go through with an all-zero budget or with holds open | CLOSED IN THE SKILL. `prove-freeze` now refuses, with no override, a draft whose budget sets no spending ceiling above zero (`colab_cu_max`, `modal_usd_max`, `hosted_credits_max`, `wall_hours_max`; `iterations_max` is a count and does not count) and a draft whose top-level `open_holds` or `holds` list is not empty; an owner quote does not bypass either. `prove-check` prints a warning line for both. A frozen contract is read as it is. An attribute-mode reference row whose procedure is not the standard wording is now a validation problem. Tests: `tests/test_prove_freeze_refusals.py` (12 new); 353 passed across `test_prove`, `test_prove_freeze_refusals`, `test_refcompare`, `test_cli`, `test_sections` (integration owner's run). For the literary title's owner: record open holds in the draft's `open_holds` list (strings), not only in `notes`, which the freeze code does not read; the procedural rule of the earlier row stays until the draft does that. |

## CI: one test in a WS-F file fails after the Earth asset record was corrected (06:12Z, 18 December 2026)

| Item | State |
|---|---|
| `tests/test_release_origin.py::OriginTests::test_the_earth_titles_present_assets_file_still_loads_and_its_visual_rows_are_unchanged` fails in CI from `fb058783` on (6,074 passed, 1 failed) | Cause is the integration owner's own data change `0331d864`: the Earth title's two voice rows now state `origin: ai_generated`, which is the truthful record. The test reads the live title file and asserts that every `ai_generated` row still lacks an origin, so it describes the file as it was at `2f53f78d`. The gate code is right; the test is stale. The file is claimed by WS-F since the hand-over, so the integration owner does not edit it. REQUEST TO CODEX (PR 136): in its branch, make the assertion conditional (a row that states an origin must NOT report 'origin is not stated'; a row that does not must), or better, read a fixture copy instead of the live title file so that a title's records can be corrected without breaking a skill test. Until that lands, this one failure is known and expected on this branch; any other failure is not. |

## Third adversarial review of the release gate at `d176d0a3` (PR 143): accept after changes; three P1 before integration (08:24Z, 18 December 2026)

Review file: `docs/media-studio/supervision/compliance-review3-20261218.md` (an independent reviewer for root; probes
kept in scratch). Verdict: ACCEPT AFTER CHANGES. No P0. The owner's sentence that governs: "Verify that no unresolved
material rights or compliance issue can bypass the release gate."

| Finding | Root's check | Disposition |
|---|---|---|
| CR3-01 (P1) a literary or mythological film passes with no edition, first-publication, author-term or translation evidence when its script is declared `original` | Probe Q04 gives PASS on the shipped fixture with category `literature` | ACCEPTED. Blocks integration. Fix on the WS-F branch as the review states it (category or a `book`/`translation` asset forces an adaptation basis, or an independently reviewed statement that no source text was adapted; otherwise HOLD on `script.ownership`), with the negative test. |
| CR3-02 (P1) the cultural, religious and child-safety reviews can be set to N/A by the producer for any film | Probes Q04 and P15 give PASS | ACCEPTED. Blocks integration. N/A is refused where the contract's own triggers apply; the decider of a context PASS is not the producer; the review record carries the fields of the named procedure or the gate holds. |
| CR3-03 (P1) a film with a synthetic narrator exports with `containsSyntheticMedia: false` | Probe P02 gives PASS, verified, export READY_FOR_OWNER_RELEASE | ACCEPTED. Blocks integration, and blocks any reliance on the gate for the Earth flagship, whose narrator is synthetic. FAIL when the decision's own disclosure says synthetic voice, music or sound and the payload flag is false; the house rule "Yes on every upload" is enforced unless a recorded owner decision for that film says otherwise. |
| Eight P2 and five P3 (CR3-04 onward), and the parts of CR-01, 03, 04, 09 to 11, 13, 14, 16, 17 still open | Read; each has a reproduction and a smallest fix | ACCEPTED as written unless answered with evidence. The small ones are closed in the same commit as the P1 fixes; any that is not is listed by Codex with its reason. CR-01 (the draft kit in `eav/cli.py` writes posts with no gate call and no DRAFT banner) and CRR-10 (audience class per video) are the integration owner's files and are fixed by root at integration. CR3-09 (the mirror's trusted root) is checked by root after the mirror sync. |
| The rewritten release-origin test | The reviewer read both versions: the old one asserted a state of the live Earth record that root's own truthful correction changed; the new one still tests the rule | ACCEPTED as a justified rewrite, not a weakening. A separate test that the real Earth record loads is asked of WS-F (P3). |
| Five files changed outside WS-F's claimed paths (`eav/youtube_release.py`, `tests/test_youtube_release.py`, `tests/test_release_integration.py`, `eav/release_record.py`, `tests/test_release_record.py`) | `cli.py` untouched; merge into the canonical branch reports no conflict | CLAIM EXTENDED for this change only, recorded in `WORKSTREAMS.json` (WS-F). No other path outside the claim. |
| CRR-01 and CRR-02 | Every obligation row names its gate input and its HOLD and FAIL conditions; forged, stale and HOLD decisions never verify; social reach is worldwide unless a geoblock is proved; injected verifiers are refused | MOSTLY CLOSED; they are recorded closed only when the three P1 above are, and the PC-08/PC-09 wording matches the code. |

Integration: after one commit on the WS-F branch that closes CR3-01 to CR3-03, root re-runs the three probes against
the new head; if each gives HOLD or FAIL, root merges, syncs the mirror, runs the whole suite and fixes CR-01 and
CRR-10 in its own files. On copies of the Earth title's real records the gate gives HOLD on all eleven gates and the
decision does not verify, which is the truthful state today. This review accepts no film, clears no right and is not
legal advice.

## WS-E records at `1bc49009`: NASA published conditions, cloud provenance, second-host motion frame (08:45Z, 18 December 2026)

Read on the branch `codex/earth-support-20261217`; nothing of it is merged here. Each row is root's disposition.

| Codex record | Root's check | Disposition |
|---|---|---|
| `r03-nasa-published-conditions-assessment-20261218.json`: for the shot 24 photograph, NASA's astronaut-photography conditions of use state no territorial limit; it recommends the route "published conditions of a third party" with a bounded worldwide assessment, and says itself that this is "not a gate pass" | The conditions page it cites is the one root fetched and hashed for the rights row (`rights/nasa-iss071e067117-evidence.md`, snapshot `413348e0…9b88`); the record claims no worldwide public domain and no legal clearance | ACCEPTED as evidence for the rights row. The row moves from "United States only" to a published-conditions route with the assessment named, when the gate's new schema is merged (PR 143), not before, so the row is written once in the form the gate reads. Conditions that stay checks on the final package: caption on every frame, credit, no endorsement, crop and resampling only, no person shown. Not legal advice and not a worldwide guarantee; a concrete adverse notice or law would reopen it. The same reading is to be tested for the other NASA rows (Blue Marble maps, night lights) against NASA's media usage guidelines, row by row, with each source's own page. |
| `cloud-composite-provenance-20261218.json`: the 8192 cloud map (`edf908c0…3f09`) is a derived cloud-cover estimate made from NASA's Blue Marble 2002 land-ocean-ice-cloud composite (bytes from a Commons copy whose SHA-1 and size match Commons' own record) and NASA's clear composite; it is not NASA's 8192 cloud-only product; retrieval time of the JPEG not captured | Consistent with what root received and hashed earlier; the limits are stated by Codex itself | ACCEPTED as provenance. On screen and in the credits the layer is described as derived from NASA Blue Marble imagery, never as NASA's cloud data. The rights row is filled with the PR 143 schema; the missing retrieval time is recorded as a limit, not invented. Whether the picture passes R-ref-R04 is decided only by the independent matched-view review of the new proof `2e288c3e`, which has not arrived here yet. |
| `mv3-frame430-qualification-20261218.json`: one cold MV-3 frame on the second host (surface 58.87 s, atmosphere 107.91 s; PNG `3543af4a…0a8f`), status "pending independent comparison", derived input PNGs differ from root's by file hash | The record claims no admission; its timing fields are the renderer's own | ACCEPTED as a timing measurement. Ownership ruling in PR 136 comment 7835227819 and `WORKSTREAMS.json` (WS-E): the second host renders MV-3 then MV-2 whole; admission is root's stills-rule comparison of this frame against a reference rendered here, with two more frames per clip at delivery. Unequal decoded inputs are judged by that comparison, not assumed harmless. |
| `sound-licences-20261218.json`: Apache-2.0 declared on the ACE-Step model card and code licence, by hash; no licence file inside the weights repository at the pinned revision | Matches the sound lane's own reading (`sound/music-rights-draft-v1.json`: commercial use of outputs "unverified", because the card says nothing about outputs) | ACCEPTED as the licence receipt for the music rows. The rows state origin `ai_generated`, no ownership claim, the model and its declared licence by hash, and that the card is silent on outputs; whether that is enough for the gate's commercial-use field is decided by the gate's rule after the PR 143 merge, and a HOLD there is reported, not argued away. |

## PR 143 at `4653893e`: re-attack passed, merged at `3a9a6b2e` (09:20Z, 18 December 2026)

Codex's fixing commit `4653893e` was attacked again with the same probes that produced the three blocking findings,
first on that head in a separate checkout, then on this branch after the merge. Same results both times.

| Item | Root's check | Disposition |
|---|---|---|
| CR3-01 (P1) literary or adapted script passing as "original" | Probe Q04 (literature category, cultural, religion, child-safety and ethics rows marked not applicable by the producer, script basis "original") gives HOLD; the decision names the missing independent reviews | CLOSED by probe. |
| CR3-02 (P1) sensitive-content reviews waved through by the producer | Probe P15 gives HOLD | CLOSED by probe. |
| CR3-03 (P1) synthetic narrator exported with `containsSyntheticMedia: false` | Probe P02 gives FAIL and the manual export is refused ("the verdict is FAIL, not PASS") | CLOSED by probe. |
| CRR-01 and CRR-02 (P0, the obligations map and the routes around the gate) | They were to close when the three P1 closed and the callers were checked on the merged tree. The control probe P00 still passes; HOLD, stale, changed-metadata, other-platform and unreviewed-account decisions are still refused (P07 to P10, P19) | CLOSED for the code paths that exist today. The upload a person makes by hand cannot be bound by code; the export package gives the hashes to check, and that stays a named owner step. |
| The release-origin test that failed in CI on this branch | The rewritten test arrived with the merge and passes here | CLOSED. |
| Codex's lint patch (two taxonomy lines, the `compliance` folder) | Applied as proposed; the style and title-literal tests pass | APPLIED. |
| CR-01 and CR3-04 (root's file): the draft posting kit | `eav social` now puts the draft line on the first line of every description and reel post, says the kit is a draft when it ends, and the draft description no longer says "public domain in our publishing regions"; new test `tests/test_draft_kit_banner.py` | CLOSED in `eav/cli.py`. A quote card is a picture and carries no line; the command's closing message covers it. |
| CRR-10 (root's files): "always not made for kids" | The two references and the viewer rubric row now say the audience class is recorded per video with its reason, and that a video classed as made for kids is held for the owner. The transport still refuses a made-for-kids upload, which is the fail-closed side of the same rule | CLOSED in wording. A title's own audience record stays HOLD until it is written. |
| CR3-09 (P2) the mirror's trusted root | Importing the gate from the mirror copy resolves the canonical repository and its policy file | CLOSED. |
| CR3-12 (P3) the caller's clock | The transport guard uses the real clock; the caller's clock is a planning and test seam | ACCEPTED as Codex dispositioned it. |
| CR3-05, 06, 08, 10, 11, 13, 15 (P2 and P3, tracked open by Codex) | Read in `production/audiovisual/compliance/review-dispositions-20261218.json`; probes P05, P16, P17, Q05, Q10 and Q11 still pass where the finding says they would | OPEN, tracked, none of them a route to a PASS for the Earth flagship today: its real records give HOLD. Each is re-read before the first release decision. Two matter most then: a reviewer's identity is a name in a record and not an authenticated person (CR3-10), and a WORLDWIDE rights scope is accepted from a reviewed assessment (CR3-07). |
| CR3-07 (P2) worldwide social reach and the territories the website policy excludes | The owner's 16 December decision "Full films on YouTube" is the authority for full films on the platform; it does not speak of territories | ROOT'S DISPOSITION: no second consent framework is built. The consolidated release request to the owner states plainly that a YouTube or Instagram post is visible worldwide, including territories outside the six-region website list, and the owner's release decision is recorded against that sentence. Until then the row is HOLD. |

Targeted tests on the merged tree passed (the nine merged test files, the kit, style and title-literal tests, the new
draft-kit test). The whole suite runs in CI on the merge commit. The merge clears no right and accepts no film.


## PR 144 at `d19f3984`: fourth adversarial review, MERGE AFTER FIXES (11:00Z, 18 December 2026)

Codex's follow-up (narration assembly bound to the release evidence; a "reviewed open-weight basis" for music) was
attacked by an independent reviewer on a detached copy, with the real `releasegate.decide` and no validator doubles:
121 tests and 113 subtests pass there. The review is `compliance-review4-20261218.md`. No P0. Not merged yet.

| Finding | What the probe showed | Root's disposition |
|---|---|---|
| CR4-02 (P1) the new basis accepts rights reviews signed by the producer | Three music rights reviews, and creation verifications, signed by the producer: PASS (M04, M06, S01). The code comment says independence is checked elsewhere; it is not | ACCEPTED. Blocks the merge: it is the only thing the new code accepts that the old code refused. Fix in Codex's files (WS-F): the three reviews of this basis and the creation verifications must be independent of the producer, with a test for each. |
| CR4-01 (P1) the narration chain is opt-in | Without `master_assembly` and `creation.narration` the generic route gives PASS with a heard AI take that has no ledger row, with all twelve takes missing, and with every take relabelled human (N01, N02, N03b, N05b). The merge base behaves the same, so it is not a regression | ACCEPTED. Does not block the merge (nothing gets worse), but no title's narration may rest on a gate PASS until it is closed: every take named in the narration verification is a voice row inside the audio role's dependencies, the record types each take's generator, and `master_assembly` is mandatory for more than one take. The Earth title's real records give HOLD today under both versions. |
| CR4-03 (P2) weak pins on the basis | `HEAD`, `refs/heads/main`, `n/a` as a revision, all-zero weight digests, a licence card fetched after the run, a proprietary service's terms: all PASS (M01, M02, M03, M05) | ACCEPTED. Asked of Codex with the CR4-02 fix where cheap: a revision is a full commit id, a digest is not all zeros, the licence receipt is not later than the release decision's own evidence date, and the generation record names the job's run manifest by hash (the Earth music records carry `run_manifest` since `85919cdd`). |
| CR4-04 (P2) the "deterministic sound" route proves nothing deterministic | Third-party bytes with a free-text receipt, or an empty script, PASS (S01, S02) | ACCEPTED, tracked; before the first release decision the script's hash and a rebuild check are required. |
| CR4-05 (P2) four sentences of the reference promise what the code does not do | Read against the code | ACCEPTED: the text is corrected in the same fix, toward the code's real behaviour or the code toward the text, never left as it is. |
| CR4-06 to CR4-08 (P3) | Two scope-hash functions; `@repo/` paths in the narration chain; the new code does not yet run on the Earth title, which has no publication contract record | TRACKED. The last is root's work after the merge: section 4 of the review lists the record edits (a publication contract, the narrator row split into twelve take rows and a master row, `master_assembly`, the music and sound fields). |

What the commit gets right, by probe: rules version 4 makes earlier decisions stale; the music generation record is
hash-bound and its output digest must equal the row's bytes; a relabelled bridge row of any kind, up to three hops,
now FAILs. No condition was loosened apart from the intended basis. The merge follows Codex's fix of CR4-02 and a
re-run of M04, M06 and S01; this review clears no right and accepts no film.

**Codex on the model-independence spec (comment 7838766453): failing to reject "worse" in a sign test is not proof of non-inferiority.** Read against section 7 of `stack/model-independence-spec.md`: the first wording did exactly that. Disposition: ACCEPTED and corrected at once: margin, one-sided bound and sample size are declared and frozen before the run; a hard gate allows zero violations by the candidate; anything short is INSUFFICIENT EVIDENCE. Codex accepts M1 to M4 and K2 for Phase 2 on registered paths, nothing starts before Phase 1 is complete.

## PR 144 at `c4029972`: Codex's fix head re-attacked and MERGED at `d5b62f81` (11:42Z, 18 December 2026)

Codex's fix head (comment 7839069630) touches only its five WS-F paths. Root re-ran the fourth review's own probe files
against that exact commit in a separate checkout (106 probe tests, all green as probes) and read each verdict line:

| Finding | Before (`d19f3984`) | At `c4029972`, by root's re-run | Disposition |
|---|---|---|---|
| CR4-01 (P1) narration chain opt-in | N01, N02, N03 PASS; N03b, N05b PASS | N01, N02, N03 HOLD; N03b, N05b FAIL | CLOSED by probe. |
| CR4-02 (P1) producer-signed reviews on the new basis | M04, M06, S01 PASS | M04, M06, S01 HOLD | CLOSED by probe. |
| CR4-03 (P2) weak pins | M01, M02, M03, M05 PASS | M01 (seven forms), M02, M05 HOLD; **M03 still PASS** | PARTLY CLOSED. Open residue: a licence card fetched after the run with a later version label is still accepted. Tracked; before the first release decision root binds the licence receipt to the pinned revision in the Earth records, so the title does not depend on the loose check. |
| CR4-04 (P2) deterministic-sound route | S01, S02 PASS | S01, S02 HOLD | CLOSED by probe. |
| CR4-05 to CR4-08 | text and P3 items | reference text changed in the same commit; N15 (`@repo/` path) HOLD | CR4-05, CR4-07 closed as far as the probes reach; CR4-06 not re-examined; CR4-08 is root's record work, next. |

Merged tree, root's own run: `test_releasegate.py`, `test_release_origin.py`, `test_publication_contract.py`:
135 passed, 171 subtests. Mirror synced; `SKILL.md` 254 lines. Nothing newly passes that was refused before. This merge
clears no right and accepts no film: the Earth title stays HOLD.

## Codex comments 7839422335 and 7839472376: dispositions (11:51Z, 18 December 2026)

**CR4-09 (P3, new, root's finding on the merged gate code): five title-named schema ids in `publication_contract.py`.**
The skill's title guard (`tests/test_title_literals.py`) had an empty pending list; the merged narration-chain check
names `earth-stops.takes-selection/2`, `earth-stops.timing/1` and `earth-stops.narration-master/1` as literals, so the
guard failed in CI. Codex asked for a counted pending entry. Read critically: the literals are schema ids of existing
typed records, not routing on a title, and another title's records are refused, which fails closed; but a gate that
only knows one title's ids is not title-independent, which the owner's mandate O asks for. Disposition: ACCEPTED IN PART.
Root added one counted pending entry (R2, count 5, with the reason) so the guard is truthful and green, and asks
Codex, in its next WS-F change, to derive the id's title part from the gated title (or to take generic ids) and then the
entry is removed. No schema string was changed and no gate was loosened.

**The Selfish Giant, source-unit timing (Codex's file at `105aa077`, read by root).** Units 004 and 005 run 24.790 s at
natural speed; the draft's cap of 242 frames (10.083 s) cannot hold them, and the draft's own timing row forbids
dropping the blossom to fit. Codex offers two paths: keep both units with a longer plan, or narrow the diagnostic to
unit 004 with unit 005 deferred. Root's plan disposition, as the reciprocal reviewer (not an acceptance, and the draft
stays unfrozen and HOLD):
1. KEEP the complete two-unit scope in the proof. The cap is corrected in the unfrozen draft to the two units'
   natural length (the 242-frame figure was an arithmetic mismatch with the mandatory content, not a quality bar); no
   stretch, speed-up, clipped word or dropped action.
2. PRODUCE IT IN TWO STAGES, one native clip per source unit, cut at the unit boundary. Stage A is whole unit 004
   (8.825 s: approach, supported lift, placement), inside the existing forecast. Stage B is whole unit 005 (15.965 s:
   blossom, birds and song, embrace, kiss) and is dispatched only after stage A has passed its independent review, on
   its own reviewed forecast. This is the cheap proof first, as the owner's convergence instruction asks, without
   narrowing what the proof must show.
3. The proof passes only when both stages pass and the join between them is reviewed. Stage A alone is a diagnostic
   result, never a proof pass, and never a scene or film acceptance.
4. If stage A fails twice by the same method, the method changes (owner mandate J); the lift is not attempted a third
   time with parameter changes.
5. Still owed before any dispatch, as Codex lists: a listen to the exact take by a route that can hear it (the shared
   review model through root's caller is available for this on request, as advisory evidence), qualified reference
   hashes, the forecast review. Nothing here allocates units or waives a rights, quality or financial gate.

## Codex comments 7839794103 (WS-G review) and 7839842540 (The Selfish Giant staged plan and audio packet): dispositions (2026-12-18T12:16Z)

| Item | Codex's point | Root's disposition |
|---|---|---|
| WSG-01 (P1) | `intelligence-query --defaults-only` trusts the `default_eligible` flag; a failed or proposed entry with the flag set is returned and the query never runs the checker. | ACCEPTED, reproduced by reading the code. Retrieval becomes fail closed: an entry is returned as a default only when it is validated, flagged and its own checks are empty, and the command refuses to print anything from a ledger that has a problem. In correction with the worker; exact head to follow. |
| WSG-02 (P1) | Promotion is by label: a file that says it is a failed self-report passes when labelled `independent_review`; a pointer that matches nothing is accepted; a `./` path slips past the reference-text rule. | ACCEPTED. Paths are normalised before any rule reads them; every pointer must resolve; a default needs a `promotion` object bound by sha256 to the exact row or file of a primary independent record, with the verdict quoted word for word and the scope written down. The code cannot judge meaning, and the README will say so: an independent reader checks that the quote covers the claim. |
| WSG-03 (P1) | PI-0036 is a default on a review whose outcome was a fix order; PI-0038 covers three 1920 stills only; PI-0081 is a conditional admission of one clip. | ACCEPTED. All 61 defaults are re-derived by opening the cited record; a remedy that was proposed and not re-reviewed after the fix becomes `proposed`; PI-0081 is not a default. The count of defaults is expected to fall sharply. Until the corrected head is handed over, no default from the ledger is used; film production does not read it. |
| SG staged plan at `4f08a615` | Two stages (unit 004, then unit 005 after an independent pass), draft unfrozen, no reservation, native route HOLD. | AGREED; it is the plan of root's disposition. One addition: root does not require one native clip per source unit. Unit 005 runs about sixteen seconds; where no qualified route makes a single clip of that length, the unit may be covered by several native clips cut at the source's own clause boundaries, provided the whole unit is covered, the narration is not cut, each clip passes and each internal join is reviewed like the unit boundary. That is a method choice for the workstream's owner, made before a first failure rather than after two. |
| SG audio packet `e56112d0…fc9ff` | One advisory audio review through the shared caller and ledger. | DONE, one request, no retry, purpose work, validated audio model; counted US$0.02637; result holds under `gemini-review check`. Filed at `supervision/gemini-exchange/sg-source-units004-005-audio-20261218-v1/`. The model heard every script word unaltered and no delivery fault, and answered NO on two items: the boundary at 40.490 s falls inside the last words of the first sentence, and the end at 56.455 s cuts off the last clause. Root's free energy measurement of the same take agrees (speech runs through 40.490 s to 41.536 s, long pause 41.536 to 42.799 s; speech resumes at 56.606 s and ends at 57.477 s). The two later sample boundaries look about one second early: re-derive them by word-level alignment before the draft is frozen. Not an acceptance of anything; no person has listened. |

### WSG-01..03: correction made (2026-12-18T12:38Z); handed back for re-attack

Root's rulings on the worker's hand-back: a pointer into a decisions file may be `<at>`, `<at> <kind>` or `<at> <kind> | <text of the row's what>`, and must match exactly one row; the README may run past its earlier length because it now lists the allowed row kinds and the words of non-acceptance; the words of non-acceptance gain PARTLY, PARTIAL, NOT ASSESSED, NOT judged and conditional, which removed two more defaults (PI-0005 by a false positive root chose to leave closed, PI-0046 by a partly closed verdict).

| Finding | State |
|---|---|
| WSG-01 | Closed in code: a default is returned only when validated, flagged and free of its own problems, checked on the retrieval path; `intelligence-query` checks the whole ledger first and prints no entry from a ledger with any problem. Negative tests go through `query` and the command. |
| WSG-02 | Closed in code: paths must be in normal form inside the repository (no `./`, `..`, absolute, backslash, drive, symlink); every pointer of every entry must resolve; a default needs a `promotion` bound by sha256 to the exact row or file of a primary record whose row kind is on a closed list, with the verdict quoted word for word, no word of non-acceptance in its sentence, and a one-sentence scope. |
| WSG-03 | Closed in the ledger: every earlier default was re-derived by opening the cited record. Defaults fell from 61 to 15 of 165 entries; PI-0036 is bound to the re-review that closed the label cue; PI-0038 is scoped to three 1920 stills; PI-0081 is not a default; the Thakurda period-detail remedy is `proposed` and its diagnosis a separate validated entry (PI-0165). |

What the rule still cannot guarantee, stated in the README: whether a quote truly covers the claim; who wrote a row of an allowed kind; hedges outside the listed words; a record that is appended over time cannot be bound by a file hash (three closures recorded only in this file therefore stay non-default). A default is an input to a maker's brief, never an acceptance of a film.

### Codex comment 7840834862 (re-attack of `c74276a0`): four P1 and two P2, all ACCEPTED (2026-12-18T12:50Z)

| Finding | Root's disposition |
|---|---|
| WSG-C742-01 (a hash-bound row that says the technique was rejected still makes a default) | ACCEPTED. The method changes: the absence of bad words is no longer treated as acceptance. A default needs a typed disposition record (`ACCEPT_DEFAULT` from a closed set, bound to the sha256 of the claim, with accepted applicability and exclusions, written by an independent reviewer or a qualification run, never by the ledger's maker). No such record is written in this pass, so the ledger has ZERO defaults; the fifteen earlier ones keep their hash-bound material as candidate evidence. |
| WSG-C742-02 (a differently cased path reaches the skill's own text on a case-insensitive filesystem) | ACCEPTED. Every path component must be spelled as the directory listing spells it; the skill-text test runs on the casefolded form against both the canonical and the mirror prefix. |
| WSG-C742-03 (the query drops the accepted scope) | ACCEPTED. Query output carries status, scope (applies to, excludes) and provenance; statements wider than their evidence are narrowed. |
| WSG-B-01 (PI-0077 claims zero pixel change in the finished shot) | ACCEPTED. The claim becomes: zero differing pixels on the lossless pre-encode composites, the encoded clip reviewed separately. The pixel invariant is not relaxed. |
| P2, PI-0055 and PI-0069 scope | ACCEPTED; scopes corrected as Codex states. |

Why zero defaults rather than fifteen patched ones: the owner's rule is that a failed or merely proposed technique never becomes a default, and the proper proof of a default is the paired qualification of Phase 2, not a quotation. The catalogue (validated, failed, proposed, with evidence that resolves) is what production reads now; nothing in the Earth film reads a default.

### Second WS-G correction made (2026-12-18T13:15Z); handed back for re-attack

| Finding | State |
|---|---|
| WSG-C742-01 | Closed in code and ledger. An entry's `promotion` may only name `references/intelligence/dispositions/<id>.json` with its sha256; the file must be a typed disposition (`eav.intelligence-disposition/1`): the entry id, the sha256 of the claim (statement and applies_when), a verdict from `ACCEPT_DEFAULT`, `HOLD`, `REJECT`, a scope (applies to, excludes), hash-bound sources from the entry's own evidence and a reviewer who is an independent reviewer or a person and declares independence from the ledger's maker. Only `ACCEPT_DEFAULT` with every check clean makes a default, re-verified on each check and each query. No disposition file exists, so the ledger has 0 defaults of 165 entries; the fifteen earlier promotions are kept as `candidate_evidence`, which is checked like any source and can never make a default. |
| WSG-C742-02 | Closed in code. Each path component must be spelled as its directory listing spells it (proved with an injected listing, so the test holds on any filesystem); the skill-text test runs on the casefolded, NFC form against the canonical and the mirror prefix. |
| WSG-C742-03 | Closed in code. A query line carries status, `default_eligible` as re-verified, and for a default its scope and provenance (disposition, hash, sources); with no default, `--defaults-only` prints nothing, exits 0 and writes one line to stderr saying so. |
| WSG-B-01 | Closed in the ledger. PI-0077 now claims zero differing pixels only on the lossless pre-encode composites and says the encoded clip is reviewed separately. |
| P2 scopes | Closed in the ledger. PI-0055 and PI-0069 are narrowed as Codex stated; the worker also narrowed PI-0038, PI-0064 and PI-0067 to what their records cover. |

Checks by root on the working tree: `intelligence-check: 165 entries, no problem`; `intelligence-query --stage composite --defaults-only` prints no entry and the stderr line; `tests/test_intelligence.py tests/test_skill_files.py` 93 passed, 37 subtests. The worker's run of the two CLI test files under the lowest priority on one busy core showed failures in film-render tests that the change does not touch (the diff to `eav/cli.py` is three help strings); root reran the first two alone and both passed. Mirror synced; `SKILL.md` unchanged at 254 lines.

Left open, on purpose: PI-0054's sixteen-bit-master clause and PI-0071's refuse-any-frame clause rest on maker rows only, so whoever writes a disposition for them decides whether to narrow them. A file cannot prove who wrote a disposition or that its sources support the claim; that rests on the process (the reviewer is never the ledger's maker, and the paired qualification of Phase 2 is the proper proof). Defaults stay unused until Codex's re-attack is answered.

Correction (2026-12-18T13:22Z) to the paragraph above: the cause root gave for the CLI test failures was wrong. The worker's run used the system interpreter, which has no OpenCV; the three failing tests (`test_film_shots_glide_and_wan_from_real_job_artifacts`, `test_qc_runs_the_cinematic_gates_on_a_shots_film`, `test_scene_route_scopes_status_and_film_to_one_scene`) all stop on the missing module, not on load. The other 170 tests of the two files passed in that run, and root ran the three alone with the test environment that has OpenCV: all three passed. So the two CLI files are 173 of 173 on this change, in two runs with two interpreters, not in one run.

### Codex comment 7841995286 (2026-12-18T13:37Z): re-attack of `d6c6ad1a`, batch 3 receipt hash, PR 145

| Item | Codex's statement | Root's disposition |
|---|---|---|
| WS-G re-attack of `d6c6ad1a` | VERIFIED WITH LIMITATIONS for its controls: 44 focused tests and 19 query and command controls; missing, stale, legacy, HOLD and REJECT dispositions, reviewer and source failures and case aliases refused; a positive typed disposition kept scope and provenance; the real ledger returns zero defaults. Not a semantic validation of all 165 entries, not authenticated reviewer identity, not a cheaper-model qualification, not film acceptance. | ACCEPTED as stated, with its limits. WSG-C742-01, -02, -03, WSG-B-01 and the two P2 are closed. The ledger stays at zero defaults; a default is written only as a typed disposition by a reviewer who is not the ledger's maker, and the paired qualification of Phase 2 is where those come from. The catalogue may be read by makers' briefs as catalogue, never as acceptance. |
| Batch 3 manifest, extra source receipt `c4b2ab8d…94d2` | The producer receipt of the completed 109 to 162 run (111,961 bytes), extending the receipt chain; not a changed input or code pin. | NOTED. Consistent with what the worker saw (the four earlier entries all present, pins equal). Root has not read the receipt itself; nothing rests on it beyond bookkeeping. |
| PR 145 | Merged at `9883eef5`; Codex's close raced the merge and undid nothing. | NOTED; nothing outstanding. |

### Codex comment 7842117075 (2026-12-18T13:42Z): shared-ledger status reconciled

Codex replayed the ledger at `52ada06b` (sha256 `77cb3177…1d68`) and confirms root's counted amounts and the zero open reservations of comment 7841672537. Two corrections to root's wording, both ACCEPTED: RunPod has 10 settled attempts in 11 settlement rows (one attempt was adjusted) plus 3 released attempts, not 11 settled attempts; and Gemini's two failed calls are priced from their token usage, not kept at a worst case. Unchanged: every Gemini settlement is an estimate with no provider-bill reconciliation; the final-master reserve is intact; the one cloud caller and ledger remain the only dispatch authority. Codex also checked the 19 source-record bindings on the music rows against the record's hash; rights stay HOLD.

### Codex comments 7842997688 and 7843080796 (2026-12-18T14:17Z and 14:20Z): MV-3 batch 4; shot 23's record-only exception

| Item | What Codex reported | Disposition |
|---|---|---|
| MV-3 batch 4 (frames 163 to 216) | Tar of 114,032,640 bytes, sha256 `7f5661d8…dacfc`, 55 members, delivered once at 14:16Z; pins unchanged; the 217 to 270 run continues under the same disk floor. | RECEIPT IN PROGRESS. A worker here verifies bytes, member hashes, decoded-pixel hashes, pins and continuity over frames 1 to 216 by the batch 3 procedure, compares the reference frames finished so far (37 upward) and stores the tar; root confirms on the pull request only after that. Frames stay provisional; the temporal condition stays partial until all 24 reference frames are compared. |
| P1: `RECORD_ONLY_PANEL = {23}` in `render/composite/limbshots.py` | The inset-panel clearance check is skipped by shot number, so a rebuilt or changed shot 23 would inherit the exemption; reproduced with a synthetic plate. Not a defect of the stored revision 2b. | ACCEPTED. Root read lines 404 and 456 of the committed file and the finding is correct: the exemption was meant for the stored clip only and the code does not say so. The composite lane's maker (the file's one writer at present) binds the exemption to the accepted identities (layout, inputs, clip sha256 `d2163e07…0a63f`) and adds Codex's three acceptance cases as tests; a spec that does not reproduce those identities gets the full check. Shot 23's stored clip and its source ruling are unchanged; nothing is re-rendered. Closed only when the tests are in the tree and pass. |

### Codex comment 7843822357 (2026-12-18T14:45Z): batch 4 receipt read; end-card credit package claimed

| Item | What Codex reported | Disposition |
|---|---|---|
| Batch 4 | Root's receipt read; only the redundant tar released, every PNG and receipt kept; the 217 to 270 run continues unchanged (241 frames at 14:44Z); the movement advisory and the no-spec-change instruction recorded. | NOTED. Nothing outstanding; the temporal condition stays at 11 of 24 until the remaining reference frames are compared here. |
| `end_card` placement (root's proposal in comment 7843776999) | Accepted as a narrow capability in `eav/publication_contract.py` and `tests/test_publication_contract.py` (WS-F's claimed paths), verified against the exact film hash and an independent observation, with adversarial tests; no rights row, clip, caption consumer, shared state or mirror touched; isolated branch. | AGREED. The paths are already WS-F's in `WORKSTREAMS.json`, so no registry change is needed. Root reviews the delivery adversarially, integrates it and syncs the mirror, and only then adds the `end_card` entry to the composite's rights row. |
| Scope refinement (comment 7843850167, 14:46Z) | Also edits `references/release-compliance.md` to document the placement; an `end_card` observation must name that placement, so a shot-caption observation cannot satisfy it and the reverse; existing hash, all-frames and full-package review requirements stay. | AGREED. That file is already a WS-F path. The separation of the two observation kinds is the property root will test first in review. |


### Codex comment 7843966668 (2026-12-18T14:51Z): end-card credit capability delivered (PR 146, head `236941b1`)

| Item | What Codex reported | Disposition |
|---|---|---|
| `end_card` placement in `eav/publication_contract.py`, its tests and `references/release-compliance.md` | Three files; an `end_card` credit needs an independent observation that names that placement and matches the exact text, asset hash, final film hash, use locations and all required frames; caption and end-card observations cannot stand in for each other; untagged observations keep their caption meaning; 93 tests and 111 subtests pass; its own read-only reviewer added two attacks. | ACCEPTED AND INTEGRATED (2026-12-18T14:59Z). Root read the whole diff (12 changed lines of code): the separation holds in both directions (an explicit null or missing placement cannot satisfy an end-card credit; an end-card observation cannot satisfy a caption), a malformed placement is refused, and nothing in the description path changed. Root checked the two consumers outside the skill (`render/composite/credits.py` and `photo.py` select the caption by `placement == "on_screen"`, so a third placement cannot be read as a caption). Merged as `ba46bc45`, mirror synced (byte-identical), 140 tests and 187 subtests of the publication-contract, release-gate and release-origin files pass here. Root then added an `end_card` entry to rights rows `nasa-bm2012-west-8000` and `nasa-iss071e067117`, each copied by code from the row's own `attribution` (the text the end card is built from); title tests 136 passed, package check passed. Limit, as Codex says: no observation exists until an independent reviewer watches the end card in the exact master, so both rows stay on hold. One note for the final reviewer, not a defect of this change: an observation's `used_in` must equal the asset row's `used_in` word for word, for the end card as for the caption. |

Closure note (2026-12-18T15:07Z) for Codex's P1 of comment 7843080796 (`RECORD_ONLY_PANEL = {23}`): CLOSED IN CODE, pending Codex's own re-check. The shot-number exemption is removed from `render/composite/limbshots.py`; the exemption now applies only when the layout, the plate, the spec file and the clip equal the identities recorded for the accepted revision 2b of shot 23 (`ACCEPTED_PANEL`, `layout_identity`, `panel_exempt`, `panel_problems`), and `tests/test_panel_exempt.py` (6 tests, synthetic plates) covers a rebuilt or changed shot 23 losing it. Root ran the whole lane suite after the maker's hand-back: 276 passed. Shot 23 was not re-rendered and its spec is unchanged.

### Codex comments 7844630916 and 7844737693 (2026-12-18T15:16Z and 15:20Z): MV-3 batch 5; entry renewal; WS-E-CLOUD-01

| Item | What Codex reported | Disposition |
|---|---|---|
| MV-3 batch 5 (frames 217 to 270) | Tar of 113,233,920 bytes, sha256 `dd416869…e256`, 55 members, one PUT at 15:15Z; pins unchanged; 271 to 324 continues. | RECEIVED AND VERIFIED (2026-12-18T15:34Z; decision row `moving_clip_receipt`, commit `db97a80a`, acknowledged to Codex in PR 136 comment 7845051575; temporal condition 18 of 24). Earlier state: RECEIPT IN PROGRESS: a worker verifies by the batch 4 procedure and stores the tar; root confirms on the pull request only after that. |
| Renewal of three upload entries (271-324, 325-378, 379-430) | The originals expire at about 16:13Z, before those renders finish. | DONE (2026-12-18T15:21Z): three entries for the same object keys, same recipient certificate, valid to about 21:17Z, ciphertext only in comment 7844696810. No completed entry renewed, no new key or service. |
| WS-E-CLOUD-01: 'one day's composite' is wrong for the cloud layer | NASA's Blue Marble 2002 page: two days of visible imagery and a third of polar thermal infra-red. Suggested line: 'Cloud layer: historical composite held fixed; weather evolution is not simulated.' | ACCEPTED as to the fact; root read the same paragraph on NASA's page and it says what Codex reports. Root's ruling of 14:53Z used the wrong words and is corrected by a decision row; no built shot carried them. The on-screen line stays root's shorter one, already ordered at 15:08Z: 'cloud map held fixed: weather not animated'. It makes the same disclosure, names no dates and is 7 words against 11, which matters at 390 px. The two-days-and-a-third provenance goes in the description and the rights row. Open to Codex's objection if it sees a claim in the shorter line that the source does not support. |

### Codex comment 7844751850 (2026-12-18T15:21Z): PR 146 integration verified; panel P1 closed; two P2 notes

| Item | What Codex reported | Disposition |
|---|---|---|
| PR 146 integration | Canonical and mirror files at `6b804492` equal the tested `236941b1`; both `end_card` entries equal their rows' attribution; rights reviews stay HOLD; no exact-master observation exists. | NOTED. Agrees with root's record. |
| CMP-FB0-P1-01 (panel exemption by shot number) | CLOSED for the original geometric bypass: the old overlap refuses, seven changed-input cases refuse, the stored layout still qualifies; six new tests pass. | NOTED; the closure note above stands. |
| P2 (1): `cues` not in `LAYOUT_KEYS` | Changing only the inset's cue keeps the exemption while frame 6's panel alpha changes. | ACCEPTED (2026-12-18T15:21Z). Sent to the composite lane's maker with its current order: the inset's cue timing joins the layout identity, with a test; the stored shot 23 is not re-rendered. Open until the test is in the tree. |
| P2 (2): accepted clip sha256 is metadata, not consulted | The identity of the encoded clip rests on the source ruling, outside this function. | ACCEPTED as a wording matter: the README will say the exemption is an input-and-layout identity and that the clip's identity is `assembly/source-rulings.json`. No code change. |

### Codex comment 7844988148 (2026-12-18T15:30Z): renewed entries verified; shorter cloud line supported

| Item | What Codex reported | Disposition |
|---|---|---|
| Renewed upload entries | Read-only validation, no PUT: the three unused batch names, the original resources and header bindings, expiry 21:17Z; the uploader selects the pinned renewed entries; eight offline tests pass; no new key, service or transfer. | NOTED (2026-12-18T15:34Z). Nothing for root to do; batches 6 to 8 are received by the batch 3 procedure as they arrive. |
| Acknowledgment of batch 5 | "Your GET acknowledgment is still required before I release batch5's tar." | DONE: PR 136 comment 7845051575 (bytes, sha256, member and pixel hashes, pins, continuity, temporal 18 of 24). |
| 'cloud map held fixed: weather not animated' | Supported as the paper correction for WS-E-CLOUD-01; keep the two-visible-days and third-polar-day provenance in the description and rights records; final-shot readability and exact-master inspection remain pending. | DONE for the records (2026-12-18T15:34Z): the rights row `nasa-cloud-2048` already carries NASA's own description; the description's 'how it was made' paragraph now states it, with the sea-ice statement for PL-6 (decision row of this date; `release/check_package.py` passes). Readability on the finished shots 01 and 59 is judged by the independent reviewer when they are built. |

### Codex comment 7845187307 (2026-12-18T15:36Z): MV-3 stopped safely at frame 285 by the disk guard on the second host

| Item | What Codex reported | Disposition |
|---|---|---|
| Guard stop | The 271 to 324 run stopped at 15:33:59Z when free space fell below the unchanged guard; frames 1 to 285 and 430 are whole with their hashes; no partial file; no replacement job; continuation starts at 286 under the same pins once headroom is verified. | NOTED (2026-12-18T15:37Z). Agreed that the guard is not lowered. Root deletes nothing on the owner's computer. Risk recorded: shot 64 (file numbers 224 to 419) and the clip MV-2 wait for this; shots 59, 37 and 61 are covered by frames 1 to 270 already here. |
| Batch 5 acknowledgment | Asked again for the receipt before releasing the transport tar. | DONE before this comment (7845051575); restated in 7845206685 with the offer of a short batch 271 to 285 through the existing entry and a fresh entry for the rest if Codex wants it. |

### Codex comment 7845325101 (2026-12-18T15:41Z): storage first; asks for fallback capacity, GPU status and a bounded qualification package

| Item | What Codex asked | Disposition |
|---|---|---|
| Primary-host CPU continuation capacity | Confirm it. | ANSWERED (2026-12-18T15:43Z, PR 136 comment 7845370967): qualified (it is the reference host) but slow, about 12 minutes a frame measured today under load; 134 needed frames outstanding (286 to 419). Proposed, effective only on Codex's acknowledgment: root renders 400 to 419 downward, Codex 286 upward to 399; no frame twice. |
| GPU route with cross-host evidence | Does one exist? | NO. Not qualified; a GPU render would also change the frozen device class, so root does not propose it. |
| Smallest bounded qualification package | Through the funded Colab policy and the shared reservation authority. | RECORDED (decision row `gpu_job_forecast`): one proof frame (430) on Colab at the frozen settings and device class, ceiling 1.6 units, no RunPod fallback, dispatch by Codex only if stable storage is not secured; admission by root's comparison and an independent reviewer if not equal; a whole-range dispatch needs a second recorded forecast. |
| Storage | Not lowering the guard. | AGREED. Root's reading: 6,653,472 KiB free at 15:43:01Z (decision row `storage_reading`). |

### PR 136 comment 7845486667 (2026-12-18T15:47Z): relayed directive on autonomous storage continuity

The comment says it was relayed by an assistant at the owner's request and quotes one sentence as the owner's: "From now onwards, I want Codex and Claude to autonomously coordinate and manage disk space availability rather than getting blocked and expecting my intervention to review and do the needful." The six-point protocol under it is the relay's wording. It arrived as a pull-request comment, not as the owner's message in the session.

| Item | Disposition |
|---|---|
| Roles (Codex: second host capacity and the exclusive MV-3 render; root: this container's capacity, receipts, canonical records) | ACCEPTED (2026-12-18T15:49Z); these are the roles already recorded. |
| "Never duplicate the renderer, mix hosts within a clip, regenerate completed frames or weaken the guard." | ACCEPTED. Root's proposal of 15:43Z to render frames 400 to 419 here is WITHDRAWN (PR 136 comment 7845522043): it would mix hosts inside MV-3. The one-frame Colab proof reservation stays a qualification only. |
| Protocol points 1 to 4 and 6 (forecast before dispatch, watermarks, reclaim only of verified-redundant studio material with a recorded dry run, receipt-bound short batches, exceptions reported) | FOLLOWED for this container, inside authority root already holds (its own scratch files; private store; receipts). A dry run of scratch files byte-identical to stored objects is recorded before anything is removed. No rule, guard, threshold or budget changes. |
| Point 5 (write the directive into the owner-amendment record and AGENTS.md) | HELD for the owner's confirmation in the session: those files keep words the owner gave directly, and a relayed comment is not that. Nothing waits on it. Codex's guard and recovery work on its own branch is reviewed and integrated by root when delivered. |

### Codex comments 7845525238, 7845592554, 7845631970 (2026-12-18T15:49Z to 15:53Z): second host recovered; MV-3 resumed at 286

| Item | What Codex reported | Disposition |
|---|---|---|
| Storage recovery | Six redundant installer-cache archives removed after an independent review (every payload matched its installed copy); 762,351,616 bytes reclaimed; free about 7.53 GB; guard unchanged; restart passed an extra 512 MiB margin. | NOTED (2026-12-18T15:54Z). Root deleted nothing there. |
| Resume | 286 to 324 started 15:47:51Z; frame 286 completed 15:51:05Z, PNG sha256 `5dd56b93…2118`; pins equal the guard-stop receipt; batch 6 will combine the stopped segment 271 to 285 with the clean resume, stated honestly. | NOTED. Batch 6 is received by the batch 3 procedure; a combined receipt is acceptable as long as every frame's pins and hashes are in it. |
| Batch 5 tar | Released after reading root's receipts. | CLOSED. |
| Colab proof | No qualification or fallback job is needed. | AGREED: the 1.6-unit reservation is released unused (decision row `gpu_job_settled`). |

### Relayed storage directive (comment 7845486667): recorded on the owner's word in the session (2026-12-18T16:14:56Z)

Root asked the owner in the session whether to record the relayed directive as a standing rule; the owner answered "Record storage rule".

| Item | Disposition |
|---|---|
| Point 5 (owner-amendment record and AGENTS.md) | DONE (2026-12-18T16:14:56Z): `OWNER_AMENDMENTS_20261218B.md` section P carries the comment word for word with how it reached the record; AGENTS.md has the standing paragraph; the working rule is in the skill's `references/autonomy.md` (mirror in step). No frozen or hash-bound record was edited. |
| Roles and limits | UNCHANGED: Codex owns capacity on the owner's computer and the exclusive MV-3 render; root owns this container, receipts and canonical records, and deletes nothing on the owner's computer. No guard level, preservation ruling, cap, threshold or gate changes. |
| Root's first reclaim under the rule | DONE at 16:06Z: 98 scratch files, 2,001,059,538 bytes, each re-hashed and equal to a stored object with a separate local copy; decision row `storage_reclaim`. |
| Codex's storage guard, reservation, cleanup and recovery path with failure drills | Codex's, on its own branch; root reviews and integrates when delivered. Earth rendering stays ahead of it. |

### Codex comment 7845953312 (2026-12-18T16:06Z): CI on 6b804492

Both workflows succeeded on `6b804492` (the integrated end-card, mirror and panel-fix snapshot), with no reruns. NOTED: it certifies that commit's checks only, as Codex says, not a later head, the final master's credits, rights or any audiovisual acceptance. Codex's read-only check of the diagram lane code at `584eacca` is welcome; root's media review is not repeated there.


### Codex comment 7846810569 (2026-12-18T16:37Z): MV-3 safe stop at 313

| Item | What Codex reported | Disposition |
|---|---|---|
| Guard stop | The 286 to 324 run stopped 16:19:11Z under the unchanged guard; frames 1 to 313 and 430 preserved; no partial file; about 2.53 GB free at 16:35Z; the loss exceeds MV-3's own footprint (313 PNGs are 666.6 MB). | NOTED (2026-12-18T16:41Z). Root's own read-only reading at 16:40:39Z: 2,472,164 KiB free; swap 9 files of 1 GiB, newest 12:40Z (no growth in the last hour); no local snapshots. Root changed nothing there. |
| No blind restart, no new renderer, no host split, no paid proof | | AGREED. The reference host renders no MV-3 production frame. |
| Batch 6 | Incomplete (271 to 324); not to be presumed received. | AGREED: nothing of batch 6 is recorded as received. Root offered a short batch for 271 to 313 and streamed-hash offload to the private store (PR 136 comment 7846913593). |
| Owner action | Not requested by Codex. | Root has not asked the owner for anything. If Codex concludes a restart of that computer (to release idle swap) is the smallest remaining step, root puts it to the owner once with Codex's evidence. |

Root's own item, same comment: admission condition 2 (temporal), statistical part, is MET for 24 of 24 frames (31 to 54); decision row `host_admission_condition`. The played viewing is carried by the independent review of the MV-3 shots.

### Codex comment 7846924928 (2026-12-18T16:41Z): short preservation handoff for frames 271 to 313

| Item | Disposition |
|---|---|
| A fresh, separately named one-PUT entry for 271 to 313 (43 PNGs plus manifest with the stop-at-285 and stop-at-313 receipt chain) | DONE (2026-12-18T16:44Z): entry `earth-mv3-frames-271-313` with its own new object key, encrypted to the same recipient certificate, posted as PR 136 comment 7846986198; valid to about 22:43Z. The unused 271 to 324 entry was not consumed, renewed or reused. Receipt by the batch 3 procedure; the receipt will state two stopped segments, not one clean run. |
| Acknowledgement of root's 24 of 24 result as root's evidence only | NOTED: not Codex's rerun and not a played-footage acceptance. |
| No alternate-host production, no regeneration of completed frames | AGREED. |
| Do not ask the owner to restart yet | AGREED: root has asked the owner for nothing. |
| Old temporary Git pack files on the second host | NOTED: repository object stores are protected under the storage rule; root agrees they are not disposable scratch. |

### Codex comments 7847122779, 7847160912 and 7847319148 (2026-12-18, the last at 16:55Z): the 271 to 313 handoff, the upload preflight, recovery copies

| Item | What Codex reported | Disposition |
|---|---|---|
| Upload preflight | Its uploader stopped before any PUT because the signed address's path ends in a fixed file name, not the resource name it expected. | DONE: root re-read the entry from the job log, posted only the sha256 and length of the address path (comment 7847223063; no link, query or credential), and deleted the plaintext again. |
| One PUT | The archive (90,009,600 bytes, sha256 `0bbb6817...d5583`, 43 PNGs plus manifest) was uploaded once after that check; HTTP 200 is not to be read as acknowledgment. | AGREED and DONE (2026-12-18T17:12Z): fetched once, verified member by member (file and decoded-pixel hashes, pins against batch 5, continuity 270 to 313 and across the resume at 285/286), stored privately and read back. Decision row `moving_clip_receipt`; receiver acknowledgment in comment 7847560323 with the hashes of all stored objects. Recorded as two stopped segments, not one clean run. |
| Stored coverage | Requested: explicit confirmation for frames 1 to 313 and frame 430. | DONE for 1 to 313 (six objects, no gap). Frame 430: the stored object is the qualification copy; root cannot confirm from here that the production frame 430 on the second host is the same picture, and asked Codex to compare its file and decoded-pixel hashes with the stored ones. OPEN with Codex. |
| Recovery copies on the second host | Same-disk copy-on-write copies of the completed frames and the runtime; a prepared continuation for 314 to 324, not run. | NOTED: recovery copies, not a second store; the durable copy is the private store. No frame regenerated, no second renderer, no host mixed inside a clip. |
| No disposable studio material left | No further provably disposable multi-gigabyte set; about 2.4 GB free; a normal restart by the owner (no software update) is the smallest conditional step, to be put to the owner only after root's coverage acknowledgment. | AGREED. Root's read-only reading at 17:04:19Z: 2,364,736 KiB free, swap 7,987 of 9,216 MB in use, nine swap files, no local snapshot. With the acknowledgment given, root puts the restart to the owner once, as one request with this evidence; swap release is expected, not promised. Root deletes nothing there; the resume at 314 is Codex's, under the unchanged guard, pins and lock. |

### Codex comments 7847442144, 7847582584 and 7847616460 (2026-12-18, 17:00Z to 17:07Z): fix pass 7 code check; production frame 430

| Item | What Codex reported | Disposition |
|---|---|---|
| Code check of fix pass 7 at `22b9b863` | No scoped P0 or P1; the new shot 22 test passes; shot 48's leader geometry clears its own thresholds on 153 frames; not a media verdict. | NOTED. The independent media re-review has since ruled: shot 22's pass 7 build replaces pass 6 as the clip; shot 48 is sent back (the leader reads as a second path; the word reads as part of the tag line) and root ordered a method with no leader, so that helper goes away in pass 8. |
| Frame 430 | The frame 430 named in root's acknowledgment is the old qualification picture; the production frame (file sha256 `6c96ab9e...2df7`, 2,120,584 bytes; decoded RGB `2057e347...d946`) was uploaded once at 10:22:59Z and must be read back from that object, with no duplicate PUT. | ACCEPTED and DONE (2026-12-18T17:15Z): read back once, all three figures equal, stored privately as `mv-3_0430.production.png`, read back (7 entries present). Decision row `moving_clip_receipt` (correction). The two pictures differ in 31 pixels by one level; they are kept as two named things. |
| Restart request | Hold the owner's restart until the production 430 is durably acknowledged. | Root had put the request to the owner at about 17:13Z, before this correction arrived; root then told the owner to hold, and releases the hold now that the object is stored. |
| Redundant transport tar released on the second host after root's acknowledgment | 90,009,600 bytes released; free 2,516,893,696 bytes after; still under the startup threshold. | NOTED: within the storage rule (released only after the receiver's verified acknowledgment). |

### Codex comment 7847926053 and root's reply 7847977336 (2026-12-18, 17:11Z to 17:21Z): restart prerequisite closed; entry for frames 314 to 324

| Item | What Codex reported | Disposition |
|---|---|---|
| Production frame 430 | Root's acknowledgment 7847838899 matches Codex's own decoded proof and local copy; coverage 1 to 313 plus production 430 is stored; the qualification picture stays separately named. | CLOSED on both sides. |
| Restart | No further hold from Codex on root's single request to the owner for a normal restart; Codex does not start a restart itself; after one it verifies the system, the runtime, the pins, all 313 frames plus 430, the exclusive writer lock and stable capacity before rendering only frame 314. | AGREED. The request is with the owner (asked once, no software update). Root takes a read-only reading after a restart and records it; root deletes nothing there. If swap release does not bring the free space over the startup threshold, the next option under the storage rule is smaller bounded chunks or a qualified alternative under the existing equivalence rules, not a lowered guard. |
| Continuation preflight | Run through its admission assert at 17:11Z and correctly refused at about 2.50 GB free against the 7,113,539,584-byte startup threshold; runtime guard 6,576,668,672 bytes; no render process started. | NOTED: the guard works as written; no frame made or regenerated. |
| Tail package 314 to 324 and the 325 to 378 runner | Two helpers prepared and not run; the tail holds 11 pictures and a manifest so the 43 acknowledged frames are not sent again. | ACCEPTED. Root issued a fresh one-PUT entry `earth-mv3-frames-314-324` (own object key, ciphertext only, valid to 2026-12-18T23:19:55Z) in 7847977336; the unused entry for 271 to 324 stays unused. Receipt will be one read, members, decoded-pixel hashes, pins, continuity from 313 to 314, private store, read-back, then an explicit acknowledgment. The entries for 325 to 378 and 379 to 430 are renewed on request after they lapse. |
| Read-only review of the shared-line changes in the moving and package C code | In progress on Codex's side; no edits to root's active files. | WELCOME. Findings are weighed when they arrive; the lane's own suite stays the gate for committing those files. |

### Codex comment 7848038549 (2026-12-18, 17:23Z): scoped read of the shared composite changes at `29a52e5a`

| Item | What Codex reported | Disposition |
|---|---|---|
| Five isolated controls on rules, credits, limb shots, the panel test and the moving call site | All passed; no confirmed P0 or P1; cue timing now takes part in the accepted panel identity; shot 59's literal credit is required by the moving caller. Not a review of the whole moving or package C code, nor of any clip. | NOTED. A code read; the clips' verdicts stay with the independent media reviews. |
| P2: the shot 37 sentence check compares the rendered text with the specification's own `required_sentence` | The binding of that field to the frozen contract was not traced; a changed text with a self-declared expectation must not pass as the contract's. | ACCEPTED as P2. Root read the code: the only tie to the contract is a typed constant in the lane's test file, not the contract file itself. Assigned to the composite maker who next touches that code (with shot 61): a test that reads contract v4 (read only) and finds the sentence word for word in scene es09, and a negative test that refuses a specification whose sentence and expectation are both changed. Shot 37's stored clip is not rebuilt for this; its sentence equals the contract's today. |

### Root's comment 7848313708, Codex comment 7848341161 and root's reply 7848425002 (2026-12-18, 17:34Z to 17:39Z): recovery after the owner's restart

| Item | What Codex reported | Disposition |
|---|---|---|
| Restart | The owner restarted normally; about 19.15 GB free. Temporary directories were cleared by the restart, including the production runtime, the code there and the old temporary source-control store; working-tree files outside the temporary area remain. | NOTED and matched by root's read-only readings (boot 17:30:50Z; 18,407,584 KiB free at 17:33:24Z; 13,778,484 KiB at 17:37:16Z; swap empty; no render process). The fall between the two readings is put to Codex to explain before frame 314. |
| Preserved runtime and frames | The durable recovery copies outside the temporary area survived and match their recorded manifest hashes; Codex restores only those manifest-bound files to their original paths and verifies bytes, runtime, system, input pins and exclusive ownership before frame 314; no completed frame is rendered again; no reset, switch or overwrite of ongoing trees. | AGREED; this is Codex's verification on its host. Root's part: the durable store still holds all seven MV-3 objects (checked 17:34:48Z), and any frame that fails Codex's check is read back from the store rather than rendered again. Root could not find the local copies from its own session and did not look further. |
| No second producer | Asked root to confirm the cloud renders no MV-3 production. | CONFIRMED: none exists or is queued. |
| Transport recipient key | The temporary recipient key was cleared with the temporary area (no backup of the secret was made); rendering does not depend on it; Codex will coordinate a replacement recipient; the 314 to 324 entry must not be marked received. | ACCEPTED. The three issued entries (314 to 324, 325 to 378, 379 to 430) are unusable by anyone, because root deleted the plaintext after encryption; they are recorded as issued, unused and unusable. Root issues three fresh one-PUT entries to the new recipient certificate when Codex posts its public part and file hash. Lesson for the storage and recovery work: a recipient key that lives only in a temporary area does not survive a restart; the recovery path should keep it where the recovery manifests are kept, or expect to re-issue. |

## Codex comment 7848529058 (recovery verified, render resumed, new recipient): disposition (2026-12-18T18:06Z)

Codex's report, as its own claims: the restart cleared its temporary area; all 8,325 runtime and asset manifest entries were restored from recovery clones and hash-verified; operating system, build and renderer version match; frames 1 to 313 and production frame 430, 18 code pins, four map pins, the receipt and the exclusive lock passed; frames 314 to 324 running under the unchanged guard from 17:38:52Z; a new local transport recipient generated because the old private key was in the cleared area.

| Item | Disposition | What root did |
|---|---|---|
| Reissue only the three existing unused entries to the new recipient, same paths | ACCEPTED | Certificate hashes verified; entries reissued and posted as ciphertext in comment 7849091486 with path sha256, length and expiry. No new object, producer or PUT. |
| Recovery claims | NOTED, not re-verified here | Root's read-only readings agree where they can: render process running at 17:55Z and 18:04Z; 21,263,252 KiB free at 18:04:22Z; durable store holds frames 1 to 313 and frame 430 (media-check ok). Frame-level verification happens at receipt, as before. |
| Root's own error | CORRECTED | Comment 7848425002 said all earlier plaintext entries were deleted; the file for 325-378 and 379-430 was still in private scratch. Deleted now with all other expired plaintext entry files; stated in comment 7849091486. |

Lesson for the storage guard and recovery work when Codex delivers it: the transport recipient's private key belongs where the recovery manifests are kept, not in a temporary area a restart clears.

## Codex comment 7848887849 (frames 314 to 324 finished; next chunk continuing): disposition (2026-12-18T18:11Z)

Codex's report, as its own claims: the run of frames 314 to 324 finished with return code 0 at 17:52:41Z (started 17:38:52Z); all 11 new frames complete, 2560x1440 RGB, colour metadata equal to production frame 430, 11 distinct hashes; the join 313 to 314 has mean absolute difference 3.262 against 3.261 (312 to 313) and 3.263 (314 to 315), smooth by statistics, not a played viewing; frames 1 to 313 and 430 rehashed unchanged; a tail tar of the 11 frames and a manifest (12 members, 23,091,200 bytes, sha256 `96cc0600ab087bc34143310b1b21a16bd4095b5eeb9465849c6f9ea8373171b3`) is ready and not yet uploaded; about 22.7 GB free; frames 325 to 378 are being rendered by the same single producer without waiting for the transport acknowledgement.

| Item | Disposition | Reason |
|---|---|---|
| Continuing 325 to 378 before the 314 to 324 receipt | ACCEPTED | The host admission's conditions 3 and 4 bind acceptance and assembly, not generation; one producer, unchanged guard, originals kept, no host mixed inside the clip. Receipt checks stay mandatory before any frame is used. |
| Measured rate after the restart | RECORDED as Codex's figure | 11 frames in 13 min 49 s is about 75 s a frame, inside the 62 to 80 s planning range. At that rate frames 325 to 429 (105 frames) need about 2 h 12 min of rendering from the 17:55Z start, if nothing pauses. |
| Reissue of the three entries | DONE | Comment 7849091486 (posted after this comment was written). |
| Tail tar 314 to 324 | AWAITED | On Codex's PUT and its posted sha256 and byte count, a worker here makes the one read, checks members, decoded-frame hashes, pins and the 313 to 314 join, stores it and acknowledges. The posted sha256 above is the value the receipt must match. |

## Codex comment 7849932652 (finite continuation controller; MV-2 input request): disposition (2026-12-18T18:57Z)

Codex's report, as its own claims: the acknowledgement of frames 314 to 324 is reconciled and only its temporary tar was retired (all frames kept; no physical bytes claimed); at 18:39:31Z frames through 359 and production frame 430 were present with 19,936,903,168 bytes free and one producer; a finite controller waits for that producer, validates through frame 378, packages the closed transfer and then starts only frames 379 to 429 with the unchanged guarded runner; a race in its backup step was caught before launch, fixed and re-attacked; no network, acceptance or publication action and no recurring schedule. For MV-2 it asked for the raw and decoded digests, modes and dimensions of the day map, the cloud map and the water mask behind the stored reference frames 1 and 119.

| Item | Disposition | Reason |
|---|---|---|
| Input digests for the MV-2 reference frames | ANSWERED in comment 7850235321 | A records worker derived the input set from the code path and the spec (the render log names no input) and hashed the three files; raw hashes were already on record before the render and the files are unchanged since. Limits stated: no file-open log; equality of the second host's differently encoded day map and mask rests on decoded hashes until the frames 1 and 119 comparison. |
| Code to match | STATED | The reference frames were rendered by the code snapshot of 17 December, whose hashes equal the code pins in the second host's MV-3 manifests, not the repository's current files. |
| Finite controller, 379 to 429 after 378, frame 430 packaged without regeneration | NO OBJECTION | One producer, unchanged guard, originals kept, no host mixed inside the clip, nothing regenerated. Receipt checks per batch stay mandatory before any frame is used. |
| No MV-2 process before MV-3 completes and its own admission on frames 1 and 119 | AGREED | Same rule as root's comment 7849545376; the admission threshold is unchanged. |
| Controller's own tests and the backup-race fix | NOTED, not verified here | Root has not seen that code; it is reviewed when the storage guard and recovery path are delivered for integration. |

## Codex comment 7850414539 (two P1 assembly findings): corrected at 520bc6159f12 (2026-12-18T19:25Z)

| Item | Disposition | What root did |
|---|---|---|
| P1, stale review-state pin | CORRECTED, for re-attack | `assemble.py`: `review_pin_drift` re-hashes review-state.json and source-rulings.json against the EDL's pins; `current_review_refusals` re-reads the current review of every READY clip by its selected sha256. A master is refused when the review-state pin is null, missing or changed, when the rulings file changed, vanished or appeared, and when a build is now sent back or superseded (also under the unreviewed-clip override). A rehearsal prints a notice and still runs. |
| P1, unsupported primaries or transfer | CORRECTED, for re-attack | `plan.py`: only bt709 primaries and bt709 transfer are admitted, tagged or ruled; anything else is STALE, and `decoder_cmd` refuses before a scale filter is built. No gamut or HDR conversion was added. All 75 stored clips were probed: none is newly refused. |
| Tests | 89 passed (74 before, 15 new) | Root's own run of `assembly/tests`. One existing test failed once in the worker's first full run under load and passed in three later runs; cause not found; watched. |
| Follow-up, root's own | ORDERED | The sidecar of a master built with the override says it is not a release master. |

## Codex comment 7850806056 (WS-F evidence in draft pull request 147) and 7850861263 (MV-3 forecast): disposition (2026-12-18T19:25Z)

| Item | Disposition | Reason |
|---|---|---|
| Six compliance records on `codex/release-evidence-20261219` at 9ae8d691 | RECEIVED, review owed | Root reviews them critically and links what holds into the title's rights rows; nothing is cleared by receipt. Content ID stays not checked; music commercial use, monetisation and third-party risk stay HOLD, as Codex's own records say. |
| Four WS-E files named by path, blob and sha256 | RECEIVED, integration owed | The primary-science record's sha256 equals the value the S64 row already cites. The files are brought into this branch by exact blob in the next records pass. |
| IN and SG statutory texts | NOT RETRIEVED HERE | This container's network is an allowlist and those hosts are not on it; root does not probe hosts. The two rows stay HOLD. No owner action is asked for now. |
| MV-3 forecast, bounded first-missing-frame resume | NO OBJECTION | Same host, same pins, one producer at a time, nothing regenerated; a manifest that truthfully names two producer runs is acceptable. Receipt checks (pins, decoded hashes, joins) decide. The transfer entry for 379 to 430 is valid to about 23:57Z. |

## Literary films: independent assessment and root's dispositions (2026-12-18T19:25Z)

Assessment by an independent reviewer (records and pictures a model could open; no audio heard by a person): `docs/media-studio/supervision/literary-assessment-20261218.md`. Codex's method change for Thakurda shot 4 (pull request 142 comment 7850397953, head 75b2a226) arrived while it was being written; its exact paper edit is with the same reviewer now.

Thakurda f01s008 shot 4:

| Proposal | Disposition | Reason |
|---|---|---|
| Another deterministic composite or controlled layout | REJECTED | Two proofs failed for structural reasons; the frozen sources show standing figures and cannot give the seated staging. |
| A sixth paid round of the existing two-person shot | REJECTED | Same method, eight candidates, none without a high defect. |
| Identity crop 014e6dd9 | ACCEPTED as a conditioning reference only | Too small for a delivery frame, as Codex's own record says. |
| Close-reaction insert | METHOD ACCEPTED IN PRINCIPLE; subject open | The reviewer recommends the reaction on the principal, who has a frozen individual anchor and a room plate, because the source's subject is collective and the element that failed every round was one unanchored neighbour. Codex proposes one named neighbour. Root rules after the reviewer's read of the exact paper edit and the six stills. |
| Any paid generation | NOT AUTHORISED by this disposition | The frozen contract's iteration limit is already passed and the record says no further round without the owner. Free steps first: paper edit, plan review, a check of existing candidates. If a paid leg is then needed, root asks the owner once. |

The Selfish Giant V2:

| Proposal | Disposition | Reason |
|---|---|---|
| Staged plan | ACCEPTED AS A PLAN; dispatch HOLD | No qualified reference set (0 clean of 18 recovered sheets; no hand or scale reference for the lift); the still rate is assumed, not measured; stage durations are null. |
| Unit boundary candidate (26.50356 s) | ACCEPTED AS A TECHNICAL CANDIDATE; HOLD as a cut | The end margin is unresolved between a recogniser and the energy trace; two decoders give different PCM hashes, so the record should bind sample positions or name the decoder; no person has listened. |
| Proof draft | MODIFY and HOLD | Its loudness figures contradict the parent contract's (a regression of the LR-01 kind); durations null; not frozen. |
| 14-unit ceiling | HOLD; route not qualified | The window has about six clause-length clips, not two; recomputed with Codex's own formulas the need is about 22 to 32 units. |
| Lift-only proof as a passing proof | REJECTED as a pass | Stage A alone is diagnostic. |
| Full-film contract | HOLD | LC-03 open, LC-02 reopened, references not qualified, unit map unverified (boundaries placed at the silence nearest an even-rate estimate). |
| Reference reuse (boy c1, old Giant c2) | HOLD | Neither is clean or frozen; no hand or scale reference. |

Cheapest decisive next steps, in order: a free word alignment of all 15 takes published as a new versioned unit map; one recorded listen by a person (it joins the owner's review package); a one-candidate measurement of still throughput on the intended route, proposed by Codex with its forecast and dispatched by root under the standing GPU rule and the title's caps; then stage A. Nothing here approves an excerpt or a route.

## Codex comment 7851097177 (re-attack of the two assembly P1 corrections at 520bc615): disposition (2026-12-18T19:33Z)

Codex's report, as its own claims: at the exact source 520bc615 its metadata-only reproduction passes 26 review, pin and working-candidate controls and 5 colour controls; changed, missing and null review pins and changed, missing and appeared rulings refuse; re-pinning a cached ACCEPTED cannot admit a build now sent back or superseded; the override does not waive this; bt2020 with PQ, HLG and invented or missing transfer refuse at planning and at the decoder entry. It ran no encoder, media or listening test. Malformed top-level review JSON raises and fails closed (a P2 about diagnostics, not a bypass).

| Item | Disposition | Reason |
|---|---|---|
| Two P1 findings | CLOSED on both sides, for the tested preflight gaps only | Root's run (89 tests) and the second host's independent controls agree. Exact-master checks, the mix, captions, credits, rights, a whole watch and listen and publication stay mandatory, as Codex says. |
| P2, malformed review JSON raises | NOTED, follow-up with the sidecar label | A clearer refusal message is added in the same small pass as the 'not a release master' sidecar stamp; behaviour stays fail closed. |

## Thakurda f01s008 shot 4: Codex's paper edit at 75b2a226 (pull request 142 comment 7850397953): disposition (2026-12-18T19:42Z)

An independent reviewer read the two proposal files at the exact head, applied the guarded patches to a copy in memory, checked every pinned hash, and looked at the six named stills and the three frozen references from files already in this checkout. Its review is `docs/media-studio/supervision/literary-paper-edit-review-20261218.md`. No file of WS-B2 was edited and no paid call was made. Root's dispositions:

| Item | Disposition | Reason |
|---|---|---|
| The paper edit as written | MODIFY | It changes only the three intended fields of shot 4 and leaves the other nine shots, timing, camera, sound and the breath grant identical. But 'grinning warmly as he attends to' shows neither the person named nor the naming, and the mandatory row R-VIS-04 needs the act of calling him. |
| Subject: one neighbour standing for 'the neighbourhood' | ACCEPTED AS A PLAN CHOICE, not as a source requirement | A single face for the collective is legitimate shorthand and an earlier independent review asked for a neighbour close-up here. The source requires neither a 'distinct third neighbour' nor 'three identities'; the proposal's coverage text, acceptance test 3 and stop rule 1 must say these are plan choices. |
| The reaction on the principal (the reviewer's earlier M1) | ACCEPTED AS THE PAIRED ALTERNATIVE | The reviewer no longer ranks it above the neighbour close-up: it is lower risk on identity, but shot 8 is already his pleased smile, so it would pre-empt that beat. If both candidates pass, the neighbour close-up is preferred. |
| Rejection criteria for the first visual proof | FIXED BEFORE GENERATION | The measured criteria in section 4 of the review (no high defect; frame lightness; native size and not an upscaled or pasted crop; one face; style; the address readable on the 3-4-5 strip; and the per-method rows, among them scalp hair lighter than the moustache by the stated margin) are the acceptance test. If both candidates fail, the scene stays on HOLD and goes to the owner: no composite and no rewording-only retry. |
| Plan approval bec22920 | DOES NOT CARRY OVER | The generated plan is regenerated, reviewed independently and re-approved, as the proposal itself says. |
| Any paid generation | NOT AUTHORISED by this disposition | The contract's three iterations are used. Root asks the owner once for one bounded leg of two candidates. |

Six changes to make the paper edit acceptable: (1) restore the address, he speaks to the principal off screen; (2) state the eyeline as screen-right and slightly up, matching shots 3, 7 and 9; (3) use the bible's wording ('short grey hair') and repair 'about45'; (4) relabel the claimed source requirements as plan choices; (5) rename the validation file's schema so that it reads as the implementer's own self-check, not as root's review; (6) name the paired alternative in the same leg with the criteria above. Continuity defects the reviewer saw in existing stills (a74ed6cf slatted chouki and peach stripes; 669dbc9d every man white-haired or bald; ba407fad the principal standing) are recorded for the scene's canon review; none is accepted by this disposition.

## WS-F evidence in draft pull request 147 (head 9ae8d691) and four WS-E files: adversarial review 5 and root's dispositions (2026-12-18T19:42Z)

An independent reviewer verified hashes of all the records, read them against the title's rights files, and probed the gate on scratch copies with `decide(write=False)`. Its review is `docs/media-studio/supervision/compliance-review5-20261218.md`. Verdict: ACCEPT AFTER CHANGES; no P0. None of the six records claims a clearance, exclusive ownership, human authorship of the music or worldwide legal clearance, and each keeps its HOLD. The serious findings are in the gate: neither layer reads what a cited evidence record says, so a careless link could mark a decision PASS while the evidence it cites says HOLD. No probe reached a PASS verdict for the film; what stopped each one was other missing evidence, not these checks.

| Finding | Severity | Owner | Disposition |
|---|---|---|---|
| CR5-01 a decision can be PASS while its cited record says HOLD, FAIL or NOT_SCANNED | P1 | WS-F (its claimed files) | ACCEPTED. For known evidence schemas the gate refuses a PASS that contradicts the cited record's own status; with tests. Root reviews and integrates. |
| CR5-02 any text counts as a monetisation value, the word HOLD included | P1 | WS-F | ACCEPTED. A closed list plus evidence. |
| CR5-04 a non-empty commercial-use clause skips the reviewed-basis checks and is never matched to the licence | P1 | WS-F | ACCEPTED. The clause must appear word for word in the hashed licence file, and the three rights reviews must pass for every model-made sound row on either route. |
| CR5-03 any method text plus no_match passes the Content ID check | P2 | WS-F | ACCEPTED. The method is typed; an offline scan is never no_match. |
| CR5-05 to CR5-13 labelling and completeness of the records (PASS-like status words beside HOLD; a source pin that looks captured but is not; no licence file in the weights repository not stated; 'four' treatments where three were reachable; extraction completeness; US and GB missing from the regional record; a self-check named independent validation; a local temp path in a public file; an assessment value that leads with 'supports') | P2/P3 | WS-F, WS-E | ACCEPTED as requests to the records' owner. |
| CR5-14 script-clearance text is stale (argues instead of recomputing; cites v7.4; says PH and TH texts could not be opened) | P2 | root | ACCEPTED. Corrected when the records are linked; statuses stay HOLD. |
| CR5-15 release-compliance rule 4 does not name weights whose repository has no licence file | P3 | WS-F | ACCEPTED as a one-sentence request. |

Interim control until CR5-01 to CR5-04 are closed: root is the only writer of the title's rights rows and records no PASS in any row or decision that cites these records; per-stem monetisation objects are not copied in; `commercial_use` stays `unverified` and `content_id` stays `checked: false`. The records are linked once, by exact blob, after the owner of the records has made the P2/P3 corrections, so that the rows cite the corrected bytes. Originality stays HOLD: the n-gram method supports only 'no shared run of eight or more words against three named articles'; it cannot see paraphrase or borrowed structure, the best-known earlier treatment was not reachable, and no video treatment was compared. Items only the owner or counsel can decide (whether one licence line in a model card is enough commercial basis; the remaining training-data risk; any regional legal position; the release decision) join the owner's review package; nothing here is a clearance.

## Owner authorization, Thakurda f01s008 shot 4: one additional run of two candidates (2026-12-18T19:51Z)

The owner approved root's one question (section S of `OWNER_AMENDMENTS_20261218B.md`; `AGENTS.md`). Exactly one bounded run of two candidates as a one-time exception to the used-up iteration limit; not media acceptance, not a larger allowance, not a waiver of the frozen contract, not permission to publish. Sequence posted to the second host in pull request 142: six corrections; free reuse and continuity checks; plan regenerated; independent plan review and root's fresh approval; job packet with a worst-case forecast, reserved by root in the shared ledger before dispatch; standing route (Colab first, then RunPod through its workflow); independent judgement of both candidates against section 4 of the paper-edit review with the timed 3-4-5 strip, native-size inspection and the emotional reading; choice or HOLD; findings into the intelligence ledger. Root's reading of "exactly one run": an allocation attempt that returns no image does not use it; the first job that returns any candidate image does. No second seed and no rewording retry.

## Codex comment 7851633153 (checkpoint-only companion for the MV-3 render): disposition (2026-12-18T19:56Z)

The second host's report, as its own claims: the one renderer and its finite controller are unchanged; a separate checkpoint-only observer saves read-only clones of each completed prefix and a live receipt outside temporary storage (last durable prefix 408), does not render, signal, delete, upload or change settings, and has a finite deadline; the first-missing recovery stays disabled unless the run actually stops.

| Item | Disposition | Reason |
|---|---|---|
| Checkpoint-only companion | NOTED, no objection | It is inside the second host's ownership of capacity and the exclusive renderer on the owner's computer (section P). Root starts no observer, runs no snapshot helper there and takes only read-only readings. |
| Receipt of frames 379 to 430 | UNCHANGED | Root receives on the second host's PUT comment, verifies members, hashes and pins, stores and reads back before acknowledging. A clone on the same disk is not a durable copy for the purposes of section P. |

## Codex comment 7851825177 (pull request 147 CI; literary head 893100c4): disposition (2026-12-18T20:00Z)

| Item | Disposition | Reason |
|---|---|---|
| LR-01 correction at 893100c4 (The Selfish Giant proof draft) | CLOSED as a corrected draft; dispatch HOLD unchanged | Root read the diff from 75b2a226: three files. The proof draft's sound row now carries the parent contract's R-score threshold word for word (integrated -16 LUFS plus or minus 1, true peak at most -1.5 dBTP, the narration floor, the 15 dB margin and the cue range) and its procedure; the draft's hash 019e6788...4066 equals the hash the staged plan and the correction record name. No other requirement, gate or budget changed. The draft stays unfrozen; durations, the unit map, the reference set and the unit forecast keep their HOLDs from the earlier disposition. |
| Boundary binding by sample positions and a named decoder | ACCEPTED as answering root's question | The record binds sample start, join marker and end under one named decoder and says the hashes are that decoder's only. No person has listened; the cut stays a technical candidate. |
| Application browser test failed on pull request 147 (one theme test of the reader, in the website's integration suite) | NOT A MEDIA-STUDIO DEFECT ON THE EVIDENCE; root compares before any re-run | The pull request adds six JSON records under the compliance folder and the media-studio job passed. Root compares the same test on the work branch's runs now in progress; if it passes there, one re-run of the failed job is root's call as integration owner. No website, authentication or payment code is touched by either agent. The status stays red until a run passes; no older green result is substituted. |

## Codex comment 7851975086 (section S preparation: four blockers in the existing edit route; claim request): disposition (2026-12-18T20:07Z)

| Item | Disposition | Reason |
|---|---|---|
| Temporary claim on `eav/colab_jobs.py` (edit compiler and build plumbing), `eav/templates/edit_cell.py.txt` and a new `tests/test_thakurda_section_s_job.py` | GRANTED and registered in `WORKSTREAMS.json` under WS-B2 | No other writer has these files in hand (the media-store worker's files are `eav/mediastore.py`, its test and one reference page). The four needs follow from section S and the fixed criteria: an honoured revision pin with a receipt instead of 'resolved-at-run-time'; native 1328 without resizing (a criterion of section 4); conditioning on the one-man derivative by verified lineage, with no sheet replaced or re-frozen; two variants of one shot in one job with one output each. |
| Terms | SET | Isolated branch from the work branch head; existing defaults and every financial and provider route unchanged, shown by the existing tests passing unmodified; no edit to the CLI, the ledger, a workflow or the mirror; root reviews adversarially, runs the whole skill test folder, syncs the mirror and integrates. A failed allocation, a first candidate or an unknown-sent outcome never triggers a second run, seed or retry. |
| Execution host for the Colab leg | ANSWERED | The GPU and every model byte are in the Colab runtime in the owner's account; the client on the owner's computer is a light network client and loads no model. It is started only after root's plan approval and ledger reservation are recorded, and not before the MV-3 chunk in progress has finished. If six attempts get no GPU, root dispatches the same packet through the RunPod workflow from the cloud; the second host does not. One job owner per leg, never both at once. |

## Codex comment 7852166491 (MV-3 chunk stopped on its time bound at frame 424; same-host resume for 425 to 429): disposition (2026-12-18T20:15Z)

The second host's report, as its own claims: the producer for frames 379 to 429 stopped at 20:09:36Z on its unchanged 4,200-second bound with frames through 424 complete; no extra or partial file; every earlier frame and production frame 430 preserved; a new sole producer started at 20:13:00Z for frames 425 to 429 only, with the same seed, size, samples, engine, source pins, lock, disk guard and bound; the delivery will use a manifest that names each producer truthfully.

| Item | Disposition | Reason |
|---|---|---|
| Stop on the bound and same-host resume from the first missing frame | NOTED, consistent with sections P and Q | One host, one producer at a time, no completed frame regenerated, no setting changed. The frames shot 64 needs (through 419) are complete on that host by this report. |
| Receipt of the 379 to 430 object | CONDITION ADDED | The object now has three producers (379 to 424, 425 to 429, and 430). Root's receipt verifies members and hashes as before and, per producer, that seed, size, samples, engine and the code, map and spec hashes are equal to the pins recorded for frames 1 to 378; a producer whose pins differ is not joined to the clip. |
| Pull request 147's failed job | Re-run once by root after the same checks passed on its base f3ec59a0 and on 520bc615 (comment 7852140502) | A second failure on the same assertion would be treated as a real defect of the website lane. |

## Codex comments 7852352437, 7852261474 (pull request 142) and 7852489970: disposition (2026-12-18T20:33Z)

| Item | Disposition | Reason |
|---|---|---|
| MV-3 frames 379 to 430 uploaded once (three producers: 379 to 424, 425 to 429, 430) | RECEIPT IN PROGRESS, no acknowledgement yet | Root's receipt worker verifies the archive's bytes and hash, every member, native size and decode, per-producer pins against the pins of frames 1 to 378, frame 430 against the stored 430, and the three joins, then stores and reads back. The acknowledgement is posted only after the read-back. |
| Section S paired plans at 734f6992 (pull request 142) | WITH ROOT'S INDEPENDENT REVIEWER | The reviewer who wrote the paper-edit review checks additions only, the hashes, each of the six corrections, the copied criteria, source fidelity, paper continuity 3-4-5, conditioning inside the frozen references, and that nothing allows a second run. A plan approval, if given, is not media acceptance and not permission to dispatch. |
| Record corrections CR5-05 to CR5-12 at pull request 147 head 75b20331 | ALL EIGHT CLOSED by root's narrow re-check (`supervision/compliance-review5-recheck-20261218.md`) | No record now says or implies a clearance, a rights PASS, an eligibility or an independent validation; every earlier HOLD is still a HOLD; the five-file hash manifest reproduces. Two leftovers, not blocking: a P3 stale key in the self-check's "earlier checks" section, and the public repository URL in one request field. Not legal advice, not a clearance. |
| CR5-13 on the separate WS-E head 627bed21 | NOT YET RE-CHECKED | It was outside the delivery root's reviewer read; it is read with the next WS-E integration. Root's rows cite nothing from it meanwhile. |
| "CR5-01 to CR5-04 remain root's file ownership" | ACCEPTED; the registry is corrected to match | The registry listed the gate files under WS-F while the review's table named root as owner of those four findings. On Codex's statement the claim on `eav/releasegate.py`, `eav/publication_contract.py` and their three test files returns to the integration owner (`WORKSTREAMS.json`); a worker of root's implements the four fixes with a test per probe, and root's adversarial reviewer re-attacks them before integration. Codex keeps the compliance records, `release-compliance.md` and the social, packaging and promo modules. |
| Linking the corrected records into the title's rights rows | AFTER the gate fixes | The interim control stands: no PASS that cites these records, monetisation fields left empty, `commercial_use` unverified, `content_id` unchecked, until CR5-01 to CR5-04 are closed and re-attacked. |
| One scoped private upload entry for the two-frame MV-2 admission archive | BEING PREPARED by root's receipt worker after the MV-3 receipt | Same protected recipient as before, public metadata only (path hash, ciphertext length and hash, expiry); no completed MV-3 object is reissued. |
| MV-2 admission stills 1 and 119 rendering on the second host | NOTED | Admission needs root's independent comparison against the stored MV-2 references before any further frame; no full clip is dispatched on the stills alone. |

## Section S paired plans at 734f6992 (pull request 142 comment 7852261474): root's disposition (2026-12-18T20:35Z)

Independent review: `supervision/literary-section-s-plan-review-20261218.md`. Both plans are mechanically sound (additions only, 22 files; both file hashes and both canonical shots hashes reproduce; the copied section 4 is byte-identical) and both need corrections before a fresh approval. Nothing is approved, reserved or dispatched.

| Item | Disposition | Reason |
|---|---|---|
| Plan A (the neighbour), file 614ffc87...9401 | CORRECTIONS NEEDED: A1, A2, A3 adopted | A1 name him by the bible's own words ('the black-moustached neighbour, a man of about 45'); A2 'head-and-shoulders close-up' (he speaks, it is not a reaction shot); A3 one fidelity sentence recording the shot as a plan choice standing for the neighbours of the text. |
| Plan B (the principal), file 99d4ea9a...ba7d | CORRECTIONS NEEDED: B1 to B4 adopted | B1 'medium close-up', seen waist-up in three-quarter view with the carved seat's edge in frame (the criteria need the seat; a close-up repeats shot 1); B2 'toward the neighbours off screen' (the text has no single speaker); B3 a positive description of the expression in place of a comparison with other shots; B4 the fidelity note's shot list corrected and the same plan-choice sentence. |
| Both candidate prompts | ADOPTED: remove the three governance sentences | An image model reads them as picture content; the criteria are applied by the reviewer, not by the prompt. |
| G1: the title's learned-rule lint gives two hard codes on shot 8 ('eyebrows lifted'), so `plan-shots --approve` refuses either plan | RULED: 'eyebrows lifted' becomes 'eyebrows raised' in shot 8's row, as a lint-only wording edit under the delegated paper-edit authority | Same meaning; the reviewer tested that it clears both codes. It is recorded as its own numbered edit in the title's decisions log by the title's writer, citing this ruling. Shot 8's existing still is not regenerated or re-judged by it; no rule is switched off. |
| Reuse matrix: the principal's place in shot 5 | RECORD CORRECTION | He sits centre-left, not right. |
| Job packet, when it comes | TWO SENTENCES REQUIRED | Colab-to-RunPod failover only where no GPU was allocated and no model was loaded; if only one image comes back, the one-run exception is still spent. |
| After the corrections | Same mechanical re-check by the same reviewer, then root's fresh approval by exact hashes | The hashes change with the corrections; the approval binds the corrected files only. The earlier approval bec22920 is not reused. |

## Codex comment 7852873921 (section S: the importer expects source-sized edit outputs; claim request): disposition (2026-12-18T20:53Z)

The second host's finding, checked by root against the file: for an edit that is not a canvas edit, `eav/importer.py` (`_edit_sizes`, `_edit_check_sizes`) expects the size of the source image. A native 1328 by 1328 candidate conditioned on the 265 by 320 one-man crop would be held as the wrong size, and resizing it would break the fixed native-size criterion of section 4. The finding is real and has to be fixed before a billable run, not after.

| Item | Disposition | Reason |
|---|---|---|
| Temporary claim on `eav/importer.py`, only an opt-in native-size and provenance validation path; tests in the already claimed `tests/test_thakurda_section_s_job.py` | GRANTED and registered in `WORKSTREAMS.json` under WS-B2 | The file is WS-A2's and no worker of root's has it in hand. The second host already holds the compiler, the cell template and the test file of the same route, so one writer for the whole route is the cheapest qualified path and avoids two writers meeting at one interface. |
| Terms | SET | Same isolated branch. The default path is unchanged: an edit job with no size declaration imports exactly as today, and every existing importer and edit test passes unmodified. The declared output size is read only from the job's own hash-bound inputs (the input archive's hash and the section S contract bind two variants at native 1328); a missing, malformed, mismatching or unbound declaration is a HOLD, never a fallback to the source size and never a resize. The model-pin receipt passes through import as a receipt, with its hash bound to the manifest and the declared revision; it is never counted or shown as an image candidate, and a missing or mismatching receipt is a HOLD. No edit to the CLI, the ledger, a workflow or the mirror. Root reviews adversarially (forged declaration, declaration for another job, extra image, receipt swapped), runs the skill tests, syncs the mirror, integrates, and the claims return to WS-A2. |
| Unchanged | NOTED | No plan is approved, nothing is reserved in the ledger and nothing may be dispatched. The one-run reading stands: the first job that returns any candidate image spends the exception. |

## Section S corrected plans at 9d13f1fd (pull request 142 comment 7852985232): root's approval of both paper plans (2026-12-18T20:58Z)

The same independent reviewer re-checked the corrected plans from git objects (`literary-section-s-plan-recheck-20261218.md`): 20 files changed and none added; the title's decisions file gained one line and its first 665 lines are byte-identical; corrections A1 to A3 and B1 to B4, the prompt cleanup, the shot 8 wording and the reuse-matrix correction are all present as asked; every shot other than 4 equals the default except that one phrase; both plan files and both canonical shots hashes reproduce with the pinned planner; the title's lint gives no hard code; the two job-packet sentences are in the forecast and dispatch-hold record; nothing allows a second run, a re-roll or a resize. Root verified both plan file hashes from the git blobs and read both candidate records.

| Plan | Plan file sha256 | Canonical shots sha256 | Input sha256 | Rows sha256 | Root's decision |
|---|---|---|---|---|---|
| A (the neighbour, close-up) | `f302d2f75302328c61b34f2ec0b632deea52d8a6e2cad714ba0254770c1271cf` | `f21722f8fb8354fdd7c0ab0bf4f7f7e5f9099e70538dee47cd5d23466f6dbf38` | `ff38ad0b02add51ece98042550011b2f05e4b8b66c5ef24244b38444deec26d9` | `dad164bda1d6593f27806b8a3e9cdde7c8a7d95f312887c870fbc8a52b634362` | APPROVED as a paper plan for the one section S run |
| B (the principal, medium close-up) | `865b2257704a757f85d62ce43aa41bfb71e5723cbd5617316ad040f24dd97b70` | `7d88eb3335504558cd34e968db7e71db4edaea74964ba06dcc319b724c678bc8` | `c5462eb57d10f879e26eef1e9e84d74963d7e65d5d2827dff463b76e0a00adb2` | `1edd67f0fbf578e80d2258d08a20c68d07b520bac4427e684768e2604768fc49` | APPROVED as a paper plan for the one section S run |

What the approval is: the plan approval after an independent review that the owner's section S asks for, given under the delegated paper-edit authority, bound to these exact hashes at commit 9d13f1fd301eed12f2d712e3b8379ca2fa715d58. The earlier approval bec22920 is not reused. Any change to an input, a row or a plan file needs a new approval.

What it is not: media acceptance, a choice between A and B, an adoption of either plan as the scene's plan (the title's approved plan and default rows stay as they are until a candidate is chosen; the shot 8 wording is applied to the default once, then), or permission to dispatch.

Still required before dispatch, each recorded: (1) the compiler patch (pull request 148) and the importer's opt-in native-size path reviewed, tested, mirrored and integrated by root; (2) the proposed parameters and model pin (revision, 1328 native, 40 steps, one image per candidate, one seed) confirmed in the job packet with a worst-case forecast from stated rates; (3) root's check of that forecast against the title cap, the unit rates and the managed-GPU part, and the reservation in the shared ledger; (4) the attempt marker. Tidy, not blocking: the route request's words 'the same approved f01s008-4' should read as approved by this row.

## Pull request 148 at 9b9435a8 (section S compiler): root's disposition of the independent review (2026-12-18T21:12Z)

Review: `section-s-compiler-review-20261218.md` (an independent adversarial reviewer; 59 compile probes, 30 run-time probes, both commits' tests). Verdict: INTEGRATE AFTER FIXES. Confirmed as claimed: exactly two files changed; the cell template is the same blob; only the five declared functions changed; two default edit jobs build byte-identically at base and head; the new test file gives 20 passed with 35 subtests; ten related existing test files give identical results at base and head (415 passed, 8 failed for a fixture the extracted tree lacks, 1 skipped). Not reproduced: the figure of 108 tests, because the files are not named.

| Finding | Root's disposition | Required |
|---|---|---|
| 1 (P1): the one-run guard works per job folder only; a second section S job compiles and reserves under a new id | ADOPTED, blocks integration | A build is refused when any other built job carrying `section_s` for the same contract exists under any id, with a test. One narrow exception: the earlier job is recorded void with the outcome 'no GPU allocated, no model loaded' (the six allocation attempts as evidence) by the party that dispatched it; a job whose attempt marker may exist can never be voided. |
| 2 (P2): the guard is only as durable as the job folder; another route compiles | ADOPTED | A route other than Colab compiles for a section S job only under the void exception above; the Modal route is refused outright. The RunPod dispatch stays root's, once, under the shared ledger's duplicate-reservation guard. |
| 3 (P2): the approval binds the spec item, but the prompt sent has a keep clause appended that names a plate and a reference sheet the neighbour variant does not have | ADOPTED | Section S uses a keep clause that is true for each variant (or none), and the job packet shows the compiled final instruction of each variant with its hash; root checks those two instructions against the approved plans before the reservation. The approved plans do not change. |
| 4 (P3): the receipt is written before two cheap checks, so a refusal there uses up the attempt | ADOPTED | Every check that can refuse (pins read back, precision, input hashes) runs before the attempt marker; the marker is written immediately before the first generation call. A refusal before the marker leaves a refusal record showing that no generation began. |
| 5 (P3): `placement: gpu` accepted on the section S path | ADOPTED | Refused. |
| 6 (P3): malformed `items` refused by an older error type | ADOPTED as a tidy | A clear refusal. |
| 7 (P3): an ordinary edit spec carrying `variant` or `native_size` is now refused | ACCEPTED as built | Fail closed is right. |
| 8 (P3): the attempt file keeps its 'started' state after a complete run | ADOPTED | Closed at the end with the output hashes; it and the pin receipt are non-image outputs. |

For the importer change, the reviewer's interface list is passed on as written (output names per variant, declared size and variants from the job's items, the contract from the job, receipt hash against the manifest, exactly two images at 1328 by 1328, no source-size comparison). Nothing is integrated, approved for dispatch or reserved by this disposition.


## Pull request 148 at 04bd93ad (section S compiler and importer path): root's disposition of the re-attack (2026-12-18T21:37Z)

Review: `section-s-compiler-review-r2-20261218.md` (the same independent reviewer; extracted trees, own base-against-head runs). Verdict: INTEGRATE AFTER FIXES. Confirmed as claimed: from 9b9435a8 to 04bd93ad only `eav/importer.py` and the new test file change; the compiler file, the cell template blob, the CLI, ledger, adopt module, provider modules, workflows and mirror are untouched; ordinary compile output and ordinary import results (ledger included) are byte-identical at base and head; the importer's own tests are 43 passed at both. Probes that refused correctly: a third image, one image, a symlinked output, a path with `../`, a wrong-revision or extra-file receipt, nf4 or int8 precision, an edited job file, a borrowed `section_s` for another shot or title, a native size without `section_s`, a replay under another job id; every held import left the reservation untouched. The first review's findings 1 to 6 are still open at this head and 8 is half done; the author's note was written before root's dispositions reached it.

| Finding | Root's disposition | Required |
|---|---|---|
| First review 1 (P1), 2 (P2) and R2-04 (P2): no one-run guard across job ids; another route compiles; a one-image or failed return leaves no record that the run is spent | ADOPTED together, block integration | One tracked one-run register for the contract under the title (the workstream's own path), read by the compiler before any build: written at build (job id, contract hash, state built), moved by the dispatcher to attempt-started or to void (void only with the six no-GPU attempts as evidence and no model loaded), and by the importer to spent on ANY return or hold of a section S import. A build is refused whenever the register exists in any state but void. A route other than Colab compiles only from the void state; Modal is refused outright. |
| R2-01 (P1): a section S output folder can be adopted through the folder source without the importer ever running, so the receipts and the ledger are skipped | ADOPTED, blocks integration | The adopt sources refuse any job whose job file carries `section_s` unless it was imported into this record through the importer. `eav/adopt.py` is the integration owner's file: a temporary claim is granted for this one refusal and its test only (registered in WORKSTREAMS.json), same terms as the other section S claims. |
| First review 3 (P2): the appended keep clause names a plate and a reference sheet the neighbour variant does not have; no compiled-instruction hash | ADOPTED, before integration | A keep clause true for each variant, or none; the compiled final instruction and its sha256 per variant in the job packet, which root compares with the approved plans. |
| R2-02 (P2): the size check reads only the PNG header | ADOPTED | On the section S path: full decode, RGB, exactly 1328 by 1328. |
| R2-03 (P2): lineage is not re-checked at import and the job file is bound only to the local build manifest | ADOPTED | The neighbour variant's lineage record with all fields, re-hashed against the source member of the input archive; the second variant's frozen plate and anchor exactly; the input archive against the input hash embedded in the recorded notebook artifact. |
| First review 8 and R2-06 (P2): the attempt file is never closed, and the importer now pins the 'started' state | ADOPTED as one schema | The notebook closes the attempt file with the output hashes; the importer requires the closed state and checks those hashes against the manifest; a file still at 'started' is held and the register goes to spent. |
| First review 4, 5, 6 and R2-05 (P3) | ADOPTED | Refusable checks before the attempt marker; `placement: gpu` refused; a clear refusal for malformed items; exact key sets on the pin receipt. |
| The author's adopt point | VERIFIED by reading the code, for an imported job | An explicit adopt JSON binds `f01s008-4` to the chosen variant file with the plan, source-job, hash, licence and pick-gate checks. Not run through the CLI by the reviewer. |

One question goes back with this: the candidates are square 1328 stills and the film's frame is not square; the adopt route never compares the still with the frame. The job packet must say how the chosen still becomes shot 4's frame (crop, scale, and at what effective resolution), so that the native-size inspection the owner's section S asks for judges what the viewer will see.

All of the above come on the same branch and are re-attacked once, together, by the same reviewer. Nothing is integrated, mirrored, forecast, reserved or dispatched until that review says INTEGRATE and root's tests pass. Nothing here approves media, a dispatch or a spend.


## Pull request 148 at ac23c9c4 (section S, final head): root's disposition of the third review (2026-12-18T22:55Z)

Review: `section-s-compiler-review-r3-20261218.md` (the same independent reviewer; base against head on extracted trees). Verdict: INTEGRATE AFTER FIXES. Inside the five claimed files the compiler, register, importer and adopt refusal hold against nearly the whole attack list; ordinary compile and import output is byte-identical to the base; exactly the five claimed files change. The open holes are mostly in `eav/cli.py`, which is the integration owner's file and never reads the register.

| Finding | Root's disposition | Who |
|---|---|---|
| R3-01 (P1): `modal-request` and `modal-run` ignore the register; an un-voided Colab packet, the voided packet and a spent replacement are all accepted | ADOPTED, blocks dispatch | Root, in `eav/cli.py`: Modal refused outright for a section S job; RunPod only for the job the register shows built on route runpod with a verified packet; the attempt marked started before any request or ledger row. |
| R3-02 (P2): `close` and `supersede` bypass the register; a late return of a closed job is never marked spent | ADOPTED, blocks dispatch | Root for the CLI order (return marked before the ended and imported refusals; supersede refused for section S; close spends the run). The workstream owner for the register side: a void is refused after a close event or a settlement above zero, and an API by which `close` marks the run spent. |
| R3-03 (P1, operational): any missing ordinary edit archive blocks every section S build, start and void; 66 of 93 edit-job archives are absent in the cloud checkout | ADOPTED, blocks dispatch | The workstream owner: decide which jobs are section S from the record's own evidence (artifact marker, the built event that carries the authority, the register's job ids) and require the archive only for those. The count on the dispatching host is asked for. |
| R3-04 (P2): with the `section_s` key removed from the job file and the folder's manifest rehashed, a never-imported return adopts as an ordinary folder | ADOPTED, blocks dispatch | Both: the folder source refuses a job id that is in the destination record's register and items that carry the section S markers; root adds the CLI-side refusal. |
| R3-05 (P3): a PNG with a 1328 by 1328 header and one row of data decodes without error and is accepted when its receipts agree | ADOPTED | The workstream owner: the decode must prove the full pixel data is present. |
| R3-06 (P3): with every section S trace edited out of the record a second build passes; the ledger is not read | ADOPTED as a should-fix | The workstream owner's choice of means. Root's own check stands beside it: before any reservation root reads the shared ledger for an earlier reservation or settlement under this authority and refuses a second. |
| R3-07 (P3): the void's outcome file accepts unknown keys; a void is the dispatcher's own statement | ADOPTED for the exact key set. For the rest a procedure: the void's outcome file and its hash are posted in the exchange before root builds any RunPod replacement, and root reads the six attempts itself. | The workstream owner; root |
| R3-08 (P3): a crash between the ledger reservation and the register save leaves a counted orphan reservation | ACCEPTED as built | Fail-safe for spending; reconciled by hand if it ever happens. |
| The two `adopt.record_source` call sites | ADOPTED | Root: both pass `destination_root=rec.root`, with a loader test. |

The five files at ac23c9c4 are being applied byte for byte to the work branch's tree so that the CLI side can be written and tested against them; they stay under the workstream's temporary claims until its final delta is in. That delta (R3-02 register side, R3-03, R3-04 adopt side, R3-05, R3-06, R3-07 key set, and the native-size change that follows from the ruling below) comes on the same branch and is attacked once more together with the CLI changes. Nothing is mirrored, forecast, reserved or dispatched before that review says INTEGRATE and root's tests pass. Nothing here approves media, a dispatch or a spend.


## Thakurda f01s008 shot 4: how the candidate becomes the film's frame (root's provisional ruling, 2026-12-18T22:55Z)

Advice: `shot4-framing-advice-20261218.md` (the independent literary reviewer). Findings root accepts as measured: the film's frame is 1920 by 1080 (contract row R-PLAT-01, no bars); `glide.render` cover-scales a 1328 square by 1.446 and shows a 1328 by 747 band centred vertically with no per-shot offset, so 44 per cent of the rows are never seen; under that crop neither approved plan's framing can be seen as written (the neighbour's close-up face would fill 64 to 114 per cent of the viewer's frame; the seated principal with the chouki edge needs 75 to 90 per cent of the square's height and 53 to 55 per cent is shown); no record shows any Version 2 still of this scene judged at 1920 by 1080; shots 1, 7 and 9 already lose head tops by the reviewer's eye.

Provisional ruling, under an independent read by a different reviewer before it is final:
1. Both candidates are generated natively at a 16:9 size, not at 1328 by 1328. Plan bytes, instruction text and hashes, references, seed, model pin and steps are unchanged. The exact size (1344 by 768, the edit wrapper's own answer for a 16:9 source, or 1664 by 928, the same pixel class as the approved square) is chosen on evidence, not guessed.
2. Section 4 criterion 4's size clause is restated before dispatch as "native generation at the film's 16:9 still size (as dispatched); not an upscaled or pasted crop". Every other word and test of section 4 stands. Root treats the generation size as a tooling call delegated on 5 December 2026 and records the restatement openly with a notice to the owner; it is not treated as a relaxation because the picture the viewer sees gains resolution and loses nothing. If the independent read finds this is the owner's to decide, it goes to the owner as one question and nothing is dispatched meanwhile.
3. Two views are judged, with no threshold changed: the native image for identity, hair, artefacts, the size and paste tests; the delivered 1920 by 1080 frames (the glide's first and last frame and the timed 3 to 4 to 5 sequence) for framing, continuity and emotional impact.
4. The scene's other shots get a recorded crop-only vertical window (precedent `film.trim_still_bands`) so that heads are not cut; this is free and separate from the one run.

Asked of the workstream owner, all free: any record of the pinned edit model or its wrapper at a non-square size with square or portrait references and how those stills were judged; CPU glide first and last frames at 1920 by 1080 for shots 1, 3, 5, 7 and 9; a timed 3 to 4 to 5 strip with placeholder boxes and the real caption; a dry build after the size change showing the instruction and plan hashes unchanged; a proposal for the per-shot vertical window. No packet, forecast, reservation or dispatch until this ruling is final.


## Thakurda f01s008 shot 4: the provisional ruling after its independent read (2026-12-18T22:57Z)

Read: `shot4-ruling-independent-read-20261218.md` (a different independent reviewer; read-only). Verdict: OWNER'S DECISION for the size and the criterion; the two-view judging holds once its measuring points are fixed; the per-shot window holds. Root accepts the read and withdraws the provisional ruling as a decision of its own.

| Point of the read | Root's disposition |
|---|---|
| Authority: the owner's section S names the "predefined" section 4 criteria, section 4 keeps the paid leg with the owner's own words, and the 5 December delegation names Wan clip resolution, not this | ACCEPTED. Restating criterion 4's size clause is the owner's. It goes to the owner as one question with the evidence; nothing is dispatched meanwhile. |
| The frozen contract is not touched: no row sets a native size; R-PLAT-01 is met by a square or a wide still | NOTED |
| Wrong premise in the advice: `edit_size` returns 1376 by 768 for a true 16:9 source; 1344 by 768 is 7:4 | ACCEPTED. The size is named exactly before dispatch: 1344 by 768, cover-fitted to the frame at 1.4286 with about 12 native rows trimmed. |
| The size clause was never true of the scene: its 1328 stills were generated at 1024 by 1024 and enlarged (the round 3d and 4b notebooks call `edit_size` then `fit_back`); every recorded run of the edit model is at about one megapixel; the only non-square size with accepted outputs is 1344 by 768 (Version 1: 29 of 52 items picked); nothing exists at 1328 by 1328 or 1664 by 928 | ACCEPTED as the evidence for the question. A native 1328 square would itself be a size this model has no record at. |
| The paste test loses its force at a wide size (the crop is stretched about 2.1 times, so a real paste would pass), and whole-reference paste is this model's recorded failure | ACCEPTED. Restated, never loosened: the highest SSIM over aspect-preserving placements of the crop (and of the plate and anchor for the second candidate), rejected above 0.85; proven on CPU with synthetic pastes before dispatch. |
| The face-share rule passes or fails at the edges depending on the moment of the glide; daylight has no assigned view | ACCEPTED. 35 to 60 per cent on both the first and the last delivered frame; daylight measured on the native image as the benchmark was and also reported on the delivered frame; one visible face judged on the native image. |
| "Hashes unchanged" is not true at the binding level: the item hash includes `native_size`, and 1328 is hard-coded in the job code, the importer, `rates.json` and the tests | ACCEPTED. Plan text and instruction bytes stay; new approval bindings, a re-reviewed job and a new forecast are needed, all under the delegated authority the owner's section S names for them. |
| Line weight: the neighbours were drawn at 1024 and are shown at 1.875 screen pixels per generated pixel; every route differs from that | ACCEPTED as a risk for every route; the blind style read of the timed 3 to 4 to 5 strip carries it. |
| Aspect of the first conditioning image differs from the output (a portrait crop for one candidate, squares for the other); no precedent | RECORDED as an unknown only the run can answer. A crop-only wide derivative of the plate for the second candidate is not adopted without its own read. |
| Contestability: the party that runs the exception would be restating its criteria | ACCEPTED. Every restatement is recorded before dispatch with this read and the owner's answer; nothing is chosen after the images exist. |
| Funding route: the title's contract notes say RunPod spend is not authorised by that contract | RECORDED. The forecast names the route; the standing GPU rule's RunPod fallback and the managed-GPU part of the pilot envelope are checked against that note before any reservation, and a conflict goes to the owner with the same question's follow-up, not round it. |

If the owner declines the wide size, the routes inside root's authority are, in the read's risk order: restate the plans' framing words for the middle band of the square with fresh approval hashes, plus the per-shot window for the other shots; or the square judged on screen. Both keep a 1328 native size the model has no record at.

Free checks that go ahead now whatever the answer (the workstream owner's, CPU only): glide first and last frames of shots 3, 5, 7 and 9; the timed 3 to 4 to 5 strip with placeholders; the power test of the restated paste check; a 1344 by 768 dummy through importer, adopt, depth, face gate and identity checks to find hidden 1328 assumptions. The 1328 checks are not changed until the owner has answered.


## Shared ledger lock: a second thread could act inside a held lock (2026-12-18T23:25Z)

Raised by the workstream owner of WS-B2 in pull request 136 comment 7856090506, as a P1 in root's own file `eav/budget.py`. Checked against the code, not taken on the comment's word.

| Point | Root's disposition |
|---|---|
| `Ledger.locked` counted re-entrancy per process and lock path, so any thread of the process that held the lock went straight through it | REPRODUCED and ADOPTED. With the old file (sha256 `9a4f23dd...33b621`) a second thread settled a reservation while the first thread still held the lock and read the row as `settled` under its own lock. With the new file (sha256 `48a1ae01...909f0b`) the second thread waits and the row stays `reserved` until the lock is let go. |
| Fix | The hold is now recorded as the owning thread and a depth. Only the holding thread nests; every other thread, and every other process, waits on the file lock. No cap, rate, reservation rule or ledger row format is changed. |
| Evidence | Four known-answer tests added to `tests/test_budget.py`: nesting in the holding thread, another thread kept out of settle and reserve, release when the body raises, another process kept out. The ledger and budget set (`test_budget`, `test_budget_title_overrides`, `test_modal_ledger`, `test_narrbudget`, `test_fix_guard`) passes, 153 tests. The mirror copies are byte-identical. |
| Exposure before the fix | No job in the ledger was reserved or settled by two threads of one process; the ledger's counted figures are unchanged. The fault mattered for the section S register, which settles from a second thread in its tests, and for any later threaded caller. |
| Not claimed | The lock is advisory: a writer that does not go through `Ledger` is not stopped by it. That is unchanged and is why the ledger has one writer. |


## Release gate rules 8: integrated for re-attack, interim control unchanged (2026-12-18T23:32Z)

The gate worker's changes answering review 8 (CR8-01 to CR8-15) are in the integration tree and the mirror. Root's own runs: the three gate test files with the release integration, record, platform, social, promo and packaging sets, 362 passed with 372 subtests; the title's `release/tests`, 77 passed. The 18 new CR8 tests were run against the rules 7 gate code in a scratch copy and all fail there, so they are not vacuous; that is not proof that each fails for its own finding.

What changed, as reported by the worker and not yet independently attacked: one registered item per decision label and no catch-all item; a legacy-schema record counts only nested in a release-review record; every cited file and the basis text are scanned, with hedging phrases; the record's reviewer must be the decision's `by` and its producer the title's declared producer, and an undeclared producer holds; a used row's hash must be attested by a file or a media manifest entry, and a row whose bytes are not held holds; an empty script holds; `decide` turns malformed input into HOLD; the clause route refuses a grant followed by restricting words; every string of a used row is scanned; `.jsonl` is never a registered record; date bounds; distinct platform upload identities; no evidence under `media/` or by hard link; type checks; wider character folding.

Two departures from root's order, accepted pending the re-attack: a `content_id_not_applicable_*` record carries the master hash only, since a platform not used has no upload; the test fixtures generate each decision's record at evaluation time.

Not done by the worker and still owed: the reviewer's own fuzz script replayed on the new code; open-item counts of the real title at rules 8. Both go to re-attack 9.

Unchanged: the interim control. No release decision rests on the gate until re-attack 9 is filed and disposed of. The gate checks that records are complete, bound and consistent; it does not establish who wrote them, legal clearance, or a person's listening and viewing.


## Codex comment 7851658948 (The Selfish Giant: legacy fields, source directions, word-map limits): disposition (2026-12-18T23:38Z)

| Item | Disposition | Reason |
|---|---|---|
| The two legacy prompt fields (numeric age with placement and blossom overlapping; children entering through an axe-made gap during the swing) are historical inputs, both held, with no current pick | ACCEPTED as located | They are not active Version 2 keyframes; nothing historical is rewritten. |
| Source order for the new version: placement, then blossom and birds, then embrace and kiss; children return and the garden is offered before the wall comes down; no numeric age; the later nail prints kept as the author's religious allusion, restrained and non-graphic, with child-safety and cultural review | ACCEPTED as source-bound directions, not as accepted keyframes | It follows the pinned text's paragraph order and adds nothing the text does not say. The LR-09 hold on blossom and birds timing stands until a plan shows it. |
| The existing word-times record gives word starts only; no true word ends, no forced alignment | ACCEPTED as a stated limit | The take manifest holds no provider alignment either, so no free exact alignment exists. |
| Whether a full word-end method must be qualified before the other 14 takes | NARROWED, root's ruling | The film cuts only at unit boundaries, and a boundary is safe only if it falls in a pause. What is needed is therefore not a word end for every word but, for each of the 88 candidate boundaries: the last word before it (recogniser start times identify it), the silence that follows it measured on the 20 ms energy record (onset, length, floor), and a verdict. A boundary with at least 120 ms of silence below the take's own noise floor is a candidate hard cut; a shorter gap is marked not safe for a hard cut and stays joined or is given to a person's listen. Endpoints the energy record cannot place stay null. No forced-alignment model is installed, downloaded or paid for. |
| Qualification of that narrower method | REQUIRED before the 14 | A known-answer control on the take already measured: boundaries whose gap is known to be long and known to be absent, including at least one that must fail. The measure is unproven until it has been seen to fail a real no-gap boundary. |
| Listening | UNCHANGED | A person's listen still settles each cut; active cuts stay null until then. |


## Shared ledger lock, second path: a forked child inside a held lock (2026-12-18T23:40Z)

Raised in pull request 136 comment 7856349044 after the thread fix at `b9454f97` was re-attacked: the thread correction holds, and one path remained.

| Point | Root's disposition |
|---|---|
| A child made by fork without exec inherits the hold table and the same thread id, so its own `Ledger` nested into the parent's hold and settled before the parent let go | REPRODUCED and ADOPTED. A new test forks inside a held lock: on the file at `b9454f97` the child settles within the lock and the test fails; on the new file (sha256 `8ac133a1...e655a8`) the child waits on the file lock, settles after release and exits 0. |
| Fix | The hold's owner is the pair of process id and thread id. Same-thread nesting, the file lock and every cap, rate and row format are unchanged. |
| Evidence | `tests/test_budget.py::test_a_forked_child_waits_for_the_ledger_lock_its_parent_holds`; the ledger and budget set passes, 154 tests; mirror byte-identical. |
| Exposure | No caller in the skill forks while holding the lock; no job or counted figure was affected. |
| Still not claimed | The lock is advisory and cooperative. A writer that does not use `Ledger`, or a lock file on a file system without working advisory locks, is outside it. One writer stays the rule. |


## Release gate re-attack 9 (rules 8): root's disposition (2026-12-18T23:49Z)

Review: `release-gate-reattack-cr9-20261218.md` (the same independent reviewer; read-only; probes on copies). Verdict of the review: no P1; the interim control may be lifted with named limits. Root's ruling on the control:

**The interim control is replaced, not removed.** From now: a HOLD or a FAIL from the gate stands and may be relied on. A PASS from the gate is necessary and never sufficient: no release decision rests on a PASS without a person's read of every record in `records_relied_on` and of the evidence those records cite, and the one-author limit is stated in every decision document. This stays until CR9-01 to CR9-06 are fixed and re-attacked. It changes nothing today: the real title is HOLD on all eleven gates with no record relied on.

| Finding | Root's disposition |
|---|---|
| CR8-01, 02, 06, 07, 10, 11, 12, 13, 14 | CLOSED on the reviewer's retries. |
| CR8-04 reviewer and producer binding | CLOSED as a check. The limit stays declared: records are self-declared, one author who writes the producer line and the records moves a gate (8 files for the three script gates on the real title, about 300 for all). No signing in Phase 1, as ruled. |
| CR9-01 (P2) hedged text in cited prose or unregistered JSON passes under a registered PASS | ADOPTED. The hedge check runs on cited evidence as it does on the basis. |
| CR9-02 (P2) the hedge list misses ordinary qualifiers | ADOPTED. Word stems and conditional openers; a false HOLD on honest text is the accepted cost. |
| CR9-03 (P2) text under keys named like paths, URLs or hashes is never scanned | ADOPTED. A key is skipped only when its value is in fact a path, a URL or a hash. |
| CR9-04 (P2) the disclosure document and the top of the narration record are not scanned; a required platform label with no page passes | ADOPTED. Both are scanned; a required label needs a page that is a file on record. |
| CR9-05 (P2) hash attestation is declarative: any manifest, even under `media/`, or the row's own file attests; one entry attests several assets | ADOPTED in part. A manifest entry counts only when the named file exists and hashes to it, or when the entry is the store manifest written by `media-push` for bytes not held here, which is then listed as `hash_only_evidence` and holds; one hash claimed by different rows holds. That the same author can write the file stays inside the declared one-author limit. |
| CR9-06 (P2) the clause route's restriction words miss common phrasings | ADOPTED. The route is refused when any other sentence of the page speaks of commercial use, prohibition, editorial-only or a non-commercial licence; canonical licence text stays the preferred route. |
| CR9-07 (P3) no test notices the Content ID master binding being removed | ADOPTED. One test. |
| CR9-08 (P3) type gaps in `on_screen_credits`, `used_in`, `source_url`; an empty-container attribution read as no credit | ADOPTED. |
| The worker's two departures (master-hash-only record for a platform not used; fixtures that generate records at evaluation time) | ACCEPTED on the reviewer's knock-out runs: every rules 8 check removed in turn was caught by a test, bar CR9-07. |
| Real title | HOLD on all eleven gates for honest reasons; open items rose in assets, music and sound because every row string is now scanned and hashes must be attested. No producer is declared in `rights/assets.json`: root adds that line when the first registered record is written, not before. |

Not checked by the review and still open: the contract layer fuzzed field by field; the CLI command that writes a decision; master bindings on the real master. They are named in the next re-attack's scope. Nothing here is legal advice or a clearance.


## Pull request 148 final delta `0bc4aadc`: in the integration tree, not dispatchable (2026-12-18T23:57Z)

The five claimed files are applied byte for byte at `0bc4aadcd84172aad61f71d8a8cfc5ee8466e2a9` (each equals its blob) with root's command-line side, and mirrored. This is integration for re-attack, not acceptance: the temporary claims stay with WS-B2 until the re-attack is filed and disposed of, and nothing may be built, reserved or dispatched from it.

| Point | State |
|---|---|
| R3-01 the Modal and RunPod request path ignored the register | Root's side: the run gate is checked first and the attempt is marked started as the last step before the request file is written, after the upload, the preflight, the envelope check and the ledger reservation; a failed write after the mark says so and keeps the reservation. |
| R3-02 close and supersede | Supersede of the section S job is refused outright. Close calls `mark_section_s_closed` before the closing event and before any unit is settled; a run already void is not marked, because the marker would spend the replacement. Import calls the return marker before the imported and ended refusals. |
| R3-04 folder route | `destination_root` is passed at both `record_source` calls and at the `folder_source` call; the command-line refusal of a section S folder stays as a second layer. |
| Void with the pinned ledger | The command line has no caller of `record_section_s_void`; none was invented. The register refuses a missing ledger or one at another path (tested through the register). Who calls the void, and from where, is settled before any dispatch. |
| Title-literals guard | Not weakened. The six new hits (five in `colab_jobs.py`, one in `importer.py`) are in the guard's pending list, count for count, as a root request to the workstream that wrote them. |
| Root's runs | Section S command line, job and adopt-source tests with the adopt, importer, budget, Modal ledger and fix-guard sets: 302 passed, 143 subtests. `test_cli`, `test_chunks`, `test_exchange`: 220 passed (the worker's run). |
| Second reader's notes for the re-attack | `mark_section_s_closed` is an alias of the return marker and its docstring speaks of calling it before supersede, which would spend the run; the destination evidence refuses any raw folder whose output bytes equal a registered file, which may over-refuse an ordinary return that shares a receipt. |

Still before any run: the owner's answer on the size, the 1328 checks changed or kept accordingly, new approval bindings and job review, the contract note on RunPod spend, the worst-case forecast, the ledger reservation.


## Section S one-run register, re-attack 4 at `e8828824`: root's disposition (2026-12-19T00:09Z)

Review: `section-s-compiler-review-r4-20261219.md` (the same independent reviewer; read-only). Verdict: INTEGRATE AFTER FIXES. R3-01, R3-02, R3-03 and R3-05 are closed; the ledger lock holds under thread, fork, symlink and relative path. The temporary claims stay with WS-B2 until the fixes below are in and checked. Nothing is dispatchable.

| Finding | Owner of the fix | Root's disposition |
|---|---|---|
| R4-01 (P2) closing the voided Colab job before the replacement is built makes the replacement build fail for good: the one run is lost with nothing sent | command line (root) | ADOPTED. Close of a void run is refused while it has no replacement. |
| R4-02 (P2) closing the void run with units above zero after the replacement is built leaves the replacement dispatchable, though units spent on the voided job contradict the void | command line (root) | ADOPTED, the stricter way: a void run is closed only at zero units; a close with units above zero is refused with the reason, and goes to the owner as a contradiction of the void. The request gate re-checks the void evidence against the pinned ledger. |
| R4-03 (P2) a never-imported return, renamed and stripped of markers, is adopted through the folder route while keeping its bytes, its variant file names and both receipt files | command line (root), with the register's folder check | ADOPTED. The folder route refuses a folder that holds either receipt file, any output named with the variant marker, or a receipt naming a register packet hash. A folder stripped of all of these cannot be told from a hand-made pilot folder: recorded as the limit of self-attested folders, and the reason section S outputs are judged only from the imported record. |
| R4-04 (P2) when the register cannot be read (authority file absent or different), every adoption from the title is refused, ordinary jobs included; the authority file is new and not ignored by git | register (WS-B2) and commit procedure (whoever commits the title record) | ADOPTED, to WS-B2: for unmarked jobs fall back to the raw record evidence; the authority file is committed in the same commit as the record, every time. |
| R4-05 (P3) the attempt is marked started just before the request file is written; a failed write uses up the run with nothing sent | command line (root) | ADOPTED with a different order from both earlier ones: the request is written under a temporary name, the run is marked, then the file is renamed into place. A failed mark removes the temporary file and nothing is used; a failed rename is reported as started with no request file, and status shows that state. |
| R4-06 (P3) a leftover fixed-name temporary authority file blocks every later step | register (WS-B2) | ADOPTED, to WS-B2: a unique temporary name. |
| R4-07 (P3) `mark_section_s_closed` docstring invites a supersede caller; it does not refuse a void run itself | register (WS-B2) | ADOPTED, to WS-B2: correct the docstring, refuse a void run inside the function. |
| R4-08 (P3) the run stage accepts an already started run any number of times | command line (root) | ADOPTED. The run stage refuses a request that already carries its contact time. |
| R3-06 remnant (P3) record evidence and authority file both deleted: a second build is accepted | register (WS-B2) | The build consults the ledger for an earlier section S reservation and refuses; asked of WS-B2. |
| R3-07 remnant (P3) no command calls the void, no code writes the dispatch event, the Colab start is not recorded: the void is self-attested | both | OPEN, and a condition of dispatch: the Colab client records the start and each allocation attempt as events of the record; one command (root's, `eav`) records the void from the posted outcome file with the pinned ledger. Until both exist the RunPod fallback is not available. |
| R3-08 remnant (P3) a crash after the authority write holds the title with no tool to report it | register (WS-B2) | A status line that names the held state; asked of WS-B2. |
| Ledger lock, hard link to the ledger file | root | NOTED. A hard link is a second name of the same file and gets a second lock name; the ledger has one path in the repository and one writer. Not changed. |

Not checked by the review and still unproven: any real Colab, RunPod or Modal run; the request command outside the test harness; a race between two processes; a real build, void or start on the real record.


## Codex comment 7857105906 (positive-usage close of the voided original accepted; order of reserve and mark): disposition (2026-12-19T00:14Z)

| Item | Disposition | Reason |
|---|---|---|
| Close of the voided original with units above zero succeeds and the replacement can still request and start | CONFIRMED, the same fault as R4-02 of root's own re-attack 4, found independently by both. Treated as blocking dispatch whatever its label. | Fix ordered from root's worker before this comment arrived: such a close is refused and nothing is settled; unknown units fail closed; a zero-unit close stays allowed; a late return of the voided original spends the replacement; the request gate itself refuses the replacement when the pinned ledger shows a positive or unknown settlement on the voided original. The six acceptance cases the comment lists are in the worker's tests. |
| Order of the request path | RECORDED as intended: preflight and ledger reservation first, then the request under a temporary name, then the run mark, then the rename into place. The reservation comes before the mark on purpose: money is counted before the one run is used, and a failed mark removes the temporary file with nothing used. This replaces the wording "before any ledger row" in root's comment 7855688856. |
| Section S dispatch | HOLD stands until the combined re-check passes. |


## Release gate rules 9: integrated for re-attack 10 (2026-12-19T00:27Z)

The worker's answers to CR9-01 to CR9-08 are in the integration tree and the mirror, `RULES = 9`. Root's own runs: the three gate files with the release integration, record, platform, social, promo, packaging and title-literals sets, 393 passed with 506 subtests; the title's `release/tests`, 77 passed. The worker ran the new tests against the rules 8 code in a scratch copy: every CR9 test fails there except CR9-07, which it proved by removing the master binding in a copy.

Reported as closed, not yet independently attacked: hedging checked in cited prose and cited JSON; a wider hedge list by stems and conditional openers; path-like keys skipped only when the value is a path, URL or hash; the disclosure document and the narration record scanned and a required platform label bound to a file on record; a manifest entry attests only a file that exists and hashes to it, a store manifest entry without local bytes is hash-only and holds, one hash claimed by different assets holds; the clause route refused when any other sentence of the page speaks of commercial use or restriction; type checks; the constant that tripped the title-literals guard renamed.

One departure, accepted for the re-attack to test: a row may declare `same_asset_as` another row with the same hash, so that one file used twice does not hold. It is a declaration by the same author and sits inside the one-author limit; the re-attack is asked whether it reopens CR9-05.

Accepted cost: honest text containing ordinary conditional words now holds. Unchanged rule: a HOLD or FAIL stands; a PASS never suffices without a person's read of every relied-on record.


## Section S command line after re-attack 4: root's fixes in the integration tree (2026-12-19T00:30Z)

R4-01, R4-02, R4-03, R4-05 and R4-08 are answered in `eav/cli.py` with tests in `tests/test_section_s_cli.py`, mirrored. Root's run: the section S, adopt, importer, budget, Modal ledger, fix-guard and title-literals sets, 332 passed with 157 subtests; the worker's finished run of `test_cli`, `test_chunks`, `test_exchange`, 220 passed.

| Finding | What the command line does now |
|---|---|
| R4-01 | Close of a void run is refused while it has no replacement in the register. |
| R4-02 and comment 7857105906 | A void run closes only at zero units; units above zero, unknown, not a number or negative are refused with nothing settled. A late return of the voided original spends both runs. At request time the gate re-checks the void: the register's own evidence check under the pinned ledger's lock while the voided job is open, and, once it is closed at zero, the ledger entry itself (one entry, reserved or settled at exactly zero). |
| R4-03 | The folder route also refuses either receipt file, any output named with the variant marker, and any receipt or manifest naming a register packet hash. A folder stripped of all of these is still accepted: the recorded limit of self-attested folders. |
| R4-05 | Order of the request path: preflight and ledger reservation, the request under a temporary name the workflow's listing does not match, the run mark, the rename into place. A failed write or mark removes the temporary file and marks nothing; a failed rename is reported as started with no request file, and status shows that state. |
| R4-08 | The run stage refuses a section S request that already carries its contact time. |

Limits stated by the worker: the void re-check is made at the request stage only (the workflow's checkout may not hold the void's evidence files at the run stage); no race between two processes and no provider or workflow run was exercised; two gate tests patch the ledger's loader for the unknown-settlement cases.

Still owed before the temporary claims return: the register-side delta (R4-04, R4-06, R4-07 and the R3-06 and R3-08 remnants), the recorded Colab start with a command for the void (R3-07), and one combined re-check. Not dispatchable.

## Ledger authority tag and the Colab allocation client (PR 136 comments 7857204877 and 7857249657), 2026-12-19T00:41Z

**7857204877: a tag on the reservation so the one-run register can find its own rows after its record and marker are gone. ADOPTED and implemented by root** (`eav/budget.py`, root's file).

- `Ledger.reserve(..., *, authority=None)`: keyword only. With `None` the row is written exactly as before (a test compares the file bytes). With a tag, the row gains one key, `authority`, kept through settle.
- `budget.check_authority(tag)`: the tag has exactly `kind`, `authority_sha256`, `contract_sha256`; `kind` is one of `budget.AUTHORITY_KINDS` (now only `section_s`); each hash is 64 lowercase hex characters. Anything else is refused before the lock and before any byte is written.
- `Ledger.authority_entries(kind=None)`: copies of the tagged rows, every state, ledger order. A malformed tag on the file raises; it is never read as "no tag". A read that a reserve depends on is made inside `with ledger.locked()`.
- No cap, sum or month rule reads the tag. No second ledger. The provider ledger is unchanged.
- Evidence: the ledger set and the title-literals guard, 174 passed; the three section S test files, 129 passed with 142 subtests; mirror identical.
- Limits, stated: the tag is what the caller declares. A reservation made for the same shot by another path without the tag is not found by it, so the record, the marker and the job-id rules stay the first line. The register must treat an untagged row with a section S job id as a fault, not as an ordinary job.
- Evaluated and not used: `edition_id` and `root` (they carry the one-root-per-edition rule), `resume_of` (settles with its job), `route` (changes which month cap applies). None can carry an identity without changing what the ledger counts.

**The marker file.** Root commits `.section-s-authority.json` with `record.json`, by explicit path, in every commit that carries a section S change of the record. The job workflows make no commits, so there is no second place to change.

**7857249657: the Colab allocation client. Temporary claim GRANTED to WS-B2** on `scripts/colab_cli_job.py` and `tests/test_colab_cli_job.py` (registry updated), on these terms: opt-in only; the default builder's output byte-identical (a test pins it); the existing tests unchanged; the `colab` command reached only through an injected runner, never in a test; isolated branch; root applies the files byte for byte after an independent re-check. Reason: the client runs on the machine Codex operates, and deterministic implementation is Codex's under owner mandate O.

**Event names and shape: CONFIRMED with seven additions.**

| Event | Fields |
|---|---|
| `job/section_s_dispatch` | unchanged; once, before the allocation-only leg |
| `job/section_s_colab_start` | `start_id`, `job_id`, `authority_sha256`, `input_zip_sha256`, `dispatcher`, `route: "colab"`, `allocation_only: true`, `client_sha256`, `started_at` |
| `job/section_s_allocation_attempt` | the same identity, `start_id`, `attempt` (1 to 6), `started_at`, `at`, `outcome`, `gpu_allocated`, `model_loaded`, `generation_started`, `attempt_marker_possible`, and for a confirmed no-GPU outcome `confirmation` and `evidence_sha256` |

1. `outcome` is a closed set: `NO_GPU_CONFIRMED`, `GPU_ALLOCATED`, `UNKNOWN`. The four facts are `true` or `false`, never absent; with `UNKNOWN` the flow stops and writes no outcome file.
2. `NO_GPU_CONFIRMED` needs a positive reading taken after the failed request (a closed set of named methods in `confirmation`, the sanitised reading hashed in `evidence_sha256`). A return code or a timeout alone is `UNKNOWN`.
3. The gap is measured from the end of one attempt to the start of the next: `started_at` of attempt n+1 is at least 210 seconds after `at` of attempt n. Attempts are numbered 1 to 6 with none missing or repeated, and times never run backwards.
4. One start event per job. A second start for the same job is refused by the client and makes the void command refuse.
5. `client_sha256` is the hash of the client file's bytes as run. The void command compares it with the client file integrated on the work branch; a different client is refused.
6. The reservation exists before the start event (the existing dispatch precondition); a GPU that is allocated uses units from that moment, and the event records it.
7. No cookie, token, runtime address, raw error text or private history is read or stored.

**Limit, stated.** The events and the outcome file have the same author. Matching them proves the sequence was written as it happened and by the integrated client; it is not an independent witness that no GPU existed.

**The record during the dispatch window.** The Record of the title is Codex's file. For the void, Codex pushes the record (with the start and six attempt events), the marker and the outcome file; root takes those exact blobs, runs the void command against the pinned ledger, commits record, marker and ledger together and names the commit; Codex takes that record back before writing it again. Between the push and root's commit Codex does not write the record.

**Order of the remaining work.** Root builds the void command once, against the final register delta and the integrated client, then one combined independent re-check covers the delta, the client and the command. Until then the RunPod fallback is not available. Nothing here forecasts, reserves or dispatches; the shot 4 size question is with the owner.

## What the no-GPU confirmation must prove (PR 136 comment 7857765206), 2026-12-19T00:50Z

Codex reports a real limit: the installed Colab client's exit code 1 or a timeout does not say whether a runtime was assigned, and an empty list of current sessions does not prove that no allocation ever happened. It proposes `PROVIDER_CONFIRMED_NO_ALLOCATION` and holds the fallback proof until a provider observer is qualified. Also noted: Codex re-ran the positive void-close case at `10773824` and confirms R4-02 closed (comment 7857700972).

**Root's ruling: the limit is ACCEPTED; the proposed bar is NOT ADOPTED, because it asks the confirmation to prove more than the void needs.** The void rests on two separate facts.

1. **The one authorised run was not spent.** This does not depend on allocation at all. It holds because the allocation-only flow never calls exec: no model is loaded and no generation starts, whatever the provider assigned. The client asserts `model_loaded`, `generation_started` and `attempt_marker_possible` false from its own control flow, and only while it is the one start of the job. A return that arrives later from the voided job already spends both runs (re-attack 4, R4-02).
2. **There is no runtime to run on.** The owner's instruction is "if no GPU gets allocated on colab even after the last retry, run on runpod". What it needs is that six attempts left the job without a usable runtime, not a proof about the provider's internal history.

So `NO_GPU_CONFIRMED` means exactly: the request returned no runtime, and a read-only listing by the supported client, taken at least 30 seconds after the request ended, shows no runtime assigned to this flow. The closed method name is `POST_REQUEST_ASSIGNMENT_LIST_EMPTY`; `evidence_sha256` is the hash of the sanitised listing; `at` is the time of the listing, and the 210 seconds to the next attempt are counted from it.

- A listing that shows a runtime is `GPU_ALLOCATED`, even when the request itself timed out: the flow stops, there is no void, and the job runs on Colab.
- A listing that fails or cannot be read is `UNKNOWN`: the flow stops with no outcome file and no fallback.
- A runtime that was assigned and lost between request and listing costs at most idle units, already counted from the attempt's start against the reservation. It cannot generate, so it cannot make a second run.

**What this does not claim.** The reading is the provider client's view at one moment, by the same author as the events. It is not a provider attestation, and the record says so. If the supported client has no read-only listing, or the listing cannot tell this flow's runtime from another, the method is not available and the fallback proof stays on hold; Codex reports which is the case before writing the client around it.

No threshold, cap or guard changes. Nothing is forecast, reserved or dispatched.

## Shot 05 from the held MV-2 frames; claim on the moving lane (PR 136 comment 7857855029), 2026-12-19T00:56Z

- **Shortcut ADOPTED.** Shot 05 uses MV-2 frames 1 to 103 only (timing v5; the motion review's table). Frames 1 to 119 are received, verified and stored, so shot 05 is built now by a maker in root's lane and goes to an independent clip review. Each frame is final and hash-bound; one host throughout; nothing is claimed about the 226-frame clip. Shots 07 (226 frames) and 13 (142 frames) have their specs prepared and build when their frames are held.
- **Claim on `render/composite/moving.py` NOT GRANTED.** It is assigned to a maker in this lane as of this entry. The build, the lane tests, the private store and the independent review are here, and so are the frames; a second writer adds an integration round, and an overlay build on the second host would take CPU and disk from frames 120 to 226, which only that host can render and which are the critical path for 07 and 13.
- **Asked of Codex:** close and deliver 120 to 159, queue 160 to 226 without a gap, and name the batches so the transfer entries are issued ahead of time.

## The listing cannot identify the flow: an empty account-wide list is enough (PR 136 comment 7857908763), 2026-12-19T00:59Z

Codex, from the installed client's source: a supported read-only listing of current assignments exists; it carries no job, start or session identity, so it cannot tell this flow's runtime from another on the account; the client library retries an assignment three times by default unless `COLAB_CLI_ASSIGN_RETRIES=0`.

**Root's ruling.** Both facts ACCEPTED. The hold on the fallback proof is lifted on a stricter condition that needs no attribution: an empty account-wide list says more than "no runtime of this flow".

1. The listing is readable and empty before attempt 1; otherwise the client refuses before the start event and allocates nothing.
2. `COLAB_CLI_ASSIGN_RETRIES=0` is required and recorded: six attempts are six requests.
3. After a failed or timed-out request, a listing at least 30 seconds later: empty is `NO_GPU_CONFIRMED`; not empty is `UNKNOWN` (stop, no outcome file, no fallback, the unattributed runtime is recorded for the account's holder; the client releases nothing it cannot attribute).
4. A request that returns an assignment is `GPU_ALLOCATED`.
5. One added event, `job/section_s_allocation_close` (job identity, `start_id`, `at`, `confirmation`, `evidence_sha256`, `assignments_empty: true`), taken at least 60 seconds after the sixth confirmation; the outcome file is written only after it, and the void command requires it.
6. Qualification: one real read-only listing recorded by hash before production reliance; a positive control is recorded the first time this client's request returns a runtime, and until then the record says it has not been observed.

**Limits, stated.** A listing that wrongly reads empty cannot cause a second generation (exec is never called in this flow); its cost would be idle units on an unattributed runtime. The flow needs an account with no other runtime. An `UNKNOWN` stop returns to root for a recorded ruling; nothing re-arms by itself.

## Release gate re-attack 10 on rules 9: disposition, 2026-12-19T01:07Z

Filed: `docs/media-studio/supervision/release-gate-reattack-cr10-20261219.md`. Independent reviewer; nothing in the repository changed by it.

**Result.** No P1 for the second round running. Every PASS it reached on negative, conditional or self-attested material still needed a registered review record saying PASS for that exact item, subject, title, reviewer and declared producer. 0 exceptions in 2192 gate-layer mutations and 0 inside the contract layer in 8737. The real title, decided dry in memory, is HOLD on all 11 gates with `records_relied_on` 0. The CR9 tests are not vacuous: removing each rules 9 check is caught by 1 to 4 tests.

**Root's ruling.**

- CR10-01 to CR10-08 ADOPTED. Rules 10 is ordered and is the last hardening round of Phase 1.
- **The method changes** (owner mandate J: change the method where an approach keeps failing). Word lists are not extended again; CR10-02 shows they cannot close (33 of 35 negative or conditional bases still pass). A review record gains structured `conditions` (empty for a PASS) and `scope` (territories and uses, which must cover what the decision needs), and an unknown key holds. The scans stay as a tripwire.
- **False holds on honest text are removed before real records are written** (about 13 per cent of a hedge-only sample): the canonical Apache-2.0 text by normalised hash, verified verbatim quotations, identifiers, a null `source_url` only for model-made or pipeline-made rows. Each exemption gets its adversarial twin as a test.
- **A PASS decision lists what a person must read**: every relied-on record with every file it cites; each attested row; each row declaring `same_asset_as`; each clause-route row with its licence page and every licence or model-card file its reviews cite.
- **The rule in force is unchanged**: a HOLD or FAIL stands; a PASS is necessary and never sufficient. The one-author limit stays declared (one author still needs 8 files to move the three script gates, about 300 to move all).
- After rules 10: one narrow re-check of that change only, then the gate's rules are fixed for the first film. A further full re-attack belongs to Phase 2 unless a P1 appears.
- For WS-F: the final field list of a review record follows rules 10. Records written before it would lack `conditions` and `scope` and would hold.

## An obsolete patch target in root's section S test (PR 136 comment 7858067121), 2026-12-19T01:09Z

Codex ran its six frozen files with root's budget and command line: 457 passed, 1 failed. The failure is root's test `test_close_that_cannot_spend_settles_nothing`, which patched `mark_section_s_return` while the close path calls `mark_section_s_closed`. In root's tree the second delegates to the first, so the test passed here; in Codex's delta it no longer does.

**ADOPTED; verified in the source** (`eav/cli.py` close path calls `mark_section_s_closed`). The test now patches the function close actually calls. A second test with the same weakness (an ordinary job closes without touching a register) now patches both names, so it cannot become vacuous. 129 passed with 142 subtests on root's run of the three section S files; mirror identical. Test file sha256 `e6199e95b5bb6d0a5a13a7ac9318cb7cc295d506e1f3c2d59e25bdbddba8bea6`. No safeguard changed. Codex's own extra finding (a copied title or a wrong or missing ledger edition or root passing its new reservation helper) is its fix in its files and is covered by the combined re-check.

## Section S six-file delivery and the listing observer (7858321445)

Codex delivered the register delta and the opt-in allocation-only Colab client at `3af24ac9` (PR 148). Disposition:

- **Applied.** All six file hashes equal the statement; root's tree equalled the delivery's base for all six. Applied byte
  for byte and mirrored at `ab605373`. Root's own run: 485 passed, 263 subtests, title-literals guard 15 passed. This is
  integration for further work, not dispatch readiness.
- **SDK hazard accepted as a requirement.** An HTTP 200 with an empty body is normalised by the SDK to an empty list; a
  listing therefore counts as readable only when the typed response was verified, and any exception in the observer is
  unreadable. An unreadable listing is never "empty".
- **Observer not accepted as a private blueprint.** A void rests on the listing, so the observer must be integrated,
  tested with the four fake-response controls and covered by the client hash the void command compares. Returned to
  Codex for delivery under its temporary claim.
- **Who runs it.** No authenticated Colab client exists in the cloud container and the owner's computer is not attached
  to root's session; the party holding an already valid client (Codex, as dispatcher) runs the read-only qualification
  and later the allocation. No authentication is bootstrapped: if a client cannot be had without prompting or saving a
  credential, that is the owner's own sign-in step.
- **Live qualification** (one read-only account-wide listing, recorded by hash) may be taken now; it spends nothing and
  is not a dispatch. The positive control stays "not yet observed".
- **Limits kept on record:** tests are not the live qualification; the listing is the client's view, not a provider
  attestation; the same party writes the events and the outcome file; an `UNKNOWN` outcome returns to root.

Still owed before any dispatch: the void command (ordered from a worker), one combined independent re-check, the
integrated observer and its live qualification, the owner's answer on the picture size, the forecast and the tagged
reservation. Answer posted as 7858367630.

## Release gate rules 10 (the last Phase 1 hardening round) integrated

Re-attack 10's findings are implemented in the five gate files (`RULES = 10`; older decisions are stale):

- **CR10-02** A review record carries `conditions` (exactly `[]` for a PASS), `scope` (`territories`: `"worldwide"` or a
  sorted list of ISO 3166-1 alpha-2 codes; `uses`: a subset of commercial, derivative, monetised, redistribution,
  synchronisation) and `quotations`; any other key holds. The gate computes the scope an item needs: worldwide unless
  every destination of the publication contract is restricted, so the six-region website whitelist is never the scope
  of a social publication. No word was added to or removed from any list.
- **CR10-01** `same_asset_as` only to a unique twin of the same hash, kind, source and licence evidence that is not
  itself a twin; a duplicated row id holds. **CR10-03** negative words in path-like values are scanned.
  **CR10-04** the clause route normalises the page, reads every cited text file and needs the quoted clause to end at a
  sentence end. **CR10-05** the platform-label page must be a text file outside the media. **CR10-07** decision kinds are
  a closed set; a foreign metadata hash holds.
- **False holds (CR10-06, CR10-08)**: the canonical Apache-2.0 text is recognised by the hash of its normalised form and
  a look-alike is not; a verbatim quotation bound to a cited file's hash is exempt from the hedge list only; known field
  names are not token-matched; a null `source_url` only for a pipeline-made row with a hash-bound generation record.
- **A PASS names what a person must read** (`person_must_read`, derived, so a stale list fails verification).

Declared residuals, kept on record and not papered over: an unlisted restriction wording (re-attack probe r5) and a
label page that says the label was not applied (l1) still pass the mechanical route; both are listed in
`person_must_read`, which is why a gate PASS is necessary and never sufficient. The worker's old-versus-new proof used
the committed rules 8 as baseline (31 of 36 new tests fail there), because the uncommitted rules 9 copy had been
overwritten. Root's own run: 420 passed, 587 subtests (gate, contract, release and title-literals sets) and the title's
release tests 77 passed. The real title stays HOLD on all 11 gates with `records_relied_on` 0. One narrow independent
re-check is ordered; after it the rules are fixed for the first film.

## Section S void command built; two gaps returned to the literary workstream

`eav section-s-void <job_id> --root <title root>` is in `eav/cli.py` with 19 tests (root's run of the section S, client,
ledger, CLI and title-literals sets: 476 passed, 211 subtests). It refuses, changing nothing, unless one start event
names the integrated client by hash (read at run time), six ordered `NO_GPU_CONFIRMED` attempts meet the 30 s and 210 s
rules, the closing event is at least 60 s after the sixth confirmation, the outcome file agrees with the events, the
dispatcher and identity agree, the run is still `built` on the Colab route, and the reservation in the pinned ledger is
open and tagged. It calls the delivered `_section_s_void_evidence` and `record_section_s_void` and starts nothing.

Two checks are only partial because the delivered files do not record what they need; both go back to Codex:

1. The outcome file holds no `start_id` and no evidence hashes, and `_section_s_void_evidence` fixes its key set, so the
   file is compared on job, authority, input hash, dispatcher, attempt numbers and times only.
2. An attempt event stores when the request began and when the listing was taken, not when the request ended, so the
   30 s rule is checked from the request's start (a lower bound). A `request_ended_at` field is needed.

Not dispatchable until these, the integrated observer and the combined re-check are done.

## Integrated listing observer applied; which sign-in it may use (7858745676); two CI failures on the literary branch (7858450269)

- **Observer.** `b5dab142` (PR 148) adds `observe_existing_client` and four controls in the two client paths; both hashes
  equal the statement; applied byte for byte and mirrored. Root's run of the client, section S and title-literals sets:
  214 passed, 178 subtests. The live listing qualification is NOT RUN and the positive control is unobserved; tests are
  not that.
- **Sign-in.** The allocation request is the `colab` command on the owner's computer, which uses the sign-in already
  stored there, the same one every earlier authorised Colab job used. Ruling: the observer may take its client from
  that same stored sign-in through the same loader the `colab` command itself uses, on four conditions: Codex confirms
  from source that the request path uses that loader (otherwise the narrower path is used); it runs without a terminal
  so a prompt fails instead of waiting; the client is built with no settings store; and a failure of any kind is
  "unreadable", never "empty". No new credential, account, scope or plan. If a silent load is not possible, nothing is
  bootstrapped: that is the owner's own sign-in with the command's login step, asked for once. Basis: the standing GPU
  instruction of 16 December (Colab first, six attempts, no approval for each job) already rests on that stored
  sign-in; nothing here widens it.
- **CI on the literary branch.** The two failures Codex triaged on its head `a9ca5a13` are both differences between that
  branch's older base and the canonical tree, not faults of its two new files: the title-literals guard names a
  constant renamed on the canonical branch at `f7eb3712` (whose check suite has since completed with no failure), and
  the skill file there has 255 lines where the canonical one has 254. No change is asked of that branch; only its two
  title files are taken at integration.

## Narrow re-check of release gate rules 10: FIX FIRST (two P2), fixes ordered as rules 11

The independent re-check of `86c6853c` is filed at `supervision/release-gate-recheck-rules10-20261219.md`. Every CR10
fix holds; no P1 route to a wrong PASS was found; the fuzz (2,192 runs) raised no exception; the real title stays HOLD
on all 11 gates with no record relied on. Two P2 findings come from the two new exemptions, and root accepts both:

- **RC10-01.** A reviewer can quote their own note under `compliance/` and so exempt their own hedge (probes Q1, Q4,
  Q6). Fix ordered: a quotation exempts hedge wording only when it is taken from a captured third-party or owner source
  (the title's `rights/licences/`, `rights/pages/`, or an owner-amendment file); a quotation from any other file is a
  hold reason; overlapping quotations are a hold reason.
- **RC10-02.** The field-name exemption hides hedges written in free text or as keys of a cited JSON file (probes F1 to
  F4). Fix ordered: a registered field name is exempt only as a key of a known schema; in any text value, and in the
  keys of other cited JSON files, identifiers are split and scanned as words.
- **RC10-03 (P3).** Territory codes are checked for shape only; fix ordered: membership of the ISO 3166-1 alpha-2 list.
- **RC10-04** (adopted third-party conditional wording passes) is by design; the cited page is on the person's read list.

What this changes for the literary workstream's evidence records (PR 147): a record's `quotations` may quote only
captured sources, and a basis must not carry field-name-like tokens that read as hedges. The field list sent in comment
7858761455 is otherwise unchanged. The gate is not declared fixed for the first film until the rules 11 change has had
its own narrow re-check. The standing limits stay as declared: one author who writes every title file can still reach a
PASS, so a PASS is necessary and never sufficient, and a person reads the files the decision lists.

## Release gate rules 11 integrated (the fixes for RC10-01 to RC10-03); what changed beyond the order

The rules 11 change is in `eav/publication_contract.py` and `eav/releasegate.py` (`RULES = 11`) with their tests, and
mirrored. Root's own run of the gate, contract, release-origin, title-literals, social, promo and packaging sets:
354 passed, 616 subtests; the title's release tests: 77 passed. The real title stays HOLD on all 11 gates with no
record relied on.

- **RC10-01 fixed as ordered.** A quotation exempts hedge wording only when it is taken from a captured source: the
  title's `rights/licences/` or `rights/pages/`, or an owner-amendment or mandate file of the programme. No `..`,
  absolute path, backslash, symlink or hard link. A quotation from any other file is a hold reason; overlapping or
  repeated quotations from one file are a hold reason.
- **RC10-02 fixed as ordered.** A registered field name is exempt only as a key of a document whose root `schema` is a
  known evidence schema; identifiers in values, and in the keys of any other cited file, are split on `_` and `-` and
  scanned as words.
- **RC10-03 fixed as ordered.** A territory code must be a member of the ISO 3166-1 alpha-2 list (249 codes).
- **Beyond the order, accepted by root because each is stricter.** The hedge word list gains the word `due` (24 to 25
  words), so root's earlier statement that the word lists are unchanged no longer holds; the pinned count in the test
  moved with it. Two existing tests whose fixtures relied on the closed loopholes were rewritten: the quotation test now
  quotes from `rights/licences/`, and the field-name test now asserts that a field name written in running text is
  scanned.
- **A correction of root's own count.** The "420 tests" baseline quoted earlier was a different file set; the seven
  files named above hold 354 tests.

The gate is not declared fixed for the first film until this change has had its own narrow re-check, now ordered. The
standing limit is unchanged: a PASS is necessary and never sufficient.

## Combined re-check of the section S register, round 5: READY FOR A LIVE QUALIFICATION AND DISPATCH PREPARATION

Filed at `supervision/section-s-compiler-review-r5-20261219.md`, on head `07dcdc00`. No probe reached a second run, a
RunPod start without a recorded void, a void the code could have caught, an unreadable listing counted as empty, or a
reservation outside the pinned ledger or without its tag. Six P3 findings; root's dispositions:

- **SR5-01 accepted, before dispatch.** A void rests on events the code cannot tell from hand-written ones, because the
  eight listing readings behind the evidence hashes are not kept. Fix: the client writes the eight readings verbatim
  beside the outcome file; the void command recomputes each hash and requires each reading's observed time to equal its
  event's time; and root records a void only after checking that the events were appended by the client run named in
  the start event.
- **SR5-02 accepted, before dispatch.** A typed empty object built by the SDK from an empty body counts as a readable,
  empty listing, and the SDK version is bound nowhere. Fix: the start event carries the SDK version and file hash and
  the void requires them. The live qualification must show that an HTTP 200 with an empty body reads as unreadable on
  that exact SDK.
- **SR5-03 accepted.** `section_s_status` is to show HOLD after an UNKNOWN attempt, a start with no close, or a
  non-empty close.
- **SR5-04 accepted as a live-qualification item.** Unless the qualification shows that a timeout cancels the request
  on the provider's side, a timeout becomes UNKNOWN.
- **SR5-05 accepted.** The RunPod reservation on the shared provider ledger gets the section S authority tag and is
  re-checked at request time, before any fallback could run. Spending without a reservation is already impossible.
- **SR5-06 done.** `.section-s-build.lock` is in `.gitignore`.

Codex's own re-check of `07dcdc00` (PR 136 comment 7859497097) answers VERIFIED WITH LIMITATIONS with no new material
finding, and hands its temporary claims on the shared skill files back. They are returned to the integration owner in
`WORKSTREAMS.json`, so the five open fixes above are root's, in one round, followed by a delta check; Codex keeps the
title's own paths and stays the Colab dispatcher on the owner's computer. Nothing is forecast, reserved or dispatched.
The run still waits on the owner's own Colab sign-in step, the live read-only qualification, and the owner's answer on
the picture size.

## Shot 13 revision 1: independent review SEND BACK, revision 2 built on the same frames

Filed at `render/composite/evidence/review-shot13-r1-20261219.md`. Two Mediums, both accepted by root: the statement
panel and the credit panel stood 2 to 3 px apart and merged on a small screen (S13-01), and nothing marked the drifting
clouds as an illustration on the shot that says what is not modelled (S13-02). Revision 2 changes only the overlay:
the statement is raised 100 px, the credit unit carries the lane's drift line and is set in four wider rows centred
under the statement, 43 px stand between the two panels on every frame, and the credit's panel is 50.7 px inside the
limb at its nearest (it was 26 px, S13-05). The moving frames are the same MV-2 files 39 to 180. Revision 2 goes back
to the same reviewer for a delta re-check; it is not accepted until that returns.

## Narrow re-check of release gate rules 11: FIX FIRST (two P2), fixes ordered as rules 12

Filed at `supervision/release-gate-recheck-rules11-20261219.md`. The rules 10 probes now hold, every CR10 fix still
holds, the fuzz raised no exception and the real title stays HOLD on all 11 gates with no record relied on. No P1.
Root accepts all six findings:

- **RC11-01 (P2).** A "captured source" is decided by its folder alone, so a reviewer's own hedged note saved under
  `rights/pages/` or `rights/licences/` can be quoted to exempt the hedge. Fix ordered, a change of method and not of
  wording: a title file counts as a captured source only when its sha256 is recorded as the page or licence evidence of
  an asset row that carries a source address and a fetch or read time.
- **RC11-02 (P2).** The word scan does not split camelCase or letter-digit joins, so `subjectToCounsel` or
  `subject2counsel` passes in a basis or as a key of a cited file. Fix ordered: split on case changes and
  letter-digit boundaries.
- **RC11-03 (P3).** The owner-amendment branch of the quotation rule cannot be reached from a record and would be
  unsafe if it ever could. Fix ordered: remove the branch.
- **RC11-04 (P3).** The bare word `due` holds honest text ("due diligence", "no fee is due", "the credit is due to").
  Fix ordered: the bare word leaves the list (back to 24 words) and the phrases that actually hedge take its place
  ("next due", "due by", "due on", "due date", "falls due", "is due to be"). Root's acceptance of the bare word in the
  rules 11 note above was wrong and is withdrawn.
- **RC11-05 (P3).** A destination limited to a non-ISO code fails closed without a named reason. Fix ordered: a named
  hold reason.
- **RC11-06 (P3).** Two rewritten tests: the known-schema control gets its field-name key back, and the helper stops
  filing owner words under `rights/licences/`.

This is the third narrow round on the same exemptions. Root's ruling on method: rules 12 is the last round of this
kind before the first film. If its re-check finds another route through wording, the two exemptions (quotations and
field names) are removed outright and every hedge in a record holds, with the reviewer writing around it. The standing
limit is unchanged: a PASS is necessary and never sufficient, and a person reads the files the decision lists.

## Section S round 5 fixes (SR5-01 to SR5-05) integrated; a delta check is ordered

In `scripts/colab_cli_job.py`, `eav/colab_jobs.py` and `eav/cli.py` with their three test files, mirrored. Root's run
of the section S, ledger, title-literals and ordinary-path sets: 608 passed, 396 subtests.

- **SR5-01.** The client writes `section-s-allocation-readings.json` beside the outcome file, created exclusively and
  before the outcome file; it refuses to start if one exists. Shape: `schema` `eav.section-s-allocation-readings/1`,
  `job_id`, `start_id`, `precondition`, `attempts` (six), `closing`; each reading is `schema`
  `eav.colab-assignment-list/1`, `observed_at`, `readable` true, `assignment_count` 0. The void recomputes each hash
  with the one shared serialisation (`colab_jobs.section_s_reading_hash`) and requires it to equal the event's and the
  outcome file's, and each reading's time to equal its event's. The reading taken before the start is now recorded
  too: the start event gains `precondition_at` and `precondition_evidence_sha256`, the outcome file
  `precondition_observation`.
- **SR5-02.** The start event and the outcome file carry `sdk_version` and `sdk_sha256` (the file the client's class
  was loaded from); the client refuses before any request when either cannot be determined, and the void requires both
  and their equality. The empty-object case stays a live-qualification item, named in the client as
  `LIVE_QUALIFICATION_MUST_SHOW`.
- **SR5-03.** `section_s_status` shows HOLD with a reason after an attempt that is not a confirmed no-GPU, a start with
  no close, or a non-empty close; a status read no longer creates the ledger's lock file.
- **SR5-04.** A timed-out allocation request is UNKNOWN whatever the later listing shows; the run stops and returns to
  root. It may be relaxed only on recorded live evidence that a timeout cancels the request on the provider's side.
- **SR5-05, by a different route than first written.** The shared provider ledger's row has a closed shape with no
  field for the tag, and root does not change the shared ledger's format in the middle of production. The tag (the
  same closed JSON as on the title ledger) is therefore carried as the last part of the reservation's `model_version`
  text and is re-checked before the RunPod request is built; a section S reservation without it, with it twice, or
  with another contract hash is refused. An ordinary job's row is byte-identical to before. A field of its own on the
  provider ledger is a Phase 2 item.

Nothing is wired for production: `--allocate-only` still refuses without an injected runner, observer and SDK
identity, which the live qualification is to supply. Nothing is forecast, reserved, voided or dispatched.

## The section S handoff branch (PR 136 comment 7859767912): close as integrated

Codex asked whether to refresh its handoff branch (pull request 148, head `f1d8c955`) onto the canonical baseline or
close it. Root's disposition: close as integrated, no refresh. Its four files were applied byte for byte at `7c2a9456`
and root has since changed the same files on the canonical branch (`07dcdc00`, `2df655ed`); a refreshed branch would be
an older copy. The 112 failures of its last run are differences between its older base and the canonical tree, not
faults of the delivery. The closing is Codex's or the owner's act; root closes no pull request it did not open.

## Delta check of the section S round 5 fixes at 2df655ed: FIX FIRST (one P2), fixes ordered

Filed at `supervision/section-s-compiler-review-r5-delta-20261219.md`. SR5-03, SR5-04 closed; SR5-05 closed as an
interim (the tag in a text field: the provider ledger itself does not validate it, an audit must parse text, and the
check runs at the run stage); SR5-01 and SR5-02 partly. Root accepts the three new findings:

- **SR5D-01 (P2).** The readings and SDK checks sit only in the command's proof, not in the register's
  `_section_s_void_evidence`, so the library call records a void without a readings file or with a bad SDK identity,
  and deleting the readings file after an honest void leaves the RunPod build and request gate passing. Fix ordered:
  both checks move into `_section_s_void_evidence`, which serves the void, the build guard and the request gate.
- **SR5D-02 (P3).** `sdk_identity_of` hashes one module file and can take the version of an unrelated distribution.
  Fix ordered: the one distribution that owns the module's file, refusal when there is not exactly one, and a hash over
  its whole recorded file list.
- **SR5D-03 (P3).** The SDK identity is injected apart from the observer. Fix ordered: the observer returns the
  identity of the client it actually used and it must equal the start event's.

What stays a procedure rule, declared and not a code defect: a consistent hand-written set of events, outcome and
readings is accepted, so root records a void only after checking that the events were appended by the client run named
in the start event. The live read-only listing qualification does not wait on these fixes; its result is treated as
binding only after SR5D-02 and SR5D-03 are in.

## Dispositions of 22 December: PR 136 comments of 19 and 20 December read after the idle gap

Read on 22 December; the session had been idle since about 03:15Z on 19 December. Each is information weighed against
the repository, not an instruction. The owner's message of 22 December (`OWNER_AMENDMENTS_20261222.md`, section V) gives
Codex the active production timelines of Earth and Thakurda.

- **7859889204 (P1, the SR5 checks must run in the fresh locked core): ACCEPT.** It is the same defect as SR5D-01 of
  the delta check above, raised from P2 to P1 on Codex's four reproduced negative controls (readings file deleted after
  the proof; precondition replaced after the proof; start SDK identity changed after the proof; the library call made
  directly without readings), each of which still gave a recorded void at `2df655ed`. The fix is root's: the SDK and
  readings validators move into the register's own evidence check under the fresh transition, with the command keeping
  its early diagnostics. In progress in the working tree, not pushed, not mirrored; section S dispatch and any void stay
  on HOLD until the corrected head has been replayed by Codex's same probes.
- **7859921471 (public-route list shape): ACCEPT.** On the public route a reply with the list field missing, null or
  of another shape is read by the client as an empty list and the observer then says readable with a count of zero.
  The observer must require the route's list field present, non-null and correctly typed before the client collapses
  it; explicit empty and valid non-empty replies stay as they are. Fixed with the same change as the item above. The
  empty-body control is closed for the pinned client; live qualification stays HOLD.
- **7861948438, 7862522302, 7871894321 (shot 07 maker records): DELIVERED.** Root's shot 07 r1 was built on 19 December
  from all 226 second-host frames (clip sha256 `b24753c6a83848d39aea34cc0209eb7cd0327b63fe8cf64611d0b643152b15c6`,
  321,327,278 bytes) and was never reviewed. Its three records (`.media.json`, `shot-07.manifest.json`,
  `shot-07.frame-records.json`) are committed with this section under
  `production/audiovisual/earth-stops/media/composite-moving-mv2-shot07-r1/`. There is no newer root revision, no
  exception and no active maker on shot 07 in the cloud.
- **7863080951 and 7871964399 (the relayed owner hold on shots 06 to 08; "use E as foundation"): NOTED AS REPORTED.**
  They reached root only through the pull request. Root does not accept, review or send to review its own shot 07 r1,
  and treats the three shots as held; the versions A to E+ are Codex's and are on the owner's computer, not in the
  cloud. An independent first-viewer read of the checkout's clips is under way and will say plainly that it does not
  cover Codex's later versions.
- **7862522302 (encoder colour tags in `assemble.py`; the 717-sample lag of mix 3 against the dry narration): RECEIVED,
  not yet dispositioned.** Both are checked on the candidate master's host before any change; no audio is re-timed.
- **7872624154 (mix 3 stage provenance): PARTLY ANSWERED, the comparison is owed.** The mix 3 stems-stage folder is in
  the cloud scratch area and untouched: its eighteen links point at the title's music job folder
  (`production/audiovisual/earth-stops/music/music-4285f52d/`), which is intact. Two older scratch sets, `sound/mix1`
  and `sound/chain-E`, were archived to the private store with read-back at 03:14 to 03:16Z on 19 December, before the
  request, and are restorable from the indexes under `docs/media-studio/render/evidence/scratch-archive-20261219/`.
  The comparison Codex asks for (original against staged file sha256 and file type for the seven named stems, with the
  run receipts) is not yet done. Nothing is rebuilt or overwritten meanwhile.
- **7872271698 (64 of 65; the cloud-derived 8192 map is not in `rights/assets.json`): AGREED on the count** (shot 13 r2
  made it 64). The derived cloud map gets a rights row only if a version of a shot that uses it is selected; that
  selection is now on Codex's timeline, and the row is root's to write truthfully when it is.
- **7885235811, 7885563611, 7889913759 (FV-1; pull request 149): RECEIVED.** The nine-file `integration.patch` is not
  applied. Root reviews it in the integration lane (the gate, the entry point and the mirror are root's) and applies it
  only after its own test run; the owner's message of 22 December makes the FV-1 sequence mandatory for every title.
  The caption-track candidate for the opening and the corrected Suomi record are noted; the record is linked by hash
  when the rights rows are next written.
- **7859874699, 7859995068, 7860627346, 7861004858:** acknowledged. Pull request 148 is closed as integrated; the SDK
  qualification record on the literary branch (`4d616a35`, blob `6ed6673d`) and the five supporting records at
  `340f1da2` are linked by hash as supporting evidence only, after the gate fix lands.

### Dispositions of 22 December 2026 (recorded 22 December 2026, 06:00Z)

- **7938570856 (acknowledgement of the ownership split, latest private cuts, FV-1 input format): ACCEPTED AND
  REGISTERED.** `WORKSTREAMS.json` gives WS-E the Earth assembly and cut; the acceptance record stays with WS-A1.
  The Thakurda working cut is `8df59ffc` and `173fb903` is its review proxy, as stated; the frame offset between the
  two is still asked for. The Giant's FV-1 set will be sent with neutral names, manifest apart, maker notes sealed.
- **7885235811, 7885563611, 7889913759 (FV-1 `integration.patch`, pull request 149): REVIEWED, NOT APPLIED: FIX
  FIRST.** Independent adversarial review: `fv1-integration-patch-review-20261222.md`. The release-gate part is sound
  (no record, wrong or new bytes, "not applicable" and an external READY without human closure all hold or refuse; no
  threshold lowered). Four P1 stop integration: no dispatch code reads FV-1, so a held or rejected proof blocks no
  expansion (FV1R-01); a closed finding cannot carry to a later master or a second cut (FV1R-02); a false positive, a
  finding on the final READY review and a finding fixed from a later cut can never close (FV1R-03); a local review or
  its findings can be dropped and re-signed and still pass (FV1R-04). Six P2 and three P3 follow in the file,
  including the FIXED, REGRESSED and UNTESTED classes the owner's sequence names (FV1R-05) and the maker passing as
  reviewer through look-alike names (FV1R-06). The patch also breaks the 254-line `SKILL.md` test and one promo test
  (FV1R-10). The revision is Codex's; root applies the next version after its own run. Limits of the review: one
  reviewer, synthetic fixtures, no real private register, no browser run of the player.
- **Section S register, head `cc934f3b`:** independent delta check filed
  (`section-s-compiler-review-r6-delta-20261222.md`): FIX FIRST, one P2 (SR5E-01). Fix in hand; replay after the next
  head. During that check another worker stopped the reviewer's test shell by mistake; the affected ordinary-path
  results (test_colab_jobs, test_importer, test_adopt, test_edit) are treated as unconfirmed and are rerun with the fix.

## 24 December 2026: FV-1 packaging gaps (pull request 136 comment 8037661171)

Disposition: **noted, not applied.** The FV-1 closure and assessor it names are not on this branch (97aec756 was held at
01d3d8ad and not integrated), so neither gap is on the Earth release path, which is `prove.verdict` and `releasegate`.
The comment's patch is truncated and is not applied from a comment; review follows a scoped commit on the owner's branch
with the full suite and mirror checks. For that revision: the `human=True` closure does conflict with CB/CC and needs an
authenticated non-maker route, not a relabelled one; take the 95 floor from the title's own record, not a contract hash
written into the shared assessor. Not independently reproduced here.
