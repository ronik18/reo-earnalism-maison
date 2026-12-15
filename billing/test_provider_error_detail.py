"""Razorpay's short public refusal reason is kept for operators (owner request, 9 Dec 2026); other providers stay private."""
import json
import uuid
from unittest.mock import patch

from django.test import SimpleTestCase, TestCase
from django.utils import timezone

from core.api import DomainError
from core.jobs import run_due_jobs
from core.models import OutboxJob
from . import provider_http
from .test_paddle_client import Transport

REFUSAL = {'error': {'code': 'BAD_REQUEST_ERROR', 'description': 'The refund amount provided is greater than amount captured',
                     'source': 'business', 'step': 'refund_initiation', 'reason': 'input_validation_failed', 'field': 'amount',
                     'metadata': {'secret': 'never-kept'}}}


def refuse(host, body, status=400):
    with Transport(status=status, body=body), patch('billing.provider_http.ssl.create_default_context'), \
            SimpleTestCase().assertRaises(DomainError) as caught:
        provider_http.request_json(host, 'POST', '/v1/payments/pay_X/refund', {'amount': 1}, {})
    return caught.exception


class ProviderErrorDetailTests(SimpleTestCase):
    def test_razorpay_refusal_keeps_only_the_short_public_fields(self):
        error = refuse('api.razorpay.com', REFUSAL)
        self.assertEqual((error.code, error.provider_http_status, error.provider_error_code), ('provider_request_failed', 400, 'BAD_REQUEST_ERROR'))
        self.assertEqual(error.provider_error_detail, {'description': 'The refund amount provided is greater than amount captured',
                         'reason': 'input_validation_failed', 'field': 'amount', 'source': 'business', 'step': 'refund_initiation'})
        self.assertNotIn('never-kept', json.dumps(error.provider_error_detail))
        self.assertNotIn('greater than', str(error))  # the API-facing message is unchanged

    def test_values_are_printable_and_capped(self):
        error = refuse('api.razorpay.com', {'error': {'description': 'a\x00b\nc' + 'x' * 400, 'reason': 5, 'field': ''}})
        self.assertEqual(set(error.provider_error_detail), {'description'})
        self.assertEqual(len(error.provider_error_detail['description']), 200)
        self.assertTrue(error.provider_error_detail['description'].startswith('abcx'))

    def test_no_detail_when_the_body_has_none(self):
        for body in [{'error': 'flat'}, {'other': 1}, {'error': {'code': 'X'}}]:
            self.assertIsNone(refuse('api.razorpay.com', body).provider_error_detail, body)

    def test_other_providers_never_expose_detail(self):
        for host in ['api.paddle.com', 'sandbox-api.paddle.com', 'api.xendit.co']:
            self.assertIsNone(refuse(host, REFUSAL).provider_error_detail, host)


class JobRecordsRejectionTests(TestCase):
    def run_failing(self, error):
        job = OutboxJob.objects.create(kind='refund_reconcile', dedupe_key=str(uuid.uuid4()), payload={'refund_id': str(uuid.uuid4())}, not_before=timezone.now())
        with patch('billing.refunds.process_refund_job', side_effect=error):
            run_due_jobs(limit=1, max_seconds=5)
        job.refresh_from_db()
        return job

    def test_a_rejected_provider_request_is_recorded_on_the_job(self):
        error = DomainError('provider_request_failed', 'x', 422)
        error.provider_http_status, error.provider_error_code, error.provider_error_detail = 400, 'BAD_REQUEST_ERROR', {'description': 'why'}
        job = self.run_failing(error)
        self.assertEqual((job.status, job.error_code), ('pending', 'provider_request_failed'))
        self.assertEqual(job.result, {'provider_http_status': 400, 'provider_error_code': 'BAD_REQUEST_ERROR', 'provider_error_detail': {'description': 'why'}})

    def test_other_failures_leave_the_result_untouched(self):
        for error in [DomainError('awaiting_resolution', 'x', 409), RuntimeError('boom')]:
            self.assertEqual(self.run_failing(error).result, {})
