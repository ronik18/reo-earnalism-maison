"""The reader-journey matrix: what a reader does, and what the site refuses, with free access off and the Thread and Tongues
design, as in production. The browser journeys are served as production serves them (production_like.py).

WHAT WAS ALREADY COVERED (journey: where), and is not repeated here
- home, explore, title and the bounded sample as the server renders them: web/tests.py (ExperienceTests),
  web/test_tt_home.py, test_tt_library.py, test_tt_book.py, test_tt_reader.py; no sideways scroll, pictures, covers and
  policy of every page in a browser: test_page_health.py
- preview, register, verify, read, save, resume, sign out, through the JSON API: test_first_journey.py
- title to sign-in to reader, as counted: test_funnel_flow.py; sample to sign-in to audio in a browser: test_read_listen.py
- the header Menu button on a phone (open, Escape, outside click, focus): test_tt_scripts.py
- the follow strip and the social links, named, unobstructed and reached by Tab: test_tt_social.py
- the hrefs, order and current mark of the header and tab bar, as rendered: web/test_tt_shell.py
- sign-in (wrong password, unverified, not a form), sign-up (no adult declaration, weak password, bad address), reset and
  email-link requests, a dead link, the sign-in limit, the "wait" words on the other forms: web/test_tt_auth.py
- missing password consent on the sign-in and sign-up forms: web/tests.py; on every JSON surface: accounts/test_password_consent.py
- CSRF on JSON sign-in and sign-up: accounts/tests.py; on the email sign-in link: web/test_magic_signin.py
- the rate limiter itself, and the sign-in form under it: accounts/test_rate_email.py, test_security_p1.py
- a guest sent from vault, downloads and settings to sign-in: web/test_tt_account.py; another member's checkout: web/tests.py;
  staff review by a non-reviewer: operations/test_review.py; worksheet by a non-teacher: learning/test_classroom.py
- every page answers as expected for its reader: web/test_tt_site.py; old addresses: web/test_legacy_redirects.py
- the closed region, at the middleware alone: operations/test_service_territories.py; its page's design: web/test_tt_help.py
- the offline page as rendered and what its worker keeps: web/tests.py, test_tt_site.py; in a browser with downloads off
  and on: test_downloads_page.py; the worker's handlers: client/worker.test.mjs

WHAT THIS ADDS
- in a browser: a guest goes home, library, book, sample, by pointer on a desktop and a phone and by keyboard; the header
  links, the phone menu, the tab bar and the footer are followed by pointer and by keyboard; an account is made from the
  end of a sample, verified, signed out and given a new password, through the real forms and emails; a list that is not
  there; the offline page from the service worker with the network gone
- on the server: every route with an unknown id, an unknown locale or a wrong method; CSRF missing on every other form;
  consent missing on the other two password forms; the real limiter on sign-up and reset; every member page signed out and
  signed in; a closed region through the whole stack; unknown ids and methods on the JSON API

NOT COVERED
- the server matrices run in local mode, and mostly without the rate limiter; production's edge headers only for the
  closed region;
- payment, Google sign-in, email-link sign-in in a browser, "I'm 18 now" in a browser, sound, film, the reader's book;
- offline reading of a downloaded book, and going offline in Firefox or WebKit (not verified that Playwright cuts a
  service worker off there);
- HEAD (most pages refuse it with 405), Bengali-address redirects (web/test_unified_language.py), staff tools and the staff
  APIs beyond their method, and what only production has: https, the CDN, books in R2, real email.

Run: ``npm run build``, then ``MAISON_BROWSER_ENGINES=chromium,firefox,webkit python manage.py test
integration_tests.test_reader_journeys`` (Chromium alone when the variable is not set).
"""
import html
import importlib
import io
import re
import unittest
import uuid
from urllib.parse import parse_qs, urlencode, urlsplit

from django.apps import apps
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core import mail
from django.core.management import call_command
from django.db import transaction
from django.test import override_settings

from accounts.models import EmailActionToken
from accounts.services import _token_value, request_email_verification, request_password_reset
from accounts.test_security_p1 import freeze_rate_windows
from integration_tests.production_like import ProductionLikeTestCase, chosen_engines
from learning.models import Certificate, Lesson, LessonCompletion
from library.models import Edition
from operations.models import ReviewItem
from web.i18n import STRINGS
from web.tt_testing import ENGLISH, TTPageCase, seed_whole_site, sign_in
from web.urls import urlpatterns

PASSWORD = "Journey-Passphrase-Matrix-47"
NEW_PASSWORD = "Journey-Passphrase-Changed-58"
CONSENT = {"password_purpose_consent": "on", "password_purpose_version": "password-account-v1"}
DECLARED = {"account_capacity": "adult", "account_notice_version": "india-account-v1", "account_terms_consent": "on"}
PRODUCTION = {"MAISON_DESIGN": "tt", "FREE_ACCESS_ENABLED": False,
              "FEATURES": {**settings.FEATURES, "audio": True, "email_link": True}}
# The matrices ask the same addresses over and over; the limiter has its own tests below and elsewhere.
UNLIMITED = [name for name in settings.MIDDLEWARE if name != "core.rate_limits.MemberRateLimitMiddleware"]
NOTHING = "99999999-9999-4999-8999-999999999999"  # a well-formed id that names nothing
TOKEN = "a" * 32  # a CSRF secret, sent as the cookie and as the header
SIGN_IN = "sign in"  # sent to sign in, and back afterwards


def signed_out_location(path, locale="en"):
    return f"/{locale}/sign-in/?" + urlencode({"return_to": path})


def filled(route, locale="en", ident=NOTHING):
    """An address of this route pattern that names nothing."""
    url = route.replace("<str:locale>", locale)
    url = re.sub(r"<uuid:\w+>", ident, url)
    url = re.sub(r"<str:(identifier|slug)>", "no-such-title", url)
    return "/" + url.replace("<str:token>", "no-such-token").replace("<str:state>", "no-such-state").replace("<str:side>", "front")


