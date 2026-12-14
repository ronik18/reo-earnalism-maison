"""Spoken forms: what the narrator says where it differs from the book's spelling, without touching the book.

A title may keep `<root>/specs/spoken-forms.json` (schema eav.spoken-forms/1):

    {"schema": "eav.spoken-forms/1",
     "forms": [{"scene": "f01s002", "take_id": "f01s002-t01", "book": "তৈল", "spoken": "তৈলো",
                "why": "owner 12 Dec 2026 item 8b: pronounce তৈল as তৈলো"},
               {"scene": "f01s001", "take_id": "f01s001-t01", "book": "জমিদারের এককালে",
                "spoken": "জমিদারেরা এককালে", "caption": "জমিদারেরা এককালে", "why": "..."}]}

`book` is text of the tagged script's words (the book's exact text, which the exact-text checks still hold), `spoken`
replaces it only in the text sent to ElevenLabs (`eleven reserve --spoken-forms`, `eleven spoken`), so a respelling
for pronunciation costs no word change in the record. `caption`, when given, replaces `book` in that scene's
subtitles and burned captions (film), so captions follow a reading the owner chose; without it the captions keep the
book's text. Every replacement is whole-word (no Bengali letter or sign, and no word character, on either side) and
outside [audio tags]; a form whose `book` text is not found where it applies is an error, never skipped silently.

Global forms (spec 2026-12-14 section 3.5): an owner-corrected pronunciation becomes a rule for every later title in that
language, in `references/spoken-forms-<lang>.json` (schema eav.spoken-forms-global/1):

    {"schema": "eav.spoken-forms-global/1", "lang": "bn",
     "forms": [{"book": "তৈল", "spoken": "তৈলো", "source": "owner corrected: ...", "date": "2026-12-12"}]}

`load_global(lang)` reads a list; `scan(script, lang)` names the book words of a script (whole words, outside tags) that have
a global form; `with_global(forms, lang, scripts)` is the title's forms followed by the global forms each take's script
holds (scene, take_id, book, spoken, why, "global": true), skipping only a global form whose word a title form of that same
take already covers (the title form wins for that word alone); without scripts each global form comes once with take_id
and scene "*". `for_take_with_global(doc, take_id, script, lang)` is the forms one take's `apply` takes.
`promote(lang, book, spoken, source, root=, take_id=)` appends a form once, dated by the owner's approval, and refuses
(ValueError):
  - a conflicting spoken form for the same book (the earlier owner decision stands until a person edits the list);
  - a book with a word of the list's `ambiguous` list, or a word built on one (কোনদিন, কখনও ...): words whose sense
    depends on context, such as কোন "which" against কোনো "some/any" and কখন "when" against কখনো "ever", stay per-take
    forms; root extends the list;
  - a pair the list's `two_words` names (কাল/কালো, বল/বলো, কর/করো ...: both spellings are words of their own), unless
    the approval names that pair (two_words_approved);
  - a form that is not a pronunciation of the same word: for Bengali, the spoken text is the book's letters (spaces, ZWNJ
    and ZWJ aside) with at most an o-kar or a hasanta after a bare consonant, so a reading that changes or adds a word
    (জমিদারের এককালে -> জমিদারেরা এককালে, হয় নি? -> হয়নি তো?) stays per-take; other languages promote nothing yet;
  - a form the owner did not approve for that take of that title (`approved_form`: only <root>/maison/narration-only-
    approval.json, for the title its edition_slug names; a structured `takes` list naming the take's spoken forms, or else
    the title's own spoken-forms row with `approved_at` and the approval entry of that day naming the take).
`validate_global` holds the list itself to the ambiguous, two-words and (Bengali) pronunciation-only rules. The list is only ever
appended to.
"""
import hashlib
import json
import os
import re
from pathlib import Path

from .take import TAG

SCHEMA = "eav.spoken-forms/1"
FILE = Path("specs") / "spoken-forms.json"
_FIELDS = ("scene", "take_id", "book", "spoken")
_SCENE = re.compile(r"[a-z0-9-]+")
_LETTER = r"\wঀ-৿‌‍"


