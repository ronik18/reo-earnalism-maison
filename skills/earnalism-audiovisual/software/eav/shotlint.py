"""shotlint: soft `L?` advice on an approved-to-be shot plan, from the faults independent reviewers found again and again
in the first four thakurda paper edits (f01s001-f01s004). Advice only, like `R7?`/`R8?`/`P?`: it never refuses and never
changes a hard rule. Each line is a measurable proxy; the reviewer still looks at the pictures.

  L1  a dissolve belongs between two layers and a layer change needs one (cut on the same layer)
  L2  more layer flips than the scene's length carries (one per 12 s, plus one)
  L3  a subject names something that is lettered (ledger, petition, sign, book, cheque ...) without saying it is plain
  L4  the same camera move three times running, or fewer than three different moves in a scene of eight glides or more
  L5  a visible flame or lamp with no flame sound
  L6  a person word in the subject with no `bible_refs` (a drawn person must be a bible character)
  L7  two neighbouring shots whose subjects share half their content words (a repeated composition)
"""
import re

LETTERED = ("ledger", "ledgers", "petition", "letter", "letters", "sign", "signboard", "newspaper", "label", "inscription",
            "inscribed", "page", "pages", "book", "books", "cheque", "cheques", "document", "documents", "banner", "poster",
            "numerals", "figures", "deed", "deeds", "scroll", "receipt", "receipts")
PLAIN = ("plain", "unlettered", "blank", "unmarked", "ruled", "no lettering", "cloth-bound", "red-lined", "illegible")
FLAME = ("lamp", "lamps", "flame", "flames", "candle", "torch", "bonfire", "wick", "wicks")
NO_FLAME = ("snuffed", "unlit", "dry", "extinguished", "out", "not yet lit", "dark")
PERSON = ("man", "woman", "gentleman", "silhouette", "silhouettes", "dancer", "boy", "girl",
          "people", "crowd", "bearers", "servant")
STOP = frozenset("a an the of in on at to by with and or its his her their one two for from beside near over under as is are "
                 "while then that this it into onto across against upon each every".split())
FLIP_S = 12.0
REPEAT = 0.5
MIN_MOVES = 3
MIN_GLIDES = 8


def _words(t) -> set:
    return {w for w in re.findall(r"[a-z][a-z-]+", str(t).lower()) if w not in STOP and len(w) > 2}


def _has(text, words) -> bool:
    low = " " + re.sub(r"[^a-z -]", " ", str(text).lower()) + " "
    return any(f" {w} " in low for w in words)


def lint(sp) -> list:
    """[(code, message)] for a shot plan (the `shots` of plan-shots' output). Codes end in '?': advice only."""
    shots = sorted(sp.get("shots") or [], key=lambda s: s["start"])
    out = []
    flips = 0
    for i, s in enumerate(shots):
        subj = s.get("subject") or ""
        layer, tr = s.get("layer"), s.get("transition_in")
        if i:
            same = layer == shots[i - 1].get("layer")
            if not same:
                flips += 1
            if not same and tr != "dissolve":
                out.append(("L1?", f"shot {s['n']}: the layer changes ({shots[i - 1].get('layer')} to {layer}) with a {tr}: use a dissolve"))
            if same and tr == "dissolve":
                out.append(("L1?", f"shot {s['n']}: a dissolve inside the {layer} layer: use a cut"))
        if _has(subj, LETTERED) and not _has(subj, PLAIN):
            out.append(("L3?", f"shot {s['n']}: names something that carries letters; say it is plain or unlettered"))
        if _has(subj, FLAME) and not _has(subj, NO_FLAME) and not any("flame" in x or "fire" in x for x in (s.get("sound") or {}).get("sfx") or []):
            out.append(("L5?", f"shot {s['n']}: a visible flame with no flame sound"))
        if _has(subj, PERSON) and not s.get("bible_refs") and s.get("motion") != "none":
            out.append(("L6?", f"shot {s['n']}: a person in the picture but no bible_refs (only bible characters are drawn)"))
        if i and _words(subj) and _words(shots[i - 1].get("subject")):
            a, b = _words(subj), _words(shots[i - 1].get("subject"))
            if len(a & b) / len(a | b) >= REPEAT:
                out.append(("L7?", f"shot {s['n']}: nearly the same picture as shot {shots[i - 1]['n']} (new subject, action or composition?)"))
    secs = sp.get("seconds") or (shots[-1]["end"] if shots else 0.0)
    if flips > secs / FLIP_S + 1:
        out.append(("L2?", f"{flips} layer changes in {secs:.0f} s (more than one per {FLIP_S:g} s plus one): group the layers"))
    gl = [s for s in shots if s.get("motion") == "glide"]
    moves = [(s.get("camera") or {}).get("move") for s in gl]
    for a, b, c, s in zip(moves, moves[1:], moves[2:], gl[2:]):
        if a and a == b == c:
            out.append(("L4?", f"shot {s['n']}: the same camera move ({a}) three shots running"))
    if len(gl) >= MIN_GLIDES and len({m for m in moves if m}) < MIN_MOVES:
        out.append(("L4?", f"only {len({m for m in moves if m})} different camera moves in {len(gl)} glides (at least {MIN_MOVES})"))
    return out
