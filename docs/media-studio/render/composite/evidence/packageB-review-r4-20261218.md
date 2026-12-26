# Independent visual review: shots 26 and 27, round 4 (composite-packageB-rev4)

Clips reviewed (decoded here; maker figures not relied on):
- production/audiovisual/earth-stops/media/composite-packageB-rev4/shot-26.mov sha256 0107f18edae985c2982c0e610649be58a7506e2bd19a00eefd70c98c7158f6be (hash matches)
- production/audiovisual/earth-stops/media/composite-packageB-rev4/shot-27.mov sha256 6982cd0afbe8b4d600dc57b25839a14913d4eb6dc2909fc6c3eb06710b771117 (hash matches)

Method: decode bt709/tv to full-range RGB with accurate rounding; compare frame by frame with rev3; per-frame clearance by distance transform between classed overlay sets and visible plate content (luma >= 6); 95th-percentile ink colour and WCAG-style contrast against black, per frame; signalstats levels; framemd5 for repeated frames; 1920 and 390-wide views. Sound, sync and real-time playback: NOT ASSESSED. A clip verdict accepts no shot, film or reference row.

## Verdicts
- Shot 26: SEND BACK (one Medium, R26-r4-01).
- Shot 27: SEND BACK (same Medium, R27-r4-01).

## Technical
- Both ProRes 422 HQ, yuv422p10le, tv range, bt709 primaries/transfer/matrix, 24 fps.
- Frame counts 91 (26) and 41 (27): match timing v5. No repeated frames (framemd5).
- Levels (10-bit): Y 62..888 on both; chroma 311..633. Y minimum 2 codes under legal black, unchanged from rev3 (rev3 also 62..888). Not new; recorded only.
- rev3 -> rev4 changes are confined to the left column (26: one changed region x 82..843, y 156..672; 27: x 82..775, y 204..580). Plate and right side are pixel-identical to rev3.

## Round-3 findings
- R26-r3-01 (Sun glyph touching 'stopped'): CLOSED. Glyph moved to about (590,625). Sun to statement A min 37.0 px (frame 48); Sun to credit text min 34.2 px; arrow to statement A 57.1 px; arrow to credit 45.3 px.
- R26-r3-02 / R27-r3-01 (leader dot merging with 'at'): CLOSED. Single stub ends at a dot above statement A; dot-to-text 19 px (26, frame 0) and 27 px (27). This is the leader's own terminal, not a clearance breach.
- R26-r3-03 / R27-r3-02 (19 px under 'schematic'): CLOSED. Bracket to 'schematic' min 28.0 px.
- R26-r3-04 (two leaders; 6 items from frame 44): CLOSED. One leader structure; item count below.

## Root's specific points
1. Stepped-down statement A. Measured ink (133,131,126), contrast 5.55:1 (frames 42..90 of 26 and all of 27); full strength (243,239,230) 18.31:1. Maker's 5.6:1 confirmed. It reads as secondary next to statement B (18.3:1) and the label (14.67:1). It passes legibility at 1920 (>= 4.5:1) and remains readable at 390 wide at the same type size as the credit lines. Note R26-r4-02 on hierarchy against the credit unit.
2. Full-strength duration of statement A in 26: frames 0..27 = 28 frames = 1.17 s (fade 28..41, stepped from 42). For 8 words at about 2.5 words/s a reader needs about 3.2 s, so the full-strength window alone is short; but the statement stays legible (5.55:1) for the rest of 26 and all of 27, a total visible window of 132 frames = 5.5 s. Enough to read; the dimming during reading is a real-time viewing item, not a measured defect.
3. 26 -> 27 cut: MATCH. Tag, inset with bracket and stub, statement A, statement B and clock are pixel-identical between 26 f90 and 27 f0 (max difference 0). The only differing pixels in the left column are the 'about half / the year' label and the Sun glyph with arrow, which end at the cut (four components: (561,327,99x53), (413,332,146x48), (459,390,198x54), (548,589,230x73)); the 362 differing pixels inside the credit box are the Sun glyph's rays, not credit text.
4. Rows (R7): frames 0..29 of 26: statement A (b) 1 + credit unit 1 = 2; from 30 (statement B fades in 30..37, full 38): 3; from 46 (label and Sun glyph fade in, full by 52): statement A 1 + statement B 1 + label 2 baselines + credit unit 1 = 5. Never above five; 'schematic' and the tag not counted. Two (b) statements (A on one leader, B on one leader), within the limit of two. Shot 27: 3 throughout. Frames using (b) still need the person's real-time viewing per R7.
   Safe areas: unchanged left margin (credit text at x about 97; tag at x 110, y 66); nothing new near an edge. Clock to plate content min 29.2 px (26, frame 1), 65.1 px (27); every overlay to plate >= 24 px.
   Captions/credits: all four PL-9/PL-10 lines present on every frame of both shots ('composite built from satellite data, not a live view', 'rendered, not a photograph', 'night side lightened', 'today's lights, for place only'); credit unit contrast 10.47:1. es06 items present: band label, polar-cap statement, year clock with 'about half / the year', tag 'Case 3: no spin left'.

## New findings
- R26-r4-01 Medium (frames 0..90) / R27-r4-01 Medium (frames 0..40): the north-cap branch of the leader reads as an inner panel frame, not a leader. It leaves the north cap's left end (y about 234), runs left to x 107, down to y about 436 and right to the south-cap stub, i.e. parallel to the inset panel's border on two sides with about 8 px clear on the left (line x 106..109, border x 96..98) and about 7 px at the bottom. Same grey as a frame line (143,145,146 on panel 23,30,41). At 390 wide the gap is under 2 px, so the branch merges into the border and only the south cap visibly connects to 'at some longitudes, depends on how Earth stopped'. The contract asks for the polar caps (both) to carry that label; a viewer cannot see that the north cap is included. Fix direction: route the north branch so it is not parallel and close to the panel edge (for example a run clear of the border by at least the 24 px rule, or a distinct join near the sphere), keeping one leader.
- R26-r4-02 Low (frames 42..90; 27 throughout): hierarchy inversion. Stepped statement A (5.55:1) is now dimmer than the credit unit (10.47:1), so a content label ranks below the disclosure block. Legibility passes; recorded for the real-time viewing list.

## Not assessed
Sound, narration sync, real-time reading comfort and motion judgement in playback.
