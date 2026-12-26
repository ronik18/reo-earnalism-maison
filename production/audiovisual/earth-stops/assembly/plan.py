"""Shared readers for the Earth-stops assembly tools: the timing (version 5 by default, any version by argument), the shot plan
(direction manifest v4), the narration master's identity check, and the edit decision list (EDL).

Standard library only, plus ffprobe for the EDL's file checks.  `load_*`, `narration_check` and `evaluate` write nothing;
`python3 plan.py --edl OUT.json` writes the EDL (see `main`).
"""
import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
EARTH = HERE.parent
ROOT = HERE.parents[3]
DEFAULT_TIMING_VERSION = 5
MEDIA = EARTH / "media"
SOUND = EARTH / "sound"
MANIFEST = ROOT / "docs/media-studio/flagship/earth-stops/direction-manifest-v4.md"
FPS = 24


def sha256(path, chunk=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(chunk)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def timing_path(version=DEFAULT_TIMING_VERSION):
    return EARTH / "timing" / f"timing-v{int(version)}.json"


TIMING = timing_path()


def load_timing(path=None):
    """The timing file: a path, or a version number (5 is the default).  Refuses a file whose frames do not add up."""
    if path is None:
        path = TIMING
    elif isinstance(path, int):
        path = timing_path(path)
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    if d.get("fps") != FPS:
        raise ValueError("timing is not 24 fps")
    shots = d["shots"]
    pos = 0
    for s in shots:
        if s["start_frame"] != pos or s["end_frame"] - s["start_frame"] != s["frames"]:
            raise ValueError(f"shot {s['shot']}: frames do not follow on from the shot before")
        pos = s["end_frame"]
    if pos != d["totals"]["master_frames"]:
        raise ValueError("shot frames do not add up to the master's frame count")
    return d


def parse_table1(text):
    """{shot: {mode, kind, plate, fill, cover, counts, lane, line}} from 'table 1: timing and plate conditions'."""
    out = {}
    part = text.split("## Shot plan (65 shots), table 1", 1)[1].split("\n## ", 1)[0]
    for ln in part.splitlines():
        c = [x.strip() for x in ln.strip().strip("|").split("|")]
        if len(c) == 17 and c[0].isdigit():
            out[int(c[0])] = {"span": c[1], "line": c[2], "mode": c[10], "kind": c[11], "plate": c[12],
                              "fill": c[13], "cover": c[14], "counts": c[15], "lane": c[16]}
    return out


def parse_table2_templates(text):
    out = {}
    part = text.split("## Shot plan, table 2: content", 1)[1].split("\n## ", 1)[0]
    for ln in part.splitlines():
        c = [x.strip() for x in ln.strip().strip("|").split("|")]
        if len(c) >= 6 and c[0].isdigit():
            out[int(c[0])] = c[1]
    return out


def load_plan(path=MANIFEST):
    text = Path(path).read_text(encoding="utf-8")
    t1, t2 = parse_table1(text), parse_table2_templates(text)
    for k, v in t1.items():
        v["template"] = t2.get(k, "")
    return t1


def counted_shots(plan):
    """Shots the plan counts toward R-D4: a rendered plate (mode P) whose 'Counts' column says yes."""
    return sorted(k for k, v in plan.items() if v["mode"] == "P" and v["counts"].lower() == "yes")


def plate_share(timing, plan, exclude=()):
    """(counted_frames, master_frames, share, counted_shot_list); `exclude` drops shots from the count."""
    shots = [k for k in counted_shots(plan) if k not in set(exclude)]
    frames = {s["shot"]: s["frames"] for s in timing["shots"]}
    cf = sum(frames[k] for k in shots)
    mf = timing["totals"]["master_frames"]
    return cf, mf, cf / mf, shots


# ---------------------------------------------------------------------------------------------------------------------
# The narration master's identity (fails closed)

def read_json_file(path, kind):
    """The parsed review-state.json (kind 'review') or source-rulings.json (kind 'rulings'); {} when the file is absent.  Raises
    PlanError naming the file and the FIRST problem (bad JSON with its position, or a part that is not the object it must be)."""
    path = Path(path)
    if not path.is_file():
        return {}
    try:
        d = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, OSError) as e:
        where = f" at line {e.lineno} column {e.colno}" if isinstance(e, json.JSONDecodeError) else ""
        why = e.msg if isinstance(e, json.JSONDecodeError) else str(e)
        raise PlanError(f"{path.name} is not readable JSON: {why}{where}") from None
    if not isinstance(d, dict):
        raise PlanError(f"{path.name}: the top level is not a JSON object")
    parts = ("shots",) if kind == "review" else ("shots", "colour")
    for part in parts:
        v = d.get(part, {})
        if not isinstance(v, dict):
            raise PlanError(f"{path.name}: '{part}' is not a JSON object")
        for k, row in v.items():
            if not isinstance(row, dict):
                raise PlanError(f"{path.name}: {part}.{k} is not a JSON object")
            if kind == "review" and not isinstance(row.get("builds", {}), dict):
                raise PlanError(f"{path.name}: shots.{k}.builds is not a JSON object")
            if kind == "review" and not isinstance(row.get("accepted_sha256", []), list):
                raise PlanError(f"{path.name}: shots.{k}.accepted_sha256 is not a list")
    return d


