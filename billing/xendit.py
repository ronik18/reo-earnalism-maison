"""Xendit server adapter (SG, PH, TH). Xendit is a payment processor, not a merchant of record: Maison is the seller.

Mirrors billing/razorpay.py: configuration check, one bounded HTTPS client with no retry of ambiguous mutations, and
authenticated webhook intake. Every wire-format name lives in billing/xendit_fields.py (VERIFY against Xendit docs/sandbox).
Test mode only until the owner records live approval; `XENDIT_MODE=live` is additionally refused at checkout eligibility
until per-market invoice issuing exists (billing.xendit_checkout.eligible).
"""
import base64
import hashlib
import hmac
import json
from urllib.parse import quote

from django.conf import settings

from core.api import DomainError
from . import provider_http, xendit_fields as F
from .markets import MARKETS, from_major, to_major

MAX_BODY_BYTES = 65536
MAX_TOKEN_CHARS = 256


def enabled():
    return bool(getattr(settings, 'XENDIT_ENABLED', False))


def configuration():
    """(mode, secret_key, callback_tokens) or `provider_not_enabled` (503). Re-checks what startup already refused."""
    mode = getattr(settings, 'XENDIT_MODE', 'test')
    key = getattr(settings, 'XENDIT_SECRET_KEY', '')
    tokens = tuple(getattr(settings, 'XENDIT_CALLBACK_TOKENS', ()) or ())
    if (not enabled() or mode not in {'test', 'live'} or not isinstance(key, str) or not key.startswith(F.SECRET_KEY_PREFIX.get(mode, '\0'))
            or not tokens):
        raise DomainError('provider_not_enabled', 'Xendit configuration is incomplete.', 503)
    if mode == 'live' and not getattr(settings, 'XENDIT_LIVE_APPROVED', False):
        raise DomainError('provider_not_enabled', 'Live Xendit activation is not approved.', 503)
    return mode, key, tokens


def tax_config(market):
    """The owner-supplied tax entry of `market` ({mode, rate_bps, registration}) or `tax_not_configured` (fail closed)."""
    row = (getattr(settings, 'XENDIT_TAX', None) or {}).get(market)
    if not isinstance(row, dict) or row.get('mode') != 'inclusive' or type(row.get('rate_bps')) is not int or not row.get('registration'):
        raise DomainError('tax_not_configured', 'Tax configuration for this market is missing.', 409)
    return {'mode': row['mode'], 'rate_bps': row['rate_bps']}


def tax_figures(total_minor, tax):
    """(net_minor, tax_minor) of a tax-inclusive total: tax = round_half_up(total * rate / (10000 + rate))."""
    rate = tax['rate_bps']
    tax_minor = (total_minor * rate * 2 + (10000 + rate)) // ((10000 + rate) * 2)
    return total_minor - tax_minor, tax_minor


