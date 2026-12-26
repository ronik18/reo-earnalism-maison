# Original-manuscript review: ঠাকুর্দ্দা (thakurda)

**Score: 80 / 100. Not fit to publish as the text of the cited edition.**

| Part | Score | Basis |
|---|---|---|
| Completeness (40) | 39 | −1 per printed word lost or unprinted word added (1) |
| Accuracy of transcription (40) | 24.75 | −1.5 per severe fault (7), −0.5 per wrong reading (6), −0.25 per minor mark (7), floor 0 |
| Structure and typography (20) | 16.5 | −0.5 per spacing, dash or hyphen fault (7), −2 per lost section break (0) |

Total rounded down. Confirmed faults: **27**. Suspects seen on the image but not settled: **1**.

## What was reviewed

- `library/intake/thakurda/source.json`, sha256 `4ac1dc2115c3964e55e1644c8309fdc20c3ff0ddcc86b5d4a47a41f20d0b6833` (57 paragraphs, single unit chapter-001).
- Printed edition cited: গল্প-দশক (1895), Bengali Wikisource scan pages 129–146 (18 pages; printed page = scan page − 8).
- Page revisions fetched (scan page:revision): 129:1773614, 130:1505820, 131:1505822, 132:1662603, 133:1505825, 134:1505827, 135:1505829, 136:1505830, 137:1794732, 138:1619515, 139:1505836, 140:1738143, 141:1773615, 142:1662604, 143:1505844, 144:1505846, 145:1505847, 146:1473470.

## Method

1. The manuscript was compared mechanically with those revisions. They match apart from the omitted story title, the verse markup and rejoined page-end hyphens. The faults below are therefore already in the Wikisource transcription, or come from line or page rejoins.
2. The whole manuscript was read in Bengali, paragraph by paragraph.
3. Every page was read on its scan image (Wikimedia Commons, 1280 px; some words also at 1920 px). Only the image decided.
4. Every page was also run through Bengali OCR (Tesseract) and the result diffed against the manuscript. Each plausible difference was checked on the image. This found faults that reading had missed.
5. Every তাহা / তাঁহা word that the OCR could locate was compared on magnified crops.
6. Not swept word by word: the ু / ূ signs and the hasanta, which this type and OCR make hard to tell apart. Treat the fault count as a minimum.

## Main points

- The suspected lost না in ¶56 is confirmed: the print reads আমি জানতুম না ভাই, so the manuscript says the opposite of the book.
- Other severe readings: করিয়া হবে for করিয়া তবে (¶10), নানা ছলে for নানা ছন্দে (¶31), অসম্ভব for অসম্ভবতা (¶39), নয়নজাড়ের for নয়নজোড়ের (¶44).
- Headings, the verse in ¶29 and paragraphing match the print. The printed rules are decorative.

## Confirmed faults

All are in chapter-001. `¶` is the 1-based paragraph number. `/` marks a printed line break. “Image” means read on that scan page against the manuscript.

| # | ¶ | Manuscript reads | Print reads | Kind | Verified (scan page) |
|---|---|---|---|---|---|
| 1 | 2 | জমিদারের এককালে | জমিদারেরা এককালে | wrong reading | p.129, image |
| 2 | 4 | অল্পকালে | অল্পকালের | wrong reading | p.129, image |
| 3 | 7 | করিয়াছিলেন। তিনি | করিয়াছিলেন; তিনি | minor mark | p.130, image |
| 4 | 8 | পিরামি্ড্‌ | পিরামিড্‌ (the manuscript has a stray hasanta) | severe | p.131, image |
| 5 | 8 | নির্মাণ | নির্ম্মাণ | minor mark | p.131, image |
| 6 | 10 | করিয়া হবে | করিয়া তবে | severe | p.132, image |
| 7 | 10 | শুনে ছিলুম | শুনেছিলুম (printed শুনে-/ছিলুম) | spacing / dash / hyphen | p.132, image |
| 8 | 20 | সুবিধে হচ্ছে না | সুবিধে হচ্চে না | wrong reading | p.134, image, magnified (flagged by OCR difference) |
| 9 | 20 | না— অবশেষে | না—অবশেষে | spacing / dash / hyphen | p.135, image |
| 10 | 22 | সর্বাপেক্ষা | সর্ব্বাপেক্ষা | minor mark | p.135, image |
| 11 | 22 | কীর্ত্তি কলাপ | কীর্ত্তিকলাপ | spacing / dash / hyphen | p.136, image |
| 12 | 27 | নাই-এই | নাই—এই | spacing / dash / hyphen | p.137, image, magnified |
| 13 | 31 | নানা ছলে | নানা ছন্দে | severe | p.138, image, magnified |
| 14 | 34 | পর্যন্ত | পর্য্যন্ত | minor mark | p.139, image, magnified |
| 15 | 38 | বলিলাম-ঠাকুর্দ্দা | বলিলাম—ঠাকুর্দ্দা | spacing / dash / hyphen | p.140, image |
| 16 | 39 | কথাটার অসম্ভব বুঝিতে | কথাটার অসম্ভবতা বুঝিতে | severe | p.140, image |
| 17 | 41 | মধ্যাহ্ন পাড়ার | মধ্যাহ্নে পাড়ার | wrong reading | p.141, image, magnified |
| 18 | 42 | গণেশটিকেও তাহার | গণেশটিকেও তাঁহার | wrong reading | p.141, image, magnified |
| 19 | 42 | ঠিক ঠাক | ঠিক-ঠাক (hyphen at the line end) | spacing / dash / hyphen | p.141, image |
| 20 | 44 | নয়নজাড়ের | নয়নজোড়ের | severe | p.142, image |
| 21 | 45 | চেষ্টায় টুপি | চেষ্টার টুপি (the print's own reading) | wrong reading | p.142, image |
| 22 | 48 | কঁদিয়া | কাঁদিয়া | severe | p.143, image |
| 23 | 49 | হিংস্রমুর্ত্তি | হিংস্রমূর্ত্তি (ূ sign, compared with মূ and মু elsewhere) | minor mark | p.143, image, magnified |
| 24 | 51 | প্রবেশ করিলাম-ইচ্ছা | প্রবেশ করিলাম—ইচ্ছা | spacing / dash / hyphen | p.144, image, magnified |
| 25 | 53 | চুপ করিয়া | চুপ্‌ করিয়া | minor mark | p.145, image |
| 26 | 55 | বংশমর্যাদার | বংশমর্য্যাদার | minor mark | p.145, image |
| 27 | 56 | আমি জানতুম ভাই | আমি জানতুম না ভাই (lost না; the sentence says the opposite) | severe, word lost or added | p.146, image |

## Seen but not settled

- ¶4, p.129: the manuscript reads ধুমধামেই. The sign under the first ধ is heavily inked and looks like ূ (ধূমধামেই) rather than ু, even at 1920 px. It is not counted as a fault.

## As printed (not faults)

These look unusual, but the manuscript matches the image.

- ¶10 জ্বর (p.132).
- ¶21 সৌহার্দ্দ্যবশতঃ (p.135).
- ¶23 তাহা ঠিক সত্য, though it reads oddly (p.136).
- ¶42 সাহেব আয়া! (the OCR misread it; p.141).
- ¶43 উর্দ্দুভাষায় (p.141).
- ¶44 হজুর (p.142).
- ¶46: the second আসরফির has no hasanta in the print either (p.142).
