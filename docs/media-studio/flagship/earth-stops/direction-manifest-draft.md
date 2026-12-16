# Direction manifest (DRAFT, not approved): What Would Happen If Earth Stopped Rotating?

Runtime plan 9:00 (540 s). The script is about 548 s of narration at 150 wpm (1,368 words), so the timing below needs a pacing pass against the real recording; shot lengths will flex by a few per cent. Lanes: `deterministic` (Blender/Manim/data visualisation), `open-weight` (open-weight generative video), `premium` (premium hosted generative video). Rule: any shot that carries a number, a map, or a measured quantity is deterministic. Generative shots carry no numbers, no labels, and no geography that must be correct; they are mood, texture and scale.

| # | beat | time | on screen | lane | why this lane | must be physically accurate | claims |
|---|---|---|---|---|---|---|---|
| 01 | Hook | 0:00-0:08 | Globe turning, equator highlighted, velocity arrow and "1,670 km/h" label | deterministic | carries a number and a rotating globe | WGS 84 flattening (exaggerated only if labelled), rotation direction west-to-east, one turn per sidereal day in the underlying clock | F-01, F-02 |
| 02 | Hook | 0:08-0:15 | Low camera on an equatorial coast, air and sea moving together, then the ground stills | premium | cinematic mood, no numbers | none beyond: sea and air move in the same direction; no text | F-04 |
| 03 | Beat 1 | 0:15-0:40 | Three-panel diagram: sudden stop / gradual slowdown / already stopped, with timeline | deterministic | structural graphic, Manim | scenario definitions match F-11/F-12/F-13 wording | F-11, F-12, F-13 |
| 04 | Beat 2 | 0:40-1:00 | Globe with speed bars by latitude, falling to zero at the pole | deterministic | map and numbers | speed = v_eq x cos(latitude); v_eq 1,670 km/h | F-01, F-03 |
| 05 | Beat 2 | 1:00-1:20 | Ordinary calm day: a city, a harbour, people unaware of motion | open-weight | atmosphere, no numbers; bulk footage | no sign of motion; no readable text, no flags/signs | F-04 |
| 06 | Beat 3 | 1:20-1:45 | Ground halts; a wall of wind and dust sweeps east over a stopped landscape | premium | hardest cinematic shot, hero moment | air moves east (the old rotation direction) over the stopped ground; flow direction consistent across cuts | F-04 |
| 07 | Beat 3 | 1:45-2:10 | Latitude wind chart: relative wind speed over a stopped Earth, schematic with caveat caption | deterministic | carries numbers | cosine scaling only; caption "order of magnitude, not a model"; no invented peak value beyond F-04 | F-03, F-04 |
| 08 | Beat 3 | 2:10-2:40 | Ocean surge strikes an east-facing coast | open-weight | water texture, no numbers | surge arrives from the west and strikes east-facing shores; no wave height claimed | F-05 |
| 09 | Beat 3 | 2:40-3:00 | Gravity vs spin: water settling, "gravity stays" visual | open-weight | conceptual, no numbers | no object leaves the ground; no label on gravity strength | F-06, F-07 |
| 10 | Beat 4 | 3:00-3:40 | Cross-section of the oblate Earth, bulge exaggerated and labelled "not to scale", with the 21 km figure | deterministic | geometry and a number | 21 km radial excess (equator vs pole); exaggeration factor stated on screen | F-08, F-09, F-10 |
| 11 | Beat 4 | 3:40-4:05 | Ocean redistribution animation: water leaves equator toward poles, drawn from public topography/bathymetry data | deterministic | map, data-driven | land and sea masks from a licensed public dataset; equatorial belt of land and two polar oceans consistent with the Esri map; stage labelled "illustrative model, not a prediction" | F-11, F-12 |
| 12 | Beat 4 | 4:05-4:30 | Slow, dreamlike view of a new coastline emerging from water | premium | cinematic mood | no geography claim; no text | F-11 |
| 13 | Beat 5 | 4:30-5:00 | Orbit diagram: Earth circling the Sun, subsolar point sliding once around the globe in one year; day/night bands by latitude | deterministic | geometry | one solar day = one year; tilt about 23.4 degrees stated only once F-14 tilt is sourced; polar behaviour shown correctly or omitted | F-13, F-14 |
| 14 | Beat 5 | 5:00-5:30 | Time-lapse contrast: blazing day side, frozen dark side | open-weight | texture, mood | no temperature figures on screen; no unsupported claims about habitability | F-14, F-15 |
| 15 | Beat 6 | 5:30-5:55 | Coriolis diagram: air deflected right/left, zero at the equator, storm spin; no-spin variant | deterministic | physics diagram | deflection right in the northern hemisphere, left in the southern; zero at equator; hurricane band lower limit about 5 degrees | F-16, F-17 |
| 16 | Beat 7 | 5:55-6:20 | Dipole field lines plus a timescale bar with an uncertainty band and "not established" label | deterministic | disputed science, must be drawn restrained | show decay without flow about 30,000 yr as an upper-bound style bar, no claim for the stopped case; Venus 243 d as marker | F-18, F-19, F-20 |
| 17 | Beat 8 | 6:20-6:45 | Moon above ocean, two tidal bulges seen from the pole, then the slower rhythm | open-weight | atmosphere; accuracy handled by the inserted deterministic overlay in editing if needed | two bulges (near and far), not one; Moon motion slow | F-21 |
| 18 | Beat 9 | 6:45-7:05 | Geostationary ring at 35,786 km, satellites hover, then drift against a still ground | deterministic | scale and number | ring at 35,786 km; orbital radius to scale with Earth's radius | F-25, F-26 |
| 19 | Beat 10 | 7:05-7:35 | Energy comparison: 2.14e29 J vs 620 EJ/yr, years bar | deterministic | numbers | arithmetic per sources.md A1 | F-27, F-28, F-29 |
| 20 | Beat 11 | 7:35-8:00 | Day-length chart: about 2 ms per century with uncertainty, 27 leap seconds marker | deterministic | data visualisation | y-axis honest; ms scale; no extrapolation to a stop | F-23, F-24 |
| 21 | Beat 12 | 8:00-8:25 | Summary: three scenarios on three globes, then a warm dawn | premium | emotional landing | no new facts | F-04, F-11, F-13 |
| 22 | Beat 12 | 8:25-9:00 | Pull-back to the real Earth, slow turn, end card | premium | resolution, brand | real, slow rotation; no numbers except those already verified | F-23 |

## Resulting mix

| lane | seconds | per cent | target | delta |
|---|---|---|---|---|
| deterministic | 298 | 55.2% | 55% | +0.2 |
| open-weight | 125 | 23.1% | 25% | -1.9 |
| premium | 117 | 21.7% | 20% | +1.7 |
| total | 540 | 100% | | |

(Shots 01,03,04,07,10,11,13,15,16,18,19,20 are deterministic = 8+25+20+25+40+25+30+25+25+20+30+25 = 298 s.)

## Notes for the reviewer

- Shot 06 text is deliberately blunt: the physical direction is air moving east (the direction of the old rotation) relative to stopped ground. Generative models will tend to get this wrong; plan retries and a frame-by-frame direction check (this is a rejected-attempt risk, budget accordingly).
- Shot 11 depends on a licensed topography/bathymetry source; none chosen yet (open question Q5).
- Generative shots must be prompted without text, flags, landmarks or identifiable people.
- Cost, GPU and model choices are not made here.
