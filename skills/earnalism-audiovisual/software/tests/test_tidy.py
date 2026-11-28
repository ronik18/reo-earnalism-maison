import unittest

import numpy as np

from eav import narration_join as nj
from eav import qc

R = 16000


def tone(s, amp=0.2):
    t = np.arange(int(R * s)) / R
    return (amp * np.sin(2 * np.pi * 220 * t)).astype("float32")


def quiet(s):
    return np.full(int(R * s), 1e-4, dtype="float32")  # about -80 dBFS


class TidyTests(unittest.TestCase):
    def test_cuts_padding_to_keep_ms_each_end(self):
        x = np.concatenate([quiet(1.2), tone(2.0), quiet(1.5)])
        y, rep = nj.tidy(x, R)
        self.assertAlmostEqual(len(y) / R, 2.0 + 2 * nj.TIDY_KEEP_MS / 1000, delta=0.021)
        self.assertAlmostEqual(rep["lead_ms"], 1200 - nj.TIDY_KEEP_MS, delta=11)
        self.assertAlmostEqual(rep["trail_ms"], 1500 - nj.TIDY_KEEP_MS, delta=11)
        self.assertEqual(rep["inner"], [])

    def test_shortens_long_inner_quiet_and_keeps_short_ones(self):
        x = np.concatenate([tone(1.0), quiet(0.3), tone(1.0), quiet(3.0), tone(1.0)])
        y, rep = nj.tidy(x, R)
        self.assertEqual(len(rep["inner"]), 1)
        at, was, kept = rep["inner"][0]
        self.assertAlmostEqual(at, 2300, delta=11)
        self.assertAlmostEqual(was, 3000, delta=11)
        self.assertEqual(kept, nj.TIDY_MAX_INNER_MS)
        self.assertAlmostEqual(len(y) / R, 3.3 + nj.TIDY_MAX_INNER_MS / 1000, delta=0.03)

    def test_speech_is_never_altered(self):
        a, b = tone(1.0), tone(0.8, 0.3)
        y, _ = nj.tidy(np.concatenate([quiet(1.0), a, quiet(2.0), b, quiet(1.0)]), R)
        k = int(R * nj.TIDY_KEEP_MS / 1000)
        np.testing.assert_array_equal(y[k:k + len(a)], a)
        np.testing.assert_array_equal(y[-k - len(b):-k], b)

    def test_all_quiet_take_is_returned_unchanged(self):
        x = quiet(2.0)
        y, rep = nj.tidy(x, R)
        np.testing.assert_array_equal(x, y)
        self.assertEqual(rep, {"lead_ms": 0, "trail_ms": 0, "inner": []})

    def test_tight_take_is_unchanged(self):
        x = tone(1.5)
        y, rep = nj.tidy(x, R)
        np.testing.assert_array_equal(x, y)


class OverlongTests(unittest.TestCase):
    def rows(self, extra):
        base = [{"unit_key": f"u{i}", "voice": "A", "chars": 100, "speech_s": 8.0, "longest_inner_ms": 0,
                 "segmented": False} for i in range(6)]
        return base + extra

    def test_slow_speech_is_suspect(self):
        s = qc.overlong_suspects(self.rows([{"unit_key": "x", "voice": "A", "chars": 50, "speech_s": 12.0,
                                             "longest_inner_ms": 0, "segmented": False}]))
        self.assertEqual([r["unit_key"] for r in s], ["x"])

    def test_long_inner_silence_in_unsegmented_line_is_suspect(self):
        s = qc.overlong_suspects(self.rows([{"unit_key": "x", "voice": "A", "chars": 100, "speech_s": 8.0,
                                             "longest_inner_ms": 2500, "segmented": False}]))
        self.assertEqual([r["unit_key"] for r in s], ["x"])
        self.assertIn("silence inside", s[0]["reasons"][0])

    def test_segment_gap_and_short_lines_are_not_judged(self):
        s = qc.overlong_suspects(self.rows([
            {"unit_key": "seg", "voice": "A", "chars": 100, "speech_s": 8.0, "longest_inner_ms": 2500,
             "segmented": True},
            {"unit_key": "short", "voice": "A", "chars": 10, "speech_s": 5.0, "longest_inner_ms": 0,
             "segmented": False}]))
        self.assertEqual(s, [])

    def test_normal_rows_are_clean(self):
        self.assertEqual(qc.overlong_suspects(self.rows([])), [])


class LevelTests(unittest.TestCase):
    def test_level_of_speech_ignores_quiet(self):
        lv = nj.speech_level_db(np.concatenate([quiet(2.0), tone(1.0, 0.2)]), R)
        self.assertAlmostEqual(lv, 20 * np.log10(0.2 / np.sqrt(2)), delta=0.2)
        self.assertIsNone(nj.speech_level_db(quiet(1.0), R))

    def test_gain_leaves_keep_db_and_caps(self):
        self.assertEqual(nj.level_gain_db(-27.0, -26.0, 0.3), 0.0)
        self.assertAlmostEqual(nj.level_gain_db(-32.0, -26.0, 0.1), 6.0 - nj.LEVEL_KEEP_DB)
        self.assertAlmostEqual(nj.level_gain_db(-18.0, -26.0, 0.5), -(8.0 - nj.LEVEL_KEEP_DB))
        self.assertEqual(nj.level_gain_db(-50.0, -26.0, 0.01), nj.LEVEL_MAX_DB)
        self.assertEqual(nj.level_gain_db(0.0, -36.0, 0.9), -nj.LEVEL_MAX_CUT_DB)
        self.assertAlmostEqual(nj.level_gain_db(-14.0, -34.0, 0.9), -(20.0 - nj.LEVEL_KEEP_DB))
        self.assertEqual(nj.level_gain_db(None, -26.0, 0.1), 0.0)

    def test_gain_never_lifts_peak_past_ceiling(self):
        g = nj.level_gain_db(-36.0, -26.0, 0.8)
        self.assertLessEqual(20 * np.log10(0.8) + g, nj.PEAK_CEILING_DB + 1e-6)


class SpanTests(unittest.TestCase):
    def test_spans_follow_segments_and_gaps(self):
        n = int(R * (1.0 + 0.22 + 2.0))
        self.assertEqual(nj.segment_spans([1.0, 2.0], [220], n, R), [(0, R), (int(1.22 * R), n)])

    def test_mismatch_or_single_segment_gives_none(self):
        self.assertIsNone(nj.segment_spans([1.0, 2.0], [220], int(R * 5.0), R))
        self.assertIsNone(nj.segment_spans([1.0], [], R, R))
        self.assertIsNone(nj.segment_spans(None, None, R, R))


if __name__ == "__main__":
    unittest.main()
