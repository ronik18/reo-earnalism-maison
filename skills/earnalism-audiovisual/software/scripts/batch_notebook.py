#!/usr/bin/env python3
"""Build one Colab notebook that runs several built Colab jobs back to back in a single runtime (one GPU allocation).

usage: python3 batch_notebook.py TITLE_ROOT SLUG JOB_ID [OTHER_TITLE_ROOT::JOB_ID ...] [--budget-hours 6] [--branch BRANCH] [--exchange]
A job of another title is written OTHER_TITLE_ROOT::JOB_ID; it runs from its own Drive folder (its build manifest's
drive_dir), so one runtime can serve several titles. The batch itself lives under the first TITLE_ROOT.
Writes <TITLE_ROOT>/batches/<SLUG>/colab_batch.ipynb and batch.json, and the Codex prompt
production/audiovisual/codex-prompts/owner-colab-batch-<date>-<time>-<SLUG>-1.md (it names every job id, so handover_check.py finds it).

Why: a Colab Pro session that is refused an L4/A100 costs the owner repeated retries, and every job used to need its own
allocation. The batch notebook is a driver only. For each job it reads that job's own, unmodified `<kind>.ipynb` from the
job's Drive folder (its sha256 must equal the build manifest's notebook_sha256), runs the notebook's cells in a fresh
namespace with RUN = True, and then frees the GPU memory before the next job. Nothing about a job changes: same inputs.zip,
same hard stop (its Timer calls google.colab.runtime.unassign(), which the driver swaps for a per-job stop so one job's hard
stop ends that job only), same manifest.json and outputs in the job's own Drive folder. The driver writes only into its own
folder (batch-<SLUG>/) because a job folder's manifest must list every file in it.
Safety: the driver refuses a job whose notebook differs from the build, whose inputs.zip is missing or differs from the build
(unless the job has an exchange.json), or whose Drive folder already holds a COMPLETE manifest; it starts a job only when
the batch time budget still covers the job's hard stop plus set-up; it stops after two jobs in a row fail; it ends the
runtime at the end (UNASSIGN_AT_END) so no CU burn after the last job. The cells run in the notebook's own kernel
process, so a pip cell that upgrades a library that a former job had imported is a risk the driver avoids by only
accepting jobs of the same builder pins (diffusers pin must be equal across the batch).
"""
import datetime, hashlib, json, subprocess, sys
from pathlib import Path

args = sys.argv[1:]
budget_h, branch = 6.0, None
# --exchange: every job's inputs arrive through the signed R2 exchange (exchange.json, written after signing), so the
# Codex prompt never asks for an inputs.zip download even when the batch is built before the URLs are signed.
all_exchange = "--exchange" in args
if all_exchange:
    args.remove("--exchange")
for flag in ("--budget-hours", "--branch"):
    if flag in args:
        i = args.index(flag); val = args[i + 1]; del args[i:i + 2]
        if flag == "--budget-hours":
            budget_h = float(val)
        else:
            branch = val
root, slug, jobs = Path(args[0]).resolve(), args[1], args[2:]
if not jobs:
    sys.exit("give at least one job id")
# The repository is the ancestor that holds production/audiovisual (a title root may be nested, e.g.
# production/audiovisual/<series>/<chapter>); the Drive folder is named after the jobs' own title slug (the build
# manifest's "title", which may differ from the folder name), else the folder name.
def _repo_of(r):
    return next((p for p in r.parents if (p / "production" / "audiovisual").is_dir() and r.is_relative_to(p / "production")),
                r.parents[2])


repo = _repo_of(root)
rel_root = root.relative_to(repo).as_posix()
title = root.name
branch = branch or subprocess.run(["git", "-C", str(repo), "branch", "--show-current"], capture_output=True, text=True).stdout.strip()
gh = subprocess.run(["git", "-C", str(repo), "remote", "get-url", "origin"], capture_output=True, text=True).stdout.strip().split("github.com")[-1].strip(":/").removesuffix(".git")


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


