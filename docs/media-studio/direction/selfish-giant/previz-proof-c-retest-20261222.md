# Independent FV-1 retest: lift-shot pre-visualisation proof-c (The Selfish Giant, f01s010-4)

Date: 22 December 2026. Clip sha256 `6ada081d3c1b2280c4acf4328e5f92fcedd438cf5f8480c0392bf210daad77d6` (960x540, 24 fps, 420 frames, silent): verified. Guide manifest `494052be…`: verified; all 177 files it lists match their hashes, and its 48 `-c` rows are the 48 files present.

**What this is.** Made by a model (claude-opus-5-6, as its environment states) from decoded stills, enlarged crops and pixel measurements. **Not watched in real time**: pace, smoothness and feel are inferred. The reviewer made neither clip nor guides and did not open the maker's sealed notes, checks or scripts. The manifest's notes were seen before the pictures were judged. Rough 3D blocking: nothing here accepts a shot, a design or a film.

## Verdict: HOLD, one narrow correction

The staging now works and most findings are closed. The rule for this retest is that the child is fully clothed **and unambiguous in every frame and every guide**. He is clothed in all of them. The second half fails in three frames (211-213) and in one guide view (`shot-f166-seat-c`).

| Finding | Class | Evidence (frames) | Smallest fix |
|---|---|---|---|
| GP-01 fingers close, legs vanish | **FIXED**, preserved | 155-213: fingers low and open, never in front of him; feet show under the hem from 160. | None. |
| GP-02 owl neck | **FIXED**, preserved | 392-400: chest and head come round together; at 419 the chest faces the lens and the head is turned well under a right angle. | None. |
| GP-03 seated slide | **FIXED**, improved | 216-220 a foot reaches the bough; 221-229 both feet on it, hand on the upright limb; 230-236 he turns and sits, holding on. | None. |
| GP-16 / G4b seated child | **FIXED**, preserved | `G4b` hash matches; neckline, placket, sleeve ends, pleated hem, feet visible. | None. |
| GP-17 child bare in the shot guides | **FIXED at 206, 243, 419 (and 0, 92 clay and edge)**; frame 166 is GP-30 | The 1328 depth on the child now spans 60, 96 and 121 levels (5th-95th percentile) against 14, 17 and 23; sleeve end, hem and pleats show. The 419 lap is one pleated skirt with no cleft. | None. The 1280x704 depth is still flat on the child (8 to 19 levels): see use rules. |
| GP-27 view under the raised hem | **OPEN, nearly closed** | Hands are now outside the knees and the hem is long from 214. Left over: **211-213**, his feet sink into the Giant's finger, lose their toes and become a flesh-coloured lump under the front hem, beside his fist, with a dark hollow (213). Nothing is exposed, but it does not read as feet. | Bring in the long hem of 214 from about 209, or keep the feet on top of the finger. |
| GP-28 fist inside the thumb | **FIXED** | 168-203: the hand rests on the thumb tip. A hair's gap at about 199. | None. |
| GP-29 Giant reads as bare | **FIXED** | Buttons, sleeve folds, cuff, belt and coat hem in clay and edge; no clear collar. | Keep "coat" in every prompt. |

## New findings

**GP-30 (high, OPEN; `shot-f166-seat-c`, both sizes, clay and depth).** At the lower front of the seated smock the corner of the under-panel comes out as a small pointed nub with a cleft and a dark spot beside it, where the body meets the hand. It is cloth, but in grey on a child it can be misread, and a generator could draw it literally. The chest above is smooth, with no neckline, placket or fold in depth or edge. In the clip the same corner is a plain white square and is not a problem. *Fix:* close or round that corner, or drop the long hem over it; add a neckline and folds; re-render the view.

**GP-31 (medium, OPEN; frames 159-160 and 213-214).** The smock changes shape in one frame: long pleated hem to short square hem, then back. It will show as a pop, and its short state causes GP-27's remainder and probably GP-30. *Fix:* keep one long hem from 155 to 236; this one change may close all three.

## Other earlier findings

- **FIXED:** GP-04 (216-229, twigs stay behind him); GP-05 (130-138, he looks up and reaches); GP-06 (138-150, one foot then the other); GP-08 (from about 266 the hand rests clearly below his feet); GP-11 (mean luma 132.2 to 147.4 over 284-344, no steps, largest change 0.41 a frame); GP-12 (gap to the hem at 80-105); GP-18 (in G4b); GP-21 (1328 hand views at 0 and 92: 3 and 4 % of pixels at white, against 10 and 32 %).
- **GP-07** worried face: **FIXED in the main** (190 onward he smiles; brows still slanted at 164-182).
- **GP-20** fingers uncountable from this camera: **OPEN by nature**; the manifest says so. Take hand anatomy from G1 to G3b.
- **UNTESTED:** GP-09, 10, 13, 14, 15, 19, 22, 23, 24, 25, 26.
- Blind-viewing notes: the far hand no longer hangs under the beard; the Giant's mouth is a small line, not a tongue; the crossing has support and a handhold; the ending now has a smile and a raised hand. Whether a naive viewer understands all this is **UNTESTED**. Robin, blossom speed and the hand's give: **UNTESTED**.

## Clothing check

Looked at one by one, enlarged: every frame of 135-254 and 388-419. Sampled: every 5th frame of 0-130, every 6th of 255-387. The others were not opened. All 48 `-c` guides were looked at; the child was enlarged in every clay, depth and edge view that contains him, and the mattes were seen whole. The 1328 views of 0 and 92 show only the hand. In all of them he wears a long-sleeved smock; only head, hands, shins and feet are bare.

## Are the guides usable?

- **Usable now, as staging guides:** `-c` views of 0, 92, 206, 243 and 419, in clay, edge and matte.
- **Depth:** for the child use only the 1328 depth at 206, 243 and 419; for the Giant use the 1280x704 depth. Do not steer the child with any 1280x704 depth.
- **Not usable:** all eight `shot-f166-seat-c` files, until GP-30 is closed. For a seated child use `G4b` meanwhile.

## What the next proof must show

One long hem from 155 to 236, checked on every enlarged frame of 155-236 and on a re-rendered `f166-seat` view, with no return of GP-01, 02 or 03. If the 206 view changes with the hem, re-render it too. The silent comprehension test is a separate gate and is not answered here.
