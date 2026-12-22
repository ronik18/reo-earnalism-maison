"""scripts/colab_section_s_allocate.py: the section S allocation driver, built to owner section AK, offline only.

No provider, no vendor package, no sign-in: the vendor's client is a synthetic class in a synthetic installed
distribution, `colab` is a recorded fake process, the vendor's session file is a temporary file, and the clock and
the sleeps are injected. The reviewed allocation client (scripts/colab_cli_job.py) is the real file, loaded
unchanged. The watchdog is the real source the driver would write to a runtime, run here as a real separate process
against a local HTTP server on the loopback interface.

AKFailurePathTests holds the fourteen offline failure-path tests of the engineering re-check, one method each."""
import ast
import base64
import contextlib
import hashlib
import importlib
import importlib.util
import io
import json
import http.server
import os
import re
import signal
import stat
import subprocess
import sys
import tarfile
import tempfile
import textwrap
import threading
import time
import types
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from eav import colab_jobs as jobs
from eav.record import Record
from tests import test_thakurda_section_s_job as job_fixture   # the module, so its test classes are not collected here twice

SOFTWARE = Path(__file__).resolve().parent.parent
DRIVER = SOFTWARE / "scripts" / "colab_section_s_allocate.py"
CLIENT = SOFTWARE / "scripts" / "colab_cli_job.py"
REVIEWED_CLIENT_SHA256 = "ba1938f90c8a4a2f3b0764115ab1cfdf82ae131b0de417fe4f1acd4137333cb5"

READY = "[colab] Creating session 'section-s-first'...\n[colab] Session READY.\n"
ENDPOINT = "gpu-a100-s-fixture-endpoint-0001"     # what the vendor's local entry and the listing hold for this job
OTHER = "gpu-t4-s-somebody-elses-endpoint-9"      # another runtime in the same account
NO_CAPACITY = "[colab] Backend returned HTTP 503 while allocating A100. Try again later.\n"
# what a real answer could carry and no record or printed line of the driver may repeat
LEAK = "ACCOUNT-ID-0000-fixture /Users/fixture-person/secret-folder balance 12.34 units https://fixture.invalid/tun/abc"

FAKE_SDK = '''
class Item:
    def __init__(self, endpoint):
        self.endpoint = endpoint


class Reply:
    model_fields = {"assignments": None}

    def __init__(self, items):
        self.assignments = [Item(endpoint) for endpoint in items]
        self.model_fields_set = {"assignments"}


class Client:
    def __init__(self, items=(), settings_store=None, fail=False):
        self.settings_store = settings_store
        self.items = list(items)
        self.fail = fail
        self.requests = 0
        self.script = []      # per listing request, in order: "empty-200", "fail", or None for the live list
        self.on_request = None

    def _issue_request(self, **kwargs):
        self.requests += 1
        if self.on_request is not None:
            self.on_request(self)
        step = self.script.pop(0) if self.script else None
        if self.fail or step == "fail":
            raise RuntimeError("''' + LEAK + '''")
        if step == "empty-200":
            return None       # an HTTP 200 with an empty body, as the vendor package hands it on
        return Reply(list(self.items))

    def list_assignments(self):
        reply = self._issue_request(schema=Reply)
        return [] if reply is None else reply.assignments   # ... and turns into an empty list
'''


def load_driver():
    spec = importlib.util.spec_from_file_location("colab_section_s_allocate_under_test", DRIVER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class Done:
    def __init__(self, returncode, stdout="", stderr=""):
        self.returncode, self.stdout, self.stderr = returncode, stdout, stderr


class DriverCase(unittest.TestCase):
    """One built section S Colab job, a synthetic installed SDK, and a recorded fake `colab`."""

    def setUp(self):
        self.drv = load_driver()
        self.case = job_fixture.SectionSOneRunTests()
        self.case.setUp()
        self.addCleanup(self.case.doCleanups)
        self.rec, self.ledger, self.root = self.case.rec, self.case.ledger, self.case.rec.root
        self.built = self.case.build("section-s-first")
        self.job = self.built["job_id"]
        # a synthetic installed distribution that owns the fake client's module (the client's identity rule needs one)
        sdk = tempfile.TemporaryDirectory()
        self.addCleanup(sdk.cleanup)
        pkg = Path(sdk.name) / "eav_fake_colab_sdk"
        pkg.mkdir()
        (pkg / "__init__.py").write_text("")
        (pkg / "client.py").write_text(FAKE_SDK)
        info = Path(sdk.name) / "eav_fake_colab_sdk-0.0.1.dist-info"
        info.mkdir()
        (info / "METADATA").write_text("Metadata-Version: 2.1\nName: eav-fake-colab-sdk\nVersion: 0.0.1\n")
        (info / "RECORD").write_text("eav_fake_colab_sdk/__init__.py,,\neav_fake_colab_sdk/client.py,,\n"
                                     f"{info.name}/METADATA,,\n{info.name}/RECORD,,\n")
        sys.path.insert(0, sdk.name)
        self.addCleanup(lambda: sys.path.remove(sdk.name))
        self.addCleanup(lambda: [sys.modules.pop(n, None) for n in ("eav_fake_colab_sdk", "eav_fake_colab_sdk.client")])
        importlib.invalidate_caches()
        self.sdk = importlib.import_module("eav_fake_colab_sdk.client")
        self.client = self.sdk.Client()
        self.factory_calls = 0
        self.listed_when_allocated = [ENDPOINT]   # what the account lists once `colab new` says READY
        self.stop_clears_listing = True
        store = tempfile.TemporaryDirectory()
        self.addCleanup(store.cleanup)
        self.store = Path(store.name) / "sessions.json"   # stands for the vendor's local session file
        self.local_endpoint = ENDPOINT                     # what `colab new` writes there for this job
        self.receipt = {}                                  # overrides of what the runtime answers when armed
        self.arm_answer = None                             # a Done or an exception instead of the receipt
        self.arms = []                                     # the end epoch of each arm cell run
        # the fake clock and the fake `colab`
        test = self

        class FakeDatetime(datetime):          # the reviewed client stamps a listing reading with the wall clock:
            @classmethod                       # in these tests that clock is the injected one too
            def now(cls, tz=None):
                return test.now
        self.now = FakeDatetime(2026, 12, 22, 6, tzinfo=timezone.utc)
        self.mod = self.drv.load_client()      # the real, pinned client file; only its clock is replaced
        self.mod.datetime = FakeDatetime
        self.calls = []            # (argv, keyword arguments, fake time, register state at the call)
        self.answers = []          # one per `colab new`: a Done, or an exception to raise
        self.exec_answer = Done(0)
        self.stop_answer = Done(0, "[colab] Session terminated.\n")
        out = tempfile.TemporaryDirectory()
        self.addCleanup(out.cleanup)
        self.out = Path(out.name) / "cells"
        self.exec_hook = None
        self.reader = self.drv.reader_identity(self.mod, self.client)
        if self.PROVEN:
            self.prove()

    PROVEN = True    # the watchdog's live proof for this reader and this watchdog source is on record

    def proof_body(self, reader=None, watchdog=None, job="qual-fixture", arm=None, **changes):
        """A proof as the qualification writes it: armed by this arm cell, counted, still listed shortly before the
        end time, gone after it, no stop."""
        reader, watchdog = reader or self.reader, watchdog or self.drv.WATCHDOG_SHA256
        arm = arm or self.drv.arm_sha256()
        t0 = datetime(2026, 12, 22, 5, tzinfo=timezone.utc)
        end = t0 + timedelta(seconds=jobs.COLAB_QUAL_END_S)
        body = {"schema": jobs.COLAB_WATCHDOG_PROOF_SCHEMA, "job_id": job, "result": jobs.COLAB_WATCHDOG_PROOF_RESULT,
                "reader": reader, "driver_sha256": sha(DRIVER.read_bytes()), "watchdog_sha256": watchdog,
                "arm_sha256": arm, "endpoint_sha256": job_fixture.AK_ENDPOINT, "request_started_at": t0.isoformat(),
                "end_at": end.isoformat(),
                "armed": {"end_at": end.isoformat(), "alive": True, "address_present": True,
                          "watchdog_sha256": watchdog, "arm_sha256": arm},
                "before": job_fixture.ak_guarded(reader, (end - timedelta(seconds=40)).isoformat(),
                                                 [job_fixture.AK_ENDPOINT]),
                "control": job_fixture.ak_guarded(reader, (t0 + timedelta(seconds=90)).isoformat(),
                                                  [job_fixture.AK_ENDPOINT]),
                "after": job_fixture.ak_guarded(reader, (end + timedelta(seconds=40)).isoformat()),
                "driver_stop_commands": 0, "accelerator": "none"}
        body.update(changes)
        return body

    def prove(self, body=None, job="qual-fixture"):
        """Put a proof file and its hash-bound event on record, as the qualification job leaves them."""
        body = body or self.proof_body(job=job)
        path = self.root / "jobs" / job / "watchdog-proof.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(body, indent=2, sort_keys=True) + "\n")
        Record.load(self.root).event("job", jobs.COLAB_WATCHDOG_PROOF, {"job_id": job, "proof": {
            "path": path.relative_to(self.root).as_posix(), "sha256": sha(path.read_bytes())}})
        return path

    # ---- fakes
    def factory(self):
        self.factory_calls += 1
        return self.client

    def sleep(self, seconds):
        self.now += timedelta(seconds=seconds)

    def state(self):
        register = Record.load(self.root).data.get("section_s_run") or {"runs": []}
        return [r["state"] for r in register["runs"]]

    def colab(self, argv, **kw):
        self.calls.append((list(argv), kw, self.now, self.state()))
        verb = argv[1]
        if verb == "new":
            self.sleep(200)        # the provider's own wait before it answers
            answer = self.answers.pop(0)
            if isinstance(answer, Done) and answer.returncode == 0 and self.listed_when_allocated is not None:
                self.client.items = list(self.listed_when_allocated)   # the account now lists this job's runtime
                if self.local_endpoint is not None:                    # ... and the vendor wrote its local entry
                    self.store.write_text(json.dumps({argv[3]: {"name": argv[3], "endpoint": self.local_endpoint,
                                                                "token": "fixture", "url": "fixture"}}))
        elif verb == "exec" and Path(argv[5]).name == "arm.py":
            cell = Path(argv[5]).read_text(encoding="utf-8")
            end = float(re.search(r'_wd, "([^"]+)", _lock', cell).group(1))
            source = base64.b64decode(re.search(r'b64decode\("([^"]+)"\)', cell).group(1))
            self.arms.append(end)
            self.sleep(5)
            fact = {"schema": self.drv.RECEIPT_SCHEMA, "watchdog_sha256": sha(source),
                    "arm_sha256": re.search(r'_arm = "([0-9a-f]{64})"', cell).group(1), "address_present": True,
                    "already_armed": len(self.arms) > 1, "end_epoch": self.arms[0], "pid": 4242, "alive": True,
                    "gpu_memory_mib": 81920, "runtime_now": self.now.timestamp(), **self.receipt}
            answer = self.arm_answer or Done(0, "noise\n" + self.drv.RECEIPT_MARK + json.dumps(fact) + "\n")
        elif verb == "exec":
            self.exec_seen = {"events": self.results(), "file_mode": stat.S_IMODE(os.stat(argv[5]).st_mode),
                              "file_text": Path(argv[5]).read_text(encoding="utf-8")}
            if self.exec_hook is not None:
                self.exec_hook()
            answer = self.exec_answer
        else:   # `colab stop -s VALUE`: the vendor stops the listed runtime whose endpoint is VALUE
            answer = self.stop_answer
            if isinstance(answer, Done) and answer.returncode == 0 and self.stop_clears_listing:
                self.client.items = [item for item in self.client.items if item != argv[3]]
        if isinstance(answer, BaseException):
            raise answer
        return answer

    def verbs(self):
        return [argv[1] for argv, *_ in self.calls]

    def results(self):
        return [e["result"] for e in Record.load(self.root).data["events"] if e["stage"] == "job"]

    def details(self, result):
        return [e["detail"] for e in Record.load(self.root).data["events"]
                if e["stage"] == "job" and e["result"] == result]

    def main(self, *argv, **kw):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = self.drv.main(list(argv), client_factory=kw.pop("client_factory", self.factory),
                                 run=kw.pop("run", self.colab), clock=lambda: self.now, sleep=self.sleep,
                                 which=kw.pop("which", lambda name: "/fixture/bin/colab"),
                                 client_module=kw.pop("client_module", self.mod), session_store=self.store,
                                 spawn=kw.pop("spawn", lambda: 4343), **kw)
        self.printed = out.getvalue() + err.getvalue()
        return code

    def allocate(self, *answers, dispatcher="fixture-dispatcher"):
        self.answers = list(answers)
        return self.main("--root", str(self.root), "--job", self.job, "--allocate-only", "--dispatcher", dispatcher)

    def step(self, mode, *more):
        return self.main("--root", str(self.root), "--job", self.job, mode, *more)

    def runtime(self):
        return jobs.section_s_colab_runtime(Record.load(self.root), self.job)

    def reservation(self):
        return next(row for row in self.ledger._load() if row["job_id"] == self.job)

    def stops(self):
        return [argv for argv, *_ in self.calls if argv[1] == "stop"]

    def job_execs(self):
        return [argv for argv, *_ in self.calls if argv[1] == "exec" and Path(argv[5]).name != "arm.py"]

    def execute(self, dispatcher="fixture-dispatcher"):
        return self.main("--root", str(self.root), "--job", self.job, "--execute", "--dispatcher", dispatcher,
                         "--out", str(self.out))

    def stage(self):
        """What `exchange-stage --signed` leaves: exchange.json beside the job (synthetic links, valid for 12 hours)."""
        jobdir = self.root / "jobs" / self.job
        raw = (jobdir / "inputs.zip").read_bytes()
        doc = {"schema": "earnalism.colab-exchange.v1", "job_id": self.job, "title": "thakurda",
               "inputs": {"url": "https://127.0.0.1:9/inputs.zip?X-Amz-Signature=FIXTURESIGNATURE", "sha256": sha(raw),
                          "bytes": len(raw)},
               "outputs": {"url": "https://127.0.0.1:9/outputs.tar?X-Amz-Signature=FIXTURESIGNATURE", "method": "PUT",
                           "headers": {"Content-Type": "application/x-tar"}},
               "expires_at": (self.now + timedelta(hours=12)).isoformat()}
        (jobdir / "exchange.json").write_text(json.dumps(doc, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    def assert_nothing_private(self):
        """No record, no ledger row and no printed line repeats an answer's text, a folder of this computer or a link."""
        texts = {"record": (self.root / "record.json").read_text(encoding="utf-8"),
                 "ledger": self.ledger.path.read_text(encoding="utf-8"), "printed": getattr(self, "printed", "")}
        decisions = self.root / "decisions.jsonl"
        if decisions.is_file():
            texts["decisions"] = decisions.read_text(encoding="utf-8")
        for name, text in texts.items():
            # ("12.34" alone also matches the fractional seconds of a real event time, about once in 6,000 events)
            for private in ("ACCOUNT-ID", "fixture-person", "balance 12.34", "12.34 units", "fixture.invalid",
                            "FIXTURESIGNATURE",
                            ENDPOINT, OTHER, str(self.store), str(self.out), str(self.out.parent)):
                self.assertNotIn(private, text, f"{private!r} reached the {name}")
        for name in ("record", "ledger"):   # the title root is printed by the client's own lines, never recorded
            self.assertNotIn(str(self.root), texts[name])
            self.assertNotIn(str(self.root.resolve()), texts[name])


class PinAndSourceTests(unittest.TestCase):
    def test_the_reviewed_client_is_untouched_and_is_the_one_the_driver_pins(self):
        drv = load_driver()
        self.assertEqual(sha(CLIENT.read_bytes()), REVIEWED_CLIENT_SHA256)
        self.assertEqual(drv.CLIENT_SHA256, REVIEWED_CLIENT_SHA256)
        self.assertEqual(Path(drv.CLIENT).resolve(), CLIENT.resolve())
        self.assertTrue(callable(drv.load_client().allocate_section_s))

    def test_a_client_file_that_differs_by_one_byte_is_refused_and_never_executed(self):
        drv = load_driver()
        with tempfile.TemporaryDirectory() as tmp:
            marker, other = Path(tmp) / "executed", Path(tmp) / "colab_cli_job.py"
            other.write_bytes(f"open({str(marker)!r}, 'w').close()\n".encode() + CLIENT.read_bytes())
            with self.assertRaisesRegex(drv.Refused, "is not the reviewed file"):
                drv.load_client(other)
            self.assertFalse(marker.exists())
            with self.assertRaisesRegex(drv.Refused, "cannot be read"):
                drv.load_client(Path(tmp) / "missing.py")

    def test_the_sdk_client_is_built_in_one_place_with_no_settings_store_and_no_sign_in(self):
        tree = ast.parse(DRIVER.read_text(encoding="utf-8"))
        builder = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "signed_in_client")
        vendor_imports = [n for n in ast.walk(tree) if isinstance(n, (ast.Import, ast.ImportFrom))
                          and any(name in ast.dump(n) for name in ("colab_cli", "keyring", "google"))]
        inside = [n for n in ast.walk(builder) if isinstance(n, (ast.Import, ast.ImportFrom))]
        self.assertTrue(vendor_imports)
        self.assertTrue(all(n in inside for n in vendor_imports), "the vendor package is imported outside the builder")
        calls = [n for n in ast.walk(builder) if isinstance(n, ast.Call)]
        built = [c for c in calls if isinstance(c.func, ast.Name) and c.func.id == "Client"]
        self.assertEqual(len(built), 1)
        store = [k.value for k in built[0].keywords if k.arg == "settings_store"]
        self.assertEqual(len(store), 1)
        self.assertIsInstance(store[0], ast.Constant)
        self.assertIsNone(store[0].value)
        called = {c.func.attr for c in calls if isinstance(c.func, ast.Attribute)} | \
                 {c.func.id for c in calls if isinstance(c.func, ast.Name)}
        for never in ("get_credentials", "set_password", "delete_password", "login", "run_local_server", "State",
                      "SettingsStore", "save"):
            self.assertNotIn(never, called)
        source = DRIVER.read_text(encoding="utf-8")
        for never in ("colab_cli.common", "colab_cli.state", "colab_cli.history", "settings.json", "token.json"):
            self.assertNotIn(never, source)

    def test_no_second_request_is_ever_written_in_the_driver(self):
        """The driver holds exactly two `colab new` command lines, each run in one place: the client's GPU request
        (the allocation runner) and the CPU-only qualification's, which names no accelerator."""
        source = DRIVER.read_text(encoding="utf-8")
        self.assertEqual(source.count('"new"'), 2)
        qualify = source[source.index("def qualify_run"):source.index("def _spawn_second_line")]
        self.assertEqual(qualify.count('"new"'), 1)
        self.assertIn('ctx.run(["colab", "new", "-s", job_id], env=', qualify)
        self.assertNotIn("--gpu", qualify.split('"""')[2])
        runner = source[source.index("def make_allocation_runner"):source.index("# ------", source.index("def make_allocation_runner"))]
        self.assertEqual(runner.count("run("), 1)
        for word in ("while ", "for attempt", "retry(", "range(6)"):
            self.assertNotIn(word, runner)


class SignedInClientTests(unittest.TestCase):
    """signed_in_client against a synthetic vendor package placed in sys.modules: what it reads, builds and never calls."""

    def setUp(self):
        self.drv = load_driver()
        self.events = []
        test = self

        class Credentials:
            def __init__(self, info):
                self.valid, self.refresh_token = info.get("valid", True), info.get("refresh_token")

            @classmethod
            def from_authorized_user_info(cls, info):
                test.events.append("credentials read")
                return cls(info)

        class AuthorizedSession:
            def __init__(self, credentials):
                self.credentials = credentials

        class Client:
            def __init__(self, env, session, logger=None, use_public_api=False, settings_store="NOT GIVEN"):
                test.built = {"env": env, "session": session, "use_public_api": use_public_api,
                              "settings_store": settings_store}
                self.settings_store = settings_store

        def module(name, **attrs):
            mod = types.ModuleType(name)
            mod.__dict__.update(attrs)
            return mod
        self.stored = json.dumps({"valid": True, "refresh_token": "fixture"})
        keyring = module("keyring", get_password=lambda service, user: (test.events.append(("keyring read", service, user)),
                                                                        test.stored)[1],
                         set_password=lambda *a: test.events.append("KEYRING WRITE"),
                         delete_password=lambda *a: test.events.append("KEYRING DELETE"))
        auth = module("colab_cli.auth", KEYRING_SERVICE_NAME="fixture-service", KEYRING_USERNAME="fixture-user",
                      get_credentials=lambda *a, **k: test.events.append("VENDOR SIGN-IN"))
        client = module("colab_cli.client", Client=Client, Prod=lambda: "prod-environment")
        self.modules = {"keyring": keyring, "colab_cli": module("colab_cli", auth=auth, client=client),
                        "colab_cli.auth": auth, "colab_cli.client": client, "google": module("google"),
                        "google.auth": module("google.auth"), "google.auth.transport": module("google.auth.transport"),
                        "google.auth.transport.requests": module("google.auth.transport.requests",
                                                                 AuthorizedSession=AuthorizedSession),
                        "google.oauth2": module("google.oauth2"),
                        "google.oauth2.credentials": module("google.oauth2.credentials", Credentials=Credentials)}

    def build(self, **kw):
        with patch.dict(sys.modules, self.modules):
            return self.drv.signed_in_client(**kw)

    def test_builds_over_the_stored_sign_in_with_settings_store_none(self):
        client = self.build()
        self.assertIsNone(client.settings_store)
        self.assertIsNone(self.built["settings_store"])
        self.assertIs(self.built["use_public_api"], False)
        self.assertEqual(self.built["env"], "prod-environment")
        self.assertEqual(self.events, [("keyring read", "fixture-service", "fixture-user"), "credentials read"])
        self.build(public_api=True)
        self.assertIs(self.built["use_public_api"], True)
        self.assertNotIn("VENDOR SIGN-IN", self.events)
        self.assertNotIn("KEYRING WRITE", self.events)
        self.assertNotIn("KEYRING DELETE", self.events)

    def test_no_stored_sign_in_is_a_refusal_and_never_a_new_sign_in(self):
        for stored in (None, ""):
            self.stored = stored
            with self.assertRaisesRegex(self.drv.Refused, "never starts a sign-in"):
                self.build()
        self.stored = "{not json"
        with self.assertRaisesRegex(self.drv.Refused, "not readable as credentials"):
            self.build()
        self.stored = json.dumps({"valid": False, "refresh_token": None})
        with self.assertRaisesRegex(self.drv.Refused, "expired and cannot be refreshed"):
            self.build()
        self.assertNotIn("VENDOR SIGN-IN", self.events)
        self.assertNotIn("KEYRING WRITE", self.events)
        self.assertFalse(hasattr(self, "built"))

    def test_a_python_without_the_vendor_package_is_a_refusal(self):
        blocked = {name: None for name in ("keyring", "colab_cli", "colab_cli.auth", "colab_cli.client")}
        with patch.dict(sys.modules, blocked), self.assertRaisesRegex(self.drv.Refused, "cannot be imported"):
            self.drv.signed_in_client()

    def test_a_client_that_did_not_keep_settings_store_none_is_refused(self):
        client_module = self.modules["colab_cli.client"]
        original = client_module.Client

        class Stubborn(original):
            def __init__(self, *a, **k):
                super().__init__(*a, **k)
                self.settings_store = object()
        client_module.Client = Stubborn
        with self.assertRaisesRegex(self.drv.Refused, "did not keep settings_store=None"):
            self.build()


class AnswerClassificationTests(unittest.TestCase):
    def setUp(self):
        self.drv = load_driver()

    def test_only_the_ready_line_at_exit_zero_is_an_assignment(self):
        found = self.drv.classify_new(0, READY, "")
        self.assertIs(found["returned_assignment"], True)
        self.assertRegex(found["evidence_sha256"], r"^[0-9a-f]{64}$")
        self.assertEqual(found, self.drv.classify_new(0, READY, "a warning on the other stream"))
        self.assertNotEqual(found["evidence_sha256"], self.drv.classify_new(0, READY + "x\n", "")["evidence_sha256"])
        self.assertEqual(set(found), {"returned_assignment", "evidence_sha256"})

    def test_only_the_503_refusal_at_exit_one_is_no_capacity(self):
        self.assertEqual(self.drv.classify_new(1, "[colab] Creating session 'x'...\n", NO_CAPACITY),
                         {"returned_assignment": False, "evidence_sha256": None})
        self.assertEqual(self.drv.classify_new(1, NO_CAPACITY, ""),
                         {"returned_assignment": False, "evidence_sha256": None})

    def test_everything_else_is_unknown_and_never_no_gpu(self):
        line = "[colab] Backend returned HTTP {} while allocating A100.\n"
        unknown = {
            "502": (1, "", line.format(502)), "504": (1, "", line.format(504)), "500": (1, "", line.format(500)),
            "precondition": (1, "", "[colab] Allocation refused (precondition failed) for A100.\n"),
            "vendor timeout": (1, "", "[colab] Allocation request for A100 timed out before the backend answered.\n"),
            "rejected accelerator": (1, "", "[colab] Backend rejected accelerator A100.\n"),
            "exit 0 without READY": (0, "[colab] Creating session 'x'...\n", ""),
            "exit 0 with nothing": (0, "", ""),
            "exit 1 with nothing": (1, "", ""),
            "READY at exit 1": (1, READY, ""),
            "READY beside a 503": (0, READY, NO_CAPACITY),
            "503 at exit 0": (0, "", NO_CAPACITY),
            "503 at exit 2": (2, "", NO_CAPACITY),
            "two refusals": (1, "", NO_CAPACITY + line.format(502)),
            "503 mentioned mid-line": (1, "", "error: [colab] Backend returned HTTP 503 while allocating A100\n"),
            "traceback": (1, "", "Traceback (most recent call last):\n  ...\nRuntimeError: " + LEAK + "\n"),
            "killed": (-9, "", ""), "no exit code": (None, "", ""), "exit 130": (130, "", ""),
            "READY inside a longer line": (0, "note: [colab] Session READY. maybe\n", ""),
        }
        for name, (code, out, err) in unknown.items():
            with self.subTest(case=name):
                with self.assertRaises(self.drv.UnknownAnswer) as caught:
                    self.drv.classify_new(code, out, err)
                for private in ("ACCOUNT-ID", "fixture-person", "Backend", "Traceback"):
                    self.assertNotIn(private, str(caught.exception))

    def test_the_runner_runs_exactly_the_clients_command_once_and_passes_a_timeout_through(self):
        calls = []

        def run(argv, **kw):
            calls.append((argv, kw))
            return Done(1, "", NO_CAPACITY)
        runner = self.drv.make_allocation_runner("section-s-first", run)
        argv = ["colab", "new", "-s", "section-s-first", "--gpu", "A100", "--high-mem"]
        self.assertEqual(runner(argv, env_overrides={"COLAB_CLI_ASSIGN_RETRIES": "0"}),
                         {"returned_assignment": False, "evidence_sha256": None})
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][0], argv)
        self.assertEqual(calls[0][1]["env"]["COLAB_CLI_ASSIGN_RETRIES"], "0")
        self.assertGreater(calls[0][1]["timeout"], 200 + 30)        # longer than the provider's own answer time
        self.assertIs(calls[0][1]["stdin"], subprocess.DEVNULL)
        self.assertNotIn("shell", calls[0][1])
        for other_argv, env in ((argv + ["--extra"], {"COLAB_CLI_ASSIGN_RETRIES": "0"}),
                                (["colab", "new", "-s", "another-job", "--gpu", "A100", "--high-mem"],
                                 {"COLAB_CLI_ASSIGN_RETRIES": "0"}),
                                (["colab", "new", "-s", "section-s-first", "--gpu", "L4"], {"COLAB_CLI_ASSIGN_RETRIES": "0"}),
                                (argv, {"COLAB_CLI_ASSIGN_RETRIES": "3"}), (argv, {})):
            with self.assertRaises(self.drv.UnknownAnswer):
                runner(other_argv, env_overrides=env)
        self.assertEqual(len(calls), 1)

        def slow(argv, **kw):
            raise subprocess.TimeoutExpired(argv, kw["timeout"])
        with self.assertRaises(subprocess.TimeoutExpired):
            self.drv.make_allocation_runner("section-s-first", slow)(argv, env_overrides={"COLAB_CLI_ASSIGN_RETRIES": "0"})


