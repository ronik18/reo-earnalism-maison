"""Candidate sets and machine evidence for the pick judge (`choose`).

A Candidate is one thing a reviewer can pick: a still image (one `<key>--cN` image) or a clip take (a chain of
segments, e.g. `X.mp4` then `X-c1.mp4`). Each carries the machine verdict read from the sidecar beside its
file(s): level None (nothing to say, or ungated), "review" (advisory) or "fail" (a certain fail). Only "fail"
makes a candidate ineligible. This module imports nothing from `cli`; the still semantics mirror `cli._gate_of`
(a missing sidecar here means ungated, level None; an unreadable or invalid one is "review")."""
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


def _worst(verdicts):
    """(level, why) of the worst (level, why) pair; the first of equal rank wins."""
    best = (None, None)
    for level, why in verdicts:
        if _RANK[level] > _RANK[best[0]]:
            best = (level, why)
    return best


def stills_candidates(files: dict, gated: bool = False) -> dict:
    """{key: {candidate number: path}} (the shape of cli._candidate_files) -> {key: [Candidate]} ordered by
    candidate number. A still's Candidate.key is str(candidate number). `gated`: the job's gate was intended, so a
    missing gate.json is "review" (see still_level)."""
    out = {}
    for key, by_n in files.items():
        cands = []
        for n in sorted(by_n):
            path = Path(by_n[n])
            level, why = still_level(path, gated)
            cands.append(Candidate(key=str(n), label_hint=f"{key}--c{n}", files=[path],
                                   sha256={str(path): _sha256(path)}, level=level, why=why,
                                   eligible=level != "fail", kind="still"))
        out[key] = cands
    return out


def clip_candidates(chains: list) -> list:
    """One Candidate per take chain (segments in play order). key = the chain's last segment stem; the level is
    the worst segment's (fail > review > None) and `why` names that segment."""
    out = []
    for chain in chains:
        segs = [Path(p) for p in chain]
        if not segs:
            continue
        verdicts = []
        for seg in segs:
            level, why = clip_level(seg)
            verdicts.append((level, f"{seg.stem}: {why}" if why else None))
        level, why = _worst(verdicts)
        out.append(Candidate(key=segs[-1].stem, label_hint=segs[0].stem, files=segs,
                             sha256={str(p): _sha256(p) for p in segs}, level=level, why=why,
                             eligible=level != "fail", kind="clip"))
    return out
