# FV-1 integration handoff

Base `2df655edbe12efdde6eacb091469dad5d2e5ef2c`. The WS-F contribution extends the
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

## Verification at handoff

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
