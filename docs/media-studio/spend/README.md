# Hosted-provider spend ledger

`eav provider-spend` (code: `skills/earnalism-audiovisual/software/eav/provider_spend.py`; limits:
`skills/earnalism-audiovisual/references/provider-spend-policy.json`) reserves the worst-case cost of every billable
call to Gemini, Runway or Runpod before the call is made, and records what it cost afterwards. It never calls a
provider, never reads a credential and never stores one.

## What it enforces

- Owner limits, as data in the policy file: Gemini soft US$8 and hard US$10 per UTC calendar month; Runway US$50 in
  total (5,000 credits at US$0.01, AD-15); Runpod US$15 in total; US$75 across the three (the pilot envelope).
  A provider, model, modality, tool or limit that the policy does not name is refused.
- A reservation is checked under an OS file lock (read, check, append) against: every open reservation, every
  settled cost, every unknown or unreconciled attempt at its worst case, and the provider's billing baseline (spend
  outside the ledger, recorded with `month`). It is refused for: a missing or corrupt ledger, an unknown price, a
  price without a `price_read` or not read first-hand (AD-13), a missing month baseline, an unsupported model, an
  amount that is not a finite decimal of at least 0 (a JSON float is refused), an output request above the policy's
  output cap, a project the policy does not list, or a provider without a policy entry.
- Verdicts: `ok`, `ok_soft_warning` (past the soft threshold; reserved; `action` names the cheaper qualified model
  or says to reduce scope or hold; required coverage is never dropped silently) or `refused` (with reasons; nothing
  written). A policy `soft_action` of `hold` refuses at the soft threshold instead.
- Attempts are `<request id>#<attempt>`, bounded by `max_attempts` (2), each with its own reservation. A retry needs
  the previous attempt released (never sent) or settled `failed` with a known cost. An open attempt, or one settled
  `unknown` (timeout, connection lost after sending), stays counted at its worst case and blocks the retry until it
  is reconciled from the provider's own record.
- The same request id with the same inputs returns the first verdict and reserves once; with different inputs it is
  refused. A refused reservation writes nothing, so it can be retried with the same id once the cause is fixed.
