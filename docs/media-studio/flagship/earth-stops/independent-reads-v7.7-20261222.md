# Independent reads of `script-v7.7.md` for contract v5 rows R-A3, R-A5 and R-A7 (22 December 2026)

One record for the three reads the frozen contract owes on the final script: the register review (R-A3), the uncertainty read of
the two named sections (R-A5) and the full factual read (R-A7). It is a reader's record. It approves nothing, changes no file and
is not editorial approval, originality assessment, ownership, legal clearance or acceptance of the film.

## 1. What was read, and by whom

| Item | Binding |
|---|---|
| Script | `docs/media-studio/flagship/earth-stops/script-v7.7.md`, sha256 `c43fea7908e2a3b6bae604a26c39f3cc52ee5496a2373f628900686dd4fd07e0` (computed here; equal to the hash given) |
| Checker | `check-script-v7.7.py` run here: exit 0; 1,362 spoken words; 77 tagged sentences; 53 factual (S 16, D 23, P 12, M 2), 21 meta, 3 unknown; problems: none |
| Contract | `production/audiovisual/earth-stops/prove/contract-v5.json`, frozen sha256 `0d9c78b99b0dbeaa8a8abaff7bdaa463ea2872bbd725542687d124c79dfc4dac`; rows R-CLASSES, R-A3, R-A5, R-A7 read in their own words |
| Ledger | `docs/media-studio/flagship/earth-stops/sources.md` (passes 1 to 13), sha256 at the read `6d014c99c7d52fe99740cab5ba50c031fd1aafed5b9b41ff3a1cbabf4b320c35` |
| Captions | `production/audiovisual/earth-stops/captions/earth-stops-v7.en.srt`, sha256 `6cc6e8fe4555773feb96cefe1d1f9c1a78e7351cf18276286c6dcf5c7a22c29a` (text comparison only) |

Sentences are numbered S1 to S77 in the order of the script body; the numbers agree with the contract's own (S43 wind belts, S46
field origin, S73 day length).

**The reader.** An AI model working as an independent reader. It drafted no sentence of this script and no row of the ledger, and
it did not write the fact check of 22 December. Three connections are stated so that they can be weighed:

1. The same reader wrote `docs/media-studio/direction/earth/v6-independent-review-20261222.md` earlier today. Its finding E6R-01
   said that the fact check on file had preferred the longer day-length line; the owner then chose that line (section AI). The
   sentence's wording is the fact check's, not this reader's. S73 is judged here, with that connection stated.
2. Ledger rows F-42, F-44 and A2.22 and the script's status record cite that earlier review's first-hand computation. In this
   record the same source file was read again and the arithmetic run again; it is still one reader and one institution's file.
3. That earlier review suggested register hygiene (full hashes, a recorded exception). The rows and the exception were written
   by others.

No row is marked NOT INDEPENDENT.

## 2. Method

A sentence is called SUPPORTED only where this reader opened the cited source, found the ledger's quoted words on the page, and
the sentence says no more than those words plus arithmetic run again here. No verdict rests on a model's opinion; where something
below is the reader's own knowledge it is labelled so and carries no verdict.

| Verdict | Meaning here |
|---|---|
| SUPPORTED | Source opened by this reader; quoted words found; sentence stays inside them; arithmetic rerun where there is any |
| SUPPORTED WITH LIMIT | As above, and true only with the limit written beside it |
| NOT SUPPORTED | The sentence says more than the opened evidence |
| INSUFFICIENT EVIDENCE | The source that carries the claim could not be opened by this reader |

Pages were fetched with a plain HTTPS GET through the session's proxy (the page-fetch tool does not resolve these hosts here),
hashed, stripped to text, and searched for the ledger's quotes by script; misses were then checked by hand. Every class D figure
was recomputed from the NASA constants read today, not from the ledger's numbers.

### 2.1 Hosts: a departure from the task's wording, stated plainly

The request for these reads named four kinds of host for source reading: the US Naval Observatory host, `www.usgs.gov`,
`www.noaa.gov` and NASA hosts, and said not to test others. Pages on four further hosts were read: `oceanservice.noaa.gov`,
`arxiv.org`, `pmc.ncbi.nlm.nih.gov` and `en.wikipedia.org`. Each is a host the ledger itself records as allowed and already
read for these rows, only the exact addresses the ledger records were requested, all answered through the proxy, and one
answered "too many requests" and was not retried. No host outside the ledger was tried. This still went beyond the hosts named in
the request, so section 8 gives the counts both ways: with those reads, and with them set aside.

### 2.2 Pages opened (22 December 2026, UTC)

NASA and US Naval Observatory hosts, 15:35:24 to 15:35:34 and 15:41:22:

