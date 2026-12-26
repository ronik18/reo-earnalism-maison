# প্রায়শ্চিত্ত (prayashchitta): original-manuscript review, round 3

**Score: 100 / 100.** The four round-2 fixes are correct, and no remaining difference was found.

| Part | Score | Basis |
|---|---|---|
| Completeness | 40 / 40 | unchanged from round 2 |
| Accuracy of transcription | 40 / 40 | all four round-2 differences corrected |
| Structure and typography | 20 / 20 | unchanged from round 2 |

- Remaining differences: **0**
- Unsettled: **0**
- `library/intake/prayashchitta/source.json` sha256 as reviewed: `9d159df9de5fa0d5e29ac0e706601d066b1066ad08c8c7a91beaf731129dfb70`

## Scope

Round 3 rechecked only the changed places after a full reading in round 2. It then added a targeted sweep for wrong sorts (below), which found nothing further. The sweep was not a second full reading.

## The changed places

"Page" is the PDF page (printed page = PDF page − 8).

| ¶ | Page | Now reads | Against the scan |
|---|---|---|---|
| 40 | 20 | এক ত বিলাত | matches (see the judgement call below) |
| 46 | 21 | ভুবন | matches |
| 46 | 21 | নিষ্ফল | matches |
| 58 | 24 | কহিল, “পাছে | matches |

Putting the four old readings back into the new file reproduces the round-2 sha256 (`2ed31aabf74016f763b8cdd6187dc0d2dd18fd6d5cc2e1effe8eb9e42a3cf6fa`) exactly, so nothing else changed. Only the ভুবন in ¶46 was changed; the other two in the story were already so.

## The added sweep

- Every word on pp. 9–32 that Tesseract read differently from the manuscript was looked at again as a crop, and the doubtful ones were enlarged.
- Letter-shape matching across the same pages looked for swaps between ষ and য, and between ব and র (the dot).
- It did not re-test punctuation or spacing, or every possible pair of look-alike letters.

## Judgement calls, not counted

These are marks on the page that the manuscript leaves out. Each is read as ink or raised spacing material, not as a set character.

| ¶ | Page | Item | Reading |
|---|---|---|---|
| 5 | 10 | যে সকল | a small mark high in the gap; no quotation opens or closes here |
| 40 | 20 | এক ত | the dot between the words is clearly visible; it sits in an ordinary word space where no full stop can stand |
| 49 | 23 | এবং দূর | a blunt upright bar in the gap; it sits lower than the book's quotation marks |
| 68 | 28 | আচার সে | broken specks at the baseline; not the shape of a comma |
