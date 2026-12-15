import tempfile
import tracemalloc
import unittest
from unittest import mock

import numpy as np
from pathlib import Path

from eav import mix, retime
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


def _tone(seconds, amp=0.3, freq=220.0):
    t = np.arange(int(seconds * 48000)) / 48000
    return (amp * np.sin(2 * np.pi * freq * t)).astype(np.float32)


def _gap(seconds):
    return np.zeros(int(seconds * 48000), np.float32)


def narration_fixture(path: Path) -> None:
    """~34 s: 1.5 s speech / 1.0 s pause for the first 10 s, then loud and quiet stretches (LRA ~5-6)."""
    parts = []
    for _ in range(4):
        parts += [_tone(1.5), _gap(1.0)]
    for _ in range(4):
        parts += [_tone(2.7), _gap(0.3)]
    for _ in range(4):
        parts += [_tone(2.7, amp=0.12), _gap(0.3)]
    retime.write(path, np.concatenate(parts))


class AudiobookMasterTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)
        self.narr = self.d / "narration.wav"
        narration_fixture(self.narr)
        self.bed = self.d / "bed.wav"
        m.noise_wav(self.bed, 12)
        self.title, self.author, self.closing = (self.d / f"{n}.wav" for n in ("t", "a", "c"))
        retime.write(self.title, _tone(1.2, freq=300))
        retime.write(self.author, _tone(0.9, freq=330))
        retime.write(self.closing, _tone(0.8, freq=260))

    def tearDown(self):
        self.tmp.cleanup()

    def probe(self, path):
        import json
        import subprocess
        out = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                              "stream=codec_name,channels,bit_rate", "-of", "json", str(path)],
                             check=True, capture_output=True, text=True).stdout
        return json.loads(out)["streams"][0]

    def master_part(self, name="out.mp3", **cues):
        out = self.d / name
        return mix.master_audiobook(self.narr, {"part": self.bed, **cues}, out), out

    def test_audiobook_master_meets_targets_after_encode(self):
        info, out = self.master_part(opening=[self.title, self.author], closing=self.closing)
        s = self.probe(out)
        self.assertEqual((s["codec_name"], s["channels"], s["bit_rate"]), ("mp3", 1, "64000"))
        got = mix.measure(out)  # measured on the encoded file, not on the PCM
        self.assertLessEqual(abs(got["lufs"] - (-18)), 1)
        self.assertLessEqual(got["true_peak"], -2.0)
        self.assertGreaterEqual(got["lra"], 4.0)
        self.assertLessEqual(got["lra"], 8.0)
        for k in ("lufs", "true_peak", "lra"):
            self.assertAlmostEqual(info[k], got[k], delta=0.2)

    def test_a_peaky_narration_reaches_the_target_by_limiting_only_its_peaks(self):
        # kabuliwala-en (12 Dec 2026): a voice whose peaks sit high for its loudness came out at -19.4 LUFS,
        # because two-pass linear loudnorm stops at the -3 dBTP pre-encode ceiling; a brief limiter takes only
        # the overshoot so one linear gain reaches -18 LUFS
        x = m.samples(self.narr).astype(np.float64)
        x = x / 32768.0 if np.abs(x).max() > 1.5 else x
        x = x * 0.5
        for t in np.arange(1.0, 33.0, 2.0):   # one 2 ms click near full scale every 2 s
            k = int(t * 48000)
            x[k:k + 96] = 0.98
        peaky = self.d / "peaky.wav"
        retime.write(peaky, x.astype(np.float32))
        info = mix.master_audiobook(peaky, {}, self.d / "peaky.mp3")
        got = mix.measure(self.d / "peaky.mp3")
        self.assertLessEqual(abs(got["lufs"] - (-18)), 1)
        self.assertLessEqual(got["true_peak"], -2.0)
        self.assertGreater(info["peak_limited_db"], 0.0)

    def test_the_peak_limiter_leaves_room_for_one_linear_gain(self):
        x = m.samples(self.narr).astype(np.float64)
        x = (x / 32768.0 if np.abs(x).max() > 1.5 else x) * 0.5
        x[48000:48096] = 0.98
        pre = self.d / "pre.wav"
        retime.write(pre, x.astype(np.float32))
        before = mix.measure(pre)
        cut = mix._limit_peaks_for_linear_gain(pre, -18.0, -3.0, margin_db=0.5)
        after = mix.measure(pre)
        self.assertGreater(cut, 0.0)
        self.assertLessEqual(after["true_peak"] + (-18.0 - after["lufs"]), -3.0 + 0.2)
        self.assertAlmostEqual(after["lufs"], before["lufs"], delta=0.2)   # only the click is touched

    def test_a_narration_with_headroom_is_not_limited(self):
        info, _ = self.master_part()
        self.assertEqual(info["peak_limited_db"], 0.0)

    def test_flat_narration_misses_the_lra_gate(self):
        flat = self.d / "flat.wav"
        retime.write(flat, np.concatenate([_tone(2.7), _gap(0.3)] * 8))
        with self.assertRaisesRegex(ValueError, "LRA"):
            mix.master_audiobook(flat, {}, self.d / "flat.mp3")

    def test_opens_with_title_and_author_and_ends_with_closing_then_3s_room_tone(self):
        info, out = self.master_part(opening=[self.title, self.author], closing=self.closing)
        narr_s = len(m.samples(self.narr)) / 48000
        lead = 1.0 + 1.2 + 0.8 + 0.9 + 1.5  # lead-in, title, gap, author, gap before the body
        self.assertAlmostEqual(info["voice_offset_s"], lead, delta=0.3)  # minus the 40 ms joins
        # spec order: narration, 3 s of room tone, the closing word, then room tone (>= 1 s)
        self.assertAlmostEqual(info["closing_start_s"], info["voice_offset_s"] + narr_s + 3.0, delta=0.1)
        self.assertGreaterEqual(info["duration_s"], info["closing_start_s"] + 0.8 + 1.0)
        x = m.samples(out)
        self.assertGreater(m.rms_db(x[int(1.2 * 48000):int(2.0 * 48000)]), -35)  # the title is spoken
        gap = x[int((info["closing_start_s"] - 2.5) * 48000):int((info["closing_start_s"] - 0.3) * 48000)]
        self.assertLess(m.rms_db(gap), -45)        # 3 s of room tone before the closing word
        self.assertGreater(m.rms_db(gap), -90)
        tail = x[-int(0.8 * 48000):]
        self.assertLess(m.rms_db(tail), -45)       # room tone, not speech or a bed
        self.assertGreater(m.rms_db(tail), -90)    # and never digital zero

    def stem(self, info):
        return m.samples(Path(info["bed_stem"]))

    def test_bed_at_least_24lu_under_voice(self):
        info, out = self.master_part()
        self.assertGreaterEqual(info["bed_under_voice_lu"], 24.0)
        stem = self.d / "stem.wav"
        retime.write(stem, self.stem(info))
        self.assertGreaterEqual(mix.measure(out)["lufs"] - mix.measure(stem)["lufs"], 24.0)

    def test_bed_only_at_intro_outro_and_part_changes(self):
        info, _ = self.master_part()
        x = self.stem(info)
        self.assertGreater(m.rms_db(x[int(2.0 * 48000):int(3.0 * 48000)]), -90)   # part change at the start
        self.assertEqual(float(np.abs(x[int(20 * 48000):int(28 * 48000)]).max()), 0.0)  # none mid-chapter

    def test_bed_ducks_6_db_under_speech(self):
        # white noise: its level is flat over short windows, so the difference measures the ducking alone
        # (pink noise's own window-to-window level varies by about 1 dB, the size of the tolerance)
        m.noise_wav(self.bed, 12, colour="white")
        info, _ = self.master_part()
        x = self.stem(info)
        open_bed = m.rms_db(x[int(0.7 * 48000):int(1.3 * 48000)])    # before the voice enters (1.5 s)
        under = m.rms_db(x[int(2.0 * 48000):int(2.8 * 48000)])
        self.assertAlmostEqual(open_bed - under, 6.0, delta=1.0)

    def test_no_pumping_in_a_longer_heading_pause(self):
        long_pause = self.d / "long.wav"
        retime.write(long_pause, np.concatenate([_tone(1.5), _gap(1.6), _tone(1.5), _gap(1.6), _tone(2.0)] * 3))
        with mock.patch.object(mix, "LRA_LU", (0.0, 20.0)):
            info = mix.master_audiobook(long_pause, {"part": self.bed}, self.d / "lp.mp3")
        x = m.samples(Path(info["bed_stem"]))
        lvl = lambda a, b: m.rms_db(x[int(a * 48000):int(b * 48000)])
        # voice 1.5-3.0 s, 1.6 s pause 3.0-4.6 s, voice 4.6-6.1 s
        for a, b in ((3.2, 3.8), (3.8, 4.5)):
            self.assertLess(abs(lvl(a, b) - lvl(2.0, 2.8)), 3.0)

    def test_memory_is_chunked_on_a_ten_minute_part(self):
        long_s = self.d / "ten.wav"
        m.speech_gap_wav(long_s, 600, 3, 590)
        whole = 600 * 48000 * 4  # one whole-part float32 array
        with mock.patch.object(mix, "LRA_LU", (0.0, 20.0)):
            tracemalloc.start()
            try:
                mix.master_audiobook(long_s, {"part": self.bed}, self.d / "ten.mp3")
                peak = tracemalloc.get_traced_memory()[1]
            finally:
                tracemalloc.stop()
        self.assertLess(peak, whole // 3)

    # ---- Owner Q1 = (b), 30 Nov 2026: a quiet bed THROUGHOUT, in addition to the opening/part/closing music ----
    def under_bed(self, seconds=60, name="under-bed.wav", **kw):
        """A bed at least as long as the chapter: a bed throughout is never looped (review of Tasks 3-4, I3)."""
        path = self.d / name
        m.noise_wav(path, seconds, **kw)
        return path

    def master_under(self, name="under.mp3", bed=None, **cues):
        out = self.d / name
        return mix.master_audiobook(self.narr, {"under": bed or self.under_bed(), **cues}, out), out

    def test_under_bed_shorter_than_the_chapter_is_refused(self):
        """I3: a bed that would loop under the chapter (a hard seam at its end) is refused, naming both durations."""
        with self.assertRaises(ValueError) as e:
            mix.master_audiobook(self.narr, {"under": self.bed, "opening": [self.title, self.author],
                                             "closing": self.closing}, self.d / "short.mp3")   # 12 s bed, 34 s chapter
        text = str(e.exception)
        self.assertIn("score bed", text)
        self.assertIn("12.0 s", text)
        self.assertRegex(text, r"3\d\.\d s")      # the chapter's narration, 34 s and the lead-in
        self.assertIn("loop", text)
        self.assertFalse((self.d / "short.mp3").exists())

    def test_under_bed_as_long_as_the_chapter_still_works(self):
        info, out = self.master_under()
        self.assertTrue(info["bed_throughout"])
        self.assertTrue(out.is_file())

    def test_under_bed_24lu_below_voice(self):
        info, out = self.master_under(opening=[self.title, self.author], closing=self.closing)
        self.assertGreaterEqual(info["bed_under_voice_lu"], 24.0)
        stem = self.d / "ustem.wav"
        retime.write(stem, self.stem(info))
        self.assertGreaterEqual(mix.measure(out)["lufs"] - mix.measure(stem)["lufs"], 24.0)
        x = self.stem(info)
        # continuous: music in the middle of the chapter (where the part/intro/outro beds never play) ...
        self.assertGreater(m.rms_db(x[int(20 * 48000):int(28 * 48000)]), -90)
        # ... and in every second of the narration (10 s windows would hide a gap)
        a = int((info["voice_offset_s"] + 1) * 48000)
        for lo in range(a, a + 30 * 48000, 48000):
            self.assertGreater(m.rms_db(x[lo:lo + 48000]), -90)
        self.assertTrue(info["bed_throughout"])

    def test_under_bed_never_under_title_or_author(self):
        info, _ = self.master_under(opening=[self.title, self.author], closing=self.closing)
        x = self.stem(info)
        self.assertEqual(float(np.abs(x[:int((info["voice_offset_s"] - 0.1) * 48000)]).max()), 0.0)

    def test_under_bed_ducks_6_db_under_speech(self):
        m.noise_wav(self.bed, 40, colour="white")   # flat level over short windows (as long as the chapter): the difference is the ducking
        narr = self.d / "long-pause.wav"
        retime.write(narr, np.concatenate([_tone(3.0), _gap(6.0), _tone(3.0), _gap(6.0), _tone(3.0)]))
        with mock.patch.object(mix, "LRA_LU", (0.0, 60.0)):
            info = mix.master_audiobook(narr, {"under": self.bed}, self.d / "lp-under.mp3")
        x = self.stem(info)
        off = info["voice_offset_s"]
        win = lambda a, b: m.rms_db(x[int((off + a) * 48000):int((off + b) * 48000)])
        # speech 0-3 s, pause 3-9 s (hold 2 s, release 1.5 s: fully risen by 6.5 s), speech 9-12 s
        self.assertAlmostEqual(win(7.0, 8.5) - win(1.0, 2.5), 6.0, delta=1.0)
        self.assertAlmostEqual(win(7.0, 8.5) - win(10.0, 11.5), 6.0, delta=1.0)

    def test_master_gates_still_hold(self):
        for cues in ({}, {"opening": [self.title, self.author], "closing": self.closing},
                     {"intro": self.bed, "outro": self.bed, "opening": [self.title, self.author],
                      "closing": self.closing}):
            with self.subTest(cues=sorted(cues)):
                info, out = self.master_under(**cues)
                got = mix.measure(out)
                self.assertLessEqual(abs(got["lufs"] - (-18)), 1)
                self.assertLessEqual(got["true_peak"], -2.0)
                self.assertGreaterEqual(got["lra"], 4.0)
                self.assertLessEqual(got["lra"], 8.0)
                self.assertEqual(self.probe(out)["bit_rate"], "64000")

    def test_under_bed_hands_over_to_the_intro_and_outro_without_a_gap_or_a_double(self):
        m.noise_wav(self.bed, 12, colour="white")
        info, _ = self.master_under(bed=self.under_bed(colour="white"), intro=self.bed, outro=self.bed, opening=[self.title, self.author],
                                    closing=self.closing)
        x = self.stem(info)
        off = info["voice_offset_s"]
        # around the end of the intro window (voice start + 4 s) and the start of the outro window
        lvl = lambda a, b: m.rms_db(x[int(a * 48000):int(b * 48000)])
        ref = lvl(off + 6, off + 7)   # an under-bed second after the intro window (ducked or not alike)
        for t in (off + 3.0, off + 4.0, off + 5.0):
            self.assertLess(abs(lvl(t, t + 0.5) - ref), 4.0, t)       # no dip and no +6 dB double bed
        end = info["closing_start_s"]
        for t in (end - 6, end - 4, end - 3):
            self.assertLess(abs(lvl(t, t + 0.5) - ref), 4.0, t)

    # ---- 2 Dec 2026 review: the bed's own head (opening chord and motif) is heard twice -------------------------
    def marked_bed(self, seconds=70):
        """A bed whose first 3 s is a loud 440 Hz chord and the rest a 1000 Hz drone: where 440 Hz is heard, the bed's head is."""
        n = int(seconds * 48000)
        t = np.arange(n) / 48000
        y = 0.05 * np.sin(2 * np.pi * 1000 * t)
        y[:3 * 48000] = 0.3 * np.sin(2 * np.pi * 440 * t[:3 * 48000])
        path = self.d / "marked-bed.wav"
        retime.write(path, y.astype(np.float32))
        return path

    def head_power(self, x, a, b):
        """Share of the 440 Hz chord's power in stem seconds [a, b)."""
        seg = x[int(a * 48000):int(b * 48000)] * np.hanning(int(b * 48000) - int(a * 48000))
        f = np.abs(np.fft.rfft(seg)) ** 2
        fr = np.fft.rfftfreq(len(seg), 1 / 48000)
        near = lambda hz: f[(fr > hz - 25) & (fr < hz + 25)].sum()
        return near(440) / (near(440) + near(1000) + 1e-12)

    def marked_master(self):
        bed = self.marked_bed()
        info, _ = self.master_under(bed=bed, intro=bed, outro=bed, opening=[self.title, self.author], closing=self.closing)
        return info, self.stem(info)

    def test_bed_head_replay_is_the_opening_by_design_and_nothing_else(self):
        """The intro cue IS the bed's head under the title and author (design): the chord is heard there."""
        info, x = self.marked_master()
        self.assertGreater(self.head_power(x, 0.2, 2.5), 0.9)

    def test_bed_head_not_replayed_at_narration_start(self):
        """After the intro window (voice start + 4 s) the under bed goes on from where the intro left off, not
        from the bed's first sample again (the chord and motif a second time): the opening chord plays once."""
        info, x = self.marked_master()
        a = info["voice_offset_s"] + 4.0
        self.assertLess(self.head_power(x, a + 0.1, a + 2.0), 0.2)
        self.assertLess(self.head_power(x, a - 1.4, a), 0.2)     # nor in the crossfade (under bed starts 1.5 s before)
        self.assertLess(self.head_power(x, a + 3.0, a + 8.0), 0.2)

    def test_short_bed_refused_naming_required_length(self):
        """With an intro window the under bed continues from it, so it must be at least (intro window + narration)
        long; a shorter one is refused naming that length and its own, not the hard-seam message."""
        bed = self.under_bed(30, "short-under.wav")        # the chapter is about 34 s of narration after 5.4 s of lead-in
        out = self.d / "short-continue.mp3"
        with self.assertRaises(ValueError) as e:
            mix.master_audiobook(self.narr, {"under": bed, "intro": bed, "opening": [self.title, self.author],
                                             "closing": self.closing}, out)
        text = str(e.exception)
        self.assertIn("intro window", text)
        self.assertIn("narration", text)
        self.assertIn("30.0 s", text)                          # the bed's own length
        self.assertRegex(text, r"at least 3\d\.\d s")          # intro window + narration
        self.assertNotIn("seam", text)
        self.assertNotIn("loop", text)
        self.assertFalse(out.exists())

    def test_long_enough_bed_continues_after_the_intro_without_a_seam(self):
        """A slow sweep bed (400 Hz rising 20 Hz a second, so every second has its own pitch): through the handover
        from the intro window to the under bed the stem is the one bed going on, at the pitch the bed has at that
        moment, with no second pitch (a restart or a seam) and no dip."""
        n = 70 * 48000
        t = np.arange(n) / 48000
        path = self.d / "sweep-bed.wav"
        retime.write(path, (0.1 * np.sin(2 * np.pi * (400 * t + 10 * t * t))).astype(np.float32))
        info, _ = self.master_under(bed=path, intro=path, opening=[self.title, self.author])
        x = self.stem(info)
        off = info["voice_offset_s"]
        for lo in (2.0, 3.0, 4.0):                                    # the crossfade is off+2.5 .. off+4.0
            a, b = int((off + lo) * 48000), int((off + lo + 1.0) * 48000)
            f = np.abs(np.fft.rfft(x[a:b].astype(np.float64) * np.hanning(b - a))) ** 2
            fr = np.fft.rfftfreq(b - a, 1 / 48000)
            want = 400 + 20 * (off + lo + 0.5)                        # the sweep's pitch at the window's middle
            share = f[(fr > want - 30) & (fr < want + 30)].sum() / f.sum()
            self.assertGreater(share, 0.9, lo)
        lvl = lambda s: m.rms_db(x[int((off + s) * 48000):int((off + s + 0.4) * 48000)])
        for s in (2.4, 3.0, 3.6, 4.2):                                # no dip in the crossfade
            self.assertLess(abs(lvl(s) - lvl(5.0)), 3.0, s)

    def test_closing_bookend_returns_the_opening_motif_quietly(self):
        """DESIGN, not a defect: the outro cue plays the bed from its head, OUTRO_BED_BEFORE_S (2 s) before the
        closing word, so the opening motif returns quietly under it (a bookend). Measured on the bed stem with the
        marked bed: the chord is present in the 1.5 s before the closing word (>= 90 % of the tonal power) at
        -44.4 dB rms, 3.8 dB under the opening (pinned within 1.5 dB). It was -41.0 dB until 12 Dec 2026, when the
        master read its mono voice 3 dB low (ffmpeg's -ac 2 upmix) and its encode gain lifted the beds 3 dB with it:
        the beds sat about 21 LU under the voice instead of BED_UNDER_VOICE_LU (24)."""
        info, x = self.marked_master()
        c = info["closing_start_s"]
        self.assertGreater(self.head_power(x, c - 1.5, c), 0.9)
        level = m.rms_db(x[int((c - 1.5) * 48000):int(c * 48000)])
        self.assertAlmostEqual(level, -44.4, delta=1.5)
        opening = m.rms_db(x[int(0.2 * 48000):int(2.5 * 48000)])
        self.assertAlmostEqual(opening - level, 3.8, delta=1.5)
        self.assertLess(level, opening)                           # quiet: under the opening, not a second opening

    def test_under_bed_memory_stays_chunked(self):
        long_s = self.d / "ten.wav"
        m.speech_gap_wav(long_s, 600, 3, 590)
        whole = 600 * 48000 * 4
        bed = self.under_bed(620, "long-bed.wav")   # the bed is as long as the chapter, and is held whole
        with mock.patch.object(mix, "LRA_LU", (0.0, 20.0)):
            tracemalloc.start()
            try:
                mix.master_audiobook(long_s, {"under": bed}, self.d / "ten.mp3")
                peak = tracemalloc.get_traced_memory()[1]
            finally:
                tracemalloc.stop()
        self.assertLess(peak, int(620 / 600 * whole) * 2 + whole // 3)   # two copies of the bed and the chunks

    def test_without_under_nothing_changes(self):
        info, _ = self.master_part()
        self.assertFalse(info["bed_throughout"])
        x = self.stem(info)
        self.assertEqual(float(np.abs(x[int(20 * 48000):int(28 * 48000)]).max()), 0.0)

    def test_no_score_pumping_in_pauses(self):
        info, _ = self.master_part()
        x = self.stem(info)
        lvl = lambda a, b: m.rms_db(x[int(a * 48000):int(b * 48000)])
        # voice 1.5-3.0 s, pause 3.0-4.0 s, voice 4.0-5.5 s
        speech = (lvl(2.0, 2.8) + lvl(4.3, 5.2)) / 2
        for a, b in ((3.2, 3.5), (3.5, 3.9)):
            self.assertLess(abs(lvl(a, b) - speech), 3.0)


def _square(seconds, freq, amp):
    t = np.arange(int(seconds * 48000)) / 48000
    return (amp * np.sign(np.sin(2 * np.pi * freq * t))).astype(np.float32)


class AudiobookEncodeTests(unittest.TestCase):
    """kabuliwala-en (12 Dec 2026): the master read its mono voice through ffmpeg's -ac 2 upmix (-3 dB per
    channel), so its first encode pass measured 3 dB low; and the 64 kbps mp3 overshot the PCM true peak by more
    than the 1 dB AUDIOBOOK_PRE_TP allowed, so the loop swung between a true peak over -2 dBTP and -19.7 LUFS."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_mono_chunks_keep_a_mono_files_level(self):
        p = self.d / "mono.wav"
        x = _tone(2.0, amp=0.5)
        retime.write(p, x)
        got = np.concatenate(list(mix._mono_chunks(p)))
        self.assertEqual(len(got), len(x))
        self.assertAlmostEqual(float(np.abs(got).max()), 0.5, delta=0.01)

    def test_the_first_encode_pass_measures_the_real_level(self):
        narr, out = self.d / "narration.wav", self.d / "out.mp3"
        narration_fixture(narr)
        seen = []
        real = mix.measure

        def spy(path):
            r = real(path)
            if Path(path) == out:
                seen.append(r)
            return r

        with mock.patch.object(mix, "measure", side_effect=spy):
            mix.master_audiobook(narr, {}, out)
        self.assertLessEqual(abs(seen[0]["lufs"] - (-18.0)), 1.0)
        self.assertEqual(len(seen), 1)   # a narration with headroom needs one encode

    def test_an_mp3_that_overshoots_the_pcm_true_peak_still_meets_the_gate(self):
        # a 20 ms 3 kHz square burst every 2 s (a hard consonant): the limiter holds it at the -3 dBTP pre-encode
        # ceiling, the mp3 encode lifts it past the -2 dBTP gate, more than a gain inside -18 +-1 LUFS can take back.
        # The old loop ended at true peak +0.5 dBTP; the measured overshoot dips the voice at those bursts only.
        # The lift is the encoder's, and it is chaotic per burst shape: the earlier 4 kHz x 0.7 burst was lifted
        # 2.4 dB by libmp3lame 3.100 (Ubuntu 24.04) but only 0.6 dB by 3.101~svn6525 (Ubuntu 26.04, the CI
        # runner's ffmpeg 8.0.1-3ubuntu2), so that encode met the gate undipped and nothing was measured. This
        # 3 kHz x 0.9 burst was measured on both builds: lifted 2.4 dB (3.100) and 1.5 dB (3.101).
        narr, out = self.d / "bursts.wav", self.d / "bursts.mp3"
        narration_fixture(narr)
        x = retime.read(narr)
        for t in np.arange(1.2, 33.0, 2.0):
            k = int(t * 48000)
            x[k:k + 960] += _square(0.02, 3000, 0.9)[:len(x[k:k + 960])]
        retime.write(narr, x)
        info = mix.master_audiobook(narr, {}, out)
        got = mix.measure(out)
        self.assertLessEqual(abs(got["lufs"] - (-18.0)), 1.0)
        self.assertLessEqual(got["true_peak"], -2.0)
        self.assertTrue(4.0 <= got["lra"] <= 8.0)
        self.assertIsNotNone(info["encode_overshoot_db"], "this encoder build lifted the bursts by less than the "
                             f"gate needs ({info}): the fixture no longer provokes the overshoot this test is about")
        self.assertGreater(info["encode_overshoot_db"], 1.0)   # measured on the encode, not assumed
        self.assertGreater(info["encode_dip_passes"], 0)   # dipped where the encode overshot, no extra limiting
        self.assertAlmostEqual(info["voice_lufs"], -18.0, delta=0.6)   # the gain stayed: only the bursts moved

    def test_the_encode_trim_stays_inside_the_loudness_window(self):
        # over the true peak by 0.4 dB at -18.0 LUFS: trim to -18.5 (0.1 dB guard), never below -18.9
        self.assertAlmostEqual(mix._encode_trim({"lufs": -18.0, "true_peak": -1.6}), -0.5, places=6)
        # too quiet with room under the peak: up to the target
        self.assertAlmostEqual(mix._encode_trim({"lufs": -19.4, "true_peak": -4.0}), 1.4, places=6)
        # over by 1.5 dB: no gain inside the window can fix it, so the peaks must come down
        self.assertIsNone(mix._encode_trim({"lufs": -18.0, "true_peak": -0.5}))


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
