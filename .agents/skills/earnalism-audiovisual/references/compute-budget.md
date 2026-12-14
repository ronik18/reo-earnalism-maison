# Compute budget

Standing owner allowance: a **per-title lifetime cap** (every month counts). The month cap across all titles
(100 CU until 14 Dec 2026) is lifted to the code ceiling `budget.MONTH_CAP` (owner, 14 Dec 2026: "Remove all per
month cap on the resource usage"); Colab itself still stops when the account's units run out. The default title cap is 60 CU; a title can have its own cap in
`title-caps.json` beside the ledger (`production/audiovisual/title-caps.json`, a JSON object of
title slug → units; every value a finite number above 0). `init` pins that file in `record.json` (`title_caps`,
or `--title-caps <file>`); a root whose ledger has none beside it (a scratch or test root inside a title's tree)
reads the nearest one above its ledger, never a silent 60, and `status` prints which file the cap comes from. Owner decision 27 Nov 2026: **বিচারক
(`bicharak`) is 100 CU**; every other title stays at 60 until the owner sets another number there.
Never change a cap yourself: it is the owner's number. These CU caps apply to **Colab work**; Modal is limited
in dollars (see [Modal runs](#modal-runs-eav-modal-run) and [modal-route.md](modal-route.md); an entry an older
HTTPS-route build (that route is deleted) left with `"route": "modal"` keeps its CU against the title cap, outside the month cap). Every GPU batch is
forecast before it is built; the forecast is reserved on the ledger; the actual units are settled on import.

## Forecast

```
seconds = (steps × s_per_step × items + decode_s + export_s) × 1.15       narration, stills, music
seconds = max(items × clip_s × 1.15, 600)                                  reel_clips (one Wan batch)
units   = seconds / 3600 × units_per_hour
```

`items` is always the job's real count (voice units, stills, cues, shots) and `steps` the
pinned setting (narration 1 per unit, FLUX 4, ACE-Step 60, Wan 24); takes are 1. The CLI
derives them; a spec `compute` block may only restate them and is refused if it differs,
so it can never lower a forecast (R21). The forecast seconds are also each notebook's hard
stop (R25) and each Wan batch's wall (≤ 2700 s).

Rates are **measured** on the last real run of that job kind on that runner and GPU, never
guessed and never defaulted. The first real Modal run of a kind sets Modal's rate for it; until
then forecasts use the Colab L4 rates, and a forecast is never lowered. `rates.json` (one entry per kind; `steps`, if present, must equal the
pinned value):

```json
{"narration":  {"s_per_step": 9.0,  "units_per_hour": 3.2, "steps": 1,  "decode_s": 300, "export_s": 60},
 "stills":     {"s_per_step": 2.5,  "units_per_hour": 3.2, "steps": 4,  "decode_s": 240, "export_s": 60},
 "retouch":    {"s_per_step": 1.0,  "units_per_hour": 3.2, "steps": 30, "decode_s": 900, "export_s": 120},
 "edit":       {"s_per_step": 3.75, "units_per_hour": 3.2, "steps": 40, "decode_s": 1500, "export_s": 120},
 "reel_clips": {"clip_s": 500, "units_per_hour": 3.2, "steps": 24}}
```

`retouch` (SDXL inpainting 0.1, 30 pinned steps, one item per candidate image) has no measured
run yet: its first `rates.json` entry is an ESTIMATE like the first stills entry ("source":
"ESTIMATE — replace with measured values after the first run"; ~1 s/step at about 1024² on an L4,
decode_s covering the install, ~7 GB fp16 download and load) and is replaced by measured values
after that run.

`edit` (Qwen-Image-Edit-2511, one item per candidate image) has no measured run yet either. Its
first entry is an ESTIMATE ("source": "ESTIMATE — replace with measured values after the first
run"): ~150 s per image on an L4 at 40 steps including model CPU offload (`s_per_step` 3.75),
`decode_s` 1500 for the install, the ~58 GB download (transformer ~41 GB bf16, Qwen2.5-VL-7B text
encoder ~17 GB) and the transformer load. Its `steps` is the reference the rate is measured at
(40); items set their own steps (8–50), so the forecast uses ceil(total item steps / images) as
`steps`, never less than the job's real step total. The notebook prints and records the seconds
of every image (`seconds_per_image`): measure the first run from those. On an A100 the CU per
hour differs from an L4's; the rate holds only for the GPU it was measured on. The first L4 run
(NF4, 40 steps) took ~400 s per image; the forecast and hard stop use the `edit` entry of
rates.json exactly as written (no code constant), so update that entry, not the code.

`clip_s` is the measured end-to-end seconds per finished Wan `l4-balanced-v2` clip
(load, 24 denoising steps, decode, export). Reel batches: at most 5 shots each, so a
batch fits one Wan job's 2700 s wall at ~500 s per clip, and the owner's metered Wan
authority (≤ 5 CU, at least 2 × observed rate × wall / 3600) can cover it; the CLI
refuses a batch that cannot.

Numbers above are the shape, not measurements to copy. Known observations (L4,
`earnalism-video/software/WAN22_COLAB.md`): Wan `l4-balanced-v2` steady denoising about
11.3–11.5 s/step, about 480–500 s per finished clip end to end; full 704×1280/50 steps
about 31 s/step; the L4 batch b1 (6 Dec 2026) measured about 3.2 CU/hour (earlier estimate 1.94). For narration, one "step" is one
voice unit (`items` = number of units).

Planning size per title (pre-cinematic reels): narration ~2–10 CU, stills ~3–5 CU, ACE-Step cues
~2–3 CU, reel clips ~20–40 CU (the largest). About 30–60 CU per title, two titles a month.

### Cinematic film (`film_clips`, stills with gates)

```
seconds = ((HD clips × clip_s_hd[_a100] + SD clips × clip_s_sd) × takes × 1.15) + decode_s + export_s + sfx_s
units   = seconds / 3600 × units_per_hour_<gpu>          (gpu = a100 when the spec's min_vram_gib > 24, else l4)
stills:   ((4 × s_per_step × items × candidates + decode_s + export_s) × 1.15) + gate_s
          gate_s = gate_setup_s 300 + gate_s_per_still 6 × stills     (ESTIMATE until a gated run is measured)
```

`rates.json` `film_clips` (measured 26–27 Nov pilots): `clip_s_hd` 900 (880–920 s per 1280×704 clip on
an L4), `clip_s_hd_a100` 215 (212–215 s), `clip_s_sd` 435 (896×512 on an L4; the A100 SD clip is
unmeasured and forecast at the L4 figure), `units_per_hour_l4` 2.4, `units_per_hour_a100` 4.5;
`decode_s` 900 and `export_s` 120 are ESTIMATES borrowed from stills. FLUX stills take about 10 s each
on an L4 int8 (about 0.1 CU per 4-candidate job); ACE-Step about 13 s per 60 s stem; a Colab session
sets up in 5–8 minutes. Without a measured value for every key the CLI refuses to forecast.

#### L4 fallback (spec `"gpu_fallback": "l4" | "none"`)

A job that prefers an A100 (`min_vram_gib` above 24) normally runs on an L4 when Colab has no A100. The
default is `"l4"` for `film_clips`, `stills`, retouch, music and narration, and `"none"` for edit; any
notebook kind may say `"l4"` (not `reel_clips`). The job's GPU cell reads the GPU's memory and chooses by
it: at or above `min_vram_gib` the preferred settings, from 22 GiB (an L4 reports 22.5) up to that the L4
settings, below 22 GiB (a T4 has 15) a refusal before any download. The run log prints
`gpu chosen: <name> (<GiB>) settings: <preferred|fallback>` (a job with no `min_vram_gib` does not read the
memory and logs `memory not read`). The built job's `build-manifest.json` carries
`"gpu": {"preferred", "fallback", "l4_settings"}`, and the run's output `manifest.json` carries
`"gpu": {"name", "vram_gib", "settings"}`. A GPU of 30 GiB or more (an A100 40 GB) that is under a larger
`min_vram_gib` runs the fallback settings at the A100's own pace and stop.

- `film_clips`: the L4 settings are the L4 pilots' (Wan2.2-TI2V-5B, 1280×704, 121 frames, the offloaded
  pipeline the notebook already uses below 60 GiB). Only the pace differs: the fallback run uses
  `clip_s_hd` (900) and its own hard stop, the preferred A100 run `clip_s_hd_a100` (215).
- **The reservation is the larger CU figure of the two runs, for every kind.** The preferred A100 run is priced
  at the A100 rate and the L4 run at the L4 rate. `film_clips` uses `units_per_hour_a100` and `units_per_hour_l4`;
  the other kinds are measured on an L4 (`units_per_hour`) and price their A100 run at `film_clips`'
  `units_per_hour_a100` (a missing A100 rate stops the forecast). The reservation is settled at the CU
  Colab shows. An A100 job with `"gpu_fallback": "none"` is priced at the A100 run alone.
- **A100 film jobs are packed for the A100, not for the L4.** The one-session split (below) uses the preferred
  GPU's seconds, so the per-film A100 estimate below still holds. The L4 run of such a job is reserved as at
  most one L4 session (4200 s at `units_per_hour_l4`): on an L4 the notebook renders the clips that fit under
  that hard stop, writes an INCOMPLETE manifest, and the rest goes through `job film_clips --resume`, which
  reserves it before it runs. A job whose whole L4 run fits one session (2 HD clips and a little more) is
  reserved in full and finishes in one session.
- **Re-run guard.** The first cell after the config mounts Drive and, before any GPU work, install or
  download, stops if the job's Drive folder already holds a COMPLETE `manifest.json` of the same job id ("this
  job already finished: its Drive folder holds a COMPLETE manifest; collect it (exchange-collect, or import from
  the Drive folder), or build a new job to re-run (a second run is billed again; nothing was started)"). An
  INCOMPLETE manifest does not stop a run. The notebook guard reads the Drive folder only: the R2 exchange gives
  the notebook a GET URL for `inputs.zip` and a PUT URL for `outputs.tar` and nothing that can read the outputs, so
  a cleared Drive folder is not caught there.
- **Our own records are checked before a job is built or staged** (owner, 29 Nov 2026: `clips-f01s014-fix-r2`
  ran twice after its Drive folder was cleared and settled at 3.43 CU against a 2.13 CU forecast). `job <kind>`,
  `job film_clips --resume <job_id>` and `exchange-stage` refuse a job id when the ledger the root pins holds a settled entry for it, or the root's
  `record.json` shows it imported or collected: "Refused: job <id> is already done: the ledger <path> holds a
  settled entry for it (<units> CU settled)" and/or "<root>/record.json shows it imported and collected", then "A
  finished job is never built or staged again (a second run is billed again); nothing was built, reserved,
  uploaded or staged." The next step names a new fix id (`--job-id <base>-r<N+1>`; for a film job split into
  sessions, the next fix of the id you passed) and asks the owner first. A reserved, unsettled entry does not block:
  `job` reserves before anything is written and `exchange-stage` comes after it. A superseded or closed job keeps
  its own refusal at `exchange-stage`; at `job` its id, or the id of a build that failed and settled at 0, is
  refused as used: "Refused: job id <id> is already used: ...; <root>/record.json shows it superseded" (or closed),
  then "A job id is never reused; nothing was built, reserved, uploaded or staged." and a new fix id.
- **Job naming.** A first attempt carries no `-rN`; `-r1` is the first fix, `-r2` the second. A tail after `-rN`
  stays with the lineage: `x-r1-house` is the first fix of `x-house` (or of the bare base `x`). `job <kind>` refuses a
  new `-rN` id with no earlier job on the ledger or in `record.json`: the id without `-rN` (tail kept), the bare base,
  the sessions `-1` and `-2` of either when it was split, or the id at `-r(N-1)` with the same tail or none. The
  message: "Refused: <id> names fix -rN, but no earlier job <first attempt> or <base> or <base>-r(N-1)<tail> is on
  the ledger <path> or in <root>/record.json. -r1 means a fix: the first attempt has no suffix. Nothing was built or
  reserved."
  Historical ids keep their names; `cost-report` lists a historical `-rN` id whose base never existed before it on
  the ledger as a legacy first attempt, not a fix.
- `stills`: the FLUX transformer loads 8-bit below 30 GiB already, at the same rate, so the fallback only
  lowers the floor.
- `edit`: the L4 run would load the transformer NF4, which came out grainy (owner, 26 Nov), so edit keeps
  its hard stop unless the spec says `"l4"`. Narration, music and retouch are measured on an L4 and fit, so they default to `"l4"`.

Per-film forecast (বিচারক at the new density, about 275 shots, 25–35% animated at 1.3 takes each, so
about 90–125 clips): **about 25–34 CU on an A100** (about 0.27 CU per HD clip), about 55–75 CU on an
L4 (about 0.6 CU per HD clip); stills add about 5 CU. This is why A100 is preferred for the film and
why বিচারক's cap is 100 CU; ordinary titles at 60 CU need the animated share kept to peaks and named
actions, and each scene's `plan-shots` output prints a planning estimate (Wan clips and CU) to check
against the remaining allowance before the batch is built. The job's own forecast (derived from
`rates.json`, never the planning figure) is what the ledger reserves.

Each `film_clips` job fits one Colab session on its preferred GPU: that run's forecast (the notebook's own hard
stop) is at most 4200 s (70 min); `job film_clips` splits a longer spec into several jobs, a continuation chain never split, each
reserved within the caps before anything is written. The forecast includes the depth maps (`depth_s`,
ESTIMATE 90 s + 4 s per image; `rates.json` may restate `depth_setup_s` and `depth_s_per_image`). Once the
owner approves a scene's paper edit, no per-batch signature is needed (the reel rules of ≤ 5 clips and a
signed authority file stay for reels). Resume is journalled: `done.json` keeps finished clips. **A resumed
session is reserved first:** `job film_clips --resume <job_id> --from <the partial download>` reserves the
remaining items' forecast as a ledger entry linked to the job (`resume_of`), within the title and month caps,
and writes the resume notebook whose hard stop is that reservation; the job then imports or closes with the
CU of all its sessions, and the job and its resumes settle together: the actual units are booked session by
session in reservation order, each entry (and its month) up to what it reserved, the last one the rest, so a
resume reserved in the next month is booked to that month. **Settling never overruns a cap:**
actual units above the reservation that would take the title past its lifetime cap or a month past 100 CU are
refused (exit 3, nothing settled): hold for the owner. A stalled batch that cannot be resumed is `close`d with
the units Colab shows.

