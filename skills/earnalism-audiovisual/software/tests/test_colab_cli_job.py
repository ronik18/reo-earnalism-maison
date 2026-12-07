"""scripts/colab_cli_job.py: one self-contained Python file per staged job for `colab exec -f`.

No network beyond 127.0.0.1 and no provider: the generated script runs in a subprocess against a loopback HTTP server that
stands in for the two signed R2 URLs, with a tiny music-kind notebook built from the real colab_jobs cells (re-run guard,
clock, verify, manifest) around a one-line generation cell."""
import ast
import contextlib
import hashlib
import importlib.util
import io
import json
import os
import runpy
import stat
import subprocess
import sys
import tempfile
import textwrap
import threading
import time
import unittest
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from eav import colab_jobs, modal_run

SOFTWARE = Path(__file__).resolve().parents[1]
SCRIPT = SOFTWARE / "scripts" / "colab_cli_job.py"
JOB, TITLE = "music-0123abcd", "demo-title"
SECRET = "X-Amz-Signature=sekret-signature-value"

TINY = textwrap.dedent('''\
    MODEL_INFO = {"repo": MODEL_REPO}
    EXPECTED = ["a.wav"]
    (OUT_DIR / "a.wav").write_bytes(b"RIFFdata")
    record_item("a", "a.wav", item_s=1)
''')


