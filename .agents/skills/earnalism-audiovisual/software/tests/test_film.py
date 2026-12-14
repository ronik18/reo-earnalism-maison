import hashlib
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from eav import film, mix
from tests import _media as m

PLAN = {"series": "x", "films": [{"unit_ids": [], "scenes": [
    {"scene_id": "s1", "text": "One. Two."}, {"scene_id": "s2", "text": "Three."}]}]}
UNITS = [
    {"unit_key": "s1-001", "text": "One.", "description": "d", "pause_after_ms": 400},
    {"unit_key": "s1-002", "text": "Two.", "description": "d", "pause_after_ms": 800},
    {"unit_key": "s2-001", "text": "Three.", "description": "d", "pause_after_ms": 800},
]


def probe(path, stream, entry):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", stream,
                          "-show_entries", f"stream={entry}", "-of", "json", str(path)],
                         check=True, capture_output=True, text=True).stdout
    return json.loads(out)["streams"][0][entry]


class FilmTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)
        self.wavs = self.d / "wavs"
        self.wavs.mkdir()
        for u in UNITS:
            m.sine_wav(self.wavs / f"{u['unit_key']}.wav", 1.5)

    def tearDown(self):
        self.tmp.cleanup()

    def test_missing_unit_refuses(self):
        (self.wavs / "s2-001.wav").unlink()
        with self.assertRaises(ValueError):
            film.narration_track(UNITS, self.wavs, self.d / "n.wav")

    def test_duplicate_unit_refuses(self):
        with self.assertRaises(ValueError):
            film.narration_track(UNITS + [UNITS[0]], self.wavs, self.d / "n.wav")

    def test_narration_timing(self):
        t = film.narration_track(UNITS, self.wavs, self.d / "n.wav")
        self.assertAlmostEqual(t[0]["start"], 0)
        self.assertAlmostEqual(t[0]["end"], 1.5, delta=0.02)
        self.assertAlmostEqual(t[1]["start"], 1.9, delta=0.02)
        self.assertAlmostEqual(m.samples(self.d / "n.wav").size / 48000, t[-1]["end"], delta=0.05)

    def test_pause_inserted_once_total_is_speech_plus_pauses(self):
        """R8: narration_track is the only place pauses are added; ends are speech ends."""
        durs = [1.2, 0.7, 0.9]
        for u, d in zip(UNITS, durs):
            m.sine_wav(self.wavs / f"{u['unit_key']}.wav", d)
        t = film.narration_track(UNITS, self.wavs, self.d / "n.wav")
        for row, d in zip(t, durs):
            self.assertAlmostEqual(row["end"] - row["start"], d, delta=0.02)
        total = m.samples(self.d / "n.wav").size / 48000
        self.assertAlmostEqual(total, sum(durs) + 0.4 + 0.8, delta=0.03)  # no pause after last
        self.assertAlmostEqual(t[-1]["end"], total, delta=0.03)

    def test_subtitles_cover_timing(self):
        t = film.narration_track(UNITS, self.wavs, self.d / "n.wav")
        srt = film.subtitles(t, UNITS)
        cues = [b.split("\n") for b in srt.strip().split("\n\n")]
        self.assertEqual(len(cues), 3)

        def sec(s):
            h, mi, rest = s.split(":")
            sc, ms = rest.split(",")
            return int(h) * 3600 + int(mi) * 60 + int(sc) + int(ms) / 1000
        spans = [tuple(sec(x) for x in c[1].split(" --> ")) for c in cues]
        for (a, b), (c, _) in zip(spans, spans[1:]):
            self.assertLess(a, b)
            self.assertLessEqual(b, c)
        dur = m.samples(self.d / "n.wav").size / 48000
        self.assertAlmostEqual(spans[-1][1], dur, delta=0.05)

    def test_assemble_duration_matches_audio(self):
        t = film.narration_track(UNITS, self.wavs, self.d / "n.wav")
        mixed = self.d / "mixed.wav"
        m.sine_wav(mixed, t[-1]["end"] + 0.5, freq=330)
        stills = self.d / "stills"
        stills.mkdir()
        for name, col in (("s1", "red"), ("s2", "blue")):
            Image.new("RGB", (320, 180), col).save(stills / f"{name}.png")
        logo, card = self.d / "logo.png", self.d / "card.png"
        Image.new("RGBA", (64, 64), (255, 255, 255, 255)).save(logo)
        Image.new("RGB", (320, 180), "black").save(card)
        out = self.d / "film.mp4"
        info = film.assemble(PLAN, t, stills, mixed, logo, card, out)
        self.assertEqual((probe(out, "v:0", "width"), probe(out, "v:0", "height")), (1920, 1080))
        v = float(probe(out, "v:0", "duration"))
        a = float(probe(out, "a:0", "duration"))
        self.assertAlmostEqual(v, a, delta=0.1)
        self.assertAlmostEqual(v, info["duration"], delta=0.15)

    def test_video_end_card_is_appended_whole_with_its_own_sound(self):
        """The approved END is a 3 s video with its own sound (earnalism-video): it is appended
        unchanged in length, its audio follows the film's, and nothing of the score bleeds in."""
        t, stills, logo = self._assemble_inputs()
        mixed = self.d / "mixed.wav"
        m.ff("-f", "lavfi", "-i", f"anullsrc=r=48000:cl=mono:d={t[-1]['end']}", str(mixed))  # silent bed
        end = self.d / "END.mp4"
        m.ff("-f", "lavfi", "-i", "color=c=navy:s=320x180:r=30:d=2", "-f", "lavfi",
             "-i", "sine=frequency=1000:sample_rate=48000:duration=2", "-shortest",
             "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(end))
        out = self.d / "film-end.mp4"
        info = film.assemble(PLAN, t, stills, mixed, logo, end, out, size=(320, 180))
        self.assertAlmostEqual(info["duration"], t[-1]["end"] + 2.0, delta=0.1)
        self.assertAlmostEqual(float(probe(out, "v:0", "duration")), info["duration"], delta=0.15)
        self.assertAlmostEqual(float(probe(out, "a:0", "duration")), info["duration"], delta=0.15)
        tail, body = self.d / "tail.wav", self.d / "body.wav"
        m.ff("-ss", f"{t[-1]['end'] + 0.5:.3f}", "-t", "1", "-i", str(out), "-ac", "1", str(tail))
        m.ff("-ss", "0.5", "-t", "1", "-i", str(out), "-ac", "1", str(body))
        self.assertGreater(m.rms_db(m.samples(tail)), -30)   # the END's own sound
        self.assertLess(m.rms_db(m.samples(body)), -60)      # the silent bed stays silent

    def test_encoded_film_keeps_the_true_peak_gate(self):
        """বিচারক film-01: a -1.5 dBTP mix came out of the AAC encode at -0.9 dBTP and failed QC.
        The encoded film is measured and, if over -1 dBTP, its body audio is lowered to fit."""
        t, stills, logo = self._assemble_inputs()
        hot = self.d / "hot.wav"
        m.ff("-f", "lavfi", "-i", f"aevalsrc=0.97*sin(2*PI*997*t)|0.97*sin(2*PI*997*t):s=48000:d={t[-1]['end']}",
             str(hot))  # stereo, about -0.3 dBTP before encoding
        out = self.d / "film-hot.mp4"
        film.assemble(PLAN, t, stills, hot, logo, logo, out, size=(320, 180))
        self.assertLessEqual(mix.measure(out)["true_peak"], -1.0)

    def test_peaky_mix_keeps_loudness_with_a_true_peak_limiter_not_a_gain_cut(self):
        """A quiet bed with a few full-scale clicks (peaky narration) used to force a broadband
        gain cut that cost more than 0.5 LU; the body limiter must trim only the peaks."""
        t, stills, logo = self._assemble_inputs()
        dur = t[-1]["end"]
        peaky = self.d / "peaky.wav"
        click = "if(lt(mod(t,0.5),0.0005),0.95,0)"
        m.ff("-f", "lavfi", "-i", f"aevalsrc='0.16*sin(2*PI*220*t)+{click}|0.16*sin(2*PI*220*t)+{click}'"
             f":s=48000:d={dur}", str(peaky))
        before = mix.measure(peaky)
        self.assertGreater(before["true_peak"], film.TP_MAX)
        out = self.d / "film-peaky.mp4"
        info = film.assemble(PLAN, t, stills, peaky, logo, logo, out, size=(320, 180))
        after = mix.measure(out)
        self.assertLessEqual(after["true_peak"], film.TP_MAX)
        self.assertAlmostEqual(after["lufs"], before["lufs"], delta=0.5)
        self.assertEqual(info["body_gain_db"], 0)
        self.assertFalse(info["body_gain_fallback"])
        self.assertLess(info["body_ceiling_db"], 0)

    def test_logo_lockup_matches_the_approved_landscape_placement(self):
        """earnalism-video EDITORIAL_PRESENTATION: landscape lockup at x1510/y48, about 362 px
        of the 2400x720 lockup on 1920x1080 (the first film used 9 %, 173 px: barely legible)."""
        self.assertAlmostEqual(film.LOGO_WIDTH_FRAC * 1920, 362, delta=10)
        self.assertAlmostEqual(film.LOGO_MARGIN_FRAC * 1920, 48, delta=2)

    def test_scene_is_lightened_softly_behind_the_logo(self):
        """Owner 2026-11-24: lighten the area behind the logo. earnalism-video forbids a solid,
        feathered or translucent rectangular backing, so the scene gets a soft oval glow that
        fades to nothing: bright at the lockup, untouched away from it, no hard edge."""
        t = film.narration_track(UNITS, self.wavs, self.d / "n.wav")
        stills = self.d / "dark"
        stills.mkdir()
        for name in ("s1", "s2"):
            Image.new("RGB", (640, 360), (10, 10, 12)).save(stills / f"{name}.png")
        clear = self.d / "clear.png"
        Image.new("RGBA", (240, 72), (0, 0, 0, 0)).save(clear)  # invisible lockup: only the glow shows
        out = self.d / "glow.mp4"
        W, H = 640, 360
        film.assemble(PLAN, t, stills, self.d / "n.wav", clear, clear, out, size=(W, H))
        frame = self.d / "glow.png"
        m.ff("-ss", "1", "-i", str(out), "-frames:v", "1", str(frame))
        img = Image.open(frame).convert("L")
        lw = int(W * film.LOGO_WIDTH_FRAC)
        mg = int(W * film.LOGO_MARGIN_FRAC)
        cx, cy = W - mg - lw // 2, mg + int(lw * 0.3) // 2
        self.assertGreater(img.getpixel((cx, cy)), 70)                # lightened behind the logo
        self.assertLess(img.getpixel((20, H - 20)), 25)               # far corner untouched
        row = [img.getpixel((x, cy)) for x in range(cx - lw, cx + 1)]
        self.assertLess(max(abs(a - b) for a, b in zip(row, row[1:])), 12)  # no hard edge

    def test_assemble_with_a_video_end_card_plays_its_picture_and_sound(self):
        import subprocess
        t = film.narration_track(UNITS, self.wavs, self.d / "n.wav")
        mixed = self.d / "mixed.wav"
        m.sine_wav(mixed, t[-1]["end"] + 0.5, freq=330)
        stills = self.d / "stills"
        stills.mkdir()
        for name in ("s1", "s2"):
            Image.new("RGB", (320, 180), "red").save(stills / f"{name}.png")
        logo = self.d / "logo.png"
        Image.new("RGBA", (64, 64), (255, 255, 255, 255)).save(logo)
        card = self.d / "outro.mp4"  # a 3 s green video with a 880 Hz tone, like the approved outro
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=green:s=640x360:d=3:r=25",
                        "-f", "lavfi", "-i", "sine=frequency=880:duration=3", "-shortest",
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(card)], check=True)
        out = self.d / "film.mp4"
        info = film.assemble(PLAN, t, stills, mixed, logo, card, out)
        v = float(probe(out, "v:0", "duration"))
        a = float(probe(out, "a:0", "duration"))
        self.assertAlmostEqual(v, a, delta=0.1)
        self.assertAlmostEqual(v, info["duration"], delta=0.15)
        # the last second shows the outro's picture and carries its sound, not silence
        frame = subprocess.run(["ffmpeg", "-v", "error", "-sseof", "-1", "-i", str(out), "-frames:v", "1",
                                "-vf", "scale=1:1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                               capture_output=True, check=True).stdout
        self.assertGreater(frame[1], 100)  # green
        vol = subprocess.run(["ffmpeg", "-sseof", "-1.5", "-i", str(out), "-af", "volumedetect", "-f", "null", "-"],
                             capture_output=True, text=True).stderr
        mean = float(vol.split("mean_volume:")[1].split("dB")[0])
        self.assertGreater(mean, -40)

    def _assemble_inputs(self):
        t = film.narration_track(UNITS, self.wavs, self.d / "n.wav")
        stills = self.d / "stills"
        stills.mkdir(exist_ok=True)
        for name in ("s1", "s2"):
            Image.new("RGB", (64, 36), "red").save(stills / f"{name}.png")
        logo = self.d / "logo.png"
        Image.new("RGBA", (16, 16), (255, 255, 255, 255)).save(logo)
        return t, stills, logo

    def _call(self, plan, timing, **kw):
        _, stills, logo = self._assemble_inputs()
        return film.assemble(plan, timing, stills, self.d / "n.wav", logo, logo,
                             self.d / "f.mp4", size=(320, 180), **kw)

    def test_assemble_omitted_unit_refuses(self):
        t, _, _ = self._assemble_inputs()
        with self.assertRaises(ValueError):
            self._call(PLAN, t[:-1])
        with self.assertRaises(ValueError):
            self._call(PLAN, [t[0], t[2]])

    def test_assemble_duplicate_timing_key_refuses(self):
        t, _, _ = self._assemble_inputs()
        with self.assertRaises(ValueError):
            self._call(PLAN, t + [dict(t[0])])

    def test_assemble_series_plan_needs_film_selection(self):
        t, _, _ = self._assemble_inputs()
        series = {"series": "x", "films": PLAN["films"] + PLAN["films"]}
        with self.assertRaises(ValueError):
            self._call(series, t)
        info = self._call(series, t, film=0)
        self.assertEqual(info["scenes"], 2)
        with self.assertRaises(ValueError):
            self._call(series, t, film=5)

    def test_grouped_storyteller_units_time_and_subtitle(self):
        """Grouped units keep stable keys; timing, subtitles and the plan check follow them."""
        from eav.voice import EXPRESSIVE, voice_units
        units = [u for sc in PLAN["films"][0]["scenes"]
                 for u in voice_units(sc, {"description": "d"}, None, "en", EXPRESSIVE)]
        self.assertEqual([u["unit_key"] for u in units], ["s1-001", "s2-001"])
        self.assertEqual(units[0]["text"], "One. Two.")
        t = film.narration_track(units, self.wavs, self.d / "n.wav")
        self.assertEqual(len(film.subtitles(t, units).strip().split("\n\n")), 2)
        film._check_timing(PLAN["films"][0]["scenes"], t, "en", EXPRESSIVE)
        with self.assertRaises(ValueError):  # the default style expects s1-002 too
            film._check_timing(PLAN["films"][0]["scenes"], t, "en")
        stills = self.d / "stills"
        stills.mkdir()
        for name in ("s1", "s2"):
            Image.new("RGB", (320, 180), "red").save(stills / f"{name}.png")
        logo, card = self.d / "logo.png", self.d / "card.png"
        Image.new("RGBA", (64, 64), (255, 255, 255, 255)).save(logo)
        Image.new("RGB", (320, 180), "black").save(card)
        info = film.assemble(PLAN, t, stills, self.d / "n.wav", logo, card, self.d / "f.mp4",
                             size=(320, 180), style=EXPRESSIVE)
        self.assertEqual(info["scenes"], 2)

    def test_assemble_missing_still_refuses(self):
        t = film.narration_track(UNITS, self.wavs, self.d / "n.wav")
        (self.d / "stills").mkdir()
        with self.assertRaises(ValueError):
            film.assemble(PLAN, t, self.d / "stills", self.d / "n.wav",
                          self.d / "l.png", self.d / "c.png", self.d / "f.mp4")


BN_LONG = ("যৌবনের শেষে শুভ্র শরৎকালের ন্যায় একটি গভীর প্রশান্ত প্রগাঢ় সুন্দর বয়স আসে যখন জীবনের ফল ফলিবার এবং শস্য "
           "পাকিবার সময়। তখন আর উদ্দাম যৌবনের বসন্তচঞ্চলতা শোভা পায় না। আমাদের আয়ত্তের অতীত কুহকিনী দুরাশার "
           "কল্পনালোক হইতে সমস্ত উদ্‌ভ্রান্ত বাসনাকে প্রত্যাহরণ করিয়া আপন ক্ষুদ্র ক্ষমতার গৃহপ্রাচীরমধ্যে "
           "প্রতিষ্ঠিত করিয়াছি; তখন যৌবন-লাবণ্য অল্পে অল্পে বিশীর্ণ হইয়া আসিতে থাকে।")
BN_SHORT = "প্রথম পরিচ্ছেদ।"
BN_CAP_UNITS = [{"unit_key": "c-001", "text": BN_SHORT}, {"unit_key": "c-002", "text": BN_LONG},
                {"unit_key": "c-003", "text": "অনেক অবস্থান্তরের পর অবশেষে ক্ষীরোদা আশ্রয় পাইল।"}]
BN_CAP_TIMING = [{"unit_key": "c-001", "start": 0.0, "end": 2.2},
                 {"unit_key": "c-002", "start": 2.6, "end": 2.6 + len(BN_LONG) / 11.0},
                 {"unit_key": "c-003", "start": 2.6 + len(BN_LONG) / 11.0 + 0.6,
                  "end": 2.6 + len(BN_LONG) / 11.0 + 0.6 + 5.0}]
MARKS = ("M",)


def format_tags(path) -> dict:
    """The container's metadata tags, read back with ffprobe (keys lower-cased)."""
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format_tags", "-of", "json", str(path)],
                       check=True, capture_output=True, text=True)
    return {k.lower(): v for k, v in (json.loads(r.stdout).get("format", {}).get("tags") or {}).items()}


def vtt_cues(text):
    """[(start_s, end_s, [lines])] from a WebVTT string."""
    import re
    assert text.startswith("WEBVTT\n\n")
    out = []
    for block in text.split("\n\n")[1:]:
        if not block.strip():
            continue
        lines = block.strip("\n").split("\n")
        if lines[0].isdigit():          # a cue identifier (srt_to_vtt keeps the SRT index)
            lines = lines[1:]
        mt = re.fullmatch(r"(\d\d):(\d\d):(\d\d)\.(\d{3}) --> (\d\d):(\d\d):(\d\d)\.(\d{3})", lines[0])
        assert mt, lines[0]
        g = list(map(int, mt.groups()))
        out.append((g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000, g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000,
                    lines[1:]))
    return out


def lavfi_clip(path, seconds, size="320x180", color="0", fps=24):
    m.ff("-f", "lavfi", "-i", f"testsrc2=s={size}:r={fps}:d={seconds}", "-vf", f"hue=h={int(color) * 90}",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", str(fps), str(path))


def frame_count(path):
    return int(subprocess.run(
        ["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries",
         "stream=nb_read_frames", "-of", "csv=p=0", str(path)], check=True, capture_output=True,
        text=True).stdout.strip())


class ShotFilmTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    # ---------------------------------------------------------------- assemble_shots
    def _clips(self, n=3, seconds=1):
        out = []
        for i in range(n):
            p = self.d / f"c{i}.mp4"
            lavfi_clip(p, seconds, color=str(i))
            out.append(p)
        return out

    def test_assemble_shots_frame_exact_lengths(self):
        clips = self._clips()
        audio = self.d / "a.wav"
        m.sine_wav(audio, 3.0)
        out = self.d / "f.mp4"
        info = film.assemble_shots(clips, [1.0, 1.0, 1.0], [0.5, 0.0], audio, out)
        # 72 frames, minus a 12-frame dissolve and a 1-frame (hard cut) xfade
        self.assertEqual(info["frames"], 72 - 12 - 1)
        self.assertEqual(frame_count(out), 59)
        self.assertEqual(probe(out, "v:0", "r_frame_rate"), "24/1")
        self.assertAlmostEqual(float(probe(out, "a:0", "duration")), 59 / 24, delta=0.06)

    def test_assemble_shots_staged_join_matches_the_unstaged_frames(self):
        clips = self._clips(5)
        audio = self.d / "a.wav"
        m.sine_wav(audio, 5.0)
        lens, trans = [1.0] * 5, [0.5, 0.0, 0.25, 0.0]
        plain = film.assemble_shots(clips, lens, trans, audio, self.d / "plain.mp4")
        old, film.STAGE_INPUTS = film.STAGE_INPUTS, 2     # segments of 2, 2 and 1 clips
        try:
            staged = film.assemble_shots(clips, lens, trans, audio, self.d / "staged.mp4")
        finally:
            film.STAGE_INPUTS = old
        self.assertEqual(staged["frames"], plain["frames"])
        self.assertEqual(frame_count(self.d / "staged.mp4"), frame_count(self.d / "plain.mp4"))

    def test_assemble_shots_refuses_inconsistent_inputs(self):
        clips, audio = self._clips(), self.d / "a.wav"
        m.sine_wav(audio, 3.0)
        with self.assertRaises(ValueError):   # one transition too few
            film.assemble_shots(clips, [1.0, 1.0, 1.0], [0.5], audio, self.d / "f.mp4")
        with self.assertRaises(ValueError):   # a dissolve longer than the shot it eats
            film.assemble_shots(clips, [1.0, 1.0, 1.0], [0.9, 0.9], audio, self.d / "f.mp4")
        with self.assertRaises(ValueError):   # a clip with fewer frames than its length
            film.assemble_shots(clips, [2.0, 1.0, 1.0], [0.5, 0.0], audio, self.d / "f.mp4")

    def test_edit_lengths_put_every_cut_on_its_frame(self):
        lens, trans = film.edit_lengths([2.0, 1.5, 3.0], [0.8, 0.0], 24)
        frames = [round(x * 24) for x in lens]
        ov = [max(1, round(x * 24)) for x in trans]
        self.assertEqual(sum(frames) - sum(ov), round(6.5 * 24))   # the film is as long as the narration
        self.assertEqual(ov[1], 1)                                  # a hard cut is a 1-frame xfade
        # the centre of the dissolve is the planned boundary (frame 48)
        first_out = frames[0] - ov[0]

        self.assertAlmostEqual((first_out + ov[0] / 2) / 24, 2.0, delta=1 / 24)

    def test_assemble_shots_cards_logo_end_and_caption_track(self):
        clips, audio = self._clips(2), self.d / "a.wav"
        m.sine_wav(audio, 2.0)
        logo, endc = self.d / "logo.png", self.d / "end.png"
        Image.new("RGBA", (64, 64), (255, 255, 255, 255)).save(logo)
        Image.new("RGB", (320, 180), "black").save(endc)
        title, credits = self.d / "t.png", self.d / "cr.png"
        Image.new("RGB", (640, 360), "navy").save(title)
        Image.new("RGB", (640, 360), "green").save(credits)
        vtt = self.d / "c.vtt"
        vtt.write_text("WEBVTT\n\n00:00:02.000 --> 00:00:03.500\nhello\n\n", encoding="utf-8")
        out = self.d / "f.mp4"
        info = film.assemble_shots(clips, [1.0, 1.0], [0.0], audio, out, logo=logo, end_card=endc,
                                   title_card=title, credits_card=credits, title_s=1.0, credits_s=1.0,
                                   captions_vtt=vtt)
        self.assertEqual(info["frames"], 47)
        self.assertEqual(format_tags(out)["comment"], "Illustrations and narration are AI-generated (Earnalism).")
        self.assertEqual(format_tags(out)["description"], "Illustrations and narration are AI-generated (Earnalism).")
        self.assertAlmostEqual(info["duration"], 1.0 + 47 / 24 + 1.0 + 3.0, delta=0.05)
        self.assertEqual((probe(out, "v:0", "width"), probe(out, "v:0", "height")), (320, 180))
        self.assertAlmostEqual(float(probe(out, "v:0", "duration")), info["duration"], delta=0.1)
        self.assertEqual(probe(out, "s:0", "codec_name"), "mov_text")

    def test_card_fades_advance_every_frame_through_the_hitch_detector(self):
        """I1/F12: the skill's own title and credits cards (the dark Maison canvas) fade evenly in and out, so qc's
        hitch gate passes on them; before, the 8-bit fade (and qc's fast-path scaler) stepped every other frame."""
        from eav import qc
        card = film.cards("বিচারক", "রবীন্দ্রনাথ ঠাকুর", self.d / "cards")
        clips, audio = self._clips(1, 3), self.d / "a.wav"
        m.sine_wav(audio, 3.0)
        out = self.d / "cards.mp4"
        film.assemble_shots(clips, [3.0], [], audio, out, title_card=Path(card["cards"]["title"]),
                            credits_card=Path(card["cards"]["credits"]), title_s=4.0, credits_s=5.0, fade_out_s=1.0)
        self.assertEqual(qc.frame_hitches(out), [])
        import numpy as np
        luma, _ = qc._luma_series(out)
        ramp = np.diff(luma[:12])                        # the title fade-in: every frame moves up
        self.assertTrue((ramp > 0.3).all(), ramp)

    def test_assemble_shots_fades_out_at_the_end_of_the_picture(self):
        clips, audio = self._clips(2, 2), self.d / "a.wav"
        m.sine_wav(audio, 4.0, amp=0.5)
        out = self.d / "f.mp4"
        film.assemble_shots(clips, [2.0, 2.0], [0.0], audio, out, fade_out_s=1.0)
        last, mid = self.d / "last.wav", self.d / "mid.wav"
        m.ff("-ss", "3.8", "-t", "0.2", "-i", str(out), "-ac", "1", str(last))
        m.ff("-ss", "1.0", "-t", "0.2", "-i", str(out), "-ac", "1", str(mid))
        self.assertLess(m.rms_db(m.samples(last)), m.rms_db(m.samples(mid)) - 15)
        self.assertGreater(m.rms_db(m.samples(last)), -90)   # a fade, never digital silence at the join

    def test_no_digital_silence_under_cards_and_end(self):
        """The title stretch, the credits stretch and a silent END carry room tone, never exact zero samples."""
        import numpy as np
        clips, audio = self._clips(2), self.d / "a.wav"
        m.sine_wav(audio, 2.0)
        endc, title, credits = self.d / "end.png", self.d / "t.png", self.d / "cr.png"
        for p_, c in ((endc, "black"), (title, "navy"), (credits, "green")):
            Image.new("RGB", (320, 180), c).save(p_)
        out = self.d / "f.mp4"
        info = film.assemble_shots(clips, [1.0, 1.0], [0.0], audio, out, end_card=endc, title_card=title,
                                   credits_card=credits, title_s=1.0, credits_s=1.0, fade_out_s=0.5)
        x = m.samples(out)
        self.assertAlmostEqual(len(x) / 48000, info["duration"], delta=0.1)
        zero = np.concatenate(([0], (x == 0).astype(np.int8), [0]))
        edges = np.flatnonzero(np.diff(zero))
        longest = max(((b - a) for a, b in zip(edges[::2], edges[1::2])), default=0)
        self.assertLess(longest / 48000, 0.05)
        self.assertLess(m.rms_db(x[:int(0.8 * 48000)]), -55)     # quiet, not silent: -62...-68 dBFS tone
        self.assertGreater(m.rms_db(x[:int(0.8 * 48000)]), -80)

    def test_burned_captions_change_the_picture_not_the_length(self):
        clips, audio = self._clips(1, 2), self.d / "a.wav"
        m.sine_wav(audio, 2.0)
        vtt = self.d / "c.vtt"
        vtt.write_text("WEBVTT\n\n00:00:00.000 --> 00:00:02.000\n" + BN_SHORT + "\n\n", encoding="utf-8")
        plain, burned = self.d / "p.mp4", self.d / "b.mp4"
        film.assemble_shots(clips, [2.0], [], audio, plain, fade_out_s=0)
        film.assemble_shots(clips, [2.0], [], audio, burned, captions_vtt=vtt, burn=True, fade_out_s=0)
        self.assertEqual(frame_count(plain), frame_count(burned))
        with self.assertRaises(Exception):
            probe(burned, "s:0", "codec_name")   # burned-in: no soft track
        a, b = self.d / "a.png", self.d / "b.png"
        m.ff("-i", str(plain), "-vf", "select=eq(n\\,10)", "-frames:v", "1", str(a))
        m.ff("-i", str(burned), "-vf", "select=eq(n\\,10)", "-frames:v", "1", str(b))
        import numpy as np
        self.assertGreater(float(np.abs(np.asarray(Image.open(a)).astype(int)
                                        - np.asarray(Image.open(b)).astype(int)).mean()), 0.05)

    # ---------------------------------------------------------------- burned caption look and position
    def test_caption_position_follows_the_shots_that_ask_for_top(self):
        spans = [(48.715, 52.859)]
        self.assertEqual(film.caption_position(49.065, 50.46, spans), "top")
        self.assertEqual(film.caption_position(47.0, 49.0, spans), "top")       # on screen into the shot: top
        self.assertEqual(film.caption_position(45.74, 48.364, spans), "bottom")
        self.assertEqual(film.caption_position(53.209, 56.592, spans), "bottom")
        self.assertEqual(film.caption_position(1.0, 2.0), "bottom")

    def test_top_captions_sit_at_the_top_and_clear_the_logo(self):
        px = round(1080 * 0.045)
        bottom = film.caption_baselines(["a", "b"], (1920, 1080), px, "bottom", 600)
        self.assertEqual(bottom[-1], 1080 - round(1080 * film.CAP_EDGE_FRAC))       # the house placement
        top = film.caption_baselines(["a"], (1920, 1080), px, "top", 700)
        self.assertLess(top[0], 1080 * 0.2)
        lw, mg = int(1920 * film.LOGO_WIDTH_FRAC), int(1920 * film.LOGO_MARGIN_FRAC)
        self.assertLessEqual(960 + 700 / 2, 1920 - mg - lw)                        # beside the logo, not under it
        wide = film.caption_baselines(["a"], (1920, 1080), px, "top", 1500)        # too wide: under the logo
        self.assertGreater(wide[0] - px, mg + int(lw * film.LOGO_ASPECT))
        with self.assertRaises(ValueError):
            film.caption_baselines(["a"], (1920, 1080), px, "middle")

    def test_burned_caption_holds_4_5_to_1_on_white_and_pale_pictures(self):
        import numpy as np
        import cv2
        if not film._shaping_available():
            self.skipTest("Pillow without raqm")
        fonts, px = film._caption_fonts(film._default_fonts_dir(), 1080)

        def lum(rgb):
            c = rgb.astype(np.float64) / 255
            c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
            return 0.2126 * c[..., 0] + 0.7152 * c[..., 1] + 0.0722 * c[..., 2]
        for pos, lines in (("top", ["কি লজ্জা প্রকাশিত হইয়া পড়িবে,"]),
                           ("bottom", ["তাহাদের সেই গলির ধারের ছোটখাট ঘরকন্নাটির", "উপর যখন সকালবেলাকার চিরপরিচিত শান্তিময়"])):
            cap = film.caption_image(lines, (1920, 1080), fonts, px, pos)
            a = np.asarray(cap)
            for bg in ((255, 255, 255), (250, 236, 200), (0, 0, 0)):
                out = np.asarray(Image.alpha_composite(Image.new("RGBA", (1920, 1080), bg + (255,)), cap).convert("RGB"))
                ink = (np.abs(out.astype(int) - np.array(film.CARD_INK)).max(axis=2) < 12) & (a[..., 3] == 255)
                near = cv2.dilate(ink.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
                ring = cv2.dilate(ink.astype(np.uint8), np.ones((25, 25), np.uint8)).astype(bool) & ~near
                ratio = (lum(out)[ink].mean() + 0.05) / (lum(out)[ring].mean() + 0.05)
                self.assertGreaterEqual(ratio, 4.5, f"{pos} on {bg}: {ratio:.2f}:1")
            ys = np.nonzero(a[..., 3])[0]
            self.assertTrue(ys.max() < 1080 * 0.25 if pos == "top" else ys.min() > 1080 * 0.7)
            self.assertLess(float(a[..., 3].mean()) / 255, 0.06)    # a band behind the lines, not a box over the frame

    # ---------------------------------------------------------------- captions
    def _cues(self, **kw):
        timing = kw.pop("timing", BN_CAP_TIMING)
        units = kw.pop("units", BN_CAP_UNITS)
        return vtt_cues(film.captions(timing, units, "bn", **kw))

    def test_caption_cue_limits(self):
        cues = self._cues()
        self.assertGreaterEqual(len(cues), 4)
        prev_end = 0.0
        for s, e, lines in cues:
            self.assertLessEqual(len(lines), 2)
            for ln in lines:
                self.assertLessEqual(len(ln), 42, ln)
            self.assertGreaterEqual(e - s, 1.0 - 1e-9)
            self.assertLessEqual(e - s, 7.0 + 1e-9)
            self.assertLessEqual(film._visible_len(" ".join(lines)) / (e - s), 15.0 + 1e-9, lines)
            self.assertGreaterEqual(s, prev_end - 1e-9)   # never overlapping
            prev_end = e

    def test_caption_cues_reproduce_the_source_text_exactly(self):
        cues = self._cues()
        got = "".join("".join(lines) for _, _, lines in cues)
        want = "".join(u["text"] for u in BN_CAP_UNITS)
        strip = lambda s: "".join(s.split())
        self.assertEqual(strip(got), strip(want))   # only whitespace at the splits differs; ZWNJ kept
        self.assertIn("‌", got)

    def test_caption_wrap_keeps_bengali_graphemes(self):
        import unicodedata
        for _, _, lines in self._cues():
            for ln in lines:
                self.assertNotEqual(ln[-1], "্", ln)                       # never ends with a hasanta
                self.assertNotIn(ln[-1], "‌‍")
                self.assertFalse(unicodedata.category(ln[0]).startswith("M"), ln)   # no dependent vowel sign first
                self.assertNotIn(ln[0], "‌‍")

    def test_caption_split_only_at_spaces_or_punctuation(self):
        text = BN_LONG
        # a hard-to-wrap run: one unbreakable 50-character word is refused, never cut inside a cluster
        word = "ক্ষ" * 25
        with self.assertRaises(ValueError):
            film.captions([{"unit_key": "u", "start": 0, "end": 9}], [{"unit_key": "u", "text": word}], "bn")
        self.assertIn(text.split()[0], film.captions(BN_CAP_TIMING, BN_CAP_UNITS, "bn"))
        # a hyphenated compound may split after its hyphen, and nowhere else inside the word
        comp = "যৌবন-লাবণ্য" * 4
        lines = vtt_cues(film.captions([{"unit_key": "u", "start": 0, "end": 6.5}],
                                       [{"unit_key": "u", "text": comp}], "bn"))
        self.assertEqual("".join("".join(c[2]) for c in lines), comp)

    def test_caption_too_fast_narration_is_refused_not_squeezed(self):
        fast = [{"unit_key": "c-001", "start": 0.0, "end": 1.0}, {"unit_key": "c-002", "start": 1.5, "end": 4.0}]
        units = [{"unit_key": "c-001", "text": BN_LONG[:120]}, {"unit_key": "c-002", "text": "পরে।"}]
        with self.assertRaises(ValueError):
            film.captions(fast, units, "bn")

    def test_caption_short_unit_is_held_to_one_second_in_the_pause(self):
        tm = [{"unit_key": "a", "start": 0.0, "end": 0.4}, {"unit_key": "b", "start": 2.0, "end": 4.0}]
        un = [{"unit_key": "a", "text": "Yes."}, {"unit_key": "b", "text": "Then she left."}]
        cues = vtt_cues(film.captions(tm, un, "en"))
        self.assertAlmostEqual(cues[0][1] - cues[0][0], 1.0, places=2)
        self.assertLessEqual(cues[0][1], 2.0)

    def test_caption_offset_shifts_the_film_timeline(self):
        a = vtt_cues(film.captions(BN_CAP_TIMING, BN_CAP_UNITS, "bn"))
        b = vtt_cues(film.captions(BN_CAP_TIMING, BN_CAP_UNITS, "bn", offset=4.0))
        self.assertAlmostEqual(b[0][0] - a[0][0], 4.0, places=3)

    def test_caption_unknown_unit_refuses(self):
        with self.assertRaises(ValueError):
            film.captions([{"unit_key": "zzz", "start": 0, "end": 2}], BN_CAP_UNITS, "bn")

    # ---------------------------------------------------------------- render_shot
    def _image(self, name="still.png"):
        p = self.d / name
        Image.new("RGB", (64, 36), "teal").save(p)
        return p

    def _fake_render(self, calls):
        def render(image, depth, out, seconds, **kw):
            calls.append({"image": image, "depth": depth, "seconds": seconds, **kw})
            m.ff("-f", "lavfi", "-i", "color=c=black:s=64x36:r=24:d=0.5", "-c:v", "libx264", str(out))
            return {"frames": int(round(seconds * kw.get("fps", 24))), "base_overscan": 1.03}
        return render

    def test_render_shot_cache_hit_skips_render(self):
        from unittest import mock
        calls = []
        shot = {"n": 1, "scene_id": "s1", "motion": "glide", "seconds": 2.0,
                "camera": {"move": "push", "zoom": 0.1, "pan_x": 0.0, "ease": "both"}}
        assets = {"image": self._image(), "depth": self._image("depth.png")}
        cache = self.d / "cache"
        with mock.patch("eav.glide.render", side_effect=self._fake_render(calls)):
            first = film.render_shot(shot, assets, cache)
            second = film.render_shot(dict(shot), assets, cache)
            self.assertEqual(first, second)
            self.assertEqual(len(calls), 1)
            self.assertEqual(calls[0]["zoom"], 0.1)
            self.assertEqual(calls[0]["seconds"], 2.0)
            Image.new("RGB", (64, 36), "red").save(assets["image"])      # an input changed: re-render
            third = film.render_shot(shot, assets, cache)
            self.assertNotEqual(third, first)
            self.assertEqual(len(calls), 2)
            film.render_shot({**shot, "seconds": 2.5}, assets, cache)    # the shot changed: re-render
            self.assertEqual(len(calls), 3)

    def test_render_shot_pull_back_must_keep_the_frame_filled(self):
        from unittest import mock
        calls = []
        shot = {"n": 8, "scene_id": "s1", "motion": "glide", "seconds": 2.0,
                "camera": {"move": "pull", "zoom": -0.12, "pan_x": 0.0, "ease": "out", "zoom0": 1.16}}
        assets = {"image": self._image(), "depth": self._image("depth.png")}
        with mock.patch("eav.glide.render", side_effect=self._fake_render(calls)):
            with self.assertRaises(ValueError):    # 1.16 * (1 - 0.12 * 1.2) = 0.993 < 1: an edge band
                film.render_shot(shot, assets, self.d / "cache")
            self.assertEqual(calls, [])
            shot["camera"]["zoom0"] = 1.2
            film.render_shot(shot, assets, self.d / "cache")
            self.assertEqual(calls[0]["zoom0"], 1.2)
            shot["camera"].pop("zoom0")            # no zoom0 at all: 1.0 * 0.856 < 1
            with self.assertRaises(ValueError):
                film.render_shot(shot, assets, self.d / "cache")

    def test_render_shot_static_and_wan_make_exact_frames(self):
        still = self._image()
        static = film.render_shot({"n": 1, "scene_id": "s", "motion": "static", "seconds": 1.5,
                                   "camera": {"move": "none", "zoom": 0.0, "pan_x": 0.0, "ease": "none"}},
                                  {"image": still}, self.d / "cache")
        self.assertEqual(frame_count(static), 36)
        a, b = self.d / "w1.mp4", self.d / "w2.mp4"
        lavfi_clip(a, 1, size="1280x704")
        lavfi_clip(b, 1, size="1280x704")
        wan = film.render_shot({"n": 2, "scene_id": "s", "motion": "wan", "wan_res": "1280x704", "seconds": 1.75,
                                "camera": {"move": "none", "zoom": 0.0, "pan_x": 0.0, "ease": "none"}},
                               {"clips": [a, b]}, self.d / "cache")
        self.assertEqual(frame_count(wan), 42)
        self.assertEqual((probe(wan, "v:0", "width"), probe(wan, "v:0", "height")), (1920, 1080))
        with self.assertRaisesRegex(ValueError, "continuation"):   # I3: a chain shorter than the shot never freezes
            film.render_shot({"n": 3, "scene_id": "s", "motion": "wan", "wan_res": "1280x704", "seconds": 1.5,
                              "camera": {"move": "none", "zoom": 0.0, "pan_x": 0.0, "ease": "none"}},
                             {"clips": [a]}, self.d / "cache")
        with self.assertRaises(ValueError):   # a wan shot with no clip never falls back to a still
            film.render_shot({"n": 2, "scene_id": "s", "motion": "wan", "seconds": 1.0, "camera": {}},
                             {"clips": []}, self.d / "cache")

    def test_wan_clip_in_skips_the_chain_start_and_still_must_cover_the_shot(self):
        a, b = self.d / "i1.mp4", self.d / "i2.mp4"
        lavfi_clip(a, 1, size="1280x704")
        lavfi_clip(b, 1, size="1280x704")
        shot = {"n": 2, "scene_id": "s", "motion": "wan", "wan_res": "1280x704", "seconds": 1.25,
                "camera": {"move": "none", "zoom": 0.0, "pan_x": 0.0, "ease": "none"}}
        plain = film.render_shot(shot, {"clips": [a, b]}, self.d / "cache")
        late = film.render_shot({**shot, "clip_in": 0.5}, {"clips": [a, b]}, self.d / "cache")
        self.assertEqual(frame_count(late), 30)
        self.assertNotEqual(plain, late)              # the in-point is part of the cache key
        self.assertEqual(film.clip_in_frames({"clip_in": 0.5}), 12)
        self.assertEqual(film.clip_in_frames({}), 0)
        with self.assertRaisesRegex(ValueError, "continuation"):   # 47 frames less 18 skipped cannot cover 30
            film.render_shot({**shot, "clip_in": 0.75}, {"clips": [a, b]}, self.d / "cache")
        with self.assertRaisesRegex(ValueError, "clip_in"):
            film.render_shot({**shot, "clip_in": -1}, {"clips": [a, b]}, self.d / "cache")
        with self.assertRaisesRegex(ValueError, "wan shot only"):
            film.render_shot({"n": 1, "scene_id": "s", "motion": "static", "seconds": 1.0, "clip_in": 0.5,
                              "camera": {"move": "none", "zoom": 0.0, "pan_x": 0.0, "ease": "none"}},
                             {"image": self._image()}, self.d / "cache")

    def test_pumping_clip_is_deflickered_and_a_clean_one_keeps_its_cache_key(self):
        flick, steady = self.d / "flick.mp4", self.d / "steady.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=0x606060:s=128x72:r=24:d=3",
                        "-vf", "eq=brightness='0.18*sin(n*2.3)':eval=frame,format=yuv420p", "-c:v", "libx264", str(flick)], check=True)
        lavfi_clip(steady, 3, size="128x72")
        self.assertTrue(film.clip_pumps(flick))
        self.assertFalse(film.clip_pumps(steady))
        shot = {"n": 1, "scene_id": "s", "motion": "wan", "seconds": 1.0, "camera": {}}
        k_flick = film._shot_key(shot, {"clips": [flick]}, 24)
        real = film.clip_pumps
        try:
            film.clip_pumps = lambda p: False
            k_plain = film._shot_key(shot, {"clips": [flick]}, 24)
        finally:
            film.clip_pumps = real
        self.assertNotEqual(k_flick, k_plain)   # a pumping clip renders again with deflicker
        k_steady = film._shot_key(shot, {"clips": [steady]}, 24)
        film.clip_pumps = lambda p: False
        try:
            self.assertEqual(k_steady, film._shot_key(shot, {"clips": [steady]}, 24))   # a clean clip: the earlier key
        finally:
            film.clip_pumps = real

    def test_clip_with_baked_in_bars_is_cropped_and_keeps_a_distinct_cache_key(self):
        barred, clean = self.d / "barred.mp4", self.d / "clean2.mp4"
        # 1280x704 picture with 40 black rows on top and 50 at the bottom (a Wan take started from a barred still)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=1280x614:r=24:d=1",
                        "-vf", "pad=1280:704:0:40:black,format=yuv420p", "-c:v", "libx264", "-crf", "12", str(barred)],
                       check=True)
        lavfi_clip(clean, 1, size="1280x704")
        top, bottom = film.clip_bands(barred)
        self.assertTrue(38 <= top <= 40 and 49 <= bottom <= 50, (top, bottom))
        self.assertEqual(film.clip_bands(clean), (0, 0))
        shot = {"n": 1, "scene_id": "s", "motion": "wan", "wan_res": "1280x704", "seconds": 0.5, "camera": {}}
        self.assertNotEqual(film._shot_key(shot, {"clips": [barred]}, 24), film._shot_key(shot, {"clips": [clean]}, 24))
        out = film.render_shot(shot, {"clips": [barred]}, self.d / "cache")
        self.assertEqual((probe(out, "v:0", "width"), probe(out, "v:0", "height")), (1920, 1080))
        from eav import qc
        self.assertEqual(qc.black_bars(out), [])   # no bar survives in the rendered shot

    def test_remux_audio_borrows_the_other_renditions_audio_without_re_encoding(self):
        a, b, out = self.d / "a.mp4", self.d / "b.mp4", self.d / "out.mp4"
        for path, f in ((a, 220), (b, 880)):
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=gray:s=128x72:r=24:d=1",
                            "-f", "lavfi", "-i", f"sine=frequency={f}:duration=1", "-c:v", "libx264", "-c:a", "aac",
                            "-shortest", str(path)], check=True)
        film.remux_audio(a, b, out)
        self.assertEqual(probe(out, "v:0", "codec_name"), "h264")
        self.assertEqual(hashlib.sha256(subprocess.run(["ffmpeg", "-v", "error", "-i", str(out), "-map", "0:a", "-c", "copy", "-f", "adts", "-"], capture_output=True).stdout).hexdigest(),
                         hashlib.sha256(subprocess.run(["ffmpeg", "-v", "error", "-i", str(b), "-map", "0:a", "-c", "copy", "-f", "adts", "-"], capture_output=True).stdout).hexdigest())

    def test_still_band_finds_letterbox_rows_and_ignores_side_walls_and_dark_pictures(self):
        import numpy as np
        def save(name, arr):
            Image.fromarray(arr.astype("uint8")).convert("RGB").save(self.d / name)
            return self.d / name
        pic = np.full((768, 1344), 120.0)
        top = pic.copy(); top[:40] = 0
        side = pic.copy(); side[:, -200:] = 0
        dark = np.full((768, 1344), 20.0); dark[::2] = 30   # a dark painted picture: no flat black rows
        self.assertEqual(film.still_band(save("t.png", top)), 40)
        self.assertEqual(film.still_band(save("s.png", side)), 0)
        self.assertEqual(film.still_band(save("d.png", dark)), 0)
        thin = pic.copy(); thin[:8] = 0
        self.assertEqual(film.still_band(save("n.png", thin)), 0)   # under 2% of the height

    def test_trim_still_bands_writes_a_copy_and_cuts_the_depth_map_alike(self):
        import os
        import numpy as np
        pic = np.full((768, 1344), 120.0); pic[:40] = 0; pic[-30:] = 0
        depth = np.tile(np.linspace(0, 255, 768)[:, None], (1, 1344))
        src, dst, dsrc = self.d / "orig.png", self.d / "film.png", self.d / "orig.depth.png"
        Image.fromarray(pic.astype("uint8")).convert("RGB").save(src)
        Image.fromarray(depth.astype("uint8")).save(dsrc)
        before = hashlib.sha256(src.read_bytes()).hexdigest()
        out, dout = self.d / "trim" / "t.png", self.d / "trim" / "t.depth.png"
        self.assertEqual(film.trim_still_bands(src, out, dsrc, dout), {"top": 40, "bottom": 30})
        self.assertEqual(hashlib.sha256(src.read_bytes()).hexdigest(), before)   # the pick is untouched
        self.assertEqual(Image.open(out).size, (1344, 768))
        self.assertEqual(Image.open(dout).size, (1344, 768))
        self.assertEqual(film.still_band(out), 0)
        d = np.asarray(Image.open(dout).convert("L")).astype(float)
        self.assertGreater(d[0].mean(), depth[0].mean() + 10)   # cut from the same rows: the top of the depth map moved down
        self.assertEqual(film.trim_still_bands(out, self.d / "none.png"), {})   # nothing left to trim, nothing written
        self.assertFalse((self.d / "none.png").exists())

    # ---------------------------------------------------------------- picking the Wan clip of a shot
    def test_pick_wan_clips_follows_continuations_and_refuses_ambiguity(self):
        items = [{"key": "s1-6", "shot": 6}, {"key": "s1-6x", "shot": 6, "continue_from": "s1-6"},
                 {"key": "s1-9a", "shot": 9}, {"key": "s1-9b", "shot": 9}, {"key": "s2-6", "shot": 6}]
        self.assertEqual(film.pick_wan_clips(items, "s1", 6), ["s1-6", "s1-6x"])
        with self.assertRaises(ValueError):
            film.pick_wan_clips(items, "s1", 9)                       # two takes: someone must choose
        self.assertEqual(film.pick_wan_clips(items, "s1", 9, {"s1/9": "s1-9b"}), ["s1-9b"])
        with self.assertRaises(ValueError):
            film.pick_wan_clips(items, "s1", 9, {"s1/9": "s1-9z"})    # a pick that is not a take
        with self.assertRaises(ValueError):
            film.pick_wan_clips(items, "s3", 1)

    # ---------------------------------------------------------------- cards
    def test_credits_card_names_the_author_only(self):
        """R9 (owner, 28 Nov 2026): the credits card names the author only: no narration-voice credit and no AI
        notice on screen; the disclosure is written into the file metadata instead."""
        meta = film.cards("বিচারক", "রবীন্দ্রনাথ ঠাকুর", self.d / "cards")
        saved = json.loads((self.d / "cards" / "cards.json").read_text(encoding="utf-8"))
        self.assertEqual(saved, meta)
        self.assertEqual(saved["title_line"], "বিচারক — রবীন্দ্রনাথ ঠাকুর")
        self.assertEqual(saved["author"], "রবীন্দ্রনাথ ঠাকুর")
        self.assertEqual(saved["credits_lines"], ["রবীন্দ্রনাথ ঠাকুর"])
        self.assertNotIn("voice", saved)
        self.assertNotIn("disclosure", saved)
        self.assertEqual(saved["metadata_disclosure"], "Illustrations and narration are AI-generated (Earnalism).")
        import numpy as np
        cr = np.asarray(Image.open(saved["cards"]["credits"]).convert("RGB")).astype(int)
        ink = np.abs(cr - np.array(film.CARD_BG)).sum(axis=2) > 30
        rows = np.where(ink.any(axis=1))[0]
        # one author line and its gold rule, nothing else: no narrator line and no disclosure lines below
        self.assertTrue(rows.size)
        self.assertGreater(rows.min(), 1080 * 0.40)
        self.assertLess(rows.max(), 1080 * 0.60)
        self.assertFalse(ink[int(1080 * 0.62):].any())
        for role in ("latin_display", "latin_text", "bengali_display", "bengali_text"):
            f = saved["fonts"][role]
            self.assertTrue(Path(f["file"]).is_file())
            self.assertEqual(f["sha256"], hashlib.sha256(Path(f["file"]).read_bytes()).hexdigest())
        for name in ("title", "credits"):
            img = Image.open(saved["cards"][name])
            self.assertEqual(img.size, (1920, 1080))
            import numpy as np
            self.assertGreater(len(np.unique(np.asarray(img.convert("L").resize((96, 54))))), 5)  # not blank
        self.assertEqual(saved["engine"], "pillow-raqm")

    def test_cards_shape_bengali_conjuncts(self):
        """With a shaping engine the conjunct ক্ষ is one glyph: the text is narrower than its parts."""
        from PIL import ImageFont
        self.assertTrue(film._shaping_available())
        meta = film.cards("ক্ষ", "রবীন্দ্রনাথ ঠাকুর", self.d / "c2")
        font = ImageFont.truetype(meta["fonts"]["bengali_display"]["file"], 100, layout_engine=ImageFont.Layout.RAQM)
        self.assertLess(font.getlength("ক্ষ"), font.getlength("ক") + font.getlength("্") + font.getlength("ষ") - 1)


