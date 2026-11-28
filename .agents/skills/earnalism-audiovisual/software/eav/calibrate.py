"""Calibrate the face and motion gates on owner-reviewed, labelled evidence (hardening item 5, 28 Nov 2026).

A labels file (references/calibration/scene14-labels.json) lists media by path (relative to `base`, the
repository root by default), sha256 and the true verdict an owner or controller review recorded: "fail" (a known
defect the gate must catch) or "pass" (the gate must raise nothing there). An item may name `frames` [first, last]:
only findings on those frames count (a fail must be caught there; a pass must raise nothing there).

`evaluate(gate, labels, thresholds)` runs the gate on every item of that gate and counts:

  * tp: a known-bad item the gate fails (pass False; a review is not a catch, the assembler never refuses one);
  * fn: a known-bad item it does not fail (listed in "missed");
  * fp: a known-good item it fails or sends to review (listed in "false_alarms");
  * tn: a known-good item it passes clean.

`propose` tries a small grid of the clear-fail thresholds and keeps, among the candidates with fn == 0, the one
with the fewest false positives (the current values win a tie). A candidate that misses any known-bad item is
refused, however few false alarms it has. `record` writes references/calibration/<gate>-thresholds.json only when
fn == 0 and every labelled file was found with its recorded sha256; it names the labels' sha256 as
`calibrated_on` and the sha256 of the gate module's source (facegate.py or motiongate.py) as `code_sha256`. A gate
reports `thresholds_calibrated: true` only while its thresholds equal that record, the labels file still has that
sha256 and the gate's source still has that sha256 (`status`): a change to the gate's code, even one that leaves its
thresholds alone, needs a new calibration. Calibration covers the labelled evidence only, never more.
"""
import hashlib
import itertools
import json
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2]
CALIBRATION_DIR = SKILL / "references" / "calibration"
LABELS_SCHEMA = "earnalism.audiovisual-gate-labels.v1"
RECORD_SCHEMA = "earnalism.audiovisual-gate-calibration.v1"
GATES = ("face", "motion")

# The clear-fail thresholds `propose` varies (review thresholds are advisory and stay as they are).
GRIDS = {
    "motion": {"spike_rel": [5.0, 6.0, 7.0], "spike_abs": [2.5, 3.0, 4.0], "min_periodic_runs": [3, 4]},
    "face": {"double_min_sep": [1.05, 1.15, 1.3], "double_between_sclera": [0.2, 0.3, 0.4]},
}


class CalibrationRefused(ValueError):
    """The thresholds miss a known-bad item, or the labelled evidence is incomplete: nothing is recorded."""


def sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_labels(path) -> tuple:
    """(items, sha256 of the file) of a labels file; a malformed file is refused."""
    path = Path(path)
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise CalibrationRefused(f"labels {path} cannot be read: {e}") from None
    items = doc.get("items") if isinstance(doc, dict) else None
    if not isinstance(items, list) or doc.get("schema") != LABELS_SCHEMA:
        raise CalibrationRefused(f"labels {path} is not a {LABELS_SCHEMA} file with an items list")
    for it in items:
        if not isinstance(it, dict) or it.get("gate") not in GATES or it.get("verdict") not in ("pass", "fail") \
                or not it.get("id") or not it.get("path") or not it.get("sha256"):
            raise CalibrationRefused(f"labels {path}: every item needs id, gate (face|motion), path, sha256 and "
                                     f"verdict (pass|fail); got {it!r}")
    return items, sha256_file(path)


def _gate_module(gate):
    if gate == "face":
        from . import facegate
        return facegate
    if gate == "motion":
        from . import motiongate
        return motiongate
    raise CalibrationRefused(f"unknown gate {gate!r} (face or motion)")


def code_sha256(gate) -> str:
    """The sha256 of the gate module's source file (facegate.py or motiongate.py): a calibration pins this code."""
    return sha256_file(_gate_module(gate).__file__)


def defaults(gate) -> dict:
    return dict(_gate_module(gate).THRESHOLDS)


