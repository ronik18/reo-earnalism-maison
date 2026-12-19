# Brief: What If the Sun Became a Black Hole of the Same Mass?

## 1. Status

DRAFT brief (package C2). Not a script. No production accepted. Criteria not frozen. Nothing cleared.
Written 2026-12-16; every page below was fetched on 2026-12-16 in this run (clock time not logged, so rows carry the date
only). Pillar: What If? Backlog rank and calendar target: not read in this pass; the principal sets them (a target is not a
commitment). Sources: pages on science.nasa.gov, nssdc.gsfc.nasa.gov, oceanservice.noaa.gov, arxiv.org and en.wikipedia.org were
opened; see section 13 for what stayed closed. No model is chosen by the benchmark; this brief names none. Written by a research
worker on a cheaper model for the principal's review; the principal's script check is recorded in the README.
Method note: pages were fetched as raw HTML or PDF with `curl` through the session proxy and turned into text, because the
WebFetch tool returns a model summary rather than the page text, and quotations must be exact. The saved page texts (outside
the repository) let a script re-check every quotation. Search-result snippets were read for leads only and are never cited as
sources. Status wording follows the README (`opened`, `lead, not opened`, `conflict`); a row marked `lead` below rests on a
Wikipedia page that was opened but is not enough for a central claim.

## 2. Audience and narrative promise

Audience: adults (18+), general science viewers in IN, US, GB, SG, PH, TH.
Promise (one sentence): the film takes a fashionable fear ("a black hole in place of the Sun") and shows that the black hole
would not pull Earth in, that the Sun cannot actually become one, and that the real change would be darkness and cold, followed
by a close look at what an object only three kilometres across would be like.
The question the viewer keeps watching to resolve: "If the Sun turned into a black hole, why would Earth keep going round it?"
After the film the viewer can explain: (1) that gravity at Earth's distance depends on the Sun's mass, not its size, so the orbit
would not change; (2) why the Sun cannot do this (too little mass; its fate is a white dwarf); (3) that the harm would come from
losing sunlight, and that the film does not know how fast, because no opened source gives the cooling times; (4) why such a
black hole would be nearly invisible, would not glow, and would be dangerous only very close.

## 3. Pillar identity: "What If?" (U8.2, U8.3)

