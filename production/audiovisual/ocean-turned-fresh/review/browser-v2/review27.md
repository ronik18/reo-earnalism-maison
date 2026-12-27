# Ocean v2.7 — Independent FV-1 review

**HOLD — 84.5/100.** The scientific explanation is effective, and several important visual problems have been corrected. The atmospheric references, consistency of visual finish and Earth v9 benchmark remain below the required standard.

Both uninterrupted screenings are complete. The Chrome viewport has been restored.

## 1. Independent raw scores

I fixed these scores before opening `review26.md`.

| Dimension | Raw score | Percentage |
|---|---:|---:|
| Domain and source accuracy | 23.5/25 | 94% |
| Visual fidelity and craft | 15/20 | **75%** |
| Motion and continuity | 16.5/20 | 82.5% |
| Storytelling, learning and emotion | 13/15 | 86.7% |
| Voice, music and captions | 8.5/10 | 85% |
| Platform composition and readability | 8/10 | 80% |
| **Total** | **84.5/100** | **HOLD** |

The contractual threshold is 95 before rounding, with every dimension at least 80%. Visual fidelity misses the individual floor.

## 2. Screening and identity

The master matches the identity card exactly.

`8c9ce4151096cd04986adbaeddf07e92360b032fc0783f1889cbc053a120e6b6`

| Check | Portrait | Full size |
|---|---:|---:|
| Verified outer viewport | 390 × 844 | 1920 × 1080 |
| Screening frame aligned to all four edges before start | Yes | Yes |
| Media duration | 531.75 s | 531.75 s |
| Recorded elapsed playback | 531.7513 s | 531.7532 s |
| Playback speed | 1× | 1× |
| Captions activated | 143/143 | 143/143 |
| Frames | 12,762 | 12,762 |
| Dropped frames | 0 | 0 |
| Playback warnings | 0 | 0 |
| Audio signal observations | 5,315 | 5,315 |
| Completion confirmed | Yes | Yes |

The same new Chrome tab was used in the requested order. Neither screening was sought, restarted or adjusted. The viewport was restored to 1344 × 867 after completion.

### Unedited immediate responses

- [Portrait response](/private/tmp/fv27-portrait.txt)
- [Full-size response](/private/tmp/fv27-full.txt)

Both were saved before opening the evidence packet.

One important distinction emerged during subsequent inspection. My immediate full-size response wanted the original stripe back. The decoded transition sequence confirms that **it does return at 07:52.417**, for 50 frames. The callback was easy to miss during sampled observation. I have preserved the original response unchanged.

## 3. Named reference verdicts

I inspected the six paired comparisons, regional crops, raw-versus-encoded plates, additional R04 plates, temporal samples from the master, orbital implementation and measurement evidence.

| Reference | Verdict | Principal finding |
|---|---|---|
| R01 — Stable globe | **COMPARABLE** | Credible geometry, geography, natural colour and cloud coverage |
| R02 — Polar sunrise | **BELOW** | Credible rising geometry, insufficient atmospheric realism |
| R03 — Orbital twilight | **BELOW** | Smooth but excessively uniform atmospheric treatment |
| R04 — Pacific cloud motion | **COMPARABLE** | Separate cloud layer and coherent movement established |
| R05 — Night-light emission | **COMPARABLE** | Data-based, recognizable, restrained regional emissions |
| R06 — Day/night separation | **COMPARABLE** | Stronger, clearly readable editorial separation |

**Four of six references meet the standard.**

### R01 — Stable globe

| Attribute | Verdict |
|---|---|
| Globe geometry | COMPARABLE |
| Geography | COMPARABLE |
| Natural surface colour | COMPARABLE |
| Cloud coverage | COMPARABLE |
| Globe stability | COMPARABLE |

The Pacific-facing globe is recognizable and appropriately oriented. Western North America, the Pacific basin and the principal cloud structures remain coherent.

