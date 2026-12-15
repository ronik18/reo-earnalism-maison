"""Approved mode-bound refunds with durable, non-repeating uncertain mutations."""
import re
from datetime import timedelta
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from core.api import DomainError
from core.models import OutboxJob
from .models import Order,Payment,Refund,Entitlement,PaymentAllocation
from .checkout import qualified_mode
from .razorpay import RazorpayClient,provider_id


# Razorpay refuses a refund its merchant balance cannot cover with HTTP 400 `BAD_REQUEST_ERROR` and a description that
# names the balance. That refusal is definitive (nothing was created), so the same refund may be posted again once
# funds arrive. Any other refusal, including one with no readable reason, stays fail-closed as before.
_BALANCE_REFUSAL=re.compile(r'(?:not have enough|insufficient|not enough)\b[^.]{0,40}\bbalance|\bbalance\b[^.]{0,40}(?:insufficient|not enough)',re.I)
AWAIT_BALANCE_RETRY_SECONDS=3600
AWAIT_BALANCE_LIMIT=timedelta(days=7)


def _balance_refusal(exc):
    detail=getattr(exc,'provider_error_detail',None)
    return (exc.code=='provider_request_failed' and getattr(exc,'provider_http_status',None)==400 and getattr(exc,'provider_error_code',None)=='BAD_REQUEST_ERROR'
        and isinstance(detail,dict) and bool(_BALANCE_REFUSAL.search(detail.get('description') or '')))


def _waiting_since(job):
    value=job.payload.get('awaiting_balance_since')
    parsed=parse_datetime(value) if isinstance(value,str) and len(value)<=64 else None
    return parsed if parsed is not None and timezone.is_aware(parsed) else None


def _locked(refund_id):
    initial=Refund.objects.select_related('payment').get(pk=refund_id)
    order=Order.objects.select_for_update().get(pk=initial.payment.order_id)
    payment=Payment.objects.select_for_update().get(pk=initial.payment_id)
    return order,payment,Refund.objects.select_for_update().get(pk=refund_id)


