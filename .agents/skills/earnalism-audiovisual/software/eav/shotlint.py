"""shotlint: soft `L?` advice on an approved-to-be shot plan, from the faults independent reviewers found again and again
in the first four paper edits of one film (scenes 1-4). A code that ends in `?` is advice only, like `R7?`/`R8?`/`P?`: it never refuses
and never changes a hard rule. On reference-v1 the codes without a `?` (V2, V3, V4, a hard learned rule) are refused by
`plan-shots --approve`, which reads this list. Each line is a measurable proxy; the reviewer still looks at the pictures.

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
      shapes, not birds (a Bengali pilot's f01s001, 56 s); draw two or three large ones, or the empty sky they left
  L15 a word that asks for two exposures in one still (translucent, ghostly, superimposed, overlaid, double exposure, fading into,
      dissolving into, see-through): FLUX draws both pictures fused (a Bengali pilot's f01s021, 1242 s); a dissolve between two shots is the cut's job
L8-L11 (5 Dec 2026) come from the faults the 24 independent reviews of f01s006-f01s028 raised again and again; see
references/lessons.md.

reference-v1 shot design rules (spec 2026-12-14 section 3.6), emitted only by lint(..., pipeline="reference-v1") and after
every code above; a plan of the legacy pipeline (pipeline None) lints exactly as before. Matching is lower-cased, whole-word,
on the English `subject` (and `framing` where named):
  V1? hands named in action (a hand word, or a hand verb: hold, grip, clasp, write, pour ...) without a close framing;
      hands that rest (a rest word within 3 words of a hand word) or stay out of frame pass
  V2  more than 3 faces: the people words of the subject (a numeral counts its number, a plural without one 2, a crowd 4;
      a group with silhouettes or backs within 3 words counts none) plus len(bible_refs); a people word that is a bible
      character again (a ref's own word, followed by a ref name, or an appositive after a name) is not counted twice
  V3  an animal group larger than 2: a numeral of 3 or more before an animal, or "<flock|herd|pack|drove|swarm...> of
      <animal>"; V3? (advice) for "<group> of <thing>" and for a plural animal with no number
  V4  lettering (unless plain), a pointed weapon or one raised or thrust at a person, a wound, blood, or a blood-coloured stain on a body or floor ("red stain on
      his kurta", "dark damp patch on the floor"); V4? (advice) for words that may or may not be lettering (sign, letters,
      writing, banner, label)
  V5? a horse and carriage without "side view" or without a stated horse count
  L101 ... learned rules (`learned`: the `lint` list of <root>/learning/rules.json, eav/learnrules.py), numbered from
      LEARNED_BASE + 1 in list order so they never meet L1-L15; `?` while a rule is advice (1 hit), none once it is hard
"""
import re

from . import depicts   # eav.defects is imported inside reference(): a legacy lint never touches it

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
# reference-v1 (V1?-V5?, learned L101...): separate lists, used only when pipeline == "reference-v1"
REF_PIPELINE = "reference-v1"
LEARNED_BASE = 100
REF_MAX_FACES = 3
REF_MAX_ANIMALS = 2
REF_HAND_WORDS = ("hand", "hands", "finger", "fingers", "palm", "palms", "fist", "fists", "thumb", "thumbs")
REF_HAND_VERBS = ("hold", "grip", "grasp", "clasp", "clutch", "wave", "beckon", "clap", "write", "sew", "knit", "pour",
                  "offer", "salute", "pat", "stroke", "slap", "tap")
REF_HANDS_REST = ("rest", "rests", "resting", "rested", "folded")     # cancels V1? only within REF_NEAR words of a hand word
REF_HANDS_AWAY = ("in his lap", "in her lap", "at his sides", "at her sides", "out of frame", "out of shot", "hidden",
                  "behind his back", "behind her back")
