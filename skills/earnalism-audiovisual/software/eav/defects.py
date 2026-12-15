"""The defect taxonomy and the defect ledger of the reference-v1 check line (spec 2026-12-14, section 3.5).

`references/defect-kinds.json` (eav.defect-kinds/2; a /1 file still loads, /2 only adds) holds the kinds, each with its
aliases and the existing gate that catches it (or null), and the `causes` a verified root cause is named from. Every
recorded defect (a still-review `record`/`flag`, an owner flag, a gate fail) becomes one row of
`<title root>/learning/defects.jsonl`:

    {"kind": one of KINDS, "key": the still or shot key, "source": "review" | "owner" | "gate", "at": ISO time,
     "features": {"framing", "cast_count", "action_words": [..], "hands_visible": bool}, ...any extra detail}

The file is append-only: `append` never rewrites a line, skips an exact duplicate of a row already there (returns False)
and refuses an unknown kind, an unknown source or a row without its features. `read` refuses a damaged line.

A hit is a distinct incident, not a row: the candidates of one still, and its review and gate rows, are one incident
(`incident(row)`: the row's origin, title and key, per kind). A row can be retired without rewriting the ledger: `retire`
appends a row that names the earlier row's hash in `supersedes`, and `live(rows)` leaves both out. Only the row's own source
or a higher authority retires it (gate < review < owner): a gate never retires a review or owner row, and an owner row is
retired only by an owner row with the owner's recorded resolution {quote, recorded_in}; `live` checks this again on read.

A row is a SYMPTOM: what was seen in the picture, by whom. Its root cause is never guessed from it. `verify_cause` (the
only way in) appends a row that names the symptom row's hash in `verifies` and carries `verified_cause` {cause: one of the
taxonomy's `causes`, verified_by: who checked, evidence: the file that shows it, note}; a gate cannot write one, the
evidence file must exist, and `live` leaves these rows out (they are notes on an incident, not incidents), so no count,
rule or hold changes. `verified_causes(rows)` reads them back; retiring the symptom row, or the note itself, drops it.

`normalize` matches a kind id or alias exactly with its separators folded (extra-figure, extra_figure, "Extra Figure"),
then as whole words; never by substring. What a still reviewer calls a defect (off-canon, object, people ...) is mapped
by references/defect-map.json (eav/defectmap.py), which keeps what it cannot map in learning/unclassified.jsonl.

`owed(root, registry, pipeline=...)` is the kinds seen in two incidents or more that no enforced gate catches and no gated
lessons-registry entry (status "gated") names as its `defect_kind`: film-score holds below 80 while any is owed ("lessons
owed"; root wires the hold). An open registry entry, or a gate listed as `unenforced` for the title's pipeline (it does not
run there, or cannot catch the kind there), keeps the hold. No clock, no network. The taxonomy file is read lazily, so
importing this module (and shotlint, and the CLI) never needs it.
"""
import fcntl
import json
import os
import re
from pathlib import Path

SCHEMA = "eav.defect-kinds/2"
SCHEMAS = ("eav.defect-kinds/1", SCHEMA)   # /2 only adds (about, gate_name, enforced_at, causes, changes, six kinds)
PATH = Path(__file__).resolve().parents[2] / "references" / "defect-kinds.json"
REL_LEDGER = Path("learning") / "defects.jsonl"
SOURCES = ("review", "owner", "gate")
CAUSE_SOURCES = ("review", "owner")        # who may record a verified cause: a gate measures a symptom, nothing more
CAUSE_KEYS = ("cause", "verified_by", "evidence")
FEATURE_KEYS = ("framing", "cast_count", "action_words", "hands_visible")
OWED_AT = 2

# action words: physical actions a shot subject names (stems); the hand actions are those a person does with a hand
HAND_ACTIONS = ("hold", "grip", "grasp", "clasp", "clutch", "lift", "raise", "point", "wave", "reach", "touch", "pour",
                "offer", "give", "write", "sew", "count", "clap", "fold", "pray", "salute", "beckon", "knit", "stir", "cut",
                "chop", "knock", "wipe", "wash", "pick", "tie", "shake", "pat", "stroke", "tap", "slap", "strike", "hit",
                "throw", "catch", "light", "play", "hand")
