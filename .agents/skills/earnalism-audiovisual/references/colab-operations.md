# Colab operations playbook: bottlenecks of the manual run and how to shrink them

Written from Thakurda film 1 (Dec 2026), the first title taken from approved plans to a clip build. Facts are marked **measured**
(ledger, rates.json, the owner's balances), **derived** (arithmetic on measured rates) or **open** (not yet known: ask or measure,
never assume). Read it before building any batch of Colab jobs, and add a line after every round (retro rule 6, `autonomy.md`).

## 1. Where the owner's hands go (the bottleneck map)

Colab is run by the owner, one notebook at a time, so every build decision is also a decision about the owner's time.

| Cost of a manual session | What it is | Measured / derived |
|---|---|---|
| Finding a GPU | Opening the notebook, getting an A100 or an L4 with at least 22 GiB (`gpu chosen:` in the GPU cell); a T4 has 15 GiB and is refused before any download | Stuck allocations and failed T4 attempts cost **1.47 CU of the 2.77 CU** the 51-shot redo really used (measured, owner balances) |
| Fixed set-up per session | Model load and install, about 300 s of a stills session; clips add `decode_s` 900 s and `export_s` 120 s | a 2-still job cost 0.82 CU, mostly set-up (measured) |
| Session count | One session per job, 70 min hard stop for clips, 3600 s for stills/narration chunks | film 1: 4 first-pass stills chunks, 6 rework/gap stills sessions, then **37 clip sessions** (about 43 hours of sequential GPU time if each uses its 4200 s: derived; whether a second Colab runtime can run alongside the first is **open**, ask the owner) |
| Hand-over message | The owner pastes one line: `Follow the Codex prompt <path> on branch <branch> of <repo>`; Codex opens the notebooks, sets `RUN = True`, runs and fetches | the prompt reaches Codex only once pushed (`handover_check.py` warns) |
| Fetch and import | Drive folder to `import` | haiku sub-agents, one per chunk, `briefs/drive-fetch.md`; imports run one at a time (the record is one file) |
| Settling | CU from the owner's before/after balances | reports sometimes arrive without the final balance or for a job already imported: settle approximately, say so, correct when the next balance arrives |

## 2. The levers, in order of how much manual effort each removes

1. **Do not generate rework.** Film 1's stills: 5 of 9 imported sessions and 3.37 of 7.29 CU spent were redo and gap rounds (measured).
   Causes and the fix are in `lessons.md` (wire and spectacle prompts, per-shot census, scene specs that skipped shots). Before a first
   pass: run `stills_specs.py` for every scene (it writes every plan shot), apply the lessons' prompt rules, then **count plan shots
   against stills and picks** before reporting a stage done. A rework round costs the owner a full hand-over for 2 to 24 stills.
2. **Take an A100 when Colab offers one.** Per HD clip: L4 900 s at 2.4 CU/h = **0.60 CU**; A100 215 s at 4.5 CU/h = **0.27 CU**, so 4.2x
   faster and 2.2x cheaper per clip (derived from `rates.json film_clips`, measured in the 26-27 Nov pilots; the A100 standard-size
   clip is unmeasured and forecast at the L4 figure). Jobs already carry an L4 fallback and reserve the dearer run, so a faster
   A100 session settles under its reservation. Ask the owner to try an A100 first and fall back to L4 only when none is offered.
3. **Fewer, larger sessions, within the 70-minute stop.** The builder splits a film-wide spec into sessions of at most 4200 s; set-up is paid
   once per session, so scene batching beats one job per scene (`_scene_usd`: per-scene jobs each pay `decode_s`). Group specs
   (`film-clips-NN-gK.json`) keep that and also keep each inputs.zip under the git limit (section 4).
4. **Make a failed or slow allocation cheap.** The owner should stop the runtime at once when the GPU cell logs less than 22 GiB or no GPU,
   and retry later instead of letting a T4 session idle: an attempt that is not stopped burns CU (measured above). The notebooks hard
   stop at their forecast seconds, so a stuck session is bounded, never open-ended.
