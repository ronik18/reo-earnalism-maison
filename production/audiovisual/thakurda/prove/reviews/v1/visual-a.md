# visual-a: picture inspection, 0:00 to 14:16 of the Thakurda film

Reviewer: visual-a (independent, did not make the film). Machine-readable findings: `<review folder>/review/visual-a.json`.

## What was looked at

| Material | Count |
|---|---|
| Full frames `full/f-0001.jpg` to `f-0107.jpg` (one per 8 s) | 107, every one opened |
| Contact-sheet tiles `sheets/sheet-001` to `018` (one per 4 s) | 216 |
| Supplied motion samples `seq/seq-0095`, `seq-0300`, `seq-0610` | 36 frames |
| Motion probes I cut from the supplied master (hand regions at 361, 487, 594, 681, 785 s) | 66 frames |
| Total frames seen | 425 |

Not inspected: audio, story, hook, originality, platform fit, the ending, everything after 14:16, most frames between samples, anything hidden behind a caption, and the owner's known-issues list of 14 December (not supplied to me).

Time note: the stamp on each full frame runs about 4 seconds behind the caption file. A frame stamped 8:08 shows master time about 8:12. All times below are stamped times.

## Verdict in one paragraph

The picture fails every requirement I was given. 18 of the 107 sampled frames have no defect of their own; 89 have at least one. The dominant fault is not a handful of bad frames but the absence of any locked design: the three things a viewer needs to stay constant (who Kailas Babu is, what decade and city this is, what the drawing style is) change from shot to shot. Captions are the one consistently sound element.

## Running character descriptions

**Kailas Babu, as first introduced at 1:44 (`f-0014`)**: old man, wild full white hair, heavy white walrus moustache, clean chin, brown skin, yellow shirt under a green vest with an orange shawl, white dhuti. This is the only description I could use as a baseline, and it holds for three frames in fourteen minutes (1:44, 3:52, 9:28).

**Narrator, as first clearly shown at 3:12 (`f-0025`)**: young man, round face, black handlebar moustache, black hair, cream kurta.

**Kusum**: does not appear in this span. The captions first name her after 14:16. The woman with a stringed instrument at 14:08 is the narrator's imagined ideal bride, not Kusum. Her consistency is not assessable here.

**The friend in the tall hat (false Lieutenant-Governor)**: clean-shaven with sideburns, grey-green coat, red shawl at 0:00; full black beard in the title-card panel at 0:24.

**Servant**: dark, grey hair, black brows, bare chest, brown wrap at 8:48; bearded, white wrap, pointed ears, 3D-rendered at 8:56.

## Identity variants

### Kailas Babu: 11 feature-families, about 25 distinct drawings

| # | Look | Frames (stamped time) |
|---|---|---|
| A | Clean-shaven old men of the hook, themselves different men: bald and big-nosed; full white hair; dark with white turban; bare-chested with beard and goblet | `f-0001` 0:00, `f-0002` 0:08, `f-0003` 0:16, sheet-001 tile 0:12 |
| B | Full white hair, moustache only (baseline) | `f-0014` 1:44, `f-0030` 3:52, `f-0072` 9:28 |
| C | Moustache plus goatee | `f-0019` 2:24, `f-0065` 8:32 (pale, blue-eyed), `f-0086` 11:20 |
| D | Bald, white moustache | `f-0041` 5:20, `f-0043` 5:36, `f-0049` 6:24, `f-0050` 6:32, `f-0056` 7:20, `f-0060` 7:52, `f-0064` 8:24 |
| E | Full grey hair and full beard, realistic | title card `f-0004` 0:24, `f-0044` 5:44, `f-0101` 13:20 |
| F | Black eyebrows, short white beard | `f-0052` 6:48, `f-0058` 7:36, `f-0062` 8:08, `f-0071` 9:20, `f-0073` 9:36 |
| G | Gold-rimmed glasses, moustache | `f-0047` 6:08 |
| H | Long-bearded sage with glasses | `f-0078` 10:16 |
| I | Dark brows, white moustache, clean chin (once in a purple cap) | `f-0082` 10:48, `f-0085` 11:12, `f-0089` 11:44 |
| J | Thin pale man in Western blazer or three-piece suit | `f-0070` 9:12, `f-0088` 11:36 |
| K | Stubble and garland | `f-0040` 5:12 |

Worst run: 8:08 to 8:32 on `sheets/sheet-011.jpg`, where he changes every 4 seconds (black-brow beard, grey beard in a dark vest, bald with moustache, bearded profile with a thin white pipe, bald in a T-shirt, pale with goatee).

His clothes are no steadier: kurta, Western grey suit jacket (5:36), white blazer (6:08, 9:12), cream blazer (6:32), khaki pocketed shirt with pens (9:20), crew-neck T-shirt (8:24), belted robe (8:32), three-piece suit (11:36). The story depends on him being poor but immaculately and traditionally dressed; the picture never settles on that.

### Narrator: 6 renderings

| # | Look | Frames |
|---|---|---|
| N1 | Round face, handlebar moustache, cream kurta | `f-0025` 3:12 |
| N2 | Bulging-eyed cartoon, blue collared shirt and waistcoat | `f-0029` 3:44 |
| N3 | Angular anime face, thin moustache, olive or teal shirt, green eyes | `f-0083` 10:56, `f-0098` 12:56 |
| N4 | Softer face, cream kurta | `f-0099` 13:04 |
| N5 | Quiff, yellow modern shirt | `f-0100` 13:12, `f-0106` 14:00, `f-0107` 14:08 |
| N6 | Clean-shaven boy with diploma, then in a white robe | `f-0102` 13:28, `f-0104` 13:44 |

