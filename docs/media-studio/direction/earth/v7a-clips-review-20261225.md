# Earth flagship, version 7, lane A ("ground"): review of the rendered clips

Reviewer: an AI model (Claude Sonnet 5.6) that made none of these clips or their code, working from decoded frames only. Nothing was watched in real time or heard, so motion feel, pacing and sync by ear are not judged. Not the owner, not a lawyer, not an audience. Written 25 December 2026.

Compared with the clips in the version 6 edit list (`edl-v21-master.json`), against contract v15, the version 7 direction, the proof review and `timing-v7.json`. Frame numbers are clip-local and start at 0.

| Shot | sha256 | Verdict |
|---|---|---|
| 2 | dcc747b7d7cfb9552188910e61d907290de43d22fb613f8ed7d973097b13c9bb | SEND BACK |
| 6 | 99dafc42c4281efd95a62a8f1de21fba945ac8a1fe2f8b9a93c5df89090613ce | SEND BACK |
| 7 | cea1113d46857633d9bdf220bdb039de6228f5e55999614632a5bf45cf814e52 | SEND BACK |
| 9 | 05734f1840d30bf94e49cc9d6a11b5e71b2cd15c266791eee4f4ef82393b317a | SEND BACK |
| 17 | ea56fecf990e3fbdb1ac8f5fcc1dcbd14ddaa5a09f1338105eb90890e1ff1aaf | ACCEPT AS CLIP |
| 20 | 569b2047884faffe4fd1ab69f116135e976ee2e1ba07cf739f458da4a6a3604e | ACCEPT AS CLIP |
| 54 | b4d01ef4bdfd174d615220eb476ccd1ce390cce74eef5a3a8c2926630d237602 | ACCEPT AS CLIP |

All four send-backs are one fault: text ink outside title-safe (x 96 to 1824, y 54 to 1026). Nothing else blocks them. In shots 6 and 9 the fault is new in version 7. In shots 2 and 7 it is carried over unchanged from the version 6 clips; those two clips are no worse than before.

## Common checks (all seven)

- Every frame decodes with no error. Counts are 107, 258, 226, 185, 278, 204 and 358, as the edit list has them. All are 1920x1080, 24 fps, BT.709 limited range.
- No first frame is empty.
- No text or diagram mark is in the emblem area (top right). In 6, 7 and 9 the planet itself lies under it.
- Consecutive-frame differences over every frame show no single-frame jump or flicker.
- No on-screen string adds a claim or contradicts its case tag.
- Drawn figures and glyphs read as drawings, not photographs. No body is shown as to scale.

## Send-backs

### Shot 2
- **Title-safe, about frames 0 to 106 wherever the credit shows.** `rendered from satellite data, / not a live view / or a photograph` ends at x 1841, 17 px past 1824. Same as version 6.
- **Fix.** Right-align the block at x 1824. Shot 1 carries the same block to about x 1848, so change shot 1 with it, or the credit will hop at the cut. Shot 1 was not in this round and would need its own check. Keep about 8 px between the longest line and the limb.
- Otherwise good. The solid figure and trail read far better than the old outline. The figure moves east over the stopped bar. `Today` leaves at the stop, and the es01 labels for this shot are present.

### Shot 6
- **Title-safe, from about frame 28 to the end of the strip.** The `schematic` note reaches y 1037, 11 px below 1026.
- **Fix.** Raise the whole strip (panel and everything in it) by 28 px and leave the globe where it is. `schematic` then ends near y 1009, and the strip matches shot 9. Raising only the note by 16 px would also clear this shot. Check that the raised panel stays clear of the lower air arrow near frame 180.
- Otherwise good. The review fix holds: at frame 150 `air` clears the case tag and the bus `east` clears `Newton's first law`. The bus, passenger, force arrow and `east` labels are all there. The strip is empty for a few frames near 142 to 145 between the box and the bus; this is minor.

### Shot 7
- **Title-safe, about frame 126 to the end.** `clouds illustrative, about 1,400× real speed` sits on the floor, and its comma and `p` descend to y 1036, 10 px below. Same position as version 6.
- **Fix.** Raise both credit lines by 12 px.
- Otherwise clearly better than version 6. All text stands on black beside the globe, the glide (frames 0 to about 30) crosses no text, and the first frame matches the last frame of shot 6. The equator arrow, `ground: stopped`, the air label and the time-lapse note are present.

### Shot 9
- **Title-safe, from about frame 111.** `same starting speed` reaches y 1049 to 1052, up to 26 px below. The `schematic` note reaches y 1037 from about frame 44. **Worse than version 6**, where `same starting speed` was well inside.
- **Fix.** Raise the whole strip by 28 px (panel, arrows, glyphs, ground bar, hatching and both notes) and leave the globe where it is. Ink then ends at about y 1024. The arrows keep about 25 px below the panel top. Moving only the text would run it into the hatching.
- Otherwise good. Car, boulder and person slide east together with equal arrows, none has a face, and the glyphs are off the planet. Shot 8 to 9 and 9 to 10 cut cleanly.

## Accepted

### Shot 17
The top spin arrow fades in whole (frames about 86 to 92), with no detached dash. `Case 2: a slow fade`, the outward equator arrows, the timeline, `one estimate`, `about 22-hour day` and `schematic, not to scale` are present and inside title-safe. The amber line and `continents shown as today` are close but do not touch. Nothing got worse.

