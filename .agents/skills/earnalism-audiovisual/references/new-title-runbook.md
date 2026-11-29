# New-title runbook (one page)

For a new book, in order. Each step names the command, the owner gate, and where compute is reserved.
`python3 -m eav.cli <command> --help` is the authority on flags; `Next:` after every command is the only next step.
Reserve means the job's forecast goes on the ledger when `job` builds it, before anything runs; `import` (or
`exchange-collect --units`) settles it at the CU Colab shows. Caps: the title's lifetime cap in `title-caps.json`
(60 CU unless the owner sets another number; বিচারক is 100), 100 CU per month across titles.

**Modal instead of Colab** (any `stills`, `film_clips`, `music`, `narration`, `retouch` or `edit` step below; owner
approval 29 Nov 2026, approved US$100; capped at US$42.50, Modal's Starter limit (`modal_month_cap_usd` in rates.json)): build with `job <kind> ... --via modal` (same CU reservation; prints the dollar
forecast), then `python3 -m eav.cli modal-https-run <job_id> --root R --rates rates.json` with `EAV_MODAL_URL` and
`EAV_MODAL_KEY` set. It refuses when the month's recorded Modal spend plus the job's dollar forecast would exceed
the cap in rates.json, US$42.50 (`modal_month_cap_usd`; a rates.json without it refuses) (the latest bill recorded with `modal-reconcile --usd <US$> --month YYYY-MM` plus the estimates of jobs settled after it and every open job's forecast), submits
once, polls, imports, and settles the CU at the run's hours with a US$ estimate (container clock + overhead + 1.25
margin) beside it. Modal jobs count against the title's CU cap, not the 100 CU Colab month cap. A held run: `close
<job_id> --units <CU> --usd <US$>` as the message prints. `modal-status <job_id> --root R` reads the state. The owner's one-time set-up (Modal limit and two Secrets, two GitHub secrets, the deploy workflow, the endpoint key
in Claude's secure credential form) is in `references/modal-route.md`.

## Read and Listen (platform import), then Watch

| # | Step | Command | Owner gate | Compute |
|---|---|---|---|---|
| 1 | Cleared text from Maison | server: `python manage.py export_audiovisual_source <slug> --out src.json`, then `python3 -m eav.cli init src.json --root R --slug S` | none cleared, no work (`init` refuses) | 0 |
| 2 | Scenes | `python3 -m eav.cli plan --root R` | none | 0 |
| 3 | Narration, per scene | `python3 -m eav.cli split-passages --root R --out O film-01`, then `python3 -m eav.cli import-take --root R --scripts S --audio A ...` (ElevenLabs credits, not CU) | owner picks the voice; 3 failed takes of a passage go to the owner | 0 CU |
| 4 | Scene timing and paper edit | `python3 -m eav.cli scene-timing --root R --film film-01 --scene <id>`, then `python3 -m eav.cli plan-shots --root R --film film-01 --scene <id>` | `plan-shots --approve --by --reviewer`: Claude plus an independent reviewer, before any generation | 0 |
| 5 | Period check of the world bible | `python3 -m eav.cli lookbook-check --root R` (exit 1 on a period-wrong term; fix the bible first) | a held term needs the owner's reason in `picks/gate-overrides.json` | 0 |
| 6 | Stills (3 candidates per shot) | `python3 -m eav.cli job stills --root R --rates rates.json --film 1 --spec stills.json` -> Colab -> `python3 -m eav.cli import` -> `python3 -m eav.cli pick` | owner runs Colab (`RUN = True`); a reviewer checks every candidate at full size | **reserved at `job stills`** (A100 jobs carry an L4 fallback and reserve the dearer run) |
| 7 | Picks into the scene | `python3 -m eav.cli adopt --root R --spec adopt.json --scene <id>` | the owner's picks | 0 |
| 8 | Wan shots and depth maps | `python3 -m eav.cli job film_clips ...` -> Colab -> `import` (motion gate); a cut-short job: `job film_clips --resume <job_id> --from <download>` | owner runs Colab; re-running a finished job is refused (Drive manifest, ledger or record), build a new fix id | **reserved at `job film_clips`** (A100 jobs carry an L4 fallback and reserve the dearer run; on an L4 one session renders what fits, the rest by `--resume`); a resume reserves its rest |
| 9 | Sound effects (optional) | `python3 -m eav.cli job sfx ...` (CPU only) | refused until `rates.json` has a sourced `units_per_hour_cpu`, which is pending from the owner | reserved at `job sfx` once the rate exists |
| 10 | Music and cue | `python3 -m eav.cli job music ...` -> `import` -> `python3 -m eav.cli cue --root R --scene <id> --stems <music job> --pick --tonic D` | owner runs Colab | reserved at `job music` |
| 11 | Scene film | `python3 -m eav.cli film --root R --shots --scene <id> --logo L --end-card E --title T --author A` | none | 0 |
| 12 | Checks | `python3 -m eav.cli qc --root R` (includes the `faces` gate and `qc/<scene>-faces.jpg`) | the minute anomaly review in `SKILL.md`; owner review of the first package | 0 |
| 13 | Audio to Maison | `python3 -m eav.cli bundle-audio --root R --out B`, then `attach_audiovisual_audio stage` | owner approves the clearance evidence; publish only when told and where told | 0 |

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
