import json
import tempfile
import unittest
from pathlib import Path

from eav.cli import stale_mix_voice
from eav.record import sha256_file


class StaleMixVoiceTests(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        (self.d / "audio").mkdir()
        (self.d / "voice").mkdir()
        self.voice = self.d / "voice" / "s1.wav"
        self.voice.write_bytes(b"old voice")

    def mix(self, sha):
        (self.d / "audio" / "s1.mix.json").write_text(json.dumps({"voice": str(self.voice), "voice_sha256": sha}))

    def test_matching_voice_is_fine(self):
        self.mix(sha256_file(self.voice))
        self.assertIsNone(stale_mix_voice(self.d, "s1"))

    def test_redone_voice_is_stale(self):
        self.mix(sha256_file(self.voice))
        self.voice.write_bytes(b"new voice after a narration redo")
        msg = stale_mix_voice(self.d, "s1")
        self.assertIn("old narration", msg)
        self.assertIn("s1", msg)

    def test_no_mix_record_is_not_judged(self):
        self.assertIsNone(stale_mix_voice(self.d, "s1"))


if __name__ == "__main__":
    unittest.main()
