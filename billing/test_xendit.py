"""Xendit (SG, PH, TH): processor, sandbox only. Recorded-style fixtures and fakes; nothing here reaches Xendit.

Field names are Xendit assumptions kept in billing/xendit_fields.py (VERIFY against Xendit docs/sandbox).
"""
import json
import threading
import uuid
from decimal import Decimal
from pathlib import Path
from unittest.mock import MagicMock, patch

from django.contrib.auth import get_user_model
from django.core.exceptions import ImproperlyConfigured
from django.db import IntegrityError, connection, transaction
from django.test import SimpleTestCase, TestCase, TransactionTestCase, override_settings
from django.utils import timezone

from config import payments
from core.api import DomainError
from core.models import OutboxJob
from library.validation import validate_schema
from . import checkout, services, xendit, xendit_checkout, xendit_pass
from .markets import CURRENCY_EXPONENT, MARKETS, from_major, resolve_market, to_major
from .models import Entitlement, Invoice, Offer, Order, Payment, PaymentEvent, Refund
from .testing import declare_residence

FIXTURES = Path(__file__).resolve().parent / 'fixtures' / 'xendit'
TERRITORIES = ('IN', 'US', 'GB', 'SG', 'PH', 'TH')
# Test-only numbers. The real prices and tax are owner-supplied configuration and are never defaulted.
CASES = {'SG': ('SGD', 1200, 900), 'PH': ('PHP', 29900, 1200), 'TH': ('THB', 19900, 700)}
TOKEN, PREVIOUS = 'cb-token-current-0001', 'cb-token-previous-0001'
INVOICE = '5f9a3cbf2e1b8a0c7d4e6f01'
CONFIG = dict(
    XENDIT_ENABLED=True, XENDIT_MODE='test', XENDIT_SECRET_KEY='xnd_development_fixture', XENDIT_PUBLIC_KEY='xnd_public_development_fixture',
    XENDIT_CALLBACK_TOKENS=(TOKEN, PREVIOUS), XENDIT_LIVE_APPROVED=False, FREE_ACCESS_ENABLED=False,
    XENDIT_PASS_PRICES={f'pass-{m.lower()}-30d': price for m, (_, price, _) in CASES.items()},
    XENDIT_TAX={m: {'mode': 'inclusive', 'rate_bps': rate, 'registration': 'REG-' + m} for m, (_, _, rate) in CASES.items()},
    MAISON_SERVICE_TERRITORIES=TERRITORIES, MAISON_PAID_MARKETS=('IN', 'US', 'GB', 'SG', 'PH', 'TH'),
    PUBLIC_BASE_URL='http://127.0.0.1:8008',
)


REAL_CLIENT = xendit.XenditClient


def fixture(name, order=None, refund=None, market='SG', invoice_id=INVOICE):
    currency, price, _ = CASES[market]
    text = (FIXTURES / name).read_text().replace('rfd-5f9a3cbf2e1b8a0c', 'rfd-' + invoice_id).replace('py-5f9a3cbf-2e1b-4a0c-9d4e-6f0100000001', 'py-' + invoice_id).replace(INVOICE, invoice_id)
    text = text.replace('{order_id}', str(order.id) if order else '').replace('{currency}', currency)
    text = text.replace('{refund_id}', str(refund.id) if refund else '')
    text = text.replace('{amount_major}', json.dumps(float(Decimal(to_major(price, currency)))))
    return json.loads(text)


def code(callable_, *args, **kwargs):
    try:
        callable_(*args, **kwargs)
    except DomainError as error:
        return error.code
    return None


class Base(TestCase):
    market = 'SG'

    def setUp(self):
        override = override_settings(**CONFIG)
        override.enable(); self.addCleanup(override.disable)
        self.staff = get_user_model().objects.create_superuser('staff@example.test', 'Local-Staff-Test-Strong47')
        self.user = self.member('buyer@example.test', self.market)
        self.offer = xendit_pass.ensure_market_offer(self.staff, self.market)
        xendit_pass.activate_market_offer(self.staff, self.market)
        self.offer.refresh_from_db()
        self.client_patch = patch('billing.xendit.XenditClient')
        self.fake = self.client_patch.start().return_value
        self.addCleanup(self.client_patch.stop)

    def member(self, email, country):
        user = get_user_model().objects.create_user(email, 'Local-Payment-Test-Strong47', is_verified=True)
        declare_residence(user, country)
        return user

    def data(self, offer=None):
        offer = offer or self.offer
        return {'offer_id': str(offer.id), 'offer_version': offer.version, 'terms_version': offer.terms_version, 'return_path': '/vault/'}

    def create(self, user=None, territory=None):
        status, body = checkout.create_order(user or self.user, self.data(), uuid.uuid4(), territory or self.market)
        self.assertEqual(status, 202)
        return Order.objects.get(pk=body['order_id'])

    def job(self, order):
        return OutboxJob.objects.get(dedupe_key=f'checkout:{order.id}')

    def ready(self, **kwargs):
        """An order with its hosted invoice created (the fake Xendit returns the pending fixture)."""
        order = self.create(**kwargs)
        self.fake.create_invoice.return_value = fixture('invoice-pending.json', order, market=self.market)
        xendit_checkout.prepare_invoice(self.job(order))
        order.refresh_from_db()
        return order

    def paid(self, order):
        self.fake.fetch_invoice.return_value = fixture('invoice-paid.json', order, market=self.market)

    def webhook(self, body, token=TOKEN, webhook_id=None, **extra):
        headers = {} if token is None else {'HTTP_X_CALLBACK_TOKEN': token}
        if webhook_id:
            headers['HTTP_WEBHOOK_ID'] = webhook_id
        raw = body if isinstance(body, bytes) else json.dumps(body).encode()
        return self.client.post('/api/v1/webhooks/xendit', raw, content_type='application/json', **headers, **extra)