### Lessons from the pilots (carry into every new job)

- **A hard stop must leave time for the manifest and the upload after every cell.** Pilot v4's timer
  unassigned the runtime after the fourth clip, before the manifest and upload: its outputs survived
  only because each clip had been written to Drive. `film_clips` therefore runs the cheap sound stage
  first and writes each finished clip into the Drive job folder as soon as it is journalled (`done.json`),
  so a lost archive can still be downloaded from Drive; never shorten the forecast's reserve to "fit".
- **Never build a Colab job while uncommitted skill changes are in the tree.** The bundle embeds the
  tree's templates and code; with uncommitted changes the record cannot name the code that ran.
- **A prompt past the T5 limit loses its tail silently.** `job stills` now refuses an item whose
  house-style-first prompt is estimated over 180 tokens: put the character lines first and keep an item
  prompt to about 85–90 words.
- **Commons labels country-limited public domain as "Public domain".** The sfx stage keeps only CC0 or
  author-released worldwide PD (see film-recipe.md, Score and sound).
- **A pull-back glide needs `zoom0` high enough** that `zoom0 · (1 + min(0, zoom) · near_gain) ≥ 1` (scene 14 needs about 1.17),
  else the shot is refused: a re-render costs nothing, but an unnoticed edge band would cost a clip.

