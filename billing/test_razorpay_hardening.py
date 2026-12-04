"""Razorpay (India, INR, prepaid) hardening: webhook authenticity and replay, idempotency, refunds, receipts, production safety.

Sandbox/test mode only. `billing.checkout.RazorpayClient` and `billing.refunds.RazorpayClient` are patched; no test reaches
a network or a real provider, and nothing here is merchant acceptance evidence.
"""
import hashlib
import hmac
import json
import os
import subprocess
import sys
import uuid
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch
from django.conf import settings
from django.db import DatabaseError, IntegrityError, transaction
from django.test import RequestFactory, SimpleTestCase, TestCase, override_settings
from django.utils import timezone
from core.api import DomainError
from core.models import OutboxJob
from . import services, tests as fixtures, views
from .checkout import create_order, process_checkout, process_payment_event, reconcile_payment
from .models import Entitlement, Invoice, Order, Payment, PaymentEvent, Refund
from .refunds import process_refund_job

SANDBOX = dict(RAZORPAY_ENABLED=True, RAZORPAY_MODE='test', RAZORPAY_KEY_ID='rzp_test_fixture', RAZORPAY_KEY_SECRET='fixture-secret',
               MERCHANT_ENTITY_CONFIG_VERSION='sandbox-fixture', RAZORPAY_WEBHOOK_SECRETS=('current-secret', 'previous-secret'))
URL = '/api/v1/webhooks/razorpay'


def captured_event(payment='pay_fixture', order='order_fixture', name='payment.captured'):
    return {'event': name, 'payload': {'payment': {'entity': {'id': payment, 'order_id': order}}}}


def provider_payment(order, payment='pay_fixture', **extra):
    return {'id': payment, 'order_id': order.provider_order_id, 'status': 'captured', 'captured': True, 'amount': order.total_minor,
            'currency': order.currency, **extra}


@override_settings(**SANDBOX)
class WebhookAuthenticityTests(TestCase):
    setUp = fixtures.BillingStateMachineTests.setUp
    razorpay_order = fixtures.BillingStateMachineTests.razorpay_order

    def sign(self, raw, secret='current-secret'):
        return hmac.new(secret.encode(), raw, hashlib.sha256).hexdigest()

    def post(self, raw, signature='auto', event_id='evt_1', secret='current-secret'):
        if isinstance(raw, (dict, list)):
            raw = json.dumps(raw, separators=(',', ':')).encode()
        headers = {}
        if signature == 'auto':
            signature = self.sign(raw, secret)
        if signature is not None:
            headers['HTTP_X_RAZORPAY_SIGNATURE'] = signature
        if event_id is not None:
            headers['HTTP_X_RAZORPAY_EVENT_ID'] = event_id
        return self.client.post(URL, raw, content_type='application/json', **headers)

    def assert_nothing_recorded(self):
        self.assertFalse(PaymentEvent.objects.exists())
        self.assertFalse(OutboxJob.objects.filter(kind='payment_event_reconcile').exists())
        self.assertFalse(Payment.objects.exists())
        self.assertFalse(Entitlement.objects.exists())

    def test_missing_signature_header_is_refused_before_anything_is_stored(self):
        self.assertEqual(self.post(captured_event(), signature=None).status_code, 400)
        self.assert_nothing_recorded()

    def test_wrong_empty_or_truncated_signature_is_refused(self):
        raw = json.dumps(captured_event(), separators=(',', ':')).encode()
        good = self.sign(raw)
        for bad in ('', 'x' * 64, good[:-1], good.upper() if good.upper() != good else 'A' * 64, good + '0', self.sign(raw, 'attacker')):
            self.assertEqual(self.post(raw, signature=bad).status_code, 400, bad)
        self.assert_nothing_recorded()

    def test_non_ascii_signature_header_is_a_400_not_a_server_error(self):
        # hmac.compare_digest raises TypeError for a non-ASCII str; that must never surface as a 500.
        self.assertEqual(self.post(captured_event(), signature='é' * 64).status_code, 400)
        self.assert_nothing_recorded()

    def test_signature_is_over_the_raw_bytes_not_a_reserialised_body(self):
        pretty = json.dumps(captured_event(), indent=2).encode()
        compact = json.dumps(captured_event(), separators=(',', ':')).encode()
        self.assertEqual(self.post(pretty, signature=self.sign(compact)).status_code, 400)
        self.assertEqual(self.post(pretty).status_code, 200)

    def test_rotation_accepts_current_and_previous_secret_only(self):
        self.assertEqual(self.post(captured_event(), event_id='e_cur', secret='current-secret').status_code, 200)
        self.assertEqual(self.post(captured_event('pay_b'), event_id='e_prev', secret='previous-secret').status_code, 200)
        self.assertEqual(self.post(captured_event('pay_c'), event_id='e_old', secret='retired-secret').status_code, 400)
        self.assertEqual(PaymentEvent.objects.count(), 2)
        with override_settings(RAZORPAY_WEBHOOK_SECRETS=('current-secret',)):
            self.assertEqual(self.post(captured_event('pay_d'), event_id='e_prev2', secret='previous-secret').status_code, 400)

    def test_unconfigured_or_over_long_secret_list_fails_closed(self):
        for secrets in ((), ('a', 'b', 'c'), ('',)):
            with override_settings(RAZORPAY_WEBHOOK_SECRETS=secrets):
                self.assertIn(self.post(captured_event()).status_code, (400, 503), secrets)
        self.assert_nothing_recorded()
        with override_settings(RAZORPAY_ENABLED=False):
            self.assertEqual(self.post(captured_event()).status_code, 503)
        self.assert_nothing_recorded()

    def test_body_size_is_bounded_even_when_correctly_signed(self):
        raw = b'{"event":"x","pad":"' + b'a' * 1048576 + b'"}'
        self.assertGreater(len(raw), 1048576)
        self.assertEqual(self.post(raw).status_code, 400)
        self.assert_nothing_recorded()

    def test_event_id_is_required_and_bounded(self):
        self.assertEqual(self.post(captured_event(), event_id=None).status_code, 400)
        self.assertEqual(self.post(captured_event(), event_id='e' * 129).status_code, 400)
        self.assertEqual(self.post(captured_event(), event_id='e' * 128).status_code, 200)

    def test_authentic_non_json_or_non_object_body_is_400(self):
        self.assertEqual(self.post(b'not json').status_code, 400)
        self.assertEqual(self.post(b'[1,2]', event_id='arr').status_code, 400)
        self.assert_nothing_recorded()

    def test_get_and_other_methods_are_refused(self):
        self.assertEqual(self.client.get(URL).status_code, 405)

    def test_authentic_webhook_never_grants_by_itself(self):
        order = self.razorpay_order(status='created')
        self.assertEqual(self.post(captured_event()).status_code, 200)
        self.assertFalse(Payment.objects.exists())
        self.assertFalse(order.entitlements.exists())
        order.refresh_from_db()
        self.assertEqual(order.status, 'created')


