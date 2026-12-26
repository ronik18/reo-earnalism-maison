"""Offline durable queue core for AD-6/AD-12; never dispatches, publishes or spends.

JsonStore proves single-host restart/concurrency with flock and atomic fsync writes.
It is NOT an authoritative multi-host/object-store backend or an activated scheduler.
Callers supply the clock. A dispatched lease that expires needs reconciliation,
never an automatic retry. Payloads/results are hashes of private records, not secrets.
"""
from __future__ import annotations
import copy
import fcntl
import json
import math
import os
from pathlib import Path
import re
import tempfile
import uuid

SCHEMA = "eav.studio-queue/1"
STATES = {"queued", "leased", "dispatched", "needs_reconciliation", "succeeded", "dead"}
KINDS = {"package", "analytics", "production", "upload"}
REASONS = {"unsent", "validation", "transient", "cancelled"}


class Refused(ValueError):
    pass


def _number(n, low=0, high=10**15):
    if type(n) not in (int, float) or not math.isfinite(n) or not low <= n <= high:
        raise Refused("A finite bounded clock or interval is required")
    return n


def _hash(s):
    if not isinstance(s, str) or not re.fullmatch(r"[0-9a-f]{64}", s):
        raise Refused("A sha256 is required")
    return s


def _key(s):
    if not isinstance(s, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,199}", s):
        raise Refused("A bounded non-secret operation key is required")
    return s


def due_occurrences(start, interval, last_due, now, limit=256):
    """Every due slot after the persisted cursor; refuse an oversized backlog, never drop it."""
    start, interval, now = _number(start), _number(interval, 1), _number(now)
    if type(limit) is not int or not 1 <= limit <= 4096:
        raise Refused("Invalid catch-up limit")
    if last_due is None:
        first = 0
    else:
        _number(last_due)
        n = (last_due - start) / interval
        if n < 0 or not n.is_integer():
            raise Refused("The schedule cursor is not an occurrence")
        first = int(n) + 1
    end = math.floor((now - start) / interval)
    if end - first + 1 > limit:
        raise Refused("Catch-up backlog exceeds this bounded batch; cursor unchanged")
    return [start + i * interval for i in range(first, end + 1)]


def _validate(doc):
    if not isinstance(doc, dict) or set(doc) != {"schema", "jobs"} or doc["schema"] != SCHEMA or not isinstance(doc["jobs"], dict):
        raise Refused("Unreadable queue state; restore/reconcile instead of resetting")
    for k, j in doc["jobs"].items():
        if not isinstance(j, dict) or j.get("key") != k or j.get("state") not in STATES or j.get("kind") not in KINDS:
            raise Refused("Invalid queue job")
        _key(k); _hash(j.get("payload_sha256")); _number(j.get("due_at"))
        if type(j.get("attempts")) is not int or type(j.get("max_attempts")) is not int or not 0 <= j["attempts"] <= j["max_attempts"] <= 3 or j["max_attempts"] < 1:
            raise Refused("Invalid queue attempt count")
        _number(j.get("retry_delay_s"), 0, 3600); _number(j.get("initial_due_at"))
        if j.get("result_sha256") is not None: _hash(j["result_sha256"])
        if j.get("reconciliation_sha256") is not None: _hash(j["reconciliation_sha256"])
        if j["state"] == "queued" and j["attempts"] >= j["max_attempts"]: raise Refused("Exhausted job cannot be queued")
        if j["state"] in {"leased", "dispatched"}:
            _key(j.get("lease_token")); _number(j.get("lease_until"))
    return doc


class JsonStore:
    """Private local durable backend only. An unreadable state is never replaced by an empty queue."""
    def __init__(self, path):
        self.path = Path(path)

    def transact(self, fn):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        lock = self.path.with_suffix(self.path.suffix + ".lock")
        with open(lock, "a+b") as lf:
            os.chmod(lock, 0o600)
            fcntl.flock(lf, fcntl.LOCK_EX)
            try:
                doc = json.loads(self.path.read_text()) if self.path.exists() else {"schema": SCHEMA, "jobs": {}}
            except (OSError, ValueError):
                raise Refused("Unreadable queue state; restore/reconcile instead of resetting") from None
            _validate(doc)
            before = json.dumps(doc, sort_keys=True)
            result = fn(doc)
            _validate(doc)
            if json.dumps(doc, sort_keys=True) != before:
                fd, tmp = tempfile.mkstemp(dir=self.path.parent, prefix=".queue-", suffix=".tmp")
                try:
                    with os.fdopen(fd, "w") as f:
                        json.dump(doc, f, sort_keys=True); f.write("\n"); f.flush(); os.fsync(f.fileno())
                    os.chmod(tmp, 0o600)
                    os.replace(tmp, self.path)
                    dfd = os.open(self.path.parent, os.O_RDONLY)
                    try: os.fsync(dfd)
                    finally: os.close(dfd)
                finally:
                    if os.path.exists(tmp): os.unlink(tmp)
            return copy.deepcopy(result)


