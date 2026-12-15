"""Runs inside a RunPod pod (the RunPod route, references/runpod-route.md): started by eav.runpod_boot once the
runner's payload is unpacked under HOME. Stdlib plus the notebook's own imports.

HOME/job.json   {"job_id", "kind", "apt": [packages], "pip_layers": [[requirement, ...], ...]}
HOME/cells.json the notebook's code cells (eav.modal_run.extract_cells), run exactly as on Modal
HOME/inputs.zip the job's inputs, already checked by the runner against the build manifest's sha256

It installs the system packages and the pip layers the Modal image carries (eav.modal_run: GPU_IMAGE_PACKAGES less the
torch packages the image pins, image_extras, image_layers), then runs the cells with eav.modal_run.run_cells in
HOME/jobs/<job_id>/, the same folder layout Colab writes to Drive, so `eav import` accepts it unchanged.
HOME/state.json records the phase and the outcome ("ok", "hard_stopped" or "failed" with the error).
"""
import json
import os
import shutil
import subprocess
import sys
import time
import traceback
from pathlib import Path


def _state(home: Path, **fields) -> None:
    path = home / "state.json"
    try:
        state = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        state = {}
    state.update(fields, updated_at=time.time())
    tmp = path.with_name("state.json.tmp")
    tmp.write_text(json.dumps(state, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def install(job: dict) -> None:
    """The apt packages the image lacks (dpkg -s), then each pip layer in order (as the Modal image does)."""
    apt = [p for p in job.get("apt") or [] if isinstance(p, str)]
    missing = [p for p in apt if subprocess.run(["dpkg", "-s", p], capture_output=True).returncode != 0]
    if missing:
        env = dict(os.environ, DEBIAN_FRONTEND="noninteractive")
        subprocess.run(["apt-get", "update", "-qq"], check=True, env=env)
        subprocess.run(["apt-get", "install", "-y", "-qq", "--no-install-recommends", *missing], check=True, env=env)
    for layer in job.get("pip_layers") or []:
        if layer:
            subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--no-cache-dir",
                            "--upgrade-strategy", "only-if-needed", *layer], check=True)


def main(home) -> int:
    home = Path(home)
    job = json.loads((home / "job.json").read_text(encoding="utf-8"))
    folder = home / "jobs" / job["job_id"]
    folder.mkdir(parents=True, exist_ok=True)
    _state(home, phase="installing", job_id=job["job_id"], started_at=time.time())
    try:
        install(job)
        shutil.copyfile(home / "inputs.zip", folder / "inputs.zip")
        os.environ.setdefault("HF_HOME", str(home / "hf-cache"))
        from eav.modal_run import run_cells   # stdlib only: shipped in the payload beside this module
        cells = json.loads((home / "cells.json").read_text(encoding="utf-8"))
        _state(home, phase="running")
        g = run_cells(cells, folder)
        outcome = "hard_stopped" if g.get("HARD_STOPPED") else "ok"
        _state(home, phase="done", outcome=outcome, error=None, finished_at=time.time())
        return 0
    except BaseException as e:   # a SIGTERM from the relay's stop arrives here as SystemExit too
        lines = traceback.format_exception_only(type(e), e)
        _state(home, phase="done", outcome="failed", error="".join(lines).strip()[-2000:],
               finished_at=time.time())
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    import signal
    signal.signal(signal.SIGTERM, lambda *_: sys.exit("stopped by the relay (the runner's time limit or EAV_DIE_AT)"))
    raise SystemExit(main(sys.argv[1]))
