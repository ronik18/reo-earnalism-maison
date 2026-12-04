"""The narration credits the owner approved for one language, and what is left of them. Read only: this module reserves,
issues and settles nothing (those stay the integration line's ElevenLabs step); it never writes a file and never raises
a figure.

* `approved(rec, lang)`: the allowance is the owner's decided `make/quote_decided` and nothing else. The quote file is read
  only to learn which language the decided credits belong to, and only while it is the decided quote (its sha256 covers
  its content) or a quote within the decision (`makequote.drift` is empty and its rows sum to its own total). A
  hand-edited quote.json, a drifted quote, or a language the decision does not bind has no allowance (None).
* `spent(...)`: the ElevenLabs ledger rows of this title and edition for this language's takes plans.
* `room(...)`: what an order may still name: the smaller of what the decision leaves and what the account's ledger leaves,
  computed as `eleven.reserve` computes it (monthly credits less this month's usage, every open reservation and
  `eleven.FLOOR`). Every cap is read from the decision, rates.json (through the quote) or the ledger; none is typed here.
  Without an owner-approved `eleven_redo_share` the allowance is the first pass alone, so once it is settled the room is 0.
"""
import json
from pathlib import Path

from . import eleven, makequote


def _read_quote(root) -> dict | None:
    try:
        q = json.loads(makequote.path(root).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return q if isinstance(q, dict) else None


def approved(rec, lang) -> dict | None:
    """{"lang", "credits", "reserve", "allowance", "quote_sha256"} for `lang` from the owner's decided quote, else None
    (G2 not decided, the decision does not bind `lang`, or the current quote drifted from it or is not a quote make wrote)."""
    dec = makequote.decided(rec)
    if not dec or lang not in (dec.get("langs") or []):
        return None
    q = _read_quote(rec.root)
    if not q or q.get("schema") != makequote.SCHEMA or q.get("sha256") != makequote.sha256(q):
        return None
    if makequote.drift(dec, q):
        return None
    rows = [r for r in q.get("langs") or [] if isinstance(r, dict) and isinstance(r.get("credits"), int)]
    el = q.get("eleven") or {}
    # a quote whose rows do not add up to its own totals was edited by hand: the drift check reads only the totals
    if sum(r["credits"] for r in rows) != el.get("credits") or sum(r.get("reserve", 0) for r in rows) != el.get("reserve", 0):
        return None
    row = next((r for r in rows if r["lang"] == lang), None)
    if row is None:
        return None
    reserve = row.get("reserve", 0)
    return {"lang": lang, "credits": row["credits"], "reserve": reserve, "allowance": row["credits"] + reserve,
            "quote_sha256": dec["sha256"]}


def spent(ledger_path, slug, edition, lang_drafts) -> dict:
    """{"settled": credits of the generated rows, "open": characters of the reserved and issued rows} of this title and
    edition whose job_draft is one of `lang_drafts` (this language's takes plans). No other title, edition or language."""
    drafts = set(lang_drafts or ())
    mine = [r for r in eleven._load(ledger_path)["rows"]
            if r.get("title") == slug and r.get("edition_id") == edition and r.get("job_draft") in drafts]
    return {"settled": sum(r.get("credits") or 0 for r in mine if r["status"] == "generated"),
            "open": sum(r["chars"] for r in mine if r["status"] in eleven.OPEN)}


def lang_drafts(root) -> list:
    """The job_draft of every takes plan this root has split (make/narration/takes-*/takes-plan.json)."""
    out = []
    for p in sorted((Path(root) / "make" / "narration").glob("takes-*/takes-plan.json")):
        try:
            d = json.loads(p.read_text(encoding="utf-8")).get("job_draft")
        except (OSError, ValueError, AttributeError):
            continue
        if d:
            out.append(d)
    return out


def room(rec, root, lang, ledger_path, monthly=None) -> dict:
    """{"allowance", "settled", "open", "title_room", "ledger_available", "room"}: title_room = allowance - settled - open,
    ledger_available as eleven.reserve computes it, room = max(0, min(title_room, ledger_available)). No approved
    allowance (approved() is None) is an allowance of 0, so a room of 0."""
    ok = approved(rec, lang)
    allowance = ok["allowance"] if ok else 0
    mine = spent(ledger_path, rec.data["title_slug"], rec.data["source"].get("edition_id"), lang_drafts(root))
    total = eleven.MONTHLY_CREDITS if monthly is None else monthly
    data = eleven._load(ledger_path)
    used = eleven._this_month_usage(data["rows"])
    open_all = eleven.status(ledger_path)["open_chars"]
    available = total - (used or 0) - open_all - eleven.FLOOR
    title_room = allowance - mine["settled"] - mine["open"]
    return {"allowance": allowance, "settled": mine["settled"], "open": mine["open"], "title_room": title_room,
            "ledger_available": available, "room": max(0, min(title_room, available))}
