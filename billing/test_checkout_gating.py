"""Provider-agnostic checkout gating for the Razorpay (India) path: trusted territory, adult-only, worker-time re-checks.

Mocked Razorpay only (`billing.checkout.RazorpayClient` is patched); nothing here reaches a network.
"""
import json
import uuid
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.test import RequestFactory, TestCase, override_settings
from core.api import DomainError
from core.models import OutboxJob
from library.validation import validate_schema
from . import tests as fixtures
from .checkout import create_order, eligible, process_checkout
from .gates import order_market_holds
from .models import Order
from .testing import declare_residence
from . import views

SANDBOX = dict(RAZORPAY_ENABLED=True, RAZORPAY_MODE='test', RAZORPAY_KEY_ID='rzp_test_fixture', RAZORPAY_KEY_SECRET='fixture-secret',
               MERCHANT_ENTITY_CONFIG_VERSION='sandbox-fixture', MAISON_SERVICE_TERRITORIES=('IN', 'US', 'GB'), MAISON_PAID_MARKETS=('IN', 'US', 'GB'))


@override_settings(**SANDBOX)
class TrustedTerritoryTests(TestCase):
    setUp = fixtures.BillingStateMachineTests.setUp

    def data(self, **extra):
        return {'offer_id': str(self.offer.id), 'offer_version': self.offer.version, 'terms_version': self.offer.terms_version,
                'return_path': '/en/vault/', **extra}

    def post(self, body, territory='IN', key=None):
        request = RequestFactory().post('/api/v1/commerce/orders', json.dumps(body), content_type='application/json',
                                        HTTP_IDEMPOTENCY_KEY=str(key or uuid.uuid4()))
        request.user = self.user
        request.territory = territory  # what the origin middleware sets from the trusted edge header
        return views.orders(request)

    def test_client_supplied_country_currency_price_and_market_are_rejected_not_trusted(self):
        for field, value in (('country', 'US'), ('territory', 'US'), ('market', 'US'), ('currency', 'USD'), ('price_minor', 1), ('total_minor', 1), ('provider', 'paddle')):
            response = self.post(self.data(**{field: value}))
            self.assertEqual(response.status_code, 422, field)
        self.assertFalse(Order.objects.exists())

    def test_order_market_provider_currency_and_price_come_from_the_offer_and_residence(self):
        response = self.post(self.data())
        self.assertEqual(response.status_code, 202)
        row = Order.objects.get()
        self.assertEqual((row.market, row.provider, row.currency, row.total_minor), ('IN', 'razorpay', 'INR', self.offer.price_minor))
        self.assertEqual(row.offer_snapshot['territory'], 'IN')
        validate_schema(json.loads(response.content), 'Order')

    def test_edge_country_that_differs_from_declared_residence_is_refused(self):
        for edge in ('US', 'GB', 'ZZ', 'SG'):
            with self.assertRaises(DomainError, msg=edge) as error:
                create_order(self.user, self.data(), uuid.uuid4(), edge)
            self.assertEqual(error.exception.code, 'region_unavailable')
        self.assertFalse(Order.objects.exists())

    def test_no_declared_residence_is_refused(self):
        from accounts.models import BillingResidence
        BillingResidence.objects.filter(user=self.user).delete()
        with self.assertRaises(DomainError) as error:
            create_order(self.user, self.data(), uuid.uuid4(), 'IN')
        self.assertEqual(error.exception.code, 'region_unavailable')

    def test_market_outside_paid_markets_or_service_territories_is_refused(self):
        with override_settings(MAISON_PAID_MARKETS=('US', 'GB')), self.assertRaises(DomainError) as error:
            create_order(self.user, self.data(), uuid.uuid4(), 'IN')
        self.assertEqual(error.exception.code, 'region_unavailable')
        with override_settings(MAISON_SERVICE_TERRITORIES=('US', 'GB')), self.assertRaises(DomainError) as error:
            create_order(self.user, self.data(), uuid.uuid4(), 'IN')
        self.assertEqual(error.exception.code, 'region_unavailable')

    def test_residence_declared_for_another_market_cannot_buy_the_india_offer(self):
        from accounts.models import BillingResidence
        BillingResidence.objects.filter(user=self.user).update(country='US', edge_country='US')
        with self.assertRaises(DomainError) as error:
            create_order(self.user, self.data(), uuid.uuid4(), 'US')
        self.assertEqual(error.exception.code, 'region_unavailable')

    def test_residence_change_after_order_creation_is_refused_at_worker_time_and_by_order_market_holds(self):
        _, body = create_order(self.user, self.data(), uuid.uuid4(), 'IN')
        order = Order.objects.get(pk=body['order_id'])
        job = OutboxJob.objects.get(dedupe_key=f'checkout:{order.id}')
        self.assertTrue(order_market_holds(order))
        from accounts.models import BillingResidence
        BillingResidence.objects.filter(user=self.user).update(country='US', edge_country='US')
        self.assertFalse(order_market_holds(order))
        with patch('billing.checkout.RazorpayClient') as adapter, self.assertRaises(DomainError) as error:
            process_checkout(job)
        self.assertIn(error.exception.code, ('region_unavailable',))
        adapter.return_value.create_order.assert_not_called()
        order.refresh_from_db()
        self.assertFalse(order.provider_order_id)

    def test_residence_change_between_checkout_and_capture_withholds_access(self):
        """A pending order does not lock residence: money is kept for refund review, never granted."""
        from dataclasses import replace
        from . import services
        order = self.razorpay_order_for_user()
        from accounts.models import BillingResidence
        BillingResidence.objects.filter(user=self.user).update(country='US', edge_country='US')
        facts = replace(self.facts(order, payment_id='pay_moved'), provider='razorpay', verification_source='razorpay_api_test', order_reference='order_fixture')
        result = services.apply_capture(order.id, facts, event_id='evt_moved')
        self.assertEqual(result['fulfillment_status'], 'review')
        self.assertFalse(order.entitlements.exists())
        self.assertTrue(order.payments.exists())

    razorpay_order_for_user = lambda self: fixtures.BillingStateMachineTests.razorpay_order(self)
    facts = fixtures.BillingStateMachineTests.facts


