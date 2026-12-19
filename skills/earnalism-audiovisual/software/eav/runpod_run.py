"""The RunPod backend of the GPU route (owner, 13 Dec 2026: "Yes, add RunPod and build the route").

A request made with `eav modal-request <job> --backend runpod` is run by the runpod-jobs workflow exactly as a Modal
request is run by modal-jobs: the same request file, ledger rows, caps, R2 exchange, fetch, import and settle
(references/runpod-route.md). Only the run step differs: `eav modal-run --request` reads backend "runpod" from the
request and calls run_runpod() here instead of modal_run.run_modal().

run_runpod() creates one Secure Cloud GPU pod (REST API v2, the API the runpod SDK 2.5.0 calls: POST /v2/pods,
GET and DELETE /v2/pods/{id}, GET /v2/catalog/gpus) from a public PyTorch image whose start command runs
eav/runpod_boot.py, a stdlib relay server behind RunPod's HTTPS proxy. Through it the runner uploads the payload
(the notebook's cells, inputs.zip and the three eav modules the pod needs), starts the worker, polls it, stops it at
the time limit, downloads the job folder, and terminates the pod in every case. No R2, GitHub or RunPod credential
ever reaches the pod; the relay takes a random per-run token; HF_TOKEN, when the secret is set (as on Modal), goes to
the worker's environment only, in the start call, never in the pod's configuration.

Money: the forecast prices the pod's longest life (the start allowance, the run's time limit, DIE_SLACK_S for the stop,
packing and download, and SWEEP_LAG_S for the scheduled sweep to reach a pod a lost runner left) at the dearest
*ceiling* of its GPU classes (rates.json runpod_usd_per_hour, each row with its source) plus the container disk, times
MARGIN; that worst case is what the caps check and the pending row hold. At run time the live catalog price of each GPU must be at or below its
ceiling, or that GPU is skipped (none left: refused before RunPod is contacted, nothing spent). The recorded estimate is
the measured pod seconds (creation to termination) at the pod's own hourly cost (or the catalog price, whichever is
higher) plus the disk; `eav modal-settle` replaces it with the billed amount from the RunPod console.
"""
import base64
import hashlib
import io
import json
import math
import os
import re
import secrets
import shutil
import tarfile
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

from . import modal_run

API = "https://api.runpod.io"
PROXY = "https://{pod}-{port}.proxy.runpod.net"
KEY_ENV = "RUNPOD_API_KEY"
# runpod/pytorch on Docker Hub, checked 13 Dec 2026: torch 2.9.1, CUDA 12.8.1, Ubuntu 24.04 (10.8 GB). The pod body
# carries no allowedCudaVersions: on 13 Dec 2026 RunPod's v2 API answered "no longer any instances available" to every
# form of it (12.8 alone, 12.8-12.9, 12.4-12.9, 12.4-13.0) on GPUs it listed in High stock, and made the same pod
# without it (runpod-probe runs 49097605862 and 49097871777). NVIDIA_DISABLE_REQUIRE lifts the image's cuda>=12.8 start
# check: PyTorch's CUDA 12 wheels bundle their runtime and carry compiled kernels for these GPUs, so they run on any
# CUDA 12 driver (minor-version compatibility); the relay records the host's driver and refuses a run on one older
# than CUDA 12.
IMAGE = "runpod/pytorch:3.1.0-cu1281-torch291-ubuntu2404"
CLOUD = "SECURE"   # owner's unreleased media: never the community cloud
PORT = 8000
APT = ["ffmpeg", "git", "libsndfile1"]
BOOT_ARGS = "bash -c 'echo \"$EAV_BOOT\" | base64 -d > /eav-boot.py && exec python3 /eav-boot.py'"
RATES_KEY = "runpod_usd_per_hour"
DISK_KEY, OVERHEAD_KEY = "disk_gb_hour", "start_overhead"
# GPU classes and the RunPod GPU ids each may take (ids as the runpod SDK 2.5.0 lists them). A100-80GB stands in for
# both Modal A100 sizes: the notebooks pick their precision from the VRAM they find (edit: bf16 from 70 GiB, the A100
# 80 GB path; stills: bf16 from 30 GiB), so a RunPod run is never below the Modal run's quality.
# H100-80GB and H200 (owner, 13 Dec 2026: "Yes, I need results ASAP", a US$3.00 an hour ceiling) stand behind the
# A100 80 GB when it has no stock: the same or more VRAM, faster, never a lower precision.
GPU_IDS = {"A100-80GB": ("NVIDIA A100 80GB PCIe", "NVIDIA A100-SXM4-80GB"),
           "H100-80GB": ("NVIDIA H100 80GB HBM3", "NVIDIA H100 PCIe", "NVIDIA H100 NVL"),
           "H200": ("NVIDIA H200",),
           "L40S": ("NVIDIA L40S",),
           "L4": ("NVIDIA L4",)}
BIG_CLASSES = ("A100-80GB", "H100-80GB", "H200")
# sheets (reference-v1 Qwen-Image, bf16 only): an 80 GB class. It is a built kind (modal_run.BUILD_GPU_KINDS), so
# gpu_classes follows its build manifest (A100 preferred: A100-80GB first); this row names the classes it may take.
KIND_CLASSES = {"narration": ("L4", "L40S"), "music": ("L4", "L40S"), "stills": ("L40S", "A100-80GB", "H100-80GB"),
                "sheets": ("A100-80GB", "H100-80GB")}
