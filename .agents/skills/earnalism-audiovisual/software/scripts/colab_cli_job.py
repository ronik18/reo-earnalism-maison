#!/usr/bin/env python3
"""Write ONE self-contained Python file for a staged Colab job, to run unattended with Google's `colab` CLI
(`colab exec -s NAME -f JOB.colab.py`, or `colab run`) on a fresh Colab VM: no Drive, no browser.

usage: python3 colab_cli_job.py --root TITLE_ROOT --job JOB_ID --out DIR            writes DIR/JOB_ID.colab.py (mode 0600)
       python3 colab_cli_job.py --root TITLE_ROOT --job JOB_ID --out DIR --dry-run  prints what would be written
       python3 colab_cli_job.py --root TITLE_ROOT --job JOB_ID --check              checks only, writes nothing

The job must be built and staged for the R2 exchange (`exchange-stage ... --signed`, references/colab-exchange.md): its folder
holds <kind>.ipynb, inputs.zip, build-manifest.json and exchange.json. The generated file embeds the notebook's own cells,
unchanged, and runs them the way eav/modal_run.py does: `RUN = True` is set by the runner (the inert `RUN = False` cell is
left out), so the job's hard stop, re-run guard and sha256 checks are exactly the notebook's. It fakes only the Colab-only
calls: `drive.mount` is a no-op, the job folder is local to the VM, and exchange.json is written there from the text embedded
in the file, so the notebook downloads inputs.zip from, and PUTs outputs.tar to, the signed R2 URLs as it does in a browser.
`runtime.unassign` is the notebook's hard stop: it ends the cells (it does not delete the VM; the driver runs `colab stop`).

The file holds the two signed URLs (short-lived capabilities): it is written 0600 and never overwritten, nothing here prints
the URLs, and the output folder may not be inside a git work tree. Delete the file after the run.
Refused (exit 2, nothing written): an unsupported job kind, a job not staged, an exchange that expires within 2 h or before
the hard stop, a notebook that differs from its build manifest (sha256, hard stops, GPU floor), a model that needs an
HF_TOKEN secret, an existing output path.
"""
import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from eav import exchange, modal_run  # noqa: E402  (stdlib-only modules)

BUILD_SCHEMA = "earnalism.audiovisual-build.v1"
SUPPORTED = tuple(k for k in modal_run.RUNNABLE_KINDS if k in exchange.KINDS)
WORK_DEFAULT = "/content/eav-jobs"
SLACK_S = modal_run.SETUP_S + 300   # install, model download and the notebook's own 300 s margin, on top of its hard stop


class Refused(Exception):
    """A refusal: the message says why and what to do; nothing was written."""


def _sha256(path: Path) -> str:
    import hashlib
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _json(path: Path, what: str):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise Refused(f"{what} is not readable ({path.name}): {e}") from None


