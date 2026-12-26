# Picture audit of the version 7 private master (25 December 2026)

Auditor: an AI model that made no part of the film. Candidate: `production/audiovisual/earth-stops/master-v22/media/private-master-v22.mp4` (13,323 frames), shot list `master-v22/edl/edl-v22-master.json`.

**Method and limits.** Decoded frames only: one frame per second, two frames each side of all 64 shot boundaries, selected frames at full or half size, and mean brightness of every frame. Nothing was watched in real time and nothing was heard. Motion smoothness, the feel of a cut and in-shot events shorter than a second were not judged. No frame is fully black (lowest mean luma 23.6, black being 16). The opening frame already shows the globe.

Weaknesses: **1** flat icons or cartoon discs; **2** globes that look like different planets; **3** over about 4 s with Earth tiny or dim, or the frame mostly empty; **4** hard jumps. Folder names are under `production/audiovisual/earth-stops/media/`. `comp-vNN` = `composite-master-vNN`, `diag-vNN` = `diagram-master-vNN`.

## Findings, ranked

| id | time | shots | W | what is seen | severity | smallest fix (source) |
|---|---|---|---|---|---|---|
| P01 | 6:19-7:23 | 48-52 | 2 | For over a minute the globe is a saturated, glossy blue marble with a wide blue glow and, in 48-49, a blown-out white Arctic. 47 before it is grey and half dark; 53 after it is muted and matte. | high | Re-render or grade to the look of shot 59/61: lower saturation, thin rim, no clipped cap, same cloud contrast (`diag-v22c`). |
| P02 | 0:57-1:07 | 8 | 2, 4 | A whole-disc, flat-lit, cloudless relief-map Earth with drawn latitude lines, cut in between two large cloudy close-ups (7 and 9). It reads as a school map. | high | Rebuild with the cloudy, lit Africa/Europe globe that shot 54 already uses (`comp-v15b/shot-08`). Shot 8 is outside es04, so no row found that forbids cloud. |
| P03 | 1:56-2:18 | 15-16 | 2 | Glossy deep-blue cloudless Earth with a broad glow, unlike every globe before it. | high | Keep it cloudless (es04). Match saturation, rim and sun direction to the main look (`diag-v22c`). |
| P04 | 2:05-2:18 | 16 | 1 | A large flat royal-blue disc with drafting lines sits beside the realistic globe and takes a quarter of the frame. | high | Same radii and labels on a shaded, textured cross-section (es04 requires the inset and its caption) (`diag-v22c/shot-16`). |
| P05 | 4:51-5:04 | 37, 38 | 1 | A flat cartoon core (orange disc, curled arrows, green ring) is pasted on the face of the realistic globe, then shown alone as a flat disc. | high | Use the 3D wedge cutaway style of shot 14 with the same arrows, ring and labels (`comp-v19/shot-37`, `diag-v20b/shot-38`). |
| P06 | 2:43-2:53 | 19 | 1, 3 | A plain tan "clay ball" with flat blue rings in a boxed panel, on a globe so dark it is barely there. | high | Texture and light the inset sphere from the same Earth maps (cloudless); lift the background globe (`comp-v19/shot-19`). |
| P07 | 0:39-0:48, 1:09-1:15, 7:27-7:41 | 6, 9, 54 | 1 | White outline bus, box, car, rock and stick person beside the rendered globe; about 30 s in all. | high | The glyphs are required (es03, es13); line-art style is not. Replace strokes with shaded, lit silhouettes and no faces (`diag-v22a`). |
| P08 | 3:12-3:25, 3:44-3:49 | 22, 28 | 3, 1 | Earth is about a fifth of frame height and mostly dark, inside a ring of white dots; the Sun is a yellow dot, the Moon a white dot. | high | Enlarge globe and ring to about twice the size, add fill light; use the lunar-data Moon sphere for the Moon marker (`diag-v20a`). |
| P09 | 1:15-1:38 | 10-12 | 3, 2 | A small, dim globe in the upper left with thin glowing bars; much of the frame is empty. The light appears to swap sides between 10, 11 and 12. | high | Globe at 50 per cent of frame height or more, one sun direction, brighter day side; bars unchanged (`diag-v20a`). |
| P10 | 4:29 and 4:35 | 33→34→35 | 4, 2 | The two largest brightness steps in the film: a dark diagram to a bright full-bleed satellite picture (mean +50), then to a flat blue ball (-55). | high | Do not alter the composite (R-E8). Ease the neighbours: fade out the last 8 frames of 33 and fade up the first 8 of 35 from dark, inside their own frame counts (`diag-v22b`). |
| P11 | 1:15, 1:38 | 9→10, 12→13 | 4 | A huge bright close-up cuts to a tiny dim globe on an almost empty frame, and back 23 s later. | high | P09's larger globe; open 10 and 13 with a short push from the outgoing size (`diag-v20a/shot-10`, `comp-v17/shot-13`). |
| P12 | 0:24, 0:33 | 3→4, 4→5 | 4, 3 | A large globe with stars cuts to three small, nearly black discs (lit area 24 to 10 per cent), then to one huge cropped globe with a large title tile in the middle. | high | Open shot 4 with the three globes already lit; start shot 5 nearer the size of the left globe and push in (`comp-v17/shot-04`, `comp-v18/shot-05`). |
| P13 | 2:30-2:41 | 18 | 1, 3 | A smooth blue egg-shaped cutaway floats over a very dark background globe. | medium | Put Earth-like ocean detail and the same sun on the egg, keeping the exaggeration inside the inset (es04); lift the background globe (`comp-v19/shot-18`). |
| P14 | 7:42-7:50 | 55 | 1, 2 | A flat orange-and-brown onion cutaway, a different drawing from the cutaway of 14, 20 and 39. | medium | Reuse the shot 14 cutaway artwork (`diag-v21a/shot-55`). |
| P15 | 5:40-6:13, 7:57-8:00 | 43, 45, 46, 57 | 1 | The Moon is a flat pale-grey dot with dashed circles around a photo-like globe; 46 adds a crossed-out Sun doodle. | medium | Use the small lunar-data Moon render as the marker (the Moon stays a render from NASA data; es10 asks only for a marker) (`comp-v19`, `comp-v15b/shot-57-tide`). |
| P16 | 4:44-4:51, 5:34-6:13 | 36, 42, 43, 45, 46 | 2 | Pole-on globes with no cloud and a smooth grey ice sheet that looks painted on; orientation and size change from 42 to 43 to 45. | medium | A low-opacity cloud layer where the row allows it (es09 allows it on 36, with its caption); more ice texture and one framing (`comp-v19`, `comp-v15b/shot-42`). |
| P17 | 2:18-2:29 | 17 | 2 | A small, cloudy, grey globe follows the glossy cloudless one. Its cloud layer also appears to break the rule that shots 15-19 carry none (es04). | medium | Remove the cloud layer and match the look of P03 (`diag-v22a/shot-17`). Check this against es04 whatever else is done. |
| P18 | 4:19-4:29 | 33 | 2, 3 | A dark, cloudless blue-black globe, unlike its neighbours. The neon loop beside it is required (es08). | medium | Brighten the day side and match the colour of the main look (`diag-v22b/shot-33`). |
| P19 | 3:38-3:53, 3:28-3:32 | 24, 26, 27, (23, 56) | 1 | Flat grey disc "schematic" tiles, a yellow-blue pie disc and a sun-with-arrow icon beside the realistic night-light globe. | medium | Shade the tiles as lit spheres and enlarge; keep shot 24's photograph untouched (`comp-v19`, `comp-v14`). |
| P20 | 3:42-3:44, 3:51-3:53 | 27, 29 | 3, 4 | The day-night globe fades to a nearly black disc with city lights; with shot 28 this gives about 7 s of tiny or near-invisible Earth. | medium | Stop the darkening with the land still readable; the frame already says "night side lightened" in 27 (`comp-v19`). |
| P21 | 4:12-4:19 | 32 | 3, 4 | A large bright Earth (31) cuts to thumbnail Earth and Moon with much empty frame. | medium | Globe and Moon about twice as large, stacked at left (`diag-v20a/shot-32`). |
| P22 | 3:01-3:12, 3:32-3:38 | 21, 25 | 3, 4 | Small half-lit globe on a mostly empty navy frame, straight after a large cutaway (20) and a photograph (24). | medium | Globe 50 per cent of frame height or more, more fill (`diag-v20a`). |
| P23 | 8:00-8:05 | 57→58→59 | 4 | Globe, then a bare text card for 1.8 s, then a bright globe. | medium | Fade the card's words over a dim held Earth, or fade in and out of the card inside its 44 frames (`diag-v10/shot-58`). |
| P24 | 8:05-8:18, 8:30-8:40 | 60, 63 | 3, 4 | A chart with a small dim globe (60), then a chart with no Earth that opens on greyed text (63), each cut hard to and from a full globe. | medium | A larger, brighter globe in 60; a dim Earth behind 63's chart; start both charts already legible (`diag-v22b`). |
| P25 | 5:49-5:57, 6:13-6:19, 8:24-8:30 | 44, 47, 62 | 3, 2 | Dim, half-black thumbnail globes with a flat glowing outline or arrows; duller than the shots around them. | medium | Raise fill light and size; same sun direction (`diag-v20b`). |
| P26 | 2:53, 3:25, 4:59, 6:19, 7:23, 7:41, 7:50 | 19→20, 22→23, 37→38, 47→48, 52→53, 54→55, 55→56 | 4 | Style, background (pure black against navy) or brightness changes at a plain cut. | medium | One background colour for both lanes; 8-frame fade from dark on the incoming side. Keep shot 24's caption at full strength. |
| P27 | 6:35-6:58 | 49, 50 | 1 | A flat line satellite and drawn ellipse around the glossy globe. | low | A small shaded satellite model; keep the ellipse thin (`diag-v22c`). |
| P28 | 0:11-0:14 | 2 | 1 | A flat white walking figure in a boxed tile beside the globe. | low | Shaded figure; the inset is required (es01) (`diag-v22a/shot-02`). |
| P29 | 0:18-0:24, 2:00-2:53, 4:48-4:51, 7:42-7:57 | 3, 15, 18, 19, 36, 55, 56 | 1 | Flat sun icon and small spin dials and clocks. | low | Softer, shaded dial drawing. The dials and struck Sun are required (es02, es04, es09) (various). |
| P30 | 5:21-5:34 | 41 | 1 | Venus and Mercury as smooth illustrative discs (labelled "drawings"). | low | Add limb darkening and surface relief, keep the label (`diag-v22b/shot-41`). |
| P31 | 3:28-3:32, 7:50-7:57 | 23-24, 56 | 3 | Mostly black frame with a thin sunset limb. It reads as intended but is empty on a phone. | low | Tighter crop of the rendered limb in 23 and 56 only if R02/R03 framing still holds; leave 24. |
| P32 | 8:49-8:58 | 65 | 3 | About 9 s of credits over very dim globes. | low | Required credits (es15); brighten the globes behind slightly (`diag-v21c/shot-65`). |
| P33 | about 9:04 | 65 | 4 | Black preview frame turns to the cream logo card in under a second. | low | Lengthen the dip within the same frame count; the logo video stays unchanged (`diag-v21c/shot-65`). |

Not counted as faults: the featureless wind-belt globe in shot 35 (forced by es08), the Moon render in shot 30, and the logo end card. Cuts 5→6→7, 15→16 and 49→50→51 are smooth in the boundary frames.

## The five fixes that would help most

1. **One Earth look in both render lanes** (sun direction, cloud layer, saturation, thin rim, background colour): P01, P02, P03, P16, P17, P18. Start with shots 48-52 and 8.
2. **Make Earth large and lit in the diagram shots** (10-12, 21-22, 25, 28, 32, 44, 47, 60, 62): P08, P09, P11, P21, P22, P25. This also removes most of the big scale jumps.
3. **One 3D cutaway and cross-section style** in place of the flat discs in 16, 18, 19, 37, 38 and 55: P04, P05, P06, P13, P14.
4. **Shaded glyphs and a rendered Moon marker** in 6, 9, 54, 43, 45, 46 and 57: P07, P15.
5. **Ease the worst cuts** without changing timing: 0:24, 0:33, 0:57, 1:07, 1:15, 1:38, 4:29, 4:35 (P10, P12 and short fades or pushes inside each shot's own frames).

Any rebuilt shot changes its hash and needs its review again; shot 24's photograph and shot 34's composite stay altered by crop and resize only.
