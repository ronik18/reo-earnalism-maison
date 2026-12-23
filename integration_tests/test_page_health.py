"""Every page of the Thread and Tongues design in a real browser, served as production serves it (production_like.py), on a
phone (390x844, touch) and a desktop screen (1440x900): it answers as it should, has one h1, breaks no rule of the security
policy, logs no error, does not scroll sideways, loads every picture, paints every book cover, and has an install manifest
the browser can read.

Written after 23 December 2026, when standing covers were blank in Safari's engine and the manifest was refused on every
page while all tests passed: CI had Chromium only, with static files on the site's own origin.

The pages are those of web.tt_testing.seed_whole_site; a route that is neither there nor in NOT_A_PAGE fails. Each is opened
as the reader it is listed for, and the pages a guest is sent away from are opened as a member too.

Run: ``npm run build``, then ``MAISON_BROWSER_ENGINES=chromium,firefox,webkit python manage.py test
integration_tests.test_page_health`` (Chromium alone when the variable is not set). An engine that is named but not
installed fails. ffmpeg makes the narration.
"""
import io
import tempfile
import unittest
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import override_settings
from PIL import Image

from integration_tests.production_like import ProductionLikeTestCase, chosen_engines
from integration_tests.test_read_listen import tone
from web.test_tt_site import NOT_A_PAGE
from web.tt_testing import seed_whole_site
from web.urls import urlpatterns

SIZES = {"phone": (390, 844, True), "desktop": (1440, 900, False)}
SECONDS = 60
# Pages that say something is gone or was not found (web.test_tt_site); every other page answers 200.
STATUS = {"clips": 410, "practice": 410, "gifts": 410, "guardian-guidance": 404, "system-state": 404}
# A guest who opens one of these is sent on to sign in.
MEMBERS_ONLY = ("track", "lesson", "question")
# Pages whose fixtures put a book cover on them, so that a page which lost its covers cannot pass by having none to check.
WITH_COVERS = {"home", "explore", "collection", "title", "series-detail", "play", "play-unit", "vault", "personal-list"}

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
    const box = cover.getBoundingClientRect();
    return {x: box.x + box.width / 4, y: box.y + box.height / 4, width: box.width / 2, height: box.height / 2};
}"""


def variation(picture):
    """How far apart the lightest and darkest parts of a picture are, 0 to 255, in the colour that differs most. The picture
    is averaged down to 4x6 parts first, so a grain or a thin line on a blank cover does not count."""
    parts = Image.open(io.BytesIO(picture)).convert("RGB").resize((4, 6), Image.Resampling.BOX)
    return max(high - low for low, high in parts.getextrema())


# Reading and listening are free in production (docs/PROJECT_STATE.md), which also sends a guest on MEMBERS_ONLY to sign in.
@override_settings(MAISON_DESIGN="tt", FREE_ACCESS_ENABLED=True, FEATURES={**settings.FEATURES, "audio": True, "email_link": True})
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
        """(how many covers were looked at, the ones that are one flat colour on the screen)"""
        seen, blank = 0, []
        for cover in page.locator(COVERS).element_handles():
            area = cover.evaluate(MIDDLE)
            if area:
                seen += 1
                found = variation(page.screenshot(clip=area))
                if found < 12:
                    blank.append(f"{cover.evaluate('cover => cover.parentElement.className')} varies by {found}: {area}")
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

    def check(self, page, faults, route, role, url):
        answer = page.goto(url)
        page.wait_for_load_state("networkidle")
        self.assertEqual(answer.status, STATUS.get(route, 200))
        landed = page.evaluate("location.pathname")
        if role == "guest" and route in MEMBERS_ONLY:
            self.assertEqual(landed, "/en/sign-in/")
        elif route == "reader-start":
            self.assertRegex(landed, rf"^{url}[-0-9a-f]+/$")
        else:
            self.assertEqual(landed, url.split("?")[0])
        self.assertEqual(page.locator("h1").count(), 1, "h1 elements")
        self.assertEqual(page.evaluate(SIDEWAYS), [], "sideways scroll")
        self.assertEqual(page.evaluate(LOAD_PICTURES), [], "pictures that did not load")
        seen, blank = self.blank_covers(page)
        self.assertEqual(blank, [], "covers that are not painted")
        self.assertEqual(seen > 0, route in WITH_COVERS, f"{seen} covers shown")
        self.read_manifest(page)
        self.assertEqual(faults, [])

    def check_every_page(self, size):
        width, height, touch = SIZES[size]
        contexts = {role: self.visitor(width, height, touch, self.people.get(role)) for role in ("guest", "member", "reviewer")}
        for route, (listed, url) in self.addresses.items():
            for role in (listed, "member") if route in MEMBERS_ONLY else (listed,):
                with self.subTest(engine=self.engine, size=size, route=route, role=role):
                    page, faults = self.watched(contexts[role])
                    try:
                        self.check(page, faults, route, role, url)
                    except AssertionError as error:
                        # What the browser itself reported usually explains the failure.
                        raise AssertionError(f"{error}\nreported by the browser: {faults}") from None
                    finally:
                        page.close()

    def test_every_route_is_checked_or_is_not_a_page(self):
        self.assertEqual(set(self.addresses) | set(NOT_A_PAGE), {pattern.name for pattern in urlpatterns if pattern.name})
        self.assertLessEqual(WITH_COVERS | set(MEMBERS_ONLY) | set(STATUS), set(self.addresses))

    def test_every_page_on_a_phone(self):
        self.check_every_page("phone")

    def test_every_page_on_a_desktop(self):
        self.check_every_page("desktop")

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
