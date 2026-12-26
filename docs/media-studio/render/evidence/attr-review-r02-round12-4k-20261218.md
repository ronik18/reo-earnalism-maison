# Round 12 follow-up: the 3840x2160 PL-7 plate against R-ref-R02

**Reviewer.** Independent visual reviewer (sub-agent). I did not make the plate. Written 2026-12-18, 07:03 UTC.

**Subject.** `media/limb-round12/pl07-3840-r12.png`, sha256 `6e94edf4…8e5316`. Its linear EXR and 16-bit display master
sit beside it. It has the same spec and code as the 1080 plate I judged in round 12.

**Method.** I re-ran the round 12 measurements on the 4K plate and on a Lanczos reduction of it to 1080. I looked at
native 4K crops of the Sun, the band, the cloud-shell top line, and the dark sky and ground at 12x gain. I also looked at
a 1920x1080 native window centred on the Sun, which is the tightest push of shot 56 that stays at native pixels.

**Scope.** This review judges a still plate. It accepts no shot and no film.

## Verdict

**R-ref-R02: COMPARABLE on all seven attributes. Row COMPARABLE (passes). The round 12 verdict holds at 4K.** The checker
reports "record sound; verdict COMPARABLE (passes)".

| Attribute | Verdict | Evidence at 4K |
|---|---|---|
| realistic sunrise | COMPARABLE | Half-maximum core 106 x 38 px, exactly 2x the 1080 core, centre (2733, 1129). Clipping is on the Sun only: 13,993 px with every channel at 250 or above and 25,600 px with any channel, exactly 4x the 1080 counts. The halo is the disc's own colour (G/R 0.52, B/R 0.22). |
| atmospheric layering | COMPARABLE | 1 extremum per column (1.42 to 1.55 per 10 H). Band 6.4 to 7.0 H. Steepest rise above the peak 1.56 to 1.77 per H. The 1080 reduction gives the same numbers. R02 at its own scale: 0 to 1 extremum, 0 to 1.4 per 10 H. |
| physically accurate light scattering | COMPARABLE | Disc colours per row in linear light are the same as at 1080: top G/R 0.69, B/R 0.50; centre 0.50 to 0.59 and 0.19 to 0.30; rim 0.38 and 0.08. All are inside my spectral pass numbers. |
| limb thickness | COMPARABLE | The hard edge, traced at sub-pixel precision across 1,700 columns, departs from a smooth curve by 0.44 px rms. The largest step between neighbouring columns is 0.89 px. There is no stair-step period: the residual sits at 285 to 400 px, which is the lit cloud deck. |
| sunrise edge-on at the limb | COMPARABLE | Centre 0.28° above the hard horizon, flattened to about 0.35. |
| light direction agrees with the view | COMPARABLE | Band peak L: 175 at the far left, 212 at the middle, 254 at the Sun, 209 at the far right. |
| limb scale agrees with the view | COMPARABLE | 5.36 px per km. The edge rows match the doubled 1080 rows within 1 to 3 px (under 0.6 km). |

## What the 1080 plate could not show

**Sun.** At native pixels it is a smooth white ellipse with a cream halo and orange horizon lines either side. There is no
ringing, stepping or hard disc edge.

**Limb.** No stair-steps (see the edge trace above). The supersampled edge reads as continuous.

**Banding and noise.** The sky above the air is exact black, and stays black at 12x gain. The night ground shows fine
blue-noise grain and faint cloud shapes at 12x gain, with no bands and no pattern. Display black fractions match the 1080
plate: L<3 0.559, L<8 0.700, exact zero 22.7 %.

**Cloud-shell top line (Low; it was L-c at 1080).**
- At native 4K it is a 1 to 2 row step with a slight dark notch, for example at x 800: L 138 → 70, then back up to about
  80 to 106. That is about 0.4 km.
- It is a fine hairline along the top of the orange layer.
- It is just visible at 1:1 in the 2x push window. At full frame it reads as a lit cloud-deck top.
- Optional fix: soften the shell top over about 1 km.

## Shot 56 push

The plan gives "slow 2D push toward the horizon" with no amount. I modelled the tightest window as 1920x1080 native pixels
centred on the Sun and horizon, a 2x push. That window holds up at native pixels:

- the Sun core is smooth;
- the blue, white, orange and red layers are clean;
- the glow and column are natural;
- the only thing that shows is the faint hairline above.

How far the push can go depends on the delivery size:
- **1080 delivery:** the 4K plate supports a push up to 2x with no upsampling.
- **4K delivery:** any push upsamples. Keep it to 1.1x or less, or render the push in the scene.

## Defects

There are no High or Medium defects. The Low items are unchanged from round 12:
- the thin-shell cloud occlusion;
- exact-zero black;
- the shell-top hairline, now confirmed at native pixels;
- the 8 km Rayleigh scale height;
- the art-directed column.

## Fit for compositing shots 23 and 56

**Yes.** For shot 56, keep the push within 2x at 1080 delivery, or within about 1.1x at 4K delivery.

## Not judged

- The finished shots, with their overlays, inset, captions, grade, encode and the real move.
- Sound.
- Any reference row other than R-ref-R02.
