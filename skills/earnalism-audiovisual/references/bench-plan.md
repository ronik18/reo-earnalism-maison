# bench-plan: the model-benchmark plan, checked by arithmetic

`eav bench-plan check --plan <file> [--json]` and `eav bench-plan verdict ...` (`eav/benchplan.py`). The benchmark
design is a JSON plan, and a pure module does the sums that were once done by hand. It runs nothing, reserves nothing,
reads no credential and makes no network or provider call. A plan with no errors is arithmetically sound, not
authorised: spending still needs the owner's authorisation, a funded balance read and the `provider-spend` ledger.
It is not a controller and keeps no state. Money is `Decimal`, never a float comparison.

## Plan, schema `eav.benchmark-plan/1` (unknown keys are errors)
- `status` draft | frozen; `pools` {runway, gemini, gpu: cap US$}; `total_cap`; `model_assisted` {enabled, authorised_by, note}.
- `rules`: `plan_share` (a stage's planned worst case must fit under this share of each of its caps), `hard_stop_share`
  (above plan_share, at most 1), `max_unit_quote`, `alpha`, `min_pairs_clear`.
- `offers`: id, candidate, pool, usd, `basis` first-hand | draft | unknown (where the price comes from), `supported`
  yes | no | unknown (is this duration or resolution an offer the provider documents), source (file and line).
- `stages`: id, purpose screening | selection | confirmation | integration, `caps` per pool, `arms`.
  A fixed arm runs every listed offer on every fixture (`fixtures`, `offers`, `rerolls`). A paired arm compares
  whichever offers survived the stage before (`fixtures_available`, `min_paired_fixtures`, `compare`, `compare_min`
  at least 1, `eligible`, `rerolls`, `held_out`); `compare` 1 is one chosen candidate (an integration run).

## Errors (exit 1) and gates (exit 0, `runnable: no`)
- E1 shape, unknown key, duplicate id, missing offer or pool. E2 pool caps must add up to `total_cap`; a pool's stage caps
  must fit its cap. E3 an offer an arm uses is quoted above `max_unit_quote`.
- E4 per stage and pool, fixed worst case = sum of fixtures x offer usd x (1 + rerolls) must be at most
  `plan_share x cap` (every pool is reported, GPU too).
- E5 a paired cell is one fixture rendered by every compared offer with its re-rolls, funded whole or not at all:
  budget = `plan_share x cap` minus the stage's fixed worst case in that pool; cells = min(fixtures_available,
  floor(budget / cell)). A set is admissible with at least `min_paired_fixtures` cells. Every subset of `compare`, down to
  `compare_min`, is enumerated; two offers of one candidate are never one set. Error if none is admissible, if the
  offers span pools, or if two paired arms share a pool in one stage (the budget would count twice).
- E6 a confirmation stage needs a paired arm that is `held_out` with `fixtures_available` at least `min_pairs_clear`.
  E7 model-assisted rating enabled with no `authorised_by`.
- G1 not frozen. G2 a used offer whose basis is not first-hand or that is not documented as supported (listed).
  G3 a candidate in no admissible set: INSUFFICIENT EVIDENCE, never a rank. G4 a confirmation set that funds fewer than
  `min_pairs_clear` cells: direction only.

## Verdict
`verdict --wins W --losses L [--ties T] --rater human|model-assisted [--held-out]`: exact two-sided sign test on non-tied
pairs. `clear_difference` needs held-out data, at least `min_pairs` non-tied pairs and p below alpha, for either rater;
anything else is `no_clear_difference` with the reason. Malformed input is refused with an error and no verdict: alpha must be a
finite number strictly between 0 and 1, `min_pairs` a whole number of at least 1, `held_out` true or false; the other
helpers (`min_wins`, `wilson`, `holm`, `combine`, `cost_per_accepted_second`) refuse out-of-range input the same way. Every verdict carries `claim`: "human preference" or
"AI-assessed preference (not human preference)", a leader (a, b or none) and a 90% Wilson interval. `combine` never
adds the two arms' counts: opposite leaders with either arm clear give no clear difference; otherwise the human verdict
stands with the AI-assessed one attached; with no human verdict the AI-assessed one is returned labelled
`human_ratings: none`. Also: `min_wins`, `holm`, `cost_per_accepted_second` (None when nothing was accepted).
Six wins in six (p 0.03125) is still no clear difference at `min_pairs` 8: the plan's own minimum decides.

## Does not
Run a benchmark, price anything first-hand, read a balance, reserve spend, rate a clip, or approve a result.
Prices, durations and terms the plan marks `draft` or `unknown` stay unknown until read from the provider's own page.