5. **Move the heaviest manual sessions to Modal when the caps allow (root runs these through the `modal-jobs` workflow only).** A100-40GB
   is US$2.1/h (`rates.json modal_usd_per_hour`, third-party figure, confirm on modal.com): an HD clip is about US$0.125 of GPU time
   plus US$0.35 container start per job (derived). One hundred HD clips would be about US$12.5 before decode, export and depth, over
   Thakurda's **US$10 title cap**, so Modal can take only part of a film's clips (roughly half the first pass) and the rest stays
   on Colab. Never raise a cap or add a provider without the owner's number. Stills and narration chunks are the likelier Modal fit (no 70-minute clip
   wall, and stills rework is the largest source of extra hand-overs); price them with `plan-month` before proposing it. Modal rates for
   stills are unmeasured until the first real run sets them.
6. **Candidate, not built: depth maps on CPU in the container.** Session 1 of a film-wide clip build shipped all 346 glide stills (342 MB) only to
   be depth-mapped on the GPU runtime at about 4 s each (about 23 minutes). Depth Anything V2 Small is a small model and the glide
   already runs on CPU; computing the maps here would remove the stills from every zip and about 0.9 CU. It needs a builder
   change and an HF model fetch through the proxy (**unverified**); write it as an improvement request before building it.

## 3. Reserve and caps: do not spend the month on the first pass

A film-wide `job film_clips` reserves every session at once. Thakurda's 37 sessions reserved **80.12 of 86.68 CU**, leaving 6.55 CU,
while the recipe wants a 25 % reserve (about 20 CU) for takes that fail the motion gate and for fixes. Rule: run
`clip_specs.py ... --price rates.json` first, keep the reserve, and build only as many groups as leave it, in order of the
film's need; the rest waits for the next month's headroom (the title cap is 130 CU, the month cap 100 CU across titles). A group
that is reserved but not yet run can be superseded at 0 CU, so the cost of building early is only headroom, never money.

## 4. Hand-over checklist (what the owner should never have to discover)

1. Specs from the plans and the recorded picks (`stills_specs.py`, `clip_specs.py`), never hand-typed.
2. Build in groups; run `python3 scripts/handover_check.py TITLE_ROOT JOB_ID...` : every `inputs.zip` under 95 MB, notebook present,
   a Codex prompt names each job, nothing unpushed. GitHub rejects a file over 100 MB (the first clip build produced a 342 MB zip and
   the push failed); the fix after the fact was superseding 37 never-run jobs and rebuilding, which is avoidable.
3. One Codex prompt per batch (`colab_prompt.py`), at most about 7 sessions each so a prompt is one sitting; push it with `record.json`.
4. Tell the owner, in the same message: the one line to paste, the GPU to ask for (A100 first), the order of the batches, and what
   to send back (the final Colab balance per job).
5. Verify before importing: the Drive folder exists and its file count matches the manifest; the report may name a job already imported.
6. Settle from balances and note approximate figures in `decisions.jsonl`.

## 5. Process lessons from the same round (not Colab, but they cost real time)

- Git here is large (`.git` about 8 GB): `git status` and `git commit` take minutes and `git ls-tree -r -l` far longer. Check new blob sizes with
  `git rev-list --objects A..B | git cat-file --batch-check='%(objectsize) %(rest)' | sort -n -r | head`.
- Never commit a generated file over 95 MB; a pushed commit cannot be fixed without rewriting history, which is not allowed. If a
  local commit holds one, build a clean commit on the last pushed base (detach to it, `git checkout <bad commit> -- .`, commit, `git checkout -B <branch>`), keep the big
  file on disk and add its path to `.git/info/exclude`.
- A background command's `until` loop needs a bounded filter; a Monitor that matches nothing just expires. Prefer `run_in_background` and its completion notice.
- The owner's wording shortcuts decisions: "from the recommended picks" adopted `recommended.json` wholesale, while the picks the gate
  forbids (certain fails, deputy spectacles) stay the owner's; list those in the same reply.
