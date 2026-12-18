"""F1 offline private-upload core. No HTTP client, credentials, CLI or public path.

First-hand Google documentation read 2026-12-17:
https://developers.google.com/youtube/data/reference/rest/v3/videos/insert
https://developers.google.com/youtube/data/reference/rest/v3/videos
https://developers.google.com/youtube/data/guides/using_resumable_upload_protocol
https://developers.google.com/youtube/data/determine_quota_cost
https://developers.google.com/youtube/data/reference/rest/v3/thumbnails/set
https://developers.google.com/youtube/data/reference/rest/v3/captions/insert

Insert: one video_uploads unit. channels.list/videos.list: one general unit;
thumbnail: 50; captions.insert: 400. Media PUTs continue the reserved upload,
not another videos.insert. Quota days use America/Los_Angeles, not UTC.
Description/title limits are characters in the opened Video reference (5000/100).
Synthetic disclosure is echoed on writes, NOT returned by videos.list.

Caller supplies transport(method, url, headers, body) and auth()->headers.
Transport must enforce a network timeout and provide secure store_session(key,uri)
and load_session(key); session addresses never enter this journal or exceptions.
No production transport is supplied. Journal is private local JSONL under flock;
E1 must preserve/synchronise one authoritative journal before multi-host use.
The injected clock should be callable in a real runtime so each dispatch uses its current quota day.
Quota limits must already account for external project usage; this journal cannot observe it.
The anchor pins the last sequence/hash and is atomically replaced and directory-synced
on every append. A durable pending next head is recorded before the append;
a complete, exactly one-row advance matching it can finish the head replacement
on writer recovery. Read-only reconciliation validates that state without mutation.
A truncated body, stale body-only restore or torn append refuses.
Deliberate recovery: stop all writers, preserve both files, compare against an
independently retained authoritative copy. Restore the complete matching pair only
if it is proven current. Never delete/reset the anchor or trim committed rows to
make an upload retry. A torn suffix after the pinned head may be inspected offline,
but cannot be discarded without proving no dispatch followed it; otherwise hold
for remote/manual reconciliation. No automatic torn-line repair or migration is provided.
Deleting BOTH journal/head (and all local sentinels) or rolling back a matching
pair cannot be detected locally. A retained lock sentinel refuses a missing pair.
E1 must prevent these losses with its
external authoritative checkpoint. This local pair is not a multi-host database.
Default duration tolerance is 1 second to allow whole-second provider reporting;
this reporting assumption still needs a supervised private-upload check.
This does not establish OAuth consent, rights, listening or live upload acceptance.
"""
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import fcntl
import json
import math
import os
from pathlib import Path
import re
from tempfile import NamedTemporaryFile
from urllib.parse import parse_qs, urlencode, urlsplit
from zoneinfo import ZoneInfo
import unicodedata

BASE = "https://youtube.googleapis.com/youtube/v3/"
UPLOAD = "https://www.googleapis.com/upload/youtube/v3/"
STATES = {"reserved", "upload_started", "uploaded", "verified", "thumbnail_set", "caption_inserted", "refused", "stopped"}
READY = {"verified", "thumbnail_set", "caption_inserted"}


class Refused(ValueError):
    pass


class QuotaRefused(Refused):
    pass


class ClockRefused(Refused):
    pass


class TransportUnknown(Refused):
    pass


_TRANSIENT_STOPS = {"recover_existing_session_later", "retry_existing_session_later", "upload_made_no_progress"}


def _id(value):
    return isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,128}", value) is not None


