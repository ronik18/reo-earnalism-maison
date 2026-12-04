"""Attended Paddle sandbox Pass qualification (Task 8; spec section 10; preflight F7, F9, F30, F32, F36) and the evidence
hardening carried from the Task 7 review.

`billing.paddle.PaddleClient` is patched with a small stateful fake and the HTTP layer raises if reached: no network.
The buyer's payment is simulated as Paddle completing the transaction and delivering a signed `transaction.completed`
webhook to the real webhook view; the real outbox worker then reads the (fake) Paddle API. Sandbox's automatic refund
approval is simulated the same way with a signed `adjustment.updated`. The synthetic fixtures stay as they are (F30).
"""
import copy
import hashlib
import hmac
import io
import itertools
import json
import tempfile
import time
import uuid
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import RequestFactory, SimpleTestCase, TestCase, override_settings
from django.utils import timezone

from core.api import DomainError
from core.jobs import run_due_jobs
from core.models import OutboxJob
from .models import Entitlement, Order, Payment, PaymentEvent, Refund
from .qualification import Evidence, EvidenceUnsafe, NotObserved, run_steps
from .subscription_models import Subscription
from .test_paddle_checkout import FIXTURES, GB_TOTALS, PADDLE_SANDBOX, completed_txn, created_txn, customer_for, fixture, open_market, price_for, PRICE_IDS
from .testing import declare_residence

QUALIFIER = 'owner-staff@example.test'
SECRET = PADDLE_SANDBOX['PADDLE_WEBHOOK_SECRETS'][0]
SETTINGS = dict(PADDLE_SANDBOX, FREE_ACCESS_ENABLED=True, MAISON_SANDBOX_QUALIFIERS=frozenset({QUALIFIER}))
TXN = 'txn_01qualifysandbox000000000a'
SUB = 'sub_01qualifysandbox000000000a'
STEPS = ['test_offer_activated', 'preflight', 'order_created', 'buyer_paid', 'webhook_verified', 'tax_recorded', 'subscription_active',
         'entitlement_to_period_end', 'portal_link', 'cancel_scheduled', 'refund_processed', 'entitlement_revoked', 'subscription_cancelled',
         'renewal', 'live_refused', 'test_offer_deactivated']
RUN_STEPS = STEPS[:-1]  # test_offer_deactivated is the finally's step


def new_id(prefix):
    return prefix + '_' + uuid.uuid4().hex[:26]


class FakePaddle:
    """Paddle sandbox as the fake sees it: one transaction, its subscription and one refund adjustment."""

    def __init__(self, test):
        self.test = test
        self.paid = False
        self.txn = None
        self.cancelled = False
        self.canceled_now = False
        self.portal_answer = None
        self.adjustment = None
        self.calls = []

    def get_price(self, price_id):
        self.calls.append('get_price')
        price = price_for(next(code for code, value in PRICE_IDS.items() if value == price_id))
        if self.paid and getattr(self.test, 'paid_price_tax_mode', None):
            price['tax_mode'] = self.test.paid_price_tax_mode  # the dashboard mode flipped after the preflight read
        return price

    def list_customers(self, email):
        return []

    def create_customer(self, email):
        self.calls.append('create_customer')
        return {'id': customer_for(self.test.owner), 'email': email, 'status': 'active'}

    def create_transaction(self, order, customer_id, price_id):
        self.calls.append('create_transaction')
        self.order = order
        return created_txn(order, customer_id, price_id, TXN)

    def get_transaction(self, txn_id):
        assert txn_id == TXN
        if not self.paid:
            return {**created_txn(self.order, customer_for(self.test.owner), PRICE_IDS[self.order.offer.code], TXN)}
        if self.txn is None:
            order = Order.objects.select_related('offer', 'user').get(pk=self.order.pk)
            self.txn = completed_txn(order, subscription_id=SUB, **self.test.txn_changes)
            for key, value in self.test.totals_changes.items():
                self.txn['details']['totals'][key] = value
        return copy.deepcopy(self.txn)

    def get_subscription(self, sub_id):
        record = copy.deepcopy(fixture('api-subscription-us-cancel-scheduled.json' if self.cancelled else 'api-subscription-us-active.json'))
        period = self.txn['billing_period']
        record.update(id=sub_id, customer_id=customer_for(self.test.owner), current_billing_period=period, next_billed_at=period['ends_at'])
        if self.cancelled:
            record['scheduled_change'] = {'action': 'cancel', 'effective_at': period['ends_at'], 'resume_at': None}
        if self.canceled_now:
            record.update(status='canceled', scheduled_change=None, canceled_at=timezone.now().isoformat(), next_billed_at=None)
        return record

    def cancel_subscription(self, sub_id, effective_from='next_billing_period'):
        self.calls.append('cancel_subscription:' + effective_from)
        assert effective_from in ('next_billing_period', 'immediately')
        if effective_from == 'immediately':
            self.canceled_now = True
        else:
            self.cancelled = True
        return self.get_subscription(sub_id)

    def create_portal_session(self, customer_id, subscription_ids=()):
        self.calls.append('create_portal_session')
        return self.portal_answer or {**fixture('api-portal-session.json'), 'customer_id': customer_id}

    def create_refund(self, txn_id, refund):
        self.calls.append('create_refund')
        record = copy.deepcopy(json.loads((FIXTURES / 'api-adjustment-us-refund-approved.json').read_text())['data'][0])
        record.update(id=new_id('adj'), transaction_id=txn_id, status='pending_approval', reason=f'Maison refund {refund.id}',
                      subscription_id=SUB, customer_id=customer_for(self.test.owner))
        record['totals'].update(total=str(refund.payment.amount_minor), currency_code=refund.payment.currency)
        # Task 10: the refunded earnings share is read from payout_totals in the payment's payout currency.
        record['payout_totals'].update(currency_code=refund.payment.payout_currency, earnings=str(refund.payment.payout_earnings_minor))
        self.adjustment = record
        return copy.deepcopy(record)

    def get_adjustment(self, adj_id):
        assert self.adjustment and self.adjustment['id'] == adj_id
        return copy.deepcopy(self.adjustment)

    def list_adjustments(self, txn_id):
        return [copy.deepcopy(self.adjustment)] if self.adjustment else []


