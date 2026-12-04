"""Xendit hosted-invoice checkout, authenticated webhook receipts and API-verified capture (SG, PH, TH; prepaid Pass only).

Flow: `create_order` queues a `checkout_reconcile` job; `prepare_invoice` creates the hosted invoice once (attempt marker
before network I/O, never a blind second POST), stores its id as the order's provider id and the browser is sent to
Xendit's hosted page. A webhook (token-authenticated) or the member's "I paid" poll only queues a reconcile job; the job
re-reads the invoice from Xendit's API and only then applies the capture. Nothing is granted from a webhook body or a
browser redirect. Field names are in billing/xendit_fields.py (VERIFY against Xendit docs/sandbox).
"""
import hashlib
import json
import re
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from core.api import DomainError
from core.models import OutboxJob
from . import xendit, xendit_fields as F
from .gates import order_market_holds, purchase_gate
from .markets import MARKETS, XENDIT_PASS_CODES
from .models import Order, PaymentEvent

_EVENT_ID = re.compile(r'[A-Za-z0-9_.:-]{1,128}')


def eligible(user, offer):
    """Xendit-specific checks after the gate and the market resolution (billing.checkout.eligible)."""
    mode, _, _ = xendit.configuration()
    if mode != 'test':
        # Live needs a per-market tax invoice/receipt (Maison is the seller) that does not exist yet: refused, not faked.
        raise DomainError('provider_not_enabled', 'Live Xendit checkout needs the market invoice policy, which is not built.', 503)
    if (offer.test_only != (mode == 'test') or not offer.active or not offer.approved or offer.kind != 'one_time_pass'
            or XENDIT_PASS_CODES.get(offer.market) != offer.code or offer.edition_id or offer.track_id or not offer.formats):
        raise DomainError('offer_unavailable', 'This offer is not qualified.', 409)
    if offer.expires_at and offer.expires_at <= timezone.now():
        raise DomainError('offer_expired', 'This offer expired.', 409)
    xendit.tax_config(offer.market)  # fail closed without the owner's tax configuration


def offer_tax(offer):
    return xendit.tax_config(offer.market) if offer.provider == 'xendit' else None


def order_snapshot_extra(offer):
    """Frozen into the order snapshot: the tax the buyer was shown and the invoice must carry."""
    tax = xendit.tax_config(offer.market)
    net, amount = xendit.tax_figures(offer.price_minor, tax)
    return {'tax': {**tax, 'net_minor': net, 'tax_minor': amount}}


def prepare_invoice(job):
    with transaction.atomic():
        current = OutboxJob.objects.select_for_update().get(pk=job.pk)
        order = Order.objects.select_for_update(of=('self',)).select_related('offer', 'user').get(pk=current.payload['order_id'], provider='xendit')
        attempted = current.payload.get('provider_create_attempted', False)
        if not order.provider_order_id and not attempted:
            purchase_gate(order.user, order.offer)
        mode, _, _ = xendit.configuration()
        if order.test_only != (mode == 'test'):
            raise DomainError('provider_mode_mismatch', 'Order belongs to another merchant mode.', 409)
        if order.provider_order_id:
            return {'order_id': str(order.id)}
        from .checkout import eligible as checkout_eligible
        checkout_eligible(order.user, order.offer, order.offer_snapshot['territory'], allow_existing=attempted)
        if not order_market_holds(order):
            raise DomainError('region_unavailable', 'Your country of residence changed after this order was created.', 403)
        if order.expires_at <= timezone.now():
            order.status = 'expired'; order.version += 1; order.save()
            return {'expired': True}
        if not attempted:
            current.payload = {**current.payload, 'provider_create_attempted': True}
            current.save(update_fields=['payload'])
    client = xendit.XenditClient()
    if attempted:
        response = client.find_invoice(order)
        if not response:
            raise DomainError('awaiting_resolution', 'Xendit invoice creation outcome requires reconciliation; no repeated invoice was created.', 409)
    else:
        locale = 'bn' if order.return_path.startswith('/bn/') else 'en'
        back = f"{settings.PUBLIC_BASE_URL.rstrip('/')}/{locale}/checkout/{order.id}/?xendit_return=1"
        response = client.create_invoice(order, order.offer.name, back, back)
    invoice_id = response.get(F.K_ID)
    if not F.valid_invoice_id(invoice_id):
        raise DomainError('invalid_provider_identity', 'Provider identity is invalid.', 422)
    currency = MARKETS[order.market][1]
    if (response.get(F.K_EXTERNAL_ID) != str(order.id) or response.get(F.K_CURRENCY) != order.currency or order.currency != currency
            or xendit.amount_minor(response, currency) != order.total_minor):
        raise DomainError('provider_identity_mismatch', 'Xendit invoice does not match the immutable local order.', 409)
    with transaction.atomic():
        row = Order.objects.select_for_update().get(pk=order.pk)
        if row.provider_order_id and row.provider_order_id != invoice_id:
            raise DomainError('provider_identity_mismatch', 'Xendit invoice identity changed.', 409)
        row.provider_order_id = invoice_id
        if row.status in {'creating', 'created', 'pending'}:
            row.status = 'created'
        row.version += 1; row.save()
    return {'order_id': str(order.id), 'invoice_id': invoice_id}


