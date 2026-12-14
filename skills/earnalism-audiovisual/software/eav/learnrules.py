"""`eav learn`: durable rules from the defect ledger (spec 2026-12-14, section 3.5), so no mistake is repeated.

`derive(rows)` turns defect rows (eav/defects.py) into one eav.learned-rules/1 document:

    guards        {kind: {"positive", "negative"}}: fixed instruction clauses for the editing model, one per picture kind
                  seen (GUARDS); `guards_for(rules, kinds)` joins them into the {"positive", "negative"} that
                  refsheets.compose(guards=...) takes
    lint          [{"kind", "words": [action stem], "hits", "level"}]: one rule per (picture kind, action word of the rows'
                  features that is relevant to the kind, KIND_WORDS); `hits` counts distinct incidents (defects.incident:
                  the 3 candidates of one still, and its review and gate rows, are one hit), advice at 1, hard from HARD_AT
                  (2). Sound kinds (pronunciation, pacing, audio) never make a picture rule. Retired rows (defects.live) do
                  not count. shotlint.lint(..., learned=rules["lint"]) matches the words in a reference-v1 shot's subject
                  (codes L101..., `?` while advice)
    review_lines  the lines the still reviewers read with canon.md, one per kind seen, with its count
    calibrate     [{"gate", "proposal"}]: threshold proposals from rows that carry {"threshold": {"gate", "name",
                  "proposed"}}; only a known threshold (TIGHTEN) moved in its stricter direction is proposed, never a
                  looser one, and `eav calibrate` (root) decides
    registry      [{"id": null, "date": null, "title", "what", "evidence", "covers": [], "gate": null, "status": "open",
                  "defect_kind", "named_gate"}]: lessons-registry entries in its own shape, one per kind, proposed open;
                  root gives the id and date and, once a real gate ({kind, ref}) catches the kind, marks it gated

`rows_of(root, global_root)` merges the title's ledger with a global one (exact duplicates once). `write(root, rules)` writes
<root>/learning/rules.json. No clock, no network; rules.json is rewritten whole (it is derived, not a ledger).
"""
import json
from pathlib import Path

from . import defects

SCHEMA = "eav.learned-rules/1"
SOUND_KINDS = ("pronunciation", "pacing", "audio")
# the action words that can bear on a kind; a kind not listed takes any action word of its rows
_BODY = ("pull", "push", "carry", "drag", "climb", "embrace", "hug", "fight")
KIND_WORDS = {"hands": defects.HAND_ACTIONS + _BODY, "fingers": defects.HAND_ACTIONS + _BODY,
              "limbs": defects.HAND_ACTIONS + _BODY + ("walk", "run", "kneel", "dance", "jump", "kick", "ride", "fall", "bow"),
              "gesture": defects.HAND_ACTIONS + _BODY + ("bow", "kneel", "dance", "lean"),
              "floating_part": defects.HAND_ACTIONS + _BODY,
              "legs": ("walk", "run", "kneel", "dance", "jump", "climb", "kick", "ride", "fall", "gallop", "lean"),
              "blood_violence": ("stab", "shoot", "aim", "fight", "strike", "hit", "slap", "bleed", "cut", "chop", "kick",
                                 "fall", "throw"),
              "lettering": ("read", "write", "sign", "print", "paint", "carve", "post", "nail", "hang", "letter")}
# a kind with no KIND_WORDS entry (identity, costume, extra_figure ...) makes no lint rule: a generic verb ("walk") says
# nothing about it; its guard and review line still apply
REL_PATH = Path("learning") / "rules.json"
HARD_AT = 2

