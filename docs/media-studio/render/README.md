# Deterministic render lane (package D4)

**Status 2026-12-17 (latest first, see the section "Earth scene" below):** the Earth scene is now a reusable module
(`earth_scene.py` + JSON shot specs + `earth_spec.py` validator) with a real cloud estimate, night lights, specular water,
a scattering atmosphere and six 1920x1080 reference-view stills. Still TESTED, not accepted for a film: the maker's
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

# Earth scene (added 2026-12-17)

Maker's notes. I built this, so nothing here is a review or an acceptance.

## What exists
| File | Purpose |
|---|---|
| `earth_spec.py` | Pure Python (no Blender): shot-spec validator that fails closed (unknown key, wrong type, range, missing data file for a switched-on layer, procedural clouds only with an explicit opt-in), spin-curve maths, planet orientation, WGS 84 constants, camera basis |
| `earth_scene.py` | Blender scene builder and renderer driven by a spec; `--still FRAME`, `--frames A B`, `--samples`, `--res`, `--validate-only` |
| `shots/ref-r01.json` .. `ref-r06.json` | Six original framings, one per reference attribute (see table); `move-r01.json` (12-frame timing test); `measure-flattening.json` |
| `author_shots.py` | Turns "camera over lon/lat at distance d, Sun over lon/lat" into the vectors the JSON holds; regenerates the six `ref-*` files |
| `fetch_earth_data.py`, `prepare_earth_data.py`, `derive_cloud_map.py`, `derive_water_mask.py` | Pinned fetch, then derived maps (method in each docstring; `assets.md` sections 8 to 13) |
| `tests/test_scene_spec.py` | 107 tests (61 in round 1), no Blender |
| `earth_spin.py` | Older single-shot script (720p test shot A). Left unchanged. **`earth_scene.py` is canonical for new shots.** |
| `evidence/earth-ref-stills-contact.jpg` | Contact sheet of OUR six stills only (no reference image), 6 x 640x360 |

