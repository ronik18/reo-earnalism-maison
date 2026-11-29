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
from pathlib import Path
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import RequestFactory, SimpleTestCase, TestCase, override_settings
from django.utils import timezone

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
STEPS = ['preflight', 'order_created', 'buyer_paid', 'webhook_verified', 'tax_recorded', 'subscription_active',
         'entitlement_to_period_end', 'portal_link', 'cancel_scheduled', 'refund_processed', 'entitlement_revoked', 'renewal', 'live_refused']


def new_id(prefix):
    return prefix + '_' + uuid.uuid4().hex[:26]


class FakePaddle:
    """Paddle sandbox as the fake sees it: one transaction, its subscription and one refund adjustment."""

    def __init__(self, test):
        self.test = test
        self.paid = False
        self.txn = None
        self.cancelled = False
        self.adjustment = None
        self.calls = []

    def get_price(self, price_id):
        self.calls.append('get_price')
        return price_for(next(code for code, value in PRICE_IDS.items() if value == price_id))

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
        return record

    def cancel_subscription(self, sub_id, effective_from='next_billing_period'):
        self.calls.append('cancel_subscription')
        assert effective_from == 'next_billing_period'
        self.cancelled = True
        return self.get_subscription(sub_id)

    def create_portal_session(self, customer_id, subscription_ids=()):
        self.calls.append('create_portal_session')
        return {**fixture('api-portal-session.json'), 'customer_id': customer_id}

    def create_refund(self, txn_id, refund):
        self.calls.append('create_refund')
        record = copy.deepcopy(json.loads((FIXTURES / 'api-adjustment-us-refund-approved.json').read_text())['data'][0])
        record.update(id=new_id('adj'), transaction_id=txn_id, status='pending_approval', reason=f'Maison refund {refund.id}',
                      subscription_id=SUB, customer_id=customer_for(self.test.owner))
        record['totals'].update(total=str(refund.payment.amount_minor), currency_code=refund.payment.currency)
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
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / f'paddle-sandbox-{self.market}-test.json'
        self.pays = True
        self.txn_changes, self.totals_changes = {}, {}
        self.fake = FakePaddle(self)
        for target, kwargs in (('billing.qualification._sleep', {}), ('billing.qualification._clock', {'side_effect': itertools.count(0, 5)}),
                               ('billing.provider_http.request_json', {'side_effect': AssertionError('no network in tests')})):
            patch(target, **kwargs).start()
        patch('billing.paddle.PaddleClient', return_value=self.fake).start()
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
        self.assertTrue(Subscription.objects.get().cancel_at_period_end)
        for call in ('create_transaction', 'cancel_subscription', 'create_refund', 'create_portal_session'):
            self.assertEqual(self.fake.calls.count(call), 1, call)
        self.assert_safe(self.path.read_text())
        self.assert_safe(out)

    @override_settings(PADDLE_ENV='live')
    def test_preflight_refuses_live_env(self):
        code, evidence, steps, _ = self.run_command()
        self.assertEqual(code, 1)
        self.assertEqual((steps['preflight']['status'], evidence['mode'], evidence['status']), ('failed', 'live', 'failed'))
        failed = steps['preflight']['facts']['failed_checks']
        for check in ('paddle_sandbox_env', 'configuration_complete', 'purchase_gate_admits_buyer'):
            self.assertIn(check, failed)
        self.assertEqual({row['status'] for name, row in steps.items() if name != 'preflight'}, {'not_observed'})
        self.assertFalse(Order.objects.exists())
        self.assertEqual(self.fake.calls, [])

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
        for name in STEPS[STEPS.index('tax_recorded') + 1:]:
            self.assertEqual(steps[name]['status'], 'not_observed', name)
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
        for name in STEPS[STEPS.index('buyer_paid') + 1:]:
            self.assertEqual((steps[name]['status'], steps[name]['facts']), ('not_observed', {}), name)
        self.assertEqual(evidence['status'], 'needs_owner')
        self.assertFalse(Payment.objects.exists())

    def test_buyer_must_be_the_only_qualifier(self):
        with override_settings(MAISON_SANDBOX_QUALIFIERS=frozenset({QUALIFIER, 'other-staff@example.test'})):
            code, _, steps, _ = self.run_command()
        self.assertEqual(code, 1)
        self.assertEqual(steps['preflight']['facts']['failed_checks'], ['only_buyer_listed'])
        self.assertFalse(Order.objects.exists())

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

    def test_html_entities_are_decoded_before_checks(self):
        self.refused({'note': 'owner&#64;example.test'}, {'note': 'owner&#x40;example.test'}, {'note': 'owner&commat;example.test'},
                     {'note': 'owner&amp;#64;example.test'}, {'note': 'rzp&#95;test&#95;x'}, {'owner&#64;example.test': 1},
                     {'note': '&lt;Bearer abc&gt;'}, {'to&#107;en': 'x'})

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
