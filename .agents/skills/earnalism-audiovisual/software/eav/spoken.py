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
"""
import hashlib
import json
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
