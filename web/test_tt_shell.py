"""The tt shell: the follow strip, header, navigation, footer and phone tab bar around every page of the new design."""
import json
import re
import tempfile
from contextlib import contextmanager
from datetime import date
from html import unescape
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, override_settings
from django.utils.html import strip_tags

from accounts.models import Preferences

from .design import PREVIEW_COOKIE
from .social import is_confirmation, social_links
from .test_tt_thread import colour_offences, declarations
from .tt_testing import TTPageCase, sign_in

STATIC = Path(settings.BASE_DIR) / "static/maison"
READER = "/en/read/20000000-0000-4000-8000-000000000001/40000000-0000-4000-8000-000000000001/"
# The six accounts the owner confirmed on 2026-12-23, typed out here so that neither the code nor the contract checks itself.
ACCOUNTS = {"youtube": "https://www.youtube.com/@theearnalism", "instagram": "https://www.instagram.com/theearnalism/",
            "facebook": "https://www.facebook.com/theearnalism/", "x": "https://x.com/theearnalism",
            "linkedin": "https://www.linkedin.com/company/theearnalism/", "threads": "https://www.threads.com/@theearnalism"}
NOTHING = dict.fromkeys(ACCOUNTS, "")
NOTE = "Confirmed by the owner for the website: the six addresses in skills/x.json at commit " + "a1" * 20 + "."
CONFIRMED = f"2026-12-23 {NOTE}"
BAD_CONFIRMATIONS = ("", " ", "2026-12-23", "2026-12-23 ", "2026-13-01 owner", "2026-02-30 owner", "23-12-2026 owner",
                     "20261223 owner", "confirmed on 2026-12-23", "2026-12-23owner", "yes", None, True, ["2026-12-23 owner"],
                     f"2999-01-01 {NOTE}", "2026-12-23 NOT confirmed", "2026-12-23 owner", f"2026-12-23 NOT {NOTE}",
                     f"2026-12-23 {NOTE} Withdrawn.", "2026-12-23 " + NOTE.replace("Confirmed by", "Not confirmed by"))


def contract_faults(contract):
    """What is wrong with a social links contract: its keys, its confirmation, or an address that would not be shown."""
    if not isinstance(contract, dict) or set(contract) != {"schema", "confirmed", "links"}:
        return ["keys"]
    faults = [] if contract["schema"] == "social-links/v1" else ["schema"]
    links = contract["links"]
    well_formed = isinstance(links, dict) and set(links) == set(ACCOUNTS)
    filled = not well_formed or any(url != "" for url in links.values())
    # Nothing filled in needs no confirmation; anything written there, or any address, needs a whole one.
    if (filled or contract["confirmed"] != "") and not is_confirmation(contract["confirmed"]):
        faults.append("confirmed")
    if not well_formed:
        return [*faults, "links"]
    shown = {link["key"] for link in social_links(links)}
    return faults + [key for key, url in links.items() if url != "" and key not in shown]


@contextmanager
def contract_holding(links, confirmed=CONFIRMED):
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "social-links.json"
        path.write_text(json.dumps({"schema": "social-links/v1", "confirmed": confirmed, "links": links}), encoding="utf-8")
        with mock.patch("web.social.CONTRACT", path):
            yield


