"""Builder lint of an edit spec against the world bible (lessons 1, 7 and 8 of the Bengali pilot's 14 Dec 2026 batch).

`edit_items(items, bible, pipeline, cast_of)` returns [(code, message)]; every code here is hard (`job edit` refuses):

  S1  a legacy-pipeline item with reference images (`refs`) and no `refs_purpose`: an identity or costume fix ON AN
      EXISTING STILL is text-only (Qwen-Image-Edit-2511 pasted a close-up face anchor whole into 16 of 22 candidates of
      legs 05-08); a ref is allowed only where the item says what it is for. reference-v1 refs are frozen picks
      (refpolicy, L1), so the rule does not apply there.
  S7  costume states: a character of the item's shot whose world-bible entry names `costume_states`
      ([{id, words: [phrase], scenes: [scene id]}]) and whose state covers the item's scene needs every phrase of that
      state in the instruction (round 1 left out Kailas's formal white pagri on the visit day, f01s020-f01s022), unless
      the item's refs place that state's frozen sheet (reference-v1 compose: {"ref": "anchor-<who>-<state id>"}). On
      reference-v1 a character with more than one appearance (appearance, appearance_formal ...) must name its
      costume states.
  S8  the bible's review_list: an instruction that tells the model to keep or add an item the review list forbids
      ("keep his round spectacles" on Kailas, f01s027-5). An item "<thing> on <name>" applies to that character only
      (when the item's cast is known); a clause that removes or negates the thing is no instruction to keep it.

  S9  lexical hazards (lesson 15): the world bible's appearance, description or costume-state text names a word of
      references/lexical-hazards.json ("a bald crown" drew a gold king's crown in 3 of 7 candidates), unless that
      character carries a "lexical_ok" reason (eav/lexlint.py; the instructions themselves are judged by the builder).

`cast_of(key)` is the item's shot cast (bible_refs) or None when the plan has no shot for it. Matching is lower-cased
whole words. No network, no clock.
"""
import re

KEEP = ("keep", "keeps", "kept", "keeping", "add", "adds", "added", "adding", "give", "gives", "retain", "retains",
        "preserve", "preserves", "restore", "restores")
NEGATE = ("no", "not", "without", "remove", "removes", "removed", "removing", "never", "delete", "erase", "erased",
          "drop", "instead", "nor")
MAX_PHRASE_WORDS = 4
_ART = re.compile(r"^(?:a|an|the|any)\s+")
_SCENE = re.compile(r"^(f[0-9]{2}s[0-9]{3})-")


def _norm(text) -> str:
    """Lower-cased words (letters, digits, apostrophes) joined by single spaces."""
    return " ".join(re.sub(r"[^a-z0-9']+", " ", str(text or "").lower().replace("\u2019", "'")).split())


def _has(text_n: str, phrase_n: str) -> bool:
    """`phrase_n` occurs in `text_n` as whole words (both _norm'd)."""
    return bool(phrase_n) and f" {phrase_n} " in f" {text_n} "


def review_items(review_list) -> list:
    """[(phrase, who or None)] of a world bible's review_list (a string or a list of strings)."""
    raw = review_list if isinstance(review_list, list) else [review_list] if isinstance(review_list, str) else []
    out = []
    for text in raw:
        text = re.sub(r"\([^)]*\)", " ", str(text))
        if ":" in text[:160]:
            text = text.split(":", 1)[1]
        for part in text.split(","):
            part = " ".join(part.lower().split())
            who = None
            if " on " in part:
                part, who = part.split(" on ", 1)
            phrase = _ART.sub("", part.strip()).strip()
            if phrase and len(phrase.split()) <= MAX_PHRASE_WORDS:
                out.append((phrase, who))
    return out


def _who_is(who: str, cid: str, char: dict) -> bool:
    words = set(re.findall(r"[a-z]{4,}", (who or "").lower()))
    names = {cid.lower()} | set(re.findall(r"[a-z]{4,}", str(char.get("name") or "").lower()))
    return bool(words & names)


def _clauses(text: str) -> list:
    return [c for c in re.split(r"[.;:]|\bbut\b", str(text or "").lower()) if c.strip()]


def edit_items(items, bible: dict, pipeline=None, cast_of=None) -> list:
    out = []
    chars = (bible or {}).get("characters") or {}
    forbidden = review_items((bible or {}).get("review_list"))
    for it in items or []:
        if not isinstance(it, dict):
            continue
        key, text = str(it.get("key") or "?"), str(it.get("instruction") or "")
        if pipeline != "reference-v1" and it.get("refs") and not str(it.get("refs_purpose") or "").strip():
            out.append(("S1", f"{key}: reference images on an existing still need \"refs_purpose\" (what to take from "
                              "image 2, e.g. \"the face and costume of the man in image 2\"); an identity or costume fix "
                              "of an existing still is text-only, in the bible's words (lesson 1: the edit model pasted "
                              "the anchor whole)"))
        cast = cast_of(key) if cast_of else None
        sheets = {str(r.get("ref"))[len("anchor-"):] for r in it.get("refs") or []
                  if isinstance(r, dict) and str(r.get("ref") or "").startswith("anchor-")}
        m = _SCENE.match(key)
        scene = m.group(1) if m else None
        for cid in cast or []:
            c = chars.get(cid)
            if not isinstance(c, dict):
                continue
            states = c.get("costume_states")
            looks = [k for k in c if k.startswith("appearance") and isinstance(c[k], str)]
            if not states:
                if pipeline == "reference-v1" and len(looks) > 1:
                    out.append(("S7", f"{key}: {cid} has {len(looks)} appearances ({', '.join(looks)}) but the world "
                                      "bible names no costume_states [{id, words, scenes}]: name them, so each scene's "
                                      "instruction carries its state"))
                continue
            for st in states if isinstance(states, list) else []:
                if not isinstance(st, dict) or scene not in (st.get("scenes") or []):
                    continue
                if f"{cid.replace('_', '')}-{st.get('id')}" in sheets:   # the state's own frozen sheet is placed
                    continue
                miss = [w for w in st.get("words") or [] if not _has(_norm(text), _norm(w))]
                if miss:
                    out.append(("S7", f"{key}: {cid} is in costume state {st.get('id')!r} in {scene}; the instruction "
                                      f"leaves out {', '.join(repr(w) for w in miss)}"))
        for clause in _clauses(text):
            cn = _norm(clause)
            if not any(_has(cn, v) for v in KEEP) or any(_has(cn, n) for n in NEGATE):
                continue
            for phrase, who in forbidden:
                if not _has(cn, _norm(phrase)):
                    continue
                if who and cast is not None and not any(_who_is(who, cid, chars.get(cid) or {}) for cid in cast):
                    continue
                out.append(("S8", f"{key}: the instruction keeps or adds {phrase!r}"
                                  + (f" on {who}" if who else "") + ", which the world bible's review_list forbids"))
    from . import lexlint
    out += [("S9", m) for m in lexlint.bible_problems(bible or {})]
    return out
