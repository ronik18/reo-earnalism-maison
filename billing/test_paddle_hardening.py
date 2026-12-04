"""Paddle US/GB hardening (PR 3): the webhook, worker, concurrency, refund, dunning, tax-display and startup rules.

Paddle is the merchant of record for US/USD and GB/GBP only. Every test runs against synthetic fixtures with
`billing.paddle.PaddleClient` patched or `provider_http` forbidden: nothing here reaches a provider.
Several tests pin behaviour that already existed (named `test_*` plainly); the ones that exposed a real gap say so.
"""
import hashlib
import hmac
import json
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier
from types import SimpleNamespace
from unittest.mock import patch

from django.core.exceptions import ImproperlyConfigured
from django.db import IntegrityError, connections, transaction
from django.test import SimpleTestCase, TestCase, TransactionTestCase, override_settings
from django.utils import timezone

from config.payments import validate_paddle, validate_qualifiers
from core.api import DomainError
from core.jobs import run_due_jobs
from core.models import OutboxJob
from library.services import has_active_pass
from . import paddle, paddle_checkout, provider_http
from .markets import MARKETS, PADDLE_PASS_CODES
from .models import Entitlement, Invoice, Order, Payment, PaymentEvent, Refund
from .paddle_lifecycle import apply_subscription, apply_transaction, reconcile_order
from .paddle_webhooks import receive_event
from .refunds import apply_adjustment, apply_refund_adjustment
from .services import approve_refund, request_refund
from .subscription_models import Subscription
from .test_paddle_cancel_refund import adjustment, adjustment_event
from .test_paddle_checkout import PADDLE_SANDBOX, PRICE_IDS, PaddleFixtures, completed_txn, fixture, member, new_txn_id, price_for
from .test_paddle_lifecycle import SUB, event_id, sub_record

SECRET = PADDLE_SANDBOX['PADDLE_WEBHOOK_SECRETS'][0]
OLD_SECRET = 'pdl_ntfset_fixture_previous'


def sign(raw, ts, secret=SECRET):
    return hmac.new(secret.encode(), f'{ts}:'.encode() + raw, hashlib.sha256).hexdigest()


def event_body(kind, resource_id, evt=None, **extra):
    """A Paddle notification body. `data` carries only the id the intake keeps, plus a lying money fact the worker must ignore."""
    return {'event_id': evt or event_id(), 'event_type': kind, 'occurred_at': timezone.now().isoformat(),
            'notification_id': 'ntf_' + uuid.uuid4().hex[:26], 'data': {'id': resource_id, **extra}}


def encode(body):
    return json.dumps(body, separators=(',', ':')).encode()


def run_in_threads(functions):
    """Run `functions` at the same instant on separate database connections; returns [('ok', value) | ('err', exception)]."""
    barrier = Barrier(len(functions))

    def wrap(function):
        def run():
            try:
                barrier.wait(15)
                return ('ok', function())
            except Exception as error:  # noqa: BLE001 - reported to the test, never swallowed
                return ('err', error)
            finally:
                connections.close_all()
        return run
    with ThreadPoolExecutor(len(functions)) as pool:
        return [future.result() for future in [pool.submit(wrap(function)) for function in functions]]


