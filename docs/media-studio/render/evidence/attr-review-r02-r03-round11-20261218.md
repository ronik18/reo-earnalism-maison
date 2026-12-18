# Independent review, round 11: the ozone claim, the PL-7 proof against R-ref-R02, and an R03 question (18 December 2026, 05:48 UTC)

I am the independent reviewer; I made nothing reviewed here. This review covers a still: it accepts no shot and no film.
The reference is named only by id and sha256: R02 `70c84755…83ed`. The answer about R03 describes the reference, so it is
kept in `private-notes.md` and must not be filed in public.

## 1. The ozone claim: my round 10 expectation was wrong

**Inputs to my own calculation** (`spectral.py`, `ozone.py`):
- Rayleigh: the US Standard Atmosphere 1976 density profile, integrated along the straight tangent path, with a
  Bucholtz-type fit for the sea-level optical depth (0.098 at 550 nm).
- Ozone: a Gaussian profile of 300 DU peaking at 22 km, with sigma 5 km and 7 km tried.
- Chappuis cross-sections from memory, in 1e-21 cm2: 500 nm 1.4, 550 nm 3.3, 575 nm 4.8, 600 nm 5.1, 625 nm 4.2,
  650 nm 2.4, 700 nm 0.85, and about 0.15 at 436 nm.
- A 5772 K blackbody Sun (its own linear sRGB G/R is 0.88 and B/R 0.82).
- An analytic fit to the CIE 1931 colour-matching functions, then XYZ to linear sRGB.
- Uncertainty: cross-sections about ±20 % (436 nm only to a factor 2, which does not matter there); the ozone profile
  shape (sigma 5 versus 7 km) changes B/R by up to 30 %. Aerosol and refraction path lengthening are left out; both
  would redden the lowest rays a little.

**Slant optical depths at a 19.2 km tangent height, 436/547/617/686 nm:**

| term | my calculation | the maker's |
|---|---|---|
| Rayleigh | 1.23 / 0.48 / 0.30 / 0.19 | 1.76 / 0.71 / 0.44 / 0.29 |
| ozone | 0.05 / 1.09-1.32 / 1.56-1.90 / 0.44-0.54 | 0.04 / 1.14 / 1.33 / 0.35 |

The maker's Rayleigh depths are about 1.45 times mine because the model uses a single 8 km exponential; the real
stratosphere is colder and thinner. The ozone depths agree within the uncertainty.

**Result.** The maker is right. Chappuis absorption removes green and red, so it cancels and then overturns the Rayleigh
reddening of rays grazing at stratospheric heights. My round 10 line said B/R about 0.18 at 17.5 km, "and less once ozone
is counted". It was wrong in sign for the ozone term and wrong in size. At 17.5 km the transmitted Sun is G/R 1.24 to
1.44 and B/R 1.45 to 2.0, bluer than the Sun itself; Rayleigh alone would give 0.64 and 0.24.

Round 10's High defect H1 ("the disc is not reddened") is therefore **withdrawn**. The round 10 disc centre (0.90 to 1.00
and 0.96 to 1.20 at about 17.5 km) was, if anything, slightly redder than this physics, which fits the model's higher
Rayleigh depth.

**Pass numbers for disc colour** (scene-linear, linear sRGB; tolerance about ±25 %):

| tangent height | G/R | B/R |
|---|---|---|
| 7.5 km | about 0.26 | 0.02 or less |
| 10 km | 0.43 | 0.06 |
| 12 km | 0.63 | 0.23 |
| 14 km | 0.86-0.90 | 0.56-0.62 |
| 16.7 km | 1.17-1.32 | 1.23-1.63 |
| 19.2 km | 1.36-1.62 | 1.85-2.7 |

Model note (Low): the lane's single 8 km Rayleigh scale height over-reddens stratospheric tangent paths by about 1.45x
in optical depth.

## 2. PL-7 round 11 proof against R-ref-R02: COMPARABLE (passes on this proof)

Subject: `r11/run/r7_s00/pl-07_0001.png`, sha256 `862ddef9…dbc74`, 960x540, read with its linear EXR. I viewed it at full
frame, at 4x on the Sun and the band, and at 2x on the column, and used the same measures as round 10, unchanged.

**The maker's measurements, checked:**

| maker's claim | my measurement | result |
|---|---|---|
| disc centre G/R 0.525, B/R 0.220 | 0.50-0.56, 0.18-0.26 (rows 281-283) | confirmed |
| lower rim 0.361 / 0.065 | 0.34-0.36 / 0.05-0.06 | confirmed |
| top rim 0.644 / 0.396 | 0.64-0.65 / 0.39-0.46 | confirmed (see the note below) |
| glow 2 to 3 deg above the Sun orange to red | G/R 0.29, B/R 0.01; display (48,20,0) to (24,7,0) | confirmed |
| top steepness 1.56 to 1.75 per H | 1.56 / 1.57 / 1.61 / 1.63 / 1.75 (R02: 1.19 to 1.38) | confirmed |
| 1 extremum per column | 1 at each of five columns | confirmed |
| 58 % fewer clipped pixels | 899 px with all channels ≥ 250, against 8,522 at 1080 (about 2,130 at 960 scale) | confirmed |

