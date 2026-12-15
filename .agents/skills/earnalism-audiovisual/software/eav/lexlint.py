"""Lexical hazards (lesson 15 of the Bengali pilot's 14 Dec 2026 batch): a prompt word that names an object as well as a body
part or quality is drawn as the object ("a bald crown" drew a gold king's crown in 3 of 7 Qwen-Image-Edit candidates).

The list is references/lexical-hazards.json (`words`: {word, forms, draws, instead, evidence}; `head_words`;
`head_negative`). `text_hits(text)` is [(form, entry)] of the listed forms in a text, as lower-cased whole words.
`spec_problems(kind, spec)` judges a stills, sheets or edit spec's items ("prompt" or "instruction"): a listed word is
refused unless the item carries a non-empty "lexical_ok" reason; an edit item whose instruction names a head word (a
head change) needs every head_negative term in its negative. `bible_problems(bible)` judges each character's
appearance and description texts and its costume-state words (a character's own "lexical_ok" reason exempts it).
`with_head_negative(instruction, negative)` adds the head_negative terms to a negative when the instruction is a head
change (refpipe-compose does this itself). No network, no clock."""
import json
import re
from pathlib import Path

SCHEMA = "eav.lexical-hazards/1"
PATH = Path(__file__).resolve().parents[2] / "references" / "lexical-hazards.json"
TEXT_FIELDS = {"stills": ("prompt",), "sheets": ("prompt",), "edit": ("instruction",)}


def load(path=None) -> dict:
    doc = json.loads(Path(path or PATH).read_text(encoding="utf-8"))
    if doc.get("schema") != SCHEMA:
        raise ValueError(f"{path or PATH}: schema is {doc.get('schema')!r}, not {SCHEMA!r}")
    return doc


def _words(text) -> str:
    return " " + " ".join(re.sub(r"[^a-z0-9']+", " ", str(text or "").lower().replace("’", "'")).split()) + " "


def text_hits(text, doc=None) -> list:
    doc = doc or load()
    t = _words(text)
    return [(f, e) for e in doc["words"] for f in e["forms"] if f" {f} " in t]


def head_change(text, doc=None) -> bool:
    t = _words(text)
    return any(f" {w} " in t for w in (doc or load())["head_words"])


def missing_head_negative(instruction, negative, doc=None) -> list:
    doc = doc or load()
    if not head_change(instruction, doc):
        return []
    have = {_words(t).strip() for t in str(negative or "").split(",")}
    return [t for t in doc["head_negative"] if _words(t).strip() not in have]


def with_head_negative(instruction, negative, doc=None) -> str:
    miss = missing_head_negative(instruction, negative, doc)
    return ", ".join([p for p in [str(negative or "").strip().strip(",")] if p] + miss) if miss else negative


def _say(where, hits) -> str:
    return "; ".join(f"{where} says {f!r}, which can draw {e['draws']}: say \"{e['instead']}\"" for f, e in hits)


def _ok(thing) -> bool:
    return isinstance(thing, dict) and isinstance(thing.get("lexical_ok"), str) and bool(thing["lexical_ok"].strip())


def spec_problems(kind, spec, doc=None) -> list:
    """[message] for a stills, sheets or edit spec; [] for any other kind."""
    if kind not in TEXT_FIELDS or not isinstance(spec, dict):
        return []
    doc = doc or load()
    out = []
    for s in spec.get("items") or []:
        if not isinstance(s, dict):
            continue
        key = s.get("key")
        for field in TEXT_FIELDS[kind]:
            hits = [] if _ok(s) else text_hits(s.get(field), doc)
            if hits:
                out.append(_say(f"{kind} item {key!r} {field}", hits) + " (or give the item a \"lexical_ok\" reason)")
        if kind == "edit":
            miss = missing_head_negative(s.get("instruction"), s.get("negative"), doc)
            if miss:
                out.append(f"edit item {key!r} changes a head but its negative lacks {', '.join(miss)} (lesson 15: "
                           "every head change's negative carries " + ", ".join(doc["head_negative"]) + ")")
    return out


def bible_problems(bible, doc=None) -> list:
    """[message] for the world bible's characters: appearance*, description and costume_states[].words texts."""
    chars = bible.get("characters") if isinstance(bible, dict) else None
    if not isinstance(chars, dict):
        return []
    doc = doc or load()
    out = []
    for cid, c in sorted(chars.items()):
        if not isinstance(c, dict) or _ok(c):
            continue
        texts = [(k, v) for k, v in sorted(c.items()) if isinstance(v, str) and (k.startswith("appearance")
                                                                                 or k == "description")]
        for st in c.get("costume_states") or []:
            if isinstance(st, dict):
                texts += [(f"costume state {st.get('id')!r}", w) for w in st.get("words") or [] if isinstance(w, str)]
        for where, text in texts:
            hits = text_hits(text, doc)
            if hits:
                out.append(_say(f"the bible's {cid} {where}", hits))
    return out
