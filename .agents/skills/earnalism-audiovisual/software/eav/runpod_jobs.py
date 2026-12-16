"""Runpod job adapter: one pod runs one command, then is terminated. Built and tested offline; live dispatch is
blocked in this build (LIVE_ENABLED is False). Contacts no provider unless someone later enables it.

`eav runpod-job plan | status | run` (references/runpod-jobs.md). Every step is written to a per-job state file
(atomic write, file lock held for the whole run) before the next step starts. The shared ledger
(provider_spend.py) is reserved BEFORE the create call and settled only once termination is confirmed.

Rules that matter:
- the create call is dispatched once. "create dispatched" is written to the state file before the HTTP call. A
  timeout, a 5xx, a restart or a second process never creates again: the pod is found by its unique name and adopted;
  none or several found keeps the reservation and stops (a person decides).
- the account balance is read through the transport and only {"balance_read_at", "covers_worst_case"} is kept. The
  figure never reaches the state file, the ledger, a log line or an exception message.
- every transport error text goes through the ledger's secret scrubber before it is stored or printed.
- money is decimal.Decimal; a JSON float in a spec is refused.
- the operation and field names in _QUERIES / _create_input are UNVERIFIED (the documentation host was not reachable
  when this was written) and were never exercised against the live API; correct them there, nowhere else.
"""
import contextlib
import fcntl
import hashlib
import json
import os
import re
import time
from datetime import datetime, timedelta, timezone
from decimal import ROUND_CEILING, Decimal, InvalidOperation
from pathlib import Path

from . import provider_spend as ps

LIVE_ENABLED = False                 # stays False in this package: `run --live` refuses while it is
MAX_MINUTES_CEILING = 180
TEARDOWN_MARGIN_MIN = 10
PRICE_MAX_AGE_H = 24
BALANCE_MARGIN = Decimal("0.50")     # US$ kept spare on top of the worst case when the balance is checked
HOURS_PER_MONTH = Decimal(720)
TERMINATE_RETRIES = 3
POLL_ERRORS_MAX = 3
CENT = Decimal("0.01")
ENDPOINT = "https://api.runpod.io/graphql"
SPEC_SCHEMA = "eav.runpod-job-spec/1"
AUTH_SCHEMA = "eav.runpod-job-authorisation/1"
STATE_SCHEMA = "eav.runpod-job-state/1"
_JOB_ID = re.compile(r"^[a-z0-9][a-z0-9-]{2,40}$")
_SECRET_NAME = re.compile(r"(?i)(key|token|secret|passw|credential|auth|bearer)")
_ENV_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,63}$")
FINAL = ("SETTLED", "SETTLED_UNKNOWN", "RELEASED")
EXIT_OK, EXIT_REFUSED, EXIT_STOP = 0, 1, 2

# --------------------------------------------------------------------------------------------------------------
# The ONLY place that names Runpod operations and fields. Every entry is UNVERIFIED (see references/runpod-jobs.md).
_QUERIES = {
    "balance": "query { myself { clientBalance } }",
    "pods": "query { myself { pods { id name desiredStatus costPerHr runtime { uptimeInSeconds } } } }",
    "create": "mutation Create($input: PodFindAndDeployOnDemandInput) { podFindAndDeployOnDemand(input: $input) "
              "{ id name desiredStatus costPerHr } }",
    "terminate": "mutation Terminate($input: PodTerminateInput!) { podTerminate(input: $input) }",
}


def _create_input(spec, pod_name):
    """The create mutation's input object (UNVERIFIED field names)."""
    return {"cloudType": "ALL", "gpuCount": spec["gpu_count"], "gpuTypeId": spec["gpu_type_id"],
            "containerDiskInGb": spec["container_disk_gb"], "volumeInGb": spec["volume_gb"],
            "volumeMountPath": "/workspace", "name": pod_name, "imageName": spec["image"],
            "dockerArgs": spec["command"], "env": [{"key": k, "value": v} for k, v in sorted(spec["env"].items())]}


def _pods(resp):
    """The pod list out of a pods response (UNVERIFIED shape); ValueError when it is not one."""
    try:
        pods = resp["data"]["myself"]["pods"]
        if not isinstance(pods, list) or not all(isinstance(p, dict) for p in pods):
            raise TypeError
        return pods
    except (KeyError, TypeError):
        raise ValueError("the pod list came back in an unexpected shape") from None


