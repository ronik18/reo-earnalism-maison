# Production briefs (editorial/briefs)

A brief is a plan for one long film, written before any script. It says what the film is for, what it may claim, which
source backs each claim, how it would be built, and what is still unknown. It is **not a script**, **not an accepted
production** and **not a clearance**. Nothing in it is frozen or approved. Acceptance criteria are frozen elsewhere, before
any costly generation (U11.4). Rights, publication and spending stay with the owner.

## Fixed sections (every brief, this order; U11.3: every determination filled with a reason, or write what is missing
and who decides)

1 Status line. 2 Audience and narrative promise. 3 Pillar identity. 4 Duration and structure (beat table). 5 Camera,
lighting, animation by lane. 6 Audio direction. 7 Fact table, then debated or uncertain list. 8 Visual evidence and rights.
9 Deliverables and derivatives. 10 Acceptance. 11 Budget. 12 Open questions and owner decisions. 13 Sources not opened.

## Fact classes (from `flagship/earth-stops/acceptance-contract-draft.md`; no second scheme)

S sourced, D derived (arithmetic from S constants, rerun by script), P principle, M a named model, X unsupported
(not spoken, not shown).

## Source-status vocabulary (exactly one per fact row)

| Status | Meaning |
|---|---|
| `opened` | Page fetched in the named session and the supporting passage read. Row quotes it (25 words or fewer) or paraphrases it with the figure. |
| `lead, not opened` | Host refused, not on the allowed list, or not tried. Not usable in a script until opened. |
| `conflict` | Two opened sources disagree. Both are given. No side is picked. |

Wikipedia-only claims are marked "Wikipedia only" and not used for anything central. A figure from memory is
`lead, not opened`. Open access does not make a figure free to reuse: record a licence only if its page was read, else
"licence not read".

## Other labels

Chicxulub-type beats: established, modelled (name the paper), uncertain or debated. Forgotten Worlds elements: historical
evidence, scholarly interpretation, artistic reconstruction (ours, labelled). Lanes: deterministic, premium, open-weight.

Briefs: `chicxulub-first-24-hours.md` (target Thu 11 Feb 2027), `antikythera-mechanism.md` (target Thu 25 Feb 2027),
`how-the-tides-work.md` (target Thu 25 Mar 2027), `sun-as-black-hole.md` (no calendar target set yet).
Dates are calendar targets, not commitments.

## Principal's review, 16 December 2026 (15:27 UTC)

Checked by fetching the pages again and searching the fetched text for the exact words quoted in the fact tables:
20 quoted passages on five pages, all found (Gulick 2019 and DePalma 2019 on pmc.ncbi.nlm.nih.gov; arXiv 2403.00040 and
2203.15045; the Wikipedia page on the mechanism). The DePalma page does carry both "Montana" and "North Dakota", as row
CX-26 says. Freeth 2021 (pmc PMC7955085) answered with a browser-check page on two tries, so its three sampled rows
(AM-01, AM-02, AM-05) were not re-read here and rest on the worker's read; nothing was done to get past the check.
The other rows were not sampled.

State of both briefs: DRAFT, sample-checked, not accepted as the basis of a script. Before a script is written from
either: open a primary source for every central figure that is Wikipedia only (listed in each brief's section 12 and 13),
compute the class D figures by script, and settle the Short hooks flagged for replacement. Active per-title cap: AGENTS.md
gives US$10 per title and says the title overrides in `rates.json` stand; a new title has no override, so US$10 applies
until the owner says otherwise.


## Principal's review of the tides brief, 16 December 2026 (17:11 UTC)

Written by a worker on a cheaper model; checked by the principal with a script, not by reading every row. Every page the
fact table cites was fetched again (14 pages: NOAA's tides tutorial, NASA's Moon pages, the NSSDC fact sheets, five
Wikipedia pages) and each quoted passage of 20 characters or more was searched on its page: 30 of 30 quotations found.
Two further strings in quotation marks are the brief's own words, not quotations, and the brief says so. The four class D
figures were recomputed from the constants in row TH-16 and agree: 178.7; 0.459 (0.388 at perigee, 0.539 at apogee);
1.391; 0.0331.

What the brief does not yet support, in its own words: no opened NOAA or NASA page says the "centrifugal" explanation
of the far bulge is wrong (only Wikipedia does, and NOAA's own page uses a loose "inertia" wording), so the film's
central correction needs a second, primary source before a script may say it. Amphidromic points, the 16 m figure for
the Bay of Fundy and tidal friction rest on Wikipedia alone. The Moon's recession rate is recorded as a conflict between
two NASA pages. State: DRAFT, sample-checked, not the basis of a script.


## Principal's review of the black-hole brief, 16 December 2026 (17:46 UTC)

Written by a worker on a cheaper model; checked by the principal with a script, not by reading every row. The check ran
on the page texts the worker saved (28 files, outside the repository), not on fresh fetches. Each quoted passage of 20
characters or more in an `opened` row was searched on the page the row names: 37 of 37 found (34 on the page in the
source column; three on a second page that the row itself names, read by hand: NASA's Sun facts page, the IAU 2015 B3
abstract and the Wikipedia page on Hawking radiation). The fact table has 41 rows: 29 opened, 8 lead, 1 lead not opened,
3 conflict. The derived figures were recomputed from the constants in rows BH-01 to BH-03 and agree: Schwarzschild radius
2.953 km; gravity at 1 au 5.930e-3 m/s^2; light time 499.0 s (8.317 min); horizon angular diameter 8.144 mas; Hawking
temperature 6.170e-8 K; evaporation time 2.095e67 yr with the 5120 pi prefactor; tidal difference across 2 m of 5.308e8,
5.308e5 and 530.8 m/s^2 at 10, 100 and 1000 km; mean density inside the horizon 1.843e19 kg/m^3.

What the brief does not yet support, in its own words: no opened source gives how fast Earth's surface and oceans would
cool, or covers photosynthesis (rows BH-17 to BH-19), so beat 07 cannot be scripted as it stands; the shell theorem,
Birkhoff's theorem, the tidal comparison between stellar and supermassive holes and the lifetime prefactor rest on
Wikipedia alone (BH-05, BH-09, BH-10, BH-28, BH-P1); three rows are recorded as conflicts (BH-12, BH-26, BH-29), one of
them the evaporation time, where a second relation gives about 2.5e63 yr. Sixteen hosts refused through the session
proxy and nothing was done to get past them (the brief's section 13). State: DRAFT, script-checked for quotations and
arithmetic, not the basis of a script.
