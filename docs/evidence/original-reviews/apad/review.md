# Original-manuscript review: আপদ (apad)

**Score: 65 / 100. Not fit to publish as the text of the cited edition.**

| Part | Score | Basis |
| --- | --- | --- |
| Completeness | 36 / 40 | 4 lost words, −1 each |
| Accuracy of transcription | 13 / 40 | 46 wrong words or letters (−0.5 each), 16 spelling or printed-form differences (−0.25 each) |
| Structure and typography | 16.25 / 20 | 15 punctuation, spacing or paragraph faults, −0.25 each |

The total is rounded down. Confirmed faults: **81**. Suspects seen on the image but not settled: **9** (not deducted). Suspects not looked at on the image: **0** of those noted.

The count is a minimum. Later passes kept finding faults that the first reading had missed, so a corrected text needs a fresh proofread against the scan.

## What was reviewed

- File: `library/intake/apad/source.json`, unit `chapter-001`, 68 paragraphs. ¶ below is the paragraph's position in that unit, counted from 1, headings included.
- sha256: `608da954c282463c233ebf1cc13f56439fd38485e306e9416da0f900df5f0991`
- Cited edition: গল্প-দশক (Galpa-Dashak), Calcutta Sahitya-Jantra, 1302 BS (1895); Wikisource scan file `গল্প-দশক - রবীন্দ্রনাথ ঠাকুর.pdf`. Clearance file: `docs/evidence/publication-clearance-apad-draft.json` (status DRAFT).
- Pages compared (PDF page index, with the recorded revision):
  p70 (1505718), p71 (1505719), p72 (1505722), p73 (1505724), p74 (1505726), p75 (1505727), p76 (1505730), p77 (1505732), p78 (1615894), p79 (1662595), p80 (1505741), p81 (1956866), p82 (1505743), p83 (1516412), p84 (1516413), p85 (1738141), p86 (1505750), p87 (1781405), p88 (1662597), p89 (1505755)

## Method

1. Mechanical comparison with the wikitext of the recorded revisions: identical except that the title block is left out. The faults below therefore come from the Wikisource transcription.
2. The whole manuscript was read in Bengali, paragraph by paragraph, against the scanned page images (1280 px wide).
3. A second pass ran Bengali OCR (Tesseract, several image variants) over every page and compared it with the manuscript. Its candidates were judged on crops of the scan, never on the OCR text.
4. Every confirmed fault below was looked at again on a crop of the scan. "line crop" means the word or line was legible as cropped. Other entries say what else was done.

Limit: OCR candidates that differed only in ু/ূ, hasant or ব/য were not all sent to the image. Faults of those kinds that the reading missed may remain.

## Main points

- Four words are lost. না is missing at ¶27, ¶28 and ¶59, and each time the sentence says the opposite of the print. নব্য is missing at ¶10.
- Words are replaced by other words or nonsense, among them রাজহংস read as মাংস in the verse (¶30), টস্ টস্ as টন্ টন্ (¶51), লাঠাই as পাঠাই (¶64) and দোয়াতদানটি as দোয়াত গানটি (¶61).

## Confirmed faults