The moving model's measured horizontal diameter is 997–998 pixels and vertical diameter 995–996 pixels. Those measurements are consistent with the projected oblate model once the illuminated rim is included.

The transition from the pinned plate to the moving globe has a visible change in footprint, brightness and cloud density around 04:43. The subsequent model is stable.

### R02 — First-winter sunrise

| Named attribute | Verdict |
|---|---|
| Realistic sunrise | BELOW |
| Atmospheric layering | BELOW |
| Physically accurate light scattering | INSUFFICIENT EVIDENCE |
| Limb thickness | COMPARABLE |
| Sunrise edge-on at limb | COMPARABLE |
| Light direction agrees with view | COMPARABLE |
| Limb scale agrees with view | COMPARABLE |
| Encoded sequence preserves plate and limb | COMPARABLE |

**Overall BELOW.**

At 03:01.25–03:05.50 the Sun emerges convincingly from behind the horizon. The weak point is the appearance of a near-perfect, sharply bounded solar disc against a very evenly distributed orange–violet–blue gradient.

The reference has stronger variation in intensity, luminous interaction between lower and upper atmospheric layers and more convincing optical complexity around the rising Sun.

The implementation contains genuine tangent-ray integration, extinction, molecular scattering, aerosol scattering and absorption. That is meaningful evidence of a physical approach. Its approximate single-scattering solution, artistic exposure and halo, and omitted refraction and multiple scattering leave quantitative physical accuracy unverified.

All 102 recorded limb frames have a minimum regional PSNR of 45.345 dB. The three inspected plate pairs retain the principal gradients and solar geometry. I found no conspicuous new compression defect in the sampled native comparisons. The realism shortfall is principally present in the raw treatment.

### R03 — Orbital twilight

| Named attribute | Verdict |
|---|---|
| Sophisticated twilight gradients | BELOW |
| Natural atmospheric glow | BELOW |
| Restrained, realistic limb without artificial outlines | BELOW |
| Physically thin limb | COMPARABLE |
| No neon halo | COMPARABLE |
| No hard outline | COMPARABLE |
| Final encode preserves gradients, glow and thin limb | COMPARABLE |

**Overall BELOW.**

The replacement twilight sequence at 07:36.792–07:41.542 fixes the timing problem and supplies genuine changing geometry. Its visual treatment still reads as a smoothly generated arc, with a remarkably uniform saturated lower band and limited visible atmospheric structure.

The reference contains differentiated layers, localized brightness variation and convincing fine structure. The replacement loses some of that photographic credibility.

The 114 recorded frames have a minimum regional PSNR of 45.789 dB. Raw and encoded samples agree closely. Encoding quality is adequate on the inspected evidence.

### R04 — Pacific cloud motion

| Named attribute | Verdict |
|---|---|
| Global cloud patterns | COMPARABLE |
| Planetary staging | COMPARABLE |
| Separate layers | COMPARABLE |
| Consistent cloud morphology | COMPARABLE |
| Restrained optical depth | COMPARABLE |
| Movement | COMPARABLE |

**Overall COMPARABLE.**

The additional `plate-37-14`, `plate-37-53` and `plate-37-106` comparisons substantively improve the evidence.

The moving view retains recognizable North Pacific cloud forms while the coastline advances toward the centre. Cloud patterns move relative to the surface. The separate shell, latitude-dependent displacement and displaced shadow lookup in `orbit27.cpp` support what is visible.

The encoded frames preserve the broad morphology and fine cloud pattern, with modest softening. I did not identify a clear cloud teleportation or geographical discontinuity in the moving portion.

This establishes convincing illustrative movement. It does not establish observed meteorological evolution.

### R05 — Night lights

| Attribute | Verdict |
|---|---|
| Data-based placement | COMPARABLE |
| Restrained brightness | COMPARABLE |
| Composite clearly distinguished from real-time imagery | COMPARABLE |

