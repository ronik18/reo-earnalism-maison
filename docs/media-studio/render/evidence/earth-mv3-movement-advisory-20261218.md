# Advisory review: R04 "movement" on MV-3 frames 1 to 216 (Earth flagship)

Independent reviewer; did not make the footage. Advisory convergence check only: it accepts nothing, it is not the
contract's movement record (that is made on finished shots 37, 59, 61, 64), and the frames are provisional
(bytes verified, host admission open). Date 18 December 2026.

## Material and method

- Frames 1 to 216 of MV-3 (2560 x 1440, 8-bit RGB PNG) read from the four second-host batch tars, in memory; all four
  manifests carry the same spec hash (5fb3c6d4...). No frame was written to disk.
- One delivery-size preview: 1920 x 1080, 24 fps, Lanczos downscale, H.264 intra-only (GOP 1), CRF 4, 4:4:4,
  216 frames, sha256 e2d80f26184014c178dd8408b68ad82bb9e8c829f9ac0898c4b94fe197ba0226 (scratch only, not delivered).
- Tools in `tools/`: `measure.py` (one streaming pass: preview, disc extent, limb radius at 180 angles, disc mean and
  colour ratios, frame-to-frame difference, duplicates, 81 patches of 128 px with sub-pixel phase correlation and
  motion-compensated 2-frame and 3-frame residuals), `analyse.py`, `tiles.py` (dense 64 px tiles on four triplets:
  29-31, 107-109, 156-158, 199-201, plus native crops), `crop3.py` (native crops and amplified differences),
  `periodic.py` (search for periodic pulsing or speed wobble). All run single-threaded at nice 19, one at a time.
- Limits: I cannot watch in real time. Everything below is measured or seen on stepped stills and crops; the
  judgements listed at the end still need a person watching at 24 fps on a real display.

## What the viewer sees (frames 1 to 216)

- **Camera: locked; there is no camera move.** Disc top row 53, bottom row 1387 and lit right edge column 1948 are
  identical in all 216 frames; mean lit-limb radius 661.57 px at frame 1 and 661.62 px at frame 216, largest
  frame-to-frame change 0.04 px. The whole-frame difference rising smoothly from 2.97 to 3.10 levels is content, not
  camera: brighter, more structured cloud and coast enter from the west limb as the globe turns. Its largest
  frame-to-frame step is 0.002 level, so there is no jerk. (The reverse push of shot 64 is an edit move on later frames
  and is not judged here.)
- **Spin.** Ground and clouds move west to east as one body. Centre patch 3.11 to 3.16 px a frame at native size
  (about 2.35 at 1920); fastest patch 3.55 px (2.67 at 1920). Frame-median speed relative to each patch's own median
  0.996 to 1.004 over all frames: uniform, no stutter, no wobble (no periodic component found other than the slow
  content trend). The spin is at full rate from frame 1 (no ease-in); fine for a cut-in.
- **Clouds relative to the surface.** The cloud shell turns rigidly with the ground: a single translation explains
  each mixed cloud/land patch to a 3-frame residual of about 0.3 level, so there is no own drift, no sliding and no
  evolution. The weather is frozen for the whole span. This follows the plan ("cloud layer turns with the ground").
- **Parallax and shadows.** The shell sits about 10 km up, under 1 px at this scale; parallax and cloud-shadow offset
  are sub-pixel and not visible. Nothing to see, so nothing wrong, but they cannot count as evidence of layer
  separation in motion either.
- **Terminator and limb.** Features enter from the dark west limb through a soft terminator, fading in without a line,
  a pop or a step. The lit east limb is steady: frame-to-frame radius change median 0.016 px, 99th percentile 0.61 px,
  largest 2.26 px (frame 77, upper left, where the lit limb meets the terminator and my edge finder depends on
  content). Native diff crops at the limb are flat: no crawl. Background outside the disc constant (max 18).
- **Batch joins.** Frame-difference at 54/55, 108/109, 162/163 equals its neighbours to 0.001 level: seamless.

## Temporal defects at full size

| Check | Measurement | Result |
| --- | --- | --- |
| Path-trace noise after motion compensation | 3-frame residual sigma, median 0.31 level of 255 (flattest 15 per cent of patches 0.27, most textured 0.40; centre 0.27, rim 0.35); dense tiles median 0.30 to 0.34, 99th percentile 1.04 to 1.23. These include interpolation error, so they are upper bounds | none visible |
| Shimmer or boiling in cloud texture | worst tiles sit at 0.85 to 0.93 of the radius (foreshortening defeats the local translation model); their native diffs show structured motion edges, no speckle | none found |
| Pulsing of texture sharpness | no short-period modulation of the residual or speed (strongest component is the 107-frame content trend) | none found |
| Strobing | 2.4 to 2.7 px a frame at 1920 (about 56 to 64 px a second), no motion blur needed at that speed | none expected; confirm on a display |
| Brightness pumping or colour drift | disc mean largest step 0.074 level, second difference 0.005; R/G and B/G steps at most 0.0003 | none |
| Repeated or dropped frames | no identical pair (smallest per-pair maximum difference 151 levels); speed uniform | none |
| Moving banding | none seen in the dark-limb gradient on stepped crops; not measured numerically | not found, see limits |

### Findings

- **No High.**
- **M1 (Medium, design risk, not a frame defect), all frames 1 to 216, whole disc.** Frozen weather: the cloud field
  neither advects nor evolves. With the on-screen label of about 1,400 times real speed, frames 1 to 216 stand for
  about 3.6 hours, over which real cloud fields visibly move and change; a sharp viewer may read the clouds as painted
  on a turning ball. The movement is perfectly consistent, which the reference attribute asks for, but whether it
  meets the reference's movement cannot be decided here (see verdict). Spec-conformant; recorded as the main risk to
  the movement attribute.
- **L1 (Low, movement-neutral, belongs to the still attributes).** The cloud source is coarse (about 2 px per texel at
  the disc centre at native size): cloud blobs look soft and slightly blocky in native crops (west ocean near the
  terminator, frames 76 to 78). In motion it slides cleanly with no shimmer; noted for the still-attribute reviewer.
- **Out of scope, for the still-attribute reviewer:** a saturated green inland water body in the north-east of the disc
  (around x 1740, y 300 at native, frames near 156).

## Verdict for "movement", frames 1 to 216 (advisory)

**INSUFFICIENT EVIDENCE.** Reasons: (1) the R04 reference available to me is a still and shows no movement; its source
animation is not reachable offline, so there is nothing to compare the movement against; (2) half of the clip and
none of the finished shots (37, 59, 61, 64, with their crops, overlays and encode) exist; (3) no real-time viewing.
On its own terms the footage shows no temporal defect that would make movement BELOW: a locked camera, a uniform
rigid spin, clean limb and terminator, sub-level noise, seamless joins. The one open question is M1.

## Advice for frames 217 to 430

Nothing should change: same spec, seed, sampling, maps and spin, so that shots 61 and 64, which cross frame 216, carry
no seam. Nothing found forces re-rendering frames 1 to 216. If it is decided that the clouds must drift or evolve
(M1), that is a whole-clip change (1 to 430), never a change to the second half alone.

## Not judged, still to do

- Real-time viewing at 24 fps on a phone and a large display (strobing, perceived judder, whether the frozen clouds
  read as painted).
- Frames 217 to 430 and the closing hold; the finished shots with their crops, the reverse push of shot 64, overlays
  and the delivery encode.
- Comparison with the reference's own movement (needs its moving source).
- Moving banding measured numerically in the dark-limb gradient after the delivery encode.
