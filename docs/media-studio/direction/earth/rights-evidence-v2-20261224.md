# Earth, revision 2: evidence for the open rights rows, 24 December 2026

Gathered by a model agent. **Evidence only: not legal advice, not a rights clearance, not a review, not a PASS.** No row, value
or other file was changed. Nobody listened or watched. No paid call. Input: `production/audiovisual/earth-stops/rights/assets.json`
(uncommitted state, sha256 `bb0aaa25499e00af868df8ca225643bc8c58114c58bdc478e792b4f1aa345650`): 85 rows, 21 `yes`, 64 `unverified`.
Paths are under `production/audiovisual/earth-stops/` unless they start with `production/` or `docs/`.

## 0. Scope, and what R-E2 itself asks

* **58 open rows are used by revision 2** (by each row's `used_in`, `master-v17/inputs/` and the mix 6 records). Not an
  independent rebuild of the used graph.
* **Left out (6):** `night-lights-commons`, `derived-night-soft` (masters up to V14 only); `voice-narration-master-v5`
  (mix 6 takes its narration from master v7); `render-earth-plate-pl-14` (no accepted clip); `ai-still-ocean-first-image`
  (V13, V14 and `release/media/earth-short-2.mp4`); `logo-video-intro-portrait` (Shorts). The last two come back if those
  Shorts are released.
* **Contract v11 row R-E2 reads:** "Datasets used (topography, bathymetry, textures) carry licences permitting commercial
  use with the stated attribution." Read on its words, its open rows are those of groups 1 to 4 (**6 rows**). Voice, music,
  sound, script and logo (groups 7 to 11) hold the release gate, not this sentence. Which reading applies is the reviewer's.
* **"Worldwide":** none of the publisher sentences below says "worldwide" about the film's material. Where they state no
  territorial limit, this file says "not stated", not "yes".

| # | Group | Rows | Commercial use supported? | Worldwide? | Closes by |
|---|---|---|---|---|---|
| 1 | NASA night lights and two derived maps | 3 | yes | not stated | evidence, free |
| 2 | Sea-ice day map v2 | 1 | yes | not stated | evidence, free |
| 3 | 8192 cloud estimate | 1 | partly | not stated; Commons tag is US only | evidence or a free re-derivation |
| 4 | 2012 satellite composite | 1 | yes for factual or editorial use | not stated | evidence, free |
| 5 | Earnalism's Earth renders | 8 | yes on the inputs; tool texts partly read | not stated | evidence, free |
| 6 | Drawn diagrams | 1 | as group 5 | not stated | evidence, free, after the record is completed |
| 7 | AI narration | 18 | only if the plan was paid at generation | no limit stated | **owner fact** |
| 8 | Script | 1 | provider does not bar it; copyright unsettled | country by country | owner fact; legal opinion for ownership |
| 9 | AI music | 20 | licence silent on outputs | not stated | **legal opinion or owner's risk decision**; upload check |
| 10 | Sound made by own code | 2 | no third-party terms | n/a | evidence, free |
| 11 | Logo and logo animation | 2 | owner's own mark (attested for the logo) | n/a | **owner fact** for animation and lettering |

## Publisher pages used (read 2026-12-24 by this agent unless a date is given)

| Key | URL | Read | sha256 (start) |
|---|---|---|---|
| NASA-G | https://www.nasa.gov/nasa-brand-center/images-and-media/ | today, about 20:08 UTC (page says updated 27 October 2026); also snapshot of 18 December (`334560d5`) | today's read not hashed |
| NASA-E | https://science.nasa.gov/earth/faq/ | 20:08:34Z | `426a282e` |
| NASA-N | https://science.nasa.gov/earth/earth-observatory/night-lights-2012-map-79765/ | 20:08:34Z; earlier capture `bbccf37d` | `514c146d` |
| NASA-A | https://eol.jsc.nasa.gov/FAQ/default.htm | 20:08:34Z; recorded 18 December as `413348e0` (same size, hash differs today; sentence present) | `a490f89a` |
| NOAA-S | https://sos.noaa.gov/copyright/ | **not reachable today** (host refused); private snapshot written 2026-12-18T09:53:10Z, re-read today | `bd16519c` |
| NOAA-O | https://oceanservice.noaa.gov/disclaimer.html | about 20:08:50Z | `df2867bd` |

**NASA-G:** NASA content "generally are not subject to copyright in the United States." "NASA content used in a factual manner
that does not imply endorsement may be used without needing explicit permission." "NASA should be acknowledged as the source of
the material." Commercial use "must not explicitly or implicitly convey NASA’s endorsement of commercial goods or services."

**NASA-E:** "Most materials published under science.nasa.gov/earth, including images, are freely available for re-publication or
re-use, including commercial purposes, except for where copyright is indicated."

## 1. NASA night lights (3 rows)

`nasa-night-lights-2012-13500`, `derived-night-soft-v15`, `derived-night-3840-v15`.

* **Terms:** NASA-G and NASA-E. The record page (NASA-N) is under `science.nasa.gov/earth`; its printed credit is "NASA Earth
  Observatory image by Robert Simmon, using Suomi NPP VIIRS data provided courtesy of Chris Elvidge (NOAA National Geophysical
  Data Center )." No copyright mark was found in the page text.
* **Supports:** commercial yes, with no endorsement implied. Worldwide not stated.
* **Missing:** a named non-maker review binding NASA-E and NASA-N to the rows; the rows' own scope record.
* **Attribution gap (R-E2 also needs the credit applied):** `release/description-youtube-v7.md` and the rows'
  `required_credits` carry a shortened line without the two names. The revision 2 end card carries the full line. Put the full
  line in the next description.
* **Closes by:** evidence, free.

## 2. Sea-ice day map v2 (1 row)

`derived-day-8192-jun-ice-v2`.

* **Terms:** NASA-G and NASA-E for its sources (`derived-day-8192-jun`, `nasa-ice-2048`, `derived-water-mask`).
* **Supports:** commercial yes. The sibling `derived-day-8192-jun-ice`, from the same three source rows, is already `yes`; the
  v2 row's own open note leaves the value to the reviewer. Codex's conditions read of 18 December (branch
  `codex/earth-support-20261217`, `nasa-seaice-published-conditions-20261218.json`) states no territorial limit.
* **Missing:** the reviewer's decision; derivation receipt in the gate's form.
* **Closes by:** evidence, free.

## 3. 8192 cloud estimate (1 row)

`derived-cloud-estimate-8192` (shot 07).

* **Sources on the row:** two NASA-host TIFFs (`land_ocean_ice_2048.tif`, `cloud_combined_2048.tif`) and a Wikimedia Commons
  JPEG, `File:Land_ocean_ice_cloud_hires.jpg` (`oldid=1273566804`), whose page asserts public domain for the United States only.
* **Terms:** NASA-G, NASA-E. Today
  https://science.nasa.gov/earth/earth-observatory/the-blue-marble-true-color-global-imagery-at-1km-resolution/ (20:09:47Z,
  `827c2189`) was found to serve a 2048 px `land_ocean_ice_cloud_2048.jpg` of the same composite from NASA's own host.
