"""e2e/live_smoke.py, the read-only check of the live site after a deploy, run as it is run there against a local live server
served as production serves it (production_like.py). It passes on the site as it is, and each kind of fault it is there for,
put on a page by the middleware below, makes it exit 1 and say so.

It is run with the engine of the class, so that in CI each of the three is seen to catch these before the script is relied on.
Tagged live-smoke: these take some minutes, so CI runs them only in its reader-journeys jobs (.github/workflows/checks.yml).
Not shown here: the live site's own edge (Cloudflare, https, the CDN), and a proxy.
"""
import os
import re
import socket
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.http import HttpResponse
from django.test import override_settings, tag

from integration_tests.production_like import ProductionLikeTestCase, chosen_engines
from web.tt_testing import ENGLISH, seed_whole_site

SCRIPT = Path(settings.BASE_DIR) / "e2e" / "live_smoke.py"
PRODUCTION = {"MAISON_DESIGN": "tt", "FREE_ACCESS_ENABLED": False,
              "FEATURES": {**settings.FEATURES, "audio": True, "email_link": True}}

# What a page asks for, by address: (status, content type, body).
FILES = {
    "/smoke/error.js": (500, "text/javascript", ""),
    "/smoke/console.js": (200, "text/javascript", "console.error('smoke: a console error');"),
    "/smoke/throws.js": (200, "text/javascript", "throw new Error('smoke: a script error');"),
    "/smoke/empty.css": (200, "text/css", ""),
    "/smoke/asks.js": (200, "text/javascript", "setInterval(() => fetch('/smoke/ping'), 100);"),
    "/smoke/ping": (200, "text/plain", "ping"),
    "/smoke/broken.webmanifest": (200, "application/manifest+json", "not a manifest"),
    "/smoke/bare.webmanifest": (200, "application/manifest+json", "{}"),
    # Everything a page can do to send something: none of it may reach the server.
    "/smoke/writes.js": (200, "text/javascript", """
        navigator.sendBeacon('/smoke/sent', 'beacon');
        for (const method of ['POST', 'PUT', 'PATCH', 'DELETE']) fetch('/smoke/sent', {method, keepalive: true});
        const gone = new AbortController();  // a write given up by its own page ends as a failed request
        fetch('/smoke/sent', {method: 'POST', signal: gone.signal}).catch(() => {}); gone.abort();
        const request = new XMLHttpRequest(); request.open('POST', '/smoke/sent'); request.send('xhr');
        addEventListener('pagehide', () => navigator.sendBeacon('/smoke/sent', 'leaving'));"""),
}
SERVER = {"methods": [], "paths": [], "limited": {}, "no_titles": False}


def script(path):
    return f'<script src="{path}" defer></script>'


def without_stylesheets(page):
    return re.sub(r'<link\b[^>]*rel="stylesheet"[^>]*>', "", page)


def manifest_at(address):
    return lambda page: re.sub(r'(<link rel="manifest" href=")[^"]*', rf"\g<1>{address}", page)


def added(markup):
    return lambda page: page.replace("</body>", markup + "</body>")


# The fault asked for in the query of a page's address: what is done to the page.
FAULTS = {
    "missing-file": added('<img src="/smoke/nothing.png" alt="">'),
    "missing-stylesheet": added('<link rel="stylesheet" href="/smoke/nothing.css">'),
    "server-error": added(script("/smoke/error.js")),
    "console": added(script("/smoke/console.js")),
    "script-error": added(script("/smoke/throws.js")),
    "policy": added('<p style="color: red">styled in the page</p>'),
    "broken-image": added('<img src="data:image/png;base64,AAAA" alt="">'),
    "sideways": added('<table width="3000"><tr><td>wide</td></tr></table>'),
    "unstyled": without_stylesheets,
    "empty-stylesheet": added('<link rel="stylesheet" href="/smoke/empty.css">'),
    "manifest-broken": manifest_at("/smoke/broken.webmanifest"),
    "manifest-bare": manifest_at("/smoke/bare.webmanifest"),
    "manifest-gone": lambda page: re.sub(r'<link rel="manifest"[^>]*>', "", page),
    "writes": added(script("/smoke/writes.js")),
    "never-settles": added(script("/smoke/asks.js") + '<img src="data:image/png;base64,AAAA" alt="">'),
}


