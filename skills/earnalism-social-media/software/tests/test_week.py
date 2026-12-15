"""Week: rotation, exact quotes, tagged links, cadence, labels, cards, determinism."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from urllib.parse import parse_qs, urlsplit

from PIL import Image

from esm import catalogue, week
try:
    from test_catalogue import build as build_catalogue  # discover -s tests
except ImportError:
    from tests.test_catalogue import build as build_catalogue

FX = Path(__file__).parent / "fixtures"
SOURCE = {"facebook": "facebook", "instagram": "instagram", "threads": "instagram", "whatsapp": "whatsapp", "x": "x"}


PUBLIC = {"website_public": True, "site": "https://theearnalism.com", "address": "theearnalism.com",
          "brand": "Earnalism", "hidden_tags": ["#theearnalism"]}
HIDDEN = {**PUBLIC, "website_public": False}


def run(ledger=None, week_id="2026-W49", **kw):
    out = Path(tempfile.mkdtemp())
    kw.setdefault("render_cards", False)
    kw.setdefault("contract", PUBLIC)   # the website-public behaviour; HiddenSiteTests covers the switch off
    kw.setdefault("per_week", 3)
    cat = kw.pop("cat", None) or build_catalogue()
    led = week.build(cat, week_id, ledger or {}, out, **kw)
    return json.loads((out / "posts.json").read_text(encoding="utf-8")), led, out


class WeekTests(unittest.TestCase):
    def test_cadence_and_days(self):
        doc, _, out = run()
        counts = {}
        for p in doc["posts"]:
            counts[p["platform"]] = counts.get(p["platform"], 0) + 1
            self.assertEqual(p["status"], "draft")
        self.assertEqual(counts, {"facebook": 7, "instagram": 4, "x": 7, "threads": 7, "whatsapp": 3})
        self.assertEqual(sorted({p["day"] for p in doc["posts"]})[0], "2026-11-30")  # Monday of 2026-W49
        self.assertEqual(sorted({p["day"] for p in doc["posts"]})[-1], "2026-12-06")
        self.assertTrue(doc["posts"][0]["id"].startswith("2026-W49-"))
        plan = (out / "plan.md").read_text(encoding="utf-8")
        self.assertIn("Drafts only — nothing is posted until the owner approves", plan)

    def test_rotation_prefers_never_featured(self):
        ledger = {"featured": {"bicharak": "2026-W48", "the-selfish-giant-en": "2026-W47"}}
        doc, led, _ = run(ledger, per_week=1)
        self.assertEqual(doc["titles"], ["kshudhita-pashan-en"])
        self.assertEqual(led["featured"]["kshudhita-pashan-en"], "2026-W49")
        self.assertEqual(ledger["featured"].get("kshudhita-pashan-en"), None)  # input untouched
        doc, _, _ = run({"featured": {"bicharak": "2026-W48", "kshudhita-pashan-en": "2026-W49"}}, per_week=1)
        self.assertEqual(doc["titles"], ["the-selfish-giant-en"])

    def test_explicit_titles_override(self):
        doc, _, _ = run(titles=["the-selfish-giant-en"])
        self.assertEqual(doc["titles"], ["the-selfish-giant-en"])
        with self.assertRaises(ValueError):
            run(titles=["nope"])

    def test_links_carry_platform_source_and_slug_campaign(self):
        doc, _, _ = run()
        for p in doc["posts"]:
            q = parse_qs(urlsplit(p["link"]).query)
            self.assertEqual(q["utm_source"], [SOURCE[p["platform"]]])
            self.assertEqual(q["utm_campaign"], [p["slug"]])
            self.assertEqual(urlsplit(p["link"]).netloc, "theearnalism.com")
            if p["platform"] == "threads":
                self.assertTrue(q["utm_content"][0].startswith("threads-"))

    def test_every_quote_is_the_books_exact_words(self):
        doc, _, _ = run()
        cat = {t["slug"]: t for t in build_catalogue()["titles"]}
        quotes = [p for p in doc["posts"] if p["quote"]]
        self.assertTrue(quotes)
        for p in quotes:
            text = " ".join(" ".join(q["text"].split()) for u in catalogue.load_units(cat[p["slug"]]["packet"])
                            for q in u["paragraphs"])
            self.assertIn(p["quote"], text)
            self.assertIn(p["quote"], p["copy"])

    def test_unverifiable_quote_is_not_used(self):
        real = week.verify_quote
        banned = []

        def tampered(quote, units):
            if not banned:
                banned.append(quote)
            if quote == banned[0]:
                raise ValueError("not the book's words")
            return real(quote, units)
        with mock.patch.object(week, "verify_quote", tampered):
            doc, _, _ = run()
        self.assertTrue(banned)
        self.assertFalse(any(p["quote"] == banned[0] for p in doc["posts"]))

    CURATED = "The birds sat on the trees and sang so sweetly that the children used to stop their games in order to listen to them."

    def test_curated_quotes_override_and_fallback(self):
        doc, _, _ = run(quotes={"the-selfish-giant-en": [self.CURATED]})
        giant = [p["quote"] for p in doc["posts"] if p["slug"] == "the-selfish-giant-en" and p["quote"]]
        self.assertTrue(giant)
        self.assertEqual(set(giant), {self.CURATED})
        other = [p["quote"] for p in doc["posts"] if p["slug"] != "the-selfish-giant-en" and p["quote"]]
        self.assertTrue(other)  # titles absent from the file keep auto-picked quotes

    def test_curated_quote_not_in_book_is_refused_naming_slug(self):
        with self.assertRaises(ValueError) as cm:
            run(quotes={"bicharak": ["This sentence is not in the book at all, not one word of it."]})
        self.assertIn("bicharak", str(cm.exception))

    def test_cli_quotes_file(self):
        from esm import cli
        d = Path(tempfile.mkdtemp())
        cat = d / "cat.json"
        cat.write_text(json.dumps(build_catalogue()), encoding="utf-8")
        q = d / "q.json"
        q.write_text(json.dumps({"schema": "earnalism.social_quotes.v1",
                                 "quotes": {"the-selfish-giant-en": [self.CURATED]}}), encoding="utf-8")
        base = ["week", "--catalogue", str(cat), "--week", "2026-W49", "--no-cards"]
        self.assertEqual(cli.main(base + ["--out", str(d / "o"), "--quotes", str(q)]), 0)
        self.assertIn(self.CURATED, (d / "o" / "posts.json").read_text(encoding="utf-8"))
        q.write_text(json.dumps({"schema": "earnalism.social_quotes.v1",
                                 "quotes": {"bicharak": ["Not in the book, nothing like it, not at all."]}}), encoding="utf-8")
        self.assertEqual(cli.main(base + ["--out", str(d / "o2"), "--quotes", str(q)]), 2)
        q.write_text("{}", encoding="utf-8")
        self.assertEqual(cli.main(base + ["--out", str(d / "o3"), "--quotes", str(q)]), 2)

    def test_x_and_threads_have_no_url_in_copy_and_link_in_reply(self):
        doc, _, _ = run()
        for p in (p for p in doc["posts"] if p["platform"] in ("x", "threads")):
            self.assertNotIn("http", p["copy"])
            self.assertEqual(p["reply"].count("https://"), 1)
            self.assertIn(p["link"], p["reply"])
            self.assertLessEqual(len(p["copy"]), 280)
        for p in (p for p in doc["posts"] if p["platform"] not in ("x", "threads")):
            self.assertIsNone(p["reply"])

    def test_instagram_says_link_in_bio_and_keeps_link(self):
        doc, _, _ = run()
        for p in (p for p in doc["posts"] if p["platform"] == "instagram"):
            self.assertTrue("link in bio" in p["copy"] or "লিংক বায়োতে" in p["copy"])
            self.assertNotIn("http", p["copy"])
            self.assertTrue(p["link"].startswith("https://"))
            self.assertEqual(p["kind"], "quote")

    def test_hashtags_per_platform(self):
        from esm.hashtags import BRAND, DISCOVERY
        caps = {"instagram": 5, "x": 2, "threads": 1, "facebook": 6, "whatsapp": 5}
        doc, _, _ = run()
        for p in doc["posts"]:
            tags, plat = p["hashtags"], p["platform"]
            brand = BRAND["instagram" if plat == "whatsapp" else plat]
            self.assertEqual(tags[:len(brand)], brand)
            self.assertLessEqual(len(tags), caps[plat])
            self.assertEqual(len(set(tags)), len(tags))
            if plat != "whatsapp":
                self.assertTrue(p["copy"].rstrip().endswith(" ".join(tags)))
            for filler in ("#viral", "#fyp", "#explore", "#foryou"):
                self.assertNotIn(filler, tags)

    def test_hashtags_rotate_across_posts(self):
        doc, _, _ = run()
        ig = [tuple(p["hashtags"]) for p in doc["posts"] if p["platform"] == "instagram"]
        self.assertGreater(len(set(ig)), 1)

    def test_no_audio_tags_without_audio(self):
        doc, _, _ = run()
        for p in doc["posts"]:
            for tag in ("#Audiobook", "#Audiobooks", "#BengaliAudiobook", "#AudioStory"):
                self.assertNotIn(tag, p["hashtags"])

    def test_adult_titles_have_note_and_no_child_angle(self):
        doc, _, _ = run()
        adult = [p for p in doc["posts"]]  # every fixture title is teen-adult or unrated
        for p in adult:
            self.assertEqual(p["audience_note"], "adult readers")
            for word in ("children", "শিশু", "classroom", "Children", "Classroom"):
                self.assertNotIn(word, p["copy"] + (p["reply"] or ""))

    def test_ai_translation_label_on_every_post(self):
        doc, _, _ = run()
        posts = [p for p in doc["posts"] if p["slug"] == "kshudhita-pashan-en"]
        self.assertTrue(posts)
        for p in posts:
            self.assertIn("AI translation", p["copy"])
        for p in doc["posts"]:
            if p["slug"] != "kshudhita-pashan-en":
                self.assertNotIn("AI translation", p["copy"])

    def test_bengali_title_gets_bengali_copy_and_keywords_unverified(self):
        doc, _, _ = run(titles=["bicharak"])
        fb = next(p for p in doc["posts"] if p["platform"] == "facebook" and p["kind"] == "intro")
        self.assertIn("রবীন্দ্রনাথ ঠাকুরের «বিচারক» — সম্পূর্ণ গল্প\n\nবিনামূল্যে পড়ুন: http", fb["copy"])
        self.assertEqual(fb["copy"].count("বিনামূল্যে পড়ুন"), 1)
        for p in doc["posts"]:
            self.assertTrue(3 <= len(p["keywords"]) <= 5)
            self.assertTrue(all(k["verified"] is False for k in p["keywords"]))
            self.assertNotIn("audiobook", json.dumps(p["keywords"]))

    def test_utm_content_matches_kind_used(self):
        doc, _, _ = run(quotes={"the-selfish-giant-en": ["The birds sat on the trees and sang so sweetly that the "
                                                         "children used to stop their games in order to listen to them."]})
        for p in doc["posts"]:
            q = parse_qs(urlsplit(p["link"]).query)["utm_content"][0]
            pre = "threads-" if p["platform"] == "threads" else ""
            self.assertEqual(q, f"{pre}{p['kind']}-{p['id'][-2:]}")

    def test_x_fallback_to_intro_retags_link(self):
        with mock.patch.object(week, "X_QUOTE_MAX", 1):
            doc, _, _ = run()
        xs = [p for p in doc["posts"] if p["platform"] == "x"]
        self.assertTrue(all(p["kind"] == "intro" and "utm_content=intro-" in p["link"] for p in xs))

    def test_existing_batch_not_overwritten_without_replace_and_never_if_approved(self):
        from esm import approval
        out = Path(tempfile.mkdtemp())
        cat = build_catalogue()
        week.build(cat, "2026-W49", {}, out, render_cards=False)
        with self.assertRaises(ValueError):
            week.build(cat, "2026-W49", {}, out, render_cards=False)
        week.build(cat, "2026-W49", {}, out, render_cards=False, replace=True)
        approval.approve(out, "Owner", "yes, post it")
        with self.assertRaises(ValueError):
            week.build(cat, "2026-W49", {}, out, render_cards=False, replace=True)

    def test_unsupported_language_refused(self):
        cat = build_catalogue()
        cat["titles"][0]["language"] = "hi"
        with self.assertRaises(ValueError) as cm:
            run(cat=cat, titles=[cat["titles"][0]["slug"]])
        self.assertIn("unsupported language", str(cm.exception))

    def test_missing_libraqm_exits_2(self):
        from esm import cli
        d = Path(tempfile.mkdtemp())
        (d / "cat.json").write_text(json.dumps(build_catalogue()), encoding="utf-8")
        with mock.patch.object(week, "quote_card", side_effect=RuntimeError("libraqm missing")):
            self.assertEqual(cli.main(["week", "--catalogue", str(d / "cat.json"), "--week", "2026-W49",
                                       "--out", str(d / "o")]), 2)

    def test_catalogue_packets_are_repo_relative_and_cwd_independent(self):
        import os
        cat = build_catalogue()
        for t in cat["titles"]:
            self.assertFalse(Path(t["packet"]).is_absolute(), t["packet"])
        old = os.getcwd()
        os.chdir(tempfile.mkdtemp())
        try:
            self.assertTrue(catalogue.load_units(cat["titles"][0]["packet"]))
        finally:
            os.chdir(old)

    def test_deterministic(self):
        a, _, _ = run()
        b, _, _ = run()
        self.assertEqual(a, b)

    def test_real_card_renders_1080(self):
        doc, _, out = run(titles=["the-selfish-giant-en"], render_cards=True)
        cards = [p["card"] for p in doc["posts"] if p["card"]]
        self.assertTrue(cards)
        for c in set(cards):
            with Image.open(out / c) as im:
                self.assertEqual(im.size, (1080, 1080))

    def test_bengali_card_renders(self):
        doc, _, out = run(titles=["bicharak"], render_cards=True)
        c = next(p["card"] for p in doc["posts"] if p["card"])
        with Image.open(out / c) as im:
                self.assertEqual(im.size, (1080, 1080))

    def test_bad_week_refused(self):
        for bad in ("2026-49", "2026-W54", "x"):
            with self.assertRaises(ValueError):
                run(week_id=bad)


if __name__ == "__main__":
    unittest.main()


class HiddenSiteTests(unittest.TestCase):
    """Public-site switch hidden (owner, 12 Dec 2026): no link, address, call to read on the site or #theearnalism;
    the brand tags stay."""

    def test_no_post_points_to_the_website(self):
        doc, _, _ = run(contract=HIDDEN)
        for p in doc["posts"]:
            for field in ("copy", "reply", "link"):
                self.assertNotIn("earnalism.com", (p[field] or "").lower(), (p["id"], field))
            self.assertIsNone(p["link"])
            self.assertIsNone(p["reply"])
            for cta in ("Read free", "বিনামূল্যে পড়ুন", "link in bio", "লিংক বায়োতে"):
                self.assertNotIn(cta, p["copy"])
            self.assertNotIn("#theearnalism", p["hashtags"])
            # Brand tags per the 8 Dec 2026 hashtag amendment, minus the hidden #theearnalism: the pair on
            # YouTube, Facebook and LinkedIn, #earnalism in its place on Instagram and X, none on Threads.
            lead = {"youtube": ["#earnalism", "#learnalism"], "facebook": ["#earnalism", "#learnalism"],
                    "linkedin": ["#earnalism", "#learnalism"], "instagram": ["#earnalism"], "x": ["#earnalism"],
                    "whatsapp": ["#earnalism"]}.get(p["platform"], [])
            self.assertEqual(p["hashtags"][:len(lead)], lead, (p["id"], p["platform"]))
            if p["platform"] != "whatsapp":
                self.assertTrue(p["copy"].rstrip().endswith(" ".join(p["hashtags"])))

    def test_the_quote_card_footer_is_the_brand(self):
        with mock.patch.object(week, "quote_card") as card:
            run(contract=HIDDEN, render_cards=True)
        self.assertTrue(card.called)
        self.assertEqual({c.kwargs["footer"] for c in card.call_args_list}, {"Earnalism"})

