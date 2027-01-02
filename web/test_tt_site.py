"""The whole site under the Thread and Tongues design: one pass over every page, the stylesheets together, and what a
browser keeps for reading offline."""
import hashlib
import json
import re
from html.parser import HTMLParser
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import RequestFactory, SimpleTestCase, override_settings

from .design import PREVIEW_COOKIE
from .test_site_quality import UnmarkedBengali
from .test_tt_shell import motion_offences
from .test_tt_thread import colour_offences
from .tt_testing import TTPageCase, seed_whole_site, sign_in
from .urls import urlpatterns
from .views import service_worker

STATIC = Path(settings.BASE_DIR) / "static/maison"
SHEETS = sorted((STATIC / "tt").glob("*.css"))
# The routes that answer with something other than a page of the site.
NOT_A_PAGE = {
    "root": "redirects to /en/", "favicon": "redirects to the icon", "robots": "text", "sitemap": "XML", "podcast-feed": "XML",
    "llms": "text", "webmcp": "a script", "mcp": "JSON for agents", "mcp-card": "JSON", "mcp-card-well-known": "JSON",
    "webmanifest": "JSON",
    "service-worker": "a script", "sign-out": "redirects home", "audio-preview": "redirects to the sample", "player-unit": "redirects to the player",
    "player": "redirects to the player", "video": "redirects to the player", "badge-issue": "redirects to the badge or back to the track",
    "badge-svg": "a picture", "badge-withdraw": "a form post", "worksheet": "a PDF"}
# 120 characters with no place to break: the hardest title a card can be given.
LONG_ENGLISH = ("Counterrevolutionaries" * 6)[:120]
LONG_BENGALI = ("প্রত্যাবর্তনপ্রতিদ্বন্দ্বিতা" * 6)[:119] + "র"


@override_settings(MAISON_DESIGN="tt", FEATURES={**settings.FEATURES, "audio": True, "email_link": True}, MEDIA_STORAGE_BACKEND="local")
class SiteCase(TTPageCase):
    titles = (None, None)

    def setUp(self):
        super().setUp()
        users = get_user_model().objects
        self.people = {role: users.create_user(f"{role}@example.test", "Local-Site-2026-xq", is_verified=True) for role in ("member", "reviewer")}
        self.addresses = seed_whole_site(self.people["member"], self.people["reviewer"], b"synthetic audio, not played here", 60, self.titles)

    def pages(self):
        """(route, role, response) for every page, and each page a guest may open for a member too."""
        clients = {"guest": self.client_class()}
        for role, user in self.people.items():
            clients[role] = self.client_class()
            sign_in(clients[role], user)
        for route, (role, url) in self.addresses.items():
            for reader in ("guest", "member") if role == "guest" else (role,):
                response = clients[reader].get(url)
                # Two addresses send one kind of reader on: the page they reach is in the list under its own name.
                if response.status_code in (301, 302):
                    self.assertEqual((route, reader), ("reader-start", reader))
                    continue
                yield route, reader, response


class WholeSiteTests(SiteCase):
    def test_every_route_is_in_the_list_or_is_not_a_page(self):
        routes = {pattern.name for pattern in urlpatterns if pattern.name}
        self.assertEqual(set(self.addresses) | set(NOT_A_PAGE), routes)
        self.assertEqual(set(self.addresses) & set(NOT_A_PAGE), set())

    def test_every_public_page_is_policy_clean_and_has_one_h1(self):
        for route, reader, response in self.pages():
            with self.subTest(route=route, reader=reader):
                html = response.content.decode()
                self.assertIn("web/tt/shell.html", [template.name for template in response.templates])
                self.assert_policy_clean(html)
                self.assertEqual(len(re.findall(r"<h1\b", html)), 1)

    def test_every_page_answers_as_expected(self):
        errors = {"clips": 410, "practice": 410, "gifts": 410, "guardian-guidance": 404, "system-state": 404}
        for route, reader, response in self.pages():
            with self.subTest(route=route, reader=reader):
                self.assertEqual(response.status_code, errors.get(route, 200))

    def test_every_bengali_run_sits_inside_lang_bn(self):
        seen = 0
        for route, reader, response in self.pages():
            with self.subTest(route=route, reader=reader):
                body = response.content.decode().split("</head>", 1)[1]
                seen += bool(re.search("[ঀ-৿]", body))
                parser = UnmarkedBengali()
                parser.feed(body)
                self.assertEqual(parser.found, [])
        self.assertGreater(seen, 10)  # the fixtures do put Bengali on the pages

    def test_a_bengali_quiz_is_marked_before_the_browser_draws_it(self):
        for design in ("tt", "bf"):
            with self.subTest(design=design), override_settings(MAISON_DESIGN=design):
                client = self.client_class()
                sign_in(client, self.people["member"])
                html = client.get("/en/lessons/81000000-0000-4000-8000-000000000002/").content.decode()
                parser = UnmarkedBengali()
                parser.feed(html[html.index('id="quiz-form"'):html.index("</form>", html.index('id="quiz-form"'))])
                self.assertIn("ফিফো", html)
                self.assertEqual(parser.found, [])


