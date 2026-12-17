# Shot plan v4, amendment 5: the end card's credits (root, 17 December 2026)

Status: DRAFT by root, 17 December 2026, 20:48 UTC. Not adopted until an independent reader has read it. Plan v4
(`direction-manifest-v4.md`) and amendments 1 to 4 are unchanged. No picture is accepted by this file.

## Why

The independent reader who drafted the asset and disclosure records
(`production/audiovisual/earth-stops/rights/assets-disclosure-notes.md`) found the end card of row 65 out of date:

- it says the Earth maps came "via Wikimedia Commons". Since round 6 the day maps, the cloud map and the sea ice
  come from NASA's own host (`docs/media-studio/render/assets.md`); only the night lights are still a Commons copy
  of NASA Earth Observatory's picture;
- it says "clouds estimated from a satellite composite". The clouds are NASA's cloud map, not an estimate;
- it opens "Earth imagery: NASA ...". No frame of the film is a NASA picture. Every Earth view is rendered by
  Earnalism's own code from NASA's maps, and the owner's instruction of 17 December 2026 is that nothing made here
  is presented as NASA imagery.

## Change to row 65 (table 2)

The card 'Earnalism' and the cue times stay. The two credit lines become:

1. 'Earth maps: NASA Visible Earth (Blue Marble) and NASA Earth Observatory (Earth at night).'
2. 'Earth views rendered by Earnalism from these maps. Narration: synthetic voice. No NASA endorsement implied.'

Rules for the card: the two lines are the only credits on it; no NASA logo, insignia or other agency mark; the lines
are set at no less than the look spec's smallest caption size.

## Open for the reader

- Reading time. Row 65 lasts 4.5 s with the lines entering at 1.5 s and 3.0 s, so the second line is on screen for
  1.5 s. The look spec's rule is that a line stays long enough to be read. If the reader finds 1.5 s too short for
  line 2, the remedy is to bring both lines in together at 1.5 s (3.0 s on screen) or to hold the card longer; a
  longer card changes the film's length by a second or two, stays inside the 8:00 to 10:00 window, and is recorded
  as a timing change.
- The night lights. The row in `rights/assets.json` is on HOLD until the Commons copy is checked against NASA's own
  bytes. The credit names NASA Earth Observatory as the source of the picture either way; "via Wikimedia Commons"
  stays in the description's credit for as long as the copy in use is the Commons one.

## Outside the picture

The description carries the full credits of `rights/disclosure.json` (NASA's requested Blue Marble credit in full,
the night lights line, the synthetic voice line, the sources list, and the line that no agency reviewed or endorsed
the film).

## Not changed here

The contract. Requirement R-E5 already treats the end card's credits as credits, not as an agency speaking. The
platform's altered-or-synthetic-content label is the owner's decision (R-E3) and is not made by this file.
