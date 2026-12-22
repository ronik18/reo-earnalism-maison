#!/usr/bin/env python3
"""Section S only: the allocation driver of the one authorised Thakurda run (f01s008 shot 4, two candidates), built to
the owner's decision of 22 December 2026 (section AK).

It changes nothing in the reviewed allocation client (scripts/colab_cli_job.py, loaded unchanged and refused when its
sha256 is not the pinned one below). The client asks its caller for two capabilities and names no caller; this file is
that caller, and it names the Colab step sequence, one step per call:

  --observe-only                     read only: the reader's identity and ONE guarded listing reading; writes nothing
  --qualify-reserve / --qualify-run  the watchdog's live qualification: a tiny CPU-only job (no GPU, no model, no
                                     generation) with its own reservation; see qualify_run
  --allocate-only --dispatcher WHO   prerequisite first (the watchdog's live proof for this reader ON RECORD, the
                                     reservation covering the enforced lifetime); then the client's bounded sequence
                                     (at most six requests, the client's spacing); on a confirmed allocation: arm the
                                     watchdog (the first command on the runtime), identify the runtime by its endpoint
                                     hash, and write the start mark through the one gate. Run again later, it
                                     requests nothing and may only write the start mark for a runtime whose matched
                                     identity is already on record; it never arms or identifies (that is the
                                     requesting run's alone)
  (then, by hand)                    `eav exchange-stage JOB` and `--signed FILE` (the same gate)
  --execute --dispatcher WHO --out DIR   the gate and the begin record in one step under the title lock, ONE `colab
                                     exec`, read-only monitoring while it runs, then stop the identified endpoint and
                                     verify from the listing that it is gone
  --stop                             stop the endpoint this run's runtime was identified by AT ITS ALLOCATION and
                                     verify. A runtime without that matched first identification is never stopped
                                     here and never identified afterwards: no stop command, state unresolved
  --reconcile                        read only on the provider: one guarded listing, recorded as the evidence of
                                     the termination of an IDENTIFIED runtime (or as the fresh listing a pending
                                     void waits for); never a stop. For a runtime that was never identified no
                                     listing, empty or not, is a termination

What section AK requires, and where it is here.
* Identity. A runtime is identified, never counted: the endpoint in the vendor's local entry for this job's session
  must be one of the runtimes of a listing read through the reviewed reader, and the only one. Only the sha256 of an
  endpoint is ever recorded or printed. Not matched: no generation, nothing stopped, state unresolved.
* Enforced lifetime. The watchdog below is written to the runtime and started as a detached process by the first
  command run there, before any download. It holds an absolute end time (the allocation request plus the enforced
  lifetime) that a second arming cannot move (an exclusive lock), ignores the signals a dying kernel sends, and at
  that time calls the vendor's own public unassign endpoint of the runtime, with bounded retries and a log. A second
  line runs on this side: a detached process started before the first request, which stops the identified endpoint
  shortly after the same end time if no termination is on record.
* Tested termination. The gate refuses generation until a live proof of this watchdog source, on this API route with
  this reader, is on record (colab_jobs.section_s_watchdog_proof). Nothing can be passed in its place.
* Termination is evidence. A stop's exit code proves nothing, and neither does a timeout: the runtime is gone only
  when a readable listing by a reader with a positive control no longer holds its endpoint. Otherwise the state is
  unresolved, the reservation stays open, and close, void, fallback, build, staging and execution refuse.
* Monitoring. A listing that cannot be read is never an empty one. Each place it can fail has its own named state and
  a bounded read-only recovery (at most five readings 30 s apart, never past the end time); monitoring lost during
  generation does not kill the work: the watchdog's end time stands, and the stop and its verification follow.
* Six refusals. The client's sequence is unchanged. A refusal is conclusive only with the reader's positive control
  on record; until then the void is pending and the reservation open. After a void the code waits.
* A named limit. The automatic path (watchdog, second line, stop by endpoint, verified termination, settlement)
  exists only for a runtime whose FIRST identification matched. A runtime that was never identified (an UNKNOWN
  answer, a cut-off request, a driver that stopped before the identification, a listing that never showed this
  job's endpoint) is bounded by its watchdog if that was armed, and otherwise by nothing in this file. This tool
  never stops it, never identifies it afterwards and never records its termination. The rule is stop-and-reconcile:
  stop, keep the reservation, a person reads the account and ends the runtime there, and the only way out of the
  unresolved state is the owner's decision after that check.
* The local entry. Allocation is refused while the vendor's local store already holds an entry of this job's name
  (stale or not), or cannot be read: the entry this run is identified by must be the one its own request writes.
  Nothing is deleted here.

What it never does: it never asks for a GPU a second time (a recorded start is never restarted; an unknown answer ends
the sequence); it never executes twice; it never stops a runtime it has not identified as this run's; it never starts
a sign-in or writes the vendor's settings, history or sign-in state; it never writes or prints a balance figure, a
path of this computer, an account id, an address, an endpoint or the text of a provider answer.

What has been shown live, and what has not. NOTHING in this file was run against the provider. Only a live run can
show: that the runtime's address variable is set in a session made by `colab new`; that the unassign call is accepted
there and the runtime then leaves the listing; that units stop; that the vendor's local entry holds the endpoint the
listing shows; the real answers of `colab new`, `colab exec` and `colab stop`; the rate and availability of the 80 GB
card; and the generation itself. The qualification job exists to show the first four before any GPU is asked for.
"""
import argparse
import base64
import contextlib
import hashlib
import importlib.util
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

CLIENT = HERE / "colab_cli_job.py"
# The reviewed allocation client, byte for byte. A different file is not this driver's client: it is refused, not loaded.
CLIENT_SHA256 = "ba1938f90c8a4a2f3b0764115ab1cfdf82ae131b0de417fe4f1acd4137333cb5"

# `colab new` answers by itself: at once on a refusal of entitlement, after the provider's own wait on no capacity.
# The limit below is only there so that a hung process ends; a request cut off by it is UNKNOWN, never "no GPU".
NEW_TIMEOUT_S = 900
QUAL_NEW_TIMEOUT_S = 180
STOP_TIMEOUT_S = 120
ARM_TIMEOUT_S = 120
LISTING_SETTLE_S = 30         # before the first reading after an answer
RECOVERY_READINGS = 5         # bounded read-only recovery: at most this many readings ...
RECOVERY_GAP_S = 30           # ... this far apart, and never past the watchdog's end time
MONITOR_GAP_S = 120           # between monitoring readings while the job runs
EXEC_AFTER_END_S = 120        # `colab exec` is given up on this long after the watchdog's end time
SECOND_LINE_GRACE_S = 60      # the second line acts this long after the watchdog's end time
SECOND_LINE_POLL_S = 15
SECOND_LINE_START_WAIT_S = 300   # the second line ends by itself when no allocation start appears in this time
QUAL_SETTLE_S = 30            # after the qualification watchdog's end time, before the first reading
QUAL_BEFORE_END_S = 40        # SRE-19: the qualification reads the listing this long before the end time ...
QUAL_BEFORE_READINGS = 3      # ... at most this many times ...
QUAL_BEFORE_GAP_S = 10        # ... this far apart: the runtime must STILL be listed then
WATCHDOG_DIR = "/content/.eav-watchdog"
WATCHDOG_RETRIES = 5
WATCHDOG_GAP_S = 20
NEW_ARGV = ("colab", "new", "-s", None, "--gpu", "A100", "--high-mem")   # None: the job id
ENV_OVERRIDES = {"COLAB_CLI_ASSIGN_RETRIES": "0"}
READY_LINE = "[colab] Session READY."
BACKEND_LINE = re.compile(r"^\[colab\] Backend returned HTTP (\d{3}) while allocating ")
RECEIPT_MARK = "EAV-WATCHDOG-RECEIPT "
RECEIPT_SCHEMA = "eav.colab-watchdog-receipt/2"

