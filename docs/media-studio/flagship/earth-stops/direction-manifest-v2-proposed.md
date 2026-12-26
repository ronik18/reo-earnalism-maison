# Direction manifest v2 (PROPOSED, deterministic first): What Would Happen If Earth Stopped Rotating?

Status: proposal by the freeze-readiness worker, 17 December 2026. Not approved. Supersedes nothing: `direction-manifest-draft.md` (30 shots, built for an older cut) stays untouched.

## Basis

- Text: `script-v7-proposed.md` (1,376 spoken words). If v7 is not accepted, v6 differs by ten sentences and the shot times move by under 4 s in total; re-time from the table, the shot structure stands.
- Timing: narration at 145 words per minute (an assumption, not a measurement of the voice). Running time 569.4 s (9:29.4). Every shot boundary is a sentence end, except the one split inside sentence 29 (at 219.3 s, after "set in the east", estimated from word position). Shot times are the sum of their sentences' word counts divided by 145 wpm times 60; the title and end cards sit outside this runtime and gate D3's 10:00 ceiling leaves about 30 s for them. Re-time every shot when the real voice file exists.
- AD-19 (`P0_CRITICAL_PATH.md`): the first cut is deterministic. Every shot here is `earth-scene` (Blender, `render/earth_spec.py`), `manim`, `map-data` or `title-card`. There is no generative shot, no premium lane and no open-weight lane; the 13 old generative shots are redesigned or dropped below.
- Rule on numbers: a number appears on screen only where the narration says it, or where it has a register row (F-nn / P-nn) or a numbered calculation (A2.n) in `sources.md`. The register rows are named in the last column. Where a row exists but the narration does not say the figure, the table says so.
- Sky and sunrise shots: the observer sits equatorward of 66.56 degrees (A2.20); "almost everywhere" is the spoken claim and the map shot (T8) shows where it fails.
- Data: only the NASA Blue Marble colour map is recorded in `render/assets.md`. The water mask is derived from colour. Clouds and stars are procedural. Anything else is marked "to source".
- No shot runs longer than 19.4 s; the 20 s limit holds, and every shot lists its internal on-screen change.

## Shot plan (50 shots)

| Shot | Start | End | Dur (s) | Sentences | On-screen content and line | Lane | Template | Camera / animation move | Data needed | Claims covered (ids from the tags) |
|---|---|---|---|---|---|---|---|---|---|---|

