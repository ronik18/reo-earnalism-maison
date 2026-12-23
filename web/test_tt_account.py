"""The member's own pages of the Thread and Tongues design (vault, downloads, settings): the same mount points, data,
forms, words and order as the present pages. What client code draws inside them is the same code under both designs."""
import json
import re
from datetime import timedelta
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, override_settings
from django.utils import timezone

from .i18n import STRINGS
from .middleware import IN_APP_TOKEN
from .test_tt_auth import _Outline
from .test_tt_library import main, words
from .test_tt_shell import motion_offences
from .test_tt_thread import colour_offences
from .tt_testing import TTPageCase, sign_in

TEMPLATES = Path(settings.BASE_DIR) / "templates/web"
CSS = Path(settings.BASE_DIR) / "static/maison/tt/account.css"
VAULT = ("/en/vault/", "/en/vault/?tab=saved", "/en/vault/?tab=finished", "/en/vault/?tab=lists", "/en/vault/?tab=elsewhere")
DOWNLOADS, SETTINGS = "/en/vault/downloads/", "/en/settings/"
APP = {"HTTP_USER_AGENT": f"Mozilla/5.0 {IN_APP_TOKEN}1.0"}
GOOGLE = {**settings.FEATURES, "google_oauth": True}


class _MainOutline(_Outline):
    """<main> in order, without what is only drawn: the thread and the icons."""

    def handle_starttag(self, tag, attrs):
        if tag == "svg" or "tt-rule" in (dict(attrs).get("class") or "").split():
            attrs = [("class", "tt-au-side")]
        super().handle_starttag(tag, attrs)


def bootstraps(html):
    """Every JSON island of the page, by id."""
    return {name: json.loads(value) for name, value in re.findall(r'<script id="([^"]+)" type="application/json">(.*?)</script>', html, re.S)}


def island_scripts(html):
    return sorted(set(re.findall(r'<script[^>]*src="[^"]*/([a-z-]+)-[A-Z0-9]{8}\.js', html)))


@override_settings(MAISON_DESIGN="tt")
class AccountCase(TTPageCase):
    def setUp(self):
        super().setUp()
        self.user = get_user_model().objects.create_user("tt-account@example.test", "Account-Passphrase-47", is_verified=True)

    def answer(self, url, design, user, prepare=None, **extra):
        client = self.client_class()
        if user:
            sign_in(client, user)
        if prepare:
            prepare(client)
        with override_settings(MAISON_DESIGN=design):
            return client.get(url, **extra)

    def same(self, url, template, user=None, prepare=None, **extra):
        """One request under each design for the same member; returns the tt page."""
        user = user or self.user
        bf, tt = (self.answer(url, design, user, prepare, **extra) for design in ("bf", "tt"))
        self.assertEqual((bf.status_code, tt.status_code), (200, 200))
        self.assertIn(f"web/{template}", [t.name for t in bf.templates])
        self.assertIn(f"web/tt/{template}", [t.name for t in tt.templates])
        old, new = bf.content.decode(), tt.content.decode()
        self.assertEqual(_MainOutline(main(old)).items, _MainOutline(main(new)).items)
        boot_old, boot_new = bootstraps(old), bootstraps(new)
        # The moment the confirmed password stops counting: each design signed in on its own, a moment apart.
        ends = [boot.get("account-bootstrap", {}).pop("fresh_until", 0) for boot in (boot_old, boot_new)]
        self.assertLess(abs(ends[0] - ends[1]), 60_000)
        self.assertEqual(boot_old, boot_new)
        self.assertEqual(island_scripts(old), island_scripts(new))
        self.assertEqual(bf.get("Cache-Control"), tt.get("Cache-Control"))
        self.assertEqual(len(re.findall("<h1", new)), 1)
        self.assert_policy_clean(new)
        self.assertRegex(new, r'<link rel="stylesheet" href="[^"]*/maison/tt/account\.css\?v=')
        return new


