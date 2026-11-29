"""Earnalism audiovisual Modal app: runs a built Colab notebook job on a Modal GPU (references/modal-route.md).

Deployed only by the manual GitHub workflow .github/workflows/modal-deploy.yml (`modal deploy` of this file, with the
repository secrets MODAL_TOKEN_ID and MODAL_TOKEN_SECRET). Owner approval 29 Nov 2026: up to US$100 per month, capped at
US$42.50 (modal_month_cap_usd of rates.json, Modal's Starter limit) and set as Modal's own workspace spending limit (docs/PENDING_VALIDATIONS.md).

One web endpoint host, https://<workspace>--earnalism-av-api.modal.run:

  POST /jobs/<job_id>           submit (tar of submit.json, inputs.zip, job.ipynb); 409 if the job id was ever submitted
  GET  /jobs/<job_id>           status: queued | running | finished | failed | hard_stop | watchdog | restarted, the GPU,
                                usage (in-container seconds, CPU cores), the manifest status and outputs.tar sha256
  GET  /jobs/<job_id>/outputs   outputs.tar (manifest.json + outputs, flat), once finished

Each request must carry Authorization: Bearer <key>; the key is the EAV_ENDPOINT_KEY value of the Modal Secret
"earnalism-av-endpoint", mounted on the web endpoint only. The GPU functions mount only "earnalism-av-hf" (HF_TOKEN, for
gated models, as Colab's HF_TOKEN secret does), and the userdata shim serves HF_TOKEN and nothing else.

The job's own notebook cells are the code that runs, unchanged: the first cell's RUN = False becomes RUN = True (the
owner's Colab step), the google.colab calls they make are served by a small local shim (drive.mount: the Drive job
folder is a local folder; userdata.get: the Secret's environment; runtime.unassign: the notebook's hard stop ends the
container), and the manifest cell writes manifest.json as on Colab. With no exchange.json the notebook uploads
nothing; this app tars manifest.json and the outputs into the job's folder on the "earnalism-av-jobs" Volume.

Guards here: a job id is accepted once, by an atomic modal.Dict claim (put with skip_if_exists) taken before anything
is stored or spawned, so two API containers can never both spawn it (a second submit is 409); the GPU function takes a
second atomic claim (<job_id>:run, holding its call id) before it runs anything, so a duplicate call never runs and only
a restart of the same call records "restarted"; a watchdog ends the container at the submitted watchdog seconds (the
longer notebook hard stop plus set-up); GPU functions have retries=0, max_inputs=1 and FUNCTION_TIMEOUT_S.

The pure functions (auth, submission, status, outputs, the notebook runner) need no Modal SDK and are unit-tested;
the Modal declarations at the end exist only where `modal` is importable.
"""
import hashlib
import hmac
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

APP_NAME = "earnalism-av"
API_LABEL = "earnalism-av-api"
ENDPOINT_SECRET = "earnalism-av-endpoint"   # EAV_ENDPOINT_KEY: mounted on the web endpoint only
HF_SECRET = "earnalism-av-hf"               # HF_TOKEN only: mounted on the GPU functions (M1)
VOLUME_NAME = "earnalism-av-jobs"
CLAIMS_NAME = "earnalism-av-claims"         # modal.Dict: one atomic claim per job id, and one per run (I1)
KEY_ENV = "EAV_ENDPOINT_KEY"
SUBMIT_SCHEMA = "earnalism.modal-submit.v1"
KINDS = ("narration", "stills", "music", "retouch", "edit", "film_clips")   # eav.exchange.KINDS
GPU_FUNCTIONS = {"L4": "L4", "A100-40GB": "A100-40GB", "A100-40GB+L4": ["A100-40GB", "L4"],
                 "A100-80GB": "A100-80GB", "A100-80GB+L4": ["A100-80GB", "L4"]}
CPU_CORES = 4
MEMORY_GIB = 48   # requested per GPU function and billed per GiB-hour (modal_route.MEMORY_GIB)
FUNCTION_TIMEOUT_S = 3 * 3600
HEARTBEAT_S = 60
MAX_SUBMIT_BYTES = 1 << 30
JOBS = Path("/jobs")
DRIVE = Path("/content/drive")
DRIVE_PREFIX = "/content/drive/"
TERMINAL = ("finished", "failed", "hard_stop", "watchdog", "restarted")
MEASURED = ("in-container wall clock from the GPU function's start to its end; Modal also bills the container's "
            "start before it: reconcile with the Modal usage page")
