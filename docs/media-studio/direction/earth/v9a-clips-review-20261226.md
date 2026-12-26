# Earth: independent review of seven rebuilt clips (v24a), 26 December 2026

Reviewer: an independent AI model (Claude), not a person. It made none of these clips and opened no PROOF.md, maker's notes or maker's clip scripts before judging.

Compared: each new clip with the clip in use (`master-v23/edl/edl-v23-master.json`), against the lane A rows of `v9-fix-list-20261226.md`, the scene rows of `prove/contract-v19.json` and `captions/earth-stops-v7.6.en.srt`. Method: a per-frame difference of every frame of all seven pairs; by eye, sampled full-size and enlarged stills, reveal frames at steps of one to a few frames, frames at 390 px wide, and the frames either side of the cuts. **Nothing was watched in real time and nothing was heard.**

Paths are under `production/audiovisual/earth-stops/`.

| Shot | New clip | sha256 | Verdict | Reason |
|---|---|---|---|---|
| 01 | media/composite-master-v24a/shot-01.mov | 0b4399517fe90680e8870818e34902801acd047558b064c7081affca84900032 | ACCEPT AS CLIP | Title whole and white from frame 0 (in use: faint, full by frame 6). From frame 5 the picture is the clip in use, bar a few stray pixels. Readable at 390 px. |
| 05 | media/composite-master-v24a/shot-05.mov | 935b7fdee4f5b12a08bfeea518cccb55b76907a8383297d21c3933da84b3cf48 | ACCEPT AS CLIP | The label itself is fixed (white, solid outlined pill, readable at 390 px). **New fault at the cut to shot 06 (37.50 s):** shot 06, unchanged, still opens with the old label. The words shrink from about 442 to 338 px wide, lose the solid pill and outline, move a few pixels, then fade (gone by shot 06 frame 10). In the clips in use the two sides match. Smallest correction: rebuild shot 06's first ten frames with shot 05's new label and the same fade; shot 05 needs no change and the two go in together. |
| 10 | media/diagram-master-v24a/shot-10-finished.mp4 | cff97f2cf202600552b02573687a16469bd4a01fa40c3fa31df56935dd91bd4c | ACCEPT AS CLIP | Source line about a tenth larger, readable, inside the empty space. The wind label and source now arrive with "more than 4x" (about frames 68 to 76; in use about 86 to 92), and the 100 m/s bar grows from frame 72 (in use about 91). Same words. The block ends about 1 px below y 929. |
| 11 | media/diagram-master-v24a/shot-11-finished.mp4 | b35ec68242d949cd317df924523192847b222736f847b567af42710c2497ff8c | ACCEPT AS CLIP | The label is there from frame 0 with its square (in use: the square glows alone until about 2 s before the end). Readable at 390 px. See ruling 3 on y 929. |
| 12 | media/diagram-master-v24a/shot-12-finished.mp4 | 07a314ee5f0a982a2155f73d104a0f8072e7dc1061144ae5511d68d29fc7890e | ACCEPT AS CLIP | Only frames 139 to 165 differ beyond a few pixels. The new ending is better than the cut in use (ruling 2). Two low notes there. |
| 17 | media/diagram-master-v24a/shot-17-finished.mp4 | e5f494c240af1c1a8b559cfa7941c13c02ea1362645d59ff7bd3fa22a7d27da9 | ACCEPT AS CLIP | "centrifugal force" arrives with the two equator arrows, leader to the right one, readable at 390 px. "600 million years ago" arrives as its line starts. Low note in ruling 4. |
| 19 | media/composite-master-v24a/shot-19-finished.mp4 | 3dcaff87fac2122e996e18e22a775e38725ca4ccb07931d70f37f0cde4251d22 | ACCEPT AS CLIP | Inset now reads as the film's cut-away (mantle, liquid outer core, solid inner core); each text block arrives whole. See ruling 5. |

Shot 05: I sent it back first because shot 06 still opened on the old, smaller label, so the words jumped at the cut; I accept it now with shot 06 rebuilt (`media/composite-master-v24a/shot-06-finished.mp4`, sha256 040d909cc1b0f9707c239e9d5330cdc3dc43508695da2a91377f105b7fc332ca): the label matches across the cut and fades out by shot 06 frame 10. This supersedes the fault noted in the row and under Joins.

## Rulings

1. **Shot 01, title whole from frame 0: acceptable.** The opening's row asks for the title over the turning Earth, shrinking to a question bar that stays until the stop. It does. No row asks for a fade-in, and frame 0 is the film's first frame, so nothing pops. The later shrink into the boxed bar (about frames 65 to 67) is as in the clip in use.
2. **Shot 12, last 28 frames: better than the cut in use.** The globe grows smoothly and dims, and its outline at the last frame nearly matches shot 13's first (lower and right limb within a few pixels, radius within about 4 per cent), in place of a jump of roughly 2.3 times. It is still a cut, not a morph: the view changes from over the north pole to equatorial Africa and the Atlantic, and there is a short dip in brightness before shot 13 fades up. The globe passing behind the weight bar leaves bar, label and box legible. Low notes: (a) the contact dot and leader fade out at frames 143 to 148 but "ground held still" stays bright, pointing at nothing, for about 0.75 s; fading the words with their leader would tidy it; (b) for about 0.9 s the bar's left end lies over mid-latitude North America, not the equator. Neither is worse than the cut it replaces.
3. **Neither is a reason to send back.** Shot 12's zoom box shows its heading and an empty ruler from frame 71 to 101 (about 3.0 to 4.2 s) in the clip in use too: no pixel differs before frame 139. Shot 11's label runs from about y 876 to 1023, its second line below y 929; the clip in use had it in the same place from about frame 108 to the end. What changes is that it is there for the whole shot, so viewers' captions can sit over it for longer. "24x" is also below y 929, as before.
4. **Shot 17: acceptable.** One label serves the pair of arrows and matches what is spoken. "600 million years ago" no longer lags its line. Low note: once the curved rotation arrow over the pole appears, the label sits level with it and could for a moment be read as naming it; the leader settles it.
5. **Shot 19's inset: accurate as a schematic and consistent with the narration.** The inner and outer core radii are about 0.19 and 0.56 of the rock's, close to the real proportions; crust is not drawn separately and the sea is far thicker than life, covered by "not to scale". The rock stays slightly wider than tall ("faster than rock can flow"), while the sea heaps at the equator and then moves toward the poles, "relative to the land". The sea's final outline, taller than wide, is an exaggeration carried over unchanged from the clip in use. The cross-fade from shot 18's cut-away (about frames 8 to 16) doubles the two drawings briefly, as the clip in use did.
6. **On-screen words.** New: "centrifugal force" only (shot 17), which is spoken. Shots 01, 05, 10, 11 and 19 show words already in the clips in use, earlier, bigger or whole. Shot 12 adds none. No new figure, fact or agency name.

## Joins

Frames either side of the cuts at shots 01/02, 04/05, 05/06, 09/10, 10/11, 11/12, 12/13, 16/17, 17/18, 18/19 and 19/20 were looked at. The one new fault is 05/06.

## Not judged

- Motion in real time, smoothness as played, and anything heard: sound, narration sync (timings are read from the subtitle file only) and music.
- Every frame by eye: all frames were compared by program, a sample was looked at.
- The assembled master, viewers' captions laid over the picture, the watermark (not in these clips) and compression after a platform upload.
- The panel of shot 12 as a whole (the owner has accepted it), the measured R-D4 planet share, reference-quality rows and pass marks.
- The facts behind the labels were not checked again against their sources.
