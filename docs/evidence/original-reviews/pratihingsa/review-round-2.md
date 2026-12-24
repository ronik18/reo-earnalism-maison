# প্রতিহিংসা (pratihingsa): original-manuscript review, round 2

**Score: 98 / 100.** Two differences from the print remain, so the text is not yet a faithful copy of the cited edition.

| Part | Score | Basis |
|---|---|---|
| Completeness | 40 / 40 | no lost word, clause or paragraph |
| Accuracy of transcription | 38 / 40 | 1 wrong letter (−1), 1 wrong mark (−0.25); 38.75 before rounding down |
| Structure and typography | 20 / 20 | headings, rules and paragraphing match |

- Remaining differences: **2**
- Unsettled: **0**
- `library/intake/pratihingsa/source.json` sha256 as reviewed: `577867fb095ce018308233bfafb380df165fb196ab52f16019a2140f3416dfca`
- Pages compared: PDF pages 147–172 (printed pages 139–164) of the Commons scan of গল্প-দশক, all 95 paragraphs.

## How it was checked

1. Every page was read against the manuscript on 2560 px page images, with enlarged crops for doubtful sorts and marks. The images are copies of Commons page renders that earlier sessions downloaded (one page was checked byte for byte against a fresh download). The PDF sha1 was not re-verified.
2. Tesseract and small image comparisons (ন/ম shapes, punctuation, chandrabindu, তাহা/তাঁহা, word spacing) were used to find places to look at. Every lead was judged on the image.

## Remaining differences

¶ is the paragraph number in unit chapter-001 (headings counted). "Page" is the PDF page (printed page = PDF page − 8).

| # | ¶ | Page | Kind | Manuscript reads | Print reads |
|---|---|---|---|---|---|
| 1 | 14 | 150 | M | ছিলেন না। তিনি | ছিলেন না; তিনি (semicolon) |
| 2 | 52 | 160 | W | সুন্দর ধনের সমস্ত মধুচক্র | সুন্দর ঘনের সমস্ত মধুচক্র (a printer's error for বনের, to be kept) |

- 1: missed by both earlier files.
- 2: the sort is ঘ. The headline is joined to the left edge and it has the two counters of other heavily inked ঘ sorts on these pages. As an image it matches known ঘ (0.87) better than ব (0.82) or ধ (0.79). It is neither the sense reading বনের nor the manuscript's ধনের.

## Earlier items I disagree with

| Item | Earlier position | This review |
|---|---|---|
| ¶52, p160 | review.md: not settled (বনের or ধনের); corrections.md: not settled, left as ধনের | Settled: ঘনের (difference 2) |
| Fault 52, ¶90, p171 | review.md: print reads অবমামনায় | The sort is ন. corrections.md was right to reject the fault; অবমাননায় matches |

## Judgement calls, not counted

| ¶ | Page | Item | Reading |
|---|---|---|---|
| 15 | 151 | গৌরীকান্তেরবক্ষে | the gap is far narrower (about 9 px) than the word spaces in that line (28–30 px); kept joined |
| 41 | 158 | করিল,“ | no space in print; matches |
| 46 | 159 | সন্তুষ্টচিত্তে | broken at a line end; the joined form is taken |
| 53 | 161 | সে পায়, | a broken comma; matches |
| 57 | 163 | ডরাইত। | the danda is lost to an under-inked line end; read from context |
| 75 | 167 | ইস্তফা | a detached stroke above is a stray mark |
| 94 | 172 | সরলসুন্দর-মুখচ্ছবি | the hyphen is at a line end; the manuscript keeps it |

¶84 শুনিলেন and ¶88 সন্ধান look like ম at first sight but are ন sorts with ink bridges; they match.

## To reach 100

Change ¶14 `ছিলেন না। তিনি` to `ছিলেন না; তিনি` and ¶52 `ধনের` to `ঘনের`. The new sha256 makes records bound to the reviewed one stale.
