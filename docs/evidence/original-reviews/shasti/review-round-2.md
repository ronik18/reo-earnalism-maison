# Second review of the corrected original: শাস্তি (shasti)

**Score: 99 / 100. Not 100: see the differences below.**

| Part | Score | Basis |
| --- | --- | --- |
| Completeness | 40 / 40 | no lost words found |
| Accuracy of transcription | 39.5 / 40 | 2 printed-form differences, −0.25 each |
| Structure and typography | 19.75 / 20 | 1 punctuation fault, −0.25 |

The total is rounded down.

- Reviewed: `library/intake/shasti/source.json`, sha256 `ec37220d9e602c9a074ebe7138512fd1de9b67714af315ada308c5b097160649`.
- Pages checked: p29–p48 (PDF page index; every page). Images: Commons scan thumbnails, 1920 px for p35, 36, 38, 39, 41, 42, 44, 47, 48 and 1280 px for the rest (the native page is about 1359 px; a 1920 px fetch was rate-limited).

## Remaining differences

| ¶ | Manuscript reads | Print reads | Scan page | Deduction |
| --- | --- | --- | --- | --- |
| 9 | মধ্যাহ্নে | মধ্যাহ্ণে (knot-below sort) | p31 | printed form −0.25 |
| 9 | সায়াহ্নের | সায়াহ্ণের (same sort) | p31 | printed form −0.25 |
| 27 | এখন, আমার | এখন আমার (the mark is not a comma; see below) | p35 | punctuation −0.25 |

## Unsettled

None left open. ¶27 was a judgement call, and it is the least certain row above.

The mark after এখন in "দাদা ঠাকুর, এখন, আমার" (p35) is a short slanted wedge with no head, ending on the baseline. This fount's comma has a round head and a tail below the baseline. The wedge looks like the spacing-material mark in the blank space after "আটক নাই।" on p39. It stands 8 px after ন, at the far edge of the 1–8 px range (median 2) of the commas measured on these pages. The gap from ন to আমার (38 px) is about one word space for that line. I decide on the shape: it is not a comma. Against that, the mark has a comma's width, and the sense would allow a comma. The first review and the correction kept the comma.

## Earlier items

- First review fault 30, ¶70, p44 (ডেপুটি → ডেপুট): disagree, as the correction did. A faint broken ি is visible; the manuscript's ডেপুটি is right.
- Correction's new fixes A (¶49 ঈর্ষ্যা), B (¶55 তাহাও) and C (¶95 যাহা হউক) match the print. For C, the letter has য's two enclosed counters, like the যে just before it, not ব.
- Kept misprints ¶28 "না রলিয়া" and ¶49 "আনি নিশ্চিন্ত" are as printed.
- Missed by the first review and the correction: the three rows above.

## The হ্ন / হ্ণ sorts

গল্প-দশক prints two different sorts. A side-curl sort is the usual shape of হ্ + ন (গল্প-দশক p106, মধ্যাহ্নে). A knot-below sort is the usual shape of হ্ + ণ. I checked this by rendering U+09B9 U+09CD U+09A8 and U+09B9 U+09CD U+09A3 in Noto Serif and Noto Sans Bengali. The corrected `didi` text (¶5, ¶7) and the `megh-o-roudra` review already give the knot-below sort as হ্ণ. This review does the same in all three titles.

This is one convention, and it should be ruled on once. If the knot-below sort is taken to be this fount's ordinary হ্ন, the হ্ণ rows in `apad` and `shasti` fall away, and `didi` ¶5 and ¶7 become differences instead.

## Method and limits

Every page was read against the manuscript in enlarged line strips. OCR (Tesseract) was used only to cut the lines and to point at suspects; readings were judged on the image. Commas and paragraph indents were checked again in a separate pass. This is one AI's visual reading and does not prove that no fault remains. No file other than this report was changed.
