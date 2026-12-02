"""`eav make`: the state machine. This part is `derive`: every stage and gate read from the record, never decided here.

`derive` reads the record, the plan, ledgers and journal and writes nothing. A gate passes only on an owner event or an
owner file the record names (make/quote_decided, the approved narration, episodes/owner_approved); a hand-edited
make/state.json is never read for a gate. Owner waits are never skipped: `pick_next` ranks them above any runnable step."""
import json
from datetime import datetime, timezone
from pathlib import Path

from . import cli, episodes, makequote, makestate, orchestrate
from .orchestrate import COMPUTE, OPERATOR, OWNER, REVIEWER, ROOT
from .record import Record, sha256_file

RANK = ("error", "cap", OWNER, ROOT, REVIEWER, OPERATOR, COMPUTE, "")
QUOTE_EVENT = ("make", "quote_decided")
MAKE_ALLOWED = ("init", "plan")   # make-quote --record and every film-estimate decision are the owner's, never make's
MAKE_REFUSED = orchestrate.REFUSED_FLAGS + ("--record", "--quote")
ELEVEN_LEDGER = "production/audiovisual/elevenlabs-ledger.json"
STEP_STAGE = {"plan_review": ("film", "G4"), "episodes_approve": ("watch", "G5"),
              "rights_clearance": ("publish", "G6"), "bundle": ("publish", "G6")}


def check_argv(argv) -> None:
    """ValueError unless argv is a command make itself runs (init, plan) without a refused flag or a unique prefix of
    one (argparse takes a prefix as the flag)."""
    argv = [str(a) for a in argv]
    if not argv or argv[0] not in MAKE_ALLOWED:
        raise ValueError(f"make never runs {argv[:1]}: it runs only {', '.join(MAKE_ALLOWED)} (and orchestrate)")
    bad = [a for a in argv[1:] if a.split("=")[0] in MAKE_REFUSED or a.startswith(orchestrate.REFUSED_PREFIXES) or (
        len(a.split("=")[0]) > 3 and a.startswith("--") and any(f.startswith(a.split("=")[0]) for f in MAKE_REFUSED
                                                                  + orchestrate.REFUSED_PREFIXES))]
    if bad:
        raise ValueError(f"make never passes {', '.join(bad)} (an owner decision)")


# ------------------------------------------------------------------------------------------------ the one next step
def _rank(s) -> int:
    key = s.state if s.state in ("error", "cap") else s.waiting_on
    return RANK.index(key) if key in RANK else len(RANK)


def pick_next(steps):
    """The step to act on: `error` and `cap` first, then by who waits (owner, root, reviewer, operator, compute, then
    runnable); ties keep plan order. None when every step is accepted (or there are none)."""
    open_ = [s for s in steps if s.state != "accepted"]
    return min(open_, key=_rank) if open_ else None   # min keeps the first of equal ranks


# ------------------------------------------------------------------------------------------------ small readers
def _one_line(text) -> str:
    return " ".join(str(text).split())


def _iso(now) -> str:
    n = now() if callable(now) else now
    return (n or datetime.now(timezone.utc)).isoformat()


def _quote_decided(rec):
    """The latest make/quote_decided event (the whole entry, so its time is known), else None. Task 3's
    makequote.decided reads the same event."""
    found = [e for e in rec.data["events"] if (e["stage"], e["result"]) == QUOTE_EVENT]
    return found[-1] if found else None


def _read_quote(root):
    p = Path(root) / "make" / "quote.json"
    try:
        q = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return q if isinstance(q, dict) and isinstance(q.get("sha256"), str) else None


def _quote_block(q):
    if q is None:
        return None
    films = q.get("films") or []
    basis = "measured" if films and all(f.get("basis") == "measured" for f in films) else "provisional"
    return {"path": "make/quote.json", "sha256": q["sha256"], "decided_sha256": None,
            "complete": bool(q.get("complete")), "basis": basis}


def _event_evidence(e) -> dict:
    return {"stage": e["stage"], "result": e["result"], "at": e["at"]}


def _mtime_iso(*paths):
    for p in paths:
        try:
            if p is not None and Path(p).is_file():
                return datetime.fromtimestamp(Path(p).stat().st_mtime, timezone.utc).isoformat()
        except OSError:
            pass
    return None


def _owner_file_at(root, job_id):
    """When the owner's approval of this narration was written: the approval file, else the owner's record."""
    from . import narration_bundle
    owner = narration_bundle._owner_record(Path(root), cli.OWNER_RECORD)
    return _mtime_iso(Path(root) / "maison" / narration_bundle.APPROVAL_FILE, owner)


