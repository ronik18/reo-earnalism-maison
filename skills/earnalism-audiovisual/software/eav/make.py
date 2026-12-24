"""`eav make`: the state machine. This part is `derive`: every stage and gate read from the record, never decided here.

`derive` reads the record, the plan, ledgers and journal and writes nothing. A gate passes only on an owner event or an
owner file the record names (make/quote_decided, the approved narration, episodes/owner_approved); a hand-edited
make/state.json is never read for a gate. Owner waits are never skipped: `pick_next` ranks them above any runnable step."""
import fcntl
import hashlib
import json
import os
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path

from . import (cli, compose, eleven, episodes, langedit, langtext, makeinputs, makequote, makereview, makestate, narrloop,
               narrorder, orchestrate, promo, rubric, scorearc, shotplan, sourcerights, stylepacks, treatment)
from . import indreview
from .orchestrate import COMPUTE, OPERATOR, OWNER, REVIEWER, ROOT
from .record import Record, sha256_file

RANK = ("error", "cap", OWNER, ROOT, REVIEWER, OPERATOR, COMPUTE, "")
QUOTE_EVENT = ("make", "quote_decided")
INPUT_EVENT = makeinputs.EVENT   # the owner's confirmation event: written only by make-confirm --record
PROPOSED_EVENT = ("make", "input_proposed")   # {slot, sha256, bound}: journalled each time a new proposal file is written
STEP_SLOTS = {"treatment": ("treatment", "style_pack"), "cast": ("cast",), "score_arc": ("score_arc",)}   # one owner step each
# make-quote --record, every film-estimate decision and make-confirm are the owner's, never make's. Proposals are built
# in-process (makeinputs.write_proposal), never through a command. Narration orders are written in-process too
# (narrorder.write); ElevenLabs reserve, issue, settle and import-take stay root's provider step, so `eleven`,
# `import-take`, `bundle-audio` and `--redo` are refused like every owner flag.
MAKE_ALLOWED = ("init", "plan", "split-takes", "score", "lang-root", "adopt")
MAKE_REFUSED = orchestrate.REFUSED_FLAGS + ("--choose", "make-confirm",   # make-confirm and make-review are the owner's
                                            "make-review", "--redo", "import-take", "eleven", "bundle-audio",
                                            "--waive", "social", "bundle-film", "r2-upload", "r2-probe",   # P5: no publish
                                            "--record", "--quote")
ORDER_EVENT = ("make", "narration_ordered")   # {lang, n, sha256, kind, takes, max_credits}: journalled per order written
P4_AWARE_EVENT = ("make", "p4_aware")         # the title's narration runs through the loop (see _p4_applies)
P5_AWARE_EVENT = ("make", "p5_aware")         # the title's G5 carries the quality rubric report (see _p5_applies)
P6_AWARE_EVENT = makequote.P6_AWARE_EVENT    # closing before the first G2; the quote at the worst case (see _p6_applies)
RUBRIC_EVENT = ("make", "rubric_written")     # {target, lang, sha256, verdict, blocking_fails}: journalled when the report's sha changes
PROMO_DRAFTED_EVENT = ("make", "promo_drafted")   # {lang, n, sha256, status, problems}: journalled per draft make cuts
# A derived language's lane (P4, shared visuals): make writes these in-process in the child root and journals them there
INPUT_EVENT_LANG = ("make", "derived_input_written")   # {lang, scene, path, sha256}: a proposal, never an approval
ADOPT_SPEC_EVENT = ("make", "adopt_spec_written")       # {lang, scene, path, sha256}: the record-source spec adopt reads
SCORE_SPECS_EVENT = ("make", "score_specs_written")     # {lang, scene, files}: the cue spec copied, the fx recomputed
LOCK_NAME = ".make.lock"
JOURNAL_STAGE = "make"
JOURNAL_FILE = "journal.jsonl"   # <root>/make/: events written before the record exists, replayed into it after init
DRY_SENTINEL = "make/DRY_RUN"   # written by the test harness when it builds a dry-run root; the shipped CLI never writes it
REPO = Path(__file__).resolve().parents[4]   # the checkout that contains eav/ (skills/earnalism-audiovisual/software/eav)
PRODUCTION = REPO / "production" / "audiovisual"
MODE_NAMES = ("real", "dry_run")
SRC_FILE = "src.json"   # <root>/make/src.json: the adapter's document, written only by run through sources.write_src
ADAPTED_EVENT = ("make", "source_adapted")   # G1's evidence for a text or series source
MAX_STEPS = 8   # make stages (init, plan, a hand-over to orchestrate) in one run
ELEVEN_LEDGER = "production/audiovisual/elevenlabs-ledger.json"
STEP_STAGE = {"plan_review": ("film", "G4"), "episodes_approve": ("watch", "G5"),
              "rights_clearance": ("publish", "G6"), "bundle": ("publish", "G6")}


def _is_flag(given, flag) -> bool:
    """`given` is `flag` or a unique prefix argparse would take for it (more than `--x`)."""
    g = given.split("=")[0]
    return g == flag or (len(g) > 3 and g.startswith("--") and flag.startswith(g))


def check_argv(argv, confirmed_cast=False) -> None:
    """ValueError unless argv is a command make itself runs (MAKE_ALLOWED) without a refused flag or a unique prefix of
    one (argparse takes a prefix as the flag). `score` takes no flag but --root (never --redo or --rates);
    `split-takes --assign-voices` only when the caller says the owner confirmed the cast; `adopt` never takes --reason."""
    argv = [str(a) for a in argv]
    if not argv or argv[0] not in MAKE_ALLOWED:
        raise ValueError(f"make never runs {argv[:1]}: it runs only {', '.join(MAKE_ALLOWED)} (and orchestrate)")
    bad = [a for a in argv[1:] if a.split("=")[0] in MAKE_REFUSED or a.startswith(orchestrate.REFUSED_PREFIXES) or (
        len(a.split("=")[0]) > 3 and a.startswith("--") and any(f.startswith(a.split("=")[0]) for f in MAKE_REFUSED
                                                                  + orchestrate.REFUSED_PREFIXES))]
    if bad:
        raise ValueError(f"make never passes {', '.join(bad)} (an owner decision)")
    flags = [a for a in argv[1:] if a.startswith("-")]
    if argv[0] == "score" and any(not _is_flag(a, "--root") for a in flags):
        raise ValueError(f"make runs score only as `score <job> --root R`, never with "
                         f"{', '.join(a for a in flags if not _is_flag(a, '--root'))}")
    if argv[0] == "split-takes" and not confirmed_cast and any(_is_flag(a, "--assign-voices") for a in flags):
        raise ValueError("make runs split-takes --assign-voices only on a cast the owner confirmed")
    if argv[0] == "adopt" and any(_is_flag(a, "--reason") for a in flags):
        raise ValueError("make never passes --reason to adopt (an owner decision)")


# ------------------------------------------------------------------------------------------------ the one next step
def _rank(s) -> int:
    key = s.state if s.state in ("error", "cap") else s.waiting_on
    return RANK.index(key) if key in RANK else len(RANK)


def is_idle(step) -> bool:
    """A step nobody waits on and nothing runs for (a scene cut and passed qc): no argv, no one named, not an error or a
    cap. An owner, root, reviewer, operator or compute wait is never idle."""
    return step.argv is None and step.waiting_on == "" and step.state not in ("error", "cap")


def pick_next(steps):
    """The step to act on: `error` and `cap` first, then by who waits (owner, root, reviewer, operator, compute, then
    runnable), then idle steps (chosen only when nothing else is open); ties keep plan order. None when every step is
    accepted (or there are none)."""
    open_ = [s for s in steps if s.state != "accepted"]
    return min(open_, key=lambda s: (is_idle(s), _rank(s))) if open_ else None   # min keeps the first of equal ranks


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


APPROVALS = ("owner_approved", "review_approved")


def _approval_event(rec, t):
    """The approval event (episodes/owner_approved or review_approved) in force for t, else None."""
    ap = episodes.approval_in_force(rec, t)
    if not ap:
        return None
    for e in reversed(rec.data["events"]):
        if e["stage"] == "episodes" and e["result"] in APPROVALS and e["detail"] == ap:
            return e
    return {"stage": "episodes", "result": "review_approved" if ap.get("independent_review") else "owner_approved",
            "at": None, "detail": ap}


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


# ------------------------------------------------------------------------------------------------ the source spec
def source_spec(args=None, **kw) -> dict:
    """SourceSpec {kind, path, slug, language, rights} from the make arguments (a Namespace or keyword arguments
    source, series, rights, slug, source_lang). Nothing is defaulted: slug, language and rights stay None until given.
    ValueError for a URL, a series without an outline, or a text path that does not exist (sources.detect says why);
    any other path stays a Maison export, as in P1, so an unreadable export is the owner's G1 wait."""
    from . import sources   # lazily: sources imports cli
    get = (lambda k: getattr(args, k, None)) if args is not None and not isinstance(args, dict) \
        else (lambda k: (args or {}).get(k))
    g = lambda k: kw[k] if k in kw else get(k)   # noqa: E731
    path, is_series = g("source"), bool(g("series"))
    s = str(path)
    try:
        kind = sources.detect(s, series=is_series)
    except ValueError:
        suffix = Path(s).suffix.lower()
        if "://" in s or is_series or Path(s).is_dir() or suffix in sources.TEXT_SUFFIXES:
            raise
        kind = "maison_export"
    adapted = kind != "maison_export"
    return {"kind": kind, "path": s, "slug": (g("slug") or None) if adapted else None,
            "language": (g("source_lang") or None) if adapted else None,
            "rights": (str(g("rights")) if g("rights") else None) if adapted else None}


def _as_spec(source) -> dict:
    """A SourceSpec as given, or P1's shim: a bare path is a Maison export."""
    if isinstance(source, dict):
        return {"slug": None, "language": None, "rights": None, **source}
    return {"kind": "maison_export", "path": str(source), "slug": None, "language": None, "rights": None}


def _adapt(spec, slug=None, language=None):
    """The adapter's verdict for this spec: {"doc", "gate", "adapter", "input_sha256", ...}. ValueError when the
    source cannot be adapted (the owner fixes it). Pure: it reads files and writes nothing."""
    from . import series, sources
    build = series.build_series if spec["kind"] == "series" else sources.build_text
    return build(spec["path"], slug=slug or spec["slug"], language=language or spec["language"],
                 rights_path=spec["rights"], policy_path=sourcerights.POLICY)


def _input_sha(kind, path) -> str:
    from . import series, sources
    return series.scripts_sha256(path) if kind == "series" else sources.input_sha256(path)


def _adapter_cmd(spec, root, langs, fresh) -> str:
    parts = [f"{cli.PROG} make {spec['path']}"] + (["--series"] if spec["kind"] == "series" else [])
    parts += [f"--root {root}", f"--langs {','.join(langs)}"]
    if fresh and spec["kind"] != "maison_export":
        parts += [f"--slug {spec['slug']}", f"--source-lang {spec['language']}"]
    return " ".join(parts)


def _regions_text() -> str:
    try:
        return ", ".join(sourcerights.active_regions(sourcerights.POLICY)[0])
    except ValueError:
        return "every active region in contracts/publication-policy.json"


def _g1_text(spec, root, langs, res, err) -> tuple:
    """(who waits, the one sentence) for a source the adapter did not pass. Never names a default: what the owner or
    the reviewer must supply, where it is described and the exact command to run again."""
    base = _adapter_cmd(spec, root, langs, True)
    if err is not None:
        return OWNER, f"The owner fixes the source ({err}), then re-runs {base}"
    gate, sha = res["gate"], res["input_sha256"]
    reasons = "; ".join(gate["reasons"])
    if gate["on"] == "reviewer":
        fc = Path(spec["path"]).parent / "factcheck.json"
        return REVIEWER, (f"The reviewer fact-checks every claim and writes {fc} (schema eav.series-factcheck/1, "
                          f"scripts_sha256 {sha}, role reviewer, by, a verdict per citation; see references/sources.md), "
                          f"then re-run {base}{' --rights ' + spec['rights'] if spec['rights'] else ''} ({reasons})")
    if gate["on"] == "root":
        return ROOT, f"Root restores the publication policy or the rights tooling ({reasons}), then re-run {base}"
    what = "the script sign-off (basis owned_original)" if spec["kind"] == "series" else "the rights evidence"
    where = spec["rights"] or f"{root}/make/rights/{spec['slug']}.json"
    return OWNER, (f"The owner writes {what} as an eav.source-rights/1 file at {where} (basis, by, quote, at, "
                   f"input_sha256 {sha}, a status for every region {_regions_text()}, the evidence files; see "
                   f"references/sources.md), then re-run {base} --rights {where}; make never writes it or infers a basis "
                   f"({reasons})")



def _text_path(spec, rad, root=None) -> str:
    """The text to compare with the recorded adapter input: the one given now, else the one recorded at init (a
    repo-relative record resolves in the checkout holding `root`)."""
    from . import sourcerights
    if spec["kind"] != "maison_export":
        return spec["path"]
    return str(sourcerights.resolve_stored(rad["input_path"], root)) if rad.get("input_path") else "None"


def _text_now(spec, rad, root=None):
    """The sha256 of the input text now (None when it cannot be read: that reopens G1 as well)."""
    try:
        return _input_sha(rad.get("id"), _text_path(spec, rad, root))
    except (ValueError, OSError):
        return None


def _rebase_cmd(root) -> str:
    return f"{cli.PROG} rebase-source {root}/make/{SRC_FILE} --root {root} --reason \"<why the text changed>\""


def _rewrite(spec, rec, rad):
    """The adapter's verdict for the changed text under the owner's new evidence, or None while there is none."""
    if spec["kind"] == "maison_export" or not spec["rights"]:
        return None
    try:
        res = _adapt(spec, slug=rec.data["title_slug"], language=rec.data["source"]["language"])
    except (ValueError, OSError):
        return None
    return res if res["gate"]["status"] == "passed" else None


def _changed_text(spec, root, langs, rec, rad, now_sha) -> str:
    cmd = _adapter_cmd(spec, root, langs, False)
    head = (f"The text changed since init (recorded {str(rad.get('input_sha256'))[:12]}, now "
            f"{str(now_sha)[:12] if now_sha else 'unreadable'}): ")
    if _rewrite(spec, rec, rad) is not None:
        return (head + f"the owner's evidence for the new text holds and make wrote {root}/make/{SRC_FILE}; the owner "
                f"runs {_rebase_cmd(root)} (owner), then re-run {cmd}")
    return (head + f"the owner writes rights for the new text (eav.source-rights/1 with the new input_sha256, "
            f"references/sources.md) and re-runs {cmd} --rights <that file>, then runs {_rebase_cmd(root)} (owner); "
            "make never runs rebase-source")


