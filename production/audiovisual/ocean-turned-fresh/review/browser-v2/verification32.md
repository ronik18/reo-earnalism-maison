# Ocean v3.2 · master verification

SHA-256 `1d294884c97370c809bd0bc3f0d13d477cefcf15a5fd94a5ee37e1f46655168f` · 1,008,964,332 bytes · 531.75 seconds · 12,762 frames · 1920×1080 progressive H.264 at 24 fps · 48 kHz stereo AAC · 143 English cues. All 13 long-form checksums and all nine companion checksums passed after the delivery clone. The DQ plan passed direction_check.py.

## Editorial changes and regression evidence

- 72 of 80 shot packet sequences match v3.1. The eight changes are 5, 29, 30, 53, 58, 59, 60 and 68. Each decoded picture was also checked against the corresponding cut at native size. See evidence/comparison32.json and evidence/32/audit.json. Only the original four logo entrance repeats were found at 320×180. No very dark frames were detected.
- 5 and 68. Removed the cruise liner and its funnel emblem. Used the National Park Service Acadia harbour pan from 49.15 s and the overlook from 45.12 s. Local camera tracking samples the pan by distance, with a 1.5% edge allowance. At 320×180, minimum frame-to-frame average absolute luma differences changed from 0.008 to 6.30 and from 0.053 to 5.43 respectively. The earlier faulty pan tests are recorded in evidence/32/pan*.json. All three thumbnails were inspected. The Waterline video and cover now exclude the liner too.
- 29 and 30. The moving wave and river plates meet a calculated depth section. Surface brightness modulates the underwater shafts. The brighter, colder fresh layer sits above the denser 4 °C layer. The ice grows at left and seawater remains liquid at right. Model labels distinguish these states from observations.
- 53, 58 and 59. The land wetting front varies with position, roughness and distance to the fracture. A persistent key identifies ions in the ocean-floor model. Gold travels into water, violet into rock. Labels are composited last to keep moving markers clear of text.
- 60. “Can freezing remove all the salt?” starts at frame 10,235, after the sulphate cue. The existing voice remains intact. The original score recedes for the sinking water, returns with the southbound current and narrows in level through the credits. No new paid generation or narration.

## Coverage and evidence limits

The plan includes 7,984 frames classified as footage. Including 2, 78, 25, 37 and 65 gives 8,948/12,762 or 70.11% if those photographic composites and the moving surfaces in 27 and 29 qualify. Shot 29 is hybrid and the live surface occupies only the upper part. Excluding its 283 frames reduces this estimate to 67.90%. The 2D and data categories total 853 frames. Water coverage is estimated at 4,863 frames or 38.11%, including underwater views and ice, both for whole shots and frames using the specified image regions. Reference identities are in reference32.json. R04 repeats a still, limiting temporal equivalence.

The inventory covers 264 assets and production dependencies with licence, credit and SHA-256. Source restrictions from rights26.md through rights29.md carry forward. The Acadia footage, Grand Canyon materials, NOAA seafloor, surface and ice sources are retained under the previously documented terms. The new shot and sound tools are in cuts32/sources.json. Older production dependencies are retained for lineage. Only the shot plan and the selected vertical35 register describe this delivery. The two companion reviews in evidence/32 are in chronological order, with vertical-final.md evaluating the final files.

## Sound and captions

Measured −14.1 LUFS, −2.1 dBTP and 5.7 LU range. Minimum narration −17.9 LUFS, minimum separation 12.5 LU. Normalized script and captions match. Word error rates are 0.87% Whisper and 2.43% Wav2Vec2 with accepted forms, 1.47% and 4.25% strict.

Wav2Vec2 matched 142 starts within −92 to +189 ms. The first cue matches the 4.060 s isolated onset with unchanged decoded audio through six seconds. Whisper retains 73 timing exceptions. Independent waveform testing found zero lag over all 143 cue windows, minimum normalized correlation 0.96815. This checks preservation in the delivered mix, without independently establishing every original linguistic boundary.

FV-1 held at 92/100. Both 531.75 s playbacks completed at 1× with 143 caption cues, zero drops and no warnings. The reviewer instruction mistakenly specified 532.75 seconds. No media was lost. The emblem, winter section, wetting front, tracer key and freezing question were cleared. Remaining concerns include the small vessel beside the pier, the switch to a batfish and water location in the fracture. The reference register has been updated. The two verified Gemini picture and sound receipts total USD 0.070982 and returned no findings on their respective proxies.

The Git text copy of the full-size response removes one trailing space. The delivery review folder retains the raw response unchanged.
