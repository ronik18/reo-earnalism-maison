"""Paddle transaction reconciliation and the subscription lifecycle (spec 4.5; C6, C7; preflight F24, F35).

Every effect comes from a mocked Paddle API record (`billing.paddle.PaddleClient` patched); webhook bodies are receipts.
"""
import copy
import uuid
from datetime import timedelta
from unittest.mock import patch

from django.test import TestCase, override_settings
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from accounts.models import BillingResidence
from core.api import DomainError
from core.jobs import run_due_jobs
from core.models import OutboxJob
from library.validation import validate_schema
from .models import Entitlement, Invoice, Order, Payment, PaymentEvent
from .paddle_lifecycle import apply_subscription, apply_transaction
from .paddle_webhooks import receive_event
from .services import checkout_data
from .subscription_models import Subscription
from .subscriptions import subscription_data
from .test_paddle_checkout import CTM, PADDLE_SANDBOX, PaddleFixtures, completed_txn, fixture, member, new_txn_id

SUB = 'sub_01fixtureusmonth0000000000'


def event_id():
    return 'evt_' + uuid.uuid4().hex[:26]


def sub_record(sub, status='active', start=None, end=None, **changes):
    record = copy.deepcopy(fixture('api-subscription-us-active.json'))
    record.update(id=sub.provider_subscription_id if isinstance(sub, Subscription) else sub, customer_id=CTM, status=status)
    if start:
        record['current_billing_period'] = {'starts_at': start.isoformat(), 'ends_at': end.isoformat()}
        record['next_billed_at'] = end.isoformat()
    record.update(changes)
    return record


