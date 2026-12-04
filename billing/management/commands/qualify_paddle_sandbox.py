"""Attended Paddle sandbox qualification of the US/GB Pass subscription (spec section 10; Task 8; preflight F7, F9, F32).

  python manage.py qualify_paddle_sandbox --market US|GB --buyer <qualifier email> --unit month|year \
      --approver <staff email> --evidence docs/evidence/paddle-sandbox-<market>-<YYYYMMDD>.json [--wait-seconds 1800]

Runs on the deployed service with PADDLE_ENV=sandbox while free access stays on. The buyer is the owner's staff account,
the only entry of MAISON_SANDBOX_QUALIFIERS (F32). The command creates the order through the real checkout service and
runs the real outbox worker; the buyer pays with a Paddle sandbox test card at the printed checkout path. Every step
passes only on rows the worker wrote after reading Paddle's API, plus a fresh read-only GET of the Paddle record; a
wait that times out is `needs_owner`. Exit codes: 0 all required steps passed, 1 a step failed, 2 a step needs the
owner. The evidence JSON is also printed to stdout (a Render one-off job has no durable disk).

Owner answers 29 Nov 2026: (a) the run first switches on the audited test-only offer for the bought unit
(`billing.qualification_offer.open_test_offer`, step `test_offer_activated`, audit row id in the evidence) and switches
it off in a `finally` (`test_offer_deactivated`), also on failure, timeout or interruption; (b) after the refund the
test-only subscription is cancelled immediately (`subscription_cancelled`, Paddle GET shows `canceled`), and the
`finally` does the same when the run stopped earlier with a subscription bound, so US and GB can run the same day. Real
subscriptions keep period-end cancel; `cancel_scheduled` still observes the period-end cancel first.

Paddle is called through the module (`paddle.PaddleClient()`, F21); every call here is a GET except what the real
services do (transaction create, cancel, refund), each behind its own attempt marker.

Paddle facts relied on (developer.paddle.com, read 29 Nov 2026):
- `details.totals` subtotal/tax/total/fee/earnings/grand_total/credit/balance and `details.payout_totals` (payout
  currency; `earnings` = subtotal minus fee), `null` until completed:
  https://developer.paddle.com/api-reference/transactions/get-transaction.md . Its example balances
  total = tax + fee + earnings (65215 = 5315 + 3311 + 56589); `tax_recorded` records whether that holds on the real
  sandbox record (the spec marks it "to be confirmed").
- Subscription `status`, `customer_id`, `current_billing_period`, `next_billed_at`, `scheduled_change.action`:
  https://developer.paddle.com/api-reference/subscriptions/get-subscription.md ; period-end cancel records a
  scheduled change: https://developer.paddle.com/api-reference/subscriptions/cancel-subscription.md
- Adjustments `action`, `type`, `status` (`pending_approval`, `approved`, ...), `transaction_id`:
  https://developer.paddle.com/api-reference/adjustments/overview.md ; sandbox auto-approves refund adjustments every
  10 minutes and retries webhooks 3 times within about 2 minutes: https://developer.paddle.com/sdks/sandbox.md
- Id shape `<prefix>_` + 26 lowercase letters/digits (provisional, F7; recorded per id in `id_shapes`):
  https://developer.paddle.com/api-reference/about/paddle-ids.md
"""
import json
import re
import uuid
from pathlib import Path
from urllib.parse import urlsplit

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.test.utils import override_settings
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from billing import qualification
from billing.qualification import Evidence, NeedsOwner, NotObserved, StepFailed, sha256_email, wait_for
from core.api import DomainError

EXIT = {'passed': 0, 'failed': 1, 'needs_owner': 2, 'not_observed': 1}
MARKET_CURRENCY = {'US': 'USD', 'GB': 'GBP'}
STEPS = ('test_offer_activated', 'preflight', 'order_created', 'buyer_paid', 'webhook_verified', 'tax_recorded', 'subscription_active',
         'entitlement_to_period_end', 'portal_link', 'cancel_scheduled', 'refund_processed', 'entitlement_revoked', 'subscription_cancelled', 'renewal',
         'live_refused')
_AMOUNT = re.compile(r'[0-9]{1,15}')


def _iso(value):
    return value.isoformat().replace('+00:00', 'Z') if value else None


def _code(call):
    """None when `call()` succeeds, else the DomainError code (fail closed on anything else)."""
    try:
        call()
    except DomainError as error:
        return error.code
    except Exception as error:  # noqa: BLE001 - recorded as a class name only
        return 'unexpected_' + type(error).__name__
    return None


def id_shape(value, prefix):
    """F7: whether a Paddle id observed on a real record has the provisional documented shape."""
    return isinstance(value, str) and re.fullmatch(re.escape(prefix) + r'_[a-z0-9]{26}', value) is not None


def _minor(block, key):
    value = block.get(key) if isinstance(block, dict) else None
    return int(value) if isinstance(value, str) and _AMOUNT.fullmatch(value) else None


