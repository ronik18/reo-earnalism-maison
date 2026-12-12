# Kabuliwala: look development from the owner's reference still

**Status: DRAFT, zero spend.** Written 12 Dec 2026 by root. Nothing here is approved. The owner's own choices are
listed at the end.

## The reference, and how it is used

On 12 Dec 2026 the owner shared one illustration as the quality bar: *"Assume I took a still for reference sample and
I want the characters and the film motions to continue maintaining the quality equivalently. Remember, this is just a
reference for you. Do not simply copy it. Read, analyze, understand and create."*

- **What it is.** 1098×626 webp, sha256 `e24dd12d2638d6b3aa2256e131d3ee7c44d941a8e0bb36db4e5f47e8df5e5b80`. It shows an
  Afghan fruit seller in a turban offering a handful of dried fruit to a small girl, on a sunlit colonial street.
- **Who owns it.** It is a third party's illustration and carries a school's logo, so it is **not committed and not
  used as a generation input** (no ingredient, no reference image, no img2img, no style transfer, no edit source).
  It stays in the session scratchpad.
- **How it is used.** Only through the written analysis below. Every Kabuliwala picture is made from Tagore's text,
  the world bible and the house style.

## 1. What makes the reference work

These are the qualities to match. Each line becomes a check in §6.

| # | Quality | What the reference does |
|---|---|---|
| Q1 | **The beat is a gesture between two people** | The whole frame leads to one action: the open palm of fruit, held between the two faces. The eye travels face → hands → face. |
| Q2 | **The eye-lines meet** | The man bends from the waist and neck to meet the child's look. She looks up, and the eye contact carries the warmth. |
| Q3 | **Faces act** | The child's delight is in her brows, cheeks and open mouth. His kindness is in the crow's-feet, the cheek lift and the smile showing under his beard. Each expression reads at thumbnail size. |
| Q4 | **Hands are clean and specific** | Five fingers on each hand. Her fingertips pinch, his palm cups, his other fist grips the sack strap. Each hand does one legible thing. |
| Q5 | **Costume has weight and wear** | The turban has wound, layered folds. The waistcoat is over a long shirt, the shawl drapes, and the sack sags with visible contents. The fabric folds follow the pose. |
| Q6 | **Light is one directional, warm sun** | Warm sun comes from the upper left. Skin is warm on the lit side and cooler in the shade, with soft cast shadows on the ground and dappled leaf shadow in the foreground. |
| Q7 | **Depth in three planes** | A tree trunk frames the foreground, the two figures fill the middle ground, and the street recedes behind. A small passer-by gives the lane life. Atmospheric haze lifts the far values. |
| Q8 | **Detail where the story is, rest where it isn't** | The faces, hands, fruit and turban are detailed. The background is loose and lower in contrast, so the eye is never pulled away. |
| Q9 | **A warm, limited palette** | Ochre, cream, terracotta and faded green. One saturated accent marks the child as the bright point of the frame. |
| Q10 | **A painted surface** | Soft wet-edged washes, paper texture and loose line. *This is a medium choice: see §2 and owner question O1.* |

## 2. What we do not take

