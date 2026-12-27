# Ocean v2.4 · What If the Ocean Turned Fresh Overnight?

The upload decision is in final-status.md. The owner handles upload.

| Master | Verified value |
|---|---|
| SHA-256 | `303065b9cb937d7be68abd0bbb55aaeecd46381b3e86ca28a4c395054eaaa047` |
| File | ocean-master-v2.4.mp4 · 1,047,023,442 bytes |
| Running time | 08:51.750 |
| Picture | 1920 × 1080 · 24 fps · 12,762 frames |
| Audio | 48 kHz stereo AAC · −14.3 LUFS integrated · −1.8 dBTP |
| English | 143 embedded cues and matching Ocean.en.srt |

## Corrections since v2.3

The highest priority finding concerned screen direction. The original pair of diagrams introduced fresh water on the right. The added winter graphics put it on the left. Both early panels now put fresh water on the left, including the two moving arrows. Lavender emphasizes the densest freshwater sample. Amber remains the salt colour.

The ship and bay backgrounds had internal source edits. Shot 5 now uses one continuous stretch of the original Acadia ship footage at 38% speed. Shot 26 uses a continuous portion of the cleared CC0 waves at 58% speed. The ship's focus changes during the shot. Under the same frame comparison, the largest mean change between adjacent frames within the two shots fell from 35.11 to 0.89 and from 60.78 to 4.74 respectively. These are mean absolute RGB differences on a 0–255 scale after area downsampling to 320 × 180. See motion23.json and motion24.json.

Shot 18 uses a closer, higher-contrast view of the naturally camouflaged monkfish. Shot 39 distinguishes southward deep water from northward net heat transport. Shot 59 now asks “All salt gone?” just above the scene instead of using a large central title. It appears later, during the last two seconds of the preceding caption. Shot 60 names freezing explicitly. The local player allows extra space below two-line captions on the full screen. The upload platform places captions independently.

## Scope of verification

* The seven changed shots are 5, 18, 26, 27, 28, 39 and 59. The encoded picture packets in the other 73 shots match v2.3. Across all browser review changes, 61 of 80 shots retain the original v2 encoded picture. The original stripe returns at 07:52.417. The selected Ocean 09 ending, DQ exemption, contract and plan remain unchanged.
* Complete decode succeeded. All packet timestamps fall on the 24 fps grid. No near-black frames appeared. Four repeated comparisons at inspection resolution occur at the start of the cream end graphic. The screen size and media clock are recorded separately from reviewer observations.
* The AAC and SRT digests are identical to v2.3. The separate stereo Gemini receipt covers the same audio and all 143 caption texts. See sound24.json. Independent speech recognition measured 0.87% and 2.08% word errors after normalization. One start time was checked using the isolated narration. The other 142 fell within 200 ms using Wav2Vec2 alignment. Coarser Whisper times disagreed on 73 cues. Minimum measured short-term voice loudness was −17.9 LUFS and minimum voice separation was 12.3 LU in 4,650 speech windows.
* Each of 195 records in final-assets.json has a credit, licence and SHA-256. All underlying shot asset IDs resolve in the same register. The unused Acadia coastline record was removed. The Acadia ship footage remains credited. Upstream Earth hashes follow the source registry. The private folder passed 13 checksum checks.
* All three thumbnails, the full description with credits, chapters, subtitles and mid-roll suggestions are in the delivery folder. For a single optional mid-roll use the scene break at 04:42.292.
