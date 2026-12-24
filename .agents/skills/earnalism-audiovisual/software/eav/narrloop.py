"""The narration quality loop. This part is the words check: a pure function over transcripts an operator may later
supply (`WORDS_FILE`). It never runs ASR, never calls the network or a model. A take with no transcript, or with one made
for other bytes, is `not_run` and is never counted as a pass. The limit is `voicecheck.words_threshold(profile)`: the
calibrated median plus margin, or, with fewer than `WORDS_MIN_TAKES` accepted takes, a provisional limit under which an
over-limit CER is a listen flag and never a fail. No number is typed here.

`next_action` is the loop as one pure decision (P4 Task 6): over the record, the takes plan, the orders, the ElevenLabs
ledger, the owner's decided quote (narrbudget) and the latest score it returns one `Action`. make runs only `split` and
`score` itself (`argv`) and writes the `order` an `order`/`redo` action carries; reserve, issue, settle and import stay
root's provider step, and every owner decision (G3, `--accept-score`, `import-take --accept`, a raised quote) is named
in the text, never taken. An order never names more characters than the room narrbudget leaves, never a take past
`eleven.MAX_ROUND`; an automatic redo needs an owner-approved redo share in the decided quote, and an order make cannot
read is a wait, never "no order".
"""
import json
import re
from collections import namedtuple
from pathlib import Path

from . import cast as cast_mod
from . import cli, eleven, indreview, makeinputs, narrbudget, narrorder, quality, voicecheck
from .makestate import AI_LABEL, NARRATION_ACTIONS

ACTIONS = NARRATION_ACTIONS
WORDS_FILE = "make/narration/transcripts-<job>.json"


def words_due(rates) -> bool:
    """True only when `rates.json` names an `asr` rate (root's R9). No default: without it the loop never waits on words."""
    return "asr" in (rates or {})


def _rows(transcripts) -> dict:
    t = transcripts if isinstance(transcripts, dict) else {}
    if t.get("schema") == voicecheck.TRANSCRIPT_SCHEMA and isinstance(t.get("takes"), dict):
        return t["takes"]
    return t


def words_flags(transcripts, takes_plan, takes_sha, prof) -> dict:
    """{"run": {take_id: cer}, "fail": {take_id: cer}, "listen": [take_id], "not_run": [take_id], "provisional": bool}.

    `transcripts`: `{stem: {"sha256", "text"}}` (or the whole transcripts.json); `takes_plan`: the takes plan (`takes`,
    `frames`, each with `take_id` and `text`); `takes_sha`: `{take_id: sha256 of the imported take file}`; `prof`: the
    voicecheck profile. Only a take whose transcript was made for exactly its imported bytes is run."""
    limit, provisional = voicecheck.words_threshold(prof or {})
    rows = _rows(transcripts)
    run, fail, listen, not_run = {}, {}, [], []
    for t in list(takes_plan.get("takes") or []) + list(takes_plan.get("frames") or []):
        tid = t["take_id"]
        row = rows.get(tid)
        sha = (takes_sha or {}).get(tid)
        if not sha or not isinstance(row, dict) or row.get("sha256") != sha or not isinstance(row.get("text"), str):
            not_run.append(tid)
            continue
        c = voicecheck.cer(t["text"], row["text"])
        run[tid] = c
        if c > limit:
            if provisional:
                listen.append(tid)
            else:
                fail[tid] = c
    return {"run": run, "fail": fail, "listen": listen, "not_run": not_run, "provisional": provisional}


# ---------------------------------------------------------------- the loop as one pure decision (P4 Task 6)
Action = namedtuple("Action", "kind on argv text order detail")
# who acts on each kind: make itself (nobody waits) for split/score/order/redo; the rest are waits
ON = {"split": "nobody", "order": "nobody", "score": "nobody", "redo": "nobody", "await": "root", "words": "operator",
      "listen": "reviewer", "accept": "owner", "requote": "owner", "held": "root"}
