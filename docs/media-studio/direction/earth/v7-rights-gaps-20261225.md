# Earth version 7: the two open rights-record gaps (25 December 2026)

Reader: an automated independent model reviewer (AI subagent); made none of the assets; not the owner, not a lawyer. Not legal
advice or a worldwide clearance. `rights/assets.json` was not edited here (a build is reading it). No network or paid call.

## Session inputs (not rechecked in v7-rights-20261225.md): closed

| Input | Found | Traced to |
|---|---|---|
| June ice day map behind the MV-2 fits | sha256 `a3d25be5…`, equal to row `derived-day-8192-jun-ice` | that row |
| 2048 cloud TIFF | sha256 `cf8624a2…`, equal to row `nasa-cloud-2048` | that row |
| Clouded PL-3 plate of shot 08 | sha256 `8d6a3f40…`, equal to the shot's manifest | `plate8()` in `master-v22a/comp.py`; re-run byte-identical from rowed maps |

The water mask read the same way equals row `derived-water-mask`. `v7-rights-20261225.md`
said these files were not on this machine; they were, in a render session folder.

## Shot 65 plates: proposed rows

- PL-6b, 15, 16, 17 (version 11): traced. Their day map and water mask were re-derived byte-identically from rowed NASA files.
- PL-10 (1080): traced, render log read.
- PL-9 (1080): traced except that the successful finishing step has no log.
- PL-3 (second host, 4K): traced to source commit, shot file, hand-over manifest and an in-repository review; no execution log,
  not re-rendered, and the second host's own day-map and water-mask bytes were not read.

No third-party file enters any of them beyond the NASA sources already rowed. If the principal will not accept the PL-9 or PL-3
log gap, replace that tile on the card with a fully rowed plate (PL-4 4K, `render-earth-plate-pl-04-4k`, for PL-3; the 4K
`render-earth-plate-pl-09-v15` file for PL-9), then rebuild shot 65 and the end sequence; or re-render the two plates with
`earth_scene.py` and compare.

With the rows below added to a copy of the record, the intake check passes on all 8 plate files (today: 7 problems).
The clouded plate's row has no file in the repository, so only its dependencies can be checked from a clone.

## Also wrong in two existing rows

`render-earth-plate-pl-09-v15` and `-pl-10-v15` carry a `creation` block copied from PL-14 (its shot file and June ice map), and
list only the night map as a dependency. Proposed replacement values (`null` = drop the key):

```json
{
 "render-earth-plate-pl-09-v15": {
  "dependencies": [
   "derived-night-soft-v15",
   "derived-day-8192-jan",
   "nasa-cloud-2048",
   "derived-water-mask"
  ],
  "creation.upstream_dependencies": [
   "derived-night-soft-v15",
   "derived-day-8192-jan",
   "nasa-cloud-2048",
   "derived-water-mask"
  ],
  "creation.shot_file": {
   "path": "@repo/docs/media-studio/render/shots/pl-09.json",
   "sha256": "31da7f04f1f473353d3473d385bd43862d40e00754c3dddc6858357a54f940c1"
  },
  "creation.camera_script": null,
  "creation.record": null
 },
 "render-earth-plate-pl-10-v15": {
  "dependencies": [
   "derived-night-soft-v15",
   "derived-day-8192-jan",
   "nasa-cloud-2048",
   "derived-water-mask"
  ],
  "creation.upstream_dependencies": [
   "derived-night-soft-v15",
   "derived-day-8192-jan",
   "nasa-cloud-2048",
   "derived-water-mask"
  ],
  "creation.shot_file": {
   "path": "@repo/docs/media-studio/render/shots/pl-10.json",
   "sha256": "760babdbd2476a43cc4052a7316a9cf2c91ef11dac4c6796f8fd2bb2ae218c7b"
  },
  "creation.camera_script": null,
  "creation.record": null
 }
}
```

## Rows to append to `assets`

