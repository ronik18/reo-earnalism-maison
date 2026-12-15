from django.conf import settings
from core.pagination import paginate_queryset
from core.api import json_endpoint,api_response,DomainError,json_body,operation_key,expected_version
from .models import Order,Entitlement,Offer,Refund,Invoice
from .services import order_data,request_refund,refund_data,approve_refund
from accounts.views import require_fresh
from library.validation import body as validated_body
from .services import entitlement_data
from django.views.decorators.csrf import csrf_exempt


def page(values):return {'items':values,'next_cursor':None,'has_more':False}


@json_endpoint(('GET',))
def offers(request):
    from .checkout import eligible,offer_data
    values=[]
    for row in Offer.objects.filter(active=True,approved=True).select_related('edition__live_revision')[:100]:
        try:eligible(request.user,row,getattr(request,'territory','IN' if settings.LOCAL else 'ZZ'))
        except DomainError:continue
        values.append(offer_data(row))
    return api_response(page(values))


@json_endpoint(('GET','POST'))
def orders(request):
    if request.method=='POST':
        from .checkout import create_order
        status,body=create_order(request.user,validated_body(request,'OrderInput'),operation_key(request),getattr(request,'territory','IN' if settings.LOCAL else 'ZZ'))
        return api_response(body,status,version=body['version'])
    from .services import order_summary,ResidenceMemo
    result=paginate_queryset(request,order_summary(Order.objects.filter(user=request.user).select_related('offer','user')),'orders')
    memo=ResidenceMemo();result['items']=[order_data(x,memo) for x in result['items']]
    return api_response(result)


@json_endpoint(('GET',))
def order(request,order_id):
    from .services import order_summary
    row=order_summary(Order.objects.filter(pk=order_id,user=request.user).select_related('offer','user')).first()
    if not row:raise DomainError('not_found','Order not found.',404)
    return api_response(order_data(row),version=row.version)


@json_endpoint(('GET',))
def entitlements(request):
    result=paginate_queryset(request,Entitlement.objects.filter(user=request.user),'entitlements',ordering='id')
    result['items']=[entitlement_data(e) for e in result['items']]
    return api_response(result)


@json_endpoint(('GET','POST'))
def refunds(request):
    if request.method=='GET':
        result=paginate_queryset(request,Refund.objects.filter(payment__order__user=request.user).select_related('payment'),'refunds')
        result['items']=[refund_data(x) for x in result['items']]
        return api_response(result)
    d=validated_body(request,'RefundRequestInput')
    status,body=request_refund(request.user,d['order_id'],operation_key(request),d['reason'],d['description']);return api_response(body,status,version=body['version'])


@json_endpoint(('GET',))
def refund(request,refund_id):
    row=Refund.objects.filter(pk=refund_id,payment__order__user=request.user).select_related('payment').first()
    if not row:raise DomainError('not_found','Refund not found.',404)
    return api_response(refund_data(row),version=row.version)


@json_endpoint(('POST',))
def approve(request,refund_id):
    require_fresh(request);d=validated_body(request,'RefundApprovalInput')
    status,body=approve_refund(request.user,refund_id,d['amount_minor'],expected_version(request),operation_key(request),d['reason']);return api_response(body,status,version=body['version'])


@json_endpoint(('GET','POST','DELETE'),auth=False)
def disabled(request,**kwargs):raise DomainError('feature_disabled','This merchant/provider capability is not configured and qualified.',409)


@json_endpoint(('GET',))
def invoices(request):return api_response(page([]))


@csrf_exempt
@json_endpoint(('POST',),auth=False)
def webhook(request):
    import json
    from .checkout import qualified_mode
    from .services import verify_webhook_signature
    qualified_mode();raw=request.body
    verify_webhook_signature(raw,request.headers.get('X-Razorpay-Signature'),getattr(settings,'RAZORPAY_WEBHOOK_SECRETS',()))
    try:data=json.loads(raw)
    except (ValueError,UnicodeDecodeError):raise DomainError('invalid_webhook','Invalid event JSON.',400)
    event_id=request.headers.get('X-Razorpay-Event-Id','')
    if not event_id or len(event_id)>128:raise DomainError('invalid_webhook','A bounded event ID is required.',400)
    from .webhooks import receive_event
    import hashlib
    return api_response(receive_event(data,event_id,hashlib.sha256(raw).hexdigest()))


