"""The help and system pages of the Thread and Tongues design: the legal texts word for word, each error with its present
words and one action, the offline page from what the service worker keeps, and the page for closed regions."""
import json
import re
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.db import OperationalError
from django.http import HttpResponse
from django.template.loader import render_to_string
from django.test import Client, RequestFactory, SimpleTestCase, override_settings
from django.utils.functional import SimpleLazyObject

from operations.middleware import OriginMiddleware

from .i18n import STRINGS, catalogue
from .test_tt_account import _MainOutline, bootstraps, island_scripts
from .test_tt_library import main, words
from .test_tt_shell import motion_offences
from .test_tt_thread import colour_offences
from .tt_testing import TTPageCase
from .views import error_page, server_error, service_worker

STATIC = Path(settings.BASE_DIR) / "static/maison/tt"
SIX = ("IN", "US", "GB", "SG", "PH", "TH")
MISSING = "/en/titles/00000000-0000-4000-8000-000000000000/"
LEGAL = (("/en/privacy/", "privacy.html", 200), ("/en/terms/", "terms.html", 200), ("/en/refunds/", "terms.html", 200))
# The wording of the notices depends on these: the qualification notice, free access, and paid plans in all six regions.
SCOPES = ({}, {"INDIA_FIRST_LAUNCH_ENABLED": True, "FREE_ACCESS_ENABLED": True, "MAISON_SERVICE_TERRITORIES": ("IN",)},
          {"INDIA_FIRST_LAUNCH_ENABLED": True, "FREE_ACCESS_ENABLED": False, "MAISON_SERVICE_TERRITORIES": SIX,
           "EARNALISM_PUBLIC_GRIEVANCE_OFFICER_NAME": "A Named Officer"})
SUPPORT = ("", "configured@example.test")


class _HelpOutline(_MainOutline):
    """<main> in order, without the list of headings and without the anchors it needs, which the tests check on their own."""

    def handle_starttag(self, tag, attrs):
        given = dict(attrs)
        if "tt-hp-toc" in (given.get("class") or "").split():
            attrs = [("class", "tt-au-side")]
        elif tag == "h2" and (given.get("id") or "").startswith("s-"):
            attrs = [(name, value) for name, value in attrs if name != "id"]
        super().handle_starttag(tag, attrs)


def without_list(html):
    return re.sub(r'<nav class="tt-hp-toc".*?</nav>', "", html, flags=re.S)


@override_settings(MAISON_DESIGN="tt")
class HelpCase(TTPageCase):
    def setUp(self):
        super().setUp()
        self.user = get_user_model().objects.create_user("tt-help@example.test", "Help-Passphrase-2026", is_verified=True)

    def same(self, url, template, user=None, status=200):
        """The tt page, after checking that it is the present page in all but looks."""
        old, new = self.both(url, user)
        self.assertIn(f"web/tt/{template}", self.tt_templates)
        self.assertEqual(self.bf_context["design"], "bf")
        self.compare(old, new)
        self.assert_parity(url, user, template=f"web/tt/{template}")
        return new

    def compare(self, old, new):
        self.assertEqual(len(re.findall("<h1", new)), 1)

        def mask(html):  # the support reference is the only thing that differs between two requests for one page
            return re.sub(r"<code>[^<]*</code>", "<code>REFERENCE</code>", html)
        self.assertEqual(_HelpOutline(main(mask(old))).items, _HelpOutline(main(mask(new))).items)
        self.assertEqual(words(main(mask(old))), words(without_list(main(mask(new)))))
        self.assertEqual(re.findall("<title>.*?</title>", old), re.findall("<title>.*?</title>", new))
        boots = [bootstraps(html) for html in (old, new)]
        self.assertEqual(*boots)
        self.assertEqual(island_scripts(old), island_scripts(new))
        self.assert_policy_clean(new)


