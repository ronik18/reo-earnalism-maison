#!/usr/bin/env python3
"""Write the Codex prompt (the owner's browser agent) for one batch of built Colab jobs.

usage: python3 colab_prompt.py TITLE_ROOT SLUG JOB_ID [JOB_ID...] [--forecast JOB=CU ...] [--branch BRANCH]
Writes production/audiovisual/codex-prompts/owner-colab-batch-<YYYY-MM-DD>-<HHMMSS>-<slug>-<n>.md (once; never rewritten) and prints
its path. Standing rule (owner, 5 Dec 2026): every hand-over of a Colab run comes with this prompt in the same message; commit
and push it with record.json (Codex reads it only once pushed). It holds no signed URL and never exchange.json.
"""
import datetime, json, subprocess, sys
from pathlib import Path

root, slug, rest = Path(sys.argv[1]).resolve(), sys.argv[2], sys.argv[3:]
fc, jobs, branch, i = {}, [], None, 0
while i < len(rest):
    if rest[i] == "--forecast":
        k, v = rest[i + 1].split("="); fc[k] = v; i += 2
    elif rest[i] == "--branch":
        branch = rest[i + 1]; i += 2
    else:
        jobs.append(rest[i]); i += 1
repo = root.parents[2]
branch = branch or subprocess.run(["git", "-C", str(repo), "branch", "--show-current"], capture_output=True, text=True).stdout.strip()
gh = subprocess.run(["git", "-C", str(repo), "remote", "get-url", "origin"], capture_output=True, text=True).stdout.strip().split("github.com")[-1].strip(":/").removesuffix(".git")
title = root.name
now = datetime.datetime.now(datetime.timezone.utc)
out_dir = repo / "production/audiovisual/codex-prompts"
n = 1
while list(out_dir.glob(f"owner-colab-batch-*-{slug}-{n}.md")):
    n += 1
path = out_dir / f"owner-colab-batch-{now:%Y-%m-%d-%H%M%S}-{slug}-{n}.md"

blocks = []
for k, j in enumerate(jobs, 1):
    b = json.load(open(root / "jobs" / j / "build-manifest.json"))
    gpu = (b.get("gpu") or {}).get("preferred", "l4").upper()
    mins = max(1, round(b.get("deadline_seconds", 1800) / 60))
    rel = f"production/audiovisual/{title}/jobs/{j}"
    drive = f"earnalism-audiovisual/{title}/{j}"
    blocks.append(f"""## Job {k}: {j} ({b['kind']}, {gpu})

Forecast {fc.get(j, 'under 1')} compute units, hard stop about {mins} minutes. The notebook downloads its own models and uploads nothing you need to handle.

1. In Google Drive open `{drive}/` (My Drive). It must hold `inputs.zip` and `{b['kind']}.ipynb`. If either is missing, download it from
   https://github.com/{gh}/blob/{branch}/{rel}/ (`inputs.zip`, `{b['kind']}.ipynb`; use the Download raw file button, sign in as the owner) and upload it
   into that Drive folder (create the folder path if absent). Change nothing else in Drive.
2. Open `{b['kind']}.ipynb` from that folder in Colab. Runtime → Change runtime type → **{'A100' if b['kind'] == 'film_clips' else gpu} GPU** ({'A100 first, L4 only if no A100 is offered; an A100 finishes a clip about 4x faster and costs less' if b['kind'] == 'film_clips' else 'an A100 only if no L4 is offered' if gpu == 'L4' else 'A100 if offered, else L4'}). Save.
3. Open the resources panel (Runtime → View resources) and write down the **compute units balance**.
4. In the **first cell** change `RUN = False` to `RUN = True`. Change nothing else.
5. Runtime → Run all. Allow the Google Drive mount for the owner's account if asked.
6. Wait for the last cell to finish. A cell that stops on purpose ("already complete", a GPU check, a time limit): copy its message exactly and do not work around it. A cell that fails: copy the last 30 lines of its output.
7. Runtime → Disconnect and delete runtime. Refresh the resources panel and write down the balance again.
8. **Run it once only.** Never press Run all a second time, even after a browser crash; report what you saw.
""")
text = f"""# Codex prompt: Colab batch {slug} ({title}), {len(jobs)} job(s)

You are operating Google Colab and Google Drive in the owner's signed-in browser for the Earnalism project. Run the jobs below one after
another (one runtime at a time). Each is independent: if one fails, report it and go on.

Rules:
- Spend nothing beyond the compute units the jobs use. Do not upgrade any plan or add a payment method.
- Never open, move, rename or copy `exchange.json` or paste any URL with a signature; never copy a secret value.
- Do not publish, share, delete or edit anything other than what a step says. If a page asks for a sign-in, a code or a payment, stop and report what it asks.

{chr(10).join(blocks)}
Report back in exactly this form (one block per job):

```
Job: <job id>
Runtime: <L4 or A100>
Balance before: <number>
Balance after: <number>
Finished: yes / no
Drive folder shows manifest.json and the output files: yes / no
Last cell output (last 30 lines): <paste, or "ran to the end">
Anything unexpected: <text or "none">
```
"""
path.write_text(text)
print(path)
