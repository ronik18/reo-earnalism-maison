"""Local-only settings for check 10 of the Play story browser acceptance (deferred region).

The server's trusted territory is `request.territory`. In production only OriginMiddleware sets it, from the
edge-overwritten X-Maison-Country header behind the origin secret (operations/middleware.py:163-177), which needs the
production configuration (R2, SMTP, HTTPS origin). Locally RequestContextMiddleware fixes it to 'IN'
(operations/middleware.py:140) and no header is trusted. This module stands in for the edge on a second loopback
server: one middleware placed directly after RequestContextMiddleware sets the same attribute to the deferred
region BR. No request header is read or trusted, and nothing in config/ or the application changes.
"""
from config.settings import *  # noqa: F401,F403
from config.settings import MIDDLEWARE as _MIDDLEWARE

TRUSTED_TERRITORY = 'BR'


class TrustedTerritory:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.territory = TRUSTED_TERRITORY
        return self.get_response(request)


_at = _MIDDLEWARE.index('operations.middleware.RequestContextMiddleware') + 1
MIDDLEWARE = [*_MIDDLEWARE[:_at], 'e2e.local.br_settings.TrustedTerritory', *_MIDDLEWARE[_at:]]
