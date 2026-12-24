# Original-manuscript review: মানভঞ্জন (manbhanjan)

**Score: 76 / 100. Not fit to publish as the text of the cited edition.**

| Part | Score | Basis |
|---|---|---|
| Completeness (40) | 39 | −1 per printed word lost (1) |
| Accuracy of transcription (40) | 21 | −1.5 per severe fault (6), −0.5 per wrong reading (16), −0.25 per minor mark (8), floor 0 |
| Structure and typography (20) | 16 | −0.5 per spacing, dash or hyphen fault (8) |

Total rounded down. Confirmed faults: **38**. Suspects seen on the image but not settled: **2**.

## What was reviewed

- `library/intake/manbhanjan/source.json`, sha256 `f7c887ccee0a9cfa9d9eb6f8bcda0c118cfa65bbc4c9521760ad03b46ff22266` (63 paragraphs, single unit chapter-001).
- Printed edition cited: গল্প-দশক (1895), Bengali Wikisource scan pages 110–128 (19 pages).
- Page revisions fetched (scan page:revision): 110:1416447, 111:1516418, 112:1505790, 113:1505792, 114:1473454, 115:1738142, 116:1505795, 117:1956867, 118:1505799, 119:1505801, 120:1505803, 121:1505804, 122:1505806, 123:1505808, 124:1615896, 125:1505812, 126:1505815, 127:1505816, 128:1505818.

## Method

1. The repository converter run on those revisions reproduces source.json exactly, so every fault below is also in the recorded Wikisource revisions, or comes from the conversion rules (rejoins).
2. The whole manuscript was read in Bengali.
3. Every page was compared with its scan image (Wikimedia Commons, 1280 px; a few pages or words also at 1920 px). Only the image decided.
4. Sorts that are easy to confuse were then swept word by word on magnified crops: every তাহা/তাঁহা word, every মুখ/সুখ word, and words with ন্ত/স্ত, স্ক/ষ্ক, স্প/ষ্প.

## Main points

- ¶13 শূন্য ছাতের (the empty roof) reads শূন্য হাতের (the empty hand); ¶22 শ্রী is dropped before কৃষ্ণের; ¶7 অসদ্ভাব reads অসম্ভব.

## Confirmed faults

`¶` is the 1-based paragraph index in chapter-001. `/` in a printed reading marks a printed line or page break. "Image" means read on that scan page against the manuscript; "crop" means also magnified.

