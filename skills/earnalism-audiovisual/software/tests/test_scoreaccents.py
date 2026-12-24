"""score accents (eav/scoreaccents.py): deterministic code-made accents, exact silences, word-timed cues and the voice margin."""
import numpy as np
import pytest

from eav import scoreaccents as sa

SPEC = {"schema": sa.SCHEMA, "seed": 7, "silences": [[2.0, 3.0]], "margin": [[0, 14.0]],
        "gap_lift": {"level": -22.0},
        "accents": [{"id": "i", "type": "impact", "at": {"word": 2, "edge": "start", "offset": -0.5}, "level": -24},
                    {"id": "r", "type": "riser", "end": 2.5, "length": 1.0, "level": -28},
                    {"id": "s", "type": "shimmer", "at": 3.2, "length": 0.8, "level": -34},
                    {"id": "m", "type": "motif", "at": 4.0, "notes": [[0, "D5"], [0.3, "A5"]], "level": -30},
                    {"id": "p", "type": "pulse", "from": 0.0, "to": 2.0, "level": -36}]}
STARTS, ENDS = [0.0, 1.5], [0.6, 2.0]


def resolved():
    return sa.resolve(SPEC, STARTS, ENDS)


def test_times_come_from_words_and_bad_specs_are_refused():
    assert resolved()["accents"][0]["at"] == pytest.approx(1.0)
    with pytest.raises(ValueError):
        sa.resolve(dict(SPEC, schema="x"), STARTS, ENDS)
    with pytest.raises(ValueError):
        sa.resolve(dict(SPEC, accents=SPEC["accents"] + [SPEC["accents"][0]]), STARTS, ENDS)
    with pytest.raises(ValueError):
        sa.resolve_time({"word": 3}, STARTS, ENDS)


def test_deterministic_silent_inside_silences_and_at_level():
    n = sa.samples(6.0)
    a, rows = sa.render_accents(resolved(), n)
    b, _ = sa.render_accents(resolved(), n)
    assert a.tobytes() == b.tobytes() and len(rows) == 5
    assert not a[sa.samples(2.0):sa.samples(3.0)].any() and a.any()
    for e in resolved()["accents"]:
        _, y = sa.make_accent(e, 7)
        assert sa.momentary_max(y) == pytest.approx(e["level"], abs=0.1)
        assert np.abs(y[0]).max() < 0.02 and np.abs(y[-1]).max() < 0.02          # no click at either end


def test_bed_stays_under_the_voice_and_the_gap_lift_ends_before_the_next_word():
    total = 20.0
    nf = sa.samples(total) // sa.FRAME
    starts, ends = [0.0, 9.5], [8.0, 20.0]
    t = (np.arange(nf) + 0.5) * sa.FRAME / sa.SR
    talking = (t < 8.0) | (t >= 9.5)
    voice = np.where(talking, 10 ** ((-15 + 0.691) / 10), 1e-9)
    music = np.full(nf, 10 ** ((-20 + 0.691) / 10))
    spec = sa.resolve(dict(SPEC, accents=[], silences=[], margin=[[0, 14.0]]), starts, ends)
    speech = sa.speech_windows([(0, 8.0), (9.5, 20.0)], nf)
    g, info = sa.bed_gain(spec, music, np.zeros(nf), voice, speech, starts, ends, total)
    assert info["model_margin_min_lu"] >= 12.9 and info["max_step_db_per_50ms"] <= 0.971
    assert info["gaps_lifted"] == [{"from_s": 8.0, "to_s": 9.5}]
    bump = sa.gap_bump(nf, 8.0, 9.5, 0.45)
    assert bump.max() == 1 and not bump[t >= 9.45].any() and not bump[t <= 8.0].any()


def test_fit_accents_turns_down_an_accent_that_would_crowd_the_voice():
    n = sa.samples(8.0)
    nf = n // sa.FRAME
    voice = np.full(nf, 10 ** ((-30 + 0.691) / 10))
    spec = sa.resolve(dict(SPEC, silences=[], accents=[{"id": "loud", "type": "shimmer", "at": 3.0, "length": 3.0, "level": -26}]),
                      STARTS, ENDS)
    speech = sa.speech_windows([(0, 8.0)], nf)
    _, _, gains = sa.fit_accents(spec, n, np.zeros(nf), voice, speech)
    assert gains["loud"] < 0
