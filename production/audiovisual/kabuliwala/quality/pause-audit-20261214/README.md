# কাবুলিওয়ালা review mix: pause and punctuation check (14 Dec 2026)

Mix: `maison/review/review-mix.mp3` (sha256 f84b56f7…843f4, 23:16, -18.4 LUFS, -3.2 dBTP, LRA 5.1 LU).
Built with `--accept-qc f01s001-002,f01s017-003` on the owner's listen of those two lines; nothing else accepted.

Method: every take in the final take set was scanned for silences (-38 dB, 0.10 s and longer) and each pause was set against the
punctuation of its line (। ? ! for sentence ends, , ; — : for clauses). No word timings were kept, so a pause's place
inside a line is estimated by character share: each row is a place to listen, not a verdict. Times are on the mix clock
(about ±0.5 s). Inside one take the audio is the narrator's own continuous reading; the joins between takes are room
tone (0.8–0.9 s inside a scene, 1.2 s between scenes).

Sentence ends checked: 119 (median pause 0.78 s). 8 short line-end readings were line-cut artefacts (the pause is there, a little earlier).

## 1. Sentence ends read with a short pause (under 0.30 s)

| Mix time | Line | Pause | Ends with |
|---|---|---|---|
| 0:12.7 | f01s001-002 (owner listened: accepted) | 0.26 s | …থা না কহিয়া থাকিতে পারে না। |
| 1:14.6 | f01s002-004 | 0.16 s | …য়ে জল ফেলে, তাই বৃষ্টি হয়। |
| 5:06.2 | f01s007-006 | 0.25 s | …লাম, “উহাকে এ-সব কেন দিয়াছ। |
| 10:51.8 | f01s014-002 | 0.18 s | … স্ত্রীর মনে ভয় রহিয়া গেল। |
| 12:54.3 | f01s016-002 | 0.16 s | …াওয়ালার হাতে রক্তাক্ত ছোরা। |
| 13:42.9 | f01s017-002 (the book's elision mark: nothing spoken) | 0.24 s | …...। |
| 16:13.6 | f01s020-002 | 0.16 s | …়া কাঁদিয়া বাজিয়া উঠিতেছে। |
| 16:51.4 | f01s021-002 | 0.15 s | …মে তাহাকে চিনিতে পারিলাম না। |
| 19:58.8 | f01s025-001 | 0.16 s | …জের উপর একটি ছোটো হাতের ছাপ। |

## 2. Pauses of 0.6 s or more where the text has no punctuation

Bengali reading often breathes after a participle (…করিয়া) or before এবং; these are listed so the ear decides whether each break sounds natural or splits a phrase.

| Mix time | Line | Pause | Text near the pause |
|---|---|---|---|
| 1:16.9 | f01s002-005 | 0.62 s | ো, ভোলা এত মিছিমিছি বকতে পারে! |
| 1:26.5 | f01s003-001 | 1.07 s | না করিয়া হঠাৎ জিজ্ঞাসা করিয়া |
| 2:57.0 | f01s005-001 | 0.65 s | ং আমাদের বাড়ির দিকে আসিতে লাগ |
| 4:19.6 | f01s006-006 | 0.96 s | হাঁটুর কাছে সংলগ্ন হইয়া রহিল। |
| 9:24.2 | f01s012-011 | 0.62 s | ্বদেশের গল্প করিত আর এই ছবি আম |
| 11:36.9 | f01s014-009 | 0.7 s | া লম্বা লোকটাকে দেখিলে বাস্তবি |
| 12:55.6 | f01s016-003 | 0.91 s | আমি দ্বারের বাহিরে গিয়া পাহা |
| 13:06.5 | f01s016-004 | 0.63 s | দংশ রহমতের কাছে শুনিয়া জানিলা |
| 13:18.2 | f01s016-005 | 0.6 s | া সে অস্বীকার করে এবং তাহাই লই |
| 16:10.8 | f01s020-002 | 0.82 s | য হইতে কাঁদিয়া কাঁদিয়া বাজিয |
| 16:49.4 | f01s021-002 | 0.72 s | প্রথমে তাহাকে চিনিতে পারিলাম ন |
| 20:37.1 | f01s025-005 | 0.87 s | ি যে একজন বাঙালি সম্ভ্রান্তবংশ |
| 20:46.7 | f01s025-006 | 1.19 s | তাহার পর্বতগৃহবাসিনী ক্ষুদ্র |
| 20:54.5 | f01s025-007 | 0.69 s | ি তৎক্ষণাৎ তাঁহাকে অন্তপুর হইত |
| 22:14.1 | f01s027-004 | 1.36 s | সকালবেলায় শরতের স্নিগ্ধ রৌদ্ |
| 22:30.2 | f01s028-001 | 0.6 s | একখানি নোট লইয়া তাহাকে দিলাম |
| 22:58.8 | f01s028-004 | 0.78 s | েরা অত্যন্ত অসন্তোষ প্রকাশ করি |

Shorter unpunctuated breaths (0.35–0.6 s): 24, listed in pause-refined.json.

## 3. Pauses longer than 1.6 s inside a take

| Mix time | Pause |
|---|---|
| 16:20.3 | 1.61 s |
| 20:08.0 | 1.76 s |
| 20:26.5 | 1.64 s |

## What a fix costs

A pause inside a take is the narrator's own reading: it can only be changed by re-voicing that take (ElevenLabs credits, the owner's spend) or by a silence edit at that spot (no spend, a root decision under the 5 Dec amendment, then a rebuilt mix and a new listen). Nothing is changed until the owner has heard the mix.

