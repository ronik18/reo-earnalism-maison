# The quality rubric (P5)

This is the readable form of [`quality-rubric.json`](quality-rubric.json) (schema `eav.quality-rubric/1`, design section 4.8). The
rubric is **a proposal, never an approval**. The owner reads this list before it binds a real title (open request R16: root shows
the owner every item below, and until the owner has seen it the rubric binds no real title). Nothing here approves a film, waives an
item, spends or publishes.

## What it is

Before the owner watches a finished film (G5), a P5-aware `make` ([make](make.md): the title carries `make/p5_aware`) reads the reports
the toolkit already writes and puts one report beside the film. It is the one place the owner sees, per dimension, what passed, what
failed and what was never run. It adds no new measurement and no number of its own: every threshold is a **reference** to the gate that
exists in the code (`shotscore.THRESHOLD`, `quality.QUALITY_MIN`, ...), so a gate that moves moves the rubric with it. A title without
the `make/p5_aware` marker has no rubric, and its G5 is unchanged word for word.

The verdicts are `ready_for_owner` and `blocked`, never `passed` or `approved`. A clean report still waits for the owner's
`episodes --approve`. A hand-written report or a hand-edited `make/state.json` moves nothing: make evaluates again on every run.

## Statuses, and `not_run`

`pass`, `fail`, `not_run`, `owner_accepted` (only where an existing owner event names exactly the measured value) and `advisory`.

**`not_run` is never a pass.** An item whose input was never produced (no qc report for this cut, no cue sync, a stale report of another
cut) is `not_run`, is listed as such, and on a blocking item it blocks exactly as a `fail` does. The one deliberate exception is the word
check inside `sound.narration`: P4 ships without an ASR rate, so a word check that did not run is `advisory` (listed, never a pass, no
longer a block). A failed word check, a missing narration score or a low one still block.

## The items

Blocking items hold G5 on a `fail` or `not_run`. Advisory items are listed and never hold (unless a pack makes one blocking).
"Waivable" means the owner may waive a blocking item with `make-review --waive` (below); "never waivable" items cannot be waived by anyone.
"Fix by" is who acts on a failure.