GPU_IMAGE_PACKAGES = ("torch", "torchvision", "torchaudio", "transformers", "accelerate", "huggingface_hub",
                      "safetensors", "sentencepiece", "protobuf", "numpy", "scipy", "pillow", "soundfile",
                      "imageio", "imageio-ffmpeg", "opencv-python-headless")   # what Colab has preinstalled
_SLUG = re.compile(r"[a-z0-9][a-z0-9-]*")
_SHA = re.compile(r"[0-9a-f]{64}")
_MEMBER = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
_SUBMIT_FILES = ("submit.json", "inputs.zip", "job.ipynb")


def _iso(t: float) -> str:
    return datetime.fromtimestamp(t, timezone.utc).isoformat()


class SpawnRejected(Exception):
    """Modal refused the spawn before accepting the call (an invalid or unknown function): nothing started."""


def authorized(header, expected) -> bool:
    """Authorization: Bearer <key>, compared in constant time with the Secret's key; an unset key never passes."""
    if not expected or not isinstance(header, str) or not header.startswith("Bearer "):
        return False
    return hmac.compare_digest(header[len("Bearer "):].encode(), str(expected).encode())


def _read_state(d: Path) -> dict:
    try:
        return json.loads((d / "state.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _write_state(d: Path, state: dict) -> None:
    tmp = d / "state.json.tmp"
    tmp.write_text(json.dumps(state, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, d / "state.json")


# ---------------------------------------------------------------- submission
def code_cells(nb: dict) -> list:
    return ["".join(c["source"]) if isinstance(c.get("source"), list) else str(c.get("source", ""))
            for c in nb.get("cells", []) if c.get("cell_type") == "code"]


def read_submission(job_id: str, body: bytes) -> tuple:
    """(submit document, {name: bytes}) of a submit body, or ValueError naming what is wrong."""
    if not _SLUG.fullmatch(job_id or ""):
        raise ValueError("the job id must be lowercase letters, digits and hyphens")
    if len(body) > MAX_SUBMIT_BYTES:
        raise ValueError("the submission is too large")
    try:
        with tarfile.open(fileobj=io.BytesIO(body), mode="r:") as t:
            members = t.getmembers()
            if sorted(m.name for m in members) != sorted(_SUBMIT_FILES) or not all(m.isreg() for m in members):
                raise ValueError("the submission must hold exactly submit.json, inputs.zip and job.ipynb")
            files = {m.name: t.extractfile(m).read() for m in members}
    except tarfile.TarError as e:
        raise ValueError(f"the submission is not an uncompressed tar: {e}") from None
    try:
        doc = json.loads(files["submit.json"])
        nb = json.loads(files["job.ipynb"])
    except ValueError:
        raise ValueError("submit.json or job.ipynb is not JSON") from None
    if not isinstance(doc, dict) or doc.get("schema") != SUBMIT_SCHEMA:
        raise ValueError(f"submit.json must have schema {SUBMIT_SCHEMA}")
    if doc.get("job_id") != job_id or not _SLUG.fullmatch(str(doc.get("title", ""))):
        raise ValueError("submit.json names another job, or no title slug")
    if doc.get("kind") not in KINDS:
        raise ValueError(f"kind {doc.get('kind')!r} has no Modal route (only {', '.join(KINDS)})")
    if doc.get("gpu_function") not in GPU_FUNCTIONS:
        raise ValueError(f"gpu_function must be one of {', '.join(GPU_FUNCTIONS)}")
    w = doc.get("watchdog_seconds")
    if isinstance(w, bool) or not isinstance(w, int) or not 60 <= w <= FUNCTION_TIMEOUT_S - 60:
        raise ValueError(f"watchdog_seconds must be an integer from 60 to {FUNCTION_TIMEOUT_S - 60}")
    for name, field in (("inputs.zip", "inputs_sha256"), ("job.ipynb", "notebook_sha256")):
        if not _SHA.fullmatch(str(doc.get(field))) or hashlib.sha256(files[name]).hexdigest() != doc[field]:
            raise ValueError(f"{name} does not match its {field}")
    cells = code_cells(nb) if isinstance(nb, dict) else []
    if len(cells) < 2 or cells[0].strip() != "RUN = False" or f"JOB_ID = {job_id!r}" not in cells[1]:
        raise ValueError("job.ipynb is not this job's built notebook (RUN = False, then its config cell)")
    return doc, files


def handle_submit(auth, job_id, body, jobs_dir: Path, key, claims, spawn) -> tuple:
    """(HTTP status, JSON body). claims.claim(key, value) is an atomic put-if-absent (modal.Dict skip_if_exists);
    spawn(gpu_function, job_id) starts the GPU function and returns its call id."""
    if not authorized(auth, key):
        return 401, {"error": "unauthorized"}
    if not _SLUG.fullmatch(job_id or ""):
        return 400, {"error": "bad job id"}
    try:
        doc, files = read_submission(job_id, body)
    except ValueError as e:
        return 400, {"error": str(e)}
    d = Path(jobs_dir) / job_id
    if d.exists() or not claims.claim(job_id, {"submitted_at": _iso(time.time())}):
        # a job id runs once: the claim is atomic across API containers, a second submit never starts a second run
        return 409, {"job_id": job_id, "error": "this job id was already submitted", **_read_state(d)}
    tmp = Path(tempfile.mkdtemp(dir=jobs_dir, prefix=".submit-"))
    try:
        for name, data in files.items():
            (tmp / name).write_bytes(data)
        state = {"job_id": job_id, "state": "queued", "gpu_function": doc["gpu_function"],
                 "submitted_at": _iso(time.time())}
        _write_state(tmp, state)
        os.replace(tmp, d)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    try:
        call_id = spawn(doc["gpu_function"], job_id)
    except SpawnRejected as e:   # Modal definitely refused the call before accepting it: nothing started
        shutil.rmtree(d, ignore_errors=True)
        claims.release(job_id)
        return 503, {"error": f"spawn failed, nothing ran: {e}", "nothing_ran": True}
    except Exception as e:   # R1: it may have been accepted (e.g. a reset after the request was sent)
        # X2: a marker file of its own; state.json belongs to the runner, which may already have started
        (d / "spawn.json").write_text(json.dumps({"spawn_unconfirmed": True, "spawn_error": type(e).__name__}) + "\n",
                                      encoding="utf-8")
        return 500, {"job_id": job_id, "error": f"spawn unconfirmed: {type(e).__name__}; the claim is kept",
                     "unconfirmed": True}
    # call.json is written only here: the runner owns state.json, so the two never overwrite each other
    (d / "call.json").write_text(json.dumps({"call_id": call_id}) + "\n", encoding="utf-8")
    return 202, {**state, "call_id": call_id}


def handle_status(auth, job_id, jobs_dir: Path, key, claims, call_state) -> tuple:
    if not authorized(auth, key):
        return 401, {"error": "unauthorized"}
    ok = _SLUG.fullmatch(job_id or "")
    d = Path(jobs_dir) / (job_id if ok else "-")
    state = _read_state(d)
    if not state:
        if ok and claims is not None and claims.get(job_id) is not None:   # claimed, being stored: it is submitted
            return 200, {"job_id": job_id, "state": "claimed"}
        return 404, {"job_id": job_id, "error": "no such job"}
    try:
        state.setdefault("call_id", json.loads((d / "call.json").read_text(encoding="utf-8"))["call_id"])
    except (OSError, ValueError, KeyError):
        pass
    try:
        state.update(json.loads((d / "spawn.json").read_text(encoding="utf-8")))
    except (OSError, ValueError, TypeError):
        pass
    if state.get("state") not in TERMINAL and state.get("call_id") and call_state is not None:
        found = call_state(state["call_id"])   # a container that died without writing its state (OOM, crash)
        if str(found).startswith("error"):
            state = {**state, "state": "failed", "error": str(found), "failed_by": "function call status"}
    return 200, {**state, "job_id": job_id}


def handle_outputs(auth, job_id, jobs_dir: Path, key) -> tuple:
    if not authorized(auth, key):
        return 401, {"error": "unauthorized"}
    d = Path(jobs_dir) / (job_id if _SLUG.fullmatch(job_id or "") else "-")
    state = _read_state(d)
    if not state:
        return 404, {"error": "no such job"}
    if state.get("state") != "finished" or not (d / "outputs.tar").is_file():
        return 409, {"error": f"the job is {state.get('state')}, it has no outputs"}
    return 200, d / "outputs.tar"


# ---------------------------------------------------------------- runner
_SHIM = {
    "__init__.py": '"""Local stand-in for google.colab on Modal (eav/modal_app.py)."""\n',
    "drive.py": ('def mount(path, *args, **kwargs):\n'
                 '    print("drive.mount: on Modal the Drive job folder is a local folder;", path)\n'),
    "userdata.py": ('import os\n\n\nclass SecretNotFoundError(Exception):\n    pass\n\n\n'
                    'def get(name):\n    value = os.environ.get(name) if name == "HF_TOKEN" else None\n'
                    '    if not value:\n'
                    '        raise SecretNotFoundError(name + " is not served on Modal (HF_TOKEN only)")\n'
                    '    return value\n'),
    "runtime.py": ('import os\n\n_HOOK = None\n\n\ndef unassign():\n'
                   '    """The notebook hard stop: end the run (on Colab this unassigns the runtime)."""\n'
                   '    if _HOOK is not None:\n        return _HOOK()\n    os._exit(1)\n'),
}


def run_notebook(notebook: Path, inputs_zip: Path, on_unassign, drive_root: Path = DRIVE, namespace=None) -> tuple:
    """Run the built notebook's code cells in order in one namespace, as Colab's Run all does, with RUN = True.
    Returns (the Drive job folder, the namespace). `namespace` (a dict) lets the caller reach the cells' globals
    even when a cell raises (the clock cell's STOP_GUARD timer)."""
    cells = code_cells(json.loads(Path(notebook).read_text(encoding="utf-8")))
    if len(cells) < 2 or cells[0].strip() != "RUN = False":
        raise ValueError("not a built job notebook: its first code cell must be RUN = False")
    shim = Path(tempfile.mkdtemp(prefix="colab-shim-"))
    (shim / "google" / "colab").mkdir(parents=True)
    for name, text in _SHIM.items():
        (shim / "google" / "colab" / name).write_text(text, encoding="utf-8")
    had_google = "google" in sys.modules
    sys.path.insert(0, str(shim))
    try:
        import importlib
        importlib.invalidate_caches()
        runtime = importlib.import_module("google.colab.runtime")
        runtime._HOOK = on_unassign
        g = namespace if namespace is not None else {}
        g.update({"__name__": "__main__", "__builtins__": __builtins__})
        exec(compile("RUN = True", "<owner: RUN = True>", "exec"), g)
        exec(compile(cells[1], "<cell 1: config>", "exec"), g)
        drive_dir = str(g.get("DRIVE_JOB_DIR", ""))
        if not drive_dir.startswith(DRIVE_PREFIX):
            raise ValueError("the config cell sets no DRIVE_JOB_DIR under " + DRIVE_PREFIX)
        out = Path(drive_root) / drive_dir[len(DRIVE_PREFIX):]
        out.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(inputs_zip, out / "inputs.zip")
        g["DRIVE_JOB_DIR"] = str(out)
        for i, src in enumerate(cells[2:], 2):
            print(f"--- cell {i} ---", flush=True)
            exec(compile(src, f"<cell {i}>", "exec"), g)
        return out, g
    finally:
        sys.path.remove(str(shim))
        for name in [m for m in sys.modules if m == "google.colab" or m.startswith("google.colab.")]:
            del sys.modules[name]
        if not had_google:
            sys.modules.pop("google", None)
        shutil.rmtree(shim, ignore_errors=True)


def outputs_tar(out_dir: Path, dest: Path) -> tuple:
    """manifest.json and every output it lists, as one flat uncompressed tar (the Colab exchange's format).
    Returns (sha256, bytes, member names, manifest status)."""
    out_dir = Path(out_dir)
    manifest = json.loads((out_dir / "manifest.json").read_text(encoding="utf-8"))
    names = ["manifest.json"] + sorted(manifest.get("outputs") or {})
    for name in names:
        if not _MEMBER.fullmatch(name) or not (out_dir / name).is_file():
            raise ValueError(f"output {name!r} is missing or not a flat file name")
    with tarfile.open(dest, "w", format=tarfile.PAX_FORMAT) as t:
        for name in names:
            t.add(str(out_dir / name), arcname=name, recursive=False)
    data = Path(dest).read_bytes()
    return hashlib.sha256(data).hexdigest(), len(data), names, manifest.get("status")


def gpu_name(name: str, gib: float) -> str:
    """nvidia-smi's GPU name and memory as the rate table names them."""
    if "L4" in name:
        return "L4"
    if "A100" in name:
        return "A100-80GB" if gib > 60 else "A100-40GB"
    return name.replace("NVIDIA ", "", 1).strip()


def _smi() -> tuple:
    q = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
                       capture_output=True, text=True)
    try:
        name, mib = [p.strip() for p in q.stdout.splitlines()[0].split(",")]
        return name, int(mib) / 1024
    except (IndexError, ValueError):
        return "unknown", 0.0


def run_job(job_id: str, jobs_dir: Path = JOBS, volume=None, stop=os._exit, smi=_smi,
            drive_root: Path = DRIVE, claims=None, call_id=None) -> None:
    """The GPU function's body: run the job once, record its usage and state, tar its outputs. `claims` is the
    atomic claim store and `call_id` this function call's id: only the call that wins <job_id>:run runs the job."""
    os.environ.pop(KEY_ENV, None)   # M1: never visible to the notebook's cells or their packages
    reload = volume.reload if volume is not None else (lambda: None)
    commit = volume.commit if volume is not None else (lambda: None)
    reload()
    d = Path(jobs_dir) / job_id
    state = _read_state(d)
    if state.get("state") not in ("queued", "running"):
        return
    if claims is None or not claims.claim(job_id + ":run", call_id):
        # A duplicate call never runs and never writes. The same call seen again is a restart of a run that started
        # (its container ended): it is recorded and never run twice.
        if claims is not None and claims.get(job_id + ":run") == call_id and state.get("state") == "running":
            _write_state(d, {**state, "state": "restarted",
                             "error": "the container restarted after the job started; it is never run twice"})
            commit()
        return
    if state.get("state") != "queued":
        return
    submit = json.loads((d / "submit.json").read_text(encoding="utf-8"))
    t0 = time.time()
    name, gib = smi()
    usage = {"gpu": gpu_name(name, gib), "gpu_reported": name, "cpu_cores": CPU_CORES, "memory_gib": MEMORY_GIB,
             "seconds": 0.0, "started_at": _iso(t0), "measured": MEASURED}
    lock, done = threading.Lock(), threading.Event()

    def save(st, **kw):
        with lock:
            if state.get("state") in TERMINAL:
                return
            usage["seconds"] = round(time.time() - t0, 1)
            usage["last_seen"] = _iso(time.time())
            state.update(kw, state=st, usage=dict(usage))
            _write_state(d, state)
            commit()

    def beat():
        while not done.wait(HEARTBEAT_S):
            save("running")

    def end(st, why):
        if done.is_set():   # a timer left from a run that already ended never touches anything
            return
        save(st, error=why)
        stop(1)

    save("running")
    threading.Thread(target=beat, daemon=True).start()
    watchdog = threading.Timer(submit["watchdog_seconds"], end,
                               args=("watchdog", "the Modal watchdog stopped the run at its forecast seconds"))
    watchdog.daemon = True
    watchdog.start()
    g = {}
    try:
        out, _ = run_notebook(d / "job.ipynb", d / "inputs.zip",
                              on_unassign=lambda: end("hard_stop", "the notebook's hard stop ended the run"),
                              drive_root=drive_root, namespace=g)
        sha, size, names, status = outputs_tar(out, d / "outputs.tar")
        save("finished", manifest_status=status, outputs_sha256=sha, outputs_bytes=size, members=names)
    except BaseException as e:   # a cell raised (wrong GPU, no model access, a failed item): nothing to collect
        save("failed", error=f"{type(e).__name__}: {e}"[:1000])
    finally:
        done.set()
        watchdog.cancel()
        if hasattr(g.get("STOP_GUARD"), "cancel"):   # the clock cell's hard-stop timer
            g["STOP_GUARD"].cancel()


# ---------------------------------------------------------------- Modal declarations (deploy only)
try:
    import modal
except ImportError:   # this side never has the SDK: its gRPC cannot pass the egress proxy
    modal = None

if modal is not None:
    import asyncio

    app = modal.App(APP_NAME)
    jobs_volume = modal.Volume.from_name(VOLUME_NAME, create_if_missing=True)
    claims_dict = modal.Dict.from_name(CLAIMS_NAME, create_if_missing=True)
    endpoint_secret = modal.Secret.from_name(ENDPOINT_SECRET)
    hf_secret = modal.Secret.from_name(HF_SECRET)
    gpu_image = (modal.Image.debian_slim(python_version="3.12").apt_install("ffmpeg", "git")
                 .pip_install(*GPU_IMAGE_PACKAGES))
    api_image = modal.Image.debian_slim(python_version="3.12").pip_install("fastapi[standard]")

    class _Claims:
        """Atomic put-if-absent on the modal.Dict (I1)."""

        def claim(self, key, value):
            return bool(claims_dict.put(key, value, skip_if_exists=True))

        def get(self, key):
            return claims_dict.get(key)

        def release(self, key):
            try:
                claims_dict.pop(key)
            except KeyError:
                pass

    CLAIMS = _Claims()

    def _gpu_function(gpu):
        # one job per container (max_inputs=1): a fresh disk each time, and no timer of one job reaches another;
        # only the HF_TOKEN Secret (M1), never the endpoint key
        return app.function(image=gpu_image, gpu=gpu, cpu=CPU_CORES, memory=MEMORY_GIB * 1024,
                            timeout=FUNCTION_TIMEOUT_S, retries=0, max_inputs=1,
                            volumes={str(JOBS): jobs_volume}, secrets=[hf_secret])

    def _run(job_id):
        run_job(job_id, JOBS, jobs_volume, claims=CLAIMS, call_id=modal.current_function_call_id())

    @_gpu_function("L4")
    def run_l4(job_id: str):
        _run(job_id)

    @_gpu_function("A100-40GB")
    def run_a100_40(job_id: str):
        _run(job_id)

    @_gpu_function(["A100-40GB", "L4"])
    def run_a100_40_or_l4(job_id: str):
        _run(job_id)

    @_gpu_function("A100-80GB")
    def run_a100_80(job_id: str):
        _run(job_id)

    @_gpu_function(["A100-80GB", "L4"])
    def run_a100_80_or_l4(job_id: str):
        _run(job_id)

    RUNNERS = {"L4": run_l4, "A100-40GB": run_a100_40, "A100-40GB+L4": run_a100_40_or_l4,
               "A100-80GB": run_a100_80, "A100-80GB+L4": run_a100_80_or_l4}

    @app.function(image=api_image, volumes={str(JOBS): jobs_volume}, secrets=[endpoint_secret], timeout=900)
    @modal.asgi_app(label=API_LABEL)
    def api():
        from fastapi import FastAPI, Request
        from fastapi.responses import FileResponse, JSONResponse

        web = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
        key = os.environ.get(KEY_ENV, "")

        def spawn(fn, job_id):
            try:   # X4: a failed commit comes before any spawn, so nothing can have started
                jobs_volume.commit()
            except Exception as e:
                raise SpawnRejected(f"volume commit failed: {type(e).__name__}") from None
            try:
                return RUNNERS[fn].spawn(job_id).object_id
            except (modal.exception.InvalidError, modal.exception.NotFoundError) as e:   # refused before acceptance
                raise SpawnRejected(type(e).__name__) from None

        def call_state(call_id):
            try:
                modal.FunctionCall.from_id(call_id).get(timeout=0)
                return "done"
            except Exception as e:   # still running, or the container ended without writing its own state
                if isinstance(e, TimeoutError) or type(e).__name__ == "TimeoutError":
                    return "running"
                return f"error: {type(e).__name__}: {e}"[:500]

        def submit_sync(auth, job_id, body):
            jobs_volume.reload()
            out = handle_submit(auth, job_id, body, JOBS, key, CLAIMS, spawn)
            jobs_volume.commit()
            return out

        @web.post("/jobs/{job_id}")
        async def submit(job_id: str, request: Request):
            auth = request.headers.get("authorization")
            if not authorized(auth, key):   # M2: refused before the body is read
                return JSONResponse({"error": "unauthorized"}, status_code=401)
            try:
                size = int(request.headers.get("content-length") or 0)
            except ValueError:
                size = MAX_SUBMIT_BYTES + 1
            if size > MAX_SUBMIT_BYTES:
                return JSONResponse({"error": "the submission is too large"}, status_code=413)
            body = await request.body()
            code, doc = await asyncio.to_thread(submit_sync, auth, job_id, body)   # M3: blocking calls off the loop
            return JSONResponse(doc, status_code=code)

        @web.get("/jobs/{job_id}")
        def status(job_id: str, request: Request):
            jobs_volume.reload()
            code, doc = handle_status(request.headers.get("authorization"), job_id, JOBS, key, CLAIMS, call_state)
            return JSONResponse(doc, status_code=code)

        @web.get("/jobs/{job_id}/outputs")
        def outputs(job_id: str, request: Request):
            jobs_volume.reload()
            code, found = handle_outputs(request.headers.get("authorization"), job_id, JOBS, key)
            if code != 200:
                return JSONResponse(found, status_code=code)
            return FileResponse(found, media_type="application/x-tar", filename="outputs.tar")

        return web