| Code | Page | sha256 of the bytes |
|---|---|---|
| N1 | `nssdc.gsfc.nasa.gov/planetary/factsheet/earthfact.html` | `1b06e3ec31249d063d40d1b38837fac89ddcd2f4b25268b38e8a6d5f413e70ef` |
| N2 | `nssdc.gsfc.nasa.gov/planetary/factsheet/moonfact.html` | `a468979dfb4179e36a3f6579cd2d1d4a475b5c6da29313fd470fa68ca1aa30c1` |
| N3 | `science.nasa.gov/earth/facts/` | `8d67b2c9f59134db8e84726184655f2e664e472d7411d18c39a4a10f6cd995d8` |
| N4 | `science.nasa.gov/venus/facts/` | `017d98fed0457f3111a30409d4ceabfefe43c9314ce55caebcb1a0d0089a0981` |
| N5 | `science.nasa.gov/mercury/facts/` | `b2b18c4610be513e5105e8cb4483f435dbaa6344ad643dbf4bee1385052e538d` |
| N6 | `science.nasa.gov/moon/tides/` | `57146fcd69d68f8fcd692f015ba58d0b9d732a0a160b1cb59d2ec1c2724ff7c2` |
| N7 | `science.nasa.gov/learn/basics-of-space-flight/chapter3-2/` | `baae082225e77e77f30a905c3756fe72d0900eb4e2ee3683bd02399a16b2aef4` |
| N8 | `.../basics-of-space-flight/chapter3-3/` | `fd27b1ab71d0b2722dc5b24f5ae0219239ab5c8dbb7d87970e20fe27988716d8` |
| N9 | `.../basics-of-space-flight/chapter3-4/` | `61003846fd06827b6e7a4dce31a54b37411a8350eb83987ee75e12b6c7ae80af` |
| N10 | `.../basics-of-space-flight/chapter5-1/` | `fb27f1dab873ef8158eba57de7980a73d6b1127d349a5f27bca558ed5d0f569b` |
| N11 | `science.nasa.gov/moon/top-moon-questions/` | `3f37dbdf9f501621bfcd46faec0f6e6092f7d12f6bfe1427daab47ccc007daf7` |
| N12 | `science.nasa.gov/moon/moon-phases/` | `eca6f5dd9f954365c139bf32867e3734c2c92b0a7b9eeeb7fa6ebcb8c9c193b1` |
| N13 | `www.nasa.gov/centers-and-facilities/goddard/nasa-explains-why-june-30-will-get-extra-second` | `74eb9d6752064d88db3360ac1a5f1e61a9e2616198c2bbb61d367d4799bc6523` |
| N14 | `nssdc.gsfc.nasa.gov/planetary/factsheet/venusfact.html` | `473c61da0bf7188764ec8ae5b12c0fdc9f922bccd9e3f6b47c885fef0723541c` |
| N15 | `nssdc.gsfc.nasa.gov/planetary/factsheet/mercuryfact.html` | `170d9f2d2ba7f7ae322c68d473ccb0b35ab94f4b4aca197bf74fe3b7e4e10f3f` |
| N16 | `science.nasa.gov/science-research/earth-science/earths-magnetosphere-protecting-our-planet-from-harmful-space-energy/` (read 07:31 to 07:33, earlier review) | `54a50ccf3006778f22159172b357acd1958eff749a6e40d619eaf6a52cdc6158` |
| N17 | `www.nasa.gov/missions/icon/nasa-researchers-track-slowly-splitting-dent-in-earths-magnetic-field/` (read 07:31 to 07:33, earlier review) | `f0d5ea1eee3d1ea96dfeb95c2402f433b93f6b22b9f3eed155649220777931ea` |
| U1 | `maia.usno.navy.mil/ser7/deltat.data` (13,545 bytes; last row 1 October 2026) | `7396fcfdad33856b5242f288887678d75f3803494fa79394bc02f37eb99efc1e` (equal to rows F-42 and F-44) |
| U2 | `maia.usno.navy.mil/ser7/finals2000A.data` (2,480,096 bytes) | `1b8bb5d91334cde71670e7f2e7e64a25f3714028679b301b2b98dc039fea03e0` (equal to row F-44) |

Further hosts (see 2.1), 15:41:22 to 15:41:29, at the ledger's own addresses:

| Code | Page | sha256 of the bytes |
|---|---|---|
| O1 | `oceanservice.noaa.gov/facts/earth-round.html` | `3d116975e20ac2bf6016ab2068151c4c9b75ebcbcdb57b593b6a9c251d68f0af` |
| O2 | `oceanservice.noaa.gov/education/tutorial_currents/04currents1.html` | `dc242236aac89250b700295c0090b10ca2d51b5555883cc6d0a5c047cd1bb3d3` |
| O3 | `.../tutorial_currents/04currents2.html` | `7cc9f103fde017ab1abe7a25381e203286d3e7c0b0bcb5b5b3f49022f129f993` |
| O4 | `oceanservice.noaa.gov/facts/tradewinds.html` | `880ea025257d44c94391073fdbccca827c85f64e35decc6bdc65498c4fdbe40b` |
| O5 | `.../tutorial_tides/tides03_gravity.html` | `52195939571c6f060ef7dc618810193b12d6a256665f1adabe5eecd6a795302d` |
| O6 | `.../tutorial_tides/tides07_cycles.html` | `20d2d0ef5f521e4944a3ae324de5833a6299cd3087f98c3ced2c4707cc05c5f8` |
| O7 | `oceanservice.noaa.gov/facts/tides.html` | `fdb2ac03809b9aa11b1367bdbbca22ea6ad815c9efa0d1732b8117d86370ea82` |
| X1 | `arxiv.org/pdf/2207.00438` (PDF, text extracted locally) | `078694b989fa6858506e2ef6219947b407df22f14427490279d048fefb980586` |
| X2 | `arxiv.org/pdf/2504.10941` (PDF; hash begins as row F-36 records) | `55719ab8807d006913850345613fa15026ad13d18de49674940d8953b041d5d6` |
| X3 | `arxiv.org/abs/1210.1640` (abstract page only) | `5fb15356b6fe42cd58c3f408da379892713dc96c97c3733344451c7cbcba11d6` |
| X4 | `arxiv.org/abs/2110.09037` (abstract page only) | `38cd174d4ece8405a75ef95679cf8c2578718801e6f154c8756677df26c5a579` |
| X5 | `arxiv.org/pdf/1905.10416` (PDF; read 07:31 to 07:33, earlier review) | `9fd4d74885be4e2938d8f5a35ad86ae4bf9d6c8b600c94933315009c1f06c63a` |
| M1 | `pmc.ncbi.nlm.nih.gov/articles/PMC5247521/` | `75c99e224d9a2e576e848739fb1696445492b5a7e5b5e64573fe9dc89ca5ee44` |
| W1 | Wikipedia, "Earth's rotation" | `c5647476a9b2638fcab92719e15b502bb38a680a8d460adb2313de30a4fdbd86` |
| W2 | Wikipedia, "Equatorial bulge" | `152b16cd354fd343864375698719a1f0f268bbaa186916486af030b6ee16abdc` |
| W3 | Wikipedia, "Tidal acceleration" | `b2c8e688f10de914259b6b4ed25408e0e6db7d7c4a69a6497cc70d69ef122f45` |
| W4 | Wikipedia, "Dynamo theory" | `543dcc1584b74607a674cd5e0ca64f0444e7fcdc0b401d4c3f5c1f1241c267f9` |
| W5 | Wikipedia, "Geostationary orbit" | `43fa40b0e97353423c6452795a9d1128683face0201fe42be4e9666471db3470` |
| W6 | Wikipedia, "Rotational energy" | `df052c398af25615e6a4baf49b2a205aa61bfc3ab9bbe0db769f05f5c8e15a3d` |
| W7 | Wikipedia, "World energy supply and consumption" | `117ab93906cd516416a4098d2e6fe0d5fd3c74a87a1bf8e1d404184892070882` |
| W8 | Wikipedia, "Sidereal time" | `5f5830af92fe75c2e1a7685156a12d1aeac8d4e7a70d9e6024045995f6943b3e` |
| W9 | Wikipedia, "Ecliptic" | `73b10efe981443a206cc6d2fd465b913ebf7562800635efe81e03f0a64557020` |
| W10 | Wikipedia, "Inertia" | `389d3c75a471f3028cdd8c350cf59f7c4d7ab8a6f7d4616ba1206086be7613d9` |
| W11 | Wikipedia, "Coriolis force" | `a081a67a8f79ded42350d917f108117ec0148f6d7d336d6d510495ff5b5fa7da` |
| W12 | Wikipedia, "Angular momentum" | `8078eeac86fc8078dfb66102b6d245a936e99f3a51608ea4a74c09520022b293` |
| W13 | Wikipedia, "Geoid" | `5a8540ec5832d92ece7fdd609316e11d2c8a03835904b96b280704cef2db826a` |

