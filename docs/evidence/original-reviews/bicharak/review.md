# Original-manuscript review: বিচারক (bicharak)

**Score: 89 / 100. Not fit to publish as the text of the cited edition.**

| Part | Score | Basis |
| --- | --- | --- |
| Completeness | 40 / 40 | 0 lost words, −1 each |
| Accuracy of transcription | 32 / 40 | 10 wrong words or letters (−0.5 each), 12 spelling or printed-form differences (−0.25 each) |
| Structure and typography | 17.75 / 20 | 9 punctuation, spacing or paragraph faults, −0.25 each |

The total is rounded down. Confirmed faults: **31**. Suspects seen on the image but not settled: **8** (not deducted). Suspects not looked at on the image: **0** of those noted.

The count is a minimum. Later passes kept finding faults that the first reading had missed, so a corrected text needs a fresh proofread against the scan.

## What was reviewed

- File: `library/intake/bicharak/source.json`, unit `chapter-001`, 39 paragraphs. ¶ below is the paragraph's position in that unit, counted from 1, headings included.
- sha256: `605628ac1392764be43837c63840f5dc1c78794c59dd7d90bf1a2c3c89835b6a`
- Cited source: গল্প-দশক (Galpa-Dashak), Calcutta Sahitya-Jantra, 1302 BS (1895); Wikisource scan file `গল্প-দশক - রবীন্দ্রনাথ ঠাকুর.pdf`. The manifest cites the story page গল্প-দশক/বিচারক, oldid 1624865, and derives the text from legacy publication `book-5704b31005`. `docs/evidence/publication-clearance-20261123.json` records no page revisions and no scan list.
- Pages compared (PDF page index, with the latest page revision, each older than 23 November 2026; all marked quality 4):
  p33 (1956864), p34 (1505674), p35 (1473412), p36 (1505676), p37 (1473414), p38 (1516399), p39 (1505680), p40 (1505681), p41 (1473418), p42 (1516401), p43 (1473420), p44 (1662588), p45 (1773610), p46 (1473423)

## Method

1. Mechanical comparison with the wikitext of those pages: identical except that the title line বিচারক। is left out and two blocks are merged in ¶5.
2. The whole manuscript was read in Bengali, paragraph by paragraph, against the scanned page images (1280 px wide).
3. A second pass ran Bengali OCR (Tesseract, several image variants) over every page and compared it with the manuscript. Its candidates were judged on crops of the scan, never on the OCR text.
4. Every confirmed fault below was looked at again on a crop of the scan. "line crop" means the word or line was legible as cropped. Other entries say what else was done.

Limit: OCR candidates that differed only in ু/ূ, hasant or ব/য were not all sent to the image. Faults of those kinds that the reading missed may remain.

## Main points

- No word is lost.
- Readings that change the meaning include প্রীতি read as প্রতি (¶3), কেশবিন্যাসে as কেশবিদ্যাসে (¶12), সুখরঙ্গভূমিতে as সুখবঙ্গভূমিতে (¶16) and তখন as তথ্য (¶38).
- This title could not score 100 even with a clean text: no page revisions or scan list are recorded for it.

## Confirmed faults

