# সমাপ্তি (samapti): original-manuscript review, round 2

**Score: 92 / 100.** Ten differences from the print remain, so the text is not yet a faithful copy of the cited edition.

| Part | Score | Basis |
|---|---|---|
| Completeness | 40 / 40 | no lost word, clause or paragraph |
| Accuracy of transcription | 32 / 40 | 7 wrong letters (−1 each), 3 wrong marks (−0.25 each); 32.25 before rounding down |
| Structure and typography | 20 / 20 | headings and paragraphing match |

- Remaining differences: **10**
- Unsettled: **0**
- `library/intake/samapti/source.json` sha256 as reviewed: `0d6691619839fc0b678abcba5377cc2a9330b9f14918b22dcb9a5ef0528cc683`
- Pages compared: PDF pages 49–85 (printed pages 45–81) of the Commons scan of কথা-চতুষ্টয়, all 147 paragraphs.

## How it was checked

1. Every page was read against the manuscript, with enlarged crops for doubtful sorts and marks. Pages 49–58 and 77 were 1920 px renders; the others were 1280 px renders enlarged. The images are copies of Commons page renders that earlier sessions downloaded. The PDF sha1 was not re-verified.
2. Reading line by line missed several wrong sorts, so letters and words were also cut out and compared side by side: every ণ্ম, every অপূর্ব, every word-initial plain য, the তাহা/তাঁহা and chandrabindu words, and every word where Tesseract disagreed with the manuscript.
3. Words that Tesseract read the same as the manuscript were checked only by line reading and by those targeted comparisons. A wrong sort could still hide there.

## Remaining differences

¶ is the paragraph number in unit chapter-001 (headings counted). "Page" is the PDF page (printed page = PDF page − 4). The seven W items are wrong sorts or printer's errors that a faithful text keeps.

| # | ¶ | Page | Kind | Manuscript reads | Print reads |
|---|---|---|---|---|---|
| 1 | 10 | 50 | W | শুনিতে পাওয়া যায়। | শুনিতে পাওয়া ষায়। |
| 2 | 21 | 54 | M | বার্ণিশকরা, নূতন | বার্ণিশকরা নূতন (no comma) |
| 3 | 22 | 56 | W | ক্যাঁচ্‌ (the first of the two) | কাঁাচ্‌ (a second া where the য-phala belongs) |
| 4 | 27 | 58 | W | রাগ করিয়া মৃণ্ময়ীকে | মৃগ্ময়ীকে (গ sort) |
| 5 | 59 | 67 | W | মৃণ্ময়ী নৌকায় উঠিল | মৃধ্ময়ী (ধ sort) |
| 6 | 72 | 70 | M | রাখিয়া-গা-খোলা | রাখিয়া গা-খোলা (no hyphen after রাখিয়া) |
| 7 | 90 | 73 | M | করা যায় না! | করা যায় না। |
| 8 | 110 | 76 | W | ভিন্ন হইয়া যায় | ভিন্ন ছইয়া যায় |
| 9 | 117 | 78 | W | শাখাপ্রশাখার সেরূপ মিল | শাখাপ্রশাখার যেরূপ মিল |
| 10 | 119 | 79 | W | পিপাসা মিটল না | পিপাসা মিটিল না |

How each was decided:

- 1: the sort has ষ's two closed holes and diagonal, unlike any other word-initial য in the story.
- 2: the only mark is a small blemish (about 5×8 px) that does not drop below the line. The commas on the page are about 12×19 px and descend.
- 3: the sign after ক has the small head nub and pointed foot of the real া beside it. The য-phala of the second ক্যাঁচ্‌ is different.
- 4: the left half of the conjunct is the open hook of গ (as in গভীর), not the closed spiral of ণ.
- 5: the left half is the hooked-top ধ.
- 6: the low mark after রাখিয় is the া itself, fallen on its side (about 41 px, with its head nub). A hyphen in this fount is about 8 px and sits at mid-height. So া is present and there is no hyphen.
- 7: a broken danda within the letter height. Every real ! in this story has a dot below the line.
- 8: the sort has ছ's thick left stem and closed hole, not হ's thin neck.
- 9: the damaged first letter keeps the pointed left angle of য and has no part of স. যেরূপ … তেমনি is also the only construction that reads.
- 10: the ি is printed.

## Earlier items I disagree with

| Item | Earlier position | This review |
|---|---|---|
| ¶21, p54, বার্ণিশকরা, | review.md: comma faint, not checked; corrections.md: worn comma, kept | No comma (difference 2) |
| ¶72, p70, রাখিয়া-গা-খোলা | review.md: not checked; corrections.md: broken sort, া kept | া kept, but the first hyphen is not in the print (difference 6) |
| ¶117, p78, সেরূপ | corrections.md: damaged, read as the manuscript | যেরূপ (difference 9) |
| ¶59, p67, মৃণ্ময়ী নৌকায় | review.md: damaged | The sort is clear: মৃধ্ময়ী (difference 5) |
| ¶90, p73, না! | passed | না। (difference 7) |
| Differences 1, 3, 4, 8, 10 | passed by both earlier files | see above |

Settled with no change to the text: ¶21 বার্ণিশকরা itself, ¶78 শ্বশুরঘর্‌ (the hasanta is printed).

## Judgement calls, not counted

| ¶ | Page | Item | Reading |
|---|---|---|---|
| 12 | 51 | mark high above শশব্যস্ত | floats clear of the headline; a stray mark, not a reph |
| 23 | 57 | হইল | the first letter is heavily over-inked; its one white crescent is that of হ, and ছ's second hole does not show |
| 48 | 62 | tick above যদি | sits left of the য stem, where a reph would not; a stray mark |
| 51 | 63 | ভাল বাসব | the slanted stroke is stray (the same stroke appears under প্রার্থনা, p65) |
| 79 | 79 | পরিশোধ করিতে লাগিল | the short mark after it is a broken danda, as the manuscript has it |
| 127 | 82 | তুমি সঙ্গে যাবে | the first letter is damaged; only তুমি reads |

Spellings and misprints the manuscript keeps (নিছের, দৌড়িয়াহাঁপাইয়া, অশ্চর্য্য, উজ্জল, দুর্বাধ্য, ক্রটি, কঠিন কঠিন, শিক্ষাদোষেব, মৃণ্ময়ীয়, সোণালি and the others) match the image.

## To reach 100

Make the ten changes above. The new sha256 makes records bound to the reviewed one stale.