class MarketTableTests(SimpleTestCase):
    def test_every_active_region_has_one_provider_and_currency(self):
        self.assertEqual(MARKETS['SG'], ('xendit', 'SGD'))
        self.assertEqual(MARKETS['PH'], ('xendit', 'PHP'))
        self.assertEqual(MARKETS['TH'], ('xendit', 'THB'))
        self.assertEqual({k: v for k, v in MARKETS.items() if k in ('IN', 'US', 'GB')},
                         {'IN': ('razorpay', 'INR'), 'US': ('paddle', 'USD'), 'GB': ('paddle', 'GBP')})
        self.assertEqual(set(MARKETS), set(json.loads((Path(__file__).resolve().parent.parent / 'contracts/publication-policy.json').read_text())['whitelist']))

    def test_currency_exponents_and_conversion(self):
        self.assertEqual({c for _, c in MARKETS.values()}, set(CURRENCY_EXPONENT))
        self.assertEqual(to_major(1234, 'SGD'), '12.34')
        self.assertEqual(to_major(5, 'THB'), '0.05')
        self.assertEqual(from_major(12.34, 'PHP'), 1234)
        self.assertEqual(from_major('0.1', 'SGD'), 10)
        self.assertEqual(from_major(19.99, 'THB'), 1999)
        for bad in (12.345, -1, 'x', None, True):
            with self.assertRaises(ValueError):
                from_major(bad, 'SGD')
        with self.assertRaises(KeyError):
            to_major(1, 'JPY')

    def test_defaults_keep_every_xendit_market_disabled(self):
        import os
        import subprocess
        import sys
        env = {k: v for k, v in os.environ.items() if not k.startswith(('XENDIT', 'MAISON_PAID'))}
        out = subprocess.run([sys.executable, '-c', 'import django,os;os.environ.setdefault("DJANGO_SETTINGS_MODULE","config.settings");'
                              'from django.conf import settings as s;print(s.XENDIT_ENABLED,s.XENDIT_MODE,s.MAISON_PAID_MARKETS,s.XENDIT_PASS_PRICES,s.XENDIT_TAX)'],
                             env=env, capture_output=True, text=True, cwd=str(Path(__file__).resolve().parent.parent))
        self.assertEqual(out.stdout.strip(), "False test ('IN', 'US', 'GB') {} {}", out.stderr[-400:])


class ConfigurationTests(SimpleTestCase):
    base = dict(enabled=True, mode='test', secret_key='xnd_development_x', public_key='', callback_tokens=(TOKEN,), live_approved=False,
                prices={'pass-sg-30d': 1200}, tax={'SG': {'mode': 'inclusive', 'rate_bps': 900, 'registration': 'R'}}, markets=('SG',))

    def check(self, **change):
        payments.validate_xendit(**{**self.base, **change})

    def refused(self, **change):
        with self.assertRaises(ImproperlyConfigured):
            self.check(**change)

    def test_complete_test_configuration_passes(self):
        self.check()
        self.check(enabled=False, markets=(), prices={}, tax={}, secret_key='')

    def test_live_without_approval_refused(self):
        self.refused(mode='live', secret_key='xnd_production_x')
        self.check(mode='live', secret_key='xnd_production_x', live_approved=True)

    def test_mode_typo_and_key_mismatch_refused(self):
        self.refused(mode='sandbox')
        self.refused(mode='Live')
        self.refused(secret_key='xnd_production_x')
        self.refused(mode='live', secret_key='xnd_development_x', live_approved=True)
        self.refused(public_key='xnd_public_production_x')

    def test_enabled_but_incomplete_refused(self):
        self.refused(secret_key='')
        self.refused(callback_tokens=())
        self.refused(callback_tokens=('short',))
        self.refused(callback_tokens=('a' * 10, 'b' * 10, 'c' * 10))
        self.refused(prices={})
        self.refused(tax={})

    def test_listed_market_requires_enabled_prices_and_tax(self):
        self.refused(enabled=False)
        self.refused(prices={'pass-ph-30d': 100})
        self.refused(tax={'PH': {'mode': 'inclusive', 'rate_bps': 1200, 'registration': 'R'}})

    def test_bad_price_and_tax_shapes_refused_even_when_disabled(self):
        for prices in ({'pass-sg-30d': 0}, {'pass-sg-30d': -5}, {'pass-sg-30d': '1200'}, {'pass-sg-30d': 12.5}, {'pass-sg-30d': True}, []):
            self.refused(enabled=False, markets=(), prices=prices)
        for row in ({'mode': 'exclusive', 'rate_bps': 900, 'registration': 'R'}, {'mode': 'inclusive', 'rate_bps': '9', 'registration': 'R'},
                    {'mode': 'inclusive', 'rate_bps': 9000, 'registration': 'R'}, {'mode': 'inclusive', 'rate_bps': 900, 'registration': ''}):
            self.refused(enabled=False, markets=(), tax={'SG': row})
        self.refused(enabled=False, markets=(), tax={'US': {'mode': 'inclusive', 'rate_bps': 900, 'registration': 'R'}})

    def test_sandbox_qualifiers_refused_while_xendit_live(self):
        self.assertEqual(payments.validate_qualifiers('a@example.test', 'sandbox', 'test', 'test'), frozenset({'a@example.test'}))
        with self.assertRaises(ImproperlyConfigured):
            payments.validate_qualifiers('a@example.test', 'sandbox', 'test', 'live')

    def test_runtime_configuration_fails_closed(self):
        for change in (dict(XENDIT_ENABLED=False), dict(XENDIT_SECRET_KEY=''), dict(XENDIT_CALLBACK_TOKENS=()), dict(XENDIT_MODE='live'),
                       dict(XENDIT_MODE='live', XENDIT_SECRET_KEY='xnd_production_x'), dict(XENDIT_SECRET_KEY='xnd_production_x')):
            with override_settings(**{**CONFIG, **change}):
                self.assertEqual(code(xendit.configuration), 'provider_not_enabled', change)
        with override_settings(**CONFIG):
            self.assertEqual(xendit.configuration()[0], 'test')
        with override_settings(**{**CONFIG, 'XENDIT_TAX': {}}):
            self.assertEqual(code(xendit.tax_config, 'SG'), 'tax_not_configured')

    def test_tax_figures_inclusive(self):
        self.assertEqual(xendit.tax_figures(1090, {'rate_bps': 900}), (1000, 90))
        self.assertEqual(xendit.tax_figures(1200, {'rate_bps': 900}), (1101, 99))
        self.assertEqual(xendit.tax_figures(1200, {'rate_bps': 0}), (1200, 0))


