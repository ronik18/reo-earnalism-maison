"""Signed Paddle webhook intake (spec 4.4, C11). Synthetic signed bodies; never contacts Paddle."""
import hashlib
import hmac
import json
import time
from pathlib import Path
from unittest.mock import patch

from django.test import SimpleTestCase, TestCase, override_settings

from core.api import DomainError
from core.models import OutboxJob
from .checkout import process_payment_event
from .models import Entitlement, Payment, PaymentEvent
from .paddle_webhooks import receive_event, verify_signature

FIXTURES = Path(__file__).resolve().parent / 'fixtures' / 'paddle'
SECRET = 'pdl_ntfset_fixture_current'
PREVIOUS = 'pdl_ntfset_fixture_previous'
SANDBOX = dict(PADDLE_ENABLED=True, PADDLE_ENV='sandbox', PADDLE_API_KEY='pdl_sdbx_apikey_fixture', PADDLE_CLIENT_TOKEN='test_fixturetoken',
               PADDLE_WEBHOOK_SECRETS=(SECRET, PREVIOUS))


def fixture_bytes(name):
    return json.dumps(json.loads((FIXTURES / name).read_text()), separators=(',', ':')).encode()


def sign(raw, ts, secret=SECRET):
    return hmac.new(secret.encode(), f'{ts}:'.encode() + raw, hashlib.sha256).hexdigest()


def code(callable_, *args):
    try:
        callable_(*args)
    except DomainError as error:
        return error.code
    return None


class SignatureTests(SimpleTestCase):
    raw = fixture_bytes('event-transaction-completed.json')
    now = 1796083200

    def test_valid_signature_accepted(self):
        self.assertIsNone(code(verify_signature, self.raw, f'ts={self.now};h1={sign(self.raw, self.now)}', (SECRET,), self.now))
        self.assertIsNone(code(verify_signature, self.raw, f'ts={self.now - 300};h1={sign(self.raw, self.now - 300)}', (SECRET,), self.now))

    def test_any_h1_during_rotation_accepted(self):
        header = f'ts={self.now};h1={"0" * 64};h1={sign(self.raw, self.now)}'
        self.assertIsNone(code(verify_signature, self.raw, header, (SECRET,), self.now))
        self.assertIsNone(code(verify_signature, self.raw, f'ts={self.now};h1=bad;h1={sign(self.raw, self.now)}', (SECRET,), self.now))

    def test_previous_secret_accepted(self):
        header = f'ts={self.now};h1={sign(self.raw, self.now, PREVIOUS)}'
        self.assertIsNone(code(verify_signature, self.raw, header, (SECRET, PREVIOUS), self.now))
        self.assertEqual(code(verify_signature, self.raw, header, (SECRET,), self.now), 'invalid_webhook_signature')

    def test_tampered_body_rejected(self):
        header = f'ts={self.now};h1={sign(self.raw, self.now)}'
        self.assertEqual(code(verify_signature, self.raw.replace(b'432', b'431'), header, (SECRET,), self.now), 'invalid_webhook_signature')
        # The timestamp is part of the signed payload: moving it breaks the signature.
        self.assertEqual(code(verify_signature, self.raw, f'ts={self.now + 1};h1={sign(self.raw, self.now)}', (SECRET,), self.now),
                         'invalid_webhook_signature')
        self.assertEqual(code(verify_signature, self.raw, f'ts={self.now};h1={sign(self.raw, self.now).upper()}', (SECRET,), self.now),
                         'invalid_webhook_signature')

    def test_timestamp_outside_300s_rejected(self):
        for ts in [self.now - 301, self.now + 301]:
            with self.subTest(ts=ts):
                self.assertEqual(code(verify_signature, self.raw, f'ts={ts};h1={sign(self.raw, ts)}', (SECRET,), self.now),
                                 'webhook_timestamp_out_of_range')

    def test_missing_header_rejected(self):
        good = sign(self.raw, self.now)
        for header in [None, '', f'h1={good}', f'ts={self.now}', f'ts=abc;h1={good}', f'ts={self.now};ts={self.now};h1={good}', 'x' * 2000]:
            with self.subTest(header=header):
                self.assertEqual(code(verify_signature, self.raw, header, (SECRET,), self.now), 'invalid_webhook')
        self.assertEqual(code(verify_signature, b'x' * 1048577, f'ts={self.now};h1={good}', (SECRET,), self.now), 'invalid_webhook')
        for secrets in [(), ('',), ('a', 'b', 'c')]:
            with self.subTest(secrets=secrets):
                self.assertEqual(code(verify_signature, self.raw, f'ts={self.now};h1={good}', secrets, self.now), 'provider_not_enabled')


