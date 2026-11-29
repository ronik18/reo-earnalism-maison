"""Paddle adapter over a patched transport (spec 4.1, 4.2). Never contacts Paddle."""
import json
import socket
import uuid
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from django.test import SimpleTestCase, override_settings

from core.api import DomainError
from . import paddle
from .paddle import API_HOSTS, PaddleClient, configuration, provider_id

FIXTURES = Path(__file__).resolve().parent / 'fixtures' / 'paddle'
SUB = 'sub_01h04vsc0qhwtsbsxh3422wjs4'
TXN = 'txn_01fixtureusfirst0000000000'
SANDBOX = dict(PADDLE_ENABLED=True, PADDLE_ENV='sandbox', PADDLE_API_KEY='pdl_sdbx_apikey_fixture', PADDLE_CLIENT_TOKEN='test_fixturetoken',
               PADDLE_LIVE_APPROVED=False)


def fixture(name):
    return json.loads((FIXTURES / name).read_text())


class Transport:
    """Patches `http.client.HTTPSConnection` and records what the adapter sent."""

    def __init__(self, status=200, body=None, blocks=None, getresponse_error=None):
        self.patcher = patch('http.client.HTTPSConnection')
        self.status, self.getresponse_error = status, getresponse_error
        raw = json.dumps(body if body is not None else {'data': {'id': SUB}}).encode()
        self.blocks = blocks if blocks is not None else [raw, b'']

    def __enter__(self):
        self.factory = self.patcher.start()
        connection = self.factory.return_value
        connection.sock = None
        if self.getresponse_error:
            connection.getresponse.side_effect = self.getresponse_error
        response = connection.getresponse.return_value
        response.status = self.status
        response.read.side_effect = list(self.blocks)
        self.connection = connection
        return self

    def __exit__(self, *exc):
        self.patcher.stop()

    @property
    def sent(self):
        args, kwargs = self.connection.request.call_args
        body = kwargs.get('body')
        return args[0], args[1], json.loads(body) if body else None, kwargs['headers']