def _motion_findings(res) -> list:
    """[(severity, frames or None for the whole clip)] of a motiongate.check_clip result."""
    out = []
    for s in res["diff_spikes"]:   # pair s -> s+1: the frame at s+1 is the one that pops or steps
        out.append(("fail" if s["clear"] else "review", set(range(s["index"] + 1, s["index"] + 1 + s["length"]))))
    periodic = res["measured"].get("periodic_starts") or []
    if periodic:
        out.append(("fail", set(range(min(periodic), max(periodic) + 2))))
    elif res["needs_review"] and res["near_duplicate_runs"]:
        out.append(("review", {f for r in res["near_duplicate_runs"] for f in range(r["start"], r["start"] + r["length"] + 1)}))
    if res["needs_review"] and not out:   # undecodable, too short, nearly static, no sheet: the whole clip
        out.append(("review", None))
    return out


def _face_findings(res) -> list:
    return [(f["severity"], set(f["frames"]) if f.get("frames") else None) for f in res["findings"]]


def _predict(findings, frames) -> str:
    scope = None if not frames else set(range(int(frames[0]), int(frames[1]) + 1))
    hits = [sev for sev, fr in findings if scope is None or fr is None or fr & scope]
    return "fail" if "fail" in hits else "review" if hits else "pass"


def run_item(gate, item, thresholds, base) -> dict:
    """One labelled item through the gate: {"id", "verdict", "predicted", "notes"} or {"id", "unavailable"}."""
    path = Path(base) / item["path"]
    row = {"id": item["id"], "verdict": item["verdict"], "frames": item.get("frames")}
    if not path.is_file():
        return {**row, "unavailable": f"{item['path']} is missing"}
    if sha256_file(path) != item["sha256"]:
        return {**row, "unavailable": f"{item['path']} is not the labelled file (sha256 differs)"}
    mod = _gate_module(gate)
    try:
        if gate == "motion":
            res = mod.check_clip(path, sheet=False, thresholds=thresholds)
            findings = _motion_findings(res)
        else:
            res = mod.check(path, thresholds, expect_face=bool(item.get("expect_face")))
            findings = _face_findings(res)
    except Exception as e:   # the gate could not run on it: the evidence is incomplete, never a pass
        return {**row, "unavailable": f"{item['path']}: the {gate} gate could not run ({e})"}
    return {**row, "predicted": _predict(findings, item.get("frames")), "notes": list(res.get("notes") or [])}


def evaluate(gate: str, labels: list, thresholds: dict = None, base=None) -> dict:
    """Run `gate` with `thresholds` (default: the gate's own) over the labelled items of that gate:
    {"tp", "fp", "tn", "fn", "missed": [ids], "false_alarms": [ids], "unavailable": [ids], "items": [...]}."""
    t = {**defaults(gate), **(thresholds or {})}
    base = Path(base) if base is not None else Path.cwd()
    out = {"tp": 0, "fp": 0, "tn": 0, "fn": 0, "missed": [], "false_alarms": [], "unavailable": [], "items": []}
    for item in labels:
        if item.get("gate") != gate:
            continue
        row = run_item(gate, item, t, base)
        out["items"].append(row)
        if "unavailable" in row:
            out["unavailable"].append(item["id"])
            continue
        bad, caught = item["verdict"] == "fail", row["predicted"] == "fail"
        if bad:
            out["tp" if caught else "fn"] += 1
            if not caught:
                out["missed"].append(item["id"])
        elif row["predicted"] == "pass":
            out["tn"] += 1
        else:
            out["fp"] += 1
            out["false_alarms"].append(item["id"])
    return out


def _accept(result, gate) -> None:
    if result["unavailable"]:
        raise CalibrationRefused(f"{gate} gate: labelled evidence not available ({', '.join(result['unavailable'])}); "
                                 "nothing is calibrated on part of the labels")
    if not result["items"]:
        raise CalibrationRefused(f"no {gate} items in the labels")
    if result["fn"]:
        raise CalibrationRefused(f"{gate} gate misses known-bad item(s) {', '.join(result['missed'])}: thresholds "
                                 "that let a known defect through are never recorded as calibrated")


