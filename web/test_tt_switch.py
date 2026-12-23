"""The design switch: the setting and the staff preview choose the shell and page templates; under "bf" nothing changes."""
import os
import subprocess
import sys
import tempfile
from hashlib import sha256
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.http import HttpResponse
from django.test import RequestFactory, TestCase, override_settings

from .design import active_design, apply_preview, resolve_template, shell_template
from .tt_testing import TTPageCase, sign_in

# templates/web/base.html as it was before it became the chooser; the bf shell is that file, moved. One line has changed since:
# the install manifest is linked from the site's own origin (23 December 2026), which the test undoes before hashing.
OLD_BASE_SHA256 = "d21ba1336d260c7fd90ee41e7c92feb5f2b7d1859d9e57c18ba257da78a101c9"
PASSWORD = "Local-Design-Switch-2026"
TT_SHELL = '<!doctype html><html><body data-tt="shell"><main id="main">{% block content %}{% endblock %}</main></body></html>'


def fixture_dir_holding(case, name, source="tt fixture"):
    directory = tempfile.TemporaryDirectory()
    case.addCleanup(directory.cleanup)
    path = Path(directory.name) / name
    path.parent.mkdir(parents=True)
    path.write_text(source)
    return directory.name


def with_extra_dir(directory):
    return [{**settings.TEMPLATES[0], "DIRS": [directory, *settings.TEMPLATES[0]["DIRS"]]}]


class DesignSwitchTests(TestCase):
    def test_default_design_is_bf_and_serves_todays_shell(self):
        self.assertEqual(active_design(), "bf")
        response = self.client.get("/en/pass/")
        self.assertIn('class="bf-head"', response.content.decode())
        self.assertEqual(response.context["design"], "bf")
        self.assertEqual(response.context["shell_template"], "web/shell_bf.html")

    def test_tt_falls_back_to_the_bf_page_when_no_tt_template_exists(self):
        self.assertEqual(resolve_template("web/does_not_exist.html", "tt"), "web/does_not_exist.html")

    def test_tt_shell_falls_back_until_it_exists(self):
        self.assertEqual(shell_template("bf"), "web/shell_bf.html")
        with self.settings(TEMPLATES=with_extra_dir(fixture_dir_holding(self, "web/tt/shell.html"))):
            self.assertEqual(shell_template("tt"), "web/tt/shell.html")
            self.assertEqual(shell_template("bf"), "web/shell_bf.html")

    def test_tt_page_template_is_chosen_when_present(self):
        with self.settings(TEMPLATES=with_extra_dir(fixture_dir_holding(self, "web/tt/pass.html"))):
            self.assertEqual(resolve_template("web/pass.html", "tt"), "web/tt/pass.html")
            self.assertEqual(resolve_template("web/pass.html", "bf"), "web/pass.html")

    def test_tt_setting_serves_the_tt_page_template_to_a_guest(self):
        directory = fixture_dir_holding(self, "web/tt/pass.html", "tt pass page")
        with self.settings(MAISON_DESIGN="tt", TEMPLATES=with_extra_dir(directory)):
            self.assertEqual(self.client.get("/en/pass/").content.decode(), "tt pass page")

    def test_unknown_design_stops_startup(self):
        # The real settings module, in a fresh process: the check there is what stops a mistyped deployment.
        check = subprocess.run([sys.executable, "manage.py", "check"], cwd=settings.BASE_DIR, capture_output=True,
                               text=True, timeout=60, env={**os.environ, "MAISON_ENV": "test", "MAISON_DESIGN": "blue"})
        self.assertNotEqual(check.returncode, 0)
        self.assertIn("ImproperlyConfigured: MAISON_DESIGN", check.stderr)

    def test_bf_shell_is_byte_identical_to_the_old_base(self):
        shell = Path(settings.BASE_DIR) / "templates/web/shell_bf.html"
        new, old = b"{% url 'web:webmanifest' %}", b"{% static 'maison/icons/site.webmanifest' %}"
        self.assertEqual(shell.read_bytes().count(new), 1)
        self.assertEqual(sha256(shell.read_bytes().replace(new, old)).hexdigest(), OLD_BASE_SHA256)


