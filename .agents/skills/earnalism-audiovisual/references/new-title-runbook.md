# New-title runbook (one page)

**No person in the review loop (owner, 24 December 2026; [autonomy](autonomy.md)).** Where this file says the owner or a person reviews, listens, watches, picks or signs off creative work, that step is met by an independent review (`review/independent/*.json`, `eav.independent-review/1`, `eav/indreview.py`): a reviewer that did not make the work, named as itself, bound to the sha256; a model is said to have heard only through a validated audio check for that language, else the record says `listening: nobody` and the publish verdict says so. Publishing, spending, rights, waivers and scores below a pass mark stay the owner's own words.

For a new book, in order. Each step names the command, the owner gate, and where compute is reserved.
`python3 -m eav.cli <command> --help` is the authority on flags; `Next:` after every command is the only next step.
Reserve means the job's forecast goes on the ledger when `job` builds it, before anything runs; `import` (or
`exchange-collect --units`) settles it at the CU Colab shows. Caps: the title's lifetime cap in `title-caps.json`
(60 CU unless the owner sets another number; বিচারক is 100), 100 CU per month across titles.

**Modal instead of Colab** (any `stills`, `music`, `narration`, `film_clips`, `retouch` or `edit` step below; owner approval 29 Nov 2026; since the owner's 9 Dec 2026 "Consider no cap on modal." (rates.json `modal_month_cap_usd_source`)
the caps are the code ceiling: US$100000.00 a month shared by all titles (`modal_month_cap_usd` in rates.json),
and US$100000 per title (`modal_title_cap_usd`; the same US$100000 in every `modal_title_cap_usd_overrides` entry)): build as for Colab, then `python3 -m eav.cli modal-request <job_id> --root R
--colab-units <CU, 0 if none>`; root commits the request with the ledger and pushes the integration branch; the
`modal-jobs` workflow runs it; then `modal-fetch` and `import`. It refuses when the month's Modal spend (the latest bill
recorded with `modal-reconcile --usd <US$> --month YYYY-MM`, plus every estimate settled after it, plus every open
forecast) or the title's lifetime Modal spend plus the job's worst case would pass a cap; a rates.json without either
cap, or an unreadable bills file, refuses too. Settle each run from the bill with `modal-settle`. `film_clips`,
`retouch` and `edit` run on the GPU their build manifest prefers (an A100 first, its L4 fallback) and are refused
past 3 hours; a job staged for the Colab exchange is never requested on Modal. Details: `references/modal-route.md`.

## Before the first render (saves rebuilds; ledger PI-0185, PI-0188)

0. Rights first: list every outside file the film will use, register and clear each in `rights/assets.json` (agency or
   maker host, licence evidence, `commercial_use: "yes"`), then `film-check --stage picture --rights ... --input ...`.
   An uncleared source is replaced now, before anything is rendered with it (LR-047).
1. Settle with the owner, on stills made from this film's own frames: the watermark (`bookends.md`: the small emblem),
   the references card's type, and the end sequence with its next-video preview. Changing one of these later rebuilds
   clips.
2. Keep every label and caption clear of the emblem's box (top right, 112 px plus its 48 px margin at 1080p) in the
   shot specs, not by a later fix.
3. Run `eav film-check --stage <picture|clip|handoff|assembly|master>` at each stage; a finding stops that stage.
4. Retrieve the lessons for the stage in hand from `references/intelligence/ledger.jsonl` (`eav/intelligence.py query`);
   do not re-read the whole programme.

## Autonomous run (`orchestrate`)

`python3 -m eav.cli orchestrate --root R` prints one line per scene (its state, who it waits on, the next action) and
the caps, and writes `R/orchestrate/summary-<YYYY-MM-DD>.md` (UTC day, at most 30 lines); it runs nothing.
`orchestrate --root R --run [--parallel N]` advances every scene until each waits on someone, then writes the same
summary. Exit 0; 3 when a cap stopped a build or a Modal request, or a film's priced figure passes the Modal cap left
(net of its own spend) without the owner's `film-estimate --record`; 2 when another orchestrate holds the root
(`R/.orchestrate.lock`). Every title's stills, film_clips and music wait until the whole film is timed and priced: an
untimed scene or an estimate error is an operator wait (`estimate_hold`, exit 0), never an owner cap.