@override_settings(**SETTINGS)
class QualifyPaddleSandboxTests(TestCase):
    market = 'US'

    def setUp(self):
        self.owner = get_user_model().objects.create_superuser(QUALIFIER, 'Local-Qualifier-Test-Strong47')
        self.owner.is_verified = True; self.owner.save()
        declare_residence(self.owner, self.market)
        open_market(self.owner, 'US')
        open_market(self.owner, 'GB')
        # As in production before a run (concern 1 of the first report): nothing approved, active or merchant-approved;
        # the run's audited test_offer_activated step switches the bought unit on (owner answer (a)).
        from .models import Offer
        from .subscription_models import BillingPlan
        Offer.objects.update(approved=False, active=False)
        BillingPlan.objects.update(merchant_approved_at=None)
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / f'paddle-sandbox-{self.market}-test.json'
        self.pays = True
        self.txn_changes, self.totals_changes = {}, {}
        self.fake = FakePaddle(self)
        for target, kwargs in (('billing.qualification._sleep', {}), ('billing.qualification._clock', {'side_effect': itertools.count(0, 5)}),
                               ('billing.provider_http.request_json', {'side_effect': AssertionError('no network in tests')})):
            patch(target, **kwargs).start()
        self.client_class = patch('billing.paddle.PaddleClient', return_value=self.fake).start()
        self.addCleanup(patch.stopall)

    def deliver(self, event_type, resource_id):
        """Paddle signs and POSTs a webhook to the real view (signature verified before JSON)."""
        from .views import paddle_webhook
        raw = json.dumps({'event_id': new_id('evt'), 'event_type': event_type, 'occurred_at': timezone.now().isoformat(),
                          'notification_id': new_id('ntf'), 'data': {'id': resource_id}}).encode()
        ts = str(int(time.time()))
        signature = hmac.new(SECRET.encode(), ts.encode() + b':' + raw, hashlib.sha256).hexdigest()
        request = RequestFactory().post('/api/v1/webhooks/paddle', data=raw, content_type='application/json',
                                        HTTP_PADDLE_SIGNATURE=f'ts={ts};h1={signature}')
        from django.contrib.auth.models import AnonymousUser
        request.user = AnonymousUser()
        response = paddle_webhook(request)
        self.assertEqual(response.status_code, 200, response.content)

    def worker(self):
        """The real worker; once Paddle has the transaction the buyer pays, and sandbox approves the refund later."""
        result = run_due_jobs()
        if self.pays and not self.fake.paid and Order.objects.filter(provider_order_id=TXN).exists():
            self.fake.paid = True
            self.deliver('transaction.completed', TXN)
            result = run_due_jobs()
        adjustment = self.fake.adjustment
        if adjustment and adjustment['status'] == 'pending_approval' and Refund.objects.filter(status='pending').exists():
            adjustment['status'] = 'approved'  # sandbox auto-approval (about every 10 minutes)
            self.deliver('adjustment.updated', adjustment['id'])
            result = run_due_jobs()
        return result

    def run_command(self, wait='1800', market=None):
        out = io.StringIO()
        code = 0
        with patch('billing.qualification.run_worker', side_effect=self.worker):
            try:
                call_command('qualify_paddle_sandbox', '--market', market or self.market, '--buyer', QUALIFIER, '--unit', 'month',
                             '--approver', QUALIFIER, '--evidence', str(self.path), '--wait-seconds', wait, stdout=out)
            except CommandError as error:
                code = error.returncode
        evidence = json.loads(self.path.read_text())
        return code, evidence, {row['name']: row for row in evidence['steps']}, out.getvalue()

    def assert_safe(self, text):
        for needle in ('@', 'pdl_sdbx_', 'pdl_ntfset_', 'test_fixturetoken', 'customer-portal.paddle.example/overview', SECRET):
            self.assertNotIn(needle, text)

    def test_full_run_with_mocked_paddle_passes(self):
        code, evidence, steps, out = self.run_command()
        self.assertEqual(code, 0, out)
        self.assertEqual(list(steps), STEPS)
        self.assertEqual({name: row['status'] for name, row in steps.items() if name != 'renewal'}, {name: 'passed' for name in STEPS if name != 'renewal'})
        # Owner answers (a) and (b): audited switch-on/off of the bought unit's test-only offer; immediate cancel of the
        # test-only subscription confirmed by a Paddle GET.
        from core.models import AuditEvent
        from .models import Offer
        opened, closed = steps['test_offer_activated']['facts'], steps['test_offer_deactivated']['facts']
        self.assertEqual(AuditEvent.objects.get(pk=opened['audit_id']).action, 'billing.qualification_offer_opened')
        self.assertEqual(AuditEvent.objects.get(pk=closed['audit_id']).action, 'billing.qualification_offer_closed')
        self.assertEqual((opened['previous_active'], opened['merchant_approval_set'], closed['offer_active']), (False, True, False))
        self.assertFalse(Offer.objects.filter(active=True).exists())
        cancelled = steps['subscription_cancelled']['facts']
        self.assertEqual((cancelled['paddle_status'], cancelled['local_status'], cancelled['effective_from']), ('canceled', 'cancelled', 'immediately'))
        self.assertTrue(steps['portal_link']['facts']['reauth_stamped_by_command'])
        # F36: the renewal is never observed in the attended window, and that alone does not fail the run.
        self.assertEqual((steps['renewal']['status'], steps['renewal']['required']), ('not_observed', False))
        self.assertEqual(steps['renewal']['facts']['reason'], 'renewal_not_due_in_attended_window')
        self.assertTrue(steps['renewal']['facts']['cancel_at_period_end'])
        self.assertEqual((evidence['status'], evidence['provider'], evidence['mode']), ('passed', 'paddle', 'sandbox'))
        self.assertEqual(evidence['buyer_sha256'], hashlib.sha256(QUALIFIER.encode()).hexdigest())
        order = Order.objects.get()
        self.assertIn(f'/en/checkout/{order.id}/', out)
        self.assertEqual(steps['order_created']['facts']['provider_order_id'], TXN)
        self.assertEqual(steps['buyer_paid']['facts']['verification_source'], 'paddle_api_sandbox')
        self.assertTrue(steps['webhook_verified']['facts']['signature_verified'])
        self.assertEqual((steps['webhook_verified']['facts']['event_type'], steps['webhook_verified']['facts']['event_status']),
                         ('transaction.completed', 'applied'))
        tax = steps['tax_recorded']['facts']
        self.assertEqual((tax['tax_minor'], tax['fee_minor'], tax['earnings_minor'], tax['total_minor']), (33, 55, 344, 432))
        self.assertTrue(tax['identity_holds'])
        self.assertTrue(tax['stored_equals_fetched'])
        # F7: the id shapes observed on the (real, at 8.6) records are recorded.
        shapes = {**steps['preflight']['facts']['id_shapes'], **tax['id_shapes'], **steps['webhook_verified']['facts']['id_shapes'],
                  **steps['refund_processed']['facts']['id_shapes']}
        self.assertEqual(set(shapes), {'pri_month', 'pri_year', 'txn', 'ctm', 'sub', 'pri', 'evt', 'adj'})
        self.assertTrue(all(shapes.values()))
        self.assertEqual(steps['subscription_active']['facts']['paddle_status'], 'active')
        self.assertEqual(steps['entitlement_to_period_end']['facts']['valid_until'], steps['entitlement_to_period_end']['facts']['paddle_period_end'])
        portal = steps['portal_link']['facts']
        self.assertEqual((portal['http_status'], portal['url_stored'], portal['cache_control']), (200, False, 'private, no-store'))
        cancel = steps['cancel_scheduled']['facts']
        self.assertEqual((cancel['scheduled_change_action'], cancel['paddle_status'], cancel['paid_period_kept']), ('cancel', 'active', True))
        refund = steps['refund_processed']['facts']
        self.assertEqual((refund['adjustment_status'], refund['adjustment_action'], refund['adjustment_type']), ('approved', 'refund', 'full'))
        self.assertEqual(steps['live_refused']['facts']['env_switch_refused'], 'provider_not_enabled')
        self.assertEqual(steps['live_refused']['facts']['unapproved_live_refused'], 'provider_not_enabled')
        self.assertTrue(steps['live_refused']['facts']['qualifier_refused_in_live'])
        # The rows behind the evidence: paid, cancel scheduled, refunded and revoked; one Paddle POST of each kind.
        self.assertEqual(Payment.objects.get().status, 'refunded')
        self.assertEqual(Refund.objects.get().status, 'processed')
        self.assertIsNotNone(Entitlement.objects.get(order=order).revoked_at)
        self.assertEqual((Subscription.objects.get().status, Subscription.objects.get().cancel_at_period_end), ('cancelled', True))
        for call in ('create_transaction', 'cancel_subscription:next_billing_period', 'cancel_subscription:immediately', 'create_refund',
                     'create_portal_session'):
            self.assertEqual(self.fake.calls.count(call), 1, call)
        self.assert_safe(self.path.read_text())
        self.assert_safe(out)

    @override_settings(PADDLE_ENV='live')
    def test_preflight_refuses_live_env(self):
        code, evidence, steps, _ = self.run_command()
        self.assertEqual(code, 1)
        # Live mode refuses switching the test-only offer on; nothing else runs.
        self.assertEqual((steps['test_offer_activated']['status'], steps['test_offer_activated']['facts']['error_code']),
                         ('failed', 'provider_not_test_mode'))
        self.assertEqual((evidence['mode'], evidence['status']), ('live', 'failed'))
        self.assertEqual({row['status'] for name, row in steps.items() if name != 'test_offer_activated'}, {'not_observed'})
        self.assertFalse(Order.objects.exists())
        self.assertEqual(self.fake.calls, [])
        # The preflight itself, reached directly, also fails closed with no Paddle client call.
        steps_seen = self.preflight_alone()
        for check in ('paddle_sandbox_env', 'configuration_complete', 'purchase_gate_admits_buyer'):
            self.assertIn(check, steps_seen['failed_checks'])
        self.assertEqual(self.fake.calls, [])

    @override_settings(PADDLE_ENV='live', PADDLE_LIVE_APPROVED=True, PADDLE_API_KEY='pdl_live_apikey_fixture', PADDLE_CLIENT_TOKEN='live_fixturetoken')
    def test_live_approved_preflight_makes_no_paddle_call(self):
        # Review fix 3: a complete, approved live configuration still never builds a client or GETs a price.
        from . import paddle
        paddle.configuration()  # the live configuration itself is complete
        code, _, steps, _ = self.run_command()
        self.assertEqual((code, steps['test_offer_activated']['facts']['error_code']), (1, 'provider_not_test_mode'))
        facts = self.preflight_alone()
        self.assertIn('paddle_sandbox_env', facts['failed_checks'])
        self.assertIn('live_not_approved', facts['failed_checks'])
        self.assertNotIn('configuration_complete', facts['failed_checks'])
        self.assertEqual(facts['error_codes'].get('verify_price_month'), 'not_checked')
        self.assertEqual(self.fake.calls, [])
        self.assertEqual(self.client_class.call_count, 0)

    def preflight_alone(self):
        from .management.commands.qualify_paddle_sandbox import Command
        from .qualification import StepFailed
        command = Command(stdout=io.StringIO())
        command.market, command.unit, command.buyer_email, command.approver_email = self.market, 'month', QUALIFIER, QUALIFIER
        command.state = {}
        with self.assertRaises(StepFailed) as failed:
            command.step_preflight()
        return failed.exception.facts

    def test_identity_failure_is_recorded_failed(self):
        # F9: earnings off by one on the fetched record: the worker stores no Payment and holds the job; the run fails.
        self.totals_changes = {'earnings': '343'}
        code, evidence, steps, _ = self.run_command()
        self.assertEqual(code, 1)
        for name in ('preflight', 'order_created', 'buyer_paid', 'webhook_verified'):
            self.assertEqual(steps[name]['status'], 'passed', name)
        self.assertFalse(steps['buyer_paid']['facts']['payment_recorded'])
        tax = steps['tax_recorded']
        self.assertEqual(tax['status'], 'failed')
        self.assertEqual((tax['facts']['error_code'], tax['facts']['identity_holds'], tax['facts']['payment_rows']), ('totals_identity_failed', False, 0))
        self.assertEqual((tax['facts']['tax_minor'], tax['facts']['fee_minor'], tax['facts']['earnings_minor'], tax['facts']['total_minor']), (33, 55, 343, 432))
        for name in RUN_STEPS[RUN_STEPS.index('tax_recorded') + 1:]:
            self.assertEqual(steps[name]['status'], 'not_observed', name)
        self.assertEqual(steps['test_offer_deactivated']['status'], 'passed')
        self.assertEqual(evidence['status'], 'failed')
        self.assertFalse(Payment.objects.exists())
        self.assertFalse(Entitlement.objects.exists())
        self.assertFalse(Subscription.objects.exists())
        job = OutboxJob.objects.get(kind='payment_event_reconcile', payload__resource_id=TXN)
        self.assertEqual((job.status, job.error_code), ('blocked', 'awaiting_resolution'))
        self.assertEqual(PaymentEvent.objects.get().status, 'received')

    def test_held_payment_with_balanced_totals_still_fails(self):
        # A completed transaction held for another reason (an origin that is not a Pass payment) is never a pass.
        self.txn_changes = {'origin': 'subscription_charge'}
        code, _, steps, _ = self.run_command()
        self.assertEqual(code, 1)
        self.assertEqual(steps['tax_recorded']['status'], 'failed')
        self.assertEqual((steps['tax_recorded']['facts']['error_code'], steps['tax_recorded']['facts']['identity_holds']), ('payment_not_recorded', True))
        self.assertFalse(Payment.objects.exists())

    def test_timeout_marks_needs_owner(self):
        self.pays = False
        code, evidence, steps, _ = self.run_command(wait='1')
        self.assertEqual(code, 2)
        self.assertEqual(steps['order_created']['status'], 'passed')
        self.assertEqual((steps['buyer_paid']['status'], steps['buyer_paid']['facts']['waited_seconds']), ('needs_owner', 1))
        for name in RUN_STEPS[RUN_STEPS.index('buyer_paid') + 1:]:
            self.assertEqual((steps[name]['status'], steps[name]['facts']), ('not_observed', {}), name)
        self.assertEqual(steps['test_offer_deactivated']['status'], 'passed')
        self.assertEqual(evidence['status'], 'needs_owner')
        self.assertFalse(Payment.objects.exists())

    def test_buyer_must_be_the_only_qualifier(self):
        with override_settings(MAISON_SANDBOX_QUALIFIERS=frozenset({QUALIFIER, 'other-staff@example.test'})):
            code, _, steps, _ = self.run_command()
        self.assertEqual(code, 1)
        self.assertEqual(steps['test_offer_activated']['facts']['error_code'], 'qualification_actor_refused')
        self.assertEqual(steps['preflight']['status'], 'not_observed')
        self.assertFalse(Order.objects.exists())

    def test_mid_run_failure_still_cancels_and_deactivates(self):
        # Paddle answers the portal for another customer: portal_link fails after the subscription is bound. The finally
        # still cancels the test-only subscription immediately and switches the offer off; the run exits 1.
        self.fake.portal_answer = {**fixture('api-portal-session.json'), 'customer_id': 'ctm_01fixtureothercustomer0000'}
        code, evidence, steps, _ = self.run_command()
        self.assertEqual(code, 1)
        self.assertEqual((steps['portal_link']['status'], evidence['status']), ('failed', 'failed'))
        for name in ('cancel_scheduled', 'refund_processed', 'entitlement_revoked', 'renewal', 'live_refused'):
            self.assertEqual(steps[name]['status'], 'not_observed', name)
        self.assertEqual(steps['subscription_cancelled']['status'], 'passed')
        self.assertEqual(steps['subscription_cancelled']['facts']['paddle_status'], 'canceled')
        self.assertEqual(steps['test_offer_deactivated']['status'], 'passed')
        self.assertEqual(Subscription.objects.get().status, 'cancelled')
        self.assertIn('cancel_subscription:immediately', self.fake.calls)
        self.assertNotIn('cancel_subscription:next_billing_period', self.fake.calls)
        from .models import Offer
        self.assertFalse(Offer.objects.filter(active=True).exists())

    def test_preflight_requires_matching_residence_and_verified_prices(self):
        # A US buyer qualifying the GB market fails on residence; a Paddle price that differs fails verify_price.
        code, _, steps, _ = self.run_command(market='GB')
        self.assertEqual(code, 1)
        self.assertIn('buyer_residence_matches_market', steps['preflight']['facts']['failed_checks'])
        self.path.unlink()
        self.fake.get_price = lambda price_id: price_for(next(c for c, p in PRICE_IDS.items() if p == price_id), amount='1')
        code, _, steps, _ = self.run_command()
        self.assertEqual(code, 1)
        self.assertEqual(steps['preflight']['facts']['failed_checks'], ['verify_price_month', 'verify_price_year'])
        self.assertEqual(steps['preflight']['facts']['error_codes']['verify_price_month'], 'provider_price_mismatch')
        self.assertFalse(Order.objects.exists())

    def test_existing_evidence_is_never_overwritten(self):
        self.path.write_text('{}')
        with self.assertRaises(CommandError):
            call_command('qualify_paddle_sandbox', '--market', 'US', '--buyer', QUALIFIER, '--unit', 'month', '--approver', QUALIFIER,
                         '--evidence', str(self.path), stdout=io.StringIO())
        self.assertEqual(self.path.read_text(), '{}')
        self.assertFalse(Order.objects.exists())

    def test_tax_mode_is_recorded_and_matches_what_the_buyer_was_shown(self):
        code, evidence, steps, out = self.run_command()
        self.assertEqual(code, 0, out)
        tax = steps['tax_recorded']['facts']
        expected = {'US': ('external', 'plus_tax'), 'GB': ('internal', 'tax_included')}[self.market]
        self.assertEqual((tax['expected_tax_mode'], tax['price_tax_mode'], tax['tax_display']), (expected[0], expected[0], expected[1]))
        self.assertTrue(tax['amount_matches_tax_mode'])
        self.assertTrue(tax['tax_mode_holds'])

    def test_a_tax_mode_that_differs_from_the_displayed_one_fails_the_run(self):
        self.paid_price_tax_mode = 'internal' if self.market == 'US' else 'external'
        code, evidence, steps, out = self.run_command()
        self.assertEqual(code, 1)
        self.assertEqual((steps['tax_recorded']['status'], steps['tax_recorded']['facts']['error_code']), ('failed', 'tax_mode_mismatch'))
        self.assertFalse(steps['tax_recorded']['facts']['tax_mode_holds'])
        self.assertNotEqual(steps['tax_recorded']['facts']['price_tax_mode'], steps['tax_recorded']['facts']['expected_tax_mode'])
        self.assertEqual(self.fake.calls.count('create_refund'), 0)  # nothing after the failed step ran
        self.assert_safe(self.path.read_text())


