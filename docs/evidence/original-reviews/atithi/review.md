# Original-manuscript review: অতিথি (atithi)

**Score: 65 / 100. Not fit to publish as the text of the cited edition.**

| Part | Score | Basis |
|---|---|---|
| Completeness (40) | 37 | −1 per printed word lost (3) |
| Accuracy of transcription (40) | 13.25 | −1.5 per severe fault (7), −0.5 per wrong reading (26), −0.25 per minor mark (13), floor 0 |
| Structure and typography (20) | 15 | −0.5 per spacing, dash or hyphen fault (10) |

Total rounded down. Confirmed faults: **56**. Suspects seen on the image but not settled: **2**.

## What was reviewed

- `library/intake/atithi/source.json`, sha256 `296eb7b040454ccee654df8f2c9b0c1a05ff983b05678df8ca6f1c250cef3eba` (81 paragraphs, single unit chapter-001).
- Printed edition cited: গল্প-দশক (1895), Bengali Wikisource scan pages 197–228 (32 pages).
- Page revisions fetched (scan page:revision): 197:1505932, 198:1662610, 199:1662611, 200:1505936, 201:1956872, 202:1505940, 203:1505942, 204:1473499, 205:1505944, 206:1505946, 207:1505948, 208:1505950, 209:1505952, 210:1505954, 211:1505956, 212:1505960, 213:1956875, 214:1505963, 215:1505965, 216:1473505, 217:1417814, 218:1662612, 219:1505968, 220:1505970, 221:1417818, 222:1505972, 223:1505974, 224:1505976, 225:1956877, 226:1505982, 227:1505984, 228:1505987.

## Method

1. The repository converter run on those revisions reproduces source.json exactly, so every fault below is also in the recorded Wikisource revisions, or comes from the conversion rules (rejoins).
2. The whole manuscript was read in Bengali.
3. Every page was compared with its scan image (Wikimedia Commons, 1280 px; a few pages or words also at 1920 px). Only the image decided.
4. Sorts that are easy to confuse were then swept word by word on magnified crops: every তাহা/তাঁহা word, every মুখ/সুখ word, and words with ন্ত/স্ত, স্ক/ষ্ক, স্প/ষ্প.

## Main points

- The manifest's source_edition note says every page-end hyphen rejoins a single word. Lost line-end hyphens in compounds (faults below marked H, written প্রকৃতি-/মাতাকে and so on) became two words.
- Three lost না reverse the meaning of their sentences (¶20, ¶46, ¶47). These alone block publication.

## Confirmed faults

`¶` is the 1-based paragraph index in chapter-001. `/` in a printed reading marks a printed line or page break. "Image" means read on that scan page against the manuscript; "crop" means also magnified.