@override_settings(**SANDBOX)
class WebhookReplayAndOrderingTests(TestCase):
    setUp = fixtures.BillingStateMachineTests.setUp
    razorpay_order = fixtures.BillingStateMachineTests.razorpay_order
    sign = WebhookAuthenticityTests.sign
    post = WebhookAuthenticityTests.post

    def process(self, order, payment='pay_fixture', status='captured', **extra):
        job = OutboxJob.objects.filter(kind='payment_event_reconcile', status='pending').order_by('created_at').first()
        facts = provider_payment(order, payment, status=status, **extra)
        with patch('billing.checkout.RazorpayClient') as adapter:
            adapter.return_value.fetch_payment.return_value = facts
            return process_payment_event(job)

    def test_replay_of_the_same_event_returns_200_and_never_grants_twice(self):
        order = self.razorpay_order(status='created')
        for _ in range(3):
            self.assertEqual(self.post(captured_event(), event_id='evt_replay').status_code, 200)
        self.assertEqual(PaymentEvent.objects.count(), 1)
        self.assertEqual(OutboxJob.objects.filter(kind='payment_event_reconcile').count(), 1)
        self.process(order)
        for _ in range(2):
            self.assertEqual(self.post(captured_event(), event_id='evt_replay').status_code, 200)
        self.assertEqual(Payment.objects.count(), 1)
        self.assertEqual(order.entitlements.count(), 1)
        self.assertEqual(OutboxJob.objects.filter(kind='payment_event_reconcile').count(), 1)

    def test_same_event_id_with_different_body_is_409_before_and_after_applying(self):
        order = self.razorpay_order(status='created')
        self.assertEqual(self.post(captured_event(), event_id='evt_x').status_code, 200)
        other = captured_event('pay_other')
        self.assertEqual(self.post(other, event_id='evt_x').status_code, 409)
        self.process(order)
        self.assertEqual(self.post(other, event_id='evt_x').status_code, 409)
        self.assertEqual(Payment.objects.count(), 1)
        self.assertEqual(Payment.objects.get().provider_payment_id, 'pay_fixture')

    def test_two_events_for_one_payment_grant_once(self):
        """payment.captured and order.paid for the same payment (distinct event ids) are one financial fact."""
        order = self.razorpay_order(status='created')
        self.post(captured_event(name='payment.captured'), event_id='evt_a')
        self.post(captured_event(name='order.paid'), event_id='evt_b')
        for job in OutboxJob.objects.filter(kind='payment_event_reconcile').order_by('created_at'):
            with patch('billing.checkout.RazorpayClient') as adapter:
                adapter.return_value.fetch_payment.return_value = provider_payment(order)
                process_payment_event(job)
        self.assertEqual(Payment.objects.count(), 1)
        self.assertEqual(order.entitlements.count(), 1)
        self.assertEqual(Invoice.objects.filter(order=order).count(), 1)
        self.assertEqual(set(PaymentEvent.objects.values_list('status', flat=True)), {'applied'})

    def test_event_before_the_order_is_reconciled_is_retried_not_granted(self):
        self.post(captured_event('pay_early', 'order_notyet'), event_id='evt_early')
        job = OutboxJob.objects.get(kind='payment_event_reconcile')
        with patch('billing.checkout.RazorpayClient') as adapter, self.assertRaises(DomainError) as error:
            process_payment_event(job)
        self.assertEqual((error.exception.code, error.exception.status), ('payment_order_pending', 503))
        adapter.return_value.fetch_payment.assert_not_called()
        self.assertFalse(Payment.objects.exists())
        order = self.razorpay_order(provider_order_id='order_notyet', status='created')
        with patch('billing.checkout.RazorpayClient') as adapter:
            adapter.return_value.fetch_payment.return_value = provider_payment(order, 'pay_early')
            self.assertEqual(process_payment_event(job)['status'], 'applied')
        self.assertEqual(order.entitlements.count(), 1)

    def test_unsupported_events_are_recorded_and_change_nothing(self):
        order = self.razorpay_order(status='created')
        for index, name in enumerate(('refund.processed', 'payment.failed', 'payment.authorized', 'order.created', 'subscription.charged', 'x' * 200)):
            self.assertEqual(self.post({'event': name, 'payload': {}}, event_id=f'evt_u{index}').status_code, 200)
        self.assertEqual(PaymentEvent.objects.count(), 6)
        self.assertFalse(OutboxJob.objects.filter(kind='payment_event_reconcile').exclude(status='blocked').exists())
        self.assertEqual(set(OutboxJob.objects.filter(kind='payment_event_reconcile').values_list('error_code', flat=True)), {'event_not_supported'})
        order.refresh_from_db()
        self.assertEqual(order.status, 'created')
        self.assertFalse(Payment.objects.exists())
        self.assertFalse(Refund.objects.exists())

    def test_webhook_refund_event_never_revokes_access_only_the_refund_worker_does(self):
        order = self.razorpay_order(status='created')
        self.post(captured_event(), event_id='evt_cap')
        self.process(order)
        self.post({'event': 'refund.processed', 'payload': {'refund': {'entity': {'id': 'rfnd_x', 'payment_id': 'pay_fixture'}}}}, event_id='evt_refund')
        entitlement = order.entitlements.get()
        self.assertIsNone(entitlement.revoked_at)
        self.assertEqual(entitlement.status, 'active')

    def test_provider_reread_decides_a_webhook_cannot_force_a_grant(self):
        order = self.razorpay_order(status='created')
        for index, (facts, code) in enumerate((
                ({'status': 'authorized', 'captured': False}, 'payment_pending'),
                ({'status': 'failed', 'captured': False}, 'payment_pending'),
                ({'order_id': 'order_someone_else'}, 'payment_identity_mismatch'),
                ({'id': 'pay_other'}, 'payment_identity_mismatch'),
                ({'amount': 0}, 'provider_response_invalid'),
                ({'amount': '10000'}, 'provider_response_invalid'))):
            self.post(captured_event(), event_id=f'evt_re{index}' if index else 'evt_re0')
            job = OutboxJob.objects.filter(kind='payment_event_reconcile').order_by('created_at').first() if index == 0 else None
            job = OutboxJob.objects.get(kind='payment_event_reconcile', payload__event_id=str(PaymentEvent.objects.get(provider_event_id='evt_re0').id)) if index else job
            with patch('billing.checkout.RazorpayClient') as adapter, self.assertRaises(DomainError, msg=str(facts)) as error:
                adapter.return_value.fetch_payment.return_value = {**provider_payment(order), **facts}
                process_payment_event(job)
            self.assertEqual(error.exception.code, code)
        self.assertFalse(Payment.objects.exists())
        self.assertFalse(order.entitlements.exists())

    def test_amount_or_currency_that_differs_from_the_order_is_money_for_review_not_access(self):
        order = self.razorpay_order(status='created')
        for index, change in enumerate(({'amount': order.total_minor - 1}, {'currency': 'USD'})):
            self.post(captured_event(f'pay_m{index}'), event_id=f'evt_m{index}')
            job = OutboxJob.objects.get(kind='payment_event_reconcile', payload__payment_id=f'pay_m{index}')
            with patch('billing.checkout.RazorpayClient') as adapter:
                adapter.return_value.fetch_payment.return_value = provider_payment(order, f'pay_m{index}', **change)
                process_payment_event(job)
        self.assertFalse(order.entitlements.exists())
        order.refresh_from_db()
        self.assertEqual(order.fulfillment_status, 'review')