ACTIONS = HAND_ACTIONS + ("pull", "push", "carry", "drag", "walk", "run", "ride", "drive", "dance", "kneel", "bow", "fall",
                          "eat", "drink", "smoke", "read", "weep", "embrace", "hug", "fight", "stab", "shoot", "aim", "bleed",
                          "climb", "jump", "sweep", "cook", "plough", "gallop", "kick", "lean")
IRREGULAR = {"held": "hold", "gave": "give", "given": "give", "took": "take", "wrote": "write", "written": "write",
             "threw": "throw", "thrown": "throw", "caught": "catch", "struck": "strike", "rode": "ride", "ridden": "ride",
             "drove": "drive", "fell": "fall", "fallen": "fall", "ate": "eat", "drank": "drink", "fought": "fight",
             "shot": "shoot", "ran": "run", "knelt": "kneel", "lit": "light", "shook": "shake", "swept": "sweep",
             "bled": "bleed", "wept": "weep", "dragged": "drag", "hands": "hand"}
HAND_WORDS = ("hand", "hands", "finger", "fingers", "palm", "palms", "fist", "fists", "thumb", "thumbs", "wrist", "wrists")
HIDDEN_HANDS = ("out of frame", "out of shot", "hidden", "behind his back", "behind her back", "behind their backs",
                "under the shawl", "in the folds")
FRAMINGS = (("close", ("close", "close-up", "closeup", "macro", "insert")),
            ("medium", ("medium", "mid", "mid-shot", "waist", "two-shot")),
            ("wide", ("wide", "long", "establishing", "full", "aerial", "landscape")))


def load(path=None) -> dict:
    doc = json.loads(Path(path or PATH).read_text(encoding="utf-8"))
    if doc.get("schema") not in SCHEMAS or not isinstance(doc.get("kinds"), dict):
        raise ValueError(f"{path or PATH}: not an {SCHEMA} file (or the older {SCHEMAS[0]})")
    return doc


def kinds() -> tuple:
    """The kind ids, in taxonomy order (read from the file on each call: never at import)."""
    return tuple(load()["kinds"])


def __getattr__(name):   # KINDS is lazy: importing eav.defects (through shotlint, through cli) never reads the file
    if name == "KINDS":
        return kinds()
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def _norm(text) -> str:
    return " " + re.sub(r"[^a-z0-9-]+", " ", str(text or "").lower().replace("_", " ")).strip() + " "


def _whole(text_n: str, phrase: str) -> bool:
    return _norm(phrase) in text_n


def fold(text) -> str:
    """A name with its separators folded, for the exact match only: extra-figure, extra_figure and "Extra  Figure" are
    all "extra figure". Never used for the whole-word match (there "hand-painted" must not name hands)."""
    return " ".join(re.findall(r"[a-z0-9]+", str(text or "").lower()))


def exact(text) -> str | None:
    """The kind whose id or alias the text IS, separators folded; None for anything longer or shorter (no substring)."""
    f = fold(text)
    if not f:
        return None
    for k, v in load()["kinds"].items():
        if f == fold(k) or any(f == fold(a) for a in v.get("aliases") or []):
            return k
    return None


def words(text) -> str | None:
    """The first kind (in taxonomy order) one of whose ids or aliases appears in the text as whole words, hyphens kept."""
    t = _norm(text)
    if not t.strip():
        return None
    for k, v in load()["kinds"].items():
        if _whole(t, k) or any(_whole(t, a) for a in v.get("aliases") or []):
            return k
    return None


