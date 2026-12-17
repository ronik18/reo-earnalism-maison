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
