"""US and GB Pass plans (spec 3.3; owner answer O2 / preflight F1, F19).

Each market's month and year offers are auto-renewing Paddle subscriptions (`pass_subscription`, provider `paddle`)
created inactive with the Paddle price id configured for this environment. They carry the "Founding member" label
exactly as India's founding plans (O2). Going live is a new offer version created by the same command with the live
price ids, then merchant approval and activation; never a code change. A price change is a new offer version, a new
Paddle price and a new plan: existing versions stay frozen (offer/plan triggers).
"""
import re

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from core.api import DomainError
from core.services import audit
from .founding import SPECS as FOUNDING_SPECS, _require_staff
from .markets import MARKETS, PADDLE_PRICE_ID
from .models import Offer
from .subscription_models import BillingPlan

FORMATS = ['audio', 'reader']
_NAMES = {unit: spec['name'] for unit, spec in FOUNDING_SPECS.items()}
SPECS: dict[str, dict] = {
    'pass-us-month': dict(market='US', unit='month', name=_NAMES['month'], price_minor=399, duration_seconds=2592000, terms_version='pass-us-v1'),
    'pass-us-year': dict(market='US', unit='year', name=_NAMES['year'], price_minor=3900, duration_seconds=31536000, terms_version='pass-us-v1'),
    'pass-gb-month': dict(market='GB', unit='month', name=_NAMES['month'], price_minor=349, duration_seconds=2592000, terms_version='pass-gb-v1'),
    'pass-gb-year': dict(market='GB', unit='year', name=_NAMES['year'], price_minor=3400, duration_seconds=31536000, terms_version='pass-gb-v1'),
}


def market_specs(market: str) -> dict[str, dict]:
    specs = {code: spec for code, spec in SPECS.items() if spec['market'] == market}
    if not specs:
        raise DomainError('MARKET_UNKNOWN', f'{market!r} has no Paddle Pass plans (US or GB).', 422)
    return specs


def _expected_test_only() -> bool:
    return settings.PADDLE_ENV == 'sandbox'


def _price_ids(specs) -> dict[str, str]:
    configured = settings.PADDLE_PRICE_IDS
    missing = [code for code in specs if not isinstance(configured.get(code), str) or not re.fullmatch(PADDLE_PRICE_ID, configured[code])]
    if missing:
        raise DomainError('PADDLE_PRICE_ID_MISSING', 'Configure a Paddle price id (pri_…) in PADDLE_PRICE_IDS for ' + ', '.join(missing) + '.', 409)
    return {code: configured[code] for code in specs}


def latest_market_plans(market: str, lock=False) -> dict:
    """{unit: BillingPlan or None} for the LATEST offer version of each of the market's codes."""
    plans = {}
    for code, spec in market_specs(market).items():
        offer = Offer.objects.filter(code=code).order_by('-version').first()
        query = BillingPlan.objects.select_related('offer').filter(offer=offer) if offer else BillingPlan.objects.none()
        plans[spec['unit']] = (query.select_for_update() if lock else query).first()
    return plans


def _current(plan, spec, price_id, test_only) -> bool:
    o = plan.offer
    return (plan.provider == 'paddle' and plan.provider_plan_id == price_id and o.test_only == test_only and o.price_minor == spec['price_minor']
            and o.terms_version == spec['terms_version'] and o.duration_seconds == spec['duration_seconds'])


