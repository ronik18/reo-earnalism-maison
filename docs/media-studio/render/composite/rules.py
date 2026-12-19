"""Timing and text rules of the composited plate shots (independent review R1, R2, R7; plan amendment 6 readings 2, 3, 9, 10).

Pure functions on a shot spec (a dict) and on overlay primitives; nothing here draws or reads a plate.

R1  The reading tail of a composited label is the compositor's own entrance plus the look spec's 1.5 s, not the diagram kit's
    2.2 s (`retime.TAIL_TEXT`, which belongs to a 0.7 s vector entrance). A cue sits on its anchor word unless that tail
    forces it earlier; every forced move is written in the spec (`forced_moves`, `retime_log`) and in the manifest.
R2  `--check` refuses (a) more than one new element in any 0.4 s, (b) a plate cut that is not on its anchor word, (c) a cue
    earlier than its word that has no recorded tail reason.
R7  `--check` refuses more than five ITEMS of text on screen at once. An item is one baseline of text (strings set on one baseline
    with a clear gap between them are one item; the corner tag is a pill, not text), with exactly three exceptions, written here and
    implemented once, in `row_report` (limbshots.rows() calls it):
      (a) the standing disclosure unit (credits.py) counts as ONE item however many baselines it has (amendment 6 reading 10);
      (b) one statement wrapped over exactly two baselines with tight leading, attached to one leader or enclosed in one panel,
          counts as ONE item; at most two such statements may be on screen at once (a third is refused, and its baselines then count
          as plain baselines); every frame that uses this exception is reported with its plain baseline count and its word count, and
          needs an independent reviewer's reading at 1920, 480 and 390 px and a person's real-time viewing;
      (c) a one-word label naming a schematic panel ('schematic') is a tag, not counted;
      (d) the standing source caption of a photograph or composite shot is one item, as the disclosure unit is, when `caption_unit_problems`
          finds all of: it is the one sentence the contract requires for that shot (the caller passes the required string), set as one
          block with tight leading, in one place (one x), and unchanged (text, place, alpha 1) from the first frame to the last. A caption
          that changes during the shot, or has a second sentence in the block, is not one unit and counts per baseline.
    (root's rulings of 18 December 2026: the re-check of shot 56 revision 2c, finding R56-06; the source caption of shots 24 and 34.)
    Root's ruling of 18 December 2026 (shot 37, contract v4 es09 must_show 1) extends (d) to shot 37 by name: "the one plain-text sentence the
    contract requires for the shot" ('Earth's field comes from its fast spin together with a core of molten iron and nickel', not set as a
    quotation, no speaker named) is one item on the same conditions: the caller passes the required string, one block with tight leading, one x,
    unchanged (text, place, alpha 1) from the first frame to the last; a changed or second sentence in the block loses the unit and counts per
    baseline. Every frame of such a shot is flagged for independent reading at 1920, 480 and 390 px and a person's real-time viewing.
    Every frame that uses (b), or whose caption unit has more than two baselines, is flagged for a person's real-time viewing; the
    report carries the item count, the plain baseline count and the word count beside each other.

Fix pass 2 (independent re-review of 18 December 2026) adds, each with a test that a breaking spec is refused by `--check`:
R2  (d) every cue's anchor and plan time are the plan row's own, read from plan v4 and not from the spec's copy of the row
        (`anchor_problems`): a spec may not move a cut to another word; a '[t]' anchor is a time only where the plan row writes
        '[t]' (at 0.0, or inside a measured pause of the shot);
    (e) a cue is never later than its word (`late_problems`);
    (f) a cue that shows text starts at least TAIL_TEXT before the end (`tail_problems`), after the forced moves;
    (g) arrivals on one frame are one event only when they are one picture change: a plate cut with the words that come with it,
        or the pieces of one statement (`simultaneous_problems`); and what a cue brings in is the text the plan row gives that cue
        (`bound_text_problems`), so a whole statement cannot be moved onto its first cue.
R6  one leader per label, one colour and width, starting at a feature (limb or place, never a frame point) and ending at its
    label (`leader_problems`).
"""
from __future__ import annotations

import json
import re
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
ROOT = Path(__file__).resolve().parents[4]
PLAN = ROOT / "docs/media-studio/flagship/earth-stops/direction-manifest-v4.md"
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
        for act in e.get("cue_text", {}):                  # the cut-away inset brings its captions on their own cues
            out.setdefault(act, []).append(("element", eid))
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
        if e.get("type") == "cutaway" and action in e.get("cue_text", {}):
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

