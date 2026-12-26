# Independent factual read of script v7.2 (before any narration take)

Reader: independent reviewer; did not write the script. Read on 17 December 2026: `script-v7.2.md` (whole, including the
change list rows C22 to C32), `script-v7.2-proposed-changes.md`, `sources.md` (the rows and A2 items each changed
sentence cites) and `production/audiovisual/earth-stops/rights/script-clearance-v1.md`. Nothing else was edited. No
paid call was made.

Pages were opened with curl through the session proxy on 2026-12-17 between 15:47 and 15:52 UTC (HTTP 200 unless
stated). The text was taken from the fetched HTML (scripts and tags stripped) and, for the arXiv PDF, by pdftotext.
Hash prefixes (sha256 of the fetched bytes) let a later reader tell whether the page has changed:

| key | URL | sha256 prefix |
|---|---|---|
| NE | https://nssdc.gsfc.nasa.gov/planetary/factsheet/earthfact.html | 1b06e3ec31249d06 |
| NM | https://nssdc.gsfc.nasa.gov/planetary/factsheet/moonfact.html | a468979dfb4179e3 |
| NOAA-C | https://oceanservice.noaa.gov/education/tutorial_currents/04currents1.html | dc242236aac89250 |
| NOAA-R | https://oceanservice.noaa.gov/facts/earth-round.html | 3d116975e20ac2bf |
| NOAA-D | https://oceanservice.noaa.gov/disclaimer.html | df2867bd3508733d |
| NEF | https://science.nasa.gov/earth/facts/ | e846ef0c31833cdd |
| NL | https://www.nasa.gov/centers-and-facilities/goddard/nasa-explains-why-june-30-will-get-extra-second | fb37974fcaf7f331 |
| NMU | https://www.nasa.gov/nasa-brand-center/images-and-media/ | 85112b76f45dcbb1 |
| B | https://arxiv.org/pdf/2504.10941 | 55719ab8807d0069 (same prefix as F-36 records) |
| W-AC | https://en.wikipedia.org/wiki/Atmospheric_circulation (first try HTTP 429, second try 200) | 3c83da921b336b0b |
| W-CF | https://en.wikipedia.org/wiki/Coriolis_force (first try 429, second 200) | 500909e946a79b71 |
| W-DT | https://en.wikipedia.org/wiki/Dynamo_theory | 74b5a4c93fa68323 |
| W-EB | https://en.wikipedia.org/wiki/Equatorial_bulge | d3b218b937b0fd01 |
| W-G | https://en.wikipedia.org/wiki/Geoid | 91a22a1b5442b1a2 |
| W-ST | https://en.wikipedia.org/wiki/Sidereal_time | c2f4d030d825a024 |
| W-E | https://en.wikipedia.org/wiki/Ecliptic | 638a89531d78b8b6 |
| W-AM | https://en.wikipedia.org/wiki/Angular_momentum (first try 429, second 200) | 36e81e169df545f2 |
| W-RE | https://en.wikipedia.org/wiki/Rotational_energy | 5226a01a05890dd5 |
| W-WE | https://en.wikipedia.org/wiki/World_energy_supply_and_consumption | 5a09e7ac0ff4ebb2 |

NOT OPENED: https://www.energyinst.org/statistical-review and https://www.energyinst.org/statistical-review/home
(both HTTP 403 with a "Just a moment..." challenge page, so the Energy Institute report itself was not read);
https://www.noaa.gov/disclaimer and https://www.noaa.gov/protecting-your-privacy (the proxy refused the host
www.noaa.gov). No figure below is filled from memory.

Shared runs were counted with a script: lower-cased word tokens, punctuation ignored, "hasn't" read as "has not", the
longest run of consecutive words the spoken sentence shares with the page text.

## Verdicts

