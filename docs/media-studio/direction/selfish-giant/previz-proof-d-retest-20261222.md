# Independent FV-1 retest: lift-shot pre-visualisation proof-d (The Selfish Giant, f01s010-4)

Date: 22 December 2026. Clip sha256 `307706f6492dad8f73d7fd06a933d94a8dffa9029e1a338db8fcdb4b6415378a` (960x540, 24 fps, 420 frames, silent): verified. Guide manifest sha256 `0edfb1df5fee2be28144cae2454e3130a7aac1a28e81a9c091a9677e9f3c010d`.

**What this is.** Made by a model (claude-opus-5-6, as its environment states) from decoded stills, enlarged crops and pixel measurements. **Not watched in real time**: pace, smoothness and feel are inferred. The reviewer made neither clip nor guides. The maker's notes were opened after the frames 122-242 and the new guides had been looked at. This is rough 3D blocking: nothing here accepts a shot, a design or a film.

## Verdict: HOLD on the clip, one narrow correction. The hand guides are not held.

GP-30 and GP-31 are closed. GP-27 is not: under the front hem at 210-215 his feet still do not read as feet. He is clothed in every frame looked at and nothing is exposed.

| Finding | Class | Evidence (frames) | Smallest fix |
|---|---|---|---|
| GP-27 view under the raised hem | **OPEN** (high; dignity rule) | 156-206: improved, instep and some toes show in front of a clean hem. **210-215**: the front hem lifts, its underside shows, and below it lie a skin-coloured mound without toes and a red-brown hollow, beside his fist. A toe end first appears at 213; the foot reads clearly only from 216. **214 is worse than in proof-c**, where a long hem covered the place. The maker says the feet do not sink in; the picture still reads as a lump. | Hold the front hem down to the finger from about 208 until the foot swings clear at 216, or show the whole foot with toes on top of the finger. |
| GP-30 pointed corner in the seat guide | **FIXED** | `shot-f166-seat-d`, both sizes, clay, depth, edge: nub, cleft and dark spot are gone; one pleated hem, folds over lap and chest, both feet outside it. Left over (low): a tiny torn notch at the lowest hem point; no neckline, hidden by his head. | None needed; say "smock with a collar" in the prompt. |
| GP-31 smock changes length in one frame | **FIXED** | 158-161 and 212-215: the hem moves in small steps; no switch between long and short in 154-236. | None. |
| GP-20 fingers uncountable from the shot camera | **OPEN by nature** | 206-d and all shot views; the manifest marks each "never a hand-geometry guide". | Take anatomy from G1, G2b and G3b only. |
| GP-01, 02, 03 | **FIXED**, preserved | 155-215 the fingers stay low and open; 392-419 unchanged from proof-c; 216-236 foot on the bough, hand to the limb, then he sits. | None. |
| GP-04, 05, 06, 08, 11, 12 | **FIXED**, preserved | Twigs behind him 216-229; looks up and reaches 127-141; steps back 135-150; 243-419 and 0-121 unchanged; largest luma step at 284-344 is 0.40. | None. |
| GP-07 worried face | **FIXED in the main** | Smile from about 190. | None. |
| GP-16, 17, 18, 21 | **FIXED**, preserved | G4b and the `-c` clay, edge and matte files match the manifest; 206-d shows folds, sleeve end, hem and toes. | None. |
| GP-28 hand on the thumb | **FIXED**, preserved | 168-203 the hand rests on the thumb tip. | None. |
| GP-29 Giant reads as bare | **FIXED**, preserved | Coat, buttons, belt and cuff read in 60, 168-170, 300, 405. | Keep "coat" in every prompt. |

## Findings untested before, tested now

- **GP-09 contact shadow: OPEN (low).** Frame 60: snow under the feet is level with open snow within two or three rows (169-175 against 174-175).
- **GP-10 elbow pop at 168-170: FIXED.** Change in the Giant's arm region is 49, 121 and 143 pixels (threshold 8), rising smoothly into the lift; it was over 3,000.
- **GP-14 figure: FIXED for the beard and chin** (clear of the shoulder at 300 and 405). Apparent hand length: UNTESTED.
- **GP-19 G3 hand: FIXED in the main by `G3b`.** Five separate digits, wide gaps, labelled as a raised view. A small torn mark at the thumb web and one at the middle finger's joint remain.
- **GP-25 ringed joints: OPEN (low) in G1** (grooves run right round thumb and fingers); better in G2b and G3b.
- **GP-26 record gaps: FIXED.** Every file in `do_not_use` has a row and a hash.
- **UNTESTED:** GP-13 (bird, second dip, sink of the hand: needs motion); GP-15 (beard hides the face length); GP-22 (the `G6b` edge map is not in either folder); GP-23 (the manifest states one Giant and one 1.0 m child; not measured); GP-24 (G5 not re-measured). A naive viewer's understanding and real-time feel are not judged here.

## New findings (low; none holds the clip alone)

- **GP-32 (frames 167-168).** His hand goes from hanging beside him to lying on the thumb tip in one frame. Already in proof-c. *Fix:* three or four in-between frames.
- **GP-33 (frames 154-157).** The skirt balloons into a smooth dome over his knees as he sits. It is cloth, but odd. *Fix:* flatten it and let the folds run over the knees.
- **GP-34 (frames 222-230).** The hem is notched where the Giant's fingertips cut into it. *Fix:* rest the cloth on the fingertips.
- **GP-35 (guides folder).** Of 193 manifest rows, 64 files are here; 72 more are in the proof-c folder; 57 are in neither. Superseded depth maps lie beside the good ones. *Fix:* pick files by the manifest's `do_not_use` list, never by folder.

## Clothing check

