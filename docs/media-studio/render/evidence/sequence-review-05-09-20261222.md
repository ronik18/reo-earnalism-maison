# Independent sequence review: Earth film, shots 05 to 09, with three candidates for shot 07

22 December 2026. The reviewer made none of these clips, their audio or their captions. Contract: `prove/contract-v5.json`, scene es03.

ACCEPT AS CLIP below means the picture attributes only. It accepts no sequence, master or film, and clears no rights.

## Verdicts

| Shot | File | sha256 | Verdict |
|---|---|---|---|
| 05 | composite-moving-mv2-shot05-r2/shot-05.mov | b018d7b6775c3f73cc7b59e1f4e98a28b87a548c12e8adffa0d9a0133a56a90b | ACCEPT AS CLIP (earlier acceptance stands) |
| 06 | diagram-clips-fix6/shot-06-finished.mp4 | fffd1c9ea7d1e42dbf806ba2d828f4d09228e303e8fb8625aa7b4bda4498b51a | ACCEPT AS CLIP (earlier acceptance stands) |
| 07 E+ | received-ws-e-shot07-20261222/shot-07-Eplus.mov | cf0ec58d95d7edd879cad0c0a59f228ff06376dee25169aae7ab7bbf937b1dd5 | **ACCEPT AS CLIP**: no high finding; two medium and five low stay open, plus one rights condition |
| 07 E | received-ws-e-shot07-20261222/shot-07-E.mov | 84da1346621e52eea4558f53deed8e2feac2f6b895e0e5c118787b491daa117c | **SEND BACK**: the required disclosures sit in the caption zone |
| 07 cloud r2 | composite-moving-mv2-shot07-r2/shot-07.mov | 67da4bb922e5dc847a3a378ae0a32d07a378204184a0ec69b6dfc8a03333a943 | HOLD, comparison only; not recommended, because E+ does not fail |
| 08 | composite-packageC-r5/shot-08.mov | c3a7673eed0e01062749383dd64a3264b958b1bdabf0a7b71b78e6d68ed9c8ca | ACCEPT AS CLIP (earlier acceptance stands) |
| 09 | diagram-clips-fix1/shot-09-finished.mp4 | ef9c187e5938b7597eee7f73ec1b7b7092c25ea549a10c09fbdb5395d5605805 | ACCEPT AS CLIP (earlier acceptance stands) |

**For the master: 07 E+.** Before release its cloud map needs its own rights row (P-08). P-01 and P-02 need a person's real-time look.

## Method and limits

- All seven hashes were computed here and match. All clips are 1920 x 1080 at 24 fps. Frame counts are 103, 258, 226, 234 and 185, equal to timing v7.
- Looked at: the two frames each side of all four cuts (07 side: E+), at 960 wide; 12 frames of each 07 candidate as contact sheets, with selected native-size crops and two states at 390 wide; every 10th to 13th frame of 05, 06, 08 and 09 at 390 wide. E and the cloud build were compared with the neighbours from their first and last frames, not from frame pairs at the cut.
- Measured on all 226 frames of each 07 candidate: whole-frame change, cloud displacement by phase correlation, a fixed ground patch, and label pixels.
- 05, 06, 08 and 09 had already been accepted as clips. Here they were sampled in sequence, not fully re-reviewed.
- **INSUFFICIENT EVIDENCE:** sound, sync by ear, and real-time playback (including the feel of the cuts and any shimmer, R-D5). Cue timing was checked against word times only.

## Attributes of shot 07

