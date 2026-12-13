"""The relay server a RunPod pod runs (the RunPod route, references/runpod-route.md). Stdlib only.

The pod's start command decodes this file from the EAV_BOOT environment variable and runs it; it listens on
EAV_PORT (8000), which RunPod's HTTPS proxy publishes as https://<pod id>-8000.proxy.runpod.net. The GitHub
runner (eav.runpod_run) is the only client: every request carries `Authorization: Bearer <EAV_TOKEN>`, a random
token made for this one run. The pod never holds an R2, GitHub or RunPod credential: the runner sends the job in and
takes the outputs out through this server.

  GET  /health              {"ok": true, "phase": ...}
  PUT  /payload?part=N      part N of payload.tar (a repeated part replaces itself: retries are safe)
  POST /start?parts=N&size=S&sha256=H   body {"hf_token": "..."} or {}: join and verify the parts, unpack them
                            under EAV_HOME and start the worker (python3 -m eav.runpod_worker); refused a second time
  GET  /status              the worker's state.json, the phase, the worker's exit code and the log's last lines
  POST /stop                end the worker now (the runner's time limit); the outputs are packed as they are
  GET  /result              {"size", "sha256", "parts", "part_bytes"} once result.tar is packed, else 409
  GET  /result?part=N       part N of result.tar

result.tar holds the job folder (EAV_HOME/jobs/<job_id>/) as the worker left it, packed by this server when the
worker exits for any reason, so a crash or a stop still returns what the folder holds.
A container restart (RunPod starts the container again) finds EAV_HOME/started and starts nothing: /status then
says phase "restarted", and the run is never run twice. At EAV_DIE_AT (epoch seconds) the worker is ended in any
case; the runner terminates the pod (and the workflow's sweep terminates any pod left past that time).
"""
import hashlib
import hmac
import json
import os
import signal
import subprocess
import sys
import tarfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

HOME = os.environ.get("EAV_HOME", "/eav")
TOKEN = os.environ.get("EAV_TOKEN", "")
PORT = int(os.environ.get("EAV_PORT", "8000"))
DIE_AT = float(os.environ.get("EAV_DIE_AT", "0") or 0)
PART_BYTES = 32 * 2 ** 20
MAX_PARTS = 4096
STATE = os.path.join(HOME, "state.json")
LOG = os.path.join(HOME, "worker.log")
RESULT = os.path.join(HOME, "result.tar")
STARTED = os.path.join(HOME, "started")
PARTS = os.path.join(HOME, "payload-parts")

lock = threading.Lock()
status = {"phase": "waiting", "exit_code": None}
worker = {"proc": None}


def _phase(name):
    with lock:
        status["phase"] = name


def _job_folder():
    try:
        with open(os.path.join(HOME, "job.json"), encoding="utf-8") as fh:
            job_id = json.load(fh)["job_id"]
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return os.path.join(HOME, "jobs", job_id)


def _pack():
    """result.tar of the job folder (written aside, then renamed: a half-written tar is never served)."""
    folder = _job_folder()
    tmp = RESULT + ".tmp"
    with tarfile.open(tmp, "w") as tar:
        if folder and os.path.isdir(folder):
            tar.add(folder, arcname=".")
    os.replace(tmp, RESULT)
    _phase("finished")


def _watch(proc):
    code = proc.wait()
    with lock:
        status["exit_code"] = code
    _phase("packing")
    try:
        _pack()
    except Exception as e:  # the runner still sees the reason in /status
        with lock:
            status["pack_error"] = f"{type(e).__name__}: {e}"
        _phase("pack_failed")


def _stop_worker():
    proc = worker["proc"]
    if proc is not None and proc.poll() is None:
        try:
            os.killpg(proc.pid, signal.SIGTERM)
        except OSError:
            proc.terminate()
        try:
            proc.wait(30)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except OSError:
                proc.kill()


def _deadline():
    while DIE_AT:
        if time.time() > DIE_AT:
            with lock:
                status["deadline_passed"] = True
            _stop_worker()
            return
        time.sleep(15)


def _safe_members(tar, dest):
    root = os.path.realpath(dest)
    for m in tar.getmembers():
        target = os.path.realpath(os.path.join(dest, m.name))
        if not (m.isfile() or m.isdir()) or (target != root and not target.startswith(root + os.sep)):
            raise ValueError(f"payload member {m.name!r} is not a plain file inside the payload")
        yield m