entries, pins, job_titles = [], set(), set()
for spec in jobs:
    jroot, j = (Path(spec.split("::", 1)[0]).resolve(), spec.split("::", 1)[1]) if "::" in spec else (root, spec)
    d = jroot / "jobs" / j
    b = json.load(open(d / "build-manifest.json"))
    if b["kind"] == "reel_clips":
        sys.exit(f"{j}: reel_clips jobs cannot run in a batch")
    nb = d / f"{b['kind']}.ipynb"
    if sha(nb) != b["notebook_sha256"]:
        sys.exit(f"{j}: the notebook on disk differs from its build manifest; rebuild the job")
    pins.add(b.get("diffusers"))
    jtitle = b.get("title") or jroot.name
    if jroot == root:
        job_titles.add(jtitle)
    entries.append({"job_id": j, "kind": b["kind"], "notebook": nb.name, "notebook_sha256": b["notebook_sha256"],
                    "inputs_sha256": b["inputs_sha256"], "deadline_seconds": int(b["deadline_seconds"]),
                    "min_vram_gib": int(b.get("min_vram_gib") or 0), "title": jtitle,
                    "drive_dir": b.get("drive_dir") or f"/content/drive/MyDrive/earnalism-audiovisual/{jtitle}/{j}",
                    "exchange": all_exchange or (d / "exchange.json").is_file(),
                    "rel_root": jroot.relative_to(_repo_of(jroot)).as_posix()})
    if len({e["job_id"] for e in entries}) < len(entries):
        sys.exit(f"{j}: the same job id twice in one batch")
if len(job_titles) > 1:
    sys.exit(f"the jobs of {root} name different titles {sorted(job_titles)}; give the other title's jobs as ROOT::JOB")
title = job_titles.pop() if job_titles else title
# An 80 GB job (sheets: Qwen-Image bf16) cannot run on Colab's L4 or 40 GB A100: ask for the H100 (80 GB) or, when the H100
# is greyed out, the G4 (RTX PRO 6000 Blackwell, 96 GB). The GPU cell checks memory, not the name, so both pass it.
big = max(e["min_vram_gib"] for e in entries) > 40
gpu_ask = ("H100 GPU, or G4 GPU when the H100 is greyed out (80 GB or more; no L4 or 40 GB A100)" if big
           else "A100 GPU (or L4)")
if len(pins) > 1:
    sys.exit(f"the jobs pin different diffusers versions {sorted(map(str, pins))}; run them in separate batches")
budget_s = int(budget_h * 3600)
need = max(e["deadline_seconds"] for e in entries) + 900
if budget_s < need:
    sys.exit(f"the batch budget {budget_s} s is shorter than the longest job's hard stop plus set-up ({need} s)")

CONFIG = f'''if RUN is not True:
    raise RuntimeError("RUN is False; set RUN = True in the first cell to run this batch")
BATCH_ID = {slug!r}
TITLE = {title!r}
# Each job runs from its own Drive folder (JOBS[i]["drive_dir"]), whatever title it belongs to.
BATCH_DIR = '/content/drive/MyDrive/earnalism-audiovisual/{title}/batch-' + BATCH_ID
# Seconds this batch may run in one runtime. A job starts only if its hard stop plus 900 s of set-up still fits.
BATCH_BUDGET_S = {budget_s}
# End the runtime when the batch is over so no compute units burn after the last job.
UNASSIGN_AT_END = True
JOBS = {json.dumps([{k: v for k, v in e.items() if k not in ('exchange', 'rel_root')} for e in entries], indent=1)}
GPU_ASK = {gpu_ask!r}
'''

