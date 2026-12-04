"""Look-book period check: period-wrong details are found in the world bible and the stills prompts before
any still is made (the বিচারক scene 14 stills: green shutters, gas lamps on posts, pitched tile roofs,
overhead wires, house numbers)."""
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from eav import cli, colab_jobs, periodcheck
from eav.budget import Ledger
from eav.record import Record
from tests.test_colab_jobs import RATES

LEXICON = periodcheck.load_lexicon()
REPO = next(p for p in Path(__file__).resolve().parents if (p / "AGENTS.md").is_file())
BIBLE = REPO / "production" / "audiovisual" / "bicharak" / "specs" / "world-bible.json"
# the world bible before the 28 Nov correction (commit e491153), the lines that were wrong
OLD_BIBLE = {
    "period_and_place": "Bengal, 1880s: colonial Calcutta lanes, lime-plastered brick houses, green wooden "
                        "shutters, iron-barred windows, oil lamps, horse-drawn carriages",
    "clean_frame": "period objects of the 1880s oil-lamp era: bullock carts, horse carriages, palanquins, "
                   "gas lamps on wooden posts, kerosene and clay oil lamps, brick lanes",
}


def terms(findings):
    return {f["term"] for f in findings}


class PeriodCheckTests(unittest.TestCase):
    def test_default_period_is_the_first_entry(self):
        self.assertEqual(next(iter(LEXICON)), "bengal-1880s")

    def test_bengal_1880s_flags_scene14_terms(self):
        found = periodcheck.check(OLD_BIBLE, LEXICON)
        self.assertEqual(terms(found), {"green wooden shutter", "gas lamp"})
        for f in found:
            self.assertEqual(set(f), {"where", "term", "reason", "suggest"})
            self.assertTrue(f["reason"] and f["suggest"])
        prompts = {"p1": "a lane with overhead wires and a pole, an electric glow, a cable across a house number, "
                         "a signboard over a pitched tiled roof with a chimney"}
        self.assertEqual(terms(periodcheck.check(prompts, LEXICON)),
                         {"wire", "pole", "electric", "cable", "house number", "signboard",
                          "pitched tiled roof", "chimney"})

    def test_word_boundaries_and_longest_term_once(self):
        self.assertEqual(periodcheck.check({"p": "a palanquin and a cablegram, polestar"}, LEXICON), [])
        found = periodcheck.check({"p": "a pitched tiled roof"}, LEXICON)
        self.assertEqual([f["term"] for f in found], ["pitched tiled roof"])

    def test_negated_terms_are_not_flagged(self):
        # the period check leaves "no wires" to the builder's no-negatives rule, so it is reported once
        self.assertEqual(periodcheck.check({"p": "a lane with no wires, without a chimney"}, LEXICON), [])
        self.assertEqual(terms(periodcheck.check({"p": "no clouds. A chimney rises"}, LEXICON)), {"chimney"})

    def test_lexicon_covers_electricity_lampposts_and_streetlights(self):
        """Task 3 minor: "electric" missed "electricity"/"electrical", "lamp post" missed "lamppost"/"lamp-post",
        and there was no "streetlight"."""
        text = {"p": "electricity, an electrical hum, a lamppost, a lamp-post, streetlights, a street light"}
        self.assertEqual(terms(periodcheck.check(text, LEXICON)),
                         {"electricity", "electrical", "lamppost", "lamp-post", "streetlight", "street light"})

    def test_light_palette_and_attire_fields_are_scanned(self):
        """Task 3 minor: light_by_time, palette_and_light and judge_attire were never read."""
        bible = {"light_by_time": "night shots lit by a gas lamp", "palette_and_light": "streetlight amber",
                 "judge_attire": "a coat with an electric torch"}
        found = periodcheck.check(periodcheck.bible_texts(bible), LEXICON)
        self.assertEqual({(f["where"], f["term"]) for f in found},
                         {("light_by_time", "gas lamp"), ("palette_and_light", "streetlight"),
                          ("judge_attire", "electric")})

    def test_a_malformed_overrides_file_is_a_clear_refusal(self):
        """Task 3 minor: a gate-overrides.json that is not an object raised AttributeError."""
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / "picks").mkdir()
            path = Path(t) / "picks" / "gate-overrides.json"
            for body, words in (("[1, 2]", "must be a JSON object"), ("{ broken", "is not valid JSON")):
                path.write_text(body, encoding="utf-8")
                with self.assertRaises(ValueError) as cm:
                    periodcheck.overrides(t)
                self.assertIn(words, str(cm.exception))

    def test_corrected_bible_passes(self):
        bible = json.loads(BIBLE.read_text(encoding="utf-8"))
        self.assertEqual(periodcheck.check(periodcheck.bible_texts(bible), LEXICON), [])

    def test_unknown_period_is_refused(self):
        with self.assertRaises(ValueError):
            periodcheck.period_of({"period": "paris-1920s"}, LEXICON)


class StillsBuildTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.record = Record.create(self.root / "rec", "garden-book", {"x": 1})
        self.ledger = Ledger(self.root / "ledger.json")
        self.out = self.root / "rec" / "jobs"
        self.out.mkdir()

    def build(self, prompt, job_id=None):
        spec = {"items": [{"key": "a", "prompt": prompt, "seed": 1}], **({"job_id": job_id} if job_id else {})}
        return colab_jobs.build_job("stills", self.record, spec, self.ledger, RATES, self.out, month="2026-11")

    def write(self, rel, data):
        path = self.record.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data), encoding="utf-8")

    def test_house_style_does_not_force_large_eyes(self):
        self.assertNotIn("large luminous eyes", colab_jobs.HOUSE_STYLE)
        self.assertIn("eyes proportioned to age", colab_jobs.HOUSE_STYLE)

    def test_stills_build_refuses_period_findings_without_override(self):
        with self.assertRaises(ValueError) as caught:
            self.build("a lane with gas lamps on posts")
        self.assertIn("gas lamp", str(caught.exception))
        self.assertIn("prompt:a", str(caught.exception))
        self.assertEqual(list(self.out.iterdir()), [])
        # an old bible is refused too, by its own text
        self.write("specs/world-bible.json", OLD_BIBLE)
        with self.assertRaises(ValueError) as caught:
            self.build("a lamp on a sill")
        self.assertIn("period_and_place", str(caught.exception))
        self.assertIn("green wooden shutter", str(caught.exception))

    def test_override_with_a_reason_lets_the_term_stand_and_is_recorded(self):
        self.write("picks/gate-overrides.json", {"period:gas lamp": "owner approved this gas lamp for the court"})
        r = self.build("a court with a gas lamp", job_id="stills-ok")
        manifest = json.loads(Path(r["manifest"]).read_text(encoding="utf-8"))
        self.assertEqual(manifest["checked_lexicon"]["period"], "bengal-1880s")
        self.assertEqual(manifest["checked_lexicon"]["sha256"],
                         periodcheck.lexicon_sha256(LEXICON, "bengal-1880s"))
        self.assertEqual(manifest["checked_lexicon"]["overridden"], ["gas lamp"])

    def test_blank_reason_is_no_override(self):
        self.write("picks/gate-overrides.json", {"period:gas lamp": "  "})
        with self.assertRaises(ValueError):
            self.build("a court with a gas lamp")

    def test_clean_build_records_the_checked_lexicon(self):
        r = self.build("a kerosene lamp on a wall bracket")
        manifest = json.loads(Path(r["manifest"]).read_text(encoding="utf-8"))
        self.assertEqual(manifest["checked_lexicon"]["period"], "bengal-1880s")
        self.assertIsNone(manifest["checked_lexicon"]["bible"])   # Task 3 minor: no bible here, prompts only
        self.assertNotIn("overridden", manifest["checked_lexicon"])
        with zipfile.ZipFile(r["inputs_zip"]) as z:
            self.assertNotIn("large luminous", json.loads(z.read("job.json"))["items"][0]["prompt"])

    def test_negated_term_is_reported_once_by_the_builder(self):
        with self.assertRaises(ValueError) as caught:
            self.build("a lane, no wires")
        message = str(caught.exception)
        self.assertIn("negative word 'no'", message)
        self.assertNotIn("period", message)


class LookbookCheckCommandTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.record = Record.create(self.root / "rec", "garden-book", {"x": 1})

    def run_cmd(self, *extra):
        import contextlib
        import io
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = cli.main(["lookbook-check", "--root", str(self.record.root), *map(str, extra)])
        return code, out.getvalue()

    def test_old_bible_exits_1_and_corrected_bible_exits_0(self):
        old = self.root / "old.json"
        old.write_text(json.dumps(OLD_BIBLE), encoding="utf-8")
        code, out = self.run_cmd("--bible", old)
        self.assertEqual(code, 1)
        self.assertIn("gas lamp", out)
        self.assertIn("green wooden shutter", out)
        code, out = self.run_cmd("--bible", BIBLE)
        self.assertEqual(code, 0, out)
        self.assertIn("no period-wrong terms", out)

    def test_overridden_terms_are_named_as_standing_for_job_stills(self):
        """Task 3 minor: lookbook-check exits 1 on an overridden term while job stills lets it through; it says so."""
        old = self.root / "old.json"
        old.write_text(json.dumps(OLD_BIBLE), encoding="utf-8")
        (self.record.root / "picks").mkdir()
        (self.record.root / "picks" / "gate-overrides.json").write_text(json.dumps({"period:gas lamp": "owner"}))
        code, out = self.run_cmd("--bible", old)
        self.assertEqual(code, 1)
        self.assertIn("job stills lets those terms through", out)

    def test_default_bible_path_and_missing_file(self):
        code, out = self.run_cmd()
        self.assertEqual(code, 2)
        self.assertIn("does not exist", out)
        (self.record.root / "specs").mkdir()
        (self.record.root / "specs" / "world-bible.json").write_text(json.dumps(OLD_BIBLE), encoding="utf-8")
        self.assertEqual(self.run_cmd()[0], 1)


