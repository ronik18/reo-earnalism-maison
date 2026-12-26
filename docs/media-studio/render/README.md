# Deterministic render lane (package D4)

**Status 2026-12-17 (round 8g, below: the current 1080 plate set PL-1 and PL-3 to PL-12, with PL-4, PL-5, PL-11 and PL-12 re-rendered, no look change, and the 3840 needs; round 8f, below: the R02 forward-scattered column did not meet every target, so R02 goes to the owner; the capped water mask did not hold PL-10's Siberia box; the PL-13 ice proof was not fit and PL-13's shot file is back to its delivered plate; round 8e before it; latest first: the four limb views R02, R03, PL-7, PL-8 are in "Earth scene, round 8: limb views" below; every other view is in "Earth scene, round 7", then round 6; rounds 6 and 7 use NASA maps, the dataset lines in this header are round 4):** the Earth scene is a reusable module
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
# NASA maps (about 28 MB, kept out of git; checks pinned sha256 and sizes, exits 1 on mismatch), then the 8192 copy
python3 -I docs/media-studio/render/fetch_earth_map.py $R/tex
$R/venv/bin/python -I docs/media-studio/render/derive_day_8k.py $R/tex/world.200401.3x21600x10800.jpg $R/data6/day_8192.png   # then derive_water_mask.py, derive_night_soft.py (prepare_earth_data.py runs all three)
# Shot A (frames then encode). Without --map the Earth is procedural noise.
$R/venv/bin/python docs/media-studio/render/earth_spin.py $R/frames --map $R/data6/day_8192.png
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

# Earth scene, round 13 (24 December 2026): PL-7 at the plan's 20 degree lens

Maker's notes, not a review. The reference check of master `0db88f85` judged R-ref-R02 BELOW on shots 23 and 56: the plate was drawn
through round 10's 10 degree field, the plan's PL-7 row says 20 degrees and the row is judged through the plan's lens. Round 13
(`author_shots.py`, `r13_pl07`; `shots/pl-07.json`) is round 12's model with `vfov` 20, pitch 18.82 (limb still at 45 per cent of the
height), the Sun straight ahead (azimuth 270) instead of 4 degrees to the right, and exposure 2.0 instead of 1.0. Two proof rounds were
made at 960 and 1920 (not in git): round one (lens only) kept the thickness but its layers were muted left of the Sun; round two's
second spec passed the independent reviewer's check of the still. PL-8 is unchanged.

Reproduce: `python author_shots.py` writes the shot files (only `pl-07.json` differs from round 12); then
`EARTH_DATA_DIR=DATA python earth_scene.py shots/pl-07.json OUT --data DATA --still 1 --res 3840 2160`. The 4K plate is in
`production/audiovisual/earth-stops/media/limb-round13-4k/`; the round 12 plate is kept in `limb-round12-4k/`.

Tests updated to round 13: `test_plates.py` (PL-7 lens, pitch, Sun, subsolar point, 1.33 px per km) and one tolerance in
`test_round12.py` (the sampled sky is now nearer the disc).

# Earth scene, round 12 (18 December 2026, from 05:55 UTC)

Maker's notes, not a review; the independent reviewer judges. They follow `evidence/attr-review-r02-r03-round11-20261218.md` and the
principal's rulings (`decisions.jsonl`, kind `attr_review_round11`). A proof or plate passing my own measures is not a shot accepted.
Scratch outputs are in `r12/` (not in git). In the repo there is only the sheet `evidence/pl07-round12-sheet-20261218.jpg` (lane renders
only, sha256 `a2a76c00…a95a8`) and these numbers.

## PL-7 (job A, 05:55 to 06:16 UTC)

Everything the round 11 review passed is kept. Three new optional keys are added; each is absent in every other shot and leaves the round
11 behaviour unchanged bit for bit. Two checks show this. `tests/test_round12.py` covers the keys. Re-compositing the round 11 960 proof
spec with this code reproduced its PNG (sha256 `862ddef9…dbc74`) and its linear EXR (max abs diff 0.0). The Rayleigh scale height (L3),
the two-sided aerosol key and the Sun geometry are not changed.

- **M1: `limb_atmosphere.glare_halo_colour_from_disc`.** The Moffat halo and the column under the Sun (`sun_column`) take the whole drawn
  disc's chromaticity (`disc_chromaticity`, flux-weighted over every Sun pixel), as the glare core already did. Before, they took the
  lowest quarter's colour (`base_chromaticity`). It is a re-composite only. Luminance is unchanged; only the colour changes. The key needs
  `glare_core_colour_from_disc`.
- **M2: cover found, so the disc is occulted; `limb_atmosphere.sun_cloud_occlusion`.**
  - Sampled along the Sun's own rays (the straight pixel rays `sun_layer` integrates; scratch tool `r12/tools/a2_cloud.py`), with the
    pass's own cloud formula (`atmosphere_pass.CloudCover`, 2048 map). Results from the round 11 960 proof:
    - 63 of the 306 Sun pixels have their tangent point below the 9.57 km shell (tangents 7.6 to 9.6 km). They carry 9.4 per cent of the
      disc's luminance.
    - Their camera-side shell crossings lie at about 6.0 to 6.1 N, 20.7 to 21.7 E. Cover alpha there is 0 to 0.27 (mean 0.22).
    - The far-side crossings lie at about 6.0 to 6.2 N, 18.9 to 20.0 E, with alpha up to 0.63.
    - Not clear, so M2 stays open and is fixed.
  - The fix: each Sun sample ray whose tangent lies below the shell is multiplied by (1 - alpha) at both of its crossings. This uses the
    same map and formula that end the view rays at the shell elsewhere in the frame. It is applied before the bloom, glare and column are
    made from the Sun layer.
  - The far crossing is behind the tangent point. The pass draws no cloud there for view rays. The Sun's light still crosses it, so it
    is counted.
  - Effect: the disc loses 6.0 per cent of its flux, all of it from the reddest rows. The lowest rows' own colour is unchanged (Sun
    layer G/R 0.263, B/R 0.001, at about 7.6 km against the review's 0.26 and 0.02 or less).
- **L2: `atmosphere_pass.dither_blue_noise`** (needs `dither_8bit`).
  - The 8-bit export uses a 64 x 64 blue-noise threshold instead of the 8 x 8 Bayer one. The threshold comes from Ulichney's
    void-and-cluster method with a fixed seed: deterministic, every rank used once, built in under a second.
  - The 16-bit display image is kept beside the PNG as `<name>_0001_display16.png`. Decoding it as Blender does (float32) and dithering
    reproduces the PNG exactly. The scene-linear EXR stays the master.
  - The cache key ignores the new key, so the limb tables are not rebuilt.
  - Same 16-bit image, dark glow (rows 0 to 160, x 560 to 800), red-channel quantisation residual:

    | measure | Bayer (before) | blue noise (after) |
    |---|---|---|
    | spectral peak / mean | 13,993 | 50 |
    | autocorrelation at lag 8 | 0.60 | 0.00 |
    | residual energy below 1/8 cycle per px | 1.08 % | 1.30 % |
    | 8 x 8-mean residual sd | 0.026 codes | 0.029 codes |
    | exact-black share | 22.6 % | 22.6 % |

    The gain-8 crops are on the sheet.

**A5. Measures at 960 x 540, by the reviewer's rules.** Round 11 is the 960 proof the review passed. Round 12 is a re-composite on the same
surface pass. The halo is the scene-linear colour 2 to 3 deg above the Sun, where only glare lies.

| measure | round 11 | round 12 | review |
|---|---|---|---|
| disc centre G/R, B/R | 0.525, 0.220 | 0.534, 0.227 | 0.50-0.56, 0.18-0.26 |
| lower rim | 0.361, 0.065 | 0.397, 0.091 (A1 alone: 0.363, 0.066) | 0.34-0.36, 0.05-0.06 (bloom-dominated) |
| top rim | 0.644, 0.396 | 0.648, 0.401 | 0.64-0.65, 0.39-0.46 |
| halo, 2 / 2.5 / 3 deg above | 0.290 / 0.289 / 0.289, B/R 0.01 | 0.517 / 0.516 / 0.516, B/R 0.22 | target about 0.5, 0.2 |
| halo, display | (60,26,0) to (23,7,0) | (48,28,9) to (17,7,1), hue 30 to 22 | yellow-orange |
| top steepness per H (x 100 to 500) | 1.56, 1.57, 1.61, 1.63, 1.75 | 1.56, 1.56, 1.61, 1.63, 1.76 | R02 1.19-1.38 |
| extrema per column | 1 (all five) | 1 (all five) | R02 0-1 |
| clipped px, all / any channel >= 250 | 899 / 2048 | 883 / 1614 | |
| exact-black share | 19.5 % | 22.7 % | |

What changed and why:
- **Lower rim.** It moves from G/R 0.361 to 0.397. The cause is M2, not M1: A1 alone reads 0.363. The occluded lowest rows give less
  light, so the bloom from the paler rows above takes a larger share of the rim pixels. The disc's own colour by tangent height is
  unchanged (above). I read this as the requested correction, not a regression, and rendered on that reading. The reviewer may judge it
  otherwise.
- **Exact-black share.** It rises from 19.5 to 22.7 per cent. The cause is A1: the halo's luminance is unchanged, but it now carries less
  red far from the Sun, so more faint pixels fall to zero in all three channels. The dither does not cause it (both thresholds give 22.6
  per cent on the same image).

**The one 1920 x 1080 PL-7 render** (`shots/pl-07.json` as authored, `r12/run/pl07_1080`, nice 19):
- Run: 06:03:50 to 06:12:32 UTC, 522 s wall (surface pass 193 s).
- Hashes:
  - PNG sha256 `6927b51438434436295aff107ebca05961592b21939c3aae70d7c43b6635de96`
  - linear EXR sha256 `a2e83e41ced65ea88562473cf6553fc4d5175b73b976d6e54b7b63564bc28e22`
  - 16-bit display master sha256 `fec2b1455802e62191e08edf6709117f4b5ac7c1fb39c4681035da0b5e6a24a2`
- Same measures at 1080:
  - Sun centroid (1366.2, 564.8), disc rows 554 to 579.
  - Centre 0.541 / 0.236; lower rim 0.389 / 0.086; top rim 0.655 / 0.414.
  - Halo 0.517 / 0.220 at 2 deg and 0.516 / 0.217 at 3 deg; display (47,28,9) to (17,7,1).
  - Top steepness 1.56, 1.59, 1.63, 1.67, 1.76 per H at x 200 to 1000; 1 extremum per column.
  - Clipped 3,497 px with all channels at or above 250, and 6,400 with any (round 10 at 1080: 8,522 all).
  - Exact black 22.7 per cent.
- No 4K was rendered.

Files changed:
- `limb_spec.py`: two keys and their checks.
- `limb_atmosphere.py`: `sun_cloud_occluder`, the `sun_layer` hook, the halo and column colour, the cache key.
- `earth_spec.py` and `atmosphere_pass.py`: `dither_blue_noise`, `blue_noise_matrix`, `dither_to_8bit_blue`, the master in `grade_png`.
- `author_shots.py`: the round 12 block.
- `shots/pl-07.json`.
- `tests/test_round12.py` (new, 8 tests).
- `tests/test_plates.py`: the PL-7 notes say round 12.
- `tests/test_limb_round8.py`: the cloud-free small specs drop the occlusion key along with the shell.

Every other shot file is byte-identical. `shots/ref-r04-close.json` is unchanged (sha256 `94bb357f…19d45`). Suite: 404 passed, 17 skipped.

## PL-8 (job B, 06:19 to 06:35 UTC): one different-mechanism proof, NOT converged, stopped after one of two renders

**Mechanism.** Cloud tops with height inside the limb integrator. This is the existing optional key `limb_atmosphere.cloud_tops` (round
8; `LimbAtmosphere.top_height`, `cloud_hit`, `cloud_radiance`, `integrate_ch`); round 12 added no code for it.
- Along every view ray, the cover of the lane's cloud map (the 2048 NASA cloud_combined, read by `CloudCover`) at the ray's ground track
  becomes an opaque heightfield.
- A ray that meets the heightfield ends there. It carries the air in front of the cloud, plus the cloud's own radiance:
  - Lambert on the heightfield normal;
  - lit by the model's refracted, transmitted sunlight, so a top in Earth's shadow gets no direct light;
  - self-shadowed toward the Sun;
  - plus the multiple-scattering field.
- Absent, nothing changes. No shot file sets it; the round 8 tests (`tests/test_limb_structure.py`) cover the absent path. The limb
  table cache key ignores it.
- `shots/pl-08.json` is not changed, because the proof did not converge. The proof spec is built in scratch (`r12/tools/mk12.py`).
  PL-7 is not touched.

**The cover-to-top-height curve is a MODEL, not measured cloud heights.** I name it the cover-power top-height curve:
top = base + (top_max − base) x ((c − c_min) / (1 − c_min))^power, where c is the lane's cloud cover, with base 1 km, top_max 16 km,
c_min 0.2 and power 1.5. These values are FROM MEMORY and are not checked against a primary source:
- tropical deep convection tops reach about 15 to 17 km, near the tropical tropopause;
- ordinary low cloud tops are 1 to 3 km.

The curve also assumes that the brightest, most opaque cover is the tallest, which is often untrue (bright low stratocumulus).
Albedo 0.8, step 2 km, normal 10 km, shadow 8 x 10 km, edge 1 km.

**Framing (B2), from geometry.**
- The round 11 heading (90 deg) looks over a nearly clear Arabian Sea in the cloud map: tangent track 2 to 7 N, 59 to 60 E, mean cover
  0.05 to 0.17, the tallest model top 5 km.
- A heading scan from the same camera point (`r12/tools/scan8.py`) finds cloud on the eastern side only at heading 100 to 110. At 110, 83
  per cent of the lines of sight meet cover above 0.6, over the equatorial Indian Ocean near 2 S 58 E.
- Heading 110 is still eastward. The Sun stays 1.0 deg below the hard horizon, as reviewed, and is put 10 deg of azimuth to the LEFT of
  the heading, just outside the frame.
- The band's brightness then falls along the limb from the Sun's azimuth alone. No gradient is painted.

**Probes before rendering (not renders).** One ray per row on the reviewer's five rotated columns, the reviewer's layering rule, scene
linear (`r12/tools/probe8.py`). Without cloud tops the probe reproduces round 11 (1 extremum per column). Results with cloud tops:

| probe | extrema per column (x 300 / 400 / 480 / 560 / 660) |
|---|---|
| heading 90, 100, 105 or 110; Sun 1.0, 0.5, 0.0 or −0.5 to −1.0 deg (above); azimuth 0, −10 or −14 deg | 1 / 1 / 1 / 1 / 1 in every case |
| an added single-scattering cloud-top lobe (Henyey-Greenstein g 0.85, from memory) | 1 everywhere; the lobe is zero, because the visible tops are self-shadowed or below their own sunrise |
| cloud radiance x 10 (diagnostic only, unphysical) | 1 everywhere |
| cloud radiance x 100 (diagnostic only, unphysical) | heading 105: 4 / 1 / 3 / 1 / 3; heading 110: 1 / 1 / 3 / 1 / 3 |

Why it stays at 1. The rays below the cloud-top line end on tops that lie 0 to 450 km toward the camera from the tangent point. There the
Sun is 1.6 to 5 deg below the horizon (`r12/tools/hits.py`). Those tops are in Earth's shadow, and the physics correctly makes them dark,
at 1e-3 to 5e-3 of the band's peak. So each column has the band's maximum, a step down at the silhouette, and a monotonic fall into dark
cloud: no bright layer below a dark gap.

**Proof 1** (`r12/run/p8_b1`, 960 x 540, full render at nice 19, 06:25:50 to 06:31:07 UTC, 324 s):
- PNG sha256 `84721155d3fce14c0701b008fea7f6d42f9b9e4821333594383f23a5c44fe787`
- linear EXR sha256 `7c6785525385b632acdff79dcb4dd7aa202fc7d7599e2fbf2ec771a49bdf3f2b`

| measure (reviewer's rules) | round 11 iteration 1 | round 12 proof 1 | target |
|---|---|---|---|
| extrema per column, display (x 300 / 400 / 480 / 560 / 660) | 1 / 1 / 1 / 1 / 1 | 1 / 1 / 1 / 1 / 1 | 2 to 4 on a clear majority |
| extrema, scene-linear | 1 | 1 / 1 / 1 / 1 / 1 | |
| top steepness per H | 1.77 to 1.83 | 1.67 to 1.83 | |
| silhouette contrast along the limb, rotated rows 300 / 304 / 308 (min / max L over x 260 to 740) | none | 40 / 112, 33 / 94, 18 / 71 (2.8 to 3.9x) | dark gap |
| band peak L along the limb, x 80 / 280 / 480 / 680 / 880 | 161 / 183 / 195 / 183 / 161 | 191 / 171 / 147 / 122 / 96 (2.0x) | 3 to 4x |
| warm layer (x 480) | orange 2.2 to 14.1 km, sat 0.76 | red 0 to 0.7, orange 1.5 to 9.7 km, sat 0.71 | |
| exact-black share | 76.2 % | 76.7 % | far lower |

What the proof shows (sheet `evidence/pl08-round12-sheet-20261218.jpg`, lane renders only, sha256 `490c1f05…8d6da`):
- The cloud tops cut into the bottom of the band as dark brown silhouettes that change along the limb.
- They are smooth, rounded mounds about 20 to 60 px wide. This is the 2048 map's 20 km texels, interpolated.
- They read as a mountain range, not as cloud. I judge that an artificial look in its own right.
- Nothing bright lies below them, so the layer count does not change.
- The along-limb fall is real, but 2.0x, not 3 to 4x.
- No outline or neon halo was added; the limb stays thin.

**Stopped after one proof.** The probes show that the second proof (another depression, azimuth or heading) would repeat a failing
approach. The only change that reaches 2 to 4 extrema is a cloud brightness about 100 times what the physics gives, and that is not a
correction.

**My honest view on the shot (for the principal and the owner, not decided here).**
1. **Route I recommend: the NASA photograph.** R03's "sophisticated twilight gradients" come from lit and shadowed real cloud structure
   at 10 to 17 km and below, seen at a resolution no global 2D cloud map supplies. An astronaut photograph of a twilight limb from NASA's
   public Earth-observation collection would carry them honestly. Owner section A's checks of bytes, provenance, attribution and usage
   conditions apply, and the frame would be credited as a photograph, not as a render.
2. **A procedural route exists, but it is engineering, not a proof:**
   - volumetric cloud in the integrator, light scattered through and around the tops, not an opaque heightfield;
   - a cloud field finer than about 5 km (the 8192 composite is the lane's finest; it is a derived composite, not NASA's cloud layer);
   - a Sun high enough that the tops at the tangent are lit. That makes the shot a sunset seen from beside it, not a twilight, which is a
     story change for the owner.

   Even then the structure would be modelled, not observed.
3. **Not recommended:** painting the gap or a gradient, or raising the cloud brightness. Both would lower the honesty bar.

Files: no lane code or shot file changed in job B. Scratch tools in `r12/tools/` (`mk12.py`, `probe8.py`, `track8.py`, `scan8.py`,
`hits.py`, `prof1.py`, `exp_gain.py`, `exp_dep.py`, `exp_ss.py`, `exp_ss_hits.py`); the sheet; this section.

---

# Earth scene, round 11: PL-7 and PL-8 after the round 10 attribute review, proofs only (18 December 2026, 05:13 to 05:40 UTC)

Maker's notes, not a review; the independent reviewer judges. Follows `evidence/attr-review-r02-r03-round10-20261218.md` (H1, M1, M2,
L1, L2 and the R03 rows). Proofs only, at 960 x 540; no 1080 or 4K plate was rendered. Scratch outputs in `r11/` (not in git). Measures:
the reviewer's round 10 layering rule re-implemented on my outputs (`r11/tools/layers.py`; it reads no reference), scene-linear colours
read from the linear EXR. Check first: re-compositing the round 10 caches with the lane's own `finish()` steps reproduced the PL-8 proof
bit for bit, and the PL-7 1080 surface box-reduced to 960 reproduced the reviewer's numbers (Sun centre G/R 0.91, B/R 0.98; top rim
B/R 1.39; lower rim B/R 0.39; top steepness 3.0 to 3.2 per H).

**H1, PL-7 Sun colour: the stated cause is not the cause.** The Sun disc IS dimmed and coloured per wavelength along its own line of sight
(`limb_atmosphere.sun_layer` integrates each sample ray's spectral transmittance, 24 wavelengths, the air model's own coefficients), and
the glare is computed from that transmitted Sun. At the disc centre the transmittance is 0.11 (and 32, 128 or 512 march steps give the same
colour). What sets the colour is ozone: along a straight tangent ray the slant optical depths at 436 / 547 / 617 / 686 nm are, at 19.2 km
(the centre at 0.3 deg), Rayleigh 1.76 / 0.71 / 0.44 / 0.29 and ozone (Chappuis band) 0.04 / 1.14 / 1.33 / 0.35. Ozone takes green and red,
not blue, so it cancels the Rayleigh reddening: Rayleigh alone gives G/R 0.70, B/R 0.26 (the review's 0.18 at 17.5 km is this Rayleigh-only
figure; mine is 0.19 there), with ozone 0.89, 0.92. The review's "less once ozone is counted" has the sign reversed. The top of the disc
(about 25 km) measures B/R 1.51 in the Sun layer itself, before any bloom: ozone exceeds the Rayleigh differential there, so transmitted
sunlight is bluer than the Sun (the physics of the turquoise fringe of total lunar eclipses). Not dispersion (the model's refraction has
one bending value for every wavelength) and not a sign error. The bloom then mixes the blue top into the lower rim (Sun layer B/R 0.18 at
the lowest rows, 0.39 in the composite). A tropical ozone profile (peak 26 km, sigma 5.5 km, 260 DU) barely changes this (slant ozone 1.11
at 547 nm at 19.2 km): the slant column comes from the layer above the tangent. Refraction lowers the true path below the apparent ray by
about delta x sqrt(R H / 2 pi) = 0.17 km at 19 km and 0.3 km at 14 km, a 2 to 4 per cent change of the Rayleigh depth; not added.
So a red Sun from orbit is one whose light crosses the air below about 15 km. **Change: the Sun's geometric centre on the hard horizon
(0.0 deg; round 10: 0.3 deg above).** Refraction lifts the whole disc clear of the limb (no disc pixel hidden; at 1080 the disc spans rows
554 to 579, tangent 16.7 to 7.5 km, the hard horizon at row 599.5). Sun layer alone at 1080 by centre elevation: 0.3 deg G/R 0.91 B/R 0.97,
0.1 deg 0.66 / 0.39, 0.05 deg 0.61 / 0.31, 0.0 deg 0.53 / 0.20.

**M1, PL-7 step top: cause (a), the thin Junge layer.** In scene-linear light at x 600 (1080) the band rises from 0.066 at 24.6 km to 0.434
at 19 km (x 6.6 in 5 km) under a near-flat 25 to 30 km run: the forward-scattering slab of the round 10 layer (symmetric Gaussian, sigma
1.5 km). Its top steepness is 3.7 to 5.1 per H in linear light against 3.1 to 3.3 in the display, so the tone curve compresses the step, it
does not make it. Tone alone, on the round 10 render (960): AgX at exposure 0 and -1 gives 4.1 to 4.5 and 4.6 to 5.6 per H, the hue-keeping
max_rgb_shoulder 3.5 to 4.9; none removes it. The near-uniform pale 11 to 22 km is AgX's shoulder (display L 154 to 201 over a linear
range of 2.7). **Change: a two-sided layer, new optional key `limb_atmosphere.strat_sigma_upper_km`** (limb_spec.py, limb_atmosphere.py):
sigma 1.5 km below the 20.5 km centre (the sharp base at the tropopause, kept from round 10) and 4.5 km above it (background aerosol thins
gradually with height over several km; the value is from my reading of SAGE-era background profiles, not fitted to a dataset, and is
stated as such), normalised so the vertical optical depth stays 0.005 at 550 nm. Absent, the layer is the symmetric round 10 layer bit
for bit (tested). With it alone (PL-7, Sun 0.3 deg): top steepness 1.5 to 2.0 per H, extrema still 1 per column.

