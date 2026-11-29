"""Modal route: run a built notebook job on Modal without anyone opening Colab (references/modal-route.md).

Owner approval 29 Nov 2026 (docs/PENDING_VALIDATIONS.md): Modal serverless GPU, pay per second:
up to US$100 per month approved, capped at the modal_month_cap_usd of rates.json (US$42.50, Modal's Starter
plan limit), which is also set as Modal's own workspace spending limit.

The Modal Python SDK and CLI talk gRPC, which this environment's egress proxy cannot carry, so this side never
imports them. eav/modal_app.py is deployed by the manual GitHub workflow .github/workflows/modal-deploy.yml and
exposes three HTTPS endpoints on one host, https://<workspace>--earnalism-av-api.modal.run:

  POST /jobs/<job_id>           submit: an uncompressed tar of submit.json, inputs.zip and job.ipynb (the built
                                notebook, whose cells are the code that runs)
  GET  /jobs/<job_id>           status: state, the GPU it got, its usage (seconds, CPU cores), outputs sha256
  GET  /jobs/<job_id>/outputs   outputs.tar: manifest.json and the outputs, the same flat tar the Colab exchange
                                uploads, verified by exchange.safe_extract and the importer

Every request carries one header, Authorization: Bearer $EAV_MODAL_KEY. The value here may be a placeholder: the
egress proxy injects the real key for the endpoint host, and the endpoint checks it against a Modal Secret. Plain
HTTPS (HTTP/1.1) through urllib only; tests replace _urlopen and nothing here runs at import time.
"""
import hashlib
import io
import json
import math
import os
import tarfile
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

from . import budget, exchange

KINDS = exchange.KINDS   # the notebook GPU kinds; reel_clips keep the Wan route, sfx is a CPU Colab job
SUBMIT_SCHEMA = "earnalism.modal-submit.v1"
URL_ENV, KEY_ENV = "EAV_MODAL_URL", "EAV_MODAL_KEY"
HOST_SUFFIX = ".modal.run"
RATES_KEY = "modal_usd_per_hour"
GPU_NAMES = ("L4", "A100-40GB", "A100-80GB")
CPU_KEY = "cpu_core"
# Modal function names by GPU request; "+L4" is Modal's GPU fallback list (A100 first, an L4 when none is free).
GPU_FUNCTIONS = ("L4", "A100-40GB", "A100-40GB+L4", "A100-80GB", "A100-80GB+L4")
A100_80_ABOVE_GIB = 40   # a job asking for more GPU memory than an A100 40 GB has gets an A100 80 GB
CPU_CORES = 4            # each GPU function requests this many cores (modal_app.CPU_CORES); billed per core-hour
MEMORY_GIB = 48          # each GPU function requests this much memory (modal_app.MEMORY_GIB); billed per GiB-hour
MARGIN = 1.25            # on the forecast and on every settled estimate (fix round 1, I3)
USD_BASIS = "estimate (container clock + overhead + margin)"   # what a settled Modal figure is; never Modal's bill
# Container start, image load and the cells before the notebook's clock (GPU check, model access, licence and
# pinned-package preflights) are outside DEADLINE_SECONDS; the Modal watchdog allows this much on top.
SETUP_S = 900
FUNCTION_TIMEOUT_S = 3 * 3600   # Modal's own timeout on every GPU function; a longer job is refused here
MAX_SUBMIT_BYTES = 1 << 30
MAX_OUTPUT_BYTES = exchange.MAX_OUTPUT_BYTES
TERMINAL = ("finished", "failed", "hard_stop", "watchdog", "restarted")
# A submit whose reply was lost is resubmitted only on the operator's --resubmit, only after Modal answers 404 for the
# job id (no claim, no folder), and only this long after the lost submit (longer than one request timeout).
UNCONFIRMED_WAIT_S = 900
# Only these replies prove nothing started, so only they release the dollar forecast (fix round 1, I2); a 503 does
# too when the app's own body says {"nothing_ran": true} (its spawn failed). Anything else is a lost reply.
RELEASE_STATUSES = (400, 401, 413)
_urlopen = urllib.request.urlopen   # tests replace this
_sleep = time.sleep
_now = time.time


class ModalError(ValueError):
    """The Modal request, rate table or reply is refused; nothing was submitted, imported or settled."""


class ModalHTTPError(ModalError):
    def __init__(self, status, message, body=None):
        super().__init__(message)
        self.status, self.body = status, body if isinstance(body, dict) else {}


def nothing_ran(e: ModalHTTPError) -> bool:
    """True only for a reply that proves the submit started nothing (I2: fail closed)."""
    return e.status in RELEASE_STATUSES or (e.status == 503 and e.body.get("nothing_ran") is True)


def month_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m")


# ---------------------------------------------------------------- rates, GPU and forecast
MEMORY_KEY, OVERHEAD_KEY = "memory_gib_hour", "start_overhead"


