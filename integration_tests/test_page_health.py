"""The pages of the Thread and Tongues design in a real browser, served as production serves it (production_like.py), on a
phone (390x844, touch) and a desktop screen (1440x900): each answers as it should, has one h1, breaks no rule of the security
policy, logs no error, does not scroll sideways, loads every picture, paints every book cover, and has an install manifest
the browser can read.

Written after 23 December 2026, when standing covers were blank in Safari's engine and the manifest was refused on every
page while all tests passed: CI had Chromium only, with static files on the site's own origin.

The pages are those of web.tt_testing.seed_whole_site; a route that is neither there nor in NOT_A_PAGE fails. Each is opened
as the reader it is listed for. That is done with free access off, as in production since it ended (docs/PROJECT_STATE.md,
section 4b), and for a reader who asks for less motion. Besides, the pages that free access changes are opened with it on,
and the pages of MOVING on a desktop with motion allowed: only then does the reader open as a book, with its cover.

Not covered:
- the addresses in Bengali, the Bengali editions' own pages, very long titles and other sizes of screen;
- a guest's page as a member sees it, except where free access sends the guest away; the page for closed regions;
- anything done on a page: turning, playing, saving, signing in, paying. The pages are only opened;
- the reader's book on a phone, its inner pages, and motion on any page not in MOVING;
- films, and whether sound plays;
- the service worker (it is blocked), so nothing about offline reading or an actual install;
- accessibility beyond the one h1 (e2e/local/tt-pages.spec.mjs has axe, but does not run in CI);
- what only production has: https, the CDN, books in R2, and the payment and video hosts in the security policy;
- the bf design, and real Safari: WebKit here is Playwright's.

Run: ``npm run build``, then ``MAISON_BROWSER_ENGINES=chromium,firefox,webkit python manage.py test
integration_tests.test_page_health`` (Chromium alone when the variable is not set). An engine that is named but not
installed fails. ffmpeg makes the narration.
"""
import io
import os
import re
import tempfile
import time
import unittest
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import override_settings
from PIL import Image, ImageChops

from integration_tests.production_like import ProductionLikeTestCase, chosen_engines
from integration_tests.test_read_listen import tone
from web.test_tt_site import NOT_A_PAGE
from web.tt_testing import seed_whole_site
from web.urls import urlpatterns

SIZES = {"phone": (390, 844, True), "desktop": (1440, 900, False)}
SECONDS = 60
# Pages that say something is gone or was not found (web.test_tt_site); every other page answers 200.
STATUS = {"clips": 410, "practice": 410, "gifts": 410, "guardian-guidance": 404, "system-state": 404}
# With free access on, a guest who opens one of these is sent on to sign in; with it off they are open to a guest.
MEMBERS_ONLY = ("track", "lesson", "question")
# Pages whose fixtures put a book cover on them, so that a page which lost its covers cannot pass by having none to check.
WITH_COVERS = {"home", "explore", "collection", "title", "series-detail", "play", "play-unit", "vault", "personal-list"}
# What is opened with free access on as well: the pages that read the setting (web/views.py, learning/services.py).
FREE_ACCESS = ("home", "explore", "title", "learn", "pass", "checkout", "play", *MEMBERS_ONLY)
# What is opened with motion allowed as well: the reader, which is then a book, and the pages whose covers move.
MOVING = ("home", "explore", "title", "reader-start", "reader")

LOAD_PICTURES = """async () => {
    const pictures = [...document.images];
    for (const picture of pictures) picture.loading = 'eager';
    await Promise.race([Promise.all(pictures.map(picture => picture.decode().catch(() => {}))), new Promise(done => setTimeout(done, 10000))]);
    return pictures.filter(picture => !picture.complete || !picture.naturalWidth).map(picture => picture.currentSrc || picture.src);
}"""
SIDEWAYS = """() => {
    const width = document.documentElement.clientWidth, wide = document.documentElement.scrollWidth - width;
    return wide <= 0 ? [] : [`${wide}px too wide`, ...[...document.querySelectorAll('body *')].filter(element => element.getBoundingClientRect().right > width + 1)
        .slice(0, 5).map(element => `${element.tagName}.${element.getAttribute('class')}`)];
}"""
COVERS = "img[src*='/api/v1/content/covers/']"
# Brings a cover to the middle of the screen and gives the middle half of its area. That leaves out the edges, where a turned
# book shows its pages and what is behind it: a blank cover would seem to vary there. null: not shown at all.
MIDDLE = """async cover => {
    if (!cover.checkVisibility({opacityProperty: true, visibilityProperty: true})) return null;
    cover.scrollIntoView({block: 'center', inline: 'center', behavior: 'instant'});
    await new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)));
    // A page that moves is looked at once it has come to rest; what goes on for ever is not waited for.
    await Promise.race([new Promise(done => setTimeout(done, 5000)), Promise.all(document.getAnimations()
        .filter(animation => animation.effect.getComputedTiming().endTime < Infinity).map(animation => animation.finished.catch(() => {})))]);
    const box = cover.getBoundingClientRect();
    return {x: box.x + box.width / 4, y: box.y + box.height / 4, width: box.width / 2, height: box.height / 2};
}"""


