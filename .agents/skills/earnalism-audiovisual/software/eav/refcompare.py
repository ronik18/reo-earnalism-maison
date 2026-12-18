"""Attribute-based reference comparison: the record of one independent comparison and its checker.

A reference requirement of a PROVE contract (`R-ref-<id>`, eav/sections.py) is compared by one of two methods, fixed
in the contract before the work is judged: `matched_view` (side by side at a matched view, the default) or
`attributes` (owner, 18 Dec 2026: the film's own shot at its own framing, each named attribute judged on its own
against what the reference shows for it; references/reference-comparison.md). This module checks the record of an
attribute comparison; it judges nothing itself. Pure functions; the only file reads are the contract and, with a root,
the subject files' hashes.

The record never describes the reference. Reference packs may be private, so a record names the reference by id and
sha256 and the attributes by name, and a `description` or `notes` field under `reference` is refused.

Record: {requirement, reference {id, sha256}, comparison "attributes", subject [{file, sha256, shots}], framing,
reviewer {name | role, independent: true, maker: false}, attributes [{name, verdict, evidence, cannot_assess_reason}],
verdict, at}. The overall verdict is derived (`derive`), never asserted: BELOW if any attribute is BELOW; else
INSUFFICIENT EVIDENCE if any mandatory attribute is; else EXCEEDS only if every mandatory attribute EXCEEDS; else
COMPARABLE. A record whose stated verdict differs is refused. `passes` is true only for COMPARABLE and EXCEEDS."""
import hashlib
import json
from pathlib import Path

from . import prove, sections

SCHEMA = "eav.ref-compare/1"
VERDICTS = ("BELOW", "COMPARABLE", "EXCEEDS", "INSUFFICIENT EVIDENCE")
STILL_EXTENSIONS = (".png", ".jpg", ".jpeg", ".exr", ".tif", ".webp")
RECORD_KEYS = ("requirement", "reference", "comparison", "subject", "framing", "reviewer", "attributes", "verdict", "at")
_SHA_LEN = 64


def _text(value) -> str:
    return value.strip() if isinstance(value, str) else ""


def _sha(value) -> bool:
    return isinstance(value, str) and len(value) == _SHA_LEN and all(c in "0123456789abcdef" for c in value)


def derive(requirement_attributes, verdicts) -> str:
    """The overall verdict from the contract's attributes ({name, mandatory}) and the per-attribute verdicts {name:
    verdict}. BELOW wins; then a mandatory attribute with INSUFFICIENT EVIDENCE; then EXCEEDS only when every
    mandatory attribute EXCEEDS; otherwise COMPARABLE."""
    if any(v == "BELOW" for v in verdicts.values()):
        return "BELOW"
    mandatory = [a["name"] for a in requirement_attributes if a.get("mandatory", True)]
    if any(verdicts.get(n) == "INSUFFICIENT EVIDENCE" for n in mandatory):
        return "INSUFFICIENT EVIDENCE"
    if mandatory and all(verdicts.get(n) == "EXCEEDS" for n in mandatory):
        return "EXCEEDS"
    return "COMPARABLE"


def passes(verdict) -> bool:
    return verdict in ("COMPARABLE", "EXCEEDS")


def _requirement(contract, rid):
    for r in contract.get("requirements", []) if isinstance(contract, dict) else []:
        if isinstance(r, dict) and r.get("id") == rid:
            return r
    return None