Seed re-runs are not reproducible across batches: the same FLUX prompt and seed in another
batch, chunk or GPU gives another picture, so never plan spend on "pick a seed and regenerate
it". A still with a small defect is fixed with `retouch` ($0, local, recorded;
[film recipe](film-recipe.md)); anything else gets a new prompt in a new small stills job.

## Batching and resuming

Narration generates `batch` units per call (pinned in the job, default 8, 1 to 32; part of the job
identity) in bf16/fp16 with SDPA attention. Every narration, stills and music job is resumable: a
finished item (file present, sha256 logged in `progress.jsonl` for this job's own inputs.zip) is
skipped when the job is re-run, in Colab or on Modal again (from the session: `modal-request` once
more, which resumes from the Modal volume). A resumed session starts its first item only if the
last recorded item (or batch) time still fits before its stop. Each session's seconds are logged (`sessions.jsonl`), and the stop for a re-run is
the reserved forecast minus what earlier sessions used, so the total across sessions never exceeds
the reservation. A resumed job settles once, at import or `close`.

## Chunks (session length, not the caps)

A `narration` or `stills` job whose forecast is over **3600 s** (`MAX_CHUNK_SECONDS`, margin
included) is built as the fewest consecutive chunks, as even as possible, each forecast with the
same formula and its own `decode_s` + `export_s` at most 3600 s, so every chunk fits one GPU
session (Colab or Modal) and resumes cleanly. Order is kept (narration by voice unit,
stills by keyframe). A job at or under 3600 s is built exactly as before. Music cues and
`reel_clips` batches are never chunked. A job holding a single item that alone is forecast over
3600 s cannot be cut into session-length chunks and is refused (check the measured rates; hold for
the owner if they are right).

- The caps are checked **once, for the sum of every chunk's forecast** (more than the unsplit
  forecast, since each chunk pays its own overhead). Over a cap: exit 3, nothing reserved or written.
  Chunking never lets a title slip under a cap.
