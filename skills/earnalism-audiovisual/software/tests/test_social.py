"""Social kit: tagged links, chapters only from real unit titles, exact-word quote cards."""
import json
import tempfile
import unittest
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from PIL import Image

from unittest import mock

from eav import site, social
from eav.cli import FONTS
from eav.record import Record
from tests.test_cli import RoundTwo, SOURCE, RATES, run

EDITION = "3b92b964-475f-4650-ae8e-6715f7730bd7"


class LinkTests(unittest.TestCase):
    def test_link_matches_the_maison_attribution_contract(self):
        url = social.campaign_url("https://theearnalism.com", EDITION, "selfish-giant", "youtube", "film-01")
        parts = urlsplit(url)
        self.assertEqual(parts.path, f"/en/titles/{EDITION}/")
        self.assertEqual(parse_qs(parts.query), {"utm_source": ["youtube"], "utm_campaign": ["selfish-giant"],
                                                 "utm_content": ["film-01"]})

    def test_bad_inputs_are_refused(self):
        for args in (("http://theearnalism.com", EDITION, "a", "youtube", "b"),
                     ("https://theearnalism.com/en/", EDITION, "a", "youtube", "b"),
                     ("https://theearnalism.com", "e-1", "a", "youtube", "b"),
                     ("https://theearnalism.com", EDITION, "A B", "youtube", "b"),
                     ("https://theearnalism.com", EDITION, "a", "tiktok", "b")):
            with self.subTest(args=args), self.assertRaises(ValueError):
                social.campaign_url(*args)


class ChapterTests(unittest.TestCase):
    UNITS = [{"unit_id": f"u{i}", "title": f"Part {i}", "paragraphs": [{"anchor_id": f"a{i}", "text": "x"}]}
             for i in range(1, 4)]
    SCENES = [{"scene_id": f"f01s00{i}", "anchor_ids": [f"a{i}"]} for i in range(1, 4)]

    def timing(self, starts, end):
        return [{"unit_key": f"f01s00{i}-001", "start": s, "end": s + 1} for i, s in enumerate(starts, 1)] + \
               [{"unit_key": "f01s003-002", "start": end - 1, "end": end}]

    def test_unit_titles_become_youtube_chapters(self):
        marks = social.chapters(self.UNITS, self.SCENES, self.timing([0.4, 75.2, 3700.0], 3800))
        self.assertEqual(marks, [(0.0, "Part 1"), (75.2, "Part 2"), (3700.0, "Part 3")])
        self.assertEqual([social.stamp(s) for s, _ in marks], ["0:00", "1:15", "1:01:40"])

    def test_no_chapters_rather_than_invalid_or_invented_ones(self):
        self.assertEqual(social.chapters(self.UNITS[:2], self.SCENES, self.timing([0, 60, 120], 200)), [])
        self.assertEqual(social.chapters(self.UNITS, self.SCENES, self.timing([0, 5, 120], 200)), [])
        untitled = [dict(self.UNITS[0], title="")] + self.UNITS[1:]
        self.assertEqual(social.chapters(untitled, self.SCENES, self.timing([0, 60, 120], 200)), [])

    def test_description_and_reel_posts(self):
        text = social.film_description("The Selfish Giant", "Oscar Wilde", "https://x.test/l", [(0.0, "One")],
                                       ["Narration: Earnalism Voice (AI narration)."], ["#earnalism"])
        self.assertIn("Read it free on Earnalism: https://x.test/l", text)
        self.assertIn("0:00 One", text)
        self.assertIn("(link in bio)", social.reel_post("Hook", "https://x.test/l", clickable=False))
        self.assertIn("https://x.test/l", social.reel_post("Hook", "https://x.test/l", clickable=True))
        with self.assertRaises(ValueError):
            social.film_description("t", "a", "u", [], ["x" * 5001], [])

    def test_without_a_link_nothing_points_to_the_website(self):
        """Public-site switch hidden (12 Dec 2026): no link, no 'Read it free' line, the brand stays."""
        text = social.film_description("The Selfish Giant", "Oscar Wilde", None, [(0.0, "One")],
                                       ["Narration: Earnalism Voice (AI narration)."], ["#earnalism"])
        self.assertNotIn("Read it free", text)
        self.assertNotIn("None", text)
        self.assertTrue(text.startswith("The Selfish Giant — Oscar Wilde\n\nChapters"))
        for clickable in (True, False):
            self.assertEqual(social.reel_post("Hook", None, clickable), "Hook\n")


