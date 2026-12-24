"""Paper edit: the shot plan and its two-column AV script, checked before any GPU job is built (R11).

A scene is planned shot by shot by Claude and an independent reviewer. They write the planner input
(`film/film-NN/shots/<scene>.input.json`, see `eav plan-shots --help`); this module only lays it out
on the measured narration timing and checks it. It never invents a subject, framing, camera, sound
or reference.

Input (`scene` dict, merged with the plan.json scene fields `scene_id` and `text`):
  spine    one sentence: what the scene is about
  fidelity the reviewer's one-line R7 note (no frame contradicts this or the neighbouring scenes' text)
  motifs   motifs reused from earlier scenes, changed (R8)
  shots    [{beats: [first, last] (or "tail": the last shot only, the R4 tail after the words; the shot before it then
             ends TAIL_CUT_S after the last word, and its vo is empty), subject, framing, motion: wan|glide|static|hosted|sketch,
             layer, transition_in, bible_refs, camera: {move, zoom, pan_x, ease} (required for glide), wan_res (required for
             wan), hosted_res (required for hosted: 1344x768, 1280x720 or 1920x1080), sketch: {person, label} (required for sketch: a
             pencil portrait drawn on screen from a rights-clear photograph, label "NAME|pencil illustration"; no picked
             still, camera, wan_res or hosted_res), sound: {sfx, music}, plants: [earlier shot numbers] (the peak shot)}]
  peak     {shot, at}: the shot that carries the peak and the second it lands on
  length_s optional: the scene's length when it runs past its last word (the R4 tail that `scene-timing` measures);
           the last shot ends there, captions still end with the words
  shots[].caption  optional: "top" or "bottom" (the default), where the burned-in captions sit while the shot is on
           screen; "top" for a shot whose action fills the bottom of the frame (a falling object), so no caption
           crosses it. Only the position changes: the caption text is the narration's, word for word.
  shots[].transition_in  cut | dissolve | match | slide. "slide" (C5) is opt-in: an ffmpeg xfade slideleft of
           film.SLIDE_S (0.6 s, a hard vertical edge, the overlap laid out exactly as a dissolve's); never used unless asked.
  shots[].callouts  optional (C4, opt-in): [{text, at, dur, pos}], a rounded keyword label (eav/callouts.py): text one line
           of at most 24 characters, at/dur seconds from the shot's start inside the shot (dur at least 1 s), pos upper-left |
           upper-right | lower-left | lower-right; kept inside the title-safe area and clear of the caption bands (R14).
  shots[].actions  optional, wan shots only: one performed action text per clip of the shot's chain (the take and
           each continuation). R1 holds a wan shot to one action per 6 s, as qc's new_info measures it.
`timing` is the measured narration, one entry per clause: [{start, end, text}] in seconds of the
re-timed narration. `beats` are the 0-based indexes into the beats derived from it (`beats()`: a boundary after
punctuation is a cut point; an unpunctuated one only when its pause is at least 0.15 s, else the entries merge). Approval records the sha256 of the input file and `require_approved` refuses when the input or the stored plan changed.
Shots tile the beats in order; a cut
falls in the middle of the pause between two beats, the first shot starts at 0 and the last ends
where the narration ends.

Rule codes returned by `validate`: R1, R2, R3 (hard), R14 (hard, only for a shot that carries opt-in `callouts`), R13 (hard, only when `check` is given `shared`, the source
language's picked media: a derived language's plan-shots proves the media cover its own timing),  R12 (hard, only when `check`/`validate` is given a wan_limit:
the cheap-film limit on `motion: "wan"` shots per scene; plan-shots always passes it, `require_approved` never does, so
an approved plan is not re-judged) and R11 (only with for_job=True). R7 and R8 are
soft: they are returned as "R7?" / "R8?" (a trailing question mark means "the reviewer must look at
this", never a refusal): R7? when the scene input has no `fidelity` note (the reviewer's statement that
no frame contradicts this or the neighbouring scenes' text), R8? when it declares no `motifs`.
"""
import hashlib
import json
import math
import re
from datetime import datetime, timezone
from pathlib import Path

from . import callouts as _callouts

MOTIONS = ("wan", "glide", "static", "hosted", "sketch")
WAN_RES = ("1280x704", "896x512")
# `hosted` (owner, 7 Dec 2026, references/hosted-clips.md): a clip made on the vidIQ hosted route and imported by
# `import-hosted`, from a picked still. It is NOT a Wan shot: never a Colab/Modal job item, never counted by R12 or priced
# in CU. HOSTED_RES are the source sizes of the accepted hosted models (hosted.MODELS: MiniMax H3 768p 1344x768; Veo 3.1,
# Veo 3.1 Lite/Fast, Seedance 2.5, Runway Gen-4.5, Canva and the local Blender render 720p 1280x720; Kling 4 1080p 1920x1080),
# kept apart from WAN_RES; a hosted shot names its own in `hosted_res`, and hosted.vet_entry checks it against the model's.
HOSTED_RES = ("1344x768", "1280x720", "1920x1080")
# `sketch` (owner decision 7 Dec 2026, "3D real face sketch", references/film-recipe.md "Sketch shots"): a pencil portrait
# drawn on screen, made LOCALLY by scripts/sketch_reveal.py --photo from a CC0/public-domain photograph and imported by
# `import-sketch`. No picked still, no camera, never a Wan/Colab/Modal job item, never counted by R12, 0 CU, 0 credits,
# 0 US$; approved only by plan-shots --approve (approved.sketch_shots). No motion gate, face gate or identity gate: an
# illustration is not a photographic face.
SKETCH_LABEL_LINE = "pencil illustration"   # the second line of every sketch's on-screen label
CLIP_MOTIONS = ("wan", "hosted", "sketch")   # shots whose picture is an imported clip (film, qc and the review read their clips)
GATED_CLIP_MOTIONS = ("wan", "hosted")   # clip shots the motion, face and identity gates judge (never a sketch)
LAYERS = ("present", "memory", "imagined")
TRANSITIONS = ("cut", "dissolve", "match", "slide")   # "slide" (C5): an opt-in hard-edged xfade slideleft, film.SLIDE_S
CAPTION_POSITIONS = ("bottom", "top")   # film.CAP_POSITIONS: where a shot's burned-in captions sit
GAP_S = 6.0          # R1/R2: never more than 6 s of narration per shot-or-beat
SHOT_MAX_S = 8.0     # R2: longest shot without a Wan beat
SHOT_HARD_S = 12.0   # R2: longest shot at all
WAN_LIMIT_DEFAULT = 1   # R12 (owner, 29 Nov 2026, "C plus B"): Wan clips for key beats only; the rest glides over stills
WAN_LIMIT_KEY, WAN_LIMIT_RATES_KEY = "max_wan_shots_per_scene", "film_max_wan_shots_per_scene"
PEAK_LO, PEAK_HI, PEAK_MIN_S = 0.70, 0.85, 4.0
TAIL_CUT_S = 0.3     # a "tail" shot cuts in this long after the last word, inside the R4 tail (no words are cut)
# Planning estimate only (spec 2026-11-27 compute: about 0.6 CU per 1280x704 Wan clip on an L4, scaled by
# pixel count for 896x512). The job's own forecast is still derived from the measured rates.json at build.
WAN_CU_1280 = 0.6
_PIXELS = {"1280x704": 1280 * 704, "896x512": 896 * 512}
# A Wan clip is 121 frames at 24 fps (colab_jobs.FILM_FRAMES / FILM_FPS); a continuation starts on the previous
# clip's last frame, which assembly drops, so a chain of k clips plays 120 k + 1 frames. A shot's render length is
# its span plus the halves of its transitions (film.edit_lengths; a dissolve is film.DISSOLVE_S, a cut one frame).
CLIP_FRAMES, FPS, DISSOLVE_S = 121, 24, 0.8
SLIDE_S = 0.6        # a "slide" transition_in (film.SLIDE_S): the same overlap logic as a dissolve, a shorter one
# N1: a planned chain covers its shot's render length plus this many frames, so frame rounding between the plan
# (render_frames) and assembly (film.edit_lengths) can never leave a chain one frame short.
CHAIN_MARGIN = 1
_WORDS = re.compile(r"\s+")
_MARKS = (",", ".", ";", ":", "!", "?", "\u0964", "\u0965", "\u2014", "\u2013", "\u2026")  # , . ; : ! ? । ॥ — – …
_CLOSERS = " \"'\u201c\u201d\u2018\u2019)]"
BREATH_MIN_S = 0.15  # an unpunctuated pause shorter than this is not a legal cut
BREATH_FLOOR_S = 0.05   # the lowest a scene's recorded `breath_min` override may go (owner, 5 Dec 2026)


