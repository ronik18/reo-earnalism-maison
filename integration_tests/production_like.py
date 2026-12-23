"""The site as production serves it, for browser tests: pages from one origin, static files from another, and the security
policy that names the second. Not a test module itself.

Static files come from a second local port under /static/<release id>/, as R2_PUBLIC_ASSET_HOST and STATIC_URL put them in
production. That host serves only what operations.static_assets would publish, with the types it publishes, and lets only
the site's own origin read them (docs/HTTPS_CDN_DEPLOYMENT_HANDOFF.md). The site itself answers nothing under /static/. A
file asked for at the wrong origin, a file that would not be published and anything the policy refuses therefore fail here.

Not as in production: http, not https; cookies without the __Host- prefix; no CDN; the local storage backend for books.
"""
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

from django.conf import settings
from django.test import override_settings

from integration_tests.browser import BrowserTestCase
from operations.static_assets import CACHE_CONTROL, tree_manifest
from web.tt_testing import sign_in

ENGINES = ("chromium", "firefox", "webkit")
# Every refusal of the security policy, told to the test as it happens.
WATCH_POLICY = """addEventListener('securitypolicyviolation',
    event => window.maisonPolicyFault(`${event.effectiveDirective} refused ${event.blockedURI}`))"""


def chosen_engines():
    """The browser engines of this run, from MAISON_BROWSER_ENGINES: a comma-separated list, Chromium alone by default."""
    engines = [name.strip() for name in os.getenv("MAISON_BROWSER_ENGINES", "chromium").split(",") if name.strip()]
    if not engines or set(engines) - set(ENGINES):
        raise ValueError(f"MAISON_BROWSER_ENGINES must name some of {', '.join(ENGINES)}")
    return list(dict.fromkeys(engines))


class AssetHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self):
        asset = self.server.assets.get(unquote(urlsplit(self.path).path))
        body = (self.server.root / asset["path"]).read_bytes() if asset else b"Not found"
        self.send_response(200 if asset else 404)
        self.send_header("Content-Type", asset["content_type"] if asset else "text/plain")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        if asset:
            self.send_header("Cache-Control", CACHE_CONTROL)
            self.send_header("Access-Control-Allow-Origin", self.server.site_origin)
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


class AssetServer(ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address):
        pass  # a browser that closes a page drops the files it was still reading


class ProductionLikeTestCase(BrowserTestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(settings.BASE_DIR) / "static"
        release = tree_manifest(root)
        cls.assets = AssetServer(("127.0.0.1", 0), AssetHandler)
        cls.addClassCleanup(cls.assets.server_close)
        cls.asset_origin = f"http://127.0.0.1:{cls.assets.server_port}"
        prefix = f"/static/{release['release_id']}/"
        cls.assets.root, cls.assets.assets = root, {prefix + asset["path"]: asset for asset in release["assets"]}
        # Before the live server starts: it decides then whether static files are its own to serve.
        override = override_settings(STATIC_URL=cls.asset_origin + prefix, STATIC_RELEASE_ID=release["release_id"], R2_PUBLIC_ASSET_HOST=cls.asset_origin)
        override.enable()
        cls.addClassCleanup(override.disable)
        super().setUpClass()
        cls.assets.site_origin = cls.live_server_url
        # Covers are addressed from the site's public address, which in production is the origin the pages come from.
        public = override_settings(PUBLIC_BASE_URL=cls.live_server_url)
        public.enable()
        cls.addClassCleanup(public.disable)
        threading.Thread(target=cls.assets.serve_forever, daemon=True).start()
        cls.addClassCleanup(cls.assets.shutdown)

    def visitor(self, width, height, touch=False, user=None, motion=False):
        """A browser context of this size, signed in as `user` if given; it asks for less motion unless `motion` is set."""
        # Firefox has touch but no mobile mode in Playwright.
        phone = {"has_touch": True, **({} if self.engine == "firefox" else {"is_mobile": True})} if touch else {}
        context = self.browser.new_context(base_url=self.live_server_url, viewport={"width": width, "height": height}, reduced_motion="no-preference" if motion else "reduce",
                                           service_workers="block", **phone)
        self.addCleanup(context.close)
        if user:
            client = self.client_class()
            sign_in(client, user)
            context.add_cookies([{"name": name, "value": cookie.value, "url": self.live_server_url} for name, cookie in client.cookies.items()])
        return context

    def watched(self, context):
        """A new page, and the list of everything that goes wrong on it: script and console errors, refusals of the
        security policy, answers of 400 and above, and requests to anywhere but the two local origins."""
        page, faults = context.new_page(), []
        page.set_default_timeout(15000)
        page.expose_function("maisonPolicyFault", lambda text: faults.append(f"policy: {text}"))
        page.add_init_script(WATCH_POLICY)
        page.on("pageerror", lambda error: faults.append(f"script: {error}"))

        def console(message):
            # The status of a page that is meant to answer with an error is checked on its own; the browser logs it too.
            own_status = message.text.startswith("Failed to load resource") and message.location.get("url") == page.url
            if message.type == "error" and not own_status:
                faults.append(f"console: {message.text} {message.location.get('url', '')}")
        page.on("console", console)

        def request(sent):
            address = urlsplit(sent.url)
            if address.scheme not in ("data", "blob") and f"{address.scheme}://{address.netloc}" not in (self.live_server_url, self.asset_origin):
                faults.append(f"outside: {sent.url}")
        page.on("request", request)

        def response(answer):
            if answer.status >= 400 and not answer.request.is_navigation_request():
                faults.append(f"answer: {answer.status} {answer.url}")
        page.on("response", response)
        return page, faults
