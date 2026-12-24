# Earth flagship: full-master independent review, V15 (24 December 2026)

**Verdict: NOT READY.**

- **File:** `production/audiovisual/earth-stops/master-v15/media/private-master-v15.mp4`
- **sha256:** `0db88f85ca8a94ad6f29eb340d1ebefaa59be675e851e2ca72015c7151d629a5` (checked before review)
- **Shape:** 13,323 frames at 24 fps, 1920×1080, 555.1 s
- **Contract:** `prove/contract-v9.json`; method: `fv1-full-master-review-brief-20261222.md`
- **Reviewer:** Claude Sonnet 5.6 (`claude-sonnet-5-6`), which made no part of the film
- **Modality:** decoded frames and measurements only. I cannot play the film in real time and I cannot hear it. Nothing below is watching or listening.

Before phase 1 I had read the brief, the contract header, the bookends rules, the sidecar and the head of the edit list, to verify the file and plan the review. Scripts, notes, earlier reviews and Gemini results were opened only afterwards.

## Phase 1: first view (unedited)

First view (frames every 4 s with the caption file rendered on them at 480x270, plus native frames where something looked odd). Not a real-time viewing; nothing was heard. No local speech recogniser was usable (model weights absent).

- Promise (0:00-0:33): what happens if Earth stops, as three cases. Delivered: a case tag stays on screen and the three answers come back at 7:27-8:03.
- Attention likely to drop: long diagram and text holds at 3:16-3:26 (star ring), 5:23-5:35 (two text columns), 6:36-6:58 (one orbit ellipse), 7:15-7:22 (text only), 8:31-8:42 (chart).
- Not understood at a glance: 0:36 a label "air, illustrative" with no air mark visible in that frame; 4:36 a banded blue ball with no label yet.
- Looked wrong: 9:08-9:15 the lockup on the last screen reads as a tilted "L", a caret, then "Earnalism"; 9:00 the next-film card says "Picture from this film"; 8:52-8:57 credit text is very small at phone size; 0:52-0:57 a large two-line note sits where a player usually draws captions.
- Worked: one tag grammar (Today / Case 1-3 / In 2015); the NASA photograph and composite are named on screen as what they are; numbers on screen match the captions shown with them.

(Phase 2: the lockup is the approved logo video, unchanged, so it is not a finding.)

## Findings

### V15F-01 (HIGH): R-D4 fails when judged on the master

The row needs rendered Earth plates on at least 35 % of the picture seconds (4,664 of 13,323 frames). A shot counts only when the planet fills at least a third of the frame and overlays cover less than half of it. The build record says 38.3 % (5,104 frames), but it is computed from the shot plan and leaves out only shots 4, 24 and 34.

| Time | Shot | What is on the master | Frames lost |
|---|---|---|---|
| 5:57.3–6:08.4 | 45 | Planet radius about 383 px, 22 % of the frame (469 px is needed). The earlier clip review of this shot already ruled that it does not count. | 267 |
| 2:42.6–2:53.4 | 19 | The inset panel covers about 55 % of the globe. | 258 |
| 6:08.4–6:09.6 | 46 | First 29 frames, planet still below a third. | 29 |
| 4:51.2–4:59.2 | 37 | Planet radius about 465 px, 32.7 % of the frame: under by less than one point. | 191 |

- Without shots 45 and 19 only: 4,579 frames, 34.4 %.
- Adding shot 46: 4,550 frames, 34.2 %.
- Adding shot 37: **4,359 frames, 32.7 %**.
- If the end sequence is left out of the total (12,867 frames), the result is 35.4 % with shot 37 counted and 33.9 % without. The row says "of the master".

Radii are circle fits on the limb. The same fit reads 493 px on shot 1, where the render camera gives 493.95 px. Panel cover is the measured panel box against the fitted disc.

**Smallest correction:** make shot 19's inset cover less than half of the globe (+258 frames), and enlarge shot 37's planet by about 1.5 %, to a radius of at least 470 px (+191). That gives 4,808 frames, 36.1 %. Then count the row per shot on the master, not from the plan.

### V15F-02 (MEDIUM): credits card is a plain dark card (bookends, "No plain black or dark opening or closing")

- **Seen, 8:48.6–8:58.1:** unchanging text for about 9.5 s on a near-black starfield.
- **R-D1:** met only by the letter. A few faint stars drift about 9 px in 5 s, stop at about 8:56.3, and the last 1.8 s are frozen.
- **Smallest correction:** set the same card over a slow moving collage of the film's own approved stills.

### V15F-03 (MEDIUM): the strike-through reads against the narrator (es08; earlier finding E9)

