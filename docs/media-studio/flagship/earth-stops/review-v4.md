**Verdict: ACCEPT WITH FIXES** (0 HIGH, 2 MEDIUM, 13 LOW). I found no false statement that would mislead a viewer. Two sentence groups still rest on less than the contract asks for. Both concern the two edits the principal made, and both can be fixed by changing a tag or a few words.

# Independent factual review of `script-v4.md` (2026-12-16)

Scope:
- The whole of `script-v4.md`, read fresh.
- The 15 findings of `review-v3.md`.
- The two principal edits recorded in `review-v3-response.md`.
- The pass-5 rows of the register, checked against their pages.

Line numbers refer to `script-v4.md`. "Reviewer's estimate" marks any statement of mine that no opened page makes.

Checker: `python3 -I check-script-v4.py`, run from this folder, exit code 0:

```text
spoken words: 1332
tagged sentences: 73; factual: 50; meta: 20; unknown: 3
factual by class: S 16, D 21, P 11, M 2
words before case one begins: 75 (limit 75, about 30 s)
hook words (first 15 s, at 150 wpm = 37 words): 37
minutes at 150 wpm: 8.9
problems: none
```

The checker tests tag form, whether rows are opened, word counts and the number audit. It does not test whether a row actually carries its sentence, so its "problems: none" says nothing about the findings below.

## Findings

### MEDIUM

**M1. L39 and L106: the slow-fade answer still rests on Wikipedia alone. The principal's rewording fixed only its neighbour, L38.**

- L39: "So if the spin fades slowly, the rock keeps pace and rounds out along with the sea." [F-10.3, F-10.6, P-06, P]
- L106: "If the spin faded slowly, the rock would round out along with the sea, and only a faster collapse would send water toward the poles." [F-10.3, P-06, P]

What is wrong:
- Contract open item 1 says this step "rests on one Wikipedia passage (F-10.3). An institutional or primary source must be read at first hand, or the sentence is cut."
- The principal reworded L38 into a hedged class-P inference built on NOAA (F-10.4) and NASA (F-10.6).
- The two sentences that carry the same claim were left as they were. L39 says it flatly ("keeps pace"). L106 is in "The answer" and cites no institutional row at all: F-10.3 and P-06 are both Wikipedia pages.
- So the open item is closed in the sentence that matters least and still open in the two that state the conclusion.

Evidence: script tags. Register rows F-10.3 and P-06 (host en.wikipedia.org) and F-10.4 and F-10.6 (NOAA, NASA). Contract, "Open items", item 1.

Smallest fix:
- Give L39 and L106 the same footing as L38. Add F-10.4 and F-10.6 to both tags and point them to the pass-5 step in `sources.md`.
- Hedge L39 to match L38: "So if the spin faded slowly, the rock would keep pace and round out along with the sea."
- Alternatively, the principal records these two sentences as an exception, by name.

**M2. L114: "Left alone, that braking would end when a day matched the Moon's month, not at a standstill." [F-22.7, F-22.2, S]. The sentence is class S, but the primary row does not make this statement.**

What is wrong:
- Class S requires "a statement an institutional or primary page makes", with two sources where the film leans on it. This is the closing line of the film.
- I re-read F-22.7 (Brasser, Ida & Kokubo 2012, arXiv 1210.1640, PDF). It does not say the Earth-Moon braking ends when a day matches the month:
  - It lists "generally three outcomes: i) the system is still evolving, ii) the system is in the double synchronous state, or iii) the planet has no satellite".
  - It says "The current Earth-Moon system belongs to the first category".
  - It says that, within 4.5 Gyr, the move to the double synchronous state happens "at slightly larger satellite mass (m_s ~ 0.02 m_p) than the lunar mass".
