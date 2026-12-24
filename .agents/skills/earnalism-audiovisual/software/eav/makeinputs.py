"""The proposal files of `eav make` (<root>/make/inputs/*.json) and the owner's `make-confirm` command.

A proposal is never a decision. `write_proposal` stores only a document that says `status: "proposal"` and
`decision: null`; `record_confirmation` is the only writer of the record event make/input_confirmed, and it writes
exactly what the owner passes on the command line (--sha, --by, --quote, --choose): nothing is inferred, defaulted
or approved here. A confirmation binds the sha256 of the proposal file the owner read; a proposal that changes
afterwards is not confirmed any more (`confirmation` returns None).

The owner's steps are three, in CONFIRM_ORDER: one step for the treatment AND its style pack (one approval that
binds both proposal hashes), then the cast, then the score arc. A step cannot be confirmed before the one before it.
`make` never runs `make-confirm` and never passes `--choose` (make.MAKE_REFUSED)."""
import hashlib
import json
import os
import tempfile
from pathlib import Path

from . import autocast, cli, eleven, makestate, sourcerights, stylepacks
from . import indreview
from .record import sha256_file

DIR = "make/inputs"
FILES = {"treatment": "treatment.json", "style_pack": "style-pack.json", "cast": "cast.json",
         "score_arc": "score-arc.json"}
EVENT = ("make", "input_confirmed")
STEP = {"treatment": "treatment", "style_pack": "treatment", "cast": "cast", "score_arc": "score_arc"}
STEP_ARG = {"treatment": "treatment+style_pack", "cast": "cast", "score_arc": "score_arc"}   # the --slot the owner types
SLOT_ARGS = ("treatment+style_pack", "treatment", "style_pack", "cast", "score_arc")   # the bare names are aliases
STEPS = ("treatment", "cast", "score_arc")      # CONFIRM_ORDER with treatment and style_pack as one step
CHOOSE = {"treatment": "a style pack id (one of stylepacks.ids())", "style_pack": None,
          "cast": "<speaker>=<roster label>,... (or <lang>:<speaker>=<roster label>)",
          "score_arc": " | ".join(stylepacks.ROUTES)}
META = ("schema", "version", "status", "decision", "bound", "alternatives", "reasons")
OWNER_KEYS = ("by", "quote", "approved")        # a proposal never carries an owner's word
CHOSEN_WHY = "chosen at make-confirm"


# ------------------------------------------------------------------------------------------------ the proposal files
def path(root, slot) -> Path:
    if slot not in FILES:
        raise ValueError(f"{slot!r} is not an input slot {makestate.INPUT_SLOTS}")
    return Path(root) / DIR / FILES[slot]


