"""Reconciled Lane A state-machine schema, extended with explicit free grant scope."""
import uuid
from functools import reduce
from operator import or_
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q,F
from .markets import MARKETS,PADDLE_TXN_ID,PADDLE_CUSTOMER_ID

# One provider and currency per market (billing.markets.MARKETS); offers and paid orders must match a row.
MARKET_PAIRS=reduce(or_,(Q(market=code,currency=currency,provider=provider) for code,(provider,currency) in MARKETS.items()))
PROVIDER_VERIFIERS=Q(verification_source='synthetic_test')|Q(provider='razorpay',verification_source__in=['razorpay_api_test','razorpay_api_live'])|Q(provider='paddle',verification_source__in=['paddle_api_sandbox','paddle_api_live'])|Q(provider='xendit',verification_source__in=['xendit_api_test','xendit_api_live'])

class Offer(models.Model):
    id=models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False)
    code=models.CharField(max_length=64)
    name=models.CharField(max_length=160)
    kind=models.CharField(max_length=24,default='edition_purchase',choices=[(x,x) for x in ['one_time_pass','edition_purchase','track_purchase','pass_subscription']])
    market=models.CharField(max_length=2,default='IN')
    provider=models.CharField(max_length=16,default='razorpay')
    edition=models.ForeignKey('library.Edition',null=True,blank=True,on_delete=models.PROTECT)
    track=models.ForeignKey('learning.Track',null=True,blank=True,on_delete=models.PROTECT)
    formats=models.JSONField(default=list)
    price_minor=models.PositiveBigIntegerField()
    currency=models.CharField(max_length=3,default='INR')
    duration_seconds=models.PositiveBigIntegerField()
    terms_version=models.CharField(max_length=64)
    terms_summary=models.TextField(blank=True)
    approved=models.BooleanField(default=False)
    active=models.BooleanField(default=False)
    test_only=models.BooleanField(default=True)
    expires_at=models.DateTimeField(null=True,blank=True)
    version=models.PositiveIntegerField(default=1)
    class Meta:
        db_table='maison_offer'
        constraints=[models.UniqueConstraint(fields=['code','version'],name='maison_offer_version_uq'),
                     models.CheckConstraint(condition=Q(price_minor__gt=0,duration_seconds__gt=0),name='maison_offer_positive'),
                     models.CheckConstraint(condition=MARKET_PAIRS,name='maison_offer_market_provider'),
                     models.CheckConstraint(condition=(~Q(kind='pass_subscription')|Q(provider='paddle'))&(~Q(provider='paddle')|Q(kind='pass_subscription')),name='maison_offer_kind_provider')]
    def save(self,*args,**kwargs):
        old=type(self).objects.filter(pk=self.pk).first()
        frozen=('code','version','currency','price_minor','duration_seconds','edition_id','track_id','formats','terms_version','kind','market','provider')
        if old and Order.objects.filter(offer=self).exists() and any(getattr(old,k)!=getattr(self,k) for k in frozen):
            raise ValidationError('Ordered offer terms are immutable; create a new offer version.')
        super().save(*args,**kwargs)

class Order(models.Model):
    id=models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False)
    user=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    offer=models.ForeignKey(Offer,on_delete=models.PROTECT)
    total_minor=models.PositiveBigIntegerField()
    currency=models.CharField(max_length=3)
    offer_snapshot=models.JSONField()
    operation_id=models.UUIDField()
    request_sha256=models.CharField(max_length=64)
    provider_order_id=models.CharField(max_length=128,null=True,unique=True)
    provider=models.CharField(max_length=20,default='unconfigured')
    market=models.CharField(max_length=2,default='IN')
    kind=models.CharField(max_length=12,default='checkout',choices=[('checkout','checkout'),('renewal','renewal')])
    subscription=models.ForeignKey('billing.Subscription',null=True,blank=True,on_delete=models.PROTECT,related_name='cycle_orders')
    test_only=models.BooleanField(default=True)
    status=models.CharField(max_length=12,default='creating',choices=[(x,x) for x in ['creating','created','pending','paid','failed','cancelled','expired']])
    fulfillment_status=models.CharField(max_length=16,default='pending',choices=[(x,x) for x in ['pending','granted','refund_pending','refunded','review']])
    return_path=models.CharField(max_length=1024,default='/vault/')
    created_at=models.DateTimeField(auto_now_add=True)
    expires_at=models.DateTimeField()
    paid_at=models.DateTimeField(null=True)
    version=models.PositiveBigIntegerField(default=1)
    class Meta:
        db_table='maison_order'
        permissions=[('reconcile_order','Can request authoritative merchant order reconciliation')]
        indexes=[models.Index(fields=['user','-created_at','-id'],name='maison_order_keyset_idx')]
        constraints=[models.UniqueConstraint(fields=['user','operation_id'],name='maison_order_operation_uq'),
                     models.CheckConstraint(condition=Q(total_minor__gt=0),name='maison_order_positive'),
                     models.CheckConstraint(condition=Q(status__in=['creating','created','pending','paid','failed','expired','cancelled']),name='maison_order_state'),
                     models.CheckConstraint(condition=Q(provider__in=['unconfigured','razorpay','paddle','xendit']),name='maison_order_provider'),
                     models.CheckConstraint(condition=Q(provider='unconfigured')|MARKET_PAIRS,name='maison_order_market_currency'),
                     models.CheckConstraint(condition=~Q(provider='paddle')|Q(provider_order_id__isnull=True)|Q(provider_order_id__regex=PADDLE_TXN_ID),name='maison_order_paddle_txn'),
                     models.CheckConstraint(condition=Q(kind__in=['checkout','renewal']),name='maison_order_kind'),
                     models.CheckConstraint(condition=~Q(kind='renewal')|Q(subscription__isnull=False),name='maison_order_renewal_subscription')]

