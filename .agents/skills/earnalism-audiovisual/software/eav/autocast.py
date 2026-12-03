"""Auto-cast: a proposal of roster voices by speaker gender, age and role (design 4.3). It proposes, the owner confirms.

Voices come only from the ElevenLabs roster (references/voices-elevenlabs.json), never from anywhere else, and only a
voice with a complete rights note is ever proposed. A character voice also needs its age band. When no roster voice
qualifies for a speaker, the proposal says "no qualifying voice: <what is missing>" for that speaker and is
incomplete, so the cast step waits for the owner or root to supply the missing roster fact. Speakers, their gender,
age and role come from the title's specs/cast.json (data); the style pack's voice archetypes pick among the voices.
The proposal is status "proposal" with decision null: this module writes nothing, never confirms, and makes no call.
The same inputs give the same proposal (no clock, no randomness, no network)."""
import hashlib
import json
import re
from pathlib import Path

from . import cast as cast_mod
from . import eleven
from .makestate import AI_LABEL

SCHEMA = "eav.cast-proposal/1"
VERSION = "1"
AGES = eleven.AGE_BANDS                         # young, adult, elder: there is no child voice
CAST_AGES = ("child",) + AGES                   # what cast.json may say about a character
_LABEL = re.compile(r"(male|female)-([1-9][0-9]*)")