# ------------------------------------------------------------------------------------------------ the owner's inputs
def _proposal_for(root, slot, rec, langs) -> dict:
    """The proposal document `slot` should hold now, from its inputs only (pure: it writes nothing and never reads a
    confirmation of its own slot). It dispatches on the slot, never on a pack id: the treatment over source.json, the
    style pack that follows it, the cast and the score arc from the style pack the owner confirmed. ValueError when an
    input it needs is missing or not confirmed."""
    root = Path(root)
    if slot == "treatment":
        src = cli._json(root / "source.json")
        ad = rec.data["source"].get("adapter")
        return treatment.propose(None, src, ad["id"] if isinstance(ad, dict) else "maison_export", stylepacks.DIR)
    if slot == "style_pack":
        tdoc, tsha = makeinputs.read_proposal(root, "treatment")
        if tdoc is None:
            raise ValueError("no treatment proposal yet")
        return makeinputs.style_pack_doc(tdoc, tsha)
    chosen = makeinputs.resolved_doc(rec, root, "style_pack")
    if chosen is None or not (chosen.get("proposed") or {}).get("definition"):
        raise ValueError("the style pack is not confirmed yet")
    pack = chosen["proposed"]["definition"]
    if slot == "cast":
        return makeinputs.cast_doc(root, list(langs), pack)
    if slot == "score_arc":
        _, plan, _ = eleven._root_inputs(root)
        cast, _ = eleven._cast(root, rec.data, plan)
        return scorearc.propose(root, pack, cli._json(root / "plan.json"), cast, rec.data["source"]["edition_id"])
    raise ValueError(f"{slot!r} is not an input slot {makestate.INPUT_SLOTS}")


def _current(root, slot, rec, langs):
    """(fresh proposal, why it cannot be built): the proposal the slot should hold, or None and the reason."""
    try:
        return _proposal_for(root, slot, rec, langs), None
    except (ValueError, OSError, KeyError, TypeError, IndexError) as e:
        return None, _one_line(e)


def _file_sha(root, slot):
    try:
        return makeinputs.read_proposal(root, slot)[1]
    except ValueError:
        return None   # unreadable: stale, make writes it again


def _stale(root, slot, fresh) -> bool:
    """True when the proposal file is missing, unreadable, edited, or its `bound` no longer matches the inputs it was
    made from. The score arc is compared by `bound` alone: film progress after the quote (a scene scored) is not an
    input and never reopens it."""
    try:
        have, sha = makeinputs.read_proposal(root, slot)
    except ValueError:
        return True
    if not isinstance(have, dict) or have.get("bound") != fresh.get("bound"):
        return True
    return slot != "score_arc" and sha != makeinputs.sha256_doc(fresh)


def _owner_text(root, step) -> str:
    """The owner's confirm sentence for a step whose proposals are current: what was proposed (a proposal, not a
    decision), the command that reads it and the exact one that records it."""
    read, record, need = makeinputs.confirm_commands(root, step)
    doc = makeinputs.read_proposal(root, step)[0] or {}
    body = doc.get("proposed") if isinstance(doc.get("proposed"), dict) else {k: v for k, v in doc.items() if k != "bound"}
    if step == "treatment":
        pack = body.get("pack")
        what = (f"make proposes the style pack {pack} for this source (genre {body.get('genre')}, period "
                f"{body.get('period')})") if pack else "make proposes no style pack (none cleared the margin), so the reviewer chooses one"
        who = "the treatment and its style pack are confirmed in one step"
    elif step == "cast":
        who = "the cast is confirmed next"
        if body.get("source") == "existing":
            what = f"make proposes the existing {body.get('path')} unchanged"
        else:
            parts = [f"{lang}: narrator {((b or {}).get('narrator') or {}).get('label')}" + "".join(
                f", {w} {v.get('label')}" for w, v in sorted(((b or {}).get("speakers") or {}).items()))
                for lang, b in sorted(body.items())]
            what = "make proposes " + "; ".join(parts)
            if doc.get("complete") is False:
                miss = "; ".join(f"{m['lang']} {m['speaker']}: no qualifying voice: {m['missing']}"
                                 for m in doc.get("missing") or [])
                what += (f". The proposal is incomplete ({miss}); root supplies the missing voice rights "
                         "notes in references/voices-elevenlabs.json, or the reviewer fills every missing speaker with "
                         "--choose")
    else:
        who = "the score arc is confirmed next"
        what = (f"make proposes the {body.get('route')} route, motif seed {(body.get('motif') or {}).get('seed')}, "
                f"{len(body.get('scenes') or {})} scene(s), {len(body.get('skip_scenes') or [])} already scored")
    return (f"{who[0].upper() + who[1:]}: {what}; it is a proposal, not a decision. It is read with {read}, "
            f"then an independent reviewer confirms it (no person is asked): {record}{need}")


def _input_wait(root, rec, langs):
    """(step, kind, text) for the first owner input step not confirmed on a current proposal, else None. kind
    "propose": a proposal is missing or no longer matches its inputs (run builds it); kind "owner": the owner's confirm
    wait. Reads only the proposal files and the record, never make/state.json."""
    for step in makeinputs.STEPS:
        for slot in STEP_SLOTS[step]:
            fresh, err = _current(root, slot, rec, langs)
            if err is not None:   # an input it needs is missing or unreadable: the owner or root fixes it
                return step, "owner", (f"The owner or root fixes what the {step} proposal needs (make cannot propose the "
                                       f"{slot}: {err}), then run {_make_cmd(root, langs)} again")
            if _stale(root, slot, fresh):
                return step, "propose", (f"Run {_make_cmd(root, langs)}: it proposes the {step} (a proposal; the owner "
                                         "confirms it)")
        if makeinputs.confirmation(rec, root, step) is None:
            return step, "owner", _owner_text(root, step)
    return None


def _make_cmd(root, langs) -> str:
    return f"{cli.PROG} make --root {root} --langs {','.join(langs)}"


P3_AWARE_EVENT = ("make", "p3_aware")


def _p3_applies(root, rec, decided) -> bool:
    """The P3 input waits apply to every title except one that passed the quote before any proposal existed AND was never
    seen by a P3-aware make: a G2 decision with no proposal file, no confirmation and no `make/p3_aware` marker is a title
    started before P3, and its waits stay as they were. A title a P3-aware make started (or ran, while it was
    still undecided) carries the marker, so a quote-only run plus the owner's `make-quote --record` can never turn it
    into a pre-P3 title."""
    if not decided:
        return True
    d = Path(root) / makeinputs.DIR
    return any((d / f).is_file() for f in makeinputs.FILES.values()) or any(
        (e["stage"], e["result"]) in (makeinputs.EVENT, P3_AWARE_EVENT) for e in rec.data["events"])


def _mark_p3_aware(root, journal=None) -> None:
    """Record, once, that a P3-aware `make` has handled this title while its quote was still undecided. Written through
    the make journal, so a title `make` initialises gets it with its first record (replayed at init). Never for a title
    whose quote was already decided without it, and never by `make --quote`, which writes only quote.json and
    state.json: that one keeps the pre-P3 waits."""
    journal = journal or Journal(root)
    events = journal.events()
    if any((e["stage"], e["result"]) == P3_AWARE_EVENT for e in events) \
            or any((e["stage"], e["result"]) == QUOTE_EVENT for e in events):
        return
    journal.emit(P3_AWARE_EVENT[1], {})


def _p4_applies(rec) -> bool:
    """The narration loop (narrloop.next_action) drives this title's narration only when a P4-aware make marked it
    (`make/p4_aware`) before it had any narration. A title without the marker keeps the narration waits it had before
    P4: root generates and imports, then an independent review checks the takes (G3)."""
    return rec is not None and any((e["stage"], e["result"]) == P4_AWARE_EVENT for e in rec.data["events"])


def _p5_applies(rec) -> bool:
    """The quality rubric (rubric.py) is attached to this title's G5 and holds it on a failing item only when a P5-aware
    make marked the title (`make/p5_aware`) on its first run, before it had a film. A title without the marker keeps the
    G5 wait it had before P5, word for word. The rubric proposes and never approves: only the owner's `episodes
    --approve` passes G5."""
    return rec is not None and any((e["stage"], e["result"]) == P5_AWARE_EVENT for e in rec.data["events"])


def _p6_applies(rec) -> bool:
    """The operator's spoken-closing wait comes before the owner's first quote decision (G2), so the first quote prices
    the closing's characters and G2 never reopens for them, only when a P6-aware make marked the title (`make/p6_aware`)
    on its first run, before any quote decision. A title without the marker keeps its frames wait after G2, word for
    word."""
    return rec is not None and any((e["stage"], e["result"]) == P6_AWARE_EVENT for e in rec.data["events"])


def _eleven_ledger(rec) -> Path:
    """The ElevenLabs ledger beside the title's pinned allowance ledger (as the quote reads it)."""
    return cli._estimate_ledger(rec).path.parent / "elevenlabs-ledger.json"


def _mark_p4_aware(root, journal=None, run_id=None) -> None:
    """Record, once, that a P4-aware `make` handles this title's narration through the loop: only on make's first run
    of the title (no earlier make run on its journal or record; `run_id` is this run's) and only while it has no
    narration (no narration job on its record and no row of its title and edition on the ElevenLabs ledger). Written
    through the make journal, so a title `make` initialises gets it with its first record (replayed at init). A title an
    earlier make ran, or one with narration, is never marked: it keeps its pre-P4 narration waits."""
    root = Path(root)
    journal = journal or Journal(root)
    events = journal.events()
    if any((e["stage"], e["result"]) == P4_AWARE_EVENT for e in events) or any(
            e["result"] == "run_started" and e["detail"].get("run_id") != run_id for e in events):
        return
    if (root / "record.json").is_file():
        try:
            rec = Record.load(root)
            if (root / "plan.json").is_file() and any(
                    cli._latest_job(rec, "narration", cli._film_target(i), imported=False) is not None
                    for i in range(1, len(cli._plan(rec)["plan"]["films"]) + 1)):
                return
            if any(j["kind"] == "narration" for j in cli._jobs(rec)) or any(
                    e["stage"] == "cli" and e["result"] == "job_target" and e["detail"].get("kind") == "narration"
                    for e in rec.data["events"]):
                return
            mine = (rec.data["title_slug"], rec.data["source"].get("edition_id"))
            if any((r.get("title"), r.get("edition_id")) == mine for r in eleven._load(_eleven_ledger(rec))["rows"]):
                return
        except (OSError, ValueError, KeyError, TypeError, cli.Stop):
            return   # a record or ledger make cannot read: nothing is marked, the title keeps its waits
    journal.emit(P4_AWARE_EVENT[1], {})


def _mark_p5_aware(root, journal=None, run_id=None) -> None:
    """Record, once, that this title's G5 carries the quality rubric: only on make's first run of the title (no earlier
    make run on its journal or record; `run_id` is this run's) and only while it has no film (no film artifact on its
    record). Written through the make journal, so a title `make` initialises gets it with its first record. A title an
    earlier make ran, or one with a film, is never marked: it keeps its pre-P5 G5."""
    root = Path(root)
    journal = journal or Journal(root)
    events = journal.events()
    if any((e["stage"], e["result"]) == P5_AWARE_EVENT for e in events) or any(
            e["result"] == "run_started" and e["detail"].get("run_id") != run_id for e in events):
        return
    if (root / "record.json").is_file():
        try:
            if any(a["kind"] in ("film", "scene_film") for a in Record.load(root).data["artifacts"]):
                return
        except (OSError, ValueError, KeyError, TypeError):
            return   # a record make cannot read: nothing is marked, the title keeps its waits
    journal.emit(P5_AWARE_EVENT[1], {})


def _mark_p6_aware(root, journal=None, run_id=None) -> None:
    """Record, once, that this title's spoken closing is asked for before its first quote decision: only on make's first
    run of the title (no earlier make run on its journal or record; `run_id` is this run's) and only while no quote is
    decided (no make/quote_decided event). Written through the make journal, so a title `make` initialises gets it with
    its first record. A title an earlier make ran, or one with a decided quote, is never marked: it keeps its pre-P6
    frames wait after G2."""
    journal = journal or Journal(root)
    events = journal.events()
    if any((e["stage"], e["result"]) in (P6_AWARE_EVENT, QUOTE_EVENT) for e in events) or any(
            e["result"] == "run_started" and e["detail"].get("run_id") != run_id for e in events):
        return
    journal.emit(P6_AWARE_EVENT[1], {})


def _rates_doc(path) -> dict:
    """rates.json as a dict ({} when unreadable: no `asr` rate, so the words check is NOT RUN, never a pass)."""
    try:
        doc = json.loads(Path(path).read_text(encoding="utf-8")) if path else {}
    except (OSError, ValueError):
        return {}
    return doc if isinstance(doc, dict) else {}


def _loop_action(root, rec, lang, config, rates_path=None, monthly=None):
    """(target, narrloop.Action) of the first film whose narration is not approved, else None (every film's takes
    approved by the owner). Pure: it reads the record, the takes plans, the orders, the ledger and the decided quote."""
    films = cli._plan(rec)["plan"]["films"]
    rates = _rates_doc(rates_path or (config or {}).get("rates"))
    ledger = _eleven_ledger(rec)
    for i in range(1, len(films) + 1):
        t = cli._film_target(i)
        a = narrloop.next_action(root, lang, rec=rec, target=t, ledger_path=ledger, rates=rates, monthly=monthly)
        if a is not None:
            return t, a
    return None


FRAME_KEYS = ("title", "author", "closing")   # orchestrate.json: the spoken frames make passes to split-takes


def _split_argv(argv, config) -> list:
    """make's split-takes argv with the spoken frames from orchestrate.json: --title and --author when it names them
    (else split-takes reads the source), --closing always (split-takes never defaults it)."""
    if not argv or argv[0] != "split-takes" or "--assign-voices" in argv:
        return list(argv or [])
    extra = []
    for k in FRAME_KEYS:
        if str((config or {}).get(k) or "").strip():
            extra += [f"--{k}", str(config[k])]
    return list(argv) + extra


