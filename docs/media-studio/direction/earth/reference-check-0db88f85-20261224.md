# Earth flagship: reference rows R-ref-R01 to R06 on master 0db88f85 (24 December 2026)

Independent visual review by a reviewer who made none of the film. Contract: `prove/contract-v10.json`. Picture judged:
`master-v15/media/private-master-v15.mp4`, sha256 `0db88f85ca8a94ad6f29eb340d1ebefaa59be675e851e2ca72015c7151d629a5` (checked), decoded at 1920x1080, 24 fps. No
paid call. Nobody watched anything at normal speed or listened: stills, decoded consecutive frames and measurements only. This is not acceptance of the film or
a rights clearance.

## Verdicts

| Row | Verdict | Host shots | Re-check on a successor? |
| --- | --- | --- | --- |
| R-ref-R01 | COMPARABLE | 31, 59, 61, 64 | no |
| R-ref-R02 | **BELOW** (does not pass) | 23, 56 | no |
| R-ref-R03 | COMPARABLE | 24 | no |
| R-ref-R04 | COMPARABLE, for this master only | 31, **34**, **37**, 59, 61, 64 | **yes: 34 and 37 are being re-rendered** |
| R-ref-R05 | COMPARABLE, narrowly (see matching) | 27, 29 second half | no |
| R-ref-R06 | COMPARABLE (see matching) | 26, 29 first half | no |

No row uses shot 09, 19 or 65.

## References (private pack; id and sha256 only)

- R01 `f2a88864c1e5ea6b20d27961429e7190f0eff9a731633e622a7ed2b3c341d310`
- R02 `70c84755d7ffb1d6f9998219a573495ff997ba6377b5239268acfa63783083ed`
- R03 `b39d04f397514c23585bd31a86a5f7de9bcc257d9c90c2d5dc348cd407fe5246`
- R04 `54384f0a532ef6e6e4b10154090e88f282e85e4840047b2eecce1c71f0689173`
- R05 `80d973b7ae73ca0c002030931705d860dd92ae8385a241330b1e29bf9c48c13e`
- R06 `36cd8c0c9f8608efa7449f218f32c03b1b4a19a27e82a2e7b05b43671ee48372`

## Matched views (R01, R05, R06): read before relying on them

A crop and a resize cannot match these views: R01 is centred about 20 degrees further north than the film's globe, and R05 and R06 are flat maps. I resampled
pixels onto a matched sphere view; nothing was painted, graded or invented.
- R01: frame 12686 rotated on the sphere by 27.8 degrees (four coastline points, residual 4 to 6 degrees) to the reference's disc and 1024x574; 93 per cent of
  the reference's disc is visible.
- R05: the reference map projected onto a sphere fitted to frame 5356 (centre 34 N 70 E, radius 518 px; correlation 0.57).
- R06: the reference projected onto the sphere of frame 5333 (fit 35.2 N 19.7 E; the shot states 35 N 20 E); map scale from eight coastline points (errors 8 px
  or less of 1024). It covers 43 W to 31 E only.
If "matched view" is read to allow crop and resize only, R01, R05 and R06 are INSUFFICIENT EVIDENCE, not passes.

## R01: COMPARABLE

Frames 5994, 6029 (31), 11618 (59), 12036 (61), 12589, 12686 (64).
- Globe geometry COMPARABLE. Geography COMPARABLE (coasts, Great Lakes, Florida, Cuba, Greenland align).
- Natural surface colour COMPARABLE, narrowly: January snow over Canada and Siberia is hard-edged and speckled, browns are muted, and the west limb is lost in
  the night side.
- Cloud coverage COMPARABLE. Stable globe COMPARABLE: disc fixed in 59 and 61; smooth moves in 31 and 64.

## R02: BELOW

Frames 4932, 4967, 5002 (23), 11301, 11378, 11455 (56). Plate PL-7 is unchanged since the earlier verdict.

| Attribute | Verdict | Note |
| --- | --- | --- |
| realistic sunrise | COMPARABLE | large saturated Sun core, wide cream glare and pillar |
| atmospheric layering | COMPARABLE, narrowly | warm layer away from the Sun is dull olive-brown, not orange-red; no striations |
| physically accurate light scattering | COMPARABLE, narrowly | same |
| limb thickness | **BELOW** | drawn twice as thick as through the plan's lens |
| sunrise edge-on at the limb | COMPARABLE | |
| light direction agrees with the view | COMPARABLE | |
| limb scale agrees with the view | **BELOW** | same cause |
| finished shots keep the plate | COMPARABLE, not watched | all 75 and 159 frames against my rebuild from the plate: PSNR 46.0 dB or more, row mean within 3.3 levels; no banding, ringing or blocks at 4x gain |