class Unassign(http.server.BaseHTTPRequestHandler):
    """Stands for the runtime's own address: records each request and answers with the next scripted status."""

    def _answer(self):
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length) if length else b""
        self.server.seen.append((self.command, self.path, time.time(), body))
        self.send_response(self.server.codes.pop(0) if self.server.codes else 200)
        self.end_headers()
    do_POST = do_PUT = _answer

    def log_message(self, *args):
        pass


class LocalServerCase(unittest.TestCase):
    """A loopback HTTP server and real watchdog processes; every process this starts is ended by its pid."""

    def server(self, codes=()):
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Unassign)
        server.seen, server.codes = [], list(codes)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(lambda: (server.shutdown(), server.server_close()))
        return server

    def environment(self, server=None):
        env = {k: v for k, v in os.environ.items() if k != "TBE_RUNTIME_ADDR" and not k.lower().endswith("_proxy")}
        if server is not None:
            env["TBE_RUNTIME_ADDR"] = f"127.0.0.1:{server.server_address[1]}"
        return env

    def folder(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        return Path(tmp.name)

    def end_later(self, pid):
        def end():
            with contextlib.suppress(ProcessLookupError, PermissionError):
                os.kill(pid, signal.SIGKILL)      # only ever a process this test started
        self.addCleanup(end)

    def arm(self, drv, seconds, server=None, retries=3, gap=0.2, directory=None):
        """Run the driver's real arm cell as its own short process (the "first command on the runtime")."""
        directory = directory or self.folder() / "wd"
        end = time.time() + seconds
        done = subprocess.run([sys.executable, "-c", drv.arm_cell(end, str(directory), retries, gap)],
                              env=self.environment(server), capture_output=True, text=True, timeout=60)
        receipt = drv.parse_receipt(done.stdout)
        if receipt and receipt["pid"]:
            self.end_later(receipt["pid"])
        return receipt, directory, end, done

    def log(self, directory):
        path = Path(directory) / "watchdog.log"
        return [json.loads(line) for line in path.read_text().splitlines()] if path.is_file() else []

    def wait_for(self, condition, seconds=20):
        limit = time.time() + seconds
        while time.time() < limit:
            if condition():
                return True
            time.sleep(0.05)
        return condition()


class WatchdogProcessTests(LocalServerCase):
    def setUp(self):
        self.drv = load_driver()

    def test_the_watchdog_source_is_standalone_and_its_hash_is_what_a_proof_binds(self):
        source = self.drv.WATCHDOG_SOURCE
        self.assertEqual(self.drv.WATCHDOG_SHA256, sha(source.encode("utf-8")))
        imported = {n.names[0].name for n in ast.walk(ast.parse(source)) if isinstance(n, ast.Import)}
        self.assertEqual(imported, {"hashlib", "json", "os", "signal", "sys", "time", "urllib.error",
                                    "urllib.request"})   # hashlib: the lock holds the hash of what runs (SRE-21)
        self.assertIn('"http://" + address + "/unassign"', source)      # the vendor's own public call
        self.assertIn("os.O_EXCL", source)
        self.assertNotIn("print(", source)                               # the address is never shown
        logged = [n for n in ast.walk(ast.parse(source)) if isinstance(n, ast.Call)
                  and getattr(n.func, "id", "") == "note"]
        self.assertTrue(logged)
        self.assertFalse(any("address" in ast.dump(call) for call in logged), "the address reaches the log")

    def test_it_ends_the_runtime_at_its_time_and_not_before(self):
        server = self.server()
        receipt, directory, end, done = self.arm(self.drv, 1.5, server)
        self.assertEqual(done.returncode, 0)
        self.assertTrue(receipt["alive"] and receipt["address_present"] and not receipt["already_armed"])
        self.assertEqual(receipt["watchdog_sha256"], self.drv.WATCHDOG_SHA256)
        self.assertAlmostEqual(receipt["end_epoch"], end, places=3)
        self.assertNotIn("127.0.0.1", done.stdout)                       # the receipt holds no address
        self.assertEqual(server.seen, [])
        self.assertTrue(self.wait_for(lambda: server.seen))
        command, path, at, body = server.seen[0]
        self.assertEqual((command, path, body), ("POST", "/unassign", b""))
        self.assertGreaterEqual(at, end - 0.05)
        self.assertTrue(self.wait_for(lambda: self.log(directory)[-1]["event"] == "done"))
        self.assertEqual([row["event"] for row in self.log(directory)], ["armed", "fire", "post", "done"])
        self.assertNotIn("127.0.0.1", (directory / "watchdog.log").read_text())
        self.assertEqual(len(server.seen), 1)

    def test_a_second_arming_cannot_move_the_end_time_later(self):
        server = self.server()
        receipt, directory, end, _ = self.arm(self.drv, 1.5, server)
        again, _, later, _ = self.arm(self.drv, 600, server, directory=directory)   # the worker tries to move it
        self.assertTrue(again["already_armed"])
        self.assertEqual((again["end_epoch"], again["pid"]), (receipt["end_epoch"], receipt["pid"]))
        self.assertLess(again["end_epoch"], later - 500)
        self.assertTrue(self.wait_for(lambda: server.seen))              # ... and it still fires at the first time
        self.assertLess(server.seen[0][2], end + 5)
        self.assertEqual(len([row for row in self.log(directory) if row["event"] == "armed"]), 1)

    def test_a_receipt_is_exactly_one_well_formed_line(self):
        good = {"schema": self.drv.RECEIPT_SCHEMA, "watchdog_sha256": "a" * 64, "arm_sha256": "b" * 64,
                "address_present": True,
                "already_armed": False, "end_epoch": 1.0, "pid": 7, "alive": True, "gpu_memory_mib": 81920,
                "runtime_now": 2.0}
        line = self.drv.RECEIPT_MARK + json.dumps(good)
        self.assertEqual(self.drv.parse_receipt("x\n" + line + "\ny\n"), good)
        for bad in ("", line + "\n" + line, self.drv.RECEIPT_MARK + "{", self.drv.RECEIPT_MARK + json.dumps(
                {**good, "extra": 1}), self.drv.RECEIPT_MARK + json.dumps({**good, "alive": "yes"}),
                self.drv.RECEIPT_MARK + json.dumps({k: v for k, v in good.items() if k != "pid"})):
            self.assertIsNone(self.drv.parse_receipt(bad))


class ObserveOnlyTests(DriverCase):
    def tree(self):
        return sorted((p.relative_to(self.case.root).as_posix(), sha(p.read_bytes()) if p.is_file() else None)
                      for p in self.case.root.rglob("*"))

    def test_reads_identity_twice_and_one_listing_and_writes_nothing(self):
        before, requests = self.tree(), self.client.requests
        self.assertEqual(self.main("--observe-only"), 0)
        found = json.loads(self.printed)
        self.assertEqual(set(found), {"schema", "reader", "driver_sha256", "watchdog_sha256", "reading",
                                      "reading_sha256", "verdict", "runtimes_identified", "wrote"})
        self.assertEqual((found["verdict"], found["runtimes_identified"]), ("READABLE_EMPTY", 0))
        self.assertEqual(found["reader"], {"client_sha256": REVIEWED_CLIENT_SHA256, "sdk_version": "0.0.1",
                                           "sdk_sha256": found["reader"]["sdk_sha256"], "route": "tunnel"})
        self.assertRegex(found["reader"]["sdk_sha256"], r"^[0-9a-f]{64}$")
        self.assertEqual(found["driver_sha256"], sha(DRIVER.read_bytes()))
        self.assertEqual(found["watchdog_sha256"], self.drv.WATCHDOG_SHA256)
        self.assertEqual(set(found["reading"]), {"schema", "observed_at", "readable", "assignment_count"})
        self.assertEqual((found["reading"]["readable"], found["reading"]["assignment_count"]), (True, 0))
        self.assertEqual(found["reading_sha256"], jobs.section_s_reading_hash(found["reading"]))
        self.assertEqual(self.client.requests, requests + 1)
        self.assertEqual(self.calls, [], "observe-only started a process")
        self.assertEqual(self.tree(), before)
        self.assertIsNone(self.client.settings_store)

    def test_an_empty_http_200_is_unreadable_and_never_an_empty_account(self):
        self.client.script = ["empty-200"]
        self.assertEqual(self.main("--observe-only"), 2)
        found = json.loads(self.printed)
        self.assertEqual((found["verdict"], found["runtimes_identified"]), ("UNREADABLE", None))
        self.assertEqual((found["reading"]["readable"], found["reading"]["assignment_count"]), (False, None))

    def test_the_verdict_is_unreadable_for_anything_but_a_readable_count_with_one_endpoint_hash_per_runtime(self):
        # CHANGED for owner section AK: the verdict is read from the guarded fact (the reviewed reading plus one
        # endpoint hash per runtime), no longer from a count alone.
        good = job_fixture.ak_guarded(self.reader, "2026-12-22T06:00:00+00:00", [job_fixture.AK_ENDPOINT])
        self.assertEqual(self.drv.listed(good), {job_fixture.AK_ENDPOINT})
        self.assertEqual(self.drv.listed(job_fixture.ak_guarded(self.reader, "2026-12-22T06:00:00+00:00")), set())
        for change in ({"endpoint_sha256s": []}, {"endpoint_sha256s": [job_fixture.AK_ENDPOINT] * 2},
                       {"endpoint_sha256s": ["not a hash"]}, {"reading_sha256": "0" * 64},
                       {"reader": {**self.reader, "route": "elsewhere"}}, {"schema": "other"},
                       {"reading": {**good["reading"], "readable": False}}, {"reading": None}):
            with self.subTest(change=sorted(change)):
                self.assertIsNone(self.drv.listed({**good, **change}))
        self.assertIsNone(self.drv.listed(None))

    def test_a_live_runtime_is_counted(self):
        self.client.items = [ENDPOINT]
        self.assertEqual(self.main("--observe-only"), 0)
        found = json.loads(self.printed)
        self.assertEqual((found["verdict"], found["runtimes_identified"]), ("READABLE_NONEMPTY", 1))
        self.assertNotIn(ENDPOINT, self.printed)

    def test_a_failed_listing_is_unreadable_never_empty_and_prints_nothing_of_the_failure(self):
        self.client.fail = True
        self.assertEqual(self.main("--observe-only"), 2)
        self.assertEqual(json.loads(self.printed)["verdict"], "UNREADABLE")
        for private in ("ACCOUNT-ID", "fixture-person", "12.34", "fixture.invalid"):
            self.assertNotIn(private, self.printed)

    def test_a_client_with_a_settings_store_is_never_read_through(self):
        self.client.settings_store = object()
        requests = self.client.requests
        self.assertEqual(self.main("--observe-only"), 2)
        self.assertEqual(json.loads(self.printed)["verdict"], "UNREADABLE")
        self.assertEqual(self.client.requests, requests)

    def test_an_identity_that_does_not_resolve_or_changes_between_reads_reads_no_listing(self):
        requests = self.client.requests
        with patch.object(self.mod, "sdk_identity_of", lambda client: None):
            self.assertEqual(self.main("--observe-only"), 2)
        answers = iter([{"version": "1", "sha256": "a" * 64}, {"version": "2", "sha256": "b" * 64}])
        with patch.object(self.mod, "sdk_identity_of", lambda client: next(answers)):
            self.assertEqual(self.main("--observe-only"), 2)
        self.assertIn("differs between two reads", self.printed)
        self.assertEqual(self.client.requests, requests)

    def test_observe_only_takes_no_dispatcher_and_no_folder(self):
        for extra in (("--dispatcher", "x"), ("--out", "y"), ("--rates", "z")):
            self.assertEqual(self.main("--observe-only", *extra), 2)
            self.assertIn("does not go with --observe-only", self.printed)


class AllocationCase(DriverCase):
    def refusal(self):
        return Done(1, "[colab] Creating session 'x'...\n", NO_CAPACITY + LEAK + "\n")

    def ready(self):
        return Done(0, READY + LEAK + "\n")

    def outcome_file(self):
        return self.root / "jobs" / self.job / "section-s-allocation-outcome.json"

    def void(self):
        outcome = self.outcome_file()
        ref = {"path": outcome.relative_to(self.root).as_posix(), "sha256": sha(outcome.read_bytes())}
        return jobs.record_section_s_void(Record.load(self.root), self.job, "fixture-dispatcher", ref,
                                          ledger=self.ledger)

    def allocated(self):
        self.assertEqual(self.allocate(self.ready()), 0, getattr(self, "printed", ""))
        self.calls.clear()

    def assert_open_and_refusing(self, *causes):
        """The reservation is open and close, void, fallback, build, settlement, staging and execution all refuse."""
        state = self.runtime()
        for cause in causes:
            self.assertIn(cause, state["unresolved"])
        self.assertTrue(state["unresolved"])
        self.assertEqual(self.reservation()["state"], "reserved")
        record = lambda: Record.load(self.root)
        refused = {
            "close": lambda: jobs.mark_section_s_closed(record(), self.job),
            "void": lambda: jobs.record_section_s_void(record(), self.job, "fixture-dispatcher",
                                                       {"path": "jobs/x.json", "sha256": "0" * 64}, ledger=self.ledger),
            "fallback build": lambda: self.case.build("section-s-fallback", route="runpod"),
            "second build": lambda: self.case.build("section-s-second"),
            "settlement": lambda: jobs.section_s_settle_check(record(), self.ledger, self.job, 1.0),
            "staging": lambda: jobs.section_s_colab_ready(record(), self.job, now=self.now),
            "execution": lambda: jobs.begin_section_s_colab_execution(record(), self.job, "fixture-dispatcher",
                                                                      now=self.now),
            "start mark": lambda: jobs.mark_section_s_colab_started(record(), self.job, "fixture-dispatcher",
                                                                    now=self.now)}
        for action, call in refused.items():
            with self.subTest(action=action), self.assertRaises(ValueError):
                call()
        self.assertEqual(self.reservation()["state"], "reserved")
        self.assertEqual(self.results().count("section_s_void"), 0)
        status = jobs.section_s_status(Record.load(self.root), ledger=self.ledger)
        self.assertEqual(status["state"], "HOLD")
        self.assertIn("UNRESOLVED", status["message"])


class AllocateTests(AllocationCase):
    def test_six_requests_at_least_three_and_a_half_minutes_apart_then_no_gpu_and_no_mark(self):
        self.assertEqual(self.allocate(*[self.refusal() for _ in range(6)]), 2)
        news = [(argv, kw, at) for argv, kw, at, _ in self.calls if argv[1] == "new"]
        self.assertEqual(len(news), 6)
        self.assertEqual(self.verbs(), ["new"] * 6)
        for argv, kw, _ in news:
            self.assertEqual(argv, ["colab", "new", "-s", self.job, "--gpu", "A100", "--high-mem"])
            self.assertEqual(kw["env"]["COLAB_CLI_ASSIGN_RETRIES"], "0")
        for (_, _, earlier), (_, _, later) in zip(news, news[1:]):
            self.assertGreaterEqual((later - earlier).total_seconds(), 210 + 200)
        self.assertEqual(self.state(), ["built"])
        self.assertTrue(self.outcome_file().is_file())
        self.assertTrue(self.runtime()["refused_closed"])
        self.assertEqual(self.runtime()["unresolved"], [])
        self.assertIn("After a void the code waits", self.printed)
        self.assert_nothing_private()

    def test_an_unknown_answer_stops_the_sequence_and_nothing_is_retried_or_stopped(self):
        self.assertEqual(self.allocate(self.refusal(), Done(1, "", "[colab] Backend returned HTTP 502 while "
                                                                  "allocating A100.\n")), 2)
        self.assertEqual(self.verbs(), ["new", "new"])
        self.assertEqual([d["outcome"] for d in self.details("section_s_allocation_attempt")],
                         ["NO_GPU_CONFIRMED", "UNKNOWN"])
        self.assertIn("STATE ALLOCATION_UNKNOWN", self.printed)
        self.assertIn("No second request", self.printed)
        self.assert_open_and_refusing("ALLOCATION_UNKNOWN")

    def test_a_request_that_reached_the_provider_and_timed_out_is_never_repeated(self):
        self.assertEqual(self.allocate(subprocess.TimeoutExpired("colab", 900)), 2)
        self.assertEqual(self.verbs(), ["new"])
        self.assertEqual(self.details("section_s_allocation_attempt")[0]["outcome"], "UNKNOWN")
        self.assertEqual(self.runtime()["unresolved"], ["ALLOCATION_UNKNOWN"])

    def test_a_process_that_could_not_start_is_also_unknown_and_not_retried(self):
        self.assertEqual(self.allocate(OSError("no such program " + LEAK)), 2)
        self.assertEqual(self.verbs(), ["new"])
        self.assertEqual(self.runtime()["unresolved"], ["ALLOCATION_UNKNOWN"])
        self.assert_nothing_private()

    def test_a_confirmed_allocation_is_armed_identified_and_only_then_marked_and_asked_for_only_once(self):
        # CHANGED for owner section AK: the mark is no longer written "at once". The first command on the runtime
        # arms the watchdog, then the runtime is identified by its endpoint hash, and only the gate writes the mark.
        self.assertEqual(self.allocate(self.ready()), 0)
        self.assertEqual(self.verbs(), ["new", "exec"])                  # the exec is the arm cell, nothing else
        self.assertEqual(self.job_execs(), [])
        self.assertEqual(self.state(), ["attempt_started"])
        order = [r for r in self.results() if r.startswith("section_s_") and r not in ("section_s_dispatch",)]
        self.assertLess(order.index("section_s_watchdog_armed"), order.index("section_s_runtime_identity"))
        self.assertLess(order.index("section_s_allocation_attempt"), order.index("section_s_watchdog_armed"))
        self.assertLess(order.index("section_s_second_line_armed"), order.index("section_s_colab_start"))
        self.assertEqual(self.calls[1][3], ["built"], "the watchdog was not armed before the mark")
        started = datetime.fromisoformat(self.details("section_s_allocation_attempt")[0]["started_at"])
        life = jobs._section_s_colab_lifetime_of(Record.load(self.root), {"packet": Record.load(self.root).data[
            "section_s_run"]["runs"][0]["packet"]})
        self.assertEqual(self.arms, [started.timestamp() + life["watchdog_after_request_s"]])
        identity = self.details("section_s_runtime_identity")
        self.assertEqual(len(identity), 1)
        self.assertEqual((identity[0]["matched"], identity[0]["sole"], identity[0]["endpoint_sha256"]),
                         (True, True, sha(ENDPOINT.encode())))
        self.assertEqual(self.runtime()["unresolved"], [])
        self.assertTrue(self.runtime()["live"])
        self.assertEqual(self.reservation()["state"], "reserved")
        self.assert_nothing_private()
        # a second call requests nothing
        self.calls.clear()
        self.assertEqual(self.allocate(self.ready()), 2)
        self.assertEqual(self.calls, [])
        self.assertEqual(len(self.details("section_s_colab_start")), 1)

    def test_an_allocation_whose_mark_was_interrupted_is_finished_without_a_request(self):
        with patch.object(jobs, "mark_section_s_colab_started", side_effect=OSError("disk full " + LEAK)):
            self.assertEqual(self.allocate(self.ready()), 2)
        self.assertIn("A GPU IS ALLOCATED AND ACCRUING UNITS", self.printed)      # SRE-12
        self.assertEqual(self.state(), ["built"])
        self.assertEqual(self.stops(), [])
        self.calls.clear()
        self.assertEqual(self.allocate(), 0)                              # no answer is queued: a request would fail
        self.assertEqual(self.calls, [])                                  # armed and identified already: nothing run
        self.assertEqual(self.state(), ["attempt_started"])
        self.assertEqual(len(self.details("section_s_watchdog_armed")), 1)
        self.assertEqual(len(self.details("section_s_runtime_identity")), 1)

    def test_an_allocation_whose_mark_is_refused_is_stopped_by_its_endpoint_verified_and_never_executed(self):
        # CHANGED for owner section AK: the stop names the identified ENDPOINT (never the session name), and the
        # runtime counts as gone only on a readable listing without it.
        again = self
        again.receipt = {"gpu_memory_mib": 40960}                        # the ordinary 40 GB card
        self.assertEqual(again.allocate(again.ready()), 2)
        self.assertIn("NO GENERATION", again.printed)
        self.assertIn("80 GB card", again.printed)
        self.assertEqual(again.stops(), [["colab", "stop", "-s", ENDPOINT]])
        self.assertEqual(again.job_execs(), [])
        self.assertEqual(again.state(), ["built"])
        self.assertIsNotNone(again.runtime()["terminated"])
        self.assertEqual(again.runtime()["unresolved"], [])
        self.assertEqual(again.execute(), 2)
        self.assertEqual(again.job_execs(), [])
        again.assert_nothing_private()

    def test_refusals_before_any_request(self):
        # CHANGED for owner section AK: the --positive-control flag is gone (nothing can be passed in place of a
        # recorded prerequisite); the watchdog's live proof and the covering reservation are read from the record.
        for argv, said in (
                (("--allocate-only",), "needs --dispatcher"),
                (("--allocate-only", "--dispatcher", " "), "needs --dispatcher"),
                (("--allocate-only", "--dispatcher", "x", "--out", "y"), "does not go with"),
                (("--execute", "--dispatcher", "x"), "needs --out"),
                (("--stop", "--dispatcher", "x"), "does not go with")):
            with self.subTest(argv=argv):
                self.assertEqual(self.main("--root", str(self.root), "--job", self.job, *argv), 2)
                self.assertIn(said, self.printed)
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            self.main("--root", str(self.root), "--job", self.job, "--allocate-only", "--dispatcher", "x",
                      "--positive-control", "first-allocation")
        self.assertEqual(self.main("--root", str(self.root), "--job", "../x", "--allocate-only", "--dispatcher",
                                   "x"), 2)
        self.answers = [self.ready()]
        self.assertEqual(self.main("--root", str(self.root), "--job", self.job, "--allocate-only", "--dispatcher",
                                   "x", which=lambda name: None), 2)
        self.assertIn("not on the PATH", self.printed)
        self.assertEqual(self.calls, [])
        self.assertEqual(self.details("section_s_colab_start"), [])

    def test_a_listing_that_is_not_empty_before_the_start_asks_for_nothing(self):
        self.client.items = [OTHER]
        self.assertEqual(self.allocate(self.ready()), 2)
        self.assertIn("STATE NOT_STARTED_ACCOUNT_NOT_EMPTY", self.printed)
        self.assertEqual(self.calls, [])
        self.assertEqual([r for r in self.results() if r.startswith("section_s_allocation")], [])
        self.assertEqual(self.client.items, [OTHER])

    def test_the_replacement_route_is_never_allocated_here(self):
        ref = self.case.outcome(self.built)
        jobs.record_section_s_void(self.case.rec, self.job, "fixture-dispatcher", ref, ledger=self.ledger)
        second = self.case.build("section-s-fallback", route="runpod")   # the wait is lifted in this fixture only
        self.answers = [self.ready()]
        self.assertEqual(self.main("--root", str(self.root), "--job", second["job_id"], "--allocate-only",
                                   "--dispatcher", "fixture-dispatcher"), 2)
        self.assertIn("not the single registered section S Colab run", self.printed)
        self.assertEqual(self.calls, [])


class ProofPrerequisiteTests(AllocationCase):
    """Ruling 4: "watchdog proven live on this route" is a recorded prerequisite, never a flag."""
    PROVEN = False

    def assert_not_dispatched(self, said):
        self.assertEqual(self.allocate(self.ready()), 2)
        self.assertIn(said, self.printed)
        self.assertIn("No request was made", self.printed)
        self.assertEqual(self.calls, [])
        self.assertEqual(self.results().count("section_s_colab_start"), 0)
        self.assertEqual(self.state(), ["built"])

    def test_without_a_proof_on_record_nothing_is_requested(self):
        self.assert_not_dispatched("not proven live on this route")
        self.assertIn("none is on record", self.printed)
        self.assertIn("stop-and-reconcile rule stands", self.printed)
        options = set(re.findall(r'add_argument\("(--[a-z-]+)"', DRIVER.read_text()))   # and no option stands for it
        self.assertEqual(options, {"--root", "--job", "--observe-only", "--allocate-only", "--execute", "--stop",
                                   "--reconcile", "--second-line", "--qualify-reserve", "--qualify-run",
                                   "--dispatcher", "--out", "--rates", "--public-api"})

    def test_a_proof_for_another_route_sdk_client_or_watchdog_does_not_count(self):
        others = {"route": {**self.reader, "route": "public"}, "sdk": {**self.reader, "sdk_sha256": "9" * 64},
                  "sdk version": {**self.reader, "sdk_version": "0.0.2"},
                  "client": {**self.reader, "client_sha256": "8" * 64}}
        for number, (what, reader) in enumerate(others.items()):
            self.prove(self.proof_body(reader=reader, job=f"qual-{number}"), job=f"qual-{number}")
        self.prove(self.proof_body(watchdog="7" * 64, job="qual-wd"), job="qual-wd")
        self.assert_not_dispatched("not proven live on this route")
        self.assertIn("another reader", self.printed)
        self.assertIn("another watchdog source", self.printed)

    def test_a_proof_that_does_not_show_the_end_or_was_changed_does_not_count(self):
        end = datetime.fromisoformat(self.proof_body()["end_at"])
        bad = {
            "driver stopped it": {"driver_stop_commands": 1},
            "not armed": {"armed": {**self.proof_body()["armed"], "alive": False}},
            "no address": {"armed": {**self.proof_body()["armed"], "address_present": False}},
            "still listed": {"after": job_fixture.ak_guarded(self.reader, (end + timedelta(seconds=40)).isoformat(),
                                                             [job_fixture.AK_ENDPOINT])},
            "read before the end": {"after": job_fixture.ak_guarded(self.reader,
                                                                    (end - timedelta(seconds=1)).isoformat())},
            "read far too late": {"after": job_fixture.ak_guarded(self.reader,
                                                                  (end + timedelta(hours=2)).isoformat())},
            "never counted": {"control": job_fixture.ak_guarded(self.reader,
                                                                (end - timedelta(seconds=60)).isoformat())},
            "wrong result": {"result": "OK"}}
        for number, (what, change) in enumerate(bad.items()):
            with self.subTest(what=what):
                body = self.proof_body(job=f"qual-{number}", **change)
                with self.assertRaises(ValueError):
                    jobs._colab_watchdog_proof_check(body)
                with self.assertRaises(ValueError):       # the library's writer refuses it too
                    jobs.write_colab_qualification_file(Record.load(self.root), f"qual-{number}", "proof", body)
                self.prove(body, job=f"qual-{number}")     # even forced onto the record it is not a proof
        path = self.prove(job="qual-good")
        path.write_text(path.read_text().replace('"driver_stop_commands": 0', '"driver_stop_commands":  0'))
        self.assert_not_dispatched("not proven live on this route")
        self.assertIn("changed after it was recorded", self.printed)

    def test_sre_14_the_api_route_is_part_of_the_reader_and_a_proof_on_the_other_route_does_not_count(self):
        self.prove()                                          # proven on the tunnel route
        self.client.use_public_api = True                     # ... and this run would read the public route
        self.assertEqual(self.drv.reader_identity(self.mod, self.client)["route"], "public")
        self.assert_not_dispatched("not proven live on this route")
        self.assertIn("another reader", self.printed)
        self.client.use_public_api = False
        self.assertEqual(self.allocate(self.ready()), 0)
        self.assertEqual({d["reader"]["route"] for d in self.details("section_s_allocation_reader")}, {"tunnel"})
        self.assertEqual(self.details("section_s_runtime_identity")[0]["guarded"]["reader"]["route"], "tunnel")

    def test_with_the_matching_proof_on_record_the_allocation_goes_ahead(self):
        self.prove()
        self.assertEqual(self.allocate(self.ready()), 0)
        self.assertEqual(self.state(), ["attempt_started"])


class ListingAndVoidTests(AllocationCase):
    """The listing is evidence only when it can be read, and its empty readings only once the same reader has counted
    a runtime that exists (owner section AK). Until then six refusals leave the void pending."""

    # ---- an empty HTTP 200
    def test_an_empty_http_200_before_the_start_asks_for_nothing(self):
        self.client.script = ["empty-200"]
        self.assertEqual(self.allocate(self.ready()), 2)
        self.assertIn("STATE NOT_STARTED_LISTING_UNREADABLE", self.printed)
        self.assertEqual(self.calls, [])
        self.assertEqual([r for r in self.results() if r.startswith("section_s_") and r != "section_s_run"], [])
        self.assertEqual(self.allocate(self.ready()), 0)                  # nothing was consumed: it can be run again

    def test_an_empty_http_200_after_a_refused_request_stops_as_unknown(self):
        self.client.script = [None, None, "empty-200"]
        self.assertEqual(self.allocate(self.refusal(), self.ready()), 2)
        self.assertEqual(self.verbs(), ["new"])
        self.assertEqual(self.details("section_s_allocation_attempt")[0]["outcome"], "UNKNOWN")
        self.assert_open_and_refusing("ALLOCATION_UNKNOWN")

    def test_an_empty_http_200_at_the_closing_reading_writes_no_outcome(self):
        self.client.script = [None] * 8 + ["empty-200"]
        self.assertEqual(self.allocate(*[self.refusal() for _ in range(6)]), 2)
        self.assertFalse(self.outcome_file().exists())
        self.assertFalse(self.runtime()["refused_closed"])
        self.assert_open_and_refusing("ALLOCATION_NOT_CLOSED")

    # ---- the reader's records (the withdrawn no-void provision is gone)
    def test_the_readers_identity_is_recorded_at_the_start_and_at_the_close(self):
        # CHANGED for owner section AK (was: "the provision is written once before the first request"). The no-void
        # provision is withdrawn; what is written before the first request is WHO reads the listing (SRE-14).
        self.assertEqual(self.allocate(*[self.refusal() for _ in range(6)]), 2)
        readers = self.details("section_s_allocation_reader")
        self.assertEqual([d["phase"] for d in readers], ["start", "close"])
        for detail in readers:
            self.assertEqual(detail["reader"], self.reader)
            self.assertEqual(detail["driver_sha256"], sha(DRIVER.read_bytes()))
            self.assertEqual(detail["watchdog_sha256"], self.drv.WATCHDOG_SHA256)
        order = self.results()
        self.assertLess(order.index("section_s_allocation_reader"), order.index("section_s_colab_start"))
        self.assertFalse(hasattr(jobs, "record_section_s_no_void_provision"))
        self.assertFalse(hasattr(jobs, "SECTION_S_NO_VOID"))

    def test_six_refusals_without_a_control_leave_the_void_pending_and_the_reservation_open(self):
        # CHANGED for owner section AK (was: "six refusals hold the run and the void is closed for good"). The void
        # is not closed for good: it is PENDING until this reader's positive control is on record.
        self.assertEqual(self.allocate(*[self.refusal() for _ in range(6)]), 2)
        before = json.loads((self.root / "record.json").read_bytes())["events"]
        with self.assertRaisesRegex(ValueError, "void is PENDING: no positive control of this allocation's reader"):
            self.void()
        self.assertEqual(json.loads((self.root / "record.json").read_bytes())["events"], before)
        self.assertEqual(self.state(), ["built"])
        self.assertEqual(self.reservation()["state"], "reserved")
        status = jobs.section_s_status(Record.load(self.root), ledger=self.ledger)
        self.assertEqual(status["state"], "HOLD")
        self.assertIn("void is PENDING", status["message"])
        with self.assertRaises(ValueError):
            self.case.build("section-s-fallback", route="runpod")
        self.assert_nothing_private()

    def test_the_same_evidence_voids_only_with_the_readers_control_on_record(self):
        # CHANGED for owner section AK (was: "the same evidence voids a run that carries no provision"): six
        # refusals void a run only as conclusive refusals, with the reader's records and its positive control.
        ref = self.case.outcome(self.built, conclusive=False)
        with self.assertRaisesRegex(ValueError, "void is PENDING: the reader of this allocation"):
            jobs.record_section_s_void(Record.load(self.root), self.job, "fixture-dispatcher", ref, ledger=self.ledger)
        job_fixture.ak_conclusive(Record.load(self.root), self.job)
        jobs.record_section_s_void(Record.load(self.root), self.job, "fixture-dispatcher", ref, ledger=self.ledger)
        self.assertEqual(self.state(), ["void"])

    def test_the_readers_record_is_only_for_the_single_built_colab_run(self):
        # CHANGED for owner section AK (was: "the provision is only for the single built Colab run").
        record = Record.load(self.root)
        with self.assertRaises(ValueError):
            jobs.record_section_s_allocation_reader(record, "another-job", "start", self.reader, "d" * 64, "e" * 64)
        with self.assertRaises(ValueError):
            jobs.record_section_s_allocation_reader(record, self.job, "middle", self.reader, "d" * 64, "e" * 64)
        with self.assertRaises(ValueError):
            jobs.record_section_s_allocation_reader(record, self.job, "start", {**self.reader, "route": "x"},
                                                    "d" * 64, "e" * 64)
        jobs.record_section_s_allocation_reader(record, self.job, "start", self.reader, "d" * 64, "e" * 64)
        jobs.record_section_s_allocation_reader(record, self.job, "start", self.reader, "d" * 64, "e" * 64)
        self.assertEqual(len(self.details("section_s_allocation_reader")), 1)   # found again before any request
        with self.assertRaises(ValueError):                                      # ... but never by another reader
            jobs.record_section_s_allocation_reader(Record.load(self.root), self.job, "start",
                                                    {**self.reader, "route": "public"}, "d" * 64, "e" * 64)

    # ---- identity (was: the first allocation as the positive control, by count)
    def test_the_allocation_is_identified_by_its_endpoint_hash_and_that_is_the_readers_control(self):
        # CHANGED for owner section AK (was: "the first allocation is read once as the positive control", by a count
        # of exactly one). A runtime is identified by its endpoint hash, never counted.
        self.allocated()
        identity = self.details("section_s_runtime_identity")[0]
        self.assertEqual(identity["guarded"]["endpoint_sha256s"], [sha(ENDPOINT.encode())])
        controls = jobs.section_s_reader_controls(Record.load(self.root))
        self.assertEqual([c["reader"] for c in controls if c["job_id"] == self.job], [self.reader])
        self.assertNotIn(ENDPOINT, (self.root / "record.json").read_text())

    def test_a_runtime_that_is_not_identified_means_no_generation_and_releases_nothing(self):
        # CHANGED for owner section AK (was: "a control that is not exactly one runtime is not observed and releases
        # nothing", where the run WENT ON). Unconditional continuation is rejected: no generation.
        self.listed_when_allocated = []
        self.assertEqual(self.allocate(self.ready()), 2)
        self.assertIn("STATE IDENTITY_UNCONFIRMED", self.printed)
        self.assertIn("No generation", self.printed)
        self.assertEqual(self.stops(), [])
        self.assertEqual(self.state(), ["built"])
        self.assert_open_and_refusing("IDENTITY_UNCONFIRMED")

    def test_the_identity_is_never_read_twice(self):
        # CHANGED for owner section AK (was: "the control is never read twice").
        self.allocated()
        requests = self.client.requests
        self.assertEqual(self.allocate(), 2)                              # already started: nothing is read again
        self.assertEqual(len(self.details("section_s_runtime_identity")), 1)
        self.assertEqual(self.client.requests, requests)

    # ---- after the stop
    def test_the_listing_after_the_stop_is_recorded_and_confirms_only_after_a_positive_control(self):
        self.allocated()
        self.assertEqual(self.step("--stop"), 0)
        self.assertEqual(self.stops(), [["colab", "stop", "-s", ENDPOINT]])
        stop = self.details("section_s_colab_stop")[0]
        self.assertEqual((stop["endpoint_sha256"], stop["exit_code"]), (sha(ENDPOINT.encode()), 0))
        termination = self.details("section_s_runtime_termination")[0]
        self.assertEqual((termination["confirmed"], termination["via"]), (True, "stop"))
        self.assertEqual(termination["guarded"]["endpoint_sha256s"], [])
        self.assertIsNotNone(self.runtime()["terminated"])
        self.assertFalse(self.runtime()["live"])
        self.assert_nothing_private()

    def test_without_a_positive_control_an_empty_listing_after_the_stop_is_not_evidence(self):
        self.allocated()
        other = {**self.reader, "route": "public"}                        # a reader with no control on record
        empty = job_fixture.ak_guarded(other, self.now.isoformat())
        with self.assertRaisesRegex(ValueError, "no positive control of this reader"):
            jobs.record_section_s_termination(Record.load(self.root), self.job, guarded=empty, via="reconcile")
        unreadable = {**job_fixture.ak_guarded(self.reader, self.now.isoformat()), "endpoint_sha256s": ["x"]}
        with self.assertRaises(ValueError):
            jobs.record_section_s_termination(Record.load(self.root), self.job, guarded=unreadable, via="reconcile")
        still = job_fixture.ak_guarded(self.reader, self.now.isoformat(), [sha(ENDPOINT.encode())])
        with self.assertRaisesRegex(ValueError, "still listed"):
            jobs.record_section_s_termination(Record.load(self.root), self.job, guarded=still, via="reconcile")
        self.assertEqual(self.details("section_s_runtime_termination"), [])
        # a termination event without its evidence establishes nothing
        Record.load(self.root).event("job", "section_s_runtime_termination", {
            "job_id": self.job, "authority_sha256": jobs._SECTION_S_AUTHORITY, "confirmed": True, "guarded": empty})
        self.assertIsNone(self.runtime()["terminated"])

    def test_a_runtime_still_listed_after_the_stop_fails_the_step(self):
        self.allocated()
        self.stop_clears_listing = False
        self.assertEqual(self.step("--stop"), 2)
        self.assertIn("STATE STOP_UNCONFIRMED", self.printed)
        self.assertIn("still listed", self.printed)
        self.assertEqual(len(self.stops()), 1)                            # one stop command, never a loop of them
        self.assert_open_and_refusing("STOP_UNCONFIRMED")

    def test_a_listing_that_cannot_be_read_after_the_stop_leaves_the_state_unresolved(self):
        # CHANGED for owner section AK (was: "a listing that cannot be made after the stop never breaks the stop",
        # which then returned success on exit 0). An exit code is not evidence of termination.
        self.allocated()
        self.client.script = [None] + ["fail"] * 5
        self.assertEqual(self.step("--stop"), 2)
        self.assertIn("STATE STOP_UNCONFIRMED", self.printed)
        self.assertIn("could not be read", self.printed)
        self.assertEqual(self.details("section_s_colab_stop")[0]["exit_code"], 0)
        self.assert_open_and_refusing("STOP_UNCONFIRMED")
        # bounded read-only recovery: one later readable listing without the endpoint establishes it
        self.assertEqual(self.step("--reconcile"), 0)
        self.assertEqual(self.runtime()["unresolved"], [])
        self.assertEqual(self.details("section_s_runtime_termination")[0]["via"], "reconcile")
        self.assertEqual(len(self.stops()), 1)                            # reconcile never stops anything


class ExecuteTests(AllocationCase):
    def test_execution_cannot_begin_without_the_start_mark(self):
        self.stage()
        self.assertEqual(self.execute(), 2)
        self.assertIn("nothing was executed", self.printed)
        self.assertEqual(self.calls, [])
        self.assertEqual(self.results().count("section_s_colab_exec_begin"), 0)

    def test_a_mark_without_allocation_evidence_opens_nothing(self):
        with self.assertRaises(ValueError):
            jobs.mark_section_s_colab_started(Record.load(self.root), self.job, "fixture-dispatcher", now=self.now)
        jobs.mark_section_s_attempt_started(Record.load(self.root), self.job, "fixture-dispatcher")
        self.stage()
        self.assertEqual(self.execute(), 2)
        self.assertEqual(self.calls, [])

    def test_marked_then_staged_then_executed_once_and_always_stopped(self):
        self.allocated()
        self.stage()
        self.assertEqual(self.execute(), 0, self.printed)
        self.assertEqual(self.verbs(), ["exec", "stop"])
        target = self.out / f"{self.job}.colab.py"
        self.assertEqual(self.calls[0][0], ["colab", "exec", "-s", self.job, "-f", str(target), "--timeout", "0"])
        self.assertEqual(self.calls[0][3], ["attempt_started"], "the mark was not on record when execution began")
        self.assertEqual(self.calls[1][0], ["colab", "stop", "-s", ENDPOINT])     # by endpoint, never by name
        self.assertIn("section_s_colab_exec_begin", self.exec_seen["events"])
        self.assertNotIn("section_s_colab_exec_end", self.exec_seen["events"])
        self.assertEqual(self.exec_seen["file_mode"], 0o600)
        self.assertIn(f"JOB_ID = {self.job!r}", self.exec_seen["file_text"])
        # the driver gives up on the exec only after the watchdog's end time
        end = self.arms[0]
        self.assertGreater(self.calls[0][1]["timeout"], end - self.calls[0][2].timestamp())
        self.assertFalse(target.exists(), "the cell file with its signed links outlived the run")
        order = [r for r in self.results() if r in ("section_s_colab_exec_begin", "section_s_colab_exec_end",
                                                    "section_s_colab_stop", "section_s_runtime_termination")]
        self.assertEqual(order, ["section_s_colab_exec_begin", "section_s_colab_exec_end", "section_s_colab_stop",
                                 "section_s_runtime_termination"])
        self.assertEqual(self.details("section_s_colab_exec_end")[0]["exit_code"], 0)
        self.assertEqual(self.details("section_s_colab_stop")[0]["reason"], "after execution")
        self.assert_nothing_private()
        self.assertEqual(self.state(), ["attempt_started"])            # settling and import are other commands
        self.assertEqual(self.runtime()["unresolved"], [])
        jobs.section_s_settle_check(Record.load(self.root), self.ledger, self.job, 3.5)   # terminated: may settle
        # never a second execution
        self.assertEqual(self.execute(), 2)
        self.assertEqual(self.verbs(), ["exec", "stop"])

    def test_the_session_is_stopped_when_execution_fails_times_out_or_breaks(self):
        for answer in (Done(1), subprocess.TimeoutExpired("colab", 1), RuntimeError("broken " + LEAK)):
            with self.subTest(answer=type(answer).__name__):
                case = type(self)("test_execution_cannot_begin_without_the_start_mark")
                case.setUp()
                self.addCleanup(case.doCleanups)
                case.allocated()
                case.stage()
                case.exec_answer = answer
                self.assertEqual(case.execute(), 2)
                self.assertEqual(case.verbs(), ["exec", "stop"])
                self.assertEqual(case.stops(), [["colab", "stop", "-s", ENDPOINT]])
                self.assertIsNotNone(case.runtime()["terminated"])
                end = case.details("section_s_colab_exec_end")[0]
                self.assertEqual(end["timed_out"], isinstance(answer, subprocess.TimeoutExpired))
                case.assert_nothing_private()

    def test_a_stop_that_is_not_confirmed_is_said_and_fails_the_step(self):
        self.allocated()
        self.stage()
        self.stop_answer = Done(1, "", "not found " + LEAK)
        self.assertEqual(self.execute(), 2)
        self.assertIn("STATE STOP_UNCONFIRMED", self.printed)
        self.assertIn("An exit code is not evidence", self.printed)
        self.assertEqual(self.runtime()["unresolved"], ["STOP_UNCONFIRMED"])
        self.assertEqual(self.reservation()["state"], "reserved")
        self.assert_nothing_private()

    def test_a_refusal_before_execution_begins_keeps_the_session_and_can_be_repeated(self):
        self.allocated()
        self.assertEqual(self.execute(), 3)                               # not staged
        self.assertIn("still allocated", self.printed)
        self.assertIn("watchdog's end time stands", self.printed)
        self.assertEqual(self.calls, [])
        self.assertEqual(self.results().count("section_s_colab_exec_begin"), 0)
        self.stage()
        self.assertEqual(self.execute(), 0)
        self.assertEqual(self.verbs(), ["exec", "stop"])

    def test_another_dispatcher_executes_nothing(self):
        self.allocated()
        self.stage()
        self.assertEqual(self.execute(dispatcher="somebody-else"), 2)
        self.assertIn("dispatcher differs", self.printed)
        self.assertEqual(self.job_execs(), [])
        self.assertEqual(self.results().count("section_s_colab_exec_begin"), 0)

    def test_stop_alone_needs_a_confirmed_allocation_of_this_job(self):
        self.assertEqual(self.step("--stop"), 2)
        self.assertIn("no stop command was run", self.printed)
        self.assertEqual(self.calls, [])

    def test_no_execution_once_too_little_time_is_left_before_the_watchdogs_end(self):
        self.allocated()
        self.stage()
        self.sleep(900)                                                   # the pre-generation allowance is used up
        self.assertEqual(self.execute(), 2)
        self.assertIn("are left before the watchdog's end time", self.printed)
        self.assertEqual(self.job_execs(), [])
        with self.assertRaises(ValueError):                               # staging refuses too once the end passed
            jobs.section_s_colab_ready(Record.load(self.root), self.job,
                                       now=self.now + timedelta(seconds=3600))


class SecondLineTests(AllocationCase):
    def test_it_stops_the_identified_endpoint_after_the_end_time_when_no_termination_is_on_record(self):
        self.allocated()
        started = self.now
        self.assertEqual(self.step("--second-line"), 0)
        self.assertEqual(self.stops(), [["colab", "stop", "-s", ENDPOINT]])
        fired = self.calls[0][2]
        self.assertGreaterEqual(fired.timestamp(), self.arms[0] + self.drv.SECOND_LINE_GRACE_S)
        self.assertGreater(fired, started)
        self.assertEqual(self.details("section_s_colab_stop")[0]["reason"], "second line at the end time")
        self.assertIsNotNone(self.runtime()["terminated"])

    def test_it_runs_no_stop_when_the_watchdog_already_ended_the_runtime(self):
        self.allocated()
        end = self.arms[0]
        self.client.on_request = lambda client: client.items.clear() if self.now.timestamp() >= end else None
        self.assertEqual(self.step("--second-line"), 0)
        self.assertEqual(self.stops(), [])
        self.assertEqual(self.details("section_s_runtime_termination")[0]["via"], "watchdog")

    def test_it_ends_by_itself_after_six_refusals_an_unknown_answer_or_no_start(self):
        self.assertEqual(self.step("--second-line"), 0)                   # no start appeared in its waiting time
        self.assertEqual(self.calls, [])
        self.assertEqual(self.allocate(Done(1, "", "Traceback (most recent call last):\n")), 2)
        self.calls.clear()
        self.assertEqual(self.step("--second-line"), 0)
        self.assertEqual(self.calls, [])                                  # nothing identified: nothing stopped

    def test_it_is_started_detached_before_the_first_request(self):
        source = DRIVER.read_text()
        spawn = source[source.index("def _spawn_second_line"):source.index("MODES = ")]
        self.assertIn("start_new_session=True", spawn)
        self.assertIn('"--second-line"', spawn)
        allocate = source[source.index("def allocate(ctx"):source.index("def _monitored_exec")]
        self.assertLess(allocate.index("ctx.spawn()"), allocate.index("ctx.mod.main("))


class GateAndSettlementTests(AllocationCase):
    """Owner section AK, "Before generation, require": each prerequisite, driven through the driver itself."""

    def test_each_wrong_fact_of_the_watchdogs_receipt_means_no_generation_and_a_verified_stop(self):
        cases = {"the 40 GB card": ({"gpu_memory_mib": 40960}, "80 GB card"),
                 "card memory not read": ({"gpu_memory_mib": None}, "80 GB card"),
                 "the end time moved later": ({"end_epoch": 4102444800.0}, "end time is not the allocation request"),
                 "the runtime's clock is off": ({"runtime_now": 0.0}, "clock differs"),
                 "the watchdog is not alive": ({"alive": False}, "no receipt of a live detached process"),
                 "another watchdog source": ({"watchdog_sha256": "7" * 64}, "not proven live on this route")}
        for name, (receipt, said) in cases.items():
            with self.subTest(case=name):
                case = type(self)("test_a_reservation_that_does_not_cover_the_lifetime_asks_for_nothing")
                case.setUp()
                self.addCleanup(case.doCleanups)
                case.receipt = receipt
                self.assertEqual(case.allocate(case.ready()), 2)
                self.assertIn("NO GENERATION", case.printed)
                self.assertIn(said, case.printed)
                self.assertEqual((case.state(), case.job_execs()), (["built"], []))
                self.assertEqual(case.stops(), [["colab", "stop", "-s", ENDPOINT]])
                self.assertIsNotNone(case.runtime()["terminated"])
                case.stage()
                self.assertEqual(case.execute(), 2)                       # and nothing later opens it
                self.assertEqual(case.job_execs(), [])
                # what the existing void covers here: nothing. The run was allocated, so it is not voidable
                with self.assertRaisesRegex(ValueError, "void refused: a runtime of this run was allocated"):
                    jobs.record_section_s_void(Record.load(case.root), case.job, "fixture-dispatcher",
                                               {"path": "jobs/x.json", "sha256": "0" * 64}, ledger=case.ledger)
                self.assertEqual(case.reservation()["state"], "reserved")
                with self.assertRaises(ValueError):                       # and no second build either
                    case.case.build("section-s-second")
                case.assert_nothing_private()

    def test_a_reservation_that_does_not_cover_the_lifetime_asks_for_nothing(self):
        rows = self.ledger._load()
        for row in rows:
            if row["job_id"] == self.job:
                row["units"] = row["forecast_units"] = 0.2             # the old job-formula figure
        self.ledger.path.write_text(json.dumps(rows))
        self.assertEqual(self.allocate(self.ready()), 2)
        self.assertIn("No request was made", self.printed)
        self.assertEqual(self.calls, [])
        self.assertEqual(self.results().count("section_s_colab_start"), 0)

    def test_settlement_needs_the_termination_and_never_passes_the_reservation(self):
        self.allocated()
        check = lambda units: jobs.section_s_settle_check(Record.load(self.root), self.ledger, self.job, units)
        with self.assertRaisesRegex(ValueError, "allocated and no termination is on record"):
            check(1.0)                                                    # live: nothing settles
        self.assertEqual(self.step("--stop"), 0)
        reserved = self.reservation()["forecast_units"]
        check(1.0)
        check(reserved)
        for units, said in ((reserved + 0.001, "above the reservation"), (0, "0 CU contradicts the recorded GPU"),
                            (-1, "plain number"), (float("nan"), "plain number"), ("1", "plain number"),
                            (True, "plain number")):
            with self.subTest(units=units), self.assertRaisesRegex(ValueError, said):
                check(units)
        self.assertEqual(self.reservation()["state"], "reserved")        # the check itself settles nothing

    def test_reconcile_is_read_only_and_never_stops_or_requests_anything(self):
        self.allocated()
        requests = self.client.requests
        self.assertEqual(self.step("--reconcile"), 2)                     # still listed: nothing to record
        self.assertEqual((self.calls, self.client.requests), ([], requests + 1))
        self.assertTrue(self.runtime()["live"])
        self.client.script = ["fail"]
        self.assertEqual(self.step("--reconcile"), 2)
        self.assertIn("STATE LISTING_UNREADABLE", self.printed)
        self.assertEqual(self.calls, [])
        self.client.items = []                                            # the watchdog ended it meanwhile
        self.assertEqual(self.step("--reconcile"), 0)
        self.assertEqual(self.calls, [])
        self.assertEqual(self.details("section_s_runtime_termination")[0]["via"], "reconcile")
        self.assertFalse(self.runtime()["live"])
        for extra in (("--dispatcher", "x"), ("--out", "y")):
            self.assertEqual(self.step("--reconcile", *extra), 2)


class AKFailurePathTests(AllocationCase, LocalServerCase):
    """The fourteen offline failure-path tests of the independent engineering re-check (owner section AK: "Have the
    independent reviewer challenge and verify these failure paths using offline tests before relying on them")."""

    def fresh(self):
        case = type(self)("test_02_allocation_request_times_out_is_unresolved_and_no_second_request")
        case.setUp()
        self.addCleanup(case.doCleanups)
        return case

    def test_01_allocation_answer_unknown_is_unresolved_with_the_reservation_open_and_close_void_fallback_refuse(self):
        backend = "[colab] Backend returned HTTP {} while allocating A100.\n"
        answers = {"502": Done(1, "", backend.format(502)), "504": Done(1, "", backend.format(504)),
                   "412": Done(1, "", backend.format(412)),
                   "traceback": Done(1, "", "Traceback (most recent call last):\n  RuntimeError: " + LEAK + "\n"),
                   "READY beside an error": Done(0, READY, backend.format(503))}
        for name, answer in answers.items():
            with self.subTest(answer=name):
                case = self.fresh()
                self.assertEqual(case.allocate(answer, case.ready()), 2)
                self.assertEqual(case.verbs(), ["new"])                   # no second request
                self.assertEqual(case.details("section_s_allocation_attempt")[0]["outcome"], "UNKNOWN")
                self.assertEqual(case.state(), ["built"])
                self.assertIn("STATE ALLOCATION_UNKNOWN", case.printed)
                case.assert_open_and_refusing("ALLOCATION_UNKNOWN")
                case.assert_nothing_private()

    def test_02_allocation_request_times_out_is_unresolved_and_no_second_request(self):
        self.assertEqual(self.allocate(subprocess.TimeoutExpired("colab", 900), self.ready()), 2)
        self.assertEqual(self.verbs(), ["new"])
        self.assertEqual(len(self.answers), 1)                            # the queued READY was never asked for
        self.assertEqual(self.details("section_s_allocation_attempt")[0]["outcome"], "UNKNOWN")
        self.assert_open_and_refusing("ALLOCATION_UNKNOWN")
        self.assertEqual(self.allocate(self.ready()), 2)                  # and never on a later call either
        self.assertEqual(self.verbs(), ["new"])

    def test_03_listing_unreadable_at_each_point_has_its_own_named_state_and_never_reads_as_empty(self):
        with self.subTest(point="before the start"):
            case = self.fresh()
            case.client.script = ["fail"]
            self.assertEqual(case.allocate(case.ready()), 2)
            self.assertIn("STATE NOT_STARTED_LISTING_UNREADABLE", case.printed)
            self.assertEqual((case.calls, case.runtime()["started"]), ([], False))
        with self.subTest(point="after each refusal"):
            for refusals in range(1, 7):
                case = self.fresh()
                case.client.script = [None, None] + [None] * (refusals - 1) + ["fail"]
                self.assertEqual(case.allocate(*[case.refusal() for _ in range(6)]), 2)
                outcomes = [d["outcome"] for d in case.details("section_s_allocation_attempt")]
                self.assertEqual(outcomes, ["NO_GPU_CONFIRMED"] * (refusals - 1) + ["UNKNOWN"])
                self.assertEqual(case.runtime()["unresolved"], ["ALLOCATION_UNKNOWN"])
                self.assertIn("STATE ALLOCATION_UNKNOWN", case.printed)
        with self.subTest(point="at the close"):
            case = self.fresh()
            case.client.script = [None] * 8 + ["fail"]
            self.assertEqual(case.allocate(*[case.refusal() for _ in range(6)]), 2)
            self.assertEqual(case.details("section_s_allocation_close")[0]["assignments_empty"], False)
            self.assertFalse(case.outcome_file().exists())
            self.assertEqual(case.runtime()["unresolved"], ["ALLOCATION_NOT_CLOSED"])
            self.assertIn("STATE ALLOCATION_NOT_CLOSED", case.printed)
        with self.subTest(point="at the identity check"):
            case = self.fresh()
            case.client.script = [None, None] + ["fail"] * 5
            self.assertEqual(case.allocate(case.ready()), 2)
            self.assertIn("STATE IDENTITY_UNCONFIRMED", case.printed)
            self.assertIn("could not be read", case.printed)
            identity = case.details("section_s_runtime_identity")[0]
            self.assertEqual((identity["readable"], identity["matched"]), (False, False))
            self.assertEqual(case.client.requests, 1 + 1 + 5)             # bounded: five readings, no more
            self.assertEqual(case.drv.RECOVERY_READINGS, 5)
            self.assertEqual((case.stops(), case.state()), ([], ["built"]))
            self.assertEqual(case.runtime()["unresolved"], ["IDENTITY_UNCONFIRMED"])
        with self.subTest(point="during generation"):
            case = self.fresh()
            case.allocated()
            case.stage()
            release = threading.Event()
            seen = []

            def unreadable(client):
                seen.append(1)
                if len(seen) > 5:
                    client.script, client.on_request = [], None
                    release.set()
            case.exec_hook = lambda: (setattr(case.client, "script", ["fail"] * 5),
                                      setattr(case.client, "on_request", unreadable), release.wait(20))
            with patch.object(case.drv, "MONITOR_GAP_S", 0.05), patch.object(case.drv, "RECOVERY_GAP_S", 0.01):
                self.assertEqual(case.execute(), 0, case.printed)
            self.assertIn("STATE MONITORING_LOST", case.printed)
            self.assertIn("The work is not killed", case.printed)
            self.assertEqual([d["cause"] for d in case.details("section_s_unresolved")], ["MONITORING_LOST"])
            self.assertEqual(len(case.job_execs()), 1)                    # the one execution ran to its end
            self.assertEqual(case.stops(), [["colab", "stop", "-s", ENDPOINT]])
            self.assertEqual(case.runtime()["unresolved"], [])            # cleared only by the verified termination
            self.assertIsNotNone(case.runtime()["terminated"])
        with self.subTest(point="after the stop"):
            case = self.fresh()
            case.allocated()
            case.client.script = [None] + ["fail"] * 5
            self.assertEqual(case.step("--stop"), 2)
            self.assertIn("STATE STOP_UNCONFIRMED", case.printed)
            self.assertEqual(case.details("section_s_runtime_termination"), [])
            self.assertEqual(case.runtime()["unresolved"], ["STOP_UNCONFIRMED"])
            self.assertEqual(case.reservation()["state"], "reserved")

    def test_04_two_runtimes_listed_after_ready_means_no_generation_and_only_the_matching_endpoint_is_stopped(self):
        self.listed_when_allocated = [OTHER, ENDPOINT]
        self.assertEqual(self.allocate(self.ready()), 2)
        identity = self.details("section_s_runtime_identity")[0]
        self.assertEqual((identity["matched"], identity["sole"], identity["others"]), (True, False, 1))
        self.assertIn("NO GENERATION", self.printed)
        self.assertIn("uniquely attributable", self.printed)
        self.assertEqual(self.stops(), [["colab", "stop", "-s", ENDPOINT]])
        self.assertEqual(self.client.items, [OTHER])                      # the other runtime was never touched
        self.assertEqual((self.job_execs(), self.state()), ([], ["built"]))
        self.assertIsNotNone(self.runtime()["terminated"])
        self.stage()
        self.assertEqual(self.execute(), 2)
        self.assertEqual(self.job_execs(), [])
        self.assert_nothing_private()

    def test_05_no_runtime_or_only_anothers_means_no_generation_nothing_stopped_and_unresolved(self):
        for name, listing, local in (("no runtime", [], ENDPOINT), ("only another's", [OTHER], ENDPOINT),
                                     ("another's and no local entry", [OTHER], None)):
            with self.subTest(case=name):
                case = self.fresh()
                case.listed_when_allocated, case.local_endpoint = listing, local
                self.assertEqual(case.allocate(case.ready()), 2)
                self.assertIn("STATE IDENTITY_UNCONFIRMED", case.printed)
                self.assertIn("NOTHING was stopped", case.printed)
                self.assertEqual((case.stops(), case.job_execs(), case.state()), ([], [], ["built"]))
                self.assertEqual(case.client.items, listing)
                case.assert_open_and_refusing("IDENTITY_UNCONFIRMED")
                self.assertEqual(case.step("--stop"), 2)                  # and --stop will not stop it either
                self.assertEqual(case.stops(), [])

    def test_06_driver_killed_at_each_point_and_after_arming_the_watchdog_still_fires_in_a_real_separate_process(self):
        # (a) the real thing: the process that armed the watchdog is gone; the watchdog fires at its time
        server = self.server()
        receipt, directory, end, done = self.arm(self.drv, 1.5, server)
        self.assertEqual(done.returncode, 0)                              # the arming process has ended: "killed"
        self.assertTrue(receipt["alive"])
        self.assertNotEqual(receipt["pid"], os.getpid())
        self.assertTrue(self.wait_for(lambda: server.seen), "the watchdog did not fire")
        self.assertGreaterEqual(server.seen[0][2], end - 0.05)
        self.assertEqual(server.seen[0][:2], ("POST", "/unassign"))
        # (b) what the record says when the driver dies at each point, and that nothing is asked for twice
        with self.subTest(point="before arming"):
            case = self.fresh()
            with patch.object(case.drv, "after_allocation", side_effect=KeyboardInterrupt), \
                    self.assertRaises(KeyboardInterrupt):
                case.allocate(case.ready())
            state = case.runtime()
            self.assertTrue(state["live"])
            self.assertIsNone(state["armed"])
            status = jobs.section_s_status(Record.load(case.root), ledger=case.ledger)
            self.assertIn("NO watchdog is armed", status["message"])
            for refused in (lambda: jobs.mark_section_s_closed(Record.load(case.root), case.job),
                            lambda: case.case.build("section-s-second")):
                with self.assertRaises(ValueError):
                    refused()
            case.calls.clear()
            # CHANGED at the fourth check (was: the resume armed, identified and marked, exit 0). A later run never
            # makes the first identification: it arms nothing, identifies nothing, and the state is unresolved.
            self.assertEqual(case.allocate(), 2)
            self.assertIn("STATE RUNTIME_NEVER_IDENTIFIED", case.printed)
            self.assertEqual((case.calls, case.state()), ([], ["built"]))
            self.assertEqual(case.details("section_s_runtime_identity"), [])
        with self.subTest(point="after arming"):
            case = self.fresh()
            with patch.object(case.drv, "identify", side_effect=KeyboardInterrupt), \
                    self.assertRaises(KeyboardInterrupt):
                case.allocate(case.ready())
            self.assertEqual(len(case.details("section_s_watchdog_armed")), 1)
            self.assertEqual(case.state(), ["built"])
            case.calls.clear()
            # CHANGED at the fourth check (was: the resume identified and marked, exit 0).
            self.assertEqual(case.allocate(), 2)
            self.assertIn("STATE RUNTIME_NEVER_IDENTIFIED", case.printed)
            self.assertEqual(case.calls, [])                              # armed already: the end time is not moved
            self.assertEqual((len(case.arms), case.state()), (1, ["built"]))
            self.assertEqual(case.details("section_s_runtime_identity"), [])
        with self.subTest(point="mid-generation"):
            case = self.fresh()
            case.allocated()
            case.stage()
            # the driver dies while the job runs: the begin is on record, and no end and no stop ever are
            with patch.object(jobs, "end_section_s_colab_execution", side_effect=KeyboardInterrupt), \
                    patch.object(case.drv, "stop_and_verify", side_effect=KeyboardInterrupt), \
                    self.assertRaises(KeyboardInterrupt):
                case.execute()
            self.assertEqual(case.results().count("section_s_colab_exec_begin"), 1)
            self.assertEqual(case.results().count("section_s_colab_exec_end"), 0)
            self.assertEqual(case.stops(), [])
            self.assertTrue(case.runtime()["live"])
            self.assertEqual(case.execute(), 2)                           # never begun twice
            self.assertEqual(len(case.job_execs()), 1)
            self.assertEqual(case.step("--second-line"), 0)               # the second line ends it at the end time
            self.assertEqual(case.stops(), [["colab", "stop", "-s", ENDPOINT]])
            self.assertIsNotNone(case.runtime()["terminated"])
        with self.subTest(point="between exec and stop"):
            case = self.fresh()
            case.allocated()
            case.stage()
            with patch.object(case.drv, "stop_and_verify", side_effect=KeyboardInterrupt), \
                    self.assertRaises(KeyboardInterrupt):
                case.execute()
            self.assertEqual(case.results().count("section_s_colab_exec_end"), 1)
            self.assertEqual(case.stops(), [])
            with self.assertRaises(ValueError):                           # live: nothing settles or closes
                jobs.section_s_settle_check(Record.load(case.root), case.ledger, case.job, 1.0)
            self.assertEqual(case.step("--stop"), 0)
            self.assertEqual(case.stops(), [["colab", "stop", "-s", ENDPOINT]])
            self.assertEqual(case.runtime()["unresolved"], [])

    def test_07_kernel_killed_mid_generation_and_the_watchdog_survives_and_fires(self):
        server = self.server()
        directory = self.folder() / "wd"
        end = time.time() + 2.5
        kernel = subprocess.Popen(                                        # stands for the kernel running the job
            [sys.executable, "-u", "-c", self.drv.arm_cell(end, str(directory), 3, 0.2)
             + "\nimport time\ntime.sleep(600)\n"],
            env=self.environment(server), stdout=subprocess.PIPE, text=True, start_new_session=True)
        self.end_later(kernel.pid)
        receipt = self.drv.parse_receipt(kernel.stdout.readline())
        self.end_later(receipt["pid"])
        self.assertTrue(receipt["alive"])
        self.assertNotEqual(os.getpgid(receipt["pid"]), os.getpgid(kernel.pid))   # its own session, not the kernel's
        os.killpg(os.getpgid(kernel.pid), signal.SIGKILL)                 # the kernel and its whole group die
        kernel.wait(10)
        for sent in (signal.SIGTERM, signal.SIGHUP, signal.SIGINT):       # what a dying session sends is ignored
            os.kill(receipt["pid"], sent)
        time.sleep(0.3)
        os.kill(receipt["pid"], 0)                                        # still there
        self.assertEqual(server.seen, [])
        self.assertTrue(self.wait_for(lambda: server.seen), "the watchdog did not fire after the kernel was killed")
        self.assertGreaterEqual(server.seen[0][2], end - 0.05)
        self.assertTrue(self.wait_for(lambda: self.log(directory)[-1]["event"] == "done"))

    def test_08_watchdog_fires_with_one_picture_done_and_the_picture_is_in_the_store_incomplete_and_held(self):
        source = jobs._cell_source(jobs._TEMPLATES / "edit_cell.py.txt", section_s=True)
        # the helper runs straight after the journal line of each picture, inside the generation loop
        self.assertRegex(source, r"record_item\(item\[\"key\"\][^\n]*\n\s+section_s_partial_upload\(")
        tree = ast.parse(source)
        helper = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "section_s_partial_upload"]
        self.assertEqual(len(helper), 1)
        server = self.server()
        out = self.folder()
        (out / "f01s008-4--neighbour.png").write_bytes(b"first picture, finished")
        (out / "items.jsonl").write_text("{}\n")
        link = f"http://127.0.0.1:{server.server_address[1]}/outputs.tar?X-Amz-Signature=FIXTURESIGNATURE"
        scope = {"hashlib": hashlib, "OUT_DIR": out, "JOB_ID": self.job, "TITLE": "thakurda", "KIND": "edit",
                 "EXPECTED": ["f01s008-4--neighbour.png", "f01s008-4--kailas.png"], "INPUT_ZIP_SHA256": "a" * 64,
                 "DEADLINE_SECONDS": 149, "BOOKKEEPING": ("items.jsonl",),
                 "EXCHANGE": {"outputs": {"url": link, "headers": {"Content-Type": "application/x-tar"}}}}
        exec(compile(ast.Module(body=helper, type_ignores=[]), "section-s-partial-upload", "exec"), scope)
        printed = io.StringIO()
        with patch.dict(os.environ, {"no_proxy": "127.0.0.1", "NO_PROXY": "127.0.0.1"}), \
                contextlib.redirect_stdout(printed):
            self.assertEqual(scope["section_s_partial_upload"]("f01s008-4--neighbour.png"), 200)
        self.assertNotIn("FIXTURESIGNATURE", printed.getvalue())          # nothing of the link is printed
        self.assertNotIn("127.0.0.1", printed.getvalue())
        # ... the watchdog fires here: the runtime is gone, and this is what the store holds
        (command, path, _, body), = server.seen
        self.assertEqual(command, "PUT")
        stored = self.folder()
        with tarfile.open(fileobj=io.BytesIO(body)) as tar:
            self.assertEqual(sorted(tar.getnames()), ["f01s008-4--neighbour.png", "manifest.json"])
            tar.extractall(stored, filter="data")
        self.assertEqual((stored / "f01s008-4--neighbour.png").read_bytes(), b"first picture, finished")
        manifest = json.loads((stored / "manifest.json").read_text())
        self.assertEqual((manifest["status"], manifest["job_id"], manifest["kind"]), ("INCOMPLETE", self.job, "edit"))
        self.assertEqual(manifest["outputs"], {"f01s008-4--neighbour.png": sha(b"first picture, finished")})
        self.assertFalse((out / "manifest.json").exists())                # the job's own folder gets no manifest yet
        from eav import importer
        with self.assertRaisesRegex(importer.ImportHeld, "status is 'INCOMPLETE', not COMPLETE"):
            importer._import_notebook(Record.load(self.root), {}, self.job, "edit", {}, stored, self.folder(),
                                      section_s_expected=True)
        # with both pictures done the last cell uploads the complete set; this helper sends nothing more
        (out / "f01s008-4--kailas.png").write_bytes(b"second")
        self.assertIsNone(scope["section_s_partial_upload"]("f01s008-4--kailas.png"))
        self.assertEqual(len(server.seen), 1)
        # a failed upload never stops the job
        (out / "f01s008-4--kailas.png").unlink()
        server.codes[:] = [500]
        with patch.dict(os.environ, {"no_proxy": "127.0.0.1", "NO_PROXY": "127.0.0.1"}), \
                contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(scope["section_s_partial_upload"]("f01s008-4--neighbour.png"), 500)
            scope["EXCHANGE"]["outputs"]["url"] = "http://127.0.0.1:9/closed"
            self.assertIsNone(scope["section_s_partial_upload"]("f01s008-4--neighbour.png"))

    def test_09_watchdog_post_refused_retries_within_a_bound_and_a_missing_address_at_arming_means_no_generation(self):
        with self.subTest(case="refused twice, then accepted"):
            server = self.server([500, 503])
            _, directory, _, _ = self.arm(self.drv, 0.5, server, retries=4, gap=0.1)
            self.assertTrue(self.wait_for(lambda: self.log(directory) and self.log(directory)[-1]["event"] == "done"))
            posts = [(row["attempt"], row["status"]) for row in self.log(directory) if row["event"] == "post"]
            self.assertEqual(posts, [(1, 500), (2, 503), (3, 200)])
            self.assertEqual(len(server.seen), 3)
        with self.subTest(case="always refused"):
            server = self.server([500] * 20)
            _, directory, _, _ = self.arm(self.drv, 0.5, server, retries=3, gap=0.1)
            self.assertTrue(self.wait_for(
                lambda: self.log(directory) and self.log(directory)[-1]["event"] == "exhausted"))
            time.sleep(0.5)
            self.assertEqual(len(server.seen), 3)                         # bounded: three posts and no more
            self.assertEqual(self.log(directory)[-1], {"event": "exhausted", "attempts": 3,
                                                       "t": self.log(directory)[-1]["t"]})
        with self.subTest(case="address missing at arming, on the runtime"):
            receipt, directory, _, _ = self.arm(self.drv, 0.5, None)
            self.assertEqual((receipt["address_present"], receipt["alive"], receipt["pid"]), (False, False, None))
            self.assertFalse((directory / "armed.lock").exists())
        with self.subTest(case="address missing at arming, in the run"):
            self.receipt = {"address_present": False, "alive": False, "pid": None, "end_epoch": None}
            self.assertEqual(self.allocate(self.ready()), 2)
            self.assertIn("NO GENERATION", self.printed)
            self.assertIn("NOT armed", self.printed)
            self.assertEqual((self.job_execs(), self.state()), ([], ["built"]))
            self.assertEqual(self.stops(), [["colab", "stop", "-s", ENDPOINT]])
            self.assertIsNotNone(self.runtime()["terminated"])
        with self.subTest(case="no receipt at all"):
            case = self.fresh()
            case.arm_answer = Done(1, "", "kernel error " + LEAK)
            self.assertEqual(case.allocate(case.ready()), 2)
            self.assertEqual((case.job_execs(), case.state()), ([], ["built"]))
            self.assertEqual(case.stops(), [["colab", "stop", "-s", ENDPOINT]])

    def test_10_stop_refused_timed_out_or_exit_zero_with_the_endpoint_still_listed_is_unresolved(self):
        for name, answer, clears in (("refused", Done(1, "", "refused " + LEAK), True),
                                     ("timed out", subprocess.TimeoutExpired("colab", 120), True),
                                     ("exit 0, still listed", Done(0, "[colab] Session terminated.\n"), False)):
            with self.subTest(case=name):
                case = self.fresh()
                case.allocated()
                case.stop_answer, case.stop_clears_listing = answer, clears
                self.assertEqual(case.step("--stop"), 2)
                self.assertIn("STATE STOP_UNCONFIRMED", case.printed)
                self.assertEqual(len(case.stops()), 1)
                stop = case.details("section_s_colab_stop")[0]
                self.assertEqual(stop["timed_out"], name == "timed out")
                self.assertEqual(case.details("section_s_runtime_termination"), [])
                case.assert_open_and_refusing("STOP_UNCONFIRMED")
                case.assert_nothing_private()

    def test_11_stop_for_an_unidentified_or_different_endpoint_is_refused_and_no_stop_command_runs(self):
        with self.subTest(case="no allocation"):
            self.assertEqual(self.step("--stop"), 2)
            self.assertEqual(self.calls, [])
        with self.subTest(case="allocated, never identified"):
            case = self.fresh()
            case.listed_when_allocated = [OTHER]
            self.assertEqual(case.allocate(case.ready()), 2)
            self.assertEqual(case.step("--stop"), 2)
            # CHANGED at the third re-check: the state is named RUNTIME_NEVER_IDENTIFIED (was UNIDENTIFIED_RUNTIME)
            self.assertIn("STATE RUNTIME_NEVER_IDENTIFIED", case.printed)
            self.assertEqual((case.stops(), case.client.items), ([], [OTHER]))
        with self.subTest(case="the local entry now names another endpoint"):
            case = self.fresh()
            case.allocated()
            case.store.write_text(json.dumps({case.job: {"name": case.job, "endpoint": OTHER}}))
            case.client.items = [ENDPOINT, OTHER]
            self.assertEqual(case.step("--stop"), 2)
            self.assertIn("STATE STOP_TARGET_MISMATCH", case.printed)
            self.assertEqual((case.stops(), case.client.items), ([], [ENDPOINT, OTHER]))
            self.assertIn("STOP_TARGET_MISMATCH", case.runtime()["unresolved"])
        with self.subTest(case="the library refuses a stop record for another endpoint"):
            case = self.fresh()
            case.allocated()
            with self.assertRaises(ValueError):
                jobs.record_section_s_stop(Record.load(case.root), case.job, endpoint_sha256=sha(OTHER.encode()),
                                           reason="x", exit_code=0, timed_out=False)

    def test_12_duplicate_start_two_executions_at_once_execute_after_stop_and_mark_after_stop(self):
        with self.subTest(case="duplicate start"):
            self.allocated()
            self.assertEqual(self.allocate(self.ready()), 2)
            self.assertEqual(self.calls, [])
            self.assertEqual(len(self.details("section_s_colab_start")), 1)
            with self.assertRaises(ValueError):
                jobs.section_s_colab_preflight(Record.load(self.root), self.job, self.reader,
                                               self.drv.WATCHDOG_SHA256, self.drv.arm_sha256())
        with self.subTest(case="two executions at once"):
            self.stage()
            barrier, results = threading.Barrier(2), []

            def begin():
                barrier.wait(10)
                try:
                    jobs.begin_section_s_colab_execution(   # with the re-check SRE-20 requires of every begin
                        Record.load(self.root), self.job, "fixture-dispatcher", now=self.now,
                        local_endpoint_sha256=sha(ENDPOINT.encode()),
                        guarded=job_fixture.ak_guarded(self.reader, self.now.isoformat(), [sha(ENDPOINT.encode())]))
                    results.append("begun")
                except ValueError as error:
                    results.append(str(error))
            threads = [threading.Thread(target=begin) for _ in range(2)]
            [t.start() for t in threads]
            [t.join(30) for t in threads]
            self.assertEqual(sorted(r == "begun" for r in results), [False, True])
            self.assertIn("never begun twice", next(r for r in results if r != "begun"))
            self.assertEqual(self.results().count("section_s_colab_exec_begin"), 1)
        with self.subTest(case="execute after stop"):
            case = self.fresh()
            case.allocated()
            case.stage()
            self.assertEqual(case.step("--stop"), 0)
            self.assertEqual(case.execute(), 2)
            self.assertIn("a stopped session is never marked, staged or executed", case.printed)
            self.assertEqual(case.job_execs(), [])
            with self.assertRaises(ValueError):
                jobs.section_s_colab_ready(Record.load(case.root), case.job, now=case.now)
        with self.subTest(case="mark after stop"):
            case = self.fresh()
            with patch.object(jobs, "mark_section_s_colab_started", side_effect=OSError("x")):
                self.assertEqual(case.allocate(case.ready()), 2)          # allocated and identified, not marked
            self.assertEqual(case.step("--stop"), 0)
            with self.assertRaisesRegex(ValueError, "stopped session is never marked"):
                jobs.mark_section_s_colab_started(Record.load(case.root), case.job, "fixture-dispatcher",
                                                  now=case.now)
            self.assertEqual(case.allocate(), 2)
            self.assertEqual(case.state(), ["built"])

    def test_13_six_refusals_are_pending_without_a_control_accepted_with_the_same_readers_and_refused_for_anothers(self):
        with patch.object(jobs, "_section_s_fallback_wait", job_fixture.SHIPPED_WAIT):   # the code as shipped
            self.assertEqual(self.allocate(*[self.refusal() for _ in range(6)]), 2)
            with self.assertRaisesRegex(ValueError, "void is PENDING: no positive control"):
                self.void()
            self.assertEqual((self.state(), self.reservation()["state"]), (["built"], "reserved"))
            # a control by another SDK, another client or another route is refused as this reader's control
            later = (self.now + timedelta(seconds=60)).isoformat()
            for number, change in enumerate(({"sdk_sha256": "9" * 64}, {"sdk_version": "0.0.2"},
                                             {"client_sha256": "8" * 64}, {"route": "public"})):
                job_fixture.ak_control(Record.load(self.root), {**self.reader, **change}, later, job=f"qual-{number}")
                with self.subTest(other=sorted(change)), self.assertRaisesRegex(
                        ValueError, "void is PENDING.*another client, SDK or route does not count"):
                    self.void()
            self.assertEqual((self.state(), self.reservation()["state"]), (["built"], "reserved"))
            # the same reader's control, made after the closing listing: still pending until a fresh empty listing
            job_fixture.ak_control(Record.load(self.root), self.reader, later, job="qual-same")
            with self.assertRaisesRegex(ValueError, "void is PENDING: the positive control came after the closing"):
                self.void()
            self.sleep(120)
            self.client.script = ["fail"]
            self.assertEqual(self.step("--reconcile"), 2)                 # unreadable: nothing recorded, still pending
            with self.assertRaisesRegex(ValueError, "void is PENDING"):
                self.void()
            self.assertEqual(self.step("--reconcile"), 0)                 # a fresh readable empty listing
            self.assertEqual([argv[1] for argv, *_ in self.calls].count("stop"), 0)
            self.void()                                                   # accepted
            self.assertEqual(self.state(), ["void"])
            # ... and after the void the code waits: no RunPod by any path, no further Colab attempt
            with self.assertRaisesRegex(ValueError, "the code waits after a void"):
                self.case.build("section-s-fallback", route="runpod")
            self.assertEqual(self.allocate(self.ready()), 2)
            self.assertEqual(self.verbs().count("new"), 6)
            self.assertEqual(self.state(), ["void"])

    def test_14_reservation_below_lifetime_times_rate_or_no_sourced_rate_refuses_the_build_and_writes_nothing(self):
        case = job_fixture.SectionSOneRunTests()
        case.setUp()
        self.addCleanup(case.doCleanups)
        row = job_fixture.RATES["section_s_colab"]
        life = jobs.section_s_colab_lifetime(149)
        self.assertEqual(life, {"deadline_s": 149, "pregen_s": 900, "upload_margin_s": 120, "stop_verify_s": 300,
                                "watchdog_after_request_s": 1169, "reservation_s": 1469})
        required = 1469 / 3600 * 9
        bad = {"below lifetime times rate": ({**row, "reservation_units": round(required - 0.01, 4)},
                                             "below the enforced lifetime times the rate"),
               "the old job-formula figure": ({**row, "reservation_units": 0.2}, "below the enforced lifetime"),
               "no entry": (None, "has no section_s_colab entry"),
               "no source": ({k: v for k, v in row.items() if k != "rate_source"}, "has no stated source"),
               "empty source": ({**row, "rate_source": " "}, "has no stated source"),
               "status not stated": ({**row, "rate_status": "assumed"}, "has no stated source"),
               "no rate": ({k: v for k, v in row.items() if k != "units_per_hour_a100_80gb"}, "no stated source")}
        for name, (entry, said) in bad.items():
            with self.subTest(case=name):
                rates = {k: v for k, v in job_fixture.RATES.items() if k != "section_s_colab"}
                if entry is not None:
                    rates["section_s_colab"] = entry
                before = Record.load(case.rec.root).data
                with self.assertRaisesRegex(ValueError, said):
                    case.build("section-s-first", rates=rates)
                self.assertEqual(case.ledger._load(), [])                 # nothing reserved
                self.assertFalse((case.rec.root / "jobs").exists())       # nothing written
                self.assertEqual(Record.load(case.rec.root).data, before) # no register, no event
        exact = {**job_fixture.RATES, "section_s_colab": {**row, "reservation_units": required}}
        self.assertEqual(case.build("section-s-first", rates=exact)["forecast_units"], required)
        manifest = json.loads((case.rec.root / "jobs/section-s-first/build-manifest.json").read_text())
        self.assertEqual(manifest["section_s"]["colab_lifetime"]["reservation_s"], 1469)
        self.assertEqual(case.ledger._load()[0]["forecast_units"], required)
        # the production figures: 4,103 s at 9 CU an hour, with the source stated and the measured 4.5 key untouched
        repo = next((p for p in Path(__file__).resolve().parents
                     if (p / "production" / "audiovisual" / "rates.json").is_file()), None)
        if repo is not None:
            rates = json.loads((repo / "production" / "audiovisual" / "rates.json").read_text(encoding="utf-8"))
            found = jobs.section_s_colab_reservation(rates, 2783)
            self.assertEqual((found["reservation_s"], found["units_per_hour"], found["required_units"],
                              found["reserved_units"], found["rate_status"]), (4103, 9, 10.2575, 10.2575,
                                                                              "provisional"))
            self.assertEqual(rates["film_clips"]["units_per_hour_a100"], 4.5)
            self.assertIn("No run of ours has measured", rates["section_s_colab"]["rate_source"])


