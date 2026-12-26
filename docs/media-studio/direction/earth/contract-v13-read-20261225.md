# Independent read of earth-stops contract v13 (draft), 25 December 2026

Reader: a Claude Sonnet 5.6 subagent that wrote neither the draft nor the table. No paid or network call; no file but this one written.

## Compared

- `production/audiovisual/earth-stops/prove/contract-v13.json` (draft, file sha256 `d273b1bf…`) against frozen `contract-v12.json` (`53e292f7…`), by my own recursive field-by-field script under `python3 -I -B`.
- `sound/r_c1_forms.py`: sha256 `02f9455a0351cba0f9e88023dfc52d7e5e6d4cb9b4a667b35ee5b21d9e8fa9a4`, equal to the row's pin; `eav/audiocheck.py` `normalise`; owner record section CN.

## Field result

Differences, all of them:

- `version` 12 to 13; `frozen` removed; `supersedes` now names v12 and its frozen sha (`2b2201b3…`, which I recomputed from v12's content).
- `notes`: one added (21 to 22).
- `requirements` R-C1 only: `text`, `threshold`, `procedure`. The limit stays 3 per cent. No other row or field differs.

The procedure also drops "the normalisation is the tool's, applied to both texts and written in its report"; harmless.

## Paid or network calls

None. `score()` ran with sockets and subprocess creation blocked. It imports only the local `eav` package and numpy. The table's 4 tests pass.

## Adversarial pairs against `score()`

Each pair sat between sixteen unchanged words. "Match" means 0 mapped errors.

Wrongly counted as a match (script <- heard):

| Kind | Pairs |
|---|---|
| Different value (number words are added up) | five <- two three; six <- one two three; forty <- twenty twenty; seventeen <- seven ten; ninety nine <- nineteen eighty; 109 <- nineteen ninety; fifty <- thirty twenty; eighteen <- three point fifteen; second <- one first (and reverse) |
| Reordering | twenty four <- four twenty; one million two thousand <- two thousand one million; five twenty <- 25 |
| Digits split or joined | 15 <- 1 5 (and reverse); 2024 <- 20 24; 38 <- 3 8 |
| Added or dropped word | 5 <- zero five; five degrees <- plus 5 degrees; plus five degrees <- 5 degrees; 100 <- hundred |
| Different word ("compound") | nowhere <- now here; notable <- not able; therapist <- the rapist; away <- a way |
| Singular against plural | degree <- degrees; degrees <- degree; kilometre <- kilometres; metre <- m |

Correctly left as errors: 29.5/29; thirty/thirteen; 3.8/thirty eight; 3.05/three point five; 1.5/15; kilometres or metres/miles; brakes/breaks; one/won; 29th/29; minus 178/178; -178/178; plus 117/-117; minus/plus five; the day/day the; is not/is; x 10/ten times; kilometres an hour/kilometres hour; per second dropped; per/an hour; hours/hour; twenty/two zero; 24/4 20; two and a half/2 5.

Correct matches: minus 178/-178; twenty ninth/29th; 3.8/three point eight; 10/ten; first/1st; percent/per cent; km h/kilometres an hour; h/hour; 105/hundred and five.

## Findings

1. **High.** The pinned table counts changed values, reordered words, added or dropped words and different words as matches. That is more than "Count them as matches" approved.
2. **High.** The draft procedure states that the table "rewrites only another written form of the same spoken words" and that a changed value, word or order stays an error. Both statements are false for the pinned file (also the claim in its docstring and in `r-c1-method-v1.md`).
3. **Low.** The table relies on `normalise` in `eav/audiocheck.py` (today `c4f6ba53…`), which the row does not pin.
4. **Note.** The rewrites I saw on real transcripts (mix 3, both recognisers) are ordinary digits, units, ordinals and US spellings. I did not re-run the 3.36 / 1.02 per cent figures on the current master (I read them from `asr-caption-check-0db88f85-20261224.json`). The holes are not shown to have changed any figure so far; freezing would still make them the rule.

## Smallest change

Wording only; the table and its sha stay. Every extra match comes through a logged rewrite, so a read of the log closes findings 1 and 2. In `procedure`, replace everything from "it rewrites only another written form" to the end with:

> it rewrites written forms (digits and number words, unit symbols and their words, x and times, listed British and American spellings, one word written as two) and logs every rewrite. The independent reviewer reads every logged rewrite on the judged file; a rewrite that changes a value, a word or the word order, or adds or drops a word, is counted as an error. The row is judged on the mapped rate with those errors counted; the strict rate is reported beside it.

Fixing the table's number, compound and unit rules, with tests, and pinning the new sha would do the same in code; it needs a new read.

DO NOT FREEZE: the pinned table matches more than the owner approved and the row says it does not; replace the end of R-C1's procedure with the quoted wording (or fix and repin the table).

## Second read, 25 December 2026

Same reader. It did not write `r_c1_forms_v2.py`, its tests or the regenerated draft. No paid or network call; only this section written.

**Draft** (`contract-v13.json`, file sha256 `58d7132b…`): against frozen v12, the same fields differ as above and no others; only R-C1 changes and the limit stays 3 per cent. The three pinned sha256 values match the files: `r_c1_forms_v2.py` `fa3d1978…`, `r_c1_forms.py` `02f9455a…`, `eav/audiocheck.py` `c4f6ba53…`. Findings 1 to 3 of the first read are closed.

**Checks:** v2's two tests pass. On the four mix 3 transcripts v2 gives the same mapped rates and rewrites as v1 (0.29 to 0.80 per cent; strict 2.78 to 3.95). The current master's figures were not re-run.

**New pairs against `score()`** (script <- heard; also a short fuzz of number-word strings):

- Errors, as they should be: one thousand two hundred/twelve hundred; 29 and a half/twenty nine point five; minus five/5; ten minus five/10 5; 1.5/one five; 15/one point five; second/2; 600 million/600 m; mm, cm or minutes/m; fifteen/50; eighty/18; 34/3-4; two and a half million/2 million and a half; 10 times/x 10; percent/per.
- Correct matches: two thousand and five/2005; nineteen hundred/1900; one hundred thousand/100 thousand; per cent/percent; times/x; third/3rd.
- Still matched although words differ: five billion/"5 million thousand" or "5 thousand million"; one hundred and two hundred/"102 hundred"; kilometres per hour/"km an h" (and a/per); seven/"007"; twenty first/"21th". The fuzz also matched strings such as one/"one point zero" and one hundred/"zero point one thousand".

**Residual (low):** these need wording a recogniser is very unlikely to write. None appeared in the real transcripts. Each is a logged rewrite, so the row's reviewer clause counts it as an error. The row lists a, an and per only as part of a unit phrase by implication; the same clause covers a swap among them. `r-c1-method-v1.md` still describes v1; the row does not rest on it.

FREEZE: the wording matches what the pinned code does, apart from contrived cases that the row's own reviewer clause counts as errors, and nothing else differs from v12.