def _hash(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def publication_binding(decision_path, film_path, metadata, channel_id, *, repo_root=None, now=None):
    """Derive bindings only through the canonical publication verifier; no caller-supplied PASS or callback.

    This adapter checks the verifier's identity/context contract, not legal policy. All eleven gates,
    independent reviews, freshness and package membership remain the canonical verifier's responsibility.
    """
    try:
        from . import releasegate
        verifier = getattr(releasegate, "verify_publication", None)
        if not callable(verifier):
            raise Refused("The canonical publication verifier is unavailable")
        path = Path(decision_path).resolve()
        before = path.read_bytes()
        doc = json.loads(before)
        canonical_sha = doc.get("decision_sha256") if isinstance(doc, dict) else None
        if not _hash(canonical_sha) or canonical_sha != sha256(
                _canonical({k: v for k, v in doc.items() if k != "decision_sha256"}).encode()).hexdigest():
            raise Refused("A canonical release decision hash is required")
        instant = _clock(now() if callable(now) else now) if now is not None else None
        result = verifier(path, Path(film_path).resolve(), metadata, channel_id=channel_id,
                          platform="youtube", repo_root=repo_root, now=instant)
        publication = result.get("publication") if isinstance(result, dict) else None
        if (not isinstance(result, dict) or result.get("ok") is not True or result.get("verdict") != "PASS"
                or result.get("film_sha256") != _hash_file(film_path) or not isinstance(publication, dict)):
            raise Refused("A current canonical PASS for the exact publication package is required")
        if (not _hash(publication.get("package_sha256"))
                or publication.get("metadata_sha256") != sha256(_canonical(metadata).encode()).hexdigest()
                or publication.get("channel_id") != channel_id or publication.get("platform") != "youtube"):
            raise Refused("Publication package, exact metadata and destination bindings are required")
        artifacts = publication.get("artifacts")
        if not isinstance(artifacts, dict) or any(
                not isinstance(artifacts.get(role), dict) or not _hash(artifacts[role].get("sha256"))
                or not isinstance(artifacts[role].get("path"), str) or not artifacts[role]["path"]
                for role in ("video", "audio", "captions", "thumbnail", "title", "description")):
            raise Refused("All six reviewed publication artifact bindings are required")
        if path.read_bytes() != before:
            raise Refused("Release decision changed during publication verification")
        # JSON round-trip prevents a caller or verifier retaining mutable references into a Plan.
        return json.loads(_canonical({"decision_path": str(path),
                    "repo_root": str(Path(repo_root).resolve()) if repo_root is not None else None,
                    "decision_sha256": canonical_sha, "decision_file_sha256": sha256(before).hexdigest(),
                    "publication": publication}))
    except Refused:
        raise
    except Exception:
        raise Refused("Publication eligibility could not be established") from None


def _hash_file(path):
    value = sha256()
    with open(path, "rb") as stream:
        while block := stream.read(1024 * 1024):
            value.update(block)
    return value.hexdigest()


def _publication(release, now=None):
    expected = release.get("publication")
    if not isinstance(expected, dict):
        raise Refused("A canonical publication binding is required; supplied acceptance is not clearance")
    try:
        current = publication_binding(expected["decision_path"], release["film_path"], release["metadata"],
                                      release["channel_id"], repo_root=expected["repo_root"], now=now)
        if _canonical(expected) != _canonical(current):
            raise Refused("Publication evidence, package or destination changed; rebuild the release")
        return current
    except Refused:
        raise
    except Exception:
        raise Refused("A complete current publication binding is required") from None


def _current_publication(p, now=None):
    if not isinstance(p, Plan):
        raise Refused("A validated publication plan is required")
    return _publication({"publication": p.publication, "film_path": p.film_path,
                         "metadata": p.metadata, "channel_id": p.channel_id}, now)


def _publication_guard(p):
    """Operation-local cheap checkpoints; the canonical gate owns evidence/deadline semantics."""
    try:
        from . import releasegate
        factory = getattr(releasegate, "publication_guard", None)
        if not callable(factory):
            raise Refused("The canonical publication revocation guard is unavailable")
        checkpoint = factory(p.publication["decision_path"], Path(p.film_path), p.metadata,
                             p.channel_id, "youtube")
        if not callable(checkpoint):
            raise Refused("A canonical publication checkpoint is required")
        def checked():
            try:
                if checkpoint() is False:
                    raise ValueError()
            except Exception:
                raise Refused("Publication evidence changed or expired; reconcile before continuing") from None
        checked()
        return checked
    except Refused:
        raise
    except Exception:
        raise Refused("Publication revocation protection could not be established") from None


def _clock(now):
    if not isinstance(now, datetime) or now.tzinfo is None:
        raise ClockRefused("An aware injected clock is required")
    return now.astimezone(timezone.utc)


class _Media:
    def __init__(self, path, file, signature):
        self.path, self.file, self.signature = path, file, signature

    def check(self):
        try:
            if (_signature(os.fstat(self.file.fileno())) != self.signature or
                    _signature(self.path.stat()) != self.signature):
                raise Refused("Accepted media changed during the operation")
        except OSError:
            raise Refused("Accepted media unavailable during the operation") from None

    def read(self, offset, length):
        self.check()
        self.file.seek(offset)
        raw = self.file.read(length)
        self.check()
        if len(raw) != length:
            raise Refused("Accepted media bytes unavailable")
        return raw


def _signature(st):
    return st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns


@contextmanager
def _media(path, digest, maximum):
    try:
        p = Path(path)
        with p.open("rb") as f:
            st = os.fstat(f.fileno())
            media = _Media(p, f, _signature(st))
            actual = sha256()
            while block := f.read(1024 * 1024):
                actual.update(block)
            media.check()
            if not _hash(digest) or actual.hexdigest() != digest or not 0 < st.st_size <= maximum:
                raise Refused("Media hash or size differs from the accepted record")
            yield media
    except (OSError, TypeError, ValueError) as exc:
        if isinstance(exc, Refused):
            raise
        raise Refused("Media could not be verified") from None


def _file(path, digest, maximum):
    with _media(path, digest, maximum) as media:
        return media.path, media.signature[2]


@dataclass(frozen=True)
class Plan:
    release_key: str
    fingerprint: str
    channel_id: str
    film_path: str
    film_sha256: str
    contract_sha256: str
    acceptance_verdict: str
    size: int
    metadata_json: str
    duration_seconds: float
    duration_tolerance: float
    calls: tuple
    publication_json: str

    @property
    def metadata(self):
        return json.loads(self.metadata_json)

    @property
    def publication(self):
        return json.loads(self.publication_json)


def plan(release, *, now=None):
    """Validate accepted bytes and explicit metadata, without contacting any service."""
    return _plan(release, now=now)


def _plan(release, verified_file=None, now=None):
    if not isinstance(release, dict):
        raise Refused("A release record is required")
    accept, meta = release.get("acceptance"), release.get("metadata")
    digest, channel = release.get("film_sha256"), release.get("channel_id")
    if (not isinstance(accept, dict) or accept.get("verdict") != "ACCEPTED" or
            not _hash(accept.get("contract_sha256")) or accept.get("film_sha256") != digest or not _id(channel)):
        raise Refused("An accepted film bound to a frozen contract is required")
    p, size = verified_file if verified_file is not None else _file(release.get("film_path"), digest, 256 * 1024**3)
    keys = {"title", "description", "categoryId", "defaultLanguage", "tags", "containsSyntheticMedia", "selfDeclaredMadeForKids", "privacyStatus"}
    if not isinstance(meta, dict) or set(meta) != keys or meta.get("privacyStatus") != "private":
        raise Refused("Only explicit private upload metadata is supported")
    for name, limit in (("title", 100), ("description", 5000)):
        v = meta[name]
        if not isinstance(v, str) or not v.strip() or v != unicodedata.normalize("NFC", v.strip()) or len(v) > limit or "<" in v or ">" in v:
            raise Refused("Invalid title or description")
    if (type(meta["containsSyntheticMedia"]) is not bool or meta["selfDeclaredMadeForKids"] is not False or
            not isinstance(meta["categoryId"], str) or not re.fullmatch(r"[0-9]+", meta["categoryId"]) or
            not isinstance(meta["defaultLanguage"], str) or not re.fullmatch(r"[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8})*", meta["defaultLanguage"])):
        raise Refused("Explicit disclosure, adult audience, category and language are required")
    tags = meta["tags"]
    if (not isinstance(tags, list) or not tags or any(not isinstance(t, str) or not t.strip() or t != unicodedata.normalize("NFC", t.strip()) or len(t) > 100 for t in tags) or
            len(set(tags)) != len(tags) or sum(len(t) + (2 if " " in t else 0) for t in tags) + len(tags) - 1 > 500):
        raise Refused("Invalid video tags")
    duration, tolerance = release.get("duration_seconds"), release.get("duration_tolerance", 1.0)
    if any(type(v) not in (int, float) or not math.isfinite(v) or v <= 0 for v in (duration, tolerance)) or tolerance > 2:
        raise Refused("Finite duration and a tolerance at most two seconds are required")
    duration, tolerance = float(duration), float(tolerance)
    publication = _publication(release, now)
    key = sha256((channel + ":" + digest).encode()).hexdigest()
    fingerprint = sha256(_canonical({"metadata": meta, "duration": duration, "tolerance": tolerance,
                                    "contract": accept["contract_sha256"], "publication": publication}).encode()).hexdigest()
    return Plan(key, fingerprint, channel, str(p), digest, accept["contract_sha256"], "ACCEPTED", size,
                _canonical(meta), duration, tolerance,
                (("channels.list", "general", 1), ("videos.insert", "video_uploads", 1), ("videos.list", "general", 1)),
                _canonical(publication))


class _Journal:
    def __init__(self, path, now):
        self.path, self.clock = Path(path), now
        _clock(now() if callable(now) else now)
        self.rows = []
        self.publication_checkpoint = None

    def check_publication(self):
        if not callable(self.publication_checkpoint):
            raise Refused("A current operation-local publication checkpoint is required")
        self.publication_checkpoint()

    @property
    def now(self):
        return _clock(self.clock() if callable(self.clock) else self.clock)

    @contextmanager
    def locked(self, *, readonly=False):
        lockpath = Path(str(self.path) + ".lock")
        try:
            with ExitStack() as files:
                if readonly:
                    if not self.path.is_file() or not lockpath.exists():
                        raise Refused("No existing upload journal to reconcile")
                    lock, existed = files.enter_context(lockpath.open("r")), True
                else:
                    self.path.parent.mkdir(parents=True, exist_ok=True)
                    try:
                        lock, existed = files.enter_context(lockpath.open("r+")), True
                    except FileNotFoundError:
                        # Publish a locked inode atomically. O_CREAT then flock
                        # exposes an unlocked sentinel before the creator reads
                        # the new journal; a competing first writer can acquire
                        # it first and incorrectly diagnose a deleted journal.
                        candidate = files.enter_context(NamedTemporaryFile(
                            mode="a+", prefix=lockpath.name + ".init-", dir=lockpath.parent))
                        fcntl.flock(candidate, fcntl.LOCK_EX)
                        try:
                            os.link(candidate.name, lockpath)
                        except FileExistsError:
                            lock, existed = files.enter_context(lockpath.open("r+")), True
                        else:
                            lock, existed = candidate, False
                fcntl.flock(lock, fcntl.LOCK_SH if readonly else fcntl.LOCK_EX)
                self._read(readonly=readonly, existed=existed)
                yield self
        except OSError:
            raise Refused("Private upload journal unavailable") from None

    def _read(self, *, readonly=False, existed=False):
        anchor = self.path.with_name(self.path.name + ".anchor")
        pending = anchor.with_name(anchor.name + ".pending")
        head = _read_head(anchor) if anchor.exists() else None
        intended = None
        if pending.exists():
            try:
                intended = json.loads(pending.read_text())
                if (set(intended) != {"schema", "base", "next"} or
                        intended["schema"] != "eav.youtube-release/pending-1"):
                    raise ValueError()
                if intended["base"] is not None:
                    _validate_head(intended["base"])
                _validate_head(intended["next"])
                if intended["next"]["seq"] != (intended["base"]["seq"] if intended["base"] else 0) + 1:
                    raise ValueError()
            except (ValueError, KeyError, TypeError):
                raise Refused("Invalid pending upload head") from None
        if not self.path.exists() and head is not None:
            raise Refused("Upload journal is missing")
        if not self.path.exists() and intended is None and (head is not None or existed):
            raise Refused("Upload journal is missing; retained sentinel forbids restarting")
        if self.path.exists() and head is None and intended is None:
            raise Refused("Upload head is missing")
        self.rows = []
        calls, phases, latest = {}, {}, {}
        previous = "0" * 64
        try:
            lines = self.path.read_text().splitlines() if self.path.exists() else []
            for seq, line in enumerate(lines, 1):
                row = json.loads(line)
                if (row["schema"] != "eav.youtube-release/1" or type(row["seq"]) is not int or row["seq"] != seq or
                        row["prev"] != previous or row["state"] not in STATES or not _hash(row["release_key"]) or
                        not _hash(row["fingerprint"]) or ("video_id" in row and not _id(row["video_id"]))):
                    raise ValueError()
                if line != _canonical(row):
                    raise ValueError()
                q = row.get("quota")
                if not isinstance(q, dict):
                    raise ValueError()
                if q:
                    if (q.get("bucket") not in {"general", "video_uploads"} or
                            type(q.get("units")) is not int or q["units"] < 0 or
                            type(q.get("call_id")) is not int or not isinstance(q.get("day"), str) or
                            not re.fullmatch(r"\d{4}-\d{2}-\d{2}", q["day"])):
                        raise ValueError()
                    cid = q["call_id"]
                    if row.get("event") == "quota_reserved":
                        if cid in calls or cid != seq:
                            raise ValueError()
                        calls[cid] = [q, False]
                    elif row.get("event") == "quota_settled":
                        if cid not in calls or calls[cid] != [q, False]:
                            raise ValueError()
                        calls[cid][1] = True
                    else:
                        raise ValueError()
                before = phases.get(row["release_key"])
                transitions = {
                    None: {"reserved"},
                    "reserved": {"reserved", "upload_started", "refused", "stopped"},
                    "upload_started": {"upload_started", "uploaded", "refused", "stopped", "reserved"},
                    "uploaded": {"uploaded", "verified", "refused", "stopped"},
                    "verified": READY | {"uploaded", "refused", "stopped"},
                    "thumbnail_set": READY | {"uploaded", "refused", "stopped"},
                    "caption_inserted": READY | {"uploaded", "refused", "stopped"},
                    "refused": {"refused", "uploaded", "reserved"}, "stopped": {"stopped", "uploaded", "upload_started"}}
                if row["state"] not in transitions.get(before, set()):
                    raise ValueError()
                old = latest.get(row["release_key"])
                if old and row["fingerprint"] != old["fingerprint"] and not _safe_insert_retry(old):
                    raise ValueError()
                if old and row["state"] == "reserved" and before == "refused" and not _safe_insert_retry(old):
                    raise ValueError()
                if before == "upload_started" and row["state"] == "reserved" and not (
                        row.get("detail") == "session_definitely_refused" and _safe_insert_retry(row)):
                    raise ValueError()
                if before == "stopped" and row["state"] == "upload_started" and not (
                        old.get("detail") in _TRANSIENT_STOPS and row.get("detail") == "operator_resume_existing_session" and
                        row.get("operator_retry") is True and row.get("failures") == 0 and
                        row.get("insert_attempts") == old.get("insert_attempts") and row.get("insert_retry_safe") is False):
                    raise ValueError()
                phases[row["release_key"]] = row["state"]
                latest[row["release_key"]] = row
                if "disclosure" in row:
                    d = row["disclosure"]
                    if (not isinstance(d, dict) or set(d) != {"sent", "echoed_on_insert", "verified_by_read"} or
                            type(d["sent"]) is not bool or d["echoed_on_insert"] is not d["sent"] or
                            d["verified_by_read"] is not False):
                        raise ValueError()
                dt = datetime.fromisoformat(row["at"])
                if dt.tzinfo is None or dt.utcoffset() != timedelta(0) or (self.rows and dt < datetime.fromisoformat(self.rows[-1]["at"])):
                    raise ValueError()
                previous = sha256(line.encode()).hexdigest()
                self.rows.append(row)
            actual = {"schema": "eav.youtube-release/2", "seq": len(self.rows), "hash": previous} if self.rows else None
            if intended is None:
                if actual != head:
                    raise ValueError()
            else:
                # The one admissible forward recovery was durably announced before append.
                base, target = intended["base"], intended["next"]
                if head == base and actual == target:
                    if self.rows[-1]["prev"] != (base["hash"] if base else "0" * 64):
                        raise ValueError()
                    if not readonly:
                        _atomic_json(anchor, target)
                elif not ((head == base and actual == base) or (head == target and actual == target)):
                    raise ValueError()
                if not readonly:
                    pending.unlink()
                    _sync_directory(self.path.parent)
        except (ValueError, KeyError, TypeError):
            raise Refused("Corrupt or unordered upload journal") from None

    def current(self, p):
        mine = [r for r in self.rows if r["release_key"] == p.release_key]
        if mine and mine[-1]["fingerprint"] != p.fingerprint and not _safe_insert_retry(mine[-1]):
            raise Refused("Existing upload metadata differs; no second insert")
        return dict(mine[-1]) if mine else None

    def add(self, p, state, detail, **fields):
        old = self.current(p) or {}
        if self.rows and self.now < datetime.fromisoformat(self.rows[-1]["at"]):
            raise ClockRefused("Clock precedes the upload journal")
        row = {k: old[k] for k in ("video_id", "offset", "disclosure", "failures", "not_before", "insert_attempts", "insert_retry_safe") if k in old}
        row.update(schema="eav.youtube-release/1", seq=len(self.rows) + 1,
                   prev=sha256(_canonical(self.rows[-1]).encode()).hexdigest() if self.rows else "0" * 64,
                   at=self.now.isoformat(), release_key=p.release_key, fingerprint=p.fingerprint,
                   state=state, detail=detail, quota={})
        row.update(fields)
        if state not in STATES or ("video_id" in row and not _id(row["video_id"])):
            raise Refused("Invalid upload transition")
        anchor = self.path.with_name(self.path.name + ".anchor")
        line = _canonical(row)
        head = {"schema": "eav.youtube-release/2", "seq": row["seq"], "hash": sha256(line.encode()).hexdigest()}
        base = _read_head(anchor) if anchor.exists() else None
        pending = anchor.with_name(anchor.name + ".pending")
        _atomic_json(pending, {"schema": "eav.youtube-release/pending-1", "base": base, "next": head})
        created = not self.path.exists()
        with os.fdopen(os.open(self.path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600), "a") as f:
            f.write(line + "\n"); f.flush(); os.fsync(f.fileno())
        if created:
            _sync_directory(self.path.parent)
        _atomic_json(anchor, head)
        pending.unlink()
        _sync_directory(self.path.parent)
        self.rows.append(row)
        return _result(row)

    def ensure(self, costs, limits):
        day = self.now.astimezone(ZoneInfo("America/Los_Angeles")).date().isoformat()
        if not isinstance(limits, dict):
            raise Refused("Per-bucket daily quota limits are required")
        for bucket, required in costs.items():
            if type(limits.get(bucket)) is not int or limits[bucket] < 0:
                raise Refused("A daily quota limit for this bucket is required")
            used = sum(r["quota"]["units"] for r in self.rows if r.get("event") == "quota_reserved" and
                       r["quota"]["bucket"] == bucket and r["quota"]["day"] == day)
            if used + required > limits[bucket]:
                raise QuotaRefused("Daily quota bucket would be exceeded")

    def call(self, p, transport, auth, method, url, body, headers, bucket, cost, limits):
        self.check_publication()  # cheap stat/deadline checks, never a full master hash per chunk
        if (not isinstance(limits, dict) or type(limits.get(bucket)) is not int or limits[bucket] < 0):
            raise Refused("A daily quota limit for this bucket is required")
        day = self.now.astimezone(ZoneInfo("America/Los_Angeles")).date().isoformat()
        spent = sum(r["quota"]["units"] for r in self.rows if r.get("event") == "quota_reserved" and
                    r["quota"]["bucket"] == bucket and r["quota"]["day"] == day)
        if spent + cost > limits[bucket]:
            raise QuotaRefused("Daily quota bucket would be exceeded")
        state = (self.current(p) or {}).get("state", "reserved")
        q = {"day": day, "bucket": bucket, "units": cost, "call_id": len(self.rows) + 1}
        self.add(p, state, "call_reserved", quota=q, event="quota_reserved")
        try:
            h = auth()
            if not isinstance(h, dict) or not all(isinstance(k, str) and isinstance(v, str) for k, v in h.items()):
                raise ValueError()
            h = dict(h); h.update(headers)
        except Exception:
            raise TransportUnknown("Transport outcome unknown; reconcile the existing operation") from None
        self.check_publication()  # auth lookup may have waited or changed current control evidence
        try:
            answer = transport(method, url, h, body)
            status, response_headers, data = answer
            if type(status) is not int or not 100 <= status <= 599 or not isinstance(response_headers, dict):
                raise ValueError()
        except Exception:
            # Check revocation even after an uncertain send. Its reservation stays held either way.
            self.check_publication()
            raise TransportUnknown("Transport outcome unknown; reconcile the existing operation") from None
        self.add(p, state, "call_settled", quota=q, event="quota_settled")
        self.check_publication()  # retain the known call receipt, but forbid any subsequent effect on drift
        return status, {str(k).lower(): v for k, v in response_headers.items()}, data


def _result(row):
    # Do not return an internal/raw transport object or upload-session address.
    result = {k: row[k] for k in ("release_key", "state", "at", "video_id", "offset", "disclosure", "not_before") if k in row}
    if row["state"] in {"refused", "stopped"}:
        result["action_required"] = row["detail"]
    return result


def _json(data):
    try:
        value = json.loads(data) if isinstance(data, (str, bytes)) else data
        if not isinstance(value, dict):
            raise ValueError()
        return value
    except (ValueError, TypeError):
        raise Refused("Malformed provider JSON") from None


def _session(value):
    if not isinstance(value, str):
        raise Refused("Upload session unavailable; manual recovery required")
    u = urlsplit(value)
    if (u.scheme != "https" or u.hostname not in {"www.googleapis.com", "youtube.googleapis.com"} or
            u.username or u.password or u.port not in (None, 443) or u.fragment or
            u.path != "/upload/youtube/v3/videos" or len(parse_qs(u.query).get("upload_id", [])) != 1):
        raise Refused("Unexpected upload-session destination")
    return value


def _duration(value):
    if not isinstance(value, str):
        raise Refused("Remote duration missing")
    m = re.fullmatch(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+(?:\.\d+)?)S)?", value)
    if not m or not any(m.groups()):
        raise Refused("Remote duration malformed")
    return sum(float(v or 0) * multiplier for v, multiplier in zip(m.groups(), (3600, 60, 1)))


