"""The claims ledger (schema eav.claims/1): every on-screen date, number, quotation and map label of a film traces to a
verbatim cite in the book's own chapter text. The skill never adds a fact the book lacks, and never drops the book's
hedge. `check` only reads; nothing here approves, edits or writes."""
import hashlib
import re
import unicodedata

SCHEMA = "eav.claims/1"
KINDS = ("date", "number", "quote", "label")
HEDGES = ("reported", "reportedly", "claimed", "alleged", "according to", "estimated", "said to", "about", "nearly", "roughly")
_DIGITS = re.compile(r"\d+(?:[.,]\d+)*")
_QUOTED = re.compile(r'"([^"]+)"|“([^”]+)”')
_SENTENCE_END = re.compile(r"[.;!?](?=\s|$)")


def norm(text: str) -> str:
    """NFC and runs of ASCII whitespace (space, tab, line breaks) collapsed to one space, nothing else folded:
    curly quotes, dashes and the no-break space stay what the book wrote (a cite may not drift from the book)."""
    return re.sub(r"[ \t\r\n\f\v]+", " ", unicodedata.normalize("NFC", str(text))).strip()


def onscreen_literals(subject: str) -> list:
    """What a shot subject puts on screen as a fact: digit runs of 3+ characters (commas or dots inside) and double-quoted spans,
    in order of appearance."""
    found = []
    for m in _DIGITS.finditer(subject or ""):
        if len(m.group(0)) >= 3:
            found.append((m.start(), m.group(0)))
    for m in _QUOTED.finditer(subject or ""):
        inner = (m.group(1) or m.group(2) or "").strip()
        if inner:
            found.append((m.start(), inner))
    return [lit for _, lit in sorted(found)]


def _contains(hay: str, needle: str) -> bool:
    """needle in hay on word-ish edges (1971 is not in 19710)."""
    pat = ("(?<!\\w)" if needle[:1].isalnum() else "") + re.escape(needle) + ("(?!\\w)" if needle[-1:].isalnum() else "")
    return re.search(pat, hay) is not None


def _hedges_in(sentence: str) -> list:
    low = sentence.lower()
    return [h for h in HEDGES if re.search(rf"(?<!\w){re.escape(h)}(?!\w)", low)]


def _hedges_near(cite: str, text: str) -> list:
    """The hedges the book wrote in the sentence(s) of the cite that carry `text`."""
    out, start = [], 0
    pieces = []
    for m in _SENTENCE_END.finditer(cite):
        pieces.append(cite[start:m.end()])
        start = m.end()
    pieces.append(cite[start:])
    for piece in pieces:
        if text and text in piece:
            out += [h for h in _hedges_in(piece) if h not in out]
    return out


def _shot_ids(shot_plans) -> dict:
    return {f"{sp.get('scene_id')}-{s.get('n')}": s for sp in shot_plans or [] for s in (sp.get("shots") or [])}