def inspect_job(root: Path, job_id: str, now: datetime = None) -> dict:
    """Everything the checks establish, or Refused. No file is written; no URL is returned in a message."""
    now = now or datetime.now(timezone.utc)
    jobdir = Path(root) / "jobs" / job_id
    if not jobdir.is_dir():
        raise Refused(f"no such job: {jobdir} does not exist (build it with `eav job <kind>` first)")
    build = _json(jobdir / "build-manifest.json", "the build manifest")
    if not isinstance(build, dict) or build.get("schema") != BUILD_SCHEMA or build.get("job_id") != job_id:
        raise Refused(f"{jobdir.name}/build-manifest.json is not the build manifest of {job_id}")
    kind = build.get("kind")
    if kind not in SUPPORTED:
        raise Refused(f"{kind} jobs cannot run this way: only {', '.join(SUPPORTED)} (reel_clips has the Wan batch "
                      "builder's own route; sfx is a CPU job whose notebook fetches from Wikimedia Commons)")
    notebook = jobdir / f"{kind}.ipynb"
    if not notebook.is_file():
        raise Refused(f"{notebook.name} is missing from {jobdir}")
    if _sha256(notebook) != build.get("notebook_sha256"):
        raise Refused(f"{notebook.name} differs from its build manifest (notebook_sha256); never run a notebook that "
                      "changed since it was built: report this, do not rebuild to get past it")
    try:
        cells = modal_run.extract_cells(notebook)
    except ValueError as e:
        raise Refused(str(e)) from None
    config = modal_run.read_config(cells[0])
    if config["JOB_ID"] != job_id or config["KIND"] != kind \
            or config["INPUT_ZIP_SHA256"] != build.get("inputs_sha256"):
        raise Refused(f"the notebook's config cell (job, kind, inputs sha256) differs from the build manifest of {job_id}")
    deadline = int(config["DEADLINE_SECONDS"])
    l4 = ((build.get("gpu") or {}).get("l4_settings") or {}).get("deadline_seconds")
    want_fallback = int(l4) if l4 else int(build["deadline_seconds"])
    have_fallback = int(config.get("FALLBACK_DEADLINE_SECONDS", deadline))
    if deadline != int(build["deadline_seconds"]) or have_fallback != want_fallback \
            or int(config.get("MIN_VRAM_GIB", 0)) != int(build.get("min_vram_gib") or 0):
        raise Refused(f"the notebook's hard stops ({deadline} s, L4 {have_fallback} s) or GPU floor differ from its build "
                      "manifest; never run a notebook that changed since it was built")
    repo = modal_run.gated_model_repo(notebook)
    if repo:
        raise Refused(f"{repo} is gated: it needs an accepted-terms HF_TOKEN, which a headless colab VM cannot hold "
                      "(no Colab secret, and the token must not be embedded); run this job in the browser notebook")
    zip_path = jobdir / "inputs.zip"
    if zip_path.is_file() and _sha256(zip_path) != build.get("inputs_sha256"):
        raise Refused("inputs.zip differs from its build manifest")
    ex_path = jobdir / exchange.FILENAME
    if not ex_path.is_file():
        raise Refused(f"job {job_id} is not staged for the exchange: {ex_path.name} is missing "
                      "(run `exchange-stage` and `exchange-stage --signed`, references/colab-exchange.md)")
    ex_text = ex_path.read_text(encoding="utf-8")
    ex = _json(ex_path, "the exchange")
    if not isinstance(ex, dict) or ex.get("schema") != exchange.SCHEMA or ex.get("job_id") != job_id:
        raise Refused(f"{ex_path.name} belongs to a different job (or has the wrong schema); ask for this job's exchange")
    ins, outs = ex.get("inputs"), ex.get("outputs")
    if not (isinstance(ins, dict) and isinstance(outs, dict) and isinstance(ins.get("url"), str)
            and isinstance(outs.get("url"), str) and isinstance(outs.get("headers"), dict)):
        raise Refused(f"{ex_path.name} lacks the inputs/outputs requests")
    if ins.get("sha256") != build.get("inputs_sha256"):
        raise Refused(f"{ex_path.name} inputs sha256 differs from the build manifest")
    try:
        expires = datetime.fromisoformat(str(ex["expires_at"]).replace("Z", "+00:00"))
        if expires.tzinfo is None:
            raise ValueError("no time zone")
    except (KeyError, ValueError) as e:
        raise Refused(f"{ex_path.name} expires_at is unreadable: {e}") from None
    left = (expires - now).total_seconds()
    reserve = int(config.get("MANIFEST_RESERVE_S", 60))
    hard = max(deadline, have_fallback) + reserve + SLACK_S
    need, why = max(exchange.MIN_VALIDITY_S, hard), "2 h minimum"
    if hard > exchange.MIN_VALIDITY_S:
        why = "the job's hard stop plus set-up and the notebook's margin"
    if left < need:
        raise Refused(f"exchange.json expires in {left / 3600:.1f} h; this job needs at least {need / 3600:.1f} h "
                      f"({why}): re-sign them (`exchange-stage --signed`)")
    return {"job_id": job_id, "kind": kind, "title": build.get("title"), "jobdir": jobdir, "notebook": notebook,
            "notebook_sha256": build["notebook_sha256"], "cells": cells, "exchange_text": ex_text,
            "expires_at": expires, "hours_left": left / 3600, "deadline_seconds": deadline,
            "fallback_deadline_seconds": have_fallback, "min_vram_gib": int(build.get("min_vram_gib") or 0),
            "gpu": build.get("gpu"), "model": (build.get("model") or {}).get("repo")}


def refuse_output(path: Path):
    if path.exists() or path.is_symlink():
        raise Refused(f"{path} exists; it is never overwritten (delete it yourself if it is yours)")
    probe = path.parent
    while not probe.exists() and probe != probe.parent:
        probe = probe.parent
    for d in (probe.resolve(), *probe.resolve().parents):
        if (d / ".git").exists():
            raise Refused(f"{path.parent} is inside a git work tree ({d}); the file holds signed URLs and must never be "
                          "committed: write it outside the repository")


# ---------------------------------------------------------------------------------------------- the generated file
HEADER = '''#!/usr/bin/env python3
# Earnalism %(kind)s job %(job_id)s, as one file for `colab exec -f` (generated by scripts/colab_cli_job.py; do not edit).
# SECRET: this file holds two signed R2 URLs (GET inputs.zip, PUT outputs.tar), valid until %(expires)s.
# Keep it mode 0600, never commit, paste or print it, and delete it after the run.
# Run:  colab new -s %(job_id)s --gpu A100   (else --gpu L4)   then   colab exec -s %(job_id)s -f %(job_id)s.colab.py --timeout 0
# ALWAYS finish with `colab stop -s %(job_id)s`: the notebook's hard stop ends the cells, not the VM.
import hashlib, json, os, re, sys, tempfile, threading, time, types, _thread
import importlib.machinery
from pathlib import Path

JOB_ID = %(job_id_r)s
KIND = %(kind_r)s
NOTEBOOK_SHA256 = %(nb_sha_r)s   # the sha256 of the notebook these cells came from (equals its build manifest)
EXPIRES_AT = %(expires_r)s
EXCHANGE_JSON = %(exchange_r)s   # exactly the exchange.json `exchange-stage` wrote: the signed URLs
'''