@override_settings(**SANDBOX)
class PaddleClientTests(SimpleTestCase):
    def test_sandbox_host_and_bearer_header(self):
        with Transport() as transport:
            self.assertEqual(PaddleClient().get_subscription(SUB), {'id': SUB})
        self.assertEqual(transport.factory.call_args.args[0], 'sandbox-api.paddle.com')
        method, path, body, headers = transport.sent
        self.assertEqual((method, path, body), ('GET', '/subscriptions/' + SUB, None))
        self.assertEqual(headers['Authorization'], 'Bearer pdl_sdbx_apikey_fixture')
        self.assertEqual(headers['Paddle-Version'], '1')
        with self.settings(PADDLE_ENV='live', PADDLE_API_KEY='pdl_live_apikey_fixture', PADDLE_CLIENT_TOKEN='live_fixturetoken',
                           PADDLE_LIVE_APPROVED=True), Transport() as transport:
            PaddleClient().get_subscription(SUB)
        self.assertEqual(transport.factory.call_args.args[0], API_HOSTS['live'])

    def test_configuration_fails_closed(self):
        self.assertEqual(configuration(), ('sandbox', 'pdl_sdbx_apikey_fixture', 'test_fixturetoken'))
        for changes in [dict(PADDLE_ENABLED=False), dict(PADDLE_API_KEY=''), dict(PADDLE_CLIENT_TOKEN='live_fixturetoken'),
                        dict(PADDLE_ENV='Sandbox'), dict(PADDLE_ENV='live', PADDLE_API_KEY='pdl_live_apikey_fixture', PADDLE_CLIENT_TOKEN='live_fixturetoken'),
                        dict(PADDLE_API_KEY='pdl_live_apikey_fixture'), dict(PADDLE_API_KEY='legacy-unprefixed-key')]:
            with self.subTest(changes=changes), self.settings(**changes), self.assertRaises(DomainError) as error:
                configuration()
            self.assertEqual((error.exception.code, error.exception.status), ('provider_not_enabled', 503))

    def test_non_2xx_is_request_failed_with_status(self):
        for status, public in [(400, 422), (404, 422), (429, 503), (500, 503)]:
            with self.subTest(status=status), Transport(status=status, body={'error': {'detail': 'private-provider-body'}}), \
                    self.assertRaises(DomainError) as error:
                PaddleClient().get_transaction(TXN)
            self.assertEqual(error.exception.code, 'provider_request_failed')
            self.assertEqual(error.exception.status, public)
            self.assertEqual(error.exception.provider_http_status, status)
            self.assertNotIn('private-provider-body', str(error.exception))
            self.assertIsNone(error.exception.provider_error_code)

    def test_failed_request_carries_paddle_error_code(self):
        locked = {'error': {'type': 'request_error', 'code': 'subscription_locked_renewal',
                            'detail': 'Unable to update subscription within 30 minutes of renewal'}}
        with Transport(status=400, body=locked), self.assertRaises(DomainError) as error:
            PaddleClient().cancel_subscription(SUB)
        self.assertEqual((error.exception.code, error.exception.provider_http_status, error.exception.provider_error_code),
                         ('provider_request_failed', 400, 'subscription_locked_renewal'))
        self.assertNotIn('30 minutes', str(error.exception))
        for body in [{'error': {'code': 'x' * 65}}, {'error': {'code': 'has space'}}, {'error': 'flat'}]:
            with self.subTest(body=body), Transport(status=400, body=body), self.assertRaises(DomainError) as error:
                PaddleClient().cancel_subscription(SUB)
            self.assertIsNone(error.exception.provider_error_code)
        with Transport(status=500, blocks=[b'<html>', b'']), self.assertRaises(DomainError) as error:
            PaddleClient().cancel_subscription(SUB)
        self.assertIsNone(error.exception.provider_error_code)

    def test_timeout_is_outcome_unknown(self):
        for failure in [socket.timeout('fixture'), TimeoutError(), ConnectionResetError()]:
            with self.subTest(failure=type(failure).__name__), Transport(getresponse_error=failure), self.assertRaises(DomainError) as error:
                PaddleClient().cancel_subscription(SUB)
            self.assertEqual((error.exception.code, error.exception.status), ('provider_outcome_unknown', 503))
        with Transport(), patch('billing.provider_http.time.monotonic', side_effect=[0, 0, 9]), self.assertRaises(DomainError) as error:
            PaddleClient().get_subscription(SUB)
        self.assertEqual(error.exception.code, 'provider_outcome_unknown')

    def test_response_over_1mib_is_outcome_unknown(self):
        with Transport(blocks=[b' ' * 65536] * 17 + [b'']), self.assertRaises(DomainError) as error:
            PaddleClient().get_subscription(SUB)
        self.assertEqual(error.exception.code, 'provider_outcome_unknown')
        for body in [b'not json', b'[1]']:
            with self.subTest(body=body), Transport(blocks=[body, b'']), self.assertRaises(DomainError) as error:
                PaddleClient().get_subscription(SUB)
            self.assertEqual(error.exception.code, 'provider_outcome_unknown')
        with Transport(body={'meta': {}}), self.assertRaises(DomainError) as error:
            PaddleClient().get_subscription(SUB)
        self.assertEqual(error.exception.code, 'provider_response_invalid')

    def test_provider_id_pattern(self):
        self.assertEqual(provider_id(SUB, 'sub'), SUB)
        for value, prefix in [(SUB.upper(), 'sub'), ('sub_01H04vsc0qhwtsbsxh3422wjs4', 'sub'), (SUB, 'txn'), (SUB[:-1], 'sub'),
                              (SUB + 'a', 'sub'), (SUB + '/x', 'sub'), (None, 'sub'), (1, 'sub')]:
            with self.subTest(value=value, prefix=prefix), self.assertRaises(DomainError) as error:
                provider_id(value, prefix)
            self.assertEqual((error.exception.code, error.exception.status), ('invalid_provider_identity', 422))
        with Transport() as transport, self.assertRaises(DomainError):
            PaddleClient().get_subscription('sub_../../customers')
        transport.connection.request.assert_not_called()

    def test_cancel_uses_next_billing_period(self):
        with Transport(body=fixture('api-subscription-us-cancel-scheduled.json')) as transport:
            data = PaddleClient().cancel_subscription('sub_01fixtureusmonth0000000000')
        self.assertEqual(data['scheduled_change']['action'], 'cancel')
        self.assertEqual(transport.sent[:3], ('POST', '/subscriptions/sub_01fixtureusmonth0000000000/cancel', {'effective_from': 'next_billing_period'}))

    def test_refund_adjustment_body(self):
        refund = SimpleNamespace(id=uuid.UUID('00000000-0000-4000-8000-00000000f003'), amount_minor=432, reason='private member text',
                                 payment=SimpleNamespace(amount_minor=432))
        with Transport(body={'data': fixture('api-adjustment-us-refund-approved.json')['data'][0]}) as transport:
            PaddleClient().create_refund(TXN, refund)
        method, path, body, _ = transport.sent
        self.assertEqual((method, path), ('POST', '/adjustments'))
        self.assertEqual(body, {'action': 'refund', 'type': 'full', 'transaction_id': TXN, 'reason': 'Maison refund 00000000-0000-4000-8000-00000000f003'})
        self.assertNotIn('private member text', json.dumps(body))
        with Transport() as transport, self.assertRaises(DomainError) as error:
            PaddleClient().create_refund(TXN, SimpleNamespace(id=refund.id, amount_minor=100, payment=refund.payment))
        self.assertEqual(error.exception.code, 'refund_amount_not_full')
        transport.connection.request.assert_not_called()

    def test_transaction_customer_portal_and_adjustment_routes(self):
        order = SimpleNamespace(id=uuid.UUID('00000000-0000-4000-8000-00000000f001'), user=SimpleNamespace(public_id=uuid.UUID('00000000-0000-4000-8000-00000000f002')))
        price, customer = 'pri_01fixtureusmonth0000000000', 'ctm_01fixturemember00000000000'
        with Transport(body=fixture('api-transaction-us-completed.json')) as transport:
            self.assertEqual(PaddleClient().create_transaction(order, customer, price)['id'], TXN)
        self.assertEqual(transport.sent[:3], ('POST', '/transactions', {
            'items': [{'price_id': price, 'quantity': 1}], 'customer_id': customer, 'collection_mode': 'automatic',
            'custom_data': {'maison_order_id': str(order.id), 'maison_user': str(order.user.public_id)}}))
        with Transport(body=fixture('api-price-us-month.json')) as transport:
            self.assertEqual(PaddleClient().get_price(price)['tax_mode'], 'external')
        self.assertEqual(paddle.TAX_MODES, ('account_setting', 'external', 'internal', 'location'))
        self.assertEqual(paddle.REQUIRED_TAX_MODE, {'US': 'external', 'GB': 'internal'})
        self.assertEqual(fixture('api-price-gb-month.json')['data']['tax_mode'], 'internal')
        self.assertEqual(transport.sent[1], '/prices/' + price)
        with Transport(body={'data': []}) as transport:
            self.assertEqual(PaddleClient().list_customers('member+pass@example.test'), [])
        self.assertEqual(transport.sent[1], '/customers?email=member%2Bpass%40example.test&per_page=50')
        with Transport() as transport, self.assertRaises(DomainError):
            PaddleClient().list_customers('"a,b"@example.test')
        transport.connection.request.assert_not_called()
        with Transport(body={'data': {'id': customer}}) as transport:
            PaddleClient().create_customer('member@example.test')
        self.assertEqual(transport.sent[:3], ('POST', '/customers', {'email': 'member@example.test'}))
        with Transport(body=fixture('api-portal-session.json')) as transport:
            session = PaddleClient().create_portal_session(customer, ['sub_01fixtureusmonth0000000000'])
        self.assertIn('overview', session['urls']['general'])
        self.assertIn('view_subscription', session['urls']['subscriptions'][0])
        self.assertEqual(transport.sent[:3], ('POST', f'/customers/{customer}/portal-sessions', {'subscription_ids': ['sub_01fixtureusmonth0000000000']}))
        adjustment = 'adj_01fixtureusrefund000000000'
        with Transport(body=fixture('api-adjustment-us-refund-approved.json')) as transport:
            self.assertEqual(PaddleClient().get_adjustment(adjustment)['status'], 'approved')
        self.assertEqual(transport.sent[1], f'/adjustments?id={adjustment}&per_page=50')
        with Transport(body={'data': []}), self.assertRaises(DomainError):
            PaddleClient().get_adjustment(adjustment)
        with Transport(body=fixture('api-adjustment-us-refund-approved.json')) as transport:
            self.assertEqual(len(PaddleClient().list_adjustments(TXN)), 1)
        self.assertEqual(transport.sent[1], f'/adjustments?transaction_id={TXN}&per_page=50')
        with Transport(body={'data': [1]}), self.assertRaises(DomainError) as error:
            PaddleClient().list_adjustments(TXN)
        self.assertEqual(error.exception.code, 'provider_response_invalid')

    def test_list_adjustments_follows_pagination(self):
        first, second = (fixture('api-adjustment-us-refund-approved.json')['data'][0] for _ in range(2))
        second = {**second, 'id': 'adj_01fixtureusrefund000000002'}
        pages = [
            {'data': [first], 'meta': {'pagination': {'per_page': 50, 'has_more': True,
                                                      'next': f'https://sandbox-api.paddle.com/adjustments?transaction_id={TXN}&after={first["id"]}&per_page=50'}}},
            {'data': [second], 'meta': {'pagination': {'per_page': 50, 'has_more': False, 'next': None}}},
        ]
        with patch('billing.provider_http.request_json', side_effect=pages) as exchange:
            rows = PaddleClient().list_adjustments(TXN)
        self.assertEqual([row['id'] for row in rows], [first['id'], second['id']])
        self.assertEqual([c.args[2] for c in exchange.call_args_list],
                         [f'/adjustments?transaction_id={TXN}&per_page=50', f'/adjustments?transaction_id={TXN}&after={first["id"]}&per_page=50'])
        foreign = {'data': [first], 'meta': {'pagination': {'has_more': True, 'next': 'https://evil.example/adjustments'}}}
        with patch('billing.provider_http.request_json', return_value=foreign), self.assertRaises(DomainError) as error:
            PaddleClient().list_adjustments(TXN)
        self.assertEqual(error.exception.code, 'provider_response_invalid')
        endless = {'data': [first], 'meta': {'pagination': {'has_more': True, 'next': 'https://sandbox-api.paddle.com/adjustments?after=x'}}}
        with patch('billing.provider_http.request_json', return_value=endless) as exchange, self.assertRaises(DomainError) as error:
            PaddleClient().list_adjustments(TXN)
        self.assertEqual((error.exception.code, exchange.call_count), ('provider_search_incomplete', paddle.MAX_PAGES))

    def test_razorpay_uses_the_same_bounded_exchange(self):
        from .razorpay import RazorpayClient
        with self.settings(RAZORPAY_ENABLED=True, RAZORPAY_MODE='test', RAZORPAY_KEY_ID='rzp_test_fixture', RAZORPAY_KEY_SECRET='fixture',
                           MERCHANT_ENTITY_CONFIG_VERSION='fixture'), \
                patch('billing.provider_http.request_json', return_value={'id': 'pay_fixture'}) as exchange:
            RazorpayClient().fetch_payment('pay_fixture')
        self.assertEqual(exchange.call_args.args[:3], ('api.razorpay.com', 'GET', '/v1/payments/pay_fixture'))
        with self.settings(PADDLE_ENABLED=True), patch('billing.provider_http.request_json', return_value={'data': {'id': SUB}}) as exchange:
            paddle.PaddleClient().get_subscription(SUB)
        self.assertEqual(exchange.call_args.args[:3], ('sandbox-api.paddle.com', 'GET', '/subscriptions/' + SUB))


