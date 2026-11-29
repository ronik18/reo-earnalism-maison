"""eav.film_quality: the film score on tiny synthetic films built with ffmpeg."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

from eav import film, film_quality as fq, mix
from tests import _media as m

SIZE = (320, 180)
PLAN = {"series": "x", "films": [{"unit_ids": [], "scenes": [
    {"scene_id": "s1", "text": "One."}, {"scene_id": "s2", "text": "Two. Three."}]}]}
UNITS = [  # s1: 2.0 s + 0.6 s pause; s2 starts at 2.6 s and ends at 5.2 s
    {"unit_key": "s1-001", "text": "One.", "description": "d", "pause_after_ms": 600, "s": 2.0},
    {"unit_key": "s2-001", "text": "Two.", "description": "d", "pause_after_ms": 400, "s": 1.0},
    {"unit_key": "s2-002", "text": "Three.", "description": "d", "pause_after_ms": 0, "s": 1.2},
]


def _still(path, seed, hue):
    """A textured still (a 'painting'): one base colour per scene plus seeded detail."""
    rng = np.random.default_rng(seed)
    base = np.array(hue, np.float32)
    tex = rng.normal(0, 40, (360, 640, 1)).astype(np.float32)
    Image.fromarray(np.clip(base + tex, 0, 255).astype(np.uint8)).save(path)


class FilmQualityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        d = cls.d = Path(cls.tmp.name)
        wavs = d / "wavs"
        wavs.mkdir()
        for u in UNITS:
            m.sine_wav(wavs / f"{u['unit_key']}.wav", u["s"])
        out = cls.out = d / "film-01"
        out.mkdir()
        cls.timing = film.narration_track(UNITS, wavs, out / "narration.wav")
        (out / "timing.json").write_text(json.dumps({"units": cls.timing}))
        (out / "film-01.srt").write_text(film.subtitles(cls.timing, UNITS), encoding="utf-8")
        m.noise_wav(d / "score.wav", cls.timing[-1]["end"])
        mix.duck_and_master(out / "narration.wav", d / "score.wav", out / "mix.wav", -16.0)
        cls.stills = d / "stills"
        cls.stills.mkdir()
        _still(cls.stills / "s1-1.png", 1, (150, 110, 80))
        _still(cls.stills / "s2-1.png", 2, (90, 110, 140))
        logo, card = d / "logo.png", d / "card.png"
        Image.new("RGBA", (64, 64), (255, 255, 255, 255)).save(logo)
        Image.new("RGB", SIZE, "black").save(card)
        film.assemble(PLAN, cls.timing, cls.stills, out / "mix.wav", logo, card, out / "film-01.mp4",
                      size=SIZE)
        cls.scenes = PLAN["films"][0]["scenes"]

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def score(self, **kw):
        o = self.out
        args = dict(film_mp4=o / "film-01.mp4", timing_json=o / "timing.json", plan_scenes=self.scenes,
                    stills_dir=self.stills, mix_wav=o / "mix.wav", narration_wav=o / "narration.wav",
                    srt=o / "film-01.srt", size=SIZE)
        args.update(kw)
        return fq.score_film(**args)

    def fixes(self, res, category):
        return [f["fix"] for f in res["findings"] if f["category"] == category]

    def test_weights_sum_to_100(self):
        self.assertEqual(sum(fq.WEIGHTS.values()), 100)
        self.assertEqual(set(fq.WEIGHTS), set(fq.CHECKS))
        self.assertEqual(fq.FILM_QUALITY_MIN, 80.0)

    def test_clean_film_scores_at_least_95(self):
        res = self.score()
        self.assertEqual(res["schema"], "eav.film_quality/1")
        self.assertGreaterEqual(res["score"], 95, res)
        self.assertTrue(res["passed"])
        self.assertEqual(res["unmeasured"], [])
        self.assertAlmostEqual(res["duration_s"], self.timing[-1]["end"] + film.END_CARD_S, delta=0.3)
        self.assertEqual(set(res["categories"]), set(fq.WEIGHTS))

    def test_black_second_is_a_rerender(self):
        bad = self.d / "black.mp4"
        m.ff("-i", str(self.out / "film-01.mp4"), "-vf",
             "drawbox=x=0:y=0:w=iw:h=ih:color=black:t=fill:enable='between(t,1,2)'",
             "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "copy",
             "-movflags", "+faststart", str(bad))
        res = self.score(film_mp4=bad)
        black = [f for f in res["findings"] if f["category"] == "picture" and "black" in f["detail"]]
        self.assertEqual(len(black), 1, res["findings"])
        self.assertEqual(black[0]["fix"], "rerender")
        self.assertAlmostEqual(black[0]["at_s"], 1.0, delta=0.15)
        self.assertLess(res["categories"]["picture"], fq.WEIGHTS["picture"])

    def test_cut_mid_speech_is_a_retime(self):
        talk = self.d / "talk"
        talk.mkdir(exist_ok=True)
        m.sine_wav(talk / "narration.wav", self.timing[-1]["end"])  # speech straight through the cut
        res = self.score(narration_wav=talk / "narration.wav")
        cuts = [f for f in res["findings"] if f["category"] == "sync" and "s2" in f["detail"]]
        self.assertEqual([f["fix"] for f in cuts], ["retime"], res["findings"])
        self.assertLess(res["categories"]["sync"], fq.WEIGHTS["sync"])

    def test_music_too_loud_under_speech_is_a_remix(self):
        loud = self.d / "loud"
        loud.mkdir(exist_ok=True)  # no score stem here: the residual method measures the music
        m.ff("-i", str(self.out / "narration.wav"), "-i", str(self.d / "score.wav"), "-filter_complex",
             "[1:a]volume=12dB[n];[0:a][n]amix=inputs=2:normalize=0:duration=first[o]", "-map", "[o]", "-ac", "2",
             "-ar", "48000", str(loud / "mix.wav"))
        res = self.score(mix_wav=loud / "mix.wav")
        self.assertIn("remix", self.fixes(res, "mix"), res["findings"])
        self.assertEqual(res["checks"]["mix"]["intelligibility"]["value"]["method"], "mix residual")
        self.assertEqual(res["checks"]["mix"]["intelligibility"]["loss"], 1.0)

    def test_blurred_still_is_a_regenerate(self):
        soft = self.d / "soft"
        soft.mkdir(exist_ok=True)
        shutil.copy(self.stills / "s1-1.png", soft / "s1-1.png")
        Image.open(self.stills / "s2-1.png").filter(ImageFilter.GaussianBlur(6)).save(soft / "s2-1.png")
        res = self.score(stills_dir=soft)
        self.assertIn("regenerate_still:s2-1", self.fixes(res, "picture"), res["findings"])
        self.assertNotIn("regenerate_still:s1-1", self.fixes(res, "picture"))

    def test_dark_smooth_still_is_a_listen_not_a_regenerate(self):
        night = self.d / "night"
        night.mkdir(exist_ok=True)
        shutil.copy(self.stills / "s1-1.png", night / "s1-1.png")
        rng = np.random.default_rng(3)  # a night shot: dark, large smooth areas
        dark = np.clip(np.array((18, 20, 34), np.float32) + rng.normal(0, 2, (360, 640, 1)), 0, 255)
        Image.fromarray(dark.astype(np.uint8)).filter(ImageFilter.GaussianBlur(3)).save(night / "s2-1.png")
        res = self.score(stills_dir=night)
        pic = [f for f in res["findings"] if f["category"] == "picture"]
        self.assertNotIn("regenerate_still:s2-1", [f["fix"] for f in pic], pic)
        self.assertEqual([f["fix"] for f in pic if "dark still s2-1" in f["detail"]], ["listen"], pic)
        self.assertEqual(res["checks"]["picture"]["sharpness"]["loss"], 0.0)
        self.assertEqual(res["checks"]["picture"]["sharpness"]["value"]["dark_smooth"], 1)

    def test_pacing_rulings_20_s_still_26_s_scene(self):
        def timing(s2_span):  # one still per scene: s1 holds 19.5 s, s2 holds s2_span
            return {"units": [{"unit_key": "s1-001", "start": 0.0, "end": 19.0},
                              {"unit_key": "s2-001", "start": 19.5, "end": 19.5 + s2_span}]}
        self.assertEqual((fq.SPAN_MAX_S, fq.SPAN_MIN_S, fq.SCENE_STATIC_MAX_S), (20.0, 2.5, 26.0))
        ok = self.score(timing_json=timing(19.9), mix_wav=None, narration_wav=None, srt=None)
        self.assertEqual([f for f in ok["findings"] if f["category"] == "pacing"], [])
        self.assertEqual(ok["checks"]["pacing"]["still_span"]["loss"], 0.0)
        long_ = self.score(timing_json=timing(21.0), mix_wav=None, narration_wav=None, srt=None)
        self.assertEqual([f["fix"] for f in long_["findings"] if f["category"] == "pacing"],
                         ["regenerate_still:s2-2"])
        self.assertEqual(long_["checks"]["pacing"]["scene_change"]["value"]["flagged"], 0)
        static = self.score(timing_json=timing(27.0), mix_wav=None, narration_wav=None, srt=None)
        self.assertEqual(static["checks"]["pacing"]["scene_change"]["value"]["flagged"], 1)

    def test_stills_map_takes_the_keys_given(self):
        res = self.score(stills_dir={"s1-1": self.stills / "s1-1.png", "s2-1": self.stills / "s2-1.png"})
        self.assertGreaterEqual(res["score"], 95)

    def test_missing_optional_inputs_are_unmeasured_not_full_points(self):
        clean = self.score()
        res = self.score(mix_wav=None, narration_wav=None, srt=None)
        skipped = {(u["category"], u["check"]) for u in res["unmeasured"]}
        self.assertEqual(skipped, {("sync", "cuts"), ("sync", "cues"), ("mix", "intelligibility")})
        self.assertEqual(res["categories"]["sync"], 0.0)
        self.assertLessEqual(res["categories"]["mix"], fq.WEIGHTS["mix"] * 3 / 4)
        self.assertLess(res["score"], clean["score"])
        listen = [f for f in res["findings"] if f["fix"] == "listen" and "not measured" in f["detail"]]
        self.assertEqual(len(listen), 3)
        # the checks that need no optional input are still measured
        self.assertEqual(res["categories"]["delivery"], clean["categories"]["delivery"])

    def test_unknown_delivery_refuses(self):
        with self.assertRaises(ValueError):
            self.score(delivery="cinema")


if __name__ == "__main__":
    unittest.main()