MAKE_RUN = ("split", "score")          # the only kinds with an argv: make runs them itself
_ORDER_FILE = re.compile(r"order-(\d{3,})\.(json|sha256)")
_CODE = re.compile(r"[^a-z0-9_-]+")


def _plan_path(root, target) -> Path:
    return Path(root) / narrorder.DIR / f"takes-{target}" / "takes-plan.json"


def words_path(root, job_id) -> Path:
    """The operator's transcripts file of a job (`WORDS_FILE`)."""
    return Path(root) / WORDS_FILE.replace("<job>", job_id)


def _plan_entries(plan) -> list:
    """Every take and frame of a takes plan, in plan order (the order an order names them in)."""
    return list(plan.get("takes") or []) + list(plan.get("frames") or [])


def _unreadable_orders(root) -> list:
    """The order files under the root that `narrorder.read_all` would skip: an order that fails `narrorder.load` (edited,
    no recorded sha256, invalid) and a recorded sha256 whose order is missing. Each is a wait, never 'no order'."""
    d = Path(root) / narrorder.DIR
    if not d.is_dir():
        return []
    found = {}
    for p in d.iterdir():
        m = _ORDER_FILE.fullmatch(p.name)
        if m:
            found.setdefault(int(m.group(1)), set()).add(m.group(2))
    bad = []
    for n in sorted(found):
        name = f"order-{n:03d}.json"
        if "json" not in found[n]:
            bad.append(f"{narrorder.DIR}/{name} (missing; its recorded sha256 is there)")
            continue
        try:
            narrorder.load(d / name)
        except ValueError as e:
            bad.append(f"{narrorder.DIR}/{name} ({e})")
    return bad


def _generated(rows, plan, entry) -> int:
    """The takes of this plan entry the ledger holds as generated, counted as `eleven.reserve` counts them (the same
    title, edition, take id and voice across every split)."""
    me = (plan.get("title_slug"), plan.get("edition_id"), entry["take_id"], entry["voice"])
    return sum(1 for r in rows if r.get("status") == "generated"
               and (r.get("title"), r.get("edition_id"), r.get("take_id"), r.get("voice")) == me)


def _reason(cats) -> str:
    """The order reason of a redo take: auto:score-<categories>, auto:words, auto:voicecheck-<codes>, joined by ';'."""
    score = sorted(c for c in cats if c != "words" and not c.startswith("voicecheck-"))
    parts = (["score-" + "+".join(score)] if score else []) + (["words"] if "words" in cats else []) \
        + sorted(c for c in cats if c.startswith("voicecheck-"))
    return "auto:" + ";".join(parts)


def _vc_category(failures) -> str:
    return "voicecheck-" + "+".join(sorted({_CODE.sub("_", str(f).lower()).strip("_") or "x" for f in failures}))


def redo_takes(rec, job, result, words=None, *, voicecheck=None) -> dict:
    """{take_id: categories}: the takes holding a redo line of the score below the take cap (exactly the takes
    `cli._eleven_redo_commands` names for the same inputs), plus the takes in `words["fail"]` (category `words`) and,
    with `voicecheck`, the takes whose voicecheck failed (category `voicecheck-<codes>`; a take that was never checked is
    not a redo, it is the owner's listen). Reads only."""
    rows, _ = cli._job_units(rec, job)
    keys = set(quality.redo_keys(result))
    takes = {}
    for f in result["flagged"]:
        if f["unit_key"] not in keys or f.get("redo_rounds", 0) >= eleven.REDO_ROUNDS:
            continue   # a line at the take cap is the owner's listen
        cats = {x["category"] for x in f["flags"]}
        for seg in (rows.get(f["unit_key"]) or {}).get("segments") or []:
            if seg.get("take_id"):
                takes.setdefault(seg["take_id"], set()).update(cats)
    for tid in (words or {}).get("fail") or {}:
        takes.setdefault(tid, set()).add("words")
    for f in (voicecheck or {}).get("failed") or []:
        codes = [c for c in f.get("failures") or [] if c != "not checked"]
        if codes:
            takes.setdefault(f["take_id"], set()).add(_vc_category(codes))
    return takes


