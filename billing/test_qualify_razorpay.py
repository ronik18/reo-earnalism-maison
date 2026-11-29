"""Attended Razorpay test-mode Pass qualification (Task 7; spec section 10; preflight F32).

Every provider call is patched (`billing.checkout.RazorpayClient`, `billing.refunds.RazorpayClient`) and the HTTP layer
raises if reached: no network. The buyer's payment is simulated as Razorpay delivering a signed `payment.captured`
webhook (`webhooks.receive_event`), which the real outbox worker reconciles through the (mocked) payment API.
"""
import hashlib
import io
import itertools
import json
import tempfile
from pathlib import Path
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import SimpleTestCase, TestCase, override_settings

from core.jobs import run_due_jobs
from . import tests as fixtures
from .models import Entitlement, Offer, Order, Payment, PaymentEvent, Refund
from .qualification import Evidence, EvidenceUnsafe, NeedsOwner, run_steps
from .test_purchase_gate import QUALIFIER, RAZORPAY_TEST, open_founding_offers
from .testing import declare_residence
from .webhooks import receive_event

SETTINGS = dict(**RAZORPAY_TEST, RAZORPAY_WEBHOOK_SECRETS=('fixture-webhook-signing',), RAZORPAY_LIVE_APPROVED=False,
                FREE_ACCESS_ENABLED=True, MAISON_SANDBOX_QUALIFIERS=frozenset({QUALIFIER}), MAISON_SERVICE_TERRITORIES=('IN', 'US', 'GB'))
PROVIDER_ORDER = 'order_qualfixture'
PROVIDER_PAYMENT = 'pay_qualfixture'