class QualificationTests(AllocationCase):
    """Ruling 4: the watchdog's live proof as a separate, tiny, CPU-only job with its own reservation."""
    PROVEN = False
    QUAL = "watchdog-qual-1"

    def setUp(self):
        super().setUp()
        self.rates = self.root.parent / "fixture-rates.json"
        self.rates.write_text(json.dumps(job_fixture.RATES))

    def qual(self, mode, *more):
        return self.main("--root", str(self.root), "--job", self.QUAL, mode, "--dispatcher", "fixture-dispatcher",
                         *more)

    def reserve(self):
        self.assertEqual(self.qual("--qualify-reserve", "--rates", str(self.rates)), 0, self.printed)

    def row(self):
        return next(row for row in self.ledger._load() if row["job_id"] == self.QUAL)

    def watchdog_ends_it(self):
        """The runtime leaves the listing once the fake clock passes the end time the arm cell was given."""
        self.client.on_request = lambda client: (client.items.clear() if self.arms and self.now.timestamp()
                                                 >= self.arms[0] else None)

    def test_the_reservation_is_its_own_row_at_the_cpu_rate_and_contacts_nothing(self):
        self.reserve()
        forecast = jobs.colab_qualification_forecast(job_fixture.RATES)
        self.assertEqual(forecast["lifetime_s"], 300 + 180 + 300)
        self.assertAlmostEqual(forecast["units"], 780 / 3600 * 0.07, places=6)
        row = self.row()
        self.assertEqual((row["state"], row["units"], row["forecast_units"]), ("reserved", forecast["units"],
                                                                              forecast["units"]))
        self.assertNotIn("authority", row)                                # never a section S tag
        reserved = self.details("colab_qualification_reserved")[0]
        self.assertEqual((reserved["accelerator"], reserved["tag"]), ("none (CPU runtime)",
                                                                      "colab watchdog qualification"))
        self.assertEqual(self.calls, [])
        self.assertEqual(self.qual("--qualify-reserve", "--rates", str(self.rates)), 2)   # never twice
        with self.assertRaisesRegex(ValueError, "needs the CPU rate on file with its source"):
            jobs.colab_qualification_forecast({"units_per_hour_cpu": 0.07})
        # the section S run is untouched by it
        self.assertEqual(self.state(), ["built"])
        self.assertEqual(self.reservation()["state"], "reserved")

    def test_without_its_reservation_nothing_is_requested(self):
        self.answers = [self.ready()]
        self.assertEqual(self.qual("--qualify-run"), 2)
        self.assertIn("run --qualify-reserve first", self.printed)
        self.assertEqual(self.calls, [])

    def test_the_watchdog_ends_a_cpu_runtime_and_the_proof_and_control_records_are_written(self):
        self.reserve()
        self.answers = [self.ready()]
        self.watchdog_ends_it()
        self.assertEqual(self.qual("--qualify-run"), 0, self.printed)
        self.assertIn("WATCHDOG PROVEN LIVE on route tunnel", self.printed)
        self.assertEqual(self.verbs(), ["new", "exec"])                   # one request, the arm cell, NO stop
        argv, kw, _, _ = self.calls[0]
        self.assertEqual(argv, ["colab", "new", "-s", self.QUAL])         # no accelerator: a CPU runtime
        self.assertEqual(kw["env"]["COLAB_CLI_ASSIGN_RETRIES"], "0")
        started = datetime.fromisoformat(self.details("colab_qualification_started")[0]["request_started_at"])
        self.assertEqual(self.arms, [started.timestamp() + 300])          # the short end time
        order = [r for r in self.results() if r.startswith("colab_")]
        self.assertEqual(order, ["colab_qualification_reserved", "colab_qualification_started",
                                 "colab_qualification_allocated", "colab_qualification_armed",
                                 "colab_qualification_identity", "colab_reader_control", "colab_watchdog_proof",
                                 "colab_qualification_terminated", "colab_qualification_settled"])
        proof = json.loads((self.root / "jobs" / self.QUAL / "watchdog-proof.json").read_text())
        self.assertEqual((proof["reader"], proof["watchdog_sha256"], proof["driver_stop_commands"],
                          proof["endpoint_sha256"], proof["accelerator"]),
                         (self.reader, self.drv.WATCHDOG_SHA256, 0, sha(ENDPOINT.encode()), "none"))
        self.assertGreaterEqual(datetime.fromisoformat(proof["after"]["reading"]["observed_at"]),
                                datetime.fromisoformat(proof["end_at"]))
        self.assertEqual(proof["after"]["endpoint_sha256s"], [])
        # SRE-19: still listed shortly before the end time; SRE-21: bound to the arm cell that started the watchdog
        before = datetime.fromisoformat(proof["before"]["reading"]["observed_at"]).timestamp()
        self.assertEqual(proof["before"]["endpoint_sha256s"], [sha(ENDPOINT.encode())])
        self.assertTrue(self.arms[0] - jobs.COLAB_QUAL_BEFORE_END_S <= before < self.arms[0])
        self.assertEqual((proof["arm_sha256"], proof["armed"]["arm_sha256"]),
                         (self.drv.arm_sha256(), self.drv.arm_sha256()))
        self.assertEqual(jobs.section_s_watchdog_proof(Record.load(self.root), self.reader, self.drv.WATCHDOG_SHA256,
                                                       self.drv.arm_sha256())["job_id"], self.QUAL)
        self.assertEqual([c["reader"] for c in jobs.section_s_reader_controls(Record.load(self.root))],
                         [self.reader])
        row = self.row()
        self.assertEqual((row["state"], row["units"]), ("settled", row["forecast_units"]))
        self.assert_nothing_private()
        # its records are not section S records: no authority, no section_s_ name, and the run stays unused
        for event in Record.load(self.root).data["events"]:
            if (event.get("detail") or {}).get("job_id") == self.QUAL:
                self.assertFalse(event["result"].startswith("section_s_"))
                self.assertNotIn("authority_sha256", event["detail"])
        self.assertEqual(self.state(), ["built"])
        # never a second run of the same qualification
        self.answers = [self.ready()]
        self.assertEqual(self.qual("--qualify-run"), 2)
        self.assertEqual(self.verbs().count("new"), 1)
        # ... and the real run's prerequisite now holds: the allocation goes ahead with this proof
        self.client.on_request, self.arms, self.calls = None, [], []
        self.store.unlink()
        self.assertEqual(self.allocate(self.ready()), 0, self.printed)
        self.assertEqual(self.state(), ["attempt_started"])

    def test_a_watchdog_that_does_not_end_the_runtime_is_no_proof_and_the_driver_ends_it_by_its_endpoint(self):
        self.reserve()
        self.answers = [self.ready()]
        self.assertEqual(self.qual("--qualify-run"), 2)
        self.assertIn("QUALIFICATION FAILED (WATCHDOG_DID_NOT_END_THE_RUNTIME)", self.printed)
        self.assertEqual(self.stops(), [["colab", "stop", "-s", ENDPOINT]])
        self.assertGreaterEqual(self.calls[-1][2].timestamp(), self.arms[0] + 30)   # only after the end time
        self.assertFalse((self.root / "jobs" / self.QUAL / "watchdog-proof.json").exists())
        self.assertEqual(self.details("colab_watchdog_proof"), [])
        self.assertEqual(self.row()["state"], "settled")                  # its runtime is shown gone
        with self.assertRaises(ValueError):
            jobs.section_s_watchdog_proof(Record.load(self.root), self.reader, self.drv.WATCHDOG_SHA256,
                                          self.drv.arm_sha256())

    def test_a_stop_that_is_not_shown_keeps_the_reservation_open_and_the_state_unresolved(self):
        self.reserve()
        self.answers = [self.ready()]
        self.stop_clears_listing = False
        self.assertEqual(self.qual("--qualify-run"), 2)
        self.assertIn("STATE STOP_UNCONFIRMED", self.printed)
        self.assertEqual(self.row()["state"], "reserved")
        self.assertEqual(self.details("colab_qualification_unresolved")[0]["cause"], "STOP_UNCONFIRMED")
        with self.assertRaises(ValueError):
            jobs.settle_colab_qualification(Record.load(self.root), self.ledger, self.QUAL)

    def test_an_account_that_already_lists_a_runtime_is_never_used(self):
        self.reserve()
        self.client.items = [OTHER]
        self.answers = [self.ready()]
        self.assertEqual(self.qual("--qualify-run"), 2)
        self.assertIn("STATE NOT_STARTED_ACCOUNT_NOT_EMPTY", self.printed)
        self.assertEqual((self.calls, self.client.items), ([], [OTHER]))
        self.client.items, self.client.script = [], ["fail"]
        self.assertEqual(self.qual("--qualify-run"), 2)
        self.assertIn("STATE NOT_STARTED_LISTING_UNREADABLE", self.printed)
        self.assertEqual(self.calls, [])
        self.assertEqual(self.details("colab_qualification_started"), [])

    def test_an_unknown_answer_or_an_unidentified_runtime_stops_nothing_and_stays_unresolved(self):
        for name, setup, cause in (
                ("unknown answer", lambda c: setattr(c, "answers", [Done(1, "", "Traceback\n")]),
                 "ALLOCATION_UNKNOWN"),
                ("timed out", lambda c: setattr(c, "answers", [subprocess.TimeoutExpired("colab", 180)]),
                 "ALLOCATION_UNKNOWN"),
                ("refused", lambda c: setattr(c, "answers", [c.refusal()]), "REFUSED_WITHOUT_POSITIVE_CONTROL"),
                ("another runtime only", lambda c: (setattr(c, "answers", [c.ready()]),
                                                    setattr(c, "listed_when_allocated", [OTHER])),
                 "IDENTITY_UNCONFIRMED")):
            with self.subTest(case=name):
                case = type(self)("test_without_its_reservation_nothing_is_requested")
                case.setUp()
                self.addCleanup(case.doCleanups)
                case.reserve()
                setup(case)
                self.assertEqual(case.qual("--qualify-run"), 2)
                self.assertIn(f"STATE {cause}", case.printed)
                self.assertEqual(case.verbs().count("new"), 1)
                self.assertEqual(case.stops(), [])
                self.assertEqual(case.row()["state"], "reserved")
                self.assertEqual(case.details("colab_qualification_unresolved")[0]["cause"], cause)
                self.assertEqual(case.details("colab_watchdog_proof"), [])
                case.assert_nothing_private()

    def test_a_watchdog_that_could_not_be_armed_is_ended_by_the_driver_and_proves_nothing(self):
        self.reserve()
        self.answers = [self.ready()]
        self.receipt = {"address_present": False, "alive": False, "pid": None, "end_epoch": None}
        self.assertEqual(self.qual("--qualify-run"), 2)
        self.assertIn("QUALIFICATION FAILED (WATCHDOG_NOT_ARMED)", self.printed)
        self.assertEqual(self.stops(), [["colab", "stop", "-s", ENDPOINT]])
        self.assertEqual(self.details("colab_watchdog_proof"), [])
        self.assertEqual(len(self.details("colab_reader_control")), 1)    # the control was real all the same

    # ------------------------------------------------------------------------------------------------- SRE-19
    def test_sre_19_a_runtime_that_ended_by_itself_before_the_end_time_is_recorded_as_not_proven(self):
        """The second re-check's case: the runtime vanishes right after the control reading, long before the end
        time, with no watchdog acting. That is not a proof."""
        self.reserve()
        self.answers = [self.ready()]
        self.client.on_request = lambda client: (client.items.clear() if self.details("colab_reader_control")
                                                 else None)
        self.assertEqual(self.qual("--qualify-run"), 2, self.printed)
        self.assertIn("WATCHDOG NOT PROVEN (RUNTIME_GONE_BEFORE_THE_END_TIME)", self.printed)
        self.assertNotIn("WATCHDOG PROVEN LIVE", self.printed)
        self.assertFalse((self.root / "jobs" / self.QUAL / "watchdog-proof.json").exists())
        self.assertEqual(self.details("colab_watchdog_proof"), [])
        self.assertEqual(self.details("colab_qualification_failed")[0]["reason"], "RUNTIME_GONE_BEFORE_THE_END_TIME")
        self.assertEqual(self.stops(), [])                                # gone already: nothing to stop
        # it was read shortly before the end time, never after it
        read_at = datetime.fromisoformat(
            self.details("colab_qualification_terminated")[0]["guarded"]["reading"]["observed_at"]).timestamp()
        self.assertTrue(self.arms[0] - jobs.COLAB_QUAL_BEFORE_END_S <= read_at < self.arms[0])
        self.assertEqual(self.row()["state"], "settled")                  # its runtime is shown gone
        with self.assertRaises(ValueError):
            jobs.section_s_watchdog_proof(Record.load(self.root), self.reader, self.drv.WATCHDOG_SHA256,
                                          self.drv.arm_sha256())
        self.client.on_request, self.calls = None, []                     # and the real run stays undispatched
        self.store.unlink()
        self.assertEqual(self.allocate(self.ready()), 2)
        self.assertEqual(self.calls, [])
        self.assert_nothing_private()

    def test_sre_19_without_a_readable_listing_shortly_before_the_end_time_nothing_is_proven(self):
        self.reserve()
        self.answers = [self.ready()]

        def hook(client):                 # unreadable in the last 45 s before the end time; gone from the end time on
            end, now = (self.arms[0] if self.arms else None), self.now.timestamp()
            client.fail = bool(end and end - 45 <= now < end)
            if end and now >= end:
                client.items.clear()
        self.client.on_request = hook
        self.assertEqual(self.qual("--qualify-run"), 2, self.printed)
        self.assertIn("WATCHDOG NOT PROVEN (NO_READABLE_LISTING_SHORTLY_BEFORE_THE_END_TIME)", self.printed)
        self.assertEqual(self.details("colab_watchdog_proof"), [])
        self.assertEqual(self.stops(), [])
        self.assertEqual(self.row()["state"], "settled")

    def test_sre_19_the_proof_check_needs_the_runtime_still_listed_within_45_seconds_before_the_end_time(self):
        good = self.proof_body()
        jobs._colab_watchdog_proof_check(good)
        end = datetime.fromisoformat(good["end_at"])
        own, reader = job_fixture.AK_ENDPOINT, self.reader
        at = lambda seconds: (end + timedelta(seconds=seconds)).isoformat()
        bad = {"no reading before the end": {k: v for k, v in good.items() if k != "before"},
               "46 s before the end": {**good, "before": job_fixture.ak_guarded(reader, at(-46), [own])},
               "at the end time": {**good, "before": job_fixture.ak_guarded(reader, at(0), [own])},
               "after the end time": {**good, "before": job_fixture.ak_guarded(reader, at(5), [own])},
               "the runtime already gone": {**good, "before": job_fixture.ak_guarded(reader, at(-40))},
               "another runtime only": {**good, "before": job_fixture.ak_guarded(reader, at(-40), ["a" * 64])},
               "another reader": {**good, "before": job_fixture.ak_guarded({**reader, "route": "public"}, at(-40),
                                                                             [own])},
               "unreadable": {**good, "before": {"schema": "x"}}}
        for name, body in bad.items():
            with self.subTest(case=name), self.assertRaises(ValueError):
                jobs._colab_watchdog_proof_check(body)
        jobs._colab_watchdog_proof_check({**good, "before": job_fixture.ak_guarded(reader, at(-45), [own])})
        self.prove(bad["46 s before the end"], job="qual-early")
        with self.assertRaisesRegex(ValueError, "still listed within 45 s before the end time"):
            jobs.section_s_watchdog_proof(Record.load(self.root), reader, self.drv.WATCHDOG_SHA256,
                                          self.drv.arm_sha256())

    def test_the_qualification_is_cpu_only_and_holds_every_rule_in_its_source(self):
        source = DRIVER.read_text()
        qualify = source[source.index("def qualify_run"):source.index("def _spawn_second_line")]
        self.assertNotIn("A100", qualify)
        self.assertNotIn("high-mem", qualify)
        self.assertNotIn("inspect_job", qualify)                          # no job, no model, no generation
        self.assertEqual(qualify.count("ctx.run("), 1)                    # the one request; stops are _qual_stop's
        self.assertIn("jobs.colab_qualification_reservation", qualify)
        self.assertLess(qualify.index("jobs.colab_qualification_reservation"), qualify.index("ctx.run("))