def row_report(prims: list) -> dict:
    """The one implementation of R7. Text prims carry optional flags: unit (the disclosure unit, exception a), statement (an id) with
    attached ('leader' or 'panel') (exception b), tag_label (a one-word label naming a schematic panel, exception c).
    Returns items (the count the limit applies to), baselines_plain (every baseline of text on screen, the tag excluded, the unit
    counted as one item), words, statements, exception_b (a list of statement ids that use exception b) and rows (one baseline per
    item, as text_rows returns it)."""
    vis = [p for p in prims if p["k"] == "text" and p["key"] != "case_tag" and p["alpha"] >= VISIBLE]
    plain, rows, words = [], [], 0
    stm: dict = {}
    for p in vis:
        words += sum(1 for w in str(p.get("shown", p.get("text", ""))).split() if any(ch.isalnum() for ch in w))
        if p.get("unit") or p.get("caption_unit_checked"):
            continue
        if p.get("tag_label") and len(str(p.get("shown", p.get("text", ""))).split()) == 1:
            continue                                                    # (c) a one-word label naming a schematic panel is a tag
        if p.get("statement") is not None:
            stm.setdefault(p["statement"], []).append(p)
            continue
        plain.append(float(p["xy"][1]))
    ok = [k for k, v in stm.items() if len(v) == 2 and all(q.get("attached") in ("leader", "panel") for q in v)]
    allowed = sorted(ok, key=str)[:2]                                    # (b) at most two wrapped statements
    for k, v in stm.items():
        ys = sorted(float(q["xy"][1]) for q in v)
        if k in allowed:
            rows_y = [ys[0]]
        else:
            rows_y = ys                                                 # not an exception: plain baselines
        plain.extend(rows_y)
    ys = sorted(plain)
    for y in ys:
        if rows and y - rows[-1] <= ROW_TOL:
            continue
        rows.append(y)
    unit = [float(p["xy"][1]) for p in vis if p.get("unit")]
    if unit:
        rows.append(min(unit))
    cap = [float(p["xy"][1]) for p in vis if p.get("caption_unit_checked")]
    if cap:
        rows.append(min(cap))
    extra = 0
    for p in prims:                                    # the cut-away inset sets three strings under its ball
        if p["k"] == "cutaway" and p["alpha"] >= VISIBLE:
            n = int(p.get("rows", 3))
            rows += [-1000.0 - 100 * j for j in range(n)]
            extra += n
    base: list = []
    for y in sorted(float(p["xy"][1]) for p in vis if not p.get("unit")):
        if not base or y - base[-1] > ROW_TOL:
            base.append(y)
    plain_n = len(base) + (1 if unit else 0) + extra
    cap_baselines = len({round(y, 1) for y in cap})
    flag = bool(allowed) or cap_baselines > 2
    return {"items": len(rows), "baselines_plain": plain_n, "words": words, "statements": len(stm), "exception_b": allowed,
            "caption_unit_baselines": cap_baselines, "needs_real_time_viewing": flag, "rows": rows}


def text_rows(prims: list) -> list:
    """Baselines (px) of the items on screen, one entry per item (see row_report); the tag, a one-word 'schematic' label and text that
    has faded out are not counted; the disclosure unit and a two-baseline statement with a leader or panel count as one item each."""
    return row_report(prims)["rows"]


def row_problems(prims: list, t: float) -> list:
    r = row_report(prims)
    out = []
    ok = [k for k in {p.get("statement") for p in prims if p.get("statement") is not None}]
    if len(r["exception_b"]) < len([k for k in ok if _stm_ok(prims, k)]):
        out.append(f"t={t:.2f} more than two wrapped statements on screen (exception (b) allows two); the third is counted as plain baselines")
    if r["items"] > MAX_LINES:
        out.append(f"t={t:.2f} {r['items']} text items on screen (at most {MAX_LINES}; the disclosure unit counts as one, a two-baseline "
                   f"statement with a leader or panel counts as one, at most two; {r['baselines_plain']} plain baselines, {r['words']} words)")
    return out