- **Seen, about 4:32–4:36:** the lower third strikes out "a picture of a planet heated as ours is today".
- **Heard, per the caption:** "That is a picture of a planet heated as ours is today, not of a planet whose day lasts a year." The narrator affirms the struck words.
- **Contract:** the frozen es08 scene item prescribes exactly this design, so the build conforms. The finding is against the design.
- **History:** it has been raised before and is unchanged, so the brief (section 5) asks for a change of approach.
- **Smallest correction (needs a new contract version, the owner's to approve):** do not strike the true clause. Show "textbook picture: assumes today's heating", then "a day that lasts a year: not that picture".

### V15F-04 (MEDIUM): the next-film glimpse does not show the next film (bookends, end sequence)

- **Seen, 8:58.1–9:04.1:** the "Coming next" card uses this film's own globe (shot 64) and says "Picture from this film".
- **Rule:** real footage of the next video, or a still it will really use, filed as that video's asset.
- **Note:** an opening still for that film is already filed (AI-generated, so it would need a truthful mark).
- **Smallest correction:** use a still the ocean film will use and file it as that film's asset.

### Low

| Id | Time | Seen | Rule | Smallest correction |
|---|---|---|---|---|
| V15F-05 | 1:11.6–1:15.1 | The emblem disappears with nothing in that corner. | bookends: watermark for the entire video | Keep it on for frames 1718–1802. |
| V15F-06 | 8:48.6–8:58.1 | Credits are complete and include the required end-card credits, but are very small on a phone. | bookends: complete and legible | Raise the size slightly. |
| V15F-07 | records | The thumbnails and upload checklist are still bound to V14. The thumbnails are truthful renders. | R-F2, exact provenance | Re-pin the pack to the released hash. |

Lows carried from earlier reviews that are still open are listed in phase 3.

### Worked

- The numbers on screen match the narration as captioned.
- The photograph and composite captions are clear.
- The case tags are consistent.
- No watermark was found over text.
- No blank frame, flash or broken cut was found.
- The logo video is unchanged.

## Method and measurements

- **Frames:** every 4 s at phone size; native frames where needed; every shot sampled; frames c−2 to c+1 at all cuts; consecutive-frame samples and differences in moving shots 1, 2, 5, 7, 13, 37, 59, 61 and 64.
- **Every frame differenced:** no blank or flash frame. The only in-shot spikes are the two button clicks at 9:09 and 9:10.5. Static only on the held last screen.
- **Sound, measured:** −14.1 LUFS, true peak −1.9 dBFS, loudness range 2.9 LU, no clipped samples. M&E margin 12.9 LU is from the mix record, not re-measured.
- **Captions:** the muxed track equals the sidecar SRT. Its 1,374 words equal the script reading text. Fastest 18.2 characters a second; longest line 42.
- **Caption timing:** 106 of 140 cues have a measurable onset (after a pause in the narration master, aligned to the master's sound). Median error +2.5 ms. One cue (17) read over 200 ms; on inspection of the level it follows a weak sound before the phrase. The other 34 start mid-speech and were not measured.
- **Shots 24 and 34:** the captions are on every frame (cap height 32 px) and the insets are clear. The pixel rebuild reproduced 88/88 and 156/156 recorded frames exactly; the master matches the rebuild at 45.8 dB or better (shot 24) and the source at 41 dB or better (shot 34).
- **Speech recognition:** none on this master (no usable local model, and no download).
- **Chapters:** the description's chapter times match the shot cuts.

## Contract rows

| Result | Rows |
|---|---|
| Supported by what I measured or saw | R-D2; R-D3 (9:15); R-F4 (including faststart); R-F1 (words equal; timing as above; Gemini word check); R-E5; R-E6; R-E7; R-E8; R-C2; R-B3 (shots 8 and 63); R-A4 on-screen labels; R-D5 on sampled consecutive frames only |
| Met narrowly | R-D1 (V15F-02) |
| **Failed** | **R-D4** (V15F-01) |
| Records only | R-A1, R-A2, R-A5, R-A6; R-B1, R-B2; R-C1 (two recognisers passed the narration takes, not this master); R-C3; R-C4 (Gemini pronunciation check on the whole sound, one answer, no per-item result; no transcript of this master); R-E2, R-E3; R-F2, R-F3 |
| Not shown passed (gates) | R-A7 and fact gate (script clearance: factual verification HOLD); R-E1 and rights gate (rows unverified; release gate record holds, and was run on V14); R-G1 (no registered v1 found); R-G2 not checked |
| INSUFFICIENT EVIDENCE | R-ref-R01 to R06 (no attribute comparison against the private reference pack in this review; mandatory, so not passed) |
| X rows | X-C3: stills only. X-C5: Gemini heard the whole sound; no speech recognition on this master. **X-C7 is incomplete**: it needs the sound "measured and transcribed", and it is not transcribed. X-EF-H7: whole timeline sampled; not every frame viewed, not at speed. |

## Gemini results (read in phase 2)

- `es-v15-audio-01` (gemini-3.8-flash, sound derived from this master): all checks yes, no findings. Relied on for w1, w2, w3, w5 and w8 only.
- `es-v15-video-01` (480p, 12 fps proxy): all yes, no findings. Relied on for k2, k3 and k4 only.

Neither covers any finding above. Both are advisory.

## Judged by nobody

- Motion, cuts, flicker, popping, morphing and drift at normal speed; cue-to-word sync beyond the spots viewed.
- Expressive delivery, pace, mix balance by ear, loudness evenness, clean recording, room tone or loops, the music's fit and the tick at the 1.3 figure.
- Word error rate and an independent transcript of this master.
- Viewing on a real phone and the platform's own encode.
- The reference rows, rights and clearance, and facts beyond the on-screen values.

## Phase 3: earlier findings on this hash

**FIXED**
- First viewer: E1, E2, E3, E4, E5, E6, E8, E10, E12, E14, E15, E16, E20.
- V10-M1, M2 (sampled), M3, M4, M5, M7, M9.
- V8-03, V8-07, V8-08 (frames), V8-09 (frames).
- E6R-01, E6R-02 (exception recorded), E6R-08, E6R-11, E6R-12.
- RV-13, RV-14, RV-17, RV-23, RV-24.
- Shot 07 clip: C07-01, C07-03. Sequence review: E-01, E-02, P-05, P-07.
- V14-01.

**OPEN**
- E7: "Case 3: no spin left" over Venus and Mercury, as the contract prescribes. Low.
- E9: V15F-03, medium.
- E13: bus small and brief. Low.
- E21: several arrows, brake not named on the arrow. Low.
- E23: conclusion in small text, no Moon. Low.
- V10-M6, V10-M8: low.
- V9-01, V9-03, V9-04: low.
- V8-04: grain at shot 65. Low.
- V14-02: "→ east" about 4–6 px from the emblem, 1:07–1:15. Low.
- E6R-07: description matches V15; upload pack does not (V15F-07).
- RV-01: small marks in the shot 37 inset. Low.
- Shot 07 and sequence review, all low: C07-04 / P-04 (equator line over the arrow), C07-06 (clouds vanish at the 07–08 cut), P-03 (panel over the lower limb), P-06 ("former speed" against "old speed").

**REGRESSED:** none found.

**UNTESTED** (not re-inspected on this hash, or needs real-time viewing or sound)
- E11, E17, E18, E19, E22.
- V9-02, V9-05, V8-05.
- M-06 to M-13, N9-2, and the remaining P-, S- and N- items of the V10 review.
- E6R-03 to 06, 09, 10, 13 to 19.
- RV-02 to 12, 15, 16, 18 to 22, 25 to 34.
- C07-02, C07-05, C07-07; sequence review P-01, P-02, P-08 (E-03 repeats these).

## Scorecard

| Dimension | Weight | Score | Why |
|---|---|---|---|
| Source accuracy | 25 | 22 | V15F-03; factual verification still on hold |
| Visual fidelity | 20 | 16 | stills clean; small credits; open lows |
| Motion and continuity | 20 | 0 | judged by nobody at speed (INSUFFICIENT EVIDENCE) |
| Storytelling and learning | 15 | 12 | V15F-03; long holds; open lows |
| Voice, music, captions | 10 | 0 | captions measured, but sound not heard (INSUFFICIENT EVIDENCE) |
| Platform composition | 10 | 7 | V15F-02, V15F-04, V15F-05: below the 80 % floor |
| **Total** | 100 | **57** | |

Rows that only real-time viewing or listening can judge are treated as INSUFFICIENT EVIDENCE: they are not passed and their dimensions score nothing, as brief sections 3 and 4 require.

The verdict does not rest on that. There is an open high finding, and with full marks for both unjudged dimensions the total would be 87, still under 90.

For the integration owner: under contract v9 no person watches, so with this brief's scoring rule no reviewer without real-time sight and hearing can reach 90. The brief and the contract need reconciling.

## Verdict

**NOT READY.** 1 high (V15F-01), 3 medium (V15F-02 to 04), 3 new low (V15F-05 to 07), plus the carried open lows. This review grants no acceptance, waives no row and is not a rights clearance or permission to publish.