class SecondRecheckTests(AllocationCase, LocalServerCase):
    """The second independent re-check after the AK revision: SRE-17, SRE-20 and SRE-21, and the clock-guard test
    that re-check found missing. (SRE-19, the qualification's, is in QualificationTests. SRE-18's later
    identification was REMOVED at the third re-check, with its tests: see ThirdRecheckTests.)"""

    def fresh(self):
        case = type(self)("test_sre_20_execution_checks_the_runtime_again_straight_before_the_first_billable_step")
        case.setUp()
        self.addCleanup(case.doCleanups)
        return case

    def settle(self, units):
        return jobs.section_s_settle_check(Record.load(self.root), self.ledger, self.job, units)

    def guarded(self, endpoints=(), seconds=0, reader=None):
        return job_fixture.ak_guarded(reader or self.reader, (self.now + timedelta(seconds=seconds)).isoformat(),
                                      [sha(e.encode()) for e in endpoints])

    # ------------------------------------------------------------------------------------------------- SRE-17
    def test_sre_17_after_an_unknown_request_no_listing_is_a_termination_and_nothing_closes(self):
        for name in ("the request timed out", "the driver was killed during the request"):
            with self.subTest(case=name):
                case = self.fresh()
                # the reader's control is on record, as it always is after a qualification
                job_fixture.ak_control(Record.load(case.root), case.reader, "2026-12-01T00:00:00+00:00")
                if name == "the request timed out":
                    self.assertEqual(case.allocate(subprocess.TimeoutExpired("colab", 900)), 2)
                    cause = "ALLOCATION_UNKNOWN"
                    self.assertIn("a person reads the account", case.printed)      # the named limit, said at once
                    self.assertIn("Nothing here bounds it unless its watchdog was armed", case.printed)
                    self.assertIn("The only way out of this state is the owner's decision", case.printed)
                else:
                    with self.assertRaises(KeyboardInterrupt):
                        case.allocate(KeyboardInterrupt())
                    cause = "ALLOCATION_NOT_CLOSED"
                case.calls.clear()
                # at once the listing is empty: the request has not produced its runtime yet
                self.assertEqual(case.step("--reconcile"), 2)
                self.assertIn("STATE RUNTIME_NEVER_IDENTIFIED", case.printed)
                self.assertIn("NOT a termination", case.printed)
                self.assertEqual(case.details("section_s_runtime_termination"), [])
                with self.assertRaisesRegex(ValueError, "recorded as its termination"):   # the library itself
                    jobs.record_section_s_termination(Record.load(case.root), case.job, via="reconcile",
                                                      guarded=case.guarded())
                state = case.runtime()
                self.assertIsNone(state["terminated"])
                self.assertIsNone(state["identity"])
                for units in (0, 1.0):                                    # no close at 0 CU, and none at any figure
                    with self.assertRaisesRegex(ValueError, "UNRESOLVED"):
                        case.settle(units)
                with self.assertRaisesRegex(ValueError, "a person reads the account"):
                    case.settle(0)
                case.assert_open_and_refusing(cause)
                case.sleep(3600)                                          # a second empty listing, an hour later:
                self.assertEqual(case.step("--reconcile"), 2)             # still no termination
                self.assertIsNone(case.runtime()["terminated"])
                # CHANGED at the third re-check (was: --stop then identified, stopped and verified it). The request
                # completed after all and its runtime is listed: this tool still identifies and stops nothing.
                case.client.items = [ENDPOINT]
                case.store.write_text(json.dumps({case.job: {"name": case.job, "endpoint": ENDPOINT}}))
                self.assertEqual(case.step("--reconcile"), 2)
                self.assertEqual(case.step("--stop"), 2)
                self.assertIn("STATE RUNTIME_NEVER_IDENTIFIED", case.printed)
                self.assertIn(f"a session named {case.job}", case.printed)
                if cause == "ALLOCATION_UNKNOWN":                         # the second line cannot bound it: it ends
                    self.assertEqual(case.step("--second-line"), 0)       # (after a killed request it only waits)
                self.assertEqual((case.calls, case.client.items), ([], [ENDPOINT]))
                self.assertEqual(case.details("section_s_runtime_identity"), [])
                self.assertIsNone(case.runtime()["terminated"])
                case.assert_open_and_refusing(cause, "RUNTIME_NEVER_IDENTIFIED")
                self.assertEqual(case.allocate(case.ready()), 2)
                self.assertEqual(case.calls, [])                          # never a second request
                case.assert_nothing_private()

    def test_sre_17_a_termination_reading_older_than_the_identification_is_not_evidence(self):
        self.allocated()
        self.sleep(60)
        with self.assertRaisesRegex(ValueError, "older than the identification"):
            jobs.record_section_s_termination(Record.load(self.root), self.job, via="reconcile",
                                              guarded=self.guarded(seconds=-3600))
        self.assertIsNone(self.runtime()["terminated"])
        jobs.record_section_s_termination(Record.load(self.root), self.job, via="reconcile", guarded=self.guarded())
        self.assertIsNotNone(self.runtime()["terminated"])

    # ------------------------------------------------------------------------------------------------- SRE-20
    def test_sre_20_execution_checks_the_runtime_again_straight_before_the_first_billable_step(self):
        def entry(case, endpoint):
            case.store.write_text(json.dumps({case.job: {"name": case.job, "endpoint": endpoint}}))
        cases = {
            "the local entry now names another runtime": (
                lambda c: (entry(c, OTHER), setattr(c.client, "items", [ENDPOINT, OTHER])), "names another endpoint"),
            "the local entry is gone": (lambda c: c.store.unlink(), "names another endpoint"),
            "the runtime is gone from the listing": (
                lambda c: setattr(c.client, "items", []), "does not show the identified endpoint as the only runtime"),
            "another runtime is listed beside it": (
                lambda c: setattr(c.client, "items", [ENDPOINT, OTHER]), "as the only runtime"),
            "the listing cannot be read": (lambda c: setattr(c.client, "script", ["fail"]), "no readable listing")}
        for name, (change, said) in cases.items():
            with self.subTest(case=name):
                case = self.fresh()
                case.allocated()
                case.stage()
                change(case)
                self.assertEqual(case.execute(), 2)
                self.assertIn("nothing was executed", case.printed)
                self.assertIn(said, case.printed)
                self.assertEqual(case.job_execs(), [])                    # nothing ran through the session's name
                self.assertEqual(case.results().count("section_s_colab_exec_begin"), 0)
                self.assertEqual(case.stops(), [])                        # a refusal stops nothing by itself
                self.assertEqual(case.state(), ["attempt_started"])
                case.assert_nothing_private()
        with self.subTest(case="the library refuses a begin without the re-check, or with a stale or foreign one"):
            case = self.fresh()
            case.allocated()
            case.stage()
            own = sha(ENDPOINT.encode())
            begin = lambda **kw: jobs.begin_section_s_colab_execution(
                Record.load(case.root), case.job, "fixture-dispatcher", now=case.now, **kw)
            public = {**case.reader, "route": "public"}
            for said, kw in (
                    ("names another endpoint", {}),
                    ("names another endpoint", dict(local_endpoint_sha256=sha(OTHER.encode()),
                                                    guarded=case.guarded([ENDPOINT]))),
                    ("no readable listing", dict(local_endpoint_sha256=own)),
                    ("not a fresh one", dict(local_endpoint_sha256=own, guarded=case.guarded([ENDPOINT], -121))),
                    ("another reader", dict(local_endpoint_sha256=own,
                                            guarded=case.guarded([ENDPOINT], reader=public))),
                    ("as the only runtime", dict(local_endpoint_sha256=own, guarded=case.guarded([])))):
                with self.subTest(said=said), self.assertRaisesRegex(ValueError, "not confirmed again.*" + said):
                    begin(**kw)
            self.assertEqual(case.results().count("section_s_colab_exec_begin"), 0)
        with self.subTest(case="confirmed again: it begins, and the begin record names the reading"):
            case = self.fresh()
            case.allocated()
            case.stage()
            requests = case.client.requests
            self.assertEqual(case.execute(), 0, case.printed)
            begun = case.details("section_s_colab_exec_begin")[0]
            self.assertRegex(begun["recheck_reading_sha256"], r"^[0-9a-f]{64}$")
            self.assertGreater(case.client.requests, requests)            # one more listing, before the exec
            order = case.exec_seen["events"]
            self.assertEqual(order.count("section_s_colab_exec_begin"), 1)

    # ------------------------------------------------------------------------------------------------- SRE-21
    def test_sre_21_the_proof_binds_the_arm_cell_and_the_lock_holds_the_hashes_of_what_runs(self):
        drv = self.drv
        base = drv.arm_sha256()
        self.assertEqual(base, sha(drv._arm_template(drv.WATCHDOG_DIR, drv.WATCHDOG_RETRIES,
                                                     drv.WATCHDOG_GAP_S).encode()))
        self.assertIn(f'_arm = "{base}"', drv.arm_cell(1.0))
        for other in (drv.arm_sha256(retries=drv.WATCHDOG_RETRIES + 1), drv.arm_sha256(gap_s=drv.WATCHDOG_GAP_S + 1),
                      drv.arm_sha256(directory="/content/elsewhere")):
            self.assertNotEqual(other, base)                              # retries, gap and folder are bound too
        # the re-check's mutant: after the proof, the cell no longer gives the watchdog its own session
        mutant = drv.ARM_CELL.replace("start_new_session=True,", "")
        self.assertNotEqual(mutant, drv.ARM_CELL)
        with self.subTest(case="a changed arm cell has no proof: nothing is requested"):
            with patch.object(drv, "ARM_CELL", mutant):
                self.assertNotEqual(drv.arm_sha256(), base)
                self.assertEqual(self.allocate(self.ready()), 2)
            self.assertIn("another arm cell", self.printed)
            self.assertIn("No request was made", self.printed)
            self.assertEqual(self.calls, [])
            self.assertEqual(self.results().count("section_s_colab_start"), 0)
        with self.subTest(case="a runtime armed by another arm cell opens nothing"):
            case = self.fresh()
            case.receipt = {"arm_sha256": "9" * 64}                       # what the lock on the runtime reports
            self.assertEqual(case.allocate(case.ready()), 2)
            self.assertIn("NO GENERATION", case.printed)
            self.assertIn("not proven live on this route", case.printed)
            self.assertEqual((case.state(), case.job_execs()), (["built"], []))
            self.assertEqual(case.stops(), [["colab", "stop", "-s", ENDPOINT]])
        with self.subTest(case="the proof check"):
            good = self.proof_body()
            jobs._colab_watchdog_proof_check(good)
            self.assertEqual((good["arm_sha256"], good["armed"]["arm_sha256"]), (base, base))
            for bad in ({k: v for k, v in good.items() if k != "arm_sha256"}, {**good, "arm_sha256": "9" * 64},
                        {**good, "armed": {**good["armed"], "arm_sha256": "9" * 64}},
                        {**good, "armed": {k: v for k, v in good["armed"].items() if k != "arm_sha256"}}):
                with self.assertRaises(ValueError):
                    jobs._colab_watchdog_proof_check(bad)
            with self.assertRaisesRegex(ValueError, "another arm cell"):
                jobs.section_s_watchdog_proof(Record.load(self.root), self.reader, drv.WATCHDOG_SHA256, "9" * 64)
        with self.subTest(case="real processes: the lock and a second receipt name what RUNS, not the new text"):
            server = self.server()
            receipt, directory, _, _ = self.arm(drv, 30, server)
            lock = json.loads((directory / "armed.lock").read_text())
            armed_by = drv.arm_sha256(str(directory), 3, 0.2)
            self.assertEqual((lock["watchdog_sha256"], lock["arm_sha256"], lock["pid"]),
                             (drv.WATCHDOG_SHA256, armed_by, receipt["pid"]))
            self.assertEqual((receipt["watchdog_sha256"], receipt["arm_sha256"]), (drv.WATCHDOG_SHA256, armed_by))
            with patch.object(drv, "ARM_CELL", mutant), \
                    patch.object(drv, "WATCHDOG_SOURCE", drv.WATCHDOG_SOURCE + "\n# changed after the proof\n"):
                self.assertNotEqual(drv.arm_sha256(str(directory), 3, 0.2), armed_by)
                again, _, _, _ = self.arm(drv, 600, server, directory=directory)
            self.assertTrue(again["already_armed"])
            self.assertEqual((again["watchdog_sha256"], again["arm_sha256"], again["pid"], again["end_epoch"]),
                             (drv.WATCHDOG_SHA256, armed_by, receipt["pid"], receipt["end_epoch"]))
            self.assertEqual(sha((directory / "watchdog.py").read_bytes()), drv.WATCHDOG_SHA256)   # not rewritten

    def test_sre_21_the_watchdogs_clock_guard_a_wall_clock_set_back_cannot_delay_the_end(self):
        """The test the re-check found missing. The watchdog's own wall clock is set back one hour right after it
        armed (its `time.time` is replaced in its own process); the shipped source still fires at its time. The same
        harness with the guard taken out of the source does NOT fire: that is this test's control."""
        source = self.drv.WATCHDOG_SOURCE
        guard = " and time.monotonic() < by_monotonic"
        self.assertEqual(source.count(guard), 1)
        wrapper = textwrap.dedent('''
            import os, runpy, sys, time
            target, sys.argv = sys.argv[1], sys.argv[1:]
            real, log = time.time, sys.argv[3]
            time.time = lambda: real() - (3600.0 if os.path.exists(log) else 0.0)   # one hour back, once armed
            runpy.run_path(target, run_name="__main__")
        ''')

        def run(text, seconds=1.5):
            server, folder = self.server(), self.folder()
            (folder / "watchdog.py").write_text(text, encoding="utf-8")
            (folder / "wrapper.py").write_text(wrapper, encoding="utf-8")
            end = time.time() + seconds
            proc = subprocess.Popen(
                [sys.executable, str(folder / "wrapper.py"), str(folder / "watchdog.py"), repr(end),
                 str(folder / "armed.lock"), str(folder / "watchdog.log"), "2", "0.2", "f" * 64],
                env=self.environment(server), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL, start_new_session=True)
            self.addCleanup(proc.wait, 10)                                # (cleanups run last first: end, then reap)
            self.end_later(proc.pid)
            return server, folder, end, proc
        server, folder, end, proc = run(source)
        self.assertTrue(self.wait_for(lambda: server.seen, 10), "the shipped watchdog did not fire")
        self.assertGreaterEqual(server.seen[0][2], end - 0.05)
        self.assertLess(server.seen[0][2], end + 4)
        rows = self.log(folder)
        self.assertEqual([row["event"] for row in rows][:2], ["armed", "fire"])
        self.assertLess(rows[1]["t"], end - 3000)                         # its wall clock really was an hour back
        server, folder, end, proc = run(source.replace(guard, ""))        # the control: no guard, no end
        self.assertTrue(self.wait_for(lambda: self.log(folder), 10))
        time.sleep(max(0.0, end + 4 - time.time()))
        self.assertEqual(server.seen, [])
        self.assertIsNone(proc.poll())                                    # still waiting for an hour that is not due
        self.assertEqual([row["event"] for row in self.log(folder)], ["armed"])