SHIM = '''
# --- colab shim: the Colab-only calls the notebook makes, with no Drive and no browser -------------------------------
class _drive:
    mounted = []

    @staticmethod
    def mount(path, *args, **kwargs):   # no-op: the job folder is local to this VM (see _stage)
        _drive.mounted.append(path)


# interrupt_main() cannot wake a blocking call (a download, a CUDA call): if the cells have not ended this long after the
# hard stop, the process exits (status 3) so the stop is a stop. Only the tests change the 60 s.
_KILL_AFTER_S = float(os.environ.get("EAV_COLAB_KILL_AFTER_S") or 60)


def _kill():
    sys.stderr.write("HARD STOP: the cells did not end within %g s of the notebook's hard stop; exiting the process\\n"
                     % _KILL_AFTER_S)
    sys.stderr.flush()
    os._exit(3)


class _runtime:
    """unassign() is the notebook's hard stop (its Timer thread calls it). It does not delete the VM (the driver runs
    `colab stop`); it ends the cells, as unassigning a Colab runtime ends the notebook, so a stuck item cannot run on."""
    stopped = False
    closed = False   # set once the cells are over: a later stop does nothing
    lock = threading.Lock()
    interrupted = threading.Event()
    kill_timer = None

    @staticmethod
    def unassign():
        with _runtime.lock:
            if _runtime.closed:
                return
            _runtime.stopped = True
        sys.stdout.flush()
        sys.stderr.flush()
        if threading.current_thread() is not threading.main_thread():
            _runtime.kill_timer = threading.Timer(_KILL_AFTER_S, _kill)
            _runtime.kill_timer.daemon = True
            _runtime.kill_timer.start()
            _thread.interrupt_main()
            _runtime.interrupted.set()
            return
        _runtime.interrupted.set()
        raise SystemExit("runtime unassigned")


def _install_shim():
    """google.colab = the shim (drive, runtime; no userdata, so the notebook's guarded secret read falls back to
    $HF_TOKEN). The real `google` namespace package, if any, is kept: protobuf and the auth libraries live in it."""
    mod = types.ModuleType("google.colab")
    mod.__spec__ = importlib.machinery.ModuleSpec("google.colab", None)   # find_spec("google.colab") must not raise
    mod.drive, mod.runtime = _drive, _runtime
    pkg = sys.modules.get("google") or types.ModuleType("google")
    if not hasattr(pkg, "__path__"):
        pkg.__path__ = []
    if getattr(pkg, "__spec__", None) is None:
        pkg.__spec__ = importlib.machinery.ModuleSpec("google", None, is_package=True)
    saved = {name: sys.modules.get(name) for name in ("google", "google.colab")}
    sys.modules["google"], sys.modules["google.colab"] = pkg, mod
    return saved


def _restore_modules(saved):
    for name, old in saved.items():
        if old is None:
            sys.modules.pop(name, None)
        else:
            sys.modules[name] = old
# --- end colab shim ---------------------------------------------------------------------------------------------------
'''

CELLS_MARK = "\n# --- notebook cells: the job notebook's own code cells, in order, without the inert `RUN = False` cell -------------\n"

RUNNER = '''
# --- runner -----------------------------------------------------------------------------------------------------------
_UPLOAD = re.compile(r"outputs\\.tar upload: HTTP (\\d+)")


class _Tee:
    """Passes text through, hides the signed URLs if one ever reaches it, and notes the notebook's upload status line."""

    def __init__(self, stream, secrets):
        self._s, self._secrets, self._buf, self.upload_status = stream, secrets, "", None

    def write(self, text):
        if not isinstance(text, str):
            return self._s.write(text)
        for secret in self._secrets:
            text = text.replace(secret, "<signed-url>")
        *lines, self._buf = (self._buf + text).split("\\n")
        self._buf = self._buf[-4096:]
        for line in lines:
            m = _UPLOAD.match(line)
            if m:
                self.upload_status = int(m.group(1))
        return self._s.write(text)

    def __getattr__(self, name):
        return getattr(self._s, name)


def _work_dir():
    base = os.environ.get("EAV_COLAB_WORK") or (%(work_r)s if os.path.isdir("/content")
                                              else os.path.join(tempfile.gettempdir(), "eav-jobs"))
    return Path(base) / JOB_ID


def _stage(work, g):
    """After the config cell: the job folder is local, exchange.json (the signed URLs) goes in it, mode 0600."""
    if g.get("JOB_ID") != JOB_ID or g.get("KIND") != KIND:
        raise RuntimeError("the config cell is not job %%s (%%s)" %% (JOB_ID, KIND))
    g["DRIVE_JOB_DIR"] = str(work)
    path = work / "exchange.json"
    fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(EXCHANGE_JSON)
    os.chmod(str(path), 0o600)


def _heartbeat(stop, t0):
    while not stop.wait(300):   # a line every 5 minutes: a long silent stretch (model download, generation) is not a hang
        print("colab_cli_job: %%s still running, %%d s" %% (JOB_ID, time.time() - t0), flush=True)


def _manifest_status(work):
    try:
        return json.loads((work / "manifest.json").read_text(encoding="utf-8")).get("status")
    except (OSError, ValueError):
        return None


def _main():
    work = _work_dir()
    work.mkdir(parents=True, exist_ok=True)
    os.chmod(str(work), 0o700)
    exchange = json.loads(EXCHANGE_JSON)
    secrets = [u for u in (exchange["inputs"]["url"], exchange["outputs"]["url"]) if u]
    real_out, real_err = sys.stdout, sys.stderr
    out = sys.stdout = _Tee(real_out, secrets)
    sys.stderr = _Tee(real_err, secrets)
    stop_beat = threading.Event()
    t0 = time.time()
    threading.Thread(target=_heartbeat, args=(stop_beat, t0), daemon=True).start()
    g = {"__name__": "__main__", "RUN": True, "HARD_STOPPED": False}
    saved = _install_shim()
    finished = failed = False
    try:
        try:
            try:
                for i, source in enumerate(CELLS):
                    if _runtime.stopped:   # the stop fired between cells: no later cell starts
                        raise SystemExit("runtime unassigned")
                    exec(compile(source, "<eav cell %%d>" %% i, "exec"), g)
                    if i == 0:
                        _stage(work, g)
                finished = True
            finally:
                guard = g.get("STOP_GUARD")
                if guard is not None:
                    guard.cancel()
                beat = g.get("HEARTBEAT_STOP")
                if beat is not None:
                    beat.set()
                with _runtime.lock:   # from here a stop does nothing; one already under way is awaited
                    _runtime.closed = True
                    stopping = _runtime.stopped
                if stopping:
                    _runtime.interrupted.wait(5.0)
                    for _ in range(10):
                        time.sleep(0.01)
                sys.stdout.flush()
        except (SystemExit, KeyboardInterrupt):
            if not _runtime.stopped:
                raise
        except Exception:   # a cell failed: show its traceback with the signed URLs hidden, then fail below
            import traceback
            text = traceback.format_exc()
            for secret in secrets:
                text = text.replace(secret, "<signed-url>")
            sys.stderr.write(text)
            failed = True
    finally:
        stop_beat.set()
        if _runtime.kill_timer is not None:   # the main thread is out of the cells: the stop worked
            _runtime.kill_timer.cancel()
        _restore_modules(saved)
        sys.stdout, sys.stderr = real_out, real_err
    if _runtime.stopped and not finished:
        raise RuntimeError("HARD STOP: the notebook's own hard stop ended %%s before it finished; nothing was uploaded. "
                           "Next: colab stop -s %%s; the controller closes the job with the CU Colab shows" %% (JOB_ID, JOB_ID))
    if failed:
        raise RuntimeError("%%s: a notebook cell failed (traceback above, signed URLs hidden); nothing was imported. "
                           "Next: colab stop -s %%s; the controller closes the job with the CU Colab shows" %% (JOB_ID, JOB_ID))
    if out.upload_status != 200:
        raise RuntimeError("the outputs.tar PUT did not print 'HTTP 200' (saw %%r); the outputs are only on this VM. "
                           "Do not stop it before telling the controller" %% (out.upload_status,))
    status = _manifest_status(work)
    if status != "COMPLETE":
        raise RuntimeError("%%s: outputs.tar was uploaded (HTTP 200) but the manifest says %%s (INCOMPLETE: the hard stop "
                           "left items undone); `exchange-collect` will hold it: close it with the CU Colab shows, "
                           "then run `colab stop -s %%s`" %% (JOB_ID, status, JOB_ID))
    print("colab_cli_job: %%s done in %%d s: outputs.tar uploaded (HTTP 200), manifest COMPLETE. Now: colab stop -s %%s; "
          "the controller runs exchange-collect" %% (JOB_ID, time.time() - t0, JOB_ID))


if __name__ == "__main__":
    _main()
'''