| # | ¶ | Manuscript reads | Print reads | Kind | Verified (scan page) |
|---|---|---|---|---|---|
| 1 | 2 | বহিদৃর্শ্য | বহির্দৃশ্য | wrong reading | p.110, image |
| 2 | 2 | বাঁধানে | বাঁধানো | wrong reading | p.110, image |
| 3 | 2 | সন্মুখবর্ত্তী | সম্মুখবর্ত্তী | wrong reading | p.110, image + crop |
| 4 | 5 | ছিঁঁড়িয়া | ছিঁড়িয়া | minor mark | p.111, image |
| 5 | 5 | দেখিয়া লয় আবার | দেখিয়া লয়—আবার | wrong reading | p.112, image |
| 6 | 5 | আলস্যভয়ে | আলস্যভরে | wrong reading | p.112, image |
| 7 | 7 | অভিমানেরও অসম্ভব ছিল না | অভিমানেরও অসদ্ভাব ছিল না | severe | p.113, image |
| 8 | 11 | জগৎটকে | জগৎটিকে | wrong reading | p.114, image |
| 9 | 12 | সুরসিক দাসী | সুরসিকা দাসী | wrong reading | p.114, image |
| 10 | 12 | ছাড়িত না; সুধো | ছাড়িত না;—সুধো | minor mark | p.115, image |
| 11 | 13 | কিন্তু হার, | কিন্তু হায়, | wrong reading | p.115, image |
| 12 | 13 | শূন্য হাতের উপরে | শূন্য ছাতের উপরে | severe (rooftop became hand) | p.115, image |
| 13 | 13 | ঝংকৃত | ঝঙ্কৃত | minor mark | p.115, image |
| 14 | 15 | মুখেই নিয়াছে | মুখেই শুনিয়াছে | severe | p.115, image |
| 15 | 17 | বস্ত্র খণ্ডাবৃত | বস্ত্র-/খণ্ডাবৃত | spacing / hyphen | p.116, image |
| 16 | 18 | বাদ্যসঙ্গীত মুখরিত | বাদ্যসঙ্গীত-/মুখরিত | spacing / hyphen | p.117, image |
| 17 | 19 | মুহূর্ত্তের স্থির | মুহূর্ত্তে স্থির | wrong reading | p.117, image |
| 18 | 19 | সম্মুখবর্তী | সম্মুখবর্ত্তী | minor mark | p.117, image |
| 19 | 19 | প্রশংসা ধ্বনিতে | প্রশংসা-/ধ্বনিতে | spacing / hyphen | p.117, image |
| 20 | 22 | উপক্রম করিল। গিরিবালা | উপক্রম করিল ; গিরিবালা | minor mark | p.118, image |
| 21 | 22 | কৃষ্ণের পরাভব | শ্রীকৃষ্ণের পরাভব | lost word, severe (শ্রী dropped) | p.118, image |
| 22 | 22 | বৌঠাকুণ | বৌঠাকুরুণ | severe (garbled address) | p.119, image |
| 23 | 23 | শষ্যার | শয্যার | wrong reading | p.119, image |
| 24 | 23 | করিতে পারে যেখানে | করিতে পারে—যেখানে | wrong reading | p.119, image |
| 25 | 24 | তার সেই | তাহার সেই | wrong reading | p.119, image |
| 26 | 27 | এমন | এমম | minor mark (print's misprint silently corrected) | p.121, image |
| 27 | 31 | গাহিয়া উঠিল না। | গাহিয়া উঠিল না— | minor mark | p.122, image |
| 28 | 35 | হুহু | হূহু | wrong reading | p.122, image |
| 29 | 35 | গেল —টবভরা | গেল—টবভরা | spacing / hyphen | p.122, image |
| 30 | 35 | গেল —গিরিবালার | গেল—গিরিবালার | spacing / hyphen | p.122, image |
| 31 | 36 | চল। —আজ | চল।—আজ | spacing / hyphen | p.123, image |
| 32 | 37 | না —তুমি | না—তুমি | spacing / hyphen | p.123, image |
| 33 | 42 | নাস্তানাবুদ | নাস্তানাবুদ্ | minor mark | p.123, image |
| 34 | 47 | করিল —কিন্তু | করিল—কিন্তু | spacing / hyphen | p.125, image |
| 35 | 49 | বাহবা | বাহাবা | wrong reading | p.125, image |
| 36 | 51 | সহ্য করতে | সহ্য করিতে | wrong reading | p.125, image |
| 37 | 60 | অজ্ঞাবজ্রপূর্ণ | অবজ্ঞাবজ্রপূর্ণ | severe | p.127, image |
| 38 | 63 | শহরের | সহরের | wrong reading | p.128, image |

## Suspects not settled

A title with any of these cannot score 100.

| ¶ | Scan page | Manuscript reads | Why it is open |
|---|---|---|---|
| 21 | 118 | সুদৃশ্য, রঙ্গমঞ্চের | the comma is too faint to settle |
| 21 | 118 | যে কেমন, দোর্দ্দণ্ড | the comma is too faint to settle |

## As printed (looks odd, matches the page; not faults)

নারীমূর্ত্তির (¶2); এই সুধাকে; সুধোকে; দাসখত / দাসখৎ; উর্দ্ধে; করিল!; অনেক খানি; আর বকিস্‌নে;; বসন্তীরঙের; the verse lines; বৌঠাক্‌রুণ; ইংরাজিতে বাঙ্গলায়; আলোকে;; জ্বলিতে; কম্পাম্বিত; উজ্জ্বল; গোপীনাথ;; অনুমান করিয়াছে; মনোরমানাটকে; নেশায় তাহার; the section heading lines.

Headings, rules and the closing book-end marker are handled as the recorded conversion rules say.
