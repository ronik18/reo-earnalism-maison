"""scripts/fx_from_plan.py: file naming, bed runs, foley placement, levels."""
import importlib.util
import unittest
from pathlib import Path

SPEC = importlib.util.spec_from_file_location("fx_from_plan", Path(__file__).resolve().parents[1] / "scripts" / "fx_from_plan.py")
fx = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(fx)


class FxFromPlanTest(unittest.TestCase):
    def test_file_stem(self):
        self.assertEqual(fx.sound_file_stem("low men's chuckles"), "low-mens-chuckles")
        self.assertEqual(fx.sound_file_stem("noon hush (distant crow, cicada)"), "noon-hush-distant-crow-cicada")

    def test_runs_merge_across_short_gaps_only(self):
        self.assertEqual(fx.merge_runs([(0, 4), (4.5, 8), (12, 15)]), [(0, 8), (12, 15)])

    def test_bed_runs_foley_and_levels(self):
        plan = {"seconds": 20.0, "shots": [
            {"n": 1, "start": 0.0, "end": 6.0, "sound": {"sfx": ["lane ambience"]}},
            {"n": 2, "start": 6.0, "end": 12.0, "sound": {"sfx": ["lane ambience", "temple bell"]}},
            {"n": 3, "start": 12.0, "end": 20.0, "sound": {"sfx": ["ghost"]}}]}
        files = {"lane ambience": (Path("/x/lane.wav"), 95.0), "temple bell": (Path("/x/bell.wav"), 4.0)}
        out, missing = fx.build(plan, files, -20.0, 26.0, 23.0)
        self.assertEqual(missing, ["ghost"])
        self.assertEqual(len(out["ambience"]), 1)
        a = out["ambience"][0]
        self.assertAlmostEqual(a["gain_db"], -46.0)
        self.assertLessEqual(a["at"], 0.0 + 1e-9)
        self.assertGreaterEqual(a["at"] + a["dur"], 12.0)
        self.assertEqual(out["foley"][0]["sfx"], "temple bell")
        self.assertAlmostEqual(out["foley"][0]["gain_db"], -43.0)
        self.assertGreaterEqual(out["foley"][0]["at"], 6.0)

    def test_scene_without_a_bed_takes_the_fallback_bed(self):
        plan = {"seconds": 10.0, "shots": [{"n": 1, "start": 0.0, "end": 10.0, "sound": {"sfx": []}}]}
        out, _ = fx.build(plan, {}, -20.0, 26.0, 23.0, ("day room tone", Path("/x/day.wav"), 95.0))
        self.assertEqual(out["ambience"][0]["sfx"], "day room tone")
        self.assertAlmostEqual(out["ambience"][0]["at"] + out["ambience"][0]["dur"], 10.0)
        self.assertEqual(fx.dominant_bed(out), "day room tone")

    def test_thin_ambience_extends_the_main_bed_over_the_scene(self):
        plan = {"seconds": 60.0, "shots": [{"n": 1, "start": 0.0, "end": 5.0, "sound": {"sfx": ["lane ambience"]}},
                                           {"n": 2, "start": 40.0, "end": 45.0, "sound": {"sfx": ["lane ambience"]}}]}
        out, _ = fx.build(plan, {"lane ambience": (Path("/x/lane.wav"), 95.0)}, -20.0, 26.0, 23.0)
        self.assertGreaterEqual(out["ambience"][0]["at"], 0.0)
        self.assertAlmostEqual(out["ambience"][-1]["at"] + out["ambience"][-1]["dur"], 60.0, delta=1.0)
        self.assertGreater(sum(e["dur"] for e in out["ambience"]), 55.0)

    def test_bed_longer_than_file_is_chained(self):
        plan = {"seconds": 60.0, "shots": [{"n": 1, "start": 0.0, "end": 60.0, "sound": {"sfx": ["rain"]}}]}
        out, _ = fx.build(plan, {"rain": (Path("/x/rain.wav"), 35.0)}, -20.0, 26.0, 23.0)
        e = out["ambience"]
        self.assertGreater(len(e), 1)
        self.assertGreaterEqual(e[-1]["at"] + e[-1]["dur"], 60.0 - 1e-6)
        self.assertLess(e[1]["at"], e[0]["at"] + e[0]["dur"])


if __name__ == "__main__":
    unittest.main()