class PlanError(Exception):
    pass


def read_media_manifest(folder):
    p = Path(folder) / ".media.json"
    if not p.is_file():
        return {}
    return json.loads(p.read_text(encoding="utf-8")).get("files", {})


def narration_check(timing_file=None, version=DEFAULT_TIMING_VERSION, media=MEDIA, sound=SOUND, hash_file=None):
    """Identity of narration-master-v{version}.wav.  The wav's sha256 must equal the one the media manifest names and the one
    `sound/narration-master-v{version}.json` names, and that record must name this timing file's sha256 (the timing file
    itself holds no hash of the wav).  Raises PlanError on any difference; returns the facts."""
    hash_file = hash_file or sha256
    timing_file = Path(timing_file) if timing_file else timing_path(version)
    name = f"narration-master-v{version}"
    wav = Path(media) / name / f"{name}.wav"
    if not wav.is_file():
        raise PlanError(f"the narration master {wav} is not stored here")
    rec_path = Path(sound) / f"{name}.json"
    if not rec_path.is_file():
        raise PlanError(f"no narration record {rec_path}")
    record = json.loads(rec_path.read_text(encoding="utf-8"))
    entry = read_media_manifest(wav.parent).get(wav.name)
    if not entry:
        raise PlanError(f"{wav.name} is not in {wav.parent.name}/.media.json")
    actual = hash_file(wav)
    named = {"media manifest": entry["sha256"], "narration record": record.get("sha256")}
    for who, h in named.items():
        if h != actual:
            raise PlanError(f"narration master {wav.name}: sha256 {actual} but the {who} names {h}")
    timing_hash = hash_file(timing_file)
    if record.get("timing_sha256") != timing_hash:
        raise PlanError(f"the narration record names timing sha256 {record.get('timing_sha256')}, "
                        f"but {timing_file.name} is {timing_hash}")
    return {"file": str(wav), "sha256": actual, "bytes": wav.stat().st_size, "named_by": sorted(named),
            "record": rec_path.name, "record_sha256": hash_file(rec_path), "timing_sha256": timing_hash}


# ---------------------------------------------------------------------------------------------------------------------
# The edit decision list

SHOT_FILE = re.compile(r"^shot-(\d{1,2})(?:-finished)?\.(mov|mp4)$")
SEQ_FRAME = re.compile(r"^(mv-\d)_(\d{4})\.png$")
SEQ_TAR = re.compile(r"^(mv-\d)-frames-(\d{4})-(\d{4})\.tar$")
WANT_SIZE = (1920, 1080)
EXPECTS = {("V", "-"): "finished diagram clip (vector lane, shot-NN-finished.mp4)",
           ("C", "-"): "finished title card (vector lane's card template)",
           ("P", "STILL"): "finished composite clip (plate with overlay, shot-NN.mov)",
           ("P", "MOVING"): "finished composite clip, or frames of the moving clip (mv-N_NNNN.png) with the overlay still to come"}
REVIEW_STATE = HERE / "review-state.json"
RULINGS = HERE / "source-rulings.json"


def lane_of(folder_name):
    if folder_name.startswith("composite"):
        return "composite"
    if folder_name.startswith("diagram"):
        return "vector"
    if folder_name.startswith("moving"):
        return "earth-render"
    return "unclassified"


def probe_video(path):
    """{width, height, fps, frames (decoded), codec, pix_fmt} of the first video stream; ValueError if it has none or cannot decode."""
    r = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_streams", "-of", "json",
                        str(path)], capture_output=True, text=True)
    if r.returncode != 0:
        raise ValueError(r.stderr.strip()[-300:] or "ffprobe failed")
    streams = json.loads(r.stdout).get("streams", [])
    if not streams:
        raise ValueError("no video stream")
    v = streams[0]
    num, den = (int(x) for x in v["r_frame_rate"].split("/"))
    return {"width": v["width"], "height": v["height"], "fps": num / den if den else 0.0, "codec": v["codec_name"],
            "pix_fmt": v.get("pix_fmt"), "frames": int(v.get("nb_read_frames") or 0),
            "color_range": _tag(v.get("color_range")), "color_space": _tag(v.get("color_space")),
            "color_primaries": _tag(v.get("color_primaries")), "color_transfer": _tag(v.get("color_transfer"))}


def _tag(x):
    return None if x in (None, "", "unknown", "unspecified", "reserved") else x


