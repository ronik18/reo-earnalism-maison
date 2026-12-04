"""Hosted merchant checkout with mode-bound durable reconciliation."""
from datetime import timedelta
from django.conf import settings
from django.db import transaction
from django.utils import timezone
from core.api import DomainError
from core.models import OutboxJob
from core.services import apply_operation,payload_hash
from .founding import SPECS as FOUNDING_SPECS,offer_for
from .gates import order_market_holds,purchase_gate
from .markets import resolve_market
from .models import Offer,Order
from .razorpay import RazorpayClient,configuration,provider_id,evidence_hash


def qualified_mode():
    return configuration()


def _founding_unit(offer):
    return next((unit for unit,spec in FOUNDING_SPECS.items() if spec['code']==offer.code),None)


def eligible(user,offer,territory,allow_existing=False):
    """Gate, then market (C1: declared residence == edge == offer market), then provider-specific checks."""
    if not allow_existing:purchase_gate(user,offer)
    if not user.is_active or not user.is_verified:raise DomainError('verification_required','An active verified member is required.',403)
    # Adults only (owner instruction, 29 Nov 2026): a guardian-managed (child-flagged) account never buys, at checkout or at worker time.
    if getattr(user,'guardian_managed',False):raise DomainError('adult_account_required','Purchases are available to adult (18+) accounts only.',403)
    market=resolve_market(user,territory)
    if market is None or market.code!=offer.market or (market.provider,market.currency)!=(offer.provider,offer.currency):
        raise DomainError('region_unavailable','This offer is not available for your country of residence.',403)
    # Paddle checkout (US/GB) is branched here, before any Razorpay configuration is read (preflight row 21).
    if offer.provider=='paddle':return _eligible_paddle(user,offer)
    if offer.provider=='xendit':
        from .xendit_checkout import eligible as eligible_xendit
        return eligible_xendit(user,offer)
    if offer.provider!='razorpay':raise DomainError('provider_not_enabled','Checkout for this provider is not enabled.',409)
    mode,_,_=qualified_mode()
    if offer.test_only!=(mode=='test') or not offer.active or not offer.approved or offer.kind not in ('edition_purchase','one_time_pass'):raise DomainError('offer_unavailable','This offer is not qualified.',409)
    if offer.expires_at and offer.expires_at<=timezone.now():raise DomainError('offer_expired','This offer expired.',409)
    if offer.kind=='one_time_pass':
        # Prepaid India Pass (C3): platform scope, no edition; titles are authorized per access as today.
        if offer.edition_id or offer.track_id or not offer.formats:raise DomainError('offer_unavailable','This offer is not qualified.',409)
        unit=_founding_unit(offer)
        if unit and offer_for(user,unit).pk!=offer.pk:
            raise DomainError('offer_unavailable','Your founding price applies to another offer version.',409)
    if mode=='live':
        from .finance import live_snapshot
        live_snapshot(offer,territory)
    if offer.kind=='one_time_pass':return
    from library.services import authorize_purchase
    if not offer.edition_id or not offer.edition.live_revision_id:raise DomainError('offer_unavailable','No published edition supports this offer.',409)
    for format in offer.formats:authorize_purchase(user,offer.edition.live_revision,format,territory)


def _eligible_paddle(user,offer):
    """US/GB Pass subscription (spec 4.3 step 2): Paddle configured, the offer qualified for this environment, a Paddle
    plan, and no agreement of the member's that is still running (one Pass subscription at a time)."""
    from .paddle import configuration
    from .subscription_models import Subscription
    env,_,_=configuration()
    if offer.test_only!=(env=='sandbox') or not offer.active or not offer.approved or offer.kind!='pass_subscription' or offer.edition_id or offer.track_id or not offer.formats:
        raise DomainError('offer_unavailable','This offer is not qualified.',409)
    if offer.expires_at and offer.expires_at<=timezone.now():raise DomainError('offer_expired','This offer expired.',409)
    plan=getattr(offer,'billingplan',None)
    if plan is None or plan.provider!='paddle' or not plan.provider_plan_id:raise DomainError('offer_unavailable','This offer has no Paddle plan.',409)
    from .paddle_lifecycle import RUNNING
    if Subscription.objects.filter(user=user,provider='paddle',status__in=RUNNING).exists():
        raise DomainError('subscription_exists','Your Pass subscription is already running.',409)