class ThirdRecheckTests(AllocationCase):
    """The third independent re-check: the later identification is REMOVED (SRE-28), and no termination is ever
    recorded for a runtime that was never identified (the open part of SRE-17). The four SRE-28 probes and the two
    SRE-17 runs, each of which stopped another session or closed the run on the bytes of that re-check. Owner section
    AK: "Never terminate an unrelated or unidentified session." and "If independent runtime termination cannot
    actually be guaranteed through supported capabilities, retain the existing stop-and-reconcile rule." """

    def fresh(self):
        case = type(self)("test_sre_28_probe_3_an_entry_of_this_name_from_before_the_request_refuses_the_allocation")
        case.setUp()
        self.addCleanup(case.doCleanups)
        job_fixture.ak_control(Record.load(case.root), case.reader, "2026-12-01T00:00:00+00:00")   # a control exists
        return case

    def guarded(self, case, endpoints=()):
        return job_fixture.ak_guarded(case.reader, case.now.isoformat(), [sha(e.encode()) for e in endpoints])

    def entry(self, case, endpoint):
        case.store.write_text(json.dumps({case.job: {"name": case.job, "endpoint": endpoint}}))

    def assert_nothing_stopped_or_ended(self, case, listing, *causes):
        """No stop command ran, the account lists what it listed, no termination is on record, and nothing settles,
        closes, voids, falls back, builds, stages, executes or marks."""
        self.assertEqual((case.stops(), case.client.items), ([], listing))
        self.assertEqual(case.details("section_s_runtime_termination"), [])
        state = case.runtime()
        self.assertIsNone(state["terminated"])
        self.assertIsNone(state["identity"])
        for units in (0, 1.0, case.reservation()["forecast_units"]):
            with self.subTest(settle=units), self.assertRaises(ValueError):
                jobs.section_s_settle_check(Record.load(case.root), case.ledger, case.job, units)
        for listed in ((), listing):                                      # the library itself: no listing ends it
            with self.subTest(listed=listed), self.assertRaisesRegex(ValueError, "never stopped by this tool"):
                jobs.record_section_s_termination(Record.load(case.root), case.job, via="reconcile",
                                                  guarded=self.guarded(case, listed))
        case.assert_open_and_refusing(*causes)
        case.assert_nothing_private()

    def unmatched_first_identity(self, case):
        """READY; the first identity record holds this job's own endpoint hash, unmatched because the listing could
        not be read in the five identity readings. The watchdog is armed."""
        case.client.script = [None, None] + ["fail"] * 5
        self.assertEqual(case.allocate(case.ready()), 2)
        self.assertIn("STATE IDENTITY_UNCONFIRMED", case.printed)
        self.assertIn("the owner's decision", case.printed)
        first = case.details("section_s_runtime_identity")
        self.assertEqual([(i["endpoint_sha256"], i["matched"]) for i in first], [(sha(ENDPOINT.encode()), False)])
        self.assertTrue(case.details("section_s_watchdog_armed")[0]["alive"])
        case.calls.clear()

    # ------------------------------------------------------------------------------------------------- SRE-28
    def test_sre_28_probe_1_stop_never_ends_another_session_when_the_entry_contradicts_the_record(self):
        case = self.fresh()
        self.unmatched_first_identity(case)
        self.entry(case, OTHER)                                           # the local entry now names another runtime
        case.client.items = [ENDPOINT, OTHER]                             # ... and both are listed
        self.assertEqual(case.step("--stop"), 2)
        self.assertIn("STATE RUNTIME_NEVER_IDENTIFIED", case.printed)
        self.assertIn("no stop command was run", case.printed)
        self.assertIn(f"a session named {case.job}", case.printed)        # what a person must check
        self.assertIn("the owner's decision after that check", case.printed)
        self.assertEqual(case.calls, [])
        self.assert_nothing_stopped_or_ended(case, [ENDPOINT, OTHER], "IDENTITY_UNCONFIRMED",
                                             "RUNTIME_NEVER_IDENTIFIED")
        # no code path identifies it afterwards: the library takes no identity from a later process (fourth check),
        # and a later identity record, matched or not, however it got there, changes nothing
        later = dict(driver_sha256="d" * 64, endpoint_sha256=sha(OTHER.encode()),
                     guarded=self.guarded(case, [ENDPOINT, OTHER]))
        with self.assertRaisesRegex(ValueError, "only by the driver run that made its allocation request"):
            jobs.record_section_s_identity(Record.load(case.root), case.job, **later)
        first = case.details("section_s_runtime_identity")[0]
        Record.load(case.root).event("job", "section_s_runtime_identity", {
            **first, **later, "readable": True, "matched": True, "sole": False, "others": 1})
        self.assertEqual([i["matched"] for i in case.details("section_s_runtime_identity")], [False, True])
        self.assertIsNone(case.runtime()["identity"])
        self.assertEqual(case.step("--stop"), 2)
        with self.assertRaises(ValueError):
            jobs.record_section_s_stop(Record.load(case.root), case.job, endpoint_sha256=sha(OTHER.encode()),
                                       reason="x", exit_code=0, timed_out=False)
        self.assertFalse(hasattr(jobs, "record_section_s_stop_identity"))
        self.assertFalse(hasattr(case.drv, "identify_for_stop"))
        self.assert_nothing_stopped_or_ended(case, [ENDPOINT, OTHER], "RUNTIME_NEVER_IDENTIFIED")

    def test_sre_28_probe_2_the_second_line_never_ends_another_session_by_itself(self):
        case = self.fresh()
        self.unmatched_first_identity(case)
        self.entry(case, OTHER)
        case.client.items = [ENDPOINT, OTHER]
        self.assertEqual(case.step("--second-line"), 2)                   # unattended, at the end time
        self.assertGreaterEqual(case.now.timestamp(), case.arms[0] + case.drv.SECOND_LINE_GRACE_S)
        self.assertEqual(case.calls, [])
        self.assertEqual(case.details("section_s_colab_stop"), [])
        self.assert_nothing_stopped_or_ended(case, [ENDPOINT, OTHER], "IDENTITY_UNCONFIRMED",
                                             "RUNTIME_NEVER_IDENTIFIED")

    def test_sre_28_probe_3_an_entry_of_this_name_from_before_the_request_refuses_the_allocation(self):
        stale = {"under the job's key": lambda c: {c.job: {"name": c.job, "endpoint": OTHER}},
                 "under another key, with the job's name": lambda c: {"k": {"name": c.job, "endpoint": OTHER}},
                 "with no endpoint": lambda c: {c.job: {"name": c.job}},
                 "not an entry at all": lambda c: {c.job: None}}
        for name, body in stale.items():
            with self.subTest(case=name):
                case = self.fresh()
                case.store.write_text(json.dumps(body(case)))
                before = case.store.read_bytes()
                case.client.items = []
                self.assertEqual(case.allocate(subprocess.TimeoutExpired("colab", 900)), 2)
                self.assertIn("STATE NOT_STARTED_LOCAL_ENTRY_EXISTS", case.printed)
                self.assertIn(f"an entry named {case.job}", case.printed)
                self.assertIn("No request was made", case.printed)
                self.assertEqual(case.calls, [])                          # no request, no stop
                self.assertEqual(case.store.read_bytes(), before)         # nothing is deleted by the tool
                self.assertFalse(case.runtime()["started"])
                self.assertEqual(case.results().count("section_s_colab_start"), 0)
                self.assertEqual(case.details("section_s_allocation_reader"), [])
                self.assertEqual(case.state(), ["built"])                 # the run is unused
                self.assertEqual(case.step("--stop"), 2)
                self.assertEqual(case.calls, [])
                case.assert_nothing_private()
        for name, text in (("not JSON", "{not json"), ("not a mapping", "[]")):
            with self.subTest(case=name):
                case = self.fresh()
                case.store.write_text(text)
                self.assertEqual(case.allocate(case.ready()), 2)
                self.assertIn("STATE NOT_STARTED_LOCAL_ENTRY_UNREADABLE", case.printed)
                self.assertEqual((case.calls, case.store.read_text()), ([], text))
                self.assertFalse(case.runtime()["started"])
        with self.subTest(case="another job's entry is no obstacle"):
            case = self.fresh()
            case.store.write_text(json.dumps({"watchdog-qual-1": {"name": "watchdog-qual-1", "endpoint": OTHER}}))
            self.assertEqual(case.allocate(case.ready()), 0, case.printed)
            self.assertEqual(case.state(), ["attempt_started"])
        self.assertEqual(self.drv.local_entry_state("j", self.store.parent / "absent.json"), "none")

    def test_sre_28_probe_4_an_entry_replaced_after_an_unknown_answer_stops_nothing(self):
        case = self.fresh()
        self.assertEqual(case.allocate(subprocess.TimeoutExpired("colab", 900)), 2)
        self.assertIn("the owner's decision after that check", case.printed)
        case.calls.clear()
        self.entry(case, OTHER)                                           # another session under the same name
        case.client.items = [OTHER, ENDPOINT]                             # ... and the late runtime of the request
        self.assertEqual(case.step("--stop"), 2)
        self.assertIn("STATE RUNTIME_NEVER_IDENTIFIED", case.printed)
        self.assertEqual(case.step("--reconcile"), 2)
        self.assertIn("NOT a termination", case.printed)
        self.assertEqual(case.step("--second-line"), 0)                   # it ends by itself; it stops nothing
        self.assertEqual(case.calls, [])
        self.assertEqual(case.details("section_s_runtime_identity"), [])
        self.assert_nothing_stopped_or_ended(case, [OTHER, ENDPOINT], "ALLOCATION_UNKNOWN",
                                             "RUNTIME_NEVER_IDENTIFIED")
        self.assertEqual(case.allocate(case.ready()), 2)                  # and no second request, ever
        self.assertEqual(case.calls, [])

    def test_sre_28_the_stop_of_an_identified_runtime_follows_the_record_never_the_entry_as_it_reads_now(self):
        for mode in ("--stop", "--second-line"):
            with self.subTest(mode=mode):
                case = self.fresh()
                case.allocated()                                          # the first identification matched
                self.entry(case, OTHER)
                case.client.items = [ENDPOINT, OTHER]
                self.assertEqual(case.step(mode), 2)
                self.assertIn("STATE STOP_TARGET_MISMATCH", case.printed)
                self.assertEqual((case.stops(), case.client.items), ([], [ENDPOINT, OTHER]))
                self.assertEqual(case.details("section_s_runtime_termination"), [])
                case.assert_open_and_refusing("STOP_TARGET_MISMATCH")
                self.entry(case, ENDPOINT)                                # the entry agrees with the record again:
                self.assertEqual(case.step("--stop"), 0, case.printed)    # the recorded endpoint, and only it
                self.assertEqual((case.stops(), case.client.items), ([["colab", "stop", "-s", ENDPOINT]], [OTHER]))
                self.assertEqual(case.details("section_s_runtime_termination")[0]["endpoint_sha256"],
                                 sha(ENDPOINT.encode()))

    # ------------------------------------------------------------------------------------- SRE-17, the open part
    def test_sre_17_after_ready_without_identification_an_empty_listing_is_unresolved_never_ended(self):
        def killed_after_ready(case):
            with patch.object(case.drv, "after_allocation", side_effect=KeyboardInterrupt), \
                    self.assertRaises(KeyboardInterrupt):
                case.allocate(case.ready())
            self.assertEqual((case.runtime()["arms"], case.runtime()["identities"]), (0, 0))
            return []

        def arming_failed_and_the_listing_lagged(case):
            case.arm_answer = subprocess.TimeoutExpired("colab", 180)
            case.listed_when_allocated = []                               # not listed through the five readings
            self.assertEqual(case.allocate(case.ready()), 2)
            self.assertIn("STATE IDENTITY_UNCONFIRMED", case.printed)
            self.assertFalse(case.details("section_s_watchdog_armed")[0]["alive"])
            return ["IDENTITY_UNCONFIRMED"]
        for run in (killed_after_ready, arming_failed_and_the_listing_lagged):
            with self.subTest(case=run.__name__):
                case = self.fresh()
                causes = run(case)
                case.calls.clear()
                case.client.items = []                                    # the listing still lags
                self.assertEqual(case.step("--reconcile"), 2)             # one empty listing: NOT a termination
                self.assertIn("STATE RUNTIME_NEVER_IDENTIFIED", case.printed)
                self.assertIn("NOT a termination", case.printed)
                self.assertEqual(case.details("section_s_runtime_termination"), [])
                for units in (0, 1.0):
                    with self.assertRaises(ValueError):
                        jobs.section_s_settle_check(Record.load(case.root), case.ledger, case.job, units)
                case.client.items = [ENDPOINT]                            # and then the runtime IS listed
                self.assertEqual(case.step("--stop"), 2)                  # not "already on record", and no stop
                self.assertNotIn("already on record", case.printed)
                self.assertIn("STATE RUNTIME_NEVER_IDENTIFIED", case.printed)
                self.assertEqual(case.step("--second-line"), 2)
                self.assertEqual(case.calls, [])
                self.assert_nothing_stopped_or_ended(case, [ENDPOINT], "RUNTIME_NEVER_IDENTIFIED", *causes)
                self.assertEqual(case.allocate(), 2)                      # once unresolved, nothing is resumed
                self.assertEqual((case.calls, case.state()), ([], ["built"]))
                status = jobs.section_s_status(Record.load(case.root), ledger=case.ledger)
                self.assertIn("the owner's decision after that check", status["message"])

    # --------------------------------------------------------------------------------------------- old schemas
    def test_a_schema_1_receipt_and_a_schema_1_proof_are_refused(self):
        drv = self.drv
        self.assertEqual((drv.RECEIPT_SCHEMA, jobs.COLAB_WATCHDOG_PROOF_SCHEMA),
                         ("eav.colab-watchdog-receipt/2", "eav.colab-watchdog-proof/2"))
        with self.subTest(case="a /1 receipt is no receipt: no mark, no generation, the identified runtime stopped"):
            good = {"schema": drv.RECEIPT_SCHEMA, "watchdog_sha256": "a" * 64, "arm_sha256": "b" * 64,
                    "address_present": True, "already_armed": False, "end_epoch": 1.0, "pid": 7, "alive": True,
                    "gpu_memory_mib": 81920, "runtime_now": 2.0}
            line = lambda fact: drv.RECEIPT_MARK + json.dumps(fact) + "\n"
            self.assertEqual(drv.parse_receipt(line(good)), good)
            old = {k: v for k, v in good.items() if k != "arm_sha256"}    # the /1 body, and the /2 body named /1
            for fact in ({**old, "schema": "eav.colab-watchdog-receipt/1"},
                         {**good, "schema": "eav.colab-watchdog-receipt/1"}):
                self.assertIsNone(drv.parse_receipt(line(fact)))
            case = self.fresh()
            case.receipt = {"schema": "eav.colab-watchdog-receipt/1"}
            self.assertEqual(case.allocate(case.ready()), 2)
            self.assertIn("NOT armed", case.printed)
            self.assertIn("NO GENERATION", case.printed)
            armed = case.details("section_s_watchdog_armed")[0]
            self.assertEqual((armed["receipt"], armed["alive"]), (False, False))
            self.assertEqual((case.state(), case.job_execs()), (["built"], []))
            self.assertEqual(case.stops(), [["colab", "stop", "-s", ENDPOINT]])
            self.assertIsNotNone(case.runtime()["terminated"])
        with self.subTest(case="a /1 proof, with the old body or the new one, is refused"):
            good = self.proof_body()
            jobs._colab_watchdog_proof_check(good)
            renamed = {**good, "schema": "eav.colab-watchdog-proof/1"}
            old = {k: v for k, v in renamed.items() if k not in ("arm_sha256", "before")}
            old["armed"] = {k: v for k, v in good["armed"].items() if k != "arm_sha256"}
            for body in (renamed, old, {**old, "schema": jobs.COLAB_WATCHDOG_PROOF_SCHEMA}):
                with self.assertRaisesRegex(ValueError, "malformed"):
                    jobs._colab_watchdog_proof_check(body)
            for number, body in enumerate((renamed, old)):
                case = type(self)("test_a_schema_1_receipt_and_a_schema_1_proof_are_refused")
                case.PROVEN = False                                       # the ONLY proof on record is the /1 one
                case.setUp()
                self.addCleanup(case.doCleanups)
                case.prove(body, job=f"qual-old-{number}")
                self.assertEqual(case.allocate(case.ready()), 2)
                self.assertIn("not proven live on this route", case.printed)
                self.assertIn("No request was made", case.printed)
                self.assertEqual((case.calls, case.results().count("section_s_colab_start")), ([], 0))