# ---------------------------------------------------------------------------------------------- the watchdog
# This text is written to the runtime byte for byte; its sha256 is what a live proof is bound to. It uses the standard
# library only. The one provider call in it is the vendor's own public one (google.colab.runtime.unassign does the
# same): POST http://$TBE_RUNTIME_ADDR/unassign, success HTTP 200. The address is read from the runtime's environment
# and is never logged.
WATCHDOG_SOURCE = r'''#!/usr/bin/env python3
"""eav runtime watchdog: ends THIS runtime at an absolute time, whatever the job's own process does.
argv: END_EPOCH LOCK LOG RETRIES GAP_S ARM_SHA256. Exit 0 ended, 2 no runtime address, 3 already armed, 4 retries
exhausted. The lock holds what RUNS: the end time, the process id, the sha256 of this file and of the arm cell."""
import hashlib
import json
import os
import signal
import sys
import time
import urllib.error
import urllib.request


def note(path, **fact):
    fact["t"] = round(time.time(), 1)
    try:
        with open(path, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(fact, sort_keys=True) + "\n")
    except OSError:
        pass


def main(argv):
    end_epoch, lock, log, retries, gap = float(argv[1]), argv[2], argv[3], int(argv[4]), float(argv[5])
    address = os.environ.get("TBE_RUNTIME_ADDR", "").strip()
    if not address:
        note(log, event="refused", reason="NO_RUNTIME_ADDRESS")
        return 2
    try:   # exclusive: a second arming cannot replace this one or move its end time
        fd = os.open(lock, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        note(log, event="refused", reason="ALREADY_ARMED")
        return 3
    try:
        with open(os.path.abspath(__file__), "rb") as handle:
            own = hashlib.sha256(handle.read()).hexdigest()
    except OSError:
        own = None
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        json.dump({"end_epoch": end_epoch, "pid": os.getpid(), "watchdog_sha256": own,
                   "arm_sha256": argv[6] if len(argv) > 6 else None}, handle)
    for name in ("SIGTERM", "SIGHUP", "SIGINT"):
        signal.signal(getattr(signal, name), signal.SIG_IGN)
    by_monotonic = time.monotonic() + max(0.0, end_epoch - time.time())   # a wall clock set back cannot delay it
    note(log, event="armed", end_epoch=end_epoch, pid=os.getpid())
    while time.time() < end_epoch and time.monotonic() < by_monotonic:
        time.sleep(max(0.05, min(1.0, end_epoch - time.time(), by_monotonic - time.monotonic())))
    note(log, event="fire")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    for attempt in range(1, retries + 1):
        try:
            request = urllib.request.Request("http://" + address + "/unassign", data=b"", method="POST")
            with opener.open(request, timeout=30) as reply:
                status = reply.status
        except urllib.error.HTTPError as error:
            status = error.code
        except Exception as error:
            status = type(error).__name__
        note(log, event="post", attempt=attempt, status=status)
        if status == 200:
            note(log, event="done", attempt=attempt)
            return 0
        if attempt < retries:
            time.sleep(gap)
    note(log, event="exhausted", attempts=retries)
    return 4


if __name__ == "__main__":
    sys.exit(main(sys.argv))
'''
WATCHDOG_SHA256 = hashlib.sha256(WATCHDOG_SOURCE.encode("utf-8")).hexdigest()

# The first command on the runtime. It writes the watchdog, starts it detached (its own session, so a kernel that is
# killed with its process group does not take it along), reads the card's memory, and prints ONE receipt line. It
# prints no address. A watchdog that is already armed is left exactly as it is and reported as such: the receipt then
# carries the hashes kept in the lock, which are those of the process that RUNS, not of this text (SRE-21).
# The cell's own hash (arm_sha256: this template with everything but the end time filled in, so the watchdog's source,
# the folder, the retries and the gap are all in it) is what a live proof is bound to beside the watchdog's.
ARM_CELL = r'''import base64, hashlib, json, os, subprocess, sys, time
_src = base64.b64decode("@B64@")
_arm = "@ARM@"
_dir = @DIR@
os.makedirs(_dir, exist_ok=True)
_wd, _lock, _log = (os.path.join(_dir, n) for n in ("watchdog.py", "armed.lock", "watchdog.log"))
_fact = {"schema": "@SCHEMA@", "watchdog_sha256": hashlib.sha256(_src).hexdigest(), "arm_sha256": _arm,
         "address_present": bool(os.environ.get("TBE_RUNTIME_ADDR", "").strip()),
         "already_armed": os.path.exists(_lock), "end_epoch": None, "pid": None, "alive": False}
if not _fact["already_armed"] and _fact["address_present"]:
    with open(_wd, "wb") as _f:
        _f.write(_src)
    subprocess.Popen([sys.executable, _wd, "@END@", _lock, _log, "@RETRIES@", "@GAP@", _arm], start_new_session=True,
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True)
for _ in range(50):
    try:
        with open(_lock, encoding="utf-8") as _f:
            _held = json.load(_f)
        os.kill(int(_held["pid"]), 0)
        _fact.update(end_epoch=float(_held["end_epoch"]), pid=int(_held["pid"]), alive=True,
                     watchdog_sha256=_held["watchdog_sha256"], arm_sha256=_held["arm_sha256"])
        break
    except Exception:
        time.sleep(0.1)
try:
    _mem = subprocess.run(["nvidia-smi", "--query-gpu=memory.total", "--format=csv,noheader,nounits"],
                          capture_output=True, text=True, timeout=30).stdout.split()
    _fact["gpu_memory_mib"] = int(_mem[0]) if _mem else None
except Exception:
    _fact["gpu_memory_mib"] = None
_fact["runtime_now"] = time.time()
print("@MARK@" + json.dumps(_fact, sort_keys=True))
'''


def _arm_template(directory, retries, gap_s) -> str:
    """The arm cell with everything filled in but the end time and its own hash."""
    cell = ARM_CELL
    for mark, value in (("@B64@", base64.b64encode(WATCHDOG_SOURCE.encode("utf-8")).decode("ascii")),
                        ("@DIR@", json.dumps(str(directory))), ("@SCHEMA@", RECEIPT_SCHEMA),
                        ("@RETRIES@", str(int(retries))), ("@GAP@", repr(float(gap_s))), ("@MARK@", RECEIPT_MARK)):
        cell = cell.replace(mark, value)
    return cell


def arm_sha256(directory: str = WATCHDOG_DIR, retries: int = WATCHDOG_RETRIES,
               gap_s: float = WATCHDOG_GAP_S) -> str:
    """SRE-21: the sha256 of the arm cell as this file would send it (read from the text each time, never a stored
    figure): how the watchdog is started, with what retries and gap. A proof is bound to it; a changed cell has
    another hash and therefore no proof."""
    return hashlib.sha256(_arm_template(directory, retries, gap_s).encode("utf-8")).hexdigest()


def arm_cell(end_epoch: float, directory: str = WATCHDOG_DIR, retries: int = WATCHDOG_RETRIES,
             gap_s: float = WATCHDOG_GAP_S) -> str:
    """The text of the first command for a runtime whose watchdog must end it at `end_epoch`."""
    template = _arm_template(directory, retries, gap_s)
    digest = hashlib.sha256(template.encode("utf-8")).hexdigest()
    return template.replace("@ARM@", digest).replace("@END@", repr(float(end_epoch)))


def parse_receipt(stdout):
    """The receipt the arm cell printed, or None. Exactly one receipt line with exactly the known keys and plain
    types; anything else is no receipt (and no receipt means no generation)."""
    lines = [line.strip() for line in (stdout or "").splitlines() if line.strip().startswith(RECEIPT_MARK)]
    if len(lines) != 1:
        return None
    try:
        fact = json.loads(lines[0][len(RECEIPT_MARK):])
    except ValueError:
        return None
    keys = {"schema", "watchdog_sha256", "arm_sha256", "address_present", "already_armed", "end_epoch", "pid",
            "alive", "gpu_memory_mib", "runtime_now"}
    if (not isinstance(fact, dict) or set(fact) != keys or fact["schema"] != RECEIPT_SCHEMA
            or not isinstance(fact["watchdog_sha256"], str) or not isinstance(fact["arm_sha256"], str)
            or type(fact["address_present"]) is not bool
            or type(fact["already_armed"]) is not bool or type(fact["alive"]) is not bool
            or type(fact["runtime_now"]) not in (int, float)
            or (fact["end_epoch"] is not None and type(fact["end_epoch"]) not in (int, float))
            or (fact["pid"] is not None and type(fact["pid"]) is not int)
            or (fact["gpu_memory_mib"] is not None and type(fact["gpu_memory_mib"]) is not int)):
        return None
    return fact


class Refused(Exception):
    """A refusal: the message says why; nothing further was requested or written."""


class UnknownAnswer(Exception):
    """An answer of `colab new` that is neither the known success nor the known no-capacity refusal. The client records
    the attempt as UNKNOWN and ends the sequence. The message never carries the answer's text."""


def _no_paths(text, *folders) -> str:
    """A message with the given folders' absolute forms replaced by a label: this driver prints no path of the computer
    it runs on (its output is usually kept in a log)."""
    text = str(text)
    for folder in folders:
        for form in {str(Path(folder)), str(Path(folder).resolve()), str(Path(folder).absolute())}:
            if form and form not in (".", "/"):
                text = text.replace(form, "<folder>")
    return text