REF_NEAR = 3
REF_CLOSE = ("close", "close-up", "closeup", "extreme close", "macro", "insert")
REF_PEOPLE_ONE = ("man", "woman", "boy", "girl", "child", "servant", "priest", "soldier", "sepoy", "villager", "farmer",
                  "peasant", "gentleman", "lady", "person", "guard", "clerk", "merchant", "beggar", "widow", "dancer",
                  "bearer", "coolie", "boatman", "rider", "driver", "monk", "sadhu", "student", "teacher", "doctor", "nurse",
                  "mother", "father", "son", "daughter", "wife", "husband", "grandfather", "grandmother", "uncle", "aunt")
REF_PEOPLE_MANY = ("men", "women", "boys", "girls", "children", "servants", "priests", "soldiers", "sepoys", "villagers",
                   "farmers", "peasants", "gentlemen", "ladies", "persons", "guards", "clerks", "merchants", "beggars",
                   "widows", "dancers", "bearers", "coolies", "boatmen", "riders", "drivers", "monks", "students", "sons",
                   "daughters")
REF_PEOPLE_GROUP = ("crowd", "crowds", "people", "onlookers", "mourners", "guests", "family", "families", "audience",
                    "congregation", "procession", "mob", "gathering")
REF_GROUP_FACES = 4
REF_NO_FACES = ("silhouette", "silhouettes", "silhouetted", "backs")   # within REF_NEAR words of the group; also "from behind"
REF_DETERMINERS = ("a", "an", "the")
REF_NUMBERS = {"one": 1, "a": 1, "an": 1, "single": 1, "two": 2, "pair": 2, "both": 2, "three": 3, "four": 4, "five": 5,
               "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "dozen": 12,
               "dozens": 24, "few": 3, "several": 3, "many": 5, "numerous": 5, "hundreds": 100, "scores": 40}
REF_ANIMALS = ("horse", "horses", "pony", "ponies", "mare", "mares", "bullock", "bullocks", "ox", "oxen", "cow", "cows",
               "cattle", "buffalo", "buffaloes", "goat", "goats", "sheep", "dog", "dogs", "cat", "cats", "elephant",
               "elephants", "camel", "camels", "deer", "pig", "pigs", "donkey", "donkeys", "mule", "mules", "bird", "birds",
               "pigeon", "pigeons", "crow", "crows", "duck", "ducks", "hen", "hens", "chicken", "chickens", "parrot",
               "parrots", "monkey", "monkeys", "jackal", "jackals", "goose", "geese", "sparrow", "sparrows", "starling",
               "starlings", "fish", "wolf", "wolves")
REF_ANIMALS_PLURAL = tuple(a for a in REF_ANIMALS if a.endswith("s") and a not in ("ox",)) + ("cattle", "oxen", "geese")
# a group word counts only as "<group> of <animal>" (V3) or "<group> of <not a person>" (V3?): "troops of children", "children
# flock back", "herds two goats", "a pack on his back" and "drove the cart" are no animal group
REF_ANIMAL_GROUPS = ("flock", "flocks", "herd", "herds", "pack", "packs", "drove", "droves", "swarm", "swarms", "troop",
                     "troops", "gaggle", "murmuration")
REF_LETTERING = ("lettering", "lettered", "inscription", "inscribed", "signboard", "signboards", "handwriting",
                 "calligraphy", "newspaper", "newspapers", "headline", "headlines", "poster", "posters", "placard",
                 "placards", "caption")
REF_LETTERING_MAYBE = ("sign", "signs", "letters", "writing", "written", "banner", "banners", "label", "labels")   # V4? only
REF_WEAPONS = ("rifle", "rifles", "gun", "guns", "pistol", "revolver", "musket", "muskets", "sword", "swords", "knife",
               "knives", "dagger", "daggers", "spear", "spears", "lance", "bayonet", "bayonets", "arrow", "arrows",
               "sabre", "saber", "talwar")
REF_POINTED = ("point", "points", "pointed", "pointing", "aim", "aims", "aimed", "aiming", "levelled", "leveled",
               "brandish", "brandishes", "brandished", "brandishing")
