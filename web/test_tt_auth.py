"""The account pages of the Thread and Tongues design: for every auth_mode and every answer the server gives, the same
form, words, order and announcements as the present page."""
import re
from html.parser import HTMLParser
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction
from django.test import SimpleTestCase, override_settings

from accounts.models import EmailActionToken
from accounts.services import _token_value, request_email_verification, request_magic_signin, request_password_reset
from accounts.test_security_p1 import freeze_rate_windows

from .i18n import STRINGS
from .middleware import IN_APP_TOKEN
from .test_tt_library import main, words
from .test_tt_shell import motion_offences
from .test_tt_thread import colour_offences, declarations
from .tt_testing import TTPageCase, sign_in

TEMPLATE = "web/tt/auth.html"
CSS = Path(settings.BASE_DIR) / "static/maison/tt/pages.css"
PASSPHRASE = "Original-Auth-Passphrase-47"
CONSENT = {"password_purpose_consent": "on", "password_purpose_version": "password-account-v1"}
DECLARED = {"account_capacity": "adult", "account_notice_version": "india-account-v1", "account_terms_consent": "on"}
RETURN = "/en/vault/?tab=lists"
ALL_WAYS = {**settings.FEATURES, "google_oauth": True, "email_link": True}
NO_WAYS = {**settings.FEATURES, "google_oauth": False, "email_link": False}
VOID = {"input", "img", "br", "hr"}


class _Outline(HTMLParser):
    """<main> in order, as one list: each tag with all its attributes except class, each piece of text, each closing tag.
    Only what cannot change the page's behaviour is left out: classes, a <div> or <span> with nothing but a class,
    the value of the CSRF token, and the burgundy panel (.tt-au-side), which the tests check on its own."""

    def __init__(self, html):
        super().__init__()
        self.items, self._open = [], []
        self.feed(html)
        self.close()

    def _hidden(self):
        return any(kind == "side" for _, kind in self._open)

    def handle_starttag(self, tag, attrs):
        side = "tt-au-side" in (dict(attrs).get("class") or "")
        kept = sorted((name, value) for name, value in attrs if name != "class")
        if ("name", "csrfmiddlewaretoken") in kept:
            kept = [(name, "TOKEN" if name == "value" and value else value) for name, value in kept]
        bare = tag in ("div", "span") and not kept
        if tag not in VOID:
            self._open.append((tag, "side" if side else "bare" if bare else "kept"))
        if tag != "main" and not bare and not self._hidden():
            self.items.append((tag, *kept))

    def handle_endtag(self, tag):
        hidden = self._hidden()
        opened, kind = self._open.pop()
        assert opened == tag, f"<{opened}> closed by </{tag}>"
        if kind == "kept" and tag != "main" and not hidden:
            self.items.append("/" + tag)

    def handle_data(self, data):
        text = " ".join(data.split())
        if text and not self._hidden():
            self.items.append(text)


def alert(html):
    return re.search(r'<p class="error-notice" role="alert" tabindex="-1" autofocus>([^<]*)</p>', html)


@override_settings(MAISON_DESIGN="tt")
class AuthCase(TTPageCase):
    def setUp(self):
        super().setUp()
        freeze_rate_windows(self)
        self.user = get_user_model().objects.create_user("tt-auth@example.test", PASSPHRASE, is_verified=True)

    def same(self, ask, status=200, user=None):
        """`ask(client)` is made once under each design, from the same state of the database; returns the tt page."""
        answers = []
        for design in ("bf", "tt"):
            client = self.client_class()
            with transaction.atomic(), override_settings(MAISON_DESIGN=design):
                if user:
                    sign_in(client, user)
                answers.append(ask(client))
                transaction.set_rollback(True)
        bf, tt = answers
        self.assertEqual((bf.status_code, tt.status_code), (status, status))
        self.assertIn("web/auth.html", [template.name for template in bf.templates])
        self.assertIn(TEMPLATE, [template.name for template in tt.templates])
        for header in ("Cache-Control", "Referrer-Policy", "Retry-After"):
            self.assertEqual(bf.get(header), tt.get(header), header)
        old, new = bf.content.decode(), tt.content.decode()
        eyebrow = '<p class="eyebrow">Your place is waiting.</p>'
        self.assertEqual(old.count(eyebrow), 1)
        self.assertEqual(_Outline(main(old).replace(eyebrow, "")).items, _Outline(main(new)).items)
        self.assertEqual(re.search(r'<script id="auth-bootstrap".*?</script>', old)[0], re.search(r'<script id="auth-bootstrap".*?</script>', new)[0])
        self.assertEqual(main(new).count("Your place is waiting."), 1)
        self.assertEqual(len(re.findall("<h1", new)), 1)
        self.assert_policy_clean(new)
        return new

    def link(self, request, purpose, landing):
        """The address in the email the server would send."""
        request(self.user.email)
        action = EmailActionToken.objects.get(user=self.user, purpose=purpose, consumed_at__isnull=True)
        return f"/auth/{landing}/?token={_token_value(action)}&locale=en&return_to={RETURN}"