def sha256_file(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def driver_sha256() -> str:
    return sha256_file(Path(__file__))


def load_client(path: Path = CLIENT, expected: str = CLIENT_SHA256):
    """The reviewed client module, loaded from its file only when its bytes are the pinned ones."""
    try:
        found = sha256_file(path)
    except OSError:
        raise Refused(f"the allocation client {Path(path).name} cannot be read") from None
    if found != expected:
        raise Refused(f"the allocation client {Path(path).name} is not the reviewed file (sha256 {found[:12]}…, "
                      f"reviewed {expected[:12]}…); nothing was loaded or requested")
    spec = importlib.util.spec_from_file_location("eav_colab_cli_job_reviewed", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# ------------------------------------------------------------------------------------------ the vendor's client
def signed_in_client(*, public_api: bool = False):
    """The ONE place that touches the vendor package: a client object over the sign-in that already exists, with
    settings_store=None, so the SDK has nowhere to write its settings on an authorisation error.

    Read only on this computer: one read of the operating system's keyring entry the vendor's own sign-in wrote. It
    never calls the vendor's sign-in entry point (which may open a sign-in page, save a token and delete an older
    token file), never builds the vendor's state, settings or history objects, and never saves a refreshed token (a
    refresh, when the stored access token has expired, stays in this process's memory).

    Written against google-colab-cli 0.8.1 as published (Client(env, session, logger=None, use_public_api=False,
    settings_store=None)); whether it works on the operator's computer is shown only by --observe-only there."""
    try:
        import keyring
        from colab_cli import auth as vendor_auth
        from colab_cli.client import Client, Prod
        from google.auth.transport.requests import AuthorizedSession
        from google.oauth2.credentials import Credentials
    except Exception:
        raise Refused("the Colab SDK cannot be imported in this Python; run this driver with the interpreter that "
                      "has google-colab-cli installed (nothing was read or requested)") from None
    try:
        stored = keyring.get_password(vendor_auth.KEYRING_SERVICE_NAME, vendor_auth.KEYRING_USERNAME)
    except Exception:
        raise Refused("the stored sign-in cannot be read from the keyring (nothing was requested)") from None
    if not stored:
        raise Refused("no stored sign-in was found; sign in with the colab CLI itself first (for example `colab "
                      "usage`). This driver never starts a sign-in")
    try:
        credentials = Credentials.from_authorized_user_info(json.loads(stored))
    except Exception:
        raise Refused("the stored sign-in is not readable as credentials (nothing was requested)") from None
    if not credentials.valid and not credentials.refresh_token:
        raise Refused("the stored sign-in has expired and cannot be refreshed; sign in with the colab CLI first")
    client = Client(Prod(), AuthorizedSession(credentials), use_public_api=bool(public_api), settings_store=None)
    if getattr(client, "settings_store", object()) is not None:
        raise Refused("the SDK client did not keep settings_store=None; nothing was requested")
    return client


# ------------------------------------------------------------------------------------------ the allocation runner
def classify_new(returncode, stdout, stderr) -> dict:
    """The answer of one `colab new` as the client's runner contract, or UnknownAnswer.

    True only for exit 0 with the vendor's "Session READY." line and no backend error line: the digest binds the exit
    code and the sha256 of the standard output (which holds no address or account id). False only for the one known
    no-capacity answer: exit 1 with exactly one backend line, HTTP 503. Everything else is unknown: 502 and 504, a
    request the vendor reports as timed out, the precondition refusal (412), a refused accelerator, a traceback, any
    other exit code, a READY line beside an error line. Unknown is never read as "no GPU"."""
    out, err = (stdout or ""), (stderr or "")
    lines = [line.strip() for line in (out + "\n" + err).splitlines()]
    ready = READY_LINE in lines
    backend = [m.group(1) for m in (BACKEND_LINE.match(line) for line in lines) if m]
    if returncode == 0 and ready and not backend:
        receipt = {"schema": "eav.section-s-colab-new/1", "exit": 0, "ready": True,
                   "stdout_sha256": hashlib.sha256(out.encode("utf-8")).hexdigest()}
        digest = hashlib.sha256(json.dumps(receipt, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        return {"returned_assignment": True, "evidence_sha256": digest}
    if returncode == 1 and backend == ["503"] and not ready:
        return {"returned_assignment": False, "evidence_sha256": None}
    raise UnknownAnswer(f"`colab new` ended with exit {returncode!r} and an answer this runner does not know")


def make_allocation_runner(job_id: str, run=None, timeout_s: int = NEW_TIMEOUT_S, on_ready=None):
    """The runner the client calls once per request. One process per call, never a retry: a second `colab new` is only
    ever the client's own next numbered attempt. It refuses any command line but the client's, and any environment
    override but the client's. `on_ready` is called at once when an answer is the known READY, before anything else
    of this run: the driver reads the local entry's endpoint hash there (SRE-29)."""
    run = run or subprocess.run
    expected = [job_id if part is None else part for part in NEW_ARGV]

    def runner(argv, *, env_overrides):
        if list(argv) != expected or dict(env_overrides) != ENV_OVERRIDES:
            raise UnknownAnswer("the client asked for a command this runner does not run")
        done = run(expected, env={**os.environ, **ENV_OVERRIDES}, capture_output=True, text=True, timeout=timeout_s,
                   stdin=subprocess.DEVNULL)   # a TimeoutExpired passes through: the client records UNKNOWN
        answer = classify_new(done.returncode, done.stdout, done.stderr)
        if answer["returned_assignment"] and on_ready is not None:
            on_ready()
        return answer
    return runner


# ------------------------------------------------------------------------------------------ reader and readings
class Ctx:
    """What one call works with. Everything that touches the provider or the clock can be replaced in a test."""

    def __init__(self, root, job_id, mod, client_factory, run, clock, sleep, which, store, spawn, public_api=False):
        self.root, self.job_id, self.mod = root, job_id, mod
        self._factory, self._client = client_factory, None
        self.run = run or subprocess.run
        self.clock = clock or (lambda: datetime.now(timezone.utc))
        self.sleep = sleep or time.sleep
        self.which = which or shutil.which
        self.store, self.spawn, self.public_api = store, spawn, public_api
        self.run_token = None   # set only by the run that makes the allocation request; kept in memory, never written
        # SRE-29: the endpoint hash of the local entry AS IT READ WHEN `colab new` RETURNED READY, in memory. It is the
        # only value this run identifies its runtime by; the entry as it reads later only has to equal it.
        self.ready_read, self.ready_sha256 = False, None

    def client(self):
        if self._client is None:
            self._client = self._factory()
        return self._client

    def record(self):
        from eav.record import Record
        return Record.load(self.root)

    def now(self):
        return self.clock()


def reader_identity(mod, client) -> dict:
    """Who reads the listing: the reviewed client's file hash, the SDK's version and file hash (read twice, equal),
    and the API route of this client object. Two readings are by the same reader only when all four are equal."""
    first, second = mod.sdk_identity_of(client), mod.sdk_identity_of(client)
    if first is None or first != second:
        raise Refused("the SDK identity does not resolve to one installed distribution, or differs between two reads; "
                      "nothing was read or requested")
    return {"client_sha256": sha256_file(CLIENT), "sdk_version": first["version"], "sdk_sha256": first["sha256"],
            "route": "public" if getattr(client, "use_public_api", False) else "tunnel"}


def guarded_read(mod, client, purpose, reader) -> dict:
    """ONE listing request through the reviewed reader, kept with the sha256 of each listed runtime's endpoint from
    that same reply. The reviewed reader decides readable or not, and the count; this only adds the hashes. Whatever
    does not fit (no reply, a count that is not one unique endpoint per runtime) leaves a fact the library reads as
    unreadable: never as empty. No endpoint leaves this function, only its hash."""
    from eav import colab_jobs as jobs
    captured, reading = [], None
    try:
        original = client.list_assignments
        own = "list_assignments" in getattr(client, "__dict__", {})

        def keeping(*args, **kwargs):
            listed = original(*args, **kwargs)
            captured.append(listed)
            return listed
        client.list_assignments = keeping
        try:
            reading = mod.observe_existing_client(client, purpose=purpose)
        finally:
            with contextlib.suppress(Exception):
                if own:
                    client.list_assignments = original
                else:
                    del client.list_assignments
    except Exception:
        reading = None
    if not isinstance(reading, dict):
        reading = {"schema": jobs.SECTION_S_LISTING_SCHEMA, "observed_at": datetime.now(timezone.utc).isoformat(),
                   "readable": False, "assignment_count": None}
    hashes = []
    if reading.get("readable") is True and len(captured) == 1 and isinstance(captured[0], list):
        for listed in captured[0]:
            endpoint = getattr(listed, "endpoint", None)
            if isinstance(endpoint, str) and endpoint.strip():
                hashes.append(hashlib.sha256(endpoint.encode("utf-8")).hexdigest())
    try:
        digest = jobs.section_s_reading_hash(reading)
    except Exception:
        digest = None
    return {"schema": jobs.SECTION_S_GUARDED_SCHEMA, "reading": reading, "reading_sha256": digest,
            "endpoint_sha256s": sorted(hashes), "reader": dict(reader)}


def listed(fact):
    """The set of endpoint hashes of a guarded fact, or None when it is not a readable listing."""
    from eav import colab_jobs as jobs
    try:
        return jobs._section_s_guarded(fact)[1]
    except (ValueError, KeyError, TypeError):
        return None


def local_endpoint(job_id, store=None):
    """(endpoint, its sha256) from the vendor's local entry NAMED job_id, or (None, None). Read only. The endpoint
    itself is used for one thing: the argument of the stop command. It is never printed or recorded."""
    path = Path(store) if store else Path(os.path.expanduser("~/.config/colab-cli/sessions.json"))
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        entry = data.get(job_id) if isinstance(data, dict) else None
        endpoint = entry.get("endpoint") if isinstance(entry, dict) and entry.get("name") == job_id else None
    except (OSError, ValueError):
        endpoint = None
    if not isinstance(endpoint, str) or not endpoint.strip():
        return None, None
    return endpoint, hashlib.sha256(endpoint.encode("utf-8")).hexdigest()


def local_entry_state(job_id, store=None) -> str:
    """Whether the vendor's local store holds an entry of this job's name: "none", "present" (under the job's key or
    with the job's name, with or without an endpoint), or "unreadable" (the store exists and is not the mapping this
    driver reads). Read only: nothing is deleted or rewritten."""
    path = Path(store) if store else Path(os.path.expanduser("~/.config/colab-cli/sessions.json"))
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return "none"
    except (OSError, ValueError):
        return "unreadable"
    if not isinstance(data, dict):
        return "unreadable"
    named = any(isinstance(entry, dict) and entry.get("name") == job_id for entry in data.values())
    return "present" if job_id in data or named else "none"


def bounded_readings(ctx, purpose, reader, accept, *, not_after=None, first_wait=LISTING_SETTLE_S):
    """Bounded read-only recovery: at most RECOVERY_READINGS guarded readings, RECOVERY_GAP_S apart, never past
    `not_after` (an epoch). Returns (fact, True) for the first reading `accept` takes, else (the last reading or
    None, False)."""
    last = None
    for number in range(RECOVERY_READINGS):
        ctx.sleep(first_wait if number == 0 else RECOVERY_GAP_S)
        if not_after is not None and ctx.now().timestamp() >= not_after:
            break
        last = guarded_read(ctx.mod, ctx.client(), purpose, reader)
        if accept(last):
            return last, True
    return last, False


def _colab_run(record, job_id):
    from eav import colab_jobs as jobs
    try:
        register, run = jobs._section_s_registered_job(record, job_id)
    except ValueError as error:
        raise Refused(f"the section S register cannot be read ({error})") from None
    if register is None or run is None or run["route"] != "colab" or len(register["runs"]) != 1:
        raise Refused(f"{job_id} is not the single registered section S Colab run")
    return run


def _ledger(record):
    from eav.budget import Ledger
    pinned = record.data.get("ledger")
    if not isinstance(pinned, str) or not pinned:
        raise Refused("the title has no pinned ledger")
    return Ledger((record.root / pinned).resolve())


def arm_runtime(ctx, session, end_epoch, directory=WATCHDOG_DIR):
    """The first command on the runtime: write and start the watchdog, read the card. Returns the receipt or None."""
    with tempfile.TemporaryDirectory(prefix="eav-arm-") as folder:
        path = Path(folder) / "arm.py"
        path.write_text(arm_cell(end_epoch, directory), encoding="utf-8")   # holds no link and no secret
        try:
            done = ctx.run(["colab", "exec", "-s", session, "-f", str(path), "--timeout", str(ARM_TIMEOUT_S)],
                           capture_output=True, text=True, timeout=ARM_TIMEOUT_S + 60, stdin=subprocess.DEVNULL)
        except (subprocess.TimeoutExpired, OSError):
            return None
    return parse_receipt(done.stdout) if done.returncode == 0 else None


# ------------------------------------------------------------------------------------------ the steps
def observe_only(ctx) -> dict:
    """The read-only qualification reading: the reader's identity and one guarded listing reading. Writes nothing."""
    client = ctx.client()
    reader = reader_identity(ctx.mod, client)
    fact = guarded_read(ctx.mod, client, "qualification", reader)
    hashes = listed(fact)
    return {"schema": "eav.section-s-listing-qualification/2", "reader": reader, "driver_sha256": driver_sha256(),
            "watchdog_sha256": WATCHDOG_SHA256, "reading": fact["reading"], "reading_sha256": fact["reading_sha256"],
            "verdict": "UNREADABLE" if hashes is None else "READABLE_EMPTY" if not hashes else "READABLE_NONEMPTY",
            "runtimes_identified": None if hashes is None else len(hashes), "wrote": "nothing"}


def _record_termination(ctx, fact, via) -> int:
    from eav import colab_jobs as jobs
    try:
        jobs.record_section_s_termination(ctx.record(), ctx.job_id, guarded=fact, via=via)
    except (ValueError, KeyError, TypeError) as error:
        print(f"STATE TERMINATION_NOT_ESTABLISHED: {error}. The runtime state stays unresolved and the reservation "
              "open; nothing is closed, voided or replaced.")
        return 2
    print(f"Termination recorded ({via}): a readable listing by a reader with a positive control no longer holds "
          "this run's runtime.")
    return 0


def never_identified(ctx, said) -> int:
    """A runtime with no matched first identification: this tool stops itself. No stop command, no later
    identification, no termination; the state is recorded as unresolved, the reservation stays open, and the line
    says what a person must check in the account. Always 2."""
    from eav import colab_jobs as jobs
    with contextlib.suppress(ValueError, OSError):
        record = ctx.record()   # the cause is written once; the state reader may already derive it without a record
        if not any(e.get("cause") == "RUNTIME_NEVER_IDENTIFIED"
                   for e in jobs._section_s_events_of(record, ctx.job_id, jobs.SECTION_S_UNRESOLVED)):
            jobs.record_section_s_unresolved(record, ctx.job_id, "RUNTIME_NEVER_IDENTIFIED")
    print(f"STATE RUNTIME_NEVER_IDENTIFIED: {said} " + jobs.SECTION_S_NEVER_IDENTIFIED + ". To check in the account: "
          f"whether a session named {ctx.job_id} is listed there, and the units it used.")
    return 2


def stop_and_verify(ctx, reason) -> int:
    """Stop the endpoint this run's runtime was identified by AT ITS ALLOCATION (the matched first identity on
    record) and verify from the listing that it is gone. The record decides what is stopped, never the local entry as
    it reads now: the entry only supplies the endpoint's text, and only when its sha256 is the recorded one;
    otherwise nothing is stopped and the state is unresolved. A runtime with no matched first identification is
    never stopped and never identified here (never_identified). The stop's exit code is recorded and proves nothing;
    only the listing does."""
    from eav import colab_jobs as jobs
    record, job_id = ctx.record(), ctx.job_id
    state = jobs.section_s_colab_runtime(record, job_id)
    if state["terminated"] is not None:
        print("The termination of this run's runtime is already on record; no stop command was run.")
        return 0
    identity = state["identity"]
    if identity is None:
        return never_identified(ctx, "no stop command was run.")
    endpoint, digest = local_endpoint(job_id, ctx.store)
    if digest != identity["endpoint_sha256"]:
        with contextlib.suppress(ValueError, OSError):
            jobs.record_section_s_unresolved(record, job_id, "STOP_TARGET_MISMATCH")
        print("STATE STOP_TARGET_MISMATCH: no stop command was run. The local session entry of this job is missing or "
              "names another endpoint than the one recorded at the identification, and no other endpoint is ever "
              "stopped. The state is unresolved and the reservation stays open; a person ends the runtime in the "
              "account (a session named " + job_id + ") and reports to the owner.")
        return 2
    reader = reader_identity(ctx.mod, ctx.client())
    hashes = listed(guarded_before := guarded_read(ctx.mod, ctx.client(), "prestop", reader))
    if hashes is not None and digest not in hashes:   # already gone: the watchdog, or the provider
        return _record_termination(ctx, guarded_before, "watchdog" if state["armed"] else "reconcile")
    try:
        done = ctx.run(["colab", "stop", "-s", endpoint], capture_output=True, text=True, timeout=STOP_TIMEOUT_S,
                       stdin=subprocess.DEVNULL)
        code, timed_out = done.returncode, False
    except subprocess.TimeoutExpired:
        code, timed_out = None, True
    except OSError:
        code, timed_out = None, False
    jobs.record_section_s_stop(ctx.record(), job_id, endpoint_sha256=digest, reason=reason, exit_code=code,
                               timed_out=timed_out)
    fact, gone = bounded_readings(ctx, "poststop", reader,
                                  lambda f: listed(f) is not None and digest not in listed(f))
    if gone:
        return _record_termination(ctx, fact, "stop")
    print(f"STATE STOP_UNCONFIRMED: the stop command ended with exit {code!r} (timed out {timed_out}) and "
          + ("the listing could not be read" if fact is None or listed(fact) is None
             else "the runtime is still listed")
          + f" after {RECOVERY_READINGS} bounded readings. An exit code is not evidence. The runtime state is "
          "UNRESOLVED and the reservation stays open; run --reconcile, and take it to the owner if it persists.")
    return 2


def entry_is_the_ready_one(ctx) -> bool:
    """Whether the local entry of this job reads now as it read when `colab new` returned READY (the same endpoint
    hash, or none both times). False also when this run took no reading at READY."""
    return ctx.ready_read and local_endpoint(ctx.job_id, ctx.store)[1] == ctx.ready_sha256


def identify(ctx, reader, not_after=None):
    """Identify this run's runtime: the endpoint hash READ AT READY among the listed runtimes (bounded readings).
    ONE identity record is written, whatever was found, unless the local entry no longer reads as it did at READY:
    then nothing is recorded and None is returned (SRE-29: an entry replaced in between never names the runtime)."""
    from eav import colab_jobs as jobs
    digest = ctx.ready_sha256
    fact, _ = bounded_readings(ctx, "identity", reader,
                               lambda f: digest is not None and digest in (listed(f) or ()), not_after=not_after)
    if not entry_is_the_ready_one(ctx):
        return None
    if fact is None:   # no reading could be made in time
        fact = guarded_read(ctx.mod, ctx.client(), "identity", reader) if not_after is None else {
            "schema": jobs.SECTION_S_GUARDED_SCHEMA, "reading": None, "reading_sha256": None,
            "endpoint_sha256s": [], "reader": dict(reader)}
    return jobs.record_section_s_identity(ctx.record(), ctx.job_id, endpoint_sha256=digest, guarded=fact,
                                          driver_sha256=driver_sha256(), run_token=ctx.run_token)


def after_allocation(ctx, dispatcher, resume=False) -> int:
    """After the client's confirmed GPU_ALLOCATED, in the run that made the request: arm, identify, mark. Whatever
    fails means no generation.

    resume=True is a LATER run of --allocate-only (the first one stopped in between). It requests nothing, and it
    may finish only what a matched first identity already on record allows: the start mark. Without that identity
    it runs no arm cell and writes no identity (the local entry it would read may no longer be the one the request
    wrote, and the library refuses an identity from any run but the requesting one): the state is recorded as
    RUNTIME_NEVER_IDENTIFIED and it exits 2 (fourth check, SRE-28)."""
    from eav import colab_jobs as jobs
    job_id = ctx.job_id
    record = ctx.record()
    registered = _colab_run(record, job_id)
    try:
        allocation = jobs._section_s_colab_allocation(record, registered)
        life = jobs._section_s_colab_lifetime_of(record, registered)
    except (ValueError, OSError, KeyError, TypeError) as error:
        raise Refused(f"no confirmed allocation of {job_id} can be finished ({error}); no request was made") from None
    state = jobs.section_s_colab_runtime(record, job_id)
    later = ("this later run armed nothing, identified nothing, marked nothing and stopped nothing: only the run "
             "that made the request could identify its runtime.")
    if resume and not state["identities"] and state["terminated"] is None:   # before the refusal below: the reader
        return never_identified(ctx, later)                                  # already derives this cause by itself
    if state["stops"] or state["terminated"] is not None or state["unresolved"]:
        raise Refused("this run's runtime was stopped, is recorded as gone, or is unresolved ("
                      + (", ".join(state["unresolved"]) or "stopped") + "); nothing is armed, marked or executed")
    if resume and state["identity"] is None:
        return never_identified(ctx, later)
    changed = ("the local session entry of this job no longer reads as it did when the allocation request returned "
               "READY (it is missing or names another endpoint), so it names nothing of this run: ")
    if not resume and not state["identities"] and not entry_is_the_ready_one(ctx):
        return never_identified(ctx, changed + "nothing was armed, identified, marked or stopped.")
    end_epoch = jobs._section_s_utc(allocation["started_at"]).timestamp() + life["watchdog_after_request_s"]
    end_at = datetime.fromtimestamp(end_epoch, timezone.utc)
    reader = reader_identity(ctx.mod, ctx.client())
    if state["armed"] is None and not resume:   # the FIRST command on the runtime, before identity or any download
        receipt = arm_runtime(ctx, job_id, end_epoch)
        armed = jobs.record_section_s_armed(ctx.record(), job_id, receipt=receipt, end_at=end_at,
                                            driver_now=ctx.now(), driver_sha256=driver_sha256())
        print("Watchdog: " + ("armed on the runtime" if armed["alive"] and armed["address_present"] else
                              "NOT armed (no receipt of a live process with the runtime's address)")
              + f"; end time {end_at.isoformat()}; card memory {armed['gpu_memory_mib']!r} MiB.")
    if not state["identities"] and not resume:
        identity = identify(ctx, reader, not_after=end_epoch)
        if identity is None:
            return never_identified(ctx, changed + "no identity was recorded, nothing was marked and nothing was "
                                         "stopped. The watchdog, if armed, ends the runtime it was armed on.")
    else:
        identity = state["identity"] or {"matched": False}
    if not identity.get("matched"):
        print("STATE IDENTITY_UNCONFIRMED: " + ("the listing could not be read" if not identity.get("readable", True)
                                                else "the listing does not hold this job's endpoint")
              + ". No generation, and NOTHING was stopped: an unidentified session is never terminated. The runtime "
              "state is UNRESOLVED and the reservation stays open. The watchdog, if armed, ends the runtime at its "
              "time. " + jobs.SECTION_S_NEVER_IDENTIFIED + ".")
        return 2
    try:   # a refusal of the gate means no generation; a record that could not be WRITTEN is the caller's to resume
        jobs.mark_section_s_colab_started(ctx.record(), job_id, dispatcher, now=ctx.now())
    except ValueError as error:
        print(f"NO GENERATION: {_no_paths(error, ctx.root)}. The identified endpoint is stopped now and its "
              "termination verified.", file=sys.stderr)
        stop_and_verify(ctx, "no generation: the gate refused")
        return 2
    print(f"GPU_ALLOCATED at attempt {allocation['attempt']}; watchdog armed, runtime identified (it is the only one "
          "listed), start mark written. Units accrue from the request. Next, without delay: stage (`eav "
          "exchange-stage`, then `--signed`), then this driver with --execute, which stops the endpoint and verifies.")
    return 0


def allocate(ctx, dispatcher) -> int:
    from eav import colab_jobs as jobs
    job_id = ctx.job_id
    record = ctx.record()
    registered = _colab_run(record, job_id)
    events = jobs._section_s_events_of
    if events(record, job_id, "section_s_colab_start") or events(record, job_id, "section_s_allocation_attempt"):
        # A recorded start is never restarted, and no request is made here. The one thing this later run may still
        # do is write the start mark, and only for a runtime whose matched first identity is already on record.
        if registered["state"] != "built":
            raise Refused(f"the allocation of {job_id} already started and the run is {registered['state']}; no "
                          "request was made")
        return after_allocation(ctx, dispatcher, resume=True)
    if ctx.which("colab") is None:
        raise Refused("the `colab` command is not on the PATH; no request was made")
    client = ctx.client()
    reader = reader_identity(ctx.mod, client)
    try:   # the prerequisite, read from the record: the watchdog's live proof and the covering reservation
        jobs.section_s_colab_preflight(record, job_id, reader, WATCHDOG_SHA256, arm_sha256())
    except (ValueError, OSError, KeyError, TypeError) as error:
        raise Refused(f"{_no_paths(error, ctx.root)}. No request was made") from None
    entry = local_entry_state(job_id, ctx.store)
    if entry != "none":   # third re-check, SRE-28: the entry this run is identified by must be its own request's
        print("STATE NOT_STARTED_LOCAL_ENTRY_" + ("EXISTS" if entry == "present" else "UNREADABLE") + ": "
              + (f"the vendor's local session store already holds an entry named {job_id}, from before this request "
                 "(stale or not)" if entry == "present" else
                 "the vendor's local session store exists and cannot be read as the mapping of session entries")
              + ". No request was made, nothing was recorded, and nothing was deleted or stopped: the entry this "
              "run's runtime is identified by must be the one its own request writes. A person looks at that store "
              "and at the account's sessions; the run is unused.")
        return 2
    before = listed(guarded_read(ctx.mod, client, "prestart", reader))
    if before is None:
        print("STATE NOT_STARTED_LISTING_UNREADABLE: the listing could not be read before the start. No request was "
              "made and nothing was recorded; an unreadable listing is never an empty one. Run it again later.")
        return 2
    if before:
        print("STATE NOT_STARTED_ACCOUNT_NOT_EMPTY: a runtime is already live in the account. This run's runtime "
              "must be the only one listed. No request was made, nothing was recorded and nothing was stopped.")
        return 2
    jobs.record_section_s_allocation_reader(ctx.record(), job_id, "start", reader, driver_sha256(), WATCHDOG_SHA256)
    ctx.run_token = secrets.token_hex(32)   # this run's own; only its sha256 is recorded, before the request
    jobs.record_section_s_run_token(ctx.record(), job_id, hashlib.sha256(ctx.run_token.encode("utf-8")).hexdigest(),
                                    driver_pid=os.getpid())

    def at_ready():   # SRE-29: the entry is read the moment `colab new` returns READY, and only that value is used
        ctx.ready_read, ctx.ready_sha256 = True, local_endpoint(job_id, ctx.store)[1]
    if ctx.spawn is not None:   # the second line, before the first request
        jobs.record_section_s_second_line(ctx.record(), job_id, pid=ctx.spawn())
    rc = ctx.mod.main(["--root", str(ctx.root), "--job", job_id, "--allocate-only", "--dispatcher", dispatcher],
                      allocation_runner=make_allocation_runner(job_id, ctx.run, on_ready=at_ready),
                      allocation_listing_observer=ctx.mod.make_listing_observer(client),
                      allocation_clock=ctx.clock, allocation_sleep=ctx.sleep)
    record = ctx.record()
    if events(record, job_id, "section_s_colab_start"):
        try:   # the reader at the close: read again, recorded as found (a difference keeps a void pending)
            jobs.record_section_s_allocation_reader(record, job_id, "close", reader_identity(ctx.mod, client),
                                                    driver_sha256(), WATCHDOG_SHA256)
        except (Refused, ValueError, OSError) as error:
            print(f"The reader's identity at the close was not recorded ({error}); a void stays pending without it.")
    if rc != 0:
        state = jobs.section_s_colab_runtime(ctx.record(), job_id)
        if not state["started"]:
            print("STATE NOT_STARTED: the client refused before any request (its line above says why). Nothing was "
                  "requested; the run is unused.")
        elif state["refused_closed"]:
            print("Six refusals with an empty closing listing are on record. They void the run only with this "
                  "reader's positive control on record (`eav section-s-void`; without it the void is PENDING and the "
                  "reservation stays open). After a void the code waits: no further Colab attempt, no RunPod.")
        else:
            print("STATE " + (", ".join(state["unresolved"]) or "UNRESOLVED") + ": the allocation's outcome is not "
                  "established. No second request, no retry, no void, no fallback, and no release of a runtime that "
                  "cannot be attributed. " + jobs.SECTION_S_NEVER_IDENTIFIED + ".")
        return 2
    try:
        return after_allocation(ctx, dispatcher)
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f"A GPU IS ALLOCATED AND ACCRUING UNITS, and a step after the allocation failed ({type(error).__name__}"
              f": {_no_paths(error, ctx.root)}). Nothing is staged or executed. If the runtime's identification is "
              "already on record, --stop ends it by that identity, and --allocate-only run again writes only the "
              "start mark (it requests, arms and identifies nothing). If it is not on record, no later run can "
              "identify or stop this runtime: its watchdog, if armed, ends it at its time, and a person ends it in "
              f"the account (a session named {job_id}) and reports to the owner.", file=sys.stderr)
        return 2


def _monitored_exec(ctx, target, limit, facts):
    """ONE `colab exec`, in a worker thread, while this thread reads the listing (read only, bounded). Monitoring that
    is lost does not kill the work: it is recorded as a named state, the watchdog's end time stands, and the stop and
    its verification follow. Returns (exit code or None, timed out)."""
    from eav import colab_jobs as jobs
    result = {"code": None, "timed_out": False}

    def work():
        try:
            done = ctx.run(["colab", "exec", "-s", ctx.job_id, "-f", str(target), "--timeout", "0"], timeout=limit,
                           stdin=subprocess.DEVNULL)
            result["code"] = done.returncode
        except subprocess.TimeoutExpired:
            result["timed_out"] = True
        except Exception:
            pass
    worker = threading.Thread(target=work, daemon=True)
    worker.start()
    failures, lost = 0, False
    while worker.is_alive():
        worker.join(MONITOR_GAP_S if failures == 0 else RECOVERY_GAP_S)
        if not worker.is_alive():
            break
        fact = guarded_read(ctx.mod, ctx.client(), "monitor", facts["reader"])
        hashes = listed(fact)
        with contextlib.suppress(ValueError, OSError):
            if hashes is None:
                failures += 1
                if failures >= RECOVERY_READINGS and not lost:
                    lost = True
                    jobs.record_section_s_unresolved(ctx.record(), ctx.job_id, "MONITORING_LOST")
                    print("STATE MONITORING_LOST: the listing could not be read in "
                          f"{RECOVERY_READINGS} readings during generation. The work is not killed; the watchdog's "
                          "end time stands, and the stop and its verification follow.")
            else:
                failures = 0
                if facts["endpoint_sha256"] not in hashes:
                    jobs.record_section_s_listing_reading(ctx.record(), ctx.job_id, fact,
                                                          "runtime-gone-during-execution")
                    print("STATE RUNTIME_GONE_DURING_EXECUTION: the listing no longer holds this run's runtime.")
                    break
                if lost:
                    lost = False
                    jobs.record_section_s_listing_reading(ctx.record(), ctx.job_id, fact, "monitoring-recovered")
    worker.join(limit + 30)
    return result["code"], result["timed_out"]


def execute(ctx, dispatcher, out) -> int:
    from eav import colab_jobs as jobs
    mod, job_id = ctx.mod, ctx.job_id
    record = ctx.record()
    _colab_run(record, job_id)
    try:
        jobs.section_s_colab_gate(record, job_id, "execute", now=ctx.now())   # read only; the begin step decides
    except (ValueError, OSError, KeyError, TypeError) as error:
        raise Refused(f"nothing was executed: {_no_paths(error, ctx.root)}") from None
    target = Path(out) / f"{job_id}.colab.py"
    try:
        mod.inspect_job(Path(ctx.root), job_id)   # the client's own check: staged, unchanged, links valid long enough
        mod.refuse_output(target)
        with open(os.devnull, "w") as sink, contextlib.redirect_stdout(sink), contextlib.redirect_stderr(sink):
            written = mod.main(["--root", str(ctx.root), "--job", job_id, "--out", str(out)])   # its lines name the folder
        if written != 0:
            raise Refused("the client refused to write the cell file (run its --check to read why)")
    except (mod.Refused, Refused) as error:
        # Nothing ran and nothing was begun, so the step can be corrected and repeated while the watchdog's end time
        # allows; the session is not stopped by a refusal before execution.
        print(f"Refused: nothing was executed: {_no_paths(error, out, ctx.root)}\nThe session of this job is still "
              "allocated and accrues units; its watchdog's end time stands. Correct the cause and run --execute "
              "again at once, or end it with --stop.", file=sys.stderr)
        return 3
    code, stopped = None, 2
    try:
        # SRE-20: straight before the first billable step the runtime is checked again: the local entry still names
        # the identified endpoint, and ONE guarded reading shows that endpoint as the only runtime. The library
        # refuses the begin record otherwise, so nothing runs through the session's name on another runtime.
        _, digest = local_endpoint(job_id, ctx.store)
        recheck = guarded_read(ctx.mod, ctx.client(), "pre-execute", reader_identity(ctx.mod, ctx.client()))
        try:   # the gate and the begin record are ONE step under the title lock: two executions cannot both begin
            facts = jobs.begin_section_s_colab_execution(ctx.record(), job_id, dispatcher, now=ctx.now(),
                                                         local_endpoint_sha256=digest, guarded=recheck)
        except (ValueError, OSError, KeyError, TypeError) as error:
            raise Refused(f"nothing was executed: {_no_paths(error, ctx.root)}. Nothing was begun. A runtime of "
                          "this run, if it still exists, accrues units until its watchdog's end time; end it with "
                          "--stop, which acts on the identified endpoint only") from None
        try:
            limit = max(1.0, facts["end_epoch"] - ctx.now().timestamp()) + EXEC_AFTER_END_S
            code, timed_out = _monitored_exec(ctx, target, limit, facts)
            jobs.end_section_s_colab_execution(ctx.record(), job_id, exit_code=code, timed_out=timed_out)
            print(f"colab exec ended: exit {code}, timed out {timed_out}. Fetch and import decide what was made; "
                  "this line accepts nothing.")
        finally:   # whatever happened after the begin, the identified endpoint is stopped and verified
            stopped = stop_and_verify(ctx, "after execution")
    finally:
        with contextlib.suppress(OSError):   # the file this call wrote holds short-lived signed links
            target.unlink()
    return 0 if code == 0 and stopped == 0 else 2


def stop_only(ctx) -> int:
    from eav import colab_jobs as jobs
    record = ctx.record()
    _colab_run(record, ctx.job_id)
    state = jobs.section_s_colab_runtime(record, ctx.job_id)
    if not state["started"] or state["refused_closed"]:
        raise Refused(f"no allocation of {ctx.job_id} that can have left a runtime is on record (none was started, "
                      "or six refusals were closed on an empty listing); no stop command was run: a runtime that "
                      "cannot be attributed is never released by this driver")
    # A runtime with no matched first identification is not stopped and not identified here: stop_and_verify records
    # the state as unresolved and says what a person must check (third re-check, SRE-28).
    return stop_and_verify(ctx, "stop requested")


def reconcile(ctx) -> int:
    """Read only on the provider: ONE guarded listing. It is recorded as the evidence of the termination of an
    IDENTIFIED runtime when it is one, or as the fresh listing a pending void waits for. For a runtime that was never
    identified it is kept as a reading and is never a termination. It never stops anything."""
    from eav import colab_jobs as jobs
    record = ctx.record()
    _colab_run(record, ctx.job_id)
    state = jobs.section_s_colab_runtime(record, ctx.job_id)
    if not state["started"]:
        raise Refused("no allocation of this run was started; there is nothing to reconcile")
    if state["terminated"] is not None:
        print("The termination of this run's runtime is already on record.")
        return 0
    fact = guarded_read(ctx.mod, ctx.client(), "reconcile", reader_identity(ctx.mod, ctx.client()))
    hashes = listed(fact)
    if hashes is None:
        print("STATE LISTING_UNREADABLE: the listing could not be read. Nothing was recorded; the state stays as it "
              "is. An unreadable listing is never an empty one.")
        return 2
    if state["refused_closed"]:
        jobs.record_section_s_listing_reading(record, ctx.job_id, fact, "void-fresh-listing")
        print(f"A fresh readable listing was recorded: it counts {len(hashes)} runtime(s). It completes a pending "
              "void only when it is empty and later than a positive control of the same reader.")
        return 0 if not hashes else 2
    if state["identity"] is None:   # SRE-17: never a termination, whatever the listing counts
        jobs.record_section_s_listing_reading(record, ctx.job_id, fact, "runtime-never-identified")
        print(f"STATE RUNTIME_NEVER_IDENTIFIED: this listing counts {len(hashes)} runtime(s). It was kept as a "
              "reading and is NOT a termination. " + jobs.SECTION_S_NEVER_IDENTIFIED + ".")
        return 2
    return _record_termination(ctx, fact, "reconcile")


def second_line(ctx) -> int:
    """The second line, as its own detached process: wait for the allocation, then for the watchdog's end time plus a
    grace; if no termination is on record by then, stop the endpoint recorded at the first identification and verify.
    A runtime with no matched first identification is never stopped and never identified here: the state is
    recorded as unresolved and this process ends. It never requests anything. After an unknown answer it ends by
    itself: nothing bounds that runtime, and the rule is a person's check of the account (a named limit)."""
    from eav import colab_jobs as jobs
    began = ctx.now()
    while True:
        try:
            record = ctx.record()
            registered = _colab_run(record, ctx.job_id)
            state = jobs.section_s_colab_runtime(record, ctx.job_id)
        except (Refused, ValueError, OSError):
            return 2
        if state["refused_closed"] or state["terminated"] is not None:
            return 0
        if state["allocated"] is not None:
            try:
                life = jobs._section_s_colab_lifetime_of(record, registered)
                end = (jobs._section_s_utc(state["allocated"]["started_at"]).timestamp()
                       + life["watchdog_after_request_s"] + SECOND_LINE_GRACE_S)
            except (ValueError, OSError, KeyError, TypeError):
                return 2
            if ctx.now().timestamp() >= end:
                break
        elif "ALLOCATION_UNKNOWN" in state["unresolved"]:
            return 0   # nothing identified to stop; the unresolved state stands
        elif not state["started"] and (ctx.now() - began).total_seconds() > SECOND_LINE_START_WAIT_S:
            return 0
        ctx.sleep(SECOND_LINE_POLL_S)
    return stop_and_verify(ctx, "second line at the end time")


# ------------------------------------------------------------------------- the watchdog's live qualification
def qualify_reserve(ctx, dispatcher, rates_path) -> int:
    """The qualification's own reservation at the CPU rate on file. No provider contact."""
    from eav import colab_jobs as jobs
    from eav.budget import BudgetExceeded
    try:
        rates = json.loads(Path(rates_path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise Refused("the rates file cannot be read") from None
    record = ctx.record()
    try:
        made = jobs.reserve_colab_qualification(record, _ledger(record), rates, ctx.job_id, dispatcher)
    except BudgetExceeded as error:
        raise Refused(f"not reserved: {error}. No cap is raised") from None
    print(f"Reserved {made['units']:g} CU for the CPU-only watchdog qualification {ctx.job_id}: a hard lifetime of "
          f"{made['lifetime_s']} s at {made['units_per_hour']:g} CU an hour. No provider was contacted.")
    return 0


def _qual_stop(ctx, endpoint, digest, reader, ledger, reason) -> int:
    """The qualification's hard lifetime on this side: stop ITS identified endpoint and verify. Always exit 2: a
    qualification that needed this proved nothing."""
    from eav import colab_jobs as jobs
    try:
        done = ctx.run(["colab", "stop", "-s", endpoint], capture_output=True, text=True, timeout=STOP_TIMEOUT_S,
                       stdin=subprocess.DEVNULL)
        code, timed_out = done.returncode, False
    except subprocess.TimeoutExpired:
        code, timed_out = None, True
    except OSError:
        code, timed_out = None, False
    jobs.record_colab_qualification(ctx.record(), ctx.job_id, "colab_qualification_stop", {
        "endpoint_sha256": digest, "reason": reason, "exit_code": code, "timed_out": timed_out})
    fact, gone = bounded_readings(ctx, "qualification-poststop", reader,
                                  lambda f: listed(f) is not None and digest not in listed(f))
    if gone:
        jobs.record_colab_qualification(ctx.record(), ctx.job_id, "colab_qualification_terminated", {
            "via": "stop", "guarded": fact})
        jobs.settle_colab_qualification(ctx.record(), ledger, ctx.job_id)
        print(f"QUALIFICATION FAILED ({reason}). Its runtime was stopped by its endpoint and is no longer listed; "
              "the reservation is settled. No proof was written.")
    else:
        jobs.record_colab_qualification(ctx.record(), ctx.job_id, "colab_qualification_unresolved", {
            "cause": "STOP_UNCONFIRMED"})
        print(f"QUALIFICATION FAILED ({reason}) and STATE STOP_UNCONFIRMED: its runtime is not shown gone. The "
              "state is UNRESOLVED and its reservation stays open. No proof was written.")
    return 2


def qualify_run(ctx, dispatcher) -> int:
    """The watchdog's live proof, as a separate, tiny, CPU-only job: no GPU, no model download, no generation.

    ONE `colab new -s JOB` (no accelerator) in an account that lists no runtime; arm the watchdog with a short end
    time; identify the runtime by its endpoint hash in a guarded listing (the reader's positive control); then this
    driver does NOTHING but read: shortly before the end time the endpoint must still be listed, and after it the
    listing must show it gone. It writes the positive-control record and, only on both readings with no stop command
    of its own, the proof record, bound to the watchdog's source and to the arm cell that started it. A runtime that
    was gone before the end time ended by itself: that is recorded as NOT proven. It
    needs its own open reservation (--qualify-reserve), is started at most once, never stops a runtime it has not
    identified as its own, and keeps the reservation open with the state unresolved when the end is not shown."""
    from eav import colab_jobs as jobs
    job_id = ctx.job_id
    record = ctx.record()
    ledger = _ledger(record)
    try:
        jobs.colab_qualification_reservation(record, ledger, job_id)
    except (ValueError, OSError, KeyError, TypeError) as error:
        raise Refused(f"{error}; run --qualify-reserve first. Nothing was requested") from None
    if ctx.which("colab") is None:
        raise Refused("the `colab` command is not on the PATH; no request was made")
    client = ctx.client()
    reader = reader_identity(ctx.mod, client)
    before = listed(guarded_read(ctx.mod, client, "qualification-prestart", reader))
    if before is None:
        raise Refused("STATE NOT_STARTED_LISTING_UNREADABLE: the listing could not be read; nothing was requested")
    if before or local_endpoint(job_id, ctx.store)[1] is not None:
        raise Refused("STATE NOT_STARTED_ACCOUNT_NOT_EMPTY: a runtime is live in the account, or a local session of "
                      "this name exists. The qualification's runtime must be the only one. Nothing was requested and "
                      "nothing was stopped")
    started = ctx.now()
    end_epoch = started.timestamp() + jobs.COLAB_QUAL_END_S
    end_at = datetime.fromtimestamp(end_epoch, timezone.utc)
    try:
        jobs.record_colab_qualification(record, job_id, "colab_qualification_started", {
            "dispatcher": dispatcher, "reader": reader, "driver_sha256": driver_sha256(),
            "watchdog_sha256": WATCHDOG_SHA256, "arm_sha256": arm_sha256(),
            "request_started_at": started.isoformat(), "end_at": end_at.isoformat(), "accelerator": "none"})
    except ValueError as error:
        raise Refused(f"{error}. Nothing was requested") from None

    def step(result, detail):
        jobs.record_colab_qualification(ctx.record(), job_id, result, detail)
    try:   # ONE request, a CPU runtime, the vendor's retries off
        done = ctx.run(["colab", "new", "-s", job_id], env={**os.environ, **ENV_OVERRIDES}, capture_output=True,
                       text=True, timeout=QUAL_NEW_TIMEOUT_S, stdin=subprocess.DEVNULL)
        answer = classify_new(done.returncode, done.stdout, done.stderr)
    except (UnknownAnswer, subprocess.TimeoutExpired, OSError):
        answer = None
    if answer is None or not answer["returned_assignment"]:
        cause = "ALLOCATION_UNKNOWN" if answer is None else "REFUSED_WITHOUT_POSITIVE_CONTROL"
        step("colab_qualification_unresolved", {"cause": cause})
        print(f"STATE {cause}: the one request did not return a runtime in a known way. No second request. Whether a "
              "runtime exists is not established by this reader (it has no positive control yet), so the state is "
              "UNRESOLVED and the reservation stays open. Read the account's sessions by hand and report.")
        return 2
    step("colab_qualification_allocated", {"evidence_sha256": answer["evidence_sha256"]})
    receipt = arm_runtime(ctx, job_id, end_epoch) or {}
    now = ctx.now()
    skew = (round(receipt["runtime_now"] - now.timestamp(), 1) if "runtime_now" in receipt else None)
    armed = {"end_at": end_at.isoformat(), "receipt_end_epoch": receipt.get("end_epoch"), "pid": receipt.get("pid"),
             "alive": receipt.get("alive") is True, "address_present": receipt.get("address_present") is True,
             "already_armed": receipt.get("already_armed") is True, "watchdog_sha256": receipt.get("watchdog_sha256"),
             "arm_sha256": receipt.get("arm_sha256"), "clock_skew_s": skew}
    step("colab_qualification_armed", armed)
    endpoint, digest = local_endpoint(job_id, ctx.store)
    control, matched = bounded_readings(ctx, "qualification-control", reader,
                                        lambda f: digest is not None and digest in (listed(f) or ()),
                                        not_after=end_epoch, first_wait=10)
    sole = matched and len(listed(control)) == 1
    step("colab_qualification_identity", {"endpoint_sha256": digest, "matched": matched, "sole": sole,
                                          "guarded": control})
    if not matched:
        step("colab_qualification_unresolved", {"cause": "IDENTITY_UNCONFIRMED"})
        print("STATE IDENTITY_UNCONFIRMED: the listing did not show the qualification's own endpoint. NOTHING was "
              "stopped: an unidentified session is never terminated. The state is UNRESOLVED and the reservation "
              "stays open. The watchdog, if armed, ends the runtime at its time.")
        return 2
    jobs.write_colab_qualification_file(ctx.record(), job_id, "control", {
        "schema": jobs.COLAB_READER_CONTROL_SCHEMA, "job_id": job_id, "endpoint_sha256": digest, "guarded": control})
    print("Positive control recorded: this reader counted the qualification's own runtime, identified by its "
          "endpoint hash.")
    armed_ok = (armed["alive"] and armed["address_present"] and armed["watchdog_sha256"] == WATCHDOG_SHA256
                and armed["arm_sha256"] == arm_sha256() and not armed["already_armed"]
                and type(armed["receipt_end_epoch"]) in (int, float)
                and abs(armed["receipt_end_epoch"] - end_epoch) <= 1
                and skew is not None and abs(skew) <= jobs.SECTION_S_CLOCK_SKEW_S)
    if not armed_ok or not sole:
        reason = "WATCHDOG_NOT_ARMED" if not armed_ok else "ANOTHER_RUNTIME_LISTED"
        step("colab_qualification_failed", {"reason": reason})
        return _qual_stop(ctx, endpoint, digest, reader, ledger, reason)
    def not_proven(why, guarded):
        """The runtime is shown gone, but not by the watchdog's doing as far as the evidence goes: no proof."""
        step("colab_qualification_failed", {"reason": why})
        step("colab_qualification_terminated", {"via": "not shown to be the watchdog", "guarded": guarded})
        jobs.settle_colab_qualification(ctx.record(), ledger, job_id)
        print(f"WATCHDOG NOT PROVEN ({why}): the runtime is no longer listed, but nothing shows that the watchdog "
              "ended it. No proof was written; section S stays undispatched. The reservation is settled at its "
              "full figure. A new qualification needs a new job id and its own reservation.")
        return 2
    # SRE-19. The driver does nothing but read: shortly before the end time the runtime must STILL be listed. One
    # that vanished by itself earlier (the provider, an idle limit) would otherwise read as ended by the watchdog.
    while ctx.now().timestamp() < end_epoch - QUAL_BEFORE_END_S:
        ctx.sleep(min(30.0, max(1.0, end_epoch - QUAL_BEFORE_END_S - ctx.now().timestamp())))
    before = None
    for _ in range(QUAL_BEFORE_READINGS):
        if ctx.now().timestamp() >= end_epoch:
            break
        fact = guarded_read(ctx.mod, client, "qualification-before-end", reader)
        if listed(fact) is not None:
            before = fact
            break
        ctx.sleep(QUAL_BEFORE_GAP_S)
    if before is not None and digest not in listed(before):
        return not_proven("RUNTIME_GONE_BEFORE_THE_END_TIME", before)
    while ctx.now().timestamp() < end_epoch + QUAL_SETTLE_S:   # the driver does nothing: the watchdog must end it
        ctx.sleep(min(30.0, max(1.0, end_epoch + QUAL_SETTLE_S - ctx.now().timestamp())))
    after, gone = bounded_readings(ctx, "qualification-after", reader,
                                   lambda f: listed(f) is not None and digest not in listed(f), first_wait=0)
    if not gone:
        step("colab_qualification_failed", {"reason": "WATCHDOG_DID_NOT_END_THE_RUNTIME"})
        return _qual_stop(ctx, endpoint, digest, reader, ledger, "WATCHDOG_DID_NOT_END_THE_RUNTIME")
    if before is None:
        return not_proven("NO_READABLE_LISTING_SHORTLY_BEFORE_THE_END_TIME", after)
    try:
        proof = jobs.write_colab_qualification_file(ctx.record(), job_id, "proof", {
            "schema": jobs.COLAB_WATCHDOG_PROOF_SCHEMA, "job_id": job_id, "result": jobs.COLAB_WATCHDOG_PROOF_RESULT,
            "reader": reader, "driver_sha256": driver_sha256(), "watchdog_sha256": WATCHDOG_SHA256,
            "arm_sha256": arm_sha256(), "endpoint_sha256": digest, "request_started_at": started.isoformat(),
            "end_at": end_at.isoformat(), "armed": armed, "control": control, "before": before, "after": after,
            "driver_stop_commands": 0, "accelerator": "none"})
    except ValueError as error:   # the readings do not make a proof (too early, too late): it is not written
        return not_proven(f"PROOF_REFUSED: {error}", after)
    step("colab_qualification_terminated", {"via": "watchdog", "guarded": after})
    jobs.settle_colab_qualification(ctx.record(), ledger, job_id)
    print(f"WATCHDOG PROVEN LIVE on route {reader['route']} with this reader: the runtime was still listed shortly "
          f"before the end time and left the listing after it, with no stop command by the driver. Proof {proof['path']} sha256 {proof['sha256'][:12]}; the "
          "reservation is settled at its full figure. Commit the record and the two files.")
    return 0


def _spawn_second_line(root, job_id, public_api):
    def spawn():
        argv = [sys.executable, str(Path(__file__).resolve()), "--second-line", "--root", str(root), "--job", job_id]
        child = subprocess.Popen(argv + (["--public-api"] if public_api else []), start_new_session=True,
                                 stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                 close_fds=True)
        return child.pid
    return spawn


MODES = ("observe_only", "allocate_only", "execute", "stop", "reconcile", "second_line", "qualify_reserve",
         "qualify_run")


def main(argv=None, *, client_factory=None, run=None, clock=None, sleep=None, which=None, client_module=None,
         session_store=None, spawn=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--root", help="the title root (holds record.json and jobs/<job_id>/)")
    ap.add_argument("--job", help="the section S job id (or the qualification's own job id)")
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--observe-only", action="store_true", help="read only: reader identity and one guarded reading")
    mode.add_argument("--allocate-only", action="store_true", help="prerequisites, the bounded allocation sequence, "
                      "then arm, identify and mark")
    mode.add_argument("--execute", action="store_true", help="after staging: one colab exec, then stop and verify")
    mode.add_argument("--stop", action="store_true", help="stop the identified endpoint and verify")
    mode.add_argument("--reconcile", action="store_true", help="read only: record what one guarded listing shows")
    mode.add_argument("--second-line", action="store_true", help=argparse.SUPPRESS)
    mode.add_argument("--qualify-reserve", action="store_true", help="reserve the CPU-only watchdog qualification")
    mode.add_argument("--qualify-run", action="store_true", help="run the CPU-only watchdog qualification, once")
    ap.add_argument("--dispatcher", help="who dispatches (recorded as given)")
    ap.add_argument("--out", help="with --execute: a folder outside any git work tree for the cell file")
    ap.add_argument("--rates", help="with --qualify-reserve: the rates file")
    ap.add_argument("--public-api", action="store_true", help="list through the vendor's public route instead of its "
                    "default one (the proof and every reading are bound to the route)")
    args = ap.parse_args(argv)
    chosen = next(name for name in MODES if getattr(args, name))
    takes = {"observe_only": (), "allocate_only": ("dispatcher",), "execute": ("dispatcher", "out"), "stop": (),
             "reconcile": (), "second_line": (), "qualify_reserve": ("dispatcher", "rates"),
             "qualify_run": ("dispatcher",)}[chosen]
    try:
        for name in ("dispatcher", "out", "rates"):
            value = getattr(args, name)
            if value and name not in takes:
                raise Refused(f"--{name} does not go with --{chosen.replace('_', '-')}")
            if name in takes and (not value or not value.strip()):
                raise Refused(f"--{chosen.replace('_', '-')} needs --{name}")
        mod = client_module or load_client()
        factory = client_factory or (lambda: signed_in_client(public_api=args.public_api))
        if chosen != "observe_only":
            if not args.root or not args.job:
                raise Refused("--root and --job are required")
            if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}", args.job):
                raise Refused("the job id is not a plain job id")
        if spawn is None and chosen == "allocate_only":
            spawn = _spawn_second_line(args.root, args.job, args.public_api)
        ctx = Ctx(args.root, args.job, mod, factory, run, clock, sleep, which, session_store, spawn, args.public_api)
        if chosen == "observe_only":
            result = observe_only(ctx)
            print(json.dumps(result, sort_keys=True))
            return 0 if result["verdict"] != "UNREADABLE" else 2   # unreadable (an empty HTTP 200 included): stop
        if chosen == "allocate_only":
            return allocate(ctx, args.dispatcher)
        if chosen == "execute":
            return execute(ctx, args.dispatcher, args.out)
        if chosen == "qualify_reserve":
            return qualify_reserve(ctx, args.dispatcher, args.rates)
        if chosen == "qualify_run":
            return qualify_run(ctx, args.dispatcher)
        return {"stop": stop_only, "reconcile": reconcile, "second_line": second_line}[chosen](ctx)
    except Refused as error:
        print(f"Refused: {error}", file=sys.stderr)
        return 2
    except (OSError, ValueError) as error:   # an unreadable record and the like: say so, request nothing
        print(f"Refused: {type(error).__name__}: {_no_paths(error, args.root or '.', args.out or '.')}",
              file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
