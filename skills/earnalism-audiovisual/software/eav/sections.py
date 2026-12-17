"""The six section profiles that feed a PROVE contract (references/section-profiles.json, references/cinematic-standards.md).

A profile holds a section's creative language, its rendering route, its hard gates and the reference images it is held
against (by id, credit and source page; no image is kept in the repository). `contract_seed` turns a profile into the
pieces of an `eav.prove-contract/1` contract: the rubric, the common gates, one rejection criterion per hard gate and
one mandatory requirement per reference. It is not a second acceptance system: eav/prove.py decides. A malformed
profiles file fails closed with `ProfilesError`. Standard library only; nothing here reads a network or an image.
"""
import hashlib
import json
from pathlib import Path

SCHEMA = "eav.section-profiles/1"
PATH = Path(__file__).resolve().parents[2] / "references" / "section-profiles.json"
SECTION_IDS = ("earth-flagship", "science-of-everything", "what-if", "forgotten-worlds", "stories-that-stay",
               "mythology")
COMMON_IDS = tuple(f"C{n}" for n in range(1, 8))
OWNER_ONLY_COMMON = ("C7",)
ROLES = ("cross-cutting benchmark", "pillar")
TOP_KEYS = ("schema", "version", "note", "common", "rubric", "profiles")
RUBRIC_KEYS = ("dimensions", "threshold", "dimension_floor_pct", "no_regression_vs_baseline", "calibration_note")
RUBRIC_DIMENSIONS = (("source_accuracy", 25), ("visual_fidelity", 20), ("motion_continuity", 20),
                     ("story_learning", 15), ("voice_music_captions", 10), ("platform_composition", 10))
PROFILE_KEYS = ("id", "name", "role", "allocation", "allocation_note", "prior_share_pct", "prior_share_note",
                "creative_language", "rendering_route", "hard_gates", "references", "inherits_references",
                "suggested_fixture", "evidence_kinds")
# What a seeded reference requirement asks and how it is tested; the verdicts are the comparison's, not prove.py's.
REFERENCE_THRESHOLD = "verdict COMPARABLE or EXCEEDS; BELOW and INSUFFICIENT EVIDENCE do not pass"
REFERENCE_PROCEDURE = ("side-by-side at matched view and resolution, independent reviewer; verdict BELOW / COMPARABLE / "
                       "EXCEEDS / INSUFFICIENT EVIDENCE; stills support still attributes only")


class ProfilesError(ValueError):
    """The profiles file is malformed or the section is unknown; the message says why."""


def _text(value) -> str:
    return value.strip() if isinstance(value, str) else ""


def _twice(ids) -> list:
    seen, out = set(), []
    for i in ids:
        if i in seen and i not in out:
            out.append(i)
        seen.add(i)
    return out


