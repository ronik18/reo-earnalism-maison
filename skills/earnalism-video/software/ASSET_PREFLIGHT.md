# Clear commercial inputs before use

Work in an immutable, private, single-writer snapshot. Use Python 3.9 or later.
Run this before commissioning, ingestion, generation, assembly, review handoff
and final delivery. Keep unrelated jobs moving. This checks supplied evidence
and file identity. It neither interprets terms nor approves a release.

## Controller procedure

1. Resolve the actual edit, render and distribution plan independently of the
   rights inventory. Include every input and dependency used by this operation,
   including script, sources, media, samples, voice, likeness, fonts, branding,
   tools, model/voice version, provider output terms, packaging and credits.
   Stage licensed copies inside the root. Pin external runtime configuration
   and compare against it in the launcher. Hold any unresolved external input.
   Never include secrets. Keep all evidence in a private subdirectory.
2. Write UTF-8 JSON. Use regular local files, exact relative paths separated by
   slashes, lowercase SHA-256 hex and final names only. No placeholders, temporary
   media, proxies or trial outputs. Proof must cover the available output rights
   independently of software access. Keep agreements, usage history and consent
   private. Independently verify authentic authority, attribution, expiry,
   revocations, allowed alterations, quotas, territories and platform limits.
3. Run the local check from the directory containing the module.

        python3 asset_preflight.py ROOT --inputs INPUTS --required SCOPE --reviewed APPROVED

   INPUTS is a nonempty file-to-digest object from the real plan. SCOPE has
   territories (list of two-letter uppercase territory codes or just WORLD),
   platforms (lowercase tokens) and through (inclusive UTC date YYYY-MM-DD or
   perpetual). APPROVED lists independently accepted origin and grant digests.
   Missing scope or missing reviewed evidence returns HOLD. Never generate the
   trusted list from unverified files. No exceptions or inherited approvals.
4. Only after success write rights-policy.json with schema eav.policy.v1,
   required (SCOPE), inputs (INPUTS), reviewed (APPROVED), stages (allowed
   operation names) and receipt_sha256 (the check result). The trusted launcher
   supplies EAV_RIGHTS_POLICY_SHA256 from its protected approval record in the
   individual worker environment. Do not take this pin from the submitted job.
   Always check the actual bytes and current authorization at point of use.
   Changing the scope, inventory, terms, evidence or bytes requires a fresh scan.
5. Use guard(root, stage, known=actual_inputs) and require a CLEAR result in
   custom workers. No result means unmanaged and grants no permission. Bind the
   receipt and policy digest alongside existing review and delivery records.
   Compare both again on reuse. Keep mutable control records out of the delivery
   payload. The release policy binds the final package in one direction.

## Nested operations and jobs

Use one policy covering the stages in this immutable snapshot. A nested
operation may have its own launcher pins. Add the uppercase stage name
with hyphens converted to underscores to the variable after an underscore.
For example, set EAV_RIGHTS_RESERVATION_SHA256_RENDER and
EAV_RIGHTS_RESERVATION_SHA256_ASSEMBLE for the two uses inside render.
The stage-specific value takes precedence over the generic value. Bind each
to the actual stage. A stage-specific policy pin must still match the
immutable rights-policy.json in that root. Use separate roots for separate
policies. Never take any of these values from an untrusted submission.

For a managed build, call colab_jobs.job_rights_request with the same kind,
record, resolved spec, rates and any chunk, replacement or redo as build_job.
Stage its exact private JSON bytes as one of the inputs alongside source.json
and the actual media, including sample kits, referenced files and reel art.
Run this read-only resolution per planned slice before reservation. Verify
the content, provider, voice and output rights. The worker recomputes the
request before building. Replace any open-ended sound search with previously
cleared effects via cue --fx. Include the sample kit manifest and audio for
local scores, and every chosen reference and masked source at freeze time.
Reconcile any deferred provider revision with the exact observed execution
and verify its permissions again before accepting a result.
Private player derivatives remain integrity-bound to the delivery manifest.
They cannot substitute for a cleared master or serve as production inputs.

## Data model

