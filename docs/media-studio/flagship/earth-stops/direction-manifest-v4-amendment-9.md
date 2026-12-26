# Shot plan v4, amendment 9: the two imagery dates on screen are registered (root, 18 December 2026)

Status: ADOPTED as a records change under contract v4 (frozen sha256 `d1501cb7acea9aaea8564a6fc099e598aa92846c9cfcf4125e9c3a54edb021f3`); it
changes no shot. Where this file and the frozen contract differ, the contract wins. Plan v4 (`direction-manifest-v4.md`) and
amendments 1 to 8 are otherwise unchanged; the main file is not edited (the timing records bind it by hash), and this file adds
the rows below to its section 'On-screen numbers and their rows (R-A2)'. No picture is accepted by this file.

## Why

Contract v4 row R-A2 asks for 'zero spoken or on-screen numbers without a register row or a numbered A2 calculation', and its
negative rule bars any figure on screen that is not listed in that section. Two owner-approved captions put an imagery date on
screen: shot 24 ('8 May 2024', amendment 7) and shot 34 ('4 January 2012', amendment 8). Both dates are verified in the rights
ledger but had no row in the section or in `sources.md`. An independent re-review found the same gap for a credit line of the
PL-6 shots; that line is reworded without years and is not part of this amendment.

## Changes

1. **Register rows.** The section 'On-screen numbers and their rows (R-A2)' gains these two rows:

| On screen | Row |
|---|---|
| 8 May 2024 (caption of shot 24: 'NASA photograph from the ISS, 8 May 2024 — an orbital sunset on today’s rotating Earth.') | F-40; rights row `nasa-iss071e067117` in `production/audiovisual/earth-stops/rights/assets.json`; verified by the archive record of photograph ISS071-E-67117 and NASA's image page ('Taken May 8, 2024') |
| 4 January 2012 (caption of shot 34: 'NASA composite of satellite observations, 4 January 2012 — today's rotating Earth.') | F-41; rights row `nasa-bm2012-west-8000`; verified by the two NASA pages named in the row by sha256 (`ff5f3941...6ace` and `b9163dc5...5654c`) |

2. **Provenance rows.** `sources.md` gains F-40 and F-41 (section 'PASS 10 ADDITION'), each citing its rights row. `sources.md` is not
   bound by any hash in the repository.
3. **Rule.** An imagery date is on screen only when the rights row of that image carries the date together with the record that
   verifies it, and the date has a row in this register. A caption string is not changed by this: contract v4 (R-E8 for shot 34)
   fixes what a caption must say, and the strings stay as amendments 7 and 8 and the owner set them.

## Not changed

The narration (no number is added to it), the timing, the cue words, every shot and caption, every threshold, the rights rows
(their licence evidence, regions and reviews stay open and this file clears nothing), and the contract.
