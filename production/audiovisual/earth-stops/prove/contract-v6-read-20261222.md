# Independent read of the contract v6 draft (22 December 2026)
Reader: claude-sonnet-5-6; did not write the draft. Read-only apart from this file; no paid or network call.

## Verdict: CHANGE FIRST

1. **Only es15 must_show item 2 differs: PASS.** Own JSON diff of v5 and v6: that item, version 5 to 6, `frozen` removed
   (draft), `supersedes` replaced (its sha256 equals v5's frozen content hash), one note added. Every requirement, scene
   item, gate, scorecard figure, budget and rejection criterion is equal.
2. **Wording against the card proposed now: FAIL.** The proposed card is `shots-v7/shot-65.json` (sha256
   527af0d6b88dfed08b1ada36f9cb152900282534a056823c32bfa0965e9a5361; clip 5ee6810a...). The draft reads the old
   `shots/shot-65.json`. Its four quoted lines match the new card exactly, but the fifth line is there only as the
   fragment 'clouds estimated from a satellite composite', not word for word, and the text says the card lacks it.
   Looked at: frame 150 of 192 shows all five lines; the last frame (191) is black (the fade out), so it shows no text.

## Exact change

- es15 must_show item 2 becomes:
  "The end card 'Earnalism' with these credit lines, word for word: 'Maps: NASA Visible Earth and NASA Earth Observatory.', 'Views rendered by Earnalism. Synthetic narration. No NASA endorsement implied.', 'Image courtesy of the Earth Science and Remote Sensing Unit, NASA Johnson Space Center. Photograph ISS071-E-67117, 8 May 2024 (eol.jsc.nasa.gov).', 'Satellite composite, 4 January 2012: NASA/NOAA/GSFC/Suomi NPP/VIIRS/Norman Kuring.', 'Some clouds estimated from a satellite composite (NASA Blue Marble 2002; Reto Stöckli, Robert Simmon), modified by Earnalism.'"
  (The version 5 words stay inside the fifth line.)
- `make_contract_v6.py`: CARD = `docs/media-studio/render/vector/shots-v7/shot-65.json`; add `'clouds'` to the line keys;
  build NEW without the trailing "and the card also says" clause; keep `KEPT in n[2]`.
- Its docstring, the added note, the change record ("Proposed card change (not made)", "Missing: the cloud estimate",
  "the description says one fixed NASA map") are stale: card revision and `description-youtube-v2.md` now carry the line.

## Credits and disclosures: nothing lost (checked against `rights/assets.json` and description v2)

- Every `required_credits` entry is met: ISS (end card verbatim; description; shot 24 caption by R-E7), composite of
  shot 34 (end card verbatim; description; caption by R-E8), night lights (description only: the NOAA line is there).
- Leaving the card: Blue Marble general credit, "Earth at night ... via Wikimedia Commons", "rendered ... from satellite
  data". All true to drop: no row asks for an end-card placement of them, the sources are used on published NASA terms or
  a public-domain tag (no attribution-placement licence on file), and description v2 carries them; R-E1/R-E2 still apply.
  This is still fewer required card items than v5: say so plainly in the question to the owner.
- Cloud estimate: card and description v2 say estimated, source, authors, "modified by Earnalism"; no-endorsement is
  stated in both. Neither carries the rights row's proposed string verbatim ("... NASA GSFC BlueMarble2002 ... No NASA
  endorsement."; GSFC not named). The row marks it proposed, so not a freeze blocker; the rights owner should record the
  adopted wording there. The row stays HOLD.
## Also before adoption (not contract text)
`disclosure.json` `on_screen_end_card_v7` still lists four lines from the old spec. The new spec and `vector/rev8.py` were
untracked in git when read: commit them before the contract pins the spec's hash. Retest N-5 (faint push) stays open.