def usd_rates(rates: dict) -> dict:
    """{L4, A100-40GB, A100-80GB, cpu_core, memory_gib_hour: US$ per hour, start_overhead_s: seconds} from rates.json
    "modal_usd_per_hour"; every row needs its source and is never defaulted."""
    table = rates.get(RATES_KEY) if isinstance(rates, dict) else None
    if not isinstance(table, dict):
        raise ModalError(f"rates.json has no {RATES_KEY} table (US$ per hour of L4, A100-40GB, A100-80GB, a CPU "
                         "core and a GiB of memory, and the start overhead in seconds, each with its source); a Modal "
                         "job is never forecast without it")
    out = {}
    row = table.get(OVERHEAD_KEY)
    v = row.get("seconds") if isinstance(row, dict) else None
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v < 0 \
            or not str(row.get("source") or "").strip():
        raise ModalError(f"rates.json {RATES_KEY}.{OVERHEAD_KEY} needs seconds (container start and image load) "
                         "and a source")
    out["start_overhead_s"] = float(v)
    for name in (*GPU_NAMES, CPU_KEY, MEMORY_KEY):
        row = table.get(name)
        v = row.get("usd_per_hour") if isinstance(row, dict) else None
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v <= 0 \
                or not str(row.get("source") or "").strip():
            raise ModalError(f"rates.json {RATES_KEY}.{name} needs a usd_per_hour above 0 and a source")
        out[name] = float(v)
    return out


def gpu_choice(build: dict) -> dict:
    """The Modal GPU the job's build manifest prefers (A100 when it asks for more than 24 GiB, else L4) and its L4
    fallback, if the build gave it one (the same rule as the Colab notebook's GPU cell)."""
    gpu = build.get("gpu") or {}
    preferred = gpu.get("preferred")
    if preferred == "a100":
        name = "A100-80GB" if int(build.get("min_vram_gib") or 0) > A100_80_ABOVE_GIB else "A100-40GB"
    elif preferred == "l4":
        name = "L4"
    else:
        raise ModalError(f"the build manifest prefers GPU {preferred!r}; the Modal route runs L4 or A100 jobs only")
    fallback = "L4" if name != "L4" and gpu.get("fallback") == "l4" else None
    return {"preferred": name, "fallback": fallback, "function": name + ("+L4" if fallback else "")}


def watchdog_seconds(build: dict) -> int:
    """Modal stops the container at the longer of the notebook's own hard stops (preferred and L4) plus SETUP_S."""
    l4 = ((build.get("gpu") or {}).get("l4_settings") or {}).get("deadline_seconds") or 0
    return int(max(int(build["deadline_seconds"]), int(l4)) + SETUP_S)


def _usd(seconds, gpu_rate, cores, memory_gib, table) -> float:
    hours = (seconds + table["start_overhead_s"]) / 3600
    return hours * (gpu_rate + cores * table[CPU_KEY] + memory_gib * table[MEMORY_KEY]) * MARGIN


def usd_forecast(build: dict, rates: dict) -> float:
    """Dollars the job may cost: (the watchdog's seconds + the start overhead) at the dearer of its GPUs, CPU_CORES
    cores and MEMORY_GIB of memory, times MARGIN."""
    table, choice = usd_rates(rates), gpu_choice(build)
    gpu = max(table[g] for g in (choice["preferred"], choice["fallback"]) if g)
    return _usd(watchdog_seconds(build), gpu, CPU_CORES, MEMORY_GIB, table)


def _usage(usage: dict) -> tuple:
    if not isinstance(usage, dict):
        raise ModalError("Modal reported no usage for this job")
    gpu, secs, cores = usage.get("gpu"), usage.get("seconds"), usage.get("cpu_cores", CPU_CORES)
    for what, v in (("seconds", secs), ("cpu_cores", cores)):
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v < 0:
            raise ModalError(f"Modal reported an unreadable usage {what}: {v!r}")
    return gpu, float(secs), float(cores)


def usd_of(usage: dict, rates: dict) -> float:
    """The app's usage report (GPU, in-container seconds, CPU cores, memory) as a dollar ESTIMATE (USD_BASIS):
    (seconds + start overhead) at rates.json modal_usd_per_hour, times MARGIN. It is not Modal's bill; the bill is
    recorded monthly with modal-reconcile."""
    gpu, secs, cores = _usage(usage)
    table = usd_rates(rates)
    if gpu not in GPU_NAMES:
        raise ModalError(f"Modal reported GPU {gpu!r}, which has no rate in {RATES_KEY}; nothing was settled")
    mem = usage.get("memory_gib", MEMORY_GIB)
    if isinstance(mem, bool) or not isinstance(mem, (int, float)) or not math.isfinite(mem) or mem < 0:
        raise ModalError(f"Modal reported an unreadable usage memory_gib: {mem!r}")
    return _usd(secs, table[gpu], cores, max(float(mem), MEMORY_GIB), table)


def units_of(usage: dict, kind: str, rates: dict) -> float:
    """The CU figure the ledger settles beside the dollars: the run's hours at the job kind's measured CU rate for
    that GPU class (A100 or L4), as its forecast was reserved. The title's lifetime CU cap keeps counting it."""
    gpu, secs, _ = _usage(usage)
    cls = "a100" if str(gpu).startswith("A100") else "l4"
    return secs / 3600 * budget.units_per_hour({"kind": kind, "gpu": cls}, rates, cls)


