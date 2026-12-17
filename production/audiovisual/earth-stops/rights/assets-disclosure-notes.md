# Asset and disclosure records, first draft: notes (17 Dec 2026, written 20:40Z)

Not legal advice, not a clearance. Records: `rights/assets.json` (schema eav.asset-rights/1) and `rights/disclosure.json`
(eav.disclosure/1). Reader's session: the pages below were fetched by this reader on 2026-12-17 between 20:36Z and 20:40Z
through the session proxy; nothing was bought or generated. Narration text is script v7.4; the selected takes are
`voice/takes-20261217/takes-v4.json`. This file is the `licence_evidence` of the NASA and font rows: it holds the words
quoted and the hash of each page as read (the page bytes themselves are not kept in the repository).

## 1. What I opened (quoted words at most 25 each)

NASA media usage page, https://www.nasa.gov/nasa-brand-center/images-and-media/ : HTTP 200, 319,375 bytes, sha256
`fb8b1f0f005021eb2f9d2a31707f0d0de0ed06ae8cda352c26559e3b0dbcf115`, "Page Last Updated: Oct 27, 2026". Governing words:
- "generally are not subject to copyright in the United States" (about content "used in the rendition of 3-dimensional models, such as texture maps").
- "NASA content used in a factual manner that does not imply endorsement may be used without needing explicit permission. NASA should be acknowledged as the source of the material."
- "If the NASA material is to be used for commercial purposes, including advertisements, it must not explicitly or implicitly convey NASA's endorsement of commercial goods or services."
- "The NASA Insignia, Logotype, identifiers, and imagery are not in the public domain."
- Third-party material is "marked identified as copyright protected with the name of the copyright holder."
The page speaks of United States copyright only. So every NASA row below carries `regions: ["US"]` and the other five
active regions stay HELD until a lawyer or the owner closes them. The earlier ledger (assets.md) recorded 319,095 bytes and a
different hash for this page on the same day: the page changes; the hash here is of the copy I read.

Blue Marble collection page (clouds, credit line), https://science.nasa.gov/earth/earth-observatory/the-blue-marble-true-color-global-imagery-at-1km-resolution/ :
HTTP 200, 332,225 bytes, sha256 `952bcb068de033a3c2f2b7850e1ebcb5749848e7f872ec1399f2cb68d173a06f`.
Credit line as recorded in assets.md section 0.1 (Reto Stöckli, Robert Simmon, MODIS groups, USGS, DMSP); I re-read the
page's credit block only through that ledger, not word by word again.

NASA Earth at night maps page, https://science.nasa.gov/earth/earth-observatory/earth-at-night/maps/ : HTTP 200, 323,882
bytes, sha256 `7d3ed7fcf928e49d14fd8dc95963e4183d665d2ae3789dbd5cfdea0b7ddbe1de`, "Last Updated: Dec 11, 2025". It lists 2012 and 2016
Black Marble colour and grayscale maps on NASA's own host.

Wikimedia Commons file page, https://commons.wikimedia.org/wiki/File:The_earth_at_night.jpg : HTTP 200, 88,600 bytes, sha256
`ec63f8a00025d5b146af9d9836c4284b996a7afd71631fdbbdaefa347309bd3b`. It says: "This file is in the public domain in the United States because it was solely created by NASA."
That is a wiki editors' statement, not NASA's, and it covers the United States only.

NASA image files re-fetched from assets.science.nasa.gov and hashed by me: the five files below. Bytes and sha256 equal the render
ledger's for all five, so those hashes in assets.json are mine, not copied.
`world.200401.3x5400x2700.jpg` 1,884,678 B; `world.200401.3x21600x10800.jpg` 23,716,627 B; `world.200406.3x21600x10800.jpg` 21,793,655 B;
`cloud_combined_2048.tif` 2,687,040 B; `land_ocean_ice_2048.tif` 2,714,554 B.

Inter font licence, the container's installed package `fonts-inter` 4.0+ds-1, file `/usr/share/doc/fonts-inter/copyright` (sha256
`781ffde332be9bdb6ccc527e6ccd6d6a586f3960c2d598b5580b8c7d1ae53d66`; "License: OFL-1.1 and Apache-2.0"; upstream https://github.com/rsms/inter). Words: "Permission is hereby granted, free of charge, to any person obtaining a copy of the Font Software, to use, study, copy, merge, embed, modify, redistribute, and sell modified and unmodified copies" and "may not be sold by itself". The six font file hashes equal those in render/vector/README.md.

## 2. What stays open and who can close it

