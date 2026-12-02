"""`eav make` whole-run quote (`<root>/make/quote.json`, schema eav.make-quote/1): what the title will cost before the
owner decides G2. Every figure is read from an existing estimator or cap file; nothing here prices anything itself:

* GPU: `cli._film_estimate` itself (same function, config and sha as `film-estimate`), over the film's measured timing
  files when every scene has one, else over a provisional timing (`provisional_timing`) and labelled so;
* Modal US$ and Colab CU: `filmestimate.split` against `budget.modal_caps` (rates.json) and `budget.title_cap`
  (title-caps.json) / `budget.MONTH_CAP`, with the spend the pinned allowance ledger records;
* ElevenLabs credits: the characters `eleven.scene_text` gives (one credit per character, tags aside) against
  `eleven.MONTHLY_CREDITS`, `eleven.FLOOR` and the credit ledger.

`quote` reads and never writes; only `write` writes. The quote carries no clock reading, so the same record, rates and
ledgers give the same `sha256` (the digest the owner records with `make-quote --record`)."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from . import budget, cli, eleven, filmestimate, makestate, text
from .record import Record, sha256_file

SCHEMA = "eav.make-quote/1"
AI_LABEL = makestate.AI_LABEL
PENDING = "pending_p4"


def path(root) -> Path:
    return Path(root) / "make" / "quote.json"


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
def _month(now) -> str:
    n = now() if callable(now) else now
    return (n or datetime.now(timezone.utc)).strftime("%Y-%m")


def _norm(t) -> str:
    return " ".join(str(t or "").split())


def _narrator_cps(lang: str):
    """(cps, where it came from): the narrator's measured cps in the voice roster when it has one, else eleven.CPS."""
    try:
        roster = json.loads(Path(eleven.ROSTER).read_text(encoding="utf-8"))
        v = ((roster.get(lang) or {}).get("narrator") or {}).get("cps")
    except (OSError, ValueError, AttributeError):
        v = None
    if isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0:
        return float(v), f"voices-elevenlabs.json {lang} narrator cps"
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


def _translation_chars(doc: dict) -> int:
    return sum(len(_norm(p.get("text"))) for u in doc.get("units") or [] for p in u.get("paragraphs") or [])


def _langs(codes, source_lang) -> list:
    out = list(dict.fromkeys(str(c) for c in codes or []))
    if source_lang and source_lang not in out:
        out.insert(0, source_lang)
    return out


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
        doc = (source.get("translations") or {}).get(lang)
        row = {"lang": lang, "role": "translation", "ai_translation": True, "label": AI_LABEL}
        if isinstance(doc, dict) and _translation_chars(doc):
            tf, tgone = _frames(doc, {}, lang)
            row["credits"] = _translation_chars(doc) + sum(len(v) for v in tf.values())
            missing += [f"the spoken {m}" for m in tgone]
        else:
            row.update(credits=None, status=PENDING)
            missing.append(f"the {lang} text (the AI translation, P4): its credits are not quoted")
        rows.append(row)
    credits = sum(r["credits"] for r in rows if r["credits"] is not None)
    monthly = eleven.MONTHLY_CREDITS if monthly_credits is None else monthly_credits
    st = eleven.status(eleven_ledger)
    used = eleven._this_month_usage(eleven._load(eleven_ledger)["rows"])
    available = monthly - (used or 0) - st["open_chars"] - eleven.FLOOR
    el = {"credits": credits, "basis": "untagged_chars", "monthly": monthly, "used_this_month": used or 0,
          "used_known": used is not None, "open": st["open_chars"], "floor": eleven.FLOOR, "available": available,
          "fits": credits <= available}

    # --- the films: the real estimate, on measured or provisional timing
    cps, cps_source = _narrator_cps(src_lang)
    ledger = cli._estimate_ledger(rec)
    caps = budget.modal_caps(rates, slug, budget.known_title_slugs(ledger.path.parent))
    title_spent = ledger.modal_title_usd(slug, edition)
    month_spent = ledger.modal_spent(month)
    left = max(caps["title"] - title_spent, 0.0)
    films, ests, splits, modal_usd = [], [], [], 0.0
    for i, f in enumerate(plan["plan"]["films"], 1):
        film_dir = rec.root / "film" / cli._film_target(i)
        docs = {sc["scene_id"]: provisional_timing(eleven.scene_text(sc, src_lang)[0], cps)
                for sc in f["scenes"] if not cli._timing_path(film_dir, sc["scene_id"]).is_file()}
        empty = [s for s, d in docs.items() if not d["timing"]]
        if empty:
            raise ValueError(f"{cli._film_target(i)}: scene(s) {', '.join(empty)} have no narrated text to time")
        est = cli._film_estimate(rec, i, rates, docs=docs or None, cfg=cfg)
        sp = filmestimate.split(est, left)
        used_modal = sp["modal_usd"] + sp["reserve_on_modal_usd"]
        left = max(left - used_modal, 0.0)
        modal_usd += used_modal
        ests.append(est)
        splits.append(sp)
        row = {"film": i, "basis": "provisional" if docs else "measured", "priced": not est["infeasible"],
               "estimate_sha256": filmestimate.sha256(est), "figure_usd": est["figure_usd"],
               "figure_cu": est["figure_cu"], "split": sp}
        if docs:
            row.update(cps=cps, cps_source=cps_source)
        films.append(row)
        if est["infeasible"]:
            why = "not priced until timing is measured" if docs else "not priced"
            missing.append(f"film figure: {why} ({cli._film_target(i)}: no shot plan meets R1-R3 and R12 in scene(s) "
                           f"{', '.join(est['infeasible'])}; their GPU cost is not counted)")

    # --- caps and spend
    modal = {"usd": round(modal_usd, 4), "title_cap": caps["title"], "title_spent": round(title_spent, 4),
             "month_cap": caps["month"], "month_spent": round(month_spent, 4),
             "fits": title_spent + modal_usd <= caps["title"] + 1e-9 and month_spent + modal_usd <= caps["month"] + 1e-9}
    t_cap = budget.title_cap(ledger.path, slug, ledger.caps)
    t_used = cli._title_spent(ledger, rec)
    m_used = ledger.spent(None, month, colab_only=True)
    colab_cu = round(sum(s["colab_cu"] for s in splits), 3)
    over = cli._cu_over({"figure_cu": sum(e["figure_cu"] for e in ests)}, {"colab_cu": colab_cu},
                        t_cap - t_used, budget.MONTH_CAP - m_used)
    colab = {"cu": colab_cu, "title_cap": t_cap, "title_used": round(t_used, 3), "month_cap": budget.MONTH_CAP,
             "month_used": round(m_used, 3), "fits": not over}
    gpu_s = sum(j["seconds"] for e in ests for j in e["jobs"])
    q = {"schema": SCHEMA, "title_slug": slug, "edition_id": edition,
         "source_sha256": rec.data["source"].get("export_sha256") or sha256_file(root / "source.json"),
         "langs": rows, "month": month, "eleven": el, "films": films, "modal": modal, "colab": colab,
         "wall_hours": round(gpu_s / 3600 + credits / cps / 3600, 2), "complete": not missing, "missing": missing}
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
    return (f"Film {f['film']}: figure US${f['figure_usd']:.2f} / {f['figure_cu']:.1f} CU incl. reserve, "
            f"{how}; Modal US${sp['modal_usd']:.2f}, Colab {sp['colab_cu']:.1f} CU "
            f"(estimate {f['estimate_sha256'][:12]})")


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


