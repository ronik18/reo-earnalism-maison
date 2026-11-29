"""Paid markets: each market has exactly one provider and currency (spec 3.2/3.4, C2).

The database checks `maison_offer_market_provider` and `maison_order_market_currency` (migration 0016) enforce the
same table; keep the two in step. This module stays free of Django imports at load time: `config/settings.py`
reads MARKETS to validate MAISON_PAID_MARKETS.
"""
from typing import NamedTuple

MARKETS: dict[str, tuple[str, str]] = {'IN': ('razorpay', 'INR'), 'US': ('paddle', 'USD'), 'GB': ('paddle', 'GBP')}

# Provisional: Paddle id shapes taken from Paddle's published examples (e.g. sub_01h04vsc0qhwtsbsxh3422wjs4). They are
# built into database checks (migration 0016); Task 8.6 confirms them on the first sandbox records, alongside
# identity_holds, and nothing releases before that confirmation (preflight F7).
PADDLE_TXN_ID = r'^txn_[a-z0-9]{26}$'
PADDLE_SUB_ID = r'^sub_[a-z0-9]{26}$'
PADDLE_CUSTOMER_ID = r'^ctm_[a-z0-9]{26}$'
PADDLE_PRICE_ID = r'^pri_[a-z0-9]{26}$'

# Offer codes each Paddle market sells (billing.market_pass.SPECS; a test keeps the two equal). Settings import this
# Django-free table to require a configured price id for every code of an enabled market (spec 4.1).
PADDLE_PASS_CODES: dict[str, tuple[str, ...]] = {'US': ('pass-us-month', 'pass-us-year'), 'GB': ('pass-gb-month', 'pass-gb-year')}


class Market(NamedTuple):
    code: str
    provider: str
    currency: str


def resolve_market(user, edge_territory: str) -> 'Market | None':
    """The member's paid market, or None (spec 3.2, C1; preflight F11).

    Needs an active, verified member with a declared billing residence that equals the trusted edge country, inside
    both MAISON_PAID_MARKETS and MAISON_SERVICE_TERRITORIES. Never from the edge country alone, never from the
    declaration alone.
    """
    from django.conf import settings
    from accounts.models import BillingResidence
    if user is None or not getattr(user, 'is_authenticated', False) or not user.is_active or not user.is_verified:
        return None
    residence = BillingResidence.objects.filter(user_id=user.pk).first()
    if residence is None or residence.country != edge_territory:
        return None
    code = residence.country
    if code not in settings.MAISON_PAID_MARKETS or code not in settings.MAISON_SERVICE_TERRITORIES or code not in MARKETS:
        return None
    return Market(code, *MARKETS[code])