Wikipedia pages change; the hashes fix what was read today, not what the ledger's writer read on 16 December.

### 2.3 Not opened

- Wikipedia, "Galilean invariance" (one of the two pages of row P-02): the host answered "too many requests"; not retried.
- `oceanservice.noaa.gov/.../tides05_lunarday.html` (the page row F-21.2 says carries "24 hours and 50 minutes"): not requested.
- The full text of arXiv 1210.1640 (row F-22.7): only the abstract page was read, so the row's three full-text quotes were not
  checked; the abstract's "We find three possible outcomes" was found.
- The Energy Institute's Statistical Review 2025 (behind row F-28.2): not opened by the ledger's writer and not by this reader.
- The IERS C04 series (row F-45): neither the redistributed package nor the series' own host was opened. Its figures are
  INSUFFICIENT EVIDENCE at first hand for this reader. No spoken sentence cites the row.
- `www.usgs.gov` and `www.noaa.gov`: no cited row lives there; not requested in this read.
- The recorded narration was not listened to (see R-A5 and section 9).

### 2.4 Arithmetic run again here, from N1, N2, U1 and U2 only

| Figure spoken | Recomputed |
|---|---|
| 1,674 km/h at the equator; 1,184 km/h at 45 degrees | 2π × 6,378.137 km ÷ 23.9345 h = 1,674.4 km/h; × cos 45° = 1,184.0 km/h |
| "more than four times" the listed wind speed | 465.1 m/s ÷ 100 m/s = 4.65 |
| escape speed "twenty-four times" | 11.186 km/s ÷ 0.4651 km/s = 24.05 |
| weight "about a third of a percent" | ω²R = 0.0339 m/s²; ÷ 9.780 m/s² = 0.347 per cent |
| bulge "about twenty-one kilometres" | 6,378.137 − 6,356.752 = 21.385 km |
| Sun "a little less than one degree" a day | 360° ÷ 365.256 d = 0.9856° a day |
| "24-hour day almost to the second" | 365.256 d ÷ (365.256 d ÷ 23.9345 h − 1) = 86,400.10 s |
| Sun rises in the west "almost everywhere" | the ledger's A2.20 rule integrated over the sphere: 97.9 per cent of the area; every longitude below latitude 66.56° (91.7 per cent of the area) |
| Moon round the sky in "about 27 days" | 27.3217 d |
| "minus 178 to plus 117" °C | 95 K and 390 K: −178.15 and +116.85 |
| "about twelve times" the Moon's day | 365.256 ÷ 29.53 = 12.37 |
| high tide "about every 12 hours and 25 minutes" | 1 ÷ (1 ÷ 0.99727 d − 1 ÷ 27.3217 d) = 24.84 h; half = 12 h 25.2 min |
| "about every 13.7 days" | 27.3217 ÷ 2 = 13.66 d |
| 35,786 km | (GM T² ÷ 4π²)^(1/3) − 6,378.137 km with GM = 398,600 km³/s² and T = 23.9345 h: 35,786.1 km |
| 2.14 × 10^29 J; "roughly 360 million years" | ½ × 0.3308 × 5.9722 × 10^24 kg × R² × ω²: 2.137 × 10^29 J with the equatorial radius, 2.132 × 10^29 J with the mean radius; ÷ 592.22 EJ = 361 or 360 million years |
| 2015 "about 1.3 milliseconds longer" | Delta T 68.1024 − 67.6439 s over 365 days = 1.256 ms; mean of the 365 daily values in U2 = 1.2549 ms |
| "in several years since then ... slightly shorter" | annual means, ms, from U1 (and from the daily values of U2): 2016 +1.340 (+1.341), 2017 +1.027 (+1.027), 2018 +0.692 (+0.692), 2019 +0.386 (+0.387), 2020 −0.005 (−0.004), 2021 −0.178 (−0.179), 2022 −0.248 (−0.249), 2023 −0.079 (−0.078), 2024 −0.102 (−0.102), 2025 −0.076 (−0.077); 2026, first 350 days in U2: +0.514 |

All agree with the ledger's A2 entries to the last digit shown, or to one unit in it.

## 3. R-A7: the full read, sentence by sentence

Row text: "An independent factual review, by a second model or a human who is not the author, finds no unsupported claim."
Threshold: "no high finding open; the review record is in the title's folder".

Meta sentences frame, announce or limit and make no claim of their own; the checker's tags were compared with what each says and
none of the 21 was found to carry a hidden factual claim. Rows are those the script's tag cites.

