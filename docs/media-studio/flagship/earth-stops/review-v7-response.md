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