class Holders(HTMLParser):
    """For each place a text appears in <main>, the classes and tags from that element up to main. Not in a <select>: the
    browser draws its choices, and never on more than one line."""

    def __init__(self, html, wanted):
        super().__init__()
        self.wanted, self.stack, self.found = wanted, [], []
        self.feed(html[html.index("<main"):html.index("</main>")])

    def handle_starttag(self, tag, attrs):
        if tag not in UnmarkedBengali.VOID:
            self.stack.append((tag, set((dict(attrs).get("class") or "").split()), dict(attrs).get("id")))

    def handle_endtag(self, tag):
        while self.stack and self.stack.pop()[0] != tag:
            pass

    def handle_data(self, data):
        if self.wanted in data and not any(tag in ("script", "select") for tag, _, _ in self.stack):
            self.found.append(list(reversed(self.stack)))


# static/maison/app.css: h1,h2,h3,p,a,button{overflow-wrap:break-word}
OWN_RULE = ("h1", "h2", "h3", "p", "a", "button")


def split(text, separators):
    """`text` cut at each separator that is not inside brackets."""
    parts, depth = [""], 0
    for letter in text:
        depth += (letter in "([") - (letter in ")]")
        if letter in separators and not depth:
            parts.append("")
        else:
            parts[-1] += letter
    return [part.strip() for part in parts if part.strip()]


def fits(element, compound):
    """Whether one element of a chain fits one part of a selector: its tag, classes, id and :is() or :where() lists."""
    tag, classes, ident = element
    for options in re.findall(r":(?:is|where)\(([^()]*)\)", compound):
        if not any(fits(element, option) for option in split(options, ",")):
            return False
    plain = re.sub(r":[-\w]+\([^()]*\)|:[-\w]+", "", compound)
    named = re.match(r"[a-z][a-z0-9]*", plain)
    return (not named or named[0] == tag) and set(re.findall(r"\.([-\w]+)", plain)) <= classes and set(re.findall(r"#([-\w]+)", plain)) <= {ident} and "[" not in plain


def covered(chain, selectors):
    """Whether the text may break anywhere: overflow-wrap is inherited, but app.css sets its own on each of OWN_RULE, so one
    of those needs a rule that reaches it, or the one that lets a link in a heading do as the heading does."""
    for place, element in enumerate(chain):
        for selector in selectors:
            *around, subject = [part for part in split(selector, " >") if not part.startswith("body")]
            rest = iter(chain[place + 1:])
            if fits(element, subject) and all(any(fits(outer, part) for outer in rest) for part in reversed(around)):
                return True
        if element[0] in OWN_RULE and not (element[0] == "a" and chain[place + 1][0] in ("h1", "h2", "h3")):
            return False
    return False


class LongTitleTests(SiteCase):
    titles = (LONG_ENGLISH, LONG_BENGALI)

    def test_long_titles_do_not_widen_the_page(self):
        """That a page is no wider than a 320px screen is measured in a browser (e2e/local/tt-pages.spec.mjs). Here: each
        element that holds a title is under a rule that lets the title break anywhere."""
        self.assertIn("body.tt :is(h1,h2,h3)>a{overflow-wrap:inherit}", (STATIC / "tt/tt.css").read_text())
        self.assertEqual((len(LONG_ENGLISH), len(LONG_BENGALI)), (120, 120))
        self.assertIn(",".join(OWN_RULE) + "{overflow-wrap:break-word}", (STATIC / "app.css").read_text())
        held, loose, rules = 0, {}, {}
        for route, reader, response in self.pages():
            html, breaking = response.content.decode(), []
            for sheet in re.findall(r'<link rel="stylesheet"[^>]* href="/static/maison/([^"?]+)', html):
                if sheet not in rules:
                    css = re.sub(r"/\*.*?\*/", "", (STATIC / sheet).read_text(), flags=re.S)
                    rules[sheet] = [selector for prelude, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css) if "overflow-wrap:anywhere" in body for selector in split(prelude, ",")]
                breaking += rules[sheet]
            for title in self.titles:
                for chain in Holders(html, title).found:
                    held += 1
                    if not covered(chain, breaking):
                        loose.setdefault(".".join([chain[0][0], *sorted(chain[0][1])]), set()).add(route)
        self.assertGreater(held, 40)
        self.assertEqual(loose, {})


