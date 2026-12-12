"""Public-site switch (owner, 12 Dec 2026): until the website launches, no public card, caption or description
carries its address; the brand stays."""
import json
import tempfile
import unittest
from pathlib import Path

from eav import site

HIDDEN = {"website_public": False, "site": "https://theearnalism.com", "address": "theearnalism.com",
          "brand": "Earnalism", "hidden_tags": ["#theearnalism"]}
PUBLIC = {**HIDDEN, "website_public": True}
TAGS = ["#earnalism", "#learnalism", "#theearnalism", "#Tagore"]


class SiteSwitch(unittest.TestCase):
    def test_hidden_hides_the_address_and_keeps_the_brand(self):
        self.assertFalse(site.is_public(HIDDEN))
        self.assertEqual(site.footer(HIDDEN), "Earnalism")
        self.assertEqual(site.tags(TAGS, HIDDEN), ["#earnalism", "#learnalism", "#Tagore"])
        for text in ("Read: https://TheEarnalism.com/en/titles/x", "theearnalism.com", "www.theearnalism.com/learn"):
            with self.assertRaises(ValueError) as caught:
                site.guard(text, "youtube-film-01.txt", HIDDEN)
            self.assertIn("youtube-film-01.txt", str(caught.exception))
        self.assertEqual(site.guard("Earnalism · Subscribe", "x", HIDDEN), "Earnalism · Subscribe")

    def test_public_restores_todays_output(self):
        self.assertTrue(site.is_public(PUBLIC))
        self.assertEqual(site.footer(PUBLIC), "theearnalism.com")
        self.assertEqual(site.site(PUBLIC), "https://theearnalism.com")
        self.assertEqual(site.tags(TAGS, PUBLIC), TAGS)
        self.assertEqual(site.guard("Read free: https://theearnalism.com/x", "x", PUBLIC),
                         "Read free: https://theearnalism.com/x")

    def test_a_missing_or_malformed_contract_stops_rather_than_going_public(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                site.load(Path(d) / "public-site.json")
            bad = Path(d) / "bad.json"
            bad.write_text(json.dumps({**HIDDEN, "website_public": "no"}))
            with self.assertRaises(ValueError):
                site.load(bad)
        with self.assertRaises(ValueError):
            site.is_public({"site": "https://theearnalism.com"})

    def test_the_repository_contract_loads(self):
        self.assertIsInstance(site.is_public(), bool)

    def test_the_mirror_copy_reads_the_repository_contract(self):
        # site.py also lives in .agents/skills/...; both must find <repo>/contracts, not .agents/contracts
        self.assertEqual(site.CONTRACT.parent.name, "contracts")
        self.assertTrue((site.CONTRACT.parent.parent / "skills" / "earnalism-audiovisual").is_dir())


if __name__ == "__main__":
    unittest.main()