| # | ¶ | Manuscript reads | Print reads | Kind | Verified (scan page) |
|---|---|---|---|---|---|
| 1 | 2 | কাঁঠালিয়ায় জমিদার | কাঁঠালিয়ার জমিদার | wrong reading | p.197, image |
| 2 | 7 | নিঁখুৎ | নিখুঁৎ | wrong reading | p.197, image |
| 3 | 9 | পাককার্য্যে শেষ | পাককার্য্য শেষ | wrong reading | p.198, image |
| 4 | 9 | শুভ্র বস্তু | শুভ্র বস্ত্র | severe | p.198, image |
| 5 | 15 | ভালবাসেন | ভাল বাসেন | spacing / hyphen | p.199, image |
| 6 | 16 | ভালবাসবেন | ভালবাস্‌বেন | minor mark | p.199, image |
| 7 | 20 | কোনই কারণ ছিল। | কোনই কারণ ছিল না। | lost word, severe (negation lost) | p.200, image |
| 8 | 21 | কঁদিতে | কাঁদিতে | wrong reading | p.200, image |
| 9 | 24 | পর্যায়ক্রমে | পর্য্যায়ক্রমে | minor mark | p.202, image |
| 10 | 24 | নর্তকী | নর্ত্তকী | minor mark | p.203, image |
| 11 | 28 | পরমস্নেহ এই | পরমস্নেহে এই | wrong reading | p.204, image |
| 12 | 28 | প্রকৃতি মাতাকে | প্রকৃতি-/মাতাকে | spacing / hyphen | p.204, image |
| 13 | 28 | সৌন্দর্যের | সৌন্দর্য্যের | minor mark | p.205, image |
| 14 | 29 | নির্লিপ্ত সুদূর, | নির্লিপ্ত সুদূরতা, | severe | p.205, image |
| 15 | 34 | তরঙ্গ-ভূত | তরঙ্গ,—ভূত | wrong reading | p.207, image |
| 16 | 34 | নাই-সম্মুখা | নাই—সম্মুখা | wrong reading | p.207, image |
| 17 | 35 | সুদীর্থ | সুদীর্ঘ | wrong reading | p.207, image |
| 18 | 35 | চির প্রথামত | চিরপ্রথামত | spacing / hyphen | p.208, image |
| 19 | 37 | কোন মতে | কোন-/মতে | spacing / hyphen | p.208, image |
| 20 | 39 | কিছু মাত্র | কিছু-/মাত্র | spacing / hyphen | p.209, image |
| 21 | 40 | দাঁড়ায় কিছুমাত্র | দাঁড়ায়ঃ—কিছুমাত্র | wrong reading | p.210, image |
| 22 | 40 | না— দাসীকে | না—/দাসীকে | spacing / hyphen | p.210, image |
| 23 | 46 | সকলেই সঙ্গে | সকলেরই সঙ্গে | wrong reading | p.213, image |
| 24 | 46 | বন্ধ ছিল, অথচ | বন্ধ ছিল না, অথচ | lost word, severe (negation lost) | p.213, image |
| 25 | 46 | আস্‌চি-তারাপদ | আস্‌চি—তারাপদ | wrong reading | p.213, image |
| 26 | 46 | মজবুৎ | মজ্‌বুৎ | minor mark | p.213, image |
| 27 | 47 | জয় করিতে পারিল। | জয় করিতে পারিল না। | lost word, severe (negation lost) | p.213, image |
| 28 | 50 | পরমরত্নটি আহরণকাহিনী | পরমরত্নটির আহরণকাহিনী | wrong reading | p.214, image |
| 29 | 50 | তারাপদ-অত্যন্ত | তারাপদ—অত্যন্ত | wrong reading | p.215, image |
| 30 | 50 | আধটু | আধ্‌টু | minor mark | p.215, image |
| 31 | 50 | দুর হইতে | দূর হইতে | wrong reading | p.215, image |
| 32 | 50 | সর্ব্বশরীয় | সর্ব্বশরীর | wrong reading | p.215, image |
| 33 | 53 | বংশীধ্বংসকার্যে | বংশীধ্বংসকার্য্যে | minor mark | p.215, image |
| 34 | 53 | আশ্চর্য | আশ্চর্য্য | minor mark | p.215, image |
| 35 | 55 | “শিখ্‌বে।” | “শিখ্‌ব।” | severe | p.216, image |
| 36 | 61 | ঈর্ষ্যাপরায়ণ কন্যাটির | ঈর্ষ্যাপরায়ণা কন্যাটির | wrong reading | p.218, image |
| 37 | 62 | হৃদযের | হৃদয়ের | wrong reading | p.220, image |
| 38 | 63 | গিয়াছে। | গিয়াছে! | minor mark (the sentence beginning উঁকি ঝুঁকি) | p.220, image |
| 39 | 65 | গোল করতে এসেছিস্‌ | গোল কর্‌তে এসেছিস্‌ | minor mark | p.220, image |
| 40 | 66 | তাল লাগাইয়া | তালা লাগাইয়া | wrong reading | p.221, image |
| 41 | 66 | “তোমার দুটি পায়ে পড়ি | তোমার দুটি পায়ে পড়ি (no opening quote) | minor mark (quote mark added) | p.221, image |
| 42 | 66 | এমন করব না | এমন কর্‌ব না | minor mark | p.221, image |
| 43 | 67 | মুহুর্ত্তের | মুহূর্ত্তের | wrong reading | p.222, image |
| 44 | 69 | সুখ স্বচ্ছন্দ | সুখস্বচ্ছন্দ | spacing / hyphen | p.222, image |
| 45 | 72 | দিতে চাই।” | দিতে চাই!” | minor mark | p.223, image |
| 46 | 73 | ভৎসনা | ভর্ৎসনা | wrong reading | p.223, image |
| 47 | 74 | রাখিতে পারি, তাহা | রাখিতে পারিব, তাহা | wrong reading | p.224, image |
| 48 | 77 | নিগুঢ় | নিগূঢ় | wrong reading | p.225, image |
| 49 | 79 | শুষ্ক প্রায় | শুষ্কপ্রায় | spacing / hyphen | p.226, image |
| 50 | 79 | ভোবায় | ডোবায় | wrong reading | p.226, image |
| 51 | 79 | ভোবানো | ডোবানো | wrong reading | p.226, image |
| 52 | 79 | বিদেশ মাঝির | বিদেশী মাঝির | wrong reading | p.226, image |
| 53 | 79 | পণ্যোপোর | পণ্যোপহার | severe (garbled word) | p.226, image |
| 54 | 80 | লাগিল-নদীতীরবর্ত্তী | লাগিল—নদীতীরবর্ত্তী | wrong reading | p.227, image |
| 55 | 81 | সামগ্রী পূর্ণ | সামগ্রী-/পূর্ণ | spacing / hyphen | p.228, image |
| 56 | 81 | সম্পূর্ণ রূপে | সম্পূর্ণ-/রূপে | spacing / hyphen | p.228, image |

## Suspects not settled

A title with any of these cannot score 100.

| ¶ | Scan page | Manuscript reads | Why it is open |
|---|---|---|---|
| 32 | 206 | সকল দিন, খাইও না | a faint mark after দিন; cannot tell ink from a printed comma |
| 80 | 227 | ধ্বজা উড়িতেছে পৃথিবী | a faint mark after উড়িতেছে, possibly a comma |

## As printed (looks odd, matches the page; not faults)

সন্মতি (¶5); অদ্ভূত; অদ্ভুত; রসুন্।; হিন্দুস্থানী,মাছ (no space); আছে!—; সংক্ষিপ্ত,কিন্তু; প্রশ্রয়; অশ্বথগাছের; উর্দ্ধে; নির্নিমেষ,; দুর্বাধ্য; ধদু মিষ্টান্ন; অভ্যস্তভারে; সূচনা; করিলেন—চারু; তারাপদ তাহার খোঁজ; বিঁধিতে লাগিল চারু।; পাল্কী; পড়াশুনা করা; বিষন্ন; অত্যন্ত ভয় এবং; করতে হবে না; না খাইয়া; দিলেন।এই (no space); অক্ষুন্ন; পাঠাইলেন,তারাপদকে; পরিবর্ত্তন এই আবদ্ধ; কুটীরবাসিনীরা; শুষ্ক নির্জ্জীব; উঠিয়া পড়িল চাঁদ; আমসত্ত; মুর্ত্তি (¶53); মুস্কিলে (p.219, the স্ক sort).

Headings, rules and the closing book-end marker are handled as the recorded conversion rules say.
