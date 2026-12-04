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


XENDIT_MODES = ('test', 'live')
# Tax modes Maison can charge today. `exclusive` (tax added on top of the offer price) needs an owner decision on how the
# charged total is built, so it is refused rather than guessed; see docs/APPROVED_BASELINE.md (Xendit amendment).
XENDIT_TAX_MODES = ('inclusive',)


def validate_xendit(enabled, mode, secret_key, public_key, callback_tokens, live_approved, prices, tax, markets) -> None:
    """Refuse an unusable or unsafe Xendit configuration (SG/PH/TH; Xendit is a processor, Maison is the seller).

    Always: `mode` is exactly `test` or `live`, `live` requires `live_approved`, `prices` maps offer code to a positive int of
    minor units and `tax` maps market to {mode, rate_bps, registration}. A Xendit market listed in MAISON_PAID_MARKETS
    requires `enabled`. When enabled: key prefixes that match `mode`, one or two callback tokens, and, for every listed
    Xendit market, a price and a tax configuration. Nothing is defaulted: prices and tax are owner-supplied.
    """
    from billing.markets import MARKETS, XENDIT_PASS_CODES
    from billing.xendit_fields import PUBLIC_KEY_PREFIX, SECRET_KEY_PREFIX
    if mode not in XENDIT_MODES:
        raise ImproperlyConfigured(f'XENDIT_MODE must be exactly test or live, not {mode!r}')
    if mode == 'live' and not live_approved:
        raise ImproperlyConfigured('XENDIT_MODE=live requires XENDIT_LIVE_APPROVED=true (explicit owner approval)')
    if not isinstance(prices, dict) or any(not isinstance(k, str) or type(v) is not int or v <= 0 for k, v in prices.items()):
        raise ImproperlyConfigured('XENDIT_PASS_PRICES must be a JSON object of offer code to a positive integer in minor units')
    if not isinstance(tax, dict):
        raise ImproperlyConfigured('XENDIT_TAX must be a JSON object of market code to {mode, rate_bps, registration}')
    for market, row in tax.items():
        if market not in XENDIT_PASS_CODES or not isinstance(row, dict):
            raise ImproperlyConfigured(f'XENDIT_TAX has an entry for {market!r}, which is not a Xendit market (SG, PH, TH)')
        if row.get('mode') not in XENDIT_TAX_MODES:
            raise ImproperlyConfigured(f'XENDIT_TAX[{market}].mode must be one of {XENDIT_TAX_MODES}')
        rate = row.get('rate_bps')
        if type(rate) is not int or not 0 <= rate <= 5000:
            raise ImproperlyConfigured(f'XENDIT_TAX[{market}].rate_bps must be an integer 0-5000 (basis points)')
        if not isinstance(row.get('registration'), str) or not row['registration'].strip():
            raise ImproperlyConfigured(f'XENDIT_TAX[{market}].registration (tax registration number) is required')
    listed = [m for m in markets if MARKETS.get(m, ('',))[0] == 'xendit']
    if listed and not enabled:
        raise ImproperlyConfigured('MAISON_PAID_MARKETS lists ' + ', '.join(listed) + ' but XENDIT_ENABLED is not true')
    if not enabled:
        return
    if not isinstance(secret_key, str) or not secret_key.startswith(SECRET_KEY_PREFIX[mode]) or len(secret_key) <= len(SECRET_KEY_PREFIX[mode]):
        raise ImproperlyConfigured(f'Enabled Xendit requires a {SECRET_KEY_PREFIX[mode]}… XENDIT_SECRET_KEY for XENDIT_MODE={mode}')
    if public_key and not str(public_key).startswith(PUBLIC_KEY_PREFIX[mode]):
        raise ImproperlyConfigured(f'XENDIT_PUBLIC_KEY must be a {PUBLIC_KEY_PREFIX[mode]}… key for XENDIT_MODE={mode}')
    tokens = tuple(callback_tokens or ())
    if not 1 <= len(tokens) <= 2 or any(not isinstance(t, str) or len(t) < 8 for t in tokens):
        raise ImproperlyConfigured('Enabled Xendit requires XENDIT_CALLBACK_TOKEN (and at most one previous token)')
    for market in listed:
        code = XENDIT_PASS_CODES[market]
        if code not in prices:
            raise ImproperlyConfigured(f'Enabled Xendit market {market} requires an owner-supplied price for {code} in XENDIT_PASS_PRICES')
        if market not in tax:
            raise ImproperlyConfigured(f'Enabled Xendit market {market} requires an owner-supplied XENDIT_TAX entry')


def validate_qualifiers(qualifiers, paddle_env, razorpay_mode, xendit_mode='test') -> frozenset[str]:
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
    if emails and (paddle_env == 'live' or razorpay_mode == 'live' or xendit_mode == 'live'):
        raise ImproperlyConfigured('MAISON_SANDBOX_QUALIFIERS is refused while PADDLE_ENV, RAZORPAY_MODE or XENDIT_MODE is live')
    return frozenset(emails)