European population centres, Britain, Iberia and the Mediterranean coastline are recognizable in the regional comparison. The warm treatment is stronger than the reference's monochromatic presentation but remains sufficiently restrained. The 2012 data label is explicit.

### R06 — Day and night

| Attribute | Verdict |
|---|---|
| Editorial separation of day and night | COMPARABLE |
| Constructed composite clearly identified | COMPARABLE |

The moving boundary now produces a pronounced, readable distinction between the illuminated Atlantic and night-time Europe and Africa. The geography remains continuous across the sweep.

The regional comparisons support this verdict despite their different projections and solar phases.

## 4. Earth v9 comparison

The supplied Earth master matches the contract digest.

`862b06e0cc60e1bb45c0723c829b92d1fd618f1ab70469b47b79dd07287fcd8e`

I compared the paired opening-minute sheet, additional decoded Earth sequences and the complete first minute of Earth audio against Ocean.

| Attribute | Verdict | Assessment |
|---|---|---|
| Realism | COMPARABLE | Ocean's shoal, fish, surface water, submerged material and ice footage establish convincing physical environments. |
| Depth | BELOW | Earth integrates geometry and lighting into a more consistently dimensional presentation. Several Ocean explanatory objects remain visibly diagrammatic. |
| Motion | BELOW | Ocean contains substantial real movement. Earth more consistently uses movement itself to explain the mechanism. |
| Finish | BELOW | Ocean varies considerably between polished photography, luminous membrane imagery, simplified cell graphics, the ship diagram and the orbital treatments. |
| Sound | BELOW | Earth has stronger rhythmic development, harmonic variation and deliberate changes of dramatic register. Ocean's rain entrance is particularly successful, but other environments remain acoustically similar. |

**Earth benchmark requirement remains open.** This was a focused benchmark comparison, without a complete additional Earth screening.

## 5. Specific findings and severity

| Time | Severity | Finding and smallest useful remedy |
|---|---|---|
| 00:11–00:23 | Medium | The hull's water contact is unnaturally sharp. Rework contact reflections and edge interaction while retaining the painted-line explanation. |
| 00:51–01:17 | Medium | The broadside ship reads as a cutout. The enlarged displacement inset exposes stepped edges. Improve the native rendering and inset sampling. |
| 01:44–02:35 | Medium | Reducing the colour key improves space, but its absence during the later reversal weakens immediate decoding. Briefly restore the water/salt key at the reversal. |
| 02:10–02:19 | Medium | The pink gill cells resemble a separate cartoon treatment. Match the membrane's lighting and material quality. |
| 02:39–02:51 | Medium | The new fish is substantially better than the former icon. Its simplified organ treatment and surface still feel illustrative. Retain the anatomy and improve shading. |
| 03:01–03:05 | **High** | R02 atmospheric realism and layering remain below reference. Improve the raw atmospheric treatment and reassess the same framing. |
| 03:45–04:06 | **Medium** | Moving bubbles intermittently obscure actual letters in the liquid labels. Composite the text and opaque backing above all particles. |
| 04:43–04:44 | Medium | The pinned-to-moving globe transition visibly changes cloud density and illuminated footprint. Match the incoming render more closely to the pinned view. |
| 05:00–05:16 | Low | Amber and cyan switch from salt/water to warm/cold. Existing flow labels help. A short explicit colour transition would reduce mental reassignment. |
| 05:42–05:46 | Low | The emphatic isolated answer remains conspicuous, although the returning surf helps. |
| 06:25 | Low | Bright foliage and reflections compete with the two-line caption. Increase caption backing opacity locally. |
| 06:53–07:06 | Medium | The seabed illustration shows acquisition of ions more clearly than their removal. Briefly show one outgoing and one retained constituent. |
| 07:05–07:12 | Medium | “Could anything do this?” has a weak spoken antecedent after magnesium and sulphate. The on-screen question supplies essential context. |
| 07:36–07:41 | **High** | R03 twilight loses the reference's atmospheric complexity. Retain the corrected timing and moving geometry, improve the optical finish. |
| 07:52–07:54 | Low | The original stripe returns for only 2.08 seconds. A slightly longer hold would strengthen the central callback. |
| 08:10–08:51 | Low | Credits, Moon teaser, surf and separate branded musical ending still feel like successive conclusions. Unify their acoustic transition. |