def caption_unit_problems(frames_prims: list, required: str, lead_max: float = 1.3) -> list:
    """Exception (d). frames_prims: for every frame of the shot, the caption's text prims (each with shown, xy, role, alpha). required: the
    one sentence the contract requires. Empty when the caption is one unit: the lines join (single spaces) to the required sentence and
    to nothing more, one x, tight leading (baseline gap at most lead_max times the font size, cap height / 0.727), the same text, place
    and role with alpha 1 on every frame."""
    import pictures as _P
    out = []
    if not frames_prims or not frames_prims[0]:
        return ["no caption on the first frame"]
    first = [(p["shown"], tuple(p["xy"]), p["role"]) for p in frames_prims[0]]
    joined = " ".join(t for t, _, _ in first)
    if " ".join(joined.split()) != " ".join(required.split()):
        out.append(f"the caption block reads {joined!r}, not the one required sentence {required!r} (a second sentence or other text is not one unit)")
    if len({xy[0] for _, xy, _ in first}) != 1:
        out.append("the caption lines are not in one place (one x)")
    ys = [xy[1] for _, xy, _ in first]
    for (t, xy, role), y1 in zip(first, ys[1:]):
        fs = _P.CAP[role] / 0.727
        if (y1 - xy[1]) > lead_max * fs + 1e-6:
            out.append(f"the caption's leading {y1 - xy[1]:.1f} px is over {lead_max} times its font size ({fs:.1f} px): not tight")
    for i, fr in enumerate(frames_prims):
        cur = [(p["shown"], tuple(p["xy"]), p["role"]) for p in fr]
        if cur != first or any(p["alpha"] < 0.999 for p in fr):
            out.append(f"frame {i}: the caption is not unchanged from the first frame (text, place or strength differs)")
            break
    return out


def mark_caption_unit(frames_prims: list, required: str, last_prims: list, part: str = "caption") -> tuple:
    """(prims, problems): last_prims with the caption's prims flagged as one unit when caption_unit_problems is empty; otherwise unflagged,
    so row_report counts them per baseline."""
    cap = [[p for p in fr if p.get("part") == part] for fr in frames_prims]
    probs = caption_unit_problems(cap, required)
    if probs:
        return last_prims, probs
    return [dict(p, caption_unit_checked=True) if p.get("part") == part else p for p in last_prims], []


def _stm_ok(prims, k) -> bool:
    v = [p for p in prims if p.get("statement") == k and p["k"] == "text" and p["alpha"] >= VISIBLE]
    return len(v) == 2 and all(q.get("attached") in ("leader", "panel") for q in v)


# ------------------------------------------------------------------ fix pass 2: the plan row's own cues

AMENDMENT = PLAN.parent / "direction-manifest-v4-amendment-6.md"
PAPER_EDIT = re.compile(r"^PAPER-EDIT shot (\d+): \[(\d+(?:\.\d+)?) ([^\]]+)\] -> \[(\d+(?:\.\d+)?) ([^\]]+)\]", re.M)


def paper_edits(n: int, amend_path: Path | None = None) -> list:
    """[(from (t, anchor), to (t, anchor))] the amendment's machine-readable PAPER-EDIT lines for shot n: the only way a cue of the plan
    row may be re-anchored (root's decision, written in the amendment; a spec cannot move a cue by itself)."""
    path = AMENDMENT if amend_path is None else amend_path
    if not Path(path).exists():
        return []
    return [((float(a), b.strip()), (float(c), d.strip())) for sn, a, b, c, d in PAPER_EDIT.findall(Path(path).read_text(encoding="utf-8"))
            if int(sn) == n]


def plan_row_cues(n: int, plan_path: Path = PLAN, amend_path: Path | None = None) -> list:
    """[(plan seconds, anchor)] of shot n's cue column in plan v4's content table (the plan itself, not the spec's copy), with the
    amendment's paper edits for the shot applied."""
    for line in plan_path.read_text(encoding="utf-8").splitlines():
        # the plan writes shots 1 to 9 as '| 08 | T..' and the rest as '| 12 | T..': both spellings find the row
        if not line.startswith((f"| {n} | T", f"| {n:02d} | T")):
            continue
        cols = [c.strip() for c in line.strip().strip("|").split(" | ")]
        cues = [(float(t), a.strip()) for t, a in re.findall(r"(\d+(?:\.\d+)?)\s*\[([^\]]+)\]", cols[5])]
        for old, new in paper_edits(n, amend_path):
            cues = [new if (abs(t - old[0]) < 0.05 and a == old[1]) else (t, a) for t, a in cues]
        return cues
    raise KeyError(f"shot {n} has no row in {plan_path.name}")