@override_settings(**PADDLE_SANDBOX)
class WebhookViewHardeningTests(PaddleFixtures, TestCase):
    """HTTP-level intake rules (spec 4.4): authenticate the raw body first, and the webhook is only a trigger."""

    def post(self, raw, ts=None, secret=SECRET, header=None):
        ts = int(time.time()) if ts is None else ts
        header = header if header is not None else f'ts={ts};h1={sign(raw, ts, secret)}'
        return self.client.post('/api/v1/webhooks/paddle', raw, content_type='application/json', HTTP_PADDLE_SIGNATURE=header)

    def nothing_stored(self):
        self.assertFalse(PaymentEvent.objects.exists())
        self.assertFalse(OutboxJob.objects.filter(kind='payment_event_reconcile').exists())
        self.assertFalse(Payment.objects.exists())
        self.assertFalse(Entitlement.objects.exists())

    def test_missing_and_malformed_signature_header_never_reach_the_parser(self):
        raw = encode(event_body('transaction.completed', new_txn_id()))
        now = int(time.time())
        for header in (None, '', 'h1=' + 'a' * 64, f'ts={now}', f'ts={now};h1=nothex', f'ts=x;h1={sign(raw, now)}'):
            with self.subTest(header=header):
                if header is None:
                    response = self.client.post('/api/v1/webhooks/paddle', raw, content_type='application/json')
                else:
                    response = self.post(raw, header=header)
                self.assertEqual(response.status_code, 400)
        self.nothing_stored()

    def test_stale_and_future_timestamps_are_refused_even_when_correctly_signed(self):
        raw = encode(event_body('transaction.completed', new_txn_id()))
        for skew in (-301, 301, -86400):
            with self.subTest(skew=skew):
                response = self.post(raw, ts=int(time.time()) + skew)
                self.assertEqual((response.status_code, response.json()['code']), (400, 'webhook_timestamp_out_of_range'))
        self.assertEqual(self.post(raw, ts=int(time.time()) - 290).status_code, 200)  # inside the 300 s window

    def test_rotated_secret_accepts_current_and_previous_only(self):
        with self.settings(PADDLE_WEBHOOK_SECRETS=(SECRET, OLD_SECRET)):
            self.assertEqual(self.post(encode(event_body('transaction.completed', new_txn_id())), secret=OLD_SECRET).status_code, 200)
            self.assertEqual(self.post(encode(event_body('transaction.completed', new_txn_id())), secret=SECRET).status_code, 200)
            response = self.post(encode(event_body('transaction.completed', new_txn_id())), secret='pdl_ntfset_retired')
            self.assertEqual((response.status_code, response.json()['code']), (400, 'invalid_webhook_signature'))
        # After the rotation window closes only the new secret is configured: the old one stops working.
        raw = encode(event_body('transaction.completed', new_txn_id()))
        self.assertEqual(self.post(raw, secret=OLD_SECRET).json()['code'], 'invalid_webhook_signature')
        self.assertEqual(PaymentEvent.objects.count(), 2)

    def test_body_size_is_bounded_before_anything_is_stored(self):
        padding = 'x' * (1048576 + 1)
        raw = encode({**event_body('transaction.completed', new_txn_id()), 'padding': padding})
        # Correctly signed but over the bound: refused before parsing (Django's own 1 MiB request bound or ours), never stored.
        self.assertEqual(self.post(raw).status_code, 400)
        huge = b'{"padding":"' + b'x' * (3 * 1024 * 1024) + b'"}'  # over Django's own in-memory request bound too
        self.assertEqual(self.post(huge).status_code, 400)
        self.nothing_stored()
        # At the bound (valid JSON, 1 MiB exactly) the body is accepted for parsing.
        body = event_body('transaction.completed', new_txn_id())
        body['padding'] = ''
        slack = 1048576 - len(encode(body))
        body['padding'] = 'x' * slack
        self.assertEqual(len(encode(body)), 1048576)
        self.assertEqual(self.post(encode(body)).status_code, 200)

    def test_replay_of_a_processed_event_grants_nothing_twice(self):
        order = self.bought()
        evt = event_id()
        body = event_body('transaction.completed', order.provider_order_id, evt=evt, status='completed', details={'totals': {'total': '1'}})
        self.assertEqual(self.post(encode(body)).json(), {'received': True, 'duplicate': False})
        with patch('billing.paddle.PaddleClient') as adapter:
            adapter.return_value.get_transaction.return_value = completed_txn(order)
            run_due_jobs(limit=10)
            # The worker read the record from Paddle's API by id; the webhook's own (false) money facts were never used.
            adapter.return_value.get_transaction.assert_called_once_with(order.provider_order_id)
        payment = Payment.objects.get(order=order)
        self.assertEqual((payment.amount_minor, payment.status), (432, 'captured'))
        self.assertEqual(Entitlement.objects.filter(user=self.user).count(), 1)
        replay = {**body, 'notification_id': 'ntf_' + uuid.uuid4().hex[:26]}  # Paddle's replay: new notification, same event
        response = self.post(encode(replay))
        self.assertEqual((response.status_code, response.json()), (200, {'received': True, 'duplicate': True}))
        with patch('billing.paddle.PaddleClient') as adapter:
            run_due_jobs(limit=10)
            adapter.return_value.get_transaction.assert_not_called()
        self.assertEqual((Payment.objects.count(), Entitlement.objects.filter(user=self.user).count(), Subscription.objects.count()), (1, 1, 1))
        self.assertEqual(PaymentEvent.objects.filter(provider_event_id=evt).count(), 1)
        self.assertEqual(PaymentEvent.objects.get(provider_event_id=evt).status, 'applied')

    def test_same_event_id_with_different_content_is_409_and_changes_nothing(self):
        order = self.bought()
        evt = event_id()
        body = event_body('transaction.completed', order.provider_order_id, evt=evt)
        self.assertEqual(self.post(encode(body)).status_code, 200)
        tampered = {**body, 'data': {'id': new_txn_id()}}  # points the same event at another transaction
        response = self.post(encode(tampered))
        self.assertEqual((response.status_code, response.json()['code']), (409, 'event_payload_mismatch'))
        self.assertEqual(OutboxJob.objects.get(kind='payment_event_reconcile').payload['resource_id'], order.provider_order_id)

    def test_unsupported_events_are_recorded_and_never_run(self):
        for kind in ('customer.updated', 'transaction.created', 'payment_method.saved', 'subscription.imported'):
            with self.subTest(kind=kind):
                self.assertEqual(self.post(encode(event_body(kind, 'ctm_01fixturemember00000000000'))).status_code, 200)
        self.assertEqual(PaymentEvent.objects.count(), 4)
        self.assertEqual(set(OutboxJob.objects.filter(kind='payment_event_reconcile').values_list('status', 'error_code')),
                         {('blocked', 'event_not_supported')})
        with patch('billing.paddle.PaddleClient') as adapter:
            run_due_jobs(limit=10)
            self.assertFalse(adapter.return_value.method_calls)  # not even a read
        self.assertFalse(Payment.objects.exists())
        self.assertFalse(Entitlement.objects.exists())

    def test_out_of_order_subscription_events_converge_on_the_providers_current_record(self):
        """The webhook is a trigger: whichever job runs last, the effect is the API's current state, never the body's."""
        order = self.bought()
        self.pay(order, completed_txn(order))
        sub = Subscription.objects.get(user=self.user)
        newest = event_body('subscription.canceled', SUB)
        stale = event_body('subscription.updated', SUB)
        for body in (newest, stale):  # received newest first
            self.assertEqual(self.post(encode(body)).status_code, 200)
        jobs = {job.payload['event_type']: job for job in OutboxJob.objects.filter(kind='payment_event_reconcile')}
        OutboxJob.objects.filter(pk=jobs['subscription.canceled'].pk).update(not_before=timezone.now() + timedelta(hours=1))
        canceled = sub_record(sub, 'canceled', scheduled_change=None, canceled_at=timezone.now().isoformat())
        with patch('billing.paddle.PaddleClient') as adapter:
            adapter.return_value.get_subscription.return_value = canceled
            run_due_jobs(limit=10)  # the stale `updated` runs first and already reads the canceled record
            OutboxJob.objects.filter(pk=jobs['subscription.canceled'].pk).update(not_before=timezone.now())
            run_due_jobs(limit=10)
        sub.refresh_from_db()
        self.assertEqual((sub.status, sub.provider_status), ('cancelled', 'canceled'))
        entitlement = Entitlement.objects.get(user=self.user)
        self.assertIsNone(entitlement.revoked_at)  # the earned period survives cancellation

    def test_chargeback_that_arrives_before_its_transaction_is_applied_still_revokes(self):
        """Real gap (fixed): an adjustment receipt blocked as `awaiting_resolution` because Maison had not yet recorded
        its transaction was never made due again, so a chargeback that overtook `transaction.completed` was lost."""
        order = self.bought()
        txn_id = order.provider_order_id
        chargeback = adjustment(SimpleNamespace(provider_payment_id=txn_id), 'approved', action='chargeback')
        self.assertEqual(self.post(encode(event_body('adjustment.created', chargeback['id']))).status_code, 200)
        with patch('billing.paddle.PaddleClient') as adapter:
            adapter.return_value.get_adjustment.return_value = chargeback
            run_due_jobs(limit=10)
        waiting = OutboxJob.objects.get(kind='payment_event_reconcile', payload__resource_id=chargeback['id'])
        self.assertEqual((waiting.status, waiting.error_code), ('blocked', 'awaiting_resolution'))
        self.assertEqual(self.post(encode(event_body('transaction.completed', txn_id))).status_code, 200)
        with patch('billing.paddle.PaddleClient') as adapter:
            adapter.return_value.get_transaction.return_value = completed_txn(order)
            adapter.return_value.get_adjustment.return_value = chargeback
            adapter.return_value.get_subscription.return_value = sub_record(SUB)
            adapter.return_value.cancel_subscription.return_value = sub_record(SUB, 'canceled', scheduled_change=None)
            for _ in range(3):
                run_due_jobs(limit=10)
        waiting.refresh_from_db()
        self.assertEqual(waiting.status, 'done')
        self.assertIsNotNone(Entitlement.objects.get(user=self.user).revoked_at)
        order.refresh_from_db()
        self.assertEqual(order.fulfillment_status, 'review')
        self.assertFalse(has_active_pass(self.user))