def render(info: dict) -> str:
    head = HEADER % {"kind": info["kind"], "job_id": info["job_id"], "expires": info["expires_at"].isoformat(),
                     "job_id_r": repr(info["job_id"]), "kind_r": repr(info["kind"]),
                     "nb_sha_r": repr(info["notebook_sha256"]), "expires_r": repr(info["expires_at"].isoformat()),
                     "exchange_r": repr(info["exchange_text"])}
    cells = "CELLS = [\n" + "".join(f"    # cell {i}\n    {src!r},\n" for i, src in enumerate(info["cells"])) + "]\n"
    text = head + SHIM + CELLS_MARK + cells + RUNNER % {"work_r": repr(WORK_DEFAULT)}
    compile(text, f"{info['job_id']}.colab.py", "exec")   # a generator bug must never reach the owner's VM
    return text


def describe(info: dict, target: Path = None) -> str:
    gpu = info["gpu"] or {}
    lines = [f"job {info['job_id']} ({info['kind']}, model {info['model']}): {len(info['cells'])} notebook cells",
             f"notebook sha256 {info['notebook_sha256']} (equals its build manifest)",
             f"hard stop {info['deadline_seconds']} s (L4 {info['fallback_deadline_seconds']} s); GPU floor "
             f"{info['min_vram_gib']} GiB; build prefers {gpu.get('preferred', 'any')}, fallback {gpu.get('fallback')}",
             f"exchange staged: URLs valid until {info['expires_at'].isoformat()} ({info['hours_left']:.1f} h left)"]
    if target is not None:
        lines.append(f"output: {target} (mode 0600)")
    return "\n".join(lines)



# Opt-in Section S allocation only; never exec, stage, release, generate or fall back.
NO_GPU_CONFIRMATIONS = frozenset({"POST_REQUEST_ASSIGNMENT_LIST_EMPTY"})
_ALLOCATION_FACTS = ("gpu_allocated", "model_loaded", "generation_started", "attempt_marker_possible")


def _unknown_allocation():
    return {"outcome": "UNKNOWN", **dict.fromkeys(_ALLOCATION_FACTS, False),
            "evidence_status": "UNKNOWN", "confirmation": None, "evidence_sha256": None}


def _listing_reading(reading, *, not_before, now):
    """Only a timestamp and account-wide count; no DTO, identity, address or raw error."""
    from datetime import timedelta
    from eav import colab_jobs as jobs
    keys = {"schema", "observed_at", "readable", "assignment_count"}
    if not isinstance(reading, dict) or set(reading) != keys or reading["schema"] != jobs.SECTION_S_LISTING_SCHEMA:
        return None
    try:
        at = datetime.fromisoformat(reading["observed_at"])
        if at.utcoffset() != timedelta(0) or not not_before <= at <= now or type(reading["readable"]) is not bool:
            return None
    except (ValueError, TypeError):
        return None
    count = reading["assignment_count"]
    if (reading["readable"] and (type(count) is not int or count < 0)) or (not reading["readable"] and count is not None):
        return None
    digest = jobs.section_s_reading_hash(reading)   # the one canonical serialisation, shared with the void command
    return {"at": at, "readable": reading["readable"], "empty": reading["readable"] and count == 0,
            "nonempty": reading["readable"] and count > 0, "evidence_sha256": digest, "reading": dict(reading)}


