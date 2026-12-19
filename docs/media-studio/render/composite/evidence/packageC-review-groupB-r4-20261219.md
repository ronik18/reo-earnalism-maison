# Independent re-review: shots 54 and 08, round-4 builds (package C, group B)

Reviewer B, 19 December 2026. I used the same method, standards and verdict scale as the group-B review of 18 December. No threshold was lowered. The maker's figures were treated as claims; every number here comes from decoding the clips myself. A clip verdict accepts no shot and no film.

## Verdicts

| Shot | Clip | Verdict |
|---|---|---|
| 54 | `composite-packageC-r4/shot-54.mov`, sha256 7a2e0bde16d2e113d9204d082eb43ec17cd7b8d9e77f58af0e3eba82b5bce62f, 358 frames | **ACCEPT AS CLIP** (Lows only) |
| 08 | `composite-packageC-r4/shot-08.mov`, sha256 255811ff5dea1195304c965027f6562a169f02f69d76ebc687cfd9f317eede4e, 234 frames | **ACCEPT AS CLIP** (Lows only) |

The specs are `shots/shot-54.json` and `shots/shot-08.json` at commit f7eb3712. No High or Medium finding is open on either clip.

## Technical checks (both clips)

- **Hashes:** both match.
- **Stream:** ProRes 422 HQ, yuv422p10le, tv range, bt709 primaries, transfer and matrix, 24/1 fps, 1920x1080, 358 and 234 frames.
- **No repeated frames:** checked with a per-frame checksum.
- **No flicker and no one-frame pops:** I diffed every frame against its neighbours at quarter size and found no frame that changes and then reverts.
  - Shot 54's largest frame-to-frame change is the card's entrance (frames 22 to 27).
  - Shot 08's largest is the early chart and arrow entrances (frames 9 to 14).
- **Legal black:**
  - The background is Y 64 / U 512, flat, at the top and bottom of both clips.
  - Shot 08's window reaches past the plate's bottom edge after the drift change, so its bottom 33 rows are padding. They decode as flat 64 / 512, with no seam at the plate edge (row means 64.0 below the limb).
  - The lowest luma is 62 (encoder undershoot), and nothing falls outside 20 to 984.
- **Encode:** the maker reports a maximum difference of 28 (8-bit). This is the same 4:2:2 chroma behaviour on 1-pixel plate texture that I located in shots 49 and 50. I did not re-locate it here, and saw no visible artefact at 5x.
- **Credit / disclosure unit:** present on every frame of both clips, at the same place as round 1.
- **Text legibility:** every text was readable at 1920 and at 390 wide (Lanczos downscale, viewed at 2x). Inset text cap is 35 px, about 7 px at 390; the credit is about 6.5 px.
- **Rows:** never above five (tag excluded, the credit unit counted as one).
  - Shot 54 shows at most 3: label, readout, credit. After the readout retires it shows label, the two-line 'back to / the rock', and credit.
  - Shot 08 shows 5 from frame 199: '1,674 km/h', '1,184 km/h', 'equator … pole 0', 'cosine of latitude', credit.
- **Text against the planet** (24 px minimum):
  - Shot 54: the card starts 77 px from the planet at the end of the push.
  - Shot 08: 'equator' is 85 px from the planet, the chart 74 px, and the other texts 156 px or more.

## Shot 54

### Round-1 items

- **R54-01 Medium: FIXED.**
  - '1,674 km/h' fades out on frames 231 to 240, on 'spin' (word frame 234).
  - 'back to the rock' arrives on frames 313 to 322, with the return arrow (317 to 321).
  - They are never on screen together, so there is no 'back to the rock 1,674 km/h' block.
  - 'back to / the rock' (ink x 1493 to 1726, y 420 to 528) stands 32 px right of the arrow (x 1257 to 1461, y 455 to 484) and 31 px below the ground bar (bar ends at y 389).