One checkout at a time (ruling, 29 Nov 2026): the ledger lock holds within one checkout only, so Colab bookings
through orchestrate happen in one checkout at a time. Pull the ledger (git pull of the branch holding
`production/audiovisual/allowance-ledger.json`) before `orchestrate --run`, and commit and push the ledger right after.
`orchestrate --run` prints this reminder whenever it reserved Colab CU. (The Modal caps are re-checked by the
workflow against the merged ledger.)

Settings, `R/orchestrate.json` (paths relative to it): `{"rates": "../rates.json", "title": "...", "author": "...",
"logo": "<approved lockup>", "end_card": "<approved END>", "burn": false, "parallel": 2, "modal": true}`. `parallel`
is 1-4 (default 2; `--parallel` overrides it): at most that many of the title's Modal requests open at once. Without
`"modal": true` (or for a title root outside `production/audiovisual/` of the checkout) every compute job goes to the
Colab batch. Missing film fields make the scene film the operator's step.

The cheap-film limit (R12, owner, 29 Nov 2026): a scene may plan at most `max_wan_shots_per_scene` shots with
`motion: "wan"`: `rates.json` `film_max_wan_shots_per_scene` (the owner-set value), else 1. The title's own
`R/orchestrate.json` `max_wan_shots_per_scene` may only lower it (the limit is the smaller of the two); a higher
value is refused, pointing at the owner's override. Everything else is a slow glide over a still (cut to a new shot at least every 6 s, so R1-R3 hold). `plan-shots`
refuses a plan over the limit, naming the shots and the limit, and prints the scene's estimated US$ beside the rule
codes (the cost line says "estimate, each job priced alone; batching lowers it", every clip of a Wan chain counted).
Only the owner may allow more, at approval, and `orchestrate` can never pass the flag: `plan-shots --approve --by <name> --reviewer <name> --allow-wan-over
<N> --reason "<why>"` (N equals the plan's Wan count; refused if the plan is within the limit; recorded in the
approval). Plans approved earlier are not re-judged. The limit counts shots, not clips.

Its inputs are the operator's, by convention; it never writes creative input: `R/specs/<scene>.stills.json`,
`R/specs/<scene>.film_clips.json` and `R/specs/<scene>.music.json` (each with `"scene"`), and
`R/specs/<scene>.cue.json` `{"tonic": "D", "fx": "specs/<scene>.fx.json"}` (the fx path relative to R).

