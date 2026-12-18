# Independent review: may the arm64 Mac host render clip MV-3?

Written 2026-12-18 10:28 UTC (clock read with `date -u`). Reviewer did not render either picture. All numbers below come from the scripts in this folder (`measure.py`, `analyse.py`, `pictures.py`, `extra.py`, `meta.py`; outputs `analyse.out`, `measure.json`, `delivery.json`). The two files were opened only with PIL.

## Inputs

| | file | sha256 |
|---|---|---|
| Reference (x86-64 container) | `<scratch>/moving/ref-mv3-f430/mv-3_0430.png` | `7d61a96a72a25260bb38bd04cebc8b4ca1c560f95bffe7b9c0814813e02f9bdd` |
| Candidate (arm64 Mac) | `<scratch>/arrive-mv3f430/outputs.bin` | `6c96ab9e4d641ce00df6503d505d274ea3dc7ec4c1b5a6dbbe8e43895adf2df7` |

Both are 8-bit RGB PNG, 2560x1440. The ICC profile, sRGB, gamma, chromaticity, EXIF and DPI chunks are byte-identical.

## 1. Measurements (candidate minus reference, 8-bit levels)

| channel | max abs | mean abs | signed mean | px > 0 | px > 1 | px > 2 | + / - |
|---|---|---|---|---|---|---|---|
| R | 4 | 0.000363 | +0.0000024 | 1333 | 2 | 1 | 669 / 664 |
| G | 3 | 0.000324 | -0.0000190 | 1192 | 1 | 1 | 560 / 632 |
| B | 3 | 0.000264 | +0.0000014 | 971 | 1 | 1 | 487 / 484 |
| any channel | 4 | 0.000317 (all RGB values) | | 3423 of 3,686,400 (0.093 %) | 2 | 1 | |

Histogram of all 11,059,200 channel values: 0 → 11,055,704; ±1 → 3,492 (1,712 up, 1,780 down); 2 → 1; 3 → 2; 4 → 1.

The one pixel over 2 levels: y=353, x=1305. Reference (77, 83, 83), candidate (81, 86, 86), difference (+4, +3, +3). The second pixel over 1: y=352, x=1305, (+2, +1, +1). They are the centre of one 8-pixel cluster (y 352–355, x 1304–1306), all differences positive, sum +22 levels.

Where the differences are:
- Space (2.25 M px): 0 differences. Background is exactly equal.
- Limb band (17 px wide around the disc edge, 85 k px): 62 differing px, rate 0.07 %, lower than the disc interior (0.25 %). No ring at the limb or atmosphere.
- By brightness: none below level 3; rate rises from 0.01 % (dark) to 0.3–0.4 % (mid-tones).
- By local gradient on the disc: rate 0.11 % in the flattest half, 0.30 %, 0.62 %, then 1.23 % in the steepest 1 %. Differences follow edges in the cloud and coast texture.
- Halves of the disc: right 2,126 vs left 1,297; top 2,194 vs bottom 1,229. The imbalance remains after controlling for gradient. It matches where the busy cloud field is (see `diff_locations_overlay_half.png`). The signed bias in every half is below 0.0001 level per channel.
- Clustering: 3,193 connected groups; 3,033 single pixels, 116 pairs, the largest 8 px. 160 multi-pixel groups, 145 of them single-signed. 390 differing px touch another, against 77 for the same number placed at random on the disc. So there is small local clumping (a few pixels), not a pattern.
- Tile grid: fraction of differing pixels on 16/32/64/128/256-px tile borders is 0.248/0.124/0.066/0.035/0.018 against 0.234/0.121/0.062/0.031/0.016 at random. Column/row position modulo 8, 16, 32, 64 is flat within chance (chi-square near its degrees of freedom). No tile seams, no bands.
- Shift: phase correlation peak at (0, 0), height 0.9985, next peak 0.001. No geometric offset.
- Global level: per-channel image means differ by 0.000002, 0.000019 and 0.000001 levels.

Block statistics (largest absolute signed block mean over the frame, any channel / largest block mean-abs):

| block | max signed | max mean-abs | blocks with any difference |
|---|---|---|---|
| 8 | 0.141 | 0.125 | 2851 / 57600 |
| 16 | 0.035 | 0.031 | 2133 / 14400 |
| 32 | 0.008 | 0.009 | 1073 / 3600 |
| 64 | 0.0027 | 0.0047 | 349 / 880 |
| 128 | 0.0009 | 0.0023 | 101 / 220 |
| 256 | 0.0004 | 0.0016 | 28 / 50 |

