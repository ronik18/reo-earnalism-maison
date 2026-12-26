"""viewer-coverage: for one title, which rows of the viewer rubric (references/viewer-rubric.json) have left a record.

It reports COVERAGE ONLY. It is not a viewer score, it does not say a check passed, and it measures nothing new: it
reads the title's record.json (events and artifacts) and a few report files, and says for each rubric row whether the
command or sitting that enforces it has left any record for this title.

  status          meaning
  evidence        at least one of the row's commands or its sitting left a record (the report says which and when)
  no_evidence     every command of the row is tracked below and none left a record: the row is unassessed for this title
  not_tracked     this report has no probe for the row's command or sitting: it cannot say (never read as "missing")
  proposed        the rubric itself says nothing enforces the row yet (enforced_by none)
  not_applicable  the row is not for the category asked for (--category)

A probe is one of ("event", stage, result or None), ("artifact", kind) or ("file", glob under the root). The tables hold
only names this toolkit really writes (a test checks each event stage and artifact kind against the code); a command
that writes its result somewhere this table does not name is `not_tracked` until a probe is added here.

No clock, no network, never writes.
"""
import json
from pathlib import Path

RUBRIC = Path(__file__).resolve().parents[2] / "references" / "viewer-rubric.json"
STATUSES = ("evidence", "no_evidence", "not_tracked", "proposed", "not_applicable")
NOTICE = ("Coverage only: a row with evidence means its command or sitting left a record for this title, not that it "
          "passed, and no row here is a viewer score.")

# what each enforcing command leaves behind
COMMAND_PROBES = {
    "make": [("event", "make", None)],
    "init": [("event", "init", "ok"), ("artifact", "source")],
    "rebase-source": [("event", "rebase_source", "ok"), ("artifact", "source_rebase")],
    "import-take": [("event", "import", "takes_checked"), ("artifact", "take_script")],
    "plan-shots": [("artifact", "shot_list")],
    "episodes": [("event", "episodes", None), ("artifact", "episodes_plan")],
    "import": [("event", "import", "accepted")],
    "pick": [("event", "pick", "recorded"), ("artifact", "stills_pick")],
    "film": [("event", "film", "assembled"), ("artifact", "film")],
    "reel": [("event", "reel", None), ("artifact", "reel")],
    "qc": [("event", "qc", None), ("artifact", "qc_report")],
    "check-candidates": [("file", "review/check-*.json")],
    "refpipe-freeze": [("event", "refs", "frozen")],
    "touchup": [("artifact", "touchup")],
    "still-review": [("event", "quality", "still_review_recorded"), ("file", "review/still-review.json")],
    "film-score": [("event", "quality", "film_scored")],
    "shot-score": [("event", "quality", "scored")],
    "motiongate": [("artifact", "motion_gate")],
    "social": [("event", "social", "kit_written"), ("artifact", "social_kit")],
    "bundle-audio": [("event", "bundle_audio", None)],
    "preview": [("event", "preview", "cut")],
    "voicecheck": [("artifact", "voicecheck_profile")],
}
# what each named sitting leaves behind
SITTING_PROBES = {
    "owner_sitting": [("event", "owner_sitting", "recorded")],
    "critique_review": [("event", "critique", None)],
    "owner_listen": [("file", "review/owner-listen-*"), ("file", "review/independent/*.json")],
}


def load_rubric(path=None) -> dict:
    return json.loads(Path(path or RUBRIC).read_text(encoding="utf-8"))


def _hit(probe, record, root) -> dict | None:
    """What one probe found: {probe, count, last?, results?} or None."""
    kind = probe[0]
    if kind == "event":
        _, stage, result = probe
        rows = [e for e in record.get("events") or [] if e.get("stage") == stage and result in (None, e.get("result"))]
        if not rows:
            return None
        out = {"probe": f"event {stage}" + (f"/{result}" if result else ""), "count": len(rows),
               "last": max((str(e.get("at") or "") for e in rows), default="")}
        if result is None:
            tally = {}
            for e in rows:
                tally[str(e.get("result"))] = tally.get(str(e.get("result")), 0) + 1
            out["results"] = dict(sorted(tally.items()))
        return out
    if kind == "artifact":
        rows = [a for a in record.get("artifacts") or [] if a.get("kind") == probe[1]]
        return {"probe": f"artifact {probe[1]}", "count": len(rows)} if rows else None
    found = sorted(p for p in Path(root).glob(probe[1]))
    return {"probe": f"file {probe[1]}", "count": len(found)} if found else None