def process_refund_job(job):
    refund_id=job.payload.get('refund_id')
    if not refund_id:
        raise DomainError('refund_review_required','A reviewed bounded refund proposal is required.',409)
    if Refund.objects.filter(pk=refund_id,payment__provider='paddle').exists():return paddle_refund(job,refund_id)
    if Refund.objects.filter(pk=refund_id,payment__provider='xendit').exists():
        from .xendit_refunds import xendit_refund
        return xendit_refund(job,refund_id)
    mode,_,_=qualified_mode()
    since=_waiting_since(job)
    if since and timezone.now()-since>AWAIT_BALANCE_LIMIT:
        raise DomainError('refund_review_required','This refund waited over 7 days for merchant balance; staff review is required.',409)
    with transaction.atomic():
        order,payment,row=_locked(refund_id)
        if payment.provider!='razorpay' or payment.verification_source!='razorpay_api_'+mode or order.test_only!=(mode=='test'):
            raise DomainError('provider_not_enabled','Refund transport is qualified only for verified payments in the configured merchant mode.',409)
        if row.status in ['processed','failed','rejected']:
            return {'refund_id':str(row.id),'status':row.status}
        if row.status not in ['approved','submitted','pending'] or not row.approved_by_id or not row.approved_at or not row.amount_minor:
            raise DomainError('refund_review_required','An approved bounded refund is required.',409)
        current=OutboxJob.objects.select_for_update().get(pk=job.pk)
        attempted=bool(current.payload.get('provider_refund_create_attempted'))
        provider_refund_id=row.provider_refund_id
        # Persist before network I/O. A crash may require operator resolution, never
        # a blind second refund POST after an ambiguous result.
        if not attempted and not provider_refund_id:
            current.payload={**current.payload,'provider_refund_create_attempted':True}
            current.save(update_fields=['payload'])
    client=RazorpayClient()
    if provider_refund_id:
        facts=client.fetch_refund(provider_refund_id)
    elif attempted:
        facts=client.find_refund(row)
        if facts is None:raise DomainError('awaiting_resolution','Refund submission outcome requires reconciliation.',409)
    else:
        try:facts=client.create_refund(row)
        except DomainError as exc:
            if not _balance_refusal(exc):raise
            # A definitive refusal: nothing was created, so the marker is cleared and the same refund is posted again later.
            with transaction.atomic():
                current=OutboxJob.objects.select_for_update().get(pk=job.pk)
                since=current.payload.get('awaiting_balance_since') or timezone.now().isoformat()
                current.payload={**{key:value for key,value in current.payload.items() if key!='provider_refund_create_attempted'},'awaiting_balance_since':since}
                current.save(update_fields=['payload'])
            return {'refund_id':str(row.id),'status':row.status,'awaiting_balance':True,'awaiting_balance_since':since,'retry_seconds':AWAIT_BALANCE_RETRY_SECONDS}
    identity=provider_id(facts.get('id'),'rfnd')
    notes=facts.get('notes')
    if (facts.get('payment_id')!=payment.provider_payment_id or type(facts.get('amount')) is not int or facts['amount']!=row.amount_minor or facts.get('currency')!=row.currency or facts.get('receipt')!=str(row.id) or not isinstance(notes,dict) or notes.get('maison_refund_id')!=str(row.id) or (provider_refund_id and identity!=provider_refund_id)):
        raise DomainError('awaiting_resolution','Refund provider identity or amount does not match the approved proposal.',409)
    state=facts.get('status')
    if state not in ['pending','processed','failed']:
        raise DomainError('awaiting_resolution','Refund provider status is not recognized.',409)
    with transaction.atomic():
        order,payment,row=_locked(refund_id)
        if row.provider_refund_id and row.provider_refund_id!=identity:
            raise DomainError('awaiting_resolution','Refund identity changed.',409)
        if row.status=='processed':return {'refund_id':str(row.id),'status':row.status}
        if row.status not in ['approved','submitted','pending']:
            raise DomainError('awaiting_resolution','Refund state changed during reconciliation.',409)
        row.provider_refund_id=identity;row.status=state;row.version+=1
        if state=='processed':row.processed_at=timezone.now()
        row.save()
        if state=='processed':
            total=payment.refunds.filter(status='processed').aggregate(n=Sum('amount_minor'))['n'] or 0
            payment.status='refunded' if total==payment.amount_minor else 'partially_refunded';payment.version+=1;payment.save()
            allocation=PaymentAllocation.objects.filter(payment=payment,invoice__order=order).first()
            if allocation:
                OutboxJob.objects.get_or_create(dedupe_key=f'credit-note:{row.id}',defaults={'kind':'financial_document_review','actor':row.approved_by,'payload':{'invoice_id':str(allocation.invoice_id),'refund_id':str(row.id)},'not_before':timezone.now(),'status':'blocked','error_code':'finance_document_required'})
            if total==payment.amount_minor and PaymentAllocation.objects.filter(payment=payment,invoice__order=order).exists():
                Entitlement.objects.filter(order=order,revoked_at=None).update(revoked_at=timezone.now())
                order.fulfillment_status='refunded';order.version+=1;order.save()
    if state=='pending':return {'refund_id':str(row.id),'status':state,'awaiting_provider_confirmation':True,'confirmation_poll_seconds':300}
    return {'refund_id':str(row.id),'status':state}


# Paddle refunds and chargebacks (spec 4.6, C12). A refund is one full adjustment (`action: refund`, `type: full`),
# created once by the worker (attempt marker first). Paddle creates refund adjustments as `pending_approval` and
# approves or rejects them later, so a refund is `processed` only once Paddle's own record says `approved`
# (https://developer.paddle.com/api-reference/adjustments/create-adjustment.md; statuses `pending_approval`, `approved`,
# `rejected`, `reversed`, https://developer.paddle.com/api-reference/adjustments/overview.md). Chargebacks are
# adjustments Paddle creates itself (`action: chargeback`). Every effect comes from an adjustment read from Paddle's
# API (`get_adjustment`/`list_adjustments`), never from a webhook body.
ADJUSTMENT_STATUS={'pending_approval':'pending','approved':'processed','rejected':'failed'}


