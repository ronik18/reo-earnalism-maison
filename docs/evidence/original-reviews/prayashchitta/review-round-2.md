# প্রায়শ্চিত্ত (prayashchitta): original-manuscript review, round 2

**Score: 98 / 100.** Four differences from the print remain, so the text is not yet a faithful copy of the cited edition.

| Part | Score | Basis |
|---|---|---|
| Completeness | 40 / 40 | no lost word, clause or paragraph |
| Accuracy of transcription | 38 / 40 | 1 wrong letter (−1), 3 wrong marks (−0.25 each); 38.25 before rounding down |
| Structure and typography | 20 / 20 | the three chapter headings and the paragraphing match |

- Remaining differences: **4**
- Unsettled: **0**
- `library/intake/prayashchitta/source.json` sha256 as reviewed: `2ed31aabf74016f763b8cdd6187dc0d2dd18fd6d5cc2e1effe8eb9e42a3cf6fa`
- Pages compared: PDF pages 9–32 (printed pages 1–24) of the Commons scan of গল্প-দশক, all 84 paragraphs.

## How it was checked

1. Every page was read against the manuscript on 1920 px page images, with enlarged crops for doubtful sorts and marks. The images are copies of Commons page renders that earlier sessions downloaded. The PDF sha1 was not re-verified.
2. Tesseract and small image comparisons (ন/ম and ু/ূ shapes, punctuation, chandrabindu, তাহা/তাঁহা, word spacing) were used to find places to look at. Every lead was judged on the image.

## Remaining differences

¶ is the paragraph number in unit chapter-001 (headings counted). "Page" is the PDF page (printed page = PDF page − 8).

| # | ¶ | Page | Kind | Manuscript reads | Print reads |
|---|---|---|---|---|---|
| 1 | 40 | 20 | M | এক.ত বিলাত | এক ত বিলাত (no full stop) |
| 2 | 46 | 21 | M | ভূবন | ভুবন |
| 3 | 46 | 21 | W | নিস্ফল | নিষ্ফল |
| 4 | 58 | 24 | M | কহিল,“পাছে | কহিল, “পাছে (space after the comma) |

- 1: the gap is an ordinary word space (about 30 px) with an inked blemish in it, like the untranscribed dots on p16 (কিন্তু ইহার) and p17 (ধরিতে লাগিল, নীচ কাজে).
- 2: the sign is the round solid knot and tail of the short ু (as in ভুক্ত, p29), without the notch of the long ূ. Among 136 ু and ূ samples from this story it falls clearly with the short sign. ¶50 has the same spelling.
- 3: the conjunct has the solid box of ষ at top left, with no notch. স্ফ in this fount (বিস্ফারিত, p28) shows the notched knob of স under the headline, and ষ্ফ in the same typeface (নিষ্ফল, কথা-চতুষ্টয় p64) has this shape.
- 4: the gap between the comma and the quote is 15 px. Spaced instances in the book run 18–42 px, word spaces in this line 17–26 px, and the one unspaced instance (প্রতিহিংসা ¶41) is 5 px. The gap is narrow for a space but is three times the unspaced one. Noted by neither earlier file.

## Earlier items I disagree with

| Item | Earlier position | This review |
|---|---|---|
| ¶40, p20, এক.ত | review.md: the dot is printed; kept by corrections.md | A blemish, not a full stop (difference 1) |
| ¶46, p21, ভূবন | review.md: as printed; corrections.md: not settled | Print reads ভুবন (difference 2) |
| ¶46, p21, নিস্ফল | both: not settled | Print reads নিষ্ফল (difference 3) |
| ¶65, p27, মাথায় দিব্য | review.md: as printed | The last letter is র: মাথার. I agree with corrections.md, and the manuscript now matches |

Settled with no change to the text:

- ¶26, p16: the speck above প in পাকাইয়া is not a chandrabindu.
- N11, ¶83, p32: তাম্বূলরাগরক্ত (long ূ) matches; corrections.md had lower confidence.

All the printer's errors the manuscript keeps (ঝিবু, করিলেম, বিন্ধাবাসিনী, মিরুপায়, এরং and the others) match the image.

## Judgement calls, not counted

| ¶ | Page | Item | Reading |
|---|---|---|---|
| 2 | 9 | বায়ুদুর্গবেষ্টিত | the print breaks the line at বায়ুদুর্গ- / বেষ্টিত; the joined form is kept |
| 60 | 24 | পত্নীঅভিমান | the print breaks the line at পত্নী- / অভিমান; the joined form is kept, as the book joins such compounds mid-line (বিশ্রামউপলক্ষে, ¶80, p31) |
| 68 | 28 | না––একেবারে | set as two short dashes; the manuscript's — stands for them |
| 77 | 30 | প্রভাতবায়ু-বাহিত | the hyphen is at a line end; the manuscript keeps it |

Specks, broken dandas (¶24, ¶26) and a damaged া in তাঁহারা (¶72) were read as the manuscript has them; each has only one possible reading in context.

## To reach 100

Make the four changes above. The new sha256 makes records bound to the reviewed one stale.