- Each chunk is its own job: id `<kind>-<hex8>-c<i>of<n>` (or `<--job-id>-c<i>of<n>`); the group
  id is `chunk.group` in its `job.json` (never parsed from the id; a `--job-id` already used as a
  job or group id in the record is refused), its own `inputs.zip`, notebook, build manifest (`chunk: {index, of,
  group}`, also in `job.json`), hard stop and ledger reservation. `import`, `close` and `modal-run`
  take one chunk at a time.
- `film`, `bundle-audio`, reels and `Next:` use a group only once **every** chunk is imported, then
  all chunks' outputs in chunk order; provenance names the group (`narration_job_id`) and its
  chunks (`narration_chunk_job_ids`). `status` lists every chunk (`chunk i/n of <group>`) and one
  line per group: `k of n chunks imported (complete|incomplete|dead ...)`.
  Stills are used per key instead (references/film-recipe.md): each key's still comes from the
  most recently imported, non-retired stills job or chunk that provides it, and `film` refuses
  while any key of an imported or live job, or of any chunk of a group with an imported chunk,
  has no imported still. A closed stills chunk whose keys a newer job holds no longer asks for
  `--replace-chunk`. `status` prints which job supplies each key.
- One chunk is never superseded alone: `supersede <chunk or group id> --group --reason "..."`
  supersedes every chunk of the group that is neither imported nor ended (the group is given up).
- A chunk that ran but cannot be imported is `close`d on its own (actual units). Only that chunk is
  rebuilt: `job <kind> --root <root> --rates <rates.json> --replace-chunk <closed chunk id>` builds
  `<chunk id>-r<k>` (k = 1, 2, ...) from the closed chunk's own job.json and build manifest (the
  same items in the same order, the same settings, model and revision), forecast from the measured
  rates, cap-checked (exit 3 over a cap) and reserved on its own. It is refused unless the chunk is
  closed or superseded and its index has no imported or live chunk. The group's other chunks are
  kept; for each index the group uses the imported chunk, else the latest live one, and it is
  complete once every index has an imported chunk. `Next:` offers `--replace-chunk` for a closed
  chunk. This is a retry of one already cap-checked slice, not a split to slip under a cap.
- If building a later chunk fails, every chunk built by that command is removed, its reservation
  settled at 0 and the record restored.

## The ledger

- Shared by every title and **pinned at `init`**: `--ledger`, else `$EAV_LEDGER`, else
  `<title root>/../allowance-ledger.json`, written into `record.json` as a path relative to
  the title root, so a checkout at another location (keep the ledger beside the roots) sees
  the same reservations; an absolute pin is refused and needs a fresh `init`. Every later command
  uses only that path and refuses a different `--ledger` or `$EAV_LEDGER`. Keep all title
  roots on the same ledger.
- The title cap sums every month of that title. Only the 100 CU monthly cap resets: other
  months' spend does not count against it.