def _created_pod(resp):
    try:
        pod = resp["data"]["podFindAndDeployOnDemand"]
        return pod if isinstance(pod, dict) and pod.get("id") else None
    except (KeyError, TypeError):
        return None


def _balance(resp):
    try:
        return Decimal(str(resp["data"]["myself"]["clientBalance"]))
    except (KeyError, TypeError, InvalidOperation):
        raise ValueError("the balance came back in an unexpected shape") from None


# --------------------------------------------------------------------------------------------------------------
class Refused(Exception):
    def __init__(self, *reasons):
        self.reasons = [str(r) for r in reasons]
        super().__init__("; ".join(self.reasons))


class TransportError(Exception):
    """A transport failure. status is the HTTP status, or None for a timeout or a lost connection."""

    def __init__(self, message, status=None):
        super().__init__(message)
        self.status = status


class Transport:
    """One method: post(query, variables) -> the decoded JSON response. Tests inject a fake."""

    def post(self, query, variables=None) -> dict:
        raise NotImplementedError


class LiveTransport(Transport):
    """Sends the GraphQL document with the placeholder bearer value; the session's proxy supplies the real key.
    Reads no credential. Never constructed while LIVE_ENABLED is False."""

    def __init__(self, timeout_s=30):
        self.timeout_s = timeout_s

    def post(self, query, variables=None) -> dict:
        import urllib.error
        import urllib.request
        body = json.dumps({"query": query, "variables": variables or {}}).encode("utf-8")
        req = urllib.request.Request(ENDPOINT, data=body, method="POST", headers={
            "Content-Type": "application/json", "Authorization": "Bearer placeholder"})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout_s) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            raise TransportError(f"HTTP {e.code}", e.code) from None
        except (OSError, ValueError) as e:
            raise TransportError(type(e).__name__) from None


def scrub(text) -> str:
    """The text with anything the ledger's secret patterns match replaced."""
    s = str(text)
    for p in ps.SECRET_PATTERNS:
        s = p.sub("[redacted]", s)
    return s[:300]


def _usd(d: Decimal) -> str:
    return str(d.quantize(CENT, rounding=ROUND_CEILING))


def _dec(v, what) -> Decimal:
    if isinstance(v, bool) or not isinstance(v, (str, int)):
        raise Refused(f"{what} must be a decimal string (a float or other type is refused)")
    try:
        d = Decimal(v)
    except InvalidOperation:
        raise Refused(f"{what} is not a number") from None
    if not d.is_finite() or d < 0:
        raise Refused(f"{what} must be a finite amount of at least 0")
    return d


def _whole(v, what, low=0) -> int:
    if isinstance(v, bool) or not isinstance(v, int) or v < low:
        raise Refused(f"{what} must be a whole number of at least {low}")
    return v


def _when(v, what) -> datetime:
    try:
        d = datetime.fromisoformat(str(v).replace("Z", "+00:00"))
    except ValueError:
        raise Refused(f"{what} is not an ISO date and time") from None
    return d.astimezone(timezone.utc) if d.tzinfo else d.replace(tzinfo=timezone.utc)


def pod_name(job_id) -> str:
    return f"eav-job-{job_id}"


def load_spec(path):
    try:
        return ps._loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise Refused(f"the job spec cannot be read: {scrub(e)}") from None