### Confirmed new compositing defect

The bubble overlap merits a specific correction. At 04:04 the full-size live screenshot visibly shows particles crossing both liquid labels.

An additional decoded-frame test of the right-hand label found substantial recurring darkening of normally white glyph pixels, including around 03:50.29 and 04:01.96. The lettering remains understandable, but this is an avoidable layer-order defect.

No critical corruption, dangerous scientific reversal or missing media was established.

## 6. Blind regression comparisons

My visual preferences before opening `evidence/blind27.json` were:

**R · L · L · R · R · R · R · L · R · R · L · R**

| Pair | Preferred | Reason |
|---|---|---|
| 01 | Earlier | Persistent water/salt key improves independent interpretation |
| 02 | v2.7 | More dimensional freshwater fish |
| 03 | v2.7 | More convincing emergence and earlier Greenland context |
| 04 | v2.7 | Clearer dimensional freezing comparison |
| 05 | v2.7 | Improved ice structure and brine drainage |
| 06 | v2.7 | More convincing moving Pacific globe |
| 07 | v2.7 | Stronger day/night distinction |
| 08 | v2.7 | Earlier explanation of deep circulation |
| 09 | v2.7 | Camera-light context and clearer seabed subject |
| 10 | v2.7 | Better integration of ions with the fissure |
| 11 | v2.7 | Organism remains through its narration and twilight moves |
| 12 | v2.7 | Cleaner, more relevant score credit |

**Eleven of twelve preferences favour v2.7.**

The unlabeled presentations were inspected before their key. Familiarity from the two mandatory screenings meant some current shots remained recognizable.

## 7. Previous findings disposition

I opened the previous FV-1 assessment after independent scoring.

| Previous finding | Current disposition | Reason |
|---|---|---|
| Hull materials and reflections | OPEN | Hard edge and schematic broadside remain |
| Membrane crowding | FIXED in layout | Reduced secondary text, with a new key-persistence concern |
| Flat freshwater fish | FIXED | Replaced with a larger dimensional anatomical illustration |
| Polar winter establishment | FIXED in context | Earlier Greenland cut and explicit winter label |
| Repetitive rectangular ice models | FIXED | Dimensional tanks and irregular ice replace the earlier panels |
| Globe motion and day/night separation | **FIXED** | R04 and R06 now comparable |
| Deep-return illustration arrives late | FIXED | Loop begins at 04:59.50 |
| Bright seabed during darkness explanation | FIXED | Explicit camera-light context and improved contrast |
| Fissure particle integration | FIXED | Decoded samples show ions following the advancing water |
| Ambiguous spoken question | OPEN | Still dependent on the visual question |
| ISS photograph interrupts organism | **FIXED** | Organism retained through frame 10962, twilight follows the cue |
| Twilight reference fidelity | **REGRESSED** | Replacement improves motion and timing but loses photographic atmospheric structure |
| Successive endings | OPEN | Structural issue persists |
| Previous one-pixel remnant | UNTESTED | No conspicuous defect in samples, exhaustive retained-pixel comparison unavailable |
| Camouflaged fish and kidney explanation | FIXED | Explicit cell model and correctly sequenced anatomical labels |
| Isolated ambience around the answer | OPEN | Improved, still noticeable |
| Seabed subtitle competition | FIXED | Inset leaves the caption area usable |
| Agency non-endorsement | FIXED | Explicit statement retained |
| Scientific register and dates | FIXED at documentary level | Current register includes both historical model date ranges |
| Displacement visibility | FIXED | 5× inset retained |
| Premature salt-out annotation | FIXED | Directional annotation follows the initial cell presentation |
| Distracting surf at 03:10 | FIXED | Calmer underlying treatment |
| Excessive density labels | FIXED | Equal-mass comparison is understandable |
| Waterfall scale | FIXED | Small stream retained |
| Closing fish and brine timing | FIXED | Sequence remains aligned |
| Portrait resize and dropped-frame exceptions | FIXED | Both current runs report zero warnings and zero dropped frames |

