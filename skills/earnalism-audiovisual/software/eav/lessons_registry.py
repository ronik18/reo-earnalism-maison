"""The lessons registry: every mistake a critique round, a gate or an owner review has found becomes one entry that names the
gate that stops it next time (references/lessons-registry.json). Prose lessons (references/lessons.md) are read by people;
this file is read by the code, so a lesson with no enforcement shows up as owed instead of being forgotten.

  entry  {id, date, title, what, evidence, covers: [critique expectation ids it answers], gate: {kind, ref} | null,
          stages?: of a `filmcheck.<name>` policy gate only: where `eav film-check --stage` runs it,
          status: "gated" | "open" | "retired", defect_kind?: a kind of references/defect-kinds.json | null,
          basis?: "symptom" | "verified_cause", cause?: {cause, verified_by, evidence, note?},
          scope?: "title" | "series" | "global", scope_ref?: the title or series it holds for,
          reviewed_by?: who reviewed the evidence, promoted_by?: who made it a lesson,
          retired?: {date, reason, by}}
  gate kinds  check        a machine check id in critique_expect.MACHINE_CHECKS
              lint         a shotlint code (L14 ...) named in shotlint's docstring
              expectation  an expectation id of references/critique-expectations.json
              test         a "path::test_name" under software/tests that exists
              policy       a "module.attr" that imports and exists (a function or constant in eav)
  rules       a gated lesson names a gate that resolves; an open lesson names none and says what is owed; ids are unique.
              A lesson that names a `defect_kind` names a real one (a gated one pays that kind's owed hold, so a
              misspelt kind would pay nothing and say nothing). `basis` says what the lesson rests on: "symptom" (what
              was seen; the default reading of a lesson without one) or "verified_cause", which must then carry the
              `cause` a person verified, with who verified it and where the evidence is (defects.cause_problem). A
              lesson is written by root from recurring incidents: eav learn only ever proposes one, open, with its
              incident count, and defects.owed asks for none below two incidents.
              Attribution and reach (15 Dec 2026), all optional and checked when given: `scope` says where the lesson
              holds (a lesson without one is read as "global": the registry ships with the skill and is read for every
              title); "title" and "series" name which one in `scope_ref`, "global" names none. `reviewed_by` and
              `promoted_by` are names, never empty. A lesson is withdrawn by status "retired" with `retired`: the day
              (YYYY-MM-DD), the reason and who decided; the entry stays in the file as the record. A retired lesson
              keeps its gate text but covers nothing and pays no hold (`owed`, defects.owed read "gated" only), and
              `retired` on a lesson that is not retired is a fault. Entries written before these fields carry none.

`problems()` is [] for a healthy registry (the test suite asserts it). `owed(failing)` is the failing critique expectation
ids no gated lesson covers: the critique report lists them as `lessons_owed`, and root adds the entry (with its gate) before
the next round, which is how the same fault is not met twice. No clock, no network, never writes."""
import importlib
import json
from datetime import datetime
from pathlib import Path

SCHEMA = "eav.lessons-registry/1"
KINDS = ("check", "lint", "expectation", "test", "policy")
BASES = ("symptom", "verified_cause")   # what a lesson rests on: what was seen, or a cause a person verified
SCOPES = ("title", "series", "global")  # where a lesson holds; one without a scope is read as global
STATUSES = ("gated", "open", "retired")
SKILL = Path(__file__).resolve().parents[2]
PATH = SKILL / "references" / "lessons-registry.json"


def load(path=None) -> dict:
    return json.loads(Path(path or PATH).read_text(encoding="utf-8"))


def _gate_problem(gate) -> str | None:
    if not isinstance(gate, dict) or gate.get("kind") not in KINDS or not isinstance(gate.get("ref"), str):
        return f"a gate is {{kind: one of {', '.join(KINDS)}, ref: text}}"
    kind, ref = gate["kind"], gate["ref"]
    if kind == "check":
        from . import critique_expect
        return None if ref in critique_expect.MACHINE_CHECKS else f"check {ref!r} is not a machine check"
    if kind == "lint":
        from . import shotlint
        return None if f" {ref} " in f" {(shotlint.__doc__ or '').replace('?', ' ')} " else f"lint code {ref!r} is not in shotlint"
    if kind == "expectation":
        doc = json.loads((SKILL / "references" / "critique-expectations.json").read_text(encoding="utf-8"))
        return None if any(e["id"] == ref for e in doc["expectations"]) else f"expectation {ref!r} does not exist"
    if kind == "test":
        rel, _, name = ref.partition("::")
        p = SKILL / "software" / rel
        return None if p.is_file() and f"def {name}(" in p.read_text(encoding="utf-8") else f"test {ref!r} does not exist"
    mod, _, attr = ref.rpartition(".")
    try:
        return None if hasattr(importlib.import_module(f"eav.{mod}" if not mod.startswith("eav") else mod), attr) \
            else f"policy {ref!r} does not exist"
    except ImportError:
        return f"policy {ref!r}: module {mod!r} does not import"