- A gate rule copied into a helper must be the tool's own rule (`pass is False and not needs_review`), or the helper recommends what `pick` then refuses.

## 6. Current Thakurda film-1 state (5 Dec 2026)

Groups 1 to 3 of the clip build are live (scenes f01s001-f01s019 with Wan shots; 19 sessions, 41.5 CU). Groups 4 and 5 (scenes f01s020-f01s028) were superseded at
0 CU to keep the fix reserve (December headroom 45.15 CU); rebuild them from `specs/film-clips-01-g4.json` and `-g5.json` (re-run `clip_specs.py`
first if any pick changed) once the first groups are imported and their motion gate shows how much reserve the fixes need. Scenes f01s017 and f01s018
still wait for the owner (gap stills `stills-9a43086c` to run and pick; deputy-spectacles override for f01s018-15).

## 7. Second lane on Modal (6 Dec 2026)

Colab sessions cannot run in parallel (owner), so the only second lane is Modal, which runs unattended through the `modal-jobs` workflow and never touches the owner's Colab quota. Thakurda's group 2 was moved: `modal-request <job> --colab-units 0` for the first three of its six jobs (worst case 2.13 + 2.55 + 2.55 USD pending); the fourth was refused by the US$10 title cap (US$1.82 left after US$8.18 held), so the other three stayed on Colab (prompt `g2c`). Lessons: (1) price Modal by the pending worst case, which is about twice the real cost, so a title holds only about three L4 clip sessions at a time; settled estimates free the difference and the rest can follow; (2) Modal runs one request at a time, so its lane is serial, but it overlaps the owner's Colab hours; (3) a request moves the job: edit the Colab prompt list in the same commit so the owner never opens a job that is on Modal; (4) a moved job's Colab reservation is released (`--colab-units 0`); (5) the longer A100 session for Modal (up to 3 h, one set-up per session) needs a builder change that is not built.
(6) A pushed request can sit unrun: the `list` job of `modal-jobs.yml` has a 5-minute limit and the branch's tip tree grew past what a full checkout fetches in that time (run cancelled twice, 6 Dec, nothing contacted or spent). The list job now sparse-checks-out only `modal-requests/`. After any push of requests, confirm the run reaches the `run` job within a few minutes (`gh api repos/<owner>/<repo>/actions/runs/<id>/jobs`) rather than assuming it started.
(7) First real Modal film_clips run failed in all three jobs (36 to 114 s each, about US$1.08 estimated): the notebook's pip cell upgraded `huggingface_hub` inside a process that had already imported it (`ImportError ... _httpx_follow_hub_redirects_with_backoff`). A notebook runs in a fresh kernel on Colab and in the long-lived function process on Modal, so a pip cell that works on Colab can break on Modal. The image now installs the build's pinned `diffusers` and `ftfy` up front (`modal_run.image_extras`). Never queue a whole group the first time a kind runs on Modal: request one job as a probe, read its result, then queue the rest (a failed probe costs about US$0.35; three queued failures cost three).

## 8. Batch notebook: one allocation for many jobs (6 Dec 2026)

Getting an L4 or A100 on Colab Pro costs repeated retries, and every job used to need its own allocation. `scripts/batch_notebook.py TITLE_ROOT SLUG JOB... [--budget-hours N]` writes `<title>/batches/<slug>/colab_batch.ipynb` and a Codex prompt (`owner-colab-batch-...-<slug>-1.md`, it names every job). The notebook is a driver: for each job it reads that job's own notebook from the job's Drive folder, checks its sha256 (and the `inputs.zip` sha256) against the build, runs the cells in a fresh namespace with `RUN = True`, frees GPU memory, and goes on. Each job keeps its hard stop, manifest and outputs; a job's `runtime.unassign()` is swapped for a per-job stop, so it ends that job only. It starts a job only if the remaining batch budget covers the job's hard stop plus 900 s, stops after two failures in a row, writes only `batch-<slug>/batch-progress.jsonl` and `batch-summary.json` (never into a job folder: the manifest must list every file there), and ends the runtime at the end. Rules: one batch per diffusers pin; size a batch so the L4 worst case (sum of hard stops + 900 s each) fits the budget; the owner reports one balance pair per batch, so apportion the CU to the jobs by their `seconds` in `batch-summary.json` and say it is approximate; a job the batch skipped or that failed goes into the next batch (each resumes from its own Drive progress; an edit or retouch job built before the per-item resume of 15 Dec 2026 starts again at its first item). **Open:** Colab Pro's maximum runtime (documentation says up to 24 h; not measured here) and whether a tab must stay open (background execution is a Pro+ feature, so keep the tab open): a runtime that dies loses only the running job's unsaved work. **First real run of this driver is untested on Colab** (the test uses a fake Colab): read its first summary before building the next batch.