def normalize(text: str) -> str | None:
    """The kind a defect text names: an exact kind id or alias first (separators folded: `exact`), else the first kind
    (in taxonomy order) one of whose words or aliases appears in it as a whole word, lower-cased (`words`).
    still-review's kinds map too (anatomy -> limbs, text -> lettering, missing_part -> limbs, duplicate -> extra_figure,
    merge -> ghosting, motion -> edge_tear); None when nothing matches. still-review's `object`, `people` and `faces`
    name no kind here: references/defect-map.json maps them (eav/defectmap.py), by scope and detail."""
    return exact(text) or words(text)


def stem(word: str) -> str:
    """A word's action stem (holding, holds, held -> hold), or the word lower-cased when it is not an action word."""
    w = str(word).lower()
    if w in IRREGULAR:
        return IRREGULAR[w]
    if w in ACTIONS:
        return w
    for suf in ("ing", "ed", "es", "s"):
        if w.endswith(suf) and len(w) > len(suf) + 1:
            base = w[: -len(suf)]
            for cand in (base, base + "e", base[:-1] if len(base) > 2 and base[-1] == base[-2] else None,
                         base[:-1] + "y" if base.endswith("i") else None):
                if cand and cand in ACTIONS:
                    return cand
    return w


def action_words(text) -> list:
    """The action stems a text names, in order, each once."""
    out = []
    for w in re.findall(r"[a-z]+", str(text or "").lower()):
        s = stem(w)
        if s in ACTIONS and s not in out:
            out.append(s)
    return out


SUBJECT_FRAMINGS = (("close", ("close-up", "closeup", "close shot", "extreme close")),
                    ("medium", ("medium shot", "mid-shot", "two-shot")),
                    ("wide", ("wide shot", "long shot", "establishing shot")))


def _framing(shot) -> str:
    for text, table in ((shot.get("framing"), FRAMINGS), ((shot.get("camera") or {}).get("framing"), FRAMINGS),
                        (shot.get("subject"), SUBJECT_FRAMINGS)):
        t = _norm(text)
        for name, words in table:
            if any(_whole(t, w) for w in words):
                return name
    return "unknown"


def features(shot: dict) -> dict:
    """{"framing": close|medium|wide|unknown, "cast_count": len(bible_refs), "action_words": [stems],
    "hands_visible": bool} of a shot (its `subject`, `framing` and `bible_refs`; an explicit bool `hands_visible` wins)."""
    subj = str(shot.get("subject") or "")
    acts = action_words(subj)
    if isinstance(shot.get("hands_visible"), bool):
        hands = shot["hands_visible"]
    else:
        t = _norm(subj)
        named = any(_whole(t, w) for w in HAND_WORDS) or any(a in HAND_ACTIONS for a in acts)
        hands = named and not any(_whole(t, h) for h in HIDDEN_HANDS)
    return {"framing": _framing(shot), "cast_count": len(shot.get("bible_refs") or []), "action_words": acts,
            "hands_visible": bool(hands)}


def make_row(kind_text: str, key: str, source: str, shot: dict, at: str, strict: bool = True, **extra):
    """A defect row from a recorded defect's kind text (normalised), its key, source and shot (features taken from it).
    A kind that names none of KINDS (still-review's `object`, say) is a ValueError, or None with strict=False, so the
    still-review wiring can keep the record and report the unlearned lesson instead of crashing."""
    kind = kind_text if kind_text in kinds() else normalize(kind_text)
    if kind is None and not strict:
        return None
    if kind is None:
        raise ValueError(f"defect kind {kind_text!r} names none of references/defect-kinds.json's kinds; record the "
                         "lesson by hand or add an alias")
    return {**extra, "kind": kind, "key": key, "source": source, "at": at, "features": features(shot or {})}


def ledger_path(root) -> Path:
    return Path(root) / REL_LEDGER


