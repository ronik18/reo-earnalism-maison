# Growth engine: packaging, retention, benchmark, season, analytics

Built from the growth engine design (`docs/superpowers/specs/2026-12-04-earnalism-growth-engine-design.md`, "Skill changes", "Reference
findings", "Watched findings"), which the owner treats as approved for the build. Every command here is a pure planner or check: it writes
only under the title root's `make/`, never posts, uploads, schedules, spends or calls a provider, and `make` never runs any of them. Each
output is schema-versioned JSON with no clock in it (the same inputs give the same bytes). Every number below is a house target from the
design, observed in the owner's reference videos or set as a proposal; none is proven to cause success. The rubric items that read these
files are advisory and **owner-approved (4 Dec 2026), kept advisory, none blocking** ([quality rubric](quality-rubric.md), "Growth engine advisories").

Cadence, Shorts count, AI disclosure and reach rules: [distribution strategy](distribution-strategy.md) (12 Dec 2026).

## Packaging (`eav packaging`, `eav packaging-pick`)

```
eav packaging --root R --film N --lang bn --title "<export title>" --hook "<hook line>" --still S [--subject "<the one subject>"] ... [--options in.json]
eav packaging-pick --root R --film N --title 1-3 --thumbnail 1-3 --by <owner> --quote "<owner's words>" --sha <options sha256>   # an owner's pick
eav packaging-pick --root R --film N --title 1-3 --thumbnail 1-3 --delegated --reason "<why>" --sha <options sha256>   # the skill's pick
```

Writes `make/packaging/film-NN/options.json` (schema `eav.packaging/1`) and nothing else: 3 title options and 3 thumbnail variants, each
with a one-line reason. Without `--options` (an authored `eav.packaging-input/1`: 3 titles and 3 thumbnails with text, still, subjects and
reason) the options are built from the title and hook only: "title: hook", "hook | title", the plain title (the control); thumbnails carry
the title's first four words, the hook's first four words, and the picture alone, cycling the chosen stills. Nothing else is invented.

Checks (pass / fail / not_run): title visible length per language (grapheme clusters; en 10-70, bn 6-60, else 8-70); one subject (as
declared with `--subject`; undeclared is `not_run`, never guessed); at most 4 words; legible at 168 px (the text is fitted into the
thumbnail band with thumbnail.py's fonts exactly as `thumbnail.render` fits it, scaled to 168 px wide: a fitted em of at least 10 px and
at least 6 px of strongly inked rows); Bengali shaping (libraqm present, no character drawn as the font's missing-glyph box, every
consonant-virama-consonant conjunct shaped narrower than its parts, i.e. really fused); no logo (`thumbnail.logo_asset_path()` stays None;
the protected logo rule is unchanged). Use YouTube's own title/thumbnail test where the account has it.

The pick is `pick.json` (`eav.packaging-pick/1`), bound to the options file's sha256: a new options file un-binds the old pick. **The skill picks** (owner, 23 December 2026): among options with no failing check, the one true to the film with the search phrase first; the record says the skill picked and why, never replaces an owner's pick, and the owner may change it. No paid scorer while spending is zero.

## Retention plan (`eav retention`)

```
eav retention --root R --film N --input retention.json [--shots-dir D] [--loop-reuse-max 2]
```

Input `eav.retention-input/1`: `cold_open {at_s, line}`, optional `promise {at_s, line}`, `beats [{at_s, kind: rehook|reveal|question,
line}]`, `chapters [{at_s, title}]` (episode markers count as cards), optional `concepts [{name, device: analogy|number|none}]`, `end_line
{line, next}`. The timeline is the film's scene shot plans (`film/film-NN/shots/<scene>.json`, scene-id order, scenes end to end), or
`duration_s` before they exist. Output `make/retention/film-NN.json` (`eav.retention-plan/1`) with findings for each rule:

| Rule | Target |
|---|---|
| `cold_open` | the strongest line within the first 30 s |
| `rehook_spacing` | no stretch longer than 180 s without a new beat (cold open, beats, chapter cards and the end line are beats); every longer stretch is flagged with its span |
| `chapter_cards` | on a film longer than 6 min: a card every 3-6 min, and no 6 min at either end without one |
| `loop_reuse` | one motion asset (a plan's `asset`, else a Wan shot's subject) on screen at most 2 times (`--loop-reuse-max`) |
| `end_line` | the end line names the next episode (`next` appears in `line`) |

`retention.check(plan)` is the pure check the rubric calls.

## Reference benchmark (`eav benchmark`)

```
eav benchmark --root R --film N [--metrics measured.json]
```

`references/reference-benchmark.json` (`eav.reference-benchmark/1`) holds only the design's findings, every target `source: observed`,
`proven: false`: shot length median in 2-6 s; music ducks under voice; one analogy or number per concept; chapter card every 3-6 min;
cold open by 15 s; stated promise by 50 s; no stretch over 180 s without a re-hook; a next-episode pointer. `measure` reads the retention
plan and the qc report's per-scene voice-over-music margin (all scenes `music_ok`); `--metrics` adds what was measured elsewhere. Each
target is pass, fail or not_run (not measured, never a pass). Output `make/benchmark/film-NN.json` (`eav.benchmark-report/1`). A pass
predicts nothing; recalibrate on the first 10 published videos' retention curves.

## Season plan (`eav season`)

```
eav season --root R --input season.json [--outline outline.md]
```

Input `eav.season-input/1`: `title`, `languages`, `episodes [{n, title | titles {lang}, film}]` numbered 1..N (or the episodes of a series
outline), `slots {lang: {weekday, time, tz, start}}`, optional `shorts_after_days [a, b]` (default 2 and 4). Output
`make/season/season.json` (`eav.season/1`): one playlist per language, one episode a week per language on its fixed slot (dates from the
first slot day on or after `start`), and per episode two Short slots. A plan only: nothing is scheduled or posted.

Shorts: `reel.py` already makes a native vertical cut (1080x1920 from its own Wan clips, never the letterboxed film), so each Short slot
names the `reel` route; this adds only the plan and the loop-close rule (`season.check_short`). Short a ends on an open loop (the reel's
`loop_close` re-enters the hook); short b ends on the next episode: the reel recipe keeps calls to action out of the voice, so its
script's `next_pointer` (for the post and the end screen) must name the next episode (its title or number, in any script's digits). The
last episode's Shorts both end on an open loop.

## Weekly analytics (`eav analytics`)

```
eav analytics --root R --csv studio-export.csv [--signups signups.json] [--week 2026-W49] [--out report.json]
```

A YouTube Studio CSV export (no API): columns are found by header aliases (content/video id, title, format, impressions, CTR, views,
average view duration, average percentage viewed, subscribers gained) and any may be missing (listed in `missing_columns`; their checks do
not run). A BOM, `;` or tab separators, thousands separators, a decimal comma and the "Total" row are handled. Signups come from Maison's
`funnel_report` by campaign as `{video id or title: n}`, else they are unknown. Report `eav.analytics-report/1` in `make/analytics/`: the
per-video table; vanity fingerprints (views at least twice the median, under 25 % viewed or under 30 s, no signups); under 10 videos the
caution that every difference is noise; and ONE decision for the week: **stop** a format (3+ videos under half the median % viewed, no
signups), else **repackage** the most under-clicked well-watched video (CTR under 0.75 x median while % viewed is at least the median),
else **keep**; under 10 videos it is always keep. The decision is advice for the owner; nothing is changed.