def _frames_wait(root, a, config):
    """The operator's wait when make would split the takes but orchestrate.json names no spoken closing words."""
    if a.kind != "split" or not a.argv or "--assign-voices" in a.argv or str((config or {}).get("closing") or "").strip():
        return None
    where = (config or {}).get("_path") or Path(root) / orchestrate.CONFIG_NAME
    return (f"The operator writes the spoken closing words, exactly as the narrator says them, as \"closing\" in {where} "
            "(split-takes never invents them; \"title\" and \"author\" there too when the source does not name them), "
            f"then make splits the takes of {a.detail.get('target')}")


def _closing_wait(root, rec, ev, config):
    """P6: the operator's wait for the spoken closing words before the owner's first quote decision, on a P6-aware title
    whose narration runs through the loop and whose orchestrate.json names no "closing" (the same key the frames wait
    reads, so that wait never comes after G2 for it), else None."""
    if ev is not None or not (_p6_applies(rec) and _p4_applies(rec)) or str((config or {}).get("closing") or "").strip():
        return None
    where = (config or {}).get("_path") or Path(root) / orchestrate.CONFIG_NAME
    return (f"The operator writes the spoken closing words, exactly as the narrator says them, as \"closing\" in {where} "
            "(split-takes never invents them; \"title\" and \"author\" there too when the source does not name them), "
            "so the whole-run quote prices them before the owner decides it (G2)")


def _loop_wait(a) -> tuple:
    """(stage, status, waiting_on, gate) of a loop action: make's own steps are pending on nobody; the listen is the
    reviewer's G3 at voice_listen (an independent review, no person); the owner's accept (a score below the gate with nothing left) waits at voice_listen
    with no gate; every other wait (root's provider step, the operator's words cell, a raised quote) at narration."""
    if a.kind == "listen":
        return "voice_listen", "waiting", REVIEWER, "G3"
    if a.kind == "accept":
        return "voice_listen", "waiting", OWNER, None
    on = a.on if a.on in makestate.WAIT_ON else OWNER
    return "narration", "pending" if on == "nobody" else "waiting", on, None


def _narration_block(root, a) -> dict:
    """The informational state block of the language's narration (never read for a gate)."""
    orders = narrorder.read_all(root)
    last = orders[-1][0] if orders else None
    return {"action": a.kind if a is not None else None, "job": (a.detail.get("job") if a is not None else None),
            "score": (a.detail.get("score") if a is not None else None), "order": last["n"] if last else None,
            "round": max(t["round"] for t in last["takes"]) if last else None}


def _inputs_projection(root, rec) -> dict:
    """{slot: entry} for every proposal file on disk, its status read from the record (proposed or confirmed). The
    state file is never read."""
    out = {}
    for slot in makestate.INPUT_SLOTS:
        try:
            doc, sha = makeinputs.read_proposal(root, slot)
        except ValueError:
            continue
        if not isinstance(doc, dict) or doc.get("schema") != makestate.INPUT_SCHEMAS[slot]:
            continue
        try:
            conf = makeinputs.confirmation(rec, root, slot)
        except (OSError, ValueError, KeyError, TypeError):
            conf = None
        out[slot] = {"schema": doc["schema"], "path": f"{makeinputs.DIR}/{makeinputs.FILES[slot]}", "sha256": sha,
                     "version": str(doc.get("version") or "1"), "status": "confirmed" if conf else "proposed"}
    return out

# ------------------------------------------------------------------------------------------------ derived languages
ADOPT_DIR = "make/adopt"   # <child>/make/adopt/<scene>.json: the adopt spec make writes from the source's picks
BIBLE = "specs/world-bible.json"   # the source's world bible: the shots it names are the same in every language
PICTURE_STATES = ("stills_build", "stills_run", "stills_pick", "clips_build", "clips_run", "music_build", "music_run")


class Lane:
    """One derived language's next wait or step. `stage` None: nothing to show (held, or done). `act` is what make
    itself does for a step nobody waits on: ("argv", stage, argv), ("order", target, action), ("input", film dir, sid,
    doc), ("adopt", spec path, spec, argv), ("specs", {path: doc}) or ("orchestrate", config)."""

    def __init__(self, lang, status, child=None, stage=None, on=None, gate=None, text=None, act=None, narration=None,
                 review=None, hold=None):
        self.lang, self.status, self.child = lang, status, child
        self.stage, self.on, self.gate, self.text, self.act, self.narration = stage, on, gate, text, act, narration
        self.review, self.hold = review, hold   # the informational review block of the lane; the kind it holds for


def _lane_text(lang, text) -> str:
    return f"{lang} ({makestate.AI_LABEL}): {text}"


def _child_config(child, config) -> dict:
    """The orchestrate settings of a derived language's root: the source's, with the spoken frames (title, author,
    closing) of the child's own text (its source.json, which lang-root copied from translations[lang]) and none other:
    the title and author as split-takes reads them (the document's, else its first unit's), the closing only as given."""
    try:
        src = cli._json(Path(child) / "source.json")
    except (OSError, ValueError):
        src = {}
    units = src.get("units") or []
    first = units[0] if units and isinstance(units[0], dict) else {}
    out = {k: v for k, v in (config or {}).items() if k not in FRAME_KEYS}
    for k in FRAME_KEYS:
        v = src.get(k) or (first.get(k) if k != "closing" else None)
        if str(v or "").strip():
            out[k] = str(v)
    return out


def _frames_missing(cfg) -> list:
    """The spoken frames (FRAME_KEYS order) a derived language's config does not name."""
    return [k for k in FRAME_KEYS if not str((cfg or {}).get(k) or "").strip()]


def _frames_text(lang, missing, what) -> str:
    """A derived language's wait for spoken frames its translation does not name: the fields and their one source."""
    return (f"translations[{lang}] has no spoken {' or '.join(chr(34) + k + chr(34) for k in missing)}, so make cannot "
            f"{what}: it comes only from translations[{lang}] in a corrected export through book production and the "
            "owner's rebase-source (the source language's title and author never stand in for it); make never "
            "invents it")


def _adopted(crec, t, sid) -> list:
    return [j for j in cli._jobs(crec) if j["adopted"] and j["target"] == t and sid in cli._job_scenes(j)
            and not cli._ended(j)]


def _spec_files(child, sid) -> list:
    """The adopt specs make wrote for a scene, oldest first: <scene>.json, then <scene>-2.json, ..."""
    d = Path(child) / ADOPT_DIR
    out = [d / f"{sid}.json"] if (d / f"{sid}.json").is_file() else []
    n = 2
    while (d / f"{sid}-{n}.json").is_file():
        out.append(d / f"{sid}-{n}.json")
        n += 1
    return out


def _bound(spec) -> dict:
    """The sha256s an adopt spec (langedit.adopt_spec) binds: stills and depth by key, each Wan chain by shot."""
    return {"stills": {k: v.get("sha256") for k, v in (spec.get("stills") or {}).items()},
            "clips": {str(k): list(v.get("sha256") or []) for k, v in (spec.get("clips") or {}).items()},
            "depth": {k: v.get("sha256") for k, v in (spec.get("depth") or {}).items()}}


def _source_music(rec, t, sid):
    jobs = [j for j in cli._jobs(rec) if j["kind"] == "music" and j["target"] == t and sid in cli._job_scenes(j)
            and j["imported"] and not cli._ended(j) and not j["adopted"]]
    return jobs[-1]["job_id"] if jobs else None


def _scene_prep(root, rec, child, crec, lang, i, sid, state):
    """(Step, act) of make's own work on one derived scene before orchestrate takes it, else None. In order: an
    adoption whose source pictures changed (root's wait: never re-adopted silently); the derived planner input, written
    only where absent (a proposal; the reviewer approves it, G4); the adoption of the source's picked media, only
    after the reviewer's approval and R13; the cue and fx specs from the source's confirmed score arc."""
    t = cli._film_target(i)
    cfdir, pfdir = Path(child) / "film" / t, Path(root) / "film" / t
    adopted = _adopted(crec, t, sid)
    specs = _spec_files(child, sid)
    if adopted and specs:
        try:
            now_bound = _bound(langedit.adopt_spec(root, shotplan.require_approved(cfdir, sid),
                                                   langedit.parent_media(rec, i, sid)))
        except (ValueError, OSError, KeyError) as e:
            now_bound = {"error": _one_line(e)}
        was = _bound(json.loads(specs[-1].read_text(encoding="utf-8")))
        if now_bound != was:
            what = now_bound.get("error") or ", ".join(sorted(
                k for kind in ("stills", "clips", "depth") for k in set(was[kind]) | set(now_bound[kind])
                if was[kind].get(k) != now_bound[kind].get(k)))
            return orchestrate.Step(sid, "adopt_stale", ROOT, ((
                f"scene {sid} was adopted from source pictures that changed since ({what}): its binding "
                f"{specs[-1].relative_to(child)} is stale, so its film is not built. Root retires the scene's adopted "
                f"jobs ({', '.join(j['job_id'] for j in adopted)}: {cli.PROG} retire --root {child} --job <id> ...); "
                "make then adopts the current picks. make never re-adopts silently")), None, None), None
    if state == "paper_edit":
        try:
            pinput = json.loads(shotplan.paths(pfdir, sid)["input"].read_text(encoding="utf-8"))
            shotplan.require_approved(pfdir, sid)
            ptext = next(sc["text"] for sc in cli._plan(rec)["plan"]["films"][i - 1]["scenes"] if sc["scene_id"] == sid)
            ctext = next(sc["text"] for sc in cli._plan(crec)["plan"]["films"][i - 1]["scenes"] if sc["scene_id"] == sid)
            ptiming = cli._json(cli._timing_path(pfdir, sid))["timing"]
            ctiming = cli._json(cli._timing_path(cfdir, sid))["timing"]
            doc, why = langedit.derive_input(pinput, ptext, ptiming, ctext, ctiming, scene_id=sid)
        except (ValueError, OSError, KeyError, StopIteration, shotplan.NotApproved) as e:
            doc, why = None, [_one_line(e)]
        if doc is None:
            return orchestrate.Step(sid, "lane_held", ROOT, ((
                f"scene {sid}: the source's approved shots cannot be laid on the {lang} timing ({'; '.join(why)}); "
                "root decides (a corrected export through book production and the owner's rebase-source, or a new "
                "source shot plan); make writes no paper edit of its own")), None, None), None
        return (orchestrate.Step(sid, "derived_input", "", ((
            f"make writes the derived paper edit of scene {sid} ({shotplan.paths(cfdir, sid)['input'].relative_to(child)}: "
            "the source's shots on this language's measured timing; a proposal the reviewer approves, G4)")), None, None),
            ("input", cfdir, sid, doc, Path(root) / BIBLE))
    if state in PICTURE_STATES and not adopted:
        try:
            csp = shotplan.require_approved(cfdir, sid)
            media = langedit.parent_media(rec, i, sid)
            r13 = [m for c, m in shotplan.check(csp, shared=media) if c == "R13"]
            spec = langedit.adopt_spec(root, csp, media) if not r13 else None
        except (ValueError, OSError, KeyError) as e:
            r13, spec = [_one_line(e)], None
        if spec is None:
            return orchestrate.Step(sid, "lane_held", ROOT, ((
                f"scene {sid}: the source's picked media do not cover the {lang} timing (R13: {'; '.join(r13)}); "
                "root decides (a longer clip is made in the source language, or the source shot plan changes); make "
                "adopts nothing and builds no picture job here")), None, None), None
        music = _source_music(rec, t, sid)
        if music:
            spec["music"] = {"job": music}
            spec["sources"].setdefault(music, {"root": str(Path(root).resolve())})
        d = Path(child) / ADOPT_DIR
        path = d / f"{sid}.json" if not specs else d / f"{sid}-{len(specs) + 1}.json"
        argv = ["adopt", "--spec", str(path), "--root", str(child), "--scene", sid]
        return (orchestrate.Step(sid, "adopt", "", ((
            f"make adopts the source's picked stills, clips and music of scene {sid} by sha256 at 0 CU "
            f"({cli.PROG} {' '.join(argv)})")), None, None), ("adopt", path, spec, argv))
    if state == "cue" and not (Path(child) / "specs" / f"{sid}.cue.json").is_file():
        return _score_specs(root, rec, child, crec, lang, i, sid)
    return None


def _score_specs(root, rec, child, crec, lang, i, sid):
    """The cue spec copied from the source and the fx spec recomputed on this language's timing, when the source's
    score arc is confirmed; None otherwise (orchestrate's own operator wait names them)."""
    t = cli._film_target(i)
    cfdir = Path(child) / "film" / t
    arc = cli._arc_if_confirmed(rec, root)
    pcue = Path(root) / "specs" / f"{sid}.cue.json"
    if arc is None or not pcue.is_file():
        return None
    if episodes.plan_path(Path(root) / "film" / t).is_file() and not episodes.plan_path(cfdir).is_file():
        return orchestrate.Step(sid, "score_specs", "", (   # idle: the film's episodes plan comes first (_episodes_wait)
            f"scene {sid} waits for the film's episodes plan: its fx spec places the edge cues on it"), None, None), None
    try:
        cue_doc = cli._json(pcue)
        edges, start_of = cli._arc_edges(cli._plan(crec)["plan"]["films"][i - 1]["scenes"], cfdir, arc)
    except (OSError, ValueError, KeyError) as e:
        return orchestrate.Step(sid, "lane_held", ROOT, ((
            f"scene {sid}: the source's cue spec or the episode edges cannot be read ({_one_line(e)}); root looks at "
            "it")), None, None), None
    mine = [e for e in edges if e["scene"] == sid]
    music = [j for j in _adopted(crec, t, sid) if j["kind"] == "music"]
    files, cue_doc = {}, {k: v for k, v in cue_doc.items() if k != "fx"}
    if mine and music:
        jid = music[-1]["job_id"]
        files[f"{sid}.fx.json"] = {"foley": [
            {"path": f"../music/{jid}/{compose.edge_key(sid, e['kind'])}.wav", "at": float(f"{e['at_s'] - start_of[sid]:.6f}"),
             "gain_db": cli.EDGE_FX_DB, "fin": 0.0, "fout": 0.0} for e in mine]}
        cue_doc["fx"] = f"specs/{sid}.fx.json"
    files[f"{sid}.cue.json"] = cue_doc
    return (orchestrate.Step(sid, "score_specs", "", ((
        f"make writes scene {sid}'s cue spec (copied from the source's confirmed score arc) and its fx spec (the edge "
        "cues recomputed on this language's timing), each only where absent")), None, None),
        ("specs", {Path(child) / "specs" / n: d for n, d in files.items()}))