| 01 | 0:00.0 | 0:06.2 | 6.2 | S01 | Globe turning west to east, equator line, east-pointing arrow labelled "1,674 km/h" | earth-scene | T1 Globe | Slow orbit camera, arrow grows from the equator | Blue Marble map (in assets.md) | F-01.3, A2.1 |
| 02 | 0:06.2 | 0:15.3 | 9.1 | S02-S03 | No text. Camera drops to the equator; air and sea particles drift with the surface; at the last beat the surface tiles freeze and the particles go on | earth-scene | T1 Globe | Dolly in, then freeze-and-continue at 9.9 s | Blue Marble map; procedural clouds (in assets.md) | P-02 |
| 03 | 0:15.3 | 0:31.0 | 15.7 | S04-S05 | Fixed star field; the globe turns to rest against the stars ("not against the Sun"); three tiles in turn: "Case 1: the ground stops", "Case 2: a slow fade", "Case 3: no spin left" | title-card | T9 Title card | Tiles appear at 23.6 s, 26.5 s, 29.0 s (spoken order) | Star positions: to source (procedural stars acceptable if no constellation is named) | none (framing) |
| 04 | 0:31.0 | 0:34.8 | 3.7 | S06 | Ground-level procedural scene facing north: terrain disc, water plane, dust streaks. The ground halts by 33.5 s; the water plane and dust keep moving east. Case title lower third | earth-scene | T2 Horizon | Locked camera; ground stop eased over 1.5 s | Procedural terrain and water (no dataset) | none (framing) |
| 05 | 0:34.8 | 0:47.2 | 12.4 | S07 | Bus pictogram brakes; a passenger dot keeps going; then the same at ground level: arrows for air and sea continuing east over a stopped ground bar. Text: "Newton's first law" | manim | T3 Vector | Pictograms slide; arrows grow on "carry on east" | none | P-01 |
| 06 | 0:47.2 | 0:56.7 | 9.5 | S08 | Stopped globe; east-pointing speed arrow at the equator labelled "1,674 km/h" | earth-scene | T1 Globe | Camera pulls back; arrow pulses once | Blue Marble map | P-01, A2.1 |
| 07 | 0:56.7 | 1:05.8 | 9.1 | S09 | Speed against latitude: cosine curve; markers "1,674 km/h" at the equator, "1,184 km/h" at 45 degrees, 0 at the poles; y-axis from zero, units labelled | manim | T4 Chart | Curve draws left to right; markers drop on the spoken numbers | none | F-03, A2.1 |
| 08 | 1:05.8 | 1:14.5 | 8.7 | S10 | Abstract car, boulder and person glyphs (no faces, no identifiable people) on a still ground bar, each sliding east with the same-length arrow; label "same starting speed" | manim | T3 Vector | Glyphs slide together | none | P-01, A2.1 |
| 09 | 1:14.5 | 1:25.7 | 11.2 | S11-S12 | Two bars: equator speed against the fastest wind speed NASA lists (row F-04.3), label "more than 4x"; y-axis from zero. Then a card "A starting speed, not a forecast" | manim | T4 Chart | Bars grow; card at 82.3 s | none | F-04.3, A2.1, A2.10 |
| 10 | 1:25.7 | 1:32.7 | 7.0 | S13 | Escape speed against the spin speed: "24 x" with a bar pair; text "Nothing would be flung into space" | manim | T7 Comparison | Bars grow | none | F-07.2, A2.10 |
| 11 | 1:32.7 | 1:49.7 | 17.0 | S14-S15 | Equator weight bar: "about a third of a percent" heavier; at 101.8 s a text card "Not modelled: what friction and coastlines would do" (the [unknown] sentence) | manim | T7 Comparison | Bar grows; card replaces it at 101.8 s | none | F-06.2, A2.2 |
| 12 | 1:49.7 | 2:03.3 | 13.7 | S16 | Ground bar stopped; arrows for air, sea and core still turning; some spin returns to the ground bar; label "spin is conserved" | manim | T3 Vector | Arrows curve back into the ground bar | none | P-03 |
| 13 | 2:03.3 | 2:20.3 | 17.0 | S17-S18 | Case-two title tile, then an oblate cross-section marked "not to scale": 6,378 km and 6,357 km radii, "about 21 km" bulge | manim | T5 Cross-section | Title 0 to 6.2 s; bulge exaggeration grows with a "not to scale" tag | none | F-08.3, A2.3 |
| 14 | 2:20.3 | 2:31.9 | 11.6 | S19-S20 | Centrifugal arrow on the cross-section; then a timeline marker "600 million years ago: about 22-hour day (one estimate)" | manim | T5 Cross-section | Arrow at 140.3 s; marker at 144.8 s | none | F-10.2, F-10.4, F-10.7, F-10.8 |
| 15 | 2:31.9 | 2:47.2 | 15.3 | S21-S22 | Schematic meridian cross-section "slow spin-down (schematic)": rock and sea bulges shrink together as a spin dial falls; conditional text "slowly enough for rock to flow" | manim | T5 Cross-section | Both bulges shrink in step | none | F-10.4, F-10.6, F-10.3, P-06 |
| 16 | 2:47.2 | 3:02.1 | 14.9 | S23 | Same section, "faster than rock can flow (schematic, not a prediction)": rock bulge stays, the sea loses part of its hold at the equator and moves toward the poles | manim | T5 Cross-section | Sea layer slides poleward | none | F-10.2, P-06 |
| 17 | 3:02.1 | 3:09.5 | 7.4 | S24-S25 | Card "Case three: no spin left anywhere", then "The sky" | title-card | T9 Title card | Card swap at 188.3 s | none | none (framing) |
| 18 | 3:09.5 | 3:22.8 | 13.2 | S26-S27 | Top-down Earth and Sun: one turn against the stars "23 h 56 min", the Sun needs "24 h"; then the star field is held fixed | manim | T6 Orbit | Earth turns once, mark returns; stars freeze at 198.2 s | none | F-02.2, F-02.3, F-32, A2.14 |
| 19 | 3:22.8 | 3:33.9 | 11.2 | S28 | Orbit diagram, stars fixed: the Sun's apparent position creeps eastward "a little less than one degree a day" | manim | T6 Orbit | Sun marker advances along the ecliptic | none | F-32, A2.14 |
| 20 | 3:33.9 | 3:39.3 | 5.4 | S29 | Fixed star dome over a flat horizon; the Sun rises in the west and sets in the east, compressed time; no text. Observer equatorward of 66.56 degrees | earth-scene | T2 Horizon | Time-lapse; ends 219.3 s | Star positions: to source | F-13.2, F-31, F-32, A2.4, A2.14, A2.20 |
| 21 | 3:39.3 | 3:42.6 | 3.3 | S29 | World map shaded where the Sun rises in the western half (nearly everywhere); the exceptions poleward of 66.56 degrees hatched; caption "almost everywhere"; no percentage shown (the narration does not say it) | map-data | T8 Map data | Shading wipes in | Coastline vector: to source (A2.20 geometry is computed) | F-13.2, F-31, F-32, A2.4, A2.14, A2.20 |
| 22 | 3:42.6 | 3:50.1 | 7.4 | S30 | Check sum: the same sum for today's Earth returns "24-hour day"; no other numbers | manim | T7 Comparison | Two bars add to the check mark | none | F-02.2, F-02.3, F-31, A2.4, A2.18 |
| 23 | 3:50.1 | 4:05.0 | 14.9 | S31-S32 | Bars "up about half the year / down about half" for latitudes 0, 45, 90 (A2.12); at 238.3 s a marker for the Moon's lap of the fixed sky, "about 27 days" (A2.15) | manim | T4 Chart | Bars at 230.1 s; marker at 238.3 s | none | F-13.2, A2.12, F-15.3, A2.15 |
| 24 | 4:05.0 | 4:11.2 | 6.2 | S33 | Text card: "Not modelled: how hot, how cold" (the [unknown] sentence) | title-card | T9 Title card | Fade in | none | none (framing) |
| 25 | 4:11.2 | 4:28.1 | 17.0 | S34 | Moon, day "about 29.5 of ours"; temperature bar from minus 178 to plus 117 degrees Celsius | manim | T7 Comparison | Day bar at 251.2 s, temperature bar at about 260 s | none | F-15.2, F-15.3, A2.11 |
| 26 | 4:28.1 | 4:43.9 | 15.7 | S35-S37 | Text "Earth: atmosphere today" beside the Moon bar; then "year-long day: about 12 x the Moon's"; then "a sense of scale only" | manim | T7 Comparison | Text swaps at 274.3 s and 279.7 s | none | F-38, F-15.2, F-13.2, F-15.3, A2.13 |
| 27 | 4:43.9 | 4:57.1 | 13.2 | S38-S39 | Single back-and-forth cell between equator and pole, label "textbook picture, equator heated as today (NOAA)" | manim | T3 Vector | Arrows loop | none | F-17.4 |
| 28 | 4:57.1 | 5:09.1 | 12.0 | S40 | Coriolis diagram: deflection right in the north, left in the south, zero at the equator | manim | T3 Vector | Arrows draw in | none | F-17.2, F-17.3, P-04 |
| 29 | 5:09.1 | 5:15.3 | 6.2 | S41-S42 | "Then the magnetic field." then the question "Without spin, does the field vanish?" | title-card | T9 Title card | Card swap at 310.8 s | none | none (framing) |
| 30 | 5:15.3 | 5:26.1 | 10.8 | S43-S44 | Earth cross-section: liquid core, spin arrow, convection columns along the axis, labelled schematic; NASA wording as a quote line | manim | T5 Cross-section | Columns draw in at 321.1 s | none | F-18.5, F-18.3, F-18.4, F-34 |
| 31 | 5:26.1 | 5:45.1 | 19.0 | S45-S46 | Timescale bar "about 30,000 years (Deguen and Lasbleis, no flow at all)"; at 338.5 s "limiting case, not a forecast" | manim | T7 Comparison | Bar fills left to right | none | F-19.2, F-19.3 |
| 32 | 5:45.1 | 5:57.5 | 12.4 | S47-S48 | Markers "Venus, 243 d: no field of its own", "Mercury, 59 d: field, weaker than ours" | manim | T7 Comparison | Markers at 345.1 s and 350.9 s | none | F-20.2, F-20.5 |
| 33 | 5:57.5 | 6:06.6 | 9.1 | S49-S50 | "Not answered: a core with no spin", then "The sea and the Moon" | title-card | T9 Title card | Card swap at 364.1 s | none | none (framing) |
| 34 | 6:06.6 | 6:22.8 | 16.1 | S51-S52 | Top-down Earth and Moon with two tidal bulges (near and far); a coast marker carried through them "high tide about every 12 h 25 min" | manim | T6 Orbit | Earth turns; coast marker passes bulges | none | F-21.2, P-05, F-21.4 |
| 35 | 6:22.8 | 6:42.2 | 19.4 | S53-S54 | Tide timeline: today every 12 h 25 min against "about every 13.7 days" on a stopped Earth; lower third "assumes the water follows the Moon; the Sun's tides ignored" | manim | T4 Chart | Two timelines, second at 382.8 s; lower third at 396.8 s | none | P-05, F-15.3, A2.6 |
| 36 | 6:42.2 | 6:48.8 | 6.6 | S55 | Moon receding from today's Earth, label "3.8 cm a year" | manim | T6 Orbit | Moon marker drifts out | none | F-22.2, F-22.3, F-22.6 |
| 37 | 6:48.8 | 7:05.8 | 17.0 | S56 | Stopped Earth, Moon circling faster than the ground turns, tidal bulge trailing behind, Moon spiralling in, Earth spin arrow growing; side inset "Phobos is nearing Mars", no number | manim | T6 Orbit | Spiral draws in; inset at 421 s | none | F-36, A2.19, P-03, F-15.3, F-22.5 |
| 38 | 7:05.8 | 7:12.0 | 6.2 | S57-S58 | Equator ring at "35,786 km" with satellites hovering over fixed points | earth-scene | T1 Globe | Camera tilts to the ring | Blue Marble map; A2.5 geometry | F-33, F-25.2, F-30.2, A2.5 |
| 39 | 7:12.0 | 7:26.9 | 14.9 | S59 | Stopped ground; the satellite sweeps once round in "23 h 56 min" past every place on the equator; hover dot replaced by a sweeping dot | earth-scene | T1 Globe | Camera follows the ring | Blue Marble map | F-30, F-30.2, A2.5 |
| 40 | 7:26.9 | 7:39.7 | 12.8 | S60-S61 | Energy bar "2.14 x 10^29 J" and a years bar "roughly 360 million years" against the world's total energy supply in 2024 (no figure for the supply, the narration gives none) | manim | T7 Comparison | Bars at 449.0 s | none | F-27, F-28.2, A2.8 |
| 41 | 7:39.7 | 7:50.5 | 10.8 | S62-S63 | "Something outside Earth would have to take that spin away", then "This film does not claim any way to make it happen" | title-card | T9 Title card | Card swap at 465.9 s | none | P-03 |
| 42 | 7:50.5 | 8:09.9 | 19.4 | S64-S65 | Answer panel 1: loose glyphs moving east over a still ground bar (re-use of shot 08 assets) | manim | T3 Vector | Glyph slide; panel title at 470.5 s | none | P-01, P-03, A2.1 |
| 43 | 8:09.9 | 8:22.3 | 12.4 | S66 | Answer panel 2: a planet rounding out in a smooth ocean (re-use of shot 15 assets) | manim | T5 Cross-section | Bulge shrinks | none | F-10.3, F-10.4, F-10.6, P-06 |
| 44 | 8:22.3 | 8:36.0 | 13.7 | S67 | Answer panel 3: the Sun rises in the west over a fixed star dome; "almost everywhere" lower third; a small Moon-tide arrow appears at the end | earth-scene | T2 Horizon | Time-lapse; arrow at 512 s | Star positions: to source | F-32, F-31, A2.4, A2.20, F-36, A2.19, P-03 |
| 45 | 8:36.0 | 8:41.8 | 5.8 | S68-S69 | The real Earth: a slow ordinary turn at the terminator; no text | earth-scene | T1 Globe | Slow orbit camera | Blue Marble map; procedural clouds | none (framing) |
| 46 | 8:41.8 | 8:54.2 | 12.4 | S70 | Day-length chart: marker "86,400 s", the average day "about 2 ms longer" (NASA 2015), "since around 1820" | manim | T4 Chart | Marker drops at 525 s | none | F-23 |
| 47 | 8:54.2 | 9:01.7 | 7.4 | S71 | Same chart: scatter band of individual days "unpredictable" | manim | T4 Chart | Band widens | none | F-23 |
| 48 | 9:01.7 | 9:09.5 | 7.9 | S72 | Ocean tide flow arrows braking a turning Earth; label "Tides: main brake; the Moon: biggest influence" | manim | T3 Vector | Arrows draw in | none | F-22.6, F-21.5 |
| 49 | 9:09.5 | 9:21.9 | 12.4 | S73 | Ms per century: ancient records (F-35) against the shorter modern record (F-23.8); y-axis from zero | manim | T4 Chart | Bars grow | none | F-35, F-23.8, F-23.7 |
| 50 | 9:21.9 | 9:29.4 | 7.4 | S74 | Final image: pull back from the real Earth, ocean glint, slow turn; end card is outside the runtime | earth-scene | T1 Globe | Pull back over 7.5 s | Blue Marble map | F-22.7, F-22.2, F-22.3, F-30.2 |

