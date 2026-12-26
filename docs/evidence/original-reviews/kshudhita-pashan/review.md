# Original-manuscript review: ক্ষুধিত পাষাণ (kshudhita-pashan)

**Score: 52 / 100. Not fit to publish as the text of the cited edition.**

| Part | Score | Basis |
|---|---|---|
| Completeness (40) | 37 | −1 per printed word lost or unprinted word added (3) |
| Accuracy of transcription (40) | 5.5 | −1.5 per severe fault (16), −0.5 per wrong reading (15), −0.25 per minor mark (12), floor 0 |
| Structure and typography (20) | 9.5 | −0.5 per spacing, dash or hyphen fault (13), −2 per lost section break (2) |

Total rounded down. Confirmed faults: **58**. Suspects seen on the image but not settled: **1**.

## What was reviewed

- `library/intake/kshudhita-pashan/source.json`, sha256 `2b33c5116e0d982982fe470e3934779621a4e00d35086b0d5c5667958bd97f66` (59 paragraphs, single unit chapter-001).
- Printed edition cited: গল্প-দশক (1895), Bengali Wikisource scan pages 173–196 (24 pages; printed page = scan page − 8).
- Page revisions fetched (scan page:revision): 173:1505887, 174:1505889, 175:1505890, 176:1924706, 177:1956870, 178:1505895, 179:1505897, 180:1505899, 181:1505901, 182:1505903, 183:1505905, 184:1505907, 185:1505910, 186:1505912, 187:1505914, 188:1662608, 189:1956871, 190:1505920, 191:1505922, 192:1505923, 193:1662609, 194:1505925, 195:1505927, 196:1505929.

## Method

1. The manuscript was compared mechanically with those revisions. They match apart from the omitted story title, the two recorded না insertions and rejoined page-end hyphens. The other faults are therefore already in the Wikisource transcription, or come from line or page rejoins.
2. The whole manuscript was read in Bengali, paragraph by paragraph.
3. Every page was read on its scan image (Wikimedia Commons, 1280 px; some words also at 1920 px). Only the image decided.
4. Every page was also run through Bengali OCR (Tesseract) and the result diffed against the manuscript. Each plausible difference was checked on the image. This found faults that reading had missed.
5. Every তাহা / তাঁহা word that the OCR could locate was compared on magnified crops.
6. Not swept word by word: the ু / ূ signs and the hasanta, which this type and OCR make hard to tell apart. Treat the fault count as a minimum.

## Main points

- The four uncertain places are all faults: ¶16 আনমনে for আনন্দমনে; ¶20 সহ for সহস্র; ¶36 আসিয়া for ভাসিয়া and কপোল for কপোলে; ¶39 অন্ধরাত্রে for অর্দ্ধরাত্রে, with an unprinted মরিয়া in the same paragraph.
- A word is lost in ¶46 (করিয়া), the sign ৺ is lost in ¶18, and both printed section breaks are lost.
- The clearance record's two inserted না are in the print, but its second page reference is wrong. It gives scan page ১৮২ (revision 1505903); the sentence in ¶37 is on scan page 189 (revision 1956871). The record also omits the dash the print has there (জানি না—কিন্তু).

## Confirmed faults

All are in chapter-001. `¶` is the 1-based paragraph number. `/` marks a printed line break. “Image” means read on that scan page against the manuscript.