DISK_GB = {"narration": 60, "music": 60, "stills": 120, "film_clips": 150, "retouch": 150, "edit": 150, "sheets": 150}
MARGIN = 1.10
PROVISION_S = 1500        # pod start, image pull and the relay answering; also part of the start allowance in rates.json
DIE_SLACK_S = 600         # after the time limit: the stop, packing and the result download; the pod's end is written into
                          # its name (start + PROVISION_S + limit + DIE_SLACK_S) and the runner never waits past it
WORKER_END_S = 300        # the relay ends the worker itself this long before the pod's end (the runner's stop missing)
SWEEP_GRACE_S = 300       # the sweep terminates a pod this long after the end in its name
SWEEP_LAG_S = SWEEP_GRACE_S + 900   # plus the scheduled sweep's 15-minute interval
POLL_S = 20
CAPACITY_WAIT_S = 1200    # every GPU refused outright (no stock): try them all again each CAPACITY_RETRY_S, this long;
CAPACITY_RETRY_S = 60     # no pod exists meanwhile, so nothing is billed
PART_BYTES = 32 * 2 ** 20
NAME_PREFIX = "eav-"
NAME_RE = re.compile(r"^eav-[a-z0-9.-]*-([0-9a-f]{12})-([0-9]{10})$")
RETRY_HTTP = (429, 500, 502, 503, 504, 520, 521, 522, 523, 524)


class RunPodError(Exception):
    """A RunPod API or relay call that failed (status and message; never a token)."""

    def __init__(self, message, status=None):
        super().__init__(message)
        self.status = status


class NotStarted(RunPodError):
    """Refused before any pod was created: nothing was spent."""


# ---------------------------------------------------------------- rates, plan, cost

def usd_rates(rates: dict) -> dict:
    """{A100-80GB, L40S, L4: ceiling US$ per GPU-hour, disk_gb_hour: US$ per GB-hour, start_overhead_s} from rates.json
    runpod_usd_per_hour; every row needs a value and its source and is never defaulted (ValueError)."""
    table = rates.get(RATES_KEY) if isinstance(rates, dict) else None
    if not isinstance(table, dict):
        raise ValueError(f"rates.json has no {RATES_KEY} table (the US$ per hour ceiling of each RunPod GPU class, "
                         "the disk rate and the start allowance, each with its source); a RunPod job is never "
                         "forecast without it")
    out = {}
    row = table.get(OVERHEAD_KEY)
    v = row.get("seconds") if isinstance(row, dict) else None
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v < 0 \
            or not str(row.get("source") or "").strip():
        raise ValueError(f"rates.json {RATES_KEY}.{OVERHEAD_KEY} needs seconds and a source")
    out["start_overhead_s"] = float(v)
    for name in (*GPU_IDS, DISK_KEY):
        row = table.get(name)
        v = row.get("usd_per_hour") if isinstance(row, dict) else None
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v <= 0 \
                or not str(row.get("source") or "").strip():
            raise ValueError(f"rates.json {RATES_KEY}.{name} needs a usd_per_hour above 0 and a source")
        out[name] = float(v)
    return out


def gpu_classes(kind: str, build=None) -> list:
    """The GPU classes a job may take, in order. A built job (film_clips, retouch, edit) follows its build manifest:
    A100 preferred -> A100-80GB, H100-80GB, H200, plus L4 when the build gives an L4 fallback; L4 preferred -> L4."""
    if kind in modal_run.BUILD_GPU_KINDS:
        gpu = (build or {}).get("gpu") or {}
        if gpu.get("preferred") == "a100":
            return list(BIG_CLASSES) + (["L4"] if gpu.get("fallback") == "l4" else [])
        if gpu.get("preferred") == "l4":
            return ["L4"]
        raise ValueError(f"the build manifest prefers GPU {gpu.get('preferred')!r}; RunPod runs A100 or L4 builds only")
    if kind not in KIND_CLASSES:
        raise ValueError(f"no RunPod GPU for job kind {kind!r}; expected one of {sorted(KIND_CLASSES)}")
    return list(KIND_CLASSES[kind])


def _usd(seconds, gpu_rate, disk_gb, table, margin=MARGIN) -> float:
    return seconds / 3600 * (gpu_rate + disk_gb * table[DISK_KEY]) * margin


