"""One purchase gate for both providers (spec section 6; C9, owner answer O3; preflight F17, F18).

Mocked Razorpay only: `billing.checkout.RazorpayClient` is patched and never reaches a network.
"""
import uuid
from datetime import timedelta
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.utils import timezone
from core.api import DomainError
from core.models import OutboxJob
from . import checkout, founding, tests as fixtures
from .gates import provider_mode, purchase_gate
from .models import Offer, Order
from .services import checkout_data
from .testing import declare_residence

RAZORPAY_TEST = dict(RAZORPAY_ENABLED=True, RAZORPAY_MODE='test', RAZORPAY_KEY_ID='rzp_test_fixture', RAZORPAY_KEY_SECRET='fixture-secret',
                     MERCHANT_ENTITY_CONFIG_VERSION='sandbox-fixture')
QUALIFIER = 'owner-staff@example.test'


def open_founding_offers(staff):
    """The founding plans as `ensure_founding_plans` creates them (test-only), approved and active for the sandbox run."""
    plans = founding.ensure_founding_plans(staff)
    Offer.objects.filter(pk__in=[plan.offer_id for plan in plans.values()]).update(approved=True, active=True)
    return {unit: Offer.objects.get(pk=plan.offer_id) for unit, plan in plans.items()}


@override_settings(**RAZORPAY_TEST, FREE_ACCESS_ENABLED=True, MAISON_SANDBOX_QUALIFIERS=frozenset({QUALIFIER}))
class PurchaseGateTests(TestCase):
    setUp_fixtures = fixtures.BillingStateMachineTests.setUp

    def setUp(self):
        self.setUp_fixtures()
        self.offers = open_founding_offers(self.staff)
        self.month = self.offers['month']
        self.qualifier = get_user_model().objects.create_user(QUALIFIER, 'Local-Qualifier-Test-Strong47', is_staff=True, is_verified=True)
        declare_residence(self.qualifier, 'IN')

    def data(self, offer):
        return {'offer_id': str(offer.id), 'offer_version': offer.version, 'terms_version': offer.terms_version, 'return_path': '/en/pass/'}

    def historical_order(self, user):
        """A pre-existing order (preflight F17): created directly, already carrying a provider order id."""
        offer = self.month
        snapshot = {'kind': offer.kind, 'market': 'IN', 'edition_id': None, 'formats': offer.formats, 'duration_seconds': offer.duration_seconds,
                    'terms_version': offer.terms_version, 'offer_version': offer.version, 'test_only': True, 'territory': 'IN'}
        return Order.objects.create(user=user, offer=offer, operation_id=uuid.uuid4(), request_sha256='e' * 64, total_minor=offer.price_minor,
                                    currency='INR', market='IN', provider='razorpay', provider_order_id='order_historicalfixture', test_only=True,
                                    status='created', offer_snapshot=snapshot, expires_at=timezone.now() + timedelta(minutes=30))

    def assert_refused(self, user, offer, code='free_access_enabled'):
        with self.assertRaises(DomainError) as error:
            checkout.create_order(user, self.data(offer), uuid.uuid4(), 'IN')
        self.assertEqual(error.exception.code, code)

    def test_free_access_blocks_non_qualifier_everywhere(self):
        historical = self.historical_order(self.user)
        before = Order.objects.count()
        with patch('billing.checkout.RazorpayClient') as adapter:
            self.assert_refused(self.user, self.month)
            with self.assertRaises(DomainError) as error:
                checkout.eligible(self.user, self.month, 'IN')
            self.assertEqual(error.exception.code, 'free_access_enabled')
            self.assertIsNone(checkout_data(historical))
            adapter.assert_not_called()
        self.assertEqual(Order.objects.count(), before)
        self.assertFalse(OutboxJob.objects.filter(kind='checkout_reconcile').exists())
        # An unattempted checkout job for an order created before free access was switched on stops at the gate.
        unattempted = Order.objects.create(user=self.user, offer=self.month, operation_id=uuid.uuid4(), request_sha256='d' * 64,
                                           total_minor=self.month.price_minor, currency='INR', market='IN', provider='razorpay', test_only=True,
                                           status='creating', offer_snapshot=dict(historical.offer_snapshot), expires_at=timezone.now() + timedelta(minutes=30))
        job = OutboxJob.objects.create(kind='checkout_reconcile', dedupe_key=f'checkout:{unattempted.id}', actor=self.user,
                                       payload={'order_id': str(unattempted.id)}, not_before=timezone.now())
        with patch('billing.checkout.RazorpayClient') as adapter:
            with self.assertRaises(DomainError) as error:
                checkout.process_checkout(job)
            self.assertEqual(error.exception.code, 'free_access_enabled')
            adapter.assert_not_called()

    def test_unknown_offer_answers_free_access_before_lookup(self):
        with self.assertRaises(DomainError) as error:
            checkout.create_order(self.user, {'offer_id': str(uuid.uuid4())}, uuid.uuid4(), 'IN')
        self.assertEqual(error.exception.code, 'free_access_enabled')

    def test_qualifier_can_buy_test_offer_while_free_access_on(self):
        purchase_gate(self.qualifier, self.month)
        status, body = checkout.create_order(self.qualifier, self.data(self.month), uuid.uuid4(), 'IN')
        self.assertEqual(status, 202)
        order = Order.objects.get(pk=body['order_id'])
        self.assertTrue(order.test_only)
        job = OutboxJob.objects.get(dedupe_key=f'checkout:{order.id}')
        with patch('billing.checkout.RazorpayClient') as adapter:
            adapter.return_value.create_order.return_value = {'id': 'order_qualifierfixture', 'amount': order.total_minor, 'currency': 'INR', 'receipt': str(order.id)}
            checkout.process_checkout(job)
        order.refresh_from_db()
        self.assertEqual(checkout_data(order)['provider_order_id'], 'order_qualifierfixture')
        # Everyone else still sees no payment action for the very same kind of order.
        self.assertIsNone(checkout_data(self.historical_order(self.user)))

    def test_qualifier_cannot_buy_live_offer(self):
        Offer.objects.filter(pk=self.month.pk).update(test_only=False)
        self.month.refresh_from_db()
        self.assert_refused(self.qualifier, self.month)
        with override_settings(RAZORPAY_MODE='live', RAZORPAY_KEY_ID='rzp_live_fixture', RAZORPAY_LIVE_APPROVED=True):
            with self.assertRaises(DomainError) as error:
                purchase_gate(self.qualifier, self.month)
            self.assertEqual(error.exception.code, 'free_access_enabled')
        # A test-only offer while the provider runs live is refused too.
        Offer.objects.filter(pk=self.month.pk).update(test_only=True)
        self.month.refresh_from_db()
        with override_settings(RAZORPAY_MODE='live'):
            with self.assertRaises(DomainError) as error:
                purchase_gate(self.qualifier, self.month)
            self.assertEqual(error.exception.code, 'free_access_enabled')
        self.assertFalse(Order.objects.exists())

    def test_non_staff_listed_email_is_not_a_qualifier(self):
        listed = get_user_model().objects.create_user('Owner-Listed@example.test', 'Local-Listed-Test-Strong47', is_verified=True)
        declare_residence(listed, 'IN')
        with override_settings(MAISON_SANDBOX_QUALIFIERS=frozenset({'owner-listed@example.test'})):
            self.assert_refused(listed, self.month)
            unverified_staff = get_user_model().objects.create_user('unverified-staff@example.test', 'Local-Listed-Test-Strong47', is_staff=True)
            with override_settings(MAISON_SANDBOX_QUALIFIERS=frozenset({'unverified-staff@example.test'})):
                with self.assertRaises(DomainError) as error:
                    purchase_gate(unverified_staff, self.month)
                self.assertEqual(error.exception.code, 'free_access_enabled')
        # Staff that is not listed is no qualifier either.
        with self.assertRaises(DomainError) as error:
            purchase_gate(self.staff, self.month)
        self.assertEqual(error.exception.code, 'free_access_enabled')
        self.assertFalse(Order.objects.exists())

    @override_settings(FREE_ACCESS_ENABLED=False)
    def test_free_access_off_lets_every_check_decide(self):
        purchase_gate(self.user, self.month)
        status, _ = checkout.create_order(self.user, self.data(self.month), uuid.uuid4(), 'IN')
        self.assertEqual(status, 202)

    def test_free_purchase_guard_is_gone(self):
        self.assertFalse(hasattr(checkout, 'free_purchase_guard'))


class ProviderModeTests(TestCase):
    @override_settings(RAZORPAY_MODE='test', PADDLE_ENV='sandbox')
    def test_test_and_sandbox(self):
        self.assertEqual(provider_mode('razorpay'), 'test')
        self.assertEqual(provider_mode('paddle'), 'sandbox')

    @override_settings(RAZORPAY_MODE='live', PADDLE_ENV='live')
    def test_live(self):
        self.assertEqual(provider_mode('razorpay'), 'live')
        self.assertEqual(provider_mode('paddle'), 'live')

    @override_settings(RAZORPAY_MODE='sandbox', PADDLE_ENV='test')
    def test_wrong_mode_names_and_unknown_provider_fail_closed(self):
        for provider in ('razorpay', 'paddle', 'stripe'):
            with self.assertRaises(DomainError) as error:
                provider_mode(provider)
            self.assertEqual(error.exception.code, 'provider_not_enabled')
