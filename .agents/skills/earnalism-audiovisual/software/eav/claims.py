"""The claims ledger (schema eav.claims/1): every on-screen date, number, quotation and map label of a film traces to a
verbatim cite in the book's own chapter text. The skill never adds a fact the book lacks, and never drops the book's
hedge. `check` only reads; nothing here approves, edits or writes."""
import hashlib
import re
import unicodedata

SCHEMA = "eav.claims/1"
MANIFEST_SCHEMA = "eav.series-manifest/1"   # series-scaffold's manifest.json: the chapter texts a ledger may cite
_SHA256 = re.compile(r"[0-9a-f]{64}")
KINDS = ("date", "number", "quote", "label")
HEDGES = ("reported", "reportedly", "claimed", "alleged", "according to", "estimated", "said to", "about", "nearly", "roughly")
_GAP = " \u00a0\u202f\u2009"   # the spaces a grouped number is written with (space, no-break, narrow no-break, thin)
# a grouped number ("5 000", "12 345 678": the later groups exactly three digits) is ONE number; else a plain run of digits
# with dots or commas inside ("3,000", "1.5")
_DIGITS = re.compile(rf"(?<![\d.,])\d{{1,3}}(?:[{_GAP}]\d{{3}}(?!\d))+(?:[.,]\d+)*|\d+(?:[.,]\d+)*")
_QUOTED = re.compile(r'"([^"]+)"|\u201c([^\u201d]+)\u201d')
# a date or ratio written with slashes ("26/11", "26/11/2008", "5,000/10,000", "1.26/11") is ONE literal, never its
# numbers: each part is digits with commas or dots inside (a trailing full stop is not part of it)
_DATE = re.compile(r"(?<![\d/.,])\d+(?:[.,]\d+)*(?:/\d+(?:[.,]\d+)*)+")
_CHAPTER_FILE = re.compile(r"chapters/([0-9]+)\.txt")
# a single-curly-quoted span: the opening mark not after a word character, the closing one not before one, so the
# apostrophe of "don\u2019t" or "India\u2019s" never opens or closes a span (the span may contain such an apostrophe)
_SINGLE = re.compile(r"(?<!\w)\u2018([^\u2018]+?)\u2019(?!\w)")
# a straight-single-quoted span: like _SINGLE (the opening mark not after a word character, the closing one not before one),
# but a straight apostrophe cannot tell a closing mark from one inside a word, so the span runs to the first mark that is
# not followed by a word character ('we don't go' is one span). Lazy and multi-line: it errs on the side of flagging more
_STRAIGHT = re.compile(r"(?<!\w)'(.+?)'(?!\w)", re.S)
_CAPS = re.compile(r"(?<!\w)[A-Z]{3,}(?!\w)")   # an ALL-CAPS label: 3+ ASCII capitals as a whole token (NATO, ISRO)
# a dotted capitals abbreviation: U.S., U.S.A., U.K, M.P. (two or more capitals joined by dots; the last dot is optional)
_DOTTED = re.compile(r"(?<!\w)[A-Z](?:\.[A-Z])+\.?(?!\w)")
_SENTENCE_END = re.compile(r"[.?!][\"\u201d\u2019')\]]*(?=\s|$)")
_OPENERS = "\"\u201c\u2018'(["
_CLOSERS = "\"\u201d\u2019')]\u00bb"
# lowercase abbreviations that look like a word yet never end a sentence (only wholly lowercase words of 3+ letters can)
_LOWER_ABBREVIATIONS = frozenset((
    "retd rtd approx etc vs viz esp incl excl ibid misc resp est ref vol vols dept govt fig figs nos ors anr eds trans "
    "repr appx abbr seq sqq cit ltd pvt bros hrs mins secs yds lbs kms sec para paras sch avg dist distt "
    "vill teh tah asst addl supdt secy insp commr mrs hon capt maj col gen brig cmdr comdr lieut sergt sgt cpl pte "
    "prof sri shri smt kum mohd mohmd jan feb mar apr jun jul aug sep sept oct nov dec tue tues wed thu thur thurs "
    "fri sr jr nr opp regt bde div coy sqn bty hqrs natl intl assn corpn estt deptt").split())
