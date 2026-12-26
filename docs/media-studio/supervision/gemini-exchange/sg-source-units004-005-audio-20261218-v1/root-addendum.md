# Root's addendum to the review of The Selfish Giant units 004 and 005 (2026-12-18T12:15Z)

The model review beside this file is advisory. Two of its answers (the passage end and the unit boundary) disagree with the
sample boundaries in the timing record the packet cites. Root ran one free, deterministic measurement on the exact take
(sha256 9eeb4785…58220, 80.588 s) to see which side the audio supports: ffmpeg `silencedetect`, noise floor -38 dB, minimum
0.18 s. It measures energy, not words, so it cannot name a word; it can say where the speaker is silent.

| Silence from (s) | to (s) | length (s) |
|---|---|---|
| 30.867 | 32.468 | 1.601 |
| 35.235 | 36.044 | 0.808 |
| 38.630 | 39.397 | 0.767 |
| 41.536 | 42.799 | 1.263 |
| 46.006 | 46.695 | 0.689 |
| 48.831 | 49.540 | 0.709 |
| 56.339 | 56.606 | 0.267 |
| 57.477 | 58.865 | 1.388 |

Reading:

- The timing record puts the boundary between units 004 and 005 at 40.490 s. The take is not silent there: speech runs from
  39.397 s to 41.536 s, and the long pause that a sentence end would leave is 41.536 to 42.799 s. This agrees with the model
  (boundary inside the last words of the first sentence, natural pause about 41.3 to 42.2 s).
- The timing record ends unit 005 at 56.455 s. That lies in a 0.27 s gap; speech resumes at 56.606 s and runs to 57.477 s,
  followed by a 1.39 s pause. This agrees with the model (the last clause runs to about 57.8 s).
- The start of unit 004 at 31.665 s lies inside a silence (30.867 to 32.468 s), which is consistent.

Root's conclusion: two independent methods say the two later boundaries of the timing record are about one second early. The
sample boundaries, the durations built on them (8.825 s and 15.965 s) and anything hashed from them should be re-derived by a
word-level alignment of the take before the proof draft is frozen. This is a measurement for the workstream's owner, not a
verdict on the take: the model heard every script word, unaltered, and found no fault in the delivery.

Limits, as in the summary: advisory only; audio-only; not an acceptance of the scene, the film, the narration as a whole,
rights or release; no person has listened.