def propose(gate: str, labels: list, base=None, grid: dict = None, current: dict = None) -> dict:
    """The candidate thresholds with fn == 0 and the fewest false positives over `grid` (default GRIDS[gate]),
    around `current` (default: the gate's thresholds). Candidates that miss a known-bad item are refused and listed.
    Returns {"thresholds", "changed", "result", "refused": [{"changed", "missed"}], "tried"}."""
    cur = {**defaults(gate), **(current or {})}
    grid = GRIDS[gate] if grid is None else grid
    keys = sorted(grid)
    best, refused, tried = None, [], 0
    for values in itertools.product(*(grid[k] for k in keys)):
        cand = {**cur, **dict(zip(keys, values))}
        changed = {k: cand[k] for k in keys if cand[k] != cur[k]}
        res = evaluate(gate, labels, cand, base)
        tried += 1
        if res["unavailable"]:
            raise CalibrationRefused(f"labelled evidence not available: {', '.join(res['unavailable'])}")
        if res["fn"]:
            refused.append({"changed": changed, "missed": res["missed"]})
            continue
        score = (res["fp"], len(changed))   # fewest false alarms, then the smallest change from the current values
        if best is None or score < best[0]:
            best = (score, cand, changed, res)
    if best is None:
        raise CalibrationRefused(f"no candidate on the grid catches every known-bad {gate} item: "
                                 + "; ".join(f"{r['changed'] or 'current'} misses {', '.join(r['missed'])}"
                                             for r in refused[:5]))
    return {"thresholds": best[1], "changed": best[2], "result": best[3], "refused": refused, "tried": tried}


def record_path(gate) -> Path:
    return CALIBRATION_DIR / f"{gate}-thresholds.json"


def record(gate: str, labels_path, thresholds: dict = None, base=None, out=None) -> dict:
    """Evaluate `thresholds` (default: the gate's) on the labels and write the calibration record, only when every
    labelled file is found unchanged and fn == 0 (else CalibrationRefused, nothing written)."""
    labels, sha = load_labels(labels_path)
    t = {**defaults(gate), **(thresholds or {})}
    res = evaluate(gate, labels, t, base)
    _accept(res, gate)
    labels_path = Path(labels_path).resolve()
    try:
        rel = labels_path.relative_to(SKILL).as_posix()
    except ValueError:
        rel = labels_path.as_posix()
    doc = {"schema": RECORD_SCHEMA, "gate": gate, "calibrated_on": sha, "labels": rel,
           "code_sha256": code_sha256(gate), "thresholds": json.loads(json.dumps(t)),
           "result": {k: res[k] for k in ("tp", "fp", "tn", "fn")},
           "false_alarms": res["false_alarms"], "items": [{k: r.get(k) for k in ("id", "verdict", "predicted")}
                                                          for r in res["items"]],
           "scope": "the labelled evidence only; nothing beyond it is calibrated"}
    out = Path(out) if out else record_path(gate)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return doc


def status(gate: str, thresholds: dict, path=None) -> dict:
    """{"thresholds_calibrated", "calibrated_on"} for a gate run with `thresholds`: calibrated only when a record
    exists, holds fn == 0, its thresholds equal these, its labels file still has the sha256 it names, and the gate
    module's source still has the code_sha256 it names (a record without one is not calibrated)."""
    path = Path(path) if path else record_path(gate)
    no = {"thresholds_calibrated": False, "calibrated_on": None}
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return no
    if not isinstance(doc, dict) or doc.get("gate") != gate or (doc.get("result") or {}).get("fn") != 0:
        return no
    if doc.get("thresholds") != json.loads(json.dumps(thresholds)):
        return no
    if doc.get("code_sha256") != code_sha256(gate):
        return no
    labels = Path(doc.get("labels") or "")
    labels = labels if labels.is_absolute() else SKILL / labels
    try:
        if sha256_file(labels) != doc.get("calibrated_on"):
            return no
    except OSError:
        return no
    return {"thresholds_calibrated": True, "calibrated_on": doc["calibrated_on"]}