- The month is always the current UTC month; there is no flag to choose another one.
- Reservations count as spent until settled. One writer at a time.
- The title cap is keyed by the export's `edition_id` (entries also carry the title root);
  `init` and every reservation refuse a second title root for an edition already on the ledger,
  unless the owner ruled otherwise in `edition-roots.json` beside the ledger
  (`{"schema": "eav.edition-roots/1", "editions": {"<edition_id>": {"roots": ["<root>", "<root>"],
  "ruled_by": "owner", "ruled_on": "<date>", "ruling": "<the owner's words>"}}}`). Only the roots it
  names may share the edition, and they share one lifetime title cap (it never restarts). Root
  records the owner's ruling there only on the owner's explicit instruction, and logs it in the
  title's decisions.jsonl; a malformed file refuses.
- A built job that will never run (replaced before its Colab run) is released only with
  `supersede <job_id> --root <root> --reason "..."`: it settles the reservation at 0 and
  records `job/superseded`; imported jobs, settled entries and jobs with a Modal run (any Modal
  spend row or a move to Modal; with `--group`, if any chunk has one, before anything is written)
  are refused: `close` them instead.
- A job that **ran** but cannot be imported (crash before the manifest, hard stop, lost
  download) is ended with `close <job_id> --root <root> --units <CU Colab shows>
  --reason "..."`: it settles the actual units and records `job/closed` (ran, not
  imported). It never claims the job did not run. A job run on Modal settles its Modal rows in
  USD plus its Colab CU: those recorded at the move, plus `--units` for any Colab run after it.
- Both record their intent first (`job/superseding`, `job/closing`), then settle, then
  record the result; after any interruption, rerun the same command to finish it.

## Over a cap (exit 3)

1. Nothing has been reserved or written.
2. `reel_clips`: the CLI says how many of the batch's shots still fit. The reel needs
   every planned shot, so the rest wait for allowance: **hold** for the owner.
3. Any other kind, or no fit: **hold** and tell the owner the forecast, the remaining
   allowance and what would fit next month.

## Retiring a replaced job

When a newer build replaces a job or a whole chunk group (for example a narration group rebuilt as
one single job), `eav retire <job_id | group id> --root <dir> --reason "<what replaced it>"` marks
it retired: its artifacts, events and ledger rows stay on record, but `film`, `bundle-audio`,
`preview`, reels, `Next:` and `status` never use it as current again (they use the newest complete
job for the target and say which one). Allowed when every job of it is imported, closed or
superseded, or failed on Modal (such a job is closed first, settling its Modal spend); refused while
any of them has a pending Modal row or an open request, and for a single chunk (retire the group).
Also refused while the newest Modal row of a job not yet ended is `ok`: that run finished and its
paid outputs can still be recovered, so re-request it (it resumes from the volume) or import it.
Only the owner gives them up, with `--discard-finished`; retire then closes the job and states the
dollars abandoned.

Never: lower steps, resolution or frames of a prepared job; write a `compute` block;
split a job to slip under a cap; shrink a measured rate; edit, delete or reset the ledger; run on another account;
buy units; retry a failed job past its forecast; point a title at a fresh ledger. For Modal also
never: run past the US$10 title cap or raise it without the owner (the US$42.50 month cap was lifted to US$100 by the owner on 8 Dec 2026; see AGENTS.md), skip or delete the pending row, run `reel_clips` on Modal,
or rebuild a whole group when one closed chunk needs `--replace-chunk`.

## Actuals

`import <job_id> --units <CU>` settles the real units shown in Colab's usage panel for
that session. If another session ran at the same time, record the session's own
observation, not the account aggregate.

## Modal runs (`eav modal-run`)

`modal-run` refuses (exit 3, nothing read, contacted or recorded) unless it has `--request` and the environment
variable `GITHUB_ACTIONS` is `true`: Modal runs only through the modal-jobs workflow, from a request written with
`eav modal-request` and pushed to the integration branch.

Modal is capped in dollars only (owner decisions of 26 and 29 November 2026), both figures read from
`production/audiovisual/rates.json` (or `--rates`) and never defaulted: **US$100 per UTC calendar month**
(`modal_month_cap_usd`), shared by every Modal job of every title and session, and **US$10.00 per title over the
title's whole life** (`modal_title_cap_usd`, the dollar value of the 60 CU title cap at $0.10/CU; keyed like the CU
title cap, by `edition_id`), except where `modal_title_cap_usd_overrides` names the title's slug: owner, 29 Nov
2026, "Allow up to US$7" for the three long titles atithi, samapti and megh-o-roudra (set to US$10.00 each on 5 Dec 2026, equal to the title cap). The
overrides fail closed: a value that is not a mapping, a key that is not an existing `production/audiovisual/<slug>`
title folder, or a cap that is a bool, not a number, ≤ 0 or below `modal_title_cap_usd` refuses every request and
run, for every title. A missing or invalid figure (not a number, ≤ 0, a month cap over the approved US$100, a
title cap over the month cap) refuses every request and run. The month's spend is fail closed (`Ledger.modal_spent`):
the owner's latest bill for the month (`eav modal-reconcile`, kept in `<ledger>.modal-bills.json`), plus every
estimate or billed amount that settled after that bill (rows carry `settled_at`; a row without it always counts), plus
every open forecast (a `pending` row at its worst case, whatever the bill covers); with no bill, every settled figure
plus every open forecast. A bills file that cannot be read refuses every request and run. Every reserve, settle and
row write takes the ledger lock.
The CU caps (the 100 CU month cap and the title cap) count only Colab work on this route. The ledger keeps one append-only `modal_spend` record per month with rows
`{run_id, job_id, usd, seconds, at, status}` (status `pending`, `ok`, `failed`, `hard_stopped`, `restarted` (Modal
restarted the container and the run marker stopped it: never run twice; recorded unclipped) or `settled`; a row reconciled from the bill also has `billed: true` and `estimated_usd`); older
ledgers without it load as empty. A `run_id` is `<job_id>#<n>` and is never reused: n is one more
than the highest n ever issued for the job, including rows released since (the job's ledger entry
keeps `modal_runs_issued`).