class FixRoundOneTests(unittest.TestCase):
    """Review of Task 8: R10 true peak, mix/picture drift, camera fields, SRT, faster-than-15-cps captions."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    # ---- 1. true peak -1.5 for shot films, -1.0 kept for the old assemble
    def test_shot_film_true_peak_gate_is_minus_one_and_a_half(self):
        self.assertEqual(film.SHOT_TP_MAX, -1.5)
        self.assertEqual(film.TP_MAX, -1.0)
        clips = []
        for i in range(2):
            p = self.d / f"c{i}.mp4"
            lavfi_clip(p, 2)
            clips.append(p)
        peaky = self.d / "peaky.wav"
        click = "if(lt(mod(t,0.5),0.0005),0.95,0)"
        m.ff("-f", "lavfi", "-i", f"aevalsrc='0.16*sin(2*PI*220*t)+{click}|0.16*sin(2*PI*220*t)+{click}'"
             ":s=48000:d=4", str(peaky))
        out = self.d / "f.mp4"
        info = film.assemble_shots(clips, [2.0, 2.0], [0.0], peaky, out, fade_out_s=0)
        self.assertLessEqual(mix.measure(out)["true_peak"], -1.5)
        self.assertFalse(info["body_gain_fallback"])

    # ---- 2. scene mixes are held to their frame-aligned scene length
    def test_scene_frames_use_the_same_cumulative_rounding_as_the_picture(self):
        self.assertEqual(film.scene_frames([11.51, 11.51, 11.51], 24), [276, 276, 277])
        self.assertEqual(sum(film.scene_frames([11.51, 11.51, 11.51], 24)), round(34.53 * 24))

    def test_join_scene_mixes_keeps_audio_within_a_frame_of_picture(self):
        secs = [2.0, 2.3, 1.7, 2.1, 2.0]
        mixes = []
        for i, sec in enumerate(secs):
            p = self.d / f"s{i}.wav"
            m.sine_wav(p, sec - 0.1)            # each mix 0.1 s short of its scene
            mixes.append(p)
        frames = film.scene_frames(secs, 24)
        out = self.d / "film.wav"
        film.join_scene_mixes(mixes, frames, out, 24)
        got = m.samples(out).size / 48000
        self.assertAlmostEqual(got, sum(frames) / 24, delta=1 / 24)
        # a long mix is cut, too
        m.sine_wav(mixes[0], secs[0] + 0.14)
        film.join_scene_mixes(mixes, frames, out, 24)
        self.assertAlmostEqual(m.samples(out).size / 48000, sum(frames) / 24, delta=1 / 24)

    def test_shots_must_tile_the_scene(self):
        good = [{"n": 1, "start": 0.0, "end": 5.0}, {"n": 2, "start": 5.0, "end": 9.0}]
        film.check_shot_coverage("s", good, 9.0)
        for bad in ([{"n": 1, "start": 0.2, "end": 9.0}],                                   # starts late
                    [{"n": 1, "start": 0.0, "end": 5.0}, {"n": 2, "start": 5.5, "end": 9.0}],  # gap
                    [{"n": 1, "start": 0.0, "end": 5.5}, {"n": 2, "start": 5.0, "end": 9.0}],  # overlap
                    [{"n": 1, "start": 0.0, "end": 8.0}]):                                 # ends early
            with self.assertRaises(ValueError):
                film.check_shot_coverage("s", bad, 9.0)

    # ---- 3. camera fields reach render_shot; flat glide needs no depth
    def test_flat_glide_renders_without_a_depth_map(self):
        from unittest import mock
        img = self.d / "still.png"
        Image.new("RGB", (64, 36), "teal").save(img)
        calls = []

        def render(image, depth, out, seconds, **kw):
            calls.append((depth, kw))
            m.ff("-f", "lavfi", "-i", "color=c=black:s=64x36:r=24:d=0.5", "-c:v", "libx264", str(out))
            return {"frames": int(round(seconds * 24)), "base_overscan": 1.03}
        shot = {"n": 1, "scene_id": "s", "motion": "glide", "seconds": 1.0,
                "camera": {"move": "push", "zoom": 0.15, "pan_x": 0, "ease": "out", "flat": True}}
        with mock.patch("eav.glide.render", side_effect=render):
            film.render_shot(shot, {"image": img}, self.d / "cache")
        self.assertIsNone(calls[0][0])
        self.assertTrue(calls[0][1]["flat"])

    def test_flat_glide_really_renders(self):
        try:
            import cv2  # noqa: F401
        except ImportError:
            self.skipTest("OpenCV not installed")
        img = self.d / "still.png"
        Image.new("RGB", (192, 108), "teal").save(img)
        shot = {"n": 1, "scene_id": "s", "motion": "glide", "seconds": 0.25,
                "camera": {"move": "push", "zoom": 0.1, "pan_x": 0, "ease": "both", "flat": True}}
        out = film.render_shot(shot, {"image": img}, self.d / "cache")
        self.assertEqual(frame_count(out), 6)

    def test_shot_assets_for_a_flat_glide_need_no_depth_map(self):
        from types import SimpleNamespace
        from eav import cli
        stills = self.d / "stills"
        stills.mkdir()
        Image.new("RGB", (64, 36), "teal").save(stills / "s1-1.png")
        shot = {"n": 1, "motion": "glide", "camera": {"flat": True}}
        got = cli._shot_assets(SimpleNamespace(root=self.d), "film-01", "s1", shot, {}, {}, stills)
        self.assertEqual(set(got), {"image"})
        with self.assertRaises(cli.Stop):   # not flat: a depth map is required
            cli._shot_assets(SimpleNamespace(root=self.d), "film-01", "s1",
                             {"n": 1, "motion": "glide", "camera": {}}, {}, {}, stills)

    # ---- 4. SRT
    def test_captions_srt_matches_the_webvtt_cues(self):
        v = vtt_cues(film.captions(BN_CAP_TIMING, BN_CAP_UNITS, "bn", offset=4.0))
        srt = film.captions(BN_CAP_TIMING, BN_CAP_UNITS, "bn", offset=4.0, fmt="srt")
        self.assertTrue(srt.startswith("1\n00:00:04,000 --> "))
        from eav import film_bundle
        back = vtt_cues(film_bundle.srt_to_vtt(srt))
        self.assertEqual(back, v)
        with self.assertRaises(ValueError):
            film.captions(BN_CAP_TIMING, BN_CAP_UNITS, "bn", fmt="ass")

    # ---- 5. faster than 15 cps: extend, merge, refuse
    FAST = "আমি এখনই সেই পুরাতন ঘরে ফিরিয়া যাইব।"   # 32 visible characters

    def _caps(self, timing, units, **kw):
        return vtt_cues(film.captions(timing, units, "bn", **kw))

    def test_too_fast_unit_next_to_silence_is_extended_within_the_allowance(self):
        tm = [{"unit_key": "a", "start": 5.0, "end": 6.5}, {"unit_key": "b", "start": 12.0, "end": 14.0}]
        un = [{"unit_key": "a", "text": self.FAST}, {"unit_key": "b", "text": "পরে।"}]
        cues = self._caps(tm, un)
        s, e, _ = cues[0]
        self.assertGreaterEqual(s, 5.0 - 0.3 - 1e-9)
        self.assertLessEqual(e, 6.5 + 1.0 + 1e-9)
        self.assertLessEqual(film._visible_len(self.FAST) / (e - s), 15.0 + 1e-9)
        self.assertTrue(s < 5.0 or e > 6.5)     # it really used the allowance

    def test_unit_between_tight_neighbours_merges_with_a_neighbour(self):
        tm = [{"unit_key": "a", "start": 0.0, "end": 2.5}, {"unit_key": "b", "start": 2.5, "end": 4.0},
              {"unit_key": "c", "start": 4.0, "end": 8.0}]
        un = [{"unit_key": "a", "text": "ভোর হইল।"}, {"unit_key": "b", "text": self.FAST},
              {"unit_key": "c", "text": "সে চলিয়া গেল।"}]
        cues = self._caps(tm, un)
        joined = ["".join("".join(c[2]) for c in cues)][0]
        self.assertEqual("".join(joined.split()), "".join("".join(u["text"] for u in un).split()))
        prev = 0.0
        for s, e, lines in cues:
            self.assertGreaterEqual(s, prev - 1e-9)
            self.assertLessEqual(len(lines), 2)
            self.assertTrue(all(len(ln) <= 42 for ln in lines))
            self.assertTrue(1.0 - 1e-9 <= e - s <= 7.0 + 1e-9)
            self.assertLessEqual(film._visible_len(" ".join(lines)) / (e - s), 15.0 + 1e-9)
            prev = e
        self.assertLess(len(cues), 3)           # a merge happened

    def test_a_merge_never_crosses_a_chapter_heading(self):
        tm = [{"unit_key": "a", "start": 0.0, "end": 3.0}, {"unit_key": "b", "start": 3.1, "end": 4.2},
              {"unit_key": "h", "start": 4.2, "end": 6.2}]
        un = [{"unit_key": "a", "text": "ভোর হইল।"}, {"unit_key": "b", "text": self.FAST},
              {"unit_key": "h", "text": "দ্বিতীয় পরিচ্ছেদ।"}]
        cues = self._caps(tm, un)
        self.assertEqual(cues[-1][2], ["দ্বিতীয় পরিচ্ছেদ।"])          # the heading keeps its own cue
        self.assertEqual(len(cues), 2)                                  # b merged with the previous unit a
        self.assertIn("ভোর হইল।", " ".join(cues[0][2]))
        self.assertIn("আমি এখনই", " ".join(cues[0][2]))

    def test_hold_grows_to_one_and_a_half_seconds_before_a_heading(self):
        tm = [{"unit_key": "a", "start": 0.0, "end": 0.5}, {"unit_key": "h", "start": 9.0, "end": 11.0}]
        un = [{"unit_key": "a", "text": self.FAST}, {"unit_key": "h", "text": "দ্বিতীয় পরিচ্ছেদ।"}]
        cues = self._caps(tm, un)
        self.assertGreater(cues[0][1], 0.5 + 1.0 + 1e-6)    # 27 chars need 1.8 s: 0.5 + 1.5 is allowed
        self.assertLessEqual(cues[0][1], 0.5 + 1.5 + 1e-9)

    def test_impossible_caption_is_still_refused(self):
        tm = [{"unit_key": "a", "start": 0.0, "end": 1.0}, {"unit_key": "b", "start": 1.0, "end": 2.0}]
        un = [{"unit_key": "a", "text": BN_LONG[:110]}, {"unit_key": "b", "text": BN_LONG[110:230]}]
        with self.assertRaises(ValueError):
            self._caps(tm, un)

    def test_extension_never_overlaps_the_neighbour_cues(self):
        tm = [{"unit_key": "a", "start": 0.0, "end": 1.5}, {"unit_key": "b", "start": 2.0, "end": 3.6},
              {"unit_key": "c", "start": 3.9, "end": 7.9}]
        un = [{"unit_key": "a", "text": self.FAST}, {"unit_key": "b", "text": self.FAST},
              {"unit_key": "c", "text": "সে চলিয়া গেল।"}]
        prev = -1.0
        for s, e, _ in self._caps(tm, un):
            self.assertGreaterEqual(s, prev - 1e-9)
            prev = e



try:
    from tests.test_cli import RATES, SOURCE, RoundTwo, run as _run
    from tests import test_identitygate as idt
except ImportError:  # pragma: no cover
    from test_cli import RATES, SOURCE, RoundTwo, run as _run
    import test_identitygate as idt


@unittest.skipIf(idt.cv2 is None, "OpenCV is not importable")
class IdentityFilmTests(unittest.TestCase):
    """film --shots runs the character-consistency gate before it renders and refuses a fail (exit 5)."""
    FACE = (280, 60, 80, 100)
    fake_job, wav, film_ready = RoundTwo.fake_job, RoundTwo.wav, RoundTwo.film_ready   # test_cli's fixtures only

    def setUp(self):
        import tempfile as _tf
        from unittest import mock
        tmp = _tf.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)
        self.root = self.d / "titles" / "selfish-giant"
        self.src = self.d / "selfish-giant.json"
        self.src.write_text(json.dumps(SOURCE), encoding="utf-8")
        self.rates = self.d / "rates.json"
        self.rates.write_text(json.dumps(RATES), encoding="utf-8")
        from eav import identitygate
        p = mock.patch.object(identitygate, "BACKEND_FACTORY", lambda: idt.FakeBackend())
        p.start()
        self.addCleanup(p.stop)

    def init_and_plan(self):
        self.assertEqual(_run("init", "--pipeline", "legacy", self.src, "--root", self.root)[0], 0)
        self.assertEqual(_run("plan", "--root", self.root)[0], 0)

    def person(self, path, **kw):
        idt.cv2.imwrite(str(path), idt.picture({"box": self.FACE, **kw}, size=(360, 640)))

    def scene_ready(self):
        """The first scene: two static medium shots of hem_mother (shot 1 small studs and an ivory blouse like the
        anchor, shot 2 large discs and a red blouse), its picks, its approved shot plan and its mix."""
        import re
        from eav import shotplan
        from eav.record import Record
        self.film_ready()
        plan = json.loads((self.root / "plan.json").read_text())
        sc = plan["plan"]["films"][0]["scenes"][0]
        sid = sc["scene_id"]
        fdir = self.root / "film" / "film-01"

        def shot_stills(rec, job_id, job_dir, out):
            self.person(out / f"{sid}-1--c1.png", r=3)
            self.person(out / f"{sid}-2--c1.png", r=14, torso=idt.RED)
            self.person(out / f"{sid}-2--c2.png", r=15, torso=idt.RED)
        self.job = self.fake_job("stills", "film-01", shot_stills, scene=sid)
        self.pick_shot2(sid, 1)
        clauses = [c.strip() for c in re.split(r"(?<=[.])\s+|\n\n", sc["text"]) if c.strip()]
        k = len(clauses)
        spans = [(i * 5.5 / (k - 1) + (0.3 if i else 0.0), (i + 1) * 5.5 / (k - 1)) for i in range(k - 1)] + [(6.2, 11.5)]
        timing = [{"start": round(a, 3), "end": round(b, 3), "text": t} for (a, b), t in zip(spans, clauses)]
        shot = lambda b, tr, **kw: {"beats": b, "subject": "the mother", "framing": "medium", "motion": "static",
                                    "layer": "present", "transition_in": tr, "bible_refs": ["hem_mother"],
                                    "sound": {"sfx": [], "music": None}, **kw}
        inp = {"spine": "s", "fidelity": "f", "motifs": ["m"], "timing": timing, "peak": {"shot": 2, "at": 9.0},
               "shots": [shot([0, k - 2], "cut"), shot([k - 1, k - 1], "dissolve", plants=[1])]}
        paths = shotplan.paths(fdir, sid)
        paths["dir"].mkdir(parents=True, exist_ok=True)
        paths["input"].write_text(json.dumps(inp, ensure_ascii=False), encoding="utf-8")
        sp = shotplan.plan({**inp, "scene_id": sid, "text": sc["text"]}, timing, {"characters": {"hem_mother": {}}})
        shotplan.write(fdir, shotplan.approve(sp, "claude", "reviewer", input_sha256=shotplan.input_sha256(paths["input"])))
        (fdir / "audio").mkdir(exist_ok=True)
        loud = fdir / "audio" / f"{sid}.mix.wav"
        self.wav(loud, 11.5)
        tmpw = loud.with_name("tmp.wav")
        for _ in range(3):
            g = -16.0 - mix.measure(loud)["lufs"]
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(loud), "-af", f"volume={g}dB", str(tmpw)],
                           check=True)
            tmpw.replace(loud)
        anchor = self.d / "anchor.png"
        self.person(anchor, r=3)
        (self.root / "specs").mkdir(exist_ok=True)
        (self.root / "specs" / "world-bible.json").write_text(json.dumps({"characters": {"hem_mother": {
            "description": "d", "anchor_file": {"path": str(anchor), "sha256": hashlib.sha256(anchor.read_bytes()).hexdigest(),
                                                "face_box": list(self.FACE)}}}}))
        self.sid, self.fdir, self.Record = sid, fdir, Record
        return sid

    def pick_shot2(self, sid, c2):
        choices = self.d / "choices.json"
        choices.write_text(json.dumps({f"{sid}-1": 1, f"{sid}-2": c2}))
        code, out = _run("pick", "--root", self.root, "--job", self.job, "--choices", choices)
        self.assertEqual(code, 0, out)

    def film(self):
        from unittest import mock
        from eav import cli, glide
        args = ("film", "--root", self.root, "--logo", self.d / "logo.png", "--end-card", self.d / "end.png",
                "--shots", "--scene", self.sid, "--title", "The Garden", "--author", "An Author")
        with mock.patch.object(cli.film, "ENCODE_PRESET", "ultrafast"), mock.patch.object(cli.film, "FRAME", (640, 360)), \
                mock.patch.object(glide, "W", 640), mock.patch.object(glide, "H", 360):
            return _run(*args)

    def cut(self):
        return self.fdir / f"film-01-{self.sid}.mp4"

    def test_film_shots_refuses_identity_fail_without_override(self):
        sid = self.scene_ready()
        code, out = self.film()
        self.assertEqual(code, 5, out)
        self.assertIn(f"identity:{sid}-2:hem_mother", out)
        self.assertIn("picks/gate-overrides.json", out)
        self.assertIn(f"qc/identity/{sid}-hem_mother.jpg", out)
        self.assertFalse(self.cut().exists())
        self.assertFalse([a for a in self.Record.load(self.root).data["artifacts"] if a["kind"] == "scene_film"])
        doc = json.loads((self.root / "qc" / "identity" / f"{sid}.json").read_text())
        self.assertEqual([s["verdict"] for s in doc["characters"]["hem_mother"]["shots"]], ["review", "fail"])

    def test_identity_override_with_sha_stands_only_for_that_media(self):
        sid = self.scene_ready()
        still = self.root / "stills" / self.job / f"{sid}-2--c1.png"
        (self.root / "picks").mkdir(exist_ok=True)
        (self.root / "picks" / "gate-overrides.json").write_text(json.dumps({
            f"identity:{sid}-2:hem_mother": {"reason": "owner: a festival scene, she changed",
                                            "sha256": hashlib.sha256(still.read_bytes()).hexdigest()}}))
        code, out = self.film()
        self.assertEqual(code, 0, out)
        self.assertTrue(self.cut().is_file())
        self.assertIn("IDENTITY FAIL", out)
        self.assertIn("override: owner: a festival scene, she changed", out)
        self.pick_shot2(sid, 2)                                       # another still for shot 2: the override does not follow
        self.cut().unlink()
        code, out = self.film()
        self.assertEqual(code, 5, out)
        self.assertIn(f"identity:{sid}-2:hem_mother", out)
        self.assertFalse(self.cut().exists())

    def test_film_shots_renders_when_the_gate_is_not_run_and_says_qc_fails(self):
        """The spec's film refusal is for a fail; not run (here: no weights) is printed, and qc fails until it runs."""
        from unittest import mock
        from eav import identitygate
        self.scene_ready()

        def missing():
            raise identitygate.ModelsMissing("yunet is missing: run fetch-models")
        with mock.patch.object(identitygate, "BACKEND_FACTORY", missing):
            code, out = self.film()
        self.assertEqual(code, 0, out)
        self.assertIn(f"IDENTITY GATE NOT RUN for scene {self.sid}", out)
        self.assertIn("qc fails until it runs", out)
        self.assertTrue(self.cut().is_file())