```json
[
 {
  "id": "derived-day-8192-jun-ice-v3",
  "kind": "data",
  "used_in": [
   "plates PL-6b, PL-15, PL-16, PL-17 (version 11)"
  ],
  "source_url": null,
  "sha256": "106bfc104651c5dd4ed5a0cb257e4351b810d21eec3c1e11a536ecdd60e11973",
  "licence": "Own data derivation from NASA maps; no third-party licence beyond its source rows'.",
  "licence_evidence": {
   "path": "rights/tool-licences.md",
   "sha256": "6f095e5452c443a5470545be9b43a74364043de2fc28028a34704264425c5c40"
  },
  "commercial_use": "yes",
  "regions": [
   "IN",
   "US",
   "GB",
   "SG",
   "PH",
   "TH"
  ],
  "attribution": "Pictures rendered and drawn by Earnalism from satellite data; stars are generated, diagrams are drawn.",
  "ai_generated": false,
  "open": [
   "no hash-bound registered asset_rights review record (rights_review_evidence) is filed for this row"
  ],
  "origin": "script_synthesised",
  "ownership_claim": "none_asserted",
  "exclusive_claim": false,
  "regions_basis": "published terms that state no territorial limit, carried from the source rows; not a clearance",
  "notes": "Re-derived on 25 December 2026 from the three source rows' files: byte-identical to the hash in media/plates-4k-v11/plates.record.json. Never NASA imagery or a photograph. Record read of 25 December 2026 by an automated independent model reviewer (AI subagent; made none of the assets; not the owner, not a lawyer); not legal advice or a worldwide clearance; docs/media-studio/direction/earth/v7-rights-gaps-20261225.md.",
  "dependencies": [
   "nasa-ice-2048",
   "derived-day-8192-jun",
   "derived-water-mask"
  ],
  "ledger_date": "2026-12-25 (row recorded)",
  "generating_script": {
   "path": "@repo/docs/media-studio/render/derive_sea_ice_v3.py",
   "sha256": "8dafb08fd40f1160fb98bb3c9075dbe311cbeea147e69db7cc726906bfc9eb9f"
  }
 },
 {
  "id": "derived-water-mask-ice-v3",
  "kind": "data",
  "used_in": [
   "plates PL-6b, PL-15, PL-16, PL-17 (version 11)"
  ],
  "source_url": null,
  "sha256": "103e03e6d63a6e001fd2e7a58145a9036f3fe08ea60d9e171f023833b4ea1a4d",
  "licence": "Own data derivation from NASA maps; no third-party licence beyond its source rows'.",
  "licence_evidence": {
   "path": "rights/tool-licences.md",
   "sha256": "6f095e5452c443a5470545be9b43a74364043de2fc28028a34704264425c5c40"
  },
  "commercial_use": "yes",
  "regions": [
   "IN",
   "US",
   "GB",
   "SG",
   "PH",
   "TH"
  ],
  "attribution": "Pictures rendered and drawn by Earnalism from satellite data; stars are generated, diagrams are drawn.",
  "ai_generated": false,
  "open": [
   "no hash-bound registered asset_rights review record (rights_review_evidence) is filed for this row"
  ],
  "origin": "script_synthesised",
  "ownership_claim": "none_asserted",
  "exclusive_claim": false,
  "regions_basis": "published terms that state no territorial limit, carried from the source rows; not a clearance",
  "notes": "Re-derived on 25 December 2026 from the three source rows' files: byte-identical to the hash in media/plates-4k-v11/plates.record.json. Never NASA imagery or a photograph. Record read of 25 December 2026 by an automated independent model reviewer (AI subagent; made none of the assets; not the owner, not a lawyer); not legal advice or a worldwide clearance; docs/media-studio/direction/earth/v7-rights-gaps-20261225.md.",
  "dependencies": [
   "nasa-ice-2048",
   "derived-day-8192-jun",
   "derived-water-mask"
  ],
  "ledger_date": "2026-12-25 (row recorded)",
  "generating_script": {
   "path": "@repo/docs/media-studio/render/derive_sea_ice_v3.py",
   "sha256": "8dafb08fd40f1160fb98bb3c9075dbe311cbeea147e69db7cc726906bfc9eb9f"
  }
 },
 {
  "id": "render-earth-plate-pl-06b-v11",
  "kind": "visual",
  "used_in": [
   "background of the closing credits card (shot 65), dimmed, and so of the end sequence's hold"
  ],
  "source_url": null,
  "sha256": "e67aa27d3d39886a80c42f50c49b375498ebd7b18ea674c4bee1a36f510aaf46",
  "licence": "Rendered by Earnalism's own code (Blender bpy, Cycles, AgX grade; headless CPU, no generative model). The tool-licence audit of row render-earth-views (rights/tool-licences.md) applies.",
  "licence_evidence": {
   "path": "rights/tool-licences.md",
   "sha256": "6f095e5452c443a5470545be9b43a74364043de2fc28028a34704264425c5c40"
  },
  "commercial_use": "yes",
  "regions": [
   "IN",
   "US",
   "GB",
   "SG",
   "PH",
   "TH"
  ],
  "attribution": "Pictures rendered and drawn by Earnalism from satellite data; stars are generated, diagrams are drawn.",
  "ai_generated": false,
  "open": [
   "no hash-bound registered asset_rights review record (rights_review_evidence) is filed for this row"
  ],
  "origin": "script_synthesised",
  "ownership_claim": "none_asserted",
  "exclusive_claim": false,
  "regions_basis": "published terms that state no territorial limit, carried from the source rows; not a clearance",
  "notes": "media/plates-4k-v11/plates.record.json names the renderer, shot file, input maps and this output; renderer and shot file hash as recorded. Clouds, night lights and stars off. Never NASA imagery or a photograph. Record read of 25 December 2026 by an automated independent model reviewer (AI subagent; made none of the assets; not the owner, not a lawyer); not legal advice or a worldwide clearance; docs/media-studio/direction/earth/v7-rights-gaps-20261225.md.",
  "dependencies": [
   "derived-day-8192-jun-ice-v3",
   "derived-water-mask-ice-v3"
  ],
  "ledger_date": "2026-12-25 (row recorded)",
  "generating_script": {
   "path": "@repo/docs/media-studio/render/earth_scene.py",
   "sha256": "26c51c975f591a52b521490e58e4d2e0180923c08201a749c577be7955b4700e"
  },
  "file": "media/plates-4k-v11/pl-06b.png",
  "bytes": 2831773,
  "shot_file": {
   "path": "@repo/docs/media-studio/render/composite/shots-v7/v10/plates/pl-06b.json",
   "sha256": "57de2e7a6f03c74f407d973a747c4a55aae104a6a762ceb99c2130b487262d82"
  }
 },
 {
  "id": "render-earth-plate-pl-15-v11",
  "kind": "visual",
  "used_in": [
   "background of the closing credits card (shot 65), dimmed, and so of the end sequence's hold"
  ],
  "source_url": null,
  "sha256": "7c39147d6a274a38f0520bb7013af6994a643508fd64fa0aa8197d87cee2b639",
  "licence": "Rendered by Earnalism's own code (Blender bpy, Cycles, AgX grade; headless CPU, no generative model). The tool-licence audit of row render-earth-views (rights/tool-licences.md) applies.",
  "licence_evidence": {
   "path": "rights/tool-licences.md",
   "sha256": "6f095e5452c443a5470545be9b43a74364043de2fc28028a34704264425c5c40"
  },
  "commercial_use": "yes",
  "regions": [
   "IN",
   "US",
   "GB",
   "SG",
   "PH",
   "TH"
  ],
  "attribution": "Pictures rendered and drawn by Earnalism from satellite data; stars are generated, diagrams are drawn.",
  "ai_generated": false,
  "open": [
   "no hash-bound registered asset_rights review record (rights_review_evidence) is filed for this row"
  ],
  "origin": "script_synthesised",
  "ownership_claim": "none_asserted",
  "exclusive_claim": false,
  "regions_basis": "published terms that state no territorial limit, carried from the source rows; not a clearance",
  "notes": "media/plates-4k-v11/plates.record.json names the renderer, shot file, input maps and this output; renderer and shot file hash as recorded. Clouds, night lights and stars off. Never NASA imagery or a photograph. Record read of 25 December 2026 by an automated independent model reviewer (AI subagent; made none of the assets; not the owner, not a lawyer); not legal advice or a worldwide clearance; docs/media-studio/direction/earth/v7-rights-gaps-20261225.md.",
  "dependencies": [
   "derived-day-8192-jun-ice-v3",
   "derived-water-mask-ice-v3"
  ],
  "ledger_date": "2026-12-25 (row recorded)",
  "generating_script": {
   "path": "@repo/docs/media-studio/render/earth_scene.py",
   "sha256": "26c51c975f591a52b521490e58e4d2e0180923c08201a749c577be7955b4700e"
  },
  "file": "media/plates-4k-v11/pl-15.png",
  "bytes": 2836774,
  "shot_file": {
   "path": "@repo/docs/media-studio/render/composite/shots-v7/v10/plates/pl-15.json",
   "sha256": "6513623419618c883b20acbf866dca1739bc837b83f90da81161c4f7239ff2eb"
  }
 },
 {
  "id": "render-earth-plate-pl-16-v11",
  "kind": "visual",
  "used_in": [
   "background of the closing credits card (shot 65), dimmed, and so of the end sequence's hold"
  ],
  "source_url": null,
  "sha256": "54301fbfb956d225927c094130c3c5d713df856e8adc343b7ece413880e67d8c",
  "licence": "Rendered by Earnalism's own code (Blender bpy, Cycles, AgX grade; headless CPU, no generative model). The tool-licence audit of row render-earth-views (rights/tool-licences.md) applies.",
  "licence_evidence": {
   "path": "rights/tool-licences.md",
   "sha256": "6f095e5452c443a5470545be9b43a74364043de2fc28028a34704264425c5c40"
  },
  "commercial_use": "yes",
  "regions": [
   "IN",
   "US",
   "GB",
   "SG",
   "PH",
   "TH"
  ],
  "attribution": "Pictures rendered and drawn by Earnalism from satellite data; stars are generated, diagrams are drawn.",
  "ai_generated": false,
  "open": [
   "no hash-bound registered asset_rights review record (rights_review_evidence) is filed for this row"
  ],
  "origin": "script_synthesised",
  "ownership_claim": "none_asserted",
  "exclusive_claim": false,
  "regions_basis": "published terms that state no territorial limit, carried from the source rows; not a clearance",
  "notes": "media/plates-4k-v11/plates.record.json names the renderer, shot file, input maps and this output; renderer and shot file hash as recorded. Clouds, night lights and stars off. Never NASA imagery or a photograph. Record read of 25 December 2026 by an automated independent model reviewer (AI subagent; made none of the assets; not the owner, not a lawyer); not legal advice or a worldwide clearance; docs/media-studio/direction/earth/v7-rights-gaps-20261225.md.",
  "dependencies": [
   "derived-day-8192-jun-ice-v3",
   "derived-water-mask-ice-v3"
  ],
  "ledger_date": "2026-12-25 (row recorded)",
  "generating_script": {
   "path": "@repo/docs/media-studio/render/earth_scene.py",
   "sha256": "26c51c975f591a52b521490e58e4d2e0180923c08201a749c577be7955b4700e"
  },
  "file": "media/plates-4k-v11/pl-16.png",
  "bytes": 2418424,
  "shot_file": {
   "path": "@repo/docs/media-studio/render/composite/shots-v7/v10/plates/pl-16.json",
   "sha256": "a89fab6679d1ae7fdb675d696410f389fe84b02380362f67085b5df49aadb5c7"
  }
 },
 {
  "id": "render-earth-plate-pl-17-v11",
  "kind": "visual",
  "used_in": [
   "background of the closing credits card (shot 65), dimmed, and so of the end sequence's hold"
  ],
  "source_url": null,
  "sha256": "9e1e3dc264a3be4aca4ad25c375e7bd9f122e5d3bf12cb33d016f068cfdfd9d9",
  "licence": "Rendered by Earnalism's own code (Blender bpy, Cycles, AgX grade; headless CPU, no generative model). The tool-licence audit of row render-earth-views (rights/tool-licences.md) applies.",
  "licence_evidence": {
   "path": "rights/tool-licences.md",
   "sha256": "6f095e5452c443a5470545be9b43a74364043de2fc28028a34704264425c5c40"
  },
  "commercial_use": "yes",
  "regions": [
   "IN",
   "US",
   "GB",
   "SG",
   "PH",
   "TH"
  ],
  "attribution": "Pictures rendered and drawn by Earnalism from satellite data; stars are generated, diagrams are drawn.",
  "ai_generated": false,
  "open": [
   "no hash-bound registered asset_rights review record (rights_review_evidence) is filed for this row"
  ],
  "origin": "script_synthesised",
  "ownership_claim": "none_asserted",
  "exclusive_claim": false,
  "regions_basis": "published terms that state no territorial limit, carried from the source rows; not a clearance",
  "notes": "media/plates-4k-v11/plates.record.json names the renderer, shot file, input maps and this output; renderer and shot file hash as recorded. Clouds, night lights and stars off. Never NASA imagery or a photograph. Record read of 25 December 2026 by an automated independent model reviewer (AI subagent; made none of the assets; not the owner, not a lawyer); not legal advice or a worldwide clearance; docs/media-studio/direction/earth/v7-rights-gaps-20261225.md.",
  "dependencies": [
   "derived-day-8192-jun-ice-v3",
   "derived-water-mask-ice-v3"
  ],
  "ledger_date": "2026-12-25 (row recorded)",
  "generating_script": {
   "path": "@repo/docs/media-studio/render/earth_scene.py",
   "sha256": "26c51c975f591a52b521490e58e4d2e0180923c08201a749c577be7955b4700e"
  },
  "file": "media/plates-4k-v11/pl-17.png",
  "bytes": 2591020,
  "shot_file": {
   "path": "@repo/docs/media-studio/render/composite/shots-v7/v10/plates/pl-17.json",
   "sha256": "441f59fddaefe3a083a525d2dc9ba6cbfa29ce0bfcd49116edfa02383bc24b34"
  }
 },
 {
  "id": "render-earth-plate-pl-03-4k",
  "kind": "visual",
  "used_in": [
   "background of the closing credits card (shot 65), dimmed, and so of the end sequence's hold"
  ],
  "source_url": null,
  "sha256": "aac54e244e4b22d3dd20f2470cdab42e90d2e8c1c32e646cb5c53bf7e8b2fdb2",
  "licence": "Rendered by Earnalism's own code (Blender bpy, Cycles, AgX grade; headless CPU, no generative model). The tool-licence audit of row render-earth-views (rights/tool-licences.md) applies.",
  "licence_evidence": {
   "path": "rights/tool-licences.md",
   "sha256": "6f095e5452c443a5470545be9b43a74364043de2fc28028a34704264425c5c40"
  },
  "commercial_use": "yes",
  "regions": [
   "IN",
   "US",
   "GB",
   "SG",
   "PH",
   "TH"
  ],
  "attribution": "Pictures rendered and drawn by Earnalism from satellite data; stars are generated, diagrams are drawn.",
  "ai_generated": false,
  "open": [
   "no hash-bound registered asset_rights review record (rights_review_evidence) is filed for this row"
  ],
  "origin": "script_synthesised",
  "ownership_claim": "none_asserted",
  "exclusive_claim": false,
  "regions_basis": "published terms that state no territorial limit, carried from the source rows; not a clearance",
  "notes": "Second-host render of 18 December 2026 at source commit 5a5462bb, whose renderer and PL-3 shot file are today's bytes; hand-over manifest sha256 8216ef55... (not in the repository) lists this file. docs/media-studio/render/evidence/earth-plates-4k-review-20261218.md finds it the same picture as the 1080 plate. No execution log is on file and it was not re-rendered. Clouds, night lights and stars off. Never NASA imagery or a photograph. Record read of 25 December 2026 by an automated independent model reviewer (AI subagent; made none of the assets; not the owner, not a lawyer); not legal advice or a worldwide clearance; docs/media-studio/direction/earth/v7-rights-gaps-20261225.md.",
  "dependencies": [
   "derived-day-8192-jan",
   "derived-water-mask"
  ],
  "ledger_date": "2026-12-25 (row recorded)",
  "generating_script": {
   "path": "@repo/docs/media-studio/render/earth_scene.py",
   "sha256": "26c51c975f591a52b521490e58e4d2e0180923c08201a749c577be7955b4700e"
  },
  "file": "media/plates-4k-second-host-20261218/pl-03.png",
  "bytes": 3686763,
  "shot_file": {
   "path": "@repo/docs/media-studio/render/shots/pl-03.json",
   "sha256": "e464f89ce5912f763d875858318c5c526e240089173f716e78bf9ccaa978720b"
  }
 },
 {
  "id": "render-earth-plate-pl-09-v15-1080",
  "kind": "visual",
  "used_in": [
   "background of the closing credits card (shot 65), dimmed, and so of the end sequence's hold"
  ],
  "source_url": null,
  "sha256": "2f7fddabf60895d01994f2d121618bf3a0fddb74534276ed24d533a763187d53",
  "licence": "Rendered by Earnalism's own code (Blender bpy, Cycles, AgX grade; headless CPU, no generative model). The tool-licence audit of row render-earth-views (rights/tool-licences.md) applies.",
  "licence_evidence": {
   "path": "rights/tool-licences.md",
   "sha256": "6f095e5452c443a5470545be9b43a74364043de2fc28028a34704264425c5c40"
  },
  "commercial_use": "yes",
  "regions": [
   "IN",
   "US",
   "GB",
   "SG",
   "PH",
   "TH"
  ],
  "attribution": "Pictures rendered and drawn by Earnalism from satellite data; stars are generated, diagrams are drawn.",
  "ai_generated": false,
  "open": [
   "no hash-bound registered asset_rights review record (rights_review_evidence) is filed for this row"
  ],
  "origin": "script_synthesised",
  "ownership_claim": "none_asserted",
  "exclusive_claim": false,
  "regions_basis": "published terms that state no territorial limit, carried from the source rows; not a clearance",
  "notes": "V15 night-side render of 24 December 2026 from shots/pl-09.json, which reads only the soft night map for lights. The successful 1080 finishing step has no log (the logged first attempt stopped after the surface pass on a missing library); tie rests on row render-earth-plate-pl-09-v15's note, the shot 26 build manifest and the picture itself. Never NASA imagery or a photograph. Record read of 25 December 2026 by an automated independent model reviewer (AI subagent; made none of the assets; not the owner, not a lawyer); not legal advice or a worldwide clearance; docs/media-studio/direction/earth/v7-rights-gaps-20261225.md.",
  "dependencies": [
   "derived-night-soft-v15",
   "derived-day-8192-jan",
   "nasa-cloud-2048",
   "derived-water-mask"
  ],
  "ledger_date": "2026-12-25 (row recorded)",
  "generating_script": {
   "path": "@repo/docs/media-studio/render/earth_scene.py",
   "sha256": "26c51c975f591a52b521490e58e4d2e0180923c08201a749c577be7955b4700e"
  },
  "file": "media/plates-v15-nasa-night/pl-09_0001.png",
  "bytes": 945126,
  "shot_file": {
   "path": "@repo/docs/media-studio/render/shots/pl-09.json",
   "sha256": "31da7f04f1f473353d3473d385bd43862d40e00754c3dddc6858357a54f940c1"
  }
 },
 {
  "id": "render-earth-plate-pl-10-v15-1080",
  "kind": "visual",
  "used_in": [
   "background of the closing credits card (shot 65), dimmed, and so of the end sequence's hold"
  ],
  "source_url": null,
  "sha256": "de6fb765118a2a5b10ad1fc516a0b95c519430d848dc01d8f0ff8b9c7cb25ade",
  "licence": "Rendered by Earnalism's own code (Blender bpy, Cycles, AgX grade; headless CPU, no generative model). The tool-licence audit of row render-earth-views (rights/tool-licences.md) applies.",
  "licence_evidence": {
   "path": "rights/tool-licences.md",
   "sha256": "6f095e5452c443a5470545be9b43a74364043de2fc28028a34704264425c5c40"
  },
  "commercial_use": "yes",
  "regions": [
   "IN",
   "US",
   "GB",
   "SG",
   "PH",
   "TH"
  ],
  "attribution": "Pictures rendered and drawn by Earnalism from satellite data; stars are generated, diagrams are drawn.",
  "ai_generated": false,
  "open": [
   "no hash-bound registered asset_rights review record (rights_review_evidence) is filed for this row"
  ],
  "origin": "script_synthesised",
  "ownership_claim": "none_asserted",
  "exclusive_claim": false,
  "regions_basis": "published terms that state no territorial limit, carried from the source rows; not a clearance",
  "notes": "V15 night-side render of 24 December 2026 from shots/pl-10.json, which reads only the soft night map for lights. Its 1080 render log was read (exit after a written PNG). Never NASA imagery or a photograph. Record read of 25 December 2026 by an automated independent model reviewer (AI subagent; made none of the assets; not the owner, not a lawyer); not legal advice or a worldwide clearance; docs/media-studio/direction/earth/v7-rights-gaps-20261225.md.",
  "dependencies": [
   "derived-night-soft-v15",
   "derived-day-8192-jan",
   "nasa-cloud-2048",
   "derived-water-mask"
  ],
  "ledger_date": "2026-12-25 (row recorded)",
  "generating_script": {
   "path": "@repo/docs/media-studio/render/earth_scene.py",
   "sha256": "26c51c975f591a52b521490e58e4d2e0180923c08201a749c577be7955b4700e"
  },
  "file": "media/plates-v15-nasa-night/pl-10_0001.png",
  "bytes": 689346,
  "shot_file": {
   "path": "@repo/docs/media-studio/render/shots/pl-10.json",
   "sha256": "760babdbd2476a43cc4052a7316a9cf2c91ef11dac4c6796f8fd2bb2ae218c7b"
  }
 },
 {
  "id": "render-earth-plate-pl-03-clouded-v22a",
  "kind": "visual",
  "used_in": [
   "plate of the shot 08 composite (version 7)"
  ],
  "source_url": null,
  "sha256": "8d6a3f409dd82f397612689b771588e4aa51d506b2e5f3b24efc7f76d8e47834",
  "licence": "Drawn by Earnalism's own code from the maps of its source rows; no third-party licence beyond theirs.",
  "licence_evidence": {
   "path": "rights/tool-licences.md",
   "sha256": "6f095e5452c443a5470545be9b43a74364043de2fc28028a34704264425c5c40"
  },
  "commercial_use": "yes",
  "regions": [
   "IN",
   "US",
   "GB",
   "SG",
   "PH",
   "TH"
  ],
  "attribution": "Pictures rendered and drawn by Earnalism from satellite data; stars are generated, diagrams are drawn.",
  "ai_generated": false,
  "open": [
   "no hash-bound registered asset_rights review record (rights_review_evidence) is filed for this row"
  ],
  "origin": "script_synthesised",
  "ownership_claim": "none_asserted",
  "exclusive_claim": false,
  "regions_basis": "published terms that state no territorial limit, carried from the source rows; not a clearance",
  "notes": "Drawn by plate8() in master-v22a/comp.py (numpy and Pillow, no Blender) with look.py and the PL-3 camera. Re-run on 25 December 2026: byte-identical. The file itself is not in the media store. Never NASA imagery or a photograph. Record read of 25 December 2026 by an automated independent model reviewer (AI subagent; made none of the assets; not the owner, not a lawyer); not legal advice or a worldwide clearance; docs/media-studio/direction/earth/v7-rights-gaps-20261225.md.",
  "dependencies": [
   "derived-day-3840-diagrams-v20b",
   "derived-water-mask",
   "derived-cloud-cover-2048-diagrams-v20"
  ],
  "ledger_date": "2026-12-25 (row recorded)",
  "generating_script": {
   "path": "@repo/production/audiovisual/earth-stops/master-v22a/comp.py",
   "sha256": "453349731475f56ca486c7876409c1fae22a1b7d15ef1ae1484d5fb2a3a552dd"
  }
 }
]
```
