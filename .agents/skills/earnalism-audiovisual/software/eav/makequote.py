"""`eav make` whole-run quote (`<root>/make/quote.json`, schema eav.make-quote/1): what the title will cost before the
owner decides G2. Every figure is read from an existing estimator or cap file; nothing here prices anything itself:

* GPU: `cli._film_estimate` itself (same function, config and sha as `film-estimate`), over the film's measured timing
  files when every scene has one, else over a provisional timing (`provisional_timing`) and labelled so;
* Modal US$ and Colab CU: `filmestimate.split` against `budget.modal_caps` (rates.json) and `budget.title_cap`
  (title-caps.json) / `budget.MONTH_CAP`, with the spend the pinned allowance ledger records;
* ElevenLabs credits: the characters `eleven.scene_text` gives (one credit per character, tags aside) against
  `eleven.MONTHLY_CREDITS`, `eleven.FLOOR` and the credit ledger;
* P3 inputs (`inputs`): the style pack, the cast and the score arc as the owner CONFIRMED them (makeinputs.resolved_doc),
  else as proposed and marked `confirmed: false`. A confirmed cast is split per voice by autocast.credits_by_voice (the
  sum is `eleven.credits`); a confirmed arc on the `ace-step` route is priced by scorearc.music_jobs, the one function
  the build calls, and split after the films on the title's remaining Modal room (filmestimate.split); `vcsl` and
  `existing` price 0. An unconfirmed input prices nothing and the quote says so. A title with no proposal and no
  confirmation has no `inputs` key at all: its quote, and so its sha256, is byte-identical to the one before P3.
* P6 (root ruling F6), only on a title marked `make/p6_aware`: the Modal figure is an upper bound on what the router can
  reserve. Every planned job (the films' and the arc's music) is split and priced at its worst case
  (filmestimate.router_worst_usd, the figure orchestrate.choose_route admits and modal-request reserves), each film
  carries `worst_usd` (its jobs' worst case plus the reserve) beside its R1-minimum figure (kept for information, with
  the sha film-estimate binds), the cap check is against the worst case, and the films' own Modal rows so far
  (cli._film_modal_usd: pending and settled) are taken out of the title's spend before the split and out of the figure
  after it, so a quote taken after spending never counts them twice and never goes below 0. Once every scene's shot plan
  of a film is approved, the film carries `shotplan`: its paid jobs re-priced on the approved plans at the router's
  worst case, routed, with `fits` and what to `cut` (drift reopens G2 above the decided figure; `refusal` names the cuts
  when they do not fit the caps). A title without the marker keeps its pre-P6 numbers, so its quote and sha256 are
  byte-identical.

`quote` reads and never writes; only `write` writes. The quote carries no clock reading, so the same record, rates and
ledgers give the same `sha256` (the digest the owner records with `make-quote --record`)."""
import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path

from . import autocast, budget, cli, eleven, filmestimate, langtext, makeinputs, makestate, scorearc, shotplan, text
from .record import Record, sha256_file

SCHEMA = "eav.make-quote/1"
AI_LABEL = makestate.AI_LABEL
PENDING = "pending_p4"
P6_AWARE_EVENT = ("make", "p6_aware")   # journalled by make on a title's first run (make._mark_p6_aware)
REDO_SHARE_KEY = "eleven_redo_share"   # rates.json, optional and the owner's: the redo credits as a share of a language's first pass


def path(root) -> Path:
    return Path(root) / "make" / "quote.json"


def redo_reserve(credits, rates) -> int | None:
    """The redo credits the owner's rates.json share sets aside for `credits` first-pass credits: ceil(credits * share).
    None when rates.json has no `eleven_redo_share` (no automatic redo credits then); ValueError naming rates.json when
    the value is not a number from 0 to 1. The share is never typed in code."""
    if not isinstance(rates, dict) or REDO_SHARE_KEY not in rates:
        return None
    share = rates[REDO_SHARE_KEY]
    if isinstance(share, bool) or not isinstance(share, (int, float)) or not 0 <= share <= 1:
        raise ValueError(f"rates.json {REDO_SHARE_KEY} must be a number from 0 to 1 (the redo credits as a share of the "
                         f"first pass); got {share!r}")
    return math.ceil(credits * share)


def provisional_timing(scene_text: str, cps: float) -> dict:
    """A stand-in for a scene's measured timing before narration exists: one entry per clause of `text.sentences`, each
    lasting len(clause) / cps seconds, one after the other. The shape `cli._film_estimate` reads from a timing file."""
    if not cps > 0:
        raise ValueError(f"characters per second must be positive, not {cps!r}")
    rows, t = [], 0.0
    for clause in text.sentences(scene_text):
        end = round(t + len(clause) / cps, 3)
        rows.append({"start": round(t, 3), "end": end, "text": clause})
        t = end
    return {"timing": rows, "length_s": round(t, 3)}


# ------------------------------------------------------------------------------------------------ small readers
def p6_aware(rec) -> bool:
    """The title carries the P6 marker (make/p6_aware): its quote prices the router's worst case (see the module doc)."""
    return rec is not None and any((e["stage"], e["result"]) == P6_AWARE_EVENT for e in rec.data["events"])


def _own_spent(rec, ledger, films: int, title_spent: float) -> float:
    """US$ of the films' own Modal rows so far (cli._film_modal_usd of each film: its stills, film_clips and music jobs,
    pending at their worst case and settled at what they cost), never more than the title's spend that holds them."""
    own = sum(cli._film_modal_usd(rec, ledger, cli._film_target(i)) for i in range(1, films + 1))
    return max(min(own, title_spent), 0.0)


def approved_plans(rec, film_no: int):
    """{scene: approved shot plan} of film `film_no` once the reviewer has approved every scene's shot plan
    (shotplan.require_approved, the R11 refusal the build calls), else None (the shot-plan approval point not reached)."""
    film_dir = rec.root / "film" / cli._film_target(film_no)
    plans = {}
    for sc in cli._plan(rec)["plan"]["films"][film_no - 1]["scenes"]:
        try:
            plans[sc["scene_id"]] = shotplan.require_approved(film_dir, sc["scene_id"])
        except (shotplan.NotApproved, OSError, ValueError, KeyError, TypeError):
            return None
    return plans


def _plans_estimate(rec, film_no, plans, rates, cfg, takes):
    # hosted shots (references/hosted-clips.md) are not Wan: they add no CU or Modal US$ here, their credits are capped on import;
    # sketch shots are drawn locally (0 CU, no still)
    return filmestimate.estimate(plans, rates, cli.stills_candidates(rec.root, cfg), cli.FILM_ESTIMATE_WAN_RES,
                                 takes, film=film_no, slug=rec.data["title_slug"], worst=True)


def shotplan_estimate(rec, film_no: int, rates: dict, cfg: dict, takes: int = filmestimate.WAN_TAKES):
    """The film's paid jobs as the approved shot plans would build them (filmestimate.estimate over the approved plans,
    the build's candidates per shot, each Wan shot at its own wan_res and `takes` full chains: the decided first pass's
    takes), each job at its router worst case (worst=True), or None before every scene's shot plan is approved.
    ValueError as estimate raises it (a Wan chain alone overruns a session: the build refuses it too)."""
    plans = approved_plans(rec, film_no)
    if plans is None:
        return None
    return _plans_estimate(rec, film_no, plans, rates, cfg, takes)


