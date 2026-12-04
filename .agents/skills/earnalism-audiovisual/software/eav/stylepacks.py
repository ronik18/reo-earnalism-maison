"""Style packs: data files under references/style-packs/<id>.json (schema eav.style-pack/1).

A pack is visual anchors, a prompt prefix, pacing and pause rules, voice archetypes, a score palette and classifier
cues. It is data: a new genre is a new file, never code, and nothing here branches on a pack id. A pack carries no
priced key and names no title. This module writes nothing."""
import hashlib
import json
from pathlib import Path

from . import colab_jobs, cue, episodes, expressive, languages, makestate, shotplan

SCHEMA = "eav.style-pack/1"
DIR = Path(__file__).resolve().parents[2] / "references" / "style-packs"
ROUTES = ("vcsl", "ace-step")
PRICED_KEYS = ("candidates", "max_wan_shots_per_scene", "wan_res", "takes", "reserve", "steps", "cap", "usd", "cu",
               "credits")
CONTENT_MIN_TOKENS = 60       # the stills content budget a prefix must leave under T5_ESTIMATE_LIMIT
CHURCH_MODES = ("ionian", "dorian", "phrygian", "lydian", "mixolydian", "aeolian", "locrian")
TEMPO_BPM = (40, 160)
_TOP = ("schema", "id", "version", "label", "classifier", "visual", "pacing", "voices", "score")


def ids(dir=DIR) -> tuple:
    return tuple(sorted(p.stem for p in Path(dir).glob("*.json")))


def _walk_keys(node, path=""):
    if isinstance(node, dict):
        for k, v in node.items():
            yield k, f"{path}.{k}" if path else str(k)
            yield from _walk_keys(v, f"{path}.{k}" if path else str(k))
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from _walk_keys(v, f"{path}[{i}]")


def _num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _strs(node):
    if isinstance(node, str):
        yield node
    elif isinstance(node, dict):
        for v in node.values():
            yield from _strs(v)
    elif isinstance(node, list):
        for v in node:
            yield from _strs(v)


def _is_text(v) -> bool:
    return isinstance(v, str) and bool(v.strip())


def validate(doc, stem) -> list:
    """Every error in one pack document, empty when it is valid. `stem` is the file stem the id must equal."""
    if not isinstance(doc, dict):
        return ["the pack must be a JSON object"]
    errs = []
    if doc.get("schema") != SCHEMA:
        errs.append(f"schema must be {SCHEMA!r}")
    if doc.get("id") != stem:
        errs.append(f"id {doc.get('id')!r} must equal the file stem {stem!r}")
    if not _is_text(doc.get("version")):
        errs.append("version must be a non-empty string")
    if not _is_text(doc.get("label")):
        errs.append("label must be a non-empty string")
    for k in ("classifier", "visual", "pacing", "voices", "score"):
        if not isinstance(doc.get(k), dict):
            errs.append(f"{k} must be an object")
    for key, where in _walk_keys(doc):
        if key in PRICED_KEYS:
            errs.append(f"{where}: a style pack carries no priced key ({key!r}); pricing comes from the quote only")
    if errs and any(not isinstance(doc.get(k), dict) for k in ("classifier", "visual", "pacing", "voices", "score")):
        return errs
    errs += _classifier(doc["classifier"])
    errs += _visual(doc["visual"])
    errs += _pacing(doc["pacing"])
    errs += _voices(doc["voices"])
    errs += _score(doc["score"])
    return errs


def _classifier(c) -> list:
    errs = []
    kinds = c.get("source_kinds")
    if not isinstance(kinds, list) or not kinds or not all(k in makestate.SOURCE_KINDS for k in kinds):
        errs.append(f"classifier.source_kinds must be a non-empty subset of {list(makestate.SOURCE_KINDS)}")
    cues = c.get("cues")
    if not isinstance(cues, dict) or not cues:
        errs.append("classifier.cues must map a language code to a list of cue strings")
    else:
        for lang, words in cues.items():
            if not isinstance(words, list) or not words or not all(_is_text(w) for w in words):
                errs.append(f"classifier.cues.{lang} must be a non-empty list of strings")
    feats = c.get("features")
    if not isinstance(feats, dict) or not feats or not all(_num(v) and v >= 0 for v in feats.values()):
        errs.append("classifier.features must map feature names to non-negative weights")
    return errs


def _visual(v) -> list:
    errs = []
    prefix = v.get("prompt_prefix")
    anchors = v.get("anchors")
    if not _is_text(prefix):
        errs.append("visual.prompt_prefix must be a non-empty string")
    if not isinstance(anchors, dict) or not anchors or not all(_is_text(x) for x in anchors.values()):
        errs.append("visual.anchors must map names to non-empty strings")
    for s in _strs(v):
        low = s.lower()
        for word in colab_jobs.STYLE_CONFLICTS:
            if word in low:
                errs.append(f"visual text {s!r} asks for another look ({word!r}); the one house look applies")
        for word in colab_jobs.negative_words(s):
            errs.append(f"visual text {s!r} uses the negative word {word!r}; describe what is there")
    if _is_text(prefix):
        n = colab_jobs.estimate_t5_tokens(prefix + " " + colab_jobs.HOUSE_STYLE)
        budget = colab_jobs.T5_ESTIMATE_LIMIT - CONTENT_MIN_TOKENS
        if n > budget:
            errs.append(f"visual.prompt_prefix with the house style is {n} tokens; over {budget} "
                        f"(T5_ESTIMATE_LIMIT {colab_jobs.T5_ESTIMATE_LIMIT} minus {CONTENT_MIN_TOKENS} for content)")
    return errs