# a weapon raised or thrust at a person (spec 3.6 "no weapons pointed", A5 no violence): a thrust/raise verb within
# REF_NEAR words of a weapon (the axe too), then at/over/towards ... and, within four words, a person, a body part, a
# pronoun or a bible name. "raised his hand", "thrust the door open" and "raises his axe over the log" stay out.
REF_THRUST = ("thrust", "thrusts", "thrusting", "raise", "raises", "raised", "raising", "lift", "lifts", "lifted",
              "lifting", "swing", "swings", "swung", "swinging", "held", "holds", "hold", "holding", "jab", "jabs", "jabbed")
REF_AT = ("at", "over", "towards", "toward", "to", "against", "into", "above")
REF_TARGETS = ("him", "her", "them", "me", "us", "throat", "neck", "chest", "head", "heart", "belly", "face", "body", "ribs")
# (not side, back or shoulder: "a rifle at his side", "a rifle over his shoulder" is how a weapon is carried)
REF_BLADES = REF_WEAPONS + ("axe", "axes", "hatchet", "cleaver", "lathi", "lathis")
REF_WOUNDS = ("wound", "wounds", "wounded", "gash", "gashes", "bleeding", "bloodied", "bruise", "bruised", "injury",
              "injured", "slashed", "stabbed")
REF_BLOOD = ("blood", "bloody", "bloodstain", "bloodstains", "bloodstained", "blood-stained", "gore", "gory")
REF_BODY_FLOOR = ("floor", "floors", "floorboards", "ground", "earth", "mud", "boards", "tiles", "flagstones", "steps",
                  "body", "chest", "shirt", "kurta", "dhoti", "sari", "shawl", "arm", "arms", "leg", "legs", "hand", "hands",
                  "face", "head", "neck", "back", "shoulder", "skin", "lap", "bed", "sheet", "sheets", "pillow", "mat")
# a blood-coloured stain ON a body or floor: colour, stain word, then (after at most one word) on/across/over/... and the
# body or floor noun within four words ("on the old man's shirt"); "dark patches of bare earth on the ground" names no stain on anything
REF_STAIN = re.compile(r"\b(?:red|dark|crimson|scarlet|maroon|rust-red|brown-red|deep red|dark red|blood-red|reddish)"
                       r"(?: [a-z-]+)? (?:stain|stains|patch|patches|pool|pools|puddle|puddles|splash|splashes|smear|smears|"
                       r"spot|spots|trickle|streak|streaks|blot|blots)(?: [a-z-]+)? (?:on|onto|across|over|upon|under|"
                       r"beneath|down|along|soaking|spreading on)(?: [a-z-]+){0,4}? (?:" + "|".join(REF_BODY_FLOOR) + r")\b")
REF_HORSES = ("horse", "horses", "pony", "ponies", "mare", "mares", "stallion", "stallions")
REF_CARRIAGES = ("carriage", "carriages", "cart", "carts", "buggy", "tonga", "phaeton", "gharry", "coach", "brougham",
                 "landau", "chariot")
REF_SIDE_VIEW = ("side view", "side-view", "side on", "side-on", "profile view", "from the side")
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


def lint(sp, names=(), pipeline=None, learned=()) -> list:
    """[(code, message)] for a shot plan (the `shots` of plan-shots' output). A code that ends in '?' is advice only; a code without one is refused by plan-shots --approve on reference-v1.
    `names` is a tuple of real-person names: a subject holding any whole token of 4+ letters of one gets L12.
    `pipeline` is the title's record.json `pipeline`: only "reference-v1" adds the V rules (V2, V3, V4 hard; V1?, V3?, V4?, V5? advice) and the `learned` rules
    (rules.json's `lint` list), after every legacy code; any other value (None: the legacy pipeline) changes nothing."""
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
    if pipeline == REF_PIPELINE:
        out += reference(shots, learned)
    return out


def _tokens(text) -> list:
    return re.findall(r"[a-z0-9]+(?:-[a-z0-9]+)*", str(text or "").lower())


def _number(word):
    if word.isdigit():
        return int(word)
    return REF_NUMBERS.get(word)


def _count_before(toks, i, skip=2):
    """The number stated before toks[i] (a numeral up to `skip` words back, "a pair of"), else None."""
    for j in range(i - 1, max(-1, i - 2 - skip), -1):
        w = toks[j]
        if w == "of" and j >= 1 and toks[j - 1] == "pair":
            return 2
        n = _number(w)
        if n is not None and (w not in ("a", "an") or j == i - 1):   # "a horse", but not the "a" of "a few men"
            return n
    return None