def check(doc: dict, chapter_text: str, shot_plans: list) -> list:
    """One line per problem; empty means pass."""
    out = []
    if not isinstance(doc, dict):
        return ["claims: the ledger is not a JSON object"]
    if doc.get("schema") != SCHEMA:
        out.append(f"claims: schema must be {SCHEMA}")
    src = doc.get("source")
    want = src.get("sha256") if isinstance(src, dict) else None
    have = hashlib.sha256(chapter_text.encode()).hexdigest()
    if not want:
        out.append("claims: source.sha256 is missing (pin the chapter text the cites were taken from)")
    elif want != have:
        out.append(f"claims: source.sha256 {want} differs from the chapter text's {have}; re-pin the source and re-check the cites")
    items = doc.get("claims")
    if not isinstance(items, list):
        out.append("claims: claims must be a list")
        items = []
    shots = _shot_ids(shot_plans)
    chapter = norm(chapter_text)
    seen = set()
    by_shot = {}
    for i, c in enumerate(items):
        if not isinstance(c, dict):
            out.append(f"claim #{i + 1}: not an object")
            continue
        cid = c.get("id")
        label = f"claim {cid}" if isinstance(cid, str) and cid else f"claim #{i + 1}"
        miss = [k for k in ("id", "shot", "kind", "text", "cite") if not isinstance(c.get(k), str) or not c.get(k).strip()]
        if miss:
            out.append(f"{label}: missing or empty {', '.join(miss)}")
        if isinstance(cid, str) and cid:
            if cid in seen:
                out.append(f"{label}: duplicate id")
            seen.add(cid)
        if isinstance(c.get("kind"), str) and c["kind"] not in KINDS:
            out.append(f"{label}: unknown kind {c['kind']!r} (one of {', '.join(KINDS)})")
        shot = c.get("shot")
        if isinstance(shot, str) and shot:
            by_shot.setdefault(shot, []).append(c)
            if shot not in shots:
                out.append(f"{label}: shot {shot} is not a shot of the film's plans")
        hedge = c.get("hedge")
        if hedge is not None and not isinstance(hedge, str):
            out.append(f"{label}: hedge must be a string or null")
            hedge = None
        cite, text = c.get("cite"), c.get("text")
        if not (isinstance(cite, str) and cite.strip() and isinstance(text, str) and text.strip()):
            continue
        cite_n, text_n = norm(cite), norm(text)
        if cite_n not in chapter:
            out.append(f"{label}: cite not found in the chapter")
            continue
        if text_n not in cite_n:
            out.append(f"{label}: text {text!r} does not appear in its cite")
            continue
        book = _hedges_near(cite_n, text_n)
        if hedge:
            if hedge.strip().lower() not in HEDGES:
                out.append(f'{label}: hedge "{hedge}" is not one of the known hedges')
            elif hedge.strip().lower() not in book:
                out.append(f'{label}: hedge "{hedge}" is not in the book\'s own words around the text')
        elif book:
            out.append(f'{label}: drops the book\'s hedge "{book[0]}"')
    for sid, s in sorted(shots.items()):
        mine = by_shot.get(sid, [])
        for lit in onscreen_literals(s.get("subject") or ""):
            if not any(isinstance(c.get("text"), str) and _contains(norm(c["text"]), norm(lit)) for c in mine):
                out.append(f"shot {sid}: on-screen {lit} has no claim")
    return out


def load_plans(film_dir, scene_ids) -> tuple:
    """(plans, problems): the shot plan of each scene as stored, plus one problem line for a plan that is missing,
    unreadable or not (or no longer) approved. A stored plan is still returned when only its approval fails, so its
    on-screen words are still checked."""
    import json
    from . import shotplan   # imported here only: this module stays importable with no film behind it
    plans, problems = [], []
    for sid in scene_ids:
        p = shotplan.paths(film_dir, sid)["plan"]
        try:
            sp = json.loads(p.read_text(encoding="utf-8"))
            if not isinstance(sp, dict) or not isinstance(sp.get("shots"), list):
                raise ValueError("not a shot plan")
        except (OSError, ValueError) as e:   # JSONDecodeError is a ValueError
            problems.append(f"scene {sid}: no usable shot plan at {p} ({type(e).__name__}: {e})")
            continue
        sp.setdefault("scene_id", sid)
        plans.append(sp)
        try:
            shotplan.require_approved(film_dir, sid)
        except (shotplan.NotApproved, OSError, ValueError, KeyError, TypeError) as e:
            problems.append(f"scene {sid}: the shot plan is not an approved, unchanged plan ({e})")
    return plans, problems


def l12_advice(plans, people) -> list:
    """The shot lint's L12? lines (a face or a real person's likeness) for the film's plans, given the ledger's people."""
    from . import shotlint
    return [f"{sp.get('scene_id')}: {code} {msg}" for sp in plans
            for code, msg in shotlint.lint(sp, names=tuple(people or ())) if code == "L12?"]
