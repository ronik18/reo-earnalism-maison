"""Offline F1 private-upload coordinator; no HTTP, credentials, CLI or publication.

The application supplies a transport and a durable, operation-scoped locked journal.
No production transport/journal is provided here. See codex-youtube-release.md.
"""
from dataclasses import asdict, dataclass
from hashlib import sha256
import json
import math
import re
from typing import ContextManager, Protocol


class Refusal(ValueError):
    """A fixed, non-secret reason; never include a provider exception/response."""


def _identity(value):
    return isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,128}", value) is not None


@dataclass(frozen=True)
class PrivateUploadPlan:
    release_id: str
    channel_id: str
    media_sha256: str
    title: str
    description: str
    category_id: str
    made_for_kids: bool
    contains_synthetic_media: bool

    def __post_init__(self):
        if not _identity(self.release_id) or not _identity(self.channel_id):
            raise Refusal("Invalid release or channel identity")
        if not isinstance(self.media_sha256, str) or not re.fullmatch(r"[0-9a-f]{64}", self.media_sha256):
            raise Refusal("A verified media SHA256 is required")
        for value, limit, empty in ((self.title, 100, False), (self.description, 5000, True)):
            if (not isinstance(value, str) or len(value) > limit or
                    (not empty and not value.strip()) or "<" in value or ">" in value):
                raise Refusal("Invalid video title or description")
        if not isinstance(self.category_id, str) or not re.fullmatch(r"[0-9]+", self.category_id):
            raise Refusal("An explicit video category is required")
        if type(self.made_for_kids) is not bool or type(self.contains_synthetic_media) is not bool:
            raise Refusal("Audience and synthetic-media decisions must be explicit booleans")

    @property
    def key(self):
        # A different release name/metadata must not reinsert the same film on the same channel.
        return sha256((self.channel_id + ":" + self.media_sha256).encode()).hexdigest()

    @property
    def fingerprint(self):
        return sha256(json.dumps(asdict(self), sort_keys=True, ensure_ascii=False).encode()).hexdigest()

    def request(self):
        # channelId is output-only: select/check OAuth's channel, do not write it into snippet.
        return {"part": "snippet,status", "notifySubscribers": False, "body": {
            "snippet": {"title": self.title, "description": self.description, "categoryId": self.category_id},
            "status": {"privacyStatus": "private", "selfDeclaredMadeForKids": self.made_for_kids,
                       "containsSyntheticMedia": self.contains_synthetic_media}}}


class Journal(Protocol):
    def locked(self, key: str) -> ContextManager: ...
    def read(self, key: str) -> dict | None: ...
    def write(self, key: str, row: dict) -> None: ...


class Transport(Protocol):
    def authenticated_channel(self, *, timeout: float) -> str: ...
    def insert_private(self, plan: PrivateUploadPlan, request: dict, *, timeout: float) -> dict: ...
    def get_video(self, video_id: str, *, part: str, timeout: float) -> dict | None: ...
    def recover(self, plan: PrivateUploadPlan, *, timeout: float) -> dict | None: ...


class NotSent(Exception):
    """Transport proves no insert/session initiation was dispatched. Never use for timeouts."""