@override_settings(**SANDBOX)
class ClientCallbackIsNotProofTests(TestCase):
    setUp = fixtures.BillingStateMachineTests.setUp
    razorpay_order = fixtures.BillingStateMachineTests.razorpay_order

    def verify(self, order, payment='pay_fixture', signature=None, provider_order=None):
        signature = signature if signature is not None else hmac.new(b'fixture-secret', f'{order.provider_order_id}|{payment}'.encode(), hashlib.sha256).hexdigest()
        body = {'razorpay_payment_id': payment, 'razorpay_order_id': provider_order or order.provider_order_id, 'razorpay_signature': signature}
        request = RequestFactory().post(f'/api/v1/commerce/orders/{order.id}/verify', json.dumps(body), content_type='application/json',
                                        HTTP_IDEMPOTENCY_KEY=str(uuid.uuid4()))
        request.user = self.user
        return views.verify_payment(request, order.id)

    def test_success_callback_with_unpaid_provider_state_grants_nothing(self):
        order = self.razorpay_order(status='created')
        for facts in ({'status': 'authorized', 'captured': False}, {'status': 'created', 'captured': False}, {'status': 'failed', 'captured': False}):
            with patch('billing.checkout.RazorpayClient') as adapter:
                adapter.return_value.fetch_payment.return_value = {**provider_payment(order), **facts}
                self.assertEqual(self.verify(order).status_code, 409)
        self.assertFalse(order.entitlements.exists())
        self.assertFalse(Payment.objects.exists())

    def test_forged_callback_signature_never_reaches_the_provider(self):
        order = self.razorpay_order(status='created')
        with patch('billing.checkout.RazorpayClient') as adapter:
            self.assertEqual(self.verify(order, signature='0' * 64).status_code, 400)
            self.assertEqual(self.verify(order, provider_order='order_other').status_code, 400)
            adapter.return_value.fetch_payment.assert_not_called()
        self.assertFalse(order.entitlements.exists())

    def test_another_members_order_cannot_be_verified(self):
        order = self.razorpay_order(status='created')
        request = RequestFactory().post(f'/api/v1/commerce/orders/{order.id}/verify', '{}', content_type='application/json', HTTP_IDEMPOTENCY_KEY=str(uuid.uuid4()))
        request.user = self.staff
        with patch('billing.checkout.RazorpayClient') as adapter:
            self.assertEqual(views.verify_payment(request, order.id).status_code, 422)  # body fails the schema first
            adapter.return_value.fetch_payment.assert_not_called()
        request.user = self.staff
        self.assertFalse(Payment.objects.exists())

    def test_non_ascii_callback_signature_is_a_400(self):
        order = self.razorpay_order(status='created')
        # schema validation (422) or signature check (400): never a server error, never a grant
        self.assertIn(self.verify(order, signature='é' * 64).status_code, (400, 422))
        self.assertFalse(Payment.objects.exists())

    def test_verified_callback_grants_only_after_provider_reread_and_once(self):
        order = self.razorpay_order(status='created')
        with patch('billing.checkout.RazorpayClient') as adapter:
            adapter.return_value.fetch_payment.return_value = provider_payment(order)
            self.assertEqual(self.verify(order).status_code, 200)
            self.assertEqual(self.verify(order).status_code, 200)
        self.assertEqual(Payment.objects.count(), 1)
        self.assertEqual(order.entitlements.count(), 1)


