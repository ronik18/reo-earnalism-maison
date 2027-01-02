"""What the site tells AI agents: the same published things a signed-out visitor sees, in forms a program can read."""
import json
import re
from unittest import mock
from urllib.robotparser import RobotFileParser

from django.contrib.auth import get_user_model
from django.test import override_settings
from jsonschema import Draft202012Validator

from accounts.models import RateLimitBucket
from core.api import DomainError
from learning.models import Lesson, Track
from library.models import Edition, Revision, Work
from library.search import refresh_revision_search
from . import agents, legal, seo
from .mcp_protocol import LEGACY, MODERN
from .tt_testing import BENGALI, ENGLISH, TTPageCase, add_titles, sign_in

ORIGIN = "https://theearnalism.com"


@override_settings(MAISON_DESIGN="tt", PUBLIC_BASE_URL=ORIGIN)
class AgentCase(TTPageCase):
    def setUp(self):
        super().setUp()
        self.guide = Track.objects.create(title="Reading [slowly]", locale="en", description="One idea a day.", access="free", published=True)
        Lesson.objects.create(track=self.guide, title="One", ordinal=1)

    def rpc(self, method, params=None, **extra):
        meta = {"io.modelcontextprotocol/protocolVersion": MODERN, "io.modelcontextprotocol/clientCapabilities": {}}
        headers = {"HTTP_MCP_PROTOCOL_VERSION": MODERN, "HTTP_MCP_METHOD": method, **({"HTTP_MCP_NAME": params["name"]} if params and "name" in params else {})}
        return self.client.post("/mcp", json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": {**(params or {}), "_meta": meta}}),
                                content_type="application/json", **{**headers, **extra})

    def call(self, name, **arguments):
        response = self.rpc("tools/call", {"name": name, "arguments": arguments})
        self.assertEqual(response.status_code, 200)
        result = response.json()["result"]
        if not result["isError"]:
            tool = next(tool for tool in agents.TOOLS if tool.name == name)
            Draft202012Validator(tool.output_schema, format_checker=Draft202012Validator.FORMAT_CHECKER).validate(result["structuredContent"])
        return result

    def withdraw(self, edition_id):
        Revision.objects.filter(edition_id=edition_id).update(state="retired")


