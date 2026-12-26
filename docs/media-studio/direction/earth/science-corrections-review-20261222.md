# Science corrections review: Earth flagship, 22 December 2026

Independent fact-check of the packet's `science.md` and `Earth-pickups.csv` against sources and the recorded narration (script v7.5, captions v5). Advice only: nothing else was changed, and this is not an approval.

Correction added 22 December 2026 (review finding E6R-06): this is not an independent check of the adopted sentences. Its
writer also drafted the line adopted for the magnetic field, so it is the drafter's own check against first-hand sources.
The word "Independent" above is left as written and must not be relied on. The independent read of the field sentence and of
the 2015 figure is `v6-independent-review-20261222.md`, part 1.

**Result.** One correction is needed: S71, the day-length sentence. Its "about two milliseconds" is wrong for 2015, and its "not exactly 86,400 seconds since around 1820" is contradicted by the measured record. The magnetic-field rewrite is correct and recommended, but optional. The weather pickup should not be adopted as worded.

| # | Item | Verdict | Class | Smallest change |
|---|---|---|---|---|
| 1 | Weather, cues 66–69 | Underlying point CORRECT BUT OPTIONAL. Packet wording INCORRECT for this film: it blurs two scenarios | b | None needed. Optional label on shot 33: "simplified textbook picture: no rotation" |
| 2a | 2015 mean day, cues 122–123: 1.3 ms, not 2 ms | **CORRECT AND NEEDED** | b | Replace S71 (line R1); redraw the bar on shot 60 |
| 2b | "not exactly 86,400 s since around 1820", cues 123–124 | **CORRECT AND NEEDED**; the packet understates it, the claim is false | b | Cut the clause and the shot 60 timeline mark (R1) |
| 2c | Rate per century, 1.78 ± 0.03 ms, S74 | Figure CORRECT; the film already keeps it separate | none | None |
| 3a | Origin of the field, cues 74–75 | CORRECT BUT OPTIONAL, recommended | b | Replace S44 (line R2); text line on shot 37 |
| 3b | 30,000-year diffusion time, cues 77–79 | CORRECT; the narration already says it | none | None in narration. Optional wording on the shot 39 end marker |
| 3c | Venus "of its own", cues 80–82 | CORRECT; the film already says it | none | None |
| 3d | Cue 83 rewrite | CORRECT BUT OPTIONAL, not recommended | b | Keep the current line |
| 4 | Scenario separation (own check) | Clean in the current narration | none | None |
| 5 | Wind comparison, S11, cues 17–18 (beyond the packet) | Defensible only through "listed"; a listener can be misled | b | Optional line R3, after the WMO record is opened |

Class (a) is wording only. Class (b) changes a fact, figure, hedging or attribution. Every change recommended here is class (b), so the standing authority for minor narration refinements does not cover it.

## What the film says now

- The packet's subtitle track has the same cue text and times as `captions/earth-stops-v5.en.srt`. The two files hash differently (`8ca6f81f…` and `9fb00408…`), but a comparison that ignored the byte-order mark and carriage returns found no difference.
- The packet therefore describes the current wording, not an older one.
- The narration master v5 uses takes p07-t03, p08-t05 and p12-t02. I read their speech-recogniser transcripts and they match script v7.5 at every place below. I did not listen to the audio.
- Sentence numbers here are those of `timing-v5.json` and the manifest. The packet's "S60" and "S63" are **shot** numbers; the sentences are S71 and S74. The script's own change log and the clearance record count sentences differently: there the day-length sentence is S73, the field-origin sentence S46 and the wind-belt sentence S43.

## 1. Weather, cues 66–69 (04:21.510–04:35.980; shots 33 and 34)

**Now.** "The textbook picture is that, without rotation, air would simply flow back and forth between the equator and the poles. That is a picture of a planet heated as ours is today, not of a planet whose day lasts a year."

