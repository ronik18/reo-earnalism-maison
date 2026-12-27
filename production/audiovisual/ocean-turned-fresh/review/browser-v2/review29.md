# Ocean v2.9 — Independent FV-1 review

**HOLD — 90/100.** The science, narrative and planetary imagery are convincing. The principal remaining defect is an apparent freeze in the freshwater fish sequence. Visual consistency and several explanatory transitions also fall short of the required standard.

## 1. Independent raw scores

Scores established before consulting the previous findings.

| Dimension | Score | Percentage |
|---|---:|---:|
| Domain and source accuracy | 24/25 | 96% |
| Visual fidelity and craft | 17/20 | 85% |
| Motion, camera and continuity | 17/20 | 85% |
| Storytelling, learning and emotion | 14/15 | 93.3% |
| Voice, music and captions | 9/10 | 90% |
| Platform composition and readability | 9/10 | 90% |
| **Total** | **90/100** | |

Every dimension clears the 80% floor. The overall score misses the mandatory 95-point threshold.

## 2. Identity and screenings

Verified SHA-256 `90e4a43e67b72256ad14d5052cba042fd31468aaa9a9189a1df834eb08442845`, 918,917,352 bytes, 531.75 seconds, 12,762 frames, 1920×1080 progressive H.264 at 24 fps, stereo 48 kHz AAC and English timed text.

| Chrome screening | Portrait | Full size |
|---|---:|---:|
| Verified outer viewport | 390×844 | 1920×1080 |
| Recorded elapsed playback | 531.749 s | 531.753 s |
| Captions observed | 143 | 143 |
| Dropped frames | 0 | 0 |
| Playback warnings | 0 | 0 |

Both screenings reached their natural ends in the requested order, at 1×, without seeking, restarting or changing controls. The same tab was reused and its viewport restored.

The immediate responses remain unedited.

- [Portrait response](/private/tmp/fv29-portrait.txt)
- [Full-size response](/private/tmp/fv29-full.txt)

The painted stripe, reversed osmosis, brine pockets, orbital twilight and rain entrance were particularly memorable. The small amount of salt one morning’s rain could restore gives the ending emotional weight.

## 3. Named reference verdicts

| Reference | Verdict |
|---|---|
| R01 — Stable globe | **COMPARABLE** |
| R02 — Polar sunrise | **COMPARABLE** |
| R03 — Orbital twilight | **COMPARABLE** |
| R04 — Pacific cloud movement | **COMPARABLE**, with evidence limitation |
| R05 — Night-light emission | **COMPARABLE** |
| R06 — Day/night separation | **COMPARABLE** |

### R01 — Globe

Geometry, geographical arrangement, natural surface colour and cloud coverage are comparable at matched disc scale. The Pacific-facing composition remains stable. I found no apparent geographical reversal.

### R02 — 03:01.25–03:05.50

All eight named attributes are **COMPARABLE**.

The edge-on emergence, atmospheric layering, limb thickness, light direction, scale and realism are convincing. The disc is sharper and less diffuse than the benchmark.

The revised implementation integrates wavelength-dependent single scattering along atmospheric chords, including solar attenuation and Earth obstruction. The calculation contributes directly to the delivered image. This resolves the previous implementation concern within the stated clear-air model. Multiple scattering, refraction and absolute photographic radiometry remain outside its scope.

Across eight independently compared raw and decoded samples, mean absolute RGB differences in the limb band were 1.15–1.43 codes. No conspicuous new ringing, banding or blocking was visible.

### R03 — 07:36.79–07:41.54

All seven attributes are **COMPARABLE**. The layered gradient, natural glow, restrained edge and thin atmosphere survive encoding. No distracting neon halo or hard outline appeared. Three raw-versus-master comparisons returned mean absolute RGB differences of 0.93–1.16 codes.

### R04 — 04:42.29–04:47.50

Global patterns, staging, separate surface and cloud layers, morphology and restrained optical depth are comparable. The decoded Ocean sequence shows coherent movement and a substantially improved handover from the approved still.

The supplied benchmark sheet repeats a still. I could assess Ocean’s actual movement against the intended visual standard, but direct temporal equivalence to the original moving R04 benchmark remains **unverified**.

### R05 and R06

The regional pairs support comparable data-driven emission placement and restrained brightness. European coastal concentrations are convincing. The moving terminator provides clear editorial separation. The 2012 data identification and composite disclosure are appropriate.

## 4. Earth v9 comparison

The supplied Earth master matches the contract’s benchmark digest. I compared opening-minute temporal sequences and listened to both opening-minute soundtracks.

| Attribute | Verdict | Finding |
|---|---|---|
| Realism | COMPARABLE | Real shoal, wildlife and water establish credibility. |
| Depth | COMPARABLE | Reflections, rust and submerged shading provide volume. |
| Motion | COMPARABLE | Shoal movement, salt disappearance and settling communicate change. |
| Finish | COMPARABLE | The integrated demonstration works, although the enlarged detail remains schematic. |
| Sound | COMPARABLE | Ocean has stronger environmental presence. Earth has more rhythmic development. |

