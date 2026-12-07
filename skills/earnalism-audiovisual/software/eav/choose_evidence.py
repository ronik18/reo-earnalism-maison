"""Candidate sets and machine evidence for the pick judge (`choose`).

A Candidate is one thing a reviewer can pick: a still image (one `<key>--cN` image) or a clip take (a chain of
segments, e.g. `X.mp4` then `X-c1.mp4`). Each carries the machine verdict read from the sidecar beside its
file(s): level None (nothing to say, or ungated), "review" (advisory) or "fail" (a certain fail). Only "fail"
makes a candidate ineligible. Three gates are read, the worst level wins: the still gate or the clip motion gate
(`<stem>.gate.json`, `<stem>.motion.json`), the face and eye gate (`<stem>.face.json` beside the file, and the verdicts
the film pipeline writes under `qc/faces/<scene>/<key>.face.json`, found by the media's sha256) and the
character-identity gate (`qc/identity/<scene>.json`, found by the media's sha256). Red is a certain fail,
amber is "review", and a face or identity gate that never ran says nothing (level None). This module imports nothing
from `cli`; the still semantics mirror `cli._gate_of` (a missing sidecar here means ungated, level None; an unreadable
or invalid one is "review")."""
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

_RANK = {None: 0, "review": 1, "fail": 2}