class QuoteTests(unittest.TestCase):
    UNITS = [{"paragraphs": [{"text": "Every afternoon the children played in the garden.\nIt was large."}]},
             {"paragraphs": [{"text": "আমি বিচারক, আমার কাছে দয়া নাই।"}]}]

    def test_only_the_books_exact_words(self):
        self.assertEqual(social.verify_quote("the children played  in the garden.", self.UNITS),
                         "the children played in the garden.")
        for bad in ("The children danced in the garden.", "", "x" * 221):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                social.verify_quote(bad, self.UNITS)

    def test_cards_render_in_english_and_bengali(self):
        with tempfile.TemporaryDirectory() as d:
            for lang, quote, marks in (("en", "Every afternoon the children played in the garden.", True),
                                       ("bn", "আমি বিচারক, আমার কাছে দয়া নাই।", False)):
                out = Path(d) / f"{lang}.png"
                bg = Path(d) / "bg.png"
                Image.new("RGB", (1920, 1080), (90, 120, 60)).save(bg)
                info = social.quote_card(quote, "Author", "theearnalism.com", FONTS[lang], FONTS["en"], out, bg, marks)
                with Image.open(out) as img:
                    self.assertEqual(img.size, (1080, 1080))
                    self.assertGreater(len(set(img.getdata())), 50)  # text actually drawn
                self.assertGreaterEqual(info["font_size"], 34)


class SocialCommandTests(unittest.TestCase):
    fake_job, wav, noise, film_ready = RoundTwo.fake_job, RoundTwo.wav, RoundTwo.noise, RoundTwo.film_ready

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)
        self.root = self.d / "titles" / "selfish-giant"
        self.ledger = self.d / "titles" / "allowance-ledger.json"
        self.src = self.d / "selfish-giant.json"
        self.src.write_text(json.dumps({**SOURCE, "edition_id": EDITION}), encoding="utf-8")
        self.rates = self.d / "rates.json"
        self.rates.write_text(json.dumps(RATES), encoding="utf-8")

    def init_and_plan(self):
        self.assertEqual(run("init", "--pipeline", "legacy", self.src, "--root", self.root, "--slug", "selfish-giant")[0], 0)
        self.assertEqual(run("plan", "--root", self.root)[0], 0)

    def social(self, *extra):
        return run("social", "--root", self.root, "--site", "https://theearnalism.com",
                   "--title", "The Selfish Giant", "--author", "Oscar Wilde", *extra)

    def test_kit_from_an_assembled_film_plus_a_quote_card(self):
        self.film_ready()
        bed = self.d / "bed.wav"
        self.noise(bed, 30)
        code, out = run("film", "--root", self.root, "--logo", self.d / "logo.png", "--end-card",
                        self.d / "end.png", "--score", bed, "--score-route", "vcsl")
        self.assertEqual(code, 0, out)
        public = self.d / "public-site.json"
        public.write_text(json.dumps({"website_public": True, "site": "https://theearnalism.com",
                                      "address": "theearnalism.com", "brand": "Earnalism",
                                      "hidden_tags": ["#theearnalism"]}), encoding="utf-8")
        with mock.patch.object(site, "CONTRACT", public):
            code, out = self.social("--quote", "Every afternoon the children played in the garden.")
        self.assertEqual(code, 0, out)
        self.assertIn("Nothing is posted", out)
        kit = self.root / "social"
        links = json.loads((kit / "links.json").read_text())
        self.assertEqual(set(links), {"youtube-film-01", "instagram-quote-1"})
        self.assertIn("utm_source=youtube&utm_campaign=selfish-giant&utm_content=film-01", links["youtube-film-01"])
        text = (kit / "youtube-film-01.txt").read_text()
        self.assertIn("The Selfish Giant — Oscar Wilde", text)
        self.assertIn("CC0-1.0", text)
        self.assertIn("AI-generated", text)
        self.assertIn(social.HOW_MADE, text)   # the specific, effort-signalling disclosure (distribution strategy)
        checklist = (kit / "youtube-film-01-checklist.md").read_text()
        self.assertIn("Altered or synthetic content: **Yes**", checklist)
        self.assertIn("HOLD", checklist)
        self.assertIn("per-video rationale", checklist)
        self.assertIn("youtube-film-01.txt", checklist)
        self.assertNotIn("Chapters", text)  # two short units: YouTube would reject them
        self.assertTrue((kit / "quote-1.png").is_file())
        kinds = [a["kind"] for a in Record.load(self.root).data["artifacts"]]
        self.assertEqual(kinds.count("social_kit"), 4)
        hidden = self.d / "hidden-site.json"   # the switch off (contracts/public-site.json, 12 Dec 2026)
        hidden.write_text(public.read_text().replace('"website_public": true', '"website_public": false'))
        with mock.patch.object(site, "CONTRACT", hidden):
            code, out = run("social", "--root", self.root, "--title", "The Selfish Giant", "--author", "Oscar Wilde",
                            "--quote", "Every afternoon the children played in the garden.")
        self.assertEqual(code, 0, out)
        self.assertEqual(json.loads((kit / "links.json").read_text()), {})
        text = (kit / "youtube-film-01.txt").read_text()
        self.assertNotIn("earnalism.com", text)
        self.assertNotIn("Read it free", text)
        self.assertNotIn("#theearnalism", text)
        self.assertIn("The Selfish Giant — Oscar Wilde", text)

    def test_refuses_invented_quotes_and_an_empty_kit(self):
        self.init_and_plan()
        code, out = self.social()
        self.assertEqual(code, 2)
        self.assertIn("nothing to write", out)
        code, out = self.social("--quote", "The giant loved winter most of all.")
        self.assertEqual(code, 2)
        self.assertIn("exact words", out)


