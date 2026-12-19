"""Source comparison (owner rule, 16 Dec 2026): a manuscript is set beside the real source text before it is corrected.

eav/sourcecompare.py compares letters, marks and digits (spacing and punctuation are not compared) and finds the work
inside a saved page that carries more than the work. `source-compare` keeps the record under <root>/review/;
`rebase-source --against` refuses a reading the source does not have (tests/test_rebase_source.py)."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from eav import cli, sourcecompare

WORK = ("The old house stood at the end of the lane. Nobody had lived in it for forty years, and the garden had "
        "grown over the wall. Every evening a lamp was lit in the upper window, though no one was ever seen to light it.")
PAGE = ("<html><head><title>Tales</title><style>.x{color:red}</style><script>var a = 'the old house';</script></head>"
        "<body><div class='nav'>Contents &middot; Previous &middot; Next</div><h1>The Lamp</h1><p>"
        + WORK.replace(". ", ".</p><p>") + "</p><div class='footer'>This page was last edited in 2021.</div></body></html>")


def export(text=WORK, revision="r-1"):
    half = text.index("Every")
    return {"revision_id": revision, "units": [{"unit_id": "u-1", "paragraphs": [
        {"anchor_id": "a1", "text": text[:half].strip()}, {"anchor_id": "a2", "text": text[half:]}]}]}


class CompareTests(unittest.TestCase):
    def test_the_same_words_agree_whatever_the_spacing_and_punctuation(self):
        got = sourcecompare.compare(WORK, WORK.replace(", ", " ; ").replace(". ", " .\n\n"))
        self.assertTrue(got["found"])
        self.assertEqual(got["differences"], [])
        self.assertEqual(got["outside_letters"], 0)

    def test_the_work_is_found_inside_a_page_that_carries_more(self):
        got = sourcecompare.compare(WORK, sourcecompare.source_text_of(PAGE))
        self.assertTrue(got["found"])
        self.assertEqual(got["differences"], [])
        self.assertGreater(got["outside_letters"], 20)      # the navigation, the heading and the footer

    def test_markup_styles_and_scripts_are_not_text(self):
        text = sourcecompare.source_text_of(PAGE)
        self.assertNotIn("color", text)
        self.assertNotIn("var a", text)
        self.assertIn("Contents · Previous", text)       # entities are read

    def test_one_changed_word_is_one_difference_with_its_place(self):
        got = sourcecompare.compare(WORK.replace("forty", "fifty"), WORK)
        self.assertTrue(got["found"])
        self.assertEqual(len(got["differences"]), 1)
        d = got["differences"][0]
        self.assertEqual((d["manuscript"], d["source"]), ("if", "or"))      # the letters that differ: f and ty are shared
        self.assertIn("fifty", d["near"])

    def test_a_word_missing_at_either_end_is_a_difference_not_outside_text(self):
        for text in (WORK[len("The old "):], WORK[:-len("to light it.")]):
            got = sourcecompare.compare(WORK, text)
            self.assertTrue(got["found"])
            self.assertEqual(len(got["differences"]), 1, got)

    def test_a_file_without_the_work_is_not_found(self):
        got = sourcecompare.compare(WORK, "A book about ships, harbours, tides and the men who sailed. " * 5)
        self.assertFalse(got["found"])
        self.assertEqual(got["differences"], [])

    def test_a_changed_reading_must_stand_in_the_source_with_its_surroundings(self):
        new = WORK.replace("forty", "fifty")
        self.assertEqual(sourcecompare.unsupported_changes(WORK, new, new), [])
        got = sourcecompare.unsupported_changes(WORK, new, WORK)        # the source has the old word
        self.assertEqual([(u["old"], u["new"]) for u in got], [("or", "if")])
        # the new letters standing somewhere else in the source do not support the change here
        elsewhere = WORK + " Fifty ships came in."
        self.assertEqual(len(sourcecompare.unsupported_changes(WORK, new, elsewhere)), 1)
        self.assertEqual(sourcecompare.unsupported_changes(WORK, WORK, "anything"), [])

    def test_a_removed_or_added_word_is_checked_too(self):
        removed = WORK.replace("ever seen", "seen")
        self.assertEqual(sourcecompare.unsupported_changes(WORK, removed, removed), [])
        self.assertEqual(len(sourcecompare.unsupported_changes(WORK, removed, WORK)), 1)
        added = WORK.replace("a lamp", "a small lamp")
        self.assertEqual(len(sourcecompare.unsupported_changes(WORK, added, WORK)), 1)


class CommandTests(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name) / "title"
        self.root.mkdir()
        (self.root / "source.json").write_text(json.dumps(export()), encoding="utf-8")
        self.page = Path(t.name) / "page.html"
        self.page.write_text(PAGE, encoding="utf-8")

    def run_cli(self, *argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            try:
                code = cli.main([str(a) for a in argv])
            except SystemExit as e:
                code = e.code
        return code, out.getvalue()

    def compare(self, *more):
        return self.run_cli("source-compare", "--root", self.root, "--against", self.page,
                            "--against-name", "Tales, 1895, validated transcription", *more)

    def test_an_edition_equal_to_the_source_agrees_and_the_record_is_kept(self):
        code, out = self.compare("--against-url", "https://example.org/tales/the-lamp")
        self.assertEqual(code, 0, out)
        self.assertIn("source-compare: AGREES", out)
        kept = json.loads((self.root / "review" / "source-comparison-r-1.json").read_text(encoding="utf-8"))
        self.assertEqual(kept["schema"], "eav.source-comparison/1")
        self.assertTrue(kept["agrees"])
        self.assertEqual(kept["manuscript"]["sha256"], sourcecompare.sha256_of(self.root / "source.json"))
        self.assertEqual(kept["compared_with"]["sha256"], sourcecompare.sha256_of(self.page))
        self.assertEqual(kept["compared_with"]["url"], "https://example.org/tales/the-lamp")
        self.assertEqual(kept["manuscript"]["revision_id"], "r-1")
        code, out = self.compare()                               # a kept comparison is not overwritten
        self.assertEqual(code, 2, out)
        code, out = self.compare("--out", self.root / "review" / "again.json")
        self.assertEqual(code, 0, out)

    def test_a_differing_reading_exits_1_and_is_listed(self):
        (self.root / "source.json").write_text(json.dumps(export(WORK.replace("forty", "fifty"))), encoding="utf-8")
        code, out = self.compare()
        self.assertEqual(code, 1, out)
        self.assertIn("source-compare: DIFFERS", out)
        self.assertIn("edition 'if', source 'or'", out)
        kept = json.loads((self.root / "review" / "source-comparison-r-1.json").read_text(encoding="utf-8"))
        self.assertFalse(kept["agrees"])

    def test_a_file_without_the_work_writes_nothing(self):
        self.page.write_text("Ships and harbours and tides, and nothing of the story at all. " * 5, encoding="utf-8")
        code, out = self.compare()
        self.assertEqual(code, 1, out)
        self.assertIn("NOT FOUND", out)
        self.assertFalse((self.root / "review").exists())

    def test_the_source_must_be_a_named_file(self):
        code, out = self.run_cli("source-compare", "--root", self.root, "--against", self.page, "--against-name", "  ")
        self.assertEqual(code, 2, out)
        code, out = self.run_cli("source-compare", "--root", self.root, "--against", self.root / "nope.html",
                                 "--against-name", "x")
        self.assertEqual(code, 2, out)
        self.assertFalse((self.root / "review").exists())

    def test_another_export_can_be_compared(self):
        other = self.root.parent / "corrected.json"
        other.write_text(json.dumps(export(revision="r-2")), encoding="utf-8")
        code, out = self.compare("--export", other)
        self.assertEqual(code, 0, out)
        self.assertTrue((self.root / "review" / "source-comparison-r-2.json").is_file())


if __name__ == "__main__":
    unittest.main()
