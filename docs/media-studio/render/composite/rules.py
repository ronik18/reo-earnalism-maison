"""Timing and text rules of the composited plate shots (independent review R1, R2, R7; plan amendment 6 readings 2, 3, 9, 10).

Pure functions on a shot spec (a dict) and on overlay primitives; nothing here draws or reads a plate.

R1  The reading tail of a composited label is the compositor's own entrance plus the look spec's 1.5 s, not the diagram kit's
    2.2 s (`retime.TAIL_TEXT`, which belongs to a 0.7 s vector entrance). A cue sits on its anchor word unless that tail
    forces it earlier; every forced move is written in the spec (`forced_moves`, `retime_log`) and in the manifest.
R2  `--check` refuses (a) more than one new element in any 0.4 s, (b) a plate cut that is not on its anchor word, (c) a cue
    earlier than its word that has no recorded tail reason.
R7  `--check` refuses more than five lines of text on screen at once, credit included. A line is one row of text, that is,
    one baseline: strings set on one baseline with a clear gap between them are one row (the tag is a pill, not text).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "vector"))
import retime as RT   # noqa: E402  (vector lane, read only)

FPS = 24
LEAD = 0.15              # a label starts to fade in this long before its cue ...
RUN = 0.40               # ... and takes this long, so it is full 0.25 s after the cue
ENTRANCE = RUN - LEAD    # 0.25 s: the compositor's own entrance
READ_S = 1.5             # look spec 7: every required fact is fully visible for at least 1.5 s
TAIL_TEXT = ENTRANCE + READ_S      # 1.75 s: the latest a text cue may start before the end of its shot
TAIL_OTHER = RT.TAIL               # 0.5 s for a cue that shows no text (the vector lane's own value)
FRAME_TOL = 0.5 / FPS + 1e-9       # a cut or cue within half a frame of its word is on the word
EVENT_GAP = 0.4          # look spec 7: at most one new element in any 0.4 s
MAX_LINES = 5            # amendment 6 reading 10
ROW_TOL = 2.0            # px: baselines closer than this are one row
VISIBLE = 0.05           # a text with less alpha than this is not on screen
CAPTION_TOP = 929        # look spec 2: rows 929 to 1079 are the viewer caption zone
CLEAR_ABOVE_CAPTION = 24 # amendment 6 reading 5: a bottom panel keeps this far above the caption zone


# ------------------------------------------------------------------ what is bound to a cue

def bound_cues(spec: dict) -> dict:
    """cue action -> [(kind, id)] of what arrives on it: an element, a panel piece, or a plate cut. A retire ("out") or a dim
    is not an arrival."""
    out: dict = {}
    for e in spec.get("elements", []):
        eid = e.get("id") or e.get("key")
        if e.get("cue"):
            out.setdefault(e["cue"], []).append(("element", eid))
        for pc in e.get("pieces", []):
            if pc.get("cue"):
                out.setdefault(pc["cue"], []).append(("piece", eid))
    for p in spec.get("plates", []):
        if p.get("from"):
            out.setdefault(p["from"], []).append(("plate", p["id"]))
    return out


def shows_text(spec: dict, action: str) -> bool:
    """A cue shows text when its own entry says so or a text, a panel or a panel piece arrives on it."""
    c = next((c for c in spec["cues"] if c["action"] == action), {})
    if c.get("text"):
        return True
    for e in spec.get("elements", []):
        if e.get("type") == "text" and e.get("cue") == action:
            return True
        if e.get("type") == "panel" and (e.get("cue") == action or any(pc.get("cue") == action for pc in e.get("pieces", []))):
            return True
    return False


def tail_for(spec: dict, action: str) -> float:
    return TAIL_TEXT if shows_text(spec, action) else TAIL_OTHER


def latest_for(spec: dict, action: str) -> float:
    return round(max(float(spec["duration"]) - tail_for(spec, action), 0.0), 4)


# ------------------------------------------------------------------ R1: re-time with the compositor's own tail

def anchor_word_time(row: dict, timing: dict, cue: dict):
    """Start of the word a spoken cue is anchored on, in seconds from the shot start (the vector lane's own pick: among the
    shot's words that equal the anchor, the one whose 0.4 s-a-word plan offset is nearest the cue's plan time); None for an
    unspoken cue or an anchor that is not a word of the shot."""
    if cue["anchor"] == "t" or not row["words"]:
        return None
    words, w_start = timing["words"]["text"], timing["words"]["start_s"]
    w0 = row["first_word"] - 1
    hits = [j for j in range(row["words"]) if RT.norm(words[w0 + j]) == RT.norm(cue["anchor"])]
    if not hits:
        return None
    off = float(cue.get("t_plan", cue["t"]))
    j = min(hits, key=lambda j: (abs(RT.WORD_STEP * j - off), j))
    return round(w_start[w0 + j] - row["start_frame"] / FPS, 4)


def retime_spec(raw: dict, timing: dict, tsha: str, tname: str) -> dict:
    """The vector lane's `retime.retime` with the text tail taken out (its 2.2 s would otherwise move every text cue), then the
    compositor's own tail (entrance + 1.5 s) applied to the cues that show text, order kept, each forced move recorded."""
    stripped = json.loads(json.dumps(raw))
    for c in stripped["cues"]:
        c.pop("text", None)                    # without `text` the lane's rule is its plain 0.5 s tail
    s = RT.retime(stripped, timing, tsha, tname)
    for c, c0 in zip(s["cues"], raw["cues"]):
        if "text" in c0:
            c["text"] = c0["text"]
    row = next(r for r in timing["shots"] if r["shot"] == s["shot"])
    cues = s["cues"]
    for c in cues:
        c["word_t"] = anchor_word_time(row, timing, c)
    log = list(s.get("retime_log", []))
    ts = [float(c["t"]) for c in cues]
    for i, c in enumerate(cues):
        if shows_text(raw, c["action"]):
            latest = latest_for(s, c["action"])
            if ts[i] > latest + 1e-9:
                log.append(f"cue {i} ({c['action']}) moved from {ts[i]} to {latest}: reading tail, a text cue starts at least "
                           f"{TAIL_TEXT} s before the end (entrance {ENTRANCE} s + {READ_S} s read); its word is at {c['word_t']}")
                ts[i] = latest
    for i in range(len(ts) - 2, -1, -1):
        if ts[i] > ts[i + 1] + 1e-9:
            log.append(f"cue {i} ({cues[i]['action']}) held at {ts[i + 1]} to keep the order (word at {ts[i]})")
            ts[i] = ts[i + 1]
    for c, t in zip(cues, ts):
        c["t"] = round(t, 4)
    s["retime_log"] = log
    s["forced_moves"] = early_cues(s)
    s["forced_moves"] = [m for m in s["forced_moves"] if m["reason"]]
    s["reading_tail_s"] = TAIL_TEXT
    return s