def _words(rec, root, job, plan, target):
    """words_flags of the job's takes against the operator's transcripts file, per voice profile; None when unreadable."""
    try:
        doc = json.loads(words_path(root, job["job_id"]).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    shas = {}
    for m in cli._take_manifests(rec, job) or []:
        for t in list(m.get("takes") or []) + list(m.get("frames") or []):
            if t.get("take_id") and t.get("audio_sha256"):
                shas[t["take_id"]] = t["audio_sha256"]
    out = {"run": {}, "fail": {}, "listen": [], "not_run": [], "provisional": False}
    by_voice = {}
    for e in _plan_entries(plan):
        by_voice.setdefault(e["voice"], []).append(e)
    for voice in sorted(by_voice):
        p = Path(root) / "film" / target / "voice" / "takes" / f"voicecheck-profile.{voice}.json"
        try:
            prof = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            prof = {}
        got = words_flags(doc, {"takes": by_voice[voice], "frames": []}, shas, prof)
        out["run"].update(got["run"])
        out["fail"].update(got["fail"])
        out["listen"] += got["listen"]
        out["not_run"] += got["not_run"]
        out["provisional"] = out["provisional"] or got["provisional"]
    return out


def _role(rec, lang, plan):
    """(role, problem): a derived (AI-translated) root is a translation and must carry makestate.AI_LABEL."""
    src = rec.data.get("source") or {}
    role = "translation" if (src.get("ai_translation") or src.get("derived_from")) else "source"
    if role == "translation" and src.get("label") != AI_LABEL:
        return role, (f"this root is a derived language but its record's source is not labelled {AI_LABEL!r}: make "
                      "orders no narration for an unlabelled translation")
    if plan is not None and plan.get("language") and plan["language"] != lang:
        return role, f"the takes plan is for language {plan['language']!r}, not {lang!r}"
    return role, None


def _pauses(rec, root):
    """The confirmed style pack's pacing.pauses (a tagging guide for root), else None."""
    try:
        pack = makeinputs.require(rec, root, "style_pack")
        pauses = (((pack or {}).get("definition") or {}).get("pacing") or {}).get("pauses")
    except (ValueError, OSError, KeyError, TypeError, AttributeError):
        return None
    return dict(pauses) if isinstance(pauses, dict) and pauses else None


def _confirmed_cast(rec, root) -> bool:
    try:
        doc = makeinputs.require(rec, root, "cast", whole=True)
    except (ValueError, OSError):
        return False
    return doc is not None and (doc.get("proposed") or {}).get("source") != "existing"


def _owner_listen_cmds(root, score) -> str:
    return (f"only the owner may go ahead below the mark: {cli.PROG} bundle-audio --root {root} --out <dir> --review "
            f"writes the mix, and the owner then runs it with --accept-score {float(score):.1f} (the exact current score)")


def next_action(root, lang, *, rec, target, ledger_path, rates, monthly=None, budget_rec=None):
    """The one next step of `lang`'s narration of `target` in this root, or None when the owner's approval of the current
    takes is in force. Pure: it reads the record, the takes plan, the orders, the ledger, the decided quote (narrbudget),
    the latest score and the transcripts, and writes nothing. An order it returns is a document for make to write
    (`narrorder.write`); it never reserves, issues, settles, imports, scores, accepts or approves anything itself. The
    step order is the module's (P4 Task 6): split, unreadable or open order (wait), first order or requote, approval in
    force, score, words, redo within the room, owner accept, independent review (G3). `budget_rec` is the record whose decided
    quote holds this language's allowance (a derived language's child root reads its source root's decision); by default
    `rec`. The spend is still read from `ledger_path` and this root's own takes plans."""
    root = Path(root)
    pp = _plan_path(root, target)
    base = {"lang": lang, "target": target}

    def act(kind, text, argv=None, order=None, **detail):
        return Action(kind, detail.pop("on", ON[kind]), argv, text, order, dict(base, **detail))

    plan = None
    if pp.is_file():
        try:
            plan = json.loads(pp.read_text(encoding="utf-8"))
            if plan.get("schema") != eleven.PLAN_SCHEMA:
                raise ValueError(f"not an {eleven.PLAN_SCHEMA} takes plan")
        except (OSError, ValueError, AttributeError) as e:
            return act("held", f"Root looks at the takes plan {pp} ({e}); make orders nothing from it")
    role, problem = _role(rec, lang, plan)
    base["role"] = role
    if problem:
        return act("held", f"Held: {problem}")

    # 1. no takes plan: split (or root assigns the voices, as before P4)
    if plan is None:
        out = str(root / narrorder.DIR / f"takes-{target}")
        needs_cast = cast_mod.cast_path(root).is_file() and not (root / "specs" / "cast-voices.json").is_file()
        if needs_cast and not _confirmed_cast(rec, root):
            return act("split", f"Root assigns the speakers' voices: {cli.PROG} split-takes --root {root} "
                                "--assign-voices (no owner-confirmed cast, so make does not); then make splits the takes",
                       on="root")
        if needs_cast:
            return act("split", f"make writes specs/cast-voices.json from the owner's confirmed cast, then splits "
                                f"{target}", argv=["split-takes", "--root", str(root), "--assign-voices"])
        return act("split", f"make splits the takes of {target} into {out}",
                   argv=["split-takes", target, "--root", str(root), "--out", out])
    plan_rel = pp.relative_to(root).as_posix()

    # an order make cannot read is never 'no order': nothing else is ordered while it stands
    bad = _unreadable_orders(root)
    if bad:
        return act("await", f"Root looks at the narration order(s) make cannot read: {'; '.join(bad)}. Restore the "
                            "order make wrote (its bytes must match its recorded sha256); make orders nothing meanwhile",
                   unreadable=bad)

    ledger_rows = eleven._load(ledger_path)["rows"]
    # 3. an open order (any target of this root: one language's credits are ordered one order at a time)
    op = narrorder.open_order(root, ledger_rows, rec)
    if op is not None:
        rel = f"{narrorder.DIR}/order-{op['n']:03d}.json"
        tp = op["takes_plan"]["path"]
        redo = f" --redo-of {op['redo_of']}" if op.get("redo_of") else ""
        return act("await",
                   f"Root (the integration line) voices order {rel} ({len(op['takes'])} take(s), at most "
                   f"{op['max_credits']} credits): {cli.PROG} eleven reserve --ledger <elevenlabs-ledger.json> --plan "
                   f"{root / tp} --scripts <scripts> --remaining <credits left> --order {root / rel}; then issue, "
                   f"generate and settle each take, and {cli.PROG} import-take {op['target']} --root {root} --manifest "
                   f"{root / tp} --scripts <scripts> --audio <audio> --engine elevenlabs --model eleven_v3 "
                   f"--eleven-ledger <elevenlabs-ledger.json>{redo}. make never reserves, issues, settles or imports",
                   order_path=rel, order_sha256=op["order_sha256"])

    job = cli._latest_job(rec, "narration", target)
    mine = [d for d, _ in narrorder.read_all(root) if d.get("target") == target]
    # 2. no job and no order: the first pass of every take, within the room
    if job is None:
        if mine:
            return act("await", f"Every order of {target} is voiced and filed, but {target} has no live narration job "
                                f"(retired or made stale): root decides; make orders no new first pass over it",
                       orders=[d["n"] for d in mine])
        entries = _plan_entries(plan)
        chars = sum(e["chars"] for e in entries)
        rm = narrbudget.room(budget_rec or rec, root, lang, ledger_path, monthly)
        ok = narrbudget.approved(budget_rec or rec, lang)
        if ok is None or rm["room"] < chars:
            return act("requote",
                       f"The approved narration credits leave {rm['room']} of the {chars} the first pass of {target} "
                       f"needs (short by {max(0, chars - rm['room'])}): the owner reads the quote "
                       f"({cli.PROG} make-quote --root {root}) and decides a raised one: {cli.PROG} make-quote --root "
                       f"{root} --record --sha <sha of the printed quote> --by <owner> --quote \"<the owner's words>\"",
                       room=rm, chars=chars)
        doc = narrorder.build(root, lang, role, target, "first", pp,
                              [{"take_id": e["take_id"], "round": 1, "reason": "first"} for e in entries], None, rm,
                              ok["quote_sha256"], _pauses(rec, root))
        return act("order", f"make writes the first narration order of {target}: {len(entries)} take(s), {chars} "
                            f"characters, at most {doc['max_credits']} credits", order=doc, room=rm, chars=chars,
                   takes=[e["take_id"] for e in entries])
    jid = job["job_id"]
    base["job"] = jid

    # 10 (checked before any spend). the owner's approval of exactly the current takes is in force: done
    pv = cli._approved_voice(rec, root, target)
    if pv is not None and pv.get("ok"):
        return None

    # 4. the score of the current takes
    try:
        st = cli._quality_state(rec, job)
    except (ValueError, OSError, cli.Stop):
        st = {"fresh": False}
    score_argv = ["score", jid, "--root", str(root)]
    try:
        takes = cli._takes_now(rec, job)
    except (ValueError, OSError, KeyError, cli.Stop):
        takes = "of exactly these takes"
    g3 = (f"An independent reviewer that did not make the narration takes of {jid} checks them and records it "
          f"({indreview.DIR}/*.json, {indreview.SCHEMA}, subject narration_takes; {jid}: narration_takes {takes}); "
          f"no person is asked to listen")
    if st is None:   # a job the quality gate does not hold: the independent review alone
        return act("listen", g3, gate="G3")
    if not st.get("fresh"):
        return act("score", f"make scores the current takes of {jid}", argv=score_argv)
    score, result = st["score"], st["result"]
    base["score"] = score

    # 5. the words check, only with an asr rate (root's R9): its transcripts come from the operator's words cell
    words = None
    if words_due(rates):
        if not words_path(root, jid).is_file():
            return act("words", f"The operator runs the words cell over the takes of {jid} and files "
                                f"{words_path(root, jid).relative_to(root).as_posix()}; the words check is NOT RUN until then")
        words = _words(rec, root, job, plan, target)
        if words is None:
            return act("words", f"The operator files a readable {words_path(root, jid).relative_to(root).as_posix()} "
                                "(the words check is NOT RUN on an unreadable file)")

    # 6-8. the takes to voice again, below the take cap and within the approved room
    vc = st.get("voicecheck") or {}
    passed = quality.passed(score)
    accepted = bool(st.get("accepted"))
    want = {} if accepted else redo_takes(rec, job, result, words, voicecheck=vc)
    if passed and not accepted:   # a passing score is not voiced again for its flags; words and voicecheck still are
        want = {t: {c for c in cats if c == "words" or c.startswith("voicecheck-")} for t, cats in want.items()}
        want = {t: c for t, c in want.items() if c}
    entries = {e["take_id"]: e for e in _plan_entries(plan)}
    due, capped, unledgered = [], [], []
    for tid in [e["take_id"] for e in _plan_entries(plan)] + sorted(set(want) - set(entries)):
        if tid not in want:
            continue
        if tid not in entries:
            unledgered.append(tid)
            continue
        made = _generated(ledger_rows, plan, entries[tid])
        if made < 1:
            unledgered.append(tid)          # no generated take on the ledger: reserve would refuse a redo of it
        elif made + 1 > eleven.MAX_ROUND:
            capped.append(tid)              # the take cap: a review decides
        else:
            due.append((tid, made + 1))
    listen_lines = [f["unit_key"] for f in result["flagged"] if f.get("action") == "listen"]
    detail = {"capped": capped, "unledgered": unledgered, "listen": listen_lines}
    unordered = []
    if due:
        ok = narrbudget.approved(budget_rec or rec, lang)
        rm = narrbudget.room(budget_rec or rec, root, lang, ledger_path, monthly)
        # automatic redo spends only within an owner-approved redo share (rates.json eleven_redo_share, decided in G2)
        share = ok is not None and (ok.get("reserve") or 0) > 0
        avail = rm["room"] if share else 0
        picked, used = [], 0
        for tid, rnd in due:
            c = entries[tid]["chars"]
            if avail > 0 and used + c <= avail:
                picked.append({"take_id": tid, "round": rnd, "reason": _reason(want[tid])})
                used += c
            else:
                unordered.append(tid)
        detail.update(room=rm, unordered=unordered, redo_share=share)
        if picked:
            doc = narrorder.build(root, lang, role, target, "redo", pp, picked, jid, rm, ok["quote_sha256"],
                                  _pauses(rec, root))
            return act("redo", f"make writes a redo order of {target}: {len(picked)} take(s), {used} characters, at "
                               f"most {doc['max_credits']} credits"
                               + (f"; not ordered (no room left): {', '.join(unordered)}" if unordered else ""),
                       order=doc, takes=[p["take_id"] for p in picked], **detail)

    # nothing is voiced again by make now: the owner decides
    left = unordered + capped + unledgered
    vc_left = list(vc.get("failed") or [])
    parts = []
    if unordered:
        why = ("approved credits are spent" if detail.get("redo_share") else
               "the decided quote has no owner-approved redo share (rates.json eleven_redo_share), so no credits are "
               "approved for a redo")
        parts.append(f"{why}; {len(unordered)} line(s) not voiced again ({', '.join(unordered)}); a raised quote is the "
                     f"owner's: {cli.PROG} make-quote --root {root} --record --sha <sha> --by <owner> --quote "
                     "\"<the owner's words>\"")
    if capped:
        parts.append(f"{len(capped)} take(s) at the take cap ({eleven.MAX_ROUND} takes): {', '.join(capped)}")
    if unledgered:
        parts.append(f"{len(unledgered)} take(s) with no generated take on the ledger: {', '.join(unledgered)}")
    if vc_left:
        parts.append("voicecheck failed on " + "; ".join(f"{f['take_id']} ({', '.join(f.get('failures') or [])})"
                                                        for f in vc_left)
                     + f": after listening the owner runs {cli.PROG} import-take {target} --root {root} --manifest "
                       f"{root / plan_rel} ... --accept <take_id>=\"<reason>\"")
    if vc_left or (not passed and not accepted):
        lines = sorted(set(listen_lines) | {f["unit_key"] for f in result["flagged"] if f.get("action") == "redo"})
        if not passed and not accepted:
            parts.append(f"quality {float(score):.1f}/100 is below {quality.QUALITY_MIN:g} with nothing left to voice "
                         f"again (lines {', '.join(lines) or 'none'}); {_owner_listen_cmds(root, score)}")
        return act("accept", "The owner decides the narration of " + f"{jid}: " + "; ".join(parts) + ". make "
                   "accepts and approves nothing", lines=lines, **detail)
    # 9. the owner's listen, G3 (a passing or owner-accepted score; the flagged and capped lines are named)
    note = "; ".join(parts)
    return act("listen", g3 + (f" ({note})" if note else ""), gate="G3", not_voiced=left, **detail)
