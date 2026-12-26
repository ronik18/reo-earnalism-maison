# Narrow re-check: shot 23 rebuild and shot 56 variant (composite rollout r3), 18 December 2026

Independent reviewer, picture only. I fixed nothing and edited nothing in the repository. **Sound, sync and a
person's real-time viewing are outside this check.**

## Builds checked

| Clip | sha256 | Frames | Spec (sha256) | Compared with |
|---|---|---|---|---|
| composite-rollout-r3/shot-23.mov | 54d6032d3394869b4dcf5401a82e0aa4006d21f7b36296306310e59bd75ba862 | 75 | shots/shot-23.json 9f42d84c34d0…aa43 | revision 2b, d2163e07b1b4…0a63f (the build I sent back) |
| composite-rollout-r3/shot-56-variant.mov | c88afe5860697ea941c87ec0f7e17e92a18651d6eb12b7c20783493c535f0724 | 159 | shots/shot-56.json (working tree) bb6bdc5b758d…3815 | accepted revision 2c, 2d5220ff2b20…6a18 |

Both hashes match the order. Both: ProRes 422 HQ (apch), 1920x1080, 24 fps, yuv422p10le, bt709, tv range;
frame counts 75 and 159 (equal to timing v5 as before); 10-bit levels Y 62-941, C 284-742 (the same
as the builds they replace).

## Method

