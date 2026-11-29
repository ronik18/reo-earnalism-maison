"""Paddle Billing server adapter (spec 4.1, 4.2): merchant of record for US/GB only. No SDK, no automatic retry.

Every method validates the ids it sends with `provider_id`, calls the shared bounded HTTPS exchange
(`billing.provider_http`) and returns Paddle's `data` member. Callers call the client through this module
(`from . import paddle` then `paddle.PaddleClient()`), so tests patch `billing.paddle.PaddleClient` (plan Global
Constraints, preflight F21).

Paddle facts below were checked against developer.paddle.com in the Task 3 review (spec 12); each carries its page.
Task 8's sandbox run still records the first real records (ids, totals identity).
"""
import re
from urllib.parse import urlencode

from django.conf import settings

from config.payments import API_KEY_PREFIX, CLIENT_TOKEN_PREFIX
from core.api import DomainError
from . import provider_http

# https://developer.paddle.com/sdks/sandbox.md
API_HOSTS = {'sandbox': 'sandbox-api.paddle.com', 'live': 'api.paddle.com'}
# Current API version; the header overrides the account default. https://developer.paddle.com/api-reference/about/versioning.md
API_VERSION = '1'
# Price tax modes: all four documented values (https://developer.paddle.com/api-reference/prices/get-price.md). The
# checkout price check (spec 4.2) accepts only `external` for US and `internal` for GB; `account_setting` and
# `location` are refused so the rule never depends on a dashboard default.
TAX_MODES = ('account_setting', 'external', 'internal', 'location')
REQUIRED_TAX_MODE = {'US': 'external', 'GB': 'internal'}
# List endpoints are paginated (meta.pagination.has_more/next); the client follows `next` up to this bound.
# https://developer.paddle.com/api-reference/adjustments/list-adjustments.md
PER_PAGE = 50
MAX_PAGES = 10


def enabled() -> bool:
    return bool(getattr(settings, 'PADDLE_ENABLED', False))


def configuration() -> tuple[str, str, str]:
    """(env, api_key, client_token) or `provider_not_enabled` (503) for any missing or mismatched piece."""
    env = getattr(settings, 'PADDLE_ENV', 'sandbox')
    api_key = getattr(settings, 'PADDLE_API_KEY', '')
    client_token = getattr(settings, 'PADDLE_CLIENT_TOKEN', '')
    if (not enabled() or env not in API_HOSTS or not isinstance(api_key, str) or not api_key.startswith(API_KEY_PREFIX[env])
            or not isinstance(client_token, str) or not client_token.startswith(CLIENT_TOKEN_PREFIX[env])
            or len(client_token) <= len(CLIENT_TOKEN_PREFIX[env])):
        raise DomainError('provider_not_enabled', 'Paddle configuration is incomplete.', 503)
    if env == 'live' and not getattr(settings, 'PADDLE_LIVE_APPROVED', False):
        raise DomainError('provider_not_enabled', 'Live Paddle activation is not approved.', 503)
    return env, api_key, client_token


def provider_id(value, prefix) -> str:
    """A Paddle id `<prefix>_` + 26 lowercase letters/digits, else 422.

    Shape documented at https://developer.paddle.com/api-reference/about/paddle-ids.md; Task 8.6 still records it on
    the first sandbox records (preflight F7)."""
    if not isinstance(value, str) or not re.fullmatch(re.escape(prefix) + r'_[a-z0-9]{26}', value):
        raise DomainError('invalid_provider_identity', 'Provider identity is invalid.', 422)
    return value


def _invalid():
    return DomainError('provider_response_invalid', 'Paddle response is invalid.', 503)


