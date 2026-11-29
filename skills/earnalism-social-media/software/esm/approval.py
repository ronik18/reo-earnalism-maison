"""Interim batch approval record: the owner's own words, bound to the exact posts.json bytes."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = "earnalism.social_approval.v1"


def posts_sha256(batch) -> str:
    p = Path(batch) / "posts.json"
    if not p.is_file():
        raise ValueError(f"{p} not found")
    return hashlib.sha256(p.read_bytes()).hexdigest()


def approve(batch, by: str, note: str) -> dict:
    if not by.strip() or not note.strip():
        raise ValueError("--by and --note (the owner's exact words) are required")
    target = Path(batch) / "approval.json"
    if target.exists():
        raise ValueError(f"{target} already exists; an approval is never overwritten")
    doc = {"schema": SCHEMA, "posts_sha256": posts_sha256(batch), "approved_by": by.strip(), "note": note.strip(),
           "approved_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    target.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return doc


def check(batch) -> str:
    """Return "" when approval.json matches posts.json, else the reason it does not."""
    p = Path(batch) / "approval.json"
    if not p.is_file():
        return "no approval.json: the batch is not approved"
    try:
        doc = json.loads(p.read_text(encoding="utf-8"))
    except ValueError:
        return "approval.json is not JSON"
    if not isinstance(doc, dict) or doc.get("schema") != SCHEMA or not doc.get("approved_by") or not doc.get("note"):
        return "approval.json is not a complete earnalism.social_approval.v1 record"
    if doc.get("posts_sha256") != posts_sha256(batch):
        return "posts.json changed after approval: approve the new version"
    return ""
