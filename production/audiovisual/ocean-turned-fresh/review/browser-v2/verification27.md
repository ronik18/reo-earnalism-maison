# Ocean v2.7 · comparison and reproduction notes

Master SHA-256 8c9ce4151096cd04986adbaeddf07e92360b032fc0783f1889cbc053a120e6b6. Use reference27.json for the six comparison identities, original sizes, pair checksums and exact master times. The reference pack and Earth v9 (862b06e0cc60e1bb45c0723c829b92d1fd618f1ab70469b47b79dd07287fcd8e) are for comparison only. The first-minute contact sheet samples at five-second intervals. Judge camera movement and the stereo mix from the films. This production record supplies measurements to the independent reviewer. It awards no points.

## R01 and R04 · Pacific

Shot 37 starts at frame 6775. The first 18 frames retain the approved Earth render, followed by a 14-frame transition. Compare R01 at 282.5 s and inspect the changing view through 287.458 s. North up, Pacific centered, western North America at upper right. The right-hand coastline moves toward center. The first plate has darker edge lighting. The visible width of that plate differs from the moving globe.

The moving view uses a perspective ray intersection with an oblate ellipsoid. The equatorial and polar radii are 6378.137 and 6356.7523 km, flattening 1/298.257223563. Camera distance from center is 5.2 equatorial radii at 19.98° geocentric latitude with central longitude moving from 160°W to 140°W. Principal point (959.5,539.5), focal length 2540 square pixels, no lens distortion or roll. disc27.py records both center-line spans on every decoded frame using a maximum channel threshold of 22. The moving model measures 997–998 by 995–996 px including the rim. The projected solid body estimate is 995.5 by 992.6 px. Thresholded extents include lighting and encoding effects. See evidence/27/disc.json for the transition and pinned plate separately.

Clouds occupy a separate shell at 1.0015 times surface radii. The map moves in longitude by a latitude-dependent amount from −0.006 to +0.018 turns over the full shot, with a sinusoidal latitude displacement up to 0.003 map heights. Cloud shadows use a displaced surface lookup. The North Pacific cloud band shifts relative to the ground. This is accelerated illustrative drift from a single cloud map. It cannot establish observed weather development. See orbit27.cpp, maps27.py and evidence/27/map-check.json.

## R02 and R03 · polar sunrise and orbital twilight

Inspect shots 25 and 65 at native size. Compare the raw and encoded strips in plate files at the first, middle and final frame. evidence/27/limbs.json measures the full 1920-pixel width between rows 300 and 809 across all 216 frames. Minimum PSNR exceeds 45 dB in each shot. PSNR measures losses in encoding only.

The local tangent approximation uses radius 6378.137 km and a 2350 km observer distance to tangent. Sunrise and twilight use 0.31 and 0.38 km per pixel, center heights 610−34t and 545+42t px, slopes −0.033 and +0.11, quadratic coefficients scale/(2R), and normalized shot time t. The solar center moves from −17 to +7 km and +2 to −25 km relative to the edge. Solar radius at tangent is about 10.6 km. Single scattering integrates at 8 km intervals with a 2 km extinction table. The model approximates atmospheric absorption, Rayleigh and forward scattering. Exposure, halo and cloud texture are artistic choices. It omits refraction and multiple scattering.

The organism remains through frame 10962 inclusive. Twilight starts at 456.792 s, after the 456.735 s cue end. The former ISS photograph and its credit are absent.

## R05 and R06 · day and night

Shot 90 uses a 146° × 82.125° longitude-latitude window moving 6° east from a western edge of 92°W, northern edge 73°N. Surface and 2012 emissions share coordinates. Clouds move another 0.007 turns. The illumination sweep advances 39° with a smooth transition across incidence values −0.043 to 0.042. Darkness covers Europe and then the Atlantic. Emission is a warm mapping of the measured night texture after a 21/255 floor and exponent 0.72. Inspect Iberia, Britain and western Africa in the regional crops and the moving full frame. The composite combines dates and compresses time. It makes no forecast or claim of simultaneous observation.

## Listening and timing

The final stereo stream measures −14.1 LUFS integrated and −2.1 dBTP. The narration and score stems measure −17.9 LUFS minimum short-term speech and 12.5 LU minimum speech margin under the contract method. See evidence/27/master-levels.json. The speech-recognition checks run separately. All 143 subtitle cues and the existing narration were retained. A browser event log can establish playback continuity, dimensions and cue activation. It cannot establish what a viewer perceived.

Whisper word error was 1.30% strict and 0.69% normalized. Wav2Vec2 measured 4.25% strict and 2.43% normalized. Both meet the 3% normalized threshold. Wav2Vec2 placed 142 starts within 189 ms and joined the opening word to an extra sound. For that cue the isolated voice first crosses −45 dB RMS at 4.060 s using 10 ms bins. Correlation between the 4.0–4.5 s stem and the master peaks at zero lag (r=0.992 at 16 kHz mono). Whisper's coarser timing flagged 73 starts. See evidence/27.

The independent science check found no new science errors. Its two register corrections are now applied in sources.md. Shot 38 lasts 114 frames with September in its last six frames. The dated ISS still has left the film. The previous v2.6 registers are historical.

For water coverage, water27.py checks 12,762 decoded frames against estimated shot masks. After contact-sheet review I excluded close hulls, harbours and several ice views. 4,580 frames qualify individually and by whole shot (35.89%). This estimate includes underwater views and water models, with visual judgment of the water boundaries. It is sensitive to classification and is not a pixel-level segmentation.

For the 93 moving globe frames after the blend, cloud27.py compares the raw central 1030 × 1080 render and the decoded cut, excluding the upper-left tag area. PSNR ranges from 38.84 to 40.93 dB. See evidence/27/clouds.json. The corresponding decoded YUV hashes in evidence/27/audit.json match the master. R04 is a JPEG, so it supplies no temporal ground truth.

Both runs ended with 12,762 frames, all 143 cues seen and zero playback warnings or drops. Maximum absolute clock discrepancies were 5.72 ms in portrait and 3.20 ms full-size. Audio was active in 5,315 samples of 5,317 per run. Live visual sampling, separate mono then stereo extracts and limitations are documented in the two first responses.
