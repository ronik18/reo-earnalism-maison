# Ocean v2.3 · Correction and retest

**What If the Ocean Turned Fresh Overnight?**

SHA-256 `170dec2217bac427ea589d76dc79ceeb7db62c1ee57dae856fd857d1749a5800` · 1,025,043,281 bytes · 531.750 seconds · 1920 × 1080 · 24 fps · 48 kHz stereo AAC · English captions.

The earlier v2.2 assessment in retest-review.md scored 45.5 of the 55 points it could judge. The remaining 45 were unscored. Even a perfect result there would have been below 95. The new assessment must stand on its own.

## Corrections

| Time | Change in v2.3 |
|---|---|
| 02:19 | Label the transition while salt disappears. Show “Fresh water” after the reversal. |
| 02:39 | Add a freshwater fish diagram showing the kidneys and ion uptake at the gills. |
| 03:45–04:31 | Keep the paired bays visible across six shots. Show cold water settling near the surface, ice forming, brine pockets and their descent. |
| 06:25 | Follow rain into a rock fissure in a labelled model. |
| 06:53 | Show water flowing into rock and carrying ions back out under the seabed. |
| 07:03 | Ask whether nature can remove all ocean salt before the original spoken question. |

At 07:52.417, shot 78 already returns to the hull with the original stripe marked for 50 frames. Direct inspection resolved the prior report that it was missing. The original brand artwork remains intact. Full-size browser captions use the second line from the bottom. A fixed full-size player avoids the transient resize events seen on the previous run. The platform will determine actual caption placement.

## Verification

* The DQ shot plan and frozen v2 contract hashes match the master report. The conform passed direction_check and the six preflight tests passed.
* Comparing all 12,762 encoded picture packets to v2.2 found changes in 11 shots. The other 69 were reused. Compared to the initial v2 browser candidate, 66 shots remain unchanged. The two comparisons are in evidence/comparison23.json and evidence/packet-comparison.json.
* motion.py decoded all 12,762 frames with error termination enabled and measured adjacent-frame change at 320 × 180. The review covered 79 shot boundaries. The largest changes within shots were edits in the ship and coast footage and movement over sea ice. No near-black frames were detected. Four successive duplicate comparisons at inspection resolution fall on the cream closing graphic. These measurements cannot certify visual quality.
* v2.3 preserves the exact AAC stream from v2.2 and the SRT. See verification.md for the two independent speech recognition results and limitations. The measured levels remain −14.3 LUFS and −1.8 dBTP. The minimum voice-to-background separation was 12.3 LU.
* The 196 unique rights records include the 80 edits. Each has a credit, licence and SHA-256. The private copy passed all 13 checksums including the three JPEG thumbnails.
* The picture review proxy samples one frame per second at 512 × 288 with 531.75 seconds of audio. The final sampled frame extends to 532 seconds. The separate sound review carries 531.75 seconds of stereo audio and includes all 143 caption texts. Neither represents platform playback.
