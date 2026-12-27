# What If the Ocean Turned Fresh Overnight?

**Ocean v2.5** · SHA-256 `6abc6bcc4b79e9ef99fe8625b57fa89ef296af20dca82a83d55afd4a3126dea3`

The master runs 08:51.750 and contains 12,762 frames at 1920 × 1080, 24 fps, stereo AAC at 48 kHz and 143 English captions. It is 1,040,072,883 bytes. The owner handles upload. Consult final-status.md before using any of the files.

## What changed

* The v2.4 independent review scored 87/100. It identified early gill graphics and a six-shot repeated layout. Both were confirmed and corrected in the master.
* The kidney graphic ends at 02:47.250. The gill graphic begins there, 10 ms after the corresponding subtitle starts. The same fish diagram bridges the two underlying shots. The 02:10 monkfish uses a wider view from an earlier portion of the recorded dive. Its natural camouflage still makes it challenging to see.
* The 04:06–04:12.250 full-frame seawater cutaway divides the paired winter diagrams into runs of two and three shots. The comparison retains fresh water on the left and seawater on the right. A one-pixel remnant under a label was removed.
* Added layers and texture to the model fissure and removed a redundant line of text from the undersea reaction. The description includes a non-endorsement statement. The narration, voice-only pause, painted stripe return and selected Ocean 09 ending are retained. The original approved branding remains.
* Seven shots differ from v2.4. Shot 31 restores the previous full-frame source. The other six are 18, 21, 22, 26, 53 and 58. The packet comparison confirmed the other 73 edits are untouched. Relative to the first browser candidate, 61 of 80 shots still have unchanged encoded video data.

## Verification

Full decode succeeded. The 79 shot boundaries and frame-change measures were extracted from this master. No near-black frames were detected. Four identical adjacent-frame comparisons at 320 × 180 occur on the closing graphic. The original plan carries length_exemption DQ. Its hash and the v2 contract hash are unchanged. The conformed plan passed the direction check.

The embedded English cues and the SRT agree. The captions match the frozen 1,153-word script. Wav2Vec2 placed 142 cue starts within 200 ms. The first was checked against the isolated stem at 4.06 seconds. Whisper’s coarse timestamps disagreed on 73 cues. The two recognition tests returned normalized word error rates of 0.87% and 2.08%. See cue-check.json, whisper.json and robust.json.

The AAC elementary stream and subtitle digest are identical to the previously reviewed v2.3 sound. See sound25.json for the binding. This allows reuse of the complete stereo review. The full master measures −14.3 LUFS integrated and −1.8 dBTP. In 4,650 speech windows, the minimum speech loudness was −17.9 LUFS and the minimum separation from background was 12.3 LU. These are measurements of the preserved audio, independent of browser speakers.

The 195 asset records include licence, credit and SHA-256. All 80 sets of shot dependencies match the conform. Upstream Earth digests follow the source registry. All 13 delivery checksums passed. The supplement sources.md documents 17 factual rows with additional evidence. No new paid media or narration was made.

## Delivery

The description includes the chapters, science links and credits. The three thumbnail choices are separate JPEGs. Optional mid-roll breaks are 03:01.250, 04:42.292 and 06:04.542. Prefer one at 04:42.292, between the winter and circulation sequences.
