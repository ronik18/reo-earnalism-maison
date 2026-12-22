# Production efficiency checks

Follow [the routing rule](model-routing.md) and the [model independence specification](../../../docs/media-studio/stack/model-independence-spec.md). This helper is offline. Integration owns the calling worker, qualification records and CLI. Only the worker can assign an available route. This module cannot start a worker, change a model, spend credits, accept media or authorize release.

From the skill's `software` directory run `python3.11 -B -m eav.efficiency < request.json`. Keep requests and receipts in the private job directory. The JSON entry point accepts at most 1 MiB. Invalid requests return HOLD and exit 2.

## Reuse a deterministic result

Send `action=plan`, an array `jobs` of at most 128 packet arguments, optional `busy` packet hashes from the current owner's locks and an optional `cache` map from the trusted receipt index. For each job supply `title`, `profile`, `stage`, `task`, `maker` and `inputs`. Use logical roles mapped to SHA-256 digests of the actual verified bytes. Include source, contract, procedure and **every** dependency that could change the result, including the bound job specification and settings. Keep the immutable input manifest with the production record. Provide the applicable language and up to six validated default lesson IDs from the existing intelligence ledger. No private URLs or raw prompts belong in a packet.

Use the returned packet digest as the key for a successful script receipt with fields `packet`, `path`, `sha256` and `result=passed`. The CLI accepts local files beneath its working directory. REUSE requires a matching digest of the actual result file. Changed dependencies invalidate reuse. DEFER means the packet is already assigned or appeared earlier in this batch. SCRIPT is a proposed local operation. Recheck live locks and limits before starting it. The index never reuses a creative acceptance.

## Evaluate eligibility in the calling worker

The CLI has no trust input. Model tasks hold there. In Python, supply `select` with independently verified route hashes and current per-route runtime observations from outside the task. Pass failure history and disagreements when present. Revalidate the evidence against current authority at every selection. Without a trusted verifier, leave these arguments empty. Compare observed model, effort, worker, capabilities, accessed media and the output digest with the recommendation via `result_matches`. Reject a mismatch and preserve its evidence. The integration owner must still verify role separation, actual viewing and listening, all required human checks and the original gates.

## Compare results and measure yield

Use `action=screen` separately per task, profile, language and procedure. Keep expected findings sealed until responses are fixed. Supply `reference` and `observed` keyed by the same blind case IDs, each bound to the same input digest. Compare `required` defect codes against `detected` occurrences and an explicit `hard_failure` flag. A miss disqualifies the result. A clean development replay cannot qualify a model. Preserve unseen controls for independent paired testing.

Use `action=meter` with one title's complete `events` history. Supply one unique attempt ID per completed attempt, numbered from one within each shot. Use one consistent ledger unit, a source ledger digest and only observable counts. Totals include failed work. Only the latest independently accepted revision contributes duration and shot count. Reopened shots lose that credit. Missing usage remains null. Summed attempt times can overlap and do not measure wall-clock delivery. Compare resource units per accepted minute only for equivalent tasks and quality standards. Keep billing and reservations in the existing authority.

The examples and negative controls in `software/tests/test_efficiency.py` are fixtures. They confer no production authority.
