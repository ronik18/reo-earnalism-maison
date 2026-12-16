**Verdict: ACCEPT WITH FIXES** (0 HIGH, 0 MEDIUM, 8 LOW). Every new or changed factual sentence in v5 says no more than its fetched page, and A2.17 and A2.18 recompute. The open points are wording, tags, stale register and response text, and a checker that is weaker than the response says.

# Independent narrow re-review of `script-v5.md` against `script-v4.md` (2026-12-16)

Scope: only what changed between `script-v4.md` and `script-v5.md`, the 15 findings of `review-v4.md`, the pass 6 register rows (F-10.7, F-10.8, F-21.5, F-22.6, F-22.7, F-23.7, F-23.8, F-33, F-34; F-22.3 and F-23 where newly cited) and A2.17 and A2.18. Line numbers are those of `script-v5.md` unless marked v4. I did not write the script. "Reviewer's knowledge" marks a statement that no fetched page makes.

Checker: `python3 -I check-script-v5.py` run from the `earth-stops` folder exits 0 (1,372 words; 74 tagged; 50 factual: S 14, D 22, P 12, M 2; 21 meta; 3 unknown; problems: none). The counts match the count block in the script and the "Principal check" of `review-v4-response.md`. Run from the repository root, as the task brief says, it stops with `FileNotFoundError: 'script-v5.md'` (it opens files by relative path); see N7.

## Findings

