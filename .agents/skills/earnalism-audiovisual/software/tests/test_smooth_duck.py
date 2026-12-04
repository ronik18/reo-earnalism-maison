import numpy as np

from eav import cue

SR = cue.SR


def _voice(spans, total):
    rng = np.random.default_rng(1)
    v = np.zeros(int(total * SR), np.float32)
    for a, b in spans:
        i, j = int(round(a * SR)), int(round(b * SR))
        v[i:j] = 0.3 * rng.standard_normal(j - i).astype(np.float32)
    return v


def _db(g):
    return 20 * np.log10(np.maximum(g, 1e-9))


def test_score_is_already_falling_before_the_first_word():
    g = cue.duck_env(_voice([(5.0, 6.0)], 12.0))
    assert _db(g[int(4.95 * SR)]) < -0.5            # lookahead: dipping 50 ms before the word
    assert _db(g[int(5.2 * SR)]) <= -cue.DUCK_DB + 0.2   # fully down while the voice speaks
    assert _db(g[int(2.0 * SR)]) > -0.05              # untouched far from speech


def test_short_pauses_between_words_do_not_swell_the_score():
    g = cue.duck_env(_voice([(2.0, 2.6), (3.0, 3.6), (4.0, 4.6)], 9.0))
    mid = _db(g[int(2.6 * SR):int(3.0 * SR)])
    assert mid.max() < -cue.DUCK_DB + 1.0           # stays down through 0.4 s gaps


def test_long_pause_releases_and_every_step_is_gentle():
    g = cue.duck_env(_voice([(1.0, 2.0), (7.0, 8.0)], 10.0))
    assert _db(g[int(5.0 * SR)]) > -0.5               # recovered inside a 5 s pause
    d = np.abs(np.diff(_db(g[::SR // 100])))
    assert d.max() < 0.9                              # no corner steeper than 0.9 dB per 10 ms: no pumping


def test_looped_stem_has_no_hard_seam_and_keeps_its_level():
    rng = np.random.default_rng(3)
    x = (0.2 * rng.standard_normal((int(20 * SR), 2))).astype(np.float32)
    y = cue._seg(x, 0.0, 45.0)
    assert len(y) == int(45 * SR)
    rms = lambda a: float(np.sqrt(np.mean(a.astype(np.float64) ** 2)))
    wrap = y[int(18.5 * SR):int(20.5 * SR)]                    # around the first wrap
    assert abs(20 * np.log10(rms(wrap) / rms(x))) < 0.5        # equal-power: no dip at the wrap


def test_seg_honours_the_stem_time_asked_for():
    x = np.arange(int(20 * SR), dtype=np.float32)[:, None] * np.ones((1, 2), np.float32)
    for start, length in ((10.0, 5.0), (10.0, 15.0), (30.0 % 20, 10.0)):
        y = cue._seg(x, start, length)
        assert abs(y[0, 0] - int(start * SR)) < 1          # the first sample is the stem's own second


def test_pauses_up_to_the_bridge_never_make_the_score_swell():
    for gap in (0.9, 1.0, 1.2, 1.4, 1.6):
        v = _voice([(1.0, 3.0), (3.0 + gap, 5.0 + gap)], 8.0 + gap)
        g = cue.duck_env(v)
        inside = _db(g[int((3.0 + 0.05) * SR):int((3.0 + gap - 0.05) * SR)])
        assert inside.max() < -cue.DUCK_DB + 0.5, gap
    v = _voice([(1.0, 3.0), (6.0, 8.0)], 10.0)               # a long pause does let the score breathe up
    assert _db(cue.duck_env(v)[int(4.5 * SR)]) > -1.0


def test_duck_gain_has_no_sample_staircase():
    g = _db(cue.duck_env(_voice([(2.0, 3.0)], 6.0)))
    assert np.abs(np.diff(g)).max() < 0.01                    # dB per sample, interpolated between frames


def test_pumping_events_flag_a_swell_in_a_short_pause_and_not_a_smooth_bed():
    from eav import film_quality as fq
    n = 1000
    narr = np.full(n, 1e-8)
    for a, b in ((100, 300), (360, 600), (660, 900)):   # 0.6 s gaps between words
        narr[a:b] = 0.05
    flat = np.full(n, 1e-5)
    swell = flat.copy()
    swell[300:360] *= 10 ** (8 / 10)                     # +8 dB in the first gap only
    assert fq.pumping_events(flat, narr) == []
    ev = fq.pumping_events(swell, narr)
    assert len(ev) == 1 and abs(ev[0] - 3.0) < 0.05
    enters = np.full(n, 1e-5)
    enters[300:] *= 10 ** (8 / 10)                           # a stem entering in the pause and staying
    assert fq.pumping_events(enters, narr) == []


def test_parallax_share_counts_layered_glides_over_all_still_shots():
    from eav import retention
    plans = [{"shots": [{"motion": "glide", "camera": {}}, {"motion": "glide", "camera": {"flat": True}},
                        {"motion": "static"}, {"motion": "wan"}, {"motion": "glide"}]}]
    r = retention.parallax_share(plans)
    assert (r["still_shots"], r["layered"], r["flat"], r["static"]) == (4, 2, 1, 1)
    assert r["share"] == 0.5 and r["ok"] is False
    assert retention.parallax_share([])["ok"] is True


def test_join_steps_flag_a_level_step_at_a_scene_join_only():
    from eav import film_quality as fq
    p = np.full(2000, 1e-5)
    p[1000:] *= 10 ** (9 / 10)            # +9 dB of bed from 10 s
    assert fq.join_steps(p, [5.0, 10.0]) == [(10.0, 9.0)]
    assert fq.join_steps(np.full(2000, 1e-5), [10.0]) == []
    assert fq.join_steps(p, [0.1, 19.9]) == []   # too close to the ends to measure


def test_join_fades_apply_only_when_asked_and_keep_the_length(tmp_path):
    import wave
    from eav import film
    paths = []
    for k in range(2):
        pth = tmp_path / f"m{k}.wav"
        with wave.open(str(pth), "wb") as w:
            w.setnchannels(2), w.setsampwidth(2), w.setframerate(48000)
            w.writeframes((np.full((2 * 48000, 2), 12000, np.int16)).tobytes())
        paths.append(pth)
    plain, faded = tmp_path / "plain.wav", tmp_path / "faded.wav"
    film.join_scene_mixes(paths, [48, 48], plain, 24)
    film.join_scene_mixes(paths, [48, 48], faded, 24, fade=True)
    a, b = cue.read(plain), cue.read(faded)
    assert len(a) == len(b) == 4 * 48000                           # the length guarantee holds either way
    assert abs(a[2 * 48000 - 5, 0]) > 0.3 and abs(b[2 * 48000 - 5, 0]) < 0.05   # the join is faded
    assert abs(b[0, 0]) > 0.3 and abs(b[-1, 0]) > 0.3              # the film's first and last samples are not