class PrivateUploader:
    def __init__(self, journal: Journal, transport: Transport, *, timeout=60, max_attempts=1):
        if (type(timeout) not in (int, float) or not math.isfinite(timeout) or not 0 < timeout <= 120):
            raise Refusal("Timeout must be finite and within 120 seconds")
        if type(max_attempts) is not int or not 1 <= max_attempts <= 3:
            raise Refusal("At most three proven-unsent attempts are supported")
        self.journal, self.transport = journal, transport
        self.timeout, self.max_attempts = timeout, max_attempts

    def _read(self, plan):
        row = self.journal.read(plan.key)
        if row is not None:
            if (not isinstance(row, dict) or row.get("schema") != "eav.youtube-private/1" or
                    row.get("fingerprint") != plan.fingerprint or row.get("key") != plan.key or
                    row.get("media_sha256") != plan.media_sha256 or row.get("channel_id") != plan.channel_id or
                    set(row) - {"schema", "key", "fingerprint", "media_sha256", "channel_id", "attempts", "state", "video_id"} or
                    type(row.get("attempts")) is not int or not 1 <= row["attempts"] <= 3 or
                    not isinstance(row.get("state"), str) or
                    row.get("state") not in {"SENDING", "UNCERTAIN", "NOT_SENT", "UPLOADED", "VERIFIED", "HOLD"}):
                raise Refusal("Existing upload identity or journal is invalid; no insertion")
        return row

    def _save(self, plan, row, state):
        row = dict(row, state=state)
        self.journal.write(plan.key, row)  # must durably commit before returning
        return row

    def _bind(self, plan, row, resource):
        # Never persist a raw response (which may contain URLs or unexpected private fields).
        if not isinstance(resource, dict):
            return self._save(plan, row, "HOLD")
        snippet, status = resource.get("snippet"), resource.get("status")
        if not isinstance(snippet, dict) or not isinstance(status, dict):
            return self._save(plan, row, "HOLD")
        vid = resource.get("id")
        if _identity(vid):
            row = dict(row, video_id=vid)
        if (not _identity(vid) or snippet.get("channelId") != plan.channel_id or
                status.get("privacyStatus") != "private"):
            return self._save(plan, row, "HOLD")
        return self._save(plan, row, "UPLOADED")

    def run(self, plan: PrivateUploadPlan):
        """One bounded insertion attempt, only for a new/proven-unsent operation."""
        with self.journal.locked(plan.key):
            row = self._read(plan)
            if row is not None and (row["state"] != "NOT_SENT" or row["attempts"] >= self.max_attempts):
                return dict(row)
            # A missing/changed OAuth identity stops before an insertion or pending row.
            try:
                channel = self.transport.authenticated_channel(timeout=self.timeout)
            except Exception:
                raise Refusal("Authenticated channel could not be verified") from None
            if channel != plan.channel_id:
                raise Refusal("Authenticated channel differs from the approved destination")
            attempt = 1 if row is None else row["attempts"] + 1
            row = {"schema": "eav.youtube-private/1", "key": plan.key, "fingerprint": plan.fingerprint,
                   "media_sha256": plan.media_sha256, "channel_id": plan.channel_id, "attempts": attempt}
            row = self._save(plan, row, "SENDING")
            # A crash after this commit leaves SENDING: a restart cannot insert again.
            try:
                resource = self.transport.insert_private(plan, plan.request(), timeout=self.timeout)
            except NotSent:
                return self._save(plan, row, "NOT_SENT")
            except Exception:
                return self._save(plan, row, "UNCERTAIN")  # never echo/log the exception
            return self._bind(plan, row, resource)

    def refresh(self, plan: PrivateUploadPlan):
        """Read-only remote privacy/channel/processing verification; never uploads."""
        with self.journal.locked(plan.key):
            row = self._read(plan)
            if row is None or row["state"] not in {"UPLOADED", "VERIFIED"}:
                raise Refusal("No bound uploaded video to inspect")
            if not _identity(row.get("video_id")):
                raise Refusal("Uploaded journal lacks a video identity")
            try:
                resource = self.transport.get_video(row["video_id"], part="snippet,status,processingDetails",
                                                    timeout=self.timeout)
            except Exception:
                return self._save(plan, row, "UPLOADED")  # stale verification is not current evidence
            if not isinstance(resource, dict) or resource.get("id") != row["video_id"]:
                return self._save(plan, row, "HOLD")
            row = self._bind(plan, row, resource)
            if row["state"] == "HOLD":
                return row
            status = resource.get("status", {}).get("uploadStatus")
            details = resource.get("processingDetails")
            processing = details.get("processingStatus") if isinstance(details, dict) else None
            if status in {"failed", "rejected", "deleted"} or processing in {"failed", "terminated"}:
                return self._save(plan, row, "HOLD")
            if status == "processed" and processing == "succeeded":
                return self._save(plan, row, "VERIFIED")
            return row

    def reconcile(self, plan: PrivateUploadPlan):
        """Recover the SAME resumable operation. No insertion, search or guessed video ID."""
        with self.journal.locked(plan.key):
            row = self._read(plan)
            if row is None or row["state"] not in {"SENDING", "UNCERTAIN"}:
                raise Refusal("No ambiguous operation to reconcile")
            try:
                resource = self.transport.recover(plan, timeout=self.timeout)
            except Exception:
                return self._save(plan, row, "UNCERTAIN")
            if resource is None:
                return self._save(plan, row, "UNCERTAIN")
            return self._bind(plan, row, resource)
