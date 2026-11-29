"""Monthly revenue report: every income source, and the reinvestment share due."""
import re
from datetime import date,timedelta
from django.conf import settings
from django.db.models import Count,Sum
from django.utils import timezone
from .models import Invoice,Payment,Refund,RevenueEntry,ReinvestmentEntry
from .revenue_models import SOURCES

CAPTURED_STATUSES=('captured','partially_refunded','refunded')


def _month_bounds(month):
    start=month.replace(day=1)
    return start,date(start.year+(start.month==12),start.month%12+1,1)


def _currency_block(currency,paddle):
    return {'by_source':{s:0 for s in SOURCES},'pass_basis':'paddle_earnings' if paddle else 'invoiced','total_minor':0,'set_aside_due_minor':0,
            'estimated_refund_shares':0,'estimated_refund_shares_minor':0}


def month_report(month):
    """Revenue and the reinvestment share per currency, never converted (spec 9, C7, C8).

    INR Pass revenue is INVOICED: issued invoices of non-test India Pass orders (prepaid, with a captured payment);
    India refunds are not deducted. USD/GBP Pass revenue is Paddle's EARNINGS (net of tax and Paddle's fee) of non-test,
    live-verified Paddle payments captured in the month, grouped by payout currency, less the earnings share of Paddle
    refunds processed in the month. Tax is never revenue. Manual RevenueEntry rows (never 'pass') add to their currency."""
    from .markets import MARKETS
    start,end=_month_bounds(month)
    paddle_currencies={currency for provider,currency in MARKETS.values() if provider=='paddle'}
    blocks={'INR':_currency_block('INR',False),**{c:_currency_block(c,True) for c in sorted(paddle_currencies)}}
    def block(currency,paddle=False):
        if currency not in blocks: blocks[currency]=_currency_block(currency,paddle)
        return blocks[currency]
    # Subscription invoices cannot carry PaymentAllocation rows (DB guard maison_payment_allocation_guard); India's Pass
    # is a prepaid one-time order (C3), so INR Pass revenue is counted from that order's issued invoice, once, when the
    # order has a payment captured and verified against Razorpay's live API.
    invoices=Invoice.objects.filter(order__offer__code__startswith='founding-pass-',order__offer__market='IN',order__test_only=False,
        order__offer__test_only=False,order__payments__provider='razorpay',order__payments__verification_source='razorpay_api_live',order__payments__status__in=CAPTURED_STATUSES,issued_at__date__gte=start,issued_at__date__lt=end).distinct()
    for row in Invoice.objects.filter(pk__in=invoices.values('pk')).values('currency').annotate(total=Sum('amount_minor')):
        block(row['currency'])['by_source']['pass']+=row['total']
    # Sandbox payments are never revenue: only non-test orders verified against Paddle's live API count.
    paddle=Payment.objects.filter(provider='paddle',verification_source='paddle_api_live',order__test_only=False,status__in=CAPTURED_STATUSES,
        captured_at__date__gte=start,captured_at__date__lt=end)
    for row in paddle.values('payout_currency').annotate(total=Sum('payout_earnings_minor')):
        b=block(row['payout_currency'],True);b['pass_basis']='paddle_earnings';b['by_source']['pass']+=row['total']
    refunds=Refund.objects.filter(status='processed',payment__provider='paddle',payment__verification_source='paddle_api_live',
        payment__order__test_only=False,payout_earnings_minor__isnull=False,processed_at__date__gte=start,processed_at__date__lt=end)
    for row in refunds.values('payout_currency').annotate(total=Sum('payout_earnings_minor')):
        b=block(row['payout_currency'],True);b['pass_basis']='paddle_earnings';b['by_source']['pass']-=row['total']
    # Shares Paddle did not report (payout_totals null or unusable) are the payment's own earnings: flagged for review.
    for row in refunds.filter(share_estimated=True).values('payout_currency').annotate(n=Count('id'),total=Sum('payout_earnings_minor')):
        b=block(row['payout_currency'],True);b['estimated_refund_shares']=row['n'];b['estimated_refund_shares_minor']=row['total']
    for row in RevenueEntry.objects.filter(month=start).values('source','currency').annotate(total=Sum('amount_minor')):
        block(row['currency'])['by_source'][row['source']]+=row['total']
    for b in blocks.values():
        b['total_minor']=sum(b['by_source'].values())
        # A month whose refunds exceed its earnings sets nothing aside (never a negative set-aside).
        b['set_aside_due_minor']=max(b['total_minor'],0)*settings.MAISON_REINVEST_SHARE_PERCENT//100
    cols=('id','month','amount_minor','currency','purpose','approved_by_id','payback_due','paid_back')
    spends=list(ReinvestmentEntry.objects.filter(month=start,kind='spend').order_by('id').values(*cols))
    today=timezone.localdate()
    overdue=list(ReinvestmentEntry.objects.filter(kind='spend',payback_due__lt=today).exclude(paid_back=True).order_by('month','id').values(*cols))
    return {'month':start,'by_currency':dict(sorted(blocks.items())),'spends':spends,'overdue_paybacks':overdue}

