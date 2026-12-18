# Independent review: finished shot 24 (NASA photograph), rows R-ref-R03 and R-E7

Written 2026-12-18 (clock read 08:02 UTC). Reviewer: independent visual reviewer (sub-agent; did not make the shot). Nothing in the repository was changed.

Subject: `production/audiovisual/earth-stops/media/composite-shot24-photo/shot-24.mov`, sha256 799cff36ce6263a149d9e354abf651691942ad7bfd726d2383eec9e78538eb7a (hash re-computed, matches), ProRes HQ 1920x1080, 24 fps, 88 frames. Source photograph sha256 cd0151a9bc2e1184edf993e7f7913b74068b927ec8570626a2fd0ba2fef2a9dd (re-computed, matches; 8256x5504, sRGB ICC). Reference R03 (private, sha256 b39d04f3…fe5246) was judged by attribute only; nothing of it is described here.

What I could perceive: still frames and numbers. I cannot hear audio. The words were judged from timing v5, captions v5 and the speech envelope of the narration master; every listening clause is NOT ASSESSED.

## Verdicts

- **R-ref-R03: COMPARABLE (passes)** on all seven attributes, framing copied exactly from contract v3. Record `record-r03-shot24.json`; `eav ref-compare check` (with the repository as root, so the clip hash was checked): "record sound; verdict COMPARABLE (passes)".
- **R-E7: FAIL** on one clause (first-time-viewer misreading, S24-01), several clauses NOT ASSESSED, the rest pass (list below). The rights clause holds the release gate by its own terms (regions other than US open), which is the ledger's truthful state, not a defect of the shot.

## R-ref-R03 evidence (summary; full text in the record)

