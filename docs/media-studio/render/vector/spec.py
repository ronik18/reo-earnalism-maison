"""Shot spec loader and validator for the vector lane. No manim import: fast, used by tests and render.py.

A spec is one JSON file, shots/shot-NN.json. All on-screen text and every number live there; the scenes only
look strings up by key. Cue times are paper timings (150 words a minute) and are meant to be replaced by
measured word times: retiming is an edit of the "t" values only.
"""
from __future__ import annotations
import json
import re
from pathlib import Path

from tokens import CASE_TAGS, MAX_STILL_GAP_S, MIN_DWELL_S, ENTER_MAX

DWELL_START = MIN_DWELL_S + ENTER_MAX      # a text cue starts at least this long before the end of the shot (K3)

TOP_KEYS = {"shot", "template", "duration", "case_tag", "plan_row", "plan_text", "strings", "cues",
            "params", "chart", "timing", "notes", "credit", "frames", "duration_plan", "timing_sha256", "retime_log",
            "finish", "unmeasured_cues"}
FINISH_KEYS = {"ground", "camera", "insets", "picture"}
PICTURES = ("earth-orbit", "earth-escape", "cutaway", "rollout")   # look proof v2: pictures.py draws the whole shot
CAMERA_KEYS = {"cue", "t", "scale", "look", "delay"}
INSET_KEYS = {"kind", "centre", "radius", "track", "sun_deg"}
GROUNDS = ("G-deep", "G-horizon", "G-orbit", "G-space")

# Plan v4 amendment 1 (scale labels): the strings of its rule 2 are allowed on screen in the shots its rule 3 names, and
# in any other vector shot whose notes cite the amendment ("amendment 1 rule 2"). Read from the amendment itself.
AMENDMENT = Path(__file__).resolve().parents[3] / "media-studio/flagship/earth-stops/direction-manifest-v4-amendment-1.md"
AMENDMENT_CITE = "amendment 1 rule 2"


def amendment_rules(path: Path = AMENDMENT) -> tuple[set, set]:
    txt = path.read_text(encoding="utf-8")
    r2 = txt[txt.index("2. Where it cannot"):txt.index("3. The strings")]
    strings = set(re.findall(r"`([^`]+)`", r2))
    r3 = txt[txt.index("3. The strings"):]
    m = re.search(r"in shots ([\d, and]+?) from this amendment", r3)
    shots = {int(x) for x in re.findall(r"\d+", m.group(1))}
    return strings, shots


MANIFEST = AMENDMENT.parent / "direction-manifest-v4.md"


def plan_row_text(n: int) -> str:
    """Table 2 row of the plan for shot n (empty if not found)."""
    if not MANIFEST.exists():
        return ""
    for l in MANIFEST.read_text(encoding="utf-8").splitlines():
        c = [x.strip() for x in l.strip().strip("|").split("|")]
        if len(c) == 9 and c[0].isdigit() and int(c[0]) == n:
            return l
    return ""


def amendment_allowed(spec: dict) -> set:
    """Amendment strings this shot may show."""
    strings, shots = amendment_rules()
    if spec.get("shot") in shots or AMENDMENT_CITE in spec.get("notes", ""):
        return strings
    return set()
REQUIRED = {"shot", "template", "duration", "case_tag", "plan_row", "plan_text", "strings", "cues"}
CUE_KEYS = {"t", "anchor", "action", "text", "args", "dur", "counts", "t_plan", "dur_plan", "unmeasured_ok"}