The block bias falls roughly as 1/area, which is what scattered independent pixels do. A real regional offset would not fall away like this.

At delivery:

| path | max | mean abs | px > 0 | px > 1 | px > 2 | signed mean R, G, B |
|---|---|---|---|---|---|---|
| Lanczos 2560x1440 → 1920x1080 | 2 | 0.00057 | 3470 | 3 | 0 | +0.000017, -0.000029, +0.000001 |
| 1.33x centre crop → 1920x1080 | 4 | 0.00084 | 5158 | 9 | 1 | +0.000028, -0.000002, -0.000007 |
| 1.33x crop containing the worst pixel → 1920x1080 | 4 | 0.00091 | 5507 | 14 | 1 | +0.000041, -0.000034, +0.000012 |

Without requantising (float), the full-frame downscale gives max 1.87 levels and the 1.33x crop path 3.90 levels. The 1.33x crop is close to 1:1 in pixel size (1925 → 1920), so it keeps the outlier almost intact.

## 2. The rule, clause by clause

1. "No pixel differs by more than 2 levels (any channel)": **NOT MET.** One pixel of 3,686,400 is over: +4 in R, +3 in G, +3 in B. It exceeds the limit by 2 levels in R and 1 level in G and B. At the 1.33x crop delivery it is still over (4 levels). At the full-frame delivery downscale it falls to 2 and would pass. That does not cure the miss, because one shot is delivered with the crop.
2. "Mean absolute difference under 0.01 level": **MET.** 0.000317 over all RGB values; worst channel 0.000363. About 30 times under the limit.
3. "No structure in the difference at 4x gain": **MET.** At 4x (`diff_gain4x_crop_top_fullres.png`, `diff_gain4x_full.png`) the field is flat grey; only the worst cluster shows as one faint dot. At 32x (`diff_gain32x_crop_top_fullres.png`, `diff_gain32x_full.png`) there is a sparse sparkle that follows the cloud texture. There is no band, grid, edge ring, side or shifted layer. The density is higher in the busy top and right, which is content, not a pattern with a sign.

The rule is therefore not met in full. ADMIT is not available.

## 3. Cause

Most likely: floating-point divergence in the path-traced surface pass (Cycles CPU, x86-64 versus arm64), which makes a small number of samples take a different value at texture edges. The 8-bit output then flips by 1 level for pixels near a rounding boundary, and occasionally a single divergent sample at a high-contrast place moves a pixel by a few levels.

Evidence for:
- Differences are zero in space and rare at the limb, where the analytic atmosphere and tone mapping dominate. Those stages agree.
- The rate rises steeply with local gradient (0.11 % flat to 1.23 % steepest). Floating-point disagreement in ray hits and texture filtering shows up at edges.
- Signs are balanced in every channel and region (e.g. R 669 up, 664 down). Means agree to 0.00002 level.
- 89 % of differing pixels are single and isolated; 98 % of channel differences are exactly 1 level.
- The worst place is a dark ocean gap between bright cloud edges, gradient 41 (above the 99th percentile, 34). The 7x7 neighbourhoods are identical outside a 3x3 core. The core brightens on all three channels nearly equally (+4/+3/+3), as a cloud-coloured sample would.

Against the other causes:
- Different input maps: would change whole areas or features with one sign. Not seen. Histograms differ by only 440–556 counts per channel out of 3.7 M.
- Colour management: ICC and colour chunks are identical; there is no brightness-dependent bias (largest band bias 0.0008 level, in the 19-pixel brightest band).
- Tone mapping (AgX): a curve difference would give a smooth luminance-dependent offset, also in the limb. Not seen.
- Dithering: a host-dependent random dither would add differences in flat areas and in space. Space is exactly zero.
- Geometry or a shifted layer: phase correlation is at (0, 0); no edge-doubling in the 400 % crops; the limb is quieter than the interior.
- Tiling: no excess on tile borders.

