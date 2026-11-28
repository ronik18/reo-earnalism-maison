"""Paid markets: each market has exactly one provider and currency (spec 3.2/3.4, C2).

The database checks `maison_offer_market_provider` and `maison_order_market_currency` (migration 0016) enforce the
same table; keep the two in step.
"""

MARKETS: dict[str, tuple[str, str]] = {'IN': ('razorpay', 'INR'), 'US': ('paddle', 'USD'), 'GB': ('paddle', 'GBP')}

# Provisional: Paddle id shapes taken from Paddle's published examples (e.g. sub_01h04vsc0qhwtsbsxh3422wjs4). They are
# built into database checks (migration 0016); Task 8.6 confirms them on the first sandbox records, alongside
# identity_holds, and nothing releases before that confirmation (preflight F7).
PADDLE_TXN_ID = r'^txn_[a-z0-9]{26}$'
PADDLE_SUB_ID = r'^sub_[a-z0-9]{26}$'
PADDLE_CUSTOMER_ID = r'^ctm_[a-z0-9]{26}$'