@override_settings(**SETTINGS)
class QualifyRazorpaySandboxTests(TestCase):
    setUp_fixtures = fixtures.BillingStateMachineTests.setUp

    def setUp(self):
        self.setUp_fixtures()
        self.offers = open_founding_offers(self.staff)
        self.buyer = get_user_model().objects.create_user(QUALIFIER, 'Local-Qualifier-Test-Strong47', is_staff=True, is_verified=True)
        declare_residence(self.buyer, 'IN')
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / 'razorpay-sandbox-pass-test.json'
        self.pays = True
        for target, kwargs in (('billing.qualification._sleep', {}), ('billing.qualification._clock', {'side_effect': itertools.count(0, 5)}),
                               ('billing.provider_http.request_json', {'side_effect': AssertionError('no network in tests')})):
            patch(target, **kwargs).start()
        checkout_client = patch('billing.checkout.RazorpayClient').start()
        refund_client = patch('billing.refunds.RazorpayClient').start()
        self.addCleanup(patch.stopall)
        checkout_client.return_value.create_order.side_effect = lambda order: {
            'id': PROVIDER_ORDER, 'amount': order.total_minor, 'currency': order.currency, 'receipt': str(order.id)}
        checkout_client.return_value.fetch_payment.side_effect = self.payment_row
        refund_client.return_value.create_refund.side_effect = lambda refund: {
            'id': 'rfnd_qualfixture', 'payment_id': refund.payment.provider_payment_id, 'amount': refund.amount_minor,
            'currency': refund.currency, 'receipt': str(refund.pk), 'notes': {'maison_refund_id': str(refund.pk)}, 'status': 'processed'}
        self.checkout_client = checkout_client

    def payment_row(self, payment_id):
        order = Order.objects.get(provider_order_id=PROVIDER_ORDER)
        return {'id': payment_id, 'order_id': PROVIDER_ORDER, 'status': 'captured', 'captured': True,
                'amount': order.total_minor, 'currency': order.currency}

    def worker(self):
        """The real worker; once Razorpay knows the order, the buyer pays and Razorpay signs a webhook."""
        result = run_due_jobs()
        if self.pays and Order.objects.filter(provider_order_id=PROVIDER_ORDER).exists() and not PaymentEvent.objects.exists():
            body = json.dumps({'event': 'payment.captured', 'payload': {'payment': {'entity': {'id': PROVIDER_PAYMENT, 'order_id': PROVIDER_ORDER}}}})
            receive_event(json.loads(body), 'evt_qualfixture', hashlib.sha256(body.encode()).hexdigest())
            result = run_due_jobs()
        return result

    def run_command(self, buyer=QUALIFIER, approver='approver@example.test', wait='900'):
        out = io.StringIO()
        code = 0
        with patch('billing.qualification.run_worker', side_effect=self.worker):
            try:
                call_command('qualify_razorpay_sandbox', '--buyer', buyer, '--unit', 'month', '--approver', approver,
                             '--evidence', str(self.path), '--wait-seconds', wait, stdout=out)
            except CommandError as error:
                code = error.returncode
        evidence = json.loads(self.path.read_text())
        return code, evidence, {row['name']: row for row in evidence['steps']}, out.getvalue()

    def assert_safe(self, text):
        self.assertNotIn('@', text)
        self.assertNotIn('fixture-secret', text)
        self.assertNotIn('fixture-webhook-signing', text)
        self.assertNotIn('rzp_test_fixture', text)

    @override_settings(RAZORPAY_WEBHOOK_SECRETS=())
    def test_preflight_fails_closed_without_webhook_secret(self):
        code, evidence, steps, _ = self.run_command()
        self.assertEqual(code, 1)
        self.assertEqual(steps['preflight']['status'], 'failed')
        self.assertIn('webhook_signing_configured', steps['preflight']['facts']['failed_checks'])
        self.assertEqual({row['status'] for name, row in steps.items() if name not in ('preflight', 'test_offer_activated', 'test_offer_deactivated')},
                         {'not_observed'})
        self.assertEqual((steps['test_offer_activated']['status'], steps['test_offer_deactivated']['status']), ('passed', 'passed'))
        self.assertEqual(evidence['status'], 'failed')
        self.assertFalse(Order.objects.exists())
        self.checkout_client.assert_not_called()
        self.assertFalse(Offer.objects.filter(active=True, code='founding-pass-month').exists())

    def test_full_run_with_mocked_provider_writes_all_steps_passed(self):
        code, evidence, steps, out = self.run_command()
        self.assertEqual(code, 0, out)
        self.assertEqual(list(steps), ['test_offer_activated', 'preflight', 'order_created', 'buyer_paid', 'webhook_received', 'entitlement_platform',
                                       'sandbox_invoice', 'refund_processed', 'entitlement_revoked', 'live_refused', 'test_offer_deactivated'])
        self.assertEqual({row['status'] for row in steps.values()}, {'passed'})
        self.assertEqual((evidence['status'], evidence['provider'], evidence['mode']), ('passed', 'razorpay', 'test'))
        self.assertEqual(evidence['buyer_sha256'], hashlib.sha256(QUALIFIER.encode()).hexdigest())
        for field in ('generated_at', 'git_sha', 'steps'):
            self.assertIn(field, evidence)
        order = Order.objects.get()
        self.assertIn(f'/en/checkout/{order.id}/', out)
        self.assertEqual(steps['order_created']['facts']['checkout_path'], f'/en/checkout/{order.id}/')
        self.assertEqual(steps['buyer_paid']['facts']['verification_source'], 'razorpay_api_test')
        self.assertEqual(steps['webhook_received']['facts']['applied_events'], 1)
        self.assertEqual(steps['entitlement_platform']['facts']['term_seconds'], 2592000)
        self.assertEqual(steps['sandbox_invoice']['facts']['invoice_number'], f'SANDBOX-{order.id}')
        self.assertEqual(steps['refund_processed']['facts']['provider_refund_id'], 'rfnd_qualfixture')
        self.assertEqual(steps['live_refused']['facts']['mode_switch_refused'], 'provider_not_enabled')
        self.assertEqual(steps['live_refused']['facts']['unapproved_live_refused'], 'provider_not_enabled')
        # Owner answer (a): the test-only offer was switched on and off with an audit row each.
        from core.models import AuditEvent
        opened, closed = steps['test_offer_activated']['facts'], steps['test_offer_deactivated']['facts']
        self.assertEqual(AuditEvent.objects.get(pk=opened['audit_id']).action, 'billing.qualification_offer_opened')
        self.assertEqual(AuditEvent.objects.get(pk=closed['audit_id']).action, 'billing.qualification_offer_closed')
        self.assertEqual(closed['opened_audit_id'], opened['audit_id'])
        self.assertFalse(Offer.objects.get(pk=opened['offer_id']).active)
        # The rows behind the evidence: captured, then refunded and revoked.
        self.assertEqual(Payment.objects.get().status, 'refunded')
        self.assertEqual(Refund.objects.get().status, 'processed')
        self.assertIsNotNone(Entitlement.objects.get(order=order).revoked_at)
        self.assert_safe(self.path.read_text())
        self.assert_safe(out)

    def test_timeout_marks_needs_owner_not_failed_success(self):
        self.pays = False
        code, evidence, steps, _ = self.run_command(wait='1')
        self.assertEqual(code, 2)
        self.assertEqual(steps['order_created']['status'], 'passed')
        self.assertEqual(steps['buyer_paid']['status'], 'needs_owner')
        self.assertEqual(steps['buyer_paid']['facts']['waited_seconds'], 1)
        self.assertEqual(steps['test_offer_deactivated']['status'], 'passed')
        for name in ('webhook_received', 'entitlement_platform', 'sandbox_invoice', 'refund_processed', 'entitlement_revoked', 'live_refused'):
            self.assertEqual(steps[name]['status'], 'not_observed')
            self.assertEqual(steps[name]['facts'], {})
        self.assertEqual(evidence['status'], 'needs_owner')
        self.assertFalse(Payment.objects.exists())
        self.assertFalse(Entitlement.objects.exists())

    def test_buyer_must_be_qualifier(self):
        other = get_user_model().objects.create_user('other-staff@example.test', 'Local-Other-Staff-Strong47', is_staff=True, is_verified=True)
        declare_residence(other, 'IN')
        code, _, steps, _ = self.run_command(buyer='other-staff@example.test')
        self.assertEqual(code, 1)
        # Owner answer (a): only the single qualifier may switch the test-only offer on; nothing else runs.
        self.assertEqual((steps['test_offer_activated']['status'], steps['test_offer_activated']['facts']['error_code']),
                         ('failed', 'qualification_actor_refused'))
        self.assertEqual(steps['preflight']['status'], 'not_observed')
        self.assertNotIn('test_offer_deactivated', steps)
        self.assertFalse(Order.objects.exists())
        # F32: the qualifier is the owner's staff account only; a second listed account fails preflight too.
        self.path.unlink()
        with override_settings(MAISON_SANDBOX_QUALIFIERS=frozenset({QUALIFIER, 'other-staff@example.test'})):
            code, _, steps, _ = self.run_command()
        self.assertEqual(code, 1)
        self.assertEqual(steps['test_offer_activated']['facts']['error_code'], 'qualification_actor_refused')
        self.assertFalse(Order.objects.exists())

    def test_existing_evidence_is_never_overwritten(self):
        self.path.write_text('{}')
        with self.assertRaises(CommandError):
            call_command('qualify_razorpay_sandbox', '--buyer', QUALIFIER, '--unit', 'month', '--approver', 'approver@example.test',
                         '--evidence', str(self.path), stdout=io.StringIO())
        self.assertEqual(self.path.read_text(), '{}')
        self.assertFalse(Order.objects.exists())


