"""Scenario arithmetic for the question "what would Rs 9,00,000 a month of YouTube creator revenue need?" (15 Dec 2026).

Run: python3 docs/superpowers/specs/2026-12-15-revenue-model-9-lakh.py
It prints the markdown tables pasted into 2026-12-15-revenue-model-9-lakh.md. No dependencies, no clock, no randomness.

Every input below is an ASSUMPTION or a third-party figure, never a measured number of our own channel: none of its
analytics were available. This is arithmetic, not a forecast: it says how many views a target needs at an assumed rate, and says
nothing about whether those views will come. Replace the assumptions with YouTube Studio figures when they exist.
"""

# ---- Named assumptions -------------------------------------------------------------------------------------------
TARGET_INR = 900_000            # the owner's question: YouTube creator revenue per month, before tax and costs
USD_INR = 92.5                  # planning rate; market close 92.58 on 9 Dec 2026 (republished, not read from FBIL)

SCENARIOS = ("Conservative", "Baseline", "Optimistic")

# RPM = creator revenue in INR per 1,000 total views of that line, after YouTube's share. It is taken to include the
# Premium share paid on those views, so Premium is never a separate line (adding one would count it twice).
RPM_INR = {
    "bn_long": (15, 35, 70),      # Bengali long-form, India/Bangladesh-heavy audience
    "en_long": (140, 325, 650),   # English long-form, mixed or US-heavy audience
    "shorts": (1, 3, 9),          # Shorts (either language)
}
LINE_NAMES = {"bn_long": "Bengali long-form", "en_long": "English long-form", "shorts": "Shorts"}

# Instagram: no per-view payout in India was found in any primary source, so its direct revenue is zero in every scenario.
INSTAGRAM_DIRECT_INR = 0

# Mixes: the share of monthly YouTube views on each line. Each view sits on exactly one line.
MIXES = (
    ("A", "100% Bengali long-form", {"bn_long": 1.0}),
    ("B", "70% Bengali / 30% English long-form", {"bn_long": 0.7, "en_long": 0.3}),
    ("C", "30% Bengali / 70% English long-form", {"bn_long": 0.3, "en_long": 0.7}),
    ("D", "80% Shorts / 20% Bengali long-form", {"shorts": 0.8, "bn_long": 0.2}),
)

# Yardsticks (public or reported figures; none is ours).
PEER_VIEWS_12_MONTHS = 9_000_000    # JolChobir Animation, public statistics read 12 Dec 2026 (28 videos, 264K subscribers)
PEER_VIDEOS = 28
SHORTS_GATE_VIEWS_90_DAYS = 10_000_000   # REPORTED for 1 Feb 2027: below this a channel earns no Shorts revenue
YPP_HOURS = {"today (applications before 1 Feb 2027)": 4_000, "reported from 1 Feb 2027 (new applicants)": 8_000}
AVG_MINUTES_WATCHED = (4, 8, 12)    # illustration only: our average view duration is unknown
CATALOGUE_SIZES = ((26, "one year at one film every two weeks"), (52, "two years biweekly, or one year weekly"),
                   (104, "two years weekly"))
KIDS_RPM_USD = 0.33                 # vendor median for Kids & Teens; stress case for a film classed as made for kids


# ---- Arithmetic --------------------------------------------------------------------------------------------------
def blended_rpm(mix, s):
    return sum(share * RPM_INR[line][s] for line, share in mix.items())


def views_needed(mix, s, target=TARGET_INR):
    return target / blended_rpm(mix, s) * 1000


def inr(x):
    """Indian digit grouping: 900000 -> 9,00,000."""
    n = str(int(round(x)))
    if len(n) <= 3:
        return n
    head, tail = n[:-3], n[-3:]
    parts = []
    while len(head) > 2:
        parts.insert(0, head[-2:])
        head = head[:-2]
    return ",".join(([head] if head else []) + parts + [tail])


def m(x):
    return f"{x / 1e6:.1f}M"


def table(header, rows):
    print("| " + " | ".join(header) + " |")
    print("|" + "---|" * len(header))
    for r in rows:
        print("| " + " | ".join(str(c) for c in r) + " |")
    print()


