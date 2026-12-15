"""The lessons registry: every mistake a critique round, a gate or an owner review has found becomes one entry that names the
gate that stops it next time (references/lessons-registry.json). Prose lessons (references/lessons.md) are read by people;
this file is read by the code, so a lesson with no enforcement shows up as owed instead of being forgotten.

  entry  {id, date, title, what, evidence, covers: [critique expectation ids it answers], gate: {kind, ref} | null,
          status: "gated" | "open", defect_kind?: a kind of references/defect-kinds.json | null,
          basis?: "symptom" | "verified_cause", cause?: {cause, verified_by, evidence, note?}}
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

`problems()` is [] for a healthy registry (the test suite asserts it). `owed(failing)` is the failing critique expectation
ids no gated lesson covers: the critique report lists them as `lessons_owed`, and root adds the entry (with its gate) before
the next round, which is how the same fault is not met twice. No clock, no network, never writes."""
import importlib
import json
from pathlib import Path

SCHEMA = "eav.lessons-registry/1"
KINDS = ("check", "lint", "expectation", "test", "policy")
BASES = ("symptom", "verified_cause")   # what a lesson rests on: what was seen, or a cause a person verified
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
        else:
            out.append(f"{lid}: status is {e.get('status')!r}, not gated or open")
        if not isinstance(e.get("covers"), list):
            out.append(f"{lid}: covers is a list of critique expectation ids")
        if e.get("defect_kind") is not None or "basis" in e or "cause" in e:
            out += [f"{lid}: {m}" for m in _learning_problems(e)]
    return out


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