def _pattern(book: str):
    return re.compile(rf"(?<![{_LETTER}]){re.escape(book)}(?![{_LETTER}])")


def validate(doc: dict, where="spoken forms") -> list:
    """The forms of a eav.spoken-forms/1 document, checked; ValueError names the first problem."""
    if not isinstance(doc, dict) or doc.get("schema") != SCHEMA:
        raise ValueError(f"{where}: not an {SCHEMA} document")
    forms = doc.get("forms")
    if not isinstance(forms, list) or not forms:
        raise ValueError(f"{where}: no forms")
    seen = set()
    for i, f in enumerate(forms):
        if not isinstance(f, dict):
            raise ValueError(f"{where}: form {i} is not an object")
        for k in _FIELDS:
            if not isinstance(f.get(k), str) or not f[k].strip():
                raise ValueError(f"{where}: form {i} has no {k}")
        if not _SCENE.fullmatch(f["scene"]) or not f["take_id"].startswith(f["scene"] + "-"):
            raise ValueError(f"{where}: form {i}: take {f['take_id']!r} is not a take of scene {f['scene']!r}")
        if not isinstance(f.get("why"), str) or not f["why"].strip():
            raise ValueError(f"{where}: form {i} has no why (whose decision, which feedback)")
        if "caption" in f and (not isinstance(f["caption"], str) or not f["caption"].strip()):
            raise ValueError(f"{where}: form {i}: caption must be non-empty text when given")
        for k in ("book", "spoken", "caption"):
            if k in f and TAG.search(f[k]):
                raise ValueError(f"{where}: form {i}: {k} holds an [audio tag]; tags stay in the tagged script")
        if f["book"] == f["spoken"] and f.get("caption", f["book"]) == f["book"]:
            raise ValueError(f"{where}: form {i} changes nothing")
        key = (f["take_id"], f["book"])
        if key in seen:
            raise ValueError(f"{where}: form {i} repeats {f['book']!r} for take {f['take_id']}")
        seen.add(key)
    return forms


def load(path) -> dict | None:
    """The validated document at `path`, or None when there is no file."""
    p = Path(path)
    if not p.is_file():
        return None
    doc = json.loads(p.read_text(encoding="utf-8"))
    validate(doc, str(p))
    return doc


def load_root(root) -> dict | None:
    return load(Path(root) / FILE)


def for_take(doc, take_id: str) -> list:
    return [f for f in (doc or {}).get("forms") or [] if f["take_id"] == take_id]