def _episodes_wait(root, child, crec, lang, i):
    """The operator's wait for the derived film's episodes plan, once every scene's shot plan is approved, when the
    source film has one and the derived film has none."""
    t = cli._film_target(i)
    if not episodes.plan_path(Path(root) / "film" / t).is_file() or episodes.plan_path(Path(child) / "film" / t).is_file():
        return None
    for sc in cli._plan(crec)["plan"]["films"][i - 1]["scenes"]:
        try:
            shotplan.require_approved(Path(child) / "film" / t, sc["scene_id"])
        except shotplan.NotApproved:
            return None
    return orchestrate.Step(None, "episodes_plan", OPERATOR, ((
        f"the operator plans the {lang} film's episodes on its own timing ({cli.PROG} episodes --root {child} --film {i} "
        f"--plan) and root names each episode in {lang} ({child}/film/{t}/episode-names.json), as for the source film")),
        None, None)


def _step_film(step) -> str:
    """The film target an orchestrate step's text starts with (`film-01: ...`)."""
    m = re.match(r"(film-\d+):", step.text or "")
    return m.group(1) if m else cli._film_target(1)


def _rubric_view(lane_root, lrec, lang, t, root) -> dict:
    """The quality rubric of film `t` as it stands now, computed and never read back: pure (nothing is written here),
    so a hand-written report or a hand-edited make/state.json moves nothing. `open` is the blocking items the owner
    has not waived for exactly this report (its sha256, which names the rubric and the film)."""
    report = rubric.evaluate(lane_root, t, lang=lang, rec=lrec)
    sha = hashlib.sha256(rubric.dump(report).encode("utf-8")).hexdigest()
    path = rubric.report_path(lane_root, t)
    open_ = makereview.unwaived_fails(lrec, report, sha)
    return {"report": report, "path": path, "sha256": sha, "open": open_, "lane_root": Path(lane_root), "target": t,
            "waived": sorted(set(report["blocking_fails"]) - set(open_)),
            "block": {"rubric": {"path": path.relative_to(root).as_posix(), "sha256": sha,
                                 "verdict": "blocked" if open_ else "ready_for_owner"}}}


def _rubric_hold(view) -> tuple:
    """(who waits, the one sentence) of a G5 the rubric holds: the report and every blocking item's fix, first failing
    item's fixer first. The owner's waiver is named, never made."""
    rep, t = view["report"], view["target"]
    rows = [i for i in rep["items"] if i["id"] in view["open"]]
    who = rows[0]["fix"]["who"]
    who = who if who in makestate.WAIT_ON and who != "nobody" else ROOT
    fixes = " ".join(f"[{i['id']}] {i['measured']}; fix ({i['fix']['who']}): {i['fix']['text']}." for i in rows)
    return who, (f"The quality rubric holds {t} before its review: {len(rows)} blocking item(s) are not met "
                 f"(report {view['path']}, sha256 {view['sha256']}; a proposal, never an approval, and it never passes G5). "
                 f"{fixes} The owner may waive a waivable item on this exact report: {cli.PROG} make-review "
                 f"--root {view['lane_root']} --slot rubric --target {t}")


def _rubric_attach(view) -> str:
    waived = f"; waived by the owner for this report: {', '.join(view['waived'])}" if view["waived"] else ""
    return (f"The rubric report {view['path']} (sha {view['sha256']}) is attached: a proposal, not an approval"
            f"{waived}.")


def _promo_targets(rec) -> list:
    """The films a title's promo drafts are cut from: every film of its plan, one draft set per film, named by film
    index, all in one draft (one manifest) per language; a title of one film keeps its one set at the draft's top."""
    return promo.targets(rec)


def _promo_view(lane_root, lrec, lang, root, cmd):
    """The promo drafts of `lang` in `lane_root` once that root's G5 is passed, read and never written (pure): None when
    the owner reviewed the current drafts (that root's G6 rows follow, unchanged), else {on, text, block}. No current,
    non-stale manifest: make cuts the drafts next (nobody). A blocked one: root fixes what it names. A draft: the owner
    reviews it with make-review, which make never runs; the review binds that manifest's sha256 in that root only, and
    so every film's draft set in it (one review per language, whatever the number of films)."""
    films = _promo_targets(lrec)
    t = promo.names(films)
    base = promo.lang_dir(lane_root, lang)
    why = []
    try:
        got = promo.current(lane_root, lang)
    except ValueError as e:
        got, why = None, [_one_line(e)]
    if got is not None:
        doc, sha = got
        why = promo.stale(lane_root, lang, lrec)
        have = promo.targets_of(doc)
        if have != films:
            why.append(f"film: the drafts are of {promo.names(map(str, have))}, not {t}")
        if not why and doc.get("status") == "blocked":
            had = [x for x in doc.get("problems") or [] if not promo.cut_problem(x)]
            if promo.recheck(lrec, lane_root, films, lang) != had:
                why.append("sources: the licence re-check now reads otherwise than the blocked draft's")
    if got is None or why:
        reason = f" (the newest drafts are stale: {'; '.join(why)})" if why else ""
        return {"on": "nobody", "block": None, "target": t, "text": (
            f"Run {cmd}: it cuts the {lang} promo drafts of {t} (a trailer, a reel with soft captions and a thumbnail) "
            f"from the approved film, in-process into a new {base}/draft-NNN with its manifest{reason}; local "
            "files only: nothing is generated, uploaded, staged or published")}
    doc, sha = got
    d = base / f"draft-{doc['n']:03d}"
    rel = (d / promo.MANIFEST).relative_to(root).as_posix()
    block = {"promo": {"path": rel, "sha256": sha, "status": doc["status"]}}
    if doc["status"] == "blocked":
        return {"on": ROOT, "block": block, "target": t, "text": (
            f"The {lang} promo drafts of {t} are blocked ({d / promo.MANIFEST}, sha256 {sha}): "
            f"{'; '.join(map(str, doc.get('problems') or []))}. Root fixes each (every stem's and still's licence record "
            "is re-verified, never assumed); make cuts the drafts again once it reads otherwise. Nothing is uploaded, "
            "staged or published")}
    if makereview.promo_reviewed(lrec, lang, sha):
        return None
    return {"on": REVIEWER, "block": block, "target": t, "text": (
        f"An independent reviewer checks the drafts in {d} (nothing is uploaded, staged or published): "
        f"`{makereview.owner_command(lane_root, 'promo', lang=lang, sha=sha)}`")}


def _lane(root, rec, lang, config, now, rates_path, monthly, cmd) -> Lane:
    """The derived language `lang`'s next wait or step, read from the source root and its child root (pure). The text
    comes from source.json translations[lang] only: none is held (held_no_text, no wait), one that does not fit the
    source plan is unaligned (root's wait). Then lang-root, the child's own narration loop (its G3), its derived shot
    plans (the reviewer's G4), the adoption of the source's picks after R13, and the child film through orchestrate
    (its G5, then G6)."""
    root = Path(root)
    tr = langtext.translation(cli._json(root / "source.json"), lang)
    if tr is None:
        return Lane(lang, "held_no_text")
    child = langtext.child_root(root, lang)
    if not (child / "record.json").is_file():
        try:
            langtext.derived_plan(cli._plan(rec), tr, lang)
            langtext.derived_src(root, lang)
        except langtext.Unaligned as e:
            return Lane(lang, "unaligned", None, "narration", ROOT, None, _lane_text(lang, (
                f"the text of translations[{lang}] cannot be laid onto the source plan "
                f"({'anchor ' + str(e.anchor) + ': ' if e.anchor else ''}{e.why}). The fix is a corrected export through "
                f"book production (earnalism-book-production), then the owner's {_rebase_cmd(root)}; make never "
                "guesses, edits or translates the text")))
        argv = ["lang-root", "--root", str(root), "--lang", lang]
        return Lane(lang, "active", None, "narration", "nobody", None, _lane_text(lang, (
            f"Run {cmd}: it runs {cli.PROG} {' '.join(argv)} (the {makestate.AI_LABEL} child root from translations[{lang}] "
            "only)")), ("argv", "narration", argv))
    crec = Record.load(child)
    derived = [e["detail"] for e in crec.data["events"] if (e["stage"], e["result"]) == ("lang", "derived")]
    src_sha = sha256_file(root / "source.json")
    if not derived or derived[-1].get("source_sha256") != src_sha:
        return Lane(lang, "active", child, "narration", ROOT, None, _lane_text(lang, (
            f"the child root {child} was derived from another source.json than the source root's now ({src_sha[:12]}); "
            "root decides how the changed source reaches this language; make never rebuilds or overwrites a child")))
    cfg = _child_config(child, config)
    rates = _rates_doc(rates_path or (config or {}).get("rates"))
    ledger = _eleven_ledger(crec)
    for i in range(1, len(cli._plan(crec)["plan"]["films"]) + 1):
        t = cli._film_target(i)
        a = narrloop.next_action(child, lang, rec=crec, target=t, ledger_path=ledger, rates=rates, monthly=monthly,
                                 budget_rec=rec)
        if a is None:
            continue
        nar = _narration_block(child, a)
        if a.kind == "split" and a.argv and "--assign-voices" not in a.argv and _frames_missing(cfg):
            return Lane(lang, "active", child, "narration", ROOT, None, _lane_text(lang, _frames_text(
                lang, _frames_missing(cfg), f"split the takes of {t}")), None, nar)
        stage, _, on, gate = _loop_wait(a)
        text = a.text.replace(f"make-quote --root {child}", f"make-quote --root {root}")   # the decision is the source's
        act = None
        if on == "nobody":
            act = ("order", t, a) if a.order is not None else ("argv", "narration", _split_argv(a.argv, cfg))
            text = f"Run {cmd}: {text}"
        return Lane(lang, "active", child, stage, on, gate, _lane_text(lang, text), act, nar)
    steps = orchestrate.scan(child, cfg, now if isinstance(now, datetime) else None)
    acts, out = {}, []
    films = cli._plan(crec)["plan"]["films"]
    preps = {}
    for i, f in enumerate(films, 1):
        for sc in f["scenes"]:
            sid = sc["scene_id"]
            try:
                state = cli.scene_state(crec, child, i, sid)[0]
            except (cli.Stop, ValueError, OSError):
                continue
            got = _scene_prep(root, rec, child, crec, lang, i, sid, state)
            if got is not None:
                preps[sid] = got
        ew = _episodes_wait(root, child, crec, lang, i)
        if ew is not None:
            out.append(ew)
    end_card = [k for k in _frames_missing(cfg) if k != "closing"]
    for s in steps:
        if s.scene in preps or (s.scene is None and s.state in orchestrate.BUILD and not s.argv):
            continue   # make's own step stands for the scene; a film-wide spec wait builds nothing in a derived root
        if end_card and s.waiting_on == OPERATOR and s.text.startswith("orchestrate.json needs"):
            s = orchestrate.Step(s.scene, "lane_held", ROOT, _frames_text(lang, end_card, f"cut the {lang} film's end "
                                                                          "card"), None, None)
        if s.state in orchestrate.BUILD and s.argv:   # a derived language builds no picture or music job of its own
            s = orchestrate.Step(s.scene, "lane_held", ROOT, _lane_text(lang, (
                f"the {lang} root would build {' '.join(s.argv[:2])}; a derived language only adopts the source's "
                "media, so root looks at why (nothing is built)")), None, None)
        out.append(s)
    for step, act in preps.values():
        if act is not None:   # make's own step: never idle, never handed to orchestrate (its argv is only a marker)
            step = orchestrate.Step(step.scene, step.state, step.waiting_on, step.text, ["make", step.state], None)
            acts[id(step)] = act
        out.append(step)
    step = pick_next(out)
    if step is None:
        return Lane(lang, "done", child)
    stage, gate = STEP_STAGE.get(step.state, ("film", None))
    on = step.waiting_on if step.waiting_on in makestate.WAIT_ON else (OWNER if step.state in ("error", "cap")
                                                                      else "nobody")
    status = "done" if stage == "publish" else "active"
    if id(step) in acts:
        return Lane(lang, status, child, stage, "nobody", gate, _lane_text(lang, f"Run {cmd}: {step.text}"),
                    acts[id(step)])
    if on == "nobody":
        what = f"it runs {cli.PROG} {' '.join(step.argv)} through orchestrate" if step.argv else step.text
        return Lane(lang, status, child, stage, on, gate, _lane_text(lang, f"Run {cmd}: {what} (in {child})"),
                    ("orchestrate", cfg))
    text = step.text
    if step.state == "episodes_approve" and _p5_applies(rec):   # the derived film's own rubric, before its own G5
        view = _rubric_view(child, crec, lang, _step_film(step), root)
        if view["open"]:
            who, held = _rubric_hold(view)
            return Lane(lang, status, child, "watch", who, None, _lane_text(lang, held), None, None, view["block"], "rubric")
        return Lane(lang, status, child, stage, on, gate, _lane_text(lang, f"{text} {_rubric_attach(view)}"), None, None,
                    view["block"])
    if gate == "G6":
        text = f"{text}; nothing is staged or published by make"
    return Lane(lang, status, child, stage, on, gate, _lane_text(lang, text))


# ------------------------------------------------------------------------------------------------ derive
def _takes_named(rec, job) -> str:
    """The digest a narration review names, or words for it when the takes cannot be read."""
    try:
        return cli._takes_now(rec, job)
    except (OSError, KeyError, ValueError, cli.Stop):
        return "of exactly these takes"


