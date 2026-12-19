**Verdict: ACCEPT WITH FIXES** (0 HIGH, 4 MEDIUM, 11 LOW). H1 to H4 are fixed with no new HIGH error. Four MEDIUM findings should be fixed before the script is frozen. Two of them are contradicted by pages that the register already opened.

# Independent factual review of `script-v3.md` (2026-12-16)

Scope: the claims that changed or are new since `review-v2.md`, the pass-4 register rows, and the arithmetic A2.12 to A2.16. Claims that review-v2 already cleared were not reviewed again. Line numbers refer to `script-v3.md`. "Reviewer's estimate" marks any statement of mine that I did not verify at a source.

## Findings

| id | severity | script line | what is wrong | evidence | proposed fix |
|---|---|---|---|---|---|
| M1 | MEDIUM | L111 "The Moon's tidal braking lengthens the day by a little under two thousandths of a second a century." [F-23.4, S] | **The figure belongs to the wrong cause.** "A little under 2 ms" is the observed net lengthening. The Moon's tidal braking on its own is about 2.4 ms per century, and another effect partly cancels it. The sentence's own source page says so in its body, although its lead sentence says what the script says. | Re-fetched Wikipedia "Tidal acceleration" (the F-23.4 page): "From the observed change in the Moon's orbit, the corresponding change in the length of the day can be computed ... +2.4 ms/d/century", and "from historical records over the past 2700 years ... +1.72 ± 0.03 ms/d/century ... (i.e. an accelerating cause is responsible for -0.7 ms/d/cy)". F-23.3 records the same 1.7 versus 2.3 conflict and leaves it unresolved. | Give the number to the net effect. For example: "Overall, the day grows longer by a little under two thousandths of a second a century: the Moon's braking, partly offset by other effects." Re-tag the sentence to the 1.72 ms/cy passage, and record the 2.4 figure in F-23.4. Alternatively, say "about two thousandths" for the tidal part, citing the +2.4 passage. |
| M2 | MEDIUM | L38 "Half a billion years ago, by one estimate, a day lasted about twenty of today's hours" [F-10.3, S] | **The number is too low, and it conflicts with geological evidence in the register's own pages.** F-10.3 is a sentence on Wikipedia's Equatorial bulge page that cites no source; the page even says estimates "vary, because it is not known exactly how the moon was formed". Two Wikipedia pages that cite geological records give about 21 to 22 hours at 600 to 620 million years ago. The day was therefore longer than that at 500 million years ago, not 20 hours. | Re-fetched Wikipedia "Tidal acceleration" (opened in the register as F-22.2/P-07): "620 million years ago: the day was 21.9±0.4 hours". Re-fetched Wikipedia "Earth's rotation": "about 21 hours at 600 Myr ago" (tidal rhythmites and stromatolites). | Replace the line with the sourced figure: "Six hundred million years ago, layered tidal sediments suggest a day of about twenty-two hours" (Tidal acceleration, 21.9 ± 0.4 h at 620 Ma). Add a register row and keep F-10.3 only for "the bulge has shrunk in step". Alternatively, drop the number. |
| M3 | MEDIUM | L65 "NOAA's textbook picture is that without rotation the atmosphere would only circulate between the poles and the equator in a simple back-and-forth pattern." [F-17.4, S] | **This picture does not fit the case it is placed in.** The quote is accurate, but NOAA's picture assumes today's heating, with the equator warmest all year (the register's own note: "uniform heating; it does not model a year-long day"). Case three has a Sun that stays up for half a year at a time. There, the heating contrast is between the sunlit half and the dark half, not between the equator and the poles. Placed in case three, the sentence tells the listener what that world's winds would do, which no opened source supports. Reviewer's estimate: on a planet that turns very slowly, the main overturning would run from the point under the Sun to the night side. | Re-fetched NOAA page (quote present, see check 3); register note on F-17.4. | Mark it as today's heating: "NOAA's textbook picture, with the equator heated as today, is ...". Alternatively, move the sentence to case one, or turn it into the principle line (L66) alone and keep the [unknown] for the weather in case three. |
| M4 | MEDIUM | L38, L111, L112, L113 (all class S) | **These sentences rely only on Wikipedia, which the class definition does not cover.** The contract defines class S as "a statement an institutional or primary page makes", and these four sentences rest on Wikipedia alone (F-10.3, F-23.4, F-22.2). Two of them (L112 and L113) carry the ending of the film. review-v2-response lists exceptions for P-07 and F-10.3's slow-fade step, but not for these four sentences. | acceptance-contract-draft.md, "Principal decision" class table; register rows F-10.3, F-22.2, F-23.4 (host: en.wikipedia.org). | Either add an institutional or primary source for each (for example the Williams & Boggs 2016 and Stephenson et al. 2016 papers that the pages cite, if they can be opened), or list these four sentences as principal exceptions next to the M9 items. |
| L1 | LOW | L52 "rise in the west, set in the east, and take a whole year to do it" | From sunrise to sunset takes about half a year. A full year is sunrise to sunrise. L54 then says the Sun is up for half the year, so a listener may hear the two lines as a contradiction. | A2.4, A2.12 (recomputed, see check 4). | "... and come back round only once a year." |
| L2 | LOW | L5 (not spoken) "only there is the day a year long" | In case one, the ground has also stopped against the stars, so right after the stop the Sun would also drift west to east, until the spin handed back from the air, sea and core sets the ground turning again. The spoken lines are fine (L105 to L107 apply the year-long day only to case three). | Definition at L15 (stop against the stars); P-03. | "only there does the day stay a year long". |
| L3 | LOW | L50, L58, L108 tagged [meta] | Each makes a claim about the world: the stars stand still (geometry from the definition), the Moon has no air or oceans (F-15.2 covers the air only), and "None of that is about to happen". The contract says [meta] carries no claim about the world. | Tag definitions at L4. | L50 becomes class D (definition plus geometry), L58 becomes S with F-15.2 (or cut "and oceans"), L108 stays [meta] only if the principal accepts it as framing. |
| L4 | LOW | L52 tags [F-13.2, F-31, A2.4, D] | The west-to-east direction comes from the F-32 STEP and A2.14, which this sentence's tags do not list. | F-32 row. | Add F-32 and A2.14 to the tags. |
| L5 | LOW | L84 versus L87 | L84 says the bulges "stay lined up with the Moon". The spin-up at L87 works only because the bulges lag behind the Moon (P-07's own words). Read together, the two lines seem to contradict each other. | P-07 quote (re-fetched, present). | In L87: "its tides, trailing slightly behind it, would pull it slowly inward ...". |
| L6 | LOW | L73 "the field would fade away by diffusion in about 30,000 years" | The paper gives a diffusion timescale (τη = L²/(π²η) ≈ 30,000 years), not a time after which the field is gone. H3 is otherwise fixed faithfully. | Re-fetched arXiv 1905.10416 PDF: "τη = L²/(π²η) ~ 30 000 years, which implies that a spatially varying magnetic field can perdure only during a few tenths of thousand years". | "... would fade away by diffusion over about 30,000 years." |
| L7 | LOW | L59 "about twelve times longer than the Moon's" | Read strictly, "twelve times longer" means thirteen times as long. The arithmetic gives 12.37 times as long. | A2.13 recomputed: 12.369. | "about twelve times as long as the Moon's". |
| L8 | LOW | L110 "... by about two milliseconds by then" | The double "by" makes the line hard to follow when heard. The fact is dated correctly, so H4 is fixed. | Story. | "... longer than 86,400 seconds since around 1820, then by about two milliseconds; since 2020 ...". |
| L9 | LOW | L24 "The sea would start out moving east over the stopped seabed in the same way." | This repeats L21, which already says the sea carries on east. | Story. | Cut L24 (it saves 14 words). |
| L10 | LOW | L53 "Run the same sum on today's Earth" | The sum is A2.4, but the listener has just heard a degrees-per-day drift and has not heard the sum itself. "The same sum" points at nothing they heard. | Story. | "Do the same sum for today's spinning Earth, and it gives NASA's 24-hour day exactly." Or cut the line (on-screen only). |
| L11 | LOW | [unknown] lines L30, L56, L77 | All three [unknown] lines are worded almost the same way ("no source we could open says"), so they sound like a refrain. | Story. | Vary the wording of at least one. |

## H1 to H4: are they fixed?

- **H1 (one definition, three consistent cases):** fixed. L15 gives one definition (against the stars, not the Sun). Case one (ground only) hands spin back by P-03 (L31). Case two depends on the rate. Case three is no spin anywhere, and the year-long day is spoken only there (L44, L107). The 1,674 km/h figure is the sidereal equatorial speed, which matches the definition (recomputed: 2π × 6378.137 / 23.9345 = 1674.4 km/h; times cos 45° = 1184.0). The only leftover is the unspoken L5 wording (L2).
- **H2 (slow fade):** fixed. L38 to L40 say the rock keeps pace and that the poleward shift needs a spin-down faster than rock can flow. The F-10.3 quotes are on the page. The half-billion-year number added in the same sentence is wrong (M2).
- **H3 (Deguen & Lasbleis):** fixed. The line is about the whole field, with no flow, and it is called a limiting case and "not a forecast". The quote and the 30,000 years are on the page. Only the "in" versus "over" wording remains (L6).
- **H4 (2015 NASA figure):** fixed. The figure is dated 2015, and the 2020 speed-up is added. The braking sentence that follows has the wrong cause attached to its number (M1).

## New claims: checked and found right

- Sun rises in the west and takes a year (L51, L52): right. With no rotation against the stars, the only apparent motion of the Sun is its eastward drift of 0.9856° a day, so it comes up in the west. Ecliptic page quote confirmed. See L1 and L4 for the wording and tags.
- Sun up about half the year almost anywhere (L54): right. A2.12 is reproduced: the Sun's direction runs round a great circle, so any fixed horizon plane cuts it into two equal halves. "Almost" covers the two points whose zenith is the ecliptic pole (latitude about 66.56°), where the Sun would skim the horizon. Eccentricity makes the halves unequal by up to about 8 days (my calculation, 4e/π × year). The register says "a few days", which is acceptable.
- Moon round the sky in about 27 days (L55): right (sidereal month 27.3217 d). It laps the Sun every 29.53 d (recomputed), which is consistent.
- Earth's day about twelve times the Moon's (L59): ratio 12.37, right (see L7 for the wording).
- Mercury turns in 59 Earth days and has a field (L76): NASA quotes confirmed. NSSDC 1407.6 h = 58.65 d.
- High tide every 13.7 days (L84): 27.3217 / 2 = 13.66 d, right under the stated assumption (L85).
- Tides pull the Moon inward and spin Earth up, with Phobos as the example (L87): the physics is right. A moon that orbits faster than its planet turns raises a lagging bulge, which decelerates it. P-07 and F-22.5 quotes are confirmed. The spin-up still rests on one Wikipedia passage, as review-v2-response already records under M9.
- Geostationary satellite (L93): right. The period depends only on GM and the orbit's size (Kepler's third law, F-30.2 quote recorded). Earth's slight change of shape is negligible (reviewer's estimate).
- "Left alone, that braking would end when a day matched the Moon's month" (L112): matches the page. Reviewer's estimate: by then solar tides would keep acting, which "left alone" covers.
- Oceans vaporised in 1 to 1.5 billion years (L113): quote confirmed on the page. It is Wikipedia only (M4).
- "A little under two thousandths of a second a century" said of tidal braking (L111): wrong cause (M1).
- "By one estimate, about twenty hours" half a billion years ago (L38): conflicts with the sourced 21.9 h at 620 Ma (M2).