# ffmpeg's tag names -> the names the converter takes.  Anything else is refused, never guessed.
MATRIX = {"bt709": "bt709", "bt601": "bt601", "smpte170m": "bt601", "bt470bg": "bt601", "bt2020nc": "bt2020"}
RANGE = {"tv": "tv", "mpeg": "tv", "limited": "tv", "pc": "pc", "jpeg": "pc", "full": "pc"}
# The film is SDR bt709.  The decoder converts matrix and range only, so a source is usable only when its declared (or ruled)
# primaries and transfer already are bt709 SDR: nothing else is converted, and HDR or other gamuts are refused, never guessed.
SDR_PRIMARIES = ("bt709",)
SDR_TRANSFER = ("bt709",)
COLOUR_KEYS = (("range", "color_range"), ("matrix", "color_space"), ("primaries", "color_primaries"), ("transfer", "color_transfer"))


def colour_of(info, ruling=None):
    """The clip's colour declaration and the conversion that will be applied: {range, matrix, primaries, transfer,
    missing: [..], conversion: {in_matrix, in_range, basis} | None}.  A tag the file lacks is `missing`; the conversion is then
    only set when `ruling` (a colour ruling for this clip) gives all four values.  Never ffmpeg's default guess."""
    c = {k: info.get(t) for k, t in COLOUR_KEYS}
    missing = [k for k, _ in COLOUR_KEYS if not c[k]]
    out = dict(c, missing=missing, conversion=None, basis="tags")
    use = c
    if missing:
        out["basis"] = "ruling" if ruling else "none"
        if ruling and all(ruling.get(k) for k, _ in COLOUR_KEYS):
            use = {k: ruling[k] for k, _ in COLOUR_KEYS}
            out["ruling"] = {k: ruling.get(k) for k in ("by", "at", "reason")}
            out["declared"] = use
            out["missing_after_ruling"] = []
        else:
            out["missing_after_ruling"] = missing
            return out
    if use["matrix"] not in MATRIX or use["range"] not in RANGE:
        out["missing_after_ruling"] = [f"unsupported matrix/range {use['matrix']}/{use['range']}"]
        return out
    if use["primaries"] not in SDR_PRIMARIES or use["transfer"] not in SDR_TRANSFER:
        out["missing_after_ruling"] = [f"unsupported primaries/transfer {use['primaries']}/{use['transfer']} "
                                       "(the film is SDR bt709; no gamut or transfer conversion is made)"]
        return out
    out["missing_after_ruling"] = []
    out["conversion"] = {"in_matrix": MATRIX[use["matrix"]], "in_range": RANGE[use["range"]], "basis": out["basis"]}
    return out


def find_candidates(media=MEDIA, moving=None):
    """(finished, sequences, unusable): finished = {shot: [cand]} for shot-NN[-finished].mov|mp4 entries of every .media.json
    (present or not); sequences = {clip: [cand]} for mv-N_NNNN.png entries; unusable = notes (tar archives)."""
    finished, seqs, unusable = {}, {}, []
    for mf in sorted(Path(media).rglob(".media.json")):
        folder = mf.parent
        files = json.loads(mf.read_text(encoding="utf-8")).get("files", {})
        fname = str(folder.relative_to(media))
        groups = {}
        for name, e in files.items():
            m = SHOT_FILE.match(name)
            if m:
                finished.setdefault(int(m.group(1)), []).append({
                    "lane": lane_of(fname.split("/")[0]), "folder": fname, "file": name, "form": "video",
                    "manifest_sha256": e["sha256"], "path": str(folder / name), "present": (folder / name).is_file()})
                continue
            m = SEQ_FRAME.match(name)
            if m:
                groups.setdefault(m.group(1), {})[int(m.group(2))] = (name, e["sha256"])
                continue
            m = SEQ_TAR.match(name)
            if m:
                unusable.append({"folder": fname, "file": name, "clip": m.group(1).upper(),
                                 "why": f"frames {int(m.group(2))} to {int(m.group(3))} held in a tar archive, not a frame folder"})
        for clip, frames in groups.items():
            seqs.setdefault(clip.upper(), []).append({"lane": lane_of(fname.split("/")[0]), "folder": fname, "form": "png-sequence",
                                                      "pattern": f"{clip}_%04d.png", "frames": frames, "path": str(folder)})
    return finished, seqs, unusable


# What review-state.json can say about one build (a sha256) of a shot, in `builds`:
#   ACCEPTED_AS_CLIP      an independent review accepted this build as a clip
#   SENT_BACK             a review (or root's read before a review) found fixes needed; the shot is in a fix pass
#   SUPERSEDED            a later build replaced it (it may have been accepted or sent back in its day)
#   REVIEWED_NOT_ACCEPTED a review judged it without a clip verdict (never counts as accepted)
#   WITH_REVIEWER         built and handed to a review that has not answered
#   TAKEN_AS_CLIP        root's ruling takes this build as the clip after a review that stopped short of a clip verdict (never counts as accepted)
BUILD_DISPOSITIONS = ("ACCEPTED_AS_CLIP", "SENT_BACK", "SUPERSEDED", "REVIEWED_NOT_ACCEPTED", "WITH_REVIEWER", "TAKEN_AS_CLIP")


