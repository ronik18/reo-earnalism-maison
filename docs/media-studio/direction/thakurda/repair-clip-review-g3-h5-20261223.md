# Thakurda: independent retest of repair clips, batches g3 (Kusum, scene 23) and h5 (doorway, scene 20), 23 December 2026

**Reviewer.** An independent agent on Claude Opus 5.6 (`claude-opus-5-6`) that made none of these clips. The frame sheets and the frozen sheet were looked at before the full maker's notes. The earlier reviews, the task text and a few lines of the notes on slots had been read first, so this is not fully blind.
**Scope.** Eight clips, as assets only, with S9-kusum-tears-v3 (batch g2, already CURE) as a neighbour. Nothing here accepts a cut, closes a register row or accepts the film.

## Checks
- All eight match the indexed sha256 and size, are 1920x1080 at 24 fps with no audio track, and decode in full. S9-v3 matches its recorded hash. The frozen sheet matches `refs.json` (`cc18c7cb`).
- Every frame was measured for brightness and change. Seen by eye: nine steps through each slot, enlarged faces and tears, eight frames round K1's blink, twelve steps of S6's head and of S10's tears.
- **Edge width** is this reviewer's own measure (10 to 90 per cent rise, median of strong edges, in pixels). The six J3 frames give 2.2 to 2.4 by the same measure.
- A plain box the size of J3's caption was laid over stills of S6, S7, S8, S10, K2a and S13. It covers no mouth, and no tear.
- **UNTESTED:** motion at real speed, sound, the Bengali speech, whether a sob or a blink falls well on the voice, the real captions, and all of these clips laid in the cut.

## Verdicts
| Clip | sha256 | Frames (slot) | Edge | Verdict | Main reason |
|---|---|---|---|---|---|
| F5-S6-kusum-v1 | `f2197dd0` | 113 (89) | 3.5 to 3.7 | **REJECT** | It does not clearly read as a girl face down and sobbing. The head is a smooth striped dome (L-01) |
| F5-S7-kusum-v3 | `9cc34539` | 91 (67) | 2.3 | **CURE WITH CONDITIONS** | Wet from the first frame, but the tear is tiny and the look is wary more than furious (L-02) |
| F5-S8-kusum-v3 | `4e72f8ce` | 121 (97) | 2.1 to 2.2 | **CURE WITH CONDITIONS** | Rage and water from the first frame, and an exact hand-over to S9. One short tear, no reddened lids (L-03) |
| F5-S10-kusum-eyes-v6 | `a3550862` | 114 (90) | 2.3 | **CURE WITH CONDITIONS** | The pipes and the chin line are gone. The tears still change style from S9 and K1 (L-04) |
| F5-K1-kusum-v5 | `11674eb1` | 101 (77) | 2.1 to 2.2 | **CURE WITH CONDITIONS** | A true blink and a head dip. She still looks up and away while accusing (L-05) |
| F5-K2a-kusum-over-v5 | `565ececb` | 87 (63) | 1.8 to 2.2 | **CURE WITH CONDITIONS** | A new shot at last. The young man wears other clothes than in S9 (L-06) |
| F5-S13-kusum-v2 | `50776989` | 82 (58) | 2.3 | **CURE WITH CONDITIONS** | The harness of pipes is gone and the ear is whole. Still a third drawing and room (L-07) |
| F4-S12b-doorway-v5 | `6de7a0ed` | 90 (66) | 3.1 to 4.6 | **CURE** | The jump into S13 is gone. It reads as eyes meeting glare, not as a fade (L-08) |

