# Thakurda: second set of isolated repair clips (22 December 2026, maker's index)

**PROPOSED. Nothing is accepted.** The maker does not approve these. No model, no generation, no paid or network call; each
clip is one bicubic resampling of a rectangle of a still already in the title, made by `repair-tools/render_repairs.py`.
Format as the first set (1920x1080, 24 fps, H.264 crf 15, silent, 12 handle frames each side). Slots are j frames derived
from the `edf4a7cc` plans and are restated by the timeline owner on j; cut j was not available, so no join was seen.

Records: recipes (source, source sha256, two rectangles, slot) `repair-assets-20261222b.json`; output sha256
`repair-assets-20261222b.results.json`; checks `repair-assets-20261222b.checks.json` (every frame decoded and compared with
its still). Clips are in `repair-assets-20261222/clips/` (git-ignored; **not uploaded to the private store**, so they exist
only in this container until someone stores them).

Command (from this folder; needs numpy, opencv, ffmpeg):
`python3 repair-tools/render_repairs.py --recipes repair-assets-20261222b.json --root <title root> --out <folder>`

The maker looked at the slot-first and slot-last frame of each clip at 640 wide, not at every frame by eye. No hand is in
any clip's frame; the figure in W3 is very small and distant.

| Clip (THK-) | Row | j slot | What to check |
|---|---|---|---|
| F1-W1-lane, W2-elder, W3-mansion, W4-houses, W5-window | F1 (high) | 84-592 (00:03.5-00:24.7) | 0.5 s crossfades and cues 1-7 re-burned by the timeline owner; hook card and collage untouched; W1 is a lane with no person instead of the doorway the direction named (it holds small figures and a hand); W2 is soft (about 2.45x) |
| F5-S10-kusum-eyes | F5, F5-F (high) | 32828-32917 | replaces the rejected animated take; follow with K1 then K2a (both still proxy-source), never K2b (same still) |
| F6-S3-canon, F6-S8-canon, F6-S15-canon | F6 (high) | 38974-39038, 39638-39764, 40314-40448 | the companions the review requires with the canon pair: lay all five plus S4 and S5b together; S8 keeps the forehead drop and dark wrap (F6-N1) |
| RF-0824-elder-hookah | R-FACES (medium), 08:24 only | 12115-12188 | replaces the white-bearded profile; same still as F1-W2, F3-R and j scene 10 shot 1: judge the repetition |
| F3-R-speaker | F3-R (high) | 13895-14001 | **the direction recorded a hold on this slot**; this is the substitute it named, for the timeline owner to take or refuse; the voice and repetition questions stay |
| NB-s010-5, NB-s023-6, NB-s028-13 | N-BANDS (low, untested) | 13765-13894, 32510-32598, 40158-40196 | only if j shows bars; plan's camera move inside the picture rows (028-8 is covered by F6-S8) |

## Open rows not repaired here

- F6-G: the embrace needs a new picture (generation and spend).
- F6-N1: dress and room differ; needs a picture edit or the owner's acceptance.
- F7: needs the scene's score and voice stems and the cut (the other workstream).
- F4, F3-V, F3-B, L7/L8: native listener first.
- T1, T2, T2-V: pickups exist; native listener, then a re-cued splice on the timeline.
- F5-M: stems and the cut (the other workstream). F5's final K clips: j's own Kusum picture, not here.
- R-FACES at 02:24, 05:14, 05:42, 07:38: no truthful substitute without repeating one still further; needs matched pictures (generation).
- R-DRESS, V2-5: need new pictures. N-PAN: a change to cut rendering, seen only on a cut. F2-N1: already covered by the F2 pair.
