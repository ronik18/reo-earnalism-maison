"""The throwaway site of the device runner: the settings of the whole-site browser pass without the per-member request
limits, which a run that walks every page in every orientation exceeds. Loopback and local only, like them."""
from e2e.local.tt_settings import *  # noqa: F401,F403
from e2e.local.tt_settings import MIDDLEWARE as _MIDDLEWARE

MIDDLEWARE = [name for name in _MIDDLEWARE if name != 'core.rate_limits.MemberRateLimitMiddleware']