def put_a_fault(get_response):
    """Test-only middleware, outermost: serves FILES, and changes a page as its query asks."""
    def middleware(request):
        SERVER["methods"].append(request.method)
        SERVER["paths"].append(request.path)
        if request.path in FILES:
            status, kind, body = FILES[request.path]
            return HttpResponse(body, status=status, content_type=kind)
        if request.path == "/smoke/limited.js":
            SERVER["limited"]["asked"] = SERVER["limited"].get("asked", 0) + 1
            if SERVER["limited"]["asked"] <= SERVER["limited"]["refuse"]:
                return HttpResponse(status=429, headers={"Retry-After": "1"})
            return HttpResponse("", content_type="text/javascript")
        response = get_response(request)
        if request.path == "/sitemap.xml" and SERVER["no_titles"]:
            response.content = re.sub(rb"<url><loc>[^<]*/titles/.*?</url>", b"", response.content)
        fault = request.GET.get("fault")
        if fault:
            body = response.content.decode()
            if fault == "outside":
                changed = added(f'<img src="{request.GET["at"]}" alt="">')(body)
                del response["Content-Security-Policy"]  # so that the browser tries, and finds nothing there
            elif fault == "limited":
                changed = added(script("/smoke/limited.js"))(body)
            elif fault == "manifest-on-assets":
                changed = manifest_at(settings.STATIC_URL + "maison/icons/site.webmanifest")(body)
            else:
                changed = FAULTS[fault](body)
            assert changed != body, f"the fault {fault} changed nothing"
            response.content = changed
        return response
    return middleware