def review_of(shot, sha, state):
    """('ACCEPTED' | 'NOT_ACCEPTED' | 'NOT_REVIEWED' | 'REVIEWED_NOT_ACCEPTED' | 'WITH_REVIEWER', problem code, problem text,
    evidence) for one build of a shot.

    A shot's row in review-state.json names the builds an independent review accepted as clips (`accepted_sha256`) and may give
    each build's own disposition (`builds`, see BUILD_DISPOSITIONS).  A build that is not among them is not accepted: either it
    was rebuilt after the review, or the row says why (`problem_code`, `problem`)."""
    e = (state or {}).get("shots", {}).get(str(shot))
    if not e:
        return "NOT_REVIEWED", None, None, None
    b = (e.get("builds") or {}).get(sha)
    if b:
        d, ev = b.get("disposition"), b.get("evidence") or e.get("evidence")
        if d == "ACCEPTED_AS_CLIP":
            return "ACCEPTED", None, None, ev
        if d in ("SENT_BACK", "SUPERSEDED"):
            return "NOT_ACCEPTED", d, b.get("note", ""), ev
        if d in ("REVIEWED_NOT_ACCEPTED", "WITH_REVIEWER", "TAKEN_AS_CLIP"):
            return d, None, b.get("note", ""), ev
    if sha in e.get("accepted_sha256", []):
        return "ACCEPTED", None, None, e.get("evidence")
    if e.get("problem_code"):
        return "NOT_ACCEPTED", e["problem_code"], e.get("problem", ""), e.get("evidence")
    if e.get("accepted_sha256"):
        return "NOT_ACCEPTED", "NOT_THE_ACCEPTED_BUILD", (
            "not the build the review accepted (accepted sha256 " + ", ".join(h[:12] for h in e["accepted_sha256"]) +
            "): rebuilt after the review, or an older build"), e.get("evidence")
    if e.get("builds"):
        return "NOT_ACCEPTED", "NOT_A_NAMED_BUILD", "a build the review state does not name: rebuilt after the reviews filed for this shot", e.get("evidence")
    return "NOT_ACCEPTED", "REBUILT_NOT_RE_REVIEWED", "rebuilt after a review that judged an earlier build BELOW; not re-reviewed", e.get("evidence")


def evaluate_video(cand, shot, want_frames, state, probe=probe_video, hash_file=sha256, colour_rulings=None):
    """Facts and problems of one finished clip: [(code, text)] empty when it can be used as it stands."""
    out = {"problems": [], "review": "NOT_REVIEWED"}
    path = Path(cand["path"])
    sha = hash_file(path)
    out["actual_sha256"] = sha
    if sha != cand["manifest_sha256"]:
        out["problems"].append(("HASH_MISMATCH", f"file sha256 {sha[:12]} but the media manifest says {cand['manifest_sha256'][:12]}"))
    try:
        i = probe(path)
    except ValueError as e:
        out["problems"].append(("UNDECODABLE", str(e)))
        return out
    out["probe"] = i
    col = colour_of(i, (colour_rulings or {}).get(cand["manifest_sha256"]))
    out["colour"] = col
    if col["missing_after_ruling"]:
        if all(x.startswith("unsupported") for x in col["missing_after_ruling"]):
            out["problems"].append(("UNTAGGED_COLOUR", "colour not usable: " + "; ".join(col["missing_after_ruling"])))
        else:
            out["problems"].append(("UNTAGGED_COLOUR", "no colour " + ", ".join(col["missing_after_ruling"]) + " tag in the file and no complete "
                                    f"colour ruling for sha256 {cand['manifest_sha256'][:12]} in source-rulings.json"))
    if i["frames"] != want_frames:
        out["problems"].append(("FRAMES", f"{i['frames']} frames, timing says {want_frames} ({i['frames'] - want_frames:+d})"))
    if (i["width"], i["height"]) != WANT_SIZE:
        out["problems"].append(("SIZE", f"{i['width']}x{i['height']}, a finished clip must be {WANT_SIZE[0]}x{WANT_SIZE[1]}"))
    if abs(i["fps"] - FPS) > 1e-6:
        out["problems"].append(("FPS", f"{i['fps']:g} fps, not {FPS}"))
    rv, code, text, ev = review_of(shot, cand["manifest_sha256"], state)
    out["review"], out["review_evidence"] = rv, ev
    if rv == "NOT_ACCEPTED":
        out["problems"].append((code, text))
    return out


