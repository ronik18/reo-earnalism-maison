# Earth revision 5: rights read of the new picture files, 25 December 2026

By an automated independent model reviewer that made none of the files. **A record review: not the owner, not a lawyer,
not legal advice, not a worldwide clearance, not a release decision.** No picture was judged. No paid call, upload or
commit. Only `rights/assets.json` (under `production/audiovisual/earth-stops/`) and this note were written.

## Result: 23 files cleared, 0 not cleared

`rights/assets.json` went from 93 to 113 rows: 3 set to `yes`, 20 added as `yes` (six regions). Two added rows are PNG
encodings that are not among the 23 files.

`eav film-check --stage assembly` with all 23 files as `--input`: LR-047 **PASS** (23 cleared), LR-043 **PASS** (113 rows);
2 checks ran, 0 failed, the rest NOT RUN for want of inputs. The release gate was not run.

| Files | How it was established |
|---|---|
| Day maps (v20a, v20b), cloud cover (one set of bytes, both lanes), water mask copy | Pixels re-derived from recorded NASA-host rows: equal. Scripts open nothing else. Water mask is the recorded row's bytes |
| PL-12, PL-04 at 1080 | Re-rendered from today's shot files with only `derived-day-8192-jan` and `derived-water-mask` available: byte-identical |
| PL-12, PL-04 at 3840 (second host) | Re-rendered the same way: at most 1 level apart, on 529 and 636 of 8.3 million pixels |
| 5 sprites, 2 stage plates | Scripts read (primitives only; no texture, model, font or picture); re-rendered: every pixel equal |
| 7 MV-2 frame tars | Tar hashes equal the proposal. Manifests pin three inputs; the two second-host encodings' decoded hashes equal the recorded files' pixels (recomputed). Frames 1 and 119 are within 1 level of renders held here |

**PL-4's day map is established** (January 2004, `day_8192.png`, `1f5b208b…`): shots 15 and 16 need no replacement plate.

## Basis and limits

- Renders rest on the reading already used for the other Earth renders: NASA published conditions, and GPL output from
  Blender. The Blender FAQ and AgX colour-file licence remain unread. Tool-licence file hash checked.
- The second-host day-map and water-mask bytes (`b6141588…`, `8b1147a4…`) are not on this host and were not read.
- Of the MV-2 frames only 1 and 119 were compared. The rows accept no clip: the manifests record conditional admission.
- Corrected against the makers' proposals: PL-12 does not read the NASA cloud map (clouds are off).
- No row has a registered `asset_rights` review record; that stays open on each.
- Not decided: the composite and diagram clips built from these files, and rows outside this task still `unverified`
  (the Commons maps among them). A build that opens one of those is still refused.
