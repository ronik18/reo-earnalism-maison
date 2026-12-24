"""ElevenLabs narration: take planning (`split-takes`) and the credit ledger (`eleven reserve|settle|status`).

Owner decisions of 30 Nov 2026 (docs/superpowers/specs/2026-11-30-elevenlabs-narration-design.md): the roster's
Bengali narrator narrates the Bengali titles and auditioned ElevenLabs voices speak the dialogue (§5.2); the English
narrator alone, a little faster, the English ones; everything within the Creator plan's monthly credits, with no overage and a floor of 15,000 credits
that is never spent (§6). Only the integration (root) session calls ElevenLabs; this module never does, and makes
no network call at all.

split-takes (§7): a scene is cut into takes, each a contiguous run of one voice and one speaker. A narrator run is
cut at sentence or paragraph ends by `cut_narration` (passages.split_passages, rebalanced over the same ends): takes
of min_s..max_s (20-45 s) at `cps` (the narrator's measured characters per second, narrator_cps), max_s hard, a shorter take
only where no cut keeps every part in range, never a piece under 8 s split off (joined up to 50 s). A dialogue run
is one take, however short. A take never crosses a speaker change or a scene. Each take's text is the scene text
exactly, so the takes joined with their `join_before` whitespace give the scene text back. Voices come from
specs/cast-voices.json, written once per title by `--assign-voices` (§5.2: per gender, the speaker with the most
dialogue characters takes voice 1, the next voice 2, the rest alternate in order of first appearance; a speaker
whose previous line in a scene is by a different same-gender speaker takes the other voice), and their ids from
references/voices-elevenlabs.json. The spoken title, author and closing are never invented or altered: the
source's title and author, else --title/--author, and --closing always.

The ledger (§6, `production/audiovisual/elevenlabs-ledger.json`, schema eav.eleven-ledger/1) holds one row per
generation, keyed by sha256 of (model, voice id, settings, exact tagged script). The hash rule: the operator sends
ElevenLabs exactly the script file's text with its outer whitespace stripped; the billed characters, the key and
the script_sha256 that settle, issue and release match are all of that text. One exception: a take the title's
specs/spoken-forms.json names (`reserve --spoken-forms`, eav.spoken) is sent as `eleven spoken` prints it, the tagged
text with a respelling for pronunciation applied; its key and billed characters are of that sent text (recorded in
the row's `spoken`), while script_sha256 stays the tagged file's, whose words remain the book's. A take is identified across every
split by (title, edition, take id, voice), never by the random job_draft. `reserve` adds a row per tagged script
before it is generated and refuses (exit 2, nothing written): a script whose words are not the take's, or that
breaks the tag rules (passages.check_passage_scripts; a dialogue take may open on [softly]); a take already
generated that is not a recorded `--redo`, or whose words (same title and voice; words_sha256, tags stripped) were already
generated or issued under another take id, as a re-split renumbers takes (a --redo then counts as a redo of that
earlier take, recorded in redo_of); a redo that would be round 4; a take issued and never settled ("possibly
generated"); a `--remaining` above what the last settle of THIS UTC month left of the monthly credits (rates.json elevenlabs_monthly_credits; unless `--reset-confirmed`; a settle from an earlier month never blocks); open
reservations above `--remaining` - 15,000. `issue` marks a row immediately before its ElevenLabs call. `settle`
marks the row of the generated script (take id + script sha256) generated with the credits the account billed; a
batch whose settled credits differ from its billed characters by more than 2% blocks the next reserve until
`--explain` records why. `release` frees an open row with a reason. Every read-modify-write holds the ledger lock
and writes atomically (temp file, fsync, rename).
"""
import hashlib
import json
import math
import os
import re
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path

from . import cast as cast_mod
from . import passages
from . import spoken as spoken_mod
from .budget import Ledger as _AllowanceLedger
from .take import strip_tags
from .text import sentences
from .voice import CONTINUOUS, _segments, _style, voice_units

ROSTER = Path(__file__).resolve().parents[2] / "references" / "voices-elevenlabs.json"
PLAN_SCHEMA = "eav.takes-plan/1"
CAST_VOICES_SCHEMA = "eav.cast-voices/1"
LEDGER_SCHEMA = "eav.eleven-ledger/1"
MODEL = "eleven_v3"
MIN_S, MAX_S = 20.0, 45.0                 # design §7


