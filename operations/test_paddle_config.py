"""Paddle startup rules and CSP hosts (spec 4.1, 7). No network."""
import os
import subprocess
import sys

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase, override_settings

from billing.markets import PADDLE_PASS_CODES, PADDLE_PRICE_ID
from config.payments import PRICE_ID, validate_paddle, validate_qualifiers
from operations.middleware import content_security_policy

CODES = ['pass-us-month', 'pass-us-year', 'pass-gb-month', 'pass-gb-year']
PRICES = {code: 'pri_' + (code.replace('-', '') + '0' * 26)[:26] for code in CODES}


def good(**changes):
    values = dict(enabled=True, env='sandbox', api_key='pdl_sdbx_apikey_fixture', client_token='test_fixturetoken',
                  secrets=('fixture-webhook-secret',), price_ids=dict(PRICES), live_approved=False, required_codes=CODES)
    values.update(changes)
    return values


class PaddleStartupTests(SimpleTestCase):
    def test_complete_sandbox_configuration_is_accepted(self):
        validate_paddle(**good())
        validate_paddle(**good(enabled=False, api_key='', client_token='', secrets=(), price_ids={}))

    def test_enabled_without_secret_refuses_startup(self):
        for secrets in [(), ('',), ('a', 'b', 'c')]:
            with self.subTest(secrets=secrets), self.assertRaises(ImproperlyConfigured):
                validate_paddle(**good(secrets=secrets))
        with self.assertRaises(ImproperlyConfigured):
            validate_paddle(**good(api_key=''))

    def test_client_token_must_match_env(self):
        with self.assertRaises(ImproperlyConfigured):
            validate_paddle(**good(client_token='live_x'))
        with self.assertRaises(ImproperlyConfigured):
            validate_paddle(**good(env='live', live_approved=True, client_token='test_x'))
        with self.assertRaises(ImproperlyConfigured):
            validate_paddle(**good(client_token='test_'))
        validate_paddle(**good(env='live', live_approved=True, client_token='live_x', api_key='pdl_live_apikey_fixture'))

    def test_api_key_prefix_must_match_env(self):
        # https://developer.paddle.com/api-reference/about/authentication.md: pdl_sdbx_apikey_… / pdl_live_apikey_…
        for env, key in [('sandbox', 'pdl_live_apikey_fixture'), ('sandbox', 'legacy-unprefixed-key'), ('sandbox', 'pdl_sdbx_'),
                         ('live', 'pdl_sdbx_apikey_fixture')]:
            with self.subTest(env=env, key=key), self.assertRaises(ImproperlyConfigured):
                validate_paddle(**good(env=env, live_approved=True, client_token=('live_x' if env == 'live' else 'test_x'), api_key=key))
        validate_paddle(**good(enabled=False, api_key='anything'))

    def test_live_requires_live_approved(self):
        with self.assertRaises(ImproperlyConfigured):
            validate_paddle(**good(env='live', client_token='live_x'))
        with self.assertRaises(ImproperlyConfigured):
            validate_paddle(**good(enabled=False, env='live'))

    def test_env_must_be_exactly_sandbox_or_live(self):
        # Task 2 review: billing.market_pass treats anything but 'sandbox' as live, so a typo must refuse startup.
        for env in ['Sandbox', 'sandbox ', 'production', 'test', '', 'LIVE']:
            for enabled in [True, False]:
                with self.subTest(env=env, enabled=enabled), self.assertRaises(ImproperlyConfigured):
                    validate_paddle(**good(env=env, enabled=enabled))

    def test_settings_import_refuses_a_paddle_env_typo(self):
        env = {**os.environ, 'MAISON_ENV': 'test', 'PADDLE_ENV': 'sandbx', 'DJANGO_SETTINGS_MODULE': 'config.settings'}
        result = subprocess.run([sys.executable, '-c', 'import django; django.setup()'], cwd=settings.BASE_DIR, env=env,
                                capture_output=True, text=True, timeout=60)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('PADDLE_ENV must be exactly sandbox or live', result.stderr)

    def test_missing_price_id_for_market_refuses(self):
        missing = dict(PRICES)
        del missing['pass-gb-year']
        with self.assertRaises(ImproperlyConfigured) as error:
            validate_paddle(**good(price_ids=missing))
        self.assertIn('pass-gb-year', str(error.exception))
        with self.assertRaises(ImproperlyConfigured):
            validate_paddle(**good(price_ids={**PRICES, 'pass-us-month': 'pri_UPPER'}))
        # A market outside MAISON_PAID_MARKETS needs no price id.
        validate_paddle(**good(price_ids={k: v for k, v in PRICES.items() if k.startswith('pass-us')}, required_codes=CODES[:2]))
        with self.assertRaises(ImproperlyConfigured):
            validate_paddle(**good(price_ids=['not', 'a', 'mapping']))

    def test_qualifiers_refused_with_live_mode(self):
        self.assertEqual(validate_qualifiers(' Owner@Example.TEST ,, staff@example.test', 'sandbox', 'test'),
                         frozenset({'owner@example.test', 'staff@example.test'}))
        self.assertEqual(validate_qualifiers('', 'live', 'live'), frozenset())
        for paddle_env, razorpay_mode in [('live', 'test'), ('sandbox', 'live')]:
            with self.subTest(paddle_env=paddle_env, razorpay_mode=razorpay_mode), self.assertRaises(ImproperlyConfigured):
                validate_qualifiers('owner@example.test', paddle_env, razorpay_mode)
        with self.assertRaises(ImproperlyConfigured):
            validate_qualifiers('not-an-email', 'sandbox', 'test')

    def test_defaults_are_off_and_shared_tables_agree(self):
        self.assertFalse(settings.PADDLE_ENABLED)
        self.assertEqual(settings.PADDLE_ENV, 'sandbox')
        self.assertIsInstance(settings.MAISON_SANDBOX_QUALIFIERS, frozenset)
        self.assertEqual(PRICE_ID, PADDLE_PRICE_ID)
        from billing.market_pass import SPECS
        grouped = {}
        for code, spec in SPECS.items():
            grouped.setdefault(spec['market'], []).append(code)
        self.assertEqual({market: tuple(codes) for market, codes in grouped.items()}, PADDLE_PASS_CODES)