if __name__ == "__main__":
    unittest.main()


class QuoteCardFallbackTests(unittest.TestCase):
    def test_punctuation_missing_from_the_bengali_subset_uses_the_latin_font(self):
        from PIL import ImageFont
        from eav import cli as eav_cli
        bn = ImageFont.truetype(str(eav_cli.FONTS["bn"]), 64, layout_engine=ImageFont.Layout.RAQM)
        en = ImageFont.truetype(str(eav_cli.FONTS["en"]), 64, layout_engine=ImageFont.Layout.RAQM)
        runs = social._runs("পারে না!", bn, en)
        self.assertEqual(runs[-1], ("!", en))
        self.assertTrue(all(f is bn for r, f in runs[:-1]))


class ManualExportTests(unittest.TestCase):
    """Boundary orchestration only: mocked PASS is not real title acceptance."""
    def test_exact_payload_account_and_candidate_reach_canonical_verifier(self):
        from eav import releasegate
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            decision = root / "release" / "decision.json"
            film = root / "candidate.mp4"
            metadata = {"title": "Reviewed exact text", "selfDeclaredMadeForKids": False}
            result = {"ok": True, "film_sha256": "a" * 64,
                      "publication": {"artifacts": {"title": {"path": "title.txt", "sha256": "b" * 64}}}}
            with mock.patch.object(releasegate, "verify_publication", return_value=result, create=True) as verify:
                got = social.manual_export(root, film, decision_path=decision, metadata=metadata, account_id="actual-account")
            verify.assert_called_once_with(decision.resolve(), film.resolve(), metadata, channel_id="actual-account", platform="youtube")
            self.assertEqual(got["status"], "READY_FOR_OWNER_RELEASE")
            self.assertEqual(got["publication"], result["publication"])

    def test_missing_review_payload_or_account_refuses_before_verification(self):
        from eav import releasegate
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            good = dict(decision_path=root / "release" / "decision.json", metadata={"title": "Reviewed"}, account_id="account")
            with mock.patch.object(releasegate, "verify_publication", create=True) as verify:
                for field in good:
                    with self.subTest(field=field), self.assertRaises(releasegate.Refused):
                        social.manual_export(root, root / "candidate.mp4", **{**good, field: None})
                verify.assert_not_called()

    def test_changed_or_unreviewed_package_and_other_title_refuse(self):
        from eav import releasegate
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            args = dict(decision_path=root / "release" / "decision.json", metadata={"title": "Changed"}, account_id="account")
            with mock.patch.object(releasegate, "verify_publication", return_value={"ok": False, "reasons": ["stale metadata or master"]}, create=True):
                with self.assertRaisesRegex(releasegate.Refused, "stale metadata or master"):
                    social.manual_export(root, root / "candidate.mp4", **args)
            with mock.patch.object(releasegate, "verify_publication", create=True) as verify:
                with self.assertRaises(releasegate.Refused):
                    social.manual_export(root, root / "candidate.mp4", **{**args, "decision_path": root / "other-title" / "release" / "decision.json"})
                verify.assert_not_called()

    def test_child_directed_selection_holds_for_owner_disposition(self):
        from eav import releasegate
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            with mock.patch.object(releasegate, "verify_publication", return_value={"ok": True}, create=True):
                with self.assertRaisesRegex(releasegate.Refused, "audience-policy disposition"):
                    social.manual_export(root, root / "candidate.mp4", decision_path=root / "release" / "decision.json",
                                         metadata={"selfDeclaredMadeForKids": True}, account_id="account")


class AudienceChecklistTests(unittest.TestCase):
    def test_unreviewed_stays_hold_and_each_video_needs_reason(self):
        self.assertIn("HOLD", social.upload_checklist("film-01", "description.txt"))
        assessed = social.upload_checklist("film-01", "description.txt", audience={"classification": "adult", "selected": False, "reason": "Mature historical discussion; assessed from full video"})
        self.assertIn("Mature historical discussion", assessed)
        self.assertNotIn("HOLD", assessed)
        child = social.upload_checklist("film-01", "description.txt", audience={"classification": "child_directed", "selected": True, "reason": "Intended for young children"})
        self.assertIn("Yes, made for kids", child)
        self.assertIn("HOLD", child)

    def test_contradictory_audience_or_missing_rationale_stays_hold(self):
        for assessment in ({"classification": "child_directed", "selected": False, "reason": "For children"},
                           {"classification": "adult", "selected": False, "reason": ""},
                           {"classification": "unknown", "selected": False, "reason": "Not assessed"}):
            with self.subTest(assessment=assessment):
                self.assertIn("HOLD", social.upload_checklist("film-01", "description.txt", audience=assessment))