| S (line of script-v7.2.md) | verdict | evidence (quoted, page, opened 2026-12-17) | longest shared run | note |
|---|---|---|---|---|
| S11 (87) | PARTLY: "surface" is not carried | NE, section "Terrestrial Atmosphere": "Wind speeds: 0 to 100 m/s". The row has no altitude or "surface" qualifier; the only "Surface" entries in that section are "Surface pressure: 1014 mb" and "Surface density: 1.217 kg/m 3". Ratio: NE "Equatorial radius (km) 6378.137" and "Sidereal rotation period (hrs) 23.9345" give 465.10 m/s = 1,674 km/h; 465.10 / 100 = 4.65, so "more than four times" holds against the listed 100 m/s. | 1 (single words only) | The listed figure is the top of a range of wind speeds, not a surface wind speed. The tag row F-04.3 and A2.1 also say only "wind speeds" / "present-day maximum wind". Goes back to the owner (the word is in the approved wording). |
| S23 (102) | SUPPORTED (class P step) | W-G: "the shape Earth would have if covered by an ocean responding to the gravity of Earth, including gravitational attraction and Earth's rotation"; W-EB: "due to the centrifugal force exerted by the rotation about the body's axis". | 3 ("relative to the", "at the equator") | With "Only" gone the sentence is a conditional the principle carries. No opened page states the poleward movement in words; it is the written step in P-06, which is what class P allows. |
| S30 (115) | SUPPORTED | NE: "Sidereal rotation period (hrs) 23.9345", "Length of day (hrs) 24.0000", "Sidereal orbit period (days) 365.256"; W-ST: "number of sidereal days per orbital period = 1 + number of solar days per orbital period"; W-E: "the Sun moves a little less than 1° eastward every day". Recomputed: 365.256 d / (365.256 d / 23.9345 h - 1) = 86,400.10 s. | 2 | "Almost to the second" holds: 0.10 s from NASA's own constants (A2.18). |
| S36 (121) | SUPPORTED | NM: "Diurnal temperature range (equator): 95 K to 390 K (~ -290 F to +240 F)". 95 K = -178.15 C, 390 K = +116.85 C (conversion ours; the page gives K and F only). | 1 (single words only) | "About" covers the rounding. "Swings" fairly renders a diurnal range. |
| S41 (129) | SUPPORTED | NOAA-C caption: "If the Earth did not rotate on its axis, the atmosphere would only circulate between the poles and the equator in a simple back-and-forth pattern." Body text: "If the Earth did not rotate and remained stationary, the atmosphere would circulate between the poles (high pressure areas) and the equator (a low pressure area) in a simple back-and-forth pattern." The page credits "(Ross, 1995)" in its body. | 13 ("only circulate between the poles and the equator in a simple back-and-forth pattern") | The 13-word run is NOAA's own caption, word for word, and "in its words" stands directly before it, so it is a marked quotation. "The atmosphere would" (3 words) also matches but sits outside the marker; "without rotation" paraphrases "If the Earth did not rotate on its axis". The heating clause is gone from NOAA's mouth. Naming NOAA: see finding M2. |
| S43 (131) | PARTLY: "wind belts" and "get their shape from" are stronger than the cited words | NOAA-C: "Because the Earth rotates on its axis, circulating air is deflected toward the right in the Northern Hemisphere and toward the left in the Southern Hemisphere" and "Instead of circulating in a straight pattern, the air deflects ... resulting in curved paths". W-CF (P-04): "significantly influences large-scale circulation of winds and ocean currents". | 3 (W-AC "and the pattern"; W-CF "the rotation and"; NOAA-C 2) | No longer shares a word run with W-AC beyond three words (W-AC still reads "fundamentally, a property of Earth's size, rotation rate, heating and atmospheric depth"; nothing of that run remains). "Change the rotation and the pattern changes" is carried by NOAA's contrast (no rotation: simple back-and-forth; rotation: deflected, curved paths). Not carried: "wind belts" is not on NOAA-C, and "get their shape from the planet's turning" reads as the sole cause, where the pages say "deflected" and "significantly influences" (W-AC, opened for comparison only, lists heating with rotation). Tag `[F-17.4, P-04, P]` carries the sentence apart from those words. Not sent to the owner: the claim is a defensible paraphrase, not wrong. |
| S46 (137) | PARTLY: "working on" is not carried | NEF: "Our planet's rapid rotation and molten nickel-iron core give rise to a magnetic field, which the solar wind distorts into a teardrop shape in space." W-DT (F-18.3): "There are three requisites for a dynamo to operate: An electrically conductive fluid medium Kinetic energy provided by planetary rotation An internal energy source to drive convective motions within the fluid." | 3 ("iron and nickel", NEF) | NASA names rotation and the core as joint causes; it does not say the spin "works on" the core. W-DT gives rotation as a source of kinetic energy but lists a separate internal energy source for convection, which the sentence leaves out. A careful physicist would object that the spoken mechanism (spin acting on molten metal) is not what either page says. Coming straight after S45 ("You may have heard that without spin the magnetic field vanishes."), it also sounds like a confirmation of that claim before S48 to S52 qualify it. Goes back to the owner. |
| S59 (153) | SUPPORTED | B, section 1.3: "orbits shrink (a decreases) if Ωo > Ωs (P < Ps and Ωs consequently increases"; "Tidal evolution of Ωs or a will not occur in this system if Ωo = Ωs"; "the dissipation of tidal energy causing the bulge to “lag” behind the companion"; and the Earth-Moon system listed under "Ωs consequently decreases". NM: "Revolution period (days) 27.3217". | 3 ("faster than the", B) | With the Phobos clause cut, "trail behind it" (lag), "drag it inward" (orbit shrinks) and "begin to spin Earth up" (Ωs increases) each stand on B for a moon that circles faster than the planet turns; A2.19 gives the sign. Tag `[F-36, A2.19, P-03, F-15.3, P]` carries the whole sentence; F-37 and P-07 are no longer needed. |
| S64 (164) | PARTLY: the 2024 total rests on a secondary table and our sum | W-RE: "Therefore, it has a rotational kinetic energy of 2.14 × 10 29 J". W-WE table "Total energy supply by fuel in 2024 in exajoules (EI, 2025)": "Coal 165.06 (27.9%) Oil 199.05 (33.6%) Natural gas 148.6 (25.1%) Nuclear 30.74 (5.19%) Hydro 16.03 (2.71%) Renewables 32.74 (5.53%)"; no total is printed. Sum 592.22 EJ; 2.137e29 / 592.22e18 = 3.61e8 years. Energy Institute report: NOT OPENED. | 3 | The arithmetic holds and "roughly 360 million years" is right on the tabulated lines. The second reviewer's report that the Energy Institute gives 592.22 EJ could not be checked against the report itself. Wording unchanged; not sent to the owner. |
| S69 (172) | SUPPORTED (class P step) | W-EB: "Since the solid parts of the Earth are ductile, the Earth's equatorial bulge has been decreasing in step with the decrease in the rate of rotation"; NOAA-R: "Our planet's diameter bulges at the equator due to the centrifugal force created by the earth’s constant rotation"; NEF: "has the consistency of caramel" (the mantle); W-G as S23. | 2 | With "only" removed, the conditional matches S23 and what the pages and P-06 carry. |
| S73 (176) | SUPPORTED | NL (dated 26 June 2015): "the mean solar day – the average length of a day, based on how long it takes Earth to rotate – is about 86,400.002 seconds long"; "Scientists estimate that the mean solar day hasn’t been 86,400 seconds long since the year 1820 or so. This difference of 2 milliseconds, or two thousandths of a second ..." | 3 ("86 400 seconds") | 2015, "about two milliseconds", "86,400 seconds" and "around 1820" are each on the page. "By 2015" is a mild reading of the page's present tense in a 2015 article (see L4). |
| S74 (177) | SUPPORTED | NL: "Although Earth’s rotation is slowing down on average, the length of each individual day varies in an unpredictable way." | 5 ("on average the length of") | "Cannot be forecast exactly" is a fair rendering of "varies in an unpredictable way"; the 8-word run is gone. |

