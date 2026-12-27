# Ocean v2.8 · corrections and evidence

The 15 changes are listed in cuts28/list.json. The other 65 cuts retain v2.7 packet sequences. The frozen narration, words, 143 subtitle cues and total duration are unchanged. No release verdict is implied by individual test results.

* The ship has animated contact reflections. Shots 6 and 7 now use a changing three-quarter projection with underwater lighting, shaft shadows and a 28× register against a fixed datum. Shot 10 samples the actual geometry 16 times per inset pixel. The salt illustration uses a refractive sphere over seawater and the registered 35 g/kg approximation. Its visible markers represent ions, not a one-to-one mass count.
* The gill section uses a lit membrane surface. The colour key returns at reversal. The moving fish and organ shading use procedural texture and light. In the freeze comparison the labels are composited last. The checks in evidence/28/labels.json track bright glyph regions across all 502 frames. The minimum share remaining above code 206 is 99.96%. Shot 59 shows ions moving both ways before the full question appears.
* R01, R04, R05 and R06 use the exact moving Earth and day/night sequences measured in verification27.md. See evidence/27/clouds.json and disc.json. For R02 and R03, the photographic textures and camera simulation are described in rights28.md. The independent first proof found R03 comparable in all attributes and R02 below on emergence and scattering. The first sunrise was set aside. The second combines a more concentrated direct beam, warm extinction, directional flare and darker foreground. Its independent shot assessment is in evidence/28/riseB.md.
* The limb model takes a local tangent view at 430 km altitude, radius 6378.137 km and focal distance 4950 in 1920-wide texture coordinates. The relative camera travel is 7.66 km per second. For the near side the camera intersects a spherical surface, advances the projected longitude and samples the photographed cloud deck at the resulting angle. Photographed atmospheric structure supplies fine layers. A redrawn solar core and glare use a ray-depth table, image-based exposure and artistic bloom. The model does not predict irradiance or reproduce a specific observation.
* The rain, logo and original voice retain their existing timing. New dynamics use the same instruments, natural recordings and a revised opening arrangement. PCM audio measures −14.1 LUFS integrated, −2.1 dBTP, −17.9 LUFS minimum speech short-term and 12.5 LU minimum separation. See evidence/28/pcm-b.json.

## Opening proof history

The independent reviewer held A on depth, motion, finish and sound. B changed the first-minute picture and added musical accents. The second comparison passed the four picture attributes and held sound. C retained B picture and changed only sound in the 36.8–61.77 s interval, with a rising figure, a break as the salt disappears and a descending answer on the settling hull. The independent reviewer then rated all five dimensions comparable on the first-minute proof. See evidence/28/benchmark.md, benchmarkB.md and benchmarkC.md. These are proof decisions. Full-master review is a separate determination.

## Final decoded checks

Master SHA-256 72361023d052ff41a898f4429e65dd0956628da985ad4f74d5bb8c238d8ac05e. 1,011,972,369 bytes, 12,762 frames with uniform 1/24 s steps and default English timed text. The audit covers 225 inventory rows and shows decoded equality with six individual cuts. The 65 retained sequences have matching compressed picture packet hashes. All 13 package checksums matched the separate APFS clone. Six project preflight tests and the direction check passed.

Whisper measured 1.56% strict word error and 0.95% after the existing normalization. Wav2Vec2 measured 4.25% and 2.43%. Both normalized results meet the 3% criterion. The 143 cues reconstruct the same 1,153 words. Wav2Vec2 found 142 starts within 189 ms. The first was unmatched. An isolated narration onset at −45 dB RMS in 10 ms bins measures 4.060 s, with maximum correlation at zero lag against the master for 4.0–4.5 s (r=0.9935). Whisper's coarse timings flagged 73 cue starts, so they are not a second precise timing confirmation.

Estimated water coverage is 4,580/12,762 frames (35.89%) in both counts. This includes underwater views, broken ice and illustrated water. The revised shot 4 uses seawater across the frame behind the sample. Its graphics leave over half the water image uncovered. The estimates use shot masks with every decoded frame screened for significant changes. They remain conditional on visual classification. See water28.py.

## Browser evidence

The Chrome page reached its end on both runs, logging 143 active cues each, 5,315 nonzero audio samples of 5,317 per run, no warnings and zero drops. The final frame counters were 12,766 and 12,762 respectively, with four additional startup counts on portrait. The file has 12,762 frames. Maximum playback clock discrepancies were 27.3 ms and 14.6 ms. See v28-playback.json and the two responses in evidence. Playback telemetry and visual/audio observation are separate.

## After independent review

The 35 g/kg cross-reference in the sources supplement now points to OC-011. The film and captions did not change. extinction28.py checks the exact renderer's direct-transmission lookup against a 25 m quadrature at 201 tangent heights. The largest absolute RGB difference is 0.0000872, with transmission increasing monotonically at each wavelength. This checks numerical extinction. It leaves the empirical glow and in-scattered light unvalidated. The independent R02 hold remains.

Both Gemini 3.8 Flash reviews returned empty findings. The picture proxy has 512 × 288 frames at one per second and full mono audio. The second packet has 128 kbps stereo and caption text. Both checks validated the re-derived requests, response hashes and ledger. The latest Claude ledger check remained f2b98332 with no absent rows. Each call ran once. Counted QA was USD 0.063720. No new paid generation or narration.
