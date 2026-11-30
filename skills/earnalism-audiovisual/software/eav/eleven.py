"""ElevenLabs narration: take planning (`split-takes`) and the credit ledger (`eleven reserve|settle|status`).

Owner decisions of 30 Nov 2026 (docs/superpowers/specs/2026-11-30-elevenlabs-narration-design.md): Subhajit narrates
the Bengali titles and auditioned ElevenLabs voices speak the dialogue (§5.2); Sakshi alone, a little faster, the
English ones; everything within the Creator plan's monthly credits, with no overage and a floor of 15,000 credits
that is never spent (§6). Only the integration (root) session calls ElevenLabs; this module never does, and makes
no network call at all.

split-takes (§7): a scene is cut into takes, each a contiguous run of one voice and one speaker. A narrator run is
cut at sentence or paragraph ends into takes of min_s..max_s (20-45 s) at `cps` (10.6 measured characters per second
for Subhajit) by `passages.split_passages`; a dialogue run is one take, however short. A take never crosses a speaker
change or a scene. Each take's text is the scene text exactly, so the takes joined with their `join_before`
whitespace give the scene text back. Voices come from specs/cast-voices.json, written once per title by
`--assign-voices` (§5.2: per gender, the speaker with the most dialogue characters takes voice 1, the next voice 2,
the rest alternate in order of first appearance; a speaker next to a different same-gender speaker in a scene takes
the other voice), and their ids from references/voices-elevenlabs.json.

The ledger (§6, `production/audiovisual/elevenlabs-ledger.json`, schema eav.eleven-ledger/1) holds one row per
generation, keyed by sha256 of (model, voice id, settings, exact tagged script). `reserve` adds a row per tagged
script before it is generated and refuses (exit 2, nothing written): a script whose words are not the take's, or
that breaks the tag rules (passages.check_passage_scripts); a key or take already generated that is not a recorded
`--redo`; a redo that would be round 4; open reservations above `--remaining` - 15,000. `settle` marks a row
generated with the credits the account billed; a batch whose settled credits differ from its billed characters by
more than 2% blocks the next reserve until `--explain` records why. Every read-modify-write holds the ledger lock and
writes atomically (temp file + rename).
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
from .budget import Ledger as _AllowanceLedger
from .take import strip_tags
from .text import sentences
from .voice import CONTINUOUS, _segments, _style, voice_units

ROSTER = Path(__file__).resolve().parents[2] / "references" / "voices-elevenlabs.json"
PLAN_SCHEMA = "eav.takes-plan/1"
CAST_VOICES_SCHEMA = "eav.cast-voices/1"
LEDGER_SCHEMA = "eav.eleven-ledger/1"
MODEL = "eleven_v3"
MIN_S, MAX_S, CPS = 20.0, 45.0, 10.6     # design §7; 10.6 = Subhajit measured (§2.2); English: --cps 10.4
FLOOR = 15000                             # credits never spent (§6)
MISMATCH = 0.02                           # settled credits vs billed characters (§6)
MAX_ROUND = 3                             # at most three takes, then the owner (earnalism-voice.md:52-58)
FRAME_UNITS = ("title", "author", "closing")   # cli.FRAME_UNITS: the audiobook's spoken opening and closing
CLOSING = {"bn": "সমাপ্ত।", "en": "The End."}   # design §10 examples
_END = {"bn": "।", "en": "."}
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


def _roster():
    if not Path(ROSTER).is_file():
        raise ValueError(f"the ElevenLabs voice roster {ROSTER} is missing (design §5.2, plan Task 5)")
    data = _read(ROSTER)
    if data.get("schema") != "eav.voices/2" or data.get("engine") != "elevenlabs":
        raise ValueError(f"{ROSTER} is not an eav.voices/2 ElevenLabs roster")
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
        raise ValueError(f"{ROSTER} has no chosen {language} voice for {label!r} (the owner picks it after the "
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
    alternate 1, 2, ... in order of first appearance, except that a speaker whose lines sit next to a different
    already-assigned same-gender speaker in a scene takes the voice those neighbours do not use."""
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
                for j in (i - 1, i + 1):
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


def assign_voices(root) -> dict:
    """Write <root>/specs/cast-voices.json once (refused when it exists) and return it."""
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
    _, roster_sha = _roster()
    data = {"schema": CAST_VOICES_SCHEMA, "title_slug": rec["title_slug"],
            "speakers": assign_speakers(_character_lines(plan, cast)),
            "cast_sha256": cast_sha, "roster_sha256": roster_sha}
    _atomic_write(out, _dump(data))
    return data