Total: 569.4 s, equal to the narration running time 569.4 s.

Lane seconds: earth-scene 82 s (14%), manim 429 s (75%), map-data 3 s (1%), title-card 55 s (10%).

## Templates (9 reusable)

| Template | Lane | Shots (count) | What is parameterised |
|---|---|---|---|
| T1 Globe | earth-scene | 7 (01, 02, 06, 38, 39, 45, 50) | Blender globe on the Blue Marble map; camera path, arrow/ring overlays, spin rate, stop time |
| T2 Horizon | earth-scene | 3 (04, 20, 44) | Ground-level procedural scene and fixed star dome; time compression, Sun path, observer latitude (below 66.56 degrees), ground-stop time |
| T3 Vector | manim | 7 (05, 08, 12, 27, 28, 42, 48) | Arrows and glyph pictograms on a ground bar; arrow lengths and labels from a spec |
| T4 Chart | manim | 7 (07, 09, 23, 35, 46, 47, 49) | Axis-from-zero chart (curve, bars, scatter band); data array, units, markers keyed to seconds |
| T5 Cross-section | manim | 6 (13, 14, 15, 16, 30, 43) | Meridian cross-section (oblate, core, columns); bulge factor, "not to scale" tag, layer visibility |
| T6 Orbit | manim | 5 (18, 19, 34, 36, 37) | Top-down orbit diagram (Earth, Sun, Moon, tidal bulges, spiral); radii, rates, labels |
| T7 Comparison | manim | 8 (10, 11, 22, 25, 26, 31, 32, 40) | Bar pairs, timescale bars, markers and number cards; values and labels from a spec |
| T8 Map data | map-data | 1 (21) | Equirectangular or orthographic map with a computed mask; mask function, legend |
| T9 Title card | title-card | 6 (03, 17, 24, 29, 33, 41) | Text card on the shared background; text and hold time |

