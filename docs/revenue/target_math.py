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