class NotApproved(ValueError):
    """A scene's shot plan has no approval; no GPU job may be built from it (R11)."""


def _words(text: str) -> str:
    return _WORDS.sub("", text)


def _ends_punct(text: str) -> bool:
    return text.rstrip().rstrip(_CLOSERS).endswith(_MARKS)


def beats(scene_text: str, timing: list, breath_min: float = BREATH_MIN_S) -> list:
    """The narration beats with their measured times: [{n, start, end, text, pause_after, kind}].
    `timing` must spell exactly the scene text (spacing aside). Each boundary between two timing entries is
    "punct" when the text before it ends with sentence or clause punctuation, otherwise "breath". A "punct"
    boundary is always a legal cut point; a "breath" boundary only when its measured pause is at least
    `breath_min` (BREATH_MIN_S unless the scene records its own), otherwise the two entries are merged into one beat. `kind` is the kind of the boundary that
    ends the beat ("end" for the last beat); `pause_after` is the measured pause that follows it."""
    if not timing:
        raise ValueError("timing is empty: import the narration first")
    out, prev_end = [], None
    for i, t in enumerate(timing):
        s, e, txt = t.get("start"), t.get("end"), t.get("text")
        if not isinstance(txt, str) or not txt.strip() or not all(isinstance(v, (int, float)) for v in (s, e)):
            raise ValueError(f"timing entry {i} needs start, end and text")
        if e <= s or (prev_end is not None and s < prev_end):
            raise ValueError(f"timing entry {i} is not in order ({s}-{e})")
        if out:
            gap = round(s - prev_end, 3)
            if _ends_punct(out[-1]["text"]):
                out[-1].update(kind="punct", pause_after=gap)
            elif gap >= breath_min - 1e-9:
                out[-1].update(kind="breath", pause_after=gap)
            else:  # an unpunctuated gap too short to cut on: one beat
                out[-1].update(end=float(e), text=out[-1]["text"] + " " + txt.strip())
                prev_end = e
                continue
            out.append({"n": len(out), "start": float(s), "end": float(e), "text": txt.strip(), "pause_after": 0.0, "kind": "end"})
        else:
            out.append({"n": 0, "start": float(s), "end": float(e), "text": txt.strip(), "pause_after": 0.0, "kind": "end"})
        prev_end = e
    if _words("".join(b["text"] for b in out)) != _words(scene_text):
        raise ValueError("timing words do not match the scene text: the shot plan never changes the book's words")
    return out


def unheard_splits(scene: dict, timing: list) -> list:
    """The cuts of a planner input that fall between two words with less than BREATH_MIN_S of measured silence (a
    "breath" boundary allowed only by the scene's lowered breath_min): [{shot, at_s, pause_s, before, after}]. The
    14 Dec 2026 re-map split word pairs this way (সকলেরই|কুশলসংবাদ, এতক্ষণ|তাহা) and they were approved unheard
    (lesson 10): an approval lists them, and qc refuses the film until each is heard (`heard`) or moved."""
    bm = scene.get("breath_min")
    floor = BREATH_MIN_S if not isinstance(bm, dict) or not _num(bm.get("seconds")) else float(bm["seconds"])
    bt = beats(scene["text"], timing, floor)
    out = []
    for i, si in enumerate(scene.get("shots") or [], 1):
        b = si.get("beats") if isinstance(si, dict) else None
        if i == 1 or not isinstance(b, list) or not b or not isinstance(b[0], int) or not 0 < b[0] < len(bt):
            continue
        prev = bt[b[0] - 1]
        if prev["kind"] == "breath" and prev["pause_after"] < BREATH_MIN_S - 1e-9:
            out.append({"shot": i, "at_s": round(bt[b[0]]["start"], 3), "pause_s": prev["pause_after"],
                        "before": " ".join(prev["text"].split()[-2:]), "after": " ".join(bt[b[0]]["text"].split()[:2])})
    return out


HEARD_SCHEMA = "eav.heard-splits/1"


def heard_path(film_dir, scene_id) -> Path:
    return Path(film_dir) / "shots" / f"{scene_id}.heard.json"