class StaffPreviewTests(TestCase):
    def setUp(self):
        override = override_settings(TEMPLATES=with_extra_dir(fixture_dir_holding(self, "web/tt/shell.html", TT_SHELL)))
        override.enable()
        self.addCleanup(override.disable)
        users = get_user_model().objects
        self.staff = users.create_user("design-staff@example.test", PASSWORD, is_verified=True, is_staff=True)
        self.member = users.create_user("design-member@example.test", PASSWORD, is_verified=True)

    def assert_shell(self, response, design):
        html = response.content.decode()
        self.assertIn('data-tt="shell"' if design == "tt" else 'class="bf-head"', html)
        self.assertEqual(response.context["design"], design)

    def test_staff_query_sets_the_cookie_and_the_next_request_is_tt(self):
        sign_in(self.client, self.staff)
        cookie = self.client.get("/en/pass/?design=tt").cookies["maison_design"]
        self.assertEqual(cookie.value, "tt")
        self.assertTrue(cookie["httponly"])
        self.assertEqual(cookie["samesite"], "Lax")
        self.assertEqual(cookie["max-age"], 12 * 60 * 60)
        self.assertFalse(cookie["secure"])
        self.assert_shell(self.client.get("/en/pass/"), "tt")

    def test_cookie_is_secure_outside_local(self):
        # Called directly: a whole request with LOCAL off is refused before it reaches the page.
        request = RequestFactory().get("/en/pass/?design=tt")
        request.user = self.staff
        response = HttpResponse()
        with self.settings(LOCAL=False):
            apply_preview(request, response)
        self.assertTrue(response.cookies["maison_design"]["secure"])

    def test_staff_query_bf_removes_the_cookie(self):
        sign_in(self.client, self.staff)
        self.client.cookies["maison_design"] = "tt"
        cookie = self.client.get("/en/pass/?design=bf").cookies["maison_design"]
        self.assertEqual((cookie.value, cookie["max-age"]), ("", 0))
        self.assert_shell(self.client.get("/en/pass/"), "bf")

    def test_guest_and_member_are_never_switched(self):
        for user in (None, self.member):
            with self.subTest(user=user):
                self.client.logout()
                if user:
                    sign_in(self.client, user)
                response = self.client.get("/en/pass/?design=tt")
                self.assertEqual(response.wsgi_request.user.is_authenticated, bool(user))
                self.assertNotIn("maison_design", response.cookies)
                self.assert_shell(response, "bf")
                self.client.cookies["maison_design"] = "tt"
                self.assert_shell(self.client.get("/en/pass/"), "bf")
                self.assertNotIn("maison_design", self.client.get("/en/pass/?design=bf").cookies)


class ParityHelperTests(TTPageCase):
    """The helper later page tasks rely on: it must notice each kind of item a tt page loses."""
    BF = ('<body data-route="x"><main data-player><a href="/en/a/">a</a><form method="post" action="/en/save/">'
          '<input name="b"><button name="a">go</button></form></main><p id="kept"></p>'
          '<script type="module" src="/static/maison/dist/shell-K5ZY7OD4.js"></script></body>')

    def compare(self, tt, **kwargs):
        self.both = lambda url, user=None: (self.BF, tt)
        self.assert_parity("/en/", **kwargs)

    def test_same_items_in_new_markup_pass(self):
        self.compare(self.BF.replace("K5ZY7OD4", "AAAAAAA1").replace("<p ", "<div ").replace('"b"><button name="a">go</button>',
                                                                                              '"a"><select name="b"></select>'))

    def test_each_lost_item_is_reported_unless_dropped_by_name(self):
        lost = ["kept", "data-route", "data-player", "/en/a/", ("post", "/en/save/", ("a", "b")), "shell.js"]
        with self.assertRaises(AssertionError) as raised:
            self.compare("<body><main></main></body>")
        for item in lost:
            self.assertIn(repr(item), str(raised.exception))
        self.compare("<body><main></main></body>", dropped=lost)

    def test_a_dropped_entry_can_be_worked_out_from_the_present_page(self):
        self.bf_context = {"first": "/en/a/"}
        rest = ["kept", "data-route", "data-player", ("post", "/en/save/", ("a", "b")), "shell.js"]
        self.compare("<body><main></main></body>", dropped=[*rest, lambda context: context["first"]])
        for entry in (lambda context: None, lambda context: "/en/b/"):
            with self.assertRaises(AssertionError) as raised:
                self.compare("<body><main></main></body>", dropped=[*rest, entry])
            self.assertIn("'/en/a/'", str(raised.exception))

    def test_losing_one_of_two_identical_forms_is_reported(self):
        form = '<form method="post" action="/en/remove/"><input name="id"></form>'
        self.both = lambda url, user=None: (f"<main>{form}{form}</main>", f"<main>{form}</main>")
        with self.assertRaises(AssertionError) as raised:
            self.assert_parity("/en/")
        self.assertIn(repr(("post", "/en/remove/", ("id",))), str(raised.exception))
        self.assert_parity("/en/", dropped=[("post", "/en/remove/", ("id",))])

    def test_named_template_must_be_the_one_the_tt_render_used(self):
        with self.assertRaises(AssertionError) as raised:
            self.assert_parity("/en/pass/", template="web/tt/does_not_exist.html")
        self.assertIn("web/tt/does_not_exist.html", str(raised.exception))
        directory = fixture_dir_holding(self, "web/tt/pass.html", "{% extends 'web/pass.html' %}")
        with self.settings(TEMPLATES=with_extra_dir(directory)):
            self.assert_parity("/en/pass/", template="web/tt/pass.html")

    def test_policy_check_fails_on_inline_style_only(self):
        self.assert_policy_clean('<link rel="stylesheet" href="x.css"><p class="style">ok</p>')
        for html in ('<p style="color:red">x</p>', "<style>p{}</style>"):
            with self.subTest(html=html), self.assertRaises(AssertionError):
                self.assert_policy_clean(html)

    def test_both_renders_one_url_under_each_design(self):
        directory = fixture_dir_holding(self, "web/tt/shell.html", TT_SHELL)
        with self.settings(TEMPLATES=with_extra_dir(directory)):
            bf, tt = TTPageCase.both(self, "/en/pass/")
        self.assertIn('class="bf-head"', bf)
        self.assertIn('data-tt="shell"', tt)

    def test_both_renders_a_given_user_signed_in(self):
        user = get_user_model().objects.create_user("design-parity@example.test", PASSWORD, is_verified=True)
        for html in self.both("/en/pass/", user=user):
            self.assertIn('data-member="true"', html)