class SchemaTests(Base):
    def test_database_enforces_the_market_table(self):
        row = dict(code='x-pass', name='x', kind='one_time_pass', formats=['reader'], price_minor=100, duration_seconds=10, terms_version='t')
        for market, provider, currency in (('SG', 'xendit', 'USD'), ('SG', 'razorpay', 'SGD'), ('PH', 'xendit', 'SGD'), ('TH', 'paddle', 'THB'), ('ID', 'xendit', 'IDR')):
            with self.assertRaises(IntegrityError), transaction.atomic():
                Offer.objects.create(market=market, provider=provider, currency=currency, **row)
        Offer.objects.create(market='TH', provider='xendit', currency='THB', **row)

    def test_order_provider_and_verifier_constraints(self):
        order = self.create()
        with self.assertRaises(IntegrityError), transaction.atomic():
            Order.objects.filter(pk=order.pk).update(provider='stripe')
        with self.assertRaises(IntegrityError), transaction.atomic():
            Order.objects.filter(pk=order.pk).update(currency='USD')
        with self.assertRaises(IntegrityError), transaction.atomic():
            Payment.objects.create(order=order, provider='xendit', provider_payment_id='p1', amount_minor=1, currency='SGD',
                                   captured_at=timezone.now(), verification_source='razorpay_api_test', evidence_sha256='f' * 64)

    def test_paid_entitlement_needs_a_verified_xendit_payment(self):
        order = self.create()
        grant = dict(user=self.user, source='one_time_order', scope='platform', order=order, formats=['reader'], valid_from=timezone.now(),
                     valid_until=timezone.now() + timezone.timedelta(days=1), grant_key='g1')
        with self.assertRaises(IntegrityError), transaction.atomic():
            Entitlement.objects.create(**grant)
        Payment.objects.create(order=order, provider='xendit', provider_payment_id='p1', amount_minor=order.total_minor, currency=order.currency,
                               captured_at=timezone.now(), verification_source='xendit_api_live', evidence_sha256='f' * 64)
        with self.assertRaises(IntegrityError), transaction.atomic():  # a live verifier cannot back a test-only order
            Entitlement.objects.create(**grant)
        Payment.objects.create(order=order, provider='xendit', provider_payment_id='p2', amount_minor=order.total_minor, currency=order.currency,
                               captured_at=timezone.now(), verification_source='xendit_api_test', evidence_sha256='e' * 64)
        Entitlement.objects.create(**grant)


class OfferTests(Base):
    def test_offer_is_a_prepaid_one_time_pass_with_configured_price(self):
        for market, (currency, price, rate) in CASES.items():
            offer = Offer.objects.filter(code=f'pass-{market.lower()}-30d').first() or xendit_pass.ensure_market_offer(self.staff, market)
            self.assertEqual((offer.kind, offer.provider, offer.currency, offer.price_minor, offer.test_only), ('one_time_pass', 'xendit', currency, price, True))
            self.assertIsNone(offer.edition_id)
            self.assertIn(f'{rate / 100:g}% tax', offer.terms_summary)

    def test_new_offers_are_inactive_until_activation(self):
        offer = xendit_pass.ensure_market_offer(self.staff, 'PH')
        self.assertEqual((offer.active, offer.approved), (False, False))
        self.assertEqual(xendit_pass.ensure_market_offer(self.staff, 'PH').pk, offer.pk)

    def test_price_change_is_a_new_version(self):
        with override_settings(XENDIT_PASS_PRICES={**CONFIG['XENDIT_PASS_PRICES'], 'pass-sg-30d': 1500}):
            newer = xendit_pass.ensure_market_offer(self.staff, 'SG')
        self.assertEqual((newer.version, newer.price_minor, newer.active), (self.offer.version + 1, 1500, False))

    def test_missing_price_or_tax_fails_closed(self):
        with override_settings(XENDIT_PASS_PRICES={}):
            self.assertEqual(code(xendit_pass.ensure_market_offer, self.staff, 'SG'), 'XENDIT_PRICE_MISSING')
            self.assertEqual(code(xendit_pass.activate_market_offer, self.staff, 'SG'), 'XENDIT_PRICE_MISSING')
        with override_settings(XENDIT_TAX={}):
            self.assertEqual(code(xendit_pass.ensure_market_offer, self.staff, 'SG'), 'tax_not_configured')
            self.assertEqual(code(checkout.eligible, self.user, self.offer, 'SG'), 'tax_not_configured')
        self.assertEqual(code(xendit_pass.ensure_market_offer, self.staff, 'US'), 'MARKET_UNKNOWN')
        self.assertEqual(code(xendit_pass.ensure_market_offer, self.user, 'SG'), 'forbidden')

    def test_offer_data_shows_the_configured_tax_and_matches_the_contract(self):
        data = checkout.offer_data(self.offer)
        self.assertEqual(data['tax'], {'mode': 'inclusive', 'rate_bps': 900})
        self.assertEqual(data['price'], {'amount_minor': 1200, 'currency': 'SGD'})
        self.assertFalse(data['auto_renews'])
        validate_schema(data, 'Offer')
        self.assertNotIn('registration', json.dumps(data))


