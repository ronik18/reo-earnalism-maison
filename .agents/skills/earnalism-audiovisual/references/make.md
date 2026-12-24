# eav make: the front door

**No person in the review loop (owner, 24 December 2026; [autonomy](autonomy.md)).** Where this file says the owner or a person reviews, listens, watches, picks or signs off creative work, that step is met by an independent review (`review/independent/*.json`, `eav.independent-review/1`, `eav/indreview.py`): a reviewer that did not make the work, named as itself, bound to the sha256; a model is said to have heard only through a validated audio check for that language, else the record says `listening: nobody` and the publish verdict says so. Publishing, spending, rights, waivers and scores below a pass mark stay the owner's own words.

`python3 -m eav.cli make <source.json> --root R --langs bn,en [--rates rates.json] [--quote]` is one resumable pass over a
title. It validates the cleared Maison export, runs `init` and `plan`, prices the whole run, then hands the film stages
to `orchestrate` until something waits on someone. The output ends with exactly one `Next:` line. Run it again after
whoever was named has acted; there is nothing else to remember (resume is derived from `record.json`, never from the
state file).

**make never approves, spends past a cap, or publishes.** It runs only `init`, `plan`, `split-takes`, `score`, `lang-root`, `adopt` and `orchestrate.run`
(`make.MAKE_ALLOWED`). It never runs or passes `pick`, `--approve`, `review`, `close`, `supersede`, `bundle-audio` (including `--review`),
`bundle-film`, `film-estimate --record`, `make-quote --record`, `make-confirm`, `make-review`, `--choose`, `episodes --approve`, `--by`, `--quote`, `--accept*` (`--accept-score` is the owner's), `--redo`, `import-take`, `eleven` or
`--override*` (`make.MAKE_REFUSED`, checked before any process starts). It reaches Modal only through orchestrate's
`modal-request` (a request file; never `modal-run`), never calls `eleven` (reserve, issue, settle) or any provider (root's step
in the narration loop below) and stages nothing on Maison. Gates are read from owner-written record
events; a hand-edited `make/state.json` cannot pass one.

## The command

| Form | Does |
|---|---|
| `make SRC --root R --langs bn,en` | One pass: `init`, `plan`, quote, then orchestrate until a wait. `SRC` is needed until `R/record.json` exists: a Maison export, or a `.md`/`.txt` file or folder, or with `--series` an outline (with `--slug`, `--source-lang`, `--rights`; [sources](sources.md)). `--langs` takes `en` and `bn` only (default: the source language). |
| `make --root R` | Resume: re-derives every stage and gate from the record. |
| `make --root R --quote` | Prices the run and writes only `make/quote.json` and `make/state.json`; runs nothing, takes no lock file, and refuses (exit 2) while another make holds the root. Before `plan` it writes nothing. |
| `make-quote --root R` | Prints the quote (read-only). |
| `make-quote --root R --record --sha S --by OWNER --quote "words" [--accept-incomplete]` | **Owner only.** Records the owner's decision (see below). |
| `make-confirm --root R --slot treatment+style_pack\|cast\|score_arc [--record --sha S --by OWNER --quote "words" [--choose ...]]` | Recorded with `--independent-review` (subject `make_input`) or the owner's `--by`/`--quote`; read-only without `--record`. Confirms a creative proposal (see [The owner's creative inputs](#the-owners-creative-inputs-p3)). |
| `make-review --root R --slot rubric --target film-NN [--record --sha S --waive ITEM[,ITEM] --by OWNER --quote "words" [--reason "why"]]` | **Owner only** to record; read-only without `--record`. Prints the rubric report and its sha256, and records the owner's waiver of a blocking, waivable item of exactly that report (see [The quality rubric](#the-quality-rubric-p5)). `--slot promo --lang L` reads and records the review of a promo draft. |

Options: `--rates` (default: the `rates` named in `orchestrate.json`), `--config`, `--parallel N` (Modal requests at once,
1-4), `--monthly-credits N` (default `eleven.MONTHLY_CREDITS`). There is no dry-run flag: `make` always runs real.

Exit codes: 0 a wait held by the owner, root, reviewer, operator or compute (or done); 2 an owner error: the source is not
cleared, another `make` or a hand-run `orchestrate --run` holds the root, bad rates or `--langs`, a failed `init`/`plan`,
a stage interrupted twice; 3 an orchestrate cap that needs the owner. Exactly one `Next:` line ends every run, always a
command or a named person's action.

Concurrency and resume: one `<root>/.make.lock` (flock, non-blocking) per run; a held `.orchestrate.lock` stops make
with exit 2 and writes nothing. Stages are journalled (`make` events `run_started`, `stage_started`, `stage_finished`,
`run_finished`; before `record.json` exists they sit in `make/journal.jsonl` and are replayed into the record). A stage
started but not finished is rerun once, and only if the next derive still yields that exact argv; interrupted twice it is
a stage error for the owner. A half-made `init` (record without `source.json`) is an error, never a second `init`.
Film-stage crashes are orchestrate's journal, untouched.

## Stages and gates

Stages (`makestate.STAGES`) run in order; a gate is passed only by the owner event named here, re-derived every run.

| Stage | Gate | Who acts | Passed by |
|---|---|---|---|
| `source` | G1 | owner (book production clears a Maison export); for `text` and `series` the owner, and for a series' fact-check the reviewer first | a Maison export: its clearance evidence (`public_domain_evidence`); an uncleared source stops at exit 2 and names `earnalism-book-production`. `text`/`series`: the owner's `eav.source-rights/1` file bound to the input sha and every active region (series: the reviewer's `factcheck.json`, then the owner's `owned_original` sign-off). make never writes either; a changed text reopens G1 and needs the owner's `rebase-source` ([sources](sources.md)) |
| `init`, `plan` | | make | `init` and `plan` themselves |
| `quote` | G2 | owner | the three creative-input confirms (below) first, then `make-quote --record` on the current quote sha; passes again if `makequote.drift` is empty |
| `narration` | | make (split, order, score), then root (integration line: reserve, issue, settle, import against the order) | make never generates narration, never reserves, issues, settles or imports (below) |
| `voice_listen` | G3 | reviewer | `_approved_voice`: an independent review of the current takes (`narration_takes`), or the owner's approval |
| `film` | G4 | reviewer (plan-shots), then operator/compute/root | the reviewer's `plan-shots --approve`; `standing` is reserved and never set by make |
| `watch` | G5 | reviewer | `episodes --approve --independent-review` (`episodes.approval_in_force`) |
| `publish` | G6 | owner (rights clearance) | never passed by make; it stages and publishes nothing |

Order of waits `pick_next` uses (`make.RANK`): error, cap, owner, root, reviewer, operator, compute. An owner wait always
outranks a runnable step. **Idle rows:** a step with no argv, no one named and neither `error` nor `cap` is idle
(`make.is_idle`, for example a scene already cut and passed qc). It is chosen only when nothing else is open and is never
printed as a wait. `run` loops the orchestrate hand-over until a derived wait, a cap, a stall (orchestrate ran nothing and
no one waits: an operator row asking to report it) or `MAX_STEPS`. No idle operator row shows in `Next:` or the goldens.

### The narration loop (P4) and the titles it leaves alone

For a P4-aware title `make` runs the loop of `narrloop.next_action`, one pure decision per film (and per derived language
on its child root, [languages](languages.md)). **Who acts on each action:**

| Action (`narration.<lang>.action`) | Who acts | What happens |
|---|---|---|
| `split` | make (or root when the cast needs voices) | `split-takes <film> --root R --out R/make/narration/takes-<film>` (`--title`/`--author` from `orchestrate.json`, `--closing` from its `"closing"`); `--assign-voices` only once the owner confirmed the cast, else root's wait |
| `order` | make writes, root acts | writes `make/narration/order-NNN.json` in-process (`narrorder.write`, journalled `make/narration_ordered`: `lang, n, sha256, kind, takes, max_credits`); the first order carries every take and frame |
| `await` | root | one open order blocks the whole root. Root runs `eleven reserve --order`, issue, generate, settle and `import-take --manifest` (`--redo-of` for a redo). An unreadable order, or an order sidecar `order-NNN.sha256` with no order, is also root's wait |
| `score` | make | `score <job> --root R` once the order is imported |
| `words` | operator | only when `rates.json` names an `asr` rate; no rate exists, so it never runs (P4 ships without ASR) |
| `redo` | make writes, root acts | a redo order for a failed line, only with a decided reserve above 0 and never past the 3-take cap (`eleven.MAX_ROUND`) |
| `listen` | reviewer | G3 at `voice_listen` |
| `accept` | owner | below the gate with nothing left to order: `bundle-audio --review` and `--accept-score <the exact score>` |
| `requote` | owner | the decided allowance cannot cover the first pass: `make-quote --record` |
| `held` | root | the takes plan is unreadable, the translation is unlabelled, or the plan is of another language |

### The `"closing"` key of `orchestrate.json`

`split-takes` needs the exact spoken closing words (its `--closing` is required and never defaulted), and `make` never
invents them. `orchestrate.json` takes an optional top-level `"closing"` key: a plain string, the words exactly as the
narrator says them. It is one string for the title's source language, not a per-language map.

- **Present (non-blank):** `make` appends `--closing <the string>` to its `split-takes` argv. `"title"` and `"author"` in
  the same file are passed the same way as `--title` and `--author` when present; when absent `split-takes` reads them from
  the source.
- **Absent or blank:** make waits on the operator, who writes `"closing"` in `orchestrate.json` (a frames wait); then make
  splits. It never invents one. The quote prices those frames only once the key exists.
- **Before the first quote (P6).** On a title marked `make/p6_aware` (journalled on make's first run of the title, before
  any `make/quote_decided`; the same first-run rule as `make/p4_aware`) whose narration runs through the loop, this
  operator wait comes at stage `quote`, after the owner's input confirmations and before the owner's first G2: the first
  quote the owner decides already prices the closing's characters, so G2 never reopens for them. The wait text names the
  same `"closing"` key and ends "so the whole-run quote prices them before the owner decides it (G2)". A title without
  the marker (every committed golden) keeps the frames wait after G2 at `narration`, word for word.
- **A derived language** has no `"closing"` here: its title, author and closing come only from `translations[lang]` of the
  corrected export (the child root's `source.json`), and a missing one is a wait naming the field and `translations[lang]`.
  The source language's `orchestrate.json` values are not reused for it.

**Redo only within the reserve.** A redo order needs a decided reserve above 0 in the owner's quote: the optional
`rates.json` `eleven_redo_share` (production `rates.json` carries `eleven_redo_share` 0.15, from the owner's approval of 3 Dec
2026), priced as `ceil(first-pass credits x share)`. Without the key every redo goes to `accept` (below the gate, the owner's words).
First-pass leftovers are never used for redo, and a take is never voiced past 3 takes.

**The order.** `eav.narration-order/1` (`narrorder`): `n`, `title_slug`, `edition_id`, `lang`, `role`, `label` (**AI
translation** on a translation), `target`, `kind` (`first` or `redo`), `takes_plan` (`path`, `sha256`, `job_draft`),
`redo_of`, `takes` (`take_id`, `round`, `reason`), `max_credits`, `room`, `pauses` (a guide only) and `quote_sha256`. It is
not an approval: no `by`, `quote`, `approved` or `decision` key at any depth, and no reason beginning `owner:`.
`order-NNN.sha256` beside it holds the sha256 of its bytes. `narrorder.build` refuses an order over the room, a round over
`eleven.MAX_ROUND`, or an unlabelled translation.

**The allowance** (`narrbudget`, read only): `approved` is the owner's decided `make/quote_decided` for that language (None
for a hand-edited or drifted quote); `spent` and `room` count this language's ledger rows; the room is the smaller of what
the decision leaves and what the account's ledger leaves (`eleven.reserve`'s own rule, with `eleven.FLOOR`). An order never
names more characters than the room.

**Root's step.** `eleven reserve --order PATH` reads only a make-written, sha-checked order. It refuses on any mismatch (a
missing sha, a stale takes plan, another title, edition, job draft or language, a take the order does not name, a different
round or `--redo`, a row already reserved outside the order, or tagged characters over `max_credits`) and writes nothing then.
It spends nothing by itself: it writes only the ledger row `reserve` always wrote; `--redo` may be omitted (the order's
reasons apply). Reserve, issue, settle and import stay with root: ElevenLabs is the integration line's.