def _request_reading(reading):
    """Qualified injected allocation result, not an exit code or an arbitrary session listing."""
    import re
    if not isinstance(reading, dict) or set(reading) != {"returned_assignment", "evidence_sha256"}:
        return None
    if type(reading["returned_assignment"]) is not bool:
        return None
    digest = reading["evidence_sha256"]
    if reading["returned_assignment"]:
        if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
            return None
    elif digest is not None:
        return None
    return dict(reading)



# SR5-02: what counts as a readable EMPTY listing depends on the installed SDK. An HTTP 200 with an empty body that the SDK
# turns into [] is unreadable (see observe_existing_client and its test), and so is a typed reply that was not explicitly
# given its route's list field (_listed_length); only an explicit list is read as a verified listing. LIVE_QUALIFICATION_MUST_SHOW: on the exact SDK recorded
# in the start event (sdk_version, sdk_sha256), an HTTP 200 with an empty body yields readable false, and a real empty
# account yields readable true with count 0. Until that is recorded, the SDK identity is only evidence, not qualification.
LIVE_QUALIFICATION_MUST_SHOW = "empty-body HTTP 200 on the exact recorded SDK yields readable false"


def _recorded_paths(dist):
    """The relative paths a distribution's RECORD lists (read from the RECORD text itself: dist.files drops listed files
    that are absent, which would hide an unreadable .py file)."""
    import csv
    text = dist.read_text("RECORD")
    if not isinstance(text, str):
        return []
    return [row[0] for row in csv.reader(text.splitlines()) if row and row[0]]


def sdk_identity_of(client):
    """{"version", "sha256"} of the ONE installed distribution that owns the module defining the client's class, or None.
    The owner is found by file path through importlib.metadata's file records (never by the top-level package name): exactly
    one distribution must list the module's file, otherwise None (zero or two owners). The version is that distribution's
    own. The sha256 is a digest over the distribution's whole recorded file list: sorted relative paths, each with the
    file's sha256 (regenerable __pycache__ and .pyc entries and unlisted or absent non-.py files are left out); an
    unreadable listed .py file gives None. A change to any module of the distribution, a base class included, changes it."""
    import hashlib
    import importlib.metadata as md
    import inspect
    module = inspect.getmodule(type(client))
    path = getattr(module, "__file__", None)
    if module is None or not isinstance(path, str) or not path:
        return None
    try:
        target = Path(path).resolve()
        owners = []
        for dist in md.distributions():
            for entry in _recorded_paths(dist):
                try:
                    if Path(dist.locate_file(entry)).resolve() == target:
                        owners.append(dist)
                        break
                except OSError:
                    continue
        if len(owners) != 1:
            return None
        dist = owners[0]
        version = dist.version
        if not isinstance(version, str) or not version.strip():
            return None
        lines = []
        for rel in sorted(set(_recorded_paths(dist))):
            entry = rel
            if "__pycache__/" in rel or rel.endswith(".pyc"):
                continue
            file = Path(dist.locate_file(entry))
            try:
                digest = hashlib.sha256(file.read_bytes()).hexdigest()
            except OSError:
                if rel.endswith(".py"):
                    return None
                continue
            lines.append(f"{rel}\0{digest}\n")
        if not lines:
            return None
        return {"version": version, "sha256": hashlib.sha256("".join(lines).encode()).hexdigest()}
    except Exception:
        return None


def make_listing_observer(client):
    """The production listing observer for one existing client: calls observe_existing_client(client) and carries the
    SDK identity of that same client object as `sdk_identity()`, which allocate_section_s reads before any request."""
    def observer(*, purpose):
        return observe_existing_client(client, purpose=purpose)
    observer.sdk_identity = lambda: sdk_identity_of(client)
    return observer


def _sdk_identity_checked(provider):
    import re
    try:
        found = provider()
    except Exception:
        found = None
    if (not isinstance(found, dict) or set(found) != {"version", "sha256"} or not isinstance(found["version"], str)
            or not found["version"].strip() or not isinstance(found["sha256"], str)
            or not re.fullmatch(r"[0-9a-f]{64}", found["sha256"])):
        raise Refused("the SDK version and file hash cannot be determined; no start or request")
    return dict(found)


_LISTING_FIELDS = ("runtimes", "assignments")   # the public route's list field and the tunnel route's


def _listed_length(reply, schema):
    """How many entries a typed listing reply EXPLICITLY carried, or None when it cannot be read as a listing: the reply is
    of the requested schema, that schema has exactly one of the route's list fields, the reply was given that field (not
    filled in by a default: the SDK's public model defaults `runtimes` to None and ignores unknown keys, so {}, null and an
    unrelated object would otherwise collapse to []) and its value is a list."""
    if reply is None or not isinstance(schema, type) or not isinstance(reply, schema):
        return None
    declared = getattr(schema, "model_fields", None)
    if declared is None:
        declared = getattr(schema, "__fields__", None)
    if not isinstance(declared, dict):   # a schema that cannot say which fields were given cannot prove an empty list
        return None
    names = [n for n in _LISTING_FIELDS if n in declared]
    if len(names) != 1:
        return None
    given = getattr(reply, "model_fields_set", None)
    if given is None:
        given = getattr(reply, "__fields_set__", None)
    if given is None or names[0] not in given:
        return None
    value = getattr(reply, names[0], None)
    return len(value) if isinstance(value, list) else None


