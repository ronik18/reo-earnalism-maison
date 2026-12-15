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

The identity gate (identitygate.py, 29 Nov 2026) is calibrated on SETS: an identity item names a `character`, a `set`
(the shots of one character in one scene configuration), its `shot`, the `anchor` {path, sha256, face_box} and the
set's `members` [{shot, path, sha256, frames?}] (frames: the fractions of a take to sample; default 10/50/90%). The
item is predicted by judging all its set's members with the anchor and reading that shot's verdict. A labelled pass
predicted review is counted in `reviews` (listed in "reviewed"), not as a false alarm: review is the designed outcome
of a measure that is off against the anchor only. Its record also needs fp == 0, and it pins the weights it ran with
(`models`, the sha256 values models-identity.txt pins); `status` turns false when they change.
"""
import datetime
import hashlib
import itertools
import json
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2]
CALIBRATION_DIR = SKILL / "references" / "calibration"
LABELS_SCHEMA = "earnalism.audiovisual-gate-labels.v1"
RECORD_SCHEMA = "earnalism.audiovisual-gate-calibration.v1"
GATES = ("face", "motion", "identity")

# The clear-fail thresholds `propose` varies (review thresholds are advisory and stay as they are).
GRIDS = {
    "motion": {"spike_rel": [5.0, 6.0, 7.0], "spike_abs": [2.5, 3.0, 4.0], "min_periodic_runs": [3, 4]},
    "face": {"double_min_sep": [1.05, 1.15, 1.3], "double_between_sclera": [0.2, 0.3, 0.4]},
    "identity": {"ear_ratio_fail": [3.0, 4.0, 5.0], "torso_red_fail": [0.05, 0.06, 0.07]},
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
        if isinstance(it, dict) and it.get("gate") == "identity":
            if not _identity_item_ok(it):
                raise CalibrationRefused(f"labels {path}: an identity item needs id, verdict (pass|fail), character, "
                                         f"set, shot, anchor {{path, sha256, face_box}} and members [{{shot, path, "
                                         f"sha256, frames?}}]; got {it!r}")
            continue
        if not isinstance(it, dict) or it.get("gate") not in GATES or it.get("verdict") not in ("pass", "fail") \
                or not it.get("id") or not it.get("path") or not it.get("sha256"):
            raise CalibrationRefused(f"labels {path}: every item needs id, gate (face|motion|identity), path, sha256 "
                                     f"and verdict (pass|fail); got {it!r}")
    return items, sha256_file(path)


def _identity_item_ok(it) -> bool:
    a, members = it.get("anchor"), it.get("members")
    return (bool(it.get("id")) and it.get("verdict") in ("pass", "fail") and bool(it.get("character"))
            and bool(it.get("set")) and isinstance(it.get("shot"), int)
            and isinstance(a, dict) and bool(a.get("path")) and bool(a.get("sha256"))
            and isinstance(a.get("face_box"), list) and len(a["face_box"]) == 4
            and isinstance(members, list) and bool(members)
            and all(isinstance(m, dict) and isinstance(m.get("shot"), int) and m.get("path") and m.get("sha256")
                    for m in members)
            and any(m["shot"] == it["shot"] for m in members))


def _gate_module(gate):
    if gate == "face":
        from . import facegate
        return facegate
    if gate == "motion":
        from . import motiongate
        return motiongate
    if gate == "identity":
        from . import identitygate
        return identitygate
    raise CalibrationRefused(f"unknown gate {gate!r} (face, motion or identity)")


def code_sha256(gate) -> str:
    """The sha256 of the gate module's source file (facegate.py, motiongate.py or identitygate.py): a calibration
    pins this code."""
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


def _run_identity_item(item, thresholds, base, cache_dir) -> dict:
    """An identity item: its set's members judged with the anchor; the prediction is that shot's verdict."""
    from . import identitygate
    row = {"id": item["id"], "verdict": item["verdict"], "frames": None}
    for f in [item["anchor"]] + list(item["members"]):
        p = Path(base) / f["path"]
        if not p.is_file():
            return {**row, "unavailable": f"{f['path']} is missing"}
        if sha256_file(p) != f["sha256"]:
            return {**row, "unavailable": f"{f['path']} is not the labelled file (sha256 differs)"}
    try:
        backend = identitygate.BACKEND_FACTORY()
    except identitygate.ModelsMissing as e:
        return {**row, "unavailable": f"the identity gate could not run ({e})"}
    shots = [{"shot": m["shot"], "refs": [item["character"]],
              "media": [{"key": f"{item['set']}-{m['shot']}", "path": m["path"], "sha256": m["sha256"],
                         "kind": "clip" if Path(m["path"]).suffix.lower() in (".mp4", ".mov", ".webm", ".mkv")
                         else "still", **({"frames": m["frames"]} if m.get("frames") else {})}]}
             for m in item["members"]]
    try:
        doc = identitygate.judge_scene(item["set"], shots, {item["character"]: item["anchor"]}, backend, thresholds,
                                       base=base, anchor_base=base, cache_dir=cache_dir)
    except Exception as e:   # the gate could not run on it: the evidence is incomplete, never a pass
        return {**row, "unavailable": f"set {item['set']}: the identity gate could not run ({e})"}
    if doc["not_run"]:
        return {**row, "unavailable": f"set {item['set']}: {doc['not_run']}"}
    shot = next(s for s in doc["characters"][item["character"]]["shots"] if s["shot"] == item["shot"])
    return {**row, "predicted": shot["verdict"], "notes": list(shot["reasons"])}


def run_item(gate, item, thresholds, base, cache_dir=None) -> dict:
    """One labelled item through the gate: {"id", "verdict", "predicted", "notes"} or {"id", "unavailable"}."""
    if gate == "identity":
        return _run_identity_item(item, thresholds, base, cache_dir)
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


def evaluate(gate: str, labels: list, thresholds: dict = None, base=None, cache_dir=None) -> dict:
    """Run `gate` with `thresholds` (default: the gate's own) over the labelled items of that gate:
    {"tp", "fp", "tn", "fn", "reviews", "missed": [ids], "false_alarms": [ids], "reviewed": [ids],
    "unavailable": [ids], "items": [...]}. `reviews` counts only identity passes predicted review."""
    t = {**defaults(gate), **(thresholds or {})}
    base = Path(base) if base is not None else Path.cwd()
    out = {"tp": 0, "fp": 0, "tn": 0, "fn": 0, "reviews": 0, "missed": [], "false_alarms": [], "reviewed": [],
           "unavailable": [], "items": []}
    if gate == "identity" and cache_dir is None:   # one measurement per media file across the items of a set
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            return evaluate(gate, labels, thresholds, base, td)
    for item in labels:
        if item.get("gate") != gate:
            continue
        row = run_item(gate, item, t, base, cache_dir)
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
        elif gate == "identity" and row["predicted"] == "review":
            out["reviews"] += 1
            out["reviewed"].append(item["id"])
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
    if gate == "identity" and result["fp"]:
        raise CalibrationRefused(f"identity gate fails known-good item(s) {', '.join(result['false_alarms'])}: "
                                 "the identity record needs fp == 0")


def propose(gate: str, labels: list, base=None, grid: dict = None, current: dict = None) -> dict:
    """The candidate thresholds with fn == 0 and the fewest false positives over `grid` (default GRIDS[gate]),
    around `current` (default: the gate's thresholds). Candidates that miss a known-bad item are refused and listed.
    Returns {"thresholds", "changed", "result", "refused": [{"changed", "missed"}], "tried"}."""
    cur = {**defaults(gate), **(current or {})}
    grid = GRIDS[gate] if grid is None else grid
    keys = sorted(grid)
    best, refused, tried = None, [], 0
    import tempfile
    with tempfile.TemporaryDirectory() as cache:   # the identity gate measures each file once across the grid
        for values in itertools.product(*(grid[k] for k in keys)):
            cand = {**cur, **dict(zip(keys, values))}
            changed = {k: cand[k] for k in keys if cand[k] != cur[k]}
            res = evaluate(gate, labels, cand, base, cache)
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
           "result": {k: res[k] for k in ("tp", "fp", "tn", "fn") + (("reviews",) if gate == "identity" else ())},
           **({"models": _pinned_models(), "reviewed": res["reviewed"]} if gate == "identity" else {}),
           "false_alarms": res["false_alarms"], "items": [{k: r.get(k) for k in ("id", "verdict", "predicted")}
                                                          for r in res["items"]],
           "scope": "the labelled evidence only; nothing beyond it is calibrated"}
    out = Path(out) if out else record_path(gate)
    try:   # the evidence note facegate.calibration_note() needs is owner-written text: carry it over, never drop it
        old = json.loads(out.read_text(encoding="utf-8")).get("provenance")
    except (OSError, ValueError, AttributeError):
        old = None
    if old is not None:
        doc["provenance"] = old
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return doc


def _pinned_models() -> dict:
    from . import identitygate
    return identitygate.pinned_models()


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
    carried = False
    if doc.get("code_sha256") != code_sha256(gate):
        if not _carried_to(doc, code_sha256(gate)):   # only a measured, unbroken carry-over reaches the current code
            return no
        carried = True
    if gate == "identity" and doc.get("models") != _pinned_models():   # the weights it was calibrated with
        return no
    labels = Path(doc.get("labels") or "")
    labels = labels if labels.is_absolute() else SKILL / labels
    try:
        if sha256_file(labels) != doc.get("calibrated_on"):
            return no
    except OSError:
        return no
    return {"thresholds_calibrated": True, "calibrated_on": doc["calibrated_on"],
            **({"calibration_basis": "carried_over"} if carried else {})}


def _link_ok(link) -> bool:
    m = link.get("measured") if isinstance(link, dict) else None
    return (isinstance(m, dict) and isinstance(m.get("pairs"), int) and m["pairs"] > 0
            and m.get("identical") == m["pairs"]
            and isinstance(link.get("from_code_sha256"), str) and isinstance(link.get("to_code_sha256"), str))


def _carried_to(doc, code: str) -> bool:
    """Whether the record's `carried_over` chain runs unbroken from the code it pins to `code`, every link measured as
    identical on every compared pair."""
    chain = doc.get("carried_over")
    if not isinstance(chain, list) or not chain:
        return False
    at = doc.get("code_sha256")
    for link in chain:
        if not _link_ok(link) or link["from_code_sha256"] != at:
            return False
        at = link["to_code_sha256"]
    return at == code


def carry_over(gate: str, measured: dict, basis: str, path=None) -> dict:
    """Carry a recorded calibration over to the gate's current code when the labelled evidence is no longer to hand.
    `measured` is the result of running the old and the current gate on the same media: {"pairs", "identical", ...},
    accepted only when every compared verdict was identical (pairs > 0). Appends one link to the record's
    `carried_over` chain (old code, new code, when, `basis` text, the measurement) and touches nothing else: the
    labelled result, `calibrated_on` and the pinned `code_sha256` stay what they were measured as. Returns the link."""
    path = Path(path) if path else record_path(gate)
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise CalibrationRefused(f"{path}: no readable calibration record to carry over")
    if not isinstance(doc, dict) or doc.get("gate") != gate or (doc.get("result") or {}).get("fn") != 0:
        raise CalibrationRefused("the record is not a calibration of this gate with fn == 0")
    if not _link_ok({"from_code_sha256": "x", "to_code_sha256": "y", "measured": measured}):
        raise CalibrationRefused("a carry-over needs a measurement: pairs > 0 and every compared verdict identical")
    if not isinstance(basis, str) or not basis.strip():
        raise CalibrationRefused("a carry-over needs a basis text: what was compared, on which media")
    chain = list(doc.get("carried_over") or [])
    if chain and not _carried_to(doc, chain[-1].get("to_code_sha256")):
        raise CalibrationRefused("the existing carry-over chain is broken; re-record the calibration on labelled evidence")
    frm = chain[-1]["to_code_sha256"] if chain else doc.get("code_sha256")
    to = code_sha256(gate)
    if not frm or frm == to:
        raise CalibrationRefused("nothing to carry over: the gate's code is the one the record already names")
    for key, want in (("old_code_sha256", frm), ("new_code_sha256", to)):   # a measurement names the code it compared
        if measured.get(key) not in (None, want):
            raise CalibrationRefused(f"the measurement's {key} {str(measured[key])[:12]} is not {want[:12]}: it compared "
                                     "other code than the record's and the gate's current source")
    link = {"from_code_sha256": frm, "to_code_sha256": to,
            "at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
            "basis": basis.strip(), "measured": json.loads(json.dumps(measured))}
    doc["carried_over"] = chain + [link]
    path.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return link