def _order_mode(offer):
    """(test_only, live Razorpay finance snapshot needed) for a new order of `offer`."""
    if offer.provider=='paddle':
        from .paddle import configuration
        env,_,_=configuration()
        return env=='sandbox',False
    if offer.provider=='xendit':
        from .xendit import configuration as xendit_configuration
        return xendit_configuration()[0]=='test',False
    mode,_,_=qualified_mode()
    return mode=='test',mode=='live'


def _xendit_snapshot(offer):
    if offer.provider!='xendit':return {}
    from .xendit_checkout import order_snapshot_extra
    return order_snapshot_extra(offer)


def offer_data(offer):
    return {'offer_id':str(offer.id),'version':offer.version,'name':offer.name,'kind':offer.kind,'availability':'available',
        'price':{'amount_minor':offer.price_minor,'currency':offer.currency},'access_duration_seconds':offer.duration_seconds,
        'edition_id':str(offer.edition_id) if offer.edition_id else None,'track_id':str(offer.track_id) if offer.track_id else None,
        'formats':offer.formats,'terms_version':offer.terms_version,'terms_summary':offer.terms_summary,
        'expires_at':offer.expires_at.isoformat().replace('+00:00','Z') if offer.expires_at else None,'auto_renews':offer.kind=='pass_subscription',**_offer_tax(offer)}


def _offer_tax(offer):
    """Xendit offers show the owner-configured tax mode and rate (Maison is the seller); absent configuration shows none."""
    if offer.provider!='xendit':return {}
    from .xendit import tax_config
    try:tax=tax_config(offer.market)
    except DomainError:return {}
    return {'tax':{'mode':tax['mode'],'rate_bps':tax['rate_bps']}}


def create_order(user,data,operation_id,territory):
    from accounts.services import safe_return_path
    from .services import order_data
    offer=Offer.objects.select_related('edition__live_revision').filter(pk=data['offer_id']).first()
    purchase_gate(user,offer)
    if not offer:raise DomainError('not_found','Offer not found.',404)
    eligible(user,offer,territory)
    if data['offer_version']!=offer.version or data['terms_version']!=offer.terms_version:raise DomainError('reconfirm_required','Offer terms changed.',422)
    test_only,live=_order_mode(offer)
    from .finance import live_snapshot
    finance=live_snapshot(offer,territory) if live else None
    payload={**data,'return_path':safe_return_path(data['return_path'])}
    def mutate():
        old=Order.objects.filter(user=user,operation_id=operation_id).first()
        if old:
            if old.request_sha256!=payload_hash('order.create',payload):raise DomainError('idempotency_key_reused','Order input changed.',409)
            return 202,order_data(old),old.version
        row=Order.objects.create(user=user,offer=offer,operation_id=operation_id,request_sha256=payload_hash('order.create',payload),
            total_minor=offer.price_minor,currency=offer.currency,provider=offer.provider,market=offer.market,test_only=test_only,status='creating',return_path=payload['return_path'],
            expires_at=timezone.now()+timedelta(minutes=30),offer_snapshot={'kind':offer.kind,'market':offer.market,'edition_id':str(offer.edition_id) if offer.edition_id else None,'formats':offer.formats,
                'duration_seconds':offer.duration_seconds,'terms_version':offer.terms_version,'offer_version':offer.version,'test_only':test_only,
                'merchant_config':settings.MERCHANT_ENTITY_CONFIG_VERSION,'territory':territory,**({'finance':finance} if finance else {}),
                **_xendit_snapshot(offer)})
        OutboxJob.objects.create(kind='checkout_reconcile',dedupe_key=f'checkout:{row.id}',actor=user,payload={'order_id':str(row.id)},not_before=timezone.now())
        return 202,order_data(row),row.version
    return apply_operation(user,operation_id,'order.create',payload,mutate)


