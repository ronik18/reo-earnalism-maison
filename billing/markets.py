"""Paid markets: each market has exactly one provider and currency (spec 3.2/3.4, C2).

The database checks `maison_offer_market_provider` and `maison_order_market_currency` (migration 0016) enforce the
same table; keep the two in step. This module stays free of Django imports at load time: `config/settings.py`
reads MARKETS to validate MAISON_PAID_MARKETS.
"""
from typing import NamedTuple

MARKETS: dict[str, tuple[str, str]] = {'IN': ('razorpay', 'INR'), 'US': ('paddle', 'USD'), 'GB': ('paddle', 'GBP'),
                                       'SG': ('xendit', 'SGD'), 'PH': ('xendit', 'PHP'), 'TH': ('xendit', 'THB')}

# ISO 4217 minor-unit exponents of every market currency (all two decimals today). Amounts are stored and compared in
# minor units; a provider that speaks major units converts only through `to_major` / `from_major`.
CURRENCY_EXPONENT: dict[str, int] = {'INR': 2, 'USD': 2, 'GBP': 2, 'SGD': 2, 'PHP': 2, 'THB': 2}

# Offer codes each Xendit market sells: one prepaid one-time Pass per market (no renewal, no mandate). Price and tax
# come from owner-supplied configuration (settings.XENDIT_PASS_PRICES / XENDIT_TAX) and fail closed when absent.
XENDIT_PASS_CODES: dict[str, str] = {'SG': 'pass-sg-30d', 'PH': 'pass-ph-30d', 'TH': 'pass-th-30d'}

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


_UNLOADED = object()


def resolve_market(user, edge_territory: str, residence=_UNLOADED) -> 'Market | None':
    """The member's paid market, or None (spec 3.2, C1; preflight F11).

    Needs an active, verified member with a declared billing residence that equals the trusted edge country, inside
    both MAISON_PAID_MARKETS and MAISON_SERVICE_TERRITORIES. Never from the edge country alone, never from the
    declaration alone.
    """
    from django.conf import settings
    from accounts.models import BillingResidence
    if user is None or not getattr(user, 'is_authenticated', False) or not user.is_active or not user.is_verified:
        return None
    if residence is _UNLOADED:
        residence = BillingResidence.objects.filter(user_id=user.pk).first()
    if residence is None or residence.country != edge_territory:
        return None
    code = residence.country
    if code not in settings.MAISON_PAID_MARKETS or code not in settings.MAISON_SERVICE_TERRITORIES or code not in MARKETS:
        return None
    return Market(code, *MARKETS[code])


def to_major(amount_minor: int, currency: str) -> str:
    """Exact decimal string of `amount_minor` in major units ('12.34'); an unknown currency fails closed."""
    exponent = CURRENCY_EXPONENT[currency]
    if type(amount_minor) is not int or amount_minor < 0:
        raise ValueError('amount_minor must be a non-negative int')
    whole, fraction = divmod(amount_minor, 10 ** exponent)
    return f'{whole}.{fraction:0{exponent}d}' if exponent else str(whole)


def from_major(value, currency: str) -> int:
    """Minor units of a provider's major-unit amount (int, float or decimal string) without float error; refuses
    a value with more decimals than the currency's exponent."""
    from decimal import Decimal, InvalidOperation
    try:
        scaled = Decimal(str(value)) * (10 ** CURRENCY_EXPONENT[currency])
    except (InvalidOperation, KeyError) as exc:
        raise ValueError('invalid amount') from exc
    if scaled != scaled.to_integral_value() or scaled < 0:
        raise ValueError('amount has more decimals than the currency allows')
    return int(scaled)
