"""Razorpay idempotency under real PostgreSQL concurrency (threads, not mocks of the database).

The provider adapter is patched (no network); every lock, constraint and trigger is the real one.
"""
import hashlib
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from threading import Barrier
from unittest.mock import patch
from django.db import close_old_connections, connection, connections
from django.test import TransactionTestCase, override_settings
from core.api import DomainError
from core.models import OutboxJob
from . import services, tests as fixtures
from .checkout import create_order, process_payment_event, reconcile_payment
from .models import Entitlement, Invoice, Order, Payment, PaymentEvent, Refund
from .refunds import process_refund_job
from .webhooks import receive_event

SANDBOX = dict(RAZORPAY_ENABLED=True, RAZORPAY_MODE='test', RAZORPAY_KEY_ID='rzp_test_fixture', RAZORPAY_KEY_SECRET='fixture-secret',
               MERCHANT_ENTITY_CONFIG_VERSION='sandbox-fixture', RAZORPAY_WEBHOOK_SECRETS=('current-secret',))


def race(*calls, timeout=30):
    """Run each callable in its own thread and connection after a common barrier; return results or the raised exception."""
    barrier = Barrier(len(calls))

    def run(call):
        close_old_connections()
        try:
            barrier.wait(timeout=10)
            try:
                return call()
            except Exception as error:  # the caller asserts on the kind of failure
                return error
        finally:
            connections.close_all()
    with ThreadPoolExecutor(max_workers=len(calls)) as pool:
        return [future.result(timeout=timeout) for future in [pool.submit(run, call) for call in calls]]


