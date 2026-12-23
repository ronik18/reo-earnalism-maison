"""Earnalism's own accounts in a browser, on a desktop screen and a phone, with the addresses the site ships with
(contracts/social-links.json): seen where the design puts them, named for a screen reader, big enough to tap and
reachable by keyboard. No link is followed.

Run: ``python manage.py test integration_tests.test_tt_social`` after ``npm run build``.
"""
import json

from django.conf import settings
from django.test import override_settings
from playwright.sync_api import expect

from integration_tests.browser import BrowserTestCase

PROFILES = json.loads((settings.BASE_DIR / "skills/earnalism-video/references/SOCIAL_BRAND.json").read_text(encoding="utf-8"))["profiles"]
NAMES = {"youtube": "YouTube", "instagram": "Instagram", "facebook": "Facebook", "x": "X", "linkedin": "LinkedIn", "threads": "Threads"}
NEW_TAB = "(opens in a new tab)"
# The box of every account link of one place, read in one step so that all are at the same scroll position, and in page
# coordinates.
BOXES = """links => links.map(link => { const box = link.getBoundingClientRect();
    return [link.getAttribute('href'), {x: box.x + scrollX, y: box.y + scrollY, width: box.width, height: box.height}]; })"""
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
            anchors = container.locator('a[target="_blank"]')
            self.assertEqual(anchors.count(), len(NAMES), place)
            for key, name in names.items():
                with self.subTest(width=width, place=place, network=key):
                    link = container.get_by_role("link", name=name, exact=True)
                    self.assertEqual(link.count(), 1, f"no one link called {name!r}")
                    self.assertEqual(link.get_attribute("href"), PROFILES[key])
                    self.assertEqual(link.get_attribute("target"), "_blank")
                    self.assertIn("noopener", link.get_attribute("rel").split())
                    link.click(trial=True)  # visible, and nothing lies over it
            # A trial click may scroll, so the boxes are measured only after all of them, and together.
            measured = anchors.evaluate_all(BOXES)
            self.assertEqual(sorted(url for url, _ in measured), sorted(PROFILES[key] for key in NAMES), place)
            boxes = [box for _, box in measured]
            for box in boxes:
                self.assertGreaterEqual(min(box["width"], box["height"]), 44, f"{place}: {box}")
                self.assertGreaterEqual(box["x"], 0, f"{place}: {box}")
                self.assertLessEqual(box["x"] + box["width"], width, f"{place}: {box}")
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

    def test_the_strip_steps_aside_while_the_same_six_links_are_on_screen(self):
        """Owner, 23 December 2026: the strip and the follow section together looked redundant."""
        for width, height, touch in ((1440, 900, False), (390, 844, True)):
            _, page = self.open(width, height, has_touch=touch, is_mobile=touch)
            strip = page.locator(".tt-strip")
            with self.subTest(width=width):
                page.goto("/en/")
                expect(strip).to_be_visible()
                page.locator("#tt-follow ul").evaluate("node => node.scrollIntoView({block: 'center', behavior: 'instant'})")
                expect(strip).to_be_hidden()
                page.locator("#tt-follow").evaluate("node => window.scrollTo({top: node.offsetTop - innerHeight - 100, behavior: 'instant'})")
                expect(strip).to_be_visible()
                for path in ("/en/", "/en/explore/"):
                    page.goto(path)
                    page.evaluate("window.scrollTo({top: document.documentElement.scrollHeight, behavior: 'instant'})")
                    expect(strip).to_be_hidden()
                    page.evaluate("window.scrollTo({top: 0, behavior: 'instant'})")
                    expect(strip).to_be_visible()

    def test_the_strip_stays_while_any_of_the_six_links_is_cut_off_or_covered(self):
        """A link half under the edge of the window, the tab bar or the mini player is not on screen."""
        # Puts the last footer link's foot this many pixels above the window's lower edge.
        place = """(node, gap) => window.scrollBy({top: node.getBoundingClientRect().bottom - innerHeight + gap, behavior: 'instant'})"""
        for width, height, touch, gap in ((1440, 900, False, -3), (390, 844, True, 10)):
            _, page = self.open(width, height, has_touch=touch, is_mobile=touch)
            strip = page.locator(".tt-strip")
            with self.subTest(width=width):
                page.goto("/en/explore/")
                page.locator(".tt-foot a[target='_blank']").last.evaluate(place, gap)
                page.wait_for_timeout(500)
                expect(strip).to_be_visible()
                page.locator(".tt-foot a[target='_blank']").last.evaluate(place, 80)
                expect(strip).to_be_hidden()
                # The player opens over the links without the page moving.
                # It is pinned over the window (fixed), or, in this design's mini player, stuck to its foot (sticky).
                for position in ("fixed", "sticky"):
                    page.locator("#persistent-media").evaluate(
                        """(node, position) => { if (!node.firstChild) node.append(document.createElement('div'));  // empty, not drawn
                            Object.assign(node.style, {position, left: '0', right: '0', bottom: '0', height: '420px', maxHeight: 'none'});
                            if (position === 'sticky') { document.body.append(node); window.scrollBy(0, -1); } }""", position)
                    with self.subTest(position=position):
                        expect(strip).to_be_visible()

    def test_a_player_that_is_part_of_the_page_does_not_hold_the_strip(self):
        """The full player on the audio page stands in the page's flow, so it covers none of the links below it."""
        for width, height, touch in ((1440, 900, False), (390, 844, True)):
            _, page = self.open(width, height, has_touch=touch, is_mobile=touch)
            with self.subTest(width=width):
                page.goto("/en/explore/")
                page.locator("#persistent-media").evaluate(
                    """node => { const story = document.createElement('div'); story.style.height = '1200px'; node.append(story);
                        Object.assign(node.style, {position: 'static', maxHeight: 'none'});
                        document.querySelector('.tt-foot').before(node);
                        window.scrollTo({top: document.documentElement.scrollHeight, behavior: 'instant'}); }""")
                expect(page.locator(".tt-strip")).to_be_hidden()

    def test_the_strip_leaves_no_empty_band_at_the_top_of_a_short_page(self):
        _, page = self.open(1440, 2600)
        page.goto("/en/explore/")
        page.wait_for_load_state("networkidle")
        self.assertEqual(page.evaluate("scrollY"), 0)
        self.assertTrue(page.locator(".tt-foot a[target='_blank']").last.evaluate("node => node.getBoundingClientRect().bottom < innerHeight"),
                        "the footer's links should be on screen for this test to mean anything")
        expect(page.locator(".tt-strip")).to_be_visible()

    def test_the_strip_stays_while_the_keyboard_is_in_it(self):
        _, page = self.open(1440, 900)
        page.goto("/en/")
        page.keyboard.press("Tab")
        page.keyboard.press("Tab")
        self.assertTrue(page.evaluate("!!document.activeElement.closest('.tt-strip')"), "Tab twice should reach a link of the strip")
        page.evaluate("window.scrollTo({top: document.documentElement.scrollHeight, behavior: 'instant'})")
        page.wait_for_timeout(500)
        expect(page.locator(".tt-strip")).to_be_visible()

    def test_a_phone_held_sideways_gives_the_strip_s_height_to_the_page(self):
        """Owner's decision, 23 December 2026: on a phone on its side the strip is left out. The links stay further down."""
        for width, height in ((740, 360), (844, 390), (932, 430)):
            _, page = self.open(width, height, has_touch=True, is_mobile=True)
            page.goto("/en/")
            with self.subTest(width=width, height=height):
                self.assertFalse(page.locator(".tt-strip").is_visible())
                for place in ("#tt-follow", ".tt-foot"):
                    self.assertEqual(page.locator(place).locator('a[target="_blank"]:visible').count(), len(NAMES), place)

    def test_the_strip_stays_upright_on_a_tablet_and_in_a_short_desktop_window(self):
        for width, height, touch in ((390, 844, True), (1180, 820, True), (1440, 390, False)):
            _, page = self.open(width, height, has_touch=touch, is_mobile=touch)
            page.goto("/en/")
            with self.subTest(width=width, height=height, touch=touch):
                self.assertTrue(page.locator(".tt-strip").is_visible())
