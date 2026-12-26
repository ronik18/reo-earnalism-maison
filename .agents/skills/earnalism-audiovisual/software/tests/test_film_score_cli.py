"""film-score: the film quality score of the assembled film, recorded, and the gate on qc and social."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

from eav import cli, film, film_quality, stillreview
from eav.record import Record, sha256_file
from tests import _media as m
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
        self.assertEqual(run("init", "--pipeline", "legacy", self.src, "--root", self.root, "--slug", "selfish-giant")[0], 0)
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
        for f in (self.root / "social").iterdir():   # the public-site switch (contracts/public-site.json) is hidden
            if f.suffix in (".txt", ".json"):
                self.assertNotIn("earnalism.com", f.read_text(encoding="utf-8").lower(), f.name)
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

    # --- a lesson owed holds the score (spec 3.5): the defect ledger's consumer at the film gate -----------------
    def high(self, score=95.0):
        """film-score with a stubbed score_film well above the gate, with no finding of its own."""
        fake = {"schema": film_quality.SCHEMA, "score": score, "gate": 80.0, "passed": True,
                "categories": {c: 0.0 for c in film_quality.WEIGHTS}, "checks": {}, "duration_s": 1.0,
                "delivery": "youtube", "unmeasured": [], "elapsed_s": 0.1, "findings": []}
        with mock.patch.object(film_quality, "score_film", return_value=fake):
            return run("film-score", "film-01", "--root", self.root)

    def owe(self, incidents):
        """`incidents` defect rows, each its own incident, of a kind this title's pipeline has no enforced gate for and
        the lessons registry has no gated entry for; returns the kind."""
        import shutil
        from eav import defects, lessons_registry
        pipeline = Record.load(self.root).data.get("pipeline")

        def rows(kind, n):
            return [{"kind": kind, "key": f"f01s00{i}-1", "source": "review", "at": "2026-12-14T10:00:00+00:00",
                     "features": defects.features({"subject": "a plain wall", "framing": "wide"})} for i in range(n)]
        kind = next(k for k in sorted(defects.kinds())
                    if defects.owed(None, lessons_registry.load(), rows=rows(k, defects.OWED_AT), pipeline=pipeline))
        self.addCleanup(shutil.rmtree, self.root / "learning", True)   # the title root is shared by the class
        for r in rows(kind, incidents):
            self.assertTrue(defects.append(self.root, r))
        return kind

    def scored(self):
        return json.loads((self.root / "quality" / "film-01.json").read_text(encoding="utf-8"))

    def test_a_lesson_owed_holds_the_film_score_below_the_gate(self):
        from eav import defects
        gate = film_quality.FILM_QUALITY_MIN
        code, out = self.high()
        self.assertEqual(code, 0, out)
        free = self.scored()
        self.assertGreaterEqual(free["score"], gate, out)            # the same film with nothing owed passes
        self.assertEqual(free["lessons_owed"], [])
        self.assertNotIn("lessons owed", out)
        self.assertEqual(self.events("film_scored")[-1]["detail"]["lessons_owed"], [])

        kind = self.owe(defects.OWED_AT)
        code, out = run("qc", "--root", self.root)                   # the score above was made before the lesson was owed
        self.assertEqual(code, 2, out)
        self.assertIn("the lessons owed by this title changed since the film score of film-01", out)
        self.assertIn(kind, out)

        code, out = self.high()
        self.assertEqual(code, 0, out)
        held = self.scored()
        self.assertEqual(held["lessons_owed"], [kind])
        self.assertEqual(held["score"], round(min(free["score"], gate - stillreview.BLOCK_CAP_BELOW_GATE), 1))
        self.assertLess(held["score"], gate)
        [finding] = [f for f in held["findings"] if f["category"] == "lessons_owed"]
        self.assertIn(kind, finding["detail"])
        self.assertIn(f"lessons owed: {kind}: the score is held below {gate:g}", out)
        self.assertIn(f"below {gate:g}", out)
        detail = self.events("film_scored")[-1]["detail"]
        self.assertEqual((detail["lessons_owed"], detail["passed"], detail["score"]), ([kind], False, held["score"]))
        code, out = run("qc", "--root", self.root)
        self.assertEqual(code, 5, out)
        self.assertIn(f"film quality {held['score']:.1f}/100 is below {gate:g}", out)

    def test_one_incident_owes_no_lesson_yet(self):
        from eav import defects
        self.owe(defects.OWED_AT - 1)
        code, out = self.high()
        self.assertEqual(code, 0, out)
        self.assertEqual(self.scored()["lessons_owed"], [])
        self.assertGreaterEqual(self.scored()["score"], film_quality.FILM_QUALITY_MIN, out)


class ShotsCutScoreTests(unittest.TestCase):
    """Episodic films Task 6: a `film --shots` cut is scored like any film, and qc and social gate it."""
    fake_job, wav, noise, film_ready = RoundTwo.fake_job, RoundTwo.wav, RoundTwo.noise, RoundTwo.film_ready
    shots_end_to_end = RoundTwo.shots_end_to_end

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.d = Path(cls.tmp.name)
        cls.root = cls.d / "titles" / "selfish-giant"
        cls.src = cls.d / "selfish-giant.json"
        cls.src.write_text(json.dumps(SOURCE), encoding="utf-8")
        cls.rates = cls.d / "rates.json"
        cls.rates.write_text(json.dumps(RATES), encoding="utf-8")
        self = cls()
        self.shots_end_to_end()
        cls.record = (cls.root / "record.json").read_text(encoding="utf-8")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def init_and_plan(self):
        self.assertEqual(run("init", "--pipeline", "legacy", self.src, "--root", self.root)[0], 0)
        self.assertEqual(run("plan", "--root", self.root)[0], 0)

    def setUp(self):
        (self.root / "record.json").write_text(self.record, encoding="utf-8")
        self.fdir = self.root / "film" / "film-01"
        self.mp4 = self.fdir / "film-01.mp4"
        (self.root / "review" / "still-review.json").unlink(missing_ok=True)   # each test starts unreviewed

    def events(self, result):
        return [e for e in Record.load(self.root).data["events"] if e["stage"] == "quality" and e["result"] == result]

    def art(self):
        return [a for a in Record.load(self.root).data["artifacts"] if a["kind"] == "film"][-1]

    def low(self, score=61.5):
        fake = {"schema": film_quality.SCHEMA, "score": score, "gate": 80.0, "passed": False,
                "categories": {c: 0.0 for c in film_quality.WEIGHTS}, "checks": {}, "duration_s": 1.0,
                "delivery": "youtube", "unmeasured": [], "elapsed_s": 0.1,
                "findings": [{"category": "pacing", "at_s": 5.0, "detail": "shot 1 holds 7 s", "fix": "retime"}]}
        with mock.patch.object(film_quality, "score_film", return_value=fake):
            return run("film-score", "film-01", "--root", self.root)

    def review(self, verdict="clean", defects=None, only=None):
        """Sheet the cut and record one answer per item (all clean by default) through the CLI."""
        out = self.d / f"sheet-{len(list(self.d.glob('sheet-*')))}"
        code, text = run("still-review", "sheet", "--root", self.root, "--out", out, "--all")
        self.assertEqual(code, 0, text)
        items = json.loads((out / "manifest.json").read_text(encoding="utf-8"))["items"]
        answers = [{"key": i["key"], "sha256": i["sha256"], "verdict": verdict, "defects": defects or []}
                   for i in items if only is None or i["key"] in only]
        (out / "answers.json").write_text(json.dumps(answers), encoding="utf-8")
        code, text = run("still-review", "record", "--root", self.root, "--results", out / "answers.json",
                         "--reviewer", "test")
        self.assertEqual(code, 0, text)
        return items, out

    def scored(self, score):
        fake = {"schema": film_quality.SCHEMA, "score": score, "gate": 80.0, "passed": film_quality.passed(score),
                "categories": {c: 0.0 for c in film_quality.WEIGHTS}, "checks": {}, "duration_s": 1.0,
                "delivery": "youtube", "unmeasured": [], "elapsed_s": 0.1, "findings": []}
        with mock.patch.object(film_quality, "score_film", return_value=fake):
            return run("film-score", "film-01", "--root", self.root)

    def test_an_unreviewed_cut_is_held_below_the_gate(self):
        """Owner, 14 Dec 2026: a 94.6 score over a film full of hand, horse and beard defects. The measured signals
        cannot see them, so a cut whose stills have no visual review never passes."""
        code, out = self.scored(96.0)
        self.assertEqual(code, 0, out)
        res = json.loads((self.root / "quality" / "film-01.json").read_text(encoding="utf-8"))
        self.assertEqual(res["measured_score"], 96.0)
        self.assertLess(res["score"], 80.0)
        self.assertTrue(res["still_review"]["unreviewed"])
        self.assertIn("not reviewed", res["still_review"]["blocked"][0])
        self.assertIn("BLOCKED", out)
        code, out = run("qc", "--root", self.root)
        self.assertEqual(code, 5, out)

    def test_a_reviewed_clean_cut_keeps_its_measured_score(self):
        items, out = self.review()
        self.assertTrue(items)
        self.assertTrue(all((out / i["picture"]).is_file() for i in items))
        canon = (out / "canon.md").read_text(encoding="utf-8")
        self.assertIn("severities", canon)
        code, text = self.scored(96.0)
        self.assertEqual(code, 0, text)
        res = json.loads((self.root / "quality" / "film-01.json").read_text(encoding="utf-8"))
        self.assertEqual(res["score"], 96.0)
        self.assertEqual(res["still_review"]["blocked"], [])
        code, text = run("still-review", "sheet", "--root", self.root, "--out", self.d / "sheet-empty")
        self.assertEqual(code, 0, text)
        self.assertEqual(json.loads((self.d / "sheet-empty" / "manifest.json").read_text())["items"], [])

    def test_an_owner_flag_blocks_qc_until_rescored_and_survives_a_clean_review(self):
        items, _ = self.review()
        self.assertEqual(self.scored(96.0)[0], 0)
        key = items[0]["key"]
        code, out = run("still-review", "flag", "--root", self.root, "--key", key, "--kind", "extra_figure",
                        "--detail", "Extra horse in middle", "--reviewer", "owner")
        self.assertEqual(code, 0, out)
        code, out = run("qc", "--root", self.root)
        self.assertEqual(code, 2, out)
        self.assertIn("still review of film-01 changed", out)
        self.scored(96.0)
        res = json.loads((self.root / "quality" / "film-01.json").read_text(encoding="utf-8"))
        self.assertEqual(res["still_review"]["open"]["high"], 1)
        self.assertLess(res["score"], 80.0)
        self.assertTrue(any(f["fix"] == f"regenerate_still:{key}" for f in res["findings"]))
        self.review(only=[key])                                    # a later clean review keeps the owner's flag
        rec = json.loads((self.root / "review" / "still-review.json").read_text(encoding="utf-8"))
        mine = [r for r in rec["records"].values() if r["key"] == key]
        self.assertEqual(mine[0]["verdict"], "defect")
        self.assertEqual(mine[0]["defects"][0]["source"], "owner")
        code, out = run("still-review", "status", "--root", self.root)
        self.assertIn("Extra horse in middle", out)

    def test_a_motion_flag_on_a_glide_clears_only_when_its_camera_changes(self):
        """Owner, 14 Dec 2026 (f01s027-4): a face edge torn by a parallax glide over a clean still. The fault is the
        render's, so the flag is bound to the camera: the same still re-rendered flat clears it, a stale cut does not."""
        items, _ = self.review()
        key = items[0]["key"]
        data = json.loads((self.root / "record.json").read_text(encoding="utf-8"))   # this test cut holds statics:
        span = next(s for s in [a for a in data["artifacts"] if a["kind"] == "film"][-1]["meta"]["shot_spans"]
                    if s.get("key") == key)                                          # render its first still as a glide
        span.update(motion="glide", camera_sha256=stillreview.camera_sha({"move": "drift", "zoom": 0.03}))
        (self.root / "record.json").write_text(json.dumps(data), encoding="utf-8")
        art = self.art()
        cams = stillreview.cameras_of(art)
        code, out = run("still-review", "flag", "--root", self.root, "--key", key, "--kind", "motion",
                        "--detail", "face edge breaks during the glide", "--reviewer", "owner")
        self.assertEqual(code, 0, out)
        review = stillreview.load(self.root)
        d = [r for r in review["records"].values() if r["key"] == key][0]["defects"][0]
        self.assertEqual(d["camera_sha256"], cams[key])
        media = stillreview.media_of(art)
        self.assertEqual(stillreview.evaluate(review, media, cams)["open"]["high"], 1)
        self.assertEqual(stillreview.evaluate(review, media, {})["open"]["high"], 1)      # a cut without cameras
        moved = {**cams, key: stillreview.camera_sha({"move": "drift", "flat": True})}
        ev = stillreview.evaluate(review, media, moved)
        self.assertEqual(ev["open"]["high"], 0)
        self.assertEqual(ev["cleared"][0]["key"], key)
        with self.assertRaises(ValueError):
            stillreview.check_defect({"severity": "high", "kind": "motion", "detail": "x", "camera_sha256": "abc"})

    def test_record_refuses_a_stale_sheet_and_a_defect_without_severity(self):
        items, out = self.review()
        bad = [{"key": items[0]["key"], "sha256": "0" * 64, "verdict": "clean", "defects": []}]
        (out / "bad.json").write_text(json.dumps(bad), encoding="utf-8")
        code, text = run("still-review", "record", "--root", self.root, "--results", out / "bad.json", "--reviewer", "t")
        self.assertEqual(code, 2, text)
        self.assertIn("not a still or clip of the current film-01 cut", text)
        bad = [{"key": items[0]["key"], "sha256": items[0]["sha256"], "verdict": "defect",
                "defects": [{"kind": "hands", "detail": "six fingers"}]}]
        (out / "bad.json").write_text(json.dumps(bad), encoding="utf-8")
        code, text = run("still-review", "record", "--root", self.root, "--results", out / "bad.json", "--reviewer", "t")
        self.assertEqual(code, 2, text)
        self.assertIn("severity", text)

    def test_the_cut_records_what_film_score_reads(self):
        meta = self.art()["meta"]
        timing = json.loads((self.fdir / "timing.json").read_text(encoding="utf-8"))["units"]
        self.assertTrue(timing)
        self.assertTrue(all(u["start"] >= film.TITLE_S for u in timing), timing)   # the film timeline, after the title card
        self.assertEqual(meta["timing_sha256"], sha256_file(self.fdir / "timing.json"))
        spans = meta["shot_spans"]
        self.assertEqual(spans[0]["start"], film.TITLE_S)
        self.assertTrue(all(len(s.get("camera_sha256", "")) == 64 for s in spans if s["motion"] == "glide"), spans)
        self.assertEqual({s["motion"] for s in spans}, {"static"})
        self.assertTrue(all(s["key"] == f"{s['scene_id']}-{s['n']}" for s in spans))
        self.assertFalse((self.fdir / "narration.wav").exists())     # the fixture imports no scene voice: reported, not written

    def test_gate_now_scores_shots_cuts(self):
        self.assertEqual(self.events("film_scored"), [])
        code, out = run("qc", "--root", self.root)
        self.assertEqual(code, 2, out)                               # an unscored --shots cut no longer passes the gate
        self.assertIn("film-01 has no film quality score", out)
        self.assertIn("Next: python3 -m eav.cli film-score film-01", out)
        code, out = run("film-score", "film-01", "--root", self.root)
        self.assertEqual(code, 0, out)
        ev = self.events("film_scored")
        self.assertEqual(len(ev), 1)
        d = ev[0]["detail"]     # the shape episodes --approve reads
        self.assertEqual((d["target"], d["film_sha256"], d["path"]), ("film-01", sha256_file(self.mp4), "quality/film-01.json"))
        self.assertEqual(d["passed"], film_quality.passed(d["score"]))
        st = cli._film_score_state(Record.load(self.root), self.art(), actual=True)
        self.assertTrue(st["fresh"])
        res = json.loads((self.root / "quality" / "film-01.json").read_text(encoding="utf-8"))
        self.assertEqual(res["film_sha256"], sha256_file(self.mp4))
        self.assertNotIn("fps", res["checks"]["delivery"]["format"]["value"]["wrong"])   # scored at 24 fps
        self.review()                                                # the cut's stills reviewed clean (eav.stillreview)
        code, out = self.low()
        self.assertEqual(code, 0, out)
        code, out = run("qc", "--root", self.root)
        self.assertEqual(code, 5, out)
        self.assertIn("film-01 film quality 61.5/100 is below 80", out)
        code, out = run("qc", "--root", self.root, "--accept-film-score", "62")
        self.assertEqual(code, 5, out)
        self.assertIn("is not its current score", out)
        code, out = run("qc", "--root", self.root, "--accept-film-score", "61.5")
        self.assertIn("film-01 film quality 61.5/100 below 80 accepted by the owner", out)
        acc = self.events("film_accepted")
        self.assertEqual([(a["detail"]["score"], a["detail"]["film_sha256"]) for a in acc], [(61.5, sha256_file(self.mp4))])

    def test_a_cut_assembled_before_scoring_covered_it_asks_for_a_new_assembly(self):
        def strip(d):
            for a in d["artifacts"]:
                if a["kind"] == "film":
                    a["meta"].pop("shot_spans", None)
        path = self.root / "record.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        strip(data)
        path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        code, out = run("film-score", "film-01", "--root", self.root)
        self.assertEqual(code, 2, out)
        self.assertIn("records no shot spans", out)
        self.assertIn("--shots", out.split("Next:", 1)[1])
        self.assertEqual(self.events("film_scored"), [])

    def test_narration_wav_joins_the_scene_voices_on_the_cut_frame_starts(self):
        d = Path(tempfile.mkdtemp(dir=self.d))
        (d / "voice").mkdir()
        m.speech_gap_wav(d / "voice" / "s1.wav", 4.0, 0.0, 3.5)
        m.speech_gap_wav(d / "voice" / "s2.wav", 3.0, 0.3, 2.8)
        scenes = [("s1", {}, None), ("s2", {}, None)]
        frames = film.scene_frames([4.0, 3.0])
        timing = [{"unit_key": "s1-001", "start": 0.0, "end": 3.5}, {"unit_key": "s2-001", "start": 4.3, "end": 6.8}]
        out = cli._write_score_inputs(d, scenes, frames, timing)
        written = json.loads((d / "timing.json").read_text(encoding="utf-8"))["units"]
        self.assertEqual([(u["unit_key"], u["start"], u["end"]) for u in written],
                         [("s1-001", film.TITLE_S, film.TITLE_S + 3.5), ("s2-001", film.TITLE_S + 4.3, film.TITLE_S + 6.8)])
        self.assertEqual(out["narration_sha256"], sha256_file(d / "narration.wav"))
        x = np.abs(m.samples(d / "narration.wav"))
        self.assertAlmostEqual(len(x) / 48000, 7.0, delta=0.05)
        sec = lambda a, b: float(x[int(a * 48000):int(b * 48000)].max())
        self.assertGreater(sec(0.1, 3.4), 0.1)       # scene 1 speaks
        self.assertLess(sec(3.6, 4.2), 0.01)         # the pause across the scene boundary
        self.assertGreater(sec(4.4, 6.7), 0.1)       # scene 2 speaks from its own 0.3 s: start 4.0 + 0.3
        (d / "voice" / "s2.wav").unlink()
        cli._write_score_inputs(d, scenes, frames, timing)
        self.assertFalse((d / "narration.wav").exists())      # a stale narration is never scored against a new cut


if __name__ == "__main__":
    unittest.main()
