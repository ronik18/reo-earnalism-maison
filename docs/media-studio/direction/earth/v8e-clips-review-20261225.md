# Earth version 8: independent review of four redone clips (v8e)

Reviewer: an independent AI model (Claude Sonnet 5.6, a sub-agent) that made none of these clips. 25 December 2026.

**Verdict: all four ACCEPT AS CLIP.** These are clip verdicts only, not acceptance of a master.

**Compared with** the clips `master-v22/edl/edl-v22-master.json` uses (19 from `composite-master-v22c`; 22, 32 and 60
from `composite-master-v22b`), against the two send-back reviews, `contract-v18.json` and captions v7.6.

**Method.** All frames of new and replaced clips were decoded and compared by program. I looked at the first and last
frames, every half second, full-size frames and crops, a 390 px wide pass, and the cuts into the neighbouring shots.
The maker's `PROOF.md` and notes were not read, nor were the manifests.

**Technical, all four.** Decodes to the end with no error. Frame count (279, 302, 166, 306), 1920x1080, 24 fps,
H.264 High, yuv420p and the bt709 limited-range tags equal those of the replaced clip; neither has an audio stream.
No bright pixel under the top-right emblem (x 1736 to 1896, y 32 to 192) in any frame.

| Shot | sha256 of the new clip | Verdict | Reason |
|---|---|---|---|
| 19 | `6e419f5eef59f51cb16f27c404562c269037cba512443a6299baee39540317e9` | ACCEPT AS CLIP | The sphere no longer reads as another body: no pits, craters or bands. It is an even, mottled brown, close in colour and grain to the mantle walls of the cutaway it dissolves from, so beside "rock can flow" it reads as the rock inside. Better than the replaced tan, streaked clay ball. Outside the sphere the two clips differ only by encoding noise; text, arrows, dissolve and cuts are unchanged and unclipped. Limit: it is a plain sphere, at 390 px a dark brown disc, and on its own could be taken for a stone or cork ball; "relative to the land" still has no land drawn, as before. |
| 22 | `a6a35e380dd6e90a51a4dd7d2904b4fd9682287b34fce9735484817ea2156c43` | ACCEPT AS CLIP | The headline-kicker reading is gone. The cloud note sits 32 px under the corner chip, as its subline, and at least 60 px clear above "stop the turning" at the headline's highest; at 390 px the two are plainly separate. The headline sits about 30 px lower than in the replaced clip and meets nothing. The replaced clip had no cloud note; the new one adds it from the first frame. Rest unchanged. |
| 32 | `7d12d8c02752265320f4138dbdb7d953e5f9addad8eaa33597346214f9cf4872` | ACCEPT AS CLIP | All three faults answered: Moon and Earth occupy exactly the same pixels as in the replaced clip (true scale restored); the cloud note is off the "for scale only" row, at the right of the Moon's row, about 325 px clear of "about 29.5 days"; nothing is near the chip. Truthful, readable small at 390 px, not clipped. Minor, not blocking: the note is far from the globe it describes and its two lines are set tight. |
| 60 | `d6616b1d4f6731e2bf7fc14e0a3aa36399a15ea5f42d770c408a5803fb29ffb0` | ACCEPT AS CLIP | 2020 is no longer drawn taller than its value: it is a one-pixel brighter stretch on the zero line, so no height can be read from it. The group's divider now stands left of the 2020 tick (in the replaced clip it sat almost on it), so there are plainly six ticks and five hanging bars. The chart reads as before and the larger source line is clear of everything. Limit: the hairline is barely perceptible at full size and invisible at 390 px, so 2020 reads as "a year with no visible bar", which is about right at this scale; its sign (+0.005 ms) cannot be seen, and "slightly shorter" sits over the whole 2020 to 2025 range, as it did in the replaced clip. 2020 is not named on its own. |

**Not judged.** Nothing was watched in real time and nothing was heard, so motion at normal speed, judder and timing
against the voice are unjudged. The phone check is a 390 px downscale, not a device. No first-time viewer tested
whether shot 19's sphere reads as Earth's inside or how 2020 is read on shot 60; both are my own judgement. The
reference rows, the source ledger's values and the complete master are outside this review.