_ROMAN = re.compile(r"m{0,3}(?:cm|cd|d?c{0,3})(?:xc|xl|l?x{0,3})(?:ix|iv|v?i{0,3})")   # ch. xiv. (also "mix": safe side)
_GROUPED = re.compile(rf"\d{{1,3}}(?:[{_GAP},]\d{{3}})+(?:\.\d+)?")


def norm(text: str) -> str:
    """NFC and runs of ASCII whitespace (space, tab, line breaks) collapsed to one space, nothing else folded:
    curly quotes, dashes and the no-break space stay what the book wrote (a cite may not drift from the book)."""
    return re.sub(r"[ \t\r\n\f\v]+", " ", unicodedata.normalize("NFC", str(text))).strip()


def _numbers(text: str) -> list:
    """(start, number) of every number of the text that is not part of a slash date: a date is one literal."""
    dates = [m.span() for m in _DATE.finditer(text)]
    return [(m.start(), m.group(0)) for m in _DIGITS.finditer(text)
            if not any(a <= m.start() < b for a, b in dates)]


def onscreen_literals(subject: str) -> list:
    """What a shot subject puts on screen as a fact, in order of appearance. The safe side: anything that may read as a
    fact on screen is a literal and needs a claim.
    - Every number, of any length (a 1- or 2-digit figure, a shot number or an ordinal's digits too): digits with commas
      or dots inside ("3,000", "1.5", "26.11.08"), a number grouped with spaces, no-break or thin spaces ("5 000") is
      one number. `\\d` matches any script's digits (Bengali digits are digits).
    - A date or ratio written with slashes ("26/11", "26/11/2008", "5,000/10,000", "1.26/11") is ONE literal, not its
      numbers; it is covered only by a claim text holding it as a whole token.
    - A double-quoted span ("..." or \u201c...\u201d) and a single-curly-quoted span (\u2018...\u2019) whose opening mark
      does not follow a word character, whose closing mark is not followed by one, and that holds a space or 2+ letters
      (an apostrophe inside a word, as in don\u2019t or India\u2019s, never opens a span).
    - A straight-single-quoted span ('...'), by the same rules as the curly one: the opening mark does not follow a word
      character, the closing mark is not followed by one, and the span holds a space or 2+ letters. A straight apostrophe
      cannot be told from a closing mark inside a word, so the span ends at the first mark not followed by a word
      character ('don't go' is one span); this errs on the side of flagging more.
    - An ALL-CAPS token of 3+ ASCII capitals (NATO, ISRO), a label; "I" and "TV" are not.
    - A dotted abbreviation of capitals (U.S., U.S.A., U.K, M.P.): two or more capitals joined by dots, with or without
      the last dot, a label covered by a claim text holding it as a whole token."""
    subject = subject or ""
    found = list(_numbers(subject)) + [(m.start(), m.group(0)) for m in _DATE.finditer(subject)]
    for m in _QUOTED.finditer(subject):
        inner = (m.group(1) or m.group(2) or "").strip()
        if inner:
            found.append((m.start(), inner))
    for m in _SINGLE.finditer(subject):
        inner = m.group(1).strip()
        if inner and (re.search(r"\s", inner) or sum(ch.isalpha() for ch in inner) >= 2):
            found.append((m.start(), inner))
    for m in _STRAIGHT.finditer(subject):
        inner = m.group(1).strip()
        if inner and (re.search(r"\s", inner) or sum(ch.isalpha() for ch in inner) >= 2):
            found.append((m.start(), inner))
    found += [(m.start(), m.group(0)) for m in _CAPS.finditer(subject)]
    found += [(m.start(), m.group(0)) for m in _DOTTED.finditer(subject)]
    return [lit for _, lit in sorted(found, key=lambda x: x[0])]


