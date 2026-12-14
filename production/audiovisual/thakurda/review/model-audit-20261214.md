# Thakurda picture model audit, 14 Dec 2026

Asked by the owner on 14 Dec 2026: "Please deep-dive thoroughly to figure out which model is producing so much of anomalies and refrain from using that as the review and fixes are costing a lot of time and money."

## Where every picture in the film comes from

Each still in `film/film-01/stills/` was matched by sha256 to the job that produced it. The model for each job comes from its `jobs/*/build-manifest.json`.

| Source model | Role | Shots in the film |
|---|---|---|
| black-forest-labs/FLUX.1-schnell | text-to-image stills | 363 (316 as generated, 41 retouched locally, 6 re-picks) |
| Qwen/Qwen-Image-Edit-2511 | repairs of flagged stills | 17 |
| Wan-AI/Wan2.2-TI2V-5B | image-to-video motion shots | 23 |

The remaining shots are cards and a single hosted clip.

## What the owner flagged

These are the owner's picture defects from 6 to 14 Dec 2026, traced to the model that made each shot.

**FLUX.1-schnell stills: 23 flagged shots.**

| Version or date | Shot | Defect |
|---|---|---|
| 6 Dec | f01s001-5 | distorted faces |
| 6 Dec | f01s001-9 | forearm dissolving into the desk |
| 12 Dec | f01s005-4 | ragged hair outline |
| version i, part 2 | f01s004-12 | faces in coins |
| version i, part 2 | f01s004-16 | faces in windows |
| version i, part 2 | f01s007-7 | face in a collar |
| version i, part 2 | f01s007-8 | stray female hand |
| version i, part 2 | f01s007-10 | (same sweep) |
| version i, part 2 | f01s008-4 | floating face on a back |
| version i | f01s009-1 | floating hand |
| version i | f01s009-11 | malformed eyes |
| version i | f01s009-14 | odd sandals and a scribble |
| version i | f01s011-7 | malformed fingers |
| version i | f01s011-13 | malformed hands |
| version i | f01s012-6 | meaningless picture |
| version j, part 5 | f01s016-11 | hand and stick behind the shoulder |
| version j, part 5 | f01s017-3 | arm with no shoulder |
| version j, part 5 | f01s018-4 | second stick and hands |
| version j, part 5 | f01s019-7 | horse behind the carriage |
| version j, part 5 | f01s019-8 | headless figure |
| version j, part 5 | f01s019-11 | hair edge vanishing; beard instead of the canon moustache |
| version j, part 5 | f01s020-6 | third horse; turban on a horse |
| version j, part 5 | f01s020-8 | arm not joined to the shoulder |

Root also found and fixed further FLUX defects before the owner saw them:
- f01s003 wires
- f01s007-9 pseudo-text
- f01s009-3 extra bag
- f01s012-10 dark blob
- f01s019-12 double pupils
- f01s021-10 fish double exposure

**Wan 2.2 TI2V-5B motion shots** (the owner's "figures dissolving like ghosts" item, 12 Dec):
- 23 shots took 85 first-clip takes, an average of 3.7 per shot.
- The worst shots took 11 takes (f01s001-12), 9 (f01s005-11), 8 (f01s028-5), 7 (f01s006-5) and 7 (f01s012-11).
- The 12 Dec edge sweep of all 25 Wan shots then in the cut: 7 failed and 9 needed review.
- The owner flagged f01s005-11 (namaskar) again in version i.

**Qwen-Image-Edit-2511 repairs: 17 adopted outputs, none flagged by the owner afterwards.**

Its candidates do contain failures, which root rejected at pick time. For example:
- 13o c1 added a second Kailas.
- 13s c2 had nail-like fingertips.

Three candidates per shot, followed by root's pick, has caught those failures every time so far.

## Spend (Modal ledger, Thakurda rows)

| Work | Spend |
|---|---|
| Wan first-pass clips | about US$33.3 |
| Wan owner-fix re-rolls | about US$20.1 |
| Qwen repairs of FLUX stills | about US$32.3 |
| FLUX stills themselves | a few US$ (about US$0.05 per job) |

The FLUX stills are cheap to make, but every defect they carry costs a repair job, a rebuild and an owner review round.

## Verdict

1. **FLUX.1-schnell** is the source of every owner-flagged still defect: 23 of 23. It is the 4-step distilled FLUX variant, and it is weakest at hands, limb joins, counting and identity details. Because 363 of the film's still shots come from it, it produces the most anomalies by volume.
2. **Wan 2.2 TI2V-5B** has the highest defect rate per shot and the largest re-roll spend. About two thirds of its shots fail or need review on the edge gate, and each shot averages 3.7 takes.
3. **Qwen-Image-Edit-2511** is the only picture model with a clean owner record in this film.

## Policy from 14 Dec 2026 (owner's instruction)

- **No FLUX.1-schnell.** No new Thakurda still is generated with it. Every remaining fix, and any replacement picture, is made with Qwen-Image-Edit-2511 from the existing still, with 3 candidates and root's pick. Removal is preferred over redrawing, per lesson 13t.
- **No Wan.** No new Wan take is bought. A Wan shot the owner or a gate flags is replaced by a camera glide over a repaired still, which is the film's own standard shot type.
- **Sweep first.** Before each delivery, root sweeps the FLUX stills of the parts not yet reviewed, so the owner stops being the first to find these defects. The first sweep covers parts 5–7 (scenes f01s016–f01s028, 163 stills not already queued for a fix).
- **New titles.** Kabuliwala, Bharat and any later title need a replacement still generator. Choosing one is a technology change to the approved baseline, so it stays with the owner.