- **R54-02 Medium: FIXED** (judging the maker's departure).
  - I measured the shaft thickness of each layer arrow on every frame, against the word frames of timing v5:

    | Arrow | Starts thickening | Full 15 px | Spoken word |
    |---|---|---|---|
    | air (top) | frame 269 | frame 274 | 'air' at frame 270 |
    | sea (middle) | frame 284 | frame 290 | 'sea' at frame 286 |
    | core (bottom) | frame 296 | frame 301 | 'core' at frame 297 |

  - Each arrow eases back as the next one rises.
  - The stress lands on each spoken word, within two frames before the word.
  - Top-to-bottom order matches air over sea over core, so with the narration the three arrows become identifiable. That is the intent of my item, and it uses the fix I proposed without new text.
  - Driving the stress from word times instead of new cue rows is an implementation choice, not a change to the plan row. It is acceptable.
  - At 390 wide the stress is 1.8 to 3 px: subtle but visible.
- **R54-03 Medium: FIXED.**
  - Frames 0 to 20 show no card.
  - The card and 'ground: stopped' fade in together on frames 21 to 29, on 'ground' (frame 24).
  - The cut from 53 now opens on the globe, tag and credit only.
- **R54-04 Low: FIXED.** The label's ascenders begin 20 px under the card's top border (ink top y 171, border y 150). It was 3 to 4 px.
- **R54-05 Low: FIXED.** The return arrow is in neutral ink.
- **R54-06 Low (ruling): OPEN, unchanged.** The arrows are still equal in length; it stays the principal's choice.

### New findings

- **R54-07 Low, a new reading.**
  - From frame 301 to the end, the core arrow stays stressed, so it is still thickened when the white return arrow and 'back to the rock' arrive (frame 317).
  - The panel can then be read as 'the core passes spin back'. The narration says air, sea and core.
  - Fix: ease the core arrow back on 'would' (frame 313), so all three arrows are equal when the return arrow arrives.
- **R54-08 Low, pre-existing; I missed it in round 1.**
  - The credit's first line (ink top y 755) sits 10 px below the card's bottom border (y 744 to 745), right-aligned under the card's right edge.
  - At 390 wide the gap is about 2 px. 'rendered from satellite data, not a live view or a photograph' then reads as the card's caption, but it describes the globe.
  - This is under the 24 px clearance.
  - Fix: raise the card's bottom edge to y 730 or higher. The layer arrows end at y 704, so the card keeps 26 px of padding.
- **R54-09 Low, a new reading, the principal's call.**
  - 'back to / the rock' stands just below the boulder glyph (boulder x about 1640 to 1700, bottom y 372).
  - 'the rock' (the narration's solid Earth) can be read as that boulder.
  - The label is the narration's own words and states nothing unsupported.

### Cuts and cue timing

- **53 to 54:** black to black, 'Today' to the case-1 tag, a planned scene change. Acceptable.
- **54 to 55:** black to the case-2 navy (about +4 to +19 RGB). Lane-wide, as R49-05.
- **Cue timing against timing v5:**
  - Card and label on 'ground' (24).
  - Glyphs on 'everything' (48), sliding from 'start' (90) at 12 px/s.
  - Readout on '1,674' (136), retired on 'spin' (234).
  - Arrows on 'spin'.
  - Return arrow and text on 'pass' (317), about 1.2 s before the word 'rock' (345). The text arrives as 'pass some back to the rock' begins: supported by the narration and acceptable.

## Shot 08

### Round-1 items

- **R08-01 Medium: FIXED.** From the 'forty-five' cue (frame 162) to the end, the 45 degree arrow is drawn over the amber highlight, with shaft and tail dot visible. It is visible at 390.
- **R08-03 Low: FIXED.** 'equator' sits at the chart's left end and 'pole 0' at the right, on the '0' baseline row.
- **R08-02 Low: FIXED** (judging the maker's departure).
  - The pole marker is a whole ring, about 24 px across, at about x 648 to 672, y 16 to 40 at the end of the shot.
  - It stands 27 px above the tag pill's top edge (y about 67). It was 2 px.
  - Its top is 16 px from the frame edge: outside the old 5 per cent action-safe band, but not cropped.
  - The globe's own limb runs along the top edge in this composition (at frame 0 the planet touches row 0), so the marker reads as the pole on the limb, not as a cropped graphic.
  - At 390 wide it is a ring of about 5 px at the top edge: small, but visible.
  - It arrives with 'pole 0' on 'nothing' (frame 199), so the point that there is nothing at the poles does not depend on the marker.
  - Player overlays (title bar, controls) cover the top band only on pause or hover. I judge this not a fault for the clip.
  - No smaller fix exists that keeps R08-02 closed. Any further move takes the marker back into the pill (the pill spans the marker's x) or needs a much longer drift that changes the composition. My recommendation is to accept as built.
- **Drift:** keys moved to centre y 0.5302 to 0.5052. It is still a 27 px drift north, monotonic and without pops, and the padding below the plate is flat legal black (see Technical checks).

### New finding

- **R08-04 Low.**
  - 'cosine of latitude' (baseline 712, ink top y 676) now stands 14 px under the 'equator … pole 0' row (ink bottom y 662), at about one line's spacing (59 px between baselines).
  - With the axis ends labelled, it reads as the x axis's title. But the x axis is latitude, running from the equator to the pole; the cosine is the curve.
  - The gap is also under 24 px between separate elements.
  - Smallest fix: move it clear, baseline at y 722 or lower, for 24 px.
  - Better: set it by the curve inside the plot (for example in the empty area above and right of the curve, about x 1640, y 430), so it names the curve. The string is unchanged.
  - The label itself is the narration's phrase.

### Cuts and timing

- **08 to 09** (accepted shot 09, sha256 ef9c187e…): the corner tag is identical in place and text. The background steps from black to the vector horizon gradient, lane-wide as R49-05. Acceptable.
- **07 to 08:** NOT ASSESSED; there is no accepted shot 07.
- **Cue timing against timing v5:**
  - '1,674 km/h', 'equator' and the equator arrow on 'speed' (11).
  - The curve on 'shrinks' (22).
  - 'cosine of latitude' on 'cosine' (43).
  - '1,184 km/h' and the 45 degree arrow on '1,184' (87).
  - Highlight and guide on 'forty-five' (162).
  - Pole marker and 'pole 0' on 'nothing' (199).
- Labels against the narration: every label is a narration number or phrase, or an axis name ('equator', 'pole') of what is spoken. Nothing on screen states more than the narration supports. The values were verified in round 1 and are unchanged.

## Not assessed

- Sound, narration and music.
- Sync against the mixed audio: cue timing was checked only against the timing v5 word table.
- Real-time viewing by a person, on a calibrated display or a phone. This review rests on decoded frames, contact sheets at 1920 and 390, and measurements.
- How player or platform overlays behave in practice: judged from their usual placement only.
- Re-location of the encode maximum (maker's 28), beyond a visual check.
- Planet size and plate share (not re-measured; unchanged composition apart from 08's drift keys).
- The cut from 07 to 08.

Neither verdict accepts a shot or the film.
