# Ocean v2.9 private runoff inserts

Use cuts29/{50,51,53}.mp4 with matching JSON receipts. Keep v28 starts, durations, ambience and soundtrack. All three use source `footage`, speed 1 and overlay_generator `runoff29`. Replace the previous shot asset lists with the ones in the receipts. No shared plan was changed.

| Shot | Start frame | Frames | Asset | Offset (s) | Picture |
|---|---:|---:|---|---:|---|
| 50 | 8840 | 124 | 155139673 and 128703550 | 7 and 1 | Mist on a river for 83 frames, then 41 frames of rain in Japan. |
| 51 | 8964 | 180 | nps25-0 | 16 | Current flowing past roots and exposed soil. Different framing and time range from shot 55. |
| 53 | 9248 | 196 | nps14-0 | 0 | Camera follows falling water through a cleft in layered rock. Illustrates water contact at landscape scale. The chemical change itself is explained by text and narration. |

Keep 52 (sunlit soil rivulet) and 54 (canyon and ion release) unchanged. Keep “Today” in 50 and 51. Replace the entire 53 text list, including the old model tag, with

```json
[
  {"line":"Today","cap_px":41,"seconds":8.166666666666666,"words":1},
  {"line":"Weathering   /   Weak acid reacts with minerals","cap_px":40,"seconds":4.583333333333333,"words":7}
]
```

The second line begins on local frame 86, global 9334 (06:28.917). Text is baked in. Do not reapply overlays.

## Final source edit

All three shots now use native HD. The earlier pond crop was discarded. The two sources for 50 are Digitura (CC0) and Nesnad (CC BY, credited and linked in the description). Shots 51 and 53 use National Park Service footage from Grand Canyon. Receipts include the overlay and script digests. The Point Arena Creek credit remains for the other shot. Timing of the weathering line starts at 06:28.917.
