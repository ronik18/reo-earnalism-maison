# Response to the independent review of script v7 (17 December 2026)

Review: `review-v7.md` (accept with fixes; 0 high, 3 medium, 6 low). Text reviewed: `script-v7-proposed.md` as committed in `fe4c0226`. Corrected text: `script-v7.md`. Decided by the principal; the script is NOT approved, the owner's approval is still required before the contract is frozen.

| finding | what the review said | disposition | what changed |
|---|---|---|---|
| M1 | "stay lined up with the Moon" contradicts "trailing behind it" three sentences later | accepted | the bulges now "follow the Moon"; the later sentence says the tides "would trail behind it, drag it inward and begin to spin Earth up" (change-list rows C12, C13) |
| M2 | after "almost no air", "our question leaves its gravity alone" still implies Earth keeps its air, which no opened page states | accepted | clause cut: "Unlike the Moon, Earth has an atmosphere today."; the next sentence opens "And" (C14) |
| M3 | the tag cited the defective row F-22.5 and not F-37; the Phobos comparison rests on P-07 | accepted | tag is now `[F-36, A2.19, P-03, F-15.3, F-37, P-07, P]`: F-36 and A2.19 carry the direction, F-37 (NASA) carries that Phobos is nearing Mars, P-07 carries that Phobos is an instance of the same rule. The clause is kept; if the owner wants it cut the sentence stands without it (C13) |
| L1 | "slowly enough for rock to flow" beside "rock can flow" | accepted | "slowly enough for the rock to keep pace", both places (C15) |
| L2 | "pull it inward" | accepted | "drag it inward" (C13) |
| L3 | "But its day" | accepted | "And its day" (C14) |
| L4 | "hand some of it back" is a soft class P | not changed | unchanged from the reviewed v6; the sentence gives no amount and A2.19 gives the direction. Listed for the owner as an open point |
| L5 | A2.19 step 8 gives the orbital share for today's spin; at zero spin it is the whole | accepted | note appended to the PASS 8 section of `sources.md`; nothing spoken depends on it |
| L6 | header counted two tag-only changes; the NOAA sentence blends scope into the attribution; the energy comparison reads better as years of supply | header and energy sentence accepted; NOAA sentence not changed | header corrected; the energy sentence now reads "roughly 360 million years of the world's total energy supply at the 2024 rate" (C16); the NOAA sentence is unchanged from the reviewed v6 and is listed for the owner |

Result after the fixes (`python3 -I check-script-v7.py`, exit 0): 1,370 spoken words, 74 tagged sentences, 51 factual (S 15, D 22, P 12, M 2), 20 framing, 3 not-modelled, problems none.

What the review could not do, and what therefore still rests on the audit alone: the reviewer could not open the NASA Earth fact sheet (F-38) or several other pages from its session; it confirmed A2.19 and A2.20 by its own working and opened arXiv 2504.10941 (F-36).

Open points for the owner at approval: the Phobos clause (keep or cut); "hand some of it back" (L4); the NOAA attribution sentence (L6).

## Second read (2026-12-17): `review-manifest-v2.md`, part 1

An independent reviewer read the corrected text once more while reviewing the shot plan. It found the earlier findings closed, no new error of fact, and the Phobos tag matching its sentence; it listed 0 high, 3 medium and 6 low points for a listener hearing the film once.

| finding | disposition | what changed |
|---|---|---|
| P1-1 "Do the same sum" has no sum a listener heard | accepted | "Combine that same drift with today's spin, and you get NASA's 24-hour day almost to the second." (C19) |
| P1-2 NOAA's picture can be taken as the answer for case three | accepted | new framing sentence, tagged [meta]: "That is a picture of a planet heated as ours is today, not of a planet whose day lasts a year." (C20). This also answers the earlier L6 point about that sentence |
| P1-3 "what holds it at the equator" is opaque | accepted, in the principal's wording | "would leave the sea heaped at the equator with less to hold it there, and then it would tend to move toward the poles" (C18). The reviewer's "nothing to hold it there" was not used: the claim is about part of the hold |
| P1-8 "the speed of the spin" | accepted | "the speed of the ground at the equator" (C17) |
| P1-4 "it" in the keep-pace sentence | not changed | harmless, as the reviewer says |
| P1-5 "not the Sun" in the question | not changed | the clearer wording is two words longer and the stop must begin within 75 words; listed for the owner |
| P1-6 "faster than the ground turns" | not changed | true as it stands; listed for the owner |
| P1-7 two "two thousandths" figures close together | for the shot plan | the two shots use different units and colours |
| P1-9 "No model we could open", "the pages we read" | owner's style call | listed for the owner |

Result (`python3 -I check-script-v7.py`, exit 0): 1,393 spoken words (limit 1,400), 75 tagged sentences, 51 factual (S 15, D 22, P 12, M 2), 21 framing, 3 not-modelled, problems none.

Open points for the owner at approval, complete list: the Phobos clause (keep or cut; its mechanism rests on one secondary page); "hand some of it back" (L4); "not the Sun" in the question (P1-5); "faster than the ground turns" (P1-6); the narrator's "we could open" phrasing (P1-9). Runtime: the shot-plan review warns that at a slow reading pace the film would pass ten minutes; the pace is measured at the voice audition before the contract is frozen, and a cut for length would come back to the owner.