# ---- Task 12: the bible fields moved to period-lexicons.json "bible_fields"
FROZEN_FIELDS = ("period_and_place", "clean_frame", "palette_and_light", "light_by_time", "judge_attire")
PRODUCTION_BIBLES = sorted((REPO / "production" / "audiovisual").glob("*/specs/world-bible.json"))


def frozen_texts(bible):
    """What bible_texts returned before the move: the frozen tuple inlined, then the character lines."""
    out = {f: bible[f] for f in FROZEN_FIELDS if isinstance(bible.get(f), str)}
    chars = bible.get("characters")
    for name, c in (chars.items() if isinstance(chars, dict) else ()):
        for field in ("description", "appearance"):
            if isinstance(c, dict) and isinstance(c.get(field), str):
                out[f"characters.{name}.{field}"] = c[field]
    return out


class BibleFieldsFromLexiconTest(unittest.TestCase):
    @unittest.skipUnless(PRODUCTION_BIBLES, "no production world bible in this checkout")
    def test_period_findings_unchanged_on_production_bibles(self):
        for path in PRODUCTION_BIBLES:
            bible = json.loads(path.read_text(encoding="utf-8"))
            new = periodcheck.bible_texts(bible)
            self.assertEqual(new, frozen_texts(bible), path.parent.parent.name)
            self.assertEqual(periodcheck.check(new, LEXICON), periodcheck.check(frozen_texts(bible), LEXICON))

    def test_old_bible_findings_unchanged(self):
        bible = {**OLD_BIBLE, "judge_attire": "a coat with an electric torch"}
        self.assertEqual(periodcheck.check(periodcheck.bible_texts(bible), LEXICON),
                         periodcheck.check(frozen_texts(bible), LEXICON))
        self.assertIn("electric", terms(periodcheck.check(periodcheck.bible_texts(bible), LEXICON)))

    def test_bible_fields_from_lexicon(self):
        self.assertEqual(periodcheck.bible_fields(LEXICON), FROZEN_FIELDS)
        self.assertIsInstance(periodcheck.bible_fields(LEXICON), tuple)

    def test_a_bible_adds_fields_and_never_drops_one(self):
        bible = {"costume": "a gas lamp coat", "period_and_place": "a chimney", "period_check_fields": ["costume"]}
        texts = periodcheck.bible_texts(bible, LEXICON)
        self.assertEqual(texts, {"period_and_place": "a chimney", "costume": "a gas lamp coat"})
        self.assertEqual(periodcheck.bible_fields(LEXICON, bible), FROZEN_FIELDS + ("costume",))
        none = {"period_and_place": "a chimney", "period_check_fields": []}
        self.assertEqual(periodcheck.bible_texts(none, LEXICON), {"period_and_place": "a chimney"})
        self.assertEqual(periodcheck.bible_fields(LEXICON, {"period_check_fields": ["clean_frame", "costume"]}),
                         FROZEN_FIELDS + ("costume",))

    def test_fields_come_from_the_lexicon_not_the_code(self):
        lex = {**LEXICON, "bible_fields": ["clean_frame", "mood"]}
        self.assertEqual(periodcheck.bible_fields(lex), ("clean_frame", "mood"))
        self.assertEqual(periodcheck.bible_texts({"clean_frame": "a", "mood": "b", "period_and_place": "c"}, lex),
                         {"clean_frame": "a", "mood": "b"})

    def test_bible_fields_is_not_a_period(self):
        self.assertEqual(periodcheck.period_of({}, LEXICON), "bengal-1880s")
        self.assertEqual(periodcheck.check({"p": "a chimney"}, LEXICON), periodcheck.check({"p": "a chimney"}, LEXICON, "bengal-1880s"))
        with self.assertRaises(ValueError) as cm:
            periodcheck.period_of({"period": "bible_fields"}, LEXICON)
        self.assertNotIn("bible_fields", str(cm.exception).split("(")[1])

    def test_a_malformed_field_list_is_refused(self):
        for bad in ("period_and_place", [], [1], None):
            with self.assertRaises(ValueError):
                periodcheck.bible_fields({**LEXICON, "bible_fields": bad})
        with self.assertRaises(ValueError):
            periodcheck.bible_fields({k: v for k, v in LEXICON.items() if k != "bible_fields"})


if __name__ == "__main__":
    unittest.main()