## 4. Silence edits applied (14 Dec 2026, owner: "Fix the short sentence-end pauses with silence edits.")

New review mix: `maison/review-pause-edits/review-mix.mp3`, sha256 `fb15a34b01224b8fda1237c038c2e56c6146cbb85e4b002cec27867d9d39e96e`,
1398.96 s (+2.38 s), −18.4 LUFS, −3.0 dBFS peak, LRA 5.1 LU. The first mix (`maison/review`, f84b56f7…) is kept.
Edits are in `narration/pause-edits.json`; the take manifests are unchanged.

| New mix | Line | Pause before | Added | Room tone level vs the pause beside it |
|---|---|---|---|---|
| 1:14.8 | f01s002-004 | 0.16 s | 0.44 s | −69/−70 dB vs −69 dB |
| 5:06.5 | f01s007-006 (inside a quotation) | 0.25 s | 0.20 s | −70/−71 dB vs −70 dB |
| 10:52.2 | f01s014-002 | 0.18 s | 0.42 s | −69 dB vs −70 dB |
| 12:55.4 | f01s016-002 | 0.16 s | 0.44 s | −54/−55 dB vs −55 dB (this take's room is noisier) |
| 16:52.7 | f01s021-002 | 0.15 s | 0.45 s | −61/−62 dB vs −62 dB |
| 20:00.7 | f01s025-001 | 0.16 s | 0.44 s | −75/−76 dB vs −76 dB |

Checked against the first mix (`pause_compare.py` → `pause-compare.json`): every stretch between edits lines up at
0 ms lag (gain 0.996–1.000), so nothing else moved; the silencedetect differences elsewhere (30–70 ms at −38 dB) are
the re-encode. f01s016-002's speech-gap reading (+0.68 s) is a breath frame at −28 dB crossing the −30 dB speech
threshold; the 40 ms frames show exactly 11 frames (0.44 s) added.

Not edited, for the owner's ear: **0:12.7 f01s001-002** (accepted run-on; a 0.58 s pause already sits near the sentence
end) and **about 16:10–16:14 f01s020-002** (the cut is about 1.5 s past the estimated sentence end, so an edit could
split a phrase).

Two builds before this one were rejected on their own measurement: the first set the tone from a plain RMS of the cut
(the speech decay: −50 dB beside a −70 dB pause), the second from a 20th percentile (a breath: −46 to −49 dB beside
−55 to −64 dB). The tone now comes from the 5th percentile of 10 ms frames over 0.3 s either side.