def evaluate_sequence(seq, clip, in_frame, frames, probe=probe_video, hash_file=sha256):
    """A frame sequence for the span [in_frame, in_frame + frames) of the moving clip; file numbers are 1-based."""
    out = {"problems": [], "review": "NOT_REVIEWED", "raw_plate": True}
    need = range(in_frame + 1, in_frame + frames + 1)
    have = [n for n in need if n in seq["frames"] and (Path(seq["path"]) / seq["frames"][n][0]).is_file()]
    out["frames_available"] = len(have)
    if len(have) < frames:
        first_missing = next(n for n in need if n not in have)
        out["problems"].append(("INCOMPLETE", f"{len(have)} of the {frames} frames {need[0]}-{need[-1]} of {clip} are stored "
                                              f"(first missing {first_missing})"))
        return out
    for n in need:
        name, want = seq["frames"][n]
        if hash_file(Path(seq["path"]) / name) != want:
            out["problems"].append(("HASH_MISMATCH", f"{name} differs from the media manifest"))
            return out
    try:
        i = probe(Path(seq["path"]) / seq["frames"][need[0]][0])
    except ValueError as e:
        out["problems"].append(("UNDECODABLE", str(e)))
        return out
    out["probe"] = {"width": i["width"], "height": i["height"], "codec": i["codec"], "pix_fmt": i["pix_fmt"], "frames": frames}
    out["colour"] = {"range": "pc", "matrix": "rgb", "primaries": "bt709", "transfer": "bt709", "missing": [], "basis": "png rgb frames",
                     "conversion": {"in_matrix": None, "in_range": "pc", "basis": "rgb pixel format; primaries and transfer taken as bt709"}}
    return out


def build_edl(timing_file=None, version=DEFAULT_TIMING_VERSION, media=MEDIA, manifest=MANIFEST, review_file=REVIEW_STATE,
              rulings_file=RULINGS, probe=probe_video, hash_file=sha256, now=None, sound=SOUND):
    """The edit decision list (a dict) for every shot of the timing."""
    timing_file = Path(timing_file) if timing_file else timing_path(version)
    timing = load_timing(timing_file)
    narr = narration_check(timing_file, version, media=media, sound=sound, hash_file=hash_file)
    plan = load_plan(manifest)
    state = read_json_file(review_file, "review")
    rj = read_json_file(rulings_file, "rulings")
    rulings, colour_rulings = rj.get("shots", {}), rj.get("colour", {})
    finished, seqs, unusable = find_candidates(media)
    moving = {}
    for clip, d in timing.get("moving_clips", {}).items():
        for s in d["shots"]:
            moving[s["shot"]] = (clip, s["clip_start_frame"], s["frames"])
    shots = []
    for s in timing["shots"]:
        n = s["shot"]
        p = plan.get(n, {})
        row = {"shot": n, "start_frame": s["start_frame"], "frames": s["frames"], "mode": p.get("mode"), "kind": p.get("kind"),
               "plan_lane": p.get("lane"), "plate": p.get("plate"),
               "expects": EXPECTS.get((p.get("mode"), p.get("kind") if p.get("mode") == "P" else "-"), "")}
        cands = []
        notes = []
        absent = []
        for c in finished.get(n, []):
            (cands if c["present"] else absent).append(dict(c))
        if n in moving:
            clip, in_f, fr = moving[n]
            if fr != s["frames"]:
                raise PlanError(f"shot {n}: the timing's moving-clip span is {fr} frames, the shot is {s['frames']}")
            for sq in seqs.get(clip, []):
                cands.append(dict(sq, clip=clip, in_frame=in_f, out_frame=in_f + fr))
            notes += [f"{u['folder']}/{u['file']}: {u['why']}" for u in unusable if u["clip"] == clip]
        # one candidate per distinct content (two folders holding the same bytes are one source)
        seen, distinct = {}, []
        for c in cands:
            key = c.get("manifest_sha256") or (c["form"], c["folder"])
            if key in seen:
                seen[key]["also_in"] = seen[key].get("also_in", []) + [c["folder"]]
            else:
                seen[key] = c
                distinct.append(c)
        for c in distinct:
            if c["form"] == "video":
                c["evaluation"] = evaluate_video(c, n, s["frames"], state, probe, hash_file, colour_rulings)
            else:
                c["evaluation"] = evaluate_sequence(c, c["clip"], c["in_frame"], s["frames"], probe, hash_file)
        row["candidates"] = [_cand_summary(c) for c in distinct]
        row["absent_candidates"] = [{"folder": c["folder"], "file": c["file"], "manifest_sha256": c["manifest_sha256"]} for c in absent]
        row["notes"] = notes
        ruling = rulings.get(str(n))
        chosen, why = None, None
        if not distinct:
            row["state"], row["reasons"] = "MISSING", [{"code": "NO_CLIP", "text": "no clip stored for this shot"}] + \
                [{"code": "NOTE", "text": t} for t in notes] + \
                [{"code": "NOT_HERE", "text": f"manifest lists {a['folder']}/{a['file']} but the file is not stored here"} for a in row["absent_candidates"]]
        elif ruling:
            chosen = next((c for c in distinct if c.get("manifest_sha256") == ruling.get("sha256")), None)
            if chosen is None:
                row["state"], row["reasons"] = "MISSING", [{"code": "RULING_UNMET", "text": f"the ruling names sha256 {str(ruling.get('sha256'))[:12]}, no stored clip has it"}]
            why = ruling
        elif len(distinct) > 1:
            row["state"] = "AMBIGUOUS"
            row["reasons"] = [{"code": "AMBIGUOUS", "text": f"{len(distinct)} different clips stored for this shot; root rules in source-rulings.json"}]
        else:
            chosen = distinct[0]
        if chosen is not None:
            ev = chosen["evaluation"]
            row["source"] = _source_of(chosen, ev, why)
            probs = ev["problems"]
            if not probs:
                row["state"], row["reasons"] = "READY", []
            elif all(code == "INCOMPLETE" for code, _ in probs):
                row["state"] = "MISSING"
                row["reasons"] = [{"code": c, "text": t} for c, t in probs] + [{"code": "NOTE", "text": t} for t in notes]
            else:
                row["state"] = "STALE"
                row["reasons"] = [{"code": c, "text": t} for c, t in probs]
        row.setdefault("source", None)
        shots.append(row)
    findings = []
    for r in shots:
        for c in r["candidates"]:
            if c.get("colour") and c["colour"]["missing_after_ruling"]:
                findings.append({"shot": r["shot"], "folder": c["folder"], "file": c.get("file"), "sha256": c.get("sha256"),
                                 "missing_tags": c["colour"]["missing"], "unresolved": c["colour"]["missing_after_ruling"]})
    counts = {k: sorted(r["shot"] for r in shots if r["state"] == k) for k in ("READY", "MISSING", "STALE", "AMBIGUOUS")}
    return {"schema": "earth-stops.edl/1", "version": int(version), "built_utc": now or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "fps": FPS, "size": list(WANT_SIZE),
            "timing": {"file": timing_file.name, "sha256": hash_file(timing_file), "master_frames": timing["totals"]["master_frames"]},
            "direction_manifest": {"file": Path(manifest).name, "sha256": hash_file(manifest),
                                   "note": "amendment 4 is adopted; amendments 5, 6 and 7 are drafts and change no source here"},
            "narration": narr,
            "review_state": {"file": Path(review_file).name, "sha256": hash_file(review_file)} if Path(review_file).is_file() else None,
            "rulings": {"file": Path(rulings_file).name, "sha256": hash_file(rulings_file)} if Path(rulings_file).is_file() else None,
            "colour_findings": findings,
            "counts": {k: len(v) for k, v in counts.items()}, "shots_by_state": counts, "shots": shots}


