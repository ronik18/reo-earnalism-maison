"""What INR 9 lakh/month NET profit requires. Deterministic, no LLM, assumptions are inputs (section ASSUMPTIONS), not facts.
Run: python3 docs/revenue/target_math.py. Revenue, contribution and NET profit are kept separate; tax is shown per rate because the
owner's entity type is unknown (decision needed)."""
import csv, sys
TARGET = 900_000                       # INR/month NET profit AFTER tax (the owner's definition: "actual sustainable monthly net profit")
# ASSUMPTIONS (source: docs/FREE_ACCESS_ROLLOUT.md prices; GST/fees = statutory/typical, confidence medium; all to validate)
MONTHLY, ANNUAL = 99.0, 999.0          # Pass list prices, INR, GST-inclusive (planned, struck through today)
ANNUAL_SHARE = 0.30                    # share of payers on annual plans (assumption, low confidence)
GST = 0.18                             # India GST on digital services (statutory, high confidence; confirm B2C treatment with an accountant)
PAY_FEE = 0.025                        # payment processing (Razorpay/Paddle blended, medium)
REFUNDS = 0.02                         # refunds + chargebacks (assumption, low)
VAR_COST = 4.0                         # variable infra per paying member per month (assumption, medium: streaming, storage)
FIXED = 60_000                         # INR/month tools, hosting, compute, contingency (assumption, medium; owner to confirm)
CHURN = 0.08                           # monthly churn (assumption, low; market 5-10%)
def arpu():
    gross = (1-ANNUAL_SHARE)*MONTHLY + ANNUAL_SHARE*ANNUAL/12
    return gross/(1+GST)*(1-PAY_FEE)*(1-REFUNDS) - VAR_COST
C = arpu()
rows = []
for tax in (0.0, 0.25, 0.30):
    pre = TARGET/(1-tax)
    subs = (pre + FIXED)/C
    for conv in (0.01, 0.02, 0.03, 0.05):
        rows.append(dict(tax=tax, contribution_per_member=round(C,1), pretax_profit_needed=round(pre), paying_members=round(subs), conversion=conv, monthly_active_users=round(subs/conv)))