class HomePageTests(AgentCase):
    def graph(self):
        html = self.client.get("/en/").content.decode()
        return html, json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', html, re.S).group(1))["@graph"]

    def test_the_form_follows_what_is_asked_for(self):
        browser = "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8"
        for accept, kind in ((None, "text/html"), ("*/*", "text/html"), (browser, "text/html"), ("text/html", "text/html"), ("application/json", "text/html"),
                             ("text/html;x*=bogus''y", "text/html"), ("text/html, text/markdown;q=0.5", "text/html"), ("text/markdown;q=0", "text/html"),
                             ("text/markdown", "text/markdown"), ("text/markdown, text/html;q=0.9, */*;q=0.1", "text/markdown"),
                             ("text/markdown, */*", "text/markdown")):
            with self.subTest(accept):
                response = self.client.get("/en/", **({"HTTP_ACCEPT": accept} if accept else {}))
                self.assertEqual((response.status_code, response["Content-Type"]), (200, f"{kind}; charset=utf-8"))
                self.assertIn("Accept", [name.strip() for name in response["Vary"].split(",")])
                self.assertIn("no-store", response["Cache-Control"])
                self.assertEqual(response["Link"], agents.LINK)

    def test_every_link_of_the_header_answers_with_the_type_it_names(self):
        for response in (self.client.get("/"), self.client.head("/"), self.client.head("/en/")):
            self.assertEqual(response["Link"], agents.LINK)
        links = re.findall(r'<([^>]+)>; rel="[a-z-]+"; type="([^"]+)"', agents.LINK)
        self.assertEqual(len(links), 3)
        for path, kind in links:
            with self.subTest(path):
                response = self.client.get(path, HTTP_ACCEPT=kind)
                self.assertEqual((response.status_code, response["Content-Type"].split(";")[0]), (200, kind))

    def test_the_markdown_says_what_the_page_says(self):
        add_titles(9)
        first = self.client.get("/en/").context["home_shelf"][0]["edition_id"]
        Work.objects.filter(editions=first).update(creators=["A [Writer](https://elsewhere.example)"])
        page = self.client.get("/en/")
        self.assertEqual([card["title"] for card in page.context["learn_cards"]], ["Reading [slowly]"])
        markdown = self.client.get("/en/", HTTP_ACCEPT="text/markdown").content.decode()
        self.assertTrue(markdown.startswith("# Earnalism\n"))
        for card in page.context["home_shelf"]:
            self.assertIn(f"]({ORIGIN}/en/titles/{card['edition_id']}/)", markdown)
        self.assertEqual(markdown.count("/en/titles/"), 8)
        self.assertIn(f"See all {len(page.context['cards'])} editions", markdown)
        self.assertIn(rf"- [Reading \[slowly\]]({ORIGIN}/en/tracks/{self.guide.pk}/): English. 1 lesson. Free.", markdown)
        self.assertIn(r"by A \[Writer\](https://elsewhere.example).", markdown)
        self.assertNotIn("<span", markdown)

    def test_a_member_is_told_nothing_of_their_own(self):
        guest = self.client.get("/en/", HTTP_ACCEPT="text/markdown").content
        sign_in(self.client, get_user_model().objects.create_user("reader@example.test", "Local-Agent-2027-xq", is_verified=True))
        self.assertEqual(self.client.get("/en/", HTTP_ACCEPT="text/markdown").content, guest)

    def test_structured_data_describes_what_the_page_shows(self):
        Work.objects.filter(editions=BENGALI).update(creators=["রবীন্দ্রনাথ ঠাকুর"])
        html, graph = self.graph()
        self.assertEqual([entity["@type"] for entity in graph], ["Organization", "WebSite", "WebPage", "ItemList", "ItemList"])
        books, courses = ([row["item"] for row in entity["itemListElement"]] for entity in graph[3:])
        context = self.client.get("/en/").context
        self.assertEqual([book["name"] for book in books], [card["title"] for card in context["home_shelf"]])
        self.assertEqual([course["name"] for course in courses], [card["title"] for card in context["learn_cards"]])
        self.assertIn([{"@type": "Person", "name": "রবীন্দ্রনাথ ঠাকুর"}], [book.get("author") for book in books])
        for item in (*books, *courses):
            self.assertIn(f'href="{item["url"].removeprefix(ORIGIN)}"', html)
        # A book has the same identity here as on its own page.
        own = self.client.get(books[0]["url"].removeprefix(ORIGIN)).content.decode()
        self.assertIn(f'"@id":"{books[0]["@id"]}"', own)
        self.assertNotRegex(json.dumps(graph), "aggregateRating|review|offers|price")

    def test_contact_details_are_those_of_the_contact_page(self):
        organization = self.graph()[1][0]
        contact = self.client.get("/en/contact/").content.decode()
        self.assertEqual(organization["email"], organization["contactPoint"]["email"])
        self.assertIn(f'mailto:{organization["email"]}', contact)
        for part in ("streetAddress", "addressLocality", "postalCode"):
            self.assertIn(organization["address"][part], legal.OPERATOR_ADDRESS)
        self.assertIn(legal.OPERATOR_ADDRESS, contact)
        # No number is published on this site, so none may be claimed.
        self.assertNotIn("telephone", json.dumps(organization))
        self.assertNotIn("tel:", contact)