def _near(toks, i, words, k=REF_NEAR) -> bool:
    return any(toks[j] in words for j in range(max(0, i - k), min(len(toks), i + k + 1)) if j != i)


def _faceless(toks, i) -> bool:
    """A group at toks[i] drawn as silhouettes or backs: one of REF_NO_FACES (or "from behind") within REF_NEAR words."""
    if _near(toks, i, REF_NO_FACES):
        return True
    return any(toks[j] == "behind" and j and toks[j - 1] == "from" for j in range(max(0, i - REF_NEAR), min(len(toks), i + REF_NEAR + 2)))


def faces(s) -> int:
    """R2's face count of a shot: len(bible_refs) plus the subject's people words that are not a bible character again.
    A people word is the same person as a bible character (not counted) when it is itself a ref id's word ("his wife" with
    ref "wife"), when a ref name follows it ("his wife Sarala"), or when it opens an appositive after a name ("Kailas, an
    old man, ..."). A numeral counts its number, a plural without one 2, a crowd 4; a group as silhouettes or backs none."""
    subj = (s.get("subject") or "").lower()
    refs = s.get("bible_refs") or []
    names = {t for r in refs for t in _tokens(str(r).replace("_", " "))}
    n = len(refs)
    prev_last = None
    for seg in subj.split(","):
        toks = _tokens(seg)
        if not toks:
            continue
        appositive = prev_last in names and toks[0] in REF_DETERMINERS
        for i, w in enumerate(toks):
            same = w in names or (i + 1 < len(toks) and toks[i + 1] in names)
            if w in REF_PEOPLE_ONE:
                if not same and not appositive:
                    n += 1
                appositive = False   # only the segment's first people word is the name again
            elif w in REF_PEOPLE_MANY and not same and not _faceless(toks, i):
                c = _count_before(toks, i)
                n += c if c is not None else 2
            elif w in REF_PEOPLE_GROUP and not same and not _faceless(toks, i):
                n += REF_GROUP_FACES
        prev_last = toks[-1]
    return n


def _animal_groups(subj):
    """(hard, soft) of a subject: hard "<group> of <animal>" or a numeral of 3+ before an animal; soft "<group> of <thing>"
    (not a person) and a plural animal with no number stated."""
    toks = _tokens(subj)
    hard, soft, grouped = [], [], set()
    people = REF_PEOPLE_ONE + REF_PEOPLE_MANY + REF_PEOPLE_GROUP
    for i, w in enumerate(toks):
        if w in REF_ANIMAL_GROUPS and i + 1 < len(toks) and toks[i + 1] == "of":
            after = toks[i + 2:i + 5]
            animal = next((x for x in after if x in REF_ANIMALS), None)
            if animal:
                hard.append(f"{w} of {animal}")
                grouped.add(i + 2 + after.index(animal))
            elif after and not any(x in people for x in after):
                soft.append(f"{w} of {after[0]}")
    for i, w in enumerate(toks):
        if w in REF_ANIMALS and i not in grouped:
            c = _count_before(toks, i)
            if c is not None and c > REF_MAX_ANIMALS:
                hard.append(f"{c} {w}")
            elif c is None and w in REF_ANIMALS_PLURAL:
                soft.append(w)
    return hard, soft


def _weapon_at_person(toks, names=()) -> bool:
    """A thrust/raise verb near a weapon, aimed (at, over, towards ...) at a person, body part, pronoun or bible name."""
    people = set(REF_PEOPLE_ONE + REF_PEOPLE_MANY + REF_PEOPLE_GROUP + REF_TARGETS) | set(names)
    for i, w in enumerate(toks):
        if w not in REF_THRUST or not _near(toks, i, REF_BLADES, 4):
            continue
        for j in range(i + 1, min(len(toks), i + 6)):
            if toks[j] in REF_AT and any(x in people for x in toks[j + 1:j + 5]):
                return True
    return False


