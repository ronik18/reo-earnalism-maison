"""Paddle transaction reconciliation and the subscription lifecycle (spec 4.5; C6, C7).

Every effect is applied from a Paddle API record a worker has just read (`get_transaction`, `get_subscription`), never
from a webhook body or a browser callback. Lock order: order -> payment -> subscription (the existing
order -> payment -> refund and subscription -> mandate orders are kept; nothing here locks a mandate or a refund).

- `apply_transaction` (first payment and renewal): one `Payment` with Paddle's tax, fee and earnings, the Paddle
  `Subscription`, and one platform `Entitlement` for the paid billing period. Any mismatch (amount, currency, price,
  customer, member, billing-address country, residence, late completion) records the Payment and sends the order to
  review or refund, with no grant. Maison issues no invoice for Paddle payments (C7).
- `apply_subscription`: status and period sync only; it never grants, extends or shortens an entitlement.

Paddle facts (developer.paddle.com): transaction statuses and `origin`
(https://developer.paddle.com/api-reference/transactions/get-transaction.md); `details.totals` tax/fee/earnings, whose
documented example balances `total = tax + fee + earnings` (65215 = 5315 + 3311 + 56589, same page); `payout_totals` in
the payout currency; subscription statuses `active|canceled|past_due|paused|trialing` and `current_billing_period`,
`scheduled_change`, `next_billed_at` (https://developer.paddle.com/api-reference/subscriptions/get-subscription.md).
"""
import hashlib
import json
import re
import uuid
from datetime import timedelta

from django.db import IntegrityError, transaction
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from core.api import DomainError
from core.models import OutboxJob
from core.services import audit
from . import paddle
from .gates import order_market_holds, provider_mode
from .models import BillingCustomer, Entitlement, Order, Payment, PaymentEvent
from .subscription_models import Subscription

# Subscription.status <- Paddle subscription `status`; provider_status keeps Paddle's own value.
STATUS_MAP = {'active': 'active', 'trialing': 'pending', 'past_due': 'past_due', 'paused': 'paused', 'canceled': 'cancelled'}
RENEWAL_ORIGINS = ('subscription_recurring',)
# Statuses of a running Paddle subscription: at most one per member (constraint maison_subscription_paddle_running_once).
RUNNING = ('active', 'past_due', 'paused')
FIRST_PAYMENT_ORIGINS = ('web', 'api')
_AMOUNT = re.compile(r'[0-9]{1,15}')
_RENEWAL_NAMESPACE = uuid.UUID('6f1c1f5e-7a52-4c39-9a1e-3f4a8d2b9c10')


def _source(mode):
    return 'paddle_api_' + mode


