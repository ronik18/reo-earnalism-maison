# Earth film, version 5: rights, IP and compliance clearance (25 December 2026)

Reviewer: an AI model subagent (Claude Sonnet 5.6) that made none of the film. Not a lawyer. The owner has told the assembler to take legal judgement calls as Earnalism's legal adviser; the dispositions below are an AI's risk judgements under that instruction. They are not legal advice, not a lawyer's opinion and not a worldwide guarantee. Facts are not waived by them.

Subject: `production/audiovisual/earth-stops/master-v20/media/private-master-v20.mp4`, sha256 `199c8c2a65e08283872dcf7e4be2c1a9704a85ade8ca7ce71ec410c876642551` (from the build's check record; this reviewer did not watch or hear it). Edit list sha256 `4dd833092512ee6a1abc658f956365db141eab19a5910f791edb9415d5bc48bf`: all 65 clips match it.

## Verdict

- **Rights and licences of what is in the long film: PASS** on the terms below. No input was found without a traceable source or licence, so nothing has to be replaced in the master.
- **Publication today: HOLD** until the mitigation list's items 1 to 3 are done and the private upload's Checks are read.
- **Shorts, thumbnails, covers, poster on disk: FAIL** (older cuts; do not upload them).
- **eav release gate: HOLD on all eleven gates** (record filing, narration record, contract evidence). Not changed by the dispositions here.

## Mitigation list (apply in this order)

| # | Disposition | Exact change | Who |
|---|---|---|---|
| 1 | MITIGATE | Do not upload `release/media/thumb-*.jpg`, `cover-short-*.jpg` or the poster: `release/make_thumbnails.py` reads master V14. Point `MASTER` at master-v20, re-run, look at the pictures. | assembler |
| 2 | MITIGATE | Do not post `release/media/earth-short-1.mp4` or `-2.mp4` (V14 cuts: Commons night lights; short 2 also an AI picture). Cut again from master-v20 with `release/cut_shorts_v20.py`, then pin file and hashes in the four Short and Reel records. | assembler |
| 3 | MITIGATE | Upload Private first; read YouTube's Checks. Any music or picture claim: replace the claimed stem or picture before Public. | ChatGPT or owner (platform) |
| 4 | MITIGATE | `release/synthetic-disclosure-v9.md`: "For private master V15" to "For version 5 (master-v20)". Re-pin `youtube-film.json` to the hash above. In `release/upload-sheet-v3.md` delete "(the rows of the two Commons-derived maps are still demanded as credits)". | assembler |
| 5 | MITIGATE (accuracy, not law) | Re-make `voice/narration-verification.json` against script v7.7 and the V20 narration (it names v7.5); add the authorised Gemini audio result. Until a hearing is recorded, the verdict says the sound was judged by nobody. | assembler |
| 6 | MITIGATE (records) | For the gate: register an asset-rights review per row, clear row `open` and `HOLD` sub-statuses only where the evidence supports it, write the missing publication contract. | release preparer and independent reviewer |
| 7 | ACCEPT, condition | No paid advertising creative built on NASA or NOAA names or pictures; no NASA insignia anywhere; keep every credit and "No agency listed here reviewed or endorsed this film." | standing |

Keep as written: "Clouds: fixed maps, one estimated" and "Modified cloud-cover estimate by Earnalism". The globe cover is an estimate made by code from NASA's cloud composite, so the statement is true and records the modification.

## Dispositions for items held only for a judgement

| Item | Disposition | Terms read and why |
|---|---|---|
| NASA pictures outside the US and on worldwide platforms | ACCEPT | NASA media guidelines, read today: content is "generally ... not subject to copyright in the United States"; "NASA content used in a factual manner that does not imply endorsement may be used without needing explicit permission. NASA should be acknowledged as the source". The page is silent on foreign copyright; the film is factual, credited and non-endorsing, so the risk is small. |
| NOAA named in credits | ACCEPT | National Ocean Service disclaimer (oceanservice.noaa.gov, read today): "The seals, initials, and agency identification can not be used without the written permission of the agency." The film names NOAA only inside the source's own requested credit, with no seal and a non-endorsement line. The clause is broad; the risk is small, not nil. |
| Script: right to publish and earn | ACCEPT | Anthropic consumer terms, read today: "we assign to you all of our right, title, and interest—if any—in Outputs". Owner's commissioning and API statement: section CJ. No release text claims exclusive copyright. |
| Script: whether copyright subsists | CANNOT BE DECIDED | Unsettled law. It limits enforcement against copiers, not permission to publish. Claim nothing exclusive. |
| Script: likeness to popular treatments | ACCEPT residual; comparison CANNOT BE DECIDED here | Search results below. The Esri article returned HTTP 403, so no full comparison. |
| Narration voice terms | ACCEPT | ElevenLabs Terms, read today: paid users "may use the Services for commercial purposes"; "you retain all rights in and to your Output". Voice Library addendum: outputs made before the end of a voice's notice period "remain available for use thereafter". Paid subscription: owner's statement (CJ). Not read: this voice's own card conditions; plan at each take not recorded. |
| Music (AI, ACE-Step) | ACCEPT, with item 3 | ACE-Step repository LICENSE read today: Apache 2.0. Declared as AI-generated; owner accepted ordinary residual risk (CJ). No training-data warranty. Content ID outcome CANNOT BE DECIDED before the upload. |
| Code-made sounds | ACCEPT | Repository code, fixed seed, no recording or model. |
| Tool licences unread (Blender FAQ, AgX, OpenImageDenoise, cairo) | ACCEPT | No condition on output was found in the earlier read; tool code is not distributed. `www.blender.org` is outside the allowed network. H.264/AAC patent position: CANNOT BE DECIDED from files. |
| Plate PL-7 r13 (shots 23, 56) without its own ledger row | ACCEPT | Shot file names NASA maps only, night lights off; covered by `render-earth-views`; hash recorded in the hand-off. |
| Remotion (logo animation) | ACCEPT | LICENSE.md v4.0.539 re-read: free up to 3 employees; owner's statement (CK) is within it. |

## Inputs

| Input or family | Source and licence | Evidence | Result |
|---|---|---|---|
| Plates PL-3, 4, 5, 12, 15, 16, PL-1, PL-7, moving layers MV-1 to 3 | Repository renderer; NASA host maps (public-domain terms above) | Clip records to plate, shot file and map rows; MV-2 and MV-3 tar manifests list the NASA cloud map and no Commons map. MV-1 pins its shot file only. | PASS |
| Plates PL-9, PL-10 (night side) | NASA Earth Observatory night lights 2012 (NASA host); Simmon, Elvidge credit | Plate records; on card and in description | PASS |
| Shot 24 photograph | NASA JSC ESRS, ISS071-E-67117 | Source file record; caption on screen; no identifiable person | PASS |
| Shot 34 composite | NASA/NOAA/GSFC/Suomi NPP/VIIRS/Norman Kuring | Source file record; caption on screen | PASS |
| Diagram shots, sprites, figures, vehicles | Own code | Specs and code; contact sheets viewed: no identifiable person, third-party trademark or insignia | PASS |
| Small globe in 16 diagram shots | NASA-derived day, cloud-cover and water inputs | See below | PASS |
| Shot 65 card and end sequence | Own layout; logo video; glimpse is a repository render captioned "Picture from the next film"; subscribe graphics drawn in own SVG | End-sequence record and templates | PASS |
| Logo lockup, emblem, logo video (landscape) | Owner attests design (CJ); own sound synthesis | Ledger rows | PASS |
| Logo video (portrait, Shorts only) | Same source and sound | File hash equals manifest; source loads no font or third-party asset; frames viewed. Ledger row updated today. | PASS |
| Fonts (Inter, Marcellus, Cormorant, DM Sans, Noto Serif Bengali) | SIL OFL | Ledger rows | PASS |
| Narration master V7 and its 12 takes | ElevenLabs synthetic voice | Ledger rows; file hash matches | PASS (terms above) |
| Music stems (18) and mix 7; tick, whoosh | ACE-Step Apache 2.0; own code | Ledger rows, mix records | PASS, platform check open |
| Script v7.7 | AI-assisted, owner-commissioned | Above | PASS to publish; no exclusivity claim |

### The 16 small-globe shots

Free of `commons-land-shallow-topo-3840` and `derived-cloud-map-3840-diagrams`:

- 17, 28, 33, 44, 48, 51, 60, 62: the driver version named by hash in the clip record is in git and refuses, or guards against, a non-NASA map.
- 10, 11, 12, 21, 22, 25, 32, 47: that driver version is not in git. One frame of each was re-rendered today with the current NASA-only driver: mean difference from the clip 1.4 to 1.6 of 255, worst 16x16 block 9.5 or less (encoding noise). One frame per shot, not every frame.

Other named rows: `night-lights-commons`, `derived-night-soft`, `ai-still-ocean-first-image`, `render-earth-plate-pl-14` and `voice-narration-master-v5` are in no V20 input chain. `derived-cloud-estimate-8192`: its bytes and file names appear in no V20 clip record. Master narration V5 is not used; 10 of its takes are reused inside V7 and those take rows are marked cleared.

## Obligations

| Obligation | Finding |
|---|---|
| Credits in description | `check_package_v9` passes after today's ledger change. |
| Credits on screen | Card carries NASA maps, night lights (Simmon, Elvidge/NOAA), ISS photograph, 2012 composite, cloud estimate (Stöckli, Simmon), synthetic narration, no endorsement. |
| Credits in Short and Reel text | Corrected today. |
| False statements | Removed from Short and Reel text (Commons copy; AI next-film picture). Stale internal label: item 4. |
| NASA guidelines | No insignia seen; no endorsement implied. |
| Made for kids / altered or synthetic | `false` / Yes in the metadata; answer the same at upload. |
| Narration and music disclosure | Stated in the description. |

## Script search (free web search, not proof of originality or ownership)

Sentences searched: "Three cases, not a forecast ..."; "Stand on the equator you are moving east at about 1,674 kilometres an hour"; "spin cannot simply vanish: the air, the sea and the core would still carry theirs"; "If nothing at all were left spinning, the Sun would rise in the west almost everywhere ..."; "That is a picture of a planet heated as ours is today ...". No identical sentence was shown; the speed figure is a common fact.

## Fact closed today

Script sentence on day length (S73, added clause, rows F-44, A2.22), read independently from the USNO file `finals2000A.all`: annual mean excess length of day was 1.255 ms in 2015 and below zero each year 2020 to 2025 (-0.004, -0.179, -0.249, -0.078, -0.102, -0.077 ms). SUPPORTED. This is not the R-A7 read of the whole narration.

## The eleven gates of 24 December, for version 5

Run without writing on master-v20 today: all eleven HOLD. The writing run stops because evidence includes media `.tar` files over 32 MiB under the title root (MV-2 archives); nothing was moved, deleted or changed in the gate.

| Gate | State for version 5 | Smallest closing step | Owner or outside party only? |
|---|---|---|---|
| prove.verdict | Open | Finish the independent whole-film review and record the mandatory rows under the current contract | No |
| script.facts | Open; S46, S73 now read | Independent read of the whole final narration (R-A7) and the R-A5 sections; record it | No |
| script.originality | Open | Record the dispositions above; compare with popular treatments from a host that opens them | No |
| script.ownership | Judgement closed by CJ and ACCEPT above; record still open | File the statement and the terms as evidence; subsistence stays undecided | No |
| assets.rights | Open | Item 6 | No |
| voice.licence | Terms closed by CJ and ACCEPT; record open | Item 6 | No (card conditions: owner's account view, optional) |
| music.licence | Open | Item 3, then item 6 | Upload Checks: platform |
| sound.licence | Open | Item 6 | No |
| narration.verification | Open | Item 5; CB, CC, CP and CR replace a person's hearing with the authorised review | No |
| regions.eligibility | Judgements closed by ACCEPT above; record open | File these dispositions; write the publication contract | No |
| disclosure.attribution | Commons credit demands removed today; draft wording and publication contract open | Finalise `rights/disclosure.json` and write the contract | No |

Owner words relied on: CJ, CK (rights facts, headcount), CB, CC (no person in the review loop), BW (only required disclosures), BQ (label). None of them accepts the film or replaces a platform's answer.

## Changes made by this review

- `release/metadata/youtube-short-1.json`, `youtube-short-2.json`, `instagram-reel-1.json`, `instagram-reel-2.json`: removed ", copy via Wikimedia Commons"; added the Simmon/Elvidge night-lights credit; removed "The closing next-film picture is an AI image." (and reel 2's "AI image in the preview"); added `rights_note`. File and hash fields still name the older cuts.
- `rights/assets.json`: two Commons-derived rows marked not used in version 5, attribution moved to their history; portrait logo video row reviewed, `commercial_use` yes for the six website regions.

`release/description-youtube-v9.md` was not changed.
