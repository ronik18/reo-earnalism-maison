"""Paddle checkout for the US/GB Pass (spec 4.2, 4.3; C5, C6; preflight F21, F23, F25, F35).

`billing.paddle.PaddleClient` is patched in every test (plan Global Constraints): nothing reaches Paddle.
"""
import copy
import hashlib
import json
import uuid
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.utils import timezone

from core.api import DomainError
from core.models import OutboxJob
from library.validation import validate_schema
from . import checkout, market_pass
from .paddle import PaddleClient as RealPaddleClient  # the real request builder, imported before any patch
from .models import BillingCustomer, Entitlement, Order, Payment
from .services import checkout_data, order_data
from .subscription_models import BillingPlan
from .testing import declare_residence

FIXTURES = Path(__file__).resolve().parent / 'fixtures' / 'paddle'
CTM = 'ctm_01fixturemember00000000000'
PRICE_IDS = {'pass-us-month': 'pri_01fixtureusmonth0000000000', 'pass-us-year': 'pri_01fixtureusyear00000000000',
             'pass-gb-month': 'pri_01fixturegbmonth0000000000', 'pass-gb-year': 'pri_01fixturegbyear00000000000'}
PADDLE_SANDBOX = dict(PADDLE_ENABLED=True, PADDLE_ENV='sandbox', PADDLE_API_KEY='pdl_sdbx_apikey_fixture', PADDLE_CLIENT_TOKEN='test_fixturetoken',
                      PADDLE_WEBHOOK_SECRETS=('pdl_ntfset_fixture_current',), PADDLE_PRICE_IDS=PRICE_IDS, PADDLE_LIVE_APPROVED=False,
                      FREE_ACCESS_ENABLED=False, MAISON_SERVICE_TERRITORIES=('IN', 'US', 'GB'), MAISON_PAID_MARKETS=('IN', 'US', 'GB'))
# GB prices are VAT-inclusive: total 349 = tax 58 + fee 40 + earnings 251 (synthetic, balanced like the US fixture).
GB_TOTALS = {'subtotal': '291', 'tax': '58', 'total': '349', 'fee': '40', 'earnings': '251', 'grand_total': '349'}


def fixture(name):
    return json.loads((FIXTURES / name).read_text())['data']


def new_txn_id():
    return 'txn_' + uuid.uuid4().hex[:26]


def price_for(code, **changes):
    """The Paddle price record for `code`, derived from the US/GB month fixtures."""
    market = code.split('-')[1].upper()
    price = copy.deepcopy(fixture('api-price-us-month.json' if market == 'US' else 'api-price-gb-month.json'))
    price['id'] = PRICE_IDS[code]
    price['unit_price']['amount'] = str(market_pass.SPECS[code]['price_minor'])
    price['billing_cycle']['interval'] = market_pass.SPECS[code]['unit']
    for key, value in changes.items():
        if key in ('amount', 'currency_code'):
            price['unit_price'][key] = value
        elif key in ('interval', 'frequency'):
            price['billing_cycle'][key] = value
        else:
            price[key] = value
    return price


def created_txn(order, customer_id, price_id, txn_id):
    """Paddle's answer to create-transaction: the request echoed back, not yet paid."""
    txn = copy.deepcopy(fixture('api-transaction-us-completed.json'))
    txn.update(id=txn_id, status='ready', customer_id=customer_id, currency_code=order.currency, billing_period=None,
               custom_data={'maison_order_id': str(order.id), 'maison_user': str(order.user.public_id)})
    txn['items'][0]['price']['id'] = price_id
    return txn


def customer_for(user):
    """The Paddle customer id the mocked Paddle assigns to `user` (the fixture id for the first US member)."""
    if user.email == 'us-member@example.test':
        return CTM
    return 'ctm_' + hashlib.sha256(user.email.encode()).hexdigest()[:26]