def _cand_summary(c):
    ev = c["evaluation"]
    d = {"lane": c["lane"], "folder": c["folder"], "form": c["form"], "problems": [{"code": a, "text": b} for a, b in ev["problems"]],
         "review": ev["review"]}
    if c["form"] == "video":
        d.update(file=c["file"], sha256=c["manifest_sha256"], also_in=c.get("also_in", []), probe=ev.get("probe"), colour=ev.get("colour"))
    else:
        d.update(pattern=c["pattern"], clip=c["clip"], frames_available=ev["frames_available"], probe=ev.get("probe"))
    return d


def _source_of(c, ev, ruling):
    if c["form"] == "video":
        n_frames = ev.get("probe", {}).get("frames")
        src = {"lane": c["lane"], "folder": c["folder"], "file": c["file"], "form": "video", "sha256": c["manifest_sha256"],
               "path": c["path"], "in_frame": 0, "out_frame": n_frames, "probe": ev.get("probe")}
    else:
        src = {"lane": c["lane"], "folder": c["folder"], "form": "png-sequence", "pattern": c["pattern"], "path": c["path"],
               "clip": c["clip"], "in_frame": c["in_frame"], "out_frame": c["out_frame"], "first_file_number": c["in_frame"] + 1,
               "raw_plate": True, "transform": "scale to the film size (Lanczos), no crop: the plan's crop is a draft",
               "files": {f"{n:04d}": c["frames"][n][1] for n in range(c["in_frame"] + 1, c["out_frame"] + 1) if n in c["frames"]},
               "probe": ev.get("probe")}
    src["colour"] = ev.get("colour")
    src["review"] = ev["review"]
    src["review_evidence"] = ev.get("review_evidence")
    if ruling:
        src["ruled_by"] = {k: ruling.get(k) for k in ("by", "at", "reason")}
    return src


REBUILT_CODES = ("NOT_THE_ACCEPTED_BUILD", "REBUILT_NOT_RE_REVIEWED", "NOT_A_NAMED_BUILD")


class Cache:
    """sha256 and probe results of big files, keyed by path, size and mtime; a plain json file, for re-runs only."""

    def __init__(self, path):
        self.path = Path(path)
        self.d = json.loads(self.path.read_text()) if self.path.is_file() else {"sha": {}, "probe": {}}

    def _key(self, p):
        st = Path(p).stat()
        return f"{Path(p).resolve()}|{st.st_size}|{st.st_mtime_ns}"

    def sha(self, p):
        k = self._key(p)
        if k not in self.d["sha"]:
            self.d["sha"][k] = sha256(p)
        return self.d["sha"][k]

    def probe(self, p):
        k = self._key(p)
        if k not in self.d["probe"]:
            self.d["probe"][k] = probe_video(p)
        return self.d["probe"][k]

    def save(self):
        self.path.write_text(json.dumps(self.d))


# ---------------------------------------------------------------------------------------------------------------------
# The shot board: what the film can be assembled from right now (paper only; nothing is decoded again here)

