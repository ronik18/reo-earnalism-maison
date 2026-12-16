# Deterministic render lane (package D4)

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
