"""Paddle Billing server adapter (spec 4.1, 4.2): merchant of record for US/GB only. No SDK, no automatic retry.

Every method validates the ids it sends with `provider_id`, calls the shared bounded HTTPS exchange
(`billing.provider_http`) and returns Paddle's `data` member. Callers call the client through this module
(`from . import paddle` then `paddle.PaddleClient()`), so tests patch `billing.paddle.PaddleClient` (plan Global
Constraints, preflight F21).

Facts not verified against developer.paddle.com from this session (spec 12) are marked "unverified" below; Task 8's
sandbox run confirms or corrects them.
"""
import re
from urllib.parse import urlencode

from django.conf import settings

from config.payments import CLIENT_TOKEN_PREFIX
from core.api import DomainError
from . import provider_http

API_HOSTS = {'sandbox': 'sandbox-api.paddle.com', 'live': 'api.paddle.com'}
# Paddle API version header (search-confirmed; unverified against the docs from this session).
API_VERSION = '1'


def enabled() -> bool:
    return bool(getattr(settings, 'PADDLE_ENABLED', False))


def configuration() -> tuple[str, str, str]:
    """(env, api_key, client_token) or `provider_not_enabled` (503) for any missing or mismatched piece."""
    env = getattr(settings, 'PADDLE_ENV', 'sandbox')
    api_key = getattr(settings, 'PADDLE_API_KEY', '')
    client_token = getattr(settings, 'PADDLE_CLIENT_TOKEN', '')
    if (not enabled() or env not in API_HOSTS or not isinstance(api_key, str) or not api_key
            or not isinstance(client_token, str) or not client_token.startswith(CLIENT_TOKEN_PREFIX[env])
            or len(client_token) <= len(CLIENT_TOKEN_PREFIX[env])):
        raise DomainError('provider_not_enabled', 'Paddle configuration is incomplete.', 503)
    if env == 'live' and not getattr(settings, 'PADDLE_LIVE_APPROVED', False):
        raise DomainError('provider_not_enabled', 'Live Paddle activation is not approved.', 503)
    return env, api_key, client_token


def provider_id(value, prefix) -> str:
    """A Paddle id `<prefix>_` + 26 lowercase letters/digits (provisional shape, preflight F7), else 422."""
    if not isinstance(value, str) or not re.fullmatch(re.escape(prefix) + r'_[a-z0-9]{26}', value):
        raise DomainError('invalid_provider_identity', 'Provider identity is invalid.', 422)
    return value


def _invalid():
    return DomainError('provider_response_invalid', 'Paddle response is invalid.', 503)


class PaddleClient:
    def __init__(self):
        self.env, self.api_key, self.client_token = configuration()
        self.host = API_HOSTS[self.env]

    def request(self, method, path, payload=None):
        """Paddle's `data` member (an object, or a list for list endpoints)."""
        headers = {'Authorization': 'Bearer ' + self.api_key, 'Paddle-Version': API_VERSION,
                   'Accept': 'application/json', 'Content-Type': 'application/json'}
        body = provider_http.request_json(self.host, method, path, payload, headers)
        data = body.get('data')
        if not isinstance(data, (dict, list)):
            raise _invalid()
        return data

    def _object(self, method, path, payload=None) -> dict:
        data = self.request(method, path, payload)
        if not isinstance(data, dict):
            raise _invalid()
        return data

    def _list(self, path) -> list:
        data = self.request('GET', path)
        if not isinstance(data, list) or any(not isinstance(row, dict) for row in data):
            raise _invalid()
        return data

    def get_price(self, price_id) -> dict:
        return self._object('GET', '/prices/' + provider_id(price_id, 'pri'))

    def list_customers(self, email) -> list:
        if not isinstance(email, str) or '@' not in email or len(email) > 254:
            raise DomainError('invalid_provider_request', 'Invalid provider operation.', 422)
        return self._list('/customers?' + urlencode({'email': email}))

    def create_customer(self, email) -> dict:
        if not isinstance(email, str) or '@' not in email or len(email) > 254:
            raise DomainError('invalid_provider_request', 'Invalid provider operation.', 422)
        return self._object('POST', '/customers', {'email': email})

    def create_transaction(self, order, customer_id, price_id) -> dict:
        return self._object('POST', '/transactions', {
            'items': [{'price_id': provider_id(price_id, 'pri'), 'quantity': 1}],
            'customer_id': provider_id(customer_id, 'ctm'),
            'collection_mode': 'automatic',
            'custom_data': {'maison_order_id': str(order.id), 'maison_user': str(order.user.public_id)},
        })

    def get_transaction(self, transaction_id) -> dict:
        return self._object('GET', '/transactions/' + provider_id(transaction_id, 'txn'))

    def get_subscription(self, subscription_id) -> dict:
        return self._object('GET', '/subscriptions/' + provider_id(subscription_id, 'sub'))

    def cancel_subscription(self, subscription_id) -> dict:
        # Period-end cancellation (D9, C4): Paddle records a scheduled_change; refused within 30 minutes of the next
        # billing date (search-confirmed).
        return self._object('POST', '/subscriptions/' + provider_id(subscription_id, 'sub') + '/cancel',
                            {'effective_from': 'next_billing_period'})

    def create_portal_session(self, customer_id, subscription_ids=()) -> dict:
        # Endpoint and response shape (`urls.general.overview`) unverified (spec 12).
        return self._object('POST', '/customers/' + provider_id(customer_id, 'ctm') + '/portal-sessions',
                            {'subscription_ids': [provider_id(value, 'sub') for value in subscription_ids]})

    def create_refund(self, transaction_id, refund) -> dict:
        """A full refund adjustment (C12). `reason` names the Maison refund only: the member's text is not sent."""
        if refund.amount_minor is None or refund.amount_minor != refund.payment.amount_minor:
            raise DomainError('refund_amount_not_full', 'Paddle refunds are full refunds only.', 409)
        return self._object('POST', '/adjustments', {
            'action': 'refund', 'type': 'full', 'transaction_id': provider_id(transaction_id, 'txn'),
            'reason': f'Maison refund {refund.id}',
        })

    def list_adjustments(self, transaction_id) -> list:
        return self._list('/adjustments?' + urlencode({'transaction_id': provider_id(transaction_id, 'txn')}))

    def get_adjustment(self, adjustment_id) -> dict:
        # Read through the list endpoint's id filter (no single-adjustment GET is assumed; unverified, spec 12).
        rows = self._list('/adjustments?' + urlencode({'id': provider_id(adjustment_id, 'adj')}))
        found = [row for row in rows if row.get('id') == adjustment_id]
        if len(found) != 1:
            raise DomainError('provider_identity_ambiguous' if found else 'provider_response_invalid',
                              'Paddle adjustment could not be read exactly once.', 409 if found else 503)
        return found[0]