| id | severity | line or row | what is wrong | evidence I saw | smallest fix |
|---|---|---|---|---|---|
| N1 | low | L112 | "although the average is slowing" changes NASA's subject. NASA says Earth's *rotation* is slowing on average. Spoken right after L111 ("the average day was about two milliseconds longer"), "the average" reads as "the average day", and a day does not slow; it lengthens. | NASA Goddard page (fetched): "Although Earth's rotation is slowing down on average, the length of each individual day varies in an unpredictable way." | "NASA adds that, although Earth's spin is slowing on average, each individual day varies in an unpredictable way." |
| N2 | low | L72 `[F-18.5, S]` | Splitting the v4 sentence (review-v4 L8) dropped the second source from the first half. The magnetic-field section leans on this sentence: it answers L71, "without spin the field vanishes". Class S with gate A3 asks for two independent sources where the film leans on a claim. In v4, F-18.3 was cited beside F-18.5. | Wikipedia "Dynamo theory" (fetched): "A requirement for the induction of field is a rotating fluid. Rotation in the outer core is supplied by the Coriolis effect caused by the rotation of the Earth." NASA Earth facts (fetched): "Our planet's rapid rotation and molten nickel-iron core give rise to a magnetic field". | Tag L72 `[F-18.5, F-18.3, S]`. No change to the words. |
| N3 | low | L114 `[F-23.8, F-23.7, S]`; register F-23.7, F-23.8 | The two rows are one lineage, so gate A3 is not met by two independent sources. F-23.8 relays Stephenson et al. (2016). Wikipedia's +1.72 (F-23.7) cites Stephenson (1997), Stephenson, Morrison & Hohenkerk (2016) and Morrison et al. (2021). Also, the response and the F-23.7 note call +1.72 an "eclipse-record" figure, but the Wikipedia sentence says "historical records". The eclipse link is only in its cited titles. The spoken words are still correct: 1.72 and 1.78 are both "a little under two". | Wikipedia "Tidal acceleration" (fetched): "However, from historical records over the past 2700 years the following average value is found: +1.72 ± 0.03 ms/d/century [32][33][34][35]". Refs 33 to 35 resolve to the three Stephenson/Morrison works; ref 32 is Dickey et al. 1994 (lunar laser ranging). arXiv 2110.09037 abstract (fetched): "the mean rate of 1.78 ms/cy derived by Stephenson et al. (2016) on the basis of eclipses in the Antiquity and Middle Age". | In F-23.7 and F-23.8, note "one lineage (Stephenson et al.)" and "historical records" (not "eclipse"). Have the principal record the single-lineage exception, as for L37 (v4 L11). No spoken change. |
| N4 | low | L58 `[meta]` | The principal re-tagged the sentence as framing, but "since we leave gravity alone" is a causal claim: gravity is why the air stays. The contract defines `[meta]` as having "no claim about the world". The first clause is covered by the premise at L44 ("core, sea and air included"). The causal clause is right (reviewer's knowledge) but is not framing. | Script L44, L58. Contract class table and the script's tag note at L4 ("`[meta]` is a framing sentence with no claim about the world"). | Either drop the causal clause ("Unlike the Moon, Earth would still have its air." [meta], restating L44), or keep the words and tag it `[F-15.2, F-07.2, A2.10, D]` as the pass 6 status already describes. |
| N5 | low | L93 `[F-33, F-25.2, A2.5, D]`; L115 `[F-22.7, F-22.2, F-22.3, P]` | Each sentence's derivation relies on Kepler's third law (F-30.2), but neither tag cites it. L93 is class D, and its 35,786 km comes from r³ = GM(T/2π)². In L115, "a lengthened month" needs both recession (F-22.3) and a period that grows with orbit size (Kepler); F-22.3 alone gives only the recession. The contract says D must name "the law by name". | A2.5 text (rerun line: r = 42,164.2 km, altitude 35,786.0 km). F-30.2 row (NASA, Kepler's third law). Pass 6 status, braking bullet: "The month is called 'lengthened' because the Moon recedes while the spin slows (F-22.3, F-22.2)". Kepler is not mentioned. | Add F-30.2 to both tags, and add "with Kepler's third law (F-30.2)" to the braking step in the pass 6 status. |
| N6 | low | `sources.md` pass 6 status; F-22.2 note; `review-v4-response.md` header and rows L7, L12 | The register and the response describe text that is not in v5. (a) The braking bullet ends "and that other effects would make it irrelevant first", and the F-22.2 note says the row "carries 'other effects would make that end point irrelevant first'". The principal cut that clause. (b) The air bullet calls L58 "class D", but it is now `[meta]`. (c) The response header gives "1,382 spoken words ... 51 factual: S 14, D 23 ... 20 meta", but v5 has 1,372 / 50 / D 22 / 21. Its L7 and L12 rows quote a tag and a clause that v5 does not have. This is the same kind of drift that review-v4 L13 found in the v3 response. | `sources.md` lines 9 to 13 and row F-22.2 (read). `review-v4-response.md` line 3 and rows L7, L12 against its own "Principal check" items 1 and 2 and `script-v5.md` L58, L115. | Append a dated "superseded by principal check" note to the pass 6 status bullets, the F-22.2 note and the response header. Do not rewrite history. |
| N7 | low | `check-script-v5.py` lines 84 to 102 | The new per-sentence digit audit is weaker than the response says ("a deliberate wrong number was tested and caught"). It matches a spoken integer against any digit group in the whole cited row (notes included), and it accepts the integer part of a decimal. I changed L55 "about 27 days" to "about 12 days" in a scratch copy, and the checker still passed ("problems: none"): "12" matched "12.37" in the F-15.3 note. Separately, the checker only runs from its own folder. | Scratch copy of the script, register and checker in my scratchpad (the repository was not touched); output "problems: none", exit 0. Regex `(?<![\d.])12(?![\d])` against "12.37". | Require the following character to be neither a digit nor "." followed by a digit (`(?![\d]|\.\d)`), and optionally restrict matching to the row's value column. Open files relative to `__file__`. Record in the response that the audit is a coarse filter. |
| N8 | low | L115 (review-v4 L12 residual) | The film again ends on an end state without saying it would not be reached. The writer's clause was cut by the principal because it "brought back, without a source, the claim that was cut from v4". That reason is not accurate: F-22.2 quotes the page saying it, so the claim had a source, though only Wikipedia, which cannot carry class S alone. "Left alone" still carries the condition, so nothing false is spoken. | Wikipedia "Tidal acceleration" (fetched): "the slowdown of Earth's rotation is not occurring fast enough for the rotation to lengthen to a month before other effects make this irrelevant". `review-v4-response.md` Principal check item 2. | No spoken change required. Correct the recorded reason to "Wikipedia only, not enough for class S" so a later pass does not treat the statement as unsourced. |

No finding on: L25, L28, L38, L39, L53, L57, L73, L93 wording, L107, L111, L114 wording. Each says no more than the fetched page or the recomputed arithmetic (details below).

## The 15 findings of review-v4.md

| id | v4 finding | state | v5 line and basis |
|---|---|---|---|
| M1 | Slow-fade answer on Wikipedia alone (v4 L39, L106) | fixed | L39 and L107 now cite F-10.4 (NOAA, fetched: "bulges at the equator due to the centrifugal force created by the earth's constant rotation") and F-10.6 (NASA, fetched: "consistency of caramel", "viscous mixture of molten rock"), class P, worded "would". The step is written in the pass 6 status. |
| M2 | Braking end state tagged S | fixed | L115 is `[F-22.7, F-22.2, F-22.3, P]`. The F-22.7 summary now says "one of three outcomes", which matches the fetched PDF: "We find three possible outcomes: either i) the system is still evolving, such as our own, ii) the system is in the double synchronous state ..."; "The current Earth-Moon system belongs to the first category". See N5 (Kepler row) and N8. |
| L1 | "Rock flows too, over geological time" | fixed | L38 uses the reviewer's wording. No timescale is spoken. |
| L2 | "At first" weight rise | fixed | L28: "For anything held still on the stopped ground". 0.0339/9.7805 = 0.347% recomputed. |
| L3 | "that" is ambiguous over latitude | fixed | L25: "the equator's figure". A2.17 recomputed (below). |
| L4 | NASA 2015 sentence joined two statements | fixed | L111 now gives them as two statements, matching the fetched page ("is about 86,400.002 seconds long"; "Scientists estimate that the mean solar day hasn't been 86,400 seconds long since the year 1820 or so"). |
| L5 | 1.78 ms/cy tense and conduit | fixed | L114 names the record ("ancient and medieval eclipse records") and keeps the caveat ("other records give a lower figure"; 1.09 ms/cy for 1680 to 2020 in the fetched abstract). F-23.8 note added. See N3 (lineage). |
| L6 | L92 and L111 (v4) S on Wikipedia alone | fixed | L93 is class D with F-33. The fetched NASA chapter 5 page gives "a period of 23 hours 56 minutes 4 seconds" and "hangs seemingly motionless above a point on Earth", and contains no "35,786" (searched). The post-2020 line is cut and replaced by NASA's own sentence (L112; see N1). |
| L7 | L58 (v4) half sourced | fixed, differently | The principal tagged it `[meta]`. See N4. |
| L8 | "NASA says" covered a Wikipedia clause | fixed | Split into L72 and L73. F-34 (fetched PDF) contains "shows that the velocity field is invariant along the rotation axis if this balance holds" and "rigid cylinders rotating about Earth's axis of rotation, called geostrophic cylinders". "Helps" stays within it. See N2 for L72. |
| L9 | "exactly" | fixed | L53: "almost to the second". A2.18 recomputed (below). |
| L10 | "nearest real example" | fixed | L57: "The closest real example to us". |
| L11 | 600 Ma lineage, F-10.8 21 h quote | fixed (register only) | The F-10.7 and F-10.8 notes record one lineage and the 21 h quote. Fetched PDF Table D.2: "Elatina Williams (1997, 2000) 0.620 ... 22.27 ± 0.23"; Wikipedia: "21.9±0.4 hours" and "about 21 hours at 600 Myr ago". |
| L12 | Ending: lengthened month, not reached | partly | "a lengthened month" is fixed. The not-reached clause was added and then cut by the principal; see N8. |
| L13 | Register, response and checker hygiene | partly | A2.8 and A2.13 are corrected, and the NUMWORDS entry is removed (no "billion" entry remains). The `review-v3-response.md` header is left by decision. The new per-sentence audit is weak (N7), and new stale text appeared in the v4 response and the pass 6 status (N6). |

## Checks on new and changed sentences, hedges and transitions

- **Hedges.** None were removed between v4 and v5. "By one estimate" (L37), "would" (L38, L39, L107), "left alone" (L115) and the record caveat (L114, reworded) stay. "At first" (v4 L28) was removed on purpose: it was wrong, not a hedge. The removed "Since 2020 ..." line was a claim, not a hedge.
- **Unread or unknown rows.** No spoken sentence cites a row that is not `opened`. F-23.5 (post-2020) is no longer spoken. Stephenson et al. 2016 is not opened and is relayed through F-23.8 and F-23.7, which is recorded (N3 asks for the lineage note).
- **Derived sentences.** L25 (A2.1, A2.10), L53 (A2.4, A2.18) and L93 (A2.5) name their arithmetic. L93 lacks the law row (N5).
- **Numbers.** No spoken number changed between v4 and v5 except removals. 35,786 (L93) is in F-25.2 and A2.5. 86,400 and 1820 (L111) are on the fetched NASA page.
- **Transitions read aloud.** L57 → L58 → L59 ("Unlike the Moon, Earth would still have its air ... But its day would be about twelve times as long as the Moon's") works. L111 → L112 works except for the word in N1. L113 → L114 → L115 ("that braking") still points back to L113. I found no contradiction between a new line and any other line.

## Arithmetic recomputed (python3, standard library)

- A2.17: v_eq = 2π × 6,378.137 km / 23.9345 h = 465.10 m/s (1,674.4 km/h). The ratio to 100 m/s is 4.651 at 0°, 4.028 at 30°, 3.289 at 45° and 2.326 at 60°, and it equals 4 at 30.68°. This matches the register (4.65, 4.03, 3.29, 2.33, 30.7°).
- A2.18: with Y = 365.256 d, solar day = Y/(Y/T − 1). T = 86,164.20 s (NASA 23.9345 h) gives 86,400.10 s; T = 86,164.09 s gives 86,399.99 s; T = 86,164 s (F-33, 23 h 56 min 4 s) gives 86,399.90 s. This matches the register. "Almost to the second" holds for all three.
- A2.5 (cross-check for L93): with GM = 398,600 km³/s² (NSSDC sheet "0.39860") or 398,600.4418, and T = 86,164.0 to 86,164.2 s, the altitude is 35,786.0 to 35,786.1 km.

## Pages fetched (curl -sS -m 60 -L, 2026-12-16, all returned content; text extracted locally)

- NASA Goddard, "NASA Explains Why June 30 Will Get Extra Second" (F-23)
- NASA Science, Basics of Space Flight chapter 5-1 (F-33)
- NASA Science, Moon tides (F-21.5)
- NASA Science, Earth facts (F-10.6, F-18.5)
- NOAA, "Is the Earth round?" (F-10.4)
- NSSDC Earth fact sheet (F-01.3, F-02.2, F-04.3, F-07.2, GM) and Moon fact sheet (F-15.2, F-15.3, F-22.3)
- arXiv 1210.1640 abstract and PDF (F-22.7)
- arXiv 2110.09037 abstract (F-23.8)
- arXiv 2504.10941 abstract (F-22.6)
- arXiv 1905.10416 abstract and PDF (F-34; authors Deguen and Lasbleis confirmed)
- arXiv 2207.00438 PDF (F-10.7, Tables D.1 and D.2)
- Wikipedia: Tidal acceleration (F-10.8, F-22.2, F-23.7, refs 32 to 35), Earth's rotation (F-10.8, F-23.3, F-23.5), Dynamo theory (F-18.3, F-18.4), Equatorial bulge (F-10.2, F-10.3), Geostationary orbit (F-25.2)

Pages I could not fetch: none. Every page I tried returned content. I did not use WebFetch; curl through the session proxy worked.

## What I did not check

- I did not fetch the primary papers behind the relayed figures: Stephenson, Morrison & Hohenkerk 2016, Williams 1997 and 2000, and Williams & Boggs 2016. N3's lineage point rests on Wikipedia's reference list, which I did see.
- Rows unchanged since v4 and not newly cited (F-13.2, F-17.x, F-19.x, F-20.x, F-21.2, F-21.4, F-27, F-28.2, F-30, F-30.2, F-31, F-32, P-01 to P-07). I did not re-read these for this pass.
- The writer's statement that arXiv and the nasa.gov and nist.gov search pages gave nothing usable for the post-2020 speed-up. I did not repeat those searches.
- The direction manifest, beyond confirming that its runtime line says 9:30 and that shot 29 dropped the post-2020 marker. Visuals, audio and the Esri page are outside this review.
- Sentences that did not change between v4 and v5. They were not re-reviewed.
- I made no paid call, no commit and no push. This file is the only file I wrote. The checker experiment in N7 ran on copies in my scratchpad.