What it runs, only these commands: `scene-timing`; `plan-shots` without `--approve` (prints R1-R3, R12 and the scene's estimated US$); `job <kind> --spec
specs/<scene>.<kind>.json --job-id <slug>-<kind>-<scene>` (film_clips: `<slug>-film-clips-<scene>`; job ids are
unique across the shared ledger, so the title slug is in them; a first attempt, so a used id is held for the owner,
never `-rN`; ids already on the ledger are never renamed, and a scene whose kind already has an id of the older
form `<kind>-<scene>` or `<kind>-<scene>-rN`, in any state, closed and superseded included, is held for the owner to
name the fix id); `modal-request <job> --colab-units 0` when choosing the route finds Modal
configured and the month's and the title's Modal spend plus the job's worst case within both caps; `cue --pick
--tonic`, then `cue --fx` (the recorded feedback applies); `film --shots --scene`; `qc`. Anything else is refused
before a process starts.

Where it stops: the reviewer's plan approval; the independent reviewer's still picks (contact sheets `stills/<job>/`)
and review of each scene film (`review --verdict accept --independent-review`); a `changes` verdict until cue feedback is
recorded (then it re-mixes and films the scene again); a cap (a `job` that exited 3 is held for the rest of that UTC
month); a used job id; KEEP spans of an earlier narration (the owner decides; it never passes `--void-keeps`); jobs for
Colab, batched into a new prompt file per run that queues any,
`production/audiovisual/codex-prompts/owner-colab-batch-<YYYY-MM-DD>-<HHMMSS>-<slug>-<n>.md` (named by its batch id,
holding that batch's jobs only; no signed URL, never `exchange.json`; once written, never rewritten; a file a crash
left unwritten is written again later under its recorded name with its recorded jobs only). A job is put in exactly
one prompt, its batch's: later summaries say "Colab batch <prompt file> handed over; import its results when the Codex
run reports back. Do not hand it over again." and never put it in another prompt; the operator copies the notebook and
`inputs.zip` the summary names to the Drive folder first, and commits the prompt with `record.json` (Codex reads it
only once pushed). A used prompt stays in codex-prompts/ until its jobs are imported or closed: once orchestrate has
journalled a prompt as written (`colab_prompt_written`), it never writes it again, even when the file is gone. Only
jobs whose `job` build orchestrate journalled are routed: a job built by hand (a fix id the owner named) is "held:
job X was built outside orchestrate; import, close or supersede it yourself", never filed for Modal nor put in a
prompt. Only
the owner's `close` or `supersede` frees the scene, and its next build then needs a fix id from the owner; Modal request files, which it never commits or
pushes: the summary lists them, "commit and push these on the integration line to run them"; imports (operator, with
the CU shown); once every scene is accepted, `bundle-audio` (operator) and rights clearance (owner). It never stages
or publishes. A step a crash interrupted is rerun at most once, and only if the next scan still yields that exact step
(its caps, holds, parallel limit and owner gates apply); interrupted twice, it is an `error` for the owner, and an
interrupted `film` is never rerun once the owner has reviewed the scene (`references/production-record.md`). That
`error` has no command to clear it: it goes once the scene's state moves on (the operator runs the step by hand, or
the owner decides otherwise), because orchestrate then no longer yields that step.

## Read and Listen (platform import), then Watch

| # | Step | Command | Owner gate | Compute |
|---|---|---|---|---|
| 1 | Cleared text from Maison | server: `python manage.py export_audiovisual_source <slug> --out src.json`, then `python3 -m eav.cli init src.json --root R --slug S` | none cleared, no work (`init` refuses) | 0 |
| 2 | Scenes | `python3 -m eav.cli plan --root R` | none | 0 |
| 3 | Narration, per scene | Parler title with approved narration: `python3 -m eav.cli scene-voice <narration job> --root R --film 1` (0 CU, replaces Eleven), then `python3 -m eav.cli film-estimate --root R --film 1 --rates rates.json` before any job. Otherwise (Eleven; orchestrate builds no stills until every scene is timed) `python3 -m eav.cli split-passages --root R --out O film-01`, then `python3 -m eav.cli import-take --root R --scripts S --audio A ...` (ElevenLabs credits, not CU) | the voice is selected by independent review; 3 failed takes of a passage go to it too | 0 CU |
| 4 | Scene timing and paper edit | `python3 -m eav.cli scene-timing --root R --film 1 --scene <id>`, then `python3 -m eav.cli plan-shots --root R --film 1 --scene <id>` | `plan-shots --approve --by --reviewer`: Claude plus an independent reviewer, before any generation; over the Wan limit (R12) only with the owner's `--allow-wan-over N --reason` | 0 |
| 5 | Period check of the world bible | `python3 -m eav.cli lookbook-check --root R` (exit 1 on a period-wrong term; fix the bible first) | a held term needs the owner's reason in `picks/gate-overrides.json` | 0 |
| 6 | Stills (3 candidates per shot; 1 for a Parler title, `stills_candidates`, 30 Nov 2026; a spec with `"scene"` takes the title's count) | `python3 -m eav.cli job stills --root R --rates rates.json --film 1 --spec stills.json` -> Colab -> `python3 -m eav.cli import` -> `python3 -m eav.cli pick` | owner runs Colab (`RUN = True`); a reviewer checks every candidate at full size | **reserved at `job stills`** (A100 jobs carry an L4 fallback and reserve the dearer run) |
| 7 | Picks into the scene | `python3 -m eav.cli adopt --root R --spec adopt.json --scene <id>` | the independent reviewer's picks | 0 |
| 8 | Wan shots and depth maps | `python3 -m eav.cli job film_clips ...` -> Colab -> `import` (motion gate); a cut-short job: `job film_clips --resume <job_id> --from <download>` | owner runs Colab; re-running a finished job is refused (Drive manifest, ledger or record), build a new fix id | **reserved at `job film_clips`** (A100 jobs carry an L4 fallback and reserve the dearer run; on an L4 one session renders what fits, the rest by `--resume`); a resume reserves its rest |
| 9 | Sound effects (optional) | `python3 -m eav.cli job sfx ...` (CPU only) | refused until `rates.json` has a sourced `units_per_hour_cpu`, which is pending from the owner | reserved at `job sfx` once the rate exists |
| 10 | Music and cue | `python3 -m eav.cli job music ...` -> `import` -> `python3 -m eav.cli cue --root R --scene <id> --stems <music job> --pick --tonic D` | owner runs Colab | reserved at `job music` |
| 11 | Scene film | `python3 -m eav.cli film --root R --shots --scene <id> --logo L --end-card E --title T --author A` | none | 0 |
| 12 | Checks | `python3 -m eav.cli qc --root R` (includes the `faces` gate and `qc/<scene>-faces.jpg`) | the minute anomaly review in `SKILL.md`; independent review of the first package | 0 |
| 13 | Audio to Maison | `python3 -m eav.cli bundle-audio --root R --out B`, then `attach_audiovisual_audio stage` | the completed clearance record needs no approval; publish only when told and where told | 0 |

Fixing a defect costs a re-run. Job naming (owner, 29 Nov 2026): a first attempt carries no `-rN` suffix; `-r1`
is the first fix, `-r2` the second, and so on (a tail stays: `x-r1-house` fixes `x-house`). A fix job is a new job
and settles on its own figure. `job <kind>` refuses a new `-rN` id unless an earlier job of its lineage (the id
without `-rN`, or with `-r(N-1)`) is on the ledger or in `record.json` ("-r1 means a fix: the first attempt has no
suffix"). `job <kind>` (with `--resume` too) and `exchange-stage` refuse a job id our own records show finished (a
settled ledger entry, or `record.json` showing it imported or collected), naming what they found and the next fix
id; at `job`, a superseded or closed job's id is refused as already used. `cost-report` counts a `-rN` job as a fix;
a historical `-rN` id with no earlier job before it on the ledger (`stills-f01s014-scene-r1`) is listed as a legacy
first attempt, not a fix. Historical ids are never renamed. `cost-report` attributes to a scene only the jobs whose
id names it (`fNNsNNN`);
title-level jobs count in the kind totals, not in the per-scene median.

## What it costs: an estimate, from one scene of বিচারক

Measure your own figures with `python3 -m eav.cli cost-report --ledger <ledger> --title <slug> [--scenes N]`. It sums
settled reservations only (a reserved entry, or a forecast, is not a cost) and prints `N x` the median settled cost per
scene, labelled with how many scenes it rests on. A resumed job is one chain with its resumes: its forecast is the sum of
the chain's reservations and its overrun the chain's settled total above that; a chain with no recorded forecast shows
`n/a`.

**These numbers are estimates drawn from বিচারক scene 14 (f01s014), a single scene; they are not a quote for a new
title.** Settled CU of that scene on the 2026-11 ledger: stills 2.85 (9 jobs, 2 fixes; `scene-r1` and `fix-r1` are legacy
`-r1` first attempts), final Wan clips 5.43 (4 jobs, 2 fixes and 2 legacy `-rN` first attempts, `door-r2` and `fix-r1`;
one settled at 0 because it never ran), music 0.39, and 12.05 for six earlier motion pilots
(`motion-pilot*`) before the clip route settled: 20.72 CU in all. Without the pilots the scene is about 8.7 CU.
A fix keeps its settled figure: `clips-f01s014-fix-r2` settled at 3.43 CU against a 2.13 CU forecast (the
forecast of a later job is kept on the ledger as `forecast_units`; older entries have none, shown `n/a`).
Two pilot reservations (2.9 CU each) are still open and are not counted. Narration is ElevenLabs credits (within
the plan, never CU), so it is outside this table. N scenes x 20.72 CU is therefore an upper estimate; plan on the
caps, and let each job's own forecast decide.
