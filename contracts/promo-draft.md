# Promo draft manifest `eav.promo-draft/1` (owner request R14)

Written by the audiovisual toolkit (`eav make`, `eav promo`) for local review only. Nothing described here is uploaded, staged, posted or published, and no Maison endpoint reads it yet: a consumer needs its own owner decision after G6.

Location: `make/promo/<lang>/draft-NNN/promo.json`, with `promo.sha256` (the manifest's sha256) beside it. A draft folder is never overwritten; a changed input makes a new draft.

Per language, one draft set per film, named by film index, each cut from that film as the owner approved it at G5: a single-film title's set sits at the top of `draft-NNN/` with the manifest keys below; a title of several films has each set in `draft-NNN/film-NN/` and its one manifest lists them under `films` (each `target`, `dir`, `film`, `rubric`, `assets`, files relative to `dir`) in place of the top-level `film`, `rubric` and `assets`, its problems each starting with `film-NN: `; the one review per language binds every film's set:

| Asset key | File | Shape |
|---|---|---|
| `trailer` | `trailer.mp4` | title card, whole-sentence segments of the film, END card |
| `reel` | `reel.mp4`, `reel.vtt` (key `captions`), `reel-post.txt` | the film's 16:9 frame letterboxed in a vertical canvas, never cropped; the film's own words as soft captions in the sidecar `reel.vtt` and one `mov_text` track, never burned in |
| `thumbnail` | `thumbnail.png`, `thumbnail.json` (key `meta`) | the owner's picked still, 1280x720, title band only, no logo |

Manifest keys: `schema` (`eav.promo-draft/1`), `n`, `lang`, `role` (`source` or `translation`), `label`, `film` (`mp4_sha256`, `target`, `g5_event`), `rubric` (`path`, `sha256`, or null), `spec` (`version`, `sha256`), `toolchain`, `code_version`, `assets` (per asset key: `file`, `sha256`, and its own details such as `segments`, `seconds`, `width`, `height`, `still`; each carries `label` when the manifest does), `sources` (stems, stills and fonts re-verified: `kind`, `path`, `sha256`, `licence`), `problems`, `status` (`draft` or `blocked`). A `blocked` manifest lists every problem and has no `assets`. The manifest carries no owner key (`by`, `quote`, `approved`, `decision`, `waived`): it is evidence, never a decision.

AI translation label: `role` `translation` requires `label` exactly `AI translation`; `role` `source` requires `label` null. A derived-language draft shows the label on the manifest and each asset entry, the trailer and reel END cards, the `NOTE` line of `reel.vtt`, the reel post text, and the thumbnail band and `thumbnail.json`. A source-language draft shows none.

Review: the owner records `make/promo_reviewed` per language with `eav make-review --slot promo --lang L --record`, bound to that manifest's sha256. One review per language blocks G6 and is never inherited by another language; a changed film or a new draft lapses it. It is the owner's note on a local draft, not a publishing decision.

Not covered: upload or staging of a draft, `bundle-film` of drafts, posting, and any Maison or R2 object for a draft. Each stays root's provider step after G6.