HIDE = "cover => { cover.style.setProperty('transition', 'none', 'important'); cover.style.setProperty('visibility', 'hidden', 'important'); }"
SHOW = "cover => { cover.style.removeProperty('visibility'); cover.style.removeProperty('transition'); }"
# WebKit takes a screenshot by repainting the page flat, so on the reader's 3D book it paints the side of a leaf that faces
# away over the side that faces the reader. The screen does not, so those sides are hidden while the covers are looked at.
AWAY = """hide => document.querySelectorAll('.rd-leaf').forEach(leaf => {
    const face = leaf.querySelector(leaf.style.transform.includes('-180deg') ? '.rd-face.front' : '.rd-face.back');
    if (face) face.style.visibility = hide ? 'hidden' : '';
})"""
LEAST = 12  # of 255, for both measures; the picture of the fixtures gives about 40 or more, a covered one 0 from the picture


def parts(picture):
    """A picture averaged down to 4x6 parts, so that a grain or a thin line on a blank cover does not count."""
    return Image.open(io.BytesIO(picture)).convert("RGB").resize((4, 6), Image.Resampling.BOX)


def variation(picture):
    """How far apart the lightest and darkest parts of a picture are, 0 to 255, in the colour that differs most."""
    return max(high - low for low, high in picture.getextrema())


def keep_what_was_seen(page, place, shown, without):
    """For someone to look at after a CI run: the page, and the cover's middle with and without its picture."""
    folder = os.getenv("MAISON_FAILURE_SHOTS")
    if not folder:
        return
    Path(folder).mkdir(parents=True, exist_ok=True)
    name = f"{page.context.browser.browser_type.name}-{re.sub(r'[^a-z0-9]+', '-', place.lower())}-{time.monotonic_ns()}"
    page.screenshot(path=Path(folder) / f"{name}-page.png")
    (Path(folder) / f"{name}-shown.png").write_bytes(shown)
    (Path(folder) / f"{name}-without.png").write_bytes(without)


