"""Chromium against the live server, over the local pilot fixtures, for behaviour only a browser can show: what is
visible, what can take focus, and what the built client draws. Not a test module itself.

As in test_film_playback: skipped when playwright or the client bundle is absent, a failure with
MAISON_REQUIRE_BROWSER=1 (CI).
"""
import io
import os
import tempfile

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import override_settings

from integration_tests.live_server import DrainingLiveServerTestCase
from integration_tests.test_film_playback import browser_prerequisites

PASSWORD = 'Synthetic-Browser-Passphrase-47'


class BrowserTestCase(DrainingLiveServerTestCase):
    host = '127.0.0.1'
    engine = 'chromium'  # or firefox or webkit: a Playwright browser engine

    @classmethod
    def setUpClass(cls):
        sync_playwright = browser_prerequisites()
        super().setUpClass()
        # Playwright's sync API keeps an event loop on this thread; Django's documented opt-out for browser tests.
        cls.async_unsafe = os.environ.get('DJANGO_ALLOW_ASYNC_UNSAFE')
        os.environ['DJANGO_ALLOW_ASYNC_UNSAFE'] = 'true'
        cls.playwright = sync_playwright().start()
        try:
            cls.browser = cls.launch()
        except BaseException:
            # tearDownClass does not run when setUpClass fails, and a Playwright left running fails the classes after this one.
            cls.stop_playwright()
            raise

    @classmethod
    def launch(cls):
        try:
            return getattr(cls.playwright, cls.engine).launch()
        except Exception:
            if cls.engine != 'chromium':
                raise
            return cls.playwright.chromium.launch(executable_path='/opt/pw-browsers/chromium')

    @classmethod
    def stop_playwright(cls):
        cls.playwright.stop()
        if cls.async_unsafe is None:
            os.environ.pop('DJANGO_ALLOW_ASYNC_UNSAFE', None)
        else:
            os.environ['DJANGO_ALLOW_ASYNC_UNSAFE'] = cls.async_unsafe

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.stop_playwright()
        super().tearDownClass()

    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix='maison-browser-')
        self.addCleanup(directory.cleanup)
        override = override_settings(MEDIA_ROOT=directory.name, LOCAL=True, MAISON_LOCAL_FIXTURES=True)
        override.enable()
        self.addCleanup(override.disable)
        call_command('seed_local_pilot', stdout=io.StringIO())

    def open(self, width=1280, height=900, **options):
        """A new browser at this size, still and without a service worker. A script error on its page fails the test."""
        context = self.browser.new_context(base_url=self.live_server_url, viewport={'width': width, 'height': height},
                                           reduced_motion='reduce', service_workers='block', **options)
        errors = []
        self.addCleanup(lambda: self.assertEqual(errors, [], 'the page reported script errors'))
        self.addCleanup(context.close)
        page = context.new_page()
        page.set_default_timeout(15000)
        page.on('pageerror', lambda error: errors.append(str(error)))
        return context, page

    def sign_in(self, page):
        """A verified member, signed in through the real API so the session is bound to a device."""
        member = get_user_model().objects.create_user('browser-member@example.test', PASSWORD, is_verified=True)
        page.goto('/en/')
        status = page.evaluate("""async ([email, password]) => {
            const session = await (await fetch('/api/v1/session', {cache: 'no-store'})).json();
            return (await fetch('/api/v1/auth/login', {method: 'POST', headers: {'Content-Type': 'application/json', 'X-CSRFToken': session.csrf_token},
              body: JSON.stringify({email, password, password_purpose_consent: true, password_purpose_version: 'password-account-v1'})})).status;
        }""", [member.email, PASSWORD])
        self.assertEqual(status, 200)
        return member