class AuthPageTests(AuthCase):
    PAGES = ("sign-in", "sign-up", "password-reset", "email-sign-in", "independent-account")

    def test_every_page_is_the_present_one_for_a_guest_and_a_member(self):
        for features in (ALL_WAYS, NO_WAYS):
            for name in self.PAGES:
                if name == "email-sign-in" and features is NO_WAYS:
                    continue
                for query in ("", f"?return_to={RETURN}", "?return_to=https://elsewhere.example/"):
                    for user in (None, self.user):
                        url = f"/en/{name}/{query}"
                        with self.subTest(url=url, member=bool(user), google=features["google_oauth"]), override_settings(FEATURES=features):
                            html = self.same(lambda client: client.get(url), user=user)
                            self.assert_parity(url, user, template=TEMPLATE)
                            self.assertNotIn("elsewhere.example", html)

    def test_each_form_posts_to_its_own_address_with_its_own_fields(self):
        """Pinned here too, so that the pair cannot drift together."""
        consent = ["password_purpose_consent", "password_purpose_version"]
        declared = ["account_capacity", "account_notice_version", "account_terms_consent"]
        expected = {"sign-in": ["email", "password", *consent],
                    "sign-up": [*declared, "display_name", "email", "password", *consent],
                    "password-reset": ["email"], "email-sign-in": ["email"],
                    "independent-account": [*declared, "email", "password", *consent]}
        with override_settings(FEATURES={**ALL_WAYS, "google_oauth": False}):
            for name, fields in expected.items():
                html = self.client.get(f"/en/{name}/").content.decode()
                forms = re.findall(r"<form.*?</form>", main(html), re.S)
                self.assertEqual(len(forms), 1, name)
                self.assertIn('<form data-auth-form method="post" autocomplete="on" aria-describedby="auth-form-status">', forms[0])
                self.assertEqual(re.findall(r'\bname="([^"]+)"', forms[0]), ["csrfmiddlewaretoken", "return_to", *fields], name)

    def test_the_links_in_emails_open_the_same_confirmations(self):
        reset = self.link(request_password_reset, "password_reset", "reset")
        self.assertIn('autocomplete="new-password"', self.same(lambda client: client.get(reset)))
        with override_settings(FEATURES=ALL_WAYS):
            sign_in_link = self.link(request_magic_signin, "magic_signin", "sign-in")
            self.assertIn("Confirm sign in", self.same(lambda client: client.get(sign_in_link)))
        self.user.is_verified = False
        self.user.save()
        verify = self.link(request_email_verification, "verify_email", "verify")
        self.same(lambda client: client.get(verify))
        self.assertIn('class="notice" role="status"', self.same(lambda client: client.post(verify)))

    def test_accounts_are_for_adults_is_said_before_the_form(self):
        for google in (True, False):
            with override_settings(FEATURES={**ALL_WAYS, "google_oauth": google}):
                html = main(self.client.get("/en/sign-up/").content.decode())
            self.assertIn("Accounts are for adults aged 18 or older", words(html))
            self.assertLess(html.index("Accounts are for adults aged 18 or older"), html.index("<form"))
            self.assertIn("I am 18 or older. I agree to the", words(html[html.index("data-auth-form"):]))

    def test_google_is_offered_only_when_enabled_and_never_in_the_store_app(self):
        def ask(url, app=False):
            return lambda client: client.get(url, **({"HTTP_USER_AGENT": f"Mozilla/5.0 {IN_APP_TOKEN}1.0"} if app else {}))
        for url in ("/en/sign-in/", "/en/sign-up/"):
            with override_settings(FEATURES=ALL_WAYS):
                self.assertIn("/api/v1/auth/google", self.same(ask(url)))
                self.assertNotIn("oogle", re.sub(r"Cloudflare and Google Workspace", "", main(self.same(ask(url, app=True)))))
            with override_settings(FEATURES=NO_WAYS):
                self.assertNotIn("/api/v1/auth/google", self.same(ask(url)))

    def test_nothing_comes_from_another_site(self):
        with override_settings(FEATURES=ALL_WAYS):
            html = main(self.client.get("/en/sign-in/").content.decode())
        self.assertEqual(re.findall(r'(?:src|href|action)="((?:https?:)?//[^"]+)"', html), [])

    def test_the_panel_is_decoration_and_carries_only_the_present_line(self):
        html = main(self.client.get("/en/sign-in/").content.decode())
        panel = html[html.index('class="tt-au-side'):]
        bengali = STRINGS["your_place"][1]
        self.assertEqual(words("<" + panel), f"{bengali} Your place is waiting.")
        self.assertRegex(panel, rf'lang="bn">{bengali}<')
        self.assertNotRegex(panel, "<(a|button|input|form|h[1-6])[ >]")
        for picture in re.findall("<img[^>]*>", panel):
            self.assertIn('alt=""', picture)