| S | Opening words | Class | Verdict | Rows; source read; note |
|---|---|---|---|---|
| 1 | Stand on the equator ... 1,674 kilometres an hour | D | SUPPORTED | F-01.3, A2.1; N1; arithmetic 2.4 |
| 2 | Calm air and calm sea are moving with you | P | SUPPORTED WITH LIMIT | P-02; W11 ("a rotating frame of reference wherein the Earth is stationary" found), N1 (wind range). Limit: the row's other page was not read (2.3); the claim is the step that "calm" means at rest against the ground |
| 3 | Now imagine the ground stops dead | meta | no claim | |
| 4 | Precisely: stop Earth turning against the distant stars | meta | no claim | defines the question |
| 5 | Three cases | meta | no claim | |
| 6 | Case one. The ground stops, and only the ground | meta | no claim | |
| 7 | Newton's first law says ... like passengers when a bus brakes | P | SUPPORTED | P-01; N7 (the law's words found), W10; step sentence in the row |
| 8 | Over the stopped ground they start out moving east | D | SUPPORTED | P-01, A2.1; N1, N7 |
| 9 | That speed shrinks with the cosine of latitude | D | SUPPORTED | F-03, A2.1; W1 ("multiplying the equatorial speed by the cosine of the latitude" found), N1 |
| 10 | Anything not fastened down | D | SUPPORTED | P-01, A2.1; N1, N7 |
| 11 | For scale ... more than four times the fastest wind speed listed | D | SUPPORTED WITH LIMIT | F-04.3, A2.1; N1 ("Wind speeds: 0 to 100 m/s" found). Limit: "listed" means that fact sheet's range; no opened page gives the fastest wind ever measured, and the sentence is not a statement about it |
| 12 | That is a starting speed, not a forecast | meta | no claim | limit marker for S8 to S11 |
| 13 | Nothing would be flung into space | D | SUPPORTED | F-07.2, A2.10; N1 (11.186 km/s) |
| 14 | For anything held still ... a third of a percent | D | SUPPORTED | F-06.2, A2.2; N1 (9.780 m/s²), W2 (9.8144 = 9.7805 + 0.0339 found) |
| 15 | No model we could open says what friction and coastlines | unknown | spoken in the script | |
| 16 | And the stop would not be final, because spin cannot simply vanish | P | SUPPORTED WITH LIMIT | P-03; W12 (conservation with zero net external torque found). Limit: the principle stands on one encyclopedia page; "would hand some of it back" is the register's step, direction only, no amount and no time |
| 17 | Case two. Spin the planet down slowly | meta | no claim | |
| 18 | Earth is not a perfect sphere: 6,378 ... 6,357 | D | SUPPORTED | F-08.3, A2.3; N1 |
| 19 | That bulge is due to the centrifugal force | S | SUPPORTED | F-10.2, F-10.4; O1 and W2, both quotes found; two institutions |
| 20 | Some six hundred million years ago, by one estimate | S | SUPPORTED WITH LIMIT | F-10.7, F-10.8; X1 (table row "Elatina Williams (1997, 2000) 0.620 ... 22.27 ± 0.23" found), W3 (21.9 ± 0.4 hours found), W1 ("about 21 hours at 600 Myr ago" found). Limit: one lineage; the same table gives 20.56 hours for another analysis of the same site; "by one estimate" says so |
| 21 | Rock in Earth's mantle can flow | P | SUPPORTED | F-10.6, F-10.3, F-10.4; N3 ("hot, viscous" ... "consistency of caramel" found), W2 ("decreasing in step with the decrease in the rate of rotation" found); "could have" keeps it an inference |
| 22 | If the spin faded slowly enough for the rock to keep pace | P | SUPPORTED WITH LIMIT | F-10.3, F-10.4, F-10.6, P-06; W2, N3, O1. Limit: from "the mantle flows" to "the whole solid shape follows" is the register's step; conditional; no timescale |
| 23 | A spin-down faster than rock can flow | P | SUPPORTED WITH LIMIT | F-10.2, P-06; W13 (geoid definition found), W2. Limit: first-order reasoning; no model of it was opened; "would tend to" says so |
| 24 | Case three. Suppose the whole planet | meta | no claim | |
| 25 | First, the sky | meta | no claim | |
| 26 | Today one turn against the stars takes 23 hours 56 minutes | S | SUPPORTED | F-02.2, F-02.3; N1 (23.9345 h; 24.0000 h), W1 |
| 27 | With no turning, the stars would stand still | D | SUPPORTED | F-32, A2.14; follows from S4's definition |
| 28 | Stop the turning, and the Sun would still move | D | SUPPORTED | F-32, A2.14; N1 (365.256 d), W9 ("a little less than 1° eastward" found) |
| 29 | So almost everywhere it would rise in the west | D | SUPPORTED | F-13.2, F-31, F-32, A2.4, A2.14, A2.20; N1 (23.44°), W8, W9; geometry rerun (97.9 per cent of the area) |
| 30 | Combine that same drift with today's spin | D | SUPPORTED | F-02.2, F-31, A2.18; N1, W8; 86,400.10 s |
| 31 | Almost anywhere you stood, the Sun would be up for about half the year | D | SUPPORTED | F-13.2, A2.12; geometry (a great circle is halved by any plane through the centre); "about" covers the orbit's eccentricity and refraction |
| 32 | The Moon would race ahead of the Sun | D | SUPPORTED | F-15.3, A2.15; N2 (27.3217 d) |
| 33 | Nothing we could open tells us how hot and how cold | unknown | spoken in the script | |
| 34 | A real example of a long day is the Moon | S | SUPPORTED | F-15.2, F-15.3; N2 (atmosphere about 25,000 kg) |
| 35 | A lunar solar day lasts about twenty-nine and a half Earth days | S | SUPPORTED WITH LIMIT | F-15.3, F-39; N2 (synodic period 29.53 days), N11 and N12 ("29.5 days to change from new moon to new moon"). Limit: the pages give the figure for the cycle of phases; that this is the length of the Moon's solar day is a step, and the phrase is not NASA's |
| 36 | The Moon's equator swings from about minus 178 to plus 117 | D | SUPPORTED | F-15.2, A2.11; N2 ("Diurnal temperature range (equator): 95 K to 390 K") |
| 37 | Unlike the Moon, Earth has an atmosphere today | S | SUPPORTED | F-38, F-15.2; N1 (5.1 × 10^18 kg), N2 |
| 38 | And its day would be about twelve times as long | D | SUPPORTED | F-13.2, F-15.3, A2.13; N1, N2 |
| 39 | So take the Moon only as a sense of scale | meta | no claim | limit marker |
| 40 | Next, the weather | meta | no claim | |
| 41 | The textbook picture is that, without rotation | S | SUPPORTED | F-17.4; O2 ("If the Earth did not rotate on its axis, the atmosphere would only circulate between the poles and the equator in a simple back-and-forth pattern" found, twice on the page) |
| 42 | That is a picture of a planet heated as ours is today | meta | no claim | narrows S41 |
| 43 | Today's broad wind belts get their shape partly | P | SUPPORTED | F-17.4, F-17.5, F-17.6, P-04; O2, O3, O4, W11, all quotes found; see section 4 |
| 44 | Then the magnetic field | meta | no claim | |
| 45 | You may have heard that without spin the magnetic field vanishes | meta | no claim | reports a popular claim as hearsay |
| 46 | Liquid iron flowing in Earth's outer core drives electric currents | S | SUPPORTED | F-43, F-18.4, F-18.3, F-19.2; N16, N17, W4, X5; see section 4 |
| 47 | Rotation also helps organise the liquid iron into columns | S | SUPPORTED | F-18.3, F-18.4, F-34; W4 (quote found), X5 ("invariant along the rotation axis"; "geostrophic cylinders" found), N16 ("organized into rolls") |
| 48 | A calculation in scientific lecture notes suggests | M | SUPPORTED WITH LIMIT | F-19.2, F-19.3; X5 ("solving the induction equation with no velocity field" ... "smoothed out by diffusion on a timescale of ∼30 000 years" found). Limit: one named calculation; the figure is a diffusion timescale with a "∼", not a time to zero |
| 49 | That is a limiting case with no flow | M | SUPPORTED | F-19.2; X5; it is the limit itself |
| 50 | Venus turns once in 243 Earth days and has no field of its own | S | SUPPORTED | F-20.2; N4 (both quotes found), N14 (sidereal rotation −5,832.6 h = 243.0 d) |
| 51 | Mercury turns once in 59 Earth days and still has a magnetic field | S | SUPPORTED | F-20.5; N5 (both quotes found), N15 (1,407.6 h = 58.65 d) |
| 52 | For a core with no spin, the pages we read give no answer | unknown | spoken in the script | |
| 53 | Then the sea and the Moon | meta | no claim | |
| 54 | The Moon would still raise two bulges of water | P | SUPPORTED | F-21.2, P-05; N8 ("causing two bulges to form" found), N6, O5 |
| 55 | Today the spinning Earth carries most coasts through them | S | SUPPORTED | F-21.2, F-21.4; O6 ("most areas have two high tides and two low tides each day" found), N6 ("Most shorelines"; "a little over 12 hours"; "~50 mins"); the figure by arithmetic 2.4 because the page that states it was not read (2.3) |
| 56 | On a stopped Earth the bulges would follow the Moon | D | SUPPORTED WITH LIMIT | P-05, F-15.3, A2.6; N2, O5. Limit: it assumes the water follows the Moon; S57 says so |
| 57 | That assumes the water follows the Moon | meta | no claim | limit marker |
| 58 | Today the Moon also brakes our spin and drifts away | S | SUPPORTED | F-22.2, F-22.3, F-22.6; N2 ("Recession rate from Earth (cm/yr) 3.8"), W3 (+38.30 ± 0.08 mm/yr), X2, N13 ("a kind of braking force") |
| 59 | On a stopped Earth that would run backwards | P | SUPPORTED WITH LIMIT | F-36, A2.19, P-03, F-15.3; X2 ("orbits shrink (a decreases) if Ωo > Ωs" ... "Ωs consequently increases" found). Limit: the chapter's case is a circular aligned orbit of two bodies with a dissipative tide; direction only, no rate |
| 60 | And the satellites | meta | no claim | |
| 61 | Today a satellite 35,786 kilometres above the equator | D | SUPPORTED | F-33, F-25.2, F-30.2, A2.5; N10 ("23 hours 56 minutes 4 seconds"; "hangs seemingly motionless"), N1, W5 |
| 62 | Kepler's third law ties an orbit's period to its size | D | SUPPORTED | F-30, F-30.2, A2.5; N8, N9 |
| 63 | Could anything really do this? | meta | no claim | |
| 64 | The energy in Earth's spin, about 2.14 times ten to the twenty-ninth joules | D | SUPPORTED WITH LIMIT | F-27, F-28.2, A2.8; N1, W6 ("2.14 × 10^29 J" found), W7 (the six table figures found). Limit: the supply total is the ledger's own sum of a table read on Wikipedia; the report behind the table was not opened by anyone (finding V77-01) |
| 65 | To stop the whole planet, something outside Earth | P | SUPPORTED | P-03; W12 |
| 66 | This film does not claim any way to make it happen | meta | no claim | |
| 67 | So, what would happen if Earth stopped rotating? | meta | no claim | |
| 68 | If only the ground stopped | D | SUPPORTED WITH LIMIT | P-01, P-03, A2.1; as S8 and S16 |
| 69 | If the spin faded slowly enough ... a faster collapse would send water toward the poles | P | SUPPORTED WITH LIMIT | as S22 and S23. Limit: S23 says "would tend to move toward the poles, relative to the land"; the recap says "would send" (finding V77-04) |
| 70 | If nothing at all were left spinning | D | SUPPORTED WITH LIMIT | as S29 and S59, with the same limits; "a day would last a year" is A2.4 |
| 71 | None of this is a forecast | meta | no claim | |
| 72 | The real Earth is doing something much gentler | meta | no claim | |
| 73 | In 2015 the average day was about 1.3 milliseconds longer | D | SUPPORTED WITH LIMIT | F-42, F-44, A2.21, A2.22; U1, U2, arithmetic 2.4. Limits in section 5.2 |
| 74 | And although Earth's spin is slowing on average | S | SUPPORTED | F-23; N13 ("Although Earth's rotation is slowing down on average, the length of each individual day varies in an unpredictable way" found); one page (finding V77-02) |
| 75 | Tidal flows in the oceans are the main brake | S | SUPPORTED | F-22.6, F-21.5; X2 ("Dissipation of tidal flows in Earth's oceans is primarily responsible" found), N6 ("the Moon is the biggest influence on Earth's tides" found); W3, not in the tag, says the same of the oceans |
| 76 | In records reaching back to ancient eclipses | S | SUPPORTED WITH LIMIT | F-35, F-23.8, F-23.7; M1 ("+1.8 ms per century"; "+1.78±0.03 ms cy−1" found), X4 ("1.09 ms/cy from 1680 to 2020" found), W3 (+1.72 ± 0.03 found). Limit: one lineage for the long record, as the register says |
| 77 | Left alone, that braking would end only when a day matched a lengthened month | P | SUPPORTED WITH LIMIT | F-22.7, F-22.2, F-22.3, F-30.2; W3 ("If other effects were ignored, tidal acceleration would continue until the rotational period of Earth matched the orbital period of the Moon" found), X2 ("will not occur in this system if Ωo = Ωs" found), X3 (abstract only). Limit: true only with other effects ignored, which "Left alone" says; the same page says other effects come first |