class AccountPageTests(AccountCase):
    def test_a_guest_is_sent_to_sign_in_exactly_as_today(self):
        for url in (*VAULT, DOWNLOADS, SETTINGS):
            with self.subTest(url):
                bf, tt = (self.answer(url, design, None) for design in ("bf", "tt"))
                self.assertEqual((bf.status_code, bf["Location"]), (tt.status_code, tt["Location"]))
                self.assertEqual(tt.status_code, 302)
                self.assertIn("/en/sign-in/", tt["Location"])

    def test_the_vault_keeps_what_the_script_draws_into(self):
        for url in VAULT:
            with self.subTest(url):
                html = main(self.same(url, "vault.html"))
                self.assert_parity(url, self.user, template="web/tt/vault.html")
                tab = url.partition("tab=")[2] or "saved"
                self.assertIn(f'<section id="vault-content" data-tab="{tab}">', html)
                for name in ("vault-status", "vault-retry", "vault-items", "vault-more"):
                    self.assertEqual(html.count(f'id="{name}"'), 1, name)
                self.assertEqual('id="create-list-form"' in html, tab == "lists")
                current = re.findall(r'<a class="tt-chip( is-on)?" href="([^"]+)"( aria-current="page")?', html)
                self.assertEqual([href for _, href, _ in current], ["?tab=saved", "?tab=finished", "?tab=lists", DOWNLOADS])
                for on, href, marked in current:
                    self.assertEqual((bool(on), bool(marked)), (href == f"?tab={tab}",) * 2, href)

    def test_the_vault_shows_no_figure_or_section_it_has_no_data_for(self):
        self.assertEqual(words(main(self.same("/en/vault/", "vault.html"))),
                         " ".join(STRINGS[key][0] for key in ("vault", "your_collection", "saved", "finished", "lists", "downloads", "loading", "retry")) + " Show more")

    def test_downloads_keeps_its_mount_point_and_limits(self):
        html = self.same(DOWNLOADS, "downloads.html")
        self.assert_parity(DOWNLOADS, self.user, template="web/tt/downloads.html")
        self.assertEqual(bootstraps(html)["downloads-bootstrap"], {"enabled": False})
        self.assertIn("downloads", island_scripts(html))
        self.assertIn('<div id="downloads-island">', html)
        self.assertIn(STRINGS["offline_revoke_limit"][0], words(main(html)))

    def test_settings_keeps_its_mount_points_and_data(self):
        for support in ("", "configured@example.test"):
            for features in (settings.FEATURES, GOOGLE):
                with self.subTest(support=support, google=features["google_oauth"]), override_settings(SUPPORT_EMAIL=support, FEATURES=features):
                    html = self.same(SETTINGS, "settings.html")
                    self.assert_parity(SETTINGS, self.user, template="web/tt/settings.html")
                    self.assertEqual(html.count('id="account-island"'), 1)
                    self.assertEqual(html.count('id="support-island"'), int(bool(support)))
                    self.assertEqual("support" in island_scripts(html), bool(support))
                    self.assertIn("account", island_scripts(html))
                    self.assertEqual(bootstraps(html)["account-bootstrap"], {"staff": False, "google_enabled": features["google_oauth"], "google_linked": False, "fresh_until": mock.ANY})

    def test_settings_for_staff_and_for_a_member_who_just_confirmed_their_password(self):
        staff = get_user_model().objects.create_superuser("tt-staff@example.test", "Account-Passphrase-47")
        self.assertTrue(bootstraps(self.same(SETTINGS, "settings.html", user=staff))["account-bootstrap"]["staff"])
        for minutes, fresh in ((1, True), (6, False)):
            stamp = (timezone.now() - timedelta(minutes=minutes)).isoformat()

            def confirmed(client):
                session = client.session
                session["reauthenticated_at"] = stamp
                session.save()
            html = self.same(SETTINGS, "settings.html", prepare=confirmed)
            self.assertEqual(bootstraps(html)["account-bootstrap"]["fresh_until"] > 0, fresh)

    def test_settings_offers_only_what_it_offers_today(self):
        """Pinned here too, so that the pair cannot drift together. The account island draws the rest."""
        html = main(self.same(SETTINGS, "settings.html"))
        self.assertEqual(re.findall(r"<h2[^>]*>([^<]*)</h2>", html), [STRINGS["pass"][0], STRINGS["contact_support"][0]])
        forms = re.findall(r"<form.*?</form>", html, re.S)
        self.assertEqual(len(forms), 1)
        self.assertRegex(forms[0], r'^<form data-sign-out method="post" action="/en/sign-out/"')
        self.assertEqual(re.findall(r'\bname="([^"]+)"', forms[0]), ["csrfmiddlewaretoken"])
        self.assertEqual(words(forms[0]), STRINGS["sign_out"][0])
        self.assertEqual(len(re.findall("<(?:button|input|select|textarea)[ >]", html)), 2)
        self.assertEqual(re.findall(r'href="([^"]+)"', html),
                         ["/en/pass/", "mailto:sales@reoenterprise.org", "/en/privacy/", "/en/terms/", "/en/contact/"])

    def test_the_legal_links_stay_under_settings(self):
        html = main(self.same(SETTINGS, "settings.html"))
        legal = html[html.index('<nav class="account-legal-links'):]
        self.assertEqual(re.findall(r'href="([^"]+)"', legal), ["/en/privacy/", "/en/terms/", "/en/contact/"])
        self.assertNotIn("<section", legal)

    def test_the_store_app_is_shown_no_way_to_the_pass(self):
        html = main(self.same(SETTINGS, "settings.html", **APP))
        self.assertNotIn("/en/pass/", html)
        self.assertIn(STRINGS["legacy_notice"][0], words(html))


