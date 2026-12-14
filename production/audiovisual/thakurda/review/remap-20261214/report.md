# Thakurda film 1: shot plans re-mapped to the new narration timing (14 Dec 2026)

Status: **partial. 3 of 9 scenes re-mapped and planning cleanly (f01s009, f01s012, f01s025). 6 scenes are stopped (f01s007, f01s010, f01s011, f01s015, f01s016, f01s017).** Each stopped scene needs a change I was told not to make: a peak, a Wan clip count, a merge that renumbers shots and breaks their clip picks, or narration with a pause where the old cut was. Those scenes' `<scene>.input.json` files are left exactly as in HEAD, so they still STOP. I made no split, merge or reorder in any scene.

Method: for each scene the old plan was laid on the HEAD timing and the new plan on the rebuilt `<scene>.timing.json`, both through `eav.shotplan.plan` (the planner's beats: timing rows joined where an unpunctuated pause is under `BREATH_MIN_S`). Each shot's words were compared old against new. Only `beats` and `cut_at` were edited. No picture, camera, sound, motion, actions, plants, peak, still or clip reference changed. For the three finished scenes, a script confirmed that the only fields that differ from HEAD are `beats` and `cut_at`. I ran no `--approve`, no job, no paid call, no `film` and no git write. Decisions are for root to log. I did not log them.

Rule note: plan-shots prints the hard rules (R1, R2, R3, R12) as `R…:` lines, not as `STOP:` lines, and they make it end with "hard rules fail". I counted a scene as clean only when it showed no STOP line **and** no hard R line. Advisory lines (L?, P?, E…) were ignored as instructed.

## Finished scenes

### f01s009: clean (14 shots, 50.6 s, 1 Wan, 2 clips; was 2 clips)
| Shot | Motion | Old beats | New beats | cut_at old -> new | Time (new) | Words now under the shot |
|---|---|---|---|---|---|---|
| 1 | glide | 0 | 0 | - -> - | 0.00-3.86 | ঠাকুর্দ্দামশায় দুই এক টান টানিয়া বলিতেন, |
| 2 | glide | 1-2 | 1-2 | - -> - | 3.86-6.97 | বেশ ভাই, বেশ তামাক। |
| 3 | glide | 3 | 3 | - -> - | 6.97-12.77 | অমনি সেই উপলক্ষে ষাট পঁয়ষট্টি টাকা ভরির তামাকের গল্প পাড়িতেন; |
| 4 | glide | 4 | 4 | - -> - | 12.77-18.18 | এবং জিজ্ঞাসা করিতেন সে তামাক কাহারও আস্বাদ করিয়া দেখিবার ইচ্ছা আছে কি না? |
| 5 | glide | 5 | 5 | - -> - | 18.18-22.39 | সকলেই জানিত যে যদি কেহ ইচ্ছা প্রকাশ করে তবে |
| 6 | glide | 6 | 6 | - -> - | 22.39-25.65 | নিশ্চয় চাবির সন্ধান পাওয়া যাইবে |
| 7 | glide | 7 | 7 | - -> - | 25.65-28.91 | না অথবা অনেক অন্বেষণের পর প্রকাশ |
| 8 | glide | 8-9 | 8-9 | - -> - | 28.91-32.42 | পাইবে যে পুরাতন ভৃত্য গণেশ বেটা কোথায় |
| 9 | glide | 10-11 | 10-11 | - -> - | 32.42-35.86 | যে কি রাখে তাহার আর ঠিকানা নাই— |
| 10 | wan | 12 | 12 | - -> - | 35.86-40.87 | গণেশও বিনা প্রতিবাদে সমস্ত অপবাদ স্বীকার করিয়া লইবে। |
| 11 | glide | 13 | 13 | - -> - | 40.87-44.30 | এই জন্য সকলেই একবাক্যে বলিত, ঠাকুর্দ্দামশায় |
| 12 | glide | 14-15 | 14 | - -> - | 44.30-47.74 | কাজ নেই, সে তামাক আমাদের সহ্য হবে না, |
| 13 | glide | 16 | 15 | - -> - | 47.74-48.93 | আমাদের এই ভাল। |
| 14 | glide | tail | tail | - -> - | 48.93-50.63 | (tail, no words) |

Boundary calls:
- Shots 1-10: unchanged. Beats 0-12 of the new take carry the same words, and the cuts land at the same times.
- Shot 11 / 12: the new take has no pause between "বলিত," and "ঠাকুর্দ্দামশায়". The vocative now ends new beat 13, followed by a 0.51 s pause. So "ঠাকুর্দ্দামশায়" moves from shot 12 to the end of shot 11. The picture change lands in the take's own pause, before "কাজ নেই".
- Shot 12 / 13: old beats 14-15 are new beat 14, and old beat 16 is new beat 15. The words are identical. Peak 38.5 s is still inside the Wan shot 10 (76 %).

### f01s012: clean (18 shots, 70.3 s, 1 Wan, 2 clips; was 2)
| Shot | Motion | Old beats | New beats | cut_at old -> new | Time (new) | Words now under the shot |
|---|---|---|---|---|---|---|
| 1 | glide | 0 | 0 | - -> - | 0.00-2.69 | আমার এক এক সময় ইচ্ছা করিত, |
| 2 | glide | 1 | 1 | - -> - | 2.69-6.49 | বৃদ্ধ এই যে মিথ্যা দুর্গ অবলম্বন করিয়া বাস করিতেছে |
| 3 | glide | 2 | 2 | - -> - | 6.49-9.10 | এবং মনে করিতেছে ইহা চিরস্থায়ী, |
| 4 | glide | 3 | 3 | - -> - | 9.10-13.79 | এই দুর্গটি দুই তোপে সর্ব্বসমক্ষে উড়াইয়া দিই। |
| 5 | glide | 4 | 4 | - -> - | 13.79-18.26 | একটা পাখীকে সুবিধামত ডালের উপর বসিয়া থাকিতে দেখিলেই |
| 6 | glide | 5 | 5-6 | - -> - | 18.26-21.88 | শিকারীর ইচ্ছা করে তাহাকে গুলি বসাইয়া দিতে, |
| 7 | glide | 6 | 7 | - -> - | 21.88-25.90 | পাহাড়ের গায়ে একটা প্রস্তর পতনোম্মুখ থাকিতে দেখিলেই |
| 8 | glide | 7 | 8 | - -> - | 25.90-28.95 | বালকের ইচ্ছা করে এক লাথি মারিয়া |
| 9 | glide | 8-9 | 9-11 | - -> - | 28.95-34.87 | তাহাকে গড়াইয়া ফেলিতে— যে জিনিষটা প্রতি মুহূর্ত্তে পড়ি পড়ি করিতেছে |
| 10 | glide | 10 | 12 | - -> - | 34.87-37.73 | অথচ কোন একটা কিছুতে সংলগ্ন হইয়া আছে, |
| 11 | wan | 11 | 13-14 | - -> - | 37.73-44.91 | তাহাকে ফেলিয়া দিলেই তবে যেন তাহার সম্পূর্ণতা সাধন এবং দর্শকের মনের তৃপ্তিলাভ হয়। |
| 12 | glide | 12 | 15 | - -> - | 44.91-48.24 | কৈলাস বাবুর মিথ্যাগুলি এতই সরল, |
| 13 | glide | 13 | 16 | - -> - | 48.24-52.86 | তাহার ভিত্তি এতই দুর্ব্বল, তাহা ঠিক সত্য বন্দুকের লক্ষ্যের সাম্‌নে |
| 14 | glide | 14 | 17 | - -> - | 52.86-55.06 | এমনি বুক ফুলাইয়া নৃত্য করিত যে, |
| 15 | glide | 15 | 18 | - -> - | 55.06-60.17 | তাহাকে মুহূর্ত্তের মধ্যে বিনাশ করিবার জন্য একটি আবেগ উপস্থিত হইত— |
| 16 | glide | 16 | 19 | - -> - | 60.17-62.95 | কেবল নিতান্ত আলস্যবশতঃ এবং |
| 17 | glide | 17 | 20 | - -> - | 62.95-68.56 | সর্ব্বজনসম্মত প্রথার অনুসরণ করিয়া সে কার্য্যে হস্তক্ষেপ করিতাম না। |
| 18 | glide | tail | tail | - -> - | 68.56-70.26 | (tail, no words) |

Boundary calls:
- Shot 6 = new beats 5-6. The new take splits old beat 5 at "তাহাকে | গুলি". The words are unchanged.
- Shot 7 / 8: "দেখিলেই" moves from the head of shot 8 to the end of shot 7. The new take pauses after "দেখিলেই", not before it, and the word ends the conditional clause of shot 7's poised boulder.
- Shot 9 / 10: "করিতেছে" moves from the head of shot 10 to the end of shot 9. That puts the cut in the 0.53 s pause at the clause edge ("…পড়ি পড়ি করিতেছে | অথচ…"), where the old cut fell inside the verb phrase. Shot 9 runs 5.93 s (R1 limit 6.0). The other option, cutting at "প্রতি | মুহূর্ত্তে", would split "about to fall at every moment" off the pebbles picture that illustrated it.
- Shot 11 (Wan) = new beats 13-14. The words are identical to old beat 11. It runs 7.17 s (was 7.33), still 2 actions and 2 clips.
- Shots 12-17: one-for-one index shift, words unchanged. Peak 58.6 s is inside shot 15 (83.4 %).

### f01s025: clean (13 shots, 57.1 s, 1 Wan, 2 clips; was 2)
| Shot | Motion | Old beats | New beats | cut_at old -> new | Time (new) | Words now under the shot |
|---|---|---|---|---|---|---|
| 1 | glide | 0-2 | 0 | - -> - | 0.00-4.89 | তাহা ছাড়া আর একটি বিষয়ে আজ হঠাৎ দৃষ্টি খুলিয়া গেল। |
| 2 | glide | 3 | 1 | - -> - | 4.89-7.54 | এতদিন আমি কুসুমমণিকে, |
| 3 | glide | 4 | 2-3 | - -> 7.54 | 7.54-13.48 | কোন অবিবাহিত পাত্রের প্রসন্ন দৃষ্টিপাতের প্রতীক্ষায় সংরক্ষিত পণ্য-পদার্থের মত |
| 4 | glide | 5 | 4 | 13.69 -> 13.48 | 13.48-18.41 | দেখিতাম— ভাবিতাম, আমি পছন্দ করি নাই বলিয়া ও পড়িয়া আছে, |
| 5 | glide | 6-7 | 5-6 | - -> - | 18.41-23.12 | দৈবাৎ যাহার পছন্দ হইবে ও তাহারই হইবে। |
| 6 | glide | 8-9 | 7-8 | - -> - | 23.12-28.14 | আজ দেখিলাম এই গৃহকোণে, ঐ বালিকামূর্ত্তির অন্তরালে |
| 7 | glide | 10 | 9 | - -> - | 28.14-30.52 | একটি মানব হৃদয় আছে। |
| 8 | wan | 11 | 10 | - -> - | 30.52-37.67 | তাহার নিজের সুখ দুঃখ অনুরাগ বিরাগ লইয়া একটি অন্তঃকরণ একদিকে অজ্ঞেয় অতীত আর |
| 9 | glide | 12 | 11 | - -> - | 37.67-43.34 | একদিকে অভাবনীয় ভবিষ্যৎ নামক দুই অনন্ত রহস্যরাজ্যের দিকে পূর্ব্বে |
| 10 | glide | 13 | 12 | - -> - | 43.34-46.55 | পশ্চিমে প্রসারিত হইয়া রহিয়াছে। |
| 11 | glide | 14-15 | 13-14 | - -> - | 46.55-49.53 | যে মানুষের মধ্যে হৃদয় আছে সে কি কেবল |
| 12 | glide | 16 | 15 | - -> - | 49.53-55.37 | পণের টাকা এবং নাক চোখের পরিমাণ মাপিয়া পছন্দ করিয়া লইবার যোগ্য? |
| 13 | glide | tail | tail | - -> - | 55.37-57.07 | (tail, no words) |

Boundary calls:
- Shot 1 = new beat 0. The whole first sentence is now one timing row. The words are unchanged.
- Shot 3 / 4: "মত" moves from the head of shot 4 to the end of shot 3. The new take runs "…পণ্য-পদার্থের মত" without a pause and then pauses before "দেখিতাম". Shot 3's speech alone is 5.906 s, so neither default cut can keep it within R1. `cut_at` 7.54 for shot 3 sits in the measured pause 7.131-7.555, 15 ms before "কোন". `cut_at` 13.48 for shot 4 replaces 13.69, which now falls inside words. It sits in the measured pause 13.461-13.870, 19 ms after "মত". Shot 3 now runs 5.94 s. Both cuts are in measured silence, but the margins are small.
- Shot 4 / 5: "পড়িয়া আছে," moves from the head of shot 5 to the end of shot 4. In the new take it is in the same timing row as "…বলিয়া ও", with no pause inside, so no legal cut is left before it. **Caveat:** the fidelity note says shot 5's empty clay dish illustrates "left lying". That word now ends 0.33 s before the dish appears (the cut is at 18.41 s, in the pause right after "আছে,"). The dish then holds under "দৈবাৎ যাহার পছন্দ হইবে ও তাহারই হইবে।". Please review.
- Shots 6-12: index shift, words unchanged. Peak 40.0 s is inside shot 9 but now at **70.1 %** of the 57.074 s scene, just inside the 70 % floor (was 72 %). A slightly longer future timing would fail R3.
- The fidelity prose still cites the old 13.69 s cut and the old beat numbers. I left it as is, since only `beats`/`cut_at` were in scope.

## Stopped scenes (input left as HEAD; each still STOPs)

### f01s007: blocked by the fixed peak (R1 or R3)
The new take joins old beats 8-10 into one row ending at "…রক্ষা করিয়াছিলেন।" (new beat 9, 32.754-37.108). Old beats 11-13 are re-cut as new beat 10 "কোন একটা উপলক্ষ উপস্থিত হইলে এই" (37.108-39.952), new beat 11 "গুলি বাহির হইত এবং নয়নজোড়ের জগদ্বিখ্যাত বাবুদের" (40.197-44.247) and new beat 12 "গৌরব রক্ষা হইত।". After 32.57 s the only legal cuts are 37.108, about 40.07 and about 44.33. With peak {shot 9, at 40.0} fixed, every tiling fails a hard rule:
- shot 9 = beat 10, shot 10 = beats 11-12: **R3**, the peak shot is 3.0 s (minimum 4.0);
- shot 9 = beats 10-11, shot 10 = beat 12: **R1**, shot 9 holds 7.2 s as a glide;
- shot 8 = beats 9-10 with the peak shot from 40.0: **R1**, shot 8 runs 7.4-7.5 s.

Recommended mapping (best word fit). Root still has to decide the peak (move it to shot 10, at ≤ 40.6 s for ≤ 85 %, adding `plants`) or allow a split:
| Shot | Motion | Old beats | New beats | cut_at old -> new | Time (new) | Words now under the shot |
|---|---|---|---|---|---|---|
| 1 | wan | 0-1 | 0-1 | - -> - | 0.00-9.02 | ভৃত্যাভাবে অনেক সময় ঘরের দ্বার রুদ্ধ করিয়া তিনি নিজের হস্তে অতিশয় পরিপাটি করিয়া ধুতি |
| 2 | glide | 2 | 2 | - -> - | 9.02-13.81 | কোঁচাইতেন এবং চাদর ও জামার আস্তিন বহুযত্নে ও পরিশ্রমে “গিলে” |
| 3 | glide | 3 | 3 | - -> - | 13.81-15.76 | করিয়া রাখিতেন। |
| 4 | glide | 4 | 4 | - -> - | 15.76-20.80 | তাঁহার বড় বড় জমিদারী ও বহুমূল্যের বিষয়সম্পত্তি লোপ পাইয়াছে, |
| 5 | glide | 5 | 5-6 | - -> - | 20.80-26.52 | কিন্তু একটি বহুমূল্য গোলাপপাশ, আতরদান, একটি সোনার রেকাবী, |
| 6 | glide | 6 | 7 | - -> - | 26.52-28.43 | একটি রূপার আল্‌বোলা, |
| 7 | glide | 7 | 8 | - -> - | 28.43-32.57 | একটি বহুমূল্য শাল ও সেকেলে জামাযোড়া ও পাগড়ী |
| 8 | glide | 8-9 | 9 | - -> - | 32.57-37.11 | দারিদ্র্যের গ্রাস হইতে বহুচেষ্টায় তিনি রক্ষা করিয়াছিলেন। |
| 9 | glide | 10-12 | 10 | - -> - | 37.11-40.08 | কোন একটা উপলক্ষ উপস্থিত হইলে এই |
| 10 | glide | 13 | 11-12 | - -> - | 40.08-46.07 | গুলি বাহির হইত এবং নয়নজোড়ের জগদ্বিখ্যাত বাবুদের গৌরব রক্ষা হইত। |
| 11 | glide | tail | tail | - -> - | 46.07-47.77 | (tail, no words) |

Under this mapping shot 5 takes new beats 5-6 (the new take splits old beat 5 after "গোলাপপাশ,"). Shot 8 gains "করিয়াছিলেন" to finish its sentence. The open chest (shot 9) runs under "when an occasion came, these…". The spread treasures (shot 10) run under "…came out and the glory of Nayanjor's world-famous babus was kept". With the peak left as it is, plan-shots gives `R3 peak shot 9 is 3.0 s, under 4`.

### f01s010: blocked by peak.at, and the Wan shot needs 3 clips (was 2)
The full re-map below is valid apart from these two points. The scene has no STOP with it:
- **R3**: peak.at 68.8 s sat in the old silence before "অবশেষে" (old shot 14 began at 68.49). In the new take that silence is 71.412-72.347, and 68.8 s falls inside the words of Wan shot 13. Recommended value: peak.at ≈ 71.9 s (inside the new silence, 83 %).
- **Wan clips 2 → 3**: shot 12 cannot keep "সে বিষয়েও" (it would run 6.65 s of speech, R1). Shot 13 must take new beats 21-23, which is 11.39 s of speech, so even with cut_at 60.0 and 71.5 it runs 11.5 s and needs 3 chained clips. It has 2 actions, enough for R1.
- The pacing on the rain/heat stretch also forced new cut_at values (shots 6, 7, 8, 10, 11), and shot 5 loses "একটু বৃষ্টি পড়ুক," to shot 6 (shot 5 with beat 10 would run 6.1 s of speech). Shot 10 / 11 now cuts at the clause edge "…কষ্টও হইতেছে | এ কথা…", where the old cut fell inside "দেখাইতেছে | না".

Proposed mapping (not applied):
| Shot | Motion | Old beats | New beats | cut_at old -> new | Time (new) | Words now under the shot |
|---|---|---|---|---|---|---|
| 1 | glide | 0 | 0 | - -> - | 0.00-5.72 | শুনিয়া ঠাকুর্দ্দা দ্বিরুক্তি না করিয়া ঈষৎ হাস্য করিতেন। |
| 2 | glide | 1-2 | 1-2 | - -> - | 5.72-10.55 | সকলে বিদায় লইবার কালে বৃদ্ধ হঠাৎ বলিয়া উঠিতেন, |
| 3 | glide | 3-4 | 3-4 | - -> - | 10.55-15.05 | সে যেন হল, তোমরা কবে আমার এখানে খাবে বলদেখি ভাই? |
| 4 | glide | 5-7 | 5-7 | - -> - | 15.05-20.00 | অমনি সকলে বলিত, সে একটা দিন ঠিক করে দেখা যাবে। |
| 5 | glide | 8-10 | 8-9 | - -> - | 20.00-24.11 | ঠাকুর্দ্দা মহাশয় বলিতেন, সেই ভাল, |
| 6 | glide | 11-12 | 10-11 | - -> 24.11 | 24.11-30.06 | একটু বৃষ্টি পড়ুক, ঠাণ্ডা হোক্‌, নইলে এ গরমে গুরু ভোজনটা কিছু নয়। |
| 7 | glide | 13-14 | 12-13 | - -> 30.06 | 30.06-36.04 | যখন বৃষ্টি পড়িত তখন ঠাকুর্দ্দাকে কেহ তাঁহার প্রতিজ্ঞা স্মরণ |
| 8 | glide | 15 | 14 | - -> 36.04 | 36.04-40.11 | করাইয়া দিত না— বরঞ্চ কথা উঠিলে সকলে বলিত, |
| 9 | glide | 16 | 15 | - -> - | 40.11-43.77 | এই বৃষ্টি বাদলটা না ছাড়লে সুবিধে হচ্ছে না। |
| 10 | glide | 17 | 16-18 | - -> 43.77 | 43.77-49.56 | ক্ষুদ্র বাসাবাড়িতে বাস করাটা তাঁহার পক্ষে ভাল দেখাইতেছে না এবং কষ্টও হইতেছে |
| 11 | glide | 18-19 | 19 | - -> 49.56 | 49.56-54.46 | এ কথা তাঁহার বন্ধুবান্ধব সকলেই তাঁহার সমক্ষে স্বীকার করিত, |
| 12 | glide | 20 | 20 | - -> - | 54.46-60.00 | অথচ কলিকাতায় কিনিবার উপযুক্ত বাড়ি খুঁজিয়া পাওয়া যে কত কঠিন, |
| 13 | wan | 21-22 | 21-23 | - -> 60.0 | 60.00-71.50 | সে বিষয়েও কাহারও সন্দেহ ছিল না— এমন কি আজ ছয় সাত বৎসর সন্ধান করিয়া ভাড়া লইবার মত একটা বড় বাড়ি পাড়ার কেহ দেখিতে পাইল না— |
| 14 | glide | 23-24 | 24-25 | - -> 71.5 | 71.50-76.50 | অবশেষে ঠাকুর্দ্দা মশাই বলিতেন, “তা হোক্‌ ভাই, |
| 15 | glide | 25-26 | 26-27 | - -> - | 76.50-80.00 | তোমাদের কাছাকাছি আছি এই আমার সুখ, |
| 16 | glide | 27 | 28 | - -> - | 80.00-82.78 | নয়নজোড়ে বড় বাড়ি ত পড়েই আছে |
| 17 | glide | 28 | 29 | - -> - | 82.78-84.86 | কিন্তু সেখানে কি মন টেঁকে?” |
| 18 | glide | tail | tail | - -> - | 84.86-86.56 | (tail, no words) |

Drop-in: beats `[[0,0],[1,2],[3,4],[5,7],[8,9],[10,11],[12,13],[14,14],[15,15],[16,18],[19,19],[20,20],[21,23],[24,25],[26,27],[28,28],[29,29],"tail"]`, cut_at `{6: 24.11, 7: 30.06, 8: 36.04, 10: 43.77, 11: 49.56, 13: 60.0, 14: 71.5}` (1-based shot numbers). Every cut sits inside a measured pause.

### f01s011: blocked; the new beat 15 is 7.7 s with no pause
Old shots 13 ("সকলে তাঁহাকে ভালবাসিয়া এবং আমোদ করিয়া তাঁহার") and 14 ("কোন অসম্ভব কথাতেই প্রতিবাদ করিত না বলিয়া তিনি") now lie in one timing row (52.826-60.510 s) with no measured pause. That leaves no legal cut between the two pictures. Merging them would still leave a 7.8 s glide (R1). The scene's only allowed Wan is already shot 16 (R12 limit 1), and a merge would renumber the later shots. That would break their clip/still references (`clip-picks.json` is keyed by `scene/shot`), Wan shot 16 included. The rest maps cleanly: 1-6 unchanged; 7 → [7]; 8 → [8]; 9 → [9,10] (cut "…কর্ম্মে | তাঁহার সহায়তা…"; [9,11] would be 6.3 s, R1); 10 → [11,12]; 11 → [13]; 12 → [14]; 15 → [16]; 16 (Wan) → [17]; 17 → [18,19]; 18 → [20]; 19 → [21]; tail. Peak 70.0 s stays in Wan shot 16. **Needs:** a narration fix with a pause between those words, or an owner or root decision on how two pictures share one 7.7 s line.

### f01s015: blocked; the new beat 14 is 8.8 s with no pause
"শাস্ত্রে পড়া যায়, দেবতা বর দিন্ আর না দিন্‌, যথাবিধি পূজা না পাইলে বিষম ক্রুদ্ধ হইয়া উঠেন।" (35.041-43.831 s) is one timing row with no measured pause, although it has two commas. It carries the end of old shot 8 (the peak shot, peak 36.8 s) and all of old shots 9 and 10 (the shrine and the deity's glare). Three pictures cannot share one beat. Any one shot there runs 8.8 s (R1 and R2), and old shot 7 would also grow to 6.3 s. **Needs:** narration or scene-voice timing with pauses at the commas, or an owner decision.

### f01s016: blocked; the new beat 8 is 6.45 s of speech for one glide
"লোকমারফৎ অথবা স্বয়ং পৌত্রীটিকে অর্ঘ্য দিবার মানসে আমার পূজার বোধন করিতে আসিবেন," is now one row (19.066-25.516 s). In the old take, "লোকমারফৎ অথবা" ended shot 4. Shot 5 (Kusum at the door with a tray) needs at least 6.45 s, even with cut_at at both pause edges (R1, limit 6.0). The rest maps cleanly: 1 → [0,1]; 2 → [2,4] ("…রূপবতী বলিয়া ভ্রম হয় নাই।" stays together); 3 → [5]; 4 → [6,7]; 5 → [8]; 6 → [9,10]; 7 → [11]; 8 → [12,13]; 9 → [14,15] (peak 38.3 s inside, 4.7 s); 10 → [16,17] (Kusum's face keeps "চিরকুমারী… তথাপি সে কুলপ্রথা তিনি ভঙ্গ"); 11 → [18]; tail. With cut_at 19.06 and 25.52, the only hard line is `R1 shot 5 holds 6.5 s`. **Needs:** an owner or root call (a Wan or split for that beat, or a narration pause).

### f01s017: blocked; old shots 6 and 7 now share one beat
"বৃদ্ধকে শুদ্ধমাত্র নিপীড়ন করা আমার দ্বারা সম্ভব হইত না—" is one row (20.205-25.070 s). In the old take it was two beats (shot 6 Kailas babu at his door, shot 7 the narrator's restrained half-smile). The only fix is a merge, which removes one picture. It also renumbers Wan shot 8, which has an adopted clip `f01s017/8` in `clip-picks.json`, and changes the peak's shot number. Both are outside what I was allowed to change. The rest maps cleanly: 1 → [0]; 2 → [1,2]; 3 → [3]; 4 → [4]; 5 (Wan) → [5,7] (5.9 s, 2 clips as before); 6+7 → [8]; 8 (Wan) → [9,10] (11.5 s, 3 clips as before; peak 28.0 s inside, 76 %). With that merge every hard rule except the peak number would pass. **Needs:** an owner or root decision on the merge and on renumbering the clip pick and peak.

## Final plan-shots result, f01s001-f01s028
No other scene shows a STOP or a hard R line. f01s001-006, 008, 013, 014 and 018-028 were not edited and still pass. Cost lines read "cost not estimated (no rates.json …)", as they did before.

| Scene | Result line |
|---|---|
| f01s001 | Wrote f01s001: 15 shots, 62.9 s, 1 Wan shot(s) (limit 1, the default), 2 Wan clip(s), about 0.611 CU ... ; rules R1-R3 and R12 pass, ready for approval. |
| f01s002 | Wrote f01s002: 14 shots, 52.4 s, 1 Wan shot(s) (limit 1, the default), 1 Wan clip(s), about 0.305 CU ... ; rules R1-R3 and R12 pass, ready for approval. |
| f01s003 | Wrote f01s003: 18 shots, 69.6 s, 0 Wan shot(s) (limit 1, the default), 0 Wan clip(s), about 0 CU ... ; rules R1-R3 and R12 pass, ready for approval. |
| f01s004 | Wrote f01s004: 16 shots, 64.1 s, 1 Wan shot(s) (limit 1, the default), 2 Wan clip(s), about 0.611 CU ... ; rules R1-R3 and R12 pass, ready for approval. |
| f01s005 | Wrote f01s005: 21 shots, 90.9 s, 1 Wan shot(s) (limit 1, the default), 2 Wan clip(s), about 0.611 CU ... ; rules R1-R3 and R12 pass, ready for approval. |
| f01s006 | Wrote f01s006: 11 shots, 41.8 s, 1 Wan shot(s) (limit 1, the default), 1 Wan clip(s), about 0.305 CU ... ; rules R1-R3 and R12 pass, ready for approval. |
| f01s007 | STOP: shot 10 beats [13, 13] must continue from beat 13 (shots tile 0..12 in order) |
| f01s008 | Wrote f01s008: 9 shots, 41.9 s, 1 Wan shot(s) (limit 1, the default), 2 Wan clip(s), about 1.2 CU ... ; rules R1-R3 and R12 pass, ready for approval. |
| f01s009 | Wrote f01s009: 14 shots, 50.6 s, 1 Wan shot(s) (limit 1, the default), 2 Wan clip(s), about 1.2 CU ... ; rules R1-R3 and R12 pass, ready for approval. |
| f01s010 | STOP: shot 18 is the tail, but the shots before it end at beat 28 of 29: the tail follows the last word |
| f01s011 | STOP: shot 18 beats [22, 22] must continue from beat 22 (shots tile 0..21 in order) |
| f01s012 | Wrote f01s012: 18 shots, 70.3 s, 1 Wan shot(s) (limit 1, the default), 2 Wan clip(s), about 0.611 CU ... ; rules R1-R3 and R12 pass, ready for approval. |
| f01s013 | Wrote f01s013: 12 shots, 45.5 s, 0 Wan shot(s) (limit 1, the default), 0 Wan clip(s), about 0 CU ... ; rules R1-R3 and R12 pass, ready for approval. |
| f01s014 | Wrote f01s014: 11 shots, 47.2 s, 1 Wan shot(s) (limit 1, the default), 2 Wan clip(s), about 1.2 CU ... ; rules R1-R3 and R12 pass, ready for approval. |
| f01s015 | STOP: shot 10 beats [17, 17] must continue from beat 17 (shots tile 0..16 in order) |
| f01s016 | STOP: shot 12 is the tail, but the shots before it end at beat 17 of 18: the tail follows the last word |
| f01s017 | STOP: shots end at beat 7 but the narration has beats up to 10: beats must be covered |
| f01s018 | Wrote f01s018: 18 shots, 66.2 s, 1 Wan shot(s) (limit 1, the default), 2 Wan clip(s), about 1.2 CU ... ; rules R1-R3 and R12 pass, ready for approval. |
| f01s019 | Wrote f01s019: 18 shots, 71.3 s, 0 Wan shot(s) (limit 1, the default), 0 Wan clip(s), about 0 CU ... ; rules R1-R3 and R12 pass, ready for approval. |
| f01s020 | Wrote f01s020: 15 shots, 64.3 s, 1 Wan shot(s) (limit 1, the default), 2 Wan clip(s), about 1.2 CU ... ; rules R1-R3 and R12 pass, ready for approval. |
| f01s021 | Wrote f01s021: 12 shots, 50.3 s, 0 Wan shot(s) (limit 1, the default), 0 Wan clip(s), about 0 CU ... ; rules R1-R3 and R12 pass, ready for approval. |
| f01s022 | Wrote f01s022: 15 shots, 61.0 s, 1 Wan shot(s) (limit 1, the default), 2 Wan clip(s), about 1.2 CU ... ; rules R1-R3 and R12 pass, ready for approval. |
| f01s023 | Wrote f01s023: 15 shots, 52.4 s, 1 Wan shot(s) (limit 1, the default), 2 Wan clip(s), about 1.2 CU ... ; rules R1-R3 and R12 pass, ready for approval. |
| f01s024 | Wrote f01s024: 11 shots, 46.6 s, 1 Wan shot(s) (limit 1, the default), 2 Wan clip(s), about 1.2 CU ... ; rules R1-R3 and R12 pass, ready for approval. |
| f01s025 | Wrote f01s025: 13 shots, 57.1 s, 1 Wan shot(s) (limit 1, the default), 2 Wan clip(s), about 1.2 CU ... ; rules R1-R3 and R12 pass, ready for approval. |
| f01s026 | Wrote f01s026: 13 shots, 55.6 s, 1 Wan shot(s) (limit 1, the default), 2 Wan clip(s), about 1.2 CU ... ; rules R1-R3 and R12 pass, ready for approval. |
| f01s027 | Wrote f01s027: 18 shots, 71.6 s, 1 Wan shot(s) (limit 1, the default), 2 Wan clip(s), about 1.2 CU ... ; rules R1-R3 and R12 pass, ready for approval. |
| f01s028 | Wrote f01s028: 16 shots, 69.6 s, 1 Wan shot(s) (limit 1, the default), 2 Wan clip(s), about 1.2 CU ... ; rules R1-R3 and R12 pass, ready for approval. |
