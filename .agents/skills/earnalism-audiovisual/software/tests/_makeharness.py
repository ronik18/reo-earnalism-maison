"""The no-spend dry-run harness for `eav make`: stub providers, scripted actors, a no-network guard.

Everything here lives under tests/ so no stub path exists in the shipped CLI. A stub never acts as the owner: the
scripted actors write only what the test scripts, through the same commands and files the real people use, and `make`
never calls an actor. A dry-run root carries make/DRY_RUN (written before init), every event a stub leaves has
detail["stub"] == True, and make.run refuses to mix stubs with real mode (make.check_mode)."""
import json
import os
import shlex
import shutil
import socket
import subprocess
import urllib.request
from contextlib import contextmanager, redirect_stderr, redirect_stdout
from datetime import datetime, timezone
from io import StringIO
from pathlib import Path
from unittest import mock

import pytest

from eav import cli, eleven, make, narration_bundle, orchestrate
from eav.record import Record

from tests._media import sine_wav
from tests._shotflow import noise_png
from tests.test_cli import SOURCE
from tests.test_orchestrate import RATES, Title

REPO = Path(__file__).resolve().parents[4]
REAL_RATES = REPO / "production" / "audiovisual" / "rates.json"
FIXTURES = Path(__file__).resolve().parent / "fixtures" / "make"
NETWORK_MSG = "network in a no-spend test"
FORBIDDEN_PROGRAMS = ("modal", "gh", "curl")
OWNER = "the-owner"
FRAMES = {"title": "The Selfish Giant", "author": "Oscar Wilde"}


# ------------------------------------------------------------------------------------------------ no network, no spend
def _refuse(*a, **k):
    raise AssertionError(NETWORK_MSG)


def _argv_of(args, kwargs):
    argv = args[0] if args else kwargs.get("args")
    if isinstance(argv, (str, bytes, os.PathLike)):
        argv = shlex.split(os.fspath(argv)) if not isinstance(argv, bytes) else [argv.decode()]
    return [str(a) for a in (argv or [])]


@contextmanager
def network_blocked():
    """Sockets cannot connect, urlopen raises, and a subprocess of modal, gh, curl or `git push` raises."""
    real_init = subprocess.Popen.__init__

    def guarded(self, *args, **kwargs):
        argv = _argv_of(args, kwargs)
        prog = os.path.basename(argv[0]) if argv else ""
        if prog in FORBIDDEN_PROGRAMS or (prog == "git" and "push" in argv):
            raise AssertionError(f"{NETWORK_MSG}: {' '.join(argv[:3])}")
        return real_init(self, *args, **kwargs)

    with mock.patch.object(socket.socket, "connect", _refuse), \
            mock.patch.object(socket.socket, "connect_ex", _refuse), \
            mock.patch.object(socket, "create_connection", _refuse), \
            mock.patch.object(urllib.request, "urlopen", _refuse), \
            mock.patch.object(subprocess.Popen, "__init__", guarded):
        yield


@pytest.fixture
def no_network():
    """The guard as a fixture; tests/conftest.py applies it to every test_make* module."""
    with network_blocked():
        yield


def _in_process(argv):
    """The real cli.main in this process: (exit code, its output)."""
    out = StringIO()
    with redirect_stdout(out), redirect_stderr(out):
        code = cli.main([str(a) for a in argv])
    return code, out.getvalue()


def _stub_event(rec, stage, result, detail=None):
    rec.event(stage, result, {**(detail or {}), "stub": True})