@override_settings(**PADDLE_SANDBOX)
class PaddleLifecycleTests(PaddleFixtures, TestCase):
    def paid(self):
        order = self.bought()
        txn = completed_txn(order)
        result = self.pay(order, txn)
        self.assertEqual(result['fulfillment_status'], 'granted')
        return order, txn

    def assert_review(self, order, reason=None):
        order.refresh_from_db()
        self.assertEqual((order.status, order.fulfillment_status), ('paid', 'review'))
        self.assertTrue(Payment.objects.filter(order=order).exists())
        self.assertFalse(Entitlement.objects.filter(user=order.user).exists())
        self.assertFalse(Subscription.objects.filter(user=order.user).exists())
        review = OutboxJob.objects.get(kind='refund_reconcile', payload__order_id=str(order.id))
        if reason:
            self.assertIn(reason, review.payload['reason'])

    def test_completed_first_txn_grants_period_entitlement(self):
        order, txn = self.paid()
        payment = Payment.objects.get(order=order)
        self.assertEqual((payment.provider, payment.provider_payment_id, payment.amount_minor, payment.currency), ('paddle', order.provider_order_id, 432, 'USD'))
        self.assertEqual((payment.tax_minor, payment.fee_minor, payment.earnings_minor, payment.payout_currency, payment.payout_earnings_minor),
                         (33, 55, 344, 'USD', 344))
        self.assertEqual((payment.verification_source, payment.billing_country, payment.status), ('paddle_api_sandbox', 'US', 'captured'))
        sub = Subscription.objects.get(user=self.user)
        end = parse_datetime(txn['billing_period']['ends_at'])
        start = parse_datetime(txn['billing_period']['starts_at'])
        self.assertEqual((sub.provider, sub.status, sub.provider_status, sub.provider_subscription_id, sub.provider_customer_id, sub.market),
                         ('paddle', 'active', 'active', SUB, CTM, 'US'))
        self.assertEqual((sub.current_period_start, sub.current_period_end, sub.paid_through), (start, end, end))
        self.assertEqual(order.subscription_id, sub.pk)
        entitlement = Entitlement.objects.get(user=self.user)
        self.assertEqual((entitlement.source, entitlement.scope, entitlement.order_id, entitlement.grant_key),
                         ('subscription_invoice', 'platform', order.pk, f'paddle-txn:{order.provider_order_id}'))
        self.assertEqual((entitlement.valid_from, entitlement.valid_until, sorted(entitlement.formats)), (start, end, ['audio', 'reader']))
        self.assertFalse(Invoice.objects.filter(order=order).exists())  # C7: Paddle's invoice is the customer's document.
        data = subscription_data(sub)
        validate_schema(data, 'Subscription')
        self.assertEqual((data['provider'], data['manage_available']), ('paddle', True))
        with self.settings(PADDLE_ENABLED=False):
            self.assertFalse(subscription_data(sub)['manage_available'])

    def test_completed_twice_is_idempotent(self):
        order, txn = self.paid()
        self.pay(order, txn)
        event = event_id()
        PaymentEvent.objects.create(provider='paddle', provider_event_id=event, body_sha256='c' * 64, event_type='transaction.completed')
        for _ in range(2):
            apply_transaction(txn, event_id=event, event_hash='c' * 64)
        self.assertEqual(Payment.objects.filter(order=order).count(), 1)
        self.assertEqual(Entitlement.objects.filter(user=self.user).count(), 1)
        self.assertEqual(Subscription.objects.filter(user=self.user).count(), 1)
        self.assertEqual(PaymentEvent.objects.get(provider_event_id=event).payment, Payment.objects.get(order=order))
        with self.assertRaises(DomainError) as error:
            apply_transaction(txn, event_id=event, event_hash='d' * 64)
        self.assertEqual(error.exception.code, 'event_payload_mismatch')

    def test_completed_txn_for_other_user_goes_to_review(self):
        order = self.bought()
        other = member('other-member@example.test', 'US')
        txn = completed_txn(order, custom_data={'maison_order_id': str(order.id), 'maison_user': str(other.public_id)})
        self.assertEqual(self.pay(order, txn)['fulfillment_status'], 'review')
        self.assert_review(order, 'member')
        self.assertFalse(Entitlement.objects.filter(user=other).exists())

    def test_completed_txn_with_other_customer_goes_to_review(self):
        order = self.bought()
        self.pay(order, completed_txn(order, customer_id='ctm_01fixtureothercustomer0000'))
        self.assert_review(order, 'customer')

    def test_amount_mismatch_goes_to_review(self):
        order = self.bought()
        self.pay(order, completed_txn(order, subtotal='499'))
        self.assert_review(order, 'amount')
        # Unbalanced tax + fee + earnings is never stored (preflight F9): the job blocks for review.
        second = self.bought()
        txn = completed_txn(second)
        txn['details']['totals']['earnings'] = '300'
        with self.assertRaises(DomainError) as error:
            self.pay(second, txn)
        self.assertEqual(error.exception.code, 'awaiting_resolution')
        self.assertFalse(Payment.objects.filter(order=second).exists())

    def test_address_country_mismatch_holds_for_review(self):
        order = self.bought()
        self.pay(order, completed_txn(order, country='GB'))
        self.assert_review(order, 'country')
        # The order's market must still hold at completion: a residence changed after ordering is never granted.
        user = member('mover@example.test', 'US')
        moved = self.bought(user)
        BillingResidence.objects.filter(user=user).update(country='GB', edge_country='GB')
        self.pay(moved, completed_txn(moved))
        self.assert_review(moved, 'residence_changed')

    def test_gb_tax_inclusive_total_grants(self):
        user = member('gb-payer@example.test', 'GB')
        order = self.bought(user, self.gb['month'])
        self.assertEqual(self.pay(order, completed_txn(order))['fulfillment_status'], 'granted')
        payment = Payment.objects.get(order=order)
        self.assertEqual((payment.amount_minor, payment.currency, payment.tax_minor, payment.earnings_minor, payment.billing_country), (349, 'GBP', 58, 251, 'GB'))

    def test_renewal_creates_cycle_order_and_extends(self):
        order, txn = self.paid()
        sub = Subscription.objects.get(user=self.user)
        first_end = sub.paid_through
        renewal_id = new_txn_id()
        renewal = completed_txn(order, id=renewal_id, origin='subscription_recurring', start=first_end, days=31)
        for _ in range(2):
            result = apply_transaction(renewal, event_id=None, event_hash=None)
        cycle = Order.objects.get(kind='renewal')
        self.assertEqual((cycle.subscription_id, cycle.provider_order_id, cycle.status, cycle.fulfillment_status, cycle.user_id),
                         (sub.pk, renewal_id, 'paid', 'granted', self.user.pk))
        self.assertEqual(result['order_id'], str(cycle.id))
        self.assertEqual(Order.objects.filter(kind='renewal').count(), 1)
        self.assertEqual(Payment.objects.get(order=cycle).amount_minor, 432)
        second = Entitlement.objects.get(order=cycle)
        new_end = first_end + timedelta(days=31)
        self.assertEqual((second.source, second.scope, second.valid_from, second.valid_until), ('subscription_invoice', 'platform', first_end, new_end))
        self.assertEqual(Entitlement.objects.filter(user=self.user).count(), 2)
        sub.refresh_from_db()
        self.assertEqual((sub.paid_through, sub.current_period_start, sub.current_period_end, sub.status), (new_end, first_end, new_end, 'active'))
        self.assertFalse(Invoice.objects.exists())

    def test_past_due_keeps_current_period_only(self):
        order, _ = self.paid()
        sub = Subscription.objects.get(user=self.user)
        granted = Entitlement.objects.get(user=self.user).valid_until
        paid_through = sub.paid_through
        apply_subscription(sub_record(sub, 'past_due', paid_through, paid_through + timedelta(days=30)))
        sub.refresh_from_db()
        self.assertEqual((sub.status, sub.provider_status, sub.paid_through), ('past_due', 'past_due', paid_through))
        self.assertEqual(Entitlement.objects.get(user=self.user).valid_until, granted)
        self.assertEqual(Entitlement.objects.filter(user=self.user).count(), 1)
        apply_subscription(sub_record(sub, 'paused'))
        sub.refresh_from_db()
        self.assertEqual(sub.status, 'paused')
        apply_subscription(sub_record(sub, 'trialing'))
        sub.refresh_from_db()
        self.assertEqual(sub.status, 'pending')

    def test_canceled_keeps_earned_period(self):
        order, _ = self.paid()
        sub = Subscription.objects.get(user=self.user)
        entitlement = Entitlement.objects.get(user=self.user)
        canceled = copy.deepcopy(fixture('api-subscription-us-cancel-scheduled.json'))
        canceled.update(id=SUB, customer_id=CTM, current_billing_period={'starts_at': sub.current_period_start.isoformat(),
                                                                         'ends_at': sub.current_period_end.isoformat()})
        apply_subscription(canceled)  # Cancelled in Paddle's portal: the scheduled change is recorded.
        sub.refresh_from_db()
        self.assertTrue(sub.cancel_at_period_end)
        apply_subscription(sub_record(sub, 'canceled', current_billing_period=None, scheduled_change=None, canceled_at=timezone.now().isoformat()))
        sub.refresh_from_db()
        self.assertEqual((sub.status, sub.provider_status, sub.next_charge_at, sub.cancel_at_period_end), ('cancelled', 'canceled', None, True))
        self.assertEqual(sub.current_period_end, entitlement.valid_until)
        after = Entitlement.objects.get(pk=entitlement.pk)
        self.assertEqual((after.valid_until, after.revoked_at, after.status), (entitlement.valid_until, None, 'active'))
        self.assertFalse(subscription_data(sub)['manage_available'])

    def test_subscription_event_before_transaction_waits_then_applies(self):
        """F24: one outcome. The subscription job blocks (awaiting_resolution) with no Subscription or Entitlement;
        after the transaction completes it is due again and syncs the status."""
        order = self.bought()
        receive_event({'event_id': event_id(), 'event_type': 'subscription.created', 'occurred_at': timezone.now().isoformat(),
                       'notification_id': 'ntf_01fixture', 'data': {'id': SUB}}, 'a' * 64)
        sub_job = OutboxJob.objects.get(kind='payment_event_reconcile', payload__event_type='subscription.created')
        scheduled = copy.deepcopy(fixture('api-subscription-us-cancel-scheduled.json'))
        scheduled.update(id=SUB, customer_id=CTM)
        with patch('billing.paddle.PaddleClient') as adapter:
            adapter.return_value.get_subscription.return_value = scheduled
            run_due_jobs(limit=10)
            adapter.return_value.get_subscription.assert_called_once_with(SUB)
        sub_job.refresh_from_db()
        self.assertEqual((sub_job.status, sub_job.error_code), ('blocked', 'awaiting_resolution'))
        self.assertFalse(Subscription.objects.exists())
        self.assertFalse(Entitlement.objects.exists())
        receive_event({'event_id': event_id(), 'event_type': 'transaction.completed', 'occurred_at': timezone.now().isoformat(),
                       'notification_id': 'ntf_01fixture', 'data': {'id': order.provider_order_id}}, 'b' * 64)
        with patch('billing.paddle.PaddleClient') as adapter:
            adapter.return_value.get_transaction.return_value = completed_txn(order)
            adapter.return_value.get_subscription.return_value = scheduled
            run_due_jobs(limit=10)  # The transaction grants and re-queues the waiting subscription job.
            run_due_jobs(limit=10)
        order.refresh_from_db()
        self.assertEqual(order.fulfillment_status, 'granted')
        self.assertEqual(Entitlement.objects.filter(user=self.user).count(), 1)
        sub_job.refresh_from_db()
        self.assertEqual(sub_job.status, 'done')
        sub = Subscription.objects.get(user=self.user)
        self.assertTrue(sub.cancel_at_period_end)
        self.assertEqual(PaymentEvent.objects.filter(status='applied').count(), 2)

    def test_sandbox_fact_rejected_in_live_mode(self):
        order = self.bought()
        with self.settings(PADDLE_ENV='live'):
            with self.assertRaises(DomainError) as error:
                apply_transaction(completed_txn(order), event_id=None, event_hash=None)
            self.assertEqual(error.exception.code, 'provider_mode_mismatch')
            from .paddle_lifecycle import reconcile_order
            with patch('billing.paddle.PaddleClient') as adapter, self.assertRaises(DomainError) as error:
                reconcile_order(order)
            adapter.assert_not_called()
            self.assertEqual(error.exception.code, 'provider_mode_mismatch')
        self.assertFalse(Payment.objects.exists())

    def test_two_open_orders_paid_give_one_subscription(self):
        """Fix round 1: both orders pass the checkout check before either is paid; the second completion goes to review."""
        first = self.bought()
        second = self.bought()  # e.g. an abandoned overlay, then a new order in another tab
        self.assertIsNotNone(checkout_data(second))
        self.assertEqual(self.pay(first, completed_txn(first))['fulfillment_status'], 'granted')
        self.assertIsNone(checkout_data(second))  # No second payment button while a subscription runs.
        other_sub = 'sub_01fixtureussecond000000000'
        self.assertEqual(self.pay(second, completed_txn(second, subscription_id=other_sub))['fulfillment_status'], 'review')
        self.assertEqual(Subscription.objects.filter(user=self.user).count(), 1)
        self.assertEqual(Entitlement.objects.filter(user=self.user).count(), 1)
        self.assertEqual(Payment.objects.filter(order__user=self.user).count(), 2)
        second.refresh_from_db()
        self.assertIsNone(second.subscription_id)
        reviews = OutboxJob.objects.filter(kind='refund_reconcile', payload__reason='subscription_exists')
        self.assertEqual([job.payload['order_id'] for job in reviews], [str(second.id)])

    def test_database_allows_one_running_paddle_subscription(self):
        from django.db import IntegrityError, transaction
        self.paid()
        plan = self.us['year'].billingplan
        fields = dict(user=self.user, plan=plan, provider='paddle', provider_customer_id=CTM, market='US')
        for status in ('active', 'past_due', 'paused'):
            with self.subTest(status=status), self.assertRaises(IntegrityError), transaction.atomic():
                now = timezone.now()
                Subscription.objects.create(**fields, provider_subscription_id='sub_' + uuid.uuid4().hex[:26], status=status,
                                            provider_status=status, current_period_start=now, current_period_end=now + timedelta(days=30))
        Subscription.objects.create(**fields, provider_subscription_id='sub_' + uuid.uuid4().hex[:26], status='cancelled', provider_status='canceled')
        self.assertEqual(Subscription.objects.filter(user=self.user).count(), 2)

    def test_running_subscription_refuses_a_second_checkout(self):
        self.paid()
        with self.assertRaises(DomainError) as error:
            self.create(offer=self.us['year'])
        self.assertEqual(error.exception.code, 'subscription_exists')