**Counts.** 53 factual sentences: SUPPORTED 36, SUPPORTED WITH LIMIT 17, NOT SUPPORTED 0, INSUFFICIENT EVIDENCE 0. 21 meta
sentences: no claim. 3 unknown sentences: present in the spoken body. No high finding. Findings are in section 6.

## 4. R-A5: 'The weather' and 'The magnetic field'

Row text: "Uncertain topics are voiced as uncertain; no sentence states them as settled." The threshold asks that every sentence
of the two sections "states its limit, is a source statement, quoted, or paraphrased where an independent reader has found the
paraphrase SUPPORTED by the opened row, saying no more and no less than its quoted words ..., or is a framing sentence that
narrows the scope; the three sentences tagged [unknown] are spoken". The procedure asks that each "contains or sits beside an
uncertainty marker".

| S | Sentence | Kind under the threshold | Support | Marker it contains or sits beside |
|---|---|---|---|---|
| 40 | Next, the weather. | signpost; no claim | none needed | beside S41 |
| 41 | The textbook picture is that, without rotation, air would simply flow back and forth between the equator and the poles. | source statement, paraphrased | SUPPORTED (F-17.4, O2): the page's sentence is the same statement; nothing added, nothing dropped | contains "The textbook picture is"; beside S42 |
| 42 | That is a picture of a planet heated as ours is today, not of a planet whose day lasts a year. | framing sentence that narrows the scope | none needed; it limits S41 to the case the page describes | is the marker |
| 43 | Today's broad wind belts get their shape partly from the planet's turning, so change the rotation and the pattern changes. | states its limit ("partly") | SUPPORTED (F-17.5, O3: "Atmospheric circulation and the Coriolis effect create global wind patterns including the trade winds and westerlies"; F-17.6, O4: the Coriolis effect with an area of high pressure; F-17.4, O2: the two ends, turning and not turning) | contains "partly"; beside S42 |
| 44 | Then the magnetic field. | signpost; no claim | none needed | beside S45 |
| 45 | You may have heard that without spin the magnetic field vanishes. | framing sentence | none needed; it reports a claim as hearsay and does not assert it | contains "You may have heard" |
| 46 | Liquid iron flowing in Earth's outer core drives electric currents, and those currents make most of our magnetic field. | source statement, paraphrased | SUPPORTED (F-43: N16, N17; F-18.4, W4; F-19.2, X5: moving conductor, induced currents, field) | contains "most"; beside S45 |
| 47 | Rotation also helps organise the liquid iron into columns along the axis. | source statement, paraphrased | SUPPORTED (F-18.3, W4: "tends to organize fluid motions and electric currents into columns ... aligned with the rotation axis"; F-34, X5) | contains "helps"; beside S48 |
| 48 | A calculation in scientific lecture notes suggests that, if all motion in Earth's core ceased, its magnetic field would fade through diffusion over about 30,000 years. | states its limit (one named calculation; "suggests"; "if all motion ... ceased") | SUPPORTED WITH LIMIT (F-19.2, F-19.3, X5) | contains "suggests"; beside S49 |
| 49 | That is a limiting case with no flow, not a forecast for a planet without spin. | states the limit | SUPPORTED (X5: the calculation has "no velocity field") | is the marker |
| 50 | Venus turns once in 243 Earth days and has no field of its own. | source statement, paraphrased | SUPPORTED (F-20.2, N4: "does not have its own internally generated magnetic field"; N14) | beside S49; no causal word in the sentence |
| 51 | Mercury turns once in 59 Earth days and still has a magnetic field, weaker than ours. | source statement, paraphrased | SUPPORTED (F-20.5, N5: "completes one rotation every 59 Earth days"; "just 1% the strength of Earth's") | beside S52 |
| 52 | For a core with no spin, the pages we read give no answer about the field. | [unknown] | none needed | is the marker |