class EvidenceTests(SimpleTestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / 'evidence.json'

    def test_evidence_refuses_secret_like_keys(self):
        evidence = Evidence(self.path, 'razorpay', mode='test', buyer='Owner@Example.test')
        for facts in ({'webhook_secret': 'x'}, {'api_key': 'x'}, {'KeyId': 'x'}, {'client_token': 'x'}, {'nested': {'access_token': 'x'}},
                      {'buyer': 'owner@example.test'}, {'rows': ['ok', 'a@b.test']}):
            with self.assertRaises(EvidenceUnsafe):
                evidence.step('preflight', 'passed', **facts)
        self.assertEqual(evidence.steps, [])
        evidence.step('preflight', 'passed', checks={'webhook_signing_configured': True})
        evidence._steps['preflight']['facts']['secret_value'] = 'x'  # tampered after recording
        with self.assertRaises(EvidenceUnsafe):
            evidence.write()
        self.assertFalse(self.path.exists())
        with self.assertRaises(ValueError):
            evidence.step('preflight', 'probably_passed')

    def test_evidence_refuses_credential_shapes_and_emails_in_keys(self):
        evidence = Evidence(self.path, 'razorpay', mode='test')
        refused = [
            {'note': 'rzp_test_AbC123'}, {'note': 'RZP_' + 'LIVE_' + 'AbC123'}, {'note': 'whsec_abc'}, {'note': 'pdl_sdbx_apikey_x'},
            {'note': 'pdl_' + 'live_' + 'x'}, {'note': 'pdl_ntfset_x'}, {'note': 'Bearer abcdefghijklmnop1234'}, {'note': 'basic dXNlcjpwYXNzd29yZDEyMzQ='},
            {'note': 'owner＠example.test'}, {'note': 'owner%40example.test'}, {'note': 'owner%2540example.test'},
            {'note': ['ok', {'deep': 'rzp_test_x'}]}, {'note': ('ok', 'whsec_x')},
            {'password': 'x'}, {'db_passwd': 'x'}, {'Authorization': 'x'}, {'credential_id': 'x'}, {'cookie': 'x'}, {'session_id': 'x'},
            {'owner@example.test': 1}, {'nested': {'owner＠example.test': 1}}, {'rows': [{'owner%40example.test': 1}]},
            {'rows': [{'rzp_test_x': 1}]},
        ]
        for facts in refused:
            with self.subTest(facts=facts), self.assertRaises(EvidenceUnsafe) as error:
                evidence.step('preflight', 'passed', **facts)
            self.assertNotIn('example.test', str(error.exception))
        self.assertEqual(evidence.steps, [])
        # Provider object ids the evidence records are not credentials.
        evidence.step('order_created', 'passed', provider_order_id='order_Abc123', provider_payment_id='pay_Abc123',
                      provider_refund_id='rfnd_Abc123', checkout_path='/en/checkout/0f0e/', status='created')
        self.assertEqual(evidence.status, 'passed')

    def test_write_hashes_buyer_and_reports_overall_status(self):
        evidence = Evidence(self.path, 'paddle', mode='sandbox', buyer='Owner@Example.test')

        def owner_action():
            raise NeedsOwner(waited_seconds=1)
        status = run_steps(evidence, [('preflight', lambda: {'ok': True}), ('buyer_paid', owner_action), ('refund', lambda: {'ok': True}),
                                      ('empty', lambda: {})])
        self.assertEqual(status, 'needs_owner')
        data = evidence.write()
        self.assertEqual(json.loads(self.path.read_text()), data)
        self.assertEqual(data['buyer_sha256'], hashlib.sha256(b'owner@example.test').hexdigest())
        self.assertEqual([row['status'] for row in data['steps']], ['passed', 'needs_owner', 'not_observed', 'not_observed'])
        self.assertNotIn('@', self.path.read_text())

    def test_unexpected_errors_fail_closed_with_code_only(self):
        evidence = Evidence(self.path, 'razorpay', mode='test')

        def boom():
            raise RuntimeError('leaks owner@example.test')
        self.assertEqual(run_steps(evidence, [('a', boom), ('b', lambda: {'ok': True})]), 'failed')
        self.assertEqual(evidence.steps[0]['facts'], {'error_code': 'unexpected_error', 'error_type': 'RuntimeError'})
        self.assertEqual(evidence.steps[1]['status'], 'not_observed')
        # A step returning no observed facts is never a pass.
        fresh = Evidence(self.path, 'razorpay')
        self.assertEqual(run_steps(fresh, [('a', lambda: {})]), 'failed')
