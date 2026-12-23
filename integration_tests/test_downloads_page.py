"""The downloads page and the offline page in a browser, with offline downloads off (as in production) and on. When they are
off the page says so, and does not ask the server for a list it would refuse (found by test_page_health, 23 December 2026)."""
from django.conf import settings
from django.test import override_settings
from playwright.sync_api import expect

from integration_tests.browser import BrowserTestCase
from web.i18n import STRINGS

PAGES = ("/en/vault/downloads/", "/en/offline/")
LICENSES = "/api/v1/me/downloads"


@override_settings(MAISON_DESIGN="tt")
class DownloadsPageTests(BrowserTestCase):
    def visit(self, page, url):
        """What the page says once it has loaded, and the answers to its requests for the member's licenses."""
        answers = []

        def note(response):
            if LICENSES in response.url:
                answers.append(response.status)
        page.on("response", note)
        page.goto(url)
        expect(page.locator(".downloads-panel")).to_have_attribute("aria-busy", "false")
        page.wait_for_load_state("networkidle")
        page.remove_listener("response", note)
        return page.locator(".downloads-panel > p[role=status]").inner_text(), answers

    def switched(self, on):
        return override_settings(FEATURES={**settings.FEATURES, "offline_text_audio": on})

    def test_a_member_is_told_when_downloads_are_off_and_the_server_is_not_asked(self):
        _, page = self.open()
        self.sign_in(page)
        with self.switched(False):
            for url in PAGES:
                with self.subTest(url=url):
                    self.assertEqual(self.visit(page, url), (STRINGS["download_unavailable"][0], []))
                    page.get_by_role("button", name=STRINGS["retry"][0]).click()
                    expect(page.locator(".downloads-panel > p[role=status]")).to_have_text(STRINGS["download_unavailable"][0])

    def test_the_notice_is_written_for_readers(self):
        english, bengali = STRINGS["download_unavailable"]
        self.assertEqual(english, "Offline downloads are not available yet.")
        self.assertEqual(bengali, "অফলাইনে ব্যবহারের জন্য ডাউনলোড এখনো চালু হয়নি।")

    def test_a_member_s_licenses_are_asked_for_when_downloads_are_on(self):
        _, page = self.open()
        self.sign_in(page)
        with self.switched(True):
            for url in PAGES:
                with self.subTest(url=url):
                    self.assertEqual(self.visit(page, url), ("", [200]))

    def test_a_guest_is_asked_to_sign_in_either_way(self):
        _, page = self.open()
        for on in (False, True):
            with self.subTest(on=on), self.switched(on):
                self.assertEqual(self.visit(page, "/en/offline/"), (STRINGS["sign_in_save"][0], []))
