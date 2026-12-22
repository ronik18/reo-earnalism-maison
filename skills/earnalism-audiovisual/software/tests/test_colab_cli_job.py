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



SDK_FIXTURE = {"version": "9.8.7-fixture", "sha256": "5d" * 32}


def sdk_fixture():
    """A synthetic SDK identity (version string and file hash); the real one comes from the loaded SDK module."""
    return dict(SDK_FIXTURE)


def observed(function, identity=sdk_fixture):
    """A listing observer that also reports the SDK identity of the (synthetic) client it uses, as
    make_listing_observer does for a real client. identity None gives an observer with no identity."""
    def observer(**kw):
        return function(**kw)
    if identity is not None:
        observer.sdk_identity = identity
    return observer


class SectionSAllocationTests(unittest.TestCase):
    """Synthetic qualified observer contracts only: no actual Colab/SDK/provider called."""
    def setUp(self):
        from tests.test_thakurda_section_s_job import SectionSOneRunTests
        self.fixture = SectionSOneRunTests(); self.fixture.setUp(); self.addCleanup(self.fixture.doCleanups)
        self.rec, self.ledger = self.fixture.rec, self.fixture.ledger
        self.built = self.fixture.build("section-s-colab-client")
        self.mod = load_script(); self.now = datetime(2026,12,19,tzinfo=timezone.utc)
        self.calls, self.listings = [], []

    def sleep(self, seconds): self.now += timedelta(seconds=seconds)
    def clock(self): return self.now
    def snapshot(self, *, readable=True, count=0, at=None):
        return {"schema":"eav.colab-assignment-list/1","observed_at":(at or self.now).isoformat(),
                "readable":readable,"assignment_count":count}
    def observer(self, *, purpose):
        self.listings.append(purpose)
        return self.snapshot()
    def runner(self, argv, *, env_overrides):
        self.calls.append((argv,env_overrides)); self.sleep(2)
        return {"returned_assignment":False,"evidence_sha256":None}
    def allocate(self, **kw):
        return self.mod.allocate_section_s(self.rec,self.ledger,self.built["job_id"],"synthetic-dispatcher",
            runner=kw.pop("runner",self.runner),
            listing_observer=observed(kw.pop("listing_observer",self.observer),kw.pop("observed_identity",sdk_fixture)),
            sdk_identity=kw.pop("sdk_identity",None),
            clock=kw.pop("clock",self.clock),sleep=kw.pop("sleep",self.sleep),**kw)
    def events(self, result):
        return [e["detail"] for e in self.rec.data["events"] if e["stage"]=="job" and e["result"]==result]
    def no_output(self):
        self.assertFalse((self.rec.root/"jobs"/self.built["job_id"]/"section-s-allocation-outcome.json").exists())

    def test_default_builder_render_is_exact_pinned_original_bytes(self):
        info={"kind":"music","job_id":"music-default-byte-pin","expires_at":datetime(2030,1,1,tzinfo=timezone.utc),
              "notebook_sha256":"a"*64,"exchange_text":'{"synthetic":true}',"cells":["print('fixture')\n"]}
        self.assertEqual(sha(self.mod.render(info).encode()),"8dac7fbf7d1ae153357be577b0a77397e5b33b55e8e8bc96d6173c30f6bd299a")

    def test_six_requests_post30s_and_late_close60s_then_exact_legacy_outcome(self):
        before=self.ledger.path.read_bytes();result=self.allocate()
        self.assertEqual(len(self.calls),6)
        self.assertEqual(self.listings,["prestart"]+["postrequest"]*6+["close"])
        self.assertTrue(all(argv==["colab","new","-s",self.built["job_id"],"--gpu","A100","--high-mem"]
                            and env=={"COLAB_CLI_ASSIGN_RETRIES":"0"} for argv,env in self.calls))
        starts=self.events("section_s_colab_start");self.assertEqual(len(starts),1)
        self.assertEqual(starts[0]["client_sha256"],sha(SCRIPT.read_bytes()))
        attempts=self.events("section_s_allocation_attempt")
        self.assertEqual([r["attempt"] for r in attempts],list(range(1,7)))
        for r in attempts:
            self.assertEqual((datetime.fromisoformat(r["at"])-datetime.fromisoformat(r["started_at"])).total_seconds(),32)
            self.assertEqual((datetime.fromisoformat(r["request_ended_at"])-datetime.fromisoformat(r["started_at"])).total_seconds(),2)
            self.assertEqual((datetime.fromisoformat(r["at"])-datetime.fromisoformat(r["request_ended_at"])).total_seconds(),30)
            self.assertEqual(r["confirmation"],"POST_REQUEST_ASSIGNMENT_LIST_EMPTY")
            self.assertEqual(r["units_accruing_from"],r["started_at"])
        for a,b in zip(attempts,attempts[1:]):
            self.assertEqual((datetime.fromisoformat(b["started_at"])-datetime.fromisoformat(a["at"])).total_seconds(),210)
        closed=self.events("section_s_allocation_close");self.assertEqual(len(closed),1)
        self.assertIs(closed[0]["assignments_empty"],True)
        self.assertEqual((datetime.fromisoformat(closed[0]["at"])-datetime.fromisoformat(attempts[-1]["at"])).total_seconds(),60)
        self.assertEqual(closed[0]["start_id"],starts[0]["start_id"])
        body=json.loads((self.rec.root/result["outcome_file"]).read_text())
        self.assertEqual(set(body),{"schema","authority_sha256","job_id","input_zip_sha256","dispatcher","outcome",
                                   "gpu_allocated","model_loaded","generation_started","attempt_marker_possible","attempts",
                                   "start_id","client_sha256","sdk_version","sdk_sha256","precondition_observation",
                                   "closing_observation"})
        self.assertEqual(body["attempts"],[{k:r[k] for k in ("attempt","started_at","request_ended_at","at","evidence_sha256",*self.mod._ALLOCATION_FACTS)} for r in attempts])
        self.assertEqual(body["start_id"],starts[0]["start_id"])
        self.assertEqual(body["client_sha256"],starts[0]["client_sha256"])
        self.assertEqual(body["closing_observation"],{k:closed[0][k] for k in ("at","evidence_sha256")})
        from eav import colab_jobs as jobs
        # CHANGED for owner section AK (the engineering re-check's SRE-06): the client's six refusals alone are no
        # longer void evidence. They are conclusive only with the reader's records at start and close and that same
        # reader's positive control; until then the void is PENDING.
        ref={"path":result["outcome_file"],"sha256":result["sha256"]}
        with self.assertRaisesRegex(ValueError,"void is PENDING"):
            jobs._section_s_void_evidence(self.rec,jobs._section_s_prior_jobs(self.rec)[0],"synthetic-dispatcher",ref,self.ledger)
        from tests import test_thakurda_section_s_job as job_fixture
        from eav.record import Record
        job_fixture.ak_conclusive(Record.load(self.rec.root),body["job_id"])
        self.rec=Record.load(self.rec.root)
        self.assertEqual(jobs._section_s_void_evidence(self.rec,jobs._section_s_prior_jobs(self.rec)[0],
            "synthetic-dispatcher",ref,self.ledger)["dispatcher"],"synthetic-dispatcher")
        self.assertEqual(before,self.ledger.path.read_bytes())
        self.assertEqual(self.rec.data["section_s_run"]["runs"][0]["state"],"built")
        self.assertEqual(result["positive_control"],"NOT_YET_OBSERVED")

    def test_preliminary_nonempty_unreadable_or_malformed_refuse_before_start(self):
        for reading in [self.snapshot(count=1),self.snapshot(readable=False,count=None),self.snapshot(count=True),
                        {**self.snapshot(),"extra":"do not store"}]:
            with self.subTest(reading=reading),self.assertRaises(self.mod.Refused):
                self.allocate(listing_observer=lambda **kw:reading)
        self.assertEqual(self.calls,[]);self.assertEqual(self.events("section_s_colab_start"),[])
        self.assertEqual(self.events("section_s_dispatch"),[]);self.no_output()

    def test_post_request_any_runtime_even_foreign_is_unknown_never_released(self):
        def observer(*,purpose): return self.snapshot(count=0 if purpose=="prestart" else 2)
        result=self.allocate(listing_observer=observer)
        self.assertEqual(result["outcome"],"UNKNOWN");self.assertTrue(result["unattributed_runtime"])
        self.assertEqual(len(self.calls),1);self.no_output()
        event=self.events("section_s_allocation_attempt")[0]
        self.assertEqual(event["evidence_status"],"UNKNOWN")
        self.assertTrue(all(event[k] is False for k in self.mod._ALLOCATION_FACTS))

    def test_post_listing_unreadable_is_unknown_without_outcome(self):
        def observer(*,purpose):return self.snapshot() if purpose=="prestart" else self.snapshot(readable=False,count=None)
        result=self.allocate(listing_observer=observer)
        self.assertEqual(result["outcome"],"UNKNOWN");self.assertEqual(len(self.calls),1);self.no_output()

    def test_returned_identified_assignment_stops_gpu_without_exec_or_charge(self):
        before=self.ledger.path.read_bytes()
        result=self.allocate(runner=lambda *a,**kw:{"returned_assignment":True,"evidence_sha256":sha(b"synthetic-only")})
        self.assertEqual(result["outcome"],"GPU_ALLOCATED");self.assertEqual(self.listings,["prestart"])
        self.assertEqual(len(self.events("section_s_allocation_attempt")),1);self.no_output()
        self.assertEqual(before,self.ledger.path.read_bytes())
        self.assertNotEqual(result["positive_control"],"OBSERVED")  # fixture is not provider qualification

    def test_missing_either_qualified_capability_default_refuses_zero_calls(self):
        from unittest.mock import patch
        argv=["--root",str(self.rec.root),"--job",self.built["job_id"],"--allocate-only","--dispatcher","fixture"]
        with patch("subprocess.run",side_effect=AssertionError("no provider")):
            for kw in [{},{"allocation_runner":self.runner},{"allocation_listing_observer":self.observer}]:
                with self.subTest(kw=list(kw)):self.assertEqual(self.mod.main(argv,**kw),2)
        self.assertEqual(self.calls,[]);self.assertEqual(self.listings,[]);self.assertEqual(self.events("section_s_colab_start"),[])

    def test_malformed_request_reading_and_exception_are_unknown(self):
        valid={"returned_assignment":False,"evidence_sha256":None}
        self.assertEqual(self.mod._request_reading(valid),valid)
        for reading in [{"returned_assignment":0,"evidence_sha256":None},
                        {"returned_assignment":True,"evidence_sha256":None},
                        {**valid,"extra":"do not store"}]:
            with self.subTest(reading=reading):self.assertIsNone(self.mod._request_reading(reading))
        def broken(*args,**kw):raise RuntimeError("raw error must not be stored")
        result=self.allocate(runner=broken)
        self.assertEqual(result["outcome"],"UNKNOWN");self.assertNotIn("raw error",json.dumps(self.rec.data));self.no_output()

    def test_timed_out_request_is_unknown_even_with_an_empty_postlist(self):
        # SR5-04 (replaces the old "six timeouts with empty listings confirm NO_GPU"): a timeout the provider did not
        # cancel could still create an assignment, so it is UNKNOWN whatever a later listing shows. Relax only with
        # recorded live evidence that a timeout cancels the request on the provider's side.
        import subprocess
        for error in (TimeoutError("raw timeout must not be stored"),
                      subprocess.TimeoutExpired(["colab"],1)):
            other=SectionSAllocationTests();other.setUp();self.addCleanup(other.doCleanups)
            calls=[]
            def timedout(*args,**kwargs):
                calls.append(1)
                raise error
            with self.subTest(error=type(error).__name__):
                result=other.allocate(runner=timedout)
                self.assertEqual(len(calls),1)
                self.assertEqual(result["outcome"],"UNKNOWN")
                self.assertEqual(other.listings,["prestart"])   # no listing can turn a timeout into a confirmation
                self.assertEqual(other.events("section_s_allocation_close"),[])
                event=other.events("section_s_allocation_attempt")[0]
                self.assertEqual((event["outcome"],event["evidence_status"],event["evidence_sha256"]),("UNKNOWN","UNKNOWN",None))
                other.no_output()
                self.assertNotIn("raw timeout",json.dumps(other.rec.data))

    def test_eight_readings_are_kept_verbatim_beside_the_outcome_file(self):
        from eav import colab_jobs as jobs
        result=self.allocate()
        path=(self.rec.root/result["outcome_file"]).with_name("section-s-allocation-readings.json")
        self.assertEqual(path.name,jobs.SECTION_S_READINGS_NAME)
        kept=json.loads(path.read_text())
        self.assertEqual(set(kept),{"schema","job_id","start_id","precondition","attempts","closing"})
        self.assertEqual(kept["schema"],jobs.SECTION_S_READINGS_SCHEMA)
        self.assertEqual(len(kept["attempts"]),6)
        start=self.events("section_s_colab_start")[0]
        close=self.events("section_s_allocation_close")[0]
        self.assertEqual(kept["start_id"],start["start_id"])
        self.assertEqual(jobs.section_s_reading_hash(kept["precondition"]),start["precondition_evidence_sha256"])
        self.assertEqual(kept["precondition"]["observed_at"],start["precondition_at"])
        for reading,event in zip(kept["attempts"],self.events("section_s_allocation_attempt")):
            self.assertEqual(jobs.section_s_reading_hash(reading),event["evidence_sha256"])
            self.assertEqual(reading["observed_at"],event["at"])
        self.assertEqual(jobs.section_s_reading_hash(kept["closing"]),close["evidence_sha256"])
        self.assertEqual(kept["closing"]["observed_at"],close["at"])
        body=json.loads((self.rec.root/result["outcome_file"]).read_text())
        self.assertEqual((body["sdk_version"],body["sdk_sha256"]),(SDK_FIXTURE["version"],SDK_FIXTURE["sha256"]))
        self.assertEqual((start["sdk_version"],start["sdk_sha256"]),(SDK_FIXTURE["version"],SDK_FIXTURE["sha256"]))

    def test_an_existing_readings_file_refuses_before_any_start(self):
        rel=self.rec.root/"jobs"/self.built["job_id"]/"section-s-allocation-readings.json"
        rel.write_text("{}")
        with self.assertRaisesRegex(self.mod.Refused,"readings file already exists"):self.allocate()
        self.assertEqual(self.calls,[]);self.assertEqual(self.events("section_s_colab_start"),[])

    def test_an_undeterminable_sdk_identity_refuses_before_any_request_or_event(self):
        def boom():raise RuntimeError("no sdk")
        for name,provider in [("none",None),("raises",boom),("returns none",lambda:None),
                              ("empty version",lambda:{"version":"","sha256":"a"*64}),
                              ("blank version",lambda:{"version":"  ","sha256":"a"*64}),
                              ("uppercase hash",lambda:{"version":"1","sha256":"A"*64}),
                              ("short hash",lambda:{"version":"1","sha256":"a"*63}),
                              ("extra key",lambda:{"version":"1","sha256":"a"*64,"x":1}),
                              ("version not a string",lambda:{"version":1,"sha256":"a"*64})]:
            with self.subTest(case=name),self.assertRaisesRegex(self.mod.Refused,"SDK version and file hash"):
                self.allocate(observed_identity=provider)
        self.assertEqual(self.calls,[]);self.assertEqual(self.listings,[])
        self.assertEqual(self.events("section_s_colab_start"),[]);self.assertEqual(self.events("section_s_dispatch"),[])
        self.no_output()

    def test_an_injected_identity_that_differs_from_the_observed_clients_is_refused_and_an_equal_one_passes(self):
        fake={"version":"fake","sha256":"0"*64}
        with self.assertRaisesRegex(self.mod.Refused,"injected SDK identity differs"):
            self.allocate(sdk_identity=lambda:dict(fake))
        with self.assertRaisesRegex(self.mod.Refused,"injected SDK identity differs"):
            self.allocate(sdk_identity="not callable")
        self.assertEqual(self.calls,[]);self.assertEqual(self.listings,[]);self.assertEqual(self.events("section_s_colab_start"),[])
        self.assertEqual(self.allocate(sdk_identity=sdk_fixture)["outcome"],"NO_GPU_CONFIRMED")
        start=self.events("section_s_colab_start")[0]
        self.assertEqual((start["sdk_version"],start["sdk_sha256"]),(SDK_FIXTURE["version"],SDK_FIXTURE["sha256"]))

    def test_an_identity_that_changes_after_the_start_refuses_before_the_next_request(self):
        state={"n":0}
        def drifting():
            state["n"]+=1
            return sdk_fixture() if state["n"]<=1 else {"version":"other","sha256":"1"*64}
        with self.assertRaisesRegex(self.mod.Refused,"SDK identity changed"):
            self.allocate(observed_identity=drifting)
        self.assertEqual(self.calls,[])

    def test_an_identity_that_changes_after_the_sixth_request_writes_no_close_and_no_outcome(self):
        def identity():
            return sdk_fixture() if len(self.calls) < 6 else {"version":"other","sha256":"1"*64}
        with self.assertRaisesRegex(self.mod.Refused,"SDK identity changed"):
            self.allocate(observed_identity=identity)
        self.assertEqual(len(self.calls),6)
        self.assertEqual(self.events("section_s_allocation_close"),[])
        self.no_output()

    def test_main_without_an_sdk_identity_refuses_with_zero_calls(self):
        argv=["--root",str(self.rec.root),"--job",self.built["job_id"],"--allocate-only","--dispatcher","fixture"]
        self.assertEqual(self.mod.main(argv,allocation_runner=self.runner,allocation_listing_observer=self.observer,
                                       allocation_ledger=self.ledger),2)
        self.assertEqual(self.calls,[]);self.assertEqual(self.listings,[]);self.assertEqual(self.events("section_s_colab_start"),[])

    def test_short_post_wait_and_backwards_request_clock_do_not_qualify(self):
        result=self.allocate(sleep=lambda seconds:self.sleep(29 if seconds==30 else seconds))
        self.assertEqual(result["outcome"],"UNKNOWN");self.assertEqual(len(self.calls),1);self.no_output()
        row=self.events("section_s_allocation_attempt")[0]
        self.assertEqual((datetime.fromisoformat(row["at"])-datetime.fromisoformat(row["started_at"])).total_seconds(),31)
        self.assertEqual((datetime.fromisoformat(row["at"])-datetime.fromisoformat(row["request_ended_at"])).total_seconds(),29)

    def test_actual_backwards_request_clock_refuses_without_outcome(self):
        def runner(*args,**kw):
            self.sleep(-1)
            return {"returned_assignment":False,"evidence_sha256":None}
        with self.assertRaisesRegex(self.mod.Refused,"completion precedes"):
            self.allocate(runner=runner)
        self.assertEqual(len(self.events("section_s_colab_start")),1)
        self.assertEqual(self.events("section_s_allocation_attempt"),[])
        self.no_output()

    def test_listing_projection_hash_and_malformed_shapes(self):
        valid=self.snapshot()
        expected=sha(json.dumps(valid,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode())
        checked=self.mod._listing_reading(valid,not_before=self.now,now=self.now)
        self.assertIs(checked["empty"],True)
        self.assertEqual(checked["evidence_sha256"],expected)
        for updates in [{"readable":0},{"assignment_count":True},{"assignment_count":-1},
                        {"assignment_count":None},{"readable":False,"assignment_count":0},
                        {"extra":"unwanted metadata"},{"observed_at":"2026-12-19T00:00:00"}]:
            with self.subTest(updates=updates):
                self.assertIsNone(self.mod._listing_reading({**valid,**updates},not_before=self.now,now=self.now))

    def test_short_interattempt_wait_refuses_before_next_request(self):
        with self.assertRaisesRegex(self.mod.Refused,"less than210"):
            self.allocate(sleep=lambda seconds:self.sleep(209 if seconds==210 else seconds))
        self.assertEqual(len(self.calls),1);self.no_output()

    def test_late_nonempty_or_unreadable_close_after_six_never_writes_outcome(self):
        for unreadable in [False,True]:
            other=SectionSAllocationTests();other.setUp();self.addCleanup(other.doCleanups)
            def observer(*,purpose):
                if purpose!="close":return other.snapshot()
                return other.snapshot(readable=not unreadable,count=None if unreadable else 1)
            with self.subTest(unreadable=unreadable):
                result=other.allocate(listing_observer=observer)
                self.assertEqual(result["outcome"],"UNKNOWN");self.assertEqual(len(other.calls),6);other.no_output()
                self.assertIs(other.events("section_s_allocation_close")[0]["assignments_empty"],False)

    def test_closing_before60s_is_not_accepted(self):
        result=self.allocate(sleep=lambda seconds:self.sleep(59 if seconds==60 else seconds))
        self.assertEqual(result["outcome"],"UNKNOWN");self.no_output()
        self.assertIs(self.events("section_s_allocation_close")[0]["assignments_empty"],False)

    def test_second_start_with_stale_record_refuses(self):
        from eav.record import Record
        stale=Record.load(self.rec.root)
        self.allocate(runner=lambda *a,**k:None)
        with self.assertRaisesRegex(self.mod.Refused,"already started"):
            self.mod.allocate_section_s(stale,self.ledger,self.built["job_id"],"fixture",runner=self.runner,listing_observer=observed(self.observer))
        self.assertEqual(len(self.events("section_s_colab_start")),1)

    def test_reservation_settled_during_wait_blocks_second_request(self):
        def wait(seconds):
            self.sleep(seconds)
            if seconds==210:self.ledger.settle(self.built["job_id"],0)
        with self.assertRaises((ValueError,self.mod.Refused)):self.allocate(sleep=wait)
        self.assertEqual(len(self.calls),1);self.no_output()

    def test_missing_open_reservation_refuses_before_listing_or_start(self):
        self.ledger.settle(self.built["job_id"],0)
        with self.assertRaises((ValueError,self.mod.Refused)):self.allocate()
        self.assertEqual(self.listings,[]);self.assertEqual(self.calls,[]);self.assertEqual(self.events("section_s_colab_start"),[])

    def test_two_stale_concurrent_starts_have_one_winner(self):
        from eav.record import Record
        from concurrent.futures import ThreadPoolExecutor
        stale=Record.load(self.rec.root);ready,release=threading.Event(),threading.Event()
        def runner(*a,**kw):ready.set();self.assertTrue(release.wait(3));return None
        with ThreadPoolExecutor(max_workers=1) as pool:
            first=pool.submit(self.allocate,runner=runner);self.assertTrue(ready.wait(3))
            try:
                with self.assertRaisesRegex(self.mod.Refused,"already started"):
                    self.mod.allocate_section_s(stale,self.ledger,self.built["job_id"],"fixture",runner=self.runner,listing_observer=observed(self.observer))
            finally:release.set()
            self.assertEqual(first.result(timeout=3)["outcome"],"UNKNOWN")
        self.assertEqual(len(self.events("section_s_colab_start")),1)



class ExistingClientObserverTests(unittest.TestCase):
    """Dependency-free fake SDK controls; no authentication or HTTP/provider calls."""
    class TypedReply:
        model_fields = {"assignments": None}   # typed, as the pinned client's models are: it says which fields it was given
        def __init__(self): self.assignments, self.model_fields_set = [], {"assignments"}

    def client(self, reply):
        expected = self.TypedReply
        class FakeClient:
            settings_store = None
            def __init__(self):
                self.calls = 0
                self._issue_request = lambda **kwargs: reply
            def list_assignments(self):
                self.calls += 1
                value = self._issue_request(schema=expected)
                return value.assignments if value else []
        return FakeClient()

    def assert_unreadable(self, result):
        self.assertEqual(set(result), {"schema", "observed_at", "readable", "assignment_count"})
        self.assertFalse(result["readable"])
        self.assertIsNone(result["assignment_count"])
        self.assertIsNotNone(datetime.fromisoformat(result["observed_at"]).utcoffset())

    def test_none_normalized_to_empty_and_missing_attribute_are_unreadable(self):
        mod = load_script(); client = self.client(None)
        self.assertEqual(client.list_assignments(), [])
        original = client._issue_request
        self.assert_unreadable(mod.observe_existing_client(client, purpose="fixture"))
        self.assertIs(client._issue_request, original)
        class MissingPrivate: settings_store = None
        self.assert_unreadable(mod.observe_existing_client(MissingPrivate(), purpose="fixture"))

    def test_typed_empty_is_readable_and_method_logging_streams_restore(self):
        import logging
        mod = load_script(); client = self.client(self.TypedReply())
        original, disabled, stdout, stderr = client._issue_request, logging.root.manager.disable, sys.stdout, sys.stderr
        result = mod.observe_existing_client(client, purpose="fixture")
        self.assertTrue(result["readable"])
        self.assertEqual(result["assignment_count"], 0)
        self.assertEqual(set(result), {"schema", "observed_at", "readable", "assignment_count"})
        self.assertIs(client._issue_request, original)
        self.assertEqual(logging.root.manager.disable, disabled)
        self.assertIs(sys.stdout, stdout); self.assertIs(sys.stderr, stderr)

    def test_untyped_or_raising_reply_unreadable_and_raw_diagnostics_discarded(self):
        import logging
        mod = load_script(); client = self.client({})
        self.assert_unreadable(mod.observe_existing_client(client, purpose="fixture"))
        def broken(**kwargs):
            print("raw fixture diagnostic")
            print("raw fixture diagnostic", file=sys.stderr)
            logging.critical("raw fixture diagnostic")
            raise RuntimeError("raw fixture diagnostic")
        client._issue_request = broken
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            result = mod.observe_existing_client(client, purpose="fixture")
        self.assert_unreadable(result)
        self.assertEqual(out.getvalue(), ""); self.assertEqual(err.getvalue(), "")
        self.assertIs(client._issue_request, broken)

    def make_dist(self, root, name, version, files):
        """A synthetic installed distribution: its files and a dist-info with a RECORD listing them (and extras)."""
        info = Path(root) / f"{name}-{version}.dist-info"; info.mkdir()
        (info / "METADATA").write_text(f"Metadata-Version: 2.1\nName: {name}\nVersion: {version}\n")
        listed = []
        for rel, text in files.items():
            path = Path(root) / rel; path.parent.mkdir(parents=True, exist_ok=True); path.write_text(text); listed.append(rel)
        (info / "RECORD").write_text("".join(f"{r},,\n" for r in listed) + f"{info.name}/METADATA,,\n{info.name}/RECORD,,\n")
        return info

    def identity(self, root, rel, name="eav_fake_sdk_pkg", extra_path=()):
        import importlib, types
        from unittest.mock import patch
        mod = load_script()
        module = types.ModuleType(name); module.__file__ = str(Path(root) / rel)
        cls = type("FakeClient", (), {"__module__": name})
        importlib.invalidate_caches()
        with patch.dict(sys.modules, {name: module}), patch.object(sys, "path", [str(root), *extra_path, *sys.path]):
            return mod.sdk_identity_of(cls())

    def test_sdk_identity_is_the_owning_distributions_version_and_whole_file_list_digest(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.make_dist(tmp, "fakesdk", "3.1.4", {"fakepkg/client.py": "class C: pass\n", "fakepkg/base.py": "class B: pass\n"})
            first = self.identity(tmp, "fakepkg/client.py")
            self.assertEqual(first["version"], "3.1.4"); self.assertRegex(first["sha256"], r"^[0-9a-f]{64}$")
            self.assertEqual(self.identity(tmp, "fakepkg/client.py"), first)
            (Path(tmp) / "fakepkg/base.py").write_text("class B: changed = 1\n")   # a base-class module of the same distribution
            self.assertNotEqual(self.identity(tmp, "fakepkg/client.py")["sha256"], first["sha256"])
            (Path(tmp) / "fakepkg/base.py").write_text("class B: pass\n")
            self.assertEqual(self.identity(tmp, "fakepkg/client.py"), first)
            (Path(tmp) / "fakepkg/base.py").unlink()   # a listed .py file that cannot be read
            self.assertIsNone(self.identity(tmp, "fakepkg/client.py"))

    def test_a_namespace_package_gives_the_owning_distributions_version_never_anothers(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.make_dist(tmp, "aaa-other", "9.9", {"nspkg/other.py": "x = 1\n"})
            self.make_dist(tmp, "zzz-client", "1.2", {"nspkg/client.py": "y = 1\n"})
            self.assertEqual(self.identity(tmp, "nspkg/client.py", name="nspkg")["version"], "1.2")
            self.assertEqual(self.identity(tmp, "nspkg/other.py", name="nspkg")["version"], "9.9")

    def test_zero_or_two_owning_distributions_give_no_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.make_dist(tmp, "fakesdk", "3.1.4", {"fakepkg/client.py": "z = 1\n"})
            (Path(tmp) / "unowned.py").write_text("q = 1\n")
            self.assertIsNone(self.identity(tmp, "unowned.py"))                # zero owners
            self.make_dist(tmp, "fakesdk2", "3.1.5", {"fakepkg/client.py": "z = 1\n"})
            self.assertIsNone(self.identity(tmp, "fakepkg/client.py"))         # two owners
        import types
        self.assertIsNone(load_script().sdk_identity_of(object()))             # builtins have no file

    def test_make_listing_observer_reports_the_identity_of_its_own_client(self):
        mod = load_script(); client = self.client(self.TypedReply())
        observer = mod.make_listing_observer(client)
        self.assertEqual(observer.sdk_identity(), mod.sdk_identity_of(client))
        self.assertTrue(observer(purpose="prestart")["readable"])

    def test_the_empty_body_case_is_marked_for_live_qualification(self):
        self.assertIn("empty-body", load_script().LIVE_QUALIFICATION_MUST_SHOW)

    @staticmethod
    def route_client(route, body):
        """A synthetic SDK client for one route. The reply models behave as the pinned SDK's pydantic models do: the public
        one defaults `runtimes` to None and ignores unknown keys; the tunnel one requires a list `assignments`."""
        field = {"public": "runtimes", "tunnel": "assignments"}[route]
        class Reply:
            model_fields = {field: None}
            def __init__(self, data):
                if route == "tunnel" and not isinstance(data.get(field), list):
                    raise ValueError("validation error")
                if data.get(field) is not None and not isinstance(data[field], list):
                    raise ValueError("validation error")
                self.model_fields_set = {k for k in data if k == field}
                setattr(self, field, data.get(field))
        class Client:
            settings_store = None
            def __init__(self):
                self._issue_request = lambda **kwargs: None if body is None else kwargs["schema"](body)
            def list_assignments(self):
                value = self._issue_request(schema=Reply)
                return list(getattr(value, field) or []) if value else []
        return Client()

    def test_only_an_explicit_route_list_is_readable_on_both_routes(self):
        mod = load_script()
        for route, field, other in (("public", "runtimes", "assignments"), ("tunnel", "assignments", "runtimes")):
            for name, body, count in (("explicit empty", {field: []}, 0), ("one entry", {field: ["synthetic"]}, 1),
                                      ("explicit empty with extras", {field: [], "extra": 1}, 0),
                                      ("empty body", None, None), ("empty object", {}, None), ("null list", {field: None}, None),
                                      ("unrelated object", {"message": "synthetic"}, None), ("wrong route", {other: []}, None),
                                      ("wrong type", {field: "none"}, None)):
                with self.subTest(route=route, shape=name):
                    result = mod.observe_existing_client(self.route_client(route, body), purpose="fixture")
                    self.assertEqual((result["readable"], result["assignment_count"]), (count is not None, count))

    def test_a_reply_filled_by_defaults_an_unrelated_type_or_a_dropped_entry_is_unreadable(self):
        mod = load_script()
        class Defaulted:   # a typed empty object the schema built by default
            model_fields = {"runtimes": None}
            def __init__(self): self.runtimes, self.model_fields_set = [], set()
        class Plain:
            def __init__(self): pass
        class Listed:
            model_fields = {"assignments": None}
            def __init__(self): self.assignments, self.model_fields_set = ["synthetic"], {"assignments"}
        for name, schema, reply in (("default list", Defaulted, Defaulted()), ("no list field", Plain, Plain()),
                                    ("another type", Listed, Plain()), ("sdk dropped the entry", Listed, Listed())):
            with self.subTest(shape=name):
                client = self.client(None)
                client._issue_request = lambda **kwargs: reply
                client.list_assignments = lambda schema=schema, client=client: (client._issue_request(schema=schema), [])[1]
                self.assert_unreadable(mod.observe_existing_client(client, purpose="fixture"))

    def test_a_listing_request_that_raised_and_was_swallowed_is_unreadable(self):
        mod = load_script(); client = self.client(None)
        good, calls = self.TypedReply(), []
        def issue(**kwargs):
            calls.append(1)
            if len(calls) == 1:
                raise RuntimeError("route A failed")
            return good
        client._issue_request = issue
        def list_assignments():
            try:
                client._issue_request(schema=self.TypedReply)
            except RuntimeError:
                pass
            return client._issue_request(schema=self.TypedReply).assignments
        client.list_assignments = list_assignments
        self.assert_unreadable(mod.observe_existing_client(client, purpose="fixture"))
        self.assertEqual(len(calls), 2)

    def test_an_untyped_schema_whose_list_defaults_to_empty_is_unreadable(self):
        import dataclasses
        mod = load_script()
        @dataclasses.dataclass
        class Data:
            assignments: list = dataclasses.field(default_factory=list)
        class Plain:
            def __init__(self, assignments=None): self.assignments = assignments or []
        for schema in (Data, Plain):
            with self.subTest(schema=schema.__name__):
                client = self.client(None)
                reply = schema()   # built from an empty object: the list is a default, not the reply's own data
                client._issue_request = lambda **kwargs: reply
                client.list_assignments = lambda client=client, schema=schema: client._issue_request(schema=schema).assignments
                self.assert_unreadable(mod.observe_existing_client(client, purpose="fixture"))

    def test_settings_store_present_refuses_without_sdk_request_or_mutation(self):
        mod = load_script(); client = self.client(self.TypedReply())
        store = object(); client.settings_store = store
        original = client._issue_request
        self.assert_unreadable(mod.observe_existing_client(client, purpose="fixture"))
        self.assertEqual(client.calls, 0)
        self.assertIs(client.settings_store, store)
        self.assertIs(client._issue_request, original)


if __name__ == "__main__":
    unittest.main()
