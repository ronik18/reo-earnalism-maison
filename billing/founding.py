"""Founding-member Pass plans (India, Razorpay): created inactive, activated only once merchant approval holds.

The 8-audio-title start condition (D2) was dropped by the owner on 11 Dec 2026 so India can sell now; the count is
still reported by `founding_pass status`. A sandbox (test-only) version never becomes sellable: with Razorpay in live
mode `ensure_founding_plans` creates a new, non-test version, which the owner then merchant-approves and activates.
"""
from django.conf import settings
from django.db import transaction
from django.utils import timezone

from core.api import DomainError
from core.services import audit
from library.models import Edition
from .models import Offer, Order
from .subscription_models import BillingPlan

SPECS = {
    'month': dict(code='founding-pass-month', name='Earnalism Pass — founding member (monthly)', price_minor=9900, duration_seconds=2592000),
    'year': dict(code='founding-pass-year', name='Earnalism Pass — founding member (yearly)', price_minor=99900, duration_seconds=31536000),
}


def _require_staff(actor):
    if not (actor and actor.is_active and actor.is_staff and actor.is_verified):
        raise DomainError('forbidden', 'An active, verified staff account is required.', 403)


def count_audio_titles() -> int:
    """Start condition D2 (spec 6.2): live Bengali editions with complete narration, cleared everywhere.

    Every unit of the live revision has a ready audio_chapter asset, and audio is cleared in every publication
    territory (library.store_export.audio_cleared_everywhere). English narration is not a start condition.
    """
    from library.store_export import audio_cleared_everywhere
    count = 0
    for edition in Edition.objects.filter(locale='bn', live_revision__state='live').select_related('live_revision'):
        revision = edition.live_revision
        units = list(revision.units.values_list('pk', flat=True))
        voiced = set(revision.assets.filter(kind='audio_chapter', state='ready', unit__isnull=False).values_list('unit_id', flat=True))
        if units and set(units) <= voiced and audio_cleared_everywhere(revision):
            count += 1
    return count


def latest_founding_plans(lock=False) -> dict:
    """{unit: BillingPlan or None} for the LATEST offer version of each founding code."""
    plans = {}
    for unit, spec in SPECS.items():
        offer = Offer.objects.filter(code=spec['code']).order_by('-version').first()
        query = BillingPlan.objects.select_related('offer').filter(offer=offer) if offer else BillingPlan.objects.none()
        plans[unit] = (query.select_for_update() if lock else query).first()
    return plans


def _expected_test_only() -> bool:
    return getattr(settings, 'RAZORPAY_MODE', 'test') != 'live'


def _current(plan, spec, test_only) -> bool:
    o = plan.offer
    return (o.test_only == test_only and o.price_minor == spec['price_minor'] and o.duration_seconds == spec['duration_seconds']
            and o.currency == 'INR' and o.market == 'IN' and o.provider == 'razorpay')


def ensure_founding_plans(actor):
    """{unit: plan}: reuse the latest version when it matches the spec and Razorpay's mode; otherwise create a new
    inactive version (test_only follows the mode). Audited."""
    _require_staff(actor)
    test_only = _expected_test_only()
    plans, created = {}, []
    with transaction.atomic():
        latest = latest_founding_plans(lock=True)
        for unit, spec in SPECS.items():
            plan = latest[unit]
            current = Offer.objects.filter(code=spec['code']).order_by('-version').first()
            if plan is None and current is not None:
                raise DomainError('FOUNDING_PLAN_MISSING', f"The latest {spec['code']} offer has no billing plan.", 409)
            if plan is None or not _current(plan, spec, test_only):
                offer = Offer.objects.create(kind='one_time_pass', formats=['audio', 'reader'], currency='INR', market='IN', provider='razorpay',
                                             terms_version='founding-pass-v1', approved=False, active=False, test_only=test_only,
                                             version=current.version + 1 if current else 1, **spec)
                plan = BillingPlan.objects.create(offer=offer, interval_unit=unit)
                created.append(f"{spec['code']} v{offer.version}")
            plans[unit] = plan
        if created:
            audit(actor, 'billing.founding_plans_created', plans['month'], {'codes': created, 'test_only': test_only})
    return plans