| Item | Reads | Threshold (by reference) | Kind | Waiver | Fix by |
|---|---|---|---|---|---|
| `picture.shot_scores` | the shot-score files of the film's shots (a derived language reads its source's) | every shot at least `shotscore.THRESHOLD` | blocking | waivable | root |
| `picture.packaging` | `make/packaging/<film>/options.json` and `pick.json` (the skill's delegated pick or the owner's; growth engine; owner-approved 4 Dec 2026, advisory) | no failed packaging check, and a pick bound to the current options | advisory | waivable | root |
| `picture.film_score` | the film's `film_scored` event for this exact cut | at least `film_quality.FILM_QUALITY_MIN` (the owner's `--accept-film-score` of exactly that score is cited) | blocking | waivable | root |
| `motion.shot_span` | the cut's recorded shot spans (only with a confirmed pack) | each cut within `pack.pacing.shot_seconds_hint` | advisory | waivable | root |
| `motion.clips_gate` | the motion gate state of each Wan take | no take `fail` or `not_run` (`review` is advisory) | blocking | waivable | root |
| `sound.narration` | the narration job's score and word check | score at least `quality.QUALITY_MIN`; no failed voicecheck; the word check run on every take (not run is advisory) | blocking | waivable | operator |
| `sound.loudness` | the film's recorded integrated loudness | within `film_quality.LUFS_TOL` of `film_quality.DELIVERY_LUFS` | blocking | waivable | root |
| `sound.true_peak` | the film's recorded true peak | at most `film.SHOT_TP_MAX` | blocking | waivable | root |
| `sound.voice_margin` | `qc/report.json` of this exact cut | voice over music inside `qc.MARGIN_RANGE` in every scene | blocking | waivable | root |
| `story.episodes` | the episode score of this cut | every episode at least `episodes.GATE` (the owner's `--accept-episode-score` is cited once the title was approved on that score) | blocking | waivable | root |
| `story.hook_recap` | `film.episodes.json` and the shot scores | a recap inside `episodes.RECAP_S` on every episode after the first; a hook on every episode's opening | blocking | waivable | operator |
| `story.score_arc` | the confirmed score arc | every edge cue is in the scene's music spec (nothing is promised, so nothing is checked, without a confirmed arc) | blocking | waivable | root |
| `story.rehook_spacing` | `make/retention/<film>.json` (growth engine; owner-approved 4 Dec 2026, advisory) | no stretch over `retention.REHOOK_MAX_S` without a new beat | advisory | waivable | operator |
| `story.chapter_cards` | `make/retention/<film>.json` (growth engine; owner-approved 4 Dec 2026, advisory) | a chapter card every `retention.CHAPTER_S` on a film longer than its upper bound | advisory | waivable | operator |
| `story.benchmark` | the retention plan and `qc/report.json`, compared with `reference-benchmark.json` (growth engine; owner-approved 4 Dec 2026, advisory) | every measured observed target met (observed in the references, not proven) | advisory | waivable | operator |
| `story.critique_expectations` | `make/critique/report.json` (`eav.critique-report/1`; listed only when `make/critique` exists; advisory) | the loop's final verdict is `met` with no judged item `not_run` | advisory | waivable | root |
| `captions.accuracy` | the film's WebVTT (`qc.check_captions`) and film-score's cue sync | clean, and every cue on its unit; an unmeasured cue sync is `not_run` | blocking | waivable | root |
| `captions.cps` | the film's WebVTT | at most `languages.caption_cps` for the film's language | blocking | waivable | root |
| `label.ai_translation` | the film's own `cards.json` | a derived language's cards carry `film.label_line` of the AI translation label; a source film is never asked for one | blocking | never waivable | root |
| `label.disclosure` | the film's container metadata (`ffprobe`) | the AI disclosure in `comment` and `description`; unprobeable is `not_run` | blocking | never waivable | root |
| `label.licences` | the cue mixes, the stems' `licences.json`, the stills' release blockers | a verified licence record for every stem, sound and still | blocking | never waivable | root |
| `label.period` | the world bible and `picks/gate-overrides.json` | no period-wrong term, or the owner's recorded reason (cited) | blocking | never waivable | root |
| `label.factcheck` | `factcheck.json` beside the outline (a series source only) | the reviewer's, bound to the current scripts, every claim supported | blocking | never waivable | reviewer |

Label, licence, rights/clearance, region and cost-cap items can **never** be waived. Every `label.*` item above (the AI translation label, the
disclosure, the licences, the period check, the fact check) is **never waivable** in the data. The rights/clearance, region and cost-cap checks
are not rubric items at all: they are the quote, `make-quote` and the publication policy, and nothing in this file can lift them. A derived
language is held to its own rubric at its own G5, never to its source's.

## Growth engine advisories (owner-approved (4 Dec 2026), kept advisory, none blocking)

`picture.packaging`, `story.rehook_spacing`, `story.chapter_cards` and `story.benchmark` come from the growth engine design
(`docs/superpowers/specs/2026-12-04-earnalism-growth-engine-design.md`). They are **owner-approved (4 Dec 2026), kept advisory, none blocking**: advisory, never
blocking, and they change no existing item (its blocking, waiver or threshold). They carry `"when": "growth"`: they are listed only for a
title the growth engine planned (it has a `make/packaging`, `make/retention` or `make/season` folder), so every other title's report is
unchanged. Anything short of a pass shows as `advisory` (a missing plan or pick included), so they never hold G5 and never move a dimension
score down; a pack may still only tighten them (`blocking: true`). The benchmark item passes only when every target was measured and met. The benchmark targets were observed in the owner's
reference videos and are `proven: false` ([packaging, retention, benchmark, season and analytics](growth-engine.md)).

`story.critique_expectations` (the id follows the rubric's `<dimension>.<name>` rule, so it sits in `story`) reads the critique loop's last
report ([critique](critique.md)). It carries `"when": "critique"` (listed only when `make/critique` exists), is advisory and waivable, and
passes only when the final verdict is `met` with no judged item `not_run`; anything else shows as `advisory`. `met` is a proposal for the
owner's G5 watch, never an approval, and a pack may still only tighten it.

## Per-pack tightening

A confirmed style pack may only **tighten**. The overrides live in `quality-rubric.json` under `packs.<id>@<version>`, never in the pack files
(so the pack's sha256 and every confirmation bound to it stay valid). Two overrides exist: `min_add` (a number of at least 0, added to an
item's minimum) and `blocking: true` (an advisory item becomes blocking). Any other key, a negative `min_add`, or `min_add` on an item with
no minimum is a validation error, so a loosening override is never applied. No pack override is shipped yet (`packs` is `{}`).

## The report

`make/review/rubric-<film>.json`, schema `eav.rubric-report/1`, with `rubric-<film>.sha256` beside it (the child root's own `make/review` for a
derived language). It is deterministic (no clock: the same inputs give the same bytes) and carries no owner key. Its fields: `target`, `lang`,
`role` (`source` or `translation`), `label` (the AI translation label on a derived language, else `null`), `rubric` (version and sha256 of the
rubric file), `pack`, `film` (`mp4_sha256`, `path`), `evidence`, `items` (each with `id`, `dimension`, `status`, `blocking`, `measured`,
`threshold`, `cites` and `fix` with who acts), `dimensions` (a score and failure count per dimension), `verdict` and `blocking_fails`. The
report's sha256 therefore names the rubric's and the film's: if either changes, the report changes.

`make` writes the report in-process and journals `make/rubric_written` when its sha256 changes. A blocked report shows as stage `watch`, no
gate, `waiting.review: "rubric"`, on the first failing item's fixer, with every open item's measured value and fix in the text; G5 stays
`waiting`. A ready report shows the usual G5 owner wait plus "the rubric report ... is attached: a proposal, not an approval".

## Who fixes what

Each item's `fix` names who acts: **root** (re-cut, re-mix, regenerate, re-score), the **operator** (narration scoring and word check, the
episode plan's recap) or the **reviewer** (the series fact check). The owner's part is the watch, and the waiver below. `make` never fixes by
approving: it runs only `make.MAKE_ALLOWED`.

## The owner's waiver

```
make-review --root R --slot rubric --target film-NN        # read-only: the report, its sha256, the exact owner command
make-review --root R --slot rubric --target film-NN --record --sha S --waive ITEM[,ITEM] --by OWNER --quote "words" [--reason "why"]
```

`--record` writes `make/rubric_waived` for exactly that report. It is refused (exit 2, nothing recorded) for a stale sha, an item that is not a
blocking `fail` or `not_run` of that report, an empty item list, a blank or draft-marked `--by` or `--quote`, and any item that is never
waivable (the message says "not waivable" before it looks at the failure). A waiver **binds the report sha** (which names the rubric's sha and the
film's mp4 sha) and **lapses on change**: a new cut, a changed rubric or a changed pack makes a new report, and the old waiver names a report that
is no longer current. A waiver never rewrites the report, and a forged waiver event for a label item lifts nothing.

"Owner only" rests on the `--by` and `--quote` text, not on a verified identity (see [make](make.md), "Owner only" means the `--by` and `--quote`
text). `make` never runs `make-review`, `--waive` or `--record` (`make.MAKE_REFUSED`) and never writes its events.