def derive(root, source, langs, config, now=None, *, rates_path=None, monthly_credits=None) -> dict:
    """A makestate document for this title, every stage and gate read from the record. Pure: it writes nothing and
    runs nothing. `waiting` says who acts next and `waiting["next"]` is the one sentence for them. `source` is a
    SourceSpec (see source_spec) or, as in P1, the path of a Maison export. `rates_path` (else the config's rates) and
    `monthly_credits` are read only by the narration loop of a P4-aware title (_p4_applies)."""
    root, spec = Path(root), _as_spec(source)
    source_path = Path(spec["path"])
    cmd = f"{cli.PROG} make {source_path} --root {root} --langs {','.join(langs)}"
    exp, stop, rec, load_err, res, aerr = None, None, None, None, None, None
    if (root / "record.json").is_file():
        try:
            rec = Record.load(root)
        except (OSError, ValueError) as e:
            load_err = str(e)
    rsrc = rec.data.get("source", {}) if rec else {}
    rad = rsrc.get("adapter") if isinstance(rsrc.get("adapter"), dict) else None
    pre = rec is None and load_err is None and spec["kind"] != "maison_export"   # an adapter source before init
    if pre:
        try:
            res = _adapt(spec)
        except (ValueError, OSError) as e:
            aerr = _one_line(e)
    else:
        try:
            exp = cli._json(source_path)
        except (OSError, ValueError):
            exp = None
        if rec is None and load_err is None:
            try:
                cli._validate_export(source_path)
            except cli.Stop as e:
                stop = e
    exp = exp if isinstance(exp, dict) else {}
    lang = rsrc.get("language") or exp.get("language") or (spec["language"] if pre else "") or ""
    slug = (rec.data.get("title_slug") if rec else None) or (spec["slug"] if pre and spec["slug"] else None) \
        or source_path.stem
    edition = rsrc.get("edition_id") or (exp.get("edition_id") if isinstance(exp.get("edition_id"), str) else "") \
        or (res["doc"]["edition_id"] if res else "") or "unknown"
    pd = (rsrc.get("public_domain_evidence") is True) if rec else (
        (res["doc"].get("public_domain_evidence") is True) if res else exp.get("public_domain_evidence") is True)
    sha = rsrc.get("export_sha256")
    if sha is None and pre and res:
        sha = res["input_sha256"]
    elif sha is None and not pre and source_path.is_file():
        sha = sha256_file(source_path)
    src = {"kind": "maison_export", "path": "source.json" if rec else str(source_path), "sha256": sha,
           "language": lang, "adapter": None, "rights": {"public_domain_evidence": pd}}
    adapter = rad if rec else (res["adapter"] if res else None)
    if adapter is not None:
        clr = (rsrc.get("clearance") if rec else (res["doc"].get("clearance") if res else None)) or {}
        src.update(kind=adapter["id"], adapter=dict(adapter),
                   rights={"basis": clr.get("basis"), "public_domain_evidence": pd})
    doc = makestate.new(slug, edition, "real", src, _langs(langs, lang))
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

    def finish_lane(lw, status=None):
        """A derived language's wait: the stage and who acts, `waiting.lang` naming the language. The gates block
        stays the source's own evidence (a derived language never inherits nor changes it)."""
        doc["stage"] = lw.stage
        i = makestate.STAGES.index(lw.stage)
        st = status or ("pending" if lw.on == "nobody" else "waiting")
        for k, s_ in enumerate(makestate.STAGES):
            doc["stages"][s_]["status"] = "done" if k < i else (st if k == i else "pending")
        doc["waiting"] = {"on": lw.on, "gate": lw.gate, "stage": lw.stage, "next": _one_line(lw.text), "lang": lw.lang}
        if lw.hold:
            doc["waiting"]["review"] = lw.hold
        return doc

    # --- source / init / plan
    if pre:
        if aerr is not None or res["gate"]["status"] != "passed":
            on, text = _g1_text(spec, root, langs, res, aerr)
            return finish("source", "waiting", on, "G1", text)
        return finish("init", "pending", "nobody", None,
                      f"Run {_adapter_cmd(spec, root, langs, True)}{' --rights ' + spec['rights'] if spec['rights'] else ''}: "
                      f"it writes {root}/make/{SRC_FILE} from the cleared source, initialises the title root and plans it")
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
    g1_event = inits[-1]
    if rad is not None:   # an adapter source: G1 holds only while the owner's evidence and the exact text still hold
        text_now = _text_now(spec, rad, root)
        if text_now != rad.get("input_sha256"):
            return finish("source", "waiting", OWNER, "G1", _changed_text(spec, root, langs, rec, rad, text_now))
        reasons = cli._clearance_problems(rsrc, root) if isinstance(rsrc.get("clearance"), dict) \
            else ["the record holds no verified clearance"]
        if reasons:
            return finish("source", "waiting", OWNER, "G1",
                          f"The owner re-clears the source ({'; '.join(reasons)}): the owner corrects the rights evidence "
                          f"{rad.get('evidence_path')} (references/sources.md), then re-run {cmd}")
        adapted = [e for e in Journal(root).events() if (e["stage"], e["result"]) == ADAPTED_EVENT]
        g1_event = adapted[-1] if adapted else g1_event
    gates["G1"].update(status="passed", evidence=_event_evidence(g1_event))
    if not (root / "plan.json").is_file():
        return finish("plan", "pending", "nobody", None, f"Run {cmd}: it plans the title ({cli.PROG} plan --root {root})")

    # --- the owner's inputs: treatment + style pack, cast, score arc, in that order, before the quote
    q = _read_quote(root)
    doc["quote"] = _quote_block(q)
    ev = _quote_decided(rec)
    doc["inputs"] = {k: None for k in makestate.INPUT_SLOTS} | _inputs_projection(root, rec)
    if _p3_applies(root, rec, ev):
        pending = _input_wait(root, rec, langs)
        if pending is not None:
            step, kind, text = pending
            finish("quote", "pending" if kind == "propose" else "waiting", "nobody" if kind == "propose" else REVIEWER,
                   None, text)
            doc["waiting"]["input"] = step
            return doc

    # --- P6: the spoken closing before the first G2, so the quote the owner decides already prices it
    closing = _closing_wait(root, rec, ev, config)
    if closing:
        return finish("quote", "waiting", OPERATOR, None, closing)

    # --- G2: the owner's decision on the whole-run quote, bound by sha
    decided = ev["detail"].get("sha256") if ev else None
    if doc["quote"]:
        doc["quote"]["decided_sha256"] = decided
    # The decision stands while the quote is the one decided, or a newer one is within it (a cheaper measured figure);
    # a higher credit total or film figure, another source or other priced languages reopen it. The film-estimate hold
    # reopens by itself (its decision binds the estimate sha256).
    reasons = [] if (ev and q and decided == q["sha256"]) else (
        makequote.drift(ev["detail"], q) if ev and q else [])
    stale = _quote_error(root) if ev and q else None   # the quote on disk is not current: it cannot be rebuilt
    if stale:
        reasons = [f"the whole-run quote cannot be rebuilt ({stale}), so the decided quote on disk may be out of date"] + reasons
    if not (ev and q and not reasons):
        sha_arg = q["sha256"] if q else "<sha of the printed quote>"
        if ev and q:
            lead = "The quote changed since the owner decided it (" + "; ".join(reasons) + "); "
        elif q is None:
            lead = f"The whole-run quote is not written yet (run {cmd} to price it); "
        else:
            lead = ""
        return finish("quote", "waiting", OWNER, "G2",
                      f"{lead}The owner reads the whole-run quote ({cli.PROG} make-quote --root {root}) and decides; owner "
                      f"runs: {cli.PROG} make-quote --root {root} --record --sha {sha_arg} --by <owner> "
                      "--quote \"<the owner's words>\"")
    gates["G2"].update(status="passed", evidence=_event_evidence(ev))

    # --- narration (root) and G3 (an independent review of the takes)
    films = cli._plan(rec)["plan"]["films"]
    targets = [cli._film_target(i) for i in range(1, len(films) + 1)]
    if _p4_applies(rec):   # the loop: split, order, root's provider step, score, redo within the room, the owner
        try:
            got = _loop_action(root, rec, lang, config, rates_path, monthly_credits)
        except (ValueError, OSError, KeyError, TypeError, cli.Stop) as e:
            return finish("narration", "error", OWNER, None,
                          f"The owner looks at why the narration loop cannot decide ({type(e).__name__}: "
                          f"{_one_line(e)}): {cli.PROG} status --root {root}")
        a = got[1] if got else None
        doc["narration"] = makestate.set_narration(doc, lang, **_narration_block(root, a))["narration"]
        frames = _frames_wait(root, a, config) if a is not None else None
        if frames:
            return finish("narration", "waiting", OPERATOR, None, frames)
        if a is not None:
            stage, status, on, gate = _loop_wait(a)
            return finish(stage, status, on, gate, f"Run {cmd}: {a.text}" if on == "nobody" else a.text)
    missing = [t for t in targets if cli._latest_job(rec, "narration", t) is None]
    if missing:
        return finish("narration", "waiting", ROOT, None,
                      f"Root (the integration line) generates and imports the narration of {', '.join(missing)} against "
                      f"the ElevenLabs ledger {ELEVEN_LEDGER}; make never reserves, issues or settles ElevenLabs credits")
    pvs = {t: cli._approved_voice(rec, root, t) for t in targets}
    unapproved = [t for t, pv in pvs.items() if not (pv and pv.get("ok"))]
    if unapproved:
        waiting = [cli._latest_job(rec, "narration", t) for t in unapproved]
        jobs = ", ".join(str(j["job_id"]) for j in waiting)
        digests = ", ".join(f"{j['job_id']}: narration_takes {_takes_named(rec, j)}" for j in waiting)
        return finish("voice_listen", "waiting", REVIEWER, "G3",
                      f"An independent reviewer that did not make the narration takes of {jobs} checks them and records "
                      f"it ({indreview.DIR}/*.json, {indreview.SCHEMA}, subject narration_takes; {digests}); no person is "
                      "asked to listen")
    first = pvs[targets[0]]
    review = cli._owner_approval(root, first["job_id"], first["current"])["review"] if first.get("current") else None
    gates["G3"].update(status="passed", evidence=(
        {"stage": "voice_listen", "result": "independent_review", "at": review["at"], "reviewer": review["reviewer"],
         "listening": review["listening"], "record": review["record"], "record_sha256": review["record_sha256"]}
        if review else
        {"stage": "voice_listen", "result": "owner_approved", "at": _owner_file_at(root, first["job_id"])}))

    # --- P6 (root ruling F6): the re-price at the shot-plan approval point; approved plans over the caps build nothing
    refused = makequote.refusal(q) if _p6_applies(rec) and q else None
    if refused:
        return finish("film", "waiting", OWNER, None, f"{refused}, then run {cmd}")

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

    def finish_promo(v):
        """The source's promo drafts wait (P5): between its G5 (passed) and its G6, which stays the owner's."""
        finish("publish", "pending" if v["on"] == "nobody" else "waiting", v["on"], None, v["text"])
        doc["waiting"]["review"] = "promo"
        return doc

    # --- P5: the source's promo drafts, once its G5 is passed and before its G6 rows. A draft make cuts comes first
    # (in-process, next run); the owner's review and root's fixes take their place among the G6 rows below
    src_promo, p5 = None, _p5_applies(rec)
    if p5 and all(approvals) and step is not None and STEP_STAGE.get(step.state, ("film",))[0] == "publish":
        try:
            src_promo = _promo_view(root, rec, lang, root, cmd)
        except Exception as e:   # the drafts could not be read: an owner-visible error, never a skipped wait
            return finish("publish", "error", OWNER, None,
                          f"The owner looks at why the promo drafts of {root} cannot be read ({type(e).__name__}: "
                          f"{_one_line(e)}): {cli.PROG} make-review --root {root} --slot promo --lang {lang}")
        if src_promo is not None and src_promo["block"]:
            doc.setdefault("review", {}).setdefault(lang, {}).update(src_promo["block"])
        if src_promo is not None and src_promo["on"] == "nobody":
            return finish_promo(src_promo)
    # --- the derived languages (P4): only once the owner's G5 of the source froze its pictures, in --langs order; the
    # source's own steps up to its G5 come first, and the G6 of each root comes after every language's G5
    lanes = [x for x in doc["langs"] if x.get("role") == "translation"]
    if lanes and all(approvals) and (step is None or STEP_STAGE.get(step.state, ("film",))[0] == "publish"):
        g6 = []
        for lg in lanes:
            try:
                lw = _lane(root, rec, lg["lang"], config, now, rates_path, monthly_credits, cmd)
            except Exception as e:   # the lane could not be read: an owner-visible error, never a skipped wait
                lg["status"] = "active"
                return finish_lane(Lane(lg["lang"], "active", None, "film", OWNER, None, _lane_text(lg["lang"], (
                    f"the owner looks at why the {lg['lang']} lane cannot be read ({type(e).__name__}: {_one_line(e)}): "
                    f"{cli.PROG} status --root {langtext.child_root(root, lg['lang'])}")), "error"))
            lg["status"] = lw.status
            if lw.review:
                doc.setdefault("review", {})[lg["lang"]] = lw.review
            if lw.child is not None:
                lg["root"] = f"{langtext.CHILD_DIR}/{lg['lang']}"
            if lw.narration is not None:
                doc["narration"] = makestate.set_narration(doc, lg["lang"], **lw.narration)["narration"]
            if lw.stage is None:
                continue
            if lw.stage == "publish" and p5:   # P5: this language's own promo drafts, after its own G5, before its G6
                try:
                    pv = _promo_view(lw.child, Record.load(lw.child), lg["lang"], root, cmd)
                except Exception as e:   # the drafts could not be read: an owner-visible error, never a skipped wait
                    lg["status"] = "active"
                    return finish_lane(Lane(lg["lang"], "active", lw.child, "publish", OWNER, None, _lane_text(
                        lg["lang"], f"the owner looks at why the {lg['lang']} promo drafts cannot be read "
                                    f"({type(e).__name__}: {_one_line(e)}): {cli.PROG} make-review --root {lw.child} "
                                    f"--slot promo --lang {lg['lang']}")), "error")
                if pv is not None:
                    lg["status"] = "active"
                    if pv["block"]:
                        doc.setdefault("review", {}).setdefault(lg["lang"], {}).update(pv["block"])
                    lw = Lane(lg["lang"], "active", lw.child, "publish", pv["on"], None, _lane_text(lg["lang"], pv["text"]),
                              None, None, None, "promo")
                    if pv["on"] == "nobody":   # make cuts this language's drafts next, in --langs order
                        return finish_lane(lw)
            if lw.stage == "publish":
                g6.append(lw)
                continue
            return finish_lane(lw)
        # P5: a promo wait stands in for its root's G6 rows. The first that is not the owner's comes first (root's fix of
        # a blocked draft, an operator's bundle), the source's before the languages'; then the owner's review of each
        # language's drafts, in that order, before any owner's G6 row
        if p5 and (src_promo is not None or any(lw.hold == "promo" for lw in g6)):
            rows = ([("source", src_promo["on"] if src_promo else step.waiting_on, src_promo is not None)]
                    if step is not None else []) + [(lw, lw.on, lw.hold == "promo") for lw in g6]
            pick = next((r for r, on, _ in rows if on != OWNER), None) or next(r for r, _, held in rows if held)
            if pick != "source":
                return finish_lane(pick)
            if src_promo is not None:
                return finish_promo(src_promo)
        # G6 of each root, the source's first: a root whose G6 waits on the owner does not hold another root's own
        # G6 step (its bundle); with every G6 the owner's, the source's is named first
        elif g6 and (step is None or step.waiting_on == OWNER):
            free = [lw for lw in g6 if lw.on != OWNER]
            if step is None or free:
                return finish_lane(free[0] if free else g6[0])
    if src_promo is not None:   # P5: the source's promo drafts wait before its G6 rows
        return finish_promo(src_promo)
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
    if step.state == "episodes_approve" and _p5_applies(rec):   # P5: the rubric is attached to G5 and may hold it
        t = _step_film(step)
        try:
            view = _rubric_view(root, rec, lang, t, root)
        except Exception as e:   # the rubric could not be read: an owner-visible error, never a skipped wait
            return finish("watch", "error", OWNER, None,
                          f"The owner looks at why the quality rubric of {t} cannot be read ({type(e).__name__}: "
                          f"{_one_line(e)}): {cli.PROG} status --root {root}")
        doc["review"] = {lang: view["block"]}
        if view["open"]:
            who, held = _rubric_hold(view)
            finish("watch", "waiting", who, None, held)
            gates["G5"].update(status="waiting", evidence=None)   # the hold is not a pass: G5 still waits
            doc["waiting"]["review"] = "rubric"
            return doc
        text = f"{text} {_rubric_attach(view)}"
    return finish(stage, "waiting" if on != "nobody" else "pending", on, gate, text)


