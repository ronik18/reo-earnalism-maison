"""eav.scenevoice: scene voices cut from the owner-approved Parler (Listen) track."""
import numpy as np
import pytest

from eav import scenevoice

RATE = 24000
ROOM = {"dbfs": -62.0, "fade_ms": 10, "smooth_ms": 0.5}


def _scenes():
    s1 = {"scene_id": "f01s001", "text": "Ek dui tin. Char panch."}
    s2 = {"scene_id": "f01s002", "text": "Chhoy saat aat.\n\nNoy dosh egaro baro."}
    units = [
        {"unit_key": "f01s001-001", "text": "Ek dui tin."},
        {"unit_key": "f01s001-002", "text": "Char panch."},
        {"unit_key": "f01s002-001", "text": "Chhoy saat aat."},
        {"unit_key": "f01s002-002", "text": "Noy dosh"},
        {"unit_key": "f01s002-003", "text": "egaro baro."},
    ]
    return s1, s2, units


def test_scene_units_tile_the_scene_text():
    s1, s2, units = _scenes()
    got = scenevoice.scene_units(s2, units)
    assert [u["unit_key"] for u in got] == ["f01s002-001", "f01s002-002", "f01s002-003"]
    assert [u["unit_key"] for u in scenevoice.scene_units(s1, units)] == ["f01s001-001", "f01s001-002"]
    bad = [dict(u) for u in units]
    bad[3]["text"] = "Noy elevenish"
    with pytest.raises(ValueError, match="do not spell"):
        scenevoice.scene_units(s2, bad)


def _track():
    """Three 'units' of 220 Hz tone with known pauses between them, plus 0.3 s of edge silence."""
    rng = np.random.default_rng(7)
    durs, gaps = (1.0, 1.5, 0.7), (0.4, 0.25)
    parts, timing, t = [np.zeros(int(0.3 * RATE), np.float32)], [], 0.3
    for i, d in enumerate(durs):
        n = int(d * RATE)
        parts.append((0.2 * rng.standard_normal(n)).astype(np.float32))
        timing.append({"unit_key": f"f01s001-{i + 1:03d}", "start": round(t, 3), "end": round(t + d, 3)})
        t += d
        if i < len(gaps):
            parts.append((0.001 * rng.standard_normal(int(gaps[i] * RATE))).astype(np.float32))
            t += gaps[i]
    parts.append(np.zeros(int(0.3 * RATE), np.float32))
    return np.concatenate(parts), timing


def test_slice_keeps_inner_samples_exactly():
    track, timing = _track()
    keys = [t["unit_key"] for t in timing]
    out, offs = scenevoice.slice_scene(track, RATE, timing, keys, ROOM, "f01s001")
    a, b = int(round(timing[0]["start"] * RATE)), int(round(timing[-1]["end"] * RATE))
    lead, tail = int(0.85 * RATE), int(2.0 * RATE)
    assert np.array_equal(out[lead:-tail], track[a:b])
    span = timing[-1]["end"] - timing[0]["start"]
    assert abs(len(out) - (span + 0.85 + 2.0) * RATE) <= 1
    assert [o["unit_key"] for o in offs] == keys
    for o, t in zip(offs, timing):
        assert o["start"] == pytest.approx(t["start"] - timing[0]["start"] + 0.85, abs=1e-6)
        assert o["end"] == pytest.approx(t["end"] - timing[0]["start"] + 0.85, abs=1e-6)
    assert out[:lead].any() and out[-tail:].any()   # room tone, never digital silence


def test_slice_is_deterministic():
    track, timing = _track()
    keys = [t["unit_key"] for t in timing]
    a, _ = scenevoice.slice_scene(track, RATE, timing, keys, ROOM, "f01s001")
    b, _ = scenevoice.slice_scene(track, RATE, timing, keys, ROOM, "f01s001")
    assert a.tobytes() == b.tobytes()
    c, _ = scenevoice.slice_scene(track, RATE, timing, keys, ROOM, "f01s009")
    lead = int(0.85 * RATE)
    assert not np.array_equal(a[:lead], c[:lead])
    assert not np.array_equal(a[-int(2.0 * RATE):], c[-int(2.0 * RATE):])