def _horse_count_stated(subj) -> bool:
    toks = _tokens(subj)
    return any(w in REF_HORSES and _count_before(toks, i) is not None for i, w in enumerate(toks))


def reference(shots, learned=()) -> list:
    """The reference-v1 codes (V1?-V5?, L101...) of sorted shots; see the module doc."""
    from . import defects   # lazy: only a reference-v1 lint imports it (defects itself reads defect-kinds.json lazily too)
    out = []
    rules = [r for r in learned or () if isinstance(r, dict) and r.get("words")]
    for s in shots:
        subj = s.get("subject") or ""
        low = subj.lower()
        frame = f"{s.get('framing') or ''} {(s.get('camera') or {}).get('framing') or ''}"
        toks = _tokens(low)
        stems = {defects.stem(w) for w in toks} | set(toks)
        hand_act = _has(low, REF_HAND_WORDS) or any(v in stems for v in REF_HAND_VERBS)
        resting = any(w in REF_HANDS_REST and _near(toks, i, REF_HAND_WORDS) for i, w in enumerate(toks))
        if hand_act and not resting and not _has(low, REF_HANDS_AWAY) and not _has(f"{frame} {low}", REF_CLOSE):
            out.append(("V1?", f"shot {s['n']}: hands in action without a close framing: let the hands rest or leave the "
                               "frame, or make it a close shot of one hand"))
        n = faces(s)
        if n > REF_MAX_FACES:
            out.append(("V2", f"shot {s['n']}: {n} faces (at most {REF_MAX_FACES}): draw a crowd as silhouettes or backs"))
        hard, soft = _animal_groups(low)
        if hard:
            out.append(("V3", f"shot {s['n']}: an animal group ({', '.join(hard)}): at most {REF_MAX_ANIMALS} animals"))
        elif soft:
            out.append(("V3?", f"shot {s['n']}: animals without a number ({', '.join(soft)}): state at most "
                               f"{REF_MAX_ANIMALS}"))
        why = []
        if _has(low, REF_LETTERING) and not _has(low, PLAIN):
            why.append("lettering")
        names = {x for r in s.get("bible_refs") or [] for x in _tokens(str(r).replace("_", " "))}
        if _has(low, REF_WEAPONS) and _has(low, REF_POINTED):
            why.append("a pointed weapon")
        elif _weapon_at_person(toks, names):
            why.append("a weapon raised or thrust at a person")
        if _has(low, REF_WOUNDS):
            why.append("a wound")
        if _has(low, REF_BLOOD):
            why.append("blood")
        if REF_STAIN.search(re.sub(r"[^a-z -]", " ", low)) and _has(low, REF_BODY_FLOOR):
            why.append("a blood-coloured stain on a body or floor")
        if why:
            out.append(("V4", f"shot {s['n']}: {', '.join(why)}: reference-v1 draws no lettering, pointed weapon, wound or "
                              "blood"))
        elif _has(low, REF_LETTERING_MAYBE) and not _has(low, PLAIN):
            out.append(("V4?", f"shot {s['n']}: may name lettering (sign, letters, writing, banner, label): say it is plain, "
                               "or that it is not lettering"))
        if _has(low, REF_HORSES) and _has(low, REF_CARRIAGES):
            miss = [m for m, ok in (("a side view", _has(f"{frame} {low}", REF_SIDE_VIEW)),
                                    ("the horse count", _horse_count_stated(low))) if not ok]
            if miss:
                out.append(("V5?", f"shot {s['n']}: a horse and carriage without {' and '.join(miss)}"))
        for k, r in enumerate(rules, 1):
            words = [defects.stem(str(w).lower()) for w in r["words"]]
            if all(w in stems for w in words):
                hard = r.get("level") == "hard"
                out.append((f"L{LEARNED_BASE + k}{'' if hard else '?'}",
                            f"shot {s['n']}: learned rule ({r.get('kind')}, {r.get('hits')} hit(s)): "
                            f"{' '.join(r['words'])!s} in the subject{'; the paper edit must reframe' if hard else ''}"))
    return out