**Packet.** "Imagine a planet with no spin, no tilt and no surface water. The Sun stays over the equator. Warm air rises there and flows towards the poles. Our year-long day is a different case."

**Sources.**
- NOAA National Ocean Service, <https://oceanservice.noaa.gov/education/tutorial_currents/04currents1.html>, read 22 Dec 2026: "If the Earth did not rotate on its axis, the atmosphere would only circulate between the poles and the equator in a simple back-and-forth pattern." This directly supports cues 66–67. In the passage read, the page states no tilt, water or heating condition.
- NOAA JetStream, the packet's source, <https://www.noaa.gov/jetstream/global/global-atmospheric-circulations>: **blocked**. A web-search summary of NOAA JetStream pages says the simple circulation assumes no rotation, no tilt and no surface water, with the Sun over the equator. Not independently re-read.

**Numbers.** None.

**Reasoning.**
- The current lines are accurate. The second sentence is the film's own scope note, and it already tells the viewer not to apply the picture to a year-long day.
- "Heated as ours is today" leaves out the no-tilt and no-water simplifications. That is an omission, not an error.
- The packet's wording creates a new problem. Case three **is** a planet with no spin. "Imagine a planet with no spin … Our year-long day is a different case" tells the listener that the film's stopped Earth is not the no-spin planet.
- "The Sun stays over the equator" also clashes with the film's own statement that the Sun goes round the sky once a year.
- The packet drops the return flow and the words "textbook picture", which mark the claim as a simplification.

**Smallest change.** Keep the narration. If a clarification is wanted, change the shot 33 label from "textbook picture: no rotation" to "simplified textbook picture: no rotation". Name the no-tilt and no-water conditions on screen only after the JetStream page has been opened and added to the ledger. The owner-approved wind-belt sentence that follows is unaffected.

## 2. Day length, cues 122–124 (08:03.620–08:20.087; shot 60 is 08:03.417–08:17.250)

**Now (S71).** "By 2015 the average day was about two milliseconds longer than 86,400 seconds, and scientists estimate it has not been exactly 86,400 seconds since around 1820." Then S72: "And although Earth's spin is slowing on average, the length of any single day cannot be forecast exactly."

**Packet.** "How close is a day on Earth to exactly 86,400 seconds? In 2015, the average was just 1.3 milliseconds longer. And although Earth's spin is slowing on average," with cue 125 kept.

**Sources.**
- US Naval Observatory ΔT series and definition page (`maia.usno.navy.mil`): **blocked**.
- IERS and USNO data as redistributed in the PyPI package `astropy-iers-data` 0.2026.12.21.0.35.56, read 22 Dec 2026. Files: IERS EOP 20 C04 (`eopc04.1962-now`, sha256 `3490e58a89b6…`) and USNO/IERS `finals2000A.all` (sha256 `74671baa82f0…`). These are the underlying UT1 measurements, so the packet's figures can be rebuilt without its table.
- NASA Goddard, 26 June 2015, <https://www.nasa.gov/centers-and-facilities/goddard/nasa-explains-why-june-30-will-get-extra-second/>, read 22 Dec 2026: the mean solar day "is about 86,400.002 seconds long"; "Scientists estimate that the mean solar day hasn't been 86,400 seconds long since the year 1820 or so." This is where the film's sentence comes from. The film reports the page fairly; the page is a rounded popular statement.
- Stephenson, Morrison and Hohenkerk 2016, <https://pmc.ncbi.nlm.nih.gov/articles/PMC5247521/>, read 22 Dec 2026. The apex epoch of the fitted parabola "is somewhat arbitrary"; "the apex of the parabola, at which the average length of the mean solar day is equal to 86400s SI, falls somewhere near 1825." After 1600 the observations show "decade fluctuations".

**Recomputation.**