def _adjustment_id(adj):
    from .paddle import provider_id
    if not isinstance(adj,dict):raise DomainError('provider_response_invalid','Paddle adjustment is invalid.',503)
    return provider_id(adj.get('id'),'adj')


def _maison_reason(row):
    return f'Maison refund {row.id}'


def _adjustment_holds(adj,payment,row):
    """The adjustment is exactly this approved full refund of this payment."""
    totals=adj.get('totals') if isinstance(adj.get('totals'),dict) else {}
    return (adj.get('action')=='refund' and adj.get('type')=='full' and adj.get('transaction_id')==payment.provider_payment_id
            and totals.get('total')==str(payment.amount_minor) and totals.get('currency_code')==payment.currency
            and row.amount_minor==payment.amount_minor and adj.get('reason')==_maison_reason(row))


def _refund_payout(adj,payment):
    """Maison's earnings share of an approved refund adjustment, from its `payout_totals` (spec 9), in the payment's
    payout currency: (currency, earnings, estimated). Paddle documents `payout_totals` as nullable, so a missing,
    malformed or foreign-currency share never blocks the refund: the share falls back to the payment's own payout
    earnings in its payout currency, flagged as estimated for staff review (fix round 1, review I1)."""
    from .paddle_lifecycle import _amount
    payout=adj.get('payout_totals') if isinstance(adj.get('payout_totals'),dict) else {}
    try:earnings=_amount(payout.get('earnings'))
    except DomainError:earnings=None
    if earnings is not None and payout.get('currency_code')==payment.payout_currency:
        return payment.payout_currency,earnings,False
    return payment.payout_currency,payment.payout_earnings_minor,True


def _share_review(order,payment,row,identity):
    """A blocked staff review (no refund_id: the worker never acts on it) for an estimated refund earnings share."""
    OutboxJob.objects.get_or_create(dedupe_key=f'refund-share-review:{row.id}',defaults={'kind':'refund_review','actor':order.user,
        'payload':{'order_id':str(order.id),'payment_id':str(payment.id),'adjustment_id':identity,'reviewed_refund_id':str(row.id),
                   'reason':'refund_share_estimated'},'not_before':timezone.now()})


def paddle_refund(job,refund_id):
    from . import paddle
    from .gates import provider_mode
    mode=provider_mode('paddle')
    with transaction.atomic():
        order,payment,row=_locked(refund_id)
        if payment.verification_source!='paddle_api_'+mode or order.test_only!=(mode=='sandbox'):
            raise DomainError('provider_not_enabled','Refund transport is qualified only for verified payments in the configured Paddle environment.',409)
        if row.status in ['processed','failed','rejected']:
            return {'refund_id':str(row.id),'status':row.status}
        if row.status not in ['approved','submitted','pending'] or not row.approved_by_id or not row.approved_at or row.amount_minor!=payment.amount_minor:
            raise DomainError('refund_review_required','An approved full refund is required.',409)
        current=OutboxJob.objects.select_for_update().get(pk=job.pk)
        attempted=bool(current.payload.get('provider_refund_create_attempted'))
        provider_refund_id=row.provider_refund_id
        if not attempted and not provider_refund_id:
            current.payload={**current.payload,'provider_refund_create_attempted':True};current.save(update_fields=['payload'])
    client=paddle.PaddleClient()
    if provider_refund_id:
        adj=client.get_adjustment(provider_refund_id)
    elif attempted:
        # GET-only reconciliation of an earlier POST with an unknown outcome: the adjustment names this refund.
        found=[r for r in client.list_adjustments(payment.provider_payment_id) if isinstance(r,dict) and r.get('action')=='refund' and r.get('reason')==_maison_reason(row)]
        if len(found)!=1:raise DomainError('awaiting_resolution','Refund submission outcome requires reconciliation.',409)
        adj=found[0]
    else:
        adj=client.create_refund(payment.provider_payment_id,row)
    return apply_refund_adjustment(refund_id,adj)


