# Promotional drafts (P5)

**No person in the review loop (owner, 24 December 2026; [autonomy](autonomy.md)).** Where this file says the owner or a person reviews, listens, watches, picks or signs off creative work, that step is met by an independent review (`review/independent/*.json`, `eav.independent-review/1`, `eav/indreview.py`): a reviewer that did not make the work, named as itself, bound to the sha256; a model is said to have heard only through a validated audio check for that language, else the record says `listening: nobody` and the publish verdict says so. Publishing, spending, rights, waivers and scores below a pass mark stay the owner's own words.

For each language of a P5-aware title, once its films are approved (G5, by independent review), `make` cuts three **drafts** from each
exact film for independent review: a trailer, a film-cut reel and a thumbnail. There is **one draft set per film**, named by film index. They are local files beside the title's record: nothing is
uploaded, staged, posted or paid. There is no route out of the toolkit for a draft: G6, any bundle and any post stay the owner's and
root's. The spec is [`promo.json`](promo.json) (schema `eav.promo-spec/1`: format facts, not caps; a `module.NAME` string is a reference
to the constant of that eav module). A promo contract for Maison (R14) is **pending**: until root and the owner settle it, a draft is a
local review copy and nothing consumes it.

## What each draft is cut from

Each set is cut from its film as the owner approved it at G5, read at its sha256; the drafts of a language lapse the moment any of its
films, their G5 events, their rubric reports or the spec changes. **`make` never invents**: no new shot, narration, music, caption or sentence is generated, and no paid
call is made. Every second, word and still comes from the film, its timing and its records.

| Draft | Cut from | Shape |
|---|---|---|
| `trailer.mp4` | whole-sentence segments of the film, the hook (its first sentence) always included, the best-scored shots first, never the resolution (the last scene of the last episode) | a title card, the segments in film order joined by one crossfade, an END card; both cuts of a segment sit in a pause, so no sentence is cut; two-pass loudness to the delivery target; length inside `promo.json` `trailer.seconds` or refused |
| `reel.mp4` + `reel.vtt` + `reel-post.txt` | the same whole-sentence selection, for a vertical 9:16 reel at most `reel.max_seconds` long | the film's 16:9 frame **LETTERBOXED** on the Maison canvas colour (never cropped), the film's own words as **soft** captions in the sidecar `reel.vtt` (and one `mov_text` track), **never burned in**, an END card |
| `thumbnail.png` + `thumbnail.json` | the owner's picked, best-scored still of the film (never an unpicked candidate) | the still cover-cropped to 1280x720 with a title band: the title only (the export's `title`, or `translations[lang].title` for a derived language), no logo, no claim; a hook only |

If a logo is wanted on a thumbnail later, it must be the protected official logo asset placed unmodified (the code keeps only the hook
`thumbnail.LOGO_HOOK`, unused); P5 draws no logo, so the official logo pixels are never at risk.

The Squint `reel` route ([reel recipe](reel-recipe.md)) is **untouched**: it makes a vertical reel from its own owner-gated generated
clips and is never a crop of the film. The film-cut reel here is a separate draft of the finished film, letterboxed. Nothing in the film-cut
reel replaces or runs the Squint route, and `reel.py` is pinned unchanged by a test.

## The manifest: `eav.promo-draft/1`

`make/promo/<lang>/draft-NNN/promo.json` with `promo.sha256` beside it. A draft folder is never overwritten: a changed input makes a new
draft. The manifest records the schema `eav.promo-draft/1`, `n`, `lang`, `role` (`source` or `translation`), `label`, the `film`
(`mp4_sha256`, `target`, the G5 event it follows), the `rubric` report's path and sha256, the `spec` (version and sha256), the `toolchain`,
the `code_version`, the `assets` (file names, sha256s, segments, durations, loudness and true peak), the `sources` re-verified, the `problems`
and `status` (`draft` or `blocked`). It carries no owner key (`by`, `quote`, `approved`, `decision`, `waived`): the manifest is evidence, never
a decision.

**One draft set per film, named by film index.** Every film of the title gets its own trailer, reel (with `reel.vtt` and the post
text) and thumbnail, all in the one draft of the language, under one manifest:

- A title of **one film** (every committed golden title) keeps its set at the top of `draft-NNN/`, and its manifest names `film`,
  `rubric` and `assets` exactly as above: its folder, manifest bytes and goldens are unchanged.