| Attribute | E+ | E | Cloud r2 |
|---|---|---|---|
| Resolution | Good: crisp cloud and coast detail; speckle at the limb (P-01) | Same picture | Soft, blurred clouds; clean limb |
| Depth | Good: separate cloud bodies over dark sea; dense cloud is flat grey-white | Same | Weaker |
| Atmospheric realism | Good: thin blue rim, no neon halo; the lower limb is mostly under a panel (P-03) | Best: the whole limb is visible | Good |
| Geography | West Africa, the Gulf of Guinea and the tip of Brazil are correct and stable | Same | Same |
| Lighting | Fully lit; agrees with 05 and 08 | Same | Same |
| Eastward motion | PASS (measured) | PASS | PASS |
| Label hierarchy | Best: the figure leads, and "Up to ... at the equator" completes the claim | Flat: figure and label are the same size | Flat |
| Reading time | PASS: at least 1.5 s for every text label | PASS on the label pixels | Not re-timed |
| Disclosure | PASS: truthful, whole from first to last frame, readable at 390 wide | FAIL with captions on (E-01) | Readable, dimmer |
| Continuity | Acceptable (P-02) | Same as E+ | Closest to 05 |

Measurements:

| Measure | E+ | E | Cloud r2 |
|---|---|---|---|
| Cloud drift just north of the equator line, px a frame, median (range) | 5.88 (5.73 to 5.92) | 5.88 (5.74 to 5.92) | 5.76 (5.69 to 5.88) |
| Frame pairs with westward drift | 0 of 225 | 0 | 0 |
| Fixed ridge patch, px a frame, median | 0.02 | 0.00 | 0.00 |
| Whole-frame change, smallest and largest (of 255) | 5.52, 7.19 | 7.03, 8.81 | 4.10, 4.76 |
| Cloud-like pixels in the disc, first frame (shot 05: 16 per cent) | 34 per cent | 34 per cent | 20 per cent |

- No repeated frame, no jump and no one-frame pop was found. In E and E+ the ridge patch sometimes follows passing cloud, so its median is the usable figure.
- Whole-label holds in E+: "ground: stopped" frames 24 to 59 (1.5 s); "air: drifting east, illustrative" 42 to 77 (1.5 s); "The ground's former speed" 86 to 225; the figure and the time-lapse rate 130 to 225 (4.0 s).
- Panels cover about 30 per cent of the visible planet in E+ at their fullest, and the planet fills about 65 per cent of the frame. R-D4's per-shot conditions are met.

## Findings: 07 E+

Clip time, with film time in brackets.

| Id | Time | Severity | Row | Finding | Smallest fix |
|---|---|---|---|---|---|
| P-01 | whole shot; measured 8.92 to 9.29 s (57.17 to 57.54) | medium | R-D5, X-EF-H3 | Fine cloud detail breaks into single-pixel speckle in a narrow band inside the lower-right limb. 2.8 per cent of the band's pixels stand more than 25 levels off their neighbours; the cloud build has none. It may shimmer in motion; that was not seen in real time. | Prefilter the cloud map near the limb, or supersample that band |
| P-02 | first frame, 0.00 s (48.25) | medium | R-D5, X-EF-H2 | Shot 07 returns to the weather field shot 05 opened on, with about twice the visible cloud and crisper edges. The clouds also restart from their first position. Shot 06 (10.75 s) separates them, so it is not a jump at a cut. | None needed for a private master; the full cure is shot 05 rebuilt with the same cloud map |
| P-03 | whole shot | low | es03, X-C3 | The disclosure panel (x 92 to 1700, y 800 to 938) covers the lower limb, the best part of the picture. Its bottom edge enters the caption zone (y 929) by about 9 px; its text does not. | Narrow the panel to its text and lift it 9 px, or set the lines slightly smaller |
| P-04 | 8.7 to 9.42 s (56.95 to 57.67) | low | X-C3 | The white equator line is drawn over the blue arrow and leaves the arrowhead sticking out on both sides. The line reaches its full length only on the last frame. | Remove the arrow before "equator" and draw the line in 0.3 s, as cloud r2 does |
| P-05 | 5.0 to 5.4 s (53.3 to 53.7) | low | look spec 7 | The figure and the time-lapse label arrive together; the rule is one new element in any 0.4 s. | Delay the time-lapse label 0.5 s |
| P-06 | from 3.3 s (51.55) | low | X-C5 | The label says "former speed"; the voice and the caption say "old speed". The meaning is the same. | Set "The ground's old speed" |
| P-07 | from 5.4 s (53.7) | low | X-C3 | The speed label and the figure sit in two stacked panels, with a thin strip of moving cloud between them. | Join them into one panel |
| P-08 | records | condition for release | R-E1, R-E2, X-C1 | The rights ledger has no row for this cloud map. Its NASA cloud row says the 2048 map is the one in use and that the derived map needs its own row if it is ever used. | Add the row and the credit "derived from NASA Blue Marble imagery", modified by Earnalism |

