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
                  "defect_kind", "named_gate", "incidents", "basis"}]: lessons-registry entries in its own shape, one
                  per kind, proposed open; root gives the id and date and, once a real gate ({kind, ref}) catches the
                  kind, marks it gated. A proposal is never a gate: nothing here blocks on one incident
    basis         {kind: {"incidents", "basis", "verified_incidents", "causes": {cause: n}, "scopes": {scope: n},
                  "recurring"}}: what each kind's guard, review line and proposal rest on. A ledger row is a symptom;
                  `basis` is "verified_cause" only when a person recorded the cause of at least one of the kind's live
                  incidents (defects.verify_cause), else "symptom": such a rule says what was seen, not why. `scopes`
                  counts the incidents by where they were seen (anchor, plate, still, clip; rows written before the
                  reviewer map carry none): a kind seen only on reference sheets has not been seen in a film still.
                  `recurring` is true from HARD_AT incidents, the same line a lint rule turns hard at and
                  defects.owed holds at; below it everything about the kind is advice

`playbook()` is the `playbook` block of references/fix-recipes.json (eav.defect-playbook/1): per kind, the preventive
constraint, prompt wording, reference requirement, routing rule, gate (said truthfully), regression fixture, scope and
evidence. `mapping(kind)` joins everything the code holds for one kind: taxonomy entry, gate and whether it is enforced on
a pipeline, guard, review line, lint words, recipe and playbook entry. `playbook_problems()` is [] when every entry names
a kind of the taxonomy, fills every field and names a fixture test that exists (the test suite asserts it).