@override_settings(**PADDLE_SANDBOX)
class DunningAndCancelTests(PaddleFixtures, TestCase):
    """Access is earned through `valid_until`; a provider status never shortens or extends it (spec 4.5, D9)."""

    def paid(self):
        order = self.bought()
        self.pay(order, completed_txn(order))
        return order, Subscription.objects.get(user=self.user), Entitlement.objects.get(user=self.user)

    def test_past_due_keeps_access_to_valid_until_with_no_early_cut_and_no_extension(self):
        order, sub, entitlement = self.paid()
        end = entitlement.valid_until
        # Paddle moves the renewal date forward while it retries the card: that must not extend access.
        record = sub_record(sub, 'past_due', end, end + timedelta(days=30))
        apply_subscription(record)
        sub.refresh_from_db()
        self.assertEqual((sub.status, sub.paid_through), ('past_due', end))
        self.assertTrue(has_active_pass(self.user, at=end - timedelta(seconds=1)))   # no early cut
        self.assertFalse(has_active_pass(self.user, at=end + timedelta(seconds=1)))  # no extension
        self.assertEqual(Entitlement.objects.filter(user=self.user).count(), 1)
        entitlement.refresh_from_db()
        self.assertEqual((entitlement.valid_until, entitlement.revoked_at), (end, None))

    def test_payment_failed_event_has_no_effect_on_access(self):
        order, sub, entitlement = self.paid()
        failed = completed_txn(order, id=new_txn_id(), origin='subscription_recurring', status='past_due')
        result = apply_transaction(failed, event_id=None, event_hash=None)
        self.assertFalse(result['applied'])
        self.assertEqual(Payment.objects.filter(order__user=self.user).count(), 1)
        entitlement.refresh_from_db()
        self.assertEqual(entitlement.valid_until, sub.paid_through)

    def test_recovered_renewal_after_past_due_grants_exactly_one_new_period(self):
        order, sub, entitlement = self.paid()
        apply_subscription(sub_record(sub, 'past_due'))
        renewal = completed_txn(order, id=new_txn_id(), origin='subscription_recurring', start=entitlement.valid_until, days=30)
        for _ in range(2):
            apply_transaction(renewal, event_id=None, event_hash=None)
        sub.refresh_from_db()
        self.assertEqual(Entitlement.objects.filter(user=self.user).count(), 2)
        self.assertEqual((sub.status, sub.paid_through), ('active', entitlement.valid_until + timedelta(days=30)))

    def test_cancel_at_period_end_keeps_the_paid_period_and_then_stops_renewing(self):
        order, sub, entitlement = self.paid()
        scheduled = sub_record(sub, 'active', scheduled_change={'action': 'cancel', 'effective_at': entitlement.valid_until.isoformat(),
                                                                'resume_at': None})
        apply_subscription(scheduled)
        sub.refresh_from_db()
        self.assertTrue(sub.cancel_at_period_end)
        self.assertEqual(sub.status, 'active')
        self.assertTrue(has_active_pass(self.user, at=entitlement.valid_until - timedelta(seconds=1)))
        apply_subscription(sub_record(sub, 'canceled', scheduled_change=None, canceled_at=timezone.now().isoformat()))
        sub.refresh_from_db()
        self.assertEqual((sub.status, sub.next_charge_at), ('cancelled', None))
        self.assertTrue(has_active_pass(self.user, at=entitlement.valid_until - timedelta(seconds=1)))
        self.assertFalse(has_active_pass(self.user, at=entitlement.valid_until + timedelta(seconds=1)))
        # A renewal Paddle charges after the cancellation is recorded for refund review and grants nothing.
        late = completed_txn(order, id=new_txn_id(), origin='subscription_recurring', start=entitlement.valid_until, days=30)
        apply_transaction(late, event_id=None, event_hash=None)
        cycle = Order.objects.get(kind='renewal')
        self.assertEqual(cycle.fulfillment_status, 'review')
        self.assertFalse(Entitlement.objects.filter(order=cycle).exists())

    def test_cancel_request_is_two_step_and_never_calls_paddle_in_the_request(self):
        from . import subscriptions as svc
        from django.test import RequestFactory
        order, sub, _ = self.paid()
        request = RequestFactory().post('/', data='{"at_period_end": true}', content_type='application/json',
                                        HTTP_IF_MATCH=f'"v{sub.version}"', HTTP_IDEMPOTENCY_KEY=str(uuid.uuid4()))
        request.user = self.user
        request.territory = 'US'
        request.session = {}  # not freshly authenticated: the second click's password check is still required
        with patch('billing.paddle.PaddleClient') as adapter:
            response = svc.cancel(request, sub.pk)
        self.assertEqual(response.status_code, 403)
        self.assertEqual(json.loads(response.content)['code'], 'reauthentication_required')
        adapter.assert_not_called()
        self.assertFalse(OutboxJob.objects.filter(dedupe_key=f'subscription.cancel:{sub.pk}').exists())
        sub.refresh_from_db()
        self.assertFalse(sub.cancel_at_period_end)