Every frame of each new clip was decoded beside the matching frame of the build it replaces (10-bit, converted to
full-range RGB with the bt709 matrix) and compared pixel by pixel (a pixel differs when any channel differs by more
than 2 of 255). The differing pixels of all frames were joined and split into connected regions. The plate behind the
new 'west' was read from the older build's frame, which has no text at that place. So the background is the
decoded picture itself, not a rebuild. Contrast is the WCAG ratio of the label's decoded ink (90th percentile
of the relative luminance of its glyph pixels) against the 99th percentile of the background inside the glyph's
box padded by 6 px (the gate's box). A frame counts as "whole" when the ink is at least 99 per cent of its
maximum. Line heights were read from row profiles of the decoded ink. Legibility at 390 px width was judged on
area-downscaled frames (190 to 1).

## 1. Shot 23 (rebuild): verdict **ACCEPT AS CLIP**

### Earlier findings

| Id | Status | Evidence |
|---|---|---|
| R23c-01 (credit unit 27 px, 5.48 px at 390) | **CLOSED** | Viewpoint caption and all three credit lines are now 33 px from ascender top to baseline (rows 689-721, 743-775, 794-826, 858-890), x-height 24 px. That is **6.70 px at 390 px width** (floor 6). The block's rows are pixel-for-pixel the same as the 56 variant's (largest difference 4 of 255, which is encoding). Unit bottom 899 (descenders), 30 px above the caption zone (929). |
| R23c-02 ('west' over the arrow tip in the sky) | **CLOSED** (under root's design ruling) | 'west' no longer appears above the Sun. In the region where it used to be, the new build equals the old build with the label removed. The label is now centred under the Sun on every frame where it shows: label centre within 1 px of the Sun core's centre (f74: label x 1327-1477, centre 1402; Sun core x 1347-1456, centre 1401.5). It moves with the plate's drift (26 px from f32 to f74, the same as the Sun). Vertically: the horizon line under the Sun is at y ≈ 595 and the Sun core spans y 540-588. The glyph spans y 734-780 (top of the 't' to the baseline), so its top is about 139 px below the horizon, in the glare column on the ground. At 1920 and at 390 it reads as the compass label for the point where the Sun rises. First ink f32 (1.333 s). The 'rise' cue is f33 (1.375 s). Whole ink from f39 (1.625 s) to f74, constant (ink relative luminance 0.858, 2922-2933 glyph pixels). The label keeps whole ink through the word 'west' (f62, 2.593 s) and the last frame. |
| R23c-03 (labelled equal-area latitude inset not in 23) | **CLOSED by root's scene-level ruling**; picture unchanged | Root ruled that es06 item 4 is carried by shots 26 and 27, not added to 23, and the package B reviewer confirms it there. The inset in 23 is unchanged. Its region shows no difference from revision 2b on any frame. |
| R23c-04 (inset 2-3.2 px from content at floor 6) | Unchanged (Low, as before) | Inset region identical to revision 2b. |
| R23c-05 (arrow aura) | Unchanged (Low) | Arrow region identical to revision 2b. |
| R23c-06, R23c-07, R23c-08 (cuts, word after the cut) | Unchanged (Low, assembly/real-time list) | Same frame count, same plate move, same cue times. |

### Contrast of 'west' (named exception: ratio ≥ 4.5 against the brightest 1 per cent behind it, on every whole frame)

- Every whole frame f39-f74 (36 frames): **worst 5.47 (f40)**, best 5.49. Background p99 0.115-0.116,
  ink 0.858. With the unpadded glyph box the worst is 5.80. Passes.
- Glare growth over the shot is negligible here, because the plate is held at one zoom and only drifts.
- During the fade-in (f32-f38) the ratio rises from 1.0 to 5.3. The rule applies only to whole frames, so this does not count against it.
- My figure is lower than the maker's 8.70 (f63). I could not reproduce 8.70 from the decoded picture.
  The background behind the label at f63 has p99 relative luminance 0.1155 (padded box), not the roughly 0.05-0.07 that
  8.70 implies. Both readings pass 4.5. See the tooling note below.

### Legibility at 390 px width

'west' is 47 px from the top of the 't' to the baseline and 38 px x-height: **9.5 px / 7.7 px at 390**. It is off-white on warm brown glare
and clearly legible. The credit block and viewpoint caption are legible at 6.7 px. No banding in the glow or glare:
10-bit samples down the glare column decline monotonically. The rings I first saw on an 8-bit view were my own
conversion. The 10-bit values equal revision 2b's away from the overlays.

### Nothing else changed

Across all 75 frames the differing pixels fall in exactly three places:
- the old 'west' box (x 1296-1483, y 268-323);
- the new 'west' box (x 1296-1483, y 730-785);
- the credit block (x 103-750, y 738-904), where the old smaller unit was replaced.

The viewpoint caption, corner tag, inset, arrow and plate are unchanged everywhere. This is consistent with the
maker's frame records (plate region equal to the source rebuild on every frame, 0 differing).

### New findings on 23

| Id | Severity | Finding |
|---|---|---|
| R23r3-01 | Low (record) | shots/shot-23.json still carries the note "Revision 2 … arrow at the Sun, 'west' above it …". It now describes the wrong layout. Update the note when the clip is filed. |
| R23r3-02 | Low (tooling) | The builder's contrast figure for 'west' (8.70 worst) is about 1.6 times what the decoded picture gives (5.47). The verdict does not change, because both pass 4.5. But the gate should be reconciled against the decoded frame, since its margin is what the named exception relies on (see 56 below, where the decoded margin is smaller). |

## 2. Shot 56 variant vs accepted revision 2c: verdict **REPLACE THE ACCEPTED CLIP WITH THE VARIANT**

(The accepted 2d5220ff clip stays accepted until the replacement is recorded. Nothing in this verdict withdraws it.)

**Pixel-difference claim: verified.** Over all 159 frames, the only differing regions are:
- the old 'west' box (x 1302-1488, y 268-323);
- the new 'west' box (x 1302-1488, y 729-785).

Nothing differs outside them at my threshold of 2 of 255.

**Contrast of 'west' (every whole frame, f65-f158, 94 frames):** worst **4.79 (f158)**, best 5.37 (f65). The
background p99 rises from 0.118 to 0.140 as the push-in (zoom 1.0 to 1.099) brings the glare column up behind the label. With the unpadded glyph box the worst is 5.09. **Passes 4.5, with a thin margin at the end of the shot.** The maker's 8.61 (f80) is not
reproduced: I read 5.28 at f80. During the fade-in (f57-f64) the ratio is below 4.5 (for example 4.28 at f62), which the rule does not count.
For comparison, the accepted clip's 'west' in the dark sky reads 13.36 at f158.

**Placement:** first ink f57 (2.375 s), one frame before the 'sun' cue (2.433 s). Whole from f65. The label is centred on the Sun
within 1 px at f158 (label centre 1407, Sun core centre 1406.5). Glyph y 734-780, about 139 px under the horizon (y ≈ 596-600 at
the Sun at the end of the push).

**Legibility at 390:** same as 23 (9.5 / 7.7 px), clearly legible on every sampled frame, including the four-line inset statements and dial at the end.

| Contract row | Variant vs accepted | Reason |
|---|---|---|
| es06 placement ('west' on the horizon under the rising Sun) | **BETTER** | The accepted clip has 'west' in the sky above the arrow. The variant has it at the Sun's horizon point, as the scene's words ask. |
| R02 (finished-shot plate attributes) | **EQUAL** | The plate is untouched (0 differing pixels outside the two label boxes). The label sits on the ground glare about 139 px below the horizon, clear of the limb, the atmospheric layers and the Sun disc. |
| Crowding | **EQUAL** (count); separation slightly better | Same items and words. 'west' leaves the busy upper right (arrow tip, dial) for clear ground under the Sun. |
| Label contrast | WORSE but passes | 4.79-5.37 against 13.36 in the sky. It passes under root's named exception only. |

The placement row is the one the contract names. The variant improves it without touching the plate. Its one
loss, lower contrast, stays above the exception's 4.5 on every whole frame. So I recommend replacing the clip.

## 3. Pair consistency (23 rebuild and 56 variant)

| Property | 23 | 56 variant | Consistent? |
|---|---|---|---|
| 'west' glyph rows / size | y 734-780, 47 px ('t' top to baseline), x-height 38 px | same rows; row profile identical within 1 px per row | yes |
| 'west' ink | rel. luminance 0.858 (≈ 242 of 255) | 0.858 | yes |
| Placement | centred on the Sun (±1 px), about 139 px below the horizon | same | yes |
| Arrival / fade | first ink 1 frame before its cue, whole after 7 frames | first ink about 1 frame before its cue, whole after 8 frames | yes |
| Credit unit and viewpoint caption | 33 px lines at the same rows and leading | identical (largest difference 4 of 255) | yes |

## Summary

- 23: **ACCEPT AS CLIP**. R23c-01 closed (6.70 px at 390). R23c-02 closed (centred under the Sun; worst contrast 5.47).
  R23c-03 closed by root's ruling. Lows unchanged. Two new Lows: a stale spec note, and the gate's contrast figure not reproduced.
- 56 variant: **REPLACE THE ACCEPTED CLIP WITH THE VARIANT**. Pixel claim verified. Worst whole-frame contrast 4.79 at f158 (passes, thin margin).
- Pair: consistent in size, ink, placement and timing.
- Not checked here: sound, sync, real-time viewing by a person.
