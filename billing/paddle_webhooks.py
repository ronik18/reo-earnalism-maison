"""Signed Paddle webhook receipts (spec 4.4): verify the raw body, store ids and the body hash, queue reconciliation.

No raw payload is retained and nothing is granted here: the `payment_event_reconcile` job re-reads the transaction,
subscription or adjustment from Paddle's API before any effect (C6). Replays inside the 300-second window are
harmless: the receipt is deduplicated on Paddle's `event_id` and a reused id with a different body is refused.
"""
import hashlib
import hmac
import re

from django.db import transaction
from django.utils import timezone

from core.api import DomainError
from core.models import OutboxJob
from .models import PaymentEvent
from .paddle import provider_id

TOLERANCE_SECONDS = 300  # C11: our choice, absorbs clock skew and queueing; Paddle's SDK window is shorter.
MAX_BODY_BYTES = 1048576
MAX_HEADER_CHARS = 1024

# Event type -> id prefix of `data.id` (spec 4.4). Every other signed type is recorded `event_not_supported`.
HANDLED_TYPES = {
    'transaction.completed': 'txn', 'transaction.paid': 'txn', 'transaction.payment_failed': 'txn',
    'subscription.created': 'sub', 'subscription.activated': 'sub', 'subscription.updated': 'sub',
    'subscription.past_due': 'sub', 'subscription.canceled': 'sub', 'subscription.paused': 'sub',
    'subscription.resumed': 'sub',
    'adjustment.created': 'adj', 'adjustment.updated': 'adj',
}
_EVENT_ID = re.compile(r'evt_[A-Za-z0-9]{1,124}')
_TS = re.compile(r'[0-9]{1,12}')
_H1 = re.compile(r'[0-9a-f]{64}')


def verify_signature(raw: bytes, header: 'str | None', secrets: tuple, now: int) -> None:
    """`Paddle-Signature: ts=<unix>;h1=<hex>[;h1=<hex>]`: HMAC-SHA256 of `"{ts}:" + raw` with each secret, constant-time
    compared with every `h1`; then `|now - ts| <= 300`. Runs before any JSON parsing."""
    if not secrets or len(secrets) > 2 or any(not isinstance(secret, str) or not secret for secret in secrets):
        raise DomainError('provider_not_enabled', 'Webhook verification is not configured.', 503)
    if not isinstance(raw, bytes) or len(raw) > MAX_BODY_BYTES or not isinstance(header, str) or len(header) > MAX_HEADER_CHARS:
        raise DomainError('invalid_webhook', 'Invalid webhook body or signature.', 400)
    timestamps, signatures = [], []
    for part in header.split(';'):
        name, _, value = part.strip().partition('=')
        if name == 'ts':
            timestamps.append(value)
        elif name == 'h1':
            signatures.append(value)
    if len(timestamps) != 1 or not _TS.fullmatch(timestamps[0]) or not signatures or len(signatures) > 4:
        raise DomainError('invalid_webhook', 'Invalid webhook body or signature.', 400)
    ts = timestamps[0]
    signed = ts.encode() + b':' + raw
    expected = [hmac.new(secret.encode(), signed, hashlib.sha256).hexdigest() for secret in secrets]
    matched = False
    for candidate in signatures:
        for digest in expected:
            # Every pair is compared (no early exit), each in constant time.
            matched = hmac.compare_digest(digest, candidate if _H1.fullmatch(candidate) else '0' * 64) or matched
    if not matched:
        raise DomainError('invalid_webhook_signature', 'Webhook authentication failed.', 400)
    if abs(int(now) - int(ts)) > TOLERANCE_SECONDS:
        raise DomainError('webhook_timestamp_out_of_range', 'Webhook timestamp is outside the accepted window.', 400)


@transaction.atomic
def receive_event(data: dict, body_sha256: str) -> dict:
    """Store one receipt per Paddle `event_id` and one `payment_event_reconcile` job for it.

    Job payload (preflight F22): `provider='paddle'`, `event_id` = the PaymentEvent pk (the dedupe key, as for
    Razorpay), `provider_event_id`, `body_sha256`, `event_type`, `resource_id` (`data.id`, prefix-checked by type).
    """
    if not isinstance(data, dict):
        raise DomainError('invalid_webhook', 'An event object is required.', 400)
    event_id = data.get('event_id')
    if not isinstance(event_id, str) or not _EVENT_ID.fullmatch(event_id):
        raise DomainError('invalid_webhook', 'A bounded event ID is required.', 400)
    event_type = data.get('event_type')
    event_type = event_type if isinstance(event_type, str) and 0 < len(event_type) <= 64 else 'unknown'
    event, created = PaymentEvent.objects.get_or_create(provider='paddle', provider_event_id=event_id, defaults={
        'body_sha256': body_sha256, 'status': 'received', 'event_type': event_type})
    event = PaymentEvent.objects.select_for_update().get(pk=event.pk)
    if event.body_sha256 != body_sha256:
        raise DomainError('event_payload_mismatch', 'An event ID was reused with different content.', 409)
    payload = {'provider': 'paddle', 'event_id': str(event.id), 'provider_event_id': event_id, 'body_sha256': body_sha256,
               'event_type': event_type, 'resource_id': ''}
    error = 'event_not_supported'
    prefix = HANDLED_TYPES.get(event_type)
    if prefix:
        resource = data.get('data')
        try:
            payload['resource_id'] = provider_id(resource.get('id') if isinstance(resource, dict) else None, prefix)
            error = ''
        except DomainError:
            error = 'event_incomplete'
    OutboxJob.objects.get_or_create(dedupe_key=f'payment-event:{event.id}', defaults={
        'kind': 'payment_event_reconcile', 'payload': payload, 'status': 'blocked' if error else 'pending',
        'error_code': error, 'not_before': timezone.now()})
    return {'received': True, 'duplicate': not created}
