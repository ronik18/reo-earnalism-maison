# Independent review: composited plate shots 31, 29 and 18 (earth-stops)

Reviewer: an independent agent that did not build the compositor or the clips. Date: 17 December 2026.
Judged: `composite/clips/shot-31.mp4`, `shot-29.mp4`, `shot-18.mp4` (1920 x 1080, 24 fps, H.264 High, 74, 101 and 288
frames, equal to timing-v4), their manifests and the maker's measures and README.
Against: plan v4 rows 18, 29, 31 (both tables) with amendments 1 to 4; look-spec-v1; timing-v4 word times; contract-v2
R-D1, R-D4, R-E5, R-A2; root's eight rulings (last `paper_edit` row of `decisions.jsonl`); the private reference
attributes S01 (labels living inside an illustrated, layered picture), S02 (texture and data-informed motion), R01 and
R06 (planet look), by id only.

Method: every frame of each clip decoded at full size and streamed through numpy (nothing kept but selected frames):
frame differences on every frame; sub-pixel displacement by phase correlation on three 256 px planet patches per
frame pair, with the residual after alignment; per-frame detail energy (Laplacian) for shimmer and encode pulsing;
tracking of 40 city lights through the drift; the disc's extent at the start and end of each move; every frame
saved and inspected around each cue (cue - 4 to cue + 7) and every 6th frame elsewhere; each saved frame also scaled to
390 px wide; contrast-stretched crops for banding, compared with the source plate. A clean Lanczos resample of the PL-5
plate at the spec's crop positions was made as a control for the shot 18 motion. No audio exists in the clips; cue
timing is judged against the timing-v4 word times.

## Verdicts

| shot | verdict | one line |
|---|---|---|
| 31 | FIT AFTER FIXES | Clean and restrained; label 0.34 s ahead of its word for no reason; the limb marker and leader read as a broken line. |
| 29 | FIT AFTER FIXES | The cut to the night side lands on "hot", the last six words land 0.66 to 1.46 s early, and the 'night side lightened' credit root ruled for it is missing. |
| 18 | NOT FIT | Proves the timing and geo machinery, but the T5 inset is a flat vector disc of the kind look-spec 11.1 and 11.3 already rejected, its cue changes are near invisible at phone size, the left margin becomes a nine-line wall of text, and the plate (PL-5) is not fit. A redesign, not a fix list. |

Compositing approach for the other 32 plate shots: **GO WITH CHANGES** (the list is at the end). The engine is sound
(continuous sub-pixel moves, plate preserved, overlays anchored to the globe through the plate camera, exact frame
counts, full manifests); what must change before roll-out is the tail rule it borrows from the vector kit, the
intermediate encode, two look-spec rules it does not yet enforce, the T5 inset, and the credit rule.

## Shot 31 (Today, PL-1, 74 frames, 3.083 s)