**80 GB jobs on Colab (14 Dec 2026).** Qwen-Image bf16 (sheets, edit) needs about 70 GiB, so only Colab's **H100** (80 GB) or **G4** (RTX PRO 6000 Blackwell, 96 GB) can take it; the A100 is 40 GB and the L4 24 GB. On the owner's account the H100 showed greyed out even after the Pro+ upgrade, while the G4 was offered: H100 and G4 come from a pool that varies over time, and premium hardware is never guaranteed. The GPU cells check memory, not the GPU's name, so a G4 passes unchanged and the batch prompt asks for the H100 first and then the G4. The installed torch is Colab's own (the notebooks pin only diffusers), so the Blackwell card needs no install change; the first G4 run is still untested, so read its summary first. A Colab VM caps at about 24 hours, so keep each batch's budget well under it (10-12 h here). Whether a plan includes background execution has changed between plans, so keep the tab open and answer any "Are you still there?" check. After a disconnect Colab did not ask for, the batch may be Run again: COMPLETE jobs are skipped and a partly done job resumes from its Drive progress (edit and retouch jobs start again at their first item).

## 9. Timeline: measure the next film against this one (6 Dec 2026)

`python3 scripts/timeline.py TITLE_ROOT --write` derives `<title>/timeline.md` from `record.json` (stage spans, jobs built/imported/superseded per kind, hours from a job's build to its import, which includes the owner's wait). The owner's hands-on effort is not in the record: whenever the owner reports a sitting (a Colab batch, a pick session, an override round), log it at once with `python3 scripts/timeline.py TITLE_ROOT --owner "what" --minutes N --tries N` (an unknown figure is left out, never guessed; ask for it when the owner reports back). Refresh `timeline.md` when a stage finishes. Thakurda's baseline: stage spans and turnaround are measured from 26 Nov 2026; owner minutes start on 6 Dec (earlier sittings were not timed). Compare film 2 against `thakurda/timeline.md`, not against recollection.

## 10. Modal probe result (6 Dec 2026)

After the image fix the first film_clips job on Modal ran to the end (`film-clips-1731d48a`: 2 clips and the depth maps of session 1, 1,105 s, estimated US$0.93; the earlier failed attempt added US$0.39). Its import was held once by a gap that no earlier clip job had hit: the notebook's resume journal `done.json` (and `done.json.tmp`) sat in the download and was read as an extra file, so the importer now treats both as bookkeeping like `progress.jsonl`. Lesson: the first real import of a new job kind is a test of the importer too; run it on the probe before queuing the rest. The probe cost about US$1.3 in total, a fifth of what three queued failures plus three queued successes would have risked. Jobs that wait on the title cap stay on Colab (batch notebook).

**First batch run (6 Dec 2026):** the driver worked as a guard: all six jobs were skipped with `missing_notebook` in 4.7 s on an L4 (no real spend), because the job folders had never been created in Drive; the browser agent skipped the staging step and ran anyway. The prompt now makes staging step 1, lists each file with its size, tells the agent to stop and report if any file is missing, and adds a "staging verified" line to the report. Lesson: a browser agent will not reliably do an upload it is not made to verify; check the Drive listing (the Drive connector can list folders) before the first paid run.