def _routed(est, reserve, room):
    """filmestimate.split of `est`'s jobs at their worst case and `reserve`, against `room` US$ of Modal: the route the
    router takes (a job on Modal while its worst case fits, the rest on Colab; owner, 30 Nov: "Keep the caps; rest on
    Colab")."""
    return filmestimate.split({"jobs": [{**j, "usd": j["worst_usd"]} for j in est["jobs"]], "reserve": reserve}, room)


def _cuts(rec, film_no, plans, rates, cfg, takes, fits) -> list:
    """What to cut from the approved plans so the film's paid jobs fit the caps (`fits(estimate) -> bool`): the Wan
    clips first, the shot with the most clips first (its still is kept), then, if that is not enough, the last shots
    of the longest scenes. Short and concrete; the reviewer re-approves whatever plan the owner keeps."""
    plans = {sid: {**sp, "shots": [dict(s) for s in sp["shots"]]} for sid, sp in plans.items()}
    clips = {sid: shotplan.wan_clips_needed(sp) for sid, sp in plans.items()}
    wan = sorted(((clips[sid].get(s["n"], 0), sid, s) for sid, sp in plans.items() for s in sp["shots"]
                  if s["motion"] == "wan"), key=lambda x: (-x[0], x[1], x[2]["n"]))
    out, dropped = [], []

    def ok():
        try:
            return fits(_plans_estimate(rec, film_no, plans, rates, cfg, takes))
        except ValueError:
            return False
    for _, sid, s in wan:
        if ok():
            break
        s["motion"], s["wan_res"] = "static", None
        dropped.append(f"{sid}-{s['n']}")
    if dropped:
        out.append(f"drop the Wan clip of shot(s) {', '.join(dropped)} (each keeps its still)")
    cut = 0
    while not ok():
        sid = max(plans, key=lambda k: (len(plans[k]["shots"]), k))
        if len(plans[sid]["shots"]) <= 1:
            out.append("the stills alone do not fit: no cut of the approved plans makes them fit")
            return out
        plans[sid]["shots"].pop()
        cut += 1
    if cut:
        total = sum(len(sp["shots"]) for sp in plans.values()) + cut
        out.append(f"plan at least {cut} fewer shot(s) ({total} approved; the longest scenes first)")
    return out


def _month(now) -> str:
    n = now() if callable(now) else now
    return (n or datetime.now(timezone.utc)).strftime("%Y-%m")


def _norm(t) -> str:
    return " ".join(str(t or "").split())


def _narrator_cps(lang: str):
    """(cps, where it came from): the narrator's measured cps in the voice roster when it has one, else eleven.CPS."""
    try:
        return eleven.narrator_cps(lang), f"voices-elevenlabs.json {lang} narrator cps"
    except ValueError:
        return float(eleven.CPS), "eleven.CPS"


def _frames(doc: dict, config: dict, label: str):
    """({title, author, closing}, [what is missing]) of the spoken frames: the title and author as the export names them
    (else orchestrate.json), the closing words only as given (export or orchestrate.json), never invented."""
    units = doc.get("units") or []
    first = units[0] if units and isinstance(units[0], dict) else {}
    got = {"title": doc.get("title") or first.get("title") or config.get("title"),
           "author": doc.get("author") or first.get("author") or config.get("author"),
           "closing": doc.get("closing") or config.get("closing")}
    out = {k: _norm(v) for k, v in got.items() if _norm(v)}
    return out, [f"{label} {k}" for k in eleven.FRAME_UNITS if k not in out]


def _first_pass_frames(tr: dict) -> dict:
    """The spoken frames of a derived language exactly as its child's split-takes voices them: the title and author of
    translations[lang] (else its first unit's), the closing only as translations[lang] gives it (make._child_config
    passes nothing else), each as given (no normalisation: split-takes bills them so)."""
    units = tr.get("units") or []
    first = units[0] if units and isinstance(units[0], dict) else {}
    got = {"title": tr.get("title") or first.get("title"), "author": tr.get("author") or first.get("author"),
           "closing": tr.get("closing")}
    return {k: str(v) for k, v in got.items() if str(v or "").strip()}


def derived_first_pass(source: dict, plan: dict, lang: str) -> int:
    """The characters the first-pass orders of derived language `lang` carry, summed over the films: the takes
    eleven.scene_takes cuts from langtext.derived_plan (the plan lang-root writes; whole takes, block joins inside a take
    counted and the whitespace between two takes not, as narrorder orders them) at the narrator's measured cps, plus the
    spoken frames each film's takes plan repeats. Without a measured cps the scene text is counted whole (never fewer
    characters than any cut). langtext.Unaligned when the text cannot be laid onto the plan; no cast in a child root."""
    tr = langtext.translation(source, lang)
    dplan = langtext.derived_plan(plan, tr, lang)
    frames = sum(len(v) for v in _first_pass_frames(tr).values())
    try:
        cps = eleven.narrator_cps(lang)
    except ValueError:
        cps = None
    total = 0
    for f in dplan["plan"]["films"]:
        for sc in f["scenes"]:
            total += (len(eleven.scene_text(sc, lang)[0]) if cps is None else
                      sum(t["chars"] for t in eleven.scene_takes(sc, lang, {}, lambda p: "narrator", cps)))
        total += frames
    return total


def _langs(codes, source_lang) -> list:
    out = list(dict.fromkeys(str(c) for c in codes or []))
    if source_lang and source_lang not in out:
        out.insert(0, source_lang)
    return out


# ------------------------------------------------------------------------------------------------ the P3 inputs
ZERO_SPLIT = {"modal_usd": 0.0, "modal_jobs": 0, "colab_cu": 0.0, "colab_jobs": 0, "reserve_on_modal_usd": 0.0}
BASIS_LOCAL, BASIS_PAID, BASIS_EXISTING = "local VCSL, 0 CU", "rates.json music (ESTIMATE)", "existing music, 0 CU"
BASIS_NONE = "not confirmed: nothing priced"
CAST_NOT_CONFIRMED = "cast not confirmed: ElevenLabs credits for the cast are not priced"
NOT_CONFIRMED = {"cast": CAST_NOT_CONFIRMED,
                 "score": "score arc not confirmed: its ace-step music is not priced"}


def _slot(rec, root, slot):
    """(document, confirmed): the confirmed document with the owner's `chosen` applied, else the current proposal, else
    (None, False)."""
    doc = makeinputs.resolved_doc(rec, root, slot)
    if doc is not None:
        return doc, True
    return makeinputs.read_proposal(root, slot)[0], False


def _pack_entry(doc, confirmed):
    if doc is None:
        return None
    p = doc.get("proposed") or {}
    return {"id": p.get("pack"), "version": (p.get("definition") or {}).get("version"), "sha256": p.get("sha256"),
            "confirmed": confirmed}