def routes():
    """{route pattern: route name} of the site's pages. The three regex patterns are old addresses (test_legacy_redirects)."""
    return {str(pattern.pattern): pattern.name for pattern in urlpatterns if not str(pattern.pattern).startswith("^")}


# Every page route with an id or a name in it: what a guest and a member get for one that does not exist.
# A string is where a 302 or 301 sends both; SIGN_IN applies to the guest alone.
UNKNOWN = {
    "<str:locale>/collections/<uuid:collection_id>/": (404, 404),
    "<str:locale>/titles/<str:identifier>/": (404, 404),
    "<str:locale>/read/<uuid:edition_id>/": (404, 404),
    "<str:locale>/read/<uuid:edition_id>/<uuid:unit_id>/": (404, 404),
    "<str:locale>/play/<uuid:edition_id>/preview/": (404, 404),
    "<str:locale>/play/<uuid:edition_id>/<uuid:unit_id>/": (SIGN_IN, 404),
    "<str:locale>/play/<uuid:edition_id>/": (SIGN_IN, 404),
    "<str:locale>/listen/<uuid:edition_id>/preview/": (302, "/en/play/{id}/preview/"),
    "<str:locale>/listen/<uuid:edition_id>/<uuid:unit_id>/": (302, "/en/play/{id}/{id}/?mode=audio"),
    "<str:locale>/listen/<uuid:edition_id>/": (302, "/en/play/{id}/?mode=audio"),
    "<str:locale>/watch/<uuid:edition_id>/": (302, "/en/play/{id}/?mode=film"),
    # Opening a link never checks or uses its token; sending the form does (below).
    "<str:locale>/password-reset/<str:token>/": (200, 200),
    "<str:locale>/verify-email/<str:token>/": (200, 200),
    # The page is a shell that the browser fills from the API, which answers 404; see the browser test.
    "<str:locale>/vault/lists/<uuid:list_id>/": (SIGN_IN, 200),
    "<str:locale>/checkout/<uuid:order_id>/": (SIGN_IN, 404),
    "<str:locale>/tracks/<uuid:track_id>/": (404, 404),
    "<str:locale>/lessons/<uuid:lesson_id>/": (404, 404),
    "<str:locale>/tracks/<uuid:track_id>/badge/": (SIGN_IN, 404),
    "<str:locale>/tracks/<uuid:track_id>/worksheet.pdf": (SIGN_IN, 404),
    "<str:locale>/classroom/<uuid:edition_id>/<uuid:unit_id>/": (SIGN_IN, 404),
    "<str:locale>/staff/review/<uuid:item_id>/cover/<str:side>.jpg": (404, 404),
    "<str:locale>/badges/<uuid:badge_id>/": (404, 404),
    "<str:locale>/badges/<uuid:badge_id>/badge.svg": (404, 404),
    "<str:locale>/badges/<uuid:badge_id>/withdraw/": (SIGN_IN, 404),
    "<str:locale>/tracks/<uuid:track_id>/certificate/": (301, "/en/tracks/{id}/badge/"),
    "<str:locale>/certificates/<uuid:badge_id>/": (301, "/en/badges/{id}/"),
    "<str:locale>/certificates/<uuid:badge_id>/withdraw/": (301, "/en/badges/{id}/withdraw/"),
    "<str:locale>/interview/sde/<uuid:track_id>/questions/<uuid:question_id>/": (404, 404),
    "<str:locale>/series/<str:slug>/": (404, 404),
    "<str:locale>/<str:state>/": (404, 404),
}
POST_ONLY = {"sign-out", "badge-issue", "badge-withdraw"}
# The methods each route takes; a route not named here takes GET alone. The unnamed ones are old badge addresses.
ALLOWED = {
    **{name: {"POST"} for name in POST_ONLY},
    **{name: {"GET", "HEAD"} for name in ("favicon", "webmanifest", "robots", "sitemap")},
    **{name: {"GET", "POST"} for name in ("email-link-landing", "email-link", "independent-account", "staff-review")},
    **{name: {"GET", "HEAD", "POST"} for name in ("sign-in", "sign-up", "password-reset", "password-reset-confirm",
                                                  "verify-email", "verify-landing", "reset-landing")},
}
METHODS = ("get", "post", "put", "patch", "delete", "options")


class MatrixCase(TTPageCase):
    def setUp(self):
        super().setUp()
        users = get_user_model().objects
        self.people = {role: users.create_user(f"{role}@example.test", PASSWORD, is_verified=True) for role in ("member", "reviewer")}
        self.addresses = seed_whole_site(self.people["member"], self.people["reviewer"], b"synthetic audio, not played here", 60)

    def reader(self, role="guest", **options):
        client = self.client_class(enforce_csrf_checks=True, **options)
        if role != "guest":
            sign_in(client, self.people[role])
        client.cookies[settings.CSRF_COOKIE_NAME] = TOKEN
        return client

    def send(self, client, method, url, data=None):
        """With a good CSRF token, so that a refusal is the view's own."""
        return getattr(client, method)(url, *((data,) if data is not None else ()), HTTP_X_CSRFTOKEN=TOKEN)

    def known_addresses(self):
        """A working /en/ address for every route with a locale, so that only what is changed in it can refuse it."""
        unit = self.addresses["reader"][1].rstrip("/").rsplit("/", 1)[1]
        badge = self.addresses["badge"][1].rstrip("/").rsplit("/", 1)[1]
        track = self.addresses["track"][1].rstrip("/").rsplit("/", 1)[1]
        by_name = {name: url.split("?")[0] for name, (_, url) in self.addresses.items()}
        by_name.update({"sign-out": "/en/sign-out/", "podcast-feed": "/podcast/en.xml",
                        "audio-preview": f"/en/listen/{ENGLISH}/preview/", "player-unit": f"/en/listen/{ENGLISH}/{unit}/",
                        "player": f"/en/listen/{ENGLISH}/", "video": f"/en/watch/{ENGLISH}/",
                        "worksheet": f"/en/tracks/{track}/worksheet.pdf", "badge-issue": f"/en/tracks/{track}/badge/",
                        "badge-svg": f"/en/badges/{badge}/badge.svg", "badge-withdraw": f"/en/badges/{badge}/withdraw/",
                        "staff-review-cover": f"/en/staff/review/{NOTHING}/cover/front.jpg"})
        old = {"<str:locale>/tracks/<uuid:track_id>/certificate/": f"/en/tracks/{track}/certificate/",
               "<str:locale>/certificates/<uuid:badge_id>/": f"/en/certificates/{badge}/",
               "<str:locale>/certificates/<uuid:badge_id>/withdraw/": f"/en/certificates/{badge}/withdraw/"}
        return {route: old.get(route) or by_name[name] for route, name in routes().items() if "<str:locale>" in route}