# ------------------------------------------------------------------ split-takes (design §7)
def _pieces(sc: dict, language: str, cast_units: dict):
    """(scene text, pieces): each piece one cast segment (or a whole unit without one) located in the scene text."""
    text, headings = scene_text(sc, language)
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
    """A narrator run cut by passages.split_passages at sentence or paragraph ends: [[pieces]] per take."""
    ps = run["pieces"]
    start, end = ps[0]["start"], ps[-1]["end"]
    after, at = set(), start
    parts = passages.split_passages(text[start:end], cps=cps, min_s=min_s, max_s=max_s)
    if len(parts) > 1 and any(len(p.strip()) / cps < min_s or (len(p.strip()) / cps > max_s and len(sentences(p)) > 1)
                              for p in parts):
        parts = _balanced(text[start:end], cps, min_s, max_s)
    for p in parts[:-1]:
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


def _balanced(run_text: str, cps: float, min_s: float, max_s: float) -> list:
    """The run cut at the same sentence ends split_passages uses (passages._chunks), chosen so that as few takes
    as possible fall outside min_s..max_s (a single sentence longer than max_s is allowed; max_s is never
    exceeded otherwise, so a run that cannot be cut within range leaves a short take), then nearest the middle
    of the range. Used when split_passages' greedy cut leaves a short or long take inside a longer run."""
    chunks = [c for c, _ in passages._chunks(run_text)]
    mid = (min_s + max_s) / 2

    def cost(i, j):
        s = len("".join(chunks[i:j]).strip()) / cps
        if min_s <= s <= max_s or (j - i == 1 and s > max_s):
            return ((s - mid) / max_s) ** 2
        if s < min_s:     # max_s is the hard limit (as in split_passages); a short take is the lesser miss
            return 1000.0 + min_s - s
        return 1e6 + s - max_s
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