| From the reference | Kabuliwala instead | Why |
|---|---|---|
| The composition (child left, standing man right, fruit centre, tree at left) | Our staging comes from Tagore's beats (§4). The fruit-giving beat in the text (f01s007, f01s009) has Rahamat **seated on the ground below Mini on the door bench**. | The text stages it differently, and copying the frame would be a copy. |
| A child with curly brown hair, a European frock and a red bow | Mini as the bible draws her: a Bengali five-year-old with two short plaits tied in red thread and a small marigold-yellow cotton sari with a red border. She heaps the dried fruit in **the end of her sari** (f01s007). | The reference's child does not read as a Bengali girl of the 1890s. The sari end is in the text. |
| Fingertips almost touching his palm | A clear gap. He holds the fruit out, or tips it into the sari end she holds open. | `depiction_rules` and `review_list` keep Rahamat and Mini from touching. |
| Green shutters, a gas lamp on a post | Louvred shutters in muted ochre and brown, and kerosene lamps on wall brackets | `period-lexicons.json` bengal-1880s flags both terms. `lookbook-check` and `job stills` refuse them. |
| A plain beige sack | Rahamat's striped brown-and-ochre woven jhuli on a strap over his **left** shoulder | The bible's prop line keeps one bag design for the whole film. |
| A wide colonial street with balconies and a cyclist | The narrator's narrow North Calcutta brick lane: two-storey lime-plastered houses, flat roofs with parapets, the arched street door and the wooden bench | `locations.lane` and `locations.street_door` |
| The logo and any lettering | A clean frame | House style; `review_list`. |
| Watercolour as a medium | Kept as an **owner choice** (O1). The default stays the house style: 2D animated feature-film illustration, soft cel shading and painterly backgrounds. | The house style is the owner's decision of 24 Nov 2026. `HOUSE_STYLE` refuses "watercolour" in prompts. |

Q1 to Q9 are not tied to watercolour. They are direction, acting, light, depth and detail, and they apply in either
medium.

## 3. Art direction for Kabuliwala

### 3.1 The look, inside the house style

- **Line:** a confident, slightly warm-brown contour line instead of black. Heavier on the silhouette and lighter on
  inner folds, so the figure holds its outline when the camera or the figure moves (see the Thakurda lesson on outline
  loss in motion, §5).
- **Shading:** two-tone soft cel on figures (a lit tone and a shade tone, with one soft gradient on faces), and fully
  painterly backgrounds.
- **Planes:** every establishing and two-shot frame is built in three planes (Q7): a foreground framing element
  chosen from the place's own objects, the action in the middle ground, and the lane or room receding behind.

  | Place | Foreground element |
  |---|---|
  | the study | the window bars or the shutter edge |
  | the lane | a doorframe edge |
  | the courtyard | the tulsi platform |

  These planes are what `depth` and the glide separate, so building them into the still is what makes parallax clean.
- **Background life:** the lane is never empty in daylight. One or two small, far-off, faceless passers-by (a water
  carrier, a man with an umbrella, a woman with a brass pot at the far end) appear, following the group-identity rule: at a distance
  only, with no faces and no anchors.

### 3.2 Light and palette by act

These follow the bible's `palette_and_light` and `light_by_time` (Q6, Q9).

| Act | Scenes | Light | Accent |
|---|---|---|---|
| Autumn friendship | f01s001–f01s013 | Low warm sun from the lane side, slanting through window bars into the study, which gives barred light patterns on the red-oxide floor. Soft leaf or parapet shadow on the bench. | Mini's marigold sari is the single saturated warm note in any frame she is in. |
| Evening visits | f01s014 | One kerosene lamp, amber against deep-blue dusk. Faces lit from one side only. | the lamp flame |
| The arrest | f01s015–f01s017 | Thin pale sun and blue-grey haze, low saturation, with the warm palette withdrawn | Mini's sari, still the warm note. It is the only warmth in the frame when she runs out calling him (f01s017). |
| Wedding morning | f01s019–f01s028 | Molten gold and wedding red, and the cream awning diffusing the light. Rahamat, now gaunt, stays in cooler shade until the handprint, when the light reaches him. | wedding red |
| Visions | f01s012, f01s024, f01s027 | Burnt red-brown and ochre with pale sky, dissolving in as an imagined layer | — |

### 3.3 Faces and hands (Q3, Q4)

- **Faces are drawn to act at thumbnail size.** Every close and medium prompt names **one** expression from the text:

  | Character | Expressions the text gives |
  |---|---|
  | Mini | laughing; suspicious behind her father's knee; delighted; shy, face turned away (as a bride) |
  | Rahamat | a big laugh with crow's-feet; a gentle smile; a steady hurt look; a faltering then a laugh |

  The eyes stay proportioned to age (house rule). The child's eyes are a little larger only as a child's are, never
  "large luminous" across the cast.
