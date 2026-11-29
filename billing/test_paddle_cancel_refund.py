"""Paddle period-end cancel, customer portal, full refunds and chargebacks (spec 4.6, D9, C12; preflight F26), plus the
Task 5 review carry-overs (minors 2-5, 7).

`billing.paddle.PaddleClient` is patched in every test: nothing reaches Paddle.
"""
import copy
import json
import uuid
from datetime import timedelta
from unittest.mock import patch

from django.test import RequestFactory, TestCase, override_settings
from django.utils import timezone

from core.api import DomainError
from core.jobs import run_due_jobs
from core.models import OutboxJob
from . import provider_http
from . import subscriptions as svc
from .models import Entitlement, Order, Payment, PaymentEvent, Refund
from .paddle_lifecycle import apply_transaction
from .paddle_webhooks import receive_event
from .services import approve_refund, request_refund
from .subscription_models import Subscription
from .test_paddle_checkout import FIXTURES, PADDLE_SANDBOX, PRICE_IDS, PaddleFixtures, completed_txn, created_txn, fixture, member, new_txn_id
from .test_paddle_lifecycle import SUB, event_id, sub_record

CTM = 'ctm_01fixturemember00000000000'


def scheduled(sub):
    record = copy.deepcopy(fixture('api-subscription-us-cancel-scheduled.json'))
    record.update(id=sub.provider_subscription_id, customer_id=sub.provider_customer_id)
    return record


def locked_renewal():
    """The DomainError `provider_http` raises for Paddle's documented 422 inside the renewal window."""
    raw = (FIXTURES / 'api-error-subscription-locked-renewal.json').read_bytes()
    error = DomainError('provider_request_failed', 'Merchant request was not accepted; reconcile before retrying mutations.', 422)
    error.provider_http_status = 422
    error.provider_error_code = provider_http._provider_error_code(raw)
    return error


def adjustment(payment, status='approved', action='refund', refund=None, **changes):
    record = copy.deepcopy(json.loads((FIXTURES / 'api-adjustment-us-refund-approved.json').read_text())['data'][0])
    record.update(id='adj_' + uuid.uuid4().hex[:26], transaction_id=payment.provider_payment_id, status=status, action=action,
                  reason=f'Maison refund {refund.id}' if refund else 'Paddle dashboard')
    record.update(changes)
    return record


def adjustment_event(adj_id, kind='adjustment.updated'):
    receive_event({'event_id': event_id(), 'event_type': kind, 'occurred_at': timezone.now().isoformat(),
                   'notification_id': 'ntf_01fixture', 'data': {'id': adj_id}}, 'f' * 64)


def due_now(**filters):
    OutboxJob.objects.filter(**filters).update(not_before=timezone.now())