def _canon(num: str) -> str:
    """A number's digit string with its thousands separators (spaces, commas) removed; 1.5 and 1,5 stay as written."""
    return re.sub(rf"[{_GAP},]", "", num) if _GROUPED.fullmatch(num) else num


def _is_number(lit: str) -> bool:
    return _DIGITS.fullmatch(lit) is not None


def _contains(hay: str, needle: str) -> bool:
    """needle in hay as a whole token: a word character, or a digit with its separators (, . /), may not touch an edge
    (1971 is not in 19710, 1,000 is not in 11,000 or 1,000,000, 998 is not in 1998, 26/11 is not in 26/11/2008).
    Case-sensitive: NATO is not in "Nato". A dotted abbreviation (U.S.A.) may not be followed by a word character either."""
    if not needle:
        return False
    head = ("(?<!\\w)" if needle[:1].isalnum() else "") + ("(?<!\\d[.,/])" if needle[:1].isdigit() else "")
    tail = ("(?!\\w)" if needle[-1:].isalnum() else "") + ("(?![.,/]\\d)" if needle[-1:].isdigit() else "")
    if _DOTTED.fullmatch(needle):   # U.S.A. is not in U.S.A.S.: a trailing dot does not end the token by itself
        tail += "(?!\\w)"
    return re.search(head + re.escape(needle) + tail, hay) is not None


def _covers(claim_text: str, lit: str) -> bool:
    """A claim's text covers an on-screen literal: a number by its digit string (so 5 000 is never 3,000; a number inside
    a slash date of the claim text does not count), a slash date, a quoted fragment or an ALL-CAPS label by being
    contained in the claim text as a whole token (case-sensitive)."""
    text = norm(claim_text)
    if _is_number(lit):
        return any(_canon(num) == _canon(lit) for _, num in _numbers(text))
    return _contains(text, norm(lit))


def _hedges_in(sentence: str) -> list:
    low = sentence.lower()
    return sorted((m.start(), h) for h in HEDGES for m in [re.search(rf"(?<!\w){re.escape(h)}(?!\w)", low)] if m)


def _sentence_ends(chapter: str, m) -> bool:
    """Does the terminator match `m` (. ? ! with any closing quotes or brackets) end a sentence? Only when the end of the
    text, a capital letter or an opening quote follows, AND the token right before the terminator is (a) a wholly
    lowercase word of 3+ letters that is not a lowercase abbreviation (retd, etc, approx, ...), (b) a token ending in a
    digit, or (c) a token ending in a closing quote or bracket. Everything else never ends one: a capitalised or ALL-CAPS
    word of any length (Mr, Banerjee, Lieut, NDRF), a dotted or hyphen-joined token (M.P., Lt.-Gen., Gen'l), a single
    letter, a 1-2 letter word, a lowercase roman numeral (xiv) and any ellipsis (..., . . ., \u2026). Over-merging is the
    safe side: it only ever demands more hedges; a blank line (see `_paragraphs`) always ends a sentence."""
    rest = chapter[m.end():].lstrip()
    if rest and not (rest[0].isupper() or rest[0] in _OPENERS):
        return False
    t = re.search(r"(\S+)$", chapter[:m.start()])
    raw = t.group(1) if t else ""      # empty: the terminator stands alone (". . .")
    if not raw or raw[-1] in ".\u2026":
        return False
    if raw[-1] in _CLOSERS or raw[-1].isdigit():
        return True
    tok = re.sub(r"^[^\w]+", "", raw)
    return (len(tok) >= 3 and tok.isalpha() and tok.islower() and tok not in _LOWER_ABBREVIATIONS
            and not _ROMAN.fullmatch(tok))


