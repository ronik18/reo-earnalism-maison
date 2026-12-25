# Earth v3: footage rule R-D4 measured on the picture (25 December 2026)

Master `master-v18/media/private-master-v18.mp4`, sha256 3b5e337fdaaecb9b60240defc1fc4cb1f06dc3a134d6ba7c3b5afd0d7f063fd4.
Tool: `master-v18/measure_rd4.py`, stride 3, with shot 37's unboxed cut-away added as an overlay at its outer shadow radius (346 px).

| Reading of shot 37 | by frame (of 13,323; 4,664 needed) | whole shots |
|---|---|---|
| core and shadow counted as overlay (51.75 %) | 4616, FAIL | 4531, FAIL |
| core only (44.26 %) | 4807, pass | 4722, pass |

Raised by Codex on pull request 136. The build's check report said PASS 38.3 % from the shot plan, which does not test
frame fill or overlay cover. Fix in revision 4: narrow the shadow so shot 37 counts under either reading.
