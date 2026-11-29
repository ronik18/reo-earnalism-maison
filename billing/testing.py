"""Test fixtures for paid grants (no TestCase here, so test modules in other apps can import it).

`maison_paid_entitlement_guard` (migration 0016) refuses a paid entitlement without a verified captured payment. These
helpers create the local-only record the guard accepts: a `test_only` order with a captured `synthetic_test`
payment. They never call a provider and never claim merchant acceptance.
"""
import uuid
from datetime import timedelta
from django.conf import settings
from django.utils import timezone
from .models import Offer, Order, Payment
from .subscription_models import BillingPlan, Subscription


def fixture_subscription(user, interval_unit='month'):
    """A pending (never charged) Razorpay-market agreement for a Pass fixture."""
    offer = Offer.objects.create(code='fixture-pass-' + uuid.uuid4().hex[:8], name='Local Pass fixture', kind='one_time_pass',
                                 formats=['reader', 'audio'], price_minor=100, currency='INR', duration_seconds=2592000,
                                 terms_version='fixture')
    plan = BillingPlan.objects.create(offer=offer, interval_unit=interval_unit)
    return Subscription.objects.create(user=user, plan=plan)


def paid_order(user, subscription=None, offer=None):
    """A test-only order with one captured synthetic payment. `subscription=True` makes a fixture agreement."""
    if subscription is True:
        subscription = fixture_subscription(user)
    if offer is None:
        offer = subscription.plan.offer if subscription else Offer.objects.create(
            code='fixture-paid-' + uuid.uuid4().hex[:8], name='Local paid fixture', kind='one_time_pass', formats=['reader', 'audio'],
            price_minor=100, currency='INR', duration_seconds=86400, terms_version='fixture')
    now = timezone.now()
    order = Order.objects.create(user=user, offer=offer, total_minor=offer.price_minor, currency=offer.currency, market=offer.market,
                                 offer_snapshot={}, operation_id=uuid.uuid4(), request_sha256='f' * 64, test_only=True, status='paid',
                                 paid_at=now, expires_at=now + timedelta(hours=1), subscription=subscription)
    Payment.objects.create(order=order, provider='local_test', provider_payment_id='fixture-' + uuid.uuid4().hex, amount_minor=order.total_minor,
                           currency=order.currency, captured_at=now, verification_source='synthetic_test', evidence_sha256='f' * 64)
    return order


def declare_residence(user, country='IN'):
    """A declared billing residence that matches the edge country (C1), as `accounts.residence.declare` stores it.

    Every checkout resolves the market from a declared residence (preflight F16), so checkout fixtures declare one."""
    from accounts.models import BillingResidence
    return BillingResidence.objects.create(user=user, country=country, edge_country=country, declared_at=timezone.now(),
                                           notice_version=settings.PRIVACY_NOTICE_VERSION)
