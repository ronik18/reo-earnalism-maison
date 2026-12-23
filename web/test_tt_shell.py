"""The tt shell: the follow strip, header, navigation, footer and phone tab bar around every page of the new design."""
import json
import re
import tempfile
from datetime import date, datetime, timedelta, timezone
from html import unescape
from pathlib import Path
from unittest import mock
from urllib.parse import urlsplit

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, override_settings
from django.utils.html import strip_tags

from accounts.models import Preferences

from .design import PREVIEW_COOKIE
from .i18n import STRINGS
from .social import NETWORKS, _is_account, confirmation_faults, social_links
from .test_tt_thread import colour_offences, declarations
from .tt_testing import TTPageCase, sign_in

STATIC = Path(settings.BASE_DIR) / "static/maison"
READER = "/en/read/20000000-0000-4000-8000-000000000001/40000000-0000-4000-8000-000000000001/"
CONFIRMATION = {"by": "owner", "date": "2026-12-22", "source": "skills/earnalism-video/references/SOCIAL_BRAND.json",
                "commit": "f116d0cdb5157f50a222092465494ac4ed1143fd",
                # The owner's words as the shipped contract records them.
                "words": "I confirm the six official Earnalism social account addresses exactly as recorded in "
                         "skills/earnalism-video/references/SOCIAL_BRAND.json at commit f116d0cdb5157f50a222092465494ac4ed1143fd."}
# The six addresses the owner confirmed on 22 December 2026, as SOCIAL_BRAND.json held them at commit f116d0cd. They are
# written out here and not read from the brand records, so that an account changed in the contract and in every record
# still fails. Changing one needs a new owner confirmation and a new record of it (the contract's `confirmed`: by, date,
# source and commit, with the owner's words); only then do these lines change.
ACCOUNTS = {
    "youtube": "https://www.youtube.com/@theearnalism",
    "instagram": "https://www.instagram.com/theearnalism/",
    "facebook": "https://www.facebook.com/theearnalism/",
    "x": "https://x.com/theearnalism",
    "linkedin": "https://www.linkedin.com/company/theearnalism/",
    "threads": "https://www.threads.com/@theearnalism",
}
NAMES = ("YouTube", "Instagram", "Facebook", "X", "LinkedIn", "Threads")
NEW_TAB = "(opens in a new tab)"
SOCIAL_BRAND = Path(settings.BASE_DIR) / "skills/earnalism-video/references/SOCIAL_BRAND.json"
BRAND_TABLE = SOCIAL_BRAND.with_suffix(".md")
PROFILE_KIT = Path(settings.BASE_DIR) / "skills/earnalism-social-media/references/profiles.md"


def brand_profiles():
    return json.loads(SOCIAL_BRAND.read_text(encoding="utf-8"))["profiles"]


def record_faults(profiles, table, kit):
    """The networks on which SOCIAL_BRAND.json, the table of SOCIAL_BRAND.md and the profile kit do not agree.
    The kit links to five of the accounts and heads each platform's section with the account's name."""
    keys = {name: key for key, name, _, _ in NETWORKS}
    rows = {keys[name]: url for name, url in re.findall(r"^\| (%s) \| (https://\S+) \|$" % "|".join(keys), table, re.M)}
    headed = dict(re.findall(r"^## (YouTube|Instagram|Facebook|X|LinkedIn|Threads)(?: Page| company page)?: @?([\w.-]+)", kit, re.M))
    linked = {}
    for url in re.findall(r"https://[^\s`|)·]+", kit):
        for key, _, hosts, _ in NETWORKS:
            if url.split("/")[2].removeprefix("www.") in hosts:
                linked.setdefault(key, set()).add(url)
    faults = []
    for key, name, _, _ in NETWORKS:
        url = profiles.get(key, "")
        account = url.rstrip("/").rsplit("/", 1)[-1].lstrip("@")
        found = linked.get(key, set())
        unlinked = key == "youtube" and not found
        if not url or rows.get(key) != url or headed.get(name) != account or not (unlinked or found == {url}):
            faults.append(key)
    return faults + sorted((set(profiles) | set(rows)) - set(keys.values()))


