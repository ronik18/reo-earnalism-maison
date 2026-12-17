# Freeze-readiness audit of script v6 (17 December 2026)

Scope: `script-v6.md`, 1,374 words, 74 sentences, of which 51 are factual (S 14, D 23, P 12, M 2). Auditor: a worker session, adversarial reading. Nothing in `script-v6.md` was edited. Proposed text: `script-v7-proposed.md`. Companion: `direction-manifest-v2-proposed.md`.

## Result

- Sentences READY: 41 of 51 (one of them, line 87, with a tag-only fix).
- Sentences NOT READY: 10 (lines 38, 39, 52, 57, 58, 76, 88, 99, 107, 108).
- A v7 is proposed, with ten spoken-sentence changes and two tag-only changes (C1 to C11 at the top of `script-v7-proposed.md`). It is 1,376 words, 569.4 s (9:29) at 145 wpm; checker exit 0.
- The v6 and v7 checkers both exit 0. The checker proves digit and tag mechanics only; it cannot prove that a source says what a sentence says. This audit does that by reading.

## Method

1. Each factual sentence was split into its claims. Each claim was matched to its tag rows in `sources.md` and to the page text. A sentence is READY only when every claim is S (an opened page says it), D (arithmetic from sourced constants, shown in `sources.md`), P (an opened statement of a textbook law, no added magnitude) or M (a named, opened model).
2. Adversary checks: any magnitude, any "so", "because", "would" and any comparison ("closest", "more than") that the opened page does not make. Quantities were recomputed where the sentence adds a number.
3. Column "register status" is the register's own record of whether the row was opened at first hand. All 121 cited ids are recorded `opened` or are arithmetic items. A trailing * marks a row I re-opened on 17 December 2026 and checked against the sentence.

## What was and was not opened in this audit

Opened and quoted again (17 December 2026): the NASA Earth and Moon fact sheets and NASA pages F-10.6, F-18.5, F-20.2, F-20.5, F-21.5, F-22.5, F-23, F-30, F-30.2, F-33, P-01, P-05; NOAA F-10.4, F-17.4, F-21.2, F-21.4; Wikipedia F-02.3, F-03, F-10.2, F-10.3, F-10.8, F-17.2, F-17.3, F-18.3, F-18.4, F-20.4, F-22.2, F-25.2, F-27, F-28.2, F-31, F-32, P-03, P-04, P-06, P-07; arXiv F-10.7, F-19.2, F-19.3, F-34, F-22.6, F-22.7, F-23.8 (abstract); PMC F-35.