GPU = '''if RUN is not True:
    raise RuntimeError("RUN is False; set RUN = True in the first cell to run this batch")
import pathlib, shutil, subprocess, time
from google.colab import drive, userdata, runtime as _real_runtime
drive.mount("/content/drive")
_smi = shutil.which("nvidia-smi")
_q = subprocess.run([_smi, "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"], capture_output=True, text=True) if _smi else None
if not _smi or _q.returncode != 0 or not _q.stdout.strip():
    raise RuntimeError("No GPU attached: Runtime -> Disconnect and delete runtime, then Runtime -> Change runtime type -> "
                       + GPU_ASK + ", Save, Connect, and Run all again")
_name, _mib = [x.strip() for x in _q.stdout.strip().splitlines()[0].rsplit(",", 1)]
GPU_NAME, GPU_GIB = _name, float(_mib) / 1024
_need = max(j["min_vram_gib"] for j in JOBS)
if GPU_GIB < _need - 1.5:
    raise RuntimeError(("gpu chosen: %s with %.1f GiB; these jobs need %d GiB. Runtime -> Disconnect and delete runtime, "
                        "then Change runtime type -> " % (GPU_NAME, GPU_GIB, _need)) + GPU_ASK + ", Save, Connect, and Run all again")
print("gpu chosen: %s, %.1f GiB; %d job(s); budget %d s" % (GPU_NAME, GPU_GIB, len(JOBS), BATCH_BUDGET_S))
BATCH_T0 = time.time()
pathlib.Path(BATCH_DIR).mkdir(parents=True, exist_ok=True)
'''

