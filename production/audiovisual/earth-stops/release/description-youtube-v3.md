# YouTube description, draft v3

DRAFT v3, not reviewed, not approved; v1 and v2 are kept unchanged. Nothing is published, uploaded or scheduled.
Changes from v2, 22 December 2026, all in the paste block, so that every rights row's attribution is word for word:
added the attribution of rows `derived-cloud-estimate-8192` (replacing the reworded cloud credit) and
`render-earth-views` / `render-vector-diagrams` (one shared line, replacing "Stars are generated; diagrams are drawn.").
Shortened to stay within the limit: the cloud prose now says "from a composite" (the satellite composite wording moved
there from the old credit); "file deltat.data" (the address still names the file); 'Rows "2015 1 1 67.6439" and
"2016 1 1 68.1024":' is now "2015:" (values and arithmetic kept); "milliseconds" is now "ms"; the closing line is now
"No agency listed here reviewed or endorsed it." (the cloud credit itself also says "No NASA endorsement.").

Check: `python3 -B release/check_package_v3.py`. `package-v8-prepared.json` still names v2.

Governing rows of the frozen contract `prove/contract-v3.json`: R-F3 (sources listed from opened rows, illustrative
parts stated), R-E6 (the complete reference of the lecture notes), R-E7 (shot 24's caption, the NASA courtesy line,
no endorsement), R-E5 (no agency as speaker; the description may list source pages with the non-endorsement line),
R-E1 and R-E2 (rights and attribution), R-E3 (the synthetic voice; the platform's label is the owner's decision),
R-F1 (captions) and R-F2 (truthful title and thumbnail), gates C1, C5 and C7.

## A. The text to paste (4993 characters; limit 5,000)

Updated on 22 December 2026 to script v7.7. Chapter lines re-timed to timing v7 (PROPOSED), `chapters-v2.json`; they are a plan's times until a master is measured. No call to action, no promise, no figure about earnings or reach.

<!-- PASTE-BEGIN -->
Not a forecast.

Chapters
0:00 Standing on the equator
0:14 The question, exactly
0:33 Case one: the ground stops
1:56 Case two: a slow fade
2:53 Case three: no spin left
3:49 Case three: how hot and how cold
4:19 Case three: the weather
4:44 Case three: the magnetic field
5:40 Case three: the sea and the Moon
6:32 Case three: the satellites
6:57 Could anything do this?
7:23 The answer
8:02 The real Earth today
8:40 The ending

Synthetic voice; AI-generated music. Earth views are computer renders from NASA satellite maps, except one 2012 satellite composite and one real photograph: "NASA photograph from the ISS, 8 May 2024 — an orbital sunset on today’s rotating Earth." Both show today's Earth, not a stopped one. Clouds: fixed NASA maps, one shot estimated from a composite; no animated weather. Polar sea ice: a 2002 composite on a 2004 map, not a measured extent. Time-lapse speeds, insets and schematics are illustrations, not measurements. Script: AI assistance.