**PL-7 proof (iteration 2, a full 960 x 540 render `r11/run/r7_s00`, which matches the iteration 1 re-composite to the reported digits):**

| measure | round 10 (960 equivalent) | round 11 | review's pass number or reference |
|---|---|---|---|
| Sun centre, scene-linear G/R, B/R | 0.91, 0.98 | **0.525, 0.220** | <= 0.65, <= 0.25 |
| lower rim / top rim, B/R | 0.39 / 1.39 | **0.065 / 0.40** | lower rim redder than the centre |
| glow 2 / 2.5 / 3 deg above the Sun, display | (104,74,42) to (46,30,14), hue 30 | (60,26,0), (37,14,0), (23,7,0), hue 26 to 17, sat 1.0 | orange to red |
| glow 2 to 3 deg along the band (left / right) | neutral blue-white | orange (185,151,109) hue 33 sat 0.41 / neutral | |
| top steepness per H (5 columns) | 3.0 to 3.2 | 1.56 to 1.75 | R02 1.2 to 1.4 |
| extrema per column | 1 | 1 | R02 0 to 1 |
| clipped px, all channels / any >= 250 (960) | 2120 / 3134 | 898 / 2048 | (L1) |
| glow column above the Sun, longest run of equal codes | 16 px (no dither) | 10 px (ordered dither) | (L2) |

L1: the dimmer, redder Sun (disc energy x 0.32) cuts the clipped area by 58 per cent. L2: PL-7 is now written through the lane's existing
ordered 8-bit dither (`atmosphere_pass.dither_8bit`); a 10-bit or 16-bit master would remove the posterisation risk entirely. Caveats: the
drawn Sun ignores the cloud shell (9.6 km); the disc's lowest rows now cross 7.5 to 9.6 km, where real cloud on that tangent would hide
part of it. The steepness is still above R02's range; I did not tune the upper sigma to reach it.

