"""Catalogue: live titles matched to packets by exact title, nothing guessed."""
import unittest
from pathlib import Path

from esm import catalogue

FX = Path(__file__).parent / "fixtures"
SITE = "https://theearnalism.com"
IDS = {"bicharak": "3b92b964-475f-4650-ae8e-6715f7730bd7", "giant": "11111111-2222-4333-8444-555555555555",
       "stone": "aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee", "unk": "99999999-8888-4777-8666-555555555555"}


def fetch(url):
    if url == f"{SITE}/sitemap.xml":
        return (FX / "sitemap.xml").read_text(encoding="utf-8")
    for key, eid in IDS.items():
        if url == f"{SITE}/en/titles/{eid}/":
            return (FX / f"page-{key}.html").read_text(encoding="utf-8")
    raise AssertionError(f"unexpected fetch {url}")


def build(f=fetch):
    return catalogue.build(SITE, FX / "intake", f, FX / "candidates.json")


class CatalogueTests(unittest.TestCase):
    def test_matches_fixture_titles_and_reports_unmatched(self):
        doc = build()
        self.assertEqual(doc["schema"], "earnalism.social_catalogue.v1")
        self.assertEqual([t["slug"] for t in doc["titles"]], ["bicharak", "kshudhita-pashan-en", "the-selfish-giant-en"])
        bn = doc["titles"][0]
        self.assertEqual((bn["edition_id"], bn["title"], bn["author"], bn["language"]),
                         (IDS["bicharak"], "বিচারক", "রবীন্দ্রনাথ ঠাকুর", "bn"))
        self.assertEqual(doc["unmatched"], [{"edition_id": IDS["unk"], "page_title": "Some Unknown Book"}])

    def test_off_origin_and_non_title_entries_are_ignored(self):
        asked = []

        def spy(url):
            asked.append(url)
            return fetch(url)
        build(spy)
        self.assertTrue(all(u.startswith(SITE + "/") for u in asked))
        self.assertFalse(any("evil.example.com" in u or "/explore/" in u for u in asked))

    def test_audience_and_ai_translation(self):
        by = {t["slug"]: t for t in build()["titles"]}
        self.assertEqual(by["kshudhita-pashan-en"]["audience"], "teen-adult")  # via the work slug
        self.assertTrue(by["kshudhita-pashan-en"]["ai_translation"])
        self.assertEqual(by["bicharak"]["audience"], "unrated")
        self.assertEqual(by["the-selfish-giant-en"]["audience"], "unrated")
        self.assertFalse(by["the-selfish-giant-en"]["ai_translation"])
        self.assertFalse(by["bicharak"]["ai_translation"])

    def test_single_file_packet_becomes_units(self):
        units = catalogue.load_units(FX / "intake" / "selfish-giant-en.json")
        self.assertEqual(units[0]["paragraphs"][0]["kind"], "paragraph")
        self.assertTrue(units[0]["paragraphs"][0]["text"].startswith("EVERY afternoon"))

    def test_page_title_is_nfc_and_unescaped(self):
        self.assertEqual(catalogue.page_title("<title>Tom &amp; Jerry · Earnalism</title>"), "Tom & Jerry")

    def test_fetcher_refuses_off_origin(self):
        with self.assertRaises(ValueError):
            catalogue.make_fetch(SITE)("https://evil.example.com/x")

    def test_family_and_children_audience_come_from_candidates(self):
        import json, tempfile
        cand = Path(tempfile.mkdtemp()) / "c.json"
        cand.write_text(json.dumps({"candidates": [{"slug": "bicharak", "audience": "family"},
                                                   {"slug": "the-selfish-giant-en", "audience": "children-family"}]}))
        by = {t["slug"]: t for t in catalogue.build(SITE, FX / "intake", fetch, cand)["titles"]}
        self.assertEqual(by["bicharak"]["audience"], "family")
        self.assertEqual(by["the-selfish-giant-en"]["audience"], "children-family")

    def test_missing_explicit_candidates_path_raises_but_none_is_unrated(self):
        with self.assertRaises(FileNotFoundError):
            catalogue.build(SITE, FX / "intake", fetch, FX / "nope.json")
        doc = catalogue.build(SITE, FX / "intake", fetch, None)
        self.assertTrue(all(t["audience"] == "unrated" for t in doc["titles"]))

    def test_malformed_sitemap_is_a_value_error(self):
        with self.assertRaises(ValueError):
            catalogue.build(SITE, FX / "intake", lambda u: "<urlset", None)

    def test_cli_default_candidates_and_exit_codes(self):
        import io, json, shutil, tempfile
        from contextlib import redirect_stdout, redirect_stderr
        from unittest import mock
        from esm import cli
        intake = Path(tempfile.mkdtemp()) / "intake"
        shutil.copytree(FX / "intake", intake)
        shutil.copy(FX / "candidates.json", intake / "candidates-20261124.json")
        out = Path(tempfile.mkdtemp()) / "c.json"
        with mock.patch.object(catalogue, "make_fetch", lambda site: fetch), redirect_stdout(io.StringIO()), \
                redirect_stderr(io.StringIO()):
            code = cli.main(["catalogue", "--intake", str(intake), "--out", str(out), "--allow-unmatched"])
            self.assertEqual(code, 0)
            by = {t["slug"]: t for t in json.loads(out.read_text())["titles"]}
            self.assertEqual(by["kshudhita-pashan-en"]["audience"], "teen-adult")
            self.assertEqual(cli.main(["catalogue", "--intake", str(intake), "--out", str(out),
                                       "--candidates", str(intake / "missing.json")]), 2)
            self.assertEqual(cli.main(["catalogue", "--intake", str(intake), "--out", str(out)]), 2)  # unmatched

    def test_redirect_off_origin_is_refused(self):
        import threading
        from http.server import BaseHTTPRequestHandler, HTTPServer

        class H(BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path == "/ok":
                    self.send_response(200)
                    self.end_headers()
                    self.wfile.write(b"fine")
                else:  # same server, different host name = different origin
                    self.send_response(302)
                    self.send_header("Location", f"http://localhost:{self.server.server_port}/ok")
                    self.end_headers()

            def log_message(self, *a):
                pass
        srv = HTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            f = catalogue.make_fetch(f"http://127.0.0.1:{srv.server_port}")
            self.assertEqual(f(f"http://127.0.0.1:{srv.server_port}/ok"), "fine")
            with self.assertRaises(ValueError):
                f(f"http://127.0.0.1:{srv.server_port}/go")
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    unittest.main()
