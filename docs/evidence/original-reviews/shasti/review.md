# Original-manuscript review: শাস্তি (shasti)

**Score: 88 / 100. Not fit to publish as the text of the cited edition.**

| Part | Score | Basis |
| --- | --- | --- |
| Completeness | 40 / 40 | 0 lost words, −1 each |
| Accuracy of transcription | 30.25 / 40 | 13 wrong words or letters (−0.5 each), 13 spelling or printed-form differences (−0.25 each) |
| Structure and typography | 18 / 20 | 8 punctuation, spacing or paragraph faults, −0.25 each |

The total is rounded down. Confirmed faults: **34**. Suspects seen on the image but not settled: **0** (not deducted). Suspects not looked at on the image: **0** of those noted.

The count is a minimum. Later passes kept finding faults that the first reading had missed, so a corrected text needs a fresh proofread against the scan.

## What was reviewed

- File: `library/intake/shasti/source.json`, unit `chapter-001`, 99 paragraphs. ¶ below is the paragraph's position in that unit, counted from 1, headings included.
- sha256: `4700bc9c48c3e21dad0403a3328beb9ac6d8bc209663d0469fadfe5c04a92e43`
- Cited edition: কথা-চতুষ্টয় (Katha-Chatushtay), 1301 BS (1894); Wikisource scan file `কথা-চতুষ্টয় - রবীন্দ্রনাথ ঠাকুর.pdf`. Clearance file: `docs/evidence/publication-clearance-shasti-draft.json` (status DRAFT).
- Pages compared (PDF page index, with the recorded revision):
  p29 (1962705), p30 (1415615), p31 (1415616), p32 (1415617), p33 (1841367), p34 (1415619), p35 (1415620), p36 (1415621), p37 (1415622), p38 (1415623), p39 (1615832), p40 (1415625), p41 (1415626), p42 (1417009), p43 (1415628), p44 (1415629), p45 (1415631), p46 (1841368), p47 (1504913), p48 (1415633)

## Method

1. Mechanical comparison with the wikitext of the recorded revisions: identical except that the title block is left out. The faults below therefore come from the Wikisource transcription.
2. The whole manuscript was read in Bengali, paragraph by paragraph, against the scanned page images (1280 px wide).
3. A second pass ran Bengali OCR (Tesseract, several image variants) over every page and compared it with the manuscript. Its candidates were judged on crops of the scan, never on the OCR text.
4. Every confirmed fault below was looked at again on a crop of the scan. "line crop" means the word or line was legible as cropped. Other entries say what else was done.

Limit: OCR candidates that differed only in ু/ূ, hasant or ব/য were not all sent to the image. Faults of those kinds that the reading missed may remain.

## Main points

- No word is lost.
- Readings that change the meaning include পদ্মা (the river) read as পদ্ম (¶7), শান্তি (peace) as শাস্তি (punishment) (¶15) and চন্দরা, the heroine's name, as চন্দর (¶56). কঠিল (¶25), ছুটয়া (¶28) and দারোগ (¶67) are broken words.

## Confirmed faults

