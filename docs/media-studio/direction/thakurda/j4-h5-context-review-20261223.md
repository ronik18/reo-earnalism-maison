# Thakurda: review of the J4 context around repair h5, scene 20 (23 December 2026)

**Reviewer.** An independent agent on Claude Opus 5.6 (`claude-opus-5-6`) that made neither the clips nor the cut. The frames were looked at before the makers' notes. The task text named the expected clips, so this is not fully blind.
**Material.** `J4-h5-PRIVATE-DRAFT-HOLD.mov`, sha256 `609d189a…`, 685 frames, film frames 28592 to 29276 (file frame + 28592), 1920x1080, 24 fps, 48 kHz stereo, one Bengali subtitle track.
**Limits.** The reviewer cannot hear and cannot watch in real time. Sound was only metered. No recogniser was run: no Bengali one is installed. This accepts nothing.

## Verdict: NOT READY for a person's viewing
One fault forces this: **a single frame of the old, wrong bow (joined palms, goatee, ochre wall) flashes at 29241**. Laying the guest clip as delivered removes it. The run, the doorway and the light step are good enough to be watched after that.

**Timeline owner, in this order**
1. Remove the flash at 29241 (J4H-1). Preferred: lay S13-v2 on 29147-29215 and S14-guest-v3 from 29216 (J4H-2). Minimum: extend S13-v2 by one frame.
2. When S14 is laid, move its lines into the subtitle track (J4H-3), and check its last frame against the next shot (J4H-2).
3. One logo layer over film and repairs (J4H-4).
4. One caption style, placed clear of his mouth in the bow (J4H-5).
5. Set the "ছুটিয়া" cut with a Bengali listener (J4H-6).

**Clip maker**
1. Before a master: the three different faces of the old man (J4H-7).
2. Finishing: S13's garment and dip, S12a's still opening, S14's light (J4H-8, J4H-9, J4H-10).

The true salaam needs a new picture and stays an open owner decision.

## 1. Shot table
The scene is f01s020, take 3, from "ছোটলাট সাহেব আয়া!" to "আমার এক প্রিয়বয়স্যকে ঘরে". The runner and the bower are both the old man, Kailas. The only young man in the span is the guest.

"Difference" is the mean absolute RGB difference of 255 from the delivered clip, at its frame offset.

| Film frames | Picture | Difference, offset | As delivered? |
|---|---|---|---|
| 28592-28627 | Original: the chaprasi at the door | - | - |
| 28628-28759 | S9-canon-v2 | 0.33, 12 | Yes |
| 28760-28942 | S10-ganesh-v3 | 0.43, 12 (v2: 0.63) | Yes; the old inner cut at 28896 is gone |
| 28943-29080 | S12a-pant-v3 | 0.26, 12 | Yes |
| 29081-29146 | S12b-doorway-v5 | 0.19, 12 (v4: 41) | Yes |
| 29147-29240 | S13-bow-v2, **full length** | 0.39, 12 | **No.** Asked: 29147-29215 only |
| **29241** | **Original shot 13, one frame** | - | **No.** Left in by mistake |
| 29242-29276 | Original shot 14, the guest | 55 against S14-v3 | **No.** S14-guest-v3 is not laid |

No laid clip is scaled, retimed or regraded: colour bias is under 0.3 of 255.

The maker and the h3 review gave 29241 as the first frame of shot 14. In this timeline it is **29242**. Full-length S13 was the permitted fallback without S14, but its slot is one frame short, which exposes the old picture.

## 2. Earlier conditions, in this cut
| Id | Condition | Status | Evidence |
|---|---|---|---|
| R-02, T-01 | The run: no sliding figure, no other man | **FIXED** | 29081-29146 hold only the doorway, with a running push |
| D-01 | Reads as a run toward glare, not a fade | **FIXED** on frame steps | Walls fall from 168 to 119 of 255 while the sky stays white. Real-time view: UNTESTED |
| D-01 | Light step into the bow | **FIXED** | 120.8 to 118.7, step -2.1 |
| D-02 | Stair-stepped door edges | **FIXED** | Smooth. The door leaf ends nearly black, low |
| T-02 | The push is strong enough | **FIXED** | The door grows and moves toward the centre |
| T-03 | Word onsets | **UNTESTED** | See section 4 |
| R-01 | Ganesh's eye and nose smears | **FIXED** | v3 is laid |
| R-03 | Jagged wall patches | **FIXED** | None seen |
| R-04 | S13 small dip, tan garment | **OPEN** | Unchanged |
| H-05 ruling | No joined palms on "সেলাম" | **REGRESSED**, one frame | Clean on 29147-29240. The palms return at 29241 |
| H-05 | A true salaam is shown | **OPEN** | Owner decision |
| S13 insert | The guest is on screen for "ইংরাজবেশধারী" | **OPEN** | The bow is still on screen |
| T-04 | Guest details | **OPEN** | The original remains: pale blue eyes, red fleck under the ear, lettered wall plate, lamp flame |
| H-02 | Ganesh's hair and forehead mark | **OPEN** | Hair much fuller, no mark, skin darker than his frozen sheet |