def _own_payment(order,payment):
    """The order's own transaction, not a foreign or unbound charge recorded on the order for review (Task 5 minors 4, 5)."""
    return bool(order.provider_order_id) and order.provider_order_id==payment.provider_payment_id


def _payment_grants(order,payment):
    """Revocation is per payment (Task 6 fix round 1): only the entitlement this Paddle transaction granted."""
    return Entitlement.objects.filter(order=order,grant_key=f'paddle-txn:{payment.provider_payment_id}')


def _period_end_cancel(order,payment):
    """A processed full refund of the payment that granted a subscription's latest period requests period-end
    cancellation (spec 4.6). A stray payment, or an earlier period's, never touches the member's agreement."""
    from .subscription_models import Subscription
    from .subscriptions import queue_intent
    if not order.subscription_id or not _own_payment(order,payment):return False
    ends=[e.valid_until for e in _payment_grants(order,payment) if e.valid_until]
    if not ends:return False
    sub=Subscription.objects.select_for_update().get(pk=order.subscription_id)
    if sub.status in ['cancelled','completed','expired']:return False
    if sub.paid_through and max(ends)<sub.paid_through:return False  # an earlier period: later ones are paid
    if not sub.cancel_at_period_end:
        sub.cancel_at_period_end=True;sub.cancellation_requested_at=timezone.now();sub.version+=1
        sub.save(update_fields=['cancel_at_period_end','cancellation_requested_at','version'])
    queue_intent(sub.user,sub,'subscription.cancel')
    return True


def apply_refund_adjustment(refund_id,adj):
    identity=_adjustment_id(adj)
    state=ADJUSTMENT_STATUS.get(adj.get('status'))
    with transaction.atomic():
        order,payment,row=_locked(refund_id)
        if not _adjustment_holds(adj,payment,row) or (row.provider_refund_id and row.provider_refund_id!=identity):
            raise DomainError('awaiting_resolution','Refund adjustment identity or amount does not match the approved proposal.',409)
        if state is None:
            raise DomainError('awaiting_resolution','Refund adjustment status requires staff review.',409)
        if row.status in ['processed','failed','rejected']:return {'refund_id':str(row.id),'status':row.status,'applied':True}
        if row.status not in ['approved','submitted','pending']:
            raise DomainError('awaiting_resolution','Refund state changed during reconciliation.',409)
        if (row.provider_refund_id,row.status)!=(identity,state):
            row.provider_refund_id=identity;row.status=state;row.version+=1
            if state=='processed':
                row.processed_at=timezone.now()
                row.payout_currency,row.payout_earnings_minor,row.share_estimated=_refund_payout(adj,payment)
            row.save()
            if state=='processed' and row.share_estimated:_share_review(order,payment,row,identity)
        cancel=False
        if state=='processed':
            payment.status='refunded';payment.version+=1;payment.save()
            _payment_grants(order,payment).filter(revoked_at=None).update(revoked_at=timezone.now())
            if _own_payment(order,payment):
                order.fulfillment_status='refunded';order.version+=1;order.save()
            cancel=_period_end_cancel(order,payment)
    result={'refund_id':str(row.id),'status':state,'applied':True}
    if state=='processed':result['period_end_cancel_requested']=cancel
    if state=='pending':result.update(awaiting_provider_confirmation=True,confirmation_poll_seconds=900)
    return result


def _dispute(subscription_id):
    from .subscription_models import Subscription
    from .subscriptions import queue_dispute_cancel
    sub=Subscription.objects.select_for_update().get(pk=subscription_id)
    now=timezone.now()
    if sub.disputed_at is None or not sub.cancel_at_period_end:
        sub.disputed_at=sub.disputed_at or now
        if not sub.cancel_at_period_end:sub.cancel_at_period_end=True;sub.cancellation_requested_at=now
        sub.version+=1;sub.save(update_fields=['disputed_at','cancel_at_period_end','cancellation_requested_at','version'])
    if sub.status not in ['cancelled','completed','expired']:queue_dispute_cancel(sub)