class CheckoutTests(Base):
    def test_each_market_gets_a_hosted_invoice_once(self):
        for market, (currency, price, rate) in CASES.items():
            self.market = market
            user = self.member(f'{market}@example.test', market)
            offer = xendit_pass.ensure_market_offer(self.staff, market); xendit_pass.activate_market_offer(self.staff, market)
            status, body = checkout.create_order(user, self.data(offer), uuid.uuid4(), market)
            order = Order.objects.get(pk=body['order_id'])
            self.assertEqual((order.provider, order.market, order.currency, order.total_minor, order.test_only), ('xendit', market, currency, price, True))
            self.assertEqual(order.offer_snapshot['tax'], {'mode': 'inclusive', 'rate_bps': rate, 'net_minor': xendit.tax_figures(price, {'rate_bps': rate})[0],
                                                          'tax_minor': xendit.tax_figures(price, {'rate_bps': rate})[1]})
            invoice_id = f'inv{market}' + '0' * 18
            self.fake.create_invoice.return_value = fixture('invoice-pending.json', order, market=market, invoice_id=invoice_id)
            xendit_checkout.prepare_invoice(self.job(order))
            order.refresh_from_db()
            self.assertEqual((order.provider_order_id, order.status), (invoice_id, 'created'))
            data = services.order_data(order)
            validate_schema(data, 'Order')
            self.assertEqual(data['checkout']['checkout_url'], f'https://checkout.xendit.co/web/{invoice_id}')
            self.assertEqual(data['amount'], {'amount_minor': price, 'currency': currency})
            self.assertEqual(data['fulfillment_status'], 'pending')
            self.assertFalse(Entitlement.objects.filter(user=user).exists())
            sent = self.fake.create_invoice.call_args.args[0]
            self.assertEqual(sent.total_minor, price)

    def test_invoice_request_uses_exact_major_units_and_server_urls(self):
        order = self.create()
        real = REAL_CLIENT.__new__(REAL_CLIENT)
        real.mode, real.secret_key = 'test', 'xnd_development_fixture'
        captured = {}
        real.request = lambda method, path, payload=None, idempotency_key=None: captured.update(method=method, path=path, payload=payload, key=idempotency_key) or {}
        real.create_invoice(order, 'Maison Pass (30 days)', 'http://127.0.0.1:8008/vault/', 'http://127.0.0.1:8008/vault/')
        self.assertEqual(captured['payload']['amount'], 12)
        self.assertEqual(captured['payload']['currency'], 'SGD')
        self.assertEqual(captured['payload']['external_id'], str(order.id))
        self.assertEqual(captured['key'], 'maison-order-' + str(order.id))

    def test_unknown_creation_outcome_never_repeats_the_post(self):
        order = self.create(); job = self.job(order)
        self.fake.create_invoice.side_effect = DomainError('provider_outcome_unknown', 'Unknown', 503)
        self.assertEqual(code(xendit_checkout.prepare_invoice, job), 'provider_outcome_unknown')
        self.fake.create_invoice.reset_mock()
        job.refresh_from_db()
        self.assertTrue(job.payload['provider_create_attempted'])
        self.fake.find_invoice.return_value = None
        self.assertEqual(code(xendit_checkout.prepare_invoice, job), 'awaiting_resolution')
        self.fake.find_invoice.return_value = fixture('invoice-pending.json', order)
        xendit_checkout.prepare_invoice(job)
        self.fake.create_invoice.assert_not_called()
        order.refresh_from_db()
        self.assertEqual(order.provider_order_id, INVOICE)

    def test_provider_invoice_that_does_not_match_the_order_is_refused(self):
        for change in ({'amount': 1}, {'currency': 'USD'}, {'external_id': str(uuid.uuid4())}, {'id': 'x'}):
            order = self.create(); job = self.job(order)
            self.fake.create_invoice.return_value = {**fixture('invoice-pending.json', order), **change}
            self.assertIn(code(xendit_checkout.prepare_invoice, job), ('provider_identity_mismatch', 'invalid_provider_identity'), change)
            order.refresh_from_db()
            self.assertIsNone(order.provider_order_id)

    def test_double_post_with_one_operation_id_is_one_order(self):
        operation = uuid.uuid4()
        first = checkout.create_order(self.user, self.data(), operation, 'SG')
        second = checkout.create_order(self.user, self.data(), operation, 'SG')
        self.assertEqual(first[1]['order_id'], second[1]['order_id'])
        self.assertEqual(Order.objects.filter(user=self.user).count(), 1)
        self.assertEqual(OutboxJob.objects.filter(kind='checkout_reconcile').count(), 1)
        self.assertEqual(code(checkout.create_order, self.user, {**self.data(), 'return_path': '/other/'}, operation, 'SG'), 'idempotency_key_reused')

    def test_checkout_data_is_only_the_fixed_hosted_host(self):
        order = self.ready()
        self.assertTrue(services.order_data(order)['checkout']['checkout_url'].startswith('https://checkout.xendit.co/web/'))
        other = self.create()
        Order.objects.filter(pk=other.pk).update(provider_order_id='../../evil', status='created')
        other.refresh_from_db()
        self.assertIsNone(services.checkout_data(other))

    def test_live_mode_is_refused_until_the_market_invoice_policy_exists(self):
        with override_settings(XENDIT_MODE='live', XENDIT_SECRET_KEY='xnd_production_fixture', XENDIT_LIVE_APPROVED=True):
            self.assertEqual(code(checkout.eligible, self.user, self.offer, 'SG'), 'provider_not_enabled')

    def test_xendit_live_verifier_is_never_applied(self):
        order = self.ready()
        facts = services.CaptureFacts('xendit', 'p1', INVOICE, order.total_minor, 'SGD', 'a' * 64, 'xendit_api_live')
        self.assertEqual(code(services.apply_capture, order.id, facts), 'provider_not_enabled')
        self.assertFalse(Payment.objects.exists())


