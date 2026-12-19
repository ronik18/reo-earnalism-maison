#!/usr/bin/env python3
"""Revenue back-solve for the Earnalism YouTube channel: what would INR 9,00,000 a month need?

Run:  python3 revenue_model.py [path/to/revenue-inputs.json]
Plain python3, standard library only, no clock, no randomness.

All inputs are in revenue-inputs.json and each carries a basis label. Nothing is a measured Earnalism figure and
nothing here is a forecast. The model answers: given these rates, audience mix and capacity, what views per film
must the catalogue average, and what trajectory would that need? Replace inputs with measured figures later.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SEGMENTS = ("en_tier1", "en_tier2", "en_india", "en_rest", "hi_india")
HINDI_START_MONTH = 7


def inr(x):
    """Indian digit grouping: 900000 -> 9,00,000."""
    sign = "-" if x < 0 else ""
    n = str(int(round(abs(x))))
    if len(n) <= 3:
        return sign + n
    head, tail = n[:-3], n[-3:]
    parts = []
    while len(head) > 2:
        parts.insert(0, head[-2:])
        head = head[:-2]
    return sign + ",".join(([head] if head else []) + parts + [tail])


def mil(x):
    return f"{x / 1e6:.2f}M"


def table(header, rows):
    print("| " + " | ".join(header) + " |")
    print("|" + "---|" * len(header))
    for r in rows:
        print("| " + " | ".join(str(c) for c in r) + " |")
    print()


def blended_rpm_usd(p, include_hindi=True):
    shares = {s: p["views_share"][s] for s in SEGMENTS if include_hindi or s != "hi_india"}
    total = sum(shares.values())
    return sum(shares[s] / total * p["rpm_usd_per_1000_views"][s] for s in shares)


def shorts_revenue_inr(p, fx, gate):
    sh = p["shorts"]
    if sh["engaged_views_per_month"] * 3 < gate:
        return 0.0
    return sh["engaged_views_per_month"] / 1000 * sh["rpm_usd_per_1000_engaged"] * fx


def catalogue(ramp, after, months):
    out, total = [], 0
    for m in range(1, months + 1):
        films = ramp[m - 1] if m <= len(ramp) else after
        total += films
        out.append((m, films, total))
    return out


def trajectory(name, p, c, fx, target_inr, months=12):
    """Exponential path of average views per film per month from the first-month value to the value the target needs."""
    rpm = blended_rpm_usd(p)
    views_needed = target_inr / fx / rpm * 1000
    cat_t = catalogue(c["long_films_per_month_year1"], p["long_films_per_month_after_year1"], p["target_month"])[-1][2]
    v_end = views_needed / cat_t
    v0 = p["first_month_views_per_film"]
    T = p["target_month"]
    growth = (v_end / v0) ** (1.0 / (T - 1)) - 1 if v_end > v0 else 0.0
    rows, cum_hours, cum_subs, accepted_month = [], 0.0, 0.0, None
    cat = catalogue(c["long_films_per_month_year1"], p["long_films_per_month_after_year1"], T)
    for m, films, total in cat[:months]:
        v = v0 * (v_end / v0) ** ((m - 1) / (T - 1)) if v_end > v0 else v0
        views = total * v
        cum_hours += views * p["minutes_watched_per_view"] / 60
        cum_subs += views * p["subs_per_1000_views"] / 1000
        eligible = cum_hours >= c["ypp_hours_gate"] and cum_subs >= c["ypp_subscribers_gate"]
        if eligible and accepted_month is None:
            accepted_month = m + c["ypp_review_lag_months"]
        paying = accepted_month is not None and m >= accepted_month
        rpm_m = blended_rpm_usd(p, include_hindi=m >= HINDI_START_MONTH)
        rev = (views / 1000 * rpm_m * fx + shorts_revenue_inr(p, fx, c["shorts_gate_views_90d"])) if paying else 0.0
        cost = films * p["film_cost_usd"] * fx
        rows.append((m, films, total, v, views, cum_hours, cum_subs, "paying" if paying else ("applied" if eligible else "not yet"), rev, cost))
    return {"rpm": rpm, "views_needed": views_needed, "cat_t": cat_t, "v_end": v_end, "v0": v0, "growth": growth, "rows": rows, "accepted": accepted_month}


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "revenue-inputs.json")
    with open(path, encoding="utf-8") as f:
        cfg = json.load(f)
    fx = cfg["currency"]["fx_inr_per_usd"]
    tgt, stretch = cfg["targets_inr_per_month"]["objective"], cfg["targets_inr_per_month"]["stretch"]
    c = cfg["parameters_common"]
    names = list(cfg["pathways"])
    yard = cfg["yardsticks_public"]["median_views_per_video_per_month_eleven_reference_channels"]
    best = cfg["yardsticks_public"]["best_reference_views_per_video_per_month"]

    print(f"Inputs: {os.path.basename(path)} (as of {cfg['as_of']}). Objective INR {inr(tgt)} a month = US${tgt / fx:,.0f} at INR {fx} per US$; stretch INR {inr(stretch)}.")
    print("Channel baseline: " + ", ".join(f"{k} {v}" for k, v in cfg["baseline_earnalism_channel"].items() if k != "note") + ".\n")

    print("Table 1. Assumed effective RPM by audience segment (US$ per 1,000 views, creator share, Premium inside)\n")
    table(("Segment",) + tuple(n.title() for n in names),
          [(s,) + tuple(f"{cfg['pathways'][n]['rpm_usd_per_1000_views'][s]:.2f}" for n in names) for s in SEGMENTS])

    print("Table 2. Assumed share of long-form views by segment\n")
    table(("Segment",) + tuple(n.title() for n in names),
          [(s,) + tuple(f"{cfg['pathways'][n]['views_share'][s]:.0%}" for n in names) for s in SEGMENTS])

    print("Table 3. What each pathway needs for the objective and the stretch (steady state, long-form only)\n")
    rows = []
    res = {}
    for n in names:
        p = cfg["pathways"][n]
        r = trajectory(n, p, c, fx, tgt)
        res[n] = r
        rpm_inr = r["rpm"] * fx
        v_stretch = stretch / fx / r["rpm"] * 1000
        hours = r["views_needed"] * p["minutes_watched_per_view"] / 60
        rows.append((n.title(), f"US${r['rpm']:.2f} (INR {rpm_inr:.0f})", mil(r["views_needed"]), mil(v_stretch),
                     f"{hours / 1000:,.0f}K", p["target_month"], r["cat_t"], f"{r['v_end']:,.0f}",
                     f"{r['v_end'] / yard:.1f}x / {r['v_end'] / best:.2f}x"))
    table(("Pathway", "Blended RPM", "Views a month (objective)", "Views a month (stretch)", "Watch hours a month",
           "Target month", "Films by then", "Avg views per film per month", "x median ref / x best ref"), rows)
    print(f"Median reference yardstick {yard:,} views per video per month; best reference {best:,} (public, other niches; see inputs).\n")

    print("Table 4. Shorts and Instagram (Shorts gate: 10M engaged views in 90 days; Instagram direct revenue is zero)\n")
    rows = []
    for n in names:
        p = cfg["pathways"][n]
        s = p["shorts"]
        rev = shorts_revenue_inr(p, fx, c["shorts_gate_views_90d"])
        rows.append((n.title(), mil(s["engaged_views_per_month"]), mil(s["engaged_views_per_month"] * 3),
                     "yes" if s["engaged_views_per_month"] * 3 >= c["shorts_gate_views_90d"] else "no", f"INR {inr(rev)}",
                     f"INR {inr(cfg['parameters_common']['instagram_direct_revenue_inr'])}"))
    table(("Pathway", "Shorts engaged views a month", "90-day total", "Above gate", "Shorts revenue a month", "Instagram direct"), rows)

    print("Table 5. Combinations: average views per film per month needed, by catalogue size (objective)\n")
    sizes = (50, 100, 200, 400)
    table(("Pathway",) + tuple(f"{s} films" for s in sizes),
          [(n.title(),) + tuple(f"{res[n]['views_needed'] / s:,.0f}" for s in sizes) for n in names])

    print("Table 6. Upload rate needed: long films a month, steady state, to reach a catalogue by the target month (after the year-1 ramp)\n")
    ramp_total = sum(c["long_films_per_month_year1"])
    rows = []
    for n in names:
        p = cfg["pathways"][n]
        T = p["target_month"]
        cells = []
        for per_film in (3700, 10000, 30000):
            need = res[n]["views_needed"] / per_film
            per_month = max(0.0, (need - ramp_total) / max(1, T - 12))
            cells.append(f"{need:,.0f} films, {per_month:.1f} a month")
        rows.append((n.title(), T) + tuple(cells))
    table(("Pathway", "Target month", "At 3,700 views per film", "At 10,000", "At 30,000"), rows)
    print(f"Year-1 ramp assumed: {c['long_films_per_month_year1']} = {ramp_total} long films.\n")

    for n in names:
        p = cfg["pathways"][n]
        r = res[n]
        print(f"Table 7 ({n.title()}). First 12 months: the trajectory this pathway needs (not a forecast)\n")
        print(f"Views per film per month rise from {r['v0']:,} to {r['v_end']:,.0f} by month {p['target_month']} "
              f"({r['growth']:.1%} a month). Partner Programme gate: {c['ypp_hours_gate']:,} hours and {c['ypp_subscribers_gate']:,} subscribers, "
              f"{c['ypp_review_lag_months']} month review lag; revenue is zero until accepted.\n")
        table(("Month", "Long films", "Catalogue", "Avg views/film", "Views", "Cum hours", "Cum subs", "YPP", "Revenue INR", "Film cost INR", "Surplus INR"),
              [(m, f, tot, f"{v:,.0f}", f"{views:,.0f}", f"{h:,.0f}", f"{s:,.0f}", st, inr(rev), inr(cost), inr(rev - cost))
               for (m, f, tot, v, views, h, s, st, rev, cost) in r["rows"]])
        q = []
        for qi in range(4):
            sl = r["rows"][qi * 3:qi * 3 + 3]
            q.append((f"Q{qi + 1} (months {qi * 3 + 1}-{qi * 3 + 3})", sl[-1][2], f"{sum(x[4] for x in sl):,.0f}", f"{sl[-1][5]:,.0f}",
                      f"{sl[-1][6]:,.0f}", sl[-1][7], inr(sum(x[8] for x in sl)), inr(sum(x[9] for x in sl))))
        print(f"Quarterly milestones ({n.title()})\n")
        table(("Quarter", "Catalogue at end", "Views in quarter", "Cum hours", "Cum subs", "YPP at end", "Revenue INR", "Film cost INR"), q)
        full = trajectory(n, p, c, fx, tgt, months=p["target_month"])
        last = full["rows"][-1]
        print(f"Month {p['target_month']}: views {last[4]:,.0f}, revenue INR {inr(last[8])} (objective INR {inr(tgt)}), film cost INR {inr(last[9])}, surplus before owner time and tax INR {inr(last[8] - last[9])}.\n")

    print("Leading indicators (measured in YouTube Studio; targets are assumptions until measured)\n")
    table(("Indicator", "Why") + tuple(n.title() for n in names),
          [(i["name"], i["why"]) + tuple(i["pathway_target"][n] for n in names) for i in cfg["leading_indicators"]])

    print("Failure thresholds (decided before the first upload)\n")
    table(("Id", "Trigger", "Action"), [(k["id"], k["trigger"], k["action"]) for k in cfg["failure_thresholds"]])


if __name__ == "__main__":
    main()
