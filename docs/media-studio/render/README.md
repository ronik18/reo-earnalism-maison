# Deterministic render lane (package D4)

**Status 2026-12-17 (latest first, see "Earth scene, round 4" below):** the Earth scene is a reusable module
(`earth_scene.py` + JSON shot specs + `earth_spec.py` validator) with a real cloud estimate, night lights, specular water,
and, since round 4, a deterministic analytic single-scattering atmosphere pass (`atmosphere_pass.py`, tests in
`tests/test_atmosphere_pass.py`) composited on a linear Cycles surface pass and graded once with AgX; six 1920x1080 reference-view stills. Still TESTED, not accepted for a film: the maker's
notes below are not a review, the datasets are 3840 px and carry "licence recorded, clearance pending", and several views are
BELOW their reference. The older 720p shot A section further down is unchanged history.

Blender (headless, CPU) + Manim, no generative model, no paid call. Proven on the flagship film
"What Would Happen If Earth Stopped Rotating?" with two shots. Nothing here was published or applied to any environment. Shot A now uses a real NASA Blue Marble colour map (licence recorded in `assets.md`, clearance pending).

## Installed (this container: Ubuntu 24.04, Python 3.13.18, 4 CPUs, 15 GB RAM, no GPU)
| Item | Route | Version |
|---|---|---|
| Blender | `pip install bpy` (PyPI wheel; apt/tarball not needed) | Blender 5.3.1 (Python module) |
| Manim Community | `pip install manim` (needed apt: libcairo2-dev, libpango1.0-dev, pkg-config, python3-dev, build-essential to build `manimpango`; the first pip attempt failed until these were installed) | 0.22.1 |
| ffmpeg | already present | 6.1.1 |
| LaTeX | not installed; the scene uses `Text` only | - |
| Font | `fonts-dejavu-core` (DejaVu Sans) | - |

Disk: virtual environment 1.4 GB (`bpy` is about 1 GB of it) under
`/tmp/claude-0/s/225564268549/scratchpad/render/venv`, plus about 88 MB of frames and 9 MB of Manim cache; apt libraries are small. Total well under 3 GB; `apt-get clean` run. Nothing large is in the repository.

## Reproduce
```
R=/tmp/claude-0/s/225564268549/scratchpad/render        # any scratch dir
python3 -m venv $R/venv && $R/venv/bin/pip install bpy manim     # after the apt libraries in setup-snippet.sh
# Earth map (about 1.1 MB, kept out of git; checks a pinned sha256, exits non-zero on mismatch)
python3 -I docs/media-studio/render/fetch_earth_map.py $R/tex
# Shot A (frames then encode). Without --map the Earth is procedural noise.
$R/venv/bin/python docs/media-studio/render/earth_spin.py $R/frames --map $R/tex/land_shallow_topo_3840.jpg
ffmpeg -framerate 24 -i $R/frames/f_%04d.png -c:v libx264 -pix_fmt yuv420p -crf 16 $R/earth_spin.mp4
# Shot B
$R/venv/bin/manim -qh --fps 24 -r 1920,1080 --media_dir $R/manim_media -o day_length_chart.mp4 \
    docs/media-studio/render/day_length_chart.py DayLength
```
Shot A options: `--map`, `--clouds` (optional cloud map; its colour is converted to greyscale and used as cover; an alpha channel is not read), `--start-lon`, `--frames FIRST LAST`
(single-frame checks), `--samples`, `--res W H`, `--engine`. Defaults (resolution, fps, duration, steady and
brake times, spin rate, cloud decay, tilt, Sun and camera positions, samples) are at the top of `earth_spin.py`.

## Measured (this container, 4 CPUs, nothing else running unless noted)
| Item | Result |
|---|---|
| Shot A final: Cycles CPU, 16 samples + denoise, 1280x720, 24 fps, 6.0 s, 144 frames, real map + procedural cloud shell | 1423.8 s (23.7 min), 9.89 s/frame; run started 14:51 UTC, ended 15:15 UTC. I was also running light checks during it, so the figure may be a little high |
| Same scene, single frames, Cycles 1280x720 | 7.5 to 8.5 s/frame (7-frame test: 59.7 s) |
| Eevee, 2 frames, 1280x720 | 46.7 s, 23.4 s/frame (see below) |
| Old procedural shot A (earlier run, for reference) | 8.61 s/frame; the 1080p figure of 24.4 s/frame is from that old scene and was not re-measured |
| Shot B Manim chart (unchanged, earlier run) | 1920x1080, 24 fps, 8.0 s, about 13 s |
| `setup-snippet.sh` from an empty `RENDER_HOME` | 35.9 s first run; 9.1 s second run (see below) |

Shot A is 720p because 1080p would take about three times as long on four CPUs. It is a limit of the CPU box, not the method.

## Output (scratchpad, not in repo)
- `/tmp/claude-0/s/225564268549/scratchpad/render/earth_spin.mp4`: h264, 1280x720, 24/1 fps, 6.000 s, 144 frames, 1.4 MB.
- `/tmp/claude-0/s/225564268549/scratchpad/render/day_length_chart.mp4`: h264, 1920x1080, 24/1 fps, 8.000 s, 192 frames, 0.34 MB.
- `evidence/`: ffprobe text for each (shot A replaced on 2026-12-16 with the new render; frame count from `-count_frames`) and `contact-sheet.jpg`, a 2x2 sheet of four stills of shot A (frames 1, 60, 100, 144), 94 KB. The full-size stills are not kept in the repository. The old shot B contact sheet was replaced by this one.

