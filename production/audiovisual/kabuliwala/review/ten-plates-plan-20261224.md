# Kabuliwala: the ten background plates (plan, 24 Dec 2026)

Status: **plan only**. No plate is changed, nothing is spent, nothing is frozen.

Basis: every candidate already has a review on file (`review/still-review.json`). Root looked at the leading ones
again. Six places already have a candidate with no high fault; four do not. "Scenes" counts the scenes of
`preproduction/scenes.json` that use the place (28 in all; one scene can use two places).

## Order, source and fix

| Order | Plate | Scenes | Source candidate | What is wrong with it | Free fix |
|---|---|---|---|---|---|
| 1 | study-day | 19 | redo l3of5 `c1` | medium: the window shows the lane, not only the wall across it; light patches with no visible source | none; freeze as it is |
| 2 | street-door-day | 8 | redo l3of5 `c1` | high: overhead wires; medium: tiled roof | paint out the wires |
| 3 | lane-day | 3 | redo l3of5 `c2` | high: overhead wires in the sky; medium: tiled roofs | paint out the wires |
| 4 | lane-winter | 2 | made from the fixed lane-day | the existing winter candidates show a different lane, with wires, lit lamps, snow or a face on a door | recolour lane-day: cool haze, low pale sun, lamps unlit |
| 5 | inner-courtyard-day | 2 | redo l3of5 `c1` | medium: tiled roofs; the brass pot reads as two pots | none; freeze as it is |
| 6 | wedding-courtyard-day | 2 | first l4of5 `c2` | medium: chandeliers lit by day; mango fruit where leaves are asked | remove the flames; turn the fruit into leaves |
| 7 | homeland-vision-day | 1 | redo l5of5 `c2` | medium: roofs overhang | none; freeze as it is |
| 8 | novel-vision-night | 1 | redo l5of5 `c1` | medium: European houses and warm windows beside the tower | none; freeze as it is |
| 9 | gate-platform-dawn | 1 | first l4of5 `c2` | medium: two lit candles; platform on the ground, not over the gate; mango fruit | remove the candles; turn the fruit into leaves |
| 10 | pass-vision-day | 1 | first l4of5 `c1` | high: an old man, huts lining the track, candles | paint rock slopes and sand over the huts (large area; may fail review) |

Sources are under `sheets/sheets-kabuliwala-<batch>/plate-<name>--<cN>.png`.

## Judgement calls, root's recommendation

- **Tiled roofs** (street door, lane, courtyard) depart from the bible's flat roofs with parapets. Keep them: they match
  each other, and redrawing every roofline is a large painted area. Listed at sign-off.
- **Winter lane from the day lane:** the bible says it is the same lane, and no existing candidate is.
- **Gate platform on the ground:** keep it for its one scene rather than paint a new structure over the arch.

## Method and gate

Free picture edits in the cloud container (`touchup` heal or patch, hash-checked); no GPU job or paid call. A patch
under the lane-winter key built from the lane-day picture says so in its note. Each changed plate gets a formal review
by a reviewer not told what was changed, then `check-candidates`. Before compositing, every candidate of the place is
looked through for a better base (PI-0199). The owner is asked only about plates with no high fault. The four unchanged
plates keep their existing review and are shown to the owner with the rest, so one approval covers the set.

## Redraw batch (written 24 Dec, not run)

The free fixes failed blind review on all five plates (PI-0202) and the mountain pass could not be painted. The six
are to be redrawn with the same model (Qwen-Image), three candidates each, 18 pictures:
`specs/sheets-redo3-plates-20261224.json`. It starts from the two corrected batches that were written and never run
(`sheets-redo-l4of5`, `sheets-redo2-l3of4`) and adds what the 24 Dec blind review found: plain window rods (no
lettering-like grilles), mango leaves only, chandeliers with no candle arms, nothing on the pavement before the gate.
The winter lane is drawn with the day lane's words and seed, changing only light and sky, so the two are likely (not
certain) to show one lane. No person words are left in the prompts (brief check: no findings).

Kept out on purpose: the lane's kerosene wall lamps, which the bible names. Lamps have drawn wires before.

| Cost | Figure |
|---|---|
| Ledger reservation | 4.49 compute units |
| Expected real use, A100 80 GB at the 13.1 units an hour recorded on 15 Dec | about 7 to 9 units |
| Worst case (the job's hard stop, 3589 s, at that rate) | about 13 units |
| Title cap | 60 units, 34.68 used: the worst case fits |

The reservation uses 4.5 units an hour and so understates the burn on an 80 GB card; `rates.json` is not changed here.
If Colab gives no card, RunPod's worst case for this job is about US$7.19, inside the room left under the RunPod
limit but close to it. Nothing runs until the owner says so.
