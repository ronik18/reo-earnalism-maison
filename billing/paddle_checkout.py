"""Paddle checkout for the US/GB Pass (spec 4.2, 4.3; C5): the server owns the price and creates the transaction.

`process_checkout` hands every `provider='paddle'` order's `checkout_reconcile` job to `prepare_transaction`. The worker
ensures the member's Paddle customer, re-checks the Paddle price against the frozen offer and plan, writes the
`provider_create_attempted` marker and only then POSTs the transaction, once. Paddle.js later opens that transaction id
(`services.checkout_data`); the browser never chooses a price.

Unknown create outcome (preflight F25): a rerun with the marker set never POSTs again and never searches Paddle for the
transaction; it returns `awaiting_resolution` (the job blocks). The order shows no payment button and lapses at its
30-minute `expires_at`; the member starts a new order. A late `transaction.completed` for such an order is recorded and
goes to review or refund, never to a grant (`paddle_lifecycle.apply_transaction`).

Paddle is called through the module (`paddle.PaddleClient()`), so tests patch `billing.paddle.PaddleClient` (F21).
"""
from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone

from core.api import DomainError
from core.models import OutboxJob
from . import paddle
from .gates import order_market_holds, provider_mode, purchase_gate
from .models import BillingCustomer, Order


def _mismatch(reason):
    return DomainError('provider_price_mismatch', f'The Paddle price does not match the approved offer ({reason}).', 409)


def verify_price(client, plan, offer) -> dict:
    """Spec 4.2: the configured Paddle price must equal the frozen offer and plan before any checkout, else
    `provider_price_mismatch` (409). Not cached: every checkout reads Paddle again.

    The plan's price id must be the one configured for this environment (a live price id in sandbox, or a stale one,
    is refused before any request); then the Paddle record must be active, have the offer's amount and currency, the
    plan's interval with frequency 1, and the market's tax mode (`external` US, `internal` GB).
    https://developer.paddle.com/api-reference/prices/get-price.md
    """
    price_id = plan.provider_plan_id
    if (plan.provider != 'paddle' or plan.offer_id != offer.pk or plan.interval_count != 1 or not price_id
            or getattr(settings, 'PADDLE_PRICE_IDS', {}).get(offer.code) != price_id):
        raise _mismatch('price id is not configured for this environment')
    price = client.get_price(price_id)
    unit_price = price.get('unit_price') if isinstance(price.get('unit_price'), dict) else {}
    cycle = price.get('billing_cycle') if isinstance(price.get('billing_cycle'), dict) else {}
    checks = (
        ('id', price.get('id') == price_id),
        ('status', price.get('status') == 'active'),
        ('amount', unit_price.get('amount') == str(offer.price_minor)),
        ('currency', unit_price.get('currency_code') == offer.currency),
        ('interval', cycle.get('interval') == plan.interval_unit),
        ('frequency', cycle.get('frequency') == 1),
        ('tax_mode', price.get('tax_mode') == paddle.REQUIRED_TAX_MODE.get(offer.market)),
    )
    failed = [name for name, ok in checks if not ok]
    if failed:
        raise _mismatch(', '.join(failed))
    return price


def ensure_customer(client, user, mode) -> BillingCustomer:
    """The member's Paddle customer for `mode` (`sandbox`|`live`): the stored one, else the single Paddle customer with
    the member's email, else a new one. Search before create keeps an interrupted earlier attempt from duplicating
    the customer (https://developer.paddle.com/api-reference/customers/list-customers.md)."""
    existing = BillingCustomer.objects.filter(user=user, provider='paddle', mode=mode).first()
    if existing:
        return existing
    email = (user.email or '').strip()
    matches = [row for row in client.list_customers(email)
               if isinstance(row.get('email'), str) and row['email'].strip().casefold() == email.casefold()
               and row.get('status', 'active') == 'active']
    if len(matches) > 1:
        raise DomainError('provider_identity_ambiguous', 'More than one Paddle customer has this email; staff review is required.', 409)
    found = matches[0] if matches else client.create_customer(email)
    customer_id = paddle.provider_id(found.get('id'), 'ctm')
    try:
        with transaction.atomic():
            return BillingCustomer.objects.create(user=user, provider='paddle', mode=mode, provider_customer_id=customer_id)
    except IntegrityError:
        row = BillingCustomer.objects.filter(user=user, provider='paddle', mode=mode).first()
        if row and row.provider_customer_id == customer_id:
            return row
        raise DomainError('provider_identity_mismatch', 'This Paddle customer is bound to another Maison record.', 409)


def _eligible(order, attempted):
    from .checkout import eligible
    eligible(order.user, order.offer, order.offer_snapshot['territory'], allow_existing=attempted)