Cause: the row says both limb attributes are judged "through the plan's lens". The plan's PL-7 row (`flagship/earth-stops/direction-manifest-v4.md`) gives a 20
degree vertical field, and amendment 7 keeps it. The plate was rendered at 10 degrees (`render/README.md`, round 10; limb curvature on the plate fits 10, not
20): 2.68 px per km against 1.34. I found no amendment naming 10 degrees. Against a 10 degree lens both would be COMPARABLE, but that is not the frozen wording.
To pass: render PL-7 at 20 degrees, or record the 10 degree lens in a new contract version and judge again. Earlier COMPARABLE records did not settle this.

## R03: COMPARABLE

Frames 5007, 5049, 5090 (24); source photograph unchanged.
- Gradients; glow; restrained limb without outlines; physically thin limb; no neon halo; no hard outline: each COMPARABLE.
- Finished shot keeps the photograph COMPARABLE, not watched: all 88 frames against my rebuild from the source by the recorded crop boxes: PSNR 40.0 dB or more,
  row mean within 3.3 levels (largest pixel 43; my rebuild ignored the colour profile); no added halo, ringing or blocks seen.
- Weaker than R03: the upper blue glow is thinner and less saturated, and the schematic inset covers part of it at left.

## R04: COMPARABLE (successors of 34 and 37 must be judged again)

Stills viewed: 5994, 6029 (31); 6544, 6619 (34); 7084 (37); 11618 (59); 12036 (61); 12589, 12686 (64).

| Attribute (lowest of the hosts) | Verdict | Weakest point |
| --- | --- | --- |
| global cloud patterns | COMPARABLE | 34 is regional |
| planetary staging | COMPARABLE, narrowly | full discs are centred on black with no stars; plainer than R04's horizon |
| separate layers | COMPARABLE, narrowly | translucent cloud and a separate air limb; no shadow or parallax on the discs |
| consistent cloud morphology | COMPARABLE, narrowly | soft blobby equatorial masses, speckled snow; long streaks on 34's limb band |
| restrained optical depth | COMPARABLE | brightest disc level 220; none at 235 or above (6029, 7084, 11618, 12036, 12589) |
| movement | COMPARABLE, not watched | below |

Movement files: MV-3 `mv-3_0001` to `0069` (shot 59, frames 11584 to 11652), `0070` to `0223` (61, 11959 to 12112), `0224` to `0419` (64, 12491 to 12686),
`0070` to `0260` (37, 6989 to 7179), as the frame records map them. The MV-3 PNGs are not in this checkout: I measured the master's consecutive decoded frames,
one per file. All pairs: no duplicate frame; steady shift, median 1.7 to 2.7 px a frame at eight blocks per shot (spread 0.2 px or less; one block in 61 is
crossed by the arrow); disc mean steps 0.39 levels or less. Cloud moves rigidly with the ground. R04's public source animation (sha256
`6d736414102ecab6b3d86ee50623b8866facb577f6a5e298f82b42a68b3fdab0`, sampled every 6 s) also keeps its cloud fixed to the ground. Outside this row: frame 6619
still has the struck-through words on 34.

## R05: COMPARABLE, narrowly

Frames 5356 (27), 5608 (29). The night-light plates changed in V15, so earlier verdicts were not used.
- Emission placed from data COMPARABLE, narrowly: Europe, the Nile, the Gulf, India and East Asia sit where R05 has them. It shows far fewer faint lights (local
  peaks over 8 levels on 3.5 per cent of the sampled disc against 9.1), and night land is barely readable (median 3 of 255). Cause not traced. A reviewer who
  counts fine network detail as part of this attribute could fairly call it BELOW; it is the first thing to strengthen.
- Restrained brightness COMPARABLE: brightest 173, none at 250 or above.
- A composite, not a real-time view COMPARABLE: the line is on screen in 27 and 29.

## R06: COMPARABLE

Frames 5333 (26), 5512 (29); 5247 measured. Night-light plates changed in V15, so judged afresh.
- Editorial separation of day and night COMPARABLE: lit west (Sahara 100 to 157 levels) against night (2 to 6), soft terminator, lit side on the Sun arrow's
  side. Weaker than R06: a much dimmer day side (the row excludes exposure as a benchmark), night geography nearly invisible, and a terminator that is hard to
  read over Europe.