def _check(row) -> dict:
    if not isinstance(row, dict):
        raise ValueError(f"a defect row is an object, not {row!r}")
    kind = normalize(row.get("kind")) if row.get("kind") not in kinds() else row.get("kind")
    if kind is None:
        raise ValueError(f"defect kind {row.get('kind')!r} is not one of references/defect-kinds.json's kinds")
    if row.get("source") not in SOURCES:
        raise ValueError(f"defect source {row.get('source')!r}: one of {', '.join(SOURCES)}")
    for k in ("key", "at"):
        if not isinstance(row.get(k), str) or not row[k].strip():
            raise ValueError(f"a defect row needs a non-empty {k}")
    f = row.get("features")
    if not isinstance(f, dict) or any(k not in f for k in FEATURE_KEYS):
        raise ValueError(f"a defect row needs features with {', '.join(FEATURE_KEYS)} (defects.features(shot))")
    if not isinstance(f["action_words"], list) or not isinstance(f["hands_visible"], bool) \
            or not isinstance(f["cast_count"], int) or not isinstance(f["framing"], str):
        raise ValueError("defect features: framing text, cast_count int, action_words list, hands_visible bool")
    if "verifies" in row or "verified_cause" in row:   # a verified-cause note: both, well formed, never by a gate
        if not _is_hash(row.get("verifies")) or row.get("supersedes"):
            raise ValueError("a verified cause names the symptom row's hash in `verifies` (and retires nothing)")
        if row["source"] not in CAUSE_SOURCES:
            raise ValueError(f"a verified cause is recorded by {' or '.join(CAUSE_SOURCES)}, never by a {row['source']}: "
                             "a gate measures a symptom")
        why = cause_problem(row.get("verified_cause"), causes())
        if why:
            raise ValueError(f"verified_cause: {why}")
    return {**row, "kind": kind}


def _is_hash(v) -> bool:
    return isinstance(v, str) and len(v) == 64 and all(c in "0123456789abcdef" for c in v)


def causes() -> dict:
    """{cause id: what it means}: the taxonomy's vocabulary of verified root causes ({} for a /1 file)."""
    return dict(load().get("causes") or {})


def cause_problem(vc, vocabulary=None) -> str | None:
    """Why a `verified_cause` is not one (None when it is): {cause, verified_by, evidence} each non-empty text, `note`
    text when given, nothing else; with `vocabulary`, `cause` is one of its ids. Read back without the vocabulary, so a
    cause id a later taxonomy renames still reads."""
    if not isinstance(vc, dict):
        return "an object {cause, verified_by, evidence, note}"
    for k in CAUSE_KEYS:
        if not isinstance(vc.get(k), str) or not vc[k].strip():
            return f"{k} is empty (who or what verified the cause, and where the evidence is, are both required)"
    if set(vc) - set(CAUSE_KEYS) - {"note"} or not isinstance(vc.get("note", ""), str):
        return f"only {', '.join(CAUSE_KEYS)} and a text note"
    if vocabulary is not None and vc["cause"] not in vocabulary:
        return (f"cause {vc['cause']!r} is not one of references/defect-kinds.json's causes "
                f"({', '.join(vocabulary) or 'this taxonomy names none'})")
    return None


def _line(row) -> str:
    return json.dumps(row, ensure_ascii=False, sort_keys=True, allow_nan=False)


def _parse(path, text) -> list:
    out = []
    for i, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            r = json.loads(line)
        except ValueError:
            raise ValueError(f"{path}: line {i} is not JSON; the ledger is append-only, so repair it by hand") from None
        if not isinstance(r, dict):
            raise ValueError(f"{path}: line {i} is not a defect row")
        out.append(r)
    return out


def append(root, row: dict) -> bool:
    """Append one defect row to <root>/learning/defects.jsonl (locked, flushed and fsynced); False for an exact duplicate
    of a row already there. ValueError for an unknown kind or source or a row without its features."""
    row = _check(row)
    line = _line(row)
    path = ledger_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a+", encoding="utf-8") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        f.seek(0)
        have = f.read()
        if any(_line(r) == line for r in _parse(path, have)):
            return False
        if have and not have.endswith("\n"):
            raise ValueError(f"{path}: the last line is unterminated; repair it by hand before appending")
        f.write(line + "\n")
        f.flush()
        os.fsync(f.fileno())
    return True


