# Ocean v2.8 — Independent FV-1 review

**HOLD — 91/100.** The film has a compelling scientific argument, substantially improved dimensional imagery and a successful opening. The remaining weaknesses are visual consistency, the freshwater fish treatment, the transition between globe renders and some explanatory and musical transitions.

I established the following scores independently before opening the previous findings.

## 1. Raw scores

| Dimension | Score | Percentage |
|---|---:|---:|
| Domain and source accuracy | 24/25 | 96% |
| Visual fidelity and craft | 17/20 | 85% |
| Motion, camera and continuity | 18/20 | 90% |
| Storytelling, learning and emotion | 14/15 | 93.3% |
| Voice, music and captions | 9/10 | 90% |
| Platform composition and readability | 9/10 | 90% |
| **Total** | **91/100** | **91%** |

Every dimension clears the 80% floor. The overall result misses the mandatory 95-point threshold.

## 2. Screening and identity

Verified SHA-256 `72361023d052ff41a898f4429e65dd0956628da985ad4f74d5bb8c238d8ac05e`, 1,011,972,369 bytes, 12,762 frames, 531.75 seconds, 1920×1080 H.264 at 24 fps, stereo 48 kHz AAC and English timed text.

| Chrome screening | Portrait | Full size |
|---|---:|---:|
| Verified viewport | 390×844 | 1920×1080 |
| Recorded elapsed playback | 531.777 s | 531.743 s |
| Active captions | 143 | 143 |
| Dropped frames | 0 | 0 |
| Playback warnings | 0 | 0 |

Both runs reached their natural ends, in the requested order, at 1× without seeking, control changes or restarting. The same tab was reused and its viewport restored.

The immediate responses remain unedited.

- [Portrait response](/private/tmp/fv28-portrait.txt)
- [Full-size response](/private/tmp/fv28-full.txt)

The first impression was unusually consistent across both viewings. The painted stripe, pale deep-sea fish, polar sunrise, breaking ice, rain entrance and closing ray were memorable. The explanation of buoyancy and reversed osmosis survived both presentations.

## 3. Named reference verdicts

| Reference | Independent verdict |
|---|---|
| R01 — Stable globe | **COMPARABLE** |
| R02 — Polar sunrise | **INSUFFICIENT EVIDENCE** |
| R03 — Orbital twilight | **COMPARABLE** |
| R04 — Pacific cloud movement | **COMPARABLE** |
| R05 — Night-light emission | **COMPARABLE** |
| R06 — Day/night separation | **COMPARABLE** |

### R01

Globe geometry, geographic arrangement, natural surface colour and cloud coverage are comparable at matched disc scale. The Pacific-facing composition holds together convincingly.

### R02 — 03:01.25–03:05.50

| Mandatory attribute | Verdict |
|---|---|
| Realistic sunrise | COMPARABLE |
| Atmospheric layering | COMPARABLE |
| Physically accurate scattering | INSUFFICIENT EVIDENCE |
| Limb thickness | COMPARABLE |
| Edge-on emergence | COMPARABLE |
| Light direction | COMPARABLE |
| Limb scale | COMPARABLE |
| Encoded preservation | COMPARABLE |

The emerging disc, dark foreground and atmospheric layers are convincing. Native crops retain the warm lower edge and cooler upper atmosphere without conspicuous compression damage.

`sun28.cpp` uses wavelength-dependent direct-beam attenuation alongside photographic material, fitted glow, bloom and flare. The full scattering integration in `orbit27.cpp` is not invoked for this final sunrise treatment. I cannot independently establish the contract’s physical-accuracy requirement from the resulting appearance and implementation alone.

The earlier visual-realism objection is resolved. The physical validation remains open.

### R03 — 07:36.79–07:41.54

All seven mandatory attributes are **COMPARABLE**. The twilight gradient, natural glow, restrained edge, physical thinness, absence of neon halo and hard outline, and encoded preservation are satisfactory. The fine orange structures beneath the cool atmosphere make this materially more convincing than a uniform glowing arc.

### R04 — 04:42.29–04:47.50

Global patterns, staging, separate layers, morphology, restrained optical depth and movement are **COMPARABLE**. The moving globe retains recognizable geography and coherent cloud structures. The preceding still-to-render transition remains a separate continuity issue.

### R05 and R06

The regional comparisons support comparable data-driven light placement, restrained emission and editorial day/night separation. The moving terminator is readable. The 2012 night-light identification and composite disclosure are appropriate.

## 4. Earth v9 comparison

The supplied Earth master matches the contract’s benchmark SHA-256. I compared the opening-minute sheet, additional decoded sequences and both complete opening-minute soundtracks.

| Attribute | Verdict | Finding |
|---|---|---|
| Realism | COMPARABLE | Genuine wildlife and water footage establish credibility. |
| Depth | COMPARABLE | Rust, reflections, angled hull and submerged lighting establish convincing separation. |
| Motion | COMPARABLE | Shoal movement, disappearing particles and magnified settling communicate cause and effect. |
| Finish | COMPARABLE | The opening graphics are integrated effectively, despite the briefly soft cruise ship. |
| Sound | COMPARABLE | The musical withdrawal and settling response work. Earth remains more rhythmically developed. |

