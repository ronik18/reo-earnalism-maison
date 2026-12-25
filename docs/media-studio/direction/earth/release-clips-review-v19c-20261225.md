# Earth revision 4: clip review C (shots 45-48, 53-57, 59-62, 64)

Reviewer: independent model reviewer (clip review C)

| Shot | sha256 | Verdict | Reason |
|---|---|---|---|
| 45 | df2738e97ee4d2bba8ca096953883c257cd838abc7a513d964e29e6c1b5f2e30 | ACCEPT AS CLIP | Only the 'schematic' note changes: about 10% larger, same words and fade timing, clean on black. |
| 46 | 4db85022f8ece2e79b600e0d68d6112286ca97f47fc11fa11ac10a2490c74d46 | ACCEPT AS CLIP | Only the 'schematic' note changes: larger and clean. |
| 47 | 5a5ae4c837568a5c87b3f79177ce68234d490420d64c22df755b53cb1e065ef1 | SEND BACK | The note's erase box reaches y=490 and cuts the top of the Moon's glow: a hard bright horizontal line sits just above the Moon from the note's onset (about frame 99) to the end, moving with the Moon (row y=490, frame 128: luma 53, old 32). Fix: in OPS[47] do not add the 16 px diagram rise; clamp the box bottom to y=472 (text ends about y=455), rebuild, and check the Moon glow is unchanged. |
| 48 | fb5064f54cd3e0444b669cda2bd46defd4a2b026230b9abfccccbedd7f5c5b9a | ACCEPT AS CLIP | 'direction only, not to scale, no timescale' is larger and clean. A very faint darker rectangle (about 2 of 255 levels) sits right of 'timescale'; it is visible only when boosted. |
| 53 | b7dcb96ae95ed4731321c169c8b1de947bfbe6a8dc5e5420e2e6842d7044dac3 | ACCEPT AS CLIP | The four-line 'rendered from satellite data' note is larger and brighter, words unchanged, on black, clear of the globe. |
| 54 | ad2f3b57e188dbc6dd0c8b11e3f45977573f1d04d2f2b1dfe6562ac4890d51c9 | SEND BACK | The panel foot now follows its content, with no label crossed. But while the panel is shortened (about frames 23-227) both old side borders run on past the new rounded corners as short vertical stubs. Fix: in panel_op.apply use w=1 (copy the cap, no blend) for the corner columns, about 28 px inside each side of the panel, so nothing of the old border survives outside the arc. |
| 55 | 13e69dd9a5387e4c5718521fcaf8a7417010e4128f060707a4964eb029a33752 | SEND BACK | Enlarging 'schematic, not to scale' about its centre pushes it toward the lower 'poles' label: the gap falls from about 50 px to 28 px (about 6 px at 390 wide) in the same band, so the two nearly run together (frames about 144-215). Fix: in OPS[55] change the anchor from C to Rr (grow leftward; the space there is empty). |
| 56 | 402d0ac4ba1527772888a674c1627834f46ed8527446983b04bdda6f5be9e1ee | ACCEPT AS CLIP | Both dials are larger, with 'spin' and 'a year' labels that do the V03 fix; the notes are larger. No text crowded, emblem area clear. |
| 57 | e25d496750efc73a467bad76e0cfab6ad247bdab145b6caf78a04f14f93607df | SEND BACK | Picture damaged on nearly the whole shot: behind 'direction only' the tide ring is torn into stepped pieces with a bright duplicated bar, its leader line is broken and doubled, and the 'exaggerated' leader has a detached tip. Fix: do not grow these two labels from composed pixels. Either drop the shot 57 row and keep master v18's clip (555631809333a6db0c3253a437d154c49c668c0a7df7a2111c31d4b2068a078b), or redraw the two labels from the overlay layer over the clean plate, leaving ring and leader lines untouched. |
| 59 | c46acae73fd120e362e8ed8338137e596621e45c91394ee20b02eecc37fb191f | ACCEPT AS CLIP | Note larger and brighter. Its last letters now reach the globe's dark left limb but stay fully legible. |
| 60 | 9c27eaa4e662d13b0dde8ac438b10be6574f81caff4644085f8a6b2af960f762 | SEND BACK | V04 is incomplete: the erase box stops at x=684, so a small white dot (the right end of the removed minus sign, about x 684-687, y 690-695) stays under the '0' on about frames 4-91. Fix: widen the OPS[60] erase box from (634,676,684,702) to (634,676,698,702), which stays clear of the axis tick, and check every frame there. The enlarged, lowered source note is clean. |
| 61 | dcb264372568872d4b13335bdcbfa73285bcadfc2d2f92cef59eae91b98d5794 | ACCEPT AS CLIP | Note larger and clean; other text and marks unchanged. |
| 62 | e5bdb474c9f31758e0ade84de849f7f66f8ee1d0a8392e9552cb22cd6ac024ec | ACCEPT AS CLIP | 'not to scale' is larger and brighter, with no patch seen. |
| 64 | 6dae42286e9a58a8d1d3d2fafc7d1ade0bda3f313318d82dd5ebc596ba99fed1 | ACCEPT AS CLIP | Note larger and clean, just clear of the globe; 'not at a standstill' is unchanged. |

## What was checked

- All 14 new and 14 replaced files match their recorded sha256. All decoded in full with no decode error, and frame counts are equal.
- Each new frame was differenced against the old one (RGB, threshold 28 of 255). Changed regions were then looked at in stills (every 8th frame saved, a subset viewed), enlarged crops, some contrast-boosted, and 390 px copies.
- In the accepted clips no change beyond the hand-off's was found above that threshold. Contract v11 es13, es14 and es15 wording and figures show no change in the frames viewed; shots 45-48 changed only as listed.

## Not inspected

- Nothing was watched in real time and nothing was heard.
- Not every frame was looked at by eye: label entry and fade frames were only partly sampled, so blinks or one-frame traces between samples could be missed.
- Differences below the threshold (re-encode noise, ProRes to H.264 in the composite shots) were not judged across the whole frame, and chroma and banding were not measured.
- The emblem is added at assembly: it was not composited here, and no changed region lies in the top-right corner. No master was built, and rights, sources and facts were not re-checked.
