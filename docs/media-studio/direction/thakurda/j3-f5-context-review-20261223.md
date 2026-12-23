# Thakurda: review of the J3 context around repair F5, and grade test of batch g (23 December 2026)

**Reviewer.** An independent agent on Claude Opus 5.6 (`claude-opus-5-6`). It made none of this material. It read the earlier batch g review and the maker's notes, so it is not blind.
**Scope.** Asset-level and sequence-level technical review of private evidence from the timeline owner. It accepts no cut, closes no register row and accepts no film.

## Material and method
| File | sha256 (start) | What it holds |
|---|---|---|
| `thk-j3-f5-context.mp4` | `75ebd256` | 251 frames, 24 fps, 1920x1080, stereo 48 kHz. By picture match, context frame 47 is film frame 32762, so **film frame = context frame + 32715** (32715 to 32965) |
| `thk-s23-shot8-frames.zip` | `2bcd0870` | Six J3 frames: 32599, 32632, 32665 (shot 7); 32666, 32714, 32762 (shot 8) |

- Every frame was measured for brightness and change. Every sixth frame was seen in a contact sheet; the frames each side of every cut, the caption changes and the last shot were enlarged.
- Brightness is luma, 0 to 255. "Masked" figures leave out the logo and caption areas, so they differ slightly from the maker's full-frame figures.
- The clips are untagged for colour. J3 and the clips were decoded the same way, so the comparison holds; absolute colour is not certified.

**UNTESTED:** Bengali speech, voice, lip or word sync, music and mix by ear; real-time viewing; the join of shot 6 to shot 7 (32598/32599); everything after 32965, including the rest of the accusation, the slot of K2a and shots 12 to 15; any cut with the new clips actually laid in it.

# Part A. The J3 context

## The cuts
All three are hard cuts. There is no dissolve between drawings, no black or flash frame, and no exactly repeated frame was found.

| Join (film) | Shots | Masked brightness step | Joins cleanly? |
|---|---|---|---|
| 32762 / 32763 | film shot 8 to repair S9 | -16.3 | **No.** Bun to long plait; no bindi to bindi; bare shoulder to sleeved blouse; slate sari to teal; dry eyes to streaming tears; open mouth to closed; sunlit window to night candle; other bed and room |
| 32827 / 32828 | repair S9 to repair S10 | -7.7 | **Mostly.** Bindi, plait and room tone hold. The face and the tear drawing change (G-06 of the earlier review) |
| 32917 / 32918 | repair S10 to the shot in the K1 slot | +3.1 | **No.** The light is close, but the people, dress, hair and staging all change (J-02) |

J3 uses the **old** S9 (`d26b09bb`) and S10-v4 (`a6a31663`), both with no grade: gain 1.00, offset within 0.4 of 255.

## Findings
| Id | Film frames | Sev. | Finding | Smallest fix |
|---|---|---|---|---|
| J-01 | 32762/32763 | **high** | E-02 is **confirmed in the cut**, no longer UNTESTED. Shot 8 and S9 show two different girls in two rooms at two times of day | Lay S8-v1 and S9-v2 together (Part B) |
| J-02 | 32918-32965 | **high** | The words "আমার দাদামশায় তোমাদের কি করেছেন—" play over an animated wide shot with a different cast. A long-haired person in a grey-olive tunic stands with their back to us; beside them is a woman in a blue head-scarf and navy sari whom no neighbouring shot shows. Neither has Kusum's plait or teal dress. We cannot tell who is speaking, and her face is lost on her own line | Replace with K1-v3 as a draft, then with a corrected K1 |
| J-03 | 32918-32965 | **high** | In the same shot the man in the doorway has a ragged black bar across his eyes, like broken dark glasses, and wears a mauve short-sleeved top and trousers. S9 has him in a pale kurta and shawl with a moustache. The picture is damaged, and the dress reads as modern | Goes with J-02 |
| J-04 | 32666-32762 | **high** | Shot 8 shows wide-eyed fright. The words are "রোষের গর্জ্জন", a roar of rage | Replace. S8-v1 is better but still lacks anger (G-04) |
| J-05 | 32830-32907 | medium | The caption box in S10 covers the right half and corner of her set mouth. The clenched mouth is half of this shot's anger; it is visible only before and after the caption | Reframe S10 so that the mouth clears the box, or lower the caption on this shot within the safe area |
| J-06 | 32763, 32918 | medium | The logo changes at both ends of the repair. In S9 and S10 it is about a quarter larger and has **no flag**; in the film's own shots it is smaller, with the flag | Lay repairs under the film's one logo layer. Do not burn a second logo |
| J-07 | 32715-32965 | medium | Two caption styles alternate: soft shadow and cream letters in shots 8 and K1 slot; dark rounded box and white letters in S9 and S10 | One style for the whole film |
| J-08 | 32828-32917 | low | S10 barely moves for 3.75 s: about 0.1 of 255 between frames. Shot 8's glide also comes to rest over its last 10 frames. Neither is a true freeze | Accept for the private draft; give S10 a slow visible push when it is remade |
| J-09 | 32763 on | medium | S9 opens with the tears already run, straight after a dry-eyed face, so she never begins to weep | S9-v2 cures this |

