# Thakurda: independent review of repair clips, batch g, Kusum in scene 23 (23 December 2026)

**Reviewer.** An independent agent on Claude Opus 5.6 (`claude-opus-5-6`) that made none of these clips. The frames, the run sheet and the frozen sheet were looked at before the maker's notes were read. The task text had already given some of the maker's figures and claims, so this is not fully blind.
**Scope.** The five new clips and the kept S10-v4, as assets and as one run. Nothing here accepts a cut, closes a register row or accepts the film.

## Method and limits
- All six files match their indexed sha256 and size, are 1920x1080 at 24 fps and silent, and decode in full. The frozen sheet matches `refs.json` (`cc18c7cb`).
- Every frame was measured for brightness and for change. Seen by eye: first, middle and last frame of each clip, ten steps through S9's tears, five through S8's, and enlarged details of S7, S8 and S9.
- **Edge width** is the median width in pixels of the strongest edges at full size (a guide, not a pass mark).
- **UNTESTED:** the grade against the film's neighbouring shots (the cut is not here), real-time motion, sound, the Bengali speech, and every join in the actual cut.

## Verdicts
| Clip (THK-F5-) | sha256 | Frames (slot) | Edge width | Verdict | Why |
|---|---|---|---|---|---|
| S7-kusum-v1 | `b6d32af3` | 91 (67) | 2.3 | **CURE WITH CONDITIONS** | Bindi, plait and stud now agree with the sheet. The dress is not a sari (G-01), and there are paint marks (G-02) |
| S8-kusum-v1 | `ac780c35` | 121 (97) | 3.1 | **CURE WITH CONDITIONS** | On-model, and the cut into S9 matches. The water fades in like a dissolve (G-03), and the anger is missing (G-04) |
| S9-kusum-tears-v2 | `50e5e7f6` | 89 (65) | 2.3 | **CURE** | The tears really arrive. Two small notes (G-05) |
| S10-kusum-eyes-v4 | `a6a31663` | 114 (90) | 2.2 | **CURE** (stands) | The only shot of the six with her anger in it. Tear style differs (G-06) |
| K1-kusum-v3 | `59808f69` | 101 (77) | 4.1 | **CURE WITH CONDITIONS** | On-model at last, so its part of E-02 is FIXED. Soft, frozen start, wrong feeling for the words (G-04, G-07) |
| K2a-kusum-close-v3 | `3188d056` | 87 (63) | 5.5 | **REJECT** | Too soft, and the same unmoving face a third time while she accuses (G-08) |

## Do the tears arrive?
**In S9, yes.** Each track grows down the cheek from the lid with a bead at its head, one after another (inner left, right, outer left, then the drops), while the face stays one drawing. It reads as a change in her, not as a cross-fade between two drawings. It is still a painted effect on a still face: no blink, breath or tremble. On a small screen the tracks are only a few pixels wide.

**In S8, no.** The pools keep one fixed shape and only gain opacity. At the first slot frame they are grey see-through patches lying on the cheek below each eye, like bags or a stain. That is a dissolve.

## Is hurt with a closed mouth right for S8?
**Half right.** The words over S8 are "এবং অশ্রুরুদ্ধ কণ্ঠে রোষের গর্জ্জন আনিয়া": bringing a roar of rage into a voice choked with tears.
- The closed mouth is right. The narrator is speaking, she has not spoken yet, and the replaced open-mouthed picture looked frightened, not angry.
- The feeling is not complete. Lifted inner brows and a drooping mouth say sorrow and pleading only. No রোষ is visible.
- The run then goes pleading (S8, S9), furious (S10), pleading (K1, K2a). Her anger lasts one shot and is gone when she says "আমার দাদামশায় তোমাদের কি করেছেন— কেন তোমরা তাঁকে ঠকাতে এসেচ—". Those are the lines that need it most.

## The run laid end to end
- **Identity:** S8, S9, K1 and K2a are one drawing and agree fully. S7 and S10 are two other drawings: S7 has brown irises, a thin neck, painted lips and glossy hair; S10 has an anime-like face with a sharp chin. Bindi, plait and skin tone hold them together. Acceptable for a draft, medium for a master.
- **Age:** a girl in her teens throughout, right for "বালিকা". S7 looks the youngest. The frozen sheet looks a few years older than all of them.
- **Dress:** S8 to K2a have a sleeved blouse and a sari, but deep teal without the sheet's wide pale border. S7 is light blue. The colour therefore changes at the S7 to S8 cut.
- **Room:** S7 is a low plank bed against a mud wall with a burning candle. S8 is a carved bedstead, framed pictures and a candle without a proper flame. The place changes along with the light at one cut. The text's bed is a "তক্তপোষ", which S7 fits and S8 to K2a do not.
- **Period:** blouse, plait, bindi and sari are plausible. Not right for the place and time: S7's crossed collar, the thick quilt, and the long pull handle on S9's door. The last two are in the already adopted still.