@override_settings(**PADDLE_SANDBOX)
class RefundAndTotalsTests(PaddleFixtures, TestCase):
    def paid(self, user, offer):
        order = self.bought(user, offer)
        self.pay(order, completed_txn(order, subscription_id='sub_' + uuid.uuid4().hex[:26]))
        return order, Payment.objects.get(order=order)

    def refund(self, order, payment, user):
        _, body = request_refund(user, order.pk, uuid.uuid4(), 'other', 'Please refund')
        refund = Refund.objects.get(pk=body['refund_id'])
        approve_refund(self.staff, refund.pk, payment.amount_minor, refund.version, uuid.uuid4())
        refund.refresh_from_db()
        return refund

    def test_gross_equals_tax_plus_fee_plus_earnings_for_us_and_gb_and_in_the_database(self):
        gb_user = member('gb-hardening@example.test', 'GB')
        for user, offer in ((self.user, self.us['month']), (gb_user, self.gb['month'])):
            with self.subTest(market=offer.market):
                order, payment = self.paid(user, offer)
                self.assertEqual(payment.amount_minor, payment.tax_minor + payment.fee_minor + payment.earnings_minor)
                self.assertEqual(payment.currency, offer.currency)
                self.assertFalse(Invoice.objects.filter(order=order).exists())  # Paddle's invoice is the customer's document
                with self.assertRaises(IntegrityError), transaction.atomic():
                    Payment.objects.filter(pk=payment.pk).update(earnings_minor=payment.earnings_minor + 1)
        self.assertFalse(Invoice.objects.exists())

    def test_full_refund_revokes_access_for_gb_too(self):
        user = member('gb-refund@example.test', 'GB')
        order, payment = self.paid(user, self.gb['month'])
        refund = self.refund(order, payment, user)
        record = adjustment(payment, 'approved', refund=refund, totals={'subtotal': '291', 'tax': '58', 'total': '349', 'fee': '40',
                                                                          'earnings': '251', 'currency_code': 'GBP'},
                            payout_totals={'subtotal': '291', 'tax': '58', 'total': '349', 'fee': '40', 'earnings': '251', 'currency_code': 'GBP'})
        self.assertEqual(apply_refund_adjustment(refund.pk, record)['status'], 'processed')
        refund.refresh_from_db(); payment.refresh_from_db()
        self.assertEqual((payment.status, refund.status, refund.payout_currency, refund.payout_earnings_minor, refund.share_estimated),
                         ('refunded', 'processed', 'GBP', 251, False))
        self.assertIsNotNone(Entitlement.objects.get(order=order).revoked_at)
        self.assertFalse(has_active_pass(user))

    def test_refund_adjustment_for_another_amount_or_currency_never_applies(self):
        order, payment = self.paid(self.user, self.us['month'])
        refund = self.refund(order, payment, self.user)
        for changes in ({'totals': {'total': '1', 'currency_code': 'USD'}}, {'totals': {'total': '432', 'currency_code': 'GBP'}},
                        {'type': 'partial'}, {'transaction_id': new_txn_id()}):
            with self.subTest(changes=changes), self.assertRaises(DomainError) as error:
                apply_refund_adjustment(refund.pk, adjustment(payment, 'approved', refund=refund, **changes))
            self.assertEqual(error.exception.code, 'awaiting_resolution')
        payment.refresh_from_db()
        self.assertEqual(payment.status, 'captured')
        self.assertIsNone(Entitlement.objects.get(order=order).revoked_at)

    def test_chargeback_on_gb_payment_revokes_and_marks_review(self):
        user = member('gb-chargeback@example.test', 'GB')
        order, payment = self.paid(user, self.gb['month'])
        with patch('billing.paddle.PaddleClient') as adapter:
            adapter.return_value.cancel_subscription.return_value = {}
            apply_adjustment(adjustment(payment, 'approved', action='chargeback'))
        order.refresh_from_db()
        self.assertEqual(order.fulfillment_status, 'review')
        self.assertFalse(has_active_pass(user))
        self.assertTrue(Subscription.objects.get(user=user).disputed_at)