@override_settings(MIDDLEWARE=UNLIMITED, **PRODUCTION)
class UnknownAndWrongRequestTests(MatrixCase):
    def test_every_route_with_an_id_is_in_the_matrix(self):
        named = {route for route in routes() if re.sub(r"<str:(locale)>", "", route).count("<")}
        self.assertEqual(set(UNKNOWN), named)
        self.assertEqual(sum(str(pattern.pattern).startswith("^") for pattern in urlpatterns), 3)

    def test_an_id_that_names_nothing(self):
        for route, (guest, member) in UNKNOWN.items():
            for role, expected in (("guest", guest), ("member", member)):
                url = filled(route)
                method = "post" if routes()[route] in POST_ONLY else "get"
                with self.subTest(url=url, role=role):
                    response = self.send(self.reader(role), method, url)
                    if isinstance(guest, int) and isinstance(member, str):
                        self.assertEqual((response.status_code, response["Location"]), (guest, member.format(id=NOTHING)))
                    elif expected == SIGN_IN:
                        self.assertEqual((response.status_code, response["Location"]), (302, signed_out_location(url)))
                    else:
                        self.assertEqual(response.status_code, expected)

    def test_a_title_id_that_names_nothing(self):
        """The title route takes a name or an id; the matrix above sends a name."""
        for role in ("guest", "member"):
            self.assertEqual(self.reader(role).get(f"/en/titles/{NOTHING}/").status_code, 404)

    def test_a_dead_link_s_form_is_refused_as_expired(self):
        for url, data in (("/en/verify-email/no-such-token/", {}), ("/en/password-reset/no-such-token/", {"password": NEW_PASSWORD, **CONSENT}),
                          ("/auth/verify/?token=no-such-token", {}), ("/auth/reset/?token=no-such-token", {"password": NEW_PASSWORD, **CONSENT}),
                          ("/auth/sign-in/?token=no-such-token", {})):
            with self.subTest(url):
                response = self.send(self.reader(), "post", url, data)
                self.assertEqual(response.status_code, 410)
                self.assertContains(response, STRINGS["token_expired"][0], status_code=410)

    def test_a_locale_the_site_does_not_have(self):
        for route, url in self.known_addresses().items():
            name = routes()[route]
            method = "post" if name in POST_ONLY else "get"
            unknown = url.replace("/en/", "/xx/") if name != "podcast-feed" else "/podcast/xx.xml"
            for role in ("guest", "member"):
                with self.subTest(url=unknown, role=role):
                    client = self.reader(role)
                    # A member's page sends a guest to sign in before it looks at the locale; that address is refused.
                    response = self.send(client, method, unknown)
                    if response.status_code == 302 and role == "guest":
                        self.assertEqual(urlsplit(response["Location"]).path, "/xx/sign-in/")
                        response = client.get(response["Location"])
                    self.assertEqual(response.status_code, 404)

    def test_a_method_a_route_does_not_take(self):
        known = self.known_addresses()
        for route, name in routes().items():
            if name is None:
                continue  # the old badge addresses only redirect (web/test_badge_pages.py)
            url = known.get(route) or "/" + route
            allowed = ALLOWED.get(name, {"GET"})
            for role in ("guest", "member"):
                client = self.reader(role)
                for method in METHODS:
                    if method.upper() in allowed:
                        continue
                    with self.subTest(route=name, role=role, method=method):
                        response = self.send(client, method, url)
                        self.assertEqual(response.status_code, 405)
                        self.assertEqual(set(response["Allow"].split(", ")), allowed)

    def test_an_api_address_that_names_nothing(self):
        """What the reading pages ask for. 404 for a member; the private ones say "sign in" to a guest."""
        public = [f"catalog/collections/{NOTHING}", f"catalog/works/{NOTHING}", f"catalog/editions/{NOTHING}",
                  f"catalog/editions/{NOTHING}/units", f"content/previews/{NOTHING}", f"content/covers/{NOTHING}"]
        private = [f"content/manifests/{NOTHING}", f"content/mappings/{NOTHING}", f"me/progress/{NOTHING}/reader",
                   f"me/completion/{NOTHING}/reader", f"me/annotations/{NOTHING}", f"me/lists/{NOTHING}",
                   f"me/privacy/requests/{NOTHING}", f"commerce/orders/{NOTHING}", f"commerce/refunds/{NOTHING}",
                   f"commerce/subscriptions/{NOTHING}", f"commerce/invoices/{NOTHING}", f"commerce/credit-notes/{NOTHING}",
                   f"learning/tracks/{NOTHING}", f"learning/tracks/{NOTHING}/questions", f"learning/lessons/{NOTHING}",
                   f"learning/quizzes/{NOTHING}", f"learning/attempts/{NOTHING}"]
        guest, member = self.reader(), self.reader("member")
        for path in (*public, *private):
            with self.subTest(path):
                response = member.get(f"/api/v1/{path}")
                self.assertEqual((response.status_code, response.json()["code"]), (404, "not_found"))
                response = guest.get(f"/api/v1/{path}")
                expected = (404, "not_found") if path in public else (401, "authentication_required")
                self.assertEqual((response.status_code, response.json()["code"]), expected)

    def test_a_method_no_api_address_takes(self):
        seen = 0
        for app in ("operations", "accounts", "library", "reader", "billing", "learning", "core"):
            for pattern in importlib.import_module(f"{app}.urls").urlpatterns:
                route = str(pattern.pattern)
                if route.startswith("^"):
                    continue  # the cover sizes
                url = "/api/v1/" + re.sub(r"<uuid:\w+>", NOTHING, route).replace("<str:action>", "review").replace("<str:format>", "reader").replace("<str:purpose>", "email-links")
                for role in ("guest", "member"):
                    with self.subTest(url=url, role=role):
                        response = self.send(self.reader(role), "options", url)
                        if response.get("Content-Type", "").startswith("application/problem"):
                            self.assertEqual((response.status_code, response.json()["code"]), (405, "method_not_allowed"))
                        else:  # the health checks are plain Django views
                            self.assertEqual(response.status_code, 405)
                            self.assertTrue(route.startswith("health/"), route)
                seen += 1
        self.assertGreater(seen, 100)