The viewer is placed at 1 au looking at the place where the Sun was: first as a change of one number (size), then as a change of
light, last as a close approach. Each station states the assumption ("if the Sun's mass became a black hole with no other
change") before the consequence, and names the physical impossibility early rather than hiding it. Tone: curious, exact,
calm; where a popular claim is wrong ("Earth would be sucked in", "Earth would freeze at once"), say so plainly and say what
the sources do and do not give.
Must NOT look like: (a) a generic AI slideshow of black holes and planets under a voice reading facts; (b) a swirling
accretion disc drawn around this black hole (it would have none, BH-23); (c) a funnel or drain picture of gravity as suction;
(d) a universal slow zoom on every shot; (e) any frozen-planet footage presented as a measured or timed result.

## 4. Duration and structure (U11.6, U11.7)

Target runtime 10:00 (range 9:00 to 11:00). Reason: 12 beats at about 50 s each hold one idea apiece; most of the film is
scale and geometry, which are cheap on the deterministic lane; longer would need the cooling timescales, which are an open
research item (BH-17). Proposal only; the principal sets it before freeze. Lane mix proposed 75 deterministic / 15 premium /
10 open-weight; not measured, not frozen. Labels: E established (measured or standard physics), Mo modelled (a named
simplification), U uncertain or debated.

| # | Film time | On screen, and its purpose | Lane, and why | Label | Must be accurate | Facts |
|---|---|---|---|---|---|---|
| 01 | 0:00-0:45 | The Sun, then the same mass in a dark sphere; the question. Purpose: state the assumption "same mass, nothing else changes". | deterministic | E | say plainly that the Sun cannot do this (beat 04) | BH-04, BH-05 |
| 02 | 0:45-1:40 | The Sun's disc against its Schwarzschild radius: about 2.95 km, a dot beside a 695,700 km radius. Purpose: how small. | deterministic | E, size from D | D-01 with its inputs; not "3 km" as if exact | BH-01, BH-03, BH-06, D-01 |
| 03 | 1:40-2:50 | Earth's orbit carried on, the Sun's pull drawn as the same arrow before and after. Purpose: gravity depends on mass, not size. | deterministic | E, P | shell theorem and Birkhoff theorem named as the reason; "no suction" | BH-07, BH-08, BH-09, BH-10, D-02 |
| 04 | 2:50-3:50 | Why this cannot happen: the Sun's mass against what a collapse needs; its end as a white dwarf. Purpose: remove the premise honestly. | deterministic | E/U | white dwarf timing conflicts between two NASA pages (BH-12); limit values with their source | BH-11, BH-12, BH-13, BH-14, BH-15 |
| 05 | 3:50-4:30 | A light pulse leaving the Sun's old position; a clock to 8 min 19 s. Purpose: the last light arrives later. | deterministic | E, D | D-03; the gravity side is not claimed to change at that moment | BH-02, BH-03, D-03 |
| 06 | 4:30-5:30 | Moon and planets fade, then Earth's night side everywhere. Purpose: they shine by sunlight. | deterministic | E/U | Moon lit by the Sun is opened; planets and photosynthesis are leads | BH-16, BH-17 |
| 07 | 5:30-6:30 | The cooling. Purpose: what loss of heat means. | deterministic | U | NO timescale spoken until a source is opened (BH-18); this beat may be cut or rewritten | BH-18, BH-19 |
| 08 | 6:30-7:10 | Tides: the Sun's tide stays, the Moon's stays. Purpose: one thing that does not change. | deterministic | E, Mo | the Sun's tide-raising force depends on mass and distance (NOAA); size is a force ratio, not a height | BH-20 |
| 09 | 7:10-8:10 | Looking at the Sun's place from Earth: a dot about 8 milliarcseconds wide; stars behind it bent. Purpose: what you would see. | deterministic + premium for a star field | E/Mo | D-04 with input; no accretion disc; lensing seen only in a model | BH-21, BH-22, BH-23, D-04 |
| 10 | 8:10-9:00 | The hole is colder than space: Hawking temperature against the 2.7 K sky. Purpose: it would absorb more than it emits. | deterministic | E/Mo | D-05, D-06; "net absorber" only with BH-24 | BH-24, BH-25, BH-26, D-05, D-06 |
| 11 | 9:00-9:40 | A ship near a stellar-mass hole: tidal stretching at 10 km, 100 km, 1000 km. Purpose: where it is dangerous. | deterministic | E, size from D | D-07 states distance and a 2 m span; "spaghettification" is NASA's word | BH-27, BH-28, D-07, D-08 |
| 12 | 9:40-10:00 | Evaporation time of the order of 10^67 years against the age of the Universe. Purpose: scale; close. | deterministic | Mo/U | the formula has a conflict of prefactor (BH-29); say "of the order" | BH-29, BH-30, D-09 |

Shorts and the carousel are built from beats 02, 03, 05 and 09 (section 9). No effect without a purpose (U11.7).

## 5. Camera, lighting, animation by lane

| Lane | Used for | Approach |
|---|---|---|
| deterministic 3D/diagram | scale comparisons, orbit and force arrows, light pulse and clock, lens bending of a star field, tidal stretch diagram, any number | Fixed or slow-orbit camera; flat, even light; labels in the brand type; every number from a fact row; render parameters logged |
| premium generative | a star field and the darkened Earth night side (beats 06, 09) | Low, wide cameras; hard directional light; no legible text; no number on a generative shot; labelled "reconstruction"; no real place implied |
| open-weight generative | dust, starlight and cloud textures | Macro or locked-off, short loops, no narrative action |

Deterministic by rule: anything with geometry, scale, a figure or a map. Generative only where nothing measurable can go wrong.
A black hole drawn as a glowing ring is a different object (supermassive, with a disc) and must not be reused here.

## 6. Audio direction (U15.5)

- Voice: one synthetic narrator in English, calm, plain; pace not measured (flagship planned 150 words a minute, a plan only).
  Voice choice not made; owner picks.
- Pronunciation to check, no source opened: Schwarzschild, Chandrasekhar, Tolman-Oppenheimer-Volkoff, Birkhoff, spaghettification,
  milliarcsecond.
- Emotion curve: a worry (hook), relief (beat 03), a small shock (04, "it cannot happen"), unease (06), calm precision (08),
  wonder (09, 10), tension (11), scale and quiet (12).
- Music: low sustained strings and a slow pulse, no percussion at beat 05; cue chosen later; rights per asset in section 8.
- Foley and ambience: none for space; a faint silence bed. No sound implied for the Sun or a black hole.
- Silence: about 3 s at beat 05 while the light clock runs to 8 min 19 s; about 2 s before the reveal at beat 09.
- Sync points: the clock to the spoken "eight minutes"; arrow lengths to "the same pull".

## 7. Fact table

Classes (flagship contract): S sourced, D derived, P principle, M named model, X unsupported. Time = fetched 2026-12-16 (clock
time not logged). "single" means one source only, so gate A3 (two independent sources) is not yet met. Licence: NASA, NOAA and
arXiv pages carried no licence text that was read for reuse: "licence not read". Quotations were copied from the saved page text;
curly apostrophes are the page's own. A paraphrase carries no quotation marks.

| id | Statement as the film would use it | Cls | Source (title, host, URL) | Status | What the page says | Read |
|---|---|---|---|---|---|---|
| BH-01 | The Sun's mass is 1,988,400 x 10^24 kg; GM is 132,712 x 10^6 km^3/s^2; volumetric mean radius 695,700 km; luminosity 382.8 x 10^24 J/s | S | NASA NSSDC, Sun Fact Sheet, nssdc.gsfc.nasa.gov, https://nssdc.gsfc.nasa.gov/planetary/factsheet/sunfact.html | opened | Rows "Mass (1024 kg)", "GM (x 106 km3/s2)", "Volumetric mean radius (km)" and "Luminosity (1024 J/s)" carry those values. single | 2026-12-16 |
| BH-02 | Earth's mean distance from the Sun is 149.598 x 10^6 km (1 au) | S | NASA NSSDC, Earth Fact Sheet, https://nssdc.gsfc.nasa.gov/planetary/factsheet/earthfact.html | opened | "Semimajor axis (106 km) 149.598"; perihelion 147.095 and aphelion 152.100 (x 10^6 km). NASA's Sun page says the Sun is "about 93 million miles (150 million kilometers) from Earth" (https://science.nasa.gov/sun/facts/) | 2026-12-16 |
| BH-03 | Speed of light c = 299,792,458 m/s (exact); Newtonian constant G = 6.67430(15) x 10^-11 m^3 kg^-1 s^-2; Planck constant h = 6.62607015 x 10^-34 J s (exact); Boltzmann constant k = 1.380649 x 10^-23 J/K (exact) | S | CODATA Recommended Values of the Fundamental Physical Constants: 2022 (Mohr, Newell, Taylor, Tiesinga), arxiv.org, https://arxiv.org/abs/2409.03787 and https://arxiv.org/pdf/2409.03787 | opened | The abstract says it reports "the 2022 self-consistent values of constants and conversion factors of physics and chemistry recommended by the Committee on Data of the International Science Council (CODATA)". The values are in the paper's tables: "speed of light in vacuum" and "Newtonian constant of gravitation" rows. The IAU 2015 B3 abstract (https://arxiv.org/abs/1510.07674) gives a "nominal solar mass parameter" but its value is not on that page. Licence not read | 2026-12-16 |
| BH-04 | The premise is a thought experiment: the Sun's mass is far too small for it to collapse to a black hole | S | NASA Science, Types of Black Holes (BH-11); NASA Sun Facts (BH-12) | opened | Rests on BH-11 (collapse needs a star of many solar masses) and BH-12 (the Sun's expected end is a white dwarf). The hypothetical itself is not sourced | 2026-12-16 |
| BH-05 | A black hole of one solar mass has a Schwarzschild radius of about 3 km | S | Schwarzschild radius, en.wikipedia.org, https://en.wikipedia.org/wiki/Schwarzschild_radius | lead | "The Sun has a Schwarzschild radius of about 3.0 km (1.9 mi)". Wikipedia only for the number; the page also gives the formula in terms of G, M and c. Backed by the arithmetic in D-01 (2.953 km) from opened constants. NASA's black-hole pages opened do not print the radius | 2026-12-16 |
| BH-06 | The event horizon is a boundary, not a surface; nothing, not even light, escapes from beneath it | S | NASA Science, Black Holes, https://science.nasa.gov/universe/black-holes/ | opened | "It’s a boundary that contains all the matter that makes up the black hole." Also: gravity just beneath the horizon "is strong enough that nothing – not even light – can escape" | 2026-12-16 |
| BH-07 | If the Sun were replaced by a black hole of the same mass, the planets would stay in their orbits and the Solar System would get colder | S | NASA Science, Black Holes, https://science.nasa.gov/universe/black-holes/ | opened | "the solar system would get a lot colder, but the planets would stay in their orbits". single (BH-08 and BH-09 give the physics) | 2026-12-16 |
| BH-08 | Black holes do not suck matter in; from far away they pull like any object of the same mass | S | NASA Science, Black Holes, https://science.nasa.gov/universe/black-holes/ | opened | "Black holes don’t suck in other matter." and "From far enough away, their gravitational effects are just like those of other objects of the same mass." | 2026-12-16 |
| BH-09 | Newton's shell theorem: outside a spherically symmetric body the pull is that of the whole mass at its centre | P | Shell theorem, en.wikipedia.org, https://en.wikipedia.org/wiki/Shell_theorem | lead | "A spherically symmetric body affects external objects gravitationally as though all of its mass were concentrated at a point at its center." Wikipedia only; a standard result to be backed by a textbook or university page (hosts tried were refused, section 13) | 2026-12-16 |
| BH-10 | Birkhoff's theorem: outside any spherical, non-rotating body the geometry is the Schwarzschild one, so the Sun's collapse would not change the field outside | P | Birkhoff's theorem (relativity), en.wikipedia.org, https://en.wikipedia.org/wiki/Birkhoff%27s_theorem_(relativity) | lead | "the exterior solution (i.e. the spacetime outside of a spherical, nonrotating, gravitating body) must be given by the Schwarzschild metric". Also on the page: a pulsating spherical star's outside field is unchanged and "cannot emit gravitational waves". Wikipedia only. The Sun is not exactly spherical or non-rotating; the film should say "very nearly" or leave it out | 2026-12-16 |
| BH-11 | A star becomes a black hole when it is much more massive than the Sun | S | NASA Science, Types of Black Holes, https://science.nasa.gov/universe/black-holes/types/ | opened | "When a star with more than eight times the Sun’s mass runs out of fuel" its core collapses and it explodes as a supernova; a star of "around 20 times the Sun’s mass or more" leaves a stellar-mass black hole. The page says a near-threshold star leaves a neutron star | 2026-12-16 |
| BH-12 | The Sun will end as a white dwarf, but NASA gives two different times | S | NASA Science, Sun Facts, https://science.nasa.gov/sun/facts/ ; NASA Science, Types of Stars, https://science.nasa.gov/universe/stars/types/ | conflict | Sun Facts: the Sun "will last another 5 billion years or so before it becomes a white dwarf". Types of Stars: "In about 10 billion years, after its time as a red giant, the Sun will become a white dwarf." Both NASA, so not independent; the two can describe different events (end of hydrogen burning against the white dwarf at the end of the red-giant stage), but neither page says so. No side is picked | 2026-12-16 |
| BH-13 | A white dwarf is about Earth-size, far denser than the Sun, and slowly cools | S | NASA Science, Types of Stars, https://science.nasa.gov/universe/stars/types/ | opened | "A white dwarf is usually Earth-size but hundreds of thousands of times more massive." Also: it "gradually cools over billions of years" | 2026-12-16 |
| BH-14 | Chandrasekhar limit: a white dwarf above about 1.4 solar masses collapses; the neutron-star limit is not settled | S | Piekarewicz, Nuclear Astrophysics in the New Era of Multimessenger Astronomy, arXiv 1805.04780 (https://arxiv.org/pdf/1805.04780); Wei and Yu, Inverse Chameleon Mechanism and Mass Limits for Compact Stars, arXiv 2103.12696 (https://arxiv.org/abs/2103.12696) | opened | arXiv 2103.12696 abstract: "the maximum mass for non-rotating white dwarfs is given by the famous Chandrasekhar limit about $1.4 M_\odot$" and "the mass limit for neutron stars is not so clear to date". The 1805.04780 text: "a white-dwarf star with a mass in excess of about 1.4 solar masses" collapses. The Wikipedia pages for the Chandrasekhar and Tolman-Oppenheimer-Volkoff limits were opened but are not used for the figure | 2026-12-16 |
| BH-15 | Tolman-Oppenheimer-Volkoff limit: the 1939 calculation gave 0.7 solar masses; a widely accepted modern figure is about 2.1 | S | arXiv 1805.04780 (https://arxiv.org/pdf/1805.04780) and arXiv 2103.12696 (https://arxiv.org/abs/2103.12696) | opened | 1805.04780: Oppenheimer and Volkoff "concluded that a neutron star supported exclusively by the pressure from its degenerate neutrons will collapse once its mass exceeds 0.7 solar masses". 2103.12696: "one of the widely accepted values is about $2.1 M_\odot\,$". A historic calculation against a modern value, not two measurements; the film should not give one number as the limit | 2026-12-16 |
| BH-16 | The Moon is lit by the Sun and has phases because of how much of its lit half we see | S | NASA Science, Moon Facts, https://science.nasa.gov/moon/facts/ | opened | "As the Moon orbits Earth, different parts are in sunlight or darkness at different times." The same page has the full-moon hemisphere "fully illuminated by the Sun". The page does not say the Moon would go dark without the Sun; that is a deduction. Planets lit by the Sun: no page opened | 2026-12-16 |
| BH-17 | Photosynthesis stops without sunlight | X | none opened | lead | A search snippet pointed to a UCAR page (scied.ucar.edu, section 13); the host refused. No NASA, NOAA or university page on photosynthesis was opened. Not spoken until a source is opened | n/a |
| BH-18 | How fast Earth's surface and oceans would cool with no sunlight (days, years, thousands of years) | X | none opened | lead | OPEN RESEARCH ITEM. No fetched page gives a cooling time for the surface or the oceans, so none is stated here and none is estimated here. Search-result snippets mentioned figures from a Caltech page, a NASA "Ask the Space Scientist" page, and popular articles; none of those pages could be opened (section 13), their snippets are not sources, and the figures they allegedly give are not recorded. Beat 07 waits on this | n/a |
| BH-19 | Myth: "Earth would freeze instantly" | X | none opened | lead | No opened page says how fast Earth would cool, so this row records the claim as unsupported either way: not spoken as true, and not spoken as false until BH-18 is settled. The only opened statement on cooling is NASA's "the solar system would get a lot colder" (BH-07) | n/a |
| BH-20 | The Sun's tides on Earth stay the same | S | NOAA NOS, What Causes Tides?, https://oceanservice.noaa.gov/education/tutorial_tides/tides02_cause.html | opened | "Tidal generating forces vary inversely as the cube of the distance from the tide generating object." and "the sun’s tide-generating force is about half that of the moon". The page treats mass and distance only. The claim "unchanged" is a deduction from BH-08 and BH-09: the same mass at the same distance. Moon-Sun-Earth ratios in `how-the-tides-work.md` D-02 (0.459) | 2026-12-16 |
| BH-21 | Light bending near a black hole (gravitational lensing) can reveal isolated black holes | S | NASA Science, Black Holes, https://science.nasa.gov/universe/black-holes/ | opened | "This effect, called gravitational lensing, can be used to find isolated black holes that are otherwise invisible." | 2026-12-16 |
| BH-22 | An isolated stellar-mass black hole (7.1 solar masses, 1.58 kpc away) was detected by the shift of a background star's apparent position | S | Sahu et al., An Isolated Stellar-Mass Black Hole Detected Through Astrometric Microlensing, arxiv.org, https://arxiv.org/abs/2201.13296 | opened | "reveals a clear relativistic astrometric deflection of the background star's apparent position"; "We show that the lens emits no detectable light". Abstract only; the mass is 7.1 +/- 1.3 solar masses, so it is not a one-solar-mass case. Licence not read | 2026-12-16 |
| BH-23 | A black hole with nothing around it has no accretion disc; its shadow is "roughly twice" its size | S | NASA Science, Anatomy of a Black Hole, https://science.nasa.gov/universe/black-holes/anatomy/ | opened | "Isolated black holes that have consumed the matter surrounding them do not possess an accretion disk and can be very difficult to find and study." and a shadow "which is roughly twice as big as the black hole’s actual surface". How much matter lies near the Sun's place (planets, solar wind, dust): no page opened. The shadow factor is NASA's loose wording; a standard figure from memory is not opened (see section 7 list, item 6) | 2026-12-16 |
| BH-24 | A solar-mass black hole is far colder than the cosmic microwave background, so it takes in more than it gives out | S | Emparan et al., Black holes in the classical and quantum world, arxiv.org, https://arxiv.org/pdf/2306.11139 (abstract https://arxiv.org/abs/2306.11139) | opened | "Thus the accretion of CMB photons alone is a stronger effect for these black holes than Hawking evaporation." (the sentence before says the hole is "much colder than the temperature (∼ 3 K) of the CMB") The paper gives T_H = 6 x 10^-8 K times (solar mass / M), "so for a solar-mass black hole" about 10^-7 K. Wikipedia (Hawking radiation, opened) says the same; it says "they are colder than outer space". Hawking's own 1974 paper (Nature) was refused (section 13) | 2026-12-16 |
| BH-25 | The CMB temperature is 2.72548 K | S | Fixsen, The Temperature of the Cosmic Microwave Background, arxiv.org, https://arxiv.org/abs/0911.1955 | opened | "cosmic microwave background temperature of 2.72548 +/- 0.00057 K" | 2026-12-16 |
| BH-26 | NASA's wording that black holes "neither emit nor reflect" light, against Hawking radiation | S | NASA Science, Anatomy of a Black Hole, https://science.nasa.gov/universe/black-holes/anatomy/ ; Emparan et al. (BH-24) | conflict | NASA: "Because light can’t escape, black holes themselves neither emit nor reflect it". Emparan et al.: a black hole radiates at the Hawking temperature, though far below the CMB for a stellar mass. The two address different things (classical against quantum); no side is picked. Say "it emits almost nothing, and it takes in more than it emits" | 2026-12-16 |
| BH-27 | Stellar-mass black holes have severe tidal effects near them; "spaghettification" | S | NASA Science, Black Holes, https://science.nasa.gov/universe/black-holes/ | opened | "It’s squeezed horizontally and stretched vertically, resembling a noodle." No number on the page | 2026-12-16 |
| BH-28 | The biggest black holes are far less dense than stellar ones, so a far fall into one is gentler | S | Schwarzschild radius, en.wikipedia.org, https://en.wikipedia.org/wiki/Schwarzschild_radius | lead | "Unlike stellar mass black holes, the biggest black holes have extremely low densities." Wikipedia only; it speaks of density, and the link to tides is a deduction. No opened page states the tide comparison for an infalling body | 2026-12-16 |
| BH-29 | Evaporation time of a solar-mass black hole is of order 10^67 years | S | Hawking radiation, en.wikipedia.org, https://en.wikipedia.org/wiki/Hawking_radiation ; Pinochet, "Black holes ain't so black", arXiv 1904.02010 (https://arxiv.org/pdf/1904.02010) | conflict | Wikipedia: "A black hole of one solar mass" takes "more than 1067 years to evaporate" (page prints 10^67); its formula gives 2.14 x 10^67 years per (M / solar mass)^3. Pinochet's rough eq. 14 is t_ev about 10^-20 s (M / kg)^3 ("for massive holes, tev is extraordinarily large"), which for one solar mass is 2.5 x 10^63 years (D-09). The rough relation and the full one differ by a factor of about 10^4; Emparan et al. only give t_evap proportional to M^3. Say "of the order of 10^67 years" only after a primary source is opened | 2026-12-16 |
| BH-30 | Hawking's original paper and an official statement of the temperature formula | S | Nature 248, 30 (1974), https://www.nature.com/articles/248030a0 | lead, not opened | Host refused (HTTP 403 from the session proxy). Not usable until opened | n/a |
| BH-P1 | Tidal acceleration across a small span L at distance r from mass M is about 2 G M L / r^3 (first order) | P | Tidal force, en.wikipedia.org (opened in the tides brief, row TH-P1); not re-opened here | lead | Standard physics result. Used in D-07 and in D-08; first order is poor when L is not small against r, and the result is Newtonian, so near the horizon it is only a guide. Needs a textbook or NASA source | n/a |
| BH-M1 | A Newtonian estimate of tidal acceleration near a stellar-mass hole | M | arithmetic from BH-01, BH-03, BH-P1 | opened | A model: the exact relativistic tide near the horizon differs; the film states it as "about" and as a model | 2026-12-16 |
| D-01 | Schwarzschild radius, one solar mass: R_s = 2GM/c^2 = 2.953 km | D | arithmetic from BH-01, BH-03 | opened | 2 x (GM from BH-01) / c^2; with G x M the same to 5 digits (2.9532 km). R_s in km, diameter 5.906 km. The Sun's radius is 695,700 km, so the Sun's radius is 2.356 x 10^5 times R_s | 2026-12-16 |
| D-02 | Gravitational acceleration at 1 au from one solar mass: GM/r^2 = 5.930 x 10^-3 m/s^2, the same before and after | D | arithmetic from BH-01, BH-02 | opened | (132,712 x 10^6 km^3/s^2) / (149.598 x 10^6 km)^2. Equal for the Sun or the black hole (BH-08, BH-09, BH-10) | 2026-12-16 |
| D-03 | Light travel time for 1 au: 499.0 s = 8.317 minutes (8 min 19 s) | D | arithmetic from BH-02, BH-03 | opened | 149.598 x 10^6 km / 299,792.458 km/s. At perihelion 147.095 x 10^6 km it is 490.7 s; at aphelion 152.100 x 10^6 km it is 507.4 s | 2026-12-16 |
| D-04 | Angular diameter of the horizon seen from 1 au: 8.144 milliarcseconds (0.008144 arcsec); for comparison the Sun's disc now: 31.97 arcminutes | D | arithmetic from D-01, BH-01, BH-02 | opened | 2 R_s / 1 au = 3.948 x 10^-8 rad; the Sun: 2 x 695,700 km / 149.598 x 10^6 km = 0.5329 degrees. NASA's "roughly twice" shadow (BH-23) would make the dark disc about 16 milliarcseconds if taken literally; not used | 2026-12-16 |
| D-05 | Hawking temperature, one solar mass: T_H = hbar c^3 / (8 pi k G M) = 6.170 x 10^-8 K; the CMB (2.72548 K) is 4.417 x 10^7 times warmer | D | arithmetic from BH-01, BH-03, BH-25 | opened | hbar = h / 2 pi. Agrees with Emparan et al. "6 x 10^-8 K" (BH-24) | 2026-12-16 |
| D-06 | Emission against absorption power, horizon-area approximation: (T_CMB / T_H)^4 = 3.807 x 10^30 | D | arithmetic from D-05, BH-25 | opened | Stefan-Boltzmann scaling (power proportional to T^4), same area, greybody factors ignored. A model (M), an order of magnitude only; no opened page gives the ratio. Say "far more absorbed than emitted" | 2026-12-16 |
| D-07 | Tidal acceleration difference across 2 m at a stated distance from a one-solar-mass hole: 5.308 x 10^8 m/s^2 at 10 km (3.386 R_s); 5.308 x 10^5 m/s^2 at 100 km; 530.8 m/s^2 at 1000 km | D | arithmetic from BH-01, BH-P1 | opened | 2 G M L / r^3 with L = 2 m; GM from BH-01. At 1 au, for the Sun or the hole, the same span gives 1.586 x 10^-13 m/s^2. Newtonian, first order (BH-M1) | 2026-12-16 |
| D-08 | Mean density inside the horizon, one solar mass: M / (4/3 pi R_s^3) = 1.843 x 10^19 kg/m^3 | D | arithmetic from BH-01, D-01 | opened | A formal number (the mass is not spread uniformly). Wikipedia (BH-28) says the biggest holes have "extremely low densities" | 2026-12-16 |
| D-09 | Evaporation time, one solar mass: t = 5120 pi G^2 M^3 / (hbar c^4) = 6.613 x 10^74 s = 2.095 x 10^67 years | D | arithmetic from BH-01, BH-03; formula from Wikipedia (BH-29) | opened | Year = 365.25 days. The formula is the "5120" form printed on the Wikipedia page, not a primary source. Pinochet's rough eq. 14 gives 7.862 x 10^70 s = 2.491 x 10^63 years | 2026-12-16 |

Counts (41 rows): `opened` 29, `lead` 8 (BH-05, BH-09, BH-10, BH-17, BH-18, BH-19, BH-28, BH-P1; BH-05, BH-09, BH-10, BH-28 and BH-P1 rest on a
Wikipedia page that was opened, the others on no opened page), `lead, not opened` 1 (BH-30), `conflict` 3 (BH-12, BH-26, BH-29).
By class: S 25, D 9, P 3, M 1, X 3 (BH-17, BH-18, BH-19). Rows resting on Wikipedia alone: BH-05, BH-09, BH-10, BH-28, BH-P1;
BH-29 uses Wikipedia plus Pinochet. Status `lead` in this brief means "central claim, Wikipedia only or no page"; the README's
`lead, not opened` is used where a host refused.

Class D rerun (Python 3, standard library only): the script is below and was run on 2026-12-16. Inputs and sources: GM 132,712 x 10^6
km^3/s^2, Sun mass 1,988,400 x 10^24 kg and radius 695,700 km (sunfact), Earth semimajor axis 149.598 x 10^6 km (earthfact), c
exact, G 6.67430e-11, h 6.62607015e-34, k 1.380649e-23 (CODATA 2022 tables), T_CMB 2.72548 K (Fixsen).

```python
from math import pi
G=6.67430e-11; c=299792458.0; h=6.62607015e-34; hbar=h/(2*pi); k=1.380649e-23
GM=132712e6*1e9; M=1988400e24; au=149.598e6*1e3; R_sun=695.7e6; Tcmb=2.72548
Rs=2*GM/c**2                                    # D-01 2953 m
print(Rs, R_sun/Rs)
print(GM/au**2)                                  # D-02 5.930e-3 m/s^2
print(au/c, au/c/60)                             # D-03 499.0 s, 8.317 min
print(2*Rs/au*206264.806e3, 2*R_sun/au*180/pi*60) # D-04 8.144 mas, 31.97 arcmin
TH=hbar*c**3/(8*pi*k*G*M); print(TH, Tcmb/TH, (Tcmb/TH)**4)   # D-05, D-06
for r in (10e3,100e3,1000e3,au): print(r, 2*GM*2/r**3)         # D-07
print(M/(4/3*pi*Rs**3))                          # D-08 1.843e19 kg/m^3
yr=365.25*86400; t=5120*pi*G**2*M**3/(hbar*c**4); print(t, t/yr, 1e-20*M**3/yr)  # D-09
```

### Debated or uncertain (never stated as settled)

1. How fast the surface and the oceans would cool (BH-18, BH-19): no opened source. The commonly repeated figures were not
   verified; popular accounts disagree with each other in the search results seen (snippets, not opened pages).
2. When the Sun becomes a white dwarf: about 5 billion years or about 10 billion years (BH-12); both NASA.
3. The neutron-star mass limit: the 1939 value 0.7, a modern "about 2.1", and "not so clear to date" (BH-14, BH-15).
4. Whether the black hole "emits": NASA says none, Hawking says a very little (BH-26); wording "almost nothing" only.
5. The evaporation figure: a factor of about 10^4 between the rough and the full formula (BH-29).
6. The shadow size against the horizon: NASA's "roughly twice" (BH-23) differs from a figure I recall for a non-rotating hole
   (about 1.3 times the horizon diameter); the recalled figure is `lead, not opened` and not used.
7. Shell theorem and Birkhoff theorem rest on Wikipedia only (BH-09, BH-10).
8. Whether the film should say the black hole's mass is "exactly" one solar mass: the Sun's mass is from NASA's table; the nominal
   solar mass parameter is IAU 2015 B3, whose value was not on the page opened (BH-03).

## 8. Visual evidence and rights

Nothing here is cleared. Pages being public does not make figures free to reuse.

| Item | What was read | Licence status |
|---|---|---|
| NASA pages (science.nasa.gov, nssdc.gsfc.nasa.gov) | links to NASA Brand and Usage Guidelines and Privacy Policy | licence not read; NASA material is not automatically cleared for worldwide publication |
| NOAA tutorial page | footer of the United States government; links to disclaimer pages | licence not read; US-government origin does not clear worldwide publication |
| arXiv abstract pages and PDFs | each page carries a "view license" link where shown | licence not read; the papers' own licences differ |
| Wikipedia text and figures | page text in this run did not show the licence line | licence not read; Wikipedia text is commonly CC BY-SA but that was not confirmed here; per-file image licences not read |
| Agency images (NASA black-hole artwork, the Hubble lensing image, the Event Horizon Telescope images) | not opened | licence not read; none planned |
| Own renders (scale diagrams, force arrows, light pulse, lens bending, tidal stretch) | ours | our rights; data inputs only from rows above |

Plan: every visual is our own deterministic or generated work; any reproduced agency figure waits for its licence to be read.

## 9. Deliverables and derivatives (calendar section 5; U22.4, U22.5)

| Item | Date (target) | Standalone hook | Reuses |
|---|---|---|---|
| Long film | to be set | "If the Sun became a black hole of the same mass, Earth's orbit would not change. So what would?" | master |
| Reel, 30 s | to be set | The light clock: 8 min 19 s (D-03) | own edit of beat 05 |
| Short 1 | to be set | "A black hole the mass of the Sun is about 3 km across" (D-01) | beat 02 |
| Short 2 | to be set | "Why Earth would not be pulled in" (BH-07, BH-08) | beat 03 |
| Short 3 | to be set | "What the sky would show where the Sun was" (D-04, BH-21) | beat 09 |
| Carousel, 8 slides | to be set | Size, orbit, light, tides, view, temperature, tides near the hole, evaporation | beats 02, 03, 05, 08, 09, 10, 11, 12 |

Dates for derivatives were not read from the calendar in this pass; the principal sets them. Publication stays with the owner.

## 10. Acceptance

Apply unchanged from `flagship/earth-stops/acceptance-contract-draft.md`: A1 to A7 (every sentence maps to an `opened` row; A3
two sources is NOT met for rows marked single or Wikipedia only), B3 to B6, C1 to C4, D1 to D5, E1 to E4, F1 to F4, G.
Film-specific proposals: (a) beat 07 contains no cooling time unless BH-18 is settled from an opened primary or institutional
source; (b) every number on screen from a D row or an `opened` S row with its source in the credits; (c) beats 09 and 11 carry the
"model" label; (d) the shell theorem and Birkhoff claims (BH-09, BH-10) need a second, non-Wikipedia source before they are
spoken as sourced; (e) the 10^67 figure is spoken only as "of the order of" after a primary source is opened; (f) the premise
"the Sun cannot do this" is stated no later than beat 04 and not hidden behind the title; (g) no claim about the tide height from a
force ratio (see the tides brief).
Criteria must be frozen before any costly generation (U11.4). This brief does not freeze them.

## 11. Budget (estimate; not a promise)

- Basis: the per-title cap in force (AGENTS.md: US$10 per title, title overrides in `production/audiovisual/rates.json` stand; root
  confirms the active figure) and the pilot parts. No account figure was read.
- Estimate for the film: about 75 percent of 600 s on the deterministic lane (CPU); about 90 s premium for the star field and the
  night side, price not computable (no model chosen, no unit price applied); about 60 s open-weight textures. All figures here
  are estimates.
- Pilot money: `stack/benchmark-design.md` allocates the pilot to the benchmark stages; not re-read in this pass. Whether any is free
  for this film is the owner's call.

## 12. Open questions and owner decisions

| Question | Who decides |
|---|---|
| Find an opened institutional or paper source for how fast Earth's surface and oceans would cool; if none, cut or reduce beat 07 (BH-18, BH-19) | research pass 2; principal |
| Open a primary or textbook source for the shell theorem and for Birkhoff's theorem (BH-09, BH-10) | research pass 2 |
| Open Hawking 1974 or a university page for the temperature and the lifetime formula; settle the prefactor (BH-29, BH-30) | research pass 2 |
| Open a NASA or NOAA source on photosynthesis and on sunlight as the energy source of the surface (BH-17) | research pass 2 |
| Open a source for the white dwarf timing, or say "billions of years" only (BH-12) | principal |
| Open a source for the tidal stretching near a stellar-mass hole, and for supermassive against stellar tides (BH-27, BH-28, BH-P1) | research pass 2 |
| Settle the shadow size factor from a primary source (BH-23) | research pass 2 |
| Runtime 10:00 and lane mix 75/15/10 | principal, before freeze |
| Voice and music choice; YouTube altered-or-synthetic disclosure | owner / principal (E3) |
| Active per-title cap and whether pilot money goes to this film | owner; root records |

## 13. Sources not opened

| Lead | Reason |
|---|---|
| https://experts.caltech.edu/news/caltech-question-month-if-sun-ceased-exist-right-now-how-long-would-mankind-survive-would | host did not resolve in this session (network not allowed); only a search snippet seen; may hold cooling times; content not recorded |
| https://image.gsfc.nasa.gov/poetry/ask/q2895.html (NASA Ask the Space Scientist) | HTTP 403 from the session proxy (host not allowed); snippet only |
| https://www.livescience.com/..., https://www.popsci.com/..., https://www.pbs.org/wgbh/nova/article/the-chandrasekhar-limit-the-threshold-that-makes-life-possible | HTTP 403 from the session proxy (hosts not allowed) |
| https://scied.ucar.edu/learning-zone/earth-system/energy-from-sun | HTTP 403 from the session proxy |
| https://www.nature.com/articles/248030a0 (Hawking 1974) | HTTP 403 from the session proxy |
| https://physics.nist.gov/cgi-bin/cuu/Value?bg and related (NIST constants database) | HTTP 403 from the session proxy; CODATA 2022 on arXiv was used instead |
| https://www.esa.int/Science_Exploration/Space_Science/Black_holes ; https://chandra.harvard.edu/xray_sources/black_holes.html ; https://imagine.gsfc.nasa.gov/science/objects/dwarfs2.html | HTTP 403 from the session proxy |
| http://hyperphysics.phy-astr.gsu.edu/hbase/Astro/blkhol.html and /Mechanics/sphgrav.html ; https://farside.ph.utexas.edu/... ; https://openstax.org/... ; https://phys.libretexts.org/... | HTTP 403 from the session proxy (hosts not allowed) |
| https://www.astronomy.ohio-state.edu/weinberg.21/A2142/notes13_hawking.pdf ; https://www.astro.umd.edu/~miller/teaching/astr350/key25.pdf | HTTP 403 from the session proxy; named in a search snippet as giving T_H and the 10^67 year lifetime, not verified |
| https://science.nasa.gov/mission/hubble/science/science-behind-the-discoveries/hubble-gravitational-lensing/ and two other guessed NASA lensing addresses | guessed addresses; each returned HTTP 404; not tried again |
| Event Horizon Telescope and ESO pages on shadows and Sgr A* | not tried |
| IAU 2015 Resolution B3 full text (nominal solar mass parameter) | only the arXiv abstract opened (https://arxiv.org/abs/1510.07674), which does not print the value |
| Hosts that refused in this run | www.nature.com, physics.nist.gov, www.esa.int, chandra.harvard.edu, imagine.gsfc.nasa.gov, image.gsfc.nasa.gov, www.pbs.org, www.livescience.com, www.popsci.com, scied.ucar.edu, www.astro.umd.edu, www.astronomy.ohio-state.edu, openstax.org, phys.libretexts.org, farside.ph.utexas.edu, hyperphysics.phy-astr.gsu.edu (all HTTP 403 from the proxy, no workaround tried) |
