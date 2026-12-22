### Earlier review copies without stream fingerprints

After verified intake, run the existing private worker under its existing lock with
the normal register, exchange, helper digest and actual run ID. Use
`--bind-reviewed REQUEST_ID --media EXACT_REVIEW_COPY` separately from `--advance`
and submission. Verify the private owner, direct parent and transport journal first.
Use the exact bytes received by the reviewer, including the original subtitle track.
Only supply a reviewed file already available under the storage policy.

The worker verifies the exchange chain, file hash before and after probing, picture
and sound packets and decoded selectable captions. It adds only a missing fingerprint.
An imported historical critique without a Mac request can protect against a repeat
but cannot select an active baseline. The original film, a new proxy or Drive metadata
cannot stand in for the reviewed copy. Missing copies keep staging on hold.
Binding never dispatches a request, changes a finding or authorizes release.

### Review 7946270301, item 3, admission of one private proof

Run `loop.py dispatch --action build --payload FILE --root TITLE` for an
unsigned request. Use a separate, private workspace per project. Never place
the request, raw payload or reviewer records in a public tree. The request
binds the exact job, title, project, source state and historical freezes.

A trusted integration owner must independently verify the issuer, known
history and exact scope of a PRIVATE_PROOF decision before pinning the
reviewer and proof digest in the trusted distribution. The installed set is
empty. A local proof pin cannot grant access. FIRST_JOB requires an untouched
record. PRE_FV1 requires the verified cutoff and one named open job. Neither
route is available after FV-1 history begins. Import via the dispatch command
with the existing authority and proof-pin flags. The builder consumes the
attempt before planning, including a failure. Keep consumed markers across
restarts. Never reinstall them from an older snapshot. This gate grants no
staging, launch, expansion, cost reservation, acceptance or publication rights.
Existing quota and approval controls still apply. Shared deployment, cross-host
state, historical verification and an independent retest remain outstanding.

### Follow-up to review 7946270301, item 5

In a private, isolated single-title workspace, use
`loop.py evidence --root TITLE --packet BATCH --proof-pin DIGEST`.
The independent integration owner supplies the authenticated digest separately.
The operator must validate its origin. The digest alone cannot identify the signer.
Batch schema `eav.fv1-evidence-batch/1` binds title_id, task_id, by, register_sha256,
contract_sha256 and ordered records. Each record supplies kind, record, finding and next.
LINEAGE uses a null finding and must precede the first use of the new cut.
The writer verifies originals, attachment digests, direct edits and returned decisions,
then advances the private register atomically. It cannot produce a relay receipt.

`loop.py dispatch --action build --payload FILE` returns the unsigned digest and
destination. Add `--root TITLE --authority FILE --proof-pin DIGEST` only to import
an already authorized, independently verified decision. Execution rechecks it and
consumes the single attempt at dispatch. Import cannot generate or approve work.
Initial admission, trusted identity, the private relay, staged entry recheck and
the shared rules rebase require independent resolution. Keep production held.

### Second review follow-up · PR 136 comment 7946270301

FIX FIRST. Keep integration and dispatch held. Retest the following changes independently.

- 1. The patch includes synthetic job fixtures without exempting production.
- 4. Bind the actual selected media bytes across hosts.
- 6. Bound corrections to one exact shot, scene, item and candidate. Exclusive consumption is local only. No permission for cross-host dispatch.
- 7. Resolve child roots to the parent title.
- 8. Hold free prose without verbatim numbered independent evidence.
- 9–11. Reject reserved actor aliases and forks and protect private evidence.
- 5 remains partial. Digest and count checks do not confer signing authority. Complete lifecycle writers remain outstanding.
- 2, 3, 12, 13 remain open. Resolve the private relay, named dated independent grants and Colab entry-time validation. Wait for rule 14 and owner hashes before replaying on rule 15.

