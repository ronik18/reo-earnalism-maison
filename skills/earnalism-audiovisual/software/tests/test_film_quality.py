"""eav.film_quality: the film score on tiny synthetic films built with ffmpeg."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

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

class ShotsModeTests(unittest.TestCase):
    """score_film(mode="shots"): a `film --shots` cut, scored on the film timeline (title card first)."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        d = cls.d = Path(cls.tmp.name)
        lead = film.TITLE_S
        # two 4 s scenes: voice s1 speaks 0-3.5 s, voice s2 0.3-3.8 s; joined on the cut's frame-aligned starts
        m.speech_gap_wav(d / "v1.wav", 4.0, 0.0, 3.5)
        m.speech_gap_wav(d / "v2.wav", 4.0, 0.3, 3.8)
        frames = film.scene_frames([4.0, 4.0])
        film.join_scene_mixes([d / "v1.wav", d / "v2.wav"], frames, d / "narration.wav")
        m.noise_wav(d / "bed.wav", 8.0)
        mix.duck_and_master(d / "narration.wav", d / "bed.wav", d / "mix.wav", -16.0)
        cls.timing = {"units": [{"unit_key": "s1-001", "start": lead + 0.0, "end": lead + 3.5},
                                {"unit_key": "s2-001", "start": lead + 4.3, "end": lead + 7.8}]}
        # the captions hold a cue 0.3 s early and 1 s late, as film.captions does
        (d / "film-01.srt").write_text(
            "1\n00:00:03,800 --> 00:00:08,000\nOne.\n\n2\n00:00:08,000 --> 00:00:11,800\nTwo.\n", encoding="utf-8")
        _still(d / "s1-1.png", 1, (150, 110, 80))
        _still(d / "s2-1.png", 2, (90, 110, 140))
        cls.stills = {"s1-1": d / "s1-1.png", "s2-1": d / "s2-1.png"}
        # picture: a shot that holds one frame (a static shot), then a moving glide shot
        m.ff("-f", "lavfi", "-i", "testsrc2=s=320x180:r=24:d=4.5", "-c:v", "libx264", "-pix_fmt", "yuv420p",
             str(d / "moving.mp4"))
        m.ff("-f", "lavfi", "-i", "color=c=0x445566:s=320x180:r=24:d=4.5", "-c:v", "libx264", "-pix_fmt", "yuv420p",
             str(d / "held.mp4"))
        for name, c in (("title", "navy"), ("credits", "green"), ("end", "black")):
            Image.new("RGB", (320, 180), c).save(d / f"{name}.png")
        cls.mp4 = d / "film-01.mp4"
        film.assemble_shots([d / "held.mp4", d / "moving.mp4"], [4.0, 4.0], [0.0], d / "mix.wav", cls.mp4,
                            title_card=d / "title.png", credits_card=d / "credits.png", end_card=d / "end.png")
        cls.scenes = [{"scene_id": "s1", "text": "One."}, {"scene_id": "s2", "text": "Two."}]
        cls.shots = [{"scene_id": "s1", "n": 1, "motion": "static", "start": lead, "end": lead + 4.0, "key": "s1-1"},
                     {"scene_id": "s2", "n": 1, "motion": "glide", "start": lead + 4.0, "end": lead + 8.0,
                      "key": "s2-1"}]

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def score(self, **kw):
        args = dict(film_mp4=self.mp4, timing_json=self.timing, plan_scenes=self.scenes, stills_dir=self.stills,
                    mix_wav=self.d / "mix.wav", narration_wav=self.d / "narration.wav",
                    srt=self.d / "film-01.srt", size=(320, 180), mode="shots", shots=self.shots)
        args.update(kw)
        return fq.score_film(**args)

    def test_shots_mode_needs_the_cuts_shots(self):
        with self.assertRaises(ValueError):
            self.score(shots=None)
        with self.assertRaises(ValueError):
            self.score(mode="reel")

    def test_shots_mode_uses_24fps_delivery(self):
        res = self.score()
        self.assertEqual(res["checks"]["delivery"]["format"]["value"]["wrong"], [], res["findings"])
        self.assertEqual(res["checks"]["delivery"]["duration"]["loss"], 0.0, res["checks"]["delivery"])
        self.assertAlmostEqual(res["checks"]["delivery"]["duration"]["value"]["expected_s"],
                               film.TITLE_S + 8.0 + film.CREDITS_S + film.END_CARD_S, delta=0.05)
        stills = self.score(mode="stills", shots=None)      # the same 24 fps cut against the 25 fps pre-cinematic rule
        self.assertIn("fps", stills["checks"]["delivery"]["format"]["value"]["wrong"])

    def test_shots_mode_pacing_uses_r1_r2(self):
        def paced(*spans):
            """Shots of the given (motion, seconds), back to back after the title card."""
            at, out = film.TITLE_S, []
            for i, (motion, sec) in enumerate(spans, 1):
                out.append({"scene_id": "s1", "n": i, "motion": motion, "start": at, "end": at + sec,
                            **({"key": "s1-1"} if i == 1 and motion != "wan" else {})})
                at += sec
            return out
        one = {"s1-1": self.stills["s1-1"]}

        def check(name, *spans):
            res = self.score(shots=paced(*spans), stills_dir=one)
            return res["checks"]["pacing"][name]["value"]["flagged"], [
                f["detail"] for f in res["findings"] if f["category"] == "pacing"]
        # R1: a glide or static shot holds at most 6 s (R2's 8 s needs a Wan beat); R2: nothing over 12 s
        self.assertEqual(check("still_span", ("glide", 6.0), ("wan", 6.0))[0], 0)
        self.assertEqual(check("still_span", ("glide", 6.0), ("wan", 12.0), ("wan", 6.0))[0], 0)   # a Wan shot may run 12 s
        n, found = check("still_span", ("glide", 6.5), ("wan", 6.0))
        self.assertEqual(n, 1, found)
        self.assertIn("shot 1 (glide) holds 6.5 s (> 6 s)", found[0])
        self.assertEqual(check("still_span", ("glide", 6.0), ("wan", 12.5), ("wan", 6.0))[0], 1)
        # R2: a scene of 12 s in one shot has fewer than ceil(12 / 6) = 2 shots
        self.assertEqual(check("scene_change", ("wan", 12.0))[0], 1)
        self.assertEqual(check("scene_change", ("glide", 6.0), ("wan", 6.0))[0], 0)
        # the same 6.5 s still is no pacing finding under the pre-cinematic 20 s rule
        self.assertEqual(fq.SPAN_MAX_S, 20.0)

    def test_static_shot_freeze_exempt_but_glide_freeze_counts(self):
        res = self.score()          # the held picture is shot 1 of s1, planned static
        self.assertEqual(res["checks"]["picture"]["freeze"]["value"], {"events": 0, "exempt_static": 1})
        self.assertEqual(res["checks"]["picture"]["freeze"]["loss"], 0.0)
        as_glide = [dict(s, motion="glide") if s["scene_id"] == "s1" else s for s in self.shots]
        res = self.score(shots=as_glide)      # the same frames, planned as a glide: a frozen glide is a defect
        frozen = [f for f in res["findings"] if "frozen video" in f["detail"]]
        self.assertEqual([f["fix"] for f in frozen], ["rerender"], res["findings"])
        self.assertEqual(res["checks"]["picture"]["freeze"]["value"], {"events": 1, "exempt_static": 0})
        self.assertGreater(res["checks"]["picture"]["freeze"]["loss"], 0.0)
        # a freeze that only partly overlaps a static shot is not exempt
        half = [dict(s, start=s["start"] + 1.0) if s["motion"] == "static" else s for s in self.shots]
        self.assertEqual(self.score(shots=half)["checks"]["picture"]["freeze"]["value"]["events"], 1)

    def test_title_credits_and_end_cards_are_not_black_or_frozen_picture(self):
        res = self.score()
        self.assertEqual(res["checks"]["picture"]["black"]["value"], {"events": 0})
        self.assertEqual([f for f in res["findings"] if "black frames" in f["detail"]], [])

    def test_the_pictures_closing_fade_is_not_black_frames_but_black_before_it_is(self):
        total = fq._probe(self.mp4)["format"]["duration"]
        end = float(total) - film.CREDITS_S - film.END_CARD_S          # where the credits card begins
        fade = [[end - 0.6, end - 0.1]]
        with mock.patch.object(fq, "_video_events", return_value=(fade, [])):
            self.assertEqual(self.score()["checks"]["picture"]["black"]["value"], {"events": 0})
        early = [[film.TITLE_S + 2.0, film.TITLE_S + 2.5]]
        with mock.patch.object(fq, "_video_events", return_value=(early, [])):
            self.assertEqual(self.score()["checks"]["picture"]["black"]["value"], {"events": 1})

    def test_intelligibility_measured_from_joined_narration(self):
        res = self.score()
        intel = res["checks"]["mix"]["intelligibility"]
        self.assertGreater(intel["value"]["windows"], 3, intel)       # speech windows were found, on the film timeline
        self.assertEqual(intel["loss"], 0.0, res["findings"])
        self.assertEqual(res["unmeasured"], [], res["unmeasured"])
        # the scene boundary (film 8.0 s) sits in the pause the joined narration leaves between the scenes
        self.assertEqual(res["checks"]["sync"]["cuts"]["value"], {"cuts": 1, "off": 0})
        self.assertEqual(res["checks"]["sync"]["cues"]["value"]["off"], 0, res["findings"])
        loud = self.d / "loud.wav"      # music 12 dB over the joined narration masks the speech
        m.ff("-i", str(self.d / "narration.wav"), "-i", str(self.d / "bed.wav"), "-filter_complex",
             "[1:a]volume=12dB[n];[0:a][n]amix=inputs=2:normalize=0:duration=first[o]", "-map", "[o]", "-ac", "2",
             "-ar", "48000", str(loud))
        masked = self.score(mix_wav=loud)
        self.assertEqual(masked["checks"]["mix"]["intelligibility"]["loss"], 1.0)
        self.assertIn("remix", [f["fix"] for f in masked["findings"] if f["category"] == "mix"])
        self.assertAlmostEqual(masked["findings"][0]["at_s"] if masked["findings"][0]["category"] == "mix" else
                               min(f["at_s"] for f in masked["findings"] if f["category"] == "mix" and f["at_s"]),
                               film.TITLE_S, delta=1.2)       # reported on the film timeline, after the title card

    def test_subtitle_cue_missing_for_a_unit_is_a_retime(self):
        (self.d / "gap.srt").write_text("1\n00:00:03,800 --> 00:00:08,000\nOne.\n", encoding="utf-8")
        res = self.score(srt=self.d / "gap.srt")
        self.assertEqual(res["checks"]["sync"]["cues"]["value"]["off"], 1)
        self.assertIn("retime", [f["fix"] for f in res["findings"] if "s2-001" in f["detail"]])

    def test_a_film_of_wan_clips_only_has_no_still_to_score(self):
        wan = [dict(s, motion="wan") for s in self.shots]
        for s in wan:
            s.pop("key")
        res = self.score(shots=wan, stills_dir=None)
        self.assertEqual(res["checks"]["picture"]["sharpness"]["value"], {"stills": 0})
        self.assertFalse([u for u in res["unmeasured"] if u["category"] in ("picture", "pacing", "consistency")])