## What changed in shot A (2026-12-16)
- Real equirectangular map applied from the object-space direction (u = atan2(y,x)/2pi + 0.5, v = asin(z)/pi + 0.5), so there is no UV-seam or pole-pinch from the mesh; north is up, longitude runs left to right.
- Cloud shell is now a separate sphere (radius 1.012, surface 1.0) with its own rotation curve and noise-based transparency.
- Tilt axis is now the view axis, so north stays at the top and leans to the right, toward the Sun. The old script tilted toward the camera. The tilt value 23.44 deg (was 23.4) is unchanged in kind.
- Timing: 2 s steady, 2 s braking, 2 s stopped (was 2 s steady, 4 s braking). Sun moved from (8,-3,1.5) to (6,-8,0) so more of the lit side shows.
- Command-line options added.
- Direction check: the old script already spun the right way (positive rotation about +Z is west to east). It was not backwards. It had no map, so the direction could not be seen before.

## What was looked at
Checks with real images, read from the PNG files:
- Orientation. Frame 1, start longitude -30: South America is at the left of the disc and Africa at the right, with the Atlantic between them; North America and the Caribbean are at the top left, so north is up. Not mirrored. With `--start-lon 180` (Pacific in the middle) Australia and New Zealand are at the left and Asia at the top. This was checked on single frames at 960x540.
- Direction. Frame 1 versus frame 7 (0.25 s, 15 deg): South America moved right (its east coast from about x=550 to 640), and the west coast bulge of Africa moved right (about x=735 to 800). So the surface moves left to right with north up: west to east, counter-clockwise seen from above the north pole. Clouds moved with the surface in this steady phase.
- Final video, stills at frames 1, 60, 100, 144 (contact sheet): frame 1 Atlantic with both continents; frame 60 (braking) mainly Pacific; frames 100 and 144 both show Australia at left and Asia at the top in the same place. So the surface is stopped by frame 100, while the cloud pattern is different between 100 and 144: clouds are still drifting. Mean absolute luma difference between consecutive frames: 5.02 (48-49, steady), 3.37 (72-73, braking), 1.83 (96-97), 1.16 (120-121), 0.75 (143-144). The last value is not zero because the clouds keep moving; I did not separate that from denoiser noise.
- Wrong or weak points, seen: the procedural clouds are soft white blobs and look cartoon-like next to the real land; no real cloud pattern. Clouds drift over the Pacific with no relation to real weather (by design). The terminator is a gentle darkening at the left limb only: the Sun is only about 37 deg off the camera axis, so the night side is barely shown. Stars are sparse dots. The land map is a 3840 px thumbnail, so coasts soften when the globe fills the frame at 1280 px; no banding or compression blocks were seen at the stills I viewed. No seam at the date line was seen in the Pacific-centred still, but the seam was only checked there, and the poles (small in view) were not examined closely. The Antarctic is never visible (camera is level with the equator).
- Eevee frame 1 versus Cycles frame 1: same layout; mean absolute difference 1.1 of 255. Eevee stars are crisper and the land slightly brighter. Only that one frame pair was compared.
- Shot B (earlier look, unchanged): stills at 1.5 s, 4 s, 7.5 s show title, subtitle, axis labels, tick labels and readout legible and not clipped; the marker travels along the curve and the readout updates.

## Eevee comparison (item 3)
Blender 5.3.1 lists one engine id: `BLENDER_EEVEE` (no `BLENDER_EEVEE_NEXT`). Headless Eevee worked in this container with no apt change. It printed "Unable to initialize a Vulkan 1.1 instance" and three "EGL Error (0x3009): EGL_BAD_MATCH" lines, then rendered 2 frames at 1280x720 in 46.7 s (23.4 s/frame, software GL on CPU). That is about 2.4 times slower than Cycles here, so Eevee gives no speed gain without a GPU. I did not install Mesa packages. The clouds and the atmosphere rim use blended transparency, set through `surface_render_method`; only frame 1 was looked at, and the result looked right.

## Setup snippet from scratch (item 4)
`RENDER_HOME` was a new empty directory. The snippet ran unchanged: 35.9 s; last line printed `bpy 5.3.1 manim 0.22.1`. A second run took 9.1 s, same last line (apt and pip had nothing to do). The venv was 1.4 GB; it was removed afterwards. Caveats: this was not a cold machine. The apt libraries and the pip cache were already present from the earlier run (only `python3-venv` was newly installed by apt), so the 36 s does not predict a clean machine, where the 1 GB `bpy` wheel download dominates. A second run is not a literal no-op: it still runs `apt-get update` and `pip install`.

## Physical accuracy
Shot A: NOT a physical simulation. What the code does:
- Spin rate 60 deg/s is a visual stand-in (real Earth is 15 deg/h). Constant rate for 2 s, constant deceleration to zero over 2 s, then stopped. Rotation is west to east about the planet's own axis, tilted 23.44 deg.
- The Sun is fixed, so the day/night terminator is real geometry. The Sun direction is a lighting choice, not a date. The code prints the sub-solar point on frame 1 (latitude 13.8 N, longitude 4.5 E).
- The planet is not to scale with any real atmosphere. Land and ocean are the real map. Ocean has no sun glint and there are no city lights.
- Clouds: a separate shell with its own rotation. It turns at the same rate as the ground while steady; once braking starts its rate decays as exp(-t/2 s), so it keeps moving after the ground stops. This is an ILLUSTRATION of the idea that the air keeps moving when the ground stops. It is NOT a simulation: no real winds, no momentum or friction model, no numbers claimed. The cloud pattern is procedural noise, not real clouds, and the decay time of 2 s is an arbitrary choice.
- The map has no real ocean currents or atmosphere data.
Shot B: relation for prograde rotation on a circular one-year orbit: 1/T_solar = 1/T_sidereal - 1/T_year, with T_sidereal = 23.9345 h / f (f = spin rate relative to today) and T_year = 365.2564 d. Check: f = 1 gives 24.00 h. T_solar diverges as T_sidereal approaches one year (f -> 0.00273, about 1/366); it does not merely "grow to one year". The chart shows that, and the 365-day line is crossed when T_sidereal is half a year. Real Earth's orbit is slightly eccentric, which is ignored; the plotted end point (1/359 of today, day about 18,263 days) is simply where the sweep stops, just short of the singularity.