rights-preflight.json uses schema eav.rights.v1, the three SCOPE fields and an
assets array. Each asset has path, sha256, kind (see KINDS), basis, depends_on
(list of paths) and evidence (nonempty list of path and sha256 objects).
Proof documents bind files (path to digest) and, for derivatives, dependencies
(output path to an object mapping each direct source path to its digest).

- Original work uses basis original, schema eav.origin.v1, creator, method,
  original true and files. Use for documented original contributions only.
  The controller verifies provenance and pins this document before use.
  Clear any third-party components separately. Never classify a provided
  voice, sample or output as wholly original without substantiating that
  claim and clearing relevant provider terms. No irrelevant licence is needed.
- Licensed or public-domain inputs use basis licensed or public-domain, schema
  eav.grant.v1, matching basis, files, the applicable SCOPE fields, commercial
  true, approved true, documents (one or more path and sha256 objects) and
  limits (empty only when none apply). Each limit has obligation (attribution,
  usage, quota or distribution) and proof (a path and sha256 object).
  Usage and quota limits also require the same use_sha256 in the limit,
  SCOPE and manifest. This must identify an independent ledger reservation
  for exactly one production use. The launcher must enforce uniqueness and
  check that reservation before execution. After the existing ledger has
  reserved the use, pass reservation_binding(root, stage, policy_sha256,
  use_sha256) as EAV_RIGHTS_RESERVATION_SHA256 in that worker only. The
  digest prevents cross-root and cross-stage reuse. It cannot prove ledger
  state or substitute for the atomic reservation. Reconcile uncertain uses
  against that ledger before another launch.
  Unverified or unresolved terms are disqualifying.

## Recovery

For a failed input the controller can call propose_recovery(root, inputs,
failed, plan_sha256=trusted_pin, required=scope, reviewed=accepted_digests).
rights-replacements.json has schema eav.replacements.v1, the exact failed
path, sha256 and kind, optional (boolean) and equivalents (ordered asset rows
previously approved as interchangeable in this slot). The selection checks
remaining inputs and each candidate without changing files or authorizing use.
Only an optional item can be dropped. If the slot is required and no lawful
equivalent exists, hold it. Never fabricate evidence or add temporary media.

A REBUILD_REQUIRED result invalidates the named dependencies, affected
assemblies, reviews and deliveries. Preserve prior records. The single writer
must change the actual plan, rebuild affected outputs, rescan every revised
stage, and repeat required reviews against the exact new hashes. No approval
carries forward. A HOLD or any error stops that operation.

The controller can also run the same command with --recover FILE and
--plan-sha256 PIN from the trusted replacement list. Exit 3 gives a rebuild
decision. Exit 2 holds the operation. Neither can authorize an asset or a
release. Retain the reason, rejected hash, selected equivalent or removal,
the affected dependency list and both edit hashes in the private record.
When a blocked generator refuses a request, stop that generation route.
Do not rewrite or reroute the request to evade a block.

Reuse prior proof only for the same source bytes, permitted use, license
version, valid period and current verified authority. Consult the private
evidence store before commissioning. Reject unresolved inputs early. For
nonreplaceable items such as locked voice profiles, required credits or
cross-episode continuity commitments, keep the dependency explicit and hold
that slot until it clears. Keep working on independent portions. A software
license alone does not establish permission to use generated outputs.

## Integration boundary

New records default to managed work. Explicitly noncommercial fixtures and
unmarked older records remain compatible. Before commercial reuse always pin
the controller policy, including for legacy, standalone and custom routes.
Use the exact CLI command name as the stage, plus dispatch for worker launch.
Run standalone commands from the managed root. For managed work, auto-import
from a remote collection is held. Stage and clear a separate local import first. Video stages are generation,
transfer, preview, assemble, mix, render, render-frozen and release. Normal render also
requires assemble. An input directory must contain only the declared files.
The controller remains responsible for transitive input discovery, media
inspection, trustworthy pins, ledger synchronization and independent reviews.
Video runtime copies live under runtime/ in the managed root. Include
defaults.json and, as applicable, voice.json (model_id, model_revision and
speaker), intro/ (brand files) and frozen-reference.mp4 (the exact source for
stream copying). The controller must clear the real model, voice and output
terms and verify the provider at launch. Raw recordings and alignments stay
in raw/ and alignment/. Keep the evidence directory out of transfers.
Rebuild any generated notebooks before use. Keep both module copies identical.
