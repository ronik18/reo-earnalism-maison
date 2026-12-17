# Script clearance record v1: "What Would Happen If Earth Stopped Rotating?" (script v7.1)

Written 17 December 2026 at 13:21 UTC by an independent reader who did not write or revise the script. Script
cleared: `docs/media-studio/flagship/earth-stops/script-v7.1.md`, sha256
`4183778abd993f90e5e5848df4e118878f3b899f3b99485be945f42f90a148ee` (computed now). The owner-approved text
`script-v7.md` (sha256 `fb85e7cb6fe8369c2f59d11fdbe0d4dde691eb9cbdb17c781e473b296fd5ae4e`) was read and not edited.
Machine-readable copy: `script-clearance.json` beside this file (schema `eav.script-clearance/1`).

This is not legal advice. It gives no worldwide clearance and no guarantee for any region. It records what was checked,
on which pages, on which date, and what is still open. The owner's instruction (OWNER_AMENDMENTS_20261217.md, A3) is
followed: editorial approval, factual verification, originality, ownership and legal release are five separate
decisions, and nothing below treats the owner's approval as an attestation of facts.

## 1. The five decisions

| decision | status | why, in one line | who can close it |
|---|---|---|---|
| Editorial approval | HOLD | v7 is approved in the owner's words; v7.1 adds the owner's own sentence plus two edits by the principal ("its equator" became "the Moon's equator"; a colon and ", and" became full stops) that the owner has not confirmed, while the 07:21 record says "a changed word needs the owner again" | owner (one line) |
| Factual verification | HOLD | 53 factual sentences: 47 SUPPORTED, 6 PARTLY, 0 UNSUPPORTED, 0 NOT OPENED (section 4) | principal (rewording or sources), then owner for any wording change |
| Originality | HOLD | 4 runs of 8 or more words shared with opened sources; one (S43, 10 words) is unattributed and comes from a CC BY-SA encyclopaedia page; popular treatments could not be opened (section 5) | principal (reword S43) and owner (approve the new words) |
| Ownership | HOLD | text produced by language models operated by the production session under the owner's direction; provider terms assign output rights to the user, but copyright in machine-written text is unsettled and which provider terms apply is not recorded (section 6) | owner, then a lawyer |
| Legal release (IN, US, GB, SG, PH, TH) | HOLD in all six | no violation found; the open items are NASA's guideline on AI products and "according to NASA" wording, unopened local law sources, ownership, and the S43 run (section 7) | lawyer, owner |

## 2. Production and revision history (from git and the title's files)

Who wrote it. Every version was written by a language model operated by the production session; the git author of
every commit is the session's own identity, and the records name no human writer. Versions v0 to v2 were drafted by
worker sessions on a cheaper model that the principal session delegated (EXECUTION_EVENTS.jsonl, 16 Dec 09:53Z and
10:12Z); v3 to v6 and the v7 corrections were written by the principal session after each independent review;
`script-v7-proposed.md` came from a worker's freeze-readiness audit. The reviewers were separate sessions ("independent
model, not the author"; "independent session, no part in writing v6, v7 or the audit"). No other provider appears in
the title's files. The owner set the subject and the required distinction between a sudden stop and a gradual
slowdown (MASTER_MANDATE.md line 205; MANDATE_P0_20261217.md line 181), approved v7, and wrote one sentence of v7.1.