class GatingTests(Base):
    def test_market_comes_only_from_declared_residence_and_edge(self):
        self.assertEqual(resolve_market(self.user, 'SG').provider, 'xendit')
        self.assertIsNone(resolve_market(self.user, 'TH'))
        with override_settings(MAISON_PAID_MARKETS=('IN', 'US', 'GB'), XENDIT_ENABLED=False):
            self.assertIsNone(resolve_market(self.user, 'SG'))
        with override_settings(MAISON_SERVICE_TERRITORIES=('IN',)):
            self.assertIsNone(resolve_market(self.user, 'SG'))

    def test_mismatched_edge_or_other_market_offer_is_region_unavailable(self):
        self.assertEqual(code(checkout.create_order, self.user, self.data(), uuid.uuid4(), 'TH'), 'region_unavailable')
        other = xendit_pass.ensure_market_offer(self.staff, 'PH'); xendit_pass.activate_market_offer(self.staff, 'PH')
        self.assertEqual(code(checkout.create_order, self.user, self.data(other), uuid.uuid4(), 'SG'), 'region_unavailable')
        outsider = get_user_model().objects.create_user('nores@example.test', 'Local-Payment-Test-Strong47', is_verified=True)
        self.assertEqual(code(checkout.create_order, outsider, self.data(), uuid.uuid4(), 'SG'), 'region_unavailable')

    @override_settings(LOCAL=False, ORIGIN_SHARED_SECRET='o' * 32)
    def test_client_supplied_country_currency_price_and_market_are_ignored_or_refused(self):
        self.client.defaults.update(HTTP_X_MAISON_ORIGIN='o' * 32, HTTP_X_MAISON_COUNTRY='SG', HTTP_CF_CONNECTING_IP='203.0.113.7')
        token = self.client.get('/api/v1/session').json()['csrf_token']
        login = self.client.post('/api/v1/auth/login', json.dumps({'email': self.user.email, 'password': 'Local-Payment-Test-Strong47',
            'password_purpose_consent': True, 'password_purpose_version': 'password-account-v1'}), content_type='application/json', HTTP_X_CSRFTOKEN=token)
        self.assertEqual(login.status_code, 200, login.content)
        self.client.defaults['HTTP_X_CSRFTOKEN'] = self.client.get('/api/v1/session').json()['csrf_token']
        control = self.client.post('/api/v1/commerce/orders', json.dumps(self.data()), content_type='application/json',
                                   HTTP_IDEMPOTENCY_KEY=str(uuid.uuid4()), HTTP_X_MAISON_COUNTRY='SG', HTTP_X_MAISON_ORIGIN='o' * 32)
        self.assertEqual(control.status_code, 202, control.content)
        for extra in ({'country': 'TH'}, {'currency': 'USD'}, {'price_minor': 1}, {'market': 'PH'}, {'amount': {'amount_minor': 1, 'currency': 'SGD'}}):
            response = self.client.post('/api/v1/commerce/orders', json.dumps({**self.data(), **extra}), content_type='application/json',
                                        HTTP_IDEMPOTENCY_KEY=str(uuid.uuid4()), HTTP_X_MAISON_COUNTRY='SG', HTTP_X_MAISON_ORIGIN='o' * 32)
            self.assertGreaterEqual(response.status_code, 400, extra)
        self.assertEqual(Order.objects.count(), 1)  # only the control order exists
        edge = self.client.post('/api/v1/commerce/orders', json.dumps(self.data()), content_type='application/json', HTTP_IDEMPOTENCY_KEY=str(uuid.uuid4()),
                                HTTP_X_MAISON_COUNTRY='TH')
        self.assertEqual((edge.status_code, edge.json()['code']), (403, 'region_unavailable'))

    def test_residence_change_after_order_creation_is_refused(self):
        order = self.create()
        from accounts.models import BillingResidence
        BillingResidence.objects.filter(user=self.user).update(country='TH', edge_country='TH')
        self.fake.create_invoice.return_value = fixture('invoice-pending.json', order)
        self.assertEqual(code(xendit_checkout.prepare_invoice, self.job(order)), 'region_unavailable')
        self.fake.create_invoice.assert_not_called()

    def test_unverified_inactive_or_unresolved_member_is_refused_at_order_and_worker_time(self):
        stranger = get_user_model().objects.create_user('unverified@example.test', 'Local-Payment-Test-Strong47', is_verified=False)
        declare_residence(stranger, 'SG')
        self.assertEqual(code(checkout.create_order, stranger, self.data(), uuid.uuid4(), 'SG'), 'verification_required')
        order = self.create()
        get_user_model().objects.filter(pk=self.user.pk).update(is_verified=False)
        self.assertIn(code(xendit_checkout.prepare_invoice, self.job(order)), ('verification_required',))
        get_user_model().objects.filter(pk=self.user.pk).update(is_verified=True, is_active=False)
        self.assertIn(code(xendit_checkout.prepare_invoice, self.job(order)), ('verification_required',))
        self.fake.create_invoice.assert_not_called()

    def test_free_access_blocks_new_purchases(self):
        with override_settings(FREE_ACCESS_ENABLED=True):
            self.assertEqual(code(checkout.create_order, self.user, self.data(), uuid.uuid4(), 'SG'), 'free_access_enabled')

    def test_inactive_unapproved_or_wrong_mode_offer_is_unavailable(self):
        Offer.objects.filter(pk=self.offer.pk).update(active=False)
        self.assertEqual(code(checkout.create_order, self.user, self.data(), uuid.uuid4(), 'SG'), 'offer_unavailable')
        Offer.objects.filter(pk=self.offer.pk).update(active=True, test_only=False)
        self.assertEqual(code(checkout.create_order, self.user, self.data(), uuid.uuid4(), 'SG'), 'offer_unavailable')