def observe_existing_client(client, *, purpose):
    """Read-only account count from an ALREADY valid, authenticated, exclusive SDK Client.

    Never bootstrap through common/auth/state/history. The caller establishes existing
    valid authentication; settings_store must be None to prevent SDK auth-error writes.
    purpose is only a label: the supported listing is account-wide and unfiltered.
    No DTO fields, address, token, cookie, history or raw diagnostics leave this call.
    """
    import contextlib
    import logging
    result = {"schema": "eav.colab-assignment-list/1", "observed_at": None,
              "readable": False, "assignment_count": None}
    prior_logging = logging.root.manager.disable
    original, installed = None, False
    try:
        logging.disable(sys.maxsize)
        with open(os.devnull, "w") as sink, contextlib.redirect_stdout(sink), contextlib.redirect_stderr(sink):
            try:
                if getattr(client, "settings_store", object()) is None:
                    original = client._issue_request
                    replies = []  # listed lengths (or None) only, never response objects
                    def checked(*args, **kwargs):
                        try:
                            reply = original(*args, **kwargs)
                        except BaseException:   # a failed request the client swallows still makes the reading unreadable
                            replies.append(None)
                            raise
                        replies.append(_listed_length(reply, kwargs.get("schema")))
                        return reply
                    if callable(original):
                        client._issue_request = checked
                        installed = True
                        assigned = client.list_assignments()
                        # SDK may normalize HTTP200 empty-body/None or a missing list to []; that is unreadable, and
                        # so is an empty result over a reply that did list something.
                        if (replies and all(n is not None for n in replies) and isinstance(assigned, list)
                                and (assigned or not any(replies))):
                            result.update(readable=True, assignment_count=len(assigned))
            except BaseException:
                result.update(readable=False, assignment_count=None)
            finally:
                if installed:
                    try:
                        client._issue_request = original
                    except BaseException:
                        result.update(readable=False, assignment_count=None)
    except BaseException:
        result.update(readable=False, assignment_count=None)
    finally:
        logging.disable(prior_logging)
    result["observed_at"] = datetime.now(timezone.utc).isoformat()
    return result