Counts: SUPPORTED 8 (S23, S30, S36, S41, S59, S69, S73, S74); PARTLY 4 (S11, S43, S46, S64); UNSUPPORTED 0; WRONG 0.

## Attribution

- NASA in the spoken text: no sentence of `script-v7.2.md` names NASA in its spoken words (the reading copy
  `script-v7.2-reading.md` contains the string "NASA" zero times). NMU, section "Super Intelligence (SI) Applications",
  reads: "attribution of the information directly to NASA is not permitted" and "References like “according to NASA”
  or similar are prohibited in SI products." Nothing spoken in v7.2 conflicts with that.
- Other names in the spoken text: NOAA (S41) and "lecture notes by Deguen and Lasbleis" (line 139, unchanged).
- NOAA's terms: NOAA-D (opened) says "Information presented on this website is considered public information and may
  be distributed or copied, unless specifically noted otherwise" and "The seals, initials, and agency identification can
  not be used without the written permission of the agency." It has no section on AI-made products. The noaa.gov policy
  pages were NOT OPENED (host refused by the proxy).

## Findings

High
- H1 (S11, line 87): "surface" is not carried. NASA's sheet lists "Wind speeds: 0 to 100 m/s" with no surface
  qualifier, so "the fastest surface wind speed listed" describes the figure as something the source does not say. The
  ratio itself (4.65) holds. Approved wording; goes back to the owner.