## Assets and licences
Details, quotes and the not-verified list are in `assets.md`. Summary: the Earth colour map is `File:Land shallow topo 2048.jpg` on Wikimedia Commons (NASA Blue Marble, Reto Stöckli / NASA GSFC and others), Commons licence tag "Public domain"; I fetched the 3840 px Commons thumbnail (sha256 `2259add1...bf6`, pinned in `fetch_earth_map.py`). NASA's usage page says NASA content is generally not subject to copyright in the United States and asks for NASA to be acknowledged as source, with no implied endorsement. Licence recorded, clearance pending: clearance is the owner's decision. The map file is not in the repository.
Stars and cloud pattern: procedural. Chart: Manim (MIT); font DejaVu Sans. Blender/bpy GPL, Manim MIT, used as tools only.

## Not done / not verified
- No real cloud map. None was found on Commons by title; a candidate (`Land ocean ice cloud hires.jpg`, clouds baked into the colour image, not a cloud-only layer) returned HTTP 429 twice and I stopped. `--clouds` works but was only tried on a synthetic image.
- Colour map is 3840 px, not 4096 to 8192; the 21600 px original was not requested. No night-lights map.
- NASA's own item page was not opened (host not allowed here); the Commons record is secondary. No legal review; non-US rights not assessed.
- No 1080p render of shot A, no audio, no compositing, no colour grade; no render on any other machine. Shot A at 1280x720 has been looked at by the principal (stills, four frames rendered again; `assets.md` section 7) and judged tested, not accepted for a film. It has not been reviewed by the owner.
- Eevee: only one frame was compared by eye and by mean difference; no full Eevee render.
- The setup snippet was not tested on a truly cold machine (see above). Licence texts of installed packages were not audited.
- Renders are not bit-reproducible across CPUs (Cycles denoiser). The worker committed nothing; the principal committed this folder in `cbbaa8d7` after the checks in `assets.md` section 7.


---

# Earth scene, round 4 (current state, 17 December 2026)

Maker's notes. I built this, so nothing here is a review or an acceptance. The round-3 independent review
(`evidence/earth-ref-stills-review-round3-20261217.md`: R01 to R04 BELOW, R05 and R06 MEETS, 3 high, 13 medium, 8 low defects)
found that its biggest limit was the Cycles volume atmosphere (four times too thick, hard shell top, noise at the terminator).
The principal decided to replace that volume with a deterministic analytic atmosphere pass. That is what round 4 is. No still
of round 4 has had an independent review, and none is accepted for the film.

## Pipeline
1. **Surface pass (Cycles, `earth_scene.py`):** surface, water, night lights, clouds and the Sun disc, with NO atmosphere volume
   (`layers.atmosphere` false), 48 samples plus denoise, written as a scene-linear multilayer OpenEXR (float, no view transform)
   with the Combined, Emission and Diffuse Colour passes (`<name>_0001_surface.exr`).
2. **Atmosphere pass (`atmosphere_pass.py`, numpy):** for every pixel, from the shot file's own geometry (camera position, target,
   up, roll, lens and sensor; Sun direction; planet orientation; WGS 84 flattening handled by scaling planet-local z by 1/(1 - f),
   so heights are stretched by at most 0.34 percent toward the poles) it integrates single scattering along the view ray through a
   spherical shell at real scale. Output per pixel: RGB transmittance T of the view ray, RGB in-scattered radiance S, RGB Sun
   transmittance Ts at the ground point the pixel sees, and a first-order sky-light term. No random numbers: two runs are bit-identical
   (tested). Pixels at the planet's edge are integrated with 4 x 4 rays.
3. **Composite and grade:** `final = (max(Combined - Emission, 0) x Ts + albedo x sky + Emission) x T + S` in linear light,
   then a numpy fog glow (R02 only), then ONE colour pipeline for all six views: Blender's own colour management, view transform
   AgX with the look "AgX - Medium High Contrast" (the look the round-3 review suggested), 8-bit sRGB PNG (`grade_png`). The
   linear composite is kept as `<name>_0001_linear.exr`. `python atmosphere_pass.py SPEC SURFACE.exr OUT_DIR` repeats steps 2 and 3
   without re-rendering Cycles.

The spec key `atmosphere_pass` holds every coefficient; each one is REQUIRED (a missing parameter is refused, nothing defaults),
the volume and the pass cannot both be on, and the pass needs AgX and a perspective camera (`earth_spec.validate_atmosphere_pass`).