def _require_live_razorpay():
    if not (getattr(settings, 'RAZORPAY_ENABLED', False) and getattr(settings, 'RAZORPAY_MODE', 'test') == 'live'
            and getattr(settings, 'RAZORPAY_LIVE_APPROVED', False)):
        raise DomainError('provider_not_live', 'Razorpay must be enabled, in live mode and live-approved first.', 409)


def approve_founding_merchant(actor) -> None:
    """Owner step: record merchant approval on the latest, non-test founding plans. Live Razorpay only. Audited."""
    _require_staff(actor)
    _require_live_razorpay()
    with transaction.atomic():
        plans = latest_founding_plans(lock=True)
        if any(p is None or not _current(p, SPECS[unit], False) for unit, p in plans.items()):
            raise DomainError('FOUNDING_PLAN_STALE', 'The latest founding plans are not live versions; run create first.', 409)
        now = timezone.now()
        BillingPlan.objects.filter(pk__in=[p.pk for p in plans.values()], merchant_approved_at__isnull=True).update(merchant_approved_at=now)
        audit(actor, 'billing.founding_merchant_approved', plans['month'], {'offers': [f'{p.offer.code} v{p.offer.version}' for p in plans.values()]})


def activate_founding_plans(actor) -> None:
    _require_staff(actor)
    test_only = _expected_test_only()
    with transaction.atomic():
        plans = latest_founding_plans(lock=True)
        if any(p is None or p.merchant_approved_at is None for p in plans.values()):
            raise DomainError('FOUNDING_MERCHANT_UNAPPROVED', 'Both founding plans need merchant approval first.', 409)
        if any(not _current(p, SPECS[unit], test_only) for unit, p in plans.items()):
            raise DomainError('FOUNDING_PLAN_STALE', 'The latest founding plans do not match this environment; run create first.', 409)
        Offer.objects.filter(pk__in=[p.offer_id for p in plans.values()]).update(approved=True, active=True)
        audit(actor, 'billing.founding_plans_activated', plans['month'], {'test_only': test_only})


def founding_plans_open() -> bool:
    """True when the latest offer version of each founding code has a merchant-approved plan and is approved, active
    and not test_only: a price is shown only when it can actually be bought in production."""
    plans = latest_founding_plans().values()
    return all(p is not None and p.merchant_approved_at is not None and p.offer.approved and p.offer.active
               and not p.offer.test_only for p in plans)


def founding_prices():
    """{'month': price_minor, 'year': price_minor} of the latest founding offers, or None unless every one is INR
    (the founding wording names rupees; anything else is not shown)."""
    plans = latest_founding_plans()
    if any(p is None or p.offer.currency != 'INR' for p in plans.values()):
        return None
    return {unit: plan.offer.price_minor for unit, plan in plans.items()}


def offer_for(user, unit: str) -> Offer:
    """The founding offer a member buys for `unit` (spec 3.3 price lock).

    A returning founding member keeps the offer version of their first paid founding order (either unit, refunded
    orders excluded) while that version of `unit`'s code is still approved, active and unexpired; everyone else gets
    the newest APPROVED version, so a newer draft (approved=False) never blocks newcomers; only when no version is
    approved yet is the newest draft returned (checkout then refuses it as not approved).
    """
    if unit not in SPECS:
        raise DomainError('validation_error', 'Choose a monthly or yearly Pass.', 422)
    code = SPECS[unit]['code']
    first = (Order.objects.filter(user=user, offer__code__in=[s['code'] for s in SPECS.values()], status='paid')
             .exclude(fulfillment_status='refunded').select_related('offer').order_by('paid_at', 'created_at', 'id').first())
    if first is not None:
        now = timezone.now()
        locked = Offer.objects.filter(code=code, version=first.offer.version, approved=True, active=True).first()
        if locked is not None and (locked.expires_at is None or locked.expires_at > now):
            return locked
    versions = Offer.objects.filter(code=code).order_by('-version')
    latest = versions.filter(approved=True).first() or versions.first()
    if latest is None:
        raise DomainError('FOUNDING_PLAN_MISSING', f'No {code} offer exists yet.', 409)
    return latest