class Queue:
    def __init__(self, store, *, eligible=None):
        self.store = store
        self.eligible = eligible

    def _eligible(self, job):
        # Authority/budget is checked by the integration owner against current shared policy.
        # A durable job is a request, never a grant. Offline package/analytics work has no effects.
        if job["kind"] not in {"upload", "production"}: return True
        try:
            return self.eligible is not None and self.eligible(copy.deepcopy(job)) is True
        except Exception:
            # Unavailable authority/budget evidence holds work; never propagate a provider diagnostic.
            return False

    def submit(self, key, kind, payload_sha256, due_at, *, max_attempts=3, retry_delay_s=30):
        _key(key); _hash(payload_sha256); _number(due_at); _number(retry_delay_s, 0, 3600)
        if kind not in KINDS or type(max_attempts) is not int or not 1 <= max_attempts <= 3:
            raise Refused("Invalid job kind or attempt bound")
        immutable = {"key": key, "kind": kind, "payload_sha256": payload_sha256, "initial_due_at": due_at,
                     "max_attempts": max_attempts, "retry_delay_s": retry_delay_s}
        def change(d):
            if key in d["jobs"]:
                j = d["jobs"][key]
                if any(j.get(k) != v for k, v in immutable.items()):
                    raise Refused("An operation key cannot be reused with different work")
                return j
            d["jobs"][key] = {**immutable, "due_at": due_at, "state": "queued", "attempts": 0}
            return d["jobs"][key]
        return self.store.transact(change)

    @staticmethod
    def _expire(d, now):
        for j in d["jobs"].values():
            if j["state"] in {"leased", "dispatched"} and j["lease_until"] <= now:
                j["state"] = "needs_reconciliation" if j["state"] == "dispatched" else ("dead" if j["attempts"] >= j["max_attempts"] else "queued")
                j["reason"] = "lease_expired"
                if j["state"] == "queued":
                    j["due_at"] = now + j["retry_delay_s"] * 2 ** (j["attempts"] - 1)

    def claim(self, *, now, lease_s=300):
        _number(now); _number(lease_s, 1, 3600)
        def change(d):
            self._expire(d, now)
            due = sorted((j for j in d["jobs"].values() if j["state"] == "queued" and j["due_at"] <= now), key=lambda j: (j["due_at"], j["key"]))
            due = [j for j in due if self._eligible(j)]
            if not due: return None
            j = due[0]; j.update(state="leased", attempts=j["attempts"] + 1, lease_token=uuid.uuid4().hex, lease_until=now + lease_s)
            return j
        return self.store.transact(change)

    @staticmethod
    def _owned(d, key, token, now):
        _key(key); _key(token); _number(now)
        j = d["jobs"].get(key)
        if j is None or j.get("lease_token") != token or j["state"] not in {"leased", "dispatched"} or j["lease_until"] <= now:
            raise Refused("Stale or expired claim; reconciliation may be required")
        return j

    def mark_dispatched(self, key, token, *, now):
        """Persist before any external side effect; caller still enforces its own spend/release authority."""
        def change(d):
            j = self._owned(d, key, token, now)
            if j["state"] == "dispatched": raise Refused("Already dispatched; never send twice")
            if not self._eligible(j): raise Refused("Current authority/budget eligibility is required")
            j.update(state="dispatched", dispatched_at=now)
            return j
        return self.store.transact(change)

    def complete(self, key, token, result_sha256, *, now):
        _hash(result_sha256); _number(now)
        def change(d):
            j = d["jobs"].get(key)
            if j and j["state"] == "succeeded" and j.get("lease_token") == token and j.get("result_sha256") == result_sha256:
                return j
            j = self._owned(d, key, token, now)
            if j["kind"] in {"upload", "production"} and j["state"] != "dispatched":
                raise Refused("External work must be durably dispatched before completion")
            j.update(state="succeeded", result_sha256=result_sha256, completed_at=now)
            return j
        return self.store.transact(change)

    def fail(self, key, token, *, now, proven_unsent=False, reason="transient", evidence_sha256=None):
        if type(proven_unsent) is not bool or reason not in REASONS: raise Refused("A safe failure classification is required")
        def change(d):
            j = self._owned(d, key, token, now)
            if proven_unsent and j["state"] == "dispatched":
                _hash(evidence_sha256)
                j["reconciliation_sha256"] = evidence_sha256
            j["reason"] = reason
            j["state"] = ("dead" if j["attempts"] >= j["max_attempts"] else "queued") if proven_unsent else "needs_reconciliation"
            if j["state"] == "queued": j["due_at"] = now + j["retry_delay_s"] * 2 ** (j["attempts"] - 1)
            return j
        return self.store.transact(change)

    def reconcile(self, key, *, outcome, evidence_sha256, now, result_sha256=None):
        """Explicit read-back evidence only; unknown outcomes stay held. Never performs a provider call."""
        _key(key); _hash(evidence_sha256); _number(now)
        if outcome not in {"succeeded", "unsent", "dead"}: raise Refused("Unknown outcomes stay held")
        if outcome == "succeeded": _hash(result_sha256)
        def change(d):
            j = d["jobs"].get(key)
            if j is None or j["state"] != "needs_reconciliation": raise Refused("No uncertain job to reconcile")
            j["reconciliation_sha256"] = evidence_sha256
            if outcome == "succeeded": j.update(state="succeeded", result_sha256=result_sha256, completed_at=now)
            elif outcome == "dead" or j["attempts"] >= j["max_attempts"]: j["state"] = "dead"
            else: j.update(state="queued", due_at=now + j["retry_delay_s"] * 2 ** (j["attempts"] - 1))
            return j
        return self.store.transact(change)

    def snapshot(self, *, now):
        _number(now)
        def change(d):
            self._expire(d, now)
            return d
        return self.store.transact(change)
