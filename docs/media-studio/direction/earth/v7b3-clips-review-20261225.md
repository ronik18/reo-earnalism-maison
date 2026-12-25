# Version 7, second pass: clip review, lane b, third round (25 December 2026)

Reviewer: an AI model that made none of these clips or their code, working from decoded frames; nothing was watched in real time or heard.

Independent review of seven rendered clips in `composite-master-v22b/`, by an AI model that made none of them.
**Nothing was watched in real time or heard.** Judged from file hashes, a full decode, frame counts, sampled frames and
pixel measurements, against contract v17 (scene and reference rows), the two earlier lane b reviews, lessons LR-052 to
LR-064, the version 7 word timing, the emblem area and title-safe (x 96 to 1824, y 54 to 1026). Frames are counted
inside the shot, at 24 frames per second. A clip verdict is not acceptance of the film.

All seven files match their expected sha256, decode with no error and have the frame count of their shot in the version
22 master EDL (22: 302, 23: 75, 28: 133, 32: 166, 34: 156, 35: 208, 56: 159).

| Shot | sha256 | Verdict |
|---|---|---|
| 22 | c9a54e29b55175498be18424599c49a56e5a560c94e15acaa7bf146b0b9a62d5 | SEND BACK |
| 23 | ce35dca8e212927ca66764bf39ab9c84afc85509c20e6b1e56230c02355dee97 | ACCEPT AS CLIP |
| 28 | 7e1235098560a0fddd55fb844e7e49ab0be53a919b163c6004734492ba2ffd52 | SEND BACK |
| 32 | 2c7872546d1cb03811656fa80ca06b7e37f18d94472baf9e01be186d407db377 | ACCEPT AS CLIP |
| 34 | 3496490f82fa2b86ac46a0d97ae905dde1a4545237cfb9cdce8864e0af6a95b6 | ACCEPT AS CLIP |
| 35 | 957d8d76812c97838261d2df5079e45535fcd498ae36c601f09797ce2bee5536 | ACCEPT AS CLIP |
| 56 | 751077b367d171904f44d5360f54434c31cebaefee3ee22e41183026bb8dbbb5 | ACCEPT AS CLIP |

## Sent back

### Shot 22: `fixed stars` leaves title-safe (LR-063)

The Sun fault of the last round is fixed: on frames 150 to 200 the disc stays about 15 px clear of the letters.

New fault: the label rides the slow push upward. Its ascenders are at y 54 on about frame 108, y 46 on frame 167 and
y 37 on about frame 232, so it is outside title-safe from about frame 109 until it fades (about 5.5 s), by up to 17 px.
It stays inside the picture and legible. Severity: medium.

Smallest fix: keep the label's top at y 55 or lower on every frame (do not let it ride the push), and draw the Sun disc
a few px smaller in radius, because holding the label down closes the gap to the disc to a few px. Check every frame
from 100 to 240 against both.

The rest holds: case tag, globe does not turn, lit side follows the marker, inset gone in time, long labels on their
words, meaning of the scene's items kept.

### Shot 28: `the Moon` dips below title-safe (LR-063)

On frames 70 to 72 the moving label's letters reach y 1027 to 1030, up to 4 px below the floor. Severity: low (about an
eighth of a second, fully inside the picture), but it breaks a measured rule.

Smallest fix: hold the label's baseline 5 px or more higher at the bottom of the ring and keep it off the Moon disc.

The rest holds: case tag, label beside the marker and clear of it on the sampled frames to frame 89, gone before
`about 27 days` (from frame 90, on its words), lap completes, nothing in the emblem area.

## Accepted clips

| Shot | Checked | Noted, not charged |
|---|---|---|
| 23 | Shortened view caption whole from frame 0 (same meaning as the scene's wording, per the contract's note on label text); cloud line; case tag; schematic inset; Sun arrow and `west`; nothing in the emblem area | `west` from frame 36, spoken at 62 (1.1 s early, as in the current cut); reading time short (medium, as in the proof review) |
| 32 | Case tag; Earth does not turn; Moon to scale with the day bar; `a year`; `about 12 x`; `using the Moon` on `Moon`; `for scale only` from frame 113 to the end; all text inside title-safe (only the globe's edge passes it) | Today's clouds on the case 3 globe, as in the current cut |
| 34 | `Today`; caption word for word on the sampled frames, never covered, cap height 32 px at full size (about 6.5 px at 390 px wide); inset clear of the limb and apart from the caption; `year-long day: not that picture` from frame 92; no `stars invented` or `not a photograph` credit; outside the overlay areas the frames match the version 14 build of this shot | `year` is spoken at 140, after its line shows (ruled in the proof review); the inset box opens a few frames before its second statement; reading time short (medium) |
| 35 | `Today`; featureless globe, no real geography; nine even bands, no edge at 30 or 60 degrees; no arrowheads on the streaks; turn arrow and `the planet's turning`; bands dim but stay; `change the rotation,` and `pattern changes` on their words; inside title-safe; emblem area clear | `schematic` appears from about frame 33 while the bands are up from frame 0 (ruled non-blocking in the proof review) |
| 56 | Same view caption, whole from frame 0; cloud line; case tag; both horizon statements; Sun arrow and `west`; year clock completes one lap | `west` about 0.8 s and `a year` about 1 s ahead of the voice; reading time short (medium) |

## Not checked here

- Row R-E8 beyond the clip: pixel identity on lossless frames, the defect pass for encode and source faults, the cuts
  33 to 34 and 34 to 35, sound with narration, the Gemini review and the rights evidence. None is passed by this review.
- Motion as a viewer sees it, and everything heard.