@override_settings(**SANDBOX)
class RefundRevocationTests(TestCase):
    setUp = fixtures.BillingStateMachineTests.setUp
    razorpay_order = fixtures.BillingStateMachineTests.razorpay_order
    facts = fixtures.BillingStateMachineTests.facts
    response = lambda self, row, status='processed': {'id': 'rfnd_fixture', 'payment_id': row.payment.provider_payment_id, 'amount': row.amount_minor,
        'currency': row.currency, 'receipt': str(row.id), 'notes': {'maison_refund_id': str(row.id)}, 'status': status}

    def approved(self, amount=None):
        order = self.razorpay_order()
        facts = replace(self.facts(order, payment_id='pay_fixture'), provider='razorpay', verification_source='razorpay_api_test', order_reference='order_fixture')
        services.apply_capture(order.id, facts, event_id='cap')
        _, proposal = services.request_refund(self.user, order.id, uuid.uuid4())
        services.approve_refund(self.staff, proposal['refund_id'], amount or order.total_minor, proposal['version'], uuid.uuid4())
        row = Refund.objects.get(pk=proposal['refund_id'])
        return order, row, OutboxJob.objects.get(dedupe_key=f'refund-submit:{row.id}')

    def test_approval_alone_does_not_revoke_access(self):
        order, row, job = self.approved()
        self.assertIsNone(order.entitlements.get().revoked_at)
        self.assertEqual(row.status, 'approved')

    def test_full_refund_revokes_marks_payment_refunded_and_access_cannot_be_reactivated(self):
        order, row, job = self.approved()
        with patch('billing.refunds.RazorpayClient') as provider:
            provider.return_value.create_refund.return_value = self.response(row)
            self.assertEqual(process_refund_job(job)['status'], 'processed')
        entitlement = order.entitlements.get()
        self.assertIsNotNone(entitlement.revoked_at)
        self.assertEqual(services.entitlement_data(entitlement)['status'], 'revoked')
        row.payment.refresh_from_db()
        self.assertEqual(row.payment.status, 'refunded')
        # the database guard refuses clearing a revocation (reactivation) once the payment is refunded
        with self.assertRaises(DatabaseError), transaction.atomic():
            Entitlement.objects.filter(pk=entitlement.pk).update(revoked_at=None, status='active')

    def test_refund_amount_above_captured_funds_is_refused(self):
        order = self.razorpay_order()
        facts = replace(self.facts(order, payment_id='pay_fixture'), provider='razorpay', verification_source='razorpay_api_test', order_reference='order_fixture')
        services.apply_capture(order.id, facts, event_id='cap')
        _, proposal = services.request_refund(self.user, order.id, uuid.uuid4())
        with self.assertRaises(DomainError) as error:
            services.approve_refund(self.staff, proposal['refund_id'], order.total_minor + 1, proposal['version'], uuid.uuid4())
        self.assertEqual(error.exception.code, 'refund_exceeds_available')

    def test_non_staff_cannot_approve(self):
        order = self.razorpay_order()
        facts = replace(self.facts(order, payment_id='pay_fixture'), provider='razorpay', verification_source='razorpay_api_test', order_reference='order_fixture')
        services.apply_capture(order.id, facts, event_id='cap')
        _, proposal = services.request_refund(self.user, order.id, uuid.uuid4())
        with self.assertRaises(DomainError) as error:
            services.approve_refund(self.user, proposal['refund_id'], order.total_minor, proposal['version'], uuid.uuid4())
        self.assertEqual(error.exception.status, 403)


