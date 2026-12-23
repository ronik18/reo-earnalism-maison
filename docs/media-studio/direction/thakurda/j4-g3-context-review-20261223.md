# Thakurda: independent review of the J4 draft around scene 23 with batch g3 laid in (23 December 2026)

**Verdict for this context: NOT READY for a person's viewing.** All seven repair clips are laid correctly, and shots 7 to 11 and 13 now hold together. The film's old pictures still stand on both sides of them. Shots 5, 6 and 14 show another girl, dry-eyed, on the lines that say she is sobbing. The logo also goes off twice and comes back twice inside 32 seconds.

This accepts nothing: no cut, no register row, no film.

**Reviewer.** An independent agent on Claude Opus 5.6 (`claude-opus-5-6`). It made neither the clips nor the cut. The contact sheets were looked at before the makers' notes, but the task text had already named the earlier findings, so this is not fully blind.

**Limits.** This reviewer cannot hear and cannot watch in real time. Pictures were judged from decoded still frames. Sound was measured with meters only; no recogniser was run.

## Material and method
- `J4-g3-PRIVATE-DRAFT-HOLD.mov`, sha256 `6190563a…`, 761 frames, film frames 32500 to 33260. **Film frame = file frame + 32500**, counting from 0.
- Every 12th frame was seen, plus three frames each side of all ten cuts. Every frame was measured.
- Each clip was matched to the cut frame by frame at 960x540, over every possible offset.
- Brightness is luma, 0 to 255. "Masked" leaves out the logo and caption areas. Edge width is this reviewer's own measure in pixels; compare it only within this file.

## 1. What is on screen
| Film frames | Length | Picture | Laid as the table says? |
|---|---|---|---|
| 32500-32510 | 11 (end of the shot) | Original shot 5 | Left in; OPEN |
| 32511-32598 | 88, 3.7 s | Original shot 6 | Left in; OPEN |
| 32599-32665 | 67, 2.8 s | S7-v3 (`9cc34539`) | Yes |
| 32666-32762 | 97, 4.0 s | S8-v3 (`4e72f8ce`) | Yes |
| 32763-32827 | 65, 2.7 s | S9-v3 (`f8958219`) | Yes |
| 32828-32917 | 90, 3.8 s | S10-v6 (`a3550862`) | Yes |
| 32918-32994 | 77, 3.2 s | K1-v5 (`11674eb1`) | Yes |
| 32995-33057 | 63, 2.6 s | K2a-v5 (`565ececb`) | Yes |
| 33058-33102 | 45, 1.9 s | Original shot 12, the young man | No clip was due |
| 33103-33160 | 58, 2.4 s | S13-v2 (`50776989`) | Yes |
| 33161-33260 | 100, to the end of the file | Original shot 14 | Left in; OPEN |

**No departure from the replacement table.** Every clip starts at its frame 12 and fills its slot exactly. The mean difference from the delivered file is 0.24 to 0.50 of 255, with no colour offset above 0.11 and no region that differs. So nothing is trimmed wrongly, scaled, regraded or retimed, and no old clip is left in.

The original cut from shot 5 to shot 6 falls at 32510/32511. The clip records put it at 32509/32510. See J4G-6.