## Findings: 07 E

| Id | Time | Severity | Row | Finding | Smallest fix |
|---|---|---|---|---|---|
| E-01 | whole shot | medium, decides the verdict | es03, X-C3, X-C5 | Both required disclosure lines sit at about y 945 to 1035, inside the reserved caption zone (y 929 down). Captions run through nearly all of this shot, so a player that draws them there covers the disclosure. | Move the lines above y 929, as E+ does |
| E-02 | from 5.4 s (53.7) | low | es03 | "1,674 km/h" has no "up to" or "at the equator" on screen; only the voice qualifies it. | Use E+'s wording |
| E-03 | as P-01, P-02, P-04 and P-08 | as there | as there | Same plates and same end graphics. Limb speckle 3.3 per cent. | As there |

## Findings: 07 cloud r2 (comparison only)

- C-01, medium, whole shot, resolution: the clouds are visibly soft at this close framing.
- C-02, low, from 5.4 s: the figure has no "up to" or "at the equator" and no emphasis.
- Better than E+ in two places: the arrow leaves before the equator line, and the limb is clean.

## The run at the cuts

| Cut | Film time | Result |
|---|---|---|
| 05 to 06 | 37.50 s | Planet to diagram. The corner tag holds its place. No flash or stray frame. |
| 06 to 07 | 48.25 s | Diagram to planet, a clear rise in brightness. Tag holds. In E+ and E the disclosures are whole on the first frame. |
| 07 to 08 | 57.67 s | Reads as a pull back to the whole planet. **S-01, low, X-C3:** the clouds vanish, because shot 08 has no cloud layer; heavier cloud in E+ and E makes this plainer than in the cloud build. No fix needed for this clip. |
| 08 to 09 | 67.42 s | Planet to diagram. Tag holds; "east" fades in. |

- "Case 1: the ground stops" is on every frame looked at. In 05 it opens as the large tile and shrinks to the corner.
- No air or sea is shown moving west. The short westward arrow in shot 06 is the force on the block.
- **S-02, low, X-C3:** the disclosure changes place and size from shot to shot (left column in 05, wide band in 07 E+, right column in 08).
- Captions v7.1 (`captions/earth-stops-v7.1.en.srt`): cues 8 to 16 match the narration words, and the cue starts checked are within 0.2 s of their first word. **S-03, low, R-F1:** the cue at 48.44 s ends on "speed: up", splitting "up to"; move "up" to the next cue.

## Provenance of the E and E+ cloud map

- The build record pins the cloud input as sha256 edf908c0ace46ad25c1b30ec0d96322ce571dae7314ace93219de172a1553f09. The provenance record calls that file a "derived cloud-cover estimate" and "NOT the original NASA8192 cloud-only product". The two records agree. The derivation was not rerun, and the source files were not fetched.
- The on-screen text seen in E and E+ names no agency and does not present the clouds as NASA's original, an observation or a forecast. "rendered from satellite data, not a live view or a photograph" and "cloud drift: time-lapse illustration, not a model" are truthful for a derived map. R-E5 passes on the frames looked at.
- An earlier review judged this same map BELOW reference R04 for cloud morphology and layer separation, in a different close view. Contract v5 does not judge R04 on shot 07, so that does not decide this verdict.

## Still owed

1. Sound, sync by ear and real-time viewing of 05 to 09, with P-01 and P-02 watched for.
2. The rights row and credit for the derived cloud map, before any release decision.
3. The whole-master review by a reviewer who did not assemble it.
