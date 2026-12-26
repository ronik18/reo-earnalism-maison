# Look specification v1: information graphics of What Would Happen If Earth Stopped Rotating?

Written by root, 17 December 2026, after the independent review of the first eighteen vector shots
(`docs/media-studio/render/vector/evidence/review-tranche2-20261217.md`: 16 BELOW, 2 NEAR, 0 MEETS; "it looks like a slide
deck"). This is art direction for the makers and a checklist for the next independent review. It changes how the shots look and
move. It changes no word, number, label, case tag or shot length: those stay bound to plan v4, the frozen contract and the
measured timing. Nothing here is built yet.

The owner's reference pack sets the standard and stays private. The attributes taken from it, by id: S01 (labels and causal arrows
that live inside an illustrated, layered picture), S02 (texture and data-informed motion), R01 to R06 (how the planet and its
atmosphere look). They are minimum benchmarks for those attributes, not pictures to copy.

## 1. The one idea

A diagram in this film is a picture of the thing, with the fact drawn on it. It is not a chart on a blank card. Wherever the
subject is the planet, the air, the sea, the Moon, the Sun or the sky, the base of the shot is a lit, shaded picture of that
subject, and the arrows, bars and labels are attached to it. A bar chart stands alone only when the fact is a pure ratio with no
object to draw it on, and then it is built as an object with depth, not as a flat rectangle.

## 2. Ground (what is behind every graphic)

No flat fill. Three grounds, each a moving plate, never a still frame:

| Ground | Use | What it is |
|---|---|---|
| G-orbit | sky, day length, Moon, tides, satellites, "Today" framing | a dark field with a soft, out-of-focus arc of the rendered Earth's limb and airglow low in the frame (from the Earth lane's own renders, blurred), sparse invented stars, the credit says "stars invented" as the plan already does |
| G-horizon | the ground, air and sea of Case 1 (shots 06, 09, 10, 14 and their kin) | a horizon scene in section: ground strip, sea surface, layered sky gradient with depth haze; the vector objects stand on it |
| G-deep | pure ratios and cards | a deep blue-black gradient, darker at the corners, with fine grain |

Each ground drifts or pushes slowly and continuously (1 to 3 per cent of frame over the shot) at a different rate from the
diagram layer, so there is parallax and no frame is static. The lower 14 per cent of the frame carries no required text: viewer
captions sit there.

## 3. Bodies

The Earth is never a flat disc: it is an inset cut from the Earth lane's rendered plates (same lighting family as the plate
shots), so a diagram shot and a plate shot look like one film. The Moon and the Sun are shaded spheres or glows marked as
schematic where the plan gives that label; no surface detail is invented for the Moon.

## 4. Type

| Role | Face | Size (cap height, share of frame height) | Use |
|---|---|---|---|
| Hero figure | Inter Display Bold, tabular figures | 9 to 11 per cent | the one number or phrase the viewer must keep; one per shot |
| Unit | Inter Medium at 0.55 of the figure, thin space before it | | never the same weight as the figure |
| Label | Inter Medium | at least 3.2 per cent | attached to its object by position or a leader line |
| Eyebrow | Inter SemiBold, letter-spaced capitals | 2.4 per cent | the section or shot title; it is an eyebrow, not a headline |
| Source and credit | Inter Regular | at least 2.4 per cent | readable at 480 x 270 |

Inter and Inter Display are under the SIL Open Font Licence 1.1; the font files used are recorded by sha256 in the rights ledger.
Numbers use tabular figures and a true minus sign. Superscripts are typeset, not faked.

## 5. Colour grammar (one meaning each)

Ink: warm off-white. Motion and direction: sky blue. Data at rest: a cool grey-blue. The takeaway: amber, once per shot. The Sun:
warm yellow, only for the Sun. Stopped or absent: a dim outline, never red. No colour carries two meanings in the film.

## 6. Light and depth (the finishing pass)

Every graphic is rendered as a transparent layer and finished by one deterministic compositor, the same for all shots:

1. ground plate (section 2), moving;
2. a soft shadow of the diagram layer (blur about 12 px, 35 per cent) so objects sit above the ground;
3. the diagram layer, its fills shaded top to bottom by about 8 per cent so bars and tiles are objects, not rectangles;
4. bloom from the bright strokes (two blurs, about 6 px and 18 px, added at about 18 and 10 per cent);
5. grain (about 1.5 per cent luma, changing every frame) and a corner vignette (about 12 per cent).

Figures above are starting values; the maker tunes them once on three shots, records them, and uses them for all.

## 7. Motion grammar

- The base picture is complete at frame 0. Only facts arrive on cue.
- A fact arrives by transformation from the thing it describes: a bar grows from its object while its figure counts up; a ratio
  is shown by the short bar repeating along the long one; a label travels along its arrow and settles at its end; one state turns
  into the next rather than cross-fading.
- The camera always moves and the move means something: a push toward the object under discussion, a pull back to show scale.
- Every required fact is fully visible for at least 1.5 s. At most one new element in any 0.4 s. Eases are smooth; nothing pops.
- Right is east in every shot. A strike-through, a tick or a cross is never used on words.

## 8. Truth rules that the look must not break

A length, area or angle that stands for a quantity is drawn to scale, or the shot carries the plan's own scale label; if the plan
gives no such label for a shot that needs one, the element is redrawn to scale or the shot is reported as blocked on a plan change.
Nothing is added that the script does not say: no surface detail, no weather, no debris, no people in danger. Every on-screen
string stays one the plan or the contract allows for that shot.

## 9. How it is judged

After the finishing pass an independent reviewer who did not build the shots compares actual frames and the moving shot, at full
size and at 480 x 270, against the attributes in the header. A shot must be NEAR or MEETS and carry no high defect to go into the
assembly. A BELOW shot is redone. Passing the kit's own tests is not a verdict.

## 10. Order of work

1. One compositor and the three grounds, proved on three shots that cover the three grounds (21 on G-orbit, 14 on G-horizon, 11
   on G-deep), then an independent look at those three before any other shot is finished.
2. The type system and colour grammar in the kit.
3. Earth insets once the Earth lane's round 3 plates are judged.
4. All remaining shots, then the full independent review.

## 11. After look proof v1 (root, 17 December 2026, 09:36Z)

The proof on shots 21, 11 and 14 was judged by an independent reviewer
(`docs/media-studio/render/vector/evidence/review-look-proof-v1-20261217.md`): 21 NEAR, 11 and 14 BELOW, none usable as it is.
Its finding on the look is accepted and becomes a rule of this specification:

1. **The base picture decides the level, not the finishing pass.** Every diagram shot stands on a rendered, lit picture of its
   subject (the planet, a cut-away of it, the Moon, the sky), on which the marks are drawn. A gradient, a stripe pattern or an
   empty dark field is not a base picture. Flat vector marks on a synthetic ground are not rolled out to any further shot.
2. A shot that is a pure ratio or count still shows the thing counted (shot 11: the two speeds drawn on the planet), not bars
   on a field.
3. A layered or sectional subject (shot 14) is a curved, textured cut-away with motion in the material itself; arrows may stay
   as the key.
4. The ground must agree with the viewpoint: no edge-on limb under a view from above the pole.
5. The kit checks framing (tag box, title-safe area, caption zone) instead of leaving it to the hand-set camera, and uses one
   title role for all shots.

Order of work from here: a second proof on the same three shots under these rules, judged independently again; only a look
that reaches NEAR on all three with no high defect, and MEETS on at least one, is rolled out.