def process_checkout(job):
    # Mark attempt BEFORE network I/O. An unknown result is reconciled, never blindly retried.
    if Order.objects.filter(pk=job.payload['order_id'],provider='paddle').exists():
        from .paddle_checkout import prepare_transaction
        return prepare_transaction(job)
    if Order.objects.filter(pk=job.payload['order_id'],provider='xendit').exists():
        from .xendit_checkout import prepare_invoice
        return prepare_invoice(job)
    with transaction.atomic():
        current=OutboxJob.objects.select_for_update().get(pk=job.pk)
        order=Order.objects.select_for_update(of=('self',)).select_related('offer','user','offer__edition__live_revision').get(pk=current.payload['order_id'])
        attempted=current.payload.get('provider_create_attempted',False)
        if not order.provider_order_id and not attempted:purchase_gate(order.user,order.offer)
        mode,_,_=qualified_mode()
        if order.test_only!=(mode=='test'):raise DomainError('provider_mode_mismatch','Order belongs to another merchant mode.',409)
        if order.provider_order_id:return {'order_id':str(order.id)}
        eligible(order.user,order.offer,order.offer_snapshot['territory'],allow_existing=attempted)
        # A pending order does not lock the residence: refuse one changed after the order was created.
        if not order_market_holds(order):raise DomainError('region_unavailable','Your country of residence changed after this order was created.',403)
        if order.expires_at<=timezone.now():order.status='expired';order.version+=1;order.save();return {'expired':True}
        if not attempted:
            current.payload={**current.payload,'provider_create_attempted':True};current.save(update_fields=['payload'])
    client=RazorpayClient()
    response=client.find_order(order) if attempted else client.create_order(order)
    if not response:raise DomainError('awaiting_resolution','Merchant creation outcome requires reconciliation; no repeated order was created.',409)
    identity=provider_id(response.get('id'),'order')
    if response.get('amount')!=order.total_minor or response.get('currency')!=order.currency or response.get('receipt')!=str(order.id):raise DomainError('provider_identity_mismatch','Merchant order does not match the immutable local order.',409)
    with transaction.atomic():
        row=Order.objects.select_for_update().get(pk=order.pk)
        if row.provider_order_id and row.provider_order_id!=identity:raise DomainError('provider_identity_mismatch','Merchant order identity changed.',409)
        row.provider_order_id=identity
        if row.status in {'creating','created','pending'}:row.status='created'
        row.version+=1;row.save()
    return {'order_id':str(order.id)}


def reconcile_payment(order,payment_id,event_id=None,event_hash=None):
    mode,_,_=qualified_mode()
    if order.test_only!=(mode=='test'):raise DomainError('provider_mode_mismatch','Order belongs to another merchant mode.',409)
    row=RazorpayClient().fetch_payment(payment_id)
    if row.get('id')!=payment_id or row.get('order_id')!=order.provider_order_id:raise DomainError('payment_identity_mismatch','Merchant payment belongs to another order.',409)
    if row.get('status')!='captured' or row.get('captured') is not True:raise DomainError('payment_pending','Payment has not been captured.',409)
    if type(row.get('amount'))!=int or row.get('amount')<=0 or not isinstance(row.get('currency'),str):raise DomainError('provider_response_invalid','Merchant payment facts are invalid.',503)
    from .services import CaptureFacts,apply_capture
    facts=CaptureFacts('razorpay',payment_id,row['order_id'],row['amount'],row['currency'],event_hash or evidence_hash(row),'razorpay_api_'+mode)
    return apply_capture(order.id,facts,event_id=event_id,territory=order.offer_snapshot.get('territory','IN'))


