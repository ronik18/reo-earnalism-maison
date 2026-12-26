"""yield-report: what a title's reviewed candidate pictures cost, and whether another seed of the same prompt helps.

A sheets, stills or edit job makes several candidates per subject from one prompt (seed, seed + 1, ...). This report
counts, from the title's own records, how many candidates were made, reviewed, had a high-severity defect, were clean
and were picked, what the job cost where the ledger shows it, and how often a later candidate is free of a high defect
when the first one has one. Reads only; nothing is written and nothing is inferred where a record is silent.

Where every field comes from (`title_yield(root)`; a row is one reviewed job, or one job kind over its reviewed jobs):

  job, kind       <root>/record.json artifacts[] of kind sheets, stills or edit whose file name is <key>--c<N>.png:
                  meta.job_id, and meta.job_kind (the artifact's own kind when meta has none)
  made            those artifacts, counted
  reviewed        made candidates whose sha256 is a key of <root>/review/still-review.json records
  high            reviewed candidates with a defect whose severity is "high" (records[sha].defects[].severity)
  no_high         reviewed candidates with no such defect (they may carry medium or low defects)
  clean           reviewed candidates whose records[sha].verdict is "clean"
  picked          made candidates whose sha256 is frozen in <root>/refs/refs.json (anchors/plates[].sha256), or that a
                  record.json event stage "pick", result "recorded" names (detail.job_id, detail.choices {key: N or
                  {"candidate": N}})
  units           the job's settled rows of the allowance ledger, key `units` summed (Colab compute units). The ledger is
                  the rows passed in, else the file record.json's `ledger` names (relative to the root). A row counts
                  when its job_id is the job's, its state is "settled" and its title, when it has one, is the record's
                  title_slug. null when no such row exists
  usd             the same rows' key `usd` summed (a Modal run's dollars); null when no row carries one
  units_equivalent  units + 10 x usd: the ledger's own cu_equivalent convention (one dollar counted as ten units), so that
                  a job run on either route has one cost figure; null when the ledger shows nothing for the job
  units_per_clean, units_per_no_high   units_equivalent / clean and / no_high; null when the divisor is 0 or the ledger
                  shows nothing. In a kind row only the jobs the ledger shows are divided (their units by their own
                  candidates): jobs_in_ledger of jobs
  concordance     over the subjects (one key of one job) with 2 candidates or more, all reviewed; the first candidate
                  is the lowest N. after_high: the later candidates of the subjects whose first has a high defect
                  (pairs), how many of them have none (no_high) and the share p = P(another candidate has no high
                  defect | the first has one). after_no_high: the same where the first has none. p is null when there
                  are no pairs

What the records leave ambiguous is said in `notes` and printed: a reserved ledger row is a reservation, not spend, and
is left out; still-review.json keeps one record per file, so a count is of the last review of each file; a pick event
without a job id is not counted; a batch canon review kept outside still-review.json is not read.

`advice(report)` says something only for a kind with at least 30 such subjects (FLOOR); below that it says how many
there are. RARELY (0.2) is the share under which more seeds are said to rarely help.
"""
import json
import re
from pathlib import Path

SCHEMA = "eav.yield-report/1"
KINDS = ("sheets", "stills", "edit")          # the artifact kinds whose files are candidates
FLOOR = 30                                    # subjects a kind needs before any advice
RARELY = 0.2
USD_UNITS = 10.0                              # the ledger's cu_equivalent: one dollar counted as ten units
_CAND = re.compile(r"^(.*?)--c(\d+)\.png$")
COUNTS = ("made", "reviewed", "high", "no_high", "clean", "picked")


def _json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def read_ledger(path) -> list:
    """The job rows of an allowance ledger file (a JSON list; its month blocks are left out)."""
    doc = _json(path)
    return [r for r in doc if isinstance(r, dict) and "job_id" in r] if isinstance(doc, list) else []


def _picked(rec, root) -> tuple:
    """(frozen sha256s, {(job, key, N)} of the pick events, pick events without a job id)."""
    frozen, named, loose = set(), set(), 0
    refs = Path(root) / "refs" / "refs.json"
    if refs.is_file():
        doc = _json(refs)
        for part in ("anchors", "plates"):
            for v in (doc.get(part) or {}).values():
                if isinstance(v, dict) and v.get("sha256"):
                    frozen.add(v["sha256"])
    for e in rec.get("events") or []:
        if e.get("stage") != "pick" or e.get("result") != "recorded":
            continue
        d = e.get("detail") or {}
        if not d.get("job_id"):
            loose += 1
            continue
        for key, c in (d.get("choices") or {}).items():
            c = c.get("candidate") if isinstance(c, dict) else c
            if isinstance(c, int) and not isinstance(c, bool):
                named.add((d["job_id"], key, c))
    return frozen, named, loose