def allocate_section_s(record, ledger, job_id, dispatcher, *, runner, listing_observer, sdk_identity=None,
                       clock=None, sleep=None, outcome_path=None):
    """One exclusive allocation-only leg. Production observers need independent qualification.

    Account-wide emptiness replaces flow matching. Unknown/nonempty stops without
    releasing anything. Synthetic observer receipts qualify tests, never the provider.
    """
    import time
    import subprocess
    import uuid
    from datetime import timedelta
    from eav import colab_jobs as jobs
    clock, sleep = clock or (lambda: datetime.now(timezone.utc)), sleep or time.sleep
    if not callable(runner) or not callable(listing_observer) or not isinstance(dispatcher, str) or not dispatcher.strip():
        raise Refused("qualified injected allocation and listing capabilities plus dispatcher required")
    # SR5-02/SR5D-03: the identity is the one the listing observer reports for the client it actually uses
    # (listing_observer.sdk_identity()); a separately injected `sdk_identity` is kept only as a source that observed value is
    # compared against (it must be equal), never as the identity itself. Checked before any request, and again before each one.
    own = getattr(listing_observer, "sdk_identity", None)
    def current_sdk():
        found = _sdk_identity_checked(own if callable(own) else (lambda: None))
        if sdk_identity is not None:
            if not callable(sdk_identity) or _sdk_identity_checked(sdk_identity) != found:
                raise Refused("the injected SDK identity differs from the one the listing observer's client reports")
        return found
    sdk = current_sdk()
    def utc():
        value = clock()
        if not isinstance(value, datetime) or value.utcoffset() != timedelta(0):
            raise Refused("allocation clock must be UTC")
        return value
    def seen(result):
        return [e.get("detail") or {} for e in record.data.get("events", [])
                if e.get("stage") == "job" and e.get("result") == result
                and (e.get("detail") or {}).get("job_id") == job_id]
    def preflight():  # caller holds existing Section S lock
        _, run = jobs._section_s_registered_job(record, job_id)
        if run is None or run["route"] != "colab" or run["state"] != "built":
            raise Refused("allocation needs the registered built Colab run")
        prior = jobs._section_s_packet(record, run)
        jobs.section_s_reservation(record, ledger, job_id)
        return prior
    def observe(purpose, not_before):
        began = utc()
        try:
            reading = listing_observer(purpose=purpose)
        except Exception:
            return None
        return _listing_reading(reading, not_before=max(began, not_before), now=utc())
    with jobs._section_s_lock(record):
        preflight()
        if seen("section_s_colab_start") or seen("section_s_allocation_attempt"):
            raise Refused("allocation already started; reconcile, never restart")
        rel = outcome_path or f"jobs/{job_id}/section-s-allocation-outcome.json"
        if jobs._section_s_root_file(record, rel).exists():
            raise Refused("allocation outcome already exists")
        readings_rel = jobs.section_s_readings_rel(rel)
        if jobs._section_s_root_file(record, readings_rel).exists():
            raise Refused("allocation readings file already exists")
    initial = observe("prestart", utc())
    if initial is None or not initial["empty"]:
        raise Refused("account-wide preliminary listing unreadable or nonempty; no start or allocation")
    with jobs._section_s_lock(record):
        prior = preflight()
        if seen("section_s_colab_start") or seen("section_s_allocation_attempt"):
            raise Refused("allocation already started; reconcile, never restart")
        identity = {"job_id": job_id, "authority_sha256": jobs._SECTION_S_AUTHORITY,
                    "input_zip_sha256": prior["inputs_sha256"], "dispatcher": dispatcher,
                    "route": "colab", "allocation_only": True}
        dispatches = seen("section_s_dispatch")
        if dispatches and (len(dispatches) != 1 or dispatches[0] != identity):
            raise Refused("allocation dispatcher binding differs")
        if not dispatches:
            record.event("job", "section_s_dispatch", identity)
        start_id, started = uuid.uuid4().hex, utc()
        common = {**identity, "start_id": start_id, "client_sha256": _sha256(Path(__file__))}
        record.event("job", "section_s_colab_start", {**common, "started_at": started.isoformat(),
                     "sdk_version": sdk["version"], "sdk_sha256": sdk["sha256"],
                     "precondition_at": initial["at"].isoformat(), "precondition_evidence_sha256": initial["evidence_sha256"]})
    attempts, previous, readings = [], started, []
    for number in range(1, 7):
        if number > 1:
            sleep(210)
        began = utc()
        if began < previous + (timedelta(seconds=210) if number > 1 else timedelta(0)):
            raise Refused("allocation times backwards or next request less than210s after confirmation")
        if current_sdk() != sdk:
            raise Refused("the SDK identity changed since the start event; no request")
        with jobs._section_s_lock(record):
            preflight()
            starts = seen("section_s_colab_start")
            if len(starts) != 1 or starts[0].get("start_id") != start_id or len(seen("section_s_allocation_attempt")) != number - 1:
                raise Refused("allocation sequence changed before request")
        try:
            returned = runner(["colab", "new", "-s", job_id, "--gpu", "A100", "--high-mem"],
                env_overrides={"COLAB_CLI_ASSIGN_RETRIES": "0"})
        except (TimeoutError, subprocess.TimeoutExpired):
            # SR5-04: a timed-out or killed request may still have created an assignment on the provider's side, so it
            # is UNKNOWN whatever a later listing shows. Relax this only with recorded live evidence that a timeout
            # cancels the request on the provider's side.
            returned = None
        except Exception:
            returned = None
        finally:
            request_ended = utc()  # capture the actual return/exception, before parsing or listing waits
        request = _request_reading(returned)
        ended = request_ended
        if ended < began:
            raise Refused("allocation completion precedes start; outcome unknown")
        reading, listing = _unknown_allocation(), None
        if request is not None and request["returned_assignment"]:
            reading.update(outcome="GPU_ALLOCATED", gpu_allocated=True, evidence_status="CONFIRMED",
                           evidence_sha256=request["evidence_sha256"])
        elif request is not None:
            sleep(30)
            listing = observe("postrequest", request_ended + timedelta(seconds=30))
            if listing is not None:
                ended = listing["at"]
                reading["evidence_sha256"] = listing["evidence_sha256"]
                if listing["empty"]:
                    reading.update(outcome="NO_GPU_CONFIRMED", evidence_status="CONFIRMED",
                                   confirmation="POST_REQUEST_ASSIGNMENT_LIST_EMPTY")
                    readings.append(listing["reading"])
            else:
                ended = utc()
        event = {**common, "attempt": number, "started_at": began.isoformat(),
                  "request_ended_at": request_ended.isoformat(), "at": ended.isoformat(),
                 **reading, "units_accruing_from": began.isoformat()}
        with jobs._section_s_lock(record):
            preflight()
            if len(seen("section_s_allocation_attempt")) != number - 1:
                raise Refused("allocation sequence changed; reconcile")
            record.event("job", "section_s_allocation_attempt", event)
        if reading["outcome"] != "NO_GPU_CONFIRMED":
            return {"outcome": reading["outcome"], "attempts": number, "outcome_file": None,
                    "unattributed_runtime": bool(listing and listing["nonempty"]),
                    "positive_control": "NOT_YET_OBSERVED" if reading["outcome"] != "GPU_ALLOCATED" else "QUALIFICATION_PENDING_ON_FIRST_LEGITIMATE_RETURN",
                    "limit": "Never release an unattributed runtime; no model/exec/void/fallback"}
        attempts.append({k: event[k] for k in ("attempt", "started_at", "request_ended_at", "at",
                                               "evidence_sha256", *_ALLOCATION_FACTS)})
        previous = ended
    sleep(60)
    close = observe("close", previous + timedelta(seconds=60))
    if current_sdk() != sdk:   # read again after the last request and the closing listing, before anything closes
        raise Refused("the SDK identity changed since the start event; no close and no outcome")
    closed_at = close["at"] if close else utc()
    empty = bool(close and close["empty"])
    with jobs._section_s_lock(record):
        preflight()
        if len(seen("section_s_colab_start")) != 1 or len(seen("section_s_allocation_attempt")) != 6 or seen("section_s_allocation_close"):
            raise Refused("allocation sequence incomplete or already closed")
        record.event("job", "section_s_allocation_close", {**common, "at": closed_at.isoformat(),
                     "confirmation": "POST_REQUEST_ASSIGNMENT_LIST_EMPTY" if empty else None,
                     "evidence_sha256": close["evidence_sha256"] if close else None, "assignments_empty": empty})
        if not empty:
            return {"outcome": "UNKNOWN", "attempts": 6, "outcome_file": None,
                    "unattributed_runtime": bool(close and close["nonempty"]), "positive_control": "NOT_YET_OBSERVED"}
        body = {"schema": "eav.section-s-allocation-outcome/1", "authority_sha256": jobs._SECTION_S_AUTHORITY,
                "job_id": job_id, "input_zip_sha256": prior["inputs_sha256"], "dispatcher": dispatcher,
                "outcome": "NO_GPU_NO_MODEL", **dict.fromkeys(_ALLOCATION_FACTS, False),
                "start_id": start_id, "client_sha256": common["client_sha256"],
                "sdk_version": sdk["version"], "sdk_sha256": sdk["sha256"],
                "precondition_observation": {"at": initial["at"].isoformat(), "evidence_sha256": initial["evidence_sha256"]},
                "attempts": attempts,
                "closing_observation": {"at": closed_at.isoformat(), "evidence_sha256": close["evidence_sha256"]}}
        # SR5-01: the eight readings, verbatim, beside the outcome file (written first: no outcome without them)
        kept = {"schema": jobs.SECTION_S_READINGS_SCHEMA, "job_id": job_id, "start_id": start_id,
                "precondition": initial["reading"], "attempts": readings, "closing": close["reading"]}
        with jobs._section_s_root_file(record, readings_rel).open("x", encoding="utf-8") as handle:
            json.dump(kept, handle, indent=2)
            handle.write("\n")
        target = jobs._section_s_root_file(record, rel)
        with target.open("x", encoding="utf-8") as handle:
            json.dump(body, handle, indent=2)
            handle.write("\n")
    return {"outcome": "NO_GPU_CONFIRMED", "attempts": 6, "outcome_file": rel, "sha256": _sha256(target),
            "precondition_evidence_sha256": initial["evidence_sha256"], "positive_control": "NOT_YET_OBSERVED",
            "limit": "Sequence evidence only; real read-only observer qualification required; no void or fallback"}


