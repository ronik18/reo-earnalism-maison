# Ocean v3.4 · master verification

SHA-256 `76d962b8fa21ebc4c1d281ebfb0a9b12499e2ce36c506681c2a84a6bca01c056` · 1,008,964,332 bytes · 531.75 seconds · 12,762 frames · 1920×1080 progressive H.264 at 24 fps · 48 kHz stereo AAC · 143 English cues. All 13 long-form checksums and all nine companion checksums passed after the delivery clone. The DQ plan passed direction_check.py.

## Editorial changes and regression evidence


- Shots 2 and 78. The hollow ring follows the continuous painted band on the model hull. The first tracker confused short marks with this stripe during the push. The final tracking method isolates the widest band at a different hull coordinate.
- Shot 10. Changed projection and thickened the gauge to leave the lower caption region clear. Shot 26. The two bays appear in narration order and share a temperature only when the speaker gives it.
- Shots 38 and 48. Replaced fleeting counters with the range of dates for each complete excerpt. Source time windows remain unchanged. See sources.md, A2-38 and A2-48. Shot 47. Levelled the horizon.
- Shots 39 and 40. Advected individual tracers over a full moving underwater shot, then a surface plate above a shaded depth section. These are labelled models. The directional overlay describes the mechanism and does not give the filming location. No claim of observing or forecasting a specific flow.
- Shots 72–74. Moved attribution to the side so the wildlife remains in view. Score credits give way to a tidal question over the waves that leads to the Moon. Existing logo, CTA and soundtrack timings retained.
- The APFS clone contains new video samples in the twelve changed ranges and an updated index, preserving all original audio and caption packets. The former master was independently rehashed. A full decode and all 12,762 frame timestamps passed. The other 68 shot sequences matched v3.3. Native-size decoded hashes matched the standalone edits. The only repeated frames in the motion scan are four logo frames. Evidence is in evidence/comparison34.json, evidence/motion34.json and evidence/34/audit.json.

## Coverage

8,386 frames use footage as the plan category. Counting 2, 78, 25, 37 and 65 as photoreal brings that to 9,350 of 12,762 (73.26%). Excluding the hybrid shot 29 leaves 9,067 frames (71.05%). Removing both 29 and 40 leaves 8,909 frames (69.81%). The categorization of hybrids needs independent judgement. Water masks give a separate estimate of 4,863 frames (38.11%) including ice and underwater imagery, without adding 39 and 40. The method checks pixels within manually selected regions for change and obstruction. It is not semantic segmentation.

## Reference movement

The R04 reference pack supplies a still. The same [NASA source page](https://science.nasa.gov/svs/looking-at-our-world-from-space/) offers [SVS 2632 in motion](https://assets.science.nasa.gov/content/dam/science/cds/svs/a000000/a002600/a002632/a002632.mpg). The first 8,000,000 bytes of this video-only MPEG-1 reference have SHA-256 a08a31a898db08347e674f5f9513ea3359802ec027a9d06c869b8934981276f1. Compare the first 50 s for motion only. This private review source from NASA Scientific Visualization Studio is excluded from the film and release assets. The source still remains the spatial reference. See reference34.json, globe29.md and the shot 37 decoded hash in evidence/34/audit.json.

The inventory covers 279 assets and production dependencies with licence, credit and SHA-256. Source restrictions from rights26.md through rights29.md carry forward. The Acadia footage, Grand Canyon materials, NOAA seafloor, surface and ice sources are retained under the previously documented terms. The new editing tools are in cuts34/sources.json. Older production dependencies are retained for lineage. Only the shot plan and the selected vertical35 register describe this delivery. The two companion reviews in evidence/32 are in chronological order, with vertical-final.md evaluating the final files.

## Sound and captions

Measured −14.1 LUFS, −2.1 dBTP and 5.7 LU range. Minimum narration −17.9 LUFS, minimum separation 12.5 LU. Normalized script and captions match. Word error rates are 0.87% Whisper and 2.43% Wav2Vec2 with accepted forms, 1.47% and 4.25% strict.

Wav2Vec2 matched 142 starts within −92 to +189 ms. The first cue matches the 4.060 s isolated onset with unchanged decoded audio through six seconds. Whisper marked 73 exceptions. In 62 instances the loudest 5 ms block within 50 ms of its estimated word start was below −45 dBFS on the isolated voice. The new acoustic test uses the second recognizer to locate each word neighbourhood and searches backward for 40 ms of silence. At all three thresholds, −50, −45 and −40 dBFS, 135 cue starts including all 73 exceptions measured within ±200 ms. For the remaining eight starts (3, 20, 37, 46, 50, 73, 96 and 98), both recognizers independently put the word within tolerance. Correlation with the delivered audio measured zero shift in all 143 cue windows, minimum 0.96815. These tests support retaining the original timings. They do not constitute individual human judgements of every onset. See evidence/34/acoustic.json, cue-check.json and cue-sync.json.

## Review

Independent FV-1 held at 91. The portrait run dropped one frame between 04:15 and 04:20. Decoded 04:14–04:21 hashes match v3.3. The full-size run had zero drops. Both 1× runs reached completion with all 143 caption cues and no warnings. The reviewer saw intermittent live screenshots and heard both entire soundtracks as chronological mono extracts. All six references were comparable, including R04 movement. The Earth file was present and hashed for the comparison sheets. It became unavailable before independent review of opening sound and motion. The principal new finding concerns the late model disclosure at 03:10. The Gemini picture and sound proxies returned no findings. Both verified receipts settled for USD 0.067717 in total.