def _num(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and value == value


def _gate_problems(where, gates, ids=None) -> list:
    if not isinstance(gates, list) or not gates or not all(isinstance(g, dict) for g in gates):
        return [f"{where}: hard_gates must be a non-empty list of objects"]
    problems = [f"{where}: hard gate id {i} is used twice" for i in _twice([g.get("id") for g in gates])]
    for g in gates:
        if not _text(g.get("id")):
            problems.append(f"{where}: a hard gate has no id")
        if not _text(g.get("text")):
            problems.append(f"{where}: hard gate {g.get('id')} has no text")
        problems += [f"{where}: hard gate {g.get('id')} has unknown key {k!r}" for k in sorted(g)
                     if k not in ("id", "text", "name")]
    if ids is not None and [g.get("id") for g in gates] != list(ids):
        problems.append(f"{where}: the hard gates must be {', '.join(ids)}, in that order")
    return problems


def _profile_problems(p, position) -> list:
    pid = p.get("id") if isinstance(p, dict) else None
    where = f"profile {pid if _text(pid) else position}"
    if not isinstance(p, dict):
        return [f"{where}: it is not an object"]
    problems = [f"{where}: unknown key {k!r}" for k in sorted(p) if k not in PROFILE_KEYS]
    for key in ("id", "name", "suggested_fixture"):
        if not _text(p.get(key)):
            problems.append(f"{where}: {key} is empty")
    if p.get("role") not in ROLES:
        problems.append(f"{where}: role {p.get('role')!r} is not one of {', '.join(ROLES)}")
    if p.get("allocation") is not None:
        problems.append(f"{where}: allocation must be null: the owner has set no share")
    share = p.get("prior_share_pct")
    if share is not None and (not _num(share) or not 0 <= share <= 100 or not _text(p.get("prior_share_note"))):
        problems.append(f"{where}: prior_share_pct is a number from 0 to 100 and needs a prior_share_note")
    for key in ("creative_language", "evidence_kinds"):
        value = p.get(key)
        if not isinstance(value, list) or not value or not all(_text(x) for x in value):
            problems.append(f"{where}: {key} must be a non-empty list of text")
    route = p.get("rendering_route")
    if not isinstance(route, dict) or set(route) != {"deterministic", "generative_allowed"} \
            or not all(isinstance(v, list) and v and all(_text(x) for x in v) for v in route.values()):
        problems.append(f"{where}: rendering_route must hold non-empty lists deterministic and generative_allowed")
    problems += _gate_problems(where, p.get("hard_gates"))
    refs = p.get("references")
    if not isinstance(refs, list) or not refs or not all(isinstance(r, dict) for r in refs):
        problems.append(f"{where}: references must be a non-empty list of objects")
        refs = []
    for r in refs:
        rid = r.get("id")
        problems += [f"{where}: reference {rid} has unknown key {k!r}" for k in sorted(r)
                     if k not in ("id", "teaches", "credit", "source_url")]
        for key in ("id", "teaches", "credit"):
            if not _text(r.get(key)):
                problems.append(f"{where}: reference {rid} has no {key}")
        url = _text(r.get("source_url"))
        if not url.startswith("https://"):
            problems.append(f"{where}: reference {rid} has no https source_url")
        elif url.lower().endswith((".jpg", ".jpeg", ".png", ".gif", ".webp", ".tif", ".tiff")):
            problems.append(f"{where}: reference {rid} source_url is an image file, not a source page")
    inherits = p.get("inherits_references", [])
    if not isinstance(inherits, list) or not all(i in SECTION_IDS and i != pid for i in inherits):
        problems.append(f"{where}: inherits_references must list other section ids")
    return problems


def validate(doc) -> list:
    """Every problem of a profiles document, as sentences; [] when it is sound."""
    if not isinstance(doc, dict):
        return ["the profiles file is not a JSON object"]
    problems = [f"unknown top-level key {k!r}" for k in sorted(doc) if k not in TOP_KEYS]
    if doc.get("schema") != SCHEMA:
        problems.append(f"schema is not {SCHEMA}")
    if not isinstance(doc.get("version"), int) or isinstance(doc.get("version"), bool) or doc["version"] < 1:
        problems.append("version must be a whole number of at least 1")
    common = doc.get("common")
    if not isinstance(common, dict) or set(common) != {"hard_gates"}:
        problems.append("common must hold hard_gates and nothing else")
    else:
        problems += _gate_problems("common", common.get("hard_gates"), COMMON_IDS)
        problems += [f"common: hard gate {g.get('id')} has no name" for g in common["hard_gates"]
                     if isinstance(g, dict) and not _text(g.get("name"))]
    rubric = doc.get("rubric")
    if not isinstance(rubric, dict):
        problems.append("the rubric is missing")
    else:
        problems += [f"rubric: unknown key {k!r}" for k in sorted(rubric) if k not in RUBRIC_KEYS]
        problems += [f"rubric: {k} is missing" for k in RUBRIC_KEYS if k not in rubric]
        dims = rubric.get("dimensions")
        if not isinstance(dims, list) or not all(isinstance(d, dict) for d in dims):
            problems.append("rubric: dimensions must be a list of objects")
        else:
            problems += [f"rubric: dimension id {i} is used twice" for i in _twice([d.get("id") for d in dims])]
            for d in dims:
                problems += [f"rubric: dimension {d.get('id')} has unknown key {k!r}" for k in sorted(d)
                             if k not in ("id", "name", "weight")]
                if not _text(d.get("name")):
                    problems.append(f"rubric: dimension {d.get('id')} has no name")
            weights = [d.get("weight") for d in dims]
            if not all(_num(w) and w > 0 for w in weights):
                problems.append("rubric: every weight must be a positive number")
            elif sum(weights) != 100:
                problems.append(f"rubric: weights sum to {sum(weights):g}, not 100")
            if [(d.get("id"), d.get("weight")) for d in dims] != list(RUBRIC_DIMENSIONS):
                problems.append("rubric: the dimensions must be exactly " + ", ".join(f"{i} {w}" for i, w in
                                                                                       RUBRIC_DIMENSIONS))
        for key in ("threshold", "dimension_floor_pct"):
            if key in rubric and (not _num(rubric[key]) or not 0 <= rubric[key] <= 100):
                problems.append(f"rubric: {key} must be a number from 0 to 100")
        if rubric.get("no_regression_vs_baseline") is not True:
            problems.append("rubric: no_regression_vs_baseline must be true")
        if not _text(rubric.get("calibration_note")):
            problems.append("rubric: calibration_note is empty")
    profiles = doc.get("profiles")
    if not isinstance(profiles, list):
        return problems + ["profiles must be a list"]
    ids = [p.get("id") if isinstance(p, dict) else None for p in profiles]
    problems += [f"profile id {i} is used twice" for i in _twice(ids)]
    if set(ids) != set(SECTION_IDS):
        problems.append("the profiles must be exactly: " + ", ".join(SECTION_IDS))
    seen = {}
    for n, p in enumerate(profiles, 1):
        problems += _profile_problems(p, n)
        for r in (p.get("references") if isinstance(p, dict) and isinstance(p.get("references"), list) else []):
            if isinstance(r, dict) and r.get("id") in seen:
                problems.append(f"reference id {r.get('id')} is in profile {seen[r['id']]} and in {ids[n - 1]}")
            elif isinstance(r, dict):
                seen[r.get("id")] = ids[n - 1]
    return problems


def sha256(path=None) -> str:
    return hashlib.sha256(Path(path or PATH).read_bytes()).hexdigest()


def load(path=None) -> dict:
    """The profiles document, validated; ProfilesError with the first problems when it is not sound."""
    path = Path(path or PATH)
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except OSError as e:
        raise ProfilesError(f"{path} cannot be read: {e.strerror or e}") from None
    except json.JSONDecodeError as e:
        raise ProfilesError(f"{path} is not valid JSON: {e}") from None
    problems = validate(doc)
    if problems:
        more = f" (and {len(problems) - 3} more)" if len(problems) > 3 else ""
        raise ProfilesError(f"{path} is malformed: " + "; ".join(problems[:3]) + more)
    return doc


def profile(section_id, path=None) -> dict:
    """The profile of one section."""
    for p in load(path)["profiles"]:
        if p["id"] == section_id:
            return p
    raise ProfilesError(f"{section_id!r} is not a section: choose one of {', '.join(SECTION_IDS)}")


def references_for(section_id, path=None) -> list:
    """The references a section is held against: its own, then those it inherits, each as a copy with "from" naming
    the profile that lists it. A reference that two paths reach is listed once."""
    doc, out, seen = load(path), [], set()
    by_id = {p["id"]: p for p in doc["profiles"]}
    if section_id not in by_id:
        raise ProfilesError(f"{section_id!r} is not a section: choose one of {', '.join(SECTION_IDS)}")

    def walk(sid, trail):
        if sid in trail:
            raise ProfilesError(f"sections inherit each other in a loop: {' -> '.join(trail + (sid,))}")
        p = by_id[sid]
        for r in p["references"]:
            if r["id"] not in seen:
                seen.add(r["id"])
                out.append({**r, "from": sid})
        for parent in p.get("inherits_references", []):
            walk(parent, trail + (sid,))

    walk(section_id, ())
    return out


def contract_seed(section_id, path=None) -> dict:
    """The parts of a PROVE contract that a section decides, for eav/prove.py's `skeleton`:

    section, section_profiles   the id and the profiles file's version and sha256
    scorecard                   the rubric as {threshold, dimension_floor_pct, dimensions}
    gates                       the seven common hard gates (C7, release, is the owner's)
    rejection_criteria          one per hard gate, common and the section's, as X-<gate id>
    reference_requirements      one mandatory requirement per reference, R-ref-<id>
    notes                       the baseline rule and the calibration caveat, as the contract's notes"""
    doc, p = load(path), profile(section_id, path)
    rubric, common = doc["rubric"], doc["common"]["hard_gates"]
    gates = [{"id": g["id"].lower(), "name": f"{g['id']} {g['name']}", "owner_only": g["id"] in OWNER_ONLY_COMMON}
             for g in common]
    rejections = [{"id": f"X-{g['id']}", "text": f"{g['name']}: {g['text']}"} for g in common]
    rejections += [{"id": f"X-{g['id']}", "text": f"{p['name']}: {g['text']}"} for g in p["hard_gates"]]
    requirements = [{"id": f"R-ref-{r['id']}", "area": "reference", "kind": "subjective", "mandatory": True,
                     "text": f"meets or exceeds reference {r['id']} for: {r['teaches']}",
                     "threshold": REFERENCE_THRESHOLD, "procedure": REFERENCE_PROCEDURE}
                    for r in references_for(section_id, path)]
    return {"section": section_id,
            "section_profiles": {"version": doc["version"], "sha256": sha256(path)},
            "scorecard": {"threshold": rubric["threshold"], "dimension_floor_pct": rubric["dimension_floor_pct"],
                          "dimensions": [dict(d) for d in rubric["dimensions"]]},
            "gates": gates, "rejection_criteria": rejections, "reference_requirements": requirements,
            "notes": ["no regression against the best comparable approved baseline: run prove-compare",
                      rubric["calibration_note"]]}