Sources
Equator: NASA Earth Fact Sheet; Wikipedia: Galilean invariance, Coriolis force.
Case one: NASA Science, Basics of Space Flight, Chapter 3: Newton's Principles of Mechanics; Wikipedia: Earth's rotation, Equatorial bulge, Angular momentum.
Case two: Is the Earth round? https://oceanservice.noaa.gov/facts/earth-round.html ; NASA: Earth Facts; Wikipedia: Tidal acceleration, Geoid; The Resonant Tidal Evolution of the Earth-Moon Distance (Farhat, Auclair-Desrotour, Boue, Laskar, 2022), arXiv 2207.00438.
Sky: Wikipedia: Ecliptic, Sidereal time; NASA Moon Fact Sheet.
Heat: Top Moon Questions.
Weather: The Coriolis Effect https://oceanservice.noaa.gov/education/tutorial_currents/04currents1.html ; Surface Ocean Currents https://oceanservice.noaa.gov/education/tutorial_currents/04currents2.html ; What are the trade winds? https://oceanservice.noaa.gov/facts/tradewinds.html
Magnetic field: Renaud Deguen and Marine Lasbleis, "Fluid Dynamics of Earth's core: geodynamo, inner core dynamics, core formation" (lecture notes, 2019), arXiv:1905.10416 ; Wikipedia: Dynamo theory; NASA: Earth's Magnetosphere: Protecting Our Planet from Harmful Space Energy; NASA Researchers Track Slowly Splitting 'Dent' in Earth's Magnetic Field; Venus, Mercury Facts.
Sea and Moon: Gravity, Inertia, and the Two Bulges https://oceanservice.noaa.gov/education/tutorial_tides/tides03_gravity.html ; Types and Causes of Tidal Cycles https://oceanservice.noaa.gov/education/tutorial_tides/tides07_cycles.html ; What are tides? https://oceanservice.noaa.gov/facts/tides.html ; NASA: Kepler's Laws, Gravity Gradients & Tidal Forces, Gravity & Mechanics; Tidal interactions in stellar and planetary systems (Barker, 2025), arXiv 2504.10941.
Satellites: NASA, Basics of Space Flight, Chapter 5: Types of Orbits; Wikipedia: Geostationary orbit.
Energy: Wikipedia: Rotational energy; World energy supply and consumption (citing Energy Institute Statistical Review 2025).
Real Earth: Monthly determinations of Delta T (TT - UT1) since 1973, US Naval Observatory, IERS Rapid Service/Prediction Center, https://maia.usno.navy.mil/ser7/deltat.data, read 22 December 2026. 2015: (68.1024 - 67.6439) x 1000 / 365 = 1.2562 ms, spoken as about 1.3 ms. NASA Explains Why June 30 Will Get Extra Second; NASA: Tides; Measurement of the Earth's rotation: 720 BC to AD 2015 (Proc. R. Soc. A 472: 20160404); On the Relation of the Lunar Recession and the Length-of-the-Day (Maeder & Gueorguiev, 2021), arXiv 2110.09037.
Ending: A dynamical study on the habitability of terrestrial exoplanets I (Brasser, Ida, Kokubo, 2012), arXiv 1210.1640.

Credits
Earth imagery rendered by Earnalism from NASA data. NASA Goddard Space Flight Center Image by Reto Stöckli (land surface, shallow water, clouds). Enhancements by Robert Simmon (ocean color, compositing, 3D globes, animation). Data and technical support: MODIS Land Group; MODIS Science Data Support Team; MODIS Atmosphere Group; MODIS Ocean Group. Additional data: USGS EROS Data Center (topography); USGS Terrestrial Remote Sensing Flagstaff Field Center (Antarctica); Defense Meteorological Satellite Program (city lights).
Cloud imagery derived from NASA GSFC BlueMarble2002; Reto Stöckli and Robert Simmon. Modified cloud-cover estimate by Earnalism. No NASA endorsement.
Night lights: NASA Earth Observatory, "The Earth at night" (Black Marble 2012, Suomi NPP VIIRS data), copy via Wikimedia Commons.
NASA Earth Observatory image, using Suomi NPP VIIRS data provided courtesy of the NOAA National Geophysical Data Center.
Image courtesy of the Earth Science and Remote Sensing Unit, NASA Johnson Space Center. Photograph ISS071-E-67117, 8 May 2024 (eol.jsc.nasa.gov).
Satellite composite, 4 January 2012: NASA/NOAA/GSFC/Suomi NPP/VIIRS/Norman Kuring.
Pictures rendered and drawn by Earnalism from satellite data; stars are generated, diagrams are drawn.
Narration: synthetic voice "Magellan - Deep Documentary Narrator", generated with ElevenLabs.
No agency listed here reviewed or endorsed it.
<!-- PASTE-END -->

## B. Full source list with addresses (does not fit in the description; for the Earnalism page or the first comment, owner's choice)