class QualifyPaddleSandboxGBTests(QualifyPaddleSandboxTests):
    """The GB journey (VAT-inclusive price): the full run only; the rest is market-independent."""
    market = 'GB'

    def test_full_run_with_mocked_paddle_passes(self):
        code, evidence, steps, out = self.run_command()
        self.assertEqual(code, 0, out)
        self.assertEqual(evidence['status'], 'passed')
        tax = steps['tax_recorded']['facts']
        self.assertEqual((tax['currency'], tax['total_minor'], tax['tax_minor'], tax['fee_minor'], tax['earnings_minor']),
                         ('GBP', 349, int(GB_TOTALS['tax']), int(GB_TOTALS['fee']), int(GB_TOTALS['earnings'])))
        self.assertEqual(tax['billing_country'], 'GB')
        self.assert_safe(self.path.read_text())

    test_preflight_refuses_live_env = None
    test_identity_failure_is_recorded_failed = None
    test_held_payment_with_balanced_totals_still_fails = None
    test_timeout_marks_needs_owner = None
    test_buyer_must_be_the_only_qualifier = None
    test_preflight_requires_matching_residence_and_verified_prices = None
    test_existing_evidence_is_never_overwritten = None
    test_live_approved_preflight_makes_no_paddle_call = None
    test_mid_run_failure_still_cancels_and_deactivates = None