**Captions otherwise.** The Bengali shapes look correct when enlarged, including the conjuncts in "অশ্রুরুদ্ধ", "গর্জ্জন", "কৃষ্ণচক্ষের", "সুতীক্ষ্ণ" and "বিদ্যুৎ". Nothing is clipped, no eyes are covered, and each caption clears before its cut. This is a check of shapes by eye, not a native proof-reading.

## Does it read as rage through tears?
**Not yet.** The order on screen is fright, then grief, then anger, then strangers' backs. S10 is the only shot that carries both rage and tears, and it falls on "কহিল", before she speaks. When the accusation starts, her face is gone.

## Sound, measured only
| Measure | Value |
|---|---|
| Integrated loudness, range | -15.0 LUFS, 3.8 LU (10.5 s extract, so not a programme figure) |
| Peak | -3.1 dBFS; no sample near full scale; no clipping |
| Silence | None below -45 dB for 0.25 s. Speech gaps fall to about -31 to -42 dB, so a bed continues |
| Cuts | No click: largest sample step within 20 ms of each cut is 0.007 of full scale |
| Channels | Correlation 0.99, close to mono |

# Part B. Grade test of the new clips

Mean RGB of clean patches, with the spread (standard deviation) of the three channels in brackets. Positions differ where the drawings differ.

| Picture | Skin | Sari or dress | Wall | Masked brightness (contrast) | Edge width, px |
|---|---|---|---|---|---|
| J3 shot 7, 32599 | 177, 98, 53 (20, 16, 9) | grey 106, 88, 64 (40, 33, 25; plait in patch) | 155, 82, 30 | 71.3 (34) | 2.2 |
| **S7-v1**, same frame | 181, 99, 51 (6, 5, 3) | blue 75, 104, 120 (9, 9, 10) | 155, 80, 28 | 70.8 (34) | 2.3 |
| J3 shot 8, 32762 | 132, 70, 41 (1, 1, 1) | 32, 47, 55 (10, 13, 14) | 49, 32, 12 (6, 5, 3) | 57.7 (43) | 2.4 |
| **S8-v1**, same frame | 121, 66, 38 (1, 1, 1) | 11, 42, 50 (3, 7, 7) | 56, 29, 13 (14, 8, 5) | 41.5 (32) | 3.0 |
| J3 S9, 32827 | 117, 66, 39 (1, 1, 1) | 11, 42, 50 (3, 9, 10) | 78, 39, 13 (5, 3, 3) | 47.5 (38) | 2.3 |
| **S9-v2**, same frame | 117, 66, 39 (1, 1, 1) | 11, 42, 50 (3, 9, 10) | 78, 40, 14 (5, 3, 2) | 47.8 (38) | 2.4 |
| J3 S10, 32828 | 118, 76, 53 (3, 2, 2) | not in frame | 46, 29, 11 (2, 1, 1) | 39.8 (34) | 2.3 |
| **S10-v4**, same frame | 118, 76, 53 (3, 2, 2) | not in frame | 47, 29, 12 (2, 1, 1) | 40.0 (34) | 2.3 |
| J3 K1 slot, 32918 | too small | tunic 69, 52, 40 (3, 3, 3) | 98, 45, 15 (21, 11, 3) | 43.8 (35) | 2.0 |
| **K1-v3**, same frame | 117, 66, 39 (1, 1, 1) | 10, 38, 46 (3, 10, 10) | 74, 39, 14 (1, 1, 1) | 46.8 (35) | 3.9 |

