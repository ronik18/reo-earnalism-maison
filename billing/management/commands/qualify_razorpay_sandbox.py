"""Attended Razorpay test-mode qualification of the India prepaid Pass (spec section 10, C3, C9; owner answer O3).

  python manage.py qualify_razorpay_sandbox --buyer <qualifier email> --unit month|year --approver <staff email> \
      --evidence docs/evidence/razorpay-sandbox-pass-<YYYYMMDD>.json [--wait-seconds 900]

Runs on the deployed service in Razorpay test mode while free access stays on. The buyer is the owner's staff account,
the only entry of MAISON_SANDBOX_QUALIFIERS (preflight F32). The command creates the order through the real checkout
service and runs the real outbox worker; the buyer pays with a Razorpay test method at the printed checkout path.
The run first switches on the audited test-only founding offer (`test_offer_activated`, owner answer (a) of
29 Nov 2026) and switches it off in a finally (`test_offer_deactivated`), also on failure or timeout.
Every step passes only on rows the worker wrote after reading Razorpay's API; a wait that times out is `needs_owner`.
Exit codes: 0 all passed, 1 a step failed, 2 a step needs the owner. The evidence JSON is also printed to stdout
(a Render one-off job has no durable disk).
"""
import json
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
TERRITORY = 'IN'
STEPS = ('test_offer_activated', 'preflight', 'order_created', 'buyer_paid', 'webhook_received', 'entitlement_platform', 'sandbox_invoice',
         'refund_processed', 'entitlement_revoked', 'live_refused')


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


