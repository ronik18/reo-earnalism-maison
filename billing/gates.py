"""One purchase gate for both providers (spec section 6; C9, owner answer O3).

`purchase_gate` is the only place that decides whether a new purchase may start while free access is on. Checkout
(`billing.checkout.eligible`, `create_order`, `process_checkout`) and the payment button (`services.checkout_data`)
call it; nothing else bypasses it. The residence/market re-check (`order_market_holds`) runs at checkout and again
when a payment completes, because a pending order does not lock the declared residence (Task 2 review carry).
"""
from django.conf import settings

from core.api import DomainError
from .markets import MARKETS, resolve_market, _UNLOADED

# provider -> (sandbox/test mode name, live mode name); BillingCustomer.mode stores these values (preflight F8).
_MODES = {'razorpay': ('test', 'live'), 'paddle': ('sandbox', 'live'), 'xendit': ('test', 'live')}


def provider_mode(provider: str) -> str:
    """The configured mode of `provider`: `'test'|'live'` for razorpay, `'sandbox'|'live'` for paddle.

    Read from configuration only (no network, no credential check); an unknown provider or mode value fails closed.
    """
    if provider == 'razorpay':
        mode = getattr(settings, 'RAZORPAY_MODE', 'test')
    elif provider == 'paddle':
        mode = getattr(settings, 'PADDLE_ENV', 'sandbox')
    elif provider == 'xendit':
        mode = getattr(settings, 'XENDIT_MODE', 'test')
    else:
        raise DomainError('provider_not_enabled', 'This payment provider is not configured.', 503)
    if mode not in _MODES[provider]:
        raise DomainError('provider_not_enabled', 'The payment provider mode is not configured.', 503)
    return mode


def is_sandbox_qualifier(user, offer) -> bool:
    """The free-access exception: an active, verified staff account listed in MAISON_SANDBOX_QUALIFIERS, buying a
    test-only offer while its provider runs in test/sandbox mode."""
    if offer is None or user is None or not getattr(user, 'is_authenticated', False):
        return False
    if not (user.is_active and user.is_staff and getattr(user, 'is_verified', False)):
        return False
    email = (getattr(user, 'email', '') or '').strip().casefold()
    if not email or email not in getattr(settings, 'MAISON_SANDBOX_QUALIFIERS', frozenset()):
        return False
    if not offer.test_only:
        return False
    try:
        return provider_mode(offer.provider) == _MODES[offer.provider][0]
    except DomainError:
        return False


def purchase_gate(user, offer) -> None:
    """Free access off: allowed (every other check still applies). Free access on: allowed only for a sandbox
    qualifier on a test-only offer in test/sandbox mode; otherwise `free_access_enabled` (409).

    `offer=None` (an unknown offer id) can never qualify, so free access answers before the offer lookup does.
    """
    if not getattr(settings, 'FREE_ACCESS_ENABLED', False):
        return
    if is_sandbox_qualifier(user, offer):
        return
    raise DomainError('free_access_enabled', 'Maison access is free; new purchases are disabled.', 409)


def order_market_holds(order, residence=_UNLOADED) -> bool:
    """True when the member's current declared residence still resolves (at the order's edge territory) to the
    order's market, provider and currency. A residence changed after the order was created fails."""
    market = resolve_market(order.user, order.offer_snapshot.get('territory'), residence)
    return market is not None and market.code == order.market and MARKETS.get(market.code) == (order.provider, order.currency)