## The earlier conditions
| Id | Condition | Status | Evidence |
|---|---|---|---|
| Ruling | S7 and S8 wet-eyed from the first frame | **FIXED** | Both first slot frames show water in the lids and one tear out. Nothing starts dry |
| Ruling | Tear tracks and reddened eyes from shot 7 | **OPEN**, partly met | One short track in each shot. S7's red rims do not show at normal size; S8 has none |
| Ruling, G-04, J-04 | Rage leads | **FIXED** in S8, S10, K1; **OPEN**, partly met, in S7 | S7's brows are lowered, but wide eyes and a small flat mouth read as suspicion |
| Ruling, G-10 | Shot 6 is the prone sobbing figure | **OPEN** | L-01 |
| G-10 | Shot 13 on the sheet | **FIXED** | Bindi, plait, small stud, blue sari with pale border |
| G-10 | Shot 14 on the sheet | **OPEN** | Not made |
| K-01 | S8 ends where S9 begins | **FIXED** | S8's last slot frame and S9's first show the same pools, the same single tear and nearly the same length |
| K-02 | Tears tapered, see-through, following the cheek | **FIXED** in S10 | Wide at the lid, a thread below, skin showing through, a bend with the cheek. No tubes and no strip under the lashes. K2a no longer shows a face |
| G-06 | S10's tears match S9's | **OPEN** | Better drawn, but not matched (L-04) |
| K-03 | The chin join | **FIXED** | One jaw stroke, no line across the chin. A faint vertical mottle remains on the chin, low |
| K-04 | Life in K1 | **FIXED** | Blink over about six frames, lids fully closed at two of them, with the head dip. The largest change between frames rises to 0.72 of 255 |
| K-04 | K1's pupils toward the listener | **OPEN** | Unchanged, as the maker says |
| K-05 | K2a is S10's face again | **FIXED** | Another picture and another angle |
| K-06 a, b, d | S13's pipes, ear, red lips | **FIXED** | One thin tapered tear that lengthens; an unbroken ear; muted mauve lips |
| K-06 c | S13's room and portrait | **OPEN**, partly met | Clock and portrait are dimmed. It is still a third room |
| K-06 e | S13's slot | **FIXED** by arithmetic | The caption file puts these words at 22:34.702 to 22:36.386. With the 590-frame offset that is 33103 to 33143, inside the slot. In the cut: UNTESTED |
| G-01, G-02 | S7's dress and marks | **OPEN** | Teal and blue now agree with S8, but it is still a crossed tunic with no sari end over the shoulder. Black specks remain over the outer brow, under the other brow and on the jaw |
| G-03 | S8's water rises in the lid | **OPEN**, partly met | It no longer fades in. The pools still lie as ragged patches below the lid |
| D-01 | The step into S13 of scene 20 | **FIXED** | -1.8 of 255 (it was -75.4) |
| D-02 | Stair-stepped door edges | **FIXED** | Smooth when enlarged. The picture is softer for it |
| T-03 | Word onsets | **UNTESTED** | A Bengali listener must set the frame |

## The run as one performance
Laid end to end: S6, S7, S8, S9, S10, K1, K2a, S13.

- **Identity.** Bindi, plait, skin tone and a blue or teal dress now hold in every shot where they can be seen. There are still four drawings of her face: S7; S8, S9 and K1; S10; S13. S13 is the nearest to the frozen sheet. Acceptable for a draft, medium for a master.
- **Rage.** From S8 to K1 it does not fall back. S7 is the weak start. S13 turns to hurt, which is right when no more words come.
- **Tears.** S7 one short track; S8 one that lengthens; S9 four; S10 two thin pale ones; K1 four broad blue ones; S13 one thin one. S7 to S9 is a believable build. S10 to K1 is not the same crying.
- **Life.** K1 blinks and K2a truly pushes in. S7 is a held drawing under a slow glide: its tear does not move. S8 is a held face for four seconds with one growing tear. S10 has a slow push and two running drops. S13 has the tear and the glide. None is frozen, but only K1 performs.
- **Place.** The room changes from S6 (yellow window) to S7 (candle), to S8 (carved bed), to K2a (plank bed) and S13. Known, and not solvable by repainting.
- **Action.** The words of S7 say she stood up at once. The picture shows her sitting. This comes from the source still.

| Join (slot frames) | Out, in (of 255) | Step |
|---|---|---|
| S6 to S7 | 60.9, 54.7 | -6.2 |
| S7 to S8 | 55.5, 44.9 | -10.7 |
| S8 to S9 | 44.7, 39.1 | -5.6 |
| S9 to S10 | 45.0, 38.0 | -7.0 |
| S10 to K1 | 39.8, 41.0 | +1.2 |
| K1 to K2a | 41.3, 41.0 | -0.2 |
| K2a to S13 (not adjacent) | 36.8, 35.9 | -0.9 |
| Scene 20: S12a to S12b | 158.8, 170.5 | +11.6 |
| Scene 20: S12b to S13-bow-v2 | 121.8, 120.0 | -1.8 |

No join is a visible brightness jump. The joins into S6, into S7 if S6 is not laid, and out of S13 are UNTESTED.