class Payment(models.Model):
    id=models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False)
    order=models.ForeignKey(Order,on_delete=models.PROTECT,related_name='payments')
    provider=models.CharField(max_length=20)
    provider_payment_id=models.CharField(max_length=128)
    amount_minor=models.PositiveBigIntegerField()
    currency=models.CharField(max_length=3)
    status=models.CharField(max_length=24,default='captured',choices=[(x,x) for x in ['authorized','captured','failed','partially_refunded','refunded']])
    captured_at=models.DateTimeField()
    verification_source=models.CharField(max_length=24)
    evidence_sha256=models.CharField(max_length=64)
    # Merchant-of-record facts (Paddle): tax, Paddle fee and Maison's earnings, in the charge currency and the payout one.
    tax_minor=models.PositiveBigIntegerField(null=True)
    fee_minor=models.PositiveBigIntegerField(null=True)
    earnings_minor=models.PositiveBigIntegerField(null=True)
    payout_currency=models.CharField(max_length=3,null=True)
    payout_earnings_minor=models.PositiveBigIntegerField(null=True)
    billing_country=models.CharField(max_length=2,blank=True,default='')
    version=models.PositiveBigIntegerField(default=1)
    class Meta:
        db_table='maison_payment'
        constraints=[models.UniqueConstraint(fields=['provider','provider_payment_id'],name='maison_provider_payment_uq'),
                     models.CheckConstraint(condition=Q(amount_minor__gt=0),name='maison_payment_positive'),
                     # The identity tax+fee+earnings=amount is confirmed against the first sandbox transaction (spec 9).
                     models.CheckConstraint(condition=~Q(provider='paddle')|Q(tax_minor__isnull=False,fee_minor__isnull=False,earnings_minor__isnull=False,
                         payout_currency__isnull=False,payout_earnings_minor__isnull=False,amount_minor=F('tax_minor')+F('fee_minor')+F('earnings_minor')),name='maison_payment_paddle_amounts'),
                     models.CheckConstraint(condition=Q(provider='paddle')|Q(tax_minor__isnull=True,fee_minor__isnull=True,earnings_minor__isnull=True,
                         payout_currency__isnull=True,payout_earnings_minor__isnull=True),name='maison_payment_razorpay_no_tax'),
                     models.CheckConstraint(condition=PROVIDER_VERIFIERS,name='maison_payment_verification_source')]

class PaymentEvent(models.Model):
    id=models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False)
    provider=models.CharField(max_length=20)
    provider_event_id=models.CharField(max_length=160)
    body_sha256=models.CharField(max_length=64)
    payment=models.ForeignKey(Payment,null=True,on_delete=models.PROTECT)
    status=models.CharField(max_length=12,default='received')
    event_type=models.CharField(max_length=64,blank=True,default='')
    created_at=models.DateTimeField(auto_now_add=True)
    class Meta:
        db_table='maison_payment_event'
        constraints=[models.UniqueConstraint(fields=['provider','provider_event_id'],name='maison_provider_event_uq')]