Layers (each switched in the spec): real day map, specular water from a derived mask, cloud shell with real (derived) cloud cover
and soft shadows on the ground, night lights as emission only where N.S is below a smoothstep across the terminator, atmosphere as a
single-scattering volume (exponential density with height, per-channel Rayleigh-like extinction 1 : 2.6 : 5.9 so the terminator and
low Sun turn warm without a painted gradient), optional star points (invented, off by default, on in R04).
Kept from the film contract: west-to-east spin (positive about the planet's +Z; tested), 23.44 degree axial tilt, one Sun direction
per shot, WGS 84 flattening 1/298.257223563 applied as a polar scale of 0.99664719 on the planet, cloud and atmosphere objects.

## Reproduce
```
R=/tmp/claude-0/s/225564268549/scratchpad/render
python3 -I docs/media-studio/render/fetch_earth_data.py $R/data            # 3 pinned downloads (Wikimedia may answer 429; it waits and retries)
$R/venv/bin/python docs/media-studio/render/prepare_earth_data.py $R/data   # clouds_map.png, water_mask.png
python3 docs/media-studio/render/author_shots.py                            # only if you change author_shots.py
$R/venv/bin/python docs/media-studio/render/earth_scene.py docs/media-studio/render/shots/ref-r03.json $R/out --data $R/data --still 1 --samples 40
# tests (no Blender):
/tmp/claude-0/s/225564268549/scratchpad/venv/bin/python -m pytest -p no:cacheprovider --basetemp=/tmp/claude-0/s/225564268549/scratchpad/pt-render docs/media-studio/render/tests/test_scene_spec.py
```
The six stills in this report were rendered at 1920x1080, Cycles CPU, 40 samples, OpenImageDenoise, 8-bit PNG, seed per spec, frame 1.

## Measured (2026-12-17, `date -u` 04:28 to 05:45 UTC; 4 CPUs, no GPU; the machine was otherwise idle for the stills)
| Still | Framing (attribute) | Seconds |
|---|---|---|
| ref-r01 | full disc, Afro-Eurasia (R01) | 81.2 |
| ref-r02 | edge-on limb from 400 km, Sun near the limb (R02) | 183.2 |
| ref-r03 | rolled limb, low Sun (R03) | 146.1 |
| ref-r04 | oblique close view, Arabian Sea / South Asia (R04) | 215.7 |
| ref-r05 | night side, Eurasia (R05) | 163.7 |
| ref-r06 | dusk terminator, Mediterranean (R06) | 240.5 |

Moving shot (`move-r01.json`, 12 consecutive frames at 1920x1080, 24 samples, spin 24 deg/s = 1 deg per frame, cloud shell drifting 3 deg/s faster):
51.9 to 62.0 s per frame, mean 55.9 s, 671 s for 12 frames. Stability, from the PNGs: consecutive frames differ by a mean absolute 3.3 of 255 over the whole frame
(21.6 on the disc pixels); the same frame rendered with two seeds differs by 3.6 on the disc, so sampling noise plus denoiser variance is about one sixth of the
change at this speed and would dominate at a film's slow 0.1 to 0.3 deg per frame. The second difference is 1.6 times the first (noise-like, not smooth), so a
24-sample render flickers a little at slow speeds: use more samples or a temporal denoise before accepting a slow shot. I looked at frames 1 and 12 only for
swimming: clouds and coasts move together with the surface at the set rates; no sliding texture or cloud teleport was seen in those two. Frames 2 to 11 were checked by numbers only.

CPU hours for 60 s of globe at 24 fps (1440 frames) on this machine, 4 CPUs: 1440 x 55.9 s = 22.4 h at 24 samples for a full-disc shot like r01; 1440 x 81 s = 32 h at the
40 samples used for the r01 still; limb and close views cost 146 to 241 s per frame at 40 samples, so 58 to 96 h. A film needs a GPU for this: Cycles on one modern GPU is
typically an order of magnitude faster than 4 CPU cores (my estimate, not measured; no GPU job was started), which would bring 60 s to a few hours. Time was not measured for
the denoiser pass alone.

## Per-view notes (maker's, not a review; one pair per view at /tmp/claude-0/s/225564268549/scratchpad/render/compare/r0N.jpg, reference left)
- **R01 full disc: BELOW.** Geography is right (not mirrored, Africa/Arabia/India placed correctly) and colour is natural, but the globe covers about 58 percent of the frame height against about 85 percent in the reference, the cloud estimate is blobbier and whiter than the reference's fine swirls, and the ocean glint is a blown-out white disc (too hot; specular level needs lowering). No ice cap or polar cloud (the derived map has none poleward of about 70 degrees).
- **R02 edge-on limb: BELOW.** Thin blue-white layer with a brighter band and cloud shadows on the dark ground, no neon halo, but there is no orange base layer, no Sun disc or glare, and the layering is one smooth gradient where the reference has distinct layers; the scene has no refraction.
- **R03 twilight limb: BELOW.** Blue limb glow only; the warm orange-to-blue gradient of the reference is absent, and the lit surface is milky. No thick outline.
- **R04 oblique clouds: AT, slightly below on cloud detail.** Coastlines, relief shading, limb and layer separation compare well; clouds are real weather but soft and a little overbright from 3840 px source; stars are present but barely visible.
- **R05 night lights: AT on restraint, BELOW on tone.** Lights are dataset-placed and restrained, a thin lit crescent shows the thin atmosphere; city glow is warm-cream where the reference is white-blue, and the land has almost no tonal separation from the ocean.
- **R06 terminator with lights: BELOW.** The terminator is a soft gradient (correct for a sphere) where the reference composite has a hard line; lights are present only at the edge of the frame, the day side is washed yellow over the Sahara and the haze is slightly milky.
Nothing was found ABOVE its reference. Hard-gate items from the pack that I did not check: temporal continuity beyond the 12 frames below, audio, vertical masters, claim ledger.

## Flattening measured from a rendered frame
`shots/measure-flattening.json`: orthographic camera, tilt 0, spin axis vertical, film transparent, 1920x1080, 4 samples, no other layers. The summed alpha along the central
column and row gives a polar extent of 957.00 px and an equatorial extent of 959.75 px: ratio 0.99714. The scene's WGS 84 value is 1 - 1/298.257223563 = 0.99665. The 0.0005 difference
is half a pixel and within what a 512-segment mesh silhouette and 8-bit alpha can resolve, so the frame confirms the flattening is applied (a sphere would read 1.0000) but cannot
discriminate to better than about 1/200.

## What is still invented or missing
- Star field is invented (Voronoi points, seeded). Cloud-shell height (1.006 R) and atmosphere scale height (0.0035 R) are exaggerated for visibility.
- Cloud cover is an estimate derived from a baked composite, not NASA's cloud-only layer (blocked host); no cloud poleward of about 70 degrees; one date.
- No 8k day map (original throttled), all maps 3840 px. No relief/bump, no ocean waves, no aurora, no refraction, no Sun disc or lens glare, no multiple scattering in the atmosphere, no real day/night calendar.
- No GPU job was started. No audio, no colour grade, no compositor pass, no 1080x1920 master. Rights: licence recorded, clearance pending.


---

# Earth scene, round 2 (2026-12-17, after the independent review)

Maker's notes. Changes are in the scene and the shot specs; no image was retouched. Stills: `final2` in the scratch folder, 1920x1080, 48 samples
(R06: 160), adaptive threshold 0.005. Our six stills only: `evidence/earth-ref-stills-contact-round2.jpg` (the round-1 sheet is kept).
Pairs (reference left): `/tmp/claude-0/s/225564268549/scratchpad/render/compare/r0N.jpg`; round 1 pairs are `r0N-round1.jpg`. References stay private.

## What changed
- **Sun and atmosphere.** `sun_disc` (emissive sphere in the Sun direction, radiance E/solid angle, 0.53 degree diameter, hidden from shadow, glossy and diffuse rays),
  `bloom` (Blender compositor Glare in the same scene file, threshold 3.0 so only the disc blooms), `atmosphere.warm_layer`, thinner blue layer
  (shell 1.03, scale height 0.0022 default, 0.005 in R02/R03), `view_transform`. R02 puts the Sun 0.0 to 2 degrees above the limb (tested); R03 puts it 0.4 degrees below.
- **Glint.** `water.roughness_water` 0.30, `level_water` 0.12 (were about 0.1 and 0.5); R01 reframed so the disc is 82 percent of frame height (tested), centred.
- **Clouds.** Derived alpha floor 0.12 (was 0.06), gamma 1.3, detail noise (scale 90, strength 0.45) for fine edges, albedo 0.8 (was white), opacity 0.72, cloud shadows kept.
- **Terminator and lights.** Night lights suppressed over water by the derived water mask (`night_lights.suppress_water`); smoothstep on N.S kept; the teal patch was NOT a day/night
  blend: it was volume (atmosphere) sampling noise, see "R06" below.
- **Grain and highlights.** 48 samples with adaptive threshold 0.005 and denoise; `surface.saturation` 0.85 for the desert yellow; Standard view transform for day views,
  AgX for R05 (night lights roll off; strength 0.6, gamma 1.6).

## Modelled versus art-directed (so a claim ledger can cite it; recorded in the spec keys named)
| Item | Status | Spec key |
|---|---|---|
| WGS 84 flattening, axial tilt 23.44, west-to-east spin, one Sun direction | modelled | `axis`, fixed constants |
| Blue layer: single scattering, per-channel extinction 1 : 2.6 : 5.9 (Rayleigh-like, wavelength^-4 trend), exponential fall-off with height | modelled (simplified; no multiple scattering, no ozone) | `atmosphere.rayleigh_rgb`, `density`, `scale_height` |
| Scale heights and densities (0.005 and 10 in R02 and R03; 0.0022 and 22 default) | art-directed (real scale height is 8.5 km = 0.0013 R; the shell is exaggerated for visibility) | `atmosphere.*` |
| Warm low layer under the blue | ART-DIRECTED stand-in for aerosol and troposphere reddening, not computed from a radiative-transfer model | `atmosphere.warm_layer` |
| Sun disc size and radiance | modelled (0.53 degrees, E/Omega); colour (1.0, 0.96, 0.9) chosen | `sun_disc` |
| Bloom | art-directed (compositor Glare, threshold 3.0, strength 0.03) | `bloom` |
| Terminator softness (smoothstep on N.S) | modelled shape, widths chosen | `night_lights` |
| Night-light tint, floor, gamma, ambient, over-water suppression | art-directed from data placement (placement is data; colour is a choice) | `night_lights.*` |
| Cloud pattern | data-derived estimate; detail noise, gamma, opacity, albedo are art-directed | `clouds.*` |
| Surface saturation 0.85, exposure, view transform, stars | art-directed | `surface`, `view_transform`, `stars` |

## Measured, round 2 (4 CPUs, no GPU; the machine was idle except where noted)
| Still | Samples | Seconds | Note |
|---|---|---|---|
| ref-r01 | 48 | 181.1 | |
| ref-r02 | 48 | 285.9 | |
| ref-r03 | 48 | 236.8 | |
| ref-r04 | 48 | 374.0 | |
| ref-r05 | 48 | 286.5 | |
| ref-r06 | 160 | 891.4 | 48 samples took 285.6 s (volume_bounces 0) and still showed mottle |
| ref-r06 at 48 samples, volume_bounces 1 (round-2 first attempt) | 48 | 378.0 | mottle |

## Review defects: status (5 high, 9 medium, 7 low; names from `evidence/earth-ref-stills-review-20261217.md`)
High
1. R01 blown glint disc: **fixed** (soft smear, below clipping, in the 1080p still; checked in Standard).
2. R02 no Sun, no warm scattering: **fixed in kind, partly in degree** (Sun disc at the limb, bloom, warm band under blue; the reference's band is brighter and more saturated and has a red glare, which we do not have).
3. R03 no twilight gradient: **partly fixed** (a warm-to-blue gradient exists in thin layers; it is much dimmer and narrower than the reference's orange).
4. R04 overexposed smeared clouds: **partly fixed** (lower albedo and density, surface shows through, shadows; still soft at 2 to 3 px per source pixel because the source is 3840 px).
5. R06 mottled patch: **fixed at 160 samples** (cause was atmosphere volume noise, not a texture blend; at 48 samples it remained). A faint blue grain is still visible on close inspection.
Medium
- R01 cloud whiteness and no cloud shadow: **fixed** (albedo 0.8, shadows on). R01 desert saturation: **fixed** (0.85; still yellower than the reference).
- R02 glow twice too thick: **partly fixed** (scale height 0.005 against the previous shell; still thicker than the real atmosphere). R02 speckle: **fixed** (adaptive 0.005 at 48 samples; no grain seen).
- R03 neon rim and width: **partly fixed** (rim is narrower and warm-edged; not measured against the real thickness). R03 milky surface: **fixed** (dark surface).
- R04 cloud shadow: **fixed**. R05 clipped highlights: **partly fixed** (strength 0.6 plus AgX; the Nile and the Gulf still reach near-white at the cores).
- R06 washed day side and green-yellow cast: **partly fixed** (saturation 0.85; atmosphere haze unchanged on the day side).
Low
- R01 globe size: **fixed** (82 percent). R01 empty poles: **not fixed** (no data poleward of 70 degrees).
- R02 faint lights: **not fixed** (a few small lights remain). R04 faint stars: **fixed** (strength 1.4, density 0.9). R04 glint at the frame edge: **not fixed** (a soft glint remains at the bottom of the frame).
- R05 warm tint: **not fixed** (a choice; the reference is cool). R05 weak land separation and hot spot on the crescent: **partly fixed** (ambient 0.02; a small bright spot remains on the crescent).
- R06 soft cloud blob at the bottom edge: **not fixed**. R06 sparse European lights: **not fixed** (data limit). R06 clipped Nile lights: **partly fixed**.

## Per-view notes, round 2 (maker's, not a review)
- **R01: COMPARABLE on geometry, geography, glint and colour; BELOW on cloud fine structure.** The disc fills 82 percent, glint is soft, clouds have grey tones and shadows; the reference has finer swirls.
- **R02: BELOW, nearer.** Has an actual edge-on sunrise with Sun disc, bloom, blue over a pale-warm band; the reference is brighter, thinner and a saturated orange-red with a red glare.
- **R03: BELOW.** A twilight gradient exists but is dim and narrow next to the reference's wide orange to blue layers.
- **R04: BELOW, nearer.** Clouds no longer hide the land; they are soft and blobby at this magnification.
- **R05: AT on restraint and placement.** Roll-off is better; a hot spot on the crescent and a warm tint remain.
- **R06: AT.** Day/night separation and lights are in place; the patch is smooth at 160 samples; faint blue grain; day side still pale.
Nothing is ABOVE its reference. Not checked: audio, vertical masters, claim ledger, long-run stability beyond 8 frames.

## Not done / refused in round 2
- 8k day map, 8k cloud layer and cloud-only layer: not obtained. Wikimedia originals answered HTTP 429 on one polite attempt each (05:35:57Z, 05:37:27Z, 05:38:58Z); NASA image hosts remain refused by the proxy (403) and were not worked around. The derived cloud layer was kept (`assets.md` section 14).
- No polar caps or polar cloud; no red glare or lens streaks; no refraction; no multiple scattering; no GPU job; no paid call.

## Stability and render capacity, round 2 (for the render-capacity decision)
`shots/move-r01.json` (rewritten for round 2): the R01 framing, 8 consecutive frames at 1920x1080, 48 samples, adaptive 0.005, fixed seed (`use_animated_seed` off), spin 24 deg/s = 1 degree per frame, cloud shell drifting 3 deg/s faster. Same frame 1 with seed 7 (`move-r01-seed7`, kept in scratch) for the noise estimate. Numbers are mean absolute differences in 8-bit units over the 30 percent of pixels that are the disc.
- Seconds per frame: 196.7, 216.2, 264.1, 203.2, 203.8, 199.2, 199.5, 188.0; mean 208.8 s (1670.5 s for 8 frames).
- Consecutive frames differ by 19.7 (19.99 falling to 19.47), whole frame 5.9. Same frame, two seeds: 2.43 on the disc (0.73 whole frame). So at 1 degree per frame the sampling noise is about an eighth of the motion signal; at a film's slow 0.1 to 0.3 degrees per frame the motion difference falls to roughly 2 to 6 on the disc, the same size as the 2.4 noise, so noise would be visible as shimmer.
- Second difference: 32.4, 1.64 times the first difference. Motion of about 10 px per frame is far beyond the detail's correlation length, so this metric does not separate noise from motion here; I did not build a motion-compensated test. I did not look at the frames as a clip (stills only; no encode).
- Does fixed seed plus the denoiser remove flicker? Not shown. A fixed seed makes the noise pattern a fixed screen-space pattern, so the surface slides under static grain instead of the grain changing; that is not flicker but is not clean either, and the two-seed difference of 2.43 says the residual noise is about 1 percent of full scale on average. I did not run a higher sample count on this framing, so I cannot say what count is flicker-free; my estimate is 96 or more samples for slow full-disc shots, and 160 or more for any frame with the terminator or the atmosphere limb in view (R06 at 48 samples still showed blotchy atmosphere noise, at 160 it did not; a 192-sample 960x540 check was smooth).
- CPU hours for 60 s (1440 frames) at 24 fps on this machine (4 CPUs): 1440 x 208.8 s = 83.5 h at 48 samples for a full-disc R01-like shot. Time scales about linearly with samples (my assumption): 96 samples about 167 h, 160 samples about 280 h; R06-like frames at 160 samples took 891 s each, so 60 s would be 357 h. No GPU job was started; the GPU speed-up is an estimate only.

Reproduce R06 as accepted-by-maker: `earth_scene.py shots/ref-r06.json OUT --data DATA --still 1 --res 1920 1080 --samples 160` (the spec file itself carries 48; `--samples` overrides it).