def main():
    print(f"Target: INR {inr(TARGET_INR)} a month = US${TARGET_INR / USD_INR:,.0f} at INR {USD_INR} per US$.\n")

    print("Table 1. Assumed RPM (creator revenue per 1,000 views), INR and its US$ equivalent\n")
    table(("Line",) + SCENARIOS,
          [(LINE_NAMES[k],) + tuple(f"INR {v} (US${v / USD_INR:.2f})" for v in RPM_INR[k]) for k in RPM_INR])

    print(f"Table 2. Monthly views needed for INR {inr(TARGET_INR)}\n")
    table(("Mix (share of views)",) + SCENARIOS,
          [(f"{key}: {name}",) + tuple(m(views_needed(mix, s)) for s in range(3)) for key, name, mix in MIXES])

    print("Table 3. Baseline, line by line (each rupee and each view counted once)\n")
    rows = []
    for key, _name, mix in MIXES:
        total = views_needed(mix, 1)
        cells, check = [], 0.0
        for line in RPM_INR:
            v = total * mix.get(line, 0.0)
            r = v / 1000 * RPM_INR[line][1]
            check += r
            cells.append(f"{m(v)} views, INR {inr(r)}" if v else "0")
        assert abs(check + INSTAGRAM_DIRECT_INR - TARGET_INR) < 1e-6
        rows.append((key,) + tuple(cells) + ("inside the lines", f"INR {INSTAGRAM_DIRECT_INR}", f"INR {inr(check)}"))
    table(("Mix",) + tuple(LINE_NAMES.values()) + ("Premium", "Instagram", "Total"), rows)

    print("Table 4. What one million monthly views pays on each line\n")
    table(("Line",) + SCENARIOS,
          [(LINE_NAMES[k],) + tuple(f"INR {inr(v * 1000)}" for v in RPM_INR[k]) for k in RPM_INR])

    peer_month = PEER_VIEWS_12_MONTHS / 12
    peer_per_film = peer_month / PEER_VIDEOS
    print("Yardsticks\n")
    print(f"- Peer run-rate: {PEER_VIEWS_12_MONTHS / 1e6:.1f}M views in 12 months = {peer_month / 1e6:.2f}M a month "
          f"across {PEER_VIDEOS} videos = {peer_per_film:,.0f} views per video per month.")
    print(f"- That run-rate at the baseline Bengali RPM pays INR {inr(peer_month / 1000 * RPM_INR['bn_long'][1])} a "
          f"month, {peer_month / 1000 * RPM_INR['bn_long'][1] / TARGET_INR:.1%} of the target.")
    print(f"- Mix A at baseline needs {views_needed(MIXES[0][2], 1) / peer_month:.0f} times that run-rate.")
    gate_month = SHORTS_GATE_VIEWS_90_DAYS / 3
    print(f"- Shorts gate (reported, from 1 Feb 2027): {SHORTS_GATE_VIEWS_90_DAYS / 1e6:.0f}M views per 90 days = "
          f"{gate_month / 1e6:.2f}M a month. Below it the Shorts line pays zero.")
    d = MIXES[3][2]
    print("- Mix D Shorts views a month at the target: "
          + ", ".join(f"{SCENARIOS[s].lower()} {m(views_needed(d, s) * d['shorts'])}" for s in range(3)) + ".")
    print()

    print("Table 5. Views per film per month the catalogue must average (baseline)\n")
    rows = []
    for n, label in CATALOGUE_SIZES:
        row = [f"{n} films ({label})"]
        for _key, _name, mix in MIXES[:3]:
            per = views_needed(mix, 1) / n
            row.append(f"{per:,.0f} ({per / peer_per_film:.1f}x peer)")
        rows.append(row)
    table(("Catalogue",) + tuple(f"Mix {k}" for k, _n, _m in MIXES[:3]), rows)

    print("Table 6. Views needed to reach the watch-hour bar, by average minutes watched per view (illustration)\n")
    table(("Bar",) + tuple(f"{a} min" for a in AVG_MINUTES_WATCHED),
          [(f"{h:,} hours, {label}",) + tuple(f"{h * 60 / a:,.0f}" for a in AVG_MINUTES_WATCHED)
           for label, h in YPP_HOURS.items()])

    kids = KIDS_RPM_USD * USD_INR
    c = MIXES[2][2]
    stressed = TARGET_INR / (c["bn_long"] * RPM_INR["bn_long"][1] + c["en_long"] * kids) * 1000
    print(f"Stress case: if the English line earned the kids band (US${KIDS_RPM_USD} = INR {kids:.1f} per 1,000 views), "
          f"mix C at baseline would need {m(stressed)} views a month in place of {m(views_needed(c, 1))}.")


if __name__ == "__main__":
    main()