* **Supports:** the NASA inputs, yes. The Commons bytes are **not shown identical** to any NASA file, so partly.
* **Missing:** identity of the Commons JPEG to a NASA-published file (or a re-derivation from NASA-host bytes); the generating
  script in the repository; a receipt (the 22 December rerun differs in 52 pixels by one level).
* **Closes by:** evidence, free. A larger NASA-host file would have to be found or shot 07 re-derived, which is production work
  and may lose detail.

## 4. 2012 satellite composite (1 row)

`nasa-bm2012-west-8000` (shot 34).

* **Terms:** NASA-G; credit on the source page (NASA snapshot `072f3564`, read 2026-12-18T10:07:56Z):
  "Image Credit: NASA / NOAA / GSFC / Suomi NPP / VIIRS / Norman Kuring". NOAA-S: "In general, digital media created by NOAA
  is not copyrighted" and "Digital media created by NOAA can be used for educational or informational purposes"; "Please
  acknowledge NOAA as the source of any used digital media, if not otherwise noted"; it may not be used "to state or imply the
  endorsement by NOAA or by any NOAA employee of a commercial product, service or activity". NOAA-O: "The seals, initials, and
  agency identification can not be used without the written permission of the agency."
* **Also on file:** Codex's assessment of 18 December (commit `627bed21`,
  `nasa-suomi2012-whole-disc-conditions-20261218.json`): "CONDITIONS_READ_NO_TERRITORIAL_LIMIT_STATED; NOT_A_CLEARANCE".
* **Supports:** commercial yes for factual or editorial use with no endorsement. NOAA's sentence names educational and
  informational purposes, not commercial. Worldwide not stated.
* **Missing:** the row's scope record is an empty HOLD shell ("no published-conditions record for this image is on file")
  although the 18 December record exists on another branch; that record did not hash the image bytes itself; named review.