# kind -> (positive clause, negative terms) for the editing model; sound kinds have no picture guard
GUARDS = {
    "hands": ("each hand has five fingers and joins its arm at the wrist", "extra fingers, fused fingers, missing hand"),
    "fingers": ("each hand has five separate fingers", "six fingers, fused fingers, extra thumb"),
    "limbs": ("every arm and leg joins its own body, two arms per person", "extra arm, missing limb, detached limb"),
    "legs": ("each standing figure has two legs and two feet on the ground", "extra leg, missing foot, twisted leg"),
    "gesture": ("a calm, natural pose with the hands at rest", "contorted pose, impossible gesture"),
    "extra_figure": ("only the named characters and the stated animals appear", "extra person, extra animal, duplicate figure"),
    "floating_part": ("every object and body part rests on or joins something", "floating hand, floating object, disembodied part"),
    "identity": ("each character matches the anchor's face, age, hair and marks", "different face, changed age, changed features"),
    "costume": ("costume and jewellery exactly as on the character sheet", "changed clothing, wrong jewellery, modern clothing"),
    "hair_edge": ("hair has a clean, solid outline against the background", "fuzzy hair halo, hair dissolving into the background"),
    "face_in_object": ("no faces or figures on coins, windows or fabric", "faces on coins, faces in windows, figures in fabric"),
    "lettering": ("every surface is plain and unlettered", "text, letters, writing, signage, watermark"),
    "blood_violence": ("skin, cloth and floors are clean and unmarked", "blood, red stain, wound"),
    "edge_tear": ("every outline is continuous and sharp", "torn edges, smeared outline, warped background"),
    "ghosting": ("one solid exposure, every figure opaque", "double exposure, translucent figure, ghosted outline"),
}
REVIEW = {
    "hands": "count the fingers of every hand and check each hand joins its arm at the wrist",
    "fingers": "count five separate fingers on every visible hand",
    "limbs": "check every arm and leg joins its own body and no limb is extra or missing",
    "legs": "check each figure's legs and feet: two, joined, on the ground",
    "gesture": "check every pose is possible and the hands rest unless the action needs them",
    "extra_figure": "count the people and animals against the shot's cast and stated animals",
    "floating_part": "look for any part or object joined to nothing",
    "identity": "compare each face with its anchor: face, age, hair and marks",
    "costume": "compare costume and jewellery with the character sheet",
    "hair_edge": "look at the hair outline for halos or fuzz",
    "face_in_object": "look for faces or figures hidden in coins, windows, fabric and wood grain",
    "lettering": "look for any letter, number or sign; every surface must be plain",
    "blood_violence": "look for blood, wounds, red stains on a body or floor and pointed weapons",
    "edge_tear": "look at every outline and the background behind moving parts for tears or smears",
    "ghosting": "look for double exposures and see-through figures",
    "pronunciation": "listen for the book's words said wrongly; check the title's and the global spoken forms",
    "pacing": "check each still holds long enough to read and not so long it drags",
    "audio": "listen for clicks, level jumps and music over the voice",
}
# (gate, threshold) -> (stricter direction, current value): only these can be proposed, and only stricter
def _tighten() -> dict:
    from . import edgegate, identitygate
    out = {("edgegate", "loss_review"): ("up", edgegate.LOSS_REVIEW),
           ("edgegate", "loss_fail"): ("up", edgegate.LOSS_FAIL),
           ("identitygate", "ear_ratio_fail"): ("down", identitygate.THRESHOLDS["ear_ratio_fail"]),
           ("identitygate", "torso_red_fail"): ("down", identitygate.THRESHOLDS["torso_red_fail"])}
    try:
        from . import checkline
        out.update({("checkline", "blood_red_min_area"): ("down", checkline.BLOOD_MIN_AREA),
                    ("checkline", "black_band_min"): ("down", checkline.BAND_MIN),
                    ("checkline", "lettering_min_chars"): ("down", checkline.LETTER_MIN_CHARS)})
    except ImportError:  # pragma: no cover - checkline ships with this module
        pass
    return out


def _order(kind):
    ks = defects.kinds()
    return ks.index(kind) if kind in ks else len(ks)