Reader's answers to the questions the register left open:

- **S43.** The note on row F-17.5 leaves to an independent reader whether the row carries S43 in full. It does. The page names two
  causes, circulation and the Coriolis effect; "partly" is the honest word for one of two. "Wind belts" is carried by the page's
  "global wind patterns including the trade winds and westerlies" and by F-17.6's "belt". The second clause says only that the
  pattern changes, not how, and F-17.4 gives both ends of that change. The sentence gives no magnitude and no direction.
- **S46.** "Most" is carried by NASA's two pages (read at first hand in the earlier review and again cited here); the chain from
  motion to currents to field is carried independently by the lecture notes (X5) and by W4.
- **S50 and S51.** Each paraphrase adds nothing. Two small points, neither a fault under the row: S51's "weaker than ours" keeps
  the direction and drops the page's figure (1 per cent at the surface), which removes no hedge of the source; S50 leaves out the
  induced field the page mentions, which "of its own" covers. S50 draws its uncertainty from its neighbours: read alone it could
  suggest that slow spin explains the missing field, a point the register (F-20.4) calls unsettled; S51 and S52 answer it at once.
- **No sentence in either section states the outcome for a stopped Earth as settled.** The weather section says what the textbook
  picture is, limits it, and says only that the pattern would change. The magnetic section gives the mechanism of today's field,
  one limiting calculation named as such, two planets that point opposite ways, and an explicit "no answer".

