"""Attended Xendit test-mode qualification of the SG / PH / TH prepaid Pass (owner decision of 4 Dec 2026: Xendit for SG, PH, TH).

  python manage.py qualify_xendit_sandbox --market SG|PH|TH --buyer <qualifier email> --approver <staff email> \
      --evidence docs/evidence/xendit-sandbox-<market>-<YYYYMMDD>.json [--wait-seconds 900]

Runs on the deployed service with XENDIT_MODE=test while free access stays on. The buyer is the owner's staff account,
the only entry of MAISON_SANDBOX_QUALIFIERS, with a declared residence in the market. The command creates the order
through the real checkout service and runs the real outbox worker; the buyer pays at the printed Maison checkout path
(which opens Xendit's hosted test invoice) with a Xendit test method. Every step passes only on rows the worker wrote after
re-reading Xendit's API, plus a fresh read-only GET of the Xendit records; a wait that times out is `needs_owner`.
Exit codes: 0 all required steps passed, 1 a step failed, 2 a step needs the owner. The evidence JSON is also printed to
stdout (a Render one-off job has no durable disk).

What this run is for (billing/xendit_fields.py lists every `VERIFY` assumption): the `provider_shape` and
`refund_processed` steps record which Xendit response keys, id shapes and statuses were actually observed, so the
assumed names there are confirmed or corrected from evidence. A mismatch is a failed step, never a guess.

Owner steps outside this command (never claimed by it): the Xendit merchant account and test keys, the invoice callback
URL (`/api/v1/webhooks/xendit`) and callback token registered in the Xendit dashboard, the market price
(XENDIT_PASS_PRICES) and tax (XENDIT_TAX), and live approval. This command never enables live mode and checks that live
stays refused.

Xendit is called through `xendit.XenditClient()` only; every call this command makes itself is a GET (invoice, refund).
The create calls are the real checkout and refund services, each behind its own attempt marker.
"""
import json
import re
import uuid
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.test.utils import override_settings

from billing import qualification
from billing.qualification import Evidence, NeedsOwner, StepFailed, sha256_email, wait_for
from core.api import DomainError

EXIT = {'passed': 0, 'failed': 1, 'needs_owner': 2, 'not_observed': 1}
MARKETS = ('SG', 'PH', 'TH')
STEPS = ('test_offer_activated', 'preflight', 'order_created', 'buyer_paid', 'webhook_received', 'provider_shape', 'entitlement_platform',
         'sandbox_invoice', 'refund_processed', 'entitlement_revoked', 'live_refused')
_KEY_NAME = re.compile(r'[a-z][a-z0-9_]{0,39}')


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


def key_names(row):
    """The top-level key names of a provider record, safe for evidence: plain lowercase names only; a name that
    looks like a secret (the evidence writer's own rule) is counted, not recorded."""
    names, withheld = [], 0
    for key in row if isinstance(row, dict) else ():
        if isinstance(key, str) and _KEY_NAME.fullmatch(key) and not qualification._unsafe_key(key):
            names.append(key)
        else:
            withheld += 1
    return sorted(names), withheld


def safe_text(value, limit=40):
    """A short provider label (status, channel) for evidence: plain characters only, else None."""
    return value if isinstance(value, str) and re.fullmatch(r'[A-Za-z0-9_ .:-]{1,%d}' % limit, value) else None