def _inputs(rec, root, plan, rates, priced, modal_left, missing, worst=False, modal_left_min=0.0):
    """(inputs, music) for the quote, or (None, None) when the title has no proposal and no confirmation of any P3
    input. `music` carries the arc's priced split and its totals for the caller's cap sums; `missing` is extended with
    what an unconfirmed input leaves unpriced. `worst` (P6): the arc's jobs are split at their worst case, the score
    carries `worst_usd`, and music["minimum"] is what the same jobs put on Modal at their estimate against
    `modal_left_min` (for information)."""
    pack_doc, pack_ok = _slot(rec, root, "style_pack")
    cast_doc, cast_ok = _slot(rec, root, "cast")
    arc_doc, arc_ok = _slot(rec, root, "score_arc")
    if pack_doc is None and cast_doc is None and arc_doc is None:
        return None, None
    # cast: per-voice credits of the confirmed cast only (autocast.credits_by_voice, the function the build uses)
    cast = None
    if cast_doc is not None:
        cast = {"sha256": makeinputs.sha256_doc(cast_doc), "confirmed": cast_ok, "voices": []}
        if cast_ok:
            body = cast_doc["proposed"] if (cast_doc.get("proposed") or {}).get("source") == "existing" else cast_doc
            try:
                cast["voices"] = autocast.credits_by_voice(root, body, priced)
            except ValueError as e:
                missing.append(f"the confirmed cast cannot be priced: {e}")
    if not cast or not cast["confirmed"]:
        missing.append(NOT_CONFIRMED["cast"])
    # score arc: music jobs through scorearc.music_jobs (shared with the build), only for the confirmed arc
    music = {"split": dict(ZERO_SPLIT), "cu_all": 0.0, "seconds": 0.0, "minimum": 0.0}
    score = None
    if arc_doc is not None:
        arc = makeinputs.resolved(rec, root, "score_arc") if arc_ok else {k: v for k, v in arc_doc.items()}
        route = arc.get("route")
        # the build's own call, with the worst case asked for only on a P6 quote (the same arguments otherwise)
        jobs = (scorearc.music_jobs(arc, plan, rates, worst=True) if worst else scorearc.music_jobs(arc, plan, rates)) \
            if arc_ok else []
        if jobs:
            nothing = {"usd": 0.0, "cu": 0.0}
            routed = [{**j, "usd": j["worst_usd"]} for j in jobs] if worst else jobs
            sp = filmestimate.split({"jobs": routed, "reserve": nothing}, modal_left)
            music = {"split": sp, "cu_all": sum(j["cu"] for j in jobs), "seconds": sum(j["seconds"] for j in jobs),
                     "minimum": filmestimate.split({"jobs": jobs, "reserve": nothing}, modal_left_min)["modal_usd"]
                     if worst else 0.0}
        basis = (BASIS_NONE if not arc_ok else BASIS_PAID if route == scorearc.ROUTE_PAID
                 else BASIS_EXISTING if route == scorearc.ROUTE_EXISTING else BASIS_LOCAL)
        score = {"sha256": makeinputs.sha256_doc(arc_doc), "confirmed": arc_ok, "route": route, "jobs": len(jobs),
                 "usd": round(sum(j["usd"] for j in jobs), 4), "cu": round(music["cu_all"], 3), "basis": basis,
                 "split": music["split"]}
        if worst:
            score["worst_usd"] = round(sum(j["worst_usd"] for j in jobs), 4)
        if not arc_ok and route == scorearc.ROUTE_PAID:
            missing.append(NOT_CONFIRMED["score"])
    return {"style_pack": _pack_entry(pack_doc, pack_ok), "cast": cast, "score": score}, music