# ------------------------------------------------------------------------------------------------ the stub runner
class StubRunner:
    """The runner `make.run(mode="dry_run")` takes. `stub = True` is what real mode refuses. A command with an entry in
    `effects` writes only the files and events the real command leaves (each event detail says "stub": true) and
    never starts a process; the others (init, plan, scene-timing, plan-shots, episodes --plan, shot-score) run the real
    in-process cli.main on the tmp root."""
    stub = True

    def __init__(self, harness=None, effects=None):
        self.h = harness
        self.calls = []
        self.effects = {"job": self._job, "modal-request": self._modal_request, "cue": self._cue, "film": self._film,
                        "qc": self._qc, "film-score": self._film_score, "scene-voice": self._scene_voice}
        self.effects.update(effects or {})

    def __call__(self, argv):
        argv = [str(a) for a in argv]
        self.calls.append(argv)
        effect = self.effects.get(argv[0])
        if effect is None or (argv[0] == "episodes" and "--approve" in argv):
            return _in_process(argv)
        effect(argv)
        return 0, f"stub {argv[0]}: ok"

    # -- effects: files and events only, never a provider --------------------------------------------------------
    def _opt(self, argv, flag, default=None):
        return argv[argv.index(flag) + 1] if flag in argv and argv.index(flag) + 1 < len(argv) else default

    def _root(self, argv):
        return Path(self._opt(argv, "--root"))

    def _job(self, argv):
        """job <kind> --root R ...: the job's own folder and a stub event; no notebook, no reservation."""
        root, kind = self._root(argv), argv[1]
        job_id = self._opt(argv, "--job-id", f"stub-{kind}")
        (root / "jobs" / job_id).mkdir(parents=True, exist_ok=True)
        (root / "jobs" / job_id / "stub.json").write_text(json.dumps({"stub": True, "kind": kind}), encoding="utf-8")
        _stub_event(Record.load(root), "job", "stub_built", {"job_id": job_id, "kind": kind})

    def _modal_request(self, argv):
        root = self._root(argv)
        job_id = self._opt(argv, "--job-id", "stub-modal")
        (root / "modal-requests").mkdir(parents=True, exist_ok=True)
        (root / "modal-requests" / f"{job_id}.json").write_text(json.dumps({"stub": True, "job_id": job_id}),
                                                              encoding="utf-8")
        _stub_event(Record.load(root), "modal_request", "filed", {"job_id": job_id})

    def _cue(self, argv):
        _stub_event(Record.load(self._root(argv)), "cue", "stub_done", {"argv": argv[1:]})

    def _film(self, argv):
        root = self._root(argv)
        out = root / "film" / "film-01" / "stub-film.mp4"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(b"stub film")
        _stub_event(Record.load(root), "film", "stub_assembled", {"path": out.name})

    def _qc(self, argv):
        _stub_event(Record.load(self._root(argv)), "qc", "pass", {"failed": []})

    def _film_score(self, argv):
        _stub_event(Record.load(self._root(argv)), "film_score", "stub_done", {"argv": argv[1:]})

    def _scene_voice(self, argv):
        """scene-voice <job> --film N: one tiny scene voice per scene of the film, as the real command leaves them."""
        root = self._root(argv)
        film = int(self._opt(argv, "--film", 1))
        rec = Record.load(root)
        fdir = root / "film" / cli._film_target(film)
        (fdir / "voice").mkdir(parents=True, exist_ok=True)
        for n, sc in enumerate(cli._plan(rec)["plan"]["films"][film - 1]["scenes"]):
            sine_wav(fdir / "voice" / f"{sc['scene_id']}.wav", 0.5, freq=220 + 10 * n)
        _stub_event(rec, "scene_voice", "built", {"job_id": argv[1] if len(argv) > 1 else None, "film": film})


# ------------------------------------------------------------------------------------------------ the stub providers
class StubProviders:
    """What root's lanes do at a provider wait, as files and events only: no network, no credit, no real ledger."""

    def __init__(self, harness):
        self.h = harness

    def eleven(self, h=None):
        """Acts as root on a narration wait: tiny takes, the narration job's import events, zero credits."""
        h = h or self.h
        rec = Record.load(h.root)
        target = cli._film_target(1)
        if cli._latest_job(rec, "narration", target) is not None:
            return None
        job_id = f"narration-{h.slug}-stub"
        out = h.root / "narration" / job_id
        out.mkdir(parents=True, exist_ok=True)
        keys = list(cli._unit_texts(rec, target))
        assert keys, "the plan has no voice units to narrate"
        for n, key in enumerate(keys):
            sine_wav(out / f"{key}.wav", 0.3, freq=200 + 10 * n)
        jdir = h.root / "jobs" / job_id
        jdir.mkdir(parents=True, exist_ok=True)
        import zipfile
        with zipfile.ZipFile(jdir / "inputs.zip", "w") as z:
            z.writestr("job.json", json.dumps({"kind": "narration", "job_id": job_id, "stub": True,
                                              "units": [{"unit_key": k} for k in keys], "cast": {"gated": True}}))
        manifest = jdir / "build-manifest.json"
        manifest.write_text(json.dumps({"job_id": job_id, "kind": "narration", "stub": True}), encoding="utf-8")
        notebook = jdir / "narration.ipynb"
        notebook.write_text("{}", encoding="utf-8")
        rec.add_artifact("colab_job", notebook, {
            "job_id": job_id, "job_kind": "narration", "forecast_units": 0, "month": "2026-12", "stub": True,
            "inputs_zip": f"jobs/{job_id}/inputs.zip", "manifest": f"jobs/{job_id}/build-manifest.json"})
        _stub_event(rec, "cli", "job_target", {"job_id": job_id, "target": target, "kind": "narration",
                                               "engine": "elevenlabs"})
        for p in sorted(out.iterdir()):
            rec.add_artifact("narration", p, {"job_id": job_id, "stub": True})
        _stub_event(rec, "import", "accepted", {"job_id": job_id, "credits": 0})
        return job_id

    def compute(self, h=None):
        """Fulfils a filed modal-request file or a colab_queued job with noise stills and the import event."""
        h = h or self.h
        done = []
        rec = Record.load(h.root)
        for p in sorted((h.root / "modal-requests").glob("*.json")) if (h.root / "modal-requests").is_dir() else []:
            job_id = p.stem
            if any(e["stage"] == "import" and e["detail"].get("job_id") == job_id for e in rec.data["events"]):
                continue
            noise_png(h.root / "stills" / job_id / f"{job_id}-1--c1.png", seed=len(done) + 1, size=(64, 36))
            _stub_event(rec, "import", "accepted", {"job_id": job_id})
            done.append(job_id)
        return done