The top rim's colour cannot be checked against its own tangent height. Its light (L 6 to 27) is swamped by bloom from
the centre (L 116), so the rim pixels show the centre's colour.

The centre ray grazes at about 11 to 12 km: the disc centre is 15 px (0.28 deg) above the hard horizon. That fits my pass
numbers. The lower rim is less red than the 7.5 km value for the same bloom reason.

| attribute | verdict | evidence (detail in record-R-ref-R02.json) |
|---|---|---|
| realistic sunrise | COMPARABLE | Refraction-flattened disc on the limb (26 x 11 px at half maximum against a 28.7 px disc), reddened lower rim, orange-red glow. It reads as an orbital sunrise at full frame and at 390 px. |
| atmospheric layering | COMPARABLE | 1 extremum per column (1.4 to 1.6 per 10 H) against R02's 0 to 1 (0 to 1.4). Top steepness 1.56 to 1.75 per H against 1.19 to 1.38. Band height 6.3 to 7.1 H against 6.8 to 7.1. Round 10's painted-stripe defect M1 is resolved. |
| physically accurate light scattering | COMPARABLE | Disc colour within the pass numbers for 10 to 12 km; the air reddens correctly. The halo tint is a camera-model defect (M1 below), not atmospheric scattering. |
| limb thickness | COMPARABLE | Edges within 2 px (1.5 km) of prediction at 1.34 px per km. |
| sunrise edge-on at the limb | COMPARABLE | Disc straddles the band, centre lifted 0.28 deg by refraction, flattened to 0.42. |
| light direction agrees with the view | COMPARABLE | Sun 3.76 deg right of the heading (the spec says 4). The band peaks at the Sun: L 175 at x 20, 254 at the Sun, 209 at x 900. |
| limb scale agrees with the view | COMPARABLE | Geometry within 2 px everywhere. |

`eav ref-compare check` (with the file re-hashed): "ref-compare: record sound; verdict COMPARABLE (passes)", exit 0.

### What this 960 proof can and cannot show

It can show colour, layer order and proportion, geometry, light direction, and how glare and glow read.

It cannot show:
- detail finer than one pixel (0.75 km);
- the footprint of the clipped area and the disc's edge at 2.68 px per km;
- how the ordered dither looks at final size and after encoding;
- how the plate holds up under the 2D move (shot 56 needs 3840, as before).

**A 1080 render is justified**, after the 30-second re-composite for M1 below, and M2 settled. The 1080 plate is what the
contract judges, so it gets the same check again.

### Defects

| id | grade | defect and fix |
|---|---|---|
| M1 | Medium | The halo is redder than the light it comes from. `glare_colour_from_base` recolours the halo with the lowest quarter of the disc (`base_chromaticity`, "the most reddened"). A real camera's glare carries the whole disc's light, about G/R 0.5 and B/R 0.2. Measured halo at 1.1 to 3 deg: G/R 0.29 to 0.34, B/R 0.01 to 0.09. Fix: give the halo the whole disc's chromaticity, a re-composite only. Expect a yellow-orange halo, not deep orange-red. |
| M2 | Medium | The drawn Sun ignores the 9.6 km cloud shell, although the disc's lowest rows graze 7.5 to 9.6 km. If the cloud map has cover along those tangent rays, the bottom of the disc should be notched or hidden; the frame draws the same clouds elsewhere, so it is inconsistent. First check, cheaply: sample the cloud map along the Sun's rays. If they are clear, record that and close M2; if not, occult the disc. |
| L1 | Low | Vertical column below the Sun (`sun_column`): about 70 to 97 px wide (1.3 to 1.8 deg) with near-parallel sides, reaching the bottom of the frame (4.8 deg or more). Peak L 73 at 1.8 deg below, 13 at the bottom edge. It is plausible camera glare for this lens and event; at 1x it reads as a soft light pillar, not an artefact. It is art-directed with no atmospheric mechanism, so describe it as camera glare in any caption or notes. It inherits M1's colour. |
| L2 | Low | Ordered (Bayer) dither shows as a crosshatch in the dark glow when gain is raised (rows 0-160, x 560-800; ±1 code). A fixed pattern can beat under a scaled 2D move. Prefer blue-noise dither or a 10-bit master. |
| L3 | Low | Rayleigh over-reddening in the model's stratosphere (section 1). |
| - | checked, not a defect | The pinkish glow above the white band near the Sun (rows about 225-250, x about 620-750) is the orange halo laid over the blue upper air. Their additive mix is mauve. Consistent glare, not an artefact; it will shift toward yellow-white once M1 is fixed. |
| - | checked, not a defect | Clipping only in the Sun: 899 px with all channels ≥ 250 (x 659-707, y 270-292); 2,048 px with any channel ≥ 250 (x 650-716, y 264-306). |

## 3. The R03 question

The answer is in `private-notes.md` (private, because it describes the reference).

In short, the extrema come mainly from opaque cloud tops along the tangent path at about 10 to 17 km. These make a dark
silhouetted gap between the warm troposphere and the white stratosphere, and broken cloud structure inside the
troposphere. Along-limb brightness change, warmth and thin aerosol lines add the rest.

The first two need a model change: cloud tops with height inside the limb integrator. Framing and tone can deliver only
the along-limb change and the warmth.