def candidates(root) -> tuple:
    """([{job, kind, key, c, reviewed, high, clean, picked}], pick events without a job id) of a title root."""
    root = Path(root)
    if not (root / "record.json").is_file():
        raise ValueError(f"{root / 'record.json'} is not there: yield-report reads a title root")
    rec = _json(root / "record.json")
    review = root / "review" / "still-review.json"
    records = (_json(review).get("records") or {}) if review.is_file() else {}
    frozen, named, loose = _picked(rec, root)
    out = []
    for a in rec.get("artifacts") or []:
        m = _CAND.match(str(a.get("path", "")).rsplit("/", 1)[-1]) if a.get("kind") in KINDS else None
        if not m:
            continue
        meta = a.get("meta") or {}
        job, key, c = meta.get("job_id"), m.group(1), int(m.group(2))
        r = records.get(a.get("sha256"))
        high = any(d.get("severity") == "high" for d in (r or {}).get("defects") or [])
        out.append({"job": job, "kind": meta.get("job_kind") or a["kind"], "key": key, "c": c,
                    "reviewed": r is not None, "high": r is not None and high,
                    "clean": r is not None and r.get("verdict") == "clean",
                    "picked": a.get("sha256") in frozen or (job, key, c) in named})
    return out, loose


def _share(n, d):
    return round(n / d, 3) if d else None


def _concordance(cands) -> dict:
    groups = {}
    for c in cands:
        groups.setdefault((c["job"], c["key"]), []).append(c)
    tally = {"subjects": 0, "first_high": 0, "first_no_high": 0}
    after = {True: [0, 0], False: [0, 0]}             # first is high: [pairs, later candidates with no high defect]
    for g in groups.values():
        if len(g) < 2 or not all(c["reviewed"] for c in g):
            continue
        g = sorted(g, key=lambda c: c["c"])
        tally["subjects"] += 1
        tally["first_high" if g[0]["high"] else "first_no_high"] += 1
        after[g[0]["high"]][0] += len(g) - 1
        after[g[0]["high"]][1] += sum(1 for c in g[1:] if not c["high"])
    for name, first in (("after_high", True), ("after_no_high", False)):
        pairs, ok = after[first]
        tally[name] = {"pairs": pairs, "no_high": ok, "p": _share(ok, pairs)}
    return tally


def _counts(cands) -> dict:
    rev = [c for c in cands if c["reviewed"]]
    return {"made": len(cands), "reviewed": len(rev), "high": sum(c["high"] for c in rev),
            "no_high": sum(not c["high"] for c in rev), "clean": sum(c["clean"] for c in rev),
            "picked": sum(c["picked"] for c in cands)}


def _cost(rows, counts) -> dict:
    """The cost fields from the settled rows of the jobs counted in `counts` (None rows: the ledger shows nothing)."""
    if not rows:
        return {"units": None, "usd": None, "units_equivalent": None, "units_per_clean": None, "units_per_no_high": None}
    units = sum(float(r.get("units") or 0) for r in rows)
    paid = [float(r["usd"]) for r in rows if r.get("usd")]
    both = units + USD_UNITS * sum(paid)
    return {"units": round(units, 3), "usd": round(sum(paid), 3) if paid else None, "units_equivalent": round(both, 3),
            "units_per_clean": round(both / counts["clean"], 3) if counts["clean"] else None,
            "units_per_no_high": round(both / counts["no_high"], 3) if counts["no_high"] else None}