def _currency(currency):
    from core.api import DomainError
    if not isinstance(currency,str) or not re.fullmatch(r'[A-Z]{3}',currency):
        raise DomainError('CURRENCY_INVALID','A currency must be a three-letter uppercase code.',422)
    return currency


def record_spend(month,amount_minor,purpose,approved_by,payback_due,currency='INR'):
    """Owner-approved growth spend, only from money already set aside IN THE SAME CURRENCY (no conversion): payback
    within 60 days of the month start, an active verified staff approver, a positive amount, and all spends ever in
    that currency never above all set-asides ever in that currency."""
    from core.api import DomainError
    from django.db import transaction
    start=month.replace(day=1)
    if approved_by is None or payback_due is None: raise DomainError('APPROVAL_REQUIRED','A spend needs an approver and a payback date.',422)
    if type(amount_minor) is not int or amount_minor<=0: raise DomainError('SPEND_AMOUNT_INVALID','A spend amount must be a positive whole number of minor units.',422)
    if not (approved_by.is_active and approved_by.is_staff and approved_by.is_verified):
        raise DomainError('SPEND_APPROVER_INVALID','The approver must be an active, verified staff account.',422)
    if payback_due>start+timedelta(days=60): raise DomainError('PAYBACK_BEYOND_60_DAYS','Payback must be due within 60 days.',422)
    currency=_currency(currency)
    with transaction.atomic():
        # Lock every set-aside row (all currencies, one lock order) so concurrent spends are checked one at a time.
        list(ReinvestmentEntry.objects.select_for_update().filter(kind='set_aside').order_by('pk').values_list('pk',flat=True))
        totals={row['kind']:row['total'] for row in ReinvestmentEntry.objects.filter(currency=currency).values('kind').annotate(total=Sum('amount_minor'))}
        if totals.get('spend',0)+amount_minor>totals.get('set_aside',0):
            raise DomainError('SPEND_EXCEEDS_SET_ASIDE',f'Total {currency} spends would exceed the total {currency} set aside from earned revenue.',422)
        return ReinvestmentEntry.objects.create(month=start,kind='spend',amount_minor=amount_minor,currency=currency,purpose=purpose,approved_by=approved_by,payback_due=payback_due,paid_back=False)


def record_set_aside(month,amount_minor,currency='INR',update=False):
    """Record the month's set-aside in one currency. An existing row with a different amount (share changed, late invoices) is never
    silently kept or changed: it is refused unless update=True, which changes the row, audits it and never lets the
    set-asides fall below the spends already approved. Returns (row, 'created'|'unchanged'|'updated')."""
    from core.api import DomainError
    from core.services import audit
    from django.db import transaction
    start=month.replace(day=1)
    currency=_currency(currency)
    with transaction.atomic():
        list(ReinvestmentEntry.objects.select_for_update().filter(kind='set_aside').order_by('pk').values_list('pk',flat=True))
        row=ReinvestmentEntry.objects.filter(month=start,kind='set_aside',currency=currency).first()
        if row is None:
            return ReinvestmentEntry.objects.create(month=start,kind='set_aside',amount_minor=amount_minor,currency=currency,purpose='monthly set-aside'),'created'
        if row.amount_minor==amount_minor: return row,'unchanged'
        if not update:
            raise DomainError('SET_ASIDE_DIFFERS',f'Recorded {currency} set-aside is {row.amount_minor} but the computed amount is {amount_minor}; pass --update-set-aside to change it.',409)
        totals={r['kind']:r['total'] for r in ReinvestmentEntry.objects.filter(currency=currency).values('kind').annotate(total=Sum('amount_minor'))}
        if totals.get('set_aside',0)-row.amount_minor+amount_minor<totals.get('spend',0):
            raise DomainError('SET_ASIDE_BELOW_SPENDS',f'Updating would put the total {currency} set aside below the {currency} spends already approved.',422)
        before=row.amount_minor
        row.amount_minor=amount_minor;row.save(update_fields=['amount_minor'])
        audit(None,'revenue.set_aside_updated',row,{'month':start.isoformat(),'currency':currency,'from_minor':before,'to_minor':amount_minor})
        return row,'updated'
