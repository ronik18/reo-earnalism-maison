# Ocean v2.2 · Technical verification

Master SHA-256 `71738ae28e4f4c4783ec0bd324b1d71fd6170ddbb308fd2e84833103f2d1e7ef` · 1,072,010,655 bytes · 531.750 seconds · 12,762 frames · 1920 × 1080 at 24 fps · 48 kHz stereo AAC.

## Changes from v2

The first independent Chrome review is preserved in first-review.md. Shot 27 limits marker travel so arrowheads stay visible. Shot 35 now uses a different portion of the cleared misty river. Shot 60 spells out the freezing question over ice. The spoken question retains the original wording. The other 77 shots have unchanged encoded picture data. See evidence/packet-comparison.json. The Ocean 09 ending, contract v2 and DQ exemption remain in force.

The portrait player keeps the English captions next to the picture. This affects the local review player only. The upload platform controls placement. The embedded English track and sidecar match. The server converts the track for native browser display.

## Sound and captions

The first level adjustment still left short speech and background separation failures. The second method used measurements after limiting to adjust the existing voice and background stems. The final AAC measured −14.3 LUFS integrated and −1.8 dBTP. Across 4,650 speech windows, minimum short-term voice loudness was −17.9 LUFS and minimum separation was 12.3 LU. See evidence/master-v22-levels.json. Speech recognition ran separately.

The audio in the intermediate mix and v2.2 has the same elementary AAC SHA-256 `2ea7465c2c9032f517ff544f5a40fcc15e049b61aef56618b6cbf7da9f2fc7fd`. Whisper and Wav2Vec2 robust measured 0.87% and 2.08% word errors after form normalization. See evidence/whisper.json and evidence/robust.json for strict scores and substitutions. The four extra words proposed by Whisper over the musical tail were inaudible on inspection.

All 143 captions match the frozen 1,153-word script after normalization. Wav2Vec2 matched 142 cue starts within 200 ms. The opening was checked against the isolated stem at 4.06 seconds. Whisper's coarser start estimates disagreed on 73 cues. See evidence/cue-check.json.

## Assets and delivery

final/final-assets.json binds the master to 196 source and derivative records with credit, licence and SHA-256, including the 80 shots. Upstream Earth data digests are carried from the source registry. The private distribution folder contains the media and all 13 files listed in SHA256SUMS.txt. Only metadata and verification records belong in Git. No new footage generation or narration was purchased.
