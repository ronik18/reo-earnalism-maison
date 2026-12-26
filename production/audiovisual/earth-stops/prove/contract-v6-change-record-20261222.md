# Earth contract version 6: change record (DRAFT, not frozen, 22 December 2026)

File `contract-v6.json` (sha256 `fa4a87fb228a9ac9727976c84cf534483cb643bd57390765aed2ba22d8717a49`), made by `make_contract_v6.py` from frozen version 5. The owner asked for a draft;
no approval of its wording is recorded. Versions 2 to 5 are not edited. Reason: finding M-01 of
`docs/media-studio/direction/earth/fv1-full-master-review-b74621fb40b5.md`. Under this draft M-01 stays open until the card changes.

## The one row: scene es15, must_show item 2

Version 5:

> The end card 'Earnalism' with the credits line crediting NASA Earth Observatory, Visible Earth, Blue Marble and Earth at night via Wikimedia Commons, 'rendered by Earnalism from satellite data, clouds estimated from a satellite composite' and 'No NASA endorsement implied'

Version 6 (draft):

> The end card 'Earnalism' with these credit lines, word for word: 'Maps: NASA Visible Earth and NASA Earth Observatory.', 'Views rendered by Earnalism. Synthetic narration. No NASA endorsement implied.', 'Image courtesy of the Earth Science and Remote Sensing Unit, NASA Johnson Space Center. Photograph ISS071-E-67117, 8 May 2024 (eol.jsc.nasa.gov).', 'Satellite composite, 4 January 2012: NASA/NOAA/GSFC/Suomi NPP/VIIRS/Norman Kuring.'; and the card also says 'clouds estimated from a satellite composite' (the version 5 words, kept: a shot of this film uses a cloud map that is a derived estimate)

Everything else is asserted equal to version 5: no pass mark, gate, scorecard figure, budget, rejection criterion or requirement row.

## The card checked against `rights/disclosure.json` and the rights rows

The four quoted lines are the strings of `docs/media-studio/render/vector/shots/shot-65.json`; they equal
`on_screen_end_card_v7` in `disclosure.json`.

- **Missing: the cloud estimate.** Master v7 carries shot 07 E+, whose cloud map is a derived estimate
  (row `derived-cloud-estimate-8192`, HOLD). Neither the card nor `release/description-youtube-v1.md` says so; the description
  says "Clouds: one fixed NASA map", which is not true of shot 07. The row asks that the final caption **or** description say
  derived estimate and carry its credit. The version 5 words stay in the row; they are not written out.
- **No NASA endorsement implied:** on the card.
- **Credits of shots 24 and 34:** on the card, word for word as the two rows' `attribution`.
- **Not on the card:** NASA's full Blue Marble credit, the night-lights line (copy via Wikimedia Commons), the voice and music
  lines, and "from satellite data" (the card says "Views rendered by Earnalism."). The first four stand in `description_credits`.
  No page or row on file says they must be on the card; that is not a finding that they need not be.

## Proposed card change (not made)

Add one line to shot 65, then re-render, re-read at phone width and rebuild the master:

> Some clouds estimated from a satellite composite (NASA Blue Marble 2002; Reto Stöckli, Robert Simmon), modified by Earnalism.

The row requires the words "clouds estimated from a satellite composite", which this line contains. The wording is a proposal.
The row's own proposed credit, for the description, is: "Cloud imagery derived from NASA GSFC BlueMarble2002; Reto Stöckli and Robert Simmon. Modified cloud-cover estimate by Earnalism. No NASA endorsement." The description paste block is at 4,997 of 5,000 characters,
so adding it there means shortening other text; that edit was not made.

## Before a freeze

An independent read of the draft, the card change (or the owner's decision on it), and the owner's approval.

## Revision after the independent read (contract-v6-read-20261222.md)

The row now ends with a fifth word-for-word line from `docs/media-studio/render/vector/shots-v7/shot-65.json`, 'Some clouds estimated from a satellite composite (NASA Blue Marble 2002; Reto Stöckli, Robert Simmon), modified by Earnalism.', and the clause 'and the card also says ...' is dropped. This supersedes the quoted draft row and the 'Proposed card change' above, which is now made. The card row asks for fewer items than version 5 (no Blue Marble or night-lights credit by name, no 'from satellite data'); those stay in the description credits.