@dataclass
class Candidate:
    key: str          # stills: str(candidate number); clips: the take chain's last segment stem
    label_hint: str   # stills: "<job key>--c<N>" (the image's stem style); clips: the take chain's first stem
    files: list       # [Path]: one image, or the clip's segments in play order
    sha256: dict      # str(path) -> sha256 hex of that file
    level: str | None  # None, "review" or "fail" (worst over the files)
    why: str | None    # human reason for a non-None level
    eligible: bool     # False only for level "fail"
    kind: str          # "still" or "clip"


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _read_verdict(sidecar: Path):
    """The sidecar's dict, None when absent, or the string "unreadable"."""
    if not sidecar.is_file():
        return None
    try:
        doc = json.loads(sidecar.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return "unreadable"
    if not isinstance(doc, dict) or not isinstance(doc.get("pass"), bool):
        return "unreadable"
    return doc


def _notes(doc) -> str:
    return "; ".join(str(n) for n in doc.get("notes") or []) or ", ".join(
        str(a) for a in doc.get("anachronisms") or []) or "no detail recorded"


def still_level(png: Path, gated: bool = False) -> tuple:
    """(level, why) from `<stem>.gate.json` beside the still. Missing file: (None, None) when the job was never
    gated, but ("review", "gate result missing") when `gated` (the job's gate was intended, as cli._gate_of).
    Unreadable or not a verdict: "review". needs_review true: "review". pass false with needs_review false: "fail"."""
    png = Path(png)
    gate = _read_verdict(png.with_name(png.stem + ".gate.json"))
    if gate is None:
        return ("review", "gate result missing") if gated else (None, None)
    if gate == "unreadable":
        return "review", "its gate.json is unreadable"
    if gate["pass"] is True and not gate.get("needs_review"):
        return None, None
    if gate.get("needs_review"):
        return "review", "gate needs review: " + _notes(gate)
    return "fail", "gate failed: " + _notes(gate)


def clip_level(mp4: Path) -> tuple:
    """(level, why) from `<stem>.motion.json` beside one clip segment. Missing file: (None, None). Unreadable or
    not a verdict: "review". A sidecar whose recorded `sha256` differs from the clip's own is the verdict of another
    clip with this name: "review". pass false: "fail". needs_review true: "review"."""
    mp4 = Path(mp4)
    motion = _read_verdict(mp4.with_name(mp4.stem + ".motion.json"))
    if motion is None:
        return None, None
    if motion == "unreadable":
        return "review", "its motion.json is unreadable"
    recorded = motion.get("sha256")
    if recorded is not None and recorded != _sha256(mp4):
        return "review", "its motion.json is the verdict of another clip (sha256 differs)"
    if motion["pass"] is False:
        return "fail", "motion gate failed: " + _notes(motion)
    if motion.get("needs_review"):
        return "review", "motion gate needs review: " + _notes(motion)
    return None, None


def face_level(path: Path, digest: str | None = None) -> tuple:
    """(level, why) from `<stem>.face.json` beside a still or a clip segment (facegate's own file name). Missing
    file: (None, None), the gate never ran on this file. Unreadable or not a verdict: "review". A verdict whose
    recorded `sha256` differs from the file's is the verdict of another file with this name: "review". pass false:
    "fail". needs_review true: "review". A clean verdict, also one that judged no face: (None, None)."""
    path = Path(path)
    face = _read_verdict(path.with_name(path.stem + ".face.json"))
    if face is None:
        return None, None
    if face == "unreadable":
        return "review", "its face.json is unreadable"
    recorded = face.get("sha256")
    if recorded is not None and recorded != (digest or _sha256(path)):
        return "review", "its face.json is the verdict of another file (sha256 differs)"
    if face["pass"] is False:
        return "fail", "face gate failed: " + _notes(face)
    if face.get("needs_review"):
        return "review", "face gate needs review: " + _notes(face)
    return None, None


def face_index(faces_dir) -> dict:
    """{media sha256: [(level, text)]} from the face verdicts the film pipeline writes into `faces_dir` (qc/faces:
    `<scene>/<key>.face.json`, also files directly in the folder). Each verdict records the `sha256` of the medium it
    judged, which is how a candidate is matched. Level "fail" when `pass` is false, "review" when `needs_review` is
    true; a clean verdict adds nothing. A missing folder, an unreadable file, one that is not a verdict or records no
    string `sha256` belongs to no medium and gives nothing."""
    out = {}
    d = Path(faces_dir) if faces_dir else None
    files = sorted(d.glob("*/*.face.json")) + sorted(d.glob("*.face.json")) if d is not None and d.is_dir() else []
    for p in files:
        doc = _read_verdict(p)
        if not isinstance(doc, dict) or not isinstance(doc.get("sha256"), str):
            continue
        level = "fail" if doc["pass"] is False else "review" if doc.get("needs_review") else None
        if level is not None:
            verdict = "failed" if level == "fail" else "needs review"
            out.setdefault(doc["sha256"], []).append((level, f"face gate {verdict} ({p.name}): {_notes(doc)}"))
    return out


def face_index_level(digest: str, index: dict | None) -> tuple:
    """(level, why) of the face verdicts in face_index(...) that judged the medium with this sha256: the worst one."""
    return _worst((index or {}).get(digest, []))


def identity_index(identity_dir) -> dict:
    """{media sha256: [(verdict, text)]} from the scene reports in `identity_dir` (qc/identity/*.json, schema
    earnalism.audiovisual-identity.v1; identityfilm.load_scene_reports reads the same files). One entry per character
    and shot row that lists the medium; text names the character, the shot and the gate's reasons. A missing folder,
    an unreadable file, another schema or a `not_run` scene gives nothing."""
    out = {}
    d = Path(identity_dir) if identity_dir else None
    for p in sorted(d.glob("*.json")) if d is not None and d.is_dir() else []:
        try:
            doc = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if not isinstance(doc, dict) or doc.get("schema") != "earnalism.audiovisual-identity.v1" or doc.get("not_run"):
            continue
        chars = doc.get("characters") if isinstance(doc.get("characters"), dict) else {}
        for name, block in sorted(chars.items()):
            for row in (block.get("shots") if isinstance(block, dict) else None) or []:
                if not isinstance(row, dict) or row.get("verdict") not in ("pass", "review", "fail"):
                    continue
                why = "; ".join(str(r) for r in row.get("reasons") or []) or "no detail recorded"
                text = f"{name}, shot {row.get('shot')} of scene {doc.get('scene')}: {why}"
                for m in row.get("media") or []:
                    if isinstance(m, dict) and isinstance(m.get("sha256"), str):
                        out.setdefault(m["sha256"], []).append((row["verdict"], text))
    return out


def identity_level(digest: str, index: dict | None) -> tuple:
    """(level, why) of the identity gate for the medium with this sha256: the worst row naming it, or (None, None)
    when no scene report covers it (the gate runs on the assembled cut, so most candidates are not covered)."""
    best = (None, None)
    for verdict, text in (index or {}).get(digest, []):
        level = {"pass": None, "review": "review", "fail": "fail"}[verdict]
        if _RANK[level] > _RANK[best[0]]:
            best = (level, f"identity gate {'failed' if level == 'fail' else 'needs review'} ({text})")
    return best


def _worst(verdicts):
    """(level, why) of the worst (level, why) pair; the first of equal rank wins."""
    best = (None, None)
    for level, why in verdicts:
        if _RANK[level] > _RANK[best[0]]:
            best = (level, why)
    return best


def stills_candidates(files: dict, gated: bool = False, identity: dict | None = None,
                      faces: dict | None = None) -> dict:
    """{key: {candidate number: path}} (the shape of cli._candidate_files) -> {key: [Candidate]} ordered by
    candidate number. A still's Candidate.key is str(candidate number). `gated`: the job's gate was intended, so a
    missing gate.json is "review" (see still_level). `identity`: identity_index(...) of the film's qc/identity.
    `faces`: face_index(...) of the film's qc/faces."""
    out = {}
    for key, by_n in files.items():
        cands = []
        for n in sorted(by_n):
            path = Path(by_n[n])
            digest = _sha256(path)
            level, why = _worst([still_level(path, gated), face_level(path, digest),
                                 face_index_level(digest, faces), identity_level(digest, identity)])
            cands.append(Candidate(key=str(n), label_hint=f"{key}--c{n}", files=[path],
                                   sha256={str(path): digest}, level=level, why=why,
                                   eligible=level != "fail", kind="still"))
        out[key] = cands
    return out


def clip_candidates(chains: list, identity: dict | None = None, faces: dict | None = None) -> list:
    """One Candidate per take chain (segments in play order). key = the chain's last segment stem; the level is
    the worst of every segment's motion, face (beside the file and `faces`: face_index(...)) and identity verdicts
    (fail > review > None) and `why` names it."""
    out = []
    for chain in chains:
        segs = [Path(p) for p in chain]
        if not segs:
            continue
        verdicts = []
        digests = {str(p): _sha256(p) for p in segs}
        for seg in segs:
            digest = digests[str(seg)]
            for level, why in (clip_level(seg), face_level(seg, digest), face_index_level(digest, faces),
                               identity_level(digest, identity)):
                verdicts.append((level, f"{seg.stem}: {why}" if why else None))
        level, why = _worst(verdicts)
        out.append(Candidate(key=segs[-1].stem, label_hint=segs[0].stem, files=segs,
                             sha256=digests, level=level, why=why,
                             eligible=level != "fail", kind="clip"))
    return out
