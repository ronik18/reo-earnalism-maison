# Ocean v3.0 · verification

Master `3ced23e34daa7ad812159ab82a069a9dbd9c492c8b4754b3cd06e20623650c8d` · 955,901,155 bytes · 531.75 seconds · 12,762 frames at 24 fps · 1920×1080 H.264 · stereo AAC 48 kHz · 143 English captions. All 13 package checksums verified. The DQ shot plan passed the direction check. The 245 records in final30/final-assets.json include licence, credit and SHA-256. Rights records through rights29.md carry forward with the changes below.

## Changes from v2.9

70 of 80 encoded shots match v2.9 including the opening, atmospheric proof, globe transition, CTA and logo. See evidence/comparison30.json. All ten new cuts were compared with the assembled master at native decoded resolution in audit30.py. The only exact repeats at 320×180 are frames 12499–12502 at the original logo entrance. No very dark frames were flagged.

- 6, 7 and 10. Replaced the multiplied inset with a full-frame ship simulation and close view. The mesh settles by 0.18728 m. The separate straight-sided example goes from 10 m to 10.25 m.
- 21 and 22. Two moving windows from the credited USFWS recording replace the single extract described in rights29.md. Offsets 19.35 and 2.95 seconds, 0.61× with frame blending. The 293 adjacent luma comparisons beneath the labels at 480×196 all show change. Minimum absolute differences averaged across the region are 0.437 and 1.952, medians 2.39 and 5.06. First to last differences are 42.76 and 89.99. See evidence/30/trout.json. These measurements support the playback test and cannot alone establish perceptually convincing movement.
- 28. A single temperature fact over river footage replaces competing diagrams.
- 53, 58, 59 and 60. The rock fracture model uses moving relief and the registered National Park Service Grand Canyon surface for land, then NOAA seafloor texture for seawater. Tracers distinguish the exchange directions. Two written questions distinguish the midnight premise from ordinary freezing.
- Existing voice and captions retained. The music and surf edits around 409–430 s and 508–521 s use previously registered material. Master −14.1 LUFS, −2.1 dBTP and 5.3 LU range. Minimum measured speech −17.9 LUFS and separation 12.5 LU over 4,650 speech windows.

## Coverage and limits

8,055 footage frames plus shots 2, 78, 25, 37 and 65 would give 9,019/12,762 or 70.67% if those photographic composites qualify. This estimate depends on independent visual assessment. The 2D and data categories account for 1,022 frames combined. Both water estimates give 4,580/12,762 or 35.89% by visual regions, including underwater views and ice. See evidence/30/water.json. Reference identities are in reference30.json. R04 repeats a still, limiting temporal comparison. The shot 26 correction documented in evidence/29/row.json is preserved.

## Caption timing

The normalized script and 143 caption texts match. Word error rates after handling accepted forms are 0.87% Whisper and 2.43% Wav2Vec2, with strict rates of 1.47% and 4.25%. Wav2Vec2 aligned 142 starts within −92 to +189 ms. The unmatched first cue at 4.060 s matches the isolated onset. The first six decoded seconds match the preceding cut at 16 kHz mono float SHA-256 8cc30694e3d37914787a8787c65c97aa1ae552b31f909915a00693c980bb8a69.

Whisper has 73 timing exceptions. As a different test, sync30.py checked every caption window against the isolated narration using normalized cross-correlation over ±300 ms. All 143 strongest matches were at zero lag, minimum correlation 0.96815. This verifies transport of the original timing through the mix and encode. It cannot establish the linguistic accuracy of an original boundary. Independent viewing is still important.

FV-1 held at 91. Both runs completed, with all captions and zero dropped frames. The fish motion issue was cleared and the Earth and named reference comparisons were comparable with the R04 limitation. The new mineral models looked pasted on and the question preceded the sulphate explanation. Two Gemini 3.8 Flash proxy reviews returned no findings for a combined USD 0.066564. See review30.md.
