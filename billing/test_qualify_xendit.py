"""Attended Xendit test-mode Pass qualification (SG / PH / TH). Nothing here reaches Xendit.

`billing.xendit.XenditClient` is patched with recorded-style fixtures and the HTTP layer raises if reached. The buyer's
payment is simulated as Xendit delivering an authenticated invoice callback (`xendit_checkout.receive_event`), which the real
outbox worker reconciles through the (mocked) invoice API.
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
from django.test import TestCase, override_settings

from core.jobs import run_due_jobs
from . import xendit_checkout
from .models import Entitlement, Offer, Order, Payment, PaymentEvent, Refund
from .testing import declare_residence
from .test_xendit import CASES, CONFIG, INVOICE, fixture

QUALIFIER = 'owner-staff@example.test'
APPROVER = 'approver@example.test'
SETTINGS = dict(CONFIG, FREE_ACCESS_ENABLED=True, MAISON_SANDBOX_QUALIFIERS=frozenset({QUALIFIER}))
REFUND_ID = 'rfd-' + INVOICE


@override_settings(**SETTINGS)
class QualifyXenditSandboxTests(TestCase):
    market = 'SG'

    def setUp(self):
        self.buyer = get_user_model().objects.create_user(QUALIFIER, 'Local-Qualifier-Test-Strong47', is_staff=True, is_verified=True)
        declare_residence(self.buyer, self.market)
        self.approver = get_user_model().objects.create_superuser(APPROVER, 'Local-Approver-Test-Strong47')
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / 'xendit-sandbox-test.json'
        self.pays = True
        for target, kwargs in (('billing.qualification._sleep', {}), ('billing.qualification._clock', {'side_effect': itertools.count(0, 5)}),
                               ('billing.provider_http.request_json', {'side_effect': AssertionError('no network in tests')})):
            patch(target, **kwargs).start()
        self.addCleanup(patch.stopall)
        self.client_class = patch('billing.xendit.XenditClient').start()
        self.fake = self.client_class.return_value
        self.fake.create_invoice.side_effect = lambda order, *a, **k: fixture('invoice-pending.json', order, market=self.market)
        self.fake.fetch_invoice.side_effect = self.invoice_row
        self.fake.create_refund.side_effect = lambda refund: fixture('refund-succeeded.json', refund.payment.order, refund, self.market)
        self.fake.fetch_refund.side_effect = lambda rid: fixture('refund-succeeded.json', Order.objects.get(), Refund.objects.get(), self.market)

    def invoice_row(self, invoice_id):
        order = Order.objects.get(provider_order_id=invoice_id)
        name = 'invoice-paid.json' if self.paid_now else 'invoice-pending.json'
        return fixture(name, order, market=self.market)

    paid_now = False

    def worker(self):
        """The real worker; once Xendit has the invoice, the buyer pays and Xendit delivers the callback."""
        result = run_due_jobs()
        if self.pays and Order.objects.filter(provider_order_id=INVOICE).exists() and not PaymentEvent.objects.exists():
            self.paid_now = True
            order = Order.objects.get()
            xendit_checkout.receive_event(fixture('webhook-invoice-paid.json', order, market=self.market), 'wh-qualfixture')
            result = run_due_jobs()
        return result

    def run_command(self, buyer=QUALIFIER, approver=APPROVER, wait='900', market=None):
        out = io.StringIO()
        code = 0
        with patch('billing.qualification.run_worker', side_effect=self.worker):
            try:
                call_command('qualify_xendit_sandbox', '--market', market or self.market, '--buyer', buyer, '--approver', approver,
                             '--evidence', str(self.path), '--wait-seconds', wait, stdout=out)
            except CommandError as error:
                code = error.returncode
        evidence = json.loads(self.path.read_text())
        return code, evidence, {row['name']: row for row in evidence['steps']}, out.getvalue()

    def assert_safe(self, text):
        self.assertNotIn('@', text)
        self.assertNotIn('xnd_', text)
        self.assertNotIn('cb-token', text)

    def test_full_run_with_mocked_provider_writes_all_steps_passed(self):
        code, evidence, steps, out = self.run_command()
        self.assertEqual(code, 0, out)
        self.assertEqual(list(steps), ['test_offer_activated', 'preflight', 'order_created', 'buyer_paid', 'webhook_received', 'provider_shape',
                                       'entitlement_platform', 'sandbox_invoice', 'refund_processed', 'entitlement_revoked', 'live_refused',
                                       'test_offer_deactivated'])
        self.assertEqual({row['status'] for row in steps.values()}, {'passed'})
        self.assertEqual((evidence['status'], evidence['provider'], evidence['mode']), ('passed', 'xendit', 'test'))
        self.assertEqual(evidence['buyer_sha256'], hashlib.sha256(QUALIFIER.encode()).hexdigest())
        order = Order.objects.get()
        self.assertEqual(steps['order_created']['facts']['checkout_path'], f'/en/checkout/{order.id}/')
        self.assertEqual(steps['order_created']['facts']['currency'], 'SGD')
        self.assertEqual(steps['buyer_paid']['facts']['verification_source'], 'xendit_api_test')
        self.assertEqual(steps['webhook_received']['facts']['applied_events'], 1)
        shape = steps['provider_shape']['facts']
        self.assertEqual((shape['missing_expected_fields'], shape['status_observed'], shape['external_id_is_order']), ([], 'PAID', True))
        self.assertIn('payment_id', shape['observed_fields'])
        self.assertEqual(steps['entitlement_platform']['facts']['term_seconds'], 2592000)
        invoice = steps['sandbox_invoice']['facts']
        self.assertEqual(invoice['invoice_number'], f'SANDBOX-{order.id}')
        self.assertEqual(invoice['net_minor'] + invoice['tax_minor'], order.total_minor)
        refund = steps['refund_processed']['facts']
        self.assertEqual((refund['provider_refund_id'], refund['provider_status_observed']), (REFUND_ID, 'SUCCEEDED'))
        self.assertEqual(steps['live_refused']['facts']['mode_switch_refused'], 'provider_not_enabled')
        self.assertEqual(steps['live_refused']['facts']['approved_live_checkout_refused'], 'provider_not_enabled')
        from core.models import AuditEvent
        opened, closed = steps['test_offer_activated']['facts'], steps['test_offer_deactivated']['facts']
        self.assertEqual(AuditEvent.objects.get(pk=opened['audit_id']).action, 'billing.qualification_offer_opened')
        self.assertEqual(AuditEvent.objects.get(pk=closed['audit_id']).action, 'billing.qualification_offer_closed')
        self.assertFalse(Offer.objects.get(pk=opened['offer_id']).active)
        self.assertEqual(Payment.objects.get().status, 'refunded')
        self.assertEqual(Refund.objects.get().status, 'processed')
        self.assertIsNotNone(Entitlement.objects.get(order=order).revoked_at)
        self.assert_safe(self.path.read_text())
        self.assert_safe(out)

    @override_settings(XENDIT_CALLBACK_TOKENS=())
    def test_preflight_fails_closed_without_callback_token(self):
        code, evidence, steps, _ = self.run_command()
        self.assertEqual(code, 1)
        self.assertEqual(steps['preflight']['status'], 'failed')
        failed = steps['preflight']['facts']['failed_checks']
        self.assertIn('configuration_complete', failed)
        self.assertIn('callback_verification_configured', failed)
        self.assertEqual(steps['test_offer_deactivated']['status'], 'passed')
        self.assertFalse(Order.objects.exists())
        self.fake.create_invoice.assert_not_called()

    @override_settings(XENDIT_TAX={})
    def test_missing_tax_fails_closed_before_any_order(self):
        code, evidence, steps, _ = self.run_command()
        self.assertEqual(code, 1)
        self.assertEqual((steps['test_offer_activated']['status'], steps['test_offer_activated']['facts']['error_code']), ('failed', 'tax_not_configured'))
        self.assertFalse(Order.objects.exists())
        self.assertFalse(Offer.objects.filter(active=True).exists())

    @override_settings(XENDIT_PASS_PRICES={})
    def test_missing_price_fails_closed_before_any_order(self):
        code, _, steps, _ = self.run_command()
        self.assertEqual(code, 1)
        self.assertEqual(steps['test_offer_activated']['facts']['error_code'], 'XENDIT_PRICE_MISSING')
        self.assertFalse(Order.objects.exists())

    def test_buyer_residence_must_match_market(self):
        self.buyer.billing_residence.delete() if hasattr(self.buyer, 'billing_residence') else None
        from accounts.models import BillingResidence
        BillingResidence.objects.filter(user=self.buyer).update(country='TH', edge_country='TH')
        code, _, steps, _ = self.run_command()
        self.assertEqual(code, 1)
        self.assertEqual(steps['preflight']['status'], 'failed')
        self.assertIn('buyer_residence_in_market', steps['preflight']['facts']['failed_checks'])
        self.assertEqual(steps['test_offer_deactivated']['status'], 'passed')
        self.assertFalse(Order.objects.exists())
        self.assertFalse(Offer.objects.filter(active=True).exists())

    def test_timeout_marks_needs_owner_not_failed_success(self):
        self.pays = False
        code, evidence, steps, _ = self.run_command(wait='1')
        self.assertEqual(code, 2)
        self.assertEqual(steps['order_created']['status'], 'passed')
        self.assertEqual(steps['buyer_paid']['status'], 'needs_owner')
        self.assertEqual(steps['test_offer_deactivated']['status'], 'passed')
        for name in ('webhook_received', 'provider_shape', 'entitlement_platform', 'sandbox_invoice', 'refund_processed', 'entitlement_revoked',
                     'live_refused'):
            self.assertEqual(steps[name]['status'], 'not_observed')
        self.assertEqual(evidence['status'], 'needs_owner')
        self.assertFalse(Payment.objects.exists())
        self.assertFalse(Entitlement.objects.exists())

    def test_unexpected_provider_shape_fails_rather_than_guessing(self):
        original = self.invoice_row

        def renamed(invoice_id):
            row = dict(original(invoice_id))
            row['amount_paid'] = row.pop('amount')  # Xendit renamed the amount key: the assumption must fail loudly
            return row
        calls = []

        def once(invoice_id):
            calls.append(invoice_id)
            # The worker's reconcile reads the assumed shape; only the command's own fresh read sees the change.
            return renamed(invoice_id) if self.state_after_payment() else original(invoice_id)
        self.state_after_payment = lambda: Payment.objects.filter(status='captured').exists()
        self.fake.fetch_invoice.side_effect = once
        code, _, steps, _ = self.run_command()
        self.assertEqual(code, 1)
        self.assertEqual(steps['provider_shape']['status'], 'failed')
        self.assertEqual(steps['provider_shape']['facts'].get('error_code'), 'provider_response_invalid')
        self.assertEqual(steps['entitlement_platform']['status'], 'not_observed')
        self.assertEqual(steps['test_offer_deactivated']['status'], 'passed')

    def test_buyer_must_be_the_single_qualifier(self):
        other = get_user_model().objects.create_user('other-staff@example.test', 'Local-Other-Staff-Strong47', is_staff=True, is_verified=True)
        declare_residence(other, self.market)
        code, _, steps, _ = self.run_command(buyer='other-staff@example.test')
        self.assertEqual(code, 1)
        self.assertEqual(steps['test_offer_activated']['facts']['error_code'], 'qualification_actor_refused')
        self.assertEqual(steps['preflight']['status'], 'not_observed')
        self.assertNotIn('test_offer_deactivated', steps)
        self.assertFalse(Order.objects.exists())

    def test_existing_evidence_is_never_overwritten(self):
        self.path.write_text('{}')
        with self.assertRaises(CommandError):
            call_command('qualify_xendit_sandbox', '--market', 'SG', '--buyer', QUALIFIER, '--approver', APPROVER,
                         '--evidence', str(self.path), stdout=io.StringIO())
        self.assertEqual(self.path.read_text(), '{}')
        self.assertFalse(Order.objects.exists())

    def test_unknown_market_is_refused(self):
        with self.assertRaises(CommandError):
            call_command('qualify_xendit_sandbox', '--market', 'IN', '--buyer', QUALIFIER, '--approver', APPROVER,
                         '--evidence', str(self.path), stdout=io.StringIO())