# ------------------------------------------------------------------------------------------------ the quote
def quote(root, langs, rates_path, *, eleven_ledger, monthly_credits=None, config=None, now=None) -> dict:
    """The whole-run quote of the title at `root` for `langs`. ValueError (naming the file or key) when rates.json lacks
    a measured rate or a cap; nothing is defaulted and nothing is written."""
    root = Path(root)
    rec = Record.load(root)
    plan = cli._plan(rec)
    cfg = config if config is not None else cli._title_config(root)
    rates = cli._json(rates_path)
    slug, edition = rec.data["title_slug"], rec.data["source"].get("edition_id")
    src_lang = plan["language"]
    try:
        source = cli._json(root / "source.json")
    except (OSError, ValueError):
        source = {}
    month = _month(now)
    missing = []

    # --- ElevenLabs credits, per language
    frames, gone = _frames(source, cfg, src_lang)
    missing += [f"the spoken {m}" for m in gone]
    scenes = [sc for f in plan["plan"]["films"] for sc in f["scenes"]]
    source_credits = sum(len(eleven.scene_text(sc, src_lang)[0]) for sc in scenes) \
        + sum(len(v) for v in frames.values())
    rows = []
    for lang in _langs(langs, src_lang):
        if lang == src_lang:
            rows.append({"lang": lang, "role": "source", "ai_translation": False, "label": None,
                         "credits": source_credits})
            continue
        doc = langtext.translation(source, lang)
        row = {"lang": lang, "role": "translation", "ai_translation": True, "label": AI_LABEL}
        if doc is None:
            row.update(credits=None, status=PENDING)
            missing.append(f"the {lang} text (the AI translation, P4): its credits are not quoted")
            rows.append(row)
            continue
        try:   # exactly what the child's first-pass orders will carry (one visual set: no picture is priced here)
            row["credits"] = derived_first_pass(source, plan, lang)
        except langtext.Unaligned as e:
            row.update(credits=None, status="unaligned")
            missing.append(f"the {lang} text cannot be laid onto the source plan ({e}): its credits are not quoted")
        else:
            missing += [f"the spoken {m}" for m in _frames(doc, {}, lang)[1]]
        rows.append(row)
    credits = sum(r["credits"] for r in rows if r["credits"] is not None)
    for r in rows:   # the owner's redo share (rates.json), only when it has one: no key, no change to the quote
        res = None if r["credits"] is None else redo_reserve(r["credits"], rates)
        if res is not None:
            r["reserve"] = res
    monthly = eleven.MONTHLY_CREDITS if monthly_credits is None else monthly_credits
    st = eleven.status(eleven_ledger)
    used = eleven._this_month_usage(eleven._load(eleven_ledger)["rows"])
    available = monthly - (used or 0) - st["open_chars"] - eleven.FLOOR
    el = {"credits": credits, "basis": "untagged_chars", "monthly": monthly, "used_this_month": used or 0,
          "used_known": used is not None, "open": st["open_chars"], "floor": eleven.FLOOR, "available": available,
          "fits": credits <= available}
    if any("reserve" in r for r in rows):
        reserve = sum(r.get("reserve", 0) for r in rows)
        el.update(reserve=reserve, with_reserve=credits + reserve, fits=credits + reserve <= available)

    # --- the films: the real estimate, on measured or provisional timing
    cps, cps_source = _narrator_cps(src_lang)
    ledger = cli._estimate_ledger(rec)
    caps = budget.modal_caps(rates, slug, budget.known_title_slugs(ledger.path.parent))
    title_spent = ledger.modal_title_usd(slug, edition)
    month_spent = ledger.modal_spent(month)
    p6 = p6_aware(rec)
    own = _own_spent(rec, ledger, len(plan["plan"]["films"]), title_spent) if p6 else 0.0
    left = max(caps["title"] - (title_spent - own), 0.0)   # P6: the films' own rows are re-priced below, not counted twice
    left_min, minimum = left, 0.0
    films, ests, splits, modal_usd = [], [], [], 0.0
    approved = []   # P6: (row, approved estimate or the reason it cannot be priced, the film's Modal room, its reserve)
    for i, f in enumerate(plan["plan"]["films"], 1):
        room = left
        film_dir = rec.root / "film" / cli._film_target(i)
        docs = {sc["scene_id"]: provisional_timing(eleven.scene_text(sc, src_lang)[0], cps)
                for sc in f["scenes"] if not cli._timing_path(film_dir, sc["scene_id"]).is_file()}
        empty = [s for s, d in docs.items() if not d["timing"]]
        if empty:
            raise ValueError(f"{cli._film_target(i)}: scene(s) {', '.join(empty)} have no narrated text to time")
        est = cli._film_estimate(rec, i, rates, docs=docs or None, cfg=cfg, worst=p6)
        if p6:   # routed and priced at the router's worst case; the R1-minimum split is for information only
            full, est = est, filmestimate.without_worst(est)
            sp = filmestimate.split(filmestimate.at_worst(full), left)
            sp_min = filmestimate.split(est, left_min)
            left_min = max(left_min - sp_min["modal_usd"] - sp_min["reserve_on_modal_usd"], 0.0)
            minimum += sp_min["modal_usd"] + sp_min["reserve_on_modal_usd"]
        else:
            sp = filmestimate.split(est, left)
        used_modal = sp["modal_usd"] + sp["reserve_on_modal_usd"]
        left = max(left - used_modal, 0.0)
        modal_usd += used_modal
        ests.append(est)
        splits.append(sp)
        row = {"film": i, "basis": "provisional" if docs else "measured", "priced": not est["infeasible"],
               "estimate_sha256": filmestimate.sha256(est), "figure_usd": est["figure_usd"],
               "figure_cu": est["figure_cu"], "split": sp}
        if p6:
            row["worst_usd"] = round(full["worst_usd"] + est["reserve"]["usd"], 4)
            if not docs and not est["infeasible"]:   # the shot-plan approval point: re-price on the approved plans
                try:
                    ap = shotplan_estimate(rec, i, rates, cfg, est["takes"])
                except ValueError as e:
                    ap = str(e)
                if ap is not None:
                    approved.append((row, ap, room, est))
        if docs:
            row.update(cps=cps, cps_source=cps_source)
        films.append(row)
        if est["infeasible"]:
            why = "not priced until timing is measured" if docs else "not priced"
            missing.append(f"film figure: {why} ({cli._film_target(i)}: no shot plan meets R1-R3 and R12 in scene(s) "
                           f"{', '.join(est['infeasible'])}; their GPU cost is not counted)")

    # --- the owner's confirmed P3 inputs: the pack, the cast per voice, the arc's music (after the films, same caps)
    inputs, music = _inputs(rec, root, plan, rates, [r["lang"] for r in rows if r["credits"] is not None], left, missing,
                            worst=p6, modal_left_min=left_min)
    if inputs is not None:
        modal_usd += music["split"]["modal_usd"] + music["split"]["reserve_on_modal_usd"]
        minimum += music["minimum"]

    # --- caps and spend
    worst_usd = modal_usd
    if p6:   # what is still to reserve: the worst case less the films' own rows so far, never below 0
        modal_usd = max(worst_usd - own, 0.0)
    modal = {"usd": round(modal_usd, 4), "title_cap": caps["title"], "title_spent": round(title_spent, 4),
             "month_cap": caps["month"], "month_spent": round(month_spent, 4),
             "fits": title_spent + modal_usd <= caps["title"] + 1e-9 and month_spent + modal_usd <= caps["month"] + 1e-9}
    if p6:
        modal.update(worst_usd=round(worst_usd, 4), own_spent=round(own, 4), minimum_usd=round(minimum, 4))
    t_cap = budget.title_cap(ledger.path, slug, ledger.caps)
    t_used = cli._title_spent(ledger, rec)
    m_used = ledger.spent(None, month, colab_only=True)
    colab_cu = round(sum(s["colab_cu"] for s in splits) + (music["split"]["colab_cu"] if inputs is not None else 0.0), 3)
    over = cli._cu_over({"figure_cu": sum(e["figure_cu"] for e in ests) + (music["cu_all"] if inputs is not None else 0.0)},
                        {"colab_cu": colab_cu},
                        t_cap - t_used, budget.MONTH_CAP - m_used)
    colab = {"cu": colab_cu, "title_cap": t_cap, "title_used": round(t_used, 3), "month_cap": budget.MONTH_CAP,
             "month_used": round(m_used, 3), "fits": not over}
    for row, ap, room, est in approved:   # P6: the re-price at the shot-plan approval point, beside the decided figure
        own_film = cli._film_modal_usd(rec, ledger, cli._film_target(row["film"]))

        def fits(a, room=room, est=est, own_film=own_film):
            sp = _routed(a, est["reserve"], room)
            over_cu = cli._cu_over({"figure_cu": a["cu"] + est["reserve"]["cu"]}, sp, t_cap - t_used,
                                   budget.MONTH_CAP - m_used)
            modal_part = sp["modal_usd"] + sp["reserve_on_modal_usd"]
            return not over_cu and month_spent + max(modal_part - own_film, 0.0) <= caps["month"] + 1e-9
        if isinstance(ap, str):   # a Wan chain the build would refuse: nothing is priced and nothing fits
            row["shotplan"] = {"priced": False, "why": ap, "fits": False, "cut": [ap]}
            continue
        sp = _routed(ap, est["reserve"], room)
        ok = fits(ap)
        row["shotplan"] = {
            "priced": True, "worst_usd": round(ap["worst_usd"] + est["reserve"]["usd"], 4),
            "jobs_worst_usd": ap["worst_usd"], "reserve_usd": est["reserve"]["usd"], "shots": ap["shots"],
            "wan_shots": ap["wan_shots"], "wan_clips": ap["wan_clips"], "takes": ap["takes"],
            "estimate_sha256": filmestimate.sha256(filmestimate.without_worst(ap)), "split": sp, "fits": ok,
            "cut": [] if ok else _cuts(rec, row["film"], approved_plans(rec, row["film"]), rates, cfg, ap["takes"], fits)}
    gpu_s = sum(j["seconds"] for e in ests for j in e["jobs"]) + (music["seconds"] if inputs is not None else 0.0)
    q = {"schema": SCHEMA, "title_slug": slug, "edition_id": edition,
         "source_sha256": rec.data["source"].get("export_sha256") or sha256_file(root / "source.json"),
         "langs": rows, "month": month, "eleven": el, "films": films, "modal": modal, "colab": colab,
         "wall_hours": round(gpu_s / 3600 + credits / cps / 3600, 2), "complete": not missing, "missing": missing}
    if inputs is not None:
        q["inputs"] = inputs
    q["sha256"] = sha256(q)
    return q


