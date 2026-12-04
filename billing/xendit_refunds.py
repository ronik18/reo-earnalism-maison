"""Approved Xendit refunds: persisted attempt marker before network I/O, never a blind second POST (mirrors billing/refunds.py)."""
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from core.api import DomainError
from core.models import OutboxJob
from . import xendit, xendit_fields as F
from .markets import from_major
from .models import Entitlement, PaymentAllocation
from .refunds import _locked


def xendit_refund(job, refund_id):
    mode, _, _ = xendit.configuration()
    with transaction.atomic():
        order, payment, row = _locked(refund_id)
        if payment.provider != 'xendit' or payment.verification_source != 'xendit_api_' + mode or order.test_only != (mode == 'test'):
            raise DomainError('provider_not_enabled', 'Refund transport is qualified only for verified payments in the configured merchant mode.', 409)
        if row.status in ['processed', 'failed', 'rejected']:
            return {'refund_id': str(row.id), 'status': row.status}
        if row.status not in ['approved', 'submitted', 'pending'] or not row.approved_by_id or not row.approved_at or not row.amount_minor:
            raise DomainError('refund_review_required', 'An approved bounded refund is required.', 409)
        current = OutboxJob.objects.select_for_update().get(pk=job.pk)
        attempted = bool(current.payload.get('provider_refund_create_attempted'))
        provider_refund_id = row.provider_refund_id
        if not attempted and not provider_refund_id:
            current.payload = {**current.payload, 'provider_refund_create_attempted': True}
            current.save(update_fields=['payload'])
    client = xendit.XenditClient()
    if provider_refund_id:
        facts = client.fetch_refund(provider_refund_id)
    elif attempted:
        facts = client.find_refund(row)
        if facts is None:
            raise DomainError('awaiting_resolution', 'Refund submission outcome requires reconciliation.', 409)
    else:
        facts = client.create_refund(row)
    identity = facts.get(F.RK_ID)
    if not F.valid_refund_id(identity):
        raise DomainError('invalid_provider_identity', 'Provider identity is invalid.', 422)
    try:
        amount = from_major(facts.get(F.RK_AMOUNT), row.currency)
    except ValueError:
        amount = None
    if (amount != row.amount_minor or facts.get(F.RK_CURRENCY, row.currency) != row.currency or facts.get(F.RK_REFERENCE) != str(row.id)
            or facts.get(F.RK_INVOICE_ID, order.provider_order_id) != order.provider_order_id or (provider_refund_id and identity != provider_refund_id)):
        raise DomainError('awaiting_resolution', 'Refund provider identity or amount does not match the approved proposal.', 409)
    raw = facts.get(F.RK_STATUS)
    state = 'processed' if raw in F.REFUND_SUCCEEDED else 'pending' if raw in F.REFUND_PENDING else 'failed' if raw in F.REFUND_FAILED else None
    if state is None:
        raise DomainError('awaiting_resolution', 'Refund provider status is not recognized.', 409)
    with transaction.atomic():
        order, payment, row = _locked(refund_id)
        if row.provider_refund_id and row.provider_refund_id != identity:
            raise DomainError('awaiting_resolution', 'Refund identity changed.', 409)
        if row.status == 'processed':
            return {'refund_id': str(row.id), 'status': row.status}
        if row.status not in ['approved', 'submitted', 'pending']:
            raise DomainError('awaiting_resolution', 'Refund state changed during reconciliation.', 409)
        row.provider_refund_id = identity; row.status = state; row.version += 1
        if state == 'processed':
            row.processed_at = timezone.now()
        row.save()
        if state == 'processed':
            total = payment.refunds.filter(status='processed').aggregate(n=Sum('amount_minor'))['n'] or 0
            payment.status = 'refunded' if total == payment.amount_minor else 'partially_refunded'; payment.version += 1; payment.save()
            allocation = PaymentAllocation.objects.filter(payment=payment, invoice__order=order).first()
            if allocation:
                OutboxJob.objects.get_or_create(dedupe_key=f'credit-note:{row.id}', defaults={'kind': 'financial_document_review', 'actor': row.approved_by,
                    'payload': {'invoice_id': str(allocation.invoice_id), 'refund_id': str(row.id)}, 'not_before': timezone.now(),
                    'status': 'blocked', 'error_code': 'finance_document_required'})
            if total == payment.amount_minor and allocation:
                Entitlement.objects.filter(order=order, revoked_at=None).update(revoked_at=timezone.now())
                order.fulfillment_status = 'refunded'; order.version += 1; order.save()
    if state == 'pending':
        return {'refund_id': str(row.id), 'status': state, 'awaiting_provider_confirmation': True, 'confirmation_poll_seconds': 300}
    return {'refund_id': str(row.id), 'status': state}