BOARD_STATES = ("READY-ACCEPTED", "READY-TAKEN", "READY-UNREVIEWED", "IN-FIX", "MISSING", "STALE", "AMBIGUOUS")

# How the moving clips are used (direction manifest v4, 'Use of the frames', with amendment 7 items 7 and 8 for the crops of MV-2);
# the frame spans and sizes come from the timing and the plan, these strings are the plan's own crop and path words.
MOVING_CLIP_SIZE = {"MV-1": (1920, 1080), "MV-2": (2560, 1440), "MV-3": (2560, 1440)}
MOVING_PLAN = {
    1: "full frame, slow push in", 2: "full frame, same push",
    5: "crop of no more than 1.25 times on the equator band, push toward the equator, placed on the picture as rendered (amendment 7 item 7)",
    7: "locked full frame",
    13: "crop of no more than 1.25 times on the upper part, slow push (amendment 7 item 7)",
    59: "locked full frame", 37: "crop toward the upper left, locked",
    61: "locked full frame", 64: "reverse push from a 1.08 crop to the full frame"}
STILL_FROM_MOVING = {3: ("MV-1", 358), 4: ("MV-1", 358), 53: ("MV-1", 358)}   # PL-2: the last frame of shot 02 (amendment 7 item 8)


def board_state(row):
    """One of BOARD_STATES for an EDL row: READY-ACCEPTED (a review accepted this exact build; bytes, hash, frames, colour
    all in order), READY-TAKEN (root's ruling takes this build as the clip after a review without a clip verdict), READY-UNREVIEWED (in order, no clip acceptance), IN-FIX (the build was sent back), MISSING, STALE (any other
    problem, including a build rebuilt after its review) or AMBIGUOUS (two or more different builds and no ruling)."""
    st = row["state"]
    if st == "READY":
        rv = (row.get("source") or {}).get("review")
        return "READY-ACCEPTED" if rv == "ACCEPTED" else "READY-TAKEN" if rv == "TAKEN_AS_CLIP" else "READY-UNREVIEWED"
    if st == "STALE" and any(r["code"] == "SENT_BACK" for r in row["reasons"]):
        return "IN-FIX"
    return st


def packet_count(path):
    """Packets of the first video stream, read from the container without decoding (one packet is one frame in these files)."""
    r = subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v:0", "-show_entries", "stream=nb_read_packets",
                        "-of", "csv=p=0", str(path)], capture_output=True, text=True)
    if r.returncode != 0 or not r.stdout.strip().split(",")[0].isdigit():
        raise ValueError(r.stderr.strip()[-200:] or "no packet count")
    return int(r.stdout.strip().split(",")[0])


