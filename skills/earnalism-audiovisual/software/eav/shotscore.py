"""The shot score (episodic films design 7.2.1): 0-100 per shot, pass at 75, from signals this toolkit already measures
on the CPU (the identity, face and motion gates, the stills gate.json, the technical and sync checks of `film-score`)
and root's adherence review (eav/adherence.py). No paid model, no network, no GPU: a signal that needs a person is a
hand-off, never a call.

  identity   20  pass 20, review 10, fail 0. Not applicable ONLY when the plan line's bible_refs is empty (never because
                 no face was found: that is the gate's `review`). `not_run:identity` is BLOCKED, never a paid redo.
  period     15  clean 15, review 8, certain detection 0. A take inherits its start still's OWLv2 verdict and takes the
                 lower of it and the review's finding; no finding on a take is `review`.
  anatomy    15  facegate (`not_run:faces` is BLOCKED), hands (a still: the stills gate; a take: root's review, no finding
                 is `review`) and, on a take only, the motion gate and the outline gate (eav/edgegate.py: outline loss,
                 flicker, smear, fade); split evenly, pass full, review half, fail 0.
  technical  15  sharpness, enlargement (not applicable to a take) and crop loss against film_quality's thresholds.
  sync       15  the in-cut sits in a narration pause (cut 10); its caption cues sit on their clauses (captions 5).
  adherence  20  match 20, partial 10, contradicts 0; only from root's review. Unreviewed is unmeasured.

A component not applicable (identity with empty bible_refs, enlargement on a take, the motion gate on a still) is left
out and the total scaled to 100. A sketch take (a pencil illustration drawn from a photograph, owner decision 7 Dec
2026) has no identity, face or motion gate and no start still: identity is not applicable, anatomy is its hands finding
only and period is the review's finding only. A component that could not be measured makes the shot `review`: never a pass, never a
trigger for a paid redo. The score decides what to redo; it never replaces a gate.

Verdicts: pass; retime (points lost only in sync); reframe (only in crop or enlargement); repair_anchor (blocked);
review (something unmeasured); regenerate (below 75, or a certain fail in identity, period, anatomy or adherence);
retouch and replan_or_owner name the other free and owner routes of the design table and are decided by people.
"""
import json
import statistics
from pathlib import Path

from . import adherence

THRESHOLD = 75
WEIGHTS = {"identity": 20, "period": 15, "anatomy": 15, "technical": 15, "sync": 15, "adherence": 20}
SCHEMA = "earnalism.audiovisual-shot-score.v1"
VERDICTS = ("pass", "retime", "reframe", "retouch", "repair_anchor", "regenerate", "replan_or_owner", "review")
KINDS = ("stills", "film_clips")
FACTOR = {"pass": 1.0, "review": 0.5, "fail": 0.0}
SYNC_POINTS = {"cut": 10.0, "captions": 5.0}
ANATOMY_CHECKS = {"stills": ("faces", "hands"), "film_clips": ("faces", "motion", "hands")}
TECHNICAL_CHECKS = {"stills": ("sharpness", "enlargement", "crop"), "film_clips": ("sharpness", "crop")}
FIX_SEED_STEP = 1000   # a fix round's seeds move by this x the round: never the first pass's, never an earlier round's
_WORDS = {"ok": "pass", "clean": "pass", "match": "pass", "pass": "pass", "needs_review": "review", "review": "review",
          "not_judged": "review", "partial": "review", "fail": "fail", "defect": "fail", "detected": "fail",
          "anachronism": "fail", "contradicts": "fail"}


def _state(x):
    """One of pass|review|fail|not_run|None (unmeasured) from a state string or a {"state": ...} dict."""
    s = x.get("state") if isinstance(x, dict) else x
    if not isinstance(s, str):
        return None
    if s.startswith("not_run"):
        return "not_run"
    return _WORDS.get(s)


def _reasons(x) -> list:
    return [str(r) for r in (x.get("reasons") or [])] if isinstance(x, dict) else []


def _worst(states) -> str:
    """not_run > unmeasured > fail > review > pass (the component's state from its checks)."""
    for s in ("not_run", None, "fail", "review"):
        if s in states:
            return "unmeasured" if s is None else s
    return "pass"


PERIOD_REVIEW_POINTS = 8.0   # design 7.2.1: period is clean 15, needs_review 8, certain detection 0


def _checks(spec: dict, values: dict, review: dict = None) -> dict:
    """{check: {points, max, state}}: `spec` {check: max points}; an absent or unreadable value is unmeasured; `review`
    {check: points} overrides half points for a check whose review is worth another figure."""
    out = {}
    for name, mx in spec.items():
        s = _state(values.get(name))
        pts = (review or {}).get(name, mx * 0.5) if s == "review" else mx * FACTOR.get(s, 0.0)
        out[name] = {"points": pts, "max": mx, "state": "unmeasured" if s is None else s}
    return out


def _component(checks: dict) -> dict:
    return {"points": sum(c["points"] for c in checks.values()), "max": sum(c["max"] for c in checks.values()),
            "state": _worst([None if c["state"] == "unmeasured" else c["state"] for c in checks.values()]),
            "checks": checks}


def _split(total, names) -> dict:
    return {n: total / len(names) for n in names}