The numerical difference from the earlier 83/100 assessment should not be interpreted as an objectively measured 1.5-point improvement. Independent reviewers can weight visual evidence differently.

## 8. Scientific and technical evidence

### Scientific review

I independently reconstructed the frozen script from the current `sources.md` narration crosswalk.

- 132 unique rows.
- 52 sourced claims, 28 principles and six derived claims.
- 23 premises and 23 narrative cues.
- Exact normalized wording agreement between the register, frozen script, SRT and embedded subtitle text.

The following calculations agree.

| Quantity | Verified result |
|---|---:|
| Salts per kilogram of representative seawater | 35 g |
| Vertical-sided draught | 10.25 m |
| Increase in draught | 25 cm |
| Relative increase | 2.5% |
| Representative salt inventory | 4.662 × 10¹⁹ kg |
| Conservative ordinary-runoff comparison | 9.438 × 10⁻⁸ |

I also decoded the historical current-model counter regions. The first excerpt shows July, August and September 2005. The second shows March, April and May 2005. The current register accounts for these labels and explains the source export's historical reset.

I found no new unsupported central scientific assertion in the supplied evidence. The conditional treatment of fish physiology, sheltered-bay cooling, circulation and ordinary runoff remains defensible.

One packaging issue remains. Four science URLs in the description are absent as literal URLs from the current `sources.md`. Some appear through incorporated earlier research, and the historical science record specifically reports difficulty accessing the NOAA JetStream page. Resolve their exact opened-source bindings for R-F3.

### Technical checks

| Check | Result |
|---|---|
| File size | 1,002,307,130 bytes |
| Video | 1920 × 1080 progressive H.264 |
| Frame rate | 24 fps |
| Audio | Stereo AAC, 48 kHz |
| Duration | 531.75 seconds |
| Encoded frames | 12,762 |
| Frame packet durations | All 12,762 equal 1,000 ticks |
| Faststart | Confirmed |
| Delivery checksums | 13/13 matched |
| Conform and motion boundaries | 80/80 matched |
| Supplied transition pairs | All 79 inspected |
| Caption cues | 143 |
| Independently measured loudness | −14.1 LUFS |
| Independently measured true peak | −2.1 dBTP |
| Loudness range | 5.7 LU |

Supplied stem measurements report a minimum narration level of −17.9 LUFS and a minimum speech-to-bed margin of 12.5 LU. Both meet their stated thresholds, with narrow margins.

Normalized recognition errors are 0.69% for Whisper and 2.43% for Wav2Vec2. The latter's strict error rate is 4.25%. The supplied alignment evidence places 142 cue starts within 189 ms, with the first established through isolated-speech onset and correlation measurements.

### Water coverage

The additional water evidence reports **4,580 of 12,762 frames**, or **35.89%**, under both supplied counting methods.

The contractual minimum is 4,467 whole frames. The reported margin is just 113 frames.

This is a conditional measurement. The classification uses estimated regions and includes underwater views and water models. Excluding the 300 frames in shots 33 and 34 alone would reduce the reported result to 33.54%. That sensitivity is material.

I would retain the supplied measurement with its method disclosed and leave independent semantic coverage certification open.

## 9. Mandatory contract disposition