| # | ¶ | Manuscript reads | Print reads | Kind | Verified (scan page) |
|---|---|---|---|---|---|
| 1 | 1 | কথাবার্তা | কথাবার্ত্তা | minor mark | p.173, image |
| 2 | 1 | এতদুর | এতদূর | wrong reading | p.173, image, magnified, 1920 px |
| 3 | 1 | অবাক হইয়া | অবাক্‌ হইয়া | minor mark | p.173, image |
| 4 | 1 | কখনো বিজ্ঞান | কখন বিজ্ঞান | wrong reading | p.173, image |
| 5 | 1 | ম্যাগ্নেটিজম্ | ম্যাগ্নেটিজ্‌ম্‌ | minor mark | p.174, image |
| 6 | 2 | (no break) | the blank line before রাজ্যচালনা… (between ¶2 and ¶3) is lost | lost section break | p.174, image |
| 7 | 11 | দেখিলাম, কেহ নাই | দেখিলাম,—কেহ নাই | spacing / dash / hyphen | p.177, image |
| 8 | 12 | একে বারে | একেবারে | spacing / dash / hyphen | p.177, image |
| 9 | 12 | সর্বাঙ্গ | সর্ব্বাঙ্গ | minor mark | p.177, image |
| 10 | 14 | দিলশুস্তার | দিল—শুস্তার | spacing / dash / hyphen | p.179, image |
| 11 | 14 | শুস্কার | শুস্তার | severe | p.179, image |
| 12 | 15 | সকল প্রকার | সকলপ্রকার | spacing / dash / hyphen | p.179, image |
| 13 | 15 | ঘৃতপক | ঘৃতপক্ব | severe | p.180, image |
| 14 | 15 | মাস্‌লা | মস্‌লা | wrong reading | p.180, image |
| 15 | 16 | আনমনে | আনন্দমনে | severe | p.180, image, magnified |
| 16 | 16 | সন্ধ্যাধুসর | সন্ধ্যাধূসর | wrong reading | p.180, image, magnified |
| 17 | 17 | কারুকার্যখচিত | কারুকার্য্যখচিত | minor mark | p.180, image, magnified (flagged by OCR difference) |
| 18 | 17 | এক প্রকার | একপ্রকার | spacing / dash / hyphen | p.181, image |
| 19 | 17 | নুপুরের | নূপুরের | wrong reading | p.181, image, magnified |
| 20 | 17 | বুলবুলের | বুল্‌বুলের | minor mark | p.181, image |
| 21 | 17 | পোষ সারসের | পোষা সারসের | wrong reading | p.181, image |
| 22 | 17 | চতুর্দ্দিক একটা | চতুর্দ্দিকে একটা | wrong reading | p.181, image |
| 23 | 18 | অমুক, অমুকের | অমুক, ৺ অমুকের (the sign for “the late” is lost) | severe, word lost or added | p.181, image |
| 24 | 19 | তাই আমাদের মহাকবি | তাহা আমাদের মহাকবি | wrong reading | p.182, image |
| 25 | 20 | সহ কোটী যোজন | সহস্র কোটী যোজন | severe | p.182, image |
| 26 | 22 | শতকক্ষ প্রকোষ্ঠময় | শতকক্ষ-প্রকোষ্ঠময় (hyphen at the line end) | spacing / dash / hyphen | p.183, image |
| 27 | 23 | যাইতে ছিলাম | যাইতেছিলাম | spacing / dash / hyphen | p.184, image |
| 28 | 27 | না— কেবল | না—কেবল | spacing / dash / hyphen | p.185, image |
| 29 | 27 | মখ্‌মখ্‌ | মখ্‌মল্‌ | severe | p.185, image |
| 30 | 28 | উঠিল-তাহার | উঠিল—তাহার | spacing / dash / hyphen | p.185, image |
| 31 | 31 | থাকিতাম-আবার | থাকিতাম–আবার (a short dash) | spacing / dash / hyphen | p.186, image |
| 32 | 32 | পূর্ব্বে কোন এক | পূর্ব্বেকার কোন এক | severe | p.186, image |
| 33 | 32 | বহুকুণ্ডলায়িত্ব | বহুকুণ্ডলায়িত্‌ (hasanta, no ব-ফলা) | wrong reading | p.186, image, magnified |
| 34 | 33 | ঘনীত | ঘনীভূত. An ink blot covers the letter between ঘনী and ত; a letter is there and ভূ is inferred | severe | p.186, image, 1920 px |
| 35 | 34 | মধ্যে,এই | মধ্যে,—এই | spacing / dash / hyphen | p.187, image, magnified |
| 36 | 34 | ক্কচিৎ হেনার | ক্বচিৎ হেনার | wrong reading | p.187, image, magnified |
| 37 | 34 | ক্কচিৎ সেতারের | ক্বচিৎ সেতারের | wrong reading | p.187, image, magnified |
| 38 | 34 | ক্কচিৎ সুরভি | ক্বচিৎ সুরভি | wrong reading | p.187, image, magnified |
| 39 | 34 | ঝালর বুলিয়া | ঝালর ঝুলিয়া | severe | p.187, image |
| 40 | 36 | আসিয়া বেড়াইত | ভাসিয়া বেড়াইত | severe | p.188, image, magnified |
| 41 | 36 | কপোল একটি | কপোলে একটি | wrong reading | p.188, image, magnified |
| 42 | 37 | জানি না কিন্তু | জানি না—কিন্তু | spacing / dash / hyphen | p.189, image |
| 43 | 39 | অন্ধরাত্রে | অর্দ্ধরাত্রে | severe | p.189, image |
| 44 | 39 | মরিয়া গুমরিয়া গুমরিয়া | গুমরিয়া গুমরিয়া (মরিয়া is not in the print) | severe, word lost or added | p.189, image |
| 45 | 40 | আমি কে? | আমি কে! | minor mark | p.190, image |
| 46 | 40 | ঝল্‌ক | ঝলক্‌ | minor mark | p.190, image |
| 47 | 41 | সব ঝুঁট্‌ হায়! | সব ঝুঁট্‌ হ্যায়! (the second time) | wrong reading | p.191, image |
| 48 | 45 | আসিয়াছে। এবার | আসিয়াছে! এবার | minor mark | p.192, image |
| 49 | 46 | হুহু কাঁদিতে | হূহু করিয়া কাঁদিতে (the word করিয়া is lost) | severe, word lost or added | p.193, image, magnified |
| 50 | 47 | কঁদিতেছে | কাঁদিতেছে | severe | p.193, image |
| 51 | 47 | কঁচুলি | কাঁচুলি | severe | p.193, image |
| 52 | 47 | ছিঁঁড়িয়া | ছিঁড়িয়া (doubled chandrabindu) | minor mark | p.193, image |
| 53 | 49 | তফাৎ যাও। সব | তফাৎ যাও! সব | minor mark | p.194, image |
| 54 | 50 | দুর্যোগের | দুর্য্যোগের | minor mark | p.194, image |
| 55 | 52 | মোহবিষ্ট | মোহাবিষ্ট | wrong reading | p.194, image |
| 56 | 56 | তাহ তোমাকে | তাহা তোমাকে | severe | p.195, image |
| 57 | 56 | (no break) | the blank line after …আর কখন ঘটে নাই। and before এমন সময় কুলিরা আসিয়া… is lost | lost section break | p.195, image |
| 58 | 58 | গেল-গল্পটা | গেল—গল্পটা | spacing / dash / hyphen | p.196, image |

## Seen but not settled

- ¶18, p.181: the manuscript reads বেতন, পাই. The print shows only a small dot after বেতন where a comma is expected, probably a broken sort. It is not counted as a fault.

## As printed (not faults)

These look unusual, but the manuscript matches the image.

- ¶6 সে গান নাই শাদা পাথরের, with no comma (p.176).
- ¶7 চাপিয়া থাকিত আমি, with no danda (p.176).
- ¶10 মুড়িগুলি (p.177).
- ¶20 উর্দ্ধদেশে and ¶36 উর্দ্ধাভিমুখে (উ, not ঊ).
- ¶25 সঙ্কটশঙ্কিল (p.184).
- ¶27 ধুপের: the sign is the looped ু, unlike the ূ of ধূম্র on the same page (p.185).
- ¶36 আয়নায়: heavily inked, but the notch of য় shows at 1920 px (p.187).
- ¶36 মূহূর্ত্তকালের (p.188).