def next_text(state) -> str:
    """The single `Next:` sentence of a derived state: no newline, no `Next:` prefix."""
    w = (state or {}).get("waiting") or {}
    text = _one_line(w.get("next") or "")
    if text:
        return text
    return f"Run {cli.PROG} make <source> --root <root> --langs <langs> to continue"


# ------------------------------------------------------------------------------------------------ run
class Busy(Exception):
    """Another make holds this title root."""


class Journal:
    """The make journal: record events (stage "make"). Before record.json exists they go to <root>/make/journal.jsonl
    and are replayed into the record as soon as it loads; every entry carries a `jid`, so a replay cut short by a crash
    is finished, never doubled."""

    def __init__(self, root):
        self.root = Path(root)
        self.file = self.root / "make" / JOURNAL_FILE

    def _record(self):
        try:
            return Record.load(self.root)
        except (OSError, ValueError):
            return None

    def _pending(self, rec) -> list:
        try:
            lines = self.file.read_text(encoding="utf-8").splitlines()
        except OSError:
            return []
        have = {e["detail"].get("jid") for e in (rec.data["events"] if rec else []) if e["stage"] == JOURNAL_STAGE}
        out = []
        for ln in lines:
            try:
                e = json.loads(ln)
            except ValueError:
                continue   # a torn last line from a crash: the event never happened
            if isinstance(e, dict) and e.get("detail", {}).get("jid") not in have:
                out.append(e)
        return out

    def flush(self):
        rec = self._record()
        if rec is not None:
            for e in self._pending(rec):
                rec.event(JOURNAL_STAGE, e["result"], {**e["detail"], "replayed": True})

    def emit(self, result, detail):
        detail = {**detail, "jid": uuid.uuid4().hex}
        rec = self._record()
        if rec is not None:
            self.flush()
            rec.event(JOURNAL_STAGE, result, detail)
            return
        self.file.parent.mkdir(parents=True, exist_ok=True)
        with open(self.file, "a", encoding="utf-8") as f:
            f.write(json.dumps({"at": datetime.now(timezone.utc).isoformat(), "stage": JOURNAL_STAGE,
                                "result": result, "detail": detail}, sort_keys=True) + "\n")
            f.flush()
            os.fsync(f.fileno())

    def events(self) -> list:
        """Every make event in order: not-yet-replayed file entries, then the record's."""
        rec = self._record()
        return self._pending(rec) + [e for e in (rec.data["events"] if rec else []) if e["stage"] == JOURNAL_STAGE]


def _key(stage, argv) -> str:
    return json.dumps([stage, [str(a) for a in argv]])


def open_starts(events) -> dict:
    """{key: [stage_started events]} for starts with no finish after them. A finished run of the same stage and argv
    closes every earlier open start of it (it was rerun and completed)."""
    opened = {}
    for e in events:
        d = e["detail"]
        if e["result"] == "stage_started":
            opened.setdefault(_key(d.get("stage"), d.get("argv", [])), []).append(e)
        elif e["result"] == "stage_finished":
            for k, starts in list(opened.items()):
                if json.loads(k)[0] == d.get("stage") and any(s["detail"].get("run_id") == d.get("run_id")
                                                              for s in starts):
                    opened[k] = []
    return {k: v for k, v in opened.items() if v}


def _call(argv, runner, confirmed_cast=False) -> tuple:
    """The only way make runs a command: checked against MAKE_ALLOWED / MAKE_REFUSED before any process starts."""
    check_argv(argv, confirmed_cast=confirmed_cast)
    out = runner([str(a) for a in argv])
    return (out, "") if isinstance(out, int) else (int(out[0]), str(out[1] or ""))


def _lock(root):
    f = open(Path(root) / LOCK_NAME, "a")
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        f.close()
        raise Busy(f"another make holds {Path(root) / LOCK_NAME}") from None
    return f


def _orchestrate_running(root) -> bool:
    p = Path(root) / orchestrate.LOCK_NAME
    if not p.exists():
        return False
    with open(p, "a") as f:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            return True
        fcntl.flock(f, fcntl.LOCK_UN)
    return False


def _hold(doc, stage, status, on, text, gate=None) -> dict:
    """Put the state at `stage` with that status and one waiting sentence (the stages before it done)."""
    doc["stage"] = stage
    i = makestate.STAGES.index(stage)
    for k, s in enumerate(makestate.STAGES):
        doc["stages"][s]["status"] = "done" if k < i else (status if k == i else "pending")
    doc["waiting"] = {"on": on, "gate": gate, "stage": stage, "next": _one_line(text)}
    return doc


def _argv_for(doc, source, root):
    """The command make itself runs for a derived state, or None (film and later stages go to orchestrate). For an
    adapter source `init` reads <root>/make/src.json (written by _stage_adapted) and takes the slug the owner gave."""
    spec = _as_spec(source)
    if doc["stage"] == "init":
        if spec["kind"] == "maison_export":
            return "init", ["init", spec["path"], "--root", str(root)]
        return "init", ["init", str(Path(root) / "make" / SRC_FILE), "--root", str(root), "--slug", spec["slug"]]
    if doc["stage"] == "plan":
        return "plan", ["plan", "--root", str(root)]
    return None


def _stage_adapted(root, spec, journal) -> None:
    """Write <root>/make/src.json (only through sources.write_src, which refuses a document with no clearance) and
    journal make/source_adapted. ValueError when the adapter no longer clears the source."""
    from . import sources
    res = _adapt(spec)
    if res["gate"]["status"] != "passed":
        raise ValueError("; ".join(res["gate"]["reasons"]) or "the source is not cleared")
    p = sources.write_src(root, res["doc"])
    detail = {"adapter": res["adapter"]["id"], "input_sha256": res["adapter"]["input_sha256"],
              "src_sha256": sha256_file(p), "evidence_sha256": res["doc"]["clearance"]["evidence_sha256"]}
    seen = [e for e in journal.events() if (e["stage"], e["result"]) == ADAPTED_EVENT
            and all(e["detail"].get(k) == v for k, v in detail.items())]
    if not seen:
        journal.emit(ADAPTED_EVENT[1], detail)


def _stage_rewrite(root, spec) -> None:
    """After init, a changed text with the owner's new evidence in place: refresh make/src.json so the owner can run
    rebase-source on it. make itself never runs rebase-source."""
    from . import sources
    if spec["kind"] == "maison_export" or not (Path(root) / "record.json").is_file():
        return
    try:
        rec = Record.load(root)
        rad = rec.data["source"].get("adapter")
        if not isinstance(rad, dict) or _text_now(spec, rad, root) == rad.get("input_sha256"):
            return
        res = _rewrite(spec, rec, rad)
        if res is not None:
            sources.write_src(root, res["doc"])
    except (OSError, ValueError, KeyError):
        pass


def _refresh_quote(root, langs, rates_path, monthly_credits, now, strict):
    """Write make/quote.json from the record. Past G2 a failure keeps the earlier file (the decision stands on it)."""
    try:
        rec = Record.load(root)
        eled = cli._estimate_ledger(rec).path.parent / "elevenlabs-ledger.json"
        q = makequote.quote(root, langs, rates_path, eleven_ledger=eled, monthly_credits=monthly_credits,
                            config=cli._title_config(root), now=now() if callable(now) else now)
        old = _read_quote(root)
        if old is None or old["sha256"] != q["sha256"]:
            makequote.write(root, q)
        _quote_error_clear(root)
    except (ValueError, OSError, cli.Stop) as e:
        _quote_error_mark(root, f"{type(e).__name__}: {_one_line(e)}")
        if strict:
            return f"{type(e).__name__}: {_one_line(e)}"
    return None


QUOTE_ERROR = "quote-error.json"