@tag("live-smoke")  # run by the reader-journeys jobs in CI, and left out of the other
@override_settings(MIDDLEWARE=["integration_tests.test_live_smoke.put_a_fault", *settings.MIDDLEWARE], **PRODUCTION)
class LiveSmokeTests(ProductionLikeTestCase):
    """Run once for each engine: see load_tests at the end."""

    def setUp(self):
        super().setUp()
        SERVER.update(methods=[], paths=[], limited={}, no_titles=False)
        users = get_user_model().objects
        people = [users.create_user(f"{role}@example.test", "Local-Site-2026-xq", is_verified=True) for role in ("member", "reviewer")]
        seed_whole_site(*people, b"synthetic audio, not played here", 60)

    def smoke(self, *paths, **environment):
        """(exit code, what it printed). Without paths, it finds the pages itself."""
        command = [sys.executable, str(SCRIPT), self.live_server_url, "--pause", "0"]
        for path in paths:
            command += ["--path", path]
        env = {**os.environ, "MAISON_BROWSER_ENGINES": self.engine, **environment}
        done = subprocess.run(command, env=env, capture_output=True, text=True, timeout=600)
        return done.returncode, done.stdout + done.stderr

    def reported(self, output, path):
        """The faults listed under this page."""
        found = re.search(rf"^{re.escape(path)}\n((?:  - .*\n)+)", output, re.M)
        self.assertIsNotNone(found, f"nothing is listed under {path}:\n{output}")
        return found[1]

    def test_the_site_as_it_is_passes_and_its_pages_come_from_the_sitemap(self):
        code, output = self.smoke()
        self.assertEqual(code, 0, output)
        self.assertIn("No faults.", output)
        self.assertIn(f"/en/titles/{ENGLISH}/", SERVER["paths"])
        for path in ("/en/", "/en/explore/", "/en/learn/", "/en/series/", "/en/pass/", "/en/sign-in/", "/en/sign-up/",
                     "/en/contact/", "/en/privacy/", "/en/terms/", "/en/refunds/"):
            self.assertIn(path, SERVER["paths"])
        titles = len({path for path in SERVER["paths"] if path.startswith("/en/titles/")})
        self.assertRegex(output, rf"Checked \d\d pages \({titles} title pages\)")
        self.assertEqual(set(SERVER["methods"]), {"GET"})

    def test_a_sitemap_without_a_title_page_is_a_fault(self):
        SERVER["no_titles"] = True
        code, output = self.smoke()
        self.assertEqual(code, 1, output)
        self.assertIn("lists no title page", self.reported(output, "/sitemap.xml"))

    def test_a_page_that_does_not_answer_200_is_caught(self):
        missing, moved = "/en/no-such-page/", f"/en/listen/{ENGLISH}/"
        code, output = self.smoke(missing, moved)
        self.assertEqual(code, 1, output)
        self.assertIn("status: 404", self.reported(output, missing))
        self.assertIn("redirect: sent on to ", self.reported(output, moved))

    def test_a_page_that_never_stops_asking_is_reported_and_still_checked(self):
        path = "/en/?fault=never-settles"
        code, output = self.smoke(path)
        self.assertEqual(code, 1, output)
        listed = self.reported(output, path)
        self.assertIn("loading: still asking for files after 15 seconds", listed)
        self.assertIn("broken image: ", listed)
        self.assertNotIn("did not load", listed)

    def test_a_site_that_is_down_is_reported(self):
        with socket.socket() as taken:
            taken.bind(("127.0.0.1", 0))
            address = f"http://127.0.0.1:{taken.getsockname()[1]}"
        done = subprocess.run([sys.executable, str(SCRIPT), address, "--pause", "0"], capture_output=True, text=True, timeout=600,
                              env={**os.environ, "MAISON_BROWSER_ENGINES": self.engine})
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertIn("it cannot be read", self.reported(done.stdout, "/sitemap.xml"))
        self.assertIn("did not load", self.reported(done.stdout, "/en/"))

    def test_each_kind_of_fault_on_a_page_is_caught(self):
        with socket.socket() as taken:
            taken.bind(("127.0.0.1", 0))
            nowhere = f"http://127.0.0.1:{taken.getsockname()[1]}/nothing.png"
        expected = {
            "missing-file": [r"answer: 404 \S+/smoke/nothing\.png"],
            # Chromium gives no answer for a stylesheet of the wrong type: it says the request failed.
            "missing-stylesheet": [r"(answer: 404|failed:) \S+/smoke/nothing\.css"],
            "server-error": [r"answer: 500 \S+/smoke/error\.js"],
            "outside": [rf"failed: {re.escape(nowhere)}"],
            "console": [r"console: smoke: a console error"],
            "script-error": [r"script: .*smoke: a script error"],
            "policy": [r"policy: style-src"],
            "broken-image": [r"broken image: data:image/png"],
            "sideways": [r"sideways overflow: \d+px too wide: .*TABLE"],
            "unstyled": [r"unstyled: "],
            "empty-stylesheet": [r"empty stylesheet: \S+/smoke/empty\.css"],
            "manifest-broken": [r"manifest: "],
            "manifest-bare": [r"manifest: it has no name or no icons"],
            "manifest-gone": [r"manifest: the page names none"],
            "manifest-on-assets": [r"manifest: it is on another origin"],
        }
        paths = {name: f"/en/?fault={name}" + (f"&at={nowhere}" if name == "outside" else "") for name in expected}
        code, output = self.smoke(*paths.values())
        self.assertEqual(code, 1, output)
        for name, patterns in expected.items():
            for pattern in patterns:
                with self.subTest(fault=name):
                    listed = self.reported(output, paths[name])
                    self.assertRegex(listed, pattern)
                    for size in ("phone", "desktop"):
                        self.assertIn(f"{self.engine} {size}", listed)
        self.assertIn(f"Checked {len(expected)} pages", output)

    def test_nothing_but_get_reaches_the_server(self):
        """The writes are stopped in the browser, and are not faults of the site."""
        code, output = self.smoke("/en/?fault=writes", "/en/explore/")
        self.assertEqual(code, 0, output)
        self.assertEqual(set(SERVER["methods"]), {"GET"})
        self.assertNotIn("/smoke/sent", SERVER["paths"])
        self.assertIn("/smoke/writes.js", SERVER["paths"])

    def test_the_visit_is_not_counted(self):
        code, output = self.smoke(f"/en/titles/{ENGLISH}/", "/en/")
        self.assertEqual(code, 0, output)
        self.assertNotIn("/api/v1/funnel/events", SERVER["paths"])
        self.assertNotIn("Stopped", output, "the site was told not to count, so it sent nothing")

    def test_a_refusal_for_asking_too_often_is_waited_out_once(self):
        SERVER["limited"] = {"refuse": 1}
        code, output = self.smoke("/en/?fault=limited")
        self.assertEqual(code, 0, output)

    def test_a_refusal_that_stays_is_reported(self):
        SERVER["limited"] = {"refuse": 99}
        code, output = self.smoke("/en/?fault=limited")
        self.assertEqual(code, 1, output)
        self.assertIn("answer: 429 ", self.reported(output, "/en/?fault=limited"))

    def test_an_engine_that_is_not_installed_fails_the_run(self):
        with tempfile.TemporaryDirectory() as empty:
            code, output = self.smoke("/en/", MAISON_BROWSER_ENGINES="firefox", PLAYWRIGHT_BROWSERS_PATH=empty)
        self.assertEqual(code, 1, output)
        self.assertIn("could not start", self.reported(output, "firefox"))
        self.assertNotIn("No faults.", output)


def load_tests(loader, standard_tests, pattern):
    suite = unittest.TestSuite()
    for engine in chosen_engines():
        name = f"LiveSmoke{engine.title()}Tests"
        case = type(name, (LiveSmokeTests,), {"engine": engine, "__module__": __name__, "__qualname__": name})
        suite.addTests(loader.loadTestsFromTestCase(case))
    return suite