class LegalPageTests(HelpCase):
    def test_every_word_heading_and_link_is_the_present_one(self):
        for scope in SCOPES:
            for url, template, _ in LEGAL:
                for user in (None, self.user):
                    with self.subTest(url=url, scope=scope, member=bool(user)), override_settings(**scope):
                        html = main(self.same(url, template, user))
                        for section in self.bf_context["legal_sections"]:
                            self.assertIn(words(section["body"]), words(html).replace("&#x27;", "'").replace("&quot;", '"').replace("&amp;", "&"))

    def test_the_list_is_made_of_the_headings_on_the_page(self):
        for scope in SCOPES:
            for url, template, _ in LEGAL:
                with self.subTest(url=url, scope=scope), override_settings(**scope):
                    html = main(self.client.get(url).content.decode())
                    headings = re.findall(r'<h2 class="tt-h3" id="([^"]+)">([^<]+)</h2>', html)
                    self.assertEqual(len(headings), len(re.findall("<h2", html)))
                    self.assertEqual(len(headings), len({name for name, _ in headings}), "each anchor is there once")
                    listed = re.search(r'<nav class="tt-hp-toc" aria-labelledby="toc-heading">(.*?)</nav>', html, re.S)[1]
                    self.assertEqual(re.findall(r'<a href="#([^"]+)">([^<]+)</a>', listed), headings)
                    self.assertEqual(words(re.search(r'<p[^>]*id="toc-heading">.*?</p>', listed)[0]), STRINGS["tt_on_this_page"][0])

    def test_visit_counting_keeps_its_control(self):
        html = main(self.same("/en/privacy/", "privacy.html"))
        section = html[html.index(">Visit counting</h2>"):]
        section = section[:section.index("</section>")]
        self.assertRegex(section, r'<button type="button" id="funnel-opt-out" aria-pressed="false" [^>]*aria-controls="funnel-opt-out-status">Don\'t count my visits</button>')
        self.assertRegex(section, r'<p id="funnel-opt-out-status" role="status"[^>]*></p>')

    def test_contact_is_the_present_page_with_and_without_its_form(self):
        for support in SUPPORT:
            for scope in SCOPES:
                for user in (None, self.user):
                    with self.subTest(support=support, scope=scope, member=bool(user)), override_settings(SUPPORT_EMAIL=support, **scope):
                        html = self.same("/en/contact/", "contact.html", user)
                        self.assertEqual("support" in island_scripts(html), bool(support))
                        self.assertEqual(main(html).count('<div id="support-island"></div>'), int(bool(support)))
                        self.assertEqual("The contact form is for adults 18 or older." in main(html), bool(support))
                        self.assertEqual("The contact form is unavailable." in main(html), not support)

    def test_no_word_of_the_boards_samples_is_shown(self):
        for url in ("/en/privacy/", "/en/terms/", "/en/refunds/", "/en/contact/", "/en/offline/", MISSING):
            html = self.client.get(url).content.decode()
            for sample in ("Plain answers", "Still stuck", "a person will answer", "slipped its knot", "thread is resting"):
                self.assertNotIn(sample, html, url)


class ErrorPageTests(HelpCase):
    KEYS = {"not_found": "not_found", "access_denied": "not_authorized", "region_unavailable": "not_authorized", "token_used": "token_expired",
            "unverified_email": "email_unverified", "certificate_unavailable": "badge_unavailable", "not_available": "not_available",
            "rate_limited": "rate_limited", "never_heard_of": "error", "error": "error"}

    def answer(self, code, design, user, method="get"):
        request = getattr(RequestFactory(), method)("/en/vault/?tab=lists")
        request.user, request.request_id = user, "reference-1"
        request.resolver_match = SimpleNamespace(url_name="vault")
        with override_settings(MAISON_DESIGN=design):
            return error_page(request, "en", code, 409).content.decode()

    def test_each_error_shows_its_present_title_and_text_with_one_action(self):
        for code, key in self.KEYS.items():
            for user in (AnonymousUser(), self.user):
                for method in ("get", "post"):
                    with self.subTest(code=code, member=user.is_authenticated, method=method):
                        old, new = (self.answer(code, design, user, method) for design in ("bf", "tt"))
                        self.assertIn("tt-hp-state", new)
                        self.compare(old, new)
                        html = main(new)
                        self.assertRegex(html, rf'<h1 class="tt-h1">{re.escape(catalogue("en")[key])}</h1>')
                        self.assertIn(STRINGS["system_help"][0], words(html))
                        self.assertIn("reference-1", html)
                        actions = re.findall(r'<a class="tt-btn[^"]*" href="([^"]+)">([^<]+)</a>', html)
                        self.assertEqual(len(re.findall(r'class="tt-btn', html)), 1)
                        retry = method == "get" and key not in ("not_found", "not_available")
                        self.assertEqual(actions, [("/en/vault/?tab=lists", "Retry") if retry else ("/en/explore/", "Browse the library")])

    def test_a_missing_title_is_the_present_page(self):
        for user in (None, self.user):
            html = main(self.same(MISSING, "status.html", user))
            self.assertEqual("/en/sign-in/" in html, user is None)

    def test_the_error_handlers_use_it(self):
        # Without the site's debug pages, as in production.
        client = Client(raise_request_exception=False)
        with override_settings(DEBUG=False, ROOT_URLCONF="web.error_test_urls"):
            for path, status, key in (("missing/nested/", 404, "not_found"), ("test-denied/", 403, "not_authorized"), ("test-failed/", 500, "error")):
                response = client.get("/en/" + path)
                self.assertEqual(response.status_code, status)
                self.assertIn("web/tt/status.html", [template.name for template in response.templates])
                self.assertContains(response, catalogue("en")[key], status_code=status)