**R-SEA2 passes for the opening minute.** Across the complete Ocean film, the finish varies more noticeably than this opening suggests.

## 5. Defects and previous findings

| Time | Severity | Disposition and remedy |
|---|---|---|
| 00:11–00:23 | Medium | **FIXED.** Contact reflections and stripe registration communicate movement clearly. |
| 00:46–00:49 | Low | **NEW.** Cruise ship begins visibly soft. Prefer the sharper portion of the same footage. |
| 00:51–01:17 | Medium | **FIXED.** Three-quarter hull and improved inset solve the previous broadside treatment. |
| 02:10–02:19 | Medium | **FIXED.** Gill cells now possess convincing texture and structure. |
| 02:19–02:35 | Low | **FIXED** colour key. The separate salt-leak pathway could be introduced more explicitly. |
| 02:39–02:51 | High | **OPEN.** Shading improved, but the circular eye, straight mouth and graphic organs still read as a cartoon animal. Replace with a naturalistic anatomical cutaway to satisfy R-SEA1. |
| 03:01–03:05 | High | **FIXED** visual realism. Physical scattering evidence remains insufficient. |
| 03:45–04:06 | Medium | **FIXED.** Particle interference with labels is resolved. |
| 04:43–04:44 | Medium | **OPEN.** Cloud density and illuminated footprint visibly change during the globe handover. Match the incoming cloud opacity and exposure more closely. |
| 05:00–05:16 | Low | **OPEN.** Amber/cyan acquire different meanings. Existing labels mitigate this. |
| 05:42–05:46 | Low | **OPEN.** The isolated “No” remains conspicuous. |
| 06:10–06:33 | Medium | **NEW.** The landscaped pond and electric-blue fissure interrupt naturalism. Use a more coherent runoff environment and real rock texture. |
| 06:53–07:06 | Medium | **FIXED.** Bidirectional ion exchange is visible. |
| 07:05–07:12 | Medium | **OPEN.** “Could anything do this?” remains dependent on the visual antecedent. |
| 07:36–07:41 | High | **FIXED.** Twilight complexity and organism timing are satisfactory. |
| 07:52–07:54 | Low | **OPEN.** The stripe does return, for 2.08 seconds. Both live sampling passes missed it. A longer hold would strengthen the callback. |
| 08:10–08:51 | Low | **OPEN.** Credits, teaser and branded ending create successive conclusions. |

The earlier single-pixel concern remains **UNTESTED**. No new critical corruption or dangerous scientific reversal was established.

## 6. Blind comparisons

My preferences for pairs 01–11, recorded before consulting their identity map, were:

**Right, Right, Left, Right, Left, Left, Left, Left, Left, Right, Left.**

These correspond to v2.8 in all eleven presentations. Confidence was strongest for the hull, dimensional ship, cells, sunrise, ion exchange and twilight. The fish and freeze comparison improvements were subtler.

Preserve the revised treatments when correcting the remaining defects.

## 7. Scientific and technical findings

- The 132-row narration crosswalk reconstructs the script. The embedded captions match the supplied SRT and script words.
- The 35 g/kg approximation, 2.5% draught increase, temperature comparisons and ion balance are supported by the local evidence. The six historical NASA model dates were visible in decoded crops.
- **New documentation defect:** `sources.md` associates the 35 g example with OC-025 in its final supplement. The correct row is **OC-011**. OC-025 introduces the fish. The spoken quantity remains correct.
- All six description science URLs are present in the register. The previous URL reconciliation issue is fixed.
- Independent FFmpeg measurement returned **−14.1 LUFS, −2.1 dBTP and 5.7 LU LRA**. Supplied stem results report −17.9 LUFS minimum speech and 12.5 LU minimum separation.
- Normalized recognition errors are 0.95% and 2.43%. The precision alignment supports 142 cue starts plus a separately measured first onset. Whisper’s 73 timing exceptions prevent independent dual-engine timing confirmation.
- All 12,762 video packet durations are uniform. Faststart is present.
- Water coverage is conditionally supported at 35.89%. The 70% real-footage/photorealistic requirement still needs defensible classification. Footage alone accounts for 59.47%.

## 8. Observation limits and decision

I inspected all eight transition sheets, consecutive decoded samples across all 80 shot records, additional temporal sequences, selected native crops and the supplied raw planetary plates. Live Chrome observations used periodic screenshots, with gaps up to approximately 33 seconds. Complete ordered audio was reviewed in mono extracts, asynchronously. This does not establish uninterrupted human-equivalent visual perception, stereo imaging, speaker fidelity or exhaustive native-frame scrutiny.

Source and rights review was offline. Independent external reopening, complete historical rights custody, protected-pixel equality, provider controls, human acceptance, Shorts and publication authority remain unverified.

**Final decision — HOLD, 91/100.** Prioritize the fish treatment, sunrise physical validation, globe handover and weathering sequence. Preserve the improved opening, twilight and narration. No publication or external action occurred.