class Command(BaseCommand):
    help = 'Attended Xendit test-mode qualification of the SG/PH/TH prepaid Pass; writes evidence JSON (no secrets, buyer as sha256).'

    def add_arguments(self, parser):
        parser.add_argument('--market', required=True, choices=MARKETS)
        parser.add_argument('--buyer', required=True, help='The qualifier (owner staff account) email; stored only as sha256.')
        parser.add_argument('--approver', required=True, help='Staff account that approves the refund; stored only as sha256.')
        parser.add_argument('--evidence', required=True, help='Evidence JSON path, e.g. docs/evidence/xendit-sandbox-sg-YYYYMMDD.json')
        parser.add_argument('--wait-seconds', type=int, default=900, help='Bound of each wait (1-3600); a timeout is needs_owner.')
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
        self.wait = options['wait_seconds']
        self.poll = options['poll_seconds']
        self.state = {}
        from billing.gates import provider_mode
        try:
            mode = provider_mode('xendit')
        except DomainError:
            mode = 'unknown'
        self.evidence = Evidence(path, 'xendit', mode=mode, buyer=self.buyer_email)
        steps = [(name, getattr(self, 'step_' + name)) for name in STEPS]
        report = lambda name, state: self.stdout.write(f'{name}: {state}')  # noqa: E731
        try:
            qualification.run_steps(self.evidence, steps, report=report)
        finally:
            # The test-only offer is switched off again whatever happened; evidence after.
            if self.state.get('opened'):
                qualification.run_steps(self.evidence, [('test_offer_deactivated', self._close_offer)], report=report)
            data = self.evidence.write()
            self.stdout.write(json.dumps(data, indent=2, sort_keys=True))
        status = self.evidence.status
        if status != 'passed':
            raise CommandError(f'Xendit test-mode qualification of {self.market} is {status}; see the evidence steps.', returncode=EXIT[status])
        self.stdout.write(self.style.SUCCESS(f'Xendit test-mode qualification of {self.market} passed (test mode only; no live merchant claim).'))

    # Helpers -------------------------------------------------------------------------------------------------------
    def _wait(self, check):
        return wait_for(check, seconds=self.wait, interval=self.poll, tick=qualification.run_worker)

    @staticmethod
    def _job_failure(dedupe_key):
        from core.models import OutboxJob
        job = OutboxJob.objects.filter(dedupe_key=dedupe_key).first()
        if job is not None and job.status in ('blocked', 'dead'):
            raise StepFailed(job_status=job.status, error_code=job.error_code or 'job_stopped')

    @staticmethod
    def _last_error(dedupe_key):
        from core.models import OutboxJob
        job = OutboxJob.objects.filter(dedupe_key=dedupe_key).first()
        return {'job_status': job.status if job else None, 'last_error_code': (job.error_code or None) if job else None}

    def _staff(self, email):
        return get_user_model().objects.filter(email__iexact=email).first()

    def _require_owner_qualifier(self, actor):
        qualifiers = frozenset(getattr(settings, 'MAISON_SANDBOX_QUALIFIERS', frozenset()))
        if not (actor and actor.is_active and actor.is_staff and getattr(actor, 'is_verified', False) and qualifiers == frozenset({self.buyer_email})):
            raise DomainError('qualification_actor_refused', "Only the owner's staff account, the single sandbox qualifier, can do this.", 403)

    def _close_offer(self):
        """Switch the test-only offer off again (deactivating never sells anything) and audit it."""
        from billing.models import Offer
        from core.services import audit
        opened = self.state['opened']
        offer = Offer.objects.get(pk=opened['offer_id'])
        if offer.test_only is not True:
            raise DomainError('offer_not_test_only', 'Only a test-only offer is switched on for a qualification run.', 409)
        Offer.objects.filter(pk=offer.pk, test_only=True).update(active=False, approved=bool(opened['previous_approved']))
        event = audit(self.state['actor'], 'billing.qualification_offer_closed', offer, {
            'offer_code': offer.code, 'offer_version': offer.version, 'opened_audit_id': opened['audit_id'], 'approved': bool(opened['previous_approved'])})
        offer.refresh_from_db()
        return {'audit_id': str(event.pk), 'opened_audit_id': opened['audit_id'], 'offer_id': str(offer.pk), 'offer_active': offer.active,
                'offer_approved': offer.approved}

    # Steps ---------------------------------------------------------------------------------------------------------
    def step_test_offer_activated(self):
        """Switch on the market's test-only Pass offer for this run only, audited, as the owner's staff account (the single
        sandbox qualifier). The price and tax are the owner's configuration; without them this step fails closed."""
        from billing import xendit, xendit_pass
        from billing.gates import provider_mode
        from core.services import audit
        actor = self._staff(self.buyer_email)
        self._require_owner_qualifier(actor)
        if provider_mode('xendit') != 'test':
            raise DomainError('provider_not_test_mode', 'Test-only offers are switched on only while Xendit runs in test mode.', 409)
        if not getattr(settings, 'FREE_ACCESS_ENABLED', False):
            raise DomainError('free_access_required', 'A test-only offer is switched on only while free access hides it from everyone else.', 409)
        xendit.tax_config(self.market)
        offer = xendit_pass.ensure_market_offer(actor, self.market)
        if offer.test_only is not True:
            raise DomainError('offer_not_test_only', 'Only a test-only offer is switched on for a qualification run.', 409)
        previous = {'approved': offer.approved, 'active': offer.active}
        offer = xendit_pass.activate_market_offer(actor, self.market)
        event = audit(actor, 'billing.qualification_offer_opened', offer, {
            'offer_code': offer.code, 'offer_version': offer.version, 'provider': 'xendit', 'provider_mode': 'test', 'previous': previous})
        opened = {'audit_id': str(event.pk), 'offer_id': str(offer.pk), 'offer_code': offer.code, 'offer_version': offer.version,
                  'previous_approved': previous['approved'], 'previous_active': previous['active']}
        self.state.update(actor=actor, opened=opened)
        return opened

    def step_preflight(self):
        from billing import checkout, xendit
        from billing.gates import is_sandbox_qualifier, provider_mode
        from billing.markets import MARKETS as MARKET_TABLE, resolve_market
        from billing.models import Offer
        from billing.xendit_pass import XENDIT_PASS_CODES
        checks = {}
        checks['xendit_test_mode'] = _code(lambda: provider_mode('xendit')) is None and provider_mode('xendit') == 'test'
        checks['xendit_enabled'] = xendit.enabled()
        configuration = _code(xendit.configuration)
        checks['configuration_complete'] = configuration is None
        checks['callback_verification_configured'] = bool(getattr(settings, 'XENDIT_CALLBACK_TOKENS', ()))
        checks['live_not_approved'] = not getattr(settings, 'XENDIT_LIVE_APPROVED', False)
        checks['free_access_on_for_others'] = bool(getattr(settings, 'FREE_ACCESS_ENABLED', False))
        checks['public_base_url_set'] = bool(getattr(settings, 'PUBLIC_BASE_URL', ''))
        checks['market_enabled'] = self.market in tuple(getattr(settings, 'MAISON_PAID_MARKETS', ())) \
            and self.market in tuple(getattr(settings, 'MAISON_SERVICE_TERRITORIES', ()))
        checks['market_routes_to_xendit'] = MARKET_TABLE.get(self.market, (None,))[0] == 'xendit'
        tax = _code(lambda: xendit.tax_config(self.market))
        checks['tax_configured'] = tax is None
        price = (getattr(settings, 'XENDIT_PASS_PRICES', None) or {}).get(XENDIT_PASS_CODES.get(self.market))
        checks['price_configured'] = type(price) is int and price > 0
        qualifiers = frozenset(getattr(settings, 'MAISON_SANDBOX_QUALIFIERS', frozenset()))
        checks['buyer_listed_as_qualifier'] = self.buyer_email in qualifiers
        checks['only_buyer_listed'] = qualifiers == frozenset({self.buyer_email})
        buyer = self._staff(self.buyer_email)
        checks['buyer_active_verified_staff'] = bool(buyer and buyer.is_active and buyer.is_staff and buyer.is_verified)
        market = resolve_market(buyer, self.market) if buyer else None
        checks['buyer_residence_in_market'] = market is not None and market.code == self.market
        offer = Offer.objects.filter(code=XENDIT_PASS_CODES.get(self.market)).order_by('-version').first()
        checks['xendit_test_offer_active'] = bool(
            offer and offer.test_only and offer.approved and offer.active and offer.kind == 'one_time_pass'
            and (offer.market, offer.provider) == (self.market, 'xendit') and offer.currency == MARKET_TABLE[self.market][1]
            and offer.price_minor == price)
        checks['purchase_gate_admits_buyer'] = bool(buyer and offer and is_sandbox_qualifier(buyer, offer))
        eligible = _code(lambda: checkout.eligible(buyer, offer, self.market)) if buyer and offer else 'not_checked'
        checks['checkout_eligible'] = eligible is None
        approver = self._staff(self.approver_email)
        checks['approver_can_approve_refunds'] = bool(approver and approver.is_active and approver.is_staff and approver.is_verified
                                                      and approver.has_perm('billing.approve_refund'))
        failed = sorted(name for name, ok in checks.items() if not ok)
        if failed:
            codes = {name: code for name, code in (('configuration', configuration), ('tax', tax), ('eligible', eligible)) if code}
            raise StepFailed(checks=checks, failed_checks=failed, error_codes=codes)
        self.state.update(buyer=buyer, approver=approver, offer=offer)
        return {'checks': checks, 'market': self.market, 'offer_code': offer.code, 'offer_version': offer.version,
                'price_minor': offer.price_minor, 'currency': offer.currency, 'duration_seconds': offer.duration_seconds,
                'tax_mode': xendit.tax_config(self.market)['mode'], 'tax_rate_bps': xendit.tax_config(self.market)['rate_bps'],
                'qualifier_count': len(qualifiers), 'approver_sha256': sha256_email(self.approver_email),
                'approver_is_buyer': approver.pk == buyer.pk}

    def step_order_created(self):
        from billing import checkout, xendit_fields as F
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
            raise NeedsOwner(order_id=order_id, waited_seconds=self.wait, observed='no Xendit invoice id recorded',
                             **self._last_error(f'checkout:{order_id}'))
        if not F.valid_invoice_id(order.provider_order_id):
            raise StepFailed(order_id=order_id, error_code='invoice_id_shape_unexpected')
        self.state['order'] = order
        path = f'/en/checkout/{order.id}/'
        self.stdout.write(f'Buyer: sign in as the qualifier and pay with a Xendit test method at {path} (it opens the hosted invoice at {F.CHECKOUT_HOST}).')
        tax = (order.offer_snapshot or {}).get('tax') or {}
        return {'order_id': str(order.id), 'provider_invoice_id': order.provider_order_id, 'checkout_path': path, 'hosted_checkout_host': F.CHECKOUT_HOST,
                'total_minor': order.total_minor, 'currency': order.currency, 'market': order.market, 'test_only': order.test_only,
                'status': order.status, 'tax_mode': tax.get('mode'), 'tax_minor': tax.get('tax_minor'), 'net_minor': tax.get('net_minor')}

    def step_buyer_paid(self):
        from billing.models import Payment
        order = self.state['order']
        self.stdout.write(f'Waiting up to {self.wait} s for a paid Xendit test invoice...')

        def paid():
            rows = list(Payment.objects.filter(order=order, provider='xendit', verification_source='xendit_api_test', status='captured'))
            if len(rows) > 1:
                raise StepFailed(captured_payments=len(rows), error_code='duplicate_capture')
            return rows[0] if rows else None
        payment = self._wait(paid)
        if payment is None:
            raise NeedsOwner(order_id=str(order.id), waited_seconds=self.wait, observed='no captured xendit_api_test payment')
        order.refresh_from_db()
        if order.status != 'paid' or payment.amount_minor != order.total_minor or payment.currency != order.currency:
            raise StepFailed(order_status=order.status, amount_minor=payment.amount_minor, error_code='payment_mismatch')
        self.state['payment'] = payment
        return {'payment_id': str(payment.id), 'provider_payment_id': payment.provider_payment_id, 'verification_source': payment.verification_source,
                'amount_minor': payment.amount_minor, 'currency': payment.currency, 'captured_at': _iso(payment.captured_at), 'order_status': order.status}

    def step_webhook_received(self):
        """The invoice callback reached `/api/v1/webhooks/xendit` with the right token and was applied. A payment that
        only the return-page poll reconciled is `needs_owner`: the callback URL/token is not registered yet."""
        from billing.models import PaymentEvent
        order, payment = self.state['order'], self.state['payment']

        def applied():
            return list(PaymentEvent.objects.filter(provider='xendit', status='applied', event_type__in=('invoice.paid', 'invoice.settled')))
        events = self._wait(applied)
        if not events:
            raise NeedsOwner(payment_id=str(payment.id), waited_seconds=self.wait,
                             observed='no authenticated Xendit callback applied; register the invoice callback URL and token in the Xendit dashboard')
        return {'applied_events': len(events), 'event_types': sorted({e.event_type for e in events}), 'payment_id': str(payment.id),
                'first_received_at': _iso(min(e.created_at for e in events))}

    def step_provider_shape(self):
        """Fresh read-only GET of the invoice: confirms (or corrects) the assumed field names, statuses, id and money in
        billing/xendit_fields.py from what Xendit really returned."""
        from billing import xendit, xendit_fields as F
        order, payment = self.state['order'], self.state['payment']
        row = xendit.XenditClient().fetch_invoice(order.provider_order_id)
        names, withheld = key_names(row)
        expected = {'id': F.K_ID, 'external_id': F.K_EXTERNAL_ID, 'amount': F.K_AMOUNT, 'currency': F.K_CURRENCY, 'status': F.K_STATUS}
        missing = sorted(role for role, key in expected.items() if key not in row)
        facts = {'observed_fields': names, 'withheld_field_count': withheld, 'missing_expected_fields': missing,
                 'status_observed': safe_text(row.get(F.K_STATUS)), 'status_in_paid_set': row.get(F.K_STATUS) in F.STATUS_PAID,
                 'invoice_id_shape_valid': F.valid_invoice_id(row.get(F.K_ID)), 'external_id_is_order': row.get(F.K_EXTERNAL_ID) == str(order.id),
                 'currency_observed': safe_text(row.get(F.K_CURRENCY), 8), 'payment_id_present': F.K_PAYMENT_ID in row,
                 'payment_id_used_is_provider_payment_id': row.get(F.K_PAYMENT_ID) == payment.provider_payment_id,
                 'payment_method_observed': safe_text(row.get(F.K_PAYMENT_METHOD)), 'payment_channel_observed': safe_text(row.get(F.K_PAYMENT_CHANNEL))}
        try:
            facts['amount_minor_observed'] = xendit.amount_minor(row, order.currency)
        except DomainError as error:
            raise StepFailed(error_code=error.code, **facts)
        holds = (not missing and facts['status_in_paid_set'] and facts['invoice_id_shape_valid'] and facts['external_id_is_order']
                 and facts['currency_observed'] == order.currency and facts['amount_minor_observed'] == order.total_minor)
        if not holds:
            raise StepFailed(error_code='provider_shape_mismatch', **facts)
        return facts

    def step_entitlement_platform(self):
        from billing.models import Entitlement
        order, buyer = self.state['order'], self.state['buyer']
        order.refresh_from_db()
        rows = list(Entitlement.objects.filter(order=order))
        row = rows[0] if len(rows) == 1 else None
        term = int((row.valid_until - row.valid_from).total_seconds()) if row and row.valid_until else None
        holds = bool(row and row.user_id == buyer.pk and row.scope == 'platform' and row.source == 'one_time_order' and row.edition_id is None
                     and row.revoked_at is None and row.status == 'active' and sorted(row.formats) == ['audio', 'reader']
                     and row.grant_key == f'order:{order.id}' and term == order.offer_snapshot.get('duration_seconds')
                     and order.fulfillment_status == 'granted')
        if not holds:
            raise StepFailed(entitlements=len(rows), fulfillment_status=order.fulfillment_status, term_seconds=term,
                             scope=row.scope if row else None, error_code='entitlement_not_granted')
        self.state['entitlement'] = row
        return {'entitlement_id': str(row.id), 'scope': row.scope, 'source': row.source, 'formats': sorted(row.formats),
                'term_seconds': term, 'valid_until': _iso(row.valid_until), 'fulfillment_status': order.fulfillment_status}

    def step_sandbox_invoice(self):
        """The Maison sandbox receipt equals the payment and carries the tax the buyer was shown (net + tax = total)."""
        from billing.models import Invoice, PaymentAllocation
        order, payment = self.state['order'], self.state['payment']
        invoice = Invoice.objects.filter(order=order).first()
        allocation = PaymentAllocation.objects.filter(payment=payment, invoice=invoice).first() if invoice else None
        shown = (order.offer_snapshot or {}).get('tax') or {}
        carried = ((invoice.line_snapshot or {}).get('tax') or {}) if invoice else {}
        tax_ok = bool(shown and carried == shown and shown.get('net_minor', -1) + shown.get('tax_minor', -1) == order.total_minor)
        holds = bool(invoice and invoice.number == f'SANDBOX-{order.id}' and invoice.amount_minor == order.total_minor
                     and invoice.currency == order.currency and invoice.line_snapshot.get('sandbox') is True
                     and allocation and allocation.amount_minor == order.total_minor and tax_ok)
        if not holds:
            raise StepFailed(invoice_found=bool(invoice), allocation_found=bool(allocation), tax_matches=tax_ok, error_code='sandbox_invoice_missing')
        return {'invoice_number': invoice.number, 'amount_minor': invoice.amount_minor, 'currency': invoice.currency,
                'allocated_minor': allocation.amount_minor, 'tax_mode': shown.get('mode'), 'tax_rate_bps': shown.get('rate_bps'),
                'net_minor': shown.get('net_minor'), 'tax_minor': shown.get('tax_minor'), 'issued_at': _iso(invoice.issued_at)}

    def step_refund_processed(self):
        from billing import services, xendit, xendit_fields as F
        from billing.models import Refund
        order, payment, buyer, approver = self.state['order'], self.state['payment'], self.state['buyer'], self.state['approver']
        _, proposal = services.request_refund(buyer, order.pk, uuid.uuid4(), reason='other',
                                              description='Attended Xendit test-mode qualification refund')
        services.approve_refund(approver, proposal['refund_id'], payment.amount_minor, proposal['version'], uuid.uuid4(),
                                reason='Attended Xendit test-mode qualification')
        refund_id = proposal['refund_id']
        self.stdout.write(f'Refund approved; waiting up to {self.wait} s for the Xendit test refund to be processed...')

        def processed():
            row = Refund.objects.get(pk=refund_id)
            if row.status in ('failed', 'rejected'):
                raise StepFailed(refund_id=refund_id, refund_status=row.status, error_code='refund_not_processed')
            self._job_failure(f'refund-submit:{refund_id}')
            return row if row.status == 'processed' else None
        row = self._wait(processed)
        if row is None:
            current = Refund.objects.get(pk=refund_id)
            raise NeedsOwner(refund_id=refund_id, refund_status=current.status, waited_seconds=self.wait,
                             observed='Xendit test refund not processed yet', **self._last_error(f'refund-submit:{refund_id}'))
        payment.refresh_from_db()
        if not F.valid_refund_id(row.provider_refund_id) or row.amount_minor != payment.amount_minor:
            raise StepFailed(refund_id=refund_id, error_code='refund_identity_missing')
        remote = xendit.XenditClient().fetch_refund(row.provider_refund_id)
        names, withheld = key_names(remote)
        status_observed = safe_text(remote.get(F.RK_STATUS))
        facts = {'refund_id': str(row.id), 'provider_refund_id': row.provider_refund_id, 'amount_minor': row.amount_minor, 'currency': row.currency,
                 'refund_status': row.status, 'processed_at': _iso(row.processed_at), 'payment_status': payment.status,
                 'provider_refund_fields': names, 'withheld_field_count': withheld, 'provider_status_observed': status_observed,
                 'provider_status_in_succeeded_set': remote.get(F.RK_STATUS) in F.REFUND_SUCCEEDED,
                 'reference_is_refund': remote.get(F.RK_REFERENCE) == str(row.id), 'approver_sha256': sha256_email(self.approver_email)}
        if not (facts['provider_status_in_succeeded_set'] and facts['reference_is_refund']):
            raise StepFailed(error_code='refund_shape_mismatch', **facts)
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

    def step_live_refused(self):
        """Live stays refused: by configuration without approval, and at checkout even if approved (no per-market tax invoice
        policy exists, so a live receipt would be fake)."""
        from billing import xendit, xendit_checkout
        offer = self.state['offer']
        # Live-shaped placeholder keys (not credentials) isolate each gate from the key-prefix check.
        live_key = 'xnd_' + 'production_' + 'X' * 14
        with override_settings(XENDIT_MODE='live'):
            mode_switch = _code(xendit.configuration)
        with override_settings(XENDIT_MODE='live', XENDIT_SECRET_KEY=live_key, XENDIT_LIVE_APPROVED=False):
            unapproved = _code(xendit.configuration)
        with override_settings(XENDIT_MODE='live', XENDIT_SECRET_KEY=live_key, XENDIT_LIVE_APPROVED=True):
            checkout_refused = _code(lambda: xendit_checkout.eligible(self.state['buyer'], offer))
        facts = {'mode_switch_refused': mode_switch, 'unapproved_live_refused': unapproved, 'approved_live_checkout_refused': checkout_refused,
                 'live_approved': bool(getattr(settings, 'XENDIT_LIVE_APPROVED', False))}
        if (mode_switch != 'provider_not_enabled' or unapproved != 'provider_not_enabled' or checkout_refused != 'provider_not_enabled'
                or facts['live_approved']):
            raise StepFailed(error_code='live_not_refused', **facts)
        return facts