def ensure_market_plans(actor, market: str) -> dict[str, BillingPlan]:
    """{unit: plan}: reuse the latest version when it matches the configured price id, environment and spec; otherwise
    create a new inactive version. Audited."""
    _require_staff(actor)
    specs = market_specs(market)
    price_ids = _price_ids(specs)
    provider, currency = MARKETS[market]
    test_only = _expected_test_only()
    plans, created = {}, []
    with transaction.atomic():
        for code, spec in specs.items():
            latest = Offer.objects.select_for_update().filter(code=code).order_by('-version').first()
            plan = BillingPlan.objects.select_related('offer').filter(offer=latest).first() if latest else None
            if latest is not None and plan is None:
                raise DomainError('MARKET_PLAN_MISSING', f'The latest {code} offer has no billing plan.', 409)
            if plan is not None and _current(plan, spec, price_ids[code], test_only):
                plans[spec['unit']] = plan
                continue
            if BillingPlan.objects.filter(provider_plan_id=price_ids[code]).exists():
                raise DomainError('PADDLE_PRICE_ID_IN_USE', f'The Paddle price for {code} already belongs to another plan; a new version needs a new Paddle price.', 409)
            offer = Offer.objects.create(code=code, version=latest.version + 1 if latest else 1, name=spec['name'], kind='pass_subscription',
                                         market=market, provider=provider, formats=list(FORMATS), price_minor=spec['price_minor'],
                                         currency=currency, duration_seconds=spec['duration_seconds'], terms_version=spec['terms_version'],
                                         approved=False, active=False, test_only=test_only)
            plans[spec['unit']] = BillingPlan.objects.create(offer=offer, interval_unit=spec['unit'], provider='paddle', provider_plan_id=price_ids[code])
            created.append(f'{code} v{offer.version}')
        if created:
            audit(actor, 'billing.market_plans_created', plans['month'], {'market': market, 'offers': created, 'test_only': test_only})
    return plans


def approve_market_merchant(actor, market: str) -> None:
    """Owner step: record merchant approval on the market's latest live (non-test) plans. Live Paddle only. Audited."""
    _require_staff(actor)
    if not (getattr(settings, 'PADDLE_ENABLED', False) and settings.PADDLE_ENV == 'live' and getattr(settings, 'PADDLE_LIVE_APPROVED', False)):
        raise DomainError('provider_not_live', 'Paddle must be enabled, in live mode and live-approved first.', 409)
    specs = market_specs(market)
    price_ids = _price_ids(specs)
    with transaction.atomic():
        plans = latest_market_plans(market, lock=True)
        for code, spec in specs.items():
            plan = plans[spec['unit']]
            if plan is None or not _current(plan, spec, price_ids[code], False):
                raise DomainError('MARKET_PLAN_STALE', f'The latest {code} plan is not a live version; run ensure first.', 409)
        BillingPlan.objects.filter(pk__in=[p.pk for p in plans.values()], merchant_approved_at__isnull=True).update(merchant_approved_at=timezone.now())
        audit(actor, 'billing.market_merchant_approved', plans['month'], {'market': market})


def activate_market_plans(actor, market: str) -> None:
    _require_staff(actor)
    specs = market_specs(market)
    price_ids = _price_ids(specs)
    test_only = _expected_test_only()
    with transaction.atomic():
        plans = latest_market_plans(market, lock=True)
        if any(p is None or p.merchant_approved_at is None for p in plans.values()):
            raise DomainError('MARKET_MERCHANT_UNAPPROVED', f'Every {market} Pass plan needs merchant approval first.', 409)
        for code, spec in specs.items():
            if not _current(plans[spec['unit']], spec, price_ids[code], test_only):
                raise DomainError('MARKET_PLAN_STALE', f'The latest {code} plan does not match this environment; run ensure first.', 409)
        Offer.objects.filter(pk__in=[p.offer_id for p in plans.values()]).update(approved=True, active=True)
        audit(actor, 'billing.market_plans_activated', plans['month'], {'market': market, 'test_only': test_only})


def market_plans_open(market: str, *, include_test=False) -> bool:
    """True when the latest version of each of the market's plans is merchant-approved, approved, active, unexpired and
    (unless include_test) not test_only: a price is shown only when it can actually be bought."""
    if not any(spec['market'] == market for spec in SPECS.values()):
        return False
    now = timezone.now()
    return all(p is not None and p.merchant_approved_at is not None and p.offer.approved and p.offer.active
               and (include_test or not p.offer.test_only) and (p.offer.expires_at is None or p.offer.expires_at > now)
               for p in latest_market_plans(market).values())


def market_prices(market: str):
    """{'month': price_minor, 'year': price_minor} of the market's latest offers, or None unless every one exists in
    the market's currency."""
    if not any(spec['market'] == market for spec in SPECS.values()):
        return None
    plans = latest_market_plans(market)
    currency = MARKETS[market][1]
    if any(p is None or p.offer.currency != currency for p in plans.values()):
        return None
    return {unit: plan.offer.price_minor for unit, plan in plans.items()}
