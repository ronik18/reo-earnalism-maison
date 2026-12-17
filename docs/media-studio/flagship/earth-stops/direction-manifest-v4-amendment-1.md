# Shot plan v4, amendment 1: scale labels (root, 17 December 2026)

Plan v4 (`direction-manifest-v4.md`) is unchanged. This note adds to it. Reason: the independent review of the first eighteen
vector shots (`docs/media-studio/render/vector/evidence/review-tranche2-20261217.md`, defects D08, D15, D30 and kit finding K8)
found drawn lengths that do not match the quantity they stand for and carry no scale label, and the plan gave those shots no
such string, so the maker rightly invented none.

Rule added to the plan, for every vector shot:

1. A length, area or angle that stands for a quantity is drawn to scale wherever that can be read on a 1920 x 1080 frame.
2. Where it cannot (the quantity would be under about 4 px, or two objects would not fit one frame at true scale), the element
   carries one of these on-screen strings, placed next to the element it qualifies and visible as long as that element is:
   `not to scale`, `schematic, not to scale`, or for a magnified panel `zoomed`, with the true figure beside it.
3. The strings in rule 2 are allowed on screen in shots 12, 21, 25 and 62 from this amendment on, and in any later vector shot
   where rule 2 applies; each use is listed in the shot's spec notes. They add no number and no claim. They are qualifications
   of the kind the frozen contract's label note names ("schematic, not to scale"), so the contract is not touched.

Not changed: every figure, direction, case tag, sentence span and shot length; the strings the contract quotes; the plan's
numbers table. The plan checker (`check-manifest.py`) does not know these three strings; the vector lane's spec validator takes
them from this file.

## Two clarifications (root, 17 December 2026, 09:25Z)

Raised by the maker of the look proof on shots 21, 11 and 14.

1. "Any later vector shot" in rule 3 means any vector shot built or revised after this amendment, whatever its number. Shot 14
   therefore may carry `schematic, not to scale`; its spec notes list the use.
2. A counter that climbs to a plan figure may show the whole numbers on the way (shot 11: `1 x` up to `24 x`) only when each
   value shown is true of what is drawn in that same frame (in shot 11, the number of blocks of the short bar's length laid
   along the long bar so far). The value that stays on screen, and the only one held for the dwell time, is the plan's figure.
   A counter that is only an effect, with nothing drawn that it counts, is not allowed.

## Third clarification: the geometry of shot 21 (root, 17 December 2026, 09:36Z)

The independent look at the proof (`docs/media-studio/render/vector/evidence/review-look-proof-v1-20261217.md`, defect L01,
high) found that the shot as built contradicts the fact it shows: the mark began on the star line while the Sun already stood
at the exaggerated angle, so the mark passed the Sun early in the turn and Sun to Sun read as 360 degrees. Root checked the
geometry and agrees; the earlier review's note that the picture was correct (D14) is withdrawn. Plan row 21 says the mark
"needs more to face the Sun again", which requires that it faced the Sun at the start. So, with no new string or figure:

1. At the start the mark, the fixed star and the Sun lie on one line.
2. While the Earth turns once, the Earth advances along its orbit, drawn so the cause is visible (a faint orbit arc with the
   Earth moving along it, or the camera staying with the Earth while the arc and the Sun's direction move); the star's
   direction does not change. The Sun's direction ends the turn changed by the angle labelled `angle exaggerated`, in the
   direction of the spin.
3. `23 h 56 min` lands when the mark meets the star's direction again; the Sun line and `angle exaggerated` appear at the
   plan's cue; `24 h` lands when the mark meets the Sun's direction again.