# ---------------------------------------------------------------- plan
def plan(spec, now=None) -> dict:
    """The validated plan with its worst case, or Refused with every reason found. Pure: no file, no network."""
    now = ps._utc(now)
    why = []
    if not isinstance(spec, dict):
        raise Refused("the job spec must be a JSON object")
    if spec.get("schema") not in (None, SPEC_SCHEMA):
        why.append(f"schema must be {SPEC_SCHEMA}")
    out = {"schema": SPEC_SCHEMA}

    def need(name, fn):
        try:
            out[name] = fn(spec.get(name))
        except Refused as e:
            why.append(f"{name}: {e}")

    def text(v):
        if not isinstance(v, str) or not v.strip():
            raise Refused("is required text")
        return v

    def job(v):
        if not isinstance(v, str) or not _JOB_ID.match(v):
            raise Refused("must be 3 to 41 characters of a-z, 0-9 and - (starting with a letter or digit)")
        return v

    def mins(v):
        if v is None:
            raise Refused("max_minutes is missing")
        v = _whole(v, "max_minutes", 1)
        if v > MAX_MINUTES_CEILING:
            raise Refused(f"max_minutes {v} is above the hard ceiling {MAX_MINUTES_CEILING}")
        return v

    def env(v):
        v = {} if v is None else v
        if not isinstance(v, dict) or not all(isinstance(k, str) and isinstance(x, str) for k, x in v.items()):
            raise Refused("must map names to string values")
        for k in v:
            if not _ENV_NAME.match(k) or _SECRET_NAME.search(k):
                raise Refused(f"the name {k[:30]!r} looks like a key or token; secrets are never passed to a job")
        return v

    need("job_id", job)
    need("title", text)
    need("gpu_type_id", text)
    need("policy_model", text)
    need("image", text)
    need("command", text)
    need("project", lambda v: "earnalism" if v is None else text(v))
    need("gpu_count", lambda v: _whole(v, "gpu_count", 1))
    need("container_disk_gb", lambda v: _whole(v, "container_disk_gb", 0))
    need("volume_gb", lambda v: _whole(v, "volume_gb", 0))
    need("max_minutes", mins)
    need("env", env)
    need("cap_usd", lambda v: _dec(v, "cap_usd"))
    pr = spec.get("price")
    if not isinstance(pr, dict):
        why.append("price: the hourly price read (usd_per_hour, storage_usd_per_gb_month, read_at, source) is required")
    else:
        try:
            out["usd_per_hour"] = _dec(pr.get("usd_per_hour"), "price.usd_per_hour")
            out["storage_usd_per_gb_month"] = _dec(pr.get("storage_usd_per_gb_month"),
                                                   "price.storage_usd_per_gb_month")
            read_at = _when(pr.get("read_at"), "price.read_at")
            out["price_read_at"] = read_at.isoformat()
            out["price_source"] = text(pr.get("source"))
            if read_at > now + timedelta(minutes=5):
                why.append("price.read_at is in the future")
            elif now - read_at > timedelta(hours=PRICE_MAX_AGE_H):
                why.append(f"the price was read more than {PRICE_MAX_AGE_H} h ago; read it again")
        except Refused as e:
            why.append(f"price: {e}")
    for k in ("command", "env"):
        if k in out and ps.has_secret(out[k]):
            why.append(f"{k} matches a secret pattern; nothing is planned")
    if why:
        raise Refused(*why)
    minutes = out["max_minutes"] + TEARDOWN_MARGIN_MIN
    compute = out["usd_per_hour"] * out["gpu_count"] * minutes / 60
    storage = (out["container_disk_gb"] + out["volume_gb"]) * out["storage_usd_per_gb_month"] * minutes \
        / (60 * HOURS_PER_MONTH)
    worst = (compute + storage).quantize(CENT, rounding=ROUND_CEILING)
    out.update(teardown_margin_min=TEARDOWN_MARGIN_MIN, billed_minutes_worst=minutes,
               compute_usd=_usd(compute), storage_usd=_usd(storage), worst_case_usd=_usd(worst),
               pod_name=pod_name(out["job_id"]), spec_sha256=hashlib.sha256(
                   json.dumps(spec, sort_keys=True).encode("utf-8")).hexdigest())
    if worst > out["cap_usd"]:
        raise Refused(f"the worst case US${_usd(worst)} is above the per-job cap US${out['cap_usd']}")
    return out


def plan_lines(p) -> list:
    return [f"job {p['job_id']}: {p['title']}",
            f"  pod name {p['pod_name']}; {p['gpu_count']} x {p['gpu_type_id']}; image {p['image']}",
            f"  at most {p['max_minutes']} min plus {p['teardown_margin_min']} min teardown margin",
            f"  worst case US${p['worst_case_usd']} (compute US${p['compute_usd']}, storage US${p['storage_usd']}) "
            f"against the per-job cap US${p['cap_usd']}",
            f"  price read {p['price_read_at']} from {p['price_source']}"]


