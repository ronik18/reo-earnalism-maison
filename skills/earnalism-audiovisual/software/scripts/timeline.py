#!/usr/bin/env python3
"""Timeline of a title's production, so the next film can be compared with this one on measured numbers.

usage: python3 timeline.py TITLE_ROOT [--write]
       python3 timeline.py TITLE_ROOT --owner "what you did" [--minutes N] [--tries N] [--at ISO] [--note TEXT]
Reads <TITLE_ROOT>/record.json (every stage and job event carries a timestamp) and prints: the whole span; per stage the first
and last event and the count; per job kind how many jobs were built, imported, superseded and reworked and the hours from a
job's build to its import (the turnaround, which includes the owner's wait); and the owner's logged hands-on time.
--write also saves it as <TITLE_ROOT>/timeline.md. --owner appends a line to <TITLE_ROOT>/owner-time.jsonl (the owner's
hands-on effort is not in the record; log one line per sitting, with the minutes and the number of GPU allocation tries
when known; an unknown figure is left out, never guessed).
Nothing here changes the record, the ledger or any job.
"""
import collections, datetime, json, statistics, sys
from pathlib import Path

args = sys.argv[1:]
root = Path(args[0]).resolve()
opt = {"--owner": None, "--minutes": None, "--tries": None, "--at": None, "--note": None}
rest = args[1:]
write = "--write" in rest
if write:
    rest.remove("--write")
i = 0
while i < len(rest):
    if rest[i] in opt:
        opt[rest[i]] = rest[i + 1]; i += 2
    else:
        sys.exit(f"unknown argument {rest[i]}")

log = root / "owner-time.jsonl"
if opt["--owner"]:
    rec = {"at": opt["--at"] or datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"), "what": opt["--owner"]}
    if opt["--minutes"] is not None:
        rec["minutes"] = float(opt["--minutes"])
    if opt["--tries"] is not None:
        rec["tries"] = int(opt["--tries"])
    if opt["--note"]:
        rec["note"] = opt["--note"]
    with open(log, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec) + "\n")
    print("logged:", json.dumps(rec))
    sys.exit(0)


def ts(s):
    return datetime.datetime.fromisoformat(s)


def kind_of(job_id):
    parts = job_id.split("-")
    if parts[0] == "film" and len(parts) > 1:
        return "-".join(parts[:2])
    if parts[0] in ("narration", "stills", "music", "sfx", "audition", "retouch", "edit") and len(parts) > 1 and parts[1] == "elevenlabs":
        return "narration-elevenlabs"
    return parts[0]


rec = json.loads((root / "record.json").read_text(encoding="utf-8"))
events = sorted(rec["events"], key=lambda e: e["at"])
t0, t1 = ts(rec["created_at"]), ts(events[-1]["at"])
out = [f"# Timeline: {root.name}", "",
       f"Generated {datetime.datetime.now(datetime.timezone.utc):%Y-%m-%d %H:%M} UTC from record.json ({len(events)} events). "
       f"Whole span: {t0:%Y-%m-%d} to {t1:%Y-%m-%d}, {(t1 - t0).total_seconds() / 86400:.1f} days.", "",
       "## Stages", "", "| stage | first event | last event | events |", "|---|---|---|---|"]
by_stage = collections.defaultdict(list)
for e in events:
    by_stage[e["stage"]].append(ts(e["at"]))
for st, v in sorted(by_stage.items(), key=lambda kv: kv[1][0]):
    out.append(f"| {st} | {v[0]:%m-%d %H:%M} | {v[-1]:%m-%d %H:%M} | {len(v)} |")

built, imported, superseded, kind_by_job, redo_jobs = {}, {}, set(), {}, set()
for e in events:
    d, jid = e.get("detail") or {}, (e.get("detail") or {}).get("job_id")
    if not jid:
        continue
    if e["stage"] == "job" and e["result"] == "built":
        built.setdefault(jid, ts(e["at"]))
        if d.get("kind"):
            kind_by_job[jid] = d["kind"]
        if d.get("redo"):
            redo_jobs.add(jid)
    elif e["stage"] == "import":
        imported.setdefault(jid, ts(e["at"]))
    elif e["stage"] == "job" and e["result"] == "superseded":
        superseded.add(jid)
kinds = collections.defaultdict(lambda: {"built": 0, "imported": 0, "superseded": 0, "rework": 0, "hours": []})
for jid, t in built.items():
    k = kinds[kind_by_job.get(jid) or kind_of(jid)]
    k["built"] += 1
    if jid in superseded:
        k["superseded"] += 1
    if jid in redo_jobs:
        k["rework"] += 1
    if jid in imported:
        k["imported"] += 1
        k["hours"].append((imported[jid] - t).total_seconds() / 3600)
out += ["", "## Jobs by kind", "",
        "| kind | built | imported | superseded | redo jobs (only where the record marks a redo) | build to import, median h (max h) |", "|---|---|---|---|---|---|"]
for name, k in sorted(kinds.items()):
    h = k["hours"]
    out.append(f"| {name} | {k['built']} | {k['imported']} | {k['superseded']} | {k['rework']} | "
               f"{(f'{statistics.median(h):.1f} ({max(h):.1f})') if h else '-'} |")

out += ["", "## Owner hands-on time (logged by sitting)", ""]
rows = [json.loads(x) for x in log.read_text(encoding="utf-8").splitlines() if x.strip()] if log.is_file() else []
if rows:
    mins = [r["minutes"] for r in rows if "minutes" in r]
    tries = [r["tries"] for r in rows if "tries" in r]
    out += ["| when | what | minutes | allocation tries |", "|---|---|---|---|"]
    out += [f"| {r['at'][:16]} | {r['what']} | {r.get('minutes', '-')} | {r.get('tries', '-')} |" for r in rows]
    out += ["", f"Total logged: {sum(mins):g} min over {len(mins)} sitting(s) with a figure; {sum(tries)} allocation tries "
                f"({len(rows) - len(mins)} sitting(s) without minutes)."]
else:
    out.append("Nothing logged yet. Log each sitting: `python3 scripts/timeline.py TITLE_ROOT --owner \"what\" --minutes N --tries N`. "
               "Film 1's earlier sittings were not timed, so film 1 has no owner-minutes baseline before this log started.")
text = "\n".join(out) + "\n"
print(text)
if write:
    (root / "timeline.md").write_text(text, encoding="utf-8")
    print("written:", root / "timeline.md")