def totals_facts(txn):
    """The money facts of a fetched Paddle transaction and whether tax + fee + earnings == total (F9). Never raises."""
    details = txn.get('details') if isinstance(txn.get('details'), dict) else {}
    totals = details.get('totals') if isinstance(details.get('totals'), dict) else {}
    payout = details.get('payout_totals') if isinstance(details.get('payout_totals'), dict) else {}
    tax, fee, earnings, total, subtotal = (_minor(totals, key) for key in ('tax', 'fee', 'earnings', 'total', 'subtotal'))
    p_tax, p_fee, p_earnings, p_total, p_subtotal = (_minor(payout, key) for key in ('tax', 'fee', 'earnings', 'total', 'subtotal'))
    known = None not in (tax, fee, earnings, total)
    p_known = None not in (p_tax, p_fee, p_earnings, p_total)
    return {
        'tax_minor': tax, 'fee_minor': fee, 'earnings_minor': earnings, 'total_minor': total, 'subtotal_minor': subtotal,
        'currency': totals.get('currency_code') if isinstance(totals.get('currency_code'), str) else None,
        'identity_holds': known and tax + fee + earnings == total,
        'earnings_is_subtotal_minus_fee': None not in (earnings, subtotal, fee) and earnings == subtotal - fee,
        'payout_currency': payout.get('currency_code') if isinstance(payout.get('currency_code'), str) else None,
        'payout_tax_minor': p_tax, 'payout_fee_minor': p_fee, 'payout_earnings_minor': p_earnings, 'payout_total_minor': p_total,
        'payout_identity_holds': p_known and p_tax + p_fee + p_earnings == p_total,
        'payout_earnings_is_subtotal_minus_fee': None not in (p_earnings, p_subtotal, p_fee) and p_earnings == p_subtotal - p_fee,
    }


def _period_end(record, key):
    period = record.get(key) if isinstance(record.get(key), dict) else {}
    value = period.get('ends_at')
    parsed = parse_datetime(value) if isinstance(value, str) and len(value) <= 64 else None
    return parsed if parsed is not None and timezone.is_aware(parsed) else None