class SocialLinkTests(SimpleTestCase):
    def test_each_confirmed_account_is_returned(self):
        links = social_links(ACCOUNTS)
        self.assertEqual({link["key"]: link["url"] for link in links}, ACCOUNTS)
        self.assertEqual(links[0]["action"], "Subscribe")
        self.assertEqual(links[4], {"key": "linkedin", "name": "LinkedIn", "url": ACCOUNTS["linkedin"], "action": "Follow"})

    def test_order_is_fixed_whatever_the_order_given(self):
        links = social_links(dict(reversed(ACCOUNTS.items())))
        self.assertEqual([link["key"] for link in links], ["youtube", "instagram", "facebook", "x", "linkedin", "threads"])

    def test_any_address_but_the_confirmed_one_is_refused(self):
        refused = {
            "youtube": ["https://www.youtube.com/@theearnalism2", "https://www.youtube.com/watch?v=abc", "https://youtu.be/@theearnalism"],
            "instagram": ["https://www.instagram.com/theearnalism.com/", "https://www.facebook.com/theearnalism/"],
            "facebook": ["http://www.facebook.com/theearnalism/", "https://www.facebook.com/profile.php?id=1"],
            "x": ["https://x.com/earnalism", "https://twitter.com/theearnalism", "https://x.com.evil.example/theearnalism",
                  "https://x.com@evil.example/theearnalism", "https://notx.com/theearnalism", "https://x.com/theearnalism?next=/a",
                  "https://x.com/theearnalism/../someone", "https://[x.com/a", "HTTPS//x.com/theearnalism", "javascript:alert(1)",
                  None, 7, ["https://x.com/theearnalism"]],
            "linkedin": ["https://www.linkedin.com/company/earnalism-a-reo-enterprise-venture/", "https://www.linkedin.com/in/theearnalism/"],
            "threads": ["https://www.threads.net/@theearnalism", "https://www.threads.com/@someone"],
        }
        for key, values in refused.items():
            for value in values:
                with self.subTest(key=key, value=value):
                    self.assertEqual(social_links({key: value}), [])

    def test_shipped_contract_holds_the_six_confirmed_accounts(self):
        contract = json.loads((Path(settings.BASE_DIR) / "contracts/social-links.json").read_text(encoding="utf-8"))
        self.assertEqual(contract_faults(contract), [])
        self.assertEqual(contract["links"], ACCOUNTS)
        self.assertRegex(contract["confirmed"], r"^2026-12-23 .*[Oo]wner.*SOCIAL_BRAND\.json.*f116d0cd")
        self.assertEqual({link["key"]: link["url"] for link in social_links()}, ACCOUNTS)

    def test_accounts_match_the_brand_record(self):
        record = Path(settings.BASE_DIR) / "skills/earnalism-video/references/SOCIAL_BRAND.json"
        if not record.exists():
            self.skipTest("the brand record is not in this checkout")
        self.assertEqual(json.loads(record.read_text(encoding="utf-8"))["profiles"], ACCOUNTS)

    def test_confirmation_is_a_real_iso_date_followed_by_a_note(self):
        self.assertTrue(is_confirmation(CONFIRMED))
        for value in BAD_CONFIRMATIONS:
            with self.subTest(value=value):
                self.assertFalse(is_confirmation(value))

    def test_addresses_without_a_confirmation_show_nothing_and_fail_the_check(self):
        for value in BAD_CONFIRMATIONS:
            with self.subTest(value=value), contract_holding(ACCOUNTS, value):
                self.assertEqual(social_links(), [])
                self.assertEqual(contract_faults({"schema": "social-links/v1", "confirmed": value, "links": ACCOUNTS}), ["confirmed"])

    def test_contract_check_passes_empty_partial_and_full_and_names_a_bad_one(self):
        good = {"schema": "social-links/v1", "confirmed": CONFIRMED, "links": ACCOUNTS}
        self.assertEqual(contract_faults(good), [])
        self.assertEqual(contract_faults({**good, "confirmed": "", "links": NOTHING}), [])
        self.assertEqual(contract_faults({**good, "links": {**NOTHING, "x": ACCOUNTS["x"]}}), [])
        for value in ("http://x.com/theearnalism", "https://evil.example/theearnalism", "https://x.com/someone", "x.com/theearnalism", " ", None):
            with self.subTest(value=value):
                self.assertEqual(contract_faults({**good, "links": {**ACCOUNTS, "x": value}}), ["x"])
        for changed, fault in (({"schema": "social-links/v2"}, "schema"), ({"confirmed": None}, "confirmed"), ({"note": ""}, "keys"),
                               ({"links": {**ACCOUNTS, "tiktok": ""}}, "links"), ({"links": {"x": ""}}, "links")):
            with self.subTest(changed=changed):
                self.assertEqual(contract_faults({**good, **changed}), [fault])

    def test_empty_and_partial_contracts_show_only_what_is_filled_in(self):
        with contract_holding(NOTHING, ""):
            self.assertEqual(social_links(), [])
        with contract_holding({**NOTHING, "instagram": ACCOUNTS["instagram"], "threads": ACCOUNTS["threads"]}):
            self.assertEqual([link["key"] for link in social_links()], ["instagram", "threads"])

    def test_missing_or_malformed_contract_gives_no_links(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "social-links.json"
            with mock.patch("web.social.CONTRACT", path):
                self.assertEqual(social_links(), [])
                for body in (b"{", b"[]", b'{"links": []}', b'"x"', b"\xff", json.dumps({"links": ACCOUNTS}).encode(),
                             b"[" * 100_000, b'{"a":' * 100_000):
                    path.write_bytes(body)
                    with self.subTest(body=body[:80]):
                        self.assertEqual(social_links(), [])


@override_settings(MAISON_DESIGN="tt")
class ShellTests(TTPageCase):
    def setUp(self):
        super().setUp()
        self.member = get_user_model().objects.create_user("tt-shell@example.test", "Local-Shell-2026", is_verified=True)

    def html(self, url="/en/pass/", links=None, **headers):
        with mock.patch("web.views.social_links", return_value=social_links(links or {})):
            response = self.client.get(url, **headers)
        self.assertEqual(response.status_code, 200, url)
        self.assertIn("web/tt/shell.html", [template.name for template in response.templates])
        return response.content.decode()

    def part(self, html, opening, closing):
        self.assertIn(opening, html)
        start = html.index(opening)
        return html[start:html.index(closing, start)]

    def header(self, html):
        return self.part(html, "<header", "</header>")

    def tabs(self, html):
        return self.part(html, '<nav class="tt-tabs" aria-label="Sections">', "</nav>")

    def test_shell_keeps_every_hook_of_the_bf_shell(self):
        for url in ("/en/pass/", "/en/learn/", READER):
            for user in (None, self.member):
                with self.subTest(url=url, user=user):
                    self.assert_parity(url, user=user, template="web/tt/shell.html")

    def test_no_inline_styles(self):
        self.assert_policy_clean(self.html(links=ACCOUNTS))
        self.assert_policy_clean(self.html(READER))

    def test_body_keeps_the_present_classes_and_adds_tt(self):
        self.assertRegex(self.html(), r'<body [^>]*data-tt="shell"[^>]*class="room maison bf tt theme-light"')
        self.assertRegex(self.html(READER), r'<body [^>]*class="room maison bf tt theme-light room-focused bf-stage')

    def test_body_says_when_the_member_asked_for_less_motion(self):
        # tt.css stops movement, the page scroll included, by the two classes together: body.tt.reduced-motion.
        sign_in(self.client, self.member)
        for wanted in (False, True):
            Preferences.objects.update_or_create(user=self.member, defaults={"reduced_motion": wanted})
            for url in ("/en/", "/en/pass/", "/en/learn/", "/en/settings/", READER):
                with self.subTest(url=url, wanted=wanted):
                    classes = re.search(r'<body [^>]*class="([^"]*)"', self.html(url))[1].split()
                    self.assertIn("tt", classes)
                    self.assertEqual("reduced-motion" in classes, wanted)

    def test_stylesheets_load_in_order_with_tt_last(self):
        names = re.findall(r'<link rel="stylesheet" href="/static/maison/([^"?]+)', self.html())
        self.assertEqual(names[:5], ["fonts/typography.css", "app.css", "room/room.css", "bf/bf.css", "tt/tt.css"])

    def test_the_mini_player_styles_are_on_every_page(self):
        for url in ("/en/", "/en/explore/", "/en/learn/", READER):
            self.assertRegex(self.html(url), r'<link rel="stylesheet" href="/static/maison/tt/player\.css\?v=\w+">')

    def test_guest_sees_sign_in_and_start_and_member_sees_vault(self):
        header = self.header(self.html())
        self.assertIn('href="/en/sign-in/?return_to=', header)
        self.assertIn('href="/en/sign-up/?return_to=', header)
        self.assertNotIn('href="/en/vault/"', header)
        sign_in(self.client, self.member)
        header = self.header(self.html())
        self.assertIn('href="/en/vault/"', header)
        self.assertIn('href="/en/settings/"', header)
        self.assertNotIn("/en/sign-up/", header)
        self.assertNotIn("/en/sign-in/", header)

    def test_sign_in_page_does_not_offer_start_reading_twice(self):
        self.assertNotIn("/en/sign-up/", self.header(self.html("/en/sign-in/")))

    def test_navigation_order_and_current_page(self):
        nav = self.part(self.html("/en/explore/?format=audio"), '<nav class="tt-nav" id="tt-nav" aria-label="Main">', "</nav>")
        links = re.findall(r'<a class="tt-nav__a" href="([^"]+)"([^>]*)>([^<]+)</a>', nav)
        self.assertEqual([label for _, _, label in links], ["Library", "Read", "Listen", "Watch", "Learn", "Earnalism Pass"])
        self.assertEqual([label for _, state, label in links if 'aria-current="page"' in state], ["Listen"])

    def test_store_app_reader_gets_no_pass_link_in_header_or_tab_bar(self):
        html = self.html("/en/learn/", HTTP_USER_AGENT="Mozilla/5.0 EarnalismApp/1.0")
        self.assertNotIn("/en/pass/", self.header(html))
        self.assertNotIn("/en/pass/", self.tabs(html))
        self.assertNotIn("/en/pass/", self.part(html, "<footer", "</footer>"))
        self.assertIn("/en/pass/", self.header(self.html("/en/learn/")))

    def current_tabs(self, url):
        tabs = re.findall(r'<a class="tt-tab" href="[^"]+"([^>]*)>(.*?)</a>', self.tabs(self.html(url)), re.S)
        self.assertEqual([strip_tags(body).strip() for _, body in tabs], ["Library", "Listen", "Learn", "Vault", "You"])
        return [strip_tags(body).strip() for state, body in tabs if 'aria-current="page"' in state]

    def test_tab_bar_marks_the_current_section_and_is_absent_on_focused_pages(self):
        self.assertEqual(self.current_tabs("/en/learn/"), ["Learn"])
        self.assertEqual(self.current_tabs("/en/explore/"), ["Library"])
        self.assertEqual(self.current_tabs("/en/explore/?format=audio"), ["Listen"])
        self.assertEqual(self.current_tabs("/en/series/"), ["Library"])
        self.assertEqual(self.current_tabs("/en/pass/"), [])
        self.assertNotIn('aria-label="Sections"', self.html(READER))
        sign_in(self.client, self.member)
        self.assertEqual(self.current_tabs("/en/vault/"), ["Vault"])
        self.assertEqual(self.current_tabs("/en/settings/"), ["You"])

    def test_tab_bar_sends_a_guest_through_sign_in_and_back(self):
        tabs = self.tabs(self.html("/en/learn/"))
        self.assertIn('href="/en/sign-in/?return_to=/en/vault/"', tabs)
        self.assertIn('href="/en/sign-in/?return_to=/en/settings/"', tabs)
        sign_in(self.client, self.member)
        tabs = self.tabs(self.html("/en/learn/"))
        self.assertIn('href="/en/vault/"', tabs)
        self.assertIn('href="/en/settings/"', tabs)
        self.assertNotIn("sign-in", tabs)

    def test_strip_without_confirmed_links_has_no_empty_anchor(self):
        html = self.html()
        self.assertNotIn('href=""', html)
        self.assertNotIn('aria-label="Follow Earnalism"', html)
        self.assertNotIn("Follow us", re.sub(r"<script.*?</script>", "", html, flags=re.S))
        self.assertIn('<div class="tt-strip tt-strip--bare">', html)
        self.assertIn("Good books. Wider horizons.", html)

    def test_external_links_open_safely(self):
        html = self.html(links=ACCOUNTS)
        strip = self.part(html, '<nav class="tt-follow" aria-label="Follow Earnalism">', "</nav>")
        anchors = re.findall(r"<a [^>]*>", strip)
        self.assertEqual(len(anchors), 6)
        for anchor, name in zip(anchors, ("YouTube", "Instagram", "Facebook", "X", "LinkedIn", "Threads")):
            self.assertIn('target="_blank" rel="noopener"', anchor)
            self.assertRegex(anchor, f'aria-label="[^"]*Earnalism on {name}"')
        # The one link with words on it is named by those words too.
        self.assertIn('aria-label="Subscribe to Earnalism on YouTube"', anchors[0])
        footer = self.part(html, "<footer", "</footer>")
        for url in ACCOUNTS.values():
            self.assertIn(f'<a href="{url}" target="_blank" rel="noopener">', footer)

    def test_every_icon_used_by_the_shell_is_in_the_sprite_once(self):
        html = self.html(links=ACCOUNTS)
        symbols = re.findall(r'<symbol id="([^"]+)"', html)
        self.assertEqual(len(symbols), len(set(symbols)))
        self.assertLessEqual(set(re.findall(r'<use href="#([^"]+)"', html)), set(symbols))
        self.assertLessEqual(set(re.findall(r'<symbol id="([^"]+)"', (Path(settings.BASE_DIR) / "templates/web/shell_bf.html").read_text())), set(symbols))

    def test_copyright_bar_names_the_operator_and_the_current_year(self):
        footer = self.part(self.html(), "<footer", "</footer>")
        words = " ".join(unescape(strip_tags(footer)).split())
        self.assertIn(f"© {date.today().year} Earnalism · operated by Reo Enterprise. "
                      "Public-domain works and licensed editions keep their own terms.", words)
        self.assertIn("A Reo Enterprise venture.", words)

    def test_footer_keeps_the_free_access_in_india_line_on_the_present_condition(self):
        from .views import context
        line = "<p>Earnalism · Free access in India · A Reo Enterprise Venture</p>"
        self.assertNotIn(line, self.html())  # a local build says so instead, as in the bf footer

        def as_in_production(request, locale, **extra):
            return {**context(request, locale, **extra), "local_build": False, "india_first_launch": launch}
        with mock.patch("web.views.context", as_in_production):
            for launch in (True, False):
                self.assertEqual(self.part(self.html(), "<footer", "</footer>").count(line), int(launch))

    def test_menu_and_account_controls_have_words_for_a_screen_reader(self):
        sign_in(self.client, self.member)
        header = self.header(self.html())
        for words in ("Menu", "Your account"):
            self.assertIn(f'<span class="tt-visually-hidden">{words}</span>', header)

    def test_footer_names_the_open_countries_only_where_the_page_has_them(self):
        self.assertRegex(self.part(self.html("/en/"), "<footer", "</footer>"), r"<p>Open in [A-Z][^<]+\.</p>")
        self.assertNotIn("Open in ", self.part(self.html(), "<footer", "</footer>"))

    def test_install_button_is_in_header_and_footer_and_starts_hidden(self):
        html = self.html()
        self.assertEqual(html.count("data-install-app"), 2)
        footer = self.part(html, "<footer", "</footer>")
        for part in (self.header(html), footer):
            self.assertRegex(part, r'<button type="button" class="[^"]*" data-install-app hidden>Install the app</button>')
        self.assertRegex(footer, r'<p data-install-ios hidden>On iPhone, tap Share, then Add to Home Screen\.</p>')

    def test_logo_is_the_official_file_with_its_full_text_and_size(self):
        self.assertIn('<img src="/static/maison/logo.png" alt="Earnalism — Where Learning Becomes Earning — A Reo Enterprise venture" width="1400" height="500">',
                      self.header(self.html()))


class SocialLinkReadTests(TTPageCase):
    def test_contract_is_read_only_where_the_new_design_shows_it(self):
        staff = get_user_model().objects.create_user("tt-preview@example.test", "Local-Shell-2026", is_verified=True, is_staff=True)
        preview = self.client_class()
        sign_in(preview, staff)
        preview.cookies[PREVIEW_COOKIE] = "tt"
        for setting, client, shows in (("bf", self.client, False), ("tt", self.client, True), ("bf", preview, True)):
            with self.subTest(setting=setting, preview=client is preview), override_settings(MAISON_DESIGN=setting), \
                    mock.patch("web.views.social_links", return_value=social_links(ACCOUNTS)) as read:
                response = client.get("/en/")
                self.assertEqual(response.context["design"], "tt" if shows else "bf")
                self.assertEqual(read.called, shows)
                self.assertEqual(len(response.context["social_links"]), len(ACCOUNTS) if shows else 0)


@override_settings(MAISON_DESIGN="tt")
class SocialRenderTests(TTPageCase):
    """The pages as served, from a contract file: header strip, footer and the home page's section."""
    def anchors(self):
        """The social anchors of the home page, by the part that holds them."""
        html = self.client.get("/en/").content.decode()
        parts = {"strip": r'<nav class="tt-follow".*?</nav>', "home": r'<section [^>]*id="tt-follow".*?</section>', "footer": r"<footer.*?</footer>"}
        found = {name: re.search(pattern, html, re.S) for name, pattern in parts.items()}
        return {name: [anchor for anchor in re.findall(r'<a [^>]*href="https://[^"]*"[^>]*>', match[0])] if match else []
                for name, match in found.items()}

    def shown(self):
        return {name: [re.search(r'href="([^"]*)"', anchor)[1] for anchor in anchors] for name, anchors in self.anchors().items()}

    def test_the_shipped_contract_gives_all_six_in_every_place_opening_safely(self):
        anchors = self.anchors()
        for name, found in anchors.items():
            with self.subTest(part=name):
                self.assertEqual([re.search(r'href="([^"]*)"', anchor)[1] for anchor in found], list(ACCOUNTS.values()))
                for anchor in found:
                    self.assertIn('target="_blank" rel="noopener"', anchor)

    def test_a_partial_contract_shows_only_its_accounts(self):
        with contract_holding({**NOTHING, "facebook": ACCOUNTS["facebook"]}):
            self.assertEqual(self.shown(), dict.fromkeys(("strip", "home", "footer"), [ACCOUNTS["facebook"]]))

    def test_empty_unconfirmed_or_unexpected_shows_no_link_anywhere(self):
        cases = {"empty": (NOTHING, ""), "unconfirmed": (ACCOUNTS, ""), "badly confirmed": (ACCOUNTS, "yes"),
                 "someone else's": ({key: url.replace("theearnalism", "someone") for key, url in ACCOUNTS.items()}, CONFIRMED)}
        for case, (links, confirmed) in cases.items():
            with self.subTest(case=case), contract_holding(links, confirmed):
                self.assertEqual(self.shown(), {"strip": [], "home": [], "footer": []})


def motion_offences(css):
    """Every rule that moves something for a reader who asked for stillness, by the device or in the member's settings."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    css = re.sub(r"@keyframes[^{]*\{(?:[^{}]*\{[^{}]*\})*[^{}]*\}", "", css)
    offences = []

    def check(rules, still_excluded):
        for prelude, body in re.findall(r"([^{}]+)\{([^{}]*)\}", rules):
            for selector in (part.strip() for part in re.split(r",(?![^(]*\))", prelude)):
                if still_excluded and selector.startswith("body.tt:not(.reduced-motion)"):
                    continue
                for name, _, value in (line.strip().partition(":") for line in body.split(";")):
                    moves = re.match(r"(?:-webkit-)?(?:transition|animation)", name) or (
                        name in ("transform", "translate", "rotate", "scale") and re.search(r":(?:hover|focus|active)", selector))
                    if moves and not re.match(r"none\b", value.strip()):
                        offences.append(f"{selector} {name}")
    block = r"@media([^{}]*)\{((?:[^{}]*\{[^{}]*\})*)[^{}]*\}"
    for query, rules in re.findall(block, css):
        check(rules, "prefers-reduced-motion:no-preference" in query.replace(" ", ""))
    check(re.sub(block, "", css), False)
    return offences


class ShellStyleTests(SimpleTestCase):
    def setUp(self):
        self.css = (STATIC / "tt/tt.css").read_text()
        self.phone = "".join(re.findall(r"@media \(max-width:899\.98px\)\{(.*?)\n\}", self.css, re.S))

    def test_pages_kept_from_the_present_design_have_full_targets_and_do_not_scroll_sideways(self):
        for link in (".bfp-checkout .text-link", ".bfp-question .narrow>a", ".bfp-classroom .reader-page-controls a", ".pl-page>.pl-back"):
            rule = declarations(self.css, f"body.tt {link}")
            self.assertEqual((rule.get("min-width"), rule.get("min-height")), ("44px", "44px"), link)
        self.assertEqual(declarations(self.css, "body.tt .bfp-review .review-facts code").get("overflow-wrap"), "anywhere")

    def test_tab_bar_height_is_a_property_only_where_the_bar_shows(self):
        self.assertEqual(declarations(self.css, "body.tt")["--tt-tab-h"], "0px")
        self.assertEqual(declarations(self.css, ".tt-tabs")["display"], "none")
        self.assertIn("--tt-tab-h", declarations(self.phone, "body.tt:not(.room-focused)"))
        self.assertEqual(declarations(self.phone, ".tt-tabs")["display"], "flex")

    def test_only_unfocused_pages_and_the_player_keep_room_for_the_tab_bar(self):
        """The same pages as in shell.html, where the player is the one focused page with a tab bar."""
        self.assertEqual(re.findall(r"([^{}]+)\{--tt-tab-h:57px\}", self.css)[0].strip().split(","),
                         ["body.tt:not(.room-focused)", "body.tt[data-route=play]", "body.tt[data-route=play-unit]"])
        shell = (Path(settings.BASE_DIR) / "templates/web/tt/shell.html").read_text()
        self.assertIn("{% if not focused or request.resolver_match.url_name == 'play' or request.resolver_match.url_name == 'play-unit' %}"
                      '<nav class="tt-tabs"', shell)

    def test_nothing_hides_behind_the_tab_bar(self):
        inset = "env(safe-area-inset-bottom)"
        self.assertIn(inset, declarations(self.css, ".tt-tabs")["padding"])
        for selector in ("body.tt:not(.room-focused)>main", ".tt-foot"):
            value = declarations(self.phone, selector)["padding-bottom"]
            self.assertIn("var(--tt-tab-h)", value, selector)
            self.assertIn(inset, value, selector)

    def test_strip_is_a_burgundy_ground_and_is_left_out_on_a_phone_without_links(self):
        self.assertEqual(declarations(self.css, ".tt-strip")["--tt-accent"], "var(--tt-gold-on-binding)")
        self.assertEqual(declarations(self.phone, ".tt-strip--bare")["display"], "none")

    def test_menu_script_switches_at_the_same_width_as_the_styles(self):
        script = (STATIC / "tt/tt.js").read_text()
        self.assertIn("(min-width:900px)", script)

    def test_colours_come_from_the_palette_only(self):
        self.assertEqual(colour_offences(self.css), [])

    def test_components_outrank_the_present_button_and_link_rules(self):
        for selector in (".tt-btn", ".tt-btn--primary", ".tt-btn--gold", ".tt-btn--ghost", ".tt-chip", ".tt-chip.is-on", ".tt-seg>*", ".tt-seg>.is-on"):
            strong = declarations(self.css, f"body.tt.tt.tt.tt {selector}")
            self.assertTrue(strong, selector)
            self.assertLessEqual(strong.items(), declarations(self.css, selector).items(), selector)

    def test_motion_is_only_for_readers_who_did_not_ask_for_stillness(self):
        self.assertEqual(motion_offences(self.css), [])

    def test_motion_check_sees_each_kind_of_offence(self):
        safe = "@media (prefers-reduced-motion:no-preference){body.tt:not(.reduced-motion) .tt-a:hover{transition:color 1s;transform:scale(2)}}"
        self.assertEqual(motion_offences(safe + ".tt-a{transform:rotate(1deg)}.tt-b{transition:none!important}"), [])
        for css in (".tt-a{transition:color 1s}", ".tt-a{animation:x 1s}", ".tt-a:hover{transform:scale(2)}", ".tt-a:focus-visible .tt-b{transform:scale(2)}",
                    "@media (max-width:9px){.tt-a:hover{transform:scale(2)}}", "@media (prefers-reduced-motion:no-preference){.tt-a{transition:color 1s}}"):
            self.assertEqual(len(motion_offences(safe + css)), 1, css)

    def test_strip_line_is_upright(self):
        self.assertNotIn("italic", declarations(self.css, ".tt-strip__line")["font"])

    def test_hidden_text_is_clipped_not_removed(self):
        rule = declarations(self.css, ".tt-visually-hidden")
        self.assertEqual((rule["position"], rule["clip-path"]), ("absolute", "inset(50%)"))
        self.assertNotIn("display", rule)
