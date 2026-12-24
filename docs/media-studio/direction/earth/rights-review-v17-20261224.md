# Earth, revision 2: independent rights review, 24 December 2026

By an automated independent model reviewer that made none of the assets and gathered none of the evidence. **Not the owner,
not a lawyer, not legal advice, not a worldwide clearance, not a release decision.** Nothing was listened to or watched.
No paid call. Owner direction applied: `OWNER_AMENDMENTS_20261223.md` section CJ (proportionate, evidence-based; no absolute
guarantees). Only `rights/assets.json` and this file were changed. Paths are under `production/audiovisual/earth-stops/`.

## Verdicts, contract v11

| Row | Verdict | Reason |
|---|---|---|
| R-E1 (ledger complete, zero blank rows) | **PASS**, with two limits | All 85 rows now have a licence, a source or generator and a date (checked by script). Limits: (1) I filled some generator and date fields myself (`ledger_generator`, `ledger_date`, two `generating_script`), several dates being the date the row was recorded, so a second reader should confirm them; (2) completeness rests on the earlier list of used rows and my spot checks (end sequence sources, mix 6 stems and effects), not on an independent rebuild of the used graph. The v8 end sequence record also lists a Noto Serif Bengali font file with no row; the code draws Bengali text only for Bengali films. |
| R-E2 (datasets: commercial use and attribution) | **NOT SHOWN** | One dataset left open: `derived-cloud-estimate-8192`, used in shot 07. Its NASA inputs are supported; its Wikimedia Commons JPEG input asserts public domain for the United States only and is not shown identical to a NASA-published file. Every other dataset row is `yes` and its credit is in `release/description-youtube-v8.md`. Nothing found shows a prohibition, so this is not a FAIL. |
| R-E3 (synthetic voice; disclosure decision logged) | **PASS** | `decisions.jsonl` 2026-12-24T05:45Z records the owner's decision (label ON); the policy text is quoted in the 16:50Z row, and `rights/pages/youtube-genai-disclosure-excerpt-20261224.txt` (fetched 05:18Z) holds it. The label is not yet applied to any upload. |

## Release gate (`eav.releasegate.decide`, no file written)

Run on `master-v15/media/private-master-v15.mp4` (the newest private master present; no revision 2 master was on disk).
Before and after: **HOLD**, all eleven gates HOLD, six regions HELD. `release/check_package_v8.py`: passed (run after only; it
does not read this ledger).

This review does not clear the gate and could not: no registered `asset_rights` or three-review records exist for these rows
(I was limited to the ledger and this file), and `content_id` and `monetisation` are unfilled. `music.licence` shows more open
lines after (519 to 596) because the reviewed-basis route now lists what it still needs. The verbatim owner quotes contain
words (conditions, "not") that the gate's scan would refuse under a future PASS; a records maker must handle that without
altering the quotes' meaning.

## Row decisions

| Rows | `commercial_use` | Regions (IN, US, GB, SG, PH, TH) | Basis, or what closes it |
|---|---|---|---|
| Night lights: NASA-host file and two derived maps (3) | yes | set | NASA terms, below |
| Sea-ice day map v2 | yes | set | Same inputs as the sibling row already `yes` |
| 2012 composite (shot 34) | yes, factual documentary use | set | NASA and NOAA terms, below. Its `rights_scope` shell is still unfilled; fill it before release (R-E8 also asks) |
| Earth renders (8, including `render-earth-views`) and vector diagrams | yes | set | NASA inputs; GPL output reading. `render-earth-views` no longer depends on the Commons night map (old list kept in the row) |
| Voice: 16 takes, narration master v7, model | yes (judgement on balance) | set | Below |
| Accents, end buttons (own code) | yes | set | No third-party term. The end-button row now names end sequence v8 and the script hash in its record (old hash kept) |
| Logo lockup | yes | set | Owner's statement; no contrary record |
| Script | yes | **not set** | Factual verification and originality are HOLD |
| Music: model, 18 stems, bed | yes (bounded basis) | **not set** | Originality check not run |
| `logo-video-intro-landscape` | **unverified** | not set | Remotion eligibility (below) |
| `derived-cloud-estimate-8192` | **unverified** | not set | Re-derive from NASA-host bytes, prove byte identity to a NASA file, or use a shot 07 built without it |
| Unused: Commons night maps (2), narration master v5, plate PL-14, FLUX still, portrait logo | unchanged | unchanged | Not used by revision 2; the portrait logo and FLUX still come back if those Shorts are released |

Regions rest on published terms that **state no territorial limit**. That is not a finding of worldwide public domain or
of copyright status in any country. Previous values are kept in each row's `review_history`.

## Owner statements against the records

No record read contradicts any of them.