def split_takes(root, target: str, out, min_s=MIN_S, max_s=MAX_S, cps=CPS, title=None, author=None,
                closing=None) -> dict:
    """Write <out>/<take_id>.txt, <out>/frames/{title,author,closing}.txt and <out>/takes-plan.json (refused when
    any of them exists) and return the plan."""
    root, out = Path(root), Path(out)
    if not (0 < min_s <= max_s) or not cps > 0:
        raise ValueError("--min-s, --max-s and --cps must be positive with min <= max")
    rec, plan, source = _root_inputs(root)
    lang = plan["language"]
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
        text, pieces = _pieces(sc, lang, (cast or {}).get("units") or {})
        prev_end, n = 0, 0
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
        mine = [t for t in takes if t["scene"] == sc["scene_id"]]
        if "".join(t["join_before"] + t["text"] for t in mine) + text[prev_end:] != text:
            raise ValueError(f"the takes of {sc['scene_id']} do not join back to its text")
    labels = ["narrator"] + sorted({t["voice"] for t in takes} - {"narrator"})
    voices = {label: _roster_voice(roster, lang, label) for label in labels}
    frames = _frames(root, source, lang, title, author, closing)
    files = {out / f"{t['take_id']}.txt": t["text"] + "\n" for t in takes}
    files.update({out / "frames" / f"{k}.txt": v + "\n" for k, v in frames.items()})
    data = {"schema": PLAN_SCHEMA, "job_draft": f"narration-elevenlabs-{uuid.uuid4().hex[:8]}",
            "title_slug": rec["title_slug"], "target": target, "language": lang, "model": MODEL,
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
    orch = Path(root) / "orchestrate.json"
    o = _read(orch) if orch.is_file() else {}
    units = source.get("units") or []
    title = title or o.get("title") or (units[0].get("title") if units else None)
    author = author or o.get("author")
    closing = closing or CLOSING.get(lang)
    missing = [k for k, v in (("title", title), ("author", author), ("closing", closing)) if not _norm(v)]
    if missing:
        raise ValueError(f"no text for the spoken {', '.join(missing)}: pass --{' --'.join(missing)} (or set "
                         "them in <root>/orchestrate.json)")

    def said(t):
        t = _norm(t)
        return t if t[-1] in ".?!।" else t + _END.get(lang, ".")
    return {"title": said(title), "author": said(author), "closing": said(closing)}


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


def check_scripts(plan: dict, found: list) -> None:
    """Every tagged script holds its take's words exactly and the tag rules (passages.check_passage_scripts);
    consecutive takes of one narrator run are checked together, so a mood tag is carried across their seam."""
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
        try:
            plain = passages.check_passage_scripts(text, [s for _, s in g])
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


def reserve(ledger, plan_path, scripts, remaining: int, redo=None, explain=None) -> dict:
    """Reserve one row per tagged script not yet generated; refused (ValueError, nothing written) as the module
    docstring lists. Returns {"batch", "chars", "rows", "kept", "open", "remaining"}."""
    plan = _read(plan_path)
    if plan.get("schema") != PLAN_SCHEMA:
        raise ValueError(f"{plan_path} is not an {PLAN_SCHEMA} takes plan")
    if isinstance(remaining, bool) or not isinstance(remaining, int) or remaining < 0:
        raise ValueError("--remaining must be the account's remaining credits, a whole number >= 0")
    redo = dict(redo or {})
    found = _scripts(plan, scripts)
    check_scripts(plan, found)
    model = plan.get("model") or MODEL
    want = []
    for entry, script in found:
        v = (plan.get("voices") or {}).get(entry["voice"])
        if not v or not _VOICE_ID.fullmatch(str(v.get("voice_id") or "")):
            raise ValueError(f"take {entry['take_id']}: the plan has no voice id for {entry['voice']!r}")
        want.append((entry, script, v, ledger_key(model, v["voice_id"], v.get("settings") or {}, script)))
    named = {e["take_id"] for e, *_ in want}
    unknown = sorted(set(redo) - named)
    if unknown:
        raise ValueError(f"--redo names {', '.join(unknown)}, which has no tagged script in {scripts}")
    with _lock(ledger):
        data = _load(ledger)
        rows, batches = data["rows"], data["batches"]
        blocked = [b for b in batches if b.get("status") == "mismatch"]
        if blocked and not (explain and explain.strip()):
            b = blocked[0]
            raise ValueError(f"batch {b['batch']} settled {b['settled_credits']:g} credits for {b['billed_chars']} "
                             f"billed characters ({b['difference']:.1%}, over {MISMATCH:.0%}); explain it before the "
                             "next reserve: rerun with --explain \"<why>\"")
        refused, new, kept, released = [], [], [], []
        for entry, script, v, key in want:
            tid, draft = entry["take_id"], plan["job_draft"]
            mine = [r for r in rows if r["job_draft"] == draft and r["take_id"] == tid]
            done = [r for r in mine if r["status"] == "generated"]
            if any(r["key"] == key and r["status"] == "reserved" for r in mine):
                kept.append(tid)
                continue
            key_done = any(r["key"] == key and r["status"] == "generated" for r in rows)
            rnd = len(done) + 1
            if key_done or done:
                if tid not in redo:
                    refused.append(f"{tid} is already generated (round {len(done)}); a new take needs "
                                   f"--redo {tid}=<voicecheck codes> or {tid}=owner:<note>")
                    continue
                if rnd > MAX_ROUND:
                    refused.append(f"{tid} would reach round {rnd}: at most {MAX_ROUND} takes, then the owner listens")
                    continue
                reason = f"redo:{redo[tid]}"
            elif tid in redo:
                refused.append(f"--redo {tid}: it has never been generated")
                continue
            else:
                reason = "first"
            released += [r for r in mine if r["status"] == "reserved"]   # an edited script replaces its reservation
            new.append({"key": key, "title": plan.get("title_slug"), "job_draft": draft, "take_id": tid,
                        "voice": entry["voice"], "voice_id": v["voice_id"], "settings": v.get("settings") or {},
                        "model": model, "script_sha256": hashlib.sha256(script.encode("utf-8")).hexdigest(),
                        "chars": len(script), "estimate": None, "credits": None, "flow_id": None,
                        "session_id": None, "generation_id": None, "at": _now(), "settled_at": None,
                        "usage_after": None, "reason": reason, "round": rnd, "status": "reserved"})
        if refused:
            raise ValueError("; ".join(refused) + ". Nothing was reserved")
        chars = sum(r["chars"] for r in new)
        gone = {id(r) for r in released}
        open_now = sum(r["chars"] for r in rows if r["status"] == "reserved" and id(r) not in gone) + chars
        if open_now > remaining - FLOOR:
            raise ValueError(f"open reservations would be {open_now} credits, above the {remaining} remaining less "
                             f"the {FLOOR} floor ({remaining - FLOOR}); nothing was reserved. Reserve a smaller "
                             "batch, or wait for the monthly reset")
        for b in blocked:
            b.update(status="explained", explanation=explain.strip(), explained_at=_now())
        n = max((b["batch"] for b in batches), default=0) + 1
        for r in released:
            r.update(status="released", released_at=_now(), released_by_batch=n)
        for r in new:
            r["batch"] = n
        rows += new
        if new:
            batches.append({"batch": n, "at": _now(), "job_draft": plan["job_draft"], "remaining": remaining,
                            "chars": chars, "takes": [r["take_id"] for r in new], "status": "open"})
        _atomic_write(ledger, _dump(data))
    return {"batch": n if new else None, "chars": chars, "rows": len(new), "kept": kept, "open": open_now,
            "remaining": remaining}


def _number(value, what):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
        raise ValueError(f"{what} must be a finite number >= 0, got {value!r}")
    return value


def settle(ledger, take_id, generation_id, flow_id, session_id, credits, usage_after, job_draft=None) -> dict:
    """Mark the take's open reservation generated with the credits the account billed. Returns the row and, when
    this settles the batch's last row, the batch (status "settled", or "mismatch" over 2%)."""
    _number(credits, "--credits")
    _number(usage_after, "--usage-after")
    for v, what in ((generation_id, "--generation-id"), (flow_id, "--flow-id"), (session_id, "--session-id")):
        if not str(v or "").strip():
            raise ValueError(f"{what} is required")
    with _lock(ledger):
        data = _load(ledger)
        rows = data["rows"]
        if any(r.get("generation_id") == generation_id for r in rows):
            raise ValueError(f"generation {generation_id} is already settled on the ledger; never settled twice")
        open_ = [r for r in rows if r["take_id"] == take_id and r["status"] == "reserved"
                 and (job_draft is None or r["job_draft"] == job_draft)]
        if not open_:
            raise ValueError(f"no open reservation for take {take_id}; reserve before generating")
        if len(open_) > 1:
            raise ValueError(f"take {take_id} is reserved for {', '.join(r['job_draft'] for r in open_)}: pass "
                             "--job-draft")
        row = open_[0]
        row.update(status="generated", credits=credits, generation_id=generation_id, flow_id=flow_id,
                   session_id=session_id, usage_after=usage_after, settled_at=_now())
        batch = next(b for b in data["batches"] if b["batch"] == row["batch"])
        mine = [r for r in rows if r.get("batch") == batch["batch"]]
        if not any(r["status"] == "reserved" for r in mine):
            done = [r for r in mine if r["status"] == "generated"]
            billed = sum(r["chars"] for r in done)
            settled = sum(r["credits"] for r in done)
            diff = abs(settled - billed) / billed if billed else 0.0
            batch.update(billed_chars=billed, settled_credits=settled, difference=round(diff, 4),
                         status="mismatch" if diff > MISMATCH else "settled", settled_at=_now())
        else:
            batch = None
        _atomic_write(ledger, _dump(data))
    return {"row": row, "batch": batch}


def status(ledger) -> dict:
    data = _load(ledger)
    rows = data["rows"]
    return {"open_rows": sum(r["status"] == "reserved" for r in rows),
            "open_chars": sum(r["chars"] for r in rows if r["status"] == "reserved"),
            "generated": sum(r["status"] == "generated" for r in rows),
            "credits": sum(r["credits"] or 0 for r in rows if r["status"] == "generated"),
            "blocked": [b["batch"] for b in data["batches"] if b.get("status") == "mismatch"]}


# ------------------------------------------------------------------ CLI (cli.py holds only the parsers)
def cmd_split_takes(args):
    if args.assign_voices:
        data = assign_voices(args.root)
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
    if args.eleven_command == "reserve":
        r = reserve(args.ledger, args.plan, args.scripts, args.remaining, _redo(args.redo), args.explain)
        kept = f"; {len(r['kept'])} already reserved, kept" if r["kept"] else ""
        print(f"Reserved {r['rows']} take(s) in batch {r['batch']}: {r['chars']} billed characters{kept}. Open "
              f"reservations {r['open']} of the {r['remaining']} remaining less the {FLOOR} floor. Next: generate "
              "each take once (generations_count 1), then eleven settle")
    elif args.eleven_command == "settle":
        r = settle(args.ledger, args.take, args.generation_id, args.flow_id, args.session_id, args.credits,
                   args.usage_after, args.job_draft)
        print(f"Settled {args.take}: {r['row']['credits']:g} credits for {r['row']['chars']} billed characters.")
        b = r["batch"]
        if b and b["status"] == "mismatch":
            print(f"Batch {b['batch']} settled {b['settled_credits']:g} credits for {b['billed_chars']} billed "
                  f"characters ({b['difference']:.1%}), over 2%: the next reserve is blocked until --explain")
        elif b:
            print(f"Batch {b['batch']} settled within 2% ({b['difference']:.1%}).")
    else:
        s = status(args.ledger)
        print(f"{s['open_rows']} open reservation(s), {s['open_chars']} characters; {s['generated']} generated, "
              f"{s['credits']:g} credits settled; blocked batches: {s['blocked'] or 'none'}")