def sha256(q: dict) -> str:
    body = {k: v for k, v in q.items() if k != "sha256"}
    return hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def write(root, q: dict) -> Path:
    if q.get("schema") != SCHEMA or q.get("sha256") != sha256(q):
        raise ValueError("not a whole-run quote, or its sha256 does not cover its content; build it with quote()")
    p = path(root)
    makestate._atomic_write(p, json.dumps(q, indent=2, ensure_ascii=False, sort_keys=True) + "\n")
    return p


# ------------------------------------------------------------------------------------------------ the printed quote
UNPRICED = "not priced until timing is measured"


def unpriced(q: dict) -> list:
    """The film numbers of `q` with no price (no plan meets the rules): their stored figure is a numeric 0 that is
    never shown to the owner as a price."""
    return [f["film"] for f in q.get("films") or [] if f.get("priced") is False]


def film_line(f: dict) -> str:
    """One film as printed for the owner: its figure, or, with no price, that it is not priced (never US$0 / 0 CU)."""
    if f.get("priced") is False:
        return f"Film {f['film']} (Modal/Colab): " + (UNPRICED if f["basis"] == "provisional" else "not priced: no shot "
                                                      "plan meets R1-R3 and R12, see INCOMPLETE")
    how = (f"provisional timing at {f['cps']:g} characters per second ({f['cps_source']}): the measured figure "
           "comes after narration" if f["basis"] == "provisional" else "measured timing")
    sp = f["split"]
    if "worst_usd" in f:   # P6: the decided figure bounds what the router may reserve
        return (f"Film {f['film']}: Modal worst case US${f['worst_usd']:.2f} incl. reserve (the most the router may "
                f"reserve for the planned jobs: the figure the owner decides), {how}; minimum plan "
                f"US${f['figure_usd']:.2f} / {f['figure_cu']:.1f} CU incl. reserve, for information; Modal "
                f"US${sp['modal_usd']:.2f}, Colab {sp['colab_cu']:.1f} CU at the worst case "
                f"(estimate {f['estimate_sha256'][:12]})" + shotplan_text(f))
    return (f"Film {f['film']}: figure US${f['figure_usd']:.2f} / {f['figure_cu']:.1f} CU incl. reserve, "
            f"{how}; Modal US${sp['modal_usd']:.2f}, Colab {sp['colab_cu']:.1f} CU "
            f"(estimate {f['estimate_sha256'][:12]})")


def shotplan_text(f: dict) -> str:
    """P6, at the shot-plan approval point: the re-price of the film's paid jobs on the approved shot plans, beside the
    decided figure (empty before every scene's plan is approved)."""
    sp = f.get("shotplan")
    if not isinstance(sp, dict):
        return ""
    if not sp.get("priced"):
        return f"; approved shot plans: not priced ({_norm(sp.get('why'))}): no paid job is built"
    s = sp["split"]
    return (f"; approved shot plans re-priced at the router's worst case: US${sp['worst_usd']:.2f} incl. reserve "
            f"({sp['shots']} shots, {sp['wan_shots']} Wan shot(s) / {sp['wan_clips']} clip(s) at {sp['takes']} take(s); "
            f"Modal US${s['modal_usd'] + s['reserve_on_modal_usd']:.2f}, Colab {s['colab_cu']:.1f} CU)"
            + ("" if sp["fits"] else ": over the caps, no paid job is built"))


def caps_words(q: dict) -> str:
    """P6: the hard caps that bound every later paid job, in words, with the numbers the quote read from rates.json."""
    m = q["modal"]
    return (f"Later paid jobs are bounded by the hard caps of US${m['title_cap']:.2f} per title (rates.json "
            f"modal_title_cap_usd and overrides) and US${m['month_cap']:.2f} per month (rates.json modal_month_cap_usd), "
            "whatever this quote says; they are re-priced at the router's worst case on the approved shot plans, and G2 "
            "reopens only if that is above the figure decided here (over the caps, make builds no paid job and names "
            "what to cut)")


def reprice_lines(q: dict, decided: dict | None) -> list:
    """P6: one status line per re-priced film, its approved shot plans' worst case beside the figure the owner decided
    (never a Next line; nothing before the shot-plan approval point)."""
    was = {f.get("film"): f for f in (decided or {}).get("films") or [] if isinstance(f, dict)}
    out = []
    for f in q.get("films") or []:
        sp = f.get("shotplan")
        if not isinstance(sp, dict) or not sp.get("priced"):
            continue
        w = was.get(f["film"]) or {}
        nums = [x for x in (w.get("worst_usd"), (w.get("shotplan") or {}).get("worst_usd"))
                if isinstance(x, (int, float)) and not isinstance(x, bool)]
        bound = max(nums) if nums else None
        how = ("over the caps: no paid job is built" if not sp["fits"] else "no decided figure yet" if bound is None
               else "within it" if sp["worst_usd"] <= bound + 1e-9 else "above it: G2 reopens")
        out.append(f"Film {f['film']} approved shot plans re-priced at the router's worst case: US${sp['worst_usd']:.2f} "
                   f"incl. reserve" + (f", decided US${bound:.2f}" if bound is not None else "") + f" ({how})")
    return out


REFUSED = "Make builds no paid job"


def refusal(q: dict):
    """P6: the one-line refusal when a film's approved shot plans do not fit the caps at the router's worst case (the
    jobs on Modal while they fit its title and month room, the rest on Colab within its CU caps), naming what to cut;
    None when every re-priced film fits (or none is re-priced yet)."""
    bad = [f for f in q.get("films") or [] if isinstance(f.get("shotplan"), dict) and not f["shotplan"].get("fits")]
    if not bad:
        return None
    parts = []
    for f in bad:
        sp, t = f["shotplan"], cli._film_target(f["film"])
        if sp.get("priced"):
            s = sp["split"]
            what = (f"{t}: its approved shot plans would reserve up to US${sp['worst_usd']:.2f} at the router's worst "
                    f"case (Modal US${s['modal_usd'] + s['reserve_on_modal_usd']:.2f}, Colab {s['colab_cu']:.1f} CU), "
                    "more than the caps hold")
        else:
            what = f"{t}: its approved shot plans cannot be priced ({_norm(sp.get('why'))})"
        parts.append(f"{what}; cut: {'; '.join(_norm(c) for c in sp['cut'])}")
    m, c = q["modal"], q["colab"]
    return (f"{REFUSED}: " + " | ".join(parts) + f" (Modal title cap US${m['title_cap']:.2f}, rates.json "
            f"modal_title_cap_usd; month cap US${m['month_cap']:.2f}, rates.json modal_month_cap_usd; Colab "
            f"{c['title_cap']:g} CU title, {c['month_cap']:g} CU month). The owner decides the cuts and the reviewer "
            "re-approves the shot plans (plan-shots --approve); make then re-prices them")