## Findings
| Id | Clip | Sev. | Finding | Smallest fix |
|---|---|---|---|---|
| L-01 | S6 | **high** | (a) The painted head is an even, striped dome with no nape, ear or neck, and the plait stands on its very top. The hand rises in front of it. A cold viewer sees a lidded shape behind a hand before seeing a girl lying down; her body is only a strip of blue at the edge. (b) The sob is weak: about 5 to 7 px on the head and 4 px on the cloth, against a 33 px push. (c) The source still of shot 5 has the same framing, with her face lifted, dry eyes open and grey cloth. If the cut has that picture before this clip, the hand and plait stay in place while her face turns into the dome. (d) It is the softest clip of the batch | **Changed method:** stop drawing the crown. Reframe the same source on the gripping hand, the plait lying over it and the blue cloth, with the head almost wholly above the frame. Give the heave to the cloth and the plait, about three times stronger. Treat shot 5 with the same crop, cloth colour and grade, so that no dry face is shown. A true prone figure needs a new picture, which is the owner's decision |
| L-02 | S7 | medium | The tear is about 30 px long and a few px wide in a full frame, and will hardly show on a phone. The expression is wary. Brow remnants and specks show when enlarged. The tear and the face do not move | Enlarge about 1.3 times onto head and shoulders, which also hides the tunic and most of the sitting. Lengthen the track, narrow the eyes slightly, clean the specks, let one drop run |
| L-03 | S8 | medium | A girl who has been sobbing has one new tear and clear lids. The limit is S9, which opens the same way | Add a faint dried track and a reddened lower lid to S8, S9 and K1 together, never to one alone. Add one blink with K1's method |
| L-04 | S10 | medium | Pale threads with a dashed highlight, somewhat like a string of small glass beads. Four blue tears in S9, two pale ones here, four blue again in K1 | Break the highlight into two or three uneven parts instead of a regular dash, and add S9's blue. In K1, lower the opacity of the two outer tears |
| L-05 | K1 | medium | Eyes up and away on "আমার দাদামশায় তোমাদের কি করেছেন". Pale halo round the face from the sharpening, seen enlarged | Repaint the pupils in S8, S9 and K1 together |
| L-06 | K2a | medium | The young man wears an olive kurta and dark trousers. In S9, seconds before, he wears cream with a shawl, and the shot plan puts him in cream again just after. He now hides behind the door, where S9 has him standing open to view. She faces the bed, not him, so the accusation has no direction | Recolour the kurta to S9's cream and darken or crop the trousers. Start the push nearer to him, so that his face carries the words. Accept her angle for a draft |
| L-07 | S13 | medium | Two hard red discs on the cheeks. The stud hangs just off the lobe, against the hair. The water in the eyes is hardly visible | Halve the blush and spread it. Move the stud up onto the lobe. Brighten the lid water a little |
| L-08 | S12b | low | The walls lose about 49 of 255 over the slot, mostly in the middle second. The sky stays white throughout, which is why it reads as exposure and not as a fade. The door leaf ends almost black, with a grainy halo outside the arch. The wall in S13 is still another wall | Hold the door leaf slightly above black. Someone must watch it once at real speed |

## What Codex should lay now (private cut)
Trim 12 frames at each end; hard cuts; no retiming.

| Film frames | Lay | Replaces |
|---|---|---|
| 32599-32665 | F5-S7-kusum-v3 | the shot 7 in J3 (hoop earrings, grey blouse), S7-v1, S7-v2 |
| 32666-32762 | F5-S8-kusum-v3 | the shot 8 in J3 (open mouth, no bindi), S8-v1, S8-v2 |
| 32763-32827 | F5-S9-kusum-tears-v3 (unchanged) | S9-v2 and older |
| 32828-32917 | F5-S10-kusum-eyes-v6 | S10-v4, S10-v5 |
| 32918-32994 | F5-K1-kusum-v5 | K1-v3, K1-v4 |
| 32995-33057 | F5-K2a-kusum-over-v5 | K2a-v3, K2a-v4 |
| 33103-33160 | F5-S13-kusum-v2 | the old shot 13; S13-v1 was never to be laid |
| 29081-29146 | F4-S12b-doorway-v5 | S12b-v3, S12b-v4, S12c-v3 |

- Lay S7 to K2a **as one set**. S8-v3 must be followed by S9-v3.
- **Do not lay S6-v1.** Shot 6 (32510-32598) stays an open fault in the cut and should be marked as such. The old picture there is off-model, so this is a hold, not a preference for it.
- Frames 33058 to 33102 have no clip from this maker, and were not seen.

## Can E-02 be called CORRECTED AT ASSET LEVEL for shots 6 to 13?
**Not for 6 to 13. Yes for shots 7 to 11 and 13.** In those, every picture of Kusum now carries the frozen sheet's markers, and none shows the other girl. Shot 6 has no accepted replacement. Shot 12 is planned as a picture of the young man and was not examined. Shot 5 (dry-eyed, no bindi seen, grey cloth) and shot 14 also stay OPEN. In the cut, E-02 is **UNTESTED** everywhere.

**Before a master:** L-01 first, then L-02, L-03, L-04 and L-06, with shots 5 and 14. L-05 and L-07 are strongly advised. Each needs a retest in the cut, with sound and at real speed, by someone other than the maker.
