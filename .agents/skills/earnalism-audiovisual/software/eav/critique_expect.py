"""The owner's end goal for a finished film, as checkable expectations (`references/critique-expectations.json`).

An expectation names the check ids that answer it: a machine check id defined by `critique_checks`, or `judged:<name>`
for an item only root can answer (without a critique-review it is not_run, never a pass). A threshold is named by
reference (`"module.CONSTANT"`), never typed as a number, and resolves through `rubric.resolve_ref`. A `label`
expectation is blocking and is never waivable or auto-fixed. Pure: no clock, no network."""
import json
import re
from pathlib import Path

from . import rubric

SCHEMA = "eav.critique-expectations/1"
PATH = Path(__file__).resolve().parents[2] / "references" / "critique-expectations.json"
DIMENSIONS = ("voice", "score", "transitions", "picture", "retention", "packaging", "continuity", "captions", "labels")
HOW = ("machine", "judged")
MACHINE_CHECKS = ("shot_length_band", "loop_reuse", "voice_music_margin", "transition_gaps", "score_variety", "caption_cps",
                  "hook_first_30s", "ending_line", "rubric_report", "retention_plan", "benchmark_targets")
JUDGED_PREFIX = "judged:"
# gates a threshold may name besides rubric.REFS (module constants that gate the same checks)
EXTRA_REFS = {"retention.COLD_OPEN_MAX_S": ("retention", "COLD_OPEN_MAX_S"),
              "retention.LOOP_REUSE_MAX": ("retention", "LOOP_REUSE_MAX")}
_REQUIRED = ("id", "dimension", "how", "checks", "label", "blocking")
_ALLOWED = _REQUIRED + ("ask", "thresholds")
_TOP = ("schema", "version", "source", "note", "expectations")
_ID = re.compile(r"^[a-z][a-z_]*(\.[a-z][a-z_]*)+$")
_JUDGED = re.compile(r"^judged:[a-z][a-z_]*$")
_REF = re.compile(r"^[a-z_]+\.[A-Za-z_]+$")


def known_refs() -> tuple:
    return tuple(sorted(set(rubric.REFS) | set(EXTRA_REFS) | {rubric.CAPTION_CPS_REF}))


def resolve_ref(ref: str, **kw):
    """The value a threshold reference names (`lang=` for `languages.caption_cps`). ValueError for anything that is
    not a reference string in the closed set (a bare number included)."""
    if not isinstance(ref, str) or isinstance(ref, bool):
        raise ValueError(f"a threshold is a reference string like 'module.CONSTANT', not {ref!r}")
    if ref in EXTRA_REFS:
        from . import retention
        return getattr(retention, EXTRA_REFS[ref][1])
    return rubric.resolve_ref(ref, **kw)


def _check_ref(ref, where):
    if not isinstance(ref, str) or not _REF.match(ref):
        raise ValueError(f"{where}: a threshold is a reference string like 'module.CONSTANT', not {ref!r}")
    if ref not in known_refs():
        raise ValueError(f"{where}: unknown threshold reference {ref!r} (known: {', '.join(known_refs())})")


def _validate_one(e, seen):
    if not isinstance(e, dict):
        raise ValueError(f"expectation is not an object: {e!r}")
    eid = e.get("id")
    where = f"expectation {eid!r}"
    unknown = sorted(set(e) - set(_ALLOWED))
    if unknown:
        raise ValueError(f"{where}: unknown key(s) {', '.join(unknown)}")
    missing = [k for k in _REQUIRED if k not in e]
    if missing:
        raise ValueError(f"{where}: missing key(s) {', '.join(missing)}")
    if not isinstance(eid, str) or not _ID.match(eid):
        raise ValueError(f"{where}: id must be a dotted lowercase name")
    if eid in seen:
        raise ValueError(f"duplicated expectation id {eid!r}")
    seen.add(eid)
    if e["dimension"] not in DIMENSIONS:
        raise ValueError(f"{where}: unknown dimension {e['dimension']!r} (known: {', '.join(DIMENSIONS)})")
    if e["how"] not in HOW:
        raise ValueError(f"{where}: how must be one of {', '.join(HOW)}")
    for k in ("label", "blocking"):
        if not isinstance(e[k], bool):
            raise ValueError(f"{where}: {k} must be true or false")
    if e["label"] and not e["blocking"]:
        raise ValueError(f"{where}: a label expectation must be blocking (labels are never waivable)")
    checks = e["checks"]
    if not isinstance(checks, list) or not checks or not all(isinstance(c, str) for c in checks):
        raise ValueError(f"{where}: checks is a non-empty list of check ids")
    if len(set(checks)) != len(checks):
        raise ValueError(f"{where}: duplicated check id")
    for c in checks:
        if c.startswith(JUDGED_PREFIX):
            if not _JUDGED.match(c):
                raise ValueError(f"{where}: malformed judged check id {c!r}")
            if e["how"] != "judged":
                raise ValueError(f"{where}: {c!r} is a judged check but how is {e['how']!r}")
        elif c not in MACHINE_CHECKS:
            raise ValueError(f"{where}: check id {c!r} is neither a known check ({', '.join(MACHINE_CHECKS)}) nor "
                             f"'judged:<name>'")
        elif e["how"] != "machine":
            raise ValueError(f"{where}: {c!r} is a machine check but how is {e['how']!r}")
    if e["how"] == "judged" and not isinstance(e.get("ask"), str):
        raise ValueError(f"{where}: a judged expectation carries the question it asks (ask)")
    th = e.get("thresholds", {})
    if not isinstance(th, dict):
        raise ValueError(f"{where}: thresholds is an object of name -> reference")
    for name, ref in th.items():
        _check_ref(ref, f"{where} threshold {name!r}")


def validate(doc) -> list:
    """The expectations of a parsed document, or ValueError."""
    if not isinstance(doc, dict):
        raise ValueError("the expectations document is not an object")
    unknown = sorted(set(doc) - set(_TOP))
    if unknown:
        raise ValueError(f"unknown top-level key(s) {', '.join(unknown)}")
    if doc.get("schema") != SCHEMA:
        raise ValueError(f"schema must be {SCHEMA!r}")
    items = doc.get("expectations")
    if not isinstance(items, list) or not items:
        raise ValueError("expectations must be a non-empty list")
    seen = set()
    for e in items:
        _validate_one(e, seen)
    missing = [d for d in DIMENSIONS if not any(e["dimension"] == d for e in items)]
    if missing:
        raise ValueError(f"no expectation for dimension(s) {', '.join(missing)}")
    return [dict(e) for e in items]


def load(path=None) -> list:
    """The validated expectations (default: the shipped file). ValueError for any rule above."""
    try:
        doc = json.loads(Path(path or PATH).read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise ValueError(f"the expectations file is not valid JSON: {e}") from None
    return validate(doc)