| version | commit, time (UTC) | what changed | review |
|---|---|---|---|
| v0 | be507032, 16 Dec 10:04 | first draft on unopened search excerpts | none |
| v1 | e3f8d0c4, 16 Dec 10:12 | numbers corrected to opened sources; claim classes S/D/P/M introduced | none |
| v2 | 48d4ea2b, 16 Dec 10:23 | no unverified sentence left | review-v2: 4 high, 12 medium, 15 low |
| v3 | 961bad73 / b383cf92, 16 Dec 10:39-10:49 | three cases defined once; slow-fade answer corrected (H2); 30,000-year line corrected (H3) | review-v3: 0 high, 4 medium, 11 low |
| v4 | 29b81f7f, 16 Dec 11:19 | braking figure moved to the observed rate; 22-hour day from a paper | review-v4: 0 high, 2 medium, 13 low |
| v5 | 73a13e01, 16 Dec 11:33 | review-v4 answered | review-v5: 0 high, 0 medium, 8 low |
| v6 | 830696cf, 16 Dec 12:11; 6940ff4a 12:28 | eight low findings applied; one sentence matched to the eclipse paper | freeze-readiness audit (41 of 51 ready) |
| v7-proposed | fe4c0226, 17 Dec 05:06 | ten spoken sentences, two tags (C1 to C11) | review-v7: 0 high, 3 medium, 6 low |
| v7 | 714e9465 05:16; de6bee29 05:43 | C12 to C16, then C17 to C20 after a second read (review-manifest-v2 part 1) | two independent reads |
| v7 approved | 55d4b696, 17 Dec 07:22 | owner, 07:21: "Approve script v7"; only the title line of the file changed | owner |
| v7.1 | c9dea3c3, 17 Dec 11:46 | C21: the owner's sentence "A lunar solar day lasts about twenty-nine and a half Earth days.", two forced edits by the principal | none independent before this record |

## 3. Approval metadata in script v7: inconsistencies and which record is right

1. `script-v7.md` line 1 says "APPROVED by the owner on 17 December 2026"; line 3 still ends "It is not approved by
   the owner." Right: approved. Both decisions.jsonl files (07:21Z, kind owner_decision) quote the owner's answer
   "Approve script v7" to the question "Do you approve script v7 as the narration text, as written or with the Phobos
   clause cut?". Line 3 is a leftover of the draft (commit 55d4b696 changed line 1 only). `script-v7.1.md` already says so.
2. The recorded hash fb85e7cb... is of the file after its title line was rewritten at 07:22, one minute after the
   owner's words; the owner saw the earlier file. Only line 1 differs (checked in the commit), so the spoken text the
   owner approved is the one hashed; the record should say that the hash is of the post-approval file.
3. The owner's words were "Approve script v7"; the record reads them as "as written" (Phobos clause kept). That reading
   fits the question asked, but it is the recorder's reading, not the owner's words.
4. `script-v7.1.md` says the two edits forced by the new sentence "are reported to the owner"; no record shows the
   owner confirming them, and the 07:21 record says "a changed word needs the owner again". Open (editorial HOLD).
5. `production/audiovisual/earth-stops/README.md` still says "The script (v7) is not approved by the owner" and that
   the contract is not frozen; decisions.jsonl shows approval at 07:21 and the freeze at 07:34. The README is stale.
6. v7's header line 4 points to the source section "PASS 8 ADDITIONS (PROPOSED ... not yet reviewed by the principal)";
   decisions.jsonl (05:06Z, 05:15Z) and review-v7 show it was read by the principal and reviewed. The heading is stale,
   as is the register's title "DRAFT, pass 6" (it holds passes 7 to 9).
7. Decision entries of 05:15Z and 05:42Z say "Not approved"; they were right when written and are superseded by
   07:21Z. Not a conflict.

Which record is right: decisions.jsonl (both copies agree word for word) over the file headers. This record does not
edit any of those files; corrections 1, 5 and 6 are for the principal.

## 4. Facts: every factual sentence of v7.1

