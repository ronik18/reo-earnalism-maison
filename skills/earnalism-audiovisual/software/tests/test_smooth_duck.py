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