def _dump(doc) -> str:
    return json.dumps(doc, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def sha256_doc(doc) -> str:
    """The sha256 of a document exactly as write_proposal stores it."""
    return hashlib.sha256(_dump(doc).encode("utf-8")).hexdigest()


def _canon(doc) -> str:
    return hashlib.sha256(json.dumps(doc, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def write_proposal(root, slot, doc) -> Path:
    """Write `doc` to make/inputs/<file> (atomic, only when the bytes differ) and enter it in the slot with status
    "proposed" when make state exists. ValueError for a document that is not a proposal (status other than
    "proposal", a decision, an owner's by/quote/approved, or another slot's schema)."""
    if slot not in FILES:
        raise ValueError(f"{slot!r} is not an input slot {makestate.INPUT_SLOTS}")
    if not isinstance(doc, dict):
        raise ValueError(f"the {slot} proposal must be an object")
    if doc.get("status") != "proposal":
        raise ValueError(f"the {slot} document must say status 'proposal', not {doc.get('status')!r}: "
                         "a proposal is never a decision")
    if doc.get("decision") is not None:
        raise ValueError(f"the {slot} proposal carries a decision ({doc.get('decision')!r}): only the owner decides, "
                         "through make-confirm")
    owned = [k for k in OWNER_KEYS if k in doc]
    if owned:
        raise ValueError(f"the {slot} proposal carries {', '.join(owned)}: an owner's word is recorded only by make-confirm")
    if doc.get("schema") != makestate.INPUT_SCHEMAS[slot]:
        raise ValueError(f"the {slot} slot takes schema {makestate.INPUT_SCHEMAS[slot]}, not {doc.get('schema')!r}")
    p = path(root, slot)
    data = _dump(doc).encode("utf-8")
    changed = not (p.is_file() and p.read_bytes() == data)
    if changed:
        p.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=p.parent, prefix=f".{p.stem}-", suffix=".tmp")
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(data)
                f.flush()
                os.fsync(f.fileno())
            os.chmod(tmp, 0o644)
            os.replace(tmp, p)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)
    st = makestate.load(root)
    slot_now = (st or {}).get("inputs", {}).get(slot) or {}
    if st is not None and (changed or slot_now.get("sha256") != sha256_file(p)):
        makestate.set_input(root, slot, p, doc["schema"], str(doc.get("version") or "1"), status="proposed")
    return p


def read_proposal(root, slot):
    """(document, sha256 of the file's bytes), or (None, None) when there is no proposal. ValueError when unreadable."""
    p = path(root, slot)
    if not p.is_file():
        return None, None
    raw = p.read_bytes()
    try:
        doc = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as e:
        raise ValueError(f"{p} is unreadable ({e}); make writes it again") from e
    return doc, hashlib.sha256(raw).hexdigest()


def propose_treatment(root, src_doc, kind, packs_dir=None) -> Path:
    """treatment.propose's document (it writes nothing for root None), stored as the treatment proposal."""
    from . import treatment
    doc = treatment.propose(None, src_doc, kind, packs_dir or stylepacks.DIR)
    return write_proposal(root, "treatment", doc)


def style_pack_doc(tdoc, tsha, packs_dir=None) -> dict:
    """The style pack proposal that follows a treatment proposal (`tdoc`, whose file sha256 is `tsha`): the proposed
    pack, or none when the treatment proposes none (the owner then chooses at the treatment step). Pure."""
    packs_dir = packs_dir or stylepacks.DIR
    pid = (tdoc.get("proposed") or {}).get("pack")
    if pid is None:
        body = {"pack": None, "path": None, "sha256": None, "definition": None}
        reasons = ["no pack is proposed: the owner chooses one with make-confirm --choose at the treatment step"]
    else:
        body = {"pack": pid, "path": f"references/style-packs/{pid}.json", "sha256": stylepacks.sha256(pid, packs_dir),
                "definition": stylepacks.load(pid, packs_dir)}
        reasons = [f"the style pack follows the proposed treatment ({pid}); the owner confirms both in one step"]
    return {"schema": makestate.INPUT_SCHEMAS["style_pack"], "version": "1", "status": "proposal", "decision": None,
            "bound": {"treatment": tsha}, "proposed": body, "alternatives": [], "reasons": reasons}


def propose_style_pack(root, packs_dir=None) -> Path:
    """The style pack that follows the treatment proposal, bound to its sha256, stored as the style_pack proposal."""
    tdoc, tsha = read_proposal(root, "treatment")
    if tdoc is None:
        raise ValueError("no treatment proposal yet; propose the treatment first")
    return write_proposal(root, "style_pack", style_pack_doc(tdoc, tsha, packs_dir))


def cast_doc(root, langs, pack, roster_path=None) -> dict:
    """autocast.propose is pure and writes nothing; an existing specs/cast-voices.json comes back from autocast bare
    and is wrapped so it is a proposal like the others. Pure."""
    body = autocast.propose(root, langs, pack, roster_path)
    if body.get("source") == "existing":
        body = {"schema": autocast.SCHEMA, "version": autocast.VERSION, "status": "proposal", "decision": None,
                "bound": {"cast_voices": body["sha256"]}, "proposed": body, "alternatives": [],
                "reasons": [f"{body['path']} already exists and is proposed unchanged"], "complete": True,
                "missing": []}
    return body


def propose_cast(root, langs, pack, roster_path=None) -> Path:
    """cast_doc, stored as the cast proposal."""
    return write_proposal(root, "cast", cast_doc(root, langs, pack, roster_path))


# ------------------------------------------------------------------------------------------------ the owner's record
def _step_sha(root, step):
    """The sha the owner passes to confirm a step: a proposal file's sha256, or for the treatment step the sha256 of
    '<treatment sha>+<style pack sha>', which changes when either proposal changes. None while a file is missing."""
    if step == "treatment":
        a, b = read_proposal(root, "treatment")[1], read_proposal(root, "style_pack")[1]
        return hashlib.sha256(f"{a}+{b}".encode("utf-8")).hexdigest() if a and b else None
    return read_proposal(root, step)[1]


def _events(rec, step):
    return [e["detail"] for e in reversed(rec.data["events"]) if (e["stage"], e["result"]) == EVENT
            and isinstance(e.get("detail"), dict) and e["detail"].get("slot") == step]


def confirmation(rec, root, slot, packs_dir=None):
    """The latest make/input_confirmed detail for the slot whose bound sha256 equals the current proposal file's,
    else None. For treatment and style_pack (one owner step) both proposal hashes and the chosen pack's own file hash
    must still match. The state file is never read."""
    step = STEP[slot]
    packs_dir = packs_dir or stylepacks.DIR
    for d in _events(rec, step):
        if step == "treatment":
            if (d.get("proposal_sha256") == read_proposal(root, "treatment")[1] is not None
                    and d.get("style_pack_sha256") == read_proposal(root, "style_pack")[1]):
                try:
                    if d.get("pack_sha256") == stylepacks.sha256(d.get("pack"), packs_dir):
                        return dict(d)
                except (OSError, ValueError, TypeError):
                    pass
        elif d.get("proposal_sha256") == read_proposal(root, step)[1] is not None:
            if not binding_changes(rec, root, step, packs_dir, d.get("roster_path")):
                return dict(d)
    return None


def _bound_now(rec, root, slot, packs_dir, roster_path=None) -> dict:
    """What the proposer of the cast or score arc would bind to the CURRENT inputs: the confirmed style pack, the
    plan, the cast file and (cast) the roster. ValueError / OSError when an input cannot be read."""
    root = Path(root)
    if slot == "cast":
        doc = read_proposal(root, "cast")[0] or {}
        body = doc.get("proposed")
        if isinstance(body, dict) and body.get("source") == "existing":
            return {"cast_voices": autocast._file_sha(root / "specs" / "cast-voices.json")}
    conf = confirmation(rec, root, "style_pack", packs_dir)
    if conf is None:
        raise ValueError("the style pack is not confirmed")
    pack = _canon_pack(conf["pack"], packs_dir or stylepacks.DIR)
    plan = cli._json(root / "plan.json")
    cast, cast_sha = eleven._cast(root, rec.data, plan)
    if slot == "cast":
        return {"roster": autocast._load_roster(roster_path or eleven.ROSTER)[1], "cast": cast_sha, "style_pack": pack,
                "plan": autocast._file_sha(root / "plan.json")}
    return {"style_pack": pack, "plan": _canon(plan), "cast": _canon(cast) if cast is not None else None}


def binding_changes(rec, root, slot, packs_dir=None, roster_path=None) -> list:
    """The names of the bindings a cast or score arc proposal was made against that are not the current inputs any
    more (style_pack, plan, cast, roster, cast_voices); empty for the treatment step and for an unchanged proposal.
    A binding that cannot be recomputed counts as changed. The score arc is compared on `bound` alone (scenes scored
    during the film never reopen it)."""
    if slot not in ("cast", "score_arc"):
        return []
    doc = read_proposal(root, slot)[0]
    if not isinstance(doc, dict):
        return []
    have = doc.get("bound") or {}
    try:
        now = _bound_now(rec, root, slot, packs_dir, roster_path)
    except (OSError, ValueError, KeyError, TypeError):
        return sorted(have) or ["inputs"]
    return sorted(k for k in set(have) | set(now) if have.get(k) != now.get(k))


def _proposed(slot, doc) -> dict:
    """The proposal's own fields: `proposed`, or for the flat score arc every field that is not a proposal meta key."""
    if isinstance(doc.get("proposed"), dict):
        return doc["proposed"]
    return {k: v for k, v in doc.items() if k not in META}


def resolved_doc(rec, root, slot, packs_dir=None):
    """The confirmed proposal with the owner's `chosen` applied, as a whole document (a cast comes out complete, as
    autocast.confirmed_labels reads it), or None when the slot is not confirmed."""
    conf = confirmation(rec, root, slot, packs_dir)
    if conf is None:
        return None
    packs_dir = packs_dir or stylepacks.DIR
    if slot == "style_pack":
        pid = conf["pack"]
        doc = dict(read_proposal(root, "style_pack")[0])
        doc["proposed"] = {"pack": pid, "path": f"references/style-packs/{pid}.json",
                           "sha256": conf["pack_sha256"], "definition": stylepacks.load(pid, packs_dir)}
        return doc
    doc = json.loads(json.dumps(read_proposal(root, slot)[0]))
    chosen = conf.get("chosen")
    if chosen is None:
        return doc
    if slot == "treatment":
        doc["proposed"]["pack"] = chosen
        doc["proposed"]["genre"] = stylepacks.load(chosen, packs_dir)["label"]
    elif slot == "cast":
        for lang, who in chosen.items():
            block = doc["proposed"][lang]
            for name, voice in who.items():
                if name == "narrator":
                    block["narrator"] = voice
                else:
                    block["speakers"][name] = voice
        doc["complete"], doc["missing"] = True, []
    else:
        doc["route"] = chosen
    return doc


def resolved(rec, root, slot, packs_dir=None):
    """The confirmed proposal's `proposed` with `chosen` applied (the arc's own fields for the flat score arc), or
    None when the slot is not confirmed."""
    doc = resolved_doc(rec, root, slot, packs_dir)
    return None if doc is None else _proposed(slot, doc)


class Unconfirmed(ValueError):
    """A film-stage consumer found a proposal the owner has not confirmed (or none at all). `command` is the exact
    owner command to run (or the make run that proposes it): the consumer refuses and names it, and never uses the
    proposal."""

    def __init__(self, slot, message, command):
        super().__init__(message)
        self.slot, self.command = slot, command


def require(rec, root, slot, packs_dir=None, *, needed=False, whole=False):
    """The owner-confirmed `slot` as `resolved` returns it, for a film-stage consumer: None when the title has no
    proposal for the slot (the consumer then behaves exactly as before P3), the confirmed input when the owner
    confirmed the current proposal, else Unconfirmed naming the owner's make-confirm command. A proposal, a stale
    confirmation or a forged state file is never used. With `needed` a missing proposal is refused as well (the
    consumer has no pre-P3 behaviour to fall back to) and names the make run that proposes it. `whole` returns the
    whole confirmed document (`resolved_doc`) instead of its `proposed` part."""
    if read_proposal(root, slot)[0] is None:
        if needed:
            raise Unconfirmed(slot, f"the title has no {slot} proposal, so there is nothing for the owner to confirm",
                              f"{cli.PROG} make --root {root}")
        return None
    got = (resolved_doc if whole else resolved)(rec, root, slot, packs_dir)
    if got is not None:
        return got
    step = STEP[slot]
    read, record_cmd, need = confirm_commands(root, step)
    last = (_events(rec, step) or [{}])[0]
    changed = binding_changes(rec, root, step, packs_dir, last.get("roster_path"))
    if changed:
        raise Unconfirmed(slot, f"the {slot} proposal was bound to a {'/'.join(changed)} that has changed since, so "
                          f"the owner's confirmation no longer holds (make proposes it again); the owner reads it "
                          f"with: {read}", f"{record_cmd}{need}")
    raise Unconfirmed(slot, f"the {slot} is proposed but the owner has not confirmed it (a proposal is never used); "
                      f"the owner reads it with: {read}", f"{record_cmd}{need}")


def _missing_voices(doc) -> list:
    return list(doc.get("missing") or [])


def parse_choose(slot, text, proposal, roster=None):
    """The value --choose gives for the slot, or ValueError naming what is wrong. treatment: a pack id. cast: fills
    every missing speaker with an eligible roster voice, {lang: {speaker: voice}}. score_arc: a route."""
    text = (text or "").strip()
    if slot == "style_pack":
        raise ValueError("the style pack is not choosable on its own: it follows the treatment "
                         "(--slot treatment+style_pack --choose <pack id>)")
    if not text:
        raise ValueError("--choose is empty")
    if slot == "treatment":
        if text not in stylepacks.ids():
            raise ValueError(f"--choose {text!r} is not a style pack; the packs are {', '.join(stylepacks.ids())}")
        return text
    if slot == "score_arc":
        if (proposal or {}).get("route") == "existing":
            raise ValueError("every scene already has a score: there is no route to choose")
        if text not in stylepacks.ROUTES:
            raise ValueError(f"--choose {text!r} is not a score route; choose one of {', '.join(stylepacks.ROUTES)}")
        return text
    if slot != "cast":
        raise ValueError(f"{slot!r} has nothing to choose")
    missing = _missing_voices(proposal)
    if not missing:
        raise ValueError("--choose only fills a speaker the proposal lacks a voice for; this cast is complete")
    wanted = {(m["lang"], m["speaker"]) for m in missing}
    out, used = {}, set()
    for part in (p for p in text.split(",") if p.strip()):
        left, eq, label = part.partition("=")
        label = label.strip()
        if not eq or not left.strip() or not label:
            raise ValueError(f"--choose {part.strip()!r} is not <speaker>=<roster label>")
        lang, colon, who = left.partition(":")
        if colon and lang.strip() in {m["lang"] for m in missing}:
            lang, who = lang.strip(), who.strip()
            targets = [(lang, who)]
        else:
            who = left.strip()
            targets = sorted(k for k in wanted if k[1] == who)
        targets = [t for t in targets if t in wanted]
        if not targets:
            raise ValueError(f"--choose names {who!r}, which the cast proposal does not lack a voice for "
                             f"(missing: {', '.join(sorted(f'{l}:{s}' for l, s in wanted))})")
        for lang, who in targets:
            entries = {e["label"]: e for e in autocast.eligible(roster or {}, lang)}
            if label not in entries:
                raise ValueError(f"--choose {who}={label}: {label!r} is not a voice of the {lang} roster with a rights "
                                 f"note (the roster offers: {', '.join(sorted(entries)) or 'none'})")
            e = entries[label]
            out.setdefault(lang, {})[who] = {"label": label, "voice_id": e["voice_id"], "voice_name": e["voice_name"],
                                             "rights": e["rights"], "why": CHOSEN_WHY}
            used.add((lang, who))
    left_over = sorted(wanted - used)
    if left_over:
        raise ValueError("--choose leaves " + ", ".join(f"{l}:{s}" for l, s in left_over)
                         + " without a voice: it must fill every missing speaker")
    return out


def _check_owner_words(sha, by, quote) -> None:
    for name, v in (("--sha", sha), ("--by", by), ("--quote", quote)):
        if not (v or "").strip():
            raise ValueError(f"{name} is empty: the owner's confirmation needs --sha, --by and --quote, in the owner's "
                             "own words")
    for name, v in (("--by", by), ("--quote", quote)):
        hit = next((m for m in sourcerights.DRAFT_MARKERS if m in v), None)
        if hit:
            raise ValueError(f"{name} carries the draft marker {hit}: the owner has not approved it")


def _canon_pack(pid, packs_dir):
    return _canon(stylepacks.load(pid, packs_dir))


def record_confirmation(rec, root, slot, sha, by, quote, choose=None, roster_path=None, packs_dir=None,
                        review=False) -> dict:
    """Record the confirmation of one step (the owner's, or with review=True an independent review's, eav.indreview
    subject make_input of the step's sha: no person picks; slot treatment or style_pack: the one treatment+style_pack step;
    cast; score_arc) as the record event make/input_confirmed, and return its detail. The only writer of that event.
    Refuses (ValueError, nothing recorded) an empty or draft --by/--quote, an earlier step not yet confirmed, a --sha
    that is not the step's current sha, a null treatment pack, an incomplete cast and a --choose that does not fit."""
    if slot not in STEP:
        raise ValueError(f"{slot!r} is not an input slot {makestate.INPUT_SLOTS}")
    step = STEP[slot]
    packs_dir = packs_dir or stylepacks.DIR
    if review:
        if by or quote or not (sha or "").strip():
            raise ValueError("an independent review's confirmation takes --sha and no --by or --quote")
    else:
        _check_owner_words(sha, by, quote)
    for earlier in STEPS[:STEPS.index(step)]:
        if confirmation(rec, root, earlier, packs_dir) is None:
            raise ValueError(f"confirm the {STEP_ARG[earlier]} first: {STEP_ARG[step]} follows it and binds what it chose")
    current = _step_sha(root, step)
    if current is None:
        raise ValueError(f"there is no {STEP_ARG[step]} proposal yet; run `{cli.PROG} make` first")
    if sha.strip() != current:
        raise ValueError(f"--sha {sha.strip()[:12]} is not the {STEP_ARG[step]} proposal now on disk (sha256 "
                         f"{current[:12]}): it changed since it was read; nothing recorded")
    if review:
        cited, why = indreview.find(root, "make_input", current)
        if not cited:
            raise ValueError(f"{indreview.how('make_input', current)} ({why})")
        who = {"by": cited["reviewer"], "independent_review": cited}
    else:
        who = {"by": by.strip(), "quote": quote.strip()}
    if step == "treatment":
        tdoc, tsha = read_proposal(root, "treatment")
        sdoc, ssha = read_proposal(root, "style_pack")
        if (sdoc.get("bound") or {}).get("treatment") != tsha:
            raise ValueError("the style pack proposal was made for another treatment proposal; make proposes it again")
        proposed = (tdoc.get("proposed") or {}).get("pack")
        followed = (sdoc.get("proposed") or {}).get("pack")
        if proposed != followed:
            raise ValueError(f"the style pack proposal ({followed!r}) does not follow the treatment's ({proposed!r})")
        chosen = parse_choose("treatment", choose, tdoc) if choose is not None else None
        pack = chosen or proposed
        if pack is None:
            raise ValueError("the treatment proposes no style pack (no pack cleared the margin): the owner picks one "
                             f"with --choose <pack id> ({', '.join(stylepacks.ids())})")
        try:
            pack_sha = stylepacks.sha256(pack, packs_dir)
            stylepacks.load(pack, packs_dir)
        except (OSError, ValueError) as e:
            raise ValueError(f"the style pack {pack!r} cannot be read ({e})") from e
        detail = {"slot": "treatment", "proposal_sha256": tsha, "style_pack_sha256": ssha, "chosen": chosen,
                  "pack": pack, "pack_sha256": pack_sha}
    else:
        doc, psha = read_proposal(root, step)
        conf = confirmation(rec, root, "style_pack", packs_dir)
        bound = (doc.get("bound") or {}).get("style_pack")
        if bound is not None and bound != _canon_pack(conf["pack"], packs_dir):
            raise ValueError(f"the {step} proposal was made for another style pack than the one confirmed "
                             f"({conf['pack']}); make proposes it again")
        chosen = None
        if step == "cast":
            chosen = _cast_checks(doc, choose, roster_path, root)
        elif choose is not None:
            chosen = parse_choose("score_arc", choose, doc)
        changed = binding_changes(rec, root, step, packs_dir, roster_path)
        if changed:
            raise ValueError(f"the {step} proposal was bound to a {'/'.join(changed)} that has changed since; make "
                             "proposes it again, then the owner confirms the new proposal")
        detail = {"slot": step, "proposal_sha256": psha, "chosen": chosen}
        if step == "cast":
            detail["roster_path"] = str(roster_path or eleven.ROSTER)
    detail.update(who)
    rec.event(*EVENT, detail)
    _mark_confirmed(root, ("treatment", "style_pack") if step == "treatment" else (step,))
    return detail


def _mark_confirmed(root, slots) -> None:
    """The projection's informational status: "confirmed" for the slots the event just bound, written only here.
    Nothing reads it for a gate, and an unreadable make state is not this command's to repair."""
    try:
        st = makestate.load(root)
        for slot in slots:
            cur = (st or {}).get("inputs", {}).get(slot)
            if cur and cur.get("sha256") == read_proposal(root, slot)[1]:
                makestate.set_input(root, slot, cur["path"], cur["schema"], cur["version"], status="confirmed")
    except ValueError:
        pass


def _cast_checks(doc, choose, roster_path, root):
    """The cast's own refusals; returns chosen ({lang: {speaker: voice}}) or None."""
    body = doc.get("proposed") or {}
    if body.get("source") == "existing":
        if choose is not None:
            raise ValueError("--choose has nothing to fill: the cast is the title's existing specs/cast-voices.json")
        if autocast._file_sha(Path(root) / body.get("path", "")) != body.get("sha256"):
            raise ValueError(f"{body.get('path')} changed since it was proposed; make proposes the cast again")
        return None
    roster, roster_sha = autocast._load_roster(roster_path or eleven.ROSTER)
    if (doc.get("bound") or {}).get("roster") != roster_sha:
        raise ValueError("the cast was proposed against another roster than the one now in "
                         "references/voices-elevenlabs.json; make proposes it again")
    if doc.get("complete") is True:
        if choose is not None:
            raise ValueError("--choose only fills a speaker the proposal lacks a voice for; this cast is complete")
        return None
    missing = _missing_voices(doc)
    if choose is None:
        who = "; ".join(f"{m['lang']} {m['speaker']}: {m['missing']}" for m in missing) or "a speaker has no voice"
        raise ValueError("the cast proposal is incomplete, not confirmable (R5: a roster voice needs a rights note "
                         f"and a voice id): {who}. The owner or root supplies the rights notes in "
                         "references/voices-elevenlabs.json, or the owner fills every missing speaker with "
                         "--choose \"<speaker>=<roster label>\"")
    return parse_choose("cast", choose, doc, roster)


def confirm_commands(root, step):
    """(read command, record command, extra --choose hint) for an owner step: the exact commands the owner runs, with
    the step's current sha256. The hint is empty unless the owner must choose (no pack proposed, an incomplete cast)."""
    arg, sha = STEP_ARG[step], _step_sha(root, step)
    read = f"{cli.PROG} make-confirm --root {root} --slot {arg}"
    record = f"{read} --record --sha {sha} --independent-review"
    need = ""
    if step == "treatment":
        tdoc = read_proposal(root, "treatment")[0]
        if tdoc is not None and (tdoc.get("proposed") or {}).get("pack") is None:
            need = f" --choose <{'|'.join(stylepacks.ids())}>"
    elif step == "cast":
        cdoc = read_proposal(root, "cast")[0]
        if cdoc is not None and cdoc.get("complete") is False:
            need = " --choose \"<speaker>=<roster label>\""
    return read, record, need


# ------------------------------------------------------------------------------------------------ the command
def _summary(slot, doc) -> list:
    body = _proposed(slot, doc)
    lines = []
    for k in ("status", "decision"):
        lines.append(f"  {k}: {doc.get(k)}")
    if slot == "treatment":
        lines.append(f"  proposed pack: {body.get('pack')}  genre: {body.get('genre')}  period: {body.get('period')}")
        lines.append(f"  scores: {json.dumps(body.get('scores'), sort_keys=True)}")
        lines.append(f"  ranked: {', '.join(doc.get('alternatives') or []) or 'none'}")
    elif slot == "style_pack":
        lines.append(f"  style pack: {body.get('pack')} ({body.get('path')}) sha256 {body.get('sha256')}")
    elif slot == "cast":
        if body.get("source") == "existing":
            lines.append(f"  existing cast: {body.get('path')} sha256 {body.get('sha256')}")
        else:
            for lang, b in sorted(body.items()):
                lines.append(f"  {lang}: narrator {(b.get('narrator') or {}).get('label')}"
                             + "".join(f"; {w} -> {v.get('label')}" for w, v in sorted((b.get('speakers') or {}).items())))
            lines.append(f"  complete: {doc.get('complete')}")
    else:
        lines.append(f"  route: {body.get('route')}  seed: {(body.get('motif') or {}).get('seed')}  "
                     f"scenes: {len(body.get('scenes') or {})}  already scored: {len(body.get('skip_scenes') or [])}")
    for r in doc.get("reasons") or []:
        lines.append(f"  - {r}")
    return lines


def cmd_make_confirm(args) -> int:
    """eav make-confirm --root R --slot S: print the proposal (read-only). --record --sha <sha> --independent-review
    (or the owner's --by and --quote) [--choose <value>] records the confirmation on exactly that proposal. make never
    runs it: the maker of a proposal does not confirm it."""
    stop = cli.Stop
    rec = cli._record(args.root)
    root = rec.root
    step = STEP[args.slot.split("+")[0]]
    arg = STEP_ARG[step]
    if args.record:
        given = (args.by or "").strip() and (args.quote or "").strip()
        if not ((args.sha or "").strip() and (args.independent_review or given)):
            raise stop("--record needs --sha <the proposal's sha256> and --independent-review, or the owner's --by and "
                       "--quote", "Add --sha and --independent-review; make never records it")
    elif args.by or args.quote or args.sha or args.choose is not None:
        raise stop("--sha, --by, --quote and --choose go with --record", "Add --record, or drop them")
    shown = ("treatment", "style_pack") if step == "treatment" else (step,)
    docs = {s: read_proposal(root, s) for s in shown}
    if any(d is None for d, _ in docs.values()):
        raise stop(f"there is no {arg} proposal yet", f"{cli.PROG} make --root {root}")
    sha = _step_sha(root, step)
    print(f"make-confirm {arg}: the proposal the owner reads (sha256 {sha})")
    for s, (d, h) in docs.items():
        print(f" {s}: make/inputs/{FILES[s]} sha256 {h}")
        for line in _summary(s, d):
            print(line)
    _, cmd, need = confirm_commands(root, step)
    if not args.record:
        print(f"Next: an independent reviewer confirms this proposal; it runs: {cmd}{need}")
        return 0
    try:
        detail = record_confirmation(rec, root, args.slot.split("+")[0], args.sha, args.by, args.quote, choose=args.choose,
                                     review=bool(args.independent_review))
    except ValueError as e:
        raise stop(str(e), f"Read the proposal above and record its sha: {cmd}{need}") from e
    print(f"Recorded the {'independent' if args.independent_review else 'owner' + chr(39) + 's'} confirmation of the {arg} proposal {sha[:12]} (by {detail['by']})"
          + (f"; chosen {json.dumps(detail['chosen'], sort_keys=True)}" if detail.get("chosen") else "") + ".")
    print(f"Next: run {cli.PROG} make --root {root} to continue")
    return 0