### Shot 20
The layer arrows are gone. After allowing for the slow push-in, the cloud pattern at frame 200 matches frame 10, so the globe no longer drifts under the card. `core`, `sea`, `air` arrive in spoken order, `spin: none` from frame 151 (the word is at 162, as in version 6), and the card settles into the tag. All inside title-safe.

Not blocking, carried over from version 6: a thin arc draws round the right limb at about frames 52 to 80. Under `no spin left` it can read as a turn. Removing it would be safer.

### Shot 54
- **Must-shows.** Case 1 tag on every frame; car, boulder and person sliding east with equal arrows; `1,674 km/h` (from frame 136, spoken at 136); air, sea and core arrows (from 271, 287, 298, on their words); the white arrow returning spin, `back to the rock` (from about 313). All present.
- **Size.** The planet's radius is about 490 px, about 36 per cent of the frame, above one third. It is whole in frame, with about 18 px below it; the case tag covers a little of its top. The R-D4 tool was not rerun for this review.
- **Text.** All legible and inside title-safe. The `pp` of `ground: stopped` clears the glyph arrows by only about 9 px, without touching.
- **Against version 6.** The larger globe is better. Cues are unchanged.
- **Join 53 to 54.** A clean cut. The background goes from black (0,0,0) to near-black (1,2,5) with faint stars. This is a smaller step than version 6, which went to navy (3,6,14).
- **Join 54 to 55.** The background goes from (1,2,5) to navy (3,6,14). Version 6 had no step here. It falls on a cut where the case tag, layout and globe all change, and it does not show as a fault in side-by-side frames. A later pass could match the two skies.

## Cue timing, for the record

Some labels appear before their exact word, though inside or ahead of the spoken phrase they belong to. All keep the version 6 cues or are standing state and direction labels, and none is counted against a clip:

- Shot 54: `ground: stopped` from about frame 12 (word at 24); `back to the rock` from about 313 (`back` at 332).
- Shot 7: `at the equator` from about 126 (word at 209).
- Shot 9: `same starting speed` from about 111 (`speed` at 168).
- Shots 6 and 9: the `east` label stands well before the word `east`.
- Shot 20: the card shows `no spin left` from the start, as es05 requires.

## Retest

The same reviewer (an AI model, Claude Sonnet 5.6, which made none of these clips or their code), from decoded frames only; nothing was watched in real time or heard. 25 December 2026. Shots 20 and 54 are unchanged (same hashes as above), so their verdicts stand.

| Shot | sha256 | Verdict |
|---|---|---|
| 1 | 60e4cef32f64c151f0c984808e93e9793abc879d41392892e34a5ac53fb5c5b8 | ACCEPT AS CLIP |
| 2 | 182bb5f28df2452b3b1b854e8e1759617f7efca54dca4645eba1dbe15f152251 | ACCEPT AS CLIP |
| 6 | 22165ab75366914399d0aa247bc9c1340d204c29e40f66f72bfa571282dc8808 | ACCEPT AS CLIP |
| 7 | e4e643cfa6a8d39b6d51a8cf994b13c4e82ce20ecf9eb1a54563f1863fe2c0b2 | ACCEPT AS CLIP |
| 9 | e194f20ec7dfd05455568deb74a38c0a677738fb008a186f6d6d5907e96c0119 | ACCEPT AS CLIP |
| 17 | ed218a8b59385a420e723547194e06524fb06087fa015b98c918db0e7ed03104 | ACCEPT AS CLIP |

The four send-backs are fixed, and the title-safe fault the maker found in shot 17 is fixed too. All six decode without errors with the edit list's frame counts (251, 107, 258, 226, 185, 278), the first frames are not empty and nothing is under the emblem position. No jump or flicker spike was found in shots 2, 6, 7, 9 and 17 (shot 1 was checked against its accepted clip instead).

- **Shot 1.** Compared on all 251 frames with the version 21 edit list's clip. The only visible change is the right credit, 24 px left (bright ink x 1488-1848 before, 1464-1823 after; y unchanged). Outside the credit's rectangle (x 1454-1858, y 290-536) the differences are encoding noise: the worst frame averages 0.8 ten-bit codes, and 81 pixels in the whole clip differ by more than 60 codes (the largest is on the edge of a letter, identical to the eye). I did not rebuild the frames before encoding.
- **Shot 2.** Credit at x 1466-1823. Against the first-round render, sampled frames differ only in the credit. It stays matched with shot 1 across the cut (within 2 px).
- **Shot 6.** `schematic` is at x 131-376, y 971-1010. The lowest sea arrow stays 11 px or more above the strip's top (closest at frame 181). Nothing in the strip is clipped or overlapping.
- **Shot 7.** Both credit lines at y 960-1024 at the lowest; they rise 12 px and nothing else moves. The cut to shot 8 shows no fault.
- **Shot 9.** The strip's top is now y 664. `same starting speed` and `schematic` end by y 1024; the strip clears the equator line and the `east` label.
- **Shot 6 to shot 9.** The strip tops differ by 28 px (692 and 664). Bottom edge, width and the position of `schematic` match, and shots 7 and 8 sit between them, so it does not read as a jump. Not a fault.
- **Shot 17.** The amber line now ends at x 1822 at most, on every frame.
- **Joins.** 1→2, 6→7, 7→8, 9→10, 16→17 (against the new shot 16) and 17→18: no fault seen.

Not a fault, for the record: with the credit moved, the line `or a photograph` comes close to the planet's edge (8 px at the closest in shot 1, 9 px in shot 2). It does not touch it and stays legible.