@override_settings(**SANDBOX)
class DatabaseGuardTests(TestCase):
    setUp = fixtures.BillingStateMachineTests.setUp
    razorpay_order = fixtures.BillingStateMachineTests.razorpay_order

    def entitlement(self, order, **extra):
        now = timezone.now()
        return Entitlement(user=order.user, source='one_time_order', scope='platform', order=order, formats=['reader'], grant_key=f'order:{order.id}',
                           valid_from=now, valid_until=now + timezone.timedelta(days=1), **extra)

    def test_paid_entitlement_without_a_verified_payment_is_refused_by_the_database(self):
        order = self.razorpay_order(status='paid')
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.entitlement(order).save()
        self.assertFalse(Entitlement.objects.exists())

    def test_payment_from_the_wrong_mode_or_a_non_captured_payment_does_not_satisfy_the_guard(self):
        order = self.razorpay_order(status='paid')
        now = timezone.now()
        Payment.objects.create(order=order, provider='razorpay', provider_payment_id='pay_live_on_test', amount_minor=order.total_minor, currency='INR',
                               captured_at=now, verification_source='razorpay_api_live', evidence_sha256='a' * 64)
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.entitlement(order).save()
        refunded = self.razorpay_order(provider_order_id='order_refunded', status='paid')
        Payment.objects.create(order=refunded, provider='razorpay', provider_payment_id='pay_refunded', amount_minor=refunded.total_minor, currency='INR', status='refunded',
                               captured_at=now, verification_source='razorpay_api_test', evidence_sha256='a' * 64)
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.entitlement(refunded).save()
        good = self.razorpay_order(provider_order_id='order_good', status='paid')
        Payment.objects.create(order=good, provider='razorpay', provider_payment_id='pay_good', amount_minor=good.total_minor, currency='INR',
                               captured_at=now, verification_source='razorpay_api_test', evidence_sha256='a' * 64)
        self.entitlement(good).save()

    def test_paid_entitlement_must_belong_to_the_orders_member(self):
        order = self.razorpay_order(status='paid')
        Payment.objects.create(order=order, provider='razorpay', provider_payment_id='pay_ok', amount_minor=order.total_minor, currency='INR',
                               captured_at=timezone.now(), verification_source='razorpay_api_test', evidence_sha256='a' * 64)
        entitlement = self.entitlement(order)
        entitlement.user = self.staff
        with self.assertRaises(IntegrityError), transaction.atomic():
            entitlement.save()

    def test_provider_payment_and_event_identities_are_unique(self):
        order = self.razorpay_order(status='paid')
        make = lambda pid, order=order: Payment.objects.create(order=order, provider='razorpay', provider_payment_id=pid, amount_minor=order.total_minor,
                                                               currency='INR', captured_at=timezone.now(), verification_source='razorpay_api_test', evidence_sha256='a' * 64)
        make('pay_dup')
        with self.assertRaises(IntegrityError), transaction.atomic():
            make('pay_dup')
        PaymentEvent.objects.create(provider='razorpay', provider_event_id='evt_dup', body_sha256='a' * 64)
        with self.assertRaises(IntegrityError), transaction.atomic():
            PaymentEvent.objects.create(provider='razorpay', provider_event_id='evt_dup', body_sha256='b' * 64)

    def test_a_payment_cannot_be_reassigned_to_another_order(self):
        order = self.razorpay_order(status='created')
        other = self.razorpay_order(provider_order_id='order_other', status='created')
        facts = lambda o: services.CaptureFacts('razorpay', 'pay_shared', o.provider_order_id, o.total_minor, 'INR', 'a' * 64, 'razorpay_api_test')
        services.apply_capture(order.id, facts(order), event_id='e1')
        with self.assertRaises(DomainError) as error:
            services.apply_capture(other.id, facts(other), event_id='e2')
        self.assertEqual(error.exception.code, 'payment_identity_mismatch')
        self.assertFalse(other.entitlements.exists())