def forms_sha256(forms: list) -> str:
    blob = json.dumps([{k: f[k] for k in ("take_id", "book", "spoken")} for f in forms],
                      ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def _replace(text: str, book: str, new: str) -> tuple:
    """(text with every whole-word `book` outside [tags] replaced by `new`, count)."""
    rx, n, out = _pattern(book), 0, []
    for i, part in enumerate(TAG.split(text)):
        if i % 2 == 0:
            part, k = rx.subn(new, part)
            n += k
        out.append(part)
    return "".join(out), n


def apply(script: str, forms: list, take_id: str = "") -> str:
    """The text sent to ElevenLabs: the tagged script with each form's `book` replaced by `spoken`."""
    for f in forms:
        script, n = _replace(script, f["book"], f["spoken"])
        if not n:
            raise ValueError(f"spoken form {f['book']!r} -> {f['spoken']!r} of take {take_id or f['take_id']}: "
                             "the book text is not in the tagged script (outside tags, whole words)")
    return script


def caption_units(units: list, doc, voiced=None) -> list:
    """`units` ({unit_key, text}, keys "<scene>-NNN") with every form that has a `caption` applied to the units of
    its scene. With `voiced` (a set of (take_id, book, spoken) the current narration takes were generated with), only
    a form the voice says is applied: until its take is voiced and imported the captions keep the book's text. A
    captioned form whose book text is in none of its scene's units raises (a stale form); with no form to apply the
    same list comes back."""
    forms = [f for f in (doc or {}).get("forms") or [] if "caption" in f
             and (voiced is None or (f["take_id"], f["book"], f["spoken"]) in voiced)]
    if not forms:
        return units
    out = [dict(u) for u in units]
    for f in forms:
        hits = 0
        for u in out:
            if u["unit_key"].startswith(f["scene"] + "-"):
                u["text"], n = _replace(u["text"], f["book"], f["caption"])
                hits += n
        if not hits:
            raise ValueError(f"spoken form caption {f['book']!r} -> {f['caption']!r}: no caption text of scene "
                             f"{f['scene']} holds it (whole words)")
    return out


# ------------------------------------------------------------------------------------------------ global forms
GLOBAL_SCHEMA = "eav.spoken-forms-global/1"
GLOBAL_DIR = Path(__file__).resolve().parents[2] / "references"
_LANG = re.compile(r"[a-z]{2,3}")
APPROVAL_PREFIX = "earnalism.narration-only-approval"
_TAKE_RUN = re.compile(r"(?<![\w-])([a-z0-9]+)-(t\d+(?:/t\d+)+)(?![\w])")
_BN_CONSONANT = re.compile(r"[\u0995-\u09B9\u09CE\u09DC\u09DD\u09DF]")
_BN_SIGN = re.compile(r"[\u0981-\u0983\u09BC\u09BE-\u09CD\u09D7]")
_BN_O_KAR, _BN_HASANTA = "\u09CB", "\u09CD"
_JOINERS = re.compile(r"[\s\u200c\u200d]+")


def _bn_said_alike(book: str, spoken_: str) -> bool:
    """True when `spoken_` is `book` (spaces, ZWNJ and ZWJ aside) with at most an o-kar or a hasanta added after a bare
    consonant: the same word, spelt as it is said."""
    b, s = _JOINERS.sub("", book), _JOINERS.sub("", spoken_)
    rx = []
    for i, c in enumerate(b):
        nxt = b[i + 1] if i + 1 < len(b) else ""
        bare = _BN_CONSONANT.fullmatch(c) and not _BN_SIGN.fullmatch(nxt or " ")
        rx.append(re.escape(c) + (f"(?:{_BN_O_KAR}|{_BN_HASANTA})?" if bare else ""))
    return bool(b) and re.fullmatch("".join(rx), s) is not None


def pronunciation_only(lang: str, book: str, spoken_: str) -> bool:
    """Whether a form changes pronunciation only (see the module doc); False for a language with no such check yet."""
    return lang == "bn" and book != spoken_ and _bn_said_alike(book, spoken_)


def ambiguous(doc: dict) -> set:
    return {w for w in doc.get("ambiguous") or [] if isinstance(w, str)}


def _ambiguous_word(book: str, words: set):
    """The first word of `book` that is, or is built on, an ambiguous word (কোন, কোনদিন, কখনও ...), else None."""
    for w in _JOINERS.split(book):
        bare = w.strip("?!.,;:।")
        if any(bare.startswith(a) for a in words if a):
            return w
    return None


def two_words(doc: dict) -> list:
    """The list's `two_words` pairs [[a, b], ...]: both spellings are ordinary words of their own (কাল 'time' / কালো
    'black'), so a form from one to the other changes the word heard."""
    return [tuple(x) for x in doc.get("two_words") or [] if isinstance(x, list) and len(x) == 2
            and all(isinstance(y, str) and y for y in x)]


def _two_word_pair(book: str, spoken_: str, pairs) -> tuple | None:
    """The pair of `pairs` a form turns one word of into the other (either way round), else None."""
    bw, sw = set(_JOINERS.split(book)), set(_JOINERS.split(spoken_))
    bw.add(_JOINERS.sub("", book))
    sw.add(_JOINERS.sub("", spoken_))
    bw, sw = {w.strip("?!.,;:।") for w in bw}, {w.strip("?!.,;:।") for w in sw}
    return next(((a, b) for a, b in pairs if (a in bw and b in sw) or (b in bw and a in sw)), None)


_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


def global_path(lang: str) -> Path:
    if not isinstance(lang, str) or not _LANG.fullmatch(lang):
        raise ValueError(f"language {lang!r}: a two- or three-letter code")
    return Path(GLOBAL_DIR) / f"spoken-forms-{lang}.json"


def validate_global(doc: dict, where="global spoken forms") -> list:
    """The forms of a eav.spoken-forms-global/1 document, checked; ValueError names the first problem."""
    if not isinstance(doc, dict) or doc.get("schema") != GLOBAL_SCHEMA or not isinstance(doc.get("lang"), str):
        raise ValueError(f"{where}: not an {GLOBAL_SCHEMA} document with a lang")
    forms = doc.get("forms")
    if not isinstance(forms, list):
        raise ValueError(f"{where}: forms is a list")
    if not isinstance(doc.get("ambiguous", []), list):
        raise ValueError(f"{where}: ambiguous is a list of words")
    if not isinstance(doc.get("two_words", []), list):
        raise ValueError(f"{where}: two_words is a list of [word, word] pairs")
    amb = ambiguous(doc)
    pairs = two_words(doc)
    seen = {}
    for i, f in enumerate(forms):
        if not isinstance(f, dict):
            raise ValueError(f"{where}: form {i} is not an object")
        for k in ("book", "spoken", "source", "date"):
            if not isinstance(f.get(k), str) or not f[k].strip():
                raise ValueError(f"{where}: form {i} has no {k}")
        if not _DATE.fullmatch(f["date"]):
            raise ValueError(f"{where}: form {i}: date {f['date']!r} is not YYYY-MM-DD")
        if f["book"] == f["spoken"]:
            raise ValueError(f"{where}: form {i} changes nothing")
        for k in ("book", "spoken"):
            if TAG.search(f[k]):
                raise ValueError(f"{where}: form {i}: {k} holds an [audio tag]")
        if f["book"] in seen:
            raise ValueError(f"{where}: form {i} repeats {f['book']!r} (form {seen[f['book']]})")
        seen[f["book"]] = i
        w = _ambiguous_word(f["book"], amb)
        if w is not None:
            raise ValueError(f"{where}: form {i}: {w!r} is on the ambiguous list (its sense depends on context): per-take only")
        pair = _two_word_pair(f["book"], f["spoken"], pairs)
        if pair is not None and f.get("two_words_approved") is not True:
            raise ValueError(f"{where}: form {i}: {pair[0]!r} and {pair[1]!r} are two words; only an approval naming the "
                             "pair (two_words_approved) lets it in")
        if doc["lang"] == "bn" and not _bn_said_alike(f["book"], f["spoken"]):
            raise ValueError(f"{where}: form {i}: {f['book']!r} -> {f['spoken']!r} is not the same word said as written "
                             "(a reading that changes a word stays per-take)")
    return forms


def _load_global_doc(lang: str) -> dict:
    p = global_path(lang)
    if not p.is_file():
        raise ValueError(f"no global spoken-forms list for {lang!r} ({p})")
    doc = json.loads(p.read_text(encoding="utf-8"))
    validate_global(doc, str(p))
    if doc["lang"] != lang:
        raise ValueError(f"{p}: lang is {doc['lang']!r}, not {lang!r}")
    return doc


def load_global(lang: str) -> list:
    """The global forms of a language ([] when it has none yet, or no list at all)."""
    if not global_path(lang).is_file():
        return []
    return list(_load_global_doc(lang)["forms"])


def _scene_of(take_id: str) -> str:
    return take_id.rsplit("-", 1)[0] if "-" in take_id else take_id


def _covers(a: str, b: str) -> bool:
    """Whether two book texts touch the same word (one holds the other whole-word): then the title form wins."""
    return bool(_pattern(a).search(b) or _pattern(b).search(a))


def with_global(forms: list, lang: str, scripts: dict | None = None) -> list:
    """The title's forms, then the global forms, each a full form (scene, take_id, book, spoken, why, source, "global": true).
    scripts {take_id: tagged script}: a global form comes once for each take whose script holds its book (`scan`), unless a
    title form of that take covers the same word (the title form wins there, and only there). Without scripts each global
    form comes once with take_id and scene "*" (for a listing or forms_sha256; `apply` wants per-take forms)."""
    title = list(forms or [])
    glob = load_global(lang)

    def row(g, take):
        return {"scene": "*" if take == "*" else _scene_of(take), "take_id": take, "book": g["book"], "spoken": g["spoken"],
                "why": f"global {lang} spoken form: {g['source']}", "source": g["source"], "global": True}
    if scripts is None:
        return title + [row(g, "*") for g in glob]
    out = []
    for take, script in scripts.items():
        found = set(scan(script, lang))
        mine = [f["book"] for f in title if f.get("take_id") == take]
        out += [row(g, take) for g in glob if g["book"] in found and not any(_covers(g["book"], b) for b in mine)]
    return title + out


def for_take_with_global(doc, take_id: str, script: str, lang: str) -> list:
    """The forms `apply` takes for one take: its title forms, then the global forms its script holds that no title form of
    the take covers."""
    return with_global(for_take(doc, take_id), lang, {take_id: script})


def scan(script: str, lang: str) -> list:
    """The book texts of the global list found in the script (whole words, outside [audio tags]), by first appearance."""
    parts = [p for i, p in enumerate(TAG.split(script or "")) if i % 2 == 0]
    found = []
    for g in load_global(lang):
        rx = _pattern(g["book"])
        at = [m.start() + sum(len(x) for x in parts[:k]) for k, part in enumerate(parts) for m in [rx.search(part)] if m]
        if at:
            found.append((min(at), g["book"]))
    return [b for _, b in sorted(found)]


APPROVAL_REL = Path("maison") / "narration-only-approval.json"   # the one approval file a title root has


def _title_of(root: Path):
    try:
        slug = json.loads((root / "record.json").read_text(encoding="utf-8")).get("title_slug")
    except (OSError, ValueError, AttributeError):
        return None
    return slug if isinstance(slug, str) and slug else None


def _entries(doc: dict) -> list:
    """The approval entries of an approval document: the current one (without `history`), then its history entries,
    each with the document's edition_slug unless it names its own."""
    top = {k: v for k, v in doc.items() if k != "history"}
    hist = [h for h in doc.get("history") or [] if isinstance(h, dict)]
    return [top] + [{"edition_slug": doc.get("edition_slug"), **h} for h in hist]


def approved_form(root, take_id: str, book: str, spoken_: str):
    """The owner's approval of one take's form, from the title root's own files, or None.

    Only <root>/maison/narration-only-approval.json counts (schema earnalism.narration-only-approval.*), and only for the
    title it names (edition_slug == record.json title_slug). An entry approves the form when
      - structured: its `takes` list holds {"take_id": take_id, "spoken_forms": [{"book": book, "spoken": spoken_}, ...]}
        (a pair of two words also needs "two_words_approved": true there); or, when the file has no structured list,
      - the title's own specs/spoken-forms.json has the exact (take_id, book, spoken) row carrying "approved_at":
        YYYY-MM-DD, and the entry dated exactly that day names the take in its `narration_approval` (scope or quote;
        "f01s002-t01/t02" names both), never a mention elsewhere in the entry.
    Returns {"date": the approval entry's date, "two_words_approved": bool, "how": "takes" | "spoken-forms"}."""
    root = Path(root)
    title = _title_of(root)
    try:
        doc = json.loads((root / APPROVAL_REL).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not title or not isinstance(doc, dict) or not str(doc.get("schema") or "").startswith(APPROVAL_PREFIX):
        return None
    entries = [e for e in _entries(doc) if e.get("edition_slug") == title and _DATE.fullmatch(str(e.get("at") or "")[:10])]
    structured = any(isinstance(e.get("takes"), list) for e in _entries(doc))
    if structured:
        for e in entries:
            for tk in e.get("takes") or []:
                if not isinstance(tk, dict) or tk.get("take_id") != take_id:
                    continue
                for f in tk.get("spoken_forms") or []:
                    if isinstance(f, dict) and f.get("book") == book and f.get("spoken") == spoken_:
                        return {"date": str(e["at"])[:10], "two_words_approved": f.get("two_words_approved") is True,
                                "how": "takes"}
        return None
    title_forms = load_root(root)
    row = next((f for f in (title_forms or {}).get("forms") or []
                if f.get("take_id") == take_id and f.get("book") == book and f.get("spoken") == spoken_), None)
    day = (row or {}).get("approved_at")
    if not isinstance(day, str) or not _DATE.fullmatch(day):
        return None
    rx = re.compile(r"(?<![\w-])" + re.escape(take_id) + r"(?![\w])")
    for e in entries:
        if str(e["at"])[:10] != day or not isinstance(e.get("narration_approval"), dict):
            continue
        text = json.dumps(e["narration_approval"], ensure_ascii=False)
        text = _TAKE_RUN.sub(lambda m: " ".join(f"{m.group(1)}-{x}" for x in m.group(2).split("/")), text)
        if rx.search(text):
            return {"date": day, "two_words_approved": False, "how": "spoken-forms"}
    return None


def promote(lang: str, book: str, spoken: str, source: str, *, root, take_id: str) -> bool:
    """Append {book, spoken, source, date, take_id, title} to the language's global list. The owner's approval of this
    take's form is read from the title root's own approval file (`approved_form`), and the date is that approval's, never
    the caller's. False when the same form is there already; ValueError (nothing written) for a form the owner did not
    approve, a conflicting spoken form of the same book (the earlier owner decision stands until a person edits it), an
    ambiguous word or one built on it, a pair of two words the approval does not name, a form that is not pronunciation
    only, or an invalid form. The file is appended to, never reordered."""
    import fcntl
    p = global_path(lang)
    book, spoken = str(book or "").strip(), str(spoken or "").strip()
    if not p.is_file():
        raise ValueError(f"no global spoken-forms list for {lang!r} ({p}): root creates it ({GLOBAL_SCHEMA}) first")
    if not pronunciation_only(lang, book, spoken):
        raise ValueError(f"{book!r} -> {spoken!r} ({lang}): not a pronunciation of the same word (or no "
                         "pronunciation check for this language yet): it stays a per-take form")
    ok = approved_form(root, str(take_id or ""), book, spoken) if take_id else None
    if ok is None:
        raise ValueError(f"take {take_id or '(none)'} of {root}: {root}/{APPROVAL_REL} does not approve {book!r} -> "
                         f"{spoken!r} for this title: a form the owner did not approve never becomes global")
    row = {"book": book, "spoken": spoken, "source": str(source or "").strip(), "date": ok["date"],
           "take_id": str(take_id), "title": _title_of(Path(root))}
    if ok["two_words_approved"]:
        row["two_words_approved"] = True
    with open(p, "r+", encoding="utf-8") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        doc = json.loads(fh.read())
        validate_global(doc, str(p))
        if doc["lang"] != lang:
            raise ValueError(f"{p}: lang is {doc['lang']!r}, not {lang!r}")
        w = _ambiguous_word(row["book"], ambiguous(doc))
        if w is not None:
            raise ValueError(f"{w!r} is on, or built on a word of, the {lang} ambiguous list (its sense depends on "
                             "context): it stays per-take")
        pair = _two_word_pair(book, spoken, two_words(doc))
        if pair is not None and not ok["two_words_approved"]:
            raise ValueError(f"{pair[0]!r} and {pair[1]!r} are two words: only an approval naming the pair "
                             "(two_words_approved) promotes it")
        old = next((f for f in doc["forms"] if f["book"] == row["book"]), None)
        if old is not None:
            if old["spoken"] == row["spoken"]:
                return False
            raise ValueError(f"global {lang} form {row['book']!r} is spoken {old['spoken']!r} ({old['source']}); "
                             f"{row['spoken']!r} conflicts: a person edits the list to change an owner decision")
        doc["forms"].append(row)
        validate_global(doc, str(p))
        fh.seek(0)
        fh.write(json.dumps(doc, ensure_ascii=False, indent=1) + "\n")
        fh.truncate()
        fh.flush()
        os.fsync(fh.fileno())
    return True