**Drive files over 10 MB (6 Dec 2026):** the Drive connector refuses to download any file over 10 MB, and every Wan clip is 15-40 MB, so a Colab clip job's PNGs, manifest and journal can be fetched but its `.mp4` files cannot (Modal jobs come back through R2, which has no such limit). `scripts/drive_chunks.py TITLE_ROOT SLUG JOB...` writes a CPU-only Colab notebook and a Codex prompt (`owner-colab-chunks-...`) that copy each big output into 8 MiB parts under `<title>/_chunks/<job>/` with a `.parts.json` of part and whole-file sha256 (it never writes into a job folder); fetch the parts with the Drive connector, then `scripts/join_chunks.py CHUNK_DIR OUT_DIR` rejoins and verifies them before `eav import`. Better for the next batch: have the batch notebook do this split itself as its last step so the owner runs nothing extra. The fetch agents also found no `progress.jsonl` in a clip job's folder (the importer does not need it).


## 11. Running a staged job unattended with the colab CLI (7 Dec 2026; written, never run on a real Colab VM)

Google's `colab` CLI (PyPI `google-colab-cli`, 0.8.1 when checked) lets the owner run a Colab GPU session without a browser. It runs on the owner's Linux or macOS machine with Python 3.12 or newer, signed in with the owner's Google account; nothing in the sandbox or in root's tooling calls it. `scripts/colab_cli_job.py` turns one job that is already staged for the R2 exchange (`colab-exchange.md`, steps 1-4) into ONE self-contained file, `<job_id>.colab.py`, that `colab exec -f` can run on a fresh VM with no Drive: the notebook's own cells, unchanged, run by a small runner the way `modal_run.py` runs them (`RUN = True` set by the runner, the `RUN = False` cell left out, so the hard stop, the re-run guard and the sha256 checks are the notebook's own). Only the Colab-only calls are faked: `drive.mount` is a no-op, the job folder is a local folder on the VM (`/content/eav-jobs/<job_id>`), and `exchange.json` is written there from the text embedded in the file, so the notebook downloads `inputs.zip` from, and PUTs `outputs.tar` to, the signed R2 URLs exactly as it does in a browser. There is no `userdata` (no Colab secrets), so a gated model (the Indic Parler narration job) is refused; run that one in the browser.

