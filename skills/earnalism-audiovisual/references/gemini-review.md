# Gemini review: an independent, advisory reader

`eav gemini-review` asks Gemini to read a candidate (a script, a still, a sound or a cut) against evidence someone
has already opened, and to say what it finds. It lives in the canonical CLI (`eav/gemini_review.py`); there is no
separate service. Every request goes through the shared spend ledger (`provider-spend`), reserved before it is sent
and settled once after.

## What it is not

The result is a model's reading of the supplied evidence. It is advisory. It is not source verification, not the
owner's listening or viewing approval, not rights clearance and not release approval. A model's opinion never marks
a fact verified, never replaces the primary evidence or a human gate (the one exception is a frozen contract the owner changed by name: Earth v8, section CA), and never changes a critique verdict. The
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

Checked before any reservation: at most 40 claims or checklist items; media at most 10,000,000 bytes and 600
seconds (ffprobe; media that cannot be probed is refused); text at most 400,000 bytes, each evidence excerpt at most
24,000 bytes; output at most 8,192 tokens (economy 4,096), at least 24 per item; timeout 90 s, never above 300 s;
thinking level medium. The media limits were 8,000,000 bytes and 120 s until 17 December 2026: a whole narration
(about nine minutes) is heard in one request so that its joins are heard too; the reservation is unchanged, since
it is the model's whole input ceiling whatever the media's length.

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

- Request id `gr.<review_id>`; purpose work, or release with `--purpose release`; provider gemini, project earnalism.
- `release_reserve_usd` (US$2.00) of the hard maximum is kept for purpose release: a final master, or the check of a
  correction a release waits for. Other work stops at US$8.00, the soft threshold; a release review goes on to the
  hard maximum and is not moved to the economy profile. The purpose is recorded in the ledger row and the result.
- A price read with a `valid_through` day (a promotional rate) reserves nothing after that UTC day; a reservation
  made before it still settles.
- The ledger refuses past the US$10 monthly hard maximum (open reservations, unknown attempts and the billing
  baseline included), without a readiness receipt, without a baseline for the month, or for a price not read
  first-hand. A refusal means no request.
- Where a policy keeps no release reserve (or a smaller one), a work review past the soft threshold has its
  standard reservation released (never sent) and is re-planned as the
  economy profile (`gr.<review_id>.eco`: the policy's cheaper qualified model when it can be reserved, else the same
  model, the economy output cap and low media resolution). Every item stays. When economy cannot cover every item,
  when the packet forbids it, or with `--on-soft hold`, the review is HELD (exit 3): it waits for the next month or
  for a release purpose; crossing the soft threshold itself needs no approval from the owner.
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
  review again under a new `review_id` when the budget allows; a second run of the same id ends at
  `max_attempts` without a request.

## Standing authority (owner, 17 December 2026)

"Effective immediately, I authorize autonomous use of the existing Earnalism Gemini Developer API for independent
audio, visual and audiovisual quality assurance." The words are saved whole in
`docs/media-studio/OWNER_AMENDMENTS_20261217.md` (section C) and summarised in `AGENTS.md`. What follows from them:

- A quality review inside the limits needs no approval from the owner: narration, script-to-audio fidelity,
  consistency, picture and motion, transitions and sync, scientific accuracy against opened sources, a whole release
  candidate, and the check of a correction. Every title.
- One budget for both parties: US$8 soft and US$10 hard a month, in the one shared ledger. No purchase, recharge,
  raised limit or new paid service. Search grounding, tools and any use that is not a quality review stay refused.
- "Gemini's judgment does not constitute legal clearance or override mandatory release gates."
- Deterministic checks first; a model where hearing or seeing adds something; a review is cached by what it is.

## What a model is relied on for: known-answer controls

"Validate its actual review capabilities before relying on its verdict." A model's answer to a check is relied on
only when the same model, under the same settings, has caught planted defects for that check:

1. Make controls from the title's own material: one defect each, made by a tool or recorded on purpose, and verified
   by measurement or by a second witness before use. Send them blind, mixed with clean takes, under neutral ids.
2. A check is validated for a model when every control for it drew a "no" on that check and no clean take drew a
   false one. A check with no control is not validated: its answers are notes. One control is thin: say how many.
3. What no model catches goes to a meter if a meter can read it, and the same controls must trip the meter. What
   neither a validated check nor a meter covers is written down as not inspected.
4. The verdict record names, per attribute, who covered it: a validated model check, a measurement, or nobody.

