"""Weekly scorecard from funnel_report --json output. Null-aware; invents no numbers."""
import csv
import io
from datetime import datetime

# Threads signups arrive as utm_source=instagram (eav.social.SOURCES has no "threads").
POSTED_ALIAS = {"threads": "instagram"}
STAGES = ["signed_up", "verified", "started_reading", "completed_story", "pass_started"]


def _when(s):
    return datetime.fromisoformat(str(s).replace("Z", "+00:00"))


def _cell(rows, stage):
    known = sum(r[stage] for r in rows if r.get(stage) is not None)
    complete = all(r.get(stage) is not None for r in rows)
    return {"known": known, "complete": complete, "display": str(known) if complete else f">= {known}"}


def _totals(rows):
    out = {s: _cell(rows, s) for s in STAGES}
    conv = {}
    for a, b in zip(STAGES, STAGES[1:]):
        if out[a]["complete"] and out[b]["complete"] and out[a]["known"] > 0:
            conv[f"{a}->{b}"] = f"{round(100 * out[b]['known'] / out[a]['known'])}%"
    out["conversion"] = conv
    return out


def _group(rows, key):
    groups = {}
    for r in rows:
        groups.setdefault(str(r.get(key) or "direct"), []).append(r)
    return {k: _totals(v) for k, v in sorted(groups.items())}


def parse_native(text):
    rows = list(csv.reader(io.StringIO(text)))
    if rows and [c.strip().lower() for c in rows[0]] == ["platform", "metric", "value"]:
        rows = rows[1:]
    out = []
    for r in rows:
        if not any(c.strip() for c in r):
            continue
        if len(r) != 3:
            raise ValueError(f"native csv row needs platform,metric,value: {r!r}")
        out.append({"platform": r[0].strip(), "metric": r[1].strip(), "value": r[2].strip()})
    return out


def _posted(names) -> set:
    from eav.social import SOURCES
    out = set()
    for n in names or []:
        n = n.strip().lower()
        if not n:
            continue
        n = POSTED_ALIAS.get(n, n)
        if n not in SOURCES:
            raise ValueError(f"unknown posted source {n!r}; use one of {', '.join(SOURCES)} (threads counts as instagram)")
        out.add(n)
    return out


def build(funnel_json, native_csv=None, previous=None, posted_sources=None) -> dict:
    try:
        since, until, rows = funnel_json["since"], funnel_json["until"], funnel_json["rows"]
        weeks_span = (_when(until) - _when(since)).days / 7
        if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
            raise TypeError("rows must be a list of objects")
    except (KeyError, TypeError) as e:
        raise ValueError(f"not a funnel_report --json document: {e!r}") from e
    for r in rows:
        for st in STAGES:
            v = r.get(st)
            if v is not None and (isinstance(v, bool) or not isinstance(v, int) or v < 0):
                raise ValueError(f"row {r.get('week')}/{r.get('source')}: {st} must be a whole number or null, got {v!r}")
    if previous is not None and not (isinstance(previous, dict) and isinstance(previous.get("by_source"), dict)
                                     and all(isinstance(t, dict) and isinstance(t.get("signed_up"), dict)
                                             for t in previous["by_source"].values())):
        raise ValueError("--previous is not a scorecard JSON written by this tool")
    by_source = _group(rows, "source")
    by_campaign = _group([r for r in rows if r.get("campaign")], "campaign")
    decisions = []
    for name, t in by_campaign.items():
        if t["verified"]["known"] >= 5:
            decisions.append({"action": "repeat", "campaign": name,
                              "why": f"{t['verified']['display']} verified signups this window"})
    if weeks_span >= 3:
        for s in sorted(_posted(posted_sources)):
            t = by_source.get(s)
            if t is None or (t["signed_up"]["known"] == 0 and t["signed_up"]["complete"]):
                decisions.append({"action": "review the channel", "source": s,
                                  "why": f"posted, no known signups across about {int(weeks_span)} weeks"})
    card = {"schema": "earnalism.social_scorecard.v1", "since": since, "until": until,
            "min_cell": funnel_json.get("min_cell"), "total": _totals(rows), "by_source": by_source,
            "by_campaign": by_campaign, "decisions": decisions,
            "hidden_signup_sources": sorted(k for k, t in by_source.items()
                                            if not t["signed_up"]["complete"] and t["signed_up"]["known"] == 0),
            "native": parse_native(native_csv) if native_csv else []}
    if previous:
        change = {}
        for s, t in by_source.items():
            p = previous.get("by_source", {}).get(s)
            if p and t["signed_up"]["complete"] and p["signed_up"]["complete"]:
                change[s] = t["signed_up"]["known"] - p["signed_up"]["known"]
        card["previous"] = {"since": previous.get("since"), "until": previous.get("until"),
                            "signed_up_change": change}
    return card


def _table(title, groups):
    lines = ["", f"## {title}", "", "| name | " + " | ".join(STAGES) + " |", "|---|" + "---|" * len(STAGES)]
    for name, t in groups.items():
        lines.append(f"| {name} | " + " | ".join(t[s]["display"] for s in STAGES) + " |")
    return lines


def _esc(v):
    return str(v).replace("|", "\\|")


def render(card) -> str:
    lines = ["# Weekly scorecard", "", f"Window {card['since']} to {card['until']}. "
             f"Counts below min_cell ({card['min_cell']}) are hidden, so a sum shown as `>= n` is a lower bound.",
             "Nothing here is estimated."]
    lines += _table("Totals by source", card["by_source"]) + _table("Totals by campaign", card["by_campaign"])
    lines += ["", "## Stage conversion (only where both counts are exact)", ""]
    shown = False
    named = {"total": card["total"], **{f"source {k}": v for k, v in card["by_source"].items()},
             **{f"campaign {k}": v for k, v in card["by_campaign"].items()}}
    for name, t in named.items():
        for k, v in t["conversion"].items():
            lines.append(f"- {name}: {k} {v}")
            shown = True
    if not shown:
        lines.append("- none computable")
    lines += ["", "## Decisions", ""]
    lines += [f"- {d['action']}: {d.get('campaign') or d.get('source')} ({d['why']})" for d in card["decisions"]] \
        or ["- none"]
    if card["hidden_signup_sources"]:
        lines += ["", "Signups hidden (<5) for: " + ", ".join(card["hidden_signup_sources"])
                  + ". They are not flagged for review because a hidden count may be above zero."]
    if card["native"]:
        lines += ["", "## Native analytics (as read by the owner)", "", "| platform | metric | value |", "|---|---|---|"]
        lines += [f"| {_esc(n['platform'])} | {_esc(n['metric'])} | {_esc(n['value'])} |" for n in card["native"]]
    if card.get("previous"):
        lines += ["", "## Against previous scorecard", ""]
        lines += [f"- {s}: signups {c:+d}" for s, c in card["previous"]["signed_up_change"].items()] or ["- no comparable sources"]
    return "\n".join(lines) + "\n"