**Identity against the frozen sheets**
- **Old man.** White pagri, brows and moustache hold in S9, S12a and S13. S13 is nearest to the sheet. S12a is farthest: long nose, round eyes, pointed moustache, shirt collar. The face changes at 28943 and again across the doorway into 29147.
- **Old man at 29241.** Another person: goatee, no moustache, green eyes.
- **Guest.** Top hat, black coat and gloves match. The eyes should be brown, the beard is far longer, and the collar and tie differ.
- **Chaprasi.** The turban matches. The coat is olive-grey with no red sash visible; the sheet has white livery with a red sash. This is an original shot, not a repair.

## 3. The span as one sequence
| Join | Luma out, in | Step | Edge width out, in (px) | Reads as |
|---|---|---|---|---|
| 28628 | 72.2, 184.1 | **+111.9** | 1.6, 1.6 | Dark hall to a very bright room. Strong, but a change of place |
| 28760 | 186.7, 113.9 | **-72.7** | 1.9, 2.0 | White room to brown room, though they are together |
| 28943 | 118.9, 156.3 | +37.4 | 1.9, 1.9 | Room colour changes again, to peach |
| 29081 | 156.9, 168.4 | +11.5 | 3.3, 3.3 | Same room. Good |
| 29147 | 120.8, 118.7 | -2.1 | 2.2, 2.4 | Even light; another wall |
| 29241 | 118.4, 76.6 | **-41.8** | 2.5, 2.8 | **Flash** |
| 29242 | 76.6, 72.8 | -3.9 | 2.8, 2.6 | End of the flash |

- Edge width is this reviewer's own measure, on one frame each side. It varies with the picture and is only a guide.
- No black frame. No other flash.
- **Held pictures.** None is frozen. S10 (7.6 s) moves least of the repairs, but he blinks three times. S12a is almost still for about its first 2.5 s, apart from one blink. The original guest moves very little, and he is on screen only 1.5 s here.
- **Logo.** Same size and place in the original shots. It is **absent for all of 28628-29240, 25.5 s**, then returns.
- **Captions.** The subtitle track was burned in twice.
  - The first test used a poor font and no Bengali shaping, and broke every conjunct. That was the test's fault, not the file's.
  - With Noto Sans Bengali and proper shaping, all six cues form correctly, including "ঠাকুর্দ্দা", "শুভ্র", "প্রস্তুত", "ভৃত্য", "সন্নতদেহে" and "বারম্বার". A player without Bengali shaping will show them broken.
  - The words match the take text. Lines break sensibly, at two lines or fewer.
  - The original captions are larger, cream, with a soft shadow. The track has no style of its own, so size and position depend on the player.
  - In the bow the two-line cue lies on his **chin**, about 15 px under the mouth at the small test size. At the size of the burned captions it would probably touch the lower lip. In other shots no face is covered.

