# ElevenLabs redo1 report

Model eleven_v3, 1 generation per take, no retries. All 27 takes generated, downloaded and settled.

| take | voice | state | credits settled | file | duration s |
|---|---|---|---|---|---|
| f01s004-t02 | j5PhP1QJv2DvlhRv3mEv | generated, settled | 390 | audio/f01s004-t02.mp3 | 31.24 |
| f01s007-t02 | j5PhP1QJv2DvlhRv3mEv | generated, settled | 360 | audio/f01s007-t02.mp3 | 29.47 |
| f01s008-t02 | 713Bv3p3NNV0DJn7YgBo | generated, settled | 88 | audio/f01s008-t02.mp3 | 4.21 |
| f01s009-t04 | 713Bv3p3NNV0DJn7YgBo | generated, settled | 80 | audio/f01s009-t04.mp3 | 4.68 |
| f01s010-t02 | 2jEx4hVYePE2ZcBrZfqj | generated, settled | 57 | audio/f01s010-t02.mp3 | 3.79 |
| f01s010-t09 | j5PhP1QJv2DvlhRv3mEv | generated, settled | 362 | audio/f01s010-t09.mp3 | 29.31 |
| f01s010-t10 | 2jEx4hVYePE2ZcBrZfqj | generated, settled | 120 | audio/f01s010-t10.mp3 | 9.80 |
| f01s011-t02 | j5PhP1QJv2DvlhRv3mEv | generated, settled | 511 | audio/f01s011-t02.mp3 | 40.28 |
| f01s012-t01 | j5PhP1QJv2DvlhRv3mEv | generated, settled | 174 | audio/f01s012-t01.mp3 | 12.51 |
| f01s013-t01 | j5PhP1QJv2DvlhRv3mEv | generated, settled | 208 | audio/f01s013-t01.mp3 | 15.65 |
| f01s014-t01 | j5PhP1QJv2DvlhRv3mEv | generated, settled | 261 | audio/f01s014-t01.mp3 | 22.44 |
| f01s016-t01 | j5PhP1QJv2DvlhRv3mEv | generated, settled | 359 | audio/f01s016-t01.mp3 | 26.04 |
| f01s016-t02 | j5PhP1QJv2DvlhRv3mEv | generated, settled | 252 | audio/f01s016-t02.mp3 | 18.83 |
| f01s018-t04 | 2jEx4hVYePE2ZcBrZfqj | generated, settled | 91 | audio/f01s018-t04.mp3 | 7.39 |
| f01s018-t05 | j5PhP1QJv2DvlhRv3mEv | generated, settled | 233 | audio/f01s018-t05.mp3 | 18.52 |
| f01s019-t01 | j5PhP1QJv2DvlhRv3mEv | generated, settled | 381 | audio/f01s019-t01.mp3 | 28.60 |
| f01s020-t02 | 713Bv3p3NNV0DJn7YgBo | generated, settled | 27 | audio/f01s020-t02.mp3 | 2.27 |
| f01s020-t03 | j5PhP1QJv2DvlhRv3mEv | generated, settled | 393 | audio/f01s020-t03.mp3 | 27.72 |
| f01s021-t02 | j5PhP1QJv2DvlhRv3mEv | generated, settled | 245 | audio/f01s021-t02.mp3 | 19.41 |
| f01s022-t01 | j5PhP1QJv2DvlhRv3mEv | generated, settled | 356 | audio/f01s022-t01.mp3 | 25.97 |
| f01s023-t01 | j5PhP1QJv2DvlhRv3mEv | generated, settled | 441 | audio/f01s023-t01.mp3 | 35.00 |
| f01s024-t01 | j5PhP1QJv2DvlhRv3mEv | generated, settled | 497 | audio/f01s024-t01.mp3 | 43.81 |
| f01s025-t02 | j5PhP1QJv2DvlhRv3mEv | generated, settled | 290 | audio/f01s025-t02.mp3 | 24.11 |
| f01s026-t03 | j5PhP1QJv2DvlhRv3mEv | generated, settled | 177 | audio/f01s026-t03.mp3 | 13.17 |
| f01s027-t01 | j5PhP1QJv2DvlhRv3mEv | generated, settled | 345 | audio/f01s027-t01.mp3 | 28.03 |
| f01s027-t02 | j5PhP1QJv2DvlhRv3mEv | generated, settled | 482 | audio/f01s027-t02.mp3 | 37.49 |
| f01s028-t03 | j5PhP1QJv2DvlhRv3mEv | generated, settled | 384 | audio/f01s028-t03.mp3 | 33.23 |

Total credits settled: 7564 (cap 8,500).

Account usage character_count: start 20487; final 28051 (= 20487 + 7564), read 13:29 UTC, more than 2 min after the last generation. Intermediate reads: 21405 (after take 4), 23457 (after take 12); all exact matches.

Anomalies / notes:
- First usage read right after takes 1-4 showed 20487 (counter lag); caught up later to exactly +918. Those four takes (f01s004-t02, f01s007-t02, f01s008-t02, f01s009-t04) were settled with --usage-after 20487 and left as is. All other takes were settled with the real observed usage (23457 for takes 5-12, 28051 for takes 13-27).
- Every flow credit_costs value equalled the character count.
- The first pass of the second run skipped four takes by mistake (f01s016-t02, f01s018-t04, f01s018-t05, f01s019-t01); they were generated last, once each. No take was generated twice.
- Word timestamps in f01s009-t04/f01s008-t02/f01s014-t01 collapse near the end (several words share one timestamp); durations are plausible. Worth a listen.
