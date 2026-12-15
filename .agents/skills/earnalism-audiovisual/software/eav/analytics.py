"""analytics: a YouTube Studio CSV export into the weekly report (growth engine design, "Measurement loop").

CSV first, no API, no network. Columns vary between exports and locales, so each field is found by its header's aliases
and any may be missing (its checks are then not_run, never guessed); a UTF-8 BOM, a ';' or tab delimiter, thousands
separators and a decimal comma are read; Studio's "Total" row is skipped. Signups are not in the Studio export: they come
from Maison's `funnel_report` by campaign as an optional {video id or title: signups} map, else they are unknown.

The report (`eav.analytics-report/1`): the per-video table, vanity fingerprints (views at least twice the median with a
short watch: under 25 % viewed or under 30 s, and no signups), the small-sample caution (under 10 videos every difference
is labelled noise) and ONE decision for the week, keep / repackage / stop a format, with its reason. A decision is advice
for the owner; nothing is changed, posted or unpublished.
"""
import csv
import datetime
import io
import json
import re
import statistics
import sys
from pathlib import Path

SCHEMA = "eav.analytics-report/1"
SMALL_SAMPLE = 10
VANITY_VIEWS_X = 2.0
SHORT_PCT, SHORT_S = 25.0, 30.0
STOP_MIN_VIDEOS = 3
FIELDS = {   # field -> header aliases (lower case, spaces collapsed)
    "id": ("content", "video", "video id", "video_id", "id"),
    "title": ("video title", "title"),
    "format": ("format",),
    "impressions": ("impressions",),
    "ctr": ("impressions click-through rate (%)", "impressions ctr", "ctr", "click-through rate"),
    "views": ("views",),
    "avd_s": ("average view duration", "avg view duration", "average view duration (s)"),
    "pct_viewed": ("average percentage viewed (%)", "average percentage viewed", "avg percentage viewed"),
    "subs": ("subscribers gained", "subscribers", "subscribers net change"),
}


def _key(h) -> str:
    return " ".join(str(h or "").replace("\ufeff", "").strip().lower().split())


def number(s, comma_locale=False):
    """'1,234' 1234; '12,5' 12.5; '1.234,5' 1234.5; '3.5%' 3.5; '' None. In a ';'-separated (comma-decimal) export,
    '1.234' is 1234."""
    s = str(s or "").strip().replace("\u00a0", "").replace(" ", "").rstrip("%")
    if not s or s in ("-", "—"):
        return None
    if "," in s and "." in s:
        s = s.replace(",", "") if s.rfind(".") > s.rfind(",") else s.replace(".", "").replace(",", ".")
    elif comma_locale and re.fullmatch(r"-?\d{1,3}(\.\d{3})+", s):
        s = s.replace(".", "")
    elif "," in s:
        s = s.replace(",", "") if re.fullmatch(r"-?\d{1,3}(,\d{3})+", s) else s.replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def seconds(s, comma_locale=False):
    """'0:03:12' or '3:12' or '192' (or '192,5') in seconds."""
    s = str(s or "").strip()
    if ":" in s:
        try:
            parts = [float(p) for p in s.split(":")]
        except ValueError:
            return None
        return float(sum(p * 60 ** i for i, p in enumerate(reversed(parts))))
    return number(s, comma_locale)


def parse(text) -> tuple:
    """([{field: value}], [missing fields]) from the CSV text."""
    text = text.lstrip("\ufeff")
    try:
        dialect = csv.Sniffer().sniff(text.splitlines()[0] if text else ",", delimiters=",;\t")
    except csv.Error:
        dialect = csv.excel
    rows = list(csv.reader(io.StringIO(text), dialect))
    if not rows:
        return [], list(FIELDS)
    head = [_key(h) for h in rows[0]]
    col = {f: next((head.index(a) for a in aliases if a in head), None) for f, aliases in FIELDS.items()}
    out = []
    for r in rows[1:]:
        cell = {f: (r[i] if i is not None and i < len(r) else "") for f, i in col.items()}
        if not any(str(v).strip() for v in r) or cell["id"].strip().lower() == "total":
            continue
        v = {"id": cell["id"].strip() or None, "title": " ".join(cell["title"].split()) or None,
             "format": cell["format"].strip() or None}
        for f in ("impressions", "ctr", "views", "pct_viewed", "subs"):
            v[f] = number(cell[f], dialect.delimiter == ";")
        v["avd_s"] = seconds(cell["avd_s"], dialect.delimiter == ";")
        out.append(v)
    return out, sorted(f for f, i in col.items() if i is None)


def _median(xs):
    xs = [x for x in xs if x is not None]
    return statistics.median(xs) if xs else None


def _signups(v, signups):
    if signups is None:
        return None
    for k in (v["id"], v["title"]):
        if k is not None and k in signups:
            return signups[k]
    return 0