@override_settings(**PADDLE_SANDBOX)
class PaddleCancelRefundTests(PaddleFixtures, TestCase):
    def paid(self, user=None, sub_id=SUB):
        user = user or self.user
        order = self.bought(user)
        self.assertEqual(self.pay(order, completed_txn(order, subscription_id=sub_id))['fulfillment_status'], 'granted')
        return order, Subscription.objects.get(user=user), Payment.objects.get(order=order)

    def request(self, user=None, fresh=True, body=None, version=1):
        request = RequestFactory().post('/', data=json.dumps(body or {}), content_type='application/json',
                                        HTTP_IF_MATCH=f'"v{version}"', HTTP_IDEMPOTENCY_KEY=str(uuid.uuid4()))
        request.user = user or self.user
        request.session = {'reauthenticated_at': timezone.now().isoformat()} if fresh else {}
        request.territory = 'US'
        return request

    def cancel(self, sub, user=None):
        response = svc.cancel(self.request(user, body={'at_period_end': True}, version=sub.version), sub.pk)
        self.assertEqual(response.status_code, 200)
        return json.loads(response.content)

    def cancel_job(self, sub):
        return OutboxJob.objects.get(dedupe_key=f'subscription.cancel:{sub.pk}')

    def approved_refund(self, order, payment, user=None):
        _, body = request_refund(user or self.user, order.pk, uuid.uuid4(), 'other', 'Please refund')
        refund = Refund.objects.get(pk=body['refund_id'])
        self.assertEqual(refund.proposed_amount_minor, payment.amount_minor)
        approve_refund(self.staff, refund.pk, payment.amount_minor, refund.version, uuid.uuid4())
        refund.refresh_from_db()
        return refund

    # --- Cancel (D9 two-step) ---

    def test_cancel_two_step_records_intent_then_calls_paddle_once(self):
        order, sub, _ = self.paid()
        data = self.cancel(sub)  # Click 2 ("Confirm cancellation request") records intent; no Paddle call in the request.
        self.assertTrue(data['cancel_at_period_end'])
        self.assertEqual(data['status'], 'active')
        job = self.cancel_job(sub)
        self.assertEqual((job.status, job.payload['provider'], job.payload['provider_mode'], job.payload['provider_resource_id']),
                         ('pending', 'paddle', 'sandbox', SUB))
        with patch('billing.paddle.PaddleClient') as adapter:
            adapter.return_value.get_subscription.return_value = sub_record(sub)
            adapter.return_value.cancel_subscription.return_value = scheduled(sub)
            run_due_jobs(limit=5)
            adapter.return_value.cancel_subscription.assert_called_once_with(SUB)
        job.refresh_from_db()
        self.assertEqual((job.status, job.error_code), ('pending', 'provider_confirmation_pending'))
        self.assertEqual(set(job.result) >= {'subscription_id', 'status', 'cycle_end_request_accepted', 'provider_status'}, True)
        self.assertEqual((job.result['subscription_id'], job.result['status'], job.result['cycle_end_request_accepted'], job.result['provider_status']),
                         (str(sub.pk), 'active', True, 'active'))
        self.assertGreater(job.not_before, sub.current_period_end)  # Confirmation is read after the paid period ends.
        self.assertTrue(job.payload['provider_cancel_accepted'])
        # The period ends: Paddle reports canceled; GET only, no second POST.
        due_now(pk=job.pk)
        with patch('billing.paddle.PaddleClient') as adapter:
            adapter.return_value.get_subscription.return_value = sub_record(sub, 'canceled', scheduled_change=None)
            run_due_jobs(limit=5)
            adapter.return_value.cancel_subscription.assert_not_called()
        job.refresh_from_db()
        sub.refresh_from_db()
        self.assertEqual((job.status, sub.status, sub.provider_status, sub.next_charge_at), ('done', 'cancelled', 'canceled', None))

    def test_cancel_after_unknown_outcome_is_not_repeated(self):
        _, sub, _ = self.paid()
        self.cancel(sub)
        job = self.cancel_job(sub)
        unknown = DomainError('provider_outcome_unknown', 'Merchant outcome is unknown; reconciliation is pending.', 503)
        with patch('billing.paddle.PaddleClient') as adapter:
            adapter.return_value.get_subscription.return_value = sub_record(sub)
            adapter.return_value.cancel_subscription.side_effect = unknown
            run_due_jobs(limit=5)
            job.refresh_from_db()
            self.assertEqual((job.status, job.error_code), ('pending', 'provider_outcome_unknown'))
            self.assertTrue(job.payload['provider_cancel_attempted'])
            due_now(pk=job.pk)
            run_due_jobs(limit=5)  # Paddle still shows no scheduled change: unknown, so never a second POST.
            self.assertEqual(adapter.return_value.cancel_subscription.call_count, 1)
        job.refresh_from_db()
        self.assertEqual((job.status, job.error_code), ('blocked', 'awaiting_resolution'))
        sub.refresh_from_db()
        self.assertTrue(sub.cancel_at_period_end)

    def test_cancel_inside_renewal_window_waits(self):
        _, sub, _ = self.paid()
        self.cancel(sub)
        job = self.cancel_job(sub)
        before = timezone.now()
        with patch('billing.paddle.PaddleClient') as adapter:
            adapter.return_value.get_subscription.return_value = sub_record(sub)
            adapter.return_value.cancel_subscription.side_effect = locked_renewal()
            run_due_jobs(limit=5)
        job.refresh_from_db()
        # F26: pending (not failed, not blocked), due again 30 minutes later; intent kept; the refusal changed nothing.
        self.assertEqual((job.status, job.error_code), ('pending', 'provider_confirmation_pending'))
        self.assertGreaterEqual(job.not_before, before + timedelta(minutes=30))
        self.assertEqual((job.result['awaiting_provider_confirmation'], job.result['confirmation_poll_seconds'], job.result['cycle_end_request_accepted']),
                         (True, 1800, False))
        self.assertFalse(job.payload['provider_cancel_attempted'])
        sub.refresh_from_db()
        self.assertTrue(sub.cancel_at_period_end)
        # After the window: one more POST, now accepted.
        due_now(pk=job.pk)
        with patch('billing.paddle.PaddleClient') as adapter:
            adapter.return_value.get_subscription.return_value = sub_record(sub)
            adapter.return_value.cancel_subscription.return_value = scheduled(sub)
            run_due_jobs(limit=5)
            adapter.return_value.cancel_subscription.assert_called_once_with(SUB)
        job.refresh_from_db()
        self.assertTrue(job.result['cycle_end_request_accepted'])

    def test_cancel_never_shortens_paid_period(self):
        _, sub, _ = self.paid()
        entitlement = Entitlement.objects.get(user=self.user)
        paid_through = sub.paid_through
        self.cancel(sub)
        with patch('billing.paddle.PaddleClient') as adapter:
            adapter.return_value.get_subscription.return_value = sub_record(sub)
            adapter.return_value.cancel_subscription.return_value = scheduled(sub)
            run_due_jobs(limit=5)
            due_now(dedupe_key=f'subscription.cancel:{sub.pk}')
            adapter.return_value.get_subscription.return_value = sub_record(sub, 'canceled', scheduled_change=None)
            run_due_jobs(limit=5)
        after = Entitlement.objects.get(pk=entitlement.pk)
        self.assertEqual((after.valid_until, after.revoked_at, after.status), (entitlement.valid_until, None, 'active'))
        sub.refresh_from_db()
        self.assertEqual((sub.paid_through, sub.current_period_end), (paid_through, entitlement.valid_until))

    def test_cancel_scheduled_in_portal_needs_no_post(self):
        _, sub, _ = self.paid()
        self.cancel(sub)
        with patch('billing.paddle.PaddleClient') as adapter:
            adapter.return_value.get_subscription.return_value = scheduled(sub)
            run_due_jobs(limit=5)
            adapter.return_value.cancel_subscription.assert_not_called()
        self.assertTrue(self.cancel_job(sub).result['cycle_end_request_accepted'])

    def test_cancel_waits_blocked_when_paddle_is_not_configured(self):
        _, sub, _ = self.paid()
        with self.settings(PADDLE_ENABLED=False):
            self.cancel(sub)
        job = self.cancel_job(sub)
        self.assertEqual((job.status, job.error_code), ('blocked', 'provider_not_qualified'))

    # --- Customer portal ---

    def test_portal_requires_fresh_session_and_is_not_cached(self):
        _, sub, _ = self.paid()
        portal = fixture('api-portal-session.json')
        with patch('billing.paddle.PaddleClient') as adapter:
            adapter.return_value.create_portal_session.return_value = portal
            stale = svc.portal(self.request(fresh=False), sub.pk)
            self.assertEqual((stale.status_code, json.loads(stale.content)['code']), (403, 'reauthentication_required'))
            adapter.return_value.create_portal_session.assert_not_called()
            response = svc.portal(self.request(), sub.pk)
            adapter.return_value.create_portal_session.assert_called_once_with(CTM, [SUB])
        self.assertEqual(response.status_code, 200)
        self.assertEqual(json.loads(response.content), {'url': portal['urls']['general']['overview'], 'expires': 'session'})
        self.assertEqual(response['Cache-Control'], 'private, no-store')
        from library.validation import validate_schema
        validate_schema(json.loads(response.content), 'PortalSession')
        # Never stored or logged: no audit event, receipt, job or webhook receipt holds the link (fix round 1).
        from core.models import AuditEvent, OperationReceipt
        url = portal['urls']['general']['overview']
        for model in (AuditEvent, OperationReceipt, OutboxJob, PaymentEvent, Subscription):
            with self.subTest(model=model.__name__):
                self.assertNotIn('customer-portal', json.dumps(list(model.objects.values()), default=str))
        with self.assertNoLogs(level='DEBUG'), patch('billing.paddle.PaddleClient') as adapter:
            adapter.return_value.create_portal_session.return_value = portal
            self.assertEqual(json.loads(svc.portal(self.request(), sub.pk).content)['url'], url)
        self.assertNotIn('customer-portal', json.dumps(list(AuditEvent.objects.values()), default=str))
        # Paddle answering for another customer, or with a non-HTTPS link, is refused.
        for bad in ({**portal, 'customer_id': 'ctm_01fixtureothercustomer0000'}, {**portal, 'urls': {'general': {'overview': 'http://x.example/'}}}):
            with patch('billing.paddle.PaddleClient') as adapter:
                adapter.return_value.create_portal_session.return_value = bad
                self.assertEqual(svc.portal(self.request(), sub.pk).status_code, 503)

    def test_portal_refuses_other_members_subscription(self):
        _, sub, _ = self.paid()
        other = member('portal-other@example.test', 'US')
        with patch('billing.paddle.PaddleClient') as adapter:
            response = svc.portal(self.request(other), sub.pk)
            adapter.assert_not_called()
        self.assertEqual(response.status_code, 404)

    def test_portal_unavailable_for_non_paddle_or_ended_subscription(self):
        _, sub, _ = self.paid()
        razorpay = Subscription.objects.create(user=self.user, plan=self.us['year'].billingplan, provider='razorpay', status='pending')
        with patch('billing.paddle.PaddleClient') as adapter:
            response = svc.portal(self.request(), razorpay.pk)
            self.assertEqual((response.status_code, json.loads(response.content)['code']), (409, 'portal_unavailable'))
            with self.settings(PADDLE_ENABLED=False):
                self.assertEqual(json.loads(svc.portal(self.request(), sub.pk).content)['code'], 'portal_unavailable')
            adapter.assert_not_called()

    def test_portal_route_is_mounted(self):
        from django.urls import resolve
        self.assertEqual(resolve(f'/api/v1/commerce/subscriptions/{uuid.uuid4()}/portal').func, svc.portal)

    # --- Refunds (C12: full only) ---

    def test_partial_paddle_refund_refused(self):
        order, _, payment = self.paid()
        _, body = request_refund(self.user, order.pk, uuid.uuid4(), 'other', 'Partial please')
        refund = Refund.objects.get(pk=body['refund_id'])
        with self.assertRaises(DomainError) as error:
            approve_refund(self.staff, refund.pk, payment.amount_minor - 33, refund.version, uuid.uuid4())
        self.assertEqual((error.exception.code, error.exception.status), ('refund_amount_must_be_full', 422))
        refund.refresh_from_db()
        self.assertEqual((refund.status, refund.amount_minor), ('requested', None))
        self.assertFalse(OutboxJob.objects.filter(dedupe_key=f'refund-submit:{refund.pk}').exists())

    def test_full_refund_creates_one_adjustment_and_revokes_on_approval(self):
        order, sub, payment = self.paid()
        refund = self.approved_refund(order, payment)
        job = OutboxJob.objects.get(dedupe_key=f'refund-submit:{refund.pk}')
        pending = adjustment(payment, 'pending_approval', refund=refund)
        with patch('billing.paddle.PaddleClient') as adapter:
            adapter.return_value.create_refund.return_value = pending
            run_due_jobs(limit=5)
            adapter.return_value.create_refund.assert_called_once()
            self.assertEqual(adapter.return_value.create_refund.call_args.args[0], order.provider_order_id)
        refund.refresh_from_db()
        job.refresh_from_db()
        # Paddle created it pending approval: never processed yet, access kept, polled GET-only.
        self.assertEqual((refund.status, refund.provider_refund_id, refund.processed_at), ('pending', pending['id'], None))
        self.assertEqual((job.status, job.error_code), ('pending', 'provider_confirmation_pending'))
        self.assertIsNone(Entitlement.objects.get(order=order).revoked_at)
        due_now(pk=job.pk)
        with patch('billing.paddle.PaddleClient') as adapter:
            adapter.return_value.get_adjustment.return_value = {**pending, 'status': 'approved'}
            adapter.return_value.get_subscription.return_value = sub_record(sub)
            adapter.return_value.cancel_subscription.return_value = scheduled(sub)
            run_due_jobs(limit=5)
            adapter.return_value.create_refund.assert_not_called()
            adapter.return_value.get_adjustment.assert_called_with(pending['id'])
            # The period-end cancel the refund requested runs through the Paddle cancel job (one POST).
            adapter.return_value.cancel_subscription.assert_called_once_with(SUB)
        refund.refresh_from_db()
        payment.refresh_from_db()
        order.refresh_from_db()
        sub.refresh_from_db()
        self.assertEqual(refund.status, 'processed')
        self.assertIsNotNone(refund.processed_at)
        # Task 10: Maison's earnings share of the refund, from the adjustment's payout_totals, for the revenue record.
        self.assertEqual((refund.payout_currency, refund.payout_earnings_minor, refund.share_estimated), ('USD', 344, False))
        self.assertFalse(OutboxJob.objects.filter(dedupe_key=f'refund-share-review:{refund.pk}').exists())
        self.assertEqual((payment.status, order.fulfillment_status), ('refunded', 'refunded'))
        self.assertIsNotNone(Entitlement.objects.get(order=order).revoked_at)
        self.assertTrue(sub.cancel_at_period_end)
        self.assertEqual(self.cancel_job(sub).payload['provider'], 'paddle')
        # No second refund can be proposed for a fully refunded Paddle payment.
        with self.assertRaises(DomainError) as error:
            request_refund(self.user, order.pk, uuid.uuid4(), 'other', 'Again')
        self.assertEqual(error.exception.code, 'refund_unavailable')

    def test_approved_refund_without_usable_payout_totals_still_revokes_and_flags_estimate(self):
        """Fix round 1 (review I1): Paddle documents payout_totals as nullable. An approved refund always revokes; an
        unusable share falls back to the payment's own payout earnings, flagged as estimated, with a staff review."""
        from .refunds import apply_refund_adjustment
        cases = {'null': {'payout_totals': None}, 'other_currency': {'payout_totals': {'currency_code': 'GBP', 'earnings': '344'}},
                 'malformed': {'payout_totals': {'currency_code': 'USD', 'earnings': '-344'}}}
        for name, changes in cases.items():
            with self.subTest(name):
                user = member(f'share-{name}@example.test', 'US')
                order, sub, payment = self.paid(user, sub_id='sub_' + uuid.uuid4().hex[:26])
                refund = self.approved_refund(order, payment, user)
                record = adjustment(payment, 'approved', refund=refund, **changes)
                self.assertEqual(apply_refund_adjustment(refund.pk, record)['status'], 'processed')
                refund.refresh_from_db(); payment.refresh_from_db(); order.refresh_from_db()
                self.assertEqual((refund.status, refund.payout_currency, refund.payout_earnings_minor, refund.share_estimated),
                                 ('processed', payment.payout_currency, payment.payout_earnings_minor, True))
                self.assertEqual((payment.status, order.fulfillment_status), ('refunded', 'refunded'))
                self.assertIsNotNone(Entitlement.objects.get(order=order).revoked_at)
                review = OutboxJob.objects.get(dedupe_key=f'refund-share-review:{refund.pk}')
                self.assertEqual((review.kind, review.payload['reason'], review.payload['adjustment_id']), ('refund_review', 'refund_share_estimated', record['id']))
                self.assertNotIn('refund_id', review.payload)  # a review for staff: the worker never re-runs the refund

    def test_refund_after_unknown_create_reconciles_by_get(self):
        order, _, payment = self.paid()
        refund = self.approved_refund(order, payment)
        job = OutboxJob.objects.get(dedupe_key=f'refund-submit:{refund.pk}')
        unknown = DomainError('provider_outcome_unknown', 'Merchant outcome is unknown; reconciliation is pending.', 503)
        with patch('billing.paddle.PaddleClient') as adapter:
            adapter.return_value.create_refund.side_effect = unknown
            adapter.return_value.list_adjustments.return_value = []
            run_due_jobs(limit=5)
            due_now(pk=job.pk)
            run_due_jobs(limit=5)  # Nothing in Paddle names this refund: blocked, never a second POST.
            self.assertEqual(adapter.return_value.create_refund.call_count, 1)
        job.refresh_from_db()
        self.assertEqual((job.status, job.error_code), ('blocked', 'awaiting_resolution'))
        # The adjustment shows up (webhook): the refund job reconciles it, still without a POST.
        found = adjustment(payment, 'pending_approval', refund=refund)
        adjustment_event(found['id'], 'adjustment.created')
        with patch('billing.paddle.PaddleClient') as adapter:
            adapter.return_value.get_adjustment.return_value = found
            adapter.return_value.list_adjustments.return_value = [found]
            run_due_jobs(limit=5)
            adapter.return_value.create_refund.assert_not_called()
        refund.refresh_from_db()
        self.assertEqual((refund.status, refund.provider_refund_id), ('pending', found['id']))

    def test_rejected_adjustment_keeps_access(self):
        order, _, payment = self.paid()
        refund = self.approved_refund(order, payment)
        pending = adjustment(payment, 'pending_approval', refund=refund)
        with patch('billing.paddle.PaddleClient') as adapter:
            adapter.return_value.create_refund.return_value = pending
            run_due_jobs(limit=5)
        adjustment_event(pending['id'])  # adjustment.updated: Paddle rejected it.
        with patch('billing.paddle.PaddleClient') as adapter:
            adapter.return_value.get_adjustment.return_value = {**pending, 'status': 'rejected'}
            OutboxJob.objects.filter(dedupe_key=f'refund-submit:{refund.pk}').update(not_before=timezone.now() + timedelta(days=1))
            run_due_jobs(limit=5)
        refund.refresh_from_db()
        payment.refresh_from_db()
        order.refresh_from_db()
        self.assertEqual((refund.status, payment.status, order.fulfillment_status), ('failed', 'captured', 'granted'))
        entitlement = Entitlement.objects.get(order=order)
        self.assertEqual((entitlement.revoked_at, entitlement.status), (None, 'active'))
        self.assertEqual(PaymentEvent.objects.get(event_type='adjustment.updated').status, 'applied')

    def test_mismatched_adjustment_is_never_applied(self):
        order, _, payment = self.paid()
        refund = self.approved_refund(order, payment)
        for bad in (dict(type='partial'), dict(totals={**adjustment(payment)['totals'], 'total': '100'}), dict(transaction_id=new_txn_id())):
            with self.subTest(bad=bad), patch('billing.paddle.PaddleClient') as adapter:
                Refund.objects.filter(pk=refund.pk).update(provider_refund_id=None)
                OutboxJob.objects.filter(dedupe_key=f'refund-submit:{refund.pk}').update(status='pending', not_before=timezone.now(), payload={'refund_id': str(refund.pk)})
                adapter.return_value.create_refund.return_value = adjustment(payment, refund=refund, **bad)
                run_due_jobs(limit=5)
                refund.refresh_from_db()
                self.assertEqual(refund.status, 'approved')
        self.assertIsNone(Entitlement.objects.get(order=order).revoked_at)

    # --- Chargebacks and dashboard adjustments ---

    def chargeback(self, payment):
        record = adjustment(payment, 'approved', action='chargeback')
        adjustment_event(record['id'], 'adjustment.created')
        return record

    def test_chargeback_adjustment_revokes_and_reviews(self):
        order, sub, payment = self.paid()
        chargeback = self.chargeback(payment)
        canceled = sub_record(sub, 'canceled', scheduled_change=None, canceled_at=timezone.now().isoformat())
        with patch('billing.paddle.PaddleClient') as adapter:
            adapter.return_value.get_adjustment.return_value = chargeback
            adapter.return_value.get_subscription.return_value = sub_record(sub)
            adapter.return_value.cancel_subscription.return_value = canceled
            run_due_jobs(limit=5)
            adapter.return_value.get_adjustment.assert_called_once_with(chargeback['id'])
            # Root ruling (fix round 1): the disputed subscription is cancelled in Paddle immediately, once.
            adapter.return_value.cancel_subscription.assert_called_once_with(SUB, effective_from='immediately')
        order.refresh_from_db()
        self.assertEqual(order.fulfillment_status, 'review')
        self.assertIsNotNone(Entitlement.objects.get(order=order).revoked_at)
        review = OutboxJob.objects.get(dedupe_key=f"paddle-adjustment:{chargeback['id']}")
        self.assertEqual((review.kind, review.payload['reason'], review.payload['payment_id']), ('refund_reconcile', 'chargeback', str(payment.pk)))
        self.assertEqual(PaymentEvent.objects.get(event_type='adjustment.created').status, 'applied')
        sub.refresh_from_db()
        self.assertIsNotNone(sub.disputed_at)
        self.assertTrue(sub.cancel_at_period_end)
        self.assertEqual((sub.status, sub.provider_status), ('cancelled', 'canceled'))
        dispute = OutboxJob.objects.get(dedupe_key=f'subscription.cancel:dispute:{sub.pk}')
        self.assertEqual((dispute.status, dispute.payload['effective_from'], dispute.result['provider_status']), ('done', 'immediately', 'canceled'))

    def test_renewal_after_chargeback_grants_nothing(self):
        order, sub, payment = self.paid()
        chargeback = self.chargeback(payment)
        with patch('billing.paddle.PaddleClient') as adapter:
            adapter.return_value.get_adjustment.return_value = chargeback
            adapter.return_value.get_subscription.return_value = sub_record(sub)
            adapter.return_value.cancel_subscription.side_effect = locked_renewal()  # Paddle refuses: F26 retry later
            run_due_jobs(limit=5)
        sub.refresh_from_db()
        self.assertEqual((sub.status, bool(sub.disputed_at)), ('active', True))
        dispute = OutboxJob.objects.get(dedupe_key=f'subscription.cancel:dispute:{sub.pk}')
        self.assertEqual(dispute.status, 'pending')
        self.assertGreaterEqual(dispute.not_before, timezone.now() + timedelta(minutes=29))
        self.assertFalse(dispute.payload['provider_cancel_attempted'])
        # The renewal Paddle still charged (webhook): recorded for refund review, never granted.
        renewal_id = new_txn_id()
        receive_event({'event_id': event_id(), 'event_type': 'transaction.completed', 'occurred_at': timezone.now().isoformat(),
                       'notification_id': 'ntf_01fixture', 'data': {'id': renewal_id}}, 'd' * 64)
        with patch('billing.paddle.PaddleClient') as adapter:
            adapter.return_value.get_transaction.return_value = completed_txn(order, id=renewal_id, origin='subscription_recurring', start=sub.paid_through)
            run_due_jobs(limit=5)
        cycle = Order.objects.get(kind='renewal')
        self.assertEqual((cycle.status, cycle.fulfillment_status), ('paid', 'review'))
        self.assertIn('disputed', OutboxJob.objects.get(kind='refund_reconcile', payload__order_id=str(cycle.id)).payload['reason'])
        self.assertFalse(Entitlement.objects.filter(order=cycle).exists())
        self.assertFalse(Entitlement.objects.filter(user=self.user, revoked_at=None).exists())
        # The retry after the locked window cancels immediately.
        due_now(pk=dispute.pk)
        with patch('billing.paddle.PaddleClient') as adapter:
            adapter.return_value.get_subscription.return_value = sub_record(sub)
            adapter.return_value.cancel_subscription.return_value = sub_record(sub, 'canceled', scheduled_change=None)
            run_due_jobs(limit=5)
            adapter.return_value.cancel_subscription.assert_called_once_with(SUB, effective_from='immediately')
        sub.refresh_from_db()
        self.assertEqual(sub.status, 'cancelled')
        # The dispute mark is permanent in the database.
        from django.db import IntegrityError, transaction
        with self.assertRaises(IntegrityError), transaction.atomic():
            Subscription.objects.filter(pk=sub.pk).update(disputed_at=None)

    def test_cancel_effective_from_is_bounded(self):
        from .test_paddle_checkout import RealPaddleClient
        with patch.object(RealPaddleClient, '_object', return_value={}) as sent:
            client = RealPaddleClient()
            client.cancel_subscription(SUB)
            client.cancel_subscription(SUB, effective_from='immediately')
            self.assertEqual([call.args[2] for call in sent.call_args_list],
                             [{'effective_from': 'next_billing_period'}, {'effective_from': 'immediately'}])
            with self.assertRaises(DomainError) as error:
                client.cancel_subscription(SUB, effective_from='tomorrow')
            self.assertEqual(error.exception.code, 'invalid_provider_request')
            self.assertEqual(sent.call_count, 2)

    def foreign_on_member_order(self):
        order, sub, own = self.paid()
        foreign_id = new_txn_id()
        self.pay(order, completed_txn(order, id=foreign_id, subscription_id='sub_01fixtureforeign0000000000'))
        return order, sub, own, Payment.objects.get(provider_payment_id=foreign_id)

    def test_refunding_a_stray_foreign_payment_leaves_member_access(self):
        order, sub, own, foreign = self.foreign_on_member_order()
        # The member's refund request defaults to the order's own payment, never the stray one.
        _, body = request_refund(self.user, order.pk, uuid.uuid4(), 'other', 'Refund mine')
        self.assertEqual(Refund.objects.get(pk=body['refund_id']).payment_id, own.pk)
        Refund.objects.filter(pk=body['refund_id']).update(status='rejected')
        # Staff refund the stray payment: only its own (absent) grant is touched.
        stray = Refund.objects.create(payment=foreign, operation_id=uuid.uuid4(), proposed_amount_minor=foreign.amount_minor, amount_minor=foreign.amount_minor,
                                      currency=foreign.currency, reason='foreign_transaction', status='approved', approved_by=self.staff, approved_at=timezone.now())
        from .refunds import apply_refund_adjustment
        result = apply_refund_adjustment(stray.pk, adjustment(foreign, 'approved', refund=stray))
        self.assertEqual((result['status'], result['period_end_cancel_requested']), ('processed', False))
        foreign.refresh_from_db(); own.refresh_from_db(); order.refresh_from_db(); sub.refresh_from_db()
        self.assertEqual((foreign.status, own.status, order.fulfillment_status), ('refunded', 'captured', 'granted'))
        self.assertIsNone(Entitlement.objects.get(order=order).revoked_at)
        self.assertFalse(sub.cancel_at_period_end)
        self.assertFalse(OutboxJob.objects.filter(dedupe_key__startswith=f'subscription.cancel:{sub.pk}').exists())
        # A chargeback by the foreign payer does not touch the member either.
        record = self.chargeback(foreign)
        with patch('billing.paddle.PaddleClient') as adapter:
            adapter.return_value.get_adjustment.return_value = record
            run_due_jobs(limit=5)
            adapter.return_value.cancel_subscription.assert_not_called()
        sub.refresh_from_db(); order.refresh_from_db()
        self.assertEqual((sub.disputed_at, sub.cancel_at_period_end, order.fulfillment_status), (None, False, 'granted'))
        self.assertIsNone(Entitlement.objects.get(order=order).revoked_at)
        self.assertTrue(OutboxJob.objects.filter(dedupe_key=f"paddle-adjustment:{record['id']}", payload__reason='chargeback').exists())

    def test_refunding_the_latest_period_revokes_only_that_grant(self):
        order, sub, first = self.paid()
        renewal_id = new_txn_id()
        apply_transaction(completed_txn(order, id=renewal_id, origin='subscription_recurring', start=sub.paid_through), event_id=None, event_hash=None)
        cycle = Order.objects.get(kind='renewal')
        renewal = Payment.objects.get(order=cycle)
        # An earlier period's refund revokes that grant only and keeps the agreement running.
        refund = self.approved_refund(order, first)
        from .refunds import apply_refund_adjustment
        self.assertFalse(apply_refund_adjustment(refund.pk, adjustment(first, 'approved', refund=refund))['period_end_cancel_requested'])
        self.assertIsNotNone(Entitlement.objects.get(grant_key=f'paddle-txn:{first.provider_payment_id}').revoked_at)
        self.assertIsNone(Entitlement.objects.get(grant_key=f'paddle-txn:{renewal_id}').revoked_at)
        sub.refresh_from_db()
        self.assertFalse(sub.cancel_at_period_end)
        # The latest period's refund revokes its grant and requests period-end cancellation.
        latest = self.approved_refund(cycle, renewal)
        self.assertTrue(apply_refund_adjustment(latest.pk, adjustment(renewal, 'approved', refund=latest))['period_end_cancel_requested'])
        self.assertIsNotNone(Entitlement.objects.get(grant_key=f'paddle-txn:{renewal_id}').revoked_at)
        sub.refresh_from_db()
        self.assertTrue(sub.cancel_at_period_end)
        self.assertEqual(self.cancel_job(sub).payload.get('effective_from'), None)  # period end, not immediate

    def test_dashboard_refund_and_chargeback_warning_go_to_review_without_revoking(self):
        order, _, payment = self.paid()
        for action, kwargs in (('refund', {'type': 'partial'}), ('chargeback_warning', {})):
            record = adjustment(payment, 'approved', action=action, **kwargs)
            adjustment_event(record['id'])
            with patch('billing.paddle.PaddleClient') as adapter:
                adapter.return_value.get_adjustment.return_value = record
                run_due_jobs(limit=5)
            self.assertTrue(OutboxJob.objects.filter(dedupe_key=f"paddle-adjustment:{record['id']}", payload__reason='provider_adjustment:' + action).exists())
        self.assertIsNone(Entitlement.objects.get(order=order).revoked_at)
        self.assertFalse(Refund.objects.exists())

    def test_waiting_adjustment_receipts_are_requeued(self):
        import importlib
        from django.apps import apps
        migration = importlib.import_module('billing.migrations.0020_requeue_paddle_adjustments')
        adjustment_event('adj_01fixtureusrefund000000000')
        adjustment_event_job = OutboxJob.objects.get(payload__event_type='adjustment.updated')
        OutboxJob.objects.filter(pk=adjustment_event_job.pk).update(status='blocked', error_code='handler_not_enabled')
        migration.requeue_waiting_adjustments(apps, None)
        adjustment_event_job.refresh_from_db()
        self.assertEqual((adjustment_event_job.status, adjustment_event_job.error_code), ('pending', ''))

    # --- Task 5 review carry-overs ---

    def test_unbound_subscription_is_cancelled_and_renewals_go_to_review(self):
        """Minor 5: a first payment in review leaves a Paddle subscription Maison never bound; it is cancelled at period end
        and a renewal charge is recorded for refund review, never granted."""
        order = self.bought()
        self.pay(order, completed_txn(order, country='GB'))
        order.refresh_from_db()
        self.assertEqual(order.fulfillment_status, 'review')
        self.assertFalse(Subscription.objects.exists())
        first = Payment.objects.get(order=order)
        orphan = OutboxJob.objects.get(dedupe_key=f'paddle.orphan_cancel:{SUB}:{first.pk}')
        self.assertEqual((orphan.status, orphan.payload['provider_resource_id'], orphan.payload['provider_customer_id']), ('pending', SUB, CTM))
        record = sub_record(SUB)
        cancelled = copy.deepcopy(fixture('api-subscription-us-cancel-scheduled.json'))
        cancelled.update(id=SUB, customer_id=CTM)
        with patch('billing.paddle.PaddleClient') as adapter:
            adapter.return_value.get_subscription.return_value = record
            adapter.return_value.cancel_subscription.return_value = cancelled
            run_due_jobs(limit=5)
            adapter.return_value.cancel_subscription.assert_called_once_with(SUB)
        orphan.refresh_from_db()
        self.assertEqual((orphan.status, orphan.result['cycle_end_request_accepted']), ('done', True))
        # A renewal still arrives (e.g. charged before the cancellation landed): recorded, reviewed, never granted.
        renewal_id = new_txn_id()
        renewal = completed_txn(order, id=renewal_id, origin='subscription_recurring', custom_data=None)
        result = apply_transaction(renewal, event_id=None, event_hash=None)
        self.assertEqual(result['order_id'], str(order.id))
        self.assertEqual(apply_transaction(renewal, event_id=None, event_hash=None)['duplicate'], True)
        charge = Payment.objects.get(provider_payment_id=renewal_id)
        self.assertEqual(charge.order_id, order.pk)
        self.assertTrue(OutboxJob.objects.filter(kind='refund_reconcile', payload__payment_id=str(charge.pk), payload__reason='unbound_subscription_renewal').exists())
        self.assertFalse(Entitlement.objects.exists())
        self.assertFalse(Order.objects.filter(kind='renewal').exists())
        with patch('billing.paddle.PaddleClient') as adapter:
            adapter.return_value.get_subscription.return_value = cancelled
            run_due_jobs(limit=5)  # Already scheduled in Paddle: GET only.
            adapter.return_value.cancel_subscription.assert_not_called()
        # A renewal naming another customer is not attached to this member's order.
        with self.assertRaises(DomainError) as error:
            apply_transaction(completed_txn(order, id=new_txn_id(), origin='subscription_recurring', customer_id='ctm_01fixtureothercustomer0000'),
                              event_id=None, event_hash=None)
        self.assertEqual(error.exception.code, 'awaiting_resolution')

    def test_second_subscription_in_review_is_cancelled(self):
        """The one-running-subscription rule (Task 5 fix): the second Paddle subscription is stopped, not left renewing."""
        first = self.bought()
        second = self.bought()  # both open before either is paid
        self.pay(first, completed_txn(first))
        other_sub = 'sub_01fixtureussecond000000000'
        self.pay(second, completed_txn(second, subscription_id=other_sub))
        payment = Payment.objects.get(order=second)
        self.assertTrue(OutboxJob.objects.filter(dedupe_key=f'paddle.orphan_cancel:{other_sub}:{payment.pk}').exists())
        self.assertFalse(OutboxJob.objects.filter(dedupe_key__startswith=f'paddle.orphan_cancel:{SUB}').exists())

    def test_renewal_without_address_fails_closed(self):
        """Minor 3: a renewal with no address goes to review, as a first payment does."""
        order, sub, _ = self.paid()
        renewal = completed_txn(order, id=new_txn_id(), origin='subscription_recurring', start=sub.paid_through, address=None)
        result = apply_transaction(renewal, event_id=None, event_hash=None)
        self.assertEqual(result['fulfillment_status'], 'review')
        cycle = Order.objects.get(kind='renewal')
        self.assertFalse(Entitlement.objects.filter(order=cycle).exists())
        self.assertIn('country', OutboxJob.objects.get(kind='refund_reconcile', payload__order_id=str(cycle.id)).payload['reason'])

    def test_foreign_transaction_does_not_mark_order_paid(self):
        """Minor 4: another completed transaction whose custom_data names this order is recorded for review; the order
        stays payable and the member's own transaction is still granted."""
        order = self.bought()
        foreign_id = new_txn_id()
        result = apply_transaction(completed_txn(order, id=foreign_id, subscription_id='sub_01fixtureforeign0000000000'), event_id=None, event_hash=None)
        self.assertIs(result['foreign'], True)
        order.refresh_from_db()
        self.assertEqual((order.status, order.fulfillment_status, order.paid_at), ('created', 'pending', None))
        foreign = Payment.objects.get(provider_payment_id=foreign_id)
        self.assertEqual(OutboxJob.objects.get(kind='refund_reconcile', payload__payment_id=str(foreign.pk)).payload['reason'], 'foreign_transaction')
        self.assertTrue(OutboxJob.objects.filter(dedupe_key__startswith='paddle.orphan_cancel:sub_01fixtureforeign').exists())
        self.assertEqual(self.pay(order, completed_txn(order))['fulfillment_status'], 'granted')
        self.assertEqual(Entitlement.objects.filter(order=order).count(), 1)

    def test_credit_funded_transaction_goes_to_review(self):
        """Minor 7: a transaction paid partly or wholly by Paddle credit is never granted as a paid period."""
        for changes in ({'credit': '432', 'grand_total': '0'}, {'grand_total': '400'}, {'balance': '32'}):
            with self.subTest(changes=changes):
                user = member(f'credit-{len(Order.objects.all())}@example.test', 'US')
                order = self.bought(user)
                txn = completed_txn(order, subscription_id='sub_' + uuid.uuid4().hex[:26])
                txn['details']['totals'].update(changes)
                self.assertEqual(self.pay(order, txn)['fulfillment_status'], 'review')
                self.assertIn('credit', OutboxJob.objects.get(kind='refund_reconcile', payload__order_id=str(order.id)).payload['reason'])
                self.assertFalse(Entitlement.objects.filter(user=user).exists())

    def test_create_echo_mismatch_is_refused(self):
        """Minor 2: Paddle's create-transaction answer must echo the price, customer and custom_data Maison sent."""
        cases = {
            'price': lambda txn: txn['items'][0]['price'].update(id=PRICE_IDS['pass-us-year']),
            'customer': lambda txn: txn.update(customer_id='ctm_01fixtureothercustomer0000'),
            'custom_data': lambda txn: txn.update(custom_data={**txn['custom_data'], 'maison_order_id': str(uuid.uuid4())}),
            'member': lambda txn: txn.update(custom_data={**txn['custom_data'], 'maison_user': str(uuid.uuid4())}),
            'currency': lambda txn: txn.update(currency_code='GBP'),
        }
        for name, change in cases.items():
            with self.subTest(name=name):
                order = self.create()
                txn_id = new_txn_id()

                def configure(paddle, change=change, txn_id=txn_id):
                    def answer(sent, ctm, pri):
                        txn = created_txn(sent, ctm, pri, txn_id)
                        change(txn)
                        return txn
                    paddle.create_transaction.side_effect = answer
                with self.assertRaises(DomainError) as error:
                    self.run_checkout(order, client=configure, txn_id=txn_id)
                self.assertEqual(error.exception.code, 'provider_identity_mismatch')
                self.assertIsNone(order.provider_order_id)
                self.assertFalse(Order.objects.filter(provider_order_id=txn_id).exists())