def completed_txn(order, *, customer_id=None, start=None, days=30, origin='web', **changes):
    """A completed transaction for `order` as `get_transaction(..., include=address)` returns it."""
    customer_id = customer_id or customer_for(order.user)
    txn = copy.deepcopy(fixture('api-transaction-us-completed.json'))
    start = start or timezone.now() - timedelta(minutes=1)
    txn.update(id=order.provider_order_id, customer_id=customer_id, currency_code=order.currency, origin=origin,
               billed_at=timezone.now().isoformat(), custom_data={'maison_order_id': str(order.id), 'maison_user': str(order.user.public_id)},
               billing_period={'starts_at': start.isoformat(), 'ends_at': (start + timedelta(days=days)).isoformat()})
    txn['items'][0]['price']['id'] = PRICE_IDS[order.offer.code]
    if order.market == 'GB':
        txn['address']['country_code'] = 'GB'
        for totals in (txn['details']['totals'], txn['details']['payout_totals']):
            totals.update(GB_TOTALS, currency_code='GBP')
    for key, value in changes.items():
        if key == 'country':
            txn['address']['country_code'] = value
        elif key == 'subtotal':
            txn['details']['totals']['subtotal'] = value
        else:
            txn[key] = value
    return txn


def member(email, country='US', **extra):
    user = get_user_model().objects.create_user(email, 'Local-Paddle-Test-Strong47', is_verified=True, **extra)
    if country:
        declare_residence(user, country)
    return user


def open_market(staff, market):
    plans = market_pass.ensure_market_plans(staff, market)
    BillingPlan.objects.filter(pk__in=[p.pk for p in plans.values()]).update(merchant_approved_at=timezone.now())
    market_pass.activate_market_plans(staff, market)
    return {unit: BillingPlan.objects.select_related('offer').get(pk=p.pk).offer for unit, p in plans.items()}


class PaddleFixtures:
    """Shared setUp and steps for the checkout and lifecycle tests."""

    def setUp(self):
        self.staff = get_user_model().objects.create_superuser('paddle-staff@example.test', 'Local-Paddle-Staff-Strong47')
        self.staff.is_verified = True; self.staff.save()
        self.us = open_market(self.staff, 'US')
        self.gb = open_market(self.staff, 'GB')
        self.user = member('us-member@example.test', 'US')

    def create(self, user=None, offer=None, territory=None):
        user = user or self.user
        offer = offer or self.us['month']
        data = {'offer_id': str(offer.id), 'offer_version': offer.version, 'terms_version': offer.terms_version, 'return_path': '/en/pass/'}
        _, body = checkout.create_order(user, data, uuid.uuid4(), territory or offer.market)
        return Order.objects.get(pk=body['order_id'])

    def run_checkout(self, order, client=None, txn_id=None, customers=()):
        """Run the order's checkout job with a mocked Paddle; returns the mocked client."""
        job = OutboxJob.objects.get(dedupe_key=f'checkout:{order.id}')
        txn_id = txn_id or new_txn_id()
        with patch('billing.paddle.PaddleClient') as adapter:
            paddle = adapter.return_value
            paddle.get_price.side_effect = lambda price_id: price_for(next(c for c, p in PRICE_IDS.items() if p == price_id))
            paddle.list_customers.return_value = list(customers)
            paddle.create_customer.return_value = {'id': customer_for(order.user), 'email': order.user.email, 'status': 'active'}
            paddle.create_transaction.side_effect = lambda o, ctm, pri: created_txn(o, ctm, pri, txn_id)
            if client:
                client(paddle)
            try:
                result = checkout.process_checkout(job)
            finally:
                order.refresh_from_db()
            self.last_result = result
        return paddle

    def bought(self, user=None, offer=None):
        """A checkout order with its Paddle transaction created."""
        order = self.create(user, offer)
        self.run_checkout(order)
        return order

    def pay(self, order, txn=None, event_id=None):
        """The worker reconciliation of `order` (verify poll) with `txn` as Paddle's GET answer."""
        from .paddle_lifecycle import reconcile_order
        with patch('billing.paddle.PaddleClient') as adapter:
            adapter.return_value.get_transaction.return_value = txn or completed_txn(order)
            result = reconcile_order(order)
        order.refresh_from_db()
        return result