def has_pause(timing: dict, n: int) -> bool:
    return any(p.get("shot") == n and float(p.get("measured_ms") or p.get("applied_ms") or 0) > 0 for p in timing.get("pauses", []))


def anchor_problems(spec: dict, timing: dict | None = None, plan_path: Path = PLAN, amend_path: Path | None = None) -> list:
    """R2(d): every cue is a cue of the plan row (same anchor at the same plan time, read from the plan file), and every cue of
    the plan row is in the spec. A '[t]' anchor is a time only where the row writes '[t]'; after 0.0 it also needs a measured
    pause of the shot in timing-v5."""
    plan = plan_row_cues(int(spec["shot"]), plan_path, amend_path)
    got = [(round(float(c.get("t_plan", c["t"])), 3), str(c["anchor"]).strip()) for c in spec["cues"]]
    out = []
    for t, a in got:
        if not any(abs(t - pt) < 0.05 and a == pa for pt, pa in plan):
            word = "a time" if a == "t" else f"the word {a!r}"
            out.append(f"cue at plan time {t} on {word} is not in the plan row's cue list {plan}: a spec may not move a cue "
                       "to another word, and '[t]' is a time only where the row writes '[t]'")
    for pt, pa in plan:
        if not any(abs(t - pt) < 0.05 and a == pa for t, a in got):
            out.append(f"the plan row's cue {pt} [{pa}] is missing from the spec")
    if timing is not None:
        for t, a in got:
            if a == "t" and t > 0.05 and not has_pause(timing, int(spec["shot"])):
                out.append(f"cue at {t} is anchored on '[t]' but shot {spec['shot']} has no measured pause in timing-v5")
    return out


def late_problems(spec: dict) -> list:
    """R2(e): a cue is never later than its word."""
    return [f"cue {c['action']!r} at {float(c['t']):.3f} s is later than its word {c['anchor']!r} ({c['word_t']:.3f} s, "
            f"{float(c['t']) - c['word_t']:+.3f} s)" for c in spec["cues"]
            if c.get("word_t") is not None and float(c["t"]) > c["word_t"] + FRAME_TOL]


def tail_problems(spec: dict) -> list:
    """R1/R2(f): a cue that shows text starts at least TAIL_TEXT before the end of the shot (a cue that shows none, TAIL_OTHER)."""
    out = []
    for c in spec["cues"]:
        if c["action"] not in bound_cues(spec) and not c.get("text"):
            continue
        latest = latest_for(spec, c["action"])
        if float(c["t"]) > latest + 1e-6:
            out.append(f"cue {c['action']!r} at {float(c['t']):.3f} s leaves less than {tail_for(spec, c['action'])} s of "
                       f"reading (latest {latest:.3f} s)")
    return out


def _norm_words(s: str) -> list:
    return re.sub(r"[^a-z0-9' ]+", " ", s.lower()).split()


def bound_text(spec: dict, action: str) -> str:
    """The words that arrive on a cue: a text element's string, a panel piece's text."""
    out = []
    for e in spec.get("elements", []):
        if e.get("type") == "text" and e.get("cue") == action:
            out.append(spec["strings"][e["key"]])
        if e.get("type") == "cutaway" and action in e.get("cue_text", {}):
            out.append(spec["strings"][e["cue_text"][action]])
        for pc in e.get("pieces", []):
            if pc.get("cue") == action:
                out.append(pc["text"])
    return " ".join(out)


def bound_text_problems(spec: dict) -> list:
    """What a cue brings in is the text the plan row gives that cue (`text` on the cue), apart from the word 'and' that has no
    cue of its own: a statement may not be moved onto an earlier cue, and a text may not arrive on a cue that shows none."""
    out = []
    for c in spec["cues"]:
        got = _norm_words(bound_text(spec, c["action"]))
        if got[:1] == ["and"]:
            got = got[1:]
        want = _norm_words(c.get("text", ""))
        if got != want:
            out.append(f"cue {c['action']!r} brings in {' '.join(got)!r} but the plan row gives it {c.get('text')!r}")
    return out