Medium
- M1 (S46, line 137): "fast spin working on a core" states a mechanism neither cited page states (NASA: rotation and the
  core "give rise to" the field; the dynamo page also needs an energy source for convection). It also reads as a
  confirmation of the claim raised in S45. Approved wording; goes back to the owner.
- M2 (S41, line 129): NOAA's site disclaimer says its "initials, and agency identification can not be used without the
  written permission of the agency". Whether naming NOAA as the source of a quoted caption is such a use is a legal
  question this reader cannot settle; the noaa.gov policy pages could not be opened. Factually S41 is sound. Because the
  owner's rule is to fail closed on an unresolved rights question, it is listed for the owner as a legal question only.
- M3 (S43, line 131): "wind belts" and "get their shape from the planet's turning" go beyond NOAA's "deflected ...
  curved paths" and the Coriolis page's "significantly influences"; heating also shapes the belts. Defensible
  paraphrase; not sent to the owner.
- M4 (S64, line 164): the Energy Institute report was NOT OPENED (403 challenge); the 2024 figure rests on Wikipedia's
  table and our own sum of its six lines. A source gap, not a wording problem.

Low
- L1 (S11): with NASA's name gone, "listed" has no lister on a single hearing ("listed" where?).
- L2 (S42, line 130, unchanged, tagged [meta]): it says NOAA's picture is "of a planet heated as ours is today". NOAA
  names high pressure at the poles and low at the equator but states no heating assumption, so this frame is the
  script's reading of the source, not a statement with no claim.
- L3 (`sources.md` P-04): its written step still leans on "F-17.2/F-17.3 (circulation set by rotation rate and
  heating)", which S43's tag no longer cites. A register note, not spoken words.
- L4 (S73): "By 2015" suggests a value reached by that year; NASA's 2015 article says the day "is about 86,400.002
  seconds long". Acceptable.

Listener read of the whole spoken text: apart from L1, L2 and the S45/S46 sequence in M1, no changed sentence
contradicts or repeats its neighbours. S56 (line 150, "the bulges would follow the Moon") and S59 ("would trail behind it")
agree. S70 (line 173) still says the Moon's tides "would begin to spin Earth back up", which matches S59 after the Phobos cut.

Suggestions (one per objected sentence; the owner's choice, not a rewrite):
- S11, suggestion: "For scale, the equator's figure is more than four times the fastest wind speed listed for today's Earth."
- S46, suggestion: "Earth's field comes from its fast spin together with a core of molten iron and nickel."

## Checker

`python3 -I docs/media-studio/flagship/earth-stops/check-script-v7.2.py`, run from that folder on 2026-12-17: exit
code 0, "problems: none" (spoken words 1369; 77 tagged sentences; S 17, D 22, P 12, M 2). It checks tags, ids, word
counts and number tokens; it checks neither what a page says nor what a qualifier like "surface" means.

Objections that must go back to the owner: S11 ("surface" not carried by the source), S46 ("working on" states a mechanism the sources do not), S41 (legal question about naming NOAA only; no factual objection).