| Item | Why open | Who |
|---|---|---|
| Narrator voice (Magellan, id CJlEMfhTiz6ruIfdcWB8) commercial use | The repository holds only the owner's statement (`skills/earnalism-audiovisual/references/voices-elevenlabs.json`: "owner to re-confirm for this voice") and the owner's later answer "Personal plan" about the drafting sessions. The provider's terms host (elevenlabs.io) was refused by the proxy on 17 Dec 20:37Z, twice. Not read. | Owner (plan and Voice Library terms for this voice), or a lawyer |
| ElevenLabs output model `eleven_v4` | Same terms; not read | Owner |
| Music | Not made. No music row and no `none_used.music`, so the music gate holds. Route paper: `sound/music-route-v1.md` | Root, then the owner for any licence/originality item |
| Sound effects | Cue sheets exist, nothing made or sourced. No row, no `none_used.sound` | Root |
| Night lights `night_lights.jpg` | A Commons copy, not a NASA-host file; the owner's rule is NASA sources only. NASA's own Black Marble 2012 file is listed on the maps page above and has not been fetched | Render lane (fetch the NASA-host copy and re-derive), then re-hash |
| Cloud layer | The 2048 map (about 20 km per pixel) is what is in use today. The finer 8192 file on eoimages.gsfc.nasa.gov was unreachable at record time (reset connections); a finer cloud source is under evaluation by the render lane. Row stays as is until a different file is actually used | Render lane |
| Render tools | Blender (bpy 5.3.1) and Manim 0.22.1 licences were not audited (render README, assets.md section 5); the older Shot A used DejaVu Sans. The render rows are therefore `unverified` | Root (read the licences) |
| Final renders | Four benchmark views are not accepted; the renders are not final, so their rows cannot carry a final hash | Render lane |
| NASA rows outside the US | The usage page speaks of United States copyright only | Lawyer or owner, per region |
| Third-party data in NASA's credit line (USGS, DMSP, MODIS groups) | The pages do not mark them copyright-protected; not checked beyond that | Lawyer |
| YouTube altered or synthetic content label | support.google.com was refused by the proxy; the page was not read. `platform_label` is left empty on purpose, so the gate holds | Owner or root with an allowed route to the page |
| On-screen end card (shot 65 in direction-manifest-v4.md) | Still reads "via Wikimedia Commons ... clouds estimated from a satellite composite"; round 6 uses NASA-host files and a real cloud map. `disclosure.json` carries the proposed line instead | Root (manifest amendment) |
| Script rights | Task A's record (`script-clearance.json`), not this one | Other worker |
| Evidence stability | `render/assets.md`, `render/README.md` and `render/vector/README.md` are being edited by another worker; rows that point at them will read as "changed since recorded" until that stops | Render lane |

Only the owner can close: the narrator voice's commercial-use right for his plan, any decision on regions outside the US, the music
and effects choices, and the release itself.

## 3. Dry result of the release gate (no decision written)

Run: `eav.releasegate.decide(..., write=False)` on a scratch copy of the title's records (nothing written; the script-clearance file
was the v1 snapshot another worker is replacing, so the script gates below are not this task's result). Verdict HOLD; all six regions HELD.
Row level: the five NASA source maps, the four NASA-derived maps and the six Inter font rows are PASS (each `commercial_use` yes, hash and licence evidence on file); `regions` is US for NASA rows, all-active for the fonts.

| Gate | Result | Why (this task's part) |
|---|---|---|
| prove.verdict | HOLD | no film registered (not this task) |
| script.facts / originality / ownership | HOLD | script-clearance.json (Task A, not this task) |
| assets.rights | HOLD | five rows `unverified`: night lights (Commons copy), derived night map, the two render rows (tool licences unaudited, renders not final), the voice model |
| voice.licence | HOLD | Magellan's commercial-use right under the owner's plan not read (provider terms host refused) |
| music.licence | HOLD | no music row, `none_used` silent on purpose (music not made) |
| sound.licence | HOLD | no sound row, `none_used` silent on purpose |
| narration.verification | HOLD | not this task (script hash and hearing) |
| regions.eligibility | HOLD | all six regions HELD: script legal release open, and every non-US region lacks the NASA rows' cover |
| disclosure.attribution | HOLD | one reason only: `platform_label` empty (YouTube's page not readable). Every asset credit line is in `description_credits`; the voice is declared synthetic. |

No gate is FAIL. Nothing here can become PASS without the owner's voice-terms answer, music and sound records, a NASA-host night-light file,
the render lane's final hashes, a platform-label reading, and Task A's script clearance.
