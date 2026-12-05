"""Character consistency across a whole film (owner, 5 Dec 2026: the finished bicharak film shows the mother's face, age
and build changing from scene to scene).

`identitygate` judges one scene: a shot FAILS only when it is off against the bible anchor AND against most of its
siblings in the same scene. A whole scene that drifts together from the anchor (every shot dressed or drawn the same
new way) is therefore only `review` in its own report, and no scene is ever compared with another scene's look. This
module reads the per-scene reports (`qc/identity/<scene>.json`, `earnalism.audiovisual-identity.v1`) and rolls them up
per character over the film. It measures nothing itself and needs no model weights.

For each character and scene, over the judged shots:
  * costume drift: at least half of the judged shots are off the anchor on a verdict measure (ear_ratio, torso_red_delta,
    the gate's own thresholds, already recorded in each shot's `vs_anchor.off`);
  * face drift (advisory): the scene's median anchor cosine falls more than FACE_MAD_K robust deviations below the
    character's own film-wide median (needs FACE_MIN_SCENES scenes). SFace did not separate labelled mismatches on 2-D
    art (identitygate), so this is advice for the reviewer, never a verdict;
  * unjudged scenes: scenes that reference the character but had no judged shot.

The film verdict is `pass`, `review` or `not_run`, never `fail`: the face measure is uncalibrated, and the costume drift
is a measurement for the owner and the reviewer to look at on the sheets, not a block. `not_run` when there is no usable
scene report (a scene whose own gate was `not_run` is listed and never counted as a pass).
"""
import json
import statistics
from pathlib import Path

SCHEMA = "earnalism.audiovisual-identity-film.v1"
DRIFT_SHARE = 0.5     # a scene drifts when at least this share of its judged shots are off the anchor
FACE_MAD_K = 3.0      # advisory: scene median cosine below the character's median by this many robust deviations
FACE_MAD_FLOOR = 0.03
FACE_MIN_SCENES = 4
VERDICT_MEASURES = ("ear_ratio", "torso_red_delta")


def _median(v):
    return statistics.median(v) if v else None


def load_scene_reports(identity_dir) -> list:
    d = Path(identity_dir)
    out = []
    for p in sorted(d.glob("*.json")) if d.is_dir() else []:
        try:
            doc = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(doc, dict) and doc.get("schema") == "earnalism.audiovisual-identity.v1":
            out.append(doc)
    return out


def roll_up(reports: list) -> dict:
    """The film document from the per-scene identity reports (in the order given)."""
    doc = {"schema": SCHEMA, "scenes": [r.get("scene") for r in reports], "not_run_scenes": {}, "characters": {},
           "verdict": "not_run", "reasons": []}
    per = {}   # character -> scene -> list of shot rows
    for r in reports:
        sid = r.get("scene")
        if r.get("not_run"):
            doc["not_run_scenes"][sid] = r["not_run"]
            continue
        for c, body in (r.get("characters") or {}).items():
            per.setdefault(c, {}).setdefault(sid, [])
            per[c][sid] += list(body.get("shots") or [])
    if not per:
        doc["reasons"].append("no scene report with a judged character" + (
            f" ({len(doc['not_run_scenes'])} scene(s) not run)" if doc["not_run_scenes"] else ""))
        return doc
    for c, scenes in sorted(per.items()):
        rows, drifted, unjudged = {}, [], []
        for sid, shots in scenes.items():
            judged = [s for s in shots if s.get("vs_anchor")]
            if not judged:
                unjudged.append(sid)
                rows[sid] = {"judged": 0, "shots": len(shots)}
                continue
            off = {m: sum(m in (s["vs_anchor"].get("off") or []) for s in judged) for m in VERDICT_MEASURES}
            cos = [s["vs_anchor"]["identity_cos"] for s in judged if s["vs_anchor"].get("identity_cos") is not None]
            row = {"judged": len(judged), "shots": len(shots), "off_share": {m: round(n / len(judged), 3)
                                                                             for m, n in off.items()},
                   "median_cos": None if not cos else round(_median(cos), 4)}
            why = [f"{m} off the anchor in {n} of {len(judged)} judged shot(s)" for m, n in off.items()
                   if n and n / len(judged) >= DRIFT_SHARE]
            row["costume_drift"] = why
            if why:
                drifted.append(sid)
            rows[sid] = row
        meds = {sid: r["median_cos"] for sid, r in rows.items() if r.get("median_cos") is not None}
        face = []
        if len(meds) >= FACE_MIN_SCENES:
            m = _median(list(meds.values()))
            mad = max(_median([abs(v - m) for v in meds.values()]), FACE_MAD_FLOOR)
            face = sorted(sid for sid, v in meds.items() if v < m - FACE_MAD_K * mad)
            for sid in face:
                rows[sid]["face_outlier"] = f"median cosine {meds[sid]:.3f} vs the character's {m:.3f}"
        doc["characters"][c] = {"scenes": rows, "costume_drift": sorted(drifted), "face_outliers": face,
                                "unjudged": sorted(unjudged), "judged_scenes": len(scenes) - len(unjudged)}
        if drifted:
            doc["reasons"].append(f"{c}: costume drifts from the anchor in scene(s) {', '.join(sorted(drifted))}")
        if face:
            doc["reasons"].append(f"{c} (advisory): face measure is an outlier in scene(s) {', '.join(face)}")
        if unjudged:
            doc["reasons"].append(f"{c}: no judged shot in scene(s) {', '.join(sorted(unjudged))}")
    for sid, why in sorted(doc["not_run_scenes"].items()):
        doc["reasons"].append(f"scene {sid} not run: {why}")
    judged_any = any(ch["judged_scenes"] for ch in doc["characters"].values())
    doc["verdict"] = "not_run" if not judged_any else "pass" if not doc["reasons"] else "review"
    return doc


def cmd_identity_film(args):
    root = Path(args.root)
    reports = load_scene_reports(root / "qc" / "identity")
    doc = roll_up(reports)
    out = root / "qc" / "identity-film.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(doc, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    for c, ch in doc["characters"].items():
        print(f"{c}: {ch['judged_scenes']} scene(s) judged, costume drift in {len(ch['costume_drift'])}, "
              f"face outliers {len(ch['face_outliers'])} (advisory), unjudged {len(ch['unjudged'])}")
    for r in doc["reasons"]:
        print(f"warn  {r}")
    print(f"Film identity: {doc['verdict']}. Wrote {out}. Advice only: look at the per-scene sheets for the scenes named.")
    return 0