The text above lists every source row the script's tags cite (56 rows, 39 addresses), by title; the NOAA pages by title
and address only. The same rows with publisher, address and register id, grouped by chapter, as `sources.md` gives
them (the ledger's own words, not completed from memory). A row cited in several chapters is listed in each.

### 0:00 Standing on the equator
- F-01.3: NASA NSSDCA, Earth Fact Sheet. https://nssdc.gsfc.nasa.gov/planetary/factsheet/earthfact.html
- P-02: Wikipedia (citing Galileo, Dialogue Concerning the Two Chief World Systems), Galilean invariance; Coriolis force. https://en.wikipedia.org/wiki/Galilean_invariance ; https://en.wikipedia.org/wiki/Coriolis_force

### 0:14 The question, exactly
- (no source row is cited by this chapter's sentences)

### 0:33 Case one: the ground stops
- P-01: NASA Science, Basics of Space Flight, Chapter 3: Newton's Principles of Mechanics (citing Newton, Principia). https://science.nasa.gov/learn/basics-of-space-flight/chapter3-2/
- F-03: Wikipedia, Earth's rotation. https://en.wikipedia.org/wiki/Earth%27s_rotation
- F-04.3: NASA NSSDCA, Earth Fact Sheet. https://nssdc.gsfc.nasa.gov/planetary/factsheet/earthfact.html
- F-07.2: NASA NSSDCA, Earth Fact Sheet. https://nssdc.gsfc.nasa.gov/planetary/factsheet/earthfact.html
- F-06.2: Wikipedia, Equatorial bulge. https://en.wikipedia.org/wiki/Equatorial_bulge
- P-03: Wikipedia, Angular momentum. https://en.wikipedia.org/wiki/Angular_momentum

### 1:56 Case two: a slow fade
- F-08.3: NASA NSSDCA, Earth Fact Sheet. https://nssdc.gsfc.nasa.gov/planetary/factsheet/earthfact.html
- F-10.2: Wikipedia, Equatorial bulge. https://en.wikipedia.org/wiki/Equatorial_bulge
- F-10.4: Is the Earth round? https://oceanservice.noaa.gov/facts/earth-round.html
- F-10.7: arXiv 2207.00438, The Resonant Tidal Evolution of the Earth-Moon Distance (Farhat, Auclair-Desrotour, Boue, Laskar, 2022), Tables D.1 and D.2. https://arxiv.org/pdf/2207.00438
- F-10.8: Wikipedia, Tidal acceleration; Earth's rotation. https://en.wikipedia.org/wiki/Tidal_acceleration ; https://en.wikipedia.org/wiki/Earth%27s_rotation
- F-10.6: NASA Science, Earth Facts (Structure). https://science.nasa.gov/earth/facts/
- F-10.3: Wikipedia, Equatorial bulge. https://en.wikipedia.org/wiki/Equatorial_bulge
- P-06: Wikipedia (Geoid cites Torge, Geodesy, 5th ed., De Gruyter, 2023, p. 99, per its reference [1]), Geoid; Equatorial bulge. https://en.wikipedia.org/wiki/Geoid ; https://en.wikipedia.org/wiki/Equatorial_bulge

### 2:53 Case three: no spin left
- F-02.2: NASA NSSDCA, Earth Fact Sheet. https://nssdc.gsfc.nasa.gov/planetary/factsheet/earthfact.html
- F-02.3: Wikipedia, Earth's rotation. https://en.wikipedia.org/wiki/Earth%27s_rotation
- F-32: Wikipedia, Ecliptic. https://en.wikipedia.org/wiki/Ecliptic
- F-13.2: NASA NSSDCA, Earth Fact Sheet. https://nssdc.gsfc.nasa.gov/planetary/factsheet/earthfact.html
- F-31: Wikipedia, Sidereal time. https://en.wikipedia.org/wiki/Sidereal_time
- F-15.3: NASA NSSDCA, Moon Fact Sheet. https://nssdc.gsfc.nasa.gov/planetary/factsheet/moonfact.html

### 3:49 Case three: how hot and how cold
- F-15.2: NASA NSSDCA, Moon Fact Sheet. https://nssdc.gsfc.nasa.gov/planetary/factsheet/moonfact.html
- F-15.3: NASA NSSDCA, Moon Fact Sheet. https://nssdc.gsfc.nasa.gov/planetary/factsheet/moonfact.html
- F-39: NASA Science, Top Moon Questions. https://science.nasa.gov/moon/top-moon-questions/
- F-38: NASA NSSDCA, Earth Fact Sheet. https://nssdc.gsfc.nasa.gov/planetary/factsheet/earthfact.html
- F-13.2: NASA NSSDCA, Earth Fact Sheet. https://nssdc.gsfc.nasa.gov/planetary/factsheet/earthfact.html

### 4:19 Case three: the weather
- F-17.4: The Coriolis Effect (Currents tutorial). https://oceanservice.noaa.gov/education/tutorial_currents/04currents1.html
- F-17.5: Surface Ocean Currents (Currents tutorial). https://oceanservice.noaa.gov/education/tutorial_currents/04currents2.html
- F-17.6: What are the trade winds? https://oceanservice.noaa.gov/facts/tradewinds.html
- P-04: Wikipedia, Coriolis force. https://en.wikipedia.org/wiki/Coriolis_force

### 4:44 Case three: the magnetic field
- F-43: NASA, Earth's Magnetosphere: Protecting Our Planet from Harmful Space Energy; NASA Researchers Track Slowly Splitting 'Dent' in Earth's Magnetic Field. https://science.nasa.gov/science-research/earth-science/earths-magnetosphere-protecting-our-planet-from-harmful-space-energy/ ; https://www.nasa.gov/missions/icon/nasa-researchers-track-slowly-splitting-dent-in-earths-magnetic-field/
- F-18.3: Wikipedia, Dynamo theory. https://en.wikipedia.org/wiki/Dynamo_theory
- F-18.4: Wikipedia, Dynamo theory. https://en.wikipedia.org/wiki/Dynamo_theory
- F-34: arXiv 1905.10416, Fluid Dynamics of Earth's core: geodynamo, inner core dynamics, core formation (Deguen & Lasbleis, 2019), section on geostrophy. https://arxiv.org/pdf/1905.10416
- F-19.2: arXiv 1905.10416, Fluid Dynamics of Earth's core: geodynamo, inner core dynamics, core formation (Deguen & Lasbleis, 2019). https://arxiv.org/pdf/1905.10416
- F-19.3: arXiv 1905.10416, Fluid Dynamics of Earth's core (lecture notes). https://arxiv.org/pdf/1905.10416
- F-20.2: NASA, Venus (NASA Science). https://science.nasa.gov/venus/facts/
- F-20.5: NASA Science, Mercury Facts. https://science.nasa.gov/mercury/facts/

### 5:38 Case three: the sea and the Moon
- F-21.2: Gravity, Inertia, and the Two Bulges; The Lunar Day. https://oceanservice.noaa.gov/education/tutorial_tides/tides03_gravity.html
- P-05: What are tides?; Gravity, Inertia, and the Two Bulges; Chapter 3 Gravity Gradients & Tidal Forces (NASA). https://oceanservice.noaa.gov/facts/tides.html ; https://oceanservice.noaa.gov/education/tutorial_tides/tides03_gravity.html ; https://science.nasa.gov/learn/basics-of-space-flight/chapter3-3/
- F-21.4: Types and Causes of Tidal Cycles. https://oceanservice.noaa.gov/education/tutorial_tides/tides07_cycles.html
- F-15.3: NASA NSSDCA, Moon Fact Sheet. https://nssdc.gsfc.nasa.gov/planetary/factsheet/moonfact.html
- F-22.2: Wikipedia, Tidal acceleration. https://en.wikipedia.org/wiki/Tidal_acceleration
- F-22.3: NASA NSSDCA, Moon Fact Sheet. https://nssdc.gsfc.nasa.gov/planetary/factsheet/moonfact.html
- F-22.6: arXiv 2504.10941, Tidal interactions in stellar and planetary systems (Barker, 2025 review). https://arxiv.org/abs/2504.10941
- F-36: arXiv 2504.10941 (same paper as F-22.6), Tidal interactions in stellar and planetary systems (Barker, 2025), section 1.3, Eqs. 13 to 16 and the text after Eq. 16; section 1.5. https://arxiv.org/pdf/2504.10941
- P-03: Wikipedia, Angular momentum. https://en.wikipedia.org/wiki/Angular_momentum

### 6:30 Case three: the satellites
- F-33: NASA Science, Basics of Space Flight, Chapter 5 (Types of Orbits: geosynchronous and geostationary). https://science.nasa.gov/learn/basics-of-space-flight/chapter5-1/
- F-25.2: Wikipedia, Geostationary orbit. https://en.wikipedia.org/wiki/Geostationary_orbit
- F-30.2: NASA Science, Basics of Space Flight, Chapter 3 (Kepler's Laws). https://science.nasa.gov/learn/basics-of-space-flight/chapter3-3/
- F-30: NASA Science, Basics of Space Flight, Chapter 3: Gravity & Mechanics (How Orbits Work). https://science.nasa.gov/learn/basics-of-space-flight/chapter3-4/

### 6:55 Could anything do this?
- F-27: Wikipedia, Rotational energy. https://en.wikipedia.org/wiki/Rotational_energy
- F-28.2: Wikipedia (citing Energy Institute Statistical Review 2025; IEA for 2019), World energy supply and consumption. https://en.wikipedia.org/wiki/World_energy_supply_and_consumption
- P-03: Wikipedia, Angular momentum. https://en.wikipedia.org/wiki/Angular_momentum

### 7:20 The answer
- P-01: NASA Science, Basics of Space Flight, Chapter 3: Newton's Principles of Mechanics (citing Newton, Principia). https://science.nasa.gov/learn/basics-of-space-flight/chapter3-2/
- P-03: Wikipedia, Angular momentum. https://en.wikipedia.org/wiki/Angular_momentum
- F-10.3: Wikipedia, Equatorial bulge. https://en.wikipedia.org/wiki/Equatorial_bulge
- F-10.4: Is the Earth round? https://oceanservice.noaa.gov/facts/earth-round.html
- F-10.6: NASA Science, Earth Facts (Structure). https://science.nasa.gov/earth/facts/
- P-06: Wikipedia (Geoid cites Torge, Geodesy, 5th ed., De Gruyter, 2023, p. 99, per its reference [1]), Geoid; Equatorial bulge. https://en.wikipedia.org/wiki/Geoid ; https://en.wikipedia.org/wiki/Equatorial_bulge
- F-32: Wikipedia, Ecliptic. https://en.wikipedia.org/wiki/Ecliptic
- F-31: Wikipedia, Sidereal time. https://en.wikipedia.org/wiki/Sidereal_time
- F-36: arXiv 2504.10941 (same paper as F-22.6), Tidal interactions in stellar and planetary systems (Barker, 2025), section 1.3, Eqs. 13 to 16 and the text after Eq. 16; section 1.5. https://arxiv.org/pdf/2504.10941

### 8:00 The real Earth today
- F-42, F-44: US Naval Observatory, IERS Rapid Service/Prediction Center, Monthly determinations of Delta T (TT - UT1) since 1973. https://maia.usno.navy.mil/ser7/deltat.data
- F-23: NASA Goddard / JPL, NASA Explains Why June 30 Will Get Extra Second. https://www.nasa.gov/centers-and-facilities/goddard/nasa-explains-why-june-30-will-get-extra-second
- F-22.6: arXiv 2504.10941, Tidal interactions in stellar and planetary systems (Barker, 2025 review). https://arxiv.org/abs/2504.10941
- F-21.5: NASA Science, Tides. https://science.nasa.gov/moon/tides/
- F-35: Royal Society; open-access copy at PubMed Central (PMC5247521), CC BY 4.0, Measurement of the Earth's rotation: 720 BC to AD 2015 (Proc. R. Soc. A 472: 20160404, doi 10.1098/rspa.2016.0404). https://pmc.ncbi.nlm.nih.gov/articles/PMC5247521/
- F-23.8: arXiv 2110.09037, On the Relation of the Lunar Recession and the Length-of-the-Day (Maeder & Gueorguiev, 2021). https://arxiv.org/abs/2110.09037
- F-23.7: Wikipedia, Tidal acceleration. https://en.wikipedia.org/wiki/Tidal_acceleration

### 8:39 The ending
- F-22.7: arXiv 1210.1640, A dynamical study on the habitability of terrestrial exoplanets I: Tidally evolved planet-satellite pairs (Brasser, Ida, Kokubo, 2012). https://arxiv.org/abs/1210.1640
- F-22.2: Wikipedia, Tidal acceleration. https://en.wikipedia.org/wiki/Tidal_acceleration
- F-22.3: NASA NSSDCA, Moon Fact Sheet. https://nssdc.gsfc.nasa.gov/planetary/factsheet/moonfact.html
- F-30.2: NASA Science, Basics of Space Flight, Chapter 3 (Kepler's Laws). https://science.nasa.gov/learn/basics-of-space-flight/chapter3-3/

## C. Decisions made in this draft that the owner or root should look at

1. NOAA pages are cited by title and address and the initials do not appear (fail-closed fallback of `rights/script-clearance-v2.md` section 7); the non-endorsement line names NASA only. A lawyer's answer would let the NOAA publisher name be added.
2. "The script was developed with AI assistance." rests on the owner's own statement of 18 December 2026 (`rights/script-clearance-v3.md` section 3); `rights/disclosure.json` has no such line yet.
3. "The music is AI-generated." rests on `sound/music-rights-draft-v1.json` (a draft, not entered in `rights/assets.json`). No claim of authorship or of ownership is made about the music, and none is made in the description.
4. The description does not say who the narrator voice is beyond the credit line the rights row asks for; the voice's commercial terms are unverified in `rights/assets.json`.
5. The platform's own "altered or synthetic content" label is not decided (`rights/disclosure.json`, `platform_label` null; contract R-E3). The description does not replace it.
