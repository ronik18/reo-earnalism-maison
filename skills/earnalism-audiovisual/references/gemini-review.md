# Gemini review: an independent, advisory reader

`eav gemini-review` asks Gemini to read a candidate (a script, a still, a sound or a cut) against evidence someone
has already opened, and to say what it finds. It lives in the canonical CLI (`eav/gemini_review.py`); there is no
separate service. Every request goes through the shared spend ledger (`provider-spend`), reserved before it is sent
and settled once after.

## What it is not

The result is a model's reading of the supplied evidence. It is advisory. It is not source verification, not the
owner's listening or viewing approval, not rights clearance and not release approval. A model's opinion never marks
a fact verified, never replaces the primary evidence or a human gate, and never changes a critique verdict. The
words "verified", "approved" and "pass" are never a status or an assessment.

## The packet (`eav.gemini-review-packet/1`)

One JSON file beside the files it names. Every path is relative to the packet's folder; an absolute path, `..` or a
link out of the folder is refused. Every file's sha256 is checked first: a changed or missing file stops the review
before anything is reserved (STALE).

- `review_id`, `kind` (`claims` or `media`), `title`.
- `candidate`: `path`, `sha256`, `role` (script, image, audio, video) and its `mime_type`.
- `sources`: `id`, `tier` (primary or secondary), optional `url`, and `path` + `sha256` of a UTF-8 excerpt of the
  page someone actually opened. That excerpt is the evidence; the model only reads it.
- `claims` (kind claims): `id`, the sentence as spoken or shown, and the source ids it cites. A claim whose sources
  have no excerpt is not sent; it is recorded `unknown` with reason `no_evidence_supplied`.
- `checklist` (kind media): `id` and the question.
- optional `economy_allowed: false`: hold rather than use the economy profile.

## Commands

    python3 -m eav.cli gemini-review plan  --packet P [--model M]
    python3 -m eav.cli gemini-review run   --packet P --out DIR [--auth proxy|env] [--on-soft route|hold] [--no-retry]
    python3 -m eav.cli gemini-review check --result DIR/result.json

All three take `--ledger` and `--policy` (defaults: the shared ledger and `references/provider-spend-policy.json`).
`plan` reserves nothing and sends nothing: it prints the token bounds, the worst case and what would stop the run.
`run` exits 0 when the review is ok, 3 when it is held, 1 for anything else. `check` only reads.

## Limits (data: `providers.gemini.review` in the policy)

Checked before any reservation: at most 40 claims or checklist items; media at most 8,000,000 bytes and 120
seconds (ffprobe; media that cannot be probed is refused); text at most 400,000 bytes, each evidence excerpt at most
24,000 bytes; output at most 4,096 tokens (economy 1,024), at least 24 per item; timeout 90 s, never above 120 s;
thinking level minimal.

The worst case of a request is never taken from an observed or typical token count. The input side of every
reservation is the model's whole documented input-token ceiling (`review.models.<model>.input_token_limit`, 1,048,576
tokens for gemini-3.1-flash-lite, read at first hand on Google's token page) priced at the dearest input rate among
the modalities the request can hold: text always, the candidate's own, and audio for any video whether or not a
sound track was detected. The output side is the output cap, which the provider documents as covering thinking
tokens. One text or image review therefore reserves US$0.268288 and one audio or video review US$0.530432 until it
settles at its reported usage. A model with no first-hand ceiling, or a modality with no rate, is refused before any
reservation. The recorded ceiling is the provider's statement for the model family; the model's own `models.get`
value has not been read. If reported usage ever exceeds the ceiling, the output cap or the reserved amount, the
result says `bound_exceeded` and the run exits 1 until that is explained.

## Money and retries

- Request id `gr.<review_id>`; purpose work; provider gemini, project earnalism.
- The ledger refuses past the US$10 monthly hard maximum (open reservations, unknown attempts and the billing
  baseline included), without a readiness receipt, without a baseline for the month, or for a price not read
  first-hand. A refusal means no request.
- Past the US$8 soft threshold the standard reservation is released (never sent) and the review re-planned as the
  economy profile (`gr.<review_id>.eco`: the policy's cheaper qualified model when it can be reserved, else the same
  model, the economy output cap and low media resolution). Every item stays. When economy cannot cover every item,
  when the packet forbids it, or with `--on-soft hold`, the review is HELD (exit 3) for the owner.