class WebhookTests(Base):
    def setUp(self):
        super().setUp()
        self.order = self.ready()
        self.body = fixture('webhook-invoice-paid.json', self.order)

    def test_authentication_before_parsing(self):
        self.assertEqual(self.webhook(self.body, token=None).status_code, 400)
        self.assertEqual(self.webhook(self.body, token='').status_code, 400)
        self.assertEqual(self.webhook(self.body, token='wrong-token-value').status_code, 400)
        self.assertEqual(self.webhook(self.body, token=TOKEN + 'x').status_code, 400)
        self.assertEqual(self.webhook(b'not json', token='bad').status_code, 400)
        self.assertEqual(self.webhook(b'not json').status_code, 400)
        self.assertFalse(PaymentEvent.objects.exists())

    def test_rotated_token_and_both_tokens_accepted(self):
        self.assertEqual(self.webhook(self.body, token=PREVIOUS).status_code, 200)
        with override_settings(XENDIT_CALLBACK_TOKENS=(TOKEN,)):
            self.assertEqual(self.webhook({**self.body, 'status': 'EXPIRED'}, token=PREVIOUS).status_code, 400)

    def test_token_is_compared_in_constant_time(self):
        with patch('billing.xendit.hmac.compare_digest', wraps=__import__('hmac').compare_digest) as compare:
            self.webhook(self.body)
        self.assertGreaterEqual(compare.call_count, 2)  # every configured token, no early exit

    def test_oversize_body_and_disabled_provider(self):
        self.assertEqual(self.webhook(b'{"id":"' + b'a' * 70000 + b'"}').status_code, 400)
        with override_settings(XENDIT_ENABLED=False):
            self.assertEqual(self.webhook(self.body).status_code, 503)

    def test_receipt_queues_reconciliation_and_grants_nothing(self):
        response = self.webhook(self.body)
        self.assertEqual((response.status_code, response.json()), (200, {'received': True, 'duplicate': False}))
        job = OutboxJob.objects.get(kind='payment_event_reconcile')
        self.assertEqual((job.status, job.payload['provider'], job.payload['resource_id']), ('pending', 'xendit', INVOICE))
        self.assertNotIn('payment_id', json.dumps(job.payload))
        self.assertFalse(Payment.objects.exists() or Entitlement.objects.exists())
        self.order.refresh_from_db()
        self.assertEqual((self.order.status, self.order.fulfillment_status), ('created', 'pending'))

    def test_replay_is_a_noop_and_changed_content_is_refused(self):
        self.assertEqual(self.webhook(self.body, webhook_id='evt-1').status_code, 200)
        again = self.webhook({**self.body, 'paid_at': '2026-12-04T11:00:00.000Z'}, webhook_id='evt-1')
        self.assertEqual((again.status_code, again.json()['duplicate']), (200, True))
        self.assertEqual(self.webhook({**self.body, 'amount': 1}, webhook_id='evt-1').status_code, 409)
        self.assertEqual(PaymentEvent.objects.count(), 1)
        self.assertEqual(OutboxJob.objects.filter(kind='payment_event_reconcile').count(), 1)

    def test_unsupported_status_and_malformed_events_have_no_effect(self):
        self.assertEqual(self.webhook({**self.body, 'status': 'PENDING'}).status_code, 200)
        job = OutboxJob.objects.get(kind='payment_event_reconcile')
        self.assertEqual((job.status, job.error_code), ('blocked', 'event_not_supported'))
        for bad in ({'status': 'PAID'}, {'id': 'x', 'status': 'PAID'}, {'id': INVOICE}, []):
            self.assertEqual(self.webhook(bad).status_code, 400)

    def test_worker_re_reads_the_invoice_and_grants_once(self):
        self.webhook(self.body)
        job = OutboxJob.objects.get(kind='payment_event_reconcile')
        self.paid(self.order)
        checkout.process_payment_event(job)
        checkout.process_payment_event(job)
        self.fake.fetch_invoice.assert_called_with(INVOICE)
        payment = Payment.objects.get()
        self.assertEqual((payment.provider, payment.verification_source, payment.amount_minor, payment.currency), ('xendit', 'xendit_api_test', 1200, 'SGD'))
        self.assertEqual(Entitlement.objects.filter(order=self.order).count(), 1)
        self.order.refresh_from_db()
        self.assertEqual((self.order.status, self.order.fulfillment_status), ('paid', 'granted'))
        self.assertEqual(PaymentEvent.objects.get().status, 'applied')

    def test_a_paid_webhook_for_an_unpaid_invoice_grants_nothing(self):
        self.webhook(self.body)
        job = OutboxJob.objects.get(kind='payment_event_reconcile')
        self.fake.fetch_invoice.return_value = fixture('invoice-pending.json', self.order)
        self.assertEqual(code(checkout.process_payment_event, job), 'payment_pending')
        self.assertFalse(Payment.objects.exists() or Entitlement.objects.exists())

    def test_invoice_of_another_order_or_changed_amount_does_not_grant(self):
        self.webhook(self.body)
        job = OutboxJob.objects.get(kind='payment_event_reconcile')
        self.fake.fetch_invoice.return_value = {**fixture('invoice-paid.json', self.order), 'external_id': str(uuid.uuid4())}
        self.assertEqual(code(checkout.process_payment_event, job), 'payment_identity_mismatch')
        self.fake.fetch_invoice.return_value = {**fixture('invoice-paid.json', self.order), 'amount': 1}
        checkout.process_payment_event(job)
        self.assertFalse(Entitlement.objects.exists())
        self.order.refresh_from_db()
        self.assertEqual(self.order.fulfillment_status, 'review')

    def test_out_of_order_expired_event_does_not_undo_a_paid_order(self):
        self.webhook(self.body)
        paid_job = OutboxJob.objects.get(kind='payment_event_reconcile')
        self.paid(self.order)
        checkout.process_payment_event(paid_job)
        self.webhook({**self.body, 'status': 'EXPIRED'})
        expired_job = OutboxJob.objects.filter(kind='payment_event_reconcile').exclude(pk=paid_job.pk).get()
        checkout.process_payment_event(expired_job)
        self.assertEqual(Payment.objects.count(), 1)
        self.assertEqual(Entitlement.objects.filter(revoked_at=None).count(), 1)

    def test_expired_invoice_expires_an_unpaid_order(self):
        self.webhook({**self.body, 'status': 'EXPIRED'})
        job = OutboxJob.objects.get(kind='payment_event_reconcile')
        self.fake.fetch_invoice.return_value = fixture('invoice-expired.json', self.order)
        self.assertEqual(checkout.process_payment_event(job)['status'], 'expired')
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, 'expired')

    def test_late_payment_after_expiry_never_grants_access(self):
        Order.objects.filter(pk=self.order.pk).update(status='expired', expires_at=timezone.now() - timezone.timedelta(minutes=1))
        self.paid(self.order)
        xendit_checkout.reconcile_order(Order.objects.get(pk=self.order.pk))
        self.assertFalse(Entitlement.objects.exists())
        self.assertEqual(Order.objects.get(pk=self.order.pk).fulfillment_status, 'refund_pending')

    def test_browser_return_only_queues_a_poll(self):
        token = self.client.get('/api/v1/session').json()['csrf_token']
        self.client.post('/api/v1/auth/login', json.dumps({'email': self.user.email, 'password': 'Local-Payment-Test-Strong47',
            'password_purpose_consent': True, 'password_purpose_version': 'password-account-v1'}), content_type='application/json', HTTP_X_CSRFTOKEN=token)
        self.client.defaults['HTTP_X_CSRFTOKEN'] = self.client.get('/api/v1/session').json()['csrf_token']
        self.paid(self.order)
        response = self.client.post(f'/api/v1/commerce/orders/{self.order.id}/verify', b'', content_type='application/json')
        self.assertEqual(response.status_code, 200, response.content)
        self.fake.fetch_invoice.assert_not_called()
        self.assertEqual(response.json()['fulfillment_status'], 'pending')
        validate_schema(response.json(), 'Order')
        self.assertFalse(Entitlement.objects.exists())
        job = OutboxJob.objects.get(dedupe_key=f'xendit-verify:{self.order.id}')
        checkout.process_order_reconcile(job)
        self.assertEqual(Entitlement.objects.filter(order=self.order).count(), 1)

    def test_receipt_and_invoice_carry_the_configured_tax(self):
        self.paid(self.order)
        xendit_checkout.reconcile_payment(self.order)
        invoice = Invoice.objects.get(order=self.order)
        self.assertEqual((invoice.amount_minor, invoice.currency), (1200, 'SGD'))
        self.assertEqual(invoice.line_snapshot['tax'], {'mode': 'inclusive', 'rate_bps': 900, 'net_minor': 1101, 'tax_minor': 99})
        self.assertTrue(invoice.number.startswith('SANDBOX-'))
        self.assertEqual(Payment.objects.get().amount_minor, invoice.amount_minor)
        self.assertIsNone(Payment.objects.get().tax_minor)