DRIVER = '''if RUN is not True:
    raise RuntimeError("RUN is False; set RUN = True in the first cell to run this batch")
import gc, hashlib, json, pathlib, sys, threading, time, traceback, types, _thread
import google.colab as _real_colab

SETUP_S = 900


class _Runtime:
    """What a job's hard stop calls instead of unassigning the whole runtime: it ends that job only."""
    def __init__(self):
        self.stopped, self.closed = False, False
        self.lock, self.interrupted = threading.Lock(), threading.Event()

    def unassign(self):
        with self.lock:
            if self.closed:
                return
            self.stopped = True
        sys.stdout.flush(); sys.stderr.flush()
        if threading.current_thread() is not threading.main_thread():
            _thread.interrupt_main(); self.interrupted.set()
            return
        self.interrupted.set()
        raise SystemExit("job hard stop")


def _shim(rt):
    mod = types.ModuleType("google.colab")
    mod.__dict__.update({k: v for k, v in vars(_real_colab).items() if k not in ("__name__", "__spec__", "__loader__")})
    mod.__spec__ = _real_colab.__spec__
    mod.runtime = rt
    return mod


def _sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _cells(path):
    nb = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    code = ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]
    if len(code) < 3 or code[0].strip() != "RUN = False":
        raise ValueError("not an eav job notebook: the first code cell must be `RUN = False`")
    return code[1:]


def _log(rec):
    rec["at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    with open(BATCH_DIR + "/batch-progress.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(rec) + chr(10))
    print("BATCH", json.dumps(rec))


def _precheck(job):
    folder = pathlib.Path(job["drive_dir"])
    nb = folder / job["notebook"]
    if not nb.is_file():
        return None, "missing_notebook"
    if _sha(nb) != job["notebook_sha256"]:
        return None, "notebook_differs_from_build"
    done = folder / "manifest.json"
    try:
        prev = json.loads(done.read_text()) if done.is_file() else {}
    except (OSError, ValueError):
        prev = {}
    if prev.get("job_id") == job["job_id"] and prev.get("status") == "COMPLETE":
        return None, "already_complete"
    if not (folder / "exchange.json").is_file():
        z = folder / "inputs.zip"
        if not z.is_file():
            return None, "missing_inputs_zip"
        if _sha(z) != job["inputs_sha256"]:
            return None, "inputs_zip_differs_from_build"
    return nb, None


def _run_job(job, nb):
    cells = _cells(nb)
    g = {"__name__": "__main__", "RUN": True, "HARD_STOPPED": False}
    rt = _Runtime()
    saved = sys.modules.get("google.colab")
    sys.modules["google.colab"] = _shim(rt)
    finished, error = False, None
    try:
        try:
            try:
                for i, source in enumerate(cells):
                    if rt.stopped:
                        raise SystemExit("job hard stop")
                    exec(compile(source, "<%s cell %d>" % (job["job_id"], i), "exec"), g)
                finished = True
            finally:
                guard = g.get("STOP_GUARD")
                if guard is not None:
                    guard.cancel()
                # End this job's heartbeat and wait for its thread before the namespace is cleared below; a thread
                # left running wakes into an empty namespace and prints a NameError beside a healthy run.
                beat, hb = g.get("HEARTBEAT_STOP"), g.get("_heartbeat")
                if beat is not None:
                    beat.set()
                    for t in threading.enumerate():
                        if hb is not None and getattr(t, "_target", None) is hb:
                            t.join(10)
                with rt.lock:
                    rt.closed = True
                    stopping = rt.stopped
                if stopping:
                    rt.interrupted.wait(5.0)
                    for _ in range(10):
                        time.sleep(0.01)
                sys.stdout.flush()
        except (SystemExit, KeyboardInterrupt):
            if not rt.stopped:
                raise
        except Exception as e:
            error = "%s: %s" % (type(e).__name__, e)
            print("".join(traceback.format_exception(type(e), e, e.__traceback__))[-3000:])
    finally:
        if saved is None:
            sys.modules.pop("google.colab", None)
        else:
            sys.modules["google.colab"] = saved
    hard = rt.stopped and not finished
    g.clear()
    return ("failed" if error else "hard_stopped" if hard else "ok" if finished else "failed"), error


def _free_gpu():
    gc.collect()
    try:
        import torch
        torch.cuda.empty_cache()
    except Exception:
        pass


results, fails_in_a_row = [], 0
for job in JOBS:
    left = BATCH_BUDGET_S - (time.time() - BATCH_T0)
    nb, why = _precheck(job)
    if why is None and left < job["deadline_seconds"] + SETUP_S:
        why = "skipped_time_budget (%d s left, job needs %d s)" % (left, job["deadline_seconds"] + SETUP_S)
    if why is not None:
        _log({"job_id": job["job_id"], "status": "skipped", "reason": why})
        results.append({"job_id": job["job_id"], "status": "skipped", "reason": why, "seconds": 0})
        continue
    if fails_in_a_row >= 2:
        _log({"job_id": job["job_id"], "status": "skipped", "reason": "two jobs failed in a row; batch stopped"})
        results.append({"job_id": job["job_id"], "status": "skipped", "reason": "batch stopped after two failures", "seconds": 0})
        continue
    t0 = time.time()
    _log({"job_id": job["job_id"], "status": "started", "gpu": GPU_NAME})
    status, error = _run_job(job, nb)
    secs = round(time.time() - t0, 1)
    _free_gpu()
    fails_in_a_row = fails_in_a_row + 1 if status == "failed" else 0
    rec = {"job_id": job["job_id"], "status": status, "seconds": secs}
    if error:
        rec["error"] = error[:400]
    _log(rec)
    results.append(rec)

total = round(time.time() - BATCH_T0, 1)
summary = {"batch_id": BATCH_ID, "gpu": GPU_NAME, "gpu_gib": round(GPU_GIB, 1), "total_seconds": total, "jobs": results}
pathlib.Path(BATCH_DIR, "batch-summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
print("BATCH SUMMARY", json.dumps(summary))
if UNASSIGN_AT_END:
    print("batch finished: ending the runtime so no compute units burn")
    _real_runtime.unassign()
'''

INTRO = f"""# Earnalism Colab batch `{slug}` ({', '.join(sorted({e['title'] for e in entries}))})

Runs {len(entries)} built job(s) back to back in this one runtime, so the GPU is allocated once: {', '.join(e['job_id'] for e in entries)}.
Each job's own notebook is read from its Drive folder and checked against its build (sha256), and runs unchanged with its own hard stop;
its outputs and `manifest.json` land in that job's own folder. This notebook writes only `batch-{slug}/batch-progress.jsonl` and
`batch-summary.json` beside itself.

Set `RUN = True` in the first cell, then Run all, once. If the Colab Secrets panel offers notebook access to `HF_TOKEN`, allow it.
Budget {budget_h:g} h; a job starts only if its hard stop plus 900 s of set-up still fits. The runtime is ended when the batch is over.

GPU: Runtime -> Change runtime type -> {gpu_ask}, before you connect. Keep the tab open and answer any "Are you still there?"
check. If Colab itself disconnects the runtime, connect again with the same GPU, set `RUN = True` and Run all once more: finished
jobs are skipped and a partly done job resumes from its Drive progress inside the time it has left (an edit or retouch
job built before the per-item resume of 15 Dec 2026 starts again at its first item).
"""