def score_shot(inputs: dict) -> dict:
    """The score of one shot from recorded states (see the module docstring). `inputs`: {key, kind stills|film_clips,
    job_id, bible_refs, identity, period {owl, review}, anatomy {faces, hands[, motion]}, technical {sharpness[,
    enlargement], crop}, sync {cut, captions}, adherence, inputs_sha256, ...}; each signal is a state string or
    {"state": ..., "reasons": [...]}; a missing signal is unmeasured. Returns {key, kind, job_id, total, components,
    status pass|review|blocked|fail, verdict, unmeasured, flags, notes, inputs_sha256} plus whatever of scene, shot, take,
    takes, media, hook the caller passed."""
    kind = inputs.get("kind") if inputs.get("kind") in KINDS else "stills"
    take = kind == "film_clips"
    illus = take and bool(inputs.get("illustration"))   # a sketch take: no identity, face or motion gate, no start still
    flags, comps = [], {}
    # identity: not applicable only from the plan (empty bible_refs); no face found is the gate's review
    if not inputs.get("bible_refs") or illus:
        comps["identity"] = {"points": 0.0, "max": 0.0, "state": "not_applicable", "checks": {}}
    else:
        comps["identity"] = _component(_checks({"identity": 20.0}, {"identity": inputs.get("identity")}))
        flags += [f"identity: {r}" for r in _reasons(inputs.get("identity"))]
    # period: a take inherits its still's OWLv2 verdict and takes the lower with the review's finding
    per = inputs.get("period") or {}
    owl, rev = _state(per.get("owl")), _state(per.get("review"))
    if take and rev is None:
        rev = "review"   # no period finding on a take: never clean
        flags.append("period: the review recorded no period finding on this take")
    low = min((s for s in (owl, rev) if s in FACTOR), key=lambda s: FACTOR[s]) if owl in FACTOR else None
    if illus:   # no start still, so no OWLv2 verdict: the review's period finding alone
        low = rev
    comps["period"] = _component(_checks({"period": 15.0}, {"period": low}, {"period": PERIOD_REVIEW_POINTS}))
    # anatomy
    anat = dict(inputs.get("anatomy") or {})
    if take and _state(anat.get("hands")) is None:
        anat["hands"] = "review"   # MediaPipe hands do not run on takes: no review finding counts as review
        flags.append("anatomy: no hands finding on this take (hands are judged by the review)")
    names = ("hands",) if illus else ANATOMY_CHECKS[kind]
    if take and "edges" in anat and not illus:   # the outline gate (owner 9 Dec 2026); the pipeline always supplies it
        names = names + ("edges",)
    comps["anatomy"] = _component(_checks(_split(15.0, names), anat))
    # technical (enlargement is not applicable to a take: the plan's approved wan_res decides it)
    names = TECHNICAL_CHECKS[kind]
    comps["technical"] = _component(_checks(_split(15.0, names), inputs.get("technical") or {}))
    comps["sync"] = _component(_checks(SYNC_POINTS, inputs.get("sync") or {}))
    adh = inputs.get("adherence")
    comps["adherence"] = _component(_checks({"adherence": 20.0}, {"adherence": adh}))
    for cname, c in comps.items():
        for k, ck in c["checks"].items():
            if ck["state"] == "review":
                flags.append(f"{cname}: {k} review")
    live = [c for c in comps.values() if c["state"] != "not_applicable"]
    total = round(100.0 * sum(c["points"] for c in live) / sum(c["max"] for c in live), 2)
    unmeasured = [n for n, c in comps.items() if c["state"] == "unmeasured"]
    blocked = [n for n, c in comps.items() if c["state"] == "not_run"]
    certain = [n for n in ("identity", "period", "anatomy", "adherence") if any(
        ck["state"] == "fail" for ck in comps[n]["checks"].values())]
    if blocked:
        status, verdict = "blocked", "repair_anchor"
    elif unmeasured:
        status, verdict = "review", "review"
    else:
        lost = {n for n, c in comps.items() if c["points"] < c["max"] - 1e-9}
        frame = {k for k, ck in comps["technical"]["checks"].items()
                 if k in ("enlargement", "crop") and ck["points"] < ck["max"] - 1e-9}
        soft = comps["technical"]["checks"].get("sharpness", {}).get("points", 1) < \
            comps["technical"]["checks"].get("sharpness", {}).get("max", 0) - 1e-9
        picture = bool((lost - {"sync", "technical"}) or soft)   # points lost where only a new picture can repair them
        status = "fail" if total < THRESHOLD or certain else "pass"
        if picture:
            verdict = "regenerate" if status == "fail" else "pass"
        elif "sync" in lost:
            verdict = "retime"       # the free fixes first: the cut, then the framing; never a new picture
        elif frame:
            verdict = "reframe"
        else:
            verdict = "pass"
    out = {"key": inputs.get("key"), "kind": kind, "job_id": inputs.get("job_id"), "total": total, "components": {
        n: {"points": round(c["points"], 2), "max": c["max"], "state": c["state"],
            "checks": {k: {**ck, "points": round(ck["points"], 2)} for k, ck in c["checks"].items()}}
        for n, c in comps.items()}, "status": status, "verdict": verdict, "unmeasured": unmeasured, "blocked": blocked,
        "flags": flags, "notes": str((adh or {}).get("notes") or "") if isinstance(adh, dict) else "",
        "inputs_sha256": dict(inputs.get("inputs_sha256") or {})}
    if illus:
        out["illustration"] = True
    for k in ("scene", "shot", "take", "takes", "media", "hook", "advisory"):
        if k in inputs:
            out[k] = inputs[k]
    return out


# ------------------------------------------------------------------------------------------------ files
def shots_dir(root) -> Path:
    return Path(root) / "quality" / "shots"


def scene_path(root, sid) -> Path:
    return shots_dir(root) / f"{sid}.json"


def write_scene(root, sid, scores: dict, film: int, jobs: dict = None, unscored: dict = None) -> Path:
    """quality/shots/<scene>.json (earnalism.audiovisual-shot-score.v1): {shot key: score}, the latest job of each kind
    the scores were made from, and the shots that could not be scored yet (why)."""
    path = scene_path(root, sid)
    path.parent.mkdir(parents=True, exist_ok=True)
    doc = {"schema": SCHEMA, "scene": sid, "film": int(film), "threshold": THRESHOLD, "weights": WEIGHTS,
           "jobs": dict(jobs or {}), "unscored": dict(unscored or {}), "shots": scores}
    path.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return path