Numbering: S01 to S77 are the 77 tagged sentences of v7.1 in order (the count the script's own checker uses); the 21
[meta] and 3 [unknown] sentences make no claim and are not listed. Every page below was opened by this reader on
17 December 2026 between 13:14 and 13:17 UTC with curl through the session proxy; quotations are from the fetched text.
Source keys: NE = nssdc.gsfc.nasa.gov/planetary/factsheet/earthfact.html (sha256 1b06e3ec31249d06...); NM = the same
site's moonfact.html; NEF = science.nasa.gov/earth/facts/; NBSF3/NBSF5 = science.nasa.gov/learn/basics-of-space-flight/
chapter3-2, 3-3, 3-4 and chapter5-1; NT = science.nasa.gov/moon/tides/; NQ = science.nasa.gov/moon/top-moon-questions/;
NV, NMe, NP = science.nasa.gov venus/facts, mercury/facts, mars/moons/phobos; NL = www.nasa.gov ... nasa-explains-why-
june-30-will-get-extra-second (2015); NOAA-R = oceanservice.noaa.gov/facts/earth-round.html; NOAA-C =
.../tutorial_currents/04currents1.html; NOAA-T3/T5/T7 = .../tutorial_tides/tides03_gravity, tides05_lunarday,
tides07_cycles; B = arXiv 2504.10941 (Barker 2025, PDF sha256 55719ab8807d0069...); DL = arXiv 1905.10416 (Deguen and
Lasbleis); FA = arXiv 2207.00438 (Farhat et al.); MG = arXiv 2110.09037 abstract (Maeder and Gueorguiev); BR = arXiv
1210.1640 abstract; W-x = en.wikipedia.org pages (secondary).
Arithmetic re-done by this reader from NE and NM constants: equatorial speed 2 pi x 6,378.137 km / 23.9345 h = 465.10
m/s = 1,674.36 km/h; x cos 45 = 1,183.95; / 100 m/s = 4.65; 11.186 / 0.4651 = 24.05; omega^2 R = 0.03392 m/s2 = 0.347
per cent of 9.7805; 6,378.137 - 6,356.752 = 21.385 km; 0.9345 h = 56 min 4.2 s; 365.256 d / (365.256 d / 23.9345 h - 1)
= 86,400.10 s; 360 / 365.256 = 0.9856 degrees a day; 27.3217 / 2 = 13.66 d; 365.256 / 29.53 = 12.37; 95 K = -178.15
C, 390 K = +116.85 C; geostationary radius from GM 398,600.4 and 86,164.09 s = 42,164.2 km, altitude 35,786.0 km;
I = 0.3308 x 5.9722e24 x R^2 = 8.037e37, E = 2.137e29 J; 2.137e29 / 592.22e18 J a year = 3.61e8 years. All agree with
the script's figures and with sources.md A2.

| id | sentence (short) | opened now: supporting words | result |
|---|---|---|---|
| S01 | equator moves east at about 1,674 km/h | NE: "Equatorial radius (km) 6378.137", "Sidereal rotation period (hrs) 23.9345"; arithmetic above | SUPPORTED |
| S02 | calm air and sea move with you | W-Galilean invariance: "unable to tell whether the ship was moving" (principle; textbook physics) | SUPPORTED |
| S07 | Newton's first law; air and sea carry on east | NBSF3 (3-2): "Every body continues in a state of rest, or of uniform motion in a straight line" | SUPPORTED |
| S08 | start out east at up to 1,674 km/h | as S01 and S07 | SUPPORTED |
| S09 | cosine of latitude; 1,184 at 45 degrees; nothing at poles | W-Earth's rotation: "cosine of the latitude"; arithmetic 1,183.95 | SUPPORTED |
| S10 | anything not fastened down starts east at that speed | as S07, S08 | SUPPORTED |
| S11 | more than four times NASA's fastest wind | NE: "Wind speeds: 0 to 100 m/s"; 465.1 / 100 = 4.65 | SUPPORTED |
| S13 | escape speed 24 times ground speed | NE: "Escape velocity (km/s) 11.186"; 24.05 | SUPPORTED |
| S14 | weight at equator up about a third of a percent | NE: "Surface acceleration (eq) 9.780"; omega^2 R = 0.0339 m/s2 = 0.35 per cent; W-Equatorial bulge "9.8144" | SUPPORTED |
| S16 | spin cannot vanish; air, sea, core hand some back | W-Angular momentum: "zero net external torque acts is constant" (conservation; no amount claimed) | SUPPORTED |
| S18 | radii 6,378 and 6,357 km; bulge about 21 km | NE: "6378.137", "Polar radius (km) 6356.752"; 21.385 km | SUPPORTED |
| S19 | bulge due to centrifugal force of rotation | NOAA-R: "bulges at the equator due to the centrifugal force created by the earth's constant rotation" | SUPPORTED |
| S20 | some 600 million years ago, by one estimate, about 22 hours | FA Table D.2 row "Elatina Williams (1997, 2000) 0.620 ... 22.27"; W-Tidal acceleration "21.9" (620 Ma) | SUPPORTED |
| S21 | mantle rock can flow; bulge could have eased with spin | NEF: "hot, viscous mixture of molten rock", "consistency of caramel"; W-Equatorial bulge: "decreasing in step with the decrease in the rate of rotation" ("could" matches) | SUPPORTED |
| S22 | if the fade were slow enough for rock to keep pace, it would round out with the sea | conditional on its own premise; same pages as S21 | SUPPORTED |
| S23 | only a spin-down faster than rock can flow leaves the sea heaped; water then moves poleward | W-Geoid: "including gravitational attraction and Earth's rotation" (principle). Missing: no opened page gives the rock's relaxation time or the poleward movement; "Only" asserts that a slow fade leaves no residual bulge, which the register itself calls a first approximation (elastic shell, fossil bulge) | PARTLY |
| S26 | 23 h 56 min against the stars; Sun needs 24 h | NE: "23.9345", "Length of day (hrs) 24.0000"; W-Earth's rotation "23 hours, 56 minutes, and 4 seconds" | SUPPORTED |
| S27 | with no turning the stars stand still | follows from the stated thought experiment (no turn against the stars) | SUPPORTED |
| S28 | Sun drifts a little under one degree east a day | W-Ecliptic: "the Sun moves a little less than 1° eastward every day"; NE 365.256 d gives 0.9856 | SUPPORTED |
| S29 | almost everywhere the Sun would rise in the west, set in the east, once a year | geometry of S28 (A2.20 checked: eastward drift on a fixed sky crosses the western horizon first); NE "Sidereal orbit period (days) 365.256" | SUPPORTED |
| S30 | drift plus today's spin gives NASA's 24-hour day almost to the second | W-Sidereal time: "1 + number of solar days per orbital period"; 86,400.10 s vs NE 24.0000 h | SUPPORTED |
| S31 | Sun up about half the year almost anywhere | geometry: horizon and ecliptic are two great circles (A2.12 re-read); "about" covers orbital eccentricity | SUPPORTED |
| S32 | Moon round the sky in about 27 days | NM: "Revolution period (days) 27.3217" | SUPPORTED |
| S34 | the Moon has almost no air | NM: "Total mass of atmosphere: ~25,000 kg" | SUPPORTED |
| S35 | a lunar solar day lasts about 29.5 Earth days | NQ: "29.5 days to change from new moon to new moon"; NM "Synodic period (days) 29.53". NASA does not use the words "lunar solar day" (owner's wording); the period is the Moon's day against the Sun | SUPPORTED |
| S36 | NASA gives the equator about -178 to +117 C | NM: "Diurnal temperature range (equator): 95 K to 390 K"; NASA gives K and F, the Celsius figures are a conversion (-178.15, +116.85) | SUPPORTED |
| S37 | Earth has an atmosphere today | NE: "Total mass of atmosphere: 5.1 x 10 18 kg" | SUPPORTED |
| S38 | the day about twelve times the Moon's | 365.256 / 29.53 = 12.37 | SUPPORTED |
| S41 | NOAA's picture, "with the equator heated as today": no rotation, simple back-and-forth circulation | NOAA-C: "If the Earth did not rotate on its axis, the atmosphere would only circulate between the poles and the equator in a simple back-and-forth pattern". Missing: NOAA says the Earth "remained stationary" and names pole and equator pressure; it does not state a heating assumption, so "with the equator heated as today" is the script's reading placed inside NOAA's attribution (review-v7 L6, left for the owner) | PARTLY |
| S43 | today's wind pattern is fundamentally a property of size, rotation rate, heating and depth; change rotation and it changes | W-Atmospheric circulation: "fundamentally, a property of Earth's size, rotation rate, heating and atmospheric depth". Missing: encyclopaedia only; no institutional or peer-reviewed page opened (W-Atmosphere of Earth is the same encyclopaedia) | PARTLY |
| S46 | NASA: rapid rotation and molten nickel-iron core give rise to the field | NEF: "Our planet's rapid rotation and molten nickel-iron core give rise to a magnetic field" | SUPPORTED |
| S47 | rotation helps organise the liquid iron into columns along the axis | W-Dynamo theory: "aligned with the rotation axis", "liquid iron in the outer core"; DL: "geostrophic cylinders" | SUPPORTED |
| S48 | Deguen and Lasbleis: no core motion, field fades by diffusion over about 30,000 years | DL: "smoothed out by diffusion on a timescale of ~30 000 years"; "perdure only during a few tenths of thousand years" | SUPPORTED |
| S49 | a limiting case with no flow, not a forecast | DL (the same passage: "with no velocity field") | SUPPORTED |
| S50 | Venus 243 Earth days, no field of its own | NV: "243 Earth days"; "internally generated magnetic field" (it has none) | SUPPORTED |
| S51 | Mercury 59 Earth days, field weaker than ours | NMe: "completes one rotation every 59 Earth days"; "1% the strength of Earth's" | SUPPORTED |
| S54 | the Moon still raises two bulges | NOAA-T3: "two bulges"; NBSF3 (3-3): "causing two bulges to form" | SUPPORTED |
| S55 | most coasts: high tide about every 12 h 25 min | NOAA-T5: "High tides occur 12 hours and 25 minutes apart"; NOAA-T7: "most areas have two high tides and two low tides each day" | SUPPORTED |
| S56 | stopped Earth: high tide about every 13.7 days | NM 27.3217 / 2 = 13.66 d; the next sentence states the assumptions | SUPPORTED |
| S58 | the Moon brakes our spin and drifts away about 3.8 cm a year | NM: "Recession rate from Earth (cm/yr) 3.8"; B abstract: "gradual expansion of the Moon's orbit ... as the Earth's day lengthens" | SUPPORTED |
| S59 | stopped Earth: tides trail the Moon, drag it inward, spin Earth up, "the way Phobos is nearing Mars" | B: "orbits shrink (a decreases) if Ωo > Ωs ... Ωs consequently increases"; NP: "nearing Mars at a rate of six feet (1.8 meters) every hundred years". Missing: "the way" implies Phobos nears Mars by the same tidal mechanism; NASA's page gives no mechanism and the only opened page that does is W-Tidal acceleration | PARTLY |
| S61 | geostationary satellite 35,786 km hovers over one spot | NBSF5: "hangs seemingly motionless above a point on Earth"; altitude 35,786.0 km from NE constants; W-Geostationary orbit "35,786" | SUPPORTED |
| S62 | Kepler's third law; over a stopped Earth it laps the equator in 23 h 56 min | NBSF3 (3-3): "directly proportional to the cube of the semi-major axis"; NBSF5: "23 hours 56 minutes 4 seconds" | SUPPORTED |
| S64 | spin energy 2.14e29 J equals roughly 360 million years of world energy supply at the 2024 rate | energy: NE constants give 2.137e29 J; W-Rotational energy "2.14×1029 J". Supply: W-World energy supply table "Total energy supply by fuel in 2024 in exajoules (EI, 2025)", six lines summing to 592.22 EJ; 3.61e8 years. Missing: the Energy Institute report itself was not opened (refused by the proxy in the earlier pass); the page gives no 2024 total, the sum is ours | PARTLY |
| S65 | to stop the planet something outside must take the spin | W-Angular momentum (as S16) | SUPPORTED |
| S68 | answer, case one | as S08 and S16 | SUPPORTED |
| S69 | answer, case two: "only a faster collapse would send water toward the poles" | as S22 and S23; the "only" has the gap of S23 | PARTLY |
| S70 | answer, case three: Sun rises in the west almost everywhere, day lasts a year, tides spin Earth back up | as S29 and S59 (direction from B; no Phobos clause here) | SUPPORTED |
| S73 | NASA 2015: day about 2 ms over 86,400 s; not exactly 86,400 since about 1820 | NL: "about 86,400.002 seconds long"; "hasn't been 86,400 seconds long since the year 1820 or so" | SUPPORTED |
| S74 | NASA: slowing on average, each day varies unpredictably | NL: "Although Earth's rotation is slowing down on average, the length of each individual day varies in an unpredictable way." | SUPPORTED |
| S75 | ocean tidal flows the main brake; the Moon the biggest influence on tides | B: "Dissipation of tidal flows in Earth's oceans is primarily responsible"; NT: "the Moon is the biggest influence on Earth's tides" | SUPPORTED |
| S76 | eclipse records: a little under 2 ms a century; a shorter modern record gives less | MG: "the mean rate of 1.78 ms/cy derived by Stephenson et al. (2016)"; "1.09 ms/cy from 1680 to 2020". The primary paper (PMC5247521) gave a browser check and was NOT opened now | SUPPORTED |
| S77 | left alone, braking ends when a day matches a lengthened month | B: "will not occur in this system if Ωo = Ωs ... tidal equilibrium state"; BR: three outcomes incl. "double synchronous"; NM 3.8 cm/yr and Kepler (NBSF3) for "lengthened" | SUPPORTED |

Counts: SUPPORTED 47, PARTLY 6 (S23, S41, S43, S59, S64, S69), UNSUPPORTED 0, NOT OPENED 0. No sentence states as
certain what a source calls modelled, except the exclusivity of "only" in S23 and S69. The checker's exit 0 was not
relied on; it checks tags and digits, not meaning.

## 5. Originality

Method: every spoken sentence of v7.1 was compared, as lower-case word sequences, with the full text of the 47 pages
and PDFs opened for this record (39 science pages and PDFs of section 4, the two Wikipedia pages that answered HTTP
429 at first and opened on a second request, and six terms and policy pages); every run of 8 or more consecutive shared words was listed. Then the attributed sentences were
read side by side for close paraphrase.

| sentence | script | source | words shared | assessment |
|---|---|---|---|---|
| S41 | "without rotation the atmosphere would only circulate between the poles and the equator in a simple back-and-forth pattern" | NOAA-C caption: "If the Earth did not rotate on its axis, the atmosphere would only circulate between the poles and the equator in a simple back-and-forth pattern." | 16 | attributed in the sentence ("NOAA's textbook picture"), a US federal agency page; the tutorial credits a textbook (Ross, 1995) on its body text, not visibly on this caption. Low risk; better spoken as an explicit quotation |
| S43 | "fundamentally a property of Earth's size, rotation rate, heating and the depth of the air" | W-Atmospheric circulation: "fundamentally, a property of Earth's size, rotation rate, heating and atmospheric depth" | 10 | NOT attributed; the page is CC BY-SA 4.0, which requires attribution for reuse. A short factual list, probably not a substantial taking, but it is a copied run and a close paraphrase: reword (owner's approval needed for the new words) |
| S46 | "Earth's rapid rotation and molten nickel-iron core give rise to the field" | NEF: "Our planet's rapid rotation and molten nickel-iron core give rise to a magnetic field" | 9 | attributed ("NASA says"); a NASA page. See section 7 on NASA's guideline about "according to NASA" in AI-assisted products |
| S74 | "each individual day varies in an unpredictable way" | NL: "the length of each individual day varies in an unpredictable way" | 8 | attributed ("NASA adds that"); a NASA page; same note |

Close paraphrase without an 8-word run: S73 tracks NL ("hasn't been 86,400 seconds long since the year 1820 or so")
and S75 tracks NT ("the Moon is the biggest influence on Earth's tides", 7 words shared); both are attributed or are
standard statements of fact. Ruled out as copying: numbers, constants, the names of laws (Newton's first law, Kepler's
third law), standard terms (equatorial bulge, geostationary, tidal braking), and the bus-braking analogy (no opened
page uses it). The three-case structure is the owner's instruction (sudden stop against gradual slowdown) plus the
reviews' decisions, not a source's structure as far as the opened pages show.

Could NOT be compared (proxy refused or blocked, not retried): livescience.com, space.com, iflscience.com,
astronomy.com, howstuffworks.com, gizmodo.com, legacy.geog.ucsb.edu, spaceplace.nasa.gov, youtube.com (no video
transcript of any popular explainer could be opened), and esri.com (HTTP 403; the Esri/Fraczek article is the
best-known treatment of this question). The register's own pass 1 drew on search excerpts of several of these; v7.1
cites none of them, but whether its wording echoes them is not established. The result is evidence about the texts
compared, not a guarantee about all texts.

## 6. Ownership and the provider's terms

Production. Records: the text was generated by language models operated by the production session (principal and
worker sessions of one provider), under the owner's written direction (topic and required distinction, MASTER_MANDATE
line 205), with selection and editing done by the principal session through six independent reviews and a written
change list for every edit. The human contributions on record are: the owner's choice of subject and structure, the
owner's approval of v7 ("Approve script v7"), and the owner's own sentence in v7.1 (S35). No record shows a human
writing or rewriting any other sentence.

Provider terms, opened 17 December 2026, 13:18 UTC:
- Commercial Terms (https://www.anthropic.com/legal/commercial-terms, "Effective Jun 17, 2025", sha256
  333de32e00a088e0...): "Customer ... owns its Outputs", and "Anthropic hereby assigns to Customer its right, title
  and interest (if any) in and to Outputs." Also D.3: factual assertions in Outputs should not be relied upon without
  independent checking (done here).
- Consumer Terms (https://www.anthropic.com/legal/consumer-terms, "Effective Oct 8, 2025", sha256 ccbfe1973e6705f4...):
  "we assign to you all of our right, title, and interest—if any—in Outputs." The only commercial restriction seen is
  on evaluation access ("personal, non-commercial use only").
- Either way the provider claims no right in the outputs and does not forbid commercial use; "if any" means it does not
  promise that a right exists. Which terms govern the account the session ran on is not recorded.

Copyright in machine-generated text, by region (one or two sentences each; this is the state of what could be opened):
- US: the official Copyright Office pages (copyright.gov) were refused by the proxy, NOT OPENED. Secondary
  (W-Artificial intelligence and copyright, opened): the Office said in January 2025 that works "where the expressive
  elements are determined by a machine" remain uncopyrightable. Likely consequence: protection, if any, reaches only
  the human contributions (selection, arrangement, the owner's sentence).
- GB: legislation.gov.uk refused, NOT OPENED. Secondary (same page) quotes CDPA 1988 s9(3): for a computer-generated
  work "the author shall be taken to be the person by whom the arrangements necessary for the creation of the work
  are undertaken"; who that person is here, and whether the text is "computer-generated" in that sense, is unsettled.
- IN: indiacode.nic.in refused, NOT OPENED; the secondary page's India section is about training data, not authorship
  of outputs. Unsettled for this record.
- SG: sso.agc.gov.sg refused, NOT OPENED. Unsettled for this record.
- PH: ipophil.gov.ph refused, NOT OPENED. Unsettled for this record.
- TH: ipthailand.go.th refused, NOT OPENED. Unsettled for this record.

Conclusion: not decided. This record does not say the owner holds copyright in the script. What is needed: the owner
states which account and terms the production session used, and decides whether to state that the script is
Earnalism's commissioned work produced with AI tools (the music route's `owned_original` basis would rest on that
statement, decisions.jsonl 08:31Z); a lawyer advises, for the six regions, what protection the text has and whether
the release depends on it (release does not need exclusive copyright, only that no one else's right is infringed).

## 7. Legal release, script only, region by region

What could restrict release of this script text, and what was found:
- Copied text: four shared runs (section 5); three attributed to US federal agency pages (US government works are
  generally not under US copyright; status abroad not checked), one unattributed CC BY-SA run (S43).
- NASA's name: NASA's media usage page (https://www.nasa.gov/nasa-brand-center/images-and-media/, opened 13:18 UTC,
  sha256 4cdd2acbaf6fb53f...) allows "NASA content used in a factual manner that does not imply endorsement" and asks
  that NASA "be acknowledged as the source", and protects the insignia by law. The same page, section "Super
  Intelligence (SI) Applications", says: "References like 'according to NASA' or similar are prohibited in SI
  products." The script says "NASA lists", "NASA's 24-hour day", "NASA gives", "NASA says", "NASA reported", "NASA
  adds" (S11, S30, S36, S46, S73, S74). The script was written with a language model but every NASA statement was
  re-read on NASA's own pages; whether this film is an "SI product" under that guideline is not settled. Open for a
  lawyer and the owner (smallest fix if needed: name NASA as the publisher of a checked page, e.g. "NASA's Earth fact
  sheet lists", or drop the attributions).
- Endorsement: no sentence implies NASA or NOAA endorsement of the film.
- Defamation and privacy: the living people named are the scientists Deguen and Lasbleis (S48), cited accurately for
  their published notes; no private person is named. No risk found.
- Local content rules for educational science content: not checked against any official source (none could be opened).
- Synthetic-content disclosure: the script is AI-assisted text; disclosure duties attach to the film and its platform
  labels (rights/disclosure.json, not yet written) rather than to the script text; not checked per region here.

| region | status (script only) | reason |
|---|---|---|
| IN | HOLD | no violation found; Indian copyright and AI-content rules not opened; ownership open; NASA attribution question; S43 run |
| US | HOLD | no violation found; NASA's guideline on "according to NASA" in SI products unresolved; Copyright Office pages not opened; S43 run |
| GB | HOLD | no violation found; CDPA s9(3) read only on a secondary page; ownership open; NASA attribution question; S43 run |
| SG | HOLD | no violation found; Singapore law not opened; ownership open; NASA attribution question; S43 run |
| PH | HOLD | no violation found; Philippine law not opened; ownership open; NASA attribution question; S43 run |
| TH | HOLD | no violation found; Thai law not opened; ownership open; NASA attribution question; S43 run |

No region is FAIL: nothing found is a shown violation. No region is PASS: each needs a fact or decision that is missing.

## 8. Open items and who can close them

| # | item | who |
|---|---|---|
| 1 | Confirm the two principal edits in C21 of v7.1 ("its equator" to "the Moon's equator"; colon and ", and" to full stops) | owner |
| 2 | Decide the wording of S43 (reword, or attribute the encyclopaedia), then approve the new words | principal proposes, owner approves |
| 3 | S23 and S69: drop "Only"/"only" or add a source on mantle relaxation; S41: move "with the equator heated as today" outside NOAA's attribution or drop it; S59: drop "the way Phobos is nearing Mars" or open a primary source on Phobos's tidal decay; S64: open the Energy Institute review or name the figure as a secondary tabulation | principal proposes, owner approves wording |
| 4 | State which provider account and terms the production session used | owner |
| 5 | Decide whether to state that the script is Earnalism's AI-assisted commissioned work, for the production record (owned_original) | owner |
| 6 | Copyright status of AI-assisted text in IN, US, GB, SG, PH, TH, and whether release depends on it | lawyer |
| 7 | Whether NASA's "SI products" guideline applies to this film's "NASA says ..." sentences | lawyer, then owner |
| 8 | Region checks of local content and synthetic-content disclosure rules for an educational science film | lawyer (disclosure record: principal) |
| 9 | Fix stale metadata: v7 line 3, title README, register headings (section 3, items 1, 5, 6) | principal |
| 10 | Compare the script with the best-known popular treatments (Esri/Fraczek article, major explainer videos' transcripts) once a reachable copy exists | principal |

## 9. What was not checked

- Popular treatments and video transcripts listed in section 5 (refused hosts).
- The primary eclipse paper (PMC5247521: a browser check page came back, not the article) and the Energy Institute
  report; official law sources for all six regions; copyright.gov.
- Whether Wikipedia text the script echoes was itself copied from elsewhere; the NOAA caption's relation to the Ross
  (1995) textbook it credits.
- The narration audio, pictures, music and any on-screen text: this record covers the script text only.
- The physics of A2.12 and A2.20 was re-read and judged sound; it was not re-derived with independent code beyond the
  arithmetic listed in section 4.
- Scratch copies of the fetched pages and their sha256 list are outside the repository and are not evidence files.
