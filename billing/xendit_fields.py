"""Xendit field names, paths, statuses and id shapes: the ONE place that encodes the provider's wire format.

VERIFY AGAINST XENDIT DOCS/SANDBOX. Everything here was written from memory of Xendit's public documentation
(https://developers.xendit.co/api-reference/, Invoice API v2, Refund API, "Invoice callback") with no network access and no
sandbox account. Each entry marked `# VERIFY` is an assumption; nothing outside this module hard-codes a Xendit field
name, path, status string or id shape, so a correction is a one-file change. The first attended sandbox run
(`qualify_xendit_sandbox`, owner credentials) confirms or corrects every VERIFY line before any market is enabled.
"""
import re

API_HOST = 'api.xendit.co'  # VERIFY: same host for test and live; the mode is chosen by the secret key (xnd_development_ / xnd_production_).

# Key prefixes per mode. VERIFY: secret keys `xnd_development_…` (test) and `xnd_production_…` (live); public keys `xnd_public_…`.
SECRET_KEY_PREFIX = {'test': 'xnd_development_', 'live': 'xnd_production_'}
PUBLIC_KEY_PREFIX = {'test': 'xnd_public_development_', 'live': 'xnd_public_production_'}

# Hosted checkout page of an invoice. VERIFY: `https://checkout.xendit.co/web/<invoice id>` (test mode uses the same host
# with a test invoice). Only this host is ever offered to the browser.
CHECKOUT_URL = 'https://checkout.xendit.co/web/{invoice_id}'
CHECKOUT_HOST = 'checkout.xendit.co'

# Invoice API. VERIFY every path.
PATH_CREATE_INVOICE = '/v2/invoices'
PATH_GET_INVOICE = '/v2/invoices/{invoice_id}'
PATH_FIND_INVOICE = '/v2/invoices?external_id={external_id}'
PATH_CREATE_REFUND = '/refunds'
PATH_FIND_REFUNDS = '/refunds?invoice_id={invoice_id}'
PATH_GET_REFUND = '/refunds/{refund_id}'

# Request/response keys of an invoice. VERIFY.
INVOICE_ID = r'^[A-Za-z0-9_-]{8,64}$'  # Xendit invoice ids are 24-hex today; kept looser so a format change fails here only.
REFUND_ID = r'^[A-Za-z0-9_-]{8,64}$'
K_ID, K_EXTERNAL_ID, K_AMOUNT, K_CURRENCY, K_STATUS = 'id', 'external_id', 'amount', 'currency', 'status'
K_PAYMENT_ID, K_PAYMENT_METHOD, K_PAYMENT_CHANNEL = 'payment_id', 'payment_method', 'payment_channel'
K_DESCRIPTION, K_SUCCESS_URL, K_FAILURE_URL, K_DURATION = 'description', 'success_redirect_url', 'failure_redirect_url', 'invoice_duration'
K_PAYER_EMAIL, K_AVAILABLE_METHODS, K_ITEMS = 'payer_email', 'available_payment_methods', 'items'
# `amount` is a major-unit number in the invoice currency (e.g. 12.5 SGD). VERIFY (billing.markets.to_major / from_major convert).

# Invoice statuses. VERIFY.
STATUS_PAID = {'PAID', 'SETTLED'}          # money received; access may be granted after the API re-read
STATUS_PENDING = {'PENDING'}
STATUS_EXPIRED = {'EXPIRED'}
STATUS_KNOWN = STATUS_PAID | STATUS_PENDING | STATUS_EXPIRED

# Webhook. VERIFY: the invoice callback is a POST whose JSON body carries `id`, `external_id`, `status`, `amount`,
# `currency` (and `payment_id`); authenticity is the static `x-callback-token` header (compared in constant time).
WEBHOOK_TOKEN_HEADER = 'X-Callback-Token'
WEBHOOK_ID_HEADER = 'Webhook-Id'  # VERIFY: Xendit's newer webhook-id header; when absent the id is derived (invoice id + status).
WEBHOOK_BODY_KEYS = (K_ID, K_EXTERNAL_ID, K_STATUS, K_AMOUNT, K_CURRENCY)
# Keys that define an event's identity for the replay/tamper check; volatile keys (timestamps) are excluded. VERIFY.
WEBHOOK_STABLE_KEYS = (K_ID, K_EXTERNAL_ID, K_STATUS, K_AMOUNT, K_CURRENCY, K_PAYMENT_ID)

# Refund request/response keys and statuses. VERIFY.
RK_INVOICE_ID, RK_AMOUNT, RK_REASON, RK_REFERENCE = 'invoice_id', 'amount', 'reason', 'reference_id'
RK_ID, RK_STATUS, RK_CURRENCY = 'id', 'status', 'currency'
REFUND_REASON = 'REQUESTED_BY_CUSTOMER'
REFUND_SUCCEEDED, REFUND_PENDING, REFUND_FAILED = {'SUCCEEDED'}, {'PENDING'}, {'FAILED', 'CANCELLED'}

_INVOICE = re.compile(INVOICE_ID)
_REFUND = re.compile(REFUND_ID)


def checkout_url(invoice_id: str) -> str:
    return CHECKOUT_URL.format(invoice_id=invoice_id)


def valid_invoice_id(value) -> bool:
    return isinstance(value, str) and bool(_INVOICE.fullmatch(value))


def valid_refund_id(value) -> bool:
    return isinstance(value, str) and bool(_REFUND.fullmatch(value))
