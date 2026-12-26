Reviewer: independent model reviewer (clip review a)

I made none of these clips. All 13 new files and the 13 v18-master files they replace match their full sha256, decode every frame with no error, and have equal frame counts. Every frame was differenced by program; I looked at sampled frames and crops, and one 390 px still per shot.

| Shot | Full sha256 | Verdict | Reason |
|---|---|---|---|
| 1 | 529e73c8b91edfdccd7b1adc80b0b3c89bd9b04df835c523f8a7924a80b57363 | ACCEPT AS CLIP | Source note larger and clearer. No trace seen, nothing clipped or crowded, wording unchanged. |
| 2 | 8fee55eefd75c8d159bc92748f150a45927ab59a74aceca1bb229dcc28be37af | SEND BACK | New crowding: the enlarged "(arrows: schematic)" now runs into the "air and sea" leader line, which crosses its closing ")" (about x 555, y 482), from the label's arrival to the last frame. In v18 it cleared (right edge about x 523, now about 560). Fix: in `rev_v19.py` OPS[2], set the second note's scale 1.10 to 1.0 and keep the brightening (or any size whose right edge stays at or left of x 540). |
| 3 | 96e3410c2ec8014734248623dd57966c6e2148ee6f9cb975f0ea7a66f80e9802 | ACCEPT AS CLIP | "stars invented" slightly larger. No trace, wording unchanged. |
| 7 | 30ecb9cf4b3d9b5f8c1ce2c4e79b4e3627936d4251fcc696ce29bcf75fa8388b | ACCEPT AS CLIP | V01 fixed: note clearly larger and readable at 390 px. No ghost of the old panel. Words unchanged; the leading ";" is dropped. V06: the blue arrow now lies over the white line. Minor, not blocking: side padding is only about 18 px, and the third line's space is empty for about the first 5 s. |
| 10 | f9ce2f17c80f83f71d96045dbbee3e4128878a4c47f0b927e5c210ed86b663d5 | ACCEPT AS CLIP | Source note larger. A very faint padding trace (up to about 3.5 of 255 levels) shows only with the picture brightened; I could not see it at normal level. |
| 14 | d9ca95857bdfd07ec641f5bd71a794264ee8208d8ebd9a1e7dd6ff829adacfc7 | ACCEPT AS CLIP | "schematic, not to scale" larger and brighter. No visible trace. |
| 16 | 9a3b35ce2625a97abcdd759ac6fe3269146582aaa61596e8aac9e92855556384 | SEND BACK | Serious damage to the globe. A hard-edged vertical patch lies on its right side: a lighter strip about x 1172-1281 (a shifted copy of limb content) and a darker cut from x 1281, about y 250-730. It is there from frame 0, before the inset appears, to about frame 207, and is plain at normal level (about frames 28-100). Cause, from the driver: OPS[16] lifts a rectangle (about x 1282-1828, y 272-704) that contains part of the globe, subtracts it and re-adds it 1.2x larger. Fix: enlarge only the inset's own drawn pixels (re-render from the inset layer or diagram source, or mask against the clean plate) so no globe pixel is subtracted or moved. Otherwise keep the v18 clip and leave V08 open. |
| 17 | 05ef364926ade09e2a75851834754a46a694ef8dc21b7bea2f71a1c5c47c29ce | SEND BACK | V02 itself works (label one line lower, clear of "about 22-hour day"). But a rectangular patch with a hard top edge (about x 1016-1836, from y 857) surrounds the old and new label positions on every frame, up to about 7 of 255 levels off the ground. It is faint but visible at full size, and plain when brightened. Fix: re-render the label 50 px lower from the diagram source; or in OPS[17] move only glyph pixels (a much higher threshold in `grow`) and fill the old place with the matching ground, so the box leaves no step. |
| 18 | 11604f07303d4fe24ffaf97cedb416103bc763c566d8b2541c727becdcd12427 | ACCEPT AS CLIP | Both notes larger. No trace, no crowding. |
| 19 | 7663bdd76be5c040ac7b1aa4dd3013e0d2cd7edbbecd273372b53b2f390507c6 | ACCEPT AS CLIP | Three-line caveat larger, wording unchanged, no trace. |
| 21 | 22c7d3dc094cb8c20914664274c40649cedf64b7cde64eb63b9325b2bd4de077 | ACCEPT AS CLIP | "not to scale" larger and brighter. No visible trace. |
| 22 | b9a13266421fb1c219844d30dac65ec45670aecce66d567c0efbcacaa3b6ed57 | ACCEPT AS CLIP | "sped up, not to scale" larger. It clears the text above and the schematic box that appears later. |
| 23 | c89973bc4ef2d7a6eb9d5fe284f9d2c8f9cd3d8184d244dbf91629d03620d655 | ACCEPT AS CLIP | View note larger. It clears "west", with no trace on the terrain. Wording unchanged. |

Across the shots:
- The per-frame difference counts show no label or box that drops and returns or blinks against v18.
- No text reaches the emblem area (about x 1760-1872, y 48-160, taken from `watermark.py`; the clips carry no emblem).
- Apart from shots 16 and 17, I saw nothing that changes a contract v11 must_show or must_not_show result.
- Not in the hand-off: shots 2, 3, 16 and 23 went from ProRes to 10-bit H.264 (for example 340 MB to 6.7 MB). Outside edited areas the mean difference at sampled frames is under 0.5 of 255 (shots 2, 3, 16, 23), so I treat it as harmless.

Not inspected: real-time motion, pacing or sound (I cannot watch or hear); every frame by eye; an assembled master or the emblem on it; a physical phone; sources, figures against the register, manifests or rights.