**Words check (R9).** `narrloop.words_flags` is built (pure, over operator-supplied transcripts at
`make/narration/transcripts-<job>.json`, a take with no matching transcript is `not_run`, never a pass), but with no `asr`
rate the loop never waits on it: P4 ships without ASR, and those lines go to the independent review.

**make never approves narration.** G3, `bundle-audio --review`, `--accept-score <exact score>` and every owner command
stay the owner's. `MAKE_ALLOWED` is `init`, `plan`, `split-takes`, `score`, `lang-root`, `adopt`. `MAKE_REFUSED` adds
`--redo`, `import-take`, `eleven` and `bundle-audio` to the older refusals (`--choose`, `make-confirm`, `make-review`, `--record`, `--quote`
and orchestrate's refused flags and prefixes), checked before any process starts; `score` takes only `--root`, `adopt` never
`--reason`. G3 is passed only by `_approved_voice`, the owner's approval of the current takes. A forged `quality/accepted`
event can move the wait (from the owner's accept to G3) but never passes G3; `make/state.json` is never read for a gate.

**What marks a title as P4-aware.** `make` writes the `make/p4_aware` journal event on its first run of a title (no
earlier make run) while the title has no narration (no narration job, no ElevenLabs ledger row of its title and edition);
for a new title it is journalled before the record exists and replayed at init. A title without it keeps its pre-P4 narration
wait and G3 exactly: root generates and imports, then G3, and make never splits, orders or scores it. A title an earlier
make ran, or whose narration root already started, has no marker. The four committed goldens stay on that path.

**In `make/state.json`:** `waiting.lang` names the derived language a wait belongs to (the wait text starts `<lang> (AI
translation): `); `langs[].status` is `pending_p4`, `held_no_text`, `unaligned`, `active` or `done` ([languages](languages.md));
`narration.<lang>` holds `round`, `order`, `job`, `score` and `action` (one of `split, order, await, score, words, redo,
listen, accept, requote, held`).

### Current behaviour flagged for root's review: G2 reopens once per title

Before narration there is no measured timing, so the first quote prices the films on provisional timing; on a real title
no shot plan meets R1-R3 on provisional timing and the film has no figure: the quote prints `Film N (Modal/Colab): not priced until timing is measured`, never US$0
or 0 CU. While any film is unpriced the Modal and Colab total lines print `incomplete (film N not priced until timing is measured)` and `cap check pending until film N is priced`, with no total and no cap comparison (the ElevenLabs line keeps its own rule; once every film is priced the totals print numbers as before). quote.json keeps numeric 0 with `priced: false` and its numeric totals (the INCOMPLETE line names `film figure: not priced until
timing is measured`, so `--record` needs the owner's `--accept-incomplete`). Once scene timing is measured, the figure
changes, so G2 reopens and the owner runs `make-quote --record` a second time on the measured quote. That second record
also decides the film-estimate hold on the identical figure. The committed goldens show the owner waits in order: the three creative-input confirms (treatment+style pack, cast, score arc), G2,
G3, G2 (measured), stills pick, G5, G6. Every title does this once; it is how Tasks 3 to 5 behave, not a design choice
made for the owner.

## The owner's creative inputs (P3)

After `plan`, `make` proposes what P1 and P2 left hand-made, in-process (journalled as `stage_started`/`stage_finished`
with argv `["propose", step]` and the event `make/input_proposed` per new proposal file). The proposals are files under
`<root>/make/inputs/`: `treatment.json`, `style-pack.json`, `cast.json`, `score-arc.json` (status `proposal`, decision
`null`; [style packs](style-packs.md) has what each holds). **A proposal is never a decision.** There are three owner
confirm waits, in this order, each before G2 and each refused until the earlier is confirmed:

1. `make-confirm --root R --slot treatment+style_pack`: one approval binds both the treatment and the style pack
   hashes (`--slot treatment` and `--slot style_pack` are aliases of it).
2. `--slot cast`.
3. `--slot score_arc`.

Shapes (the `Next:` line prints the exact command with the current sha):

```
make-confirm --root R --slot treatment+style_pack                       # read-only: prints the proposal and the command
make-confirm --root R --slot treatment+style_pack --record --sha S --independent-review [--choose PACK]
make-confirm --root R --slot cast --record --sha S --independent-review [--choose "speaker=label,..."]
make-confirm --root R --slot score_arc --record --sha S --independent-review [--choose vcsl|ace-step]
```

Each wait is `waiting.on` `owner`, gate `null`, `waiting.input` the step (`treatment`, `cast` or `score_arc`). While a
proposal is missing or stale the wait is on nobody: run `make` again. Each slot's `inputs[slot].status` is `proposed`
until the owner's `make/input_confirmed` event binds the current proposal sha256; a hand-edited `state.json`, a proposal
edited afterwards or a changed upstream input (source, pack, roster, plan, an earlier slot) reopens the wait. An
incomplete cast (a speaker with no qualifying voice, R5) names what is missing and who supplies it.

Consumers read the confirmed input through `makeinputs.resolved()` / `resolved_doc()` (the proposal with the owner's
`--choose` applied). `makeinputs.require` refuses an unconfirmed or stale proposal, naming the exact `make-confirm`
command, and returns `None` for a title with no proposal, which behaves exactly as before P3. A pre-P3 title (the
owner already decided G2, there is no proposal file and no `input_confirmed` event) waits unchanged; a title that has any
proposal is reopened. Once confirmed: the stills prompt gets the pack's prefix (and the job records the pack id,
version and sha), `eleven split-takes --assign-voices` uses the confirmed cast, `job music --local` and `score-arc`
use the confirmed route, and `plan-shots` prints soft `P?:` pace lines. `make` never runs `make-confirm` or passes
`--choose`; the owner does.

**What marks a title as pre-P3.** A title that `make` started or ran while its quote was still undecided carries the
`make/p3_aware` journal event, so it can never later be treated as pre-P3: its three confirms are required, and they hold
only while the inputs they are bound to are unchanged (a changed source, pack, roster, plan or earlier slot reopens the wait). The
marker is written only by `make`. A title started by hand with `eav init` and `plan`, and given only `make --quote` and
`make-quote --record`, has no marker and stays pre-P3: its P3 confirmations are not required. Titles started or run through
`make` are covered; `eav init` is deliberately unchanged. Related: when the whole-run quote cannot be built, `make` writes
`make/quote-error.json` and G2 waits (never passes on a stale `quote.json`), and a paid music job is refused under a
confirmed local (VCSL) route.

## The quality rubric (P5)

Before a finished film is reviewed (G5), a **P5-aware** `make` evaluates it against the rubric in
[`references/quality-rubric.json`](quality-rubric.json) (schema `eav.quality-rubric/1`, design §4.8) and attaches the report to the owner's
watch. The rubric is a **proposal**. It reads reports the toolkit already writes (shot scores, the film score, the qc report, the episode
score, the narration score, the caption check, the licence records, the label), it never approves, waives or publishes, and its words are
`ready_for_owner` or `blocked`, never `passed` or `approved`. A failing blocking item **holds** G5 and names the fix and who acts; a
clean report still waits for the owner's `episodes --approve`, and a hand-written report or a hand-edited `make/state.json` moves nothing
(make evaluates again on every run).

- **Which titles.** A title is P5-aware only when `make` wrote the `make/p5_aware` journal event on its first run, before it had a film
  (the same rule as `make/p4_aware`). Any other title keeps its G5 word for word.
- **The report.** `make/review/rubric-<film>.json` (schema `eav.rubric-report/1`) with `rubric-<film>.sha256` beside it, written in-process
  by make (the child root's own `make/review` for a derived language, which is held to its own rubric at its own G5) and journalled as
  `make/rubric_written` when its sha256 changes. The same inputs give the same bytes. Each item has a status: `pass`, `fail`, `not_run`
  (never a pass: on a blocking item it blocks), `owner_accepted` (only where an existing owner event names exactly the measured value) or
  `advisory`.
- **The wait.** Blocked: `stage watch`, no gate, `waiting.review: "rubric"`, on the first failing item's fixer; the text names the report
  and every failing item's fix; G5 stays `waiting`. Ready: the usual G5 owner wait, plus "the rubric report ... is attached: a proposal,
  not an approval".
- **Thresholds are references, not numbers.** An item names the gate it reads (`shotscore.THRESHOLD`, `quality.QUALITY_MIN`,
  `film_quality.FILM_QUALITY_MIN`, `film_quality.DELIVERY_LUFS` and `LUFS_TOL`, `film.SHOT_TP_MAX`, `qc.MARGIN_RANGE`, `episodes.GATE`,
  `episodes.RECAP_S`, `languages.caption_cps`, a path into the confirmed style pack), so a gate that moves moves the rubric with it. A
  style pack may only **tighten** an item (a raised `min_add`, or `blocking: true` on an advisory item), in the rubric file under
  `packs.<id>@<version>`; the pack files are never edited.
- **The owner's waiver.** `make-review --root R --slot rubric --target film-NN` prints the report, its sha256 and the exact owner command;
  `... --record --sha S --waive ITEM[,ITEM] --by OWNER --quote "words" [--reason "why"]` records `make/rubric_waived` for exactly that
  report. It is refused (exit 2, nothing recorded) for a stale sha, an item that is not a blocking `fail` or `not_run` of that report, a
  blank `--by` or `--quote`, and any item that is **never waivable**: every `label.*` item (the AI-translation label, the disclosure, the
  licences, the period check, the fact check). A waiver binds the report's sha256, which names the rubric's and the film's: if either
  changes the report changes and the waiver lapses. `make` never runs `make-review` (`make.MAKE_REFUSED`) and never writes its events.

The items (blocking unless marked; every item is shown to the owner before the rubric binds a real title):

| Item | Reads | Needs |
|---|---|---|
| `picture.shot_scores` | `shot-score` files | every shot at least `shotscore.THRESHOLD` |
| `picture.film_score` | the film's `film_scored` event | at least `film_quality.FILM_QUALITY_MIN` for this exact cut (the owner's `--accept-film-score` of exactly that score is cited) |
| `motion.shot_span` (advisory unless the pack makes it blocking; only with a confirmed pack) | the cut's recorded shot spans | each cut within the pack's `pacing.shot_seconds_hint` |
| `motion.clips_gate` | the motion gate state of each Wan take | none `fail` or `not_run`; `review` is advisory |
| `sound.narration` | the narration job's score and word check | at least `quality.QUALITY_MIN`, a word check run on every take (`not_run` is listed, never a pass), no failed voicecheck (`--accept-score` of exactly the score is cited and never waives a failed voicecheck) |
| `sound.loudness`, `sound.true_peak` | the film's recorded measures | within `film_quality.LUFS_TOL` of `film_quality.DELIVERY_LUFS`; at most `film.SHOT_TP_MAX` |
| `sound.voice_margin` | `qc/report.json` of this exact cut | voice over music within `qc.MARGIN_RANGE` in every scene |
| `story.episodes` | the episode score of this cut | every episode at least `episodes.GATE` (the owner's `--accept-episode-score` is cited) |
| `story.hook_recap` | `film.episodes.json` and the episode score | a recap inside `episodes.RECAP_S` on every episode after the first; a hook on every opening |
| `story.score_arc` | the confirmed score arc | every edge cue is in the scene's music spec (nothing to check without a confirmed arc) |
| `captions.accuracy`, `captions.cps` | the film's WebVTT and film-score's cue sync | `qc.check_captions` clean and every cue on its unit; at most `languages.caption_cps` for the language |
| `label.ai_translation` | the film's `cards.json` | a derived language's cards carry `film.label_line` of the AI translation label; a source film is never asked for one |
| `label.disclosure` | the film's container metadata | the AI disclosure in `comment` and `description` |
| `label.licences` | the cue mixes, the stems' `licences.json`, the stills' release blockers | a verified licence record for every stem, sound and still |
| `label.period` | the world bible and `picks/gate-overrides.json` | no period-wrong term, or the owner's recorded `period:<term>` reason (cited) |
| `label.factcheck` (a series only) | `factcheck.json` beside the outline | the reviewer's, bound to the current scripts, every claim supported |

## The rubric and the promotional drafts (P5)

How a P5-aware title differs, in one place. The items and their thresholds are in [quality-rubric](quality-rubric.md); the drafts in
[promo](promo.md). Both are proposals for the owner; `make` approves, waives, uploads, stages or publishes nothing.

- **The marker.** `make` writes the `make/p5_aware` journal event on its first run of a title (no earlier make run, no film yet; the same rule
  as `make/p4_aware`). A title without it has no rubric hold, no promo row, no `review` key and no `make/promo` folder: every title made before
  P5 keeps its transcript row for row.
- **The rubric hold.** When the film is ready for its review, `make` evaluates the rubric in memory and writes
  `make/review/rubric-<film>.json` (`eav.rubric-report/1`). A blocking item that is `fail` or `not_run` (never a pass) holds G5: stage `watch`,
  gate `None`, `waiting.review: "rubric"`, on the first failing item's fixer, the text naming the report, its sha256 and every open item's fix.
  The owner's `make-review --slot rubric --waive` of a waivable item (bound to that report's sha256) lifts only that item; label items are never
  waivable. A clean report adds "a proposal, not an approval" to the usual G5 wait.
- **The promo stage.** After a language's G5, `make` cuts the trailer, the film-cut reel and the thumbnail of every film in-process, one
  draft set per film named by film index (one film: the set at the draft's top, as before; several: `film-NN/` inside the one draft) and one
  manifest per language (`make/promo_drafted`), then waits on a reviewer: `waiting.review: "promo"`, gate `None`, text "An independent reviewer checks the drafts in `<dir>` (nothing is
  uploaded, staged or published): `make-review --root R --slot promo --lang L --record --sha S --by OWNER --quote "..."`". A blocked manifest waits on
  root and names its problems. One review per language (covering every film's set, bound to the manifest's sha256) blocks G6 and is
  never inherited; the G6 rows then read as before.
- **State.** `waiting.review` (absent, `null`, `"rubric"` or `"promo"`) and a `review` block `{lang: {rubric: {path, sha256, verdict}, promo:
  {path, sha256, status}}}`; both are informational and never read for a gate (the record's events are).
- **The command.** `make-review` is in the command table above and is **owner only** to record: its `--by` and `--quote` text is the owner's, not a
  verified identity. Read-only without `--record`.
- **`MAKE_REFUSED`** now also holds `make-review`, `--waive`, `social`, `bundle-film`, `r2-upload` and `r2-probe` beside the older refusals, checked
  before any process starts: `make` never runs a review, a waiver, a posting kit, a bundle or an upload.

## The quote

`make/quote.json`, schema `eav.make-quote/1`, rebuilt every run from the quote stage on (so drift can be seen); `sha256`
is the sha256 of the quote without its own `sha256`, so the same inputs give the same sha. Fields:

| Field | Meaning |
|---|---|
| `title_slug`, `edition_id`, `source_sha256` | what is priced |
| `langs[]` | one row per language: `lang`, `role` (`source`/`translation`), `ai_translation`, `label`, `credits` (or `null` with `status: "pending_p4"`) |
| `month` | the calendar month the quote was read in; it is in the sha, so a quote read in one month does not match `--sha` in the next (recompute and read again) |
| `eleven` | `credits` (sum of the known ones), `monthly`, `used_this_month`, `open`, `floor`, `available`, `fits` |
| `films[]` | per film: `basis` (`provisional` or `measured`), `estimate_sha256`, `figure_usd`, `figure_cu`, `split` (Modal/Colab); the same `cli._film_estimate` the film-estimate hold uses, not a parallel calculation; on a P6-aware title also `worst_usd` and, once every shot plan is approved, `shotplan` (below) |
| `modal` | `usd`, `title_cap`, `title_spent`, `month_cap`, `month_spent`, `fits`; on a P6-aware title also `worst_usd`, `own_spent`, `minimum_usd` (below) |
| `colab` | `cu`, `title_cap`, `title_used`, `month_cap`, `month_used`, `fits` |
| `inputs` | present only when the title has a creative-input proposal: `style_pack` (`id`, `version`, `sha256`, `confirmed`), `cast` (`sha256`, `confirmed`, `voices`: ElevenLabs credits per voice from `autocast.credits_by_voice`; `[]` until confirmed) and `score` (`sha256`, `confirmed`, `route`, `jobs`, `usd`, `cu`, `basis`, `split`). A title with no proposal has no `inputs` key, so its quote and sha are as before P3 |
| `wall_hours` | GPU seconds plus narration at the narrator's characters per second |
| `complete`, `missing[]` | `missing` names exactly what is unpriced |

**The decided figure bounds the router (P6, root ruling F6).** On a title marked `make/p6_aware` the Modal figure the
owner decides is an upper bound on what the router can reserve for the planned jobs. Each planned job (the film's
stills chunks and film_clips sessions, and a confirmed arc's ace-step music) is priced at
`filmestimate.router_worst_usd`: the worst case `modal_run.plan` gives the job the build writes (the figure
`orchestrate.choose_route` admits and `modal-request` reserves), and `split` routes the jobs at that worst case, so a job
whose worst case does not fit what the title has left goes to Colab exactly as the router sends it. Each film carries
`worst_usd` (its jobs' worst case plus the reserve, which fix jobs never pass: `--within-reserve`); `figure_usd` and
`figure_cu` stay the R1-minimum figure with the sha film-estimate binds, printed as `minimum plan ..., for information`.
The cap check (`fits`) is against the worst case. A quote taken after spending takes the films' own Modal rows
(`cli._film_modal_usd`: pending at their worst case, settled at what they cost) out of the title's spend before the
split and out of the figure after it: `modal.usd` is the worst case less `own_spent`, never below 0, so `title_spent` plus
`usd` is the decided figure and nothing is counted twice. `drift` reopens G2 when a film's `worst_usd` rises above the
decided one. The bound is for the planned jobs; the quote says in words (from the caps it read) that later paid jobs
are bounded by the hard title and month caps and are re-priced on the approved shot plans. A title without the marker
keeps its pre-P6 numbers, quote and sha256.

**The re-price at the shot-plan approval point (P6, F6 second half).** Once the reviewer has approved every scene's
shot plan of a film (`shotplan.require_approved`), the quote adds `films[].shotplan`: the jobs those plans build
(`filmestimate.estimate` over the approved plans, the build's candidates, each Wan shot at its own `wan_res` and the
decided first pass's takes), each at `router_worst_usd`, plus the decided reserve (`worst_usd`), routed as the router
routes them (`split`: Modal while a job's worst case fits the title's room, the rest on Colab), with `fits` (Modal month
room, Colab title and month CU) and `cut`. Within the decided figure (the film's `worst_usd`, or an earlier re-price the
owner decided) nothing reopens and `make` prints one status line beside the decided figure; above it, `drift` reopens G2
(`the approved shot plans' worst case ... exceeds the decided ...`) and the owner's re-decision records `shotplan`; when
`fits` is false, `make` builds no paid job: the owner waits at stage `film` on `Make builds no paid job: ...; cut: ...`
(the Wan clips to drop, most clips first, then how many shots fewer), exit 3. `film-estimate` on such a title prints the
worst case first, the minimum plan's figure for information.

Cap sources (never typed into make code; a test greps `eav/make*.py` for the literals):

- Modal: `budget.modal_caps(rates, slug, known_title_slugs)` over `rates.json`: `modal_month_cap_usd` (US$100, owner 8 Dec 2026) and
  `modal_title_cap_usd` (US$10, with `modal_title_cap_usd_overrides` per title). Spend from the shared ledger
  (`modal_spent`, `modal_title_usd`).
- Colab: `budget.MONTH_CAP` per month and `budget.title_cap(ledger, slug, title_caps)`, i.e. `title-caps.json` beside the
  ledger, else `budget.TITLE_CAP`.
- ElevenLabs: `eleven.MONTHLY_CREDITS` (or `--monthly-credits`), `eleven.FLOOR`, and `elevenlabs-ledger.json` beside the
  allowance ledger (`--eleven-ledger` on `make-quote`).

Completeness. Real Maison exports carry no spoken closing, so a real quote is incomplete until a closing is in
`orchestrate.json` (`closing`) or the export; make never invents one (the missing line reads "the spoken en closing"). A
bn+en quote prices English credits from the English text characters (`translations.en`) when the export carries them,
else the row is `pending (P4)` with `credits: null` and its text is listed in `missing`. With `translations[lang]` the row is priced at exactly the characters its first-pass order carries ([languages](languages.md)); the visuals are priced once. The English row keeps the label
**AI translation** (standing rule) in the quote, the state and the lines. A title with no plan meeting R1-R3 on
provisional timing is also incomplete and says so.

### "Owner only" means the `--by` and `--quote` text

The commands marked owner-only (`make-quote --record`, `make-confirm --record`, `film-estimate --record`, `--choose`,
`episodes --approve`, `--accept*` and the other owner commands) rest on the `--by` and `--quote` text passed on the
command line. They do **not** check a verified identity: the code records whatever name and words are passed, and cannot
tell the owner from anyone else who typed them. The controls are who is able to run commands on the machine and the audit
trail (the journal events and the record keep the `by`, the `quote`, the bound sha and the time). Treat a recorded
decision as the owner's only because the owner's own session ran it.

### The owner's `make-quote --record`

Owner-only: it needs `--sha` (the sha the owner read), `--by` and `--quote`; the flags without `--record` are refused, and
make refuses `--record` and `--quote` itself. It records `make/quote_decided` on exactly that sha. An incomplete quote is
refused naming `missing`, unless the owner adds `--accept-incomplete`; the event then records `accepted_incomplete` and
`accepted_missing`, and only the priced languages are bound. For each film priced on measured timing whose current
`cli._film_estimate` sha and figure equal the quote's row, it also writes `film_estimate/owner_decided` through the single
shared writer `cli.record_film_estimate_decision` (the one `film-estimate --record` uses); films on provisional timing
write nothing. Drift reopens G2 and the hold: if a later quote exceeds the decided figure or credits (`makequote.drift`),
G2 waits again with the reasons in `Next:`; a cheaper measured quote keeps G2 passed.
Drift also covers the creative inputs: a different confirmed style pack or cast sha, or a confirmed score whose US$ or CU rose (for example the owner's `--choose ace-step`, priced through `scorearc.music_jobs`), reopens G2 naming the reason; a cheaper score does not. An unconfirmed cast adds the missing line "cast not confirmed: ElevenLabs credits for the cast are not priced" (the quote is incomplete), and the local VCSL route is 0 CU and 0 US$. In the film stage a locally composed music job is an operator import row in the transcript, not a compute row.

## The state shape P2 and P3 consume (`<root>/make/state.json`, schema `eav.make-state/1`)

Written atomically by `makestate.write` at the end of every `make` run (and by `make --quote`); rebuilt from the record each run. Builders read it; they write only through `makestate.set_input` (P3 slots) or by producing the files named below (P2). Example committed at `tests/fixtures/make/state.example.json` and validated by `makestate.validate`.

```json
{
  "schema": "eav.make-state/1",
  "title_slug": "the-selfish-giant", "edition_id": "e-…", "mode": "real",
  "source": {"kind": "maison_export", "path": "source.json", "sha256": "<hex>", "language": "en",
             "adapter": null, "rights": {"public_domain_evidence": true}},
  "langs": [{"lang": "en", "role": "source", "ai_translation": false, "label": null},
            {"lang": "bn", "role": "translation", "ai_translation": true, "label": "AI translation", "status": "pending_p4"}],
  "stage": "quote",
  "stages": {"source": {"status": "done", "attempts": 1, "run_id": "…", "at": "…"}, "init": {…}, "plan": {…},
             "quote": {"status": "waiting", …}, "narration": {"status": "pending", …}, "voice_listen": {…},
             "film": {…}, "watch": {…}, "publish": {…}},
  "gates": {"G1": {"status": "passed", "evidence": {"stage": "cli", "result": "init", "at": "…"}, "standing": false},
            "G2": {"status": "waiting", "evidence": null, "standing": false}, "G3": {…}, "G4": {…}, "G5": {…}, "G6": {…}},
  "waiting": {"on": "owner", "gate": "G2", "stage": "quote", "next": "eav make-quote --root R --record --sha <sha> --by <owner> --quote \"<owner's words>\""},
  (a creative-input wait instead: {"on": "owner", "gate": null, "stage": "quote", "input": "treatment", "next": "..."})
  "quote": {"path": "make/quote.json", "sha256": "<hex>", "decided_sha256": null, "complete": false, "basis": "provisional"},
  "inputs": {"treatment": null, "style_pack": null, "cast": null,
             "score_arc": {"schema": "eav.score-arc/1", "path": "make/inputs/score-arc.json", "sha256": "<hex>", "version": "1", "status": "proposed"}},
  "run_id": "…", "updated_at": "…"
}
```

- Enums: `stage` and `stages` keys = `makestate.STAGES` = `("source", "init", "plan", "quote", "narration", "voice_listen", "film", "watch", "publish")`; stage `status` ∈ `pending|running|done|waiting|error`; gate `status` ∈ `open|waiting|passed`; `waiting.on` ∈ `owner|root|reviewer|operator|compute|nobody`; `source.kind` ∈ `makestate.SOURCE_KINDS = ("maison_export", "text", "series")`; `mode` ∈ `real|dry_run`.
- Gate map: G1 → `source` (export clearance), G2 → `quote`, G3 → `voice_listen` (approved narration of the current takes), G4 → the `plan_review` steps inside `film`, G5 → `watch` (`episodes_approve`), G6 → `publish` (`rights_clearance`/`bundle`; make never acts).
- **P2 (source adapters, built)** extends `SOURCE_KINDS` with `"text"` and `"series"`, fills `source.adapter = {"id", "version", "input_path", "input_sha256", "evidence_path"}` (null for a Maison export) and `source.rights = {"basis", "public_domain_evidence"}`, and emits the existing `src.json` shape (`cli._validate_export`) at `<root>/make/src.json`; `make` feeds that path to `init`. P2 adds no stage before `source`.
- **P3 (packs, cast, score arc, built)** fills the four `inputs` slots (`treatment`, `style_pack`, `cast`, `score_arc`), each `{"schema": str, "path": str (root-relative), "sha256": hex, "version": str, "status": "proposed"|"confirmed"}` or `null`, only via `makestate.set_input(root, slot, path, schema, version, status=)`. `status` is informational and is never read for a gate: a confirmation is the owner's `make/input_confirmed` event bound to the proposal's sha256 (below). `waiting.input` (one of the four slot names, `on` `owner` or `nobody`, `gate` null) names the creative input a wait is about; it is `treatment` for the first owner step, which covers `style_pack` too. `make` carries slots forward across rebuilds only while the file's sha256 still matches.
- Builders never write `stage`, `stages`, `gates`, `waiting` or `quote` (`set_input` refuses; `validate` rejects unknown top-level keys).

## The dry-run harness (tests only)

`tests/_makeharness.py` walks a title to each owner wait with no network and no spend; the shipped CLI has no flag for
it. A dry root carries `make/DRY_RUN`; `make.check_mode` runs first in `run` and `quote_only`: real mode refuses a runner
with a truthy `stub`, a root holding the marker, and any record event with `detail.stub` true; dry mode takes only a
`stub is True` runner, needs the marker, and refuses a root, rates file or ledger inside this checkout's
`production/audiovisual`, or a record that predates the marker. The harness blocks sockets and `modal`, `gh`, `curl` and
`git push` subprocesses, uses a pinned `tests/fixtures/make/rates.json`, and scripts the owner, reviewer, operator and
root as separate actors who act only when a test says so. Every stand-in writes events with `stub: true`. Goldens:
`tests/fixtures/make/{the-selfish-giant,thakurda,text-giant,series-tides}/golden.json` (24 to 26 rows each, with three creative-input confirm waits before G2; stage, gate, waiting on, next pattern per run;
`EAV_UPDATE_GOLDENS=1` rewrites, and fails under `CI`). The goldens use the pinned US$12 Modal title cap; the real US$10 cap overflowing music to an owner Colab batch is not
scripted. A dry run certifies the order of waits, not real providers. The P6 pilot (`tests/test_make_pilot.py`) walks one synthetic title in en and bn through this harness to the owner's G6 and generates a report of who acts where: [pilot.md](pilot.md).