## What is modelled, from which source
| Item | Value | Source |
|---|---|---|
| Rayleigh scattering at sea level, R G B | 5.8e-6, 13.5e-6, 33.1e-6 per m (for 680, 550, 440 nm) | Bruneton and Neyret 2008, "Precomputed Atmospheric Scattering" (the values follow Nishita et al. 1993 / Riley et al. 2004) |
| Rayleigh scale height | 8 km | same |
| Rayleigh phase | 3/(16 pi) (1 + cos^2) | standard |
| Mie (aerosol) scattering, extinction, scale height, anisotropy | 21e-6 per m, extinction 1.1 x scattering, 1.2 km, g 0.76 | Bruneton and Neyret 2008 (their extinction = scattering / 0.9) |
| Mie phase | Cornette-Shanks with g | Cornette and Shanks 1992, as in Bruneton and Neyret 2008 |
| Ozone absorption at the peak, R G B | 0.650e-6, 1.881e-6, 0.085e-6 per m; tent profile peaking at 25 km, zero at 10 and 40 km | Bruneton's 2017 reference implementation ("Precomputed Atmospheric Scattering: a New Implementation") |
| Atmosphere top | 100 km, densities tapered to zero by a smoothstep over the top 20 km (no hard shell top; at 80 km the Rayleigh density is already 4.5e-5 of sea level) | taper width is my choice |
| Sun light at each view sample | optical depth to the Sun from a 128 x 512 table over altitude and Sun angle (256 steps per entry), zero where the Sun is below the planet's horizon (planet shadow) | transmittance table of Bruneton and Neyret 2008 |
| Sky light on the ground | first-order sky irradiance on a horizontal surface (hemisphere integral of the single-scattered sky, 24 x 32 directions, 71 Sun angles from cos -0.4 to 1), applied through Cycles' diffuse colour pass | irradiance table of Bruneton and Neyret 2008, first order only |
| Sunlight on the surface | the sunlit part of the Cycles pass multiplied by Ts (reddened and dimmed near the terminator); emission is not | modelled |
| View samples | 32 per ray, spaced quadratically toward the lowest point of the ray (ground hit or tangent point) | my choice; tests check monotone fall-off and no step |

The coefficients above were taken from memory of the published papers and their reference code; I did not re-open the papers in
this environment. They are the widely reused set in physically based sky models.

**Not modelled** (do not claim them): multiple scattering beyond the first-order sky light on the ground (so the sky band itself has
no multiply scattered light, which is why the stratospheric layer reads lavender where photographs read white, see below);
refraction (no flattened or lifted Sun, no lifted horizon); aerosols by region or season; spectral rendering (three wavelengths stand
for R, G and B, which exaggerates hue separation); clouds inside the atmosphere integral (clouds stay a surface layer 1.0015 R up);
noctilucent clouds, airglow; the Sun's angular size in the shadow edge.

## What is art-directed (listed with its value)
| Item | Value |
|---|---|
| Exposure per view (AgX, stops) | R01 -0.4, R02 +3.5, R03 +3.5, R04 -0.3, R05 0.0, R06 -0.3. Day views within 0.4 stops of each other; R05 night 0; the two limb views +3.5 because their surface is night and the Sun is behind or at the limb (the band is the subject, as in the references, which also expose for the band) |
| Look | "AgX - Medium High Contrast", the same for all six |
| Glow (R02) | energy above radiance 3.0 spread by three Gaussians (sigma 0.5, 2 and 8 percent of the image height), strength 3e-5 |
| Lenses | R02 85 mm (was 35), pitch 18.2 deg; R03 50 mm (was 28), pitch 15.5 deg, so the real-scale band is resolved (0.51 and 0.86 km per pixel at the horizon) |
| Night lights in the limb views | off in R02 and R03 (the 10 km texel was magnified about 10 times into "pucks") |
| Clouds | shell 1.0015 R (about 9.6 km), coverage as optical depth alpha = 1 - exp(-3.0 c) (`clouds.density` 3.0), procedural detail noise off (`detail_strength` 0); gamma 1.3, albedo 0.8 unchanged |
| Everything listed as art-directed in the round-3 table below (night-light glow and tint, surface saturation, water roughness, stars) | unchanged |

## Measured, round 4 (1920x1080, 48 samples, 4 CPUs, no GPU, another Manim job running at times)
| Still | Surface pass (s) | Atmosphere pass + grade (s) | Round 3 (s, with the volume) |
|---|---|---|---|
| ref-r01 | 70.1 | 13.8 | 193.7 |
| ref-r02 | 28.0 | 29.3 | 296.5 |
| ref-r03 | 21.4 | 18.1 | 209.3 |
| ref-r04 | 106.6 | 18.8 | 300.2 |
| ref-r05 | 67.2 | 16.9 | 223.0 |
| ref-r06 | 102.6 | 23.7 | 277.6 |
R01 was re-graded from its linear EXR at -0.4 after the render (the queue had started with -0.3); the pass itself was not repeated.
Stills: scratch `final4/`; pairs (reference left): scratch `compare/r0N-round4.jpg`; our stills only: `evidence/earth-ref-stills-contact-round4.jpg`.

Did removing the volume remove the terminator noise? Yes. In R06, in a light-free box of the twilight band (x 1110 to 1180, y 760 to 840),
the band-pass measure the review used (3 px mean minus 31 px mean, blue channel) has standard deviation 0.51 (round 3: 2.74 in the same box),
peak-to-peak 5.7 (19.7). In the review's own box (x 1135 to 1270, y 620 to 810) the figure is now dominated by city lights that sit in it
(4.53), so I report the light-free box instead.