| # | ¶ | Page | Manuscript | Print | Class | Note | How verified |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 1 | p70 | ঝটপট্‌ | ঝট্‌পট্‌ | spelling or printed form |  | line crop |
| 2 | 3 | p70 | ফিরিতে পারি | ফিরিতে পারিব | wrong word or letter | tense changed | line crop |
| 3 | 5 | p70 | নৌকা মত | নৌকার মত | wrong word or letter | final র lies under an ink blot; the justified line reaches the margin | zoomed; a third letter is under the blot after কা, read as র from the sense |
| 4 | 8 | p71 | মেশে | দেশে | wrong word or letter |  | line crop |
| 5 | 10 | p71 | শাশুড়ি | শ্বাশুড়ি | spelling or printed form | first occurrence in the paragraph | line crop |
| 6 | 10 | p71 | শাশুড়ি | শ্বাশুড়ি | spelling or printed form | second occurrence in the paragraph | line crop |
| 7 | 10 | p71 | করিবেন না | করিলেন না | wrong word or letter |  | line crop |
| 8 | 10 | p71 | স্ত্রীর অন্য | স্ত্রীর জন্য | wrong word or letter |  | line crop |
| 9 | 10 | p71 | তোলান স্ত্রৈণতার | তোলা নব্য স্ত্রৈণতার | lost word | নব্য is missing | line crop |
| 10 | 10 | p71 | কঠিন পড়া | কঠিন পীড়া | wrong word or letter |  | line crop |
| 11 | 10 | p71 | উঠিল— এবং | উঠিল—এবং | punctuation or layout | space left after a dash at a print line end | line crop |
| 12 | 11 | p72 | পাইয়াছে। | পাইয়াছে! | punctuation or layout |  | line crop |
| 13 | 12 | p72 | একা আর ভাল | এক্‌লা আর ভাল | wrong word or letter |  | line crop |
| 14 | 12 | p72 | আর ঝড়ের | আজ ঝড়ের | wrong word or letter |  | line crop |
| 15 | 12 | p72 | তাই লইয়া | তাহাই লইয়া | wrong word or letter |  | line crop |
| 16 | 13 | p72 | সমকক্ষভাবে যুদ্ধ | সমকক্ষভাবে দ্বন্দ্বযুদ্ধ | wrong word or letter |  | line crop |
| 17 | 19 | p73 | কছিলেন | করিলেন | wrong word or letter |  | line crop |
| 18 | 19 | p73 | হইল তাল | হইল ভাল | wrong word or letter |  | line crop |
| 19 | 19 | p74 | শাশুড়িও | শ্বাশুড়িও | spelling or printed form |  | line crop |
| 20 | 22 | p74 | নুতন ধূতি | নূতন ধূতি | spelling or printed form |  | line crop |
| 21 | 22 | p75 | শাশুড়ি এক একদিন | শ্বাশুড়ি এক একদিন | spelling or printed form |  | line crop |
| 22 | 22 | p75 | চিরাভ্যস্ত | চির্রাভ্যস্ত (reph printed over রা) | spelling or printed form | print misprint silently corrected | line crop |
| 23 | 24 | p75 | বলা কঠিন। | বলা কঠিন; | punctuation or layout |  | line crop |
| 24 | 25 | p76 | চোরের মত | চোদ্দর মত | wrong word or letter |  | line crop |
| 25 | 25 | p76 | যাত্রার ফলে তা’ | যাত্রার দলের তা’ | wrong word or letter |  | line crop |
| 26 | 26 | p76 | কঝিতে করিতে | করিতে করিতে | wrong word or letter |  | line crop |
| 27 | 27 | p77 | চোখে পড়িল, কিন্তু | চোখে পড়িল না, কিন্তু | lost word | না is missing; the sense is reversed | line crop |
| 28 | 27 | p77 | আজকাল তাকে | আজকাল তাহাকে | wrong word or letter |  | line crop |
| 29 | 27 | p77 | যাত্রায় অনুকরণ | যাত্রার অনুকরণ | wrong word or letter |  | line crop |
| 30 | 27 | p77 | যাত্রায় দলের | যাত্রার দলের | wrong word or letter |  | line crop |
| 31 | 27 | p77 | ছোকরায় অপেক্ষা | ছোকরার অপেক্ষা | wrong word or letter |  | line crop |
| 32 | 27 | p77 | মনে সইত না | মনে লইত না | wrong word or letter |  | line crop |
| 33 | 28 | p77 | সংকল্প করি। | সংকল্প করিল। | wrong word or letter |  | line crop |
| 34 | 28 | p77 | দেখিতে পারিত | দেখিতে পারিত না | lost word | না is missing; the sense is reversed | line crop |
| 35 | 28 | p77 | রক্ষা কমিয়া | রক্ষা করিয়া | wrong word or letter |  | line crop |
| 36 | 28 | p77 | চাঁপাতলায় গাছের | চাঁপাতলার গাছের | wrong word or letter |  | line crop |
| 37 | 28 | p78 | করিতে পারি না | করিতে পারিত না | wrong word or letter |  | line crop |
| 38 | 29 | p78 | অত্যন্ত গানগুলো | অভ্যস্ত গানগুলো | wrong word or letter |  | line crop |
| 39 | 29 | p78 | চাঞ্চল্য সার করে | চাঞ্চল্য সঞ্চার করে | wrong word or letter |  | line crop |
| 40 | 29 | p78 | তাহার অর্থ নীলকান্তের | তাহার অর্থও নীলকান্তের | wrong word or letter |  | line crop |
| 41 | 29 | p78 | গাহিত– | গাহিত— | punctuation or layout | en dash for the printed em dash | line crop |
| 42 | 30 | p78 | ওরে মাংস | ওরে রাজহংস | wrong word or letter | verse | line crop |
| 43 | 30 | p78 | রাজকন্যার প্রাণসংশয় | রাজকন্যের প্রাণসংশয় | wrong word or letter | verse | line crop |
| 44 | 30 | p78 | হলি রে,– | হলি রে,— | punctuation or layout | en dash for the printed em dash (verse) | line crop |
| 45 | 30 | p78 | করিলি রে,– | করিলি রে,— | punctuation or layout | en dash for the printed em dash (verse) | line crop |
| 46 | 31 | p78 | নুতন চেহারা | নূতন চেহারা | spelling or printed form |  | line crop |
| 47 | 31 | p79 | কথা শশানে | কথা শোনে | wrong word or letter |  | line crop |
| 48 | 31 | p79 | যাত্রায় দলের ছেলেটি | যাত্রার দলের ছেলেটি | wrong word or letter |  | line crop |
| 49 | 31 | p79 | যাত্রায় দলের নীলকান্ত | যাত্রার দলের নীলকান্ত | wrong word or letter |  | line crop |
| 50 | 32 | p80 | চোখ টিপিয়া বলেন | চোখ টিপিয়া ধরেন | wrong word or letter |  | line crop |
| 51 | 32 | p80 | কখনও তাহার জামার | কখনো তাহার জামার | spelling or printed form |  | line crop |
| 52 | 33 | p80 | তায় সেই | তাহার সেই | wrong word or letter |  | line crop |
| 53 | 33 | p80 | পোষা দিল কুকুরটাকে | পোষা দিশী কুকুরটাকে | wrong word or letter |  | line crop |
| 54 | 34 | p81 | তবে উঠিত, কিন্তু | তবে উঠিত,—কিন্তু | punctuation or layout | dash lost | line crop |
| 55 | 34 | p81 | উঠিয়া পড়িত বাষ্পরুদ্ধ | উঠিয়া পড়িত; বাষ্পরুদ্ধ | punctuation or layout | semicolon lost | line crop |
| 56 | 34 | p81 | বারবার | বারম্বার | spelling or printed form | ম্ব clearly printed | zoomed |
| 57 | 37 | p82 | সোপালে | সোপানে | wrong word or letter |  | line crop |
| 58 | 37 | p82 | লইত— সতীশ | লইত—সতীশ | punctuation or layout | space left after a dash | line crop |
| 59 | 38 | p83 | গা না!- | গা না!— | punctuation or layout | hyphen for the printed em dash | line crop |
| 60 | 39 | p83 | সঙ্গে যাবে | সঙ্গে যাইবে | wrong word or letter |  | line crop |
| 61 | 43 | p84 | পূনর্মূষিক | পুনর্মূষিক | spelling or printed form |  | line crop |
| 62 | 45 | p84 | জর্ম্মন | জর্ম্মন্ | spelling or printed form |  | line crop |
| 63 | 45 | p85 | বাগযুদ্ধ | বাগ্‌যুদ্ধ | spelling or printed form |  | line crop |
| 64 | 46 | p85 | সকাল বেলায় | সকাল-বেলায় | punctuation or layout | hyphen lost | line crop |
| 65 | 48 | p85 | রেখেছিস, | রেখেছিস্, | spelling or printed form |  | line crop |
| 66 | 49 | p85 | মা্র | মার | wrong word or letter | stray virama | line crop |
| 67 | 49 | p85 | সমুখে | সম্মুখে | wrong word or letter |  | zoomed; same conjunct as সম্মুখে on pp. 37, 75, 92 |
| 68 | 49 | p86 | বিড়াল শাবকের | বিড়াল-শাবকের | punctuation or layout | hyphen lost | line crop |
| 69 | 50 | p86 | বলিলেন-নীলু | বলিলেন—নীলু | punctuation or layout | hyphen for the printed em dash | line crop |
| 70 | 50 | p86 | মৃদুমিষ্ট স্বরে | মৃদুমিষ্ট-স্বরে | punctuation or layout | hyphen lost | line crop |
| 71 | 50 | p86 | বলবে | বল্‌বে | spelling or printed form |  | line crop |
| 72 | 51 | p86 | টন্ টন্ | টস্ টস্ | wrong word or letter |  | line crop |
| 73 | 57 | p86 | কোন রূপ | কোনরূপ | punctuation or layout | word split | line crop |
| 74 | 59 | p87 | নীলকান্তকে বলিয়া | নীলকান্তকে না বলিয়া | lost word | না is missing; the sense is reversed | line crop |
| 75 | 59 | p87 | তাহার ইচ্ছা | তাঁহার ইচ্ছা | wrong word or letter | honorific changes who is meant | line crop |
| 76 | 60 | p87 | কাটবার | কাটিবার | wrong word or letter |  | line crop |
| 77 | 60 | p87 | পারিলেন | পারিলের্ন | spelling or printed form | printer put a reph-shaped mark over ন; silently removed | zoomed |
| 78 | 61 | p87 | দোয়াত গানটি | দোয়াতদানটি | wrong word or letter |  | line crop |
| 79 | 63 | p88 | লোভ পড়িয়া | লোভে পড়িয়া | wrong word or letter |  | line crop |
| 80 | 63 | p88 | বলিরে | বলিবে | wrong word or letter |  | line crop |
| 81 | 64 | p88 | পাঠাই | লাঠাই | wrong word or letter |  | line crop |

