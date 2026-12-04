import numpy as np

from eav import cue

SR = cue.SR


def _voice(spans, total):
    rng = np.random.default_rng(1)
    v = np.zeros(int(total * SR), np.float32)
    for a, b in spans:
        v[int(a * SR):int(b * SR)] = 0.3 * rng.standard_normal(int((b - a) * SR)).astype(np.float32)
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


def test_looped_stem_has_no_hard_seam():
    t = np.arange(int(5 * SR)) / SR
    x = np.stack([np.sin(2 * np.pi * 220 * t)] * 2, axis=1).astype(np.float32) * 0.5
    y = cue._seg(x, 0.0, 17.0)
    assert len(y) == int(17 * SR)
    assert np.abs(np.diff(y, axis=0)).max() < 0.1     # a hard wrap of a 220 Hz sine would jump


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
    p[1000:] *= 10 ** (9 / 10)            # +9 dB from 10 s
    assert fq.join_steps(p, [5.0, 10.0]) == [(10.0, 9.0)]
    assert fq.join_steps(np.full(2000, 1e-5), [10.0]) == []
    assert fq.join_steps(p, [0.1, 19.9]) == []   # too close to the ends to measure