## Status of each round-3 review defect (3 high, 13 medium, 8 low)
High
1. R02 atmosphere 2.5 to 4 times too thick and unlayered: **FIXED for thickness, PARTLY for layering.** Column x 1500: visible band
   (luminance above 2) rows 521 to 701 = 92 km at 0.51 km/px, half maximum 50 km (round 3: about 210 km of blue). The linear model's
   half-maximum thickness with the Sun behind the camera is 10 to 40 km (test). Strata top to bottom: navy, sky blue, pale lavender-white,
   cream, peach, orange-red, dark red, planet: five or six zones (round 3: two). The middle stratum is lavender (186, 189, 228) where the
   reference is white (single scattering and three-wavelength RGB; not tuned away).
2. R03 thickness: **FIXED.** Column x 1000: visible 81 km at 0.86 km/px, half maximum 47 km (round 3: about 200 km); smooth orange to blue.
3. R04 cloud field reads as computer-generated: **PARTLY.** The grain is gone (detail noise off) and the clouds are now white with clear
   gaps (density-driven, no 60 percent veil). The cloud shapes are the same 3840 px derived estimate, so there are still no streets, cirrus
   or fronts, and the density curve gives them firmer, flatter edges: at 100 per cent they read as cut-out white shapes. A new tell, not a cure.
Medium
- R01 red clipping in Arabia: **FIXED** (0 clipped pixels in the frame; round 3: 2,870; maximum luminance 202).
- R01 cloud field lacks synoptic structure and polar cloud: **NOT** (data; the larger maps were refused again, see below).
- R01 no sea ice: **NOT**.
- R02 hard top of the atmosphere: **FIXED** (at x 1500 no step above 1 level per pixel from black into the band; the 100 km top is tapered).
- R02 night-light pucks: **FIXED** (no night lights in the limb views).
- R03 hard top: **FIXED** (same measure, at most 1.6 levels per pixel).
- R03 mottled night surface and light ellipse: **FIXED** (no volume, no night lights; the surface below the limb is black).
- R04 flat ocean: **NOT** (luminance standard deviation 0.44 over x 200 to 400, y 620 to 770; round 3: 0.99 including grain). The pass
  adds a real haze gradient toward the limb, but there is no bathymetry or ocean-colour data.
- R04 grey veil over India: **FIXED** in the sense asked (coverage drives optical depth; thick cloud is white, gaps are clear).
- R06 terminator mottle: **FIXED** (0.51 against 2.74, above).
- R06 cloud shadows far from their clouds: **FIXED by construction** (shell 1.0015 R, about 9.6 km instead of 64 km, so the offset is about
  one seventh); I did not measure the offset in pixels.
- R06 false-cloud confetti: **NOT** (it is in the derived cloud map; no morphological clean-up was made this round).
- R06 hard limb: **PARTLY** (at x 500 the largest one-pixel step is 36 levels, round 3: 89; the limb now has a thin haze).
Low
- R01 2 px bright rim at the top limb: **PARTLY.** The cloud shell no longer stands above the limb, but the atmosphere's limb brightening now
  makes a rim: at x 965, y 96 to 98 the values go (5, 26, 47) to (115, 120, 156), then (99, 117, 147) inward. Real limb brightening, but it
  still reads as a rim.
- R01 orange streak at the right limb: **FIXED** (the warm volume layer is gone; box x 1330 to 1370, y 700 to 780 has red minus blue at most 12, blue-grey).
- R02 red channel clipped across the frame: **PARTLY** (28,680 clipped pixels, round 3: 42,503; red only, in the 10 to 30 px orange-red stratum
  across the width and in the Sun; the reference also clips its band).
- R02 uniform haze on the surface: **CHANGED, NOT FIXED** (the surface below the horizon is now black: no haze, but still no cloud or terrain cue).
- R03 no cloud tops at the horizon: **NOT** (no cloud shell in limb views).
- R05 glow merges city chains: **NOT** (unchanged).
- R05 older DMSP-era night data: **NOT** (data).
- R05 uniform black hemisphere: **PARTLY** (the sunward limb now shows a thin twilight arc from the pass, so the disc separates from space there; land and ocean stay black).

## Maker's verdict per view, round 4 (not a review)
- R01: NEAR. Geometry, geography and colour without clipping; the haze is physical and visible toward the limb; clouds still the weak point.
- R02: NEAR. Real-scale, layered, soft-topped band with an attenuated Sun; lavender middle, no red glare and a grey glow where the reference has
  a red one; the Sun sits 0.8 deg above the limb, so it is not reddened.
- R03: NEAR on gradient and restraint; BELOW the reference's tropospheric orange and cloud strata (no clouds in limb views, lavender stratum).
- R04: BELOW, nearer: no grain or veil, but flat cut-out clouds from 3840 px data and a flat ocean.
- R05: MEETS as before (no clipped pixel, p99.9 luminance 159), now with a twilight arc.
- R06: MEETS, with the mottle gone and a softer limb; confetti remains.

## What still reads as a computer model (100 per cent crops next to the references)
The cloud layer (R01, R04, R06): smooth-edged white shapes with no internal structure and no thin cirrus. The lavender stratum in R02 and R03.
The R02 glow is a neutral grey disc. R03 has no troposphere detail (references show orange cloud tops). The R04 ocean is one flat navy.
The black night surface under the limb views. Stars are invented. Clouds are lit with the ground's Sun transmittance (slightly too warm).