## Fixtures and the seal
`eav bench-plan fixtures-check --dir DEV --set SET.json [--seal S] [--plan P] [--held-out DIR] [--repo-root R] [--json]` checks
the fixture records (`eav/benchfixtures.py`; spec `docs/media-studio/stack/fixtures/README.md`). Exit 1 on an error.
`fixtures-seal --held-out DIR --dev DEV --set SET.json --out SEAL.json --storage TEXT [--sealed-at ISO]` writes the seal once.
- Errors: F1 shape, id, file name. F2 identity (role, set, category, pillar, duplicate id). F3 counts against `expected`.
  F4 tasks, duration, aspect. F5 prompt length, forbidden term (whole word, any case), repeated prompt. F6 checklist.
  F7 reference (`reference` is an image, `reference_video` a video; hash and size checked for `repo:` files with `--repo-root`). F8 negatives, audio, nonce, why, rights.
  F9 seal (ids, root hash, storage with no link or account token; held-out files, hash and length). F10 plan counts.
- Gates (exit 0, `freezable: no`): H1 a draft record or manifest, H2 a `pending` reference, H3 no seal file,
  H4 sealed and `opened_at` null (the normal state before stage 3).
- The seal hashes each stored file's exact bytes, which must be the canonical form (sorted keys, 2-space indent, UTF-8, one
  final newline). `--held-out` is refused, and no file in that folder is read, unless the seal records the opening: `opened_at`
  (a time) and `opened_record` (where the stage 3 start is logged); both null before that. Output names fixture ids
  and rules only, never a prompt or checklist, so the caller stays blind to the held-out text. A seal is never overwritten.
- Does not: rights-clear a reference, judge whether a prompt is good, run a model, or approve freezing (the principal decides that).
  Hold-out is procedural: the same session directs the benchmark and the worker who wrote the text.

## Ratings
`eav/benchrate.py`, under `eav bench-plan`. Offline; needs only `ffmpeg` and `ffprobe`. Spec: design sections 5, 6, 8 and
`fixtures/rubric.json`. All order and naming use HMAC-SHA256 under a secret seed, never Python's `random`.
- `order-seed --out F [--repo-root R]` writes 32 random bytes as hex to a NEW file (never overwrites, refuses a path inside
  the repository) and prints only the seed's sha256. The seed and the key stay outside the repository.
- `order --seed-file F --ids a,b --stage S --out order.json` gives the presentation order and `first_left` per fixture.
  The seed never appears in the output.
- `anonymise --takes takes.json --seed-file F --order order.json --out-dir D --key-out K [--repo-root R]` checks every
  file's sha256 first, then writes review copies (video mp4 1280x720 24 fps, fitted and padded, never cropped, no audio,
  metadata stripped; a `.wav` when the source has sound; stills as PNG; audio as WAV), a 12-frame sheet and an 8-frame strip
  per video, and `D/packet.json` (no candidate name, path or hash). The key `K` maps review id to candidate and hashes.
  Originals are never changed. Durations are measured on the originals; width and height in the packet are the copy's.
- `ratings-check --packet --rubric --set --dir --ratings DIR` checks every sheet. Errors: R1 shape, R2 unknown id,
  R3 checklist keys, R4 defect keys, R5 score keys, R6 score values (always, reference, speech, character), R7 AI-blind on
  audio, R8 text over 200 characters, R9 blinding break without a note, R10 duplicate (arm, rater, take), R11 pair does not
  match the packet. Gate G1: a held-out id has no record in `--dir`, so its checklist keys are not checked.
  The packet itself is checked first, in both commands (exit 1): P1 shape, stage name, 64-hex seed hash; P2 a fixture id
  that is not in this set (a development id must be legal, a held-out id must be one the set expects); P3 a malformed
  or repeated review id, a fixture given twice, a pair that is not two different takes of its fixture; P4 development
  and held-out fixtures in one packet.
- `ratings-summary ... --key K [--json]` runs the checks, refuses on any error, then reports per arm, never pooled:
  one outcome per take by strict majority, acceptance derived from the rubric rule, per-candidate counts with a Wilson 90%
  interval and the words "not tested", and pair counts through `verdict`. Development fixtures print "development
  fixtures: not a finding" and never a verdict. Two arms are also compared without adding counts. No ranking is printed.
  Only take 1 counts; a rated re-roll is listed, not counted. The key must be the packet's own (B1: same stage, same
  seed hash, every review id with its fixture).
- A held-out packet is summarised only when it is bound to what it claims, with `--seal S --plan P --order O`; an id
  that starts with `HO-` proves nothing. Refusals (exit 1, no summary, no verdict word): B0 one of the three files not
  given; B2 the seal is invalid, records no opening (`opened_at`, `opened_record`) or does not list a fixture; B3 the
  plan has errors, is not `frozen`, or the packet's stage is not its confirmation stage; B4 the order file is for
  another stage, seed or fixture list; B5 a record in `--dir` is missing or its bytes are not the sealed record;
  B6 a pair is rated without a take sheet for both sides in the same arm. A bound summary prints the stage, the seal
  root and the recorded opening. The helpers `verdict`, `combine` and `wilson` stay usable on plain counts: that is
  arithmetic, not a finding.
- A synthetic dry run (test patterns, scripted sheets, no finding) is saved under `docs/media-studio/stack/fixtures/dry-run/`.
