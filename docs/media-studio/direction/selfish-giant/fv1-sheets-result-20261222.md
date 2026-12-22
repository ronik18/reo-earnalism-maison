# The Selfish Giant: reference-sheet candidates, independent FV-1 result (22 December 2026)

Written by the integration owner, who directed these sheets and is therefore not their reviewer. The verdicts below are the independent reviewer's; the rulings at the end are the director's. Nothing here is a frozen reference yet, and no still acceptance is acceptance of a film.

## What was reviewed and by whom

- Packet `SGS-LIFT-20261222`: the 21 candidates of job `sheets-selfish-giant-lift-20261222`, shuffled and lettered A to G, sent without the maker's notes (reviewer zip sha256 `5843400367d7e7d8e433dc2c5011045417dc0df1cd905121d55cec4e8837421b`, confirmed by the receiver).
- Reviewer, as named in the answers: "OpenAI Codex, GPT-6 model, independent first-view subagent" (kind: model). It states that it made or directed none of the pictures and read no maker's notes or earlier reviews.
- Answers sha256 `6bed2ac8bcec96f00e62024cf489a73801ed729f571a1d95bf920b5797bb543f` (38,375 bytes): read back equal in the receipt folder, brought here by the owner's own hand in six checksummed parts, rebuilt byte for byte to the same hash, and opened with the original tool (`tools/pack_fv1.py --unseal`), which checks every picture hash against the sealed mapping.
- Unsealed files, beside this note: `fv1-sheets-20261222/results.json` (sha256 `d8a521bf57f17c9d425dadff927dd76f7dd5dac6cc36bb639370b62862ae9b93`) and `fv1-sheets-20261222/results.findings.json` (sha256 `aecb830cd79856dd03043e4331c56666a3e89877d4b9949decf1db9083be482b`): 101 rows, of which 41 high, 3 medium and 1 low defects; the other 56 are the reviewer's "untested" statements.

## Result by subject

| Letter | Subject | Reviewer's order | Maker's sealed order | Open high defects |
|---|---|---|---|---|
| A | `anchor-scale-palmseat` | c2 > c1 > c3 | c1 > c2 > c3 | c1: 2, c2: 1, c3: 4 |
| B | `anchor-boy-plain` | c2 > c3 > c1 | c2 > c3 > c1 | c1: 0, c2: 0, c3: 0 |
| C | `anchor-gianthand-shotview` | c3 > c2 > c1 | c1 > c3 > c2 | c1: 2, c2: 3, c3: 2 |
| D | `anchor-gianthand-palm` | c2 > c1 > c3 | c2 > c1 = c3 | c1: 2, c2: 2, c3: 2 |
| E | `anchor-giant-primeopen` | c2 > c3 > c1 | c1 > c2 > c3 | c1: 2, c2: 2, c3: 2 |
| F | `anchor-gianthand-back` | c3 > c2 > c1 | c3 > c2 > c1 | c1: 3, c2: 3, c3: 2 |
| G | `plate-corner-winter-day` | c2 > c1 > c3 | c1 > c2 > c3 | c1: 2, c2: 3, c3: 2 |

**Three candidates have no open high defect, all of the boy:** c2 and c3 are clean; c1 has one medium (hem) and one low (a mark on the nose) defect. The reviewer's first choice for the boy, c2, is also the maker's sealed first choice. Every other candidate has at least one open high defect.

What the reviewer found, in its own terms: the palm-seat, shot-view, palm and back-of-hand sheets show the wrong hand, the wrong face of the hand, folded or touching fingers, or the boy out of scale; the Giant's three sheets turn both palms away, with hands shorter than the face in two and a small head in the third; the three plates have directional light under an overcast sky and no low, nearly level bough. Across the sheets: the boy's eyes differ between the palm-seat sheets and his own sheets (medium), the hand's drawing style shifts between sheets (medium), and the hand sheets cannot together establish one right hand (high).

The reviewer also records, for every picture, what it could not test: absolute scale, hidden joints and digits, exact age, and origin or likeness, which "cannot be established from a still".

## Director's rulings

1. **Boy, candidate c2 qualifies for freezing** under owner section AA (an independent reviewer, before any maker's note, found no open high defect). The freeze itself and the review record are written by tools into paths the Giant's production owner claims, so they wait for that owner's agreement to the seam proposed on the pull request, or are run by that owner from the results files named above. The licence row to record at the freeze: model Qwen-Image, revision `75e0b4be04f60ec59a75f475837eced720f823b6`, Apache-2.0.
2. **Nothing else is frozen.** No candidate of the other six subjects may be used as a reference.
3. **No re-seed.** The words asked for an open right palm, a low level bough and flat light, and the generator did not follow them in any of eighteen pictures. The cause is the method, not the seed: words do not carry hand geometry or scene geometry. The next attempt for the hand subjects, the Giant's hands, the palm seat and the plate uses posed geometry guides from the 3D previz, carried by an edit job that holds identity (owner section AE), after an independent plan check and a ledger reservation inside the existing managed-GPU part.
4. **The palm-seat sheet is made from the frozen boy sheet**, not from words, so the boy's eyes and nose stay one design.
5. The medium findings on style drift between sheets are addressed by making the hand subjects from one posed model and one style reference rather than seven independent generations.
6. Still mandatory before production expands beyond the proof: the continuity check and the independent silent viewing of the lift proof (owner sections V and AA).

Recorded 2026-12-22 10:25 UTC.