| Requirements | Assessment |
|---|---|
| R-CLASSES, A1–A7 | Supported by the local register, arithmetic, script reconstruction and science retests. Independent internet reopening untested. |
| B1 | Moving ellipsoid geometry supported. Pinned-to-moving transition and exhaustive geographical inspection remain qualified. |
| B2–B4 | Conditional models, quantities, osmosis reversal, ice and circulation are substantially supported. |
| B5–B6 | No generative shot identified in the supplied conform. |
| C1–C3 | Recognition and master measurements meet thresholds. Stem results rely on supplied evidence. |
| C4 | Technical terms and quantities intelligible in audition. Independent pronunciation-reference verification incomplete. |
| D1–D3 | Hook and duration supported. Motion evidence shows no extended exact duplicate run. |
| D4 | Conditional 35.89% result, with limited independent verification. |
| D5 | Improved temporal coherence. Complete native-frame inspection remains untested. |
| E1–E2, E6–E8 | Asset register, attribution and pinned-image record present. Full underlying commercial and geographical evidence unverified. |
| E3–E4 | Owner disclosure decision, worldwide clearance and release authority remain unestablished in this review. |
| E5 | No agency presented as endorsing the argument in inspected material. Explicit non-endorsement retained. |
| F1 | Caption wording verified. Supplied timing supported. Required Gemini validation unverified. |
| F2 | All three thumbnails depict film content. Title accurately presents the hypothetical question. Principal approval unverified. |
| F3 | Illustrative disclosure present. Exact opened-source bindings need reconciliation. |
| F4 | PASS |
| G1–G2 | Independent comparison complete with declared limitations. Immutable attempt and spending history untested. |
| O1–O2 | OPEN. Particle overlap, brief historical labels and visual consistency require attention. |
| O3–O5 | Master timing supported. Historical animatic, original narration controls and complete emblem verification remain incomplete. |
| O6 | **FAIL** on total score, visual floor and reference requirements. |
| O7 | Three thumbnails and chapters present. Complete Shorts, covers, quiz and destination package unverified. |
| O8–O10 | Several corrections established. Full historical pre-render acceptance and rights controls unverified. |
| SEA1 | OPEN. Real footage represents 59.47% of runtime. The conform's 3D classification alone cannot establish the required photorealistic share. |
| SEA2 | **FAIL** on Earth depth, motion, finish and sound comparison. |
| SEA3 | Loudness supported. Acoustic development and full provenance checks remain qualified. |
| SEA4 | Full pre-edit rights evidence and worldwide eligibility unverified. |
| C1–C7 and owner gates | No release certification or inferred approval. |

## 10. Recommended correction priority

1. **Correct the two orbital atmospheric treatments.** Preserve their improved movement, timing and geographic context. Address the visibly uniform bands and limited optical complexity.
2. **Fix the confirmed particle-over-text defect.** Retain the dimensional water and ice improvements.
3. **Improve the ship and biological models.** Concentrate on water contact, enlarged line quality and consistent dimensional shading.
4. **Strengthen sound progression.** Preserve the narration and rain entrance. Give the underwater, polar and circulation sections more distinct acoustic identities.
5. **Reconcile source bindings and water classification.** Retain the current scientific corrections and historical date evidence.

## Observation limits

Both Chrome screenings ran in real time with sound enabled and English captions. I observed regular live screenshots throughout both timelines and heard the full master audio in chronological in-memory FFmpeg batches during each run. The portrait extracts were mono and the full-size extracts were two-channel. Audio extraction was separate from screenshot capture.

The evidence pass added all supplied cut sheets, twelve unlabeled comparisons, the named reference pairs, regional crops, native raw/encoded plates, selected decoded temporal sequences and the Earth benchmark comparison.

This does not establish continuous human-equivalent visual perception, every-frame native scrutiny, exact simultaneous audiovisual synchronization, physical-speaker fidelity, independently reopened external sources or the missing owner and provider approvals.

**Final independent verdict — HOLD, 84.5/100.** Preserve the successful corrections. R02, R03, visual craft and the Earth benchmark remain the principal quality barriers.

Only the two requested immediate-response files were created. No production edits, external research, messages, uploads, paid calls or publication were performed.