# Allowed cue verbs per template (the scene for each template implements exactly these). A template with
# params.variant uses the verbs of "TEMPLATE:variant"; without a variant, the plain template entry.
ACTIONS = {
    "T3": {"ground_bar", "glyph_in", "slide_all", "label"},
    "T3:newton": {"title", "block", "force", "air", "sea", "bus", "brake"},
    "T3:spin": {"ground", "not_final", "spin_label", "arrow_air", "arrow_sea", "arrow_core", "ground_arrow_start",
                "ground_arrow_label"},
    "T3:cell": {"title", "textbook_label", "rotation_off", "loop", "pole_end", "equator_end", "end_label"},
    "T3:belts": {"heading", "disc", "turn", "dim", "line"},
    "T3:tides": {"earth", "tide_arrows", "brake", "moon", "label"},
    "T4": {"axis_and_note", "bar_grow", "bar_label", "note_pulse", "timeline", "note", "mark"},
    "T5": {"section", "arrow_centrifugal", "arrow_spin", "timeline", "marker", "tag", "label"},
    "T6": {"title", "earth_and_stars", "turn", "label_star", "sun_line", "label_sun"},
    "T7": {"title", "bar", "bracket", "align_zero"},
    "T7:speeds": {"axis", "bar", "bracket", "card", "emphasis"},
    "T7:zoom": {"full_bar", "ground_label", "weight_label", "zoom", "rise_label"},
    "T7:sum": {"bar_drift", "bar_spin", "sum_bar", "check"},
    "T7:moon": {"title", "moon", "caption", "day_bar", "day_label", "temp_frame", "label_min", "label_max"},
    "T7:daybars": {"bar_moon", "bar_earth", "bracket", "text", "caption"},
    "T7:timescale": {"tag", "source", "words", "fill", "marker"},
    "T7:line": {"question", "lead", "energy", "equals", "years", "world", "rate"},
    "T9": {"card", "pulse", "layer", "final_label", "settle"},
    # roll-out 2 (18 December 2026)
    "T6:sunstars": {"earth", "stars", "stop", "sun", "circle", "little", "degree", "eastward", "fixed"},
    "T6:moonlap": {"ring", "moon", "race", "round", "days"},
    "T5:core": {"section", "liquid", "columns", "axis"},
    "T6:tideday": {"earth", "carries", "high", "twelve", "minutes"},
    "T6:moondrift": {"earth", "brakes", "drifts", "rate"},
    "T6:reverse": {"tag", "run", "moon", "faster", "tides", "drag", "spin"},
    "T5:fade": {"panel", "faded", "keep", "round", "faster", "send", "poles"},
    "T4:growth": {"axis", "ancient", "grown", "two", "shorter", "less"},
    "T9:venusmercury": {"venus", "turnsl", "d243", "nofield", "mercury", "turnsr", "d59", "afield", "weaker"},
    "T9:swap": {"to", "something", "take", "this", "claim", "make"},
    "T9:forecast": {"none", "forecast"},
    "T9:end": {"earnalism", "maps", "views", "courtesy", "composite"},
}
COMMON_PARAMS = {"variant", "layout"}
PARAM_KEYS = {
    "T3": {"glyph_slide", "arrow_len", "glyph_scale", "n_bands"},
    "T4": {"timeline_years"},
    "T5": {"oblateness_schematic", "n_ticks"},
    "T6": {"star_angle_deg", "sun_offset_deg", "n_stars", "seed"},
    "T7": {"scale_ratio", "rise_percent", "zoom_axis_percent", "drift_share"},
    "T9": {"settle_s"},
}


def action_key(spec: dict) -> str:
    v = spec.get("params", {}).get("variant")
    return f"{spec['template']}:{v}" if v else spec["template"]


CHART_KEYS = {"axis_min", "axis_max", "orientation", "unit_key", "zoomed_label", "bars", "data_row", "colour"}
BAR_KEYS = {"id", "value", "label", "colour"}
NUM_RE = re.compile(r"\d[\d,\.]*\d|\d")
WS = re.compile(r"\s+")


class SpecError(ValueError):
    pass


def norm(s: str) -> str:
    return WS.sub(" ", s).strip()