def problems(doc=None) -> list:
    """What is wrong with the registry: [] when every entry is well formed and every gated entry's gate resolves."""
    doc = doc if doc is not None else load()
    out, seen = [], set()
    if doc.get("schema") != SCHEMA:
        out.append(f"schema is {doc.get('schema')!r}, not {SCHEMA!r}")
    for e in doc.get("lessons") or []:
        lid = e.get("id")
        if not isinstance(lid, str) or lid in seen:
            out.append(f"lesson id {lid!r} is missing or repeated")
        seen.add(lid)
        for k in ("date", "title", "what", "evidence"):
            if not isinstance(e.get(k), str) or not e[k].strip():
                out.append(f"{lid}: {k} is empty")
        if e.get("status") == "gated":
            msg = _gate_problem(e.get("gate"))
            if msg:
                out.append(f"{lid}: {msg}")
        elif e.get("status") == "open":
            if e.get("gate") is not None:
                out.append(f"{lid}: an open lesson names no gate")
        elif e.get("status") != "retired":
            out.append(f"{lid}: status is {e.get('status')!r}, not one of {', '.join(STATUSES)}")
        out += [f"{lid}: {m}" for m in _attribution_problems(e)]
        out += [f"{lid}: {m}" for m in _stage_problems(e)]
        if not isinstance(e.get("covers"), list):
            out.append(f"{lid}: covers is a list of critique expectation ids")
        if e.get("defect_kind") is not None or "basis" in e or "cause" in e:
            out += [f"{lid}: {m}" for m in _learning_problems(e)]
    return out


def _stage_problems(e) -> list:
    """A film check (gate `filmcheck.<name>`) names the stages it runs at, and only a film check does."""
    from . import filmcheck
    is_check = str((e.get("gate") or {}).get("ref")).startswith("filmcheck.")
    stages = e.get("stages")
    if stages is None:
        return ["a film check names its stages"] if is_check else []
    if not is_check or not isinstance(stages, list) or not stages or set(stages) - set(filmcheck.STAGES):
        return [f"stages belongs to a filmcheck gate and lists some of {', '.join(filmcheck.STAGES)}"]
    return []


def _text(v) -> bool:
    return isinstance(v, str) and bool(v.strip())


def _attribution_problems(e) -> list:
    """What is wrong with a lesson's reach, attribution and retirement (all optional; checked when given)."""
    out = []
    if "scope" in e or "scope_ref" in e:
        scope = e.get("scope")
        if scope not in SCOPES:
            out.append(f"scope is {scope!r}, not one of {', '.join(SCOPES)}")
        elif scope == "global" and "scope_ref" in e:
            out.append("a global lesson names no scope_ref")
        elif scope != "global" and not _text(e.get("scope_ref")):
            out.append(f"scope {scope} needs scope_ref: which {scope} it holds for")
    for k in ("reviewed_by", "promoted_by"):
        if k in e and not _text(e[k]):
            out.append(f"{k} is empty: name who, or leave the field out")
    retired = e.get("retired")
    if e.get("status") == "retired":
        if not isinstance(retired, dict) or not all(_text(retired.get(k)) for k in ("date", "reason", "by")):
            out.append("a retired lesson needs retired: {date, reason, by}")
        else:
            try:
                good = datetime.strptime(retired["date"], "%Y-%m-%d").strftime("%Y-%m-%d") == retired["date"]
            except ValueError:
                good = False
            if not good:
                out.append(f"retired.date {retired['date']!r} is not a YYYY-MM-DD day")
            elif _text(e.get("date")) and retired["date"] < e["date"]:
                out.append("retired.date is before the lesson's own date")
    elif "retired" in e:
        out.append(f"retired is given but the status is {e.get('status')!r}: say status retired, or leave it out")
    return out


def scope_of(e) -> str:
    """Where a lesson holds: its `scope`, or "global" for an entry written without one."""
    return e.get("scope", "global")


def _learning_problems(e) -> list:
    """What is wrong with a lesson's link to the defect ledger: its defect_kind, basis and verified cause."""
    from . import defects
    out = []
    if e.get("defect_kind") is not None and e["defect_kind"] not in defects.kinds():
        out.append(f"defect_kind {e['defect_kind']!r} is not a kind of references/defect-kinds.json")
    basis = e.get("basis", "symptom")
    if basis not in BASES:
        out.append(f"basis is {basis!r}, not one of {', '.join(BASES)}")
    elif basis == "verified_cause":
        why = defects.cause_problem(e.get("cause"), defects.causes())
        if why:
            out.append(f"basis verified_cause needs its cause: {why}")
    elif "cause" in e:
        out.append("a cause is given but the basis is symptom: say basis verified_cause, or leave the cause out")
    return out


def open_lessons(doc=None) -> list:
    return [e["id"] for e in (doc if doc is not None else load()).get("lessons") or [] if e.get("status") == "open"]


def owed(failing, doc=None) -> list:
    """The failing critique expectation ids (the part of a finding id before ':') that no gated lesson covers, sorted."""
    doc = doc if doc is not None else load()
    covered = {c for e in doc.get("lessons") or [] if e.get("status") == "gated" for c in e.get("covers") or []}
    return sorted({str(f).split(":")[0] for f in failing} - covered)