def checkout_data(row):
    """What the browser needs: the hosted page URL of the order's invoice (fixed Xendit host), or None."""
    try:
        mode, _, _ = xendit.configuration()
    except DomainError:
        return None
    if mode != 'test' or row.test_only != (mode == 'test') or not F.valid_invoice_id(row.provider_order_id):
        return None
    return {'provider': 'xendit', 'checkout_url': F.checkout_url(row.provider_order_id), 'mode': mode,
            'amount': {'amount_minor': row.total_minor, 'currency': row.currency}}


def queue_verification(user, order):
    """Browser return from the hosted page: only queue the GET-only reconciliation. The worker reads the invoice from Xendit."""
    job, created = OutboxJob.objects.get_or_create(dedupe_key=f'xendit-verify:{order.id}', defaults={
        'kind': 'order_payment_reconcile', 'actor': user, 'payload': {'order_id': str(order.id), 'reason': 'xendit_checkout_returned'},
        'not_before': timezone.now()})
    if not created and job.status in ('done', 'dead') and order.fulfillment_status == 'pending':
        job.status = 'pending'; job.attempts = 0; job.error_code = ''; job.not_before = timezone.now()
        job.save(update_fields=['status', 'attempts', 'error_code', 'not_before'])
    return job


def reconcile_payment(order, event_id=None, event_hash=None):
    """Re-read the invoice from Xendit and apply the capture only for a paid invoice that matches the immutable order."""
    mode, _, _ = xendit.configuration()
    if order.test_only != (mode == 'test') or mode != 'test':
        raise DomainError('provider_mode_mismatch', 'Order belongs to another merchant mode.', 409)
    if not F.valid_invoice_id(order.provider_order_id):
        raise DomainError('payment_order_pending', 'The Xendit invoice must exist before its payment.', 503)
    row = xendit.XenditClient().fetch_invoice(order.provider_order_id)
    if row.get(F.K_ID) != order.provider_order_id or row.get(F.K_EXTERNAL_ID) != str(order.id):
        raise DomainError('payment_identity_mismatch', 'Xendit invoice belongs to another order.', 409)
    status = row.get(F.K_STATUS)
    if status in F.STATUS_EXPIRED:
        with transaction.atomic():
            locked = Order.objects.select_for_update().get(pk=order.pk)
            if locked.status in ('creating', 'created', 'pending'):
                locked.status = 'expired'; locked.version += 1; locked.save()
        raise DomainError('payment_pending', 'The invoice expired without payment.', 409)
    if status not in F.STATUS_PAID:
        raise DomainError('payment_pending', 'Payment has not been completed.', 409)
    currency = row.get(F.K_CURRENCY)
    if not isinstance(currency, str) or currency not in {c for _, c in MARKETS.values()}:
        raise DomainError('provider_response_invalid', 'Xendit payment facts are invalid.', 503)
    amount = xendit.amount_minor(row, currency)
    if amount <= 0:
        raise DomainError('provider_response_invalid', 'Xendit payment facts are invalid.', 503)
    payment_id = row.get(F.K_PAYMENT_ID)
    payment_id = payment_id if isinstance(payment_id, str) and 0 < len(payment_id) <= 100 else row[F.K_ID]  # VERIFY: payment id field
    from .services import CaptureFacts, apply_capture
    facts = CaptureFacts('xendit', payment_id, order.provider_order_id, amount, currency, event_hash or xendit.evidence_hash(row), 'xendit_api_' + mode)
    return apply_capture(order.id, facts, event_id=event_id, territory=order.offer_snapshot.get('territory'))