Neither side carries real film grain: the fine residual in flat skin is 0.15 to 0.45 of 255. No grain match is needed.

## Correction for each clip
| Clip | Sits in J3? | Correction |
|---|---|---|
| S7-v1 | **Yes against J3's shot 7.** The unpainted areas agree within 2 of 255 | To match shot 7 exactly: gain 0.94, 0.95, 0.89 (R, G, B), then add 7, 5, 4. To meet S8 instead: gain **0.75, 0.76, 0.84**, with the candle flame masked out because it turns green. That cuts the step into S8 from -30 to -13, about what J3 already has there (-15) |
| S8-v1 | **Yes** against S9 (step 0, skin within 4 of 255). It is 16 darker than the J3 shot 8 it replaces, which is right for night | None. Do not lift it to the old shot 8. It is softer than its neighbours, and a grade cannot cure that |
| S9-v2 | **Yes, already.** Identical grade to J3's S9 | None |
| S10-v4 | **Yes, already in J3** | None |
| K1-v3 | **Colour yes; brightness nearly.** Skin equals S9. Step from S10 is +6 masked, +13 full frame | Darken only the doorway (right of about x 1420) by 33 per cent, gain 0.67: the full-frame step falls to about +5. No overall grade. Edges are nearly twice as wide as J3's; that is enlargement, not grade |

## Will replacing shots 7 and 8 create a new visible jump?
- **Shot 6 to S7: light, probably no; identity, probably yes. UNTESTED.** J3's shot 6 was not supplied. S7-v1 has the same light as J3's shot 7, so ungraded it adds no light step. The shot 6 still on record has a bun, hanging earring, red and blue dress, no bindi and a sunlit window. If J3 uses it, the jump already exists and only changes its details: the plait still appears suddenly, and now the bindi and blue dress do too. Grading S7 down makes a step of about 16 to 18 against that still.
- **S7 to S8: yes, visible.** Ungraded it is -30, twice J3's present -15. It also changes light blue to teal, and one room to another. The grade above removes the added light step only. **This is the one new light jump the replacement makes.**
- **S8 to S9: no.** The step is 0.2, with the same face, dress, room and tear state. The worst join in J3 is cured.
- **S9 to S10: unchanged. S10 to K1: a modest step up**, and far better than J3's change of cast.
- **K1 to what follows: UNTESTED.** The jump moves to wherever J3's own pictures resume. If only K1 is replaced, the next cut will meet the old picture.

The gain clearly outweighs the cost: two high breaks go, and one medium step is added.

# What Codex should change in J4
1. Lay S7-v1, S8-v1, S9-v2, S10-v4 and K1-v3 **as one set**, at the frames in `repair-assets-20261223g.md`, without retiming. Never S8 without S9-v2. (J-01, J-02, J-03, J-04, J-09)
2. Remove the wide shot with the masked man and the head-scarfed woman from 32918 onward, and check that no more of it remains after 32965.
3. Grade: S7 gain 0.75, 0.76, 0.84 with the flame masked, **after checking it against shot 6**; K1 doorway gain 0.67; nothing on S8, S9 and S10.
4. One logo layer, with the flag, over film and repairs alike. (J-06)
5. One caption style for the whole film, and move the S10 caption off her mouth. (J-05, J-07)
6. Send native frames of shot 6 (last frame) and of the first frame after K1 and after K2a, or a longer context from 32500 to 33260. Keep it private.

# What the clip maker should change
1. **S7:** bring the dress to S8's teal sari (G-01), darken the plate to the S8 night level at source so no strong grade is needed, and clean the marks in G-02.
2. **S8 and K1:** lower and draw in the brows, so that anger is present when the words speak of it and when she accuses. (G-04, J-04)
3. **S8:** let the water rise in the lid instead of fading in (G-03), and reduce the enlargement or redraw the lines: edges are 3.0 px against 2.3 to 2.4 beside it.
4. **K1:** enlarge less (edges 3.9 px against 2.3 in S10), darken the doorway in the picture, and start moving at once. (G-07)
5. **S10:** reframe a little lower or wider so that her set mouth stands clear of the caption (J-05), add a slow push (J-08), and match S9's tear drawing (G-06).
6. **Shot 6** and later shots 13 and 14: bring them to the frozen sheet, or the identity jump only moves outward. (G-10)

Every change needs a retest in the cut by someone who did not make it, with sound and in real time.