| Quantity | Result |
|---|---|
| ΔT, 1 Jan 2015 = 32.184 + 35 − (−0.4599282) | 67.6439 s; matches the packet |
| ΔT, 1 Jan 2016 = 32.184 + 36 − 0.0815122 | 68.1025 s; the packet has 68.1024, a last-digit difference |
| Packet arithmetic: (68.1024 − 67.6439) × 1000 ÷ 365 | 1.2562 ms |
| Same from C04 / from `finals2000A` | 1.2563 / 1.2563 ms |
| Mean of the 365 daily C04 length-of-day values, 2015 | 1.255 ms (range 0.21 to 2.32) |
| January to June 2015 only | 1.20 ms |

The leap second of June 2015 is handled by the change from 35 to 36 seconds. All routes give **1.3 ms**. "About two" is not a fair rounding of 1.26, and the 2014 mean (0.99 ms) does not rescue "By 2015".

**The 1820 claim.** The packet says a trend crossing cannot identify the last day of exact equality. That is right, but the measured record goes further.

| Year | Mean excess over 86,400 s, C04 (ms) | Days shorter than 86,400 s |
|---|---|---|
| 2015 | +1.255 | 0 of 365 |
| 2019 | +0.39 | 96 of 365 |
| 2020 | −0.004 | 168 of 366 |
| 2021 | −0.18 | 230 of 365 |
| 2022 | −0.25 | 239 of 365 |
| 2023 | −0.08 | 208 of 365 |
| 2024 | −0.10 | 207 of 366 |
| 2025 | −0.08 | 203 of 365 |

`finals2000A` gives the same annual means to within about 0.002 ms. Annual means crossed zero around 2020, and individual days have fallen on both sides of 86,400 s since at least 1986. The year near 1820 is where a long-term fitted curve crosses zero, not the last time a day had that length. The clause is therefore false as spoken in 2026, whichever page it was taken from.

**Verdict.** Correct and needed, both parts. The packet's lines are accurate, but they leave out the years since 2015, and "longer" depends on the previous question for its meaning.

**Smallest change.** Replace S71 only. S72 stays word for word.

- **R1 (recommended, 26 words for 26):** "In 2015 the average day was about 1.3 milliseconds longer than 86,400 seconds, but in several years since then it has averaged slightly shorter than that."
- **R1-short (fallback, first clause only):** "In 2015 the average day was about 1.3 milliseconds longer than 86,400 seconds." This leaves about half of shot 60 without speech, so it needs a retime.

"Slightly shorter than that" refers to 86,400 seconds. A listener test should confirm it is not heard as "shorter than 1.3 milliseconds"; if it is, use "slightly shorter than 86,400".

**Shot 60.**
- Bar label "2015 average day: 1.3 ms longer than 86,400 s". On the present 0–3 ms axis the bar falls from 66.7% to 43.3% of the axis length.
- Remove the timeline, "since around 1820" and "not exactly 86,400 s".
- With R1, extend the axis below zero (for example −0.5 to 3) and add one mark, "2022 average: 0.25 ms shorter".
- Keep the zoom note.
- Source credit: "IERS EOP C04; US Naval Observatory". The NASA article no longer supports the figure.

**Also affected.** Passage p12 (a new take or segment), captions 122–124, the timing file, ledger row F-23, the script checker, and `script-clearance.json`, whose factual verification PASS covers the old sentence. Contract v4 names "about 2 ms" and "since around 1820" as required content of shot 60, so that row needs a new contract version. The row's bar and marks would otherwise force the wrong figure.

**Rate per century (S74, 08:29.700–08:39.580; shot 63).** Stephenson and co-authors: "+1.78±0.03 ms cy−1". The film says "a little under two thousandths of a second a century", and the chart carries 1.78 with its unit. Correct. The shorter record, 1.09 ms per century from 1680 to 2020, is confirmed in the abstract of <https://arxiv.org/abs/2110.09037>, read 22 Dec 2026. No change. Applying 1.78 for 1.9 centuries from 1825 gives about 3.4 ms, not 1.3, because decade-scale fluctuations sit on the trend. The two charts should never be joined by an arrow or a sum.

