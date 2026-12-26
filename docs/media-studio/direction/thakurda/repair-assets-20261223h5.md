# Thakurda repair clip, batch h5 (23 December 2026)

Status: PROPOSED. Made for D-01 and D-02 of `repair-clip-review-h4-20261223.md`. The maker does not accept it; no independent retest has happened. No generator, GPU or paid call was used.

Cut j is not in the container. No join, film motion, sound or caption was seen or heard.

| Clip | sha256 | Bytes | Frames (slot) | Film time and frames | Replaces | Condition | Maker's claim |
|---|---|---|---|---|---|---|---|
| `THK-F4-S12b-doorway-v5` | `6de7a0ed18024eb94c32a7ead869740f687f9e1d1310fbc864f939c9d70b6eda` | 2439970 | 90 (66) | 20:11.708-20:14.458, 29081-29146 | THK-F4-S12b-doorway-v4 | D-01, D-02 | MET |

1920x1080, 24 fps, silent, in the private store (index `production/audiovisual/thakurda/media/repair-assets-20261223h5/.media.json`).

## Brightness across the joins (mean luma of 255, from the encoded files)

| Join | Out | In | Step |
|---|---|---|---|
| S12a-v3 to S12b-v5 | 158.7 | 170.5 | +11.8 |
| S12b-v5 to S13-bow-v2 | 121.6 | 119.9 | -1.7 |

By the same measure S12b-v4 to S13 was -75.7. The largest step between two frames inside the clip is 1.46.

- Source: `clip-sources/f01s020-12.png` (`0e26b4c919909c68`)
- Changed: D-01: the light no longer swells. As he nears the glare the exposure closes: the walls fall into shade and the lane outside stays lit, down to the level and wall colour on which S13 opens. D-02: the push ends at about 1.6 times inside the slot (v4: 1.8), and the stair-stepped edges of the door and arch are smoothed.
- Life in frame: The running bounce, the door leaf swaying a little, slow dust.
- Trim and lay: Trim 12 and 12, hard cuts; straight into THK-F4-S13-bow-v2 at 29147.
- Remaining defects: The darkening is a grade made by hand, about 49 of 255 over the slot; a viewer must say whether it reads as the eye meeting the glare or as a fade. The dark edge of the door leaf is almost black at the end. S13 is still another wall: cracked stone and plank doors. The join was compared on single frames, not seen running in the cut. The start on "ছুটিয়া" is an estimate (T-03).

Full decode results: `repair-assets-20261223h5/checks.json`.