def code(src):
    return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": src.splitlines(True)}


nb = {"nbformat": 4, "nbformat_minor": 5,
      "metadata": {"colab": {"provenance": []}, "kernelspec": {"name": "python3", "display_name": "Python 3"},
                   "accelerator": "GPU"},
      "cells": [{"cell_type": "markdown", "metadata": {}, "source": INTRO.splitlines(True)},
                code("RUN = False"), code(CONFIG), code(GPU), code(DRIVER)]}
out_dir = root / "batches" / slug
out_dir.mkdir(parents=True, exist_ok=True)
(out_dir / "colab_batch.ipynb").write_text(json.dumps(nb, indent=1, ensure_ascii=False), encoding="utf-8")
(out_dir / "batch.json").write_text(json.dumps({"batch_id": slug, "title": title, "budget_seconds": budget_s, "jobs": entries},
                                                indent=1), encoding="utf-8")

# ---- the Codex prompt (the owner's browser agent) ----
now = datetime.datetime.now(datetime.timezone.utc)
pdir = repo / "production/audiovisual/codex-prompts"
n = 1
while list(pdir.glob(f"owner-colab-batch-*-{slug}-{n}.md")):
    n += 1
ppath = pdir / f"owner-colab-batch-{now:%Y-%m-%d-%H%M%S}-{slug}-{n}.md"
drive_base = f"earnalism-audiovisual/{title}"
titles_all = sorted({e["title"] for e in entries})
if big:   # these jobs need 80 GB: Colab's H100 (80 GB) or G4 (96 GB); its A100 is 40 GB and the L4 24 GB, both refused
    step2_gpu, step3_gpu, step3_order, runtime_line = ("**H100 GPU**, or **G4 GPU** when the H100 is greyed out (these jobs "
                                                       "need about 70 GiB: the H100 has 80 GB and the G4 96 GB; do not take an "
                                                       "A100 or an L4: the first cell refuses them)", "an H100 or a G4",
                                                       "H100 first and then G4", "H100 or G4")
else:
    step2_gpu, step3_gpu, step3_order, runtime_line = ("**A100 GPU** first (an L4 only if no A100 is offered)",
                                                       "an A100 or an L4", "A100 first and then L4", "A100 or L4")
rel_batch = f"{rel_root}/batches/{slug}"
def _mb(path):
    return f"{path.stat().st_size / 1e6:.1f} MB" if path.is_file() else "size unknown"


def _folder_line(e):
    jdir = repo / e["rel_root"] / "jobs" / e["job_id"]
    dpath = f"earnalism-audiovisual/{e['title']}/{e['job_id']}"
    if e["exchange"]:   # inputs arrive through the signed R2 exchange: the folder holds exchange.json and the notebook only
        return (f"   - `{dpath}/`: `exchange.json` and `{e['notebook']}` ({_mb(jdir / e['notebook'])}). Root uploads these; "
                f"check only that both are listed. Never open `exchange.json`. If `{e['notebook']}` is missing, download it from "
                f"https://github.com/{gh}/blob/{branch}/{e['rel_root']}/jobs/{e['job_id']}/ (Download raw file button) and upload it there.")
    return (f"   - `{dpath}/`: `inputs.zip` ({_mb(jdir / 'inputs.zip')}) and `{e['notebook']}` "
            f"({_mb(jdir / e['notebook'])}). Download both from "
            f"https://github.com/{gh}/blob/{branch}/{e['rel_root']}/jobs/{e['job_id']}/ (Download raw file button, signed in as the owner) "
            f"and upload them into that Drive folder (create the folder if it is absent).")