class PaddleFixtureInventoryTests(SimpleTestCase):
    """Synthetic fixtures (preflight F30): fictional ids in the provisional id shape; sandbox captures go elsewhere."""
    INVENTORY = {
        'api-adjustment-us-refund-approved.json', 'api-error-subscription-locked-renewal.json', 'api-portal-session.json', 'api-price-gb-month.json', 'api-price-us-month.json',
        'api-subscription-us-active.json', 'api-subscription-us-cancel-scheduled.json', 'api-transaction-us-completed.json',
        'event-adjustment-updated.json', 'event-subscription-canceled.json', 'event-transaction-completed.json',
        'event-unsupported-customer-updated.json',
    }

    def test_inventory_and_money_identity(self):
        self.assertEqual({p.name for p in FIXTURES.glob('*.json')}, self.INVENTORY)
        txn = fixture('api-transaction-us-completed.json')['data']
        totals = txn['details']['totals']
        self.assertEqual((totals['subtotal'], totals['tax'], totals['total'], totals['fee'], totals['earnings']), ('399', '33', '432', '55', '344'))
        self.assertEqual(int(totals['tax']) + int(totals['fee']) + int(totals['earnings']), int(totals['total']))
        for name in self.INVENTORY:
            text = (FIXTURES / name).read_text()
            self.assertIn('01fixture', text)
            self.assertNotIn('@', text.replace('fixture.member@example.test', ''))