class TextFileTests(AgentCase):
    def test_llms_txt_lists_what_is_published_and_nothing_else(self):
        text = self.client.get("/llms.txt").content.decode()
        self.assertRegex(text, r"\A# Earnalism\n\n> .+\n")
        for edition_id in (ENGLISH, BENGALI):
            self.assertIn(f"({ORIGIN}/en/titles/{edition_id}/)", text)
        self.withdraw(BENGALI)
        draft = Track.objects.create(title="Not out yet", locale="en", description="A draft.", access="free")
        locked = Track.objects.create(title="Members only", locale="en", description="Paid.", access="paid", published=True)
        practice = Track.objects.create(title="Practice questions", locale="en", description="Interviews.", kind="sde_interview", access="free", published=True)
        for track in (draft, locked, practice):
            Lesson.objects.create(track=track, title="One", ordinal=1)
        Track.objects.create(title="Still empty", locale="en", description="No lessons.", access="free", published=True)
        for source in (self.client.get("/llms.txt").content.decode(), self.client.get("/en/", HTTP_ACCEPT="text/markdown").content.decode(),
                       json.dumps([self.call("search_books"), self.call("list_learning_series")], ensure_ascii=False)):
            self.assertIn(ENGLISH, source)
            self.assertNotIn(BENGALI, source)
            for title in ("Not out yet", "Members only", "Practice questions", "Still empty"):
                self.assertNotIn(title, source)

    def test_every_page_llms_txt_names_opens(self):
        addresses = re.findall(r"\]\((https://theearnalism\.com[^)]*)\)", self.client.get("/llms.txt").content.decode())
        self.assertGreater(len(addresses), 12)
        self.assertEqual(len(addresses), len(set(addresses)))
        for address in addresses:
            with self.subTest(address):
                self.assertEqual(self.client.get(address.removeprefix(ORIGIN)).status_code, 200)

    def test_an_edition_translated_by_ai_says_so(self):
        Edition.objects.filter(pk=ENGLISH).update(translated_from=BENGALI, translation_method="ai")
        line = next(line for line in self.client.get("/llms.txt").content.decode().splitlines() if ENGLISH in line)
        self.assertIn("AI translation.", line)
        book = self.call("get_book", id=ENGLISH)["structuredContent"]
        self.assertEqual(book["translation"], "AI translation")
        Edition.objects.filter(pk=ENGLISH).update(translation_method="ai_edited", translation_credit="A. Editor")
        said = "Translated with AI, edited by A. Editor"
        self.assertIn(said + ".", self.client.get("/llms.txt").content.decode())
        self.assertEqual(self.call("get_book", id=ENGLISH)["structuredContent"]["translation"], said)
        self.assertIsNone(self.call("get_book", id=BENGALI)["structuredContent"]["translation"])

    def test_robots_keeps_its_rules_and_says_how_content_may_be_used(self):
        lines = self.client.get("/robots.txt").content.decode().splitlines()
        self.assertEqual(lines[:3], ["User-agent: *", "Content-Signal: search=yes, ai-train=no", "Allow: /"])
        parser = RobotFileParser()
        parser.parse([line for line in lines if line != "Allow: /"])  # this parser takes the first match, not the longest
        for path, allowed in (("/en/", True), ("/llms.txt", True), ("/.well-known/mcp/server-card.json", True), ("/api/v1/content/covers/x", True),
                              ("/api/v1/session", False), ("/admin/", False), ("/en/staff/x", False)):
            self.assertEqual(parser.can_fetch("AnyBot", ORIGIN + path), allowed, path)