# ------------------------------------------------------------------------------------------------ the scripted actors
class Actors:
    """Each actor writes only the record events and files its role writes today, through the real public writers
    (cli.main, the owner's approval files). `make` never calls one; only the test script does."""

    def __init__(self, harness):
        self.h = harness

    def _cli(self, *argv):
        code, out = _in_process(argv)
        assert code == 0, f"{argv[0]} exited {code}: {out}"
        return out

    # owner ----------------------------------------------------------------------------------------------------
    def owner(self, gate):
        h = self.h
        if gate == "G2":
            q = json.loads((h.root / "make" / "quote.json").read_text(encoding="utf-8"))
            extra = [] if q.get("complete") else ["--accept-incomplete"]
            return self._cli("make-quote", "--root", h.root, "--rates", h.rates, "--langs", ",".join(h.langs),
                             "--record", "--sha", q["sha256"], "--by", OWNER, "--quote", "go (scripted)", *extra)
        if gate == "G3":
            return self.owner_approves_narration()
        raise AssertionError(f"the scripted owner has no script for {gate}")

    def owner_approves_narration(self):
        """The owner's approval of exactly the current takes: a line in the owner's record and the v2 approval file."""
        h = self.h
        rec = Record.load(h.root)
        job = cli._latest_job(rec, "narration", cli._film_target(1))
        rows, _ = cli._job_units(rec, job)
        digest = cli._takes_digest(cli._takes_sha256(rec, job, list(rows)))
        owner_file = h.d / cli.OWNER_RECORD
        owner_file.parent.mkdir(parents=True, exist_ok=True)
        with open(owner_file, "a", encoding="utf-8") as f:
            f.write(f"- {OWNER}: approved narration {job['job_id']} takes {digest[:12]}\n")
        (h.root / "maison").mkdir(exist_ok=True)
        (h.root / "maison" / narration_bundle.APPROVAL_FILE).write_text(json.dumps({
            "schema": narration_bundle.APPROVAL_SCHEMA_V2, "edition_slug": h.slug,
            "jobs": [{"job_id": job["job_id"], "takes_set_sha256": digest}],
            "owner_listen": {"listened_in_full": True}}), encoding="utf-8")
        return digest

    # reviewer / root / operator: the scripts the film stages need (see Harness.drive for which are used) ---------
    def reviewer(self, scene, reviewer="reviewer"):
        return self._cli("plan-shots", "--root", self.h.root, "--film", 1, "--scene", scene, "--approve",
                         "--by", "claude", "--reviewer", reviewer)

    def root(self, text="root"):
        raise AssertionError("the scripted root writes adherence review files per scene; none is scripted for P1")

    def operator(self, scene):
        """The operator's paper edit of a scene (the plan-shots input file), written as Title.paper_edit writes it."""
        h = self.h
        shim = Title.__new__(Title)   # only the fields paper_edit reads: no init, no ledger, no second root
        shim.d, shim.root, shim.n = h.d, h.root, 0
        shim.fdir = h.root / "film" / "film-01"
        plan = json.loads((h.root / "plan.json").read_text(encoding="utf-8"))
        shim.scenes = {sc["scene_id"]: sc for sc in plan["plan"]["films"][0]["scenes"]}
        shim.sids = list(shim.scenes)
        shim.paper_edit(scene)
        bible = h.root / "specs" / "world-bible.json"
        bible.parent.mkdir(exist_ok=True)
        if not bible.exists():
            bible.write_text(json.dumps({"characters": {}}), encoding="utf-8")