def report(text, signups=None, week=None) -> dict:
    videos, missing = parse(text)
    for v in videos:
        v["signups"] = _signups(v, signups)
    small = len(videos) < SMALL_SAMPLE
    med_views, med_pct, med_ctr = (_median(v[f] for v in videos) for f in ("views", "pct_viewed", "ctr"))
    vanity = []
    for v in videos:
        short = (v["pct_viewed"] is not None and v["pct_viewed"] < SHORT_PCT) or (v["avd_s"] is not None and v["avd_s"] < SHORT_S)
        high = med_views is not None and v["views"] is not None and v["views"] >= VANITY_VIEWS_X * med_views
        if high and short and not v["signups"]:
            vanity.append({"video": v["id"] or v["title"], "why": "high views, short watch, "
                           + ("no signups" if v["signups"] == 0 else "signups unknown")})
    decision = _decide(videos, small, med_pct, med_ctr)
    return {"schema": SCHEMA, "week": week, "videos": videos, "missing_columns": missing,
            "medians": {"views": med_views, "pct_viewed": med_pct, "ctr": med_ctr},
            "vanity": vanity, "small_sample": small,
            "caution": (f"{len(videos)} video(s), fewer than {SMALL_SAMPLE}: every difference here is noise" if small else None),
            "decision": decision}


def _decide(videos, small, med_pct, med_ctr) -> dict:
    if small:
        return {"action": "keep", "target": None,
                "reason": f"fewer than {SMALL_SAMPLE} videos: differences are noise; keep the format and publish more"}
    groups = {}
    for v in videos:
        if v["format"]:
            groups.setdefault(v["format"], []).append(v)
    if med_pct is not None:
        for fmt in sorted(groups):
            vs = groups[fmt]
            pct = _median(v["pct_viewed"] for v in vs)
            if (len(vs) >= STOP_MIN_VIDEOS and pct is not None and pct < 0.5 * med_pct
                    and all(v["signups"] == 0 for v in vs)):
                return {"action": "stop", "target": fmt, "reason": f"format {fmt}: {len(vs)} videos at {pct:g} % viewed, "
                        f"under half the {med_pct:g} % median, and no signups"}
    if med_pct is not None and med_ctr is not None:
        weak = sorted((v for v in videos if v["ctr"] is not None and v["pct_viewed"] is not None
                       and v["ctr"] < 0.75 * med_ctr and v["pct_viewed"] >= med_pct), key=lambda v: (v["ctr"], v["id"] or ""))
        if weak:
            v = weak[0]
            return {"action": "repackage", "target": v["id"] or v["title"],
                    "reason": f"CTR {v['ctr']:g} % under the {med_ctr:g} % median while viewers stay ({v['pct_viewed']:g} % "
                              "viewed): the film holds, the title and thumbnail do not"}
    return {"action": "keep", "target": None, "reason": "no format stands out and no well-watched video is under-clicked"}


def _recorded(log: Path, prefix: str) -> str | None:
    """The `what` of the title log's first analytics row for this week, or None when there is none. A missing log, an
    unreadable one, a blank line, a damaged line or a line that is not an object is skipped, never fatal."""
    try:
        lines = log.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return None
    for line in lines:
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict) and row.get("kind") == "other" and str(row.get("what", "")).startswith(prefix):
            return str(row["what"])
    return None


def _record(root: Path, rep: dict, week: str) -> str:
    """--record: the report to <root>/analytics/<week>.json and ONE decision row in <root>/decisions.jsonl (the row shape
    of scripts/decide.py; its kind list has no analytics kind, so "other"). A week already in the log adds no second row."""
    path = root / "analytics" / f"{week}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rep, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    log = root / "decisions.jsonl"
    prefix = f"analytics {week}:"
    first = _recorded(log, prefix)
    what = f"{prefix} {rep['decision']['action']}" + (f" ({rep['caution']})" if rep["caution"] else "")
    if first is not None:
        old = first[len(prefix):].strip().split(" (")[0]
        new = what[len(prefix):].strip().split(" (")[0]
        note = f"; decision changed {old} to {new}, first row kept" if old != new else ""
        return f"Decision already recorded for {week} in {log}; report rewritten, no second row{note}."
    row = {"at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"), "kind": "other",
           "what": what, "evidence": str(path), "authority": "standing delegation, owner, 5 Dec 2026"}
    with open(log, "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return f"Recorded in {log}: {what}."


def cmd_analytics(args):
    record = getattr(args, "record", False)
    if record and not args.week:
        print("--record needs --week (the row and the report file are named by it)", file=sys.stderr)
        return 2
    raw = Path(args.csv).read_bytes()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("utf-16")
    sign = json.loads(Path(args.signups).read_text(encoding="utf-8")) if args.signups else None
    rep = report(text, sign, week=args.week)
    out = Path(args.out) if args.out else (None if record else Path(args.root) / "make" / "analytics" / f"{args.week or 'week'}.json")
    if out:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(rep, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    print(f"{len(rep['videos'])} video(s); missing columns: {', '.join(rep['missing_columns']) or 'none'}.")
    if rep["caution"]:
        print(f"Caution: {rep['caution']}.")
    for v in rep["vanity"]:
        print(f"Vanity: {v['video']}: {v['why']}.")
    d = rep["decision"]
    print(f"Decision: {d['action']}" + (f" {d['target']}" if d["target"] else "") + f": {d['reason']}.")
    if out:
        print(f"Wrote {out}.")
    if record:
        print(_record(Path(args.root), rep, args.week))
        print("Next: the owner reads the decision; nothing is changed or posted; lessons are still written by root")
        return 0
    print("Next: the owner reads the decision; nothing is changed or posted")
    return 0