What I cannot settle from the PNGs: why the worst event is a coherent 3x3 same-sign cluster. Cycles does not splat one sample into neighbours. The cluster may come from a shared input sampled by those pixels (a cloud or cloud-shadow texel, or a later filter or composite step) evaluated slightly differently on arm64. Either way it is a local, same-frame, few-level event on one cloud edge, not a change of input or calibration. 145 of 160 multi-pixel groups are single-signed, so this kind of small coherent event is common at the 1-level scale.

## 4. Looking at the pictures

Files (all in `<scratch>/admit-mv3/review/`):
- `crop_worst_100pct_ref_can_diff32x.png`, `crop_worst_400pct_ref_can_diff32x.png`: worst place; reference, candidate, difference at 32x.
- `crop_densest_100pct_ref_can_diff32x.png`, `crop_densest_400pct_ref_can_diff32x.png`: densest 64-px block (centre y 160, x 1056, near the top limb).
- `crop_worst_delivery1080_400pct_ref_can.png`: worst place after the 1920x1080 downscale, 400 %.
- `diff_gain4x_full.png`, `diff_gain4x_half.png`, `diff_gain4x_crop_top_fullres.png`, `diff_gain32x_full.png`, `diff_gain32x_half.png`, `diff_gain32x_crop_top_fullres.png`.
- `diff_locations_overlay_half.png` (every differing pixel marked red over a dimmed frame), `frame_ref_left_can_right_small.png`.

I opened the crops and the gain images. At 100 % and at 400 % the reference and candidate cannot be told apart, including at the worst place. At delivery size the worst place is identical to the eye. A 4-level bump in a 3x3 patch at level about 80, on a cloud edge, for one frame, is far below what a viewer can see, and far below the error the video encoder will add. A cut between the hosts' shots cannot show a step: there is no brightness or colour offset (block bias under 0.0004 level at 256 px, under 0.00003 over the frame).

## 5. What this one still frame cannot establish

- Frame-to-frame behaviour on the Mac. One pair says nothing about flicker, frame drops, or an outlier rate that changes with content across the 430 frames (sun glint, terminator, thin cloud edges near the limb, the crop shot's region).
- That every other frame uses the same Blender build, the same input maps by hash, the same sample count and seed handling, and the same atmosphere and AgX stage on the Mac. This pair only proves it for frame 430.
- That the Mac completes and writes frames intact. It had about 7 GB free when attached; a truncated or partly written frame would not show here.
- Whether outliers stay rare. With one >2-level pixel per frame, a 430-frame clip could carry several hundred such pixels in total; each is a single-frame speck, but the count per frame must be checked, not assumed.

## Verdict: ADMIT ON EQUIVALENCE

Clause missed: "no pixel over 2 levels". Missed by one pixel (y 353, x 1305) of 3,686,400, by 2 levels in R (4 vs 2) and 1 level in G and B. The other two clauses are met with wide margin. The miss is a single-sample-scale event at a high-contrast cloud edge. There is no offset, no structure, no shift, no change of inputs or colour handling, and nothing visible at 400 % or at delivery size, still or across a cut. For the film the two hosts' frames are equivalent.

Conditions that must hold before the clip's frames are accepted:
1. Before the full run: compare two more frames of MV-3 from both hosts, chosen from different shots and including one frame from the shot delivered with the 1.33x crop (for example an early frame and a mid frame). At native size and at delivery (Lanczos 1920x1080, and crop path for that shot) each must have: mean absolute difference under 0.01 level; no difference above 4 levels; no more than 10 pixels above 2 levels; signed mean under 0.002 level per channel, also in 256-px blocks; no structure at 4x gain; zero difference in space. Any frame outside these stops the run and returns to review.
2. Temporal check on the candidate's own output: for at least one run of 24 or more consecutive frames, the frame-to-frame difference statistics (mean absolute, signed mean, count of pixels changing by more than 4 levels) must match the same consecutive frames from the reference host within 10 %, or, if the reference consecutive frames do not exist, show no isolated single-frame flashes above 4 levels at delivery size. Watch it played at delivery size as well.
3. Every candidate frame records its Blender version, render script hash, input map hashes, sample count and seed, and these equal the reference values. A mismatch on any frame voids admission for the clip.
4. Every candidate frame is checked for completeness (opens, 2560x1440, RGB, colour chunks identical to the reference) before assembly.
5. The whole clip comes from the Mac (no mixing inside a shot), as the rule says.
6. This admission covers MV-3 only, on this host and software build. It is not a general admission of the host for other clips or stills.