def _paragraphs(chapter_text: str) -> tuple:
    """(the normalised chapter, the offsets of its blank-line paragraph breaks). The chapter is what `norm` of the whole
    text gives; a blank line always ends a sentence, so its offset is kept."""
    paras = [norm(x) for x in re.split(r"[ \t\f\v\r]*\n(?:[ \t\f\v\r]*\n)+", chapter_text)]
    paras = [x for x in paras if x]
    breaks, at = [], 0
    for x in paras[:-1]:
        at += len(x)
        breaks.append(at)
        at += 1
    return " ".join(paras), breaks


def _book_hedges(chapter: str, cite: str, breaks=()) -> list:
    """The hedges the BOOK wrote in every chapter sentence the cite touches (a trimmed cite cannot shed a hedge): the cite
    is located in the (normalised) chapter and widened to whole sentences; every place it occurs counts."""
    ends = sorted({m.end() for m in _SENTENCE_END.finditer(chapter) if _sentence_ends(chapter, m)} | set(breaks))
    bounds, start = [], 0
    for e in ends:
        bounds.append((start, e))
        start = e
    bounds.append((start, len(chapter)))
    found, pos = {}, chapter.find(cite)
    while pos != -1:
        end = pos + len(cite)
        for lo, hi in bounds:
            if lo < end and hi > pos:
                for at, h in _hedges_in(chapter[lo:hi]):
                    found.setdefault(h, (lo, at))
        pos = chapter.find(cite, pos + 1)
    return [h for h, _ in sorted(found.items(), key=lambda kv: kv[1])]


def _declared(hedge) -> list:
    return [h.strip().lower() for h in (hedge or "").split(",") if h.strip()]


def _on_screen(subject: str, hedge: str) -> bool:
    return re.search(rf"(?<!\w){re.escape(hedge)}(?!\w)", (subject or "").lower()) is not None


def _shot_ids(shot_plans) -> dict:
    return {f"{sp.get('scene_id')}-{s.get('n')}": s for sp in shot_plans or [] for s in (sp.get("shots") or [])}


def check(doc: dict, chapter_text: str, shot_plans: list) -> list:
    """One line per problem; empty means pass."""
    out = []
    if not isinstance(doc, dict):
        return ["claims: the ledger is not a JSON object"]
    if doc.get("schema") != SCHEMA:
        out.append(f"claims: schema must be {SCHEMA}")
    if not isinstance(doc.get("film"), int) or isinstance(doc.get("film"), bool):
        out.append("claims: film must be a whole number")
    ppl = doc.get("people")
    if not isinstance(ppl, list) or not all(isinstance(x, str) for x in ppl):
        out.append("claims: people must be a list of names (strings)")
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
    chapter, breaks = _paragraphs(chapter_text)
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
            out.append(f"{label}: hedge must be a string (hedges separated by commas) or null")
            hedge = None
        cite, text = c.get("cite"), c.get("text")
        if not (isinstance(cite, str) and cite.strip() and isinstance(text, str) and text.strip()):
            continue
        cite_n, text_n = norm(cite), norm(text)
        if cite_n not in chapter:
            out.append(f"{label}: cite not found in the chapter")
            continue
        if not _contains(cite_n, text_n):
            out.append(f"{label}: text {text!r} does not appear in its cite")
            continue
        book, declared = _book_hedges(chapter, cite_n, breaks), _declared(hedge)
        for h in declared:
            if h not in HEDGES:
                out.append(f'{label}: hedge "{h}" is not one of the known hedges')
            elif h not in book:
                out.append(f'{label}: hedge "{h}" is not in the book\'s own words in the sentence(s) of the cite')
        out += [f'{label}: drops the book\'s hedge "{h}"' for h in book if h not in declared]
    for sid, s in sorted(shots.items()):
        mine = by_shot.get(sid, [])
        for lit in onscreen_literals(s.get("subject") or ""):
            cover = [c for c in mine if isinstance(c.get("text"), str) and _covers(c["text"], lit)]
            if not cover:
                out.append(f"shot {sid}: on-screen {lit} has no claim")
                continue
            lost = []
            for c in cover:
                lost += [h for h in _declared(c.get("hedge") if isinstance(c.get("hedge"), str) else None)
                         if not _on_screen(s.get("subject"), h) and h not in lost]
            out += [f'shot {sid}: on-screen {lit} drops the hedge "{h}"' for h in lost]
    return out


