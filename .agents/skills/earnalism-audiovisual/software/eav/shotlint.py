"""shotlint: soft `L?` advice on an approved-to-be shot plan, from the faults independent reviewers found again and again
in the first four paper edits of one film (scenes 1-4). Advice only, like `R7?`/`R8?`/`P?`: it never refuses and never
changes a hard rule. Each line is a measurable proxy; the reviewer still looks at the pictures.

  L1  a dissolve belongs between two layers and a layer change needs one (cut on the same layer)
  L2  more layer flips than the scene's length carries (one per 12 s, plus one)
  L3  a subject names something that is lettered (ledger, petition, sign, book, cheque ...) without saying it is plain
  L4  the same camera move three times running, or fewer than three different moves in a scene of eight glides or more
  L5  a visible flame or lamp with no flame sound
  L6  a person word in the subject with no `bible_refs` (a drawn person must be a bible character)
  L7  two neighbouring shots whose subjects share half their content words (a repeated composition)
  L8  a negative word in a picture subject (the stills prompt is positive-only: "no", "not", "without", "never")
  L9  a sound bed (ambience, room tone, rain, birdsong) on the shots either side of a shot that lacks it (a flicker)
  L10 a still prompt FLUX draws badly: reflections or mirrors, or a hand put to a face
  L11 the light family flips and flips back inside one layer (morning, midday, afternoon, dusk, night, rain)
  L12 a face or a real person's likeness is requested (a face word, or any whole name token of 4+ letters of a named real person)
  L13 a spoken clause of a shot that has a `depicts` list has no entry naming the visible element that shows it (eav/depicts.py;
      opt-in: nothing is reported for a film in which no shot has `depicts`)
  L14 a flock, swarm, school or crowd of small things (pigeons, birds, fish, bees, coins, lamps) in a still: FLUX draws torn white
      shapes, not birds (Thakurda f01s001, 56 s); draw two or three large ones, or the empty sky they left
  L15 a word that asks for two exposures in one still (translucent, ghostly, superimposed, overlaid, double exposure, fading into,
      dissolving into, see-through): FLUX draws both pictures fused (Thakurda f01s021, 1242 s); a dissolve between two shots is the cut's job
L8-L11 (5 Dec 2026) come from the faults the 24 independent reviews of f01s006-f01s028 raised again and again; see
references/lessons.md.
"""
import re

from . import depicts

LETTERED = ("ledger", "ledgers", "petition", "letter", "letters", "sign", "signboard", "newspaper", "label", "inscription",
            "inscribed", "page", "pages", "book", "books", "cheque", "cheques", "document", "documents", "banner", "poster",
            "numerals", "figures", "deed", "deeds", "scroll", "receipt", "receipts",
            "writing", "handwriting", "handwritten", "scribbles", "script", "map", "maps", "chart", "charts", "calendar")
CROWDS = (r"(?:flock|flocks|swarm|swarms|school|schools|cloud|clouds|crowd|crowds|hundreds|dozens|scatter|scattered|"
          r"many|rows) (?:of )?(?:small |tiny |white )?(?:pigeons?|birds?|doves?|crows?|fish|fishes|bees|insects|moths|sparrows|coins|"
          r"lamps|diyas|petals|leaves)")
TWO_EXPOSURES = ("translucent", "ghostly", "ghost", "superimposed", "overlaid", "overlay", "double exposure", "see-through",
                 "fading into", "dissolving into", "transparent", "semi-transparent", "spectral")
PLAIN = ("plain", "unlettered", "blank", "unmarked", "ruled", "no lettering", "cloth-bound", "red-lined", "illegible")
FLAME = ("lamp", "lamps", "flame", "flames", "candle", "torch", "bonfire", "wick", "wicks")
NO_FLAME = ("snuffed", "unlit", "dry", "extinguished", "out", "not yet lit", "dark")
PERSON = ("man", "woman", "gentleman", "silhouette", "silhouettes", "dancer", "boy", "girl",
          "people", "crowd", "bearers", "servant")
STOP = frozenset("a an the of in on at to by with and or its his her their one two for from beside near over under as is are "
                 "while then that this it into onto across against upon each every".split())