def title_yield(root, ledger_rows=None) -> dict:
    """The report of one title root (see the module doc for every field's source). `ledger_rows` are the allowance
    ledger's job rows; None reads the ledger record.json names, and says so in `notes` when there is none."""
    root = Path(root)
    cands, loose = candidates(root)
    rec = _json(root / "record.json")
    slug = rec.get("title_slug")
    notes = []
    if ledger_rows is None:
        pinned = rec.get("ledger")
        path = root / pinned if isinstance(pinned, str) and pinned else None
        if path is not None and path.is_file():
            ledger_rows = read_ledger(path)
        else:
            ledger_rows = []
            notes.append("the ledger was not read ("
                         + (f"{path} is not there" if path is not None else "record.json names none")
                         + "): no units are shown")
    settled, reserved = {}, set()
    for r in ledger_rows:
        if not isinstance(r, dict) or (r.get("title") and slug and r["title"] != slug):
            continue
        if r.get("state") == "settled":
            settled.setdefault(r.get("job_id"), []).append(r)
        else:
            reserved.add(r.get("job_id"))
    by_job = {}
    for c in cands:
        by_job.setdefault(c["job"], []).append(c)
    reviewed = {j: g for j, g in by_job.items() if any(c["reviewed"] for c in g)}
    jobs = []
    for job in sorted(reviewed, key=str):
        g = reviewed[job]
        counts = _counts(g)
        jobs.append({"job": job, "kind": g[0]["kind"], **counts, **_cost(settled.get(job), counts),
                     "concordance": _concordance(g)})
    kinds = []
    for kind in sorted({j["kind"] for j in jobs}):
        mine = [j["job"] for j in jobs if j["kind"] == kind]
        shown = [j for j in mine if settled.get(j)]
        every = [c for j in mine for c in reviewed[j]]
        cost = _cost([r for j in shown for r in settled[j]], _counts([c for j in shown for c in reviewed[j]]))
        kinds.append({"kind": kind, "jobs": len(mine), "jobs_in_ledger": len(shown), **_counts(every), **cost,
                      "concordance": _concordance(every)})
        if 0 < len(shown) < len(mine):
            notes.append(f"{kind}: the ledger shows settled units for {len(shown)} of {len(mine)} reviewed job(s); the "
                         "units per candidate divide those jobs' units by those jobs' own candidates")
    held = sorted(str(j) for j in reviewed if j in reserved and not settled.get(j))
    if held or any(j in reserved for j in reviewed):
        notes.append("a reserved ledger row is a reservation, not spend, and is left out"
                     + (f"; reserved only, so no units are shown: {', '.join(held)}" if held else ""))
    if loose:
        notes.append(f"{loose} pick event(s) name no job and are not counted as picks")
    notes.append("review/still-review.json keeps one record per file: each count is of the file's last review; a batch "
                 "review kept in another file is not read")
    return {"schema": SCHEMA, "root": str(root), "title": slug or root.name, "jobs": jobs, "kinds": kinds,
            "jobs_not_reviewed": sorted(str(j) for j in by_job if j not in reviewed), "notes": notes}


def advice(report) -> list:
    """Plain sentences per job kind, only where the counts carry them: nothing but the count below FLOOR subjects."""
    out = []
    for k in report["kinds"]:
        c = k["concordance"]
        n, after = c["subjects"], c["after_high"]
        if n < FLOOR:
            out.append(f"{k['kind']}: not enough reviewed subjects ({n})")
        elif not after["pairs"]:
            out.append(f"{k['kind']}: no first candidate had a high defect in {n} subjects: nothing to say about more seeds")
        elif after["p"] < RARELY:
            out.append(f"more seeds of the same prompt rarely help for {k['kind']}: revise the brief instead of adding "
                       f"candidates (where the first candidate had a high defect, another had none in {after['no_high']} "
                       f"of {after['pairs']} cases, {after['p']}; {n} subjects)")
        else:
            out.append(f"{k['kind']}: where the first candidate had a high defect, another had none in {after['no_high']} "
                       f"of {after['pairs']} cases ({after['p']}; {n} subjects): no advice at this rate")
    return out


def _cell(v) -> str:
    return "-" if v is None else f"{v:g}" if isinstance(v, float) else str(v)


def _table(head, rows) -> list:
    rows = [[_cell(v) for v in r] for r in rows]
    wide = [max(len(str(x)) for x in col) for col in zip(head, *rows)]
    return ["  " + "  ".join(str(x).ljust(w) for x, w in zip(r, wide)).rstrip() for r in [head] + rows]


def lines(report) -> list:
    """The report as text: a table per reviewed job, one per job kind, the notes and the advice. "-" is a figure the
    records do not give."""
    tail = ("made", "reviewed", "high", "no_high", "clean", "picked", "units", "usd", "units_eq", "per_clean",
            "per_no_high", "subjects", "p_ok_after_high", "p_ok_after_ok")

    def cells(r):
        c = r["concordance"]

        def p(part):
            return "-" if part["p"] is None else f"{part['p']:g} ({part['no_high']}/{part['pairs']})"
        return [*(r[k] for k in COUNTS), r["units"], r["usd"], r["units_equivalent"], r["units_per_clean"],
                r["units_per_no_high"], c["subjects"], p(c["after_high"]), p(c["after_no_high"])]

    out = [f"yield-report {report['title']} ({report['root']}): {len(report['jobs'])} reviewed job(s), "
           f"{len(report['jobs_not_reviewed'])} job(s) with candidates and no review"]
    if report["jobs"]:
        out.append("per reviewed job:")
        out += _table(("job", "kind") + tail, [[j["job"], j["kind"], *cells(j)] for j in report["jobs"]])
        out.append("per job kind (reviewed jobs only; jobs is those the ledger shows / all):")
        out += _table(("kind", "jobs") + tail,
                      [[k["kind"], f"{k['jobs_in_ledger']}/{k['jobs']}", *cells(k)] for k in report["kinds"]])
        out.append("  units_eq = units + 10 x usd; per_clean and per_no_high = units_eq per clean candidate and per "
                   "candidate with no high defect; p_ok_after_high = share of later candidates with no high defect where "
                   "the first candidate has one (count/pairs); \"-\" = not in the records")
    out += [f"note: {n}" for n in report["notes"]]
    out += [f"advice: {a}" for a in advice(report)]
    return out