* **Closes by:** evidence, free. The NOAA-O "agency identification" sentence against a plain credit is a lawyer's point, rated
  very low in `docs/media-studio/direction/earth/legal-research-20261224.md`.

## 5. Earnalism's Earth renders (8 rows)

`render-earth-views`, `render-earth-plate-pl-09-v15`, `render-earth-plate-pl-10-v15`, `render-earth-plate-pl-06b`,
`render-earth-plate-pl-15`, `render-earth-plate-pl-16`, `render-earth-plate-pl-17`, `render-earth-still-ocean-glimpse`.

* **Terms, inputs:** the NASA rows (NASA-G, NASA-E). **Tools:** `rights/tool-licences.md` (17 December): GPL-3 section 2, "The
  output from running a covered work is covered by this License only if the output, given its content, constitutes a covered
  work." Blender's `COPYING` (read today from https://raw.githubusercontent.com/blender/blender/main/COPYING): "Blender uses the
  GNU General Public License, which describes the rights to distribute or change the code."
* **Supports:** no condition on the pictures was found in any licence text read. Worldwide: not stated.
* **Missing:** Blender's own FAQ on output (`www.blender.org` not reachable today); the AgX colour files' licence
  (`ocio-license.txt`; not found at the one GitHub path tried); patent terms for H.264 and AAC not read; reviews.
* **Record defect to fix first:** `render-earth-views` still lists `derived-night-soft` (the Commons copy) as a dependency,
  although V15 and later use `derived-night-soft-v15`. A gate that walks dependencies will pull the US-only Commons rows back
  into revision 2.
* **Closes by:** evidence, free.

## 6. Drawn diagrams (1 row)

`render-vector-diagrams`.

* **Terms:** `rights/tool-licences.md` (Manim MIT, numpy BSD, Pillow MIT-CMU, ffmpeg and x264 GPL; same GPL reading as group
  5). Fonts are OFL-1.1 rows already `yes`.
* **Supports:** as group 5.
* **Missing:** the row lists only fonts as dependencies and was audited before revision 2's lit Blender props (hand-off D03:
  "built from primitives; no photograph, no generator") and before diagram shots carried the small NASA night-side globe. Add
  the tool and the map dependencies, then review.
* **Closes by:** evidence, free.

## 7. AI narration (18 rows)

`p01-t01`, `p02-t01`, `p03-t02`, `p04-t02`, `p05-t01`, `p06-t03`, `p07-t03`, `p08-t05`, `p09-t02`, `p10-t01`, `p11-t01`,
`p12-t02`, `p08-s44-t01`, `p12-s71-t02`, `p08-t07`, `p12-t04`, `voice-narration-master-v7`, `model-elevenlabs-v4`.

* **Terms:** https://elevenlabs.io/terms-of-use (non-EEA, "Last Updated: 09 October 2026"; recorded 2026-12-24T05:18Z in
  `rights/pages/`, re-read about 20:08Z): "if you access or use our Services free of charge (such a user, a “Free User”), you
  may only use the Services for non-commercial purposes"; "if you access or use our Services through a paid subscription plan
  (such a user, a “Paid User”), you may use the Services for commercial purposes"; "Except as expressly set forth herein, as
  between you and ElevenLabs, you retain all rights in and to your Output." The terms also bind "Any other terms and
  conditions disclosed within the Services, such as restrictions relating to use of a User Voice Model".
* **Supports:** commercial use **only if** the account was a paid plan when each take was made (17, 18 and 22 December). The
  sentences quoted state no territorial limit. EEA, Swiss and UK residents have other terms.
* **Missing:** (a) the plan at generation: the account was read as an active paid annual plan on 18 December 04:43Z and 23
  December (`rights/voice-entitlement-check-*.json`), and the first take predates both reads; (b) the library voice owner's
  conditions, shown only in the signed-in service; (c) the Voice Library Addendum on file is dated 21 December, after the 17
  and 18 December takes; the version then in force was not read.
* **Closes by:** **owner facts.**
  * "Please send the ElevenLabs invoice or billing history showing the paid subscription was active without a break from before
    17 December 2026 07:57 UTC to the end of 22 December 2026."
  * "Please send a screenshot of the conditions (notice period, custom terms, use restrictions) on the voice 'Magellan - Deep
    Documentary Narrator' in your ElevenLabs account."

## 8. Script (1 row)

`script-earth-stops-v7.7`.