life = 1/CHURN
print(f"contribution per paying member per month: INR {C:.1f}; lifetime {life:.1f} months => LTV INR {C*life:.0f}; max CAC for 6-month payback INR {C*6:.0f}")
print("tax  members   conv  MAU")
for r in rows: print(f"{r['tax']:.0%}  {r['paying_members']:>7,}  {r['conversion']:.0%}  {r['monthly_active_users']:>9,}")
w = csv.DictWriter(open('docs/revenue/REVENUE_MODEL.csv','w',newline=''), fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

# US/UK tier already approved 28 Nov 2026 (docs/OWNER_TASKS.md): USD 3.99/mo via Paddle (merchant of record). Assumptions: INR per USD 88
# (medium), Paddle 5% + USD 0.50 per transaction (published list fee, confirm), refunds 2%, no India GST, indirect tax remitted by Paddle.
USD_INR, PADDLE_PCT, PADDLE_FIX, USD_PRICE = 88.0, 0.05, 0.50, 3.99
c_usd = ((USD_PRICE*(1-PADDLE_PCT) - PADDLE_FIX)*(1-REFUNDS) - 0.05) * USD_INR
print(f"US/UK member contribution per month: INR {c_usd:.0f}")
for tax in (0.0, 0.25, 0.30):
    pre = TARGET/(1-tax); print(f"  tax {tax:.0%}: {(pre+FIXED)/c_usd:,.0f} US/UK members alone would carry the target")

# ---- Price ladder (2 Dec 2026): members needed for the target at candidate prices; GST-registered, 30% tax, same fee/refund/cost assumptions
def contrib_in(m, a, registered=True):
    gross = (1-ANNUAL_SHARE)*m + ANNUAL_SHARE*a/12
    net = gross/(1+GST) if registered else gross
    return net*(1-PAY_FEE)*(1-REFUNDS) - VAR_COST
def contrib_usd(m):                     # Paddle merchant of record, annual not modelled separately (assumed same monthly-equivalent)
    return ((m*(1-PADDLE_PCT) - PADDLE_FIX)*(1-REFUNDS) - 0.05) * USD_INR
def tax_new_regime(income):
    """Individual new regime, tax year 2026-27, as set out in the accountant's advisory (2 Dec 2026): slabs, surcharge 10% above 50 L,
    15% above 1 Cr, 25% above 2 Cr (no marginal relief modelled), cess 4%. Reproduces INR 33,72,720 at INR 1.08 Cr."""
    slabs = ((400_000, 0.0), (800_000, 0.05), (1_200_000, 0.10), (1_600_000, 0.15), (2_000_000, 0.20), (2_400_000, 0.25), (float('inf'), 0.30))
    tax, low = 0.0, 0.0
    for top, rate in slabs:
        if income > low: tax += (min(income, top) - low) * rate
        low = top
    sur = 0.25 if income > 20_000_000 else 0.15 if income > 10_000_000 else 0.10 if income > 5_000_000 else 0.0
    return tax * (1 + sur) * 1.04
def pretax_for_net(net_annual):
    lo, hi = net_annual, net_annual * 3
    for _ in range(80):
        mid = (lo + hi) / 2
        if mid - tax_new_regime(mid) < net_annual: lo = mid
        else: hi = mid
    return hi
PRE_ANNUAL = pretax_for_net(TARGET * 12)
NEED = PRE_ANNUAL / 12 + FIXED          # contribution needed per month: pre-tax profit at the accountant's new-regime tax + fixed costs
print(f"\npre-tax profit for INR 9 L/month NET (new regime, progressive): INR {PRE_ANNUAL/12:,.0f}/month (tax INR {tax_new_regime(PRE_ANNUAL):,.0f}/yr, effective {tax_new_regime(PRE_ANNUAL)/PRE_ANNUAL:.1%}); contribution needed per month incl. fixed costs: INR {NEED:,.0f}")
ladder = []
for name, m, a in (("IN 99/999 (today's plan)",99,999),("IN 149/1499",149,1499),("IN 199/1999",199,1999),("IN 249/2499",249,2499),("IN 299/2999",299,2999)):
    c = contrib_in(m, a); ladder.append((name, round(c), round(NEED/c)))
for name, m in (("US/UK USD 3.99 (approved)",3.99),("US/UK USD 5.99",5.99),("US/UK USD 7.99",7.99)):
    c = contrib_usd(m); ladder.append((name, round(c), round(NEED/c)))
for r in ladder: print(f"{r[0]:<28} contribution/member INR {r[1]:>4}  members alone: {r[2]:>7,}")
# Mix needed: x India members at 199/1999 plus y US/UK members at 5.99
ci, cu = contrib_in(199,1999), contrib_usd(5.99)
for x, y in ((3000, 2000), (4500, 1500), (2000, 2500)):
    print(f"mix {x:,} India @199/1999 + {y:,} US/UK @5.99 = INR {x*ci+y*cu:,.0f} contribution (need {NEED:,.0f}), {x+y:,} members")
# Price vs conversion: MAU needed relative to INR 99, conversion = c0*(P/99)^-e (illustrative; real e unknown, validate with launch cohorts)
print("\nMAU needed vs INR 99 plan (1.00 = same), by price elasticity e (illustrative):")
for e in (0.5, 1.0, 1.5, 2.0):
    out=[]
    for m, a in ((99,999),(149,1499),(199,1999),(299,2999)):
        members = NEED/contrib_in(m, a); conv_rel = (m/99)**(-e)
        base = NEED/contrib_in(99,999)
        out.append(f"{m}: {members/conv_rel/base:.2f}")
    print(f"  e={e}: " + "  ".join(out))
with open('docs/revenue/PRICE_LADDER.csv','w',newline='') as f:
    w=csv.writer(f); w.writerow(['plan','contribution_per_member_inr','members_alone_for_target_at_30pct_tax']); w.writerows(ladder)