* **Voice.** Creator, active on the reads of 18 and 23 December (and a 24 December read reported to me). No per-take
  plan record. The repository's own ledger note before the first take on 17 December shows December usage already far above a
  free allowance. Paid status at generation is therefore an **inference**, which I accept. The library card ("2 years
  notice", no other condition) was reported to me; I did not view the screenshot.
* **Script and other providers.** No record shows Codex, Gemini or ChatGPT proposing a narration sentence. The 22 December
  "Reviewer's line" (field, S46) and the day-length line (S73) were worded by a Claude worker
  (`science-corrections-review-20261222.md`, commit trailer), but **after suggestions in an outside packet** (`science.md`,
  `Earth-pickups.csv`) whose author is not recorded. The drafting tool of wording that arrived inside owner messages (for
  example "partly", and the passage 8 sentence) is not recorded either. Which model wrote each script sentence and whether any
  session used an API key are unknown to the repository. If the owner knows the packet was made by another provider's tool,
  that should be recorded and that provider's output terms read.
* **Logo and animation.** The logo PNG carries no metadata naming a generator. Lettering font not identified: the film uses a
  picture of the mark, not font software, and I found no licence condition that this triggers. No trade mark record; none
  claimed. The animation's sound record says original synthesis, no third-party samples; no font reference in its source.

## One condition found that was not on file: Remotion

The logo animation is rendered with Remotion 4.0.539. Its licence
(https://raw.githubusercontent.com/remotion-dev/remotion/main/LICENSE.md, read 24 December) gives a free licence to "an
individual" and to "a for-profit organization with up to 3 employees", for commercial videos too; others need a company
licence. No record states Earnalism's headcount. **Closes with one owner line: "Earnalism has three or fewer employees."**
If it has more, a company licence is a concrete impediment to the end sequence.

## AI music: documented basis, originality, disclosure

* Model card at revision `82cd0d7b` (copy in `rights/licences/`): "License: Apache 2.0"; "Verify originality of generated
  works"; "Disclose AI involvement"; out of scope includes "Misrepresenting AI-generated music as human-created".
* Publisher README (https://raw.githubusercontent.com/ace-step/ACE-Step/main/README.md, read 24 December): "This project is
  licensed under Apache License 2.0"; "ACE-Step enables original music generation across diverse genres, with applications in
  creative production"; "we encourage users to verify the originality of generated works, clearly disclose AI involvement";
  it names "potential risks such as unintentional copyright infringement due to stylistic similarity".
* Basis: Apache 2.0 places no condition on outputs and grants nothing over them; no sentence read restricts commercial use of
  outputs. No training-data warranty was found. No ownership or exclusivity is claimed. This is the ordinary residual risk the
  owner said they accept; I found **no concrete legal impediment**.
* The owner's conditions are not all met yet: **no originality check has been run**. At no cost: upload as Private and read
  YouTube's Checks. That checks YouTube's reference library only; it is not proof of originality and not an Instagram check.
* Disclosure: description says "Music: AI-generated."; label decision ON.

## Published terms relied on for NASA and NOAA

Quoted from the captures named in `rights-evidence-v2-20261224.md`, which the maker of this review did not re-fetch.

* https://www.nasa.gov/nasa-brand-center/images-and-media/: "NASA content used in a factual manner that does not imply
  endorsement may be used without needing explicit permission." "NASA should be acknowledged as the source of the material."
  NASA content "generally are not subject to copyright in the United States."
* https://science.nasa.gov/earth/faq/: "Most materials published under science.nasa.gov/earth, including images, are freely
  available for re-publication or re-use, including commercial purposes, except for where copyright is indicated."
* https://sos.noaa.gov/copyright/: "In general, digital media created by NOAA is not copyrighted"; "can be used for
  educational or informational purposes"; no use "to state or imply the endorsement by NOAA". https://oceanservice.noaa.gov/disclaimer.html:
  "The seals, initials, and agency identification can not be used without the written permission of the agency." The film's
  plain credit is attribution, not a seal or endorsement; this reading is mine, not a lawyer's.
* Script provider (https://www.anthropic.com/legal/consumer-terms, "Effective Oct 8, 2025", read 24 December): "we assign to
  you all of our right, title, and interest—if any—in Outputs"; the only "non-commercial" sentence concerns evaluation use.
* ElevenLabs (excerpt in `rights/pages/`): a "Paid User" "may use the Services for commercial purposes".

Both provider readings assume the account holder is outside the EEA, the UK and Switzerland; residency is not on record.

## Noticed outside my files

`rights/disclosure.json` still describes master V15's next-film preview as this film's shot 64; end sequence v8 shows the
next film's ocean picture. It needs correcting before the disclosure gate can be reviewed. Blender's own pages could not be
reached (`www.blender.org` is outside this session's network settings).

## Addendum, 24 December 2026 (about 20:42 UTC): headcount answered

The owner stated: "Yes, 2 employees including owner." (`OWNER_AMENDMENTS_20261223.md` section CK). It is the owner's statement,
not independently checked. Remotion's `LICENSE.md` at tag `v4.0.539`, the version used
(https://raw.githubusercontent.com/remotion-dev/remotion/v4.0.539/LICENSE.md, read today, sha256
`bd65083b940f61904f6ef298aade918a7cad72a3e35bc406e36fab365844b673`), gives the free licence to "a for-profit organization
with up to 3 employees", "commercially for the purpose of creating videos and images". The `main` copy read at the same time
has the same eligibility words. `logo-video-intro-landscape` is now `commercial_use: yes` with the six regions; the earlier
value is kept in `review_history`. This supersedes the "unverified" line for that row and the Remotion closing step above.
Its `asset_rights` review record is still not filed, so the gate stays HOLD. The licence says it will change in Remotion 5.0,
and the position is looked at again if the headcount passes three. Only that row was changed. Not legal advice.
