"""CPU fixtures only: real FFmpeg on synthetic PCM, never the private SG take."""
import array
import hashlib
import json
import math
from pathlib import Path
import shutil
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch
import wave

import window_energy as energy


class WindowEnergyTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = self.root / "synthetic.wav"
        self.output = self.root / "energy.json"
        self.samples = [8192] * 882 + [0] * 882 + [16384, -16384] * 68 + [16384]
        self.write_wave(self.source)

    def write_wave(self, path, *, rate=44100, channels=1):
        with wave.open(str(path), "wb") as stream:
            stream.setnchannels(channels)
            stream.setsampwidth(2)
            stream.setframerate(rate)
            stream.writeframes(struct.pack("<" + "h" * len(self.samples) * channels,
                                           *(self.samples if channels == 1 else [v for v in self.samples for _ in range(channels)])))

    def export(self, **kw):
        return energy.export_energy(self.source, self.output,
            expected_sha256=kw.pop("expected_sha256", energy.file_sha256(self.source)),
            expected_samples=kw.pop("expected_samples", len(self.samples)), **kw)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "existing FFmpeg required")
    def test_real_ffmpeg_exact_windows_partial_levels_hash_and_sample_zero(self):
        result = self.export()
        expected_pcm = struct.pack("<" + "f" * len(self.samples), *(v / 32768 for v in self.samples))
        self.assertEqual(result["PCM_f32le_sha256"], hashlib.sha256(expected_pcm).hexdigest())
        self.assertEqual(result["decoded_samples"], 1901)
        self.assertEqual(result["source_after_sha256"], energy.file_sha256(self.source))
        self.assertEqual(result["full_windows"], 2)
        self.assertEqual(result["final_partial_samples"], 137)
        rows = result["rows"]
        self.assertEqual([(r["start_sample"], r["end_sample_exclusive"]) for r in rows],
                         [(0, 882), (882, 1764), (1764, 1901)])
        self.assertEqual(rows[0]["start_s_exact"], "0/44100")
        self.assertAlmostEqual(rows[0]["rms_dbfs"], 20 * math.log10(.25), places=10)
        self.assertAlmostEqual(rows[0]["peak_dbfs"], 20 * math.log10(.25), places=10)
        self.assertTrue(rows[1]["digital_zero"])
        self.assertIsNone(rows[1]["rms_dbfs"])
        self.assertIsNone(rows[1]["peak_dbfs"])
        self.assertAlmostEqual(rows[2]["rms_dbfs"], 20 * math.log10(.5), places=10)
        self.assertAlmostEqual(rows[2]["peak_dbfs"], 20 * math.log10(.5), places=10)
        self.assertTrue(rows[2]["partial"])
        self.assertIsNone(result["take_noise_floor_dbfs"])
        self.assertIsNone(result["cut_assignment"])
        self.assertIn("ffmpeg version", result["decoder"])
        self.assertEqual(json.loads(self.output.read_text()), result)

    def test_pure_measurement_refuses_incomplete_nonfinite_and_empty_pcm(self):
        for raw in (b"", b"x", struct.pack("<f", float("nan")), struct.pack("<f", float("inf"))):
            with self.subTest(raw=raw), self.assertRaises(energy.EnergyError):
                energy.measure_pcm(raw)
        rows = energy.measure_pcm(struct.pack("<ff", 1., -1.), window=2)
        self.assertEqual(rows[0]["peak_dbfs"], 0.)
        self.assertFalse(rows[0]["partial"])

    def test_wrong_hash_and_frozen_cli_refuse_before_any_tools(self):
        with patch.object(energy, "_capture", side_effect=AssertionError("must not start")):
            with self.assertRaises(energy.EnergyError): self.export(expected_sha256="0" * 64)
            with self.assertRaises(energy.EnergyError): energy.main([str(self.source), str(self.output)])
        self.assertFalse(self.output.exists())
        self.assertEqual(energy.SG_SAMPLES, 3552696)
        self.assertEqual(energy.SG_SHA256, "9eeb4785ee7e95aa25c5048d5ff1a06de0881a6dd48179bdbea49fdc85458220")

    def test_real_wrong_rate_and_stereo_are_refused_without_output(self):
        for rate, channels in ((48000, 1), (44100, 2)):
            with self.subTest(rate=rate, channels=channels):
                self.write_wave(self.source, rate=rate, channels=channels)
                with self.assertRaisesRegex(energy.EnergyError, "original mono"):
                    self.export()
                self.assertFalse(self.output.exists())

    def test_real_wrong_sample_counts_are_refused_without_output(self):
        for delta in (-1, 1):
            with self.subTest(delta=delta), self.assertRaises(energy.EnergyError):
                self.export(expected_samples=len(self.samples) + delta)
            self.assertFalse(self.output.exists())

    def test_source_changed_after_actual_decode_is_refused(self):
        original = energy._capture
        def capture(argv, *args):
            data = original(argv, *args)
            if argv[-1] == "pipe:1":
                with self.source.open("ab") as stream: stream.write(b"changed")
            return data
        with patch.object(energy, "_capture", side_effect=capture):
            with self.assertRaisesRegex(energy.EnergyError, "source changed"):
                self.export()
        self.assertFalse(self.output.exists())

    def test_existing_output_and_late_exclusive_create_race_preserve_other_bytes(self):
        self.output.write_bytes(b"existing")
        with self.assertRaises(FileExistsError): self.export()
        self.assertEqual(self.output.read_bytes(), b"existing")
        self.output.unlink()
        original = energy._capture
        def capture(argv, *args):
            data = original(argv, *args)
            if argv[-1] == "pipe:1": self.output.write_bytes(b"concurrent")
            return data
        with patch.object(energy, "_capture", side_effect=capture):
            with self.assertRaises(FileExistsError): self.export()
        self.assertEqual(self.output.read_bytes(), b"concurrent")

    def test_failed_json_write_removes_own_partial_output(self):
        def broken(document, stream, **kwargs):
            stream.write('{"partial":')
            raise OSError("synthetic write failure")
        with patch.object(energy.json, "dump", side_effect=broken):
            with self.assertRaises(OSError): self.export()
        self.assertFalse(self.output.exists())

    def test_actual_child_watchdog_stdout_stderr_bounds_and_nonzero_exit(self):
        cases = [("import time;time.sleep(1)", 1024, .02, "watchdog"),
                 ("import os;os.write(1,b'x'*65536)", 4, 2, "output"),
                 ("import os;os.write(2,b'x'*70000)", 4, 2, "diagnostics"),
                 ("raise SystemExit(3)", 1024, 2, "exit 3")]
        for code, limit, timeout, message in cases:
            with self.subTest(message=message), self.assertRaisesRegex(energy.EnergyError, message):
                energy._capture([sys.executable, "-c", code], limit, timeout)
        self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