@csrf_exempt
@json_endpoint(('POST',),auth=False)
def paddle_webhook(request):
    """Spec 4.4: configuration, then the raw-body signature, then JSON. Acknowledgement is never purchase success."""
    import hashlib,json,time
    from .paddle import configuration
    from .paddle_webhooks import verify_signature,receive_event
    configuration();raw=request.body
    verify_signature(raw,request.headers.get('Paddle-Signature'),tuple(getattr(settings,'PADDLE_WEBHOOK_SECRETS',())),int(time.time()))
    try:data=json.loads(raw)
    except (ValueError,UnicodeDecodeError):raise DomainError('invalid_webhook','Invalid event JSON.',400)
    return api_response(receive_event(data,hashlib.sha256(raw).hexdigest()))


@csrf_exempt
@json_endpoint(('POST',),auth=False)
def xendit_webhook(request):
    """Configuration, then the constant-time callback token over the headers, then JSON. Acknowledgement is never purchase success."""
    import json
    from . import xendit,xendit_fields
    from .xendit_checkout import receive_event
    _,_,tokens=xendit.configuration();raw=request.body
    if len(raw)>xendit.MAX_BODY_BYTES:raise DomainError('invalid_webhook','Invalid webhook body or token.',400)
    xendit.verify_callback_token(request.headers.get(xendit_fields.WEBHOOK_TOKEN_HEADER),tokens)
    try:data=json.loads(raw)
    except (ValueError,UnicodeDecodeError):raise DomainError('invalid_webhook','Invalid event JSON.',400)
    return api_response(receive_event(data,request.headers.get(xendit_fields.WEBHOOK_ID_HEADER)))


@json_endpoint(('POST',))
def verify_payment(request,order_id):
    from .checkout import qualified_mode,reconcile_payment
    from .services import verify_checkout_signature
    row=Order.objects.filter(pk=order_id,user=request.user).select_related('offer').first()
    if row is not None and row.provider=='paddle':
        # Spec 4.3 step 5, C6, preflight F23: an empty body; only queue the GET-only reconciliation. The worker reads the
        # transaction from Paddle and grants; this request never calls Paddle.
        from .paddle_checkout import queue_verification
        if request.body:validated_body(request,'PaddleVerificationInput')
        queue_verification(request.user,row)
        return api_response(order_data(row),version=row.version)
    if row is not None and row.provider=='xendit':
        # Hosted-page return: an empty body; only queue the GET-only reconciliation (the worker re-reads the invoice).
        from .xendit_checkout import queue_verification as queue_xendit_verification
        if request.body:validated_body(request,'PaddleVerificationInput')
        queue_xendit_verification(request.user,row)
        return api_response(order_data(row),version=row.version)
    mode,key,secret=qualified_mode();data=validated_body(request,'PaymentVerificationInput')
    if not row:raise DomainError('not_found','Order not found.',404)
    verify_checkout_signature(row.provider_order_id,data['razorpay_payment_id'],data['razorpay_order_id'],data['razorpay_signature'],secret)
    body=reconcile_payment(row,data['razorpay_payment_id'])
    return api_response(body,version=body['version'])


@json_endpoint(('POST',))
def reject(request,refund_id):
    from .services import reject_refund
    require_fresh(request);data=validated_body(request,'ReasonInput')
    status,result=reject_refund(request.user,refund_id,expected_version(request),operation_key(request),data['reason'])
    return api_response(result,status,version=result['version'])


@json_endpoint(('POST',))
def reconcile(request,order_id):
    from .checkout import request_order_reconciliation
    require_fresh(request);data=validated_body(request,'ReasonInput')
    status,result=request_order_reconciliation(request.user,order_id,operation_key(request),data['reason'])
    return api_response(result,status,version=result['version'])
