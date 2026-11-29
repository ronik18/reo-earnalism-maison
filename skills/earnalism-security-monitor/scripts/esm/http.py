"""Live-site HTTP client (Task E2): GET/HEAD only, allowlisted hosts, redirects off, 8 s, 1 MiB cap.

The only POST it sends is the ``ratelimit.respond`` sign-in probe: ``POST /api/v1/auth/login`` on the
site, JSON body, with the reserved monitor identity (``SIGNIN_PROBE_EMAIL``, an ``.invalid`` address no
account can hold) and a fixed non-password. Anything else raises ``LiveRefused`` (a ``ProviderRefused``:
stop condition "provider write attempted", exit 2) before a byte is sent. No credential is ever sent:
the summary goes through ``esm.providers`` and its own allowlist. Standard library only.
"""
import json
import os
import re
import socket
import ssl
import urllib.error
import urllib.parse
import urllib.request
from collections import namedtuple

from .providers import ProviderRefused, ProviderUnavailable

TIMEOUT = 8
MAX_BYTES = 1 << 20
# Browser-like so the edge serves what a reader gets; the trailing token keeps the monitor identifiable.
USER_AGENT = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36 "
              "earnalism-security-monitor/1")
SITE, ASSETS, ORIGIN = "theearnalism.com", "assets-maison.theearnalism.com", "reo-earnalism-maison-qa.onrender.com"
FIXED_HOSTS = frozenset({SITE, ASSETS, ORIGIN})
PRIVATE_R2 = re.compile(r"[0-9a-f]{32}\.r2\.cloudflarestorage\.com")
SIGNIN_PROBE_PATH = "/api/v1/auth/login"
SIGNIN_PROBE_EMAIL = "security-monitor-probe@earnalism.invalid"
SIGNIN_PROBE_PASSWORD = "monitor-probe-not-a-password"

Response = namedtuple("Response", "status headers body")  # headers: list of (lower-case name, value)


class LiveRefused(ProviderRefused):
    """A live request outside the policy. Raised before any network I/O; a monitor bug, exit 2."""


def header(resp, name, default=None):
    name = name.lower()
    return next((v for k, v in resp.headers if k == name), default)


def headers_all(resp, name):
    name = name.lower()
    return [v for k, v in resp.headers if k == name]


def signin_probe_body():
    return json.dumps({"email": SIGNIN_PROBE_EMAIL, "password": SIGNIN_PROBE_PASSWORD}).encode()


def allowed_host(host):
    return isinstance(host, str) and (host in FIXED_HOSTS or bool(PRIVATE_R2.fullmatch(host)))


def validate(method, host, path, body=None):
    if not allowed_host(host):
        raise LiveRefused(f"{method} {host}: host not on the live allowlist")
    if not isinstance(path, str) or not path.startswith("/") or "#" in path or "\\" in path:
        raise LiveRefused(f"{method} {host}{path!r}: malformed path")
    if any(seg in (".", "..") for seg in path.split("?", 1)[0].split("/")):
        raise LiveRefused(f"{method} {host}{path}: dot segment in path")
    if method in ("GET", "HEAD"):
        if body is not None:
            raise LiveRefused(f"{method} {host}{path}: a GET/HEAD carries no body")
        return
    if method == "POST" and host == SITE and path == SIGNIN_PROBE_PATH:
        try:
            data = json.loads(body.decode("utf-8")) if isinstance(body, bytes) else None
        except (UnicodeDecodeError, ValueError):
            data = None
        if data == {"email": SIGNIN_PROBE_EMAIL, "password": SIGNIN_PROBE_PASSWORD}:
            return
        raise LiveRefused(f"POST {host}{path}: only the reserved monitor identity may be sent")
    raise LiveRefused(f"{method} {host}{path}: live checks send GET or HEAD only "
                      f"(the one POST is the sign-in probe)")