def plan(notebook, inputs_zip, build=None, rates=None) -> dict:
    """What run_runpod would do, offline (nothing contacted). The time limit is the Modal route's (a built job's
    watchdog_seconds, else DEADLINE_SECONDS + TIMEOUT_MARGIN_S) and the same hard-stop check refuses a notebook that
    changed since it was built; worst_usd = (limit + start allowance + DIE_SLACK_S + SWEEP_LAG_S: the pod's longest
    life) at the dearest ceiling of the job's GPU classes plus the disk, times MARGIN. ValueError when it cannot run on RunPod."""
    cells, config, _ = modal_run._prepare(notebook, inputs_zip)
    kind, deadline = config["KIND"], int(config["DEADLINE_SECONDS"])
    if kind not in modal_run.RUNNABLE_KINDS:
        raise ValueError(f"{kind} jobs cannot run on RunPod (it runs {', '.join(modal_run.RUNNABLE_KINDS)})")
    if rates is None:
        raise ValueError("a RunPod job needs rates.json (runpod_usd_per_hour) to be forecast")
    table = usd_rates(rates)
    if kind in modal_run.BUILD_GPU_KINDS:
        if not isinstance(build, dict):
            raise ValueError(f"a {kind} job needs its build manifest to run on RunPod")
        timeout = modal_run.watchdog_seconds(build)
        fallback = config.get("FALLBACK_DEADLINE_SECONDS", deadline)
        if int(build["deadline_seconds"]) != deadline or max(deadline, int(fallback)) + modal_run.SETUP_S != timeout:
            raise ValueError("the notebook's hard stops differ from its build manifest; never run a notebook that "
                             "changed since it was built")
    else:
        timeout = deadline + modal_run.TIMEOUT_MARGIN_S
    if timeout > modal_run.FUNCTION_TIMEOUT_S - 60:
        raise ValueError(f"job {config['JOB_ID']} may run {timeout} s, past the route's {modal_run.FUNCTION_TIMEOUT_S} s "
                         "limit; split it, or run it on Colab")
    classes = gpu_classes(kind, build)
    disk = DISK_GB[kind]
    dearest = max(table[c] for c in classes)
    worst = _usd(timeout + table["start_overhead_s"] + DIE_SLACK_S + SWEEP_LAG_S, dearest, disk, table)
    return {"backend": "runpod", "job_id": config["JOB_ID"], "kind": kind, "cells": len(cells), "image": IMAGE,
            "cloud": CLOUD, "gpu": "+".join(classes), "gpus": classes, "disk_gb": disk,
            "timeout_seconds": timeout, "forecast_seconds": timeout, "forecast_usd": worst, "worst_usd": worst}


def usd_estimate(seconds: float, hourly: float, disk_gb: int, rates: dict) -> float:
    """The recorded estimate of a finished run: measured pod seconds at `hourly` (the pod's own cost or the catalog
    price, the higher) plus the disk, with no margin (RunPod bills by the second)."""
    return _usd(seconds, hourly, disk_gb, usd_rates(rates), margin=1.0)


# ---------------------------------------------------------------- HTTP

# Run #8 (13 Dec 2026) got a pod, but every relay call through RunPod's proxy answered "403 error code: 1010":
# Cloudflare, in front of the proxy, refuses Python's default "Python-urllib" User-Agent. Every call names the client.
USER_AGENT = "eav-runpod/1.0"
# A relay that stops answering during a run (RunPod's proxy answered 404 for a while, 14 Dec 2026, run 14a) is waited
# out this long before the run is called lost; the pod keeps working meanwhile and its outcome is read when it returns.
RELAY_LOST_S = 600
RELAY_BLOCKED_S = 300   # a relay refused (403) this long is blocked, not booting: stop instead of paying the full wait


def _request(opener, method, url, body=None, headers=None, timeout=120):
    data = body if isinstance(body, (bytes, type(None))) else json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, method=method, headers=dict(headers or {}))
    if "User-agent" not in req.headers:
        req.add_header("User-Agent", USER_AGENT)
    if data is not None and "Content-Type" not in req.headers:
        req.add_header("Content-Type", "application/json" if not isinstance(body, bytes) else "application/octet-stream")
    try:
        with (opener or urllib.request.build_opener()).open(req, timeout=timeout) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def _message(raw: bytes) -> str:
    try:
        d = json.loads(raw)
        if isinstance(d, dict):
            return str(d.get("detail") or d.get("title") or d.get("error") or d)[:500]
    except ValueError:
        pass
    return raw[:300].decode("utf-8", "replace")


class Api:
    """RunPod REST API v2 (Bearer key). Reads and DELETE are retried on 429/5xx; a create (POST) never is (a retried
    create could make a second pod): a failed create is followed by a look for the pod by its name."""

    def __init__(self, key, opener=None, base=API, sleep=time.sleep):
        if not key:
            raise NotStarted(f"{KEY_ENV} is not set (the owner's RunPod API key, a GitHub Actions secret); RunPod was "
                             "not contacted")
        self._key, self._opener, self._base, self._sleep = key, opener, base.rstrip("/"), sleep

    def _call(self, method, path, body=None, retry=True):
        delays = (2, 5, 15, 30) if retry else ()
        for attempt in range(len(delays) + 1):
            try:
                status, raw = _request(self._opener, method, self._base + path, body,
                                       {"Authorization": f"Bearer {self._key}", "Accept": "application/json"})
            except (urllib.error.URLError, OSError) as e:
                status, raw = None, str(e).encode()
            if status is not None and status < 400:
                try:
                    return json.loads(raw) if raw.strip() else None
                except ValueError:   # an answer that is not JSON: the outcome is unknown (a create may have made a pod)
                    raise RunPodError(f"RunPod {method} {path}: {status} with a body that is not JSON") from None
            if attempt < len(delays) and (status is None or status in RETRY_HTTP):
                self._sleep(delays[attempt])
                continue
            msg = _message(raw).replace(self._key, "***")
            raise RunPodError(f"RunPod {method} {path}: {status or 'no response'} {msg}", status)

    def gpus(self) -> list:
        return (self._call("GET", "/v2/catalog/gpus") or {}).get("gpus") or []

    def pods(self) -> list:
        """Every pod of the account. Only {"pods": [...], "pagination": {"hasNextPage": false}} is a list of pods (the
        shape read from the live API on 16 Dec 2026). Anything else is an error, never an empty list: an empty list
        means "no pod exists" to the duplicate check, to the clean-up after an unknown create and to the sweep. A
        second page is refused rather than guessed at (the paging parameter has not been verified)."""
        ans = self._call("GET", "/v2/pods")
        page = ans.get("pods") if isinstance(ans, dict) else None
        if not isinstance(page, list) or not all(isinstance(x, dict) for x in page):
            raise RunPodError("RunPod GET /v2/pods: the answer is not a list of pods; nothing is assumed about them")
        paging = ans.get("pagination")
        if not isinstance(paging, dict) or paging.get("hasNextPage") is not False:
            raise RunPodError("RunPod GET /v2/pods: the answer does not say it is the whole list (more than one "
                              "page, or no paging field); nothing is assumed about the pods not shown")
        return page

    def pod(self, pod_id):
        try:
            return self._call("GET", f"/v2/pods/{pod_id}")
        except RunPodError as e:
            if e.status == 404:
                return None
            raise

    def create(self, body) -> dict:
        return self._call("POST", "/v2/pods", body, retry=False)

    def terminate(self, pod_id) -> None:
        try:
            self._call("DELETE", f"/v2/pods/{pod_id}")
        except RunPodError as e:
            if e.status != 404:
                raise


