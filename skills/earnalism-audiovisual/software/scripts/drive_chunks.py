#!/usr/bin/env python3
"""Build a small CPU-only Colab notebook that splits big output files in finished jobs' Drive folders into parts.

usage: python3 drive_chunks.py TITLE_ROOT SLUG JOB_ID [JOB_ID...] [--branch BRANCH]
Writes <TITLE_ROOT>/batches/chunks-<SLUG>/drive_chunks.ipynb and the Codex prompt
production/audiovisual/codex-prompts/owner-colab-chunks-<date>-<time>-<SLUG>-1.md.

Why: the Drive connector used for `Fetch and import` refuses to download a file over 10 MB, and a Wan clip is 15-40 MB.
The notebook reads each job's Drive folder (never writes into it: the manifest must list every file there) and copies
every file over 8 MiB, except notebooks and inputs.zip, as 8 MiB parts into `<title>/_chunks/<job>/<name>.partNNN`
with `<name>.parts.json` (sizes and sha256 of every part and of the whole file). Root fetches the parts and
rejoins them with scripts/join_chunks.py, which verifies every hash. It needs no GPU, no secret and no network beyond Drive.
"""
import datetime, subprocess, sys
from pathlib import Path

args = sys.argv[1:]
branch = None
if "--branch" in args:
    i = args.index("--branch"); branch = args[i + 1]; del args[i:i + 2]
root, slug, jobs = Path(args[0]).resolve(), args[1], args[2:]
if not jobs:
    sys.exit("give at least one job id")
repo, title = root.parents[2], root.name
branch = branch or subprocess.run(["git", "-C", str(repo), "branch", "--show-current"], capture_output=True, text=True).stdout.strip()
gh = subprocess.run(["git", "-C", str(repo), "remote", "get-url", "origin"], capture_output=True, text=True).stdout.strip().split("github.com")[-1].strip(":/").removesuffix(".git")

CODE = '''import hashlib, json, os, pathlib
from google.colab import drive
drive.mount("/content/drive")
DRIVE_ROOT = pathlib.Path("/content/drive/MyDrive/earnalism-audiovisual/__TITLE__")
JOBS = __JOBS__
PART = 8 * 1024 * 1024
SKIP = (".ipynb", "inputs.zip")
for job in JOBS:
    src = DRIVE_ROOT / job
    if not (src / "manifest.json").is_file():
        print("SKIP", job, "no manifest.json in its Drive folder")
        continue
    dst = DRIVE_ROOT / "_chunks" / job
    dst.mkdir(parents=True, exist_ok=True)
    for f in sorted(src.iterdir()):
        if not f.is_file() or f.name.endswith(SKIP) or f.stat().st_size <= PART:
            continue
        meta_path = dst / (f.name + ".parts.json")
        if meta_path.is_file():
            print("already split", job, f.name)
            continue
        whole, parts, n = hashlib.sha256(), [], 0
        with open(f, "rb") as fh:
            while True:
                block = fh.read(PART)
                if not block:
                    break
                whole.update(block)
                pname = "%s.part%03d" % (f.name, n)
                (dst / pname).write_bytes(block)
                parts.append({"file": pname, "size": len(block), "sha256": hashlib.sha256(block).hexdigest()})
                n += 1
        meta_path.write_text(json.dumps({"name": f.name, "size": f.stat().st_size, "sha256": whole.hexdigest(), "parts": parts}))
        print("split", job, f.name, f.stat().st_size, "bytes into", n, "parts")
print("chunking finished")
from google.colab import runtime
runtime.unassign()
'''.replace("__TITLE__", title).replace("__JOBS__", repr(jobs))

nb = {"nbformat": 4, "nbformat_minor": 5,
      "metadata": {"colab": {"provenance": []}, "kernelspec": {"name": "python3", "display_name": "Python 3"}},
      "cells": [{"cell_type": "markdown", "metadata": {}, "source": ["Splits the big output files of finished jobs into 8 MiB parts under `_chunks/` in the same Drive tree. CPU only. Set `RUN = True` in the next cell, then Run all.\n"]},
                {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": ["RUN = False"]},
                {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
                 "source": ("if RUN is not True:\n    raise RuntimeError('Set RUN = True in the first cell to run this.')\n" + CODE).splitlines(True)}]}
import json
out_dir = root / "batches" / f"chunks-{slug}"
out_dir.mkdir(parents=True, exist_ok=True)
(out_dir / "drive_chunks.ipynb").write_text(json.dumps(nb, indent=1, ensure_ascii=False), encoding="utf-8")

now = datetime.datetime.now(datetime.timezone.utc)
pdir = repo / "production/audiovisual/codex-prompts"
n = 1
while list(pdir.glob(f"owner-colab-chunks-*-{slug}-{n}.md")):
    n += 1
ppath = pdir / f"owner-colab-chunks-{now:%Y-%m-%d-%H%M%S}-{slug}-{n}.md"
rel = f"production/audiovisual/{title}/batches/chunks-{slug}/drive_chunks.ipynb"
ppath.write_text(f"""# Codex prompt: split big output files in Drive ({slug}, {title}), {len(jobs)} job(s), CPU only

You are operating Google Colab and Google Drive in the owner's signed-in browser for the Earnalism project. This small notebook only
copies big files in already-finished jobs' Drive folders into 8 MiB parts in a new `_chunks` folder. It needs no GPU.

Rules:
- Spend nothing. Do not upgrade any plan or add a payment method. Use a **CPU runtime** (Runtime → Change runtime type → CPU / None), never a GPU.
- Never open, move, rename or copy `exchange.json` or paste any URL with a signature; never copy a secret value.
- Do not publish, share, delete or edit anything other than what a step says. Do not touch the job folders themselves. If a page asks for a sign-in, a code or a payment, stop and report what it asks.

Jobs: {', '.join(jobs)}

## Steps

1. Get the notebook into Colab. Either open it from GitHub in Colab:
   https://colab.research.google.com/github/{gh}/blob/{branch}/{rel}
   (File → Open notebook → GitHub tab, signed in as the owner, if the link asks), or download `drive_chunks.ipynb` from
   https://github.com/{gh}/blob/{branch}/{rel} (Download raw file button) and upload it to Colab (File → Upload notebook).
2. Runtime → Change runtime type → **CPU** (no GPU, no TPU). Save.
3. In the **first code cell** change `RUN = False` to `RUN = True`. Change nothing else.
4. Runtime → Run all, **once**. Allow the Google Drive mount for the owner's account.
5. Wait until the output says `chunking finished` (the runtime then ends itself). A cell that fails: copy its last 30 lines; do not run it again.
6. In Drive open `earnalism-audiovisual/{title}/_chunks/` and check there is one folder per job with `.part000` files and `.parts.json` files.

Report back in exactly this form:

```
Runtime: CPU
Finished (saw "chunking finished"): yes / no
Lines printed: <paste every "split ..." and "SKIP ..." line>
_chunks folder in Drive lists a folder for each job: yes / no
Anything unexpected: <text or "none">
```
""", encoding="utf-8")
print(out_dir / "drive_chunks.ipynb")
print(ppath)