**R-SEA2 passes for the opening minute.** The complete Ocean film has less consistent visual finish.

## 5. Defects and regression findings

| Time | Severity | Disposition and smallest remedy |
|---|---|---|
| 00:11–00:23 | Medium | **FIXED.** Stripe registration and reflections communicate settling. |
| 00:46–00:49 | Low | **FIXED.** Revised cruise footage is acceptable. |
| 00:51–01:17 | Medium | **OPEN.** Improved ship geometry, but the flat enlargement and competing numerical information are difficult in portrait. Simplify the inset. |
| 02:10–02:35 | Low | **FIXED.** Gill structure, colour key and separate leakage pathway are readable. |
| 02:39–02:51 | High | **REGRESSED in motion.** Cartoon treatment resolved. The replacement trout appears frozen throughout shot 22. |
| 03:01–03:05 | High | **FIXED.** Sunrise realism and physical scattering implementation are satisfactory. |
| 03:10–03:21 | Low | **UNTESTED independently.** The previous single-pixel correction has a supplied verification result. |
| 03:28–03:46 | Low | **OPEN.** Several simultaneous labels and changing diagram styles divide attention. |
| 03:45–04:06 | Medium | **FIXED.** Particle and label interference is resolved. |
| 04:43–04:44 | Medium | **FIXED.** Globe exposure and cloud continuity are substantially improved. |
| 05:00–05:16 | Low | **FIXED.** Coral and lavender distinguish circulation from the earlier ion model. |
| 05:42–05:46 | Low | **FIXED.** The short negative answer is sufficiently supported by surf. |
| 06:10–06:33 | Medium | **PARTLY FIXED.** Natural imagery improves continuity. The promised crack and chemical process remain visually abstract. |
| 06:53–07:06 | Low | **OPEN.** Bidirectional exchange is clear, but the flat seabed inset weakens visual consistency. |
| 07:05–07:12 | Medium | **OPEN.** The written question helps. The spoken pronoun still requires visual context. |
| 07:36–07:41 | High | **FIXED.** Twilight treatment is convincing. |
| 07:52–07:54 | Low | **FIXED.** Longer stripe callback registered in portrait. |
| 08:10–08:51 | Low | **OPEN.** Credits, teaser and branded outro still feel like successive endings. |

### Priority defect — 02:47.00–02:51.75

Shot 22 contains 114 frames. The motion report gives a median successive difference of **0.0014**. Independent decoding of the interior picture found a first-to-last mean luminance difference of only **0.0085 codes**, with no sampled interior pixel changing by more than five codes between those endpoints.

The conform describes one additional held tick. That does not explain the observed 4.75-second near-static picture.

This remains below the six-second absolute inactivity limit, but visibly undermines documentary continuity while discussing active gill function. Replace this interval with genuinely moving footage from the cleared trout source and verify decoded motion.

## 6. Blind comparisons

My preferences before opening the identity map were:

**01 tie · 02 right · 03 left · 04 right · 05 tie · 06 left · 07 tie · 08 right · 09 left · 10 tie.**

The strongest preferences favour v2.9’s globe, circulation colours, natural runoff and photographic trout. The earlier question treatment provided a clearer antecedent. The trout’s motion defect emerged during temporal inspection.

## 7. Technical evidence and outstanding checks

- All 13 package checksums passed. Faststart and all 12,762 uniform video packet durations were verified.
- Script, embedded captions and SRT match under normalized text comparison. The 132-row crosswalk and corrected OC-011 attribution are present.
- The buoyancy arithmetic, 35 g/kg approximation, freezing comparisons, historical model dates and ordinary-runoff scale calculation are supported by the local evidence.
- Independent loudness measurement returned **−14.1 LUFS, −2.1 dBTP and 5.7 LU LRA**.
- Supplied normalized recognition results are 0.87% and 2.34%. Precise independent dual-engine timing remains unverified because Whisper retains 73 timing exceptions.
- The reported 70.67% realistic coverage is narrowly defensible before accounting for the trout hold. Excluding its 114 frames gives **69.78%**. Water coverage of 35.89% remains a supplied estimate requiring independent frame-level confirmation.
- All 236 manifest entries contain licence, credit and hash fields. Complete historical clearance, provider eligibility, protected-pixel equality, pronunciation references, GPU regression, human acceptance, Gemini controls, Shorts and release authority remain independently unverified.

Live vision used periodic screenshots, mostly reduced for full-size inspection. Complete ordered audio was heard through asynchronous mono extracts. Stereo imaging, speaker fidelity, continuous human-equivalent vision and exhaustive native-frame inspection were not established. Source and rights review remained offline.

**Final decision — HOLD, 90/100.** Prioritize the trout motion defect, then improve the displacement inset and weathering explanation. Preserve the revised planetary treatments, narration and opening sound.

No publication, external action or production modification occurred.
