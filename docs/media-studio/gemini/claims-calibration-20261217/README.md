# Claims-review path: one live calibration (2026-12-17)

**Fictional calibration, not fact verification.** The packet is the test suite's own synthetic fixture
(`tests/test_gemini_review.py::claims_packet`): an invented river and bridge, two invented evidence excerpts and one
source with no excerpt. Nothing here says anything about the real world, and no human, source or rights gate is
replaced by it. Purpose: the claims path of `eav gemini-review` had only ever run against a fake transport; this is
its first run against the provider, through the shared ledger, with `--no-retry`.

| Run | Settings | Outcome |
| --- | --- | --- |
| `result/` (`cal-claims-20261217-1`) | gemini-3.1-flash-lite, thinking medium, max output 1,024 | **failed**: the answer was cut off (`MAX_TOKENS`: 856 thinking tokens and 153 answer tokens against the 1,024 cap). Settled failed at its priced usage; nothing retried. |
| `result-2/` (`cal-claims-20261217-2`) | gemini-3.1-flash-lite, thinking medium, max output 8,192 (the shipped standard) | **ok**: all five expected outcomes; `gemini-review check` holds (self-hash, response, re-derived request and records, files and ledger agree). |

Expected and got (run 2): C1 supported (quote "flows south for 420 kilometres", found in F1); C2 unsupported (the
excerpt says 1932, the claim 1925); C3 unknown (the excerpt does not speak of it); C4 unknown, reason
`no_evidence_supplied`, never sent to the model; C5 supported (quote "after six years of construction", found in
F2). Every quote the model gave is in the excerpt it cites (the adapter refuses an answer whose quote is not).
Usage run 2: 915 input tokens (text), 643 output tokens including 351 of thinking; injection_suspected false.

What this shows and does not show:

- The claims path works end to end at the shipped standard settings: request, structured answer, quote check,
  pricing, ledger settle, self-checking result. One fixture of five easy claims is thin evidence of judgement: it
  shows the path, not that the model reads hard science well. A real factual review still needs opened primary
  sources and an independent reader; the model's answer is advisory.
- **A 1,024-token output cap is too small under medium thinking.** The economy profile uses that cap
  (`economy_max_output_tokens`), so a review routed to economy past the soft threshold would most likely end the
  same way. Fixed the same day: the economy cap is 4,096 (the output cap is a small part of a reservation). The economy
  route itself has never run against the provider; its first real use is to be read with that in mind.

Result hashes: run 1 `d08aaca335633c78f8b38df27b95e2791c88124e1ec07da6a7184c32929d18e2`; run 2 `900cec936061fde5a1c00f526d45aeba5f042b59df7ed0fa8d397315b6c22950`.