## Data, round 4
One request each, 130 s apart, descriptive User-Agent without personal details: the day map original (21600 px) at 09:13:42Z answered HTTP 429;
the cloud composite original (8192 px) at 09:15:52Z answered HTTP 429. That is the second 429, so I stopped; no other host, mirror or machine.
Nothing larger arrived; no detail was invented. (The `OpenEXR` Python package was installed into the scratch render venv from PyPI to read the
multilayer EXR; it is a tool, not data.)

## Tests
`tests/test_atmosphere_pass.py` (numpy, no Blender): a ray that misses the atmosphere has T = 1 and S = 0; a ground ray is reddened; vertical
transmittance equals exp(-(beta_R H_R + 1.1 beta_M H_M + ozone peak x half width)); the planet shadow gives zero in-scatter; the limb band's
half-maximum thickness is 10 to 40 km (sun behind the camera); no hard top (monotone, no step above 60 km); the Sun-side horizon is at least twice
as red (R/B) as the top of the band; two runs bit-identical; composite formula; camera rays match the spec's target; the spec refuses each of the
18 missing parameters, bad values, the volume together with the pass, and a non-AgX transform; every view uses the real-scale coefficients; clouds
low and without grain; skylight is blue and fades after sunset. Four round-3 checks were rewritten for the new model, none loosened: "every view
has an atmosphere" is now "exactly one of the volume or the pass"; the R02/R03 "warm volume layer present" checks now require Mie and ozone in the
pass; the R04 "opacity at most 0.65" check is now "shell at most 1.002 R, density-driven, no grain" (the shell bound was tightened from 1.003);
the R01 exposure check is unchanged (exposure -0.4 under AgX).

# Earth scene, round 3 (history, 17 December 2026; superseded by round 4 above)

Maker's notes. I built this, so nothing here is a review or an acceptance. History in one paragraph: round 1 built the scene and six stills
(R01 to R04 BELOW the private reference pack, R05 and R06 COMPARABLE, by an independent review); round 2 added a Sun disc, bloom, a warm band, glint and cloud
changes (reviewer: R01 to R04 BELOW, R05 and R06 NEAR, 6 high, 13 medium, 8 low defects); round 3 (this state) changed the atmosphere, clouds, night lights and
exposure again. Reviews: `evidence/earth-ref-stills-review-20261217.md` (round 1) and `evidence/earth-ref-stills-review-round2-20261217.md` (round 2).
No still has had an independent review of the round-3 state, and none is accepted for the film.

## What exists
| File | Purpose |
|---|---|
| `earth_spec.py` | Pure Python (no Blender) shot-spec validator that fails closed (unknown key, wrong type, range, missing data file for a layer that is on), spin maths, planet orientation, WGS 84 constants, camera basis, Sun-disc maths |
| `earth_scene.py` | Blender (bpy) scene builder and renderer driven by a spec; `--still FRAME`, `--frames A B`, `--samples`, `--res`, `--validate-only` |
| `shots/ref-r01.json` .. `ref-r06.json` | Six framings, one per reference attribute; `move-r01.json` (8-frame stability test); `measure-flattening.json` |
| `author_shots.py` | Turns "camera over lon/lat at distance d, Sun over lon/lat" into the vectors the JSON holds; regenerates the six `ref-*` files (the intent and the art-directed numbers live here) |
| `fetch_earth_data.py`, `prepare_earth_data.py`, `derive_cloud_map.py`, `derive_water_mask.py`, `derive_night_soft.py` | Pinned fetch, then derived maps (method in each docstring; `assets.md` sections 8 to 15) |
| `tests/test_scene_spec.py` | 132 tests, no Blender |
| `earth_spin.py` | Older single-shot script (720p test shot A). Left unchanged. `earth_scene.py` is canonical for new shots |
| `evidence/earth-ref-stills-contact.jpg`, `-round2.jpg`, `-round3.jpg` | Contact sheets of OUR stills only (no reference image) |

## Reproduce
```
R=/tmp/claude-0/s/225564268549/scratchpad/render
python3 -I docs/media-studio/render/fetch_earth_data.py $R/data            # 3 pinned downloads (Wikimedia may answer 429)
$R/venv/bin/python docs/media-studio/render/prepare_earth_data.py $R/data   # clouds_map.png, water_mask.png, night_soft.png
python3 docs/media-studio/render/author_shots.py                            # after changing author_shots.py
$R/venv/bin/python docs/media-studio/render/earth_scene.py docs/media-studio/render/shots/ref-r03.json $R/out --data $R/data --still 1
# tests (no Blender):
/tmp/claude-0/s/225564268549/scratchpad/venv/bin/python -m pytest -p no:cacheprovider --basetemp=/tmp/claude-0/s/225564268549/scratchpad/pt-render docs/media-studio/render/tests/test_scene_spec.py
```
Stills: 1920x1080, Cycles CPU, 48 samples (adaptive threshold 0.005), OpenImageDenoise, 8-bit PNG, fixed seed per spec, frame 1.

