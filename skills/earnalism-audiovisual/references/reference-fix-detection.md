# Reference-fix inspection and preservation

WS-C delivery, based on d8895e17; ownership accepted in 71f4ed83.

`patchgate.inspect_patch(source, candidate, region)` measures a local edit without
changing it. It compares paired source/candidate pixels, flags new boundary
contrast, detail loss/blur and texture excess, and reports the mask core and
boundary sample counts. A changed patch returns `review`, including when there
are no flags. This is a review aid, never an automatic quality PASS or a reason
to waive a recorded defect. Tiny, edge-touching and empty selections have limited
or absent boundary/detail measurements. An unchanged region's `pass` means only
that those pixels did not change. The separate exact outside-mask detector still
runs and fails on any unauthorized channel change.

The initial signal thresholds (12 levels of excess seam contrast; detail ratios
below 0.35 or above 2.5 with minimum signal/sample counts) are synthetic negative
controls, **not calibrated production acceptance thresholds**. Legitimate object
removal can remove texture or create contrast, while a wrong face or a smoothly
painted patch can escape these signals. Inspect the entire image at native size
and in context. The earlier ring-only statistics remain advisory and unchanged;
their recorded false positives are not relabelled as successful detections.

The check line adds `fix_patch` to touch-ups and edits. A valid masked import
stores `patch_inside`, source and candidate hashes alongside its exact outside
check. Import check version 3 prevents an older report from supplying this new
evidence. Missing evidence remains unreviewed; it is not passed over. Crop
operations require composition/resampling review. Mask sidecars remain excluded
by the existing candidate selectors.

The touch-up outside check now compares the original decoded mode directly.
Previously its RGB conversion could erase an RGBA alpha-channel change. The
regression test demonstrates the former false pass and requires a failure.

Heal eligibility remains deliberately narrow: flat, evenly lit, low-texture
ground with sufficient surrounding pixels. It cannot reconstruct faces,
identity, anatomy, pose, spatial structure or textured surfaces. Use an approved
masked edit or a faithful revised composition when appropriate. Never heal a
frozen identity anchor or alter an accepted source in place.

Evidence and limits:

- Seven new synthetic tests cover unchanged and smoothly changed controls,
  visible seams, removed/excess texture, small/edge masks, missing reports and
  the actual touch-up mode-conversion path.
- Existing real CLI `import` and `exchange-collect` fixture tests now also assert
  inside-patch evidence and source hashes. Their deliberate outside leaks still
  create one structured defect-ledger row. These are local synthetic production
  paths, not real generated media acceptance.
- Existing eligibility, sidecar, taxonomy, mask, stale-report and freeze tests
  are reused. Previously verified GPU placement, resume and memory-release
  receipts are unchanged; no GPU proof was repeated.
- Real accepted/rejected production patch bytes are pending private handover.
  Production calibration and audience visual acceptance remain VALIDATION
  PENDING. This change does not close that requirement.
- The pre-existing legacy notebook golden-hash mismatch reproduces identically
  on the unmodified d8895e17 source. Do not rewrite its expected hashes to hide it.
  Full-suite acceptance also needs the supported FFmpeg runtime and complete
  tracked fixtures; the Mac currently has FFmpeg 9, which removed `-vsync`.

Claude reviews and integrates the canonical code and mirror. This package changes
no frozen reference, image, provider policy, ledger, CLI or shared Studio state.