def read(root) -> list:
    """Every defect row of <root>/learning/defects.jsonl, in order ([] without the file)."""
    path = ledger_path(root)
    if not path.is_file():
        return []
    return _parse(path, path.read_text(encoding="utf-8"))


def gate_of(kind: str):
    return (load()["kinds"].get(kind) or {}).get("gate")


def enforced(kind: str, pipeline=None) -> bool:
    """True when the kind's gate exists and runs, and can catch it, on this pipeline (not in its `unenforced` list)."""
    v = load()["kinds"].get(kind) or {}
    return bool(v.get("gate")) and (pipeline is None or pipeline not in (v.get("unenforced") or []))


def row_hash(row) -> str:
    """The sha256 of a row's canonical line (in-memory tags such as `_origin` aside): what `retire` names in `supersedes`."""
    import hashlib
    return hashlib.sha256(_line({k: v for k, v in row.items() if not k.startswith("_")}).encode("utf-8")).hexdigest()


AUTHORITY = {"gate": 0, "review": 1, "owner": 2}   # who may retire whose row: the same source or a higher one


def _resolution_ok(res) -> bool:
    """An owner-recorded resolution: the owner's own words (`quote`) and where they are recorded (`recorded_in`)."""
    return isinstance(res, dict) and all(isinstance(res.get(k), str) and res[k].strip() for k in ("quote", "recorded_in"))


def may_retire(retiring: dict, target: dict) -> str | None:
    """Why `retiring` may not retire `target` (None when it may): only the target's own source or a higher authority
    (gate < review < owner) retires a row, so a gate never retires a review or owner row; an owner row is retired only by
    an owner row carrying the owner's recorded resolution {quote, recorded_in}."""
    rs, ts = retiring.get("source"), target.get("source")
    if rs not in AUTHORITY or ts not in AUTHORITY:
        return f"unknown source ({rs!r} retiring {ts!r})"
    if AUTHORITY[rs] < AUTHORITY[ts]:
        return f"a {rs} row cannot retire a {ts} row (only the same source or a higher authority)"
    if ts == "owner" and not _resolution_ok(retiring.get("resolution")):
        return "an owner row is retired only with the owner's recorded resolution {quote, recorded_in}"
    if (retiring.get("kind"), retiring.get("key")) != (target.get("kind"), target.get("key")):
        return "a retiring row names the same kind and key as the row it retires"
    return None


def retire(root, row: dict, reason: str, at: str, source: str, resolution: dict | None = None) -> bool:
    """Append a row that retires an earlier one (a false detector event, say) without rewriting the ledger. `source` is
    who retires it and must be given; ValueError when that source may not retire the row (`may_retire`) or the row is not
    in the ledger."""
    if not isinstance(reason, str) or not reason.strip():
        raise ValueError("retiring a defect row needs a reason")
    h = row_hash(row)
    if not any(row_hash(r) == h for r in read(root)):
        raise ValueError("the row to retire is not in this ledger")
    new = {"kind": row["kind"], "key": row["key"], "source": source, "at": at, "features": row["features"],
           "supersedes": h, "reason": reason.strip()}
    if resolution is not None:
        new["resolution"] = resolution
    why = may_retire(new, row)
    if why:
        raise ValueError(f"retire refused: {why}")
    return append(root, new)


def _in_force(rows) -> list:
    rows = [r for r in rows if isinstance(r, dict)]
    by_hash = {row_hash(r): r for r in rows if not r.get("supersedes")}
    gone = {r["supersedes"] for r in rows if r.get("supersedes") and r["supersedes"] in by_hash
            and may_retire(r, by_hash[r["supersedes"]]) is None}
    return [r for r in rows if not r.get("supersedes") and row_hash(r) not in gone]