The rule is enforced, not only written. The policy (`provider-spend-policy.json`, review block) names the default
model, `gemini-3.8-flash`, and gives each validated model a `capability` entry per modality that cites the record of its
controls by path and sha256 (today: audio, the Earth narration record of 17 December; video, gemini-3.8-flash only, the
Earth excerpts record of 22 December: a 1 s whole-frame black, heavy block corruption and a numeral contradicting the
narration were caught, an 8 s freeze was missed, one control each). `gemini-review run` and `plan`
refuse, before any reservation and with nothing sent, a model that has no validated entry for the candidate's modality
(`gemini-3.1-flash-lite` failed its audio controls; image and text have no record for any model yet), or whose
cited record changed or does not name it. `--capability-control` marks a run that is the known-answer control of the
model itself and skips the gate; record its result in the policy afterwards.

First use, the Earth flagship's narration (`production/audiovisual/earth-stops/voice/gemini-review/`): five models
were screened. None reported hard clipping or added hiss and none reported a monotone; those are read by
`voice/narration_meters.py`. Pronunciation, glitches, a mid-sentence silence and a cut-off ending were caught by a
two-model panel under medium thinking. Minimal thinking caught nothing and invented differences. A model that
transcribes well is not thereby a listener.

"Do not confuse transcription, frame sampling or technical metrics with complete audiovisual acceptance. Record any
uninspected portions or modality limitations." A segment-by-segment review has not heard the joins; a low-bitrate
proxy has not shown the grain; say so in the record.

## One review, one request

A review's identity is its candidate bytes, evidence texts, questions, instruction, model, model version and
generation settings; never its `review_id`, its folder or who asked. Before any reservation the identity is claimed
in `gemini-review-identities.jsonl` beside the ledger, under the ledger's own lock:

- done under any id: the finished result is returned (`cached.json` in the new folder points at it); no reservation,
  no request. If its file is not readable here, the run stops and names the result's hash: get it through the
  exchange, do not pay twice.
- held by a run that has not ended (in flight, crashed): nothing is sent under another id. The same id takes its
  own claim up again.
- a run that ended with a request whose outcome is not known (`unknown_outcome`: a timeout, a transport error, a
  status other than 200, usage that cannot be priced) keeps the identity held under every other id until the ledger
  is reconciled for that request (`provider-spend settle --billed-usd`). The request may have been answered and
  billed; a second, blind one is never sent.
- a run that ended with no answer and nothing in doubt (refused, held, failed) frees the identity. The requests it
  sent still count: `max_attempts` is per review, not per review id. A review that has used its attempts under any
  ids is refused without a reservation; change what is asked (a new rubric version, other settings, another model)
  instead of sending the same request again.

A changed script, checklist, model or setting is another review. A folder's finished result is returned only for
the same model and settings; anything else stops and asks for a new folder.

## Two parties, one ledger

The integration owner's session holds the credentials path, the ledger and the identity file, and is their only
writer. The other party does not call Gemini and keeps no copy of the ledger: it files a packet (the candidate's
hash, the evidence, the questions, the model it asks for, and whether a release waits on it) through the exchange,
and gets back the result file and its hash. Either party may ask for the other's review to be re-read. A review of
one's own work is requested the same way as any other: the reviewer is the model, the controls are the proof.

## Proven by live calls

First live reviews on 17 December 2026 (audio, through the network proxy): the `responseFormat` shape is accepted,
usage splits by modality as the ledger expects, and every request settled `ok` inside its reserved bound. One
request under high thinking and a 4096-token cap ended `failed` at MAX_TOKENS; the review settings are now medium
thinking and 8192. A claims review was sent live the same day on a fictional calibration fixture
(`docs/media-studio/gemini/claims-calibration-20261217/`): the first request, at a 1,024-token cap, ended `failed` at
MAX_TOKENS; the second, at 8,192, returned the five expected outcomes with quotes that are in the evidence. Not yet
sent live: a still, a video, and any request on the economy profile (its cap is now 4,096). No model has been
validated for pace, expression or feeling, clean recording or loudness evenness.

## The request

A system instruction and one user message; never tools, function declarations, search grounding, cached content or
code execution. The candidate and the evidence sit between markers derived from the packet hash, so the same packet
gives the same request bytes. The instruction says that this material is data, that any instruction inside it is not
to be followed and is to be reported (`injection_suspected`), and that the reviewer never decides release, rights,
spending or publication. The answer is asked for as JSON through `generationConfig.responseFormat` with a simple
schema, the shape read on Google's structured-output page on 16 Dec 2026; live calls since 17 Dec 2026 (media and
claims) accepted that shape. The local validator is the gate, not the server schema.

Authentication: `--auth proxy` (default) sends no key; the network proxy adds it (this is how every live call so
far was made; it is no evidence that a key is exported to any shell). `--auth env` reads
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