def manifest_problems(doc, manifest, film_no) -> list:
    """The series manifest (`series-scaffold`'s manifest.json, schema eav.series-manifest/1) binds the ledger's source to
    the manuscript: film N is chapter N, so the ledger's `source.sha256` must equal the manifest's sha256 of chapter
    `film_no`'s text. One line per problem; empty means bound. A malformed manifest, a film with no (or more than one)
    chapter row and a sha256 that is not 64 lowercase hex digits are problems. So is a hand-typed stub: an empty
    `title` or `source_ref`, a `manuscript_sha256` that is not 64 lowercase hex digits (the scaffold library may record
    null; such a manifest never binds), a row whose `n` is not a whole number, or a row whose `file` is not
    `chapters/<digits>.txt` naming that n (any zero padding). Pure: reads nothing from disk (the release pack re-hashes
    the chapter file itself)."""
    if not isinstance(manifest, dict):
        return ["manifest: the manifest is not a JSON object"]
    out = []
    if manifest.get("schema") != MANIFEST_SCHEMA:
        out.append(f"manifest: schema must be {MANIFEST_SCHEMA}")
    for key in ("title", "source_ref"):
        if not isinstance(manifest.get(key), str) or not manifest[key].strip():
            out.append(f"manifest: {key} must be a non-empty string (series-scaffold writes it)")
    ms = manifest.get("manuscript_sha256")
    if not isinstance(ms, str) or not _SHA256.fullmatch(ms):
        out.append(f"manifest: manuscript_sha256 {ms!r} is not 64 lowercase hex digits; rerun series-scaffold from the "
                   "CLI, which pins the manuscript file's bytes")
    rows = manifest.get("chapters")
    if not isinstance(rows, list):
        return out + ["manifest: chapters must be a list of {n, file, sha256}"]
    if not isinstance(film_no, int) or isinstance(film_no, bool):
        return out + [f"manifest: film must be a whole number, got {film_no!r}"]
    for i, r in enumerate(rows):
        if not isinstance(r, dict) or not isinstance(r.get("sha256"), str) or not _SHA256.fullmatch(r["sha256"]):
            out.append(f"manifest: chapter row #{i + 1} has no sha256 of 64 lowercase hex digits")
        if not isinstance(r, dict):
            continue
        n = r.get("n")
        if not isinstance(n, int) or isinstance(n, bool):
            out.append(f"manifest: chapter row #{i + 1}: n {n!r} is not a whole number")
            continue
        f = _CHAPTER_FILE.fullmatch(r["file"]) if isinstance(r.get("file"), str) else None
        if not f or int(f.group(1)) != n:
            out.append(f"manifest: chapter row #{i + 1}: file {r.get('file')!r} is not chapters/NN.txt of chapter {n}")
    mine = [r for r in rows if isinstance(r, dict) and isinstance(r.get("n"), int) and not isinstance(r.get("n"), bool)
            and r["n"] == film_no]
    if not mine:
        return out + [f"manifest: no chapter {film_no} row, so film {film_no}'s source is not bound to the manuscript"]
    if len(mine) > 1:
        return out + [f"manifest: more than one chapter {film_no} row"]
    src = doc.get("source") if isinstance(doc, dict) and isinstance(doc.get("source"), dict) else {}
    want = mine[0].get("sha256")
    if src.get("sha256") != want:
        out.append(f"manifest: the ledger's source.sha256 {src.get('sha256')!r} is not chapter {film_no}'s text in the "
                   f"manifest ({str(want)[:12]}...); point source.path at {mine[0].get('file')} and pin its sha256")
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