def main(argv=None, *, allocation_runner=None, allocation_listing_observer=None, allocation_sdk_identity=None, allocation_clock=None, allocation_sleep=None, allocation_ledger=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                 usage="colab_cli_job.py --root TITLE_ROOT --job JOB_ID (--out DIR [--dry-run] | --check)")
    ap.add_argument("--root", required=True, help="the title root (holds jobs/<job_id>/)")
    ap.add_argument("--job", required=True, help="the job id")
    ap.add_argument("--out", help="folder for <job_id>.colab.py (outside any git work tree)")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="verify the job is staged and unchanged; write nothing")
    mode.add_argument("--dry-run", action="store_true", help="print what would be written; write nothing")
    mode.add_argument("--allocate-only", action="store_true", help="Section S only: record a bounded allocation sequence; never exec")
    ap.add_argument("--dispatcher", help="actual allocation dispatcher (allocation-only mode)")
    args = ap.parse_args(argv)
    try:
        if args.allocate_only:
            from eav.record import Record
            if args.out or not args.dispatcher:
                raise Refused("allocation-only requires dispatcher; no --out")
            if not callable(allocation_runner) or not callable(allocation_listing_observer):
                raise Refused("allocation disabled: no qualified injected allocation AND listing observers; no request started")
            record = Record.load(args.root)
            from eav.budget import Ledger
            pinned = record.data.get("ledger")
            if not isinstance(pinned, str) or not pinned:
                raise Refused("allocation requires the existing pinned ledger")
            ledger = allocation_ledger or Ledger((record.root / pinned).resolve())
            try:
                result = allocate_section_s(record, ledger, args.job, args.dispatcher,
                    runner=allocation_runner, listing_observer=allocation_listing_observer,
                    sdk_identity=allocation_sdk_identity, clock=allocation_clock, sleep=allocation_sleep)
            except (ValueError, OSError) as error:
                raise Refused("allocation preflight refused: " + str(error)) from None
            print(json.dumps(result))
            return 0 if result["outcome"] == "GPU_ALLOCATED" else 2
        if args.dispatcher:
            raise Refused("--dispatcher requires --allocate-only")
        info = inspect_job(Path(args.root), args.job)
        if args.check:
            if args.out:
                refuse_output(Path(args.out) / f"{args.job}.colab.py")
            print(describe(info))
            print("check OK: staged and unchanged; nothing was written")
            return 0
        if not args.out:
            raise Refused("--out DIR is required (the folder for the generated file; use --check to only verify)")
        target = Path(args.out) / f"{args.job}.colab.py"
        refuse_output(target)
        text = render(info)
        if args.dry_run:
            print(describe(info, target))
            print(f"dry run: would write {len(text.encode('utf-8'))} bytes; nothing was written")
            return 0
        target.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(str(target), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)   # O_EXCL: never overwrites, even in a race
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
        print(describe(info, target))
        print(f"WARNING: {target} contains signed R2 URLs (short-lived capabilities, valid until "
              f"{info['expires_at'].isoformat()}). Keep it private, never commit or paste it, delete it after the run.")
        print(f"run: colab new -s {args.job} --gpu A100 (else L4); colab exec -s {args.job} -f {target.name} --timeout 0; "
              f"then ALWAYS colab stop -s {args.job}")
        return 0
    except Refused as e:
        print(f"Refused: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