- **Each hand does one thing,** named in the prompt and visible:

  | Character | Hand actions |
  |---|---|
  | Rahamat | right palm cupped with fruit, left hand on the bag strap |
  | Mini | both hands holding the sari end open |
  | the narrator | dip pen in hand |

  A frame with a third, unexplained hand action is reworded or reframed. The hand gate checks every still that shows
  hands; the soot handprint must show exactly five small fingers.

### 3.4 Costume (Q5)

The character lines already fix the garments. These are the wear-and-weight details to put into each character's
anchor prompt:

| Character | Detail |
|---|---|
| Rahamat | a turban with several visible wound layers and a hanging end; a waistcoat with worn, softened edges; the bag visibly heavy and pulling its strap |
| Mini | a sari end tucked and slipping |
| the narrator | a shawl falling from one shoulder |

Each detail is written once in the anchor prompt and inherited by every later still through the edit route's
reference images, not re-described shot by shot (the T5 token limit).

## 4. Staging the key beats (our own frames, from the text)

| Scene | Beat | Staging |
|---|---|---|
| f01s004 | Mini at the window shouting "Kabuliwala!" | From inside the study, over Mini's shoulder, through the window bars. Rahamat is small in the bright lane, turning his head up. The bars give the planes. |
| f01s005 | Mini flees; Rahamat salaams | Low angle at child height in the doorway. Mini's back runs out of frame left while Rahamat, in the lane, lifts a hand in salaam, his smile half-puzzled. |
| f01s007 | On the bench by the door | **The inversion that makes this film its own:** Mini sits on the bench, chattering, with her feet not reaching the ground. The giant Rahamat sits cross-legged in the dust below her, his face tipped **up** to hers, laughing. She holds her sari end open while he tips raisins and almonds into it from his palm, with a gap between hands. Camera at Rahamat's eye level. |
| f01s009–f01s010 | The "father-in-law's house" joke | A two-shot in profile. Both laugh at the same moment: his head back, her hands over her mouth. |
| f01s017 | Mini runs out | Wide from the lane. Mini is a small marigold figure in the doorway, and Rahamat, bound between the constables, turns. His face is lit, the only warm light in the cold frame. |
| f01s021 | Rahamat returns | From the narrator's desk, looking up. Rahamat stands in the study door against the bright courtyard, half silhouetted (unrecognised), and the light finds his face only as he smiles. |
| f01s024–f01s025 | The handprint | An insert of his hands unfolding the creased paper on the writing table. Then the hand gate's most important frame: one small soot print, five fingers, soft edges. |
| f01s026 | Mini as a bride | A medium shot from the narrator's side of the room, as the depiction rules set. |

## 5. Motion: holding the still's quality once it moves

This draws on the Thakurda lessons: identity drift, hands breaking in motion, and outline loss.

1. **Motion comes from the text and is small.** One motivated motion per clip:
   - Rahamat's shoulders shaking with his laugh
   - Mini's plaits bouncing as she talks
   - the turban end lifting in a breeze
   - leaf shadow drifting on the bench
   - lamp flame flicker
   - the shawl settling

   Large limb travel (walking toward camera, reaching, running in close-up) goes to a wide or back view, where hands
   and faces are small.
2. **Each clip starts from a picked, gated still** (image-to-video). The clip must end on a frame that still passes the
   identity gate against the same anchor. A clip that drifts is re-taken or cut shorter at the last good frame
   (`cut_at`), never kept.
3. **Hands stay still while they are seen.** In a clip where hands are large in frame, the motion goes to the face,
   the cloth or the background, and the hands hold their pose. The fruit-into-sari beat is a dissolve between two
   stills (palm full → sari end full), not a generated pour.
4. **Camera moves come from the planes,** not generated camera motion: depth glides and slow push-ins on the
   three-plane stills (§3.1). Generated camera moves are used only on wides with no close hands.
