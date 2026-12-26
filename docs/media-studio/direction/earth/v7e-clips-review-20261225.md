# Earth v7: shots 5 and 13 re-render, and the planet-size measure (25 December 2026)

Reviewer: independent AI review agent (made none of these clips)

Method: decoded frames of the clips and pixel measurements. Nothing was watched in real time and no sound was checked. This accepts clips only, not a master or the film.

| Shot | sha256 | Verdict |
|---|---|---|
| 5 | 56e286446668b8256f4f024514f4357c580c86e115fe53a0ced3224252403357 | ACCEPT AS CLIP |
| 13 | 0c3de82619e2eb03c22060f811404a997f80db73e2fb0ae8f345be8c82ca7aa4 | ACCEPT AS CLIP |

## Part 1: the two clips

- Labels on the sampled frames are whole and legible. None is over the emblem area (only the planet itself is there), and none is outside x96-1824, y54-1026.
- Zoom: the planet's edge moves steadily and slows into place, with no jump where the push ends (lower edge: shot 5, y 696 to 940; shot 13, y 715 to 950).
- Cuts: 4 to 5 is a hard cut from the three small globes to the large one and reads as the start of a new part. 12 to 13 keeps the "Case 1" tag in the same place. Both are acceptable.
- Ruling asked by shot 5's manifest: the large "Case 1" card straddles the planet edge, or is within 24 px of it, on the listed frames 0, 4, 8, 10, 12 and 16. My judgement: acceptable. The card is near opaque, its words read fully, and it lasts under a second.
- Shot 13's manifest declares nothing, but the corner "Case 1" tag also crosses the planet edge on frames 0 to 9. This is not declared and should be recorded. It does not hurt reading, for the same reason, and is accepted.

## Part 2: the measurement

Judged: the current tool (commit aa79be2e, with `disc_match`, `MATCH_MIN` 0.93). Its test file passes.

**Verdict: SOUND.**

- On frames of all six shots (36, 42, 43, 45, 46, 57) the coded disc is the planet on screen. A circle fitted separately to the pixels agrees within about 1 px in centre and radius (one thin-outline frame of shot 45: 1.6 px in radius). The blue sea outline and Moon ring lie outside it.
- The match test holds what it should. Right discs scored 0.952 to 0.999. A 6 px shift or 2 per cent scale error scored at most 0.912 (the code comment says 0.91). A 4.6 per cent error, the size needed to cross one third at radius 492, scored at most 0.84.
- Limits: the reference planet comes from the same render code, so the test shows that the pixels agree with the code, and errors of a few pixels can pass (too small to change a result here). The lowest passing score is shot 57's last frame (0.952, where the spin arrow is drawn on the planet).
- Results with the current tool: 36, 42, 43 and 57 whole. 45 counts no frames (planet 0.23 of the frame). 46 counts 93 of 115 frames, so not whole. 5 and 13 whole (lowest fill 0.349 and 0.368; a separate pixel fit gives 0.351 and 0.369 on their first frames).

### Other direction: shots already counted whole

The fitted circle (or the coded disc) was checked on three or more frames of every shot counted whole in the first record. **No counted shot was found where the true planet fills less than a third.** Not every frame was looked at.

- Shots 23 and 56 (horizon views): the fitted circle follows the top of the atmosphere glow, so the recorded fill (0.50 to 0.54) is too high. Below the surface line the planet still fills 0.44.
- Closest to the limit: 53 (0.342), 15 and 16 (0.345), 31 (0.349). Each is confirmed on the pixels.

## Total

4395 whole-shot frames before, plus shot 57 (82), shot 5 (103) and shot 13 (142) = **4722**. Needed: 4664. Margin: 58 frames, so losing any one of the three would fail the row.

This total adds clip measurements to the first master's record. The row is settled only by the full measure on the rebuilt master.