@override_settings(**SETTINGS)
class QualificationActionsTests(TestCase):
    """Owner answers (a) and (b) as services: test-only only, sandbox/test mode only, the owner's account only."""

    def setUp(self):
        from .models import Offer
        self.owner = get_user_model().objects.create_superuser(QUALIFIER, 'Local-Qualifier-Test-Strong47')
        self.owner.is_verified = True; self.owner.save()
        declare_residence(self.owner, 'US')
        self.offers = open_market(self.owner, 'US')
        Offer.objects.update(approved=False, active=False)
        self.offer = Offer.objects.get(pk=self.offers['month'].pk)

    def open(self, offer=None, actor=None):
        from .qualification_offer import open_test_offer
        return open_test_offer(actor or self.owner, offer or self.offer)

    def test_open_and_close_are_audited_and_restore(self):
        from core.models import AuditEvent
        from .qualification_offer import close_test_offer
        opened = self.open()
        self.offer.refresh_from_db()
        self.assertEqual((self.offer.approved, self.offer.active), (True, True))
        event = AuditEvent.objects.get(pk=opened['audit_id'])
        self.assertEqual((event.action, event.actor_id, event.entity_id), ('billing.qualification_offer_opened', self.owner.pk, str(self.offer.pk)))
        self.assertEqual((event.detail['previous']['approved'], event.detail['previous']['active']), (False, False))
        closed = close_test_offer(self.owner, opened)
        self.offer.refresh_from_db()
        self.assertEqual((self.offer.approved, self.offer.active, closed['opened_audit_id']), (False, False, opened['audit_id']))
        self.assertEqual(AuditEvent.objects.get(pk=closed['audit_id']).action, 'billing.qualification_offer_closed')

    def test_non_test_only_offer_is_never_activated(self):
        from .models import Offer
        from .qualification_offer import close_test_offer
        Offer.objects.filter(pk=self.offer.pk).update(test_only=False)
        self.offer.refresh_from_db()
        with self.assertRaises(DomainError) as error:
            self.open()
        self.assertEqual(error.exception.code, 'offer_not_test_only')
        with self.assertRaises(DomainError):
            close_test_offer(self.owner, {'offer_id': str(self.offer.pk), 'previous_approved': True})
        self.offer.refresh_from_db()
        self.assertEqual((self.offer.approved, self.offer.active), (False, False))

    def test_open_refuses_live_mode_free_access_off_and_other_accounts(self):
        cases = [({'PADDLE_ENV': 'live'}, None, 'provider_not_test_mode'), ({'FREE_ACCESS_ENABLED': False}, None, 'free_access_required'),
                 ({'MAISON_SANDBOX_QUALIFIERS': frozenset({QUALIFIER, 'second@example.test'})}, None, 'qualification_actor_refused')]
        other = get_user_model().objects.create_user('staff-two@example.test', 'Local-Staff-Two-Strong47', is_staff=True, is_verified=True)
        cases.append(({}, other, 'qualification_actor_refused'))
        for overrides, actor, code in cases:
            with self.subTest(code=code, overrides=overrides), self.settings(**overrides), self.assertRaises(DomainError) as error:
                self.open(actor=actor)
            self.assertEqual(error.exception.code, code)
        self.offer.refresh_from_db()
        self.assertFalse(self.offer.active)

    def subscription(self, test_only=True):
        from .models import Offer
        self.open()
        if not test_only:
            Offer.objects.filter(pk=self.offer.pk).update(test_only=False)
        plan = self.offer.billingplan
        now = timezone.now()
        row = Subscription.objects.create(user=self.owner, plan=plan, provider='paddle', provider_subscription_id=SUB,
                                          provider_customer_id=customer_for(self.owner), market='US', provider_status='active', status='active',
                                          current_period_start=now, current_period_end=now + timedelta(days=30))
        return Subscription.objects.select_related('plan__offer').get(pk=row.pk)  # the offer as stored, not a cached copy

    def test_immediate_cancel_only_for_test_only_sandbox_subscriptions(self):
        from . import subscriptions
        real = self.subscription(test_only=False)
        with patch('billing.paddle.PaddleClient') as adapter:
            with self.assertRaises(DomainError) as error:
                subscriptions.queue_test_cancel(real)
            adapter.assert_not_called()
        self.assertEqual(error.exception.code, 'immediate_cancel_refused')
        real.refresh_from_db()
        self.assertFalse(real.cancel_at_period_end)
        self.assertFalse(OutboxJob.objects.filter(dedupe_key__startswith='subscription.cancel:qualification:').exists())

    def test_worker_refuses_qualification_immediate_cancel_of_a_real_subscription(self):
        # Even a hand-made job with reason=qualification never cancels a non-test-only agreement immediately.
        from .subscription_worker import paddle_cancel
        real = self.subscription(test_only=False)
        Subscription.objects.filter(pk=real.pk).update(cancel_at_period_end=True, cancellation_requested_at=timezone.now())
        job = OutboxJob.objects.create(dedupe_key='hand-made', kind='subscription_reconcile', actor=self.owner, not_before=timezone.now(),
                                       payload={'action': 'subscription.cancel', 'resource_id': str(real.pk), 'provider': 'paddle',
                                                'provider_mode': 'sandbox', 'provider_resource_id': SUB, 'effective_from': 'immediately',
                                                'reason': 'qualification'})
        with patch('billing.paddle.PaddleClient') as adapter, self.assertRaises(DomainError) as error:
            paddle_cancel(job)
        self.assertEqual(error.exception.code, 'awaiting_resolution')
        adapter.return_value.cancel_subscription.assert_not_called()

    def test_immediate_cancel_refused_in_live_mode(self):
        from . import subscriptions
        sub = self.subscription()
        with self.settings(PADDLE_ENV='live'), self.assertRaises(DomainError) as error:
            subscriptions.queue_test_cancel(sub)
        self.assertEqual(error.exception.code, 'immediate_cancel_refused')
        self.assertFalse(OutboxJob.objects.filter(dedupe_key__startswith='subscription.cancel:qualification:').exists())


