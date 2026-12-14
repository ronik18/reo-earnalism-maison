# Thakurda film 1: independent review of the 28 shot plans after the voice rebuild (14 Dec 2026)

Reviewer: independent plan reviewer. This was a read-only review. I ran no `--approve`, no job and no paid call, made no git write, and changed no input. The only project file I wrote is this one. plan-shots (lint only) was run on all 28 scenes. Its rewrite of the derived `.json`/`.av.md` left the git tree unchanged.

## Method

- **Old plan:** the `98b0a6f` input, laid on the timing it was approved on (its own embedded `timing`, or `4b9a220` `<scene>.timing.json`).
- **New plan:** the input on disk, laid on what plan-shots actually uses (embedded `timing` if present, else the rebuilt `<scene>.timing.json`).
- Both went through `eav.shotplan.plan`, and the words under every shot were compared.
- **Cuts:** `ffmpeg silencedetect` at -30 dB and -38 dB (d = 0.03-0.05 s) on `film/film-01/voice/<scene>.wav`. Every shot boundary of every plan was tested for whether it lies inside measured silence. For the doubtful spots I also read a 20 ms RMS envelope.
- **Proposals:** each proposal was simulated in memory (split rows with `scenevoice._split_by_position`, the planner, and `shotplan.check`). Each one passes R1-R3 (and R12 at the scene's allowed Wan count).
- The scratch scripts are outside the repository.

## The finding that matters most: 7 scenes are planned on the OLD voice

Only 17 scene voices changed. Their `voice_sha256` and timing differ from `4b9a220`. The other 11 (f01s002, 003, 004, 006, 014, 019, 020, 021, 022, 026, 028) have byte-identical timing and the same voice. Their words under every shot are unchanged.

Of the 8 changed scenes that were not re-mapped, **seven (f01s001, 005, 013, 018, 023, 024, 027) still carry an embedded `timing` array from an earlier `grant_breath.py` run**. It holds the old take's rows, and the old `length_s` with them. plan-shots uses the embedded rows whenever they exist (`cli.py` I6), so these seven lint clean, but only against narration that no longer exists. On the rebuilt wavs their cuts fall inside words:

| Scene | Cuts not in any -30 dB silence on the new wav | Embedded vs real length |
|---|---|---|
| f01s001 | shots 10, 11, 12, 13, 15 (41.59, 46.02, 47.44, 54.34, 61.20) | 62.904 vs 61.19 s |
| f01s005 | shots 19, 20 (80.76, 83.35) | 90.894 vs 89.815 s |
| f01s013 | shots 8, 10, 11, 12 (31.46, 37.59, 41.88, 43.84) | 45.541 vs 46.021 s |
| f01s018 | shots 12-17 (41.93 … 61.58) | 66.182 vs 65.561 s |
| f01s023 | shot 11 (39.37) | 52.444 vs 53.724 s |
| f01s024 | shots 3, 6, 8, 9, 10, 11 | 46.572 vs 48.13 s |
| f01s027 | shots 10, 15, 18 (35.95, 58.57, 69.86) | 71.564 vs 73.941 s |

So "the other 19 are unchanged and pass" is true for 12 of them (the 11 above plus f01s008), but not for these 7. Each one needs:
1. its embedded `timing` and `length_s` deleted;
2. the breath grant redone on the rebuilt `<scene>.timing.json`;
3. `beats` and `cut_at` re-mapped.

Step 1 must come first: `grant_breath.py` splits `d.get("timing") or t["timing"]`, so run on the current input it would split the stale rows again. The same trap applies to the nine re-mapped scenes after any future voice rebuild. The agent's report says so for its six granted scenes, and it is true for these seven as well.

Every other scene (21) has every shot boundary inside measured -30 dB silence on the new wav. Boundaries seen at -30 dB only (not at -38 dB): f01s002 shots 4, 8, 10; f01s015 shot 9; f01s017 shot 7. All of these are acceptable.

Lint (plan-shots, all 28): no STOP line. The only hard line is f01s017's `R12: 2 wan shots (shots 5, 8)`, the owner's 4 Dec override, applied with `--allow-wan-over 2` at approval. This lint passes only because of the stale embedded rows in the seven scenes above.

---

## Per-scene verdicts

### f01s001: change-needed (stale embedded timing; the biggest re-map)
The plan runs on the old take (17 rows, last word 60.90 s; the new take's last word is 59.19 s, `length_s` 61.19). Six hosted (MiniMax H3, paid, $0 adopted) shots are bound to it. Seven of the old shot boundaries fall inside new timing rows. Here are the candidate pauses on the new wav at -30 dB, given as boundary, the row's character-rate estimate, then the candidates:
- shot 2 «নয়নজোড়ের | জমিদারের», est 3.43: 3.059-3.203 (0.144; -38 dB 3.082-3.201)
- shot 5 «অনেককে | খানা», est 17.10: 17.087-17.163 (0.076; -38 dB yes)
- shot 6 «তখনও | সাধারণের», est 22.71: 22.534-22.726 (0.192; -38 dB yes)
- shot 7 «করিতে | বিস্তর», est 26.46: 26.240-26.327 (0.087) or 26.657-26.755 (0.098)
- shot 11 «দিতেন | এবং», est 44.63: no pause within 1 s. The nearest is 43.530-43.614, 1.05 s off.
- shot 13 «জ্বালাইয়া | সূর্য্যকিরণের», est 52.30: 52.601-52.659 (0.058), or the real breath 51.482-51.875 (0.39 s), 0.6 s early.
- shot 14 «হইতে | বর্ষণ», est 57.24: 57.549-57.616 (0.067)

Shots 11 and 13 have no pause near their old word boundary. The re-map has to move those cuts to the take's own pauses and re-check the hosted clip lengths (they are fixed: hosted shots cannot be re-timed for free). **Change:** delete the embedded `timing` and `length_s`; re-grant breath_min (≤ 0.06 s if 52.601-52.659 is used); re-map beats and cut_at by listening at the shots 11 and 13 boundaries; re-check the peak (51.26 s is now 83.8 % of 61.19, still inside the window).

### f01s002: approve
The voice and timing are identical to the approved take. Every cut is in silence (shots 4, 8 and 10 only at -30 dB). The peak, shot 11 at 38.9 s (74.2 %), is unchanged.

### f01s003: approve
Unchanged voice. All cuts are in silence. Peak shot 14 at 52.6 s (75.5 %).

### f01s004: approve
Unchanged voice. All cuts are in silence. Peak shot 13 at 51.63 s (80.6 %).

### f01s005: change-needed (stale embedded timing)
**Change:**
- Delete the embedded `timing` and `length_s`, then grant `breath_min 0.08` on the pauses `28.019-28.171` (-38 dB 0.146 s, «আমি | ব্যতীত») and `52.214-52.365` (-38 dB 0.085 s).
- The second split's text needs a word fix to «…আছে সকলেরই | কুশলসংবাদ জিজ্ঞাসা…». The character-rate split puts it one word later. A listen should confirm which side of the pause «কুশলসংবাদ» falls. If it falls before the pause, it moves from shot 13 to shot 12.
- New beats, shots 1-20 then tail: `[[0,2],[3,5],[6,7],[8,9],[10,10],[11,11],[12,12],[13,13],[14,17],[18,18],[19,19],[20,20],[21,21],[22,23],[24,24],[25,27],[28,28],[29,31],[32,32],[33,34],"tail"]`, no cut_at.
- The words under every shot are then those of the approved plan. Wan shot 11 runs 7.27 s on 2 clips (as before). Peak 66.53 s = 74.1 %. Hard rules pass.

### f01s006: approve
Unchanged voice. Peak shot 9 at 34.35 s (82.2 %).

### f01s007: approve-with-note
The one word shift is an improvement. «করিয়াছিলেন।» now finishes shot 8's sentence (Kailas beside the shut chest) instead of opening the open-chest shot 9. Shots 9 and 10 keep their old words exactly.

The 0.10 s grant cut at 41.433-41.537 is confirmed. It is silent at -30 dB, -38 dB measures nothing there, and the cut sits between «হইত | এবং» on a vowel-to-vowel boundary.

Peak shot 9 at 40.0 s (83.7 %, 4.4 s shot) is still the treasures coming out. Note: the fidelity sentence "falls at 40.0 s (84%)" can stay.

### f01s008: approve
Not re-mapped and not needed. The rebuilt take changes only the last sentence's length (shot 8 is now 4.55 s; the words are identical). Every cut is in silence. Peak shot 7 (Wan) at 33.2 s (79.2 %).

### f01s009: approve-with-note
The vocative «ঠাকুর্দ্দামশায়» moves to the end of shot 11 (the wide shot of the neighbours refusing as one). The moustached neighbour's apologetic close-up then starts on «কাজ নেই…», his own line. That reads better than before. The cut is in the take's 0.51 s pause.

Peak shot 10 (Ganesh's silent acceptance, Wan) at 38.5 s (76 %). Shot 13 «আমাদের এই ভাল।» is now 1.19 s, short but a cut-away to the humble hookah.

### f01s010: approve-with-note (the 2-clip version; see the judgement call below)
Every cut is in measured silence.
- (a) 55.419-55.568 «অথচ | কলিকাতায়»: 0.149 s at -30 dB and 0.098 s at -38 dB. A real breath.
- (b) 70.467-70.542 «দেখিতে | পাইল»: 0.075 s, -30 dB only. This is the closure of the word-initial «প». It is between words, not inside one, so the cut is legal. It is only a picture cut, and the audio is continuous.

Word changes:
- Shot 5 (the hazy sky with one small cloud) loses «একটু বৃষ্টি পড়ুক,» to shot 6. Kailas babu fanning himself now carries «let a little rain fall, let it cool, or in this heat a heavy meal is nothing». The fan answers "this heat", so the loss is acceptable.
- Shot 10 (the cramped room) now has the whole «…ভাল দেখাইতেছে না এবং কষ্টও হইতেছে». This is better than the old cut inside «দেখাইতেছে | না».

Peak 71.9 s (83.1 %) sits in the 71.41-72.35 s silence before «অবশেষে» on Kailas's face, which is the old dramatic position relative to the words. Note: the agent's stale "inside the real music silence" wording needs the narration-pause wording.

### f01s011: approve-with-note
Three boundaries moved, and every one now sits at the take's own pauses:
- Shot 9 / 10: «তাঁহার সহায়তা» moves onto the counsel shot. That is better: the counsel picture now carries "his help and counsel".
- Shot 11 / 12: the boast shot (Kailas, arm swept wide) now carries only «কিন্তু নয়নজোড়ের গৌরব» (2.05 s, was 5.9 s). The open chest of display pieces takes «প্রকাশ সম্বন্ধে তাঁহার কিছুমাত্র কাণ্ডজ্ঞান ছিল না!». The take pauses 1.13 s after «গৌরব» and not after «তাঁহার», so this is forced. The chest still reads as the "display". This is the one notable shortening.
- Shot 13 / 14: «কোন» moves to shot 13.

The 0.11 s grant cut at 56.909-57.076 is confirmed (-38 dB 0.114 s). Peak Wan shot 16 at 70.0 s (81.4 %).

### f01s012: approve-with-note
Both shifts («দেখিলেই» to shot 7, «করিতেছে» to shot 9) move the cut onto the clause edge where the take pauses. Each picture still holds its clause (the poised boulder with "seeing it about to fall"; the pebbles with "about to fall every moment").

Shot 9 runs 5.93 s, so the R1 margin is small. Peak shot 15 at 58.6 s (83.4 %), on the narrowed-eye face.

### f01s013: change-needed (stale embedded timing)
In the new take the owner-granted cut "হইয়াও | আমার স্বভাবের" is no longer at 31.344-31.570. The new row 27.606-35.071 has dips at:
- 30.982-31.092: most likely the geminate closure inside «কর্ত্তা»;
- 31.605-31.949: three pieces with breath noise between -38 and -30 dB, ending 31.827-31.949 (0.122 s; -38 dB 31.833-31.947). This is the breath before the vowel-initial «আমার».

**Change:**
- Delete the embedded `timing` and `length_s`. Grant `breath_min 0.11` on `31.827-31.949`.
- Fix the split text so «আমার» opens the right row. The character-rate split leaves it on the left.
- Beats: `[[0,1],[2,4],[5,6],[7,8],[9,11],[12,13],[14,14],[15,15],[16,16],[17,19],[20,20],"tail"]`, no cut_at.
- The words under every shot are then exactly the approved plan's (keys 4.28 s, narrator-in-chair 3.18 s). Peak 38.2 s = 83.0 %. It now falls in the measured 38.146-38.379 pause between «নিজ | মুখে», exactly the "at 'nij mukhe'" of the note. Hard rules pass.

### f01s014: approve
Unchanged voice. Peak Wan shot 9 at 37.5 s (79.4 %).

### f01s015: approve-with-note
All three 0.10 s grant cuts are confirmed in silence:
- (a) 32.698-32.801 is inside a 32.49-32.80 pause.
- (b) 37.639-37.876 is at -30 dB only, and the planner cut at 37.757 is inside it.
- (c) 41.534-41.713 (-38 dB 41.619-41.706).

Word changes:
- «দিন্» moving to the bare shrine (shot 9) is right: "grant or not grant" is under the unanswered shrine.
- Unflagged by the agent: «মনে সেইরূপ অত্যুচ্চ» moves from shot 11 (the narrator at a low angle against the sky) to shot 12 (his enormous shadow climbing the wall). The shadow now carries "in my mind such a lofty godlike feeling was born", which fits the inflated self better. Shot 11 is 2.1 s.

Peak shot 8 at 36.8 s (71.6 %), on the onset of «দেবতা».

### f01s016: change-needed (one split, beats only)
Shots 1-9 are fine. The 0.11 s grant at 20.070-20.252 «অথবা | স্বয়ং» is confirmed (-38 dB 0.114 s). The peak move to 39.45 s in the 39.353-39.534 pause «কাহারও | নিকটে» is right (79.6 %).

The problem is shot 10 / 11. In the new take the whole of «চিরকুমারী হইয়া থাকে তথাপি সে কুলপ্রথা তিনি ভঙ্গ» is one row (42.361-45.916). So Kusum's face (shot 10) now carries "still that family custom **he** [would not] break", which is Kailas babu's refusal. Kailas at his door (shot 11) is left with only «করিতে পারিবেন না।» (1.86 s). The person named is not the person shown.

The row has a measured pause at 44.373-44.551 (0.178 s at -30 dB, ≥ 0.15). By syllable rate and the «প» closure at 44.16-44.23 inside «তথাপি», that pause falls after «তথাপি সে», and the character-rate split agrees. «থাকে | তথাপি» runs on with no pause.

**Change:**
- Add the pause `44.373-44.551` to the embedded rows (grant_breath with `breath_min 0.11`, which is unchanged; it splits the current embedded rows, which are current for this scene).
- Shot 10 beats `[17,18]`, shot 11 `[19,20]`. Shots 1-9 unchanged, tail unchanged.
- Result: Kusum 41.63-44.46 (2.84 s) «কন্যা যদি চিরকুমারী হইয়া থাকে তথাপি সে»; Kailas 44.46-47.87 (3.41 s) «কুলপ্রথা তিনি ভঙ্গ করিতে পারিবেন না।». Hard rules pass, peak unchanged.

This also makes the stale note true again ("a 2.7 s shot" → 2.8 s). Only the numbers in the note need updating.

### f01s017: approve-with-note (approve with `--allow-wan-over 2` and the owner's 4 Dec reason)
Every shift but one is an improvement:
- «কেবল ভাল ছেলে» moves to the good-son shot;
- «থাকে,» completes the lightning simile on the lightning shot.

The 0.13 s grant cut at 23.42 is in -30 dB silence (23.338-23.508). It sits inside the one pause 23.34-23.67, and -38 dB measures 23.536-23.671 there. Picture-wise a cut at about 23.6 would be safer, but `cut_at` cannot go past 23.508 without widening the granted pause. This is acceptable as it stands.

Peak Wan shot 8 at 28.0 s (76 %). The Wan clip counts are unchanged (5.86 s and 11.49 s on the adopted chains). The judgement call on shot 6 / 7 is below.

### f01s018: change-needed (stale embedded timing)
**Change:**
- Delete the embedded `timing` and `length_s`. Grant `breath_min 0.07` (the smallest -38 dB length) on:
  - `6.898-7.013` «মিথ্যা | কথার» (-38 dB 0.098 s)
  - `36.292-36.546` «সহিত | জিজ্ঞাসা» (-38 dB 0.149 s)
  - `46.644-46.786` «শীঘ্র | একদিন» (-38 dB 0.073 s)
- No text fix is needed; every character-rate estimate is within 0.3 s.
- Beats: `[[0,0],[1,1],[2,2],[3,4],[5,6],[7,9],[10,10],[11,12],[13,13],[14,14],[15,16],[17,17],[18,18],[19,19],[20,20],[21,21],[22,23],"tail"]`, no cut_at.
- The words are the approved plan's. Wan shot 15 is 6.13 s on 2 clips. Peak 54.8 s = 83.6 %. Hard rules pass.

### f01s019: approve
Unchanged voice. Peak shot 15 at 60.3 s (84.6 %; near the top of the window, as approved).

### f01s020: approve
Unchanged voice. Peak Wan shot 12 at 50.0 s (77.7 %).

### f01s021: approve
Unchanged voice (shot 3's replacement stills, 14 Dec, were already in this input). Peak shot 10 at 41.8 s (83.1 %).

### f01s022: approve
Unchanged voice. Peak Wan shot 11 at 45.4 s (74.5 %).

### f01s023: change-needed (stale embedded timing, and the peak falls below the floor)
**Change:**
- Delete the embedded `timing` and `length_s`. Grant `breath_min 0.13` on `3.362-3.534` «না পারিয়া | ছুটিয়া» (-38 dB 0.132 s; the character-rate split agrees).
- Beats: `[[0,0],[1,1],[2,2],[3,4],[5,6],[7,7],[8,8],[9,9],[10,10],[11,13],[14,14],[15,15],[16,16],[17,18],"tail"]`, no cut_at.
- The scene is now 53.724 s, so peak 37.4 s is 69.6 % (R3 fails). Set **peak.at 38.3**. That is 71.3 %, the old margin, inside Wan shot 10 (32.42-39.57) and on Kusum's outburst «আমার দাদামশায় তোমাদের কি…».
- Hard rules pass.

### f01s024: change-needed (stale embedded timing)
**Change:**
- Delete the embedded `timing` and `length_s`. Grant `breath_min 0.08` on `9.012-9.102`, read as the closure of the word-initial «ত» of «তাহা» («এতক্ষণ | তাহা»; -38 dB 9.017-9.101).
- Beats: `[[0,0],[1,2],[3,5],[6,6],[7,8],[9,10],[11,12],[13,13],[14,14],[15,15],"tail"]`, with shot 3 `cut_at 9.02`. Shot 2 then runs 5.995 s, inside R1 with 5 ms to spare.
- The old boundary «ঘর | হইতে» has no pause in the new take; the dip at 31.18 is inside «নিঃশব্দে». So shot 6 / 7 cuts at the 0.344 s row pause «ন্যায় | ঘর». The slinking dog then carries "like a kicked dog", and the narrator slipping out of the doorway carries "out of the room silently I went". That is a better fit than before.
- Peak 38.9 s = 80.8 %. Hard rules pass.

Caveat: if a listen puts «এতক্ষণ» after the 9.012 dip, the only other cut is 9.413-9.465, and that makes shot 2 6.4 s (R1). Root would then need to move «এতক্ষণ» or split shot 2.

### f01s025: change-needed (one split, beats and cut_at)
The cuts at 7.54 and 13.48 are confirmed in measured silence. The judgement call is below.

The take does pause, 0.29 s, at -30 dB 16.877-17.171 (-38 dB 17.048-17.170; digital silence at 17.06-17.14). That pause comes after «…পছন্দ করি নাই বলিয়া», before «ও পড়িয়া আছে,». The envelope shows «ও» as one 0.18 s voiced vowel at 17.16-17.32, then the «প» closure at 17.38-17.44.

**Change:**
- Embed the rebuilt rows with the split `16.877-17.171` (grant_breath at the standard 0.15 s; the gap is 0.294 s). The character-rate split gives «বলিয়া | ও» correctly.
- Beats: `[[0,0],[1,1],[2,3],[4,4],[5,7],[8,9],[10,10],[11,11],[12,12],[13,13],[14,15],[16,16],"tail"]`, cut_at `{3: 7.54, 4: 13.48, 5: 17.14}`.
- Result: the narrator walking away carries «দেখিতাম— ভাবিতাম, আমি পছন্দ করি নাই বলিয়া» (3.66 s), and the empty clay dish appears on «ও পড়িয়া আছে, দৈবাৎ যাহার পছন্দ হইবে ও তাহারই হইবে।» (5.985 s, R1 with 15 ms to spare). This is exactly the fidelity note's intent.
- Peak unchanged (40.0 s, 70.1 %). Hard rules pass.

### f01s026: approve
Unchanged voice. Peak shot 10 at 43.0 s (77.3 %).

### f01s027: change-needed (stale embedded timing)
**Change:**
- Delete the embedded `timing` and `length_s`. Keep `breath_min 0.05` (owner-granted). Split at:
  - `35.744-35.866` «কোন | প্রকার»
  - `46.319-46.494` «আসাতেই | সহসা»
  - `64.067-64.224` «কথাটাকে | আদ্যোপান্ত»
- All three are seen at -38 dB, and the character-rate estimates are within 0.07 s.
- Beats: `[[0,0],[1,1],[2,3],[4,4],[5,5],[6,7],[8,8],[9,9],[10,10],[11,11],[12,12],[13,13],[14,14],[15,16],[17,18],[19,19],[20,21],"tail"]`, no cut_at.
- The words are the approved plan's. Wan shot 14 grows to 9.41 s. That is still 2 clips (the limit is about 9.96 s), but check that the adopted chain `f01s027-14-t4-c1` still covers it at assembly. Peak 55.1 s = 74.5 %. Hard rules pass.

### f01s028: approve
Unchanged voice. Peak shot 12 at 53.0 s (76.1 %).

---

## The four judgement calls

**f01s010: keep the 2-clip version.**
- Wan shot 13 already has an adopted, QC'd 2-clip chain (`f01s010-13-t5` + `-c1`, about 10 s, `clip-picks.json`), and it covers the new 9.26 s shot. The 3-clip version needs a new paid continuation plus identity and motion QC, all to move about 1.4 s of words.
- The 2-clip version reads correctly:
  - «অথচ» ("and yet", 0.96 s) is the hinge word ending the sympathising neighbour's shot.
  - The neighbours' head-shake action still answers "nobody doubted… no one in the neighbourhood could find".
  - «পাইল না—» lands on Kailas babu's face as the verdict sinks in. Then come the 0.94 s silence (the peak) and his line.
- The cost is a cut on a 75 ms stop closure (-30 dB only) and a few shots with small R1 margins. That is acceptable, because a picture cut never cuts the audio.

**f01s017: yes, it still reads.**
- Kailas babu, small and gentle at his door, is now on screen under "merely tormenting the old man". The audience sees whom the narrator refuses to torment, which is a stronger pairing than before.
- The restrained half-smile lands on «দ্বারা সম্ভব হইত না—» ("was not possible"), the negation the description is written for.
- The half-smile shot is short (1.94 s) but sufficient for a face beat. The split «আমার | দ্বারা» is the only real pause (the old cut «শুদ্ধমাত্র | নিপীড়ন» would cut on stop closures inside words). Approve with the R12 override.

**f01s025: the current version would be acceptable as a fallback, but it is not the best available, so change it.**
- The 0.33 s lag alone is tolerable. The real loss is that the dish, designed for "left lying", ends up under "whoever happens to like her, she will be theirs".
- The take has a real 0.29 s pause after «বলিয়া». With `cut_at 17.14` the dish lands on «ও পড়িয়া আছে» and shot 5 stays within R1 at 5.985 s.
- The peak at 70.1 % is acceptable. It passes R3, the plan is re-mapped whenever the voice changes, and 40.0 s is still inside the lamp-between-two-skies shot. If root wants margin, `peak.at` can go to about 40.8 s, which keeps it inside shot 9 and on «দুই অনন্ত রহস্যরাজ্যের».

**f01s016: the stale notes are not a rule problem, but the agent found a symptom of a real word-picture problem.**
- R3 is unaffected. The peak is shot 9 (pride, 79.6 %), and Kusum's «চিরকুমারী» at 42.36 s is 85.5 %, outside the window either way.
- The real issue is that Kusum's close-up had grown to 4.4 s because it swallowed Kailas babu's «তথাপি সে কুলপ্রথা তিনি ভঙ্গ».
- With the split at 44.373-44.551 (above), Kusum's shot is 2.84 s again, so the note's "2.7 s, under the 4 s minimum" becomes correct apart from the number. Update the note's numbers to 2.8 s and 85.5 %.

## Summary

| Scene | Voice changed | Verdict | Smallest change |
|---|---|---|---|
| f01s001 | yes | change-needed | Delete the stale embedded timing; full re-map on the rebuilt timing (6 hosted shots; the shot 11 and shot 13 boundaries have no nearby pause) |
| f01s002 | no | approve | - |
| f01s003 | no | approve | - |
| f01s004 | no | approve | - |
| f01s005 | yes | change-needed | Delete the embedded timing; bm 0.08 on 28.019-28.171, 52.214-52.365 (text fix, listen); beats as above |
| f01s006 | no | approve | - |
| f01s007 | yes | approve-with-note | - |
| f01s008 | yes | approve | - (words identical) |
| f01s009 | yes | approve-with-note | - |
| f01s010 | yes | approve-with-note | - (2-clip version) |
| f01s011 | yes | approve-with-note | - |
| f01s012 | yes | approve-with-note | - |
| f01s013 | yes | change-needed | Delete the embedded timing; bm 0.11 on 31.827-31.949 (text fix: «আমার» right); beats as above |
| f01s014 | no | approve | - |
| f01s015 | yes | approve-with-note | - |
| f01s016 | yes | change-needed | Split 44.373-44.551; shot 10 [17,18], shot 11 [19,20] |
| f01s017 | yes | approve-with-note | - (approve with --allow-wan-over 2) |
| f01s018 | yes | change-needed | Delete the embedded timing; bm 0.07 on 6.898-7.013, 36.292-36.546, 46.644-46.786; beats as above |
| f01s019 | no | approve | - |
| f01s020 | no | approve | - |
| f01s021 | no | approve | - |
| f01s022 | no | approve | - |
| f01s023 | yes | change-needed | Delete the embedded timing; bm 0.13 on 3.362-3.534; beats as above; peak.at 38.3 |
| f01s024 | yes | change-needed | Delete the embedded timing; bm 0.08 on 9.012-9.102; beats as above; shot 3 cut_at 9.02 |
| f01s025 | yes | change-needed | Split 16.877-17.171; beats as above; cut_at {3: 7.54, 4: 13.48, 5: 17.14} |
| f01s026 | no | approve | - |
| f01s027 | yes | change-needed | Delete the embedded timing; bm 0.05 on 35.744-35.866, 46.319-46.494, 64.067-64.224; beats as above |
| f01s028 | no | approve | - |

Totals: 12 approve, 7 approve-with-note, 9 change-needed. Every proposed value was simulated read-only through the planner and `shotplan.check`, and each passes the hard rules. The boundaries marked "listen" rest on syllable and envelope reasoning, as the agent's did. Every breath grant, text fix and peak move is root's autonomous decision to log in `decisions.jsonl`.

---

## Addendum (14 Dec 2026): scoped review of the f01s001 full re-map

**Verdict: APPROVE.** One optional refinement is given at the end. It is not a condition of approval.

**What I read:**
- `film/film-01/shots/f01s001.input.json`, `.json` and `.av.md`;
- the newest f01s001 entry in `decisions.jsonl` (08:21:05Z);
- the hosted and Wan shot entries in `f01s001.json`.

**What I ran (read-only):**
- The approved plan (`98b0a6f`, on its own embedded rows) and the new plan, both laid out through `eav.shotplan.plan`, with the words under each shot compared.
- `silencedetect` at -30 dB and -38 dB (d = 0.03 s) on `voice/f01s001.wav`.
- One read-only planner test of the optional cut_at.

### 1. Cuts: every cut is at a real pause
- **Shots 1-7** keep their approved cuts and words exactly: 3.131, 8.008, 12.683, 17.593, 22.630, 26.706, 29.999. Units 1-4 are the same audio as before.
- **Shots 8 and 9:** 35.736 is inside 35.47-35.95, and 41.050 is inside 40.65-41.46. The words are unchanged.
- **Shot 10 / 11 at 45.630:** inside 45.330-45.928, seen at both thresholds. This is the sentence pause after «কথিত আছে,».
- **Shot 11 / 12 at 49.139:** inside the -30 dB silence 48.966-49.313 (0.347 s). At -38 dB that pause shows as two pieces, 48.995-49.067 and 49.175-49.310, with low-level breath noise between them, so this is a breath and not a stop closure. The 49.139 cut sits on that breath noise.
  - The split row's word position checks out by syllable rate. Rows 45.93-48.966 and 49.313-55.43 both run at about 0.20 s per syllable, which puts «করিবার | প্রতিজ্ঞা» at the pause.
- **Shot 12 / 13 at 55.512:** inside 55.426-55.598, seen at both thresholds.
- **Shot 13 / 14 at 57.908:** inside 57.793-58.023, seen at both thresholds.
- **Shot 14 / tail at 59.49:** 0.30 s after the last word (59.19).
- **«দিতেন | এবং»:** confirmed no legal cut. The only dip near the estimated boundary (about 44.28 s) is 44.241-44.284, 0.043 s at -30 dB. That is under the 0.05 s floor (`BREATH_FLOOR_S`), so it cannot be granted. The implementer's call stands.

### 2. Hosted clips still show the right content for their words
| Shot | Picture | Words now | Fit |
|---|---|---|---|
| 2 | silver albola on the divan | «জমিদারের এককালে বাবু বলিয়া বিশেষ বিখ্যাত ছিলেন।» | unchanged |
| 7 | worn steps, sandals at the door | «বিস্তর দুঃসাধ্য তপশ্চরণ করিতে হইত।» | unchanged |
| 10 | kitten bride with blank silver coins | «তাঁহারা লক্ষ টাকা দিয়া বিড়ালশাবকের বিবাহ দিতেন এবং কথিত আছে,» | the kitten wedding is fully under its words |
| 13 | silver zari falling like sunbeams | «রূপার জরি উপর হইতে বর্ষণ» | better than before: it now opens on "silver zari", not on "in imitation of sunbeams" |
| 14 | silver threads settling | «করাইয়াছিলেন।» | the rain of threads completing |
| 15 | guttering lamp, the tail | (no words) | unchanged |

**The kitten under «এবং কথিত আছে,»:** acceptable. The added words are a 1.2 s connective ("and it is said,") that names no person or object. They only open the next anecdote, so nothing on screen contradicts them. The take runs «দিতেন এবং» with no pause, so the only other legal cut, the sentence pause at 45.33-45.93, is what the implementer used.

Frame use stays inside every adopted clip, using the decision's figures: 2: 118/156, 7: 80/105, 10: 111/123, 13: 59/122, 14: 48/106, 15: 60/106. My recomputation agrees for 13 and 14: 2.40 s + 1.58 s, plus transition halves.

Keeping hosted 13 at the 55.43-55.60 row gap is right, rather than my in-row candidate 52.601. 52.601-52.659 is a 0.058 s dip seen at -30 dB only, and using it would overrun hosted 13's 122 frames.

### 3. Word-picture fit of the other changed shots
- **Shot 11** (the unlit courtyard; it plants the peak): it carried «এবং কথিত আছে,» and now carries «একবার কোন উৎসব উপলক্ষে রাত্রিকে দিন করিবার» (3.51 s). The dark courtyard under "once, at a festival, to make night into day" is a better fit.
- **Wan shot 12** (the lamps flaring row on row): «প্রতিজ্ঞা করিয়া অসংখ্য দীপ জ্বালাইয়া সূর্য্যকিরণের অনুকরণে তাঁহারা সাঁচ্চা» (6.37 s). Both actions fit: the lamps flare under «দীপ জ্বালাইয়া», and the mansion blazes like noon under «সূর্য্যকিরণের অনুকরণে».
  - **Peak:** 51.26 s (83.8 %) falls on «দীপ জ্বালাইয়া», just before the 51.48-51.88 breath. That is the flare, the scene's dramatic beat.
  - **Clips:** 2 clips, on adopted chain f01s001-12-t12-c1 (241 frames, 163 needed).
  - **Leftover word:** only «সাঁচ্চা» ("genuine") is left under the Wan shot, cut from «রূপার জরি». This is forced by the take's own pause at 55.43-55.60 and is harmless.
- No shot now shows a person or object its words do not support. The fidelity note's new numbers match the plan.

### Optional refinement (not required)
Shot 12 `cut_at 49.24`. This moves the 11 / 12 cut from the breath-noise bump into the -38 dB silence 49.175-49.310, within the granted pause 48.966-49.313.

I ran it read-only through the planner: shot 11 becomes 45.63-49.24, Wan 12 becomes 49.24-55.512 (6.27 s, still 2 clips, 0.611 CU), and no hard rule fails. This is cosmetic only, because the audio is continuous either way.