## 2. Earlier findings
| Finding | Status | Evidence |
|---|---|---|
| E-02 at 32762/32763 | **FIXED** | Same face, bindi, plait, teal sari, room and single tear on both sides |
| E-02, shots 6 to 13 as a whole | **OPEN** | See the identity table below |
| J-02, wrong wide shot with another cast | **FIXED** | 32918-33057 is K1 and K2a. No frame of it remains |
| J-03, black bar over a man's eyes | **FIXED** | Not present in the span |
| J-04, fright where the words are rage | **FIXED** in S8 | Drawn-down brows from 32666 |
| J-05, caption over the mouth in S10 | **FIXED** as rendered here | Her mouth is near y 840-870; the line is near y 1010, and a line in the burned captions' position (about 990) also clears it. A player may place the track elsewhere |
| J-06, logo size and flag | **REGRESSED** in another form | The repairs now have no logo at all. See J4G-3 |
| J-07, two caption styles | **OPEN** | Cream letters on a soft shadow (burned) against whatever style the player gives the track. See J4G-4 |
| J-08, S10 barely moves | **OPEN**, partly met | Mean change 0.18 of 255 a frame. The slow push and two running drops are there |
| J-09, tears already run after a dry face | **FIXED** at S8 to S9 | The dry-to-wet break has moved to 32598/32599 |
| S8 and K1 softer than their neighbours | **FIXED** | Edges 2.3 to 2.4 and 2.3 to 2.4; their neighbours 2.1 to 2.5 |
| Grade differences inside the repair run | **FIXED** | Largest step 10.7 (section 3) |
| Grade at the joins with the old pictures | **OPEN** | -40.1 at 32599 and +31.7 at 33161. See J4G-5 |
| Sound -15.0 LUFS, peak -3.1 dBFS | Similar, not a fault here | -15.3 LUFS, -2.9 dBTP on a longer span |
| L-02 to L-07 of the clip retest | **OPEN** | All are visible in the cut as described there |

### Is she the same girl, by the frozen sheet?
The sheet has a round bindi, a long plait over the shoulder, a small stud, a sleeved blue blouse, and a pale blue sari with a white border.

| Shot | Same girl? | Evidence |
|---|---|---|
| 5 | **No** | No bindi seen, grey cloth, dry open eyes behind the plait |
| 6 | **No** | Bun, hanging jewelled earring, red and blue collared dress, no bindi, daylight window, blush lines, dry eyes |
| 7 | Yes, by markers | Bindi, plait, stud. The dress reads as a tunic; the face is thinner and older than in S8 |
| 8, 9, K1 | Yes | One drawing. Simpler and rounder than the sheet |
| 10 | Yes, by markers | A harder, sharper drawing, with a two-bead drop instead of a stud |
| K2a | Cannot be judged by face | Seen from behind. Plait and sleeved blue blouse agree; the edging is gold, not white |
| 12 | She is not in it | |
| 13 | Yes | The nearest to the sheet |
| 14 | **No** | No bindi, short plait, bare back, sleeveless red blouse and red armband, lighter skin |

## 3. The run as one performance
| Join | Brightness step, full (masked) | Edge width, out and in | Tears |
|---|---|---|---|
| 32510/32511, shot 5 to 6 | +9.1 (+14.9) | 4.0, 2.5 | dry to dry |
| 32598/32599, shot 6 to S7 | **-40.1 (-40.9)** | 2.6, 2.5 | dry to one short track |
| 32665/32666, S7 to S8 | -10.7 (-10.7) | 2.5, 2.3 | one track to full pools and one drop |
| 32762/32763, S8 to S9 | -5.7 (-2.1) | 2.4, 2.3 | matched |
| 32827/32828, S9 to S10 | -7.1 (-6.4) | 2.5, 2.5 | four blue streams to two thin pale threads |
| 32917/32918, S10 to K1 | +1.2 (-0.9) | 2.6, 2.3 | two pale threads to four blue streams |
| 32994/32995, K1 to K2a | -0.2 (-0.4) | 2.4, 2.1 | face not seen |
| 33057/33058, K2a to shot 12 | +17.4 (+8.6) | 2.3, 2.3 | not applicable |
| 33102/33103, shot 12 to S13 | -19.7 (-11.5) | 2.4, 2.4 | one thin thread |
| 33160/33161, S13 to shot 14 | **+31.7 (+27.3)** | 2.4, 2.5 | wet to dry |

- **Cuts.** All ten are hard cuts. No flash frame, no black frame and no frame of a wrong shot was found.
- **Held frames.** No frame exactly repeats, and no shot stands still for as much as half a second by measure. By eye, **S7 (2.8 s), S8 (4.0 s) and S10 (3.8 s) risk reading as held drawings**: the face does not act, and only the frame drifts or a tear grows. A person must judge this at real speed.
- **What works.** From S8 to K1 the anger holds and the light is even. S8 to S9 is a true match. K2a gives a real change of angle, and S13 falls well from rage into hurt.
- **What breaks it.** The tears change drawing twice, S9 to S10 and S10 to K1. The place changes from daylight, to a candle and plank bed, to a carved bed, to a plank bed, to a lantern doorway, to a room with candles and portraits, and to sunlit shutters.