@override_settings(**PADDLE_SANDBOX)
class TaxModeTests(PaddleFixtures, TestCase):
    """US prices are tax-exclusive ("plus applicable sales tax"), GB prices VAT-inclusive; the display equals Paddle's mode."""

    def test_required_tax_mode_is_exactly_external_for_us_and_internal_for_gb(self):
        self.assertEqual(paddle.REQUIRED_TAX_MODE, {'US': 'external', 'GB': 'internal'})
        self.assertEqual({m for m, (provider, _) in MARKETS.items() if provider == 'paddle'}, set(paddle.REQUIRED_TAX_MODE))

    def test_buyer_text_names_the_mode_paddle_will_apply(self):
        from web.views import _offer_card_terms
        terms = _offer_card_terms()
        self.assertIn('plus applicable sales tax', terms['USD']['tax'].lower())
        self.assertNotIn('included', terms['USD']['tax'].lower())
        self.assertIn('vat included', terms['GBP']['tax'].lower())
        self.assertNotIn('plus', terms['GBP']['tax'].lower())
        exclusive = {m for m, mode in paddle.REQUIRED_TAX_MODE.items() if mode == 'external'}
        self.assertEqual(exclusive, {'US'})  # the only market whose text adds tax on top

    def test_every_other_provider_tax_mode_is_refused_with_provider_price_mismatch(self):
        for market, offers in (('US', self.us), ('GB', self.gb)):
            offer = offers['month']
            plan = offer.billingplan
            for mode in paddle.TAX_MODES:
                with self.subTest(market=market, mode=mode):
                    client = SimpleNamespace(get_price=lambda price_id, mode=mode: price_for(offer.code, tax_mode=mode))
                    if mode == paddle.REQUIRED_TAX_MODE[market]:
                        paddle_checkout.verify_price(client, plan, offer)
                    else:
                        with self.assertRaises(DomainError) as error:
                            paddle_checkout.verify_price(client, plan, offer)
                        self.assertEqual((error.exception.code, error.exception.status), ('provider_price_mismatch', 409))

    def test_a_price_whose_mode_changed_blocks_checkout_before_any_transaction(self):
        order = self.create()
        job = OutboxJob.objects.get(dedupe_key=f'checkout:{order.id}')
        with patch('billing.paddle.PaddleClient') as adapter:
            adapter.return_value.get_price.side_effect = lambda price_id: price_for('pass-us-month', tax_mode='internal')
            adapter.return_value.list_customers.return_value = []
            adapter.return_value.create_customer.return_value = {'id': 'ctm_01fixturemember00000000000', 'status': 'active'}
            with self.assertRaises(DomainError) as error:
                paddle_checkout.prepare_transaction(job)
            adapter.return_value.create_transaction.assert_not_called()
        self.assertEqual(error.exception.code, 'provider_price_mismatch')

    def test_a_paid_total_that_contradicts_the_mode_is_never_granted(self):
        """US: subtotal must equal the price and tax is added on top. GB: the total must equal the price."""
        order = self.bought()
        self.pay(order, completed_txn(order, subtotal='499'))
        order.refresh_from_db()
        self.assertEqual(order.fulfillment_status, 'review')
        self.assertFalse(Entitlement.objects.filter(user=self.user).exists())
        gb_user = member('gb-mode@example.test', 'GB')
        gb_order = self.bought(gb_user, self.gb['month'])
        txn = completed_txn(gb_order)  # a tax-exclusive charge (price 349 + 70 tax) where GB prices are tax-inclusive
        txn['details']['totals'].update(total='419', subtotal='349', tax='70', fee='40', earnings='309', grand_total='419')
        txn['details']['payout_totals'].update(total='419', subtotal='349', tax='70', fee='40', earnings='309')
        self.pay(gb_order, txn)
        gb_order.refresh_from_db()
        self.assertEqual(gb_order.fulfillment_status, 'review')
        self.assertFalse(Entitlement.objects.filter(user=gb_user).exists())
        self.assertIn('amount', OutboxJob.objects.get(kind='refund_reconcile', payload__order_id=str(gb_order.id)).payload['reason'])