def _row(criterion, record, root, category) -> dict:
    enforced = criterion.get("enforced_by") or {}
    out = {"id": criterion["id"], "dimension": criterion.get("dimension"), "kind": criterion.get("kind"),
           "enforced_by": enforced.get("type"), "found": [], "untracked": []}
    if category and category not in (criterion.get("categories") or []):
        return {**out, "status": "not_applicable"}
    if enforced.get("type") == "none":
        return {**out, "status": "proposed"}
    if enforced.get("type") == "human":
        names, table = [enforced.get("sitting")], SITTING_PROBES
    else:
        names, table = list(enforced.get("cli") or []), COMMAND_PROBES
    for name in names:
        if name not in table:
            out["untracked"].append(name)
            continue
        for probe in table[name]:
            hit = _hit(probe, record, root)
            if hit:
                out["found"].append({"by": name, **hit})
    if out["found"]:
        out["status"] = "evidence"
    elif out["untracked"]:
        out["status"] = "not_tracked"
    else:
        out["status"] = "no_evidence"
    return out


def coverage(root, category=None, rubric=None) -> dict:
    """The coverage of one title root: {root, category, rubric_version, notice, counts: {status: n}, rows: [...]}.
    `category` (a key of the rubric's `categories`) leaves the other categories' rows as not_applicable; without it
    every row is reported. ValueError names an unknown category or a root without record.json."""
    rubric = rubric if rubric is not None else load_rubric()
    if category is not None and category not in rubric.get("categories", {}):
        raise ValueError(f"category {category!r} is not one of {', '.join(sorted(rubric.get('categories', {})))}")
    path = Path(root) / "record.json"
    if not path.is_file():
        raise ValueError(f"{path} does not exist: viewer-coverage reads a title root")
    record = json.loads(path.read_text(encoding="utf-8"))
    rows = [_row(c, record, root, category) for c in rubric.get("criteria") or []]
    counts = {s: sum(1 for r in rows if r["status"] == s) for s in STATUSES}
    return {"root": str(root), "category": category, "rubric_version": rubric.get("version"), "notice": NOTICE,
            "counts": counts, "rows": rows}


def lines(report) -> list:
    """The report as text lines, grouped by status, hard gates first inside each group."""
    c = report["counts"]
    out = [f"viewer-coverage {report['root']}"
           + (f" (category {report['category']})" if report["category"] else " (every category)")
           + f", rubric version {report['rubric_version']}: {len(report['rows'])} row(s): "
           + ", ".join(f"{s.replace('_', ' ')} {c[s]}" for s in STATUSES if c[s]),
           report["notice"]]
    for status in STATUSES:
        rows = sorted((r for r in report["rows"] if r["status"] == status), key=lambda r: (r["kind"] != "hard_gate", r["id"]))
        if not rows or status == "not_applicable":
            continue
        out.append(f"{status.replace('_', ' ')} ({len(rows)}):")
        for r in rows:
            line = f"  {r['id']} [{r['kind']}]"
            if status == "evidence":
                bits = []
                for f in r["found"]:
                    bit = f"{f['by']}: {f['probe']} x{f['count']}"
                    if f.get("results"):
                        bit += " (" + ", ".join(f"{k} {v}" for k, v in f["results"].items()) + ")"
                    if f.get("last"):
                        bit += f", last {f['last'][:10]}"
                    bits.append(bit)
                line += " " + "; ".join(bits)
                if r["untracked"]:
                    line += f"; no probe for {', '.join(r['untracked'])}"
            elif status == "not_tracked":
                line += f" no probe for {', '.join(str(n) for n in r['untracked'])}"
            out.append(line)
    return out