## What I checked

1. I read `script-v3.md` whole. In `sources.md` I read the pass-4 rows, the rows the new lines cite, and A2.4, A2.6 and A2.12 to A2.16. I read the H1 to H4 and M1, M2, M8, M9 and M10 entries in `review-v2.md` and `review-v2-response.md`, and the class table in `acceptance-contract-draft.md`.
2. I re-fetched these pages on 2026-12-16 from allowed hosts only, and checked each quoted phrase in the page text. Twelve sources were fetched; all were reachable.
   - F-10.3: "decreasing in step", "solid parts ... ductile" and "500 million years ago ... around 20 modern hours" are all present. F-10.5's "two thousandths of a second per rotation every 100 years" is also present.
   - F-10.4 (NOAA earth-round): present.
   - F-17.4 (NOAA currents tutorial): both phrases present.
   - F-18.5 and F-10.6 (NASA Earth facts): "rapid rotation and molten nickel-iron core", "hot, viscous mixture of molten rock" and "consistency of caramel" are all present.
   - F-20.5 (NASA Mercury facts): both phrases present.
   - F-20.6 (NSSDC Mercury fact sheet): 1407.6 and 4222.6 present.
   - F-21.4 (NOAA tides07): both phrases present.
   - F-22.5 (NASA Phobos): present.
   - F-32 (Wikipedia Ecliptic): present. On the page, footnote marker [b] sits between "eastward" and "every day"; the words are otherwise exact.
   - P-07, F-22.2 and F-23.4 (Wikipedia Tidal acceleration): all five quotes present, and Phobos is named.
   - F-19.3 (arXiv 1905.10416 PDF, text extracted locally): "perdure only during a few tenths of thousand years", "must be sustained in some way against ohmic dissipation" and "≈ 30 000 years" are all present.
   - I also read Wikipedia "Earth's rotation" (F-23.3, F-23.5) for M1 and M2.