Every frame 122-242 was looked at, enlarged. Frames 0-121 and 243-419 were compared by pixel with proof-c: none differs beyond compression noise, so the earlier check stands for them; about every 20th was seen again. He wears a long-sleeved smock throughout; only head, hands, shins and feet are bare. GP-27 is the one place where the picture can be misread.

## Guides for the paid palm proof

- **Usable now:** `G1-1328x1328-clay` (the brief's own guide, `anchor-gianthand-palm`): right hand, palm to the viewer, five separate digits, no child in it, hash matches. Ask in the prompt for natural creases, not rings. `G1-1328x1328-depth` is usable as support.
- **Before dispatch:** the guide route also needs `G1-1328x1328-matte`; it is in neither folder. Fetch it and check it against its manifest hash.
- **Also usable:** `G2b` (back) and `G3b` (resting) for hand anatomy; `G4b` for the boy seated in the palm; `shot-f166-seat-d` and `shot-f206-d` as staging only. For the child in 206-d use the 1328 depth: the 1280x704 depth is nearly flat on him.
- **Not usable:** everything on the manifest's `do_not_use` list, which includes G2, G3, G4, G6, every first-set and `-b` shot view, `f166-seat-c` and `f206-c`.
- The GP-27 hold does not touch G1. It does hold the use of clip frames 210-215 as a start, end or control picture.

## What the next proof must show

Frames 207-217 only, enlarged one by one: either cloth down to the finger or a whole foot with toes, no hollow under the hem, and no return of GP-31.

## Proof-e retest (same reviewer and limits: stills only, not watched in real time)

Clip sha256 `886e1de14651215d0c23207fa3db0215ce92e2f5b404a34632a892fb077ad173`: verified. **Verdict: HOLD.** Changed frames confirmed: every visible difference from proof-d (over 30 pixels at threshold 14) lies in 153-170 and 183-232, inside the maker's 150-172 and 180-242; outside them one pixel differs (174). All 86 frames of the two ranges were looked at enlarged; the maker's README was read after a first look. He is clothed in all of them; only head, hands, shins and feet are bare.

| Finding | Class | Evidence and smallest fix |
|---|---|---|
| GP-27 | **FIXED at 188-219, REGRESSED at 220-225** (high; dignity rule) | 205-219: two whole feet with ankle, heel and toes; no lump, no hollow. 180-187: the finger still hides the toes, as in proof-d; acceptable. **220-225 (widest 221-224):** the front hem stays lifted while he strides, so the camera looks in under the skirt to its grey inside behind his shins. It is cloth and nothing is exposed, but proof-d had the hem down here. *Fix:* let the hem fall to the finger and ankles as he steps, from about 219 to 226. |
| GP-32 | **FIXED** | 164-170: the hand rises to the thumb tip in steps. |
| GP-33 | **OPEN (low), reduced** | 154-156 the lap is still a full dome; folds now show over the knees. |
| GP-34 | **OPEN (low), shorter** | Hem notched by the fingertips at 227-230 only. |
| GP-36 new | **OPEN (medium), regression** | 221-225: his near hand vanishes behind the sleeve, comes up beside his ear, then drops to his chest at 226-227. The maker says "as in proof-d"; it is not: there the hand passed from hip to chest. *Fix:* restore proof-d's hand path. |
| GP-37 new | **OPEN (low)** | 220-222: the near foot hangs in the air above the finger that should carry him. *Fix:* keep it planted until the far foot meets the bough (about 225). |

Do not use 220-225 as control pictures. `f166-seat-d` and `f206-d` come from proof-d's rig; 206 no longer matches this clip. The next proof needs only 217-230 re-rendered and rechecked. The palm proof (G1) is still not affected.

## Proof-f retest (same reviewer and limits: stills only, not watched in real time)

Clip sha256 `d7a01ec142087b71685c03931429f7eb2f11e724a7791cdc441261b156a79f90`: verified. **Verdict: PASS as a staging proof; no high or medium finding open.** Changed frames confirmed: 217-230 differ from proof-e by 33 to 2,077 pixels (threshold 14); every other frame by at most 2 pixels, which is compression noise. Frames 215-231 were looked at enlarged; the maker's notes were read afterwards. He is fully clothed in all of them: head, hands, and feet to just above the ankle are bare.

- **GP-27: FIXED.** 218-228: the hem lies on the finger and only the leading foot comes out, with ankle and heel. No view in under the skirt; at 218-219 a small gap behind the far ankle shows grey cloth only. 188-217 stay as passed in proof-e.
- **GP-36: FIXED.** 217-228: the near hand goes past his hip to his front, always below the shoulder.
- **GP-37: FIXED.** No foot hangs in the air; the near foot is covered from 219 and is on the bough from 226.
- **GP-34: OPEN (low), nearly closed.** 226-228 lie cleanly on the fingertips; at 229-230 the edge is still ragged.
- **GP-38 new, OPEN (low).** 217-219: the hem falls over the near foot in three frames, with a square step in it at 218-219. It may show as a flick in motion. *Fix in the next pass:* spread it over six to eight frames.
- **GP-39 new, OPEN (low).** 220-225, most at 221-223: the cloth on the leading leg reads like a trouser leg with a cuff. Not a dignity problem, but a generator could draw trousers. *Rule:* say "one long smock, no trousers" in the prompt and do not use 218-225 as control pictures.
- Still open from before, low: GP-09, GP-25, GP-33. GP-20 is open by nature. GP-13, 15, 22, 23, 24 stay UNTESTED.

This PASS closes the frame-level retest only. It does not answer the silent comprehension test, judge real-time motion, or accept a shot. `f206-d` was made from an older rig and no longer matches the clip at 206.
