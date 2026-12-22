# Independent paper review: reference-sheet briefs, The Selfish Giant, shot f01s010-4

Reviewed: the sheets input v1 (19 briefs), the generation plan, the review criteria, the shot bible, root's eight rulings,
the film direction, the skill's sheet-lint rules and Wilde's text. This is a review of words, not of any picture.
`sheet-lint` on v1: 0 hard, 6 advice (beard wording on five Giant briefs; the boy's rear view).

## Verdict: APPROVE WITH THE FIXES IN sheets-in-v2.json

v2 runs 8 briefs (24 images in place of 57). KEEP 1, FIX 7, DROP 11, added 0. Negative prompts are unchanged.

## Ruling per brief

| Brief | Ruling | Reason |
|---|---|---|
| anchor-giant-primeopen | FIX | Sound design and costume; thumb side and finger gaps unstated. |
| anchor-giant-primekneel | DROP from this job | The shot's pose, but a fresh text seed will not keep this face and costume. Edit of the picked standing Giant. |
| anchor-giant-primefaceheld | DROP from this job | Expression of one face; edit. ("holding his breath" is not drawable.) |
| anchor-giant-primefacewonder | DROP from this job | Same; also "no broad smile" in a positive prompt names the fault. In the edit say "lips only slightly parted". |
| anchor-gianthand-palm | FIX | This is the finger-counting view. "side by side" invites fused fingers; thumb side unstated (palm up, pointing right: thumb at the bottom). |
| anchor-gianthand-back | FIX | Same; back of a right hand pointing right has the thumb at the top. |
| anchor-gianthand-cupped | DROP from this job | A pose of the same hand; edit of the picked shot-view hand. |
| anchor-gianthand-shotview | FIX | The one earlier try drew a left hand (thumb on the far side). State the handedness by both edges. |
| anchor-boy-plain | FIX | Faithful and dignified; add the face traits of the input candidate the criteria compare against. |
| anchor-boy-seated | DROP from this job | Identity-dependent state; edit of the picked boy. |
| anchor-boy-crying | DROP from this job | Same. |
| anchor-boy-rearquarter | DROP | sheet-lint: rear view asked, front view drawn on 16 of 16 (one title). The shot never needs it. |
| anchor-scale-kneel | DROP from this job | Two identities and exact ratios by text alone is unlikely to hold. Needed (shot bible need 2): edit from the picked Giant and boy. "no higher than the raised knee" would also allow a boy of knee height (about 1.45 m). |
| anchor-scale-palmstand | DROP | No beat has him standing on a level palm; the criteria ask for the seated boy. Fingers "behind him" contradicts the hand's direction. |
| anchor-scale-palmseat | FIX | v1 is geometrically incoherent: fingertips at the right, boy facing right, fingers "behind his back". Identity risk stays; an edit is the fallback. |
| anchor-linnet-default | KEEP | Correct spring male linnet; the red is limited to forehead and breast. |
| plate-corner-winter-day | FIX | "a little above the height of a small table" is within a 1.0 m child's reach, against Wilde's "too tiny" and the direction's 1.5 m bough. |
| plate-corner-blossom-day | DROP from this job | Text-to-image cannot keep the winter tree's geometry, which the criteria require. Edit of the picked winter plate. |
| plate-corner-buds-day | DROP from this job | Same. |

## Exact wording (FIX)

- anchor-giant-primeopen
  - replace: "both hands open with the palms turned towards the viewer and the fingers slightly spread, one thumb and four fingers on each hand"
    with: "both hands open with the palms turned towards the viewer and the fingers slightly spread with a clear gap between neighbouring fingers, each thumb on the outer side of its hand, away from his body, one thumb and four fingers on each hand"
- anchor-gianthand-palm
  - replace: "the hand held open and flat with the palm facing the viewer, the four fingers side by side pointing to the right and the thumb held apart from them, simple creases across the palm, on a plain pale background"
    with: "it is a right hand, held open and flat with the palm facing the viewer, the four fingers pointing to the right, spread with a clear gap between each finger, the little finger uppermost, and the thumb at the bottom of the hand, held well apart and pointing down and to the right, every fingertip and the whole hand inside the picture, simple creases across the palm, on a plain pale background"
- anchor-gianthand-back
  - replace: "the hand held open and flat with the back of the hand facing the viewer, knuckles and short square fingernails showing, the four fingers side by side pointing to the right and the thumb held apart from them, on a plain pale background"
    with: "it is a right hand, held open and flat with the back of the hand facing the viewer, knuckles and short square fingernails showing, the four fingers pointing to the right, spread with a clear gap between each finger, the little finger lowest, and the thumb at the top of the hand, held well apart and pointing up and to the right, every fingertip and the whole hand inside the picture, on a plain pale background"
- anchor-gianthand-shotview
  - replace: "the four fingers pointing to the right and a little towards the viewer, relaxed, slightly spread and slightly curved, the thumb lying apart on the near side, every fingertip in view"
    with: "it is a right hand: the four fingers point to the right and a little towards the viewer, relaxed, slightly curved, with a clear gap between each finger, the little finger on the far side, and the thumb at the lower side of the picture, nearest the viewer, lying apart and pointing down and to the right, the far edge of the hand being the little-finger edge, every fingertip and the whole hand inside the picture"
- anchor-boy-plain
  - replace: "fair curly hair, bare head, pale round cheeks,"
    with: "fair blond curly hair, bare head, round cheeks with a soft rosy blush, small dark eyes and a small button nose,"
- anchor-scale-palmseat
  - replace: "sitting in the palm, turned a little to the right, is a tiny"
    with: "sitting in the middle of the palm, turned to the right towards the fingertips and seen in three-quarter view from the front, with his knees drawn up and his feet on the base of the fingers, is a tiny"
  - replace: "fair curly hair, bare head, pale round cheeks,"
    with: "fair blond curly hair, bare head, round cheeks with a soft rosy blush, small dark eyes and a small button nose,"
  - replace: "his small hands in his lap. The four fingers curl gently upward behind his back, no higher than his shoulders, and the thumb curves up beside his knees; nothing covers his face or chest. The whole seated boy fits on the palm: seated, he is about two-thirds as tall as the hand is long. Plain pale background"
    with: "both small hands resting on his knees. The four fingers curl gently upward in front of his shins, reaching only as high as his knees, and the thumb rises beside his hip, a little apart from him; his face and chest are fully in view. The whole seated boy fits on the palm with room to spare: seated, he is about two-thirds as tall as the hand is long from wrist to fingertips. The whole hand and the whole boy are inside the picture. Plain pale background"
- plate-corner-winter-day
  - replace: "from the trunk one long bough reaches to the left towards the middle of the picture, bent down low, a little above the height of a small table,"
    with: "from the trunk one long thick bough reaches to the left as far as the middle of the picture, bent down low and running nearly level just above the middle height of the picture, about one and a half metres above the snow, with clear empty air between it and the snow,"
  - replace: "soft slate-blue winter light with no cast shadows"
    with: "flat, even, soft slate-blue winter light from the whole overcast sky"

## One conflict for root to settle

Ruling 8 and the criteria say the fingers are "able to curl behind him". The shot bible (beat 3) has the boy back onto the
hand from the fingertips and sit facing the tree, so the curled fingers are in front of his shins and the wrist is behind him.
v2 follows the shot, reading ruling 8 as a size requirement (finger length enough to curl round him). Root should say so to the
FV-1 reviewer before the pictures are judged, or the palm-seat sheet may be failed on that line.

## Subjects and coverage

Every subject of the shot has a brief in v1; none was added. White-gold-silver tree: correctly absent (scenes 14, 15).
No real person, brand or other film's design is named. The designs are generic; a picture check against existing
adaptations is still a picture-review matter. The boy is fully clothed and posed naturally.

## Image-conditioned edits after the text sheets (full precision only; a quantized edit cannot be frozen)

1. Winter plate to buds, then to pink-and-pearl blossom (same geometry; overlay check).
2. Picked standing Giant to kneeling, held-breath face, wonder face.
3. Picked shot-view hand to cupped receiving pose.
4. Picked boy to seated on the bough, and crying.
5. Picked Giant and boy to the kneel scale sheet; picked hand and boy to the palm seat if the text candidate drifts.

If the standing Giant or the boy drifts from the input candidates the criteria compare against (5134777a, 2e0eae51),
do not re-roll text seeds: edit those candidates (open the clasped hands; put the boy on a plain ground).