def _evidence(record) -> str:
    return hashlib.sha256(json.dumps(record, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()


def _amount(value):
    if not isinstance(value, str) or not _AMOUNT.fullmatch(value):
        raise DomainError('provider_response_invalid', 'Paddle amounts are invalid.', 503)
    return int(value)


def _when(value):
    parsed = parse_datetime(value) if isinstance(value, str) and len(value) <= 64 else None
    return parsed if parsed is not None and timezone.is_aware(parsed) else None


def _period(record, key):
    period = record.get(key) if isinstance(record.get(key), dict) else {}
    start, end = _when(period.get('starts_at')), _when(period.get('ends_at'))
    return (start, end) if start and end and end > start else (None, None)


def _facts(txn):
    """Money facts of a completed transaction; a malformed record is never stored (fail closed)."""
    details = txn.get('details') if isinstance(txn.get('details'), dict) else {}
    totals = details.get('totals') if isinstance(details.get('totals'), dict) else {}
    payout = details.get('payout_totals') if isinstance(details.get('payout_totals'), dict) else {}
    facts = {'subtotal': _amount(totals.get('subtotal')), 'tax': _amount(totals.get('tax')), 'total': _amount(totals.get('total')),
             'fee': _amount(totals.get('fee')), 'earnings': _amount(totals.get('earnings')), 'currency': totals.get('currency_code'),
             'payout_currency': payout.get('currency_code'), 'payout_earnings': _amount(payout.get('earnings')),
             'credit': _amount(totals.get('credit')), 'grand_total': _amount(totals.get('grand_total')), 'balance': _amount(totals.get('balance'))}
    if not isinstance(facts['currency'], str) or not re.fullmatch(r'[A-Z]{3}', facts['currency']) or facts['total'] <= 0 \
            or not isinstance(facts['payout_currency'], str) or not re.fullmatch(r'[A-Z]{3}', facts['payout_currency']):
        raise DomainError('provider_response_invalid', 'Paddle transaction totals are invalid.', 503)
    if facts['tax'] + facts['fee'] + facts['earnings'] != facts['total']:
        # Spec 3.4/9 and preflight F9: the identity is checked on the fetched record; no Payment is stored and the job
        # blocks for review instead of writing unbalanced revenue.
        raise DomainError('awaiting_resolution', 'Paddle tax, fee and earnings do not add up to the total.', 409)
    return facts


def _paid_in_money(facts):
    """Task 5 review minor 7: `total` is after tax and discount but before credits; `credit` is the credit applied
    (a customer credit balance or an adjustment), `grand_total` what is owed after credits and `balance` what is still
    due after payments (developer.paddle.com transaction totals, `grand_total` changelog
    https://developer.paddle.com/changelog/2023/transaction-totals-grand-total). A Pass period is granted only when the
    whole price was paid in money: no credit, `grand_total == total` and nothing left due. Anything else is review."""
    return facts['credit'] == 0 and facts['grand_total'] == facts['total'] and facts['balance'] == 0


def _country(txn):
    address = txn.get('address') if isinstance(txn.get('address'), dict) else {}
    code = address.get('country_code')
    return code if isinstance(code, str) and re.fullmatch(r'[A-Z]{2}', code) else ''


def _price_ids(txn):
    items = txn.get('items') if isinstance(txn.get('items'), list) else []
    return [item.get('price', {}).get('id') if isinstance(item, dict) and isinstance(item.get('price'), dict) else None for item in items]


def _amount_holds(market, facts, price_minor):
    """Spec 4.2: US prices are tax-exclusive (subtotal = price, total = subtotal + tax); GB prices tax-inclusive
    (total = price)."""
    if paddle.REQUIRED_TAX_MODE.get(market) == 'external':
        return facts['subtotal'] == price_minor and facts['total'] == facts['subtotal'] + facts['tax']
    if paddle.REQUIRED_TAX_MODE.get(market) == 'internal':
        return facts['total'] == price_minor
    return False


def _review_job(order, payment, reason):
    from .services import _review_job as queue
    queue(order, payment, reason)


def _event(event_id, event_hash):
    """The locked webhook receipt for this effect, or None; a receipt whose content changed is refused."""
    if not event_id:
        return None
    event = PaymentEvent.objects.select_for_update().filter(provider='paddle', provider_event_id=event_id).first()
    if event and event_hash is not None and event.body_sha256 != event_hash:
        raise DomainError('event_payload_mismatch', 'An event ID was reused with different facts.', 409)
    return event


def _link(event, payment):
    if event and (event.payment_id != payment.pk or event.status != 'applied'):
        event.payment = payment; event.status = 'applied'; event.save(update_fields=['payment', 'status'])


def _result(order, payment=None, **extra):
    return {'order_id': str(order.id), 'status': order.status, 'fulfillment_status': order.fulfillment_status,
            'payment_id': str(payment.id) if payment else None, **extra}


def apply_transaction(txn: dict, *, event_id: 'str | None', event_hash: 'str | None') -> dict:
    """Apply one Paddle transaction read from the API (spec 4.5). Not `completed`: no effect."""
    if not isinstance(txn, dict):
        raise DomainError('provider_response_invalid', 'Paddle transaction is invalid.', 503)
    txn_id = paddle.provider_id(txn.get('id'), 'txn')
    if txn.get('status') != 'completed':
        return {'transaction_id': txn_id, 'transaction_status': str(txn.get('status'))[:32], 'applied': False}
    mode = provider_mode('paddle')
    facts = _facts(txn)
    if txn.get('origin') in RENEWAL_ORIGINS:
        return _apply_renewal(txn, txn_id, facts, mode, event_id, event_hash)
    if txn.get('origin') not in FIRST_PAYMENT_ORIGINS:
        raise DomainError('awaiting_resolution', 'This Paddle transaction origin is not a Pass payment; staff review is required.', 409)
    custom = txn.get('custom_data') if isinstance(txn.get('custom_data'), dict) else {}
    try:
        order_id = uuid.UUID(str(custom.get('maison_order_id')))
    except ValueError:
        raise DomainError('awaiting_resolution', 'A completed Paddle transaction names no Maison order; staff review is required.', 409)
    if not Order.objects.filter(pk=order_id, provider='paddle').exists():
        raise DomainError('awaiting_resolution', 'A completed Paddle transaction names an unknown order; staff review is required.', 409)
    now = timezone.now()
    with transaction.atomic():
        order = Order.objects.select_for_update(of=('self',)).select_related('offer', 'offer__billingplan', 'user').get(pk=order_id)
        # Member lock (after the order lock): two of a member's orders completing at once see each other's Subscription.
        from django.contrib.auth import get_user_model
        get_user_model().objects.select_for_update().filter(pk=order.user_id).first()
        if order.test_only != (mode == 'sandbox'):
            raise DomainError('provider_mode_mismatch', 'Payment and order merchant modes differ.', 409)
        event = _event(event_id, event_hash)
        existing = Payment.objects.select_for_update().filter(provider='paddle', provider_payment_id=txn_id).first()
        if existing:
            if existing.order_id != order.id or existing.amount_minor != facts['total'] or existing.currency != facts['currency']:
                raise DomainError('payment_identity_mismatch', 'Payment identity cannot be reassigned.', 409)
            _link(event, existing)
            return _result(order, existing, applied=True, duplicate=True)
        sub_id = txn.get('subscription_id')
        if order.provider_order_id and order.provider_order_id != txn_id:
            # Task 5 review minor 4: another transaction whose custom_data names this order. Record its money for review
            # without touching the order, so the member's own transaction stays grantable.
            payment = _record_payment(order, txn, txn_id, facts, mode, now)
            _link(event, payment)
            _review_job(order, payment, 'foreign_transaction')
            _orphan(order, payment, sub_id, txn, mode)
            audit(order.user, 'payment.foreign_transaction_recorded', order, {'source': _source(mode)})
            return _result(order, payment, applied=True, foreign=True)
        customer = BillingCustomer.objects.filter(user=order.user, provider='paddle', mode=mode).first()
        plan = order.offer.billingplan
        start, end = _period(txn, 'billing_period')
        reasons = []
        if order.provider_order_id != txn_id: reasons.append('transaction')
        if facts['currency'] != order.currency: reasons.append('currency')
        if not _amount_holds(order.market, facts, order.total_minor): reasons.append('amount')
        if not _paid_in_money(facts): reasons.append('credit')
        if _price_ids(txn) != [plan.provider_plan_id]: reasons.append('price')
        if not customer or txn.get('customer_id') != customer.provider_customer_id: reasons.append('customer')
        if custom.get('maison_user') != str(order.user.public_id): reasons.append('member')
        if _country(txn) != order.market: reasons.append('country')
        if not isinstance(sub_id, str) or not re.fullmatch(r'sub_[a-z0-9]{26}', sub_id) or not start: reasons.append('subscription')
        late = order.status in ('expired', 'cancelled', 'failed') or (order.provider_order_id is None and order.expires_at <= now)
        payment = _record_payment(order, txn, txn_id, facts, mode, now)
        _link(event, payment)
        granted = False
        already_paid = order.status == 'paid'
        order.status = 'paid'; order.paid_at = order.paid_at or now; order.version += 1
        if late and (order.provider_order_id is None or not reasons or reasons == ['transaction']):
            # F25: completion of an order that lapsed (an unknown create outcome, or expired/cancelled): refund review.
            order.fulfillment_status = 'refund_pending'; _review_job(order, payment, 'late_capture')
        elif reasons:
            order.fulfillment_status = 'review'; _review_job(order, payment, 'payment_mismatch:' + ','.join(reasons))
        elif already_paid:
            _review_job(order, payment, 'duplicate_capture')
        elif not order_market_holds(order):
            order.fulfillment_status = 'review'; _review_job(order, payment, 'residence_changed')
        else:
            sub = Subscription.objects.select_for_update().filter(provider='paddle', provider_subscription_id=sub_id).first()
            running = Subscription.objects.select_for_update().filter(user=order.user, provider='paddle', status__in=RUNNING).exclude(
                provider_subscription_id=sub_id).exists()
            if sub and (sub.user_id != order.user_id or sub.plan_id != plan.pk):
                order.fulfillment_status = 'review'; _review_job(order, payment, 'subscription_identity')
            elif sub and sub.disputed_at:
                order.fulfillment_status = 'review'; _review_job(order, payment, 'subscription_disputed')
            elif running:
                # One running Pass subscription per member (owner/root ruling): a second one is never created or granted;
                # staff refund it and cancel it in Paddle through the refund review.
                order.fulfillment_status = 'review'; _review_job(order, payment, 'subscription_exists')
            else:
                if sub is None:
                    sub = Subscription.objects.create(user=order.user, plan=plan, provider='paddle', provider_subscription_id=sub_id,
                        provider_customer_id=customer.provider_customer_id, market=order.market, provider_status='active', status='active',
                        current_period_start=start, current_period_end=end, paid_through=end, next_charge_at=end)
                elif sub.paid_through is None or sub.paid_through < end:
                    sub.current_period_start, sub.current_period_end, sub.paid_through = start, end, end
                    sub.version += 1; sub.save(update_fields=['current_period_start', 'current_period_end', 'paid_through', 'version'])
                order.subscription = sub
                order.fulfillment_status = 'granted'
                order.save()
                Entitlement.objects.get_or_create(grant_key=f'paddle-txn:{txn_id}', defaults={
                    'user': order.user, 'source': 'subscription_invoice', 'scope': 'platform', 'order': order,
                    'formats': order.offer_snapshot.get('formats') or order.offer.formats, 'valid_from': start, 'valid_until': end})
                _wake_subscription_events(sub_id)
                granted = True
        _wake_waiting_resources(txn_id)
        if not granted:
            _orphan(order, payment, sub_id, txn, mode)
        order.save()
        audit(order.user, 'payment.capture_applied', order, {'source': _source(mode), 'fulfillment': order.fulfillment_status})
        return _result(order, payment, applied=True)


def _record_payment(order, txn, txn_id, facts, mode, now):
    return Payment.objects.create(order=order, provider='paddle', provider_payment_id=txn_id, amount_minor=facts['total'],
        currency=facts['currency'], tax_minor=facts['tax'], fee_minor=facts['fee'], earnings_minor=facts['earnings'],
        payout_currency=facts['payout_currency'], payout_earnings_minor=facts['payout_earnings'], billing_country=_country(txn),
        verification_source=_source(mode), evidence_sha256=_evidence(txn), captured_at=now)


def _orphan(order, payment, sub_id, txn, mode):
    """Task 5 review minor 5: a reviewed payment that started a Paddle subscription Maison never bound would renew
    silently. Queue its period-end cancellation (GET first, one POST); the charges stay in refund review."""
    customer = txn.get('customer_id')
    if not (isinstance(sub_id, str) and re.fullmatch(r'sub_[a-z0-9]{26}', sub_id)
            and isinstance(customer, str) and re.fullmatch(r'ctm_[a-z0-9]{26}', customer)):
        return None
    if Subscription.objects.filter(provider='paddle', provider_subscription_id=sub_id).exists():
        return None
    from .subscription_worker import queue_orphan_cancel
    return queue_orphan_cancel(order, payment, sub_id, customer, mode)


def _apply_orphan_renewal(txn, txn_id, sub_id, facts, mode, event_id, event_hash):
    """A renewal of a Paddle subscription whose first payment went to review (no Maison Subscription): record the charge
    on the reviewed order for refund review, never a grant, and make sure its cancellation is queued."""
    origin = OutboxJob.objects.filter(kind='subscription_reconcile', payload__orphan=True, payload__provider_resource_id=sub_id).order_by('created_at').first()
    if origin is None:
        return None
    now = timezone.now()
    with transaction.atomic():
        order = Order.objects.select_for_update(of=('self',)).select_related('user').get(pk=origin.payload['order_id'])
        if order.test_only != (mode == 'sandbox'):
            raise DomainError('provider_mode_mismatch', 'Payment and order merchant modes differ.', 409)
        if txn.get('customer_id') != origin.payload.get('provider_customer_id'):
            raise DomainError('awaiting_resolution', 'A renewal of an unbound subscription names another customer; staff review is required.', 409)
        event = _event(event_id, event_hash)
        existing = Payment.objects.select_for_update().filter(provider='paddle', provider_payment_id=txn_id).first()
        if existing:
            if existing.order_id != order.id or existing.amount_minor != facts['total'] or existing.currency != facts['currency']:
                raise DomainError('payment_identity_mismatch', 'Payment identity cannot be reassigned.', 409)
            _link(event, existing)
            return _result(order, existing, applied=True, duplicate=True)
        payment = _record_payment(order, txn, txn_id, facts, mode, now)
        _link(event, payment)
        _review_job(order, payment, 'unbound_subscription_renewal')
        _orphan(order, payment, sub_id, txn, mode)
        _wake_waiting_resources(txn_id)
        audit(order.user, 'payment.unbound_renewal_recorded', order, {'source': _source(mode)})
        return _result(order, payment, applied=True, unbound=True)


def _renewal_order(sub, txn_id, offer):
    """The renewal cycle order: operation id uuid5(txn id), so a repeat is the same row (spec 4.5)."""
    operation_id = uuid.uuid5(_RENEWAL_NAMESPACE, txn_id)
    row = Order.objects.select_for_update(of=('self',)).filter(user=sub.user, operation_id=operation_id).first()
    if row:
        return row
    first = Order.objects.filter(subscription=sub, kind='checkout').order_by('created_at').first()
    snapshot = dict(first.offer_snapshot) if first else {'kind': offer.kind, 'market': offer.market, 'edition_id': None,
        'formats': offer.formats, 'duration_seconds': offer.duration_seconds, 'terms_version': offer.terms_version,
        'offer_version': offer.version, 'test_only': offer.test_only, 'territory': sub.market}
    now = timezone.now()
    try:
        with transaction.atomic():
            Order.objects.create(user=sub.user, offer=offer, operation_id=operation_id, request_sha256=hashlib.sha256(txn_id.encode()).hexdigest(),
                total_minor=offer.price_minor, currency=offer.currency, provider='paddle', market=sub.market, kind='renewal', subscription=sub,
                provider_order_id=txn_id, test_only=offer.test_only, status='pending', return_path='/vault/', expires_at=now + timedelta(minutes=30),
                offer_snapshot=snapshot)
    except IntegrityError:
        pass  # A concurrent worker created it; read it under the lock below.
    return Order.objects.select_for_update(of=('self',)).get(user=sub.user, operation_id=operation_id)


def _apply_renewal(txn, txn_id, facts, mode, event_id, event_hash):
    sub_id = txn.get('subscription_id')
    if not isinstance(sub_id, str):
        raise DomainError('awaiting_resolution', 'A renewal names no subscription.', 409)
    found = Subscription.objects.select_related('plan__offer', 'user').filter(provider='paddle', provider_subscription_id=sub_id).first()
    if not found:
        unbound = _apply_orphan_renewal(txn, txn_id, sub_id, facts, mode, event_id, event_hash)
        if unbound is not None:
            return unbound
        raise DomainError('awaiting_resolution', 'A renewal arrived for an unknown subscription; staff review is required.', 409)
    offer = found.plan.offer
    if offer.test_only != (mode == 'sandbox'):
        raise DomainError('provider_mode_mismatch', 'Payment and subscription merchant modes differ.', 409)
    now = timezone.now()
    with transaction.atomic():
        order = _renewal_order(found, txn_id, offer)
        if order.subscription_id != found.pk or order.provider_order_id != txn_id:
            raise DomainError('payment_identity_mismatch', 'Renewal order identity changed.', 409)
        event = _event(event_id, event_hash)
        existing = Payment.objects.select_for_update().filter(provider='paddle', provider_payment_id=txn_id).first()
        if existing:
            if existing.order_id != order.id or existing.amount_minor != facts['total'] or existing.currency != facts['currency']:
                raise DomainError('payment_identity_mismatch', 'Payment identity cannot be reassigned.', 409)
            _link(event, existing)
            return _result(order, existing, applied=True, duplicate=True)
        sub = Subscription.objects.select_for_update().get(pk=found.pk)
        start, end = _period(txn, 'billing_period')
        custom = txn.get('custom_data') if isinstance(txn.get('custom_data'), dict) else {}
        reasons = []
        if facts['currency'] != order.currency: reasons.append('currency')
        if not _amount_holds(order.market, facts, order.total_minor): reasons.append('amount')
        if not _paid_in_money(facts): reasons.append('credit')
        if _price_ids(txn) != [sub.plan.provider_plan_id]: reasons.append('price')
        if txn.get('customer_id') != sub.provider_customer_id: reasons.append('customer')
        if custom.get('maison_user') not in (None, str(sub.user.public_id)): reasons.append('member')
        country = _country(txn)
        if country != sub.market: reasons.append('country')  # a missing address fails closed, as on the first payment
        if not start: reasons.append('period')
        if sub.status in ('cancelled', 'completed', 'expired'): reasons.append('subscription_state')
        if sub.disputed_at: reasons.append('disputed')  # root ruling: no renewal is granted after a chargeback
        payment = _record_payment(order, txn, txn_id, facts, mode, now)
        _link(event, payment)
        order.status = 'paid'; order.paid_at = order.paid_at or now; order.version += 1
        valid_from = max(sub.paid_through, start) if sub.paid_through and start else start
        if not reasons and not (end and valid_from and end > valid_from):
            reasons.append('period')
        if reasons:
            order.fulfillment_status = 'review'; order.save(); _review_job(order, payment, 'payment_mismatch:' + ','.join(reasons))
        else:
            order.fulfillment_status = 'granted'; order.save()
            Entitlement.objects.get_or_create(grant_key=f'paddle-txn:{txn_id}', defaults={
                'user': sub.user, 'source': 'subscription_invoice', 'scope': 'platform', 'order': order,
                'formats': order.offer_snapshot.get('formats') or offer.formats, 'valid_from': valid_from, 'valid_until': end})
            sub.current_period_start, sub.current_period_end, sub.paid_through, sub.next_charge_at = start, end, end, end
            if sub.status in ('pending', 'past_due'):
                sub.status = 'active'
            sub.version += 1; sub.save()
        _wake_waiting_resources(txn_id)
        audit(sub.user, 'payment.renewal_applied', order, {'source': _source(mode), 'fulfillment': order.fulfillment_status})
        return _result(order, payment, applied=True)


def _wake_subscription_events(sub_id):
    """Subscription events that arrived before their first transaction wait blocked (preflight F24); once the
    transaction has bound the subscription they are due again, still GET-only."""
    OutboxJob.objects.filter(kind='payment_event_reconcile', status='blocked', error_code='awaiting_resolution',
                             payload__provider='paddle', payload__resource_id=sub_id).update(
        status='pending', error_code='', attempts=0, not_before=timezone.now())


def _wake_waiting_resources(txn_id):
    """Adjustment and transaction receipts that arrived before Maison recorded the payment they name wait blocked as
    `awaiting_resolution` (a chargeback or refund that overtakes `transaction.completed`; a renewal that overtakes its
    first payment). Their payload names only the adjustment or transaction id, not the payment, so every such waiting
    receipt is made due once a payment is recorded: each re-reads Paddle's API (GET only) and either applies or blocks
    again. The set is bounded by the receipts actually waiting."""
    waiting = OutboxJob.objects.filter(kind='payment_event_reconcile', status='blocked', error_code='awaiting_resolution',
                                       payload__provider='paddle').exclude(payload__resource_id=txn_id)
    ids = [pk for pk, kind in waiting.values_list('pk', 'payload__event_type')
           if isinstance(kind, str) and kind.startswith(('adjustment.', 'transaction.'))]
    if ids:
        OutboxJob.objects.filter(pk__in=ids, status='blocked').update(status='pending', error_code='', attempts=0, not_before=timezone.now())


def apply_subscription(sub: dict) -> dict:
    """Status and period sync from a Paddle subscription record; never grants, extends or shortens access.

    A subscription Maison has not bound yet (its first transaction not applied) is `awaiting_resolution`: the job
    blocks with no Subscription or Entitlement, and `apply_transaction` re-queues it (F24).
    """
    if not isinstance(sub, dict):
        raise DomainError('provider_response_invalid', 'Paddle subscription is invalid.', 503)
    sub_id = paddle.provider_id(sub.get('id'), 'sub')
    status = sub.get('status')
    if status not in STATUS_MAP:
        raise DomainError('provider_response_invalid', 'Paddle subscription status is not recognized.', 503)
    mode = provider_mode('paddle')
    with transaction.atomic():
        row = Subscription.objects.select_for_update().select_related('plan__offer').filter(provider='paddle', provider_subscription_id=sub_id).first()
        if row is None:
            raise DomainError('awaiting_resolution', 'This subscription waits for its first completed transaction.', 409)
        if row.plan.offer.test_only != (mode == 'sandbox'):
            raise DomainError('provider_mode_mismatch', 'Subscription and merchant modes differ.', 409)
        if sub.get('customer_id') != row.provider_customer_id:
            raise DomainError('awaiting_resolution', 'Paddle subscription customer does not match the bound agreement.', 409)
        before = (row.status, row.provider_status, row.current_period_start, row.current_period_end, row.next_charge_at, row.cancel_at_period_end)
        start, end = _period(sub, 'current_billing_period')
        if start:
            row.current_period_start, row.current_period_end = start, end
        row.provider_status = status
        row.status = STATUS_MAP[status]
        row.next_charge_at = None if status == 'canceled' else _when(sub.get('next_billed_at'))
        change = sub.get('scheduled_change') if isinstance(sub.get('scheduled_change'), dict) else {}
        if change.get('action') == 'cancel' and not row.cancel_at_period_end:
            # Cancelled in Paddle (e.g. its customer portal): record the intent; it is never silently undone.
            row.cancel_at_period_end = True; row.cancellation_requested_at = row.cancellation_requested_at or timezone.now()
        after = (row.status, row.provider_status, row.current_period_start, row.current_period_end, row.next_charge_at, row.cancel_at_period_end)
        if after != before:
            row.version += 1; row.save()
        return {'subscription_id': str(row.pk), 'status': row.status, 'provider_status': row.provider_status, 'applied': True}


def process_event(job) -> dict:
    """The Paddle branch of `payment_event_reconcile` (spec 4.4): re-read the resource from Paddle's API, then apply."""
    event = PaymentEvent.objects.get(pk=job.payload['event_id'], provider='paddle')
    if event.body_sha256 != job.payload.get('body_sha256') or event.provider_event_id != job.payload.get('provider_event_id'):
        raise DomainError('event_payload_mismatch', 'Event receipt identity changed.', 409)
    if event.status == 'applied':
        return {'event_id': str(event.id), 'status': 'applied'}
    event_type = job.payload.get('event_type', '')
    resource = job.payload.get('resource_id')
    if event_type.startswith('adjustment.'):
        # Refunds and chargebacks (spec 4.6): the adjustment re-read from Paddle's API, applied by the refund handler.
        from .refunds import apply_adjustment
        result = apply_adjustment(paddle.PaddleClient().get_adjustment(resource))
    elif event_type.startswith('transaction.'):
        result = apply_transaction(paddle.PaddleClient().get_transaction(resource), event_id=event.provider_event_id, event_hash=event.body_sha256)
        if event_type == 'transaction.completed' and not result.get('applied'):
            # The API record lags the event: retry on the job schedule (GET only), never apply the webhook body.
            raise DomainError('payment_pending', 'Paddle has not completed this transaction yet.', 409)
    elif event_type.startswith('subscription.'):
        result = apply_subscription(paddle.PaddleClient().get_subscription(resource))
    else:
        raise DomainError('event_not_supported', 'This Paddle event has no effect.', 409)
    with transaction.atomic():
        row = PaymentEvent.objects.select_for_update().get(pk=event.pk)
        if row.status != 'applied' and result.get('applied'):
            row.status = 'applied'; row.save(update_fields=['status'])
    return {'event_id': str(event.id), 'status': 'applied' if result.get('applied') else 'no_effect', 'result': result}


def reconcile_order(order) -> dict:
    """GET-only reconciliation of one Paddle order (browser verify, staff reconcile): read the transaction, apply it.
    A transaction not yet completed is `payment_pending`, retried on the job schedule (the poll)."""
    mode = provider_mode('paddle')
    if order.test_only != (mode == 'sandbox'):
        raise DomainError('provider_mode_mismatch', 'Order belongs to another merchant mode.', 409)
    if not order.provider_order_id:
        return {'order_id': str(order.id), 'status': order.status, 'fulfillment_status': order.fulfillment_status}
    result = apply_transaction(paddle.PaddleClient().get_transaction(order.provider_order_id), event_id=None, event_hash=None)
    if not result.get('applied'):
        raise DomainError('payment_pending', 'Payment has not completed.', 409)
    order.refresh_from_db()
    return {'order_id': str(order.id), 'status': order.status, 'fulfillment_status': order.fulfillment_status}
