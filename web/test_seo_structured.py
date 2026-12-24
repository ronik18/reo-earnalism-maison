"""SEO pass 2026-12-23: schema.org structured data, indexing of public pages, the fuller sitemap and robots rules."""
import io
import json
import re
import tempfile
import xml.etree.ElementTree as ET

from django.contrib.auth.models import AnonymousUser
from django.core.management import call_command
from django.test import RequestFactory, TestCase, override_settings
from django.urls import resolve

from learning.models import Track
from library.models import Edition, Revision

ORIGIN = "https://theearnalism.com"
EN = "20000000-0000-4000-8000-000000000001"
BN = "20000000-0000-4000-8000-000000000002"


def graph(html):
    """The page's JSON-LD entities by @type; fails on a malformed or doubled block."""
    blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)
    if not blocks:
        return {}
    assert len(blocks) == 1, blocks
    data = json.loads(blocks[0])
    assert data["@context"] == "https://schema.org"
    return {entity["@type"]: entity for entity in data["@graph"]}


class StructuredDataTests(TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(); self.addCleanup(directory.cleanup)
        override = override_settings(MEDIA_ROOT=directory.name, MAISON_LOCAL_FIXTURES=True, LOCAL=True, PUBLIC_BASE_URL=ORIGIN,
                                    MAISON_DESIGN="tt")  # production's design; the old bf shell stays byte-identical
        override.enable(); self.addCleanup(override.disable)
        call_command("seed_local_pilot", stdout=io.StringIO())

    def get(self, path, status=200):
        response = self.client.get(path)
        self.assertEqual(response.status_code, status, path)
        return response.content.decode()

    def view(self, path):
        """Call the view directly: production refuses requests that bypass the edge (OriginMiddleware)."""
        request = RequestFactory().get(path)
        request.user, request.territory, request.resolver_match = AnonymousUser(), "IN", resolve(request.path_info)
        match = request.resolver_match
        response = match.func(request, *match.args, **match.kwargs)
        self.assertEqual(response.status_code, 200, path)
        return response.content.decode()

    def test_home_names_the_site_its_publisher_and_its_search(self):
        entities = graph(self.get("/en/"))
        organization, website = entities["Organization"], entities["WebSite"]
        self.assertEqual(organization["name"], "Earnalism")
        self.assertIn("https://www.youtube.com/@theearnalism", organization["sameAs"])
        self.assertTrue(organization["logo"].startswith(ORIGIN) or organization["logo"].startswith("https://"))
        self.assertEqual(website["url"], f"{ORIGIN}/en/")
        self.assertEqual(website["potentialAction"]["target"]["urlTemplate"], f"{ORIGIN}/en/search/?q={{search_term_string}}")

    def test_title_page_describes_its_book_and_breadcrumbs(self):
        from library.models import Work
        Work.objects.filter(editions__id=BN).update(creators=["রবীন্দ্রনাথ ঠাকুর"])
        entities = graph(self.get(f"/en/titles/{BN}/"))
        book = entities["Book"]
        revision = Revision.objects.get(edition_id=BN, state="live")
        self.assertEqual(book["name"], revision.title)
        self.assertEqual(book["url"], f"{ORIGIN}/en/titles/{BN}/")
        self.assertEqual(book["inLanguage"], "bn")
        self.assertEqual(book["author"], [{"@type": "Person", "name": "রবীন্দ্রনাথ ঠাকুর"}])
        self.assertEqual(book["publisher"]["name"], "Earnalism")
        crumbs = [item["item"] for item in entities["BreadcrumbList"]["itemListElement"]]
        self.assertEqual(crumbs, [f"{ORIGIN}/en/", f"{ORIGIN}/en/explore/", f"{ORIGIN}/en/titles/{BN}/"])

    def test_structured_data_cannot_close_its_script_element(self):
        from library.models import Work
        Work.objects.filter(editions__id=EN).update(creators=["Ends </script><script>alert(1)</script> & more"])
        html = self.get(f"/en/titles/{EN}/")
        block = re.search(r'<script type="application/ld\+json">(.*?)</script>', html, re.S).group(1)
        self.assertNotIn("<", block)
        self.assertNotIn("&", block)
        self.assertEqual(graph(html)["Book"]["author"][0]["name"], "Ends </script><script>alert(1)</script> & more")

    def alternates(self, path):
        head = self.get(path).split("</head>", 1)[0]
        return re.findall(r'<link rel="alternate" hreflang="([^"]+)" href="([^"]+)"', head)

    def test_a_book_without_a_translation_keeps_the_served_locale(self):
        url = f"{ORIGIN}/en/titles/{BN}/"
        self.assertEqual(self.alternates(f"/en/titles/{BN}/"), [("en", url), ("x-default", url)])

    def test_a_translation_and_its_original_name_each_other(self):
        Edition.objects.filter(pk=EN).update(translated_from=BN, translation_method="ai")
        english, bengali = f"{ORIGIN}/en/titles/{EN}/", f"{ORIGIN}/en/titles/{BN}/"
        self.assertEqual(self.alternates(f"/en/titles/{EN}/"), [("en", english), ("bn", bengali), ("x-default", bengali)])
        self.assertEqual(self.alternates(f"/en/titles/{BN}/"), [("bn", bengali), ("en", english), ("x-default", bengali)])

    def test_private_pages_carry_no_structured_data(self):
        self.assertEqual(graph(self.get("/en/sign-in/")), {})
        reader = self.get(f"/en/read/{BN}/40000000-0000-4000-8000-000000000002/")
        self.assertNotIn("application/ld+json", reader)

    def test_public_pages_ask_to_be_indexed_and_private_ones_do_not(self):
        robots = lambda html: re.search(r'<meta name="robots" content="([^"]+)"', html).group(1)
        track = Track.objects.filter(published=True).exclude(access="deny").first()
        with override_settings(LOCAL=False):
            for path in ("/en/privacy/", "/en/terms/", "/en/contact/", "/en/refunds/"):
                self.assertEqual(robots(self.view(path)), "index,follow", path)
            for path in ("/en/pass/", "/en/search/", "/en/sign-in/", "/en/privacy/?ref=mail"):
                self.assertEqual(robots(self.view(path)), "noindex,nofollow", path)
            if track:
                html = self.view(f"/en/tracks/{track.id}/")
                self.assertEqual(robots(html), "index,follow")
                self.assertEqual(graph(html)["Course"]["name"], track.title)
        # A local build never asks to be indexed.
        self.assertIn('<meta name="robots" content="noindex,nofollow">', self.get("/en/privacy/"))

    def test_sitemap_lists_tracks_and_policy_pages_and_robots_covers_every_staff_locale(self):
        root = ET.fromstring(self.client.get("/sitemap.xml").content)
        ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
        locs = {url.findtext("s:loc", namespaces=ns) for url in root.findall("s:url", ns)}
        for path in ("/en/contact/", "/en/privacy/", "/en/terms/", "/en/refunds/"):
            self.assertIn(ORIGIN + path, locs)
        for track in Track.objects.filter(published=True).exclude(access="deny"):
            live = not track.edition_id or Edition.objects.filter(pk=track.edition_id, live_revision__published_at__isnull=False).exists()
            self.assertEqual(f"{ORIGIN}/en/tracks/{track.id}/" in locs, live, track.id)
        self.assertEqual(len(locs), len(root.findall("s:url", ns)))
        robots = self.client.get("/robots.txt").content.decode()
        self.assertIn("Disallow: /*/staff/", robots)
        self.assertIn("Disallow: /en/staff/", robots)
