"""Audited test-only offer for an attended qualification run (owner answer (a), 29 Nov 2026).

A sandbox/test-mode qualification may switch on a test-only Pass offer for the run only, visible to the owner's staff
account alone: free access stays on, so `purchase_gate` admits only the single sandbox qualifier, and the price pages
never show a test-only offer (`founding_plans_open`, `market_plans_open`). `open_test_offer` merchant-approves the
offer's plan (when not yet approved), approves and activates the offer, and writes an audit row; `close_test_offer`
deactivates it again (and withdraws the merchant approval it added while the plan is still unused). Both refuse any
offer that is not `test_only`: no path here can activate a sellable offer. Opening also requires the provider in its
test/sandbox mode, free access on, and the actor to be the only `MAISON_SANDBOX_QUALIFIERS` entry (preflight F32).
"""
from django.conf import settings
from django.db import transaction
from django.utils import timezone

from core.api import DomainError
from core.services import audit
from .gates import provider_mode
from .models import Offer
from .subscription_models import BillingPlan, Subscription

TEST_MODES = {'razorpay': 'test', 'paddle': 'sandbox'}


def _iso(value):
    return value.isoformat().replace('+00:00', 'Z') if value else None


def _refuse_not_test_only(offer):
    if offer is None or offer.test_only is not True:
        raise DomainError('offer_not_test_only', 'Only a test-only offer can be switched on for a qualification run.', 409)


def _require_owner_qualifier(actor):
    email = (getattr(actor, 'email', '') or '').strip().casefold()
    qualifiers = frozenset(getattr(settings, 'MAISON_SANDBOX_QUALIFIERS', frozenset()))
    if not (actor and actor.is_active and actor.is_staff and getattr(actor, 'is_verified', False) and qualifiers == frozenset({email})):
        raise DomainError('qualification_actor_refused', "Only the owner's staff account, the single sandbox qualifier, can do this.", 403)


def open_test_offer(actor, offer) -> dict:
    """Switch on `offer` (test-only) for one qualification run. Returns what `close_test_offer` needs."""
    _require_owner_qualifier(actor)
    _refuse_not_test_only(offer)
    try:
        mode = provider_mode(offer.provider)
    except DomainError:
        mode = None
    if mode != TEST_MODES.get(offer.provider):
        raise DomainError('provider_not_test_mode', 'Test-only offers are switched on only while the provider runs in test/sandbox mode.', 409)
    if not getattr(settings, 'FREE_ACCESS_ENABLED', False):
        raise DomainError('free_access_required', 'A test-only offer is switched on only while free access hides it from everyone else.', 409)
    now = timezone.now()
    with transaction.atomic():
        row = Offer.objects.select_for_update().get(pk=offer.pk)
        _refuse_not_test_only(row)
        plan = BillingPlan.objects.select_for_update().filter(offer=row).first()
        if plan is None:
            raise DomainError('offer_unavailable', 'This offer has no billing plan.', 409)
        previous = {'approved': row.approved, 'active': row.active, 'merchant_approved_at': _iso(plan.merchant_approved_at)}
        merchant_set = plan.merchant_approved_at is None
        if merchant_set:
            plan.merchant_approved_at = now
            plan.save(update_fields=['merchant_approved_at'])
        Offer.objects.filter(pk=row.pk, test_only=True).update(approved=True, active=True)
        event = audit(actor, 'billing.qualification_offer_opened', row, {
            'offer_code': row.code, 'offer_version': row.version, 'provider': row.provider, 'provider_mode': mode,
            'previous': previous, 'merchant_approval_set': merchant_set, 'opened_at': _iso(now)})
    return {'audit_id': str(event.pk), 'offer_id': str(row.pk), 'offer_code': row.code, 'offer_version': row.version,
            'previous_approved': previous['approved'], 'previous_active': previous['active'], 'merchant_approval_set': merchant_set}


def close_test_offer(actor, opened: dict) -> dict:
    """Deactivate the offer `open_test_offer` switched on. Always allowed (deactivating never sells anything)."""
    with transaction.atomic():
        row = Offer.objects.select_for_update().get(pk=opened['offer_id'])
        _refuse_not_test_only(row)
        plan = BillingPlan.objects.select_for_update().filter(offer=row).first()
        approved = bool(opened.get('previous_approved'))
        Offer.objects.filter(pk=row.pk, test_only=True).update(active=False, approved=approved)
        withdrawn = False
        # A plan with a subscription is immutable (maison_subscription_plan_guard); the inactive offer is what stops sales.
        if opened.get('merchant_approval_set') and plan is not None and not Subscription.objects.filter(plan=plan).exists():
            plan.merchant_approved_at = None
            plan.save(update_fields=['merchant_approved_at'])
            withdrawn = True
        event = audit(actor, 'billing.qualification_offer_closed', row, {
            'offer_code': row.code, 'offer_version': row.version, 'opened_audit_id': opened.get('audit_id'),
            'approved': approved, 'merchant_approval_withdrawn': withdrawn})
    row.refresh_from_db()
    return {'audit_id': str(event.pk), 'opened_audit_id': opened.get('audit_id'), 'offer_id': str(row.pk), 'offer_active': row.active,
            'offer_approved': row.approved, 'merchant_approval_withdrawn': withdrawn}