class AccountStyleTests(SimpleTestCase):
    def setUp(self):
        self.css = CSS.read_text()

    def test_size_motion_colours_and_scope_keep_the_rules_of_the_design(self):
        self.assertLessEqual(CSS.stat().st_size, 24 * 1024)
        self.assertEqual(motion_offences(self.css), [])
        self.assertEqual(colour_offences(self.css), [])
        for prelude in re.findall(r"([^{}@]+)\{(?=[^{}]*\})", re.sub(r"/\*.*?\*/", "", self.css, flags=re.S)):
            for selector in re.split(r",(?![^(]*\))", prelude):
                self.assertRegex(selector.strip(), r"^(\.tt-|body\.tt(?![-\w]))")

    def test_only_the_support_cards_summary_is_set_as_a_heading(self):
        # client/account.tsx draws another summary, for the recovery code, inside the authenticator card.
        heading = {"float", "width", "margin", "margin-left", "font", "font-size", "line-height", "text-decoration"}
        support, others = {}, {}
        for prelude, body in re.findall(r"([^{}]+)\{([^{}]*)\}", re.sub(r"/\*.*?\*/", "", self.css, flags=re.S)):
            for selector in map(str.strip, prelude.split(",")):
                if re.search(r"summary(:[-\w]+(\(\w+\))?)?$", selector) and "::" not in selector:
                    found = support if selector.startswith(".tt-ac .support-form>summary") else others
                    found.setdefault(selector, {}).update(line.split(":", 1) for line in body.split(";") if line)
        self.assertEqual(set(support), {".tt-ac .support-form>summary" + end for end in ("", ":lang(bn)", ":hover")})
        self.assertLessEqual({"float", "width", "font"}, set(support[".tt-ac .support-form>summary"]))
        self.assertEqual(set(others), {".tt-ac-settings summary"})
        self.assertEqual(heading & set(others[".tt-ac-settings summary"]), set())
        self.assertEqual(others[".tt-ac-settings summary"]["color"], "var(--tt-accent)")

    def test_nothing_sticks_where_the_follow_strip_would_cover_it(self):
        self.assertNotRegex(self.css, r"position:\s*(sticky|fixed)")

    def test_only_the_members_own_pages_load_it(self):
        using = {path.relative_to(TEMPLATES).as_posix() for path in TEMPLATES.rglob("*.html") if "tt/account.css" in path.read_text()}
        self.assertEqual(using, {"tt/vault.html", "tt/downloads.html", "tt/settings.html"})
