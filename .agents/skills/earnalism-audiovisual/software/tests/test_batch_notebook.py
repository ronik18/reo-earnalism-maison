"""scripts/batch_notebook.py: the generated driver runs several fake job notebooks in one process with a per-job hard stop."""
import hashlib, json, os, stat, subprocess, sys, tempfile, threading, time, types, unittest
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
# job-a also runs a heartbeat the way a real job's helper block does: a daemon thread that reads its globals each turn
HEARTBEAT_BODY = OK_BODY + """import threading
HEARTBEAT_S = 0.05
HEARTBEAT_STOP = threading.Event()
def _heartbeat():
    while not HEARTBEAT_STOP.wait(HEARTBEAT_S):
        pass
threading.Thread(target=_heartbeat, daemon=True, name='eav-test-heartbeat').start()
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
            specs = [("job-a", HEARTBEAT_BODY), ("job-b", STOP_BODY), ("job-c", FAIL_BODY), ("job-d", FAIL_BODY), ("job-e", OK_BODY)]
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
            thread_errors = []
            old_hook = threading.excepthook
            threading.excepthook = lambda a: thread_errors.append("%s: %s" % (a.exc_type.__name__, a.exc_value))
            try:
                g = {"RUN": True}
                for i, src in enumerate(cells[1:]):
                    src = src.replace("/content/drive/MyDrive/earnalism-audiovisual/tt", str(drive))
                    src = src.replace('drive.mount("/content/drive")', "drive.mount('/x')")
                    exec(compile(src, f"<batch {i}>", "exec"), g)
                time.sleep(0.3)   # several heartbeat turns: a thread left behind would have raised by now
            finally:
                threading.excepthook = old_hook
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
            # a job's heartbeat ends with the job: no thread is left to wake into the cleared namespace
            self.assertEqual(thread_errors, [])
            self.assertFalse([t for t in threading.enumerate() if t.name == "eav-test-heartbeat"])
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


    def test_nested_root_uses_the_jobs_title_and_asks_for_an_80gb_gpu(self):
        """A chapter root nested under a series folder (production/audiovisual/<series>/<chapter>): the Drive folder is the
        build manifest's title slug, the GitHub links name the nested path, and an 80 GB job asks for the H100, or the 96 GB G4 when the H100 is greyed out."""
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            root = td / "production" / "audiovisual" / "series" / "ch01"
            (td / "production/audiovisual/codex-prompts").mkdir(parents=True)
            d = root / "jobs" / "job-s"
            d.mkdir(parents=True)
            nb = d / "sheets.ipynb"
            nb.write_text(json.dumps(_nb(_job_cells("job-s", OK_BODY))))
            (d / "inputs.zip").write_bytes(b"zip")
            (d / "build-manifest.json").write_text(json.dumps({
                "kind": "sheets", "notebook_sha256": hashlib.sha256(nb.read_bytes()).hexdigest(),
                "inputs_sha256": hashlib.sha256(b"zip").hexdigest(), "deadline_seconds": 100, "min_vram_gib": 70,
                "diffusers": "diffusers==0.37.0", "title": "series-ch01"}))
            r = subprocess.run([sys.executable, str(SCRIPT), str(root), "t3", "job-s"], capture_output=True, text=True, cwd=td)
            self.assertEqual(r.returncode, 0, r.stderr)
            batch = json.loads((root / "batches/t3/batch.json").read_text())
            self.assertEqual(batch["title"], "series-ch01")
            nbk = (root / "batches/t3/colab_batch.ipynb").read_text()
            self.assertIn("earnalism-audiovisual/series-ch01", nbk)
            self.assertIn("H100", nbk)
            prompt = next((td / "production/audiovisual/codex-prompts").glob("owner-colab-batch-*-t3-1.md")).read_text()
            self.assertIn("production/audiovisual/series/ch01/jobs/job-s/", prompt)
            self.assertIn("earnalism-audiovisual/series-ch01/job-s/", prompt)
            self.assertIn("**H100 GPU**", prompt)
            self.assertIn("**G4 GPU**", prompt)
            self.assertIn("G4 GPU", nbk)
            self.assertIn("resumes from its Drive progress", prompt)
            self.assertNotIn("**A100 GPU**", prompt)

    def test_one_batch_runs_jobs_of_several_titles_from_their_own_drive_folders(self):
        """ROOT::JOB adds another title's job: its JOBS entry carries that job's own drive_dir (from its build manifest),
        the driver checks that folder, and an --exchange batch asks for exchange.json, not an inputs.zip download."""
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            (td / "production/audiovisual/codex-prompts").mkdir(parents=True)
            roots = {"aa": td / "production/audiovisual/aa", "bb": td / "production/audiovisual/series/bb"}
            for t, r in roots.items():
                d = r / "jobs" / f"job-{t}"
                d.mkdir(parents=True)
                nb = d / "sheets.ipynb"
                nb.write_text(json.dumps(_nb(_job_cells(f"job-{t}", OK_BODY))))
                (d / "build-manifest.json").write_text(json.dumps({
                    "kind": "sheets", "notebook_sha256": hashlib.sha256(nb.read_bytes()).hexdigest(),
                    "inputs_sha256": "1" * 64, "deadline_seconds": 100, "min_vram_gib": 70, "diffusers": "diffusers==0.37.0",
                    "title": f"title-{t}", "drive_dir": f"/content/drive/MyDrive/earnalism-audiovisual/title-{t}/job-{t}"}))
            r = subprocess.run([sys.executable, str(SCRIPT), str(roots["aa"]), "m1", "job-aa", f"{roots['bb']}::job-bb", "--exchange"],
                               capture_output=True, text=True, cwd=td)
            self.assertEqual(r.returncode, 0, r.stderr)
            batch = json.loads((roots["aa"] / "batches/m1/batch.json").read_text())
            self.assertEqual(batch["title"], "title-aa")
            self.assertEqual([j["drive_dir"] for j in batch["jobs"]],
                             ["/content/drive/MyDrive/earnalism-audiovisual/title-aa/job-aa",
                              "/content/drive/MyDrive/earnalism-audiovisual/title-bb/job-bb"])
            nbk = (roots["aa"] / "batches/m1/colab_batch.ipynb").read_text()
            self.assertIn("earnalism-audiovisual/title-aa/batch-", nbk)
            self.assertIn('pathlib.Path(job[\\"drive_dir\\"])', nbk)
            prompt = next((td / "production/audiovisual/codex-prompts").glob("owner-colab-batch-*-m1-1.md")).read_text()
            self.assertIn("earnalism-audiovisual/title-bb/job-bb/`: `exchange.json`", prompt)
            self.assertIn("production/audiovisual/series/bb/jobs/job-bb/", prompt)
            self.assertNotIn("inputs.zip` (", prompt)
            # the same job twice is refused
            r = subprocess.run([sys.executable, str(SCRIPT), str(roots["aa"]), "m2", "job-aa", f"{roots['aa']}::job-aa"],
                               capture_output=True, text=True, cwd=td)
            self.assertNotEqual(r.returncode, 0)


if __name__ == "__main__":
    unittest.main()
