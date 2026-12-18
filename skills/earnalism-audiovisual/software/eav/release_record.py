"""Derive a private F1 upload plan from current PROVE evidence, never a supplied PASS.

No transport, OAuth, publishing, credential handling, or write to the title record.
Revalidate immediately before the F1 executor; this is not a multi-host lock on the
production tree. The integration owner must freeze a release snapshot for dispatch.
"""
from __future__ import annotations
import hashlib
import json
import re
from pathlib import Path

from eav import prove, youtube_release

SCHEMA = "eav.release-record/1"


class Refused(ValueError):
    pass


def _canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _file_sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""): h.update(chunk)
    return h.hexdigest()


def _inside(root, path):
    p = Path(path)
    p = p if p.is_absolute() else root / p
    try: p.resolve().relative_to(root)
    except (ValueError, OSError): raise Refused("Release evidence must stay inside its title root") from None
    if not p.is_file(): raise Refused("A registered release file is missing")
    return p.resolve()


def _snapshot(root):
    """Hash the acceptance ledgers and locally referenced evidence, not their private contents."""
    folder = root / "prove"
    files = sorted(folder.glob("contract-v*.json")) + [folder / n for n in ("versions.json", "tests.jsonl", "gates.jsonl", "scores.jsonl", "defects.jsonl")]
    out = {}
    for p in files:
        if not p.is_file(): continue
        p = _inside(root, p)
        out[p.relative_to(root).as_posix()] = _file_sha(p)
        if p.suffix == ".jsonl":
            for line in p.read_text(encoding="utf-8").splitlines():
                if not line.strip(): continue
                row = json.loads(line)
                if not isinstance(row, dict): raise Refused("Malformed evidence ledger row")
                evidence = row.get("evidence")
                if isinstance(evidence, str) and not evidence.startswith("words:"):
                    e = Path(evidence)
                    # PROVE permits narrative evidence strings; only existing local files are byte evidence.
                    if (root / e).is_file():
                        e = _inside(root, e); out[e.relative_to(root).as_posix()] = _file_sha(e)
    return out


def build(root, version, channel_id, metadata, *, decision_path=None, verify_decision=None, repo_root=None, duration_tolerance=1.0, now=None):
    root = Path(root).resolve()
    try:
        if verify_decision is not None:
            raise Refused("Caller-supplied release verifiers are unsupported; canonical publication verification is required")
        metadata = json.loads(_canonical(metadata))
        before = _snapshot(root)
        contract = prove.governing(root)
        entry = prove.version_entry(root, version)
        verdict = prove.verdict(root, version)
        if verdict["verdict"] != "ACCEPTED": raise Refused("Current PROVE acceptance is required")
        if not entry.get("film_path") or entry.get("contract_sha256") != contract["frozen"]["sha256"]:
            raise Refused("The film must be registered under the current frozen contract")
        film = _inside(root, entry["film_path"])
        # A callback, supplied PASS or ordinary eleven-gate decision alone is never publication authority.
        if decision_path is None:
            raise Refused("The canonical publication decision is required")
        decision_file = _inside(root, decision_path)
        decision_sha = _file_sha(decision_file)
        publication = youtube_release.publication_binding(decision_file, film, metadata, channel_id,
                                                         repo_root=repo_root, now=now)
        decision_doc = json.loads(decision_file.read_text(encoding="utf-8"))
        canonical_sha = decision_doc.get("decision_sha256") if isinstance(decision_doc, dict) else None
        if not isinstance(canonical_sha, str) or not re.fullmatch(r"[a-f0-9]{64}", canonical_sha):
            raise Refused("The verified decision must carry its canonical decision hash")
        for item in entry.get("manifest", []):
            if _file_sha(_inside(root, item["path"])) != item["sha256"]:
                raise Refused("A registered release manifest file changed")
        request = {"channel_id": channel_id, "film_path": str(film), "film_sha256": entry["film_sha256"],
                   "duration_seconds": entry.get("duration_s"), "duration_tolerance": duration_tolerance,
                   "metadata": metadata, "publication": publication,
                   "acceptance": {"verdict": "ACCEPTED", "film_sha256": entry["film_sha256"],
                   "contract_sha256": contract["frozen"]["sha256"]}}
        p = youtube_release.plan(request, now=now)  # independently verifies canonical publication + private interface
        after = _snapshot(root)
        if _file_sha(decision_file) != decision_sha: raise Refused("Release decision changed while preparing the release")
        if after != before: raise Refused("Acceptance evidence changed while preparing the release")
        data = {"schema": SCHEMA, "root": str(root), "version": version, "request": request,
                "decision_path": decision_file.relative_to(root).as_posix(), "decision_sha256": canonical_sha,
                "decision_file_sha256": decision_sha, "repo_root": str(Path(repo_root).resolve()) if repo_root is not None else None,
                "evidence": after, "release_key": p.release_key, "metadata_fingerprint": p.fingerprint,
                "scope": "private upload preparation; not standing public-release authority"}
        data["fingerprint"] = hashlib.sha256(_canonical(data).encode()).hexdigest()
        # Recompute after constructing the record: legal evidence may have changed while PROVE was snapshotted.
        current = youtube_release.publication_binding(decision_file, film, metadata, channel_id,
                                                     repo_root=repo_root, now=now)
        if _canonical(current) != _canonical(publication) or _snapshot(root) != after:
            raise Refused("Publication or acceptance evidence changed while constructing the release record")
        return data
    except Refused: raise
    except (prove.Refused, youtube_release.Refused, OSError, ValueError, KeyError, TypeError):
        raise Refused("Release evidence is missing, invalid or no longer accepted") from None


def plan(record, *, verify_decision=None, now=None):
    """Recompute acceptance and exact file/evidence bindings immediately before returning the existing F1 Plan."""
    if not isinstance(record, dict) or record.get("schema") != SCHEMA:
        raise Refused("A derived release record is required")
    try:
        req = record["request"]
        current = build(record["root"], record["version"], req["channel_id"], req["metadata"],
                        duration_tolerance=req["duration_tolerance"], decision_path=record["decision_path"],
                        verify_decision=verify_decision, repo_root=record.get("repo_root"), now=now)
        if _canonical(current) != _canonical(record): raise Refused("Release record is stale or changed; rebuild from current evidence")
        return youtube_release.plan(current["request"], now=now)
    except Refused: raise
    except (KeyError, TypeError, ValueError): raise Refused("Invalid derived release record") from None