def evidence_hash(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def verify_callback_token(header, tokens):
    """Constant-time comparison of `x-callback-token` against each configured token (no early exit), before any parsing."""
    if not tokens or any(not isinstance(t, str) or not t for t in tokens):
        raise DomainError('provider_not_enabled', 'Webhook verification is not configured.', 503)
    if not isinstance(header, str) or not header or len(header) > MAX_TOKEN_CHARS:
        raise DomainError('invalid_webhook', 'Invalid webhook body or token.', 400)
    matched = False
    for token in tokens:
        matched = hmac.compare_digest(hashlib.sha256(token.encode()).digest(), hashlib.sha256(header.encode()).digest()) or matched
    if not matched:
        raise DomainError('invalid_webhook_signature', 'Webhook authentication failed.', 400)


class XenditClient:
    def __init__(self):
        self.mode, self.secret_key, _ = configuration()

    def request(self, method, path, payload=None, idempotency_key=None):
        if not isinstance(path, str) or not path.startswith('/'):
            raise DomainError('invalid_provider_request', 'Invalid provider operation.', 422)
        headers = {'Authorization': 'Basic ' + base64.b64encode((self.secret_key + ':').encode()).decode(), 'Accept': 'application/json',
                   'Content-Type': 'application/json'}
        if idempotency_key:
            headers['Idempotency-key'] = idempotency_key  # VERIFY header name
        return provider_http.request_json(F.API_HOST, method, path, payload, headers)

    def create_invoice(self, order, description, success_url, failure_url):
        market = order.market
        currency = MARKETS[market][1]
        return self.request('POST', F.PATH_CREATE_INVOICE, {
            F.K_EXTERNAL_ID: str(order.id), F.K_AMOUNT: _number(to_major(order.total_minor, currency)), F.K_CURRENCY: currency,
            F.K_DESCRIPTION: description[:200], F.K_SUCCESS_URL: success_url, F.K_FAILURE_URL: failure_url, F.K_DURATION: 1800,
        }, idempotency_key='maison-order-' + str(order.id))

    def find_invoice(self, order):
        """The invoice whose external id is the local order id, or None. More than one is ambiguous and needs review."""
        data = self.request('GET', F.PATH_FIND_INVOICE.format(external_id=quote(str(order.id), safe='')))
        items = data.get('data', data.get('items')) if isinstance(data, dict) else None
        if not isinstance(items, list):
            raise DomainError('provider_response_invalid', 'Xendit invoice collection is invalid.', 503)
        found = [row for row in items if isinstance(row, dict) and row.get(F.K_EXTERNAL_ID) == str(order.id)]
        if len(found) > 1:
            raise DomainError('provider_identity_ambiguous', 'Multiple Xendit invoices require review.', 409)
        return found[0] if found else None

    def fetch_invoice(self, invoice_id):
        return self.request('GET', F.PATH_GET_INVOICE.format(invoice_id=_invoice_id(invoice_id)))

    def create_refund(self, refund):
        return self.request('POST', F.PATH_CREATE_REFUND, {
            F.RK_INVOICE_ID: _invoice_id(refund.payment.order.provider_order_id),
            F.RK_AMOUNT: _number(to_major(refund.amount_minor, refund.currency)), F.RK_REASON: F.REFUND_REASON,
            F.RK_REFERENCE: str(refund.id)}, idempotency_key='maison-refund-' + str(refund.id))

    def fetch_refund(self, refund_id):
        if not F.valid_refund_id(refund_id):
            raise DomainError('invalid_provider_identity', 'Provider identity is invalid.', 422)
        return self.request('GET', F.PATH_GET_REFUND.format(refund_id=refund_id))

    def find_refund(self, refund):
        data = self.request('GET', F.PATH_FIND_REFUNDS.format(invoice_id=_invoice_id(refund.payment.order.provider_order_id)))
        items = data.get('data', data.get('items')) if isinstance(data, dict) else None
        if not isinstance(items, list):
            raise DomainError('provider_response_invalid', 'Xendit refund collection is invalid.', 503)
        found = [row for row in items if isinstance(row, dict) and row.get(F.RK_REFERENCE) == str(refund.id)]
        if len(found) > 1:
            raise DomainError('provider_identity_ambiguous', 'Multiple Xendit refunds require review.', 409)
        return found[0] if found else None


def _invoice_id(value):
    if not F.valid_invoice_id(value):
        raise DomainError('invalid_provider_identity', 'Provider identity is invalid.', 422)
    return value


def _number(decimal_string):
    """JSON number from an exact decimal string (Xendit takes a number in major units; VERIFY integer vs decimal)."""
    from decimal import Decimal
    value = Decimal(decimal_string)
    return int(value) if value == value.to_integral_value() else float(value)


def amount_minor(row, currency):
    """Minor units of a provider row's major-unit `amount`, or `provider_response_invalid`."""
    try:
        return from_major(row.get(F.K_AMOUNT), currency)
    except ValueError as exc:
        raise DomainError('provider_response_invalid', 'Xendit payment facts are invalid.', 503) from exc