def _quote_error(root):
    """The reason the whole-run quote could not be rebuilt on the last refresh, else None."""
    try:
        doc = json.loads((Path(root) / "make" / QUOTE_ERROR).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return doc.get("error") if isinstance(doc, dict) and isinstance(doc.get("error"), str) else None


def _quote_error_mark(root, why) -> None:
    """Remember that make/quote.json is stale because the quote cannot be built now (derive never passes G2 on it)."""
    try:
        makestate._atomic_write(Path(root) / "make" / QUOTE_ERROR, json.dumps({"error": why}, ensure_ascii=False) + "\n")
    except OSError:
        pass


def _quote_error_clear(root) -> None:
    try:
        (Path(root) / "make" / QUOTE_ERROR).unlink()
    except OSError:
        pass


def _merge_inputs(st, old, root) -> dict:
    """The state's inputs from the proposal files and the record (derive's projection), falling back to the earlier
    state's entry only for a slot with no file reading of its own. An earlier "confirmed" is never carried."""
    carried = makestate.carry_inputs(old, root)
    mine = st.get("inputs") or {}
    return {k: mine.get(k) or ({**carried[k], "status": "proposed"} if carried[k] else None)
            for k in makestate.INPUT_SLOTS}


def _propose(root, step, langs, st, mode, journal) -> None:
    """Build and write the proposals of one owner step (makeinputs.write_proposal), journalling make/input_proposed
    for each new file. Writes the state once first when there is none, so the slot can be entered in it. Never
    confirms, never runs a command."""
    rec = Record.load(root)
    try:
        have = makestate.load(root)
    except ValueError:
        have = None
    if have is None:
        st["mode"] = mode
        makestate.write(root, st)
    for slot in STEP_SLOTS[step]:
        doc = _proposal_for(root, slot, rec, langs)
        before = _file_sha(root, slot)
        p = makeinputs.write_proposal(root, slot, doc)
        after = _file_sha(root, slot)
        if after != before:
            journal.emit(PROPOSED_EVENT[1], {"slot": slot, "sha256": after, "bound": doc.get("bound")})


def _fill_stages(doc, journal_events, run_id):
    for e in journal_events:
        d = e["detail"]
        if e["result"] == "stage_started" and d.get("stage") in doc["stages"]:
            doc["stages"][d["stage"]]["attempts"] += 1
        elif e["result"] == "stage_finished" and d.get("stage") in doc["stages"] and d.get("exit") == 0:
            doc["stages"][d["stage"]].update(run_id=d.get("run_id"), at=e.get("at"))
    doc["run_id"] = run_id


# ------------------------------------------------------------------------------------------------ mode guards
def _inside(path, folder) -> bool:
    try:
        Path(path).resolve().relative_to(Path(folder).resolve())
        return True
    except ValueError:
        return False


def _sentinel(root):
    """The dry-run marker as a dict, {} for a marker that cannot be read, None when the root has none."""
    p = Path(root) / DRY_SENTINEL
    if not p.is_file():
        return None
    try:
        doc = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return doc if isinstance(doc, dict) else {}


def _record_events(root) -> list:
    """The record's events, [] when there is no readable record (a fresh root)."""
    if not (Path(root) / "record.json").is_file():
        return []
    try:
        return list(Record.load(root).data["events"])
    except (OSError, ValueError, KeyError):
        return []


def check_mode(root, rates_path, runner, mode) -> None:
    """ValueError unless runner, root and mode agree. Real mode refuses a runner marked `stub`, a root marked as a
    dry-run root and any record event whose detail says `"stub": true`. Dry-run mode runs only a runner marked `stub`
    on a root whose marker (DRY_SENTINEL) was written before its record, and never on a root, rates file or pinned
    ledger inside this checkout's production/audiovisual. Raised before anything is written."""
    root = Path(root)
    if mode not in MODE_NAMES:
        raise ValueError(f"mode must be one of {MODE_NAMES}, not {mode!r}")
    marker = _sentinel(root)
    events = _record_events(root)
    stub = getattr(runner, "stub", False) is True
    if mode == "real":
        if getattr(runner, "stub", False):
            raise ValueError("real mode refuses a stub runner: stubs exist only in the test harness")
        if marker is not None:
            raise ValueError(f"real mode refuses {root}: it is a dry-run root ({DRY_SENTINEL})")
        for i, e in enumerate(events):
            if isinstance(e.get("detail"), dict) and e["detail"].get("stub") is True:
                raise ValueError(f"real mode refuses {root}: record event #{i} {e.get('stage')}/{e.get('result')} "
                                 "is a stub event (detail stub: true)")
        return
    if not stub:
        raise ValueError("dry-run mode refuses a real provider or subprocess runner: it takes only a stub runner")
    paths = {"root": root, "rates": rates_path}
    for what, p in paths.items():   # first: a forged marker inside production never vouches for it
        if p is not None and _inside(p, PRODUCTION):
            raise ValueError(f"dry-run mode refuses the {what} {p}: it is inside {PRODUCTION}")
    if marker is None:
        raise ValueError(f"dry-run mode refuses {root}: it has no {DRY_SENTINEL} marker, so it is not a dry-run root")
    if (root / "record.json").is_file():
        try:
            rec = Record.load(root)
            led = cli._estimate_ledger(rec).path
            paths.update(ledger=led, eleven_ledger=led.parent / "elevenlabs-ledger.json")
        except (OSError, ValueError, KeyError, cli.Stop):
            raise ValueError(f"dry-run mode refuses {root}: its record or pinned ledger cannot be read") from None
    for what, p in paths.items():
        if p is not None and _inside(p, PRODUCTION):
            raise ValueError(f"dry-run mode refuses the {what} {p}: it is inside {PRODUCTION}")
    made = marker.get("created_at")
    first = min((e.get("at") for e in events if e.get("at")), default=None)
    if events and (not isinstance(made, str) or first is None or first < made):
        raise ValueError(f"dry-run mode refuses {root}: its record predates the dry-run marker (a real record)")


def _write_rubrics(root, st) -> None:
    """The rubric report of every film the state waits at (st["review"]), written in-process under make/review of the
    root that holds the film (the source's, or a derived language's child root) and journalled there when its sha256
    changes. The same evaluation derive made, so the state's sha256 is the file's. Nothing here passes G5 or waives."""
    for lang, blk in ((st.get("review") or {}).items()):
        row = (blk or {}).get("rubric")
        if not row:
            continue
        rel = Path(row["path"])
        lane_root, target = Path(root) / rel.parents[2], rel.name[len("rubric-"):-len(".json")]
        try:
            report = rubric.evaluate(lane_root, target, lang=lang, rec=Record.load(lane_root))
            _, sha = rubric.write(lane_root, report)
        except (OSError, ValueError, KeyError, TypeError, cli.Stop):
            continue   # the state already says what could not be read
        lj = Journal(lane_root)
        seen = [e["detail"] for e in lj.events() if (e["stage"], e["result"]) == RUBRIC_EVENT
                and e["detail"].get("target") == target and e["detail"].get("lang") == lang]
        if not seen or seen[-1].get("sha256") != sha:
            lj.emit(RUBRIC_EVENT[1], {"target": target, "lang": lang, "sha256": sha, "verdict": report["verdict"],
                                      "blocking_fails": report["blocking_fails"]})


def run(root, source, langs, *, rates_path, config_path=None, parallel=None,
        runner=orchestrate.subprocess_runner, now=orchestrate.utcnow, mode="real", monthly_credits=None) -> dict:
    """One resumable pass over the title: init and plan when they are next, then the film stages through orchestrate,
    stopping at the first wait. Returns {"state", "ran" (make's own argv), "orchestrate" (its result or None),
    "exit" (0 waiting, 2 error or busy, 3 a cap)}. Raises Busy when another make holds the root; a running orchestrate
    is a clean exit 2 with the operator waiting. Writes only make/ files and what init, plan and orchestrate write."""
    root, spec, langs = Path(root), _as_spec(source), [str(x) for x in langs]
    source_path = Path(spec["path"])
    check_mode(root, rates_path, runner, mode)   # before the root or any lock is touched
    root.mkdir(parents=True, exist_ok=True)
    lock = _lock(root)
    try:
        run_id = uuid.uuid4().hex[:12]
        journal = Journal(root)
        ran, orch, cap, exit_code, ordered = [], None, False, 0, []
        cmd = f"{cli.PROG} make {source_path} --root {root} --langs {','.join(langs)}"
        cfg_err = None
        try:
            config = orchestrate.load_config(root, config_path)
            par = orchestrate.check_parallel(parallel if parallel is not None
                                             else config.get("parallel", orchestrate.PARALLEL_DEFAULT))
        except ValueError as e:
            config, par, cfg_err = {}, None, str(e)

        def derived():
            return derive(root, spec, langs, config, now, rates_path=rates_path, monthly_credits=monthly_credits)

        def write_order(lane_root, target, a, ljournal) -> bool:
            """Write one narration order in `lane_root` (the source root, or a derived language's child root) and journal
            it there; False (the state held at the owner) when it is a second order of this run or cannot be written."""
            if ordered:
                _hold(st, "narration", "error", OWNER, f"make would write a second narration order in one run "
                      f"(after order {ordered[-1]}); the owner or root looks at {lane_root}/{narrorder.DIR}")
                return False
            journal.emit("stage_started", {"stage": "narration", "argv": ["order", target, a.kind], "run_id": run_id})
            try:
                path, sha = narrorder.write(lane_root, a.order)
                written, _ = narrorder.load(path)
            except (ValueError, OSError) as e:
                journal.emit("stage_finished", {"stage": "narration", "exit": 1, "run_id": run_id})
                _hold(st, "narration", "error", OWNER, f"The narration order of {target} cannot be written "
                      f"({_one_line(e)}); the owner or root looks at {lane_root}/{narrorder.DIR}, then run {cmd}")
                return False
            ljournal.emit(ORDER_EVENT[1], {"lang": written["lang"], "n": written["n"], "sha256": sha,
                                           "kind": written["kind"], "takes": [t["take_id"] for t in written["takes"]],
                                           "max_credits": written["max_credits"]})
            journal.emit("stage_finished", {"stage": "narration", "exit": 0, "run_id": run_id})
            ordered.append(written["n"])
            return True

        def write_lane_files(lane) -> bool:
            """A derived language's in-process files, each only where absent (journalled in its child root): the derived
            paper edit (a proposal; never approved here) or the scene's cue and fx specs. True when a file was written."""
            lj = Journal(lane.child)
            if lane.act[0] == "input":
                _, film_dir, sid, doc, bible = lane.act
                p = langedit.write_input(film_dir, sid, doc)
                if p is not None:
                    lj.emit(INPUT_EVENT_LANG[1], {"lang": lane.lang, "scene": sid, "path": str(p.relative_to(lane.child)),
                                                  "sha256": sha256_file(p)})
                mine = lane.child / BIBLE
                if bible.is_file() and not mine.exists():   # the source's bible, copied once, never over a file
                    mine.parent.mkdir(parents=True, exist_ok=True)
                    with open(mine, "xb") as f:
                        f.write(bible.read_bytes())
                    lj.emit(SCORE_SPECS_EVENT[1], {"lang": lane.lang, "files": [BIBLE]})
                return p is not None
            wrote = []
            for p, doc in lane.act[1].items():
                if p.exists():
                    continue
                p.parent.mkdir(parents=True, exist_ok=True)
                with open(p, "x", encoding="utf-8") as f:
                    f.write(json.dumps(doc, indent=2, ensure_ascii=False) + "\n")
                wrote.append(str(p.relative_to(lane.child)))
            if wrote:
                lj.emit(SCORE_SPECS_EVENT[1], {"lang": lane.lang, "files": wrote})
            return bool(wrote)

        if _orchestrate_running(root):
            st = derived()
            _hold(st, st["stage"], "waiting", OPERATOR,
                  f"Another orchestrate is running on {root}: wait for it to finish, then run {cmd}")
            return {"state": st, "ran": [], "orchestrate": None, "exit": 2}
        journal.emit("run_started", {"run_id": run_id, "mode": mode})
        _mark_p3_aware(root, journal)
        _mark_p4_aware(root, journal, run_id)
        _mark_p5_aware(root, journal, run_id)
        _mark_p6_aware(root, journal, run_id)
        _stage_rewrite(root, spec)
        st = derived()
        steps, last_sig = 0, None
        while cfg_err is None and steps < MAX_STEPS:
            if makestate.STAGES.index(st["stage"]) >= makestate.STAGES.index("quote"):
                err = _refresh_quote(root, langs, rates_path, monthly_credits, now, st["stage"] == "quote")
                if err:
                    _hold(st, "quote", "error", OWNER, f"The whole-run quote cannot be built ({err}); the owner looks "
                          f"at it: {cli.PROG} make-quote --root {root}")
                    exit_code = 2
                    break
                st = derived()
            if st["waiting"]["on"] != "nobody":
                break
            if st["stage"] == "init" and spec["kind"] != "maison_export" and not (root / "record.json").is_file():
                try:
                    _stage_adapted(root, spec, journal)
                except (ValueError, OSError) as e:   # the evidence no longer holds: back to the owner, nothing run
                    _hold(st, "source", "waiting", OWNER, f"The owner re-clears the source ({_one_line(e)}): {cmd}",
                          "G1")
                    st["gates"]["G1"].update(status="waiting", evidence=None)
                    break
            if st["waiting"].get("input"):   # a proposal to build: in-process, one counted step, never a command
                step = st["waiting"]["input"]
                steps += 1
                journal.emit("stage_started", {"stage": st["stage"], "argv": ["propose", step], "run_id": run_id})
                try:
                    _propose(root, step, langs, st, mode, journal)
                except (ValueError, OSError, KeyError, TypeError) as e:
                    journal.emit("stage_finished", {"stage": st["stage"], "exit": 1, "run_id": run_id})
                    _hold(st, "quote", "error", OWNER, f"The {step} proposal cannot be built ({_one_line(e)}); the owner "
                          f"or root looks at it, then run {cmd}")
                    exit_code = 2
                    break
                journal.emit("stage_finished", {"stage": st["stage"], "exit": 0, "run_id": run_id})
                st = derived()
                if st["waiting"]["on"] == "nobody" and st["waiting"].get("input") == step:
                    _hold(st, "quote", "error", OWNER, f"The {step} proposal did not settle after it was written; the "
                          f"owner or root looks at {root}/{makeinputs.DIR}, then run {cmd}")
                    exit_code = 2
                    break
                continue
            if st["waiting"].get("review") == "promo":   # P5: the promo drafts, cut in-process, one counted step
                plang = st["waiting"].get("lang") or st["source"]["language"]
                proot = langtext.child_root(root, plang) if st["waiting"].get("lang") else root
                steps += 1
                journal.emit("stage_started", {"stage": st["stage"], "argv": ["promo", plang], "run_id": run_id})
                try:
                    prec = Record.load(proot)
                    _, psha = promo.build(prec, proot, plang, _promo_targets(prec))
                    pdoc, _ = promo.current(proot, plang)
                except Exception as e:   # nothing is retried past a failure: the owner or root looks at it
                    journal.emit("stage_finished", {"stage": st["stage"], "exit": 1, "run_id": run_id})
                    _hold(st, st["stage"], "error", OWNER, f"The {plang} promo drafts cannot be cut ({type(e).__name__}: "
                          f"{_one_line(e)}); the owner or root looks at {promo.lang_dir(proot, plang)}, then run {cmd}")
                    exit_code = 2
                    break
                Journal(proot).emit(PROMO_DRAFTED_EVENT[1], {"lang": plang, "n": pdoc["n"], "sha256": psha,
                                                            "status": pdoc["status"], "problems": pdoc["problems"]})
                journal.emit("stage_finished", {"stage": st["stage"], "exit": 0, "run_id": run_id})
                st = derived()
                if st["waiting"]["on"] == "nobody" and st["waiting"].get("review") == "promo" and \
                        (st["waiting"].get("lang") or st["source"]["language"]) == plang:
                    _hold(st, st["stage"], "error", OWNER, f"The {plang} promo drafts did not settle after make cut "
                          f"draft {pdoc['n']}; the owner or root looks at {promo.lang_dir(proot, plang)}, then run {cmd}")
                    exit_code = 2
                    break
                continue
            mine, cast_ok = _argv_for(st, spec, root), False
            oroot, ocfg, lane_lang = root, config, st["waiting"].get("lang")
            if lane_lang:   # a derived language's own step, in its child root
                lane = _lane(root, Record.load(root), lane_lang, config, now, rates_path, monthly_credits, cmd)
                if lane.on != "nobody" or lane.act is None:
                    _hold(st, st["stage"], "error", OWNER, f"The {lane_lang} step changed while make ran; run {cmd} again "
                          f"({cli.PROG} status --root {root})")
                    exit_code = 2
                    break
                kind = lane.act[0]
                if kind == "order":
                    steps += 1
                    if not write_order(lane.child, lane.act[1], lane.act[2], Journal(lane.child)):
                        exit_code = 2
                        break
                    st = derived()
                    continue
                if kind in ("input", "specs"):   # a proposal or the arc's specs: in-process, only where absent
                    steps += 1
                    journal.emit("stage_started", {"stage": st["stage"], "argv": [kind, lane_lang], "run_id": run_id})
                    try:
                        wrote = write_lane_files(lane)
                    except (ValueError, OSError) as e:
                        journal.emit("stage_finished", {"stage": st["stage"], "exit": 1, "run_id": run_id})
                        _hold(st, st["stage"], "error", OWNER, f"make cannot write the {lane_lang} {kind} ({_one_line(e)}); "
                              f"the owner or root looks at {lane.child}, then run {cmd}")
                        exit_code = 2
                        break
                    journal.emit("stage_finished", {"stage": st["stage"], "exit": 0, "run_id": run_id})
                    st = derived()
                    if not wrote:
                        _hold(st, st["stage"], "error", OWNER, f"the {lane_lang} {kind} did not settle after make wrote "
                              f"it; the owner or root looks at {lane.child}, then run {cmd}")
                        exit_code = 2
                        break
                    continue
                if kind == "adopt":   # the spec from the source's own picks (written once), then `adopt --spec`
                    _, spec_path, spec_doc, argv = lane.act
                    if not spec_path.is_file():
                        spec_path.parent.mkdir(parents=True, exist_ok=True)
                        with open(spec_path, "x", encoding="utf-8") as f:
                            f.write(json.dumps(spec_doc, indent=2, ensure_ascii=False) + "\n")
                        Journal(lane.child).emit(ADOPT_SPEC_EVENT[1], {"lang": lane_lang, "scene": spec_doc["scene"],
                                                                      "path": str(spec_path.relative_to(lane.child)),
                                                                      "sha256": sha256_file(spec_path)})
                    mine = (st["stage"], argv)
                elif kind == "argv":
                    mine = (lane.act[1], lane.act[2])
                else:   # the child film through orchestrate, as the source's
                    mine, oroot, ocfg = None, lane.child, lane.act[1]
                if mine is not None and mine[1] in ran:   # it ran in this run and the lane asks for it again: a stall
                    _hold(st, st["stage"], "error", OWNER, f"{cli.PROG} {' '.join(mine[1])} ran and the {lane_lang} step "
                          f"did not move on; the owner looks at it ({cli.PROG} status --root {lane.child or root})")
                    exit_code = 2
                    break
            elif st["stage"] == "narration":   # only a P4-aware title is ever runnable at narration
                rec_now = Record.load(root)
                got = _loop_action(root, rec_now, st["source"]["language"], config, rates_path, monthly_credits)
                a = got[1] if got else None
                if a is None or a.on != "nobody" or not (a.order or a.argv):
                    _hold(st, "narration", "error", OWNER, f"The narration step changed while make ran; run {cmd} again "
                          f"({cli.PROG} status --root {root})")
                    exit_code = 2
                    break
                if a.order is not None:   # an order or a redo order: written in-process, once per round
                    steps += 1
                    if not write_order(root, got[0], a, journal):
                        exit_code = 2
                        break
                    st = derived()
                    continue
                if _split_argv(a.argv, config) in ran:   # it ran in this run and the loop asks for it again: a stall
                    _hold(st, "narration", "error", OWNER, f"{cli.PROG} {' '.join(a.argv)} ran and the narration step "
                          f"did not move on; the owner looks at it ({cli.PROG} status --root {root})")
                    exit_code = 2
                    break
                mine = ("narration", _split_argv(a.argv, config))
                cast_ok = "--assign-voices" in a.argv and narrloop._confirmed_cast(rec_now, root)
            if mine is None:
                steps += 1
                journal.emit("stage_started", {"stage": st["stage"], "argv": ["orchestrate"], "run_id": run_id})
                try:
                    res = orchestrate.run(oroot, ocfg, par, runner, now)
                except orchestrate.Busy:
                    journal.emit("stage_finished", {"stage": st["stage"], "exit": 2, "run_id": run_id})
                    _hold(st, st["stage"], "waiting", OPERATOR,
                          f"Another orchestrate is running on {root}: wait for it to finish, then run {cmd}")
                    exit_code = 2
                    break
                journal.emit("stage_finished", {"stage": st["stage"], "exit": 0, "run_id": run_id})
                orch = {**res, "ran": (orch["ran"] if orch else []) + res["ran"],
                        "cap": bool(res.get("cap")) or bool(orch and orch["cap"]),
                        "colab_reserved": bool(res.get("colab_reserved")) or bool(orch and orch["colab_reserved"])}
                cap = orch["cap"]
                stage = st["stage"]
                st = derived()
                sig = (json.dumps(res["ran"]), st["stage"], st["waiting"]["next"])
                repeated, last_sig = sig == last_sig, sig
                if st["waiting"]["on"] == "nobody" and (not res["ran"] or repeated):
                    # no-progress guard: orchestrate ran nothing, or this hand-over ran exactly what the last one ran and
                    # left the same next step. A stall to report, never "run make again", and never another hand-over.
                    idle_ids = [x.scene for x in (res.get("steps") or []) if is_idle(x) and x.scene]
                    what = ", ".join(idle_ids) if idle_ids else "no open film step"
                    lead = "orchestrate has nothing to run and no one is waiting" if not res["ran"] \
                        else "orchestrate ran the same steps twice and the next step did not change"
                    _hold(st, stage, "waiting", OPERATOR,
                          f"{lead}: {what}; report this ({cli.PROG} status --root {root})")
                if cap and st["waiting"]["on"] != OWNER:
                    _hold(st, st["stage"], "waiting", OWNER, f"A cap stopped a step (exit 3): {st['waiting']['next']}; "
                          "the owner decides")
                if cap or st["waiting"]["on"] != "nobody":
                    break   # a wait, a cap or a stall ends the loop; only runnable work hands over again
                continue    # orchestrate ran something and nothing waits yet: hand over again (bounded by MAX_STEPS)
            stage, argv = mine
            starts = open_starts(journal.events()).get(_key(stage, argv), [])
            if len(starts) >= 2:
                _hold(st, stage, "error", OWNER,
                      f"{stage} was interrupted twice (runs {', '.join(str(s['detail'].get('run_id')) for s in starts)});"
                      f" the owner looks at {root} ({cli.PROG} status --root {root}); make does not run it a third time")
                exit_code = 2
                break
            steps += 1
            detail = {"stage": stage, "argv": argv, "run_id": run_id}
            if starts:
                detail["rerun_of"] = starts[-1]["detail"].get("run_id")
            journal.emit("stage_started", detail)
            try:
                code, out = _call(argv, runner, confirmed_cast=cast_ok)
            except Exception as e:   # the runner itself failed: journalled, never left as an open start
                code, out = -1, f"{type(e).__name__}: {e}"
            journal.emit("stage_finished", {"stage": stage, "exit": code, "run_id": run_id})
            ran.append(argv)
            if code:
                last = (out.strip().splitlines() or [""])[-1]
                st = derived()
                _hold(st, stage, "error", OWNER, f"{stage} exited {code}: {last}; the owner looks at it, then run {cmd}")
                exit_code = 2
                break
            st = derived()
        if cfg_err is not None:
            _hold(st, st["stage"], "error", OWNER, f"The orchestrate settings cannot be read ({cfg_err}); fix them, "
                  f"then run {cmd}")
            exit_code = 2
        if st["waiting"]["on"] == "nobody" and exit_code == 0:   # the step budget ran out with work left
            _hold(st, st["stage"], "waiting", OPERATOR, f"This run stopped after {MAX_STEPS} stages; run {cmd} again")
        if exit_code == 0 and st["waiting"]["on"] == OWNER and st["waiting"]["next"].startswith(makequote.REFUSED):
            exit_code = 3   # P6: the approved shot plans do not fit the caps; nothing paid was built (a cap stop)
        if cap and exit_code == 0:
            exit_code = 3
        elif st["stages"][st["stage"]]["status"] == "error":
            exit_code = exit_code or 2
        _write_rubrics(root, st)
        journal.emit("run_finished", {"stage": st["stage"], "waiting_on": st["waiting"]["on"], "run_id": run_id})
        try:
            old = makestate.load(root)
        except ValueError:
            old = None
        st["mode"] = mode
        st["inputs"] = _merge_inputs(st, (old or {}).get("inputs"), root)
        _fill_stages(st, journal.events(), run_id)
        makestate.write(root, st)
        return {"state": st, "ran": ran, "orchestrate": orch, "exit": exit_code}
    finally:
        fcntl.flock(lock, fcntl.LOCK_UN)
        lock.close()


# ------------------------------------------------------------------------------------------------ the CLI
LANG_CHOICES = ("en", "bn")


def quote_lines(q) -> list:
    """The quote as `make` prints it: the four whole-run figures, each naming where its cap comes from."""
    e = q["eleven"]
    fits = lambda x: "fits" if x else "OVER"   # noqa: E731
    mine = {
        "ElevenLabs total": f"ElevenLabs credits: {e['credits']} against {e['available']} available ({fits(e['fits'])}); "
                            f"cap source eleven.MONTHLY_CREDITS {e['monthly']} less {e['used_this_month']:g} used, "
                            f"{e['open']} open, floor {e['floor']} (eleven.FLOOR)",
        "Modal:": makequote.modal_total(q, long=False),
        "Colab:": makequote.colab_total(q, long=False),
        "Compute time": f"Compute time about {q['wall_hours']:g} hours (GPU job seconds plus narration at the narrator's "
                        "pace; cap source: none, compute time not calendar time)"}
    out = []
    for ln in makequote.text_lines(q):
        key = next((k for k in mine if ln.startswith(k)), None)
        out.append(mine[key] if key else ln)
    return out


def _safe_lines(lines):
    """Status lines never start with `Next:`: the one Next line is the command's, last."""
    out = []
    for ln in lines:
        for one in str(ln).splitlines() or [""]:
            out.append("- " + one if one.lstrip().startswith("Next:") else one)
    return out


def _summary(st) -> list:
    gates = ", ".join(f"{g} {v['status']}" for g, v in st["gates"].items())
    w = st["waiting"]
    on = f"waiting on {w['on']}" + (f" at {w['gate']}" if w.get("gate") else "")
    return [f"Stage: {st['stage']} ({st['stages'][st['stage']]['status']}; {on})", f"Gates: {gates}"]


def _lang_lines(st) -> list:
    """One info line per derived language that is held for want of its text (never a wait, never a Next: line)."""
    return [f"{lg['lang']} ({lg.get('label')}): held, no text: source.json has no translations[{lg['lang']}]; make never "
            "translates, invents or copies it" for lg in (st or {}).get("langs") or [] if lg.get("status") == "held_no_text"]


def _final(lines, st, code):
    """Print the status lines then exactly one Next line; return the exit code."""
    for ln in _safe_lines(lines):
        print(ln)
    print(f"Next: {next_text(st)}")
    return code


def quote_only(root, source, langs, *, rates_path, config, monthly_credits=None, now=orchestrate.utcnow,
               mode="real") -> dict:
    """`make --quote`: derive, rebuild make/quote.json and make/state.json, run nothing. Before plan there is no quote:
    nothing is written and the next step is the make run itself. Returns {"state", "exit"}."""
    root = Path(root)
    check_mode(root, rates_path, None, mode)
    st = derive(root, source, langs, config, now, rates_path=rates_path, monthly_credits=monthly_credits)
    if makestate.STAGES.index(st["stage"]) < makestate.STAGES.index("quote"):
        bad = st["stages"][st["stage"]]["status"] == "error" or st["stage"] == "source"
        return {"state": st, "exit": 2 if bad else 0}
    err = _refresh_quote(root, langs, rates_path, monthly_credits, now, True)
    if err:
        _hold(st, "quote", "error", OWNER, f"The whole-run quote cannot be built ({err}); the owner looks at it: "
              f"{cli.PROG} make-quote --root {root}")
        return {"state": st, "exit": 2}
    st = derive(root, source, langs, config, now, rates_path=rates_path, monthly_credits=monthly_credits)
    try:
        old = makestate.load(root)
    except ValueError:
        old = None
    st["mode"] = (old or {}).get("mode", mode)
    st["inputs"] = _merge_inputs(st, (old or {}).get("inputs"), root)
    _fill_stages(st, Journal(root).events(), (old or {}).get("run_id"))
    makestate.write(root, st)
    return {"state": st, "exit": 0}


def _make_idle(root) -> bool:
    """True unless another make holds the root (probed without creating the lock file)."""
    p = Path(root) / LOCK_NAME
    if not p.exists():
        return True
    with open(p, "a") as f:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            return False
        fcntl.flock(f, fcntl.LOCK_UN)
    return True


def cmd_make(args) -> int:
    """eav make [source] --root R --langs bn,en --rates P [--quote]: one resumable pass; the last line is the one
    `Next:`. Exit 0 a wait the owner, root or operator holds (or done), 2 an owner error or another make/orchestrate
    running, 3 a cap that needs the owner. --quote prices the run and writes make/quote.json and make/state.json only."""
    stop = cli.Stop
    root = Path(args.root)
    has_record = (root / "record.json").is_file()
    if args.source:
        try:
            source = source_spec(args)
        except ValueError as e:   # a URL, a missing file, a series without an outline: never a source
            raise stop(str(e), f"Give {cli.PROG} make a Maison export (.json), a .md/.txt file or folder, or --series "
                               "with a .md outline") from None
        if source["kind"] != "maison_export" and not has_record:
            missing = [f for f, v in (("--source-lang en|bn (never inferred)", source["language"]),
                                      ("--slug <title-slug>", source["slug"])) if not v]
            if missing:
                raise stop(f"a {source['kind']} source needs {' and '.join(missing)} before init",
                           f"Run {cli.PROG} make {source['path']} --root {root} --langs <langs> {' '.join(missing)}"
                           + (" --series" if source["kind"] == "series" else "")
                           + " (rights evidence is the owner's: --rights <file>, references/sources.md)")
    elif has_record:
        source = _as_spec(root / "source.json")
    else:
        raise stop(f"{root} has no record.json yet, so make needs the cleared Maison export",
                   f"Run {cli.PROG} make <source.json> --root {root} --langs en")
    langs = [x.strip() for x in (args.langs or "").split(",") if x.strip()]
    if not langs:
        try:
            langs = [source["language"] or cli._json(source["path"]).get("language") or "en"]
        except (OSError, ValueError, AttributeError):
            langs = ["en"]
    bad = [x for x in langs if x not in LANG_CHOICES]
    if bad:
        raise stop(f"--langs takes en and bn, not {', '.join(bad)}", f"Run {cli.PROG} make with --langs en or en,bn")
    try:
        config = orchestrate.load_config(root, args.config)
        rates = args.rates or config.get("rates")
    except ValueError as e:
        raise stop(str(e), f"Fix {args.config or root / orchestrate.CONFIG_NAME}") from None
    if not rates or not Path(rates).is_file():
        raise stop(f"the measured rates.json is {'missing: ' + str(rates) if rates else 'not named'}",
                   f"Pass --rates <rates.json>, or name it in {root / orchestrate.CONFIG_NAME}")
    mode = "real"   # the shipped CLI has no dry-run flag: stubs and dry-run roots exist only in the test harness
    if args.quote:
        if not _make_idle(root):
            raise stop(f"another make holds {root / LOCK_NAME}", "Wait for it to finish, then rerun the same command")
        try:
            res = quote_only(root, source, langs, rates_path=rates, config=config, monthly_credits=args.monthly_credits,
                             mode=mode)
        except ValueError as e:
            raise stop(str(e), f"Use a root made by {cli.PROG} init for a real run; dry-run roots are for the tests") \
                from None
        st = res["state"]
        lines = _summary(st) + _lang_lines(st)
        q = _read_quote(root)
        if q is not None and st["stage"] == "quote":
            lines += quote_lines(q)
        return _final(lines, st, res["exit"])
    try:
        res = run(root, source, langs, rates_path=rates, config_path=args.config, parallel=args.parallel,
                  runner=orchestrate.subprocess_runner, mode=mode, monthly_credits=args.monthly_credits)
    except Busy as e:
        raise stop(str(e), "Wait for it to finish; one make per title root, then rerun the same command") from None
    except ValueError as e:   # check_mode: a dry-run root or a stub event on a real run
        raise stop(str(e), f"Use a root made by {cli.PROG} init for a real run; dry-run roots are for the tests") from None
    st, orch, code = res["state"], res.get("orchestrate"), res["exit"]
    lines = _summary(st) + _lang_lines(st)
    q = _read_quote(root)
    if q is not None and st["stage"] == "quote":
        lines += quote_lines(q)
    if q is not None and st["stage"] != "quote":   # P6: the shot plans' re-price beside the decided figure
        try:
            lines += makequote.reprice_lines(q, makequote.decided(Record.load(root)))
        except (OSError, ValueError, KeyError, TypeError):
            pass
    if orch:
        lines += orchestrate.status_lines(orch.get("steps") or [])
        try:
            lines += orchestrate.caps_lines(Record.load(root), config, cli._month())
        except (OSError, ValueError, KeyError):
            pass
        if orch.get("colab_reserved"):
            lines.append(orchestrate.LEDGER_REMINDER)
    if st["stage"] == "source" and code == 0:
        code = 2   # nothing ran: the owner has not cleared the source
    return _final(lines, st, code)