class EvidenceHardeningTests(SimpleTestCase):
    """Task 7 review carry: zero-width characters, HTML entities, pwd/passphrase/auth keys, JWT and sk_ values."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.evidence = Evidence(Path(self.tmp.name) / 'evidence.json', 'paddle', mode='sandbox')

    def refused(self, *cases):
        for facts in cases:
            with self.subTest(facts=facts), self.assertRaises(EvidenceUnsafe) as error:
                self.evidence.step('preflight', 'passed', **facts)
            self.assertNotIn('example.test', str(error.exception))
        self.assertEqual(self.evidence.steps, [])

    def test_zero_width_characters_are_stripped_before_checks(self):
        self.refused({'note': 'owner​@example.test'}, {'note': 'rzp‌_test_x'}, {'note': 'pdl_‍sdbx_x'},
                     {'note': 'wh⁠sec_x'}, {'note': '﻿sk_live_x'}, {'se​cret': 'x'}, {'api⁠_key': 'x'},
                     {'p​wd': 'x'}, {'note': 'owner%E2%80%8B%40example.test'})

    def test_format_characters_and_variation_selectors_are_stripped(self):
        # Review fix 2: every Unicode Cf character and the variation selectors, in values and in keys.
        self.refused({'note': 'pdl_\u00adsdbx_x'}, {'note': 'rzp_\u200etest_x'}, {'note': 'rzp_\u200ftest_x'},
                     {'note': 'wh\u202asec_x'}, {'note': 'wh\u202esec_x'}, {'note': 'sk_\u2066live_x'}, {'note': 'sk_\u2069test_x'},
                     {'note': 'owner\u2061@example.test'}, {'note': 'whsec\ufe0f_x'}, {'note': 'pdl_\U000e0100sdbx_x'},
                     {'note': 'rzp_\u034ftest_x'}, {'note': 'pdl_\U000e0001live_x'},
                     {'to\u00adken': 'x'}, {'Sess\u00adion': 'x'}, {'se\u200ecret': 'x'}, {'api_\ufe0fkey': 'x'}, {'p\U000e01efwd': 'x'},
                     {'au\u202cth': 'x'}, {'note': 'owner%C2%AD%40example.test'})

    def test_normalisation_that_never_settles_is_refused(self):
        # Review fix 1: text still changing after the decode bound fails closed instead of passing half-decoded.
        from .qualification import DECODE_PASSES
        self.refused({'note': 'a' + '%25' * (DECODE_PASSES + 1) + '40b'}, {'a' + '%25' * (DECODE_PASSES + 1) + '40b': 1},
                     {'note': 'a' + '&amp;' * 3 + '%25' * DECODE_PASSES + '40b'})
        # Within the bound the text decodes fully and is checked normally.
        self.refused({'note': 'a' + '%25' * (DECODE_PASSES - 2) + '40b'})
        self.evidence.step('preflight', 'passed', note='100%25 done')
        self.assertEqual(self.evidence.status, 'passed')

    def test_bearer_and_basic_need_a_credential_shaped_token(self):
        # Review minor: ordinary words after "basic" or "bearer" are not credentials.
        self.evidence.step('preflight', 'passed', note='basic plan', other='Bearer of the cost', tier='Basic monthly Pass')
        self.assertEqual(self.evidence.status, 'passed')
        self.evidence = Evidence(Path(self.tmp.name) / 'e2.json', 'paddle')
        self.refused({'note': 'Bearer abcdefghijklmnop'}, {'note': 'basic dXNlcjpwYXNzd29yZA=='}, {'note': 'bearer 0123456789abcdef0123'})

    def test_html_entities_are_decoded_before_checks(self):
        self.refused({'note': 'owner&#64;example.test'}, {'note': 'owner&#x40;example.test'}, {'note': 'owner&commat;example.test'},
                     {'note': 'owner&amp;#64;example.test'}, {'note': 'rzp&#95;test&#95;x'}, {'owner&#64;example.test': 1},
                     {'note': '&lt;Bearer abcdefghijklmnop1234&gt;'}, {'to&#107;en': 'x'})

    def test_pwd_passphrase_auth_keys_are_refused_as_whole_words(self):
        self.refused({'pwd': 'x'}, {'PWD': 'x'}, {'db_pwd': 'x'}, {'passphrase': 'x'}, {'Passphrase_hint': 'x'}, {'auth': 'x'},
                     {'AUTH': 'x'}, {'auth_code': 'x'}, {'x-auth': 'x'}, {'userAuth': 'x'}, {'basic.auth': 'x'},
                     {'nested': {'auth': 'x'}}, {'rows': [{'pwd': 'x'}]})
        # Whole word only: words that merely contain the letters are recorded.
        self.evidence.step('preflight', 'passed', author='x', authority='x', authored_at='x', pwdless_count=1, oauthish=1)
        self.assertEqual(self.evidence.status, 'passed')

    def test_jwt_and_sk_values_are_refused(self):
        jwt = 'eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxIn0.c2lnbmF0dXJl'
        self.refused({'note': jwt}, {'note': 'prefix ' + jwt}, {'rows': [jwt]}, {'note': 'eyJhbGciOiJub25lIn0.eyJzdWIiOiIxIn0.'},
                     {'note': 'sk_live_abc'}, {'note': 'SK_TEST_abc'}, {'note': ('ok', 'sk_test_abc')}, {'note': 'sk%5Flive%5Fabc'})
        # Paddle object ids, dotted names and ISO timestamps are not credentials.
        self.evidence.step('tax_recorded', 'passed', transaction_id='txn_01abc', covered_by='billing.test_paddle_lifecycle.Tests.test_x',
                           observed='2026-11-29T00:00:00.000Z', portal_host='sandbox-customer-portal.paddle.com', skip='sk_')
        self.assertEqual(self.evidence.status, 'passed')

    def test_not_observed_step_is_informational(self):
        def renewal():
            raise NotObserved(reason='renewal_not_due_in_attended_window')
        status = run_steps(self.evidence, [('preflight', lambda: {'ok': True}), ('renewal', renewal), ('live_refused', lambda: {'ok': True})])
        self.assertEqual(status, 'passed')
        self.assertEqual([(row['status'], row.get('required', True)) for row in self.evidence.steps],
                         [('passed', True), ('not_observed', False), ('passed', True)])
        # Informational rows alone never make a pass.
        only = Evidence(Path(self.tmp.name) / 'only.json', 'paddle')
        self.assertEqual(run_steps(only, [('renewal', renewal)]), 'not_observed')
        # An unsafe fact on a NotObserved step is recorded failed, never informational.
        unsafe = Evidence(Path(self.tmp.name) / 'unsafe.json', 'paddle')

        def leaky():
            raise NotObserved(note='owner@example.test')
        self.assertEqual(run_steps(unsafe, [('renewal', leaky)]), 'failed')
