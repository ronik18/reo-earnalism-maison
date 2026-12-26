# Earth: independent review of the rebuilt clips for shots 06 and 12, with the 05 to 06 cut (26 December 2026)

Reviewer: an independent AI model, not a person

It made none of these clips and opened no maker's notes or scripts. Compared against the clips named in `master-v23/edl/edl-v23-master.json`; shot 05 is judged as `composite-master-v24a/shot-05.mov`. All three decode without error and are 1920x1080, 24 fps, with 103, 258 and 166 frames. Shots 06 and 12 match the clips in use in frame count, size, rate and pixel format.

| Shot | New clip | sha256 | Verdict | Reason |
|---|---|---|---|---|
| 05 | media/composite-master-v24a/shot-05.mov | 935b7fdee4f5b12a08bfeea518cccb55b76907a8383297d21c3933da84b3cf48 | ACCEPT AS CLIP | Unchanged clip, sent back only for the cut. Its last frame and the new shot 06 first frame now show "only the ground" at the same size, place and pill. The picture outside the labels steps at the cut exactly as much as in the clips in use. |
| 06 | media/composite-master-v24a/shot-06-finished.mp4 | 040d909cc1b0f9707c239e9d5330cdc3dc43508695da2a91377f105b7fc332ca | ACCEPT AS CLIP | Only frames 0 to 8 differ visibly, in the label's area. The new label fades with the ring and side words and is gone by frame 9. From frame 9 on, only codec-level differences (at most one pixel per frame over the threshold). |
| 12 | media/diagram-master-v24a/shot-12-finished.mp4 | 80d96cdac439abfb8ea3e1a72f5051383a22087f6bd6e312b3677d5579837110 | ACCEPT AS CLIP | "ground held still" now fades with its leader over frames 140 to 147 and is gone by 148. Against the clip in use, frames before 139 differ only at codec level. Frames 139 to 165 also carry the growing and dimming globe ending, which the earlier review (v9a) already ruled better than the clip in use; its note on the bar's left end lying off the equator still applies. |

Not judged: nothing was watched in real time and nothing was heard (decoded stills and pixel differences only); the earlier shot 12 build (sha256 07a314...) was not compared, so only the clip in use was the reference.
