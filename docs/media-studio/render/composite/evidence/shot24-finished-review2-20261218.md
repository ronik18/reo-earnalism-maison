# Independent re-review: finished shot 24, revision 2 (rows R-ref-R03 and R-E7)

Written 2026-12-18 (clock read 08:34 UTC). Reviewer: the same independent visual reviewer (sub-agent; did not make the shot). Nothing in the repository was changed.

Subject: `composite/clips-shot24-rev2/shot-24.mov` (scratchpad), sha256 35f79779d08ae6430c69b6e24c2ed6e072d100e02dc413d278b6a7ab8f721e71 (re-computed, matches), ProRes 422 HQ, yuv422p10le, tagged bt709 limited range, 1920x1080, 24 fps, 88 frames. Reference R03 by id and hash only (b39d04f3…fe5246). First review: `docs/media-studio/render/composite/evidence/shot24-finished-review-20261218.md`.

What I could perceive: still frames and numbers. I cannot hear audio. The words were judged from timing v5 and captions v5 text; every listening clause is NOT ASSESSED.

## Verdicts

- **R-ref-R03: COMPARABLE (passes)**, all seven attributes; record `record-r03-shot24-rev2.json`, framing copied from contract v3; `eav ref-compare check … --root <scratchpad>` (clip hash checked): "record sound; verdict COMPARABLE (passes)".
- **R-E7: no clause FAILS on what is on screen.** S24-01 is closed on the screen evidence (below); the listening clause and the human first-time-viewer watch with sound stay NOT ASSESSED; cut 23→24 NOT ASSESSED; the regions clause still HOLDs by the ledger's truthful state.

## S24-01: could a first-time viewer still take the photograph for the stopped Earth?

My judgement on this clip: **no longer "yes"; most likely not.** What decides it on the screen:

1. 'Today', boxed, 34 px cap, top left, at full strength from frame 0: the first word a left-to-right reader meets, and the only word on the photograph's side of the frame above the limb.
2. Everything about the stopped Earth is in one opaque, bordered panel in the empty dark top right (no photograph glow under it: brightest photo code value under the box 4 of 255), whose first line, on from frame 0, is "schematic: a stopped Earth"; no line, arrow or leader joins the panel to the photograph. It reads as a separate picture-in-picture, not as a label on the sunset.
3. The owner's caption, from frame 0, says "an orbital sunset on today's rotating Earth".
4. Text load is down from about 38 to 26 words at the fullest (tag 1, caption 15, heading 4, label 4, 'a year' 2; counted on frame 87) and 20 on frame 0; still more than a viewer reads in 3.67 s, but the two things read first (tag, panel heading) now both say the right thing.