1-3. Gradients, glow, limb: the photograph's own, ungraded window 5120. Extrema per column 2-8, along-limb fall 1.85, clipped 0.93 %. Upper blue band is paler and cooler than the benchmark's (S24-03), a property of the photograph that keeps the attribute at COMPARABLE, not EXCEEDS.
4. Thin limb: 4.27 px/km, band thin across the frame.
5-6. No halo, no outline: monotonic edge, no undershoot; inset border decode error max 8 (mean 0.54).
7. Finished shot: all 88 frames decoded and compared with my own rebuild (PIL Lanczos with box from the source, the plan's drift 1568+384·i/87): mean error 0.166, p99.9 6.0, max 28 (89 px in the saturated red band, frame 74 worst, 4:2:2 chroma, not visible in 4x crops). No added banding (longest flat luma run in the sky gradient the same before and after encode), no added shimmer (temporal second difference equal or lower after encode), no block pattern seen. Drift 144 px over 87 frames, steady, reads as a slow camera move.

## R-E7 clause by clause

| Clause | Result | Evidence |
|---|---|---|
| Caption word for word on every frame | PASS | "NASA photograph from the ISS, 8 May 2024 — an orbital sunset on today’s rotating Earth." on frames 0-87, static (block max difference 10, glyph mask agreement 0.9999); em dash and curly apostrophe present |
| Size ≥ 'Source and credit' and readable at 480x270 and 390 px; cap ≥ 6 px | PASS (marginal) | cap height 32 px at 1920, 6.5 px at 390 (S24-07); read in both reduced views |
| Never covered | PASS | caption box rows 800-905 clear of inset and tag on all frames |
| Stopped-Earth labels inside the inset, marked schematic | PASS, with S24-02 | heading "schematic: a stopped Earth"; 'sets in the east', 'western half of the horizon', the polar note and the year clock all inside or beside the inset box; latitude bands are a hatched tile without text labels |
| Corner tag 'Today' | PASS | top left, every frame |
| Nothing on or pointing into the photograph | PASS | no label, arrow, leader or compass outside the inset box, tag and caption |
| Photographic integrity (re-derived) | PASS on frames 0, 40, 87; NOT ASSESSED on the other 85 lossless frames | independent rebuild equals the maker's lossless frames outside the overlays: 0 differing pixels of 1,511,061; the other 85 frames exist only as the encode, which matches the rebuild within codec error |
| Encode: no block churn, banding, ringing (X-EF-H3) | PASS | see attribute 7 |
| Cut 23→24 | NOT ASSESSED | shot 23 not built |
| Cut 24→25 | PASS with S24-08 (Low) | latest shot 25 clip found (diagram-clips-fix1); same 'Today' tag in the same place; space goes from pure black to dark navy at the cut |
| Narration: no pointing words; conditional | PASS (text only) | words under the shot: "set in the east, and come back round only once a year." — no "here", "this", "see"; the sentence's "would" is heard in shot 23 and governs these words |
| 'sets in the east' visible while "set in the east" is heard | PASS (S24-05 Low) | label fades in over frames 3-12; "set" at about 0.19 s, "east" ends about 0.9 s |
| A first-time viewer could take the photograph for a stopped Earth | **FAIL: yes, could** | S24-01 |
| No NASA insignia or endorsement | PASS | none in frame; caption factual |
| Plan credit 'rendered from satellite data, not a photograph' absent | PASS | absent |
| Rights ledger row (URL, sha256, attribution) | PASS | `rights/assets.json` row nasa-iss071e067117 has the archive URL, the matching sha256 and the courtesy line |
| End card and description carry the attribution | Description draft PASS; end card NOT ASSESSED | `rights/disclosure.json` description_credits carries the courtesy line; no end card built |
| commercial_use and regions IN, US, GB, SG, PH, TH and each platform evidenced | HOLD (by the clause's own terms) | ledger: commercial_use yes, regions US only; the other five regions and social platforms open |
| Watched with sound by an independent reviewer | NOT ASSESSED | I cannot hear audio |

## Scientific accuracy of on-screen items

The caption matches the archive record and the evidence note (NASA photograph, ISS, 8 May 2024, orbital sunset, today's Earth). The photograph's own record puts the Sun at azimuth 303° and 22° below the horizon: it is a real sunset in the west-north-west. The inset's statements (on a stopped Earth the Sun sets in the east; it rises in the western half of the horizon at most latitudes; at some longitudes near the poles the outcome depends on how Earth stopped; one day a year) agree with the plan. No on-screen item is false; the risk is in how the items combine (S24-01).

## Findings

- **S24-01 High: a first-time viewer could take the real sunset for the stopped Earth's eastern sunset.** The shot is 3.67 s with about 38 words of text on screen (caption 17, inset about 20, tag 1); the words heard over a real sunset are "set in the east". The 'Today' tag and the caption say the truth, but they compete with the inset and the narration in a time too short to read all of it; the eye most likely reads the heading and 'sets in the east' and the photograph's sunset together. The photograph shows a western sunset, so the combination is a misreading of the photograph, which NASA's terms and amendment J forbid. Smallest fix: cut the inset to the heading and 'sets in the east' (drop the polar note, the tile and the leader label from this shot), so 'Today' and the caption are read first; if that is not enough, move the photograph under narration that does not describe setting, or show it as an explicit two-panel "Today" against "stopped Earth" comparison. Confirm with a qualified human first-time viewer watching with sound.
- **S24-02 Medium: inset labels ambiguous.** 'western half of the horizon' has no verb (the rising is implied), sits beside 'sets in the east', and 'sets in the east' sits next to the lower polar hatch, so it can read as a statement about the poles; the latitude tile has no 'equator' or latitude text. At 390 px the inset's own text is about 4.7 px cap (the maker's point b); the two plan labels beside the box (about 6.7 px cap) are readable, the in-tile items are not. Smallest fix: "rises in the western half of the horizon"; place 'sets in the east' clear of the hatch; one 'equator' label on the dashed line; or remove the tile per S24-01.
- **S24-03 Medium: the photograph's upper blue band is paler and cooler than the benchmark's.** Inherent to the photograph; no lawful fix beyond acceptance (grading would break the crop-and-resample-only integrity). Does not make any attribute BELOW.
- S24-04 Low: about a fifth of the faint upper glow of the window lies under the inset box. Fix: if the inset is reduced (S24-01), shrink or move the box toward the dark top-right.
- S24-05 Low: 'sets in the east' starts fading in at frame 3, not at cue 0.0 s; fully visible by frame 12 (0.5 s), before "east" ends. Fix: start the fade at frame 0.
- S24-06 Low: the year clock has no label; its meaning rests on the narration. Fix: "1 day = 1 year" beside the dial, or drop it with S24-01.
- S24-07 Low: caption cap height 6.5 px at 390 px, just over the 6 px floor. Fix: none needed; do not shrink it further.
- S24-08 Low: cut 24→25 black-level jump (pure black space to dark navy). Fix: match the space level of the two shots, or accept as a change from photograph to diagram.
- S24-09 Low: in the 3840 still the inset tile is upscaled from 1080 and soft (maker's point c). Fix: draw the inset at 3840 for a 4K delivery; no effect at 1080.
- S24-10 Low: integrity re-derived on only three lossless frames (0, 40, 87). Fix: keep lossless frames for all 88 (or a checksum of the photo region of each) for the record.
- Maker's point d (colour): source is sRGB and the composite is not converted; the encode is tagged and decoded as BT.709, whose primaries match sRGB; no colour shift found against the rebuild. No finding.
- Maker's point a (8 baselines of text, 5 in the inset): crowded at 390 px; folded into S24-01.

## NOT ASSESSED

Listening: narration and mix of shot 24 (I cannot hear audio; the narration master on disk is v4, and its speech envelope fits the v5 word times for this span only approximately). Cut 23→24 (shot 23 not built). Pre-encode integrity of 85 of 88 frames. Phone and TV playback. End card. The first-time-viewer judgement with sound by a human. Regions other than US and the platforms (ledger open).