class ServerTests(AgentCase):
    def test_the_cards_describe_the_server_that_answers(self):
        final, first = self.client.get("/mcp/server-card"), self.client.get("/.well-known/mcp/server-card.json")
        self.assertEqual((final["Content-Type"], first["Content-Type"]), ("application/mcp-server-card+json", "application/json"))
        card = final.json()
        self.assertEqual(first.json(), {**first.json(), **card})  # the older address adds fields and changes none
        self.assertRegex(card["name"], r"\A[a-z0-9.-]+/[a-z0-9._-]+\Z")
        self.assertLessEqual(len(card["description"]), 100)
        self.assertEqual(card["remotes"][0]["url"], f"{ORIGIN}/mcp")
        self.assertEqual(first.json()["transport"]["endpoint"], f"{ORIGIN}/mcp")
        found = self.rpc("server/discover").json()["result"]
        self.assertEqual(card["remotes"][0]["supportedProtocolVersions"], found["supportedVersions"])
        self.assertEqual(first.json()["capabilities"], found["capabilities"])
        running = found["_meta"]["io.modelcontextprotocol/serverInfo"]
        self.assertEqual((card["name"], card["version"], card["title"]), (running["name"], running["version"], running["title"]))

    def test_an_earlier_client_can_connect(self):
        response = self.client.post("/mcp", json.dumps({"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": {
            "protocolVersion": LEGACY[0], "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}}}), content_type="application/json")
        self.assertEqual(response.json()["result"]["protocolVersion"], LEGACY[0])
        response = self.client.post("/mcp", json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}), content_type="application/json")
        self.assertEqual((response.status_code, response.content), (202, b""))
        self.assertFalse(response.cookies)

    def test_the_schemas_are_schemas(self):
        for tool in self.rpc("tools/list").json()["result"]["tools"]:
            Draft202012Validator.check_schema(tool["inputSchema"])
            Draft202012Validator.check_schema(tool["outputSchema"])

    def test_search(self):
        for edition in add_titles(3, titles=["A lamp by the river"]):
            refresh_revision_search(edition.live_revision)
        everything = self.call("search_books", limit=50)["structuredContent"]["books"]
        self.assertEqual(len(everything), 5)
        self.assertEqual([book["title"] for book in self.call("search_books", query="lamp by the river")["structuredContent"]["books"]][:1], ["A lamp by the river"])
        self.assertEqual({book["language"] for book in self.call("search_books", language="bn")["structuredContent"]["books"]}, {"bn"})
        self.assertEqual(self.call("search_books", format="watch")["structuredContent"]["books"], [])
        for limit, count, more in ((2, 2, True), (2.0, 2, True), (5, 5, False)):
            found = self.call("search_books", limit=limit)["structuredContent"]
            self.assertEqual((len(found["books"]), found["more"]), (count, more), limit)
        for wrong in ({"query": "a\0b"}, {"limit": 51}, {"limit": 0}, {"language": "fr"}, {"query": "x" * 121}, {"territory": "US"}):
            self.assertTrue(self.call("search_books", **wrong)["isError"], wrong)

    def test_a_book_is_described_but_its_text_is_not_given(self):
        book = self.call("get_book", id=ENGLISH)["structuredContent"]
        revision = Revision.objects.get(edition_id=ENGLISH, state="live")
        self.assertEqual((book["title"], book["description"], book["url"]), (revision.title, revision.description, f"{ORIGIN}/en/titles/{ENGLISH}/"))
        self.assertNotIn(revision.units.first().paragraphs.first().text[:40], json.dumps(book, ensure_ascii=False))
        self.withdraw(ENGLISH)
        for unknown in (ENGLISH, "99999999-9999-4999-8999-999999999999", "the-selfish-giant", BENGALI + "\n"):
            self.assertTrue(self.call("get_book", id=unknown)["isError"], unknown)

    def test_who_may_ask_and_how(self):
        self.assertEqual(self.rpc("tools/list", HTTP_ORIGIN=ORIGIN).status_code, 200)
        for origin in ("https://elsewhere.example", "null", "http://theearnalism.com", ORIGIN + ".example"):
            self.assertEqual(self.rpc("tools/list", HTTP_ORIGIN=origin).status_code, 403, origin)
        self.assertEqual(self.client.post("/mcp", "{}", content_type="text/plain").status_code, 415)
        self.assertEqual(self.client.post("/mcp", " " * (agents.MAX_BODY + 1), content_type="application/json").status_code, 413)
        response = self.client.get("/mcp")
        self.assertEqual((response.status_code, response["Allow"]), (405, "POST"))

    def test_calls_spend_the_search_budget(self):
        self.rpc("tools/list")
        self.assertFalse(RateLimitBucket.objects.exists())
        self.call("search_books")
        self.client.get("/api/v1/search?q=river")
        self.assertEqual(sum(RateLimitBucket.objects.filter(purpose="api_search").values_list("count", flat=True)), 2)
        with mock.patch("core.rate_limits._public_read_limit", side_effect=DomainError("rate_limited", "Please wait before trying again.", 429)):
            response = self.rpc("tools/call", {"name": "search_books"})
        self.assertEqual(response.status_code, 429)
        self.assertIn("Retry-After", response)
        error = DomainError("rate_limited", "Please wait before trying again.", 429)
        error.rate_limit = {"limit": 30, "remaining": 0, "reset": 47}
        with mock.patch("core.rate_limits._public_read_limit", side_effect=error):
            self.assertEqual(self.rpc("tools/call", {"name": "search_books"})["Retry-After"], "47")

    def test_a_signed_in_browser_is_answered_like_anyone(self):
        sign_in(self.client, get_user_model().objects.create_user("reader@example.test", "Local-Agent-2027-xq", is_verified=True))
        response = self.rpc("tools/call", {"name": "search_books"})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.cookies)
        self.assertEqual(self.client.get("/en/vault/").status_code, 200)  # and stays signed in

    def test_what_changes_only_with_a_release_may_be_kept_by_a_browser(self):
        for path in ("/webmcp.js", "/mcp/server-card", "/.well-known/mcp/server-card.json"):
            with self.subTest(path):
                response = self.client.get(path)
                self.assertEqual((response["Cache-Control"], response["CDN-Cache-Control"], response["Vary"]), ("public, max-age=3600", "no-store", "Accept-Encoding"))
                again = self.client.get(path, HTTP_IF_NONE_MATCH=response["ETag"])
                self.assertEqual((again.status_code, again.content), (304, b""))
        self.assertIn("no-store", self.client.get("/llms.txt")["Cache-Control"])


class BrowserToolTests(AgentCase):
    def test_public_pages_carry_the_script_and_private_ones_do_not(self):
        for path, carried in (("/en/", True), (f"/en/titles/{ENGLISH}/", True), ("/en/privacy/", True), ("/en/sign-in/", True), ("/en/welcome/", False), ("/en/offline/", False)):
            self.assertEqual('<script src="/webmcp.js" defer></script>' in self.client.get(path).content.decode(), carried, path)

    def test_the_script_holds_the_same_tools(self):
        response = self.client.get("/webmcp.js")
        source = response.content.decode()
        self.assertEqual(response["Content-Type"], "text/javascript; charset=utf-8")
        self.assertNotIn("__", source)
        for tool in agents.TOOLS:
            self.assertIn(json.dumps(tool.description), source)
        self.assertEqual(seo.absolute("/mcp"), f"{ORIGIN}/mcp")