## 3. Magnetic field, cues 74–83 (04:51.420–05:37.520)

### 3a. Origin of the field, S44 (shot 37, 04:51.208–04:57.042)

**Now.** "Earth's field comes from its fast spin together with a core of molten iron and nickel." Then S45: "Rotation also helps organise the liquid iron into columns along the axis."

**Packet.** "Electric currents in Earth's flowing outer core generate most of our magnetic field."

**Sources.**
- NASA Earth facts, <https://science.nasa.gov/earth/facts/>, read 22 Dec 2026: "Our planet's rapid rotation and molten nickel-iron core give rise to a magnetic field". This supports the current sentence.
- Deguen and Lasbleis, <https://arxiv.org/pdf/1905.10416>, read 22 Dec 2026. Page 21 rules out crustal magnetisation for "the large scale part of Earth's magnetic field" and says the field "must be sustained in some way against ohmic dissipation". Pages 21–22 quote the dynamo idea: internal motion induces an electric field, a current flows, and the current "may in turn increase the inducing magnetic field".
- The two USGS pages cited by the packet: **blocked**. A web-search summary reports that motion of conducting iron induces electric currents and that the core sustains "the main part of the field". Not independently re-read.

**Reasoning.**
- The current line is not false, but it never says that the metal flows or that currents make the field.
- Two sentences later the film removes "all motion in Earth's core", so the listener needs to know that the motion matters.
- Naming spin first also half-confirms the idea the film has just questioned, that without spin the field vanishes.
- The packet's line is accurate, but it starts with the currents and leaves the cause of the currents unstated. The correct order is flow, induced currents, field.

**R2 (recommended, 19 words for 16):** "Liquid iron flowing in Earth's outer core drives electric currents, and those currents make most of our magnetic field."

S45 stays as it is and now carries the role of rotation on its own. R2 will run slightly longer than the present 5.7 s, so shots 37 and 38 need a retime.

**Screen.** Replace the spoken-sentence text line on shot 37 and change its cue order to flow, currents, field. Shot 38 already shows the liquid outer core and a separate inner core. Contract v4 quotes the old sentence as required text, so this too needs the new contract version. Update rows F-18.3 and F-18.5, adding the lecture notes and, once opened, USGS.

### 3b. The 30,000 years, S46 and S47 (shots 39 and 40)

**Now.** "A calculation in scientific lecture notes suggests that, if all motion in Earth's core ceased, its magnetic field would fade through diffusion over about 30,000 years. That is a limiting case with no flow, not a forecast for a planet without spin."

**Packet.** Keep it, with the author credits, and avoid a countdown.

**Source.** Deguen and Lasbleis. Page 9 gives L ~ 3000 km, η ~ 1 m²/s and "τη = L²/(π²η) ~ 30 000 years". Page 21: "solving the induction equation with no velocity field".

**Recomputation.** (3.0 × 10⁶)² ÷ (π² × 1) = 9.12 × 10¹¹ s = 28,896 years of 365.25 days. The packet is right. With the core's actual radius of about 3,480 km the same formula gives about 38,900 years, so "about 30,000" is an order-of-magnitude timescale. It is a decay time: after one such interval a simply decaying field would still have about 37% of its strength.

**Verdict.** The owner-approved narration is correct and needs no change. The shot 39 bar fills to an end marker "30,000 years", which can look like the moment the field disappears. Optional label: "about 30,000 years: fading timescale, not an end date".

### 3c. Venus and Mercury, S48 and S49 (shot 41)

**Now.** "Venus turns once in 243 Earth days and has no field of its own. Mercury turns once in 59 Earth days and still has a magnetic field, weaker than ours."

**Sources, read 22 Dec 2026.** NASA Venus, <https://science.nasa.gov/venus/venus-facts/>: "the planet does not have its own internally generated magnetic field. Instead, Venus has what is known as an induced magnetic field." NASA Mercury, <https://science.nasa.gov/mercury/facts/>: "one rotation every 59 Earth days"; the field at the surface "has just 1% the strength of Earth's".