def simultaneous_problems(spec: dict) -> list:
    """R2(a'): arrivals on one frame are one event only when they are one picture change: a plate cut with the words that come
    with it, or the pieces of one statement. Two different elements arriving on one frame are two new elements."""
    bound = bound_cues(spec)
    alias = {e["id"]: e["label"] for e in spec.get("elements", []) if e.get("type") == "leader" and e.get("label")}
    alias.update({(e.get("id") or e.get("key")): e["with"] for e in spec.get("elements", []) if e.get("with")})   # part of one picture
    by_frame: dict = {}
    for c in spec["cues"]:
        if c["action"] in bound:
            by_frame.setdefault(round(float(c["t"]) * FPS), []).append(c["action"])
    out = []
    for f, acts in sorted(by_frame.items()):
        arrivals = [x for a in acts for x in bound[a]]
        kinds = {k for k, _ in arrivals}
        names = {alias.get(i, i) for k, i in arrivals if k != "plate"}      # a leader arrives with its label
        if "plate" in kinds:
            continue                                   # a cut and the words that come with it
        if len(names) > 1:
            out.append(f"frame {f} ({f / FPS:.3f} s): {sorted(map(str, names))} all arrive on one frame; that is "
                       f"{len(names)} new elements, not one picture change")
    return out


def event_problems(spec: dict) -> list:
    """R2(a): no more than one new element in any 0.4 s (and no unrelated arrivals on one frame)."""
    ev = events(spec)
    return [f"{a[1]} at {a[0]:.3f} s and {b[1]} at {b[0]:.3f} s: two new elements within {b[0] - a[0]:.2f} s (at most one in "
            f"any {EVENT_GAP} s, look spec 7)" for a, b in zip(ev, ev[1:]) if b[0] - a[0] < EVENT_GAP - 1e-9] \
        + simultaneous_problems(spec)


# ------------------------------------------------------------------ fix pass 2: R6, the leader

LEADER_COLOUR = "INK"
LEADER_WIDTH = 3.0


def leader_problems(spec: dict) -> list:
    """R6, as the first review wrote it: one continuous stroke, one colour (INK) and width (3 px), attached at the feature the
    label names (a position on the limb or a place on the globe, never a bare frame point) and running to its label; one
    leader per label, no separate tick or marker."""
    out = []
    labels = {e["key"] for e in spec["elements"] if e["type"] == "text"}
    seen: list = []
    for e in spec["elements"]:
        if e["type"] in ("limb_marker", "geo_marker"):
            out.append(f"{e.get('id')}: a separate marker is not allowed beside a leader (R6: one continuous stroke)")
        if e["type"] != "leader":
            continue
        if e.get("colour", LEADER_COLOUR) != LEADER_COLOUR or float(e.get("width", LEADER_WIDTH)) != LEADER_WIDTH:
            out.append(f"leader {e['id']!r}: colour {e.get('colour')!r} width {e.get('width')!r}; a leader is {LEADER_COLOUR} "
                       f"and {LEADER_WIDTH:g} px")
        if "limb" not in e["from"] and "geo" not in e["from"]:
            ins = next((x for x in spec["elements"] if x.get("id") == e.get("inset") and x["type"] == "cutaway"), None)
            inside = False
            if ins is not None and "frame" in e["from"]:     # a feature of a diagram inset: a point inside its ball, not a bare frame point
                dx = e["from"]["frame"][0] * 1920 - ins["at"]["frame"][0] * 1920
                dy = e["from"]["frame"][1] * 1080 - ins["at"]["frame"][1] * 1080
                inside = (dx * dx + dy * dy) ** 0.5 < 0.455 * float(ins["width"]) * 0.97
            if not inside:
                out.append(f"leader {e['id']!r} starts at {e['from']}: a leader starts at a feature (limb or place, or a point inside the "
                           "inset the leader names with `inset`), not a frame point")
        if e.get("label") not in labels:
            out.append(f"leader {e['id']!r} names no label of the shot (`label`: one of {sorted(labels)})")
        elif e["label"] in seen:
            out.append(f"label {e['label']!r} has two leaders")
        seen.append(e.get("label"))
        if "limb" in e["from"] and not 0.0 < float(e["from"].get("band", 0.0)) < 1.0:
            out.append(f"leader {e['id']!r}: a limb feature is reached inside the atmosphere band (`band` between 0 and 1)")
    return out
