# Independent review of description-youtube-v3.md, 22 December 2026

Reviewer: Claude Opus 5.6 (claude-opus-5-6), not the writer. Text read only: no master, picture or sound was judged; no source page was opened. Read: v3 sha256 `89acb8d854c7...`, v2 `7ec9f88685ba...`, script v7.7 narration, `sources.md`, `rights/assets.json`, contract v6.

## Verdict: FIX (four wording changes, then ACCEPT without another read if applied exactly)

| # | Level | Now | Replace with | Why |
|---|---|---|---|---|
| 1 | MEDIUM | `one shot estimated from a composite;` | `one shot estimated from a 2002 composite;` | The only composite named before it is the 2012 one, so a reader would take the wrong source. v2's credit gave the year with the statement. |
| 2 | MEDIUM | `No agency listed here reviewed or endorsed it.` | `No agency listed here reviewed or endorsed this film.` | The line before is about the narrator's voice, so "it" can mean the voice. The other "No NASA endorsement." sits inside the cloud credit only. Contract R-E5 asks for a line about the film. |
| 3 | LOW | `2015: (68.1024 - 67.6439) x 1000 / 365` and `read 22 December 2026` | `1 Jan 2016 minus 1 Jan 2015: (68.1024 - 67.6439) x 1000 / 365` and `read 22 Dec 2026` | v2 named the two rows; v3 lost the dates the values belong to, so the sum cannot be followed. |
| 4 | room | `(Farhat, Auclair-Desrotour, Boue, Laskar, 2022)` | `(Farhat et al., 2022)` | Pays for 1 to 3. Title, year and arXiv number stay; all four names stay in section B. |

Length with all four: 4,997 characters (v3 now: 4,993; both without the final line break). Limit 5,000 met.

## Checks

- Disclosures: synthetic voice, AI music, AI help with the script, renders, the real photograph and its caption, 2012 composite, "not a stopped one", sea ice and illustrations are all unchanged from v2. Only items 1 to 3 are weaker.
- Non-endorsement: v3's scope is not narrower than v2's (NASA is a listed agency); only the word "it" is unclear.
- Sources: none removed. Dropping "file deltat.data" loses nothing; the address names the file.
- "from satellite data": truthful. The line covers what Earnalism rendered and drew; the photograph and the 2012 composite have their own credits and are named as exceptions above. It is loose (stars are generated, as it says; topography is credited to USGS), but not misleading. Keep it word for word.
- Claims against the narration: none exceeds script v7.7. 1.2562 ms matches ledger row F-42 and the spoken "about 1.3"; "Not a forecast." matches the film's own sentence.
- Attributions: every non-empty `attribution` in `rights/assets.json` is in the paste block word for word (script comparison). That is not a rights clearance; the cloud estimate, 2012 composite, render and diagram rows still say commercial use "unverified".
- `check_package_v3.py`: passed. It did not catch items 1 to 3.

## Outside the paste block (LOW, tidy with the fix)

- Section C item 1 is out of date: the closing line no longer names NASA only, and "NOAA" does appear, in two image credits. Items 2 and 3 quote sentences the text no longer has.
- Section B headings 5:38, 6:30, 6:55, 7:20, 8:00 and 8:39 differ from the chapters (5:40, 6:32, 6:57, 7:23, 8:02, 8:40).
- `package-v8-prepared.json` still binds v2; chapter times stay a plan until measured on the master.