**Verdict.** Correct as spoken and on the planned card, which says "no field of its own". No change.

### 3d. Cue 83, S50 (shot 42)

**Now.** "For a core with no spin, the pages we read give no answer about the field." **Packet.** "Stopping Earth's spin alone can't tell us whether its magnetic field would survive."

The current line is an honest statement of the limit of the research. The packet's line is true in spirit, but stopping a planet cannot "tell us" anything, and it turns a statement about sources into one about physics. Keep the current line.

## 4. The owner's three listed checks

1. **Scenarios.** I read all 77 sentences. Each consequence sits under its own case: ground only (00:33–01:55), slow fade (01:56–02:52), no spin anywhere (02:54–06:54). The answer section repeats each condition with "if only the ground stopped", "if the spin faded slowly enough" and "if nothing at all were left spinning". No sentence carries a consequence from one case to another. The weather passage is the closest, because the textbook planet also has no rotation, and the year-long-day clause separates them. The packet's weather wording would weaken this.
2. **Outer-core order.** Flow, then induced currents, then field is not stated in the current film. R2 fixes it.
3. **2015 comparison.** Wrong now. R1 fixes it.

## 5. Beyond the packet

**Wind comparison, S11 (01:15.310–01:21.740; shot 10).** "More than four times the fastest wind speed listed for today's Earth." The NASA fact sheet, <https://nssdc.gsfc.nasa.gov/planetary/factsheet/earthfact.html>, read 22 Dec 2026, has "Wind speeds: 0 to 100 m/s", and 465.1 ÷ 100 = 4.65. But 100 m/s is a round range, not a record.

- A web-search summary gives the World Meteorological Organization's surface gust record as 113.2 m/s. The ratio is then 4.1, and "more than four times" survives.
- The same search gives radar estimates near 135 m/s (486 km/h) for the 1999 Bridge Creek tornado. The ratio is then about 3.4, and the claim fails.
- `wmo.int` is **blocked**, so neither record was read first-hand.

The sentence is true only of the listed figure. **R3 (optional, 19 words for 18, only after the WMO page is opened):** "For scale, the equator's figure is more than four times the strongest gust a weather station has ever measured."

**Other figures recomputed and found consistent:** equator speed 1,674 km/h; 1,184 km/h at 45°; escape-speed ratio 24; weight change about a third of a percent; bulge 21 km; solar drift 0.986° a day; tide interval 13.7 days; spin energy 2.14 × 10²⁹ J. I did not re-open their sources.

## What I could not verify

- **Blocked by the network proxy:** USNO ΔT series and definition page, NOAA JetStream, both USGS FAQ pages, the IERS data centre and Paris Observatory hosts, `wmo.int`, and the Royal Society's own copy of the 2016 paper (read on PMC instead). I did not try another route to these pages. Web-search summaries are named as such and are not treated as primary evidence.
- **Day-length data** came from a third-party package that redistributes the IERS and USNO files, not from those hosts. The two series inside it agree. The 2025 values may still receive small revisions; R1 does not depend on 2025.
- **Lengths of day before 1962** were not recomputed. The paper's plotted curve from 1700 to 2015 was not digitised.
- **The recording** was checked through its transcripts, not by ear. Timings for R1, R2 and R3 are word counts, not measured takes.
- **Finished shot files** were not viewed. On-screen text was read from the shot specifications, the manifest and its amendments, and contract v4; a later build may differ.

## First-hand re-read after hosts were allowed (22 December 2026, from 05:18 UTC)

The owner has chosen R1-short and R2, and has allowed three hosts. The sections above are left as written.