def load(path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def spec_path(n: int, root: Path | None = None) -> Path:
    root = root or Path(__file__).parent
    return root / "shots" / f"shot-{n:02d}.json"


def cue_keys_used(cue: dict) -> list[str]:
    t = cue.get("text")
    if t is None:
        return []
    return [t] if isinstance(t, str) else list(t)


def counted(cue: dict) -> bool:
    """A cue counts as a change unless it is a highlight (plan: text starts with ~, or counts=false)."""
    return cue.get("counts", True) and not cue["action"].startswith("pulse")


def max_gap(spec: dict) -> float:
    ts = sorted({0.0, float(spec["duration"])} | {float(c["t"]) for c in spec["cues"] if counted(c)})
    return max(b - a for a, b in zip(ts, ts[1:]))


def problems(spec: dict) -> list[str]:
    p: list[str] = []
    if not isinstance(spec, dict):
        return ["spec is not an object"]
    for k in spec:
        if k not in TOP_KEYS:
            p.append(f"unknown key {k!r}")
    for k in REQUIRED - set(spec):
        p.append(f"missing key {k!r}")
    if p:
        return p
    tpl = spec["template"]
    if tpl not in PARAM_KEYS:
        p.append(f"unknown template {tpl!r}")
        return p
    akey = action_key(spec)
    if akey not in ACTIONS:
        p.append(f"unknown variant {akey!r}")
        return p
    if not isinstance(spec["duration"], (int, float)) or spec["duration"] <= 0:
        p.append("duration must be a positive number")
        return p
    dur = float(spec["duration"])
    tag = spec["case_tag"]
    if not tag:
        p.append("missing case tag")
    elif tag not in CASE_TAGS:
        p.append(f"case tag {tag!r} is not one of {CASE_TAGS}")
    plan = [norm(s) for s in spec["plan_text"]]
    if not plan:
        p.append("plan_text is empty")
    if tag and tag not in plan:
        p.append("case tag is not in plan_text")
    strings = spec["strings"]
    if not isinstance(strings, dict):
        p.append("strings must be an object")
        strings = {}
    for k, v in strings.items():
        if norm(v) not in plan:
            p.append(f"string {k!r} = {v!r} is not in the plan's on-screen list (plan_text)")
        else:
            plan_nums = set(NUM_RE.findall(" ".join(plan)))
            for n in NUM_RE.findall(v):
                if n not in plan_nums:  # defensive: cannot happen when the string is in plan_text
                    p.append(f"number {n!r} in {k!r} is not in the plan")
    am_strings, _ = amendment_rules()
    for s_ in plan:
        if s_ in am_strings and s_ not in amendment_allowed(spec) and s_ not in plan_row_text(spec.get("shot", -1)):
            p.append(f"scale label {s_!r} is allowed only in the shots amendment 1 names or where the notes cite "
                     f"{AMENDMENT_CITE!r}")
    fin = spec.get("finish")
    if fin is not None:
        for k in fin:
            if k not in FINISH_KEYS:
                p.append(f"finish: unknown key {k!r}")
        if "picture" in fin and fin["picture"] not in PICTURES:
            p.append(f"finish: picture must be one of {PICTURES}")
        if fin.get("ground") not in GROUNDS:
            p.append(f"finish: ground must be one of {GROUNDS}")
        for k in fin.get("camera", []):
            for kk in k:
                if kk not in CAMERA_KEYS:
                    p.append(f"finish camera: unknown key {kk!r}")
        for ins in fin.get("insets", []):
            for kk in ins:
                if kk not in INSET_KEYS:
                    p.append(f"finish inset: unknown key {kk!r}")
    lay = spec.get("params", {}).get("layout", "centred")
    if lay not in ("centred", "two_column"):
        p.append(f"params.layout must be 'centred' or 'two_column', not {lay!r}")
    for k in spec.get("params", {}):
        if k not in PARAM_KEYS[tpl] | COMMON_PARAMS:
            p.append(f"unknown param {k!r} for {tpl}")
    used: set[str] = set()
    last_t = -1.0
    for i, c in enumerate(spec["cues"]):
        where = f"cue {i}"
        for k in c:
            if k not in CUE_KEYS:
                p.append(f"{where}: unknown key {k!r}")
        for k in ("t", "anchor", "action"):
            if k not in c:
                p.append(f"{where}: missing {k!r}")
        if not all(k in c for k in ("t", "anchor", "action")):
            continue
        if c["action"] not in ACTIONS[akey]:
            p.append(f"{where}: action {c['action']!r} not allowed for {tpl}")
        t = c["t"]
        if not isinstance(t, (int, float)) or t < 0:
            p.append(f"{where}: bad time {t!r}")
            continue
        if t > dur + 1e-9:
            p.append(f"{where}: cue time {t} is beyond the duration {dur}")
        if t + float(c.get("dur", 0)) > dur + 1e-9:
            p.append(f"{where}: cue at {t} with dur {c.get('dur')} runs past the duration {dur}")
        if t < last_t - 1e-9:
            p.append(f"{where}: cue time {t} is earlier than the cue before ({last_t}); cues must be in order")
        last_t = max(last_t, t)
        if cue_keys_used(c) and t > max(dur - DWELL_START, 0.0) + 1e-9:
            p.append(f"{where}: text shown at {t} leaves under {MIN_DWELL_S} s fully visible in a {dur} s shot "
                     f"(latest start {max(dur - DWELL_START, 0.0):.2f}); reveal it earlier")
        for key in cue_keys_used(c):
            if key not in strings:
                p.append(f"{where}: text key {key!r} is not in strings")
            used.add(key)
    for k, v in strings.items():
        if v == tag:
            used.add(k)       # the corner tag (or the card that settles into it) shows this string
    for k in strings:
        if k not in used:
            p.append(f"string {k!r} is never shown by a cue")
    if tag and tag in plan and not any(v == tag for v in strings.values()):
        p.append("the case tag text must be one of the strings (the corner tag)")
    ch = spec.get("chart")
    if ch is not None:
        for k in ch:
            if k not in CHART_KEYS:
                p.append(f"chart: unknown key {k!r}")
        if ch.get("axis_min", None) != 0:
            zl = ch.get("zoomed_label")
            if not zl or zl not in strings:
                p.append("chart axis does not start at zero and has no 'zoomed' label string")
        for b in ch.get("bars", []):
            for k in b:
                if k not in BAR_KEYS:
                    p.append(f"chart bar: unknown key {k!r}")
            if b.get("value", 0) < 0:
                p.append("chart bar with a negative value")
            if "axis_max" in ch and b.get("value", 0) > ch["axis_max"]:
                p.append("chart bar above axis_max")
        if "zoomed_label" in ch and ch.get("axis_min", 0) == 0 and ch["zoomed_label"] not in strings:
            p.append("zoomed_label key not in strings")
    try:
        g = max_gap(spec)
    except (KeyError, TypeError, ValueError):
        g = 0.0
    if g > MAX_STILL_GAP_S + 1e-9:
        p.append(f"pacing: gap of {g:.2f} s between counted changes exceeds {MAX_STILL_GAP_S} s")
    return p


def validate(spec: dict) -> dict:
    pr = problems(spec)
    if pr:
        raise SpecError("; ".join(pr))
    return spec


def load_valid(n: int) -> dict:
    return validate(load(spec_path(n)))


def assert_rendered(spec: dict, rendered: list[str]) -> None:
    """Every string the scene actually put on screen must be a plan string."""
    plan = {norm(s) for s in spec["plan_text"]}
    bad = [r for r in rendered if norm(r) not in plan]
    if bad:
        raise SpecError(f"rendered strings not in the plan's list: {bad}")