def _films(n: list) -> str:
    return ("film " if len(n) == 1 else "films ") + ", ".join(map(str, n))


def incomplete(q: dict) -> str:
    """While any film is unpriced the Modal and Colab totals are not figures at all (a partial sum would read as a
    price): `incomplete (film N not priced until timing is measured)`, else empty."""
    n = unpriced(q)
    return f"incomplete ({_films(n)} {UNPRICED})" if n else ""


def _pending(q: dict) -> str:
    return f"cap check pending until {_films(unpriced(q))} {'is' if len(unpriced(q)) == 1 else 'are'} priced"


def modal_total(q: dict, long: bool = True) -> str:
    """The Modal total line (after `Modal`): numbers against the caps, or `incomplete` with no number-vs-cap check."""
    m, ok = q["modal"], (lambda x: "fits" if x else "OVER")
    if incomplete(q):
        return (f"Modal: {incomplete(q)}; {_pending(q)} (title cap US${m['title_cap']:.2f} "
                f"(rates.json modal_title_cap_usd and overrides), month cap US${m['month_cap']:.2f} (rates.json "
                f"modal_month_cap_usd); US${m['title_spent']:.2f} title and US${m['month_spent']:.2f} month already spent)")
    if "worst_usd" in m:   # P6: the router's worst case, net of the films' own rows; the minimum plan is information
        net = (f"the router's worst case for the planned jobs US${m['worst_usd']:.2f}, less US${m['own_spent']:.2f} "
               f"already spent or pending on the films' own jobs; minimum plan US${m['minimum_usd']:.2f}, for "
               "information")
        if long:
            return (f"Modal: US${m['usd']:.2f} this run at the worst case ({net}), US${m['title_spent']:.2f} spent of the "
                    f"title's US${m['title_cap']:.2f} cap (rates.json modal_title_cap_usd and overrides), "
                    f"US${m['month_spent']:.2f} of the month's US${m['month_cap']:.2f} (rates.json modal_month_cap_usd): "
                    f"{ok(m['fits'])}")
        return (f"Modal US${m['usd']:.2f} this run at the worst case ({net}): title US${m['title_spent']:.2f} of "
                f"US${m['title_cap']:.2f} (rates.json modal_title_cap_usd), month US${m['month_spent']:.2f} of "
                f"US${m['month_cap']:.2f} (rates.json modal_month_cap_usd): {ok(m['fits'])}")
    if long:
        return (f"Modal: US${m['usd']:.2f} this run, US${m['title_spent']:.2f} spent of the title's US${m['title_cap']:.2f} "
                f"cap (rates.json modal_title_cap_usd and overrides), US${m['month_spent']:.2f} of the month's "
                f"US${m['month_cap']:.2f} (rates.json modal_month_cap_usd): {ok(m['fits'])}")
    return (f"Modal US${m['usd']:.2f} this run: title US${m['title_spent']:.2f} of US${m['title_cap']:.2f} "
            f"(rates.json modal_title_cap_usd), month US${m['month_spent']:.2f} of US${m['month_cap']:.2f} "
            f"(rates.json modal_month_cap_usd): {ok(m['fits'])}")


def colab_total(q: dict, long: bool = True) -> str:
    """The Colab total line, as modal_total."""
    c, ok = q["colab"], (lambda x: "fits" if x else "OVER")
    if incomplete(q):
        return (f"Colab: {incomplete(q)}; {_pending(q)} (title cap {c['title_cap']:g} CU "
                f"(title-caps.json), month cap {c['month_cap']:g} CU (budget.MONTH_CAP); {c['title_used']:g} title and "
                f"{c['month_used']:g} month CU already used)")
    if long:
        return (f"Colab: {c['cu']:.1f} CU this run, the whole figure against the title's {c['title_cap']:g} CU "
                f"(title-caps.json, {c['title_used']:g} used) and the month's {c['month_cap']:g} CU "
                f"(budget.MONTH_CAP, {c['month_used']:g} used): {ok(c['fits'])}")
    return (f"Colab CU {c['cu']:.1f} this run: title {c['title_used']:g} of {c['title_cap']:g} (title-caps.json), "
            f"month {c['month_used']:g} of {c['month_cap']:g} (budget.MONTH_CAP): {ok(c['fits'])}")


def _how(entry) -> str:
    return (f"confirmed by the owner (sha256 {entry['sha256'][:12]})" if entry["confirmed"]
            else "proposal, not confirmed")


def input_lines(q: dict) -> list:
    """The three P3 input lines (none for a title with no P3 input), each naming its source: the owner's confirmation or
    the proposal that is not one."""
    inp = q.get("inputs")
    if not inp:
        return []
    out, pack, cast, score = [], inp.get("style_pack"), inp.get("cast"), inp.get("score")
    if pack is None:
        out.append("Style pack: none proposed yet; nothing is priced from it")
    elif pack.get("id") is None:
        out.append(f"Style pack: none proposed, the owner chooses one; {_how(pack)}")
    else:
        out.append(f"Style pack: {pack['id']} version {pack['version']} (pack sha256 {pack['sha256'][:12]}), "
                   f"{_how(pack)}; it prices nothing")
    ai = {r["lang"]: r for r in q["langs"] if r.get("ai_translation")}
    if cast is None:
        out.append("Cast: none proposed yet; " + CAST_NOT_CONFIRMED)
    elif not cast["confirmed"]:
        out.append(f"Cast: proposal, not confirmed; {CAST_NOT_CONFIRMED}")
    else:
        per = ", ".join(f"{v['lang']}{' ' + AI_LABEL if v['lang'] in ai else ''} {v['label']} {v['credits']}"
                        for v in cast["voices"])
        out.append(f"Cast: {per or 'no voice'} credits per voice (AI translation rows labelled; sum "
                   f"{sum(v['credits'] for v in cast['voices'])} = the ElevenLabs total), {_how(cast)}")
    if score is None:
        out.append("Score: none proposed yet; nothing is priced from it")
    elif not score["confirmed"]:
        out.append(f"Score: {score['route']}, proposal, not confirmed; its music is not priced")
    else:
        sp = score["split"]
        out.append(f"Score: {score['route']}, {score['basis']}: {score['jobs']} music job(s) US${score['usd']:.2f} / "
                   f"{score['cu']:.1f} CU (Modal US${sp['modal_usd']:.2f}, Colab {sp['colab_cu']:.1f} CU), {_how(score)}")
    return out