def unheard(film_dir, scene_id, sp=None) -> list:
    """The approved plan's unheard_splits that no heard record of this plan (same plan_sha256 and at_s) covers."""
    if sp is None:
        p = paths(film_dir, scene_id)["plan"]
        if not p.is_file():
            return []
        sp = json.loads(p.read_text(encoding="utf-8"))
    splits = (sp.get("approved") or {}).get("unheard_splits") or []
    if not splits:
        return []
    try:
        doc = json.loads(heard_path(film_dir, scene_id).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        doc = {}
    done = {(h.get("plan_sha256"), h.get("at_s")) for h in (doc.get("heard") or []) if isinstance(h, dict)
            and h.get("by") and h.get("at")} if doc.get("schema") == HEARD_SCHEMA else set()
    psha = sp["approved"].get("plan_sha256")
    return [x for x in splits if (psha, x["at_s"]) not in done]


def mark_heard(film_dir, scene_id, shot: int, by: str, at: str = None, review=None) -> dict:
    """Record that `by` checked the cut before `shot` of the approved plan and it holds (eav.heard-splits/1); with
    `review` (eav.indreview) the row says who listened, which may be "nobody"."""
    if not str(by or "").strip():
        raise ValueError("a heard split names who listened (--by)")
    p = paths(film_dir, scene_id)["plan"]
    if not p.is_file():
        raise ValueError(f"scene {scene_id} has no shot plan")
    sp = json.loads(p.read_text(encoding="utf-8"))
    split = next((x for x in (sp.get("approved") or {}).get("unheard_splits") or [] if x["shot"] == shot), None)
    if split is None:
        raise ValueError(f"shot {shot} of scene {scene_id} starts at no unheard split of the approved plan")
    hp = heard_path(film_dir, scene_id)
    try:
        doc = json.loads(hp.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        doc = {"schema": HEARD_SCHEMA, "scene_id": scene_id, "heard": []}
    row = {"plan_sha256": sp["approved"].get("plan_sha256"), "shot": shot, "at_s": split["at_s"],
           "words": f"{split['before']} | {split['after']}", "by": by.strip(),
           "at": at or datetime.now(timezone.utc).isoformat(timespec="seconds"),
           **({"independent_review": review, "listening": review["listening"]} if review else {})}
    doc.setdefault("heard", []).append(row)
    hp.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return row


def _need(shot: dict, n: int, key: str, kind=str):
    v = shot.get(key)
    if not isinstance(v, kind) or (kind is str and not v.strip()):
        raise ValueError(f"shot {n} needs {key}")
    return v


GLIDE_EXTRAS = {"zoom0": "positive number", "pan_y": "number", "near_gain": "positive number",
                "flat": "true or false", "sweep": "down-left, down-right or null", "drain": "true or false"}
SWEEPS = ("down-left", "down-right")   # glide.SWEEPS


def _num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _glide_extras(cam: dict, n: int) -> dict:
    """The optional glide.render fields a shot may carry (type-checked; absent means glide.render's default)."""
    out = {}
    for k, v in cam.items():
        if k not in GLIDE_EXTRAS:
            continue
        ok = ((_num(v) and v > 0) if k in ("zoom0", "near_gain") else _num(v) if k == "pan_y"
              else isinstance(v, bool) if k in ("flat", "drain") else v is None or v in SWEEPS)
        if not ok:
            raise ValueError(f"shot {n} camera {k} must be {GLIDE_EXTRAS[k]}, not {v!r}")
        out[k] = v
    return out


def _camera(shot: dict, n: int) -> dict:
    cam = shot.get("camera")
    if shot["motion"] == "glide":
        if not isinstance(cam, dict) or not all(k in cam for k in ("move", "zoom", "pan_x", "ease")):
            raise ValueError(f"shot {n} is a glide and needs camera {{move, zoom, pan_x, ease}}")
        return {**{k: cam[k] for k in ("move", "zoom", "pan_x", "ease")}, **_glide_extras(cam, n)}
    base = {"move": "none", "zoom": 0.0, "pan_x": 0.0, "ease": "none"}
    return {**base, **{k: cam[k] for k in base if k in cam}} if isinstance(cam, dict) else base


def chain_frames(clips: int) -> int:
    """Frames a chain of `clips` Wan clips plays (each continuation drops its first frame)."""
    return CLIP_FRAMES * clips - max(0, clips - 1)


def chain_covers(clips: int, frames: int) -> bool:
    """A chain of `clips` covers a shot that renders `frames`, with the CHAIN_MARGIN frame(s) to spare (N1)."""
    return chain_frames(clips) >= frames + CHAIN_MARGIN


def clips_for(frames: int) -> int:
    """The fewest chained clips that cover `frames` with the CHAIN_MARGIN to spare."""
    k = 1
    while not chain_covers(k, frames):
        k += 1
    return k


def _f(seconds: float) -> int:
    return int(round(seconds * FPS))


def render_frames(shots: list) -> dict:
    """{shot n: frames it renders}: its span plus half of each neighbouring transition, as film.edit_lengths lays
    them out (a dissolve DISSOLVE_S, a cut a 1-frame xfade). The scene's own edges count its first shot's
    transition_in and, for the last shot, a dissolve into the next scene (the worst case; that is unknown here)."""
    shots = sorted(shots, key=lambda s: s["start"])
    over = [(_f(DISSOLVE_S) if s.get("transition_in") == "dissolve" else _f(SLIDE_S) if s.get("transition_in") == "slide"
             else 1) for s in shots] + [_f(DISSOLVE_S)]
    out = {}
    for i, s in enumerate(shots):
        span = _f(s["end"]) - _f(s["start"])
        out[s["n"]] = span + (over[i] - over[i] // 2) + over[i + 1] // 2
    return out


def wan_clips_needed(sp: dict) -> dict:
    """{wan shot n: chained clips its render length needs}."""
    need = render_frames(sp.get("shots") or [])
    return {s["n"]: clips_for(need[s["n"]]) for s in sp.get("shots") or [] if s["motion"] == "wan"}


def _cut(next_shot: dict, n: int, before: dict, after: dict) -> float:
    """The cut time between two beats: the middle of the measured pause between them, unless the shot that starts
    there records `cut_at` (a time inside that same pause, so no word is cut; used where the middle would leave
    the shot before it a few milliseconds over R1)."""
    mid = round((before["end"] + after["start"]) / 2, 3)
    at = next_shot.get("cut_at")
    if at is None:
        return mid
    if not _num(at) or not before["end"] - 1e-9 <= at <= after["start"] + 1e-9:
        raise ValueError(f"shot {n} cut_at {at!r} must be a time inside the measured pause "
                         f"{before['end']:g}-{after['start']:g} s that precedes it (no word is ever cut)")
    return round(float(at), 3)



def plan(scene: dict, timing: list, bible: dict) -> dict:
    """Lay the planner input out on the measured timing. Raises ValueError for input the layout cannot honour."""
    bm = scene.get("breath_min")
    if bm is not None:   # a scene's own recorded floor for cutting on a short measured pause (owner, 5 Dec 2026)
        if (not isinstance(bm, dict) or not isinstance(bm.get("seconds"), (int, float)) or isinstance(bm.get("seconds"), bool)
                or not BREATH_FLOOR_S - 1e-9 <= bm["seconds"] <= BREATH_MIN_S + 1e-9
                or not isinstance(bm.get("reason"), str) or not bm["reason"].strip()):
            raise ValueError(f"breath_min needs seconds between {BREATH_FLOOR_S:g} and {BREATH_MIN_S:g} and a reason "
                             "(who allowed cutting on a shorter measured pause, and how the pauses were measured)")
    bt = beats(scene["text"], timing, BREATH_MIN_S if bm is None else float(bm["seconds"]))
    chars = set((bible or {}).get("characters") or {})
    shots_in = scene.get("shots")
    if not isinstance(shots_in, list) or not shots_in:
        raise ValueError("the planner input has no shots")
    tails = [i for i, si in enumerate(shots_in, 1) if si.get("beats") == "tail"]
    if tails and (tails != [len(shots_in)] or len(shots_in) < 2):
        raise ValueError(f"shot {tails[0]} has beats \"tail\": only the last shot, after at least one shot with words, "
                         "may be the scene's tail")
    total = scene.get("length_s")
    if tails and (not _num(total) or total < bt[-1]["end"] + TAIL_CUT_S + 1e-9):
        raise ValueError(f"a \"tail\" shot needs the scene's length_s past its last word plus {TAIL_CUT_S:g} s "
                         f"(the R4 tail; last word ends {bt[-1]['end']:g} s, length_s {total!r})")
    shots, nxt, depicts_in = [], 0, {}
    for i, si in enumerate(shots_in, 1):
        b = si.get("beats")
        if b == "tail":
            b = None
            nxt_tail = True
        else:
            nxt_tail = False
        if not nxt_tail and (not isinstance(b, list) or len(b) != 2 or not all(isinstance(x, int) for x in b)
                or b[0] != nxt or b[1] < b[0] or b[1] >= len(bt)):
            raise ValueError(f"shot {i} beats {b!r} must continue from beat {nxt} (shots tile 0..{len(bt) - 1} in order)")
        if not nxt_tail:
            nxt = b[1] + 1
        motion = si.get("motion")
        if motion not in MOTIONS:
            raise ValueError(f"shot {i} motion must be one of {', '.join(MOTIONS)}")
        res = si.get("wan_res")
        if motion == "wan" and res not in WAN_RES:
            raise ValueError(f"shot {i} is a wan shot and needs wan_res {' or '.join(WAN_RES)}")
        if motion != "wan" and res is not None:
            raise ValueError(f"shot {i} is not a wan shot: wan_res must be absent")
        hres = si.get("hosted_res")
        if motion == "hosted" and hres not in HOSTED_RES:
            raise ValueError(f"shot {i} is a hosted shot and needs hosted_res {' or '.join(HOSTED_RES)} (any other size "
                             "or aspect ratio is refused)")
        if motion != "hosted" and hres is not None:
            raise ValueError(f"shot {i} is not a hosted shot: hosted_res must be absent")
        mtool, mrole = si.get("motion_tool"), si.get("motion_role")   # reference-v1: motionplan.check judges them
        for key, val in (("motion_tool", mtool), ("motion_role", mrole)):
            if val is not None and (motion != "hosted" or not isinstance(val, str) or not val.strip()):
                raise ValueError(f"shot {i}: {key} belongs to a hosted shot only and must be a non-empty string")
        sk = si.get("sketch")
        if motion == "sketch":
            sk = sketch_spec(sk, i)
            if si.get("camera") is not None:
                raise ValueError(f"shot {i} is a sketch shot: camera must be absent (the drawing is the motion)")
        elif sk is not None:
            raise ValueError(f"shot {i} is not a sketch shot: sketch must be absent")
        if si.get("layer") not in LAYERS or si.get("transition_in") not in TRANSITIONS:
            raise ValueError(f"shot {i} needs layer ({'|'.join(LAYERS)}) and transition_in ({'|'.join(TRANSITIONS)})")
        refs = si.get("bible_refs")
        if not isinstance(refs, list):
            raise ValueError(f"shot {i} needs bible_refs (a list, empty when no bible character is on screen)")
        unknown = [r for r in refs if r not in chars]
        if unknown:
            raise ValueError(f"shot {i} bible_refs {unknown} are not in the world bible characters")
        sound = si.get("sound") or {}
        if nxt_tail:   # the R4 tail: no words; the shot before it ends TAIL_CUT_S after the last word
            if nxt != len(bt):
                raise ValueError(f"shot {i} is the tail, but the shots before it end at beat {nxt - 1} of "
                                 f"{len(bt) - 1}: the tail follows the last word")
            start = round(bt[-1]["end"] + TAIL_CUT_S, 3)
            shots[-1]["end"] = start
            end, vo = float(total), ""
        else:
            start = 0.0 if i == 1 else _cut(shots_in[i - 1], i, bt[b[0] - 1], bt[b[0]])
            last = b[1] == len(bt) - 1
            if last:
                end = bt[-1]["end"]
            else:   # the next shot's own `cut_at` moves this boundary too: both sides of a cut agree
                end = _cut(shots_in[i] if i < len(shots_in) else {}, i + 1, bt[b[1]], bt[b[1] + 1])
            vo = " ".join(x["text"] for x in bt[b[0]:b[1] + 1])
        shot = {"n": i, "start": start, "end": end, "framing": _need(si, i, "framing"), "camera": _camera(si, i),
                "motion": motion, "wan_res": res, "subject": _need(si, i, "subject"), "bible_refs": list(refs),
                "sound": {"vo": vo, "sfx": list(sound.get("sfx") or []), "music": sound.get("music")},
                "layer": si["layer"], "transition_in": si["transition_in"]}
        if motion == "hosted":   # only a hosted shot carries the key: every other plan keeps its exact shape
            shot["hosted_res"] = hres
            if mtool is not None:
                shot["motion_tool"] = mtool.strip()
            if mrole is not None:
                shot["motion_role"] = mrole.strip()
        if motion == "sketch":   # likewise only a sketch shot carries its person and label
            shot["sketch"] = sk
        if si.get("plants"):
            shot["plants"] = list(si["plants"])
        cap = si.get("caption")
        if cap is not None:
            if cap not in CAPTION_POSITIONS:
                raise ValueError(f"shot {i} caption must be {' or '.join(CAPTION_POSITIONS)}")
            if cap != "bottom":
                shot["caption"] = cap
        acts = si.get("actions")
        if acts is not None:
            if motion != "wan" or not isinstance(acts, list) or not all(isinstance(a, str) and a.strip() for a in acts):
                raise ValueError(f"shot {i} actions must be a list of action texts, and only on a wan shot (one "
                                 "performed action per clip of its chain: the take and each continuation)")
            shot["actions"] = [a.strip() for a in acts]
        if si.get("callouts") is not None:   # C4, opt-in: only a shot that asks carries the key
            shot["callouts"] = _callouts.clean(si["callouts"], i)
        if isinstance(si.get("depicts"), list):   # advice data only (L13?): kept beside the shots, outside the plan hash and shot keys
            depicts_in[str(i)] = list(si["depicts"])
        shots.append(shot)
    if nxt != len(bt):
        raise ValueError(f"shots end at beat {nxt - 1} but the narration has beats up to {len(bt) - 1}: beats must be covered")
    seconds = bt[-1]["end"]
    if total is not None:   # the scene runs past its last word: the R4 tail of room tone (scene-timing)
        if not _num(total) or total < seconds - 1e-9:
            raise ValueError(f"scene length_s {total!r} must be a number at least the last clause's end {seconds:g}")
        seconds = float(total)
        shots[-1]["end"] = seconds
    for s in shots:   # the callouts' time and safe-area checks need each shot's final span
        bad = _callouts.problems(s)
        if bad:
            raise ValueError(bad[0])
    wan = [s for s in shots if s["motion"] == "wan"]
    sp = {"scene_id": scene["scene_id"], "spine": scene.get("spine") or "",
          "seconds": seconds, "shots": shots, "peak": scene.get("peak"),
          "motifs": list(scene.get("motifs") or []), "fidelity": scene.get("fidelity") or ""}
    if bm is not None:
        sp["breath_min"] = {"seconds": float(bm["seconds"]), "reason": bm["reason"].strip()}
    if depicts_in:   # only a plan whose input has `depicts` carries the key: every other plan keeps its exact shape
        sp["depicts"] = depicts_in
    if total is not None:
        sp["speech_end"] = bt[-1]["end"]
    clips = wan_clips_needed(sp)   # continuations count (F15): each clip of a chain is generated
    sp["compute"] = {"stills": sum(1 for s in shots if s["motion"] != "sketch"), "wan_shots": len(wan),
                     "wan_clips": sum(clips.values()),
                     "cu": round(sum(clips[s["n"]] * WAN_CU_1280 * _PIXELS[s["wan_res"]] / _PIXELS["1280x704"]
                                     for s in wan), 3)}
    if any(s["motion"] == "hosted" for s in shots):   # credits, not CU: counted apart, never priced here
        sp["compute"]["hosted_shots"] = sum(1 for s in shots if s["motion"] == "hosted")
    if any(s["motion"] == "sketch" for s in shots):   # made locally: 0 CU, 0 credits, 0 US$
        sp["compute"]["sketch_shots"] = sum(1 for s in shots if s["motion"] == "sketch")
    return sp


def sketch_spec(sk, n) -> dict:
    """A sketch shot's {"person", "label"}: person a bible id or a plain name, label "NAME|pencil illustration" (the
    on-screen label drawn into the clip; an illustration is always labelled as one)."""
    if not isinstance(sk, dict):
        raise ValueError(f"shot {n} is a sketch shot and needs sketch {{\"person\", \"label\"}}")
    person, label = sk.get("person"), sk.get("label")
    if not isinstance(person, str) or not person.strip():
        raise ValueError(f"shot {n} sketch needs \"person\" (a bible id or a plain name)")
    if not sketch_label_ok(label):
        raise ValueError(f"shot {n} sketch label {label!r} must be \"NAME|{SKETCH_LABEL_LINE}\" (the on-screen label "
                         "names the person and says it is a pencil illustration)")
    extra = sorted(set(sk) - {"person", "label"})
    if extra:
        raise ValueError(f"shot {n} sketch has unknown keys {extra} (only person and label)")
    return {"person": person.strip(), "label": label.strip()}


def sketch_label_ok(label) -> bool:
    """`label` is "NAME|pencil illustration": a non-empty name line and the illustration line."""
    if not isinstance(label, str):
        return False
    parts = [x.strip() for x in label.split("|")]
    return len(parts) == 2 and bool(parts[0]) and parts[1].lower() == SKETCH_LABEL_LINE


def long_stretches(sp: dict) -> list:
    """[(start, end)] of every shot that holds more than GAP_S seconds without a Wan beat (R1's stretches)."""
    return [(s["start"], s["end"]) for s in sorted(sp.get("shots") or [], key=lambda s: s["start"])
            if s["motion"] != "wan" and s["end"] - s["start"] > GAP_S + 1e-9]


def wan_shots(sp: dict) -> list:
    """The shot numbers whose motion is wan, in order."""
    return [s["n"] for s in sorted(sp.get("shots") or [], key=lambda s: s["n"]) if s.get("motion") == "wan"]


def hosted_shots(sp: dict) -> list:
    """The shot numbers whose motion is hosted, in order."""
    return [s["n"] for s in sorted(sp.get("shots") or [], key=lambda s: s["n"]) if s.get("motion") == "hosted"]


def sketch_shots(sp: dict) -> list:
    """The shot numbers whose motion is sketch, in order."""
    return [s["n"] for s in sorted(sp.get("shots") or [], key=lambda s: s["n"]) if s.get("motion") == "sketch"]


def _int_setting(value, name: str, where: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{where} {name} must be a whole number of Wan shots, 0 or more, not {value!r}")
    return value


def wan_limit(title_config: dict, rates: dict) -> tuple:
    """(limit, where it came from): min(the title's own orchestrate.json max_wan_shots_per_scene, rates.json
    film_max_wan_shots_per_scene or WAN_LIMIT_DEFAULT when rates.json lacks it). rates.json is the owner-set value; the
    title's file (the operator's) may only lower it (I-C ruling, 29 Nov 2026): a higher title value is a ValueError
    that points at the owner's override. A value that is not a whole number >= 0 is a ValueError."""
    if WAN_LIMIT_RATES_KEY in (rates or {}):
        base = (_int_setting(rates[WAN_LIMIT_RATES_KEY], WAN_LIMIT_RATES_KEY, "rates.json"),
                f"rates.json {WAN_LIMIT_RATES_KEY}")
    else:
        base = WAN_LIMIT_DEFAULT, "the default"
    if WAN_LIMIT_KEY not in (title_config or {}):
        return base
    own = _int_setting(title_config[WAN_LIMIT_KEY], WAN_LIMIT_KEY, "orchestrate.json")
    if own > base[0]:
        raise ValueError(f"orchestrate.json {WAN_LIMIT_KEY} {own} may only lower the Wan limit of {base[0]} ({base[1]}), "
                         f"never raise it; only the owner allows more Wan shots, per scene at approval: plan-shots "
                         f"--approve --by <name> --reviewer <name> --allow-wan-over <N> --reason \"<owner's words>\"")
    return (own, f"orchestrate.json {WAN_LIMIT_KEY}") if own < base[0] else base


def _r13(shots: list, shared: dict) -> list:
    """R13, the media coverage check of a derived language: its shots must be covered by the media the source
    language picked (`shared` is langedit.parent_media: {shot n: {"motion", "still", "clip", "depth"}}). Every shot
    exists in the source with the same motion (no shot is added or removed); a Wan shot renders no more frames than
    its adopted chain plays, with the same CHAIN_MARGIN adoption demands; a glide or static shot has its picked still
    and a layered glide its depth map. A glide or static shot may lengthen: it is rendered locally."""
    out, need = [], render_frames(shots)
    for s in shots:
        n, m = s["n"], shared.get(s["n"])
        if m is None:
            out.append(("R13", f"shot {n} is not a shot of the source language: a derived language never adds a shot"))
        elif m.get("motion") != s["motion"]:
            out.append(("R13", f"shot {n} is {s['motion']} but the source language's shot {n} is {m.get('motion')}: the "
                               "motion of a shot is never changed in a derived language"))
        elif s["motion"] == "wan":
            clip = m.get("clip")
            if not clip:
                out.append(("R13", f"wan shot {n} has no adopted clip in the source language"))
            elif need[n] + CHAIN_MARGIN > clip["frames"]:
                out.append(("R13", f"wan shot {n} renders {need[n]} frames ({need[n] / FPS:.2f} s) plus a {CHAIN_MARGIN}-frame "
                                   f"margin but its source clip chain plays {clip['frames']} frames ({clip['frames'] / FPS:.2f} s): "
                                   "the source media do not cover this timing; a longer clip is made in the source language"))
        else:
            if not m.get("still"):
                out.append(("R13", f"shot {n} has no picked still in the source language"))
            if s["motion"] == "glide" and not (s.get("camera") or {}).get("flat") and not m.get("depth"):
                out.append(("R13", f"glide shot {n} has no depth map in the source language"))
    mine = {s["n"] for s in shots}
    out += [("R13", f"the source language's shot {n} is missing: a derived language never removes a shot")
            for n in sorted(set(shared) - mine)]
    return out


def check(sp: dict, for_job: bool = False, wan_limit: int = None, shared: dict = None) -> list:
    """[(code, message)] for every violated rule; codes ending in '?' are soft warnings. `wan_limit` (plan-shots passes
    it; a job never does, so an approved plan is not re-judged) adds R12: at most that many `motion: "wan"` shots.
    `shared` (a derived language's plan-shots passes langedit.parent_media of the source) adds R13; without it the
    result is exactly what it was."""
    out, shots = [], sorted(sp.get("shots") or [], key=lambda s: s["start"])
    secs = max([s["end"] for s in shots] + [sp.get("seconds") or 0.0])
    # R1: never more than 6 s with neither a new shot nor a Wan beat
    prev = 0.0
    for s in shots:
        if s["start"] - prev > GAP_S + 1e-9:
            out.append(("R1", f"{prev:.1f}-{s['start']:.1f} s has no shot"))
        d = s["end"] - s["start"]
        if s["motion"] != "wan" and d > GAP_S + 1e-9:
            out.append(("R1", f"shot {s['n']} holds {d:.1f} s without a new shot or a Wan beat"))
        elif s["motion"] == "wan" and d > GAP_S + 1e-9:   # one performed action per 6 s, as qc new_info measures it
            need = math.ceil(round(d, 6) / GAP_S)
            have = len(s.get("actions") or [])
            if have < need:
                out.append(("R1", f"wan shot {s['n']} runs {d:.1f} s with {have} declared action(s); over {GAP_S:g} s it "
                                  f"needs {need} (a continuation with its own action text in \"actions\"), else "
                                  "the frame stays the same picture and qc new_info fails it"))
        prev = s["end"]
    if secs - prev > GAP_S + 1e-9:
        out.append(("R1", f"{prev:.1f}-{secs:.1f} s has no shot"))
    # R2: shot count and length
    need = math.ceil(round(secs, 6) / GAP_S)
    if len(shots) < need:
        out.append(("R2", f"{len(shots)} shots for {secs:.1f} s; at least {need} (ceil(seconds / 6))"))
    for s in shots:
        d = s["end"] - s["start"]
        if d > SHOT_HARD_S + 1e-9:
            out.append(("R2", f"shot {s['n']} is {d:.1f} s (over {SHOT_HARD_S:g})"))
        elif d > SHOT_MAX_S + 1e-9 and s["motion"] != "wan":
            out.append(("R2", f"shot {s['n']} is {d:.1f} s without motion wan (over {SHOT_MAX_S:g})"))
    # R3: one peak at 70-85 %, at least 4 s, planted earlier
    pk = sp.get("peak")
    by_n = {s["n"]: s for s in shots}
    if not isinstance(pk, dict) or pk.get("shot") not in by_n or not isinstance(pk.get("at"), (int, float)):
        out.append(("R3", "no peak shot marked (peak: {shot, at})"))
    else:
        ps, at = by_n[pk["shot"]], pk["at"]
        if not PEAK_LO - 1e-9 <= at / secs <= PEAK_HI + 1e-9:
            out.append(("R3", f"peak at {at:g} s is {at / secs:.0%} of the scene, not 70-85 %"))
        if not ps["start"] - 1e-9 <= at <= ps["end"] + 1e-9:
            out.append(("R3", f"peak at {at:g} s is outside its shot {ps['n']} ({ps['start']:g}-{ps['end']:g})"))
        if ps["end"] - ps["start"] < PEAK_MIN_S - 1e-9:
            out.append(("R3", f"peak shot {ps['n']} is {ps['end'] - ps['start']:.1f} s, under {PEAK_MIN_S:g}"))
        if not [p for p in ps.get("plants") or [] if p in by_n and p < ps["n"]]:
            out.append(("R3", f"peak shot {ps['n']} has no planted earlier shot (plants: [shot numbers])"))
    # R12: the cheap-film limit, the owner's 29 Nov decision: Wan only for a scene's key beat(s), glides for the rest
    wans = wan_shots(sp)
    if wan_limit is not None and len(wans) > wan_limit:
        out.append(("R12", f"{len(wans)} wan shots (shots {', '.join(map(str, wans))}) exceed the film limit of {wan_limit} "
                           f"per scene; keep Wan for the key beat and make the other shots glide or static "
                           f"(cut to a new shot at least every {GAP_S:g} s so R1-R3 still hold)"))
    for s in shots:   # R14 (C4): a shot's callouts are inside the shot, short, and inside the safe area
        out += [("R14", m) for m in _callouts.problems(s)]
    if shared is not None:
        out += _r13(shots, shared)
    # soft: R7 needs the reviewer's fidelity note, R8 needs a declared motif
    if not (sp.get("fidelity") or "").strip():
        out.append(("R7?", "no fidelity note: the reviewer checks every frame against this and the neighbouring scenes' text"))
    if not sp.get("motifs"):
        out.append(("R8?", "no motif declared from an earlier scene"))
    if for_job and not _approved(sp):
        out.append(("R11", "the shot plan is not approved"))
    return out


def episode_advice(sp: dict, timing: list, first: bool, last: bool) -> list:
    """Advice lines for an episode's FIRST scene (E1, the hook in the first 10 s) and LAST scene (E3, ends on a turn:
    the peak at 75-85 % of the scene). Measurements for the planner, never a rule: they affect only the episode
    score (episodic films design 7.2.2), so no scene is ever refused for them."""
    out = []
    if first:
        shots = sorted(sp.get("shots") or [], key=lambda s: s["start"])
        voice = min((c["start"] for c in timing or [] if isinstance(c.get("start"), (int, float))), default=None)
        n10 = sum(1 for s in shots if s["start"] < 10.0 - 1e-9)
        cuts = [s["start"] for s in shots if s["start"] > 1e-9]
        cut = (f"first cut at {cuts[0]:.1f} s" + (" (over 5 s)" if cuts[0] > 5.0 + 1e-9 else "")) if cuts \
            else "no cut in the scene (over 5 s)"
        say = "narration timing not measured" if voice is None else (
            f"narration starts {voice:.2f} s after the marker" + (" (over 2 s)" if voice > 2.0 + 1e-9 else ""))
        out.append(f"E1: {say}; {n10} shot(s) in the first 10 s (two wanted); {cut}; the opening shot's hook "
                   "is the reviewer's call (advice only, never a refusal)")
    if last:
        pk, secs = sp.get("peak"), sp.get("seconds")
        if isinstance(pk, dict) and isinstance(pk.get("at"), (int, float)) and secs:
            frac = pk["at"] / secs
            ok = 0.75 - 1e-9 <= frac <= 0.85 + 1e-9
            out.append(f"E3: the peak lands at {frac:.0%} of the scene, {'within' if ok else 'outside'} 75-85 % "
                       "(advice only, never a refusal; R3's 70-85 % band still decides the plan)")
        else:
            out.append("E3: no peak marked, so its place in the scene cannot be measured (advice only)")
    return out


def validate(shotplan: dict, for_job: bool = False, wan_limit: int = None) -> list:
    """The violated rule codes, each once, in rule order. 'R7?'/'R8?' are soft warnings; R11 only with for_job=True;
    R12 only with a wan_limit."""
    seen = []
    for code, _ in check(shotplan, for_job, wan_limit):
        if code not in seen:
            seen.append(code)
    return sorted(seen, key=lambda c: int(c.strip("R?")))


def _approved(sp: dict) -> bool:
    a = sp.get("approved")
    return (isinstance(a, dict) and all(isinstance(a.get(k), str) and a[k].strip() for k in ("by", "at", "reviewer"))
            and a["by"].strip().lower() != a["reviewer"].strip().lower())


def plan_sha256(sp: dict) -> str:
    """sha256 of the canonical JSON of the plan's shot list (sorted keys, no spaces): what an approval binds."""
    return hashlib.sha256(json.dumps(sp.get("shots") or [], sort_keys=True, separators=(",", ":"),
                                     ensure_ascii=False).encode("utf-8")).hexdigest()


def input_sha256(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def approve(sp: dict, by: str, reviewer: str, at: str = None, input_sha256: str = None,
            timing_sha256: str = None, wan_limit: int = None, allow_wan_over: int = None, reason: str = None,
            shared: dict = None, unheard_splits: list = None) -> dict:
    """A copy of the plan carrying {approved: {by, at, reviewer, input_sha256}}; `unheard_splits` (lesson 10) are
    recorded in the approval when there are any, and qc refuses the film until each is heard. Refused when the two are the same
    person (owner decision 3: Claude plus an independent reviewer) or when a hard rule is violated. With a wan_limit
    (R12) a plan over it is refused unless the owner's override names the most Wan shots allowed (`allow_wan_over`, at
    least the plan's count) and a `reason`; both are recorded in the approval as wan_over."""
    if not by.strip() or not reviewer.strip() or by.strip().lower() == reviewer.strip().lower():
        raise ValueError("approval needs two names: --by and an independent --reviewer who is not the same")
    count, over = len(wan_shots(sp)), wan_limit is not None and len(wan_shots(sp)) > wan_limit
    if allow_wan_over is not None:
        if not over:
            raise ValueError(f"--allow-wan-over {allow_wan_over}: the plan has {count} wan shot(s), within the limit"
                             f"{'' if wan_limit is None else f' of {wan_limit}'}; no override is needed, so none is recorded. "
                             "Run without --allow-wan-over")
        if not (reason or "").strip():
            raise ValueError(f"R12: --allow-wan-over {allow_wan_over} is the owner's override of the film limit of {wan_limit} "
                             "Wan shots per scene and needs --reason (why the owner allows it)")
        if allow_wan_over > count:
            raise ValueError(f"--allow-wan-over {allow_wan_over} must equal the plan's {count} wan shots (the recorded "
                             "ceiling is exactly what the owner allowed)")
    hard = [f"{c}: {m}" for c, m in check(sp, wan_limit=allow_wan_over if over and allow_wan_over is not None else wan_limit,
                                          shared=shared)
            if not c.endswith("?")]
    if hard:
        raise ValueError("the plan violates " + "; ".join(hard)
                         + ("; only the owner may allow more: --allow-wan-over <N> with --by and --reason" if over else ""))
    approved = {"by": by.strip(), "at": at or datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "reviewer": reviewer.strip(), "plan_sha256": plan_sha256(sp),
                **({"input_sha256": input_sha256} if input_sha256 else {}),
                **({"timing_sha256": timing_sha256} if timing_sha256 else {})}
    if wan_limit is not None:   # R12 binds the Wan shots approved: a stored plan with others is refused (require_approved)
        approved["wan_shots"] = wan_shots(sp)
    if hosted_shots(sp):   # `hosted` is approved here and nowhere else: the approval names the shots (require_approved)
        approved["hosted_shots"] = hosted_shots(sp)
    if sketch_shots(sp):   # `sketch` likewise: approved here only, by name (require_approved)
        approved["sketch_shots"] = sketch_shots(sp)
    if unheard_splits:   # only a plan with such cuts carries the key: every other approval keeps its exact shape
        approved["unheard_splits"] = list(unheard_splits)
    if over:
        approved["wan_over"] = {"limit": wan_limit, "allowed": allow_wan_over, "wan_shots": count, "by": by.strip(),
                                "reason": reason.strip()}
    return {**sp, "approved": approved}


def _cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def av_markdown(shotplan: dict) -> str:
    """The two-column AV script (audio | visual) with a time column, one row per shot."""
    sp = shotplan
    c = sp.get("compute") or {}
    lines = [f"# {sp['scene_id']}: AV script", "", f"Spine: {sp.get('spine', '')}", "",
             f"{len(sp['shots'])} shots, {sp.get('seconds', 0):.1f} s, {c.get('wan_clips', 0)} Wan clip(s), "
             f"about {c.get('cu', 0)} CU (planning estimate).", "",
             "| Time | Audio | Visual |", "| --- | --- | --- |"]
    pk = sp.get("peak") or {}
    for s in sp["shots"]:
        audio = [f"VO: {s['sound']['vo']}"] + [f"SFX: {x}" for x in s["sound"].get("sfx") or []]
        if s["sound"].get("music"):
            audio.append(f"Music: {s['sound']['music']}")
        cam = s["camera"]
        look = f"{s['motion']}" + (f" {s['wan_res']}" if s.get("wan_res") else "") + (
            f" {s['hosted_res']}" if s.get("hosted_res") else "") + (
            f" of {s['sketch']['person']} ({s['sketch']['label'].replace('|', ' / ')})" if s.get("sketch") else "") + (
            f", {cam['move']} zoom {cam['zoom']:g} pan {cam['pan_x']:g} ease {cam['ease']}" if s["motion"] == "glide" else "")
        vis = [f"{s['subject']} ({s['framing']})", f"{look}; {s['layer']}; in: {s['transition_in']}"]
        if s.get("bible_refs"):
            vis.append("Bible: " + ", ".join(s["bible_refs"]))
        if s.get("caption") == "top":
            vis.append("Captions: top (the action fills the bottom of the frame)")
        if pk.get("shot") == s["n"]:
            vis.append(f"PEAK at {pk['at']:g} s" + (f"; plants shot {', '.join(map(str, s['plants']))}" if s.get("plants") else ""))
        lines.append(f"| {s['n']} {s['start']:.2f}-{s['end']:.2f} | {_cell('<br>'.join(audio))} | {_cell('<br>'.join(vis))} |")
    appr = sp.get("approved")
    lines += ["", f"Approved by {appr['by']} with {appr['reviewer']} at {appr['at']}." if appr else "NOT APPROVED."]
    if appr and appr.get("wan_over"):
        w = appr["wan_over"]
        lines.append(f"Owner override of the Wan limit ({w['wan_shots']} wan shots over a limit of {w['limit']}, up to "
                     f"{w['allowed']} allowed), recorded by {w['by']}: {w['reason']}")
    from . import depicts   # C6: word-to-prop pairs for the reviewer, only when some shot has `depicts` data
    lines += depicts.markdown_section(sp)
    return "\n".join(lines) + "\n"


def paths(film_dir, scene_id: str) -> dict:
    d = Path(film_dir) / "shots"
    return {"dir": d, "input": d / f"{scene_id}.input.json", "plan": d / f"{scene_id}.json", "av": d / f"{scene_id}.av.md"}


def write(film_dir, sp: dict) -> dict:
    p = paths(film_dir, sp["scene_id"])
    p["dir"].mkdir(parents=True, exist_ok=True)
    p["plan"].write_text(json.dumps(sp, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    p["av"].write_text(av_markdown(sp), encoding="utf-8")
    return p


def require_approved(film_dir, scene_id: str) -> dict:
    """R11: the one refusal every shot-plan-driven job (stills now, film_clips next) calls before building."""
    p = paths(film_dir, scene_id)["plan"]
    hint = f"Write the planner input, run `plan-shots --scene {scene_id}` and then `plan-shots --scene {scene_id} --approve --by <name> --reviewer <name>`"
    if not p.is_file():
        raise NotApproved(f"scene {scene_id} has no shot plan ({p}); no job is built before the paper edit is approved. {hint}")
    sp = json.loads(p.read_text(encoding="utf-8"))
    if not _approved(sp):
        raise NotApproved(f"the shot plan of scene {scene_id} is not approved (needs approved: by, at and an independent "
                          f"reviewer); no job is built before the paper edit is approved. {hint}")
    inp = paths(film_dir, scene_id)["input"]
    want = sp["approved"].get("input_sha256")
    if not want or not inp.is_file() or input_sha256(inp) != want:
        raise NotApproved(f"the planner input of scene {scene_id} changed since approval (or the approval records no "
                          f"input hash); re-approve: {hint}")
    tsha = sp["approved"].get("timing_sha256")
    tf = Path(film_dir) / "shots" / f"{scene_id}.timing.json"
    if tsha and (not tf.is_file() or input_sha256(tf) != tsha):
        raise NotApproved(f"the measured timing of scene {scene_id} ({tf.name}) changed since approval; re-approve: {hint}")
    rec = sp["approved"].get("wan_shots")   # an approval after R12 names its Wan shots; older ones (scene 14) have none
    if rec is not None and wan_shots(sp) != rec:
        raise NotApproved(f"the stored shot plan of scene {scene_id} has Wan shots {wan_shots(sp)} but the approval covers "
                          f"{rec}; it was edited after approval (R12); re-approve: {hint}")
    hosted = hosted_shots(sp)   # a hosted shot is approved only by name, with the plan hash: a hand edit never adds one
    if hosted and (sp["approved"].get("hosted_shots") != hosted or not sp["approved"].get("plan_sha256")):
        raise NotApproved(f"the stored shot plan of scene {scene_id} has hosted shots {hosted} but the approval covers "
                          f"{sp['approved'].get('hosted_shots')} (and must record the plan hash); `hosted` is approved only "
                          f"through plan-shots --approve; re-approve: {hint}")
    sketch = sketch_shots(sp)   # likewise a sketch shot: approved only by name, with the plan hash
    if sketch and (sp["approved"].get("sketch_shots") != sketch or not sp["approved"].get("plan_sha256")):
        raise NotApproved(f"the stored shot plan of scene {scene_id} has sketch shots {sketch} but the approval covers "
                          f"{sp['approved'].get('sketch_shots')} (and must record the plan hash); `sketch` is approved only "
                          f"through plan-shots --approve; re-approve: {hint}")
    hard = [f"{c}: {m}" for c, m in check(sp) if not c.endswith("?")]
    if hard:
        raise NotApproved(f"the approved shot plan of scene {scene_id} now violates " + "; ".join(hard) + f"; re-approve: {hint}")
    psha = sp["approved"].get("plan_sha256")   # approvals before the hash (scene 14's) carry none and pass as before
    if psha is not None and plan_sha256(sp) != psha:
        raise NotApproved(f"the shot list of scene {scene_id} changed since approval (plan_sha256); re-approve: {hint}")
    return sp
