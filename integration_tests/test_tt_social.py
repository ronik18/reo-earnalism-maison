"""Earnalism's own accounts in a browser, on a desktop screen and a phone, with the addresses the site ships with
(contracts/social-links.json): seen where the design puts them, named for a screen reader, big enough to tap and
reachable by keyboard. No link is followed.

Run: ``python manage.py test integration_tests.test_tt_social`` after ``npm run build``.
"""
import json

from django.conf import settings
from django.test import override_settings

from integration_tests.browser import BrowserTestCase

PROFILES = json.loads((settings.BASE_DIR / "skills/earnalism-video/references/SOCIAL_BRAND.json").read_text(encoding="utf-8"))["profiles"]
NAMES = {"youtube": "YouTube", "instagram": "Instagram", "facebook": "Facebook", "x": "X", "linkedin": "LinkedIn", "threads": "Threads"}
NEW_TAB = "(opens in a new tab)"
# Each place that shows the accounts, and what it calls the link to each of them.
PLACES = {
    ".tt-follow": {key: f"Subscribe to Earnalism on {name} {NEW_TAB}" if key == "youtube" else f"Earnalism on {name} {NEW_TAB}"
                   for key, name in NAMES.items()},
    "#tt-follow": {key: f"{name} {'Subscribe' if key == 'youtube' else 'Follow'} {NEW_TAB}" for key, name in NAMES.items()},
    ".tt-foot": {key: f"{name} {NEW_TAB}" for key, name in NAMES.items()},
}


@override_settings(MAISON_DESIGN="tt")
class SocialLinkBrowserTests(BrowserTestCase):
    def assert_accounts(self, width, height):
        _, page = self.open(width, height)
        page.goto("/en/")
        for place, names in PLACES.items():
            container = page.locator(place)
            self.assertEqual(container.locator('a[target="_blank"]').count(), len(NAMES), place)
            boxes = []
            for key, name in names.items():
                with self.subTest(width=width, place=place, network=key):
                    link = container.get_by_role("link", name=name, exact=True)
                    self.assertEqual(link.count(), 1, f"no one link called {name!r}")
                    self.assertEqual(link.get_attribute("href"), PROFILES[key])
                    self.assertEqual(link.get_attribute("target"), "_blank")
                    self.assertIn("noopener", link.get_attribute("rel").split())
                    link.click(trial=True)  # visible, and nothing lies over it
                    box = link.bounding_box()
                    self.assertGreaterEqual(min(box["width"], box["height"]), 44, box)
                    self.assertGreaterEqual(box["x"], 0, box)
                    self.assertLessEqual(box["x"] + box["width"], width, box)
                    boxes.append(box)
            for number, one in enumerate(boxes):
                for other in boxes[number + 1:]:
                    self.assertTrue(one["x"] + one["width"] <= other["x"] or other["x"] + other["width"] <= one["x"]
                                    or one["y"] + one["height"] <= other["y"] or other["y"] + other["height"] <= one["y"],
                                    f"two links of {place} overlap: {one} {other}")
        self.assert_keyboard_reaches_all(page)

    def assert_keyboard_reaches_all(self, page):
        """Tab goes from the top of the page through every one of the eighteen links."""
        page.goto("/en/")
        wanted = {(place, PROFILES[key]) for place in PLACES for key in NAMES}
        reached = set()
        for _ in range(250):
            page.keyboard.press("Tab")
            found = page.evaluate("""places => { const node = document.activeElement;
                const place = places.find(selector => node.closest(selector));
                return place && node.target === '_blank' ? [place, node.getAttribute('href')] : null; }""", list(PLACES))
            if found:
                reached.add(tuple(found))
                if reached == wanted:
                    break
        self.assertEqual(wanted - reached, set(), "not reached with the Tab key")

    def test_on_a_desktop_screen(self):
        self.assert_accounts(1440, 900)

    def test_on_a_phone(self):
        self.assert_accounts(390, 844)