class MarketTests(Base):
    """Every Xendit market end to end, each in its own currency."""
    def test_each_market_pays_and_refunds_in_its_currency(self):
        for market, (currency, price, rate) in CASES.items():
            self.market = market
            user = self.member(f'{market.lower()}-pay@example.test', market)
            offer = xendit_pass.ensure_market_offer(self.staff, market); xendit_pass.activate_market_offer(self.staff, market)
            _, body = checkout.create_order(user, self.data(offer), uuid.uuid4(), market)
            order = Order.objects.get(pk=body['order_id'])
            invoice_id = f'inv{market}' + '0' * 18
            self.fake.create_invoice.return_value = fixture('invoice-pending.json', order, market=market, invoice_id=invoice_id)
            xendit_checkout.prepare_invoice(self.job(order))
            order.refresh_from_db()
            self.fake.fetch_invoice.return_value = fixture('invoice-paid.json', order, market=market, invoice_id=invoice_id)
            xendit_checkout.reconcile_payment(order)
            payment = Payment.objects.get(order=order)
            self.assertEqual((payment.amount_minor, payment.currency), (price, currency))
            self.assertEqual(Entitlement.objects.filter(order=order, revoked_at=None).count(), 1)
            proposal = services.request_refund(user, order.id, uuid.uuid4())[1]
            services.approve_refund(self.staff, proposal['refund_id'], price, proposal['version'], uuid.uuid4())
            refund = Refund.objects.get(pk=proposal['refund_id'])
            job = OutboxJob.objects.get(kind='refund_reconcile', payload__refund_id=str(refund.id))
            self.fake.create_refund.return_value = fixture('refund-succeeded.json', order, refund, market, invoice_id=invoice_id)
            from .refunds import process_refund_job
            process_refund_job(job)
            process_refund_job(job)
            self.fake.create_refund.assert_called_once()
            refund.refresh_from_db()
            self.assertEqual(refund.status, 'processed')
            self.assertEqual(Entitlement.objects.filter(order=order, revoked_at=None).count(), 0)
            self.fake.create_refund.reset_mock()