5. **Line and texture are stable.** No per-frame shimmer of line or texture. Any surface texture is a single fixed
   overlay laid on in `film` across the whole frame, not generated per frame, so it never swims.
6. **Continuity:**
   - Rahamat's bag stays on his **left** shoulder in every shot of the autumn act.
   - Mini's sari colour, the plaits' red thread and the bangles hold in every shot.
   - The light direction stays the same within a scene: the lane side of the study.

   These are added to the scene's review list.

## 6. The quality bar: checks on anchors, stills and clips

Every anchor still and every picked still is scored 0–2 on each line. A still under **14/18**, or with a 0 on **A3**,
**A4** or **A7**, is not picked.

| # | Check (from Q1–Q9) |
|---|---|
| A1 | The beat's gesture is the clear focal point |
| A2 | The eye-lines connect, or the eye-line is clearly motivated |
| A3 | Each face shows the one expression the prompt names, legible at 168 px |
| A4 | Hands have five fingers each, each hand doing one legible thing, with no touching between Rahamat and Mini |
| A5 | Costume weight and wear; the bible garments exact |
| A6 | One directional light matching the scene's `light_by_time` |
| A7 | Three readable depth planes (wides and two-shots) or a clean separation of subject from background (close-ups) |
| A8 | Detail on the story, rest on the background; the background lower in contrast |
| A9 | Palette within the act's family; Mini's warm accent where she appears |

Clips are scored on A3, A4 and A6 on their **first, middle and last frames**, plus:

- **M1** identity holds against the anchor
- **M2** the outline holds, with no line loss or melting edge
- **M3** one motivated motion, with no unmotivated body or camera travel

Any 0 is a re-take or a `cut_at`. These checks feed `critique` and the lessons loop like Thakurda's.

## 7. Production order (each step priced and gated as usual)

1. **Owner:** approve the clearance and the rights file, then `eav init` → the title root. *(Until then, zero spend.)*
2. Move this bible into `specs/world-bible.json` with the §3 wording and run `lookbook-check`.
3. **Anchor stills:** 9 anchors × 4 candidates. Review against §6 and present a contact sheet. **The owner picks each
   anchor** (identity rests on these).
4. Run the stills through the edit route **with the picked anchors as reference images** (the Thakurda identity fix),
   not text alone. Gates: face, hand and identity. Score against §6 and pick.
5. Clips: Wan image-to-video under the §5 rules, with depth glides on three-plane stills. A hosted clip is used only
   for a beat whose motion Wan cannot hold (priced, and only within the title cap).
6. `film --shots`, then qc, critique, `film-score`, then the owner's review.

Spend follows `preproduction/estimate.md` within Kabuliwala's per-title cap. Moving from 3 to 4 anchor candidates adds
about 9 images (cents on the stills route).

## Owner choices

- **O1 Medium: decided by the owner, 12 Dec 2026: house style.** Owner's words: "Keep the house style, and I approve
  the Kabuliwala clearance." 2D feature-film illustration with painterly backgrounds, as §3.1 sets out; no watercolour
  exception and no style-pack or `HOUSE_STYLE` change.
- **O2 Clearance and rights file.** The owner approved the clearance in chat on 12 Dec 2026 (same words as O1). Gate G1
  still needs the owner's own `rights/source-rights.json`: the owner writes `basis`, `by`, `quote`, `at` and
  `input_sha256` (sources.md; Claude never fills them). Then `make ... --rights` opens the title root.
- **O3 decided by the owner, 12 Dec 2026: the text's age.** Asked to choose between drawing the bride at the text's age (about 13) or as "a young girl" with no age stated, the owner chose "Text's age (Recommended)". The decorous framing of `depiction_rules.mini_bride` stands: red sari end over her head, eyes lowered, medium shots from the narrator's side only, no ceremony, no groom, never glamorised.
- **O4** The anchor picks after step 3.