def contract_faults(contract, profiles):
    """What is wrong with a social links contract: its keys, its confirmation, or an address that is filled in and either
    would not be shown or is not the account in `profiles`. Without any address the confirmation may be left empty."""
    if not isinstance(contract, dict) or set(contract) != {"schema", "confirmed", "links"}:
        return ["keys"]
    faults = [] if contract["schema"] == "social-links/v1" else ["schema"]
    links = contract["links"]
    if not isinstance(links, dict) or set(links) != set(ACCOUNTS):
        return [*faults, "links"]
    unfilled = contract["confirmed"] == "" and all(url == "" for url in links.values())
    if not unfilled and confirmation_faults(contract["confirmed"]):
        faults.append("confirmed")
    shown = {link["key"] for link in social_links(links)}
    return faults + [key for key, url in links.items() if url != "" and (key not in shown or url != profiles.get(key))]


class SocialLinkTests(SimpleTestCase):
    def test_each_confirmed_account_is_returned(self):
        links = social_links(ACCOUNTS)
        self.assertEqual({link["key"]: link["url"] for link in links}, ACCOUNTS)
        self.assertEqual(links[0]["action"], "Subscribe")
        self.assertEqual(links[4], {"key": "linkedin", "name": "LinkedIn", "url": ACCOUNTS["linkedin"], "action": "Follow"})
        self.assertEqual({key: url for key, _, _, url in NETWORKS}, ACCOUNTS)

    def test_any_address_but_the_confirmed_one_is_refused(self):
        refused = {
            "youtube": ["https://www.youtube.com/@theearnalism2", "https://www.youtube.com/watch?v=abc", "https://youtu.be/@theearnalism",
                        "https://www.youtube.com/@theearnalism/videos"],
            "instagram": ["", "https://www.instagram.com/theearnalism.com/", "https://instagram.com/theearnalism/",
                          "https://www.facebook.com/theearnalism/"],
            "facebook": ["http://www.facebook.com/theearnalism/", "https://www.facebook.com/profile.php?id=1"],
            "x": ["https://x.com/earnalism", "https://twitter.com/theearnalism", "https://x.com/theearnalism/",
                  "https://X.com/theearnalism", "https://x.com.evil.example/theearnalism", "https://x.com@evil.example/theearnalism",
                  "https://notx.com/theearnalism", "https://x.com/theearnalism?next=/a", "https://x.com/theearnalism/../someone",
                  "https://[x.com/a", "HTTPS//x.com/theearnalism", "javascript:alert(1)", None, 7, ["https://x.com/theearnalism"]],
            "linkedin": ["https://www.linkedin.com/company/earnalism-a-reo-enterprise-venture/", "https://www.linkedin.com/in/theearnalism/"],
            "threads": ["https://www.threads.net/@theearnalism", "https://www.threads.com/@someone"],
        }
        for key, values in refused.items():
            for value in values:
                with self.subTest(key=key, value=value):
                    self.assertEqual(social_links({key: value}), [])

    def test_order_is_fixed_whatever_the_order_given(self):
        links = social_links(dict(reversed(ACCOUNTS.items())))
        self.assertEqual([link["key"] for link in links], ["youtube", "instagram", "facebook", "x", "linkedin", "threads"])

    def test_look_alike_hosts_and_values_that_are_not_addresses_are_refused(self):
        for value in ("https://x.com.evil.example/a", "https://x.com@evil.example/a", "https://notx.com/a", "https://[x.com/a",
                      "HTTPS//x.com/a", None, 7, ["https://x.com/a"]):
            with self.subTest(value=value):
                self.assertEqual(social_links({"x": value}), [])

    def test_shipped_contract_holds_the_six_accounts_the_owner_confirmed(self):
        contract = json.loads((Path(settings.BASE_DIR) / "contracts/social-links.json").read_text(encoding="utf-8"))
        self.assertEqual(contract_faults(contract, brand_profiles()), [])
        self.assertEqual(contract["links"], brand_profiles())
        self.assertEqual(contract["confirmed"], CONFIRMATION)
        self.assertEqual(contract["links"], ACCOUNTS)
        self.assertEqual([link["url"] for link in social_links()], [brand_profiles()[key] for key in ACCOUNTS])

    def test_every_filled_address_of_the_shipped_contract_is_the_one_the_owner_confirmed(self):
        """An address may be left empty to hide a network; a filled one is never anything but the confirmed account."""
        contract = json.loads((Path(settings.BASE_DIR) / "contracts/social-links.json").read_text(encoding="utf-8"))
        for key, url in contract["links"].items():
            if url != "":
                with self.subTest(network=key):
                    self.assertEqual(url, ACCOUNTS.get(key))

    def test_contract_check_passes_empty_and_good_addresses_and_names_a_bad_one(self):
        good = {"schema": "social-links/v1", "confirmed": CONFIRMATION, "links": ACCOUNTS}
        empty = dict.fromkeys(ACCOUNTS, "")
        self.assertEqual(contract_faults(good, ACCOUNTS), [])
        self.assertEqual(contract_faults({**good, "links": empty}, ACCOUNTS), [])
        self.assertEqual(contract_faults({**good, "confirmed": "", "links": empty}, ACCOUNTS), [])
        self.assertEqual(contract_faults({**good, "links": {**empty, "x": ACCOUNTS["x"]}}, ACCOUNTS), [])
        for value in ("http://x.com/theearnalism", "https://evil.example/theearnalism", "https://x.com/someone", "x.com/theearnalism", " ", None):
            with self.subTest(value=value):
                self.assertEqual(contract_faults({**good, "links": {**ACCOUNTS, "x": value}}, ACCOUNTS), ["x"])
        for changed, fault in (({"schema": "social-links/v2"}, "schema"), ({"confirmed": None}, "confirmed"), ({"note": ""}, "keys"),
                               ({"confirmed": ""}, "confirmed"), ({"confirmed": "2026-12-22"}, "confirmed"),
                               ({"confirmed": "", "links": {**empty, "x": ACCOUNTS["x"]}}, "confirmed"),
                               ({"links": {**ACCOUNTS, "tiktok": ""}}, "links"), ({"links": {"x": ""}}, "links")):
            with self.subTest(changed=changed):
                self.assertEqual(contract_faults({**good, **changed}, ACCOUNTS), [fault])

    def test_contract_check_refuses_an_account_that_is_not_the_recorded_one(self):
        """Each of these is a plain account address on the network's own host; only the confirmed one is good."""
        profiles = brand_profiles()
        good = {"schema": "social-links/v1", "confirmed": CONFIRMATION, "links": profiles}
        for key, url in (("x", "https://x.com/earnalism"), ("facebook", "https://www.facebook.com/profile/61550000000000/"),
                         ("linkedin", "https://www.linkedin.com/company/earnalism-a-reo-enterprise-venture/"),
                         ("youtube", "https://www.youtube.com/@theearnalism/videos"), ("threads", "https://www.threads.net/@theearnalism"),
                         ("instagram", "https://instagram.com/theearnalism/")):
            with self.subTest(url=url):
                self.assertTrue(_is_account(url, next(hosts for network, _, hosts, _ in NETWORKS if network == key)))
                self.assertEqual(social_links({key: url}), [])
                self.assertEqual(contract_faults({**good, "links": {**profiles, key: url}}, profiles), [key])

    def test_the_three_brand_records_agree(self):
        self.assertEqual(record_faults(brand_profiles(), BRAND_TABLE.read_text(), PROFILE_KIT.read_text()), [])

    def test_the_record_check_names_the_network_on_which_a_record_differs(self):
        profiles, table, kit = brand_profiles(), BRAND_TABLE.read_text(), PROFILE_KIT.read_text()

        def changed(text, old, new):
            self.assertIn(old, text)
            return text.replace(old, new, 1)
        for records, networks in (
                (({**profiles, "x": "https://x.com/earnalism"}, table, kit), ["x"]),
                (({**profiles, "tiktok": "https://tiktok.com/@theearnalism"}, table, kit), ["tiktok"]),
                (({key: url for key, url in profiles.items() if key != "threads"}, table, kit), ["threads"]),
                ((profiles, changed(table, "| https://x.com/theearnalism |", "| https://x.com/earnalism |"), kit), ["x"]),
                ((profiles, changed(table, "| Threads |", "| Elsewhere |"), kit), ["threads"]),
                ((profiles, table, changed(kit, "https://www.linkedin.com/company/theearnalism/", "https://www.linkedin.com/company/other/")), ["linkedin"]),
                ((profiles, table, changed(kit, "## YouTube: @theearnalism", "## YouTube: @earnalism")), ["youtube"]),
                ((profiles, table, changed(kit, "## X: @theearnalism", "## X: @earnalism")), ["x"]),
                ((profiles, table, kit + "\nhttps://www.youtube.com/@earnalism\n"), ["youtube"]),
                ((profiles, table, kit.replace("https://www.facebook.com/theearnalism/", "")), ["facebook"])):
            with self.subTest(networks=networks):
                self.assertEqual(record_faults(*records), networks)

    def test_an_address_on_another_networks_host_is_refused(self):
        for key in ACCOUNTS:
            others = [url for other, url in ACCOUNTS.items() if other != key]
            for url in (*others, f"https://{key}.example/sample", ACCOUNTS[key].replace(".com/", ".com.example/"),
                        ACCOUNTS[key].replace("https://www.", "https://m.").replace("https://x.com", "https://m.x.com")):
                with self.subTest(key=key, url=url):
                    self.assertFalse(_is_account(url, next(hosts for network, _, hosts, _ in NETWORKS if network == key)))
                    self.assertEqual(social_links({key: url}), [])

    def test_only_a_plain_account_address_is_returned(self):
        for url in ("https://x.com/sample", "https://www.x.com/sample/", "https://X.com/sample"):
            with self.subTest(url=url):
                self.assertTrue(_is_account(url, {"x.com"}))
        for url in ("http://x.com/sample", "ftp://x.com/sample", "//x.com/sample",
                    "https://user@x.com/sample", "https://user:secret@x.com/sample", "https://@x.com/sample",
                    "https://x.com:443/sample", "https://x.com:8443/sample", "https://x.com:/sample",
                    "https://x.com/sample?ref=1", "https://x.com/sample?", "https://x.com?sample",
                    "https://x.com/sample#top", "https://x.com/sample#",
                    "https://x.com", "https://x.com/", "https://x.com//", "https://x.com/.", "https://x.com/sample/..",
                    "https://x.com/sam ple", "https://x.com/sample\n", " https://x.com/sample", "https://x.com\\@evil.example/a",
                    # An encoded dot segment is resolved by the browser, so these would reach the site's root.
                    "https://x.com/%2e", "https://x.com/%2E%2E", "https://x.com/sample/%2e%2e", "https://x.com/sample/.%2E",
                    "https://x.com/sample%2F..", "https://x.com/s%61mple", "https://x.com/sample%", "https://x%2Ecom/sample",
                    "https://x.com/\\evil.example", "https://linked\u200bin.com/sample", "https://x.com/s\u0430mple"):
            with self.subTest(url=url):
                self.assertFalse(_is_account(url, {"x.com"}))
                self.assertEqual(social_links({"x": url}), [])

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
                path.write_text(json.dumps({"confirmed": CONFIRMATION, "links": ACCOUNTS}))
                self.assertEqual(len(social_links()), 6)

    def read(self, contract):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "social-links.json"
            path.write_text(json.dumps(contract))
            with mock.patch("web.social.CONTRACT", path):
                return [link["key"] for link in social_links()]

    def test_nothing_is_shown_without_a_confirmation_however_many_addresses_are_filled_in(self):
        self.assertEqual(self.read({"links": ACCOUNTS}), [])
        note = "Confirmed by the owner for the website: the six addresses in skills/x.json at commit " + "a1" * 20 + "."
        for confirmed in (None, "", " ", "2026-12-22", "2026-12-23 ", "owner, 22 December 2026", "yes", True, [], ["2026-12-23 owner"],
                          list(CONFIRMATION.values()), {}, f"2026-12-23 {note}", f"2026-12-23 NOT {note}", f"2026-12-23 {note} Withdrawn.",
                          "2026-12-23 NOT confirmed"):
            with self.subTest(confirmed=confirmed):
                self.assertEqual(self.read({"confirmed": confirmed, "links": ACCOUNTS}), [])

    def test_nothing_is_shown_with_a_malformed_confirmation(self):
        self.assertEqual(confirmation_faults(CONFIRMATION), [])
        for field, values in (("by", ("", "  ", None, 1, ["owner"], "Owner", "owner ", " owner", "root", "agent", "the owner")),
                              ("date", ("", "22 December 2026", "2026-12", "20261222", "2026-13-01", "2026-02-30", "2026-12-22T00:00:00",
                                        "2026-W52-2", None, 20261222, "2999-01-01")),
                              ("source", ("", " ", None, 7)),
                              ("commit", ("", "f116d0c", "f116d0cdb5157f50a222092465494ac4ed1143fz", CONFIRMATION["commit"] + "0",
                                          CONFIRMATION["commit"].upper(), CONFIRMATION["commit"] + "\n", None)),
                              ("words", ("", " ", "\n", None, 7, ["yes"]))):
            missing = {key: value for key, value in CONFIRMATION.items() if key != field}
            for confirmed in (missing, *({**CONFIRMATION, field: value} for value in values)):
                with self.subTest(field=field, value=confirmed.get(field, "missing")):
                    self.assertEqual(confirmation_faults(confirmed), [field])
                    self.assertEqual(self.read({"confirmed": confirmed, "links": ACCOUNTS}), [])

    def test_a_confirmation_with_anything_added_shows_nothing(self):
        """A note beside the owner's words, a withdrawal above all, is not something this code can read; so nothing shows."""
        for extra in ({"withdrawn": "2026-12-23"}, {"note": ""}, {"Words": "no"}):
            confirmed = {**CONFIRMATION, **extra}
            with self.subTest(extra=extra):
                self.assertEqual(confirmation_faults(confirmed), list(extra))
                self.assertEqual(self.read({"confirmed": confirmed, "links": ACCOUNTS}), [])

    def test_a_confirmation_dated_in_the_future_is_refused(self):
        today = datetime.now(timezone(timedelta(hours=14))).date()  # the latest date it is anywhere on earth
        for day, good in ((today, True), (today + timedelta(days=1), False)):
            confirmed = {**CONFIRMATION, "date": day.isoformat()}
            with self.subTest(day=day):
                self.assertEqual(confirmation_faults(confirmed), [] if good else ["date"])
                self.assertEqual(len(self.read({"confirmed": confirmed, "links": ACCOUNTS})), 6 if good else 0)

    def test_empty_and_partly_filled_contracts_show_what_is_filled_in(self):
        empty = dict.fromkeys(ACCOUNTS, "")
        self.assertEqual(self.read({"confirmed": CONFIRMATION, "links": empty}), [])
        self.assertEqual(self.read({"confirmed": CONFIRMATION, "links": {}}), [])
        self.assertEqual(self.read({"confirmed": CONFIRMATION}), [])
        self.assertEqual(self.read({"confirmed": CONFIRMATION, "links": {**empty, "threads": ACCOUNTS["threads"], "youtube": ACCOUNTS["youtube"]}}),
                         ["youtube", "threads"])
        self.assertEqual(self.read({"confirmed": CONFIRMATION, "links": {"x": ACCOUNTS["x"]}}), ["x"])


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
        for anchor, name in zip(anchors, NAMES):
            self.assertIn('target="_blank" rel="noopener"', anchor)
            self.assertRegex(anchor, f'aria-label="[^"]*Earnalism on {name} \\(opens in a new tab\\)"')
        # The one link with words on it is named by those words too.
        self.assertIn(f'aria-label="Subscribe to Earnalism on YouTube {NEW_TAB}"', anchors[0])
        footer = self.part(html, "<footer", "</footer>")
        for url in ACCOUNTS.values():
            self.assertIn(f'<a href="{url}" target="_blank" rel="noopener">', footer)

    def follow_places(self, html):
        """The link lists of the three places that show the accounts, each as [(address, accessible name)]."""
        places = []
        for opening, closing in (('<nav class="tt-follow"', "</nav>"), ('<footer class="tt-foot"', "</footer>"), ('id="tt-follow"', "</section>")):
            found = []
            start = html.find(opening)
            if start >= 0:
                for attrs, body in re.findall(r"<a ([^>]*)>(.*?)</a>", html[start:html.index(closing, start)], re.S):
                    href = re.search(r'href="([^"]*)"', attrs)
                    # Any address that leaves the site counts, however the link is written; each has to open safely.
                    if href and (re.match(r"(https?:)?//", href[1]) or 'target="_blank"' in attrs):
                        self.assertIn('target="_blank"', attrs)
                        self.assertIn('rel="noopener"', attrs)
                        label = re.search(r'aria-label="([^"]*)"', attrs)
                        words = label[1] if label else unescape(strip_tags(body))
                        found.append((href[1], " ".join(words.split())))
            places.append(found)
        return places

    def account_links(self, html):
        """Every address on the whole page that is on a network's host, in any link and however it is written."""
        hosts = {host for _, _, network, _ in NETWORKS for host in network}
        found = map(unescape, re.findall(r"""\bhref\s*=\s*["']?([^"'\s>]+)""", html))
        return sorted(url for url in found if (urlsplit(url).hostname or "").removeprefix("www.") in hosts)

    def test_every_place_that_shows_the_accounts_says_each_opens_a_new_tab(self):
        actions = ("Subscribe", *("Follow",) * 5)
        strip, footer, home = self.follow_places(self.html("/en/", links=ACCOUNTS))
        self.assertEqual(strip, [(ACCOUNTS["youtube"], f"Subscribe to Earnalism on YouTube {NEW_TAB}")]
                         + [(ACCOUNTS[key], f"Earnalism on {name} {NEW_TAB}") for key, name in list(zip(ACCOUNTS, NAMES))[1:]])
        self.assertEqual(footer, [(ACCOUNTS[key], f"{name} {NEW_TAB}") for key, name in zip(ACCOUNTS, NAMES)])
        self.assertEqual(home, [(ACCOUNTS[key], f"{name} {action} {NEW_TAB}") for key, name, action in zip(ACCOUNTS, NAMES, actions)])
        # The interface is served in English only; the Bengali words are kept beside the English ones, as for every string.
        self.assertEqual(STRINGS["tt_new_tab"], ("opens in a new tab", "নতুন ট্যাবে খোলে"))

    def test_the_words_about_the_new_tab_are_not_drawn(self):
        html = self.html("/en/", links=ACCOUNTS)
        self.assertEqual(html.count(f'<span class="tt-visually-hidden"> {NEW_TAB}</span></a>'), 12)  # footer and home page
        self.assertEqual(html.count(NEW_TAB), 18)  # and the six labels of the strip

    def rendered_with(self, contract):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "social-links.json"
            path.write_text(json.dumps(contract))
            with mock.patch("web.social.CONTRACT", path):
                return self.client.get("/en/").content.decode()

    def test_a_page_shows_the_accounts_of_a_confirmed_contract_and_no_others(self):
        partly = {**dict.fromkeys(ACCOUNTS, ""), "youtube": ACCOUNTS["youtube"], "threads": ACCOUNTS["threads"]}
        html = self.rendered_with({"confirmed": CONFIRMATION, "links": partly})
        for place in self.follow_places(html):
            self.assertEqual([url for url, _ in place], [ACCOUNTS["youtube"], ACCOUNTS["threads"]])
        self.assertEqual(self.account_links(html), sorted([ACCOUNTS["youtube"], ACCOUNTS["threads"]] * 3))
        others = {key: url.replace("theearnalism", "someone") for key, url in ACCOUNTS.items()}
        for contract in ({"confirmed": "", "links": ACCOUNTS}, {"links": ACCOUNTS}, {"confirmed": "yes", "links": ACCOUNTS},
                         {"confirmed": CONFIRMATION, "links": others},
                         {"confirmed": CONFIRMATION, "links": dict.fromkeys(ACCOUNTS, "")}):
            with self.subTest(contract=contract):
                html = self.rendered_with(contract)
                self.assertEqual(self.follow_places(html), [[], [], []])
                self.assertEqual(self.account_links(html), [])
                self.assertNotIn('target="_blank"', html)
                self.assertNotIn('id="tt-follow"', html)
                self.assertIn('<div class="tt-strip tt-strip--bare">', html)

    def test_the_shipped_contract_gives_all_six_in_every_place(self):
        html = self.client.get("/en/").content.decode()
        for place in self.follow_places(html):
            self.assertEqual([url for url, _ in place], list(ACCOUNTS.values()))
        self.assertEqual(self.account_links(html), sorted(list(ACCOUNTS.values()) * 3))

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