**The figures are estimates, reconciled from the bill.** Every Modal amount the ledger writes is
wall seconds x the job kind's GPU rate (`USD_PER_S[GPU_FOR_KIND[kind]]`) x `MODAL_OVERHEAD_FACTOR` (1.25, which covers the CPU and
memory surcharges and the image build that the GPU rate leaves out). One GPU per kind: narration and music on an
L4 ($0.000222/s, about $0.80/h); stills on an L40S, 48 GB ($0.000542/s, about $1.95/h), because the
FLUX.1-schnell transformer alone is about 24 GB in bf16 and ran out of memory on an L4 (22 GB usable); rates are
Modal's published per-second GPU rates (Oct-Nov 2026), CPU and memory billed on top, for the worst case and for the
recorded spend alike. The recorded estimate is at most the worst case the caps were checked with
(the wall clock also holds image build and GPU queue time, which the function timeout does not
bound and Modal does not bill as GPU time); a larger wall-clock figure is kept on the row as
`wall_estimate_usd`. After each run, read the billed amount from the Modal usage page and run
`eav modal-settle <job_id> --root <dir> --usd <billed> [--run <run_id>]`: it replaces the job's
pending row(s), else its one finished row still holding an estimate, or the row `--run` names
(pending or finished). The row keeps its first estimate as `estimated_usd` and records
`billed: true`; the caps always read the rows. Because the ledger is an estimate, it is not a hard
dollar stop: **the owner keeps the Modal workspace spend limit at the month cap or less** (Modal's own Starter workspace limit of US$42.50 is a provider setting only the owner can raise). That
limit is the hard backstop; without it, hold every Modal request.

- Before contacting Modal, `modal-run` forecasts the worst case the function timeout allows,
  `(DEADLINE_SECONDS + 900) x USD_PER_S[GPU_FOR_KIND[kind]] x MODAL_OVERHEAD_FACTOR` (film_clips, retouch and
  edit: `modal_run.usd_forecast` of the build manifest, the longer hard stop + 900 s at the dearer GPU plus 4 cores
  and 48 GiB, x 1.25, from `modal_usd_per_hour`), and refuses (exit 3, naming spent, forecast and
  remaining) if the month's spend plus that exceeds the month cap, or the title's lifetime Modal spend
  (every month, pending rows included) plus that exceeds the title cap (US$10.00). Hold and ask the owner; never run
  past either. A run that may still be going in the next UTC month (start + timeout + 1800 s of
  image build and queue) is checked against that month's cap too, and if it ends there its row
  moves there (a run is never invisible to the month it spent in).
- Before Modal is contacted a provisional row (`status: pending`) at the worst-case usd is appended; it
  counts toward the cap and the job's sum. When the run returns it is replaced in place by the
  estimated spend (ok, failed or hard_stopped), before the result is printed; reconcile it from the
  bill as above. If the process dies (Ctrl-C, kill, an error after the paid run) the row stays pending
  at the worst case: replace it with the billed amount via `eav modal-settle <job_id> --root <dir>
  --usd <billed>` (status `settled`). `import` and `close` refuse while the job has a pending row.
  A failure before Modal is contacted (for example an inputs.zip that no longer matches its build
  manifest) releases the row at once: nothing was spent.
- A job whose Modal run finished `ok` (request `done`) is fetched and imported, never run or
  requested again (`modal-run` and `modal-request` refuse it); if it can never be imported, `close`
  it and rebuild. A request that `failed` after its Modal run (for example an R2 upload error) is
  requested again: the new run resumes from the Modal volume, generates nothing that is already
  done, and uploads under its own new `run-<n>/` prefix.
- The Modal volume `earnalism-eav-jobs` keeps each job folder (for resuming) and the Hugging Face
  model cache (`/hf-cache`, so a rerun does not download the weights again). Modal may bill volume
  storage under its own pricing: tell the owner it exists, and clear old job folders and the cache
  (`modal volume rm earnalism-eav-jobs <path> -r`, where Modal is reachable) when no run of them is
  planned. A notebook cell never prints the environment (it holds `HF_TOKEN`); errors are written
  with the token masked.
- A job is reserved in CU at build time (it may run on either runner). `modal-request` requires
  `--colab-units <CU>` (>= 0): the CU Colab already showed for this job, 0 if it never ran there.
  When it moves to Modal (after the caps pass, before Modal is contacted) the ledger entry records
  `runner: "modal"`, `moved_to_modal_at`, `reserved_units` (the forecast) and `colab_units`; its
  units become `colab_units`, which stay counted against the Colab CU caps, and the rest of the
  reservation is released. From then on the Modal portion is governed by the Modal dollar caps. A
  later `modal-run` of the same job passes the cumulative Colab CU again: it may grow (a Colab
  session in between), never shrink (refused). `--colab-units` above the job's CU reservation is
  refused: ask the owner if Colab showed more. A request refused before Modal was contacted undoes
  the move when the job has no non-pending Modal row: the reservation is restored and the job is a
  Colab job again (Colab cap checks and `supersede` work as before the request).
- `import` and `close` of a job with any Modal spend row (or moved to Modal) settle both portions:
  its Modal rows, recording `usd` (the sum of every session) and `cu_equivalent` (usd / 0.10,
  information only, not counted against any CU cap), and its Colab CU against the CU caps: the
  `colab_units` recorded at the move plus an optional `--units` for any Colab run after the move
  (default 0). Switching runner is never free: every CU of Colab work and every Modal dollar counts.
  Colab-only jobs still need `--units`.
- `status` prints the Colab CU per title and month (including Colab work on jobs that moved to
  Modal) and
  `modal: $X.XX of $100 this month (all titles: the latest bill, what settled after it and every open
  forecast); title: $Y.YY of $6.00 (UTC month YYYY-MM; ...)`.
- Narration, stills, music, film_clips, retouch and edit run on Modal (the last three on the GPU their
  build manifest prefers, A100 first with its L4 fallback, refused past the 3-hour function timeout:
  [modal-route.md](modal-route.md)); `reel_clips` stays on Colab with the owner-signed
  Wan authority file. The owner's listening review of the first narration package is still required
  before narrations are spent at scale.
- Hold on exit 3 from `modal-run` (cap), on a run that failed or hard-stopped (settle the pending
  row, then import, resume or `close`), and on an `INCOMPLETE` import (resume, or `close`).

### Through GitHub Actions (request, workflow, fetch, import)

When the session cannot reach Modal (its proxy has no HTTP/2, so the gRPC client cannot connect),
the run goes through the `modal-jobs` workflow on a GitHub-hosted runner, and the outputs come
back through the private Cloudflare R2 bucket `reo-earnalism-maison-private`. The caps are the same.

**GitHub secret `HF_TOKEN`**: the narration model `ai4bharat/indic-parler-tts` is gated on Hugging
Face. Add a read-only token of the account that accepted its terms as the repository secret
`HF_TOKEN`; only the workflow's "Run on Modal" step receives it, and `modal-run` attaches it to the
Modal function as an in-memory secret (never written, printed or recorded). A gated model without
`HF_TOKEN` is refused (exit 3) before Modal is contacted; the request's row is released.

1. **Request** (in the session): `eav modal-request <job_id> --root <title root> --colab-units <CU>`
   runs every `modal-run` check (job state, inputs.zip sha256, `reel_clips` refused, both dollar caps
   against the worst case with pending rows counted), records the move to Modal with
   `--colab-units` (same meaning and validation as on `modal-run`) and writes the worst-case
   `pending` row exactly as `modal-run` would, so the caps hold while the remote run is in flight.
   Then it writes `production/audiovisual/modal-requests/<job_id>.json` (schema
   `earnalism.modal-request.v1`: `job_id`, `title_root`, `requested_at`, `status: requested`,
   `colab_units`, `pending_run_id`, `worst_case_usd`, `r2_prefix` =
   `gpu-jobs/<slug>/<job_id>/run-<n>/`, one prefix per run). The job id must match
   `^[a-z0-9][a-z0-9.-]*$` and the title root must be under `production/audiovisual/`. It refuses while a request
   for the job is `requested` or `running`, and `modal-run` refuses everywhere outside the workflow. It
   never commits: root commits the request with the ledger and pushes to
   `claude/wonderful-bardeen-s9k90x`.
2. **Workflow** (`.github/workflows/modal-jobs.yml`, triggered only by a pushed
   `modal-requests/*.json`; one request at a time, each its own matrix job with its own 300-minute
   timeout). Actions are pinned to commit SHAs and the client to `modal==1.6.4`, installed in a step
   without secrets; the checkouts keep no token (`persist-credentials: false`), only the steps that
   push get the GitHub token, and each other step gets only the secrets it needs. Per `requested`
   file:
   - check it (`python3 -m eav.modal_requests check`: schema, status, job id pattern and file
     name, title root under `production/audiovisual/`, pending run id, `colab_units`, `r2_prefix`),
     then mark it `running` and push. An invalid request is refused (below), never left to block
     the queue;
   - `eav r2-probe` (R2 token only): PUT, list, GET and DELETE a probe object under the request's
     prefix + `_probe/`. If that fails, the request becomes `refused`, its pending row is released,
     the CU reservation restored, and Modal is never contacted;
   - `modal-run <job_id> --root <title_root> --request` (Modal tokens only): reuses the request's
     pending row and `--colab-units`, but re-checks both caps first for the **current** UTC month
     (the row moves there) and the title. Over either cap: `refused`, row released, reservation
     restored, exit 3, nothing contacted. Immediately before contacting Modal it writes
     `modal_contacted_at` into the request. The row is replaced with the estimated spend in a
     `finally`. In the container the volume is committed at the hard stop and at the end;
   - refuse if Modal was never contacted (an `always()` step, stdlib only, so it also works when the
     install failed: `python3 -m eav.modal_requests refuse-unstarted`): a request still open
     without `modal_contacted_at` (install, check, mark, probe or `modal-run` failed or was
     cancelled before contact) becomes `refused`, its pending row released and the reservation
     restored, and is pushed;
   - `eav r2-upload` (R2 token only): puts every file of the downloaded job folder under the
     request's prefix, reads each one back to compare its sha256, and finishes the request as
     `done`, `failed` or `hard_stopped` with `seconds`, `usd`, `r2_prefix` and `files` (`path`,
     `sha256`, `bytes`). A copy of the finished request goes to `<prefix>_request-result.json`;
   - push the request and the ledger back (only the push token, `.github/scripts/modal-publish.sh`).
     A conflicting rebase is aborted; on the fresh branch head the stdlib-only replay
     (`python3 -S -m eav.modal_requests replay`, also `eav modal-replay`) re-applies the request
     file and this job's ledger entry, and makes the job's rows exactly the saved ones (a released
     row stays released; a row billed on the branch meanwhile stays billed); other jobs' rows are
     kept. Every `python3` in a step holding the push token runs with `-S`, so nothing the pip
     install added runs there; only the run job may write to the repository. Write access to the
     branch is still equivalent to access to the secrets. Then it retries; a failed fetch,
     rebase or replay is retried too, never ends the script early. If every attempt fails, this
     run's commit is pushed to `modal-results/<job_id>` (`-run-<GitHub run id>` appended if that
     branch exists).

   The workflow runs only on the integration branch (a run started from any other branch does
   nothing), one workflow run at a time across all branches (concurrency group `modal-jobs`) and one
   request at a time; it lists only `requested` requests and marks each `running` (with
   `running_at`) before the probe, so a request is never run twice. The hard backstop is the Modal
   workspace spend limit, kept by the owner at the month cap or less (Modal's own Starter workspace limit of US$42.50 is a provider setting only the owner can raise).
3. **Fetch** (in the session, after pulling the branch): `eav modal-fetch <job_id> --root <title
   root> [--into <dir>]` lists and downloads every object under the request's prefix through
   api.cloudflare.com (the session proxy supplies the credential), refuses a missing, extra or
   mismatched file with nothing written, and lands the folder in `<root>/.downloads/<job_id>/`
   (git-ignored). If the branch request is still `running` (the push-back failed), it reads the
   R2 copy `_request-result.json` under that request's prefix (only if it carries the same
   `pending_run_id`) and says to merge the fallback branch for the ledger. A `refused` request has
   nothing to fetch. It never imports.
