"""Orchestra: route each shot to the video tool that performs best on it, keep identity and look uniform,
and stitch the clips from different models into one cut.

Pure planning and ffmpeg command building; it spends nothing and contacts no provider. The tool calls
themselves (Modal, vidIQ, ElevenLabs) are made by the root agent and recorded here as provenance.
The routing matrix lives in references/tool-routing.json (re-ranked after each comparison).
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path

REFS = Path(__file__).resolve().parents[2] / "references"
ROUTING_PATH = REFS / "tool-routing.json"
ROUTING_SCHEMA = "eav.tool-routing/1"
PLAN_SCHEMA = "eav.orchestra-plan/1"
FILM_W, FILM_H, FILM_FPS = 1280, 720, 24
GRADE_MAX_SHIFT = 0.12      # a clip whose mean luma or chroma sits further from the reference is retaken, not graded harder
GRADE_STRENGTH = 0.85


class OrchestraError(ValueError):
    pass


def load_routing(path=None) -> dict:
    p = Path(path) if path else ROUTING_PATH
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise OrchestraError(f"unreadable routing file {p}: {e}") from None
    if not isinstance(data, dict) or data.get("schema") != ROUTING_SCHEMA:
        raise OrchestraError(f"{p} is not a {ROUTING_SCHEMA} file")
    kinds, tools = data.get("shot_kinds"), data.get("tools")
    if not isinstance(kinds, dict) or not isinstance(tools, dict):
        raise OrchestraError("routing needs shot_kinds and tools")
    for kind, row in kinds.items():
        for t in row.get("ranked", []):
            if t not in tools:
                raise OrchestraError(f"shot kind {kind} ranks {t}, which is not under tools")
    return data


# ------------------------------------------------------------------ classification
_HANDS = re.compile(r"\b(hands?|holding|holds|offer\w*|passes|passing|plate|coins?|box|sprinkler|letter|paper|fingers?)\b", re.I)
_WIDE = re.compile(r"\b(wide|establishing|aerial|landscape|skyline|street|courtyard|market|panorama)\b", re.I)
_MOTION = re.compile(r"\b(runs?|running|chase|chasing|flees?|fleeing|gallop\w*|fight\w*|dance|dancing|flock|crowd|pigeons?)\b", re.I)
_FACE = re.compile(r"\b(close[- ]?up|face|eyes?|brows?|expression|regret|pride|fear|smile|smiles|speaks?|speaking)\b", re.I)


def kind_of(shot: dict) -> str:
    """The shot kind: the shot's own `kind` if valid, else read from characters and its prompt."""
    text = " ".join(str(shot.get(k, "")) for k in ("prompt", "description", "framing"))
    chars = shot.get("characters") or []
    if shot.get("kind"):
        return str(shot["kind"])
    if len(chars) >= 2:
        return "two_character"
    if not chars and not _FACE.search(text):
        return "insert_object" if _HANDS.search(text) else "environment_wide"
    if _MOTION.search(text):
        return "action_motion"
    if _HANDS.search(text):
        return "hands_prop"
    if _WIDE.search(text) and not _FACE.search(text):
        return "environment_wide"
    return "acting_face"


def route(shot: dict, routing: dict, available=None, exclude=()) -> list:
    """Ranked tool names for this shot, best first, limited to `available` and without `exclude`."""
    kind = kind_of(shot)
    row = routing["shot_kinds"].get(kind)
    if row is None:
        raise OrchestraError(f"shot {shot.get('shot')}: unknown shot kind {kind!r} (known: {sorted(routing['shot_kinds'])})")
    ranked = [t for t in row["ranked"] if t not in exclude and (available is None or t in available)]
    if not ranked:
        raise OrchestraError(f"shot {shot.get('shot')}: no available tool for kind {kind}")
    return ranked


def sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# ------------------------------------------------------------------ plan
def plan(shots: list, routing: dict, available=None, caps=None, exclude_by_shot=None) -> dict:
    """The orchestra plan: one tool per shot, each from a repaired still, priced per currency.

    shots: [{shot, still (path), characters, prompt, seconds?, kind?}]; caps: {currency: ceiling}.
    Refuses a shot without a still on disk (the identity anchor) and a plan that passes a cap."""
    exclude_by_shot = exclude_by_shot or {}
    rows, totals = [], {}
    for s in shots:
        sid = s.get("shot")
        still = s.get("still")
        if not sid or not still or not Path(still).is_file():
            raise OrchestraError(f"shot {sid}: no repaired start still on disk ({still!r}); every shot is animated from "
                                 "a picked, repaired still (the identity anchor)")
        ranked = route(s, routing, available, exclude_by_shot.get(sid, ()))
        tool = ranked[0]
        t = routing["tools"][tool]
        cost = t.get("credits_per_clip", 0)
        cur = t.get("currency", "")
        totals[cur] = totals.get(cur, 0) + cost
        rows.append({"shot": sid, "kind": kind_of(s), "tool": tool, "fallbacks": ranked[1:], "route": t["route"],
                     "model_id": t["model_id"], "still": str(still), "still_sha256": sha256_file(still),
                     "needs_public_image_url": bool(t.get("needs_public_image_url")),
                     "needs_canva_asset": bool(t.get("needs_canva_asset")), "credits": cost, "currency": cur,
                     "characters": list(s.get("characters") or []), "prompt": s.get("prompt", "")})
    for cur, ceiling in (caps or {}).items():
        if totals.get(cur, 0) > ceiling:
            raise OrchestraError(f"plan costs {totals[cur]:g} {cur}, over the cap {ceiling:g}; drop or cheapen a shot")
    return {"schema": PLAN_SCHEMA, "shots": rows, "totals": totals}