# ---------------------------------------------------------------- transport
def endpoint(url: str) -> str:
    parts = urlsplit((url or "").strip())
    host = parts.hostname or ""
    if (parts.scheme != "https" or not host.endswith(HOST_SUFFIX) or host == HOST_SUFFIX[1:]
            or parts.username or parts.password or parts.port or parts.query or parts.fragment
            or parts.path not in ("", "/")):
        raise ModalError(f"the Modal endpoint must be https://<workspace>--earnalism-av-api{HOST_SUFFIX} with no "
                         f"path (${URL_ENV} or --endpoint), not {url!r}")
    return f"https://{host}"


def request(method, url, key, data=None, content_type=None, dest=None, max_bytes=1 << 20):
    """One HTTPS request with a single Authorization: Bearer header. Returns the body (or writes it to dest)."""
    headers = {"Authorization": f"Bearer {key}", "Accept": "application/json, application/x-tar"}
    if data is not None:
        headers.update({"Content-Type": content_type, "Content-Length": str(len(data))})
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        r = _urlopen(req, timeout=600)
    except urllib.error.HTTPError as e:
        try:
            body = json.loads(e.read(65536) or b"{}")
        except (ValueError, AttributeError, OSError):
            body = {}
        detail = body.get("error", "") if isinstance(body, dict) else ""
        raise ModalHTTPError(e.code, f"Modal {method} {urlsplit(url).path} failed: HTTP {e.code}"
                                     + (f" ({detail})" if detail else ""), body) from None
    except (urllib.error.URLError, OSError) as e:
        raise ModalHTTPError(None, f"Modal {method} {urlsplit(url).path} got no answer: {e}") from None
    try:
        return _read(r, method, url, dest, max_bytes)
    except (OSError, TimeoutError) as e:   # a reset or read timeout mid-reply: the reply is lost, not refused
        raise ModalHTTPError(None, f"Modal {method} {urlsplit(url).path} reply was cut off: {e}") from None


def _read(r, method, url, dest, max_bytes):
    with r:
        if not 200 <= r.status < 300:
            raise ModalHTTPError(r.status, f"Modal {method} {urlsplit(url).path} failed: HTTP {r.status}")
        if dest is None:
            body = r.read(max_bytes + 1)
            if len(body) > max_bytes:
                raise ModalError(f"Modal's reply to {method} {urlsplit(url).path} is too large")
            return body
        total = 0
        with open(dest, "xb") as out:
            while block := r.read(1 << 20):
                total += len(block)
                if total > max_bytes:
                    raise ModalError(f"outputs.tar is larger than {max_bytes} bytes")
                out.write(block)
        return None


def _json(body: bytes) -> dict:
    try:
        doc = json.loads(body or b"{}")
    except ValueError:
        raise ModalError("Modal's reply is not JSON") from None
    if not isinstance(doc, dict):
        raise ModalError("Modal's reply is not a JSON object")
    return doc


def submission(job_id, title, kind, inputs_zip: Path, notebook: Path, build: dict) -> bytes:
    """The submit body: a flat uncompressed tar of submit.json, inputs.zip and job.ipynb."""
    inputs, nb = Path(inputs_zip).read_bytes(), Path(notebook).read_bytes()
    doc = {"schema": SUBMIT_SCHEMA, "job_id": job_id, "title": title, "kind": kind,
           "gpu_function": gpu_choice(build)["function"], "watchdog_seconds": watchdog_seconds(build),
           "deadline_seconds": int(build["deadline_seconds"]),
           "inputs_sha256": hashlib.sha256(inputs).hexdigest(), "notebook_sha256": hashlib.sha256(nb).hexdigest()}
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w", format=tarfile.PAX_FORMAT) as t:
        for name, data in (("submit.json", json.dumps(doc, sort_keys=True).encode()), ("inputs.zip", inputs),
                           ("job.ipynb", nb)):
            info = tarfile.TarInfo(name)
            info.size, info.mtime = len(data), 0
            t.addfile(info, io.BytesIO(data))
    body = buf.getvalue()
    if len(body) > MAX_SUBMIT_BYTES:
        raise ModalError(f"the submission is {len(body)} bytes, over the {MAX_SUBMIT_BYTES}-byte limit")
    return body


def submit(base, key, job_id, body) -> dict:
    return _json(request("POST", f"{base}/jobs/{job_id}", key, body, "application/x-tar"))


def status(base, key, job_id) -> dict:
    doc = _json(request("GET", f"{base}/jobs/{job_id}", key))
    if doc.get("job_id") != job_id:
        raise ModalError(f"Modal's status reply names job {doc.get('job_id')!r}, not {job_id}")
    return doc


def fetch_outputs(base, key, job_id, dest: Path) -> None:
    request("GET", f"{base}/jobs/{job_id}/outputs", key, dest=dest, max_bytes=MAX_OUTPUT_BYTES)
