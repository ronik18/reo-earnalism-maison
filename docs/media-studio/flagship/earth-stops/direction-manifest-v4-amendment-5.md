# Shot plan v4, amendment 5: the end card's credits (root, 17 December 2026)

Status: DRAFT, revision 2 by root, 17 December 2026, 21:30 UTC, after the independent read by Codex (finding E3-01,
`production/audiovisual/earth-stops-second-host/review-20261217.md` on branch `codex/earth-support-20261217`): revision 1 gave the
second line 1.5 s for 15 words. Not adopted until the built card has been viewed at phone size at normal playback. Plan v4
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

The card 'Earnalism' stays at 0.0 s. Both credit lines enter together at 1.0 s and the card holds until 8.0 s
(row 65 becomes 8.0 s instead of 4.5 s). The two credit lines become:

1. 'Maps: NASA Visible Earth and NASA Earth Observatory.'
2. 'Views rendered by Earnalism. Synthetic narration. No NASA endorsement implied.'

That is 18 words on screen for 7.0 s (about 154 words a minute; revision 1 asked 29 words in 3.0 s). The full
credits (NASA's requested Blue Marble credit, the night lights line, the voice line) are in the description.

Rules for the card: the two lines are the only credits on it; no NASA logo, insignia or other agency mark; the lines
are set at no less than the look spec's smallest caption size.

## Timing

The longer card adds 3.5 s of picture with no narration: the film becomes 534.25 s (8:54.25) at timing v4's other
values, inside the contract's 8:00 to 10:00 window (R-D3). It takes effect in the next timing file (timing v5), which
is made once for this change and for any narration change then decided; timing v4 is not edited. Music and the
end of the mix follow the new end frame.

## Acceptance before adoption

The built card is viewed at phone size (the 1080 master scaled to about 390 px wide) at normal playback by an
independent reviewer: both lines readable in the time given, no credit or no-endorsement wording lost. The word
counts above diagnose reading time; they are not a new automatic threshold.

## The night lights

NASA's own file of the 2012 night-lights picture was fetched from NASA's host on 17 December 2026 and hashed twice
independently (sha256 `43b8c6cb6fdab028cb24478e431022df2e01fc62b39e5a01be004d4130cc01f2`, 7,813,537 bytes, 13500 x 6750);
its sha1 equals the one Wikimedia Commons records for its original. The copy in use is still Commons' 3840 px
reduction of that file, so "via Wikimedia Commons" stays in the description's credit while that copy is in use.

## Outside the picture

The description carries the full credits of `rights/disclosure.json` (NASA's requested Blue Marble credit in full,
the night lights line, the synthetic voice line, the sources list, and the line that no agency reviewed or endorsed
the film).

## Not changed here

The contract. Requirement R-E5 already treats the end card's credits as credits, not as an agency speaking. The
platform's altered-or-synthetic-content label is the owner's decision (R-E3) and is not made by this file.
