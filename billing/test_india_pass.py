"""India prepaid Pass through the Razorpay one-time order adapter (spec C3, sections 3.3 and 5; owner answer O1).

INR 99 month / INR 999 year, no auto-renewal, platform-scope entitlement for the paid term. Mocked Razorpay only.
"""
import uuid
from datetime import timedelta
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from accounts.models import BillingResidence
from core.api import DomainError
from core.models import OutboxJob
from . import checkout, services, tests as fixtures
from .models import Entitlement, Invoice, Offer, Order, Payment, Refund
from .refunds import process_refund_job
from .test_purchase_gate import RAZORPAY_TEST, open_founding_offers
from .testing import declare_residence, paid_order


@override_settings(**RAZORPAY_TEST, FREE_ACCESS_ENABLED=False, MAISON_SERVICE_TERRITORIES=('IN', 'US', 'GB'))
class IndiaPrepaidPassTests(TestCase):
    setUp_fixtures = fixtures.BillingStateMachineTests.setUp

    def setUp(self):
        self.setUp_fixtures()
        self.offers = open_founding_offers(self.staff)
        self.month = self.offers['month']

    def create(self, user=None, offer=None, territory='IN'):
        offer = offer or self.month
        data = {'offer_id': str(offer.id), 'offer_version': offer.version, 'terms_version': offer.terms_version, 'return_path': '/en/pass/'}
        _, body = checkout.create_order(user or self.user, data, uuid.uuid4(), territory)
        return Order.objects.get(pk=body['order_id'])

    def provider_order(self, order):
        job = OutboxJob.objects.get(dedupe_key=f'checkout:{order.id}')
        with patch('billing.checkout.RazorpayClient') as adapter:
            adapter.return_value.create_order.return_value = {'id': 'order_passfixture', 'amount': order.total_minor, 'currency': order.currency, 'receipt': str(order.id)}
            checkout.process_checkout(job)
        order.refresh_from_db()
        return order

    def capture(self, order):
        row = {'id': 'pay_passfixture', 'order_id': order.provider_order_id, 'status': 'captured', 'captured': True,
               'amount': order.total_minor, 'currency': order.currency}
        with patch('billing.checkout.RazorpayClient') as adapter:
            adapter.return_value.fetch_payment.return_value = row
            data = checkout.reconcile_payment(order, 'pay_passfixture', event_id='pass-fixture-event')
        order.refresh_from_db()
        return data

    def bought(self):
        order = self.provider_order(self.create())
        self.assertEqual(self.capture(order)['fulfillment_status'], 'granted')
        return order

    def test_in_member_orders_founding_month_pass(self):
        order = self.create()
        self.assertEqual((order.total_minor, order.currency, order.market, order.provider), (9900, 'INR', 'IN', 'razorpay'))
        self.assertEqual(order.offer_snapshot['kind'], 'one_time_pass')
        self.assertEqual(order.offer_snapshot['market'], 'IN')
        self.assertIsNone(order.offer_snapshot['edition_id'])
        self.assertEqual(order.offer_snapshot['duration_seconds'], 2592000)
        year = self.create(offer=self.offers['year'])
        self.assertEqual((year.total_minor, year.offer_snapshot['duration_seconds']), (99900, 31536000))
        self.assertFalse(checkout.offer_data(self.month)['auto_renews'])

    def test_us_resident_cannot_buy_india_pass(self):
        resident = get_user_model().objects.create_user('us-resident@example.test', 'Local-Resident-Test-Strong47', is_verified=True)
        declare_residence(resident, 'US')
        for territory in ('US', 'IN'):
            with self.assertRaises(DomainError) as error:
                self.create(user=resident, territory=territory)
            self.assertEqual(error.exception.code, 'region_unavailable')
        undeclared = get_user_model().objects.create_user('undeclared@example.test', 'Local-Resident-Test-Strong47', is_verified=True)
        with self.assertRaises(DomainError) as error:
            self.create(user=undeclared)
        self.assertEqual(error.exception.code, 'region_unavailable')
        self.assertFalse(Order.objects.exists())

    def test_capture_grants_platform_entitlement_for_term(self):
        order = self.bought()
        entitlement = Entitlement.objects.get(user=self.user)
        self.assertEqual(entitlement.order_id, order.id)
        self.assertEqual((entitlement.scope, entitlement.source, entitlement.edition_id), ('platform', 'one_time_order', None))
        self.assertEqual(entitlement.formats, ['audio', 'reader'])
        self.assertEqual(entitlement.valid_until - entitlement.valid_from, timedelta(seconds=2592000))
        self.assertEqual(entitlement.grant_key, f'order:{order.id}')
        self.assertEqual(order.payments.get().verification_source, 'razorpay_api_test')
        self.assertTrue(Invoice.objects.get(order=order).number.startswith('SANDBOX-'))

    def test_platform_entitlement_unlocks_audio_on_any_live_title(self):
        revision = self.edition.live_revision
        self.assertFalse(services.has_entitlement(self.user, revision, 'audio'))
        self.bought()
        self.assertTrue(services.has_entitlement(self.user, revision, 'audio'))
        self.assertTrue(services.has_entitlement(self.user, revision, 'reader'))

    def test_refund_revokes_pass(self):
        order = self.bought()
        payment = order.payments.get()
        _, proposal = services.request_refund(self.user, order.pk, uuid.uuid4())
        services.approve_refund(self.staff, proposal['refund_id'], order.total_minor, proposal['version'], uuid.uuid4())
        refund = Refund.objects.get(pk=proposal['refund_id'])
        job = OutboxJob.objects.get(dedupe_key=f'refund-submit:{refund.id}')
        with patch('billing.refunds.RazorpayClient') as adapter:
            adapter.return_value.create_refund.return_value = {'id': 'rfnd_passfixture', 'payment_id': payment.provider_payment_id, 'amount': refund.amount_minor,
                                                               'currency': refund.currency, 'receipt': str(refund.pk), 'notes': {'maison_refund_id': str(refund.pk)}, 'status': 'processed'}
            self.assertEqual(process_refund_job(job)['status'], 'processed')
        self.assertIsNotNone(Entitlement.objects.get(order=order).revoked_at)
        self.assertFalse(services.has_entitlement(self.user, self.edition.live_revision, 'audio'))

    @override_settings(RAZORPAY_MODE='live', RAZORPAY_KEY_ID='rzp_live_fixture', RAZORPAY_LIVE_APPROVED=False)
    def test_live_india_still_refused_without_approval(self):
        Offer.objects.filter(pk=self.month.pk).update(test_only=False)
        self.month.refresh_from_db()
        with patch('billing.checkout.RazorpayClient') as adapter:
            with self.assertRaises(DomainError) as error:
                self.create()
            self.assertEqual(error.exception.code, 'provider_not_enabled')
            adapter.assert_not_called()
        self.assertFalse(Order.objects.exists())

    def test_residence_changed_after_order_is_refused_at_checkout(self):
        order = self.create()
        BillingResidence.objects.filter(user=self.user).update(country='US', edge_country='US')
        job = OutboxJob.objects.get(dedupe_key=f'checkout:{order.id}')
        with patch('billing.checkout.RazorpayClient') as adapter:
            with self.assertRaises(DomainError) as error:
                checkout.process_checkout(job)
            self.assertEqual(error.exception.code, 'region_unavailable')
            adapter.assert_not_called()
        order.refresh_from_db()
        self.assertIsNone(order.provider_order_id)

    def test_residence_changed_after_order_is_refused_at_payment_completion(self):
        order = self.provider_order(self.create())
        self.assertIsNotNone(services.checkout_data(order))
        BillingResidence.objects.filter(user=self.user).update(country='US', edge_country='US')
        self.assertIsNone(services.checkout_data(order))
        data = self.capture(order)
        self.assertEqual((data['status'], data['fulfillment_status'], data['entitlement_ids']), ('paid', 'review', []))
        self.assertTrue(Payment.objects.filter(order=order).exists())
        self.assertFalse(Entitlement.objects.filter(order=order).exists())
        self.assertFalse(Invoice.objects.filter(order=order).exists())
        self.assertEqual(OutboxJob.objects.get(kind='refund_reconcile').payload['reason'], 'residence_changed')

    def test_returning_founding_member_buys_first_offer_version(self):
        paid_order(self.user, offer=self.month)
        newer = Offer.objects.create(code='founding-pass-month', version=2, name=self.month.name, kind='one_time_pass', formats=['audio', 'reader'],
                                     price_minor=12900, currency='INR', duration_seconds=2592000, terms_version='founding-pass-v1',
                                     approved=True, active=True, test_only=True)
        with self.assertRaises(DomainError) as error:
            checkout.eligible(self.user, newer, 'IN')
        self.assertEqual(error.exception.code, 'offer_unavailable')
        checkout.eligible(self.user, self.month, 'IN')
        newcomer = get_user_model().objects.create_user('newcomer@example.test', 'Local-Newcomer-Test-Strong47', is_verified=True)
        declare_residence(newcomer, 'IN')
        checkout.eligible(newcomer, newer, 'IN')
        with self.assertRaises(DomainError) as error:
            checkout.eligible(newcomer, self.month, 'IN')
        self.assertEqual(error.exception.code, 'offer_unavailable')
