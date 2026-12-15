"""Still review: a visual review of every still and clip a cut shows, pinned to the file's sha256, that the film
score and qc enforce (eav still-review; owner, 14 Dec 2026: "Your self-evaluation logic and technique missed all
these anomalies and scored 94.6 out of 100 which is an alarming thing and requires through fixing").

The film score (eav.film_quality) measures signals only (sync, mix, black frames, sharpness, pacing, colour drift);
it cannot see a hand joined to nothing, a third horse, a turban on a horse or a beard on a clean-shaven man. Before
this module a film full of such defects scored 94.6 and passed. Now:

  review/still-review.json (eav.still-review/1) holds one record per media sha256:
    {key, kind (still|clip), verdict (clean|defect), defects: [{severity, kind, detail, source}], reviewer, at,
     canon_sha256}
  A record belongs to a file, not to a key: a new still under the same key has no record until it is reviewed.

  evaluate(review, media) checks every still and clip of the cut (the film artifact's face_media):
    unreviewed  media with no record of its sha256
    open        defects of the reviewed media, by severity (high blocks, medium and low cost points)

  apply(result, ev) changes a film score: the measured score loses HIGH_POINTS per open high defect, MEDIUM_POINTS
  per medium one, LOW_POINTS per low one and UNREVIEWED_ZERO_POINTS times the unreviewed share; while any high
  defect is open or any medium is unreviewed the score is held below the gate (BLOCK_CAP), so film-score, qc and
  social all refuse the cut. The gate is never lowered: a clean, fully reviewed cut keeps its measured score.

A reviewer (root's vision review, a sub-agent, the owner) works from `still-review sheet`: one picture per media
item (a clip as three frames), the shot's subject and narration, and canon.md, the world bible's character
appearances quoted word for word (a brief written from memory once called the clean-shaven-chin Kailas "bald" and
the moustached narrator "clean-shaven", and drew false flags). Results come back through `still-review record`;
an owner's flag through `still-review flag` (always high unless the owner says otherwise).
"""
import json
import time
from pathlib import Path

SCHEMA = "eav.still-review/1"
REL_PATH = Path("review") / "still-review.json"
SEVERITIES = ("high", "medium", "low")
VERDICTS = ("clean", "defect")
SOURCES = ("owner", "review")
# what a high defect is (the reviewer's guide; the severity is the reviewer's call)
HIGH_KINDS = ("anatomy", "hands", "extra_figure", "missing_part", "identity", "text", "object", "period",
              "duplicate", "merge", "motion")
HIGH_POINTS = 4.0
MEDIUM_POINTS = 1.5
LOW_POINTS = 0.25
UNREVIEWED_ZERO_POINTS = 25.0
BLOCK_CAP_BELOW_GATE = 0.1


def path_of(root) -> Path:
    return Path(root) / REL_PATH


def load(root) -> dict:
    p = path_of(root)
    if not p.is_file():
        return {"schema": SCHEMA, "records": {}}
    d = json.loads(p.read_text(encoding="utf-8"))
    if d.get("schema") != SCHEMA or not isinstance(d.get("records"), dict):
        raise ValueError(f"{p}: not an {SCHEMA} file")
    return d