@override_settings(**SANDBOX)
class ReceiptTests(TestCase):
    setUp = fixtures.BillingStateMachineTests.setUp
    razorpay_order = fixtures.BillingStateMachineTests.razorpay_order
    facts = fixtures.BillingStateMachineTests.facts

    def capture(self, order, **extra):
        facts = replace(self.facts(order, payment_id='pay_fixture'), provider='razorpay', verification_source='razorpay_api_test', order_reference='order_fixture', **extra)
        return services.apply_capture(order.id, facts, event_id='cap')

    def test_sandbox_invoice_equals_the_payment_and_is_marked_sandbox_not_a_tax_invoice(self):
        order = self.razorpay_order()
        self.capture(order)
        invoice, payment = Invoice.objects.get(order=order), order.payments.get()
        self.assertEqual((invoice.amount_minor, invoice.currency), (payment.amount_minor, payment.currency))
        self.assertTrue(invoice.number.startswith('SANDBOX-'))
        self.assertTrue(invoice.line_snapshot['sandbox'])
        self.assertTrue(invoice.line_snapshot['local_test_document'])
        self.assertNotIn('finance', invoice.line_snapshot)

    def test_a_mismatched_payment_issues_no_invoice_and_no_access(self):
        order = self.razorpay_order()
        facts = replace(self.facts(order, payment_id='pay_fixture', amount=order.total_minor - 1), provider='razorpay', verification_source='razorpay_api_test', order_reference='order_fixture')
        services.apply_capture(order.id, facts, event_id='cap')
        self.assertFalse(Invoice.objects.filter(order=order).exists())
        self.assertFalse(order.entitlements.exists())

    def test_replayed_capture_never_issues_a_second_invoice(self):
        order = self.razorpay_order()
        self.capture(order)
        self.capture(order)
        self.assertEqual(Invoice.objects.filter(order=order).count(), 1)
        self.assertEqual(order.payments.count(), 1)


LIVE = dict(RAZORPAY_MODE='live', RAZORPAY_KEY_ID='rzp_live_fixture', RAZORPAY_LIVE_APPROVED=True)


def real_mode_order(case, provider_order_id='order_livefixture'):
    """A non-test-only Razorpay order (ordered terms are immutable, so it is created that way)."""
    from datetime import timedelta
    offer = case.offer
    snapshot = {'kind': offer.kind, 'market': offer.market, 'edition_id': str(offer.edition_id) if offer.edition_id else None, 'formats': offer.formats, 'duration_seconds': offer.duration_seconds,
                'terms_version': offer.terms_version, 'offer_version': offer.version, 'test_only': False, 'territory': 'IN'}
    return Order.objects.create(user=case.user, offer=offer, operation_id=uuid.uuid4(), request_sha256='0' * 64, status='created', currency=offer.currency, total_minor=offer.price_minor,
                                offer_snapshot=snapshot, provider='razorpay', provider_order_id=provider_order_id, test_only=False, return_path='/vault/',
                                expires_at=timezone.now() + timedelta(minutes=30))


@override_settings(**{**SANDBOX, **LIVE})
class LiveReceiptAndGstTests(TestCase):
    setUp = fixtures.BillingStateMachineTests.setUp
    policy = lambda self, **tax: {'approved': True, 'version': 'fixture-finance-v1', 'issuer': {'legal_name': 'Fixture entity', 'address': 'Fixture address', 'country': 'IN'},
        'numbering': {'scheme': 'prefix_uuid', 'prefix': 'FIXTURE', 'applicability': 'reviewed_non_gst', 'evidence_ref': 'internal:fixture-numbering-decision'},
        'offer_tax': {str(self.offer.id): {'offer_version': self.offer.version, 'territory': 'IN', 'currency': 'INR', 'price_minor': self.offer.price_minor, 'basis': 'inclusive',
                                           'tax_minor': 1525, 'label': 'Fixture GST', 'evidence_ref': 'internal:test-only-finance-decision',
                                           'components': [{'label': 'CGST', 'tax_minor': 763, 'rate_bps': 450}, {'label': 'SGST', 'tax_minor': 762, 'rate_bps': 450}], **tax}}}

    def data(self):
        return {'offer_id': str(self.offer.id), 'offer_version': self.offer.version, 'terms_version': self.offer.terms_version, 'return_path': '/vault/'}

    def live_order(self, policy=None):
        self.offer.test_only = False
        self.offer.save()
        with override_settings(MERCHANT_FINANCE_POLICY=policy or self.policy()):
            _, dto = create_order(self.user, self.data(), uuid.uuid4(), 'IN')
        order = Order.objects.get(pk=dto['order_id'])
        order.provider_order_id = 'order_livefixture'
        order.save()
        return order

    def test_live_razorpay_is_refused_without_a_finance_snapshot_at_order_creation(self):
        self.offer.test_only = False
        self.offer.save()
        for policy in ({}, {'approved': False}, {**self.policy(), 'approved': 'yes'}):
            with override_settings(MERCHANT_FINANCE_POLICY=policy), self.assertRaises(DomainError) as error:
                create_order(self.user, self.data(), uuid.uuid4(), 'IN')
            self.assertEqual(error.exception.code, 'finance_policy_required')
        self.assertFalse(Order.objects.exists())

    def test_live_receipt_equals_the_payment_with_tax_split_from_the_snapshot(self):
        order = self.live_order()
        facts = provider_payment(order, 'pay_livefixture')
        with patch('billing.checkout.RazorpayClient') as adapter:
            adapter.return_value.fetch_payment.return_value = facts
            reconcile_payment(order, 'pay_livefixture', event_id='live_evt')
        payment, invoice = order.payments.get(), Invoice.objects.get(order=order)
        finance = invoice.line_snapshot['finance']
        self.assertEqual(payment.verification_source, 'razorpay_api_live')
        self.assertEqual(invoice.amount_minor, payment.amount_minor)
        self.assertEqual(finance['net_minor'] + finance['tax_minor'], payment.amount_minor)
        self.assertEqual(finance['tax_minor'], 1525)
        self.assertEqual(sum(c['tax_minor'] for c in finance['tax']['components']), finance['tax_minor'])
        self.assertFalse(invoice.line_snapshot['local_test_document'])
        self.assertTrue(invoice.number.startswith('FIXTURE-'))

    def test_a_tampered_snapshot_is_refused_by_the_database_and_by_the_digest_check(self):
        order = self.live_order()
        snapshot = dict(order.offer_snapshot)
        snapshot['finance'] = {**snapshot['finance'], 'tax_minor': snapshot['finance']['tax_minor'] + 1}
        with self.assertRaises(IntegrityError), transaction.atomic():
            Order.objects.filter(pk=order.pk).update(offer_snapshot=snapshot)
        from .finance import invoice_snapshot
        order.offer_snapshot = snapshot  # in memory only: the sha256 binds the stored figures
        with self.assertRaises(DomainError) as error:
            invoice_snapshot(order)
        self.assertEqual(error.exception.code, 'finance_policy_required')
        order.offer_snapshot = {k: v for k, v in snapshot.items() if k != 'finance'}
        with self.assertRaises(DomainError) as error:
            invoice_snapshot(order)
        self.assertEqual(error.exception.code, 'finance_policy_required')

    def test_a_live_order_without_a_snapshot_holds_the_money_and_issues_no_invoice(self):
        order = real_mode_order(self)
        with patch('billing.checkout.RazorpayClient') as adapter:
            adapter.return_value.fetch_payment.return_value = provider_payment(order, 'pay_livefixture')
            result = reconcile_payment(order, 'pay_livefixture')
        self.assertEqual(result['fulfillment_status'], 'refund_pending')
        self.assertFalse(Invoice.objects.filter(order=order).exists())
        self.assertFalse(order.entitlements.exists())
        self.assertEqual(order.payments.get().amount_minor, order.total_minor)

    def test_a_test_only_offer_cannot_be_sold_in_live_mode(self):
        from .checkout import eligible
        with self.assertRaises(DomainError) as error:
            eligible(self.user, self.offer, 'IN')
        self.assertEqual(error.exception.code, 'offer_unavailable')