def text_lines(q: dict) -> list:
    """The quote as printed for the owner: one figure per line, each with where its cap comes from."""
    e = q["eleven"]
    ok = lambda fits: "fits" if fits else "OVER"   # noqa: E731
    out = [f"Whole-run quote for {q['title_slug']} (edition {q['edition_id']}, source {q['source_sha256'][:12]}), "
           f"{q['month']} caps and spend"]
    for r in q["langs"]:
        if r["credits"] is None:
            out.append(f"ElevenLabs {r['lang']}: credits pending (P4): {r['label']}, no {r['lang']} text exists yet")
        else:
            tag = f" ({r['label']})" if r["ai_translation"] else ""
            out.append(f"ElevenLabs {r['lang']}{tag}: {r['credits']} credits (untagged characters of every scene plus "
                       "the spoken title, author and closing)")
    out.append(f"ElevenLabs total: {e['credits']} credits against {e['available']} available ({ok(e['fits'])}): "
               f"{e['monthly']} monthly (eleven.MONTHLY_CREDITS or --monthly-credits) less {e['used_this_month']:g} used "
               f"this month, {e['open']} open reservations and the {e['floor']} floor (eleven.FLOOR)")
    for f in q["films"]:
        out.append(film_line(f))
    out.append(modal_total(q))
    out.append(colab_total(q))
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
    old = {f.get("film"): f for f in d.get("films") or [] if isinstance(f, dict)}
    for f in q.get("films") or []:
        was = old.get(f.get("film"))
        if was is None:
            out.append(f"film {f.get('film')} was not in the decided quote")
            continue
        for key, unit in (("figure_usd", "US$"), ("figure_cu", " CU")):
            if not isinstance(was.get(key), (int, float)):
                out.append(f"film {f['film']}: the decision records no {key}")
            elif was.get("priced") is False and f.get("priced") is not False:
                out.append(f"film {f['film']} {key} {f[key]:g} exceeds the decided quote, which did not price film "
                           f"{f['film']} ({UNPRICED})")
            elif f[key] > was[key] + 1e-9:
                out.append(f"film {f['film']} {key} {f[key]:g} exceeds the decided {was[key]:g}")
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
        "films": [{k: f[k] for k in ("film", "basis", "priced", "estimate_sha256", "figure_usd", "figure_cu")} for f in q["films"]],
        "by": by, "quote": words, "accepted_incomplete": accepted, "accepted_missing": list(q["missing"]) if accepted else []})
    films = _film_hold_decisions(rec, q, rates, cfg, by, words)
    print(f"Recorded the owner's decision on the whole-run quote {q['sha256'][:12]} (by {by})"
          + (f"; accepted incomplete, not priced: {'; '.join(q['missing'])}" if accepted else "")
          + (f"; the film-estimate decision of film {', '.join(map(str, films))} on the identical figure"
             if films else "; no film-estimate decision: the film figure is decided by film-estimate --record once "
                                 "narration gives it measured timing") + ".")
    print(f"Next: run {cli.PROG} make --root {root} --langs {','.join(langs)} to continue")
    return 0