folders = "\n".join(_folder_line(e) for e in entries)
ppath.write_text(f"""# Codex prompt: Colab batch {slug} ({', '.join(titles_all)}), {len(entries)} job(s) in ONE runtime

You are operating Google Colab and Google Drive in the owner's signed-in browser (Colab Pro) for the Earnalism project. This is a single
notebook that runs all the jobs below back to back in one runtime, so you ask Colab for a GPU once, not once per job.

Rules:
- Spend nothing beyond the compute units the batch uses. Do not upgrade any plan or add a payment method.
- Never open, move, rename or copy `exchange.json` or paste any URL with a signature; never copy a secret value.
- Do not publish, share, delete or edit anything other than what a step says. If a page asks for a sign-in, a code or a payment, stop and report what it asks.

Jobs in this batch (in this order): {', '.join(e['job_id'] for e in entries)}

## Steps

1. **Stage the files first. Nothing else may start until this step is verified.** On 6 Dec 2026 the first run of this batch skipped every job
   in 5 seconds because the job folders were never created in Drive. In Google Drive (My Drive) make sure these exist, and change nothing else:
   - `{drive_base}/batch-{slug}/colab_batch.ipynb`. If missing, download it from
     https://github.com/{gh}/blob/{branch}/{rel_batch}/ (`colab_batch.ipynb`, Download raw file button) and upload it into that Drive folder (create the folder path if absent).
{folders}
   Then open each of those folders in Drive and check that both files are listed with about the sizes above. **If any file is missing or
   any download or upload fails, stop here: do not open Colab, do not run anything, and report which file and what the page said.**
2. Open `colab_batch.ipynb` from `{drive_base}/batch-{slug}/` in Colab. Runtime → Change runtime type → {step2_gpu}. Save. Do this **before** connecting, so Colab allocates the GPU you chose in one step.
3. If Colab does not give you {step3_gpu} (a T4, no GPU, or "unavailable"): Runtime → Disconnect and delete runtime, wait one minute, and try again, {step3_order}. Stop after 6 tries and report exactly what Colab said each time. Never keep a T4 runtime.
4. Open the resources panel (Runtime → View resources) and write down the **compute units balance**.
5. In the **first cell** change `RUN = False` to `RUN = True`. Change nothing else.
6. Runtime → Run all, **once**. Allow the Google Drive mount for the owner's account. If a Secrets prompt offers notebook access to `HF_TOKEN`, allow it.
7. Keep the tab open until the last cell prints `batch finished`, and answer any "Are you still there?" check Colab shows. The notebook ends the runtime itself. A cell that stops on purpose or fails: copy its message exactly; do not work around it and do not press Run all again. **Only if Colab itself disconnects the runtime** (an unanswered check, a browser crash, or Colab's 24-hour limit): Connect again with the same GPU type, set `RUN = True` and Run all once more. Jobs whose folder already holds a COMPLETE `manifest.json` are skipped, and a partly done job resumes from its Drive progress inside the time it has left (an edit or retouch job built before the per-item resume of 15 Dec 2026 starts again at its first item). Do this at most twice, and report each disconnect with its time.
8. Refresh the resources panel and write down the **balance after**.

Report back in exactly this form:

```
Batch: {slug}
Staging verified (each job folder lists its notebook and inputs.zip or exchange.json): yes / no
Runtime: <{runtime_line}>
Allocation tries: <number> (what Colab said on each failed try)
Balance before: <number>
Balance after: <number>
Batch finished (saw "batch finished"): yes / no
batch-summary.json in the Drive folder batch-{slug}: yes / no (paste its contents)
Drive folders with manifest.json: <list the job ids that have one>
Last cell output (last 30 lines): <paste>
Anything unexpected: <text or "none">
```
""", encoding="utf-8")
print(out_dir / "colab_batch.ipynb")
print(ppath)