# ------------------------------------------------------------------------------------------------ the harness
class Harness:
    """A fake checkout under tmp_path (production/audiovisual/<slug>, .git, a tmp rates.json, allowance ledger,
    ElevenLabs ledger and title-caps.json) and a dry-run title root marked make/DRY_RUN before anything else."""

    def __init__(self, tmp_path, golden_slug="the-selfish-giant", langs=("en",), now=None):
        self.d = Path(tmp_path)
        self.slug, self.langs = golden_slug, list(langs)
        self.now = now
        (self.d / ".git").mkdir(parents=True, exist_ok=True)
        self.av = self.d / "production" / "audiovisual"
        self.av.mkdir(parents=True, exist_ok=True)
        self.root = self.av / self.slug
        self.rates = self.av / "rates.json"
        self.ledger = self.av / "allowance-ledger.json"
        self.eleven_ledger = self.av / "elevenlabs-ledger.json"
        self.caps = self.av / "title-caps.json"
        self.source = self.d / f"{self.slug}.json"
        self._write_rates()
        self.ledger.write_text("[]", encoding="utf-8")
        self.eleven_ledger.write_text(json.dumps({"schema": eleven.LEDGER_SCHEMA, "rows": [], "batches": []}),
                                      encoding="utf-8")
        self.caps.write_text(json.dumps({self.slug: 60}), encoding="utf-8")
        fixture = FIXTURES / self.slug / "source.json"
        if fixture.is_file():
            shutil.copyfile(fixture, self.source)
        else:
            self.source.write_text(json.dumps({**SOURCE, "edition_id": f"e-{self.slug}"}), encoding="utf-8")
        marker = self.root / make.DRY_SENTINEL   # first: before any record exists in the root
        marker.parent.mkdir(parents=True, exist_ok=True)
        marker.write_text(json.dumps({"schema": "eav.make-dry-run/1", "slug": self.slug,
                                      "created_at": datetime.now(timezone.utc).isoformat()}), encoding="utf-8")
        logo, end = self.d / "logo.png", self.d / "end.png"
        logo.write_bytes(b"png")
        end.write_bytes(b"png")
        (self.root / "orchestrate.json").write_text(json.dumps({
            "rates": "../rates.json", **FRAMES, "logo": str(logo), "end_card": str(end), "burn": False,
            "parallel": 2}), encoding="utf-8")
        self.runner = StubRunner(self)
        self.providers = StubProviders(self)
        self.actors = Actors(self)
        self.runs = 0

    def _write_rates(self):
        rates = json.loads(REAL_RATES.read_text(encoding="utf-8"))   # read only: the tmp copy is what the run sees
        rates.pop("modal_title_cap_usd_overrides", None)
        for k, v in RATES.items():
            rates.setdefault(k, v)
        self.rates.write_text(json.dumps(rates), encoding="utf-8")

    # -- one run ---------------------------------------------------------------------------------------------
    def step(self) -> dict:
        """One `make.run(mode="dry_run", runner=StubRunner)`; the transcript row {run, stage, gate, waiting_on, next}."""
        self.runs += 1
        res = make.run(self.root, self.source, self.langs, rates_path=self.rates, runner=self.runner,
                       mode="dry_run", now=self.now or orchestrate.utcnow)
        st = res["state"]
        w = st["waiting"]
        return {"run": self.runs, "stage": st["stage"], "gate": w.get("gate"), "waiting_on": w["on"],
                "next": make.next_text(st)}

    def drive(self, until_gate="G6", max_runs=40) -> list:
        """Alternate step() with the actor or provider the row waits on, until the title waits at `until_gate`
        (or a wait no script covers), or max_runs. Returns the transcript rows."""
        rows = []
        for _ in range(max_runs):
            row = self.step()
            rows.append(row)
            gate, on = row["gate"], row["waiting_on"]
            if gate == until_gate:
                break
            if on == "owner" and gate in ("G2", "G3"):
                self.actors.owner(gate)
            elif row["stage"] == "narration" and on == "root":
                self.providers.eleven()
            elif row["stage"] == "voice_listen" and on == "owner":
                self.actors.owner("G3")
            elif row["stage"] == "film" and on == "operator" and "paper edit of scene" in row["next"]:
                self.actors.operator(row["next"].split("paper edit of scene ")[1].split()[0])
            elif gate == "G4" and on == "reviewer" and "--scene " in row["next"]:
                self.actors.reviewer(row["next"].split("--scene ")[1].split()[0].rstrip(";"))
            elif on == "compute":
                if not self.providers.compute():
                    break
            else:
                break   # a wait no script covers (film stages are scripted by the test that needs them)
        return rows