class FourthCheckTests(AllocationCase):
    """The fourth check: a LATER run of --allocate-only (a resume) never makes the first identification. The
    reviewer's probes: the driver was killed after READY, the local entry was then replaced by another session's, and
    the resume armed, identified, marked, executed on and stopped that other session. Now only the run that made the
    request can identify its runtime (a token it keeps in memory; the library requires it), and a resume without a
    matched first identity on record arms nothing, identifies nothing, records RUNTIME_NEVER_IDENTIFIED and exits 2."""

    def fresh(self):
        case = type(self)("test_a_resume_after_a_matched_first_identity_still_writes_the_start_mark_and_only_that")
        case.setUp()
        self.addCleanup(case.doCleanups)
        job_fixture.ak_control(Record.load(case.root), case.reader, "2026-12-01T00:00:00+00:00")
        return case

    def killed(self, case, at):
        """The requesting run dies after READY: before arming, after arming, or after the matched identity."""
        target = {"before arming": (case.drv, "after_allocation"), "after arming": (case.drv, "identify"),
                  "after the matched identity": (jobs, "mark_section_s_colab_started")}[at]
        with patch.object(*target, side_effect=KeyboardInterrupt), self.assertRaises(KeyboardInterrupt):
            case.allocate(case.ready())
        case.calls.clear()

    def replaced(self, case, listing):
        case.store.write_text(json.dumps({case.job: {"name": case.job, "endpoint": OTHER}}))   # another session's
        case.client.items = list(listing)

    def assert_resume_did_nothing(self, case, listing, arms):
        self.assertEqual(case.allocate(), 2)                              # the resume
        self.assertIn("STATE RUNTIME_NEVER_IDENTIFIED", case.printed)
        self.assertIn("armed nothing, identified nothing, marked nothing and stopped nothing", case.printed)
        self.assertIn(f"a session named {case.job}", case.printed)
        self.assertIn("the owner's decision after that check", case.printed)
        self.assertEqual(case.calls, [])                                  # no arm cell, no request, no stop
        self.assertEqual(len(case.arms), arms)
        self.assertEqual(len(case.details("section_s_watchdog_armed")), arms)
        self.assertEqual(case.details("section_s_runtime_identity"), [])  # no identity was written
        self.assertEqual(case.state(), ["built"])                         # no start mark
        self.assertIn("RUNTIME_NEVER_IDENTIFIED", case.runtime()["unresolved"])
        self.assertEqual(case.allocate(), 2)                              # and again: the same
        case.stage()
        self.assertEqual(case.execute(), 2)                               # nothing runs on the other session
        for mode in ("--stop", "--second-line"):
            self.assertEqual(case.step(mode), 2)
        self.assertEqual((case.calls, case.job_execs(), case.stops()), ([], [], []))
        self.assertEqual(case.client.items, listing)                      # the other session was never touched
        self.assertEqual(case.details("section_s_runtime_termination"), [])
        self.assertIsNone(case.runtime()["identity"])
        for units in (0, 1.0):
            with self.assertRaises(ValueError):
                jobs.section_s_settle_check(Record.load(case.root), case.ledger, case.job, units)
        case.assert_open_and_refusing("RUNTIME_NEVER_IDENTIFIED")
        case.assert_nothing_private()

    def test_a_resume_with_the_entry_replaced_and_only_the_other_session_listed_touches_nothing(self):
        for name, at, reconcile_first, arms in (("killed before arming", "before arming", False, 0),
                                                ("killed after arming", "after arming", False, 1),
                                                ("--reconcile run before the resume", "before arming", True, 0)):
            case = self.fresh()
            self.killed(case, at)
            self.replaced(case, [OTHER])
            if reconcile_first:
                self.assertEqual(case.step("--reconcile"), 2)             # a reading; it opens nothing
            elif at == "before arming":
                with self.subTest(case=name, check="what the operator is told before any later run"):
                    status = jobs.section_s_status(Record.load(case.root), ledger=case.ledger)
                    self.assertEqual(status["state"], "HOLD")
                    self.assertIn("NOT identified", status["message"])
                    self.assertIn("a later run of --allocate-only arms nothing and identifies nothing",
                                  status["message"])
                    self.assertNotIn("again at once", status["message"])
            with self.subTest(case=name, check="the resume"):
                self.assert_resume_did_nothing(case, [OTHER], arms)

    def test_a_resume_with_the_entry_replaced_and_both_sessions_listed_identifies_and_stops_nothing(self):
        for at, arms in (("before arming", 0), ("after arming", 1)):
            with self.subTest(killed=at):
                case = self.fresh()
                self.killed(case, at)
                self.replaced(case, [ENDPOINT, OTHER])                    # this job's own runtime is still listed
                self.assert_resume_did_nothing(case, [ENDPOINT, OTHER], arms)

    def test_the_library_takes_an_identity_only_from_the_run_that_made_the_request(self):
        case = self.fresh()
        self.killed(case, "before arming")
        own = sha(ENDPOINT.encode())
        guarded = job_fixture.ak_guarded(case.reader, case.now.isoformat(), [own])
        write = lambda **kw: jobs.record_section_s_identity(Record.load(case.root), case.job, endpoint_sha256=own,
                                                            guarded=guarded, driver_sha256="d" * 64, **kw)
        token = case.details("section_s_run_token")
        self.assertEqual(len(token), 1)                                   # only its sha256 is on record
        self.assertRegex(token[0]["token_sha256"], r"^[0-9a-f]{64}$")
        for kw in ({}, {"run_token": None}, {"run_token": ""}, {"run_token": "guess"},
                   {"run_token": token[0]["token_sha256"]}):              # the recorded hash is not the token
            with self.subTest(kw=kw), self.assertRaisesRegex(ValueError, "only by the driver run that made its"):
                write(**kw)
        with self.assertRaisesRegex(ValueError, "already started"):       # and no later process can leave its own
            jobs.record_section_s_run_token(Record.load(case.root), case.job, sha(b"a later process"))
        with self.assertRaises(ValueError):
            write(run_token="a later process")
        with self.assertRaises(ValueError):
            jobs.record_section_s_run_token(Record.load(case.root), case.job, "not a hash")
        self.assertEqual(case.details("section_s_runtime_identity"), [])
        self.assertEqual(len(case.details("section_s_run_token")), 1)
        fine = self.fresh()                                               # the requesting run itself: it identifies
        with patch.object(fine.drv.secrets, "token_hex", return_value="the-run-token"):
            fine.allocated()
        self.assertEqual(fine.details("section_s_run_token")[0]["token_sha256"], sha(b"the-run-token"))
        self.assertTrue(fine.details("section_s_runtime_identity")[0]["matched"])
        for path in fine.root.rglob("*"):                                 # the token itself is nowhere on disk
            if path.is_file():
                self.assertNotIn(b"the-run-token", path.read_bytes(), path.name)
        self.assertNotIn("the-run-token", fine.printed)

    def test_a_resume_after_a_matched_first_identity_still_writes_the_start_mark_and_only_that(self):
        case = self.fresh()
        self.killed(case, "after the matched identity")
        self.assertEqual(case.state(), ["built"])
        identity = case.details("section_s_runtime_identity")
        self.assertEqual([(i["matched"], i["sole"]) for i in identity], [(True, True)])
        self.assertEqual(case.allocate(), 0, case.printed)                # the resume: the start mark
        self.assertEqual(case.calls, [])                                  # no request, no arm cell
        self.assertEqual((case.state(), len(case.arms)), (["attempt_started"], 1))
        self.assertEqual(case.details("section_s_runtime_identity"), identity)   # no second identity
        case.stage()
        self.assertEqual(case.execute(), 0, case.printed)                 # and the run goes on as before
        self.assertEqual(case.stops(), [["colab", "stop", "-s", ENDPOINT]])
        self.assertIsNotNone(case.runtime()["terminated"])
        with self.subTest(case="the entry replaced after the matched identity: the record stands, nothing is touched"):
            case = self.fresh()
            self.killed(case, "after the matched identity")
            self.replaced(case, [ENDPOINT, OTHER])
            self.assertEqual(case.allocate(), 0, case.printed)            # the mark, by the recorded identity
            self.assertEqual(case.calls, [])
            case.stage()
            self.assertEqual(case.execute(), 2)                           # SRE-20: the entry names another endpoint
            self.assertEqual(case.job_execs(), [])
            self.assertEqual(case.step("--stop"), 2)
            self.assertIn("STATE STOP_TARGET_MISMATCH", case.printed)
            self.assertEqual((case.stops(), case.client.items), ([], [ENDPOINT, OTHER]))


