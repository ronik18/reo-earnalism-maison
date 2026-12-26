# Corrections to ঠাকুর্দ্দা (thakurda), 2026-12-23

Second reading of `review.md` against the scan images (গল্প-দশক 1895, scan pages 129–146; printed page = scan page − 8). The images were the critic's downloaded copies. Only the printed page decided. Both readers are AI. This is not an approval.

Result: 28 corrections in 23 paragraphs. All 27 listed faults are confirmed and applied, plus 1 new one. `source.json` went from `4ac1dc21…6833` (51294 bytes) to `e1408e71…5cc1` (51356 bytes).

## Applied

`¶` is the 1-based paragraph in chapter-001.

| # | ¶ | Old reading | New reading | Scan page |
|---|---|---|---|---|
| 1 | 2 | জমিদারের এককালে | জমিদারেরা এককালে | 129 |
| 2 | 4 | অল্পকালে | অল্পকালের | 129 |
| 3 | 7 | করিয়াছিলেন। তিনি | করিয়াছিলেন; তিনি | 130 |
| 4 | 8 | পিরামি্ড্‌ | পিরামিড্‌ | 131 |
| 5 | 8 | নির্মাণ | নির্ম্মাণ | 131 |
| 6 | 10 | করিয়া হবে | করিয়া তবে | 132 |
| 7 | 10 | শুনে ছিলুম | শুনেছিলুম | 132 |
| 8 | 20 | সুবিধে হচ্ছে না | সুবিধে হচ্চে না | 134 |
| 9 | 20 | না— অবশেষে | না—অবশেষে | 135 |
| 10 | 22 | সর্বাপেক্ষা | সর্ব্বাপেক্ষা | 135 |
| 11 | 22 | কীর্ত্তি কলাপ | কীর্ত্তিকলাপ | 136 |
| 12 | 27 | নাই-এই | নাই—এই | 137 |
| 13 | 31 | নানা ছলে | নানা ছন্দে | 138 |
| 14 | 34 | পর্যন্ত | পর্য্যন্ত | 139 |
| 15 | 38 | বলিলাম-ঠাকুর্দ্দা | বলিলাম—ঠাকুর্দ্দা | 140 |
| 16 | 39 | কথাটার অসম্ভব বুঝিতে | কথাটার অসম্ভবতা বুঝিতে | 140 |
| 17 | 41 | মধ্যাহ্ন পাড়ার | মধ্যাহ্নে পাড়ার | 141 |
| 18 | 42 | গণেশটিকেও তাহার | গণেশটিকেও তাঁহার | 141 |
| 19 | 42 | ঠিক ঠাক | ঠিক-ঠাক | 141 |
| 20 | 44 | নয়নজাড়ের | নয়নজোড়ের | 142 |
| 21 | 45 | চেষ্টায় টুপি | চেষ্টার টুপি | 142 |
| 22 | 48 | কঁদিয়া | কাঁদিয়া | 143 |
| 23 | 49 | হিংস্রমুর্ত্তি | হিংস্রমূর্ত্তি | 143 |
| 24 | 51 | করিলাম-ইচ্ছা | করিলাম—ইচ্ছা | 144 |
| 25 | 53 | চুপ করিয়া | চুপ্‌ করিয়া | 145 |
| 26 | 55 | বংশমর্যাদার | বংশমর্য্যাদার | 145 |
| 27 | 56 | আমি জানতুম ভাই | আমি জানতুম না ভাই | 146 |
| 28 | 46 | রুদ্ধ হাস্যবেগে | রুদ্ধ হাস্যাবেগে | 142 |

## Rejected

None.

## Newly found

- #28, ¶46: the print has the া in হাস্যাবেগে, matching হাস্যাবেগ on p.143. The manuscript had dropped it.

## Judgement to note

- #19: ঠিক- / ঠাক breaks across a line. The hyphen is kept, as the review reads it; it could also be only a line-break hyphen (ঠিকঠাক).

## Not settled (manuscript left unchanged)

- ¶4, p.129: ধুমধামেই. The sign under ধ is heavily inked and may be ূ (ধূমধামেই).
- ¶51, p.144: প্রত্যুষে. The sign has a small open counter and could be ূ (প্রত্যূষে); it is closest to the ু in তুলিয়া.

The ু / ূ signs and the hasanta were not swept word by word, so treat the count as a minimum.

## Not changed here, but bound to the old text

- `library/intake/thakurda-en/` (`translation.json` and `manifest.json`) still names the old source hash. Its ¶31 ("under various pretexts") follows the old reading নানা ছলে.
- `production/audiovisual/thakurda/` was made from the old text; the owner decides about it.

## Round 2 (24 December 2026)

The differences in `review-round-2.md`, each checked again on the 2400 px scan image (AI). 2 applied, none rejected, none unsettled.

| # | ¶ | Old | New | Scan page | What the image shows |
|---|---|---|---|---|---|
| 1 | 2 | রায়বাহাদুর | রায়বাহাদূর | 129 | Same দূ as দূরবর্ত্তী (p.143); differs from the দু sort of বাহাদুরের (p.142), which stays. |
| 2 | 26 | সত্ত্বেও | সত্বেও | 137 | ত্ব, unlike the ত্ত of কর্ত্তা on the same page. |

The round-1 note leaving ¶2 and ¶26 unchanged is superseded. The other round-1 open items (¶4, ¶51) are settled by the second review as ু; no change. No section break is missing.

`source.json`: sha256 `e1408e71…` → `2ec126c4…` (51,350 bytes).