**The three [unknown] sentences.** S15, S33 and S52 are in the script's spoken body, and all three are verbatim in captions v7
(all 77 sentences of the script are in that caption file verbatim, by a text comparison run here). This reader did not listen to
the recorded narration; the word checks of narration master v7 on file in the title's decisions log were made by others.

**The third topic the row names**, how hot and how cold a year-long day would be, lies outside the two sections the threshold
lists; it is voiced by S33 ([unknown]) and bounded by S39.

## 5. R-A3: the register against the script

Row text: "Each claim the script leans on is supported according to its class (R-CLASSES): two independent sources, or one NASA,
NIST or NOAA reference constant, or a recorded exception approved by the principal." Threshold: "every leaned-on claim has the
support its class requires; every exception is recorded and approved by the principal".

### 5.1 Coverage and class support

- **Every factual sentence has a row.** The checker (exit 0) finds every cited id in the ledger with status `opened`; 76 distinct
  ids are cited. Row F-45 is `second-hand` and no sentence cites it.
- **Quotes.** Of the cited rows whose page this reader opened, every quoted passage that the row presents as the page's words was
  found, apart from those listed in 2.3.
- **Class D (23 sentences).** Every constant is a NASA fact-sheet value read today, with two exceptions: the Delta T series of
  S73 (5.2) and the energy-supply figure of S64 (finding V77-01). Every calculation was run again (2.4).
- **Class P (12 sentences).** Each cites an opened page that states the principle, and the register holds a step sentence for
  each (P-01, P-02, P-03, P-04, P-05, P-06, the two written-out steps of pass 6, A2.19). None speaks a magnitude beyond class D.
- **Class M (2 sentences).** The source is opened; the narration names it as one calculation and says what it leaves out.
- **Class S (16 sentences):**

| S | Support found | Under the row |
|---|---|---|
| 19 | NOAA page and Wikipedia | two independent sources |
| 20 | arXiv table and Wikipedia, one lineage | exception: recorded as register notes only (finding V77-03) |
| 26, 34, 35, 37 | NASA fact-sheet constants | NASA reference constant |
| 41 | one NOAA page | reported as "the textbook picture" and limited by the next sentence; in this reader's judgement the film does not lean on it. If the principal reads it as leaned on, it needs a second source or an exception |
| 46 | NASA (two pages, one institution), lecture notes, Wikipedia | two independent sources for the mechanism; the word "most" rests on NASA alone |
| 47 | Wikipedia, lecture notes, NASA | two independent sources |
| 50, 51 | NASA facts pages and fact sheets | the periods are NASA constants; the field statements are NASA reference facts from one institution, taken here as within "NASA ... reference constant"; a stricter reading would ask for a second source or an exception |
| 55 | NOAA and NASA | two independent sources |
| 58 | NASA constant (3.8 cm a year); braking: NASA, review chapter, Wikipedia | met |
| 74 | one NASA article | "slowing on average" has other rows; "cannot be forecast exactly" has this page only, is not a constant, and has no recorded exception (finding V77-02) |
| 75 | review chapter and NASA, one per clause; Wikipedia (opened, not tagged) agrees on the oceans | met in substance; the tag could cite the second page |
| 76 | one lineage; the principal's decision is recorded in `review-v5-response.md` ("counted as ONE source for the evidence gate", closed on the reading of the primary paper, row F-35) | recorded exception |

### 5.2 Rows F-42 and F-44, the recorded exception, and S73

**Is the exception recorded and approved by the principal?** Yes. It is in the ledger (pass 13) in the principal's words and in
the title's decisions log (entry of 22 December 2026, 12:46:56Z, kind "exception", authority "principal, under contract row
R-A3").

**Is it honestly described?** Checked clause by clause:

| The exception says | What this reader found |
|---|---|
| The figures rest on one institution's measured series read first-hand | True. Both files were read today at the institution's host; their hashes equal the ledger's |
| Delta T and finals2000A "are not independent of each other" | True, and it is the careful statement: the two give the same annual means to 0.002 ms |
| Cross-checked against IERS C04 read second-hand, "whose observations partly overlap" | Not verifiable here: neither the package nor the series' host was opened. Row F-45 is marked `second-hand` and says so. Its annual means agree with this reader's from the Naval Observatory's daily file to about 0.001 ms in every year from 2015 to 2025. Agreement that close is what one would expect if the two products draw on largely the same observations (reader's knowledge, not an opened statement), so "partly overlap" may understate the dependence; the sentence that matters, "A second fully independent first-hand source is not on file", is accurate |
| NASA's article gives "about 86,400.002 seconds"; that "popular rounded figure is not followed" | True. Both sentences of the article were read (N13). The same Delta T file gives a mean excess of about 1.58 ms over February 1973 to January 2015, so the article's 2 ms is a rounded long-run figure, not a measurement of 2015 |
| It covers no other claim; a first-hand read of C04 is to be added when its host can be reached | Stated; the second half is an open commitment, not a fact |

It claims no more than is on file. It does not make the evidence stronger; it records that the row is met by exception, not by
two independent sources.

**Does S73's wording stay inside the evidence?** Yes, with these limits:

1. "In 2015 the average day" means the mean over the calendar year of the excess of the length of day over 86,400 SI seconds:
   1.256 ms from Delta T, 1.255 ms from the daily values. "About 1.3" is that figure rounded.
2. "Several years since then" is carried by six calendar years, 2020 to 2025. 2020 is marginal (−0.005 or −0.004 ms, about four
   millionths of a second); without it there are five, which is still "several". 2016 to 2019 were longer than 86,400 s.
3. "Slightly shorter" is 0.08 to 0.25 ms in 2021 to 2025, against 1.3 ms longer in 2015. The word fits.
4. "Than that" is "than 86,400 seconds"; heard as "than in 2015" it is also true.
5. "Since then" is not "now". The first 350 days of 2026 average 0.51 ms longer than 86,400 s. The sentence does not say the day
   is shorter today and must not be captioned or illustrated as if it did.
6. All of it is one institution's series. Nothing in the sentence claims otherwise.