@override_settings(MAISON_DESIGN="tt", FREE_ACCESS_ENABLED=False, FEATURES={**settings.FEATURES, "audio": True, "email_link": True})
class PageHealthTests(ProductionLikeTestCase):
    """Run once for each engine: see load_tests at the end."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        with tempfile.TemporaryDirectory(prefix="maison-page-health-") as folder:
            cls.narration = tone(Path(folder) / "tone.mp3", SECONDS)

    def setUp(self):
        super().setUp()
        users = get_user_model().objects
        self.people = {role: users.create_user(f"{role}@example.test", "Local-Site-2026-xq", is_verified=True) for role in ("member", "reviewer")}
        self.addresses = seed_whole_site(self.people["member"], self.people["reviewer"], self.narration, SECONDS)

    def blank_covers(self, page):
        """(where the covers looked at are, the ones that are not painted on the screen). A painted cover is not one flat
        colour, and the screen changes when its picture is taken away: a sheen on a blank cover varies too, but stays."""
        seen, blank = [], []
        if self.engine == "webkit":
            page.evaluate(AWAY, True)
        for cover in page.locator(COVERS).element_handles():
            area = cover.evaluate(MIDDLE)
            if area:
                place = cover.evaluate("cover => cover.parentElement.className")
                seen.append(place)
                first = page.screenshot(clip=area)
                shown = parts(first)
                cover.evaluate(HIDE)
                second = page.screenshot(clip=area)
                without = parts(second)
                cover.evaluate(SHOW)
                varies, owed = variation(shown), variation(ImageChops.difference(shown, without))
                if min(varies, owed) < LEAST:
                    blank.append(f"{place} varies by {varies}, {owed} of it from the picture: {area}")
                    keep_what_was_seen(page, place, first, second)
        if self.engine == "webkit":
            page.evaluate(AWAY, False)
        return seen, blank

    def read_manifest(self, page):
        """The manifest as this page's browser reads it. Chromium is also made to load it the way an install does; the
        others do not load it in a test, so there its origin and a plain request have to do."""
        link = page.locator('link[rel="manifest"]')
        self.assertEqual(link.count(), 1)
        address = link.evaluate("link => link.href")
        if self.engine == "chromium":
            read = page.context.new_cdp_session(page).send("Page.getAppManifest")
            page.wait_for_timeout(50)  # a refusal is told to the page just after
        self.assertEqual(address, self.live_server_url + "/site.webmanifest")
        if self.engine == "chromium":
            self.assertEqual((read["url"], read["errors"]), (address, []))
            self.assertTrue(read.get("data"), "the browser read no manifest")
        manifest = page.evaluate("async address => (await fetch(address)).json()", address)
        self.assertEqual(manifest["name"], "Earnalism")
        self.assertTrue(manifest["icons"])

    def check(self, page, faults, route, role, url, book=False):
        answer = page.goto(url)
        page.wait_for_load_state("networkidle")
        self.assertEqual(answer.status, STATUS.get(route, 200))
        landed = page.evaluate("location.pathname")
        if role == "guest" and route in MEMBERS_ONLY and settings.FREE_ACCESS_ENABLED:
            self.assertEqual(landed, "/en/sign-in/")
        elif route == "reader-start":
            self.assertRegex(landed, rf"^{url}[-0-9a-f]+/$")
        else:
            self.assertEqual(landed, url.split("?")[0])
        self.assertEqual(page.locator("h1").count(), 1, "h1 elements")
        self.assertEqual(page.evaluate(SIDEWAYS), [], "sideways scroll")
        self.assertEqual(page.evaluate(LOAD_PICTURES), [], "pictures that did not load")
        self.read_manifest(page)
        page.wait_for_timeout(50)  # a fault is told to the test just after it happens
        # Asked before any screenshot: to take one, Playwright adds a style in WebKit, which the policy rightly refuses.
        self.assertEqual(faults, [])
        seen, blank = self.blank_covers(page)
        self.assertEqual(blank, [], "covers that are not painted")
        self.assertEqual(bool(seen), route in WITH_COVERS or book, f"covers shown: {seen}")
        if book:
            self.assertEqual(len([place for place in seen if "rd-cover" in place]), 1, f"the reader is not open as a book: {seen}")
        if self.engine != "webkit":
            self.assertEqual(faults, [])

    def check_pages(self, size, routes=None, motion=False):
        width, height, touch = SIZES[size]
        contexts = {role: self.visitor(width, height, touch, self.people.get(role), motion) for role in ("guest", "member", "reviewer")}
        for route in routes or self.addresses:
            listed, url = self.addresses[route]
            for role in (listed, "member") if route in MEMBERS_ONLY and settings.FREE_ACCESS_ENABLED else (listed,):
                with self.subTest(engine=self.engine, size=size, route=route, role=role):
                    page, faults = self.watched(contexts[role])
                    try:
                        self.check(page, faults, route, role, url, book=motion and route in ("reader", "reader-start"))
                    except AssertionError as error:
                        # What the browser itself reported usually explains the failure.
                        raise AssertionError(f"{error}\nreported by the browser: {faults}") from None
                    finally:
                        page.close()

    def test_every_route_is_checked_or_is_not_a_page(self):
        self.assertEqual(set(self.addresses) | set(NOT_A_PAGE), {pattern.name for pattern in urlpatterns if pattern.name})
        self.assertLessEqual(WITH_COVERS | set(FREE_ACCESS) | set(MOVING) | set(STATUS), set(self.addresses))

    def test_every_page_on_a_phone(self):
        self.check_pages("phone")

    def test_every_page_on_a_desktop(self):
        self.check_pages("desktop")

    @override_settings(FREE_ACCESS_ENABLED=True)
    def test_the_pages_that_free_access_changes(self):
        for size in SIZES:
            self.check_pages(size, FREE_ACCESS)

    def test_the_pages_that_move_on_a_desktop(self):
        self.check_pages("desktop", MOVING, motion=True)

    def test_turning_a_page_of_the_book_shows_it(self):
        """Which leaf the browser puts on top, on each side of the open book, as a tap there would find it."""
        # A short, narrow window makes small pages, so that the sample story fills three leaves: two piled on one side.
        page, _ = self.watched(self.visitor(960, 520, False, motion=True))
        page.goto(self.addresses["reader-start"][1])
        page.wait_for_load_state("networkidle")
        leaves = page.locator(".rd-leaf").count()
        self.assertGreaterEqual(leaves, 3, "too few leaves to tell their order apart")
        on_top = """() => { const leaf = document.querySelector('.rd-leaf');
            const middle = document.querySelector('.rd-book').getBoundingClientRect(), y = middle.top + middle.height / 2;
            const at = x => { const found = document.elementFromPoint(x, y), held = found && found.closest('.rd-leaf');
                return held ? Number(held.dataset.i) : String(found && found.className); };
            return [at(middle.left + middle.width / 2 - leaf.offsetWidth / 2), at(middle.left + middle.width / 2 + leaf.offsetWidth / 2)]; }"""
        turns = min(3, leaves - 1)
        for key, turned in [*(("ArrowRight", n) for n in range(1, turns + 1)), *(("ArrowLeft", n) for n in range(turns - 1, 0, -1))]:
            with self.subTest(key=key, turned=turned):
                page.keyboard.press(key)
                page.wait_for_timeout(1300)  # longer than a turn
                self.assertEqual(page.evaluate(on_top), [turned - 1, turned])

    # The checks themselves, on the faults they are here for.

    def test_a_manifest_on_the_asset_host_is_caught(self):
        page, faults = self.watched(self.visitor(*SIZES["desktop"]))
        page.goto("/en/")
        page.wait_for_load_state("networkidle")
        self.assertEqual(faults, [])
        page.evaluate("address => { document.querySelector('link[rel=manifest]').href = address; }", settings.STATIC_URL + "maison/icons/site.webmanifest")
        with self.assertRaises(AssertionError):
            self.read_manifest(page)
        if self.engine == "chromium":
            self.assertTrue([fault for fault in faults if fault.startswith("policy: manifest-src refused")], faults)

    def test_a_board_painted_over_a_standing_cover_is_caught(self):
        """What Safari's engine drew on 23 December 2026, made here in any engine by lifting the back board over the picture."""
        for size in SIZES:
            with self.subTest(size=size):
                page, _ = self.watched(self.visitor(*SIZES[size]))
                page.goto(self.addresses["title"][1])
                page.wait_for_load_state("networkidle")
                page.evaluate(LOAD_PICTURES)
                self.assertEqual(self.blank_covers(page)[1], [])
                page.evaluate("""() => { const sheet = new CSSStyleSheet();
                    sheet.replaceSync('.tt-book3__body::after{z-index:9!important;transform:translateZ(16px)!important}');
                    document.adoptedStyleSheets = [sheet]; }""")
                blank = self.blank_covers(page)[1]
                self.assertEqual(len(blank), 1, blank)
                self.assertIn("tt-book3__body", blank[0])

    def test_a_blank_cover_on_the_reader_s_book_is_caught(self):
        """The sheen over the reader's cover varies by itself, so here the picture's own share has to be what is missed."""
        page, _ = self.watched(self.visitor(*SIZES["desktop"], motion=True))
        page.goto(self.addresses["reader"][1])
        page.wait_for_load_state("networkidle")
        page.evaluate(LOAD_PICTURES)
        self.assertEqual(self.blank_covers(page)[1], [])
        page.evaluate("""() => { const sheet = new CSSStyleSheet();
            sheet.replaceSync('.rd-cover::before{content:"";position:absolute;inset:0;background:#2A0B14}');
            document.adoptedStyleSheets = [sheet]; }""")
        blank = self.blank_covers(page)[1]
        self.assertEqual(len(blank), 1, blank)
        self.assertIn("rd-cover", blank[0])

    def test_static_files_come_only_from_the_asset_host(self):
        context = self.visitor(*SIZES["desktop"])
        path = "/maison/tt/tt.css"
        self.assertEqual(context.request.get(settings.STATIC_URL.rstrip("/") + path).status, 200)
        self.assertEqual(context.request.get("/static" + path).status, 404)
        policy = context.request.get("/en/").headers["content-security-policy"]
        self.assertIn(f"style-src 'self' {self.asset_origin};", policy)
        self.assertNotIn("unsafe", policy)


def load_tests(loader, standard_tests, pattern):
    suite = unittest.TestSuite()
    for engine in chosen_engines():
        name = f"PageHealth{engine.title()}Tests"
        case = type(name, (PageHealthTests,), {"engine": engine, "__module__": __name__, "__qualname__": name})
        suite.addTests(loader.loadTestsFromTestCase(case))
    return suite