3. I recomputed A2.12 to A2.16 with python3, standard library only:
   - A2.12: I checked a latitude and longitude grid at 5° by 15° with a 23.44° tilt, using 20,000 steps per orbit. The fraction of the year with the Sun up was 0.5000 at every grid point. The fraction is 0.499 at the ecliptic-pole point, where the Sun only grazes the horizon.
   - A2.13: 12.369.
   - A2.14: 0.9856° a day.
   - A2.15: 13.176° a day, 13.37 times the Sun's rate, lapping the Sun every 29.53 d.
   - A2.16: 58.65 d (and a length of day of 175.94 d).
   - Also A2.4 (today's solar day: 86,399.99 s) and A2.6 (13.66 d).
4. I checked the tag classes of every new or changed sentence against the contract (findings L3, L4 and M4).

## What I could not check

- The papers that the Wikipedia pages cite: Stephenson, Morrison & Hohenkerk 2016; Williams & Boggs 2016; and Williams 2000 on tidal rhythmites. I did not open them, so M1 and M2 rest on the Wikipedia pages' own body text.
- Pages that were not in my sample of pass-4 rows: F-18.4 (columns along the axis), F-20.4, F-21.2 and F-21.3. Review-v2 or pass 3 had already cleared these.
- What winds a world with a year-long day would actually have. No source was opened for this; the remark in M3 is a reviewer's estimate.
- I ran no spending, no paid calls, no commits and no pushes, and edited no existing file.