def derive(rows: list) -> dict:
    """The eav.learned-rules/1 document of these defect rows (see the module doc)."""
    all_kinds = defects.kinds()
    rows = [r for r in defects.live(rows or []) if r.get("kind") in all_kinds]
    kinds = sorted({r["kind"] for r in rows}, key=_order)
    count = {k: len({defects.incident(r) for r in rows if r["kind"] == k}) for k in kinds}
    guards = {k: {"positive": GUARDS[k][0], "negative": GUARDS[k][1]} for k in kinds if k in GUARDS}
    hits = {}
    for r in rows:
        if r["kind"] in SOUND_KINDS:
            continue
        allowed = KIND_WORDS.get(r["kind"])
        for w in dict.fromkeys((r.get("features") or {}).get("action_words") or []):
            if allowed is not None and w in allowed:
                hits.setdefault((r["kind"], str(w)), set()).add(defects.incident(r))
    lint = [{"kind": k, "words": [w], "hits": len(n), "level": "hard" if len(n) >= HARD_AT else "advice"}
            for (k, w), n in sorted(hits.items(), key=lambda kv: (_order(kv[0][0]), kv[0][1]))]
    review = [f"{k} (seen {count[k]}x): {REVIEW[k]}" for k in kinds if k in REVIEW]
    table, best = _tighten(), {}
    for r in rows:
        t = r.get("threshold")
        if not isinstance(t, dict):
            continue
        key = (t.get("gate"), t.get("name"))
        if key not in table or not isinstance(t.get("proposed"), (int, float)) or isinstance(t.get("proposed"), bool):
            continue
        way, now = table[key]
        p = float(t["proposed"])
        if (way == "up" and p > now) or (way == "down" and p < now):
            if key not in best or (way == "up" and p > best[key][0]) or (way == "down" and p < best[key][0]):
                best[key] = (p, now, way)
    calibrate = [{"gate": g, "proposal": f"{n} {now:g} -> {p:g} (stricter, {'raise' if way == 'up' else 'lower'}d from "
                                         f"defect rows; never loosened): eav calibrate decides"}
                 for (g, n), (p, now, way) in sorted(best.items())]
    registry = [{"id": None, "date": None, "title": f"{k}: learned from {count[k]} recorded defect(s)",
                 "what": REVIEW.get(k) or f"{k} defects recur", "evidence": "learning/defects.jsonl (eav learn)",
                 "covers": [], "gate": None, "status": "open", "defect_kind": k, "named_gate": defects.gate_of(k)}
                for k in kinds]
    return {"schema": SCHEMA, "guards": guards, "lint": lint, "review_lines": review, "calibrate": calibrate,
            "registry": registry}


def guards_for(rules: dict, kinds: list | None = None) -> dict:
    """{"positive": str, "negative": str} of the rules' guards (all, or the named kinds; aliases are normalised), in
    taxonomy order: positives joined with "; ", negative terms joined with ", " each once. Empty strings when none."""
    g = (rules or {}).get("guards") or {}
    want = None if kinds is None else {defects.normalize(k) or k for k in kinds}
    pos, neg = [], []
    for k in sorted(g, key=_order):
        if want is not None and k not in want:
            continue
        p, n = str(g[k].get("positive") or "").strip(), str(g[k].get("negative") or "").strip()
        if p and p not in pos:
            pos.append(p)
        for term in (t.strip() for t in n.split(",")):
            if term and term not in neg:
                neg.append(term)
    return {"positive": "; ".join(pos), "negative": ", ".join(neg)}


def rows_of(root, global_root=None) -> list:
    """The title's defect rows and the global root's, exact duplicates once (title rows first). Each row is tagged with
    its `_origin` (the root it came from), so the same key in two titles is two incidents."""
    out, seen = [], set()
    for origin, r in [(str(Path(root)), x) for x in defects.read(root)] + \
            [(str(Path(global_root)), x) for x in (defects.read(global_root) if global_root else [])]:
        line = json.dumps(r, ensure_ascii=False, sort_keys=True)
        if line not in seen:
            seen.add(line)
            out.append({**r, "_origin": r.get("_origin") or origin})
    return out


def path_of(root) -> Path:
    return Path(root) / REL_PATH


def load(root) -> dict | None:
    p = path_of(root)
    if not p.is_file():
        return None
    doc = json.loads(p.read_text(encoding="utf-8"))
    if doc.get("schema") != SCHEMA:
        raise ValueError(f"{p}: not an {SCHEMA} file")
    return doc


def write(root, rules) -> Path:
    if rules.get("schema") != SCHEMA:
        raise ValueError(f"learned rules must be {SCHEMA}")
    p = path_of(root)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(rules, ensure_ascii=False, indent=1, allow_nan=False) + "\n", encoding="utf-8")
    return p
