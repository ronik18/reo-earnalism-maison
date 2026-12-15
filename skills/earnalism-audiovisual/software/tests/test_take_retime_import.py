"""import-take --redo-of with a retimed take (eav.take-retime/1): a pause the owner asked for, $0, never a hand edit.

Owner feedback of 12 Dec 2026 (Thakurda item 8c). No network, no credits."""
import json

from eav import retime
from eav.record import sha256_file

from tests.test_eleven_import import _Title


class RetimedTakeImportTest(_Title):
    def _retimed(self, man, job_id, plan, tamper=False):
        nar = next(t for t in man["takes"] if t["voice"] == "narrator")
        tid = nar["take_id"]
        src = self.root / nar["audio"]
        for p in self.audio.glob("*"):
            p.unlink()
        out = self.audio / f"{tid}.wav"
        retime.retime(src, out, plan, [])
        if tamper:   # a hand edit: one sample changed
            y = retime.read(out)
            y[len(y) // 3] += 0.05
            retime.write(out, y)
        (self.audio / f"{tid}.retime.json").write_text(json.dumps(
            {"schema": "eav.take-retime/1", "take_id": tid, "source_audio_sha256": nar["audio_sha256"],
             "plan": plan, "why": "owner feedback 12 Dec 2026: a small pause"}), encoding="utf-8")
        return nar, out

    def test_a_retimed_take_is_filed_as_a_free_redo_with_its_derivation(self):
        rec, job_id, man = self.imported()
        nar, out = self._retimed(man, job_id, [[0.02, 0.10, 0.40]])
        code, text = self.import_take("--redo-of", job_id)
        self.assertEqual(code, 0, text)
        rman = json.loads((self.root / "jobs" / f"{job_id}-u1" / "take-manifest.json").read_text())
        t, = rman["takes"]
        self.assertEqual(t["take_id"], nar["take_id"])
        self.assertEqual((t["credits"], t["chars_billed"], rman["credits"]), (0, 0, 0))
        self.assertEqual(t["generation"]["generation_id"], nar["generation"]["generation_id"])   # no new generation
        self.assertEqual(t["derived"]["method"], "eav.retime.retime")
        self.assertEqual(t["derived"]["source_audio_sha256"], nar["audio_sha256"])
        self.assertEqual(t["derived"]["plan"], [[0.02, 0.10, 0.40]])
        self.assertEqual(t["audio_sha256"], sha256_file(out))
        self.assertAlmostEqual(t["samples"] / t["rate"] - nar["samples"] / nar["rate"], 0.32, delta=0.03)

    def test_a_hand_edited_or_unplanned_take_is_refused(self):
        rec, job_id, man = self.imported()
        before = self.snapshot()
        self._retimed(man, job_id, [[0.02, 0.10, 0.40]], tamper=True)
        code, text = self.import_take("--redo-of", job_id)
        self.assertEqual(code, 2, text)
        self.assertIn("not eav.retime's output", text)
        self.assertEqual(self.snapshot(), before)            # nothing filed
        nar, out = self._retimed(man, job_id, [[0.02, 0.10, 0.40]])
        code, text = self.import_take()                       # not a redo
        self.assertEqual(code, 2, text)
        self.assertIn("only a redo", text)