class Entitlement(models.Model):
    id=models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False)
    grant_key=models.CharField(max_length=200,unique=True)
    user=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    source=models.CharField(max_length=24,default='one_time_order',choices=[(x,x) for x in ['free','one_time_order','subscription_invoice','legacy_resolution']])
    scope=models.CharField(max_length=12,default='edition',choices=[(x,x) for x in ['platform','edition','track']])
    edition=models.ForeignKey('library.Edition',null=True,on_delete=models.PROTECT)
    revision=models.ForeignKey('library.Revision',null=True,on_delete=models.PROTECT)
    track=models.ForeignKey('learning.Track',null=True,on_delete=models.PROTECT)
    order=models.ForeignKey(Order,null=True,on_delete=models.PROTECT,related_name='entitlements')
    formats=models.JSONField(default=list)
    valid_from=models.DateTimeField()
    valid_until=models.DateTimeField(null=True)
    status=models.CharField(max_length=12,default='active',choices=[('active','active'),('revoked','revoked')])
    revoked_at=models.DateTimeField(null=True)
    version=models.PositiveBigIntegerField(default=1)
    class Meta:
        db_table='maison_entitlement'
        constraints=[models.UniqueConstraint(fields=['order'],condition=Q(order__isnull=False),name='maison_order_entitlement_once'),
                     models.UniqueConstraint(fields=['user','revision'],condition=Q(source='free'),name='maison_free_revision_entitlement'),
                     models.CheckConstraint(condition=Q(valid_until__isnull=True)|Q(valid_until__gt=F('valid_from')),name='maison_entitlement_window'),
                     models.CheckConstraint(condition=Q(scope='platform',edition__isnull=True,track__isnull=True)|Q(scope='edition',edition__isnull=False,track__isnull=True)|Q(scope='track',edition__isnull=True,track__isnull=False),name='maison_entitlement_scope')]
        indexes=[models.Index(fields=['user','revoked_at','valid_until'],name='maison_entitlement_access_idx')]

class BillingCustomer(models.Model):
    """A provider's customer record for one member, per provider mode (billing.gates.provider_mode values)."""
    id=models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False)
    user=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name='billing_customers')
    provider=models.CharField(max_length=16)
    mode=models.CharField(max_length=8)
    provider_customer_id=models.CharField(max_length=128,unique=True)
    created_at=models.DateTimeField(auto_now_add=True)
    class Meta:
        db_table='maison_billing_customer'
        constraints=[models.UniqueConstraint(fields=['user','provider','mode'],name='maison_billing_customer_mode_uq'),
                     models.CheckConstraint(condition=Q(provider='razorpay',mode__in=['test','live'])|Q(provider='paddle',mode__in=['sandbox','live']),name='maison_billing_customer_mode'),
                     models.CheckConstraint(condition=~Q(provider='paddle')|Q(provider_customer_id__regex=PADDLE_CUSTOMER_ID),name='maison_billing_customer_paddle_id')]

class Refund(models.Model):
    id=models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False)
    payment=models.ForeignKey(Payment,on_delete=models.PROTECT,related_name='refunds')
    operation_id=models.UUIDField(unique=True)
    proposed_amount_minor=models.PositiveBigIntegerField()
    amount_minor=models.PositiveBigIntegerField(null=True)
    currency=models.CharField(max_length=3)
    reason=models.TextField()
    description=models.TextField(blank=True)
    status=models.CharField(max_length=12,default='requested',choices=[(x,x) for x in ['requested','approved','submitted','pending','processed','failed','rejected']])
    approved_by=models.ForeignKey(settings.AUTH_USER_MODEL,null=True,on_delete=models.PROTECT,related_name='+')
    created_at=models.DateTimeField(auto_now_add=True)
    approved_at=models.DateTimeField(null=True)
    processed_at=models.DateTimeField(null=True)
    provider_refund_id=models.CharField(max_length=128,null=True,unique=True)
    # Maison's earnings share of a processed Paddle refund, from the approved adjustment's `payout_totals` (spec 9):
    # the revenue record deducts it in the payout currency. Razorpay refunds leave both empty (maison_refund_payout_guard).
    payout_currency=models.CharField(max_length=3,null=True)
    payout_earnings_minor=models.PositiveBigIntegerField(null=True)
    # True when Paddle approved the refund without usable payout_totals: the share is then the payment's own payout
    # earnings (an estimate, never above them), a staff review job is queued and the revenue report flags it.
    share_estimated=models.BooleanField(default=False)
    version=models.PositiveBigIntegerField(default=1)
    class Meta:
        db_table='maison_refund'
        permissions=[('approve_refund','Can approve one bounded refund proposal')]
        constraints=[models.CheckConstraint(condition=Q(amount_minor__isnull=True)|Q(amount_minor__gt=0,amount_minor__lte=F('proposed_amount_minor')),name='maison_refund_proposal_bound'),
                     models.CheckConstraint(condition=Q(payout_currency__isnull=True,payout_earnings_minor__isnull=True,share_estimated=False)|Q(payout_currency__regex=r'^[A-Z]{3}$',payout_earnings_minor__isnull=False),name='maison_refund_payout_pair')]
    def save(self,*args,**kwargs):
        old=type(self).objects.filter(pk=self.pk).first()
        if old:
            if any(getattr(old,k)!=getattr(self,k) for k in ('payment_id','proposed_amount_minor','currency')):
                raise ValidationError('Refund proposal identity and ceiling are immutable.')
            if old.amount_minor!=self.amount_minor and not (old.status=='requested' and self.status=='approved'):
                raise ValidationError('A refund amount can change once, on requested to approved.')
            if old.status=='processed' and self.status!='processed': raise ValidationError('A processed refund is final.')
        super().save(*args,**kwargs)