def load_script():
    spec = importlib.util.spec_from_file_location("colab_cli_job_under_test", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def make_job(root: Path, kind="music", job_id=JOB, body=TINY, deadline=300, fallback_deadline=None, hours=6,
             exchange=True, base_url="http://127.0.0.1:9", mutate_notebook=None, manifest_extra=None,
             model_repo="org/open-model"):
    """A built, staged job under root/jobs/<job_id>: notebook, inputs.zip, build-manifest.json, exchange.json."""
    jobdir = root / "jobs" / job_id
    jobdir.mkdir(parents=True)
    zip_bytes = colab_jobs._zip_bytes({"job.json": json.dumps({"job_id": job_id, "kind": kind}).encode()})
    zip_sha = sha(zip_bytes)
    (jobdir / "tiny_cell.py.txt").write_text(body, encoding="utf-8")
    fallback = {"min_vram_gib": 22, "deadline_seconds": fallback_deadline} if fallback_deadline else None
    nb_bytes = colab_jobs._notebook("music", job_id, TITLE, zip_sha, model_repo, "rev1", 1,
                                    jobdir / "tiny_cell.py.txt", deadline, fallback=fallback)
    (jobdir / "tiny_cell.py.txt").unlink()
    nb = json.loads(nb_bytes)
    # a CPU test box has no GPU and no Hub: drop the GPU and model-access cells, keep every other real cell
    nb["cells"] = [c for c in nb["cells"] if not any(m in "".join(c["source"]) for m in ("nvidia-smi", "HfApi"))]
    if mutate_notebook:
        mutate_notebook(nb)
    nb_bytes = (json.dumps(nb, indent=1, ensure_ascii=False) + "\n").encode("utf-8")
    (jobdir / f"{kind}.ipynb").write_bytes(nb_bytes)
    (jobdir / "inputs.zip").write_bytes(zip_bytes)
    build = {"schema": "earnalism.audiovisual-build.v1", "job_id": job_id, "kind": kind, "title": TITLE,
             "inputs_sha256": zip_sha, "notebook_sha256": sha(nb_bytes), "deadline_seconds": deadline,
             "min_vram_gib": 0, **(manifest_extra or {})}
    if fallback_deadline:
        build["gpu"] = {"preferred": "a100", "fallback": "l4", "l4_settings": fallback}
    (jobdir / "build-manifest.json").write_text(json.dumps(build, indent=2) + "\n", encoding="utf-8")
    if exchange:
        expires = datetime.now(timezone.utc) + timedelta(hours=hours)
        doc = {"schema": "earnalism.colab-exchange.v1", "job_id": job_id, "title": TITLE,
               "inputs": {"url": f"{base_url}/inputs.zip?{SECRET}", "sha256": zip_sha, "bytes": len(zip_bytes)},
               "outputs": {"url": f"{base_url}/outputs.tar?{SECRET}", "method": "PUT",
                           "headers": {"Content-Type": "application/x-tar"}},
               "expires_at": expires.isoformat()}
        (jobdir / "exchange.json").write_text(json.dumps(doc, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return jobdir


class Loopback:
    """127.0.0.1 stand-in for the signed R2 GET and PUT."""

    def __init__(self, zip_path: Path, put_status=200):
        self.puts, self.gets = [], []
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                outer.gets.append(self.path)
                data = zip_path.read_bytes()
                self.send_response(200)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def do_PUT(self):
                n = int(self.headers.get("Content-Length", "0"))
                outer.puts.append((self.path, self.headers.get("Content-Type"), self.rfile.read(n)))
                self.send_response(put_status)
                self.send_header("Content-Length", "0")
                self.end_headers()

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()


def run_cli(*argv):
    """main() in-process: (exit code, stdout, stderr)."""
    mod = load_script()
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = mod.main(list(argv))
        except SystemExit as e:
            code = e.code
    return code, out.getvalue(), err.getvalue()


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)
        self.root = self.d / "title"
        self.out = self.d / "out"

    def generate(self, *extra, job=JOB):
        return run_cli("--root", str(self.root), "--job", job, "--out", str(self.out), *extra)

    def refused(self, needle, *extra, job=JOB):
        code, out, err = self.generate(*extra, job=job)
        self.assertNotEqual(code, 0, out + err)
        self.assertIn(needle.lower(), (out + err).lower())
        self.assertFalse((self.out / f"{job}.colab.py").exists(), "a refusal writes nothing")
        self.assertNotIn(SECRET, out + err)


class GenerateTests(Base):
    def setUp(self):
        super().setUp()
        self.jobdir = make_job(self.root)
        self.target = self.out / f"{JOB}.colab.py"

    def test_writes_one_compilable_private_file(self):
        code, out, err = self.generate()
        self.assertEqual(code, 0, out + err)
        self.assertEqual([p.name for p in self.out.iterdir()], [f"{JOB}.colab.py"])
        compile(self.target.read_text(encoding="utf-8"), str(self.target), "exec")
        self.assertEqual(stat.S_IMODE(self.target.stat().st_mode), 0o600)

    def test_warns_about_signed_urls_and_never_prints_them(self):
        code, out, err = self.generate()
        self.assertEqual(code, 0)
        self.assertIn("signed", (out + err).lower())
        self.assertIn(str(self.target), out + err)
        for text in (out, err):
            self.assertNotIn(SECRET, text)
            self.assertNotIn("127.0.0.1", text)

    def test_shim_comes_before_the_first_cell_and_mount_is_never_called_unshimmed(self):
        self.generate()
        text = self.target.read_text(encoding="utf-8")
        self.assertLess(text.index("# --- colab shim"), text.index("CELLS = ["))
        tree = ast.parse(text)
        mounts = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and getattr(n.func, "attr", "") == "mount"
                  or isinstance(n, ast.FunctionDef) and n.name == "mount"]
        # the only `mount` in executable code is the shim's own no-op definition; the cells' mount calls are strings
        self.assertEqual([type(n).__name__ for n in mounts], ["FunctionDef"])

    def test_cells_are_the_notebooks_own_after_the_inert_run_false_cell(self):
        self.generate()
        ns = runpy.run_path(str(self.target), run_name="not_main")
        self.assertEqual(ns["CELLS"], modal_run.extract_cells(self.jobdir / "music.ipynb"))
        self.assertTrue(ns["CELLS"][0].lstrip().startswith("if RUN is not True"), "the config cell is first")
        self.assertNotIn("RUN = False", "".join(ns["CELLS"]))
        self.assertEqual(ns["JOB_ID"], JOB)
        self.assertEqual(json.loads(ns["EXCHANGE_JSON"]), json.loads((self.jobdir / "exchange.json").read_text()))

    def test_run_is_set_true_by_the_runner_not_by_editing_a_cell(self):
        self.generate()
        text = self.target.read_text(encoding="utf-8")
        self.assertIn('"RUN": True', text)

    def test_never_overwrites(self):
        self.out.mkdir()
        self.target.write_text("mine", encoding="utf-8")
        code, out, err = self.generate()
        self.assertEqual(code, 2)
        self.assertIn("never overwritten", err)
        self.assertEqual(self.target.read_text(), "mine")

    def test_out_inside_a_git_work_tree_is_refused(self):
        (self.d / ".git").mkdir()
        self.refused("git", )

    def test_dry_run_writes_nothing_and_says_what_it_would_do(self):
        code, out, err = self.generate("--dry-run")
        self.assertEqual(code, 0, out + err)
        self.assertFalse(self.out.exists())
        self.assertIn(str(self.target), out)
        self.assertIn(JOB, out)
        self.assertNotIn(SECRET, out + err)

    def test_dry_run_still_refuses_an_existing_output(self):
        self.out.mkdir()
        self.target.write_text("mine", encoding="utf-8")
        code, out, err = self.generate("--dry-run")
        self.assertNotEqual(code, 0)


class CheckTests(Base):
    def test_check_passes_and_writes_nothing(self):
        make_job(self.root)
        code, out, err = run_cli("--root", str(self.root), "--job", JOB, "--check")
        self.assertEqual(code, 0, out + err)
        self.assertFalse(self.out.exists())
        self.assertNotIn(SECRET, out + err)
        code, out, err = self.generate("--check")
        self.assertEqual(code, 0)
        self.assertFalse(self.out.exists(), "--check never writes the script or its folder")

    def test_check_refuses_like_generation(self):
        make_job(self.root, exchange=False)
        code, out, err = run_cli("--root", str(self.root), "--job", JOB, "--check")
        self.assertNotEqual(code, 0)
        self.assertIn("exchange-stage", out + err)


class RefusalTests(Base):
    def test_unstaged_job(self):
        make_job(self.root, exchange=False)
        self.refused("not staged")

    def test_unknown_job(self):
        self.root.mkdir()
        self.refused("no such job")

    def test_exchange_expiring_in_under_two_hours(self):
        make_job(self.root, hours=1.5)
        self.refused("expires")

    def test_exchange_expired(self):
        make_job(self.root, hours=-1)
        self.refused("expires")

    def test_exchange_that_would_expire_before_the_hard_stop(self):
        make_job(self.root, deadline=3 * 3600, hours=2.2)
        self.refused("hard stop")

    def test_exchange_of_another_job(self):
        jobdir = make_job(self.root)
        doc = json.loads((jobdir / "exchange.json").read_text())
        doc["job_id"] = "music-other"
        (jobdir / "exchange.json").write_text(json.dumps(doc))
        self.refused("different job")

    def test_exchange_inputs_sha_differs_from_the_build(self):
        jobdir = make_job(self.root)
        doc = json.loads((jobdir / "exchange.json").read_text())
        doc["inputs"]["sha256"] = "0" * 64
        (jobdir / "exchange.json").write_text(json.dumps(doc))
        self.refused("sha256")

    def test_unsupported_kinds(self):
        for kind in ("reel_clips", "sfx"):
            with self.subTest(kind=kind):
                root = self.d / kind
                make_job(root, kind=kind, job_id=f"{kind}-1")
                code, out, err = run_cli("--root", str(root), "--job", f"{kind}-1", "--out", str(self.d / "o" / kind))
                self.assertNotEqual(code, 0)
                self.assertIn(kind, out + err)
                self.assertIn("cannot", (out + err).lower())

    def test_notebook_sha_differs_from_the_build_manifest(self):
        jobdir = make_job(self.root)
        nb = jobdir / "music.ipynb"
        nb.write_text(nb.read_text(encoding="utf-8") + "\n", encoding="utf-8")
        self.refused("build manifest")

    def test_notebook_hard_stop_differs_from_the_build_manifest(self):
        def bump(nb):
            for c in nb["cells"]:
                src = "".join(c["source"])
                if "\nDEADLINE_SECONDS = 300" in src:
                    c["source"] = src.replace("\nDEADLINE_SECONDS = 300", "\nDEADLINE_SECONDS = 9000").splitlines(True)
        make_job(self.root, mutate_notebook=bump)   # the manifest's notebook sha is of the edited notebook: only the clock differs
        self.refused("hard stop")

    def test_notebook_fallback_hard_stop_differs_from_the_build_manifest(self):
        def bump(nb):
            for c in nb["cells"]:
                src = "".join(c["source"])
                if "FALLBACK_DEADLINE_SECONDS = 500" in src:
                    c["source"] = src.replace("FALLBACK_DEADLINE_SECONDS = 500",
                                              "FALLBACK_DEADLINE_SECONDS = 50").splitlines(True)
        make_job(self.root, fallback_deadline=500, mutate_notebook=bump)
        self.refused("hard stop")

    def test_notebook_that_is_not_an_eav_job_notebook(self):
        def strip(nb):
            nb["cells"] = [c for c in nb["cells"] if "".join(c["source"]).strip() != "RUN = False"]
        make_job(self.root, mutate_notebook=strip)
        self.refused("RUN = False")

    def test_gated_model_needs_a_token_the_headless_vm_cannot_carry(self):
        make_job(self.root, model_repo="ai4bharat/indic-parler-tts")
        self.refused("hf_token")

    def test_inputs_zip_that_differs_from_the_build(self):
        jobdir = make_job(self.root)
        (jobdir / "inputs.zip").write_bytes(b"changed")
        self.refused("inputs.zip")


class RunTests(Base):
    """Execute the generated file for real, in a subprocess, against the loopback exchange."""

    def run_job(self, put_status=200, body=TINY, deadline=300, extra_env=None):
        job_zip = None
        make_job_kwargs = dict(body=body, deadline=deadline)
        # the loopback server needs the zip, the exchange needs the server's port: build once to learn the zip path
        probe = make_job(self.d / "probe", **make_job_kwargs)
        srv = Loopback(probe / "inputs.zip", put_status=put_status)
        self.addCleanup(srv.close)
        make_job(self.root, base_url=srv.url, **make_job_kwargs)
        code, out, err = self.generate()
        self.assertEqual(code, 0, out + err)
        work = self.d / "work"
        env = {k: v for k, v in os.environ.items() if "proxy" not in k.lower()}
        env.update(EAV_COLAB_WORK=str(work), no_proxy="127.0.0.1", NO_PROXY="127.0.0.1", **(extra_env or {}))
        r = subprocess.run([sys.executable, "-I", str(self.out / f"{JOB}.colab.py")], capture_output=True, text=True,
                           env=env, timeout=120)
        return r, srv, work / JOB

    def test_a_staged_job_runs_to_the_upload_without_drive(self):
        r, srv, folder = self.run_job()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("outputs.tar upload: HTTP 200", r.stdout)
        self.assertEqual(len(srv.gets), 1)
        self.assertEqual(len(srv.puts), 1)
        path, ctype, body = srv.puts[0]
        self.assertTrue(path.startswith("/outputs.tar"))
        self.assertEqual(ctype, "application/x-tar")
        import tarfile
        with tarfile.open(fileobj=io.BytesIO(body)) as tar:
            self.assertEqual(sorted(tar.getnames()), ["a.wav", "manifest.json"])
            manifest = json.load(tar.extractfile("manifest.json"))
        self.assertEqual(manifest["status"], "COMPLETE")
        self.assertEqual(manifest["job_id"], JOB)
        self.assertEqual(stat.S_IMODE((folder / "exchange.json").stat().st_mode), 0o600)
        self.assertNotIn(SECRET, r.stdout + r.stderr)
        self.assertIn("colab stop", r.stdout)

    def test_a_put_that_is_not_http_200_fails_the_run(self):
        r, srv, _ = self.run_job(put_status=204)   # the notebook itself accepts any 2xx; this script wants exactly 200
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("HTTP 200", r.stdout + r.stderr)
        self.assertNotIn(SECRET, r.stdout + r.stderr)

    def test_a_rejected_put_fails_the_run(self):
        r, srv, _ = self.run_job(put_status=403)
        self.assertNotEqual(r.returncode, 0)
        self.assertNotIn(SECRET, r.stdout + r.stderr)

    def test_an_incomplete_manifest_fails_the_run_even_though_the_tar_went_up(self):
        r, srv, _ = self.run_job(body=TINY + "INCOMPLETE = True\n")
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(len(srv.puts), 1)
        self.assertIn("INCOMPLETE", r.stdout + r.stderr)

    def test_the_hard_stop_still_stops_the_job_and_uploads_nothing(self):
        stop = textwrap.dedent('''\
            import threading
            from google.colab import runtime
            threading.Timer(0.3, runtime.unassign).start()
            while True:
                pass
            raise RuntimeError("the hard stop did not stop the cells")
        ''')
        r, srv, _ = self.run_job(body=stop)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("hard stop", (r.stdout + r.stderr).lower())
        self.assertNotIn("did not stop", r.stdout + r.stderr)
        self.assertEqual(srv.puts, [])
        self.assertNotIn(SECRET, r.stdout + r.stderr)

    def test_a_hard_stop_that_a_blocking_call_ignores_ends_the_process(self):
        stop = textwrap.dedent('''\
            import threading, time
            from google.colab import runtime
            threading.Timer(0.3, runtime.unassign).start()
            time.sleep(120)   # a blocking call: interrupt_main() cannot wake it
        ''')
        started = time.monotonic()
        r, srv, _ = self.run_job(body=stop, extra_env={"EAV_COLAB_KILL_AFTER_S": "2"})
        self.assertLess(time.monotonic() - started, 60)
        self.assertEqual(r.returncode, 3, r.stdout + r.stderr)
        self.assertIn("hard stop", r.stderr.lower())
        self.assertEqual(srv.puts, [])

    def test_a_cell_error_never_prints_the_signed_urls(self):
        r, srv, _ = self.run_job(body='raise RuntimeError("boom " + EXCHANGE["outputs"]["url"])\n')
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("boom", r.stdout + r.stderr)
        self.assertNotIn(SECRET, r.stdout + r.stderr)


class CommandLineTests(Base):
    def test_exit_codes_and_usage(self):
        make_job(self.root, exchange=False)
        r = subprocess.run([sys.executable, str(SCRIPT), "--root", str(self.root), "--job", JOB, "--check"],
                           capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0)
        r = subprocess.run([sys.executable, str(SCRIPT)], capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("usage", r.stderr.lower())

    def test_generate_requires_out(self):
        make_job(self.root)
        code, out, err = run_cli("--root", str(self.root), "--job", JOB)
        self.assertNotEqual(code, 0)
        self.assertIn("--out", out + err)


if __name__ == "__main__":
    unittest.main()