### 1. Plan fidelity
- Present and correct: full-disc plate; tag 'Today'; label 'Earth: atmosphere today' (three lines, top right); a
  thin marker on the limb at position angle 52 degrees on the lit right limb (amendment 3: the left limb darkens, which
  the plate shows); credit 'rendered from satellite data, not a photograph' (the row's string, root ruling 1). Nothing
  on screen is outside the row except a leader line between marker and label (a connector, acceptable).
- Cue: label cue at 0.883 s (frame 21); its word "Earth" starts at 1.223 s (frame 29). The fade starts at 0.733 s
  (frame 18), during "Moon,", and the label is full at 1.133 s (frame 27), 0.09 s before "Earth". The retime log says
  the move was needed so "a fact must be fully visible for 1.5 s": that is not so. The compositor's label is full
  0.25 s after its cue, so on its own word it would be full at 1.473 s and visible 1.61 s to the end. The cue was moved
  by the vector kit's 2.2 s tail constant (`retime.TAIL_TEXT`, built for a 0.7 s vector entrance), not by the look
  spec's 1.5 s rule.
- Reading time: label 3 words, fully visible 1.95 s (frames 27 to 73); credit 7 words, 3.08 s. Both adequate.
- R-A2: no number on screen. R-E5: no agency named.

### 2. Motion
- Push measured on the disc: width at row 540 917 px (frame 0) to 931 (36) to 950 (73), 3.6 per cent over 3.08 s,
  about 17 px at the limb. Patch displacement 0.025 to 0.09 px per frame, constant (second difference median 0.003 to
  0.009 px): smooth, no stepping. It is a real but very gentle push; on a 3 s shot it reads as "alive", not as a move.
- Encode: detail energy on a cloud patch pulses every 4 frames in step with the GOP (I/P frames 104 to 118, B frames
  91 to 107, about +5 per cent on each P frame; x264 `bframes=3`, default `pbratio`). A faint 6 Hz texture pulse on
  the clouds during the push. Low on its own; see the roll-out list, it compounds with the final re-encode.
- No banding visible in the limb glow at 3 x gain. Plate softening: at most 0.96 x downsample, none visible.

### 3. Overlay craft
- Type: label cap/ascender 45 to 56 px (4.2 to 5.2 per cent, over the 3.2 per cent minimum); credit 33 to 41 px (3.0
  per cent, over 2.4). Contrast 10.5 (maker). At 390 px wide the label and tag read; the credit reads, just.
- Marker and leader (crop at frame 27): a white radial tick crossing the limb, then a gap, then a thinner grey leader
  set off at a different angle. Two colours, two widths, a kink and a gap: it reads as a broken line, and the tick
  points into the clouds rather than at the thin blue atmosphere band the label names. At 390 px the marker is barely
  visible and the label floats.
- No collision with the planet or the caption zone (rows 929 to 1079 hold no overlay ink).

### 4. Premium or slideshow
Restrained, clean, closest to documentary craft of the three: one label on a good plate. It is not yet premium: the
marker construction is crude and the label arrives before the word.

### Fixes
- High: none.
- Medium: (31-M1) put the label cue on "Earth" (1.223 s); change the compositor's text tail from 2.2 s to its own
  entrance plus 1.5 s (1.75 s). (31-M2) one continuous leader from a point just outside the atmosphere band to the
  label, one colour and width, no gap or kink; the limb mark sized to the atmosphere band, not into the clouds.
- Low: (31-L1) encode pulsing (roll-out item R3). (31-L2) see ruling 1 below: I would use the Basis credit.

## Shot 29 (Case 3: no spin left, PL-9 then PL-10, 101 frames, 4.208 s)

### 1. Plan fidelity
- Present: tag; label 'composite built from satellite data, not a live view' (top left); caption 'today's lights, for
  place only' (top right); lower-third panel 'Not modelled: how hot and how cold that world would get'; lit side first,
  cut to the night side; no temperature picture. No number; no agency named.
- Missing: 'night side lightened'. Root's ruling 3 says every shot showing a lightened night plate carries it, naming
  29; the night side of both plates is visibly lightened (land shows brown between the lights at 6 x gain, frame 90).
  This is a synthetic-content disclosure, so it is graded High.
- Cues against words (s, frame):

  | cue | plan word | word time | built | error |
  |---|---|---|---|---|
  | panel 'Not modelled:' | Nothing | 0.187 (4) | 0.187 (4) | 0 |
  | 'how hot' | hot | 1.867 (45) | 1.867 (45) | 0 |
  | cut to night side | how (second) | 2.467 (59) | 2.008 (48) | -0.46 s |
  | 'how cold' | cold | 2.667 (64) | 2.008 (48) | -0.66 s |
  | 'that world would get' | would | 3.467 (83) | 2.008 (48) | -1.46 s |

  The night side therefore arrives while the voice is still on "hot" (1.867 to 2.187): picture says cold, voice says
  hot. 'how hot' (frame 45), the cut and seven new words (frame 48) arrive within 0.14 s, against look-spec 7 ("at most
  one new element in any 0.4 s"). With the 1.75 s tail (31-M1) the latest legal cue is 2.458 s, which puts the cut and
  'how cold' on the second "how" (2.467) as the plan intends.
- Reading time (root ruling 2 asks this): the panel builds over 4 s while the voice says the same words; the final seven
  words are fully visible 1.95 s as built and would be 1.75 s after the fix. That is enough to read; the timing problem
  is alignment, not reading time.
- Moves: plate 1 a push toward the terminator (disc 943 to 976 px wide at row 540, frames 0 to 47; patch motion 0.67,
  0.31, 0.17 px/frame from left to right, consistent with a push anchored near the terminator, smooth); plate 2 a
  drift right at 0.36 px/frame, smooth. Both as the row asks.

### 2. Motion
- Smooth on both plates; one hard cut at frame 48 (frame difference 11.8 against 0.3 to 0.9 elsewhere), clean.
- 40 city lights tracked through the drift: peak brightness varies 2.6 per cent (median) frame to frame, 4 per cent at
  the 90th percentile: no visible twinkle.
- The same 4-frame encode pulse as 31, weaker.

### 3. Overlay craft
- Panel y 765 to 925, 4 px above the caption zone (root ruling 4; agreed). Planet under panels 16.2 per cent (R-D4
  holds); least planet fill 34.3 per cent, a thin margin over a third.
- Frames 4 to 9 show a ghost empty box; from frame 10 to 44 the panel is a large box holding only 'Not modelled:',
  1.4 s of an obviously empty slot. At 390 px all text reads.
- The two disclosure texts top left and top right are set in the same grey and size as each other and sit far from
  what they describe; acceptable as credits.

### 4. Premium or slideshow
A news-style lower third on a good plate. The empty box waiting to be filled and the burst of words at the cut make it
read as a slide being built, not as a film.

### Fixes
- High: (29-H1) cut and 'how cold' on the second "how" (2.467 s), 'that world would get' at the latest legal time
  (2.458 s with the 1.75 s tail, i.e. with 'how cold'), so nothing lands on "hot". The plan itself puts the cut and 'how cold' 0.2 s apart, so
  a cut with one text piece is the plan's reading; if R2 is applied strictly, fold 'that world would get' into the
  'how cold' arrival rather than making a third event. (29-H2) add 'night side lightened'
  per ruling 3.
- Medium: (29-M1) the panel grows with its words (width follows the text, or the words arrive with no visible empty
  box), instead of a full-width empty box from frame 4. (29-M2) separate 'how hot' and the cut by at least 0.4 s
  (follows from H1).
- Low: (29-L1) more clearance above the caption zone (24 px or more) so a viewer-caption box does not butt against the
  panel. (29-L2) encode pulse (R3).

## Shot 18 (Case 2: a slow fade, PL-5, T5 inset, 288 frames, 12.0 s)

### 1. Plan fidelity
- Present: tag; inset disc in the right margin; 'schematic, not to scale' under it from 0.0; rock layer labelled 'rock
  can flow' at "mantle" (0.98 s, frame 24); sea layer (blue ring) on top; unlabelled spin dial with no numbers, moving
  from "spin" (2.98 s); 'slow spin-down' at "If" (6.26 s); 'slowly enough for the rock to keep pace' at "keep"
  (8.82 s); 'rock and sea round out together' (amber, the one amber); credit in the Basis form plus 'night side
  lightened' as its own line; plate drift right to left (centre 0.5573 to 0.6094, about 100 px over 12 s, measured
  0.28 to 0.31 px/frame); no cloud layer. No number; no agency named.
- Partly met: 'both bulges drawn' at "bulge" (4.26 s): the bulges are already drawn from frame 0 (rock aspect
  1.186 from frame 6); the cue only adds a light tint at the sides. 'bulges shrink a little' at "eased" (5.10 s): rock
  aspect 1.186 to 1.149 between frames 126 and 144, about 8 px on a 420 px disc: invisible at 390 px and barely visible
  at full size. Rounding out (frames 235 to 287, 1.149 to 0.995) is visible.
- Cue errors: 'round' built 9.80 s, word "round" 10.10 s (-0.30 s); 'rock and sea round out together' built 9.80 s, its
  word "sea" 11.38 s (-1.58 s): the amber statement appears on "it would", before the voice says "round". With the
  1.75 s tail, both can sit on "round" (10.10 s, latest legal 10.25 s).
- 'slow spin-down': the content column makes it the inset's caption ('slow spin-down (schematic, not to scale)'); built
  as a headline at the top of the left column, 900 px from the inset. See ruling 6.
- Reading times: 'rock can flow' 10.8 s; 'slow spin-down' 5.7 s; 'slowly enough...' 8 words, 2.9 s; 'rock and sea round
  out together' 6 words, 1.95 s. All adequate.

### 2. Motion
- Drift smooth. Phase correlation shows a 3-frame pattern (about 0.8 px then two near-zero steps), but a clean Lanczos
  resample of the plate at the spec's positions gives the identical pattern, so it is a measurement bias on this
  almost featureless plate (detail energy 2.5, against 84 to 274 on PL-1 and PL-9), not stepping in the clip.
- Banding: the terminator gradient shows contour bands at 6 x gain in the clip (frame 150) where the source plate at
  the same crop is smooth. The encode (or the 8-bit, undithered output) has stripped the plate's dither. Medium; worse
  after the platform re-encode.
- At frame 0 the inset's outer ring is 9 px from the planet's limb (row 420): near tangent for the first second until
  the drift opens the gap (108 px by frame 287).

### 3. Overlay craft
- The inset: a flat brown disc, a flat blue ring, a flat dark core disc, an outline circle. No shading, no texture, no
  curvature, no motion in the material: look-spec 11.1 and 11.3 ("a curved, textured cut-away with motion in the
  material itself") and reference attribute S01 (labels inside an illustrated, layered picture) are not met. It is the
  synthetic flat look the look-proof review already rated BELOW.
- 'rock can flow' (white on the rock fill, contrast 4.77) spans x 1401 to 1783 across a rock chord of 1382 to 1797: 14
  to 19 px from the ring on each side, and it runs straight across the dark core, which is not rock that "can flow" in
  the sense the sentence means. Crowded and ambiguous in attachment.
- The dial: about 110 px, unlabelled (the plan gives no string), at the top right corner 50 px above the inset; at
  390 px it is a 20 px glyph whose meaning cannot be read. Its needle sweeps right to left as its arc empties, which
  reads as "falling" once noticed.
- The left margin accumulates nine lines of text by frame 260 (headline, four lines, two amber lines, three credit
  lines), in three type sizes; the credit's second line reaches x 745, onto the planet's dark limb. A wall of text.
- 'spin-down' sets as 'spin - down' (ruling 8), visible in the headline.
- Caption zone clear; R-D4: inset in the margin, cover 0 per cent; fill 39.4 per cent.

### 4. Premium or slideshow
Slideshow. A flat diagram parked in the margin beside a still planet, with sentences stacking up on the other side. The
cue changes in the inset (bulge tint, 3 per cent shrink) are too small to carry the story at phone size, so the
viewer reads the left column instead of watching the physics.

### Fixes (for the redesign)
- High: (18-H1) a shaded, curved cut-away (rendered or at least lit and textured, look-spec 11.3), large enough to read
  at 390 px, with the bulge visibly present only from "bulge" and visibly shrinking on "eased". (18-H2) the plate: PL-5
  is an early-round file (ruling 7), so the shot cannot pass until the Earth lane re-makes it.
- Medium: (18-M1) the left column limited to the current statement (earlier statements dim or leave), no more than
  about five lines on screen at once with the credit. (18-M2) 'rock can flow' set inside the rock layer clear of the
  core and with 30 px or more to the ring, or outside with a leader. (18-M3) 'round' and 'together' on "round"
  (10.10 s) with the 1.75 s tail. (18-M4) 'slow spin-down' set as the inset's caption above 'schematic, not to
  scale'. (18-M5) banding (R3).
- Low: (18-L1) dial larger and placed with the inset as one unit. (18-L2) wide hyphen (ruling 8). (18-L3) open the
  frame-0 gap between the inset and the limb to 40 px or more.

## Root's eight rulings

1. Disagree, Low-Medium. The Basis says every plate shot carries 'rendered from satellite data, not a live view or a
   photograph'; the row's short form drops "not a live view", which on a still synthetic globe is the more important
   half of the disclosure, and two forms of one credit in one film look like an error. Use the Basis string on 31 and 59.
2. Disagree with "stay as built". The panel can be read in the time (see shot 29), but the built cues put the night side
   under "hot" and the last words 1.46 s early. The cause is the vector kit's 2.2 s tail, wrong for this compositor's
   0.25 s entrance; with 1.75 s the cut and 'how cold' land on their word.
3. Agree. Shot 29 as built does not yet follow it.
4. Agree (caption zone wins); add clearance (29-L1).
5. Agree (not in these shots).
6. Partly disagree: two strings timed by cue is right, but 'slow spin-down' belongs with the inset as its caption, as
   the content column places it, not as a left-column headline.
7. Agree.
8. Agree; it is visible on shot 18.

## Roll-out to the other 32 plate shots: GO WITH CHANGES

Keep: the plate move (continuous, smooth, measured), plate preservation, geo and limb anchoring, frame-exact timing,
string checks, manifests. Change before any further shot is finished:

- R1 (High). Text tail for composited labels = entrance (0.25 s) + 1.5 s, not the vector kit's 2.2 s; keep cues on
  their words wherever that rule allows, and report each forced move in the spec notes.
- R2 (High). Enforce in `--check`: at most one new element in any 0.4 s (look-spec 7), and a plate cut on its own
  anchor word, never ahead of the word that motivates it.
- R3 (Medium). Intermediate encode: deliver composited shots as a near-lossless or mezzanine intermediate (for example
  ProRes 422 HQ or x264 at a much lower crf with `pbratio=1.0`), with dither added on the 8-bit conversion; measured
  here: a 4-frame detail pulse on 31 and 29 and contour banding in the shot 18 terminator gradient that the plate does
  not have.
- R4 (High). T5 inset: not rolled out in its current flat form to 16, 19, 37 (look-spec 11.1, 11.3).
- R5 (Medium). Credit lines derived from the plate's own record (lightened night side, invented stars) and required by
  `--check`, so a shot like 29 cannot ship without them.
- R6 (Medium). Leader and marker element: one continuous stroke, one colour, attached at the feature the label names.
- R7 (Medium). Text stacking: a per-shot cap on simultaneous text lines; earlier statements dim or leave.
- R8 (Medium). Plates at 3840 for any shot longer than about 5 s or needing more than a 4 per cent push; on 1920 plates
  every move here is 3.6 to 5 per cent, which reads as nearly static on long shots.

## What I could not judge

- Sound: the clips have no narration; cue timing is judged only against timing-v4 word times.
- Plates: PL-5 is not fit; PL-9 is provisional. Plate defects are out of scope here except where they meet the overlay.
- Playback: motion is judged by measurement and by consecutive stills; I did not watch the clips play at speed on a
  display, so the perceptibility of the 6 Hz encode pulse and of the gentle pushes is inferred.
- Viewer captions: rows 929 to 1079 are clear of overlay, but how captions read over the bright southern clouds of 31
  and the panel of 29 depends on the caption renderer.
- Continuity with the neighbouring shots (17/19, 28/30, 30/32) and the shot 26/27 crop difference the row asks for:
  those shots are not built.
- Phone viewing on a real device and the platform's re-encode: approximated by a 390 px Lanczos downscale only.
- Factual content of the strings beyond R-A2 and R-E5 (they are plan strings, char-for-char per the maker's test).
