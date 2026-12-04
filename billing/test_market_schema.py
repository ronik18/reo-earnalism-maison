"""Market, provider and Paddle tax schema: the database refuses records the paying-accounts design forbids (spec 3.4)."""
import uuid
from datetime import timedelta
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.utils import timezone
from .markets import MARKETS
from .models import BillingCustomer, Entitlement, Offer, Order, Payment, ReinvestmentEntry
from .subscription_models import BillingPlan, Mandate, Subscription

TXN = 'txn_' + 'a' * 26
SUB = 'sub_' + 'a' * 26
CTM = 'ctm_' + 'b' * 26


class MarketSchemaTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user('market-schema@example.test', 'Local-Fixture-Password-47', is_verified=True)
        self.in_offer = self.offer()

    def offer(self, **kw):
        data = dict(code='schema-' + uuid.uuid4().hex[:8], name='Schema fixture', price_minor=432, currency='INR',
                    duration_seconds=86400, terms_version='test', kind='one_time_pass')
        data.update(kw)
        return Offer.objects.create(**data)

    def us_offer(self, **kw):
        return self.offer(market='US', currency='USD', provider='paddle', kind='pass_subscription', **kw)

    def order(self, offer=None, **kw):
        offer = offer or self.in_offer
        now = timezone.now()
        data = dict(user=self.user, offer=offer, total_minor=offer.price_minor, currency=offer.currency, market=offer.market,
                    offer_snapshot={}, operation_id=uuid.uuid4(), request_sha256='a' * 64, provider=offer.provider,
                    test_only=True, expires_at=now + timedelta(hours=1))
        data.update(kw)
        return Order.objects.create(**data)

    def payment(self, order, **kw):
        data = dict(order=order, provider=order.provider, provider_payment_id='pay_' + uuid.uuid4().hex, amount_minor=order.total_minor,
                    currency=order.currency, captured_at=timezone.now(), verification_source='razorpay_api_test', evidence_sha256='c' * 64)
        data.update(kw)
        return Payment.objects.create(**data)

    def paddle_payment(self, order, **kw):
        data = dict(provider='paddle', verification_source='paddle_api_sandbox', amount_minor=432, tax_minor=33, fee_minor=55,
                    earnings_minor=344, payout_currency='USD', payout_earnings_minor=344, billing_country='US')
        data.update(kw)
        return self.payment(order, **data)

    def entitlement(self, order, source='one_time_order', **kw):
        now = timezone.now()
        data = dict(grant_key='grant:' + uuid.uuid4().hex, user=self.user, source=source, scope='platform', order=order,
                    formats=['reader', 'audio'], valid_from=now, valid_until=now + timedelta(days=30))
        data.update(kw)
        return Entitlement.objects.create(**data)

    def subscription(self, **kw):
        plan = BillingPlan.objects.create(offer=self.us_offer(), interval_unit='month', provider='paddle')
        data = dict(user=self.user, plan=plan, provider='paddle', market='US')
        data.update(kw)
        return Subscription.objects.create(**data)

    def refused(self, make):
        with self.assertRaises(IntegrityError), transaction.atomic():
            make()

    def test_markets_table(self):
        self.assertEqual(MARKETS, {'IN': ('razorpay', 'INR'), 'US': ('paddle', 'USD'), 'GB': ('paddle', 'GBP'),
                                   'SG': ('xendit', 'SGD'), 'PH': ('xendit', 'PHP'), 'TH': ('xendit', 'THB')})

    def test_offer_market_provider_currency_pairs(self):
        self.us_offer()
        self.offer(market='GB', currency='GBP', provider='paddle', kind='pass_subscription')
        for market, currency, provider in (('US', 'INR', 'paddle'), ('IN', 'INR', 'paddle'), ('GB', 'USD', 'paddle'), ('IN', 'USD', 'razorpay')):
            self.refused(lambda: self.offer(market=market, currency=currency, provider=provider, kind='pass_subscription'))

    def test_pass_subscription_only_on_paddle(self):
        self.refused(lambda: self.offer(market='IN', currency='INR', provider='razorpay', kind='pass_subscription'))
        self.refused(lambda: self.offer(market='US', currency='USD', provider='paddle', kind='one_time_pass'))

    def test_ordered_offer_market_and_provider_are_frozen(self):
        from django.core.exceptions import ValidationError
        offer = self.us_offer()
        self.order(offer)
        offer.market, offer.currency = 'GB', 'GBP'
        with self.assertRaises(ValidationError):
            offer.save()
        subscribed = self.subscription().plan.offer
        self.refused(lambda: Offer.objects.filter(pk=subscribed.pk).update(market='GB', currency='GBP'))

    def test_order_provider_and_market_currency(self):
        self.refused(lambda: self.order(provider='local_test'))
        self.refused(lambda: self.order(self.us_offer(), currency='INR', total_minor=432))
        self.refused(lambda: self.order(market='US'))
        self.order(provider='unconfigured', market='IN')

    def test_paddle_order_needs_txn_id_shape(self):
        offer = self.us_offer()
        self.order(offer)  # no transaction yet
        self.refused(lambda: self.order(offer, provider_order_id='order_X'))
        self.refused(lambda: self.order(offer, provider_order_id='txn_' + 'A' * 26))
        self.order(offer, provider_order_id=TXN)

    def test_renewal_order_needs_subscription(self):
        offer = self.us_offer()
        self.refused(lambda: self.order(offer, kind='renewal', subscription=None))
        self.refused(lambda: self.order(offer, kind='gift'))
        self.order(offer, kind='renewal', subscription=self.subscription())

    def test_paddle_payment_requires_tax_fee_earnings_summing_to_amount(self):
        order = self.order(self.us_offer(), provider_order_id=TXN)
        self.paddle_payment(order)
        self.refused(lambda: self.paddle_payment(order, earnings_minor=300))
        self.refused(lambda: self.paddle_payment(order, tax_minor=None))
        self.refused(lambda: self.paddle_payment(order, payout_currency=None))
        self.refused(lambda: self.paddle_payment(order, payout_earnings_minor=None))
        self.refused(lambda: self.payment(self.order(), tax_minor=1))
        self.refused(lambda: self.payment(self.order(), payout_currency='INR'))

    def test_paddle_money_facts_are_frozen_after_insert(self):
        payment = self.paddle_payment(self.order(self.us_offer(), provider_order_id=TXN))
        # Each change, alone or with its counterpart, keeps the row valid under the CHECK constraints,
        # so the refusal comes from the payment guard trigger.
        for change in (dict(tax_minor=55, fee_minor=33), dict(fee_minor=56, earnings_minor=343), dict(earnings_minor=345, tax_minor=32),
                       dict(payout_currency='GBP'), dict(payout_earnings_minor=999), dict(billing_country='GB')):
            with self.subTest(change=change), self.assertRaisesRegex(IntegrityError, 'captured payment identity is immutable'), transaction.atomic():
                Payment.objects.filter(pk=payment.pk).update(**change)
        Payment.objects.filter(pk=payment.pk).update(status='partially_refunded')
        payment.refresh_from_db()
        self.assertEqual((payment.status, payment.version, payment.tax_minor, payment.fee_minor, payment.earnings_minor,
                          payment.payout_currency, payment.payout_earnings_minor, payment.billing_country),
                         ('partially_refunded', 2, 33, 55, 344, 'USD', 344, 'US'))
        razorpay = self.payment(self.order())
        self.refused(lambda: Payment.objects.filter(pk=razorpay.pk).update(billing_country='IN'))
        Payment.objects.filter(pk=razorpay.pk).update(status='refunded')
        razorpay.refresh_from_db()
        self.assertEqual((razorpay.status, razorpay.version), ('refunded', 2))

    def test_verification_source_matches_provider(self):
        order = self.order(self.us_offer(), provider_order_id=TXN)
        self.refused(lambda: self.paddle_payment(order, verification_source='razorpay_api_test'))
        self.refused(lambda: self.payment(self.order(), verification_source='paddle_api_sandbox'))
        self.refused(lambda: self.payment(self.order(), provider='local_test', verification_source='local_test'))
        self.payment(self.order(), provider='local_test', verification_source='synthetic_test')

    def test_paddle_active_subscription_needs_ids_not_mandate(self):
        now = timezone.now()
        period = dict(status='active', provider_status='active', current_period_start=now, current_period_end=now + timedelta(days=30))
        self.subscription(mandate=None, provider_subscription_id=SUB, provider_customer_id=CTM, **period)
        self.refused(lambda: self.subscription(mandate=None, provider_subscription_id='sub_' + 'c' * 26, provider_customer_id='', **period))
        self.refused(lambda: self.subscription(mandate=None, provider_subscription_id='sub_short', provider_customer_id=CTM, **period))
        plan = BillingPlan.objects.create(offer=self.offer(), interval_unit='month')
        self.refused(lambda: Subscription.objects.create(user=self.user, plan=plan, mandate=None, **period))
        mandate = Mandate.objects.create(user=self.user, status='authorized', provider_mandate_id='mandate-schema', max_amount_minor=432, authorized_at=now)
        Subscription.objects.create(user=self.user, plan=plan, mandate=mandate, **period)

    def test_provider_states_include_paddle_states(self):
        for state in ('trialing', 'past_due', 'canceled'):
            self.subscription(provider_status=state)
        self.refused(lambda: self.subscription(provider_status='unknown'))

    def test_paid_entitlement_needs_verified_payment(self):
        unpaid = self.order()
        self.refused(lambda: self.entitlement(unpaid))
        self.refused(lambda: self.entitlement(None))
        paid = self.order()
        self.payment(paid)
        self.entitlement(paid)
        real = self.order(test_only=False)
        self.payment(real, provider='local_test', verification_source='synthetic_test')
        self.refused(lambda: self.entitlement(real))
        sandbox_on_live = self.order(test_only=False)
        self.payment(sandbox_on_live)
        self.refused(lambda: self.entitlement(sandbox_on_live))
        failed = self.order()
        self.payment(failed, status='failed')
        self.refused(lambda: self.entitlement(failed))
        other = self.order(user=get_user_model().objects.create_user('other-schema@example.test', 'Local-Fixture-Password-47'))
        self.payment(other)
        self.refused(lambda: self.entitlement(other))
        Entitlement.objects.create(grant_key='free-unaffected', user=self.user, source='free', scope='platform', formats=['reader'],
                                   valid_from=timezone.now())

    def test_subscription_invoice_entitlement_needs_cycle_order(self):
        offer = self.us_offer()
        loose = self.order(offer, provider_order_id=TXN)
        self.paddle_payment(loose)
        self.refused(lambda: self.entitlement(loose, source='subscription_invoice'))
        cycle = self.order(offer, provider_order_id='txn_' + 'b' * 26, subscription=self.subscription())
        self.paddle_payment(cycle)
        self.entitlement(cycle, source='subscription_invoice')

    def test_revocation_after_refund_is_allowed_but_extension_is_not(self):
        order = self.order()
        payment = self.payment(order)
        grant = self.entitlement(order)
        Payment.objects.filter(pk=payment.pk).update(status='refunded')
        for change in (dict(valid_until=grant.valid_until + timedelta(days=1)), dict(valid_until=None),
                       dict(valid_from=grant.valid_from - timedelta(days=1)), dict(formats=['reader', 'audio', 'video'])):
            self.refused(lambda: Entitlement.objects.filter(pk=grant.pk).update(**change))
        Entitlement.objects.filter(order=order, revoked_at=None).update(revoked_at=timezone.now())
        Entitlement.objects.filter(pk=grant.pk).update(status='revoked', valid_until=grant.valid_until - timedelta(days=1))
        self.refused(lambda: Entitlement.objects.filter(pk=grant.pk).update(revoked_at=None))
        self.refused(lambda: Entitlement.objects.filter(pk=grant.pk).update(status='active'))

    def test_order_market_is_immutable(self):
        order = self.order()
        self.refused(lambda: Order.objects.filter(pk=order.pk).update(market='US', currency='USD', provider='paddle'))
        self.refused(lambda: Order.objects.filter(pk=order.pk).update(provider='unconfigured'))
        self.refused(lambda: Order.objects.filter(pk=order.pk).update(kind='renewal', subscription=self.subscription()))

    def test_order_subscription_is_set_once(self):
        offer = self.us_offer()
        order = self.order(offer)
        first, second = self.subscription(), self.subscription()
        Order.objects.filter(pk=order.pk).update(subscription=first)
        self.refused(lambda: Order.objects.filter(pk=order.pk).update(subscription=second))
        self.refused(lambda: Order.objects.filter(pk=order.pk).update(subscription=None))
        Order.objects.filter(pk=order.pk).update(subscription=first, status='paid')

    def test_billing_customer_mode_per_provider(self):
        BillingCustomer.objects.create(user=self.user, provider='paddle', mode='sandbox', provider_customer_id=CTM)
        BillingCustomer.objects.create(user=self.user, provider='razorpay', mode='test', provider_customer_id='cust_fixture')
        self.refused(lambda: BillingCustomer.objects.create(user=self.user, provider='paddle', mode='sandbox', provider_customer_id='ctm_' + 'd' * 26))
        self.refused(lambda: BillingCustomer.objects.create(user=self.user, provider='paddle', mode='live', provider_customer_id=CTM))
        self.refused(lambda: BillingCustomer.objects.create(user=self.user, provider='paddle', mode='test', provider_customer_id='ctm_' + 'e' * 26))
        self.refused(lambda: BillingCustomer.objects.create(user=self.user, provider='razorpay', mode='sandbox', provider_customer_id='cust_other'))
        self.refused(lambda: BillingCustomer.objects.create(user=self.user, provider='paddle', mode='live', provider_customer_id='cus_bad'))
        BillingCustomer.objects.create(user=self.user, provider='paddle', mode='live', provider_customer_id='ctm_' + 'f' * 26)

    def test_set_aside_once_per_month_and_currency(self):
        month = timezone.localdate().replace(day=1)
        ReinvestmentEntry.objects.create(month=month, kind='set_aside', amount_minor=10, currency='INR')
        ReinvestmentEntry.objects.create(month=month, kind='set_aside', amount_minor=10, currency='USD')
        self.refused(lambda: ReinvestmentEntry.objects.create(month=month, kind='set_aside', amount_minor=5, currency='USD'))