def _start(parts, size, sha256, hf_token):
    if os.path.exists(STARTED):
        raise PermissionError("this pod already started its run")
    digest, total = hashlib.sha256(), 0
    joined = os.path.join(HOME, "payload.tar")
    with open(joined, "wb") as out:
        for i in range(parts):
            with open(os.path.join(PARTS, str(i)), "rb") as fh:
                data = fh.read()
            digest.update(data)
            total += len(data)
            out.write(data)
    if total != size or not hmac.compare_digest(digest.hexdigest(), sha256):
        raise ValueError(f"payload is {total} bytes / {digest.hexdigest()}, expected {size} / {sha256}")
    with open(STARTED, "w", encoding="utf-8") as fh:  # before anything runs: a restart never runs it again
        fh.write(str(time.time()))
    with tarfile.open(joined) as tar:
        members = list(_safe_members(tar, HOME))
        if hasattr(tarfile, "data_filter"):
            tar.extractall(HOME, members=members, filter="data")
        else:
            tar.extractall(HOME, members=members)
    env = dict(os.environ, PYTHONPATH=HOME, PYTHONUNBUFFERED="1")
    env.pop("EAV_TOKEN", None)
    env.pop("EAV_BOOT", None)
    if hf_token:
        env["HF_TOKEN"] = env["HUGGING_FACE_HUB_TOKEN"] = hf_token
    log = open(LOG, "ab")
    proc = subprocess.Popen([sys.executable, "-m", "eav.runpod_worker", HOME], cwd=HOME, env=env,
                            stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    worker["proc"] = proc
    _phase("running")
    threading.Thread(target=_watch, args=(proc,), daemon=True).start()


class Handler(BaseHTTPRequestHandler):
    server_version = "eav-runpod/1"

    def log_message(self, *args):  # no request log (the proxy's own access log is enough)
        pass

    def _send(self, code, body=b"", ctype="application/json"):
        if isinstance(body, (dict, list)):
            body = (json.dumps(body, sort_keys=True) + "\n").encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _authorized(self):
        got = self.headers.get("Authorization", "")
        if TOKEN and hmac.compare_digest(got, "Bearer " + TOKEN):
            return True
        self._send(401, {"error": "unauthorized"})
        return False

    def _query(self):
        return {k: v[-1] for k, v in parse_qs(urlparse(self.path).query).items()}

    def _route(self):
        return urlparse(self.path).path

    def _body(self, limit):
        n = int(self.headers.get("Content-Length") or 0)
        if n < 0 or n > limit:
            raise ValueError(f"body of {n} bytes is over {limit}")
        return self.rfile.read(n)

    def do_GET(self):
        if not self._authorized():
            return
        route, q = self._route(), self._query()
        try:
            if route == "/health":
                with lock:
                    return self._send(200, {"ok": True, "phase": status["phase"]})
            if route == "/status":
                with lock:
                    out = dict(status)
                try:
                    with open(STATE, encoding="utf-8") as fh:
                        out["worker"] = json.load(fh)
                except (OSError, ValueError):
                    out["worker"] = None
                try:
                    with open(LOG, "rb") as fh:
                        fh.seek(0, os.SEEK_END)
                        fh.seek(max(0, fh.tell() - 4000))
                        out["log_tail"] = fh.read().decode("utf-8", "replace")
                except OSError:
                    out["log_tail"] = ""
                return self._send(200, out)
            if route == "/result":
                if status["phase"] != "finished" or not os.path.exists(RESULT):
                    return self._send(409, {"error": f"no result yet (phase {status['phase']})"})
                size = os.path.getsize(RESULT)
                if "part" not in q:
                    digest = hashlib.sha256()
                    with open(RESULT, "rb") as fh:
                        for block in iter(lambda: fh.read(2 ** 20), b""):
                            digest.update(block)
                    return self._send(200, {"size": size, "sha256": digest.hexdigest(), "part_bytes": PART_BYTES,
                                            "parts": max(1, -(-size // PART_BYTES))})
                part = int(q["part"])
                with open(RESULT, "rb") as fh:
                    fh.seek(part * PART_BYTES)
                    return self._send(200, fh.read(PART_BYTES), "application/octet-stream")
            return self._send(404, {"error": "no such route"})
        except Exception as e:
            return self._send(500, {"error": f"{type(e).__name__}: {e}"})

    def do_PUT(self):
        if not self._authorized():
            return
        try:
            if self._route() != "/payload":
                return self._send(404, {"error": "no such route"})
            part = int(self._query()["part"])
            if not 0 <= part < MAX_PARTS or os.path.exists(STARTED):
                return self._send(409, {"error": "part out of range, or the run already started"})
            data = self._body(PART_BYTES)
            os.makedirs(PARTS, exist_ok=True)
            tmp = os.path.join(PARTS, f"{part}.tmp")
            with open(tmp, "wb") as fh:
                fh.write(data)
            os.replace(tmp, os.path.join(PARTS, str(part)))
            return self._send(200, {"part": part, "bytes": len(data)})
        except Exception as e:
            return self._send(400, {"error": f"{type(e).__name__}: {e}"})

    def do_POST(self):
        if not self._authorized():
            return
        route, q = self._route(), self._query()
        try:
            if route == "/start":
                body = json.loads(self._body(2 ** 16) or b"{}")
                with lock:
                    if status["phase"] != "waiting":
                        return self._send(409, {"error": f"phase is {status['phase']}"})
                    status["phase"] = "starting"
                try:
                    _start(int(q["parts"]), int(q["size"]), q["sha256"], (body or {}).get("hf_token") or "")
                except PermissionError as e:
                    _phase("restarted")
                    return self._send(409, {"error": str(e)})
                except Exception:
                    _phase("waiting")
                    raise
                return self._send(200, {"phase": "running"})
            if route == "/stop":
                with lock:
                    status["stopped"] = True
                threading.Thread(target=_stop_worker, daemon=True).start()
                return self._send(200, {"stopping": True})
            return self._send(404, {"error": "no such route"})
        except Exception as e:
            return self._send(400, {"error": f"{type(e).__name__}: {e}"})


def main():
    if not TOKEN:
        raise SystemExit("EAV_TOKEN is not set; the relay never runs without its run token")
    os.makedirs(HOME, exist_ok=True)
    if os.path.exists(STARTED):  # the container was started again after the run began: never run it twice
        status["phase"] = "restarted"
    threading.Thread(target=_deadline, daemon=True).start()
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()


if __name__ == "__main__":
    main()