@override_settings(**PADDLE_SANDBOX)
class PaddleConcurrencyTests(PaddleFixtures, TransactionTestCase):
    """Real PostgreSQL, real threads (spec 4.5, 4.6): the same provider fact applied at once changes the books once."""

    def test_webhook_job_and_verify_poll_grant_once(self):
        order = self.bought()
        txn = completed_txn(order)
        receive_event(event_body('transaction.completed', order.provider_order_id, evt='evt_' + 'a' * 26), 'a' * 64)
        job = OutboxJob.objects.get(kind='payment_event_reconcile')
        from .paddle_lifecycle import process_event
        with patch('billing.paddle.PaddleClient') as adapter:
            adapter.return_value.get_transaction.return_value = txn
            results = run_in_threads([lambda: process_event(job), lambda: reconcile_order(Order.objects.get(pk=order.pk)),
                                      lambda: reconcile_order(Order.objects.get(pk=order.pk))])
        self.assertEqual([r for r in results if r[0] == 'err'], [])
        self.assertEqual(Payment.objects.filter(order=order).count(), 1)
        self.assertEqual(Entitlement.objects.filter(user=self.user).count(), 1)
        self.assertEqual(Subscription.objects.filter(user=self.user).count(), 1)
        self.assertEqual(PaymentEvent.objects.get().status, 'applied')

    def test_same_event_delivered_twice_at_once_is_one_receipt_and_one_job(self):
        body = event_body('transaction.completed', new_txn_id(), evt='evt_' + 'b' * 26)
        results = run_in_threads([lambda: receive_event(dict(body), 'a' * 64)] * 4)
        self.assertEqual([r for r in results if r[0] == 'err'], [])
        self.assertEqual(sorted(r[1]['duplicate'] for r in results), [False, True, True, True])
        self.assertEqual((PaymentEvent.objects.count(), OutboxJob.objects.filter(kind='payment_event_reconcile').count()), (1, 1))

    def test_same_event_id_with_different_content_at_once_is_one_receipt_and_409(self):
        one = event_body('transaction.completed', new_txn_id(), evt='evt_' + 'c' * 26)
        two = {**one, 'data': {'id': new_txn_id()}}
        results = run_in_threads([lambda: receive_event(dict(one), 'a' * 64), lambda: receive_event(dict(two), 'b' * 64)])
        self.assertEqual(PaymentEvent.objects.count(), 1)
        self.assertEqual(sorted(r[0] for r in results), ['err', 'ok'])
        error = next(r[1] for r in results if r[0] == 'err')
        self.assertEqual((error.code, error.status), ('event_payload_mismatch', 409))

    def test_concurrent_refund_adjustment_applies_once(self):
        order = self.bought()
        self.pay(order, completed_txn(order))
        payment = Payment.objects.get(order=order)
        _, body = request_refund(self.user, order.pk, uuid.uuid4(), 'other', 'Please refund')
        refund = Refund.objects.get(pk=body['refund_id'])
        approve_refund(self.staff, refund.pk, payment.amount_minor, refund.version, uuid.uuid4())
        record = adjustment(payment, 'approved', refund=refund)
        results = run_in_threads([lambda: apply_refund_adjustment(refund.pk, record)] * 3)
        self.assertEqual([r for r in results if r[0] == 'err'], [])
        refund.refresh_from_db(); payment.refresh_from_db()
        self.assertEqual((refund.status, refund.provider_refund_id, payment.status), ('processed', record['id'], 'refunded'))
        self.assertEqual(Entitlement.objects.filter(order=order, revoked_at__isnull=False).count(), 1)
        self.assertEqual(OutboxJob.objects.filter(dedupe_key__startswith='subscription.cancel:', dedupe_key__endswith=str(order.subscription_id)).count(), 1)
        self.assertEqual(Refund.objects.filter(payment=payment).count(), 1)

    def test_concurrent_staff_approval_of_one_refund_queues_one_submission(self):
        order = self.bought()
        self.pay(order, completed_txn(order))
        payment = Payment.objects.get(order=order)
        _, body = request_refund(self.user, order.pk, uuid.uuid4(), 'other', 'Please refund')
        refund = Refund.objects.get(pk=body['refund_id'])
        results = run_in_threads([lambda: approve_refund(self.staff, refund.pk, payment.amount_minor, refund.version, uuid.uuid4())
                                  for _ in range(3)])
        self.assertEqual(sum(1 for r in results if r[0] == 'ok'), 1)
        for kind, error in results:
            if kind == 'err':
                self.assertIsInstance(error, DomainError)
                self.assertIn(error.status, (409, 412, 428))
        self.assertEqual(OutboxJob.objects.filter(dedupe_key=f'refund-submit:{refund.pk}').count(), 1)

    def test_provider_ids_are_unique_in_the_database(self):
        order = self.bought()
        self.pay(order, completed_txn(order))
        payment = Payment.objects.get(order=order)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Payment.objects.create(order=order, provider='paddle', provider_payment_id=payment.provider_payment_id, amount_minor=432,
                                   currency='USD', tax_minor=33, fee_minor=55, earnings_minor=344, payout_currency='USD',
                                   payout_earnings_minor=344, billing_country='US', verification_source='paddle_api_sandbox',
                                   evidence_sha256='a' * 64, captured_at=timezone.now())
        PaymentEvent.objects.create(provider='paddle', provider_event_id='evt_' + 'd' * 26, body_sha256='a' * 64, event_type='x')
        with self.assertRaises(IntegrityError), transaction.atomic():
            PaymentEvent.objects.create(provider='paddle', provider_event_id='evt_' + 'd' * 26, body_sha256='b' * 64, event_type='x')
        with self.assertRaises(IntegrityError), transaction.atomic():
            Entitlement.objects.create(user=self.user, source='subscription_invoice', scope='platform', order=order,
                                       grant_key=f'paddle-txn:{payment.provider_payment_id}', formats=['reader'],
                                       valid_from=timezone.now(), valid_until=timezone.now() + timedelta(days=1))