def read_scene(root, sid):
    try:
        doc = json.loads(scene_path(root, sid).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return doc if isinstance(doc, dict) and doc.get("schema") == SCHEMA and isinstance(doc.get("shots"), dict) else None


def film_scenes(root, film) -> list:
    try:
        plan = json.loads((Path(root) / "plan.json").read_text(encoding="utf-8"))
        return [sc["scene_id"] for sc in plan["plan"]["films"][int(film) - 1]["scenes"]]
    except (OSError, ValueError, KeyError, IndexError, TypeError):
        return []


def read_scores(root, film) -> dict:
    """{shot key: score} over the film's scenes, as `shot-score` wrote them: what orchestrate's fix loop reads (each score
    has key, kind, job_id, total, status, verdict). A scene file that is missing, unreadable or of another film scores
    nothing."""
    out = {}
    for sid in film_scenes(root, film):
        doc = read_scene(root, sid)
        if doc and doc.get("film") == int(film):
            out.update({k: v for k, v in doc["shots"].items() if isinstance(v, dict)})
    return out


def scored_jobs(root, film, sid) -> dict:
    """{kind: job id} the scene's score file was made from ({} when it has none)."""
    doc = read_scene(root, sid)
    return dict(doc.get("jobs") or {}) if doc and doc.get("film") == int(film) else {}


# ------------------------------------------------------------------------------------------------ the fix spec
def fix_spec_path(root, film, kind, rnd) -> Path:
    return Path(root) / "specs" / f"f{int(film):02d}.{kind}-r{int(rnd)}.json"


def _sources(root, film, kind, rnd, slug) -> list:
    """The spec files a fix item can start from, newest first: the earlier rounds' fix specs, then the film's first-pass
    job spec (jobs/<slug>-<kind>-fNN.spec.json, composed by `job --film-wide`)."""
    from . import budget
    base = Path(root) / "jobs" / f"{budget.film_job_id(slug, kind, film)}.spec.json"
    files = [fix_spec_path(root, film, kind, r) for r in range(int(rnd) - 1, 0, -1)] + [base]
    out = []
    for p in files:
        if p.is_file():
            try:
                out.append((p, json.loads(p.read_text(encoding="utf-8"))))
            except ValueError as e:
                raise ValueError(f"{p} is not JSON: {e}") from None
    if not out or out[-1][0] != base:
        raise ValueError(f"the first-pass spec {base} is missing: a fix is built from the job's own items")
    return out


def _note(prompt, notes, kind="stills", skipped=None, key=None) -> str:
    """The prompt with the review's notes appended, unless the generator would refuse the result: FLUX.1-schnell draws the
    negative words it is given, the house style forbids some words, and the T5 encoder cuts a long prompt. Then the prompt is
    left as it was (the seed still changes) and the key is listed in `skipped`, for root to word the note positively."""
    from . import colab_jobs
    notes = (notes or "").strip()
    prompt = prompt or ""
    if not notes or notes in prompt:
        return prompt
    new = f"{prompt.rstrip()} Correction from the review: {notes}"
    bad = (colab_jobs.negative_words(new) or [w for w in colab_jobs.STYLE_CONFLICTS if w in new.lower()]
           or (kind == "stills" and colab_jobs.estimate_t5_tokens(new.rstrip() + " " + colab_jobs.HOUSE_STYLE)
               > colab_jobs.T5_ESTIMATE_LIMIT))
    if bad:
        if skipped is not None:
            skipped.append(key)
        return prompt
    return new


def fix_spec(root, film, kind, rnd, slug, skipped=None) -> Path:
    """Write specs/fNN.<kind>-rN.json: the spec `job <kind> --spec` accepts for the film's fix job (`"scenes"`, never
    `"scene"`), holding ONLY the shots whose score says regenerate (status fail) for `kind`, each with a changed seed
    and the review's notes appended to its prompt. A still item continues from its latest round's item; a Wan shot is
    ONE more take: its best take's chain cloned under new keys (<key>r<N>). A note the generator would refuse (a negative word,
    a style word, a prompt over the T5 limit) is not appended; its key goes into the list `skipped`. ValueError when nothing
    is to regenerate or the spec to start from is missing."""
    if kind not in KINDS:
        raise ValueError(f"a fix spec is for stills or film_clips, not {kind}")
    rows = sorted((s for s in read_scores(root, film).values() if s.get("kind") == kind
                   and s.get("verdict") == "regenerate" and s.get("status") == "fail"), key=lambda s: (s["total"], s["key"]))
    if not rows:
        raise ValueError(f"no shot of {kind} has the verdict regenerate: nothing to fix")
    sources = _sources(root, film, kind, rnd, slug)
    common = {k: v for k, v in sources[-1][1].items() if k not in ("scenes", "scene", "items", "depth_stills", "sfx",
                                                                    "job_id")}
    order = film_scenes(root, film)
    items, scenes = [], set()
    for r in rows:
        sid = str(r["key"]).rpartition("-")[0]
        scenes.add(sid)
        found = None
        if kind == "stills":
            found = next((dict(i) for _, sp in sources for i in sp.get("items") or [] if i.get("key") == r["key"]), None)
            if found is None:
                raise ValueError(f"shot {r['key']} is in no spec to start from")
            found["seed"] = int(found.get("seed") or 0) + FIX_SEED_STEP * int(rnd)
            found["prompt"] = _note(found.get("prompt"), r.get("notes"), kind, skipped, r["key"])
            items.append(found)
        else:
            items += _clone_chain(sources, r, rnd, skipped)
    spec = {**common, "scenes": [s for s in order if s in scenes] or sorted(scenes), "items": items}
    path = fix_spec_path(root, film, kind, rnd)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(spec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return path


def _clone_chain(sources, row, rnd, skipped=None) -> list:
    """The best take's continue_from chain of a Wan shot, cloned under new keys, seeds and notes."""
    by_key = {}
    for _, sp in reversed(sources):
        for i in sp.get("items") or []:
            by_key[i["key"]] = i
    end = row.get("take")
    if end is None:
        shot = str(row["key"]).rpartition("-")[2]
        mine = [i for i in by_key.values() if str(i.get("shot")) == shot and i["key"].startswith(row["key"].rpartition("-")[0] + "-")]
        cont = {i.get("continue_from") for i in mine}
        ends = [i["key"] for i in mine if i["key"] not in cont]
        end = ends[0] if ends else None
    chain, key = [], end
    while key is not None:
        if key not in by_key or key in [c["key"] for c in chain]:
            raise ValueError(f"take {end!r} of shot {row['key']} has no complete chain in the specs to start from")
        chain.insert(0, by_key[key])
        key = by_key[key].get("continue_from")
    if not chain:
        raise ValueError(f"shot {row['key']} has no take in the specs to start from")
    new = {i["key"]: f"{i['key']}r{int(rnd)}" for i in chain}
    out = []
    for i in chain:
        c = dict(i)
        c["key"] = new[i["key"]]
        c["continue_from"] = new.get(i.get("continue_from")) if i.get("continue_from") else None
        c["seed"] = int(i.get("seed") or 0) + FIX_SEED_STEP * int(rnd)
        c["prompt"] = _note(i.get("prompt"), row.get("notes"), "film_clips", skipped, row["key"])
        out.append(c)
    return out


def median(values):
    return statistics.median(values) if values else 0.0


# ------------------------------------------------------------------------------------------------ gathering the signals
# Everything below reads the record and the media of a title root and calls only the free CPU gates (OpenCV, ffmpeg):
# the identity gate (YuNet and SFace weights from `fetch-models`; without them every shot naming a character is BLOCKED),
# the face gate, the motion gate, the stills gate.json the paid job already wrote, and film_quality's still statistics.
# Nothing here calls a model service, the network or a GPU, and nothing writes outside <root>/quality/shots, <root>/qc
# (the face gate's own cache) and <root>/specs.
FRAME_FRACTIONS = (0.1, 0.5, 0.9)
ANOMALY_NOTES = ("hand check did not run", "a hand could not be judged")
PERIOD_NOTES = ("possible anachronism", "period check did not run")


def _cli():
    from . import cli
    return cli


def _sha256_file(path):
    from .record import sha256_file
    return sha256_file(path)


def _sha_text(text) -> str:
    import hashlib
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def round_of(base, job_id):
    """0 for the first pass of the film job `base` (or one of its chunks or sessions), N for fix round N; None else."""
    import re
    m = re.fullmatch(re.escape(base) + r"(?:-r(\d+))?(?:-c\d+of\d+|-\d+)?", str(job_id))
    return None if m is None else int(m.group(1) or 0)


def family_id(base, rnd) -> str:
    return base if not rnd else f"{base}-r{rnd}"


def _overrides(rec) -> dict:
    path = rec.root / "picks" / "gate-overrides.json"
    if not path.is_file():
        return {}
    try:
        return {k: v for k, v in _cli()._json(path).items() if isinstance(v, (str, dict))}
    except (OSError, ValueError):
        return {}


def plan_of(rec, t, sid) -> dict:
    p = rec.root / "film" / t / "shots" / f"{sid}.json"
    if not p.is_file():
        raise ValueError(f"scene {sid} has no shot plan {p}")
    return _cli()._json(p)


def stills_of_scene(rec, t, sid) -> tuple:
    """({key: {path, sha256, job_id, candidate, picked}}, {key: why not scored}): the current still of each glide and static
    shot. The newest imported, live stills job that made the key supplies it: its picked candidate, else its only
    candidate; a shot with several candidates and no pick waits for the owner's pick."""
    cli = _cli()
    got, why = {}, {}
    jobs = sorted((j for j in cli._jobs(rec) if j["kind"] == "stills" and j["target"] == t and j["imported"]
                   and not cli._ended(j) and sid in cli._job_scenes(j) and not j["adopted"]), key=lambda j: j["order"])
    for j in jobs:
        try:
            files = cli._stills_files(rec, j["job_id"], "stills")
        except OSError:
            continue
        cands = cli._candidate_files(files)
        picks = cli._latest_pick(rec, j["job_id"]) or {}
        keys = {k.rpartition("--c")[0] if "--c" in k else k for k in files if str(k).startswith(sid + "-")}
        for key in keys:
            if picks.get(key):
                c = picks[key]
                src = rec.root / c["file"]
                if src.is_file():
                    got[key] = {"path": src, "sha256": c.get("sha256") or _sha256_file(src), "job_id": j["job_id"],
                                "candidate": c.get("candidate"), "picked": True}
                    why.pop(key, None)
                    continue
            options = cands.get(key) or ({1: files[key]} if key in files else {})
            if len(options) == 1:
                n, src = next(iter(options.items()))
                got[key] = {"path": src, "sha256": _sha256_file(src), "job_id": j["job_id"], "candidate": n,
                            "picked": False}
                why.pop(key, None)
            elif options:
                got.pop(key, None)
                why[key] = f"{len(options)} candidates in {j['job_id']} and no pick: scored after the owner's pick"
    return got, why


def takes_of_shot(rec, t, sid, n, clip_items) -> list:
    """Every take of Wan shot `n` of the scene: [{end, chain [keys], job_id, files [paths], sha256, items}], one per chain
    end (a take and its continue_from continuations)."""
    mine = [c["item"] for c in clip_items.values() if c["item"].get("shot") == n and str(c["item"].get("key", "")).startswith(sid + "-")]
    by = {i["key"]: i for i in mine}
    cont = {i.get("continue_from") for i in mine if i.get("continue_from")}
    out = []
    for end in sorted(k for k in by if k not in cont):
        chain, key = [], end
        while key is not None and key in by and key not in chain:
            chain.insert(0, key)
            key = by[key].get("continue_from")
        jid = clip_items[end]["job_id"]
        files = [rec.root / "film_clips" / clip_items[k]["job_id"] / "clips" / f"{k}.mp4" for k in chain]
        if not all(f.is_file() for f in files):
            continue
        shas = [_sha256_file(f) for f in files]
        out.append({"end": end, "chain": chain, "job_id": jid, "files": files, "sha256": shas[0] if len(shas) == 1 else
                    _sha_text("\n".join(shas)), "items": [by[k] for k in chain]})
    return out


def pause_ok(cut, timing, length=None, pause_min=None, window=None) -> bool:
    """The cut sits in a narration pause of at least PAUSE_MIN_S within CUT_WINDOW_S (film_quality's rule), on the measured
    clause timing: the pauses are the lead-in, the gaps between clauses and the tail."""
    from . import film_quality as fq
    pause_min, window = pause_min or fq.PAUSE_MIN_S, window or fq.CUT_WINDOW_S
    cl = sorted((float(c["start"]), float(c["end"])) for c in timing if isinstance(c.get("start"), (int, float)))
    if not cl:
        return False
    tail = max(float(length), cl[-1][1]) if length else float("inf")
    gaps = [(0.0, cl[0][0])] + [(cl[i][1], cl[i + 1][0]) for i in range(len(cl) - 1)] + [(cl[-1][1], tail)]
    return any(b - a >= pause_min - 1e-9 and a <= cut + window + 1e-9 and b >= cut - window - 1e-9 for a, b in gaps)


def _timing(rec, t, sid):
    """([clause {start, end, text}], length_s or None) of the scene's measured timing, or (None, None)."""
    cli = _cli()
    p = cli._timing_path(rec.root / "film" / t, sid)
    if not p.is_file():
        return None, None
    try:
        doc = cli._json(p)
    except ValueError:
        return None, None
    rows = doc.get("timing") if isinstance(doc, dict) else doc
    return (rows if isinstance(rows, list) and rows else None), (doc.get("length_s") if isinstance(doc, dict) else None)


def _sync(shot, timing, length) -> dict:
    """The shot's cut (its in-cut inside a pause) and captions (its clauses are the narration's own timing, which the cues
    are cut from before assembly: the cue check against the assembled film is `film-score`'s)."""
    if not timing:
        return {"cut": None, "captions": None}
    # a scene's first shot starts at the scene join (R9: the 0.85 s room-tone lead-in), not at a cut inside the narration
    cut = "pass" if float(shot["start"]) <= 1e-9 or pause_ok(float(shot["start"]), timing, length) else "fail"
    inside = [c for c in timing if float(c["start"]) < float(shot["end"]) and float(c["end"]) > float(shot["start"])]
    return {"cut": cut, "captions": "pass" if inside or not (shot.get("sound") or {}).get("vo") else "fail"}


def _stat_cache(rec):
    p = shots_dir(rec.root) / "stats.json"
    try:
        return p, json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return p, {}


def _frame_stats(path, size):
    """film_quality's still statistics of a take's middle frame (the take's own sharpness and crop loss)."""
    import tempfile
    from . import identitygate as ig
    import cv2
    w, h, n = ig._probe(path)
    idx = ig.frame_indices(n, [0.5])
    frames = ig._read_frames(path, idx, (w, h))
    with tempfile.TemporaryDirectory() as td:
        png = Path(td) / "mid.png"
        cv2.imwrite(str(png), frames[idx[0]])
        from . import film_quality as fq
        st = fq._still_stats(png, size)
    return {k: v for k, v in st.items() if k != "lab"}


def media_stats(rec, items, size, cache) -> dict:
    """{sha256: {upscale, crop_loss, sharpness, luma}} for [(sha, path, is_clip)], computed once per sha and kept in
    quality/shots/stats.json."""
    from . import film_quality as fq
    out = {}
    for sha, path, clip in items:
        hit = cache.get(f"{sha}:{size[0]}x{size[1]}")
        if hit is None:
            st = _frame_stats(path, size) if clip else {k: v for k, v in fq._still_stats(path, size).items() if k != "lab"}
            hit = cache[f"{sha}:{size[0]}x{size[1]}"] = {k: float(v) for k, v in st.items()}
        out[sha] = hit
    return out


def technical(stat, med_lit, kind) -> dict:
    """sharpness, enlargement and crop states of one medium against film_quality's thresholds; the film's median sharpness
    is over its lit media. A dark soft medium is a `review` (the film score's `listen`), never a fail."""
    from . import film_quality as fq
    if stat is None:
        return {}
    soft = med_lit > 0 and stat["sharpness"] < fq.SOFT_RATIO * med_lit
    dark = stat["luma"] < fq.DARK_LUMA
    out = {"sharpness": ("review" if dark else "fail") if soft else "pass",
           "crop": "fail" if stat["crop_loss"] > fq.CROP_MAX_LOSS else "pass"}
    if kind == "stills":
        out["enlargement"] = "fail" if stat["upscale"] > fq.STILL_MAX_UPSCALE else "pass"
    return out


def _worst_of(states):
    states = [s for s in states]
    for s in ("not_run", None, "fail", "review"):
        if s in states:
            return s
    return "pass" if states else None


def gate_states(rec, sid, groups) -> dict:
    """The identity verdict of each group {gid: {"shot", "refs", "media": [{key, kind, path, sha256}]}} through the identity
    gate (one call for the scene; a take is a group of its own), as {gid: "pass"|"review"|"fail"|"not_run"|None}. The
    gate's own overrides (picks/gate-overrides.json "identity:<scene>-<shot>:<character>") turn a recorded fail into review."""
    from . import identitygate
    cli = _cli()
    shots = [{"shot": g, "refs": v["refs"], "media": v["media"]} for g, v in sorted(groups.items()) if v["refs"]]
    if not shots:
        return {}
    anchors, err = cli._bible_anchors(rec)
    if err:
        return {s["shot"]: "not_run" for s in shots}
    try:
        doc = identitygate.gate(rec.root, sid, shots, anchors, shots_dir(rec.root) / "identity")
    except Exception:   # the gate must not stop the score: a gate that cannot run is not_run, and blocks
        return {s["shot"]: "not_run" for s in shots}
    if doc.get("not_run"):
        return {s["shot"]: "not_run" for s in shots}
    overrides = cli._identity_overrides(rec)
    out = {}
    for c, cd in doc["characters"].items():
        for row in cd["shots"]:
            g = row["shot"]
            v = row["verdict"]
            if v == "fail":
                n = groups[g]["shot_n"]
                key = f"{sid}-{n}:{c}"
                if cli._identity_override_for(overrides, key, [m["sha256"] for m in groups[g]["media"]]):
                    v = "review"
            out[g] = _worst_of([out.get(g, "pass"), v]) if g in out else v
    return out


def face_state(rec, sid, media, expect, out_dir):
    """The face gate's verdict over a shot's media (a still, or the clips of a take): worst of them. `not_run` when OpenCV
    cannot run; overrides ("faces:<key>") turn a recorded fail into review."""
    from . import facegate
    cli = _cli()
    overrides = cli._face_overrides(rec)
    states = []
    for m in media:
        try:
            r = facegate.gate(m["path"], out_dir, key=m["key"], expect_face=expect)
        except facegate.Unavailable:
            return "not_run"
        except Exception:
            states.append("review")
            continue
        if not r["pass"]:
            states.append("review" if cli._override_for(overrides, m["key"], r["sha256"]) else "fail")
        elif r["needs_review"] or (r.get("not_judged") and expect):
            states.append("review")
        else:
            states.append("pass")
    return _worst_of(states)


def motion_state(rec, clip, overrides):
    """The motion gate's verdict of one clip (its recorded motion.json when it names this clip, else gated now)."""
    from . import motiongate
    mj = clip.with_name(clip.stem + ".motion.json")
    gate = None
    if mj.is_file():
        try:
            gate = json.loads(mj.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            gate = None
    if not isinstance(gate, dict) or not isinstance(gate.get("pass"), bool) or gate.get("sha256") not in (None, _sha256_file(clip)):
        try:
            gate = motiongate.gate_clip(clip)
        except Exception:
            return None
    if gate["pass"] is False:
        return "review" if clip.stem in overrides else "fail"
    return "review" if gate.get("needs_review") else "pass"


EDGES_CAN_FAIL = False   # the outline gate is uncalibrated (survey of 60 takes of a Bengali pilot: 20% fail, mostly figures leaving
#                          a grid cell): a gate fail is a review for a person until labelled clips calibrate it


def edges_state(clip, overrides):
    """The outline gate's verdict of one clip (its recorded edges.json when it names this clip, else gated now).
    A gate `fail` only forces a redo once EDGES_CAN_FAIL is set; until then it is a `review`: the shot is not
    passed, the sheet is looked at, nothing is regenerated on an uncalibrated measurement."""
    from . import edgegate
    try:
        res = edgegate.gate_clip(clip)
    except Exception:
        return None
    st = edgegate.state(res)
    return "review" if (st == "fail" and (clip.stem in overrides or not EDGES_CAN_FAIL)) else st


def still_gate(rec, entry, key, overrides) -> dict:
    """{owl, hands, advisory, sha256} of a still's stills gate.json: the OWLv2 period verdict and the hands check
    (None where the paid job never gated this still), the DINOv2 anchor cosine kept as advisory."""
    cli = _cli()
    gate, level, why = cli._gate_of(entry["path"], cli._job_gated(rec, entry["job_id"]))
    if not isinstance(gate, dict):
        return {"owl": None, "hands": None, "advisory": {}, "sha256": None, "why": why}
    notes = [str(n) for n in gate.get("notes") or []]
    owl = ("fail" if gate.get("anachronisms") else "review" if any(n.startswith(PERIOD_NOTES) for n in notes) else "pass")
    hands = ("fail" if gate.get("hands_detached") is True else "review" if any(n.startswith(ANOMALY_NOTES) for n in notes)
             else "pass")
    if key in overrides:   # the owner looked: a recorded fail stands as a review, never an automatic redo
        owl, hands = [("review" if s == "fail" else s) for s in (owl, hands)]
    path = entry["path"].with_name(entry["path"].stem + ".gate.json")
    return {"owl": owl, "hands": hands, "advisory": {"anchor_similarity": gate.get("anchor_similarity")},
            "sha256": _sha256_file(path), "why": why}


def _still_index(rec, t) -> dict:
    """{sha256: still path} of the film's imported stills (a take's start image is one of them)."""
    cli = _cli()
    out = {}
    for j in cli._jobs(rec):
        if j["kind"] == "stills" and j["target"] == t and j["imported"] and not cli._ended(j) and not j["adopted"]:
            try:
                for p in cli._stills_files(rec, j["job_id"], "stills").values():
                    out.setdefault(_sha256_file(p), p)
            except OSError:
                continue
    return out


def start_still_owl(rec, t, job_id, item, index, overrides):
    """The OWLv2 period verdict of a take's start still: the chain's first item's `image` (read from its job's inputs) matched by sha256
    to an imported still with a gate.json; None when it was never gated."""
    import zipfile
    cli = _cli()
    image = item.get("image")
    if not image:
        return None
    job = next((j for j in cli._jobs(rec) if j["job_id"] == job_id), None)
    if not job or not job.get("inputs_zip") or not Path(job["inputs_zip"]).is_file():
        return None
    try:
        with zipfile.ZipFile(job["inputs_zip"]) as z:
            import hashlib
            sha = hashlib.sha256(z.read(image)).hexdigest()
    except (OSError, KeyError, zipfile.BadZipFile):
        return None
    still = index.get(sha)
    if still is None:
        return None
    entry = {"path": still, "job_id": next((j["job_id"] for j in cli._jobs(rec) if j["kind"] == "stills"
                                            and still.parent.name == j["job_id"]), "")}
    return still_gate(rec, entry, still.stem.rpartition("--c")[0] or still.stem, overrides)["owl"]


# ------------------------------------------------------------------------------------------------ the film's shots
def latest_round(rec, film, kind):
    """The newest fix round (0 = the first pass) of the film's `kind` job family that is imported and live, or None."""
    from . import budget
    cli = _cli()
    base = budget.film_job_id(rec.data["title_slug"], kind, film)
    t = cli._film_target(film)
    rounds = [round_of(base, j["job_id"]) for j in cli._jobs(rec) if j["kind"] == kind and j["target"] == t
              and j["imported"] and not cli._ended(j)]
    rounds = [r for r in rounds if r is not None]
    return max(rounds) if rounds else None


def gather(rec, film) -> dict:
    """{scene: {sp, stills {key: media}, why {key: reason}, takes {shot n: [take]}}} for every scene of the film that has a
    shot plan; a scene without one is absent."""
    cli = _cli()
    t = cli._film_target(film)
    clip_items = None
    out = {}
    for sid in film_scenes(rec.root, film):
        try:
            sp = plan_of(rec, t, sid)
        except ValueError:
            continue
        stills, why = stills_of_scene(rec, t, sid)
        takes = {}
        for s in sp.get("shots") or []:
            if s.get("motion") in ("wan", "hosted", "sketch"):   # shotplan.CLIP_MOTIONS: hosted and sketch clips are film_clips takes too
                if clip_items is None:
                    clip_items = cli._film_clip_items(rec, t)
                takes[s["n"]] = takes_of_shot(rec, t, sid, s["n"], clip_items)
        out[sid] = {"sp": sp, "stills": stills, "why": why, "takes": takes}
    return out


def _frames_for(rec, take, key):
    """Three PNGs of the take's chain at 10, 50 and 90 % (for the review sheet), named by the take's sha256."""
    import cv2
    from . import identitygate as ig
    out_dir = shots_dir(rec.root) / "frames"
    out_dir.mkdir(parents=True, exist_ok=True)
    counts = [ig._probe(f)[2] for f in take["files"]]
    total = sum(counts)
    paths = []
    for i, frac in enumerate(FRAME_FRACTIONS):
        path = out_dir / f"{key}-{take['sha256'][:12]}-{i}.png"
        if not path.is_file():
            pos = min(total - 1, max(0, int(round(frac * (total - 1)))))
            for clip, n, f in zip(range(len(counts)), counts, take["files"]):
                if pos < n:
                    w, h, _ = ig._probe(f)
                    img = ig._read_frames(f, [pos], (w, h))[pos]
                    cv2.imwrite(str(path), img)
                    break
                pos -= n
        paths.append(path)
    return paths


def review_shots(rec, film, kind):
    """(family id, [shot dict for adherence.write_requests]) of the film's newest imported round of `kind`: every still
    (or take) whose media came from that round, with its plan line; (None, []) when the kind has no imported job."""
    from . import budget
    rnd = latest_round(rec, film, kind)
    if rnd is None:
        return None, []
    base = budget.film_job_id(rec.data["title_slug"], kind, film)
    shots = []
    for sid, g in gather(rec, film).items():
        by_n = {s["n"]: s for s in g["sp"].get("shots") or []}
        if kind == "stills":
            for key, m in sorted(g["stills"].items()):
                n = int(key.rpartition("-")[2])
                if round_of(base, m["job_id"]) == rnd and n in by_n:
                    shots.append({"key": key, "take": None, "kind": "still", "media": [m["path"]],
                                  "media_sha256": m["sha256"], "plan_line": adherence.plan_line(by_n[n], g["sp"].get("fidelity"))})
        else:
            for n, takes in sorted(g["takes"].items()):
                for tk in takes:
                    if round_of(base, tk["job_id"]) != rnd:
                        continue
                    key = f"{sid}-{n}"
                    sheet = next((f.with_name(f.stem + ".contact.png") for f in reversed(tk["files"])
                                  if f.with_name(f.stem + ".contact.png").is_file()), None)
                    shots.append({"key": key, "take": tk["end"], "kind": "clip", "media": _frames_for(rec, tk, tk["end"]),
                                  "media_sha256": tk["sha256"], "frames_at": list(FRAME_FRACTIONS),
                                  "plan_line": adherence.plan_line(by_n[n], g["sp"].get("fidelity")),
                                  **({"motion_sheet": sheet} if sheet else {})})
    return family_id(base, rnd), shots


def write_review_requests(rec, film, kind):
    """(family id, request files) for the film's newest round of `kind`: contact sheets and the review requests root reads."""
    family, shots = review_shots(rec, film, kind)
    if family is None:
        return None, []
    return family, adherence.write_requests(rec.root, family, shots)


def _review_state(entry) -> dict:
    return {"state": entry["adherence"], "notes": entry.get("notes") or ""} if entry else None


def _score_one(key, kind, job_id, bible_refs, parts) -> dict:
    return score_shot({"key": key, "kind": kind, "job_id": job_id, "bible_refs": bible_refs, **parts})


def score_film(rec, film, only=None, size=None) -> dict:
    """Score the film's shots (the scenes in `only`, else all) and write quality/shots/<scene>.json for each. Returns
    {scene: {"scores": {key: score}, "unscored": {key: why}}}."""
    from . import budget, film as filmmod
    cli = _cli()
    size = size or filmmod.FRAME
    t = cli._film_target(film)
    slug = rec.data["title_slug"]
    scenes = gather(rec, film)
    overrides = _overrides(rec)
    p, cache = _stat_cache(rec)
    stills_stats, clip_stats = {}, {}
    from . import film_quality as fq
    for g in scenes.values():
        stills_stats.update(media_stats(rec, [(m["sha256"], m["path"], False) for m in g["stills"].values()], size, cache))
        for takes in g["takes"].values():
            for tk in takes:   # a take's own sharpness and crop loss: its middle frame
                clip_stats.update(media_stats(rec, [(tk["sha256"], tk["files"][len(tk["files"]) // 2], True)], size, cache))
    shots_dir(rec.root).mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(cache, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    med_s = median([s["sharpness"] for s in stills_stats.values() if s["luma"] >= fq.DARK_LUMA])
    med_c = median([s["sharpness"] for s in clip_stats.values() if s["luma"] >= fq.DARK_LUMA])
    index = _still_index(rec, t) if any(g["takes"] for g in scenes.values()) else {}
    base = {k: budget.film_job_id(slug, k, film) for k in KINDS}
    latest = {k: latest_round(rec, film, k) for k in KINDS}
    result = {}
    for sid, g in scenes.items():
        if only and sid not in only:
            continue
        sp = g["sp"]
        timing, length = _timing(rec, t, sid)
        by_n = {s["n"]: s for s in sp.get("shots") or []}
        # identity: one call for the scene; a take is a group of its own
        groups = {}
        for key, m in g["stills"].items():
            n = int(key.rpartition("-")[2])
            if n in by_n:
                groups[n] = {"shot_n": n, "refs": list(by_n[n].get("bible_refs") or []), "media": [
                    {"key": key, "kind": "still", "path": cli._root_path(rec, m["path"]), "sha256": m["sha256"]}]}
        for n, takes in g["takes"].items():
            if by_n[n].get("motion") == "sketch":   # an illustration is not judged against a photographic anchor
                continue
            for j, tk in enumerate(takes, 1):
                groups[1000 * n + j] = {"shot_n": n, "refs": list(by_n[n].get("bible_refs") or []), "media": [
                    {"key": k, "kind": "clip", "path": cli._root_path(rec, f), "sha256": _sha256_file(f)}
                    for k, f in zip(tk["chain"], tk["files"])]}
        wanted = {gid: v for gid, v in groups.items() if v["refs"]}
        ident = gate_states(rec, sid, wanted) if wanted else {}
        face_dir = rec.root / "qc" / "faces" / sid
        scores, unscored = {}, dict(g["why"])
        for key, m in sorted(g["stills"].items()):
            n = int(key.rpartition("-")[2])
            if n not in by_n:
                continue
            shot = by_n[n]
            plan_sha = adherence.plan_line_sha256(adherence.plan_line(shot, sp.get("fidelity")))
            rv = adherence.find_review(rec.root, key, None, m["sha256"], plan_sha)
            sg = still_gate(rec, m, key, overrides)
            face = face_state(rec, sid, [{"key": key, "path": m["path"]}], cli._expects_face(shot), face_dir)
            st = stills_stats.get(m["sha256"])
            parts = {"identity": ({"state": {"not_run": "not_run:identity"}.get(ident.get(n), ident.get(n))}
                                  if shot.get("bible_refs") else None),
                     "period": {"owl": sg["owl"], "review": rv["period"] if rv else None},
                     "anatomy": {"faces": "not_run:faces" if face == "not_run" else face,
                                 "hands": _lower(sg["hands"], rv["hands"] if rv else None)},
                     "technical": technical(st, med_s, "stills"), "sync": _sync(shot, timing, length),
                     "adherence": _review_state(rv),
                     "inputs_sha256": {"media": m["sha256"], "plan_line": plan_sha,
                                       **({"gate": sg["sha256"]} if sg["sha256"] else {}),
                                       **({"review": _sha_text(json.dumps(rv, sort_keys=True))} if rv else {})},
                     "scene": sid, "shot": n, "hook": bool(rv and rv["hook"]),
                     "media": {"path": cli._root_path(rec, m["path"]), "picked": m["picked"]},
                     "advisory": sg["advisory"]}
            sc = _score_one(key, "stills", m["job_id"], list(shot.get("bible_refs") or []), parts)
            sc["flags"] = list(sc["flags"]) + ([f"stills gate: {sg['why']}"] if sg.get("why") and sg["owl"] is None else [])
            scores[key] = sc
        for n, takes in sorted(g["takes"].items()):
            shot = by_n[n]
            if not takes:
                unscored[f"{sid}-{n}"] = "no take of this Wan shot is imported yet"
                continue
            plan_sha = adherence.plan_line_sha256(adherence.plan_line(shot, sp.get("fidelity")))
            per_take = {}
            for j, tk in enumerate(takes, 1):
                rv = adherence.find_review(rec.root, f"{sid}-{n}", tk["end"], tk["sha256"], plan_sha)
                if shot.get("motion") == "sketch":   # no face, motion or identity gate, no start still
                    parts = {"illustration": True, "identity": None, "period": {"owl": None, "review": rv["period"] if rv else None},
                             "anatomy": {"hands": rv["hands"] if rv else None},
                             "technical": technical(clip_stats.get(tk["sha256"]), med_c, "film_clips"),
                             "sync": _sync(shot, timing, length), "adherence": _review_state(rv),
                             "inputs_sha256": {"media": tk["sha256"], "plan_line": plan_sha,
                                               **({"review": _sha_text(json.dumps(rv, sort_keys=True))} if rv else {})},
                             "scene": sid, "shot": n, "take": tk["end"], "hook": bool(rv and rv["hook"]),
                             "media": {"path": [cli._root_path(rec, f) for f in tk["files"]]}}
                    per_take[tk["end"]] = (tk, _score_one(f"{sid}-{n}", "film_clips", tk["job_id"],
                                                          list(shot.get("bible_refs") or []), parts))
                    continue
                faces = face_state(rec, sid, [{"key": k, "path": f} for k, f in zip(tk["chain"], tk["files"])],
                                   cli._expects_face(shot), face_dir)
                motion = _worst_of([motion_state(rec, f, overrides) for f in tk["files"]])
                edges = _worst_of([edges_state(f, overrides) for f in tk["files"]])
                owl = start_still_owl(rec, t, tk["job_id"], tk["items"][0], index, overrides)
                st = clip_stats.get(tk["sha256"])
                parts = {"identity": ({"state": {"not_run": "not_run:identity"}.get(ident.get(1000 * n + j), ident.get(1000 * n + j))}
                                      if shot.get("bible_refs") else None),
                         "period": {"owl": owl, "review": rv["period"] if rv else None},
                         "anatomy": {"faces": "not_run:faces" if faces == "not_run" else faces, "motion": motion,
                                     "edges": edges, "hands": rv["hands"] if rv else None},
                         "technical": technical(st, med_c, "film_clips"), "sync": _sync(shot, timing, length),
                         "adherence": _review_state(rv),
                         "inputs_sha256": {"media": tk["sha256"], "plan_line": plan_sha,
                                           **({"review": _sha_text(json.dumps(rv, sort_keys=True))} if rv else {})},
                         "scene": sid, "shot": n, "take": tk["end"], "hook": bool(rv and rv["hook"]),
                         "media": {"path": [cli._root_path(rec, f) for f in tk["files"]]}}
                per_take[tk["end"]] = (tk, _score_one(f"{sid}-{n}", "film_clips", tk["job_id"],
                                                      list(shot.get("bible_refs") or []), parts))
            rank = {"blocked": 0, "fail": 1, "review": 2, "pass": 3}   # the film uses its best take
            best_tk, best = max(per_take.values(), key=lambda p: (rank[p[1]["status"]], p[1]["total"]))
            newest = max(per_take.values(), key=lambda p: round_of(base["film_clips"], p[0]["job_id"]) or 0)[0]
            # the row names the newest take's job (what orchestrate checks against the latest round); its total and
            # verdict are the best take's, and `takes` lists every take's total
            scores[f"{sid}-{n}"] = dict(best, job_id=newest["job_id"], take=best_tk["end"],
                                        takes={k: v[1]["total"] for k, v in per_take.items()})
        # the newest round of each kind this scene was scored against, recorded only once root's review of it is complete (a
        # score made before it stays "to be scored" for orchestrate, which scores again when the reviews have landed). A
        # scene with nothing scorable yet (stills still to be picked) is recorded too: scoring it again would change nothing.
        jobs = {k: f for k, f in ((k, family_id(base[k], latest[k])) for k in KINDS if latest[k] is not None)
                if adherence.requested(rec.root, f) and not adherence.pending(rec.root, f)}
        write_scene(rec.root, sid, scores, film, jobs, unscored)
        result[sid] = {"scores": scores, "unscored": unscored}
    return result


def _lower(a, b):
    """The lower of two pass|review|fail states (None where unmeasured; a missing second finding leaves the first)."""
    if a is None:
        return None
    if b is None:
        return a
    sb = {"ok": "pass", "defect": "fail"}.get(b, b)
    return min((a, sb), key=lambda s: FACTOR.get(s, 0.0))
