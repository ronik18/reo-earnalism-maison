"""benchmark: compare one film's measured metrics with the targets observed in the owner's reference videos
(`references/reference-benchmark.json`, schema eav.reference-benchmark/1).

Every target is `source: observed` and `proven: false`: it was seen in the references the design records, it was never
measured on our audience, and a pass never claims the film will succeed. `compare` is pure: each target is pass, fail or
not_run (the metric was not measured; never a pass). `measure` reads only what the toolkit already wrote for the film:
the retention plan (`make/retention/<film>.json`: shot spans, beats, chapters, promise, concepts, end line) and the qc
report's per-scene voice-over-music margin (`qc/report.json`). A metrics file may add what was measured elsewhere.
Nothing is called, posted or changed.
"""
import json
import statistics
from pathlib import Path

from . import retention

SCHEMA = "eav.reference-benchmark/1"
REPORT_SCHEMA = "eav.benchmark-report/1"
PATH = Path(__file__).resolve().parents[2] / "references" / "reference-benchmark.json"
KINDS = ("median_in_band", "all_in_band", "max", "min", "true")


def load(path=PATH) -> dict:
    doc = json.loads(Path(path).read_text(encoding="utf-8"))
    errs = validate(doc)
    if errs:
        raise ValueError("the reference benchmark is not valid: " + "; ".join(errs))
    return doc


def validate(doc) -> list:
    if not isinstance(doc, dict) or doc.get("schema") != SCHEMA:
        return [f"schema must be {SCHEMA}"]
    errs, seen = [], set()
    for t in doc.get("targets") or []:
        tid = t.get("id")
        if tid in seen:
            errs.append(f"{tid}: duplicate id")
        seen.add(tid)
        if t.get("source") != "observed" or t.get("proven") is not False:
            errs.append(f"{tid}: every target is source observed and proven false")
        if t.get("kind") not in KINDS:
            errs.append(f"{tid}: kind must be one of {list(KINDS)}")
        if t.get("kind") in ("median_in_band", "all_in_band") and not (isinstance(t.get("band"), list) and len(t["band"]) == 2):
            errs.append(f"{tid}: band must be [lo, hi]")
        if t.get("kind") == "max" and not isinstance(t.get("max"), (int, float)):
            errs.append(f"{tid}: max must be a number")
        if t.get("kind") == "min" and not isinstance(t.get("min"), (int, float)):
            errs.append(f"{tid}: min must be a number")
    if not seen:
        errs.append("targets must not be empty")
    return errs


def _row(t, status, measured) -> dict:
    return {"id": t["id"], "metric": t["metric"], "status": status, "measured": measured,
            "target": t.get("band", t.get("max", t.get("min", True))), "source": t["source"], "proven": t["proven"]}


def compare(bench, metrics) -> list:
    """[{id, metric, status, measured, target, source, proven}] for every target; a missing metric is not_run."""
    out = []
    for t in bench["targets"]:
        v = metrics.get(t["metric"])
        k = t["kind"]
        if v is None or (isinstance(v, list) and not v):
            out.append(_row(t, "not_run", "not measured"))
        elif k == "median_in_band":
            m = statistics.median(v)
            lo, hi = t["band"]
            out.append(_row(t, "pass" if lo <= m <= hi else "fail",
                            f"median {m:g} over {len(v)}; {sum(1 for x in v if not lo <= x <= hi)} outside"))
        elif k == "all_in_band":
            lo, hi = t["band"]
            off = [x for x in v if not lo <= x <= hi]
            out.append(_row(t, "fail" if off else "pass", f"{len(v)} value(s), {len(off)} outside: {off}" if off else f"{v}"))
        elif k == "max":
            out.append(_row(t, "pass" if v <= t["max"] else "fail", v))
        elif k == "min":
            out.append(_row(t, "pass" if v >= t["min"] else "fail", v))
        else:
            out.append(_row(t, "pass" if v is True else "fail", v))
    return out


def _ambience_share(audio_dir):
    """The scenes' mean ambience coverage from their <scene>.mix.json (None when there is none or a sound file is gone)."""
    from . import cue
    shares = []
    for p in sorted(Path(audio_dir).glob("*.mix.json")) if Path(audio_dir).is_dir() else []:
        try:
            doc = json.loads(p.read_text(encoding="utf-8"))
            shares.append(cue.ambience_share((doc.get("fx") or {}).get("ambience") or [], doc["seconds"])["share"])
        except (OSError, ValueError, KeyError):
            return None
    return round(sum(shares) / len(shares), 3) if shares else None


def measure(root, target, extra=None) -> dict:
    """{metric: value or None} from the film's retention plan and qc report; `extra` overrides (measured elsewhere)."""
    m = {k: None for k in ("shot_seconds", "music_ducks_under_voice", "concepts_without_device", "chapter_gaps_s",
                           "cold_open_at_s", "promise_at_s", "longest_beat_gap_s", "next_episode_pointer",
                           "parallax_share", "ambience_share")}
    doc = retention.read(root, target)
    if doc:
        m["shot_seconds"] = [round(s["end"] - s["start"], 3) for s in doc["shots"]] or None
        co = next((b for b in doc["beats"] if b["kind"] == "cold_open"), None)
        m["cold_open_at_s"] = co["at_s"] if co else None
        m["promise_at_s"] = (doc.get("promise") or {}).get("at_s")
        m["longest_beat_gap_s"] = retention.longest_gap(doc)
        m["chapter_gaps_s"] = retention.chapter_gaps(doc) or None
        m["concepts_without_device"] = sum(1 for c in doc["concepts"] if c["device"] == "none") if doc["concepts"] else None
        m["next_episode_pointer"] = next(f["status"] == "pass" for f in retention.check(doc) if f["rule"] == "end_line")
    m["parallax_share"] = retention.parallax_share(
        retention.load_shot_plans(Path(root) / "film" / target / "shots"))["share"]
    m["ambience_share"] = _ambience_share(Path(root) / "film" / target / "audio")
    try:
        qc = json.loads((Path(root) / "qc" / "report.json").read_text(encoding="utf-8"))
        margin = ((qc.get("items") or {}).get(target) or {}).get("gates", {}).get("margin")
    except (OSError, ValueError, AttributeError):
        margin = None
    if isinstance(margin, dict) and margin:
        m["music_ducks_under_voice"] = all(r.get("music_ok") is True for r in margin.values())
    m.update({k: v for k, v in (extra or {}).items() if k in m})
    return m


def report(root, target, extra=None, bench=None) -> dict:
    bench = bench or load()
    rows = compare(bench, measure(root, target, extra))
    return {"schema": REPORT_SCHEMA, "film": target, "benchmark_version": bench["version"], "targets": rows,
            "summary": {s: sum(1 for r in rows if r["status"] == s) for s in ("pass", "fail", "not_run")},
            "note": "targets observed in the owner's reference videos; proven: false; a pass predicts nothing"}


def cmd_benchmark(args):
    from .packaging import film_id
    target = film_id(args.film)
    extra = json.loads(Path(args.metrics).read_text(encoding="utf-8")) if args.metrics else None
    rep = report(args.root, target, extra)
    for r in rep["targets"]:
        print(f"{r['status']:7}  {r['id']}: {r['measured']} (target {r['target']}; observed, not proven)")
    p = Path(args.root) / "make" / "benchmark" / f"{target}.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(rep, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Wrote {p}.")
    print("Next: fix a failed target in the retention input or the shot plan, or leave it: the targets are advice")
    return 0