def live(rows) -> list:
    """The symptom rows still in force: retiring rows are left out, and so is each row a retiring row may retire
    (`may_retire`, checked again on read, so a hand-appended retirement by a lower authority retires nothing). A
    verified-cause note (`verifies`) is not an incident and is left out too: `verified_causes` reads those."""
    return [r for r in _in_force(rows) if not r.get("verifies")]


def verified_causes(rows) -> dict:
    """{hash of a live symptom row: [{cause, verified_by, evidence, note?, at, source}]} from the verified-cause notes
    still in force. Checked again on read: a note by a gate, a malformed one, one for another kind or key, or one whose
    symptom row is retired or absent verifies nothing."""
    kept = _in_force(rows)
    symptoms = {row_hash(r): r for r in kept if not r.get("verifies")}
    out = {}
    for r in kept:
        t = symptoms.get(r.get("verifies")) if r.get("verifies") else None
        if t is None or r.get("source") not in CAUSE_SOURCES or cause_problem(r.get("verified_cause")) \
                or (r.get("kind"), r.get("key")) != (t.get("kind"), t.get("key")):
            continue
        out.setdefault(r["verifies"], []).append({**r["verified_cause"], "at": r.get("at"), "source": r.get("source")})
    return out


def _evidence_file(root, evidence: str):
    """The file an evidence reference names (the text before any `#`), under the title root or as given; None if absent."""
    rel = str(evidence).split("#", 1)[0].strip()
    for p in ((Path(root) / rel) if rel else None, Path(rel) if rel else None):
        if p is not None and p.is_file():
            return p
    return None


def verify_cause(root, row: dict, cause: str, verified_by: str, evidence: str, at: str, source: str = "review",
                 note: str | None = None) -> bool:
    """Record the VERIFIED root cause of a symptom row, the only way a cause enters the ledger (nothing infers one):
    appends {verifies: the row's hash, verified_cause: {cause, verified_by, evidence, note}} and rewrites nothing.
    ValueError when the row is not a live symptom row of this ledger, the cause is not in the taxonomy's `causes`,
    who verified it or the evidence is missing, the evidence names no existing file (under the root, or as given;
    `path#anchor` is read as path), or `source` is a gate. False for a note already there."""
    rows = read(root)
    h = row_hash(row)
    if not any(row_hash(r) == h for r in live(rows)):
        raise ValueError("the row whose cause is verified is not a live symptom row of this ledger")
    vc = {"cause": cause, "verified_by": verified_by, "evidence": evidence}
    if note is not None:
        vc["note"] = note
    why = cause_problem(vc, causes())
    if why:
        raise ValueError(f"verified_cause: {why}")
    if _evidence_file(root, evidence) is None:
        raise ValueError(f"verified_cause: the evidence {evidence!r} names no file under {root} (or as given); a cause "
                         "is verified by something recorded, so name the file (path or path#anchor)")
    vc = {k: v.strip() for k, v in vc.items()}
    return append(root, {"kind": row["kind"], "key": row["key"], "source": source, "at": at, "features": row["features"],
                         "verifies": h, "verified_cause": vc})


def incident(row) -> tuple:
    """One defect occurrence: (origin, title, kind, key); the candidates of a still and its review rows are one."""
    return (row.get("_origin"), row.get("title"), row.get("kind"), row.get("key"))


def owed(root, registry: dict, rows=None, pipeline=None) -> list:
    """Kinds seen in >= OWED_AT incidents with no enforced gate (on `pipeline`) and no gated lessons-registry entry naming
    them as `defect_kind`, sorted. An open entry (status "open", gate null) keeps the hold."""
    rows = live(read(root) if rows is None else rows)
    seen = {}
    for r in rows:
        seen.setdefault(r.get("kind"), set()).add(incident(r))
    paid = {e.get("defect_kind") for e in (registry or {}).get("lessons") or []
            if isinstance(e, dict) and e.get("status") == "gated" and e.get("gate")}
    ks = kinds()
    return sorted(k for k, n in seen.items() if k in ks and len(n) >= OWED_AT and not enforced(k, pipeline)
                  and k not in paid)