`rows_of(root, global_root)` merges the title's ledger with a global one (exact duplicates once). `write(root, rules)` writes
<root>/learning/rules.json. No clock, no network; rules.json is rewritten whole (it is derived, not a ledger).
"""
import json
from pathlib import Path

from . import defectmap, defects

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
PLAYBOOK_SCHEMA = "eav.defect-playbook/1"
PLAYBOOK_FIELDS = ("constraint", "prompt", "reference", "routing", "gate", "fixture", "evidence")
SCOPES = defectmap.SCOPES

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
    # taxonomy /2 (15 Dec 2026). composition and style have no clause on purpose: the right framing differs from shot to
    # shot and the style is the title's own pack, so one fixed sentence would be wrong on most shots (their wording
    # rules are in the playbook); mask_leak and heal_patch are faults of an edit's tooling, which no prompt prevents
    "off_canon": ("costume, props, buildings and lights only as the canon and the subject state",
                  "anachronism, modern object, added ornament"),
    "prop_object": ("each object as the subject names it, whole and in its usual form", "extra object, malformed object"),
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
    "off_canon": "compare costume, props, buildings, light sources, age and place with canon.md and the subject, word by "
                 "word; note anything added that neither states",
    "prop_object": "check each object the subject names: present, the stated count and form, nothing extra or malformed",
    "composition": "check the framing the subject asks for: the whole stated subject inside the frame, each fixed thing "
                   "where the subject puts it, nothing stray at an edge",
    "style": "compare line, finish, light, corners and image edges with the title's frozen references and style pack",
    "mask_leak": "compare a masked edit with its source outside the mask: nothing there may differ",
    "heal_patch": "look at every healed region at full size for a blurred, grainy or flat patch",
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
    causes = defects.verified_causes(rows or [])
    rows = [{**r, "_causes": causes.get(defects.row_hash(r)) or []} for r in defects.live(rows or [])
            if r.get("kind") in all_kinds]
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
    basis = _basis(rows, kinds, count)
    registry = [{"id": None, "date": None, "title": f"{k}: learned from {count[k]} recorded defect(s)",
                 "what": REVIEW.get(k) or f"{k} defects recur", "evidence": "learning/defects.jsonl (eav learn)",
                 "covers": [], "gate": None, "status": "open", "defect_kind": k, "named_gate": defects.gate_of(k),
                 "incidents": count[k], "basis": basis[k]["basis"]}
                for k in kinds]
    return {"schema": SCHEMA, "guards": guards, "lint": lint, "review_lines": review, "calibrate": calibrate,
            "registry": registry, "basis": basis}


def _basis(rows: list, kinds: list, count: dict) -> dict:
    """What each kind's rules rest on (see the module doc). `rows` are the live symptom rows, each tagged by `derive`
    with the verified causes recorded for it (`_causes`)."""
    out = {}
    for k in kinds:
        mine = [r for r in rows if r["kind"] == k]
        verified, named, scopes = set(), {}, {}
        for r in mine:
            for c in r.get("_causes") or []:
                verified.add(defects.incident(r))
                named[c["cause"]] = named.get(c["cause"], 0) + 1
            if r.get("scope") in SCOPES:
                scopes.setdefault(r["scope"], set()).add(defects.incident(r))
        out[k] = {"incidents": count[k], "basis": "verified_cause" if verified else "symptom",
                  "verified_incidents": len(verified), "causes": {c: named[c] for c in sorted(named)},
                  "scopes": {s: len(scopes[s]) for s in SCOPES if s in scopes}, "recurring": count[k] >= HARD_AT}
    return out


def playbook() -> dict:
    """{kind: entry} of the playbook block of references/fix-recipes.json ({} when the file has none)."""
    from . import checkline
    block = checkline.recipes().get("playbook")
    if block is None:
        return {}
    if not isinstance(block, dict) or block.get("schema") != PLAYBOOK_SCHEMA or not isinstance(block.get("kinds"), dict):
        raise ValueError(f"{checkline.RECIPES_PATH}: playbook is not an {PLAYBOOK_SCHEMA} block")
    return block["kinds"]


def playbook_problems() -> list:
    """What is wrong with the playbook: [] when every entry names a kind of the taxonomy, fills every field, names known
    scopes and a fixture `tests/<file>.py::<test>` that exists, and a kind whose entry claims a gate has one."""
    out, kinds = [], defects.load()["kinds"]
    software = Path(__file__).resolve().parents[1]
    for k, e in playbook().items():
        if k not in kinds:
            out.append(f"{k}: not a kind of references/defect-kinds.json")
            continue
        if not isinstance(e, dict):
            out.append(f"{k}: an entry is an object")
            continue
        for f in PLAYBOOK_FIELDS:
            if not isinstance(e.get(f), str) or not e[f].strip():
                out.append(f"{k}: {f} is empty")
        if not isinstance(e.get("scope"), list) or not e["scope"] or any(s not in SCOPES for s in e["scope"]):
            out.append(f"{k}: scope is a list of {', '.join(SCOPES)}")
        rel, _, name = str(e.get("fixture") or "").partition("::")
        p = software / rel
        if not (rel and name and p.is_file() and f"def {name}(" in p.read_text(encoding="utf-8")):
            out.append(f"{k}: fixture {e.get('fixture')!r} is not a test that exists")
        said = str(e.get("gate") or "").lower().startswith("no automated gate")
        if said != (kinds[k].get("gate") is None):
            out.append(f"{k}: its gate text and references/defect-kinds.json disagree on whether a gate exists")
        if set(e) - set(PLAYBOOK_FIELDS) - {"scope"}:
            out.append(f"{k}: unknown field(s) {sorted(set(e) - set(PLAYBOOK_FIELDS) - {'scope'})}")
    return out


def mapping(kind: str, pipeline=None) -> dict:
    """Everything the code maps one defect kind to: {"kind", "about", "gate", "gate_name", "enforced_at", "enforced"
    (on `pipeline`), "unenforced_why", "guard", "review", "lint_words", "regenerate" (its recipe actions, then the
    fallback), "playbook" (its entry or None)}. ValueError for a text that names no kind."""
    from . import checkline
    k = kind if kind in defects.kinds() else defects.normalize(kind)
    if k is None:
        raise ValueError(f"defect kind {kind!r} is not one of references/defect-kinds.json's kinds")
    v, doc = defects.load()["kinds"][k], checkline.recipes()
    g = GUARDS.get(k)
    return {"kind": k, "about": v.get("about"), "gate": v.get("gate"), "gate_name": v.get("gate_name"),
            "enforced_at": v.get("enforced_at") or [], "enforced": defects.enforced(k, pipeline),
            "unenforced_why": v.get("unenforced_why") if pipeline in (v.get("unenforced") or []) else None,
            "guard": {"positive": g[0], "negative": g[1]} if g else None, "review": REVIEW.get(k),
            "lint_words": list(KIND_WORDS.get(k) or []),
            "regenerate": list(doc["recipes"].get(k) or []) + [doc["fallback"]], "playbook": playbook().get(k)}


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