@override_settings(FEATURES=ALL_WAYS)
class AuthAnswerTests(AuthCase):
    def post(self, name, **data):
        return lambda client: client.post(f"/en/{name}/", {"return_to": RETURN, **data})

    def said(self, html, key):
        self.assertIsNotNone(alert(html), "the error is announced")
        self.assertEqual(words(alert(html)[1].replace("&#x27;", "'")), STRINGS[key][0])

    def test_sign_in(self):
        right = {"email": self.user.email, "password": PASSPHRASE, **CONSENT}
        html = self.same(self.post("sign-in", **{**right, "password": "wrong-password-value"}), 403)
        self.said(html, "invalid_credentials")
        self.assertIn(f'value="{self.user.email}"', html)
        self.assertNotIn("wrong-password-value", html)
        self.said(self.same(self.post("sign-in", email="not-an-address"), 400), "invalid_input")
        self.said(self.same(self.post("sign-in", email=self.user.email, password=PASSPHRASE), 400), "invalid_input")
        self.user.is_verified = False
        self.user.save()
        # The server does not say that this address exists; the same message names the verification link.
        self.said(self.same(self.post("sign-in", **right), 403), "invalid_credentials")

    def test_too_many_attempts_say_wait(self):
        def ask(client):
            for _ in range(5):
                self.post("sign-in", email=self.user.email, password="wrong-password-value", **CONSENT)(client)
            return self.post("sign-in", email=self.user.email, password=PASSPHRASE, **CONSENT)(client)
        self.said(self.same(ask, 429), "sign_in_rate_limited")

    def test_too_many_requests_on_the_other_forms_say_wait_in_their_own_form(self):
        from core.api import DomainError
        limited = mock.patch("core.rate_limits._public_auth_limit", side_effect=DomainError("rate_limited", "Wait.", 429))
        for name in ("sign-up", "password-reset", "email-sign-in", "independent-account"):
            with self.subTest(name), limited:
                self.said(self.same(self.post(name, email=self.user.email), 429), "sign_in_rate_limited")

    def test_google_answers(self):
        for code, key in (("identity_link_required", "google_link_required"), ("invalid_oauth_state", "google_retry"), ("email_verification_required", "email_unverified"),
                          ("adult_declaration_required", "adult_declaration_required")):
            self.said(self.same(lambda client: client.get("/en/sign-in/", {"google_error": code})), key)
        self.assertIsNone(alert(self.same(lambda client: client.get("/en/sign-in/", {"google_error": "<unknown>"}))))

    def test_sign_up(self):
        new = {"email": "new@example.test", "password": PASSPHRASE, "display_name": 'A "new" <reader>', **CONSENT, **DECLARED}
        undeclared = self.same(self.post("sign-up", **{**new, "account_capacity": ""}), 422)
        self.said(undeclared, "adult_declaration_required")
        self.assertNotIn("new@example.test", undeclared)
        self.said(self.same(self.post("sign-up", **{**new, "email": "not-an-address"}), 400), "invalid_input")
        weak = self.same(self.post("sign-up", **{**new, "password": "12345"}), 422)
        self.said(weak, "invalid_input")
        self.assertIn('value="A &quot;new&quot; &lt;reader&gt;"', weak)
        sent = self.same(self.post("sign-up", **new))
        self.assertIn('<p class="notice" role="status">', sent)
        self.assertNotIn("data-auth-form", sent)

    def test_reset_and_email_link_requests(self):
        for name in ("password-reset", "email-sign-in"):
            self.said(self.same(self.post(name, email="not-an-address"), 400), "invalid_input")
            sent = self.same(self.post(name, email=self.user.email))
            self.assertIn('<p class="notice" role="status">', sent)

    def test_reset_confirmation(self):
        link = self.link(request_password_reset, "password_reset", "reset")
        self.said(self.same(lambda client: client.post(link, {"password": "12345", **CONSENT}), 422), "invalid_input")
        changed = self.same(lambda client: client.post(link, {"password": "Another-Auth-Passphrase-48", **CONSENT}))
        self.assertIn(STRINGS["password_changed"][0], changed)
        dead = "/auth/reset/?token=dead&locale=en"
        self.said(self.same(lambda client: client.post(dead, {"password": PASSPHRASE, **CONSENT}), 410), "token_expired")

    def test_email_link_confirmation(self):
        self.said(self.same(lambda client: client.post("/auth/sign-in/?token=dead&locale=en"), 410), "token_expired")

    def test_own_permission(self):
        self.said(self.same(self.post("independent-account", email="not-an-address"), 400), "invalid_input")
        wrong = {"email": self.user.email, "password": "wrong-password-value", **CONSENT, **DECLARED}
        with mock.patch("accounts.enrollment.become_independent_with_password") as change:
            self.assertIn('<p class="notice" role="status">', self.same(self.post("independent-account", **wrong)))
            from core.api import DomainError
            change.side_effect = DomainError("invalid_credentials", "No.", 401)
            self.said(self.same(self.post("independent-account", **wrong), 401), "independent_account_unavailable")

    def test_a_right_password_goes_to_the_same_place(self):
        response = self.post("sign-in", email=self.user.email, password=PASSPHRASE, **CONSENT)(self.client)
        self.assertRedirects(response, RETURN, fetch_redirect_response=False)


class AuthStyleTests(SimpleTestCase):
    def test_the_google_button_of_sign_up_is_as_wide_as_the_submit_button(self):
        css = CSS.read_text()
        for button in (".tt-au [data-auth-form]>.tt-btn", ".tt-au details>form>.tt-btn"):
            self.assertEqual(declarations(css, button).get("width"), "100%", button)

    def test_size_motion_colours_and_scope_keep_the_rules_of_the_design(self):
        css = CSS.read_text()
        self.assertIn(".tt-au", css)
        self.assertLessEqual(CSS.stat().st_size, 24 * 1024)
        self.assertEqual(motion_offences(css), [])
        self.assertEqual(colour_offences(css), [])
        for prelude in re.findall(r"([^{}@]+)\{(?=[^{}]*\})", re.sub(r"/\*.*?\*/", "", css, flags=re.S)):
            for selector in re.split(r",(?![^(]*\))", prelude):
                self.assertRegex(selector.strip(), r"^(\.tt-|body\.tt(?![-\w]))")