## 4. Picture against words (cue times, not heard)
| Cue | Film frames | On screen | Agrees? |
|---|---|---|---|
| ছোটলাট সাহেব আয়া! (burned) | to 28610 | The chaprasi announces | Yes |
| ঠাকুর্দ্দা … পাগ্‌ড়ি পরিয়া | 28644-28757 | The old man in white robe and pagri | Yes |
| প্রস্তুত হইয়াছিলেন … গণেশটিকেও … জামা | 28762-28893 | Ganesh | Yes from "তাঁহার পুরাতন ভৃত্য". The first words are still about the old man, low |
| পরাইয়া … রাখিয়াছিলেন। | 28897-28957 | Ganesh, then the old man from 28943 | Yes. The cut leads by about 15 frames |
| ছোটলাটের … হাঁপাইতে … কাঁপিতে | 28958-29072 | The frightened old man | Partly. He trembles with a closed mouth |
| ছুটিয়া দ্বারে গিয়া উপস্থিত হইলেন— | 29072-29144 | The old man to 29080, then the doorway | Yes, if the onset holds |
| এবং সন্নতদেহে … সেলাম … ইংরাজবেশধারী | 29149-29239 | The bow throughout | "সন্নতদেহে বারম্বার" yes. "সেলাম" is not shown but not contradicted, **except at 29241**. "ইংরাজবেশধারী" **no**: the guest is meant |
| আমার এক প্রিয়বয়স্যকে ঘরে (burned) | from 29243 | The guest | Yes |

**"ছুটিয়া".** The run starts at 29081. The cue starts nine frames earlier, over his still figure, but that cue was itself placed by estimate. The level curve has two dips in speech, at 29046-29053 and at 29093-29101. If the word follows the second, it starts near **29102**, and the doorway comes about 21 frames early. The meter cannot decide.

## 5. Sound, meters only
- Integrated -15.4 LUFS, range 2.5 LU, true peak -1.7 dBTP. No clipped sample.
- No click-like jump stands out at any picture cut. The sound runs through the cuts, including 29241.
- No digital silence. One stretch over 0.5 s below -38 dB: 28608-28646, about 1.6 s near -47 dB, between the announcement and the next sentence. It looks like a planned pause; a listener should confirm.

## 6. New findings
| Id | Film frames | Sev. | Finding | Fix | Owner |
|---|---|---|---|---|---|
| J4H-1 | 29241 | **high** | One frame of the old shot 13 flashes between the bow and the guest. It also brings back the joined palms | Lay S13 and S14 as in J4H-2, or extend S13-v2 by one frame (it has a 12-frame tail) | Timeline owner |
| J4H-2 | 29216-29276 | medium | S14-guest-v3 is not laid and S13 is not shortened. Blue eyes, ear fleck, plate and flame remain, and "ইংরাজবেশধারী" is spoken over the bow | Lay both together. The start of shot 14 was one frame out in the notes, so check the end at 29338/29339 for the same error before laying | Timeline owner |
| J4H-3 | from 29243 | medium | The guest's lines exist only as burned captions. S14-v3 has none, so laying it would lose them | Add cues for "আমার এক প্রিয়বয়স্যকে ঘরে" and "লইয়া গেলেন।" | Timeline owner |
| J4H-4 | 28628-29240 | medium | No logo for 25.5 s | One logo layer over everything | Timeline owner |
| J4H-5 | 28644-29239 | medium | Two caption styles; the bow's cue lies on his chin and may touch the mouth when enlarged | One burned style. Lower that cue within the safe area, or reframe S13 slightly higher | Timeline owner |
| J4H-6 | 29072-29102 | medium | The onset of "ছুটিয়া" is uncertain by up to 30 frames, and the cue and the cut disagree by nine | A Bengali listener names the frame; then move cue and cut together. S12a has 24 spare tail frames, S12b 12 at the head | Timeline owner |
| J4H-7 | 28943, 29147 | medium | Three drawings of the old man in 25 s: nose, eyes, collar and moustache change | Bring S12a nearer the sheet first: smaller irises, shorter moustache, band collar | Clip maker |
| J4H-8 | 29147-29240 | low | Tan garment after white; the bow is a nod (R-04) | Whiten the garment; about double the dip | Clip maker |
| J4H-9 | 28943-29012 | low | He stands almost still where the voice becomes breathless | Start the panting earlier | Clip maker |
| J4H-10 | 28628-28943, 29216 | low | Room brightness jumps by 73 and 37 of 255 between S9, S10 and S12a. Laying S14 will add a step of about -43 into evening gold | Bring S10 up and S9 down a little; cool and lift S14 | Clip maker |
| J4H-11 | 28592-28627 | low | The chaprasi's coat is olive-grey with no sash visible, unlike his sheet | Recolour, or record as accepted | Timeline owner to route |

## UNTESTED, owed to a person
Real-time viewing; all sound by ear; Bengali speech and word timing; a native reader's check of the subtitles; the joins before 28592 and after 29276; S14-v3 laid in the cut.