@override_settings(MAISON_DESIGN="tt")
class BrokenServerTests(SimpleTestCase):
    """No database at all: a SimpleTestCase refuses every query."""

    def test_the_failure_page_needs_no_database_and_no_member(self):
        def failed():
            raise OperationalError("Synthetic database unavailable")
        request = RequestFactory().get("/en/vault/")
        request.user = SimpleLazyObject(failed)
        response = server_error(request)
        self.assertEqual(response.status_code, 500)
        self.assertIn("tt-hp-state", response.content.decode())
        self.assertIn(STRINGS["error"][0], response.content.decode())


class OfflinePageTests(HelpCase):
    # Not kept by the service worker, for either design (web.views.service_worker): the page has to work without them.
    NOT_KEPT = {"room.css", "bf.css", "tt.css", "player.css", "tt.js", "forms.css"}

    def kept(self):
        source = service_worker(RequestFactory().get("/maison-sw.js")).content.decode()
        return set(json.loads(re.search(r"const ASSETS = (\[.*?\]);", source)[1]))

    def test_it_is_the_present_page_and_says_nothing_about_who_is_signed_in(self):
        for user in (None, self.user):
            html = self.same("/en/offline/", "offline.html", user)
            self.assertEqual(bootstraps(html)["downloads-bootstrap"], {"offline": True})
            self.assertIn('data-member="false"', html)
        held = []
        for design in ("bf", "tt"):
            with override_settings(MAISON_DESIGN=design):
                held.append(self.client.get("/en/offline/")["Cache-Control"])
        self.assertEqual(*held)

    def test_what_makes_it_work_is_kept_by_the_service_worker(self):
        kept, html = self.kept(), self.client.get("/en/offline/").content.decode()
        self.assertIn("/en/offline/", kept)
        for script in re.findall(r'<script[^>]* src="([^"]+)"', html):
            if not script.partition("?")[0].endswith("/tt/tt.js"):
                self.assertIn(script, kept)
        for picture in re.findall(r'<img[^>]* src="([^"]+)"', html):
            self.assertIn(picture, kept)
        sheets = re.findall(r'<link rel="stylesheet" href="([^"]+)"', html)
        self.assertEqual({sheet for sheet in sheets if sheet not in kept}, {sheet for sheet in sheets if sheet.partition("?")[0].rsplit("/", 1)[-1] in self.NOT_KEPT})
        self.assertTrue(any("/maison/app.css?v=" in sheet for sheet in kept))
        self.assertNotIn("/tt/thread/", main(html))

    def test_icons_have_a_size_of_their_own_when_the_stylesheets_are_missing(self):
        for icon in re.findall("<svg[^>]*>", self.client.get("/en/offline/").content.decode()):
            self.assertRegex(icon, r' width="(0|24)" height="\1"')