def text_lines(q: dict) -> list:
    """The quote as printed for the owner: one figure per line, each with where its cap comes from."""
    e = q["eleven"]
    ok = lambda fits: "fits" if fits else "OVER"   # noqa: E731
    out = [f"Whole-run quote for {q['title_slug']} (edition {q['edition_id']}, source {q['source_sha256'][:12]}), "
           f"{q['month']} caps and spend"]
    src = next((r["lang"] for r in q["langs"] if r.get("role") == "source"), None)
    for r in q["langs"]:
        if r["credits"] is None and r.get("status") == "unaligned":
            out.append(f"ElevenLabs {r['lang']}: credits not quoted: {r['label']}, its text cannot be laid onto the "
                       "source plan (see INCOMPLETE)")
        elif r["credits"] is None:
            out.append(f"ElevenLabs {r['lang']}: credits pending (P4): {r['label']}, no {r['lang']} text exists yet")
        elif r["ai_translation"]:   # one visual set: a derived language's row is its own narration only
            out.append(f"ElevenLabs {r['lang']} ({r['label']}): {r['credits']} credits (the takes and spoken frames of "
                       f"its first pass, as its child root splits them); pictures shared with {src}: it adds US$0.00 "
                       "and 0.0 CU")
        else:
            out.append(f"ElevenLabs {r['lang']}: {r['credits']} credits (untagged characters of every scene plus "
                       "the spoken title, author and closing)")
    if "reserve" in e:
        out.append(f"ElevenLabs redo reserve: {e['reserve']} credits ({REDO_SHARE_KEY} in rates.json), {e['with_reserve']} "
                   "with the first pass; only what the owner decides here may be spent on automatic redo takes")
    out.append(f"ElevenLabs total: {e['credits']} credits against {e['available']} available ({ok(e['fits'])}): "
               f"{e['monthly']} monthly (eleven.MONTHLY_CREDITS or --monthly-credits) less {e['used_this_month']:g} used "
               f"this month, {e['open']} open reservations and the {e['floor']} floor (eleven.FLOOR)")
    for f in q["films"]:
        out.append(film_line(f))
    out.append(modal_total(q))
    if "worst_usd" in q["modal"]:   # P6: the caps bound the later paid jobs, said in words
        out.append(caps_words(q))
    out.append(colab_total(q))
    out += input_lines(q)
    out.append(f"Compute time about {q['wall_hours']:g} hours (GPU job seconds plus narration at the narrator's pace); "
               "compute time, not calendar time")
    if q["complete"]:
        out.append("Complete: every language, frame and film is priced")
    else:
        out.append("INCOMPLETE, not priced: " + "; ".join(q["missing"])
                   + ". The owner may accept an incomplete quote with --accept-incomplete")
    out.append(f"Quote sha256 {q['sha256']}")
    return out


# ------------------------------------------------------------------------------------------------ the owner's decision
EVENT = ("make", "quote_decided")


def decided(rec) -> dict | None:
    """The detail of the latest make/quote_decided event, else None."""
    found = [e["detail"] for e in rec.data["events"] if (e["stage"], e["result"]) == EVENT]
    return found[-1] if found else None


def _priced_langs(q: dict) -> list:
    return [r["lang"] for r in q["langs"] if r["credits"] is not None]


def _input_drift(was: dict, now: dict) -> list:
    """Reasons from the P3 inputs: a different confirmed style pack or cast (sha256), or a score that costs more than the
    decided one (usd or cu). An unconfirmed entry prices nothing and is no reason by itself, a decision that recorded no
    inputs stands until one is confirmed, and a cheaper score (the vcsl route, fewer jobs) keeps G2."""
    out = []
    for slot in ("style_pack", "cast"):
        a, b = (was.get(slot) or {}), (now.get(slot) or {})
        old = a.get("sha256") if a.get("confirmed") else None
        new = b.get("sha256") if b.get("confirmed") else None
        if old != new:
            out.append(f"{slot}.sha256 changed (decided {(old or 'not confirmed')[:12]}, now {(new or 'not confirmed')[:12]}): "
                       f"the confirmed {slot.replace('_', ' ')} is not the decided one")
    a, b = (was.get("score") or {}), (now.get("score") or {})
    for key, unit in (("usd", "US$"), ("cu", " CU"), ("worst_usd", "US$")):   # worst_usd: P6 quotes only
        if (b.get(key) or 0.0) > (a.get(key) or 0.0) + 1e-9:
            out.append(f"score.{key} {b[key]:g} exceeds the decided {a.get(key) or 0.0:g}"
                       f" (route {a.get('route') or 'none'} -> {b.get('route')}): the arc's music costs more")
    return out


def drift(decided: dict, q: dict) -> list:
    """One reason per item where `q` no longer fits what the owner decided: the credits or any film's figure_usd or
    figure_cu above the decided ones, or the source sha or the priced languages changed. Empty when within (a cheaper
    quote stays decided). A decision that recorded no figures fails closed: it names that and nothing is within it."""
    d = decided or {}
    out = []
    if d.get("source_sha256") != q.get("source_sha256"):
        out.append("the source changed (the sha256 of the export differs from the decided one)")
    langs = [r["lang"] for r in q.get("langs") or [] if r.get("credits") is not None]
    if sorted(d.get("langs") or []) != sorted(langs):
        out.append(f"the priced languages changed (decided {','.join(d.get('langs') or []) or 'none'}, "
                   f"now {','.join(langs) or 'none'})")
    credits = (q.get("eleven") or {}).get("credits")
    if not isinstance(d.get("credits"), (int, float)):
        out.append("the decision records no credits")
    elif isinstance(credits, (int, float)) and credits > d["credits"]:
        out.append(f"ElevenLabs credits {credits} exceed the decided {d['credits']}")
    reserve = (q.get("eleven") or {}).get("reserve")
    if isinstance(reserve, (int, float)) and reserve > (d.get("reserve") or 0):
        out.append(f"ElevenLabs redo reserve {reserve} exceeds the decided {d.get('reserve') or 0}")
    out += _input_drift(d.get("inputs") or {}, q.get("inputs") or {})
    old = {f.get("film"): f for f in d.get("films") or [] if isinstance(f, dict)}
    for f in q.get("films") or []:
        was = old.get(f.get("film"))
        if was is None:
            out.append(f"film {f.get('film')} was not in the decided quote")
            continue
        if was.get("priced") is not False and f.get("priced") is False:
            out.append(f"film {f.get('film')} is no longer priced ({UNPRICED}): the decided quote priced it, and its "
                       "figures now read zero")
        for key, unit in (("figure_usd", "US$"), ("figure_cu", " CU")):
            if not isinstance(was.get(key), (int, float)):
                out.append(f"film {f['film']}: the decision records no {key}")
            elif was.get("priced") is False and f.get("priced") is not False:
                out.append(f"film {f['film']} {key} {f[key]:g} exceeds the decided quote, which did not price film "
                           f"{f['film']} ({UNPRICED})")
            elif f[key] > was[key] + 1e-9:
                out.append(f"film {f['film']} {key} {f[key]:g} exceeds the decided {was[key]:g}")
        if "worst_usd" in f:   # P6: the decided figure is the router's worst case the owner approved
            if not isinstance(was.get("worst_usd"), (int, float)):
                out.append(f"film {f['film']}: the decision records no worst_usd (the router's worst case)")
            elif was.get("priced") is not False and f["worst_usd"] > was["worst_usd"] + 1e-9:
                out.append(f"film {f['film']} worst_usd {f['worst_usd']:g} exceeds the decided {was['worst_usd']:g} "
                           "(the router's worst case for the planned jobs)")
        sp = f.get("shotplan")
        if isinstance(sp, dict) and sp.get("priced") and sp.get("fits"):   # P6: the re-price at the shot-plan approval
            nums = [x for x in (was.get("worst_usd"), (was.get("shotplan") or {}).get("worst_usd"))
                    if isinstance(x, (int, float)) and not isinstance(x, bool)]
            bound = max(nums) if nums else 0.0
            if sp["worst_usd"] > bound + 1e-9:
                out.append(f"film {f['film']}: the approved shot plans' worst case US${sp['worst_usd']:g} exceeds the "
                           f"decided US${bound:g} (re-priced at the router's worst case at the shot-plan approval; the "
                           "decided figure no longer bounds the spend)")
    if "accepted_incomplete" in d:   # every recorded decision says it; a hand-built one that does not says nothing here
        accepted = set(d.get("accepted_missing") or [])
        for line in q.get("missing") or []:
            if line not in accepted:
                out.append(f"a missing item the decided quote did not carry: {line}")
        if not d["accepted_incomplete"] and q.get("complete") is False:
            out.append("the quote is now incomplete (not every language, frame and film is priced); the owner decided a "
                       "complete one")
    decided_fits = d.get("fits") if isinstance(d.get("fits"), dict) else {}
    for part, what in (("eleven", "ElevenLabs credits"), ("modal", "Modal spend"), ("colab", "Colab compute units")):
        if (q.get(part) or {}).get("fits") is False and decided_fits.get(part, True) is not False:
            out.append(f"{part}: {what} are OVER their cap now (they fit when the owner decided)")
    return out


