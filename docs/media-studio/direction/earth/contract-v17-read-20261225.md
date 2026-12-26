# Earth contract version 17: independent read of the draft (25 December 2026)

Reviewer: an AI model (Claude Sonnet 5.6) working as a subagent that did not write the draft; not a person, not a lawyer,
not the owner.

**Verdict: FIX FIRST**

Compared `prove/contract-v17.json` (draft) with `prove/contract-v16.json` (frozen) as parsed JSON. No file but this note
was written, and `prove-freeze` was not run.

## 1 and 2. Differences and hash

The only differing paths are:

- `version` (16 to 17)
- `scenes[3].must_show[5]` (es04, plates)
- `scenes[7].must_show[2]` (es08, wind-belt globe)
- `notes[23]` (added)
- `supersedes` (`version`, `sha256`, `reason`, `at`)
- `frozen` (absent, as expected in a draft)

Nothing else changed. `supersedes.sha256` equals v16's `frozen.sha256` (`8e458884…abcb51`), and `check_frozen` on v16
returns nothing. The tool counts both scene items as relaxations, so the freeze needs the owner's words: "I approve
changing those two rules."

## 3. Against the owner's approval (section DB)

| New wording | Reading |
|---|---|
| es04 plates may carry the film's cloud layer | Within |
| Caption 'today's clouds, for place only' on the first es04 plate with clouds | Narrower (a condition added) |
| Wind-belt globe may show the film's land and sea | Within |
| Wind-belt globe may carry the cloud layer | Slightly beyond the words reported to the owner ("no land or sea"); within the same rule, since v16's "featureless" also excluded clouds, and within its purpose |

The note should say that the cloud layer on shot 35 is read as part of the second rule.

## 4. Contradictions and misleading pictures

No row, must_not_show, criterion or gate contradicts the new wording on its face, and none lets a land-and-sea end state
of a stopped Earth appear. Three gaps:

1. **Shot 35 over real geography (material).** `v21b-clips-review-20261225.md` sent back this picture: the nine evenly
   spaced bands over land read as a map of where the wind blows, the map is wrong (streaks over the calms and the Sahara,
   the trade winds and westerlies empty), and "'schematic' does not undo that". es08 still forbids moving the bands to
   their real places. The new wording permits that picture with nothing added to stop it. Rejection criteria "source
   fidelity" and "wrong annotation" still apply, but no es08 item tests it.
2. **Cloud drift.** Neither item says the clouds turn with the ground. A drifting layer would read as wind on shot 35,
   or as weather on a slowed Earth in es04. "no drift of their own" in es08 covers the streaks only.
3. **es04 caption hangs on "plate".** Shot 17's globe was earlier ruled "a vector-lane globe, not a plate"
   (`master-v22a/PROOF.md`), so a drawn globe could carry clouds with no caption.

## Exact fix

**`scenes[3].must_show[5]`**, replace the text before "; the globe on the plate at the true WGS 84 flattening" with:

> Plates in this scene with or without the film's cloud layer (the cleared cloud map its other globes use; where any
> globe of the scene, plate or drawn, carries it, it turns with the ground with no drift of its own, and the caption
> 'today's clouds, for place only' is on the first such shot of the scene)

**`scenes[7].must_show[2]`**, replace "(its day map of land and sea, and its cleared cloud layer, under the bands)" with:

> (its day map of land and sea, and its cleared cloud layer, under the bands, the clouds turning with the ground with no
> drift of their own; where land and sea are shown, the tag reads 'schematic, band positions are not real' for as long as
> the bands are on screen, and an independent reviewer records whether a first-time viewer could take the bands as showing
> where today's winds blow over particular places, a 'yes' failing that globe so that the featureless one is used)

**`notes[23]`**, append:

> The cloud layer on shot 35 is read as part of the second rule. The conditions on cloud drift, the caption and the
> band tag only narrow the two items.

Then re-read the changed values and freeze with the owner's quote.

## After this read

The three exact fixes above were applied word for word to the draft and nothing else changed. The draft was then frozen on the
owner's words.