## Layers and what is modelled versus art-directed (for the claim ledger; the spec key that carries each is named)
| Item | Status | Spec key |
|---|---|---|
| WGS 84 flattening, 23.44 degree axial tilt, west-to-east spin, one Sun direction per shot | modelled | `axis`, fixed constants |
| Geography, land colour, relief shading | data (NASA Blue Marble 3840 px) | `maps.day` |
| Night-light placement | data (NASA night map, 3840 px) | `maps.night` via `night_soft.png` |
| Night-light glow falloff, tint (1.0, 0.80, 0.52), floor, ceiling, gamma, strength | ART-DIRECTED (a core plus 2 px and 6 px Gaussian glow) | `night_lights.*`, `derive_night_soft.py` |
| Night-side fill | none (ambient 0): the dark hemisphere is lit only by emission and by the Sun | `night_lights.ambient` |
| Blue sky layer: single scattering, exponential fall-off with height | modelled (simplified: single scattering, no multiple scattering, no ozone) | `atmosphere.density`, `scale_height`, `rayleigh_rgb` |
| Wavelength-dependent loss along the Sun path (blue lost most, ratio 0.17 : 0.44 : 1.0 for R : G : B, the Rayleigh trend) | modelled ratio, ART-DIRECTED magnitude. Cycles' scatter colour is only an albedo, so the per-channel loss is an absorption volume (coefficient density x (1 - colour)); in round 2 the README wrongly called the scatter colour "extinction" | `atmosphere.absorption` |
| Warm low band (aerosol and troposphere reddening) | ART-DIRECTED stand-in, not a radiative-transfer result | `atmosphere.warm_layer` |
| Scale heights and densities | ART-DIRECTED (real scale height 8.5 km = 0.0013 R; the shell is exaggerated for visibility); R06 uses a much lower density because of sampling noise | `atmosphere.*` |
| Sun disc size 0.53 degrees and radiance E/Omega | modelled; disc colour chosen | `sun_disc` |
| Bloom (compositor Glare, threshold 3.0) | art-directed, on in R02 only | `bloom` |
| Terminator shape (smoothstep on N.S) | modelled shape, widths chosen | `night_lights.terminator_*` |
| Ocean glint: Fresnel-driven rough water (roughness 0.6, specular level 0.05) | modelled (principled microfacet BRDF); roughness and level chosen so the glint is a sheen; water mask is DERIVED from colour, not from a coastline dataset | `water`, `layers.specular` |
| Cloud pattern | data-derived ESTIMATE (composite minus clear map; not NASA's cloud layer); detail noise, gamma, albedo 0.8, opacity are art-directed | `clouds.*` |
| Cloud shell height (1.002 R in R04, 1.01 R default) | exaggerated from about 1.0016 | `clouds.shell_radius` |
| Surface saturation 0.85 and value trim, exposure, view transform, star field | art-directed (stars are invented) | `surface`, `exposure`, `view_transform`, `stars` |
| Limb views carry no cloud shell | choice: an edge-on projected shell reads as a lid or smeared sheet | `layers.clouds` |

## Round 3 diagnoses and changes (what I actually found)
- **R06 mottled patch: my round-2 claim was wrong.** I said 160 samples fixed it. The reviewer measured 0.6 of 255 mean difference between 48 and 160 samples and was right; looking at my own 1080p stills again, the patch was still there. What I found now: the blobs are the denoiser's output on very sparse, bright atmosphere (volume single-scatter) fireflies near the terminator. Rendering with the denoiser off at 96 samples shows blue speckle, not blobs, and 96 and 160 samples did not remove it (adaptive sampling off did not either); a direct-sample clamp did not either; step rate, volume bounces, planet mesh density and the shadow-terminator offset were also tried (mesh 1024 or more did not finish in reasonable time). The noise scales with atmosphere density (density 6 against 22 removed most of it). So R06 now uses a thin atmosphere (density 5) rather than more samples. A faint blue-grey band remains at the terminator in the R06 still.
- **Atmosphere:** added `atmosphere.absorption` (see table). With it the Sun reddens to orange near the limb and the horizon band is orange to white to blue instead of white along about 1,500 px. R02 pure-white pixels (all channels at least 250) fell from 17,797 spread over 1,485 columns to 371 in 22 columns (the Sun itself).
- **R03 edge:** the green-cyan fringe is gone (the edge is now orange to dark brown). The planet edge itself is still a hard step against the bright band: strongest 8 px drop 148 of 255 (200 before). A sharp dark planet against a bright atmospheric layer is what the physics gives; I did not blur it.
- **Clouds:** there is no displacement in the cloud material (the reviewer's "extruded" look came from the cloud shadow cast from a shell 1 percent of a radius above the ground). R04 shell is now 1.002 R, opacity 0.6, finer detail noise; limb views have no cloud shell.
- **Glint and exposure:** roughness 0.6 and specular level 0.05 (R01 and others), exposure -0.5 stops on day views (Lambert with Sun strength 5 gives radiance above 1 for bright albedo), `surface.value` 0.9 in R01. R01 Sahara core now peaks at RGB 219 (255 before), 0 percent of the patch at 250 or above (14 percent before), and the glint region peaks at 213 (255 before).
- **Night lights:** `night_lights.soft` uses a derived radiance map with a falloff and no threshold edge; ambient fill removed (default 0); lights are only added over land.
- Spec keys added: `atmosphere.absorption`, `night_lights.soft`, `render.sphere_segments`, `render.shadow_terminator_offset`, `render.clamp_direct` (the last two and the segments key were diagnostic tools; defaults leave them off).

## Measured, round 3 (1920x1080, 48 samples, 4 CPUs, no GPU; some low-resolution test renders ran at other times)
| Still | Samples | Seconds |
|---|---|---|
| ref-r01 | 48 | 193.7 |
| ref-r02 | 48 | 296.5 |
| ref-r03 | 48 | 209.3 |
| ref-r04 | 48 | 300.2 |
| ref-r05 | 48 | 223.0 |
| ref-r06 | 48 | 277.6 |
Pairs (reference left; the references stay private and outside the repository): scratch `compare/r0N-round3.jpg`, earlier rounds `r0N-round1.jpg`, `r0N-round2.jpg`. Stills: scratch `final3/`. Our stills only: `evidence/earth-ref-stills-contact-round3.jpg`.

## Status of each round-2 review defect (6 high, 13 medium, 8 low)
High
1. R01 glint reads as a lamp: **FIXED** (no disc; rough Fresnel water; region peak 213, 255 before; exposure -0.5).
2. R01 cloud look cheap: **PARTLY** (grey tones and shadows, fewer blown whites; still soft blotches with little fine structure because the source is 3840 px and no higher-resolution map could be fetched).
3. R02 blown horizon along 1,500 px: **FIXED** (371 pure-white pixels in 22 columns, the Sun only).
4. R02 cloud streak like a lid: **FIXED** (no cloud shell in limb views).
5. R03 hard fringed edge: **PARTLY** (green-cyan fringe gone, edge is orange to dark; the step is still 148 of 255 in 8 px because a dark planet meets a bright band).
6. R04 blobby extruded clouds: **PARTLY** (shell 1.002, opacity 0.6, no dark under-edge seen; still soft and low-resolution at this magnification).
Medium
- R01 desert overexposure: **FIXED** (core 219, no pixel at 250 or above in the patch). R01 dark coastline halo: **NOT** (not diagnosed; likely in the source map).
- R02 green-white blobs on the night surface: **NOT** (they are data lights stretched by grazing view; softer now, still there). R02 no lower-atmosphere colour: **FIXED** (orange to cream band under blue).
- R03 smeared limb cloud sheet: **FIXED** (no cloud shell). R03 gradient short of warm colours: **FIXED** (orange base, blue above; narrower than the reference).
- R04 glint at the bottom: **FIXED** (gone at roughness 0.6 and exposure -0.5). R04 low-resolution cloud over India: **NOT** (source limit).
- R05 lit night-side land: **FIXED** (ambient 0; land mean 8 against 22 before) and R05 cut-out land shapes: **NOT** (land and ocean are both black now, by the same decision).
- R06 flat decal lights: **FIXED** (derived radiance map with falloff; the Nile glows rather than a stroke). R06 blue-grey tint in the transition band: **PARTLY** (thin atmosphere, much less; faint speckle remains). R06 daylight albedo on the night side: **FIXED**.
Low
- R01 salmon limb sliver, teal lakes: **NOT**. R02 grey glow under the Sun: **NOT checked**. R03 green spot on the surface: **NOT checked** (a small light remains near the lower edge).
- R04 star field visible beside a lit planet: **NOT** (a stylistic choice kept, stars are invented).
- R05 Cairo/delta lights clipping: **FIXED** (no pixel at 250 or above; the soft map and AgX). R05 sparse Indo-Gangetic dots: **PARTLY** (a continuous glow now; resolution limit remains).
- R06 blurred cloud blob at the bottom edge: **NOT**.

## Maker's verdict per view, round 3 (not a review; nothing is ABOVE its reference)
- R01: NEAR to COMPARABLE on geometry, glint and colour; BELOW on cloud fine structure.
- R02: COMPARABLE on layering and the Sun; BELOW on brightness and thickness of the layers and the missing red glare.
- R03: NEAR; a real orange-to-blue gradient, thinner than the reference.
- R04: BELOW, nearer (source resolution).
- R05: COMPARABLE on restraint and placement; composite character still depends on a label.
- R06: NEAR; separation and lights good, faint speckle at the terminator, day side still pale.

## Stability and render capacity (measured in round 2 on the R01 framing; not repeated in round 3)
8 consecutive frames, 1 degree per frame, 48 samples, fixed seed: mean 208.8 s per frame (196.7 to 264.1). Consecutive frames differ by 19.7 (mean absolute, 8-bit, disc pixels), the same frame
with two seeds by 2.43, so noise is about one eighth of the motion at this speed and about equal to it at a film's slow 0.1 to 0.3 degrees per frame. Second difference 1.64 times the first
(does not separate noise from motion). Fixed seed plus denoise was not shown to remove flicker; I did not test more samples on this framing. CPU hours for 60 s (1440 frames):
83.5 h at 48 samples (about 167 h at 96, linear scaling assumed). Round 3 found that atmosphere noise near the terminator is not removed by 160 samples, so a terminator or limb shot needs the thin-atmosphere settings, not more samples.
Round 3 changed the exposure and sky of the R01 framing, so these numbers are indicative only. No GPU job was run.

## Flattening measured from a rendered frame
`shots/measure-flattening.json`: orthographic camera, tilt 0, spin axis vertical, film transparent, 1920x1080, 4 samples, no other layers. The summed alpha along the central
column and row gives a polar extent of 957.00 px and an equatorial extent of 959.75 px: ratio 0.99714. The scene's WGS 84 value is 1 - 1/298.257223563 = 0.99665. The 0.0005 difference
is half a pixel and within what a 512-segment mesh silhouette and 8-bit alpha can resolve, so the frame confirms the flattening is applied (a sphere would read 1.0000) but cannot
discriminate to better than about 1/200.


## Not done / refused
- 8k day map and a real cloud layer: not obtained (Wikimedia 429 at 07:37:09Z and 07:38:44Z, plus round 1 and 2 attempts; NASA image hosts refused). The cloud layer is still the derived estimate.
- No fresh independent review of the round-3 stills. No polar data, red glare or lens streaks, refraction, or multiple scattering. No GPU or paid call. No hardened test that the 1080p stills are free of the R06 terminator speckle.
- Mesh density above 512 segments was not usable (scene build did not finish in a reasonable time). The dark coastline halo in R01 was not diagnosed.