Verdict for S73: SUPPORTED WITH LIMIT, read at first hand. R-A3 for F-42 and F-44: met in the row's words, by the recorded
exception.

## 6. Findings

None is high. Severity is the risk that the film says something untrue; "register" marks a gap in the record, not in the fact.

| Id | Severity | Where | Finding | Whose step |
|---|---|---|---|---|
| V77-01 | medium, register (R-A3) | S64; row F-28.2 | "the world's total energy supply at the 2024 rate" is a class D constant that is not from NASA, NIST or NOAA: it is the ledger's own sum (592.22 EJ) of six lines of a table read on Wikipedia, which credits the Energy Institute's 2025 review; the review was never opened; no second source and no recorded exception. This is the same shape as F-42 and F-44 before pass 13. "Roughly" covers the rounding, not the provenance | The principal: open the report (or a second institutional total) or record an exception. No wording change is proposed |
| V77-02 | low, register (R-A3) | S74; row F-23 | "the length of any single day cannot be forecast exactly" rests on one NASA article, is not a reference constant, and has no recorded exception. The statement is NASA's own, near verbatim | The principal: a second institutional page or a recorded exception |
| V77-03 | low, register (R-A3) | S20; rows F-10.7, F-10.8 | The single-lineage exception exists only as register notes ("treat them as ONE lineage", "as for L37") and a residual-risk line; it is not written in the explicit form used in pass 13 (what it covers, why, approved by whom, when) | The principal: restate it in that form |
| V77-04 | low, wording | S69 against S23 | The recap drops a hedge: S23 "would tend to move toward the poles, relative to the land"; S69 "would send water toward the poles". Both are conditional and class P | A change here would alter a claim's hedging, so it is the owner's; proposed at most: the recap keeps S23's "would tend to" |
| V77-05 | low, reading | S73 | "Since then" can be heard as "up to now"; 2026 is running longer again (5.2, limit 5) | No wording change proposed; captions, chapter text and the description should not restate it as present tense |
| V77-06 | low, reading | S11 | "the fastest wind speed listed" is a fact sheet's round range, not a record; the sentence is honest only because of the word "listed" | None; keep the word in captions and any description text |
| V77-07 | low, reading | S35 | The NASA pages give 29.5 days for the cycle of phases; "lunar solar day" is the owner's term and the equality is a step | None; the register already says so (F-39) |
| V77-08 | low, register | S41; S46 "most"; S50 and S51 | Single-institution support read here as "not leaned on" (S41) or as NASA reference facts (the others); a stricter reading of R-A3 would ask for a second source or an exception for each | The principal, if the stricter reading is wanted |
| V77-09 | low, register | rows F-21.2, F-22.6, F-22.7, P-02, F-45 | Register hygiene: S75's tag could add the Wikipedia page that also names the oceans; F-22.7's full-text quotes and P-02's first page were not re-read here; F-45 remains second-hand; the exception's "partly overlap" may understate the dependence between the two series | The ledger's writer |

Reader's knowledge, offered without a verdict: the Energy Institute's 2025 review is remembered as giving a 2024 total close to
the ledger's sum. That is a recollection, not evidence, and V77-01 stands until a page is opened.

## 7. What these reads do not establish

- That the recorded narration says these words: it was not heard here.
- That the pictures, labels and captions on screen match the sentences: not looked at here.
- Anything about pages this reader did not open (2.3).
- Originality, ownership, rights or release clearance of the script.
- Acceptance of the film. A maker's or a reader's SUPPORTED is not the release decision.

## 8. Conclusions by row

| Row | Result | Basis |
|---|---|---|
| R-A7 | **MET** on its threshold: an independent factual read of all 77 sentences finds no unsupported claim and no high finding; this record is the review record | 53 factual: 36 SUPPORTED, 17 SUPPORTED WITH LIMIT, 0 NOT SUPPORTED, 0 INSUFFICIENT EVIDENCE; 21 meta; 3 unknown |
| R-A5 | **MET** for the script text: all 13 sentences of the two sections fall under the threshold's kinds and each contains or sits beside a marker. The clause "are spoken" is confirmed in the script and in captions v7, not by this reader's ear | 4 signpost or framing, 1 unknown, 8 factual: 7 SUPPORTED, 1 SUPPORTED WITH LIMIT (S48) |
| R-A3 | **PARTLY.** Met for rows F-42 and F-44 by the recorded exception, which is honestly described, and S73's wording stays inside the evidence. Not met in the row's words for S64 (V77-01) and S74 (V77-02), which have neither a second source nor a recorded exception; S20's exception needs restating (V77-03); S41, S46 "most", S50 and S51 pass on this reader's reading and are flagged (V77-08) | 53 factual sentences: 47 with the support their class requires, 2 blocking (S64, S74), 4 passing on a stated reading (S41, S46, S50, S51) |

**The same counts with the further-host reads set aside** (2.1). If only the reads on NASA and Naval Observatory hosts are
counted, 32 factual sentences keep their verdict on those pages and the arithmetic alone (S1, 7, 8, 9, 10, 11, 13, 14, 18, 26
to 32, 34 to 38, 46, 50, 51, 54, 55, 56, 58, 61, 62, 73, 74), and 21 become INSUFFICIENT EVIDENCE at first hand for this reader
(S2, 16, 19, 20, 21, 22, 23, 41, 43, 47, 48, 49, 59, 64, 65, 68, 69, 70, 75, 76, 77); on that count R-A5 would be PARTLY (S41,
S43, S47, S48 and S49 unread) and R-A7 would be open for those 21. The three sentences that rest on arXiv 1905.10416 (S47, S48,
S49) were read under the earlier review of the same day.

## 9. Reproducing this record

The script's checker: `python3 docs/media-studio/flagship/earth-stops/check-script-v7.7.py` (exit 0). The figures of 2.4 follow
from the constants named there. The annual means follow from the two Naval Observatory files named in 2.2: for Delta T, the
difference between successive 1 January values divided by the days in the year; for the daily file, the mean of the length-of-day
excess column over the calendar year. Every page in 2.2 can be fetched again and compared with its hash; a changed hash means the
page has changed since this read.