@override_settings(**SANDBOX)
class AdultOnlyGatingTests(TestCase):
    """FINDING (see PR): checkout previously enforced active+verified but never `guardian_managed`; these pin the fix.

    There is no date of birth or child field anywhere in billing; the only persisted adult signal is the
    `guardian_managed` flag (set only by the retired guardian route) plus the registration-time declaration audit row.
    """
    setUp = fixtures.BillingStateMachineTests.setUp

    def data(self):
        return {'offer_id': str(self.offer.id), 'offer_version': self.offer.version, 'terms_version': self.offer.terms_version, 'return_path': '/en/vault/'}

    def test_adult_verified_active_member_can_order(self):
        status, _ = create_order(self.user, self.data(), uuid.uuid4(), 'IN')
        self.assertEqual(status, 202)

    def test_unverified_or_inactive_member_is_refused_at_order_creation(self):
        for field, value, code in (('is_verified', False, 'region_unavailable'), ('is_active', False, 'verification_required')):
            setattr(self.user, field, value)
            self.user.save()
            with self.assertRaises(DomainError, msg=field) as error:
                create_order(self.user, self.data(), uuid.uuid4(), 'IN')
            self.assertIn(error.exception.code, ('verification_required', 'region_unavailable'))
            setattr(self.user, field, not value)
            self.user.save()
        self.assertFalse(Order.objects.exists())

    def test_guardian_managed_account_is_refused_at_order_creation(self):
        self.user.guardian_managed = True
        self.user.save()
        with self.assertRaises(DomainError) as error:
            create_order(self.user, self.data(), uuid.uuid4(), 'IN')
        self.assertEqual(error.exception.code, 'adult_account_required')
        self.assertEqual(error.exception.status, 403)
        self.assertFalse(Order.objects.exists())
        with self.assertRaises(DomainError) as error:
            eligible(self.user, self.offer, 'IN')
        self.assertEqual(error.exception.code, 'adult_account_required')

    def test_account_that_stops_being_adult_verified_or_active_is_refused_at_worker_time_with_no_provider_call(self):
        for change in ({'guardian_managed': True}, {'is_verified': False}, {'is_active': False}):
            order_user = get_user_model().objects.create_user(f'w{uuid.uuid4().hex[:8]}@example.test', 'Local-Payment-Test-Strong47', is_verified=True)
            declare_residence(order_user, 'IN')
            _, body = create_order(order_user, self.data(), uuid.uuid4(), 'IN')
            job = OutboxJob.objects.get(dedupe_key=f"checkout:{body['order_id']}")
            get_user_model().objects.filter(pk=order_user.pk).update(**change)
            with patch('billing.checkout.RazorpayClient') as adapter, self.assertRaises(DomainError, msg=str(change)):
                process_checkout(job)
            adapter.return_value.create_order.assert_not_called()
            adapter.return_value.find_order.assert_not_called()
            self.assertFalse(Order.objects.get(pk=body['order_id']).provider_order_id)

    def test_billing_collects_no_new_personal_data(self):
        """The order input schema has no date-of-birth, age or guardian field and rejects unknown fields."""
        request = RequestFactory().post('/api/v1/commerce/orders', json.dumps({**self.data(), 'date_of_birth': '2000-01-01'}),
                                        content_type='application/json', HTTP_IDEMPOTENCY_KEY=str(uuid.uuid4()))
        request.user = self.user
        request.territory = 'IN'
        self.assertEqual(views.orders(request).status_code, 422)
        from billing.models import Order as OrderModel
        names = {f.name for f in OrderModel._meta.get_fields()}
        self.assertFalse({n for n in names if 'birth' in n or 'age' == n or 'dob' in n or 'guardian' in n})
