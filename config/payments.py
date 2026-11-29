"""Payment-provider startup rules (spec 4.1 and 7). Pure functions: importable before Django settings exist.

`config/settings.py` calls them once at import, so a bad combination refuses startup instead of reaching a request.
At request time `billing.paddle.configuration()` checks again and fails closed with `provider_not_enabled`.
"""
import re

from django.core.exceptions import ImproperlyConfigured

PADDLE_ENVIRONMENTS = ('sandbox', 'live')
# Paddle.js client-side token prefix per environment: https://developer.paddle.com/paddle-js/about/client-side-tokens.md
CLIENT_TOKEN_PREFIX = {'sandbox': 'test_', 'live': 'live_'}
# Paddle API key environment prefix (`pdl_sdbx_apikey_…` / `pdl_live_apikey_…`):
# https://developer.paddle.com/api-reference/about/authentication.md . Legacy unprefixed keys (before 6 May 2025) are
# refused: a key must name the environment it is used in.
API_KEY_PREFIX = {'sandbox': 'pdl_sdbx_', 'live': 'pdl_live_'}
# Paddle price id shape (https://developer.paddle.com/api-reference/about/paddle-ids.md), kept equal to
# billing.markets.PADDLE_PRICE_ID; Task 8.6 records it on the first sandbox records (preflight F7).
PRICE_ID = r'^pri_[a-z0-9]{26}$'
_EMAIL = re.compile(r'^[^@\s,]+@[^@\s,]+\.[^@\s,]+$')


def validate_paddle(enabled, env, api_key, client_token, secrets, price_ids, live_approved, required_codes) -> None:
    """Refuse an unusable or unsafe Paddle configuration.

    Always: `env` is exactly `sandbox` or `live` (a typo must not make plans live), `price_ids` is a str->str mapping,
    `live` requires `live_approved`. When enabled: an API key and a client token whose prefixes match `env`, one or two
    webhook secrets, and a well-formed price id for every code in `required_codes`.
    """
    if env not in PADDLE_ENVIRONMENTS:
        raise ImproperlyConfigured(f'PADDLE_ENV must be exactly sandbox or live, not {env!r}')
    if not isinstance(price_ids, dict) or any(not isinstance(k, str) or not isinstance(v, str) for k, v in price_ids.items()):
        raise ImproperlyConfigured('PADDLE_PRICE_IDS must be a JSON object of offer code to Paddle price id')
    if env == 'live' and not live_approved:
        raise ImproperlyConfigured('PADDLE_ENV=live requires PADDLE_LIVE_APPROVED=true (explicit owner approval)')
    if not enabled:
        return
    if not isinstance(api_key, str) or not api_key.startswith(API_KEY_PREFIX[env]) or len(api_key) <= len(API_KEY_PREFIX[env]):
        raise ImproperlyConfigured(f'Enabled Paddle requires a {API_KEY_PREFIX[env]}… PADDLE_API_KEY for PADDLE_ENV={env}')
    if not isinstance(client_token, str) or not client_token.startswith(CLIENT_TOKEN_PREFIX[env]) or len(client_token) <= len(CLIENT_TOKEN_PREFIX[env]):
        raise ImproperlyConfigured(f'PADDLE_CLIENT_TOKEN must be a {CLIENT_TOKEN_PREFIX[env]}… token for PADDLE_ENV={env}')
    secrets = tuple(secrets or ())
    if not 1 <= len(secrets) <= 2 or any(not isinstance(s, str) or not s for s in secrets):
        raise ImproperlyConfigured('Enabled Paddle requires PADDLE_WEBHOOK_SECRET (and at most one previous secret)')
    missing = [code for code in required_codes if not re.fullmatch(PRICE_ID, price_ids.get(code, ''))]
    if missing:
        raise ImproperlyConfigured('Enabled Paddle requires a pri_… price id in PADDLE_PRICE_IDS for ' + ', '.join(missing))


def validate_qualifiers(qualifiers, paddle_env, razorpay_mode) -> frozenset[str]:
    """Casefolded staff emails allowed to buy test-only offers while free access is on (spec 6, C9; owner answer O3).

    `qualifiers` is the comma-separated environment value or an iterable of emails. Refused when any provider mode is
    live: the exception exists only for sandbox runs.
    """
    parts = qualifiers.split(',') if isinstance(qualifiers, str) else list(qualifiers or ())
    emails = set()
    for part in parts:
        if not isinstance(part, str):
            raise ImproperlyConfigured('MAISON_SANDBOX_QUALIFIERS must list email addresses')
        email = part.strip().casefold()
        if not email:
            continue
        if not _EMAIL.fullmatch(email) or len(email) > 254:
            raise ImproperlyConfigured('MAISON_SANDBOX_QUALIFIERS must list email addresses')
        emails.add(email)
    if emails and (paddle_env == 'live' or razorpay_mode == 'live'):
        raise ImproperlyConfigured('MAISON_SANDBOX_QUALIFIERS is refused while PADDLE_ENV or RAZORPAY_MODE is live')
    return frozenset(emails)
