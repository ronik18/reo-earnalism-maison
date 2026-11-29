import io,uuid
from datetime import date,datetime,timedelta,timezone as dtz
from django.contrib.auth import get_user_model
from django.core.management import call_command,CommandError
from django.db import IntegrityError,transaction
from django.test import TestCase,override_settings
from django.utils import timezone
from .models import Offer,Order,Payment,Refund,Invoice,BillingPlan,Subscription,RevenueEntry,ReinvestmentEntry
from .revenue import month_report,record_set_aside,record_spend

MONTH=date(2026,12,1)


class RevenueTests(TestCase):
    def setUp(self):
        self.user=get_user_model().objects.create_user('rev@example.test','Revenue-local-test-Strong47',is_verified=True,is_staff=True)
    def offer(self,code=None,amount=9900,currency='INR',test_only=False):
        market={'INR':dict(market='IN',provider='razorpay',kind='one_time_pass'),'USD':dict(market='US',provider='paddle',kind='pass_subscription'),
                'GBP':dict(market='GB',provider='paddle',kind='pass_subscription')}[currency]
        code=code or 'founding-pass-'+uuid.uuid4().hex[:6]
        return Offer.objects.create(code=code,name=code,currency=currency,price_minor=amount,duration_seconds=86400,formats=['reader'],terms_version='x',test_only=test_only,**market)
    def order(self,offer,test_only=False):
        now=timezone.now()
        return Order.objects.create(user=self.user,offer=offer,total_minor=offer.price_minor,currency=offer.currency,market=offer.market,provider=offer.provider,
            offer_snapshot={},operation_id=uuid.uuid4(),request_sha256='a'*64,test_only=test_only,status='paid',paid_at=now,expires_at=now+timedelta(hours=1))
    def pass_invoice(self,code=None,amount=9900,issued=None,test_only=False,verification='razorpay_api_live',payment_status='captured'):
        """A prepaid India Pass order (C3) with a captured Razorpay payment and its issued invoice."""
        order=self.order(self.offer(code,amount,test_only=test_only),test_only=test_only)
        Payment.objects.create(order=order,provider='razorpay',provider_payment_id='pay_'+uuid.uuid4().hex,amount_minor=amount,currency='INR',status=payment_status,
            captured_at=issued or datetime(2026,12,10,12,tzinfo=dtz.utc),verification_source=verification,evidence_sha256='c'*64)
        return Invoice.objects.create(order=order,number='R-'+str(uuid.uuid4()),amount_minor=amount,currency='INR',line_snapshot={},document_sha256='a'*64,
            issued_at=issued or datetime(2026,12,10,12,tzinfo=dtz.utc))
    def paddle_payment(self,currency='USD',test_only=False,captured=None,amount=432,tax=33,fee=55,earnings=344,payout_currency=None,payout=None):
        """A Paddle payment as `apply_transaction` stores it: gross, tax, Paddle fee and Maison's earnings."""
        order=self.order(self.offer(amount=399 if currency=='USD' else 349,currency=currency,test_only=test_only),test_only=test_only)
        return Payment.objects.create(order=order,provider='paddle',provider_payment_id='txn_'+uuid.uuid4().hex[:26],amount_minor=amount,currency=currency,
            captured_at=captured or datetime(2026,12,10,12,tzinfo=dtz.utc),verification_source='paddle_api_sandbox' if test_only else 'paddle_api_live',
            evidence_sha256='c'*64,tax_minor=tax,fee_minor=fee,earnings_minor=earnings,payout_currency=payout_currency or currency,
            payout_earnings_minor=earnings if payout is None else payout,billing_country={'USD':'US','GBP':'GB'}[currency])
    def processed_refund(self,payment,processed=None,**kw):
        data=dict(payment=payment,operation_id=uuid.uuid4(),proposed_amount_minor=payment.amount_minor,amount_minor=payment.amount_minor,currency=payment.currency,
            reason='other',status='processed',approved_by=self.user,approved_at=timezone.now(),processed_at=processed or datetime(2026,12,20,12,tzinfo=dtz.utc),
            provider_refund_id='adj_'+uuid.uuid4().hex[:26],payout_currency=payment.payout_currency,payout_earnings_minor=payment.payout_earnings_minor)
        data.update(kw);return Refund.objects.create(**data)
    def entry(self,source,amount,month=MONTH,currency='INR'):
        return RevenueEntry.objects.create(month=month,source=source,amount_minor=amount,currency=currency,reference='ref',recorded_by=self.user)
    def spend(self,**kw):
        data=dict(month=MONTH,kind='spend',amount_minor=500,purpose='ads',approved_by=self.user,payback_due=date(2026,12,31),paid_back=False)
        data.update(kw);return ReinvestmentEntry.objects.create(**data)

    @override_settings(MAISON_REINVEST_SHARE_PERCENT=30)
    def test_report_sums_by_source_per_currency_and_computes_thirty_percent(self):
        self.pass_invoice(amount=100000)
        self.pass_invoice(code='other-plan',amount=77777)  # not a Pass offer
        self.pass_invoice(amount=5000,issued=datetime(2026,11,30,12,tzinfo=dtz.utc))  # last month
        self.pass_invoice(amount=33333,test_only=True)  # a sandbox/test offer is never revenue
        self.paddle_payment()
        self.entry('licensing',1000);self.entry('youtube',20001);self.entry('schools',3,month=date(2027,1,1));self.entry('podcast',700,currency='USD')
        report=month_report(MONTH)
        inr,usd=report['by_currency']['INR'],report['by_currency']['USD']
        self.assertEqual((inr['by_source']['pass'],inr['by_source']['licensing'],inr['by_source']['youtube']),(100000,1000,20001))
        self.assertEqual((inr['total_minor'],inr['set_aside_due_minor']),(121001,121001*30//100))
        self.assertEqual((usd['by_source']['pass'],usd['by_source']['podcast'],usd['total_minor'],usd['set_aside_due_minor']),(344,700,1044,1044*30//100))
        self.assertEqual(report['by_currency']['GBP']['total_minor'],0)
        self.assertEqual(set(report),{'month','by_currency','spends','overdue_paybacks'})

    @override_settings(MAISON_REINVEST_SHARE_PERCENT=30)
    def test_paddle_pass_revenue_is_earnings_not_gross(self):
        self.paddle_payment(amount=432,tax=33,fee=55,earnings=344)
        usd=month_report(MONTH)['by_currency']['USD']
        self.assertEqual((usd['by_source']['pass'],usd['pass_basis']),(344,'paddle_earnings'))  # never 432 gross, never the 33 tax

    def test_paddle_earnings_are_grouped_by_payout_currency(self):
        self.paddle_payment(currency='GBP',amount=349,tax=58,fee=50,earnings=241,payout_currency='USD',payout=305)
        report=month_report(MONTH)['by_currency']
        self.assertEqual((report['USD']['by_source']['pass'],report['GBP']['by_source']['pass']),(305,0))

    def test_sandbox_payments_are_never_revenue(self):
        self.paddle_payment(test_only=True)
        self.paddle_payment(currency='GBP',test_only=True,amount=349,tax=58,fee=50,earnings=241)
        report=month_report(MONTH)['by_currency']
        self.assertEqual((report['USD']['total_minor'],report['GBP']['total_minor']),(0,0))

    @override_settings(MAISON_REINVEST_SHARE_PERCENT=30)
    def test_india_prepaid_pass_counted_from_invoices(self):
        self.pass_invoice(amount=9900)
        self.pass_invoice(amount=9900,verification='razorpay_api_test')  # Razorpay test mode is never revenue
        self.pass_invoice(amount=9900,payment_status='failed')  # no captured payment
        inr=month_report(MONTH)['by_currency']['INR']
        self.assertEqual((inr['by_source']['pass'],inr['pass_basis']),(9900,'invoiced'))

    @override_settings(MAISON_REINVEST_SHARE_PERCENT=30)
    def test_set_aside_is_thirty_percent_per_currency(self):
        self.pass_invoice(amount=9900);self.paddle_payment()
        report=month_report(MONTH)['by_currency']
        self.assertEqual((report['INR']['set_aside_due_minor'],report['USD']['set_aside_due_minor'],report['GBP']['set_aside_due_minor']),(2970,103,0))
        call_command('revenue_report','--month','2026-12','--record-set-aside',stdout=io.StringIO())
        rows={r.currency:r.amount_minor for r in ReinvestmentEntry.objects.filter(kind='set_aside',month=MONTH)}
        self.assertEqual(rows,{'INR':2970,'USD':103})

    def test_spend_limited_to_same_currency_set_aside(self):
        from core.api import DomainError
        record_set_aside(MONTH,103,currency='USD')
        with self.assertRaises(DomainError) as c: record_spend(MONTH,100,'ads',self.user,date(2026,12,31),currency='INR')
        self.assertEqual(c.exception.code,'SPEND_EXCEEDS_SET_ASIDE')
        self.assertEqual(record_spend(MONTH,100,'ads',self.user,date(2026,12,31),currency='USD').currency,'USD')
        with self.assertRaises(DomainError) as c: record_spend(MONTH,4,'ads',self.user,date(2026,12,31),currency='USD')
        self.assertEqual(c.exception.code,'SPEND_EXCEEDS_SET_ASIDE')
        with self.assertRaises(CommandError):
            call_command('revenue_report','--month','2026-12','--record-spend','5','--approved-by',self.user.email,'--payback-due','2026-12-31',stdout=io.StringIO())
        call_command('revenue_report','--month','2026-12','--record-spend','3','--currency','USD','--approved-by',self.user.email,'--payback-due','2026-12-31',stdout=io.StringIO())
        self.assertEqual(ReinvestmentEntry.objects.filter(kind='spend',currency='USD').count(),2)

    @override_settings(MAISON_REINVEST_SHARE_PERCENT=30)
    def test_refunded_paddle_payment_deducts_its_earnings(self):
        refunded=self.paddle_payment();kept=self.paddle_payment()
        Payment.objects.filter(pk=refunded.pk).update(status='refunded');refunded.refresh_from_db()
        self.processed_refund(refunded)
        usd=month_report(MONTH)['by_currency']['USD']
        self.assertEqual((usd['by_source']['pass'],usd['set_aside_due_minor']),(344,103))
        # A refund processed the next month of a payment earned this month is deducted in the month it was processed;
        # a month whose refunds exceed its earnings sets nothing aside.
        late=self.paddle_payment();self.processed_refund(late,processed=datetime(2027,1,5,12,tzinfo=dtz.utc))
        self.assertEqual(month_report(MONTH)['by_currency']['USD']['by_source']['pass'],688)
        january=month_report(date(2027,1,1))['by_currency']['USD']
        self.assertEqual((january['by_source']['pass'],january['set_aside_due_minor']),(-344,0))

    def test_estimated_refund_shares_are_flagged_in_the_report(self):
        payment=self.paddle_payment();Payment.objects.filter(pk=payment.pk).update(status='refunded')
        self.processed_refund(payment,share_estimated=True)
        usd=month_report(MONTH)['by_currency']['USD']
        self.assertEqual((usd['by_source']['pass'],usd['estimated_refund_shares'],usd['estimated_refund_shares_minor']),(0,1,344))
        out=io.StringIO();call_command('revenue_report','--month','2026-12',stdout=out)
        self.assertIn('ESTIMATED refund earnings: 1 refund(s), 344 USD',out.getvalue())
        self.assertEqual(month_report(MONTH)['by_currency']['INR']['estimated_refund_shares'],0)

    def test_refund_earnings_share_is_enforced_by_the_database(self):
        payment=self.paddle_payment()
        # An estimate needs a share, and never exceeds the payment's own payout earnings.
        with self.assertRaises(IntegrityError),transaction.atomic(): self.processed_refund(payment,payout_currency=None,payout_earnings_minor=None,share_estimated=True)
        with self.assertRaises(IntegrityError),transaction.atomic(): self.processed_refund(payment,payout_earnings_minor=345,share_estimated=True)
        for kw in (dict(payout_currency=None,payout_earnings_minor=None),dict(payout_currency='GBP'),dict(payout_earnings_minor=None)):
            with self.assertRaises(IntegrityError),transaction.atomic(): self.processed_refund(payment,**kw)
        with self.assertRaises(IntegrityError),transaction.atomic(): self.processed_refund(payment,status='approved',processed_at=None)  # share only once processed
        india=Payment.objects.get(order=self.pass_invoice().order)
        with self.assertRaises(IntegrityError),transaction.atomic(): self.processed_refund(india,payout_currency='INR',payout_earnings_minor=1)
        row=self.processed_refund(payment)
        with self.assertRaises(IntegrityError),transaction.atomic(): Refund.objects.filter(pk=row.pk).update(payout_earnings_minor=1)  # processed is final

    def test_spend_without_approval_is_rejected_by_database(self):
        for kw in ({'approved_by':None},{'payback_due':None}):
            with self.assertRaises(IntegrityError),transaction.atomic(): self.spend(**kw)
        ReinvestmentEntry.objects.create(month=MONTH,kind='set_aside',amount_minor=1,purpose='x')
        with self.assertRaises(IntegrityError),transaction.atomic(): self.entry('youtube',1,month=date(2026,12,2))

    def test_spend_past_sixty_days_unpaid_is_flagged(self):
        today=timezone.localdate()
        late=self.spend(payback_due=today-timedelta(days=1))
        self.spend(payback_due=today-timedelta(days=5),paid_back=True)
        self.spend(payback_due=today+timedelta(days=30))
        self.assertEqual([r['id'] for r in month_report(MONTH)['overdue_paybacks']],[late.pk])
        self.assertEqual(len(month_report(MONTH)['spends']),3)

    @override_settings(MAISON_REINVEST_SHARE_PERCENT=30)
    def test_command_prints_and_records_set_aside_once(self):
        self.entry('podcast',10000)
        out=io.StringIO()
        for _ in range(2): call_command('revenue_report','--month','2026-12','--record-set-aside',stdout=out)
        self.assertIn('podcast',out.getvalue())
        rows=ReinvestmentEntry.objects.filter(kind='set_aside',month=MONTH)
        self.assertEqual([(r.currency,r.amount_minor) for r in rows],[('INR',3000)])  # zero USD/GBP months record nothing
        self.assertIn('[INR]',out.getvalue());self.assertIn('[USD]',out.getvalue());self.assertIn('[GBP]',out.getvalue())

    @override_settings(MAISON_REINVEST_SHARE_PERCENT=30)
    def test_differing_set_aside_is_refused_unless_updated_and_audited(self):
        from core.models import AuditEvent
        self.entry('podcast',10000)
        call_command('revenue_report','--month','2026-12','--record-set-aside',stdout=io.StringIO())
        self.entry('youtube',10000)  # late income: computed 6000, recorded 3000
        out=io.StringIO()
        with self.assertRaises(CommandError): call_command('revenue_report','--month','2026-12','--record-set-aside',stdout=out)
        self.assertIn('3000',out.getvalue());self.assertIn('6000',out.getvalue())
        self.assertEqual(ReinvestmentEntry.objects.get(kind='set_aside',month=MONTH).amount_minor,3000)
        call_command('revenue_report','--month','2026-12','--record-set-aside','--update-set-aside',stdout=io.StringIO())
        row=ReinvestmentEntry.objects.get(kind='set_aside',month=MONTH)
        self.assertEqual(row.amount_minor,6000)
        event=AuditEvent.objects.get(action='revenue.set_aside_updated',entity_id=str(row.pk))
        self.assertEqual((event.detail['currency'],event.detail['from_minor'],event.detail['to_minor']),('INR',3000,6000))
        call_command('revenue_report','--month','2026-12','--record-set-aside',stdout=io.StringIO())  # equal again: fine

    @override_settings(MAISON_REINVEST_SHARE_PERCENT=30)
    def test_update_cannot_drop_set_aside_below_approved_spends(self):
        self.entry('podcast',10000)
        self.set_aside(3000);record_spend(MONTH,2500,'ads',self.user,date(2026,12,31))
        RevenueEntry.objects.all().delete();self.entry('podcast',1000)  # computed 300 < spends 2500
        with self.assertRaises(CommandError): call_command('revenue_report','--month','2026-12','--record-set-aside','--update-set-aside',stdout=io.StringIO())
        self.assertEqual(ReinvestmentEntry.objects.get(kind='set_aside',month=MONTH).amount_minor,3000)

    def test_zero_revenue_entry_is_rejected_by_the_database(self):
        with self.assertRaises(IntegrityError),transaction.atomic(): self.entry('podcast',0)

    def test_pass_basis_is_labelled_per_currency(self):
        self.pass_invoice(amount=1000);self.paddle_payment()
        report=month_report(MONTH)['by_currency']
        self.assertEqual({c:b['pass_basis'] for c,b in report.items()},{'GBP':'paddle_earnings','INR':'invoiced','USD':'paddle_earnings'})
        out=io.StringIO();call_command('revenue_report','--month','2026-12',stdout=out)
        self.assertIn('pass (invoiced prepaid orders; refunds not deducted)',out.getvalue())
        self.assertIn('set-aside (on invoiced figures)',out.getvalue())
        self.assertIn('pass (Paddle earnings: net of tax and Paddle fee, less refunded earnings)',out.getvalue())
        self.assertIn('set-aside (on Paddle earnings)',out.getvalue())

    def test_overdue_includes_spends_from_earlier_months(self):
        old=self.spend(month=date(2026,1,1),payback_due=date(2026,2,1))
        self.assertEqual([r['id'] for r in month_report(MONTH)['overdue_paybacks']],[old.pk])
        self.assertEqual(month_report(MONTH)['spends'],[])

    def test_record_spend_refuses_payback_beyond_sixty_days(self):
        from core.api import DomainError
        self.set_aside(1000)
        with self.assertRaises(DomainError) as c: record_spend(MONTH,100,'ads',self.user,date(2027,2,15))
        self.assertEqual(c.exception.code,'PAYBACK_BEYOND_60_DAYS')
        self.assertEqual(record_spend(MONTH,100,'ads',self.user,date(2027,1,30)).kind,'spend')
        with self.assertRaises(CommandError):
            call_command('revenue_report','--month','2026-12','--record-spend','5','--approved-by',self.user.email,'--payback-due','2027-06-01',stdout=io.StringIO())

    def test_revenue_currency_must_be_three_uppercase_letters(self):
        with self.assertRaises(IntegrityError),transaction.atomic(): self.entry('youtube',1,currency='inr')

    def set_aside(self,amount,month=MONTH,currency='INR'):
        return ReinvestmentEntry.objects.create(month=month,kind='set_aside',amount_minor=amount,currency=currency,purpose='monthly set-aside')

    def test_manual_pass_entry_is_refused_to_avoid_double_counting(self):
        with self.assertRaises(IntegrityError),transaction.atomic(): self.entry('pass',1000)

    def test_record_spend_needs_a_positive_amount(self):
        from core.api import DomainError
        self.set_aside(1000)
        for amount in (0,-5,True,'5'):
            with self.assertRaises(DomainError) as c: record_spend(MONTH,amount,'ads',self.user,date(2026,12,31))
            self.assertEqual(c.exception.code,'SPEND_AMOUNT_INVALID',amount)
        with self.assertRaises(IntegrityError),transaction.atomic(): self.spend(amount_minor=0)

    def test_record_spend_needs_an_active_verified_staff_approver(self):
        from core.api import DomainError
        self.set_aside(1000)
        User=get_user_model()
        for email,kw in (('ns@example.test',dict(is_verified=True)),('nv@example.test',dict(is_staff=True)),
                         ('na@example.test',dict(is_staff=True,is_verified=True,is_active=False))):
            approver=User.objects.create_user(email,'Revenue-local-test-Strong47',**kw)
            with self.assertRaises(DomainError) as c: record_spend(MONTH,100,'ads',approver,date(2026,12,31))
            self.assertEqual(c.exception.code,'SPEND_APPROVER_INVALID',email)
        self.assertFalse(ReinvestmentEntry.objects.filter(kind='spend').exists())

    def test_spends_never_exceed_total_set_asides(self):
        from core.api import DomainError
        with self.assertRaises(DomainError) as c: record_spend(MONTH,1,'ads',self.user,date(2026,12,31))
        self.assertEqual(c.exception.code,'SPEND_EXCEEDS_SET_ASIDE')
        self.set_aside(600,month=date(2026,11,1));self.set_aside(400)
        self.assertEqual(record_spend(date(2026,11,1),700,'ads',self.user,date(2026,12,15)).amount_minor,700)
        self.assertEqual(record_spend(MONTH,300,'ads',self.user,date(2026,12,31)).amount_minor,300)  # exactly the total
        with self.assertRaises(DomainError) as c: record_spend(MONTH,1,'ads',self.user,date(2026,12,31))
        self.assertEqual(c.exception.code,'SPEND_EXCEEDS_SET_ASIDE')

    def test_bad_payback_date_is_a_command_error(self):
        for value in ('2027-13-01','soon'):
            with self.assertRaises(CommandError):
                call_command('revenue_report','--month','2026-12','--record-spend','5','--approved-by',self.user.email,'--payback-due',value,stdout=io.StringIO())

    def test_reinvest_share_percent_is_bounded(self):
        from django.core.exceptions import ImproperlyConfigured
        from config.settings import reinvest_share_percent
        self.assertEqual(reinvest_share_percent('30'),30)
        self.assertEqual((reinvest_share_percent('0'),reinvest_share_percent('100')),(0,100))
        for raw in ('-1','101','thirty','',' 3.5'):
            with self.assertRaises(ImproperlyConfigured): reinvest_share_percent(raw)