N3, N4 and N5 are three consecutive shots. N6 is plainly a different and much younger person. A seventh candidate, the grey-haired old man at 3:04 (`f-0024`), may be the narrator's father; it is ambiguous on screen. The sheet adds a curled Dali-style moustache at 14:16.

### Kusum: 0 seen (not assessable in this span)

## Defect patterns

Counts are rows in the JSON (106 rows: 5 critical, 44 high, 51 medium, 6 low).

**1. No character lock (6 identity rows, 3 critical).** Every shot appears to have been generated on its own from a text description. Nothing ties the face, hair, beard, skin tone or clothes of one shot to the next. Probable cause: no reference sheet or identity conditioning for the principals, and no step that compares each accepted shot against a model sheet.

**2. The wrong century and the wrong continent (60 period rows, 31 high).** Electricity is everywhere in a story set before Calcutta homes had it: a bare bulb (12:48), switch plates (0:32, 5:52), power lines and utility poles (4:32, 6:00, 10:24, 14:00), fabric-shaded table lamps in most interiors. There are electronics (a CRT-like console at 3:20, a flat-panel monitor in the bank at 3:36), a radiator (8:08), an AC-like box and TV antenna (10:24), modern furniture (4:56, 6:40, 7:36), and modern dress (T-shirts, pocketed shirts with pens, suits). The geography drifts too: a European rooftop skyline with church crosses captioned as Calcutta (10:08), Mediterranean and Prague-like lanes (2:40, 5:04, 9:44), Rajasthani turbans (5:12), a kimono with Chinese lanterns (1:20), East-Asian folding fans (0:48, 9:36), Middle-Eastern shisha pipes in place of a Bengali hookah (0:32, 7:28, 8:16). Probable cause: prompts that said "old" or "vintage" and let the model fill in its own defaults, with no period checklist applied to the results.

**3. No house style (2 style rows, 1 high).** Flat cel cartoon, big-eyed caricature, anime, semi-realistic comic, painterly and photoreal 3D alternate. Photoreal renders alone are 11 of 107 frames. Probable cause: several models or checkpoints, no shared style reference, no style gate on the cut.

**4. Hands (15 anatomy rows, 1 critical, 5 high).** Melted hands at 8:08, seven-plus fingers at 9:36, fused lumps at 3:12, 3:52, 9:12, possible extra hands at 6:32, three-fingered hand in the first frame of the film. Many hands sit under the caption strip, where they are both hidden from the viewer and, I suspect, from whoever checked the shots. Also a blank white eye on a child (5:20) and scale errors (a miniature child at 2:24, a hunter with a rifle three times his height at 12:16).

**5. Motion (1 critical row).** The melted hands at 8:08 are a live morph: on the master, at about 8:12 to 8:13, the hands erupt into a smear for roughly one second before the cut. The three supplied motion samples and my four other probes are free of morphing; most shots are near-static images with small movement. Only eight short windows were seen in motion, so the rest is not assessable.

**6. Stray lettering (7 rows, 4 high).** "EAN..." on a cloth hem (1:04), "BRAUM, HAR." on a wall note (7:20), pseudo-text signboards (10:32, 14:00), pseudo-text certificates (3:12). Probable cause: image-model text artefacts with no lettering scan.

**7. Overlays.** The channel logo sits on a grey haze rectangle that shows on every dark shot from 0:32 onward, alternates between two versions (with and without the tagline), and lands on a principal's head or hand at 5:44, 10:48, 11:20 and 11:36. Rain is laid over interior shots (10:16 and neighbours), so it rains inside the room. One frame carries a black band along the bottom (4:40). Probable cause: overlays applied per render batch at fixed positions, without checking them against the picture underneath.

**8. Captions (sound).** Burned-in Bengali captions are legible, stay inside the frame and never cover a face in any frame I saw. Their accuracy against the audio was not checked.

## Requirements

| Requirement | Result | Basis |
|---|---|---|
| R-VIS-01 anatomy | FAIL | 1 critical, 5 high open |
| R-VIS-02 stray lettering, modern objects, glows | FAIL | 4 high lettering; modern objects or wires in 30+ frames |
| R-VIS-03 style | FAIL | photoreal alone about 10% against a 5% limit; no baseline style |
| R-FACT-02 period | FAIL | 31 high period defects open |
| R-CONS-01 principal identity | FAIL | Kailas 11 variants, narrator 6; Kusum not in span |
| R-CONS-02 continuity | FAIL | rain indoors; hand colour change; no place recurs recognisably |
| R-ANIM-01 motion | FAIL | 1 critical morph confirmed; most takes not seen in motion |

Rejection criteria X-01 (open critical defect) and X-08 (principal visibly a different person) are both met on the picture alone. X-09 could not be checked.

## Scores (0 to 10, 5 = ordinary professional work)

Visual 2. Fact (period) 2. Animation 3. Accessibility 6 (captions only). All others not scored: not inspected.

## Clean frames (18)

`f-0006, 0015, 0018, 0020, 0031, 0037, 0042, 0048, 0053, 0054, 0061, 0066, 0069, 0087, 0092, 0095, 0096, 0105`. "Clean" means no defect of the frame's own; the logo haze and the style mix still apply to them.