@override_settings(**PADDLE_SANDBOX)
class PaddleCheckoutTests(PaddleFixtures, TestCase):
    def test_us_member_gets_paddle_transaction(self):
        order = self.create()
        self.assertEqual((order.provider, order.market, order.currency, order.total_minor, order.test_only), ('paddle', 'US', 'USD', 399, True))
        txn_id = new_txn_id()
        sent = []

        def body_sent(paddle):
            # Run the real request builder against a recorder, so the asserted body is what Paddle would receive.
            def create(sent_order, customer_id, price_id):
                class Recorder:
                    def _object(self, method, path, payload=None):
                        sent.append((method, path, payload))
                        return created_txn(sent_order, customer_id, price_id, txn_id)
                return RealPaddleClient.create_transaction(Recorder(), sent_order, customer_id, price_id)
            paddle.create_transaction.side_effect = create
        paddle = self.run_checkout(order, client=body_sent)
        self.assertEqual((order.provider_order_id, order.status), (txn_id, 'created'))
        paddle.create_transaction.assert_called_once()
        self.assertEqual(sent, [('POST', '/transactions', {
            'items': [{'price_id': PRICE_IDS['pass-us-month'], 'quantity': 1}], 'customer_id': CTM, 'collection_mode': 'automatic',
            'custom_data': {'maison_order_id': str(order.id), 'maison_user': str(self.user.public_id)}})])
        data = checkout_data(order)
        self.assertEqual(data, {'provider': 'paddle', 'environment': 'sandbox', 'client_token': 'test_fixturetoken', 'transaction_id': txn_id,
                                'amount': {'amount_minor': 399, 'currency': 'USD'}})
        self.assertTrue(data['client_token'].startswith('test_'))
        validate_schema(order_data(order), 'Order')
        self.assertEqual(BillingCustomer.objects.get(user=self.user).mode, 'sandbox')

    def test_gb_member_gets_gbp_offer(self):
        user = member('gb-member@example.test', 'GB')
        order = self.create(user, self.gb['month'])
        self.assertEqual((order.market, order.currency, order.total_minor), ('GB', 'GBP', 349))
        self.run_checkout(order)
        self.assertEqual(checkout_data(order)['amount'], {'amount_minor': 349, 'currency': 'GBP'})
        with self.assertRaises(DomainError) as error:
            self.create(self.user, self.gb['month'], 'US')  # A US resident cannot buy the GB offer.
        self.assertEqual(error.exception.code, 'region_unavailable')

    def test_price_mismatch_refuses_before_transaction(self):
        cases = {'amount': dict(amount='499'), 'currency': dict(currency_code='EUR'), 'interval': dict(interval='year'),
                 'tax_mode': dict(tax_mode='account_setting'), 'location': dict(tax_mode='location'), 'inactive': dict(status='archived'),
                 'frequency': dict(frequency=3)}
        seen = []
        for name, changes in cases.items():
            with self.subTest(name=name):
                order = self.create()
                def configure(paddle, changes=changes):
                    seen.append(paddle)
                    paddle.get_price.return_value = price_for('pass-us-month', **changes)
                    paddle.get_price.side_effect = None
                with self.assertRaises(DomainError) as error:
                    self.run_checkout(order, client=configure)
                self.assertEqual((error.exception.code, error.exception.status), ('provider_price_mismatch', 409))
                seen[-1].create_transaction.assert_not_called()
        # The year plan against Paddle's month price.
        order = self.create(offer=self.us['year'])
        with self.assertRaises(DomainError) as error:
            self.run_checkout(order, client=lambda p: setattr(p.get_price, 'side_effect', lambda _: price_for('pass-us-year', interval='month')))
        self.assertEqual(error.exception.code, 'provider_price_mismatch')
        # A price id not configured for this environment (a live price in sandbox) is refused before any Paddle call.
        order = self.create()
        with self.settings(PADDLE_PRICE_IDS={**PRICE_IDS, 'pass-us-month': 'pri_01fixtureliveprice00000000'}):
            with patch('billing.paddle.PaddleClient') as adapter:
                adapter.return_value.list_customers.return_value = []
                adapter.return_value.create_customer.return_value = {'id': CTM}
                with self.assertRaises(DomainError) as error:
                    checkout.process_checkout(OutboxJob.objects.get(dedupe_key=f'checkout:{order.id}'))
                adapter.return_value.get_price.assert_not_called()
                adapter.return_value.create_transaction.assert_not_called()
        self.assertEqual(error.exception.code, 'provider_price_mismatch')
        self.assertFalse(Order.objects.exclude(provider_order_id=None).exists())
        for job in OutboxJob.objects.filter(kind='checkout_reconcile'):
            self.assertFalse(job.payload.get('provider_create_attempted'))

    def test_customer_reused_not_duplicated(self):
        first = self.bought()
        self.assertEqual(BillingCustomer.objects.filter(user=self.user, provider='paddle').count(), 1)
        second = self.create()
        paddle = self.run_checkout(second)
        paddle.create_customer.assert_not_called()
        paddle.list_customers.assert_not_called()
        self.assertEqual(paddle.create_transaction.call_args.args[1], CTM)
        self.assertNotEqual(first.provider_order_id, second.provider_order_id)
        # A customer Paddle already holds for the email is reused, not created again.
        other = member('returning@example.test', 'US')
        order = self.create(other)
        ctm = 'ctm_01fixturereturning00000000'
        paddle = self.run_checkout(order, customers=[{'id': ctm, 'email': 'Returning@example.test', 'status': 'active'}])
        paddle.create_customer.assert_not_called()
        self.assertEqual(BillingCustomer.objects.get(user=other).provider_customer_id, ctm)

    def test_unknown_create_outcome_is_not_retried(self):
        order = self.create()
        unknown = DomainError('provider_outcome_unknown', 'Merchant outcome is unknown; reconciliation is pending.', 503)
        job = OutboxJob.objects.get(dedupe_key=f'checkout:{order.id}')
        with patch('billing.paddle.PaddleClient') as adapter:
            paddle = adapter.return_value
            paddle.get_price.return_value = price_for('pass-us-month')
            paddle.list_customers.return_value = []
            paddle.create_customer.return_value = {'id': CTM}
            paddle.create_transaction.side_effect = unknown
            with self.assertRaises(DomainError) as error:
                checkout.process_checkout(job)
            self.assertEqual(error.exception.code, 'provider_outcome_unknown')
            job.refresh_from_db()
            self.assertTrue(job.payload['provider_create_attempted'])
            with self.assertRaises(DomainError) as error:
                checkout.process_checkout(job)
            self.assertEqual(error.exception.code, 'awaiting_resolution')
            self.assertEqual(paddle.create_transaction.call_count, 1)
            paddle.list_transactions.assert_not_called()
        order.refresh_from_db()
        self.assertIsNone(order.provider_order_id)
        self.assertIsNone(checkout_data(order))  # No payment button; the order lapses at expires_at (F25).
        # Through the worker: the job blocks and is not retried.
        from core.jobs import run_due_jobs
        OutboxJob.objects.filter(pk=job.pk).update(status='pending', not_before=timezone.now())
        with patch('billing.paddle.PaddleClient') as adapter:
            run_due_jobs(limit=5)
            adapter.return_value.create_transaction.assert_not_called()
        job.refresh_from_db()
        self.assertEqual((job.status, job.error_code), ('blocked', 'awaiting_resolution'))

    def test_late_completion_after_unknown_create_goes_to_refund_review(self):
        """F25: an attempted-but-unknown create lapses at 30 minutes; if Paddle later completes that transaction, the money
        is recorded and goes to refund review, never to a grant."""
        from .paddle_lifecycle import apply_transaction
        order = self.create()
        job = OutboxJob.objects.get(dedupe_key=f'checkout:{order.id}')
        job.payload = {**job.payload, 'provider_create_attempted': True}; job.save(update_fields=['payload'])
        BillingCustomer.objects.create(user=self.user, provider='paddle', mode='sandbox', provider_customer_id=CTM)
        Order.objects.filter(pk=order.pk).update(expires_at=timezone.now() - timedelta(minutes=1))
        order.refresh_from_db()
        late = completed_txn(order, id=new_txn_id())
        result = apply_transaction(late, event_id=None, event_hash=None)
        order.refresh_from_db()
        self.assertEqual((result['fulfillment_status'], order.status, order.fulfillment_status), ('refund_pending', 'paid', 'refund_pending'))
        self.assertEqual(Payment.objects.get(order=order).provider_payment_id, late['id'])
        self.assertFalse(Entitlement.objects.filter(order=order).exists())
        self.assertIsNone(order.subscription_id)
        review = OutboxJob.objects.get(kind='refund_reconcile', payload__order_id=str(order.id))
        self.assertEqual(review.payload['reason'], 'late_capture')
        # Inside the 30 minutes the same unknown-identity completion is held for review.
        other = self.create()
        other_txn = completed_txn(other, id=new_txn_id())
        self.assertEqual(apply_transaction(other_txn, event_id=None, event_hash=None)['fulfillment_status'], 'review')

    def test_browser_verify_only_reconciles(self):
        """F23: the empty-body verify only queues the reconciliation; Paddle is read by the worker, which grants."""
        order = self.bought()
        token = self.client.get('/api/v1/session').json()['csrf_token']
        login = self.client.post('/api/v1/auth/login', json.dumps({'email': self.user.email, 'password': 'Local-Paddle-Test-Strong47',
            'password_purpose_consent': True, 'password_purpose_version': 'password-account-v1'}), content_type='application/json', HTTP_X_CSRFTOKEN=token)
        self.assertEqual(login.status_code, 200, login.content)
        token = self.client.get('/api/v1/session').json()['csrf_token']
        self.client.defaults['HTTP_X_CSRFTOKEN'] = token
        with patch('billing.paddle.PaddleClient') as adapter:
            response = self.client.post(f'/api/v1/commerce/orders/{order.id}/verify', b'', content_type='application/json')
            self.assertEqual(response.status_code, 200, response.content)
            adapter.assert_not_called()
        validate_schema(response.json(), 'Order')
        self.assertEqual(response.json()['fulfillment_status'], 'pending')
        job = OutboxJob.objects.get(dedupe_key=f'paddle-verify:{order.id}')
        self.assertEqual((job.kind, job.payload['order_id'], job.status), ('order_payment_reconcile', str(order.id), 'pending'))
        self.assertFalse(Entitlement.objects.filter(user=self.user).exists())
        # A second notice does not add a second poll.
        self.assertEqual(self.client.post(f'/api/v1/commerce/orders/{order.id}/verify', b'{}', content_type='application/json').status_code, 200)
        self.assertEqual(OutboxJob.objects.filter(kind='order_payment_reconcile').count(), 1)
        # Razorpay fields are not accepted for a Paddle order.
        response = self.client.post(f'/api/v1/commerce/orders/{order.id}/verify', {'razorpay_payment_id': 'pay_x'}, content_type='application/json')
        self.assertEqual(response.status_code, 422)
        from core.jobs import run_due_jobs
        # Worker, transaction not yet completed: no entitlement, the poll is rescheduled.
        with patch('billing.paddle.PaddleClient') as adapter:
            adapter.return_value.get_transaction.return_value = {**completed_txn(order), 'status': 'paid'}
            run_due_jobs(limit=5)
            adapter.return_value.get_transaction.assert_called_once_with(order.provider_order_id)
        job.refresh_from_db()
        self.assertEqual((job.status, job.error_code), ('pending', 'payment_pending'))
        self.assertFalse(Entitlement.objects.filter(user=self.user).exists())
        # Worker, completed: the grant appears.
        OutboxJob.objects.filter(pk=job.pk).update(not_before=timezone.now())
        with patch('billing.paddle.PaddleClient') as adapter:
            adapter.return_value.get_transaction.return_value = completed_txn(order)
            run_due_jobs(limit=5)
        job.refresh_from_db()
        order.refresh_from_db()
        self.assertEqual((job.status, order.fulfillment_status), ('done', 'granted'))
        self.assertEqual(Entitlement.objects.get(user=self.user).source, 'subscription_invoice')

    def test_paddle_disabled_or_free_access_refuses_checkout(self):
        with self.settings(PADDLE_ENABLED=False):
            with self.assertRaises(DomainError) as error:
                self.create()
            self.assertEqual(error.exception.code, 'provider_not_enabled')
        with self.settings(FREE_ACCESS_ENABLED=True):
            with self.assertRaises(DomainError) as error:
                self.create()
            self.assertEqual(error.exception.code, 'free_access_enabled')
        order = self.bought()
        with self.settings(PADDLE_ENABLED=False):
            self.assertIsNone(checkout_data(order))
        with self.settings(FREE_ACCESS_ENABLED=True):
            self.assertIsNone(checkout_data(order))

    def test_offers_list_paddle_pass_as_auto_renewing(self):
        from .checkout import offer_data
        data = offer_data(self.us['month'])
        validate_schema(data, 'Offer')
        self.assertEqual((data['kind'], data['auto_renews']), ('pass_subscription', True))