| Host | Outcome |
|---|---|
| `maia.usno.navy.mil` | Read first-hand: data file and product page |
| `www.usgs.gov` (both FAQ pages) | **Not read.** The session's proxy now lets the request through, but the site's own delivery network answers 403 "Request blocked". Retried once after 30 seconds, same answer. WebFetch cannot resolve the host |
| `www.noaa.gov` (JetStream) | **Not read.** Same 403, same retry, same WebFetch failure |

The remaining refusals come from the sites, so allowing the hosts again would not help. A person can open the pages in a browser. I did not try to get round the block.

### R1-short: "In 2015 the average day was about 1.3 milliseconds longer than 86,400 seconds."

**Factual verification: COMPLETE.**

- `deltat.data` (sha256 `7396fcfdad33856b5242f288887678d75f3803494fa79394bc02f37eb99efc1e`), lines 504 and 516: "2015 1 1 67.6439" and "2016 1 1 68.1024".
- (68.1024 − 67.6439) × 1000 ÷ 365 = 1.2562 ms, which rounds to 1.3 ms. This agrees with the 1.255 to 1.256 ms found from the IERS and USNO daily series above.
- The product page lists "Monthly determinations of Delta T (TT - UT1) since 1973". It calls the quantity "the difference between time determined from the Earth's rotation and a more uniform time scale, such as Ephemeris Time or Terrestrial Time". It adds that these files are of lower precision than the daily files; at four decimals that does not affect 1.3 ms.
- Shot 60 with R1-short: one bar at 1.3 on the 0–3 ms axis, and no mark for later years. The timeline and the 1820 text still go.

### R2: "Liquid iron flowing in Earth's outer core drives electric currents, and those currents make most of our magnetic field."

**Factual verification: COMPLETE, on NASA rather than USGS.** I cannot say whether "most of our magnetic field" is supported in USGS's words, because neither USGS page could be read. Two NASA pages, read first-hand on 22 December 2026, carry every part of the line:

- **Most:** "Nearly all of Earth's geomagnetic field originates in the fluid outer core." The film's "most" is the more cautious word.
- **Flow drives currents:** "As this roiling mass of metal moves around, it generates electrical currents". The metals are named as "molten iron and nickel", so "liquid iron" is a fair short form.
- **Currents make the field:** "These churning metals act like a massive generator, called the geodynamo, creating electric currents that produce the magnetic field."
- **Rotation (S45):** the first page says the metals "swirl in whirlpools driven by Earth's rotation" and are "organized into rolls by the Coriolis force". This also supports the next sentence, which stays.

USGS should not be credited for R2 unless someone reads its pages.

### NOAA JetStream (weather)

Still open: the no-tilt, no-water and overhead-Sun assumptions are not confirmed first-hand. This blocks nothing, because the weather narration is unchanged and rests on the NOAA National Ocean Service page. Do not put those conditions on screen until the JetStream page is read.

### Source-credit lines for the evidence ledger

R1-short:

- US Naval Observatory, IERS Rapid Service/Prediction Center, "Monthly determinations of Delta T (TT - UT1) since 1973" (`deltat.data`), <https://maia.usno.navy.mil/ser7/deltat.data>, read 22 December 2026.
- US Naval Observatory, IERS Rapid Service/Prediction Center, "Delta T", <https://maia.usno.navy.mil/products/deltaT>, read 22 December 2026.

R2:

- NASA Science, "Earth's Magnetosphere: Protecting Our Planet from Harmful Space Energy", 3 August 2021, <https://science.nasa.gov/science-research/earth-science/earths-magnetosphere-protecting-our-planet-from-harmful-space-energy/>, read 22 December 2026.
- NASA, "NASA Researchers Track Slowly Splitting 'Dent' in Earth's Magnetic Field", <https://www.nasa.gov/missions/icon/nasa-researchers-track-slowly-splitting-dent-in-earths-magnetic-field/>, read 22 December 2026.

"Complete" covers the facts in the two sentences. The new recordings, captions, shots 37 and 60, the contract version, the clearance record and the release checks remain open.