Local synthetic results (overlapping runs) {"critical1": "161 passed, 14 deselected in 2.49s", "corrections2": "43 passed, 132 deselected in 1.03s", "loopback": "6 passed in 4.12s", "matrix": "407 passed, 6 deselected, 121 subtests passed in 107.79s (0:01:47)"}

# FV-1 integration handoff

Reviewed against `2bee65622bc18c4371babc785178d48306f04d6b`. The WS-F contribution extends the
[existing release workflow](../../../../skills/earnalism-audiovisual/references/release-compliance.md#fv-1).
The [exchange claim](https://github.com/ronik18/reo-earnalism-maison/pull/136#issuecomment-7885235811)
reserves shared integration and mirroring to Claude. The branch alone does not activate the central release hook.

### Existing worker entry point

Run `loop.py --register PRIVATE_ACTIVE_JSON --exchange VERIFIED_PRIVATE_ROOT --helper-sha PIN --run ACTUAL_RUN_ID --advance`
only inside the existing authenticated worker and lock, after the owner-only Drive refresh. Keep all arguments
and records local. Verify the helper and registry pins and task binding first. Read the two queues, act on an
eligible P0, and persist the next action with compare-and-swap. The working snapshot and source archive remain
private. Earlier reviews, including unfavourable or incomplete ones, are mandatory inputs.

For an admitted material change use the current relay to upload privately and verify ownership, bytes and
receipt. Record these checks with the full technical, motion, timing, soundtrack and caption comparison,
exact predecessor, authority and passed repair IDs. Use `loop.av_pin` on both actual files. Pass the worker's
verified preflight pin via `--proof-pin`, with `--media` and `--admission`. The relay alone sends the staged
request or ACK and verifies delivery. An uncertain delivery, unknown fingerprint, older helper with an
unsupported title, stale response or missing receipt requires targeted reconciliation. Never retry blindly.
No new task, listener, scheduled process, paid service or second budget is needed. Only a matched receipt
advances submitted status. Bind the receipt to the case proof before final review. Reconcile new observations
before retesting, and keep blocked items and all earlier observations visible.

## FV1R review response, 22 December

The first WS-F delivery ending at `de80c6dc` already reached the shared branch. Bring in this
follow-up commit before checking the replacement patch. Do not apply the earlier patch first.
The integration owner reviews, mirrors and tests the result. The private worker must keep manual
holds until the integrated gates and a real full cycle have been independently verified.

| Finding | Change and adversarial evidence in `software/tests/test_packaging.py` |
|---|---|
| FV1R-01 | Check the actual proof, contract, action and authority before committing resources. A bounded correction has one attempt, named open findings and no expansion. Tests reject unbound requests and check for no output or reservation. |
| FV1R-02 | Retest a carried fix on each new cut. The two-cut test rejects stale or missing independent verification. |
| FV1R-03 | Validate parent edges and allow a later first repair or independently evidenced NO_DEFECT. Test bad ancestry and forged dispositions. |
| FV1R-04 | Archive the register before replacement. Validate predecessor chain, preserved findings, local source order and counts. Test deletion, edits, detached ancestors and stale saves. |
| FV1R-05 | Derive the four owner classes on each revision and reject contradictory summaries. |
| FV1R-06 | Normalize reviewer identities including invisible characters and confusables. Test aliases across roles. |
| FV1R-07 | Bind provenance to actual source bytes and require coverage and limitations on staging and final subjects. Reject substituted or incomplete evidence. |
| FV1R-08 | Retry needs a different diagnosis and written method change. Digest rotation fails. |
| FV1R-09 | Ignore each private proof tree. Test the ignore rule in a disposable Git project. |
| FV1R-10 | Keep the skill at 254 lines and cover manual promotion export with the current rules. Check the pilot link and real export tests. |
| FV1R-11 | Read baseline and reference evidence and reject unrelated bytes under the pinned names. |
| FV1R-12 | Advance release rules 12 to 13 and update explicit origin fixtures. Verify the new version. |
| FV1R-13 | Add only a stable handoff pointer and hold to the shared checkpoint. Test for stale cut detail. |

The 14-file `integration.patch` and separate `promo-fps.patch` replay with `git apply --check`
and reproduce all intended bytes. The latter puts fps normalization after timestamp normalization
for the translated trailer fixture with FFmpeg 7.1. Test it separately. Recreate the mirror from
the resulting skill. Keep the rules-12 recheck and any later rules changes in the integration
owner's queue. Renumber and retest if that owner has already advanced the rules.

Focused Python 3.11 run on the integrated review copy with both changes and a refreshed mirror:
185 tests and 9 subtests passed. Includes packaging, manual promo and social, skill length,
mirror, the translated promo render, caption retiming, release integration and title literals.
The broader exploratory run had nine failures. The failing cases passed on targeted reruns with
the recovered fixtures, correct rules version and promo filter fix. This is local evidence only.

## Independent integration

1. Review the WS-F change and `integration.patch` together. From repository root on the integration owner's
   review branch run `git apply --check production/audiovisual/compliance/fv1/integration.patch`. Apply with
   `git apply production/audiovisual/compliance/fv1/integration.patch` only under integration ownership.
   Inspect the pending checkpoint addition against live state, especially if the branch has advanced. Keep
   newer records. Do not replace the shared file. Refresh the existing mirror through the integration lane.
2. The patch binds each package to the existing `prove.verdict` gate before recording a decision. Both the
   verifier and the manual route require current destination evidence. It also updates the single skill
   entry point, the checkpoint and synthetic release fixtures. Do not deploy the manual guard separately.
3. Recheck the real decision, wrong-destination, stale receipt, producer, muted, first-view and title-specific
   tests. Verify that removing one FV-1 observation blocks the exact package and that changing a hashed
   review invalidates a prior decision. No positive fixture may authorize real release.

## Operator use

`python3 player.py --help` generates a local, hash-pinned player with no network submission. Give the
viewer a neutral title. A trusted operator selects the pinned MP4 before handing over the screen.
The default scope is an excerpt. The operator must verify a complete final export before using
`--full-export`. This adapter supports constant-rate MP4 with a sound track and embedded captions.
It does not qualify variable-rate delivery, alternate tracks, perceptual quality or reviewer identity.

For post-view excerpt triage run `python3.11 review.py --help` from this directory. Its private JSON input
specifies the contract path and frozen digest, media path and hash, revision, presentation, timing, evidence
pins, timed findings and next action. Each packet remains HELD. An identical input reuses the existing output.
For final review use `eav.packaging.fv1_review_form` after obtaining a fresh response and record only actual
observations. The target and six package roles come from the existing publication contract. A change
of approved export, contract, profile, target, payload or role hash requires a new binding. If assessment
cannot be completed, keep the hold and advance a different eligible issue.

## Earlier verification at handoff

* Both frozen title digests matched. The board contains 19 distinct images. All 19 IDs and source links
  matched the existing six profiles. No board image, private response, grant or source media is included.
* WS-F branch tests passed for packaging, social and real decision binding. On the isolated integrated
  copy, 297 tests and 33 subtests passed. The only skip passed separately with the actual Thakurda v1
  contract restored to that copy. Coverage included PROVE, freeze, section inheritance, reference comparison,
  critique loop, social, packaging, release integration, the real Earth record smoke, Instagram disclosure
  and the offline publication transport. Python 3.11 and the existing FFmpeg 8.1.1 were used. The legacy
  film fixture still uses an option removed from the host's FFmpeg 9.
* The isolated review identified producer aliases, contradictory frame totals and shared destination keys.
  The revision tests these cases. Independent integration review remains required.
* `checkpoint.json` records the actual private playback test and open observations, never an acceptance.
  The muted browser trial verified event coverage only. It did not establish device audio or human attention.
  Session timing and browser callbacks cannot prove perceptual smoothness.
