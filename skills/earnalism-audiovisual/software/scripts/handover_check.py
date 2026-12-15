#!/usr/bin/env python3
"""Pre-hand-over check for a batch of built Colab jobs (run before telling the owner to start; no network, nothing written).

usage: python3 handover_check.py TITLE_ROOT JOB_ID [JOB_ID...] [--limit-mb 95]
Fails (exit 1) when a job's inputs.zip is over the limit (GitHub refuses a file over 100 MB, and the Codex route fetches the
job from git), when a job's folder lacks inputs.zip / the notebook, or when the batch has no Codex prompt naming it. Warns when
the working tree has unpushed commits (Codex reads only what is pushed). Prints each job's zip size and the batch's sum.
"""
import glob, os, subprocess, sys

args = sys.argv[1:]
limit = 95.0
if "--limit-mb" in args:
    i = args.index("--limit-mb"); limit = float(args[i + 1]); del args[i:i + 2]
root, jobs = os.path.abspath(args[0]), args[1:]
repo = subprocess.run(["git", "-C", root, "rev-parse", "--show-toplevel"], capture_output=True, text=True).stdout.strip()
bad, total = 0, 0.0
for j in jobs:
    d = f"{root}/jobs/{j}"
    z = f"{d}/inputs.zip"
    nb = [f for f in glob.glob(f"{d}/*.ipynb")]
    if not os.path.isfile(z) or not nb:
        print(f"FAIL {j}: missing inputs.zip or notebook"); bad += 1; continue
    mb = os.path.getsize(z) / 1e6; total += mb
    if mb > limit:
        print(f"FAIL {j}: inputs.zip {mb:.1f} MB over {limit:g} MB (split the build into scene groups, supersede the never-run job)"); bad += 1
    else:
        print(f"ok   {j}: inputs.zip {mb:.1f} MB")
prompts = glob.glob(f"{repo}/production/audiovisual/codex-prompts/owner-colab-batch-*.md")
for j in jobs:
    if not any(j in open(p, encoding="utf-8").read() for p in prompts):
        print(f"FAIL {j}: no Codex prompt names it (scripts/colab_prompt.py)"); bad += 1
ahead = subprocess.run(["git", "-C", repo, "rev-list", "--count", "@{u}..HEAD"], capture_output=True, text=True).stdout.strip()
if ahead not in ("", "0"):
    print(f"WARN {ahead} unpushed commit(s): the Codex route reads only what is pushed")
print(f"{len(jobs)} job(s), {total:.0f} MB of inputs; {'FAILED' if bad else 'ready'}")
sys.exit(1 if bad else 0)