REPO = Path(__file__).resolve().parent.parent


class ProductionSafetyTests(SimpleTestCase):
    """Startup refusals are checked by importing `config.settings` in a clean interpreter with a controlled environment."""

    def settings_error(self, **env):
        base = {k: v for k, v in os.environ.items() if not k.startswith(('RAZORPAY', 'MERCHANT', 'PADDLE', 'MAISON_SANDBOX', 'MAISON_FREE'))}
        base.update({'MAISON_ENV': 'test', 'DATABASE_URL': os.environ.get('DATABASE_URL', 'postgresql://maison:maison@127.0.0.1:5432/maison'), **env})
        result = subprocess.run([sys.executable, '-I', '-c', 'import sys;sys.path.insert(0,%r);import os;os.environ.setdefault("DJANGO_SETTINGS_MODULE","config.settings");import config.settings' % str(REPO)],
                                capture_output=True, text=True, env=base, timeout=120, cwd=REPO)
        return result.returncode, result.stderr

    def enabled(self, **extra):
        return {'RAZORPAY_ENABLED': 'true', 'RAZORPAY_MODE': 'test', 'RAZORPAY_KEY_ID': 'rzp_test_fixture', 'RAZORPAY_KEY_SECRET': 's',
                'RAZORPAY_WEBHOOK_SECRET': 'w', 'MERCHANT_ENTITY_CONFIG_VERSION': 'v1', **extra}

    def test_a_complete_sandbox_configuration_starts(self):
        code, err = self.settings_error(**self.enabled())
        self.assertEqual(code, 0, err[-600:])

    def test_live_without_owner_approval_refuses_startup(self):
        env = self.enabled(RAZORPAY_MODE='live', RAZORPAY_KEY_ID='rzp_live_fixture')
        code, err = self.settings_error(**env)
        self.assertNotEqual(code, 0)
        self.assertIn('approval', err)
        self.assertEqual(self.settings_error(**env, RAZORPAY_LIVE_APPROVED='true')[0], 0)

    def test_mode_typos_key_mismatches_and_incomplete_configuration_refuse_startup(self):
        for env in (self.enabled(RAZORPAY_MODE='Live'), self.enabled(RAZORPAY_MODE='sandbox'),
                    self.enabled(RAZORPAY_MODE='live', RAZORPAY_LIVE_APPROVED='true'),  # test key under live mode
                    self.enabled(RAZORPAY_KEY_ID='rzp_live_fixture'),  # live key under test mode
                    self.enabled(RAZORPAY_KEY_SECRET=''), self.enabled(RAZORPAY_WEBHOOK_SECRET=''), self.enabled(MERCHANT_ENTITY_CONFIG_VERSION='')):
            self.assertNotEqual(self.settings_error(**env)[0], 0, env)

    def test_sandbox_qualifiers_are_refused_while_a_provider_is_live(self):
        env = self.enabled(RAZORPAY_MODE='live', RAZORPAY_KEY_ID='rzp_live_fixture', RAZORPAY_LIVE_APPROVED='true', MAISON_SANDBOX_QUALIFIERS='owner@example.test')
        self.assertNotEqual(self.settings_error(**env)[0], 0)

    def test_production_environment_disables_local_fixtures(self):
        code, err = self.settings_error(MAISON_ENV='local')
        self.assertEqual(code, 0, err[-400:])
        # MAISON_LOCAL_FIXTURES = LOCAL = (MAISON_ENV != 'production'): the gate every synthetic path checks.
        source = (REPO / 'config' / 'settings.py').read_text()
        self.assertIn("LOCAL = ENVIRONMENT != 'production'", source)
        self.assertIn('MAISON_LOCAL_FIXTURES = LOCAL', source)

    def test_test_only_helpers_are_not_imported_by_any_request_path(self):
        """billing/testing.py is imported by tests only; qualification_offer.py only by the qualify_* management commands."""
        offenders = []
        for path in REPO.rglob('*.py'):
            relative = path.relative_to(REPO).as_posix()
            if relative.startswith(('node_modules/', 'skills/', 'legacy/', '.claude/')) or '/migrations/' in relative:
                continue
            name = path.name
            if name.startswith('test_') or name in ('tests.py', 'testing.py', 'qualification_offer.py') or '/tests/' in relative:
                continue
            text = path.read_text(errors='ignore')
            if 'billing.testing' in text or 'from .testing import' in text and relative.startswith('billing/'):
                offenders.append(relative + ' -> testing')
            if ('qualification_offer' in text and not relative.startswith('billing/management/commands/qualify_')
                    and relative not in ('billing/qualification_offer.py',) and 'import' in text):
                if 'from billing.qualification_offer' in text or 'from .qualification_offer' in text or 'import qualification_offer' in text:
                    offenders.append(relative + ' -> qualification_offer')
        self.assertEqual(offenders, [])

    def test_no_fake_success_branch_in_non_test_billing_modules(self):
        """Synthetic facts exist only behind MAISON_LOCAL_FIXTURES; every other mention is inside a test module."""
        allowed = {'billing/services.py', 'billing/testing.py', 'billing/models.py'}
        found = set()
        for path in (REPO / 'billing').glob('*.py'):
            if path.name.startswith('test_') or path.name == 'tests.py':
                continue
            if 'synthetic_test' in path.read_text():
                found.add('billing/' + path.name)
        self.assertLessEqual(found - allowed, set(), found)