## 4. Picture against words
Times come from the subtitle track and, for the burned lines, from the scene's timing file. They have not been checked by ear.

| Film frames | Words | Picture | Agrees? |
|---|---|---|---|
| to 32509 | ফুলিয়া ফুলিয়া কাঁদিতেছে। | Shot 5: a lifted, dry, open-eyed face | **Contradicts** |
| 32510-32595 | আমাকে হঠাৎ ঘরে প্রবেশ করিয়া হাসিতে দেখিয়া সে | Shot 6: another girl, startled and quite dry. The startle fits; the dry face does not | **Contradicts** |
| 32602-32655 | তৎক্ষণাৎ তক্তা ছাড়িয়া দাঁড়াইল— | S7: she sits on the bed throughout | **Contradicts**: the words say she stood at once |
| 32675-32759 | এবং অশ্রুরুদ্ধ কণ্ঠে রোষের গর্জ্জন আনিয়া | S8: wet, furious, mouth shut | Mostly |
| 32766-32825 | আমার মুখের উপর সজল বিপুল কৃষ্ণচক্ষের | S9: streaming eyes; the young man stands **behind** her | Eyes yes; direction no, since she glares away from him |
| 32829-32907 | সুতীক্ষ্ণ বিদ্যুৎ বর্ষণ করিয়া কহিল— | S10: the glare | Yes, the best match in the span |
| 32922-32991 | “আমার দাদামশায় তোমাদের কি করেছেন— | K1: angry and wet, eyes up and away, lips shut | Mostly |
| 32997-33052 | কেন তোমরা তাঁকে ঠকাতে এসেচ— | K2a: over her shoulder to him; she faces the bed | Partly |
| 33063-33096 | কেন এসেচ তোমরা”— | Shot 12: the young man from behind, face turned away with a slight smile | **Weak**: he does not look struck by it |
| 33108-33148 | অবশেষে আর কোন কথা জুটিল না— | S13: silent, one tear | Yes |
| 33168 on | বাক্‌রুদ্ধ হইয়া মুখে কাপড় দিয়া কঁদিয়া উঠিল। | Shot 14: hands down, face bare and dry, no cloth at her face | **Contradicts** |

No bow and no picture of the old man falls inside this span, so neither was tested here.

## 5. Sound, meters only
| Measure | Value |
|---|---|
| Integrated loudness, range | -15.3 LUFS, 7.5 LU (31.7 s, so not a programme figure) |
| Peak | -2.9 dBFS; true peak -2.9 dBFS; no clipping |
| Silence | None below -45 dB for 0.25 s or more |
| Pauses below -32 dB for 0.5 s or more | 0.0-1.2 s, 3.95-4.55, 6.45-7.35, 8.95-9.45, 10.8-11.35, 17.35-17.9, 20.6-21.15 and 27.35-27.95. The quietest 50 ms is -46 dB, so a bed continues |
| Cuts | No click-like jump. Largest sample step within 20 ms of any cut is 0.0085 of full scale; speech elsewhere reaches 0.31 |
| Channels | Correlation 0.99, close to mono |

