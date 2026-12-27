# Ocean v3.1 · master verification

Master SHA-256 `a17d2efeba2b8024e055bfee44f325e81aceab57a9a828419b4cd15c1df461ab` · 1,079,439,269 bytes · 12,762 frames · 531.75 s. The H.264 picture is 1920×1080 progressive at 24 fps. The audio is stereo AAC at 48 kHz. The English track contains 143 cues matching the sidecar. All 13 checksums verified. The DQ shot plan passed direction_check.py.

## Picture and edit

The access-unit hashes in evidence/comparison31.json show that 71 of 80 shots match v3.0. All nine changes were also checked against the decoded master in audit31.py. Motion inspection at 320×180 found no very dark frames. The four repeated frames at the original logo entrance were retained. The trout, sunrise, globe handoff and twilight inserts are unchanged. Reference identities are in reference31.json and matched samples in sessions/v31/comparisons. R04 repeats a still, limiting temporal comparison.

- 27, 29 and 30. Removed the sentences competing with the cooling arrows. The real moving surfaces are illustrative plates, with the vertical flow and the example temperatures identified as a model. The river and sea comparison leads to an ice cross-section on the left with a liquid surface at right. No salinity or temperature was inferred from the appearance of source footage.
- 39 and 40. A moving sea surface and illuminated depth section put the two paths at different levels. Streamlines return through the lower layer, with north on the right. This is a simplified section, without quantitative depth, speed or transport predictions.
- 53, 58 and 59. Dedicated full-frame models replace the floating insets. National Park Service Grand Canyon material supplies the land texture. NOAA supplies the second rock texture. The ion colours distinguish movement in opposite directions. Their counts are illustrative.
- 60. The question begins at frame 10,235 (426.458 s). The last sulphate caption ends at 426.395 s. The actual ice view and its question carry the pronoun in the next line.
- Closing sound. Replaced the repeating shore segment with the original score and a single continuous 31-second field recording. No new narration, music generation or paid media. Picture packets for credits, Moon, logo and CTA retained.

## Audit scope

The 254 asset records in final31/final-assets.json have licence, credit and SHA-256. See rights26.md through rights29.md and the latest plan. The new original render and sound sources are in cuts31/sources.json. The public credits include all contributing agencies and the USFWS hatchery film. The sea, river and ice inputs retain their original terms. The models are explicitly labelled. No additional third-party asset was introduced for this cut.

The plan records 7,984 footage frames, including the moving plates with labels or simple arrows in 27 and 29. Adding the photographic composites in 2, 78, 25, 37 and 65 gives 8,948/12,762 or 70.11% if independently accepted. This excludes the ice cutaway, all fracture models and both circulation illustrations. The 2D and data categories total 853 frames. The water estimate from declared regions is 4,863 frames (38.11%) both by whole shots and by frame. This includes underwater views and ice. It is not semantic segmentation.

## Sound and captions

Master −14.1 LUFS, −2.1 dBTP, 5.7 LU range. Minimum short-term narration −17.9 LUFS. Minimum music separation 12.5 LU. Normalized error rates were 0.87% for Whisper and 2.34% for Wav2Vec2, with strict rates of 1.47% and 4.16%. The normalized script and caption text match.

Wav2Vec2 matched 142 cue starts between −92 and +189 ms. The first onset matches 4.060 s. The first six seconds of decoded 16 kHz mono float audio retain the prior hash. Whisper has 73 timing exceptions. In a separate waveform check all 143 windows around caption starts matched the approved narration at zero lag, with minimum normalized correlation of 0.96815. This verifies timing preservation during mix and encode. It does not establish each original word boundary independently. See evidence/31.

FV-1 held at 90, identifying a cruise ship emblem in shot 5, the missing sense of vertical stratification and imprecise question and ion key. The same ship features in the Waterline Short and cover through vertical33. Keep those versions private. Both Gemini reviews returned no findings and totalled USD 0.068885.