class Relay:
    """The pod's relay server (eav/runpod_boot.py) through RunPod's HTTPS proxy, with the run's token."""

    def __init__(self, base, token, opener=None, sleep=time.sleep):
        self._base, self._token, self._opener, self._sleep = base.rstrip("/"), token, opener, sleep

    def _call(self, method, path, body=None, attempts=5, raw=False):
        last = None
        for attempt in range(attempts):
            try:
                status, data = _request(self._opener, method, self._base + path, body,
                                        {"Authorization": f"Bearer {self._token}"})
            except (urllib.error.URLError, OSError) as e:
                status, data = None, str(e).encode()
            if status is not None and status < 400:
                return data if raw else json.loads(data)
            last = RunPodError(f"relay {method} {path}: {status or 'no response'} {_message(data)}", status)
            if status is not None and status not in RETRY_HTTP:
                raise last
            if attempt + 1 < attempts:
                self._sleep(min(30, 2 * (attempt + 1)))
        raise last

    def health(self):
        return self._call("GET", "/health", attempts=1)

    def upload(self, payload: bytes) -> int:
        parts = max(1, -(-len(payload) // PART_BYTES))
        for i in range(parts):
            self._call("PUT", f"/payload?part={i}", payload[i * PART_BYTES:(i + 1) * PART_BYTES])
        return parts

    def start(self, parts, payload: bytes, hf_token=""):
        sha = hashlib.sha256(payload).hexdigest()
        # retry-safe: the relay answers a repeated start of the same payload with the phase it is in; it joins,
        # verifies and unpacks in the background (phase "starting"), so no call waits on a large payload
        return self._call("POST", f"/start?parts={parts}&size={len(payload)}&sha256={sha}",
                          {"hf_token": hf_token} if hf_token else {})

    def status(self):
        return self._call("GET", "/status")

    def stop(self):
        return self._call("POST", "/stop", {})

    def result(self) -> bytes:
        meta = self._call("GET", "/result")
        out = bytearray()
        for i in range(int(meta["parts"])):
            out += self._call("GET", f"/result?part={i}", raw=True)
        data = bytes(out)
        if len(data) != int(meta["size"]) or hashlib.sha256(data).hexdigest() != meta["sha256"]:
            raise RunPodError("result.tar did not arrive whole (size or sha256 differs)")
        return data


# ---------------------------------------------------------------- payload, names, GPU choice

POD_MODULES = ("__init__.py", "modal_run.py", "runpod_worker.py")


def boot_source() -> str:
    return (Path(__file__).with_name("runpod_boot.py")).read_text(encoding="utf-8")


def payload(cells: list, config: dict, archive: bytes, build=None) -> bytes:
    """payload.tar: job.json, cells.json, inputs.zip and eav/{__init__,modal_run,runpod_worker}.py (all stdlib)."""
    built = config["KIND"] in modal_run.BUILD_GPU_KINDS
    first = (modal_run.GPU_IMAGE_PACKAGES + modal_run.image_extras(build)) if built \
        else ("torch", "soundfile", "huggingface_hub")
    job = {"job_id": config["JOB_ID"], "kind": config["KIND"], "apt": APT,
           "pip_layers": [list(first)] + [list(layer) for layer in modal_run.image_layers(config["KIND"])]}
    files = {"job.json": json.dumps(job, sort_keys=True).encode(), "cells.json": json.dumps(cells).encode(),
             "inputs.zip": archive}
    here = Path(__file__).parent
    for name in POD_MODULES:
        files[f"eav/{name}"] = (here / name).read_bytes()
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as tar:
        for name in sorted(files):
            info = tarfile.TarInfo(name)
            info.size, info.mode, info.mtime = len(files[name]), 0o644, 0
            tar.addfile(info, io.BytesIO(files[name]))
    return buf.getvalue()


def run_tag(run_id: str) -> str:
    return hashlib.sha256(run_id.encode()).hexdigest()[:12]


def pod_name(job_id: str, run_id: str, end_at: int) -> str:
    """eav-<job id, 32 chars>-<12 hex of the run id>-<end epoch>: the sweep reads the pod's end from the name."""
    stem = re.sub(r"[^a-z0-9.-]", "-", job_id.lower())[:32].strip(".-")
    return f"{NAME_PREFIX}{stem}-{run_tag(run_id)}-{int(end_at):010d}"


def choose(classes: list, catalog: list, table: dict) -> list:
    """[(class, gpu id, live secure price)] in the job's order, each at or below its class ceiling."""
    rows = {row.get("id"): row for row in catalog if isinstance(row, dict)}
    out = []
    for cls in classes:
        for gid in GPU_IDS[cls]:
            price = ((rows.get(gid) or {}).get("price") or {}).get("secure")
            if isinstance(price, (int, float)) and not isinstance(price, bool) and 0 < price <= table[cls]:
                out.append((cls, gid, float(price)))
    return out


def pod_body(name, gpu_id, disk_gb, token, end_at) -> dict:
    """The pod: EAV_END_AT is the pod's end (also in its name); the relay ends the worker WORKER_END_S before it and
    then asks RunPod to terminate the pod itself, with the pod's own key where RunPod gives the pod one."""
    return {"name": name, "image": IMAGE, "cloud": CLOUD, "startSsh": False, "disk": disk_gb,
            "gpu": {"id": gpu_id, "count": 1},
            "ports": [f"{PORT}/http"], "args": BOOT_ARGS,
            "env": {"EAV_TOKEN": token, "EAV_DIE_AT": str(int(end_at) - WORKER_END_S), "EAV_END_AT": str(int(end_at)),
                    "EAV_API": API, "EAV_PORT": str(PORT), "EAV_HOME": "/eav", "NVIDIA_DISABLE_REQUIRE": "1",
                    "EAV_BOOT": base64.b64encode(boot_source().encode()).decode()}}


def _extract(data, dest: Path) -> None:
    """result.tar into dest exactly (a fresh sibling folder first, then it replaces dest), as modal_run._download;
    data None leaves dest a fresh empty folder (nothing an earlier download left stays behind)."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(dir=dest.parent, prefix=f".{dest.name}-"))
    try:
        with tarfile.open(fileobj=io.BytesIO(data or _EMPTY_TAR)) as tar:
            root = tmp.resolve()
            for m in tar.getmembers():
                target = (tmp / m.name).resolve()
                if not (m.isfile() or m.isdir()) or (target != root and root not in target.parents):
                    raise RunPodError(f"result member {m.name!r} is not a plain file inside the job folder")
            members = [m for m in tar.getmembers() if m.name not in (".", "./")]
            if hasattr(tarfile, "data_filter"):   # Python 3.12+: the stdlib's own safe-extraction filter as well
                tar.extractall(tmp, members=members, filter="data")
            else:
                tar.extractall(tmp, members=members)
        if dest.exists():
            shutil.rmtree(dest)
        os.replace(tmp, dest)
    finally:
        if tmp.exists():
            shutil.rmtree(tmp, ignore_errors=True)


def _empty_tar() -> bytes:
    buf = io.BytesIO()
    tarfile.open(fileobj=buf, mode="w").close()
    return buf.getvalue()


_EMPTY_TAR = _empty_tar()


def _unknown_outcome(e) -> bool:
    """A create whose outcome is unknown (no answer, a 5xx, a body that is not JSON, any other error): RunPod may have
    made the pod. A definite refusal (4xx, a 429 included) made none."""
    return not isinstance(e, RunPodError) or e.status is None or e.status >= 500


# ---------------------------------------------------------------- the run

def run_runpod(notebook, inputs_zip, download_dir, on_contact=None, expected_sha256=None, build=None, rates=None,
               run_id=None, api=None, relay_factory=None, clock=time.monotonic, sleep=time.sleep, now=time.time,
               hf_token=None) -> dict:
    """Run the notebook on one RunPod GPU pod; returns modal_run.run_modal's shape: {"seconds", "usd", "folder",
    "status": "ok" | "hard_stopped" | "failed" | "restarted", "error", "pod_id", "gpu"}. NotStarted (raised) means no
    pod was made and on_contact was never called; after on_contact (called immediately before the first create) the
    run always returns, the pod is always terminated, and the seconds count from that call to the termination."""
    p = plan(notebook, inputs_zip, build, rates)
    cells, config, archive = modal_run._prepare(notebook, inputs_zip, expected_sha256)
    job_id, table = config["JOB_ID"], usd_rates(rates)
    run_id = run_id or f"{job_id}#local-{secrets.token_hex(4)}"
    hf_token = os.environ.get("HF_TOKEN", "") if hf_token is None else hf_token
    api = api or Api(os.environ.get(KEY_ENV, ""))
    try:
        catalog = api.gpus()
        live = [pod for pod in api.pods() if f"-{run_tag(run_id)}-" in str(pod.get("name") or "")]
    except Exception as e:   # an error, or an answer of an unexpected shape: nothing was made
        raise NotStarted(f"RunPod could not be read before any pod was made: {type(e).__name__}: {e}") from None
    if live:
        raise NotStarted(f"a pod for run {run_id} already exists ({', '.join(str(x.get('id')) for x in live)}); "
                         "nothing was started (a run is never started twice)")
    picks = choose(p["gpus"], catalog, table)
    if not picks:
        raise NotStarted(f"no Secure Cloud GPU of {', '.join(p['gpus'])} is listed at or below its rates.json ceiling "
                         f"({', '.join(f'{c} US${table[c]:.2f}/h' for c in p['gpus'])}); nothing was started")
    try:
        token, body_payload = secrets.token_urlsafe(32), payload(cells, config, archive, build)
    except OSError as e:
        raise NotStarted(f"the payload could not be made: {e}") from None
    if on_contact is not None:
        on_contact()
    started = clock()
    names = []   # every name a create used (one per round: the pod's end is in its name)
    pod, gpu, hourly, errors, status, outcome_error = None, None, 0.0, [], "failed", None
    unknown = False   # a create whose outcome is unknown: a pod may exist that this run never heard of
    dest = Path(download_dir) / job_id
    data = None
    try:
        give_up = clock() + CAPACITY_WAIT_S
        rounds = 0
        while True:   # each round tries every GPU in order; a round where all were refused outright waits and retries
            rounds += 1
            errors = []
            end_at = int(now()) + PROVISION_S + p["timeout_seconds"] + DIE_SLACK_S
            name = pod_name(job_id, run_id, end_at)
            names.append(name)
            for cls, gid, price in picks:
                t0 = clock()
                try:
                    made = api.create(pod_body(name, gid, p["disk_gb"], token, end_at))
                    if not isinstance(made, dict) or not made.get("id"):
                        raise RunPodError(f"the create answered without a pod id: {str(made)[:200]}")
                    pod, gpu, hourly, started = made, gid, price, t0
                    break
                except Exception as e:
                    errors.append(f"{gid}: {type(e).__name__}: {e}")
                    unknown = unknown or _unknown_outcome(e)
                    if unknown:
                        started = t0   # a pod may exist from this create on: the seconds count from here
                    try:   # a create that failed after it made a pod
                        found = [x for x in api.pods() if x.get("name") == name and x.get("id")]
                    except Exception:
                        found = []
                    if found:
                        pod, gpu, hourly, started = found[0], gid, price, t0
                        break
                    if unknown:   # never a second create while the first may have made a pod (the finally sweeps it)
                        break
            if pod is not None or unknown or clock() + CAPACITY_RETRY_S > give_up:
                break
            sleep(CAPACITY_RETRY_S)   # no pod exists: nothing is billed while it waits for stock
        if pod is None:
            raise RunPodError(f"no pod could be created ({rounds} round(s) over {CAPACITY_WAIT_S // 60} min at most): "
                              + "; ".join(errors))
        hard_end = started + PROVISION_S + p["timeout_seconds"] + DIE_SLACK_S   # never waits past the pod's end
        relay = (relay_factory or (lambda pid: Relay(PROXY.format(pod=pid, port=PORT), token, sleep=sleep)))(pod["id"])
        refused_since = None
        while True:   # the pod starts, pulls the image and the relay answers
            try:
                phase = relay.health().get("phase")
            except RunPodError as e:
                if getattr(e, "status", None) == 403:
                    refused_since = refused_since or clock()
                    if clock() - refused_since > RELAY_BLOCKED_S:
                        raise RunPodError(f"the pod's relay was refused for {RELAY_BLOCKED_S} s ({e})")
                else:
                    refused_since = None
                if clock() - started > PROVISION_S:
                    raise RunPodError(f"the pod's relay did not answer within {PROVISION_S} s ({e})")
                sleep(POLL_S)
                continue
            if phase != "waiting":
                raise RunPodError(f"the pod's relay is in phase {phase!r} before the run began (its container "
                                  "restarted); nothing was run")
            break
        try:   # which host and driver the pod landed on (the pod is made without a CUDA filter)
            print(json.dumps({"pod": pod["id"], "gpu": gpu, "host": (relay.status() or {}).get("host")}), flush=True)
        except Exception:
            pass
        parts = relay.upload(body_payload)
        relay.start(parts, body_payload, hf_token)
        run_started, stopped, st = clock(), False, {}
        lost_since = None
        while True:
            sleep(POLL_S)
            try:
                st = relay.status()
                lost_since = None
            except RunPodError as e:   # the proxy can drop the relay for a while; the pod goes on working
                lost_since = lost_since if lost_since is not None else clock()
                if clock() - lost_since > RELAY_LOST_S or clock() > hard_end:
                    raise RunPodError(f"the pod's relay stopped answering for {RELAY_LOST_S} s or more (last: {e})")
                continue
            phase = st.get("phase")
            if phase in ("restarted", "waiting"):   # "waiting" again: the container came back without its disk
                status, outcome_error = "restarted", ("RunPod restarted the pod's container after the run began; the "
                                                      "relay's started marker stopped it, so it never ran twice")
                break
            if phase == "start_failed":
                outcome_error = f"the relay could not start the run: {st.get('start_error')}"
                break
            if phase in ("finished", "pack_failed"):
                w = st.get("worker") or {}
                status = {"ok": "ok", "hard_stopped": "hard_stopped"}.get(w.get("outcome"), "failed")
                if stopped or st.get("deadline_passed"):
                    status, outcome_error = "failed", f"stopped at the time limit of {p['timeout_seconds']} s"
                elif status == "failed":
                    outcome_error = w.get("error") or f"worker exit {st.get('exit_code')}: {st.get('log_tail', '')[-500:]}"
                if phase == "pack_failed":
                    status, outcome_error = "failed", f"the outputs could not be packed: {st.get('pack_error')}"
                break
            if clock() > hard_end:
                limit = PROVISION_S + p["timeout_seconds"] + DIE_SLACK_S
                outcome_error = (f"the run did not finish by the pod's end ({limit} s after the first create; "
                                 f"last phase {phase!r})")
                break
            if not stopped and clock() - run_started > p["timeout_seconds"]:
                relay.stop()
                stopped = True
        if st.get("phase") == "finished":
            fetch_since = clock()
            while True:   # a finished run's outputs are worth a wait through a passing proxy outage
                try:
                    data = relay.result()
                    break
                except RunPodError:
                    if clock() - fetch_since > RELAY_LOST_S:
                        raise
                    sleep(POLL_S)
    except Exception as e:   # remote failure: the seconds were still billed
        status, outcome_error = "failed", (outcome_error + "; " if outcome_error else "") + f"{type(e).__name__}: {e}"
    finally:
        if pod is not None:
            try:
                info = api.pod(pod["id"]) or {}
                cost = info.get("cost")
                if isinstance(cost, (int, float)) and not isinstance(cost, bool) and cost > hourly:
                    hourly = float(cost)
            except Exception:
                pass
        # this run's pod and every other pod with its name (a create whose outcome was unknown may have made one)
        doomed = [pod["id"]] if pod is not None else []
        if pod is not None or unknown:
            try:
                doomed += [x["id"] for x in api.pods() if x.get("name") in names and x.get("id") not in doomed]
            except Exception as e:
                if unknown:
                    outcome_error = (outcome_error + "; " if outcome_error else "") + (
                        f"the pods could not be listed to find one an unknown create may have made ({e}): the "
                        "workflow's sweep step terminates it")
        for pod_id in doomed:
            try:
                api.terminate(pod_id)
            except Exception as e:
                status = "failed"
                outcome_error = (outcome_error + "; " if outcome_error else "") + (
                    f"terminate {pod_id} failed ({e}): the workflow's sweep step terminates it")
    seconds = clock() - started
    try:
        _extract(data, dest)
    except Exception as e:
        status = "failed"
        outcome_error = (outcome_error + "; " if outcome_error else "") + f"download: {type(e).__name__}: {e}"
        dest.mkdir(parents=True, exist_ok=True)
    if outcome_error:
        outcome_error = outcome_error.replace(token, "***")
        if hf_token:
            outcome_error = outcome_error.replace(hf_token, "***")
    if pod is None and not unknown:   # every create was refused outright: no pod ever existed, nothing was billed
        usd = 0.0
    else:
        usd = usd_estimate(seconds, hourly or max(table[c] for c in p["gpus"]), p["disk_gb"], rates)
    return {"seconds": seconds, "usd": usd, "folder": dest, "status": status, "error": outcome_error,
            "pod_id": (pod or {}).get("id"), "gpu": gpu}


# ---------------------------------------------------------------- sweep

def sweep(api, now=time.time, run_id=None, grace_s=SWEEP_GRACE_S) -> list:
    """Terminate eav pods past their deadline (the epoch at the end of their name) plus grace_s, or, with run_id,
    every pod of that run. Returns the terminated pod ids. Pods not named by this route are never touched."""
    done, failed = [], []
    for pod in api.pods():
        m = NAME_RE.match(str(pod.get("name") or ""))
        if not m:
            continue
        mine = run_id is not None and m.group(1) == run_tag(run_id)
        if mine or (run_id is None and now() > int(m.group(2)) + grace_s):
            try:   # one pod that will not terminate never keeps the others running
                api.terminate(pod["id"])
                done.append(pod["id"])
            except Exception as e:
                failed.append(f"{pod.get('id')}: {e}")
    if failed:
        raise RunPodError(f"terminated {done}; could not terminate {'; '.join(failed)}")
    return done



# ---------------------------------------------------------------- probe (diagnosis of a refused create)

GQL = "https://api.runpod.io/graphql"
PROBE_GPUS = tuple(g for cls in ("A100-80GB", "H100-80GB", "H200", "L40S", "L4") for g in GPU_IDS[cls])
PROBE_MAX_CREATES = 6


def _gql(api, query):
    status, raw = _request(api._opener, "POST", GQL, {"query": query},
                           {"Authorization": f"Bearer {api._key}", "Accept": "application/json"})
    return status, _message(raw) if (status or 500) >= 400 else json.loads(raw)


def probe(api, now=time.time, out=print) -> dict:
    """Read RunPod's live stock of the route's GPUs (the REST catalog and GraphQL lowestPrice, Secure Cloud), then, on the
    GPU said to be in stock (High first), try allowedCudaVersions in several forms, terminating each pod made at once. At most PROBE_MAX_CREATES creates; a pod
    lives seconds. Every line printed is JSON; no key or token is printed."""
    found = {"catalog": {}, "stock": {}, "creates": []}
    try:
        for row in api.gpus():
            if isinstance(row, dict) and row.get("id") in PROBE_GPUS:
                found["catalog"][row["id"]] = row
    except Exception as e:
        found["catalog_error"] = f"{type(e).__name__}: {e}"
    out(json.dumps({"catalog": found["catalog"], "error": found.get("catalog_error")}, default=str)[:6000])
    for gid in PROBE_GPUS:
        q = ('query { gpuTypes(input: {id: "%s"}) { id memoryInGb secureCloud communityCloud '
             'lowestPrice(input: {gpuCount: 1, secureCloud: true}) { stockStatus uninterruptablePrice '
             'minimumBidPrice } } }' % gid)
        try:
            status, data = _gql(api, q)
        except Exception as e:
            status, data = None, f"{type(e).__name__}: {e}"
        found["stock"][gid] = data
        out(json.dumps({"gpu": gid, "status": status, "graphql": data}, default=str)[:2000])

    def in_stock(gid):
        d = found["stock"].get(gid)
        try:
            lp = d["data"]["gpuTypes"][0]["lowestPrice"]
            return bool(lp and lp.get("stockStatus") and lp.get("uninterruptablePrice"))
        except (TypeError, KeyError, IndexError):
            return False
    def stock(gid):
        try:
            return found["stock"][gid]["data"]["gpuTypes"][0]["lowestPrice"]["stockStatus"]
        except (TypeError, KeyError, IndexError):
            return None
    target = next((g for g in PROBE_GPUS if in_stock(g) and stock(g) == "High"), None) \
        or next((g for g in PROBE_GPUS if in_stock(g)), None)
    out(json.dumps({"target": target}))
    if target is None:
        return found
    token = secrets.token_urlsafe(16)
    end_at = int(now()) + 900
    base = pod_body(f"{NAME_PREFIX}probe-{run_tag(token)}-{end_at:010d}", target, 40, token, end_at)
    def cuda(versions):
        return dict(base, disk=150, gpu={"id": target, "count": 1, "allowedCudaVersions": list(versions)})
    # Probe 1 (13 Dec 2026): the route body was refused and the same body without allowedCudaVersions was not, with
    # the GPU in stock; this tries the filter in other forms to find which values RunPod accepts. Every form is tried
    # (a refused create makes nothing; a made pod is terminated at once).
    variants = [("CUDA 12.8 only", cuda(["12.8"])),
                ("CUDA 12.4 to 12.9 (no 13.0)", cuda(["12.4", "12.5", "12.6", "12.7", "12.8", "12.9"])),
                ("CUDA 12.8, 12.9", cuda(["12.8", "12.9"])),
                ("CUDA 12.4 to 13.0", cuda(["12.4", "12.5", "12.6", "12.7", "12.8", "12.9", "13.0"]))]
    for label, body in variants[:PROBE_MAX_CREATES]:
        rec = {"variant": label, "gpu": target}
        try:
            made = api.create(body)
            rec["created"] = (made or {}).get("id")
        except Exception as e:
            rec["error"] = f"{type(e).__name__}: {e}"[:600]
        if rec.get("created"):
            try:
                api.terminate(rec["created"])
                rec["terminated"] = True
            except Exception as e:
                rec["terminate_error"] = f"{type(e).__name__}: {e}"[:300]
        found["creates"].append(rec)
        out(json.dumps(rec))
    try:   # whatever happened, no probe pod stays
        for x in api.pods():
            if str(x.get("name") or "").startswith(f"{NAME_PREFIX}probe-"):
                api.terminate(x["id"])
                out(json.dumps({"swept": x["id"]}))
    except Exception as e:
        out(json.dumps({"sweep_error": f"{type(e).__name__}: {e}"[:300]}))
    return found


def probe_ua(pod="azywzztbw22007", out=print) -> dict:
    """Free check (no key, no pod): RunPod's proxy answer to Python's default User-Agent and to USER_AGENT, at a
    finished pod's address. Cloudflare's 1010 refusal comes before any routing, so a gone pod still shows it."""
    found = {}
    for label, headers in (("python-urllib default", {}), (USER_AGENT, {"User-Agent": USER_AGENT})):
        req = urllib.request.Request(PROXY.format(pod=pod, port=PORT) + "/health", headers=headers)
        try:
            with urllib.request.build_opener().open(req, timeout=30) as resp:
                status, body = resp.status, resp.read()
        except urllib.error.HTTPError as e:
            status, body = e.code, e.read()
        except Exception as e:
            status, body = None, f"{type(e).__name__}: {e}".encode()
        found[label] = {"status": status, "body": body[:200].decode("utf-8", "replace")}
        out(json.dumps({"user_agent": label, **found[label]}))
    return found


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(prog="python3 -m eav.runpod_run")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sweep", help="terminate eav pods past their deadline (or every pod of --run)")
    s.add_argument("--run", help="a request's pending_run_id: terminate this run's pods whatever their deadline")
    sub.add_parser("probe", help="read live stock and test the pod body (at most a few seconds of one pod)")
    sub.add_parser("probe-ua", help="free: the proxy's answer to each User-Agent (no key, no pod)")
    args = ap.parse_args(argv)
    if args.cmd == "probe-ua":
        probe_ua()
        return 0
    if args.cmd == "probe":
        probe(Api(os.environ.get(KEY_ENV, "")))
        return 0
    if args.cmd == "sweep":
        done = sweep(Api(os.environ.get(KEY_ENV, "")), run_id=args.run)
        print(json.dumps({"terminated": done}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