def prepare_transaction(job) -> dict:
    """The Paddle branch of `checkout_reconcile` (spec 4.3 step 3)."""
    with transaction.atomic():
        current = OutboxJob.objects.select_for_update().get(pk=job.pk)
        order = Order.objects.select_for_update(of=('self',)).select_related('offer', 'user').get(pk=current.payload['order_id'], provider='paddle')
        attempted = current.payload.get('provider_create_attempted', False)
        if not order.provider_order_id and not attempted:
            purchase_gate(order.user, order.offer)
        mode = provider_mode('paddle')
        if order.test_only != (mode == 'sandbox'):
            raise DomainError('provider_mode_mismatch', 'Order belongs to another merchant mode.', 409)
        if order.provider_order_id:
            return {'order_id': str(order.id)}
        _eligible(order, attempted)
        if not order_market_holds(order):
            raise DomainError('region_unavailable', 'Your country of residence changed after this order was created.', 403)
        if order.expires_at <= timezone.now():
            order.status = 'expired'; order.version += 1; order.save()
            return {'expired': True}
        if attempted:
            # F25: no repeated POST and no transaction search; the order lapses at expires_at.
            raise DomainError('awaiting_resolution', 'Paddle transaction creation outcome is unknown; no repeated transaction was created.', 409)
    client = paddle.PaddleClient()
    customer = ensure_customer(client, order.user, mode)
    plan = order.offer.billingplan
    verify_price(client, plan, order.offer)
    with transaction.atomic():
        current = OutboxJob.objects.select_for_update().get(pk=job.pk)
        if current.payload.get('provider_create_attempted'):
            raise DomainError('awaiting_resolution', 'Paddle transaction creation was already attempted.', 409)
        current.payload = {**current.payload, 'provider_create_attempted': True}; current.save(update_fields=['payload'])
    response = client.create_transaction(order, customer.provider_customer_id, plan.provider_plan_id)
    identity = paddle.provider_id(response.get('id'), 'txn')
    items = response.get('items') if isinstance(response.get('items'), list) else []
    prices = [item.get('price', {}).get('id') if isinstance(item, dict) and isinstance(item.get('price'), dict) else None for item in items]
    custom = response.get('custom_data') if isinstance(response.get('custom_data'), dict) else {}
    if (prices != [plan.provider_plan_id] or response.get('currency_code') != order.currency
            or response.get('customer_id') != customer.provider_customer_id
            or custom.get('maison_order_id') != str(order.id) or custom.get('maison_user') != str(order.user.public_id)):
        raise DomainError('provider_identity_mismatch', 'Paddle transaction does not match the immutable local order.', 409)
    with transaction.atomic():
        row = Order.objects.select_for_update().get(pk=order.pk)
        if row.provider_order_id and row.provider_order_id != identity:
            raise DomainError('provider_identity_mismatch', 'Paddle transaction identity changed.', 409)
        row.provider_order_id = identity
        if row.status in {'creating', 'created', 'pending'}:
            row.status = 'created'
        row.version += 1; row.save()
    return {'order_id': str(order.id), 'transaction_id': identity}


def checkout_data(row):
    """Spec 4.3 step 4: what the commerce island needs to open Paddle's overlay, or None (the caller has already applied
    the purchase gate, the order state and the residence re-check)."""
    try:
        env, _, client_token = paddle.configuration()
    except DomainError:
        return None
    if row.test_only != (env == 'sandbox'):
        return None
    from .paddle_lifecycle import RUNNING
    from .subscription_models import Subscription
    if Subscription.objects.filter(user_id=row.user_id, provider='paddle', status__in=RUNNING).exists():
        return None  # A running Pass subscription: no second payment button.
    return {'provider': 'paddle', 'environment': 'sandbox' if env == 'sandbox' else 'production', 'client_token': client_token,
            'transaction_id': row.provider_order_id, 'amount': {'amount_minor': row.total_minor, 'currency': row.currency}}


def queue_verification(user, order) -> OutboxJob:
    """Browser "checkout completed" (spec 4.3 step 5, C6, preflight F23): only queue the GET-only reconciliation; the
    worker reads the transaction from Paddle and grants. Never a provider call inside the browser request."""
    payload = {'order_id': str(order.id), 'reason': 'paddle_checkout_completed'}
    job, created = OutboxJob.objects.get_or_create(dedupe_key=f'paddle-verify:{order.id}', defaults={
        'kind': 'order_payment_reconcile', 'actor': user, 'payload': payload, 'not_before': timezone.now()})
    if not created and job.status in ('done', 'dead') and order.fulfillment_status == 'pending':
        # One pending poll per order at most: re-arm a finished one for a later completion event.
        job.status = 'pending'; job.attempts = 0; job.error_code = ''; job.not_before = timezone.now()
        job.save(update_fields=['status', 'attempts', 'error_code', 'not_before'])
    return job
