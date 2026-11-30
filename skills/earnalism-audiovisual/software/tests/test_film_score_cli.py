"""film-score: the film quality score of the assembled film, recorded, and the gate on qc and social."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from eav import film_quality
from eav.record import Record, sha256_file
from tests.test_cli import RoundTwo, SOURCE, RATES, run
from tests.test_social import EDITION


class FilmScoreCommandTests(unittest.TestCase):
    fake_job, wav, noise, film_ready = RoundTwo.fake_job, RoundTwo.wav, RoundTwo.noise, RoundTwo.film_ready

    @classmethod
    def setUpClass(cls):
        """One assembled film for the class; each test works on a fresh copy of its record."""
        cls.tmp = tempfile.TemporaryDirectory()
        cls.d = Path(cls.tmp.name)
        cls.root = cls.d / "titles" / "selfish-giant"
        cls.src = cls.d / "selfish-giant.json"
        cls.src.write_text(json.dumps({**SOURCE, "edition_id": EDITION}), encoding="utf-8")
        cls.rates = cls.d / "rates.json"
        cls.rates.write_text(json.dumps(RATES), encoding="utf-8")
        self = cls()
        self.film_ready()
        bed = cls.d / "bed.wav"
        self.noise(bed, 30)
        code, cls.film_out = run("film", "--root", cls.root, "--logo", cls.d / "logo.png", "--end-card",
                                 cls.d / "end.png", "--score", bed, "--score-route", "vcsl")
        assert code == 0, cls.film_out
        cls.record = (cls.root / "record.json").read_text(encoding="utf-8")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def init_and_plan(self):
        self.assertEqual(run("init", self.src, "--root", self.root, "--slug", "selfish-giant")[0], 0)
        self.assertEqual(run("plan", "--root", self.root)[0], 0)

    def setUp(self):
        (self.root / "record.json").write_text(self.record, encoding="utf-8")
        self.mp4 = self.root / "film" / "film-01" / "film-01.mp4"

    def events(self, result):
        return [e for e in Record.load(self.root).data["events"] if e["stage"] == "quality"
                and e["result"] == result]

    def social(self, *extra):
        return run("social", "--root", self.root, "--site", "https://theearnalism.com",
                   "--title", "The Selfish Giant", "--author", "Oscar Wilde", *extra)

    def edit_record(self, change):
        """Rewrite record.json on disk: Record._save merges its own appends with the file (append-only
        lists), so an edit of rec.data alone would be merged back."""
        path = self.root / "record.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        change(data)
        path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    def drop_scores(self):
        self.edit_record(lambda d: d.update(events=[e for e in d["events"] if e["result"] != "film_scored"]))

    def low(self, score=61.5):
        """film-score with a stubbed score_film below the gate."""
        fake = {"schema": film_quality.SCHEMA, "score": score, "gate": 80.0, "passed": False,
                "categories": {c: 0.0 for c in film_quality.WEIGHTS}, "checks": {}, "duration_s": 1.0,
                "delivery": "youtube", "unmeasured": [], "elapsed_s": 0.1,
                "findings": [{"category": "picture", "at_s": 2.0, "detail": "still s1-1 is soft",
                              "fix": "regenerate_still:s1-1"},
                             {"category": "mix", "at_s": 3.0, "detail": "music within 2 dB", "fix": "remix"}]}
        with mock.patch.object(film_quality, "score_film", return_value=fake):
            return run("film-score", "film-01", "--root", self.root)

    def test_film_scores_itself_after_assembly(self):
        self.assertIn("film-01 film quality ", self.film_out)
        self.assertIn("categories: sync ", self.film_out)
        ev = self.events("film_scored")
        self.assertEqual(len(ev), 1)
        self.assertEqual(ev[0]["detail"]["film_sha256"], sha256_file(self.mp4))

    def test_film_score_writes_json_and_event(self):
        code, out = run("film-score", "1", "--root", self.root)
        self.assertEqual(code, 0, out)
        res = json.loads((self.root / "quality" / "film-01.json").read_text())
        self.assertEqual(res["schema"], "eav.film_quality/1")
        self.assertEqual(res["film_sha256"], sha256_file(self.mp4))
        d = self.events("film_scored")[-1]["detail"]
        self.assertEqual(len(self.events("film_scored")), 2)
        self.assertEqual((d["target"], d["score"], d["film_sha256"], d["path"]),
                         ("film-01", res["score"], sha256_file(self.mp4), "quality/film-01.json"))
        self.assertEqual(set(d["categories"]), set(film_quality.WEIGHTS))
        self.assertEqual(d["json_sha256"], sha256_file(self.root / "quality" / "film-01.json"))
        self.assertIn(f"film quality {res['score']:.1f}/100", out)
        self.assertIn("written: ", out)
        self.assertIn("Next: ", out)
        self.assertGreaterEqual(res["score"], 80, out)  # the synthetic film passes: Next moves on to qc
        self.assertNotIn("film-score", out.split("Next: ", 1)[1])

    def test_gate_refuses_a_film_without_a_score(self):
        self.drop_scores()
        for code, out in (run("qc", "--root", self.root), self.social()):
            self.assertEqual(code, 2, out)
            self.assertIn("has no film quality score", out)
            self.assertIn("Next: python3 -m eav.cli film-score film-01", out)
        self.assertFalse((self.root / "social").exists())
        # next_action names it before qc (reels may come first: an unscored film does not hold them)
        from eav import cli
        self.assertIn("film-score film-01", cli._film_score_next(Record.load(self.root), "film-01", "--root x"))
        self.assertIsNone(cli._film_score_next(Record.load(self.root), "film-01", "--root x", low_only=True))

    def test_gate_refuses_a_stale_score(self):
        self.edit_record(lambda d: next(e for e in reversed(d["events"]) if e["result"] == "film_scored")[
            "detail"].update(film_sha256="0" * 64))
        code, out = run("qc", "--root", self.root)
        self.assertEqual(code, 2, out)
        self.assertIn("of another cut", out)

    def test_gate_refuses_a_low_score_and_takes_the_exact_override(self):
        code, out = self.low()
        self.assertEqual(code, 0, out)
        self.assertIn("below 80", out)
        self.assertIn("regenerate_still: 1 finding(s)", out)
        self.assertIn("regenerate still(s) s1-1", out.split("Next: ", 1)[1])
        self.assertIn("--accept-film-score 61.5", out.split("Next: ", 1)[1])
        code, out = run("qc", "--root", self.root)
        self.assertEqual(code, 5, out)
        self.assertIn("film quality 61.5/100 is below 80", out)
        code, out = run("qc", "--root", self.root, "--accept-film-score", "62")
        self.assertEqual(code, 5, out)
        self.assertIn("is not its current score", out)
        self.assertEqual(self.events("film_accepted"), [])
        code, out = self.social("--accept-film-score", "61.5")
        self.assertEqual(code, 0, out)
        self.assertIn("accepted by the owner", out)
        acc = self.events("film_accepted")
        self.assertEqual(len(acc), 1)
        self.assertEqual((acc[0]["detail"]["score"], acc[0]["detail"]["film_sha256"], acc[0]["detail"]["command"]),
                         (61.5, sha256_file(self.mp4), "social"))
        code, out = run("qc", "--root", self.root, "--accept-film-score", "61.5")
        self.assertNotIn("below 80", out.split("accepted by the owner", 1)[1])
        self.assertIn("film_score", (self.root / "qc" / "report.json").read_text())

    def test_override_of_a_passing_score_is_refused(self):
        code, out = run("qc", "--root", self.root, "--accept-film-score", "50")
        self.assertEqual(code, 2, out)
        self.assertIn("no film below the gate", out)


if __name__ == "__main__":
    unittest.main()