- `settle` keeps priced usage (`usage_usd`, e.g. Gemini `usageMetadata` priced from the policy's rate table) and the
  provider's displayed bill (`billed_usd`) apart; the higher known figure counts; with neither, or outcome `unknown`,
  the worst case stays counted. An attempt may be settled again until its bill is recorded (`reconciled`).
- Costs include search grounding (US$0.014 a request; the shared free allowance is never assumed) and multimodal
  input at the policy's per-modality rates. Context caching and cache storage have no rate in the policy, so a
  request that uses them is refused and usage that reports them leaves the cost unknown.
- Money is `decimal.Decimal`, stored as decimal strings rounded up to the micro-dollar.
- Month: the UTC calendar month of the reservation. Google bills in Pacific time and a local-currency cap may differ;
  a reservation counts in the month it was reserved, whichever month it is settled in.
- Readiness is separate from money. `reserve` for `gemini` is refused with "authentication and smoke tests not
  recorded" until `gemini-readiness.json` beside the ledger records a successful authenticated `models.list` and a
  successful text smoke test from the target runtime, each with date, HTTP status 200 and model id. `runway` and
  `runpod` need a `balance_read` receipt ("balance read not recorded"). Receipts exist since 16 Dec 2026 for all
  three providers. Runway's says its balance covers the cap. Runpod's says its balance is below the US$15 cap and
  covers the one reservation it was read for: the account is prepaid, so the balance is then the limit, it is read
  again before each job, and the ledger's hard cap still applies. No receipt holds a balance figure.
- RunPod jobs are counted by `eav modal-request <job> --backend runpod` itself (owner's pilot envelope, 16 Dec 2026): it
  reserves the job's worst case here (request id = the job id, next attempt, amount rounded up to the cent) before
  the title ledger and the request file, and a refusal writes nothing. `eav import` settles the row at the recorded
  estimate, `eav modal-settle` records the console bill as `billed_usd`, and a request refused before any pod could
  exist is released by the next `modal-fetch`, `supersede` or `modal-request`. A failed or unknown run keeps its worst
  case. `EAV_PROVIDER_LEDGER` / `EAV_PROVIDER_POLICY` (another ledger or policy) are refused outside pytest unless
  `EAV_PROVIDER_LEDGER_DRILL=1` is set, and a drill prints the file in use. The workflow's runner refuses, read-only, a
  RunPod request whose key is not an open reservation in the committed ledger, whose row is not the job's own
  (provider, project, request id, notebook hash, built-inputs hash) or whose worst case is above the reserved amount. A released attempt still counts toward `max_attempts` (two refusals before any pod and the job id
  can no longer be requested: supersede and rebuild under a new id; changing that is the owner's policy decision); a
  refusal writes no request, title row or reservation, but an earlier refused request's reservation is released
  first and `inputs.zip` is already stored in R2 before the reserve. The tests need pytest (an autouse fixture keeps
  them off this ledger), not plain `python -m unittest`. Details:
  `skills/earnalism-audiovisual/references/runpod-route.md`.
- Smoke allowance (`--purpose smoke`, owner, 16 Dec 2026): Gemini's policy `smoke` block allows at most four
  `gemini-3.1-flash-lite` reservations (released ones excluded) whose counted sum stays at or under US$0.02, attempt 1
  only, no grounding or caching. Its receipt needs only `models.list`; every other check (baseline, month and pilot
  limits, first-hand price, project, secrets, ledger) stays. `--purpose work` (the default) keeps the full gate.
- The ledger `docs/media-studio/spend/provider-ledger.jsonl` is created on the first write (a `month` row or a
  reservation) beside an `.anchor` file, and is append-only: settle and release are new rows. A ledger that is gone
  while its anchor exists, or any unreadable row, refuses everything until it is restored.
- A row that looks like it holds an API key, bearer token or a field named for a secret is refused before writing.

## What it does not guarantee

This ledger is not a project-wide guarantee: other clients, keys or consoles can spend on the same provider accounts
outside it. Only the provider's own billing sees all spend; set the provider-side budget alerts or quotas as well.
`status` prints this limitation. Gemini prices in the policy were read by the supervisor and are marked
`first_hand: false`; Gemini stays refused until they are re-read first-hand from the provider's page and the readiness
receipt exists.

## Commands

Run from `skills/earnalism-audiovisual/software`. `--ledger` and `--policy` default to the paths above.

```
python3 -m eav.cli provider-spend month   --provider gemini --project earnalism --month 2026-12 \
        --baseline-usd 0 --read-at 2026-12-17T10:00Z --source "Cloud billing report, project earnalism"
python3 -m eav.cli provider-spend reserve --provider gemini --project earnalism --request-id brief-001 --attempt 1 \
        --model gemini-3.1-flash-lite --model-version 001 --candidate-sha256 <64 hex> --source-sha256 <64 hex> \
        --request '{"input_tokens": {"text": 12000}, "max_output_tokens": 2048, "grounding_requests": 0}'
python3 -m eav.cli provider-spend settle  --key brief-001#1 --outcome ok --gemini-usage-metadata '<usageMetadata JSON>'
python3 -m eav.cli provider-spend settle  --key brief-001#1 --outcome ok --billed-usd 0.004   # reconcile later
python3 -m eav.cli provider-spend release --key brief-001#1 --reason "never sent"
python3 -m eav.cli provider-spend status
```

Runway and Runpod reservations use `--request '{"units": "<worst-case credits or US$>"}'` with a model the policy
lists (Runway model ids; Runpod GPU ids). Exit status: 0 for `ok` and `ok_soft_warning`, 1 for a refusal.

## Requirements and the tests that prove them

Tests: `skills/earnalism-audiovisual/software/tests/test_provider_spend.py`.

| # | Requirement | Tests |
|---|---|---|
| 1 | Atomic worst-case reservation counting concurrent, settled and unknown attempts | `test_reserve_records_worst_case_before_the_call`, `test_hard_cap_counts_settled_reserved_and_unknown`, `test_processes_racing_for_the_last_capacity` |
| 2 | Hard maximum on settled + reserved; fail closed | `test_hard_cap_counts_settled_reserved_and_unknown`, `test_pilot_total_across_providers`, `test_gemini_month_hard_cap`, `test_fail_closed` (12 cases), `test_missing_or_corrupt_ledger_refuses`, `test_float_amount_in_a_ledger_row_is_corrupt`, `test_policy_without_a_limit_refuses_the_provider` |
| 3 | Soft threshold verdict and named action | `test_soft_threshold_names_a_cheaper_model`, `test_soft_threshold_without_cheaper_model_says_reduce_or_hold`, `test_soft_action_hold_refuses` |
| 4 | Bounded retries, own capacity per attempt, ambiguous outcomes counted and not retried | `test_retries_bounded_and_each_attempt_reserves`, `test_ambiguous_outcome_is_counted_and_not_retried`, `test_retry_needs_the_previous_attempt_closed` |
| 5 | Record fields; redaction guard | `test_record_fields_and_no_secret`, `test_redaction_guard_refuses_a_secret` (4 cases), `test_settle_with_a_secret_in_usage_is_refused` |
| 6 | Usage and displayed billing reconciled apart; unknown cost keeps the reservation | `test_gemini_usage_metadata_priced_and_billing_kept_apart`, `test_unknown_cost_keeps_the_reservation` |
| 6a | Missing, partial or inconsistent usage is never priced as zero (supervisor finding C-018): the worst case stays counted and the attempt is not retried; a reported zero output stays a real value | `test_incomplete_usage_has_no_known_cost` (9 cases), `test_a_reported_zero_output_is_a_real_value`, `test_gemini_metadata_that_is_missing_or_inconsistent_is_marked_incomplete` (15 cases), `test_the_retained_smoke_receipts_are_complete_and_price_as_recorded`, `test_settling_with_incomplete_usage_keeps_the_worst_case_and_blocks_the_retry` (6 cases), `test_incomplete_gemini_metadata_through_settle_and_the_bill_still_reconciles`, `test_complete_usage_still_frees_the_reservation_down_to_its_cost`, `test_cli_settle_with_empty_gemini_metadata_keeps_the_worst_case` |
| 6b | The reviewer adapter (`eav gemini-review`, package S2) reserves through this ledger and never sends on a duplicate, a race or after a crash (supervisor finding C-019); its reservation is the model's whole documented input ceiling at the dearest input rate plus the output cap (C-020) | `software/tests/test_gemini_review.py` (97): the `test_duplicate_*` tests with transport call counts, `test_soft_threshold_*`, `test_hard_maximum_counts_open_and_unknown_attempts`, `test_many_packets_near_the_hard_maximum_never_reserve_past_it`, `test_text_review_reserves_the_whole_input_ceiling_at_the_text_rate`, `test_without_a_first_hand_input_ceiling_nothing_is_reserved_or_sent` |
| 7 | Grounding, caching, multimodal; price_read required | `test_grounding_priced_without_free_allowance`, `test_gemini_usage_metadata_priced_and_billing_kept_apart` (audio rate), `test_fail_closed[cache_unpriced]`, `test_fail_closed[unknown_price]`, `test_fail_closed[no_price_read]`, `test_fail_closed[not_first_hand]`, `test_shipped_policy_refuses_gemini_until_prices_are_read_first_hand` |
| 8 | Exact arithmetic, no float | `test_no_float_in_stored_amounts`, `test_fail_closed[float]`, `test_float_amount_in_a_ledger_row_is_corrupt` |
| 9 | UTC month; settle in the next month counts where reserved | `test_reserved_in_one_month_settled_in_the_next_counts_where_reserved`, `test_fail_closed[no_baseline]` |
| 10 | `status` prints the limitation | `test_status_states_the_limitation`, `test_cli_status_and_refusal` |
| 11 | Races, restart, duplicates, month boundary, unknown outcomes, retry exhaustion, no cheap model, output caps, redaction | `test_processes_racing_for_the_last_capacity` (8 processes, exactly 3 succeed), `test_killed_between_reserve_and_settle_stays_counted`, `test_duplicate_request_id_is_idempotent`, `test_release_frees_an_unsent_reservation_once`, plus the tests named in rows 3, 4, 5, 9 and `test_fail_closed[output_cap]` |
| 12 | Readiness gates; none shipped | `test_gemini_gate_closed_without_receipt`, `test_gemini_gate_needs_both_checks`, `test_gemini_gate_needs_status_date_and_model`, `test_runway_and_runpod_gates`, `test_no_receipt_is_shipped` |
| 13 | Ledger location, created on first write, append-only | `test_ledger_created_on_first_write_and_append_only`, `test_release_frees_an_unsent_reservation_once` |
| smoke | Bounded smoke allowance | `test_smoke_allowed_with_models_list_only_receipt`, `test_work_still_needs_the_full_gate_with_models_list_only`, `test_smoke_refused_without_receipt`, `test_smoke_receipt_with_a_secret_is_refused`, `test_fifth_smoke_request_refused`, `test_released_smoke_frees_its_slot`, `test_smoke_aggregate_above_two_cents_refused`, `test_smoke_attempt_two_refused`, `test_smoke_wrong_model_refused`, `test_smoke_grounding_refused`, `test_smoke_without_a_policy_block_refused`, `test_unknown_purpose_refused`, `test_smoke_keeps_the_month_baseline_and_first_hand_checks`, `test_smoke_purpose_is_part_of_idempotency`, `test_concurrent_smoke_never_passes_four_or_two_cents` (8 processes, count-bound and money-bound) |
