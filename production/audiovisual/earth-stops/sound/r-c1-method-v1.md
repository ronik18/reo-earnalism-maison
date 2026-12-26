# R-C1 method v1 (pre-registered before mix 3 was built or transcribed)

Status: root's reading of contract row R-C1, written by the sound lane at root's instruction and disclosed to the other agent for review. It is not an amendment of the contract and it does not replace the strict check: the strict figures are reported beside every mapped figure, always.

## What is run
1. Both local recognisers, whisper small.en and parakeet tdt 0.6b v2 (sherpa-onnx, local, no network, no paid call), on the mix master AND on the narration alone at master level. Audio is cut into pieces of at most 25 s at the quietest 0.2 s of the last 5 s (`asr_wer.py`).
2. The script is the spoken text of `docs/media-studio/flagship/earth-stops/script-v7.5-reading.md` (title, note and headings removed), 1,367 words.
3. Strict: `eav audio-check` word error rate, no form mapping (numbers and units not equated).
4. Mapped: `r_c1_forms.py`.

## Why a mapping
The row says the transcript and the script "are compared in the script's own written forms". A recogniser writes "24" where the script says "twenty-four". A run of transcript words that is another written form of the SAME spoken words as the script's words at the aligned place is rewritten to the script's form, by this fixed table and nothing else:
- number: digits and number words of equal value (24 / twenty-four; 29.5 / twenty-nine and a half; -178 / minus 178; 600 million / six hundred million; 29th / twenty-ninth);
- unit: a unit symbol and its word (km / kilometres; km/h / kilometres an hour; % / percent; degree sign / degrees);
- times: "x" and "times" ("x 10" and "times ten");
- spelling: British and American spelling of one word from a listed set (kilometers / kilometres);
- compound: one word and the same letters written as two.
A rewrite is made only where the aligned script words have that exact form and the canonical values are equal. A difference of value, word, or word order is never rewritten and stays an error: 29.5 against 29, thirty against thirteen, kilometres against miles, "brakes" against "breaks", an added or missing word. Numbers are NOT accepted as form in general. Every rewrite is logged (script position, from, to, rule) in the result file. Tests: `tests/test_r_c1_forms.py`.

## Pass rule
R-C1 passes only if all hold:
- the mapped word error rate is 3 per cent or less on BOTH recognisers on the master;
- no content difference (a word missing, added or changed, after mapping) is on the master but not on the narration alone for the same recogniser;
- a difference seen by only one recogniser is listed for a listener and is not waved through (it does not by itself fail the row if it is also on the narration alone, but it is never called clean).
The strict figures stand beside the mapped ones, and a strict figure over 3 per cent is stated as such.

## What this is not
A recogniser prefers likely words and can hear music as speech: none of this is a hearing. Pronunciation (R-C4) and emotional delivery stay with a listener.