def save(root, review) -> Path:
    p = path_of(root)
    p.parent.mkdir(parents=True, exist_ok=True)
    review["records"] = dict(sorted(review["records"].items(), key=lambda kv: (kv[1].get("key", ""), kv[0])))
    p.write_text(json.dumps(review, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return p


def check_defect(d) -> dict:
    """A defect as recorded: severity, kind, detail and source, each checked."""
    if not isinstance(d, dict):
        raise ValueError(f"a defect is an object, not {d!r}")
    sev, kind, detail = d.get("severity"), str(d.get("kind") or "").strip(), str(d.get("detail") or "").strip()
    src = d.get("source", "review")
    if sev not in SEVERITIES:
        raise ValueError(f"defect severity {sev!r}: one of {', '.join(SEVERITIES)}")
    if not kind or not detail:
        raise ValueError("a defect needs a kind and a detail (what is wrong, where in the frame)")
    if src not in SOURCES:
        raise ValueError(f"defect source {src!r}: one of {', '.join(SOURCES)}")
    out = {"severity": sev, "kind": kind, "detail": detail, "source": src}
    if d.get("at"):
        out["at"] = d["at"]
    cam = d.get("camera_sha256")
    if cam is not None:
        if not isinstance(cam, str) or len(cam) != 64 or any(c not in "0123456789abcdef" for c in cam):
            raise ValueError(f"defect camera_sha256 {cam!r} is not a sha256")
        out["camera_sha256"] = cam
    return out


def camera_sha(camera) -> str:
    """sha256 of a glide shot's camera (the plan's "camera" object): a defect of the render, not of the still's
    pixels (a depth-parallax tear, a smear), is bound to the camera it was seen with."""
    import hashlib
    return hashlib.sha256(json.dumps(camera or {}, sort_keys=True).encode("utf-8")).hexdigest()


def put(review, sha, key, kind, verdict, defects, reviewer, canon_sha256=None, at=None) -> dict:
    """Record (replace) the review of one media file. A defect verdict needs at least one defect, a clean one
    none. An owner's defects already on the file are kept: a later review never clears an owner's flag."""
    if verdict not in VERDICTS:
        raise ValueError(f"verdict {verdict!r}: clean or defect")
    if kind not in ("still", "clip"):
        raise ValueError(f"kind {kind!r}: still or clip")
    if len(sha) != 64 or any(c not in "0123456789abcdef" for c in sha):
        raise ValueError(f"{sha!r} is not a sha256")
    defects = [check_defect(d) for d in defects or []]
    if verdict == "defect" and not defects:
        raise ValueError(f"{key}: a defect verdict names at least one defect")
    if verdict == "clean" and defects:
        raise ValueError(f"{key}: a clean verdict has no defects")
    if not str(reviewer or "").strip():
        raise ValueError("a review names its reviewer")
    old = review["records"].get(sha) or {}
    owner = [d for d in old.get("defects", []) if d.get("source") == "owner"]
    merged = owner + [d for d in defects if d not in owner]
    rec = {"key": key, "kind": kind, "verdict": "defect" if merged else "clean", "defects": merged,
           "reviewer": str(reviewer).strip(), "at": at or time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    if canon_sha256:
        rec["canon_sha256"] = canon_sha256
    review["records"][sha] = rec
    return rec


def flag(review, sha, key, kind, defect, reviewer="owner") -> dict:
    """Add one defect (an owner's flag by default) to a media file's record, keeping what is there."""
    d = check_defect({"source": "owner", **defect})
    old = review["records"].get(sha)
    defects = list(old["defects"]) if old else []
    if d not in defects:
        defects.append(d)
    rec = {"key": key, "kind": kind, "verdict": "defect", "defects": defects,
           "reviewer": old["reviewer"] if old else reviewer,
           "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    if old and old.get("canon_sha256"):
        rec["canon_sha256"] = old["canon_sha256"]
    review["records"][sha] = rec
    return rec


def media_of(art) -> list:
    """The stills and clips a film artifact shows (its face_media), one per sha256, in cut order."""
    seen, out = set(), []
    for m in art["meta"].get("face_media") or []:
        if m.get("kind") not in ("still", "clip") or not m.get("sha256") or m["sha256"] in seen:
            continue
        seen.add(m["sha256"])
        out.append({"key": m["key"], "kind": m["kind"], "path": m["path"], "sha256": m["sha256"],
                    "scene": m.get("scene"), "shot": m.get("shot")})
    return out


# defect kinds of a glide's render (bound to its camera), not of the still's pixels: motion, and the reference-v1
# taxonomy's edge_tear and ghosting (references/defect-kinds.json; Task R, 14 Dec 2026)
RENDER_KINDS = ("motion", "edge_tear", "ghosting")


def cameras_of(art) -> dict:
    """{key: camera_sha256} of the glides a film artifact rendered (its shot_spans); {} for an older cut."""
    return {s["key"]: s["camera_sha256"] for s in art["meta"].get("shot_spans") or []
            if s.get("key") and s.get("camera_sha256")}


def evaluate(review, media, cameras=None) -> dict:
    """{media, reviewed, unreviewed: [keys], open: {severity: n}, defects: [{key, sha256, ...}], cleared} of a cut.
    A defect bound to a camera (camera_sha256) stays open only while the still is still rendered with that camera
    (`cameras`: key -> camera_sha256 the cut rendered it with, cameras_of); a cut that did not record its camera
    keeps the defect open."""
    unreviewed, defects, cleared = [], [], []
    opened = {s: 0 for s in SEVERITIES}
    for m in media:
        rec = review["records"].get(m["sha256"])
        if rec is None:
            unreviewed.append(m["key"])
            continue
        for d in rec.get("defects", []):
            if d.get("camera_sha256") and (cameras or {}).get(m["key"]) not in (None, d["camera_sha256"]):
                cleared.append({"key": m["key"], "sha256": m["sha256"], **d})
                continue
            opened[d["severity"]] += 1
            defects.append({"key": m["key"], "kind_of_media": m["kind"], "sha256": m["sha256"], **d})
    return {"media": len(media), "reviewed": len(media) - len(unreviewed), "unreviewed": unreviewed,
            "open": opened, "defects": defects, "cleared": cleared}


def digest(ev) -> str:
    """sha256 of what a still review says about a cut (its unreviewed keys and open defects): a film score records
    it, and qc refuses a score whose cut's review has changed since."""
    import hashlib
    body = json.dumps({"unreviewed": sorted(ev["unreviewed"]),
                       "defects": sorted(json.dumps(d, sort_keys=True, ensure_ascii=False) for d in ev["defects"])},
                      sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def apply(result, ev, gate) -> dict:
    """Change a film score result (eav.film_quality) by the still review of its cut (see the module docstring).
    Adds result["still_review"] and its findings; keeps the measured score as result["measured_score"]."""
    measured = float(result["score"])
    n = max(1, ev["media"])
    share = len(ev["unreviewed"]) / n
    penalty = (HIGH_POINTS * ev["open"]["high"] + MEDIUM_POINTS * ev["open"]["medium"]
               + LOW_POINTS * ev["open"]["low"] + UNREVIEWED_ZERO_POINTS * share)
    score = max(0.0, measured - penalty)
    blocked = []
    if ev["open"]["high"]:
        blocked.append(f"{ev['open']['high']} high defect(s) open")
    if ev["unreviewed"]:
        blocked.append(f"{len(ev['unreviewed'])} of {ev['media']} stills and clips not reviewed")
    if blocked:
        score = min(score, gate - BLOCK_CAP_BELOW_GATE)
    score = round(score, 1)
    findings = result.setdefault("findings", [])
    for d in ev["defects"]:
        findings.append({"category": "still_review", "at_s": None,
                         "detail": f"{d['severity']} {d['kind']} ({d['source']}): {d['detail']}",
                         "fix": f"regenerate_still:{d['key']}"})
    if ev["unreviewed"]:
        shown = ", ".join(ev["unreviewed"][:12]) + (" ..." if len(ev["unreviewed"]) > 12 else "")
        findings.append({"category": "still_review", "at_s": None,
                         "detail": f"{len(ev['unreviewed'])} still(s)/clip(s) of this cut have no visual review of "
                                   f"their file: {shown}", "fix": "review"})
    result["still_review"] = {"schema": SCHEMA, **{k: ev[k] for k in ("media", "reviewed", "open")},
                              "unreviewed": ev["unreviewed"], "penalty": round(penalty, 2),
                              "blocked": blocked, "measured_score": measured, "digest": digest(ev)}
    result["measured_score"] = measured
    result["score"] = score
    return result


def canon_text(bible) -> str:
    """canon.md for reviewers: each character's appearance(s) and the review list, quoted from the world bible."""
    lines = ["# Canon for the still review (quoted word for word from specs/world-bible.json)", ""]
    for cid, c in (bible.get("characters") or {}).items():
        lines.append(f"## {cid}" + (f" ({c['speaker']})" if c.get("speaker") else ""))
        if c.get("description"):
            lines.append(f"- description: {c['description']}")
        for k, v in c.items():
            if k.startswith("appearance") and isinstance(v, str):
                lines.append(f"- {k}: {v}")
        lines.append("")
    if bible.get("review_list"):
        lines += ["## review list", str(bible["review_list"]), ""]
    if bible.get("period_and_place"):
        lines += ["## period and place", str(bible["period_and_place"]), ""]
    lines += ["## severities",
              "- high: wrong anatomy (a hand or arm joined to nothing, extra or missing fingers or limbs, a headless or "
              "merged body), an extra or duplicated figure or animal, a character off canon (beard, spectacles, wrong "
              "hair), text or letters, a modern or impossible object (a turban on a horse), a broken motion in a clip",
              "- medium: a clearly visible flaw a viewer may notice (a smeared hand in the background, a soft face, "
              "a subject that does not match the narration)",
              "- low: a small flaw only a close look finds", ""]
    return "\n".join(lines)