def process_payment_event(job):
    from .models import PaymentEvent
    # A payload without `provider` is a Razorpay receipt (preflight F22). A Paddle receipt re-reads its resource from
    # Paddle's API (spec 4.4, C6); nothing is applied from a webhook body.
    provider=job.payload.get('provider','razorpay')
    if provider=='paddle':
        from .paddle_lifecycle import process_event
        return process_event(job)
    if provider=='xendit':
        from .xendit_checkout import process_event as process_xendit_event
        return process_xendit_event(job)
    if provider!='razorpay':
        raise DomainError('handler_not_enabled','This provider event requires its qualified reconciliation handler.',409)
    event=PaymentEvent.objects.get(pk=job.payload['event_id'],provider='razorpay')
    if event.body_sha256!=job.payload.get('body_sha256'):
        raise DomainError('event_payload_mismatch','Event receipt identity changed.',409)
    if event.status=='applied':return {'event_id':str(event.id),'status':'applied'}
    if job.payload.get('event_name')=='token.cancelled':
        from .subscription_worker import process_token_cancelled_event
        return process_token_cancelled_event(event,job.payload)
    order=Order.objects.filter(provider='razorpay',provider_order_id=job.payload.get('provider_order_id')).select_related('offer').first()
    if not order:raise DomainError('payment_order_pending','The merchant order must be reconciled before its event.',503)
    reconcile_payment(order,job.payload['payment_id'],event_id=event.provider_event_id,event_hash=event.body_sha256)
    return {'event_id':str(event.id),'status':'applied'}


def request_order_reconciliation(actor,order_id,key,reason):
    from .services import order_data
    from core.services import audit
    if not actor.is_active or not actor.is_staff or not actor.has_perm('billing.reconcile_order'):
        raise DomainError('permission_denied','Billing reconciliation permission is required.',403)
    def execute():
        row=Order.objects.select_for_update().filter(pk=order_id).first()
        if not row:raise DomainError('not_found','Order not found.',404)
        payload={'order_id':str(row.id),'reason':reason}
        job,created=OutboxJob.objects.get_or_create(dedupe_key=f'order-reconcile:{actor.pk}:{row.id}:{key}',defaults={
            'kind':'order_payment_reconcile','actor':actor,'payload':payload,'not_before':timezone.now()})
        if job.kind!='order_payment_reconcile' or job.actor_id!=actor.pk or job.payload!=payload:
            raise DomainError('idempotency_key_reused','Reconciliation input changed.',409)
        if created:audit(actor,'order.reconcile_requested',row,{'reason':reason})
        return 200,order_data(row),row.version
    return apply_operation(actor,key,'order.reconcile',{'order_id':str(order_id),'reason':reason},execute)


def process_order_reconcile(job):
    paddle_order=Order.objects.filter(pk=job.payload['order_id'],provider='paddle').select_related('offer').first()
    if paddle_order:
        from .paddle_lifecycle import reconcile_order
        return reconcile_order(paddle_order)
    xendit_order=Order.objects.filter(pk=job.payload['order_id'],provider='xendit').select_related('offer').first()
    if xendit_order:
        from .xendit_checkout import reconcile_order as reconcile_xendit_order
        return reconcile_xendit_order(xendit_order)
    mode,_,_=qualified_mode()
    row=Order.objects.filter(pk=job.payload['order_id'],provider='razorpay',test_only=(mode=='test')).select_related('offer').first()
    if not row:raise DomainError('order_reconciliation_unavailable','Only orders matching the configured merchant mode can be reconciled.',409)
    if not row.provider_order_id:
        original=OutboxJob.objects.filter(dedupe_key=f'checkout:{row.id}').first()
        if not original:raise DomainError('order_reconciliation_unavailable','The original checkout intent is required.',409)
        process_checkout(original);row.refresh_from_db()
    if not row.provider_order_id:return {'order_id':str(row.id),'status':row.status}
    response=RazorpayClient().order_payments(row.provider_order_id);items=response.get('items')
    if (not isinstance(items,list) or len(items)>3 or any(not isinstance(item,dict) for item in items)
        or ('count' in response and (type(response['count'])!=int or response['count']!=len(items)))):
        raise DomainError('provider_response_invalid','A complete bounded payment collection is required.',503)
    for payment in items:
        if payment.get('order_id')!=row.provider_order_id:
            raise DomainError('payment_identity_mismatch','Merchant collection contains another order.',409)
        if payment.get('status')=='captured' and payment.get('captured') is True:
            reconcile_payment(row,provider_id(payment.get('id'),'pay'))
    row.refresh_from_db()
    return {'order_id':str(row.id),'status':row.status,'fulfillment_status':row.fulfillment_status}