class DerivedLabelTests(unittest.TestCase):
    """Task 11 (P4): a derived language's film carries the AI translation label on its end card and cards, and a
    film with no label is byte-identical to today's."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)
        self.wavs = self.d / "wavs"
        self.wavs.mkdir()
        for u in UNITS:
            m.sine_wav(self.wavs / f"{u['unit_key']}.wav", 1.5)

    def tearDown(self):
        self.tmp.cleanup()

    def _inputs(self):
        t = film.narration_track(UNITS, self.wavs, self.d / "n.wav")
        stills = self.d / "stills"
        stills.mkdir(exist_ok=True)
        for name in ("s1", "s2"):
            Image.new("RGB", (64, 36), "red").save(stills / f"{name}.png")
        logo, end = self.d / "logo.png", self.d / "end.png"
        Image.new("RGBA", (16, 16), (255, 255, 255, 255)).save(logo)
        Image.new("RGB", (320, 180), "black").save(end)
        return t, stills, logo, end

    def _assemble(self, name, **kw):
        """assemble() with ffmpeg spied: (graph text, argv with temp folders made tags, the mp4)."""
        import re
        from unittest import mock
        t, stills, logo, end = self._inputs()
        seen = {}
        real = film._ffmpeg
        out = self.d / f"{name}.mp4"

        def spy(args):
            args = [str(a) for a in args]
            if "-filter_complex_script" not in args:   # the true-peak probe encode
                return real(args)
            seen["graph"] = Path(args[args.index("-filter_complex_script") + 1]).read_text()
            seen["argv"] = [re.sub(r"\S*/(logo-glow\.png|graph\.txt)", r"<TMP>/\1", a).replace(str(out), "<OUT>")
                            for a in args]
            return real(args)
        with mock.patch.object(film, "_ffmpeg", spy):
            film.assemble(PLAN, t, stills, self.d / "n.wav", logo, end, out, size=(320, 180), **kw)
        return seen["graph"], seen["argv"], out

    def _end_frame(self, mp4):
        """The mean red channel of the END card's last second (a black card unless a label is drawn on it)."""
        png = self.d / (mp4.stem + "-end.png")
        dur = float(probe(mp4, "v:0", "duration"))
        m.ff("-ss", f"{dur - 0.6:.2f}", "-i", str(mp4), "-frames:v", "1", str(png))
        return Image.open(png).convert("RGB")

    def test_end_card_label_on_derived_film_only(self):
        src_graph, src_argv, src_mp4 = self._assemble("source")
        none_graph, none_argv, _ = self._assemble("none", label=None)
        self.assertNotIn("drawtext", src_graph)
        self.assertNotIn("AI translation", src_graph)
        self.assertEqual((none_graph, none_argv), (src_graph, src_argv))   # label None: every byte unchanged
        graph, argv, mp4 = self._assemble("derived", label="AI translation", language="en")
        self.assertIn("drawtext", graph)
        self.assertIn("AI translation (en)", graph)
        self.assertEqual(graph.replace(film._label_filter("AI translation", "en", (320, 180)), ""), src_graph)
        self.assertEqual(argv, src_argv)   # the same inputs and options: only the graph script differs

        def lit(img):
            import numpy as np
            return int((np.asarray(img)[..., 0] > 100).sum())
        self.assertEqual(lit(self._end_frame(src_mp4)), 0)
        self.assertGreater(lit(self._end_frame(mp4)), 20)   # the line is really drawn on the END card

    def test_label_line_refuses_text_a_filter_cannot_carry(self):
        self.assertEqual(film.label_line("AI translation", "bn"), "AI translation (bn)")
        self.assertEqual(film.label_line("AI translation"), "AI translation")
        with self.assertRaises(ValueError):
            film.label_line("AI: translation';x")

    def test_cards_carry_the_label_only_when_set(self):
        plain = film.cards("A title", "An author", self.d / "p")
        again = film.cards("A title", "An author", self.d / "p2")
        self.assertNotIn("label", plain)
        for k in ("title", "credits"):
            self.assertEqual((self.d / "p" / f"{k}.png").read_bytes(), (self.d / "p2" / f"{k}.png").read_bytes())
        lab = film.cards("A title", "An author", self.d / "l", label="AI translation", language="en")
        self.assertEqual(lab["label"], "AI translation (en)")
        for k in ("title", "credits"):
            a, b = Image.open(self.d / "p" / f"{k}.png"), Image.open(self.d / "l" / f"{k}.png")
            self.assertNotEqual(a.tobytes(), b.tobytes())
        self.assertEqual(again["credits_lines"], lab["credits_lines"])   # the credited name is unchanged

    def test_assemble_shots_end_card_label(self):
        from unittest import mock
        clips = []
        for i in range(2):
            p = self.d / f"c{i}.mp4"
            lavfi_clip(p, 1, color=str(i))
            clips.append(p)
        audio, logo, end = self.d / "a.wav", self.d / "logo.png", self.d / "end.png"
        m.sine_wav(audio, 2.0)
        Image.new("RGBA", (64, 64), (255, 255, 255, 255)).save(logo)
        Image.new("RGB", (320, 180), "black").save(end)
        graphs = {}
        real = film._ffmpeg

        def spy(args):
            args = [str(a) for a in args]
            if "-filter_complex_script" not in args:
                return real(args)
            graphs["g"] = Path(args[args.index("-filter_complex_script") + 1]).read_text()
            return real(args)
        for name, kw in (("none", {}), ("derived", {"label": "AI translation", "label_lang": "en"})):
            with mock.patch.object(film, "_ffmpeg", spy):
                film.assemble_shots(clips, [1.0, 1.0], [0.0], audio, self.d / f"{name}.mp4", logo=logo,
                                    end_card=end, **kw)
            graphs[name] = graphs["g"]
        self.assertNotIn("drawtext", graphs["none"])
        self.assertIn("AI translation (en)", graphs["derived"])

    def test_derived_captions_are_translation_words(self):
        """film.subtitles reads the child's own units: its cues are the translation's words, in order."""
        source = {"s1-001": "One day the giant came home.", "s1-002": "The garden was cold."}
        translation = {"s1-001": "Ekdin boro lok bari elo.", "s1-002": "Bagan thanda chilo."}
        timing = [{"unit_key": "s1-001", "start": 0.0, "end": 2.0}, {"unit_key": "s1-002", "start": 2.4, "end": 4.0}]
        units = [{"unit_key": k, "text": v} for k, v in translation.items()]
        srt = film.subtitles(timing, units)
        words = [w for block in srt.strip().split("\n\n") for w in block.split("\n")[2].split()]
        self.assertEqual(words, " ".join(translation.values()).split())
        self.assertFalse(set(words) & set(" ".join(source.values()).split()))