class PaddleClient:
    def __init__(self):
        self.env, self.api_key, self.client_token = configuration()
        self.host = API_HOSTS[self.env]

    def _envelope(self, method, path, payload=None) -> dict:
        headers = {'Authorization': 'Bearer ' + self.api_key, 'Paddle-Version': API_VERSION,
                   'Accept': 'application/json', 'Content-Type': 'application/json'}
        return provider_http.request_json(self.host, method, path, payload, headers)

    def request(self, method, path, payload=None):
        """Paddle's `data` member (an object, or a list for list endpoints)."""
        data = self._envelope(method, path, payload).get('data')
        if not isinstance(data, (dict, list)):
            raise _invalid()
        return data

    def _object(self, method, path, payload=None) -> dict:
        data = self.request(method, path, payload)
        if not isinstance(data, dict):
            raise _invalid()
        return data

    def _list(self, path, params) -> list:
        """Every row of a paginated list: follows `meta.pagination.next` (same host only) while `has_more`, at most
        MAX_PAGES pages; a longer result is `provider_search_incomplete`, never a silently truncated list."""
        path = path + '?' + urlencode({**params, 'per_page': PER_PAGE})
        origin = 'https://' + self.host + '/'
        rows = []
        for _ in range(MAX_PAGES):
            body = self._envelope('GET', path)
            data = body.get('data')
            if not isinstance(data, list) or any(not isinstance(row, dict) for row in data):
                raise _invalid()
            rows.extend(data)
            meta = body.get('meta')
            pagination = meta.get('pagination') if isinstance(meta, dict) else None
            if not isinstance(pagination, dict) or pagination.get('has_more') is not True:
                if isinstance(pagination, dict) and pagination.get('has_more') not in (False, None):
                    raise _invalid()
                return rows
            following = pagination.get('next')
            if not isinstance(following, str) or len(following) > 2048 or not following.startswith(origin):
                raise _invalid()
            path = following[len(origin) - 1:]
        raise DomainError('provider_search_incomplete', 'Paddle list exceeded its safe bound; reconciliation requires review.', 503)

    def get_price(self, price_id) -> dict:
        return self._object('GET', '/prices/' + provider_id(price_id, 'pri'))

    def list_customers(self, email) -> list:
        # `email` is a comma-separated filter (https://developer.paddle.com/api-reference/customers/list-customers.md):
        # a comma would widen the search to several customers.
        if not isinstance(email, str) or '@' not in email or ',' in email or len(email) > 254:
            raise DomainError('invalid_provider_request', 'Invalid provider operation.', 422)
        return self._list('/customers', {'email': email})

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
        # `include=address` returns the transaction's address entity (its `country_code`), which the completion check
        # compares with the order's market (spec 3.2, C1). https://developer.paddle.com/api-reference/transactions/get-transaction.md
        return self._object('GET', '/transactions/' + provider_id(transaction_id, 'txn') + '?include=address')

    def get_subscription(self, subscription_id) -> dict:
        return self._object('GET', '/subscriptions/' + provider_id(subscription_id, 'sub'))

    def cancel_subscription(self, subscription_id, effective_from='next_billing_period') -> dict:
        # Period-end cancellation (D9, C4): Paddle records a scheduled_change
        # (https://developer.paddle.com/api-reference/subscriptions/cancel-subscription.md). Within 30 minutes of the next
        # billing date Paddle refuses with error code `subscription_locked_renewal`, carried as `provider_error_code`
        # (https://developer.paddle.com/errors/subscriptions/subscription_locked_renewal.md).
        # `immediately` (status becomes `canceled` at once) is used only after a chargeback (root ruling, Task 6 fix).
        if effective_from not in ('next_billing_period', 'immediately'):
            raise DomainError('invalid_provider_request', 'Invalid provider operation.', 422)
        return self._object('POST', '/subscriptions/' + provider_id(subscription_id, 'sub') + '/cancel',
                            {'effective_from': effective_from})

    def create_portal_session(self, customer_id, subscription_ids=()) -> dict:
        # 201 with `urls.general.overview` and `urls.subscriptions[]` (`view_subscription`, cancel, payment method);
        # links are temporary, never stored or cached.
        # https://developer.paddle.com/api-reference/customer-portals/create-customer-portal-session.md
        return self._object('POST', '/customers/' + provider_id(customer_id, 'ctm') + '/portal-sessions',
                            {'subscription_ids': [provider_id(value, 'sub') for value in subscription_ids]})

    def create_refund(self, transaction_id, refund) -> dict:
        """A full refund adjustment (C12). `reason` names the Maison refund only: the member's text is not sent.

        `action`, `transaction_id`, `reason` required; `type: full` (default partial) refunds the whole transaction.
        https://developer.paddle.com/api-reference/adjustments/create-adjustment.md"""
        if refund.amount_minor is None or refund.amount_minor != refund.payment.amount_minor:
            raise DomainError('refund_amount_not_full', 'Paddle refunds are full refunds only.', 409)
        return self._object('POST', '/adjustments', {
            'action': 'refund', 'type': 'full', 'transaction_id': provider_id(transaction_id, 'txn'),
            'reason': f'Maison refund {refund.id}',
        })

    def list_adjustments(self, transaction_id) -> list:
        return self._list('/adjustments', {'transaction_id': provider_id(transaction_id, 'txn')})

    def get_adjustment(self, adjustment_id) -> dict:
        # Paddle has no single-adjustment GET: read through the list endpoint's `id` filter.
        # https://developer.paddle.com/api-reference/adjustments/list-adjustments.md
        rows = self._list('/adjustments', {'id': provider_id(adjustment_id, 'adj')})
        found = [row for row in rows if row.get('id') == adjustment_id]
        if len(found) != 1:
            raise DomainError('provider_identity_ambiguous' if found else 'provider_response_invalid',
                              'Paddle adjustment could not be read exactly once.', 409 if found else 503)
        return found[0]
