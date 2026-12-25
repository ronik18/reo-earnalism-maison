# Rights first

Owner, 25 December 2026. Lesson LR-047. Ledger PI-0231.

**Never render with what is not cleared.** Before the first pixel or mix,
every file it reads (map, photograph, still, font, music, voice) has a row in `rights/assets.json` with
`commercial_use: "yes"`, its licence and the licence evidence, and so has everything it was made from. Run
`eav film-check --stage picture --rights rights/assets.json --input FILE ...` (again at `assembly`); a picture or
assembly stage check that names none FAILS. Name the outside files a render or mix reads (the film's own rendered
clips are covered by their inputs at render time). Every title render script calls `eav.rightsintake.require(rights, files)` first. Take originals from the agency's or
maker's own host (NASA, NOAA, ESA), never a mirror such as Wikimedia Commons, whose licence line is the uploader's
claim. "Unverified" is treated as forbidden: no preview, proof or test clip is made with it; choose a cleared
source at the planning stage. A derived file is no cleaner than its sources.