def sha256(doc) -> str:
    """The sha256 of a proposal exactly as it is written to make/inputs (sorted keys, indent 2, final newline)."""
    data = json.dumps(doc, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def _file_sha(path):
    path = Path(path)
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def _words(items) -> set:
    return {w for s in items or [] for w in str(s).lower().split()}


def _rights_ok(v: dict) -> bool:
    r = v.get("rights")
    return isinstance(r, dict) and all(isinstance(r.get(k), str) and r[k].strip() for k in eleven.RIGHTS_KEYS)


def _entries(roster: dict, lang: str) -> list:
    """[(label, entry)] of the language's narrator and every gender slot, labelled as assign_voices labels them."""
    block = roster.get(lang) or {}
    out = []
    if isinstance(block.get("narrator"), dict):
        out.append(("narrator", block["narrator"]))
    for gender in cast_mod.GENDERS:
        out += [(f"{gender}-{i}", v) for i, v in enumerate(block.get(gender) or [], 1) if isinstance(v, dict)]
    return out


def _lacks(v: dict) -> list:
    """What a roster entry lacks to be proposed at all."""
    out = []
    if not eleven._VOICE_ID.fullmatch(str(v.get("voice_id") or "")):
        out.append("voice_id")
    if not _rights_ok(v):
        out.append("rights")
    return out


def eligible(roster: dict, lang: str) -> list:
    """Every voice of `lang` with a valid voice_id and a complete rights note, each with its label (narrator, male-1,
    ...). A voice without a rights note is never in the list."""
    return [{"label": label, "voice_id": v["voice_id"], "voice_name": v.get("voice_name"),
             "traits": v.get("traits") or {}, "archetypes": list(v.get("archetypes") or []), "rights": v["rights"]}
            for label, v in _entries(roster, lang) if not _lacks(v)]


def _voice(entry: dict, why: str) -> dict:
    return {"label": entry["label"], "voice_id": entry["voice_id"], "voice_name": entry["voice_name"],
            "rights": entry["rights"], "why": why}


def _none(why: str) -> dict:
    return {"label": None, "voice_id": None, "voice_name": None, "rights": None, "why": f"no qualifying voice: {why}"}


def _load_roster(path):
    path = Path(path)
    if not path.is_file():
        raise ValueError(f"the ElevenLabs voice roster {path} is missing")
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("schema") != "eav.voices/2" or data.get("engine") != "elevenlabs":
        raise ValueError(f"{path} is not an eav.voices/2 ElevenLabs roster")
    eleven.check_roster_fields(data, path)
    return data, _file_sha(path)


def _narrator_why(lang: str, entry: dict, overlap: set) -> str:
    return f"the {lang} narrator" + (f"; archetypes {', '.join(sorted(overlap))}" if overlap else "")


def _pick_narrator(roster, lang, pack):
    want = _words(((pack.get("voices") or {}).get("narrator") or {}).get(lang))
    best = None
    for e in eligible(roster, lang):
        if e["label"] != "narrator":
            continue
        overlap = _words(e["archetypes"]) & want
        if best is None or len(overlap) > len(best[1]):
            best = (e, overlap)
    if best:
        return _voice(best[0], _narrator_why(lang, *best)), None
    block = (roster.get(lang) or {}).get("narrator")
    if not isinstance(block, dict):
        return None, f"no {lang} narrator in the roster"
    return None, f"the {lang} narrator lacks {', '.join(_lacks(block))}"


def _speaker_facts(cast: dict, lines: list) -> dict:
    """{name: {gender, age, role, rank}}: the data of cast.json, in assign_speakers' rank order."""
    ranked = eleven.assign_speakers(lines)
    chars = cast.get("characters") or {}
    out = {}
    for _, who, gender, _ in lines:
        if who in out:
            continue
        c = chars.get(who) or {}
        out[who] = {"gender": gender, "age": c.get("age") or "adult", "role": c.get("role"), "rank": ranked[who]}
    return dict(sorted(out.items(), key=lambda kv: (kv[1]["rank"].split("-")[0],
                                                    int(kv[1]["rank"].split("-")[1]), kv[0])))


def _neighbours(lines: list) -> dict:
    """{speaker: {same-gender speakers who speak right before or after them in a scene}}."""
    near = {}
    for i, (scene, who, gender, _) in enumerate(lines):
        for j in (i - 1, i + 1):
            if 0 <= j < len(lines) and lines[j][0] == scene and lines[j][2] == gender and lines[j][1] != who:
                near.setdefault(who, set()).add(lines[j][1])
    return near


def _age_score(want: str, have) -> int:
    want = "young" if want == "child" else want
    if have not in AGES or want not in AGES:
        return 0
    return 2 - abs(AGES.index(want) - AGES.index(have))


def _characters(roster, lang, pack, facts, near, narrator_id):
    """({speaker: voice dict}, [missing facts], {speaker: [other qualifying labels]})."""
    roles = (pack.get("voices") or {}).get("roles") or {}
    taken, speakers, missing, alts = {}, {}, [], {}
    for who, f in facts.items():
        gender = f["gender"]
        slots = [(label, v) for label, v in _entries(roster, lang) if label.startswith(gender + "-")]
        fits, lack = [], []
        for label, v in slots:
            gap = _lacks(v) + ([] if (v.get("traits") or {}).get("age") in AGES else ["traits.age"])
            if gap:
                lack.append(f"{label} lacks {', '.join(gap)}")
            elif v["voice_id"] == narrator_id:
                lack.append(f"{label} is the narrator's voice")
            else:
                fits.append((label, v))
        if f["age"] == "elder":     # an elder character qualifies only for an elder voice; never the nearest band
            elders = [(label, v) for label, v in fits if v["traits"]["age"] == "elder"]
            if fits and not elders:
                speakers[who] = _none("age elder")
                missing.append({"lang": lang, "speaker": who, "gender": gender, "missing": "age elder"})
                continue
            fits = elders
        banned = {taken[n]["label"] for n in near.get(who, ()) if n in taken}
        free = [(label, v) for label, v in fits if label not in banned]
        if not free:
            if fits:
                why = f"every {gender} voice qualified is the voice of an adjacent {gender} speaker"
            elif slots:
                why = "; ".join(lack)
            else:
                why = f"the roster has no {lang} {gender} voice"
            speakers[who] = _none(why)
            missing.append({"lang": lang, "speaker": who, "gender": gender, "missing": why})
            continue
        want = _words(roles.get(f["role"]))
        scored = []
        for n, (label, v) in enumerate(free):
            overlap = _words(v.get("archetypes")) & want
            scored.append(((_age_score(f["age"], v["traits"]["age"]), len(overlap), int(label == f["rank"]), -n),
                           label, v, overlap))
        scored.sort(key=lambda t: t[0], reverse=True)
        _, label, v, overlap = scored[0]
        why = f"{f['age']} {gender}, role {f['role'] or 'unstated'} -> {v['traits']['age']} voice" + \
            (f"; archetypes {', '.join(sorted(overlap))}" if overlap else "")
        taken[who] = {"label": label}
        speakers[who] = _voice({"label": label, "voice_id": v["voice_id"], "voice_name": v.get("voice_name"),
                                "rights": v["rights"]}, why)
        alts[who] = [t[1] for t in scored[1:]]
    return speakers, missing, alts


def propose(root, langs, pack, roster_path=None) -> dict:
    """The cast proposal for the title at `root` and the languages `langs`, from the style pack `pack` (its loaded
    document) and the roster. When specs/cast-voices.json already exists, only {"source": "existing", "path",
    "sha256"}: the owner's earlier choice is proposed unchanged and never rewritten."""
    root = Path(root)
    existing = root / "specs" / "cast-voices.json"
    if existing.is_file():
        return {"source": "existing", "path": "specs/cast-voices.json", "sha256": _file_sha(existing)}
    roster, roster_sha = _load_roster(roster_path or eleven.ROSTER)
    rec, plan, _ = eleven._root_inputs(root)
    cast, cast_sha = eleven._cast(root, rec, plan)
    src = plan["language"]
    lines = eleven._character_lines(plan, cast) if cast else []
    facts = _speaker_facts(cast, lines) if lines else {}
    near = _neighbours(lines)
    proposed, missing, reasons, alternatives = {}, [], [], []
    for lang in dict.fromkeys(langs):
        block = {"label": None if lang == src else AI_LABEL, "narrator": None, "speakers": {}}
        nar, gap = _pick_narrator(roster, lang, pack)
        block["narrator"] = nar
        if nar is None:
            missing.append({"lang": lang, "speaker": "narrator", "gender": None, "missing": gap})
            block["narrator"] = _none(gap)
        has_slots = any(label != "narrator" for label, _ in _entries(roster, lang))
        if lang != src:
            block["reasons"] = [f"narrator-only: {lang} is an {AI_LABEL}, read by its narrator; the cast belongs to {src}"]
        elif not has_slots:
            block["reasons"] = [f"narrator-only: the roster has no {lang} character voice"]
        elif not facts:
            block["reasons"] = [f"narrator-only: the title has no cast of speakers in {lang}"]
        else:
            narrator_id = (nar or {}).get("voice_id")
            block["speakers"], gaps, alts = _characters(roster, lang, pack, facts, near, narrator_id)
            missing += gaps
            alternatives += [{"lang": lang, "speaker": k, "labels": v} for k, v in alts.items() if v]
            block["reasons"] = [f"{len(facts)} speaker(s) from specs/cast.json, voices by gender, age and role"]
        proposed[lang] = block
        reasons += [f"{lang}: {r}" for r in block["reasons"]]
    reasons += [f"{m['lang']} {m['speaker']}: no qualifying voice: {m['missing']}" for m in missing]
    pack_sha = hashlib.sha256(json.dumps(pack, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
    return {"schema": SCHEMA, "version": VERSION, "status": "proposal", "decision": None,
            "bound": {"roster": roster_sha, "cast": cast_sha, "style_pack": pack_sha,
                      "plan": _file_sha(root / "plan.json")},
            "proposed": proposed, "alternatives": alternatives, "reasons": reasons, "complete": not missing,
            "missing": missing}


def confirmed_labels(confirmed, lang, roster, roster_sha, dialogue_speakers) -> dict:
    """{speaker: label} of a confirmed cast proposal, or ValueError naming what is wrong: a proposal that is not this
    schema, was made against another roster, is incomplete, misses or adds a speaker, or names a voice that is not in
    the roster or has no rights note."""
    if not isinstance(confirmed, dict) or confirmed.get("schema") != SCHEMA:
        raise ValueError(f"the confirmed cast must be an {SCHEMA} proposal")
    if (confirmed.get("bound") or {}).get("roster") != roster_sha:
        raise ValueError("the confirmed cast was proposed against another roster; propose it again")
    if confirmed.get("complete") is not True:
        raise ValueError("the confirmed cast is incomplete: " + "; ".join(
            f"{m['speaker']}: {m['missing']}" for m in confirmed.get("missing") or []))
    block = (confirmed.get("proposed") or {}).get(lang)
    if not isinstance(block, dict):
        raise ValueError(f"the confirmed cast has no {lang} block")
    got = block.get("speakers") or {}
    if set(got) != set(dialogue_speakers):
        raise ValueError(f"the confirmed speakers {sorted(got)} are not the cast's speakers {sorted(dialogue_speakers)}")
    out = {}
    for who, v in sorted(got.items()):
        label = (v or {}).get("label")
        m = _LABEL.fullmatch(str(label))
        slots = (roster.get(lang) or {}).get(m.group(1)) if m else None
        entry = slots[int(m.group(2)) - 1] if slots and int(m.group(2)) <= len(slots) else None
        if not entry or entry.get("voice_id") != v.get("voice_id"):
            raise ValueError(f"{who!r}: {label!r} / {v.get('voice_id')!r} is not a voice of the {lang} roster")
        if _lacks(entry):
            raise ValueError(f"{who!r}: roster voice {label} lacks {', '.join(_lacks(entry))}")
        out[who] = label
    return out


def _voices_of_existing(root, lang) -> dict:
    root = Path(root)
    cv = json.loads((root / "specs" / "cast-voices.json").read_text(encoding="utf-8"))
    roster, _ = eleven._roster()
    out = {"narrator": eleven._roster_voice(roster, lang, "narrator")["voice_id"]}
    for who, label in (cv.get("speakers") or {}).items():
        out[who] = eleven._roster_voice(roster, lang, label)["voice_id"]
    return out, {who: label for who, label in (cv.get("speakers") or {}).items()}


def credits_by_voice(root, proposal, langs) -> list:
    """[{lang, label, voice_id, credits}]: the characters each voice speaks, from eleven.scene_text and the cast's
    segments (a character segment is its speaker's, every other character is the narrator's), plus the spoken frames
    and a derived language's first pass (makequote.derived_first_pass), which the narrator reads. Their sum is
    makequote's ElevenLabs credits for the priced languages. An incomplete proposal cannot be priced."""
    from . import cli, langtext, makequote
    root = Path(root)
    rec, plan, source = eleven._root_inputs(root)
    src = plan["language"]
    cast, _ = eleven._cast(root, rec, plan)
    if proposal.get("source") == "existing":
        ids, labels = _voices_of_existing(root, src)
        voice_of = {lang: ({"narrator": ("narrator", ids["narrator"])} | {
            who: (labels[who], ids[who]) for who in labels}) for lang in langs}
        narr = {lang: ("narrator", ids["narrator"]) for lang in langs}
    else:
        if not proposal.get("complete"):
            raise ValueError("the cast proposal is incomplete and cannot be priced: " + "; ".join(
                f"{m['speaker']}: {m['missing']}" for m in proposal.get("missing") or []))
        voice_of, narr = {}, {}
        for lang in langs:
            b = (proposal.get("proposed") or {}).get(lang) or {}
            nar = b.get("narrator") or {}
            narr[lang] = (nar.get("label"), nar.get("voice_id"))
            voice_of[lang] = {who: (v["label"], v["voice_id"]) for who, v in (b.get("speakers") or {}).items()}
    cfg = cli._title_config(root)
    totals = {}

    def add(lang, label, vid, n):
        key = (lang, label, vid)
        totals[key] = totals.get(key, 0) + n

    for lang in dict.fromkeys(langs):
        nlabel, nid = narr[lang]
        if lang == src:
            units = (cast or {}).get("units") or {}
            for sc in (s for f in plan["plan"]["films"] for s in f["scenes"]):
                text, pieces = eleven._pieces(sc, lang, units)
                spoken = 0
                for p in pieces:
                    if p["role"] == "character" and p["speaker"] in voice_of[lang]:
                        label, vid = voice_of[lang][p["speaker"]]
                        add(lang, label, vid, p["end"] - p["start"])
                        spoken += p["end"] - p["start"]
                add(lang, nlabel, nid, len(text) - spoken)
            frames, _ = makequote._frames(source, cfg, lang)
        else:
            if langtext.translation(source, lang) is None:
                continue
            try:   # the derived row of the quote: the child's first pass (the narrator's: a child has no cast)
                add(lang, nlabel, nid, makequote.derived_first_pass(source, plan, lang))
            except langtext.Unaligned:
                pass
            continue
        add(lang, nlabel, nid, sum(len(v) for v in frames.values()))
    return [{"lang": lang, "label": label, "voice_id": vid, "credits": n}
            for (lang, label, vid), n in sorted(totals.items(), key=lambda kv: (kv[0][0], str(kv[0][1])))]