class Command(BaseCommand):
    help = 'Attended Paddle sandbox qualification of the US/GB Pass subscription; writes evidence JSON (no secrets, buyer as sha256).'

    def add_arguments(self, parser):
        parser.add_argument('--market', required=True, choices=['US', 'GB'])
        parser.add_argument('--buyer', required=True, help='The qualifier (owner staff account) email; stored only as sha256.')
        parser.add_argument('--unit', required=True, choices=['month', 'year'])
        parser.add_argument('--approver', required=True, help='Staff account that approves the refund; stored only as sha256.')
        parser.add_argument('--evidence', required=True, help='Evidence JSON path, e.g. docs/evidence/paddle-sandbox-US-YYYYMMDD.json')
        parser.add_argument('--wait-seconds', type=int, default=1800,
                            help='Bound of each wait (1-3600); a timeout is needs_owner. Sandbox refunds auto-approve every 10 minutes.')
        parser.add_argument('--poll-seconds', type=int, default=10, help='Poll interval (1-60).')

    def handle(self, *args, **options):
        path = Path(options['evidence'])
        if path.exists():
            raise CommandError('The evidence file already exists; choose a new path. Nothing was run.', returncode=1)
        if not 1 <= options['wait_seconds'] <= 3600 or not 1 <= options['poll_seconds'] <= 60:
            raise CommandError('--wait-seconds must be 1-3600 and --poll-seconds 1-60. Nothing was run.', returncode=1)
        self.market = options['market']
        self.buyer_email = options['buyer'].strip().casefold()
        self.approver_email = options['approver'].strip().casefold()
        self.unit = options['unit']
        self.wait = options['wait_seconds']
        self.poll = options['poll_seconds']
        self.state = {}
        from billing.gates import provider_mode
        try:
            mode = provider_mode('paddle')
        except DomainError:
            mode = 'unknown'
        self.evidence = Evidence(path, 'paddle', mode=mode, buyer=self.buyer_email)
        steps = [(name, getattr(self, 'step_' + name)) for name in STEPS]
        try:
            qualification.run_steps(self.evidence, steps, report=self._report)
        finally:
            # Owner answers (a), (b): also on failure, timeout or interruption, cancel the test-only subscription at once
            # and switch the test-only offer off again; the evidence is written after both.
            self._cleanup()
            data = self.evidence.write()
            self.stdout.write(json.dumps(data, indent=2, sort_keys=True))
        status = self.evidence.status
        if status != 'passed':
            raise CommandError(f'Paddle sandbox qualification ({self.market}) is {status}; see the evidence steps.', returncode=EXIT[status])
        self.stdout.write(self.style.SUCCESS(f'Paddle sandbox qualification ({self.market}) passed (sandbox only; no live merchant claim).'))

    # Helpers -------------------------------------------------------------------------------------------------------
    def _report(self, name, state):
        self.stdout.write(f'{name}: {state}')

    def _record(self, name, fn):
        """Run one cleanup step outside `run_steps` (it ran, or must run, even after an earlier stop)."""
        try:
            facts = fn()
            self.evidence.step(name, 'passed', **facts)
        except qualification.StepOutcome as outcome:
            try:
                self.evidence.step(name, outcome.status, **outcome.facts)
            except qualification.EvidenceUnsafe:
                self.evidence.step(name, 'failed', error_code='evidence_unsafe')
        except Exception as error:  # noqa: BLE001 - fail closed, code only
            self.evidence.step(name, 'failed', **qualification.error_facts(error))
        self._report(name, self.evidence.status_of(name))

    def _cleanup(self):
        sub = self._run_subscription()
        if sub is not None and self.evidence.status_of('subscription_cancelled') != 'passed':
            self._record('subscription_cancelled', lambda: self._cancel_immediately(sub, min(self.wait, 600)))
        if self.state.get('opened'):
            from billing.qualification_offer import close_test_offer
            self._record('test_offer_deactivated', lambda: close_test_offer(self.state['actor'], self.state['opened']))

    def _run_subscription(self):
        """This run's test-only Paddle subscription that is still running, if one was bound."""
        from billing.paddle_lifecycle import RUNNING
        from billing.subscription_models import Subscription
        order = self.state.get('order')
        if order is None:
            return None
        order.refresh_from_db()
        if not order.subscription_id:
            return None
        return Subscription.objects.select_related('plan__offer').filter(
            pk=order.subscription_id, provider='paddle', plan__offer__test_only=True, status__in=RUNNING).first()

    def _cancel_immediately(self, sub, seconds):
        from billing import subscriptions
        job = subscriptions.queue_test_cancel(sub)
        key = job.dedupe_key

        def cancelled():
            self._job_failure(key)
            sub.refresh_from_db()
            return sub if sub.status == 'cancelled' else None
        done = wait_for(cancelled, seconds=seconds, interval=self.poll, tick=qualification.run_worker)
        if done is None:
            raise NeedsOwner(waited_seconds=seconds, observed='Paddle immediate cancel not confirmed yet', **self._last_error(key))
        record = self._client().get_subscription(sub.provider_subscription_id)
        job.refresh_from_db()
        facts = {'subscription_id': str(sub.id), 'provider_subscription_id': sub.provider_subscription_id, 'test_only': True,
                 'effective_from': 'immediately', 'paddle_status': record.get('status'), 'local_status': sub.status,
                 'canceled_at': record.get('canceled_at') if isinstance(record.get('canceled_at'), str) else None,
                 'cancel_job_status': job.status}
        if record.get('status') != 'canceled':
            raise StepFailed(error_code='immediate_cancel_not_confirmed', **facts)
        return facts

    def _wait(self, check):
        return wait_for(check, seconds=self.wait, interval=self.poll, tick=qualification.run_worker)

    @staticmethod
    def _job(dedupe_key):
        from core.models import OutboxJob
        return OutboxJob.objects.filter(dedupe_key=dedupe_key).first()

    def _job_failure(self, dedupe_key):
        job = self._job(dedupe_key)
        if job is not None and job.status in ('blocked', 'dead'):
            raise StepFailed(job_status=job.status, error_code=job.error_code or 'job_stopped')

    def _last_error(self, dedupe_key):
        job = self._job(dedupe_key)
        return {'job_status': job.status if job else None, 'last_error_code': (job.error_code or None) if job else None}

    @staticmethod
    def _user(email):
        return get_user_model().objects.filter(email__iexact=email).first()

    def _client(self):
        from billing import paddle
        return paddle.PaddleClient()

    def _txn_jobs(self, txn_id):
        """The signed `transaction.completed` receipts' reconcile jobs for this transaction."""
        from core.models import OutboxJob
        return list(OutboxJob.objects.filter(kind='payment_event_reconcile', payload__provider='paddle',
                                             payload__event_type='transaction.completed', payload__resource_id=txn_id).order_by('created_at'))

    def _held(self, txn_id, order):
        """True when a reconciliation of this transaction stopped fail-closed (`awaiting_resolution`, no Payment)."""
        jobs = self._txn_jobs(txn_id) + [job for job in [self._job(f'paddle-verify:{order.id}')] if job]
        return [job for job in jobs if job.status == 'blocked' and job.error_code == 'awaiting_resolution']

    def _as_buyer(self, method, body=None, version=None):
        """An in-process API request as the buyer (the attended operator is the buyer, the owner's staff account).

        The re-authentication stamp exists only on this in-memory request: the attended run stands for the buyer's fresh
        confirmation (D9: password only when the session is not fresh). Nothing is stored in a session."""
        from django.test import RequestFactory
        factory = RequestFactory()
        headers = {'HTTP_IDEMPOTENCY_KEY': str(uuid.uuid4())}
        if version is not None:
            headers['HTTP_IF_MATCH'] = f'"v{version}"'
        if method == 'GET':
            request = factory.get('/', **headers)
        else:
            request = factory.post('/', data=json.dumps(body or {}), content_type='application/json', **headers)
        request.user = self.state['buyer']
        request.session = {'reauthenticated_at': timezone.now().isoformat()}
        request.territory = self.market
        return request

    @staticmethod
    def _response(response):
        try:
            data = json.loads(response.content or b'{}')
        except ValueError:
            data = {}
        return response.status_code, data if isinstance(data, dict) else {}

    # Steps ---------------------------------------------------------------------------------------------------------
    def step_test_offer_activated(self):
        """Owner answer (a): switch on the test-only offer for this run only, audited, as the owner's staff account."""
        from billing import market_pass
        from billing.qualification_offer import open_test_offer
        actor = self._user(self.buyer_email)
        plan = market_pass.latest_market_plans(self.market).get(self.unit)
        opened = open_test_offer(actor, plan.offer if plan else None)
        self.state.update(actor=actor, opened=opened)
        return opened

    def step_preflight(self):
        from billing import checkout, market_pass, paddle
        from billing.gates import is_sandbox_qualifier, provider_mode
        from billing.markets import resolve_market
        from billing.paddle_checkout import verify_price
        from billing.paddle_lifecycle import RUNNING
        from billing.subscription_models import Subscription
        checks = {}
        checks['paddle_sandbox_env'] = _code(lambda: provider_mode('paddle')) is None and provider_mode('paddle') == 'sandbox'
        checks['paddle_enabled'] = paddle.enabled()
        configuration = _code(paddle.configuration)
        checks['configuration_complete'] = configuration is None
        checks['webhook_signing_configured'] = bool(getattr(settings, 'PADDLE_WEBHOOK_SECRETS', ()))
        checks['live_not_approved'] = not getattr(settings, 'PADDLE_LIVE_APPROVED', False)
        checks['free_access_on_for_others'] = bool(getattr(settings, 'FREE_ACCESS_ENABLED', False))
        checks['market_paid'] = self.market in tuple(getattr(settings, 'MAISON_PAID_MARKETS', ()))
        qualifiers = frozenset(getattr(settings, 'MAISON_SANDBOX_QUALIFIERS', frozenset()))
        checks['buyer_listed_as_qualifier'] = self.buyer_email in qualifiers
        checks['only_buyer_listed'] = qualifiers == frozenset({self.buyer_email})
        buyer = self._user(self.buyer_email)
        checks['buyer_active_verified_staff'] = bool(buyer and buyer.is_active and buyer.is_staff and buyer.is_verified)
        market = resolve_market(buyer, self.market) if buyer else None
        checks['buyer_residence_matches_market'] = market is not None and market.code == self.market
        checks['buyer_has_no_running_subscription'] = bool(buyer) and not Subscription.objects.filter(
            user=buyer, provider='paddle', status__in=RUNNING).exists()
        plans = market_pass.latest_market_plans(self.market)
        price_ids = getattr(settings, 'PADDLE_PRICE_IDS', {})
        codes = {spec['unit']: code for code, spec in market_pass.market_specs(self.market).items()}
        checks['price_ids_configured'] = all(id_shape(price_ids.get(code), 'pri') for code in codes.values())
        currency = MARKET_CURRENCY[self.market]
        offers_ok = {}
        for unit, plan in plans.items():
            offer = plan.offer if plan else None
            offers_ok[unit] = bool(plan and offer.test_only and offer.kind == 'pass_subscription' and plan.provider == 'paddle'
                                   and (offer.market, offer.provider, offer.currency) == (self.market, 'paddle', currency)
                                   and plan.provider_plan_id == price_ids.get(offer.code))
            checks[f'test_offer_qualifiable_{unit}'] = offers_ok[unit]
        bought = plans.get(self.unit)
        checks['test_offer_active'] = bool(offers_ok.get(self.unit) and bought.merchant_approved_at and bought.offer.approved
                                           and bought.offer.active and str(bought.offer.pk) == self.state.get('opened', {}).get('offer_id'))
        price_codes, client = {}, None
        # Review fix 3: no Paddle client and no GET unless this is the sandbox environment with live not approved.
        if configuration is None and checks['paddle_sandbox_env'] and checks['live_not_approved']:
            client = self._client()
        for unit, plan in plans.items():
            price_codes[unit] = (_code(lambda plan=plan: verify_price(client, plan, plan.offer))
                                 if client is not None and offers_ok.get(unit) else 'not_checked')
            checks[f'verify_price_{unit}'] = price_codes[unit] is None
        offer = plans[self.unit].offer if plans.get(self.unit) else None
        checks['purchase_gate_admits_buyer'] = bool(buyer and offer and is_sandbox_qualifier(buyer, offer))
        eligible = _code(lambda: checkout.eligible(buyer, offer, self.market)) if buyer and offer else 'not_checked'
        checks['checkout_eligible'] = eligible is None
        approver = self._user(self.approver_email)
        checks['approver_can_approve_refunds'] = bool(approver and approver.is_active and approver.is_staff and approver.is_verified
                                                      and approver.has_perm('billing.approve_refund'))
        failed = sorted(name for name, ok in checks.items() if not ok)
        if failed:
            codes_seen = {name: code for name, code in (('configuration', configuration), ('eligible', eligible),
                                                        *((f'verify_price_{u}', c) for u, c in price_codes.items())) if code}
            raise StepFailed(checks=checks, failed_checks=failed, error_codes=codes_seen)
        self.state.update(buyer=buyer, approver=approver, offer=offer, plan=plans[self.unit])
        return {'checks': checks, 'market': self.market, 'unit': self.unit, 'offer_code': offer.code, 'offer_version': offer.version,
                'price_minor': offer.price_minor, 'currency': offer.currency,
                'price_ids': {unit: plan.provider_plan_id for unit, plan in plans.items()},
                'id_shapes': {f'pri_{unit}': id_shape(plan.provider_plan_id, 'pri') for unit, plan in plans.items()},
                'qualifier_count': len(qualifiers), 'approver_sha256': sha256_email(self.approver_email),
                'approver_is_buyer': approver.pk == buyer.pk}

    def step_order_created(self):
        from billing import checkout
        from billing.models import Order
        buyer, offer = self.state['buyer'], self.state['offer']
        data = {'offer_id': str(offer.id), 'offer_version': offer.version, 'terms_version': offer.terms_version, 'return_path': '/en/pass/'}
        _, body = checkout.create_order(buyer, data, uuid.uuid4(), self.market)
        order_id = body['order_id']

        def created():
            self._job_failure(f'checkout:{order_id}')
            row = Order.objects.get(pk=order_id)
            return row if row.provider_order_id else None
        order = self._wait(created)
        if order is None:
            raise NeedsOwner(order_id=order_id, waited_seconds=self.wait, observed='no Paddle transaction id recorded',
                             **self._last_error(f'checkout:{order_id}'))
        self.state['order'] = order
        path = f'/en/checkout/{order.id}/'
        self.stdout.write(f'Buyer: sign in as the qualifier and pay with a Paddle sandbox test card at {path}')
        return {'order_id': str(order.id), 'provider_order_id': order.provider_order_id, 'checkout_path': path,
                'total_minor': order.total_minor, 'currency': order.currency, 'market': order.market, 'test_only': order.test_only,
                'status': order.status, 'id_shapes': {'txn': id_shape(order.provider_order_id, 'txn')}}

    def step_buyer_paid(self):
        from billing.models import Payment
        order = self.state['order']
        txn_id = order.provider_order_id
        self.stdout.write(f'Waiting up to {self.wait} s for the completed Paddle sandbox transaction...')

        def paid():
            rows = list(Payment.objects.filter(order=order, provider='paddle', provider_payment_id=txn_id, verification_source='paddle_api_sandbox'))
            if rows:
                return ('payment', rows[0])
            if self._held(txn_id, order):
                # F9: the worker refused the completed transaction (no Payment). Read it once to tell "paid but held"
                # from "not paid"; tax_recorded then records why.
                txn = self._client().get_transaction(txn_id)
                if txn.get('status') == 'completed':
                    return ('held', txn)
            return None
        found = self._wait(paid)
        if found is None:
            raise NeedsOwner(order_id=str(order.id), waited_seconds=self.wait, observed='no completed paddle_api_sandbox payment')
        kind, value = found
        order.refresh_from_db()
        if kind == 'held':
            self.state['payment'] = None
            return {'transaction_id': txn_id, 'transaction_status': value.get('status'), 'payment_recorded': False,
                    'held_jobs': len(self._held(txn_id, order)), 'held_error_code': 'awaiting_resolution', 'order_status': order.status}
        payment = value
        if order.status != 'paid' or payment.currency != order.currency or payment.status != 'captured':
            raise StepFailed(order_status=order.status, payment_status=payment.status, error_code='payment_mismatch')
        self.state['payment'] = payment
        return {'payment_id': str(payment.id), 'provider_payment_id': payment.provider_payment_id, 'verification_source': payment.verification_source,
                'payment_recorded': True, 'amount_minor': payment.amount_minor, 'currency': payment.currency,
                'captured_at': _iso(payment.captured_at), 'order_status': order.status, 'fulfillment_status': order.fulfillment_status}

    def step_webhook_verified(self):
        from billing.models import PaymentEvent
        order, payment = self.state['order'], self.state['payment']
        txn_id = order.provider_order_id

        def verified():
            for job in self._txn_jobs(txn_id):
                event = PaymentEvent.objects.filter(pk=job.payload.get('event_id'), provider='paddle').first()
                if event is None:
                    continue
                if payment is not None and event.status == 'applied' and event.payment_id == payment.pk:
                    return event, job
                if payment is None and job.status == 'blocked' and job.error_code == 'awaiting_resolution':
                    return event, job  # signed and stored, then held fail-closed: tax_recorded records why
            return None
        found = self._wait(verified)
        if found is None:
            raise NeedsOwner(transaction_id=txn_id, waited_seconds=self.wait,
                             observed='no signed transaction.completed webhook reconciled for this transaction')
        event, job = found
        # A PaymentEvent exists only after `verify_signature` accepted the raw body (billing.views.paddle_webhook).
        return {'provider_event_id': event.provider_event_id, 'event_type': event.event_type, 'event_status': event.status,
                'signature_verified': True, 'applied_to_payment': payment is not None and event.payment_id == payment.pk,
                'reconcile_job_status': job.status, 'received_at': _iso(event.created_at),
                'id_shapes': {'evt': id_shape(event.provider_event_id, 'evt')}}

    def step_tax_recorded(self):
        """F9: the identity is computed from the transaction fetched from Paddle now; on mismatch no Payment exists."""
        from billing.models import Payment
        order, payment = self.state['order'], self.state['payment']
        txn = self._client().get_transaction(order.provider_order_id)
        facts = totals_facts(txn)
        rows = Payment.objects.filter(provider='paddle', provider_payment_id=order.provider_order_id).count()
        facts.update(transaction_id=order.provider_order_id, transaction_status=txn.get('status'), payment_rows=rows,
                     billing_country=(txn.get('address') or {}).get('country_code') if isinstance(txn.get('address'), dict) else None,
                     id_shapes={'txn': id_shape(txn.get('id'), 'txn'), 'ctm': id_shape(txn.get('customer_id'), 'ctm'),
                                'sub': id_shape(txn.get('subscription_id'), 'sub'),
                                'pri': all(id_shape(item.get('price', {}).get('id'), 'pri') for item in txn.get('items') or []
                                           if isinstance(item, dict) and isinstance(item.get('price'), dict)) and bool(txn.get('items'))})
        if not facts['identity_holds']:
            raise StepFailed(error_code='totals_identity_failed' if rows == 0 else 'unbalanced_payment_recorded', **facts)
        if payment is None or rows != 1:
            raise StepFailed(error_code='payment_not_recorded', **facts)
        payment.refresh_from_db()
        stored = (payment.amount_minor, payment.tax_minor, payment.fee_minor, payment.earnings_minor, payment.currency,
                  payment.payout_currency, payment.payout_earnings_minor)
        fetched = (facts['total_minor'], facts['tax_minor'], facts['fee_minor'], facts['earnings_minor'], facts['currency'],
                   facts['payout_currency'], facts['payout_earnings_minor'])
        facts['stored_equals_fetched'] = stored == fetched
        if stored != fetched:
            raise StepFailed(error_code='stored_totals_differ', **facts)
        if facts['billing_country'] != self.market or payment.billing_country != self.market:
            raise StepFailed(error_code='billing_country_mismatch', **facts)
        facts.update(self._tax_mode_facts(txn, facts, order))
        if not facts['tax_mode_holds']:
            raise StepFailed(error_code='tax_mode_mismatch', **facts)
        self.state['txn'] = txn
        return facts

    def _tax_mode_facts(self, txn, facts, order):
        """The buyer-facing tax line must be true of what Paddle charged: US prices are tax-exclusive ("plus applicable
        sales tax": subtotal is the price and the total adds tax), GB prices VAT-inclusive (the total is the price). The
        price's own `tax_mode` is read from Paddle now and compared with the mode the market requires."""
        from billing import paddle
        expected = paddle.REQUIRED_TAX_MODE[self.market]
        price = self._client().get_price(self.state['plan'].provider_plan_id)
        observed = price.get('tax_mode') if isinstance(price, dict) and isinstance(price.get('tax_mode'), str) else None
        if expected == 'external':
            amount_ok = facts['subtotal_minor'] == order.total_minor and facts['total_minor'] == facts['subtotal_minor'] + facts['tax_minor']
        else:
            amount_ok = facts['total_minor'] == order.total_minor
        return {'expected_tax_mode': expected, 'price_tax_mode': observed, 'tax_display': 'plus_tax' if expected == 'external' else 'tax_included',
                'amount_matches_tax_mode': amount_ok, 'tax_mode_holds': observed == expected and amount_ok}

    def step_subscription_active(self):
        from billing.subscription_models import Subscription
        order, buyer, txn = self.state['order'], self.state['buyer'], self.state['txn']
        sub_id = txn.get('subscription_id')
        order.refresh_from_db()
        row = Subscription.objects.filter(provider='paddle', provider_subscription_id=sub_id).first()
        record = self._client().get_subscription(sub_id) if id_shape(sub_id, 'sub') else {}
        holds = bool(row and row.user_id == buyer.pk and row.status == 'active' and order.subscription_id == row.pk
                     and row.plan_id == self.state['plan'].pk and record.get('status') == 'active'
                     and record.get('customer_id') == row.provider_customer_id == txn.get('customer_id'))
        if not holds:
            raise StepFailed(subscription_found=bool(row), local_status=row.status if row else None, paddle_status=record.get('status'),
                             bound_to_order=bool(row and order.subscription_id == row.pk), error_code='subscription_not_active')
        self.state['subscription'] = row
        return {'subscription_id': str(row.id), 'provider_subscription_id': sub_id, 'status': row.status, 'provider_status': row.provider_status,
                'paddle_status': record.get('status'), 'current_period_end': _iso(row.current_period_end),
                'next_billed_at': record.get('next_billed_at') if isinstance(record.get('next_billed_at'), str) else None,
                'id_shapes': {'sub': id_shape(sub_id, 'sub'), 'ctm': id_shape(row.provider_customer_id, 'ctm')}}

    def step_entitlement_to_period_end(self):
        from billing.models import Entitlement
        order, buyer, sub, txn = self.state['order'], self.state['buyer'], self.state['subscription'], self.state['txn']
        order.refresh_from_db()
        sub.refresh_from_db()
        rows = list(Entitlement.objects.filter(order=order))
        row = rows[0] if len(rows) == 1 else None
        period_end = _period_end(txn, 'billing_period')
        holds = bool(row and row.user_id == buyer.pk and row.scope == 'platform' and row.source == 'subscription_invoice'
                     and row.edition_id is None and row.revoked_at is None and sorted(row.formats) == ['audio', 'reader']
                     and row.grant_key == f'paddle-txn:{order.provider_order_id}' and period_end is not None
                     and row.valid_until == period_end == sub.paid_through and order.fulfillment_status == 'granted')
        if not holds:
            raise StepFailed(entitlements=len(rows), fulfillment_status=order.fulfillment_status,
                             valid_until=_iso(row.valid_until) if row else None, period_end=_iso(period_end), error_code='entitlement_not_granted')
        self.state['entitlement'] = row
        return {'entitlement_id': str(row.id), 'scope': row.scope, 'source': row.source, 'formats': sorted(row.formats),
                'valid_from': _iso(row.valid_from), 'valid_until': _iso(row.valid_until), 'paddle_period_end': _iso(period_end),
                'paid_through': _iso(sub.paid_through), 'fulfillment_status': order.fulfillment_status}

    def step_portal_link(self):
        """A Paddle customer portal session as the buyer, through the API handler. The URL is never stored or printed."""
        from billing import subscriptions
        sub = self.state['subscription']
        response = subscriptions.portal(self._as_buyer('POST'), sub.pk)
        status, data = self._response(response)
        url = data.get('url') if isinstance(data.get('url'), str) else ''
        parts = urlsplit(url) if url else None
        if status != 200 or not parts or parts.scheme != 'https' or not parts.hostname:
            raise StepFailed(http_status=status, error_code=data.get('code') or 'portal_unavailable')
        return {'http_status': status, 'url_scheme': parts.scheme, 'portal_host': parts.hostname, 'url_stored': False,
                'reauth_stamped_by_command': True,
                'cache_control': response.get('Cache-Control'), 'expires': data.get('expires')}

    def step_cancel_scheduled(self):
        """D9 two clicks as the buyer through the API handlers: "Review cancellation" reads the agreement, "Confirm
        cancellation request" posts the period-end cancel; then the worker's one Paddle POST and a fresh GET."""
        from billing import subscriptions
        sub, entitlement = self.state['subscription'], self.state['entitlement']
        review_status, review = self._response(subscriptions.subscription(self._as_buyer('GET'), sub.pk))
        if review_status != 200 or review.get('cancel_at_period_end') is not False:
            raise StepFailed(http_status=review_status, error_code=review.get('code') or 'review_unavailable')
        confirm_status, confirmed = self._response(subscriptions.cancel(
            self._as_buyer('POST', {'at_period_end': True}, version=review.get('version')), sub.pk))
        if confirm_status != 200 or confirmed.get('cancel_at_period_end') is not True:
            raise StepFailed(http_status=confirm_status, error_code=confirmed.get('code') or 'cancel_refused')
        key = f'subscription.cancel:{sub.pk}'
        self.stdout.write(f'Cancellation requested; waiting up to {self.wait} s for Paddle to schedule it...')

        def accepted():
            self._job_failure(key)
            job = self._job(key)
            return job if job and job.payload.get('provider_cancel_accepted') else None
        job = self._wait(accepted)
        if job is None:
            raise NeedsOwner(waited_seconds=self.wait, observed='Paddle period-end cancel not accepted yet', **self._last_error(key))
        record = self._client().get_subscription(sub.provider_subscription_id)
        change = record.get('scheduled_change') if isinstance(record.get('scheduled_change'), dict) else {}
        sub.refresh_from_db()
        entitlement.refresh_from_db()
        facts = {'review_http_status': review_status, 'confirm_http_status': confirm_status, 'scheduled_change_action': change.get('action'),
                 'scheduled_change_effective_at': change.get('effective_at') if isinstance(change.get('effective_at'), str) else None,
                 'paddle_status': record.get('status'), 'cancel_at_period_end': sub.cancel_at_period_end, 'local_status': sub.status,
                 'paid_period_kept': entitlement.revoked_at is None, 'cancel_job_status': job.status, 'reauth_stamped_by_command': True}
        if change.get('action') != 'cancel' or record.get('status') != 'active' or not sub.cancel_at_period_end or entitlement.revoked_at:
            raise StepFailed(error_code='cancel_not_scheduled', **facts)
        return facts

    def step_refund_processed(self):
        from billing import services
        from billing.models import Refund
        order, payment, buyer, approver = self.state['order'], self.state['payment'], self.state['buyer'], self.state['approver']
        _, proposal = services.request_refund(buyer, order.pk, uuid.uuid4(), reason='other',
                                              description='Attended Paddle sandbox qualification refund')
        services.approve_refund(approver, proposal['refund_id'], payment.amount_minor, proposal['version'], uuid.uuid4(),
                                reason='Attended Paddle sandbox qualification')
        refund_id = proposal['refund_id']
        key = f'refund-submit:{refund_id}'
        self.stdout.write(f'Refund approved; waiting up to {self.wait} s for Paddle sandbox to approve the adjustment '
                          '(sandbox auto-approves refunds about every 10 minutes)...')

        def processed():
            row = Refund.objects.get(pk=refund_id)
            if row.status in ('failed', 'rejected'):
                raise StepFailed(refund_id=refund_id, refund_status=row.status, error_code='refund_not_processed')
            self._job_failure(key)
            return row if row.status == 'processed' else None
        row = self._wait(processed)
        if row is None:
            current = Refund.objects.get(pk=refund_id)
            raise NeedsOwner(refund_id=refund_id, refund_status=current.status, waited_seconds=self.wait,
                             observed='Paddle sandbox refund adjustment not approved yet', **self._last_error(key))
        adjustment = self._client().get_adjustment(row.provider_refund_id) if id_shape(row.provider_refund_id, 'adj') else {}
        payment.refresh_from_db()
        facts = {'refund_id': str(row.id), 'provider_refund_id': row.provider_refund_id, 'amount_minor': row.amount_minor,
                 'currency': row.currency, 'refund_status': row.status, 'processed_at': _iso(row.processed_at),
                 'adjustment_status': adjustment.get('status'), 'adjustment_action': adjustment.get('action'),
                 'adjustment_type': adjustment.get('type'), 'payment_status': payment.status,
                 'approver_sha256': sha256_email(self.approver_email), 'id_shapes': {'adj': id_shape(row.provider_refund_id, 'adj')}}
        if (adjustment.get('status') != 'approved' or adjustment.get('action') != 'refund' or adjustment.get('type') != 'full'
                or adjustment.get('transaction_id') != payment.provider_payment_id or row.amount_minor != payment.amount_minor):
            raise StepFailed(error_code='refund_identity_missing', **facts)
        return facts

    def step_entitlement_revoked(self):
        from billing.models import Entitlement
        order, payment, entitlement = self.state['order'], self.state['payment'], self.state['entitlement']
        order.refresh_from_db()
        payment.refresh_from_db()
        entitlement.refresh_from_db()
        active = Entitlement.objects.filter(order=order, revoked_at=None).count()
        if entitlement.revoked_at is None or active or order.fulfillment_status != 'refunded' or payment.status != 'refunded':
            raise StepFailed(active_entitlements=active, fulfillment_status=order.fulfillment_status, payment_status=payment.status,
                             error_code='entitlement_not_revoked')
        return {'entitlement_id': str(entitlement.id), 'revoked_at': _iso(entitlement.revoked_at), 'active_entitlements': active,
                'fulfillment_status': order.fulfillment_status, 'payment_status': payment.status}

    def step_subscription_cancelled(self):
        """Owner answer (b): the test-only subscription is cancelled immediately at the end of the run (real
        subscriptions keep period-end cancel), confirmed by a Paddle GET showing `canceled`."""
        sub = self._run_subscription()
        if sub is None:
            raise StepFailed(error_code='no_running_test_subscription')
        return self._cancel_immediately(sub, self.wait)

    def step_renewal(self):
        """Never observed in an attended window: the first renewal falls due a billing period later, and this run has
        already cancelled the test subscription. Covered by the mocked renewal tests (billing.test_paddle_lifecycle)."""
        sub = self.state.get('subscription')
        if sub is not None:
            sub.refresh_from_db()
        raise NotObserved(reason='renewal_not_due_in_attended_window', cancel_at_period_end=bool(sub and sub.cancel_at_period_end),
                          subscription_status=sub.status if sub else None,
                          covered_by='billing.test_paddle_lifecycle.PaddleLifecycleTests.test_renewal_creates_cycle_order_and_extends')

    def step_live_refused(self):
        # override_settings is process-local to this one-off job (it fires setting-changed signals only here) and is
        # restored by the context manager.
        from billing.gates import is_sandbox_qualifier
        from billing.paddle import configuration
        with override_settings(PADDLE_ENV='live'):
            env_switch = _code(configuration)
            qualifier_in_live = is_sandbox_qualifier(self.state['buyer'], self.state['offer'])
        # Live-shaped placeholders (not credentials) isolate the approval gate from the key-prefix check.
        with override_settings(PADDLE_ENV='live', PADDLE_API_KEY='pdl_live_' + 'qualificationplaceholder',
                               PADDLE_CLIENT_TOKEN='live_qualificationplaceholder', PADDLE_LIVE_APPROVED=False):
            unapproved = _code(configuration)
        facts = {'env_switch_refused': env_switch, 'unapproved_live_refused': unapproved, 'qualifier_refused_in_live': not qualifier_in_live,
                 'live_approved': bool(getattr(settings, 'PADDLE_LIVE_APPROVED', False))}
        if env_switch != 'provider_not_enabled' or unapproved != 'provider_not_enabled' or qualifier_in_live or facts['live_approved']:
            raise StepFailed(error_code='live_not_refused', **facts)
        return facts