- Constructed composite, not a single photograph COMPARABLE: labelled on screen.

Not done: phone-screen viewing; an `eav ref-compare` JSON record. A change to a host shot, plate or size reopens its row.

## Addendum: the 20 degree PL-7 candidate stills (not on the master; I did not make them)

Stills: 1080 sha256 `dc1437a186812922221ebe1bdfe7e3844338827f381afd718be51499ef315e2e`, 960 sha256
`fc4b5f2abb57d93274f9270642665ffed7125e8c745755b2e07cd9e97e7cf2f5`; spec `2715645d5aa97beea6aee82132394aafba929a8d5a686e2c0f4587b36d8709e0`. Recomputed from the
spec: 401.8 km above 5 N, heading 270, pitch -18.82, vertical field 20 degrees, 1.33 px per km, limb 45 per cent up, Sun on the hard horizon and refracted about
0.3 degrees clear, azimuth 278 (was 274). The limb curvature on the picture fits 20.05 degrees (0.39 px rms; 10 degrees gives 8 px). The 960 agrees with the
1080 reduced (49 dB in the band). Judged at full size and 390 px wide.

| Attribute | Verdict | Note |
| --- | --- | --- |
| realistic sunrise | COMPARABLE, narrowly | the small Sun reads as rising; cream glare and a long pillar |
| atmospheric layering | **BELOW** | left quarter is muted grey-blue over brown with no white band; at 390 px the warm layer is 2 to 4 px of brown; R02 keeps bright orange, white and blue across the width, with striations |
| physically accurate light scattering | COMPARABLE, narrowly | colour order is right; the fall to the left follows the geometry (Sun 1.8 degrees below the horizon at the left edge's tangent point); I can show no physics fault in the dull colour |
| limb thickness | COMPARABLE | visible band about 44 to 59 km, as thin as it should be |
| sunrise edge-on at the limb | COMPARABLE | |
| light direction agrees with the view | COMPARABLE | |
| limb scale agrees with the view | COMPARABLE | |
| finished shots keep the plate | INSUFFICIENT EVIDENCE | not built |

**Row: BELOW. Shots 23 and 56 rebuilt from this plate could not pass.** Both lens faults are cured; layering is now the fault.

Smallest change (untested; a new proof must be judged again), keeping lens, camera and limb height:
1. Raise the plate's exposure by about 1 stop (spec `exposure` 1.0; neither row nor plan fixes it), for an orange base and a white band that reaches the left
   quarter, without clipping the layers into one.
2. If the left is still muted, turn the Sun from azimuth 278 to 270 (frame centre): both edges are then 17 degrees from it (tangent-point Sun -0.8 degrees, not
   -1.8). Shot labels must follow it.
Render the accepted plate at 3840x2160: the shots' windows narrow to 3493 of 3840, so a 1080 plate would be enlarged up to 1.1 times.

## Addendum 2: second 20 degree PL-7 proof (exposure 2.0, Sun azimuth 270; I did not make it)

Stills: 1080 sha256 `2fbb02bbb29a45fc7701306e0332db2f4bf7273c94c59b0b411855f2ffc0955a`, 960 sha256
`884294354a456e6cbe63eb8ace3d58183188f4ea0762e6a9f1deb657da1448bd`; spec `4538b5aea14a3e39e93c2f766c3c930d5a2d9618dc458c38fc6bf5d0395895cf`. Same camera,
heading 270, Sun at frame centre on the hard horizon; limb curvature fits 19.94 degrees (0.40 px rms). Clipping only at the Sun. Full size and 390 px.

- realistic sunrise COMPARABLE, narrowly (cream and amber glare, no red). Atmospheric layering COMPARABLE, narrowly: orange, white and blue now hold to both
  edges (15 white rows at the edge column, none before); still short of R02: no striations, warm layer 2 to 3 px at 390 and brown-amber at the edges.
- scattering, limb thickness, edge-on sunrise, light direction, limb scale: COMPARABLE. Finished shots: INSUFFICIENT EVIDENCE.
- Night-side ground: faint soft smoke-like cloud (99th percentile 27 of 255), from the renderer's uniform night floor, not from a light; visible at full size,
  not at 390; lowers no attribute. It is the likeliest place for banding or blocking, so check it in the encoded shots.

**Plate: PASS on the seven attributes a still can show. Row R-ref-R02: not yet passed (INSUFFICIENT EVIDENCE) until shots 23 and 56, built from a 3840x2160
plate of this spec, are judged as cut and encoded.**