Residual risk (Low, S24-12): the heading is drawn dimmer (#AEB8C6, 99th-percentile code 183) than the claim beneath it (#F3EFE6, 239), so the eye lands on "sets in the east" before "schematic"; and the narration "set in the east" over a sunset is the one thing that still pairs the hypothesis with the photograph, which only a watch with sound can judge.

## R-E7 clause by clause

| Clause | Result | Measurement |
|---|---|---|
| Caption word for word on every frame | PASS | primitives and decoded frames 0-87: "NASA photograph from the ISS, 8 May 2024 — an orbital sunset on today’s rotating Earth.", alpha 1.0 from frame 0, unchanged position (baselines 846/890) |
| Size ≥ 'Source and credit'; readable at 480x270 and 390; cap ≥ 6 px | PASS (marginal, as before) | caption 'N' 32 px → 6.5 px at 390; heading 'E' 32 px → 6.5 px; tag 34 px → 6.9 px; all read in `crops/f087_390_x4.png` and `crops/f087_480_x3.png` |
| Never covered | PASS | overlays occupy only rows 56-340 (cols 110-331 tag, 1200-1824 inset) and the caption glyphs rows 812-899; nothing overlaps the caption |
| Stopped-Earth items inside the inset, marked schematic | PASS | heading, glyph, 'sets in the east', clock and 'a year' all inside box [1200,56,1824,340]; heading on frame 0 |
| Corner tag 'Today' | PASS | frame 0-87, alpha 1.0 |
| Nothing on or pointing into the photograph | PASS | union of overlay alpha over all frames is the three regions above; no leader |
| Photographic integrity (re-derived) | PASS on all 88 frames | maker's per-frame composite sha256 reproduced from the archive copy of the source (hash cd0151a9…a9dd) on every frame; my own rebuild (PIL Lanczos with box, window x0 = 1568 + 384·i/87) equals the photograph region of every lossless frame: 0 differing pixels of 163,338,912 |
| Encode: no block churn, banding, ringing (X-EF-H3) | PASS | photo region vs rebuild mean 0.274, p99.9 ≤ 6.0, max 28 (frame 74, dark red fringe, 4:2:2 chroma, invisible at 1x); full frame vs lossless composite mean 0.36, max 44 at glyph edges; churn mean 0.15, p99.9 4; no added shimmer or banding (record) |
| Cut 23→24 | NOT ASSESSED | shot 23 not built |
| Cut 24→25 | PASS, Low open (S24-08) | below |
| Narration: no pointing words; conditional | PASS (text only) | unchanged words "set in the east, and come back round only once a year."; "would" heard in shot 23 |
| 'sets in the east' visible while "set in the east" heard | PASS, Low open (S24-05) | alpha 0 at frame 0, 0.03 frame 1, 0.53 at "set" (frame 5, 0.19 s), 0.93 frame 8, 1.0 from frame 10 (0.42 s), before "east" (starts about 0.67 s) |
| Year clock at 'come', one lap at 'year' | PASS | progress 0 to frame 35, 0.02 frame 36 ("come" 1.47 s), 1.0 at frame 74 ("year" 3.07 s); 'a year' fades in frames 33-40 |
| First-time viewer could take the photo for a stopped Earth | PASS on the screen evidence; NOT ASSESSED with sound | see S24-01 above |
| No NASA insignia or endorsement | PASS | none in frame |
| 'rendered from satellite data' credit absent | PASS | absent |
| Rights ledger row | PASS (unchanged since first review) | `rights/assets.json` row nasa-iss071e067117 |
| End card and description | description draft PASS; end card NOT ASSESSED | unchanged |
| Regions and platforms | HOLD | ledger: US only |
| Watched with sound | NOT ASSESSED | cannot hear |

## Cut 24 → 25

Stored shot 25: `production/audiovisual/earth-stops/media/diagram-clips-fix1/shot-25-finished.mp4` (sha256 e3fb7689…b64a, h264 yuv420p, 152 frames, **colour range and matrix untagged**). Shot 24's last frame: space (0,0,0), 78 % of the frame dark. Shot 25's first frame decoded as limited-range bt709: space median (4,8,16), 95 % of the frame dark, mean luminance 11 against 24 (the maker reads about (2,3,10); the difference is the untagged range, so the decoder's guess decides the level). Seen side by side (`crops/cut24_25_side.png`) the navy is plainly lighter than the photograph's black. At a hard cut at normal viewing it arrives together with a complete change of picture (the photographed limb gives way to a whole globe) and the same 'Today' tag in the same place, so I judge it not seen as a defect on an ordinary screen; on a dark-room OLED an attentive viewer may notice the space lift. **Fix belongs to shot 25's lane**: bring shot 25's space background to code 0 (or to the photograph's black) and tag its range and matrix in the master; never a grade of the photograph.

## Status of the first review's findings

- S24-01 High: **closed on screen evidence**; residual listening risk carried as S24-12 and the owed watch with sound.
- S24-02 Medium: **closed for shot 24** (the ambiguous labels left the shot; 'sets in the east' stands right of the glyph, clear of its hatch). Moved with the labelled inset to shot 26, to be judged there.
- S24-03 Medium: **open, accepted as the photograph's own** (unchanged; no lawful fix).
- S24-04 Low: **closed** (brightest photo code value under the new box 4 of 255; no glow pixel of luminance 10 or more under it).
- S24-05 Low: **changed, still open**: the fade now starts at frame 1 and is whole at frame 10, but at the word "set" the label is at about half strength. Fix: show it whole from frame 0 (no fade) or finish the fade by frame 4.
- S24-06 Low: **closed** ('a year' labels the clock).
- S24-07 Low: **open, no action** (caption 6.5 px cap at 390; do not shrink).
- S24-08 Low: **open**, shot 25 lane (above).
- S24-09 Low: **open** (no new 3840 still in revision 2's folder).
- S24-10 Low: **closed** (per-frame records for all 88 frames; independently re-derived, see integrity).

## New with the redesign

- S24-11 Low: the text-free latitude-band glyph reads as a plain grey rectangle (mean RGB about 77,91,108, faint dashed midline, hatched strips 2-3 px tall at 1080); at 390 px it is a grey block. Without labels it says nothing a first-time viewer can decode; it is clutter, not harm. Smallest fix: drop it from shot 24 (the labelled version is on shot 26), or draw it as a small disc with the band, so it reads as "Earth".
- S24-12 Low: the heading that marks the panel as schematic is dimmer than the claim under it (above). Fix: draw the heading at the label's colour or brighter.
- The box does not compete with the photograph: 624x284 px (8.6 % of the frame), over sky whose code values are 0-4, well clear of the limb; the glow band stays the brightest and largest element.
- Shot 25 clip is untagged for range and matrix (see the cut).

## NOT ASSESSED

Listening and the mix; a human first-time viewer with sound; cut 23→24; the 3840 still; phone and TV playback; the end card; regions other than US and the platforms.