Per job (the controller does the first block, the owner's machine the second, the controller the third):

```sh
# 1. controller: stage and sign as in colab-exchange.md, then
python3 skills/earnalism-audiovisual/software/scripts/colab_cli_job.py --root <title root> --job <job_id> --check
python3 skills/earnalism-audiovisual/software/scripts/colab_cli_job.py --root <title root> --job <job_id> --out <dir outside the repo>
# 2. owner's machine, with the file copied there (it holds the signed URLs: mode 0600, never committed or pasted)
colab new -s <job_id> --gpu A100              # no A100: colab new -s <job_id> --gpu L4
colab exec -s <job_id> -f <job_id>.colab.py --timeout 0
colab stop -s <job_id>                        # ALWAYS, after success and after any failure; then delete <job_id>.colab.py
# 3. controller
python3 -m eav.cli exchange-collect <job_id> --root <title root> --units <CU Colab shows>
```

`--check` verifies and writes nothing; `--dry-run` prints what would be written. Both, and the real run, refuse (exit 2, nothing written) a job kind that cannot run this way (`reel_clips`, `sfx`), a job with no `exchange.json`, an exchange that expires in under 2 h or before the job's hard stop plus set-up, a notebook whose sha256, hard stops or GPU floor differ from its build manifest, a gated model, an output path that exists (never overwritten), and an output folder inside a git work tree.

- **Always `colab stop`.** The script never releases the VM: a finished job, a failed job and the notebook's hard stop all leave it allocated, and an idle A100 keeps burning compute units (about 2 CU by the brief's estimate; unmeasured here). `colab run` (new, exec, stop in one) removes the step to forget, at the cost of choosing the GPU in one command.
- **GPU order: A100, then an L4 with at least 22 GiB, and H100 only if the owner asks.** The jobs are L4-class (the notebook's GPU cell checks the memory and logs `gpu chosen:`; a smaller GPU, a T4 with 15 GiB, is refused before any download). Every job's forecast already reserves the dearer of its A100 and L4 runs, so an A100 session settles under its reservation (section 2). An H100 is faster than the notebooks need and its CU rate is unmeasured.
- **Reading the result.** Success is the last line `colab_cli_job: <job_id> done ...: outputs.tar uploaded (HTTP 200), manifest COMPLETE` and exit 0. Non-zero means: the notebook's hard stop ended the cells (the runner ends the cells, and the process itself 60 s later if a blocking call ignores the interrupt; nothing is uploaded), a cell failed (its traceback is printed with the signed URLs hidden), the PUT did not print exactly `HTTP 200`, or the manifest says INCOMPLETE (the tar did go up; `exchange-collect` will hold it, so `close` the job with the CU Colab shows). A line `still running, N s` is printed every 5 minutes so a long silent stretch (model download, generation) is visible.
- **No resume on the VM's death.** The browser notebook keeps progress in Drive and continues after a disconnect; this route keeps it on the VM only. A VM that dies mid-job loses its unsaved items, and the job's reservation is closed or re-run as for any failed Colab session; running `colab exec` again in the same live session should resume from the local folder (untested), and the notebook's re-run guard refuses a folder already holding a COMPLETE manifest.

**Unverified (nothing here has been run on a real Colab VM; the script was run only against a loopback stand-in for the two signed URLs with a tiny test notebook made of the real re-run, clock, verify and manifest cells, and generated, not run, for a real `film_clips` job):**
- that `colab exec` runs a script to completion across a long silent period (up to the job's hard stop, 3192 s for a film clip session) and returns its exit status, rather than dropping the call; the 5-minute line is a mitigation, not a test;
- that no Drive is needed on a real VM (the cells' only Drive use is the mount and the job folder, both replaced; every other path they use is local);
- that the hard stop's interrupt reaches the cells inside the CLI's execution context (the 60 s process exit is the fallback);
- that a notebook's pip cell does not break a process that has already imported `huggingface_hub` (the Modal failure of section 7 came from exactly this; the same cell order ran in the browser kernel, so it is a risk, not a known failure);
- the concurrency limit: the owner reports that browser Colab sessions cannot run in parallel; whether two `colab` sessions can is unknown, so run one job at a time until measured;
- the CU the CLI session consumes and where the owner reads it (report the balance before and after, as in section 1).
Add a line here after the first real run, with the figures (retro rule 6, `autonomy.md`).

## 12. Running a batch notebook through the colab CLI on the owner's Mac (14 Dec 2026)

When the browser cannot get a GPU, root runs the batch from the owner's own computer (attached to the session by Remote Control), where `colab` 0.8.1 is installed and signed in. Findings, all measured on 14 Dec 2026:
- **Entitlement, not stock.** On the owner's Pro+ account `colab new --gpu H100` and `--gpu G4` are refused at once ("Backend rejected accelerator ... You may not have quota or entitlement"): retrying cannot help, so do not loop on them. `--gpu A100 --high-mem` gave an **A100-SXM4-80GB** (81,920 MiB) with 167 GB RAM, which takes the 70 GiB sheets and edit jobs (the GPU cells check memory, not the name). An A100 can still be out of stock for a while (HTTP 503): loop on that.
- `colab usage` prints the compute-unit balance (876.8 CU that day); `colab sessions` lists live sessions.
- **Drive:** `colab drivemount -s S` mounts Drive at /content/drive (it may open a consent page in the owner's browser). A notebook's own `drive.mount()` then hangs inside `colab exec` (it waits for a browser), and `userdata.get` cannot work (no Secrets in a CLI session; huggingface_hub also calls it, so raising a plain error breaks even a public model's `auth_check`). `scripts/colab_cli_batch/eav_cli_batch.py` runs the batch notebook's code cells unchanged with RUN = True after replacing only those two: `drive.mount` becomes a no-op and `userdata.get` raises Colab's own `SecretNotFoundError`. The jobs read their `exchange.json` from their Drive folders as in the browser, so no signed URL passes through root.
- **Drive consent on every new VM (measured 14 Dec 2026):** each session asks the owner to approve a Google consent page (`dfs_ephemeral`). Without a terminal the CLI reads stdin for "Enter after you have granted access"; feeding `/dev/null` went on before any click, propagation failed with HTTP 400, and `drivemount` still exited 0, so both first A100 sessions stopped within seconds. `eav_batch.sh`/`eav_queue.sh` now feed a delayed Enter at 100 s (the VM's own mount gives up after 120 s; once approved, the next try mounts at once), checks the mount from inside the VM (`mount_check.py`), retries up to 8 times and posts a macOS notification each time. The owner must be at the Mac to click when a GPU arrives.
- **One A100 at a time; queue by owner presence (14 Dec 2026):** a second A100 request is refused with HTTP 412 "precondition failed" while one is held, so `eav_queue.sh SESSION NB1 HASH1 NB2 HASH2 ...` runs batches one after another and requests a GPU only while the owner has touched the Mac in the last 10 minutes; with no consent after 8 tries it returns the GPU and waits.
- **Code hash, not file hash:** opening a batch notebook in Colab rewrites the file (metadata, outputs) and the owner may set RUN = True, so `eav_cli_batch.py` checks the hash of the code cells with the RUN line normalised (`python3 eav_cli_batch.py --hash colab_batch.ipynb`). On 14 Dec the file sha256 refused a Drive copy whose code was identical.
- `scripts/colab_cli_batch/eav_batch.sh SESSION NB_ON_DRIVE SHA [TRIES] [GPU...]` loops `colab new` every 90 s, mounts Drive, runs the batch with `--timeout 0`, and always `colab stop`s. Launch it detached with `nohup caffeinate -i /bin/bash eav_batch.sh ... > LOG 2>&1 &` (the Mac must not sleep; a background command of an attached machine is stopped when it detaches and never notifies the session, so read its log).
- Open: whether two A100 sessions may run at once (both batches were queued together; read the logs), and the A100's CU rate on this plan (read `colab usage` while a session runs).

## 13. The owner's allocation rule: six Colab attempts, then RunPod (16 Dec 2026)

Owner instruction, 16 December 2026 (AGENTS.md): for each GPU job, six Colab allocation attempts 3.5 minutes apart, and RunPod through the runpod-jobs workflow when the sixth gets no GPU. First use, scene f01s008's edit job, measured the same day:
- **Ask for the GPU before staging the job.** A job that has been uploaded or staged for the Colab exchange is refused by `modal-request` (it could run twice), so a job staged first and then refused a GPU had to be superseded and rebuilt under a new id. Order: build the job, make the six attempts with a bare `colab new -s NAME --gpu A100 --high-mem`, and run `exchange-stage` only once a session exists. With no session after the sixth answer, request the unstaged job on RunPod (`modal-request JOB --backend runpod --colab-units 0`).
- **An attempt counts when Colab has answered it.** With no capacity `colab new` answers by itself after about 3 minutes 20 seconds with HTTP 503; an attempt cut short before that (the attached Mac's foreground limit is 2 minutes) says nothing and is not counted. Start each attempt as its own background command and read its output file; start the next one 3.5 minutes after the previous one started.
- After the last attempt run `colab sessions` and stop any session by name: a late allocation would otherwise bill units with nothing running.
- The rule is in no script yet: `eav_batch.sh` still loops every 90 s without a limit (section 12) and is not the owner's rule. Do not use it for this until it takes the count and the gap.
- A job over 17 edit candidates passes the RunPod route's time limit; build it as legs. One leg's worst case reserves most of the US$15 managed-GPU part of the pilot envelope, so the next leg can be requested only after the first has settled.