def _context():
    cafile = os.environ.get("SSL_CERT_FILE") or os.environ.get("REQUESTS_CA_BUNDLE")
    return ssl.create_default_context(cafile=cafile if cafile and os.path.isfile(cafile) else None)


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def http_transport(method, host, path, headers, body):
    opener = urllib.request.build_opener(_NoRedirect, urllib.request.HTTPSHandler(context=_context()))
    req = urllib.request.Request(f"https://{host}{path}", data=body, method=method,
                                 headers={"User-Agent": USER_AGENT, **headers})
    try:
        with opener.open(req, timeout=TIMEOUT) as resp:
            status, raw, items = resp.status, resp.read(MAX_BYTES + 1), resp.headers.items()
    except urllib.error.HTTPError as exc:
        status, items = exc.code, exc.headers.items() if exc.headers else []
        try:
            raw = exc.read(MAX_BYTES + 1)
        except OSError:
            raw = b""
    except (urllib.error.URLError, OSError) as exc:
        # A proxy refusing the tunnel lands here, so its 403 is never read as the site's answer.
        raise ProviderUnavailable(f"{host} unreachable ({type(exc).__name__})") from None
    if len(raw) > MAX_BYTES:
        raise ProviderUnavailable(f"{host}{path.split('?')[0]}: response above the 1 MiB cap")
    return Response(status, [(k.lower(), v) for k, v in items], raw)


def proxied(host):
    """True when an HTTPS proxy sits between the monitor and ``host`` (it may re-terminate TLS)."""
    proxy = urllib.request.getproxies().get("https")
    return bool(proxy) and not urllib.request.proxy_bypass(host)


def tls_transport(host):
    """Direct TLS handshake (verified chain): negotiated version and certificate expiry (epoch seconds)."""
    try:
        with socket.create_connection((host, 443), timeout=TIMEOUT) as raw:
            with _context().wrap_socket(raw, server_hostname=host) as tls:
                cert, version = tls.getpeercert(), tls.version()
    except ssl.SSLCertVerificationError as exc:
        return {"verified": False, "version": None, "not_after": None, "error": exc.verify_message or "verify failed"}
    except (OSError, ssl.SSLError) as exc:
        raise ProviderUnavailable(f"{host}:443 TLS handshake failed ({type(exc).__name__})") from None
    issuer = {k: v for part in cert.get("issuer", ()) for k, v in part}
    return {"verified": True, "version": version, "not_after": ssl.cert_time_to_seconds(cert["notAfter"]),
            "issuer": issuer.get("organizationName") or issuer.get("commonName")}


class LiveClient:
    """Policy-checked client; transports are injectable for tests."""

    def __init__(self, http=None, tls=None, proxied_fn=None):
        self._http, self._tls = http or http_transport, tls or tls_transport
        self._proxied = proxied_fn or proxied
        self.calls = []

    def request(self, method, host, path, headers=None, body=None):
        validate(method, host, path, body)  # Raises before any transport is touched.
        self.calls.append(f"{method} {host}{path.split('?')[0]}")
        return self._http(method, host, path, dict(headers or {}), body)

    def get(self, host, path, headers=None):
        return self.request("GET", host, path, headers)

    def head(self, host, path, headers=None):
        return self.request("HEAD", host, path, headers)

    def signin_probe(self):
        return self.request("POST", SITE, SIGNIN_PROBE_PATH,
                            {"Content-Type": "application/json", "Accept": "application/json"}, signin_probe_body())

    def tls(self, host):
        if not allowed_host(host):
            raise LiveRefused(f"TLS {host}: host not on the live allowlist")
        self.calls.append(f"TLS {host}")
        return self._tls(host)

    def is_proxied(self, host):
        return self._proxied(host)


def json_body(resp):
    try:
        return json.loads(resp.body.decode("utf-8")) if resp.body else None
    except (UnicodeDecodeError, ValueError, AttributeError):
        return None


def quote(value):
    return urllib.parse.quote(str(value), safe="")