## 6. Findings
| Id | Severity | Film frames | Finding | Owner of the fix |
|---|---|---|---|---|
| J4G-1 | **high** | 32500-32598 | Shots 5 and 6 show another girl, dry-eyed, in daylight, on "sobbing" and just after it. The cut to S7 changes hair, dress, bindi, tears, room and time of day at once. E-02 has moved here from 32763 | Clip maker (S5-v1 and S6-v2 of batch g4 are proposed; they were not reviewed here), then timeline owner |
| J4G-2 | **high** | 33161-33260 | Shot 14 is another girl again, and she does not cover her face or weep. The scene's last emotional beat is therefore missing. **New:** a grey electric cable with a switch or plug hangs on the shutters beside her, about x 1230-1270, y 0-710 at 33208. It is out of period | Clip maker. Records say a true cure needs a new picture, which is the owner's decision |
| J4G-3 | **high** | 32599-33057, 33103-33160 | The repairs carry no logo or flag; the originals do, on a pale smoky patch. The mark goes off at 32599, on at 33058, off at 33103 and on at 33161 | Timeline owner: one logo layer over everything, taken from clean originals |
| J4G-4 | **high** for any burned copy | 32602-33148 | The track's text is correct, but ffmpeg's `subtitles` filter breaks it here: conjuncts fall apart (গর্জ্জন, কৃষ্ণচক্ষের) and vowel signs land on the wrong letter (কেন becomes কনে). The same words shape correctly through the `ass` filter with `shaping=complex`. Without the track switched on, seven lines have no caption at all | Timeline owner: one burned style for all shots, with complex shaping and the film's own caption font |
| J4G-5 | medium | 32599, 33161 | Brightness jumps of -40 and +32. The old pictures cause both | Goes with J4G-1 and J4G-2. Do not lift the repairs |
| J4G-6 | medium | 32510 | The caption for shot 6 comes on one frame before the cut, over shot 5. The clip records also put this cut one frame early | Timeline owner: start the caption at 32511. If S5-v1 and S6-v2 are laid, lay both, since they are one continuous shot |
| J4G-7 | medium | 32599-32665 | She sits through "she stood up at once" | Clip maker: a tighter frame that does not show the seat (S7-v4 is proposed), or a new picture |
| J4G-8 | medium | 32763-33102 | The young man has three looks in 14 seconds: cream kurta, shawl and moustache in S9; olive kurta with a pocket, dark trousers and no moustache in K2a; a tan collared shirt and a high quiff in shot 12. Shot 12 also has a slight smile on an accusation | Clip maker: match K2a to S9 first (K2a-v6 is proposed), then shot 12 |
| J4G-9 | medium | 32827-32918 | Tears change from four blue streams to two beaded threads and back. S10's threads show a dashed highlight | Clip maker (S10-v7 is proposed) |
| J4G-10 | medium | 32763-32994 | Eyelines: he is behind her in S9, she looks up and away in K1, and she faces the bed in K2a. The accusation has no target | Clip maker: pupils in S8, S9 and K1 together |
| J4G-11 | low | 33103-33160 | S13's cheeks carry hard red discs, and its room is another one again | Clip maker |

**The subtitle track by eye.** One line per cue, no cue crosses a cut, and none covers a face. Rendered at the default size, it is slightly smaller than the burned captions and sits about 25 pixels lower. The burned line in shot 14 reads "কঁদিয়া", which is what the followed source text has; a native reader should say whether it is meant.

## 7. What to fix first
**Timeline owner**
1. Put one logo layer with the flag over the whole span (J4G-3).
2. Use one burned caption style on every shot, shaped correctly, and move the caption at 32510 to 32511 (J4G-4, J4G-6).
3. Keep S7 to K2a and S13 exactly as laid. Do not regrade them.
4. After an independent retest of batch g4, lay S5-v1 and S6-v2 together, with S7-v4, S10-v7 and K2a-v6 if they pass. Then send this span again.

**Clip maker**
1. Shots 5 and 6 (J4G-1).
2. Shot 14: at least remove the cable and the bare-backed girl. The covered, weeping face is what the words need (J4G-2).
3. S7 so that she no longer plainly sits (J4G-7).
4. The young man in K2a and shot 12 (J4G-8).
5. S10's tears, then the eyelines (J4G-9, J4G-10), then S13 (J4G-11).

The span can go to a person once timeline items 1, 2 and 4 are done, provided shot 14 is either replaced or plainly marked to the viewer as an open fault.

## UNTESTED, owed to a person
- Watching at real speed: pace, the held drawings, K1's blink, K2a's push.
- All sound by ear: voice, bed, sobbing, mix.
- Bengali speech, and word or lip timing against the picture.
- A native reader's check of the subtitles and burned captions.
- Batch g4, which is not in this cut.
- Everything before 32500 and after 33260.