Template count 9; shots 50.

## Old generative shots (draft manifest, shots 02, 04, 06, 07, 13, 15, 17, 19, 21, 22, 27, 28, 30)

| Old shot | Old idea | Decision | How, or what covers the time |
|---|---|---|---|
| 02 | Low camera on an equatorial coast, calm air and sea moving with the shore | REDESIGNED | Shot 02: Blender dolly onto the equator of the Blue Marble globe; particles drift with the surface and then continue as the surface tiles freeze. |
| 04 | HERO, the stop: the ground halts, air and sea carry on | REDESIGNED | Shot 04 (T2): procedural terrain disc, water plane and dust streaks; ground halts by 33.5 s. Honest loss: no real landscape. |
| 06 | Open water, the water moving east past a still coast | REDESIGNED | Merged into shot 04: the procedural water plane scrolls east past the still shore. The separate 15 s is covered by shots 05 (Newton, bus) and 06 (speed arrow). |
| 07 | Bus brakes, loose things slide forward, vehicle and boulders move east | REDESIGNED | Shot 05 (bus pictogram) and shot 08 (car, boulder, person glyphs on a still ground bar); no photographic people. |
| 13 | Still star field, Sun creeping up over the west horizon | REDESIGNED | Shot 20 (T2): Blender fixed star dome and a Sun path; the map shot 21 (T8) shows the places where it fails. Star positions to source. |
| 15 | Neutral time-lapse of long shadows at dusk | DROPPED | The sentence it illustrated (the old climate wording) no longer exists; the 15 s of v5 are covered by shots 22 and 23 (half-year bars, 27-day lap). |
| 17 | Airless lunar surface, long shadows | REDESIGNED | Shot 25 (T7): Moon day and temperature bars; no surface footage. The v7 text calls the Moon only a sense of scale. |
| 19 | Slow glowing field lines around a dark planet | DROPPED | Covered by shot 30 (cross-section with core, spin arrow and columns), which carries the NASA sentence. Mood-only footage is not needed to fill the 11 s. |
| 21 | Abstract slow churning liquid-metal texture | DROPPED | Covered by shots 30 and 31 (cross-section, then the timescale bar); a texture would suggest a model that F-34 does not give. |
| 22 | Moon above ocean, two bulges, slower rhythm | REDESIGNED | Shot 34 (T6): top-down Earth, Moon and the two tidal bulges, accuracy by construction. |
| 27 | Three cinematic answer panels | REDESIGNED | Shots 42 to 44: the same three panels, built from the shot 08, 15 and 20 assets, no new footage. |
| 28 | Real Earth, calm dawn horizon | REDESIGNED | Shot 45 (T1): slow Blender turn at the terminator, no text. |
| 30 | Final image: pull back, ocean glint, end card | REDESIGNED | Shot 50 (T1): Blender pull-back from the globe; the glint is a specular highlight on the water mask; the end card is outside the runtime. |


## Datasets and assets still to source

| # | Dataset | Needed for | Status |
|---|---|---|---|
| 1 | Coastline or land-outline vector (for example Natural Earth, public domain; licence to be recorded) | Shot 21 (T8 map) | to source; not in `render/assets.md` |
| 2 | Star positions (a public-domain catalogue) | Shots 03, 20, 44 (fixed star dome) | to source; optional: procedural stars suffice if no constellation is named |

Already in `render/assets.md` and enough for the rest: Blue Marble colour map, derived water mask, procedural clouds. Not needed and dropped with the generative shots: night lights, bathymetry, real cloud imagery, real landscape imagery.

## Checks not made

- No render was run for this manifest; the lanes, templates and times are a plan. The 145 wpm figure is an assumption.
- The T2 time-lapse and T8 map need the observer latitude and the A2.20 mask coded into the shot spec; they are not coded yet.
- Whether the lane mix meets the acceptance contract's targets is not computed here: the old 55/25/20 split assumed generative lanes, which this plan removes. That target needs an owner or principal decision (AD-19).
