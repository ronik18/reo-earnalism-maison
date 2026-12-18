# Round 13: R-ref-R03 judged on NASA photographs proposed for shot 24

**Reviewer.** Independent visual reviewer (sub-agent). I did not make or prepare these stills, and I decide nothing about
rights or adoption.

**Method.** Attribute mode, as in rounds 10 to 12. The measures are the ones I applied to PL-8: brightness extrema per
column on the scale-free layering measure, along-limb fall, exact-black share, clipped share, banding, and the outline
test. I re-ran them on reference R03 first as a check. R03 came out at 2 to 5 extrema per column, steepest rise 2.1 to
3.0 per H, along-limb fall 1.61, and 3.1 % clipped, which reproduces round 10.

**What I looked at.** Every still at full frame, native-pixel 4x crops, gain views, and the two drift clips frame by
frame. Written 2026-12-18 (UTC).

**Scope.** This review judges stills and proxies. It accepts no shot and no film.

## 1. Verdicts

| Candidate / framing | twilight gradients | natural glow | restrained limb, no outlines | physically thin limb | no neon halo | Overall |
|---|---|---|---|---|---|---|
| B window 5120, ungraded | COMPARABLE | COMPARABLE | COMPARABLE | COMPARABLE | COMPARABLE | **COMPARABLE** |
| B window 5120, matched | COMPARABLE (paler) | COMPARABLE | COMPARABLE | COMPARABLE | COMPARABLE | COMPARABLE, worse than ungraded |
| B native 3840, ungraded or matched | COMPARABLE | COMPARABLE | COMPARABLE | COMPARABLE (2.1x the plan's scale) | COMPARABLE | COMPARABLE on the still attributes; 4K defect B-M2 |
| B window 2560 (1.5x upscale at 4K) | COMPARABLE | COMPARABLE | COMPARABLE | BELOW at the film's framing (3.2x the plan's scale; the band fills 23 % of the frame) | COMPARABLE | **BELOW** |
| A whole frame | BELOW | BELOW | BELOW | BELOW | COMPARABLE | **BELOW** |

**Best framing: B, window 5120 px, ungraded.**

Under the contract checker this does **not** count yet. The checker reports
`framing differs from the contract's framing for this requirement` (exit 1). Contract v3's R03 row names plate PL-8 from
400 km above 5 N 40 E with the plan's lens. A photograph is a different picture, taken from a different place and with a
different lens. The record states the true framing. Root must amend the row's framing, and if that counts as a design
change, take it to the owner, before this verdict can count. Until then the row stays as it stands.

Evidence for B, window 5120 (1920 and 3840; the numbers are the same at both sizes):

- **Gradients.** The full sequence is present: black, red, orange, gold, a white core at the glow, pale blue, navy, black.
  - Brightness extrema per column: 2, 5, 8, 3, 5, 5, 2, 3 (R03: 2 to 5).
  - Along-limb fall: 1.85:1 (R03 1.61; PL-8 1.09).
  - The warm half carries several lit cloud and aerosol layers, with cloud silhouettes, more structure than R03 has.
  - The cool band is pale. Median blue saturation is 0.31 against 0.92, and saturated blue is 15 % of the band against
    46 %. This is a real shortfall (B-M1). It does not make the attribute BELOW, because every stage is there and smooth.
- **Glow.** Smooth and monotonic, with no added bloom. 0.93 % of the frame is clipped, against 3.1 % in R03.
- **Limb.** There is no outline:
  - The native-pixel profile across the top of the band rises monotonically, with no sharpening undershoot ring.
  - Steepest rise above the peak: 1.3 to 2.1 per H (R03 2.1 to 3.0).
  - No neon rim.
- **Thin limb.** This is the real air from about 415 km. The bright band is about 29 km deep. The scale is 4.3 px per km at
  1920, which is 1.6x the plan's lens (2.69 px per km). The plan's lens would be roughly the whole 8256 px frame.

Evidence for A (iss068e051172): it is not a twilight limb.

- It is a 300 mm view inside a sunlit dawn sky. The atmosphere fills 84 % of the frame and there is no black space above it.
- Gradients: 0 to 2 extrema per column (0 to 1.4 per 10 H), below R03 on the same measure that failed PL-8.
- Glow: 15.7 % of the frame is clipped, 5x the reference, and the blown area shows JPEG block contours.
- Limb: the blown glare region is not restrained.
- Thin limb: 6.9 px per km at 1920, 2.5x the plan's lens, and a crop cannot widen the view.

### Where I agree and differ with the 17 December review

| Their finding | My view, and why |
|---|---|
| Gradient narrowly passes | Agree. |
| Cool band is pale | Agree. My numbers match theirs: blue saturation about 0.3 against 0.9. |
| Wide framing failed the dark-layer target | Their target was a matched-frame-height pixel measure. On the scale-free measure the 5120 window keeps 2 to 8 extrema per column, so I do not carry that failure over. |
| "Restrained thin limb" is BELOW, from the share of pale and white pixels | I differ. Under the owner's attribute wording I count the pale band as a colour shortfall of the gradient. "Restrained, without artificial outlines" asks about glare, outline and halo, and there B is better than R03: a third of its clipping, and no outline. |