| # | ¶ | Page | Manuscript | Print | Class | Note | How verified |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 3 | p33 | তথন | তখন | wrong word or letter |  | line crop |
| 2 | 3 | p34 | যাহা কিছু পাই | বাহা কিছু পাই | spelling or printed form | print misprint (ব for য) silently corrected | line crop |
| 3 | 3 | p34 | যাহার বঞ্চনা | যাহারা বঞ্চনা | wrong word or letter |  | line crop |
| 4 | 3 | p34 | প্রতিপরিবেষ্টনের | প্রীতিপরিবেষ্টনের | wrong word or letter |  | line crop |
| 5 | 3 | p34 | গৃহপ্রত্যাবর্ত্তনের অন্য | গৃহপ্রত্যাবর্ত্তনের জন্য | wrong word or letter |  | line crop |
| 6 | 3 | p34 | প্রজ্জ্বলিত | প্রজ্বলিত | spelling or printed form | single জ্ব; compared with জ্বালায় on the same leaf set | line crop |
| 7 | 4 | p34 | করিয়াছে,— বাড়ীভাড়া | করিয়াছে,—বাড়ীভাড়া | punctuation or layout | space left after a dash at a page end | line crop |
| 8 | 4 | p35 | নাই;— যখন | নাই;—যখন | punctuation or layout | space left after a dash at a line end | line crop |
| 9 | 4 | p35 | ঝাঁটাহন্তে | ঝাঁটাহস্তে | wrong word or letter |  | line crop |
| 10 | 5 | p35 | লাগিল। তখন | লাগিল। / তখন (new paragraph) | punctuation or layout | two printed paragraphs merged into one | line crop |
| 11 | 5 | p36 | কুপের | কূপের | spelling or printed form |  | line crop |
| 12 | 7 | p36 | হাঁসপাতালে | হাঁসপ্যাতালে | spelling or printed form | য-ফলা printed on প | line crop |
| 13 | 12 | p37 | কলেজে | কালেজে | spelling or printed form |  | line crop |
| 14 | 12 | p37 | সেকেণ্ড-ইয়ারে | সেকেণ্ড্‌-ইয়ারে | spelling or printed form |  | line crop |
| 15 | 12 | p37 | শ্মশ্রূর | শ্মশ্রুর | spelling or printed form |  | line crop |
| 16 | 12 | p37 | কেশবিদ্যাসে | কেশবিন্যাসে | wrong word or letter |  | line crop |
| 17 | 12 | p37 | উনবিংশ | ঊনবিংশ | spelling or printed form |  | line crop |
| 18 | 12 | p37 | বেশভূষায় | বেশ্‌ভূষায় | spelling or printed form |  | line crop |
| 19 | 14 | p37 | দুরে | দূরে | spelling or printed form |  | line crop |
| 20 | 14 | p38 | লৌহকঠিন,— সুখে | লৌহকঠিন,—সুখে | punctuation or layout | space left after a dash at a line end | line crop |
| 21 | 15 | p38 | নাইট্‌ স্কুলে | নাইট্‌-স্কুলে (hyphen at the line end, no space) | punctuation or layout | space added at a line-end hyphen | line crop |
| 22 | 16 | p39 | ফেরিওয়ালার, | ফেরিওয়ালারা, | wrong word or letter |  | line crop |
| 23 | 16 | p39 | সুখবঙ্গভূমিতে | সুখরঙ্গভূমিতে | wrong word or letter |  | line crop |
| 24 | 17 | p39 | উহাকৈ | উহাকে | wrong word or letter |  | zoomed; compared with true ৈ on pp. 35–38 |
| 25 | 18 | p39 | নর্তকীর | নর্ত্তকীর | spelling or printed form |  | line crop |
| 26 | 21 | p41 | এক দিন | এক-/দিন (hyphenated across the line, one word) | punctuation or layout | space added at a line-end hyphen | line crop |
| 27 | 24 | p42 | লাগিল, —বুঝিতে | লাগিল,—বুঝিতে | punctuation or layout | space left before a dash at a line end | line crop |
| 28 | 30 | p44 | মরুদগণের | মরুদ্গণের | spelling or printed form | দ্গ is printed as a conjunct | line crop |
| 29 | 33 | p45 | কহিল-ওগো | কহিল—ওগো | punctuation or layout | hyphen for the printed em dash | line crop |
| 30 | 34 | p45 | ছিল-দৈবাৎ | ছিল—দৈবাৎ | punctuation or layout | hyphen for the printed em dash | line crop |
| 31 | 38 | p46 | তথ্য মোহিত | তখন মোহিত | wrong word or letter |  | line crop |

## Seen but not settled

Each was looked at on the image and the image does not decide it. None is deducted, and each needs a better scan or a paper copy.

| ¶ | Page | Manuscript | Possible print reading | Note |
| --- | --- | --- | --- | --- |
| 4 | p35 | ঘনীভূত্‌ | a detached virama-shaped stroke: hasant or stray mark | manuscript keeps it |
| 5 | p36 | নিকটবর্ত্তী | নিকটবর্ত্তী or মিকটবর্ত্তী | the letter has a ম shape on the scan where the sense needs ন (a wrong sort, or an inked ন); the image does not settle it |
| 12 | p37 | ছিল না | না or মা | the letter has a ম shape on the scan where the sense needs ন (a wrong sort, or an inked ন); the image does not settle it |
| 18 | p39 | এক একদিন | a detached virama-shaped stroke under ন: একদিন্ or একদিন | manuscript omits it |
| 19 | p39 | নহে | নহে or মহে | the letter has a ম shape on the scan where the sense needs ন (a wrong sort, or an inked ন); the image does not settle it |
| 19 | p40 | প্রমোদ প্রবাহের | a small mark at the line end: hyphen or speck |  |
| 24 | p42 | সম্মুখে না, | a round baseline dot with no comma tail: comma or speck | manuscript has a comma |
| 27 | p43 | আকণ্ঠ,পঙ্কের | a round baseline dot with no comma tail: comma or speck | manuscript has a comma |

## As printed (not faults)

These looked suspect, and the image shows the manuscript matches the print. Numbers are ¶.

[3] যাহারা ত্যাগ, সুনিশ্চিত, উদ্‌ভ্রান্ত, জন্য শয্যা; [13] পনরয় পড়িবে; [14] এমন তীরের উপরে উঠিয়া হয় না, বিকশিত হইয়া ছিল; [18] উজ্জ্বল; [25] হইবে,আর; [31] দুই এক দিন; [37] হটাৎ; [39] তাঁহারসম্মুখে (the print breaks তাঁহার-/সম্মুখে with a hyphen at a line end, and the manuscript joins it as the print does). The three section headings match.
