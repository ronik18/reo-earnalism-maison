"""One bounded HTTPS JSON exchange shared by the merchant adapters (Razorpay, Paddle; preflight F20).

8-second total deadline, 1 MiB response bound, no automatic retry. Provider-specific parts (host, path prefix,
authentication, response envelope, id rules) stay in each adapter. `http.client` is used through its module, so a
test patches `http.client.HTTPSConnection` (or the same object through an adapter module) once for both adapters.
"""
import http.client
import json
import re
import ssl
import time

from core.api import DomainError

DEADLINE_SECONDS = 8
CONNECT_TIMEOUT_SECONDS = 3
MAX_RESPONSE_BYTES = 1048576
_ERROR_CODE = re.compile(r'[A-Za-z0-9_.-]{1,64}')


def _provider_error_code(raw: bytes):
    """The provider's own enumerated `error.code` (Paddle: `{"error": {"code": ...}}`, Razorpay the same shape), or None.

    Only a short identifier-shaped string is kept; no detail text or other body content leaves this function.
    """
    try:
        error = json.loads(raw).get('error')
    except (ValueError, AttributeError):
        return None
    code = error.get('code') if isinstance(error, dict) else None
    return code if isinstance(code, str) and _ERROR_CODE.fullmatch(code) else None


def _provider_error_detail(raw: bytes):
    """Razorpay only: the short public reason it gave for a refusal (`error.description`, `.reason`, `.field`, `.source`, `.step`).

    Operators need it to tell a rejected request from a bad configuration (owner request, 9 Dec 2026). Each value is a
    printable string of at most 200 characters; nothing else in the body is kept and it is never put in an API response.
    """
    try:
        error = json.loads(raw).get('error')
    except (ValueError, AttributeError):
        return None
    if not isinstance(error, dict):
        return None
    found = {}
    for key in ('description', 'reason', 'field', 'source', 'step'):
        value = error.get(key)
        if isinstance(value, str):
            text = ''.join(ch for ch in value if ch.isprintable())[:200]
            if text:
                found[key] = text
    return found or None


def request_json(host, method, path, payload=None, headers=None):
    """POST/GET/... `path` on `host` and return the decoded JSON object.

    Non-2xx: `provider_request_failed` (503 for 5xx/429, else 422) carrying `provider_http_status` and
    `provider_error_code` (the provider's enumerated code or None, e.g. Paddle `subscription_locked_renewal`); the body
    is never exposed, except Razorpay's short public reason as `provider_error_detail` (see `_provider_error_detail`). Transport error, timeout, oversize or non-object JSON: `provider_outcome_unknown` (503), because a
    mutation may or may not have happened and must be reconciled before any retry.
    """
    if method not in {'GET', 'POST', 'PUT', 'PATCH', 'DELETE'} or not path.startswith('/') or '\n' in path or '\r' in path:
        raise DomainError('invalid_provider_request', 'Invalid provider operation.', 422)
    raw = json.dumps(payload, separators=(',', ':')).encode() if payload is not None else None
    deadline = time.monotonic() + DEADLINE_SECONDS
    connection = http.client.HTTPSConnection(host, timeout=CONNECT_TIMEOUT_SECONDS, context=ssl.create_default_context())
    try:
        connection.request(method, path, body=raw, headers=dict(headers or {}))
        if connection.sock:
            connection.sock.settimeout(max(.1, deadline - time.monotonic()))
        response = connection.getresponse()
        parts = []
        size = 0
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError()
            if connection.sock:
                connection.sock.settimeout(remaining)
            block = response.read(65536)
            if not block:
                break
            size += len(block)
            if size > MAX_RESPONSE_BYTES:
                raise ValueError('provider response too large')
            parts.append(block)
        if not 200 <= response.status < 300:
            error = DomainError('provider_request_failed', 'Merchant request was not accepted; reconcile before retrying mutations.',
                                503 if response.status >= 500 or response.status == 429 else 422)
            error.provider_http_status = response.status
            error.provider_error_code = _provider_error_code(b''.join(parts))
            error.provider_error_detail = _provider_error_detail(b''.join(parts)) if host == 'api.razorpay.com' else None
            raise error
        data = json.loads(b''.join(parts))
        if not isinstance(data, dict):
            raise ValueError('not an object')
        return data
    except DomainError:
        raise
    except (OSError, TimeoutError, http.client.HTTPException, ValueError) as exc:
        raise DomainError('provider_outcome_unknown', 'Merchant outcome is unknown; reconciliation is pending.', 503) from exc
    finally:
        connection.close()
