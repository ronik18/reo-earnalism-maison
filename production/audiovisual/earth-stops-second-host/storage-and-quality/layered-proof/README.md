# Earth shot 07 layered cloud motion proof

This WS-E experiment preserves the existing camera and stationary ground plate. It
separates cloud transport from approved surface rendering so one ground plate
can support many proof frames. The delivery is 1920 × 1080, 24 fps, BT.709. The
A, B and D comparisons use the same four seconds, audio and caption packets.
The previous C comparison is half a second. The cinematics and release stay on
owner hold.

## Reusable components

- `layered_transport.py` provides finite cloud-shell intersections, spherical
  coverage sampling, transmittance and radiance blending. The tested setup
  apportions one inferred map across disjoint cloud strata at 1.8–4.2 km and
  7–10.8 km. A pinned camera, solar direction and ground surface are inputs.
  Relative coverage comes from the existing rendered source. Altitudes are
  modelled, and the single-scattering approximation omits cloud
  microphysics, full multiple scattering and geographic weather truth.
- `perceptual_diagnostics.py` compares same-framed display RGB images and
  consecutive decoded frames. Supply a known-good reference patch, an
  unobstructed fixed feature and a representative moving patch. Use explicit
  flags for soft detail, weak contrast, highlight compression, anchor
  instability and irregular motion. Moving shadows, clouds or overlays can
  corrupt an anchor measurement. Local diagnostics always require human review.

Run the focused offline tests with Python and NumPy from this directory.

```sh
python -m unittest -q test_layered_transport test_perceptual_diagnostics
```

## Measured result

The four-second D proof used one fixed 2560 × 1440 ground plate. Computing it
took 141 seconds. The motion pass wrote 93 new frames in 239 seconds including
setup, and reused three pinned test frames. The median warm frame took 0.90
seconds. Incremental monetary cost was zero.

Chrome played 96 frames without drops at 390, 1100 and 1920 px on one host with
audio muted. An unobstructed desert patch registered zero integer-pixel shift
across all 95 adjacent frame pairs. The original region registered an apparent
5.1 px shift while cloud cover changed. This is retained as a diagnostic
warning. Image review at a matched scale showed more fine cloud structure
than the baseline. The isolated one-layer to two-layer gain was more modest.
Cloud highlights still flatten parts of the image.

Advance only after independent 1× playback and listening on the exact proof,
with physical phone, laptop, desktop and large-screen checks. Check legibility,
controlled temporal depth, unambiguous scientific disclosures and fixed-ground
continuity. The D proof covers the interior of shot 07. The 06→07 and 07→08 cuts
need separate review against the current mix and captions. Screen shots 05 and
13 first before transferring the approach; eleven related shots were screened
for reach, and none was reopened. Keep original-maker provenance and clearance
gates in force. Private media and execution paths remain outside Git.
