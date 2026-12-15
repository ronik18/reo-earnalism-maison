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


def _stems(sec=30.0):
    rng = np.random.default_rng(5)
    return {r: (0.1 * rng.standard_normal((int(sec * SR), 2))).astype(np.float32) for r in ("drone", "solo", "phrase")}


def test_music_bus_carry_keeps_the_scene_end_open_and_puts_the_fade_in_the_tail():
    total, carry = 20.0, 2.5
    plain = cue.music_bus(_stems(), [0.0, 6.0, 12.0], 12.0, total)
    full = cue.music_bus(_stems(), [0.0, 6.0, 12.0], 12.0, total, carry_s=carry)
    assert len(plain) == int(total * SR) and len(full) == int((total + carry) * SR)
    rms = lambda a: float(np.sqrt(np.mean(a.astype(np.float64) ** 2)))
    last = slice(int((total - 0.5) * SR), int(total * SR))
    assert rms(plain[last]) < 0.5 * rms(plain[int(15 * SR):int(16 * SR)])       # old: faded out at the scene end
    assert rms(full[last]) > 0.8 * rms(full[int(15 * SR):int(16 * SR)])         # carried: still playing at the end
    assert rms(full[-int(0.1 * SR):]) < 0.1 * rms(full[last])                   # and the tail fades to silence


def test_carried_tail_is_laid_ducked_over_the_next_scene_and_the_length_is_unchanged(tmp_path):
    import wave
    from eav import film

    def wav(path, arr):
        with wave.open(str(path), "wb") as w:
            w.setnchannels(arr.shape[1]), w.setsampwidth(2), w.setframerate(SR)
            w.writeframes((np.clip(arr, -1, 1) * 32000).astype(np.int16).tobytes())
    silent = np.zeros((2 * SR, 2))
    m0, m1 = tmp_path / "m0.wav", tmp_path / "m1.wav"
    wav(m0, silent), wav(m1, silent)
    tail = tmp_path / "t0.wav"
    wav(tail, np.full((SR, 2), 0.2))                                          # 1 s of tail
    v1 = tmp_path / "v1.wav"                                                   # next scene: silent first 0.5 s, speech after
    v = np.zeros((2 * SR, 2))
    v[SR // 2:] = 0.3 * np.random.default_rng(2).standard_normal((2 * SR - SR // 2, 2))
    wav(v1, v)
    out = tmp_path / "out.wav"
    film.join_scene_mixes([m0, m1], [48, 48], out, 24, tails=[tail, None], voices=[None, v1])
    y = cue.read(out)
    assert len(y) == 4 * SR
    quiet, speaking = np.abs(y[2 * SR + 1000:2 * SR + SR // 4, 0]).mean(), np.abs(y[2 * SR + int(0.9 * SR):3 * SR - 100, 0]).mean()
    assert quiet > 0.1 and speaking < quiet * 0.6    # carried in the pause, ducked once the next scene speaks
    assert np.abs(y[:2 * SR]).max() < 1e-3           # nothing leaks into the scene that owns the tail


def test_ambience_share_is_the_union_of_the_beds(tmp_path):
    """The ambience check counts covered seconds once, ignores spans past the scene and flags a mostly bare scene."""
    import numpy as np
    from eav import cue
    wav = tmp_path / "room.wav"
    cue.write_bed(np.zeros((cue.SR * 4, 2), np.float32), wav)   # a 4 s clip
    two = [{"path": str(wav), "at": 0.0}, {"path": str(wav), "at": 2.0}]   # 0-4 and 2-6: 6 s of 10 s
    assert cue.ambience_share(two, 10.0) == {"share": 0.6, "ok": False}
    full = two + [{"path": str(wav), "at": 6.0}]                     # 6-10: the whole scene
    assert cue.ambience_share(full, 10.0) == {"share": 1.0, "ok": True}
    assert cue.ambience_share([], 10.0) == {"share": 0.0, "ok": False}


def test_level_gap_glides_a_bed_step_across_the_pause_and_touches_nothing_outside():
    """Thakurda critique round 4: the bed stepped 6-9 LU at 8 of 27 scene joins. level_gap spreads the step over the
    voice-free pause, so the bed meets itself at the cut and is unscaled where a word could be."""
    from eav import film
    rng = np.random.default_rng(7)
    y = (0.01 * rng.standard_normal((6 * SR, 2))).astype(np.float32)
    y[3 * SR:] *= 10 ** (9 / 20)                       # +9 dB of bed from the cut at 3 s
    ref = y.copy()
    start, cut, end = int(1.0 * SR), 3 * SR, int(3.8 * SR)
    d = film.level_gap(y, cut, start, end)
    assert abs(d - 9.0) < 0.3
    rms = lambda a: 20 * np.log10(float(np.sqrt(np.mean(a.astype(np.float64) ** 2))))
    assert abs(rms(y[cut - SR // 10:cut]) - rms(y[cut:cut + SR // 10])) < 1.0     # no step at the cut
    assert np.array_equal(y[:start], ref[:start]) and np.array_equal(y[end:], ref[end:])   # words untouched
    assert film.level_gap(y, cut, cut - SR // 10, end) == 0.0                   # a pause under 0.2 s is left alone


def test_join_levels_the_pause_between_two_scenes_and_keeps_the_speech(tmp_path):
    import wave
    from eav import film

    def wav(path, arr):
        with wave.open(str(path), "wb") as w:
            w.setnchannels(arr.shape[1]), w.setsampwidth(2), w.setframerate(SR)
            w.writeframes((np.clip(arr, -1, 1) * 32000).astype(np.int16).tobytes())
    rng = np.random.default_rng(3)
    v0, v1 = np.zeros((2 * SR, 1)), np.zeros((2 * SR, 1))
    v0[:SR] = 0.3 * rng.standard_normal((SR, 1))          # scene 0 speaks for 1 s, then a 1 s pause
    v1[SR // 2:] = 0.3 * rng.standard_normal((2 * SR - SR // 2, 1))   # scene 1 is silent for 0.5 s, then speaks
    m0 = np.repeat(v0, 2, 1) + 0.01 * rng.standard_normal((2 * SR, 2))
    m1 = np.repeat(v1, 2, 1) + 0.025 * rng.standard_normal((2 * SR, 2))   # a bed 8 dB louder after the cut
    paths = [tmp_path / n for n in ("m0.wav", "m1.wav", "v0.wav", "v1.wav")]
    for p, a in zip(paths, (m0, m1, v0, v1)):
        wav(p, a)
    plain, levelled = tmp_path / "plain.wav", tmp_path / "levelled.wav"
    film.join_scene_mixes(paths[:2], [48, 48], plain, 24)
    film.join_scene_mixes(paths[:2], [48, 48], levelled, 24, tails=[None, None], voices=paths[2:])
    a, b = cue.read(plain), cue.read(levelled)
    assert len(a) == len(b) == 4 * SR
    rms = lambda x: 20 * np.log10(float(np.sqrt(np.mean(x.astype(np.float64) ** 2))))
    cut = 2 * SR
    assert rms(a[cut:cut + SR // 10]) - rms(a[cut - SR // 10:cut]) > 6            # the plain join steps
    assert abs(rms(b[cut:cut + SR // 10]) - rms(b[cut - SR // 10:cut])) < 2.0       # the levelled one does not
    assert np.allclose(a[:SR - 100], b[:SR - 100], atol=1e-6)                     # scene 0's words are the same
    assert np.allclose(a[cut + SR // 2 + 100:], b[cut + SR // 2 + 100:], atol=1e-6)  # and scene 1's