**PL-8.** Re-tone of the round 10 linear EXR (no render), the existing hue- and saturation-keeping `max_rgb_shoulder` (toe 1.3, white
0.95, blue saturation 1.0): exposure 0.5 / 1.5 / 2.5 gives orange 2.2 to 14.1 km, white 14.9 to 17.8 km, warm saturation 0.78 (AgX +2:
0.69), peak L 181 / 220 / 239, along-limb contrast 1.33 / 1.17 / 1.07 (AgX 1.09); still 1 extremum per column and the top steepness rises to
4.7 to 6.1 per H: the same thin-layer step as PL-7. Iteration 1 (two-sided layer, Sun 1.0 deg as reviewed, max_rgb_shoulder exposure 1.0,
re-composite on the round 10 surface pass, `r11/p8/up45_mrs_e1.0.png`): red 0 to 1.5 km, orange 2.2 to 14.1 (warm saturation 0.76),
white 14.9 to 17.1, blue above; peak L 196; along-limb contrast 1.21; top steepness 1.77 to 1.83 per H (R03 2.0 to 3.1); 1 extremum per
column (R03 2 to 4); 76 per cent exact black. Iteration 2 (a 960 render, Sun 2.5 deg below, `r11/run/r8_s25`): orange 1.5 to 11.9 km,
warm saturation 0.68, a pink-white 12.6 to 19.3 km zone, 1 extremum, contrast 1.25: no gain. Two iterations: PL-8 stops here. Measured
cause of what remains: the warm layers are lit only through long, low tangent paths and sit about 1.5 stops under the 15 to 20 km layer
in scene-linear light at any of these depressions, and the model's layers are horizontally uniform, so a column has one maximum. The
review's 2 to 4 extrema and cloud-top structure need tropospheric structure seen edge-on: the existing `cloud_tops` key would add it at a
cost I did not measure, but its heights come from cover through a documented curve, not from measured cloud-top heights, so it would be
art-directed structure. M2: the ground under the limb is not zero in the model (linear 1e-3 just under the limb falling to 1e-7, the
twilight sky's light); 31.6 per cent of pixels are exactly 0 in linear (space, which the model gives no airglow: not modelled), the rest
of the black is the display's quantisation. A toe-free curve with dither would show the twilight under the limb as a few code values;
airglow from 400 km is far below this exposure and I recommend not adding any.

Files: `limb_spec.py` (optional key and its checks), `limb_atmosphere.py` (`LimbAtmosphere.__init__` coefficient, `strat`),
`author_shots.py` (round 11 block), `shots/pl-07.json` (Sun 0.0 deg, two-sided layer, dither), `shots/pl-08.json` (Sun 1.0 deg, two-sided
layer, max_rgb_shoulder at exposure 1.0), `tests/test_round11.py` (new), `tests/test_plates.py` (PL-7 and PL-8 geometry), this section.
Every other shot file is byte-identical; no tone code changed, so R01, R05, R06 and the clips are untouched.

---

# Earth scene, round 10: R04 close view on the 8192 composite, PL-7 and PL-8 at a longer lens (18 December 2026, 04:14 to 05:00 UTC)

Maker's notes, not a review; an independent reviewer judges the result. Scratch outputs in `r10/` (not in git).

**R04 close view.** The derived 8192 cloud composite (`clouds_composite_8192.png`, sha256 `edf908c0…3f09`, 8192 x 4096, 8-bit grey)
was checked against the 2048 map: box-reduced, correlation 0.998 at zero longitude shift (180 deg roll 0.12, north-south flip 0.19), so
the left edge is -180 and north is up, as `clouds_8k` requires. A 480 x 270 proof of the committed `ref-r04-close.json` (round 9 view
over the Arabian Sea) kept the framing (planet-mask overlap with R04 0.83 as predicted; analytic mask against the render 0.991) but lay
under the heaviest cover of the map. Turning the view about the spin axis changes no framing or lighting geometry, so the longitude
was chosen by the map: for each 10 deg turn, over the footprint the shot's own rays see, the share of opaque cloud (alpha > 0.7 by the
shot's own opacity mapping), clear (alpha < 0.15) and land (water mask). Turn 0 had opaque 0.131, clear 0.374. Four candidates were
rendered at 480 x 270 with the 8192 map and root picked turn -170: camera over 6 S 82 W, aim 14 N 106 W, subsolar 10 N 124 W (Mexico,
the Gulf of Mexico, Cuba, Central America, the eastern Pacific; opaque 0.037, clear 0.562, land 0.259). Turns that put Iberia and
north-west Africa (the reference's own ground) in frame were excluded. `author_shots.py` holds the turn as `R04_TURN`; the shot file
differs from the rendered candidate only in render size and notes. Clouds are the reviewer's to judge.

**PL-7 and PL-8: root cause and the one change.** Round 9 drew the limb at about 1.3 px per km at 1080 (20 deg vertical field, range to
the limb 2293 km), so the lit air was about 50 px tall and no layer could resolve. Round 10 changes the lens, not the model: vertical
field 10 deg (lens 115.7 mm on the 36 mm sensor), **2.68 px per km at the limb at 1920 x 1080** (1.34 at the 960 x 540 proofs). One
structural change with a physical basis: the stratospheric aerosol (Junge) layer, already in the model as a broad Gaussian (centre 20
km, sigma 4 km), made thin: centre 20.5 km, sigma 1.5 km (about 18 to 23 km), optical depth unchanged at 0.005 at 550 nm, the background
(non-volcanic) value inside the 0.002 to 0.01 range reported from SAGE II and later limb measurements (Thomason and others; the layer
itself after Junge, 1961). Multiple scattering was already on (`spectral_ms_v8`); the tropospheric haze (tau 0.1, 1.2 km scale height)
was not changed. Cloud tops at the limb were not tried: the existing `cloud_tops` key is a heightfield of the same 2048 map, not a
truthful cheap occluder at this scale.

Numbers for the plan rows (1920 x 1080):

| plate | vertical field | px per km at the limb | limb height (from the bottom, centre column) | planet share of the frame | Sun | lit band (rows above 25 per cent of the band peak) |
|---|---|---|---|---|---|---|
| PL-7 | 10 deg | 2.68 | 45.0 per cent | 44.1 per cent | centre 0.3 deg above the hard horizon, 4 deg right of the heading (disc 57 px across at 1080) | 10 per cent of the height |
| PL-8 | 10 deg | 2.68 | 40.1 per cent (rolled -25 deg) | 39.1 per cent | 2.0 deg below the hard horizon, straight ahead | 11 per cent of the height |

PL-7: heading 270, pitch 19.32 (dip 19.82, limb at 45 per cent), Sun azimuth offset 4 deg (8 deg would sit at the edge of the narrower
field), exposure 1.0, subsolar 2.08 N 69.81 W (declination as late March or mid-September). PL-8: heading 90, pitch 18.92, roll -25,
exposure 2.0, subsolar 1.86 S 151.75 E, no stars, ground black.

Proofs at 960 x 540, measured with the round 9 implementation of the reviewer's rules (the Sun/25 deg measure falls outside the narrower
frame; Sun/8 is measured on the side that stays in frame). Exposure variants are regrades of the same linear render.

| plate | round | setting | Sun/8 | band extrema (3 columns) | hue zones | clipped beyond 3 Sun radii | fade reversals | horizon predicted / measured |
|---|---|---|---|---|---|---|---|---|
| PL-7 | before (round 9 q7b, 20 deg) | | 1.109 | 0/0/0 | 3 | 1683 | 0 | 307.4 / 309 |
| PL-7 | 1 (a7) | 10 deg, thin Junge layer, exposure 2.75 | 1.075 | 1/1/2 | 3/3/2 | 5752 | 0 | |
| PL-7 | 1 regrades | exposure 1.75 / 1.0 / 0.25 | 1.163 / 1.263 / 1.422 | 2/1/3, 2/1/3, 1/1/3 | 3 to 5 | 331 / 0 / 0 | 0 | |
| PL-7 | 2 (b7x, ablation) | exposure 1.0, the round 9 broad layer | 1.343 | 0/0/2 | 3/3/5 | 0 | 0 | |
| PL-7 | 2 (b7, chosen) | exposure 1.0, thin Junge layer | 1.263 | 2/1/3 | 3/3/5 | 0 | 0 | 303.5 / 314 (see below) |
| PL-8 | before (round 9 q8d, Sun 3 below, 20 deg) | | about 1.03 | 0/1/0 | 3 | 0 | 0 | 497.4 / 497 |
| PL-8 | 1 (a8) | 10 deg, thin Junge layer, exposure 4.0 | 1.054 | 0/0/0 | 3 | 0 | 1 | 487.2/323.6/181.2 against 486/323/180 |
| PL-8 | 1 regrades (chosen: 2.0) | exposure 3.0 / 2.0 / 1.0 | 1.082 / 1.128 / 1.215 | 1/0/0, 1/0/0, 1/1/0 | 3 | 0 | 0 or 1 | |
| PL-8 | 2 (b8) | Sun 1.0 deg below, exposure 2.0 | 1.090 | 1/1/0 | 3 | 0 | 0 or 1 | 487.2/323.6/181.2 against 485/323/179 |

The ablation shows the PL-7 band extrema away from the Sun come from the thin Junge layer (2/1 with it, 0/0 without). The PL-7 edge row
measured below the predicted horizon at x = 150 is lit ground: with the Sun up, the ground near the limb toward the Sun is in low
daylight. Looked at, at film framing and at 390 px: PL-7 reads as blue, a pale band, a faint thin dark line, then orange and deeper
orange layers with the Sun just clear; PL-8 reads as blue over a near-white band over thin orange, still a day-like limb.

**Result.** PL-7 passes, by this measure, each attribute that was BELOW (layering: extrema at every column; sunrise: Sun/8 up from
1.109 to 1.263 with nothing clipped beyond 3 Sun radii; scattering: smooth fade, no reversals), so it was rendered once at 1920 x 1080
into `render/plates7/pl-07_0001.png` (sha256 `479e2f47…cffb`, 676 s wall, nice 15). **At 1080 the reviewer's own extrema rule
(`attr-review/layers.py`, band rows 440 to 700) gives 0 / 2 / 0 local extrema at x = 300 / 960 / 1600** (round 8 plate: 0 / 0 / 0), while
the same rule on the 960 proof gave 2 / 1 / 3: the rule counts steps larger than 0.5 L per pixel, and at twice the pixels per km the same
layers make half the step, so the proof-size pass did not carry to 1080 at two of three columns. Sun/8 1.262, nothing clipped beyond 3
Sun radii, no fade reversals and the hue zones hold at 1080. So PL-7's layering is not shown to pass by the reviewer's literal rule; the
reviewer has to judge it by eye (the 2x crop shows the pale band, a faint dark line and two orange layers). PL-8 does not pass: **twilight gradients** hold it. The
band peak is near white (L 206 at exposure 2.0, a pink-white hue), there are three hue zones (blue, white, orange) and no yellow zone,
and the warm band is a few rows thick at any exposure and at Sun depressions of 1, 2 and 3 deg. No 1080 plate of PL-8 was rendered. What
I believe would be needed is a redesign decision, not another round: the model's lower band is lit by sunlight that has crossed the
limb at tangent heights where little reddening is computed, and there is no Earth-shadow (umbra) shaping of the band. Either a twilight
model in which the band below about 15 km is lit only through the long refracted, ozone- and aerosol-filtered path (a model change,
with its own validation against measured twilight limb radiances), or a shot redesign (a deeper Sun with the band's warm layer as the
subject at a still longer lens).

Files: `author_shots.py` (round 10 block, `r9_limb`/`r9_pl07`/`r9_pl08` take a vertical field, default 20 deg and byte-identical for
round 9; R04's turn), `shots/pl-07.json`, `shots/pl-08.json`, `shots/ref-r04-close.json`, `tests/test_plates.py` (PL-7 and PL-8 at 10
deg, the new subsolar point, a test of px per km and the thin layer, R04's turn), this section.

---

# Earth scene, round 9: PL-7 and PL-8 re-authored, limb proofs, timing v4 clips (18 December 2026, 02:45 to 03:45 UTC)

Maker's notes, not a review; an independent reviewer judges the result. The work follows the attribute review
`evidence/attr-review-r02-r03-20261218.md` (findings H1, H2, M1) and root's round 9 rulings. Proofs only; **no 1080 plate was
rendered** (rule: only a plate that passes every BELOW attribute; neither does). ref-r02, ref-r03, R01, R05, R06 and PL-1 to PL-6,
PL-9 to PL-12 are unchanged (their shot files are byte-identical; `git diff shots/` shows only pl-07, pl-08, mv-1, mv-2, mv-3).

**Geometry (H1, H2).** Both plates now share one camera point, 400 km (1.063 R) above 5 N 40 E 'held still', horizon dip 19.82 deg,
vertical field 20 deg, looking opposite ways (`author_shots.r9_pl07`, `r9_pl08`):

| plate | heading | pitch, roll | Sun azimuth, elevation (local) | Sun against the hard horizon | subsolar point (date-like geometry) |
|---|---|---|---|---|---|
| PL-7 (shots 23, 56) | 270 (west) | 18.9, 0 | 278, -19.52 | centre 0.3 deg above, drawn (round 8c to 8f Sun layer) | 5.83 N 70.25 W (declination as mid-April or late August) |
| PL-8 (shot 24) | 90 (east) | 18.0, -25 | 90, -21.82 | 2.0 deg below, not drawn | 1.86 S 151.75 E (near an equinox: early October or mid-March) |

PL-8 has no stars (the 'stars invented' credit goes) and night floor 0: the ground past the terminator is unlit (M1: the floor had
lit the day map in colour). Every new value is in the shot file; no new code switch was needed (the keys used, `forward_peak`,
`decks`, `sun_column`, `glare_core_colour_from_disc`, `sun_bloom_across_limb_sigma_sun_radii`, are the lane's existing opt-in keys,
off by default and tested off bit for bit in rounds 8c to 8f).

**Method.** Proofs at 480 x 270, then 960 x 540 because at 480 the 0 to 10 km layer is about 3 px. Measures: the reviewer's own
(band contrast at the Sun's azimuth against 8 and 25 deg away, band peak L, local extrema inside the band at three columns, distinct
hue zones, horizon row against the 400 km prediction, dark-fade smoothness), made resolution independent by mapping pixels to local
azimuth and elevation through the shot's own camera. The hue-zone count used here is more generous than the reviewer's eye (it counts
the delivered PL-8 as 4 where the review saw 2), so a zone count is a hint, not a pass. Each proof was looked at at film framing and
at 390 px wide. Three rounds per plate, the brief's limit.

PL-7 (before: the delivered round 8 plate at 1080, heading east, Sun 3 deg below; after: the chosen proof q7b at 960 x 540):

| round | setting | measure | before | after |
|---|---|---|---|---|
| 1 | Sun 0.3 deg above, exposure 3.5 | band contrast Sun/8 deg, Sun/25 deg | 1.058, 2.32 | 1.066, 1.30; band clipped (1428 white px), Moffat halo (beta 1.1) lit the whole ground brown (deep ground L 29.7) |
| 1 | cloud shell 1.0015 R (about 9.6 km deck, ruling 5) | band peak by azimuth | | identical to 1.0005 R: the shell changes the ground only |
| 1 | halo beta 2.0 | deep ground L | 2.6 | 16 (haze reduced) |
| 2 | exposure 2.75, forward-scattering peak (round 8c), halo beta 1.6 | Sun/8, Sun/25, 2 deg/8 | 1.058, 2.32, n/a | 1.109, 1.49, 1.063 |
| 2 | plus the four round 8c decks (2.5, 6, 12, 22 km; ruling 5's one other layering source) | extrema in the band (3 columns) | 0/0/0 | 0/0/1 (a thin light and a thin dark line at 2x); Sun/8 fell to 1.056 |
| 3 | Sun centre 0.0 deg (the other elevation), decks, glare in the base colour | Sun/8, look | | 1.069; glare red-orange and reads most like a sunrise, but half the disc is behind the limb, against ruling 3 |
| 3 | Sun 0.3 deg, same | Sun/8, extrema | | 1.056, 0/0/1 |
| chosen | q7b: Sun 0.3, exposure 2.75, forward peak, beta 1.6, shell 1.0015, no decks | horizon row predicted / measured (x = 150 of 960) | 614.8 / 611 (1080) | 307.4 / 309; fade 41 rows, 0 reversals; hue zones blue, white, orange |

PL-8 (before: the delivered round 7 / 8 plate, 600 km, Sun 8 deg below; after: the chosen proof s8a at 960 x 540):

| round | setting | measure | before | after |
|---|---|---|---|---|
| 1 | Sun 2 deg below, AgX exposure 4.0, floor 0, no stars | band peak L, Sun/8 | 89, 1.107 | 228, 1.03 |
| 1 | max-RGB shoulder grade instead of AgX | look | | lavender whites, rejected |
| 2 | shell 1.0005 against 1.0015 | band | | identical |
| 2 | the round 8c decks | warm band | | thinner; worse for the twilight gradient |
| 2 | Sun 3 deg below (the other depth) | peak, zones | | 212, still blue, white, orange; orange slightly broader |
| 2 | AgX regrades at exposure 2.5 and 3.2 | warm band width | | unchanged in rows; only darker |
| 3 | forward-scattering peak (as PL-7) | peak, Sun/8, extrema | 89, 1.107, 0 | 238, 1.057, 0/1/0 |
| chosen | s8a | horizon predicted / measured (3 columns) | (600 km plate) | 497.4/323.7/188.0 against 497/324/186; fade 47 to 52 rows, 0 reversals; ground L 0 (M1 resolved) |

**What stopped, and the likely limit.**
- Layering (R02, BELOW): unmoved after three rounds (0 to 1 local extremum where the attribute needs several). The cloud shell has no
  effect on the band; the decks add at most one thin line. The likely limit: the model's layers are one-dimensional and horizontally
  uniform, the cloud cover is a 2048 px map with no height structure seen edge-on, and at this framing 1 km is about 1.3 px at 1080.
  Physically grounded layering would need cloud tops with height seen at the limb (the `cloud_tops` key exists but is a heightfield of
  the same map) or a finer vertical aerosol profile from data; neither was in the brief's scope.
- Realistic sunrise (R02, BELOW): the geometry and the drawn Sun are now right (west, just clear); the band contrast at the Sun moved
  from 1.058 to 1.109 only, and the glare is tan rather than red at 0.3 deg (little reddening at 10 to 25 km tangent heights). The
  redder glare of the 0.0 deg proof breaks ruling 3. Clipped pixels beyond 3 Sun radii remain (1683 at 960 x 540).
- Twilight gradients (R03, BELOW): the band is three zones (blue, white, thin orange) with no yellow zone; with the Sun 2 or 3 deg
  below the hard horizon the model's warm layer is a few rows thick under a daylight-like white band, so it still reads as a day limb.
  Exposure and grade do not widen it. Likely limit: the tangent rays at 2 deg depression still meet sunlit air above about 10 km, and
  the model has no Earth-shadow umbra shaping (refracted, ozone-filtered light into the lower band).

**Moving clips (timing v4).** `shots/mv-1.json`, `mv-2.json`, `mv-3.json` are now authored byte for byte as the queue's pinned
`moving/shots-v4/` files: frames = timing v4 + a 12-frame tail handle (370, 238, 430); MV-1 brakes linearly from 11.76 s to rest at
11.96 s (clouds keep 6 deg/s); MV-2 at 2560 x 1440 (amendment 7, item 7). PL-2 keeps its delivered file (frame 355 on the timing v3
spin); amendment 7 item 8 (PL-2 as frame 358) is root's and was not applied.

**R04 restored to a matched close view (`shots/ref-r04-close.json`; `ref-r04.json` untouched, the pinned input of a receipt).**
R04 has no framing waiver, so its side-by-side matched view stands; the round 7 full-disc reframe was forced by the 2048 cloud map.
The new file keeps the distance and lens of the close view of commit `aebcdcc6` (0.9 R above the ground, 35 mm) with the head's look,
atmosphere, surface grade and layers (no stars). Checked against R04 with a planet mask (ray-sphere silhouette of the shot against
the reference thresholded on its black sky, 480 x 270): the `aebcdcc6` aim gave IoU 0.13 (the limb on the opposite side of the frame),
so the view is mirrored about the target's meridian, the Sun with it, and the aim fitted (IoU 0.83; scale best at 1.9 R among 1.6 to
3.0 R), then turned 30 deg west about the spin axis (an exact symmetry, camera up is north) so the ground is the Arabian Sea, India
and the Bay of Bengal: camera over 6 S 88 E, aim 14 N 64 E, subsolar 10 N 46 E. Framing proof at 480 x 270 with the 2048 map (scratch
`r9/run/r04d/`, rendered before the 30 deg turn, which changes no framing): its planet area matches the analytic mask (IoU 0.98);
clouds not judged. Ground footprint, median (p5): 4.8 (3.1) km per pixel at 1920 x 1080, 2.4 (1.6) at 3840 x 2160, against the
composite's 4.9 km per pixel at the equator. Cloud map: `maps.clouds` = `clouds_8k`, a new registry entry in `earth_spec.DATA_FILES`
(file `clouds_composite_8192.png` in the data directory: 8192 x 4096, equirectangular, longitude -180 at the left edge, north up,
8-bit, single channel greyscale or RGB with equal channels, values used as stored like `cloud_combined_2048.tif`, no gamma applied
beyond `clouds.gamma` 1.0). It is a composite derived on the second host from a public-domain Blue Marble source, not NASA's cloud
layer; it is not in this container, so no full render was made here. No other shot names it (tested).

**Tests.** `tests/test_plates.py`: PL-7 and PL-8 geometry rewritten (shared point, heading west/east, Sun +0.3 / -2.0 deg, subsolar
latitude within 23.44 deg, no stars, the chosen subsolar points), PL-8 distance 1.063, stars off everywhere, clips against timing v4
plus the handle, PL-2 against its own timing v3 spin, a new MV-1 braking test. `tests/test_round8b.py`: frame counts against timing v4. `test_glare_disc_colour.py`, `test_sun_column.py`, `test_sun_shape.py`, `test_limb_structure.py`: only PL-7 (and PL-8 for the forward peak) set those keys. `test_nasa_record.py`: only ref-r04-close names `clouds_8k`; `test_scene_spec.py`: the reference files include ref-r04-close; a new ref-r04-close test.

Files: `author_shots.py` (round 9 block, the timing v4 block, ref-r04-close), `earth_spec.py` (registry entry `clouds_8k`, accepted only as `maps.clouds`), `shots/ref-r04-close.json` (new), `shots/pl-07.json`, `pl-08.json`, `mv-1.json`, `mv-2.json`,
`mv-3.json`, the tests above, this section. Proof outputs and measure scripts are in the scratch area
`r9/` (not in git).

---

# Earth scene, round 8g: current plate set (17 to 18 December 2026, 23:15 to 00:02 UTC)

Maker's notes, not a review. No look tuning: no shot file and no code changed in this round. Output (scratch, not in git):
`render/plates6/` holds the whole current still set PL-1 and PL-3 to PL-12 at 1920 x 1080 (PNG, coverage, linear and surface EXR,
log, timing). PL-2 (frame 355 of MV-1) and PL-13 (not used, plan amendment 6 reading 11) are out of scope. Renders: `earth_scene.py`
end to end, `nice -n 15`, one at a time, 48 samples, data `data6`, while a moving-clip queue and other jobs held the load average at
13 to 15 on the 4 cores (so every wall time below is about 2.5 to 3.5 times this box's quiet time: PL-8 surface plus pass 200 s in
round 7, 580 s now; PL-5 114 s in round 5, 284 s now).

How "current" was decided: the shot file's last commit against the file time of the delivered PNG, then what changed in that commit
and in the code since (`limb_atmosphere.py`, `limb_spec.py` and `earth_spec.py` changed after round 8 part 2 only by opt-in keys that
no plate sets, tested off bit for bit; `earth_scene.py` in 8f only reads `maps.water_mask`, default the same pinned file; the
`data6` maps all predate the renders). Where doubt remained, the plate was rendered again and the bytes compared.

| plate | shots (plan v4, amendment 6) | delivered file (scratch) | sha256 | rendered in | current? | why |
|---|---|---|---|---|---|---|
| PL-1 | 31 | `plates4/pl-01_0001.png` | `0668022b…d0b3` | round 8 part 2 (20:01) | current, copied | shot file last changed in `a3e0e564` (round 8 part 2), rendered from it; nothing since |
| PL-3 | 08, 54 | `plates4/pl-03_0001.png` | `2489d101…46a0` | round 8 part 2 (19:55) | current, copied | as PL-1 |
| PL-4 | 15, 16 | `plates1/pl-04_0001.png` | `f5c23652…00fe` | round 5 (10:48) | STALE, rendered | shot file changed in rounds 6, 7 and 8 part 2 (hue-limited grade SURF8); never re-rendered |
| PL-5 | 18, 19, 36 | `plates1/pl-05_0001.png` | `d7ee1652…313a` | round 5 (10:50) | STALE, rendered | as PL-4 |
| PL-6 | 42, 43, 45, 46, 57; 36, 40, 42 as crops (reading 11) | `plates4/pl-06_0001.png` | `0b91ff32…0976` | round 8 part 2 (19:44) | current, copied | shot file last changed in `a3e0e564` (ice composite, dither); ice map 19:34 |
| PL-7 | 23, 56 | `plates4/pl-07_0001.png` | `1b7e03e5…2731` | round 8 part 2 pass (19:51) on the round 7 surface (`plates3`, 16:10) | current, copied (verified) | the pass re-run in this round with today's code on the same surface gives the same bytes; the surface keys are unchanged since round 7 (only `night_side_floor`, a pass key, moved) |
| PL-8 | 24 | `plates4/pl-08.png` | `53f0ecaa…d700` | round 8 part 1 (18:20) on the round 7 surface | current (verified by re-render) | made by a side script before the round 8 part 1 commit, so it was re-rendered end to end: the new file is byte-identical (same sha256), so the old one was current |
| PL-9 | 26, 29 | `plates4/pl-09_0001.png` | `018ccb25…7a78` | round 8 part 2 (20:18) | current, copied | as PL-1 |
| PL-10 | 27, 29 | `plates5/pl-10_0001.png` | `7ea487bc…e7ca` | round 8e (22:16) | current, copied | shot file last changed in `d0e433fa` (round 8e, water lift off), rendered from it |
| PL-11 | 34 | `plates3/pl-11_0001.png` | `94370609…b851` | round 7 (16:35) | STALE, rendered | shot file changed in `a3e0e564` (SURF8); not re-rendered then |
| PL-12 | 49, 50 | `plates1/pl-12_0001.png` | `b636c9de…97c5` | round 5 (10:52) | STALE, rendered | as PL-4 |

Rendered in this round (1920 x 1080, `plates6/`), in the brief's order; wall time from start to finish of `earth_scene.py`:

| plate | wall | surface / pass | sha256 | against the old file |
|---|---|---|---|---|
| PL-8 | 636.9 s | 374.7 / 204.9 s | `53f0ecaa9305eca0edbeb4f4e0ec80bdb1e1b2b27be8efa468bed3423c9cd700` | byte-identical |
| PL-7 | not rendered (current); pass check 223 s | - / 222.2 s | `1b7e03e54d5756c541e127434c2c3ad46b50b8118f01c96c9d377eba48832731` | byte-identical |
| PL-5 | 306.3 s | 185.3 / 99.2 s | `25e59fad12a6c9b4192b23a1da2f1fdcba2bc6f0ba6c8c07d0e5aab02e5fc502` | mean difference 7.0 levels from round 5; 0 clipped |
| PL-4 | 285.0 s | 170.1 / 94.1 s | `63e155a0fd4308acf2fa7c9a72f5b277459ee8c609e066def41049752c81487f` | 18.1; 0 clipped |
| PL-12 | 113.6 s | 73.5 / 18.1 s | `2360ec03371bd1e52a81d9e07e26f6a5f7ab3227efacecd789ff2addea3ecb93` | 1.1; 0 clipped |
| PL-11 | 331.8 s | 187.5 / 102.6 s | `ae02dedeec772d3aa8679072c4b87f7889feded91c0735ba54cf71630d07f26f` | 1.5 from round 7; 0 clipped |

Copied unchanged into `plates6/` (same bytes): PL-1 `0668022bbe342934f6e0b9f9e191e834a61cf99966d439dbf926af98e330d0b3`, PL-3
`2489d101254c0f7c76064050078c34606af5bebef02caa1f7b5b05d8184f46a0`, PL-6 `0b91ff3288f0f074890583b15e65771a6ce3ddbe1728bf75de44daa987ac0976`,
PL-7 `1b7e03e5…` (above), PL-9 `018ccb25518e63977b5ac5e2202296b8e9fec37e2b288f9fcbf99b4189f47a87`, PL-10
`7ea487bc25b31d316d1989b0cbe3397715cc8d62e64c4e59aa5f79ee95dbe7ca`. The compositor's `composite/shots/shot-18.json` still names the
stale round 5 PL-5 (`plates1/pl-05_0001.png`, `d7ee1652…`); the current PL-5 is `plates6/pl-05_0001.png` (`25e59fad…`). Not
changed here (the compositor's file).

## PL-6 crops for shots 36, 40, 42 (PL-13's framing)

Measured on PL-6's coverage pass: the disc is 984 px tall (rows 48 to 1031, columns 468 to 1451), centred (959.5, 539.5), 91.1 per
cent of H, and every border pixel of the PNG is 0 (space). PL-13's planned framing (pole-on, disc 91 per cent of H) is therefore PL-6's
whole frame: crop 1920 x 1080 at (0, 0), zoom 1.0, turned 180 degrees about the centre if the 0 degree meridian is wanted at 12
o'clock as the PL-13 row says (that turn also moves PL-6's terminator arc from the top to the bottom; PL-13's own Sun, 60 degrees to
the right, cannot come from PL-6). At 1920 there is no headroom: any crop tighter than the whole frame (for example to make 36, 40
and 42 differ from 43 to 57, or a push past the fitted frame) upsamples, and the compositor caps a 1920 plate at zoom 1.0; moves
below 1.0 are possible because the border is black (the disc then falls below 91 per cent, 87.5 per cent at 0.96). Shots 36 (6.0 s),
40 (6.4 s) and 42 (7.4 s) are all longer than 5 s, so by the review's R8 a 3840 PL-6 is needed: it allows zoom up to 2.0 at native
scale. Estimate (not rendered): PL-6 took 150 s at 1080 in round 8 (surface 72.8 s, pass 60.1 s), so about 10 min at 3840 x 2160,
about 25 to 35 min at this round's load.

## 3840 needs (shot longer than 5 s or a push over 4 per cent; plan v4 table 1 and 2 rows)

Estimate = 4 x the measured 1080 wall time (surface and pass both scale with the pixel count; the 4 x is an assumption, not measured
at 3840). The plan states no push percentages; the composite proofs move 1920 plates 3.6 to 5 per cent. Nothing was rendered at 3840.

| plate | shots, length (150 wpm), move | 3840 needed? | 1080 time used | estimate at 3840 |
|---|---|---|---|---|
| PL-1 | 31, 3.2 s, push in | yes: PL-1's plan row asks 3840 for the push (proof: 0.96 to 1.0, 4 per cent) | 344 s (round 8) | about 23 min |
| PL-3 | 08 8.8 s drift; 54 15.6 s push | yes | 245 s (round 8) | about 16 min |
| PL-4 | 15 6.0 s push; 16 10.4 s drift | yes | 285 s (8g) | about 19 min |
| PL-5 | 18 15.2 s drift; 19 15.9 s push; 36 6.0 s drift | yes | 306 s (8g) | about 20 min |
| PL-6 | 43 10.0, 45 12.4 push, 46 5.2 pull, 57 4.4 drift; 36, 40, 42 crops | yes | 150 s (round 8) | about 10 min |
| PL-7 | 23 3.6 s drift; 56 8.8 s push | yes (56) | 385 s (round 8: surface 55 s, pass 330 s) | about 26 min |
| PL-8 | 24, 4.8 s, drift | no by length; the drift's size is not stated | 637 s (8g); 233 s (round 8) | 16 to 42 min if wanted |
| PL-9 | 26 5.6 s drift; 29 6.0 s push | yes | 341 s (round 8) | about 23 min |
| PL-10 | 27 2.4 s drift; 29 6.0 s (the plate after the cut) | yes by the shot's length (29) | 662 s (8e, loaded) | about 44 min |
| PL-11 | 34, 8.4 s, drift | yes | 332 s (8g) | about 22 min |
| PL-12 | 49 6.0 s push; 50 15.4 s hold | yes | 114 s (8g) | about 8 min |

All ten that need it: about 3.5 hours of wall time on these 4 shared cores at the loads measured (less on a quiet box); one at a time,
disk about 0.15 GB per plate at 3840 for the PNG and EXRs (estimate). Memory: the limb pass keeps about 0.23 GB of arrays at 1080
(`pl-07_res.npz`), so about 1 GB at 3840.

## Tests

No test changed. Lane total 379 passed, 17 skipped without `RENDER_PYTHON` and `EARTH_DATA_DIR` (133 s); 396 passed, 0 skipped
with both set (422 s); basetemp and `__pycache__` deleted afterwards. R01, R05 and R06 keep their bytes (`final8/ref-r01_0001.png`
`5d4ea942…`, `final7/ref-r05_0001.png` `dbd64415…`, `final7/ref-r06_0001.png` `3138ea52…`, re-hashed); `shots/` and the code are
byte-identical to HEAD (`git diff --stat HEAD` empty).

---

# Earth scene, round 8f: one new glow model for R02, the capped water mask, PL-13 ice, authoring (17 December 2026, 22:40 to 23:12 UTC)

Maker's notes, not a review. Scratch (not in git): tools `r8f/tools/`, R02 re-composites `r8f/r02/`, PL-10 proof `r8f/pl10/`, PL-13 proof
`r8f/pl13/`, side by sides `r8f/proofs/`. Re-composites and proofs ran under the render venv's Python (bpy, OpenEXR); the tests under the
test venv.

## R02: the forward-scattered column, NOT PASSED; R02 goes to the owner

Reference structure, measured first (`r8f/tools/column.py`, limb-aligned rows as round 8d's tools; per offset from the limb edge the
row's luminance excess over the band background (median of the far columns), its full width at half that excess through the peak, and
the colour at the peak; per cent of H, Sun radii at our scale 2.08 per cent of H):

| below the edge, %H (r) | +1 (0.5) | +2 (1.0) | +3 (1.4) | +4 (1.9) | +5 (2.4) | +6 (2.9) | +8 (3.8) | +10 (4.8) | +12 (5.8) | +15 (7.2) | +18 (8.6) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| reference: excess L | 212 | 188 | 158 | 129 | 109 | 90 | 60 | 34 | 26 | 21 | 17 |
| reference: width at half, %H | 9.6 | 10.0 | 9.8 | 10.0 | 10.6 | 10.2 | 10.0 | 14.8 | 16.0 | 16.7 | 18.1 |
| reference: colour | (254, 241, 217) | (250, 196, 147) | (255, 155, 97) | (254, 114, 62) | (249, 85, 50) | (231, 62, 36) | (186, 31, 21) | (146, 5, 13) | (124, 1, 4) | (104, 0, 1) | (82, 0, 2) |
| round 8e v1: excess L | 192 | 181 | 162 | 133 | 95 | 69 | 34 | 20 | 16 | 11 | 6 |
| round 8e v1: width, %H | 11.0 | 10.8 | 10.5 | 10.3 | 10.8 | 11.3 | 17.7 | 24.0 | 25.9 | 27.6 | 26.8 |
| round 8e v1: colour | (255, 192, 168) | (255, 170, 137) | (248, 146, 104) | (233, 112, 53) | (203, 74, 0) | (164, 48, 0) | (100, 18, 0) | (73, 8, 0) | (59, 6, 0) | (46, 5, 0) | (35, 3, 0) |

So under the Sun the reference is a column about 10 per cent of H wide (4.8 r) at constant width from +1 to +8 per cent of H, widening
only to 15 to 18 per cent at +10 to +18 per cent, still red 82 at +18 per cent (8.6 r); its green is gone by +10 per cent. Ours matches
to +4 per cent and then spreads into a round pool (width 18 to 28 per cent) that is half as red at depth. Above the limb the reference's
lift over the Sun is a pinkish +62 red, +14 green over the band at -8 per cent of H (excess L 26, width 20 per cent); ours already has
more (excess L 33 at -8 per cent, 27 at -6 against 9), so nothing was added above.

Control added (opt-in, absent = off, bit for bit): `limb_atmosphere.sun_column` = {`strength`, `across_sigma_sun_radii`,
`length_sun_radii`} (`limb_atmosphere.sun_column`, `sun_column_kernel_fft`; validated in `limb_spec.py`). The unscaled Sun layer's
luminance convolved with a kernel that is a Gaussian across the local vertical (along `limb_tangent_at` at the Sun's centroid), an
exponential of the stated length downward along the vertical (toward the planet) and a half Gaussian of one Sun radius upward (a smooth
start at the Sun), normalised, times the strength (a fraction of the Sun's energy, as `glare_strength`), in the base rows' reddened
colour. Physical motive: the air between the camera and the planet below the Sun is lit from behind; its forward-scattered light comes
from a narrow strip under the Sun, runs down the local vertical, and has crossed the most air. Left out of the table cache key. Round
8e's flattened core and disc-coloured core are kept (scale 0.03, along 0.55 r, across 0.25 r, weight 0.8, core energy 0.003, core sigma
1.4 r).

Method: predictions first (`r8f/tools/r02f.py`, `predict.py`, `tradeoff.py`: the cached Sun layer `r8c/r02/sun_layer.npy` on the round 8b
linear file, every target measured with round 8d's tools by `r8f/tools/gate.py`; the predictor reproduces round 8e v1 byte for byte, sha256
`781382d8…`). "Unchanged" read as round 8e read it: rings equal per channel, glow box within 0.5 per channel (8e called +0.5 a miss), reach
reported. The predictions show the conflict before any variant: the +6 per cent of H sample is 2.9 r below the Sun's centre and the glow box
starts at 3 r, one or two rows lower. With the halo at its delivered weight (rings exact), every core and column that lifts +6 per cent to
69 or more raises the box to at least (48.3, 5.5, 0.0) against (46.9, 4.7, 0.0) (cores 1.1 to 1.8 r, energies 0.002 to 0.003, columns 0.6 to
1.0 r across and 1 to 4 r long with the strength bisected to +6 = 69, and 1.5 r by 5 r at fixed strengths; about 130 predictions); lowering the halo to hold the box takes the rings off (halo x 0.95: ring 5 to
6 r 107). The reference itself, measured with our box and rings at our Sun scale (centre on its white core, r = 10 px at 480 rows), has
box (103.1, 10.3, 9.9) and rings (168, 97, 105) and (80, 45, 50): the reference's column cannot fit an unchanged box.

Three variants (full re-composites, 12 s each; `r8f/r02/v1.png` to `v3.png`, blocks in `v1.json` to `v3.json`); column (strength,
across, length), halo multiplier m:

| measure (target) | v1: (0.0000625, 0.6 r, 1.0 r), m 1.0 (closest by the numbers) | v2: (0.0005, 1.5 r, 5 r), m 0.8 (the reference's structure) | v3: (0.0003, 1.2 r, 3 r), m 0.9 |
|---|---|---|---|
| white run w, h, w/h (6.04, 2.29, 2.64 within 25 %) | 5.83, 2.22, 2.62 | 5.83, 2.22, 2.62 | 5.83, 2.22, 2.62 |
| half max w, h, w/h (10.21, 5.83, 1.75 within 25 %) | 10.56, 5.28, 2.00 | 10.65, 5.65, 1.89 | 10.65, 5.56, 1.92 |
| profile +1/+2/+3/+4/+6 %H (240/201/171/138/92 within 25 %) | 204/187/166/135/69.6 | 205/188/170/143/81.8 | 205/188/170/142/78.2 |
| glow colour +3 %H ((255, 154, 96) within 25 %) | (249, 147, 107) | (252, 152, 114) | (252, 151, 113) |
| S1 mean 0.02 H; width 220; step; clipped beyond 3 r | (255, 245, 240); 8.24; 3.3; 0 | (255, 246, 240); 8.24; 3.3; 0 | (255, 246, 240); 8.24; 3.3; 0 |
| rings 5-6 r; 9-11 r ((109, 63, 67); (54, 30, 32)) | (109, 63, 67); (54, 30, 32) | **(108, 64, 67); (52, 30, 32)** | **(108, 63, 67); (52, 30, 32)** |
| glow box ((46.9, 4.7, 0.0)); reach (8.4 r) | **(48.3, 5.5, 0.0)**; 8.4 | **(56.2, 7.3, 0.0)**; 12.6 | **(50.1, 6.0, 0.0)**; 9.6 |
| below the Sun, colour at +8/+10/+15 %H; width at half (reference (186, 31, 21), (146, 5, 13), (104, 0, 1); 10.0, 14.8, 16.7 %H) | (104, 19, 0), (76, 9, 0), (48, 5, 0); 16.9, 23.2, 28.3 | (149, 31, 0), (124, 21, 0), (86, 12, 0); 10.7, 10.7, 10.2 | (133, 26, 0), (102, 15, 0), (63, 7, 0); 11.5, 12.5, 18.5 |

Verdict: NOT PASSED; no shot file changed, no full still. Exact misses: v1 the glow box by +1.4 red and +0.8 green (every other target
met, +6 per cent at 69.6); v2 the box by +9.3 red, +2.6 green and the rings by -1 red (5 to 6 r) and -2 red (9 to 11 r); v3 the box by
+3.2, +1.3 and the rings by -1 and -2. By eye (`r8f/proofs/r02_8f_sbs.png`: reference, round 8e v1, then v1 to v3): v2 is the first of our
proofs whose light pours down under the Sun as a column of the reference's width instead of ending in a round pool, but it is orange-red
with parallel edges where the reference's is crimson and soft; v1 looks like round 8e. As the brief says, R02 now goes to the owner; there
is no further round. The decision needed: whether the S1 "glow box and rings unchanged" targets stand against the reference's column
(the reference measures far outside them at our scale), since a pass needs light in the box.

## PL-10: the capped water mask, reduced proof; NOT adopted (round 8e's PL-10 stays)

New mask `water_mask_capped` (assets.md 0.7; `derive_water_mask.py --max-channel 100`; registry entry; `maps.water_mask` now selects the
mask the scene loads). Proof `r8f/pl10/pl-10-capped_0001.png` (960 x 540, 48 samples, 2 min 21 s wall): PL-10 with the capped mask and
the water lift back on (3.5 / 0.5). Boxes on the same relative positions (`r8f/tools/pl10m.py`), all at 960 x 540 (the full plates
box-downscaled):

| | Siberia (x 900 to 1100, y 150 to 250 at 1920) | real ocean, Indian Ocean (x 960 to 1100, y 880 to 940) |
|---|---|---|
| round 7 (`plates3`) | (7.16, 7.06, 6.28) | (1.96, 1.85, 1.59) |
| round 8 (`plates4`, lift on, pinned mask) | (12.31, 12.09, 10.92) | (2.03, 1.91, 1.67) |
| round 8e (`plates5`, lift off) | (7.32, 7.14, 6.31) | (1.97, 1.85, 1.59) |
| round 8f proof (lift on, capped mask) | **(9.50, 8.90, 7.46)** | (2.03, 1.90, 1.65) |

The ocean returns to round 8's level, but Siberia stays 2.3 levels above round 7. Cause (difference against round 7 in that box): the
median pixel is unchanged (0 levels) and 9.7 per cent of the pixels, those more than 5 levels brighter, carry 85 per cent of the excess:
city lights. The same mask drives the night-light suppression over water (`night_lights.suppress_water`), and the pinned mask, by calling
snow water, had been suppressing Siberia's lights in every round. So both targets do not hold, PL-10 keeps round 8e's lift-off file and
plate (`plates5`, sha256 `7ea487bc…`), and no shot names the capped mask. Using it for the lift only, with the pinned mask kept for the
suppression, would be a code change (two mask roles) for the coordinator to decide.

## PL-13: the ice, one reduced proof; NOT fit; shot file restored to its delivered plate

Measured first (`r8f/tools/icesrc.py`): the 2002 composite's own ice (the derive rule's texels over water north of 70 N) is uniform white,
mean luminance 254.5 with local contrast (standard deviation of luminance in 5 x 5 texel windows) 0.95; in the derived `day_8192_ice.png`
252.3 and 2.84; the January base's land snow (60 to 75 N, bright near-neutral land) 234.3 and 12.03. So the composite has no ice texture to
keep and is brighter than the land snow before any grade. The capped mask still calls 99.7 per cent of those ice texels water (the January
base shows dark open sea there), so with the lift on it would lift the ice as round 8e did; the one remaining choice is the lift off.
Proof `r8f/pl13/pl-13-liftoff_0001.png` (960 x 540, 48 samples, 2 min 4 s): PL-13 as round 8e with `water_value` and `water_saturation`
1.0. Measured in the render (`r8f/tools/pl13m.py`: each pixel's ray to lon/lat, classes from the maps): ice luminance 165.9 (local 0.93)
against neighbouring land snow 132.4 (local 2.04); round 8e's proof: ice 216.4 (0.69), snow 145.2 (2.81). S5 (inner 0.35 r below
luminance 40): 14.6 per cent (round 8e proof 13.6, round 8 plate 77.8 at this size, my tool), so S5 stays met. S6 not measured (no
stripes are possible on a mostly ice-filled dark sea with the dither on; not shown by a measure). By eye (`r8f/proofs/pl13_ice_crop_8e_8f.png`):
greyer than round 8e but still a flat, textureless plate brighter than the land around it. Not fit by the numbers (ice brighter than
snow, no texture) nor by eye; the second proof was not spent (the capped mask cannot change the ice, see above). `shots/pl-13.json` is
restored to the file of its delivered plate (`plates4/pl-13_0001.png`, round 8, sha256 `0dc286ac…`): `git show d0e433fa^` of that file,
which `author_shots.py` also writes. The January ice map stays registered (`day_8k_ice`) and its credit stays in assets.md 0.6 as a record;
no shot uses it. PL-13 (S5, high) stays open: a January field with real ice texture is still needed (round 8d's NSIDC request).

## `author_shots.py`

The generator now writes PL-10's override (water value and saturation 1.0, with the reason in its comment); PL-13 needs none after the
restore. `tests/test_round8f.py::test_authoring_step_leaves_every_shot_file_byte_identical` runs `author_shots.main()` into a copy of
`shots/` and checks that all 24 files keep their bytes and none is added (22 generated, `measure-flattening` and `move-r01` hand-made).
Before and after this round, only `shots/pl-13.json` differs (the restore).

## Tests

New: `tests/test_sun_column.py` (7: no shot sets the key; validation; off = the recorded off digest; tables independent of the key; on =
off plus the column in the base colour with strength x the Sun's energy; the kernel's mass down the vertical, sigma across and length
down; the axis follows `limb_tangent_at` on the R02 frame) and `tests/test_round8f.py` (6: the authoring round trip; the capped mask
registered and selectable, the required file follows the choice; no shot uses it; the rule without the cap is unchanged and the cap only
removes; PL-10 and PL-13 match their delivered plates; with `EARTH_DATA_DIR`, the capped file's and the pinned file's decoded hashes).
Changed: `tests/test_round8e.py` (PL-13 restored; only PL-6 uses an ice map). Lane total 396 passed, 0 skipped with `RENDER_PYTHON`
and `EARTH_DATA_DIR` set (551 s); 379 passed, 17 skipped without them (200 s). R01, R05 and R06 keep their bytes: `final8/ref-r01_0001.png`
`5d4ea942…`, `final7/ref-r05_0001.png` `dbd64415…`, `final7/ref-r06_0001.png` `3138ea52…` (re-hashed in this round); no shot file but
`pl-13.json` changed.

| Item | Status | Spec key |
|---|---|---|
| Forward-scattered column under the Sun | ART-DIRECTED shape (anisotropic kernel on the local vertical), motivated by forward scattering below the tangent point; colour from the base rows | `limb_atmosphere.sun_column` (unused by any shot) |
| Capped water mask | DERIVED from the pinned day map, rule plus brightness cap | `maps.water_mask = water_mask_capped` (unused by any shot) |

---

# Earth scene, round 8e: last R02 round, PL-10 fix applied, PL-13 ice, durable test baseline (17 December 2026, 21:55 to 22:40 UTC)

Maker's notes, not a review. Scratch (not in git): tools `r8e/tools/`, R02 re-composites `r8e/r02/`, PL-13 proof `r8e/pl13/`, side by
sides `r8e/proofs/`, PL-10 plate `render/plates5/`.

## R02 Sun blaze: the last bounded round, NOT PASSED; this approach ends here

Cause (a), measured before any variant: the glare is ALREADY coloured from the deepest rows (`glare_colour_from_base`, the lowest
quarter of the lit rows: RGB / luminance (4.063, 0.190, 0.000), G/R 0.047; the lowest row alone (4.232, 0.140, 0)); the whole disc is
(3.143, 0.464, 0.000), G/R 0.148. Through AgX (exposure 3.35, Medium High Contrast) at the glow's level the deep red turns pink-white,
not orange: a ramp of the base colour reaches (255, 147, 123) where the reference has (255, 154, 96), and the blue comes from AgX's
channel mixing, not from the light. A ramp of colours with G/R from 0.05 to 0.35 gives the reference's +3 per cent colour closest at
G/R 0.148 ((245, 144, 95), every channel within 10 levels). So the brief's "deeper rows" direction makes the glow pinker; the
whole disc's colour is the one that survives the grade as orange.

Control added (opt-in, absent or false = off, bit for bit): `limb_atmosphere.glare_core_colour_from_disc`. The glare's Gaussian core
(the inner 0 to 3 r) takes the chromaticity of the whole refracted disc's summed light; the Moffat halo keeps the base rows' colour.
Physical motive: the core is the camera's scatter of the whole disc, so it carries the whole disc's colour. The two parts are the
kernel's own two terms, so their luminance sums to the one-kernel glare (test). Left out of the table cache key.
Cause (b): the 90 clipped pixels of round 8d v3 come from the glare core, not the along-limb roll-off: without the core, v3's roll-off
clips 0; the along sigma (0.45 to 0.55 r) and the radiance scale (0.025 to 0.03) change neither the clipped count nor the band at
3 r (pixel predictions below). So (b) has nothing to trade; the core's energy and width carry the conflict.

Method: before the three variants, graded values of selected pixels only (the profile column, the ring from 3 to 9 r, the glow box,
the two rings), from the cached layers with the same grade, were used to choose the three (they reproduce round 8d v3 exactly:
profile, +3 colour, 90 clipped, box). Then three full re-composites from the cache (`r8c/r02/sun_layer.npy` on the round 8b linear
file), each measured with all of round 8d's tools. Common to all three: scale 0.03, along 0.55 r, across 0.25 r, bloom weight 0.8,
core in the disc's colour. Core energy e and sigma s (Sun radii), halo multiplier m (glare_strength = 0.0035 m + e, glare_halo_weight
= 0.0035 m / that):

| measure (target) | reference / target | round 8d v3 | v1 (e 0.003, s 1.4, m 0.95) | v2 (e 0.0032, s 1.42, m 0.95) | v3 (e 0.0032, s 1.4, m 0.90) |
|---|---|---|---|---|---|
| white run w, h, w/h (each within 25 per cent) | 6.04, 2.29, 2.64 | 6.02, 2.41, 2.50 | 5.83, 2.22, 2.62 | 5.83, 2.22, 2.62 | 5.83, 2.22, 2.62 |
| half max w, h, w/h | 10.21, 5.83, 1.75 | 11.57, 5.56, 2.08 | 10.46, 5.19, 2.02 (+15 %) | 10.74, 5.37, 2.00 (+14 %) | 10.65, 5.28, 2.02 (+15 %) |
| profile L +1/+2/+3/+4/+6 per cent of H (within 25 per cent) | 240/201/171/138/92 | 229/218/199/166/65 | 203/186/165/133/**67.9 (-26.2 %)** | 204/187/168/137/70.3 (-23.6 %) | 204/187/167/135/**68.2 (-25.9 %)** |
| glow colour at +3 per cent (each channel within 25 per cent) | (255, 154, 96) | (255, 186, 170) | (248, 146, 104) | (250, 149, 108) | (249, 149, 108) |
| S1 mean within 0.02 H (at least) | (250, 240, 230) | (255, 250, 246) | (255, 245, 240) | (255, 246, 240) | (255, 246, 240) |
| S1 width at L 220, per cent of H | 7 to 9 | 8.61 | 8.24 | 8.24 | 8.24 |
| S1 largest step across the core row | 16 or less | 3.2 | 4.0 | 3.3 | 3.3 |
| S1 clipped beyond 3 r | 0 | 90 | 0 | **1** (at 1190, 662: 3.0 r along the band, red 250) | 0 |
| rings 5 to 6 r; 9 to 11 r (unchanged) | (109, 63, 67); (54, 30, 32) | unchanged | **(107, 63, 67); (53, 30, 32)** | **(107, 63, 67); (53, 30, 32)** | **(105, 63, 67); (52, 30, 32)** |
| glow box; reach (unchanged) | (46.9, 4.7, 0.0); 8.4 r | (48.2, 5.1, 0.0); 8.4 | **(46.5, 5.2, 0.0)**; 8.3 | **(46.7, 5.4, 0.0)**; 8.3 | **(44.8, 5.0, 0.0)**; 8.1 |

Verdict: NOT PASSED, stopped after three variants as the brief requires; no shot file changed, no full still, the key is unused.
What still misses: v1 the profile at +6 per cent of H by 1.2 points beyond the 25 per cent limit (67.9 against at least 69.0), the
box's green by +0.5 and the 5 to 6 r ring's red by -2; v2 one clipped pixel beyond 3 r, the box's green by +0.7, the ring by -2;
v3 the profile at +6 by 0.8 points beyond the limit, the box's red by -2.1, the ring by -4. The pixel predictions show the conflict
directly: every isotropic core that lifts +6 per cent of H to 69 or more also puts the band pixel at 3.0 r to red 250 and adds
light to the glow box; lowering the halo to hold the box lowers the rings. The reference's red column runs on below the blaze
(at +6 per cent (224, 59, 33)); a round glare cannot draw a column without also lighting the band and the box. By eye
(`r8e/proofs/r02_8e_sbs.png`, reference on top, then round 8d v3, then v1 to v3): the glow is now orange, not pink, under a flat
white core, but it ends in a round pool where the reference pours down. Per the brief this approach ends; a further step needs a
different model of the glow below the Sun (the scene's own forward-scattered light, not a camera kernel), which is the
coordinator's decision.

## PL-10 night-side cloud (S7): fix applied and rendered

`shots/pl-10.json`: surface `water_value` 3.5 -> 1.0 and `water_saturation` 0.5 -> 1.0, nothing else; `author_shots.py` NOT changed
(it would write 3.5 and 0.5 back; the coordinator decides whether the generator takes a PL-10 override). Full plate
`render/plates5/pl-10_0001.png` (1920 x 1080, 48 samples, surface pass 405.6 s, 11 min 2 s wall with other renders running), sha256
`7ea487bc25b31d316d1989b0cbe3397715cc8d62e64c4e59aa5f79ee95dbe7ca`, 0 clipped. Siberia box (x 900 to 1100, y 150 to 250, the
round 7 review's box): (7.3, 7.2, 6.3) against round 7 (7.2, 7.1, 6.3) and round 8 (12.3, 12.1, 10.9), both re-measured here with
that box. Every other shot file is byte-identical to before (sha256 of `shots/*.json` before and after: only `pl-10.json` and,
in item 3, `pl-13.json` differ). Side effect: PL-10's real ocean loses the water lift too (round 7's ocean level).
`tests/test_round8b.py::test_disc_views_use_the_hue_limited_grade_and_limb_views_do_not` now names PL-10 as the one disc view with
the water lift off.

## PL-13 January Arctic (S5, S6): the 2002 composite as an opt-in; one reduced proof

New derived map `day_8192_ice.png` (registry `day_8k_ice`): `derive_sea_ice.py` unchanged, run on the January working copy (record
in `assets.md` 0.6). `shots/pl-13.json`: `maps.day` -> `day_8k_ice`, `atmosphere_pass.dither_8bit` true (the PL-6 dither), and the
notes carry the credit: "Sea ice: NASA Blue Marble (2002) land, ocean and sea-ice composite, laid over NASA Blue Marble Next
Generation (January 2004). The ice shows that 2002 composite, not the measured January sea-ice extent. Imagery NASA Goddard Space
Flight Center; no NASA endorsement implied." NOT re-rendered at full size: the delivered PL-13 (`render/plates4/pl-13_0001.png`) no
longer matches its shot file until the next full render.
Reduced proof (960 x 540, 48 samples, 2 min 38 s wall; `r8e/pl13/pl-13-ice_0001.png`), the review's S5 rule (share of the disc's
inner 0.35 r below luminance 40; disc centre and radius from the coverage array): 13.6 per cent, median (216, 213, 207), against the
round 8 plate box-downscaled to the same size 77.8 per cent, median (14, 21, 31). At full size my tool gives the round 8 plate 78.3
per cent, not the review's 66.8 (same median (14, 21, 31) against the review's (14, 21, 32)); I could not reproduce the review's
radius, so the before and after above are both my tool's. S6 (one-level stripes) not measured: the dark sea is now mostly ice and
the dither is on. Seen in the proof (`r8e/proofs/pl13_r8_vs_ice.png`): the central Arctic is filled, but the ice reads as a smooth,
flat, brighter-than-snow plate, and Hudson Bay and Baffin Bay stay open (the 2002 composite's extent). Likely cause of the flat
white: the ice is composited only where the water mask marks water, and SURF8's water lift (value x 3.5, saturation x 0.5) is applied
on the same mask, so every ice texel is lifted 3.5 times toward white; not tested here (no second render in this pass).

## Durable baseline for the off-preservation tests (review P2)

`tests/test_limb_structure.py::_head_module` (git HEAD, which after a commit is the code under test) is gone.
`tests/fixtures/limb_off_baseline_4ebcabf4.npz` (14,350 bytes) holds the seeded rays, the `integrate_ch` outputs (T, S, Ts, hit,
mus for r_ground 1.0 and 1.0015), the table cache key (`2c89705d0220783118d8`) and the validated small R03 spec, all made by
`limb_atmosphere.py` as it was at commit `4ebcabf438d3a7ea9bdb21c20df850b97e5fe8bf` (`git show`) with the working tree's helper
modules at `fa532cab`; its provenance line names x86_64 Linux, Python 3.13.18, numpy 2.5.3. The test builds the current model from
the stored spec and compares every array exactly (`np.array_equal`), and checks that today's shot file still gives the same cache
key. The exact check is the supported x86-64 runtime's; another CPU architecture may differ at about 1e-11, and no tolerance is
added. `tests/test_sun_shape.py` used the same HEAD loader; its two off checks now compare sha256 digests of the float64 bytes
that the 4ebcabf4 module gives (`sun_bloom`, `sun_and_glare` on the synthetic Sun, and the R02 table cache key
`eb62c3e5f3b9b6b7f616`), recorded in the test with the same platform note. The fixture generator is `r8e/tools/make_fixture.py`
(scratch).

## Records (`assets.md` 0.6, text only)

Water mask: the three facts verified (pinned png `8e7cfac9…`, decoded `14f0fc7f…`, file time 11:42:01Z against the day map's
15:25:03Z; today's derivation decoded `c8dad674…`, 5,866 of 33,554,432 pixels differ; the pinned patch turns one into the other
exactly), the snow-as-water finding with numbers, and a proposal (a brightness cap, under a new registry name, for views not yet
passed). Night lights: NASA's 13500 x 6750 bytes re-hashed (sha256 `43b8c6cb…`, sha1 equal to Commons' record of the original),
compared with the lane's Commons thumbnail (mean difference 1.34 levels), and the derivation views still to render need (new names,
so no passing file changes).

## Tests

New: `tests/test_glare_disc_colour.py` (7: no shot sets the key; validation; off = the one-kernel formula bit for bit; off digest
recorded from the module before the key; table cache key unchanged; on = core in the disc's colour plus halo in the base colour with
the one-kernel luminance; the disc chromaticity is the summed light) and `tests/test_round8e.py` (5: the January ice map's registry
entry; only PL-6 and PL-13 use an ice map; PL-13's dither and exact credit, also in `assets.md`; PL-10's water lift off with the
rest of SURF8 kept; the derived map present at 8192 x 4096 when `EARTH_DATA_DIR` is set). Changed: `test_limb_structure.py` and
`test_sun_shape.py` (durable baselines above), `test_round8b.py` (PL-10 named). Lane total 383 passed, 0 skipped with `RENDER_PYTHON` and `EARTH_DATA_DIR` set (489 s); 367 passed, 16 skipped without them (214 s).

| Item | Status | Spec key |
|---|---|---|
| Glare core in the whole disc's colour | ART-DIRECTED split of an ART-DIRECTED kernel; the colour choice is motivated (the core scatters the whole disc's light) and measured through the grade | `limb_atmosphere.glare_core_colour_from_disc` (unused by any shot) |
| PL-13 sea ice | DATA (NASA 2002 composite), not a January extent | `maps.day = day_8k_ice` (PL-13 only) |

---

# Earth scene, round 8d: R02 Sun shape, PL-13 Arctic, PL-10 night cloud (17 December 2026, 21:25 to 21:45 UTC)

Maker's notes, not a review. NO full still was rendered and NO shot file was changed: the R02 shape proof did not pass (stop rule),
PL-13 has no January sea-ice field in the lane, and PL-10's fix is proposed, not applied. Scratch (not in git): tools
`r8d/tools/`, R02 re-composites `r8d/r02/`, PL-10 proof `r8d/pl10/`, side by sides `r8d/proofs/`.

## R02 Sun shape (review S1; release-blocking)

Targets, measured on the reference (720 x 480; it carries no labels, so nothing was masked) in limb-aligned rows: the limb edge
per column is the lowest row with R >= 150 and R - B >= 60, fitted with a quadratic over columns more than 0.15 H from the Sun
(fit rms 0.42 px; ours 0.43 px); per cent of frame height H.
- Blaze at half maximum (luminance above the band's own profile, the median over the far columns at the same offset from the
  edge; 4-connected region at half the largest excess): width 10.21, height 5.83, width / height 1.75.
- Fully white run along the limb (all channels >= 245, connected to the Sun, on rows that are not white far from the Sun):
  width 6.04, height 2.29, width / height 2.64, rows -1.88 to +0.21 from the edge. This is the measure that sees the shape by
  eye: the round 8c proof (scale 0.03, isotropic bloom 0.8 r, weight 0.8) has 5.37 x 5.19, width / height 1.04 (round).
- Vertical profile through the Sun's column, luminance at -3, -2, -1, 0, +1, +2, +3, +4, +6 per cent of H from the edge: 253,
  250, 254, 253, 240, 201, 171, 138, 92; colours below the edge (255, 238, 223), (249, 193, 144), (255, 154, 96), (254, 111, 60),
  (224, 59, 33).
- S1 numbers (round 8c, at the Sun's centre 1258, 661, r 22.5 px): mean within 0.02 H at least (250, 240, 230); width at
  luminance 220 or more 7 to 9 per cent of H; largest one-pixel step across the core row 16 or less; 0 clipped (any channel
  250 or more) beyond 3 r; rings 5 to 6 r (109, 63, 67) and 9 to 11 r (54, 30, 32), glow box (46.9, 4.7, 0.0) and reach 8.4 r
  unchanged.

Control added (opt-in, absent = off): `limb_atmosphere.sun_bloom_across_limb_sigma_sun_radii`. The Sun-only roll-off becomes an
anisotropic Gaussian, sigma along the local limb tangent = `sun_bloom_sigma_sun_radii`, across it = this value (at most the
along value); energy kept. The tangent is pure geometry (`limb_tangent_at`: perpendicular to the image gradient of the view
ray's closest-approach radius in the spheroid frame, at the Sun layer's luminance centroid); at R02 it is (0.99972, 0.02349),
1.35 degrees, equal to the planet edge found by bisection within 0.1 degree (test). Physical motive: forward-scattered sunlight
comes from the thin limb air seen edge-on, so it spreads along the band, not into a disc. Refraction flattening needed no new
control: the drawn Sun layer is already refracted ray by ray (43 x 11 px, half maximum 37 x 6 px); the isotropic bloom is what
made it round. The new key is left out of the table cache key (the tables do not depend on it).

Proofs: re-composites of the cached Sun layer (`r8c/r02/sun_layer.npy`) on the round 8b linear file, 7 to 9 s each; the
isotropic path re-run with the new code is byte-identical to the round 8c proof `g_0.03_0.8.png`. Three variants (the brief's
limit); v2 and v3 add an inner glare core with the existing keys (strength 0.0035 + core, halo weight 0.0035 / that, so the Moffat
part is unchanged; the review's S1 fix names the inner glare 0 to 3 r).

| variant (scale; along, across r; weight; glare core energy, sigma r) | white run w x h, w/h | half max w x h, w/h | profile +1/+2/+3/+4/+6 | mean 0.02 H | width 220 | step | clipped > 3 r | ring 5-6 r; glow box; reach |
|---|---|---|---|---|---|---|---|---|
| reference | 6.04 x 2.29, 2.64 | 10.21 x 5.83, 1.75 | 240/201/171/138/92 | (S1 target 250, 240, 230) | 7-9 (ref 8.3) | <= 16 | 0 | (109, 63, 67); (46.9, 4.7, 0.0); 8.4 |
| round 8c proof (0.03; 0.8 iso; 0.8; none) | 5.37 x 5.19, 1.04 | 10.19 x 4.35, 2.34 | 253/240/207/129/41 | (255, 255, 251) | 8.61 | 3.2 | 0 | unchanged |
| v1 (0.03; 0.8, 0.25; 0.8; none) | 6.94 x 2.04, 3.41 | 10.00 x 1.67, 6.00 | 124/64/58/52/39 | (253, 237, 229) | 10.0 | 3.4 | 6 | (109, 63, 67); (46.8, 4.7, 0.0); 8.4 |
| v2 (0.03; 0.7, 0.3; 0.8; 0.015, 1.2) | 6.76 x 2.96, 2.28 | 12.59 x 5.83, 2.16 | 243/233/219/192/82 | (255, 253, 251) | 10.0 | 2.4 | 300 | (109, 63, 67); (49.1, 5.4, 0.0); 8.4 |
| v3 (0.03; 0.55, 0.25; 0.8; 0.008, 1.2) | 6.02 x 2.41, 2.50 | 11.57 x 5.56, 2.08 | 229/218/199/166/65 | (255, 250, 246) | 8.61 | 3.2 | 90 | (109, 63, 67); (48.2, 5.1, 0.0); 8.4 |

Verdict: NOT PASSED; stopped after three variants; no shot file changed, no full still. v3 meets the shape targets within 25 per
cent on the white run (6.02 against 6.04; w/h 2.50 against 2.64), the half-maximum blaze (w/h 2.08 against 1.75, +19 per cent) and
the profile from +1 to +4 per cent of H (-5 to +20 per cent), and the S1 mean, width and step, but it fails S1's "0 clipped beyond
3 r" (90 px, red channel only, at 3.0 to 3.3 r along the band on both sides of the Sun, rows 656 to 667), its glow box moved by
(+1.3, +0.4, 0), the profile at +6 per cent is 29 per cent low, and the glow under the Sun is too pale: at +3 per cent (255, 186,
170) against (255, 154, 96). By eye (`r8d/proofs/r02_shape_sbs.png`) the anisotropic roll-off gives the flattened white core the
reference has (v1), but without a core glare it sits on a dark ground (v1 profile +1 per cent 124 against 240), and the inner
glare that fills the glow is round and pink-white after AgX, so v2 and v3 read as a flat core inside a round pale halo, not the
reference's flat blaze over an orange-red column. What is missing: the glow under the blaze has the reference's red-orange only
where AgX does not desaturate it, so a fix needs the inner glow's colour held (a hue-keeping treatment of the glare core, or the
glare core taken from the deeper, redder rows of the Sun), and the along-band clipping needs the along-limb sigma and the
radiance scale traded against the white run; that is a new round of variants, not this one.

## PL-13 January Arctic (S5, S6): stopped, no data in the lane

The lane holds no January sea-ice field. Its January map (`world.200401.3x21600x10800.jpg`, BMNG base map) shows the Arctic
Ocean as open water (assets.md 0.2: the BMNG base maps carry no sea ice); the one ice field it holds is the 2002 Blue Marble
`land_ocean_ice_2048.tif` (assets.md 0.5), which is not a January field. No proof was made and the S6 dither was not applied.
Needed (request to the other agent; NOT verified here, no network): a NASA January sea-ice concentration field for the northern
hemisphere, for example the NSIDC DAAC product NSIDC-0051 ("Sea Ice Concentrations from Nimbus-7 SMMR and DMSP SSM/I-SSMIS
Passive Microwave Data", version 2, page https://nsidc.org/data/nsidc-0051), its monthly north file for January 2004 to match the
base map (25 km polar stereographic; file name and size to be read from that page; the download needs an Earthdata login). It
would be reprojected to plate carree and composited over water like `derive_sea_ice.py`, with the credit and usage conditions read
first-hand. Alternatively the coordinator may decide to apply the recorded 2002 composite to PL-13 under the PL-6 credit (the
review's own suggestion); that is not a January extent.

## PL-10 night-side cloud (S7): cause found, fix proposed and proved at reduced size, not applied

Cause: commit `a3e0e564` (round 8 part 2), the hue-limited surface grade `author_shots.SURF8` (lines 625 to 632) with
`water_value` 3.5 and `water_saturation` 0.5, applied in `earth_scene.hue_limited_grade` (the water branch, line 184). The water
mask (`water_mask.png`) marks 61 per cent of western Siberia (55 to 65 N, 60 to 90 E) and 46 per cent of central Siberia (55 to
70 N, 90 to 120 E) as water: the January snow cover passes its rule. The grade lifts those texels' value 3.5 times, the Diffuse
Colour pass rises (Siberia box albedo (0.655, 0.683, 0.706) -> (0.943, 0.979, 1.010)), and the pass's night-side floor lights
the albedo, so the night side brightens (linear (0.0080, 0.0079, 0.0072) -> (0.0120, 0.0118, 0.0107)). On the day map, the mean
value over those two regions is 0.511 and 0.569 under round 7's grade, 1.25 and 1.19 under SURF8, and 0.517 and 0.574 under SURF8
without the water lift. The review's premise that the final8 R05 copy kept round 7's grade does not hold: it was rendered at 20:04,
before R05 was returned to round 7 at 20:20, and its albedo ratios by hue band (vegetation 1.38, arid 1.05, other 1.43, grey 1.03)
equal PL-10's (1.40, 1.05, 1.46, 1.03); the delivered R05 is the round 7 file, unchanged.
Smallest change: PL-10's surface block with `water_value` 1.0 and `water_saturation` 1.0 (shot file only; no code, no other
file's bytes change). Reduced proof (480 x 270, 92 s wall with other renders running; surface 28.8 s): Siberia box (scaled) (7.4, 7.2, 6.3); round 7
full size (7.2, 7.1, 6.3), box-downscaled (7.4, 7.3, 6.5); round 8 (12.3, 12.1, 10.9). Not applied: the delivered PL-10 would no
longer match its shot file until it is re-rendered. Side effect to note: PL-10 loses the water lift on real ocean too (round 7's
ocean level), and the mask's misclassification affects every view that uses the water lift (all disc views carry SURF8) wherever
snow passes as water; that wants a corrected mask, which would change the bytes of passing files and is not done here.

## Tests

`tests/test_sun_shape.py` (new, 7 tests): no shot file sets the key; the key is validated (range, needs the Sun and a bloom, not
above the along sigma, refused on R03); off = the git-HEAD `sun_bloom` and `sun_and_glare` bit for bit; the table cache key does
not depend on it and equals HEAD's; the anisotropic blur keeps energy and has its stated sigmas (and equals the isotropic blur at
equal sigmas); the tangent follows the planet edge in the R02 frame; the roll-off flattens a round source along the tangent only.
No existing test changed. Lane total 371 passed, 0 skipped with `RENDER_PYTHON` and `EARTH_DATA_DIR` set (518 s); 356 passed, 15 skipped without them (207 s). The passing files are untouched: `final8/ref-r01_0001.png` sha256 `5d4ea94219356a04d64ddb5512546165ab7325b4df35255582622df1ed59c47e`,
`final7/ref-r05_0001.png` `dbd6441522f5369bf90ccda4bcc7622750b43f77aaf11aa8fcb7f78872783c7a`, `final7/ref-r06_0001.png`
`3138ea52185f7e37f9da1dcc05a9321cdcb416d01254019cf50fec7bbc844da7`; R01, R05 and R06 carry no `limb_atmosphere`, so the changed module
is never loaded for them, and `test_limb_round8.py::test_disc_views_atmosphere_output_is_unchanged` passes.

| Item | Status | Spec key |
|---|---|---|
| Sun-only roll-off aligned with the limb tangent (along / across sigma) | ART-DIRECTED values; the alignment and the narrow across-limb spread are motivated by forward scattering in the edge-on limb layer, not computed from it | `limb_atmosphere.sun_bloom_across_limb_sigma_sun_radii` (unused by any shot) |

---

# Earth scene, round 8: limb structure (R03 proof, R02 Sun proof; 17 December 2026, 20:41 to 21:20 UTC)

Maker's notes, not a review or an acceptance. Reduced-size proofs only; NO full still was rendered and NO shot file was changed:
R03 did not converge, and R02's Sun proof waits for the report (coordinator's instruction). The three mechanisms below are
optional keys of the `limb_atmosphere` block, absent from every shot file, so every shot renders exactly as before (proved below).
Proof outputs (scratch, not in git): `r8c/run/` (R03, 480 x 270), `r8c/r02/` (R02, 1920 x 1080 re-composites), side by sides in
`r8c/proofs/`; tools in `r8c/tools/`. Convergence test: the round 8b review's rules (`evidence/earth-ref-stills-review-round8b-20261217.md`,
method (e) and section 5 (3)), at 360 rows with the reference's labels masked; my dark-layer counter reproduces its figures
(reference 3 to 12 per column, 100 per cent of columns with 3 or more; our round 8b still 0 to 1).

## Targets: the reference's band structure (360 rows, label-free columns 360 and 470 of 720)

From the top of the warm air down: a pale near-white band 16 to 17 rows thick (4.4 to 4.7 per cent of frame height), peaks
luminance 240 to 251, itself double (a white line and a peach line); a dark layer 7 to 10 rows (1.9 to 2.8 per cent), minimum
luminance 16 to 17, colour (61, 6, 0) to (57, 5, 10); a yellow-orange band 23 to 24 rows (6.4 to 6.7 per cent), peak 227 to 235
at (255, 240, 85), with internal swings of 30 to 90 levels (cloud tops); then a dark red base, luminance 40 falling to 10,
(121, 18, 3) to (34, 5, 5). Whole-frame measures: high-pass RMS 14.0, gradient p99 51.7, dark layers per column median 6 (3 to
12), warm air at luminance 140 to 200 saturation 0.78. (The unmasked figures 20.4 and 93.0 used in earlier rounds include the
picture's white labels and leader lines.)

## What was added (`limb_atmosphere.py`, `limb_spec.py`; all optional, absent = off)

- (a) `decks`: thin layers seen edge-on, each a Gaussian number density in height with its own vertical optical depth at 550 nm,
  Angstrom exponent, single-scattering albedo and Cornette-Shanks g; they enter the extinction (so the Sun-path table and its
  grazing shadowing), the single-scattering source and the multiple-scattering table. Tested: each deck integrates to its stated
  optical depth.
- (b) `forward_peak`: a narrow Henyey-Greenstein forward lobe added per component (lower aerosol, stratospheric aerosol, decks):
  p = (1 - w) CS(g) + w HG(g_peak); the Rayleigh phase is untouched. Tested: normalised to 1 over the sphere; a component not
  named is unchanged. Geometry that makes it matter: at R03 the Sun is 0.7 to 1.4 degrees from the line of sight at the tangent
  points (measured from the shot's camera and Sun), the Sun 0.12 degree above the local horizontal there.
- (c) `cloud_tops`: the lane's cloud cover (the 2048 NASA composite, through the shader's own cover formula) as a heightfield of
  opaque tops: top = base + (top_max - base) x ((c - c_min) / (1 - c_min))^power; rays are stepped through the cloud height range
  and end on the first top (T = 0 there); the top is lit Lambert on the heightfield's own normal by the model's refracted,
  transmitted sunlight times a soft self-shadow march toward the Sun, plus albedo x the multiple-scattering field. It replaces
  the zero-thickness shell (requires `clouds_in_pass` off). Tested: the curve, an opaque lit hit, a miss.
- Off = the committed model bit for bit: a test runs the git-HEAD `limb_atmosphere.py` beside the new one on the same rays
  (ground and shell) and requires identical arrays and the same table-cache key; the R03 proof pass at 480 x 270 with no new key
  is `np.array_equal` to the one made before the edit; the disc-view fixture test is unchanged and passes.

## Proof table (R03, 480 x 270 from the round 8b surface EXR averaged 4 x 4, the lane's own pass, composite and tone map; measured at 360 rows)

| run | change | high-pass RMS | gradient p99 | dark layers/column (median; share with 3 or more) | warm 140-200 sat | white / warm / blue share | clipped; largest 1-px step | pass seconds |
|---|---|---|---|---|---|---|---|---|
| reference | | 14.0 | 51.7 | 6; 100 % | 0.78 | 0.0-2.8 / 9.4-15.8 / 16.9-22.5 | (labels) | |
| target (review) | | about 10 or more | about 35 or more | 3 or more in 80 % of columns | 0.70 or more | | 0 | |
| round 8b (repro of the still) | none | 1.81 | 6.8 | 0; 0 % | 0.51 | 2.2-2.5 / 13.6-13.9 / 26.9-27.2 | 0; 15.6 | 30 |
| a1 | 2 decks (16 km, 2 km) | 5.83 (32 samples) -> 4.96 (64) | 21.5 -> 19.3 | 3; 87 % -> 2; 11 % | 0.63 -> 0.67 | 0.6-0.8 / 16.7-17.2 / 27 | 0; 45 -> 31 | 34 / 113 |
| a2 | 4 decks: strat 22 km (sigma 0.6, tau 0.004), tropopause cirrus 12 km (0.4, 0.03), 6 km (0.4, 0.05), boundary-layer top 2.5 km (0.5, 0.1) | 8.20 (64) / 8.17 (128) | 36.2 / 36.5 | 1; 0 % | 0.72 | 3.1-3.3 / 9.4-10.3 / 26.1-26.4 | 0; 75 | 122 / 261 |
| a3 | a2, cirrus sigma 1.0 km, tau 0.05 | 7.69 | 37.8 | 1; 0 % | 0.43 | 2.8-3.1 / 5.6-6.1 / 26.1-26.4 | 0; 48 | 131 |
| b1 = (a)+(b) | a3 + forward peak (aerosol and strat w 0.1 g 0.9; decks w 0.3 g 0.95) | 5.76 | 23.0 | 2; 1.3 % | 0.82 | 3.1 / 10.8-11.4 / 25.6-25.8 | 0; 45 | 135 |
| c1 | b1 + cloud tops (base 1, top max 12 km, c_min 0.15, power 1.5) | 5.53 | 22.2 | 1; 0 % | 0.83 | 3.1 / 10.8-11.9 / 25.6-25.8 | 0; 45 | 95 |
| c2 | c1 with taller tops (top max 14 km, c_min 0.1, power 0.6) | 5.40 | 22.2 | 1; 0 % | 0.81 | 3.1 / 10.8-11.9 / 25.6-25.8 | 0; 45 | 71 |

Sampling: a1's dark layers were view-march aliasing (they vanish at 64 samples); a2 is converged in samples (64 against 128:
RMS 8.20 against 8.17). The proofs ran at 64 view samples (the shots use 32).

What each mechanism did, seen at full size (side by sides `r8c/proofs/a2_sbs.png`, `a3b1_sbs.png`, `c2_crop3x.png`):
- (a) works in kind. A pale near-white band now sits over the warm air with a thin dark layer under it, and the lower troposphere
  carries shadow lines. The dark layer is a SHADOW: a deck of vertical optical depth 0.03 has a grazing (Sun-path) optical depth
  of a few, so the air at its height gets almost no direct sunlight while the air above and below is lit. Gradient p99 reached the
  target (36.5 against 35) and RMS rose 4.5 times (1.8 to 8.2). Not reached: the dark layer is a hairline (largest step 75 levels
  against the reference's soft 7 to 10 rows), only one dark layer per column clears the 15-level rule (the lower shadow lines sit
  in dim air and are shallower), and the warm share falls to 9.4 to 10 per cent. A thicker deck (a3) widens the dark layer but
  shadows the whole troposphere below it (warm share 6 per cent, saturation 0.43).
- (b) restores the warm air's brightness and saturation (0.82, inside the target) and the warm share, but the forward lobe lights
  every layer about equally, so it lifts the smooth glow more than the structure: RMS 7.7 to 5.8, gradient p99 37.8 to 23.0.
- (c) adds nothing visible at this view. The lane's cloud map is nearly clear along R03's tangent: cover 0.02 to 0.3 at the
  tangent points and 150 to 300 km either side (one patch of 0.53 to 0.65 at the left and right edges), so the tops stand below
  about 5 km under either curve and sit in air that is already dark; most cloud hits are on the night side of the tangent point
  (Sun 2 to 5 degrees below their horizon). The 2048 map (about 20 km texels, about 12 texels across the frame along the limb)
  could not give the reference's kilometre-scale ragged silhouettes in any case. No finer cloud source has been cleared
  (`evidence/cloud-source-evaluation-*.md` does not exist).

Stop rule (brief: after (a) and (b), RMS under 5 and no distinct bands = stop; coordinator: two failed variants per view). After (a)
and (b) RMS was 5.76 and distinct bright and dark bands are visible at full size, so (c) was tried; its two variants failed;
stopped. Not converged by the review's rule: dark layers 1 to 2 per column against 3 or more in 80 per cent of columns, RMS 5.4 to
8.2 against about 10, gradient p99 met only without the forward lobe.

Verdict on R03 (maker's): NOT CONVERGED. The integrator can show layered structure (a shadowing deck makes a real dark layer and a
bright stratospheric line), so the 1D-layer route is not dead, but the reference's look needs what this view and these data do not
have: (1) cloud with height at and just beyond the tangent point, tall (8 to 15 km), lit from behind, with kilometre-scale tops;
the agreed R03 view looks over a nearly cloud-free region of the 2048 map; (2) light through those clouds: forward scattering
inside a volume (a silver lining and a lit yellow band), which an opaque Lambert top cannot give; (3) horizontally varying layers
(the reference's dark layer thickens and thins along the limb; ours is uniform in azimuth). What would show it: a volumetric
cloud field with multiple scattering (a path tracer over a cloud volume, for example the Cycles volume the lane already has, at a
cost to be measured) fed by a finer cloud source or a cleared cloud-top-height product, with the view or its Sun placed where the
map has deep cloud at the tangent point (a change to the agreed view: the owner's decision).

## R02 Sun (review S1): re-composite of the Sun layer only, on the existing linear file

Method: the round-8b linear EXR minus its own Sun-and-glare term (recomputed exactly from the shot; the unchanged re-composite
reproduces the delivered still's measures to the level), plus the Sun term with new values; AgX grade at the shot's exposure. The
glare and ground glow are computed from the unscaled Sun as before, so only the drawn Sun and its Sun-only bloom change. 6 to 19 s
per composite at 1920 x 1080. Test (coordinator, from the review): mean within 0.02 H of the Sun's centre at least (250, 240, 230);
width at luminance 220 or more 7 to 9 per cent of H; largest 1-px step across the core row 16 or less; 0 clipped beyond 3 r; rings
5 to 11 r, glow box and reach unchanged.

| sun_radiance_scale, bloom sigma (Sun radii), bloom weight | mean 0.02 H | mean 0.04 H | width 220 (% H) | step | clipped beyond 3 r | ring 5-6 r; glow box; reach |
|---|---|---|---|---|---|---|
| delivered 0.001, 0.5, 0.6 | (252, 197, 172) | (228, 158, 132) | 3.8 | 13.8 | 0 | (109, 63, 67); (46.8, 4.7, 0.0); 8.4 r |
| 0.003, 1.5, 0.8 | (255, 205, 183) | (250, 193, 171) | 3.9 | 13.9 | 0 | unchanged |
| 0.01, 0.8, 0.8 | (255, 244, 234) | (254, 222, 208) | 6.8 | 7.2 | 0 | unchanged |
| 0.01, 1.2, 0.8 | (255, 237, 225) | (255, 225, 211) | 7.1 | 9.7 | 31 | glow box (48.0, 5.4, 0.0) |
| **0.03, 0.8, 0.8** | **(255, 255, 251)** | **(255, 242, 233)** | **8.6** | **3.2** | **0** | **(109, 63, 67); (46.9, 4.7, 0.0); 8.4 r** |
| 0.03, 1.2, 0.8 | (255, 252, 245) | (255, 244, 235) | 10.3 | 4.2 | 340 | |
| 0.1, 0.8 / 1.2, 0.8 | (255, 255, 255) | (255, 252, 249) / (255, 255, 252) | 10.1 / 12.8 | 3.4 / 1.6 | 14 / 3,665 | |

Converged on the stated numbers with sun_radiance_scale 0.03, sun_bloom_sigma_sun_radii 0.8, sun_bloom_weight 0.8 (all else as
the shot): the core is a near-white plateau 8.6 per cent of H wide with a soft edge. Short of the reference: mean within 0.04 H is
whiter than the reference's (255, 242, 233) against (254, 229, 209) (13 and 24 levels high in green and blue), and by eye
(`r8c/proofs/r02_sun_sbs.png`) the plateau is ROUND (about 7.9 per cent tall) where the reference's blaze is flattened along the
limb; a Sun-only bloom that is isotropic cannot flatten it. The nearest in colour is 0.01, 0.8, 0.8 (0.04 H (254, 222, 208)
against (254, 229, 209)) but its plateau is 6.8 per cent wide, just under the 7 per cent bound. Not written into `shots/ref-r02.json` and no full still (waits for the
report). Q2 (white layer) is unchanged.

## Claim ledger rows (new)

| Item | Status | Spec key |
|---|---|---|
| Thin decks seen edge-on (Gaussian in height, own optical depth, Angstrom, albedo, g), in extinction, Sun-path table and scattering | modelled mechanism; deck heights and optical depths ART-DIRECTED within stated physical ranges (background stratospheric aerosol 0.004; sub-visual to thin cirrus 0.03 to 0.05; boundary-layer haze 0.1) | `limb_atmosphere.decks` (unused by any shot) |
| Forward diffraction lobe on aerosol and deck phase functions, (1 - w) CS + w HG | modelled form (two-lobe fit); weights and lobe widths ART-DIRECTED | `limb_atmosphere.forward_peak` (unused) |
| Cloud tops with height from the cover map (cover -> top height curve), opaque, Lambert, self-shadowed, lit by the model's sunlight | ART-DIRECTED curve on data-derived cover; no in-cloud scattering, no cloud shadow on the air | `limb_atmosphere.cloud_tops` (unused) |
| R02 Sun-only roll-off (proof value 0.03, 0.8, 0.8) | ART-DIRECTED (camera), proposed, not applied | `sun_radiance_scale`, `sun_bloom_*` |

## Tests and wall time

`tests/test_limb_structure.py` (new, 6 tests): no shot sets the new keys; the keys are validated (and cloud tops refuse the shell);
decks integrate to their optical depth; the forward-peaked phase is normalised; mechanisms off equal the git-HEAD model bit for bit;
the cloud-top curve and an opaque lit hit. No existing test changed. Lane total 364 passed (358 before), 459 s. Wall time of the
whole proof: about 40 minutes (R03 proofs 30 to 261 s each at 480 x 270; R02 composites 6 to 19 s each); a full 1080 R03 still
with the decks at 64 view samples would cost about 16 x 122 s plus the surface, about 35 minutes on these four shared CPUs.

---

# Earth scene, round 8: disc views (round 8 part 2; current state for the disc views, and the limb-view follow-up; 17 December 2026)

Maker's notes, not a review or an acceptance. Measured with the reviewer's own rules (round 7 and round 8 review scripts:
desert = R > G + 15 > B + 30 and L > 60 inside 0.9 r, saturation (max - min) / max; green = G above R and B; ocean = blue-dominant
pixels with L 10 to 80; limb shares at columns 15/30/50/70/85 per cent, white L > 170 and |R - B| < 40, warm R - B > 40, blue
B - R > 40 and L > 30; clipped = any channel at 250 or more). Scratch outputs (not in git): `render/final8/` (R01, R02),
`render/final8b/ref-r03_0001.png`, `render/plates4/` (PL-1, 2 at frame 355, 3, 6, 7, 9, 10, 13), `render/plates4k/` (4K). Contact
sheets in git: `evidence/earth-disc-contact-round8.jpg`, `evidence/earth-plates-contact-round8.jpg`,
`evidence/earth-limb-contact-round8b.jpg` (labelled; no reference picture in any of them).

## What changed

- Hue-limited surface grade (`surface.hue_limited`, new keys `desert_*`, `vegetation_*`, `water_*`; `earth_spec.hue_grade_hsv` is
  the numpy form of the shader chain in `earth_scene.py`). Blender's HSV hue is taken in linear light; bands are smoothsteps
  over hue: arid 0.00 to 0.13 (full from 0.03 to 0.105), vegetation 0.13 to 0.46 (full from 0.155 to 0.40). Values for every disc
  view (`author_shots.SURF8`): base saturation 1.05 (round 7: 1.25 on everything), desert saturation 0.9 and value 1.05,
  vegetation saturation 1.2, value 2.0 and hue shift +0.04, water (the water mask) value 3.5 and saturation 0.5. The four limb
  views keep their round 8 surface. R05 and R06 pass their references and keep their round 7 grade and renders (owner directive of
  20:20 UTC: preserve the qualifying results); their spec files are unchanged from round 7. R04, PL-4, PL-5, PL-11 and PL-12 carry
  the new grade in their spec files but were not re-rendered.
- PL-6 sea ice: `derive_sea_ice.py` composites the sea ice of NASA's 2002 `land_ocean_ice_2048.tif` (record: `assets.md` 0.5)
  onto the June 2004 working copy, over water only (`day_8192_june_ice.png`). Ice rule: darkest channel at least 200, channel
  spread at most 40, pixel centre at or poleward of 50 N. It is a composite of the 2002 file's ice on a 2004 base at 2048 px
  (about 20 km per pixel); it shows that composite's extent, not a measured June extent.
- PL-6 banding: cause found. In the linear EXR the dark sea is smooth (blue 0.02413 to 0.02400 across the arcs) while the PNG
  sat flat at 20 then 22: 8-bit quantisation of the graded image. Fix: `atmosphere_pass.dither_8bit` (PL-6 only) writes the AgX
  result at 16 bits and reduces it with an 8 x 8 ordered (Bayer) dither, deterministic; error at most one level, mean kept.
- PL-13: `clouds.fade_north_deg [68, 72]` ramps the cloud cover linearly to zero between 68 and 72 N, in both the shader and the
  pass's cloud alpha; on this plate only.
- Frame counts from `production/audiovisual/earth-stops/timing/timing-v3.json` (not edited): MV-1 358, MV-2 226, MV-3 419
  (round 7, timing-v2: 360, 238, 456). `author_shots.py`, `shots/mv-1/2/3.json`, PL-2's notes and the tests moved.
- Trace cache (`atmosphere_pass.trace_cache`, on for MV-1, 2, 3 only). With it on, the pass traces in the planet's spin-free
  frame (the spin is a rotation about the polar axis, which commutes with the WGS 84 z scale, so the atmosphere problem is the
  same every frame) and keeps the ground and cloud-shell integrals, hit masks and shell hit points of the process's last view;
  per frame only the cloud alpha is looked up again (the spin enters only there). The key is a sha256 of the camera origin, the
  Sun direction and the frame matrix in that frame, the render size, chunking, every `atmosphere_pass` key, the camera, the
  flattening, the clouds and layers blocks, the limb block, and the source of `atmosphere_pass.py`; a moving camera or Sun misses.
  The tables cache is used with it.
- R03 (item 7a): a hue- and saturation-keeping tone map for this view only (`limb_atmosphere.tone_map: max_rgb_shoulder`,
  scale on the largest channel with toe 1.3 and white 0.95, blue-only saturation 2.0, exposure 2.6; no Blender), then the Sun
  moved from 0.4 deg below to 0.1 deg above the geometric limb (not drawn) and re-rendered once.
- R02 (item 7b): the Sun's radiance scaled by 1e-3 with a narrow Sun-only bloom (sigma 0.5 Sun radii, weight 0.6) so the core
  sits below the clip; the glare and ground glow come from the unscaled Sun, coloured by the light at the core's base (lowest
  quarter of the lit Sun rows, `glare_colour_from_base`), wider halo (r0 3 Sun radii, beta 1.1, strength 0.0035); exposure 3.35.
  The Sun's position is unchanged.
- PL-7 (item 7c): the night-side floor is neutral (the albedo's luminance, `night_floor_neutral`) and lower (0.006, was 0.02).

## Review items (before -> after)

| id | status | numbers |
|---|---|---|
| P2 arid land over-saturated (M) | FIXED on R01, PL-1, PL-3; PARTLY on PL-9; R06 not changed | desert saturation and median: R01 0.541 (144, 109, 61) -> 0.36 (151, 125, 95), reference 0.355 (154, 133, 101); PL-1 0.541 -> 0.357; PL-3 0.554 -> 0.342; PL-9 0.643 -> 0.459 (the terminator side stays warmer). R06 keeps round 7 (0.654) because it passes; the new grade gave 0.464 in a trial render that is not delivered |
| R01-2 blue land (M) | PARTLY | Congo (18 to 21, 34 to 37, 34) -> (13 to 19, 46 to 51, 34): green above blue and visibly green; green share 6.75 -> 10.32 per cent (reference 27.3, but the reference shows the Americas and ours Africa and Arabia, so the share is partly the view) |
| P5 ocean too dark (L) | FIXED | ocean at disc centre (21, 30, 43) -> (32, 40, 53), reference (31, 41, 52) |
| no pale ring or veil | FIXED (no ring); ratio below the aim | ocean rim / centre luminance 1.096 -> 0.851 (aim about 1.05, reference 1.093): the water lift is uniform, so the rim now reads darker than the centre rather than paler |
| R01-5 top-limb rim step (L) | NOT FIXED | largest one-pixel step at the top limb 47.2 -> 47.2 (not in this brief) |
| N4 PL-6 open polar sea (H) | FIXED as a composite | the central Arctic is ice from the 2002 file (pole rows cover 0.980); 2,310,604 texels of the 8192 map have cover above 0.5 |
| P7 PL-6 black polar sea (L) | FIXED with N4 | the pole is white ice, not near-black water |
| PL-6-2 one-level banding (L) | FIXED | longest run of one identical colour along a row in the dark sea 292 -> 26 px, mean run 5.6 -> 1.5 px; dither error at most 1 level |
| N9 PL-13 polar murk (M) | FIXED as briefed | cloud cover 0 north of 72 N, linear from 68 N. New: the January base map shows the central Arctic as open dark water where the cloud hid it; the ice composite was briefed for PL-6 only |
| N8, R05-3 night lights soft, DMSP era (M, L) | NOT FIXED | no new source is authorised; left as they are; R05 kept as round 7 |
| R03-2 / Q3 R03 dull, flat (H) | PARTLY | 7a step 1 (tone map, same linear render): warm median (122, 65, 0) L 72 -> (192, 119, 47) L 128.3, reference (209, 119, 30) L 134.8; blue saturation 0.728 -> 0.957 (reference 0.92); bright yellow-orange 1.92 -> 6.68 per cent (6.1); pale 9.12 -> 4.83 (5.17); 0 clipped; shares white 0.0 -> 2.4 to 2.5, warm 9.5 to 9.9 -> 10.8 to 10.9, blue 19.5 to 19.7 -> 26.1 to 26.2 (reference blue 16.9 to 22.5). Step 2 (Sun 0.1 deg above the limb, re-rendered; the delivered R03): warm 13.6 to 13.9, blue 27.0 to 27.1, warm median (193, 104, 31) L 117.5 saturation 0.775 (0.846), blue (8, 101, 186) saturation 0.94, 0 clipped. Structure not fixed: high-pass RMS in the air 1.21 -> 1.79 (reference 14.4), gradient p99 6.6 -> 6.8 (51.7). Step 3 (a layered aerosol) not attempted |
| R02-1, Q1 Sun not a sunrise, hard core (M) | PARTLY | clipped 5,155 -> 1,483 px (all within 3 r, red channel only in the inner glare); core maximum (255, 243, 233), no pixel with all channels at 245 or more; ring below the Sun at 2 to 3 r (212, 96, 19) -> (157, 39, 8), reference (200, 42, 30). By eye the core is now smaller and softer than the reference's blaze |
| R02-2 no red ground glow (M) | FIXED by the numbers | glow box (32.3, 8.1, 0) -> (47.2, 4.7, 0), reference (42.2, 0.5, 2.0); red reach 6.4 -> 8.5 r (8.2); column at 2 widths (111, 37, 0) -> (100, 15, 0), reference (126, 0, 4); bottom quarter (3.7, 1.5, 0.4) -> (9.9, 1.9, 0.4), reference (5.7, 0.2, 0.5) |
| Q2 R02 white layer thin (L) | NOT FIXED | white 2.2 to 2.9 -> 2.4 to 2.9 per cent (reference 4.2 to 4.6) |
| Q4 PL-7 desert reads lit (M) | FIXED | desert box (rows 900 to 1080, columns 0 to 700) (38.8, 16.5, 0.2) L 18.5 -> (5.4, 3.8, 1.7) L 3.6, neutral |
| PL-all-1 plates not 3840 x 2160 (M) | NOT FIXED | the 4K renders of PL-1 and PL-8 were queued and then cancelled before they started (owner directive, 20:20 UTC: no full renders before the proofs); costs below are estimates |

## Trace cache: equality and cost

- Bit-identical: MV-1 frames 100/101 and MV-2 frames 50/51 at 192 x 108 and 96 x 54 (test): every output array of the cached
  second frame equals a fresh computation of that frame (`np.array_equal`). Against the round 7 path (spin in the trace frame)
  the arrays differ by rounding only: at most 2.5e-12 (MV-1 9.6e-13); the test bound is 1e-9.
- Seconds per frame, 1920 x 1080, 4 CPUs, other renders running: pass on a cache miss MV-1 147 s, MV-2 242 s; on a hit 0.8 s and
  1.0 s; whole `finish` (pass, composite, blur, EXR, AgX grade) on a hit 2.4 s (miss 128 s).
- Per frame before -> after (round 7 surface seconds kept): MV-1 174 -> about 61 s, MV-2 276 -> about 83 s, MV-3 (2560 x 1440)
  156 -> about 56 s (MV-3's hit not measured; scaled by pixel count). Clip totals, one miss each: MV-1 358 x 61 + 115 = about
  6.1 h (was 17.3 h), MV-2 226 x 83 + 196 = about 5.2 h (was 17.3 h), MV-3 419 x 56 + 105 = about 6.5 h (was 18.2 h); all three
  about 17.9 h, was 52.8 h, on 4 CPUs. The clips were not rendered. The surface pass is now the whole cost.

## 3840 x 2160 (estimates, not rendered)

Surface and pass both scale with the pixel count (4 x). PL-1 at 1080 took 174 s surface and 124 s pass with other jobs running, so
about 20 min at 3840 x 2160. PL-7: 55 s surface and 330 s pass, so about 26 min, over the brief's 20-minute limit. PL-8: 66 s and
167 s, so about 16 min. None was rendered: the queued PL-1 and PL-8 runs were cancelled before they started (owner directive,
20:20 UTC).

## Convergence proofs (owner directive, 20:20 UTC; reviewer rules, reference measured with the same rule)

| view | measure | reference | round 7 / 8 | proof | inside? |
|---|---|---|---|---|---|
| R01 | desert saturation; median | 0.355; (154, 133, 101.5) | 0.541; (144, 109, 61) | 0.36; (151, 125, 95) | yes |
| R01 | vegetation G - B (Congo boxes) | about +8 | 0 to +3 | +12 to +17 | yes |
| R01 | green share inside 0.99 r | 27.32 per cent (the Americas) | 6.75 | 10.32 | no (partly the view: Africa and Arabia face the camera) |
| R01 | ocean at disc centre | (31, 41, 52) | (21, 30, 43) | (32, 40, 53) | yes |
| R01 | ocean rim / centre luminance | 1.093 | 1.096 | 0.851 | no (darker rim, not a pale ring) |
| R02 | ring below the Sun, 2 to 3 r | (200, 42, 30) | (212, 96, 19) | (157, 39, 8) | green yes; red low |
| R02 | red glow reach | 8.2 r | 6.4 r | 8.5 r | yes |
| R02 | clipped pixels; beyond 3 r | band clipped in the reference | 5,155; 0 | 1,483; 0 | core below the clip in all channels at 245 |
| R02 | white share (columns 15 to 85 per cent) | 4.2 to 4.6 | 2.2 to 2.9 | 2.4 to 2.9 | no |
| R03 | warm median colour, luminance, saturation | (209, 119, 30), 134.8, 0.846 | (122, 65, 0), 72, 1.0 | re-grade (192, 119, 47), 128.3, 0.749; Sun at the tangent (193, 104, 31), 117.5, 0.776; tangent at exposure 2.9 (207, 110, 35), 124.9, 0.76 | luminance yes; colour near |
| R03 | blue saturation | 0.92 | 0.728 | 0.93 to 0.96 | yes |
| R03 | pale air | 5.17 per cent | 9.12 | 4.67 to 4.83 | yes |
| R03 | white share (centre column) | 1.1 (0.0 to 2.8) | 0.0 | 2.3 to 2.5 | no |
| R03 | blue share | 16.9 to 22.5 | 19.5 to 19.7 | 26.1 to 28.5 | no |
| R03 | high-pass RMS in the air; gradient p99 (360-row rule) | 20.4; 93.0 | 1.21; 6.6 | 1.72 (quarter size, Sun at the tangent) to 1.79; 6.7 to 6.8 | no: about one twelfth |

Proofs that a grade cannot close the gap (from the existing linear files, no new render): R02's white share stays at 2.4 to 3.5
per cent for every AgX exposure from 3.35 to 4.2 and every soft linear cap tried (clipping rises from 1,483 to 33,007 pixels),
and at 0.6 per cent under the hue-keeping shoulder. R03's white share stays at 2.3 to 2.5 per cent for every tone white from 0.78
to 0.95 and exposure 2.6 to 2.9. Both are the shape of the band, not its grade.

Verdict (maker's, not a review): R01 converged on desert, vegetation colour and ocean; the green share and the rim ratio are
open, the first mostly the view. R02 converged on the glow (colour, reach, no clipping beyond 3 r); the white layer did not, and
the glare's halo also reddens the sky above the band. R03 did NOT converge: its colours are near the reference, but the fine
structure is about one twelfth of the reference after the re-grade and after the Sun was moved to the tangent. What the model
lacks: (a) cloud tops with height. The clouds are a textured alpha shell at 1.0015 R from a map with about 20 km texels, with no
vertical extent and no self-shadowing, so nothing at the limb can be lit from the side and cast the dark and bright bands the
reference shows. (b) Layered aerosol. The troposphere's aerosol is one exponential and the stratosphere's is one Gaussian at
20 km, so the band can only be smooth. (c) The forward-scattered direct sunlight through those layers that makes the reference's
yellow core. Further grading will not close R03.

Wall time on this machine (4 CPUs, other jobs running): one full 1080p still, R01 337 s from start to finish (surface 212 s, pass
93 s; PL-10 265 s). One frame of a moving shot without the cache: MV-1 frame 355 (PL-2) 228 s (surface 72 s, pass 123 s; round 7
alone 174 s). With the trace cache, a frame after the first is the surface plus about 2.4 s (measured `finish` on a hit).

## Tests

`tests/test_round8b.py` (new, 16 tests with the parametrised cases): hue keys need `hue_limited` and are bounded; the hue grade
acts on its own band only; disc views carry the grade and limb views do not; the ice record is pinned in the script and
`assets.md`; the ice rule (bright, neutral, poleward of 50 N) and the water-only composite; with `EARTH_DATA_DIR`, the ice file's
bytes and sha256; PL-6 uses the ice map and the dither; the dither keeps the mean and breaks a flat step; the PL-13 fade and its
validation; the timing-v3 counts; the trace cache off by default and on for the clips only, bit-identical on MV-1 and MV-2 frame
pairs, within 1e-9 of the round 7 path, and missing when the Sun moves; the R03 tone map keeps hue and never clips; R02 and
PL-7 keys. Changed in kind (each says so in a comment): `test_scene_spec.py::test_r01_exposed_below_clipping_and_rough_water`
(round 7: surface exactly saturation 1.25 and value 1.0; now the hue-limited grade with desert below 1 and vegetation and water
above 1); `test_scene_spec.py::test_round2_defaults` (the surface defaults gained the new keys, all at no change);
`test_limb_round8.py::test_glare_kernel_conserves_its_stated_energy_and_falls_off` (R02's wider halo loses about 17 per cent off
frame: the more-than-95-per-cent check now runs on the round 8a halo shape, and R02's own halo must keep more than 80 per cent);
`test_plates.py` clip counts and the MV-3 frame test moved from timing-v2 to timing-v3. The disc-view guarantee test
(`test_limb_round8.py::test_disc_views_atmosphere_output_is_unchanged`) is unchanged and passes: the grade is in the surface
pass, not the atmosphere pass. Lane total: 358 tests pass (the whole `tests` folder of this lane, run from `docs/media-studio/render`).

## Not done, and why

- R03's layered aerosol (7a step 3): not attempted, by the directive's rule; steps 1 and 2 left the band without fine structure
  (what the model lacks: see the verdict above).
- R02's white layer (Q2): a higher exposure clips the band.
- 4K renders: cancelled before they started (directive); estimates above.
- R04 and PL-11: not mine (they wait for NASA's 8192 cloud file or the owner's decision); not reframed, not re-rendered.
- Night lights (N8, R05-3): no new source is authorised.
- R01-5 rim step, the ocean rim ratio below the aim, and R06 / PL-9 desert still warmer than the reference on the terminator side.
- No moving shot rendered; no review.

# Earth scene, round 8: limb views (current state for R02, R03, PL-7, PL-8; 17 December 2026)

Maker's notes, not a review or an acceptance. Nothing here claims COMPARABLE: an independent reviewer decides that. Round 8 changes
the APPROACH for the four limb views only (R02, R03, PL-7, PL-8). Every other shot (R01, R04, R05, R06, PL-1, 2, 3, 6, 9, 10, 11,
13, the moving shots) is written and rendered exactly as in round 7 (`tests/test_limb_round8.py::test_disc_views_atmosphere_output_is_unchanged`
compares a disc view's pass arrays with a fixture made from the round-7 code). Scratch outputs (not in git): stills
`render/final8/ref-r02_0001.png`, `ref-r03_0001.png`, plates `render/plates4/pl-07.png`, `pl-08.png` under the session scratch
folder; contact sheet in git: `evidence/earth-limb-contact-round8.jpg` (four views, labelled; no reference picture in it).

## Diagnosis, with numbers (before writing the model)

(a) Framing. Kilometres per pixel at the tangent point, round 7: R03 0.359 (120 mm, camera 402 km up, 2,301 km to the
tangent point), R02 0.507, PL-7 0.751, PL-8 0.925 (600 km up, 2,831 km). The reference R03 was bounded two ways from its
own picture: the air that passes the reviewer's colour rules spans about 37 per cent of its height, and the same span in
our model is about 62 km, so its frame is about 168 km tall at the tangent point; or its warm band is the troposphere
(0 to 15 km) over 14 per cent of its height, so about 104 km. Its frame is therefore 100 to 170 km tall against our 388 km:
a lens 2.3 to 3.9 times longer (about 275 to 465 mm). Framing alone multiplies every layer's share of frame height by about
2.4. Round 8 R03: 360 mm, 0.120 km per pixel, a frame about 129 km tall.

(b) Radiometry (R03, round 7, one column, scene-linear before the view transform). The blue peak is 0.42 at 25 km; exposure
3.5 multiplies it by 11.3 to 4.8, and AgX desaturates everything from about 12 to 39 km to near-white (218, 230, 250) although
blue is 4.4 times red at 25 km in linear light. The white tube was exposure and view transform, not physics. The warm layer at
4 km had red 0.053, eight times dimmer than the blue peak, so no exposure could show both.

(c) Physics. The round-7 pass is already spectral (16 wavelengths) and carries Hillaire's multiple-scattering table (its head
comment "NOT modelled: multiple scattering" is stale; left as is, outside this round's dispatch-only edits). Ozone was a tent
25 +- 15 km of about 300 DU (0.028 optical depth at 550 nm), present in both the sunlight table and the view march. What it
lacked for twilight: the Sun's finite size and refraction (a hard geometric shadow; the lower air simply unlit), a low aerosol
layer with a wavelength dependence (Mie was wavelength-independent, total about 0.025), and a Sun drawn from the model's own
transmittance. Multiple scattering, measured on one R03 column with the new model: about +2 to 3 per cent in the lit air
(the Sun is only 0.4 deg below the limb, so most of the column is directly lit) and +58 per cent in the shadowed lowest air
(0.0038 against 0.0024 single scattering at -0.8 km). More aerosol (optical depth 0.15 to 0.2) darkens the lowest layer
(double grazing extinction), so it is not the fix.

## The model (new modules `limb_atmosphere.py`, `limb_spec.py`; selected per shot by the spec block `limb_atmosphere`)

`limb_atmosphere.LimbAtmosphere` subclasses the round-4..7 `atmosphere_pass.Atmosphere`, so the view march, the shell
geometry and the Hillaire multiple-scattering table are the same code, fed with new coefficients:

- Spectral: 24 wavelengths, 380 to 700 nm, through the CIE 1931 2-degree functions (Wyman, Sloan and Shirley 2013 fit, as the
  pass) to XYZ and scene-linear Rec. 709, white-balanced on a 5772 K Sun; a flat spectrum comes out neutral (tested).
- Rayleigh: the pass's 440 nm sea-level coefficient scaled as lambda^-4, the pass's scale height.
- Ozone: Gaussian number density (peak 22 km, sigma 7 km) normalised to 300 DU (1 DU = 2.6867e20 molecules per m2), times
  the pass's ozone cross-section table (after Bruneton's implementation of the Serdyuchenko et al. 2014 measurements); in
  the sunlight table, the view rays and the multiple-scattering table (tested: the column integrates to 300 DU).
- Lower aerosol: optical depth 0.10 at 550 nm, scale height 1.2 km, Angstrom exponent 1.3, single-scattering albedo 0.95,
  Cornette-Shanks phase g 0.75 (stated values of a clean continental background, not fitted to a measurement). Thin stratospheric
  aerosol: 0.005 at 550 nm, Gaussian at 20 km (sigma 4 km), Angstrom 1.5, g 0.7.
- Multiple scattering: Hillaire 2020 ("A Scalable and Production Ready Sky and Atmosphere Rendering Technique") isotropic
  table, enough here because the measured multiple-scattering share is small where the air is lit and matters only as fill in
  the shadowed lowest air, which an isotropic second-and-higher-order term carries (comparison in (c)).
- The Sun's angular size and refraction: sunlight at each point is averaged over 4 chords of the solar disc; a chord is lit
  when its refracted elevation clears the local horizon; the lift is the grazing bending delta(h_t) = 0.0201 rad x
  exp(-h_t / 8 km) (twice the 34 arcmin horizon refraction), half of it while the ray is still descending to its tangent
  height; above the horizon Bennett's (1982) formula. Result: a soft shadow edge and refracted light in the geometric shadow
  (tested).
- R02 Sun: true angular radius, linear limb darkening u = 0.6, radiance L0 = E / Omega / (1 - u/3), drawn behind the air:
  each pixel's ray is bent by the refraction of its own tangent height and dimmed and coloured by its own spectral
  transmittance, so the disc is flattened and its base reddens and fades by itself (no strip); rays that end on the planet
  show no Sun (tested).
- Clouds and ground are lit by the same transmitted, refracted sunlight table, so the ground under R02's Sun takes the red of
  that light; nothing is painted.
- Determinism: numpy only, no randomness; two builds are bit-identical. Frame-independent tables (sunlight, multiple
  scattering, sky irradiance) are cached as `.npz` under `<data dir>/limb_tables/`, keyed by a sha256 of the atmosphere and
  limb parameters and the model version ("limb-v8.2") (tested).

Dispatch lines in the shared files (the only edits there): `atmosphere_pass.py` compute(): the `if v.get("limb_atmosphere")`
branch that builds `limb_atmosphere.atmosphere(v, data_dir)` (5 lines replacing 1); finish(): the same test choosing
`limb_atmosphere.composite` and skipping the old composite and threshold bloom (7 lines replacing 3). `earth_spec.py`: the
allowed top-level key `limb_atmosphere`, and 7 lines validating it through `limb_spec.validate_limb_atmosphere` (absent or null
= the analytic pass as before). `earth_scene.py`: unchanged. `author_shots.py`: the round-8 block before `main()` (the
`LIMB8` values, exposures, R02 glare, R02 Sun direction, R03 camera, PL-7 floor, PL-8 star gain).

## Parameters

PHYSICAL (stated values, with the sources above): 24 wavelengths 380 to 700 nm; ozone 300 DU at 22 km, sigma 7 km; aerosol 0.10
at 550 nm, H 1.2 km, Angstrom 1.3, SSA 0.95, g 0.75; stratospheric aerosol 0.005 at 20 km, sigma 4 km, Angstrom 1.5, g 0.7;
refraction 0.0201 rad grazing, refraction scale height 8 km; 4 disc chords; limb darkening u 0.6; Rayleigh, Mie and the
air's density as the round-4 pass.

ART-DIRECTED (listed with value, for the claim ledger):
- One exposure per shot: R02 3.25, R03 0.8, PL-7 3.5, PL-8 6.0 (6 is the spec maximum).
- R02 camera glare, applied to the Sun layer only: strength 0.008 (fraction of the Sun's energy spread), Gaussian core sigma
  0.5 Sun radii (weight 0.05), Moffat halo r0 1.0 Sun radius, beta 1.6 (weight 0.95). The air band is not bloomed.
- R02 geometry: the Sun's centre geometrically 20 km below the limb's tangent (round 7: 8 km above), so refraction lifts it into
  the lowest air as in the reference; same camera as round 7.
- R03 camera: 360 mm (round 7 120 mm), pitch 19.26 deg, so the limb's foot sits about 190 rows below the centre.
- PL-7: night-side floor 0.02 (round 7 0.005), a moonlight and airglow stand-in, as PL-5 and R05; credit it.
- PL-8 stars: star_gain 0.35; hidden where the air's luminance passes 2e-5 to 1e-4 (scene-linear, smoothstep), and always
  multiplied by the view ray's transmittance.

## Measured (1920 x 1080, 48 samples, 4 CPUs; reviewer's colour rules: white L > 170 and |R - B| < 40; warm R - B > 40; blue
B - R > 40 and L > 30; clipped = any channel at 250 or more; shares of frame height, columns 288 / 576 / 960 / 1344 / 1632)

R02 (round 7 -> round 8): white about 4.3 -> 2.2 to 2.9 (target 4.2 to 4.4); warm about 2.8 -> 2.1 to 2.7 (target 2.7 to 2.9);
blue about 6.4 -> 6.0 to 6.6 (target 6.2 to 6.5); the column through the Sun (1344) is excluded. Clipped 26,442 -> 5,155, all of
them within 3 Sun radii of the Sun's centre (red channel of the core and glare; 0 beyond 3 radii; band outside 10 radii 17,757 ->
0). The Sun is the brightest object: a white core (all channels 245 or more) 45 px wide and 14 px tall (true diameter 42 px:
flattened to 0.31 by refraction), its centre at about 5 km tangent height, orange-red at its rim; band peak away from it 233.
Glare ring means (R, G, B): 1 to 1.5 radii (255, 217, 201), 2 to 3 (228, 165, 132), 5 to 6 (109, 75, 72), 9 to 11 (42, 32, 34).
Ground under the Sun (more than 3 radii below, within 6 radii either side) (22, 6, 0), round 7 lower frame (2.8, 2.1, 0.9);
down the Sun's column (255, 185, 156) at row 690, (231, 115, 48) at 710, (141, 50, 0) at 740, (63, 17, 0) at 780.

R03 (round 7 -> round 8): white 4.3 -> 0.0 (target 0.0 to 1.1); warm 3.1 -> 9.5 to 9.9 (target 9.2 to 15.8); blue 8.7 -> 19.5 to
19.7 (target 17.8 to 22.5); clipped 3,990 -> 0; band peak luminance 169, highest channel 197. At 330 mm (first round-8 render)
warm was 8.6 to 9.1 and raising the exposure did not add warm (1.0: white 2.5, warm 9.1; 1.5: white 5.5, warm 9.2): the warm
share is set by the model and the framing, the white share by the exposure, so the lens went to 360 mm and the exposure stayed
0.8, which keeps the white line inside the reference's bound.

PL-7: white 0.0 to 1.5, warm 1.4 to 14.0 (the left columns cross lit desert), blue 4.0 to 4.3; clipped 0; band peak 199.
Surface mean (round 7 -> 8) (2.6, 0.9, 0.1) -> (9.4, 4.7, 0.5), maximum 23 -> 63. Stars off.

PL-8: band peak luminance (no stars) 19 to 38 -> 89; warm 0.4 to 1.3, blue 3.2 to 3.8; clipped 0. Star peaks (local maxima
where the star layer adds more than 8): 795, of which 0 inside the visible band (band luminance above 20) and 0 where the air
is brighter than the star; median star peak 53 (round 7: 81, 31 peaks within 12 rows of the band).

## Round-7 review items (fixed / partly / not fixed; before -> after)

- R02-1 (Sun not a sunrise): PARTLY. Brightest object, flattened (0.31), white core with an orange-red rim and glare fading
  from about 2.5 to 10 radii (see the ring means), at the foot of the band as in the reference; the glare is orange rather than
  the reference's deep red.
- P3 (straight strip at the Sun's base): FIXED. The base is the refracted disc dimmed by its own transmittance; no strip.
- R02-2 (surface near black, no red glow under the Sun): PARTLY. The glare and the ground's own reddened light give a red-orange
  glow under the Sun ((231, 115, 48) 50 rows below its centre); the rest of the ground stays near black (rows 800 to 1080 mean
  (3.7, 1.5, 0.4)), which is the reference's look too.
- R02-3 (clipping): FIXED for the band (17,757 -> 0 outside 10 Sun radii); 5,155 clipped pixels remain in the Sun's core and
  inner glare, as the brief allows.
- R02 layering: white 4.3 -> about 2.6 (target 4.2 to 4.4); warm and blue at or near target. A higher exposure (3.5) adds about
  0.3 to white and clips about 140 band pixels; left short.
- P1 (High, R03 inverted layering): FIXED by the reviewer's measures (white 4.3 -> 0.0, warm 3.1 -> 9.5 to 9.9, blue 8.7 -> 19.5
  to 19.7, all inside the reference's ranges; clipped 3,990 -> 0). The look still falls short (see the comparison below).
- R03-1 (narrow warm band): FIXED by measurement. 103 to 107 rows of warm at 1080 (round 7 14 to 34; the reference scaled 99 to
  171), at the low end of the reference's range.
- R03-2 (no lit troposphere, no lit cloud tops): NOT FIXED. The ground and clouds in front of the limb are past the terminator
  for this Sun depression (0.4 deg below the limb at the tangent point, further below at the nearer ground), so they are in the
  planet's shadow; the warm body reads as air, not lit cloud. Surface mean (0.01, 0.0, 0.0).
- R03-3 (clipping): FIXED. 3,990 -> 0.
- R03-4 (limb restraint): FIXED by measurement. White 4.3 -> 0.0 per cent; no hard outline at the top of the air.
- P6 (dark streaks inside the orange line): NOT FIXED. Thin dark lines still run inside the warm band near both ends (the
  review points at the cloud-shell shadow term at grazing incidence); not investigated this round.
- N1 (PL-8 stars over the air): FIXED by measurement. 0 star peaks inside the visible band or where the air is brighter.
- N2 (PL-8 limb does not read): PARTLY. Band peak 19 to 38 -> 89; a warm line under the blue now reads, but it is far below
  R03's (the exposure is at the spec maximum, 6).
- N10 (PL-7 surface black): PARTLY. Surface mean (2.6, 0.9, 0.1) -> (9.4, 4.7, 0.5); land reads, the ocean stays near black
  and only a few clouds show.

## Compared with the private references (by eye, scratch only; no reference is copied into the repository)

R02: the reference's Sun is a small flattened white-yellow core at the foot of the band with a deep red glare that runs onto
the dark ground; ours has the core and the position, but its glare is orange rather than deep red and the glow under it is a
rounder, warmer patch. R03: the reference's blue is a saturated mid-blue and its warm troposphere is bright yellow-orange with
cloud structure; ours is a darker, less saturated blue over a broad pale grey-blue overlap zone, and a dull brown-orange
band with no cloud structure. PL-7 and PL-8 have no direct reference.

## Tests

`tests/test_limb_round8.py` (15 tests, no Blender, small inputs): only the four limb shots select the model; the spec block's
required keys and bounds; a disc view's pass arrays equal a fixture made from the round-7 code (`tests/data/disc_views_round7_48x27.npz`,
R01 and PL-3 at 48 x 27); a flat spectrum is neutral; the ozone column is 300 DU; the aerosol optical depth and its Angstrom
law; energy bounds (transmittance in [0, 1], sky irradiance below its single-bounce bound); transmittance falls with path;
twilight colour order with height at a fixed Sun depression; multiple scattering matters more in the shadowed lower air;
refraction lights the geometric shadow with a soft edge; the Sun is behind the air, flattened, redder and dimmer at its base;
the glare kernel's energy; the star rule; determinism and the disk cache. Two round-7 tests were reversed and changed in kind
(each says so in a comment): `test_scene_spec.py::test_r02_is_an_edge_on_sunrise_with_the_sun_at_the_limb` (round 7: the
Cycles Sun disc and threshold bloom on, the Sun's centre geometrically within 2 deg above the limb; round 8: the limb model's
Sun and glare on, the Cycles disc and bloom off, the centre geometrically just below the limb with refraction on) and
`test_round7.py::test_sun_disc_keys_are_bounded_and_default_to_the_round_six_disc` (R02's Cycles disc is now off; the round-7
disc values are checked on a copy). Lane total: 341 tests pass (326 before).

## Not done, and why

- Lit cloud tops in R03 (see R03-2): needs a different Sun depression or camera, which would change the agreed view; not
  attempted inside the time box.
- The view rays' own refraction (the limb drawn about 1 km low), polarisation, airglow, non-isotropic higher orders.
- R02 white share (about 2.5 to 3 against 4.2 to 4.4): a higher exposure clips the band; left short.
- No 4K still, no moving shot, no review.

## Cost per frame (1920 x 1080, 4 CPUs, other jobs at times)

| view | surface (Cycles, 48 samples) | limb pass | composite, Sun, glare, grade | round 7 pass |
|---|---|---|---|---|
| R02 | 79 s alone (115 s with other jobs) | 270 to 312 s | about 4 s | not re-measured |
| R03 | 72 s alone (144 s with other jobs) | 495 s (330 mm) to 576 s (360 mm, other jobs running) | about 3 s | not re-measured |
| PL-7 | 55 s (round-7 surface reused: camera unchanged) | 261 to 288 s | about 2 s | 187 s |
| PL-8 | 66 s (round-7 surface reused: camera unchanged) | 167 s | about 2 s | 134 s |

The frame-independent tables are built once per parameter set and then read from the disk cache. The pass's time is the view
march at 24 wavelengths (`_tau`, the multiple-scattering lookup and the per-channel integration dominate in a profile). PL-7 and
PL-8 were finished by `limb_atmosphere.composite` from the pass's arrays on the round-7 surface EXRs (the same calls as
`atmosphere_pass.finish`); R02 and R03 ran end to end through `earth_scene.py`.

# Earth scene, round 7 (current state for every view except the four limb views of round 8, 17 December 2026)

Maker's notes, not a review or an acceptance. No still of round 7 has had an independent review; none is accepted for the film. Scratch folders
`final7/` (R01 to R06) and `plates3/` (PL-1, 2 at frame 355, 3, 6, 7, 8, 9, 10, 11, 13); nothing rendered is in the repository except the two contact sheets
`evidence/earth-ref-stills-contact-round7.jpg` and `evidence/earth-plates-contact-round7.jpg`. PL-4, PL-5 and PL-12 were NOT re-rendered (not re-rendered in round 6 either). The owner's reference pack
was used only in scratch (side by side, not saved here).

## Principal decisions applied
- **PL-6 Sun.** The round-6 Sun at 78 N is dropped; PL-6 has the plan's Sun again (subsolar 23.44 N, sun angle 66.56 deg). Day map: NASA's June Blue Marble
  `world.200406.3x21600x10800.jpg` (21,793,655 bytes, sha256 `282608580a29...`, fetched 2026-12-17 15:17 UTC from NASA Earth Observatory, recorded in `assets.md`) as an 8192 px copy
  `day_8192_june.png`. NASA's June file shows no sea ice either (the Arctic Ocean is flat dark navy), so no sea ice is drawn: NOT fixed, see below.
- **PL-3.** Reframed to centre 25 N 20 E (was 30 N): measured from the spec, the equator crosses the centre meridian at y 832 of 1080 (y 743 at 40 deg of longitude each side), so
  it clears the caption zone (y 929) by 97 px.
- **Clouds, the 2048 px map.** The 8192 px cloud map is not available and no other site was tried. The 2048 map is used for full-disc views only; R04, R06 and PL-11 are
  REFRAMED, a framing change forced by the data, not a taste: the ground footprint (range x pixel angle / cos(incidence), `fp.py`, scratch) was R04 5.3 km per pixel median (p5 3.3),
  R06 7.4 (4.5), PL-11 3.1 (1.8). Now: **R04 and R06 17.3 km per pixel median (p5 12.2)** (85 mm, camera 9.4 R, full disc), **PL-11 16.3 (p5 10.9)** (camera 4.0 R, vertical FOV 33 deg,
  full disc, the plan's low Sun behind the camera at 40 deg elevation; the plan's oblique 1.35 R view cannot be made with this map). R01 is 19.1 (p5 13.5), the map's tested limit about 15. No 3840 px still with clouds was rendered.
  The plan's R04 close-up and PL-11 oblique view therefore are NOT delivered as planned.

## Review ids (round-6 review, `evidence/earth-ref-stills-review-round6-20261217.md`), before -> after, my own measurements
| Id | Defect | Result |
|---|---|---|
| R01 ring / blue cast | pale ring inside the limb, blue on land | FIXED in measurement. Ocean centre (45,60,81) -> (32,40,52) (reference (33,43,56)); ring 0.8 to 0.93 r (62,84,113) -> (41,48,57) (reference (38,47,59)), flat out to the limb; green pixels 755 (0.4 per cent of the disc) -> 39,826 (6.5 per cent; the reference has 13 per cent). Congo forest 30 x 30 px mean (36,59,82) -> (20,35,35): green no longer below blue, though still not clearly green. |
| R01 green | 49 green pixels against 26,345 | PARTLY: 39,826 now, still half of the reference's share. |
| R02 Sun | reddened, flattened Sun, broader warm band | NOT fixed to the bar. The Sun disc is now small, flattened (0.8), peach, cut by the limb; clipped pixels 26,442; the red glare and halo around the Sun in the reference are not there (a stronger bloom, 0.35 at threshold 1.5, changed nothing: the Sun is below the threshold). The warm band is the thin red-orange line it was (rows per column with red above blue by 40: 23 -> 23). |
| R03 band | broader warm troposphere, thin limb | PARTLY: the 120 mm lens makes the warm band about 2.4 times thicker (rows per column with red above blue by 40: 14 -> 33, three columns agree); the limb stays thin; the lower band is still a thin orange line, not the reference's wide yellow-orange body (more aerosol only made it whiter, so no layer was added). |
| R04 clouds | soft edges, streaks | PARTLY: reframed (above). Edge rise median (`edge.py`, 75 to 155 luminance) 16 -> 9 px; clouds still softer than the 21600 px coast. |
| R05 night | night-side clouds twice as grey | PARTLY: `night_side_cloud_floor_scale` 0.35; disc-interior dark-side median luminance 9.1 -> 5.9 (mean (10.3,9.3,7.7) -> (8.6,7.5,5.8)). |
| R06 terminator | comparable | not worked on beyond the reframing to the data limit (single scattering retained, surface grade changed with the rest); the day/night boundary and city lights are as in round 6. |
| Stars PL-7 | stars behind the atmosphere | FIXED: none (off). Sky peaks above luminance 25: 0 in the top 35 per cent of rows. |
| Stars PL-8 | faint, sparse, hidden by air; twilight limb reads | PARTLY: strength 0.25, density 0.97, background extinction power 6: 941 peaks per Mpx in the sky (round 6: 2,550); exposure 5.0 and floor 0.0006 so the blue limb and red-brown line read (band p99.9 luminance 65; round 6 peak 12 to 15). |
| PL-3 | equator in the caption zone | FIXED: y 832 (above). |
| PL-6 | wrong Sun, sea ice, seam | Sun FIXED (the plan's), seam FIXED (below), dark rim kept, sea ice NOT fixed: neither NASA base map has it and no sea-ice layer from a NASA host is in hand, and I do not invent it. |
| PL-11 / R04 / R06 clouds | smear | PARTLY, the reframing above. PL-11 edge rise median 43 -> 8 px. |
| N11 seam | 180 deg meridian seam and a bright polar wedge | FIXED: the edge columns differed by a mean 4.7 levels (neighbouring columns 0.2); after `derive_day_8k.repair_seam` and a wrap-aware downscale 0.25, and no pixel above luminance 40 in the top 145 rows. |

## New art-directed parameters (value and why)
- `surface` saturation 1.25, value 1.0 (all shots; was 0.85 / 0.9): the earlier grade was the main source of the blue cast on land; the physical Rayleigh veil is kept, the grade no longer darkens and greys the ground.
- `atmosphere_pass.disc_inscatter_scale` 0.2 (was 0.5) and new `disc_inscatter_limb_cos` 0.12: the in-scatter on surface-hitting rays is held at the scale out to cos(view, normal) = 0.12, then blended to 1 at grazing incidence, so the ring inside the limb goes and the limb band is unchanged. Not physics: the pass has no ozone-lit multiple scattering to place the missing darkness.
- `sun_disc.radiance_scale` 2e-5 and `flatten` 0.8 (R02 only), `bloom.strength` 0.06: the Sun at 8 km tangent height should be strongly reddened by the path; the single-scattering transmittance gives a white disc at full radiance, so the radiance is lowered to a small peach disc and flattened by refraction.
- `atmosphere_pass.night_side_cloud_floor_scale` 0.35 (R05, PL-9, PL-10): the stated night floor on cloud pixels only; clouds were twice as grey as the reference.
- `atmosphere_pass.star_ray_extinction_power` 6.0 (PL-8): the background (stars) sees T^6 so air hides them near the limb; the ground is unchanged.
- PL-7 night floor 0.005, exposure 3.5, no stars. PL-8 exposure 5.0, floor 0.0006, stars strength 0.25 density 0.97. R03 lens 120 mm, pitch 17.8 deg, roll -8 deg, Sun azimuth moved to keep the band.
- Water (R04) roughness 0.3, level 0.15.

## Not done, and why
- No 8192 px clouds (not available), no sea ice (no data), no Sun glare to the reference's level (R02), a wide yellow-orange troposphere band (R03). Nothing was invented where the data is missing.
- PL-4, PL-5, PL-12 not re-rendered. No moving clip rendered. No 4K still. All 326 tests pass (round-7 run); no independent review of round 7 exists.
- Timings: R01 surface 112 s; pass times are in `final7/*.timing.jsonl` (scratch).

## Moving shots: cost and options (measured, nothing rendered)
Frame counts are now the timing file's (`production/audiovisual/earth-stops/timing/timing-v2.json`): MV-1 360, MV-2 238, MV-3 456 (the shot files carry them). Per-frame cost at 1920 x 1080, 4 CPUs:
MV-1 174 s, MV-2 276 s, MV-3 156 s (surface 59 / 80 / 51 s, pass 115 / 196 / 105 s), about 220 CPU hours in all.
**Profile of one frame each** (cProfile on the pass on the existing surface EXRs, frames 120, 100, 240, round-7 spec):
- The pass is 97 to 98 per cent the ground and cloud-shell ray integrations (`trace`: `integrate_ch` 123 s of 134 s on MV-1, 208 of 220 on MV-2; inside it the sun-transmittance lookups 36 / 58 s, the multiple-scattering lookup 30 / 53 s, the ray march 35 / 58 s). The cloud-alpha lookup is about 0.9 s per million points (about 2 s a frame); EXR read 1 to 2 s; composite, bloom, blur, grade and the EXR write about 1 s.
- Per-frame set-up in the pass: LUT, MS table and sky-irradiance tables are rebuilt every frame: 7.8 to 8.4 s (measured at 96 x 54, where the rays cost nothing).
- The surface pass at 1080p: 61 s at 48 samples, 45 s at 24, so about 0.67 s per sample and about 29 s of fixed work per frame (scene sync and the 21600 px texture); a second frame in one run cost the same as the first (6.0 s and 5.4 s at 960 x 540, 8 samples), so the fixed part is paid per frame, not once.
**Frame invariance (measured).** With the camera and Sun fixed the traces do not depend on the frame: with clouds out of the pass, frame 1 against frame 120 differ by at most 1.4e-12 (T), 7e-14 (S), 2e-13 (Ts), 4e-15 (sky), 0 (coverage). Only the cloud alpha (the map turning) and the surface pass change.
**Options**
| # | Option | Expected saving | Risk to the picture |
|---|---|---|---|
| 1 | Cache the per-pixel traces (ground and cloud-shell T, S, Ts, sky and the shell hit points) once per clip; each frame then only looks up the cloud alpha on the cached hit points and blends | pass 134 / 220 / 117 s -> about 8 to 10 s (alpha about 2 s, blend, composite, grade, I/O); clip total about 55 wall hours -> about 31 (surface pass remains); needs about 0.5 GB per clip at 1080p | None expected (equal to 1e-12 where measured); only valid for a fixed camera and Sun, so not for a push-in (the plan has one for MV-1, not authored) |
| 2 | Table cache (implemented, switch `EARTH_ATMOSPHERE_CACHE=1`, OFF by default, test `test_round7.py::test_table_cache_is_bit_identical...`) | 7.8 to 8.4 s a frame in a multi-frame run (about 5 per cent of the pass), 0.25 s from the second frame on | none; bit-identical output (tested) |
| 3 | Pass at half resolution, bilinear up-sampling, full resolution only at the limb and edge band | about 3.5 times on the smooth part (960 x 540 against 480 x 270: 21 s against 12 s, 8 s of it the fixed tables); measured error on a mid frame: away from the limb mean 1e-4 (T), 1e-5 (S), p99 2e-3 (T), max 0.14 | Visible at cloud edges and the limb unless those pixels are traced at full resolution; needs the mask logic; option 1 gives more for no error |
| 4 | Surface pass: 24 instead of 48 samples with the same adaptive threshold | 16 s a frame (61 -> 45 s) | Noise in clouds and on the water; needs a denoise or a visual check; not measured on a clip |
| 5 | Surface pass: keep textures and BVH between frames (`render.use_persistent_data`) or rotate the texture mapping instead of the mesh | up to the 29 s fixed part (not measured) | none expected; the picture should be identical; test on a two-frame run before relying on it |
| 6 | Tile the pass across processes or boxes (it is numpy, row chunks are independent) | linear in the number of CPUs | none; the surface pass already scales the same way |
| 7 | GPU (Cycles on a GPU box, the pass in CuPy) | not measured | different noise; the pass would need a port |
With options 1, 2 and 5 together a frame is about 35 s (surface 32 s + pass 3 s), so the three clips are about 17 hours on this box instead of 55; with the surface pass on a GPU much less. Not done here by instruction.
A bug found while measuring and fixed in `earth_scene.py`: in a multi-frame run the second and later frames wrote a PNG instead of the surface EXR and the run stopped (the image format is now set every frame).

## Tests
`tests/test_round7.py` (new: new keys and bounds, the limb-cos flat ring, star extinction, the night cloud floor, table-cache bit-identity, seam repair). Changed in kind because a principal decision reverses what they asserted:
`test_plates.py` (PL-3 centre 25 N and the sun elevation 85 deg; PL-6 the plan's Sun again; PL-11 reframed to 4.0 R; stars only in PL-8; MV frames 360 / 238 / 456 against the timing file; MV-3 turning 6 deg/s over 456 frames),
`test_scene_spec.py` (sun_disc keys, R01 surface grade, R06 single scattering still asserted), `test_nasa_record.py` (four NASA files, the June one added).

---

# Earth scene, round 6 (history, 17 December 2026; superseded by round 7 above)

Maker's notes, not a review or an acceptance. No still of round 6 has had an independent review; none is accepted for the film.
Round 6 replaces the estimated cloud layer with NASA's cloud map, moves the day map to the NASA source the owner named, records
provenance (`assets.md` section 0), re-renders the six reference views, makes the cloud-dependent plates, and folds in the
coordinator's round-5 review items. The only network requests were to NASA hosts for imagery (the 8192 px cloud file failed twice, see below).

## What changed
- **Data.** Day map: NASA Blue Marble Next Generation, January, 21600 x 10800 (`world.200401.3x21600x10800.jpg`, sha256 `c2f2c80a...`, read directly
  by R04 and R06 and PL-11) and an 8192 x 4096 Lanczos copy (`derive_day_8k.py`, `day_8192.png`, sha256 `1df335cd...`) for everything else. Clouds: NASA
  `cloud_combined_2048.tif` (sha256 `cf8624a2...`), the independent cloud layer. The 8192 px cloud TIFF did NOT come: connection reset on 11:35 and
  11:36Z (principal) and 11:39:41 and 11:40:24Z (this lane), zero bytes; the 2048 file is used. `fetch_earth_map.py` reproduces the three NASA files with
  pinned sha256, pixel size and byte count and exits 1 on any mismatch; `fetch_earth_data.py` now fetches only the night lights (not a NASA host copy).
- **Clouds.** Cover = `earth_spec.cloud_alpha_from_grey` of the map's grey (gamma 1.0, lo 0.03, hi 0.85, opacity 1.0, no density, no detail), shell 1.0015 R
  (limb plates 1.0005 R). The estimated maps are out of the render path (`DATA_FILES` no longer lists them). Sampling in the pass is Catmull-Rom (new
  `clouds.interpolation`, clamped to the map's range, no invented detail); the Cycles shell (shadows) stays bilinear.
- **Switchable layers.** `layers` now has `surface` (off = flat grey 0.3 stand-in), `clouds`, `cloud_shadows`, `night_lights`, `atmosphere`
  (volume) with `atmosphere_pass`, `specular`, `stars` and `lighting` (off = Sun strength 0 in the scene and the pass). `tests/test_layers.py` renders each
  switch (through `RENDER_PYTHON`) and fails if a switch changes anything but its own layer.
- **Registration.** `check_registration.py` and `tests/test_registration.py` test known points (coasts, Sahara, city lights) in the day map, night lights and
  cloud map in one plate carree frame, and fail on a half-map shift, a vertical flip or a mirror (verified with synthetic maps; the real data pass).
- **Veil (review of round 5, item 1).** New art-directed keys `atmosphere_pass.disc_inscatter_scale` / `disc_inscatter_power`: in-scatter on rays that end on
  the ground or the cloud shell is multiplied by `1 - (1 - 0.5) cos(view, normal)^2`; rays that miss the surface (the limb band, the sky) are untouched, so
  the round-5 limb is kept. Default 1.0 (no change); all round-6 shots use 0.5. Spot values (R01, 12 x 12 px mean, sRGB, same pixels, round 5 -> round 6):
  Arabian Sea (47, 76, 118) -> (39, 58, 84); Congo forest (57, 81, 107) -> (36, 59, 82). Round 5 -> 6 also changed the sea itself (NASA's base map ocean is a flat
  very dark navy), so the two numbers are not a pure veil effect. Forest is still blue above green-ish: with that dark navy and the Sahara-to-forest
  contrast, the remaining blue is the real Rayleigh in-scatter. The review's slate target (42, 52, 64) is not reached for the ocean (blue still higher).
- **Cloud edges (item 2).** Edge-rise median, ocean-to-cloud luminance 75 to 155 on R04 by my scan of rows and columns (`edge.py`, not the reviewer's script;
  it gave 8 px for round 5 where the review gave 10): round 5 8 px; round 6 bilinear 16 px (n 563); round 6 Catmull-Rom 16 px (n 707), p25 8, p75 33. NOT fixed:
  one cloud texel of the 2048 map is about 6 px at nadir in R04 (about 20 km against 3 km per pixel) and the map's own edges are soft over two or three texels.
  The cloud edges are therefore softer than the 21600 px coast under them; making them sharper means inventing detail, which this lane does not do.
- **PL-6 (item 3).** Re-aimed: Sun at subsolar 78 N 0 E (12 deg from the view axis) so the whole visible cap down to 19 N is lit and the rim reads all round; the
  plan's Sun (90 deg from the axis, 23.44 N) leaves the upper cap in night. I first tried a night floor (0.12, 0.4): over the dark Arctic Ocean the rim
  stayed invisible, so I did not keep it. This is NOT the plan's Sun and is the principal's call to accept; the terminator is no longer in the frame.
  `tests/test_plates.py` was updated for 78 N (sun angle 12 deg).
- **PL-3 (item 4).** Reframed from centre 45 N 20 E to 30 N 20 E (distance, field of view and subsolar unchanged): the equator now sits at about y 800 to 830
  of 1080, above the caption zone (y 929). The plan row still says 45 N; the sun-elevation test now says 80 deg.
- **Plate size (item 5).** One plate (PL-6, the cheapest: cloud-free) was rendered at 3840 x 2160: 128.4 s surface + 228.3 s pass = 6.2 min (the 1080p plate took
  31.1 + 54.7 s). The pass scales with the pixels (4.2 times). A cloud plate costs about 100 s surface and 115 to 215 s pass at 1080p, so about 15 to 18 min at 4K,
  about 2 to 2.4 hours for the eight cloud plates, PL-3 and PL-6 again at 6 min each. That does not fit this box; all plates are 1920 x 1080 except
  `plates2_4k/pl-06` (scratch). Decision for the principal.

## Rendered (scratch `final6/`, `plates2/`, `plates2_4k/`; none in the repository)
R01 to R06 at 1920 x 1080, 48 samples, round-5 settings otherwise unchanged (spectral pass, MS, AgX, lens blur 0.6 px), then PL-1, 2, 7, 8, 9, 10, 11, 13
(`shots/pl-01.json` etc., written by `author_shots.py`) plus PL-3 and PL-6 re-rendered. Contact sheets:
`evidence/earth-ref-stills-contact-round6.jpg` (R01 to R06), `evidence/earth-plates-clouds-contact-v1.jpg` (PL-1, 2, 7, 8, 9, 10, 11, 13),
`evidence/earth-plates-cloudfree-contact-round6.jpg` (PL-3 reframed, PL-6 re-aimed).

| Still | Surface (s) | Atmosphere pass + grade (s) |
|---|---|---|
| ref-r01 / r02 / r03 | 124.1 / 64.6 / 48.0 | 98.3 / 197.4 / 122.6 |
| ref-r04 / r05 / r06 | 140.7 / 96.8 / 234.5 | 139.1 / 110.1 / 143.4 |
| pl-01 / 02 / 07 / 08 | 109.9 / 74.7 / 102.3 / 81.6 | 115.4 / 103.0 / 174.3 / 141.4 |
| pl-09 / 10 / 11 / 13 | 97.2 / 85.5 / 139.3 / 71.4 | 114.9 / 119.9 / 213.8 / 114.3 |
| pl-03 / pl-06 | 92.7 / 31.1 | 61.2 / 54.7 |
R01, R02, R04 had their pass re-run from the first surface EXR after the veil change (the surface does not depend on it). Timings are wall-clock, 4 CPUs, with
tests and other jobs sharing the box at times, so a few are high (R02's pass most of all).

## Moving clips MV-1 to MV-3: measured, not rendered
One representative frame of each at 1920 x 1080 with the real layers (`shots/mv-1.json`, `mv-2`, `mv-3`):
| Clip | Frame | Surface (s) | Pass (s) | Per frame (s) | Frames | Wall hours | CPU hours (4 CPUs) |
|---|---|---|---|---|---|---|---|
| MV-1 | 120 | 59.1 | 114.7 | 173.8 | 360 | 17.4 | 69.5 |
| MV-2 | 100 | 79.6 | 195.9 | 275.5 | 238 | 18.2 | 72.8 |
| MV-3 at 1920 x 1080 | 240 | 51.4 | 104.7 | 156.1 | 456 | 19.8 | 79.1 |
| MV-3 at 2560 x 1440 (plan) | - | - | - | about 278 (x 1.78 pixels, estimated) | 456 | about 35 | about 141 |
Frame counts are the corrected timing file's (360, 238, 456; the shot files still carry the plan v4 ranges 355, 221, 482, which are what `tests/test_plates.py`
checks, and are not edited here). Total for the three: about 55 wall hours at 1920 x 1080 (about 71 with MV-3 at 2560 x 1440), 221 to 283 CPU hours.
The MV-2 pass is the slowest (a low camera, many cloud rays). A clip is rendered frame by frame on this CPU-only box; it is a job for a GPU or for many boxes.
PL-2 is frame 355 of MV-1 (74.7 + 103.0 s).

## CHOSEN where the plan is silent or inconsistent (all in each shot's `notes`)
- PL-2 / MV-1: camera on the equator at 20 E, 2.95 R, roll 23.44 deg (axis leans right); the plan's push-in (disc 91 to 95 per cent) is not modelled (the camera is static).
- MV-2: the plan's "equator in the lower third" and "horizon in the upper fifth" cannot both hold; I kept the equator in the lower third (aim 15 deg off centre).
- PL-7 / PL-8: Sun azimuths 8 deg right of the heading, and straight ahead; PL-8 heading 268 deg (dusk side). PL-9: Sun 85 deg left, subsolar 2.87 N 65.9 W. PL-10: bearing 45 deg.
- PL-11: heading to 10 N 62 E, on the 21600 px day map. PL-13: subsolar 30 N 90 W, cloud opacity 0.33.
- PL-13 and the plan: the plan says nothing poleward of 70 deg; NASA's cloud map carries the polar thermal-infrared composite, so Greenland and the Arctic read as cloud. I render the data as it is.
- PL-6 and PL-3 deviate from the plan as described above.

## Still below standard, in my own view (not a review)
- Clouds are soft (2048 px map, edges 16 px against a sharp coast); no cloud streets, volume or parallax. R04 is the weak one, and PL-11 and PL-1 show it too.
- The ocean is a flat dark navy (the NASA base map has no ocean colour variation); glint and the veil factor give it some life; seas look darker than the reference.
- The water mask is a colour heuristic (water fraction 0.649 against 0.71): shallow seas get no glint.
- Polar and winter cover: January snow in the land map, thermal-IR cloud at the poles; the Arctic is not "open sea" any more but it is a January composite.
- The night side is still a lightened day map plus NASA night lights (Commons copy of Black Marble 2012, not a NASA-host file).
- The disc veil is art-directed (a documented factor, not physics); the in-scatter is lower than physics would give over the disc.
- MV clips were not rendered and no push-in was authored. No rights clearance is claimed; the P0-12 ledger decides.

## Tests
`cd docs/media-studio/render && RENDER_PYTHON=<render venv python> EARTH_DATA_DIR=<data dir> <test venv python> -m pytest -p no:cacheprovider -q tests`.
Without `RENDER_PYTHON` the render-level switch tests skip; without `EARTH_DATA_DIR` the real-data registration tests skip. New: `test_layers.py`,
`test_registration.py`, `test_nasa_record.py`; changed: plates, atmosphere pass (veil, Catmull-Rom, transfer curve), scene spec.

---

# Earth scene, round 5 (history, 17 December 2026; superseded by round 6 above)

Maker's notes, not a review or an acceptance. Round 5 answers the round-4 review
(`evidence/earth-ref-stills-review-round4-20261217.md`: 1 high, 10 medium, 14 low) and adds the first five cloud-free
film plates. No still of round 5 has had an independent review; none is accepted for the film. No network request,
provider, GPU or paid call was made in this round.

## Pipeline (changes against round 4)
Same three steps (Cycles surface pass, numpy atmosphere pass, AgX "Medium High Contrast" grade). Changes:
1. **Spectral atmosphere.** 16 wavelengths from 400 to 700 nm (`atmosphere_pass.n_wavelengths`, at least 15 enforced),
   integrated through the CIE 1931 2-degree colour matching functions to XYZ, then to linear Rec. 709 (matrix computed from
   the Rec. 709 primaries and D65), white-balanced so a flat spectrum of the Sun's colour gives equal R, G and B.
   Sun spectrum: black body at 5772 K. Three-channel mode is kept only for tests (`spectral` false).
2. **Multiple scattering.** Hillaire 2020 ("A Scalable and Production Ready Sky and Atmosphere Rendering Technique",
   section 5.5): a table Psi(height, Sun angle), 32 x 48, from 64 directions with an isotropic phase and ground albedo 0.3,
   Psi = L2 / (1 - f_ms); every view sample adds sigma_s x Psi. Leaves out: anisotropic phase in the higher orders, the view
   direction's own dependence, cloud and terrain albedo, the planet shadow for the higher orders (handled only through the
   table's Sun angle). Values below 1e-6 of the table maximum are set to 0 (so night stays exactly 0).
3. **Background stratospheric aerosol.** A Gaussian layer at 20 km (sigma 6 km), optical depth 0.005 at 550 nm,
   Angstrom exponent 1.5, g 0.7, non-absorbing. Added because spectral and multiple scattering alone left the stratum above
   the orange layer sky blue (R02 b/r 1.41): it is the white haze layer of limb photographs.
4. **Clouds in the pass** (`clouds_in_pass`): the pass rebuilds the shader's coverage (greyscale, gamma, map range,
   alpha = 1 - exp(-density c)), ends a second ray at the cloud shell and mixes T, S, Ts and sky light by alpha, so clouds are
   lit with the Sun transmittance at the shell height, not at the ground.
5. **Cleaned cloud map** `data/clouds_map_r5.png` (sha256 in `assets.md`, old map kept): floor 0.10, morphological
   opening with a disc of radius 2.5 texels, Gaussian edge softening sigma 1.2 texels (`clean_cloud_map.py`). Nothing added.
   Cost: thin frontal lines below the opening width are lost too.
6. **Night-side floor** (`night_side_floor`): albedo x floor on the dark side (smoothstep of the Sun cosine from 0.05 to -0.10).
   **"Night side lightened"** in R05 (0.02), R06 (0.02) and plate PL-5 (0.03); limb views 0.002 (airglow level); else 0.
7. **Lens softness** `lens_blur_px` 0.6 (separable Gaussian, after the glow), all views and plates.

## Sources
| Item | Source |
|---|---|
| CIE 1931 colour matching functions | Wyman, Sloan and Shirley 2013, "Simple Analytic Approximations to the CIE XYZ Color Matching Functions" (multi-lobe fit). **Typed from memory**; tested against anchors: tabulated values within 0.015, equal-energy white point within 0.001, the Planckian point at 6500 K within 0.0015, illuminant A |
| Rec. 709 / sRGB primaries, D65 | ITU-R BT.709; matrix tested against IEC 61966-2-1 values |
| Sun spectrum | Planck at 5772 K (IAU 2015 Resolution B3 nominal effective temperature) |
| Rayleigh | beta(lambda) = beta(440) (440/lambda)^4, beta(440) as round 4 (Bruneton and Neyret 2008); the spec's R G B triple must agree with lambda^-4 within 2 per cent |
| Ozone | cross-section table 360 to 830 nm in 10 nm steps from Bruneton's 2017 reference implementation, **typed from memory**, scaled so 550 nm equals the round-4 G value |
| Mie | wavelength-independent, as round 4 |
| Multiple scattering | Hillaire 2020, section 5.5 |
| Stratospheric aerosol | order of magnitude of the SAGE II background (volcanically quiet) climatology, Thomason et al. 2008; **values from memory, not checked here** |

## Art-directed in round 5 (with values)
Lens softness 0.6 px. R02 glow strength 0.001 (was 3e-5) on the pass's own attenuated Sun colour. R02 Sun centre at 8 km
tangent height, heading 86 degrees (Sun right of centre). R02 cloud shell 1.0005 R (at 1.0015 R the shell's grazing edge drew a
thin line across the orange layer); R03 shell 1.0015 R. Night floors as above. R04 water roughness 0.3, level 0.15 (sun sheen).
Plates: exposure -0.4, surface saturation 0.85, value 0.9; PL-6 subsolar longitude 0 and PL-12 subsolar 10 N 35 E (the plan
gives only the angle); plates rendered at 1920 x 1080, not the plan's 3840 x 2160 (frame fill is resolution-independent).

## Not modelled
Refraction (no flattened Sun), aerosols by region or season, volumetric clouds (a cloud shell has no relief, so no cloud tops
silhouette at the limb), polarisation, airglow as emission (only the floor), the Sun's angular size in shadow edges, sea ice,
ocean colour, higher-order scattering detail listed in item 2.

## Measured (1920 x 1080, 48 samples, 4 CPUs; another maker's renders ran at times)
| Still | Surface (s) | Atmosphere + grade (s) |
|---|---|---|
| ref-r01 / r02 / r03 | 85.1 / 45.4 / 46.0 | 85.1 / 158.1 / 122.1 |
| ref-r04 / r05 / r06 | 168.0 / 83.0 / 130.1 | 122.6 / 109.0 / 163.7 |
| pl-03 / 04 / 05 / 06 / 12 | 42.6 / 44.1 / 53.1 / 37.1 / 14.4 | 60.3 / 60.9 / 61.4 / 53.8 / 11.6 |
The atmosphere pass is 4 to 6 times slower than round 4 (16 wavelengths, the MS table, the cloud ray). R01, R03 and R04 had
their pass repeated from the surface EXR after the aerosol layer was added; R02 was re-rendered with the lower shell.
Stills: scratch `final5/`, plates `plates1/`; pairs (reference left) `compare/r0N-round5.jpg`; contact sheets
`evidence/earth-ref-stills-contact-round5.jpg`, `evidence/earth-plates-cloudfree-contact-v1.jpg`.

## Round-4 review defects, re-measured with the review's method (round 4 -> round 5)
| Defect | Status | Measure |
|---|---|---|
| R01-1 cloud structure, polar cloud (M) | Not | data; confetti reduced |
| R01-2 sea ice (M) | Not | data |
| R01-3 blue-grey veil (L) | Not (stronger) | Central Africa (59,75,88) -> (61,85,109); multiple scattering adds haze |
| R01-4 limb rim (L) | Partly | top-limb 1 px step 55.7 -> 43.3; anti-sun limb (14,12,23) mauve -> (6,14,26) blue |
| R01-5 warm clouds (L) | Fixed | brightest 3 % b/r 0.95 -> 1.02 |
| R02-1 not a sunrise (M) | Partly | white core rows 644-674 on the orange layer (was 576-620, 0.9 deg clear); glow amber, reference red |
| R02-2 lavender stratum (M) | Partly | b/r 1.23 -> 1.11 (x1500) and 1.15 (x400), (226,235,250): near-white, just above the 1.0-1.1 target |
| R02-3 black surface (M) | Partly | max 0 -> 8, mean (1.6,1.3,0.5); faint cloud shapes, most pixels still near 0 |
| R02-4 red clipping (L) | Not | 28,680 -> 28,542 (the white band now reaches 250 in blue; at exposure 3.0 it would be 5,785 with b/r 1.15-1.19) |
| R02-5 mirror symmetry (L) | Fixed | mean column difference 0.04 -> 2.03 |
| R03-1 twilight gradient short (M) | Partly | stratum b/r 1.41 -> 1.20; warm part still about 18 rows, no broad troposphere |
| R03-2 black surface, no cloud tops (M) | Partly | surface max 0 -> 14, mean (5.2,4.6,3.7); cloud shapes on the night surface, no silhouetted tops |
| R03-3 red line at the edge (L) | Partly | largest 1 px step 51.6 -> 28.2 |
| R04-1 cut-out clouds (H) | Not | edges softer (rise 5 -> 9 px, thresholds 75/150), but the opening makes rounded blobs: still CG |
| R04-2 flat ocean (M) | Partly | lum s.d. 0.44 -> 0.92, a broad sun sheen; no colour data |
| R04-3 beige clouds (M) | Fixed | brightest 5 % b/r 0.94 -> 1.02 |
| R04-4 invented stars (L) | Not | unchanged |
| R05-1 glow merges chains (L) | Not | unchanged |
| R05-2 DMSP data (L) | Not | data |
| R05-3 black hemisphere (L) | Fixed (night side lightened) | anti-sun limb max 0 -> 18; land, sea and cloud separate |
| R06-1 confetti (M) | Fixed (mostly) | small blobs 211 -> 20 in the review box |
| R06-2 beige clouds (L) | Partly | b/r 0.78 -> 0.88 (Sun low at the terminator side) |
| R06-3 black night (L) | Fixed (night side lightened) | night box (0,0,0) -> mean (10.5,6.7,2.4) |
| R06-4 firm mauve limb (L) | Partly | step 52.0 -> 23.0 (review measured 26.5); (119,110,135) -> (115,136,166), blue |
| R06-5 blurred bottom cloud blob (L) | Not | still there |
Count: 6 fixed, 11 partly, 8 not. Acceptance for A1: R02 stratum 1.11/1.15 (target 1.0 to 1.1, not quite met); limbs of R01,
R05 and R06 no longer mauve (met).

## Maker's verdict per view (not a review)
- R01: NEAR. Neutral clouds, blue limb; the veil is stronger and the land milkier than the reference.
- R02: NEAR. A Sun on the horizon above an orange layer, near-white haze stratum, off-centre. Below the reference in glare
  colour (amber, not red) and in the cloud-less, near-black surface.
- R03: NEAR on restraint, BELOW on the twilight gradient (no broad yellow-orange troposphere, no cloud tops).
- R04: BELOW. Neutral clouds and a sheen, but the cleaned clouds read as soft rounded blobs; data-limited.
- R05: MEETS, night side lightened.
- R06: MEETS; confetti largely gone, night side lightened.

## Plates (Part B), cloud-free, from `direction-manifest-v4.md`
Shot files `shots/pl-03.json`, `pl-04`, `pl-05`, `pl-06`, `pl-12` (written by `author_shots.py`); `tests/test_plates.py` parses
the plan's plate rows and fails if a shot file drifts from them (distance, field of view, centring, fill formula, Sun angle and side,
layers, night floor only on PL-5, no cloud-dependent plate authored). Disc share measured from the pass's coverage:
| Plate | Area (plan) | Height (plan) | Notes |
|---|---|---|---|
| PL-3 | 39.42 % (39.5) | 94.4 % (95) | Sun behind the camera, 25 deg off axis |
| PL-4 | 39.37 % (39.5) | 94.3 % (95) | equator-plane view, Sun 40 deg |
| PL-5 | 39.37 % (39.5) | 94.3 % (95) | Sun at 90 deg, night side lightened (floor 0.03) |
| PL-6 | 36.68 % (36.7) | 91.1 % (91) | pole-on, meridian 0 at 6 o'clock, subsolar 23.44 N; the night part is black (no floor in the plan) |
| PL-12 | 2.60 % (2.6) | 24.2 % (24) | 12 R, 38 deg |
The 0.2 to 0.7 per cent shortfall is the anti-aliased edge and the 0.34 per cent polar flattening. No plan contradiction was found
on these five plates. Not authored (cloud-dependent): PL-1, PL-2, PL-7 to PL-11, PL-13, MV-1 to MV-3.

## Tests
`tests/test_atmosphere_pass.py`, `tests/test_scene_spec.py`, `tests/test_plates.py` (new). New round-5 checks: CMF values and
white points, the Rec. 709 matrix, spectral laws, at least 15 wavelengths, every view spectral with MS, MS zero at nadir and positive
at the limb, twilight ground gets at least 1.15 times the first-order sky, night mask and floors, lens blur, cloud cover equals the
shader, clouds whiter at the shell, the stratospheric aerosol layer's optical depth and a near-neutral 12 km limb stratum.
Rewritten, no bound loosened: (1) the round-4 sky-light test keeps its bounds (below 0.2 of direct, exactly 0 at Sun cosine -0.4)
on the first-order sky, and adds a total-sky check (above first order, below 0.3 of direct, below 1e-9 of zenith at -0.4);
(2) the vertical-transmittance test adds the aerosol layer's optical depth to the expected exponent; (3) the limb-view "no cloud
sheet" check now allows only a cloud shell at most 1.002 R, detail 0, lit in the pass, from the cleaned map (round 4: no clouds at
all; flagged for the principal, as it widens what a limb view may contain); (4) two determinism tests run with `clouds_in_pass` off
(the test environment has no data files).

## Mistakes corrected in this round
I claimed multiple scattering makes the limb less blue (it does not; removed) and gives twilight ground more than twice the sky
light (it is 1.15 times; the test now says so). PL-6 first came out with the Sun at longitude 180 (degenerate pole heading; fixed
by pinning the start longitude). Two plate-test assumptions were wrong and fixed before use.

---

# Earth scene, round 4 (history, 17 December 2026; superseded by round 5 above)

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
| `fetch_earth_map.py` | Round 6: the three pinned NASA files (sha256, bytes, pixel size; exit 1 on mismatch); `assets.md` section 0 |
| `fetch_earth_data.py`, `prepare_earth_data.py`, `derive_day_8k.py`, `derive_water_mask.py`, `derive_night_soft.py` | Night-lights fetch, then derived maps (method in each docstring); `derive_cloud_map.py` and `clean_cloud_map.py` are history (estimated cloud maps, no longer in the render path) |
| `check_registration.py` | Known-point registration check of the day map, night lights and cloud map (CLI and library) |
| `tests/test_layers.py`, `test_registration.py`, `test_nasa_record.py`, `test_plates.py`, `test_atmosphere_pass.py` | Round 6 additions: layer switches (render-level through `RENDER_PYTHON`), registration, the NASA record, plates and clips, veil and cloud sampling |
| `shots/pl-01.json` .. `pl-13.json`, `mv-1.json` .. `mv-3.json` | Plates and clip frames, written by `author_shots.py` |
| `evidence/earth-ref-stills-contact-round6.jpg`, `earth-plates-clouds-contact-v1.jpg`, `earth-plates-cloudfree-contact-round6.jpg` | Round 6 contact sheets of OUR renders only |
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