def _pacing(p) -> list:
    errs = []
    h = p.get("shot_seconds_hint")
    if not (isinstance(h, list) and len(h) == 2 and all(_num(x) for x in h) and 0 < h[0] <= h[1] <= shotplan.GAP_S):
        errs.append(f"pacing.shot_seconds_hint must be [low, high] within (0, {shotplan.GAP_S:g}]")
    tr = p.get("transitions")
    if not isinstance(tr, list) or not tr or not all(t in shotplan.TRANSITIONS for t in tr):
        errs.append(f"pacing.transitions must be a non-empty subset of {list(shotplan.TRANSITIONS)}")
    pa = p.get("pauses")
    if not isinstance(pa, dict) or not pa or not all(_num(x) and x >= 0 for x in pa.values()):
        errs.append("pacing.pauses must map names to non-negative numbers (seconds)")
    return errs


def _voices(v) -> list:
    errs = []
    nar = v.get("narrator")
    if not isinstance(nar, dict):
        errs.append("voices.narrator must map every language code to a list of archetype words")
        nar = {}
    for code in languages.codes():
        a = nar.get(code)
        if not isinstance(a, list) or not a or not all(_is_text(x) for x in a):
            errs.append(f"voices.narrator.{code}: missing or empty; every language in references/languages.json "
                        "needs archetype words")
    roles = v.get("roles")
    if not isinstance(roles, dict) or not roles or not all(
            isinstance(a, list) and a and all(_is_text(x) for x in a) for a in roles.values()):
        errs.append("voices.roles must map a role to a non-empty list of archetype words")
    return errs


def _score(s) -> list:
    errs = []
    pal = s.get("palette")
    if not isinstance(pal, dict):
        errs.append("score.palette must map every mood to its entry")
        pal = {}
    for mood in (expressive.CALM,) + tuple(expressive.NARRATION_MOODS):
        e = pal.get(mood)
        if not isinstance(e, dict):
            errs.append(f"score.palette.{mood}: missing; the palette covers every narration mood")
            continue
        if not _is_text(e.get("instrumentation")):
            errs.append(f"score.palette.{mood}.instrumentation must be a non-empty string")
        t = e.get("tempo_bpm")
        if not (_num(t) and TEMPO_BPM[0] <= t <= TEMPO_BPM[1]):
            errs.append(f"score.palette.{mood}.tempo_bpm must be {TEMPO_BPM[0]}..{TEMPO_BPM[1]}")
        if e.get("mode") not in CHURCH_MODES:
            errs.append(f"score.palette.{mood}.mode must be one of {list(CHURCH_MODES)}")
        if e.get("tonic") not in cue._PC:
            errs.append(f"score.palette.{mood}.tonic must be one of {list(cue._PC)}")
    if not _is_text(s.get("anchor")):
        errs.append("score.anchor must be a non-empty string")
    if s.get("route") not in ROUTES:
        errs.append(f"score.route must be one of {list(ROUTES)}")
    ed = s.get("edges")
    if not isinstance(ed, dict):
        errs.append("score.edges must be an object")
    else:
        r = ed.get("recap_bed_s")
        if not (_num(r) and episodes.RECAP_S[0] <= r <= episodes.RECAP_S[1]):
            errs.append(f"score.edges.recap_bed_s must lie within {list(episodes.RECAP_S)}")
        for k in ("cliffhanger_sting_s", "end_sting_s"):
            if not (_num(ed.get(k)) and ed[k] > 0):
                errs.append(f"score.edges.{k} must be a positive number")
    return errs


def _path(pack_id, dir) -> Path:
    return Path(dir) / f"{pack_id}.json"


def _read(pack_id, dir):
    p = _path(pack_id, dir)
    try:
        doc = json.loads(p.read_text(encoding="utf-8"))
    except OSError as e:
        raise ValueError(f"cannot read the style pack {p} ({e})") from e
    except json.JSONDecodeError as e:
        raise ValueError(f"{p} is not valid JSON ({e})") from e
    return p, doc


def load(pack_id, dir=DIR) -> dict:
    p, doc = _read(pack_id, dir)
    errs = validate(doc, pack_id)
    if errs:
        raise ValueError(f"{p} is not a valid {SCHEMA} style pack: " + "; ".join(errs))
    return doc


def load_all(dir=DIR) -> dict:
    return {i: load(i, dir) for i in ids(dir)}


def sha256(pack_id, dir=DIR) -> str:
    return hashlib.sha256(_path(pack_id, dir).read_bytes()).hexdigest()


def pace_advice(sp: dict, pack: dict) -> list:
    """Soft notes for shots whose length is outside the pack's shot_seconds_hint. Never a refusal."""
    lo, hi = pack["pacing"]["shot_seconds_hint"]
    out = []
    for i, s in enumerate(sorted((sp or {}).get("shots") or [], key=lambda s: s.get("start", 0)), 1):
        a, b = s.get("start"), s.get("end")
        if not (_num(a) and _num(b)):
            continue
        d = b - a
        if d < lo - 1e-9 or d > hi + 1e-9:
            out.append(f"P?: shot {i} runs {d:.1f} s, outside the pack's {lo:g}-{hi:g} s hint "
                       "(advice only, never a refusal)")
    return out
