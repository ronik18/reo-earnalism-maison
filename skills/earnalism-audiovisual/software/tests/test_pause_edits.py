"""Pause edits (narration/pause-edits.json): owner-asked silence after a sentence end inside an ElevenLabs take.

Kabuliwala Bengali, 14 Dec 2026: six sentence ends inside takes had 0.15-0.25 s pauses; the owner asked to "fix the
short sentence-end pauses with silence edits". Take manifests are hash-pinned, so the edit is a separate file that
the take track applies, checked against the job's unit rows."""
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np

from eav import cli, jobunits, retime

from tests.test_eleven_import import JobUnitsTest  # noqa: F401  (fixture reuse below)
from tests.test_eleven_import import _Title


def _rows(**over):
    rows = {"u-001": {"text": "সে চলে গেল।", "gap_after": {"kind": "take", "ms": 0}},
            "u-002": {"text": "Then he said, \"come back.\"", "gap_after": {"kind": "take", "ms": 0}},
            "u-003": {"text": "and the door", "gap_after": {"kind": "take", "ms": 0}},
            "u-004": {"text": "It rained.", "gap_after": {"kind": "seam", "ms": 600}},
            "u-005": {"text": "End.", "gap_after": {"kind": "end", "ms": 0}}}
    rows.update(over)
    return rows


def _write(root: Path, edits, schema=jobunits.PAUSE_EDITS_SCHEMA):
    p = root / jobunits.PAUSE_EDITS
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"schema": schema, "edits": edits}), encoding="utf-8")
    return p


