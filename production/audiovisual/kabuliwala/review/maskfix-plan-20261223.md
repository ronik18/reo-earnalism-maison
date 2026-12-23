# Kabuliwala reference fixes: masked edit plan (23 Dec 2026)

Status: **plan only**. Nothing is built, reserved or spent. The owner asked "Plan masked fixes" after the second
sheets redo (16 Dec) failed its independent canon review, 0 of 30
(`review/still-review.json`, reviewers `canon-subagent-kb2-anchors-20261223` and `canon-subagent-kb2-plates-20261223`).

## Why masked edits now

Three generation rounds (15 Dec, 15 Dec redo, 16 Dec redo2) ignored the same canon details, even after the redo2
prompts were restructured, so more seeds are not the answer. The plain-wall backgrounds did work, so the best
candidates are close: most of what remains is small and local (a bindi, a cord, a moustache, stubble, a turban, a beard
colour). A masked edit (`job edit --refs`, items with `"mask"`; QwenImageEditInpaintPipeline at bf16) repaints only
the grown boxes, and the source is pasted back exactly outside them.

**Known risk, stated plainly.** On Thakurda (15 Dec, bf16 on an RTX PRO 6000) masked edits kept every pixel outside
the mask exactly, but an independent review accepted 0 of 12 anchor candidates (2 of 6 plate candidates, both small
object removals). So the plan starts with a small pilot of the easiest items, and only scales if the pilot passes
review.

## Rules the edit spec must meet (checked before anything is reserved)

- **S10, the source canon pass (lesson 19):** every open fault recorded on a source still must be named, word for
  word as recorded, either in `source_faults` (fixed in this edit, folded into the instruction) or in
  `source_faults_later` (fixed by a second, sequenced edit on this edit's pick). No fault can be skipped.
- Reference fixes run bf16 only (`min_vram_gib` 70); a mask is 1-12 boxes, at most 25% of the picture after growing.
- `mask-preview` is run on the built job and every mask is looked at before any GPU time.
- Then `check-candidates`, an independent canon review, the owner's sitting, and `refpipe-freeze` of a pick.

## Per subject

Source = the reviewer's best candidate of the 16 Dec redo2. "Now" = fixed in round 1; "later" = deferred to a
sequenced round 2 on round 1's pick; "not by mask" = needs another route.

| Subject | Source | Round 1 (now) | Later | Not by mask |
|---|---|---|---|---|
| Mini default | redo2-l1of4 `anchor-mini-default--c2` | bindi off (M); two thin red glass bangles per wrist (M); blouse at neck and shoulders covered by the sari (L) | mitten hands (M); room corner at right (L) | |
| Mini bride | redo2-l1of4 `anchor-mini-bride--c1` | | | cut off at the thighs in all 3 candidates (needs a wider canvas, which masked edits refuse) |
| Rahamat default | redo2-l1of4 `anchor-rahamat-default--c1` | | | strap and bag on the mirror side in all 3 (high) |
| Rahamat after | redo2-l1of4 `anchor-rahamat-after--c1` | beard streaked with grey (M); small low tight turban (M) | cheeks, hidden hand, room corner (L) | |
| Narrator default | redo2-l2of4 `anchor-narrator-default--c3` | clean-shaven chin and jaw (H); thin short moustache (M) | rolled sleeves, gaze, room corner (L) | |
| Narrator later | redo2-l2of4 `anchor-narrator-later--c3` | thin short moustache (M); black hair on top, grey only at the temples (M) | age read, hidden hand (L) | |
| Mother | redo2-l2of4 `anchor-mother-default--c3` | no cord or chain at the throat (M) | sindoor running to a bindi, hair at the sides, opening at the right edge (L) | |
| Constables | redo2-l2of4 `anchor-constables-default--c3` | thin short moustaches (M, two boxes); staffs cut to forearm length (M, two boxes) | tall turbans, hidden hands, gaze, roof corner and weeds (L) | |
| Homeland vision (plate) | redo2-l4of4 `plate-homeland-vision-day--c2` | eye on the door (H); pole and wires (H); door lever handle (M) | lattice window, edge pillar and crate (L) | overhanging roofs with beam ends on every house (M): a reshaping, not a small removal |
| Novel vision (plate) | redo2-l4of4 `plate-novel-vision-night--c3` | face at the left edge (H); lit tower window (M) | flag, walkway, moon markings (L) | half-timbered houses on the left and mansions on the far bank (M): too large for a mask |

## Pilot (round 1a)

The three smallest, best-bounded anchor items, 2 candidates each (6 candidates):

1. Mother: remove the throat cord.
2. Mini default: remove the bindi; redraw each wrist with two thin red glass bangles; cover the blouse with the sari.
3. Rahamat after: grey streaks in the beard; a small low tight turban.

If at least one candidate per item passes the independent review, round 1b runs the narrator, narrator later and
constables items the same way; then round 2 takes each pick's deferred faults.

## Owner decisions this plan cannot make

- **Mini bride framing.** Every candidate is cut off at the thighs. Either regenerate (a fourth round), or relax the
  brief from "whole body in frame" to three-quarter length for this reference.
- **Rahamat default's bag side.** All three candidates put the strap over his right shoulder. A mirror flip of the
  whole picture would put it on canon's side without repainting anything, but there is no flip operation in the
  reference tooling yet, and a flip mirrors everything else too (the turban's hanging end, the shawl).
- **The two plates.** The remaining large faults (roof shapes, extra buildings) are beyond a mask; a different route
  (regeneration from a rewritten brief, or the approach the Selfish Giant now uses) is needed.

## Cost

Measured on 16 Dec for masked edits on an RTX PRO 6000: about 70 s per candidate plus about 3 minutes to load the
model. The pilot (6 candidates) is roughly 10 minutes of GPU, about 2 CU at 12.4 CU an hour; the forecast the builder
reserves will be higher. Kabuliwala has about 25 CU left under its 60 CU cap. Queueing the pilot is the owner's call.

## Pilot spec (drafted, not built)

`specs/maskfix-pilot-20261223-in.json`: three items (mother c3, Mini default c2, Rahamat after c1), 2 candidates each,
40 steps, true CFG 4.0, seeds 4101-4103, bf16 (`min_vram_gib` 70, placement gpu). Checked offline on 23 Dec without
building (nothing reserved):

- S10 source canon pass: 0 problems. Every recorded fault on each source is named word for word, the fixed ones in
  `source_faults` and the rest in `source_faults_later`.
- speclint (S1-S9): no findings.
- Grown masks: mother 1.1%, Mini 5.8% (5 boxes), Rahamat after 7.3% (4 boxes) of the picture; limit 25%.

Mask boxes for every planned item, rounds 1a and 1b and the two plates, are in `review/maskfix-boxes-20261223.json`
(source pixels, x1 and y1 exclusive, before the 16 px growth), each checked on an overlay. Two caveats from the
measurement: the narrator's "stubble" is a faint grey cast seen only with a contrast boost, and one homeland wire box
(the fourth, near y 750) may be a roof edge.

To run the pilot (the owner's call): `job edit --refs --spec specs/maskfix-pilot-20261223-in.json --job-id
edit-kabuliwala-maskfix-pilot-20261223`, then `mask-preview`, stage and sign the exchange, queue it on the Colab route,
collect, `check-candidates`, an independent canon review, and the owner's sitting.