Nothing in their evidence is wrong. The difference is in which attribute that evidence belongs to.

## 2. Defects

| Id | Grade | Candidate | Size | Defect and evidence |
|---|---|---|---|---|
| A-H1 | High | A | both | 15.7 % clipped (any channel at 250 or above), 1.15 % all channels. The glare is blown with no detail, and JPEG block contours show inside it at 4x. |
| A-H2 | High | A | — | Wrong subject for the shot: a sunrise inside the sunlit sky (NASA's own caption says sunrise), not a limb after sunset. See section 4. |
| B-M1 | Medium | B | both | Pale cool band: median blue saturation 0.31 against the reference's 0.92. The matched variant makes it worse (0.26). |
| B-M2 | Medium | B native 3840 | 3840 | JPEG 8x8 lattice in the dark areas at 1:1: block ratio 2.94 (1.0 means none). Visible under 12x gain, and it would show if a grade lifts the blacks. The 5120 window dilutes it to 1.22. |
| B-M3 | Medium | B window 2560 | 3840 | Needs a 1.5x upscale, which is soft at 4K. It is also the framing that fails the thin-limb scale. |
| B-M4 | Medium (proxy) | B clip | 1080 | In the 1.2 Mbit/s proxy, H.264 macroblock churn and fine line crawl in the band. Second-difference shimmer is 1.38 code values in the band and 0.09 in space. The diff image shows codec blocks, not the photograph's grain. Re-check on a full-rate encode. |
| B-L1 | Low | B | 3840 | Grain in the band is visible at native 4x and mild at 0.75 scale. In the dark ground: noise SD 0.33, with a JPEG block lattice only under gain. |
| B-L2 | Low | B | both | Softness at native pixels: the band layers are smooth rather than crisp. At 0.75 scale it reads as natural. |
| B-L3 | Low | B | — | One reddish point in the upper sky at native pixels, a star or a hot pixel. Not visible at 1x; check it on the 3840 master. |
| B-L4 | Low | B | — | The source metadata mentions in-camera HDR and bracketing, and the file was saved by Photoshop. The tonal processing is the source's, not ours. Record it, no action. |
| — | Not found | B | — | Banding (smooth runs, no steps seen), lens ghosts, flare, dust. |
| A-M1 | Medium (proxy) | A clip | 1080 | Shimmer of 1.0 to 1.2 code values in the textured clouds and the sky gradient (proxy encode). |

## 3. The cut from shot 23 to shot 24

**B window 5120 sits well after the rendered sunrise.** The two shots share their structure: black space, a pale blue
band, warm low layers, a black ground. B's pale blue is close to PL-7's. The differences:

- B's band is 1.6x thicker per km, so the limb reads closer.
- The glow is left of centre where PL-7's Sun is right of centre.
- B has photographic grain where PL-7 is clean.
- Black levels are within 3 code values (PL-7 2,1,0 against B 0,0,0).

The cut reads as a change of camera and medium, which is right for a captioned photograph. It does not jar.

**A jars.** It cuts to a daylit cloudscape that fills the frame, with a blown white glare and no space above it.

**Matched or ungraded.** The matched variant is worse. Its white-balance gain (R ×1.20, B ×0.90) greys the blue further
(saturation 0.31 to 0.26) and raises clipping from 0.93 % to 1.07 %. Use B ungraded.

**Other global gains.** The only other lawful global operation that might help is a single exposure gain near 0.9 with no
white-balance change, to bring the band's peak level to PL-7's (band peak L 211 to 254 against B's 233 to 246). It cannot
restore the clipped core or add blue saturation, so it is optional. No other global gain helps.

## 4. Truthful representation

The mock caption reads "Photograph: NASA, International Space Station, 8 May 2024. Today's Earth." It is close, but not
enough when it is paired with narration about the Sun setting in the east on a stopped Earth. A viewer may take the
picture to be that stopped Earth.

**The pairing must:**
- say "real photograph";
- name NASA and the ISS (as source and credit, implying no endorsement);
- give the date;
- say it is today's turning Earth;
- stay on screen for the whole shot.

**The pairing must not:**
- let the narration point at the picture as the stopped Earth ("here", "this is");
- say the Sun in it sets in the east;
- call a sunrise a sunset.

Candidate A is a sunrise in NASA's own words, so it must not carry sunset narration in any wording. B is an orbital sunset,
which fits "sunset" but not "east" or "stopped".

Proposed caption (13 words): **"Real NASA photograph, ISS, 8 May 2024: a sunset on today's turning Earth."**

The narration should treat the photograph as a likeness, for example "it would look much like this", not as a depiction.
The film's description should also note that the still was cropped and resampled.

## 5. Not judged

- 4K in motion: the clips are 1080 proxies at low bitrate.
- The finished shot with its real overlays and grade.
- Phone and television screens.
- A person's eye in a viewing.
- The full 8256 px source outside the window, beyond the crops I made.
- Rights, clearance, region and commercial use.

## 6. Record

`record.json`: R-ref-R03, subject B window 5120 ungraded (1920 and 3840 files, with their sha256), framing stated as the
proposed redesign, overall COMPARABLE. The checker reports one problem: the framing differs from the contract's PL-8
framing. That is the true state, so I did not alter the record to pass the checker.