4. **Import** as usual: `eav import <job_id> --root <title root> --from <that folder>`; the Modal
   portion settles from the Modal rows.

A request left `running` (the runner died or hit its timeout and the refusal step could not
push) keeps its pending worst-case row. A lost status never resubmits blindly: the workflow never
lists a `running` request again, and `eav modal-request <job_id> --root <dir> --abandon --reason
"..."` refuses it only when it has no `modal_contacted_at` and was marked running (`running_at`;
`requested_at` on an older request) at least 330 minutes ago (the job's 300-minute timeout plus 30:
the lost run is over). Because a runner lost after it reached Modal could not push
`modal_contacted_at`, the abandoned request's pending row is never released: it keeps counting at
its worst case until `modal-settle <job_id> --usd <billed, 0 if the Modal dashboard (app
`earnalism-eav`) shows no run> --run <its run_id>` settles it, and the job stays moved to Modal. Until
then no new request of the job is accepted (the ledger never writes a second pending row for a job);
after it, a new request may follow (a new run id). A request refused by the workflow before Modal
was contacted releases its row; if that run shows up billed after all, `modal-settle <job_id>
--usd <billed> --run <its run_id>` writes the released row again, billed, into the month it
counted in when released (else its request's `requested_at` month), never the month of the
settle; a settled job's `usd` follows its billed rows. Otherwise read
the billed amount from the Modal dashboard, `modal-settle` it, and hold for the owner before a new
request. A request refused after its reservation was restored, when another job reserved the
released CU meanwhile, says which CU cap is now exceeded: hold that job for the owner. If the request
file cannot be written, `modal-request` releases its pending row again. Never edit a request file by
hand.

## Monthly routine: `plan-month`

At the start of each month, and before queueing any film, run
`python3 -m eav.cli plan-month --month YYYY-MM --rates production/audiovisual/rates.json [--demand <demand_gate --json>] [--pick SLUG ...] [--forecast SLUG=USD ...] [--json]`.
It is read-only and reports Modal spent against the month cap, ElevenLabs credits free (the allowance is
`elevenlabs_monthly_credits` of rates.json, usage is the last settled `usage_after`), and `tier2_paused`: true when Modal spend is at least 80% of the
cap and it is before day 20. A film `fits` only when its `film-estimate` figure (passed as `--forecast`) is within the title cap and within the month's
remaining room; a title with no estimate is listed as `no film estimate`. The report never enforces anything: the ledger reserve stays the only enforcer.

Queue order: Bengali classics as serial parts first; Aesop volumes after, as free reach content. Revenue valve: film budget above the month cap only after the
owner raises Modal's workspace limit, and only while it is at most 25% of last month's net Pass revenue.