* **Terms:** https://www.anthropic.com/legal/consumer-terms (re-read today 20:08:34Z, `4773bb80`; recorded 17 December as
  "Effective Oct 8, 2025" in `rights/script-clearance-v1.md` section 6): "we assign to you all of our right, title, and
  interest—if any—in Outputs." Commercial Terms, same record (17 December, not re-read): "Anthropic hereby assigns to Customer
  its right, title and interest (if any) in and to Outputs."
* **Supports:** the provider claims no right and, in the text read, does not bar commercial use of outputs. It does not promise
  that any right exists. Copyright in machine-drafted text is unsettled and differs by country.
* **Missing:** which account terms applied; which models drafted which sentences; the originality comparison with popular
  treatments (free research).
* **Closes by:** owner fact plus free evidence; ownership or enforceability only by **legal opinion**, which a publication that
  claims no exclusive copyright may not need.
  * "Did any script-drafting session use an API key or the Anthropic console instead of your personal plan, and did another
    provider's model (for example through Codex or ChatGPT) draft any sentence of the script?"

## 9. AI music (20 rows)

`model-ace-step-v1-3.5b`; `music-ace-step-` followed by `still-drone`, `dry-drone`, `round-drone`, `cold-drone`, `deep-drone`,
`tide-drone`, `warm-drone`, `still-solo`, `dry-phrase`, `dry-solo`, `round-solo`, `cold-phrase`, `deep-solo`, `tide-phrase`,
`round-phrase`, `cold-solo`, `warm-solo`, `warm-phrase`; `derived-mix3-music-bed`.

* **Terms:** model card at revision `82cd0d7b`
  (https://huggingface.co/ACE-Step/ACE-Step-v1-3.5B; re-read today 20:08:34Z through `ACE-Music/`, bytes equal to the copy in
  `rights/licences/`, `b5674b0c`): "License: Apache 2.0"; "Verify originality of generated works"; "Disclose AI involvement";
  out of scope includes "Misrepresenting AI-generated music as human-created". Apache 2.0 section 2 grants a "worldwide,
  non-exclusive, no-charge, royalty-free, irrevocable copyright license" in **the Work** (the model and code), not in outputs.
* **Supports:** nothing read forbids commercial use of outputs; **no sentence grants or addresses it**. The row records that no
  training-corpus list or training-rights warranty was found.
* **Missing:** a basis for the outputs; a similarity or Content ID check (none run); monetisation assessment; reviews.
* **Closes by:** not by more reading of these pages. **Legal opinion**, or the owner's own acceptance of the stated risk (not a
  clearance), plus a free check:
  * "Do you accept publishing AI music whose model licence says nothing about its outputs, or do you want a lawyer's view (or
    the score replaced by own-code music)?"
  * "When the release file exists, will you upload it as Private in YouTube Studio and send the Checks result?"

## 10. Sound made by Earnalism's own code (2 rows)

`sound-code-accents-mix6`, `sound-synth-end-buttons`.

* **Terms:** no third-party terms apply on the record. Accents: numpy synthesis with seeded noise, no model or sample;
  `sound/mix6/build_mix6.py` hashes today to `f343ab7d…`, equal to the build script in `sound/mix6/mix6-record.json`. End
  buttons: synthesised in `skills/earnalism-audiovisual/software/scripts/end_sequence.py` (function `sfx`; today
  `4141250b…`).
* **Supports:** commercial and any territory, subject to review.
* **Missing:** the end-button row does not cite its script or its hash (nor that this is the version that built v8); the accents
  stem is not stored; a rebuild check and named review; no Content ID check.
* **Closes by:** evidence, free.

## 11. Logo and logo animation (2 rows)

`logo-earnalism-lockup`, `logo-video-intro-landscape`.

* **Terms:** Earnalism's own; no publisher page. Owner's words, 24 December (`docs/media-studio/OWNER_AMENDMENTS_20261223.md`
  section BS): "Earnalism logo was designed by me." Animation: repository source
  `skills/earnalism-video/software/brand_sting/`; its sound record says `"original_synthesis": true`,
  `"third_party_samples": []`. A search of five of its `.tsx` sources found no font reference (not a full audit).
* **Supports:** owner's authorship of the logo, by attestation. It does not cover fonts in the lettering or the animation. No
  trade mark record is on file.
* **Closes by:** **owner fact**, then review.
  * "Which fonts or tools made the wordmark and tagline lettering in your logo, and is the logo animation (picture and sound)
    Earnalism's own work with nothing bought or downloaded in it?"

## What no free step settles

Worldwide use of US government material outside the United States (the NASA sentence speaks of US copyright), the music
outputs' standing, and ownership of the machine-drafted script are questions for a qualified lawyer if the gate requires a
positive answer. This file does not say they are safe.
