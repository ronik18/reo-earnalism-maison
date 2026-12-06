"""scripts/batch_notebook.py: the generated driver runs several fake job notebooks in one process with a per-job hard stop."""
import hashlib, json, os, stat, subprocess, sys, tempfile, types, unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "batch_notebook.py"


def _nb(cells):
    return {"nbformat": 4, "nbformat_minor": 5, "metadata": {}, "cells": [
        {"cell_type": "code", "metadata": {}, "outputs": [], "execution_count": None, "source": c.splitlines(True)} for c in cells]}


def _job_cells(job_id, body):
    return ["RUN = False",
            f"if RUN is not True:\n    raise RuntimeError('no')\nJOB_ID = {job_id!r}\nDRIVE_JOB_DIR = '/never/used'\n",
            "if RUN is not True:\n    raise RuntimeError('no')\nfrom google.colab import drive\ndrive.mount('/content/drive')\n",
            body]


OK_BODY = """if RUN is not True:
    raise RuntimeError('no')
import json, pathlib, os
d = pathlib.Path(os.environ['TEST_JOBS']) / JOB_ID
(d / 'manifest.json').write_text(json.dumps({'job_id': JOB_ID, 'status': 'COMPLETE'}))
"""
STOP_BODY = """if RUN is not True:
    raise RuntimeError('no')
import threading, time
def _hard_stop():
    from google.colab import runtime
    runtime.unassign()
STOP_GUARD = threading.Timer(0.3, _hard_stop)
STOP_GUARD.daemon = True
STOP_GUARD.start()
time.sleep(5)
raise RuntimeError('the hard stop should have ended this job first')
"""
FAIL_BODY = "if RUN is not True:\n    raise RuntimeError('no')\nraise RuntimeError('boom')\n"


class BatchNotebookTest(unittest.TestCase):
    def test_batch_runs_jobs_with_a_per_job_hard_stop(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            root = td / "production" / "audiovisual" / "tt"
            (td / "production/audiovisual/codex-prompts").mkdir(parents=True)
            drive = td / "drive"
            specs = [("job-a", OK_BODY), ("job-b", STOP_BODY), ("job-c", FAIL_BODY), ("job-d", FAIL_BODY), ("job-e", OK_BODY)]
            for jid, body in specs:
                d = root / "jobs" / jid
                d.mkdir(parents=True)
                nb = d / "film_clips.ipynb"
                nb.write_text(json.dumps(_nb(_job_cells(jid, body))))
                zbytes = ("zip-" + jid).encode()
                (drive / jid).mkdir(parents=True)
                (drive / jid / "inputs.zip").write_bytes(zbytes)
                (drive / jid / "film_clips.ipynb").write_bytes(nb.read_bytes())
                (d / "build-manifest.json").write_text(json.dumps({
                    "kind": "film_clips", "notebook_sha256": hashlib.sha256(nb.read_bytes()).hexdigest(),
                    "inputs_sha256": hashlib.sha256(zbytes).hexdigest(), "deadline_seconds": 100, "min_vram_gib": 22,
                    "diffusers": "diffusers==0.37.0"}))
            r = subprocess.run([sys.executable, str(SCRIPT), str(root), "t1"] + [j for j, _ in specs],
                               capture_output=True, text=True, cwd=td)
            self.assertEqual(r.returncode, 0, r.stderr)
            nbk = json.loads((root / "batches/t1/colab_batch.ipynb").read_text())
            cells = ["".join(c["source"]) for c in nbk["cells"] if c["cell_type"] == "code"]
            self.assertEqual(cells[0], "RUN = False")
            prompt = next((td / "production/audiovisual/codex-prompts").glob("owner-colab-batch-*-t1-1.md")).read_text()
            for jid, _ in specs:
                self.assertIn(jid, prompt)

            # a fake Colab: drive/userdata/runtime, and an nvidia-smi that reports an L4
            real_unassign = []
            colab = types.ModuleType("google.colab")
            colab.drive = types.SimpleNamespace(mount=lambda *a, **k: None)
            colab.userdata = types.SimpleNamespace(get=lambda k: (_ for _ in ()).throw(KeyError(k)))
            colab.runtime = types.SimpleNamespace(unassign=lambda: real_unassign.append(1))
            colab.__path__ = []
            google = sys.modules.get("google") or types.ModuleType("google")
            google.__path__ = getattr(google, "__path__", [])
            smi = td / "bin" / "nvidia-smi"
            smi.parent.mkdir()
            smi.write_text("#!/bin/sh\necho 'NVIDIA L4, 23034'\n")
            smi.chmod(smi.stat().st_mode | stat.S_IEXEC)
            saved = {k: sys.modules.get(k) for k in ("google", "google.colab")}
            sys.modules["google"], sys.modules["google.colab"] = google, colab
            old_path, old_env = os.environ["PATH"], os.environ.get("TEST_JOBS")
            os.environ["PATH"] = f"{smi.parent}:{old_path}"
            os.environ["TEST_JOBS"] = str(drive)
            try:
                g = {"RUN": True}
                for i, src in enumerate(cells[1:]):
                    src = src.replace("/content/drive/MyDrive/earnalism-audiovisual/tt", str(drive))
                    src = src.replace('drive.mount("/content/drive")', "drive.mount('/x')")
                    exec(compile(src, f"<batch {i}>", "exec"), g)
            finally:
                os.environ["PATH"] = old_path
                if old_env is None:
                    os.environ.pop("TEST_JOBS", None)
                else:
                    os.environ["TEST_JOBS"] = old_env
                for k, v in saved.items():
                    if v is None:
                        sys.modules.pop(k, None)
                    else:
                        sys.modules[k] = v
            summary = json.loads((drive / "batch-t1" / "batch-summary.json").read_text())
            status = {j["job_id"]: j["status"] for j in summary["jobs"]}
            self.assertEqual(status, {"job-a": "ok", "job-b": "hard_stopped", "job-c": "failed", "job-d": "failed", "job-e": "skipped"})
            self.assertTrue((drive / "job-a" / "manifest.json").is_file())
            self.assertFalse((drive / "job-e" / "manifest.json").exists())
            self.assertEqual(real_unassign, [1], "the batch ends the real runtime once, at the end")
            self.assertEqual(summary["gpu"], "NVIDIA L4")
            # nothing but the driver's own files was written beside the job folders' inputs
            self.assertEqual(sorted(p.name for p in (drive / "job-a").iterdir()), ["film_clips.ipynb", "inputs.zip", "manifest.json"])

    def test_refuses_a_notebook_that_differs_from_its_build(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            root = td / "production" / "audiovisual" / "tt"
            (td / "production/audiovisual/codex-prompts").mkdir(parents=True)
            d = root / "jobs" / "job-a"
            d.mkdir(parents=True)
            (d / "film_clips.ipynb").write_text(json.dumps(_nb(_job_cells("job-a", OK_BODY))))
            (d / "build-manifest.json").write_text(json.dumps({"kind": "film_clips", "notebook_sha256": "0" * 64,
                                                               "inputs_sha256": "1" * 64, "deadline_seconds": 100}))
            r = subprocess.run([sys.executable, str(SCRIPT), str(root), "t2", "job-a"], capture_output=True, text=True, cwd=td)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("differs from its build manifest", r.stderr)


if __name__ == "__main__":
    unittest.main()
