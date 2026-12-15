"""depicts: the advisory per-clause lint L13 (capabilities C1 and C6 of references/sekalnama-study.md).

A shot may carry an optional `depicts` list that names, for each spoken clause of that shot, the visible element that
shows it: [{"clause": "the babus set up a drinking party", "shows": "man with a wine goblet and cane"}]. A spoken
clause of such a shot with no matching entry is advice `L13?`. Advice only: it never refuses, never changes a score,
a plan hash or a cache key. Opt-in: a film in which no shot has `depicts` gets no advice and no extra section.

Where the data lives: the planner input's shots carry `depicts`; `shotplan.plan` keeps it beside the shots as
`sp["depicts"] = {"<shot n>": [...]}` and NOT inside a shot, because a shot's whole dict is what the plan hash
(`shotplan.plan_sha256`) and the render cache key (`film._shot_key`) cover. A hand-built shot that carries `depicts`
itself is read too. The spoken text of a shot is its `sound.vo`, cut into clauses by `retime.clauses` (the one
clause splitter the voice timing uses).
"""
import unicodedata

CODE = "L13?"


def _norm(text) -> str:
    """Lower-cased words only (letters, marks, digits of any script); everything else is a space."""
    t = "".join(ch if unicodedata.category(ch)[0] in "LMN" else " " for ch in str(text).lower())
    return " ".join(t.split())


def spoken_clauses(shot) -> list:
    """The spoken clauses of a shot: its `sound.vo` cut by retime.clauses ([] when it has no words)."""
    from . import retime
    vo = ((shot or {}).get("sound") or {}).get("vo") or ""
    return [c for c, _ in retime.clauses(str(vo))] if str(vo).strip() else []


def _entries(depicts) -> list:
    """[(normalised clause, shows)] of the usable entries; a malformed entry is ignored, never an error."""
    out = []
    for d in depicts if isinstance(depicts, list) else []:
        if isinstance(d, dict) and isinstance(d.get("clause"), str) and isinstance(d.get("shows"), str):
            c = _norm(d["clause"])
            if c and d["shows"].strip():
                out.append((c, d["shows"].strip()))
    return out


def _covered(clause: str, entries: list):
    """The `shows` of the entry matching the clause (equal, or one holds the other, once normalised), else None."""
    c = _norm(clause)
    for e, shows in entries:
        if c and (e == c or e in c or c in e):
            return shows
    return None


def clause_depicts(shot, clauses=None) -> list:
    """[(code, message)] for a shot that HAS a `depicts` list: one L13? per spoken clause with no matching entry.
    `clauses` defaults to the shot's own spoken clauses. A shot without a `depicts` list gets nothing. Never raises."""
    try:
        if not isinstance(shot, dict) or not isinstance(shot.get("depicts"), list):
            return []
        entries = _entries(shot["depicts"])
        todo = spoken_clauses(shot) if clauses is None else list(clauses)
        return [(CODE, f"shot {shot.get('n')}: no depicts entry for the spoken clause \"{c}\" "
                       "(name the visible element that shows it)")
                for c in todo if _covered(str(c), entries) is None]
    except Exception:
        return []


def shot_depicts(sp) -> dict:
    """{shot n: depicts list} for a plan: a shot's own `depicts`, else the plan's `sp["depicts"]` (keyed by n)."""
    held = sp.get("depicts") if isinstance(sp.get("depicts"), dict) else {}
    out = {}
    for s in sp.get("shots") or []:
        d = s.get("depicts") if isinstance(s.get("depicts"), list) else held.get(str(s.get("n")))
        if isinstance(d, list):
            out[s.get("n")] = d
    return out


def advice(sp) -> list:
    """L13? advice for a whole plan: [] unless some shot has a `depicts` list. Never raises."""
    try:
        dep = shot_depicts(sp)
        out = []
        for s in sorted(sp.get("shots") or [], key=lambda x: x["start"]):
            if s.get("n") in dep:
                out += clause_depicts(dict(s, depicts=dep[s["n"]]))
        return out
    except Exception:
        return []


def pairs(sp) -> list:
    """[(shot n, clause, shows)] of every spoken clause that has a depicts entry, in shot order. Never raises."""
    try:
        dep = shot_depicts(sp)
        out = []
        for s in sorted(sp.get("shots") or [], key=lambda x: x["start"]):
            if s.get("n") in dep:
                entries = _entries(dep[s["n"]])
                for c in spoken_clauses(s):
                    shows = _covered(c, entries)
                    if shows is not None:
                        out.append((s["n"], c, shows))
        return out
    except Exception:
        return []


def markdown_section(sp) -> list:
    """The word-to-prop lines for the reviewer's AV script ([] when no shot has depicts data)."""
    try:
        rows = pairs(sp)
        if not shot_depicts(sp):
            return []
        lines = ["", "Word to prop (depicts): the visible element that shows each spoken clause", "",
                 "| Shot | Clause | Shows |", "| --- | --- | --- |"]
        lines += [f"| {n} | {c.replace('|', '/')} | {w.replace('|', '/')} |" for n, c, w in rows]
        gaps = advice(sp)
        if gaps:
            lines += ["", f"{len(gaps)} clause(s) of the shots above have no depicts entry (advice {CODE}, not a hold)."]
        return lines
    except Exception:
        return []