| Join (slot frames) | Brightness out, in (of 255) | Step | Reading |
|---|---|---|---|
| S7 to S8 | 75.6, 45.1 | **-30.6** | Plainly visible, with a change of room and dress. Needs a grade (G-09) |
| S8 to S9 | 45.1, 39.0 | -6.1 | Good. Same face and same tear state |
| S9 to S10 | 45.0, 38.2 | -6.7 | Good in light; the tear style changes |
| S10 to K1 | 39.3, 53.6 | **+14.3** | Mostly the orange doorway. Visible (G-07) |
| K1 to K2a | 53.4, 45.0 | -8.4 | Only 1.3 times closer on the same frozen face; likely to read as a twitch |

The maker's figures (30 and 14.5) are confirmed.

## Findings and conditions
| Id | Clip | Sev. | Finding | Condition or smallest fix |
|---|---|---|---|---|
| G-01 | S7 | medium | She wears a cross-over tunic with a banded collar and a dark skirt or wrap. No sari falls over the shoulder. The maker's "on-model" is therefore not right for the dress | Paint the sheet's sari end over the blouse, from the waist across to the shoulder, with its pale border, in the teal of S8. If that fails on the drawing, crop to head and shoulders |
| G-02 | S7 | low | Ragged black specks on the jaw line (about x 893, y 450 and x 955, y 510), a pale strip where the pillow meets her chest (x 1020, y 710), and an unpainted beige wedge at the knee (x 1095, y 1060). Positions are at frame 45 | Clean all four |
| G-03 | S8 | medium | The water fades in as a fixed shape (see above) | Keep S8's frame timing and end state. Replace opacity with a rising waterline inside the lower lid: a thin bright line first, then the pool, spilling below the lid only near the end. Start with no patch on the cheek |
| G-04 | S8, K1 | medium | Sorrow without anger | Repaint the brows only: inner ends lower and drawn together, as in S10. Ease that change in during S8, and keep it in S9 and K1. No generator needed |
| G-05 | S9 | low | At about frame 60 the falling drop flares bright cyan over the end of the outer left track. She also faces us while the narrator, at whom she is looking in the text, stands behind her (adopted staging) | Lower the drop's opacity where it overlaps. Accept the staging |
| G-06 | S9, S10 | medium | S9 has broad blue tracks with a pool and loose drops. S10 has thin grey wires with round beads, shorter on the face, and no pool. The state agrees but the drawing does not; it looks as if the tears partly dried in one cut | Repaint S10's tracks broader and bluer with a pool at the lid, to S9's pattern. S10-v4 can stay until then |
| G-07 | K1 | medium | Nothing moves in the first second (24 slot frames), then only a 2 per cent push. Enlarged 3.5 times and soft. The doorway adds the brightness step | Start the ease at the first slot frame, and let one tear run. Hold the frame nearer 2.8 times. Darken the doorway by about a third |
| G-08 | K2a | **high** for the slot | Edge width 5.5 is the softest of batches g and h. Same face, same mouth, tears hanging still, 1.3 times nearer | **Changed method:** do not enlarge this drawing again. Reframe S10's sharper drawing about 1.3 times onto the eyes, with its tears repainted as in G-06. It gives "কেন তোমরা তাঁকে ঠকাতে এসেচ" the anger it needs and a true change of picture after K1 |
| G-09 | S7, S8 | medium | The brightness and colour step | Grade S7 down and cooler, roughly half way to S8, once shot 6 of the cut can be seen |
| G-10 | the run | **high**, UNTESTED | On the stills on record, shot 6 before the run and shots 13 and 14 after it have no bindi. Shots 6 and 13 also have a bun and other earrings, and 14 has a bare back. If the cut uses them, she changes on both sides of this repair. She is also sobbing in shots 4 to 6 but dry-eyed in S7 | Repair 6, 13 and 14 to the sheet before a master. Give S7 wet lashes or a faint dried track, so that S9 reads as new tears |

## Can the six go into a private cut now as one set?
**Not as six. Five can.** S7, S8, S9, S10 and K1 should go in together now, as a labelled private draft: they are clearly nearer the frozen sheet than what they replace, and mixing them with the old shots 7 and 8 would bring E-02 back. K2a-v3 may hold its slot only as a marked placeholder until the S10 reframe exists, because v2 is off-model and the smiling elder is worse. It must not go into a master.

E-02 is FIXED at asset level for shot 8 and K1, in part for shot 7 (G-01), and stays OPEN for the scene (G-10). Every condition needs a retest by someone other than the maker, in the cut, with sound and in real time.