def reconcile_order(order):
    if order.provider != 'xendit':
        raise DomainError('order_reconciliation_unavailable', 'Only Xendit orders are reconciled here.', 409)
    if not order.provider_order_id:
        original = OutboxJob.objects.filter(dedupe_key=f'checkout:{order.id}').first()
        if not original:
            raise DomainError('order_reconciliation_unavailable', 'The original checkout intent is required.', 409)
        prepare_invoice(original); order.refresh_from_db()
    if order.provider_order_id:
        try:
            reconcile_payment(order)
        except DomainError as error:
            if error.code != 'payment_pending':
                raise
    order.refresh_from_db()
    return {'order_id': str(order.id), 'status': order.status, 'fulfillment_status': order.fulfillment_status}


def process_event(job):
    event = PaymentEvent.objects.get(pk=job.payload['event_id'], provider='xendit')
    if event.body_sha256 != job.payload.get('body_sha256'):
        raise DomainError('event_payload_mismatch', 'Event receipt identity changed.', 409)
    if event.status == 'applied':
        return {'event_id': str(event.id), 'status': 'applied'}
    order = Order.objects.filter(provider='xendit', provider_order_id=job.payload.get('resource_id')).first()
    if not order:
        raise DomainError('payment_order_pending', 'The Xendit invoice must be reconciled before its event.', 503)
    try:
        reconcile_payment(order, event_id=event.provider_event_id, event_hash=event.body_sha256)
    except DomainError as error:
        if error.code == 'payment_pending' and job.payload.get('event_type') == 'invoice.expired':
            return {'event_id': str(event.id), 'status': 'expired'}
        raise
    return {'event_id': str(event.id), 'status': 'applied'}


# --- webhook intake -------------------------------------------------------------------------------------------------

def content_sha256(data):
    stable = {key: data.get(key) for key in F.WEBHOOK_STABLE_KEYS if key in data}
    return hashlib.sha256(json.dumps(stable, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()


@transaction.atomic
def receive_event(data, webhook_id=None):
    """One receipt per event id, one reconcile job. The body is only a trigger: ids and a stable content hash are stored,
    no raw payload, and the job re-reads the invoice from Xendit before any effect."""
    if not isinstance(data, dict):
        raise DomainError('invalid_webhook', 'An event object is required.', 400)
    invoice_id, status = data.get(F.K_ID), data.get(F.K_STATUS)
    if not F.valid_invoice_id(invoice_id) or not isinstance(status, str) or not 0 < len(status) <= 32:
        raise DomainError('invalid_webhook', 'A bounded invoice event is required.', 400)
    event_id = webhook_id if webhook_id else f'{invoice_id}:{status}'
    if not isinstance(event_id, str) or not _EVENT_ID.fullmatch(event_id):
        raise DomainError('invalid_webhook', 'A bounded event ID is required.', 400)
    content = content_sha256(data)
    event, created = PaymentEvent.objects.get_or_create(provider='xendit', provider_event_id=event_id, defaults={
        'body_sha256': content, 'status': 'received', 'event_type': 'invoice.' + status.lower()})
    event = PaymentEvent.objects.select_for_update().get(pk=event.pk)
    if event.body_sha256 != content:
        raise DomainError('event_payload_mismatch', 'An event ID was reused with different content.', 409)
    if not created:
        return {'received': True, 'duplicate': True}
    error = '' if status in F.STATUS_PAID | F.STATUS_EXPIRED else 'event_not_supported'
    OutboxJob.objects.get_or_create(dedupe_key=f'payment-event:{event.id}', defaults={
        'kind': 'payment_event_reconcile', 'status': 'blocked' if error else 'pending', 'error_code': error, 'not_before': timezone.now(),
        'payload': {'provider': 'xendit', 'event_id': str(event.id), 'provider_event_id': event_id, 'body_sha256': content,
                    'event_type': event.event_type, 'resource_id': invoice_id}})
    return {'received': True, 'duplicate': False}