@contextmanager
def _accepted_bytes(p, now=None):
    if not isinstance(p, Plan):
        raise Refused("A validated plan is required")
    with _media(p.film_path, p.film_sha256, 256 * 1024**3) as media:
        checked = _plan({"film_path": p.film_path, "film_sha256": p.film_sha256, "channel_id": p.channel_id,
                        "acceptance": {"verdict": p.acceptance_verdict, "contract_sha256": p.contract_sha256,
                                       "film_sha256": p.film_sha256}, "metadata": p.metadata,
                        "duration_seconds": p.duration_seconds, "duration_tolerance": p.duration_tolerance,
                        "publication": p.publication}, (media.path, media.signature[2]), now=now)
        if checked != p:
            raise Refused("Plan differs from the accepted film record")
        yield media


def _sync_directory(path):
    fd = os.open(path, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _validate_head(head):
    if (not isinstance(head, dict) or set(head) != {"schema", "seq", "hash"} or
            head["schema"] != "eav.youtube-release/2" or type(head["seq"]) is not int or
            head["seq"] < 1 or not _hash(head["hash"])):
        raise ValueError()


def _read_head(path):
    try:
        head = json.loads(path.read_text())
        _validate_head(head)
        return head
    except (ValueError, KeyError, TypeError):
        raise Refused("Invalid upload head; manual reconciliation required") from None


def _atomic_json(path, value):
    staging = path.with_name(path.name + ".staging")
    with os.fdopen(os.open(staging, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
        f.write(_canonical(value)); f.flush(); os.fsync(f.fileno())
    os.replace(staging, path)
    _sync_directory(path.parent)


def _safe_insert_retry(row):
    return (row.get("insert_retry_safe") is True and not row.get("video_id") and
            row.get("insert_attempts", 0) < 3 and row["state"] in {"reserved", "refused"})


def _definitely_refused(code):
    # No bytes were sent on session initiation. Unknown/timeouts/5xx are NOT retried.
    return code in {400, 401, 403, 404, 405, 411, 413, 415, 422, 429}


def _uploaded(j, p, data):
    item = _json(data)
    snippet, status = item.get("snippet"), item.get("status")
    vid = item.get("id")
    if not _id(vid) or not isinstance(snippet, dict) or not isinstance(status, dict):
        raise Refused("Incomplete upload response; recover the existing session")
    if snippet.get("channelId") != p.channel_id or status.get("privacyStatus") != "private":
        return j.add(p, "refused", "inspect_remote_channel_or_privacy", video_id=vid)
    sent = p.metadata["containsSyntheticMedia"]
    echo = status.get("containsSyntheticMedia")
    if type(echo) is not bool or echo != sent:
        return j.add(p, "refused", "inspect_disclosure_in_studio", video_id=vid)
    return j.add(p, "uploaded", "upload_receipt", video_id=vid,
                 disclosure={"sent": sent, "echoed_on_insert": echo, "verified_by_read": False})


def _verify(j, p, transport, auth, limits):
    row = j.current(p)
    if not row or not _id(row.get("video_id")) or not isinstance(row.get("disclosure"), dict):
        raise Refused("No bound upload and disclosure write receipt")
    j.add(p, "uploaded", "verification_pending")
    code, _, data = j.call(p, transport, auth, "GET", BASE + "videos?" + urlencode({
        "part": "snippet,status,contentDetails,processingDetails", "id": row["video_id"]}), None, {}, "general", 1, limits)
    if code != 200:
        return j.add(p, "stopped", "inspect_remote_video")
    body = _json(data); items = body.get("items")
    if not isinstance(items, list) or len(items) != 1 or not isinstance(items[0], dict):
        return j.add(p, "refused", "inspect_remote_video")
    v = items[0]; s, status, content, processing = (v.get(k) for k in ("snippet", "status", "contentDetails", "processingDetails"))
    if not all(isinstance(x, dict) for x in (s, status, processing)):
        return j.add(p, "refused", "inspect_incomplete_remote_metadata")
    m = p.metadata
    matches = (v.get("id") == row["video_id"] and s.get("channelId") == p.channel_id and
               status.get("privacyStatus") == "private" and status.get("selfDeclaredMadeForKids") is False and
               all(s.get(k) == m[k] for k in ("title", "description", "categoryId", "defaultLanguage", "tags")))
    if not matches:
        return j.add(p, "refused", "inspect_remote_metadata_or_privacy")
    if status.get("uploadStatus") not in {"uploaded", "processed", "failed", "rejected", "deleted"} or processing.get("processingStatus") not in {"processing", "succeeded", "failed", "terminated"}:
        return j.add(p, "refused", "inspect_incomplete_processing")
    if status.get("uploadStatus") in {"failed", "rejected", "deleted"} or processing.get("processingStatus") in {"failed", "terminated"}:
        return j.add(p, "refused", "inspect_failed_processing")
    if status.get("uploadStatus") != "processed" or processing.get("processingStatus") != "succeeded":
        return j.add(p, "uploaded", "processing_pending")
    try:
        duration = _duration(content.get("duration") if isinstance(content, dict) else None)
    except Refused:
        return j.add(p, "refused", "inspect_remote_duration")
    if abs(duration - p.duration_seconds) > p.duration_tolerance:
        return j.add(p, "refused", "inspect_remote_duration")
    _current_publication(p, now=j.now)
    return j.add(p, "verified", "remote_private_verified")


def _chunk_bounds(chunk_size, max_chunks):
    if type(chunk_size) is not int or chunk_size < 256 * 1024 or chunk_size % (256 * 1024):
        raise Refused("Chunk size must be a multiple of 256 KiB")
    if type(max_chunks) is not int or not 1 <= max_chunks <= 64:
        raise Refused("At most 64 chunks per invocation")


def _transfer(j, p, media, transport, auth, limits, chunk_size, max_chunks, check_first):
    _chunk_bounds(chunk_size, max_chunks)
    try:
        uri = _session(transport.load_session(p.release_key))
    except Exception:
        return j.add(p, "stopped", "recover_upload_session")
    row = j.current(p)
    if row.get("not_before") and j.now < datetime.fromisoformat(row["not_before"]):
        raise Refused("Retry is not due")
    offset = row.get("offset", 0)
    if type(offset) is not int or not 0 <= offset < p.size:
        raise Refused("Invalid upload offset")
    for _ in range(max_chunks):
        if check_first:
            payload = b""; extra = {"Content-Length": "0", "Content-Range": f"bytes */{p.size}"}
            upper = p.size
        else:
            payload = media.read(offset, min(chunk_size, p.size - offset))
            if not payload:
                raise Refused("Accepted film bytes unavailable")
            upper = offset + len(payload)
            extra = {"Content-Length": str(len(payload)), "Content-Type": "video/mp4",
                     "Content-Range": f"bytes {offset}-{upper - 1}/{p.size}"}
        media.check()
        # The Data API insert reservation covers this same resumable operation.
        try:
            code, headers, data = j.call(p, transport, auth, "PUT", uri, payload, extra, "video_uploads", 0, limits)
        except TransportUnknown:
            failures = (j.current(p) or {}).get("failures", 0) + 1
            return j.add(p, "stopped" if failures >= 3 else "upload_started", "recover_existing_session_later",
                         failures=failures, not_before=(j.now + timedelta(seconds=2 ** (failures - 1))).isoformat())
        if code in (200, 201):
            result = _uploaded(j, p, data)
            return _verify(j, p, transport, auth, limits) if result["state"] == "uploaded" else result
        if code in (500, 502, 503, 504):
            failures = (j.current(p) or {}).get("failures", 0) + 1
            delay = headers.get("retry-after", str(2 ** (failures - 1)))
            if not isinstance(delay, str) or not delay.isdigit() or not 0 <= int(delay) <= 3600:
                return j.add(p, "stopped", "inspect_retry_after", failures=failures)
            state = "stopped" if failures >= 3 else "upload_started"
            return j.add(p, state, "retry_existing_session_later", failures=failures,
                         not_before=(j.now + timedelta(seconds=int(delay))).isoformat())
        if code != 308:
            return j.add(p, "stopped", "recover_existing_session_without_reinsert")
        value = headers.get("range")
        match = re.fullmatch(r"bytes=0-(\d+)", value) if isinstance(value, str) else None
        ack = int(match.group(1)) + 1 if match else (0 if value is None else -1)
        if not offset <= ack <= upper or ack >= p.size:
            return j.add(p, "stopped", "inspect_upload_range")
        failures = 0 if ack > offset else (j.current(p) or {}).get("failures", 0) + (not check_first)
        if failures >= 3:
            return j.add(p, "stopped", "upload_made_no_progress", failures=failures)
        offset = ack; check_first = False
        j.add(p, "upload_started", "chunk_acknowledged", offset=offset, failures=failures)
        if headers.get("retry-after") is not None:
            delay = headers["retry-after"]
            if not isinstance(delay, str) or not delay.isdigit() or int(delay) > 3600:
                return j.add(p, "stopped", "inspect_retry_after")
            return j.add(p, "upload_started", "retry_existing_session_later",
                         not_before=(j.now + timedelta(seconds=int(delay))).isoformat())
    return _result(j.current(p)) | {"action_required": "resume_existing_session"}


def _start(j, p, media, transport, auth, quota_limit, chunk_size, max_chunks):
    existing = j.current(p)
    if existing and not _safe_insert_retry(existing):
        return _result(existing)
    j.ensure({"general": 2, "video_uploads": 1}, quota_limit)
    j.add(p, "reserved", "preflight_pending", insert_retry_safe=True,
          insert_attempts=(existing or {}).get("insert_attempts", 0))
    code, _, data = j.call(p, transport, auth, "GET", BASE + "channels?part=id&mine=true", None, {}, "general", 1, quota_limit)
    if code != 200 or not isinstance(_json(data).get("items"), list) or len(_json(data)["items"]) != 1 or not isinstance(_json(data)["items"][0], dict) or _json(data)["items"][0].get("id") != p.channel_id:
        return j.add(p, "refused", "inspect_authenticated_channel")
    media.check()
    body = {"snippet": {k: p.metadata[k] for k in ("title", "description", "categoryId", "defaultLanguage", "tags")},
            "status": {k: p.metadata[k] for k in ("privacyStatus", "selfDeclaredMadeForKids", "containsSyntheticMedia")}}
    attempts = (j.current(p) or {}).get("insert_attempts", 0) + 1
    j.add(p, "upload_started", "insert_intent", offset=0, failures=0,
          insert_retry_safe=False, insert_attempts=attempts)
    code, headers, _ = j.call(p, transport, auth, "POST", UPLOAD + "videos?uploadType=resumable&part=snippet,status&notifySubscribers=false",
                              _canonical(body).encode(), {"Content-Type": "application/json; charset=UTF-8",
                              "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(p.size)}, "video_uploads", 1, quota_limit)
    if _definitely_refused(code):
        return j.add(p, "reserved" if attempts < 3 else "stopped", "session_definitely_refused",
                     insert_retry_safe=attempts < 3)
    if code != 200:
        return j.add(p, "stopped", "recover_insert_without_reinsert")
    try:
        uri = _session(headers.get("location"))
        transport.store_session(p.release_key, uri)
    except Exception:
        return j.add(p, "stopped", "recover_upload_session")
    return _transfer(j, p, media, transport, auth, quota_limit, chunk_size, max_chunks, False)


def execute(p, ledger_path, transport, auth, *, now, quota_limit, chunk_size=8 * 1024**2, max_chunks=32):
    _chunk_bounds(chunk_size, max_chunks)
    with _accepted_bytes(p, now) as media, _Journal(ledger_path, now).locked() as j:
        _current_publication(p, now=j.now)
        j.publication_checkpoint = _publication_guard(p)
        return _start(j, p, media, transport, auth, quota_limit, chunk_size, max_chunks)


def resume(ledger_path, release_key, transport, auth, *, expected, now, quota_limit, chunk_size=8 * 1024**2, max_chunks=32, operator_retry=False):
    """Explicit operator_retry restarts one bounded batch on the SAME transiently stopped session.

    It never creates a new session, ignores no Retry-After, and cannot override a
    privacy, metadata, range, journal, missing-session or definite-refusal hold.
    """
    if type(operator_retry) is not bool:
        raise Refused("An explicit boolean operator retry decision is required")
    p = expected
    if release_key != p.release_key:
        raise Refused("Release identity differs")
    _chunk_bounds(chunk_size, max_chunks)
    with _accepted_bytes(p, now) as media, _Journal(ledger_path, now).locked() as j:
        _current_publication(p, now=j.now)
        j.publication_checkpoint = _publication_guard(p)
        row = j.current(p)
        if not row:
            raise Refused("No existing operation to resume")
        if row["state"] == "stopped" and operator_retry:
            if row.get("detail") not in _TRANSIENT_STOPS or row.get("insert_retry_safe") is not False:
                raise Refused("This hold requires manual reconciliation, not an operator retry")
            if row.get("not_before") and j.now < datetime.fromisoformat(row["not_before"]):
                raise Refused("Retry is not due")
            try:
                _session(transport.load_session(p.release_key))
            except Exception:
                raise Refused("Existing secure session required; no reinsert") from None
            j.add(p, "upload_started", "operator_resume_existing_session", failures=0, not_before=None,
                  operator_retry=True)
            return _transfer(j, p, media, transport, auth, quota_limit, chunk_size, max_chunks, True)
        if _safe_insert_retry(row):
            return _start(j, p, media, transport, auth, quota_limit, chunk_size, max_chunks)
        if row.get("video_id") and row["state"] in {"uploaded"} | READY:
            return _verify(j, p, transport, auth, quota_limit)
        if row["state"] != "upload_started":
            return _result(row)
        return _transfer(j, p, media, transport, auth, quota_limit, chunk_size, max_chunks, True)


def verify(video_id, expected, transport, auth, *, ledger_path, now, quota_limit):
    with _accepted_bytes(expected, now), _Journal(ledger_path, now).locked() as j:
        _current_publication(expected, now=j.now)
        j.publication_checkpoint = _publication_guard(expected)
        row = j.current(expected)
        if not row or row.get("video_id") != video_id:
            raise Refused("No bound video identity")
        return _verify(j, expected, transport, auth, quota_limit)


def _attachment(p, ledger_path, path, digest, transport, auth, now, limits, kind, language=None, name=None, review_sha256=None):
    with _accepted_bytes(p, now):
        pass
    binding = _current_publication(p, now)
    reviewed = binding["publication"]["artifacts"]["captions" if kind == "caption" else "thumbnail"]
    if reviewed["sha256"] != digest:
        raise Refused("Attachment is not the independently reviewed publication artifact")
    if kind == "caption" and ((reviewed.get("language") is not None and reviewed["language"] != language)
            or (reviewed.get("format") is not None and
                (reviewed["format"] not in ("srt", "vtt") or Path(path).suffix.lower() != "." + reviewed["format"]))):
        raise Refused("Caption language or format differs from the reviewed artifact")
    if review_sha256 is not None and not _hash(review_sha256):
        raise Refused("Invalid caption review hash")
    maximum = (20 if kind == "caption" else 50) * 1024**2
    with _media(path, digest, maximum) as media:
        raw = media.read(0, media.signature[2])
    if kind == "caption":
        if (not isinstance(language, str) or not re.fullmatch(r"[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8})*", language) or
                not isinstance(name, str) or not name.strip() or len(name.encode()) > 150 or b"-->" not in raw):
            raise Refused("A named timed caption track is required")
    else:
        if not (raw.startswith(b"\x89PNG\r\n\x1a\n") or raw.startswith(b"\xff\xd8\xff")):
            raise Refused("A PNG or JPEG thumbnail is required")
        if reviewed.get("mime") is not None and reviewed["mime"] != (
                "image/png" if raw.startswith(b"\x89PNG") else "image/jpeg"):
            raise Refused("Thumbnail format differs from the reviewed artifact")
    effect = sha256(_canonical([kind, language, name]).encode()).hexdigest()
    with _Journal(ledger_path, now).locked() as j:
        _current_publication(p, now=j.now)
        j.publication_checkpoint = _publication_guard(p)
        row = j.current(p)
        prior = [r for r in j.rows if r["release_key"] == p.release_key and r.get("effect") == effect]
        if prior:
            if any(r.get("effect_digest") != digest for r in prior):
                raise Refused("An attachment with different bytes already exists for this step")
            last = prior[-1]
            if (last.get("event") != "effect_failed" or last.get("retry_safe") is not True or
                    sum(r.get("event") == "effect_started" for r in prior) >= 3):
                return _result(row) | {"effect": effect, "action_required": "inspect_existing_effect" if last.get("event") != "effect_completed" else "none"}
        if not row or row["state"] not in READY:
            raise Refused("A remotely verified private video is required")
        j.ensure({"general": 401 if kind == "caption" else 51}, limits)
        if _verify(j, p, transport, auth, limits)["state"] != "verified":
            raise Refused("Video verification failed; no attachment sent")
        vid = row["video_id"]
        j.add(p, "verified", "effect_intent", effect=effect, effect_digest=digest, event="effect_started", caption_review_sha256=review_sha256)
        if kind == "thumbnail":
            url = UPLOAD + "thumbnails/set?" + urlencode({"videoId": vid})
            data, content_type, cost = raw, "image/png" if raw.startswith(b"\x89PNG") else "image/jpeg", 50
        else:
            boundary = "eav_" + effect
            metadata = _canonical({"snippet": {"videoId": vid, "language": language, "name": name, "isDraft": False}})
            data = (f"--{boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n{metadata}\r\n--{boundary}\r\nContent-Type: application/octet-stream\r\n\r\n".encode() + raw + f"\r\n--{boundary}--\r\n".encode())
            url, content_type, cost = UPLOAD + "captions?uploadType=multipart&part=snippet", "multipart/related; boundary=" + boundary, 400
        code, _, response = j.call(p, transport, auth, "POST", url, data, {"Content-Type": content_type}, "general", cost, limits)
        if code not in (200, 201):
            result = j.add(p, "verified", "inspect_existing_effect", effect=effect, effect_digest=digest,
                           event="effect_failed", retry_safe=_definitely_refused(code))
            return result | {"action_required": "inspect_existing_effect"}
        value = _json(response)
        if kind == "caption" and (not _id(value.get("id")) or not isinstance(value.get("snippet"), dict) or
                any(value["snippet"].get(k) != v for k, v in {"videoId": vid, "language": language, "name": name}.items())):
            return j.add(p, "verified", "inspect_existing_effect", effect=effect, effect_digest=digest, event="effect_failed", retry_safe=False) | {"action_required": "inspect_existing_effect"}
        if kind == "thumbnail" and (not isinstance(value.get("items"), list) or not value["items"]):
            return j.add(p, "verified", "inspect_existing_effect", effect=effect, effect_digest=digest, event="effect_failed", retry_safe=False) | {"action_required": "inspect_existing_effect"}
        _current_publication(p, now=j.now)
        return j.add(p, "caption_inserted" if kind == "caption" else "thumbnail_set", "effect_recorded", effect=effect, effect_digest=digest, event="effect_completed")


def set_thumbnail(expected, ledger_path, image_path, transport, auth, *, sha256, now, quota_limit):
    return _attachment(expected, ledger_path, image_path, sha256, transport, auth, now, quota_limit, "thumbnail")


def insert_caption(expected, ledger_path, caption_path, transport, auth, *, sha256, language, name, now, quota_limit, review_sha256=None):
    return _attachment(expected, ledger_path, caption_path, sha256, transport, auth, now, quota_limit, "caption", language, name, review_sha256)


def reconcile(ledger_path):
    # No writes, secrets, transport or credentials. A caller still owns actual remote recovery.
    with _Journal(ledger_path, datetime.now(timezone.utc)).locked(readonly=True) as j:
        releases, settled = {}, set()
        for r in j.rows:
            releases[r["release_key"]] = _result(r)
            if r.get("event") == "quota_settled":
                settled.add(r["quota"]["call_id"])
        for key, result in releases.items():
            effects = [r for r in j.rows if r["release_key"] == key and r.get("event") == "effect_started"]
            done = {r["effect"] for r in j.rows if r["release_key"] == key and r.get("event") == "effect_completed"}
            result["pending_effects"] = sorted({r["effect"] for r in effects} - done)
        quotas = {}
        for r in j.rows:
            if r.get("event") != "quota_reserved":
                continue
            q = r["quota"]; key = q["day"] + ":" + q["bucket"]
            bucket = quotas.setdefault(key, {"reserved": 0, "settled": 0})
            bucket["settled" if q["call_id"] in settled else "reserved"] += q["units"]
        return {"releases": releases, "quota": quotas, "disclosure_limit": "Sent and echoed; not verifiable by videos.list"}
