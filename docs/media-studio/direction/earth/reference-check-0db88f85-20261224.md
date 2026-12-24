# Earth flagship: reference rows R-ref-R01 to R06 on master 0db88f85 (24 December 2026)

Independent visual review by a reviewer who made none of the film. Contract: `prove/contract-v10.json`. Picture judged:
`master-v15/media/private-master-v15.mp4`, sha256 `0db88f85ca8a94ad6f29eb340d1ebefaa59be675e851e2ca72015c7151d629a5`
(checked), decoded at 1920x1080, 24 fps. No paid call. Nobody watched anything at normal speed or listened: stills,
decoded consecutive frames and measurements only. This is not acceptance of the film or a rights clearance.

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

A crop and a resize cannot match these views: R01 is centred about 20 degrees further north than the film's globe, and
R05 and R06 are flat maps. I resampled pixels onto a matched sphere view; nothing was painted, graded or invented.
- R01: frame 12686 rotated on the sphere by 27.8 degrees (four coastline points, residual 4 to 6 degrees) to the
  reference's disc and 1024x574; 93 per cent of the reference's disc is visible.
- R05: the reference map projected onto a sphere fitted to frame 5356 (centre 34 N 70 E, radius 518 px; correlation 0.57).
- R06: the reference projected onto the sphere of frame 5333 (fit 35.2 N 19.7 E; the shot states 35 N 20 E); map scale
  from eight coastline points (errors 8 px or less of 1024). It covers 43 W to 31 E only.
If "matched view" is read to allow crop and resize only, R01, R05 and R06 are INSUFFICIENT EVIDENCE, not passes.

## R01: COMPARABLE

Frames 5994, 6029 (31), 11618 (59), 12036 (61), 12589, 12686 (64).
- Globe geometry COMPARABLE. Geography COMPARABLE (coasts, Great Lakes, Florida, Cuba, Greenland align).
- Natural surface colour COMPARABLE, narrowly: January snow over Canada and Siberia is hard-edged and speckled, browns
  are muted, and the west limb is lost in the night side.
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

Cause: the row says both limb attributes are judged "through the plan's lens". The plan's PL-7 row
(`flagship/earth-stops/direction-manifest-v4.md`) gives a 20 degree vertical field, and amendment 7 keeps it. The plate
was rendered at 10 degrees (`render/README.md`, round 10; limb curvature on the plate fits 10, not 20): 2.68 px per km
against 1.34. I found no amendment naming 10 degrees. Against a 10 degree lens both would be COMPARABLE, but that is not
the frozen wording. To pass: render PL-7 at 20 degrees, or record the 10 degree lens in a new contract version and judge
again. Earlier COMPARABLE records did not settle this.

## R03: COMPARABLE

Frames 5007, 5049, 5090 (24); source photograph unchanged.
- Gradients; glow; restrained limb without outlines; physically thin limb; no neon halo; no hard outline: each COMPARABLE.
- Finished shot keeps the photograph COMPARABLE, not watched: all 88 frames against my rebuild from the source by the
  recorded crop boxes: PSNR 40.0 dB or more, row mean within 3.3 levels (largest pixel 43; my rebuild ignored the colour
  profile); no added halo, ringing or blocks seen.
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

Movement files: MV-3 `mv-3_0001` to `0069` (shot 59, frames 11584 to 11652), `0070` to `0223` (61, 11959 to 12112),
`0224` to `0419` (64, 12491 to 12686), `0070` to `0260` (37, 6989 to 7179), as the frame records map them. The MV-3 PNGs
are not in this checkout: I measured the master's consecutive decoded frames, one per file. All pairs: no duplicate
frame; steady shift, median 1.7 to 2.7 px a frame at eight blocks per shot (spread 0.2 px or less; one block in 61 is
crossed by the arrow); disc mean steps 0.39 levels or less. Cloud moves rigidly with the ground. R04's public source
animation (sha256 `6d736414102ecab6b3d86ee50623b8866facb577f6a5e298f82b42a68b3fdab0`, sampled every 6 s) also keeps
its cloud fixed to the ground. Outside this row: frame 6619 still has the struck-through words on 34.

## R05: COMPARABLE, narrowly

Frames 5356 (27), 5608 (29). The night-light plates changed in V15, so earlier verdicts were not used.
- Emission placed from data COMPARABLE, narrowly: Europe, the Nile, the Gulf, India and East Asia sit where R05 has them.
  It shows far fewer faint lights (local peaks over 8 levels on 3.5 per cent of the sampled disc against 9.1), and night
  land is barely readable (median 3 of 255). Cause not traced. A reviewer who counts fine network detail as part of this
  attribute could fairly call it BELOW; it is the first thing to strengthen.
- Restrained brightness COMPARABLE: brightest 173, none at 250 or above.
- A composite, not a real-time view COMPARABLE: the line is on screen in 27 and 29.

## R06: COMPARABLE

Frames 5333 (26), 5512 (29); 5247 measured. Night-light plates changed in V15, so judged afresh.
- Editorial separation of day and night COMPARABLE: lit west (Sahara 100 to 157 levels) against night (2 to 6), soft
  terminator, lit side on the Sun arrow's side. Weaker than R06: a much dimmer day side (the row excludes exposure as a
  benchmark), night geography nearly invisible, and a terminator that is hard to read over Europe.
- Constructed composite, not a single photograph COMPARABLE: labelled on screen.

Not done: phone-screen viewing; an `eav ref-compare` JSON record. A change to a host shot, plate or size reopens its row.