- The paper defines the double synchronous state ("A ratio of 1 means the system is in the double synchronous state"). It does not apply it to our future.
- Only Wikipedia (F-22.2) states it for Earth: "If other effects were ignored, tidal acceleration would continue until the rotational period of Earth matched the orbital period of the Moon."
- The physics is standard tidal theory and is right (reviewer's knowledge). Under the contract, though, this is a principle applied to Earth (class P), not a sourced statement (class S).
- Register row F-22.7 also overstates the paper. It says "the end state is the 'double synchronous state'", but in the paper this is one of three outcomes, depending on the satellite's mass.

Smallest fix:
- Re-tag as class P: [F-22.7, F-22.2, P].
- Write the step in `sources.md`: an isolated planet-moon pair can stop exchanging spin only at the double synchronous state (F-22.7), and F-22.2 applies this to Earth and the Moon "if other effects were ignored".
- Correct the F-22.7 summary to "one of three outcomes".
- No change to the spoken words is needed. See also L12.

### LOW

**L1. L38, the principal's bulge rewording: "Rock flows too, over geological time, so as the spin eased the bulge would have eased with it." [F-10.4, F-10.6, F-10.3, P].**

The rewording is an honest inference, and right in direction:
- NOAA gives rotation as the cause of the bulge (re-fetched: "Our planet's diameter bulges at the equator due to the centrifugal force created by the earth's constant rotation").
- NASA says the mantle has "the consistency of caramel" (re-fetched).
- "Would have" marks it as an inference.

It still says a little more than these rows carry:
- "Over geological time" is a timescale that no opened row gives. The register itself says "no timescale for rock flow was found on an allowed host".
- The NASA quote is about the mantle only. That the whole solid shape, rigid outer shell included, follows the spin is the step we add. Reviewer's knowledge: the outer shell is elastic, and Earth's present flattening is slightly larger than the equilibrium value for today's spin, which is the old "fossil bulge" debate. So "eased with it" is right as a first approximation only.
- "Too" points back at nothing: no earlier sentence says the water flows.

Fix: "Rock in Earth's mantle can flow, so as the spin eased, the bulge would have eased with it." This drops "over geological time" and "too". Alternatively, keep "over geological time" and mark it in the register as an unquantified qualifier.

**L2. L28: "At first, weight at the equator would rise by only about a third of a percent." [F-06.2, A2.2, D].**

In case one, L24 has just said that anything not fastened down keeps moving east at the ground's old speed. Something still moving at 465 m/s around the axis keeps the same centrifugal term, so its weight does not change "at first". The 0.35% rise applies to things held still on the stopped ground, or to things once they have stopped. The number is right (recomputed 0.347%); the timing word is not.

Fix: "For anything held still on the stopped ground, weight at the equator would rise by only about a third of a percent."

**L3. L25: "For scale, that is more than four times the fastest wind speed NASA lists for today's Earth." [F-04.3, A2.10, D].**

"That" refers to the latitude-dependent speed of L23 and L24. The ratio is 4.65 at the equator, 3.29 at 45° and below 4 beyond about 30.7° latitude (recomputed: acos(400/465.1) = 30.7°). As heard, "that" can mean the 45° figure that was spoken last.

Fix: "For scale, the equator's figure is more than four times ...".

**L4. L110: "NASA reported in 2015 that since around 1820 the average day had been longer than 86,400 seconds, by about two milliseconds." [F-23, S].**

The NASA page (re-fetched) says something different. It says the mean solar day "is about 86,400.002 seconds long" (in 2015), and separately that it "hasn't been 86,400 seconds long since the year 1820 or so". The script joins the two, so NASA seems to say the excess has been about 2 ms throughout since 1820. That is not what NASA says. Reviewer's knowledge: in the late nineteenth century the day was at times shorter than 86,400 s.

Fix: "NASA reported in 2015 that the average day was about two milliseconds longer than 86,400 seconds, and had not been exactly 86,400 seconds since around 1820."

**L5. L113: "Overall, the day is growing longer by a little under two thousandths of a second a century, though the figure depends on the record used." [F-23.8, F-23.3, S].**

- 1.78 ms per century is the 2,700-year average of the eclipse record (Stephenson et al. 2016, quoted in F-23.8). The same abstract gives 1.09 ms per century for 1680 to 2020, which is "about one", not "a little under two". The present tense "is growing" therefore picks the long-run figure. The caveat at the end of the sentence covers this only partly.
- The F-23.8 paper is a conduit for the eclipse figure, not its primary source. Its abstract (re-fetched) argues that the gap between the records bears on "a local cosmological expansion", which is a minority line of argument, and the register does not say so.

Fix: "Averaged over the last few thousand years, the day has grown longer by a little under two thousandths of a second a century, though the figure depends on the record used." In F-23.8, add a note that the paper relays Stephenson et al. 2016 and that its own thesis is not relied on.

**L6. L92 and L111 are class S on Wikipedia alone, the same gap as review-v3 M4.**

- L92: "Today a satellite 35,786 kilometres above the equator hovers over one spot." [F-25.2, S]. A2.5 computes 35,786.0 km from NASA constants.
  Fix: re-tag [F-25.2, F-30.2, A2.5, D].
- L111: "Since 2020, Earth has even spun slightly faster at times." [F-23.5, S]. Wikipedia only.
  Fix: open an institutional page (for example IERS or NIST, if allowed), or have the principal record the exception.

**L7. L58: "Earth would keep its air, which the Moon lacks." [F-15.2, S].**

F-15.2 supports only the Moon half of the sentence. That Earth keeps its air follows from the definition at L15 (gravity unchanged) and L27 (escape speed). No row states it, so as tagged the sentence is half sourced.

Fix: tag [F-15.2, F-07.2, A2.10, D], or turn the first clause into framing: "Unlike the Moon, Earth would still have its air" [F-15.2, S], with the definition as the basis.

**L8. L72: "NASA says Earth's rapid rotation and molten nickel-iron core give rise to the field, and rotation helps organise the liquid iron into columns along the axis." [F-18.3, F-18.4, F-18.5, S].**

As heard, "NASA says" also covers the second clause. That clause comes from Wikipedia's "Dynamo theory" (F-18.3, F-18.4); the NASA page (re-fetched) has only the first clause.

Fix: end the NASA sentence after "the field" and start a new one: "Rotation also helps organise ...".

**L9. L53: "Do the same sum for today's spinning Earth, and it gives NASA's 24-hour day exactly." [F-02.2, F-31, A2.4, D].**

A2.4 uses a sidereal day of 86,164.09 s, which no tagged row gives. With NASA's own 23.9345 h (86,164.2 s, F-02.2), the same sum gives 86,400.10 s (recomputed). With 86,164.09 s it gives 86,399.99 s. Either way it agrees to about a tenth of a second. "Exactly" overstates the agreement for rounded inputs.

Fix: drop "exactly", or say "almost to the second".

**L10. L57: "The nearest real example is the Moon, which has almost no air ..." [F-15.2, F-15.3, A2.11, D].**

"Nearest real example" is a ranking that nothing supports, and it can be heard as "the closest analogue". Mercury (solar day 175.9 d, F-20.6) has a longer day, and Venus keeps an atmosphere. Read as "closest to us", it is true but ambiguous.

Fix: "The closest real example to us is the Moon ...".

**L11. L37: "Some six hundred million years ago, by one estimate, a day lasted about twenty-two of today's hours." [F-10.7, F-10.8, S].**

The figure is right, and "by one estimate" is honest. Both rows are confirmed:
- arXiv 2207.00438, Table D.2: "Elatina Williams (1997, 2000) 0.620 ... 22.27 ± 0.23". The caption says the values are "derived from the observed quantities using the model".
- Wikipedia: "620 million years ago: the day was 21.9±0.4 hours". Wikipedia "Earth's rotation": "about 21 hours at 600 Myr ago".

Two problems with the register:
- Reviewer's knowledge: both rows go back to the same data, Williams's analysis of the Elatina rhythmites, so under gate A3 they are one lineage, not two.
- F-10.8's second quote ("about 21 hours at 600 Myr") supports 21 hours, not 22.

Fix: note in F-10.7 and F-10.8 that they are one lineage and that the 600-Myr compilation gives about 21 h. No change to the spoken words.

**L12. L114, the ending: "a day matched the Moon's month".**

- The month then would not be today's 27 to 29.5 days. Conserving angular momentum, the shared day and month come out at about 47 of today's days, with the Moon about 1.44 times as far away as now (reviewer's own calculation, two bodies, Sun ignored; no opened page). A listener may picture a 27-day day.
- With the vaporisation line cut, the film now ends without saying that this end point will not actually be reached. F-22.2 says the slowdown "is not occurring fast enough ... before other effects make this irrelevant". "Left alone" carries this only implicitly.

Fix: "Left alone, that braking would end only when a day matched a lengthened month, not at a standstill, and other changes would come long before that." The register already supports the last clause (F-22.2, re-fetched quote).

**L13. Register and response hygiene.**

- The header of `review-v3-response.md` still gives the pre-cut counts (1,354 words, 74 sentences, S 18, P 10) and cites "L115", which no longer exists.
- A2.13 in `sources.md` still says "spoken as 'about twelve times longer'". The script now says "as long as".
- A2.8 still says the film speaks "about 590 exajoules", which it does not.
- The checker's NUMWORDS list keeps the cut "one to one and a half billion years" entry.
- The checker's digit audit passes any digit group that appears anywhere in the register (for example "12", "25", "2024"). It cannot show that a number comes from the row the sentence cites.

Fix: update the stale text. Optionally, audit digits against the cited rows only.

## The two principal edits, judged on their merits

1. **Bulge sentence (L38).** It is an honest, hedged inference. Its direction is carried by NOAA (rotation causes the bulge) and NASA (the mantle flows), and it is physically right as a first approximation. It adds a timescale ("over geological time") that no row gives, and it extends "the mantle flows" to "the bulge follows" without saying so; see L1. The bigger problem is that the edit was not carried to L39 and L106, which say the same thing more strongly on Wikipedia alone (M1). Moving L38 from S to P is right. It does not close open item 1 while L39 and L106 stand as they are.
2. **Braking end state (L114).** The physics is right, and "left alone" matches Wikipedia's condition "If other effects were ignored". It is not class S under the contract. The peer-reviewed row (F-22.7) gives the double synchronous state as one possible outcome for planet-moon pairs and classes the real Earth-Moon system as "still evolving". Only Wikipedia (F-22.2) states the end point for Earth. As class P, with the step written out, it would meet the contract (M2).

## The 15 findings of review-v3.md

| id | v3 finding | status | basis (v4 text and register) |
|---|---|---|---|
| M1 | 2 ms a century given to the Moon's braking alone | fixed | L112 gives the cause without a number. L113 gives the net figure (F-23.8 1.78 ms/cy, F-23.3 1.7). Re-fetched quotes present. See L5 on tense and source. |
| M2 | 20 h at 500 Ma too low | fixed | L37: about 22 h, about 600 Ma (F-10.7 22.27 h; F-10.8 21.9 h). See L11 on lineage. |
| M3 | NOAA no-rotation picture placed in case three | fixed | L65: "with the equator heated as today"; no wind claim for case three. |
| M4 | Class S sentences on Wikipedia alone | partly fixed | Day length (F-10.7), braking cause and rate (F-22.6, F-21.5, F-23.8) now have primary or institutional rows. The vaporisation line is cut. L38 is moved to P. Still open: L39 and L106 (M1), L114 (M2), and L92 and L111 (L6), which share the same gap. |
| L1 | "take a whole year to do it" | fixed | L52: "come back round only once a year". |
| L2 | unspoken L5 wording | fixed | L5: "only there does the day stay a year long". |
| L3 | claims tagged [meta] | fixed | L50 is class D. L58 is class S with F-15.2 (half sourced, see L7). L108 is "None of this is a forecast." [meta]. |
| L4 | missing F-32 and A2.14 tags | fixed | L52 tags include them. |
| L5 | bulges "lined up" against "lag" | fixed | L87: "trailing slightly behind it". F-21.5 (re-fetched) also says today's bulges sit "a little ahead" of the Moon. |
| L6 | "in" 30,000 years | fixed | L73: "over about 30,000 years". |
| L7 | "twelve times longer" | fixed | L59: "twelve times as long" (12.37 recomputed). Register A2.13 is stale (L13). |
| L8 | double "by" | fixed | Split into L110 and L111. The new paraphrase has its own problem (L4). |
| L9 | repeated sea sentence | fixed | Cut. |
| L10 | "same sum" points at nothing | fixed | L53 reworded. See L9 on "exactly". |
| L11 | three [unknown] lines read as a refrain | fixed | L29, L56 and L77 are now worded differently. |

## What I checked

1. I read `script-v4.md` in full, the contract, `review-v3.md`, `review-v3-response.md`, every register row the script cites, and A2 with its rerun blocks.
2. I re-fetched these pages with `curl -sS -m 40 -L` on 2026-12-16, all reachable (allowed hosts only), and checked each quoted phrase in the page text:
   - F-10.7: arXiv 2207.00438 abstract and PDF via pdftotext. Table D.2 Elatina rows 22.27 and 20.56; Table D.1 Luoyixi 21.82 and Alum shale 21.99; the model-derived caption is present.
   - F-10.8 and F-23.7: Wikipedia "Tidal acceleration" ("21.9±0.4 hours", "+2.4 ms/d/century", "+1.72 ± 0.03", "-0.7 ms/d/cy", "If other effects were ignored ...", the Phobos passage). Wikipedia "Earth's rotation" ("about 21 hours at 600 Myr ago", 1.7 and 2.3 ms per century, faster from 2020).
   - F-21.5: NASA Science Moon tides ("the Moon is the biggest influence on Earth's tides because of its proximity", "a little ahead of it", "a little less than half").
   - F-22.6: arXiv 2504.10941 abstract (quote present).
   - F-22.7: arXiv 1210.1640 abstract and PDF (quotes present; see M2 for what the paper does not say).
   - F-23.8: arXiv 2110.09037 abstract (1.09 and 1.78 present) and the conclusion of the abstract.
   - Also F-10.3 (Wikipedia "Equatorial bulge"), F-10.4 (NOAA earth-round), F-10.6 and F-18.5 (NASA Earth facts) and F-23 (NASA 2015 Goddard article).
3. I recomputed the following with python3, standard library only:
   - Equatorial speed 1,674.4 km/h; 1,184.0 km/h at 45°.
   - Escape ratio 24.05; wind ratio 4.65, which falls below 4 beyond 30.7°.
   - Centrifugal share of gravity 0.347%.
   - Solar-day check 86,399.99 s with A2.4's sidereal day and 86,400.10 s with NASA's.
   - Tide interval 13.66 d; Moon-day ratio 12.37; Sun's drift 0.9856° a day; Moon's drift 13.18° a day.
   - Spin energy 2.137e29 J, or 3.61e8 years at 592.22 EJ a year; Moon temperatures -178 °C and +117 °C.
   - Reviewer's estimate only: double synchronous day about 47 d.
4. I ran `check-script-v4.py`; output above.

## What I could not check

- I did not open the primary papers behind the day-length and braking figures: Williams 1997 and 2000 (Elatina rhythmites), Stephenson, Morrison & Hohenkerk 2016, and Williams & Boggs 2016. The "one lineage" point in L11 rests on my own knowledge, not on a page.
- No opened page gives a timescale for the solid Earth's bulge to relax, or the size of the fossil bulge. The remarks in L1 are reviewer's knowledge.
- No opened page gives the Earth-Moon double synchronous period. The 47-day figure in L12 is my own calculation.
- I did not re-fetch rows that earlier reviews cleared and that v4 did not change: the NSSDC fact sheets, F-15.2, F-17.2 to F-17.4, F-18.3, F-18.4, F-19.2 and F-19.3, F-20.x, F-21.2, F-21.4, F-25.2, F-30, F-30.2, F-31, F-32, P-01 to P-07. For these I relied on the register's quotes and on review-v3's re-fetch.
- The Esri page is still unread (contract open item 4). The owner's visual references are outside this review.
- I ran no spending and no paid API, and made no commit or push. I edited no existing file; this file is the only one I wrote.