def narrator_cps(lang: str = "bn") -> float:
    """The narrator's measured characters per second, read from the roster (<lang>.narrator.cps; design §2.2). A roster
    without a positive number there is an error naming the file, never a typed default."""
    try:
        data = json.loads(Path(ROSTER).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise ValueError(f"cannot read the narrator cps from the roster {ROSTER} ({e})") from e
    v = ((data.get(lang) or {}).get("narrator") or {}).get("cps") if isinstance(data, dict) else None
    if not isinstance(v, (int, float)) or isinstance(v, bool) or not v > 0:
        raise ValueError(f"{ROSTER} has no positive {lang} narrator cps (characters per second measured on the owner's "
                         f"narrator takes); add \"cps\" to the {lang} narrator entry")
    return float(v)


CPS = narrator_cps("bn")                  # kept for callers; English reads narrator_cps("en")
FLOOR = 15000                             # credits never spent (§6)
MISMATCH = 0.02                           # settled credits vs billed characters (§6)
MAX_ROUND = 3                             # at most three takes, then the owner (earnalism-voice.md:52-58)
REDO_ROUNDS = MAX_ROUND - 1               # redo rounds after the first take: 2 rounds = 3 takes; eav score uses this
PIECE_MIN_S, CEILING_S = 8.0, 50.0        # integration ruling, 30 Nov: never split off a piece under 8 s; joined, a
                                          # take may pass max_s by up to 5 s (50 s ceiling) - a long sentence aside
MONTHLY_CREDITS = 441650                  # the plan upgraded on 2 Dec 2026 (docs/OWNER_TASKS.md; was 363,000); `reserve --monthly-credits N` overrides
MAX_MONTHLY_CREDITS = 1_000_000          # sanity ceiling for rates.json elevenlabs_monthly_credits (never the allowance itself)
OPEN = ("reserved", "issued")             # rows that still count against the credits
FRAME_UNITS = ("title", "author", "closing")   # cli.FRAME_UNITS: the audiobook's spoken opening and closing
_VOICE_ID = re.compile(r"[A-Za-z0-9]{8,64}")


# ------------------------------------------------------------------ helpers
def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _sha_file(path) -> str | None:
    path = Path(path)
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _dump(data) -> str:
    return json.dumps(data, indent=2, ensure_ascii=False, sort_keys=True) + "\n"


def _atomic_write(path, text: str) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.chmod(tmp, 0o644)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def _norm(t: str) -> str:
    return " ".join((t or "").split())


def scene_text(scene: dict, language: str):
    """(text, heading texts) of a scene exactly as cli._scene_text builds it for the passage and take routes:
    whole sentences joined by a space within a block and a blank line between blocks."""
    parts, prev, headings = [], None, set()
    for block, text, _ in _segments(scene, language, _style(CONTINUOUS)):
        if prev is not None:
            parts.append(" " if block is prev else "\n\n")
        parts.append(text)
        if block.get("kind") == "heading":
            headings.add(_norm(text))
        prev = block
    return "".join(parts), headings


def _film_scenes(plan: dict, target: str) -> list:
    m = re.fullmatch(r"film-0*([1-9][0-9]*)", target or "")
    if not m:
        raise ValueError(f"split-takes needs a film target film-NN, got {target!r}")
    films = plan["plan"]["films"]
    n = int(m.group(1))
    if n > len(films):
        raise ValueError(f"unknown target {target!r}: the plan has {len(films)} film(s)")
    return films[n - 1]["scenes"]


def _plan_units(plan: dict) -> list:
    """Every voice unit of every film, as job narration builds them (the units cast.json is annotated on)."""
    return [u for f in plan["plan"]["films"] for sc in f["scenes"]
            for u in voice_units(sc, {"description": ""}, None, plan["language"])]


def _root_inputs(root):
    root = Path(root)
    for name in ("record.json", "plan.json", "source.json"):
        if not (root / name).is_file():
            raise ValueError(f"{root / name} is missing; split-takes reads the production root's record, plan "
                             "and source")
    return _read(root / "record.json"), _read(root / "plan.json"), _read(root / "source.json")


def _cast(root, rec, plan):
    """(cast.json data, sha256) checked against the current source, or (None, None) without one."""
    path = cast_mod.cast_path(root)
    if not path.is_file():
        return None, None
    data = _read(path)
    s = rec["source"]
    errors = cast_mod.validate(data, rec["title_slug"], s["revision_id"], s["content_sha256"], _plan_units(plan))
    if errors:
        raise ValueError(f"{path} does not fit the current source: {'; '.join(errors[:8])}")
    return data, _sha_file(path)


AGE_BANDS = ("young", "adult", "elder")    # a roster voice's age band; there is no child voice (a child takes a young one)
RIGHTS_KEYS = ("basis", "licence", "consent", "recorded_by")


def _voice_entries(data: dict):
    """(where, entry) of every narrator and gender slot of every language in a roster document."""
    for lang, block in data.items():
        if not isinstance(block, dict):
            continue
        if isinstance(block.get("narrator"), dict):
            yield f"{lang}.narrator", block["narrator"]
        for gender in cast_mod.GENDERS:
            for i, v in enumerate(block.get(gender) or []):
                if isinstance(v, dict):
                    yield f"{lang}.{gender}[{i}]", v


def check_roster_fields(data: dict, where=None) -> None:
    """The optional traits, archetypes and rights of roster entries: a type error names the entry. A roster without
    them is valid (nothing is required here; auto-cast alone decides what it can propose)."""
    where = where or ROSTER
    for at, v in _voice_entries(data):
        if "traits" in v:
            t = v["traits"]
            if not isinstance(t, dict) or t.get("age") not in AGE_BANDS or not isinstance(t.get("register"), str):
                raise ValueError(f"{where} {at}.traits must be {{age: one of {AGE_BANDS}, register: text}}")
        if "archetypes" in v:
            a = v["archetypes"]
            if not isinstance(a, list) or not all(isinstance(x, str) and x.strip() for x in a):
                raise ValueError(f"{where} {at}.archetypes must be a list of words")
        if "rights" in v:
            r = v["rights"]
            if not isinstance(r, dict) or not all(isinstance(r.get(k), str) for k in RIGHTS_KEYS):
                raise ValueError(f"{where} {at}.rights must give text for {', '.join(RIGHTS_KEYS)}")


def _roster():
    if not Path(ROSTER).is_file():
        raise ValueError(f"the ElevenLabs voice roster {ROSTER} is missing (design §5.2, plan Task 5)")
    data = _read(ROSTER)
    if data.get("schema") != "eav.voices/2" or data.get("engine") != "elevenlabs":
        raise ValueError(f"{ROSTER} is not an eav.voices/2 ElevenLabs roster")
    check_roster_fields(data)
    return data, _sha_file(ROSTER)


def _roster_voice(roster: dict, language: str, label: str) -> dict:
    lang = roster.get(language) or {}
    if label == "narrator":
        v = lang.get("narrator")
    else:
        gender, n = label.rsplit("-", 1)
        slots = lang.get(gender) or []
        v = slots[int(n) - 1] if len(slots) >= int(n) else None
    if not isinstance(v, dict) or not _VOICE_ID.fullmatch(str(v.get("voice_id") or "")):
        raise ValueError(f"{ROSTER} has no chosen {language} voice for {label!r} (an independent review picks it after the "
                         "audition, plan Task 7); nothing was written")
    return {"voice_id": v["voice_id"], "voice_name": v.get("voice_name"), "settings": v.get("settings") or {}}


# ------------------------------------------------------------------ voice assignment (design §5.2)
def _character_lines(plan: dict, cast: dict) -> list:
    """[(scene, speaker, gender, characters)] of every dialogue segment, in story order."""
    chars = cast.get("characters") or {}
    out = []
    for u in _plan_units(plan):
        for seg in (cast.get("units") or {}).get(u["unit_key"]) or []:
            if seg.get("role") != "character":
                continue
            who = seg.get("speaker")
            gender = (chars.get(who) or {}).get("gender")
            if gender not in cast_mod.GENDERS:
                raise ValueError(f"speaker {who!r} of {u['unit_key']} has no gender in cast.json characters")
            out.append((u["unit_key"].rsplit("-", 1)[0], who, gender, len(seg["text"].strip())))
    return out


def assign_speakers(lines: list) -> dict:
    """{speaker: "<gender>-1"|"<gender>-2"} from lines [(scene, speaker, gender, characters)] in story order.
    Per gender: the most dialogue characters takes 1 and the next 2 (ties by first appearance); the rest
    alternate 1, 2, ... in order of first appearance, except that a speaker whose previous line in the same scene
    is by a different, already-assigned same-gender speaker takes the voice those speakers do not use."""
    total, first, gender_of = {}, {}, {}
    for i, (_, who, gender, n) in enumerate(lines):
        total[who] = total.get(who, 0) + n
        first.setdefault(who, i)
        gender_of[who] = gender
    out = {}
    for gender in cast_mod.GENDERS:
        mine = [w for w in first if gender_of[w] == gender]
        ranked = sorted(mine, key=lambda w: (-total[w], first[w]))
        for slot, who in enumerate(ranked[:2], 1):
            out[who] = f"{gender}-{slot}"
        for k, who in enumerate(sorted(ranked[2:], key=lambda w: first[w])):
            votes = {1: 0, 2: 0}
            for i, (scene, w, g, _) in enumerate(lines):
                if w != who:
                    continue
                for j in (i - 1,):       # design §5.2: the previous line in the same scene
                    if 0 <= j < len(lines):
                        s2, w2, g2, _ = lines[j]
                        if s2 == scene and g2 == gender and w2 != who and w2 in out:
                            votes[int(out[w2].rsplit("-", 1)[1])] += 1
            if votes[1] != votes[2]:
                slot = 2 if votes[1] > votes[2] else 1
            else:
                slot = 1 if k % 2 == 0 else 2
            out[who] = f"{gender}-{slot}"
    return out


def assign_voices(root, confirmed=None) -> dict:
    """Write <root>/specs/cast-voices.json once (refused when it exists) and return it. With `confirmed` (the owner's
    confirmed cast proposal, resolved by the integration line) the speakers are the confirmed labels and the file
    records the proposal's sha256; without it the speakers come from assign_speakers, as before."""
    root = Path(root)
    rec, plan, _ = _root_inputs(root)
    out = root / "specs" / "cast-voices.json"
    if out.exists():
        raise ValueError(f"{out} already exists; it is written once per title, so a speaker never changes voice "
                         "(refused to overwrite)")
    cast, cast_sha = _cast(root, rec, plan)
    if cast is None:
        raise ValueError(f"{cast_mod.cast_path(root)} is missing: a title without a cast is narrated by the "
                         "narrator voice alone and needs no cast-voices.json")
    roster, roster_sha = _roster()
    lines = _character_lines(plan, cast)
    data = {"schema": CAST_VOICES_SCHEMA, "title_slug": rec["title_slug"],
            "speakers": assign_speakers(lines), "cast_sha256": cast_sha, "roster_sha256": roster_sha}
    if confirmed is not None:
        from . import autocast
        data["speakers"] = autocast.confirmed_labels(confirmed, plan["language"], roster, roster_sha,
                                                     {who for _, who, _, _ in lines})
        data["cast_proposal_sha256"] = autocast.sha256(confirmed)
    _atomic_write(out, _dump(data))
    return data


# ------------------------------------------------------------------ split-takes (design §7)
def _pieces(sc: dict, language: str, cast_units: dict):
    """(scene text, pieces): each piece one cast segment (or a whole unit without one) located in the scene text."""
    text, _ = scene_text(sc, language)
    pieces, pos = [], 0
    for u in voice_units(sc, {"description": ""}, None, language):
        segs = cast_units.get(u["unit_key"]) or [{"text": u["text"], "role": "narrator"}]
        for i, seg in enumerate(segs):
            body = seg["text"].strip()
            if not body:
                continue
            j = text.find(body, pos)
            if j < 0 or text[pos:j].strip():
                raise ValueError(f"{u['unit_key']} segment {i} is not the next text of scene {sc['scene_id']}")
            role = seg.get("role", "narrator")
            pieces.append({"unit_key": u["unit_key"], "segment": i, "start": j, "end": j + len(body),
                           "role": role, "speaker": seg.get("speaker") if role == "character" else None})
            pos = j + len(body)
    if text[pos:].strip():
        raise ValueError(f"scene {sc['scene_id']} text continues after its last unit: {text[pos:pos + 40]!r}")
    return text, pieces


def _runs(pieces: list, voice_of) -> list:
    runs = []
    for p in pieces:
        v = voice_of(p)
        if runs and (runs[-1]["voice"], runs[-1]["speaker"]) == (v, p["speaker"]):
            runs[-1]["pieces"].append(p)
        else:
            runs.append({"voice": v, "role": p["role"], "speaker": p["speaker"], "pieces": [p]})
    return runs


def _cut_run(text: str, run: dict, cps: float, min_s: float, max_s: float) -> list:
    """A narrator run cut by cut_narration at sentence or paragraph ends: [[pieces]] per take."""
    ps = run["pieces"]
    start, end = ps[0]["start"], ps[-1]["end"]
    after, at = set(), start
    for p in cut_narration(text[start:end], cps, min_s, max_s)[:-1]:
        at += len(p)
        # voice units end at sentence ends, so every cut falls between two pieces (in the whitespace between them)
        i = next((i for i in range(len(ps) - 1) if ps[i]["end"] <= at <= ps[i + 1]["start"]), None)
        if i is None:
            raise ValueError(f"a take cut at character {at} falls inside a voice unit segment")
        after.add(i)
    groups, cur = [], []
    for i, p in enumerate(ps):
        cur.append(p)
        if i in after:
            groups.append(cur)
            cur = []
    groups.append(cur)
    return groups


def cut_narration(run_text: str, cps: float = CPS, min_s: float = MIN_S, max_s: float = MAX_S) -> list:
    """A narrator run's takes, cut only at sentence or paragraph ends; "".join(result) == run_text.
    Integration ruling, 30 Nov 2026: max_s is the hard maximum; a take shorter than min_s only where no cut at
    the same sentence ends keeps every part within min_s..max_s; never a piece under PIECE_MIN_S (8 s) split
    off: it is joined to its neighbour even past max_s, up to CEILING_S (50 s). A single sentence is never cut.
    passages.split_passages cuts first; its cut is rebalanced over the same ends when it breaks these rules."""
    parts = passages.split_passages(run_text, cps=cps, min_s=min_s, max_s=max_s)
    if len(parts) > 1 and any(_part_cost(p, cps, min_s, max_s, len(sentences(p)) == 1) > 0 for p in parts):
        parts = _balanced(run_text, cps, min_s, max_s)
    return parts


def _part_cost(part: str, cps, min_s, max_s, one_sentence: bool) -> float:
    """0 for a take within the rules; else the rank of its miss: short 1e3, joined past max_s 1e5, a piece under
    8 s 1e9, past the 50 s ceiling 1e12."""
    s = len(part.strip()) / cps
    if min_s <= s <= max_s or (one_sentence and s > max_s):
        return 0.0
    if s < PIECE_MIN_S:
        return 1e9 + PIECE_MIN_S - s
    if s < min_s:
        return 1e3 + min_s - s
    if s <= CEILING_S:
        return 1e5 + s - max_s
    return 1e12 + s - CEILING_S


def _balanced(run_text: str, cps: float, min_s: float, max_s: float) -> list:
    """The cut at the sentence ends split_passages uses (passages._chunks) whose takes miss the rules least
    (_part_cost), then lie nearest the middle of min_s..max_s."""
    chunks = [c for c, _ in passages._chunks(run_text)]
    mid = (min_s + max_s) / 2

    def cost(i, j):
        part = "".join(chunks[i:j])
        return _part_cost(part, cps, min_s, max_s, j - i == 1) + ((len(part.strip()) / cps - mid) / max_s) ** 2
    best = [0.0] + [math.inf] * len(chunks)
    back = [0] * (len(chunks) + 1)
    for j in range(1, len(chunks) + 1):
        for i in range(j):
            c = best[i] + cost(i, j)
            if c < best[j]:
                best[j], back[j] = c, i
    cuts, j = [], len(chunks)
    while j:
        cuts.append(j)
        j = back[j]
    edges = [0] + cuts[::-1]
    out = ["".join(chunks[a:b]) for a, b in zip(edges, edges[1:])]
    if "".join(out) != run_text:
        raise ValueError("the balanced take cut does not join back to the run text")
    return out


def scene_takes(sc: dict, lang: str, cast_units: dict, voice_of, cps: float, min_s=MIN_S, max_s=MAX_S) -> list:
    """The takes of one scene exactly as split_takes writes them (pure): each take's text, its `join_before` (the
    whitespace between two takes, never voiced) and its `chars` (the characters an order bills). `voice_of(piece)` is
    the voice label of a piece (narrator for every piece without a cast)."""
    text, pieces = _pieces(sc, lang, cast_units)
    takes, prev_end, n = [], 0, 0
    for run in _runs(pieces, voice_of):
        groups = _cut_run(text, run, cps, min_s, max_s) if run["voice"] == "narrator" else [run["pieces"]]
        for g in groups:
            n += 1
            a, b = g[0]["start"], g[-1]["end"]
            takes.append({"take_id": f"{sc['scene_id']}-t{n:02d}", "scene": sc["scene_id"],
                          "voice": run["voice"], "role": run["role"], "speaker": run["speaker"],
                          "spans": [{"unit_key": p["unit_key"], "segment": p["segment"]} for p in g],
                          "join_before": text[prev_end:a], "text": text[a:b], "chars": b - a,
                          "est_s": round((b - a) / cps, 1)})
            prev_end = b
    if "".join(t["join_before"] + t["text"] for t in takes) + text[prev_end:] != text:
        raise ValueError(f"the takes of {sc['scene_id']} do not join back to its text")
    return takes


def split_takes(root, target: str, out, min_s=MIN_S, max_s=MAX_S, cps=None, title=None, author=None,
                closing=None) -> dict:
    """Write <out>/<take_id>.txt, <out>/frames/{title,author,closing}.txt and <out>/takes-plan.json (refused when
    any of them exists) and return the plan."""
    root, out = Path(root), Path(out)
    rec, plan, source = _root_inputs(root)
    lang = plan["language"]
    if cps is None:                      # the narrator's measured rate for this title's language (roster)
        cps = narrator_cps(lang)
    if not (0 < min_s <= max_s) or not cps > 0:
        raise ValueError("--min-s, --max-s and --cps must be positive with min <= max")
    scenes = _film_scenes(plan, target)
    cast, cast_sha = _cast(root, rec, plan)
    roster, roster_sha = _roster()
    speakers, cv_sha = {}, None
    if cast is not None:
        cv_path = root / "specs" / "cast-voices.json"
        if not cv_path.is_file():
            raise ValueError(f"{cv_path} is missing: run split-takes {target} --root {root} --assign-voices first")
        cv = _read(cv_path)
        if cv.get("schema") != CAST_VOICES_SCHEMA or cv.get("cast_sha256") != cast_sha:
            raise ValueError(f"{cv_path} was assigned for another cast.json (cast_sha256 differs); the owner "
                             "decides whether the voices are reassigned")
        speakers, cv_sha = cv.get("speakers") or {}, _sha_file(cv_path)

    def voice_of(p):
        if p["role"] != "character":
            return "narrator"
        if p["speaker"] not in speakers:
            raise ValueError(f"speaker {p['speaker']!r} ({p['unit_key']}) has no voice in cast-voices.json")
        return speakers[p["speaker"]]

    takes = []
    for sc in scenes:
        takes += scene_takes(sc, lang, (cast or {}).get("units") or {}, voice_of, cps, min_s, max_s)
    labels = ["narrator"] + sorted({t["voice"] for t in takes} - {"narrator"})
    voices = {label: _roster_voice(roster, lang, label) for label in labels}
    frames = _frames(root, source, lang, title, author, closing)
    files = {out / f"{t['take_id']}.txt": t["text"] + "\n" for t in takes}
    files.update({out / "frames" / f"{k}.txt": v + "\n" for k, v in frames.items()})
    data = {"schema": PLAN_SCHEMA, "job_draft": f"narration-elevenlabs-{uuid.uuid4().hex[:8]}",
            "title_slug": rec["title_slug"], "edition_id": rec["source"].get("edition_id"),
            "source_revision": rec["source"].get("revision_id"), "source_sha256": rec["source"].get("content_sha256"),
            "target": target, "language": lang, "model": MODEL,
            "voices": voices, "min_s": min_s, "max_s": max_s, "cps": cps, "takes": takes,
            "frames": [{"take_id": f"frame-{k}", "frame": k, "voice": "narrator", "text": v, "chars": len(v)}
                       for k, v in frames.items()],
            "cast_sha256": cast_sha, "cast_voices_sha256": cv_sha, "roster_sha256": roster_sha}
    files[out / "takes-plan.json"] = _dump(data)
    clash = [str(p) for p in files if p.exists()]
    if clash:
        raise ValueError(f"{', '.join(clash[:3])} already exist; take scripts and plans are never overwritten "
                         "(refused to overwrite). Pass an empty --out folder")
    for path, body in files.items():
        _atomic_write(path, body)
    return data


def _frames(root, source, lang, title, author, closing) -> dict:
    """The spoken title, author and closing, exactly as recorded or given (integration ruling, 30 Nov 2026): no
    invented default and no added end mark. The title and author come from the source when it names them;
    --closing is always required."""
    units = source.get("units") or []
    title = title if title is not None else (source.get("title") or (units[0].get("title") if units else None))
    author = author if author is not None else (source.get("author") or (units[0].get("author") if units else None))
    missing = [k for k, v in (("title", title), ("author", author), ("closing", closing)) if not str(v or "").strip()]
    if missing:
        raise ValueError(f"no text for the spoken {', '.join(missing)}: pass "
                         + " ".join(f"--{k} \"<exact words>\"" for k in missing)
                         + " (never invented; the source does not name it)")
    return {"title": title, "author": author, "closing": closing}


# ------------------------------------------------------------------ the credit ledger (design §6)
def _load(path) -> dict:
    path = Path(path)
    if not path.exists():
        return {"schema": LEDGER_SCHEMA, "rows": [], "batches": []}
    data = _read(path)
    if data.get("schema") != LEDGER_SCHEMA:
        raise ValueError(f"{path} is not an {LEDGER_SCHEMA} ledger")
    return data


def _lock(path):
    """The ledger lock of eav.budget (an fcntl lock on <ledger>.lock, re-entrant in one process)."""
    return _AllowanceLedger(Path(path)).locked()


def ledger_key(model: str, voice_id: str, settings: dict, script: str) -> str:
    blob = json.dumps({"model": model, "voice_id": voice_id, "settings": settings or {}, "script": script},
                      ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def script_sha256(script: str) -> str:
    """sha256 of the script as sent and billed: the tagged file's text without its outer whitespace."""
    return hashlib.sha256(script.strip().encode("utf-8")).hexdigest()


def words_sha256(script: str, source: str = None) -> str:
    """sha256 of the words alone: the script with every [tag] stripped (eav.take.strip_tags; a bracket run the book
    text itself has at that place is kept) and whitespace normalised. The same words tagged differently match."""
    return hashlib.sha256(_norm(strip_tags(script, source)).encode("utf-8")).hexdigest()


def _identity(r: dict) -> tuple:
    """A take across every split of the same title and edition (review C1): never the random job_draft."""
    return (r.get("title"), r.get("edition_id"), r["take_id"], r["voice"])


def _scripts(plan: dict, scripts) -> list:
    """[(entry, script)] for every plan take and frame whose tagged script is in `scripts`, in plan order.
    The script sent to ElevenLabs (and billed) is the file's text without its outer whitespace."""
    d = Path(scripts)
    if not d.is_dir():
        raise ValueError(f"--scripts {d} is not a folder")
    found, known = [], set()
    for t in plan.get("takes") or []:
        p = d / f"{t['take_id']}.txt"
        known.add(p.resolve())
        if p.is_file():
            found.append((t, p.read_text(encoding="utf-8").strip()))
    for f in plan.get("frames") or []:
        p = d / "frames" / f"{f['frame']}.txt"
        known.add(p.resolve())
        if p.is_file():
            found.append((f, p.read_text(encoding="utf-8").strip()))
    stray = sorted(p.name for p in list(d.glob("*.txt")) + list(d.glob("frames/*.txt")) if p.resolve() not in known)
    if stray:
        raise ValueError(f"{', '.join(stray[:5])} in {d} are not takes of this plan")
    if not found:
        raise ValueError(f"no tagged script of this plan in {d}")
    return found


_OPEN_SOFTLY = re.compile(r"^(\s*)\[softly\]", re.IGNORECASE)


def check_scripts(plan: dict, found: list) -> None:
    """Every tagged script holds its take's words exactly and the tag rules (passages.check_passage_scripts);
    consecutive takes of one narrator run are checked together, so a mood tag is carried across their seam.
    A dialogue take may open on [softly] (integration ruling, 30 Nov: the tender mood of design §5.2); a narrator
    take keeps the voice rule (never open on a bare [softly])."""
    groups = []
    for entry, script in found:
        g = groups[-1] if groups else None
        if (g and "scene" in entry and "scene" in g[-1][0] and entry["scene"] == g[-1][0]["scene"]
                and (entry["voice"], entry["speaker"]) == (g[-1][0]["voice"], g[-1][0]["speaker"])
                and _adjacent(plan, g[-1][0], entry)):
            g.append((entry, script))
        else:
            groups.append([(entry, script)])
    for g in groups:
        text = g[0][0]["text"] + "".join(e["join_before"] + e["text"] for e, _ in g[1:])
        ids = ", ".join(e["take_id"] for e, _ in g)
        checked = [s for _, s in g]
        if g[0][0].get("role") == "character":   # the same tag count, a mood other than the refused bare softly
            checked[0] = _OPEN_SOFTLY.sub(r"\1[softly-dialogue]", checked[0], count=1)
        try:
            plain = passages.check_passage_scripts(text, checked)
        except ValueError as e:
            raise ValueError(f"take(s) {ids}: {e}") from None
        for (entry, script), got in zip(g, plain):
            if _norm(got) != _norm(entry["text"]) or _norm(strip_tags(script, entry["text"])) != _norm(entry["text"]):
                raise ValueError(f"take {entry['take_id']}: the words differ from the take's text (exact-text check)")


def _adjacent(plan, a, b) -> bool:
    ids = [t["take_id"] for t in plan.get("takes") or []]
    return a["take_id"] in ids and b["take_id"] in ids and ids.index(b["take_id"]) == ids.index(a["take_id"]) + 1


def _redo(items) -> dict:
    out = {}
    for item in items or []:
        tid, sep, reason = item.partition("=")
        if not sep or not tid.strip() or not reason.strip():
            raise ValueError(f"--redo {item!r}: write TAKE_ID=<voicecheck codes> or TAKE_ID=owner:<note>")
        out[tid.strip()] = reason.strip()
    return out


def _last_usage(rows) -> float | None:
    """The account usage recorded by the latest settle (usage_after), or None."""
    done = [r for r in rows if r.get("usage_after") is not None and r.get("settled_at")]
    return max(done, key=lambda r: r["settled_at"])["usage_after"] if done else None


def _close_batch(data: dict, n) -> dict | None:
    """Evaluate batch n once none of its rows is open: settled, mismatch (over 2%) or released (nothing
    generated). Returns the batch when it was closed now."""
    batch = next((b for b in data["batches"] if b["batch"] == n), None)
    mine = [r for r in data["rows"] if r.get("batch") == n]
    if batch is None or batch.get("status") != "open" or any(r["status"] in OPEN for r in mine):
        return None
    done = [r for r in mine if r["status"] == "generated"]
    if not done:
        batch.update(status="released", settled_at=_now())
        return batch
    billed = sum(r["chars"] for r in done)
    settled = sum(r["credits"] for r in done)
    diff = abs(settled - billed) / billed if billed else 0.0
    batch.update(billed_chars=billed, settled_credits=settled, difference=round(diff, 4),
                 status="mismatch" if diff > MISMATCH else "settled", settled_at=_now())
    return batch


def _this_month_usage(rows) -> float | None:
    """The account usage of the latest settle when that settle is from the current UTC month, else None: after the
    monthly reset an earlier month's usage says nothing about what the account has left now."""
    done = [r for r in rows if r.get("usage_after") is not None and r.get("settled_at")]
    last = max(done, key=lambda r: r["settled_at"]) if done else None
    return last["usage_after"] if last and str(last["settled_at"])[:7] == _now()[:7] else None


def _bind_order(order, plan, plan_sha, plan_path, redo, found):
    """(order document, its sha256, the --redo map to use) for `reserve(..., order=)`; ValueError, nothing written, for an
    order make did not write (narrorder.load), another plan, title, edition, job draft or language, a script of a take
    the order does not name, or a --redo that differs from the order's reasons. It only reads."""
    from . import narrorder   # only an order-bound reserve imports it (narrorder imports this module)
    doc, osha = narrorder.load(order)
    tag = f"order {Path(order).name} ({osha[:12]})"
    tp = doc["takes_plan"]
    if tp["sha256"] != plan_sha:
        raise ValueError(f"{tag} was made for takes plan {tp['sha256'][:12]}, but {plan_path} is {plan_sha[:12]}: the plan "
                         "changed after the order; make writes a new order")
    for k, want in (("title_slug", plan["title_slug"]), ("edition_id", plan["edition_id"]), ("job_draft", plan["job_draft"])):
        have = tp["job_draft"] if k == "job_draft" else doc[k]
        if have != want:
            raise ValueError(f"{tag} is for {k} {have!r}, not {want!r}")
    if plan.get("language") and plan["language"] != doc["lang"]:
        raise ValueError(f"{tag} is for language {doc['lang']!r}, not {plan['language']!r}")
    named = {t["take_id"]: t for t in doc["takes"]}
    stray = sorted(e["take_id"] for e, _ in found if e["take_id"] not in named)
    if stray:
        raise ValueError(f"{tag} does not name {', '.join(stray)}, which has a tagged script: a take outside the order "
                         "is never reserved")
    want = {tid: t["reason"] for tid, t in named.items() if t["reason"] != "first"}
    if redo and dict(redo) != want:
        raise ValueError(f"--redo {dict(redo)} differs from the reasons of {tag} ({want}); leave --redo out and the "
                         "order's reasons apply")
    return doc, osha, want


def monthly_credits(rates: dict) -> int:
    """The plan's monthly credits from rates.json `elevenlabs_monthly_credits`; never defaulted (fail closed)."""
    v = rates.get("elevenlabs_monthly_credits") if isinstance(rates, dict) else None
    if type(v) is not int or not 0 < v <= MAX_MONTHLY_CREDITS:
        raise ValueError("rates.json elevenlabs_monthly_credits must be a whole number of credits above 0 and at most "
                         f"{MAX_MONTHLY_CREDITS} (read it from account_get_usage), got {v!r}")
    return v


def reserve(ledger, plan_path, scripts, remaining: int, redo=None, explain=None, reset_confirmed=False, *,
            monthly_credits: int, order=None, spoken=None, owner_round=None, lang=None) -> dict:
    """Reserve one row per tagged script not yet generated; refused (ValueError, nothing written) as the module
    docstring lists. Returns {"batch", "chars", "rows", "kept", "open", "remaining", "new"}.

    `order`: the path of a narration order make wrote (narrorder). It only narrows the reserve: the order's sha256 must be
    the one recorded when it was written, its plan, title, edition and job draft this plan's, every take with a script one
    it names at the round it names, the --redo reasons its own (omitted: the order's apply), and the batch's tagged
    characters plus the order's rows still open at most its `max_credits`. Each new row carries `order_sha256`. Nothing is
    issued or generated by it; without it this function is unchanged.

    `spoken`: a eav.spoken-forms/1 document (eav.spoken). A take it names is sent with its spoken forms applied
    (eav.spoken.apply): the row's key and billed `chars` are of that sent text, and the row records
    `spoken` {forms, forms_sha256, sent_script_sha256}; `script_sha256` and `words_sha256` stay those of the tagged
    script, whose words the exact-text check still holds to the book (issue, settle and import-take match on it).

    `owner_round`: {take_id: the owner's own words approving one more take} (eleven reserve --owner-round). After
    MAX_ROUND takes no more are ordered; when the owner approves another take of that line (credits), this lets exactly one
    take past the cap for each take id it names (the next round only), and the row records `owner_round` with those
    words. The take must also be a --redo. Without it the cap is unchanged.

    `lang` (opt-in, `--lang`): the global spoken forms of that language (references/spoken-forms-<lang>.json) are applied
    too, after the take's own (eav.spoken.for_take_with_global); `eleven spoken --lang` prints the same text."""
    plan_bytes = Path(plan_path).read_bytes()
    plan = json.loads(plan_bytes)
    if plan.get("schema") != PLAN_SCHEMA:
        raise ValueError(f"{plan_path} is not an {PLAN_SCHEMA} takes plan")
    for k in ("title_slug", "edition_id", "job_draft"):
        if not plan.get(k):
            raise ValueError(f"{plan_path} has no {k}; split the takes again with this version of split-takes")
    if isinstance(remaining, bool) or not isinstance(remaining, int) or remaining < 0:
        raise ValueError("--remaining must be the account's remaining credits, a whole number >= 0")
    redo = dict(redo or {})
    owner_round = {k: v for k, v in (owner_round or {}).items()}
    for tid, words in owner_round.items():
        if not str(words).strip():
            raise ValueError(f"--owner-round {tid}: give the owner's own words approving the extra take")
        if tid not in redo:
            raise ValueError(f"--owner-round {tid} needs --redo {tid}=owner:<note> as well")
    found = _scripts(plan, scripts)
    check_scripts(plan, found)
    order_doc = order_sha = order_takes = None
    if order is not None:
        plan_sha0 = hashlib.sha256(plan_bytes).hexdigest()
        order_doc, order_sha, redo = _bind_order(order, plan, plan_sha0, plan_path, redo, found)
        order_takes = {t["take_id"]: t for t in order_doc["takes"]}
    model = plan.get("model") or MODEL
    want = []
    for entry, script in found:
        v = (plan.get("voices") or {}).get(entry["voice"])
        if not v or not _VOICE_ID.fullmatch(str(v.get("voice_id") or "")):
            raise ValueError(f"take {entry['take_id']}: the plan has no voice id for {entry['voice']!r}")
        forms = (spoken_mod.for_take_with_global(spoken, entry["take_id"], script, lang) if lang
                 else spoken_mod.for_take(spoken, entry["take_id"]))
        sent = spoken_mod.apply(script, forms, entry["take_id"]) if forms else script
        sp = ({"forms": [{k: f[k] for k in ("book", "spoken")} for f in forms],
               "forms_sha256": spoken_mod.forms_sha256(forms), "sent_script_sha256": script_sha256(sent),
               "sent_chars": len(sent)} if forms else None)
        want.append((entry, script, v, ledger_key(model, v["voice_id"], v.get("settings") or {}, sent), sp))
    named = {e["take_id"] for e, *_ in want}
    unbound = sorted({f["take_id"] for f in (spoken or {}).get("forms") or []} & named - {
        e["take_id"] for e, _, _, _, sp in want if sp})
    if unbound:
        raise ValueError(f"spoken forms of {', '.join(unbound)} were not applied")
    unknown = sorted(set(redo) - named)
    if unknown:
        raise ValueError(f"--redo names {', '.join(unknown)}, which has no tagged script in {scripts}")
    plan_sha = hashlib.sha256(plan_bytes).hexdigest()
    with _lock(ledger):
        data = _load(ledger)
        rows, batches = data["rows"], data["batches"]
        used = _this_month_usage(rows)
        if used is not None and remaining > monthly_credits - used and not reset_confirmed:
            raise ValueError(f"--remaining {remaining} is above the {monthly_credits - used:g} the last settle left "
                             f"({monthly_credits} monthly credits less usage {used:g}): stale input. Read "
                             "account_get_usage again; after the monthly reset (the date account_get_usage shows) pass "
                             "--reset-confirmed (a settle from an earlier month needs neither)")
        blocked = [b for b in batches if b.get("status") == "mismatch"]
        if blocked and not (explain and explain.strip()):
            b = blocked[0]
            raise ValueError(f"batch {b['batch']} settled {b['settled_credits']:g} credits for {b['billed_chars']} "
                             f"billed characters ({b['difference']:.1%}, over {MISMATCH:.0%}); explain it before the "
                             "next reserve: rerun with --explain \"<why>\"")
        refused, new, kept, released = [], [], [], []
        for entry, script, v, key, sp in want:
            tid = entry["take_id"]
            me = (plan["title_slug"], plan["edition_id"], tid, entry["voice"])
            same = [r for r in rows if _identity(r) == me]
            issued = [r for r in same if r["status"] == "issued"]
            if issued:
                refused.append(f"{tid} was issued at {issued[0]['issued_at']} (script {issued[0]['script_sha256'][:12]}) "
                               "and never settled: possibly generated: settle with the actual credits shown in "
                               "ElevenLabs history, or release with --reason")
                continue
            if any(r["key"] == key and r["status"] == "reserved" for r in same):
                if order_doc and not any(r["key"] == key and r["status"] == "reserved" and r.get("order_sha256") == order_sha
                                         for r in same):
                    refused.append(f"{tid} is already reserved outside this order: release it before reserving it under "
                                   f"order {Path(order).name}")
                    continue
                kept.append(tid)
                continue
            done = [r for r in same if r["status"] == "generated"]
            # the same script in the same voice is "already generated" only within this title and edition: another
            # title saying the same words (a shared author or closing frame) owns its own take and ledger rows
            key_done = any(r["key"] == key and r["status"] == "generated" and r.get("title") == plan["title_slug"]
                           and r.get("edition_id") == plan["edition_id"] for r in rows)
            words = words_sha256(script, entry["text"])
            moved = [r for r in rows if r["take_id"] != tid and r["status"] in ("generated", "issued")
                     and r.get("title") == plan["title_slug"] and r["voice"] == entry["voice"]
                     and r.get("words_sha256") == words]  # the same words, renumbered by another split
            if moved and tid not in redo:
                refused.append(f"{tid}: the same words in the {entry['voice']} voice were already "
                               f"{moved[0]['status']} as take {moved[0]['take_id']} ({moved[0]['job_draft']}); a new "
                               f"take needs --redo {tid}=<voicecheck codes> or {tid}=owner:<note>")
                continue
            rnd = max(len(done), sum(r["status"] == "generated" for r in moved)) + 1
            redo_of = {"take_id": moved[-1]["take_id"], "job_draft": moved[-1]["job_draft"]} if moved else None
            if key_done or done or moved:
                if tid not in redo:
                    refused.append(f"{tid} is already generated (round {len(done)}); a new take needs "
                                   f"--redo {tid}=<voicecheck codes> or {tid}=owner:<note>")
                    continue
                granted = sum(1 for r in same if r.get("owner_round")) + (1 if tid in owner_round else 0)
                if rnd > MAX_ROUND + granted:
                    refused.append(f"{tid} would reach round {rnd}: at most {MAX_ROUND} takes; one more needs the owner's own words (--owner-round)")
                    continue
                reason = f"redo:{redo[tid]}"
            elif tid in redo:
                refused.append(f"--redo {tid}: it has never been generated")
                continue
            else:
                reason = "first"
            if order_doc and rnd != order_takes[tid]["round"]:
                refused.append(f"{tid} would be round {rnd}, but order {Path(order).name} names round "
                               f"{order_takes[tid]['round']}")
                continue
            released += [r for r in same if r["status"] == "reserved"]   # an edited script replaces its reservation
            new.append({"key": key, "title": plan["title_slug"], "edition_id": plan["edition_id"],
                        "source_revision": plan.get("source_revision"), "source_sha256": plan.get("source_sha256"),
                        "takes_plan_sha256": plan_sha, "job_draft": plan["job_draft"], "take_id": tid,
                        "voice": entry["voice"], "voice_id": v["voice_id"], "settings": v.get("settings") or {},
                        "model": model, "script_sha256": script_sha256(script), "words_sha256": words,
                        "redo_of": redo_of, **({"spoken": sp} if sp else {}),
                        "chars": sp["sent_chars"] if sp else len(script), "estimate": None, "credits": None, "flow_id": None,
                        "session_id": None, "generation_id": None, "at": _now(), "issued_at": None,
                        "settled_at": None, "usage_after": None, "reason": reason, "round": rnd,
                        **({"owner_round": owner_round[tid]} if tid in owner_round and rnd > MAX_ROUND else {}),
                        "status": "reserved"})
        if refused:
            raise ValueError("; ".join(refused) + ". Nothing was reserved")
        chars = sum(r["chars"] for r in new)
        gone = {id(r) for r in released}
        open_now = sum(r["chars"] for r in rows if r["status"] in OPEN and id(r) not in gone) + chars
        if open_now > remaining - FLOOR:
            raise ValueError(f"open reservations would be {open_now} credits, above the {remaining} remaining less "
                             f"the {FLOOR} floor ({remaining - FLOOR}); nothing was reserved. Reserve a smaller "
                             "batch, or wait for the monthly reset")
        if order_doc:
            held = sum(r["chars"] for r in rows if r.get("order_sha256") == order_sha and r["status"] in OPEN
                       and id(r) not in gone)
            if held + chars > order_doc["max_credits"]:
                raise ValueError(f"order {Path(order).name} allows {order_doc['max_credits']} credits; this batch's {chars} "
                                 f"tagged characters on top of the order's {held} already open would be {held + chars}: "
                                 "nothing was reserved. Shorten the tags or ask make for a new order")
            for r in new:
                r["order_sha256"] = order_sha
        for b in blocked:
            b.update(status="explained", explanation=explain.strip(), explained_at=_now())
        n = max((b["batch"] for b in batches), default=0) + 1
        for r in released:
            r.update(status="released", released_at=_now(), release_reason=f"script edited (batch {n})")
        for r in new:
            r["batch"] = n
        rows += new
        if new:
            batches.append({"batch": n, "at": _now(), "job_draft": plan["job_draft"], "remaining": remaining,
                            "reset_confirmed": bool(reset_confirmed), "monthly_credits": monthly_credits, "chars": chars,
                            "takes": [r["take_id"] for r in new], "status": "open"})
        for b in {r["batch"] for r in released}:
            _close_batch(data, b)
        _atomic_write(ledger, _dump(data))
    return {"batch": n if new else None, "chars": chars, "rows": len(new), "kept": kept, "open": open_now,
            "remaining": remaining, "new": [(r["take_id"], r["script_sha256"]) for r in new]}


def _number(value, what):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
        raise ValueError(f"{what} must be a finite number >= 0, got {value!r}")
    return value


def _sha_arg(script=None, sha=None) -> str:
    if bool(script) == bool(sha):
        raise ValueError("pass exactly one of --script <the tagged script file sent> and --script-sha256 <hex>")
    if script:
        return script_sha256(Path(script).read_text(encoding="utf-8"))
    if not re.fullmatch(r"[0-9a-f]{64}", sha):
        raise ValueError("--script-sha256 must be 64 lowercase hex characters")
    return sha


def _open_row(rows, take_id, sha, job_draft=None, key=None, states=None):
    """The one open row of the take whose script hash (and key, when given) matches; refused otherwise."""
    states = states or OPEN
    hits = [r for r in rows if r["take_id"] == take_id and r["status"] in states and r["script_sha256"] == sha
            and (job_draft is None or r["job_draft"] == job_draft) and (key is None or r["key"] == key)]
    if not hits:
        theirs = [r["script_sha256"][:12] for r in rows if r["take_id"] == take_id and r["status"] in states]
        raise ValueError(f"no open reservation for take {take_id} with script sha256 {sha[:12]}"
                         + (f" (open: {', '.join(theirs)})" if theirs else "") + "; reserve before generating")
    if len(hits) > 1:
        raise ValueError(f"take {take_id} is reserved for {', '.join(r['job_draft'] for r in hits)}: pass "
                         "--job-draft")
    return hits[0]


def issue(ledger, take_id, script=None, sha=None, job_draft=None, key=None) -> dict:
    """Mark a reservation issued, immediately before the ElevenLabs call (review I1): from then on reserve never
    offers it again; it is settled with the credits ElevenLabs shows, or released with a reason."""
    sha = _sha_arg(script, sha)
    with _lock(ledger):
        data = _load(ledger)
        row = _open_row(data["rows"], take_id, sha, job_draft, key, states=("reserved",))
        row.update(status="issued", issued_at=_now())
        _atomic_write(ledger, _dump(data))
    return row


def release(ledger, take_id, reason, script=None, sha=None, job_draft=None, key=None) -> dict:
    """Release an open (reserved or issued) row, with the operator's reason (an issued one only after ElevenLabs
    history shows no generation)."""
    if not str(reason or "").strip():
        raise ValueError("--reason is required: say why (for an issued take: what ElevenLabs history shows)")
    sha = _sha_arg(script, sha)
    with _lock(ledger):
        data = _load(ledger)
        row = _open_row(data["rows"], take_id, sha, job_draft, key)
        row.update(status="released", released_at=_now(), release_reason=reason.strip())
        _close_batch(data, row["batch"])
        _atomic_write(ledger, _dump(data))
    return row


def settle(ledger, take_id, generation_id, flow_id, session_id, credits, usage_after, job_draft=None,
           script=None, sha=None, key=None) -> dict:
    """Mark the open reservation of the generated script (take id + script sha256, review I2) generated with the
    credits the account billed. Returns the row and, when this settles the batch's last open row, the batch
    (status "settled", or "mismatch" over 2%)."""
    _number(credits, "--credits")
    _number(usage_after, "--usage-after")
    for v, what in ((generation_id, "--generation-id"), (flow_id, "--flow-id"), (session_id, "--session-id")):
        if not str(v or "").strip():
            raise ValueError(f"{what} is required")
    sha = _sha_arg(script, sha)
    with _lock(ledger):
        data = _load(ledger)
        rows = data["rows"]
        if any(r.get("generation_id") == generation_id for r in rows):
            raise ValueError(f"generation {generation_id} is already settled on the ledger; never settled twice")
        row = _open_row(rows, take_id, sha, job_draft, key)
        row.update(status="generated", credits=credits, generation_id=generation_id, flow_id=flow_id,
                   session_id=session_id, usage_after=usage_after, settled_at=_now())
        batch = _close_batch(data, row["batch"])
        _atomic_write(ledger, _dump(data))
    return {"row": row, "batch": batch}


def spoken_text(spoken_path, scripts, take_id, lang=None) -> tuple:
    """(text to send, its script_sha256, forms) for take_id: the tagged script's text (outer whitespace stripped) with
    the take's spoken forms applied (and, with `lang`, the global forms its script holds), exactly as `reserve
    --spoken-forms` (with the same --lang) keyed and billed it."""
    doc = spoken_mod.load(spoken_path)
    if doc is None:
        raise ValueError(f"--spoken-forms {spoken_path} is not a file")
    p = Path(scripts) / f"{take_id}.txt"
    if not p.is_file():
        raise ValueError(f"no tagged script {p}")
    script = p.read_text(encoding="utf-8").strip()
    forms = (spoken_mod.for_take_with_global(doc, take_id, script, lang) if lang else spoken_mod.for_take(doc, take_id))
    if not forms:
        raise ValueError(f"{spoken_path} names no spoken form for {take_id}: send the tagged script as it is")
    text = spoken_mod.apply(script, forms, take_id)
    return text, script_sha256(text), forms


def status(ledger) -> dict:
    data = _load(ledger)
    rows = data["rows"]
    return {"open": [(r["take_id"], r["status"], r["script_sha256"], r["job_draft"]) for r in rows
                     if r["status"] in OPEN],
            "open_chars": sum(r["chars"] for r in rows if r["status"] in OPEN),
            "generated": sum(r["status"] == "generated" for r in rows),
            "credits": sum(r["credits"] or 0 for r in rows if r["status"] == "generated"),
            "last_usage": _last_usage(rows),
            "blocked": [b["batch"] for b in data["batches"] if b.get("status") == "mismatch"]}


# ------------------------------------------------------------------ CLI (cli.py holds only the parsers)
def _confirmed_cast(root):
    """The owner's confirmed cast proposal (the whole document, `chosen` applied) when the title has one, None when it
    has no cast proposal (the speakers then come from assign_speakers, as before, or from an existing cast). A cast
    that is only proposed is refused naming the owner's command: a proposal never casts anyone."""
    from . import cli, makeinputs
    rec = cli._record(root)
    try:
        doc = makeinputs.require(rec, rec.root, "cast", whole=True)
    except makeinputs.Unconfirmed as e:
        raise ValueError(f"{e}; owner runs: {e.command}") from None
    return None if doc is None or (doc.get("proposed") or {}).get("source") == "existing" else doc


def cmd_split_takes(args):
    if args.assign_voices:
        data = assign_voices(args.root, confirmed=_confirmed_cast(args.root))
        print(f"Wrote {Path(args.root) / 'specs' / 'cast-voices.json'}: "
              + ", ".join(f"{k} {v}" for k, v in sorted(data["speakers"].items(), key=lambda kv: kv[1])))
        return
    if not args.target or not args.out:
        raise ValueError("split-takes needs a target film-NN and --out <empty folder> (or --assign-voices)")
    data = split_takes(args.root, args.target, args.out, args.min_s, args.max_s, args.cps, args.title,
                       args.author, args.closing)
    t = data["takes"]
    print(f"Wrote {len(t)} take script(s) ({sum(x['role'] == 'narrator' for x in t)} narrator, "
          f"{sum(x['role'] != 'narrator' for x in t)} dialogue), 3 frame scripts and takes-plan.json "
          f"({data['job_draft']}) to {args.out}, {sum(x['chars'] for x in t)} characters before tags. Next: tag each "
          "script (references/earnalism-voice.md), then eleven reserve")


def cmd_eleven(args):
    c = args.eleven_command
    if c == "reserve":
        rates = json.loads(Path(args.rates).read_text(encoding="utf-8"))
        r = reserve(args.ledger, args.plan, args.scripts, args.remaining, _redo(args.redo), args.explain,
                    args.reset_confirmed, monthly_credits=monthly_credits(rates), order=getattr(args, "order", None),
                    spoken=spoken_mod.load(args.spoken_forms) if getattr(args, "spoken_forms", None) else None,
                    owner_round=_redo(getattr(args, "owner_round", None)), lang=getattr(args, "lang", None))
        kept = f"; {len(r['kept'])} reserved earlier and not issued, kept" if r["kept"] else ""
        print(f"Reserved {r['rows']} take(s) in batch {r['batch']}: {r['chars']} billed characters{kept}. Open "
              f"reservations {r['open']} of the {r['remaining']} remaining less the {FLOOR} floor.")
        for tid, sha in r["new"]:
            print(f"  {tid} script_sha256 {sha}")
        print("Next: for each take, eleven issue immediately before its one ElevenLabs call (generations_count 1), "
              "then eleven settle with the credits shown"
              + ("; a take with spoken forms is sent as `eleven spoken` prints it" if getattr(args, "spoken_forms", None) else ""))
    elif c == "spoken":
        text, sha, forms = spoken_text(args.spoken_forms, args.scripts, args.take, getattr(args, "lang", None))
        if args.out:
            out = Path(args.out)
            if out.resolve().parent == Path(args.scripts).resolve():
                raise ValueError("--out must be outside the scripts folder (reserve reads every .txt there as a take)")
            out.write_text(text + "\n", encoding="utf-8")
        print(text)
        print(f"# {args.take}: {len(text)} characters, sent_script_sha256 {sha}, {len(forms)} spoken form(s)")
    elif c in ("issue", "release", "settle"):
        common = dict(script=args.script, sha=args.script_sha256, job_draft=args.job_draft, key=args.key)
        if c == "issue":
            row = issue(args.ledger, args.take, **common)
            print(f"Issued {args.take} ({row['job_draft']}, script {row['script_sha256'][:12]}): it is never offered "
                  "again; settle it with the credits ElevenLabs shows, or release it with --reason")
        elif c == "release":
            row = release(args.ledger, args.take, args.reason, **common)
            print(f"Released {args.take} ({row['job_draft']}, script {row['script_sha256'][:12]}): {args.reason}")
        else:
            r = settle(args.ledger, args.take, args.generation_id, args.flow_id, args.session_id, args.credits,
                       args.usage_after, **common)
            print(f"Settled {args.take}: {r['row']['credits']:g} credits for {r['row']['chars']} billed characters.")
            b = r["batch"]
            if b and b["status"] == "mismatch":
                print(f"Batch {b['batch']} settled {b['settled_credits']:g} credits for {b['billed_chars']} billed "
                      f"characters ({b['difference']:.1%}), over 2%: the next reserve is blocked until --explain")
            elif b:
                print(f"Batch {b['batch']} settled within 2% ({b['difference']:.1%}).")
    else:
        s = status(args.ledger)
        print(f"{len(s['open'])} open reservation(s), {s['open_chars']} characters; {s['generated']} generated, "
              f"{s['credits']:g} credits settled; last usage {s['last_usage']}; blocked batches: "
              f"{s['blocked'] or 'none'}")
        for tid, st, sha, draft in s["open"]:
            print(f"  {tid} {st} script_sha256 {sha} {draft}")