## Seen but not settled

Each was looked at on the image and the image does not decide it. None is deducted, and each needs a better scan or a paper copy.

| ¶ | Page | Manuscript | Possible print reading | Note |
| --- | --- | --- | --- | --- |
| 10 | p72 | সে সকল কথায় | কথায় or কথার | the last letter cannot be told apart at the scan resolution |
| 31 | p79 | নব নব | নব নব or নব মব | the letter has a ম shape on the scan where the sense needs ন (a wrong sort, or an inked ন); the image does not settle it |
| 36 | p82 | আমি যে সতীশ | an ink blot covers the line end after যে (perhaps যেন) |  |
| 53 | p86 | করেনি | করেনি or করেমি | the letter has a ম shape on the scan where the sense needs ন (a wrong sort, or an inked ন); the image does not settle it |
| 55 | p86 | বলিলেন, না | না or মা | the letter has a ম shape on the scan where the sense needs ন (a wrong sort, or an inked ন); the image does not settle it |
| 56 | p86 | কহিলেন | কহিলেন or কহিলেম | the letter has a ম shape on the scan where the sense needs ন (a wrong sort, or an inked ন); the image does not settle it |
| 61 | p87 | নীচে | নীচে or মীচে | the letter has a ম shape on the scan where the sense needs ন (a wrong sort, or an inked ন); the image does not settle it |
| 63 | p88 | নহে | নহে or মহে | the letter has a ম shape on the scan where the sense needs ন (a wrong sort, or an inked ন); the image does not settle it |
| 63 | p88 | করিয়াছেন | করিয়াছেন or করিয়াছেম | the letter has a ম shape on the scan where the sense needs ন (a wrong sort, or an inked ন); the image does not settle it |

## As printed (not faults)

These looked suspect, and the image shows the manuscript matches the print. Numbers are ¶.

[5] ডুবি হইবার; [10] রায়ুপরিবর্ত্তনের; [14] and [17] নৌকা ডুবি; [22] রাথিয়া; [25] তা’ লাগিয়া; [31] উজ্জল; [34] বক্ষ ব্যথিত; [38] হলরে; [39] লাগিল্‌; [40] শ্বাশুড়ি; [48] করে’; [49] দোয়াৎ; [60] গোচ্ছা, লাঠাই; [65] নীলকণ্ঠের; [67] দোয়াৎটি. The four verse lines and the paragraph breaks match.