def board_of(edl, review_state=None, packets=packet_count, now=None, timing=None):
    """The 65-row board from an EDL: {schema, built_utc, counts, rows, frame_mismatches, ambiguous, moving, ...}.  Reads only
    container headers (packets) of READY sources; the decoded counts are the EDL's own."""
    rs = (review_state or {}).get("shots", {})
    timing = timing or load_timing(EARTH / "timing" / edl["timing"]["file"])
    use = {}
    for clip, d in timing.get("moving_clips", {}).items():
        for sp in d["shots"]:
            use[sp["shot"]] = {"clip": clip, "own_or_reuse": sp.get("own_or_reuse"), "file_numbers": [sp["clip_start_frame"] + 1, sp["clip_start_frame"] + sp["frames"]],
                               "frames": sp["frames"], "clip_size": list(MOVING_CLIP_SIZE[clip]), "plan": MOVING_PLAN.get(sp["shot"])}
    rows, mism = [], []
    for r in edl["shots"]:
        n, src = r["shot"], r.get("source")
        row = {"shot": n, "start_frame": r["start_frame"], "frames_timing": r["frames"], "mode": r["mode"], "kind": r["kind"],
               "plan_lane": r["plan_lane"], "state": board_state(r), "edl_state": r["state"],
               "reasons": [f"{x['code']}: {x['text']}" for x in r["reasons"]]}
        if src and src["form"] == "video":
            col = src.get("colour") or {}
            row["source"] = {"lane": src["lane"], "folder": src["folder"], "file": src["file"], "sha256": src["sha256"],
                             "frames_decoded": (src.get("probe") or {}).get("frames"),
                             "colour": "tagged in the file" if col.get("basis") == "tags" else
                             ("declared by a colour ruling" if col.get("basis") == "ruling" else "undeclared"),
                             "ruled_by": src.get("ruled_by", {}).get("by"), "review": src["review"],
                             "review_evidence": src.get("review_evidence")}
            if row["state"].startswith("READY"):
                pk = packets(src["path"])
                row["source"]["frames_packets"] = pk
                if pk != r["frames"] or row["source"]["frames_decoded"] != r["frames"]:
                    mism.append({"shot": n, "timing": r["frames"], "decoded": row["source"]["frames_decoded"], "packets": pk})
        elif src:
            row["source"] = {"lane": src["lane"], "folder": src["folder"], "form": src["form"], "clip": src.get("clip"),
                             "frames_needed": r["frames"], "in_frame": src["in_frame"], "out_frame": src["out_frame"], "raw_plate": True}
        else:
            row["source"] = None
        cands = []
        for c in r["candidates"]:
            d = {"folder": c["folder"], "form": c["form"], "review": c["review"], "problems": [f"{p['code']}: {p['text']}" for p in c["problems"]]}
            if c["form"] == "video":
                d.update(file=c["file"], sha256=c["sha256"], frames_decoded=(c.get("probe") or {}).get("frames"), also_in=c.get("also_in", []))
                if c.get("probe") and c["probe"]["frames"] != r["frames"] and not row["state"].startswith("READY"):
                    mism.append({"shot": n, "timing": r["frames"], "decoded": c["probe"]["frames"], "folder": c["folder"], "sha256": c["sha256"][:12]})
            else:
                d.update(pattern=c["pattern"], frames_available=c.get("frames_available"))
            cands.append(d)
        row["candidates"] = cands
        if row["state"] == "AMBIGUOUS" and cands and all(any(x.startswith(("SENT_BACK", "SUPERSEDED")) for x in c["problems"]) for c in cands):
            # every stored build was sent back or superseded: nothing could be picked, the shot is in a fix pass
            row["state"] = "IN-FIX"
            row["reasons"].append("NOTE: every stored build was sent back or superseded; none is chosen")
        if r["absent_candidates"]:
            row["absent_from_this_checkout"] = [f"{a['folder']}/{a['file']}" for a in r["absent_candidates"]]
        if r["notes"]:
            row["notes"] = r["notes"]
        e = rs.get(str(n))
        if e:
            row["review_row"] = {"status": e.get("status"), "evidence": e.get("evidence")}
        if n in use:
            row["moving"] = use[n]
        if n in STILL_FROM_MOVING:
            clip, fr = STILL_FROM_MOVING[n]
            row["still_from_moving"] = {"clip": clip, "frame": fr, "why": "PL-2, the held still of the stopped globe (amendment 7 item 8)"}
        rows.append(row)
    return {"schema": "earth-stops.shot-board/1", "built_utc": now or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "timing": edl["timing"], "review_state": edl.get("review_state"), "rulings": edl.get("rulings"),
            "counts": {k: sum(1 for x in rows if x["state"] == k) for k in BOARD_STATES},
            "shots_by_state": {k: [x["shot"] for x in rows if x["state"] == k] for k in BOARD_STATES},
            "moving_clips": {c: {"frames_timing_needs": d["frames"], "size": list(MOVING_CLIP_SIZE[c]),
                                 "shots": [{"shot": sp["shot"], "file_numbers": [sp["clip_start_frame"] + 1, sp["clip_start_frame"] + sp["frames"]],
                                            "own_or_reuse": sp.get("own_or_reuse")} for sp in d["shots"]]}
                             for c, d in timing.get("moving_clips", {}).items()},
            "frame_mismatches": mism,
            "ambiguous": [{"shot": x["shot"], "candidates": [{"folder": c["folder"], "file": c.get("file"), "sha256": c.get("sha256"),
                                                                "review": c["review"], "problems": c["problems"]} for c in x["candidates"]]}
                          for x in rows if x["state"] == "AMBIGUOUS"],
            "rows": rows}


def write_edl(edl, out):
    Path(out).write_text(json.dumps(edl, indent=1) + "\n", encoding="utf-8")
    return sha256(out)


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="Write the edit decision list for the Earth-stops film.")
    ap.add_argument("--edl", required=True, help="output path, e.g. edl-v5.json")
    ap.add_argument("--timing-version", type=int, default=DEFAULT_TIMING_VERSION)
    ap.add_argument("--media", default=str(MEDIA))
    ap.add_argument("--review-state", default=str(REVIEW_STATE))
    ap.add_argument("--rulings", default=str(RULINGS))
    ap.add_argument("--board", help="also write the 65-row shot board (json) to this path")
    ap.add_argument("--cache", help="a json file that remembers the hashes and probes of unchanged files between runs")
    a = ap.parse_args(argv)
    cache = Cache(a.cache) if a.cache else None
    try:
        edl = build_edl(version=a.timing_version, media=a.media, review_file=a.review_state, rulings_file=a.rulings,
                        **({"hash_file": cache.sha, "probe": cache.probe} if cache else {}))
        if cache:
            cache.save()
    except PlanError as e:
        print(f"REFUSED: {e}")
        return 1
    h = write_edl(edl, a.edl)
    print(f"EDL {a.edl} sha256 {h}")
    if a.board:
        rs = read_json_file(a.review_state, "review")
        board = board_of(edl, rs)
        Path(a.board).write_text(json.dumps(board, indent=1) + "\n", encoding="utf-8")
        print(f"BOARD {a.board} sha256 {sha256(a.board)}: " + ", ".join(f"{k} {v}" for k, v in board["counts"].items()))
    for k, v in edl["shots_by_state"].items():
        print(f"  {k}: {len(v)}  {v}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
