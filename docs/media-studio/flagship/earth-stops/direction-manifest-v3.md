# Direction manifest v3 (PROPOSED, not approved): What Would Happen If Earth Stopped Rotating?

Status: PROPOSED by a worker on 17 December 2026, applying the principal's eleven decisions. NOT approved, not frozen, not reviewed since it was written. Revised from `direction-manifest-v2-proposed.md` (50 shots, a plan for the 1,376-word proposed script) after the independent review `review-manifest-v2.md` (Part 2: 2 high, 13 medium, 14 low findings); the finding-by-finding record is `review-manifest-v2-response.md`. It supersedes the v2 plan for script v7; `direction-manifest-draft.md` and v2 stay untouched. Shot numbers here are new (v3 shot 01 to 63); `contract-v1.json` still cites v2 shot numbers and must be re-pointed if v3 is adopted.

## Basis

- Text: `script-v7.md`, 1,393 spoken words, 75 tagged sentences, numbered S01 to S75 in the order of the file (one tagged line is one unit: S06 is the line "Case one. The ground stops, and only the ground."). It is the version the owner holds; no word is cut or changed here. Three sentences are split across two shots so that the picture changes where the words change: S29 after "west," (shots 23 and 24), S31 after "year" (shots 26 and 27) and S68 after "year," (shots 54 and 55). Every other shot boundary is a sentence end.
- Lanes: only what the two lanes can make today. The Blender Earth scene (`render/earth_scene.py`) gives a real day map, a cloud layer derived from data (never procedural), night lights from data, a scattering atmosphere, the Sun, WGS 84 flattening, west to east spin, and optional invented star points; it has no fluid simulation, no volumetric weather, no cutaway, no ground-level view and no Moon model. Manim gives vector animation and cards. A plate shot is a Blender plate with a Manim overlay (transparent background) composited over it in the edit; every Moon, bulge, orbit, ring, graticule, label and inset is overlay, drawn schematic and positioned from the plate's shot spec (camera basis), never by eye.
- Plates (decision 2). STILL plate: one rendered frame up to 3840 x 2160 with a slow 2D move (push, drift, reverse push) done in the edit. It is used only where nothing on the globe would visibly move within the shot (case three's stopped planet, the labels and diagrams over it) and never where the narration says air or sea moves or today's turning Earth is seen to turn. MOVING render: frames rendered with the globe turning, used only in shots 01, 02, 07, 57 (28.2 s in all, cap 45 s; list below).
- Visual modes for the 40 s rule: P (a rendered Earth plate, with or without overlay), V (Manim vector only), C (card). A change of mode ends a stretch. The stretch limit is tested at both speaking rates.
- Timing: speech at 150 words a minute (0.4 s a word) plus the explicit pauses below, inside the master together with the end card. The title is a title overlay in the first 3.0 s of shot 01 and takes no time of its own (narration starts at 0:00); if the owner wants a separate lead-in card, add its length to every total. The second timing column uses 140 words a minute for the speech (0.4286 s a word) with the same pauses and cards. Every cue below is tied to the word it illustrates, so cue times move with the voice; unspoken beats (marked [t]) keep their offset.
- Rule on numbers (R-A2): a number is on screen only if the narration says it or `sources.md` has it (row F-nn, P-nn or numbered calculation A2.n); the on-screen numbers and their rows are listed in the section 'On-screen numbers and their rows'. The latitude 66.56 degrees is A2.20 and appears only in the inset of shots 23 and 54.
- No generative shot (AD-19); no end-state map of land and sea anywhere (R-B2, X-FS-2); no fluid or weather picture of an answer where the script says nobody has modelled it (shots 13, 29, 40 are labelled 'not modelled' panels over plain plates).
- Case tags (decision 5): a persistent corner tag on every shot, exactly one of 'Case 1: the ground stops', 'Case 2: a slow fade', 'Case 3: no spin left' or 'Today'. The tag names the subject of the picture. Sentences that mix cases do not exist (R-A4); framing sentences take the tag of the picture they sit over. Every plate shot also carries a small persistent credit 'rendered from satellite data, not a live view or a photograph', and shots 26 and 27 carry the full label 'composite built from satellite data, not a live view'.

## Shot plan (63 shots), table 1: timing

Start and end are in the master (m:ss.s). Dur = speech at 150 words a minute + pause (+ the end card). Columns 140 give the same shot at 140 words a minute. Tier: A the planet or its limb is the subject and the overlay is a label or a small inset; B the overlay diagram dominates the frame. Words in each shot equal the span's words, in order.

| Shot | Span | Line (first words) | Words | Pause (s) | Dur 150 (s) | Start 150 | End 150 | Start 140 | End 140 | Mode | Plate kind | Plate or clip | Tier | Lane |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 01 | S01-S02 | Stand on the equator and you are ... | 24 | 0.0 | 9.6 | 0:00.0 | 0:09.6 | 0:00.0 | 0:10.3 | P | MOVING | MV-1 | A | earth-scene |
| 02 | S03 | Now imagine the ground stops dead and ... | 13 | 0.0 | 5.2 | 0:09.6 | 0:14.8 | 0:10.3 | 0:15.9 | P | MOVING | MV-1 | A | earth-scene |
| 03 | S04 | Precisely: stop Earth turning against the distant ... | 20 | 0.0 | 8.0 | 0:14.8 | 0:22.8 | 0:15.9 | 0:24.4 | P | STILL | PL-2 | A | earth-scene |
| 04 | S05 | Three cases: the solid ground stopping dead, ... | 18 | 1.5 | 8.7 | 0:22.8 | 0:31.5 | 0:24.4 | 0:33.6 | P | STILL | PL-2 | B | earth-scene |
| 05 | S06 | Case one. The ground stops, and only ... | 9 | 0.0 | 3.6 | 0:31.5 | 0:35.1 | 0:33.6 | 0:37.5 | P | STILL | PL-2 | A | earth-scene |
| 06 | S07 | Newton's first law says a body keeps ... | 30 | 0.0 | 12.0 | 0:35.1 | 0:47.1 | 0:37.5 | 0:50.4 | V | - | - | - | manim |
| 07 | S08 | Over the stopped ground they start out ... | 23 | 0.0 | 9.2 | 0:47.1 | 0:56.3 | 0:50.4 | 1:00.2 | P | MOVING | MV-2 | A | earth-scene |
| 08 | S09 | That speed shrinks with the cosine of ... | 22 | 0.0 | 8.8 | 0:56.3 | 1:05.1 | 1:00.2 | 1:09.6 | P | STILL | PL-3 | B | earth-scene |
| 09 | S10 | Anything not fastened down, a car, a ... | 21 | 0.0 | 8.4 | 1:05.1 | 1:13.5 | 1:09.6 | 1:18.6 | V | - | - | - | manim |
| 10 | S11-S12 | For scale, the equator's figure is more ... | 27 | 0.0 | 10.8 | 1:13.5 | 1:24.3 | 1:18.6 | 1:30.2 | V | - | - | - | manim |
| 11 | S13 | Nothing would be flung into space, because ... | 20 | 0.0 | 8.0 | 1:24.3 | 1:32.3 | 1:30.2 | 1:38.8 | V | - | - | - | manim |
| 12 | S14 | For anything held still on the stopped ... | 22 | 0.0 | 8.8 | 1:32.3 | 1:41.1 | 1:38.8 | 1:48.2 | V | - | - | - | manim |
| 13 | S15 | No model we could open says what ... | 19 | 0.0 | 7.6 | 1:41.1 | 1:48.7 | 1:48.2 | 1:56.4 | P | STILL | PL-2 | A | earth-scene |
| 14 | S16 | And the stop would not be final, ... | 33 | 1.5 | 14.7 | 1:48.7 | 2:03.4 | 1:56.4 | 2:12.0 | V | - | - | - | manim |
| 15 | S17 | Case two. Spin the planet down slowly ... | 15 | 0.0 | 6.0 | 2:03.4 | 2:09.4 | 2:12.0 | 2:18.4 | P | STILL | PL-4 | A | earth-scene |
| 16 | S18 | Earth is not a perfect sphere: its ... | 26 | 0.0 | 10.4 | 2:09.4 | 2:19.8 | 2:18.4 | 2:29.6 | P | STILL | PL-4 | B | earth-scene |
| 17 | S19-S20 | That bulge is due to the centrifugal ... | 28 | 0.0 | 11.2 | 2:19.8 | 2:31.0 | 2:29.6 | 2:41.6 | V | - | - | - | manim |
| 18 | S21-S22 | Rock in Earth's mantle can flow, so ... | 38 | 0.0 | 15.2 | 2:31.0 | 2:46.2 | 2:41.6 | 2:57.9 | P | STILL | PL-5 | B | earth-scene |
| 19 | S23 | Only a spin-down faster than rock can ... | 36 | 1.5 | 15.9 | 2:46.2 | 3:02.1 | 2:57.9 | 3:14.8 | P | STILL | PL-5 | B | earth-scene |
| 20 | S24 | Case three. Suppose the whole planet, core, ... | 15 | 1.0 | 7.0 | 3:02.1 | 3:09.1 | 3:14.8 | 3:22.2 | C | - | - | - | title-card |
| 21 | S25-S26 | First, the sky. Today one turn against ... | 24 | 0.0 | 9.6 | 3:09.1 | 3:18.7 | 3:22.2 | 3:32.5 | V | - | - | - | manim |
| 22 | S27-S28 | With no turning, the stars would stand ... | 38 | 0.0 | 15.2 | 3:18.7 | 3:33.9 | 3:32.5 | 3:48.8 | V | - | - | - | manim |
| 23 | S29:1-9 | So almost everywhere it would rise in ... | 9 | 0.0 | 3.6 | 3:33.9 | 3:37.5 | 3:48.8 | 3:52.6 | P | STILL | PL-7 | A | earth-scene |
| 24 | S29:10-21 | set in the east, and come back ... | 12 | 0.0 | 4.8 | 3:37.5 | 3:42.3 | 3:52.6 | 3:57.8 | P | STILL | PL-8 | A | earth-scene |
| 25 | S30 | Combine that same drift with today's spin, ... | 17 | 0.0 | 6.8 | 3:42.3 | 3:49.1 | 3:57.8 | 4:05.1 | V | - | - | - | manim |
| 26 | S31:1-14 | Almost anywhere you stood, the Sun would ... | 14 | 0.0 | 5.6 | 3:49.1 | 3:54.7 | 4:05.1 | 4:11.1 | P | STILL | PL-9 | A | earth-scene |
| 27 | S31:15-20 | and down for the other half. | 6 | 0.0 | 2.4 | 3:54.7 | 3:57.1 | 4:11.1 | 4:13.6 | P | STILL | PL-10 | A | earth-scene |
| 28 | S32 | The Moon would race ahead of the ... | 16 | 0.0 | 6.4 | 3:57.1 | 4:03.5 | 4:13.6 | 4:20.5 | V | - | - | - | manim |
| 29 | S33 | Nothing we could open tells us how ... | 15 | 0.0 | 6.0 | 4:03.5 | 4:09.5 | 4:20.5 | 4:26.9 | P | STILL | PL-6 | A | earth-scene |
| 30 | S34 | A real example of a long day ... | 41 | 0.0 | 16.4 | 4:09.5 | 4:25.9 | 4:26.9 | 4:44.5 | V | - | - | - | manim |
| 31 | S35 | Unlike the Moon, Earth has an atmosphere ... | 8 | 0.0 | 3.2 | 4:25.9 | 4:29.1 | 4:44.5 | 4:47.9 | P | STILL | PL-1 | A | earth-scene |
| 32 | S36-S37 | And its day would be about twelve ... | 23 | 1.0 | 10.2 | 4:29.1 | 4:39.3 | 4:47.9 | 4:58.8 | V | - | - | - | manim |
| 33 | S38-S39 | Next, the weather. NOAA's textbook picture, with ... | 32 | 0.0 | 12.8 | 4:39.3 | 4:52.1 | 4:58.8 | 5:12.5 | V | - | - | - | manim |
| 34 | S40 | That is a picture of a planet ... | 21 | 0.0 | 8.4 | 4:52.1 | 5:00.5 | 5:12.5 | 5:21.5 | P | STILL | PL-11 | A | earth-scene |
| 35 | S41 | Today's broad pattern of winds is fundamentally ... | 29 | 1.0 | 12.6 | 5:00.5 | 5:13.1 | 5:21.5 | 5:34.9 | P | STILL | PL-11 | A | earth-scene |
| 36 | S42-S43 | Then the magnetic field. You may have ... | 15 | 0.0 | 6.0 | 5:13.1 | 5:19.1 | 5:34.9 | 5:41.4 | P | STILL | PL-6 | A | earth-scene |
| 37 | S44-S45 | NASA says Earth's rapid rotation and molten ... | 26 | 0.0 | 10.4 | 5:19.1 | 5:29.5 | 5:41.4 | 5:52.5 | V | - | - | - | manim |
| 38 | S46-S47 | One calculation, in lecture notes by Deguen ... | 46 | 0.0 | 18.4 | 5:29.5 | 5:47.9 | 5:52.5 | 6:12.2 | V | - | - | - | manim |
| 39 | S48-S49 | Venus turns once in 243 Earth days ... | 30 | 0.0 | 12.0 | 5:47.9 | 5:59.9 | 6:12.2 | 6:25.1 | C | - | - | - | title-card |
| 40 | S50 | For a core with no spin, the ... | 16 | 1.0 | 7.4 | 5:59.9 | 6:07.3 | 6:25.1 | 6:32.9 | P | STILL | PL-6 | A | earth-scene |
| 41 | S51-S52 | Then the sea and the Moon. The ... | 25 | 0.0 | 10.0 | 6:07.3 | 6:17.3 | 6:32.9 | 6:43.6 | P | STILL | PL-6 | B | earth-scene |
| 42 | S53 | Today the spinning Earth carries most coasts ... | 20 | 0.0 | 8.0 | 6:17.3 | 6:25.3 | 6:43.6 | 6:52.2 | V | - | - | - | manim |
| 43 | S54 | On a stopped Earth the bulges would ... | 31 | 0.0 | 12.4 | 6:25.3 | 6:37.7 | 6:52.2 | 7:05.5 | P | STILL | PL-6 | B | earth-scene |
| 44 | S55 | That assumes the water follows the Moon, ... | 13 | 0.0 | 5.2 | 6:37.7 | 6:42.9 | 7:05.5 | 7:11.1 | P | STILL | PL-6 | B | earth-scene |
| 45 | S56 | Today the Moon also brakes our spin ... | 16 | 0.0 | 6.4 | 6:42.9 | 6:49.3 | 7:11.1 | 7:17.9 | V | - | - | - | manim |
| 46 | S57 | On a stopped Earth that would run ... | 41 | 1.0 | 17.4 | 6:49.3 | 7:06.7 | 7:17.9 | 7:36.5 | V | - | - | - | manim |
| 47 | S58-S59 | And the satellites. Today a satellite 35,786 ... | 15 | 0.0 | 6.0 | 7:06.7 | 7:12.7 | 7:36.5 | 7:42.9 | P | STILL | PL-12 | A | earth-scene |
| 48 | S60 | Kepler's third law ties an orbit's period ... | 36 | 1.0 | 15.4 | 7:12.7 | 7:28.1 | 7:42.9 | 7:59.4 | P | STILL | PL-12 | A | earth-scene |
| 49 | S61-S62 | Could anything really do this? The energy ... | 33 | 0.0 | 13.2 | 7:28.1 | 7:41.3 | 7:59.4 | 8:13.5 | V | - | - | - | manim |
| 50 | S63-S64 | To stop the whole planet, something outside ... | 26 | 1.5 | 11.9 | 7:41.3 | 7:53.2 | 8:13.5 | 8:26.1 | C | - | - | - | title-card |
| 51 | S65 | So, what would happen if Earth stopped ... | 8 | 0.0 | 3.2 | 7:53.2 | 7:56.4 | 8:26.1 | 8:29.6 | P | STILL | PL-2 | A | earth-scene |
| 52 | S66 | If only the ground stopped, everything not ... | 39 | 0.0 | 15.6 | 7:56.4 | 8:12.0 | 8:29.6 | 8:46.3 | P | STILL | PL-3 | B | earth-scene |
| 53 | S67 | If the spin faded slowly enough for ... | 31 | 0.0 | 12.4 | 8:12.0 | 8:24.4 | 8:46.3 | 8:59.6 | V | - | - | - | manim |
| 54 | S68:1-22 | If nothing at all were left spinning, ... | 22 | 0.0 | 8.8 | 8:24.4 | 8:33.2 | 8:59.6 | 9:09.0 | P | STILL | PL-7 | A | earth-scene |
| 55 | S68:23-33 | and the Moon's tides would begin to ... | 11 | 0.0 | 4.4 | 8:33.2 | 8:37.6 | 9:09.0 | 9:13.7 | P | STILL | PL-6 | B | earth-scene |
| 56 | S69 | None of this is a forecast. | 6 | 0.0 | 2.4 | 8:37.6 | 8:40.0 | 9:13.7 | 9:16.3 | C | - | - | - | title-card |
| 57 | S70 | The real Earth is doing something much ... | 8 | 1.0 | 4.2 | 8:40.0 | 8:44.2 | 9:16.3 | 9:20.7 | P | MOVING | MV-3 | A | earth-scene |
| 58 | S71 | NASA reported in 2015 that the average ... | 30 | 0.0 | 12.0 | 8:44.2 | 8:56.2 | 9:20.7 | 9:33.6 | V | - | - | - | manim |
| 59 | S72 | NASA adds that, although Earth's spin is ... | 18 | 0.0 | 7.2 | 8:56.2 | 9:03.4 | 9:33.6 | 9:41.3 | P | STILL | PL-1 | A | earth-scene |
| 60 | S73 | Tidal flows in the oceans are the ... | 19 | 0.0 | 7.6 | 9:03.4 | 9:11.0 | 9:41.3 | 9:49.4 | V | - | - | - | manim |
| 61 | S74 | In records reaching back to ancient eclipses, ... | 30 | 0.0 | 12.0 | 9:11.0 | 9:23.0 | 9:49.4 | 10:02.3 | V | - | - | - | manim |
| 62 | S75 | Left alone, that braking would end only ... | 18 | 0.0 | 7.2 | 9:23.0 | 9:30.2 | 10:02.3 | 10:10.0 | P | STILL | PL-1 | A | earth-scene |
| 63 | - | (no narration) | 0 | 0.0 | 4.5 | 9:30.2 | 9:34.7 | 10:10.0 | 10:14.5 | C | - | - | - | title-card |

Totals: 63 shots; 1,393 words; speech 557.2 s at 150 and 597.0 s at 140; pauses 13.0 s; end card 4.5 s; master 574.7 s (9:34.7) at 150 and 614.5 s (10:14.5) at 140.

## Shot plan, table 2: content

Changes: offset in seconds from the shot start at 150 words a minute, then the anchor in square brackets (the spoken word the change lands on, or [t] for an unspoken beat), then what changes. A shot's start and end are changes in themselves. No offset gap exceeds 5.5 s at 150 and 6.0 s at 140 (checked below).

| Shot | Template | Case tag | Ref | On-screen content and text | Changes (offset s [anchor] what) | Camera / move | Data needed | Claims covered (ids from the tags) |
|---|---|---|---|---|---|---|---|---|
| 01 | T1 Plate + T2 Overlay | Today | - | Title 'What Would Happen If Earth Stopped Rotating?' over the opening frames for 3.0 s, then it shrinks to a small question bar that stays until the stop. Globe turning west to east (time-lapse, the label gives the real speed). Pictogram marker 'you' on the equator, east arrow with readout '1,674 km/h'. From 'Calm' the cloud layer and the sea glint carry the tag 'moves with you'. | 0.0 [t] title over the turning globe; 1.2 [equator] 'you' marker lands on the equator; 2.8 [moving] east arrow grows from the marker; 3.0 [t] title shrinks to the question bar; 4.4 [1,674] readout '1,674 km/h'; 6.0 [calm] cloud layer tagged 'air moves with you'; 7.6 [sea] sea glint tagged 'sea moves with you' | Slow orbit of the camera around the turning globe, spin 20 degrees a second, cloud layer turns with the ground. | MV-1 (moving render); overlay positions computed from the shot spec camera basis | A2.1, F-01.3, P-02 |
| 02 | T1 Plate + T2 Overlay | Case 1: the ground stops | - | Same render continues: the ground brakes and stops dead, the cloud layer and the glint keep moving east over it. Labels 'ground: stopped' and 'air and sea: still moving east'. Question bar stays. | 0.0 [now] braking begins, 'ground' label; 1.6 [stops] surface stops dead, 'ground: stopped'; 3.2 [air] cloud layer carries on east, 'air and sea: still moving east'; 4.8 [not] arrow from the label to the moving cloud layer | Same orbiting camera. The surface stops in 0.2 s at the word 'stops'. The cloud layer keeps its rate (illustration, not a model). | MV-1 (moving render) | none (framing) |
| 03 | T1 Plate + T2 Overlay | Today | - | Stopped globe. Small dial 'turning against the stars': star dots (invented points, no constellation) fixed around the disc, a Sun icon struck through 'not the Sun'. Three labels 'gravity', 'the Moon', 'our orbit', each marked 'left alone'. | 0.0 [precisely] text 'Stop Earth turning against the distant stars'; 1.2 [turning] rotation arrow round the axis; 2.4 [distant] star dots appear round the disc; 3.2 [not] Sun icon appears with a strike mark; 5.2 [gravity] label 'gravity: left alone'; 6.0 [moon] label 'the Moon: left alone'; 7.2 [orbit] label 'our orbit: left alone' | Slow 2D push in on the plate. | PL-2 (last frame of MV-1) | none (framing) |
| 04 | T1 Plate + T2 Overlay | Today | - | Three tiles in spoken order over the stopped globe: 'Case 1: the ground stops', 'Case 2: a slow fade', 'Case 3: no spin left'. The tiles hold through the pause. | 0.0 [three] text 'Three cases'; 1.2 [solid] tile 'Case 1: the ground stops'; 3.2 [slow] tile 'Case 2: a slow fade'; 4.8 [planet] tile 'Case 3: no spin left'; 7.2 [t] pause begins, tiles settle and the plate drifts | Plate drifts slowly (2D) during the tiles and the pause. | PL-2 | none (framing) |
| 05 | T1 Plate + T2 Overlay | Case 1: the ground stops | - | Title tile 'Case 1: the ground stops' shrinks to the corner tag; the ground outline on the equator is highlighted at 'only the ground'. | 0.0 [case] tile 'Case 1: the ground stops'; 1.6 [stops] tile shrinks to the corner tag; 2.4 [only] ground outline highlighted on the equator | 2D push toward the equator of the stopped globe. | PL-2 | none (framing) |
| 06 | T3 Vector | Case 1: the ground stops | - | Text 'Newton's first law'. A block slides at constant speed (arrow). A small force arrow stops the block. Then a stopped ground bar with arrows for air and sea continuing east. Then a bus pictogram brakes, a passenger dot keeps going east. East is to the right, arrows labelled 'east'. | 0.0 [t] text 'Newton's first law'; 2.0 [body] block slides with a constant-speed arrow; 4.4 [unless] force arrow stops the block; 6.8 [air] air arrow carries on east over a stopped ground bar; 8.0 [sea] sea arrow carries on east; 10.0 [passengers] bus pictogram appears, moving east; 11.6 [brakes] bus brakes, passenger dot keeps going east | Pictograms slide, arrows grow on the cue words. | none | P-01 |
| 07 | T1 Plate + T2 Overlay | Case 1: the ground stops | - | Stopped ground (label 'ground: stopped'); the cloud layer drifts east over it (label 'air, illustrative, rate not to scale'). East arrow at the equator, readout '1,674 km/h'. Equator line highlighted. | 0.8 [stopped] label 'ground: stopped'; 1.6 [they] cloud layer begins to drift east; 3.2 [east] east arrow at the equator; 4.4 [ground's] label 'the ground's old speed'; 6.4 [1,674] readout '1,674 km/h'; 8.8 [equator] equator line highlighted | Locked camera on the stopped ground, cloud layer moves east at 3 degrees a second (time-lapse). | MV-2 (moving render) | A2.1, P-01 |
| 08 | T1 Plate + T2 Overlay | Case 1: the ground stops | - | Latitude lines drawn on the globe at 0, 45 degrees and the pole, east arrows whose lengths follow the cosine. Side inset: cosine curve, y-axis from zero, units km/h, markers '1,674 km/h' at the equator, '1,184 km/h' at 45 degrees, 0 at the pole. | 0.4 [speed] equator arrow at full length; 0.8 [shrinks] curve starts to draw; 2.0 [cosine] curve labelled 'cosine of latitude'; 4.0 [1,184] marker at 45 degrees, shorter arrow; 6.0 [forty-five] 45 degree line highlighted; 7.2 [nothing] pole marker at 0 | 2D drift on the plate; the curve draws left to right. | PL-3; graticule computed from the shot spec | A2.1, F-03 |
| 09 | T3 Vector | Case 1: the ground stops | - | Ground bar with abstract car, boulder and person glyphs (no faces, no identifiable people). All slide east with arrows of the same length; label 'same starting speed'. | 0.0 [t] ground bar and 'east' arrow; 2.0 [car] car glyph appears; 2.8 [boulder] boulder glyph appears; 3.6 [person] person glyph appears; 4.4 [start] all three slide east over the still ground; 7.6 [that] label 'same starting speed' | Glyphs slide together on 'start out moving'. | none | A2.1, P-01 |
| 10 | T7 Comparison | Case 1: the ground stops | - | Two bars from zero, one unit (m/s): 'equator speed 465 m/s = 1,674 km/h' and 'fastest wind NASA lists for today's Earth: 100 m/s'; bracket 'more than 4x'. Then card 'A starting speed, not a forecast'. | 0.4 [scale] axis from zero, unit m/s; 1.2 [equator's] bar 'equator speed 465 m/s = 1,674 km/h'; 3.2 [four] bracket 'more than 4x'; 4.4 [fastest] bar 'fastest wind NASA lists: 100 m/s'; 7.6 [that] card 'A starting speed, not a forecast'; 10.4 [forecast] word 'forecast' struck out | Bars grow, then the card replaces the bracket. | none (values from A2.1, F-04.3, A2.10) | A2.1, A2.10, F-04.3 |
| 11 | T7 Comparison | Case 1: the ground stops | - | Text 'Nothing would be flung into space'. Two bars: a long bar 'escape speed' and a short bar 'speed of the ground at the equator', bracket '24 x'. | 0.0 [t] text 'Nothing would be flung into space'; 2.8 [escape] long bar 'escape speed'; 4.0 [twenty-four] bracket '24 x'; 6.4 [ground] short bar 'speed of the ground at the equator'; 7.6 [equator] bars aligned at zero | Bars grow in the spoken order. | none (A2.10) | A2.10, F-07.2 |
| 12 | T7 Comparison | Case 1: the ground stops | - | Weight bar at the equator for a person held still on the stopped ground. The rise is drawn as its own bar on a labelled zoomed axis 'zoomed: 0 to 0.5 per cent', so it can be seen; label 'about a third of a percent'. | 0.0 [t] weight bar at 100 per cent; 2.4 [stopped] label 'ground held still'; 3.2 [weight] bar 'weight at the equator'; 5.2 [rise] zoom frame opens, rise drawn on the zoomed axis; 7.2 [third] label 'about a third of a percent' | Full bar, then a zoom frame opens on the rise. | none (F-06.2, A2.2) | A2.2, F-06.2 |
| 13 | T1 Plate + T2 Overlay | Case 1: the ground stops | - | Plain stopped globe with a lower-third panel 'Not modelled: what friction and coastlines would then do to the moving air and sea'. No arrows, no picture of an answer. | 0.0 [t] panel 'Not modelled'; 2.8 [friction] words 'friction' highlighted in the panel; 3.6 [coastlines] words 'coastlines' highlighted; 6.0 [moving] words 'moving air and sea' highlighted | Slow 2D drift. | PL-2 | none (framing) |
| 14 | T3 Vector | Case 1: the ground stops | - | Ground bar stopped. Arrows for air, sea and core, still pointing east and turning. A small east arrow grows on the ground bar as some spin returns; label 'spin is conserved'. The air and sea arrows are never drawn pointing west. | 0.0 [t] ground bar, 'ground: stopped'; 2.4 [final] words 'not final'; 3.2 [spin] label 'spin cannot vanish'; 5.2 [air] air arrow, east; 6.0 [sea] sea arrow, east; 7.2 [core] core arrow, east; 10.0 [hand] small east arrow starts to grow on the ground bar; 12.8 [ground] ground bar gains a visible east arrow, label 'spin is conserved' | Arrows hand a share back to the ground bar. | none (P-03) | P-03 |
| 15 | T1 Plate + T2 Overlay | Case 2: a slow fade | - | Tile 'Case 2: a slow fade' shrinks to the corner tag. A small spin dial falls slowly (no numbers). | 0.0 [case] tile 'Case 2: a slow fade'; 0.8 [spin] tile to corner tag, spin dial appears; 2.4 [slowly] dial falls slowly; 4.0 [answer] text 'depends on how slowly' | Slow 2D push on the equator-plane view. | PL-4 | none (framing) |
| 16 | T1 Plate + T5 Cross-section | Case 2: a slow fade | - | Schematic outline over the globe 'schematic, not to scale': a circle and an exaggerated oblate outline, equatorial radius '6,378 km', polar radius '6,357 km', the bulge shaded, label 'about 21 km'. The plate itself carries the true WGS 84 flattening. | 1.6 [perfect] circle and exaggerated oblate outline, tag 'schematic, not to scale'; 2.8 [equatorial] equatorial radius line; 4.0 [6,378] label '6,378 km'; 5.6 [polar] polar radius line; 6.4 [6,357] label '6,357 km'; 8.0 [bulges] bulge shaded; 9.6 [twenty-one] label 'about 21 km' | Outline overlay draws in, the plate holds. | PL-4; F-08.3, A2.3 | A2.3, F-08.3 |
| 17 | T5 Cross-section | Case 2: a slow fade | - | Cross-section 'schematic, not to scale': outward centrifugal arrow at the equator, spin arrow. Then a timeline marker '600 million years ago: about 22-hour day (one estimate)'. | 0.0 [t] cross-section with caption 'schematic, not to scale'; 2.4 [centrifugal] outward arrow at the equator; 4.0 [rotation] spin arrow round the axis; 4.4 [some] timeline appears; 5.6 [million] marker '600 million years ago'; 7.6 [estimate] tag 'one estimate'; 9.6 [twenty-two] label 'about a 22-hour day' | Arrow at 'centrifugal', timeline slides in at 'Some'. | none (F-10.2, F-10.4, F-10.7, F-10.8) | F-10.2, F-10.4, F-10.7, F-10.8 |
| 18 | T1 Plate + T5 Cross-section | Case 2: a slow fade | - | Cross-section over the globe, 'slow spin-down (schematic, not to scale)': rock layer labelled 'rock can flow', sea layer on top, a spin dial falling slowly; text 'slowly enough for the rock to keep pace'; both bulges shrink together. | 0.0 [t] cross-section appears with caption 'schematic, not to scale'; 1.2 [mantle] rock layer labelled 'rock can flow'; 3.6 [spin] spin dial starts to fall; 4.8 [bulge] both bulges drawn; 6.0 [eased] bulges shrink a little; 7.2 [if] text 'slow spin-down'; 8.8 [slowly] dial falls slowly; 11.2 [keep] text 'slowly enough for the rock to keep pace'; 12.8 [round] both bulges shrink together; 14.8 [sea] label 'rock and sea round out together' | Both bulges shrink in step as the dial falls. | PL-5; F-10.4, F-10.6, F-10.3, P-06 | F-10.3, F-10.4, F-10.6, P-06 |
| 19 | T1 Plate + T5 Cross-section | Case 2: a slow fade | - | Same cross-section, caption 'faster than rock can flow (schematic, not to scale, not a prediction)': the rock bulge stays, the sea heaps at the equator with less to hold it there, then slides toward the poles; label 'relative to the land'. | 0.0 [t] caption 'faster than rock can flow (schematic, not to scale, not a prediction)'; 1.2 [faster] dial drops quickly; 2.0 [rock] rock bulge stays; 4.8 [heaped] sea heaps at the equator; 6.8 [less] label 'less to hold it there'; 9.2 [then] sea starts to move; 10.4 [tend] sea layer slides toward the poles; 12.4 [poles] sea reaches the polar side; 14.0 [land] label 'relative to the land' | Sea layer slides poleward; the plate holds. | PL-5; F-10.2, P-06 | F-10.2, P-06 |
| 20 | T9 Title card | Case 3: no spin left | - | Card 'Case 3: no spin left' with three layer labels 'core', 'sea', 'air' appearing in spoken order, then 'spin: none'. The tile settles into the corner tag. | 0.0 [case] card 'Case 3: no spin left'; 1.6 [whole] outline pulses round all three labels; 2.4 [core] label 'core'; 2.8 [sea] label 'sea'; 3.6 [air] label 'air'; 4.8 [no] label 'spin: none'; 6.0 [t] card settles to the corner tag | Slow constant background motion (the shared card background). | none | none (framing) |
| 21 | T6 Orbit | Today | - | Title 'The sky'. Top-down real Earth with a mark and fixed star dots: one turn against the stars, label '23 h 56 min'; the Sun line, the mark needs more to face the Sun again, label '24 h'. | 0.0 [first] title 'The sky'; 1.2 [today] top-down Earth, mark and fixed star dots; 2.0 [turn] Earth begins one turn; 4.0 [23] label '23 h 56 min' as the mark meets the star; 6.4 [sun] Sun line appears; 7.2 [24] label '24 h' as the mark meets the Sun line | Earth turns once, mark returns to the star, then to the Sun line. | none (F-02.2, F-02.3) | F-02.2, F-02.3 |
| 22 | T6 Orbit | Case 3: no spin left | - | Top-down diagram, stopped Earth, star dots fixed. The Sun marker still creeps along the ecliptic as Earth circles it, label 'a little less than one degree a day, eastward, against the fixed stars'. | 0.0 [t] stopped Earth, tag 'no turning'; 1.6 [stars] star dots lock in place; 4.4 [stop] text 'stop the turning'; 6.4 [sun] Sun marker keeps moving; 9.2 [circle] orbit arrow round the Sun; 10.4 [little] Sun marker advances along the ecliptic; 12.0 [degree] label 'a little less than one degree a day'; 12.4 [eastward] arrow 'east'; 14.4 [fixed] label 'against the fixed stars' | Sun marker advances along the ecliptic. | none (F-32, A2.14) | A2.14, F-32 |
| 23 | T1 Plate + T8 Inset | Case 3: no spin left | R02 | Edge-on sunrise limb. Labels 'west' and 'east' on the horizon, Sun direction arrow rising on the west side. Small inset: latitude bands only (no coastlines), the band within 66.56 degrees of the equator shaded 'rises in the west', the polar caps hatched 'at some longitudes, depends on how Earth stopped'. | 0.0 [t] limb plate, label 'rendered from satellite data'; 0.4 [almost] latitude-band inset appears; 2.0 [rise] Sun arrow rises, labels west and east; 3.2 [west] 'west' highlighted | Slow 2D drift along the limb. | PL-7; A2.20 (inset) | A2.4, A2.14, A2.20, F-13.2, F-31, F-32 |
| 24 | T1 Plate + T8 Inset | Case 3: no spin left | R03 | Twilight limb. The latitude-band inset of the shot before stays in the corner. Label 'east' where the Sun sets; a year clock (one full circle) appears and completes one lap at 'a year'. | 0.0 [set] label 'sets in the east'; 2.0 [come] year clock appears; 4.4 [year] year clock completes one lap | Slow 2D drift along the limb. | PL-8 | A2.4, A2.14, A2.20, F-13.2, F-31, F-32 |
| 25 | T7 Comparison | Today | - | Check sum for today's Earth: bar 'the Sun's drift' plus bar 'today's spin' adds to a bar labelled '24-hour day', then a check mark. No other numbers. | 0.0 [t] bar 'the same drift'; 2.0 [today's] bar 'today's spin'; 4.0 [nasa's] sum bar '24-hour day'; 5.2 [almost] check mark | Two bars add into one. | none (A2.18) | A2.4, A2.18, F-02.2, F-02.3, F-31 |
| 26 | T1 Plate + T8 Inset | Case 3: no spin left | R06 | Day and night composite over a dusk terminator, label 'composite built from satellite data, not a live view'. An observer marker on the lit side; Sun arrow; a year clock with the upper half lit 'about half the year'. | 0.0 [t] composite label and observer marker; 2.0 [sun] Sun arrow on the lit side; 3.2 [up] year clock, upper half lit; 4.4 [half] label 'about half the year' | Slow 2D drift. | PL-9 (night lights dataset) | A2.12, F-13.2 |
| 27 | T1 Plate + T8 Inset | Case 3: no spin left | R05 | Night side with city lights, label 'composite built from satellite data, not a live view'. The year clock's lower half lights 'down for the other half'. | 0.4 [down] night composite with label; 1.6 [other] year clock lower half lit | Slow 2D drift. | PL-10 (night lights dataset) | A2.12, F-13.2 |
| 28 | T6 Orbit | Case 3: no spin left | - | Sky ring with fixed star dots. The Sun marker creeps; the Moon marker races ahead and laps the sky once, label 'about 27 days'. | 0.0 [t] sky ring, Sun marker; 0.4 [moon] Moon marker appears; 1.2 [race] Moon moves ahead of the Sun; 3.2 [round] Moon half way round; 5.6 [27] label 'about 27 days' | Moon marker laps the ring. | none (F-15.3, A2.15) | A2.15, F-15.3 |
| 29 | T1 Plate + T2 Overlay | Case 3: no spin left | - | Plain polar-view globe with a lower-third panel 'Not modelled: how hot and how cold that world would get'. No temperature picture. | 0.0 [t] panel 'Not modelled'; 2.8 [hot] words 'how hot' highlighted; 4.0 [cold] words 'how cold' highlighted; 5.6 [get] panel holds | Slow 2D drift. | PL-6 | none (framing) |
| 30 | T7 Comparison | Case 3: no spin left | - | Moon as a plain disc. Day bar 'about 29.5 of our days', then a temperature bar from '-178 C' to '+117 C' at the Moon's equator (NASA). Caption 'almost no air'. | 0.0 [t] title 'A real example of a long day'; 3.6 [moon] Moon disc appears; 5.6 [air] caption 'almost no air'; 6.4 [day] day bar starts; 7.6 [twenty-nine] bar reaches 'about 29.5 of our days'; 10.4 [nasa] temperature bar frame; 13.6 [minus] label '-178 C'; 14.8 [plus] label '+117 C' | Day bar, then temperature bar. | none (F-15.2, F-15.3, A2.11) | A2.11, F-15.2, F-15.3 |
| 31 | T1 Plate + T2 Overlay | Today | R01 | Full disc of today's Earth, label 'Earth: atmosphere today' with a thin marker on the limb; small credit 'rendered from satellite data, not a photograph'. | 0.0 [t] full disc plate; 1.2 [earth] label 'Earth: atmosphere today', marker on the limb | Slow 2D push in. | PL-1 | F-15.2, F-38 |
| 32 | T7 Comparison | Case 3: no spin left | - | Two day bars: Moon 'about 29.5 days', Earth with no spin 'a year'; bracket 'about 12 x'; then the caption 'a sense of scale only'. | 0.0 [t] Moon day bar; 0.4 [its] Earth day bar 'a year'; 2.4 [twelve] bracket 'about 12 x'; 5.2 [so] text 'take the Moon only'; 8.0 [sense] caption 'a sense of scale only' | Bars grow, bracket, caption. | none (F-13.2, F-15.3, A2.13) | A2.13, F-13.2, F-15.3 |
| 33 | T3 Vector | Case 3: no spin left | - | Title 'The weather'. Single back-and-forth cell between the equator and a pole, label 'textbook picture: no rotation, equator heated as today (NOAA)'. | 0.0 [next] title 'The weather'; 1.2 [noaa's] label 'NOAA textbook picture'; 3.6 [heated] equator heat band 'heated as today'; 5.6 [without] rotation switched off; 8.0 [circulate] arrows loop between equator and pole; 9.2 [poles] pole end of the cell; 10.4 [equator] equator end of the cell; 11.6 [simple] label 'a simple back-and-forth pattern' | Arrows loop in one cell. | none (F-17.4) | F-17.4 |
| 34 | T1 Plate + T2 Overlay | Case 3: no spin left | R04 | Oblique view of cloud over land and sea. Lower third 'NOAA's picture assumes heating as today'; then a strike through it and the words 'a day that lasts a year: not that picture'. No wind arrows. | 0.0 [t] lower third 'NOAA's picture assumes heating as today'; 2.4 [planet] words 'heated as ours is today' highlighted; 4.8 [not] strike through the lower third; 6.8 [day] words 'a day that lasts a year' | Slow 2D drift. | PL-11 (data cloud layer) | none (framing) |
| 35 | T1 Plate + T2 Overlay | Today | R04 | Same plate. Four labels appear in spoken order: 'size', 'rotation rate', 'heating', 'depth of the air'; then 'rotation' pulses and the line 'change the rotation and the pattern changes'. No wind arrows. | 0.0 [today's] tag 'Today', plate; 1.6 [winds] text 'broad pattern of winds'; 4.0 [earth's] label 'size'; 4.8 [rotation] label 'rotation rate'; 5.6 [heating] label 'heating'; 6.8 [depth] label 'depth of the air'; 8.8 [change] 'rotation' label pulses; 11.2 [changes] line 'the pattern changes' | Slow 2D push in. | PL-11 | F-17.2, F-17.3, P-04 |
| 36 | T1 Plate + T2 Overlay | Case 3: no spin left | - | Title 'The magnetic field' then the question 'Without spin, does the field vanish?' on the plain polar-view globe. | 0.0 [then] title 'The magnetic field'; 1.6 [you] question 'Without spin, does the field vanish?'; 3.6 [without] words 'without spin' highlighted; 5.6 [vanishes] question mark pulses | Slow 2D drift. | PL-6 | none (framing) |
| 37 | T5 Cross-section | Today | - | Earth cross-section captioned 'schematic, not to scale': liquid outer core, spin arrow, convection columns along the axis. Quote line 'NASA says ...' with the spoken wording. | 0.0 [t] quote line 'NASA says'; 1.2 [rapid] spin arrow; 2.4 [molten] liquid core highlighted; 5.2 [field] label 'magnetic field'; 5.6 [rotation] spin arrow pulses; 7.6 [liquid] liquid iron highlighted; 8.8 [columns] columns draw in; 10.0 [axis] axis line | Columns draw in along the axis. | none (F-18.5, F-18.3, F-18.4, F-34) | F-18.3, F-18.4, F-18.5, F-34 |
| 38 | T7 Comparison | Case 3: no spin left | - | Tag 'limiting case: no motion in the core at all' from the first frame. Timescale bar from 0 to '30,000 years' with both end markers, source line 'Deguen and Lasbleis, lecture notes'; the bar fills over 'fade away'. Then 'a limiting case, not a forecast'. | 0.0 [t] tag 'limiting case: no motion in the core at all'; 1.2 [lecture] source line 'Deguen and Lasbleis'; 4.8 [no] words 'no motion in the core'; 8.8 [fade] bar starts to fill from 0; 11.2 [30,000] marker '30,000 years'; 12.0 [that] label 'limiting case, not a forecast'; 13.2 [limiting] words 'limiting case' highlighted; 14.8 [flow] words 'no flow'; 16.0 [forecast] words 'not a forecast' highlighted | Bar fills left to right. | none (F-19.2, F-19.3) | F-19.2, F-19.3 |
| 39 | T9 Title card | Case 3: no spin left | - | Two-column card. Left 'Venus: turns once in 243 Earth days, no field of its own'. Right 'Mercury: turns once in 59 Earth days, a field, weaker than ours'. | 0.0 [venus] column 'Venus'; 1.6 [243] '243 Earth days'; 3.6 [no] 'no field of its own'; 5.6 [mercury] column 'Mercury'; 7.2 [59] '59 Earth days'; 8.8 [still] 'a field'; 10.8 [weaker] 'weaker than ours' | Slow constant background motion; columns appear in spoken order. | none (F-20.2, F-20.5) | F-20.2, F-20.5 |
| 40 | T1 Plate + T2 Overlay | Case 3: no spin left | - | Plain polar-view globe, lower third 'Not answered: a core with no spin'. No field lines. | 0.0 [t] panel 'Not answered'; 0.8 [core] words 'a core with no spin'; 4.4 [no] words 'no answer'; 6.0 [field] panel holds | Slow 2D drift. | PL-6 | none (framing) |
| 41 | T1 Plate + T6 Orbit | Case 3: no spin left | - | Title 'The sea and the Moon'. Pole-on view with a Moon marker (schematic, not to scale) and two exaggerated water bulges, labelled 'near side' and 'far side'. | 0.0 [then] title 'The sea and the Moon'; 2.0 [moon] Moon marker appears, 'not to scale'; 4.4 [two] two bulge outlines, 'exaggerated'; 6.0 [one] first bulge labelled; 7.2 [near] label 'near side'; 9.6 [far] label 'far side' | Slow 2D drift; overlay draws in. | PL-6 | F-21.2, P-05 |
| 42 | T6 Orbit | Today | - | Top-down turning Earth with two bulges aligned with the Moon and a coast marker carried through them; label 'high tide about every 12 h 25 min'. | 0.0 [t] top-down turning Earth, two bulges, coast marker; 1.6 [carries] coast marker moves through a bulge; 4.0 [high] marker pulses at a bulge; 6.0 [12] label 'every 12 h 25 min'; 7.6 [minutes] second pass through a bulge | Earth turns, the coast marker passes both bulges. | none (F-21.2, F-21.4, P-05) | F-21.2, F-21.4 |
| 43 | T1 Plate + T6 Orbit | Case 3: no spin left | - | Stopped Earth, pole-on. The Moon marker circles the sky and the two bulges follow it; a coast marker stays fixed on the ground. A timeline shows today's 'every 12 h 25 min' and then 'about every 13.7 days'. | 0.8 [stopped] stopped Earth, coast marker fixed on the ground; 2.0 [bulges] two bulges drawn; 2.8 [follow] Moon marker moves, bulges follow; 4.8 [coast] coast marker highlighted; 5.6 [meet] a bulge reaches the coast; 8.0 [moves] Moon half way round; 10.0 [high] timeline row 'today: every 12 h 25 min'; 11.6 [13.7] second row 'stopped Earth: about every 13.7 days' | Moon marker and bulges move; the plate holds. | PL-6; A2.6 | A2.6, F-15.3, P-05 |
| 44 | T1 Plate + T6 Orbit | Case 3: no spin left | - | Lower third 'assumes the water follows the Moon, ignores the Sun's tides'. | 0.0 [t] lower third appears; 1.2 [water] words 'the water follows the Moon' highlighted; 3.6 [ignores] words 'ignores the Sun's tides' highlighted | Overlay holds, slow 2D drift. | PL-6 | none (framing) |
| 45 | T6 Orbit | Today | - | Today's turning Earth; the Moon marker drifts outward, label '3.8 cm a year'; a small brake arrow on the spin. | 0.0 [t] Earth turning, Moon marker; 1.6 [brakes] brake arrow on the spin; 3.2 [drifts] Moon marker drifts out; 4.8 [3.8] label '3.8 cm a year' | Moon marker drifts out. | none (F-22.2, F-22.3, F-22.6) | F-22.2, F-22.3, F-22.6 |
| 46 | T6 Orbit | Case 3: no spin left | - | Tag 'direction only, not to scale, no timescale'. Stopped Earth with a ground arrow absent, the Moon marker circling, a trailing bulge with the lag labelled 'exaggerated'. The Moon makes one small step inward against a dashed original orbit and an Earth spin arrow starts to grow. No end state is drawn. Inset 'Phobos is nearing Mars', no number. | 0.0 [t] tag 'direction only, not to scale, no timescale'; 2.4 [run] label 'runs backwards'; 3.6 [moon] Moon marker circles; 4.8 [faster] Moon arrow drawn, no arrow on the ground (it is not turning); 7.6 [tides] trailing bulge, lag labelled 'exaggerated'; 10.4 [drag] small inward step against the dashed orbit; 12.8 [spin] Earth spin arrow starts to grow; 14.8 [phobos] inset 'Phobos is nearing Mars' | One small inward step against the dashed orbit. | none (F-36, A2.19, P-03, F-15.3, F-37, P-07) | A2.19, F-15.3, F-36, F-37, P-03, P-07 |
| 47 | T1 Plate + T6 Orbit | Today | - | Title 'The satellites'. Equatorial ring drawn at 35,786 km altitude, a satellite dot fixed over a marked spot on the equator (the frame turns with the ground). | 0.0 [and] title 'The satellites'; 1.2 [today] ring appears; 2.4 [35,786] label 'altitude 35,786 km'; 4.0 [equator] marked spot on the equator; 4.4 [hovers] satellite dot fixed over the spot; 5.6 [spot] label 'hovers over one spot' | Slow 2D push toward the ring. | PL-12; A2.5 geometry | A2.5, F-25.2, F-30.2, F-33 |
| 48 | T1 Plate + T6 Orbit | Case 3: no spin left | - | Same view, ground not turning (label 'ground: not turning'). The satellite dot circles the ring once, lap clock '23 h 56 min', sweeping past the places marked on the equator; the word 'hovering' is struck out. | 0.0 [t] text 'Kepler's third law'; 2.4 [period] text 'period depends on size'; 5.2 [stopped] label 'ground: not turning'; 7.6 [circle] satellite dot starts round the ring; 8.8 [23] lap clock '23 h 56 min'; 10.4 [sweeping] places on the equator light up in turn; 14.0 [hovering] 'hovering' struck out | Satellite dot moves round the ring, the plate holds. | PL-12; F-30, F-30.2, A2.5 | A2.5, F-30, F-30.2 |
| 49 | T7 Comparison | Today | - | Question 'Could anything really do this?', then one line of text: '2.14 x 10^29 J = roughly 360 million years of the world's total energy supply at the 2024 rate'. No bars (the two quantities share no axis). | 0.0 [t] question 'Could anything really do this?'; 2.4 [energy] text 'the energy in Earth's spin'; 4.4 [2.14] '2.14 x 10^29 J'; 7.2 [equals] equals sign; 8.0 [360] 'roughly 360 million years'; 10.0 [world's] 'of the world's total energy supply'; 12.4 [2024] 'at the 2024 rate' | The line builds word by word. | none (F-27, F-28.2, A2.8) | A2.8, F-27, F-28.2 |
| 50 | T9 Title card | Case 3: no spin left | - | Card 'Something outside Earth would have to take that spin away', then it swaps to 'This film does not claim any way to make it happen'. | 0.0 [to] card 'To stop the whole planet'; 2.0 [something] words 'something outside Earth'; 4.4 [take] words 'take that spin away'; 6.0 [this] card swaps to 'This film does not claim any way to make it happen'; 7.6 [claim] word 'claim' highlighted; 9.2 [make] words 'make it happen' | Slow constant background motion; card swap at 'This'. | none (P-03) | P-03 |
| 51 | T1 Plate + T2 Overlay | Today | - | Question 'What would happen if Earth stopped rotating?' over the stopped globe. | 0.0 [t] question text; 2.0 [earth] words 'Earth stopped rotating' highlighted | Slow 2D push in. | PL-2 | none (framing) |
| 52 | T1 Plate + T3 Vector | Case 1: the ground stops | - | Panel 'Case 1: the ground stops' over the graticule view: car, boulder and person glyphs slide east at '1,674 km/h'; then arrows for air, sea and core, and an arrow returning some spin to the rock. | 0.0 [t] panel title; 1.2 [ground] label 'ground: stopped'; 2.0 [everything] glyphs appear; 4.0 [start] glyphs slide east; 6.8 [1,674] readout '1,674 km/h'; 9.2 [spin] arrows for air, sea and core; 11.2 [air] air arrow; 13.2 [pass] arrow returns spin to the rock; 15.2 [rock] label 'back to the rock' | Glyphs slide, arrows hand spin back. | PL-3; reuse of glyph and arrow assets from shots 09 and 14 | A2.1, P-01, P-03 |
| 53 | T5 Cross-section | Case 2: a slow fade | - | Panel 'Case 2: a slow fade', cross-section 'schematic, not to scale': slowly the rock and sea bulges shrink together; then 'only a faster collapse' sends the sea toward the poles. | 0.0 [t] panel title; 1.2 [faded] dial falls slowly; 4.0 [keep] text 'the rock keeps pace'; 5.6 [round] both bulges shrink together; 8.4 [only] text 'only a faster collapse'; 10.4 [send] sea moves toward the poles; 12.0 [poles] sea at the poles | Reuse of the shot 18 and 19 assets. | none (F-10.3, F-10.4, F-10.6, P-06) | F-10.3, F-10.4, F-10.6, P-06 |
| 54 | T1 Plate + T8 Inset | Case 3: no spin left | R02 | Panel 'Case 3: no spin left': sunrise limb, Sun arrow rising on the 'west' side; latitude-band inset; year clock completing one lap at 'a year'. | 0.0 [t] panel title; 0.4 [nothing] spin dial at zero; 2.0 [left] dial stays at zero; 3.2 [sun] Sun arrow; 5.2 [west] 'west' highlighted; 5.6 [almost] latitude-band inset; 6.8 [day] year clock appears; 8.4 [year] year clock completes one lap | Slow 2D drift; reuse of the shot 23 plate. | PL-7; A2.20 | A2.4, A2.19, A2.20, F-31, F-32, F-36, P-03 |
| 55 | T1 Plate + T6 Orbit | Case 3: no spin left | - | Pole-on stopped Earth, Moon marker, trailing bulge (exaggerated), Earth spin arrow starts to grow; direction only, no end state. | 0.0 [t] Moon marker and bulge; 1.2 [tides] trailing bulge, 'exaggerated'; 2.0 [begin] spin arrow appears; 2.8 [spin] spin arrow grows; 4.0 [up] label 'direction only' | Reuse of the shot 46 overlay on the plate. | PL-6 | A2.4, A2.19, A2.20, F-31, F-32, F-36, P-03 |
| 56 | T9 Title card | Today | - | Card 'None of this is a forecast'. | 0.0 [none] card text appears; 2.0 [forecast] word 'forecast' holds | Slow constant background motion. | none | none (framing) |
| 57 | T1 Plate + T2 Overlay | Today | R01 | Today's Earth turning slowly (time-lapse) on the full-disc view. Small credit 'rendered from satellite data, not a photograph'. | 0.0 [the] slow turn begins, credit appears; 1.6 [doing] slow turn arrow; 2.8 [gentler] turn continues through the pause | Locked camera, spin 4 degrees a second, cloud layer turns with the ground. | MV-3 (moving render) | none (framing) |
| 58 | T4 Chart | Today | - | Chart in one colour (amber): axis 'excess over 86,400 s, milliseconds', from 0 to 3. One bar 'about 2 ms', with the note 'zoomed: only the excess is plotted, the whole day is 86,400 s'. Marker 'NASA, 2015' and a timeline mark 'since around 1820'. | 0.0 [t] axis and zoom note; 2.4 [average] bar starts to grow; 4.0 [two] bar reaches 'about 2 ms'; 5.6 [86,400] note '86,400 s'; 7.6 [estimate] timeline appears; 10.0 [86,400] note 'not exactly 86,400 s'; 11.6 [1820] mark 'since around 1820' | Bar grows from zero; the zoom note stays on screen. | none (F-23) | F-23 |
| 59 | T1 Plate + T2 Overlay | Today | R01 | Full-disc plate, text 'NASA'. A row of unlabelled marks jitters, caption 'individual days vary, size not shown'. No axis, no number. | 0.0 [t] text 'NASA adds'; 2.8 [slowing] slow-turn arrow shrinks; 4.0 [each] row of unlabelled marks appears; 5.2 [varies] marks jitter; 6.4 [unpredictable] caption 'individual days vary, size not shown' | Slow 2D push in. | PL-1 | F-23 |
| 60 | T3 Vector | Today | - | Top-down turning Earth, ocean tide-flow arrows and a brake arrow on the spin; the Moon marker with the label 'biggest influence'. Label 'Tides: the main brake'. | 0.0 [t] top-down turning Earth; 1.6 [oceans] tide-flow arrows; 2.8 [main] brake arrow on the spin; 4.4 [moon] Moon marker, 'biggest influence'; 7.2 [tides] label 'Tides: the main brake' | Arrows draw in. | none (F-22.6, F-21.5) | F-21.5, F-22.6 |
| 61 | T4 Chart | Today | - | Chart in a second colour (teal): axis 'growth of the day, milliseconds per century', from 0. Bars '1.78 ms per century, ancient eclipses to modern records, 720 BC to AD 2015' and '1.09 ms per century, shorter modern record, 1680 to 2020'. A marker 'a little under 2'. | 0.0 [t] axis in ms per century; 2.0 [ancient] bar 1.78 ms per century, 720 BC to AD 2015; 4.0 [grown] axis marker at 2; 6.4 [two] marker 'a little under 2'; 10.0 [shorter] bar 1.09 ms per century, 1680 to 2020; 11.6 [less] bars side by side | Bars grow from zero. | none (F-35, F-23.8, F-23.7) | F-23.7, F-23.8, F-35 |
| 62 | T1 Plate + T2 Overlay | Today | R01 | Final image: today's Earth, camera pulls back (a reverse push of the 4K plate). Text 'braking ends when a day matches a lengthened month', then 'not at a standstill'. | 0.0 [t] pull-back begins; 2.0 [end] text 'braking would end'; 4.0 [matched] text 'a day matches a lengthened month'; 5.6 [not] text 'not at a standstill' | Reverse push over 7.2 s. | PL-1 | F-22.2, F-22.3, F-22.7, F-30.2 |
| 63 | T9 Title card | Today | - | End card: 'Earnalism', then the credits line 'Earth imagery: NASA Earth Observatory, Visible Earth, Blue Marble and Earth at night, via Wikimedia Commons. Rendered by Earnalism from satellite data, clouds estimated from a satellite composite. No NASA endorsement implied.' | 0.0 [t] card 'Earnalism'; 1.5 [t] credits line 1; 3.0 [t] credits line 2 | Slow constant background motion. | none (rights ledger text) | none (framing) |

## Distinct Earth plates and moving clips

Distinct still plates: 12 (PL-1 to PL-12). PL-2 is the last frame of the moving clip MV-1 and needs no render of its own, so 11 still renders plus 3 moving clips MV-1 to MV-3. Views are given as: what is centred, camera distance in Earth radii R (6,378 km, from the planet centre), field of view or disc fill, Sun direction, day or night side, layers on. All views: WGS 84 flattening on, axis tilt 23.44 degrees as sourced (it sets the Sun's position relative to the equator; where the camera is placed in the equatorial plane or over the pole, the camera moves, the axis is not tilted), spin west to east where there is spin, 3840 x 2160 for stills, 1920 x 1080 minimum for clips. Reuse is deliberate: the same view under a different overlay stays visually stable and costs one render.

| Plate | Kind | Reference exposed | Used in shots | View (a shot file can be written from this) |
|---|---|---|---|---|
| MV-1 | MOVING | - | 01, 02 | Hook. Centred on the equator at 20 E; camera 3.2 Earth radii (R) from the planet centre, fixed in space, looking at the centre; disc fills about 85 per cent of frame height (vertical field of view about 43 degrees). North up, axis tilt 23.44 degrees leaning right, toward the Sun. Sun 55 degrees to the right of the view axis and 10 degrees above the equatorial plane, so about 70 per cent of the disc is lit; terminator on the left limb. Layers on: day map, data cloud layer with soft shadows, water glint (lowered), atmosphere, WGS 84 flattening. Off: night lights, stars. Spin west to east 20 degrees a second for 11.2 s (time-lapse), the ground stops dead at 11.2 s, the cloud layer keeps its rate (illustration, not a model). 14.8 s, 355 frames. |
| MV-2 | MOVING | - | 07 | Case one. Camera 2.6 R from the centre over 0 N 10 W, pitched 25 degrees above the equatorial plane so the equator runs left to right across the lower third; vertical field of view 40 degrees (the globe is larger than the frame, curved horizon at the top). Sun behind and to the right, subsolar point 15 N 20 E. Same layers as MV-1. Ground stopped for the whole clip; the cloud layer drifts east at 3 degrees a second (time-lapse). 9.2 s, 221 frames. |
| MV-3 | MOVING | R01 | 57 | Today's Earth, the PL-1 framing, spin west to east 4 degrees a second (time-lapse), cloud layer turns with the ground. 4.2 s, 101 frames. |
| PL-1 | STILL | R01 | 31, 59, 62 | Full disc, daylight. Centred on 20 N 40 E (Afro-Eurasia); camera 6.0 R; disc fills about 85 per cent of frame height (vertical field of view about 22.6 degrees, lens about 51 mm on a 36 mm sensor). North up, tilt 23.44 degrees. Sun 25 degrees to the right of the view axis, subsolar point about 15 N 65 E, so the disc is almost fully lit with a slight terminator at the right limb. Layers: day map, data cloud layer with shadows, water glint below clipping, thin atmosphere limb, WGS 84. Off: night lights, stars. Render at 3840 x 2160 so the pull-back in shot 62 is a reverse push. |
| PL-2 | STILL (frame of MV-1) | - | 03, 04, 05, 13, 51 | The last frame of MV-1: same camera, ground stopped, cloud layer frozen at that frame. No separate render. Used for the stopped globe in the question, case one and answer shots. |
| PL-3 | STILL | - | 08, 52 | Graticule view. Centred on 45 N 20 E; camera 3.0 R; disc fills about 90 per cent of frame height (vertical field of view about 43 degrees). North up, so the equator is in the lower part and the pole near the top edge. Sun behind the camera and high (subsolar point 20 N 20 E). Layers as PL-1. Latitude lines are drawn by the overlay from the shot spec, not rendered. |
| PL-4 | STILL | - | 15, 16 | Equatorial-plane view for case two. Centred on 0 N 0 E; camera in the equatorial plane at 4.0 R; disc fills about 62 per cent of frame height (vertical field of view about 47 degrees). North up. Sun 40 degrees to the left of the view axis in the equatorial plane. The axis tilt of 23.44 degrees applies to the Sun position, the camera is placed instead of the axis being tilted. Layers as PL-1. |
| PL-5 | STILL | - | 18, 19 | As PL-4 but centred on 0 N 90 E and with the Sun 90 degrees to the right of the view axis, so the disc is half lit with a vertical terminator; night lights off, the dark half shows faint land albedo. |
| PL-6 | STILL | - | 29, 36, 40, 41, 43, 44, 55 | Pole-on view. Camera 3.5 R over the north pole, looking at the centre; disc fills about 75 per cent of frame height (vertical field of view about 44 degrees); 0 degree meridian at the 6 o'clock position. Sun at 90 degrees to the view axis, rotated 23.44 degrees toward the camera (subsolar latitude 23 N), so the pole is lit and the terminator is an arc off centre. Layers as PL-1; the cloud data has nothing poleward of about 70 degrees, so the polar cap is plain. The Moon marker, orbit, bulges and every label are overlay, drawn schematic and not to scale. |
| PL-7 | STILL | R02 | 23, 54 | Edge-on sunrise limb. Camera at 400 km altitude (1.063 R from the centre) over 5 N 40 E, level, looking along the horizon toward the Sun, limb across the middle third, vertical field of view 20 degrees. Sun 3 degrees below the limb on the right. Layers: day map under dawn light, data cloud layer, atmosphere with a warm base band under the blue (height-dependent density), faint invented star points (no constellation). The Sun disc and bloom are added in compositing. The render lane has not yet reached the reference for this view (see risks). |
| PL-8 | STILL | R03 | 24 | Twilight limb. Camera at 600 km altitude (1.094 R) over 10 N 60 E, rolled 25 degrees so the limb runs diagonally from lower left to upper right, looking at the dusk side; Sun 8 degrees below the limb; atmosphere colour runs from a warm band to blue with a thin dark layer between; faint star points. The render lane has not yet reached the reference for this view (see risks). |
| PL-9 | STILL | R06 | 26 | Day and night composite. Centred on 35 N 20 E (Mediterranean); camera 3.2 R; disc fills about 85 per cent of frame height; Sun 85 degrees to the left of the view axis so the terminator runs through the right third, day on the left, night on the right. Layers: day map, data clouds, night lights as emission only on the night side (blended by a smooth step on the Sun-facing term, not by mixing both maps), atmosphere. Label on screen: composite built from satellite data, not a live view. |
| PL-10 | STILL | R05 | 27 | Night side. Centred on 35 N 70 E (Eurasia); camera 3.2 R; disc fills about 85 per cent of frame height; Sun 150 degrees from the view axis, so only a thin lit crescent shows at the upper right limb. Night lights on, restrained, with a soft roll-off; faint land albedo on the dark side. Label on screen: composite built from satellite data, not a live view. |
| PL-11 | STILL | R04 | 34, 35 | Oblique cloud view. Camera at 1.35 R (altitude about 2,200 km) over 15 N 70 E, pitched 38 degrees below the horizontal toward 10 N 62 E; vertical field of view 38 degrees; Sun behind the camera at 40 degrees elevation. Layers: day map, data cloud layer with soft shadows on the surface, thin atmosphere limb at the top, faint star points. |
| PL-12 | STILL | - | 47, 48 | Geostationary ring view. Centred on the planet at 0 N 0 E; camera 12 R from the centre, 35 degrees above the equatorial plane; vertical field of view 38 degrees (the globe fills about 25 per cent of frame height); Sun behind and to the right. The ring (6.6 R from the centre, A2.5) and the satellite are overlay. Layers as PL-1. |

## References R01 to R06 (decision 3)

| Ref | Subject | Shots | Plate | Label and data |
|---|---|---|---|---|
| R01 | full disc | 31, 57, 59, 62 | PL-1 (also MV-3) | daylight, data clouds; credit "rendered from satellite data, not a photograph" |
| R02 | edge-on sunrise limb | 23, 54 | PL-7 | sunrise in the west (the sky section); data clouds; Sun disc and bloom in the composite |
| R03 | twilight limb | 24 | PL-8 | "set in the east" beat of the same sentence; warm-to-blue atmosphere gradient |
| R04 | oblique cloud view | 34, 35 | PL-11 | weather section; cloud layer from data (a derived estimate today, see datasets); no wind arrows |
| R05 | night lights | 27 | PL-10 | "down for the other half" (a year-long night); night-light dataset; label "composite built from satellite data, not a live view" |
| R06 | day and night composite | 26 | PL-9 | "up for about half the year"; same label; night lights masked by a smooth step on the Sun-facing term |

The reference verdicts themselves need the private pack and the corrected renders; this plan only guarantees exposure. Shot 57 (MV-3) shows the PL-1 framing moving and is listed under R01 as a second exposure.

## MOVING shots and seconds (decision 2, cap 45 s)

| Shot | Clip | Why rotation or its stop is the subject | Seconds |
|---|---|---|---|
| 01 | MV-1 | hook: today's Earth is seen to turn (stake: 1,674 km/h) | 9.6 |
| 02 | MV-1 | hook: the ground stops dead and the air and sea carry on | 5.2 |
| 07 | MV-2 | case one: air carries on east over the stopped ground | 9.2 |
| 57 | MV-3 | today: 'a much gentler' turn, the real Earth seen to turn | 4.2 |
| total | | | 28.2 (cap 45.0; 16.8 s spare) |

Every other planet shot is a STILL plate. Shots with a stopped Earth and a moving overlay (tides, satellite, Sun) are STILL: the overlay moves, the plate does not, which is physically right because nothing on a stopped globe moves within a shot (the terminator creeps about one degree a day). The satellite shots 47 and 48 are STILL because the frame turns with the ground and a hovering satellite looks fixed over it, while the stopped-ground lap is the overlay dot.

## Totals

| Measure | Value |
|---|---|
| Shots | 63 |
| Spoken words | 1,393 |
| Master at 150 wpm (speech 557.2 + pauses 13.0 + end card 4.5) | 574.7 s = 9:34.7 (inside 8:00 to 10:00) |
| Master at 140 wpm (speech 597.0 + same pauses and card) | 614.5 s = 10:14.5 |
| Lane seconds at 150: earth-scene (plate with overlay) | 267.8 s (46.6%) |
| Lane seconds at 150: manim (vector only) | 269.1 s (46.8%) |
| Lane seconds at 150: title-card | 37.8 s (6.6%) |
| Rendered Earth plate share (still plus moving, alone or under overlay) | 267.8 s = 46.6% of the picture seconds (target 35%) |
| of which Tier A (planet is the subject) | 161.2 s = 28.0% |
| of which Tier B (overlay diagram dominates) | 106.6 s = 18.5% |
| of which STILL / MOVING | 239.6 s / 28.2 s |
| Tier A alone against the 35% target | does not meet it (28.0%) |
| MOVING seconds | 28.2 (cap 45) |
| Distinct still plates | 12 (11 separate renders) plus 3 moving clips |
| Pauses | 13.0 s in 11 pauses (required: at least 12 s) |
| Longest stretch in one visual mode | 36.0 s at 150, 38.6 s at 140 (vector, shots 09 to 12); limit 40 s |

The contract bracket in R-D4 is still open. At a setting of 35% this plan has a margin of 67 s on the whole (47%). Tier A alone (28%) would not reach 35%, so the plan relies on shots where an overlay diagram sits on a rendered plate (Tier B, 19%) counting as plate seconds, as decision 2 allows ('alone or under overlays'). Title and end cards are not counted as plate even where a plate shows behind them.

## Master length against 10:00 (R-D3)

At 150 words a minute the master is 9:34.7 and passes. At 140 words a minute it is 10:14.5: it DOES pass ten minutes, by 14.5 s, even though the pauses are only 13.0 s and the end card 4.5 s. With no pauses and no end card at all the speech alone would be 9:57.0 at 140. The speaking rate at which this plan lands exactly on 10:00 is 143.5 words a minute; a voice slower than that fails R-D3 unless the owner cuts words (not done here, the script is with the owner) or accepts a trimmed plan (pauses to the 12 s floor and a shorter end card recover only about 2.5 s, which is not enough at 140). The real voice file must be measured before the freeze; the 10:00 ceiling is a test on that file.

## Pauses (silent holds at section turns; the picture keeps moving)

| Pause | After sentence | Shot | Seconds | Turn |
|---|---|---|---|---|
| P1 | S05 | 04 | 1.5 | end of the question, before case one |
| P2 | S16 | 14 | 1.5 | end of case one |
| P3 | S23 | 19 | 1.5 | end of case two |
| P4 | S24 | 20 | 1.0 | case three opens |
| P5 | S37 | 32 | 1.0 | the sky to the weather |
| P6 | S41 | 35 | 1.0 | the weather to the magnetic field |
| P7 | S50 | 40 | 1.0 | the magnetic field to the sea and the Moon |
| P8 | S57 | 46 | 1.0 | the sea and the Moon to the satellites |
| P9 | S60 | 48 | 1.0 | the satellites to "could anything do this" |
| P10 | S64 | 50 | 1.5 | before the answer |
| P11 | S70 | 57 | 1.0 | the answer to the real Earth |
| total | | | 13.0 | |

## Pacing (decision 8)

Stretches in one visual mode (P plate, V vector, C card), at 150 and at 140 words a minute. Limit 40 s. Longest above.

| Stretch | Mode | Shots | Seconds at 150 | Seconds at 140 |
|---|---|---|---|---|
| 1 | plate | 01 to 05 | 35.1 | 37.5 |
| 2 | vector | 06 | 12.0 | 12.9 |
| 3 | plate | 07 to 08 | 18.0 | 19.3 |
| 4 | vector | 09 to 12 | 36.0 | 38.6 |
| 5 | plate | 13 | 7.6 | 8.1 |
| 6 | vector | 14 | 14.7 | 15.6 |
| 7 | plate | 15 to 16 | 16.4 | 17.6 |
| 8 | vector | 17 | 11.2 | 12.0 |
| 9 | plate | 18 to 19 | 31.1 | 33.2 |
| 10 | card | 20 | 7.0 | 7.4 |
| 11 | vector | 21 to 22 | 24.8 | 26.6 |
| 12 | plate | 23 to 24 | 8.4 | 9.0 |
| 13 | vector | 25 | 6.8 | 7.3 |
| 14 | plate | 26 to 27 | 8.0 | 8.6 |
| 15 | vector | 28 | 6.4 | 6.9 |
| 16 | plate | 29 | 6.0 | 6.4 |
| 17 | vector | 30 | 16.4 | 17.6 |
| 18 | plate | 31 | 3.2 | 3.4 |
| 19 | vector | 32 to 33 | 23.0 | 24.6 |
| 20 | plate | 34 to 36 | 27.0 | 28.9 |
| 21 | vector | 37 to 38 | 28.8 | 30.9 |
| 22 | card | 39 | 12.0 | 12.9 |
| 23 | plate | 40 to 41 | 17.4 | 18.6 |
| 24 | vector | 42 | 8.0 | 8.6 |
| 25 | plate | 43 to 44 | 17.6 | 18.9 |
| 26 | vector | 45 to 46 | 23.8 | 25.4 |
| 27 | plate | 47 to 48 | 21.4 | 22.9 |
| 28 | vector | 49 | 13.2 | 14.1 |
| 29 | card | 50 | 11.9 | 12.6 |
| 30 | plate | 51 to 52 | 18.8 | 20.1 |
| 31 | vector | 53 | 12.4 | 13.3 |
| 32 | plate | 54 to 55 | 13.2 | 14.1 |
| 33 | card | 56 | 2.4 | 2.6 |
| 34 | plate | 57 | 4.2 | 4.4 |
| 35 | vector | 58 | 12.0 | 12.9 |
| 36 | plate | 59 | 7.2 | 7.7 |
| 37 | vector | 60 to 61 | 19.6 | 21.0 |
| 38 | plate | 62 | 7.2 | 7.7 |
| 39 | card | 63 | 4.5 | 4.5 |

The three long vector stretches the review names are broken as follows: v2 shots 07 to 12 (0:57 to 1:50) by the plate shots 08 and 13; the 59 s case-two cross-section by the plates 15, 16, the vector shot 17, the plate shots 18 and 19 and the card 20; and v2 shots 18 to 37 (3:09 to 7:06) by plates at every section (sky, weather, magnetic field, sea, satellites). The end of the film (v2 shots 46 to 50, 40 s of charts) now alternates moving plate, chart, plate, vector, chart and plate.

## Templates (9, as v2; T2 and T8 are replaced)

| Template | Lane | Shots | What is parameterised |
|---|---|---|---|
| T1 Plate | earth-scene | 01, 02, 03, 04, 05, 07, 08, 13, 15, 16, 18, 19, 23, 24, 26, 27, 29, 31, 34, 35, 36, 40, 41, 43, 44, 47, 48, 51, 52, 54, 55, 57, 59, 62 | Blender plate, STILL (push, drift, reverse push) or MOVING (spin, braking, cloud-layer rate); view from the plate table |
| T2 Overlay | manim (alpha layer) | 01, 02, 03, 04, 05, 07, 08, 13, 15, 29, 31, 34, 35, 36, 40, 51, 57, 59, 62 | labels, arrows, dials, panels and glyphs composited over a plate; positions from the shot spec camera basis. Replaces v2 T2 Horizon (a ground-level scene the lanes cannot make) |
| T3 Vector | manim | 06, 09, 14, 33, 52, 60 | arrows and glyph pictograms on a ground bar |
| T4 Chart | manim | 58, 61 | axis-from-zero chart; data, units, zoom note, markers keyed to words |
| T5 Cross-section | manim | 16, 17, 18, 19, 37, 53 | meridian cross-section with the caption "schematic, not to scale"; bulge factor kept in the spec, never shown as a number |
| T6 Orbit | manim | 21, 22, 28, 41, 42, 43, 44, 45, 46, 47, 48, 55 | top-down or pole-on diagram: Earth, Moon, bulges, ring, satellite dot |
| T7 Comparison | manim | 10, 11, 12, 25, 30, 32, 38, 49 | bar pairs, timescale bars, text equalities |
| T8 Inset | manim (alpha layer) | 23, 24, 26, 27, 54 | latitude-band inset (no coastlines) and year clock; replaces v2 T8 Map data, which needed a coastline dataset |
| T9 Title card | title-card (manim) | 20, 39, 50, 56, 63 | text card on the shared background with slow constant motion (so a held card still changes within 6 s) |

## Datasets and assets still to source

| # | Dataset | Needed for | Status |
|---|---|---|---|
| 1 | Night lights: NASA Earth Observatory 'Earth at night' (Suomi NPP, 2012) via Wikimedia Commons, `The earth at night.jpg`, public domain per the Commons record | PL-9, PL-10 (R05, R06) | recorded in `render/assets.md` section 10 (3840 px, sha256 pinned), licence recorded, clearance pending; attribution line must add NASA Earth Observatory; a higher resolution copy is to source if close views soften |
| 2 | Cloud-only layer from NASA Visible Earth | every plate with clouds, PL-11 especially (R04) | the render lane has an estimate derived from a baked composite (`assets.md` section 9, mean cover 0.22, nothing poleward of about 70 degrees); it is data, not procedural, but the real cloud-only layer is to source if the estimate fails R04; the NASA host is blocked in this environment |
| 3 | Day map above 3840 px (21600 x 10800 original) | PL-7, PL-8, PL-11 (close or limb views) | to source; throttled so far; 3840 px is about 10 km a pixel at the equator, soft in oblique and limb views |
| 4 | Star positions | none | not needed: star dots in the overlay and the faint points in PL-7, PL-8, PL-11 are invented, no constellation is named; if a real sky is ever wanted, a public-domain catalogue (for example the Hipparcos or Yale bright star catalogue) would be a dataset to source and a decision to take |
| 5 | Coastline or land outline | none | dropped: the sunrise map of v2 shot 21 is replaced by a latitude-band inset with no coast, land or sea (answers R-B2) |

Already recorded and enough: Blue Marble day map (`assets.md` sections 1 and 8), derived water mask, WGS 84 constants. Rights: every dataset is 'licence recorded, clearance pending' (the owner's gate, R-E1, R-E2).

## On-screen numbers and their rows (R-A2)

| On screen | Row |
|---|---|
| 1,674 km/h, 1,184 km/h, 465 m/s, 0 at the pole | A2.1, F-03 |
| 100 m/s (NASA's listed maximum wind), more than 4 x | F-04.3, A2.10 |
| 24 x (escape speed over the equator's speed) | F-07.2, A2.10 |
| about a third of a percent, zoomed axis 0 to 0.5 per cent | F-06.2, A2.2 |
| 6,378 km, 6,357 km, about 21 km | F-08.3, A2.3 |
| 600 million years, about 22-hour day | F-10.7, F-10.8 |
| 23 h 56 min, 24 h | F-02.2, F-02.3, A2.4 |
| a little less than one degree a day | F-32, A2.14 |
| 66.56 degrees (inset only) | A2.20 |
| about 27 days | F-15.3, A2.15 |
| about half the year | A2.12 |
| about 29.5 of our days, -178 C, +117 C | F-15.2, F-15.3, A2.11 |
| about 12 x, a year | F-13.2, F-15.3, A2.13 |
| 30,000 years, 243 days, 59 days | F-19.2, F-20.2, F-20.5 |
| 12 h 25 min, about every 13.7 days | F-21.2, F-21.4, A2.6 |
| 3.8 cm a year | F-22.2, F-22.3 |
| 35,786 km | F-33, F-25.2, A2.5 |
| 2.14 x 10^29 J, roughly 360 million years, 2024 rate | F-27, F-28.2, A2.8 |
| about 2 ms, 86,400 s, 2015, around 1820 | F-23 |
| 1.78 ms per century (720 BC to AD 2015), 1.09 ms per century (1680 to 2020) | F-35, F-23.8, F-23.7 |

The two 'about two thousandths' figures use different units, axes and colours: shot 58 plots the excess of the day over 86,400 s in milliseconds on a zoomed axis from zero (amber), shot 61 plots the growth of the day in milliseconds per century from zero (teal).

## Risks (what could still fail a contract requirement)

| Requirement | Risk |
|---|---|
| R-ref-R01 to R04, R-D4, X-EF-H2 | The render lane's own stills are BELOW R01 to R04 (`earth-ref-stills-review-20261217.md`): blown glint, blobby white clouds, no Sun or warm scattering at the limb, no twilight gradient. Plates PL-1, PL-7, PL-8 and PL-11 depend on the correction round (real Sun and atmosphere, rebuilt clouds, grain removed). If that round does not reach COMPARABLE, those four references fail whatever this plan does; no plate from the first round is accepted for the film. |
| R-ref-R06, R-ref-R05 | R06 has a blend patch at the terminator and R05 clipped highlights; both are COMPARABLE only on the reviewer's reading, and the maker and the principal rate R06 BELOW. PL-9 and PL-10 need the smooth-step terminator blend and the highlight roll-off. |
| R-D3 | At 140 words a minute the master is 10:14.5 and fails by 14.5 s; the plan holds only if the real narration runs at 143 words a minute or faster including the pauses. The voice must be measured before the freeze. |
| R-D1 | Six seconds without change is judged on the master. Every shot lists its cues at no more than 5.5 s apart at 150 (6.0 s at 140), but still plates with a slow push count as little change; a reviewer may call a long label hold a static interval. Cards need the shared background to move continuously. |
| R-B1, R-D5 | Moving clips: the render lane measured flicker at slow turn rates with 24 samples. MV-1 turns 20 degrees a second, MV-2 and MV-3 drift slowly; each needs more samples or a temporal denoise before it is accepted. Moving time is 28.2 s, so a re-render costs little; 24 fps frame counts are in the plate table. |
| R-A4, X-FS-1 | Tags name the picture's subject, not the sentence: S29 and S31 mix a stopped-Earth picture with spoken today-facts only where the shot says so, and S25 to S26 and S30 carry 'Today' inside case three. A reviewer reading the tag against the sentence may disagree; the alternative is a fifth tag, which the decision does not allow. |
| R-B4, R-A4 | Shot 34 and 35 use a STILL plate while the narration mentions winds; no wind is drawn moving. If a reviewer reads 'air is said to move' strictly, these two shots (21.0 s) would have to become vector or MOVING (the moving cap has 16.8 s spare). |
| R-A2 | The on-screen number list above is the plan's own pass; the contract wants a regex pass over the finished text. 'A year' for a stopped Earth's day (shot 32) is the spoken wording of F-13.2 (365.256 d), not a new number. |
| R-B3 | Shots 12 and 58 use zoomed axes that are labelled; a reviewer who wants the unzoomed bar as well would need a second panel. The cross-section shots keep the bulge factor in the spec and never on screen, so R-B1's 'labelled factor' route is not used; the plate itself is true WGS 84 flattening. |
| R-B2, X-FS-2 | The latitude-band inset (shots 23 and 54) shows where the Sun rises in the west (A2.20) with no land or sea; the pole-on tide shots draw a Moon and bulges that are not to scale. Both are labelled schematic; a reviewer could still call the polar hatching a 'map'. It carries no coastline. |
| R-E1, R-E2, X-EF-H6 | Clearance is pending for every dataset; the Commons records are secondary to NASA's. The end card credits NASA and says no endorsement; no NASA insignia anywhere. Night lights and the cloud estimate are the weakest provenance. |
| Render cost | Eleven new still renders and three clips at 1080p to 4K need a GPU (the CPU box takes 80 to 240 s a still and about 56 s a frame; the plan's 28.2 s of moving time is about 677 frames, roughly 11 CPU hours). Not started; the owner's GPU rule applies. |
| PL-6 and PL-12 | The pole-on view has no cloud data poleward of about 70 degrees, so its cap is plain; the geostationary view puts the globe at about a quarter of the frame height. Both are honest but plain; they carry tide and satellite overlays in 9 shots between them. |

## Self-check (mechanical; throwaway script, not in the repository)

Run from the scratchpad after the tables above were written; the script re-reads this file, the tables and `script-v7.md`, nothing else. Output pasted verbatim:

```text
sentences: 75 in script, each covered exactly once, in order; word stream 1393 = 1393; splits inside a sentence: [29, 31, 68]
shots: 63; shot durations sum to 574.7 s; master 574.7 s (9:34.7) at 150 wpm, inside 8:00 to 10:00: True
master at 140 wpm: 614.5 s (10:14.5); passes ten minutes: True, by 14.5 s
words per shot fit their slot at 150 wpm: every shot has duration = 0.4 s x words + pause (+ end card); 62 spoken shots
pauses: 13.0 s in 11 pauses (need 12.0)
cues: 357; longest gap between changes 4.0 s at 150 (limit 5.5), 4.3 s at 140 (limit 6.0)
longest stretch in one visual mode: 36.0 s at 150, 38.6 s at 140 (limit 40)
moving seconds: 28.2 (cap 45)
plate share: 267.8 s of 574.7 s = 46.6% (need 35%); tier A 28.0%, tier B 18.5%
distinct still plates: 12; moving clips: 3
references R01 to R06 exposed: R01, R02, R03, R04, R05, R06
lane seconds at 150: earth-scene 267.8, manim 269.1, title-card 37.8
case tags: every shot has exactly one of the four tags
problems: none
```