| # | ¶ | Page | Manuscript | Print | Class | Note | How verified |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 2 | p29 | নিয়মের কোনরূপ | নিয়মের কোন্‌রূপ | spelling or printed form |  | line crop |
| 2 | 6 | p30 | গুম্‌ট | গুমট্‌ | spelling or printed form | virama on the wrong letter | line crop |
| 3 | 7 | p30 | বর্ষার পদ্ম | বর্ষার পদ্মা | wrong word or letter |  | line crop |
| 4 | 9 | p31 | আছে —আজিকার | আছে;—আজিকার | punctuation or layout | semicolon lost | line crop |
| 5 | 9 | p32 | গুম্‌ট | গুমট্‌ | spelling or printed form | virama on the wrong letter | line crop |
| 6 | 15 | p33 | পরিপূর্ণ শাস্তি | পরিপূর্ণ শান্তি | wrong word or letter | the sense changes (punishment for peace) | line crop |
| 7 | 22 | p34 | চক্রবর্তী | চক্রবর্ত্তী | spelling or printed form |  | line crop |
| 8 | 22 | p34 | কেন রে। | কেন রে! | punctuation or layout |  | line crop |
| 9 | 23 | p34 | ফেলিল— “ | ফেলিল—“ | punctuation or layout | space left after a dash at a print line end | line crop |
| 10 | 25 | p35 | কঠিল | কহিল | wrong word or letter |  | line crop |
| 11 | 28 | p35 | ছুটয়া | ছুটিয়া | wrong word or letter |  | line crop |
| 12 | 28 | p35 | যা— বল্‌গে | যা—বল্‌গে | punctuation or layout | space left after a dash at a print line end | line crop |
| 13 | 28 | p35 | না বলিয়া স্ত্রীর | না রলিয়া স্ত্রীর | spelling or printed form | print misprint (র for ব) silently corrected | line crop |
| 14 | 31 | p36 | রাগরাগি | রাগারাগি | wrong word or letter |  | line crop |
| 15 | 35 | p37 | তাই কর, | তাই কর্, | spelling or printed form |  | line crop |
| 16 | 36 | p37 | কৌতূক | কৌতুক | spelling or printed form |  | line crop |
| 17 | 39 | p38 | নিয়ে লাফাইয়া | নিম্নে লাফাইয়া | wrong word or letter |  | line crop |
| 18 | 41 | p39 | ঘটবার | ঘটিবার | wrong word or letter | ি compared with the ট of ঘটনা beside it | compared with ট in ঘটনা on the same line |
| 19 | 42 | p40 | ভৎসনা | ভর্ৎসনা | wrong word or letter |  | line crop |
| 20 | 42 | p40 | ও কোন দিন | ও কোন্‌ দিন | spelling or printed form |  | line crop |
| 21 | 49 | p41 | চঞ্চল যুবতী | চঞ্চলা যুবতী | wrong word or letter |  | line crop |
| 22 | 49 | p41 | পারি — | পারি!— | punctuation or layout | exclamation mark lost, space added | line crop |
| 23 | 49 | p41 | আমি নিশ্চিন্ত | আনি নিশ্চিন্ত | spelling or printed form | printer's error for আমি, silently corrected | line crop |
| 24 | 55 | p42 | বটি | বঁটি | wrong word or letter |  | line crop |
| 25 | 56 | p42 | চন্দর কহিল | চন্দরা কহিল | wrong word or letter |  | line crop |
| 26 | 65 | p43 | অবাক | অবাক্ | spelling or printed form |  | line crop |
| 27 | 67 | p43 | দারোগ | দারোগা | wrong word or letter | second or later occurrence without the final vowel | line crop |
| 28 | 68 | p43 | করিলাম-আমার | করিলাম—আমার | punctuation or layout | hyphen for the printed em dash | line crop |
| 29 | 69 | p43 | পোষ্টঅফিস | পোষ্টআফিস | spelling or printed form |  | line crop |
| 30 | 70 | p44 | ডেপুটি | ডেপুট | spelling or printed form | print misprint silently corrected | line crop |
| 31 | 71 | p44 | উছ্বাস | উচ্ছ্বাস | wrong word or letter |  | line crop |
| 32 | 73 | p45 | ওরে বাপরে | ওরে বাপ্‌রে | spelling or printed form |  | line crop |
| 33 | 76 | p46 | ডাকিতেছে— তাহাদের | ডাকিতেছে—তাহাদের | punctuation or layout | space left after a dash at a print line end | line crop |
| 34 | 81 | p46 | হয় না!। | হয় না! | punctuation or layout | extra danda | line crop |

## Seen but not settled

None.

## As printed (not faults)

These looked suspect, and the image shows the manuscript matches the print. Numbers are ¶.

[2] কুরিদের; [3] প্রতিবেশিদের; [8] পাট খাটিতে, কাছারি-ঘরে চাল; [12] প্রজ্জ্বলিত (stacked জ্জ্ব confirmed); [13] কি বল্লি!; [32] হুহুঃ; [36] চন্দ্রার; [37] মাগিয়া; [41] ব্যাখ্যা, পূর্ব্বে হইতে; [55] বলিস; [70] কোন রূপ; [71] হজুর; [76] মকদ্দামার; [95] বাহা হউক (ব printed for য, kept by the manuscript). The dot over দুখিরাম in [2] is a speck. The three section headings and the paragraph breaks match.