@override_settings(**SANDBOX)
class WebhookIntakeTests(TestCase):
    def send(self, raw, ts=None, secret=SECRET, header=None):
        ts = int(time.time()) if ts is None else ts
        header = header if header is not None else f'ts={ts};h1={sign(raw, ts, secret)}'
        return self.client.post('/api/v1/webhooks/paddle', raw, content_type='application/json', HTTP_PADDLE_SIGNATURE=header)

    def test_valid_signed_event_is_received_and_queued(self):
        raw = fixture_bytes('event-transaction-completed.json')
        response = self.send(raw)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {'received': True, 'duplicate': False})
        event = PaymentEvent.objects.get()
        self.assertEqual((event.provider, event.provider_event_id, event.event_type, event.status),
                         ('paddle', 'evt_01fixturetxncompleted00000', 'transaction.completed', 'received'))
        from .paddle_webhooks import content_sha256
        self.assertEqual(event.body_sha256, content_sha256(json.loads(raw)))
        job = OutboxJob.objects.get(kind='payment_event_reconcile')
        self.assertEqual(job.status, 'pending')
        self.assertEqual(job.dedupe_key, f'payment-event:{event.id}')
        self.assertEqual(job.payload, {'provider': 'paddle', 'event_id': str(event.id), 'provider_event_id': event.provider_event_id,
                                       'body_sha256': event.body_sha256, 'raw_body_sha256': hashlib.sha256(raw).hexdigest(),
                                       'event_type': 'transaction.completed',
                                       'resource_id': 'txn_01fixtureusfirst0000000000'})
        # Only ids and the body hash are kept: no customer, address or money fact from the body.
        self.assertNotIn('ctm_', json.dumps(job.payload))
        self.assertFalse(Payment.objects.exists())
        self.assertFalse(Entitlement.objects.exists())

    def test_subscription_and_adjustment_events_carry_their_resource(self):
        for name, resource in [('event-subscription-canceled.json', 'sub_01fixtureusmonth0000000000'),
                               ('event-adjustment-updated.json', 'adj_01fixtureusrefund000000000')]:
            with self.subTest(name=name):
                self.assertEqual(self.send(fixture_bytes(name)).status_code, 200)
                self.assertEqual(OutboxJob.objects.get(payload__resource_id=resource).status, 'pending')

    def test_reused_event_id_with_changed_payload_is_409(self):
        raw = fixture_bytes('event-transaction-completed.json')
        self.assertEqual(self.send(raw).status_code, 200)
        for old, new in [(b'"occurred_at":"2026-12-01T00:01:01Z"', b'"occurred_at":"2026-12-01T00:01:02Z"'), (b'"432"', b'"431"'),
                         (b'"event_type":"transaction.completed"', b'"event_type":"transaction.paid"')]:
            with self.subTest(change=new):
                changed = raw.replace(old, new)
                self.assertNotEqual(changed, raw)
                response = self.send(changed)
                self.assertEqual((response.status_code, response.json()['code']), (409, 'event_payload_mismatch'))
        self.assertEqual(PaymentEvent.objects.count(), 1)
        self.assertEqual(OutboxJob.objects.count(), 1)

    def test_paddle_replay_with_new_notification_id_is_duplicate(self):
        # A replay is a new notification (new notification_id) for the same event_id:
        # https://developer.paddle.com/api-reference/notifications/replay-notification.md
        raw = fixture_bytes('event-transaction-completed.json')
        self.assertEqual(self.send(raw).json(), {'received': True, 'duplicate': False})
        body = json.loads(raw)
        body['notification_id'] = 'ntf_01fixturereplay00000000000'
        replay = json.dumps(body, indent=1).encode()  # different bytes and key layout, same content
        self.assertNotEqual(hashlib.sha256(replay).hexdigest(), hashlib.sha256(raw).hexdigest())
        response = self.send(replay)
        self.assertEqual((response.status_code, response.json()), (200, {'received': True, 'duplicate': True}))
        event = PaymentEvent.objects.get()
        job = OutboxJob.objects.get(kind='payment_event_reconcile')
        self.assertEqual(job.payload['body_sha256'], event.body_sha256)
        self.assertEqual(job.payload['raw_body_sha256'], hashlib.sha256(raw).hexdigest())

    def test_duplicate_event_is_single_job(self):
        raw = fixture_bytes('event-transaction-completed.json')
        self.assertEqual(self.send(raw).json(), {'received': True, 'duplicate': False})
        # A replay inside the window (even with a new timestamp and the previous secret) is the same receipt.
        self.assertEqual(self.send(raw, ts=int(time.time()) - 10, secret=PREVIOUS).json(), {'received': True, 'duplicate': True})
        self.assertEqual(PaymentEvent.objects.count(), 1)
        self.assertEqual(OutboxJob.objects.filter(kind='payment_event_reconcile').count(), 1)

    def test_unsupported_event_recorded_without_effect(self):
        response = self.send(fixture_bytes('event-unsupported-customer-updated.json'))
        self.assertEqual(response.status_code, 200)
        event = PaymentEvent.objects.get()
        self.assertEqual(event.event_type, 'customer.updated')
        job = OutboxJob.objects.get(kind='payment_event_reconcile')
        self.assertEqual((job.status, job.error_code, job.payload['resource_id']), ('blocked', 'event_not_supported', ''))
        self.assertNotIn('fixture.member@example.test', json.dumps(job.payload))
        self.assertFalse(Payment.objects.exists())
        self.assertFalse(Entitlement.objects.exists())

    def test_handled_event_with_malformed_resource_is_incomplete(self):
        body = json.loads(fixture_bytes('event-transaction-completed.json'))
        body['event_id'] = 'evt_01fixtureincomplete0000000'
        body['data']['id'] = 'TXN_UPPER'
        self.assertEqual(self.send(json.dumps(body).encode()).status_code, 200)
        job = OutboxJob.objects.get(kind='payment_event_reconcile')
        self.assertEqual((job.status, job.error_code), ('blocked', 'event_incomplete'))

    def test_bad_event_id_or_non_object_is_400(self):
        for body in [b'[]', b'{"event_type":"transaction.completed"}', b'{"event_id":"evt_has space","data":{}}',
                     b'{"event_id":"evt_01FIXTUREUPPER000000000000","data":{}}', b'{"event_id":"evt_short","data":{}}']:
            with self.subTest(body=body):
                response = self.send(body)
                self.assertEqual((response.status_code, response.json()['code']), (400, 'invalid_webhook'))
        self.assertFalse(PaymentEvent.objects.exists())

    def test_view_verifies_before_parsing(self):
        response = self.send(b'{not json', header=f'ts={int(time.time())};h1={"0" * 64}')
        self.assertEqual((response.status_code, response.json()['code']), (400, 'invalid_webhook_signature'))
        response = self.send(b'{not json')
        self.assertEqual((response.status_code, response.json()['code']), (400, 'invalid_webhook'))
        response = self.send(fixture_bytes('event-transaction-completed.json'), ts=int(time.time()) - 301)
        self.assertEqual(response.json()['code'], 'webhook_timestamp_out_of_range')
        response = self.client.post('/api/v1/webhooks/paddle', b'{}', content_type='application/json')
        self.assertEqual(response.json()['code'], 'invalid_webhook')
        self.assertFalse(PaymentEvent.objects.exists())

    def test_disabled_paddle_returns_503(self):
        raw = fixture_bytes('event-transaction-completed.json')
        for changes in [dict(PADDLE_ENABLED=False), dict(PADDLE_WEBHOOK_SECRETS=()), dict(PADDLE_CLIENT_TOKEN='live_fixturetoken')]:
            with self.subTest(changes=changes), self.settings(**changes):
                response = self.send(raw)
                self.assertEqual((response.status_code, response.json()['code']), (503, 'provider_not_enabled'))
        self.assertFalse(PaymentEvent.objects.exists())
        self.assertEqual(self.client.get('/api/v1/webhooks/paddle').status_code, 405)

    def test_database_failure_is_503_and_keeps_nothing(self):
        from django.db import OperationalError
        with patch('billing.paddle_webhooks.PaymentEvent.objects.get_or_create', side_effect=OperationalError('synthetic')):
            self.assertEqual(self.send(fixture_bytes('event-transaction-completed.json')).status_code, 503)
        self.assertFalse(PaymentEvent.objects.exists())

    def test_paddle_adjustment_job_reads_the_api_and_razorpay_payload_without_provider_is_razorpay(self):
        # Since Task 6 adjustments (refunds, chargebacks) are reconciled from the adjustment Paddle's API returns
        # (billing.test_paddle_cancel_refund). One naming a transaction Maison never recorded blocks for staff review.
        receive_event(json.loads(fixture_bytes('event-adjustment-updated.json')), 'a' * 64)
        job = OutboxJob.objects.get(kind='payment_event_reconcile')
        adjustment = json.loads(fixture_bytes('api-adjustment-us-refund-approved.json'))['data'][0]
        from core.jobs import run_due_jobs
        with patch('billing.paddle.PaddleClient') as adapter:
            adapter.return_value.get_adjustment.return_value = adjustment
            with self.assertRaises(DomainError) as error:
                process_payment_event(job)
            self.assertEqual(error.exception.code, 'awaiting_resolution')
            run_due_jobs(limit=1)
            adapter.return_value.get_adjustment.assert_called_with(adjustment['id'])
        job.refresh_from_db()
        self.assertEqual((job.status, job.error_code), ('blocked', 'awaiting_resolution'))
        legacy = OutboxJob(kind='payment_event_reconcile', payload={'event_id': '00000000-0000-4000-8000-000000000000', 'body_sha256': 'b' * 64})
        with self.assertRaises(PaymentEvent.DoesNotExist):
            process_payment_event(legacy)  # Read as a Razorpay receipt, not refused as another provider.