def check(record, contract, root=None) -> list:
    """Every problem of a record against its contract, as sentences; [] when it is sound. With `root`, each subject
    file is read and its sha256 must match (a missing file is a problem, not skipped)."""
    if not isinstance(record, dict):
        return ["the record is not a JSON object"]
    problems = [f"unknown key {k!r}" for k in sorted(record) if k not in RECORD_KEYS]
    if record.get("comparison") != "attributes":
        problems.append("comparison must be \"attributes\"")
    req = _requirement(contract, record.get("requirement"))
    if req is None:
        return problems + [f"the contract has no requirement {record.get('requirement')!r}"]
    if prove.comparison_of(req) != "attributes":
        return problems + [f"requirement {req['id']} compares at a matched view: the method is the contract's, fixed "
                           "before the work is judged, and an attribute record cannot stand in for it"]
    ref = record.get("reference")
    if not isinstance(ref, dict):
        problems.append("reference must be {id, sha256}")
    else:
        problems += [f"reference: the record holds no description of the reference, so {k!r} is refused"
                     for k in sorted(ref) if k in ("description", "notes")]
        problems += [f"reference: unknown key {k!r}" for k in sorted(ref) if k not in ("id", "sha256", "description", "notes")]
        if not _text(ref.get("id")):
            problems.append("reference has no id")
        elif f"R-ref-{ref['id']}" != req["id"]:
            problems.append(f"reference {ref['id']!r} is not the reference of requirement {req['id']}")
        if not _sha(ref.get("sha256")):
            problems.append("reference has no sha256 (64 lower-case hex characters)")
    if not _text(record.get("framing")):
        problems.append("framing is empty: say which picture of the film was judged")
    elif _text(record["framing"]) != _text(req.get("framing")):
        problems.append("framing differs from the contract's framing for this requirement")
    rev = record.get("reviewer")
    if not isinstance(rev, dict) or not (_text(rev.get("name")) or _text(rev.get("role"))):
        problems.append("reviewer needs a name or a role")
    else:
        if rev.get("independent") is not True:
            problems.append("the reviewer must be marked independent: true")
        if rev.get("maker") is not False:
            problems.append("the reviewer must be marked maker: false; the maker does not judge the work")
    if not _text(record.get("at")):
        problems.append("at is empty")

    subject = record.get("subject")
    files = []
    if not isinstance(subject, list) or not subject or not all(isinstance(s, dict) for s in subject):
        problems.append("subject must be a non-empty list of {file, sha256, shots}")
    else:
        for s in subject:
            name = _text(s.get("file"))
            files.append(name)
            if not name:
                problems.append("a subject entry has no file")
            if not _sha(s.get("sha256")):
                problems.append(f"subject {name or '?'} has no sha256")
            elif root is not None and name:
                path = Path(root) / name
                if not path.is_file():
                    problems.append(f"subject file {name} is missing under {root}: the exact candidate cannot be checked")
                elif hashlib.sha256(path.read_bytes()).hexdigest() != s["sha256"]:
                    problems.append(f"subject file {name} is not the file the record hashes: sha256 differs")
    all_stills = bool(files) and all(f.lower().endswith(STILL_EXTENSIONS) for f in files)

    wanted = [a for a in req.get("attributes") or [] if isinstance(a, dict)]
    rows = record.get("attributes")
    if not isinstance(rows, list) or not all(isinstance(a, dict) for a in rows or []):
        return problems + ["attributes must be a list of {name, verdict, evidence, cannot_assess_reason}"]
    given = {}
    for a in rows:
        name = _text(a.get("name"))
        if name in given:
            problems.append(f"attribute {name!r} is listed twice")
        given[name] = a
    problems += [f"attribute {a['name']!r} of the requirement is missing from the record" for a in wanted
                 if a["name"] not in given]
    problems += [f"attribute {n!r} is not one the requirement names" for n in given if n not in {a["name"] for a in wanted}]
    verdicts = {}
    for a in wanted:
        row = given.get(a["name"])
        if row is None:
            continue
        v, label = row.get("verdict"), f"attribute {a['name']!r}"
        if v not in VERDICTS:
            problems.append(f"{label}: verdict {v!r} is not one of {', '.join(VERDICTS)}")
            continue
        verdicts[a["name"]] = v
        if not _text(row.get("evidence")):
            problems.append(f"{label}: a verdict needs evidence")
        if v == "INSUFFICIENT EVIDENCE" and not _text(row.get("cannot_assess_reason")):
            problems.append(f"{label}: INSUFFICIENT EVIDENCE needs a cannot_assess_reason")
        if a.get("needs_motion") and all_stills and v in ("COMPARABLE", "EXCEEDS"):
            problems.append(f"{label} needs motion and every subject file is a still: {v} cannot stand, only "
                            "INSUFFICIENT EVIDENCE or BELOW")
    overall = record.get("verdict")
    if overall not in VERDICTS:
        problems.append(f"verdict {overall!r} is not one of {', '.join(VERDICTS)}")
    elif len(verdicts) == len(wanted) and wanted:
        derived = derive(wanted, verdicts)
        if overall != derived:
            problems.append(f"verdict {overall} is not the derived verdict {derived}: the overall verdict is derived "
                            "from the attributes, never asserted")
    return problems


def load(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except OSError as e:
        raise ValueError(f"{path} cannot be read: {e.strerror or e}") from None
    except json.JSONDecodeError as e:
        raise ValueError(f"{path} is not valid JSON: {e}") from None