def _adjustment_review(order,payment,identity,reason):
    OutboxJob.objects.get_or_create(dedupe_key=f'paddle-adjustment:{identity}',defaults={'kind':'refund_reconcile','actor':order.user,
        'payload':{'order_id':str(order.id),'payment_id':str(payment.id),'adjustment_id':identity,'reason':reason},'not_before':timezone.now()})


def apply_adjustment(adj):
    """An `adjustment.created`/`adjustment.updated` receipt, re-read from Paddle (spec 4.4, 4.6)."""
    from .gates import provider_mode
    from .paddle import provider_id
    identity=_adjustment_id(adj)
    txn=provider_id(adj.get('transaction_id'),'txn')
    mode=provider_mode('paddle')
    initial=Payment.objects.filter(provider='paddle',provider_payment_id=txn).first()
    if not initial:
        raise DomainError('awaiting_resolution','A Paddle adjustment names a transaction Maison has not recorded; staff review is required.',409)
    if initial.verification_source!='paddle_api_'+mode:
        raise DomainError('provider_mode_mismatch','Adjustment and merchant modes differ.',409)
    action=adj.get('action')
    if action=='refund':
        linked=Refund.objects.filter(provider_refund_id=identity).first()
        if linked:
            if linked.payment_id!=initial.pk:raise DomainError('awaiting_resolution','Refund adjustment names another payment.',409)
            return apply_refund_adjustment(linked.pk,adj)
    with transaction.atomic():
        order=Order.objects.select_for_update().get(pk=initial.order_id)
        payment=Payment.objects.select_for_update().get(pk=initial.pk)
        if action=='refund':
            waiting=payment.refunds.select_for_update().filter(status__in=['approved','submitted','pending'],provider_refund_id=None).first()
            if waiting and adj.get('reason')==_maison_reason(waiting):
                # Our own POST whose answer was lost: its refund job reconciles it (GET only).
                OutboxJob.objects.filter(dedupe_key=f'refund-submit:{waiting.id}').exclude(status='claimed').update(
                    status='pending',error_code='',attempts=0,not_before=timezone.now())
                return {'adjustment_id':identity,'refund_id':str(waiting.id),'applied':True}
            # A refund made in the Paddle dashboard (C12, e.g. partial): no automatic effect; staff review.
            if _own_payment(order,payment):
                order.fulfillment_status='review';order.version+=1;order.save()
            _adjustment_review(order,payment,identity,'provider_adjustment:refund')
            return {'adjustment_id':identity,'action':'refund','applied':True}
        if action=='chargeback' and adj.get('status')!='rejected':
            # Spec 4.6: a chargeback revokes that payment's grant at once and marks the order for review. Root ruling
            # (Task 6 fix round 1): when the payment belongs to the member's subscription, the subscription is marked
            # disputed (no later renewal is granted) and cancelled in Paddle immediately.
            _payment_grants(order,payment).filter(revoked_at=None).update(revoked_at=timezone.now())
            if _own_payment(order,payment):
                order.fulfillment_status='review';order.version+=1;order.save()
                if order.subscription_id:_dispute(order.subscription_id)
            _adjustment_review(order,payment,identity,'chargeback')
            audit_reason='chargeback'
        else:
            # Chargeback warnings and reversals, credits and rejected chargebacks: no automatic effect; staff review.
            _adjustment_review(order,payment,identity,'provider_adjustment:'+str(action)[:32])
            audit_reason='provider_adjustment'
        from core.services import audit
        audit(order.user,'payment.adjustment_applied',order,{'action':str(action)[:32],'effect':audit_reason})
    return {'adjustment_id':identity,'action':str(action)[:32],'applied':True}