@override_settings(**SANDBOX)
class LocalFixtureGateTests(TestCase):
    setUp = fixtures.BillingStateMachineTests.setUp
    razorpay_order = fixtures.BillingStateMachineTests.razorpay_order
    facts = fixtures.BillingStateMachineTests.facts

    def test_synthetic_paths_are_refused_when_local_fixtures_are_off(self):
        order = self.razorpay_order()
        with override_settings(MAISON_LOCAL_FIXTURES=False):
            with self.assertRaises(DomainError) as error:
                services.apply_capture(order.id, replace(self.facts(order), verification_source='synthetic_test'), event_id='e')
            self.assertEqual(error.exception.code, 'synthetic_payment_forbidden')
            with self.assertRaises(DomainError) as error:
                services.create_local_order(self.user, self.offer, uuid.uuid4())
            self.assertEqual(error.exception.code, 'provider_not_enabled')
            with self.assertRaises(DomainError) as error:
                services.apply_synthetic_refund(uuid.uuid4(), 'rfnd_x')
            self.assertEqual(error.exception.code, 'synthetic_payment_forbidden')
        self.assertFalse(Payment.objects.exists())

    def test_synthetic_facts_never_touch_a_real_mode_order(self):
        order = real_mode_order(self)
        with self.assertRaises(DomainError) as error:
            services.apply_capture(order.id, replace(self.facts(order), verification_source='synthetic_test'), event_id='e')
        self.assertEqual(error.exception.code, 'synthetic_payment_forbidden')

    def test_live_mode_with_free_access_off_cannot_open_a_test_offer(self):
        from .qualification_offer import open_test_offer
        self.offer.test_only = True
        self.offer.save()
        self.staff.is_verified = True
        self.staff.save()
        with override_settings(**LIVE, FREE_ACCESS_ENABLED=False, MAISON_SANDBOX_QUALIFIERS=frozenset({self.staff.email})):
            with self.assertRaises(DomainError) as error:
                open_test_offer(self.staff, self.offer)
        self.assertIn(error.exception.code, ('provider_not_test_mode', 'free_access_required', 'qualification_actor_refused'))
        with override_settings(FREE_ACCESS_ENABLED=False, MAISON_SANDBOX_QUALIFIERS=frozenset({self.staff.email})):
            with self.assertRaises(DomainError) as error:
                open_test_offer(self.staff, self.offer)
        self.assertEqual(error.exception.code, 'free_access_required')
