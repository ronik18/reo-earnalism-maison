"""plan-month: the month's cost governor report. Read-only: it reads the shared Modal ledger, the ElevenLabs ledger
status and rates.json, and says what is spent, what is free and whether the film tier (Tier 2) should wait. It never
reserves, submits or writes; the ledger reserve (budget.Ledger.mark_modal, eleven reserve) stays the only enforcer.

Assumptions (design 2026-12-03, section 8; owner Modal cap 29 Nov 2026), kept here with their source:
  PAUSE_FRACTION 0.8 and PAUSE_BEFORE_DAY 20: the film tier pauses when the month's Modal spend is at least 80% of the
  month cap and it is before the 20th (after that the month is nearly over, so the fact is reported, not acted on).
"""
from . import budget, eleven

PAUSE_FRACTION = 0.8      # design 2026-12-03, section 8
PAUSE_BEFORE_DAY = 20     # design 2026-12-03, section 8


def _demand_slugs(demand) -> list:
    if demand is None:
        return []
    titles = demand.get("titles") if isinstance(demand, dict) else None
    if not isinstance(titles, list):
        raise ValueError("the demand file has no titles list (it is the JSON of `manage.py demand_gate --json`)")
    # demand_gate emits the edition UUID as "title" and the title folder name as "slug"; the caps, picks and
    # forecasts here are keyed by that slug. A file without slugs (older output) falls back to the title value.
    return [str(t.get("slug") or t["title"]) for t in titles
            if isinstance(t, dict) and t.get("qualifies") is True and t.get("title")]


def _day_of_month(month, today) -> int:
    """The day the pause rule judges: today's day only inside the current month. A past month is over (so it is
    never paused by today's date) and a future month has not begun (day 1)."""
    current = f"{today.year:04d}-{today.month:02d}"
    if month < current:
        return 31
    if month > current:
        return 1
    return today.day


def build(rates, ledger, eleven_status, month, today, demand=None, picks=(), forecasts=None, known_slugs=None) -> dict:
    """The month plan. `forecasts` maps a title slug to its film estimate in US$ (from `film-estimate`); a title
    without one is listed with forecast_usd null and does not fit. Raises ValueError for invalid rates or demand."""
    cap = budget.modal_month_cap(rates)
    spent = float(ledger.modal_spent(month))
    allowance = eleven.monthly_credits(rates)
    used = (eleven_status or {}).get("last_usage")
    free = None if used is None else float(allowance) - float(used)
    forecasts = forecasts or {}
    fraction = spent / cap
    reasons = []

    over = spent >= PAUSE_FRACTION * cap
    day = _day_of_month(month, today)
    paused = over and day < PAUSE_BEFORE_DAY
    line = f"Modal spent US${spent:.2f} of US${cap:.2f} ({fraction:.0%}) for {month}"
    if paused:
        reasons.append(f"{line}: at or above 80% before day {PAUSE_BEFORE_DAY} (day {day} of the month); "
                       "Tier 2 film is paused until next month")
    elif over:
        reasons.append(f"{line}: at or above 80%, but day {day} is day {PAUSE_BEFORE_DAY} or later, "
                       "so the film tier is not paused")
    else:
        reasons.append(f"{line}: below 80%, the film tier is open")

    slugs = []
    for s in [*map(str, picks), *_demand_slugs(demand)]:
        if s not in slugs:
            slugs.append(s)
    films = []
    for s in slugs:
        title_cap = budget.modal_title_cap(rates, s, known_slugs)
        fc = forecasts.get(s)
        if fc is None:
            fits = False
            reasons.append(f"{s}: no film estimate (run film-estimate and pass --forecast {s}=<US$>)")
        else:
            fc = float(fc)
            fits = not paused and fc <= title_cap and spent + fc <= cap
            if paused:
                reasons.append(f"{s}: not scheduled, the film tier is paused this month (spent US${spent:.2f} of US${cap:.2f})")
            elif fc > title_cap:
                reasons.append(f"{s}: forecast US${fc:.2f} is above its title cap US${title_cap:.2f}")
            elif spent + fc > cap:
                reasons.append(f"{s}: forecast US${fc:.2f} on US${spent:.2f} spent passes the month cap US${cap:.2f}")
        films.append({"slug": s, "forecast_usd": fc, "title_cap_usd": title_cap, "fits": fits})

    if used is None:
        reasons.append("no ElevenLabs usage recorded yet (settle a take with --usage-after); free credits unknown")
    else:
        reasons.append(f"ElevenLabs used {used:g} of {allowance} credits, {free:g} free")
    return {"month": month, "modal_cap": cap, "modal_spent": spent, "modal_fraction": fraction, "films": films,
            "eleven_allowance": allowance, "eleven_used": used, "eleven_free": free, "tier2_paused": paused,
            "reasons": reasons}


def format_text(plan: dict) -> str:
    out = [f"Month plan {plan['month']}: Modal US${plan['modal_spent']:.2f} of US${plan['modal_cap']:.2f}; "
           f"film tier {'PAUSED' if plan['tier2_paused'] else 'open'}"]
    for f in plan["films"]:
        fc = "no estimate" if f["forecast_usd"] is None else f"US${f['forecast_usd']:.2f}"
        out.append(f"  {f['slug']}: {fc} (title cap US${f['title_cap_usd']:.2f}) "
                   f"{'fits' if f['fits'] else 'does not fit'}")
    out += [f"  - {r}" for r in plan["reasons"]]
    return "\n".join(out)