# ------------------------------------------------------------------ R2: events and cues

def early_cues(spec: dict) -> list:
    """Every spoken cue that sits earlier than its word, with the reason: "tail" (its word falls inside the reading tail, so it
    is at the latest legal time) or "order" (held with the next cue, which is early for the tail) or None (unexplained)."""
    cues = spec["cues"]
    out = []
    for i in range(len(cues) - 1, -1, -1):
        c = cues[i]
        w = c.get("word_t")
        if w is None or float(c["t"]) >= w - FRAME_TOL:
            continue
        latest = latest_for(spec, c["action"])
        reason = None
        if w > latest + 1e-6 and abs(float(c["t"]) - latest) <= 1e-3:
            reason = "tail"
        elif i + 1 < len(cues) and any(o["cue"] == cues[i + 1]["action"] and o["reason"] for o in out) \
                and abs(float(cues[i + 1]["t"]) - float(c["t"])) <= 1e-3:
            reason = "order"
        out.append({"cue": c["action"], "word_t": w, "t": float(c["t"]), "latest": latest, "reason": reason})
    return list(reversed(out))


def cue_problems(spec: dict) -> list:
    """R2(c): a cue earlier than its word with no recorded tail reason."""
    return [f"cue {e['cue']!r} at {e['t']:.3f} s is earlier than its word ({e['word_t']:.3f} s) and no tail reason covers it "
            f"(its latest legal time is {e['latest']:.3f} s)" for e in early_cues(spec) if not e["reason"]]


def cue_word_errors(spec: dict) -> dict:
    """Cue time minus its anchor word's start, for every spoken cue (negative = early)."""
    return {c["action"]: round(float(c["t"]) - c["word_t"], 4) for c in spec["cues"] if c.get("word_t") is not None}


def events(spec: dict) -> list:
    """[(time, [cue actions])] of the moments something new arrives, in order. Cues on one frame are one event (a cut and the
    words that arrive with it are one new picture); a cue nothing is bound to (the plate's start) is not an arrival."""
    bound = bound_cues(spec)
    pts = sorted((float(c["t"]), c["action"]) for c in spec["cues"] if c["action"] in bound)
    out: list = []
    for t, a in pts:
        if out and round(t * FPS) == round(out[-1][0] * FPS):
            out[-1][1].append(a)
        else:
            out.append((t, [a]))
    return out


def event_problems(spec: dict) -> list:
    """R2(a): no more than one new element in any 0.4 s."""
    ev = events(spec)
    return [f"{a[1]} at {a[0]:.3f} s and {b[1]} at {b[0]:.3f} s: two new elements within {b[0] - a[0]:.2f} s (at most one in "
            f"any {EVENT_GAP} s, look spec 7)" for a, b in zip(ev, ev[1:]) if b[0] - a[0] < EVENT_GAP - 1e-9]


def cut_problems(spec: dict) -> list:
    """R2(b): a plate cut is on its anchor word (within half a frame)."""
    out = []
    for p in spec["plates"]:
        if not p.get("from"):
            continue
        c = next(c for c in spec["cues"] if c["action"] == p["from"])
        w = c.get("word_t")
        if w is None:
            out.append(f"plate {p['id']}: the cut on cue {c['action']!r} has no anchor word (anchor {c['anchor']!r}); a cut "
                       "sits on the word that motivates it")
        elif abs(float(c["t"]) - w) > FRAME_TOL:
            out.append(f"plate {p['id']}: the cut at {float(c['t']):.3f} s is not on its anchor word {c['anchor']!r} "
                       f"({w:.3f} s, {float(c['t']) - w:+.3f} s)")
    return out


# ------------------------------------------------------------------ R7: lines of text at once

def text_rows(prims: list) -> list:
    """Baselines (px) of the text on screen, one entry per row; the tag and text that has faded out are not counted."""
    ys = sorted(float(p["xy"][1]) for p in prims
                if p["k"] == "text" and p["key"] != "case_tag" and p["alpha"] >= VISIBLE)
    rows: list = []
    for y in ys:
        if rows and y - rows[-1] <= ROW_TOL:
            continue
        rows.append(y)
    return rows


def row_problems(prims: list, t: float) -> list:
    n = len(text_rows(prims))
    return [f"t={t:.2f} {n} text lines on screen (at most {MAX_LINES}, credit included)"] if n > MAX_LINES else []