def _film_hold_decisions(rec, q, rates, cfg, by, quote) -> list:
    """The owner's film-estimate decisions this quote carries: for each film priced on measured timing whose current
    estimate (cli._film_estimate, as orchestrate's hold computes it) has exactly the sha256 and the figure the quote
    embeds, the one writer cli.record_film_estimate_decision. Anything else (provisional timing, a drifted sha or
    figure) writes nothing and the film-estimate hold stays the owner's. Returns the film numbers decided."""
    done = []
    for f in q["films"]:
        if f["basis"] != "measured" or f.get("priced") is False:
            continue
        est = cli._film_estimate(rec, f["film"], rates, cfg=cfg)
        if est is None or filmestimate.sha256(est) != f["estimate_sha256"] \
                or (est["figure_usd"], est["figure_cu"]) != (f["figure_usd"], f["figure_cu"]):
            continue
        cli.record_film_estimate_decision(rec, f["film"], est, by, quote)
        done.append(f["film"])
    return done


def cmd_make_quote(args) -> int:
    """eav make-quote --root R [--rates P] [--langs a,b] [--monthly-credits N]: print the whole-run quote (read-only).
    The owner's --record --sha <sha> --by <owner> --quote "<words>" [--accept-incomplete] records the decision
    (make/quote_decided) on exactly that quote and, for each film priced on measured timing, the film-estimate decision
    (film_estimate/owner_decided, through the one writer) on its identical figure. Owner-only: make never runs it."""
    stop = cli.Stop
    rec = cli._record(args.root)
    root = rec.root
    if args.record:
        if not ((args.by or "").strip() and (args.quote or "").strip() and (args.sha or "").strip()):
            raise stop("--record is the owner's decision on the quote: it needs --sha <the quote's sha256>, "
                       "--by <owner> and --quote \"<words>\"",
                       "Add --sha, --by and --quote (the owner's own words); make never records it")
    elif args.by or args.quote or args.sha or args.accept_incomplete:
        raise stop("--sha, --by, --quote and --accept-incomplete go with --record", "Add --record, or drop them")
    cfg = cli._title_config(root)
    rates_path = args.rates or cfg.get("rates")
    if not rates_path:
        raise stop("make-quote needs the measured rates.json", "Pass --rates, or name it in orchestrate.json")
    rates = cli._json(rates_path)
    plan_lang = cli._plan(rec)["language"]
    langs = [x.strip() for x in (args.langs or plan_lang).split(",") if x.strip()]
    eled = args.eleven_ledger or cli._estimate_ledger(rec).path.parent / "elevenlabs-ledger.json"
    q = quote(root, langs, rates_path, eleven_ledger=eled, monthly_credits=args.monthly_credits, config=cfg)
    for line in text_lines(q):
        print(line)
    if not args.record:
        print(f"Next: the owner decides on this quote; owner runs: {cli.PROG} make-quote --root {root} --record --sha "
              f"{q['sha256']} --by <owner> --quote \"<the owner's words>\"")
        return 0
    if args.sha.strip() != q["sha256"]:
        raise stop(f"--sha {args.sha.strip()[:12]} is not this quote (sha256 {q['sha256'][:12]}): nothing recorded",
                   f"Read the quote above and record its sha: {cli.PROG} make-quote --root {root} --record --sha "
                   f"{q['sha256']} --by <owner> --quote \"<the owner's words>\"")
    if not q["complete"] and not args.accept_incomplete:
        raise stop("the quote is incomplete, not priced: " + "; ".join(q["missing"]) + ": nothing recorded",
                   "The owner either completes what is named, or accepts the quote as it stands with "
                   "--accept-incomplete (only the priced languages are then bound)")
    accepted = bool(not q["complete"] and args.accept_incomplete)
    by, words = args.by.strip(), args.quote.strip()
    write(root, q)
    rec.event(*EVENT, {
        "sha256": q["sha256"], "source_sha256": q["source_sha256"], "credits": q["eleven"]["credits"],
        "figure_usd": round(sum(f["figure_usd"] for f in q["films"]), 4),
        "figure_cu": round(sum(f["figure_cu"] for f in q["films"]), 3), "modal_usd": q["modal"]["usd"],
        "colab_cu": q["colab"]["cu"], "langs": _priced_langs(q),
        **({"reserve": q["eleven"]["reserve"]} if "reserve" in q["eleven"] else {}),
        "films": [{k: f[k] for k in ("film", "basis", "priced", "estimate_sha256", "figure_usd", "figure_cu", "worst_usd",
                                         "shotplan") if k in f} for f in q["films"]],
        **({"inputs": q["inputs"]} if "inputs" in q else {}),
        "fits": {part: q[part]["fits"] for part in ("eleven", "modal", "colab")},
        "by": by, "quote": words, "accepted_incomplete": accepted, "accepted_missing": list(q["missing"]) if accepted else []})
    films = _film_hold_decisions(rec, q, rates, cfg, by, words)
    print(f"Recorded the owner's decision on the whole-run quote {q['sha256'][:12]} (by {by})"
          + (f"; accepted incomplete, not priced: {'; '.join(q['missing'])}" if accepted else "")
          + (f"; the film-estimate decision of film {', '.join(map(str, films))} on the identical figure"
             if films else "; no film-estimate decision: the film figure is decided by film-estimate --record once "
                                 "narration gives it measured timing") + ".")
    print(f"Next: run {cli.PROG} make --root {root} --langs {','.join(langs)} to continue")
    return 0
