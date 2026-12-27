# Ocean v2.9 • Shot 37 • R01 and R04

Private picture only. Use cuts29/37.mp4 and cuts29/37.json for frames 6775–6899 inclusive. No label, timing, sound or shared plan changes. Keep `Earth   /   Render`, the existing Inter Bold title, logo, 0.75 s approved opening and direct27 overlay appearance.

## Handoff

Register globe29 (globe29.cpp, Earnalism • Pacific globe rendering and geographic cloud motion) and globe29py (globe29.py, Earnalism • Pin calibration and shot assembly), both original in-house work. Keep orbit27, glimpse, nasa-cloud-2048 and derived-day-8192-jan-mv2-encoding. Retain the complete NASA Goddard / Reto Stöckli / Robert Simmon and supporting teams credit from final28/final-assets.json and “Blue Marble Next Generation, NASA Earth Observatory”. No new third-party inputs.

The original glimpse spec at local revision 3eb1da9 supplies the lens, camera, illumination direction, cloud thresholds and shell radius. The renderer intersects WGS84 (a = 6378.137 km, inverse flattening 298.257223563) and its 1.0015 cloud shell separately. The meridian sweeps from 160°W to 140°W at latitude 20°N. The weather field moves by latitude-dependent longitude and periodic north/south advection. At the equator the final extra longitude sample offset is +6.48°, versus −1.95° near 30°N. This is illustrative accelerated motion.

A fixed RGB response fitted to 85,524 pinned disc samples replaces the old exposure and opacity dissolve. The renderer transports initial shading residuals in the separate surface and cloud coordinates as motion starts, retaining the thin outer atmospheric rim. It approximates the original Cycles appearance. Frames 0–19 reuse the original complete packet group because frames 17 and 18 depend on frame 19. This retains the slight original blend on frame 19. New rendering starts at 20.

## Decoded evidence

[Comparison](sessions/v29/globe/final/comparison.png) shows the previous shot above the replacement at local frames 17, 20, 26 and 32. [Metrics](sessions/v29/globe/metrics.json) include all 125 decoded frames and 20 matching YUV420p hashes against cuts27/37.mp4, the unchanged v2.8 source. The inner disc measurement uses a 477 px radius. Thresholds indicate visible brightness coverage, not physical cloud opacity.

| Range over frames 17–32 | v2.8 | v2.9 |
|---|---:|---:|
| Mean 8-bit Y | 22.91 | 0.85 |
| Bright area above Y 145, percentage points | 8.32 | 0.44 |
| Area above Y 60, percentage points | 26.21 | 1.22 |

One video stream, H.264 1920×1080 YUV420p at 24 fps, 125 consecutive timestamps spaced 1000 ticks at 1/24000. BT.709 matrix and limited range. FFprobe reports unspecified primaries and transfer, matching the original cut. No full-film screening or independent score.

## Reproduction

From browser-v2 run `python3.11 globe29.py "$DEVELOPMENT" new-run` with a fresh subdirectory name. Requires clang++ C++17, NumPy, Pillow, FFmpeg/libx264, conform-28.json, cuts27/37.mp4, sessions/v27/{orbit,land,sky,map-check.json}, development/{cut9/20.png,earth-Inter-Bold.otf} and sibling restore43/ocean-glimpse-earth-render-v1.png. The RGB digest uses reconstructed pre-encode composites for the copied prefix. Run `python3.11 sessions/v29/globe/check.py cuts29/37.mp4` to verify the delivered cut. The final candidate and fit are under sessions/v29/globe/final.
