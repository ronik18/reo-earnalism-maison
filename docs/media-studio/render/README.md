# Deterministic render lane (package D4)

Blender (headless, CPU) + Manim, no generative model, no paid call. Proven on the flagship film
"What Would Happen If Earth Stopped Rotating?" with two shots. Nothing here was committed, published or applied to any environment.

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
# Shot A (frames then encode)
$R/venv/bin/python docs/media-studio/render/earth_spin.py $R/frames
ffmpeg -framerate 24 -i $R/frames/f_%04d.png -c:v libx264 -pix_fmt yuv420p -crf 16 $R/earth_spin.mp4
# Shot B
$R/venv/bin/manim -qh --fps 24 -r 1920,1080 --media_dir $R/manim_media -o day_length_chart.mp4 \
    docs/media-studio/render/day_length_chart.py DayLength
```
Parameters for shot A (resolution, fps, duration, samples, steady time, spin rate, output dir) are at the top of `earth_spin.py`.

## Measured (this container, 4 CPUs, nothing else running)
| Shot | Output | Time | Per output second |
|---|---|---|---|
| A Earth spin-down (Cycles CPU, 16 samples + denoise) | 1280x720, 24 fps, 6.0 s, 144 frames | 1239.5 s (20.7 min), 8.61 s/frame (an earlier identical run: 1141 s, 7.93 s/frame) | about 207 s of render per second of film |
| A at 1920x1080 (2-frame test only) | not rendered in full | 24.4 s/frame, so about 59 min for 144 frames (estimate, not run) | about 590 s per second |
| B Manim chart | 1920x1080, 24 fps, 8.0 s, 192 frames | about 13 s | about 1.7 s per second |

Shot A is 720p, not 1080p, because 1080p would take about an hour on four CPUs. The brief allowed this; it is a limit of the CPU box, not the method. Eevee was not tried (no GPU / display); Cycles CPU worked headless.
Two non-render mistakes cost time and are fixed in the script: the tilt used Euler order XYZ, which made the axis wobble (fixed with ZYX), and a first background run was left running beside the second, slowing both (killed; the figures above are from clean runs).

## Output (scratchpad, not in repo)
- `/tmp/claude-0/s/225564268549/scratchpad/render/earth_spin.mp4`: h264, 1280x720, 24/1 fps, 6.000 s, 144 frames, 0.9 MB.
- `/tmp/claude-0/s/225564268549/scratchpad/render/day_length_chart.mp4`: h264, 1920x1080, 24/1 fps, 8.000 s, 192 frames, 0.34 MB.
- `evidence/`: ffprobe text for each (frame counts from `-count_frames`) and one contact sheet of three stills per shot (start, middle, end; the full-size stills are not kept in the repository).

## What was looked at
Shot A (stills at frames 1, 72, 144): planet fully visible and lit, day side on the right, dark night side on the left with a soft terminator, a thin blue limb rim, sparse stars. Land and clouds move across frames 1 and 72, and between 72 and 144 they have slowed. Mean luma difference between consecutive frames: 1.85 (frames 48-49, steady spin), 0.52 (120-121, braking), 0.04 (143-144, denoiser noise only, ie stopped). The polar cap stays in place, so the axis is fixed. Shot B (stills at 1.5 s, 4 s, 7.5 s): title, subtitle, axis labels, tick labels and readout legible and not clipped; the marker travels along the curve and the readout updates; the curve climbs steeply at the right.

## Physical accuracy
Shot A: NOT a physical simulation. The spin rate (60 deg/s) is a visual stand-in (real Earth is 15 deg/h); a constant rate for 2 s then a linear (constant-torque) slowdown to zero over 4 s; axial tilt 23.4 deg; the Sun is fixed so a day/night terminator is real geometry, but the planet is not drawn to scale with any atmosphere or with real ocean/cloud motion. Clouds are painted on the surface and stop with the planet (in a real stop the atmosphere and oceans would keep moving). Continents are procedural noise, not real geography.
Shot B: relation for prograde rotation on a circular one-year orbit: 1/T_solar = 1/T_sidereal - 1/T_year, with T_sidereal = 23.9345 h / f (f = spin rate relative to today) and T_year = 365.2564 d. Check: f = 1 gives 24.00 h. T_solar diverges as T_sidereal approaches one year (f -> 0.00273, about 1/366); it does not merely "grow to one year". The chart shows that, and the 365-day line is crossed when T_sidereal is half a year. Real Earth's orbit is slightly eccentric, which is ignored; the plotted end point (1/359 of today, day about 18,263 days) is simply where the sweep stops, just short of the singularity.

## Assets and licences
- Earth: procedural (Blender noise nodes in `earth_spin.py`), no texture, no NASA data. Attempted download of NASA Blue Marble from `eoimages.gsfc.nasa.gov` was refused by the network policy (HTTP 403) and not pursued; one Wikimedia attempt returned 429 and was not retried. So no real map was used.
- Stars: procedural noise. Chart: generated by Manim (MIT licence); font DejaVu Sans (free Bitstream Vera/DejaVu licence). Blender/bpy GPL, Manim MIT, used as tools only. No third-party media assets in either shot.

## Not done / not verified
- No real Earth texture; no 1080p full render of shot A; no Eevee test; no audio, no compositing, no colour grade; no render on any other machine.
- The licence texts of the installed packages were not audited beyond the names above.
- Shot A visual quality is a placeholder level (blobby polar cap, procedural continents); a principal or owner has not reviewed it.
- `setup-snippet.sh` was not re-run from scratch to prove idempotence; its commands are those that worked here.
- Renders are not bit-reproducible across CPUs (Cycles denoiser).