NEGATIVE = ("no", "not", "without", "never", "nobody", "nothing", "none")
BEDS = ("ambience", "room tone", "rain", "birdsong", "lane", "murmur", "hush", "wind")
GARBLE = ("reflection", "reflections", "reflected", "mirror", "mirrors", "mirrored", "glint", "glinting", "glints")
HAND_FACE = re.compile(r"\bhands?\b[^.,;]{0,24}\b(?:to|against|over|covering|at)\b[^.,;]{0,12}\b(?:face|mouth|cheek|cheeks|eyes|lips|chin|nose)\b")
LIGHTS = (("rain", ("rain light", "grey rain", "rain clouds", "grey daylight")),
          ("night", ("night", "lamplight", "oil-lamp", "lamp-lit", "lamplit")),
          ("dusk", ("dusk", "evening", "twilight", "sunset")),
          ("afternoon", ("afternoon",)),
          ("midday", ("midday", "noon", "bright white")),
          ("morning", ("morning", "first light", "dawn", "sunrise")))
FACE_WORDS = ("face", "faces", "portrait", "likeness", "lookalike", "smiling", "frowning", "grimacing", "expression", "eyes",
              "close-up of a man", "close-up of a woman")
MIN_NAME_TOKEN = 4
FLIP_S = 12.0
REPEAT = 0.5
MIN_MOVES = 3
MIN_GLIDES = 8


def _words(t) -> set:
    return {w for w in re.findall(r"[a-z][a-z-]+", str(t).lower()) if w not in STOP and len(w) > 2}


def _has(text, words) -> bool:
    low = " " + re.sub(r"[^a-z -]", " ", str(text).lower()) + " "
    return any(f" {w} " in low for w in words)


def lint(sp, names=()) -> list:
    """[(code, message)] for a shot plan (the `shots` of plan-shots' output). Codes end in '?': advice only.
    `names` is a tuple of real-person names: a subject holding any whole token of 4+ letters of one gets L12."""
    tokens = tuple({t for n in names for t in re.findall(r"[a-z]+", str(n).lower()) if len(t) >= MIN_NAME_TOKEN})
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
    for i, s in enumerate(shots):
        subj = s.get("subject") or ""
        if _has(subj, NEGATIVE):
            out.append(("L8?", f"shot {s['n']}: a negative word in the picture (say what is there, not what is not)"))
        if _has(subj, GARBLE) or HAND_FACE.search(re.sub(r"[^a-z ,.;-]", " ", subj.lower())):
            out.append(("L10?", f"shot {s['n']}: a reflection, mirror or hand to the face: the still will garble it"))
        if re.search(CROWDS, re.sub(r"[^a-z ]", " ", subj.lower())):
            out.append(("L14?", f"shot {s['n']}: a flock, swarm or crowd of small things: FLUX draws torn shapes, not birds or fish; draw two or three large ones, or the empty place they left"))
        if _has(subj, TWO_EXPOSURES):
            out.append(("L15?", f"shot {s['n']}: asks for two exposures in one still (translucent, ghostly, superimposed ...): FLUX fuses both pictures; use a dissolve between two shots"))
        if _has(subj, FACE_WORDS) or _has(subj, tokens):
            out.append(("L12?", f"shot {s['n']}: asks for a face or a real person's likeness (documentary craft draws maps, papers, objects and silhouettes)"))
        if 0 < i < len(shots) - 1:
            def bed(x):
                return {b for sf in (x.get("sound") or {}).get("sfx") or [] for b in BEDS if b in sf.lower()}
            lost = bed(shots[i - 1]) & bed(shots[i + 1]) - bed(s)
            if lost:
                out.append(("L9?", f"shot {s['n']}: the {'/'.join(sorted(lost))} bed runs either side of it but not on it (a flicker)"))
    fam = []
    for s in shots:
        low = (s.get("subject") or "").lower()
        fam.append(next((name for name, ws in LIGHTS if any(w in low for w in ws)), None))
    for i in range(1, len(shots) - 1):
        a, b, c = fam[i - 1], fam[i], fam[i + 1]
        if a and c and b and a == c != b and shots[i - 1].get("layer") == shots[i].get("layer") == shots[i + 1].get("layer"):
            out.append(("L11?", f"shot {shots[i]['n']}: the light goes {a}, {b}, {a} inside one layer (one light family per run)"))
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
    out += depicts.advice(sp)   # L13?: opt-in, only where a shot has a `depicts` list; never raises
    return out