def _approval_event(rec, t):
    """The episodes/owner_approved event whose approval is in force for t, else None."""
    ap = episodes.approval_in_force(rec, t)
    if not ap:
        return None
    for e in reversed(rec.data["events"]):
        if e["stage"] == "episodes" and e["result"] == "owner_approved" and e["detail"] == ap:
            return e
    return {"stage": "episodes", "result": "owner_approved", "at": None, "detail": ap}


def _langs(langs, source_lang) -> list:
    codes = list(dict.fromkeys(str(x) for x in langs or []))
    if source_lang and source_lang not in codes:
        codes.insert(0, source_lang)
    src = source_lang or (codes[0] if codes else "")
    out = []
    for c in codes:
        if c == src:
            out.append({"lang": c, "role": "source", "ai_translation": False, "label": None})
        else:
            out.append({"lang": c, "role": "translation", "ai_translation": True, "label": makestate.AI_LABEL,
                        "status": "pending_p4"})
    return out


# ------------------------------------------------------------------------------------------------ derive
def derive(root, source_path, langs, config, now=None) -> dict:
    """A makestate document for this title, every stage and gate read from the record. Pure: it writes nothing and
    runs nothing. `waiting` says who acts next and `waiting["next"]` is the one sentence for them."""
    root, source_path = Path(root), Path(source_path)
    cmd = f"{cli.PROG} make {source_path} --root {root} --langs {','.join(langs)}"
    exp, stop, rec, load_err = None, None, None, None
    try:
        exp = cli._json(source_path)
    except (OSError, ValueError):
        exp = None
    if (root / "record.json").is_file():
        try:
            rec = Record.load(root)
        except (OSError, ValueError) as e:
            load_err = str(e)
    else:
        try:
            cli._validate_export(source_path)
        except cli.Stop as e:
            stop = e
    exp = exp if isinstance(exp, dict) else {}
    rsrc = rec.data.get("source", {}) if rec else {}
    lang = rsrc.get("language") or exp.get("language") or ""
    slug = (rec.data.get("title_slug") if rec else None) or source_path.stem
    edition = rsrc.get("edition_id") or (exp.get("edition_id") if isinstance(exp.get("edition_id"), str) else "") \
        or "unknown"
    pd = (rsrc.get("public_domain_evidence") is True) if rec else (exp.get("public_domain_evidence") is True)
    sha = rsrc.get("export_sha256")
    if sha is None and source_path.is_file():
        sha = sha256_file(source_path)
    doc = makestate.new(slug, edition, "real", {
        "kind": "maison_export", "path": "source.json" if rec else str(source_path), "sha256": sha,
        "language": lang, "adapter": None, "rights": {"public_domain_evidence": pd}}, _langs(langs, lang))
    doc["updated_at"] = _iso(now)
    gates = doc["gates"]

    def finish(stage, status, on, gate, text):
        doc["stage"] = stage
        i = makestate.STAGES.index(stage)
        for k, s in enumerate(makestate.STAGES):
            doc["stages"][s]["status"] = "done" if k < i else (status if k == i else "pending")
        if gate:
            gates[gate].update(status="waiting", evidence=None)
        doc["waiting"] = {"on": on, "gate": gate, "stage": stage, "next": _one_line(text)}
        return doc

    # --- source / init / plan
    if rec is None and load_err is None:
        if stop is not None:
            hint = str(stop.next_action)
            if "earnalism-book-production" not in hint:
                hint += " (earnalism-book-production)"
            return finish("source", "waiting", OWNER, "G1",
                          f"The owner clears the source, then re-runs {cmd}: {stop} ({hint})")
        return finish("init", "pending", "nobody", None,
                      f"Run {cmd}: it validates the cleared export, initialises the title root and plans it")
    inits = [e for e in rec.data["events"] if (e["stage"], e["result"]) == ("init", "ok")] if rec else []
    if rec is None or not inits or not (root / "source.json").is_file():
        why = load_err or "record.json exists but init did not finish (no init event or no source.json)"
        return finish("init", "error", OWNER, None,
                      f"The owner looks at {root} ({_one_line(why)}); make never runs a second init: "
                      f"{cli.PROG} status --root {root}")
    gates["G1"].update(status="passed", evidence=_event_evidence(inits[-1]))
    if not (root / "plan.json").is_file():
        return finish("plan", "pending", "nobody", None, f"Run {cmd}: it plans the title ({cli.PROG} plan --root {root})")

    # --- G2: the owner's decision on the whole-run quote, bound by sha
    q = _read_quote(root)
    doc["quote"] = _quote_block(q)
    ev = _quote_decided(rec)
    decided = ev["detail"].get("sha256") if ev else None
    if doc["quote"]:
        doc["quote"]["decided_sha256"] = decided
    # The decision stands while the quote is the one decided, or a newer one is within it (a cheaper measured figure);
    # a higher credit total or film figure, another source or other priced languages reopen it. The film-estimate hold
    # reopens by itself (its decision binds the estimate sha256).
    reasons = [] if (ev and q and decided == q["sha256"]) else (
        makequote.drift(ev["detail"], q) if ev and q else [])
    if not (ev and q and not reasons):
        sha_arg = q["sha256"] if q else "<sha of the printed quote>"
        if ev and q:
            lead = "The quote changed since the owner decided it (" + "; ".join(reasons) + "); "
        elif q is None:
            lead = f"The whole-run quote is not written yet (run {cmd} to price it); "
        else:
            lead = ""
        return finish("quote", "waiting", OWNER, "G2",
                      f"{lead}The owner reads the whole-run quote ({cli.PROG} make-quote --root {root}) and records the "
                      f"decision: {cli.PROG} make-quote --root {root} --record --sha {sha_arg} --by <owner> "
                      "--quote \"<the owner's words>\"")
    gates["G2"].update(status="passed", evidence=_event_evidence(ev))

    # --- narration (root) and G3 (the owner listens)
    films = cli._plan(rec)["plan"]["films"]
    targets = [cli._film_target(i) for i in range(1, len(films) + 1)]
    missing = [t for t in targets if cli._latest_job(rec, "narration", t) is None]
    if missing:
        return finish("narration", "waiting", ROOT, None,
                      f"Root (the integration line) generates and imports the narration of {', '.join(missing)} against "
                      f"the ElevenLabs ledger {ELEVEN_LEDGER}; make never reserves, issues or settles ElevenLabs credits")
    pvs = {t: cli._approved_voice(rec, root, t) for t in targets}
    unapproved = [t for t, pv in pvs.items() if not (pv and pv.get("ok"))]
    if unapproved:
        jobs = ", ".join(str(cli._latest_job(rec, "narration", t)["job_id"]) for t in unapproved)
        return finish("voice_listen", "waiting", OWNER, "G3",
                      f"The owner listens to the narration takes of {jobs} and records the approval of exactly those "
                      f"takes (job id and takes digest in {cli.OWNER_RECORD}, or maison/narration-only-approval.json)")
    first = pvs[targets[0]]
    gates["G3"].update(status="passed", evidence={"stage": "voice_listen", "result": "owner_approved",
                                                  "at": _owner_file_at(root, first["job_id"])})

    # --- film: orchestrate's own next step decides who waits
    try:
        step = pick_next(orchestrate.scan(root, config, now if isinstance(now, datetime) else None))
    except Exception as e:   # the scan could not read the title: an owner-visible error, never a skipped wait
        return finish("film", "error", OWNER, None,
                      f"The owner looks at why the film steps cannot be read ({type(e).__name__}: {_one_line(e)}): "
                      f"{cli.PROG} status --root {root}")
    approvals = [_approval_event(rec, t) for t in targets]
    if all(approvals):
        gates["G5"].update(status="passed", evidence=_event_evidence(approvals[-1]))
    if step is None:
        return finish("film", "pending", "nobody", None, f"Run {cmd}: orchestrate has no open film step")
    stage, gate = STEP_STAGE.get(step.state, ("film", None))
    on = step.waiting_on if step.waiting_on in makestate.WAIT_ON else ("owner" if step.state in ("error", "cap")
                                                                      else "nobody")
    if on == "nobody":
        text = f"Run {cmd}: it runs {cli.PROG} {' '.join(step.argv)} through orchestrate" if step.argv \
            else f"Run {cmd}: {step.text}"
    elif gate == "G6" and step.state == "rights_clearance":
        text = (f"The owner completes and approves maison/{cli.EVIDENCE_DRAFT} (territories, terms, text and cover "
                "licences); nothing is staged or published by make")
    elif gate == "G6":
        text = f"{step.text}; nothing is staged or published by make"
    elif step.state == "cap":   # the film-estimate hold stays the owner's; the quote never stands in for it
        within = "above" if makequote.drift(ev["detail"], q) else "within"
        text = (f"{step.text} (this figure is {within} the approved quote; only film-estimate --record, or "
                f"make-quote --record on the identical figure, decides it)")
    else:
        text = step.text
    return finish(stage, "waiting" if on != "nobody" else "pending", on, gate, text)


def next_text(state) -> str:
    """The single `Next:` sentence of a derived state: no newline, no `Next:` prefix."""
    w = (state or {}).get("waiting") or {}
    text = _one_line(w.get("next") or "")
    if text:
        return text
    return f"Run {cli.PROG} make <source> --root <root> --langs <langs> to continue"
