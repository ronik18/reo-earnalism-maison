# Response to review-v3.md (pass 5, 2026-12-16)

Result: `script-v4.md`, 1,354 spoken words, 74 tagged sentences (51 factual: S 18, D 21, P 10, M 2; 20 meta; 3 unknown), `check-script-v4.py` exit code 0. Line numbers are those of `script-v4.md`. New register rows: F-10.7, F-10.8, F-21.5, F-22.6, F-22.7, F-23.7, F-23.8 (all `opened`). Pages were fetched by curl through the session proxy, allowed hosts only (en.wikipedia.org, science.nasa.gov, www.nasa.gov, arxiv.org); the WebFetch tool could not resolve the hosts.

| id | action | v4 line |
|---|---|---|
| M1 | Fixed. "A little under two thousandths of a second a century" now describes the observed net lengthening, tagged to F-23.8 (arXiv 2110.09037: mean 1.78 ms/cy from eclipses, 1.09 from occultations) and F-23.3 (Wikipedia 1.7), with "though the figure depends on the record used". The Moon's tides are named as the main brake without the tidal-only number: F-22.6 (arXiv 2504.10941: ocean tidal dissipation "primarily responsible") and F-21.5 (NASA: the Moon is the biggest influence on the tides). The +2.4 and +1.72/-0.7 passage is recorded in F-23.7 and in the F-23.4 note, not spoken. Note: the Barker abstract says "a few milliseconds per century", not "a little under two"; the spoken figure rests on F-23.8 and F-23.3. | 112, 113 |
| M2 | Fixed. "Some six hundred million years ago, by one estimate, a day lasted about twenty-two of today's hours." Page re-fetched and quoted in new rows: F-10.7 (arXiv 2207.00438 Table D.2, Elatina rhythmites, Williams 1997/2000: 22.27 +/- 0.23 hr at 0.620 Ga; the same table gives 20.56 hr from another analysis of the same site, so "by one estimate" stays) and F-10.8 (Wikipedia Tidal acceleration "620 million years ago: the day was 21.9+/-0.4 hours"; Earth's rotation "about 21 hours at 600 Myr ago"). F-10.3 is kept only for the bulge shrinking in step; its 20-hour line is no longer spoken. The sentence was split in two. | 37, 38 |
| M3 | Fixed by scoping: "NOAA's textbook picture, with the equator heated as today, is that ...". The year-long-day weather stays inside the [unknown] sentence about heat and cold (v4 wording changed, see L11); no wind claim is made for case three. Noted on row F-17.4. | 65, 56 |
| M4 | Partly closed, rest listed below. Institutional or primary pages found and added: day length 600 Ma (F-10.7, arXiv); braking cause and net rate (F-22.6, F-21.5, F-23.8); end state "a day matched the Moon's month" (F-22.7, arXiv 1210.1640, double synchronous state; partial, see below). Not found on the allowed hosts: the ocean-vaporisation sentence and "the bulge shrank in step". Neither was relabelled. | 38, 112-115 |
| L1 | Fixed: "come back round only once a year." | 52 |
| L2 | Fixed in the unspoken header: "only there does the day stay a year long." | 5 |
| L3 | L50 (v3) now class D with F-32, A2.14 (definition plus geometry). L58 (v3): "and oceans" cut; the sentence is class S with F-15.2 (the Moon has almost no air). L108 (v3): reworded to the framing sentence "None of this is a forecast." [meta], so it carries no claim about the world. | 50, 58, 108 |
| L4 | Fixed: tags now [F-13.2, F-31, F-32, A2.4, A2.14, D]. | 52 |
| L5 | Fixed: "so its tides, trailing slightly behind it, would pull it slowly inward ...". L84 (bulges stay lined up, tide-interval assumption) is unchanged and still flagged by "That assumes the water follows the Moon". | 87 |
| L6 | Fixed: "fade away by diffusion over about 30,000 years." | 73 |
| L7 | Fixed: "about twelve times as long as the Moon's." | 59 |
| L8 | Fixed by splitting: "NASA reported in 2015 that since around 1820 the average day had been longer than 86,400 seconds, by about two milliseconds." / "Since 2020, Earth has even spun slightly faster at times." (a variant of the reviewer's wording; the reviewer's "then by about two milliseconds" reads as a timeline claim the NASA article does not make). | 110, 111 |
| L9 | Fixed: the sea sentence cut (14 words). | (deleted) |
| L10 | Fixed with the reviewer's wording: "Do the same sum for today's spinning Earth, and it gives NASA's 24-hour day exactly." | 53 |
| L11 | Fixed: the three [unknown] sentences now read "No model we could open says what friction and coastlines would then do ..." (kept), "Nothing we could open tells us how hot and how cold that world would get." and "For a core with no spin, the pages we read give no answer about the field." Still three. | 30, 56, 77 |

## Needs the principal: open item

No exception to the source rule is granted by me. These sentences are class S and rest on Wikipedia alone, because no allowed-host institutional or primary page stating the same thing was found:

1. "And in one to one and a half billion years, long before that, the Sun will likely have vaporised the oceans." [F-22.2, S] (L115). An arXiv review (1502.05349) was opened and says Earth becomes uninhabitable within 2 to 3 Gyr with "ocean loss" predicted; that is not the same statement and was not used.
2. "Since then the bulge has shrunk in step with the slowing, because the solid parts of Earth are ductile." [F-10.3, S] (L38). NASA (F-10.6) supports only that the mantle flows; several arXiv searches found nothing on the bulge following the slowing. This is open item 1 of the contract.

Partly closed, for the principal to accept or not: "Left alone, that braking would end when a day matched the Moon's month, not at a standstill." [F-22.7, F-22.2, S] (L114). F-22.7 (arXiv 1210.1640) defines the tidal end state for Earth-Moon-like systems as the planet's rotation period equal to the satellite's orbital period ("double synchronous"), but it treats such systems in general and classes the real Earth-Moon system as still evolving; it does not state the Earth-Moon end point in those words.

Unchanged and already listed: "the Moon's tides would spin Earth back up" (L87, P-07, contract open item 2).

## Findings not fixed

None. M2's "about twenty-two hours" is a model-derived table value (F-10.7 caption says so); it stays "by one estimate", and the paper's own model has the day length vary with resonances.

## Principal check (16 Dec 2026)

Checker rerun by the principal after the edits below: exit 0, 1,332 spoken words, 73 tagged sentences, 50 factual (S 16, D 21, P 11, M 2), 20 meta, 3 unknown.

1. "And in one to one and a half billion years ... the Sun will likely have vaporised the oceans." Cut. Its only opened source is Wikipedia, the one institutional page opened says something else (uninhabitable in 2 to 3 billion years), and the film does not need it. It can return if an institutional source for the figure is opened.
2. "Since then the bulge has shrunk in step with the slowing, because the solid parts of Earth are ductile." Rewritten as "Rock flows too, over geological time, so as the spin eased the bulge would have eased with it." [F-10.4, F-10.6, F-10.3, P]. The old sentence stated history on Wikipedia alone. The new one is an inference and says so ("would have"): NOAA gives rotation as the cause of the bulge (F-10.4), NASA says the mantle flows (F-10.6), so a body that can flow takes the shape its spin sets. The step is written in `sources.md` (pass 5 status). This is a rewording to what the sources carry, not an exception to the two-source rule.
3. "Left alone, that braking would end when a day matched the Moon's month, not at a standstill." Accepted as it stands: the peer-reviewed paper (F-22.7) gives the end state for planet-satellite pairs in general and Wikipedia (F-22.2) applies it to Earth and the Moon. The sentence says "left alone", which is the paper's condition.
4. Still open before the contract can be frozen: the Phobos comparison (P-07), the Esri page that was not read, the owner's visual references, and an independent review of v4. The contract stays a draft.