Not opened or not verified, stated plainly:
- export.arxiv.org and www.energyinst.org: refused by the proxy (403); not opened.
- P-02 (Wikipedia, Galilean invariance): HTTP 429; not re-read. The register records it opened.
- The publisher host of F-35 (royalsocietypublishing) was not tried; the PMC copy was read.
- No institutional page states a mantle relaxation time under spin-down, or an atmospheric-retention law. Where a sentence needed one, it is reworded, not defended.
- The Venus-dynamo study behind F-20.4 was not opened.
- The Moon's orbital angular momentum used in A2.19 comes from the NASA Moon sheet (mass, semimajor axis), read but not registered as its own row.
- Rows I did not re-open (the register's record stands): the remainder of the cited ids not starred in the table.

## Register defects found (also appended to `sources.md`, section PASS 8)

- F-22.5 claim cell cites a "synchronous radius"; the NASA Phobos page has no such text. Page supports only "nearing Mars 1.8 m per 100 years" and "orbits Mars three times a day".
- F-17.4 note, F-23.8 (journal version is Astrophys Space Sci 366, 101), F-10.7 (Sonett and Chan year 1998) and P-07 (its own caveat: weak because those moons are very small) carry small recorded errors or caveats.
- F-10.7 and F-10.8 are one lineage, not two independent sources.
- New rows F-36 (Barker 2025, arXiv 2504.10941, tidal-torque sign rule), F-37 (NASA Phobos), F-38 (NASA Earth fact sheet, atmosphere mass); new derivations A2.19 (tidal-torque sign, with an angular-momentum supply check) and A2.20 (where the Sun rises on a non-rotating Earth).

## Table: every factual sentence of script v6

| Line | Sentence | Class | Tags | Register rows (opened at first hand per the register; * re-opened in this audit) | Verdict |
|---|---|---|---|---|---|
| 9 | Stand on the equator and you are moving east at about 1,674 kilometres an hour. | D | F-01.3, A2.1 | F-01.3 opened *; A2.1 (our arithmetic, shown in sources.md) | READY |
| 10 | Calm air and calm sea are moving with you. | P | P-02 | P-02 opened | READY |
| 21 | Newton's first law says a body keeps moving as it was unless a force acts, so the air and the sea carry on east, like passengers when a bus brakes. | P | P-01 | P-01 opened * | READY |
| 22 | Over the stopped ground they start out moving east at the ground's old speed: up to 1,674 kilometres an hour at the equator. | D | P-01, A2.1 | P-01 opened *; A2.1 (our arithmetic, shown in sources.md) | READY |
| 23 | That speed shrinks with the cosine of latitude, to about 1,184 kilometres an hour at forty-five degrees and nothing at the poles. | D | F-03, A2.1 | F-03 opened *; A2.1 (our arithmetic, shown in sources.md) | READY |
| 24 | Anything not fastened down, a car, a boulder, a person, would start out moving east over the ground at that speed. | D | P-01, A2.1 | P-01 opened *; A2.1 (our arithmetic, shown in sources.md) | READY |
| 25 | For scale, the equator's figure is more than four times the fastest wind speed NASA lists for today's Earth. | D | F-04.3, A2.1, A2.10 | F-04.3 opened *; A2.1 (our arithmetic, shown in sources.md); A2.10 (our arithmetic, shown in sources.md) | READY |
| 27 | Nothing would be flung into space, because escape speed is twenty-four times the speed of the spin. | D | F-07.2, A2.10 | F-07.2 opened *; A2.10 (our arithmetic, shown in sources.md) | READY |
| 28 | For anything held still on the stopped ground, weight at the equator would rise by only about a third of a percent. | D | F-06.2, A2.2 | F-06.2 opened; A2.2 (our arithmetic, shown in sources.md) | READY |
| 30 | And the stop would not be final, because spin cannot simply vanish: the air, the sea and the core would still carry theirs, and would hand some of it back to the ground. | P | P-03 | P-03 opened * | READY |
| 35 | Earth is not a perfect sphere: its equatorial radius is 6,378 kilometres and its polar radius 6,357, so the equator bulges out by about twenty-one kilometres. | D | F-08.3, A2.3 | F-08.3 opened *; A2.3 (our arithmetic, shown in sources.md) | READY |
| 36 | That bulge is due to the centrifugal force of Earth's rotation. | S | F-10.2, F-10.4 | F-10.2 opened *; F-10.4 opened * | READY |
| 37 | Some six hundred million years ago, by one estimate, a day lasted about twenty-two of today's hours. | S | F-10.7, F-10.8 | F-10.7 opened *; F-10.8 opened * | READY (Advisory: the 20.56 to 22.27 h spread in F-10.7 is why 'by one estimate' is needed; it is present.) |
| 38 | Rock in Earth's mantle can flow, so as the spin eased, the bulge would have eased with it. | P | F-10.4, F-10.6, F-10.3 | F-10.4 opened *; F-10.6 opened *; F-10.3 opened * | NOT READY: 'can flow' is sourced (F-10.6, NASA: viscous mantle), but 'would have eased with it' asserts the mantle kept pace with the spin; no opened page gives a relaxation timescale. Fix C1: 'could have eased'. |
| 39 | So if the spin faded slowly, the rock would keep pace and round out along with the sea. | P | F-10.3, F-10.4, F-10.6, P-06 | F-10.3 opened *; F-10.4 opened *; F-10.6 opened *; P-06 opened * | NOT READY: Decision 1. Only F-10.3 (uncited Wikipedia sentence) says anything direct; 'slowly' and 'faster than rock can flow' define each other, and 'So' asserts a cause no page makes. Fix C2. |
| 40 | Only a spin-down faster than rock can flow would strip the water of part of what holds it at the equator, and then the sea would tend to move toward the poles, relative to the land. | P | F-10.2, P-06 | F-10.2 opened *; P-06 opened * | READY |
| 49 | Today one turn against the stars takes 23 hours 56 minutes, yet the Sun needs 24 hours to come back round. | S | F-02.2, F-02.3 | F-02.2 opened *; F-02.3 opened * | READY |
| 50 | With no turning, the stars would stand still in the sky. | D | F-32, A2.14 | F-32 opened *; A2.14 (our arithmetic, shown in sources.md) | READY |
| 51 | Stop the turning, and the Sun would still move, because we still circle it: a little less than one degree eastward a day against the fixed stars. | D | F-32, A2.14 | F-32 opened *; A2.14 (our arithmetic, shown in sources.md) | READY |
| 52 | So it would rise in the west, set in the east, and come back round only once a year. | D | F-13.2, F-31, F-32, A2.4, A2.14 | F-13.2 opened *; F-31 opened *; F-32 opened *; A2.4 (our arithmetic, shown in sources.md); A2.14 (our arithmetic, shown in sources.md) | NOT READY: 'rise in the west' is not universal. A2.20: poleward of 66.56 degrees the Sun rises in the east at some longitudes (97.9% of the globe, area-weighted, has a western-half sunrise). Fix C4: 'almost everywhere'. |
| 53 | Do the same sum for today's spinning Earth, and it gives NASA's 24-hour day almost to the second. | D | F-02.2, F-02.3, F-31, A2.4, A2.18 | F-02.2 opened *; F-02.3 opened *; F-31 opened *; A2.4 (our arithmetic, shown in sources.md); A2.18 (our arithmetic, shown in sources.md) | READY |
| 54 | Almost anywhere you stood, the Sun would be up for about half the year and down for the other half. | D | F-13.2, A2.12 | F-13.2 opened *; A2.12 (our arithmetic, shown in sources.md) | READY |
| 55 | The Moon would race ahead of the Sun, round the sky once in about 27 days. | D | F-15.3, A2.15 | F-15.3 opened *; A2.15 (our arithmetic, shown in sources.md) | READY |
| 57 | The closest real example to us is the Moon, which has almost no air: its day lasts about twenty-nine and a half of ours, and NASA gives its equator a range from about minus 178 to plus 117 degrees Celsius. | D | F-15.2, F-15.3, A2.11 | F-15.2 opened *; F-15.3 opened *; A2.11 (our arithmetic, shown in sources.md) | NOT READY: 'closest real example to us' is a comparison no source makes; Mercury's solar day (175.9 d, A2.16) is closer to a year than the Moon's 29.5 d. Fix C7. |
| 58 | Unlike the Moon, Earth would still have its air, since we leave gravity alone. | D | F-15.2, F-07.2, A2.10 | F-15.2 opened *; F-07.2 opened *; A2.10 (our arithmetic, shown in sources.md) | NOT READY: 'would still have its air, since we leave gravity alone' is a causal prediction. No opened page states an atmospheric-retention law or models a year-long day, and L56 carries an [unknown]. Fix C8 (state what is known today). |
| 59 | But its day would be about twelve times as long as the Moon's. | D | F-13.2, F-15.3, A2.13 | F-13.2 opened *; F-15.3 opened *; A2.13 (our arithmetic, shown in sources.md) | READY |
| 65 | NOAA's textbook picture, with the equator heated as today, is that without rotation the atmosphere would only circulate between the poles and the equator in a simple back-and-forth pattern. | S | F-17.4 | F-17.4 opened * | READY (Advisory: 'equator heated as today' scope is the narrator's, not NOAA's; the sentence says so.) |
| 66 | Today's broad pattern of winds is fundamentally a property of Earth's size, rotation rate, heating and the depth of the air, so change the rotation and the pattern changes. | P | F-17.2, F-17.3, P-04 | F-17.2 opened *; F-17.3 opened *; P-04 opened * | READY |
| 72 | NASA says Earth's rapid rotation and molten nickel-iron core give rise to the field. | S | F-18.5, F-18.3 | F-18.5 opened *; F-18.3 opened * | READY |
| 73 | Rotation also helps organise the liquid iron into columns along the axis. | S | F-18.3, F-18.4, F-34 | F-18.3 opened *; F-18.4 opened *; F-34 opened * | READY |
| 74 | One calculation, in lecture notes by Deguen and Lasbleis, says that with no motion in the core at all, the field would fade away by diffusion over about 30,000 years. | M | F-19.2, F-19.3 | F-19.2 opened *; F-19.3 opened * | READY |
| 75 | That is a limiting case with no flow, not a forecast for a planet without spin. | M | F-19.2 | F-19.2 opened * | READY |
| 76 | Venus turns once in 243 Earth days and has no field of its own, though whether slow spin is the reason is not settled. | S | F-20.2, F-20.4 | F-20.2 opened *; F-20.4 opened * | NOT READY: 'not settled' rests on Wikipedia F-20.4 alone, which leans the other way (blames missing convection, not slow spin) and is not institutional. Fix C9: clause cut. |
| 77 | Mercury turns once in 59 Earth days and still has a magnetic field, weaker than ours. | S | F-20.5 | F-20.5 opened * | READY |
| 83 | The Moon would still raise two bulges of water, one on the near side and one on the far. | P | F-21.2, P-05 | F-21.2 opened *; P-05 opened * | READY |
| 84 | Today the spinning Earth carries most coasts through them, so high tide arrives about every 12 hours and 25 minutes. | S | F-21.2, F-21.4 | F-21.2 opened *; F-21.4 opened * | READY |
| 85 | On a stopped Earth the bulges would stay lined up with the Moon, and a coast would meet one only as the Moon moves round the sky: a high tide about every 13.7 days. | D | P-05, F-15.3, A2.6 | P-05 opened *; F-15.3 opened *; A2.6 (our arithmetic, shown in sources.md) | READY |
| 87 | Today the Moon also brakes our spin and drifts away by about 3.8 centimetres a year. | S | F-22.2, F-22.3 | F-22.2 opened *; F-22.3 opened * | READY (tag-only): wording matches F-22.2/F-22.3; add F-22.6 (opened Barker statement that ocean tides brake spin) to the tag. Fix C11. |
| 88 | On a stopped Earth that would run backwards: the Moon would circle faster than the ground turns, so its tides, trailing slightly behind it, would pull it slowly inward and nudge Earth back into a spin, as Mars does with its moon Phobos. | P | P-07, F-22.5 | P-07 opened *; F-22.5 opened * | NOT READY: Decision 2. 'slightly', 'slowly' and 'nudge' carry magnitude no page gives; F-22.5 (NASA Phobos page) supports only 'nearing Mars'; P-07 itself says the effect is weak because those moons are very small, so it does not transfer. Fix C6. |
| 93 | Today a satellite 35,786 kilometres above the equator hovers over one spot. | D | F-33, F-25.2, F-30.2, A2.5 | F-33 opened *; F-25.2 opened *; F-30.2 opened *; A2.5 (our arithmetic, shown in sources.md) | READY |
| 94 | Kepler's third law ties an orbit's period to its size, so over a stopped Earth that satellite would still circle once in 23 hours 56 minutes, sweeping past every place on the equator instead of hovering. | D | F-30, F-30.2, A2.5 | F-30 opened *; F-30.2 opened *; A2.5 (our arithmetic, shown in sources.md) | READY |
| 99 | The energy in Earth's spin, about 2.14 times ten to the twenty-ninth joules, equals everything humanity used in 2024 for roughly 360 million years. | D | F-27, F-28.2, A2.8 | F-27 opened *; F-28.2 opened *; A2.8 (our arithmetic, shown in sources.md) | NOT READY: 'everything humanity used' is wider than the table label 'Total energy supply by fuel in 2024'; Wikipedia transcribes the Energy Institute data and the sum is ours. Fix C10 names the quantity as labelled. |
| 100 | To stop the whole planet, something outside Earth would have to take that spin away. | P | P-03 | P-03 opened * | READY |
| 106 | If only the ground stopped, everything not fastened down would start out moving east at up to 1,674 kilometres an hour, and the spin still held by the air, sea and core would pass some back to the rock. | D | P-01, P-03, A2.1 | P-01 opened *; P-03 opened *; A2.1 (our arithmetic, shown in sources.md) | READY |
| 107 | If the spin faded slowly, the rock would round out along with the sea, and only a faster collapse would send water toward the poles. | P | F-10.3, F-10.4, F-10.6, P-06 | F-10.3 opened *; F-10.4 opened *; F-10.6 opened *; P-06 opened * | NOT READY: same condition problem as L39 (answer sentence for case two). Fix C3. |
| 108 | If nothing at all were left spinning, the Sun would rise in the west, a day would last a year, and the Moon's tides would begin to spin Earth back up. | D | F-32, F-31, A2.4, P-07 | F-32 opened *; F-31 opened *; A2.4 (our arithmetic, shown in sources.md); P-07 opened * | NOT READY: Decision 3. Supported by F-36, A2.19, P-03 for the tide clause, but 'the Sun would rise in the west' is not universal (A2.20) and the old tag P-07 supports neither direction. Fix C5: 'almost everywhere'; re-tag. |
| 111 | NASA reported in 2015 that the average day was about two milliseconds longer than 86,400 seconds, and said scientists estimate it has not been exactly 86,400 seconds since around 1820. | S | F-23 | F-23 opened * | READY |
| 112 | NASA adds that, although Earth's spin is slowing on average, each individual day varies in an unpredictable way. | S | F-23 | F-23 opened * | READY |
| 113 | Tidal flows in the oceans are the main brake, and the Moon is the biggest influence on those tides. | S | F-22.6, F-21.5 | F-22.6 opened *; F-21.5 opened * | READY |
| 114 | In records reaching back to ancient eclipses, the day has grown longer by a little under two thousandths of a second a century, though a shorter modern record gives less. | S | F-35, F-23.8, F-23.7 | F-35 opened *; F-23.8 opened *; F-23.7 opened * | READY (Advisory (F-35 review): clause 1 matches F-35 (+1.78 +/- 0.03 ms/century, eclipses 720 BC to AD 1600 plus occultations to 2015) exactly. Clause 2 rests on F-23.8 (Maeder and Gueorguiev, 1.09 ms/century, 1680 to 2020). F-35 itself says modern-only data cannot fix the long-term rate; the sentence does not claim it can.) |
| 115 | Left alone, that braking would end only when a day matched a lengthened month, not at a standstill. | P | F-22.7, F-22.2, F-22.3, F-30.2 | F-22.7 opened *; F-22.2 opened *; F-22.3 opened *; F-30.2 opened * | READY (Advisory: 'only when' is consistent with Barker (F-22.6) and Brasser (F-22.7).) |

## Worked decisions

### Decision 1: line 39

- Claim in plain words: if Earth's spin slowed gradually, the solid mantle would deform in step with the sea, so the equatorial bulge would stay matched.
- Supported: mantle rock is viscous and flows over long times (NASA F-10.6); a direct statement that a slow change lets the solid Earth follow (F-10.3, Wikipedia, itself uncited); the bulge is centrifugal (F-10.2, F-10.4).
- Not supported: any timescale. 'Slowly' and 'faster than rock can flow' are defined by each other, so the sentence cannot be wrong, and the narration implies Earth's real spin-down would qualify. The 'So' asserts a cause no page makes. The contract draft's open item 1 says an institutional or primary source must be read first-hand or the sentence is cut; none was found (arXiv search on mantle relaxation returned nothing relevant).
- Recommendation: REWORD, same length within 3 words. Replacement: "If the spin faded slowly enough for rock to flow, the rock would round out along with the sea." (v6: 18 words; replacement: 19.) The same condition goes into line 107 and 'would have eased' becomes 'could have eased' in line 38 (C1 to C3).

### Decision 2: line 88

- Claim in plain words: on a stopped Earth the Moon would orbit faster than the ground turns, so the tidal bulges it raises would lag behind it, drag it inward and add spin to Earth, as already happens for Mars's moon Phobos.
- Supported: the sign rule (orbit shrinks and the planet spins up when the orbital rate exceeds the spin rate) is stated in Barker's review (F-36, opened at arxiv.org); A2.19 derives the sign from lag angle and angular-momentum conservation, with a numeric check (Moon orbital angular momentum 2.86e34 against Earth spin 5.86e33, ratio 4.9); P-03 conserves angular momentum; NASA's Phobos page supports 'nearing Mars'.
- Not supported: 'slightly', 'slowly' and 'nudge' (a magnitude and a rate; P-07 says that for small moons the effect is weak because they are small, which does not transfer to the Moon). The NASA Phobos page has no tides or spin-up text, and the F-22.5 claim cell wrongly cites a 'synchronous radius'. 'As Mars does' implies Mars is being spun up; the page says only that Phobos is nearing Mars.
- Recommendation: REWORD, 41 words against 43 (within 3). Replacement: "On a stopped Earth that would run backwards: the Moon would circle faster than the ground turns, so the tides it raises, trailing behind it, would pull it inward and begin to spin Earth up, the way Phobos is nearing Mars." (C6). Effect on running time: minus 2 words, about 0.8 s.

### Decision 3: line 108

- Claim in plain words: in case three, with nothing left spinning, the Sun would rise in the west, a day would last a year, and the Moon's tides would start to spin Earth up.
- Supported: A2.4 and F-31/F-32 (day length equals the year when only the orbit remains; retrograde apparent motion); the tide clause by F-36, A2.19 and P-03. The old tag P-07 supported none of it.
- Not supported: 'the Sun would rise in the west' without a qualifier. A2.20: on a non-rotating Earth the Sun rises in the western half of the horizon equatorward of 66.56 degrees (97.9% of the globe by area; 91.7% with certainty), and at only some longitudes poleward of it.
- Recommendation: KEEP with a two-word insertion. Replacement: "If nothing at all were left spinning, the Sun would rise in the west almost everywhere, a day would last a year, and the Moon's tides would begin to spin Earth back up." (+2 words, about 0.8 s.) Line 52 gets the same insertion (C4, C5).

## Review of the sentence reworded after review-v5 (F-35, Stephenson, Morrison and Hohenkerk; script line 114)

Note: v6's header calls it "line 112"; in the file it is line 114. Re-opened PMC5247521. It gives +1.78 +/- 0.03 ms per century (abstract: 1.8) from eclipses 720 BC to AD 1600 and telescopic occultations AD 1600 to 2015. Clause 1 ("a little under two thousandths of a second a century") matches 1.78 ms exactly. Clause 2 ("a shorter modern record gives less") rests on F-23.8 (Maeder and Gueorguiev, 1.09 ms per century, 1680 to 2020; abstract opened). F-35 itself says decade-scale fluctuations stop modern-only data from fixing the long-term rate; the sentence does not claim they can. Verdict: READY.

## Esri map check

No v6 sentence relies on the closed Esri map. v6 has no end-state map sentence; the only map-like content is the sunrise direction (line 52, 108), now derived in A2.20 from geometry, not read off any map. Confirmed.

## Residual risks (READY rows, not blockers)

- L37: F-10.7 gives a spread (20.56 to 22.27 h); the sentence's 'about twenty-two' and 'by one estimate' hedge it. F-10.7 and F-10.8 are one lineage.
- L65: scope 'equator heated as today' is the narrator's.
- L114: see above.
- Running time: 1,376 words at 145 wpm is 569.4 s (9:29); at 150 wpm 9:10. D3's 10:00 ceiling leaves about 30 s for cards.