class FifthCheckTests(AllocationCase):
    """The fifth check. SRE-29: the requesting run takes the local entry's endpoint hash the moment `colab new`
    returns READY and identifies by that value only; an entry that reads otherwise later names nothing. And the
    state reader says never-identified at once for a requesting run that died before its identification."""

    def fresh(self):
        case = type(self)("test_sre_29_an_entry_replaced_after_ready_in_the_requesting_run_identifies_and_stops_nothing")
        case.setUp()
        self.addCleanup(case.doCleanups)
        job_fixture.ak_control(Record.load(case.root), case.reader, "2026-12-01T00:00:00+00:00")
        return case

    def test_sre_29_an_entry_replaced_after_ready_in_the_requesting_run_identifies_and_stops_nothing(self):
        def replace(case):                                                # another session takes this job's name
            case.store.write_text(json.dumps({case.job: {"name": case.job, "endpoint": OTHER}}))
            case.client.items = [ENDPOINT, OTHER]                         # both are listed
        for gap, arms in (("after arming (the reviewer's probe)", 1), ("before arming", 0)):
            with self.subTest(replaced=gap):
                case = self.fresh()
                real_arm, real_after = case.drv.arm_runtime, case.drv.after_allocation

                def arm_then_replace(*a, **kw):
                    receipt = real_arm(*a, **kw)
                    replace(case)
                    return receipt

                def replace_then_go_on(*a, **kw):
                    replace(case)
                    return real_after(*a, **kw)
                hook = (patch.object(case.drv, "arm_runtime", side_effect=arm_then_replace) if arms else
                        patch.object(case.drv, "after_allocation", side_effect=replace_then_go_on))
                with hook:
                    self.assertEqual(case.allocate(case.ready()), 2, case.printed)   # the requesting run itself
                self.assertIn("STATE RUNTIME_NEVER_IDENTIFIED", case.printed)
                self.assertIn("no longer reads as it did when the allocation request returned READY", case.printed)
                self.assertEqual((len(case.arms), case.stops(), case.job_execs()), (arms, [], []))
                self.assertEqual(case.client.items, [ENDPOINT, OTHER])    # the other session was never touched
                self.assertEqual(case.details("section_s_runtime_identity"), [])   # and never named as this run's
                self.assertEqual(case.details("section_s_runtime_termination"), [])
                self.assertEqual(case.state(), ["built"])                 # no start mark
                state = case.runtime()
                self.assertIsNone(state["identity"])
                self.assertIsNone(state["terminated"])
                self.assertIn("RUNTIME_NEVER_IDENTIFIED", state["unresolved"])
                case.calls.clear()
                case.stage()
                self.assertEqual(case.execute(), 2)
                for mode in ("--stop", "--second-line"):
                    self.assertEqual(case.step(mode), 2)
                self.assertEqual(case.allocate(), 2)                      # a later run: the same
                self.assertEqual((case.calls, case.client.items), ([], [ENDPOINT, OTHER]))
                self.assertEqual(case.details("section_s_runtime_termination"), [])
                for units in (0, 1.0):
                    with self.assertRaises(ValueError):
                        jobs.section_s_settle_check(Record.load(case.root), case.ledger, case.job, units)
                case.assert_open_and_refusing("RUNTIME_NEVER_IDENTIFIED")
                case.assert_nothing_private()
        with self.subTest(case="unchanged entry, both listed: this run's own runtime is the one identified"):
            case = self.fresh()
            case.listed_when_allocated = [ENDPOINT, OTHER]
            self.assertEqual(case.allocate(case.ready()), 2)              # not alone: no generation, own one stopped
            identity = case.details("section_s_runtime_identity")
            self.assertEqual([(i["endpoint_sha256"], i["matched"], i["sole"]) for i in identity],
                             [(sha(ENDPOINT.encode()), True, False)])
            self.assertEqual(case.stops(), [["colab", "stop", "-s", ENDPOINT]])
            self.assertIn(OTHER, case.client.items)

    def test_a_requesting_run_that_died_before_identifying_reads_as_never_identified_at_once(self):
        gone = subprocess.Popen([sys.executable, "-c", "pass"])
        gone.wait()                                                       # a process id of a process that ended
        for at, arms in (("before arming", 0), ("after arming", 1)):
            with self.subTest(killed=at):
                case = self.fresh()
                target = (case.drv, "after_allocation") if not arms else (case.drv, "identify")
                seen = []
                real = getattr(*target)

                def die(*a, **kw):                                        # what the requesting run itself reads
                    seen.append(case.runtime())
                    raise KeyboardInterrupt
                with patch.object(os, "getpid", return_value=gone.pid), patch.object(*target, side_effect=die), \
                        self.assertRaises(KeyboardInterrupt):
                    case.allocate(case.ready())
                self.assertTrue(seen[0]["live"])                          # the working run is not held by this rule
                self.assertEqual(seen[0]["unresolved"], [])
                token = case.details("section_s_run_token")
                self.assertEqual([t["driver_pid"] for t in token], [gone.pid])
                self.assertEqual(case.details("section_s_unresolved"), [])   # no record was written for it:
                state = case.runtime()                                    # ... the reader derives it, at once
                self.assertEqual(state["unresolved"], ["RUNTIME_NEVER_IDENTIFIED"])
                self.assertFalse(state["live"])
                self.assertIsNone(state["identity"])
                status = jobs.section_s_status(Record.load(case.root), ledger=case.ledger)
                self.assertEqual(status["state"], "HOLD")
                self.assertIn("RUNTIME_NEVER_IDENTIFIED", status["message"])
                self.assertIn("never stopped by this tool", status["message"])
                self.assertEqual(case.details("section_s_unresolved"), [])   # reading wrote nothing
                for units in (0, 1.0):
                    with self.assertRaises(ValueError):
                        jobs.section_s_settle_check(Record.load(case.root), case.ledger, case.job, units)
                case.assert_open_and_refusing("RUNTIME_NEVER_IDENTIFIED")
                case.calls.clear()
                self.assertEqual(case.allocate(), 2)                      # a later run says so and writes it once
                self.assertIn("STATE RUNTIME_NEVER_IDENTIFIED", case.printed)
                self.assertEqual(case.step("--stop"), 2)
                self.assertEqual(case.calls, [])
                self.assertEqual([d["cause"] for d in case.details("section_s_unresolved")],
                                 ["RUNTIME_NEVER_IDENTIFIED"])
        with self.subTest(case="the requesting run is still running: pending, not never-identified"):
            case = self.fresh()
            with patch.object(case.drv, "after_allocation", side_effect=KeyboardInterrupt), \
                    self.assertRaises(KeyboardInterrupt):
                case.allocate(case.ready())                               # its process id is this test's: alive
            self.assertEqual(case.details("section_s_run_token")[0]["driver_pid"], os.getpid())
            self.assertEqual((case.runtime()["unresolved"], case.runtime()["live"]), ([], True))
        with self.subTest(case="a token record with no process id, or a malformed one"):
            self.assertFalse(jobs._section_s_driver_alive({"token_sha256": "0" * 64}))
            self.assertFalse(jobs._section_s_driver_alive({"driver_pid": True}))
            self.assertFalse(jobs._section_s_driver_alive({"driver_pid": gone.pid}))
            self.assertTrue(jobs._section_s_driver_alive({"driver_pid": os.getpid()}))
            with self.assertRaises(ValueError):
                jobs.record_section_s_run_token(Record.load(self.root), self.job, "0" * 64, driver_pid="1")

if __name__ == "__main__":
    unittest.main()
