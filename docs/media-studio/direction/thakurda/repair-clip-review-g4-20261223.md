# Thakurda: independent retest of repair batch g4 (Kusum, scene 23), 23 December 2026

**Reviewer.** An independent agent on Claude Opus 5.6 (`claude-opus-5-6`) that made none of these clips. The earlier review and the task text (which quotes some of the maker's claims) were read first; the frames of all five clips were looked at before the maker's notes. Not fully blind.
**Scope.** Five clips as assets, beside S8-v3, S9-v3, K1-v5 and S13-v2, the frozen sheet (`cc18c7cb`), the source stills of shots 4 to 6, and the current private draft of film frames 32500 to 33260. Nothing here accepts a cut, closes a register row or accepts the film.

## Checks
- All five match the indexed sha256 and size, are 1920x1080 at 24 fps with no audio track, and decode to 145, 113, 91, 114 and 87 frames, as recorded.
- **UNTESTED:** motion at real speed, sound, the Bengali speech, the sob against the sobbing sound, captions, and all five clips laid in the cut.

## Verdicts
| Clip | sha256 | Verdict | Main reason |
|---|---|---|---|
| S5-kusum-v1 | `e83fc6db` | **REJECT** as the prone sobbing figure; usable as a marked placeholder | A hand, a plait and a strip of cloth. Nothing in the frame says face down (M-01) |
| S6-kusum-v2 | `682e8711` | **REJECT**, same terms, same shot | As S5; its last 2.5 seconds are almost still |
| S7-kusum-v4 | `94e379bd` | **REJECT**; keep S7-v3 | The tear is cured. The new eyelids look sleepy and are wrongly drawn (M-03) |
| S10-kusum-eyes-v7 | `1d67c23b` | **CURE WITH CONDITIONS** | Four tears now agree in number with S9 and K1. They are still greyer and beaded (M-04) |
| K2a-kusum-over-v6 | `6bde97c8` | **CURE WITH CONDITIONS** | The kurta is now S9's cream, with a clean edge (M-05) |

## Earlier conditions
| Id | Condition | Status | Evidence |
|---|---|---|---|
| L-01 a | No striped dome; crown out of frame | **FIXED** | No head in any frame seen of either clip |
| L-01 | Reads as a girl face down and sobbing | **OPEN** | M-01. Second method, same result |
| L-01 b | Sob weak | **FIXED** as movement, **OPEN** as meaning | The cloth's crest rises 14 to 22 px of 1080 in about four frames and falls over about fifteen. It was about 4 px |
| L-01 c | Shot 5's dry lifted face gone, crop matched to shot 6 | **FIXED** at asset level | No face; the two clips join with no step (0.0 of 255) |
| L-01 d | Softness | **FIXED** | Edge width 2.3 to 2.4 px by this reviewer's measure (it was 3.5 to 3.7) |
| L-02 | Tear too small | **FIXED** | Visible at full size and at 390 px wide. A drop runs |
| L-02 | Look wary, not angry | **REGRESSED** | Wary has become heavy-lidded and sulky |
| L-02, G-02 | Specks and brow remnants | **OPEN**, partly met | The dark specks above the far brow are gone. A square notch now stands in the hairline there, and small dots remain by the near lid |
| L-02 | Sitting hidden by the closer frame | **OPEN** | Bed, pillow and bent body still in view |
| L-04 | S10's tears match S9 and K1 | **OPEN**, mostly met | M-04 |
| L-06 | Kurta colour | **FIXED** | M-05 |
| L-06 | Trousers, start of the push, her angle | **OPEN** | Unchanged, as the maker says |
| L-03, L-05, L-07 | S8, K1, S13 | **OPEN** | Not in this batch |

## Shots 5 and 6
**Shown cold.** One sees a large hand resting on a pale slab, a black plait hanging in front of it, and a blue strip behind.
- *Girl:* only the plait suggests it. The hand is broad, fills nearly a third of the frame's width and has no bangle.
- *Bed:* no. The slab has no plank, edge or pillow, and could be a bolster or a sheet of paper.
- *Face down:* no. The plait drops straight from the top of the frame over the hand. That is how it hangs from a head held **above** the hand, not from one buried in the bed.
- *Sobbing:* the blue strip pulses while the hand, the plait's end and the slab stay still. It is true movement, not a wobble, but a cold viewer sees cloth moving, not a back heaving.

**The crop.** It looks like a chosen detail, not like censorship or a mistake.
**Clothing.** Nothing reads as unclothed. The skin at the left is the back of the hand. Its wedge shape with no wrist is an anatomical weakness, not an ambiguity of dress.
**Same girl?** Nothing contradicts it: skin, black plait and teal cloth agree with S7 (cloth about 11,40,49 against 13,50,61). The plait tie is brown here, red in S7, green in K2a and blue on the frozen sheet. The sheet's bangles are missing. Identity is not shown, only not denied.
**Room.** It matches neither side. Shot 4's still is a beige daylit room with a shuttered window; S5 is dark with an olive-yellow slab; S7 is an orange wall with a candle.
**The words.** Over shot 5: she lies face down on the plank bed, sobbing in heaves. Over shot 6: "seeing me suddenly enter the room laughing, she". The insert fits the plan's own subject for shot 5 and no longer contradicts the words, but it leaves the voice to say everything. In shot 6 the sob stopping is a sound idea. It then holds one nearly still picture, 8.75 seconds over the two shots.

**A finding outside the batch (M-02, high).** The picked still for shot 4 (`50a77cd4`), the picture for "suddenly I see a girl", shows her **on her back**, with dry open eyes and a hand on her belly. If the cut uses it, the sequence goes from a girl on her back, dry-eyed, to a hand. No picture anywhere shows her face down, so the insert has nothing to lean on. The draft supplied begins inside shot 5, so shot 4 in the cut is **UNTESTED**. The timeline owner should confirm which picture is there.

## Findings
| Id | Clip | Sev. | Finding | Fix |
|---|---|---|---|---|
| M-01 | S5, S6 | **high** | Does not read as a girl face down, sobbing | **The method must change.** Repainting the close still of shot 5 has now failed twice. Solve it in **shot 4**: keep that still's empty room and bed, paint out the figure, and draw a small prone one: plait down a teal back, face hidden in folded arms, feet to the left. At that size a simple drawing is enough. Give the back the measured heave. Continue the same wide or a slow push over shot 5, and use the hand insert only briefly after it. This needs no generator |
| M-02 | shot 4 | **high** | On her back and dry-eyed, against the text | As M-01 |
| M-03 | S7 | **high** | The old upper lashes and crease still float above the new lid, so the far eye has two lids. It droops far more than the near one. With the turned-down mouth it reads as sleepy or scornful, not enraged. A square step of skin cuts into the hair at the brow's end | See below |
| M-04 | S10 | medium | Median tear colour 124,129,130 against S9's 126,144,155 and K1's 128,150,161: too grey. The highlights still break up like beads. The tears are long thin stalks from the lid; S9 has broad pools and short drops | Add blue; use one or two highlights per tear; widen the water at the lid |
| M-05 | K2a | low | Garment Lab 38, 4, 19 against 47, 2, 21 in S9's shaded side: the same hue, about 9 darker, right for a dark doorway. No spill seen on skin, hand, door or background when enlarged; the red collar line is kept. Trousers are dark green and there is no shawl. He has no moustache here or in the draft's next shot, but has one in S9 | Darken the trousers. Check S9's moustache against his frozen sheet |

## S7, and lying, sitting, standing
S6 shows no posture. S7 shows her half sitting or leaning on the bed. S8 shows her upright with the bed behind her. S9 plainly shows her standing. The words over S7 are "at once she left the bed and stood up". So the picture sits exactly on the word for standing. A Bengali viewer who is listening will probably notice. The cut to S8 repairs it about 2.8 seconds later. It is a medium contradiction, not a broken story, but the languid new face makes it worse, because she should be springing up.

- **Join into S8-v3:** a drop of 10.5 of 255. The face, dress and room all change drawing. The single tear carries over; the mood does not.
- **Changed method for shot 7:** stop repainting this seated still. Make the shot from S9's own picture, in which she already stands beside the bed with him at the door. Use its full width, with the water as it stands at the first frame of S8-v3 (pools and one short tear). S8 then becomes the move closer, and S9 returns to the wide.
- **Until then** keep S7-v3. If only a small repair is wanted, take v4's framing and tear with v3's open eyes, and lower the brows only.

## S10-v7 against S9-v3 and K1-v5
Four tears in each of the three shots now; the wide, narrow and rounded ends are of one family. Against v6 the change stays in the eyes and cheeks. At the last frame tested, 197 scattered pixels outside the measured box differ, beside the tears and on outlines; none can be seen. Face, push and chin are unchanged. S10 into K1 is now believable as the same crying.

## The whole run
Contact sheet: S5, S6, S7, S8, S9, S10, K1, K2a, S13, three frames each.

| Join (slot frames) | Step of 255 | Edge width out, in (px) |
|---|---|---|
| S5 to S6 | 0.0 | 2.4, 2.3 |
| S6 to S7-v4 | -7.5 | 2.4, 2.4 |
| S7-v4 to S8 | -10.5 | 2.3, 1.9 |
| S8 to S9 | -5.2 | 1.9, 2.3 |
| S9 to S10 | -6.6 | 2.5, 2.5 |
| S10 to K1 | +0.7 | 2.5, 2.1 |
| K1 to K2a | +0.7 | 2.1, 1.9 |
| K2a to S13 (not adjacent) | -1.6 | 2.0, 2.2 |

No join shows a brightness or sharpness jump that would be a fault by itself. As one performance it holds from S8 to K1: rage with rising tears. It does not yet begin. There is no found, sobbing girl and no springing up. S13 turns to hurt, which suits the words. Four drawings of her face remain (S7; S8, S9 and K1; S10; S13).

## What the timeline owner should lay now (private draft)
Trim 12 frames at each end, hard cuts, no retiming.

| Film frames | Lay | Replaces |
|---|---|---|
| 32828-32917 | S10-kusum-eyes-v7 | S10-v6 |
| 32995-33057 | K2a-kusum-over-v6 | K2a-v5 |
| 32389-32598 | S5-v1 and S6-v2 together, **marked PLACEHOLDER** | the dry lifted face of shot 5 and the off-model girl of shot 6 |

- The placeholder is advised only because both present pictures are worse: they contradict the text, and shot 6 shows another girl. It cures nothing by itself.
- In the draft the picture changes from shot 5 to shot 6 at frame 32511, one frame later than the records say (32510). Laying both clips together removes the question.
- **Do not lay S7-v4.** S7-v3, S8-v3, S9-v3, K1-v5 and S13-v2 stay.

## Can E-02 be called CORRECTED AT ASSET LEVEL for shots 5 and 6?
**No.** The clips take away the wrong girl and the dry face, but they do not put the right girl there: no frame shows her, and the source's prone sobbing figure is still missing. Shots 5 and 6 stay **OPEN**, now together with shot 4. Shots 7 to 11 and 13 keep the status of the last review, shot 7 through v3. In the cut, E-02 is **UNTESTED** for the new clips.
