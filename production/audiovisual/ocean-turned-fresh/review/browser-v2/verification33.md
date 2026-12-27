# Ocean v3.3 · master verification

SHA-256 `d2bbbb46dc2fa2e80d9bc9bd6a7f68b2b5ec98fb5f3caa2cbb86a26b4e1d7644` · 1,008,964,332 bytes · 531.75 seconds · 12,762 frames · 1920×1080 progressive H.264 at 24 fps · 48 kHz stereo AAC · 143 English cues. All 13 long-form checksums and all nine companion checksums passed after the delivery clone. The DQ plan passed direction_check.py.

## Editorial changes and regression evidence


- Shot 5. Reframed the licensed Acadia pan and tracked the vessel with a hull pointer so the pier no longer has to carry the explanation.
- Shot 17. Introduced the batfish explicitly as another example to clarify the pronoun across the cut.
- Shot 58. A high-contrast leader tracks the water inside the fracture. No change to the continuous motion through shot 59.
- With roughly 1 GiB free, mux33.py wrote the new shot samples and index into a separate APFS clone, repacking audio and captions without changing their content. Unused space in the three sample ranges was zero-filled. The original master remains intact. Full decode succeeded. All 12,762 frame timestamps and durations were checked. Packet sequences match v3.2 in 77 of 80 shots. All three changed shots match their standalone cuts after decoding at native size. See evidence/comparison33.json and evidence/33/audit.json. The motion scan found only four original repeated frames during logo entry and no very dark frames.
- The AAC payload and caption file match v3.2. The same original score, field sound and narration are used throughout.

## Coverage and evidence limits

The plan includes 7,984 frames classified as footage. Including 2, 78, 25, 37 and 65 gives 8,948/12,762 or 70.11% if those photographic composites and the moving surfaces in 27 and 29 qualify. Shot 29 is hybrid and the live surface occupies only the upper part. Excluding its 283 frames reduces this estimate to 67.90%. The 2D and data categories total 853 frames. Water coverage is estimated at 4,863 frames or 38.11%, including underwater views and ice, both for whole shots and frames using the specified image regions. Reference identities are in reference33.json. R04 repeats a still, limiting temporal equivalence.

The inventory covers 270 assets and production dependencies with licence, credit and SHA-256. Source restrictions from rights26.md through rights29.md carry forward. The Acadia footage, Grand Canyon materials, NOAA seafloor, surface and ice sources are retained under the previously documented terms. The new editing tools are in cuts33/sources.json. Older production dependencies are retained for lineage. Only the shot plan and the selected vertical35 register describe this delivery. The two companion reviews in evidence/32 are in chronological order, with vertical-final.md evaluating the final files.

## Sound and captions

Measured −14.1 LUFS, −2.1 dBTP and 5.7 LU range. Minimum narration −17.9 LUFS, minimum separation 12.5 LU. Normalized script and captions match. Word error rates are 0.87% Whisper and 2.43% Wav2Vec2 with accepted forms, 1.47% and 4.25% strict.

Wav2Vec2 matched 142 starts within −92 to +189 ms. The first cue matches the 4.060 s isolated onset with unchanged decoded audio through six seconds. Whisper marked 73 exceptions. In 62 instances the loudest 5 ms block within 50 ms of its estimated word start was below −45 dBFS on the isolated voice. The new acoustic test uses the second recognizer to locate each word neighbourhood and searches backward for 40 ms of silence. At all three thresholds, −50, −45 and −40 dBFS, 135 cue starts including all 73 exceptions measured within ±200 ms. For the remaining eight starts (3, 20, 37, 46, 50, 73, 96 and 98), both recognizers independently put the word within tolerance. Correlation with the delivered audio measured zero shift in all 143 cue windows, minimum 0.96815. These tests support retaining the original timings. They do not constitute individual human judgements of every onset. See evidence/33/acoustic.json, cue-check.json and cue-sync.json.

## Review

The fresh independent browser review held at 90.5/100. Both 1× Chrome passes finished with sound and all captions, zero warnings and zero drops. The reviewer used intermittent live screenshots and heard the entire soundtrack twice in chronological compressed stereo extracts, separately from browser output. All three blind comparisons preferred the revised shots. The two verified Gemini proxy reviews found no issues and settled at USD 0.070032. The browser findings remain actionable.

The Git copy strips a trailing space from the full-size response. The private delivery preserves the original.