class PaddleCspTests(SimpleTestCase):
    HOSTS = ['https://cdn.paddle.com', 'https://sandbox-buy.paddle.com', 'https://buy.paddle.com',
             'https://sandbox-api.paddle.com', 'https://api.paddle.com']

    @staticmethod
    def directives():
        return {part.split(' ')[0]: part.split(' ')[1:] for part in content_security_policy().split('; ')}

    def test_csp_adds_paddle_hosts_only_when_enabled(self):
        with override_settings(PADDLE_ENABLED=True, PADDLE_ENV='sandbox', RAZORPAY_ENABLED=False):
            policy = self.directives()
        self.assertIn('https://cdn.paddle.com', policy['script-src'])
        self.assertEqual(policy['frame-src'], ['https://sandbox-buy.paddle.com'])
        self.assertIn('https://sandbox-api.paddle.com', policy['connect-src'])
        self.assertNotIn('https://api.paddle.com', policy['connect-src'])
        with override_settings(PADDLE_ENABLED=True, PADDLE_ENV='live', RAZORPAY_ENABLED=True):
            policy = self.directives()
        self.assertIn('https://buy.paddle.com', policy['frame-src'])
        self.assertIn('https://checkout.razorpay.com', policy['frame-src'])
        self.assertIn('https://api.paddle.com', policy['connect-src'])
        self.assertNotIn('https://sandbox-buy.paddle.com', policy['frame-src'])
        with override_settings(PADDLE_ENABLED=False, PADDLE_ENV='sandbox'):
            text = content_security_policy()
        for host in self.HOSTS:
            self.assertNotIn(host, text)
        self.assertIn("frame-src 'none'", text)
