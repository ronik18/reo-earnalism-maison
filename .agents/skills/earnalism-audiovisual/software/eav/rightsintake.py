"""Rights first (owner, 25 December 2026, OWNER_AMENDMENTS_20261223 section CQ): nothing is rendered with until the
title's rights record (rights/assets.json) clears those exact bytes for commercial use, and everything they were made
from. It is checked before the first pixel, not at release: the Earth film was built with two maps whose commercial use
nobody had verified, and sixteen diagram shots and one more had to be redrawn after the master.

An intake check, necessary and not sufficient: the release gate still reads the evidence itself. Reads only."""
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urlparse

CLEARED = "yes"
MIRRORS = ("wikimedia.org", "wikipedia.org")   # their licence line is the uploader's claim: take the maker's original
NO_LICENCE = ("", "none", "unknown", "unverified", "not verified", "tbd")
EVIDENCE = ("url", "path", "sha256", "full_text_sha256", "fetch_record")
_HEX64 = re.compile(r"[0-9a-f]{64}")


def sha256(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def rows_in(rights) -> list:
    """The rows of one rights record. ValueError when it lists none."""
    doc = json.loads(Path(rights).read_text(encoding="utf-8"))
    rows = doc.get("assets") if isinstance(doc, dict) else None
    if not isinstance(rows, list) or not rows or not all(isinstance(r, dict) for r in rows):
        raise ValueError(f"{rights}: no assets[] rows")
    return rows


def _list(value) -> list:
    return value if isinstance(value, list) else [] if value is None else [value]


def _made(row) -> set:
    """The sha256 of the files that are this row: its own, a working copy's, a transformation's output."""
    got = [row.get("sha256")]
    got += [w.get("sha256") for w in _list(row.get("working_copy")) if isinstance(w, dict)]
    got += [d for t in _list(row.get("transformations")) if isinstance(t, dict) for d in _list(t.get("output_sha256"))]
    return {d.lower() for d in got if isinstance(d, str)}


def _index(rows):
    by_id, by_sha = {}, {}
    for r in rows:
        by_id.setdefault(str(r.get("id")), []).append(r)
        for digest in _made(r):
            by_sha.setdefault(digest, []).append(r)
    return by_id, by_sha


def _mirrored(url) -> bool:
    host = (urlparse(str(url or "")).hostname or "").lower()
    return any(host == m or host.endswith("." + m) for m in MIRRORS)


def _walk(row, path, by_id, by_sha, seen, out):
    """This row and, through dependencies[] (ids) and inputs[] (sha256), all it was made from."""
    if id(row) in seen:
        return
    seen.add(id(row))
    here = f"{path} -> {row.get('id')}"
    use = row.get("commercial_use")
    if use != CLEARED:
        out.append(f"{here}: commercial use is {use or 'not recorded'}")
    evidence = row.get("licence_evidence")
    if str(row.get("licence") or "").strip().lower() in NO_LICENCE:
        out.append(f"{here}: no licence recorded")
    if not (isinstance(evidence, dict) and any(evidence.get(k) for k in EVIDENCE)):
        out.append(f"{here}: no licence evidence (a page or file read, by url, path or sha256)")
    if _mirrored(row.get("source_url")) or (isinstance(evidence, dict) and _mirrored(evidence.get("url"))):
        out.append(f"{here}: taken from a mirror; take the original from its maker's own host")
    if not isinstance(row.get("dependencies"), list):
        out.append(f"{here}: does not say what it was made from (dependencies: a list, empty for an original)")
    known = _made(row) | set(_HEX64.findall(json.dumps(row.get("sha256_history") or "").lower()))
    for t in _list(row.get("transformations")):
        for digest in _list(t.get("input_sha256")) if isinstance(t, dict) else []:
            digest = str(digest).lower()
            if digest in known:
                continue
            if digest not in by_sha:
                out.append(f"{here}: transformed from bytes with no rights row ({digest[:12]})")
            for r in by_sha.get(digest, []):
                _walk(r, here, by_id, by_sha, seen, out)
    for dep in _list(row.get("dependencies")):
        name = dep.get("id") if isinstance(dep, dict) else dep
        if str(name) not in by_id:
            out.append(f"{here}: made from {name}, which has no rights row")
        for r in by_id.get(str(name), []):
            _walk(r, here, by_id, by_sha, seen, out)
    for item in row.get("inputs") or []:
        digest = str(item.get("sha256") or "").lower() if isinstance(item, dict) else ""
        if digest not in by_sha:
            name = (item.get("file_name") or item.get("id")) if isinstance(item, dict) else item
            out.append(f"{here}: made from {name}, whose bytes have no rights row")
        for r in by_sha.get(digest, []):
            _walk(r, here, by_id, by_sha, seen, out)


def problems(rows, files) -> list:
    """Why each of these files may not be used yet; empty when all of them are cleared."""
    by_id, by_sha = _index(rows)
    out = []
    for f in files:
        name = Path(f).name
        digest = sha256(f)
        if digest not in by_sha:
            out.append(f"{name}: no rights row records these bytes (sha256 {digest[:12]}); register and clear it first")
            continue
        seen = set()
        for r in by_sha[digest]:
            _walk(r, name, by_id, by_sha, seen, out)
    return out


def require(rights, files):
    """For a title's render or mix script, before it reads anything: stop unless every input is cleared."""
    files = list(files)
    if not files:
        raise SystemExit("rights first: no input files named")
    bad = problems(rows_in(rights), files)
    if bad:
        raise SystemExit("rights first: not rendering.\n" + "\n".join("  - " + p for p in bad))