class StylesheetTests(SimpleTestCase):
    def test_stylesheets_fit_their_budgets_and_the_palette(self):
        self.assertIn("tt.css", [sheet.name for sheet in SHEETS])
        for sheet in SHEETS:
            with self.subTest(sheet=sheet.name):
                self.assertLessEqual(sheet.stat().st_size, 24_000 if sheet.name == "tt.css" else 24 * 1024)
                self.assertEqual(colour_offences(sheet.read_text()), [])
        for drawing in (STATIC / "tt/thread").glob("*.svg"):
            self.assertLessEqual(drawing.stat().st_size, 12_000, drawing.name)

    def test_motion_stops_for_reduced_motion(self):
        """Motion is written only inside prefers-reduced-motion:no-preference, so a reader who asks for less never gets it."""
        moving = 0
        for sheet in SHEETS:
            css = sheet.read_text()
            with self.subTest(sheet=sheet.name):
                self.assertEqual(motion_offences(css), [])
                if re.search(r"[{;](?:transition|animation)[-\w]*:(?!none)", css):
                    moving += 1
                    self.assertRegex(css, r"@media[^{]*\(prefers-reduced-motion:\s*no-preference\)")
        self.assertGreater(moving, 0)


class OfflineShellTests(SimpleTestCase):
    VERSIONED = ("room/room.css", "bf/bf.css", "tt/tt.css", "tt/player.css", "tt/forms.css", "tt/tt.js")

    def worker(self, design, cookie=None):
        request = RequestFactory().get("/maison-sw.js")
        if cookie:
            request.COOKIES[PREVIEW_COOKIE] = cookie
            request.user = get_user_model()(is_staff=True)
        with override_settings(MAISON_DESIGN=design):
            source = service_worker(request).content.decode()
        return source, json.loads(re.search(r"const ASSETS = (\[.*?\]);", source)[1]), re.search(r"maison-shell-(\w+)", source)[1]

    def test_offline_shell_precaches_the_tt_shell_files_when_tt_is_active(self):
        _, present, _ = self.worker("bf")
        _, kept, _ = self.worker("tt")
        wanted = [f"/static/maison/{name}?v={hashlib.sha256((STATIC / name).read_bytes()).hexdigest()[:12]}" for name in self.VERSIONED]
        wanted += [f"/static/maison/tt/thread/{path.name}" for path in (STATIC / "tt/thread").glob("*.svg")]
        self.assertLessEqual(set(wanted), set(kept))
        self.assertEqual([asset for asset in kept if asset in present], present)
        self.assertEqual({asset for asset in kept if asset not in present and asset not in wanted}, {"/static/maison/room/handmade-paper.webp"})

    def test_the_present_worker_is_unchanged(self):
        """While readers have the present design their browsers must see the same worker, to the byte: a new one makes each
        of them fetch the whole list again. Its version is worked out here the way it was before there were two designs."""
        source, kept, version = self.worker("bf")
        self.assertEqual([asset for asset in kept if re.search(r"/maison/(?:tt|room|bf)/", asset)], [])
        digest = hashlib.sha256(str(settings.STATIC_RELEASE_ID).encode())
        for asset in kept[:-1]:
            name = asset.removeprefix(settings.STATIC_URL).partition("?")[0]
            digest.update(name.encode())
            digest.update(hashlib.sha256((Path(settings.BASE_DIR) / "static" / name).read_bytes()).hexdigest().encode())
        digest.update(json.dumps(kept).encode())
        template = (STATIC / "offline-worker.js").read_text()
        digest.update(template.encode())
        self.assertEqual(version, digest.hexdigest()[:16])
        self.assertEqual(source, template.replace("__VERSION__", version).replace("__ASSETS__", json.dumps(kept)).replace("__ASSET_BASE__", json.dumps(settings.STATIC_URL)))

    def test_switching_the_design_gives_browsers_a_new_worker(self):
        self.assertNotEqual(self.worker("bf")[2], self.worker("tt")[2])
        self.assertEqual(self.worker("tt"), self.worker("tt"))

    def test_a_staff_preview_does_not_change_the_worker(self):
        self.assertEqual(self.worker("bf", cookie="tt"), self.worker("bf"))
