"""Recorded cut points (eav.take-cuts/1): a root cut_at decision moves a take's unit boundaries, $0, audio unchanged.

Thakurda f01s004-t02 (12 Dec 2026): the slicer had exactly as many silences as boundaries and took them all, so
three cuts fell far from their lines. No network, no credits."""
import json
import shutil

import numpy as np

from eav import take
from eav.record import sha256_file

from tests.test_eleven_import import RATE, _floor, _Title, _voiced, write_wav


def _three_lines(path):
    """Three tones: a long silence early (the decoy the slicer takes) and a short quiet dip where the line ends."""
    x = np.concatenate([_floor(int(0.12 * RATE), 1), _voiced(0.5, 180, 2), _floor(int(0.30 * RATE), 3),
                        _voiced(2.0, 180, 4), _floor(int(0.06 * RATE), 5), _voiced(2.0, 180, 6),
                        _floor(int(0.12 * RATE), 7)])
    write_wav(path, x)
    return x


class SliceOverrideTest(_Title):
    def test_an_override_replaces_the_computed_cut_in_a_quiet_frame(self):
        wav = self.d / "three.wav"
        _three_lines(wav)
        units = [{"unit_key": "a", "text": "x" * 20}, {"unit_key": "b", "text": "x" * 20}]
        out = self.d / "pieces"
        out.mkdir()
        auto = take.slice_take(wav, units, out)
        self.assertEqual(auto["boundaries"][0]["method"], "silence")
        self.assertLess(auto["boundaries"][0]["at_s"], 1.0)        # the early decoy silence
        dip = 0.12 + 0.5 + 0.30 + 2.0 + 0.03                       # inside the 60 ms quiet dip
        got = take.slice_take(wav, units, out, cuts={"a": dip})
        b, = got["boundaries"]
        self.assertEqual((b["method"], b["override_s"]), ("override", round(dip, 4)))
        self.assertAlmostEqual(b["at_s"], dip, places=3)
        joined = np.concatenate([take.decode(out / "a.wav")[0], take.decode(out / "b.wav")[0]])
        self.assertTrue(np.array_equal(joined, take.decode(wav)[0]))   # sample for sample, audio unchanged

    def test_a_cut_in_a_sounding_frame_or_at_no_boundary_is_refused(self):
        wav = self.d / "three.wav"
        _three_lines(wav)
        units = [{"unit_key": "a", "text": "x" * 20}, {"unit_key": "b", "text": "x" * 20}]
        out = self.d / "pieces"
        out.mkdir()
        with self.assertRaisesRegex(ValueError, "not in a quiet frame"):
            take.slice_take(wav, units, out, cuts={"a": 1.5})     # mid-tone
        with self.assertRaisesRegex(ValueError, "not a boundary"):
            take.slice_take(wav, units, out, cuts={"b": 2.95})


class RecordedCutsImportTest(_Title):
    def _cuts(self, man, at_s=None, sha=None):
        """A copy of the narrator take in use with a cuts.json moving its first boundary to its 2nd quiet frame."""
        nar = next(t for t in man["takes"] if t["voice"] == "narrator" and t["boundaries"])
        tid = nar["take_id"]
        for p in self.audio.glob("*"):
            p.unlink()
        f = self.audio / f"{tid}.wav"
        shutil.copyfile(self.root / nar["audio"], f)
        b = nar["boundaries"][0]
        a_, b_ = b["silence_s"]
        at = round(a_ + (b_ - a_) * 0.25, 4) if at_s is None else at_s
        (self.audio / f"{tid}.cuts.json").write_text(json.dumps(
            {"schema": "eav.take-cuts/1", "take_id": tid, "audio_sha256": sha or sha256_file(f),
             "cuts": [{"after": b["after"], "at_s": at}], "why": "root cut_at decision: the line ends here"}),
            encoding="utf-8")
        return nar, at

    def test_a_reslice_of_the_take_in_use_is_a_free_redo_with_the_recorded_cut(self):
        rec, job_id, man = self.imported()
        nar, at = self._cuts(man)
        code, text = self.import_take("--redo-of", job_id)
        self.assertEqual(code, 0, text)
        rman = json.loads((self.root / "jobs" / f"{job_id}-u1" / "take-manifest.json").read_text())
        t, = rman["takes"]
        self.assertEqual((t["take_id"], t["audio_sha256"]), (nar["take_id"], nar["audio_sha256"]))   # same audio
        self.assertEqual((t["credits"], t["chars_billed"], rman["credits"]), (0, 0, 0))
        self.assertEqual(t["generation"]["generation_id"], nar["generation"]["generation_id"])
        self.assertEqual(t["derived"]["method"], "eav.take.slice_take")
        self.assertEqual(t["derived"]["source_audio_sha256"], nar["audio_sha256"])
        b = t["boundaries"][0]
        self.assertEqual((b["method"], b["override_s"]), ("override", at))
        self.assertEqual(t["cuts"]["overrides"], {nar["boundaries"][0]["after"]: at})
        self.assertEqual([x["method"] for x in t["boundaries"][1:]], [x["method"] for x in nar["boundaries"][1:]])

    def test_cuts_for_another_file_or_a_sounding_frame_are_refused(self):
        rec, job_id, man = self.imported()
        before = self.snapshot()
        self._cuts(man, sha="0" * 64)
        code, text = self.import_take("--redo-of", job_id)
        self.assertEqual(code, 2, text)
        self.assertIn("audio_sha256", text)
        self.assertEqual(self.snapshot(), before)
        nar, _ = self._cuts(man, at_s=0.12 + 0.2)            # inside the first piece's tone
        code, text = self.import_take("--redo-of", job_id)
        self.assertEqual(code, 2, text)
        self.assertIn("not in a quiet frame", text)
        self.assertEqual(self.snapshot(), before)