# ---------------------------------------------------------------- authorisation
def check_authorisation(path, job_id, worst) -> None:
    if not path:
        raise Refused("no job authorisation record given (--authorisation); the owner's go-ahead for this job is "
                      "required")
    try:
        doc = ps._loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise Refused("the job authorisation record cannot be read") from None
    if not isinstance(doc, dict) or doc.get("schema") != AUTH_SCHEMA:
        raise Refused(f"the authorisation record is not {AUTH_SCHEMA}")
    if ps.has_secret(doc):
        raise Refused("the authorisation record looks like it holds a secret")
    if doc.get("job_id") != job_id:
        raise Refused("the authorisation record is for another job id")
    if not str(doc.get("owner_words") or "").strip() or not str(doc.get("date") or "").strip():
        raise Refused("the authorisation record needs the owner's quoted words and a date")
    if _dec(doc.get("cap_usd"), "authorisation cap_usd") < worst:
        raise Refused("the authorised cap is smaller than the job's worst case")


# ---------------------------------------------------------------- state file
def state_path(state_dir, job_id) -> Path:
    return Path(state_dir) / f"{job_id}.state.json"


def load_state(path):
    p = Path(path)
    if not p.exists():
        return None
    try:
        doc = json.loads(p.read_text(encoding="utf-8"))
        if doc.get("schema") != STATE_SCHEMA:
            raise ValueError
        return doc
    except (OSError, ValueError, AttributeError):
        raise Refused(f"{p.name} is not a readable job state file; a person must look at it") from None