class PauseEditsFileTest(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.root = Path(self._td.name)

    def tearDown(self):
        self._td.cleanup()

    def test_no_file_no_edits(self):
        self.assertEqual(jobunits.pause_edits(self.root, _rows()), ({}, None))

    def test_sentence_end_marks(self):
        self.assertTrue(jobunits.sentence_end("সে চলে গেল।"))
        self.assertTrue(jobunits.sentence_end("কোথায়? "))
        self.assertTrue(jobunits.sentence_end("He said, \"come back!\""))
        self.assertTrue(jobunits.sentence_end("It rained.”"))
        self.assertFalse(jobunits.sentence_end("and the door,"))
        self.assertFalse(jobunits.sentence_end("একটু—"))
        self.assertFalse(jobunits.sentence_end(""))

    def test_valid_edits_are_returned_with_the_file_hash(self):
        p = _write(self.root, {"u-001": {"add_ms": 440, "reason": "owner: short sentence-end pause"},
                               "u-002": {"add_ms": 200, "reason": "inside a quotation"}})
        edits, rec = jobunits.pause_edits(self.root, _rows())
        self.assertEqual(edits, {"u-001": 440, "u-002": 200})
        import hashlib
        self.assertEqual(rec["sha256"], hashlib.sha256(p.read_bytes()).hexdigest())
        self.assertEqual(rec["file"], jobunits.PAUSE_EDITS)

    def test_rejections(self):
        cases = {
            "no such unit": {"u-999": {"add_ms": 400, "reason": "x"}},
            "whole number": {"u-001": {"add_ms": 20, "reason": "x"}},
            "whole number of ms": {"u-001": {"add_ms": 1600, "reason": "x"}},
            "whole number ": {"u-001": {"add_ms": 400.0, "reason": "x"}},
            "give the reason": {"u-001": {"add_ms": 400, "reason": "  "}},
            "inside a take": {"u-004": {"add_ms": 400, "reason": "x"}},
            "does not end a sentence": {"u-003": {"add_ms": 400, "reason": "x"}},
        }
        for msg, edits in cases.items():
            with self.subTest(msg):
                _write(self.root, edits)
                with self.assertRaisesRegex(ValueError, msg.strip()):
                    jobunits.pause_edits(self.root, _rows())

    def test_wrong_schema(self):
        _write(self.root, {}, schema="eav.pause-edits/0")
        with self.assertRaisesRegex(ValueError, "must be"):
            jobunits.pause_edits(self.root, _rows())


class TakeTrackEditTest(unittest.TestCase):
    """The edit lengthens the pause by add_ms, at the floor level of the silence round the cut."""

    def _track(self, edits=None, floor_db=-62.0):
        sr = retime.SR
        rng = np.random.default_rng(7)
        floor = 10 ** (floor_db / 20)
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            for k, f in (("u-001", 220), ("u-002", 260)):
                t = np.arange(int(0.6 * sr)) / sr
                word = 0.3 * np.sin(2 * np.pi * f * t)
                sil = rng.standard_normal(int(0.1 * sr)) * floor
                x = np.concatenate([sil, word, sil]) if k == "u-002" else np.concatenate([word, sil])
                retime.write(d / f"{k}.wav", x.astype(np.float32))
            rows = {"u-001": {"text": "Done.", "gap_after": {"kind": "take", "ms": 0}},
                    "u-002": {"text": "Next.", "gap_after": {"kind": "end", "ms": 0}}}
            out = d / "track.wav"
            timing = jobunits.take_track([{"unit_key": "u-001"}, {"unit_key": "u-002"}], rows, d, out,
                                         {"dbfs": -80.0}, edits=edits)
            return timing, retime.read(out)

    def test_edit_adds_exactly_add_ms(self):
        t0, x0 = self._track()
        t1, x1 = self._track({"u-001": 440})
        self.assertEqual(len(x1) - len(x0), int(round(0.44 * retime.SR)))
        self.assertAlmostEqual(t1[1]["start"] - t0[1]["start"], 0.44, places=4)
        self.assertEqual(t1[0], t0[0])                   # the edited unit itself is untouched

    def test_edit_tone_matches_the_local_floor(self):
        t1, x1 = self._track({"u-001": 440}, floor_db=-62.0)
        sr = retime.SR
        a = int(round(t1[0]["end"] * sr)) + int(0.05 * sr)    # inside the added tone, clear of its fades
        seg = x1[a:a + int(0.3 * sr)].astype(np.float64)
        db = 20 * np.log10(np.sqrt(np.mean(seg ** 2)))
        self.assertAlmostEqual(db, -62.0, delta=3.0)     # not the job's -80 dB room tone, and no jump in floor
        self.assertGreater(np.max(np.abs(seg)), 0)       # never digital zero

    def test_floor_ignores_the_speech_decay_at_the_cut(self):
        """Inside a take the unit ends on its speech decay and the pause is the next unit's head (Kabuliwala
        f01s002-004, 14 Dec 2026: a plain RMS of the cut put the tone at -50 dB beside a -70 dB pause)."""
        sr = retime.SR
        rng = np.random.default_rng(3)
        t = np.arange(int(0.6 * sr)) / sr
        decay = (0.3 * np.sin(2 * np.pi * 200 * t) * np.exp(-t / 0.08)       # speech tail, no silence after it,
                 + rng.standard_normal(len(t)) * 10 ** (-65 / 20))            # over the take's room floor
        head = rng.standard_normal(int(0.3 * sr)) * 10 ** (-65 / 20)          # the take's pause, then the word
        nxt = np.concatenate([head, 0.3 * np.sin(2 * np.pi * 240 * t)])
        db = jobunits.edit_floor_db(decay, nxt, sr, -80.0)
        self.assertAlmostEqual(db, -65.0, delta=3.0)

    def test_floor_ignores_a_breath_in_the_pause(self):
        """f01s016-002 / f01s021-002: a breath (-34 to -49 dB) fills most of the pause around a -62 dB silence."""
        sr = retime.SR
        rng = np.random.default_rng(5)
        room = lambda s: rng.standard_normal(int(s * sr)) * 10 ** (-62 / 20)
        breath = rng.standard_normal(int(0.2 * sr)) * 10 ** (-40 / 20)
        piece = np.concatenate([0.3 * np.sin(2 * np.pi * 200 * np.arange(int(0.4 * sr)) / sr), room(0.06)])
        nxt = np.concatenate([breath, room(0.04), 0.3 * np.sin(2 * np.pi * 240 * np.arange(int(0.4 * sr)) / sr)])
        self.assertAlmostEqual(jobunits.edit_floor_db(piece, nxt, sr, -80.0), -62.0, delta=3.0)

    def test_floor_is_clamped(self):
        sr = retime.SR
        loud = 0.3 * np.sin(2 * np.pi * 200 * np.arange(int(0.6 * sr)) / sr)
        self.assertEqual(jobunits.edit_floor_db(loud, loud, sr, -80.0), jobunits.EDIT_FLOOR_DB[1])
        self.assertEqual(jobunits.edit_floor_db(np.zeros(10), np.zeros(10), sr, -72.0), -72.0)

    def test_no_edit_on_the_last_unit(self):
        _, x0 = self._track()
        _, x1 = self._track({"u-002": 440})
        self.assertEqual(len(x0), len(x1))


class MeasuredTrackEditTest(_Title):
    """Through cli._measured_track on an imported ElevenLabs v2 job."""

    def test_edit_applies_and_is_recorded(self):
        rec, job_id, man = self.imported()
        job = cli._find(rec, job_id)
        units = self.units()
        rows = {u["unit_key"]: u for u in man["units"]}
        k = next((u["unit_key"] for u in units[:-1]
                  if rows[u["unit_key"]]["gap_after"]["kind"] == "take"
                  and jobunits.sentence_end(rows[u["unit_key"]].get("text"))), None)
        if k is None:
            self.skipTest("the fixture has no sentence end inside a take")
        base, _ = cli._measured_track(rec, units, job, self.d / "base.wav")
        _write(self.root, {k: {"add_ms": 300, "reason": "test"}})
        timing, prov = cli._measured_track(rec, units, job, self.d / "edited.wav")
        i = [t["unit_key"] for t in timing].index(k)
        gap0 = base[i + 1]["start"] - base[i]["end"]
        gap1 = timing[i + 1]["start"] - timing[i]["end"]
        self.assertAlmostEqual(gap1 - gap0, 0.3, places=3)
        self.assertEqual(prov["take_track"]["pause_edits"]["add_ms"], {k: 300})

    def test_bad_edit_stops(self):
        rec, job_id, man = self.imported()
        job = cli._find(rec, job_id)
        _write(self.root, {"no-such-unit": {"add_ms": 300, "reason": "test"}})
        with self.assertRaises(cli.Stop):
            cli._measured_track(rec, self.units(), job, self.d / "t.wav")


if __name__ == "__main__":
    unittest.main()