class RefundTests(Base):
    def granted(self):
        order = self.ready(); self.paid(order)
        xendit_checkout.reconcile_payment(order)
        proposal = services.request_refund(self.user, order.id, uuid.uuid4())[1]
        services.approve_refund(self.staff, proposal['refund_id'], order.total_minor, proposal['version'], uuid.uuid4())
        refund = Refund.objects.get(pk=proposal['refund_id'])
        return order, refund, OutboxJob.objects.get(kind='refund_reconcile', payload__refund_id=str(refund.id))

    def test_unknown_outcome_is_found_not_reposted(self):
        from .refunds import process_refund_job
        order, refund, job = self.granted()
        self.fake.create_refund.side_effect = DomainError('provider_outcome_unknown', 'Unknown', 503)
        self.assertEqual(code(process_refund_job, job), 'provider_outcome_unknown')
        self.fake.create_refund.reset_mock()
        self.fake.find_refund.return_value = None
        self.assertEqual(code(process_refund_job, job), 'awaiting_resolution')
        self.fake.find_refund.return_value = fixture('refund-succeeded.json', order, refund)
        process_refund_job(job)
        self.fake.create_refund.assert_not_called()
        self.assertEqual(Refund.objects.get(pk=refund.pk).status, 'processed')
        self.assertEqual(Entitlement.objects.filter(order=order, revoked_at=None).count(), 0)

    def test_amount_or_reference_mismatch_is_not_accepted(self):
        from .refunds import process_refund_job
        order, refund, job = self.granted()
        self.fake.create_refund.return_value = {**fixture('refund-succeeded.json', order, refund), 'amount': 1}
        self.assertEqual(code(process_refund_job, job), 'awaiting_resolution')
        self.assertEqual(Entitlement.objects.filter(order=order, revoked_at=None).count(), 1)

    def test_pending_refund_keeps_access_until_confirmed(self):
        from .refunds import process_refund_job
        order, refund, job = self.granted()
        self.fake.create_refund.return_value = {**fixture('refund-succeeded.json', order, refund), 'status': 'PENDING'}
        self.assertTrue(process_refund_job(job)['awaiting_provider_confirmation'])
        self.assertEqual(Entitlement.objects.filter(order=order, revoked_at=None).count(), 1)


class ConcurrencyTests(TransactionTestCase):
    """Real PostgreSQL threads: a webhook job and a verify poll for one paid invoice grant exactly once."""

    def test_concurrent_reconciliation_grants_once(self):
        with override_settings(**CONFIG):
            staff = get_user_model().objects.create_superuser('staff@example.test', 'Local-Staff-Test-Strong47')
            user = get_user_model().objects.create_user('c@example.test', 'Local-Payment-Test-Strong47', is_verified=True)
            declare_residence(user, 'SG')
            offer = xendit_pass.ensure_market_offer(staff, 'SG'); xendit_pass.activate_market_offer(staff, 'SG')
            _, body = checkout.create_order(user, {'offer_id': str(offer.id), 'offer_version': offer.version, 'terms_version': offer.terms_version, 'return_path': '/vault/'}, uuid.uuid4(), 'SG')
            order = Order.objects.get(pk=body['order_id'])
            Order.objects.filter(pk=order.pk).update(provider_order_id=INVOICE, status='created')
            order.refresh_from_db()
            invoice = fixture('invoice-paid.json', order)
            errors, barrier = [], threading.Barrier(4)

            def run():
                try:
                    with patch('billing.xendit.XenditClient') as client:
                        client.return_value.fetch_invoice.return_value = invoice
                        barrier.wait()
                        xendit_checkout.reconcile_payment(Order.objects.get(pk=order.pk))
                except Exception as exc:  # noqa: BLE001
                    errors.append(exc)
                finally:
                    connection.close()

            threads = [threading.Thread(target=run) for _ in range(4)]
            [t.start() for t in threads]; [t.join() for t in threads]
            self.assertEqual(errors, [])
            self.assertEqual(Payment.objects.filter(order=order).count(), 1)
            self.assertEqual(Entitlement.objects.filter(order=order).count(), 1)
            self.assertEqual(Invoice.objects.filter(order=order).count(), 1)
