# Independent motion review: moving Earth clips MV-1, MV-2, MV-3 (timing v4)

Reviewer: independent of the maker. Date: 18 December 2026. Material: the lossless proof PNGs (480 x 270, 24 fps) behind
the proof videos (MV-1 all 370 frames, MV-2 all 238, MV-3 frames 1-100 and 216-333), the full-size MV-1 frames 1-28
(1920 x 1080; the queue had reached frame 37 by the end of the review), the timing-v4 scene files, plan v4, timing-v4,
contract v2 rows R-D1, R-D4, R-D5, R-ref-R01, R-ref-R04. No render was started, nothing in the render folder was touched.

Method (own implementation, not the maker's measure script): every pixel of the disc is lifted onto the unit sphere from
the scene file's camera, rotated about the scene file's spin axis by a trial angle, reprojected and compared with the
other frame (bilinear, least squares, parabolic refinement). Masks: clear land (saturated, cloud dilated away) and cloud
(bright, grey). Lags of 1, 12 and a fixed reference frame. Plus per-frame disc geometry, disc and limb-ring means,
colour ratios, background pixels, consecutive-frame identity, motion-compensated residuals on the full-size frames, run
lengths of identical colour (banding), and eye inspection at 1x, 2x and 4x.

## Headline

No High defect. Nothing found in the frames rendered so far forces a re-render or a stop of the queue. Two decisions
should be taken before MV-2 starts in the queue (items M1, M2), because each would otherwise cost a re-render later.

## Claims tested

| claim | measure | result |
|---|---|---|
| spin west to east, about 6 deg/s | MV-1 cloud layer, 12-frame lag, 46 windows before the stop: 2.994 to 3.004 deg (model 3.000); full-size frames 1-28, lag 1: 0.2505 to 0.2507 deg/frame (model 0.2500); MV-3 cloud 2.999 to 3.007 per 12 frames; sign positive about the north axis, features move left to right, new ground enters at the west (left) limb | TRUE |
| ground and clouds turn together before the stop (MV-1) and in MV-3 | clear-land mask 2.93 to 3.00 per 12 frames (MV-1), 2.96 to 2.99 (MV-3); the 1 to 2 per cent shortfall is a known bias of the land mask (fixed terminator shading inside the mask, low texture), not a rate difference: at full size the 0.25-0.85 cos-view bands give 2.999 to 3.002 | TRUE |
| ground brakes from 'stops' (11.76 s) to rest at 11.96 s | angle of each frame to frame 310, land only: frame 283 (11.750 s) 0.680 (model 0.660); 284: 0.434 (0.425); 285: 0.252 (0.241); 286: 0.114 (0.108); 287: 0.047 (0.028); 288: 0.011 (0.000); 289 onward within +-0.04 deg of rest through frame 370 (noise floor of the land mask at 480 px is about +-0.04) | TRUE. First frame at rest: 289 (t = 12.000 s), inside the word 'stops' (11.76-12.16), before 'dead' (12.24) |
| cloud layer keeps moving after the stop | MV-1 cloud, 12-frame lag from frame 289 to 355: 2.994 to 3.001 deg; consecutive frames 0.2501 median, sd 0.0026, min 0.2417 (frame 331), max 0.2553 (frame 88) | TRUE, no change of rate at the stop |
| no jumps | consecutive-frame rotation residual (land) max 0.064 deg (MV-1, frame 227), 0.018 (MV-2), 0.019 (MV-3), all at the noise floor; no two consecutive frames identical (smallest per-pair maximum difference 41, 69, 46 levels of 255 for MV-1, -2, -3); whole-frame mean difference steady (MV-1 1.08 to 1.19, MV-2 2.93 to 3.18, MV-3 1.21 to 1.38 levels) | TRUE: no jump, stutter, repeated or dropped frame |
| no stars | background more than 8 px outside the disc: zero pixels above 0.02 in every proof frame; full-size frames 1-28: maximum level 0 | TRUE |
| limb steady | disc top and bottom rows constant in every frame (MV-1 10/259, MV-2 0/235, MV-3 9/260); lit-limb right column constant (364, 466, 365); left extent varies only on MV-1 (147-153, the terminator limb as content changes) and MV-3 (118-119); limb-ring mean step at most 0.089 level per frame | TRUE |
| no brightness pumping or colour drift | disc mean: largest frame-to-frame step 0.096 (MV-1), 0.092 (MV-2), 0.106 (MV-3) levels; second difference at most 0.064; B/G and R/G ratio steps at most 0.0009; the slow trends follow the content (MV-1 disc mean 71 to 58 and bluer as the Sahara leaves and the Atlantic enters) | TRUE |

The maker's own `meas-mv-1.json` shows a land rate drifting from 0.234 to about 0.30 deg/frame in frames 150-270. This
review does not reproduce it: with 12-frame lags and full-size frames the rate is constant to 0.2 per cent. It is an
artefact of the maker's lag-1 land estimate on low-texture ocean, not a property of the clip; the maker's measure file
should not be cited as evidence of the rate.

## Stop: physics and cinema

- 0.2 s on screen is about 4.8 min of real time at the stated 1,436x time-lapse; for a hypothetical 'stops dead' that is
  effectively instant, and the five-frame linear ramp (frames 284-288) reads as a hard stop rather than as a dropped or
  frozen frame. At 1920 x 1080 the disc centre moves 3.07 px a frame (74 px/s) before the stop, which is plainly visible,
  so the stop is legible. Right for the line.
- Clouds: the shell moves as a rigid layer at the old spin rate, so morphology never changes (motion-compensated
  cloud residual at the noise floor). That is exactly 'the air keeps the ground's old motion' at the first instant, and
  the plan labels it an illustration, not a model. It reads as a layer sliding over the ground, which is what the
  narration says; it does not read as weather. Acceptable under the label; nothing to fix.

## Full-size frames (MV-1 1-28)

- Rotation 0.2505-0.2507 deg/frame on clouds, no jitter between frames.
- Noise: motion-compensated luminance residual over the disc, median 0.42-0.44 levels, 99th percentile 3.8-3.9 levels
  (interpolation at edges and the terminator ramp, which is fixed in screen while the surface moves); dark night-side
  patch median 0.21-0.33. No boiling grain in flat ocean or the dark limb.
- Texture swim at the limb: rotation measured in bands of view angle (cos 0.85-1, 0.5-0.85, 0.25-0.5) agrees with the
  model to 0.15 per cent; the outermost band (cos 0.12-0.25) is unconstrained (flat cost, atmosphere-dominated), so no
  swim is evidenced and none is visible at 2x.
- Banding: 8-bit steps in the dark ocean of the terminator ramp are visible only under an 8x stretch; the longest run of
  one colour is 25 px (frame 1) and 18 px (frame 28), against 292 px for the PL-6 banding that was fixed with a dither.
  The air glow at the lit limb shows no steps at 4x. See L1.
- Consistency with the proof: full frame box-reduced to 480 x 270 against the proof frame: mean difference -1.5/-1.2/-1.0
  levels (R/G/B, full slightly darker), mean absolute 4.2, same geometry and content. Consistent.
- At 2x the picture is soft but clean: cloud texels (about 20 km) are larger than the pixels near the centre, so clouds
  read slightly blocky-soft at 2x; no aliasing, no crawl. Holds at 1x.
- Cloud-shadow crawl could not be judged: shadows are not resolvable at 480 px, and in the 28 full-size frames the
  ground and the clouds move together, so shadows cannot crawl relative to the clouds there. See 'Still to judge'.

## Plan shots against the clips (timing v4)

| shot | clip frames used | handle | motion on screen | R-D1 | note |
|---|---|---|---|---|---|
| 01 | MV-1 1-251 | none needed at the head (film start) | globe turns | pass | push 1.044 in the edit, see L2 |
| 02 | MV-1 252-358 | 12-frame tail (359-370) | turn, stop at frame 289, clouds continue | pass | |
| 05 | MV-2 1-103 | 135 frames spare | cloud drift + planned push | pass | crop size undefined, see M1 |
| 07 | MV-2 1-226 | 12-frame tail | cloud drift (locked camera) | pass | |
| 13 | MV-2 39-180 | ample | cloud drift + push | pass | crop size undefined, see M1 |
| 59 | MV-3 1-69 | none needed | globe turns | pass | |
| 37 | MV-3 70-209 | ample | globe turns | pass | 2560 render gives up to 1.33x of crop |
| 61 | MV-3 70-222 | ample | globe turns | pass | |
| 64 | MV-3 223-418 | 12-frame tail | globe turns + reverse push from 1.08 | pass | 1.08 of 2560 = 2370 px wide, downscaled: sharp |

No interval is static for longer than 6 s in any of these shots; the closing hold of shot 64 keeps the turn.

## Findings

High: none.

- **M1 (Medium, decide before MV-2 starts in the queue). MV-2 crop resolution.** Shots 05 ('crop of the lower third,
  push toward the equator') and 13 ('cropped on the upper part') take crops of MV-2, which is queued at 1920 x 1080 only.
  The plan does not state the crop factor. Any crop above about 1.1x upsamples a 1920 render (a literal lower-third crop
  would be 3x). Either fix the crop factors at 1.1x or less, or render MV-2 at 2560 x 1440 like MV-3. Changing this after
  MV-2 is rendered costs a full re-render (about 5 h by the README's estimate).
- **M2 (Medium, framing record, no frame defect). MV-2 horizon.** The curved limb crosses the bottom of the frame, with
  the planet running off the top; the plan's 'horizon crosses the upper fifth' does not hold (the README records the
  conflict and keeps the equator in the lower third). Shot 05's 'lower third' crop therefore contains the limb and black
  space: check its planet fill against R-D4's one-third rule once the crop factor is fixed (M1).
- **L1 (Low). Dark-sea quantisation.** One-level steps in the terminator ramp (runs up to 25 px, levels 6-34). Not
  visible at normal playback on the proof or the full frames; they will be static in screen (the terminator does not
  move), so they cannot crawl. The PL-6 ordered dither (`dither_8bit`) is not on for the clips and the linear EXRs are
  deleted after each frame, so it cannot be added later without re-rendering; a deband or light grain in the edit is the
  remedy if delivery encoding makes them show. Not a reason to stop the queue.
- **L2 (Low). MV-1 push-in.** 1.044 in the edit from a 1920 x 1080 render upsamples by 4.4 per cent (effective 1839 px
  wide); with the render's own 0.6 px lens blur the loss is minor. The disc measures 92.6 per cent of the height with the
  air rim at the start (model 91.5), so about 96.7 per cent at the end of the push, about 18 px of margin at 1080: the
  top-margin title and question bar will sit on the planet. Resolution is adequate; the overlay estimate (8 per cent)
  should be re-checked on the master.
- **L3 (Low, edit). PL-2 frame.** PL-2 is 'frame 355 of MV-1' from the earlier count; under timing v4 shot 02 ends on
  clip frame 358. Taking frame 355 for shot 03 steps the cloud layer back 0.75 deg at the cut. Take frame 358 (no render
  needed). Note also that the clouds freeze at the 02 to 03 cut by design (the plate is still).
- **L4 (Low, record).** Do not cite the maker's lag-1 land rates in `meas-mv-1.json` (drift to 0.30 deg/frame) as
  evidence; the clip's rate is constant (see above).

## Verdicts

- **MV-1: FIT** on the proof and on full-size frames 1-28 (L2, L3 are edit notes; L1 is cosmetic and below visibility).
- **MV-2: FIT AFTER FIXES**: the frames are clean (cloud drift 6.00 deg/s, ground still to 0.005 deg per frame, no
  jumps), but M1 must be settled before its full render starts, and M2's fill checked once the crop is set.
- **MV-3: FIT** for the proofed ranges (frames 1-100, 216-333); not judged for 101-215 and 334-430.

## Could not judge; look at when the full clips exist

- MV-3 frames 101-215 and 334-430 (unproofed), which carry most of shots 37 and 61 and the end of shot 64 and its
  closing hold; MV-3 at 2560 x 1440 has no full-size frame yet (noise, banding, limb at 2x).
- MV-1 frames 29-370 at full size, in particular the stop (frames 283-289) and the cloud-only motion after it, at 1x and 2x.
- Run boundaries of the queue (48-frame chunks, each a new process and a trace-cache miss): check frames 48/49, 96/97,
  and so on for a brightness or colour step (expected identical by the README's bit-identity test, not yet seen in frames).
- Cloud-shadow crawl and shadow alignment after the stop (MV-1 289-370) and in MV-2, where clouds and their shadows move
  over still ground; shadows must move with their clouds and keep their offset.
- MV-2 at full size (none rendered), including the planet fill of the shot 05 and 13 crops.
- R-D1, R-D4, R-D5 are judged on the master; this review covers the clips only.