class Command(BaseCommand):
    help = 'Attended Razorpay test-mode qualification of the India prepaid Pass; writes evidence JSON (no secrets, buyer as sha256).'

    def add_arguments(self, parser):
        parser.add_argument('--buyer', required=True, help='The qualifier (owner staff account) email; stored only as sha256.')
        parser.add_argument('--unit', required=True, choices=['month', 'year'])
        parser.add_argument('--approver', required=True, help='Staff account that approves the refund; stored only as sha256.')
        parser.add_argument('--evidence', required=True, help='Evidence JSON path, e.g. docs/evidence/razorpay-sandbox-pass-YYYYMMDD.json')
        parser.add_argument('--wait-seconds', type=int, default=900, help='Bound of each wait (1-3600); a timeout is needs_owner.')
        parser.add_argument('--poll-seconds', type=int, default=10, help='Poll interval (1-60).')

    def handle(self, *args, **options):
        path = Path(options['evidence'])
        if path.exists():
            raise CommandError('The evidence file already exists; choose a new path. Nothing was run.', returncode=1)
        if not 1 <= options['wait_seconds'] <= 3600 or not 1 <= options['poll_seconds'] <= 60:
            raise CommandError('--wait-seconds must be 1-3600 and --poll-seconds 1-60. Nothing was run.', returncode=1)
        self.buyer_email = options['buyer'].strip().casefold()
        self.approver_email = options['approver'].strip().casefold()
        self.unit = options['unit']
        self.wait = options['wait_seconds']
        self.poll = options['poll_seconds']
        self.state = {}
        from billing.gates import provider_mode
        try:
            mode = provider_mode('razorpay')
        except DomainError:
            mode = 'unknown'
        self.evidence = Evidence(path, 'razorpay', mode=mode, buyer=self.buyer_email)
        steps = [(name, getattr(self, 'step_' + name)) for name in STEPS]
        report = lambda name, state: self.stdout.write(f'{name}: {state}')  # noqa: E731
        try:
            qualification.run_steps(self.evidence, steps, report=report)
        finally:
            # Owner answer (a), 29 Nov 2026: the test-only offer is switched off again whatever happened; evidence after.
            if self.state.get('opened'):
                from billing.qualification_offer import close_test_offer
                qualification.run_steps(self.evidence, [('test_offer_deactivated',
                                                         lambda: close_test_offer(self.state['actor'], self.state['opened']))], report=report)
            data = self.evidence.write()
            self.stdout.write(json.dumps(data, indent=2, sort_keys=True))
        status = self.evidence.status
        if status != 'passed':
            raise CommandError(f'Razorpay test-mode qualification is {status}; see the evidence steps.', returncode=EXIT[status])
        self.stdout.write(self.style.SUCCESS('Razorpay test-mode qualification passed (test mode only; no live merchant claim).'))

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

    # Steps ---------------------------------------------------------------------------------------------------------
    def step_test_offer_activated(self):
        """Owner answer (a), 29 Nov 2026: switch on the latest test-only founding offer of the unit for this run only,
        audited, as the owner's staff account (the single sandbox qualifier); switched off again in `handle`'s finally."""
        from billing import founding
        from billing.qualification_offer import open_test_offer
        actor = self._staff(self.buyer_email)
        plan = founding.latest_founding_plans().get(self.unit)
        opened = open_test_offer(actor, plan.offer if plan else None)
        self.state.update(actor=actor, opened=opened)
        return opened

    def step_preflight(self):
        from billing import checkout, founding, razorpay
        from billing.gates import is_sandbox_qualifier, provider_mode
        from billing.markets import resolve_market
        checks = {}
        checks['razorpay_test_mode'] = _code(lambda: provider_mode('razorpay')) is None and provider_mode('razorpay') == 'test'
        checks['razorpay_enabled'] = razorpay.enabled()
        configuration = _code(razorpay.configuration)
        checks['configuration_complete'] = configuration is None
        checks['webhook_signing_configured'] = bool(getattr(settings, 'RAZORPAY_WEBHOOK_SECRETS', ()))
        checks['live_not_approved'] = not getattr(settings, 'RAZORPAY_LIVE_APPROVED', False)
        checks['free_access_on_for_others'] = bool(getattr(settings, 'FREE_ACCESS_ENABLED', False))
        qualifiers = frozenset(getattr(settings, 'MAISON_SANDBOX_QUALIFIERS', frozenset()))
        checks['buyer_listed_as_qualifier'] = self.buyer_email in qualifiers
        checks['only_buyer_listed'] = qualifiers == frozenset({self.buyer_email})
        buyer = self._staff(self.buyer_email)
        checks['buyer_active_verified_staff'] = bool(buyer and buyer.is_active and buyer.is_staff and buyer.is_verified)
        market = resolve_market(buyer, TERRITORY) if buyer else None
        checks['buyer_residence_in'] = market is not None and market.code == 'IN'
        offer, offer_error = None, None
        if buyer:
            try:
                offer = founding.offer_for(buyer, self.unit)
            except DomainError as error:
                offer_error = error.code
        checks['founding_test_offer_active'] = bool(
            offer and offer.test_only and offer.approved and offer.active and offer.kind == 'one_time_pass'
            and (offer.market, offer.provider, offer.currency) == ('IN', 'razorpay', 'INR')
            and offer.code == founding.SPECS[self.unit]['code'])
        checks['purchase_gate_admits_buyer'] = bool(buyer and offer and is_sandbox_qualifier(buyer, offer))
        eligible = _code(lambda: checkout.eligible(buyer, offer, TERRITORY)) if buyer and offer else 'not_checked'
        checks['checkout_eligible'] = eligible is None
        approver = self._staff(self.approver_email)
        checks['approver_can_approve_refunds'] = bool(approver and approver.is_active and approver.is_staff and approver.is_verified
                                                      and approver.has_perm('billing.approve_refund'))
        failed = sorted(name for name, ok in checks.items() if not ok)
        if failed:
            codes = {name: code for name, code in (('configuration', configuration), ('offer', offer_error), ('eligible', eligible)) if code}
            raise StepFailed(checks=checks, failed_checks=failed, error_codes=codes)
        self.state.update(buyer=buyer, approver=approver, offer=offer)
        return {'checks': checks, 'unit': self.unit, 'offer_code': offer.code, 'offer_version': offer.version,
                'price_minor': offer.price_minor, 'currency': offer.currency, 'duration_seconds': offer.duration_seconds,
                'qualifier_count': len(qualifiers), 'approver_sha256': sha256_email(self.approver_email),
                'approver_is_buyer': approver.pk == buyer.pk}

    def step_order_created(self):
        from billing import checkout
        from billing.models import Order
        buyer, offer = self.state['buyer'], self.state['offer']
        data = {'offer_id': str(offer.id), 'offer_version': offer.version, 'terms_version': offer.terms_version, 'return_path': '/en/pass/'}
        _, body = checkout.create_order(buyer, data, uuid.uuid4(), TERRITORY)
        order_id = body['order_id']

        def created():
            self._job_failure(f'checkout:{order_id}')
            row = Order.objects.get(pk=order_id)
            return row if row.provider_order_id else None
        order = self._wait(created)
        if order is None:
            raise NeedsOwner(order_id=order_id, waited_seconds=self.wait, observed='no Razorpay order id recorded',
                             **self._last_error(f'checkout:{order_id}'))
        self.state['order'] = order
        path = f'/en/checkout/{order.id}/'
        self.stdout.write(f'Buyer: sign in as the qualifier and pay with a Razorpay test method at {path}')
        return {'order_id': str(order.id), 'provider_order_id': order.provider_order_id, 'checkout_path': path,
                'total_minor': order.total_minor, 'currency': order.currency, 'market': order.market, 'test_only': order.test_only,
                'status': order.status}

    def step_buyer_paid(self):
        from billing.models import Payment
        order = self.state['order']
        self.stdout.write(f'Waiting up to {self.wait} s for a captured Razorpay test payment...')

        def paid():
            rows = list(Payment.objects.filter(order=order, provider='razorpay', verification_source='razorpay_api_test', status='captured'))
            if len(rows) > 1:
                raise StepFailed(captured_payments=len(rows), error_code='duplicate_capture')
            return rows[0] if rows else None
        payment = self._wait(paid)
        if payment is None:
            raise NeedsOwner(order_id=str(order.id), waited_seconds=self.wait, observed='no captured razorpay_api_test payment')
        order.refresh_from_db()
        if order.status != 'paid' or payment.amount_minor != order.total_minor or payment.currency != order.currency:
            raise StepFailed(order_status=order.status, amount_minor=payment.amount_minor, error_code='payment_mismatch')
        self.state['payment'] = payment
        return {'payment_id': str(payment.id), 'provider_payment_id': payment.provider_payment_id, 'verification_source': payment.verification_source,
                'amount_minor': payment.amount_minor, 'currency': payment.currency, 'captured_at': _iso(payment.captured_at), 'order_status': order.status}

    def step_webhook_received(self):
        from billing.models import PaymentEvent
        payment = self.state['payment']

        def applied():
            return list(PaymentEvent.objects.filter(provider='razorpay', payment=payment, status='applied'))
        events = self._wait(applied)
        if not events:
            raise NeedsOwner(payment_id=str(payment.id), waited_seconds=self.wait, observed='no signed Razorpay webhook applied to this payment')
        return {'applied_events': len(events), 'payment_id': str(payment.id), 'first_received_at': _iso(min(e.created_at for e in events))}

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
        from billing.models import Invoice, PaymentAllocation
        order, payment = self.state['order'], self.state['payment']
        invoice = Invoice.objects.filter(order=order).first()
        allocation = PaymentAllocation.objects.filter(payment=payment, invoice=invoice).first() if invoice else None
        holds = bool(invoice and invoice.number == f'SANDBOX-{order.id}' and invoice.amount_minor == order.total_minor
                     and invoice.currency == order.currency and invoice.line_snapshot.get('sandbox') is True
                     and allocation and allocation.amount_minor == order.total_minor)
        if not holds:
            raise StepFailed(invoice_found=bool(invoice), allocation_found=bool(allocation), error_code='sandbox_invoice_missing')
        return {'invoice_number': invoice.number, 'amount_minor': invoice.amount_minor, 'currency': invoice.currency,
                'allocated_minor': allocation.amount_minor, 'issued_at': _iso(invoice.issued_at)}

    def step_refund_processed(self):
        from billing import services
        from billing.models import Refund
        order, payment, buyer, approver = self.state['order'], self.state['payment'], self.state['buyer'], self.state['approver']
        _, proposal = services.request_refund(buyer, order.pk, uuid.uuid4(), reason='other',
                                              description='Attended Razorpay test-mode qualification refund')
        services.approve_refund(approver, proposal['refund_id'], payment.amount_minor, proposal['version'], uuid.uuid4(),
                                reason='Attended Razorpay test-mode qualification')
        refund_id = proposal['refund_id']
        self.stdout.write(f'Refund approved; waiting up to {self.wait} s for the Razorpay test refund to be processed...')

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
                             observed='Razorpay test refund not processed yet', **self._last_error(f'refund-submit:{refund_id}'))
        payment.refresh_from_db()
        if not row.provider_refund_id or not row.provider_refund_id.startswith('rfnd_') or row.amount_minor != payment.amount_minor:
            raise StepFailed(refund_id=refund_id, error_code='refund_identity_missing')
        return {'refund_id': str(row.id), 'provider_refund_id': row.provider_refund_id, 'amount_minor': row.amount_minor,
                'currency': row.currency, 'refund_status': row.status, 'processed_at': _iso(row.processed_at),
                'payment_status': payment.status, 'approver_sha256': sha256_email(self.approver_email)}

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
        from billing.razorpay import configuration
        with override_settings(RAZORPAY_MODE='live'):
            mode_switch = _code(configuration)
        # A live-shaped placeholder id (not a credential) isolates the approval gate from the id-prefix check.
        with override_settings(RAZORPAY_MODE='live', RAZORPAY_KEY_ID='rzp_live_qualificationplaceholder', RAZORPAY_LIVE_APPROVED=False):
            unapproved = _code(configuration)
        facts = {'mode_switch_refused': mode_switch, 'unapproved_live_refused': unapproved,
                 'live_approved': bool(getattr(settings, 'RAZORPAY_LIVE_APPROVED', False))}
        if mode_switch != 'provider_not_enabled' or unapproved != 'provider_not_enabled' or facts['live_approved']:
            raise StepFailed(error_code='live_not_refused', **facts)
        return facts