class LegacyLiability(models.Model):
    id=models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False)
    user=models.ForeignKey(settings.AUTH_USER_MODEL,null=True,on_delete=models.PROTECT)
    legacy_ref=models.CharField(max_length=160,unique=True)
    kind=models.CharField(max_length=20,default='reading_seconds',choices=[(x,x) for x in ['reading_seconds','entitlement','pending_payment','refund']])
    status=models.CharField(max_length=20,default='unresolved')
    seconds_balance=models.PositiveBigIntegerField(default=0)
    evidence_sha256=models.CharField(max_length=64)
    resolution=models.CharField(max_length=24,null=True)
    class Meta:
        db_table='maison_legacy_liability'

class InstitutionAccount(models.Model):
    id=models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False)
    name=models.CharField(max_length=200,unique=True)
    contact_email=models.EmailField(blank=True)
    created_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name='+')
    created_at=models.DateTimeField(auto_now_add=True)
    class Meta:
        db_table='maison_institution_account'

class Invoice(models.Model):
    id=models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False)
    current_revision=models.ForeignKey('billing.InvoiceRevision',null=True,on_delete=models.PROTECT,related_name='+')
    order=models.OneToOneField(Order,on_delete=models.PROTECT,null=True,blank=True)
    subscription=models.ForeignKey('billing.Subscription',on_delete=models.PROTECT,null=True,blank=True,related_name='invoices')
    institution=models.ForeignKey('billing.InstitutionAccount',on_delete=models.PROTECT,null=True,blank=True,related_name='invoices')
    period_start=models.DateTimeField(null=True,blank=True)
    period_end=models.DateTimeField(null=True,blank=True)
    revision=models.PositiveIntegerField(default=1)
    number=models.CharField(max_length=100,unique=True)
    amount_minor=models.PositiveBigIntegerField()
    currency=models.CharField(max_length=3)
    document_sha256=models.CharField(max_length=64)
    line_snapshot=models.JSONField()
    issued_at=models.DateTimeField()
    class Meta:
        db_table='maison_invoice'
        indexes=[models.Index(fields=['-issued_at','-id'],name='maison_invoice_keyset_idx')]
        constraints=[models.CheckConstraint(condition=Q(order__isnull=False,subscription__isnull=True,institution__isnull=True)|Q(order__isnull=True,subscription__isnull=False,institution__isnull=True)|Q(order__isnull=True,subscription__isnull=True,institution__isnull=False),name='maison_invoice_one_source'),models.CheckConstraint(condition=Q(revision__gte=1),name='maison_invoice_revision_positive'),models.CheckConstraint(condition=Q(period_start__isnull=True,period_end__isnull=True)|Q(period_start__isnull=False,period_end__isnull=False,period_end__gt=F('period_start')),name='maison_invoice_period')]
    def save(self,*args,**kwargs):
        if type(self).objects.filter(pk=self.pk).exists(): raise ValidationError('Issued financial snapshots are immutable.')
        super().save(*args,**kwargs)

class PaymentAllocation(models.Model):
    payment=models.ForeignKey(Payment,on_delete=models.PROTECT)
    invoice=models.ForeignKey(Invoice,on_delete=models.PROTECT)
    amount_minor=models.PositiveBigIntegerField()
    class Meta:
        db_table='maison_payment_allocation'
        constraints=[models.UniqueConstraint(fields=['payment','invoice'],name='maison_payment_invoice_uq')]

from .subscription_models import BillingPlan,Subscription,Mandate
from .invoice_models import InvoiceArtifact,InvoiceRevision,FinanceNumberSequence
from .revenue_models import RevenueEntry,ReinvestmentEntry
