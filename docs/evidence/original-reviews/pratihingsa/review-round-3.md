# প্রতিহিংসা (pratihingsa): original-manuscript review, round 3

**Score: 99 / 100.** Both round-2 fixes are correct, but one wrong letter that round 2 missed remains.

| Part | Score | Basis |
|---|---|---|
| Completeness | 40 / 40 | unchanged from round 2 |
| Accuracy of transcription | 39 / 40 | 1 wrong letter (−1) |
| Structure and typography | 20 / 20 | unchanged from round 2 |

- Remaining differences: **1**
- Unsettled: **0**
- `library/intake/pratihingsa/source.json` sha256 as reviewed: `af3c9c4ad9199d5965cb3aa3d7a42b2a49ef07f25aafc16993bf581d06a5a2d9`

## Scope

Round 3 rechecked only the changed places after a full reading in round 2. It then added a targeted sweep for wrong sorts (below), which found the difference in this report. The sweep was not a second full reading.

## The changed places

| ¶ | Page | Now reads | Against the scan |
|---|---|---|---|
| 14 | 150 | ছিলেন না; তিনি | matches |
| 52 | 160 | সুন্দর ঘনের | matches |

Putting the two old readings back into the new file reproduces the round-2 sha256 (`577867fb095ce018308233bfafb380df165fb196ab52f16019a2140f3416dfca`) exactly, so nothing else changed.

## Remaining difference

"Page" is the PDF page (printed page = PDF page − 8).

| # | ¶ | Page | Kind | Manuscript reads | Print reads |
|---|---|---|---|---|---|
| 1 | 32 | 155 | W | ক্ষুদ্র বালিকা | ক্ষুদ্র রালিকা (a printer's error for বালিকা, to be kept) |

The sort has the separate dot of র at its lower left. Round 2 missed it and passed it as matching the print. This is a disagreement with my own round-2 report.

## The added sweep

- Every word on pp. 147–172 that Tesseract read differently from the manuscript was looked at again as a crop, and the doubtful ones were enlarged.
- Letter-shape matching across the same pages looked for swaps between ষ and য, and between ব and র (the dot).
- It did not re-test punctuation or spacing, or every possible pair of look-alike letters.

## Judgement calls from the sweep, not counted

| ¶ | Page | Item | Reading |
|---|---|---|---|
| 32 | 155 | প্রগল্ভতায় | the last sort is an over-inked য়, not র |
| 35 | 156 | বর্ত্তমান | the ব is broken (right stem not inked); no other word is possible |
| 37, 41 | 157 | স্বামী, স্বামীর | broken ম that looks like ন; the wedge under the headline is ম's |
| 53 | 161 | ম্যানেজারের স্ত্রী যা | heavy য that looks like ষ; its left edge is notched |
| 54 | 162 | মুষ্কিল | the conjunct is ষ্ক; it lacks the left knob of স্ক (compare পুরস্কার, p167) |
| 57 | 163 | সদরখাজনা | a detached stroke above জ slopes the opposite way to a reph; stray |
| 63 | 165 | হই-য়াছে | a lone dot above has no crescent; not a chandrabindu |
| 66 | 165 | আপিসে | over-inked স, not ল |

## To reach 100

Change ¶32 `বালিকা` to `রালিকা`. The new sha256 makes records bound to the reviewed one stale.