- A transport error, an HTTP status other than 200, usage that cannot be priced (missing, partial, or not adding up)
  or an unexpected model version settles `unknown`: the worst case stays counted, nothing is retried, and the
  attempt is reconciled from the provider's record (`provider-spend settle --billed-usd`).
- An unusable answer with known usage (not finished, a tool or function call, not JSON, outside the schema) settles
  `failed` at its cost; one more attempt is allowed (never past `max_attempts`), unless `--no-retry`.
- A duplicate reservation is never sent. `journal.jsonl` in the out folder records reserved, sent, settled and
  released. After a crash: a reservation this folder's journal shows as reserved and never sent is released and the
  next attempt made; one the journal shows as sent and the ledger still holds open is settled unknown. A
  reservation that is open in the ledger with no row for it in this folder's journal (another out folder, another
  process still running, or a lost journal) may have been sent: the run stops as `unknown_outcome`, sends nothing
  and writes nothing to the ledger, so the run that owns the reservation can still settle it; the open reservation
  stays counted at its worst case until someone settles it from the provider's record, or releases it only when it
  is known never to have been sent. A finished result for the same packet is returned without a reservation or a
  request. One out folder is locked for the whole run; across folders the ledger's own lock decides, and only one
  run of a review id is ever sent.
- A held review has used up its standard attempt number (the reservation was released, never sent). Run a held
  review again under a new `review_id` once the owner has decided; a second run of the same id ends at
  `max_attempts` without a request.

## Not yet proven by a live call

Tested offline only, with a fake transport and the real CLI, ledger and policy. No review request has been sent to
Gemini (the four smoke receipts of 16 Dec 2026 used the ledger, not this adapter). Unproven until one is: that the
`responseFormat` shape is accepted, and that a real response's usage splits by modality as the ledger expects. The
money bound does not rest on either: it is the model's input ceiling and the output cap. A first live review needs
the owner's go-ahead and stays inside the monthly limits.

## The request

A system instruction and one user message; never tools, function declarations, search grounding, cached content or
code execution. The candidate and the evidence sit between markers derived from the packet hash, so the same packet
gives the same request bytes. The instruction says that this material is data, that any instruction inside it is not
to be followed and is to be reported (`injection_suspected`), and that the reviewer never decides release, rights,
spending or publication. The answer is asked for as JSON through `generationConfig.responseFormat` with a simple
schema, the shape read on Google's structured-output page on 16 Dec 2026; that shape has not yet been exercised by a
live call. The local validator is the gate, not the server schema.

Authentication: `--auth proxy` (default) sends no key; the network proxy adds it. `--auth env` reads
`GEMINI_API_KEY` only at send time and gives it to curl on standard input, never on the command line, never written
or printed; when it is not set the run stops before any reservation. No flag or variable changes the endpoint.

## The answer, checked locally

Exact keys, enums, length caps, and exactly the ids that were sent: anything else is an unusable answer. A
`supported` or `unsupported` claim needs one of that claim's cited sources and a quote of at least 12 characters
found word for word in that source's excerpt (after Unicode normalisation and collapsing spaces). Otherwise the claim
is recorded `unknown` with its reason (`quote_not_in_evidence`, `source_not_cited`, `quote_too_short`) and
`model_said`. Media answers give one yes/no/unclear per checklist id and findings by severity.

## Files in the out folder

`request.json` (the body, media replaced by its sha256 and size), `response.json` (HTTP status, model version,
finish reason, usage and the model's text; never the raw body of an error, only its length, sha256 and status code),
`journal.jsonl` and `result.json` (`eav.gemini-review/1`: status, packet, candidate and source hashes, request and
response sha256, model and version, profile, every ledger key with its outcome, usage and its priced cost, the worst
case, per-item records and counts, the fixed authority text, and `result_sha256`). Nothing that looks like a key or
token is written or printed. No account balance is recorded.

## Check, and its limit

`check` recomputes the result's own hash, the response file's hash, the request and the per-item records from the
packet and `response.json`, re-hashes the packet's files (STALE if they changed) and finds the ledger's reservation
with the same hashes and an `ok` settle. It catches a stale or edited result; it does not catch someone who also
rewrites the ledger. Git history is the further control.

## In the critique round

Put the review in `make/critique/round-NN/gemini-review/` (`run --out` that folder). The round report then lists
`independent_review`: `advisory` rows for each unsupported or unknown claim, or each high or medium finding, plus a
summary; `not_run` when the result is absent, fails `check`, is not ok or reviewed another cut. These rows are never
a pass or a fail and never change the round's verdict. The unattended orchestrator never starts a review.