class RegionPageTests(SimpleTestCase):
    def refused(self, design):
        request = RequestFactory().get("/en/", HTTP_X_MAISON_ORIGIN="synthetic-origin-only", HTTP_X_MAISON_COUNTRY="FR")
        request.request_id, request.territory = "trace", "ZZ"
        with override_settings(MAISON_DESIGN=design, LOCAL=False, INDIA_FIRST_LAUNCH_ENABLED=True, MAISON_SERVICE_TERRITORIES=SIX,
                               ORIGIN_SHARED_SECRET="synthetic-origin-only"):
            response = OriginMiddleware(Mock(return_value=HttpResponse("application")))(request)
        self.assertEqual((response.status_code, response["Cache-Control"]), (403, "private, no-store"))
        return response.content.decode()

    def sheets(self, html):
        return [href.partition("?")[0].partition("/maison/")[2] for href in re.findall(r'<link rel="stylesheet" href="([^"]+)"', html)]

    def test_only_the_stylesheets_and_the_body_class_follow_the_design(self):
        bf, tt = self.refused("bf"), self.refused("tt")
        self.assertEqual(self.sheets(bf), ["fonts/typography.css", "app.css", "room/room.css", "bf/pages.css"])
        self.assertEqual(self.sheets(tt), ["fonts/typography.css", "tt/tt.css", "tt/region.css"])
        self.assertIn('<body class="room maison theme-light launch-unavailable">', bf)
        self.assertIn('<body class="room maison theme-light launch-unavailable tt">', tt)
        bare = [re.sub(r'<link rel="stylesheet"[^>]*>|<body[^>]*>', "", html) for html in (bf, tt)]
        self.assertEqual(*bare)
        for html in (bf, tt):
            self.assertNotRegex(html, r"<script|<form|<input|style=|<style")
            self.assertEqual(re.findall(r'href="(/en/[^"]+)"', html), ["/en/privacy/", "/en/terms/", "/en/contact/"])

    def test_without_a_request_it_follows_the_setting(self):
        for design, sheet in (("bf", "bf/pages.css"), ("tt", "tt/region.css")):
            with override_settings(MAISON_DESIGN=design):
                self.assertEqual(self.sheets(render_to_string("web/region_unavailable.html"))[-1], sheet)


class HelpStyleTests(SimpleTestCase):
    def test_size_motion_colours_and_scope_keep_the_rules_of_the_design(self):
        for name, family in (("pages.css", ".tt-hp"), ("forms.css", ".tt-ac"), ("region.css", "body.tt.launch-unavailable")):
            css = (STATIC / name).read_text()
            self.assertIn(family, css)
            self.assertLessEqual((STATIC / name).stat().st_size, 24 * 1024)
            self.assertEqual(motion_offences(css), [])
            self.assertEqual(colour_offences(css), [])
            for prelude in re.findall(r"([^{}@]+)\{(?=[^{}]*\})", re.sub(r"/\*.*?\*/", "", css, flags=re.S)):
                for selector in re.split(r",(?![^(]*\))", prelude):
                    self.assertRegex(selector.strip(), r"^(\.tt-|body\.tt(?![-\w]))")

    def test_the_list_that_sticks_stays_under_the_follow_strip(self):
        css = re.sub(r"/\*.*?\*/", "", (STATIC / "pages.css").read_text(), flags=re.S)
        stuck = re.findall(r"([^{}]+)\{([^{}]*position:sticky[^{}]*)\}", css)
        self.assertEqual([prelude.strip() for prelude, _ in stuck], [".tt-hp-toc"])
        self.assertGreaterEqual(int(re.search(r"[;{ ]top:(\d+)px", ";" + stuck[0][1])[1]), 72)

    def test_every_page_with_the_shared_forms_loads_their_sheet_before_its_own(self):
        loading = {}
        for path in (Path(settings.BASE_DIR) / "templates/web/tt").rglob("*.html"):
            sheets = re.findall(r"asset_version 'maison/tt/([a-z]+\.css)'", path.read_text())
            if "forms.css" in sheets:
                loading[path.name] = sheets
        member, help_page = ["forms.css", "account.css"], ["forms.css", "pages.css"]
        self.assertEqual(loading, {"vault.html": member, "downloads.html": member, "settings.html": member,
                                   "contact.html": help_page, "status.html": help_page, "offline.html": ["forms.css"]})