def _write_state(path: Path, doc):
    if ps.has_secret(doc):
        raise Refused("the state would hold something that looks like a secret; nothing is recorded")
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(json.dumps(doc, indent=1, sort_keys=True) + "\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


@contextlib.contextmanager
def _job_lock(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(str(path) + ".lock", "a") as f:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise Refused("another run holds this job's lock; nothing was sent by this one") from None
        try:
            yield
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)


# ---------------------------------------------------------------- the run
class Runner:
    def __init__(self, spec, *, ledger, policy, readiness, authorisation, state_dir, transport, is_done, sleep=time.sleep,
                 now=None, poll_s=30, out=print):
        self.spec, self.ledger, self.policy = spec, Path(ledger), policy
        self.readiness, self.authorisation = readiness, authorisation
        self.transport, self.is_done, self.sleep = transport, is_done, sleep
        self.clock = now or (lambda: datetime.now(timezone.utc))
        self.poll_s, self.out = poll_s, out
        self.path = state_path(state_dir, spec.get("job_id") if isinstance(spec, dict) else "x")
        self.st = None

    # -- helpers
    def say(self, text):
        self.out(scrub(text))

    def _now(self):
        return ps._utc(self.clock())

    def _set(self, status, **kw):
        at = self._now().isoformat()
        self.st.update(kw, status=status, updated_at=at)
        self.st.setdefault("history", []).append({"at": at, "status": status})
        _write_state(self.path, self.st)

    def _post(self, name, variables=None):
        return self.transport.post(_QUERIES[name], variables)

    def _list(self):
        return _pods(self._post("pods"))

    def stop(self, status, message, code=EXIT_STOP):
        self._set(status, message=scrub(message))
        self.say(f"STOP: {message}")
        return code

    # -- entry
    def execute(self, live=False) -> int:
        try:
            self.plan = p = plan(self.spec, self._now())
        except Refused as e:
            for r in e.reasons:
                self.say(f"REFUSED: {r}")
            return EXIT_REFUSED
        self.say("\n".join(plan_lines(p)))
        if live and not LIVE_ENABLED:
            self.say("REFUSED: live dispatch is blocked in this build")
            return EXIT_REFUSED
        try:
            ok, why = ps.ready("runpod", self.readiness)
            if not ok:
                raise Refused(f"readiness: {why}")
            check_authorisation(self.authorisation, p["job_id"], Decimal(p["worst_case_usd"]))
        except Refused as e:
            for r in e.reasons:
                self.say(f"REFUSED: {r}")
            return EXIT_REFUSED
        if not live:
            self.say("dry run: readiness and authorisation are in order; nothing was sent, reserved or written "
                     "(add --live to dispatch)")
            return EXIT_OK
        try:
            with _job_lock(self.path):
                return self._live(p)
        except (Refused, ps.Refusal) as e:
            self.say(f"REFUSED: {e}")
            return EXIT_REFUSED

    def _live(self, p) -> int:
        self.st = load_state(self.path)
        if self.st is None:
            self.st = {"schema": STATE_SCHEMA, "job_id": p["job_id"], "pod_name": p["pod_name"],
                       "spec_sha256": p["spec_sha256"], "worst_case_usd": p["worst_case_usd"],
                       "ledger_key": f"{p['job_id']}#1", "pod_id": None, "history": []}
        elif self.st.get("spec_sha256") != p["spec_sha256"]:
            raise Refused("the state file belongs to a different spec for this job id; a person must look")
        status = self.st.get("status")
        if status in FINAL:
            self.say(f"job {p['job_id']} is already {status}; nothing to do")
            return EXIT_OK
        if status in (None, "RESERVING"):
            code = self._before_reserve(p)
            if code is not None:
                return code
            status = self.st["status"]
        if status == "RESERVED":
            code = self._create(p)
            if code is not None:
                return code
            status = self.st["status"]
        if status in ("CREATE_DISPATCHED", "CREATE_AMBIGUOUS"):
            code = self._adopt(p)
            if code is not None:
                return code
            status = self.st["status"]
        if status in ("POD_CREATED", "POLLING"):
            self._poll(p)
            status = self.st["status"]
        if status in ("TERMINATING", "TERMINATE_UNCONFIRMED"):
            code = self._terminate()
            if code is not None:
                return code
            status = self.st["status"]
        if status == "TERMINATED":
            return self._settle(p)
        return self.stop("STUCK", f"the state {status} is not one this build resumes; a person must look")

    # -- a, b done; c, d, e
    def _before_reserve(self, p):
        if self.st.get("status") is None:
            self._set("PLANNED")
        try:
            bal = _balance(self._post("balance"))
        except (TransportError, ValueError) as e:
            raise Refused(f"the balance could not be read: {scrub(e)}") from None
        covers = bal >= Decimal(p["worst_case_usd"]) + BALANCE_MARGIN
        del bal                                            # the figure goes no further than this comparison
        self.st.update(balance_read_at=self._now().isoformat(), covers_worst_case=covers)
        if not covers:
            self._set("PLANNED")
            raise Refused("the account balance does not cover the worst case plus the margin")
        try:
            pods = self._list()
        except (TransportError, ValueError) as e:
            raise Refused(f"the idle check could not read the pod list: {scrub(e)}") from None
        if pods:                                           # no state file owns a pod yet: any pod is someone else's
            raise Refused("the account already has a pod this job does not own; not starting")
        self._set("RESERVING")
        r = ps.reserve(self.ledger, self.policy, provider="runpod", project=p["project"], request_id=p["job_id"],
                       attempt=1, model=p["policy_model"], model_version=p["image"],
                       candidate_sha256=p["spec_sha256"],
                       source_sha256=hashlib.sha256(p["command"].encode("utf-8")).hexdigest(),
                       request={"units": p["worst_case_usd"]}, readiness=self.readiness, now=self._now())
        if r["verdict"] == "refused":
            self._set("PLANNED")
            raise Refused("the ledger refused the reservation: " + "; ".join(scrub(x) for x in r["reasons"]))
        self._set("RESERVED", reserved_usd=r["worst_case_usd"])
        return None

    # -- f
    def _create(self, p):
        self._set("CREATE_DISPATCHED", create_dispatched_at=self._now().isoformat())
        try:
            resp = self._post("create", {"input": _create_input(self.spec, p["pod_name"])})
        except TransportError as e:
            return self.stop("CREATE_AMBIGUOUS", f"the create call outcome is unknown ({scrub(e)}); the reservation "
                             "is kept and nothing is created again. A later run adopts the pod by its name, or a "
                             "person decides")
        pod = _created_pod(resp)
        if pod is None:
            try:
                found = [x for x in self._list() if x.get("name") == p["pod_name"]]
            except (TransportError, ValueError):
                found = None
            if found == []:
                ps.release(self.ledger, self.st["ledger_key"], reason="create call was rejected; no pod exists")
                self._set("RELEASED", message="the create call was rejected and no pod exists; reservation released")
                self.say("REFUSED: the create call was rejected; no pod exists; reservation released")
                return EXIT_REFUSED
            return self.stop("CREATE_AMBIGUOUS", "the create reply held no pod and the pod list is not clear; the "
                             "reservation is kept; a person decides")
        self._set("POD_CREATED", pod_id=str(pod["id"]))
        return None

    def _adopt(self, p):
        try:
            found = [x for x in self._list() if x.get("name") == p["pod_name"]]
        except (TransportError, ValueError) as e:
            return self.stop("CREATE_AMBIGUOUS", f"the pod list could not be read ({scrub(e)}); the reservation is "
                             "kept; nothing is created again")
        if len(found) != 1:
            return self.stop("CREATE_AMBIGUOUS", f"{len(found)} pods are named {p['pod_name']} after an unconfirmed "
                             "create; the reservation is kept and nothing is created again; a person decides in "
                             "the Runpod console")
        self._set("POD_CREATED", pod_id=str(found[0]["id"]), adopted=True)
        return None

    # -- g
    def _poll(self, p):
        start = _when(self.st["create_dispatched_at"], "create_dispatched_at")
        deadline = start + timedelta(minutes=p["max_minutes"])
        self._set("POLLING")
        errors, reason = 0, None
        job = {"job_id": p["job_id"], "pod_id": self.st["pod_id"], "pod_name": p["pod_name"]}
        while reason is None:
            remaining = (deadline - self._now()).total_seconds()
            if remaining <= 0:
                reason = "deadline"
                break
            try:
                mine = [x for x in self._list() if x.get("id") == self.st["pod_id"]]
                errors = 0
            except (TransportError, ValueError):
                errors += 1
                if errors >= POLL_ERRORS_MAX:
                    reason = "poll_errors"
                    break
                self.sleep(min(self.poll_s, remaining))
                continue
            if not mine:
                reason = "pod_gone"
            elif mine[0].get("desiredStatus") == "EXITED":
                reason = "pod_exited"
            else:
                try:
                    if self.is_done(job):
                        reason = "done"
                        break
                except Exception as e:                     # the caller's check must never leave a pod running
                    reason = "is_done_error"
                    self.st["message"] = scrub(e)
                    break
                self.sleep(min(self.poll_s, max(remaining, 0)))
        self._set("TERMINATING", stop_reason=reason)

    # -- g, terminate and confirm
    def _terminate(self):
        pod_id = self.st["pod_id"]
        for _ in range(TERMINATE_RETRIES):
            try:
                self._post("terminate", {"input": {"podId": pod_id}})
            except TransportError:
                pass
            try:
                gone = not any(x.get("id") == pod_id for x in self._list())
            except (TransportError, ValueError):
                gone = False
            if gone:
                self._set("TERMINATED", terminated_confirmed_at=self._now().isoformat())
                return None
            self.sleep(min(self.poll_s, 10))
        msg = (f"pod {pod_id} could not be confirmed gone after {TERMINATE_RETRIES} attempts. A person must remove "
               "it in the Runpod console NOW. The reservation is kept.")
        self.stop("TERMINATE_UNCONFIRMED", msg)
        return EXIT_STOP

    # -- h
    def _settle(self, p):
        cost = self.cost(p)
        key = self.st["ledger_key"]
        if cost is None:
            r = ps.settle(self.ledger, self.policy, key, outcome="unknown", now=self._now())
            status = "SETTLED_UNKNOWN"
            note = "a cost input is missing; the full reservation stays counted"
        else:
            r = ps.settle(self.ledger, self.policy, key, outcome="ok", usage={"units": _usd(cost)}, now=self._now())
            status = "SETTLED"
            note = "settled from the plan's price and the wall clock; not reconciled with the bill"
        if not r["ok"]:
            return self.stop("TERMINATED", f"the ledger would not settle: {'; '.join(r['reasons'])}")
        self._set(status, message=note, settle={"counted_usd": r["counted_usd"], "usage_usd": r["usage_usd"],
                                                "billed_usd": None, "reconciled": False})
        self.say(f"job {p['job_id']}: {status}; counted US${r['counted_usd']}; billed_usd null, reconciled false "
                 f"({self.st.get('stop_reason')})")
        if cost is None:
            return EXIT_STOP
        return EXIT_OK if self.st.get("stop_reason") in ("done", "pod_exited") else EXIT_REFUSED

    def cost(self, p):
        """Hourly price x GPUs x billed minutes (wall clock from create dispatch to confirmed termination, rounded up
        to the minute) plus storage for that time; None when any input is missing."""
        try:
            a = _when(self.st["create_dispatched_at"], "start")
            b = _when(self.st["terminated_confirmed_at"], "end")
            minutes = max(1, -(-int((b - a).total_seconds()) // 60))
            hourly = _dec(self.spec["price"]["usd_per_hour"], "price")
            rate = _dec(self.spec["price"]["storage_usd_per_gb_month"], "storage")
            gb = self.spec["container_disk_gb"] + self.spec["volume_gb"]
            n = self.spec["gpu_count"]
        except (KeyError, TypeError, Refused):
            return None
        return (hourly * n * minutes / 60 + gb * rate * minutes / (60 * HOURS_PER_MONTH)).quantize(
            CENT, rounding=ROUND_CEILING)


# ---------------------------------------------------------------- status
def status_lines(state_dir, job_id, ledger, policy) -> list:
    st = load_state(state_path(state_dir, job_id))
    lines = [f"job {job_id}: " + ("no state file; never run" if st is None else st.get("status", "?"))]
    if st:
        for k in ("pod_name", "pod_id", "worst_case_usd", "create_dispatched_at", "terminated_confirmed_at",
                  "stop_reason", "balance_read_at", "covers_worst_case", "message"):
            if st.get(k) is not None:
                lines.append(f"  {k}: {st[k]}")
        if st.get("settle"):
            lines.append(f"  settle: {json.dumps(st['settle'], sort_keys=True)}")
    s = ps.status(ledger, policy, readiness_dir=Path(ledger).parent)
    if s.get("ledger_error"):
        lines.append(f"ledger: STOP: {s['ledger_error']}")
    else:
        d = s["providers"].get("runpod", {})
        lines.append(f"ledger runpod: limit {d.get('limit')} hard US${d.get('hard_usd')}; readiness "
                     f"{'open' if d.get('ready') else d.get('gate')}; open {', '.join(d.get('open') or []) or '-'}; "
                     f"unreconciled {', '.join(d.get('unreconciled') or []) or '-'}")
    return lines


# ---------------------------------------------------------------- CLI
DEFAULT_STATE_DIR = ps.REPO / "docs" / "media-studio" / "runpod" / "jobs"


def add_parsers(sub) -> None:
    r = sub.add_parser("runpod-job", help="one Runpod pod runs one command and is terminated (live dispatch is "
                                          "blocked in this build)")
    rs = r.add_subparsers(dest="runpod_command", required=True)

    def common(s, spec=True):
        if spec:
            s.add_argument("--spec", required=True, help="an eav.runpod-job-spec/1 JSON file")
        s.add_argument("--ledger", default=str(ps.DEFAULT_LEDGER))
        s.add_argument("--policy", default=str(ps.DEFAULT_POLICY))
        s.add_argument("--state-dir", default=str(DEFAULT_STATE_DIR))
    common(rs.add_parser("plan", help="the worst case and every refusal; nothing else happens"))
    s = rs.add_parser("status", help="the job's state and the ledger's Runpod line (no network)")
    common(s, spec=False)
    s.add_argument("--job-id", required=True)
    s = rs.add_parser("run", help="dry by default; --live needs the switch, a receipt, an authorisation and a balance")
    common(s)
    s.add_argument("--live", action="store_true")
    s.add_argument("--authorisation", help="an eav.runpod-job-authorisation/1 JSON file")
    s.add_argument("--readiness", help="the Runpod balance-read receipt (default: beside the ledger)")
    s.add_argument("--done-file", help="the job is done when this file exists")
    s.add_argument("--poll-seconds", type=int, default=30)


def cmd(args) -> int:
    c = args.runpod_command
    if c == "status":
        try:
            print("\n".join(status_lines(args.state_dir, args.job_id, args.ledger, ps.load_policy(args.policy))))
        except Refused as e:
            print(f"STOP: {e}")
            return EXIT_REFUSED
        return EXIT_OK
    try:
        spec = load_spec(args.spec)
        if c == "plan":
            print("\n".join(plan_lines(plan(spec))))
            return EXIT_OK
    except Refused as e:
        print("\n".join(f"REFUSED: {r}" for r in e.reasons))
        return EXIT_REFUSED
    done = Path(args.done_file) if args.done_file else None
    readiness = args.readiness or Path(args.ledger).parent / "runpod-readiness.json"
    runner = Runner(spec, ledger=args.ledger, policy=ps.load_policy(args.policy), readiness=readiness,
                    authorisation=args.authorisation, state_dir=args.state_dir,
                    transport=LiveTransport() if args.live and LIVE_ENABLED else Transport(),
                    is_done=lambda job: bool(done and done.exists()), poll_s=args.poll_seconds)
    return runner.execute(live=args.live)