class FilmLabelCliTests(unittest.TestCase):
    """Task 11 (P4): `eav film` reads the label from the child record and nothing can drop it."""

    def rec(self, **source):
        from eav.record import Record
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        return Record.create(Path(t.name) / "r", "slug", {"language": "en", **source})

    def test_label_is_the_constant_for_a_derived_record_only(self):
        from eav import cli, makestate
        self.assertEqual(cli._film_label(self.rec(ai_translation=True, label="x")), makestate.AI_LABEL)
        self.assertIsNone(cli._film_label(self.rec()))
        self.assertIsNone(cli._film_label(self.rec(ai_translation=False)))

    def test_label_cannot_be_dropped(self):
        """No film flag names the label, and every film call site passes the record's label (never None)."""
        import ast
        import inspect
        from eav import cli
        sub = next(a for a in cli._parser()._actions if getattr(a, "choices", None) and "film" in a.choices)
        flags = [o for a in sub.choices["film"]._actions for o in a.option_strings]
        self.assertFalse([f for f in flags if "label" in f], flags)
        tree = ast.parse(inspect.getsource(cli))
        calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                 and isinstance(n.func.value, ast.Name) and n.func.value.id == "film"
                 and n.func.attr in ("assemble", "assemble_shots", "cards")]
        kinds = {c.func.attr for c in calls}
        self.assertEqual(kinds, {"assemble", "assemble_shots", "cards"})
        for fn in ("cmd_film", "_film_shots"):
            node = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == fn)
            for n in ast.walk(node):
                if isinstance(n, ast.Assign) and any(getattr(t, "id", None) == "label" for t in n.targets):
                    self.assertIn("_film_label", ast.dump(n.value))
        shots = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "_film_shots")
        dicts = [n for n in ast.walk(shots) if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "dict"
                 and any(k.arg == "label" for k in n.keywords)]
        self.assertTrue(dicts)
        for c in calls:
            for k in c.keywords:
                if k.arg == "label":
                    self.assertNotIsInstance(k.value, ast.Constant)
                    self.assertTrue(isinstance(k.value, ast.Name) and k.value.id == "label"
                                    or "_film_label" in ast.dump(k.value), ast.dump(k.value))
        body = inspect.getsource(cli._film_label)
        self.assertIn("AI_LABEL", body)
        self.assertNotIn("args", body)