@override_settings(**SANDBOX)
class RazorpayConcurrencyTests(TransactionTestCase):
    def setUp(self):
        # Fixture construction only; the TestCase transaction wrapper is deliberately absent so threads see committed rows.
        fixtures.BillingStateMachineTests.setUp(self)
        self.razorpay_order = lambda **kw: fixtures.BillingStateMachineTests.razorpay_order(self, **kw)

    def facts_for(self, order, payment='pay_race'):
        return {'id': payment, 'order_id': order.provider_order_id, 'status': 'captured', 'captured': True, 'amount': order.total_minor, 'currency': order.currency}

    def test_double_order_post_with_one_operation_id_creates_one_order_and_one_checkout_job(self):
        data = {'offer_id': str(self.offer.id), 'offer_version': self.offer.version, 'terms_version': self.offer.terms_version, 'return_path': '/en/vault/'}
        operation = uuid.uuid4()
        user = self.user
        results = race(lambda: create_order(user, data, operation, 'IN'), lambda: create_order(user, data, operation, 'IN'))
        failures = [r for r in results if isinstance(r, Exception)]
        self.assertEqual(failures, [], failures)
        self.assertEqual({r[0] for r in results}, {202})
        self.assertEqual(results[0][1]['order_id'], results[1][1]['order_id'])
        self.assertEqual(Order.objects.filter(user=user).count(), 1)
        self.assertEqual(OutboxJob.objects.filter(kind='checkout_reconcile').count(), 1)

    def test_one_operation_id_with_changed_input_is_refused_not_a_second_order(self):
        data = {'offer_id': str(self.offer.id), 'offer_version': self.offer.version, 'terms_version': self.offer.terms_version, 'return_path': '/en/vault/'}
        operation = uuid.uuid4()
        create_order(self.user, data, operation, 'IN')
        with self.assertRaises(DomainError) as error:
            create_order(self.user, {**data, 'return_path': '/en/other/'}, operation, 'IN')
        self.assertEqual(error.exception.code, 'idempotency_key_reused')
        self.assertEqual(Order.objects.count(), 1)

    def test_webhook_worker_and_verify_poll_grant_exactly_once(self):
        order = self.razorpay_order(status='created')
        receive_event({'event': 'payment.captured', 'payload': {'payment': {'entity': {'id': 'pay_race', 'order_id': 'order_fixture'}}}}, 'evt_race', hashlib.sha256(b'x').hexdigest())
        job = OutboxJob.objects.get(kind='payment_event_reconcile')
        with patch('billing.checkout.RazorpayClient') as adapter:
            adapter.return_value.fetch_payment.return_value = self.facts_for(order)
            results = race(lambda: process_payment_event(job), lambda: reconcile_payment(order, 'pay_race'), lambda: reconcile_payment(order, 'pay_race'))
        failures = [r for r in results if isinstance(r, Exception)]
        self.assertEqual(failures, [], failures)
        self.assertEqual(Payment.objects.filter(order=order).count(), 1)
        self.assertEqual(Entitlement.objects.filter(order=order).count(), 1)
        self.assertEqual(Invoice.objects.filter(order=order).count(), 1)
        order.refresh_from_db()
        self.assertEqual((order.status, order.fulfillment_status), ('paid', 'granted'))
        self.assertEqual(PaymentEvent.objects.get().status, 'applied')

    def test_two_different_payments_of_one_order_never_grant_twice(self):
        order = self.razorpay_order(status='created')
        # patch is process-wide: serialise the adapter patch, race only the database work
        with patch('billing.checkout.RazorpayClient') as adapter:
            adapter.return_value.fetch_payment.side_effect = lambda pid: self.facts_for(order, pid)
            results = race(lambda: reconcile_payment(order, 'pay_one'), lambda: reconcile_payment(order, 'pay_two'))
        self.assertEqual([r for r in results if isinstance(r, Exception)], [])
        self.assertEqual(Payment.objects.filter(order=order).count(), 2)
        self.assertEqual(Entitlement.objects.filter(order=order).count(), 1)
        self.assertEqual(Invoice.objects.filter(order=order).count(), 1)
        order.refresh_from_db()
        self.assertEqual(OutboxJob.objects.filter(kind='refund_reconcile').count(), 1)  # the duplicate capture waits for refund review

    def test_concurrent_identical_webhook_deliveries_record_one_event_and_one_job(self):
        body = {'event': 'payment.captured', 'payload': {'payment': {'entity': {'id': 'pay_race', 'order_id': 'order_fixture'}}}}
        digest = hashlib.sha256(b'same').hexdigest()
        results = race(*[lambda: receive_event(body, 'evt_dup', digest) for _ in range(4)])
        self.assertEqual([r for r in results if isinstance(r, Exception)], [])
        self.assertEqual(PaymentEvent.objects.filter(provider_event_id='evt_dup').count(), 1)
        self.assertEqual(OutboxJob.objects.filter(kind='payment_event_reconcile').count(), 1)

    def test_concurrent_same_event_id_with_different_bodies_keeps_the_first_and_conflicts_the_rest(self):
        body = {'event': 'payment.captured', 'payload': {}}
        results = race(*[(lambda n=n: receive_event(body, 'evt_clash', hashlib.sha256(str(n).encode()).hexdigest())) for n in range(3)])
        self.assertEqual(sum(isinstance(r, DomainError) and r.code == 'event_payload_mismatch' for r in results), 2)
        self.assertEqual(PaymentEvent.objects.filter(provider_event_id='evt_clash').count(), 1)

    def captured_with_proposal(self):
        order = self.razorpay_order()
        facts = replace(fixtures.BillingStateMachineTests.facts(self, order, payment_id='pay_race'), provider='razorpay', verification_source='razorpay_api_test', order_reference='order_fixture')
        services.apply_capture(order.id, facts, event_id='cap')
        _, proposal = services.request_refund(self.user, order.id, uuid.uuid4())
        return order, proposal

    def test_concurrent_approval_of_one_refund_approves_once(self):
        order, proposal = self.captured_with_proposal()
        staff, refund_id, version, amount = self.staff, proposal['refund_id'], proposal['version'], order.total_minor
        results = race(*[(lambda: services.approve_refund(staff, refund_id, amount, version, uuid.uuid4())) for _ in range(3)])
        succeeded = [r for r in results if not isinstance(r, Exception)]
        refused = [r for r in results if isinstance(r, DomainError)]
        self.assertEqual(len(succeeded), 1, results)
        self.assertEqual(len(refused), 2)
        self.assertTrue(all(r.code in ('version_conflict', 'invalid_refund_state') for r in refused))
        self.assertEqual(Refund.objects.get(pk=refund_id).status, 'approved')
        self.assertEqual(OutboxJob.objects.filter(dedupe_key=f'refund-submit:{refund_id}').count(), 1)

    def test_concurrent_approvals_with_one_operation_id_replay_one_receipt(self):
        order, proposal = self.captured_with_proposal()
        staff, refund_id, version, amount, operation = self.staff, proposal['refund_id'], proposal['version'], order.total_minor, uuid.uuid4()
        results = race(*[(lambda: services.approve_refund(staff, refund_id, amount, version, operation)) for _ in range(2)])
        self.assertEqual([r for r in results if isinstance(r, Exception)], [])
        self.assertEqual(results[0][1]['status'], results[1][1]['status'])
        self.assertEqual(OutboxJob.objects.filter(dedupe_key=f'refund-submit:{refund_id}').count(), 1)

    def test_concurrent_refund_workers_submit_to_the_provider_once_and_revoke_once(self):
        order, proposal = self.captured_with_proposal()
        services.approve_refund(self.staff, proposal['refund_id'], order.total_minor, proposal['version'], uuid.uuid4())
        row = Refund.objects.get(pk=proposal['refund_id'])
        job = OutboxJob.objects.get(dedupe_key=f'refund-submit:{row.id}')
        response = {'id': 'rfnd_race', 'payment_id': row.payment.provider_payment_id, 'amount': row.amount_minor, 'currency': row.currency, 'receipt': str(row.id),
                    'notes': {'maison_refund_id': str(row.id)}, 'status': 'processed'}
        with patch('billing.refunds.RazorpayClient') as provider:
            provider.return_value.create_refund.return_value = response
            provider.return_value.find_refund.return_value = response
            provider.return_value.fetch_refund.return_value = response
            results = race(lambda: process_refund_job(job), lambda: process_refund_job(job))
        self.assertEqual([r for r in results if isinstance(r, Exception)], [], results)
        self.assertLessEqual(provider.return_value.create_refund.call_count, 1)
        row.refresh_from_db()
        self.assertEqual((row.status, row.provider_refund_id), ('processed', 'rfnd_race'))
        self.assertEqual(Entitlement.objects.filter(order=order, revoked_at__isnull=False).count(), 1)
        self.assertEqual(Payment.objects.get(order=order).status, 'refunded')

    def test_the_database_trigger_still_guards_when_application_checks_are_bypassed(self):
        """Entitlement without a verified captured payment, written from a separate connection, is refused by the trigger."""
        from django.db import IntegrityError
        from django.utils import timezone
        order = self.razorpay_order(status='paid')
        def write():
            return Entitlement.objects.create(user=order.user, source='one_time_order', scope='platform', order=order, formats=['reader'], grant_key=f'order:{order.id}',
                                              valid_from=timezone.now(), valid_until=timezone.now() + timezone.timedelta(days=1))
        results = race(write, write)
        self.assertTrue(all(isinstance(r, IntegrityError) for r in results), results)
        self.assertEqual(Entitlement.objects.count(), 0)
        self.assertTrue(connection.is_usable())