@override_settings(**PADDLE_SANDBOX)
class WaitingReceiptTests(TestCase):
    def test_task3_receipts_are_requeued_for_the_handler(self):
        """Receipts Task 3 queued (blocked, handler_not_enabled) become due for the Paddle handler; adjustments keep waiting."""
        import importlib
        from django.apps import apps
        migration = importlib.import_module('billing.migrations.0018_requeue_paddle_receipts')
        jobs = {}
        for kind in ('transaction.completed', 'subscription.updated', 'adjustment.updated'):
            receive_event({'event_id': event_id(), 'event_type': kind, 'occurred_at': timezone.now().isoformat(), 'notification_id': 'ntf_x',
                           'data': {'id': {'transaction': new_txn_id(), 'subscription': SUB, 'adjustment': 'adj_01fixtureusrefund000000000'}[kind.split('.')[0]]}},
                          'e' * 64)
            jobs[kind] = OutboxJob.objects.get(payload__event_type=kind)
        OutboxJob.objects.filter(kind='payment_event_reconcile').update(status='blocked', error_code='handler_not_enabled')
        migration.requeue_waiting_receipts(apps, None)
        states = {kind: OutboxJob.objects.values_list('status', 'error_code').get(pk=job.pk) for kind, job in jobs.items()}
        self.assertEqual(states, {'transaction.completed': ('pending', ''), 'subscription.updated': ('pending', ''),
                                  'adjustment.updated': ('blocked', 'handler_not_enabled')})
