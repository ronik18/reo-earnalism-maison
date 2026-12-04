"""SG, PH and TH prepaid Pass offers (Xendit; one-time, no renewal, no mandate).

One `one_time_pass` offer per market, created inactive and test-only in the sandbox. The price is owner-supplied
(`XENDIT_PASS_PRICES`) and so is the tax (`XENDIT_TAX`); neither has a default, and an offer cannot be created or activated
while either is absent. A price or tax change is a new offer version; ordered versions stay frozen (offer guard).
"""

from django.conf import settings
from django.db import transaction

from core.api import DomainError
from core.services import audit
from .founding import _require_staff
from .markets import MARKETS, XENDIT_PASS_CODES
from .models import Offer

FORMATS = ['audio', 'reader']
DURATION_SECONDS = 2592000  # 30 days, the same term as the India Pass month.


def _spec(market):
    code = XENDIT_PASS_CODES.get(market)
    if code is None:
        raise DomainError('MARKET_UNKNOWN', f'{market!r} has no Xendit Pass (SG, PH or TH).', 422)
    price = (getattr(settings, 'XENDIT_PASS_PRICES', None) or {}).get(code)
    if type(price) is not int or price <= 0:
        raise DomainError('XENDIT_PRICE_MISSING', f'Configure an owner-supplied price for {code} in XENDIT_PASS_PRICES.', 409)
    from .xendit import tax_config
    tax = tax_config(market)
    summary = f"Prepaid 30-day access, no automatic renewal. The price includes {tax['rate_bps'] / 100:g}% tax."
    return code, price, f'{market.lower()}-pass-v1', summary


def _test_only():
    return getattr(settings, 'XENDIT_MODE', 'test') == 'test'


def _current(offer, price, terms, test_only):
    return offer.price_minor == price and offer.terms_version == terms and offer.test_only == test_only and offer.duration_seconds == DURATION_SECONDS


def ensure_market_offer(actor, market):
    """The latest offer when it matches the configured price, terms and mode, otherwise a new inactive version. Audited."""
    _require_staff(actor)
    code, price, terms, summary = _spec(market)
    provider, currency = MARKETS[market]
    with transaction.atomic():
        latest = Offer.objects.select_for_update().filter(code=code).order_by('-version').first()
        if latest is not None and _current(latest, price, terms, _test_only()):
            return latest
        offer = Offer.objects.create(code=code, version=latest.version + 1 if latest else 1, name='Maison Pass (30 days)', kind='one_time_pass',
                                     market=market, provider=provider, formats=list(FORMATS), price_minor=price, currency=currency,
                                     duration_seconds=DURATION_SECONDS, terms_version=terms, terms_summary=summary,
                                     approved=False, active=False, test_only=_test_only())
        audit(actor, 'billing.xendit_offer_created', offer, {'market': market, 'test_only': offer.test_only})
        return offer


def activate_market_offer(actor, market):
    _require_staff(actor)
    code, price, terms, _ = _spec(market)
    with transaction.atomic():
        offer = Offer.objects.select_for_update().filter(code=code).order_by('-version').first()
        if offer is None or not _current(offer, price, terms, _test_only()):
            raise DomainError('MARKET_PLAN_STALE', f'The latest {code} offer does not match the configuration; run ensure first.', 409)
        Offer.objects.filter(pk=offer.pk).update(approved=True, active=True)
        audit(actor, 'billing.xendit_offer_activated', offer, {'market': market, 'test_only': offer.test_only})
        return offer