@override_settings(MIDDLEWARE=UNLIMITED, EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend", **PRODUCTION)
class RefusedFormTests(MatrixCase):
    def token(self, purpose):
        ask = request_password_reset if purpose == "password_reset" else request_email_verification
        ask(self.newcomer.email if purpose == "verify_email" else self.people["member"].email)
        return _token_value(EmailActionToken.objects.get(purpose=purpose, consumed_at__isnull=True))

    def state(self):
        """Everything a form of the site could change: the rows of every table, and the fields these forms write."""
        member = get_user_model().objects.get(pk=self.people["member"].pk)
        return (tuple((model._meta.label, model._base_manager.count()) for model in apps.get_models()),
                member.password, member.devices.filter(revoked_at__isnull=True).count(),
                get_user_model().objects.get(pk=self.newcomer.pk).is_verified,
                EmailActionToken.objects.filter(consumed_at__isnull=True).count(),
                sorted(Certificate.objects.values_list("pk", "display_name"), key=repr),
                sorted(ReviewItem.objects.values_list("status", flat=True)))

    def forms(self):
        """(address, who sends it, what is sent) for every form of the site; each changes something when its token is there."""
        self.newcomer = get_user_model().objects.create_user("newcomer@example.test", PASSWORD, is_verified=False)
        reset, verify = self.token("password_reset"), self.token("verify_email")
        track = self.addresses["track"][1].rstrip("/").rsplit("/", 1)[1]
        badge = self.addresses["badge"][1].rstrip("/").rsplit("/", 1)[1]
        item = str(ReviewItem.objects.get().pk)
        account = {"email": "fresh@example.test", "password": PASSWORD, **CONSENT, **DECLARED}
        new_password = {"password": NEW_PASSWORD, **CONSENT}
        return [
            ("/en/sign-up/", "guest", account),
            ("/en/password-reset/", "guest", {"email": self.people["member"].email}),
            ("/en/email-sign-in/", "guest", {"email": self.people["member"].email}),
            (f"/en/verify-email/{verify}/", "guest", {}),
            (f"/auth/verify/?token={verify}", "guest", {}),
            (f"/en/password-reset/{reset}/", "guest", new_password),
            (f"/auth/reset/?token={reset}", "guest", new_password),
            ("/en/sign-in/", "guest", {"email": self.people["member"].email, "password": PASSWORD, **CONSENT}),
            ("/en/independent-account/", "guest", {**account, "email": self.people["member"].email}),
            ("/en/sign-out/", "member", {}),
            (f"/en/badges/{badge}/withdraw/", "member", {}),
            (f"/en/tracks/{track}/badge/", "member", {"display_name": "Another Name"}),
            ("/en/staff/review/", "reviewer", {"item": item, "decision": "approved"}),
        ]

    def test_a_form_without_its_csrf_token_is_refused_and_changes_nothing(self):
        for url, role, data in self.forms():
            # Each form starts from the same data, so that one form's work cannot spoil the next one's link or badge.
            with self.subTest(url):
                savepoint = transaction.savepoint()
                try:
                    self.refused_without_token_and_done_with_it(url, role, data)
                finally:
                    transaction.savepoint_rollback(savepoint)

    def finished_a_track_with_no_badge_yet(self):
        member = self.people["member"]
        Certificate.objects.filter(user=member).delete()
        for lesson in Lesson.objects.filter(track_id=self.addresses["track"][1].rstrip("/").rsplit("/", 1)[1]):
            quiz = lesson.quiz.version if lesson.completion_rule == "quiz_pass" else None
            LessonCompletion.objects.update_or_create(user=member, lesson=lesson, defaults={"lesson_version": lesson.version, "quiz_version": quiz})

    def refused_without_token_and_done_with_it(self, url, role, data):
        if url.endswith("/badge/"):
            self.finished_a_track_with_no_badge_yet()
        client = self.reader(role)
        before = self.state()
        response = client.post(url, data)  # the cookie alone, as another site's form would arrive
        self.assertEqual((response.status_code, response.json()["code"]), (403, "csrf_failed"))
        self.assertEqual(self.state(), before)
        if role != "guest":
            self.assertEqual(client.get("/en/settings/").status_code, 200, "still signed in")
        # The same form with its token does its work, so it was the missing token that stopped it.
        self.assertIn(self.send(client, "post", url, data).status_code, (200, 302))
        self.assertNotEqual(self.state(), before)

    def test_the_api_s_other_account_actions_need_the_token(self):
        member = self.reader("member")
        for method, url in (("post", "/api/v1/auth/password-resets/request"), ("post", "/api/v1/auth/password-resets/confirm"),
                            ("post", "/api/v1/auth/email-verifications/request"), ("delete", "/api/v1/session")):
            with self.subTest(url=url, method=method):
                response = getattr(member, method)(url, "{}", content_type="application/json")
                self.assertEqual((response.status_code, response.json()["code"]), (403, "csrf_failed"))
        self.assertEqual(member.get("/api/v1/me/profile").status_code, 200)

    def test_a_password_form_without_consent_is_refused_and_changes_nothing(self):
        """Sign-in and sign-up are in web/tests.py; these are the other password forms."""
        self.newcomer = get_user_model().objects.create_user("newcomer@example.test", PASSWORD, is_verified=False)
        reset = self.token("password_reset")
        before = self.state()
        own = {"email": self.people["member"].email, "password": PASSWORD, **DECLARED}
        for consent in ({}, {**CONSENT, "password_purpose_version": "an-older-notice"}):
            for url, data, status in ((f"/auth/reset/?token={reset}", {"password": NEW_PASSWORD}, 422),
                                      ("/en/independent-account/", own, 400),
                                      ("/en/sign-in/", {"email": self.people["member"].email, "password": PASSWORD}, 400)):
                with self.subTest(url=url, consent=consent):
                    response = self.send(self.reader(), "post", url, {**data, **consent})
                    self.assertContains(response, STRINGS["invalid_input"][0], status_code=status)
                    self.assertEqual(self.state(), before)


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend", **PRODUCTION)
class LimitedFormTests(MatrixCase):
    """With the rate limiter on; sign-in under it is in web/test_tt_auth.py."""

    def limited(self, url, data, allowed=3):
        """`allowed` sendings from one network pass and the next is told to wait; returns that answer."""
        freeze_rate_windows(self)
        for number in range(allowed):
            self.assertEqual(self.send(self.reader(), "post", url, data(number)).status_code, 200, number)
        refused = self.send(self.reader(), "post", url, data(allowed))
        self.assertContains(refused, STRINGS["sign_in_rate_limited"][0], status_code=429)
        self.assertGreater(int(refused["Retry-After"]), 0)
        return refused

    def test_a_fourth_sign_up_from_one_network_is_told_to_wait_and_makes_no_account(self):
        def account(number):
            return {"email": f"many{number}@example.test", "password": PASSWORD, **CONSENT, **DECLARED}
        self.limited("/en/sign-up/", account)
        self.assertEqual(sorted(get_user_model().objects.filter(email__startswith="many").values_list("email", flat=True)),
                         [f"many{number}@example.test" for number in range(3)])

    def test_a_fourth_reset_for_one_address_is_told_to_wait(self):
        self.limited("/en/password-reset/", lambda number: {"email": self.people["member"].email})


@override_settings(MIDDLEWARE=UNLIMITED, **PRODUCTION)
class MemberPageTests(MatrixCase):
    def member_pages(self):
        track = self.addresses["track"][1].rstrip("/").rsplit("/", 1)[1]
        pages = [url for role, url in self.addresses.values() if role == "member"]
        self.assertEqual(len(pages), 8, pages)
        return [*pages, f"/en/tracks/{track}/worksheet.pdf"]

    def test_signed_out_each_sends_to_sign_in_and_signing_in_brings_the_reader_back(self):
        for url in (*self.member_pages(), "/en/staff/review/"):
            with self.subTest(url):
                client = self.reader()
                response = client.get(url)
                self.assertEqual((response.status_code, response["Location"]), (302, signed_out_location(url)))
                self.assertEqual(client.get(response["Location"]).status_code, 200)
                role = "reviewer" if url == "/en/staff/review/" else "member"
                response = self.send(client, "post", "/en/sign-in/", {"return_to": url, "email": self.people[role].email, "password": PASSWORD, **CONSENT})
                self.assertEqual((response.status_code, response["Location"]), (302, url))
                self.assertEqual(client.get(url).status_code, 200)

    def test_signed_in_each_opens(self):
        for url in self.member_pages():
            with self.subTest(url):
                self.assertEqual(self.reader("member").get(url).status_code, 200)

    def test_signed_out_a_member_s_action_is_not_done(self):
        for url in ("/en/sign-out/", *(self.known_addresses()[f"<str:locale>/{route}"] for route in (
                "tracks/<uuid:track_id>/badge/", "badges/<uuid:badge_id>/withdraw/"))):
            with self.subTest(url):
                response = self.send(self.reader(), "post", url, {})
                expected = "/en/" if url == "/en/sign-out/" else url  # sign-out is never a place to come back to
                self.assertEqual((response.status_code, response["Location"]), (302, signed_out_location(expected)))


@override_settings(**PRODUCTION)
class ClosedRegionTests(TTPageCase):
    def setUp(self):
        super().setUp()
        # After TTPageCase, which turns LOCAL on: the country comes from the edge's headers only when it is off.
        edge = override_settings(LOCAL=False, INDIA_FIRST_LAUNCH_ENABLED=True, MAISON_SERVICE_TERRITORIES=("IN",),
                                 ORIGIN_SHARED_SECRET="synthetic-origin-only")
        edge.enable()
        self.addCleanup(edge.disable)

    def visitor_from(self, country):
        return self.client_class(HTTP_X_MAISON_ORIGIN="synthetic-origin-only", HTTP_X_MAISON_COUNTRY=country, HTTP_CF_CONNECTING_IP="192.0.2.7")

    def pages(self):
        unit = Edition.objects.get(pk=ENGLISH).live_revision.units.first().pk
        return ["/en/", "/en/explore/", f"/en/titles/{ENGLISH}/", f"/en/read/{ENGLISH}/{unit}/", "/en/learn/", "/en/pass/",
                "/en/sign-in/", "/en/sign-up/", "/en/vault/", "/en/offline/", "/en/refunds/"]

    def test_a_reader_there_gets_the_region_page_and_nothing_else(self):
        for country in ("FR", "ZZ", ""):
            for url in self.pages():
                for method in ("get", "post"):
                    with self.subTest(country=country, url=url, method=method):
                        response = getattr(self.visitor_from(country), method)(url)
                        self.assertEqual(response.status_code, 403)
                        self.assertIn("web/region_unavailable.html", [template.name for template in response.templates])
                        self.assertEqual(response["Cache-Control"], "private, no-store")
                        self.assertEqual(list(response.cookies), [])
        response = self.visitor_from("FR").get("/api/v1/session")
        self.assertEqual((response.status_code, response.json()["code"]), (403, "service_region_unavailable"))
        self.assertEqual(list(response.cookies), [])

    def test_the_legal_pages_stay_open_there(self):
        for url in ("/en/privacy/", "/en/terms/", "/en/contact/"):
            with self.subTest(url):
                self.assertEqual(self.visitor_from("FR").get(url).status_code, 200)

    def test_a_reader_in_a_served_country_is_served(self):
        """The same addresses but the book's two: the fixture book is only published in local mode."""
        for url in self.pages():
            if ENGLISH in url:
                continue
            with self.subTest(url):
                response = self.visitor_from("IN").get(url)
                self.assertEqual(response.status_code, 302 if url == "/en/vault/" else 200)


DESKTOP, PHONE = (1440, 900, False), (390, 844, True)
BOOK = "The River Notebook"
# Where each link of the shell leads, by its words.
MENU = {"Library": "/en/explore/", "Read": "/en/explore/?format=reader", "Listen": "/en/explore/?format=audio",
        "Watch": "/en/explore/?format=video", "Learn": "/en/learn/", "Earnalism Pass": "/en/pass/"}
FOOTER = {"Explore": "/en/explore/", "Learn": "/en/learn/", "Series": "/en/series/", "Earnalism Pass": "/en/pass/", "Contact": "/en/contact/",
          "Privacy": "/en/privacy/", "Terms": "/en/terms/", "Refunds": "/en/refunds/"}
# The tab bar, for a guest and for a member.
TABS = {"guest": {"Library": "/en/explore/", "Listen": "/en/explore/?format=audio", "Learn": "/en/learn/",
                  "Vault": "/en/sign-in/?return_to=/en/vault/", "You": "/en/sign-in/?return_to=/en/settings/"},
        "member": {"Library": "/en/explore/", "Listen": "/en/explore/?format=audio", "Learn": "/en/learn/",
                   "Vault": "/en/vault/", "You": "/en/settings/"}}


def heading(markup):
    """The words of a page's h1."""
    return " ".join(html.unescape(re.sub(r"<[^>]+>", "", re.search(r"<h1\b[^>]*>(.*?)</h1>", markup, re.S)[1])).split())


class JourneyCase(ProductionLikeTestCase):
    """Moving about the site by pointer and by keyboard. Before a page is left, what it asks for after it has loaded must
    be answered: a request cut off by leaving can be logged as a console error (WebKit), which is a fault."""

    def go(self, page, url):
        page.goto(url)
        page.wait_for_load_state("networkidle")

    def reach(self, page, url):
        """Waits for the page that a click or a form leads to."""
        page.wait_for_url(url)
        page.wait_for_load_state("networkidle")

    def arrive(self, page, path):
        """The browser is at this address, and the page shown is that page."""
        self.reach(page, self.live_server_url + path)
        client = self.client_class()
        if self.member:
            sign_in(client, self.member)
        wanted = heading(client.get(path).content.decode())
        page.wait_for_function("wanted => [...document.querySelectorAll('h1')].map(h => h.textContent.split(/\\s+/).filter(Boolean).join(' ')).join('|') === wanted", arg=wanted)

    def tab_to(self, page, target):
        """Moves the focus to the link with the Tab key alone."""
        element = target.element_handle()
        for _ in range(150):
            page.keyboard.press("Tab")
            if element.evaluate("element => element === document.activeElement"):
                return
        self.fail(f"the Tab key never reaches {target}")

    def activate(self, page, target, by):
        if by == "keyboard":
            self.tab_to(page, target)
            page.keyboard.press("Enter")
        else:
            target.click()

    def setUp(self):
        super().setUp()
        self.member = None



# Every link of the shell in two ways and two sizes is more pages a minute than one address may ask for; no reader does that.
@override_settings(MIDDLEWARE=UNLIMITED, **PRODUCTION)
class ShellJourneyTests(JourneyCase):
    """Run once for each engine: see load_tests at the end."""

    def test_the_header_menu_tabs_and_footer_lead_where_they_say(self):
        def places(role):
            yield DESKTOP, "#tt-nav", MENU
            yield DESKTOP, ".tt-foot__cols", FOOTER
            yield PHONE, "#tt-nav", MENU
            yield PHONE, ".tt-tabs", TABS[role]
            yield PHONE, ".tt-foot__cols", FOOTER
            if role == "guest":
                yield DESKTOP, ".tt-head__top", {"Sign in": "/en/sign-in/?return_to=/en/", "Start reading free": "/en/sign-up/?return_to=/en/explore/"}
                yield PHONE, "#tt-nav", {"Sign in": "/en/sign-in/?return_to=/en/", "Start reading free": "/en/sign-up/?return_to=/en/explore/"}
            else:
                yield DESKTOP, ".tt-head__top", {"Vault": "/en/vault/", "Your account": "/en/settings/"}
                yield PHONE, "#tt-nav", {"Vault": "/en/vault/"}

        for role in ("guest", "member"):
            self.member = get_user_model().objects.create_user("journey-menu@example.test", PASSWORD, is_verified=True) if role == "member" else None
            for by in ("pointer", "keyboard"):
                page, faults, at = None, [], None
                for size, place, links in places(role):
                    if at != size:
                        page, faults = self.watched(self.visitor(*size, user=self.member))
                        at = size
                    for words, path in links.items():
                        with self.subTest(role=role, by=by, width=size[0], place=place, link=words):
                            self.go(page, "/en/")
                            if size == PHONE and place == "#tt-nav":
                                self.activate(page, page.locator(".tt-menu-btn"), by)
                            link = page.locator(place).get_by_role("link", name=words, exact=True)
                            self.assertEqual(link.count(), 1)
                            self.activate(page, link, by)
                            self.arrive(page, path)
                            self.assertEqual(faults, [])
                # The logo leads home from another page.
                with self.subTest(role=role, by=by, link="logo"):
                    self.go(page, "/en/learn/")
                    self.activate(page, page.get_by_role("link", name="Earnalism home"), by)
                    self.arrive(page, "/en/")


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend", **PRODUCTION)
class ReaderJourneyTests(JourneyCase):
    """Run once for each engine: see load_tests at the end. The rate limiter is on, as in production."""

    def book(self):
        """(title address, sample address, the text the sample shows, the text it keeps back)"""
        unit = Edition.objects.get(pk=ENGLISH).live_revision.units.first()
        paragraphs = [paragraph.text for paragraph in unit.paragraphs.order_by("ordinal")]
        return f"/en/titles/{ENGLISH}/", f"/en/read/{ENGLISH}/{unit.pk}/", paragraphs[0], paragraphs[-1]

    def test_a_guest_goes_from_the_home_page_to_a_book_and_its_sample(self):
        title, sample, shown, kept = self.book()
        for size, by in ((DESKTOP, "pointer"), (PHONE, "pointer"), (DESKTOP, "keyboard")):
            with self.subTest(size=size, by=by):
                page, faults = self.watched(self.visitor(*size))
                self.go(page, "/en/")
                shell = ".tt-tabs" if size == PHONE else "#tt-nav"
                self.activate(page, page.locator(shell).get_by_role("link", name="Library", exact=True), by)
                self.arrive(page, "/en/explore/")
                self.activate(page, page.locator(f"main a[href='{title}']").filter(has_text=BOOK).first, by)
                self.arrive(page, title)
                self.assertEqual(page.locator("h1").inner_text(), BOOK)
                self.activate(page, page.get_by_role("link", name="Read the free preview"), by)
                page.wait_for_url(self.live_server_url + sample)
                page.get_by_text("You have reached the end of the free preview.").first.wait_for()
                text = page.locator("main").inner_text()
                self.assertIn(shown, text)
                self.assertNotIn(kept, page.content())
                self.assertEqual(faults, [])

    def mailed(self, path):
        """Sends the queued mail and returns the newest link of this kind in it, as the reader would open it."""
        sent = len(mail.outbox)
        call_command("run_maintenance", stdout=io.StringIO())
        self.assertEqual(len(mail.outbox), sent + 1, "one email was sent")
        link = re.search(re.escape(self.live_server_url + path) + r"\?\S+", mail.outbox[-1].body)
        self.assertIsNotNone(link, mail.outbox[-1].body)
        return link[0]

    def submit(self, page):
        page.locator("form[data-auth-form] button[type=submit]").click()

    def fill(self, page, email=None, password=None):
        if email:
            page.locator("#auth-email").fill(email)
        if password:
            page.locator("#auth-password").fill(password)
            page.locator("input[name=password_purpose_consent]").check()
        self.submit(page)

    def refused(self, page, key):
        alert = page.get_by_role("alert")
        alert.wait_for()
        self.assertEqual(alert.inner_text(), STRINGS[key][0])
        page.wait_for_load_state("networkidle")

    def said(self, page, key):
        page.get_by_text(STRINGS[key][0], exact=True).wait_for()
        page.wait_for_load_state("networkidle")

    def test_an_account_is_made_from_a_sample_verified_signed_out_and_given_a_new_password(self):
        """Five sign-ins are sent, which is all that one address may send in a quarter of an hour."""
        title, sample, shown, kept = self.book()
        email = "journey-reader@example.test"
        users = get_user_model().objects
        page, faults = self.watched(self.visitor(*DESKTOP))
        self.go(page, sample)
        page.get_by_role("main").get_by_role("link", name="Sign in free").first.click()
        self.reach(page, "**/en/sign-in/**")
        page.locator(".tt-au-links").get_by_role("link", name=STRINGS["sign_up"][0]).click()
        self.reach(page, "**/en/sign-up/**")
        self.assertIn(sample, parse_qs(urlsplit(page.url).query)["return_to"][0])

        # Neither box ticked, then one: the browser keeps the form back.
        posted = []
        page.on("request", lambda request: posted.append(request.url) if request.method == "POST" and "/en/sign-up/" in request.url else None)
        page.locator("#display-name").fill("Journey Reader")
        page.locator("#auth-email").fill(email)
        page.locator("#auth-password").fill(PASSWORD)
        self.submit(page)
        page.locator("input[name=account_terms_consent]").check()
        self.submit(page)
        page.wait_for_timeout(500)
        self.assertEqual(posted, [])
        page.locator("input[name=password_purpose_consent]").check()
        self.submit(page)
        self.said(page, "registration_sent")
        self.assertFalse(users.get(email=email).is_verified)
        verification = self.mailed("/auth/verify/")

        # Not yet verified: the same answer as a wrong password.
        self.go(page, "/en/sign-in/")
        self.fill(page, email, PASSWORD)
        self.refused(page, "invalid_credentials")

        self.go(page, verification)
        self.assertFalse(users.get(email=email).is_verified, "opening the link does not use it")
        self.submit(page)
        self.said(page, "verified")
        self.assertTrue(users.get(email=email).is_verified)

        # Back to the sample's sign-in link, as a reader who goes on reading.
        self.go(page, sample)
        page.get_by_role("main").get_by_role("link", name="Sign in free").first.click()
        self.reach(page, "**/en/sign-in/**")
        self.fill(page, email, "Not-The-Passphrase-99")
        self.refused(page, "invalid_credentials")
        self.fill(page, password=PASSWORD)
        page.wait_for_url(f"{self.live_server_url}{sample}**")
        page.get_by_text(kept).wait_for()
        page.wait_for_load_state("networkidle")

        # The page asks for the account after it has loaded; signing out first would have the last of those refused.
        self.go(page, "/en/settings/")
        page.get_by_role("main").get_by_role("button", name="Sign out", exact=True).click()
        self.reach(page, self.live_server_url + "/en/")
        self.go(page, "/en/vault/")
        self.assertEqual(urlsplit(page.url).path, "/en/sign-in/")
        self.go(page, sample)
        page.get_by_text("You have reached the end of the free preview.").first.wait_for()
        self.assertNotIn(kept, page.content())

        self.go(page, "/en/sign-in/")
        page.get_by_role("link", name=STRINGS["forgot_password"][0]).click()
        self.reach(page, "**/en/password-reset/**")
        self.fill(page, email)
        self.said(page, "recovery_sent")
        reset = self.mailed("/auth/reset/")
        self.go(page, reset)
        self.fill(page, password=NEW_PASSWORD)
        self.said(page, "password_changed")
        # That page has no form of its own: the header's link is the way in.
        page.locator(".tt-head__top").get_by_role("link", name="Sign in", exact=True).click()
        self.reach(page, "**/en/sign-in/**")
        self.fill(page, email, PASSWORD)
        self.refused(page, "invalid_credentials")
        self.fill(page, password=NEW_PASSWORD)
        page.wait_for_load_state("networkidle")
        self.go(page, "/en/vault/")
        self.assertEqual(urlsplit(page.url).path, "/en/vault/")

        # The used link works once. The page that signed in also ends that member's session on a reset.
        other, _ = self.watched(self.visitor(*DESKTOP))
        other.goto(reset)
        self.fill(other, password=PASSWORD)
        self.refused(other, "token_expired")
        self.assertTrue(users.get(email=email).check_password(NEW_PASSWORD))
        self.assertEqual(faults, [])

    def test_a_list_that_does_not_exist_is_said_to_be_missing(self):
        self.member = get_user_model().objects.create_user("journey-list@example.test", PASSWORD, is_verified=True)
        page, faults = self.watched(self.visitor(*DESKTOP, user=self.member))
        page.goto(f"/en/vault/lists/{uuid.uuid4()}/")
        page.get_by_role("main").get_by_text("We could not find that page.").wait_for()
        refusals = [fault for fault in faults if fault.startswith("answer: ")]
        self.assertEqual(len(refusals), 1, faults)
        self.assertIn("answer: 404 ", refusals[0])
        self.assertIn("/api/v1/me/lists/", refusals[0])
        self.assertEqual([fault for fault in faults if fault.startswith(("script", "policy", "outside"))], [])

    def offline_context(self):
        context = self.browser.new_context(base_url=self.live_server_url, viewport={"width": 390, "height": 844}, service_workers="allow")
        self.addCleanup(context.close)
        return context

    def test_with_downloads_on_a_reader_without_a_network_gets_the_offline_page(self):
        if self.engine != "chromium":
            self.skipTest("only Chromium is known to take a service worker's requests off the network in Playwright")
        with override_settings(FEATURES={**PRODUCTION["FEATURES"], "offline_text_audio": True}):
            context = self.offline_context()
            page, faults = self.watched(context)
            page.goto("/en/")
            page.wait_for_function("() => navigator.serviceWorker.controller !== null", timeout=30000)
            ground = page.evaluate("getComputedStyle(document.body).backgroundColor")
            page.wait_for_load_state("networkidle")
            self.assertEqual(faults, [])
            context.set_offline(True)
            answer = page.goto("/en/explore/")
            self.assertTrue(answer.from_service_worker)
            page.get_by_role("heading", level=1, name="Your offline library").wait_for()
            page.get_by_text("No complete download is stored on this device.").wait_for()
            self.assertEqual(page.evaluate("getComputedStyle(document.body).backgroundColor"), ground, "styled from what the worker keeps")
            context.set_offline(False)
            page.goto("/en/explore/")
            self.assertEqual(page.locator("h1").count(), 1)
            self.assertNotEqual(page.locator("h1").inner_text(), "Your offline library")

    def test_with_downloads_off_no_worker_is_left_on_the_reader_s_device(self):
        """As in production today: the offline page is only there at its own address (test_downloads_page)."""
        page, faults = self.watched(self.offline_context())
        page.goto("/en/")
        page.wait_for_load_state("networkidle")
        self.assertEqual(page.evaluate("async () => (await navigator.serviceWorker.getRegistrations()).length"), 0)
        self.assertEqual(faults, [])


def load_tests(loader, standard_tests, pattern):
    """The server-side matrices once; the browser journeys once for each engine."""
    suite = unittest.TestSuite()
    for case in (UnknownAndWrongRequestTests, RefusedFormTests, LimitedFormTests, MemberPageTests, ClosedRegionTests):
        suite.addTests(loader.loadTestsFromTestCase(case))
    for engine in chosen_engines():
        for journeys in (ShellJourneyTests, ReaderJourneyTests):
            name = journeys.__name__.removesuffix("Tests") + engine.title() + "Tests"
            case = type(name, (journeys,), {"engine": engine, "__module__": __name__, "__qualname__": name})
            suite.addTests(loader.loadTestsFromTestCase(case))
    return suite