- A title of **several films** holds each film's set in `draft-NNN/film-NN/` (`film-01/`, `film-02/`, ...). Its manifest keeps the schema
  `eav.promo-draft/1` and lists the sets under `films`, one entry per film in order (`target`, `dir` = `film-NN`, `film`, `rubric`,
  `assets`, the asset files relative to `dir`), in place of the top-level `film`, `rubric` and `assets`; `sources` is every film's,
  once each, and each problem starts with its film (`film-02: ...`).

A film the owner has not approved at G5 stops the whole build: no draft set is cut for any film until every film's G5 is in force.

## The licence re-check, and blocked manifests

Before any cut, every source the drafts use is verified again: each music stem's licence record (a composed stem needs its owned-composition
record; a model stem needs its model in the licence table), each ambience and foley entry, the stills' model licences (including the
thumbnail's still), and the fonts' sha256s and OFL texts. A failing check, or a missing input (no picked and scored still, no title, no
shot spans, no episode plan), gives a manifest with `status: "blocked"`, **no media**, and every problem named (the stem file, the still,
the missing field). A blocked draft waits on root: `waiting.review: "promo"` on `root`. It re-opens as a new draft only when the re-check
differs from the recorded problems, and a cut that failed is retried only when an input changed, so `make` never loops. For a title of
several films, one film's problem blocks the whole set: no film's media is kept, and the problem names its film.

## The label and the disclosure surfaces

A derived language is an AI translation: **every asset made for it, of every film, carries the label** `AI translation` (the one constant
`makestate.AI_LABEL`, held by `promo.require_label`; a derived language with another label, or a source with one, is refused). The surfaces:

- the manifest (`label`) and each asset's entry;
- the trailer's END card and the reel's END card (drawn once, on the END card only, never on the title card);
- the reel's sidecar `reel.vtt` (a `NOTE` line after the header, before the first cue) and the reel's post text (one line after the disclosure);
- the thumbnail's band (one line under the title) and `thumbnail.json`.

A source language carries no label on any surface. Every media file also carries the AI disclosure in its metadata (container
`comment`/`description`; PNG `tEXt` chunks for the thumbnail), the same off-screen disclosure as the film.

## Captions are soft

The reel's captions are the film's own caption cues (`film.captions` of its timing), clipped to each segment and re-timed to the reel, in
the sidecar `reel.vtt` and one `mov_text` stream. **Nothing is burned in**: the video graph has no subtitle or text filter except the
derived language's label line on the END card. The reel's picture is never cropped.

## The promo review blocks G6

After the owner's G5 for a language, `make` cuts that language's drafts in-process (one counted, journalled step, `make/promo_drafted`) and
then waits on the owner: `waiting.review: "promo"`, gate `None`. An independent reviewer checks the drafts and records:

```
make-review --root R --slot promo --lang L                      # read-only: the manifest, its sha256, the exact owner command
make-review --root R --slot promo --lang L --record --sha S --independent-review   # or the owner's --by and --quote
```

`--record` writes `make/promo_reviewed` bound to that manifest's sha256 in that language's own record. **One owner review per language
blocks G6, and it is never inherited**: a source language's review does not count for a derived language, and a changed film or a new draft
lapses the review. For a title of several films the one review covers every film's draft set: the manifest's sha256 binds each set's
files, so a change to any film's draft (or film) lapses it and `make` cuts a new draft for the owner to review again. There is still exactly
one promo wait per language, whatever the number of films. The review is the owner's note on a local draft, not a publishing decision. The G6 rows keep their text. "Owner only"
rests on the `--by` and `--quote` text, not on a verified identity. `make` never runs `make-review` or any publish command (`social`,
`bundle-film`, `r2-upload`, `r2-probe`, `--waive`; `make.MAKE_REFUSED`).

`python3 -m eav.cli promo --root R [--lang L] [--target film-NN]` cuts a language's drafts by hand when none is current (every film's set,
unless `--target` names one film); it never records a review and names the owner's command. Drafts follow the owner's G5 only: a film no owner has watched has no manifest.

## Not in P5

Upload, staging on Maison or a social platform, posting, `bundle-film` of drafts, the promo contract (R14, pending), Cloudflare/R2 for
drafts, any paid generation for a trailer or reel, any translation step (a derived language's text is only what the cleared export already
carries in `translations[lang]`), burned-in captions, a cropped reel and the logo on thumbnails.
