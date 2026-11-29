import tempfile
import tracemalloc
import unittest
from unittest import mock

import numpy as np
from pathlib import Path

from eav import mix
from tests import _media as m


class MixTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)
        self.speech = self.d / "speech.wav"
        self.score = self.d / "score.wav"
        m.speech_gap_wav(self.speech, 8, 3, 6)
        m.noise_wav(self.score, 8)

    def tearDown(self):
        self.tmp.cleanup()

    def test_master_hits_target_and_peak(self):
        out = self.d / "master.wav"
        mix.duck_and_master(self.speech, self.score, out, target_lufs=-16)
        got = mix.measure(out)
        self.assertLessEqual(abs(got["lufs"] - (-16)), 1)
        self.assertLessEqual(got["true_peak"], -1.0)

    def test_reel_target(self):
        out = self.d / "master14.wav"
        mix.duck_and_master(self.speech, self.score, out, target_lufs=-14)
        got = mix.measure(out)
        self.assertLessEqual(abs(got["lufs"] - (-14)), 1)
        self.assertLessEqual(got["true_peak"], -1.0)

    def test_score_ducked_under_speech(self):
        out = self.d / "master.wav"
        info = mix.duck_and_master(self.speech, self.score, out, target_lufs=-16)
        x = m.samples(Path(info["score_stem"]))
        win = lambda a, b: x[int(a * 48000):int(b * 48000)]
        pause = m.rms_db(win(0.5, 2.5))
        speaking = m.rms_db(win(3.5, 5.5))
        self.assertGreaterEqual(pause - speaking, 18)

    def test_duck_db_out_of_range_refuses(self):
        for bad in (10, 25):
            with self.assertRaises(ValueError):
                mix.duck_and_master(self.speech, self.score, self.d / "o.wav", -16, duck_db=bad)

    def test_gate_miss_raises(self):
        with mock.patch.object(mix, "measure", return_value={"lufs": -16.0, "true_peak": -0.2}):
            with self.assertRaises(ValueError):
                mix.duck_and_master(self.speech, self.score, self.d / "o.wav", -16)
        with mock.patch.object(mix, "measure", return_value={"lufs": -12.0, "true_peak": -3.0}):
            with self.assertRaises(ValueError):
                mix.duck_and_master(self.speech, self.score, self.d / "o.wav", -16)

    def test_envelope_float32_and_bounded_memory(self):
        fr = mix._frame_gain_db(self.speech, 19)
        self.assertEqual(fr.dtype, np.float32)
        self.assertEqual(mix._gain_for(0, 1000, fr).dtype, np.float32)
        long_s, long_c = self.d / "ls.wav", self.d / "lc.wav"
        m.speech_gap_wav(long_s, 150, 10, 140)
        m.noise_wav(long_c, 150)
        full_stereo_f32 = 150 * 48000 * 2 * 4  # ~57 MB per whole-file array
        with mock.patch.object(mix, "CHUNK_FRAMES", 300):  # 3 s chunks
            tracemalloc.start()
            try:
                mix.duck_and_master(long_s, long_c, self.d / "lo.wav", -16)
                peak = tracemalloc.get_traced_memory()[1]
            finally:
                tracemalloc.stop()
        self.assertLess(peak, full_stereo_f32 // 4)

    def test_arrange_cues(self):
        a, b = self.d / "a.wav", self.d / "b.wav"
        m.sine_wav(a, 2, freq=220)
        m.sine_wav(b, 2, freq=880)
        out = self.d / "arr.wav"
        mix.arrange_cues([a, b], [0, 3.0], 6.0, out)
        x = m.samples(out)
        self.assertAlmostEqual(len(x) / 48000, 6.0, delta=0.05)
        self.assertGreater(m.rms_db(x[int(5 * 48000):int(5.5 * 48000)]), -40)

    def test_arrange_cues_bad_boundaries(self):
        a = self.d / "a.wav"
        m.sine_wav(a, 1)
        with self.assertRaises(ValueError):
            mix.arrange_cues([a], [0, 1], 3, self.d / "x.wav")


class _Capture:
    """A fake ffmpeg writer: keeps the per-10 ms RMS of channel 0 of what is written."""
    def __init__(self):
        self.rms, self.stdin = [], self

    def write(self, data):
        x = np.frombuffer(data, np.float32).reshape(-1, 2)[:, 0].astype(np.float64)
        n = len(x) // mix.FRAME
        self.rms.append(np.sqrt((x[:n * mix.FRAME].reshape(n, mix.FRAME) ** 2).mean(axis=1)))

    def close(self):
        pass

    def wait(self):
        return 0


class LongFilmDuckingTests(unittest.TestCase):
    """Regression (bicharak film-01): past 2**24 samples (~350 s at 48 kHz) the float32 sample index
    of _gain_for stopped advancing, so each 30 s chunk took one gain, the gain at its start: a chunk
    that started in a pause left its speech un-ducked (~19 dB too loud), one that started in speech
    over-ducked its pauses."""
    SECONDS = 420          # 14 chunks of 30 s: chunks 12 and 13 lie past 2**24 samples
    AMP = 0.5              # score: a constant-level 100 Hz sine, so its 10 ms RMS is AMP / sqrt(2)

    @staticmethod
    def _speaking(t):
        # 12 s of speech, 4 s of pause, from 2 s on: speech crosses chunk boundaries (30, 60, 90 s...)
        return (t >= 2) & (((t - 2) % 16) < 12)

    def _stream(self, path, chunk_samples):
        total = self.SECONDS * mix.RATE
        for a in range(0, total, chunk_samples):
            t = np.arange(a, min(total, a + chunk_samples), dtype=np.float64) / mix.RATE
            if Path(path).name == "speech.wav":
                x = 0.3 * np.sin(2 * np.pi * 220 * t) * self._speaking(t)
            else:
                x = self.AMP * np.sin(2 * np.pi * 100 * t)
            yield np.repeat(x.astype(np.float32)[:, None], 2, axis=1)

    def test_gain_index_exact_past_2_pow_24(self):
        frame_db = np.zeros(200_000, np.float32)   # 2000 s of frames
        frame_db[180_000:] = -19.0                 # speech from 1800 s on
        start = 1801 * mix.RATE                    # 86.4 M samples: far past float32's 2**24
        g = mix._gain_for(start, 4 * mix.FRAME, frame_db)
        self.assertTrue(np.allclose(20 * np.log10(g), -19.0, atol=1e-3))
        ramp = np.linspace(0, -19, 101, dtype=np.float32)
        frame_db[100_000:100_101] = ramp           # a 1 s ramp around 1000 s
        g = mix._gain_for(100_000 * mix.FRAME, 100 * mix.FRAME, frame_db)
        self.assertGreater(float(g[0]) / float(g[-1]), 8.0)  # it still moves inside one call

    def test_score_ducked_in_every_chunk(self):
        stem, pre = _Capture(), _Capture()
        writers = iter([stem, pre])
        with mock.patch.object(mix, "_stream", self._stream), \
                mock.patch.object(mix, "_writer", lambda p: next(writers)), \
                mock.patch.object(mix, "_loudnorm_gated", return_value={}):
            mix.duck_and_master(Path("speech.wav"), Path("score.wav"), Path("out.wav"), -16, duck_db=19)
        rms = np.concatenate(stem.rms)
        db = 20 * np.log10(np.maximum(rms, 1e-12)) - 20 * np.log10(self.AMP / np.sqrt(2)) \
            - mix.SCORE_GAIN_DB                    # the duck gain actually applied, per frame
        t = (np.arange(len(db)) + 0.5) * mix.FRAME / mix.RATE
        # well inside speech / pauses (1 s from any edge), so the 150 ms ramps never count
        inner_speech = self._speaking(t) & self._speaking(t - 1) & self._speaking(t + 1)
        inner_pause = (t > 1) & ~self._speaking(t) & ~self._speaking(t - 1) & ~self._speaking(t + 1)
        chunk_s = mix.CHUNK_FRAMES * mix.FRAME / mix.RATE
        for c in range(int(self.SECONDS / chunk_s)):
            inside = (t >= c * chunk_s) & (t < (c + 1) * chunk_s)
            with self.subTest(chunk=c, start_s=c * chunk_s):
                sp, pa = db[inside & inner_speech], db[inside & inner_pause]
                self.assertTrue(len(sp))
                self.assertLess(float(np.abs(sp + 19).max()), 0.5, "score not ducked by 19 dB under speech")
                if len(pa):
                    self.assertLess(float(np.abs(pa).max()), 0.5, "score ducked in a pause")


if __name__ == "__main__":
    unittest.main()


class LoudnormStatsTests(unittest.TestCase):
    BLOCK = ('{\n\t"input_i" : "-20.1",\n\t"input_tp" : "-3.0",\n\t"target_offset" : "0.2"\n}')

    def test_ffmpeg6_json_last(self):
        err = "size=N/A time=00:00:08\n[Parsed_loudnorm_0 @ 0x55d]\n" + self.BLOCK + "\n"
        self.assertEqual(mix.loudnorm_stats(err)["input_i"], "-20.1")

    def test_ffmpeg8_trailing_summary_with_stray_brace(self):
        err = ("[Parsed_loudnorm_0 @ 0x55d]\n" + self.BLOCK + "\n"
               "[out#0/null @ 0x1] video:0KiB audio:2KiB {muxing overhead: unknown}\n"
               "size=N/A time=00:00:08 {x}\n")
        s = mix.loudnorm_stats(err)
        self.assertEqual(s["input_tp"], "-3.0")

    def test_no_block_raises(self):
        with self.assertRaises(ValueError):
            mix.loudnorm_stats("[out#0/null] nothing here {stray}\n")