def provenance(plan_row: dict, file, job_id: str, credits=None, verdict: str = "pending", notes: str = "") -> dict:
    """One clip's record: which tool made it, from which still, what it cost, how it was judged."""
    return {"shot": plan_row["shot"], "tool": plan_row["tool"], "model_id": plan_row["model_id"],
            "start_still_sha256": plan_row["still_sha256"], "job_id": job_id, "file": str(file),
            "file_sha256": sha256_file(file), "credits": plan_row["credits"] if credits is None else credits,
            "currency": plan_row["currency"], "verdict": verdict, "notes": notes}


# ------------------------------------------------------------------ look and stitch
def look_stats(clip, ffmpeg="ffmpeg") -> dict:
    """Mean Y, U, V (0..1) over a sample of the clip's frames."""
    out = subprocess.run([ffmpeg, "-v", "error", "-i", str(clip), "-vf", "fps=2,signalstats,metadata=print:file=-",
                          "-an", "-f", "null", "-"], capture_output=True, text=True, check=True).stdout
    vals = {"YAVG": [], "UAVG": [], "VAVG": []}
    for line in out.splitlines():
        m = re.search(r"lavfi\.signalstats\.(YAVG|UAVG|VAVG)=([0-9.]+)", line)
        if m:
            vals[m.group(1)].append(float(m.group(2)) / 255.0)
    if not vals["YAVG"]:
        raise OrchestraError(f"no frames read from {clip}")
    return {k.lower(): sum(v) / len(v) for k, v in vals.items()}


def grade_filter(stats: dict, ref: dict, strength: float = GRADE_STRENGTH) -> str:
    """ffmpeg filter that moves a clip's mean luma and chroma toward the reference look.

    Refuses a clip too far from the reference: it should be retaken, not graded harder."""
    dy = ref["yavg"] - stats["yavg"]
    du = ref["uavg"] - stats["uavg"]
    dv = ref["vavg"] - stats["vavg"]
    for name, d in (("luma", dy), ("blue-yellow chroma", du), ("red-cyan chroma", dv)):
        if abs(d) > GRADE_MAX_SHIFT:
            raise OrchestraError(f"clip look is too far from the film reference in {name} ({d:+.3f}); retake it")
    # eq brightness is additive in 0..1; chroma is shifted through colorbalance-like lutyuv offsets
    b = round(dy * strength, 4)
    cu = int(round(du * strength * 255))
    cv = int(round(dv * strength * 255))
    return f"eq=brightness={b},lutyuv=u='clip(val+({cu}),16,240)':v='clip(val+({cv}),16,240)'"


def conform_cmd(src, dst, seconds=None, vf_extra="", ffmpeg="ffmpeg") -> list:
    """Re-encode one clip to the film's geometry and rate, silent, optionally trimmed or held to `seconds`."""
    vf = f"scale={FILM_W}:{FILM_H}:force_original_aspect_ratio=increase,crop={FILM_W}:{FILM_H},fps={FILM_FPS},setsar=1"
    if vf_extra:
        vf += "," + vf_extra
    if seconds:
        vf += f",tpad=stop_mode=clone:stop_duration={seconds},trim=duration={seconds},setpts=PTS-STARTPTS"
    return [ffmpeg, "-v", "error", "-y", "-i", str(src), "-vf", vf, "-an", "-c:v", "libx264", "-preset", "medium",
            "-crf", "17", "-pix_fmt", "yuv420p", str(dst)]


def stitch_cmd(list_file, audio, dst, ffmpeg="ffmpeg") -> list:
    """Concatenate conformed clips (a concat list) and lay the narration/score mix under them."""
    cmd = [ffmpeg, "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(list_file)]
    if audio:
        cmd += ["-i", str(audio), "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "192k", "-shortest"]
    return cmd + ["-c:v", "copy", str(dst)]


def concat_list(files, out) -> Path:
    out = Path(out)
    out.write_text("".join(f"file '{Path(f).resolve()}'\n" for f in files), encoding="utf-8")
    return out
