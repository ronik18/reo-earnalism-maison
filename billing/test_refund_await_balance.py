"""A refund Razorpay rejects for lack of balance waits and retries; every other refusal keeps its fail-closed handling."""
from datetime import timedelta
from unittest.mock import patch
from django.test import TestCase, override_settings
from django.utils import timezone
from core.api import DomainError
from core.jobs import run_due_jobs
from core.models import OutboxJob
from .refunds import process_refund_job
from . import test_refund_worker as worker

BALANCE_TEXT = 'Your account does not have enough balance to carry out the refund operation.'


def rejection(description, status=400, code='BAD_REQUEST_ERROR'):
    error = DomainError('provider_request_failed', 'Provider request failed.', 422)
    error.provider_http_status = status
    error.provider_error_code = code
    error.provider_error_detail = {'description': description} if description else None
    return error


@override_settings(RAZORPAY_ENABLED=True, RAZORPAY_MODE='test', RAZORPAY_KEY_ID='rzp_test_fixture', RAZORPAY_KEY_SECRET='fixture', MERCHANT_ENTITY_CONFIG_VERSION='fixture')
class RefundAwaitBalanceTests(TestCase):
    setUp = worker.RefundWorkerTests.setUp
    order = worker.RefundWorkerTests.order
    facts = worker.RefundWorkerTests.facts
    razorpay_order = worker.RefundWorkerTests.razorpay_order
    approved = worker.RefundWorkerTests.approved
    response = worker.RefundWorkerTests.response

    def test_balance_rejection_waits_then_refunds_once_balance_is_there(self):
        order, row, job = self.approved()
        with patch('billing.refunds.RazorpayClient') as provider:
            provider.return_value.create_refund.side_effect = rejection(BALANCE_TEXT)
            waiting = process_refund_job(job)
            self.assertTrue(waiting['awaiting_balance'])
            self.assertEqual(waiting['status'], 'approved')
            job.refresh_from_db()
            self.assertFalse(job.payload.get('provider_refund_create_attempted'))
            self.assertTrue(job.payload['awaiting_balance_since'])
            row.refresh_from_db()
            self.assertIsNone(row.provider_refund_id)
            self.assertEqual(row.status, 'approved')
            self.assertIsNone(order.entitlements.get().revoked_at)
            # Balance topped up: the next pass posts again and the refund completes exactly once.
            provider.return_value.create_refund.side_effect = None
            provider.return_value.create_refund.return_value = self.response(row)
            self.assertEqual(process_refund_job(job)['status'], 'processed')
            self.assertEqual(provider.return_value.create_refund.call_count, 2)
            provider.return_value.find_refund.assert_not_called()
        self.assertIsNotNone(order.entitlements.get().revoked_at)

    def test_worker_keeps_the_job_pending_with_a_named_reason_and_a_bounded_delay(self):
        order, row, job = self.approved()
        OutboxJob.objects.filter(pk=job.pk).update(not_before=timezone.now() - timedelta(seconds=1))
        with patch('billing.refunds.RazorpayClient') as provider:
            provider.return_value.create_refund.side_effect = rejection(BALANCE_TEXT)
            run_due_jobs(limit=1, max_seconds=5)
        job.refresh_from_db()
        self.assertEqual(job.status, 'pending')
        self.assertEqual(job.error_code, 'refund_awaiting_balance')
        self.assertEqual(job.attempts, 0)
        self.assertGreater(job.not_before, timezone.now() + timedelta(minutes=10))
        self.assertTrue(job.result['awaiting_balance'])

    def test_unrecognised_400_stays_fail_closed_and_is_never_reposted(self):
        # Razorpay's refusal of pay_U9rF1tbeZ8cBe4 carried only "invalid request sent": that is not read as a balance problem.
        order, row, job = self.approved()
        with patch('billing.refunds.RazorpayClient') as provider:
            provider.return_value.create_refund.side_effect = rejection('invalid request sent')
            with self.assertRaises(DomainError) as error:
                process_refund_job(job)
            self.assertEqual(error.exception.code, 'provider_request_failed')
            job.refresh_from_db()
            self.assertTrue(job.payload['provider_refund_create_attempted'])
            provider.return_value.find_refund.return_value = None
            with self.assertRaises(DomainError) as again:
                process_refund_job(job)
            self.assertEqual(again.exception.code, 'awaiting_resolution')
            provider.return_value.create_refund.assert_called_once()

    def assert_stays_fail_closed(self, failure):
        order, row, job = self.approved()
        with patch('billing.refunds.RazorpayClient') as provider:
            provider.return_value.create_refund.side_effect = failure
            with self.assertRaises(DomainError) as error:
                process_refund_job(job)
            self.assertEqual(error.exception.code, 'provider_request_failed')
            job.refresh_from_db()
            self.assertTrue(job.payload['provider_refund_create_attempted'])

    def test_balance_wording_is_not_trusted_on_a_server_error(self):
        self.assert_stays_fail_closed(rejection(BALANCE_TEXT, status=500, code='SERVER_ERROR'))

    def test_balance_wording_is_not_trusted_under_another_error_code(self):
        self.assert_stays_fail_closed(rejection(BALANCE_TEXT, status=400, code='GATEWAY_ERROR'))

    def test_a_rejection_without_detail_is_not_a_balance_wait(self):
        self.assert_stays_fail_closed(rejection(None))

    def test_waiting_stops_after_seven_days_for_staff_review_without_a_provider_call(self):
        order, row, job = self.approved()
        stale = (timezone.now() - timedelta(days=7, minutes=1)).isoformat()
        job.payload = {**job.payload, 'awaiting_balance_since': stale}
        job.save(update_fields=['payload'])
        with patch('billing.refunds.RazorpayClient') as provider:
            with self.assertRaises(DomainError) as error:
                process_refund_job(job)
            self.assertEqual(error.exception.code, 'refund_review_required')
            provider.assert_not_called()