class MixMeasurementTests(unittest.TestCase):
    """Two scorer artifacts seen on Thakurda film-01 (8 Dec 2026), pinned so they cannot return."""

    def test_mix_lag_finds_a_few_ms_delay_and_the_aligned_residual_is_the_music(self):
        rng = np.random.default_rng(3)
        sr = fq.SR
        n = sr * 90
        env = np.repeat(rng.random(n // 1600 + 1) > 0.4, 1600)[:n]   # speech bursts
        voice = (rng.normal(0, 0.1, n) * env).astype(np.float32)
        music = rng.normal(0, 0.01, n).astype(np.float32)           # 20 dB below the voice
        lag = int(0.005 * sr)
        mixed = np.concatenate([np.zeros(lag, np.float32), voice])[:n] + music
        got, corr = fq.mix_lag(voice, mixed)
        self.assertEqual(got, lag)
        self.assertGreater(corr, 0.9)
        a = mixed[got:]
        g = float(np.dot(a, voice[:len(a)]) / np.dot(voice[:len(a)], voice[:len(a)]))
        resid = a - g * voice[:len(a)]
        self.assertGreater(10 * np.log10(float((g * voice[:len(a)]).var() / resid.var())), 15.0)

    def test_mix_lag_per_scene_segment(self):
        rng = np.random.default_rng(8)
        sr = fq.SR
        n = sr * 15                                             # a short scene: the chunk shrinks to fit
        env = np.repeat(rng.random(n // 1600 + 1) > 0.4, 1600)[:n]
        voice = (rng.normal(0, 0.1, n) * env).astype(np.float32)
        late = np.concatenate([np.zeros(80, np.float32), voice])[:n]
        self.assertEqual(fq.mix_lag(voice, late)[0], 80)
        self.assertEqual(fq.mix_lag(voice, voice.copy())[0], 0)   # a scene the limiter never touched

    def test_mix_lag_is_zero_when_nothing_correlates(self):
        rng = np.random.default_rng(4)
        a, b = rng.normal(0, 0.1, fq.SR * 90).astype(np.float32), rng.normal(0, 0.1, fq.SR * 90).astype(np.float32)
        self.assertEqual(fq.mix_lag(a, b), (0, 0.0))

    def test_speech_then_a_pause_is_not_a_level_jump(self):
        win = int(fq.JUMP_WINDOW_S * 100)
        voiced = np.zeros(win * 4, bool)
        voiced[:win] = True                       # window 0 is speech, windows 1-3 are pause
        power = np.where(voiced, 1e-2, 1e-4)      # speech 20 dB above the bed: a 20 dB window-to-window drop
        steps = dict(fq.level_steps(power, voiced))
        self.assertIsNone(steps[0])               # nothing comparable: no speech frames in window 1
        self.assertIsNone(steps[1])
        self.assertTrue(abs(fq.level_steps(power)[0][1]) > fq.JUMP_DB)   # the old whole-window reading

    def test_a_swell_of_the_bed_in_a_pause_is_not_a_jump_but_a_step_in_the_speech_is(self):
        win = int(fq.JUMP_WINDOW_S * 100)
        voiced = np.zeros(win * 3, bool)
        voiced[::2] = True                        # speech on every other frame in every window
        power = np.where(voiced, 1e-2, 1e-4)
        power[win:2 * win] = np.where(voiced[win:2 * win], 1e-2, 1e-2 * 10 ** -1.0)   # bed up 20 dB in window 1 pauses
        steps = dict(fq.level_steps(power, voiced))
        self.assertAlmostEqual(steps[0], 0.0, places=6)
        self.assertAlmostEqual(steps[1], 0.0, places=6)
        power[2 * win:] = np.where(voiced[2 * win:], 1e-2 * 10 ** 1.2, 1e-4)             # speech +12 dB in window 2
        self.assertAlmostEqual(dict(fq.level_steps(power, voiced))[1], 12.0, places=6)


if __name__ == "__main__":
    unittest.main()