class _NoNetwork:
    """Any provider call made while this is installed fails the test."""

    def __enter__(self):
        self.patch = patch.object(provider_http, 'request_json', side_effect=AssertionError('a provider call was attempted'))
        self.mock = self.patch.start()
        return self

    def __exit__(self, *exc):
        self.patch.stop()


class ProductionSafetyTests(SimpleTestCase):
    """Startup and request-time refusals (spec 4.1, 7): nothing reaches Paddle and nothing is granted from a stub."""

    KEYS = dict(enabled=True, api_key='pdl_sdbx_apikey_x', client_token='test_x', secrets=('s',),
                price_ids={code: 'pri_' + 'a' * 26 for codes in PADDLE_PASS_CODES.values() for code in codes}, live_approved=False,
                required_codes=[code for codes in PADDLE_PASS_CODES.values() for code in codes])

    def validate(self, env='sandbox', **changes):
        return validate_paddle(**{**self.KEYS, **changes}, env=env)

    def test_live_without_approval_refuses_even_when_disabled_or_fully_keyed(self):
        for enabled in (True, False):
            with self.subTest(enabled=enabled), self.assertRaises(ImproperlyConfigured):
                self.validate('live', enabled=enabled, api_key='pdl_live_apikey_x', client_token='live_x')
        self.validate('live', api_key='pdl_live_apikey_x', client_token='live_x', live_approved=True)  # approved: accepted

    def test_key_prefix_must_match_the_environment_both_ways(self):
        with self.assertRaises(ImproperlyConfigured):
            self.validate('live', api_key='pdl_sdbx_apikey_x', client_token='live_x', live_approved=True)
        with self.assertRaises(ImproperlyConfigured):
            self.validate('sandbox', api_key='pdl_live_apikey_x')
        with self.assertRaises(ImproperlyConfigured):
            self.validate('sandbox', client_token='live_x')
        with self.assertRaises(ImproperlyConfigured):
            self.validate('sandbox', api_key='legacy-unprefixed-key')

    def test_a_price_id_is_required_for_every_enabled_market_code(self):
        for code in self.KEYS['required_codes']:
            with self.subTest(code=code), self.assertRaises(ImproperlyConfigured):
                self.validate(price_ids={k: v for k, v in self.KEYS['price_ids'].items() if k != code})
        with self.assertRaises(ImproperlyConfigured):
            self.validate(price_ids={**self.KEYS['price_ids'], 'pass-gb-year': 'price_not_a_paddle_id'})
        self.validate(required_codes=[])  # no enabled Paddle market: no price id is demanded

    def test_paddle_is_listed_for_us_and_gb_only(self):
        self.assertEqual({market for market, (provider, _) in MARKETS.items() if provider == 'paddle'}, {'US', 'GB'})
        self.assertEqual(set(PADDLE_PASS_CODES), {'US', 'GB'})
        self.assertEqual({spec['market'] for code, spec in __import__('billing.market_pass', fromlist=['SPECS']).SPECS.items()}, {'US', 'GB'})

    def test_sandbox_qualifiers_are_refused_whenever_any_provider_is_live(self):
        self.assertEqual(validate_qualifiers('a@example.test', 'sandbox', 'test'), frozenset({'a@example.test'}))
        for paddle_env, razorpay_mode in (('live', 'test'), ('sandbox', 'live'), ('live', 'live')):
            with self.subTest(paddle_env=paddle_env, razorpay_mode=razorpay_mode), self.assertRaises(ImproperlyConfigured):
                validate_qualifiers('a@example.test', paddle_env, razorpay_mode)
        self.assertEqual(validate_qualifiers('', 'live', 'live'), frozenset())

    def test_request_time_configuration_refuses_like_startup_and_calls_nothing(self):
        base = dict(PADDLE_SANDBOX, PADDLE_LIVE_APPROVED=False)
        cases = [dict(PADDLE_ENV='live', PADDLE_API_KEY='pdl_live_apikey_x', PADDLE_CLIENT_TOKEN='live_x'),  # live, not approved
                 dict(PADDLE_ENV='live', PADDLE_LIVE_APPROVED=True),  # live env with sandbox keys
                 dict(PADDLE_API_KEY='pdl_live_apikey_x'), dict(PADDLE_CLIENT_TOKEN='live_x'), dict(PADDLE_CLIENT_TOKEN='test_'),
                 dict(PADDLE_ENV='production'), dict(PADDLE_ENABLED=False)]
        with _NoNetwork() as network:
            for changes in cases:
                with self.subTest(changes=changes), self.settings(**{**base, **changes}), self.assertRaises(DomainError) as error:
                    paddle.PaddleClient()
                self.assertEqual((error.exception.code, error.exception.status), ('provider_not_enabled', 503))
            network.mock.assert_not_called()

    def test_paddle_modules_never_import_the_test_bypass_modules(self):
        import re
        from pathlib import Path
        root = Path(__file__).resolve().parent
        for name in ('paddle.py', 'paddle_checkout.py', 'paddle_lifecycle.py', 'paddle_webhooks.py', 'subscription_worker.py', 'market_pass.py'):
            text = (root / name).read_text()
            with self.subTest(module=name):
                self.assertIsNone(re.search(r'^\s*(from|import)\s+\.?(billing\.)?(testing|qualification_offer)\b', text, re.M))
                self.assertNotIn('synthetic_test', text)

    def test_provider_verified_sources_are_the_only_way_to_a_paddle_payment(self):
        from .models import PROVIDER_VERIFIERS
        self.assertIn('paddle_api_sandbox', str(PROVIDER_VERIFIERS))
        self.assertIn('paddle_api_live', str(PROVIDER_VERIFIERS))