if __name__ == "__main__":
    unittest.main()


class LogoGlowTests(unittest.TestCase):
    """Critique round 4 (12 Dec 2026): the 50 % ivory overlay behind the lockup read as a grey smoky scrim on
    bright frames. The light is now lighten-only and luma-only: it never darkens a pixel nor shifts its colour."""

    def _render(self, rgb, size=(640, 360)):
        W, H = size
        lw, mg = int(W * film.LOGO_WIDTH_FRAC), int(W * film.LOGO_MARGIN_FRAC)
        lh = int(lw * film.LOGO_ASPECT)
        with tempfile.TemporaryDirectory() as td:
            box = film._logo_glow_parts(W, H, lw, lh, mg, td)
            graph = ";".join(film._logo_glow_graph("0:v", 1, "o", box))
            out = Path(td) / "o.rgb"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
                            "color=c=0x%02X%02X%02X:s=%dx%d:d=1:r=4,format=yuv420p" % (*rgb, W, H),
                            "-loop", "1", "-framerate", "4", "-i", str(box[0]), "-filter_complex", graph,
                            "-map", "[o]", "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", str(out)],
                           check=True)
            import numpy as np
            img = np.frombuffer(out.read_bytes(), np.uint8).reshape(H, W, 3).astype(int)
        return img, (W - mg - lw // 2, mg + lh // 2)

    def test_bright_frame_is_never_darkened_or_tinted(self):
        img, (cx, cy) = self._render((250, 244, 230))   # brighter than the ivory: must be left as it is
        corner = img[img.shape[0] - 5, 5]
        centre = img[cy, cx]
        self.assertTrue(all(abs(int(c) - int(k)) <= 2 for c, k in zip(centre, corner)), (centre, corner))

    def test_dark_frame_is_lifted_without_a_box(self):
        img, (cx, cy) = self._render((40, 36, 30))
        corner, centre = img[img.shape[0] - 5, 5], img[cy, cx]
        self.assertGreater(centre.mean(), corner.mean() + 40)      # the light is there
        x0 = film._logo_glow_parts(640, 360, int(640 * film.LOGO_WIDTH_FRAC), int(int(640 * film.LOGO_WIDTH_FRAC)
                                   * film.LOGO_ASPECT), int(640 * film.LOGO_MARGIN_FRAC), tempfile.mkdtemp())[1]
        edge = img[cy, max(0, x0 - 2):x0 + 2].mean(axis=1)          # no step at the crop box's left edge
        self.assertLess(abs(edge.max() - edge.min()), 4)

    def test_mid_frame_keeps_its_hue(self):
        img, (cx, cy) = self._render((200, 150, 90))
        corner, centre = img[img.shape[0] - 5, 5], img[cy, cx]
        self.assertGreaterEqual(centre.mean(), corner.mean())       # lighter or equal, never darker
        # warm stays warm: R > G > B ordering kept
        self.assertTrue(centre[0] > centre[1] > centre[2], centre)
